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

import fontfix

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


GAME_ROOT = None  # folder with GameAssembly.dll; needed to read TextMeshPro font assets
_font_nodes = {}


def set_game_root(path):
    global GAME_ROOT
    GAME_ROOT = path
    _font_nodes.clear()


def _tmp_font_nodes(env):
    """Type tree of TMP_FontAsset, generated from the game's own il2cpp metadata."""
    if "nodes" not in _font_nodes:
        from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode

        if not GAME_ROOT:
            raise RuntimeError("Chưa biết thư mục game.")
        version = next(iter(env.files.values())).unity_version
        gen = TypeTreeGenerator(version)
        gen.load_local_game(GAME_ROOT)
        # (get_nodes_up appends ".dll" to the assembly name, which il2cpp builds do not have)
        base = gen.get_nodes("Unity.TextMeshPro", "TMPro.TMP_FontAsset")
        _font_nodes["nodes"] = TypeTreeNode.from_list([
            TypeTreeNode(b.m_Level, b.m_Type, b.m_Name, 0, 0, m_MetaFlag=b.m_MetaFlag) for b in base])
    return _font_nodes["nodes"]


def _make_texture_readable(tex_obj):
    """Set Read/Write on a texture. Unity then wants its pixels inside the asset file rather than
    in the .resS stream, so copy them in from the stream first."""
    td = tex_obj.read_typetree()
    if td["m_IsReadable"]:
        return
    stream = td["m_StreamData"]
    if stream["size"]:
        path = os.path.join(GAME_ROOT, "Phasmophobia_Data", os.path.basename(stream["path"]))
        with open(path, "rb") as f:
            f.seek(stream["offset"])
            pixels = f.read(stream["size"])
        if len(pixels) != stream["size"]:
            raise RuntimeError("Không đọc đủ dữ liệu texture.")
        td["image data"] = pixels
        td["m_StreamData"] = {"offset": 0, "size": 0, "path": ""}
    td["m_IsReadable"] = True
    tex_obj.save_typetree(td)


def make_fonts_dynamic(env):
    """Turn static TextMeshPro font assets into dynamic ones backed by the game's own TTF.

    A static atlas only holds the glyphs baked in at build time, so a Vietnamese letter it lacks
    falls back to some other font (thin, pale, misplaced marks). A dynamic asset draws the missing
    letter on demand from the (now patched) font file, at the same size as the baked ones.
    Returns how many font assets were converted.
    """
    fonts = {}
    for obj in env.objects:
        if obj.type.name == "Font":
            fonts[obj.read().m_Name] = obj.path_id
    if not fonts:
        return 0
    nodes = _tmp_font_nodes(env)
    by_id = None
    script_class = {}
    converted = 0
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        try:
            ref = obj.read(check_read=False).m_Script
            key = (ref.m_FileID, ref.m_PathID)
            if key not in script_class:
                script_class[key] = ref.read().m_ClassName
            if script_class[key] != "TMP_FontAsset":
                continue
            d = obj.read_typetree(nodes)
            if d["m_AtlasPopulationMode"] != 0 or d["m_SourceFontFile"]["m_PathID"] or not d["m_GlyphTable"]:
                continue
            face = d["m_FaceInfo"]
            name = f'{face["m_FamilyName"]}-{face["m_StyleName"]}'.replace(" ", "")
            font_id = fonts.get(name)
            if not font_id:
                continue
            if by_id is None:
                by_id = {o.path_id: o for o in env.objects}
            atlases = [t for t in d["m_AtlasTextures"] if t["m_FileID"] == 0 and t["m_PathID"] in by_id]
            if not atlases:
                continue
            for t in atlases:  # the font engine writes new glyphs into the atlas, so it must be readable
                _make_texture_readable(by_id[t["m_PathID"]])
            d["m_AtlasPopulationMode"] = 1
            d["m_IsMultiAtlasTexturesEnabled"] = True  # the baked atlas has little room: let it grow
            d["m_SourceFontFile"] = {"m_FileID": 0, "m_PathID": font_id}
            obj.save_typetree(d, nodes)
            converted += 1
        except Exception:
            continue
    return converted


def patch_fonts(env):
    """Add the missing Vietnamese glyphs to every font in `env`. Returns how many fonts changed."""
    changed = 0
    for obj in env.objects:
        if obj.type.name != "Font":
            continue
        try:
            font = obj.read()
            if not font.m_FontData:
                continue
            new = fontfix.patch_ttf(bytes(font.m_FontData))
            if new:
                font.m_FontData = new
                font.save()
                changed += 1
        except Exception:
            continue  # leave this font as the game shipped it
    return changed


def repack(original_path, csv_text, out_path):
    """Write a copy of the original resources.assets with the new localisation text and fonts."""
    env = UnityPy.load(original_path)
    data = _localisation_obj(env).read()
    data.m_Script = csv_text
    data.save()
    fonts = patch_fonts(env)
    dynamic = make_fonts_dynamic(env)
    with open(out_path, "wb") as f:
        f.write(env.file.save())
    return fonts, dynamic


def patch_fonts_file(original_path, out_path):
    """Patch the fonts of another game file. Writes out_path only if a font changed."""
    env = UnityPy.load(original_path)
    changed = patch_fonts(env) + make_fonts_dynamic(env)
    if changed:
        with open(out_path, "wb") as f:
            f.write(env.file.save())
    return changed


def has_fonts(path):
    """Cheap check: does this assets file contain Font objects?"""
    try:
        return any(o.type.name == "Font" for o in UnityPy.load(path).objects)
    except Exception:
        return False


def build_vietnamese(original_path, translations_dir, out_path):
    """Full pipeline: original resources.assets + translations -> out_path."""
    src_text = extract_localisation(original_path)
    csv_text, report = build_csv(src_text, translations_dir)
    fonts, dynamic = repack(original_path, csv_text, out_path)
    return f"{report} Font đã bổ sung glyph: {fonts}, font chuyển sang dynamic: {dynamic}."
