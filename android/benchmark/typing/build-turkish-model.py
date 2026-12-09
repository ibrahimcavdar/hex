#!/usr/bin/env python3
"""Build Turkish's typing files (tr.hextm, tr.valid, tr.capitals) with the shared HXTM v3 writer.

    python3 build-turkish-model.py SOURCE_CACHE OUTPUT_DIR

Google Books has no Turkish. Words, word pairs and capitals come from the Leipzig Corpora
Collection's downloadable Turkish corpora (CC BY 4.0; its website and API are CC BY-NC and are not
used): news, a news crawl, .tr web pages and a mixed corpus, ten archives of a million sentences
each. Everyday speech, which those have little of, comes from Tatoeba's Turkish sentences (CC BY 2.0
FR): its lowercase words and their pairs, each use counted TATOEBA_WEIGHT times, one sentence in
TATOEBA_HELD_OUT left out for turkish_check.py to type. tr-inputs.tsv beside this script pins every
file by URL, fetch date, size and SHA-256 (Tatoeba's export is rewritten every week: keep the file).
A sentence two archives share counts once. Everything is cached in SOURCE_CACHE, so a rerun
resumes, and the output is the same for the same inputs.

Turkish's own rules:
- Case is Turkish's: "I" lowers to "ı" and "İ" to "i" (the keyboard's LetterCase does the same).
- A suffix after an apostrophe ("Ankara'da", "Türkiye'nin") is no word of its own: the name before
  it counts, the suffix doesn't, and no pair spans it. The keyboard leaves such a word as typed.
- Web text typed without Turkish letters ("cok", "icin", "guzel") is left out where the spelling
  with them is at least TWIN_RATIO times as common (Polish's and Portuguese's rule), words of
  their own aside ("bas", "koy": TR_PLAIN_WORDS), and so is a name whose capital I was lowered to
  "ı" where the dotted spelling is the commoner one ("ıstanbul" from "Istanbul").
- A suffix standing alone ("nin", "deki"), a Roman numeral lowered ("xıv") and two letters that are
  no Turkish word are never words.
- Common misspellings a corpus this size is full of ("herkez", "yanlız", "birşey") are never words
  (tr-misspellings.txt).
- ı is read from the i key as well as its own (its base letter is i), as ç, ğ, ö, ş and ü are from
  c, g, o, s and u, so "kiz" is one accent from "kız".

tr.hextm: the TR_WORDS commonest spellings seen TR_MIN_COUNT times in TR_MIN_SOURCES archives or
more, plus Hex's own chat words (tr-extra-words.tsv), and the pairs seen TR_MIN_PAIR times that tell
the most. Turkish builds its words from suffixes, so it gets more words and a larger file than the
other languages (TR_BYTES).
tr.valid: the other spellings seen VALID_MIN_COUNT times or more, names too, each with its cost: a
language that builds its words from suffixes has far more real spellings than a model holds, and a
rarer inflected form or surname the keyboard doesn't know would be corrected into a commoner
neighbour. At most VALID_WORDS, the commonest.
tr.capitals: build-capitals.py's rules on the same counts, each sentence's first word left out.
"""
import collections
import hashlib
import heapq
import importlib
import io
import json
import math
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tarfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
builder = importlib.import_module("build-typing-model")
capitals = importlib.import_module("build-capitals")

