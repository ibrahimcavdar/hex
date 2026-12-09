#!/usr/bin/env python3
"""Check Turkish typing on sentences its model never saw: Tatoeba's Turkish sentences (CC BY 2.0 FR), which
are everyday speech where the model's corpus is news and web pages.

    python3 turkish_check.py tur_sentences_detailed.tsv.bz2 WORKDIR

Takes SENTENCES of the sentences build-turkish-model.py leaves out of its counts (one in HELD_OUT, by ID), of 3 to 14 words in Turkish's alphabet (apostrophes kept, as in "Ankara'da"),
shuffled with a fixed seed, and types each three ways through TurkishReplayTest (the app's own TypingWord
and SpatialDecoder on the host JVM, the Türkçe Q keys on the benchmark's 402 pt plane at a 33 pt pitch):
- clean: every key on its centre, capitals and Turkish letters as written. Counts the correct words changed.
- plain: the same, but each Turkish letter typed on its plain key (ç as c, ğ as g, ı as i, ö as o, ş as s,
  ü as u; â, î, û as a, i, u). Counts the words with such a letter that come back as written.
- noisy: each tap drawn around its key's centre (normal, NOISE of the pitch sideways and of the row
  height up and down), the key under the tap typed. Counts word errors before and after.
Words compare in Turkish lower case. This is a check for a person to read, not the held-out gate the other
languages have (quality-gate.py): Turkish has no measured touch offsets to draw its taps from.
Source: https://downloads.tatoeba.org/exports/per_language/tur/tur_sentences_detailed.tsv.bz2
"""
import bz2, os, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANDROID = HERE.parents[1]
SENTENCES = 3000
HELD_OUT = 20  # build-turkish-model.py's TATOEBA_HELD_OUT
SEED = 20261209
NOISE = (0.25, 0.20)
ROWS = ["qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç"]
PITCH, ROW_PITCH = 33.0, 56.0
LETTERS = "abcdefghijklmnopqrstuvwxyzçğıöşüâîû"
HELD = str.maketrans("âîû", "aiu")  # no keys of their own: held on a, i and u
PLAIN = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")


def lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def upper(c):
    return {"i": "İ", "ı": "I"}.get(c) or c.upper()


def centres():
    return {c: (201 + (i - (len(row) - 1) / 2) * PITCH, 66.5 + ROW_PITCH * r) for r, row in enumerate(ROWS) for i, c in enumerate(row)}


def sentences(source):
    word = re.compile(f"[{LETTERS}]+(?:'[{LETTERS}]+)?")
    rows = []
    for line in bz2.open(source, "rt", encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        # build-turkish-model.py counts every other Tatoeba sentence: only these are unseen.
        if len(parts) < 3 or int(parts[0]) % HELD_OUT:
            continue
        text = parts[2].replace("’", "'")
        if "-" in text or any(c.isdigit() for c in text):
            continue
        cased = re.sub(r"[.,!?;:\"()“”‘»«–—…]", " ", text).split()
        if 3 <= len(cased) <= 14 and all(word.fullmatch(lower(w)) for w in cased):
            rows.append(" ".join(cased))
    rows = sorted(set(rows))
    random.Random(SEED).shuffle(rows)
    return rows[:SENTENCES]


def noisy(text, keys, rng):
    """The keys the taps hit, and the taps."""
    typed, taps = [], []
    for c in text:
        if c in " '":
            typed.append(c); taps.append("0,0")
            continue
        x, y = keys[lower(c).translate(HELD)]
        x, y = rng.gauss(x, NOISE[0] * PITCH), rng.gauss(y, NOISE[1] * ROW_PITCH)
        row = min(range(3), key=lambda r: abs(66.5 + ROW_PITCH * r - y))
        hit = min(ROWS[row], key=lambda k: abs(keys[k][0] - x))
        typed.append(upper(hit) if c != lower(c) else hit)
        taps.append(f"{x:.2f},{y:.2f}")
    return "".join(typed), " ".join(taps)


def align(reference, output):
    """Minimum word edits, and the output word paired with each reference word (or None)."""
    n, m = len(reference), len(output)
    cost = [[(0, 0)] * (m + 1) for _ in range(n + 1)]
    move = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0], move[i][0] = (i, 0), "delete"
    for j in range(1, m + 1):
        cost[0][j], move[0][j] = (j, 0), "insert"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            same = reference[i - 1] == output[j - 1]
            d, k = cost[i - 1][j - 1]
            cost[i][j], move[i][j] = min([((d + (not same), k - same), "pair"), ((cost[i - 1][j][0] + 1, cost[i - 1][j][1]), "delete"),
                                          ((cost[i][j - 1][0] + 1, cost[i][j - 1][1]), "insert")], key=lambda e: e[0])
    paired = [None] * n
    i, j = n, m
    while i or j:
        step = move[i][j]
        if step == "pair":
            paired[i - 1] = output[j - 1]
        i -= step != "insert"
        j -= step != "delete"
    return cost[n][m][0], paired


