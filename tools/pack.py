"""Puts the mod together the way players get it: python pack.py BUILD IMPORTED OUT
BUILD: Mod/bin/Release. IMPORTED: the game's ImportedData folder after ImportHelper has run. OUT: a new folder, best called Biyahe."""
import os, re, shutil, sys

build, imported, out = sys.argv[1:4]
if os.path.exists(out): sys.exit(f"{out} is there already: give a new folder")
shutil.copytree(build, out)
n = {}
for folder, _, files in os.walk(imported):
    for f in files:
        if not f.startswith("BYH"): continue
        to = os.path.join(out, "Models", re.match(r"BYH[A-Za-z]+\d*", f).group(0)); os.makedirs(to, exist_ok=True)
        shutil.copyfile(os.path.join(folder, f), os.path.join(to, f)); n[f.rsplit(".", 1)[1]] = n.get(f.rsplit(".", 1)[1], 0) + 1
lone = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(out, "Models")) for f in fs if not f.endswith(".cid") and f + ".cid" not in fs]
if lone: sys.exit("without their .cid: " + ", ".join(lone[:5]))
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
print(n, f"{size / 1e6:.0f} MB")
if n.get("Geometry") != 88: sys.exit("88 models expected: 8 vehicles in three detail levels and 64 number plates")
