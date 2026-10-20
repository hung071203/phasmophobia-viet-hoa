import sys
import UnityPy

GAME_DATA = r"D:/Games/Phasmophobia v0.19.0.0 Online/Phasmophobia_Data"
KEYWORDS = ["Français", "English_EULA", "configurar voz"]

env = UnityPy.load(f"{GAME_DATA}/resources.assets")

for obj in env.objects:
    if obj.type.name not in ("TextAsset", "MonoBehaviour"):
        continue
    try:
        data = obj.read()
    except Exception as e:
        continue
    name = getattr(data, "m_Name", "") or ""
    raw = None
    if obj.type.name == "TextAsset":
        raw = data.m_Script if isinstance(data.m_Script, (bytes, str)) else None
    else:
        raw = str(getattr(data, "__dict__", ""))[:20000]
    if raw is None:
        continue
    text = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else raw
    hits = [k for k in KEYWORDS if k in text]
    if hits:
        print(f"path_id={obj.path_id} type={obj.type.name} name={name!r} hits={hits} len={len(text)}")
        sys.stdout.flush()
