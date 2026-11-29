"""Build the Vietnamese resources.assets from the original game file.

Same steps as extract.py, build_csv.py and repack.py, in one place, so the
installer can run them without the project folder around it.
"""
import csv
import glob
import io
import os
from collections import defaultdict

import UnityPy

LOC_NAME = "localisation"  # TextAsset in resources.assets (path ID changes between game updates)
TARGET_COL = "ca"  # Catalan slot (enum 26) is replaced by Vietnamese


def _localisation_obj(env):
    for obj in env.objects:
        if obj.type.name == "TextAsset" and obj.read().m_Name == LOC_NAME:
            return obj
    raise RuntimeError("Không tìm thấy TextAsset localisation trong resources.assets.")


def extract_localisation(original_path):
    """Return the localisation CSV text from the original resources.assets."""
    s = _localisation_obj(UnityPy.load(original_path)).read().m_Script
    data = s.encode("utf-8", "surrogateescape") if isinstance(s, str) else s
    return data.decode("utf-8")


def _parse_tsv(path, known_ids):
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
    if current:
        records.append(current)
    return [(rid, text.replace("\\n", "\n")) for rid, text in records]


def build_csv(src_text, translations_dir):
    """Apply the Vietnamese translations to the `ca` column.

    Returns (csv_text, report). Raises if the header or row count changes, or if
    any column other than the target one differs after re-parsing.
    """
    src_rows = list(csv.reader(io.StringIO(src_text)))
    header = src_rows[0]
    rows = src_rows[1:]
    col = header.index(TARGET_COL)
    ids_in_csv = [r[0] for r in rows]
    known_ids = set(ids_in_csv)

    translations = []
    for path in sorted(glob.glob(os.path.join(translations_dir, "vi_*.tsv"))):
        translations.extend(_parse_tsv(path, known_ids))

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
                mismatch.append(rid)
            r[col] = text
            applied += 1

    out = io.StringIO()
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    csv_text = out.getvalue()

    # Verify: header and row count kept, and only the target column changed.
    back = list(csv.reader(io.StringIO(csv_text)))
    if back[0] != header:
        raise RuntimeError("Lỗi kiểm tra: header CSV bị thay đổi.")
    if len(back) != len(src_rows):
        raise RuntimeError("Lỗi kiểm tra: số dòng CSV bị thay đổi.")
    for a, b in zip(src_rows[1:], back[1:]):
        for i, (x, y) in enumerate(zip(a, b)):
            if i != col and x != y:
                raise RuntimeError(f"Lỗi kiểm tra: cột {header[i]} bị thay đổi ngoài ý muốn.")

    report = (
        f"Đã áp dụng {applied}/{len(rows)} dòng. "
        f"Lệch số dòng xuống dòng: {len(mismatch)}. "
        f"Khóa không khớp: {len(unknown)}."
    )
    return csv_text, report


def repack(original_path, csv_text, out_path):
    """Write a copy of the original resources.assets with the new localisation text."""
    env = UnityPy.load(original_path)
    data = _localisation_obj(env).read()
    data.m_Script = csv_text
    data.save()
    with open(out_path, "wb") as f:
        f.write(env.file.save())


def build_vietnamese(original_path, translations_dir, out_path):
    """Full pipeline: original resources.assets + translations -> out_path."""
    src_text = extract_localisation(original_path)
    csv_text, report = build_csv(src_text, translations_dir)
    repack(original_path, csv_text, out_path)
    return report