TR_INPUTS = HERE / "tr-inputs.tsv"
TR_LETTERS = "abcdefghijklmnopqrstuvwxyzçğıöşüâîû"
builder.LETTERS["tr"] = TR_LETTERS
builder.EXTRA_WORDS["tr"] = "tr-extra-words.tsv"
TR_WORDS = 180_000
TR_BYTES = 6_000_000
TR_MIN_COUNT = 30
TR_MIN_SOURCES = 3
TR_MIN_PAIR = 5
# Everyday speech, which the news and the web have little of ("attın", "numaran", "söyle"): Tatoeba's Turkish
# sentences, each use counted this many times. Only words it writes in lowercase and uses TATOEBA_MIN_COUNT times or
# more: its translated sentences are full of the same few names. One sentence in TATOEBA_HELD_OUT (by its ID) is
# never counted: turkish_check.py types those.
TATOEBA = "tur_sentences_detailed.tsv.bz2"
TATOEBA_WEIGHT = 3
TATOEBA_MIN_COUNT = 3
TATOEBA_HELD_OUT = 20
VALID_MIN_COUNT = 3
VALID_WORDS = 600_000
TWIN_RATIO = 20
# The only one-letter word; any other letter alone is an initial, an abbreviation or an interjection.
TR_ONE_LETTER = {"o"}
TR_WORD = re.compile(f"[{TR_LETTERS}]+")
TR_TOKEN = re.compile(r"\w+|[^\w\s]")
APOSTROPHES = {"'", "’", "‘", "ʼ", "´", "`"}
CLOSERS = "\"\u201d\u00bb\u201c)]"
# Two letters are a word only when Turkish has that word, or people type it as one (a unit, "vb", "tv"): a corpus
# is full of initials, suffixes cut off their word and Roman numerals lowered ("ıı", "ıv").
TR_TWO_LETTERS = set("""aa aç ad af ağ ah ak al an ar as aş at av ay az be bi bu da de do ee eh ek el em en er es eş et ev ey fa ha he hı iç is
    il im in ip iş it iz ki la mi mı mu mü ne nü od of oh ok ol on ot oy öç öd öl ön öp ör öz pi re se si su şu ta ti uç ud
    un ur us ut uy uz üç ün üs üz ve ya ye yo
    tl dr tv km kg cm mm vb vs no cv pc""".split())
# The case and possessive endings Turkish writes after a name's apostrophe, as they stand alone when the name
# is missing or apart ("MHP nin"): never words, though a corpus has them by the thousand.
TR_SUFFIX = re.compile("n[iıuü]n|[iıuü]n|y?[eaiıuü]|n?[dt][ea]n?|y?l[ea]|n?[dt][ea]ki|n[iıuüea]|[dt][iıuü]r|l[ea]r|l[iıuü]k?|s[iıuü]")
TR_FRAGMENTS = set("""nin nın nun nün nde nda nden ndan ndeki ndaki deki daki yle yla dir dır dür tir tır ler lar lik lık
    luk lük nci ncı ncu ncü ydi ydı den""".split())
