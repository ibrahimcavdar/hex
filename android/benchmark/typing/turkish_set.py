"""Turkish held-out typing set, made as portuguese_set.py makes Portuguese's: held-out Tatoeba
sentences (CC BY 2.0 FR, or CC0 where released so), each tap sampled from a measured per-key offset
and per-row spread, 2% of spaces missed, a space tap landing on a letter typed as that letter.

The other sets read that touch model from the English benchmark's input.json
(2026-11-20-hex-typing-logs), which is not in this repository. This one measures it back from
held-out/en.tsv.gz, the English set those numbers made: each letter key's mean offset from its
centre, each row's spread around that, the space bar's, and the share of spaces missed. It prints
them, so they can be checked against input.json's.

Hex's Turkish keys are Türkçe Q, twelve keys a row at a 33 pt pitch on the 402 pt layout
(qwertyuıopğü / asdfghjklşi / zxcvbnmöç). A letter that sits where QWERTY has it (the same row and
place in it) takes its measured offset; ı, ğ, ü, ş, i, ö and ç, which QWERTY has elsewhere or not
at all, take their row's average, as synthetic_sets.py gives AZERTY's moved letters. â, î and û
have no key of their own (each is held on its base key), so they are typed as their base key.
Capitals are Turkish's: I is ı's and İ is i's.

The sentences are drawn from one Tatoeba ID in twenty (build-turkish-model.py counts none of
Tatoeba's), of 3 to 14 words in Turkish's alphabet. Sentences with an apostrophe or a
hyphen are left out: the synthetic typist has no key for either.

Writes OUTDIR/tr.jsonl (2,000 test rows, as synthetic_sets.py) and tr-dev.jsonl (300), and
OUTDIR/tr.tsv.gz in held-out/'s format: Tatoeba ID, contributor, reference with the source's case,
the literal hit keys with Shift where the reference has a capital (including the final space), and
the taps as "x,y".
tur_sentences_detailed.tsv.bz2 is https://downloads.tatoeba.org/exports/per_language/tur/.
Usage: python3 turkish_set.py tur_sentences_detailed.tsv[.bz2] OUTDIR"""
import bz2, collections, gzip, json, math, os, random, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
source, out_dir = sys.argv[1], sys.argv[2]
ROW_Y, TOP = [66.5, 122.5, 178.5], 44.5
SPACE = (64.76, 212.0, 238.34, 45.0)
EN_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
EN_PITCH = 39.5
ROWS = ["qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç"]
ALPHABET = "abcdefghijklmnopqrstuvwxyzçğıöşüâîû"
PITCH = 33.0
HELD_OUT = 20  # one sentence ID in twenty
SEEDS = (2027, 1210)
HELD = str.maketrans("âîû", "aiu")


def lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def upper(c):
    return {"i": "İ", "ı": "I"}.get(c) or c.upper()


def centres(rows, pitch):
    return {c: (201 + (i - (len(letters) - 1) / 2) * pitch, ROW_Y[r], r) for r, letters in enumerate(rows) for i, c in enumerate(letters)}


def touch_model():
    """The English benchmark's touch model, measured back from its held-out set: OFFSET, ROW_SD,
    SPACE_MU, SPACE_SD and SPACE_OMIT, as input.json's meta has them."""
    keys = centres(EN_ROWS, EN_PITCH)
    taps = collections.defaultdict(list)
    spaces, omitted, between = [], 0, 0
    with gzip.open(os.path.join(HERE, "held-out", "en.tsv.gz"), "rt", encoding="utf-8") as f:
        for line in f:
            _, _, text, hit, points = line.rstrip("\n").split("\t")
            want = text.lower()
            # Only sentences of plain letters: the English generator leaves an apostrophe untyped.
            if not re.fullmatch("[a-z ]+", want):
                continue
            pts = [tuple(map(float, p.split(","))) for p in points.split(" ")]
            want += " "
            j, ok, row = 0, True, []
            for i, c in enumerate(want):
                if j >= len(pts):
                    ok = False
                    break
                x, y = pts[j]
                if c != " ":
                    row.append((c, x, y)); j += 1
                    continue
                last = i == len(want) - 1
                nxt = None if last else keys[want[i + 1]]
                # A space tap is on the bar, or far from the next letter's key; else the space was missed.
                if last or hit[j] == " " or math.hypot(x - nxt[0], y - nxt[1]) > 1.6 * EN_PITCH:
                    row.append((" ", x, y)); j += 1
                else:
                    row.append((None, 0, 0))
            if not ok or j != len(pts):
                continue
            for k, (c, x, y) in enumerate(row):
                if c is None:
                    omitted += 1; between += 1
                elif c == " ":
                    if k < len(row) - 1:
                        between += 1
                        spaces.append((x, y))
                else:
                    taps[c].append((x - keys[c][0], y - keys[c][1]))
    offset = {c: (sum(dx for dx, _ in v) / len(v), sum(dy for _, dy in v) / len(v)) for c, v in taps.items()}
    row_sd = {}
    for r, letters in enumerate(EN_ROWS):
        dx = [d[0] - offset[c][0] for c in letters for d in taps[c]]
        dy = [d[1] - offset[c][1] for c in letters for d in taps[c]]
        row_sd[r] = (math.sqrt(sum(v * v for v in dx) / len(dx)), math.sqrt(sum(v * v for v in dy) / len(dy)))
    mu = (sum(x for x, _ in spaces) / len(spaces), sum(y for _, y in spaces) / len(spaces))
    sd = (math.sqrt(sum((x - mu[0]) ** 2 for x, _ in spaces) / len(spaces)), math.sqrt(sum((y - mu[1]) ** 2 for _, y in spaces) / len(spaces)))
    return offset, row_sd, mu, sd, omitted / between


