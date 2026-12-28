"""Vehicle kit, step 1: one 2048 atlas for every jeepney and tricycle.  python build_atlas.py
Look taken from the author's own photographs (archondigital.com/buhayjeepney): bare stainless, embossed panels, hand-lettered signs.
ControlMask: R = body paint, G = second colour. The game tints those areas, so one model comes in many colours."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f"{HERE}/atlas"; os.makedirs(OUT, exist_ok=True); N = 2048
FN = lambda f, s: ImageFont.truetype(f"{HERE}/fonts/{f}.ttf", max(6, int(s)))
base = Image.new("RGB", (N, N), (120, 120, 120)); ctrl = Image.new("RGB", (N, N)); emis = Image.new("RGB", (N, N))
met, glo, hgt, wear = (Image.new("L", (N, N), v) for v in (0, 90, 128, 0))      # wear: how much grime a spot takes
db, dc, de, dm, dg, dh, dw = map(ImageDraw.Draw, (base, ctrl, emis, met, glo, hgt, wear)); cells = {}
def cell(name, x, y, w, h, col, tint=0, metal=0, gloss=90, glow=None, grime=90):
    b = (x, y, x + w - 1, y + h - 1); db.rectangle(b, col); dm.rectangle(b, metal); dg.rectangle(b, gloss); dw.rectangle(b, grime)
    if tint: dc.rectangle(b, ((255, 0, 0), (0, 255, 0))[tint - 1])
    if glow: de.rectangle(b, glow)
    cells[name] = [x + 4, y + 4, x + w - 5, y + h - 5]; return b
rng = np.random.default_rng(7); R = random.Random(5)
def noise(w, h, s, sx=None):
    a = rng.random((max(2, h // s), max(2, w // (sx or s)))); return np.array(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), 3), float) / 255
STEEL, PAINT = (188, 191, 193), (212, 212, 210)
# --- plain materials
FLAT = [("chrome", (206, 209, 212), 0, 245, 232, 20), ("tube", (196, 199, 202), 0, 240, 214, 40), ("dark", (24, 24, 26), 0, 0, 60, 60), ("rubber", (33, 32, 31), 0, 0, 45, 160), ("vinyl", (104, 30, 28), 0, 0, 135, 50), ("vinyl2", (34, 44, 66), 0, 0, 135, 50),
        ("floor", (92, 90, 86), 0, 120, 80, 200), ("engine", (92, 93, 95), 0, 190, 120, 200), ("paintp", PAINT, 1, 30, 200, 70), ("paint2p", PAINT, 2, 30, 200, 70), ("yellow", (244, 196, 22), 0, 0, 130, 60), ("canvas", (70, 66, 58), 0, 0, 120, 120),
        ("white", (226, 224, 216), 0, 0, 150, 60), ("red", (170, 22, 20), 0, 0, 190, 30), ("copper", (130, 96, 60), 0, 200, 120, 160), ("orange", (222, 110, 18), 0, 0, 190, 30)]
for i, (n, c, t, m, g, w) in enumerate(FLAT): cell(n, i * 128, 0, 128, 96, c, t, m, g, None, w)
# --- things that light up
cell("lamp", 0, 96, 128, 128, (232, 232, 224), 0, 60, 235, (255, 238, 205), 10)
for k in range(8): db.line((16 * k, 96, 16 * k, 223), (206, 208, 204), 2)
for i, (n, c, g) in enumerate((("tail", (150, 14, 12), (200, 10, 6)), ("amber", (222, 122, 16), (150, 70, 0)), ("neonblue", (120, 140, 255), (30, 50, 255)), ("neonred", (255, 110, 110), (255, 20, 30)), ("neongreen", (120, 240, 150), (10, 190, 60)))): cell(n, 128 + i * 64, 96, 64, 64, c, 0, 0, 220, g, 10)
cell("gauge", 128, 160, 192, 64, (20, 20, 22), 0, 0, 120, None, 10)
for x in (160, 224, 288): db.ellipse((x - 26, 166, x + 26, 218), (232, 228, 214)); db.line((x, 192, x + 14, 176), (200, 20, 20), 3); de.ellipse((x - 26, 166, x + 26, 218), (60, 52, 34))
cell("glass", 448, 96, 256, 128, (36, 44, 48), 0, 80, 240, None, 25); db.polygon([(500, 223), (580, 96), (630, 96), (550, 223)], (52, 62, 68))
b = cell("tread", 704, 96, 128, 128, (150, 152, 154), 0, 200, 130, None, 200)     # step plate
for y in range(100, 224, 16):
    for x in range(708, 830, 16): o = 8 if (y // 16) % 2 else 0; dh.line((x + o, y, x + o + 7, y + 7), 190, 3)
b = cell("tyre", 832, 96, 256, 128, (34, 33, 32), 0, 0, 45, None, 160)               # tread blocks round the tyre
for x in range(832, 1088, 16): dh.line((x, 96, x + 10, 138), 60, 4); dh.line((x + 10, 182, x, 224), 60, 4)
for y in (138, 160, 182): dh.line((832, y, 1088, y), 60, 4)
cell("hub", 1088, 96, 128, 128, (178, 180, 182), 0, 220, 170, None, 120)
for q in range(8): a = q * math.pi / 4; x, y = 1152 + 36 * math.cos(a), 160 + 36 * math.sin(a); db.ellipse((x - 7, y - 7, x + 7, y + 7), (30, 30, 32)); dm.ellipse((x - 7, y - 7, x + 7, y + 7), 0)
for q in range(6): a = q * math.pi / 3; x, y = 1152 + 17 * math.cos(a), 160 + 17 * math.sin(a); dh.ellipse((x - 4, y - 4, x + 4, y + 4), 230)
cell("fins", 1216, 96, 128, 128, (120, 121, 123), 0, 190, 120, None, 200)
for y in range(100, 224, 12): db.line((1216, y, 1343, y), (40, 40, 42), 5); dh.line((1216, y, 1343, y), 40, 5)
# --- sheet metal, 512 wide
def steel(name, x, y, w, h, val=1.0, grime=110):
    cell(name, x, y, w, h, STEEL, 0, 235, 186, None, grime); n = .9 + .1 * noise(w, h, 2, 90) + .06 * noise(w, h, 60)
    base.paste(Image.fromarray((np.array(STEEL) * val * n[..., None]).clip(0, 255).astype(np.uint8)), (x, y)); glo.paste(Image.fromarray((150 + 62 * noise(w, h, 40)).clip(0, 255).astype(np.uint8)), (x, y))
def bump(name, a):                       # height straight from an array, -1..1
    x0, y0, x1, y1 = cells[name]; x, y = x0 - 4, y0 - 4; hgt.paste(Image.fromarray((128 + 90 * a).clip(0, 255).astype(np.uint8)), (x, y))
steel("steel", 0, 224, 512, 256); bump("steel", .07 * (noise(512, 256, 44) - .5))
steel("quilt", 512, 224, 256, 256, 1.06, 40); q = np.mgrid[0:256, 0:256]; u, v = (q[0] + q[1]) / 64 * np.pi, (q[0] - q[1]) / 64 * np.pi; bump("quilt", .75 * (np.abs(np.sin(u) * np.sin(v)) ** .5 - .5))
steel("crumple", 768, 224, 256, 256, 1.08, 40)   # the hammered mirror sheet beside the back door
pts = rng.random((70, 2)) * 256; D = np.sqrt(((q[0][..., None] - pts[:, 0]) ** 2) + ((q[1][..., None] - pts[:, 1]) ** 2)); D.sort(-1); bump("crumple", np.clip((D[..., 1] - D[..., 0]) / 22, 0, 1) - .5)
def painted(name, x, y, w, h, tint):
    cell(name, x, y, w, h, PAINT, tint, 30, 196, None, 100); bump(name, .05 * (noise(w, h, 50) - .5))
painted("paint", 1024, 224, 512, 128, 1); painted("paint2", 1024, 352, 512, 128, 2)
def emboss(name, x, y, w, h, kind, tint=0):
    painted(name, x, y, w, h, tint) if tint else steel(name, x, y, w, h)
    m = Image.new("L", (w, h)); d = ImageDraw.Draw(m)
    if kind == "panel": d.rounded_rectangle((w * .16, h * .10, w * .84, h * .90), w * .2, outline=255, width=9)
    if kind == "arch":
        d.rounded_rectangle((w * .29, h * .07, w * .71, h * .33), h * .12, outline=255, width=5); d.text((w / 2, h * .155), "ESKINITA", 255, FN("bangers", h * .15), anchor="mm"); d.text((w / 2, h * .265), "SPECIAL", 255, FN("bangers", h * .09), anchor="mm")
        for s in (0, 1):
            for k in range(3): d.line([(w * (.08 + .025 * k) if not s else w * (.92 - .025 * k), h * .95), (w * (.13 + .03 * k) if not s else w * (.87 - .03 * k), h * .5), (w * .27 if not s else w * .73, h * (.17 + .07 * k))], 255, 5, "curve")
    if kind == "star":
        for cx in (w * .5,): d.polygon([(cx + (w * .3 if k % 2 == 0 else w * .13) * math.sin(k * math.pi / 5), h * .5 - (w * .3 if k % 2 == 0 else w * .13) * math.cos(k * math.pi / 5)) for k in range(10)], 255); d.ellipse((w * .1, h * .5 - w * .4, w * .9, h * .5 + w * .4), outline=255, width=6)
    bump(name, np.array(m.filter(ImageFilter.GaussianBlur(2.4)), float) / 255 * .9 - .1)
    sh = np.array(m.filter(ImageFilter.GaussianBlur(4)), float) / 255; x0, y0 = x, y; a = np.array(base.crop((x0, y0, x0 + w, y0 + h)), float) * (1 - .16 * sh[..., None]); base.paste(Image.fromarray(a.astype(np.uint8)), (x0, y0))
emboss("arch", 1536, 224, 512, 256, "arch"); emboss("panel", 0, 480, 256, 384, "panel", 1); emboss("panels", 256, 480, 256, 384, "panel"); emboss("star", 512, 480, 192, 192, "star"); emboss("star2", 512, 672, 192, 192, "star", 2)
# rolled-up plastic window sheet, with folds
cell("roll", 704, 480, 512, 96, (120, 112, 92), 0, 0, 215, None, 110); a = noise(512, 96, 8, 60); base.paste(Image.fromarray((np.array((132, 124, 100)) * (.45 + .9 * a[..., None])).clip(0, 255).astype(np.uint8)), (704, 480)); bump("roll", .9 * (a - .5))
cell("cloth", 704, 576, 256, 96, (60, 20, 26), 0, 0, 40, None, 60); a = .5 + .5 * np.sin(np.arange(256) / 256 * 28 * np.pi); a = np.tile(a, (96, 1)); base.paste(Image.fromarray((np.array((86, 26, 34)) * (.4 + .7 * a[..., None])).astype(np.uint8)), (704, 576)); bump("cloth", .8 * (a - .5))
cell("spokes", 960, 576, 96, 96, (24, 24, 26), 0, 0, 60)
# --- lettering, painted by hand: every letter sits a little differently
def hand(d2, xy, text, size, col, font="permanent-marker", jig=.03, anchor_w=None, sx=1.0):
    f = FN(font, size); W = f.getlength(text)
    if anchor_w and W > anchor_w: size *= anchor_w / W; f = FN(font, size); W = f.getlength(text)
    x = xy[0] - W / 2
    for ch in text: d2.text((x, xy[1] + R.uniform(-jig, jig) * size), ch, col, f, anchor="lm"); x += f.getlength(ch)
def sign(name, x, y, w, h, lines, fg, bg, font="permanent-marker", lit=0, border=None, jig=.03):
    cell(name, x, y, w, h, bg, 0, 0, 150, tuple(int(v * lit) for v in bg) if lit else None, 60)
    if border: db.rectangle((x + 5, y + 5, x + w - 6, y + h - 6), outline=border, width=4)
    for i, t in enumerate(lines):
        cy = y + h * (i + .5) / len(lines); hand(db, (x + w / 2, cy), t, h / len(lines) * .78, fg, font, jig, w * .9)
        if lit: hand(de, (x + w / 2, cy), t, h / len(lines) * .78, (0, 0, 0), font, 0, w * .9)
K, Y, WH = (22, 20, 18), (246, 200, 24), (238, 236, 228)
ROUTE = ["BACOOD     STOP & SHOP", "PUNTA·QUIAPO (BARBOSA) VIA STA.MESA", "SAN ANDRES BUKID   HERRAN   LEON GUINTO", "CUBAO     DIVISORIA"]
FRONT = ["BACOOD", "QUIAPO", "SAN ANDRES", "CUBAO"]
# The name over the windscreen: fat painted letters with an outline and a drop shadow, on a two-tone band
def header(name, x, y, w, h, text, font, fill, edge, shade, top, low):
    cell(name, x, y, w, h, low, 0, 40, 190, None, 60); o = Image.new("L", (w, h)); ImageDraw.Draw(o).pieslice((-w * .1, -h * .95, w * 1.1, h * .62), 0, 180, 255); base.paste(top, (x, y), o); f = FN(font, h * .70)
    if f.getlength(text) > w * .84: f = FN(font, h * .70 * w * .84 / f.getlength(text))
    q = f.getbbox(text, anchor="mm"); k_ = h * .74 / (q[3] - q[1]); f = FN(font, f.size * k_); q = f.getbbox(text, anchor="mm")
    if q[2] - q[0] > w * .84: f = FN(font, f.size * w * .84 / (q[2] - q[0])); q = f.getbbox(text, anchor="mm")
    c = (x + w / 2, y + h / 2 - (q[1] + q[3]) / 2); db.text((c[0] - 4, c[1] + 4), text, shade, f, anchor="mm", stroke_width=6, stroke_fill=shade); db.text(c, text, fill, f, anchor="mm", stroke_width=3, stroke_fill=edge)
    for sx in (x + 5, x + w - 30): db.polygon([(sx, y + 6), (sx + 24, y + 6), (sx + 24, y + h - 7), (sx, y + h - 7)], (30, 66, 130)); db.rectangle((sx, y + 6, sx + 24, y + h - 7), outline=(226, 228, 230), width=2)
HEAD = [("Katas ng Saudi", "lobster", (40, 44, 60), (222, 226, 226), (0, 112, 92), (240, 200, 50), (206, 210, 210)), ("Batang Quiapo", "knewave", (250, 240, 214), (150, 18, 24), (40, 12, 16), (238, 178, 34), (190, 34, 34)),
        ("Fast & Furious", "bangers", (255, 120, 24), (255, 238, 160), (120, 12, 16), (54, 58, 66), (22, 22, 26)), ("Hari ng Kalsada", "lobster", (255, 224, 90), (176, 12, 40), (30, 10, 60), (96, 30, 130), (222, 60, 96))]
for k, a in enumerate(HEAD): header(f"head{k}", 1344, 864 + 80 * k, 704, 80, *a)
# number five: plain red-orange board, narrow white capitals
cell("head4", 0, 1556, 704, 80, (228, 62, 22), 0, 0, 170, None, 60); f = FN("opensans-condensed", 66); db.text((352, 1596), "FIXING A BROKEN HEART", (255, 255, 252), f, anchor="mm"); q = f.getbbox("FIXING A BROKEN HEART", anchor="mm"); print("head4 text", q)
cell("spare0", 704, 1556, 320, 57, (18, 18, 16), 0, 0, 150, None, 60)
for k, t in enumerate(("IN GOD", "WE TRUST")):      # boards down either side of the windscreen
    x = 1792 + 96 * k; cell(f"trust{k}", x, 1184, 96, 448, (196, 38, 32), 0, 0, 170, None, 50); db.rectangle((x + 5, 1189, x + 90, 1626), outline=(240, 200, 60), width=3); st = 420 / len(t); [db.text((x + 48, 1198 + st * (q + .5)), ch, (250, 206, 40), FN("bangers", min(70, st * 1.02)), anchor="mm") for q, ch in enumerate(t)]
# A campaign tarpaulin reused as a tricycle's rain cover. The candidate is made up.
cell("tarp", 1024, 1472, 320, 192, (30, 80, 170), 0, 0, 190, None, 90); t = Image.new("RGB", (640, 600)); d = ImageDraw.Draw(t)
for y in range(600): d.line((0, y, 640, y), (int(24 + 60 * (1 - y / 600)), int(70 + 90 * (1 - y / 600)), int(150 + 70 * (1 - y / 600))))
d.ellipse((210, 40, 430, 290), (18, 52, 118)); d.ellipse((120, 250, 520, 620), (18, 52, 118)); d.rectangle((0, 330, 640, 600), (20, 58, 136)); d.ellipse((24, 300, 150, 426), (250, 208, 40))      # just a shadow of a man
for tx, xy, sz, c in (("IBOTO!", (87, 363), 44, (20, 40, 110)), ("KAGAWAD", (385, 372), 88, (250, 208, 40)), ("17  JUAN TAMAD", (320, 460), 94, WH), ("(PARTIDO PAUTANGNA)", (320, 545), 46, WH)): d.text(xy, tx, c, FN("bangers", sz), anchor="mm")
w_ = noise(320, 192, 11, 34); t = np.array(t.resize((320, 192), 1), float) * (.86 + .28 * w_[..., None]); base.paste(Image.fromarray(t.clip(0, 255).astype(np.uint8)), (1024, 1472)); bump("tarp", .7 * (w_ - .5))
cell("num17", 1920, 1664, 128, 96, (24, 24, 26), 0, 0, 190, None, 40); db.text((1984, 1712), "17", (240, 240, 240), FN("bangers", 78), anchor="mm")
cell("sack", 1920, 1760, 128, 96, (196, 192, 180), 0, 0, 110, None, 160); w_ = noise(128, 96, 9); base.paste(Image.fromarray((np.array((206, 202, 190)) * (.6 + .5 * w_[..., None])).clip(0, 255).astype(np.uint8)), (1920, 1760)); bump("sack", .9 * (w_ - .5)); db.rectangle((1950, 1790, 1976, 1800), (206, 60, 36))
cell("ply", 1920, 1856, 128, 96, (128, 98, 64), 0, 0, 70, None, 200)
for k, (nm, c, ln) in enumerate((("body116", (24, 22, 20), (("KANTODA", 40, 26), ("116", 100, 84), ("STA. MESA", 162, 26))), ("body0143", (14, 104, 74), (("MAYNILA", 44, 40), ("0143", 122, 92))))):
    x = 1216 + 240 * k; cell(nm, x, 1184, 240, 190, WH, 0, 0, 150, None, 60); db.rectangle((x + 6, 1190, x + 233, 1367), outline=((190, 20, 20), c)[k], width=5); [db.text((x + 120, 1184 + yy), t, ((190, 20, 20) if k == 0 and sz < 50 else c), FN("anton", sz), anchor="mm") for t, yy, sz in ln]
# route painted below the windscreen (only some have it), and the orange blocks around it
sign("strip0", 704, 1184, 512, 64, ["BACOOD  -  STOP & SHOP"], K, Y, "permanent-marker"); sign("strip3", 704, 1248, 512, 64, ["CUBAO  -  DIVISORIA"], K, Y, "knewave")
cell("deco", 704, 1312, 512, 72, (22, 22, 24), 0, 0, 190, None, 40)
for a_, b_ in ((0, 104), (150, 262), (312, 430)): db.rectangle((704 + a_, 1312, 704 + b_, 1356), (236, 108, 44), (226, 226, 220), 3)
db.rectangle((704, 1344, 1134, 1370), (242, 138, 84)); db.rectangle((704, 1370, 1134, 1383), (196, 34, 28))
sign("route4", 640, 1880, 896, 72, ["PARANG – CUBAO   STOP & SHOP"], K, Y, "bangers")
# Banners as seen on real jeepneys: text, letter, ground, font
BANNER = dict(heart=("FIXING A BROKEN HEART", (255, 255, 252), (228, 62, 22), "opensans-condensed"), bonjovi=("JON BON JOVI", WH, (22, 22, 26), "knewave"), saudi=("Katas ng Saudi", Y, (12, 92, 52), "lobster"), dubai=("Katas ng Dubai", WH, (24, 56, 124), "lobster"),
              driver=("BASTA DRIVER, SWEET LOVER.", K, Y, "bangers"), jestoni=("JESTONI", (255, 236, 90), (190, 24, 24), "bangers"), hari=("Hari ng Kalsada", Y, (70, 14, 84), "lobster"), quiapo=("BATANG QUIAPO", WH, (126, 14, 22), "knewave"),
              hudas=("GOD KNOWS HUDAS NOT PAY", (170, 14, 14), WH, "permanent-marker"), fast=("FAST & FURIOUS", (255, 120, 20), (20, 20, 24), "bangers"))
for k, (b_, (t, f_, g_, o_)) in enumerate(BANNER.items()): sign("ban_" + b_, k % 3 * 640, 1664 + k // 3 * 72, 640, 72, [t], f_, g_, o_, 0, None, .02 if o_ == "permanent-marker" else 0)
for k, (b_, l_, f_, o_) in enumerate((("driver", ["BASTA", "DRIVER", "SWEET LOVER"], WH, "knewave"), ("bonjovi", ["JON", "BON", "JOVI"], Y, "knewave"), ("hudas", ["GOD KNOWS", "HUDAS", "NOT PAY"], WH, "bangers"), ("jestoni", ["JES", "TO", "NI"], (240, 60, 40), "bangers"))): sign("flap_" + b_, k * 192, 1472 + 488, 192, 88, l_, f_, (28, 28, 28), o_, 0, None, 0)
for i in range(4):
    sign(f"route{i}", 0, 864 + 80 * i, 896, 80, [ROUTE[i]], K, Y, ("bangers", "permanent-marker", "knewave", "bangers")[i])
# The boards behind the glass: hand painted, two bands of colour, one or two places. Letters are stretched to fill the board, as the sign painters do.
exec(open(f"{HERE}/boards.py").read())
def board(name, x, y, w, h, top, low, lines):
    cell(name, x, y, w, h, top, 0, 0, 165, None, 40); im = Image.new("RGB", (w * 4, h * 4), top); d = ImageDraw.Draw(im); d.rectangle((0, h * 4 * BAND, w * 4, h * 4), low)
    y0 = h * 4 * .10
    for t, ink, share in lines:
        hh = int(h * 4 * .80 * share); f = FN("londrina-black", 400); q = f.getbbox(t); m = Image.new("L", (q[2] - q[0], q[3] - q[1])); ImageDraw.Draw(m).text((-q[0], -q[1]), t, 255, f)
        q = f.getbbox("H"); m = m.resize((int(min(w * 4 * .88, m.width * (hh - 14) / (q[3] - q[1]) / 1.0)), int(m.height * (hh - 14) / (q[3] - q[1])))); im.paste(ink, (int((w * 4 - m.width) / 2), int(y0)), m); y0 += hh
    base.paste(im.resize((w, h), 1), (x, y))
for i, b_ in enumerate(BOARDS): board(f"front{i}", 896 + 224 * (i % 2), 864 + 106 * (i // 2), 224, 106, *b_)
sign("coop", 1216, 480, 832, 64, ["KALYE TRANSPORT SERVICE COOPERATIVE"], K, Y, "permanent-marker"); sign("hotline", 1216, 544, 384, 128, ["LTFRB 24/7 HOTLINE: 1342", "TEXT · CALL · SUMBONG", "SEATING CAPACITY 18"], K, (246, 168, 20), "anton", 0, None, 0)
cell("plate", 1792, 544, 256, 88, (253, 196, 8), 0, 0, 130, None, 40)     # public utility vehicle: black on yellow, as issued from 2000
# Blank: the numbers are separate parts, a different one on each vehicle (build_plates.py). From far off this yellow plate is what shows.
db.rounded_rectangle((1794, 546, 2045, 629), 8, outline=(14, 14, 14), width=4)
sign("fare", 960, 672, 256, 192, ["BARYA LANG", "PO SA UMAGA", "GOD BLESS", "OUR TRIP"], K, WH, "permanent-marker"); sign("nosmoke", 704, 672, 256, 192, ["BAWAL", "MANIGARILYO"], (170, 16, 16), WH, "bangers")
sign("case", 1344, 1472, 384, 192, ["LTFRB CASE# 2026-00143", "DENOM. PUJ", "OPTR. J. KALYE", "MANILA"], K, WH, "bangers", 0, None, 0)
for i in range(2): sign(f"toda{i}", 1216 + 416 * i, 672, 416, 96, [("TODA 014", "KANTO TODA")[i]], K, Y, ("bangers", "knewave")[i], .5); sign(f"tname{i}", 1216 + 416 * i, 768, 416, 96, [("Bilis ng Tita", "Pag-ibig sa Kanto")[i]], (Y, WH)[i], ((110, 14, 22), (18, 54, 110))[i], "lobster", 0, None, 0)
# --- full airbrush sides for the show-off jeepney: sunset, rays, city, flames. Keeps its own colours.
def art(name, x, y, w, h, title, seed):
    r = random.Random(seed); S = 2; im = Image.new("RGB", (w * S, h * S)); d = ImageDraw.Draw(im); W, H = w * S, h * S
    top, mid, bot = np.array((38, 18, 92)), np.array((222, 52, 92)), np.array((255, 190, 40)); t = np.linspace(0, 1, H)[:, None]; g = np.where(t < .55, top + (mid - top) * t / .55, mid + (bot - mid) * (t - .55) / .45); im.paste(Image.fromarray(np.repeat(g[:, None], W, 1).reshape(H, W, 3).astype(np.uint8)))
    cx, cy = W * .5, H * .95
    for k in range(-9, 10): a = k * .165; ray = [(cx, cy), (cx + W * math.sin(a - .035), cy - W * math.cos(a - .035)), (cx + W * math.sin(a + .035), cy - W * math.cos(a + .035))]; o = Image.new("L", im.size); ImageDraw.Draw(o).polygon(ray, 60); im.paste((255, 226, 130), (0, 0), o)
    d.ellipse((cx - H * .52, cy - H * .52, cx + H * .52, cy + H * .52), (255, 236, 150)); xx = 0
    while xx < W: ww, hh = r.randint(26, 70), r.uniform(.12, .42) * H; d.rectangle((xx, H - hh, xx + ww, H), (24, 14, 44)); [d.rectangle((xx + a, H - hh + b2, xx + a + 5, H - hh + b2 + 7), (255, 214, 90)) for a in range(6, ww - 8, 13) for b2 in range(8, int(hh), 17) if r.random() < .5]; xx += ww + r.randint(-4, 10)
    for lay, c in ((1.0, (190, 16, 18)), (.74, (244, 110, 14)), (.46, (255, 224, 60))):       # flames from the front
        p = [(0, 0)]; 
        for k in range(7): yy = H * (k + .5) / 7; p += [(W * .05 * lay, H * k / 7), (W * lay * (.16 + .09 * math.sin(k * 2.4)), yy + H * .04)]
        d.polygon(p + [(0, H)], c)
    for k in range(26): sx, sy, q0 = r.uniform(.2, .99) * W, r.uniform(.03, .4) * H, r.uniform(3, 9); d.polygon([(sx, sy - q0 * 2), (sx + q0 * .4, sy - q0 * .4), (sx + q0 * 2, sy), (sx + q0 * .4, sy + q0 * .4), (sx, sy + q0 * 2), (sx - q0 * .4, sy + q0 * .4), (sx - q0 * 2, sy), (sx - q0 * .4, sy - q0 * .4)], (255, 250, 225))
    f = FN("lobster", H * .56); s2 = min(1, W * .56 / f.getlength(title)); f = FN("lobster", H * .56 * s2); d.text((W * .55 + 8, H * .5 + 8), title, (20, 8, 30), f, anchor="mm", stroke_width=14, stroke_fill=(20, 8, 30)); d.text((W * .55, H * .5), title, (255, 246, 226), f, anchor="mm", stroke_width=7, stroke_fill=(176, 12, 40))
    im = im.resize((w, h), 1); cell(name, x, y, w, h, PAINT, 0, 40, 205, None, 45); base.paste(im, (x, y))
art("artside", 0, 1184, 704, 208, "Hari ng Kalsada", 3); art("artlow", 0, 1392, 1024, 160, "Kalye", 9)
# stripes for the roof edge and tricycle flanks
cell("stripe", 1024, 1392, 768, 80, PAINT, 1, 30, 200)
for k, c in enumerate(((236, 180, 30), (24, 60, 140), (180, 20, 26))): bb = (1024, 1400 + k * 20, 1791, 1412 + k * 20); db.rectangle(bb, c); dc.rectangle(bb, (0, 0, 0))
# --- grime and wear, then the maps
B = np.array(base, float); w = np.array(wear, float) / 255; g = noise(N, N, 7) * .5 + noise(N, N, 28) * .5; f2 = noise(N, N, 3)
dirt = np.clip((g - .45) * 1.5, 0, 1) * w; B = B * (1 - .5 * dirt[..., None]) + np.array((84, 72, 58)) * .5 * dirt[..., None]; B *= (1 + (f2 - .5) * .10 * w)[..., None]
C = np.array(ctrl, float); chips = ((f2 > .89) & (g > .68) & (C[..., :2].max(-1) > 128)); B[chips] = (150, 146, 140); C[chips] = 0
G = np.array(glo, float) * (1 - .5 * dirt); M = np.array(met, float) * (1 - .4 * dirt)
H = np.array(hgt.filter(ImageFilter.GaussianBlur(.8)), float) / 255 * 9; gx, gy = np.gradient(H, axis=1), np.gradient(H, axis=0); n = np.dstack((-gx, gy, np.ones_like(gx))); n /= np.linalg.norm(n, axis=2, keepdims=True)
u8 = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); z = Image.new("L", (N, N))
u8(B).save(f"{OUT}/Atlas_BaseColor.png"); emis.save(f"{OUT}/Atlas_Emissive.png"); u8(n * 127.5 + 127.5).save(f"{OUT}/Atlas_Normal.png")
Image.merge("RGBA", (u8(M), z, z, u8(G))).save(f"{OUT}/Atlas_MaskMap.png"); Image.merge("RGBA", (*u8(C).split(), z)).save(f"{OUT}/Atlas_ControlMask.png")
json.dump({"size": N, "cells": cells}, open(f"{OUT}/atlas.json", "w")); print(len(cells), "cells")
# Lights by number: the importer turns every number in the alpha channel into a lamp that switches on its own (see LIGHTS in the import helper)
e = np.array(emis); ident = np.zeros((N, N), np.uint8); on = e.max(2) > 0
for num, (x, y, w, h) in enumerate([(0, 96, 128, 128)] + [(128 + i * 64, 96, 64, 64) for i in range(5)] + [(128, 160, 320, 64), (0, 300, N, N - 300)], 1): ident[y:y + h, x:x + w][on[y:y + h, x:x + w]] = num
assert not (on & (ident == 0)).any(), "a glowing spot has no light number"
Image.fromarray(np.dstack([e, ident]), "RGBA").save(f"{OUT}/Atlas_Emissive0.png")
