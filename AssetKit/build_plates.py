"""Vehicle kit, step 4: number plates.  python build_plates.py ../Assets
Each vehicle in the game gets one of these at random. A jeepney's part holds its front and back plate, so they always match.
Black on yellow, 2000 series: public utility vehicle. The numbers are made up."""
import os, sys, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); JEEPNEYS, TRICYCLES = 40, 24; COLS, CW, CH, W, H = 8, 256, 88, 2048, 1024; Q = 6
def numbers(n, seed=2000):
    r = random.Random(seed); bad = ("ASS", "GAG", "TAE", "KKK", "SEX", "FUK", "FUC", "FAG", "FAT", "GAY", "TIT", "CUM", "DIE", "PUT", "PUK", "TNG", "NPA", "PNP", "AFP", "GOD", "HIV", "WTF", "POO", "PEE", "BRA", "TAN"); out = []
    while len(out) < n:
        t = r.choice("CDNPTUWXZ") + r.choice("ABCDEFGHJKLMNPRSTUVWXYZ") + r.choice("ABCDEFGHJKLMNPRSTUVWXYZ"); k = f"{t} {r.randint(101, 989)}"
        if t not in bad and k not in out: out.append(k)
    return out
FONT = f"{HERE}/fonts/barlow-semibold.ttf"
def face(text):
    """One plate as black (255) on nothing."""
    im = Image.new("L", (CW * Q, CH * Q)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 56 * Q); top, h = 13 * Q, 41 * Q; x = 19 * Q
    cells_ = [(c, 31.5 * Q) for c in text[:3]] + [("*", 23 * Q)] + [(c, 31.5 * Q) for c in text[4:]]
    for c, adv in cells_:
        cx = x + adv / 2; x += adv
        if c == "*": k = 5.5 * Q; cy = top + h / 2; d.polygon([(cx - k, cy), (cx, cy - k), (cx + k, cy), (cx, cy + k)], 255); continue
        b = f.getbbox(c); g = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(g).text((-b[0], -b[1]), c, 255, f); w = 7 * Q if c in "1I" and False else min(27 * Q, g.width * 1.12)
        g = g.resize((int(w), h), 1); im.paste(g, (int(cx - w / 2), top))
    d.rounded_rectangle((2.5 * Q, 2.5 * Q, 253.5 * Q, 85.5 * Q), 8 * Q, outline=255, width=int(3.4 * Q))
    f = ImageFont.truetype(FONT, int(15.5 * Q)); t = "PHILIPPINES 2000"; sp = 3.1 * Q; n = sum(f.getlength(c) for c in t) + sp * (len(t) - 1); x = 128 * Q - n / 2
    for c in t: d.text((x, 69.5 * Q), c, 255, f, anchor="lm"); x += f.getlength(c) + sp
    return im.resize((CW, CH), 1)
def sheet(out, list_):
    ink = Image.new("L", (W, H))
    for k, t in enumerate(list_): ink.paste(face(t), (k % COLS * CW, k // COLS * CH))
    r = np.random.default_rng(4); a = np.array(ink, float)[..., None] / 255; g = np.array(Image.fromarray((r.random((64, 128)) * 255).astype(np.uint8)).resize((W, H), 3), float)[..., None] / 255
    rgb = np.array((253, 196, 8)) * (1 - a) + np.array((14, 14, 14)) * a; rgb = rgb * (.90 + .10 * g) + np.array((84, 72, 58)) * .07 * (1 - g)
    os.makedirs(out, exist_ok=True); Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).save(f"{out}/BYHPlateSheet_BaseColor.png")
    z = Image.new("L", (W, H)); Image.merge("RGBA", (z, z, z, Image.new("L", (W, H), 120))).save(f"{out}/BYHPlateSheet_MaskMap.png")
    b = np.array(ink.filter(ImageFilter.GaussianBlur(1)), float) / 255 * 3; gx, gy = np.gradient(b, axis=1), np.gradient(b, axis=0); n = np.dstack((-gx, gy, np.ones_like(gx))); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray((n * 127.5 + 127.5).clip(0, 255).astype(np.uint8)).save(f"{out}/BYHPlateSheet_Normal.png")
def part(name, k, quads):
    import bpy
    u0, u1 = (k % COLS * CW + 1) / W, ((k % COLS + 1) * CW - 1) / W; v1, v0 = 1 - (k // COLS * CH + 1) / H, 1 - ((k // COLS + 1) * CH - 1) / H; P, F, UV = [], [], []
    for x0, x1, y, z0, z1 in quads:                     # x0 is the reader's left
        n = len(P); P += [(x0 * 100, y * 100, z0 * 100), (x1 * 100, y * 100, z0 * 100), (x1 * 100, y * 100, z1 * 100), (x0 * 100, y * 100, z1 * 100)]; F.append((n, n + 1, n + 2, n + 3)); UV += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    me = bpy.data.meshes.new(name); me.from_pydata(P, [], F); l = me.uv_layers.new(name="UVMap")
    for i, uv in enumerate(UV): l.data[i].uv = uv
    me.materials.append(bpy.data.materials.new(name)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
FRONT, BACK, SIDECAR = (-.22, .30, -3.506, .40, .58), (.86, .52, 3.256, .46, .55), (-.10, -.40, .866, .56, .68)      # over the blank plates in build_kit.py
if __name__ == "__main__":
    import bpy; from build_kit import export
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.scale_length = .01; all_ = numbers(JEEPNEYS + TRICYCLES); sheet(f"{out}/BYHPlateSheet", all_)
    for k in range(len(all_)):
        j = k < JEEPNEYS; name = f"BYHPlate{'J' if j else 'T'}{(k if j else k - JEEPNEYS) + 1:02d}"; o = part(name, k, (FRONT, BACK) if j else (SIDECAR,)); d = f"{out}/{name}"; os.makedirs(d, exist_ok=True); export(f"{d}/{name}.fbx", [o], {"MESH"}, True); bpy.data.objects.remove(o)
        json.dump({"sharedAssets": {f"*{{Model}}/_{m}": f"../BYHPlateSheet/BYHPlateSheet_{t}.png" for m, t in (("BaseColorMap", "BaseColor"), ("NormalMap", "Normal"), ("MaskMap", "MaskMap"))}}, open(f"{d}/settings.json", "w"), indent=2)
    print(len(all_), "plates:", ", ".join(all_[:6]), "...")