OFFSET, ROW_SD, SPACE_MU, SPACE_SD, SPACE_OMIT = touch_model()
print("touch model from held-out/en.tsv.gz:")
print("  offsets", {c: (round(x, 2), round(y, 2)) for c, (x, y) in sorted(OFFSET.items())})
print("  row_sd", {r: (round(x, 2), round(y, 2)) for r, (x, y) in ROW_SD.items()},
      "space", tuple(round(v, 2) for v in SPACE_MU + SPACE_SD), "space_omit", round(SPACE_OMIT, 4))


def same_place(c):
    """Whether `c` sits where QWERTY has it, so its measured offset applies."""
    for r, letters in enumerate(ROWS):
        if c in letters:
            return c in EN_ROWS[r] and EN_ROWS[r].index(c) == letters.index(c)
    return False


def row_mean(row):
    letters = EN_ROWS[row]
    return (sum(OFFSET[c][0] for c in letters) / len(letters), sum(OFFSET[c][1] for c in letters) / len(letters))


def hit(keys, x, y):
    if y >= ROW_Y[2] + 28:
        return "space" if SPACE[0] <= x < SPACE[0] + SPACE[2] else None
    row = 0 if y < ROW_Y[0] + 28 else 1 if y < ROW_Y[1] + 28 else 2
    letters = ROWS[row]
    xs = [keys[c][0] for c in letters]
    if row == 2 and (x < xs[0] - PITCH / 2 or x >= xs[-1] + PITCH / 2):
        return None
    return min(letters, key=lambda c: abs(keys[c][0] - x))


def sample_letter(rng, keys, ch):
    cx, cy, row = keys[ch]
    ox, oy = OFFSET[ch] if same_place(ch) else row_mean(row)
    sx, sy = ROW_SD[row]
    for _ in range(20):
        x, y = rng.gauss(cx + ox, sx), max(rng.gauss(cy + oy, sy), TOP)
        k = hit(keys, x, y)
        if k is not None:
            return x, y, k
    return cx, cy, ch


def sample_space(rng, keys, force):
    for _ in range(20):
        x, y = rng.gauss(SPACE_MU[0], SPACE_SD[0]), rng.gauss(SPACE_MU[1], SPACE_SD[1])
        k = hit(keys, x, y)
        if k == "space" or (not force and k is not None):
            return x, y, k
    return SPACE[0] + SPACE[2] / 2, SPACE[1] + SPACE[3] / 2, "space"


def sentences():
    word = re.compile(f"^[{ALPHABET}]+$")
    rows = []
    opener = bz2.open if source.endswith(".bz2") else open
    for line in opener(source, "rt", encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 4 or parts[3] in ("", "\\N") or int(parts[0]) % HELD_OUT:
            continue
        text = unicodedata.normalize("NFC", parts[2])
        if "'" in text or "’" in text or "-" in text:
            continue
        cased = re.sub(r"[.,!?;:\"()“”‘»«–—…]", " ", text).split()
        ws = [lower(w) for w in cased]
        if 3 <= len(ws) <= 14 and all(word.match(w) for w in ws):
            rows.append((parts[0], parts[3], cased, ws))
    print("tr", len({r[1] for r in rows}), "contributors,", len(rows), "eligible sentences")
    rng = random.Random(SEEDS[0])
    rng.shuffle(rows)
    return rows[:2300]


keys = centres(ROWS, PITCH)
rng = random.Random(SEEDS[1])
rows = sentences()
tsv = []
for name, part in (("dev", rows[:300]), ("test", rows[300:2300])):
    path = os.path.join(out_dir, "tr" + (".jsonl" if name == "test" else "-dev.jsonl"))
    with open(path, "w") as f:
        for j, (sid, owner, cased, ws) in enumerate(part):
            taps, typed, want, ends, shown = [], [], [], [], []
            for i, (w, cw) in enumerate(zip(ws, cased)):
                for ch, cc in zip(w, cw):
                    x, y, k = sample_letter(rng, keys, ch.translate(HELD))
                    taps.append([round(x, 2), round(y, 2)]); typed.append(" " if k == "space" else k); want.append(ch)
                    shown.append(" " if k == "space" else (upper(k) if cc != lower(cc) else k))
                ends.append(len(taps))
                last = i == len(ws) - 1
                if not last and rng.random() < SPACE_OMIT:
                    continue
                x, y, k = sample_space(rng, keys, last)
                taps.append([round(x, 2), round(y, 2)]); typed.append(" " if k == "space" else k); want.append(" ")
                shown.append(" " if k == "space" else k)
            f.write(json.dumps({"id": f"tr-{name}-{j}", "intended": " ".join(ws), "typed": "".join(typed),
                                "taps": taps, "want": "".join(want), "ends": ends, "ios_shared": ""}, ensure_ascii=False, separators=(",", ":")) + "\n")
            if name == "test":
                tsv.append("\t".join([sid, owner, " ".join(cased), "".join(shown), " ".join(f"{x},{y}" for x, y in taps)]))
with open(os.path.join(out_dir, "tr.tsv.gz"), "wb") as raw, gzip.GzipFile("", "wb", fileobj=raw, mtime=0) as g:
    g.write(("\n".join(tsv) + "\n").encode("utf-8"))
print("tr", len(rows), "sentences;", len(tsv), "test rows")