# Words without a Turkish letter that are words all the same, though a spelling with one is TWIN_RATIO times as
# common ("bas" beside "baş", "koy" beside "köy", "is" beside "iş").
TR_PLAIN_WORDS = set("yas bas is koy sure cin adi tas iste donuk dondu cop tir sucu asi kus sus as us sal kil kir".split())
# A Roman numeral, its capital I lowered to "ı" ("xıv", "vııı").
TR_ROMAN = re.compile("[ıvx]{2,}")
# The same letter three times running is a shout or a laugh ("yaaa", "hahaha" aside), not a spelling.
TR_REPEAT = re.compile(r"(.)\1\1")
# Windows-1254 text read as Windows-1252 ("aðrý" for "ağrı"): such a sentence is left out whole.
MOJIBAKE = re.compile("[ðýþÐÝÞ]")
# What a typist without Turkish letters types for each: the plain twin of a spelling.
FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
# The base letter each of Turkish's letters is also read from. ı has no Unicode decomposition, so the
# shared writer would give it none.
BASES = {"ı": "i"}


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def inputs(work):
    """Every pinned input in WORK/inputs, fetched once and checked against tr-inputs.tsv."""
    rows = [line.split("\t") for line in TR_INPUTS.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    folder = Path(work) / "inputs"
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, url, _, size, digest, _ in rows:
        path = folder / name
        if not path.exists():
            subprocess.run(["curl", "-sSfL", "-A", "Mozilla/5.0", "--retry", "8", "--retry-all-errors",
                            "-o", str(path) + ".part", url], check=True)
            Path(str(path) + ".part").replace(path)
        h = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if path.stat().st_size != int(size) or h.hexdigest() != digest:
            raise ValueError(f"{path}: {path.stat().st_size} bytes, SHA-256 {h.hexdigest()}; tr-inputs.tsv says {size}, {digest}")
        paths.append(path)
    return paths


def tatoeba_counts(work):
    """Tatoeba's sentences counted once into WORK/tr (cached): tatoeba.uni.tsv (word, all uses, lowercase uses,
    capitalised uses) and tatoeba.bi.tsv."""
    import bz2
    folder = Path(work) / "tr"
    done = folder / "tatoeba.uni.tsv"
    if done.exists():
        return folder
    source = next(p for p in inputs(work) if p.name == TATOEBA)
    shutil.rmtree(folder / "runs", ignore_errors=True)
    (folder / "runs").mkdir(parents=True)
    counts = Counts(folder, "tatoeba")
    counts.SPILL = 1 << 60
    with bz2.open(source, "rt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and int(p[0]) % TATOEBA_HELD_OUT:
                counts.sentence(unicodedata.normalize("NFC", p[2]))
    with (folder / "tatoeba.bi.tsv").open("w", encoding="utf-8") as f:
        for k in sorted(counts.pairs):
            f.write(f"{k}\t{counts.pairs[k]}\n")
    with (folder / "tatoeba.uni.tsv.part").open("w", encoding="utf-8") as f:
        for k in sorted(counts.uni):
            f.write(k + "\t" + "\t".join(map(str, counts.uni[k])) + "\n")
    shutil.rmtree(folder / "runs")
    (folder / "tatoeba.uni.tsv.part").replace(done)
    return folder


def spoken_words(folder):
    """Tatoeba's words written in lowercase at least half the time and used TATOEBA_MIN_COUNT times or more."""
    words = {}
    for line in open(Path(folder) / "tatoeba.uni.tsv", encoding="utf-8"):
        k, n, lo, ca = line.rstrip("\n").split("\t")
        if int(n) >= TATOEBA_MIN_COUNT and int(lo) >= int(ca) and int(lo) > 0:
            words[k] = (int(n), int(lo), int(ca))
    return words


def extract(job):
    """One archive's sentences as WORK/sentences/NAME.txt, and a stable hash of each."""
    path, folder = job
    name = path.name[:-len(".tar.gz")]
    out = Path(folder) / "sentences" / (name + ".txt")
    hashes = []
    with tarfile.open(path, "r:gz") as t, out.open("w", encoding="utf-8") as f:
        for m in t:
            if not m.name.endswith("-sentences.txt"):
                continue
            for line in io.TextIOWrapper(t.extractfile(m), encoding="utf-8", errors="replace"):
                p = line.rstrip("\n").split("\t")
                if len(p) < 2:
                    continue
                text = unicodedata.normalize("NFC", p[1])
                f.write(text + "\n")
                hashes.append(int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "little"))
    return name, hashes


def attached(text, start, end, size):
    """Whether the token at text[start:end] is a piece of an address, a handle or a file name ("www.haber.com.tr",
    "@kullanici", "rapor.pdf", "http://"): joined to a dot, an at sign, a slash, a hash or an underscore with
    no space, where a sentence's own full stop always has one after it."""
    if start > 0 and text[start - 1] in "@/_#\\":
        return True
    if start > 1 and text[start - 1] == "." and text[start - 2].isalnum():
        return True
    if end < size and text[end] in "@/_\\":
        return True
    if end + 1 < size and text[end] == "." and text[end + 1].isalnum():
        return True
    return end + 2 < size and text[end:end + 3] == "://"


class Counts:
    """Words (all uses, then lowercase and capitalised uses with a sentence's first word left out of
    those two) and word pairs. A pair may span a comma, which people typing leave out, never other
    punctuation, a number or an apostrophe. Pairs spill to sorted runs on disk."""
    SPILL = 5_000_000

    def __init__(self, folder, name):
        self.folder, self.name, self.tokens = Path(folder), name, 0
        self.uni, self.pairs, self.runs = {}, {}, 0

    def sentence(self, text):
        if MOJIBAKE.search(text):
            return
        uni, pairs = self.uni, self.pairs
        prev, first, suffix = None, True, False
        size = len(text)
        for m in TR_TOKEN.finditer(text):
            t, start, end = m.group(), m.start(), m.end()
            if t == ",":
                continue
            if t in APOSTROPHES:
                # Against a word or a number on both sides ("Ankara'da", "2024'te", "AVM'ye"), what follows is a
                # suffix, never a word of its own. Anywhere else the mark is a quote.
                # So is a case ending right after one that has no word against it ("A.Ş.'nin", "ABD''nin", a
                # redacted name's "'nın").
                suffix = end < size and text[end].isalpha() and (
                    (start > 0 and text[start - 1].isalnum()) or TR_SUFFIX.fullmatch(TR_TOKEN.match(text, end).group()) is not None)
                prev = None
                continue
            if suffix:
                suffix = False
                continue
            # A suffix written against a closing quote or bracket ("AKP"nin, (AB)'ye, 'Anne Kart'ın) is no word either.
            if start > 1 and text[start - 1] in CLOSERS and text[start - 2].isalnum() and t[0].islower():
                prev = None
                continue
            key = tr_lower(t)
            if len(key) <= 32 and TR_WORD.fullmatch(key) and not attached(text, start, end, size):
                self.tokens += 1
                e = uni.get(key)
                if e is None:
                    e = uni[key] = [0, 0, 0]
                e[0] += 1
                if not first:
                    if t == key:
                        e[1] += 1
                    elif t[1:] == key[1:] and t[0] != key[0]:
                        e[2] += 1
                if prev is not None:
                    k = prev + " " + key
                    pairs[k] = pairs.get(k, 0) + 1
                prev = key
            else:
                prev = None
            if t[0].isalnum():
                first = False
        if len(pairs) > self.SPILL:
            self.spill()

    def spill(self):
        if not self.pairs:
            return
        path = self.folder / "runs" / f"{self.name}-{self.runs:04d}.tsv"
        self.runs += 1
        with path.open("w", encoding="utf-8") as f:
            for k in sorted(self.pairs):
                f.write(f"{k}\t{self.pairs[k]}\n")
        self.pairs.clear()

    def close(self):
        self.spill()
        with (self.folder / "runs" / f"{self.name}.uni").open("w", encoding="utf-8") as f:
            for k, (total, low, cap) in self.uni.items():
                f.write(f"{k}\t{total}\t{low}\t{cap}\n")
        return self.name, self.tokens


def count(job):
    name, folder, repeats = job
    counts = Counts(folder, name)
    with (Path(folder) / "sentences" / (name + ".txt")).open(encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i not in repeats:
                counts.sentence(line.rstrip("\n"))
    return counts.close()


def turkish_counts(work, workers=8):
    """Counts every pinned input once into WORK/tr (cached): uni.tsv (word, all uses, lowercase
    uses, capitalised uses, archives it is in), bi.tsv (pairs seen at least twice) and stats.json."""
    folder = Path(work) / "tr"
    stats_path = folder / "stats.json"
    if stats_path.exists():
        return folder
    archives = [p for p in inputs(work) if p.name.endswith(".tar.gz")]
    for sub in ("runs", "sentences"):
        shutil.rmtree(folder / sub, ignore_errors=True)
        (folder / sub).mkdir(parents=True)
    stats = {"sources": {}}
    with multiprocessing.Pool(workers) as pool:
        extracted = pool.map(extract, [(p, folder) for p in archives], chunksize=1)
        # The same sentence in two archives counts once, in the first in tr-inputs.tsv's order.
        seen, jobs = set(), []
        for name, hashes in extracted:
            repeats = set()
            for i, h in enumerate(hashes):
                if h in seen:
                    repeats.add(i)
                seen.add(h)
            stats["sources"][name] = {"sentences": len(hashes), "repeats": len(repeats)}
            jobs.append((name, folder, repeats))
        del seen, extracted
        for name, tokens in pool.map(count, jobs, chunksize=1):
            stats["sources"][name]["words"] = tokens
    runs = folder / "runs"
    uni = {}
    for path in sorted(runs.glob("*.uni")):
        for line in path.open(encoding="utf-8"):
            k, *n = line.rstrip("\n").split("\t")
            e = uni.setdefault(k, [0, 0, 0, 0])
            for i in range(3):
                e[i] += int(n[i])
            e[3] += 1
    with (folder / "uni.tsv").open("w", encoding="utf-8") as f:
        for k in sorted(uni):
            f.write(k + "\t" + "\t".join(map(str, uni[k])) + "\n")
    files = [p.open(encoding="utf-8") for p in sorted(runs.glob("*-[0-9]*.tsv"))]
    with (folder / "bi.tsv").open("w", encoding="utf-8") as f:
        key, total = None, 0
        for line in heapq.merge(*files, key=lambda l: l.split("\t", 1)[0]):
            k, n = line.rstrip("\n").split("\t")
            if k != key:
                if key is not None and total >= 2:
                    f.write(f"{key}\t{total}\n")
                key, total = k, 0
            total += int(n)
        if key is not None and total >= 2:
            f.write(f"{key}\t{total}\n")
    for f in files:
        f.close()
    stats_path.write_text(json.dumps(stats, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    shutil.rmtree(folder / "runs")
    shutil.rmtree(folder / "sentences")
    return folder


def fold(word):
    return word.translate(FOLD)


def misspellings():
    return {line.split("\t")[0].strip() for line in (HERE / "tr-misspellings.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")}


def turkish_words(folder):
    """Every counted spelling that is a word, as word -> (all uses, lowercase uses, capitalised uses,
    archives), the corpus's size, and what was left out by each rule."""
    uni, total = {}, 0
    for line in open(Path(folder) / "uni.tsv", encoding="utf-8"):
        k, n, lo, ca, src = line.rstrip("\n").split("\t")
        uni[k] = (int(n), int(lo), int(ca), int(src))
        total += int(n)
    # A word of everyday speech counts TATOEBA_WEIGHT times, and as attested as a word every archive has.
    for k, (n, lo, ca) in spoken_words(folder).items():
        a, b, c, _ = uni.get(k, (0, 0, 0, 0))
        uni[k] = (a + TATOEBA_WEIGHT * n, b + TATOEBA_WEIGHT * lo, c + TATOEBA_WEIGHT * ca, TR_MIN_SOURCES)
        total += TATOEBA_WEIGHT * n
    best = {}
    for w, (c, _, _, _) in uni.items():
        f = fold(w)
        if c > best.get(f, (0, ""))[0]:
            best[f] = (c, w)
    wrong = misspellings()
    out = collections.Counter()
    words = {}
    for w, e in uni.items():
        c = e[0]
        if (len(w) == 1 and w not in TR_ONE_LETTER) or (len(w) == 2 and w not in TR_TWO_LETTERS):
            out["letters"] += 1
        elif TR_ROMAN.fullmatch(w):
            out["roman numerals"] += 1
        elif w in TR_FRAGMENTS:
            out["suffixes"] += 1
        elif TR_REPEAT.search(w):
            out["repeats"] += 1
        elif w in wrong:
            out["misspellings"] += 1
        elif w == fold(w) and w not in TR_PLAIN_WORDS and best[w][1] != w and best[w][0] >= TWIN_RATIO * c:
            out["plain twins"] += 1
        elif w[0] == "ı" and uni.get("i" + w[1:], (0,))[0] >= 5 * c:
            out["lowered capital I"] += 1
        else:
            words[w] = e
    return words, total, dict(out)


def write_sorted(path, lines):
    data = "".join(lines).encode("utf-8")
    Path(path).write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()


def build(work, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    folder = turkish_counts(work)
    tatoeba_counts(work)
    words, total, left_out = turkish_words(folder)
    print(f"Turkish: {total:,} words counted, {len(words):,} spellings kept; left out: {left_out}", flush=True)

    # tr.hextm
    eligible = [w for w, (c, _, _, src) in words.items() if c >= TR_MIN_COUNT and src >= TR_MIN_SOURCES]
    kept = sorted(eligible, key=lambda w: (-words[w][0], w))[:TR_WORDS]
    vocab = {w: words[w][0] for w in kept}
    extra = builder.extra_words("tr", total)
    for w, c in extra.items():
        vocab[w] = max(vocab.get(w, 0), words.get(w, (0,))[0], c)
    pairs = collections.Counter()
    spoken = spoken_words(folder)
    for name, weight, known in (("bi.tsv", 1, vocab), ("tatoeba.bi.tsv", TATOEBA_WEIGHT, spoken)):
        for line in open(folder / name, encoding="utf-8"):
            k, c = line.rstrip("\n").split("\t")
            a, b = k.split(" ")
            if a in vocab and b in vocab and a in known and b in known:
                pairs[k.encode("utf-8")] += weight * int(c)
    pairs = {k: c for k, c in pairs.items() if c >= TR_MIN_PAIR}
    print(f"Turkish: {len(vocab):,} words in the model (the rarest counted {min(words[w][0] for w in kept):,} times), "
          f"{len(pairs):,} pairs seen {TR_MIN_PAIR} times or more", flush=True)
    builder.MAX_BYTES = TR_BYTES
    builder.MIN_PAIR = 0  # TR_MIN_PAIR is applied above
    model = out / "tr.hextm"
    builder.write_model("tr", vocab, total, pairs, str(model), bases=BASES)

    # tr.valid
    unigram, pair = capitals.model_words(str(model))
    rows = sorted(((w, c) for w, (c, _, _, _) in words.items()
                   if w not in unigram and len(w) >= 2 and c >= VALID_MIN_COUNT
                   and not capitals.joined(w, c / total, unigram, pair)),
                  key=lambda r: (-r[1], r[0]))[:VALID_WORDS]
    valid = {w: min(255, round(8 * math.log(total / c))) for w, c in rows}
    size, digest = write_sorted(out / "tr.valid", (f"{w}\t{valid[w]}\n" for w in sorted(valid, key=lambda w: w.encode("utf-8"))))
    print(f"tr.valid: {len(valid):,} spellings outside the model, {size:,} bytes; {digest}", flush=True)

    # tr.capitals, by build-capitals.py's rules
    corpus = sum(lo + ca for _, lo, ca, _ in words.values())
    listed = []
    for key, (_, lo, ca, _) in words.items():
        seen = lo + ca
        if len(key) < 2 or seen < capitals.MIN_TOTAL:
            continue
        share = (200 * ca + seen) // (2 * seen)
        if key in unigram:
            if share < capitals.SOMETIMES:
                continue
            if share < 98:
                share = min(share, capitals.HELD)
        elif (len(key) < 3 or share < capitals.NAME_SHARE or seen * 1_000_000 < capitals.NAME_PER_MILLION * corpus
              or capitals.joined(key, seen / corpus, unigram, pair)):
            continue
        # Hex's own chat words are lowercase words, whatever the news capitalises.
        if key in extra:
            share = min(share, capitals.HELD)
        listed.append((key, share))
    listed.sort(key=lambda r: r[0].encode("utf-8"))
    size, digest = write_sorted(out / "tr.capitals", (f"{k}\t{p}\n" for k, p in listed))
    inside = sum(1 for k, _ in listed if k in unigram)
    print(f"tr.capitals: {len(listed):,} words ({inside:,} in the model, {len(listed) - inside:,} names outside it), "
          f"{size:,} bytes; {digest}", flush=True)
    print(f"tr.hextm: {hashlib.sha256(model.read_bytes()).hexdigest()}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
