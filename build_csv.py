import csv
import glob
import io
import os
import sys
from collections import defaultdict

SRC = "extracted/localisation.bin"
OUT_CSV = "out/localisation_vi.csv"
TARGET_COL = "ca"  # Catalan slot (enum 26) is replaced by Vietnamese

with open(SRC, encoding="utf-8", newline="") as f:
    src_rows = list(csv.reader(io.StringIO(f.read())))

header = src_rows[0]
rows = src_rows[1:]
col = header.index(TARGET_COL)
ids_in_csv = [r[0] for r in rows]
known_ids = set(ids_in_csv)


def parse_tsv(path):
    """Parse a translation file into (id, text) records.

    A record starts with a line whose first token is a known ID followed by a tab.
    Any other line is a continuation segment of the previous record, joined with a
    real newline (the original CSV fields contain real newlines).
    """
    records = []
    current = None
    with open(path, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    while lines and lines[-1] == "":
        lines.pop()
    if True:
        for raw in lines:
            line = raw.rstrip("\r")
            head, sep, rest = line.partition("\t")
            if sep and head in known_ids:
                if current:
                    records.append(current)
                current = [head, rest]
            elif current is not None:
                seg = line.replace("\t", "")
                if seg.strip() == "":
                    seg = " "
                current[1] += "\n" + seg
            elif line.strip():
                print("skipping stray line:", path, repr(line[:60]))
    if current:
        records.append(current)
    out = []
    for rid, text in records:
        if text is None:
            continue
        out.append((rid, text.replace("\\n", "\n")))
    return out


translations = []
for path in sorted(glob.glob("translations/vi_*.tsv")):
    recs = parse_tsv(path)
    print(f"{os.path.basename(path)}: {len(recs)} records")
    translations.extend(recs)

# Map the k-th translation of an ID to the k-th CSV row with that ID.
csv_occ = defaultdict(list)
for i, rid in enumerate(ids_in_csv):
    csv_occ[rid].append(i)

tr_occ = defaultdict(list)
for rid, text in translations:
    tr_occ[rid].append(text)

applied = 0
unknown = []
mismatch = []
for rid, texts in tr_occ.items():
    slots = csv_occ.get(rid, [])
    if not slots:
        unknown.append(rid)
        continue
    for k, text in enumerate(texts):
        if k >= len(slots):
            unknown.append(f"{rid}#extra{k}")
            continue
        r = rows[slots[k]]
        en = r[1]
        if en.count("\n") != text.count("\n"):
            mismatch.append((rid, en.count("\n") + 1, text.count("\n") + 1))
        r[col] = text
        applied += 1

missing = [rid for rid in ids_in_csv if rid not in tr_occ]
missing_rows = sum(len(csv_occ[r]) for r in set(missing))

print("applied:", applied, "of", len(rows))
print("unknown/extra IDs in translations:", unknown)
print("rows still using original text:", missing_rows, sorted(set(missing))[:40])
print("segment-count mismatches:", len(mismatch))
for m in mismatch[:40]:
    print("   ", m)

os.makedirs("out", exist_ok=True)
with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
print("written", OUT_CSV, os.path.getsize(OUT_CSV))

# Verify: every column except the target must be unchanged after re-parse.
with open(OUT_CSV, encoding="utf-8", newline="") as f:
    back = list(csv.reader(io.StringIO(f.read())))
assert back[0] == header, "header changed"
assert len(back) == len(src_rows), "row count changed"
bad = 0
for a, b in zip(src_rows[1:], back[1:]):
    for i, (x, y) in enumerate(zip(a, b)):
        if i != col and x != y:
            bad += 1
print("non-target cell differences:", bad)
