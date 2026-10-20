import sys, os, UnityPy

GAME_DATA = r"D:/Games/Phasmophobia v0.19.0.0 Online/Phasmophobia_Data"
SRC = f"{GAME_DATA}/resources.assets"
LOC_PATH_ID = 3672
OUT_DIR = "out"

# usage: python repack.py <localisation.csv>
csv_path = sys.argv[1]
with open(csv_path, "rb") as f:
    payload = f.read()

env = UnityPy.load(SRC)
done = False
for obj in env.objects:
    if obj.path_id == LOC_PATH_ID and obj.type.name == "TextAsset":
        data = obj.read()
        data.m_Script = payload.decode("utf-8")
        data.save()
        done = True
        break

if not done:
    sys.exit("localisation TextAsset not found")

os.makedirs(OUT_DIR, exist_ok=True)
out_path = os.path.join(OUT_DIR, "resources.assets")
with open(out_path, "wb") as f:
    f.write(env.file.save())
print("written", out_path, os.path.getsize(out_path))
