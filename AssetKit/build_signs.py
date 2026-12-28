"""Vehicle kit, step 3: the sign layouts for the Write Everywhere mod.  python build_signs.py ../Mod/layouts
One file per jeepney, named after its vehicle in the game. Each sign is a plate just in front of the painted one, so it covers it;
it is drawn only while the line has a name of its own (Biyahe.RouteText in the mod decides). Positions come from build_kit.py.
Game axes: X = the kerb side, Y = up, Z = forwards. In the kit that is -x, z, -y."""
import math, os, sys
from fontTools.ttLib import TTFont
HERE = os.path.dirname(os.path.abspath(__file__))
def scale_for(font, cap):
    """The scale at which a capital is `cap` metres tall. Write Everywhere (Font.RecalculateBasedOnHeight) measures the font at 100 px,
    takes the pixels from the foot of A (with accent, if there) to the top of j, and draws the full height (ascent to descent) at 2.25 m x 45 / that."""
    t = TTFont(f"{HERE}/../Mod/fonts/{font}.ttf"); full = t["hhea"].ascent - t["hhea"].descent; box = lambda c: t["glyf"][t.getBestCmap()[ord(c)]]
    a = "\u00c1" if 0xC1 in t.getBestCmap() else "A"; px = 100 / full
    seen = math.ceil(-box(a).yMin * px) - math.floor(-box("j").yMax * px)
    return cap / (box("H").yMax / full * 2.25 * 45 / seen)
W = .99                                                       # half width of the body
STRIP = (0, 3)                                                # these two have the route under the windscreen as well
exec(open(f"{HERE}/boards.py").read().replace("BLACK, WHITE", "INK, WHITE").replace("BLACK", "INK"))
hexed = lambda c: "%02X%02X%02XFF" % tuple(c)
def p(t, v): return f'<{t} x="{v[0]:.4f}" y="{v[1]:.4f}" z="{v[2]:.4f}" />'
DRAW = '<mustDraw formulae="&amp;Biyahe.RouteText;Shown">0</mustDraw>'
def style(c): return f"<defaultStyle><color>{c}</color><emissiveColor>{c}</emissiveColor><metallic>0</metallic><smoothness>0.35</smoothness><emissiveIntensity>0</emissiveIntensity><emissiveExposureWeight>0</emissiveExposureWeight></defaultStyle>"
def place(pos, rot, scale): return f'<transform useFormulaeToCheckIfDraw="true">{p("offsetPosition", pos)}{p("offsetRotation", rot)}{p("scale", scale)}{DRAW}</transform>'
def plate(name, pos, rot, size, colour, inside=""):
    return f'''  <children>
    <self itemName="{name}">
      {place(pos, rot, (size[0], size[1], 1))}
      <whiteMesh />
      {style(colour)}
    </self>
{inside}  </children>
'''
def letters(name, pos, rot, fn, font, ink, cap, width, tall=1.0, pad="  "):
    """`cap` is the height of a capital in metres, `tall` how much it is stretched upwards."""
    s = scale_for(font, cap); return f'''{pad}<children>
{pad}  <self itemName="{name}">
{pad}    {place(pos, rot, (s / tall, s, 1))}
{pad}    <textMesh fontName="{font}" maxWidthMeters="{width}"><text formulae="&amp;Biyahe.RouteText;{fn}">ROUTE</text></textMesh>
{pad}    {style(ink)}
{pad}  </self>
{pad}</children>
'''
def node(name, pos, rot, size, colour, fn, font, ink, cap, width):
    return plate(name, pos, rot, size, colour, letters(name + " text", (0, 0, .003), (0, 0, 0), fn, font, ink, cap, width, 1, "    "))
YELLOW, BLACK = "F6C818FF", "161412FF"                        # the route strips
def layout(i):
    yc, zc, w, h = (1.00 + 2.74) / 2, (1.085 + 1.275) / 2, 1.745, .195; o = ""
    for name, s, r in (("Route, kerb side", 1, 90), ("Route, driver's side", -1, 270)): o += node(name, (s * (W + .010), zc, -yc), (0, r, 0), (w, h), YELLOW, "Side", "RouteLetters", BLACK, .118, 1.60)
    lean = -math.degrees(math.atan2(.10, .655)); wy = lambda z: 1.60 - .10 * (z - 1.345) / .655          # the glass leans back
    zb = (1.690 + 1.889) / 2; top, low, lines = BOARDS[i]; ink = lines[0][1]; split = .199 * (BAND - .5)      # the board behind the glass: two bands of paint, tall letters
    at = lambda z, d: (.53, z, wy(z) + d); band = lambda name, lo, hi, c, d: plate(name, at((lo + hi) / 2, d), (lean, 0, 0), (.424, hi - lo), c)
    o += band("Board, upper band", zb - split, zb + .1005, hexed(top), .0170) + band("Board, lower band", zb - .1005, zb - split, hexed(low), .0170)
    o += letters("Board text", at(zb, .0200), (lean, 0, 0), "Board", "BoardLetters", hexed(ink), .130, .385, 1.3)
    if i in STRIP: zs = (1.36 + 1.418) / 2; o += node("Route under the windscreen", (.47, zs, wy(zs) + .013), (lean, 0, 0), (.785, .062), YELLOW, "Side", "RouteLetters", BLACK, .037, .74)
    return f'<?xml version="1.0" encoding="utf-8"?>\n<!-- Made by AssetKit/build_signs.py: change it there. -->\n<WELayout>\n{o}</WELayout>\n'
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for i in range(5): open(f"{out}/BYHJeepney0{i + 1}.wedefault.xml", "w", encoding="utf-8").write(layout(i))
    print("5 layouts")