def replay(work, name, lines):
    source, out = work / (name + ".in"), work / (name + ".out")
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out.unlink(missing_ok=True)
    subprocess.run(["./gradlew", "--no-daemon", "-q", ":app:testDebugUnitTest", "--rerun", "--tests", "ly.anoma.hex.typing.TurkishReplayTest"],
                   cwd=ANDROID, check=True, env={**os.environ, "HEX_TR_REPLAY": f"{source}:{out}"})
    result = out.read_text(encoding="utf-8").splitlines()
    assert len(result) == len(lines), (len(result), len(lines))
    return result


def main(source, work):
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    rows = sentences(source)
    refs = [lower(r).split() for r in rows]
    words = sum(map(len, refs))
    keys = centres()
    print(f"{len(rows):,} sentences, {words:,} words, {sum(w != w.translate(PLAIN) for r in refs for w in r):,} with a Turkish letter")

    clean = replay(work, "clean", rows)
    changed = []
    for ref, row, out in zip(refs, rows, clean):
        _, paired = align(ref, lower(out).split())
        changed += [(w, p, row) for w, p in zip(ref, paired) if p != w]
    print(f"clean: {len(changed):,} of {words:,} correct words changed ({100 * len(changed) / words:.2f}%)")
    (work / "clean-changed.tsv").write_text("".join(f"{w}\t{p}\t{row}\n" for w, p, row in changed), encoding="utf-8")

    plain = replay(work, "plain", [r.translate(PLAIN) for r in rows])
    marked = restored = harmed = 0
    missed = []
    for ref, row, out in zip(refs, rows, plain):
        _, paired = align(ref, lower(out).split())
        for w, p in zip(ref, paired):
            if w != w.translate(PLAIN):
                marked += 1
                restored += p == w
                if p != w:
                    missed.append((w, p, row))
            elif p != w:
                harmed += 1
    print(f"plain keys: {restored:,} of {marked:,} words with a Turkish letter restored ({100 * restored / marked:.2f}%); "
          f"{harmed:,} other words changed")
    (work / "plain-missed.tsv").write_text("".join(f"{w}\t{p}\t{row}\n" for w, p, row in missed), encoding="utf-8")

    rng = random.Random(SEED)
    taps = [noisy(r, keys, rng) for r in rows]
    raw = sum(align(ref, lower(typed).split())[0] for ref, (typed, _) in zip(refs, taps))
    decoded = replay(work, "noisy", [typed + "\t" + points for typed, points in taps])
    after = sum(align(ref, lower(out).split())[0] for ref, out in zip(refs, decoded))
    print(f"noisy taps: {raw:,} word errors as typed ({100 * raw / words:.2f}%), {after:,} after ({100 * after / words:.2f}%): "
          f"{100 * (raw - after) / raw:.1f}% fewer")
    (work / "noisy.tsv").write_text("".join(f"{row}\t{typed}\t{out}\n" for row, (typed, _), out in zip(rows, taps, decoded)), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
