import csv
import io
import os

SRC = "extracted/localisation.bin"
B = 350

with open(SRC, encoding="utf-8", newline="") as f:
    rows = list(csv.reader(io.StringIO(f.read())))[1:]

os.makedirs("batches", exist_ok=True)
for i in range(0, len(rows), B):
    chunk = rows[i:i + B]
    path = f"batches/en_{i // B:02d}.tsv"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in chunk:
            f.write(r[0] + "\t" + r[1].replace("\r", "").replace("\n", "\\n") + "\n")
    print(path, len(chunk), chunk[0][0], "->", chunk[-1][0])
