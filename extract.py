import UnityPy, os
GAME_DATA = r"D:/Games/Phasmophobia v0.19.0.0 Online/Phasmophobia_Data"
env = UnityPy.load(f"{GAME_DATA}/resources.assets")
os.makedirs("extracted", exist_ok=True)
for obj in env.objects:
    if obj.path_id == 3672 and obj.type.name == "TextAsset":
        data = obj.read()
        s = data.m_Script
        out = s.encode("utf-8", "surrogateescape") if isinstance(s, str) else s
        with open("extracted/localisation.bin", "wb") as f:
            f.write(out)
        print("written", len(out))
