import UnityPy, glob, os
GD = r"D:/Games/Phasmophobia v0.19.0.0 Online/Phasmophobia_Data"
want = {0x1A1: "ơ", 0x1B0: "ư", 0x111: "đ", 0x1EA1: "ạ", 0x1EBF: "ế", 0x1EE5: "ụ"}
for fn in sorted(glob.glob(GD + "/*.assets")):
    try:
        env = UnityPy.load(fn)
    except Exception as e:
        print(os.path.basename(fn), "load fail", e, flush=True); continue
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            d = o.read_typetree()
        except Exception:
            continue
        if not isinstance(d, dict) or "m_GlyphTable" not in d:
            continue
        cps = {g.get("m_Unicode") for g in d["m_GlyphTable"]}
        print(os.path.basename(fn), o.path_id, d.get("m_Name"), "glyphs", len(cps),
              "missing_vi", [want[c] for c in want if c not in cps], flush=True)
print("DONE", flush=True)
