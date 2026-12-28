"""Vehicle kit, step 2: jeepneys and tricycles.  python build_kit.py OUT_DIR
Metres, wheels on z = 0, front faces -Y, driver's side is +X. Each wheel is its own bone: see wheels.json and the _rig files.
Shapes follow the author's photographs: S-curved driver's opening, rubber-framed quarter window, barred windows, teardrop rear fender."""
import json, math, os, random, shutil, sys
import bpy, bmesh
HERE = os.path.dirname(os.path.abspath(__file__)); A = json.load(open(f"{HERE}/atlas/atlas.json")); C, N = A["cells"], A["size"]
sub = lambda a, b: tuple(p - q for p, q in zip(a, b)); add = lambda a, b: tuple(p + q for p, q in zip(a, b)); mul = lambda a, k: tuple(p * k for p in a)
dot = lambda a, b: sum(p * q for p, q in zip(a, b)); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a): l = math.sqrt(dot(a, a)) or 1; return mul(a, 1 / l)
def mean(p): return mul(tuple(map(sum, zip(*p))), 1 / len(p))
def arc(cx, cy, r, a0, a1, n, ry=None): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + (ry or r) * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
def curve(p, n):
    """Catmull-Rom through the points, n steps each."""
    q = [p[0], *p, p[-1]]; o = []
    for i in range(1, len(q) - 2):
        for k in range(n):
            t = k / n; o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q[i - 1], q[i], q[i + 1], q[i + 2])))
    return o + [tuple(p[-1])]
class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.bone, s.wheels, s.b = [], [], [], [], {}, "Root"
    def poly(s, pts, mat, uv=None, out=None, frm=None):
        """out: a direction the face must look at. frm: a point it must look away from."""
        pts = [tuple(p) for p in pts]; n = (0, 0, 0)
        for a, b in zip(pts, pts[1:] + pts[:1]): n = add(n, cross(a, b))
        if math.sqrt(dot(n, n)) < 1e-9: return
        uv = list(uv) if uv else ([(0, 0), (1, 0), (1, 1), (0, 1)] if len(pts) == 4 else [(.5, .5)] * len(pts)); d = out or (sub(mean(pts), frm) if frm else None)
        if d and dot(n, d) < 0: pts.reverse(); uv.reverse()
        x0, y0, x1, y1 = C[mat]; i = len(s.v); s.v += pts; s.bone += [s.b] * len(pts); s.f.append(tuple(range(i, i + len(pts)))); s.uv.append([((x0 + min(1, max(0, u)) * (x1 - x0)) / N, 1 - (y1 - min(1, max(0, w)) * (y1 - y0)) / N) for u, w in uv])
    def box(s, x0, x1, y0, y1, z0, z1, mat, skip="", **m):
        (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
        F = {"f": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)), "b": ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0)), "l": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
             "r": ([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0)), "t": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)), "d": ([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1))}
        for k, (p, d) in F.items():
            if k not in skip: s.poly(p, m.get(k, mat), out=d)
    def loft(s, rings, mat, closed=True, caps=False, frm=None, out=None, uv=(0, 0, 1, 1), swap=False):
        n = len(rings[0]); m = len(rings); u0, v0, u1, v1 = uv
        for i in range(m - 1):
            c = frm if frm else mean(rings[i] + rings[i + 1])
            for k in range(n if closed else n - 1):
                j = (k + 1) % n; U = lambda q: u0 + (u1 - u0) * q / (m - 1); V = lambda q: v0 + (v1 - v0) * q / (n if closed else n - 1)
                s.poly([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], mat, [(b, a) if swap else (a, b) for a, b in ((U(i), V(k)), (U(i), V(k + 1)), (U(i + 1), V(k + 1)), (U(i + 1), V(k)))], out, None if out else c)
        if caps: c = mean([mean(r) for r in rings]); s.poly(rings[0], mat, frm=c); s.poly(rings[-1], mat, frm=c)
    def tube(s, pts, r, mat="tube", n=6, caps=False, shut=False):
        pts = [tuple(p) for p in pts]; rings = []; m = len(pts); up = None
        for i, p in enumerate(pts):
            t = unit(sub(pts[(i + 1) % m] if shut or i < m - 1 else p, pts[i - 1] if shut or i else p))
            if up is None: up = (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0)
            a = unit(cross(t, up)); up = unit(cross(a, t)); rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([add(p, add(mul(a, rr * math.cos(2 * math.pi * k / n)), mul(up, rr * math.sin(2 * math.pi * k / n)))) for k in range(n)])
        s.loft(rings + ([rings[0]] if shut else []), mat, caps=caps and not shut)
    def lathe(s, c, axis, prof, n, mats, uvw=None):
        """prof: (distance along the axis, radius). mats: one per band."""
        e = [(0, 0, 1), (0, 1, 0)] if axis == "x" else [(1, 0, 0), (0, 0, 1)]; ax = {"x": (1, 0, 0), "y": (0, 1, 0)}[axis]; ctr = add(c, mul(ax, mean([(p[0],) for p in prof])[0]))
        P = lambda d, r, k: add(add(c, mul(ax, d)), add(mul(e[0], r * math.cos(2 * math.pi * k / n)), mul(e[1], r * math.sin(2 * math.pi * k / n)))); R = max(p[1] for p in prof); sg = 1 if sum((a[0] - b[0]) * (a[1] + b[1]) for a, b in zip(prof, prof[1:])) >= 0 else -1
        for i in range(len(prof) - 1):
            mat = mats if isinstance(mats, str) else mats[i]; (d0, r0), (d1, r1) = prof[i], prof[i + 1]; nd, nr = sg * (r1 - r0), -sg * (d1 - d0)
            for k in range(n):
                disc = mat in ("hub", "lamp", "spokes", "fins", "gauge") or abs(d1 - d0) < 1e-6
                if disc: RR = (max(r0, r1) if mat != "hub" else R * .62) or 1; T = lambda r, q: (.5 + .5 * r / RR * math.cos(2 * math.pi * q / n), .5 + .5 * r / RR * math.sin(2 * math.pi * q / n)); uv = [T(r0, k), T(r0, k + 1), T(r1, k + 1), T(r1, k)]
                else: uv = [(k / n, i / len(prof)), ((k + 1) / n, i / len(prof)), ((k + 1) / n, (i + 1) / len(prof)), (k / n, (i + 1) / len(prof))]
                a = 2 * math.pi * (k + .5) / n; rad = add(mul(e[0], math.cos(a)), mul(e[1], math.sin(a))); o = add(mul(ax, nd), mul(rad, nr))
                if abs(nr) < 1e-6: o = mul(ax, -1 if (d0 < ctr[0 if axis == "x" else 1] - c[0 if axis == "x" else 1]) else 1)
                q = [P(d0, r0, k), P(d0, r0, k + 1), P(d1, r1, k + 1), P(d1, r1, k)]
                if r0 < 1e-6: q, uv = q[1:], uv[1:]
                elif r1 < 1e-6: q, uv = q[:3], uv[:3]
                s.poly(q, mat, uv, out=o)
    def sheet(s, f, us, vs, mat, out, uv=None, back=None, thick=.02):
        """A bent sheet: f(u, v) gives a point. out(u, v) its facing. back: the lining's material."""
        u0, u1, v0, v1 = us[0], us[-1], vs[0], vs[-1]
        for a, b in zip(us, us[1:]):
            for c, d in zip(vs, vs[1:]):
                o = out((a + b) / 2, (c + d) / 2) if callable(out) else out; P = [f(a, c), f(b, c), f(b, d), f(a, d)]; T = [((p - u0) / (u1 - u0), (q - v0) / (v1 - v0)) for p, q in ((a, c), (b, c), (b, d), (a, d))]
                s.poly(P, mat, T, out=o)
                if back: s.poly([sub(p, mul(o, thick)) for p in P], back, T, out=mul(o, -1))
    def plate(s, outline, x, sx, mat, d=.012, planar=None):
        """A raised plate on a side (x = const); outline in (y, z). planar: the y, z box its picture covers."""
        ys, zs = [p[0] for p in outline], [p[1] for p in outline]; y0, y1, z0, z1 = planar or (min(ys), max(ys), min(zs), max(zs)); X = x + sx * d
        U = lambda p: ((p[0] - y0) / (y1 - y0) if sx > 0 else 1 - (p[0] - y0) / (y1 - y0), (p[1] - z0) / (z1 - z0)); c = (0, sum(ys) / len(ys), sum(zs) / len(zs))
        s.poly([(X, *p) for p in outline], mat, [U(p) for p in outline], out=(sx, 0, 0))
    def sign(s, x, sx, y0, y1, z0, z1, mat, hi, frame="chrome", d=.008):
        r = (z1 - z0) / 2; n = 6 if hi else 1; o = arc(y1 - r, z0 + r, r, -90, 90, n) + arc(y0 + r, z0 + r, r, 90, 270, n); s.plate(o, x, sx, mat, d, (y0, y1, z0, z1))
        if hi: s.tube([(x + sx * d, *p) for p in o], .009, frame, 4, shut=True)
    def wheel(s, name, x, y, r, w, n, kind="car", side=1):
        s.wheels[name] = dict(pivot=[x, y, r], radius=r, steer=name.startswith("WheelF")); s.b = name; h = w / 2; c = (x, y, r); q = side
        if kind == "car":
            rr = r * .62; P = [(-h * .7 * q, rr), (-h * q, r * .82), (-h * .82 * q, r * .96), (-h * .5 * q, r), (h * .5 * q, r), (h * .82 * q, r * .96), (h * q, r * .82), (h * .8 * q, rr)] if n > 8 else [(-h * q, rr), (-h * q, r), (h * q, r), (h * q, rr)]
            s.lathe(c, "x", P, n, ["rubber"] * 3 + ["tyre"] + ["rubber"] * 3 if n > 8 else ["rubber", "tyre", "rubber"])
            H = [(h * .8 * q, rr), (h * .72 * q, rr * .93), (h * .25 * q, rr * .82), (h * .34 * q, rr * .42), (h * .95 * q, rr * .34), (h * 1.02 * q, 0)] if n > 8 else [(h * .9 * q, rr), (h * .3 * q, rr * .6), (h * .8 * q, 0)]
            for i in range(len(H) - 1): s.disc(c, H[i], H[i + 1], n, "chrome" if i in (0, 4) and n > 8 else "hub", q, rr)
            s.disc(c, (-h * .7 * q, rr), (-h * .4 * q, 0), n, "dark", -q, rr)
        else:
            m = 6 if n > 12 else 4 if n > 8 else 3; T = [(h * math.cos(2 * math.pi * k / m), r - h + h * math.sin(2 * math.pi * k / m)) for k in range(m)]
            for k in range(n):
                a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; g = lambda p, t: (x + p[0], y + p[1] * math.cos(t), r + p[1] * math.sin(t)); cc = (x, y + (r - h) * math.cos((a + b) / 2), r + (r - h) * math.sin((a + b) / 2))
                for j in range(m): p, z = T[j], T[(j + 1) % m]; s.poly([g(p, a), g(z, a), g(z, b), g(p, b)], "rubber", frm=cc)
                rm = r - 2 * h; [s.poly([g((h * .7, rm), a), g((h * .7, rm), b), g((-h * .7, rm), b), g((-h * .7, rm), a)], "chrome", out=(0, e * math.cos((a + b) / 2), e * math.sin((a + b) / 2))) for e in (1, -1)]
            if n > 8:
                for k in range(16 if n > 12 else 6): a = math.pi * 2 * k / (16 if n > 12 else 6); e = h * .5 * (1 if k % 2 else -1); s.tube([(x + e, y, r), (x, y + (r - 2 * h) * math.cos(a), r + (r - 2 * h) * math.sin(a))], .0035, "chrome", 3)
                s.lathe((x, y, r), "x", [(-h * 1.1, 0), (-h * 1.1, r * .2), (h * 1.1, r * .2), (h * 1.1, 0)], 8, ["chrome", "steel", "chrome"])
            else: s.disc(c, (0, r - 2 * h), (0.001, 0), n, "spokes", 1, r); s.disc(c, (-.002, r - 2 * h), (-.003, 0), n, "spokes", -1, r)
        s.b = "Root"
    def disc(s, c, a, b, n, mat, q, R):
        g = lambda p, k: (c[0] + p[0], c[1] + p[1] * math.cos(2 * math.pi * k / n), c[2] + p[1] * math.sin(2 * math.pi * k / n)); U = lambda p, k: (.5 + .5 * p[1] / R * math.cos(2 * math.pi * k / n), .5 + .5 * p[1] / R * math.sin(2 * math.pi * k / n))
        for k in range(n):
            P = [g(a, k), g(a, k + 1), g(b, k + 1), g(b, k)]; V = [U(a, k), U(a, k + 1), U(b, k + 1), U(b, k)]
            if b[1] < 1e-6: P, V = P[:3], V[:3]
            s.poly(P, mat, V, out=(q, 0, 0) if abs(a[0] - b[0]) < abs(a[1] - b[1]) * 3 else sub(mean(P), (c[0] - q, c[1], c[2])))
    def lamp(s, x, y, z, r, n, d=.12, mat="lamp", body="chrome"):
        """Round lamp looking forward: bowl, bezel, domed lens."""
        s.lathe((x, y, z), "y", [(d, r * .35), (d * .6, r * .8), (0, r * 1.0), (-.018, r * 1.08), (-.03, r * 1.0), (-.022, r * .86)] if n > 7 else [(d, r * .5), (0, r)], n, body)
        e = [(-.020, r * .88), (-.036, r * .5), (-.042, 0)] if n > 7 else [(0, r), (-.01, 0)]
        for a, b in zip(e, e[1:]):
            for k in range(n):
                g = lambda p, q: (x + p[1] * math.cos(2 * math.pi * q / n), y + p[0], z + p[1] * math.sin(2 * math.pi * q / n)); P = [g(a, k), g(a, k + 1), g(b, k + 1), g(b, k)]; V = [(.5 + .5 * p[1] / r * math.cos(2 * math.pi * q / n), .5 + .5 * p[1] / r * math.sin(2 * math.pi * q / n)) for p, q in ((a, k), (a, k + 1), (b, k + 1), (b, k))]
                s.poly(P if b[1] > 1e-6 else P[:3], mat, V if b[1] > 1e-6 else V[:3], out=(0, -1, 0))
    @property
    def tris(s): return sum(len(f) - 2 for f in s.f)

def rrect(hx, y0, y1, r, n, d=0):
    """Rounded rectangle in plan, pulled in by d."""
    hx, y0, y1 = hx - d, y0 + d, y1 - d; r = max(.04, r - d); return arc(hx - r, y1 - r, r, 0, 90, n) + arc(-hx + r, y1 - r, r, 90, 180, n) + arc(-hx + r, y0 + r, r, 180, 270, n) + arc(hx - r, y0 + r, r, 270, 360, n)
def span(a, b, n): return [a + (b - a) * k / n for k in range(n + 1)]

LOOK = [dict(up="paint", low="steel", mid="steel", hood="steel", roof="paint2", route=0, back="hudas", trust=1, flap="driver"), dict(up="paint", low="steel", mid="panel", hood="paint", roof="paint", route=1, back="bonjovi", horns=1, flap="driver"), dict(up="paint", low="paint2", mid="paint", hood="steel", roof="paint", route=2, back="dubai", horns=1, flap="bonjovi"), dict(up="paint", low="steel", mid="panels", hood="steel", roof="paint", route=3, back="jestoni", trust=1, flap="driver"),
        dict(up="paint", low="steel", mid="panels", hood="steel", roof="paint", route=4, back="heart", horns=1, flap="hudas")]
def jeepney(i, lod):
    m = Mesh(); L = LOOK[i]; hi, md = lod == 0, lod < 2; n = (20, 12, 6)[lod]; t = (6, 4, 3)[lod]; W = .99; q = (3, 2, 1)[lod]
    FY, BY, R = -2.42, 1.62, .39                                                  # axles and tyre radius
    for sx, k in ((1, "L"), (-1, "R")): m.wheel(f"WheelF{k}", sx * .80, FY, R, .21, n, side=sx); m.wheel(f"WheelB{k}", sx * .80, BY, R, .24, n, side=sx)
    # chassis and floor
    for sx in (1, -1): m.box(sx * .34, sx * .44, -2.95, 3.0, .42, .54, "dark")
    if md: m.tube([(-.72, FY, R), (.72, FY, R)], .045, "dark", t); m.tube([(-.72, BY, R), (.72, BY, R)], .06, "dark", t); m.lathe((0, BY, R), "x", [(-.14, 0), (-.1, .13), (.1, .13), (.14, 0)], 8, "dark")
    m.box(-.96, .96, -1.52, 3.06, .56, .62, "floor", skip="lr")
    # --- bonnet as on the wartime jeep: dead level, widening towards the windscreen, rolled over at the shoulders
    def hood(y, inn=0, low=.70):
        k = max(0, min(1, (y + 3.05) / 1.5)); hw, top, r = .605 + .165 * k ** 1.5 - inn, 1.31 - inn, .18; a = arc(hw - r, top - r, r, 0, 90, q + 1); return [(hw, y, low)] + [(x, y, z) for x, z in a] + ([(hw * .4, y, top + .006)] if hi else []) + [(0, y, top + .008)] + ([(-hw * .4, y, top + .006)] if hi else []) + [(-x, y, z) for x, z in reversed(a)] + [(-hw, y, low)]
    ys = span(-3.05, -1.55, 6 if hi else 3 if md else 1); m.loft([hood(y) for y in ys], L["hood"], closed=False); FYY = -3.05
    # --- the face: one flat panel that carries lamps and grille
    F = hood(FYY, .004, .56); fu = lambda p: (.5 + p[0] / 1.3, (p[2] - .56) / .76); m.poly([(p[0], FYY, p[2]) for p in F], ("paint", "paint", "steel", "steel", "steel")[i], [fu(p) for p in F], out=(0, -1, 0))
    if md: m.tube([(p[0], FYY - .004, p[2]) for p in hood(FYY)], .015, "chrome", t)
    fr = lambda hw, z0, z1, r_, y: [(x, y, z) for x, z in arc(hw - r_, z1 - r_, r_, 0, 90, q) + arc(-hw + r_, z1 - r_, r_, 90, 180, q) + arc(-hw + r_, z0 + r_, r_, 180, 270, q) + arc(hw - r_, z0 + r_, r_, 270, 360, q)]
    if i % 2:
        for k in range(9): x = (k - 4) * .062; o_ = fr(.020, .68, 1.18, .019, FYY - .006); m.poly([(x + p[0], p[1], p[2]) for p in o_], "dark", out=(0, -1, 0)); hi and m.tube([(x + p[0], p[1], p[2]) for p in o_], .005, "chrome", 3, shut=True)
        if hi: m.box(-.16, .16, FYY - .02, FYY, 1.205, 1.255, "chrome", f="ban_" + L["back"])
    else:
        a_, b_, c_ = fr(.265, .640, 1.250, .05, FYY - .035), fr(.218, .688, 1.192, .015, FYY - .035), fr(.265, .640, 1.250, .05, FYY)
        for k in range(len(a_)): j = (k + 1) % len(a_); m.poly([a_[k], a_[j], b_[j], b_[k]], "chrome" if i != 2 else "dark", out=(0, -1, 0)); m.poly([a_[k], a_[j], c_[j], c_[k]], "chrome", frm=(0, FYY, .87))
        m.poly([(x, FYY - .006, z) for x, _, z in b_], "dark", out=(0, -1, 0))
        if hi: m.tube(a_, .006, "red", 4, shut=True); m.tube(b_, .005, "red", 4, shut=True)
        for z in span(.704, 1.176, 21 if hi else 9 if md else 4): m.tube([(-.219, FYY - .026, z), (.219, FYY - .026, z)], .0055 if hi else .009, ("copper", "chrome", "red", "chrome", "chrome")[i], 4 if hi else 3)
        if hi: m.box(-.05, .05, FYY - .062, FYY - .035, 1.115, 1.165, "neonblue"); [m.lamp(sx * .14, FYY - .04, 1.221, .018, 7, .03, "neonblue" if i % 2 else "lamp") for sx in (1, -1)]
    for sx in (1, -1):
        m.lamp(sx * .440, FYY - .025, 1.050, .128, (18, 10, 7)[lod], .06)
        if md: m.lamp(sx * .375, FYY - .018, .770, .046, (10, 6, 6)[lod], .03, "amber" if i % 2 else "lamp")
    if hi:                                                                         # seam, hinges, side vents, catches, ornament
        mid = lambda y: hood(y)[len(hood(y)) // 2][2]; m.tube([(0, y, mid(y) + .002) for y in ys], .007, "chrome", 4); [m.box(x - .05, x + .05, -1.64, -1.58, 1.316, 1.326, "chrome") for x in (-.32, .32)]; [m.box(x - .045, x + .045, -2.42, -2.36, 1.312, 1.35, "ply") for x in (-.30, .30)]
        for sx in (1, -1):
            h = hood(-2.86)[0][0]; m.box(sx * (h - .01), sx * (h + .022), -2.875, -2.845, 1.05, 1.16, "chrome"); m.box(sx * (h - .01), sx * (h + .03), -2.885, -2.835, 1.045, 1.065, "dark")
        if i in (1, 3): z = mid(-2.9); m.tube([(0, -3.0, z + .10), (0, -2.84, z + .075), (0, -2.66, z + .02)], [.006, .034, .012], "chrome", 6, True); [m.poly([(sx * .02, -2.90, z + .085 - e), (sx * .02, -2.74, z + .06 - e), (sx * .20, -2.66, z + .14 - e)], "chrome", out=(0, 0, 1 if not e else -1)) for sx in (1, -1) for e in (0, .002)]
    # --- front fenders: flat boxy tops with a deep lip, a hollow splash sheet below, then down to the step
    prof = [(-3.03, .965, .90), (-2.99, .99, .97), (-2.60, 1.0, 1.0), (-2.16, 1.0, 1.0)] + [(y, z, 1.0) for y, z in curve([(-2.02, .96), (-1.86, .78), (-1.74, .60), (-1.52, .50)], (3, 1, 1)[lod])] if md else [(-3.0, .985, .97), (-2.1, .985, 1.0), (-1.55, .50, 1.0)]
    for sx in (1, -1):
        fm = "steel" if i != 2 else "paint2"; n_ = len(prof) - 1; lip = lambda j: .075 * min(1, max(.05, (n_ - j) / max(1, n_ - 3)))
        for j in range(n_):
            (ya, za, xa), (yb, zb, xb) = prof[j], prof[j + 1]; nr = unit((0, -(zb - za), yb - ya)); P = [(sx * .58, ya, za), (sx * xa, ya, za), (sx * xb, yb, zb), (sx * .58, yb, zb)]; Q = [(j / n_, 0), (j / n_, .8), ((j + 1) / n_, .8), ((j + 1) / n_, 0)]
            m.poly(P, fm, Q, out=nr); m.poly([sub(p, mul(nr, .015)) for p in P], "dark", out=mul(nr, -1)); m.poly([(sx * xa, ya, za), (sx * xb, yb, zb), (sx * (xb + .004), yb, zb - lip(j + 1)), (sx * (xa + .004), ya, za - lip(j))], fm, out=(sx, -.01, 0))
        y_, z_, x_ = prof[0]; m.poly([(sx * .60, y_, z_), (sx * x_, y_, z_), (sx * x_, y_ - .004, z_ - .075), (sx * .60, y_ - .004, z_ - .075)], fm, out=(0, -1, 0))
        us, vs = span(0, 1, (6, 3, 1)[lod]), span(0, 1, (4, 2, 1)[lod]); G = lambda u, v: (sx * (.60 + .41 * u), y_ + .02 + .20 * math.sin(v * math.pi / 2) * (.35 + .65 * u) - .03 * math.sin(math.pi * v) * (1 - u), z_ - .075 - v * (.36 - .24 * u ** 1.4)); m.sheet(G, us, vs, "steel", (0, -1, -.15), back="dark", thick=.01)
        if md: m.tube([G(u, 1) for u in us], .010, "chrome", t); m.tube([(sx * (p[2] + .004), p[0], p[1] - lip(j)) for j, p in enumerate(prof)], .010, "chrome", t); m.tube([(sx * x, y, z) for y, z, x in prof], .009, "chrome", t); m.lamp(sx * .86, y_ - .01, z_ - .035, .026, 7, .03, "amber")
        if not md: m.poly([(sx * .58, y, z) for y, z, _ in prof], "dark", out=(sx, 0, 0))
    # --- bumper: a deep folded box, swept back at the ends, on two straps; big old plate
    B = [(-1.06, -3.10), (-1.05, -3.28), (-.98, -3.37), (-.74, -3.44), (.74, -3.44), (.98, -3.37), (1.05, -3.28), (1.06, -3.10)] if md else [(-1.05, -3.12), (-.80, -3.42), (.80, -3.42), (1.05, -3.12)]
    PR = [(.030, .325), (0, .355), (-.035, .425), (-.035, .555), (0, .625), (.035, .655), (.22, .655), (.22, .325)] if md else [(0, .33), (0, .65), (.22, .65), (.22, .33)]
    m.loft([[(x * (1 - d * .28), y + d, z) for d, z in PR] for x, y in B], "steel", caps=True)
    if md: [m.tube([(x, y - .037, z) for x, y in B], .011, "chrome", t) for z in (.425, .555)]
    for sx in (1, -1) if md else (): m.loft([[(sx * (.52 + a0), y, z) for a0 in (-.045, .045)] for y, z in ((-3.40, .31), (-3.52, .36), (-3.53, .62), (-3.47, .74), (-3.30, .74), (-3.28, .64))], "chrome", False, out=(0, -.6, .4)); [m.poly([(sx * .52 + e * .045, y, z) for y, z in ((-3.40, .31), (-3.52, .36), (-3.53, .62), (-3.47, .74), (-3.30, .74), (-3.28, .64))], "steel", out=(e, 0, 0)) for e in (1, -1)]
    [m.box(sx * .30, sx * .41, -3.30, -3.04, .625, .662, "steel") for sx in (1, -1)] if md else None
    m.box(-.22, .30, -3.50, -3.48, .40, .58, "dark", f="plate")
    if md: [m.box(sx * .80, sx * .91, -3.475, -3.40, .465, .515, "chrome", f="lamp") for sx in (1, -1)]
    if i in (1, 3) and md:                                                         # stacked chrome bars over the bumper, wrapped round to the fenders
        for sx in (1, -1): [m.tube(curve([(sx * .56, -3.42, z), (sx * .86, -3.38, z), (sx * 1.02, -3.26, z), (sx * 1.04, -3.08, z)], 3 if hi else 1), .019, "chrome", t, True) for z in ((.70, .77) if i == 1 else (.71,))]
        if i == 3: m.tube([(-.52, -3.44, .77), (.52, -3.44, .77)], .021, "chrome", t)
    if i in (1, 3):                                                                # cut-rubber fringe under the sills
        for sx in (1, -1):
            for y in span(-.10, .92, 9 if hi else 3)[:-1]: d = 1.02 / (9 if hi else 3); [m.poly([(sx * .97 + e * .002, y, .50), (sx * .97 + e * .002, y + d, .50), (sx * .97 + e * .002, y + d * .93, .33), (sx * .97 + e * .002, y + d * .5, .35), (sx * .97 + e * .002, y + d * .07, .33)], "rubber", out=(e, 0, 0)) for e in (1, -1)]
    # --- scuttle, one-piece windscreen in black rubber, route strip under it
    m.box(-.97, .97, -1.60, -1.50, .56, 1.345, L["hood"] if i != 2 else "dark", b="dark"); m.box(-.95, .95, -1.50, -1.32, 1.18, 1.36, "vinyl2", skip="f")
    WY = lambda z: -1.60 + .10 * (z - 1.345) / .655; sm = ("dark", "paint", "dark", "paint", "paint")[i]; m.poly([(-.97, WY(1.345), 1.345), (.97, WY(1.345), 1.345), (.95, WY(2.0), 2.0), (-.95, WY(2.0), 2.0)], sm, out=(0, -1, 0)); m.poly([(-.97, WY(1.345) + .02, 1.345), (.97, WY(1.345) + .02, 1.345), (.95, WY(2.0) + .02, 2.0), (-.95, WY(2.0) + .02, 2.0)], "vinyl2", out=(0, 1, 0))
    gl = arc(.80, 1.90, .06, 0, 90, q) + arc(-.80, 1.90, .06, 90, 180, q) + arc(-.80, 1.505, .06, 180, 270, q) + arc(.80, 1.505, .06, 270, 360, q); gu = lambda x, z: ((x + .86) / 1.72, (z - 1.445) / .515)
    m.poly([(x, WY(z) - .006, z) for x, z in gl], "glass", [gu(*p) for p in gl], out=(0, -1, 0)); m.poly([(x, WY(z) + .026, z) for x, z in gl], "glass", [gu(*p) for p in gl], out=(0, 1, 0))
    if md: m.tube([(x, WY(z) - .008, z) for x, z in gl], .017, "dark", t, shut=True)
    pq = lambda xa, xb, za, zb, mt, d: m.poly([(x, WY(z) - d, z) for x, z in ((xa, za), (xb, za), (xb, zb), (xa, zb))], mt, out=(0, -1, 0))
    pq(-.74, -.32, 1.690, 1.889, f"front{i}", .012)                                    # removable signboard behind the glass, clear of the wiper
    if i == 0 and md: pq(-.95, .30, 1.35, 1.43, "deco", .004)
    if i in (0, 3): pq(-.86, -.08, 1.36, 1.418, f"strip{i}", .008)                    # painted under the windscreen on some
    if hi:
        [m.poly([(x + dx * .03, -1.607 + (z - 1.345) * .16, z) for dx, z in ((0, 1.36), (1, 1.36), (1, 1.41), (0, 1.41))], "neonblue" if i % 2 else "amber", out=(0, -1, 0)) for x in (.40, .86)]
        [m.tube([(x, WY(1.96) - .02, 1.96), (x - .22, WY(1.66) - .025, 1.66)], .006, "dark", 3) for x in (.62, -.10)]
        m.lathe((.46, -1.26, 1.28), "y", [(0, .185), (.018, .205), (.036, .185), (.018, .165), (0, .185)], 16, "dark"); m.tube([(.46, -1.34, 1.14), (.46, -1.24, 1.28)], .016, "dark", 5); m.box(.28, .64, -1.256, -1.24, 1.27, 1.29, "chrome"); m.box(.455, .475, -1.256, -1.24, 1.10, 1.46, "chrome")
        m.box(.30, .62, -1.325, -1.315, 1.20, 1.31, "dark", b="gauge"); m.box(-.30, -.02, -1.40, -1.385, 1.36, 1.54, "white", b="nosmoke", f="white"); m.box(.02, .24, -1.40, -1.385, 1.36, 1.52, "white", b="fare", f="white")
        for x, c in ((-.7, "red"), (-.58, "yellow"), (-.46, "white")): m.tube([(x, -1.42, 1.36), (x, -1.42, 1.42), (x, -1.42, 1.48)], [.03, .036, .012], c, 6, True)      # dashboard saints and nodding dogs
    # boards down the pillars, spare wheel
    if "trust" in L:
        for k, sx in ((0, -1), (1, 1)): m.box(sx * .955, sx * 1.065, -1.665, -1.61, 1.16, 2.01, "chrome"); m.poly([(sx * a0, -1.669, z) for a0, z in ((.972, 1.42), (1.048, 1.42), (1.048, 1.985), (.972, 1.985))], f"trust{k}", [(u if sx > 0 else 1 - u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], out=(0, -1, 0))
    # always in the driver's doorway, standing on the sill, bolted to a bracket off the pillar
    v0 = len(m.v); m.wheel("spare", 1.055, -1.17, .36, .18, (16, 10, 6)[lod]); del m.wheels["spare"]
    for j in range(v0, len(m.v)): m.bone[j] = "Root"; x, y, z = m.v[j]; m.v[j] = (x, y, z + .655)
    m.box(.90, 1.13, -1.36, -.98, .60, .645, "steel")
    if md: m.tube([(.955, -.74, 1.02), (.955, -1.52, 1.02)], .018, "steel", t)
    # --- cab seats
    for sx in (1, -1): m.box(sx * .12, sx * .80, -1.02, -.62, .62, .98, "dark"); m.box(sx * .10, sx * .82, -1.04, -.60, .98, 1.08, "vinyl"); m.box(sx * .10, sx * .82, -.68, -.60, 1.08, 1.56, "vinyl")
    # --- body side
    ry0, ry1, c = -.22, 3.12, .24                                                  # passenger body, corner radius
    path = [(W, y) for y in ([ry0, .35, .80, 1.06, 1.34, BY, 1.90, 2.18, 2.46, 2.88] if md else [ry0, .80, 1.2, BY, 2.04, 2.46, 2.88])] + arc(W - c, ry1 - c, c, 0, 90, (5, 3, 1)[lod])[1:] + [(.44, ry1)]
    S = [0]; [S.append(S[-1] + math.dist(a, b)) for a, b in zip(path, path[1:])]; T = S[-1]
    def under(y): e = 1 - ((y - BY) / .60) ** 2; return max(.48, R + .50 * math.sqrt(e)) if e > 0 else .48
    for sx in (1, -1):
        s = "l" if sx > 0 else "r"; U = lambda k: S[k] / T if sx > 0 else 1 - S[k] / T
        for k in range(len(path) - 1):
            a, b = path[k], path[k + 1]; o = unit((sx * (b[1] - a[1]), a[0] - b[0], 0)); P = lambda p, z: (sx * p[0], p[1], z); za, zb = (under(p[1]) if p[0] > .95 else .48 for p in (a, b)); fz = lambda z, z0, z1: (z - z0) / (z1 - z0)
            m.poly([P(a, za), P(b, zb), P(b, .96), P(a, .96)], L["low"], [(U(k), fz(za, .48, .96)), (U(k + 1), fz(zb, .48, .96)), (U(k + 1), 1), (U(k), 1)], out=o)
            up = L["up"]; m.poly([P(a, .96), P(b, .96), P(b, 1.40), P(a, 1.40)], up, [(U(k), 0), (U(k + 1), 0), (U(k + 1), 1), (U(k), 1)], out=o)
            I = lambda p, z: sub(P(p, z), mul(o, .03)); m.poly([I(a, .62), I(b, .62), I(b, 1.40), I(a, 1.40)], "quilt" if hi else "steel", out=mul(o, -1)); m.poly([P(a, 1.40), P(b, 1.40), I(b, 1.40), I(a, 1.40)], "chrome", out=(0, 0, 1))
        if md:
            m.tube([(sx * (p[0] + .006), p[1] + .006 * (p[1] > 3), .96) for p in path], .014, "chrome", t); m.tube([(sx * p[0], p[1], 1.435) for p in path[:-1]], .017, "tube", t)
            for z in (.545, .62): m.tube([(sx * (W + .004), y, z) for y in (ry0 + .02, .92)], .009, "chrome", 4)
        # rear wheelhouse, teardrop fender with the maker's name
        m.sheet(lambda u, v: (sx * v, BY + .56 * math.cos(u), R + .50 * math.sin(u)), span(.12, math.pi - .12, (8, 5, 3)[lod]), [.62, W], "dark", lambda u, v: (0, -math.cos(u), -math.sin(u)))
        out_ = [(BY + (.72 if math.cos(math.radians(a)) < 0 else 1.18) * math.cos(math.radians(a)), .50 + .50 * math.sin(math.radians(a)) ** (.8 if math.cos(math.radians(a)) < 0 else 1.25)) for a in span(0, 180, (18, 9, 5)[lod])]
        in_ = [(BY + .47 * math.cos(math.radians(a)), max(.50, R + .46 * math.sin(math.radians(a)))) for a in span(0, 180, (18, 9, 5)[lod])]; pl = lambda p: ((p[0] - (BY - .72)) / 1.9 if sx > 0 else 1 - (p[0] - (BY - .72)) / 1.9, (p[1] - .5) / .5)
        for k in range(len(out_) - 1):
            a, b, c1, d = out_[k], out_[k + 1], in_[k + 1], in_[k]; mid = lambda p, r: ((p[0] + r[0]) / 2, (p[1] + r[1]) / 2); e, f = mid(a, d), mid(b, c1); X = lambda p, h: (sx * (W + h), *p)
            m.poly([X(a, .012), X(b, .012), X(f, .055), X(e, .055)], "arch", [pl(a), pl(b), pl(f), pl(e)], out=(sx, 0, 0)); m.poly([X(e, .055), X(f, .055), X(c1, .06), X(d, .06)], "arch", [pl(e), pl(f), pl(c1), pl(d)], out=(sx, 0, 0))
            m.poly([X(c1, .06), X(d, .06), X(d, -.03), X(c1, -.03)], "steel", frm=(sx * W, BY + .47 * math.cos(math.radians(180 * (k + .5) / (len(out_) - 1))) * 2, 2))
        if md: m.tube([(sx * (W + .012), *p) for p in out_], .012, "chrome", t); m.tube([(sx * (W + .06), *p) for p in in_], .012, "chrome", t)
        # signs: route, cooperative, operator, hotline, painted scene
        # the standard place for the route: a plain yellow rectangle under the windows, towards the back
        m.plate([(1.00, 1.085), (2.74, 1.085), (2.74, 1.275), (1.00, 1.275)], sx * W, sx, f"route{L['route']}", .005)
        if i == 3: m.plate([(-.21, .975), (.92, .975), (.92, 1.395), (-.21, 1.395)], sx * W, sx, "artside", .004)
        if i in (1, 3): m.plate([(-.05, .665), (.84, .665), (.84, .93), (-.05, .93)], sx * W, sx, "artlow", .008)
        else: m.plate([(-.12, .66), (.34, .66), (.34, .93), (-.12, .93)], sx * W, sx, "case", .008)
        # hotline notice, wrapped round the back corner and running in behind the fender
        cx, cy = W - c, ry1 - c; pts = [(sx * (W + .007), 2.42)] + [(sx * (cx + (c + .007) * math.cos(math.radians(d))), cy + (c + .007) * math.sin(math.radians(d))) for d in ((0, 18, 36, 54, 72, 90), (0, 30, 60, 90), (0, 90))[lod]]; D = [0]; [D.append(D[-1] + math.dist(p, p2)) for p, p2 in zip(pts, pts[1:])]
        for k in range(len(pts) - 1): u, v = (D[k] / D[-1], D[k + 1] / D[-1]) if sx > 0 else (1 - D[k] / D[-1], 1 - D[k + 1] / D[-1]); m.poly([(*pts[k], .60), (*pts[k + 1], .60), (*pts[k + 1], .935), (*pts[k], .935)], "hotline", [(u, 0), (v, 0), (v, 1), (u, 1)], out=(sx, .3, 0))
        # posts, window bars, rolled plastic, curtains
        posts = [ry0 + .03, .82, 1.86, 2.84]
        for y in posts: m.box(sx * (W - .035), sx * (W + .004), y - .035, y + .035, 1.40, 2.03, "steel" if i > 1 else "paint", skip="td")
        if md:
            for z in ((1.56, 1.69, 1.84) if hi else (1.62, 1.80)): m.tube([(sx * (W - .005), ry0, z), (sx * (W - .005), 2.84, z)], .0095, "tube", 5 if hi else 3)
            r_ = random.Random(3 + i); yy = span(ry0 + .08, 2.80, 22 if hi else 6); m.tube([(sx * (W + .012), y, 1.965 + r_.uniform(-.008, .008)) for y in yy], [.045 + r_.uniform(-.010, .012) for _ in yy], "roll", 7 if hi else 4, True)
        if hi:
            for y in (.05, .6, 1.1, 1.62, 2.1, 2.6): m.box(sx * (W - .05), sx * (W + .066), y, y + .03, 1.90, 2.02, "canvas")
            for y in (.80, 2.82): m.loft([[(sx * (W - .05 + .012 * math.sin(k * 2.1)), y + (k - 4) * .030 * w, z) for k in range(9)] for z, w in ((2.0, 1), (1.72, .45), (1.42, .8))], "cloth", False, out=(sx, 0, 0)); m.loft([[(sx * (W - .06 + .012 * math.sin(k * 2.1)), y + (k - 4) * .030 * w, z) for k in range(9)] for z, w in ((2.0, 1), (1.72, .45), (1.42, .8))], "cloth", False, out=(-sx, 0, 0))
        # panel behind the driver, cut in an S, with its rubber-framed window
        E = curve([(-1.02, .48), (-.96, .66), (-.70, .92), (-.50, 1.18), (-.47, 1.45), (-.60, 1.75), (-.78, 1.95), (-.80, 2.04)], (3, 2, 1)[lod])
        for a, b in zip(E, E[1:]):
            V = [((p - E[0][0]) / .82 if sx > 0 else 1 - (p - E[0][0]) / .82, (z - .48) / 1.56) for p, z in ((a[0], a[1]), (ry0, a[1]), (ry0, b[1]), (b[0], b[1]))]
            m.poly([(sx * W, *a), (sx * W, ry0, a[1]), (sx * W, ry0, b[1]), (sx * W, *b)], L["mid"], V, out=(sx, 0, 0)); m.poly([(sx * (W - .03), *a), (sx * (W - .03), ry0, a[1]), (sx * (W - .03), ry0, b[1]), (sx * (W - .03), *b)], "vinyl2", out=(-sx, 0, 0))
        if md: m.tube([(sx * (W - .012), *p) for p in E], .022, "chrome" if i != 2 else "tube", t)
        if i in (0, 2) or not md: w_ = arc(-.31, 1.86, .05, 0, 90, q) + arc(-.60, 1.86, .05, 90, 180, q) + [(-.42, 1.45)] + arc(-.36, 1.33, .05, 180, 270, q) + arc(-.31, 1.33, .05, 270, 360, q); m.plate(w_, sx * W, sx, "glass", .004); hi and m.tube([(sx * (W + .004), *p) for p in w_], .014, "dark", 5, shut=True)
        m.box(sx * (W - .10), sx * (W + .02), -1.56, -.96, .48, .56, "tread" if md else "steel")
        # benches with a rolled edge, backs
        sec = [(.96, .92), (.52, .92), (.49, .95), (.49, 1.01), (.53, 1.045), (.96, 1.045)] if md else [(.96, .92), (.50, .92), (.50, 1.04), (.96, 1.04)]; m.loft([[(sx * x, y, z) for x, z in sec] for y in (-.52, 3.0)], "vinyl", caps=True); m.box(sx * .56, sx * .60, -.5, 2.95, .62, .92, "steel", skip="tdfb")
        sec = [(.955, 1.10), (.90, 1.10), (.875, 1.14), (.885, 1.38), (.955, 1.40)]; m.loft([[(sx * x, y, z) for x, z in sec] for y in (-.52, 3.0)], "vinyl", caps=True) if md else None
        # back: hammered sheet, lamps, bent grab tubes
        m.box(sx * .44, sx * .90, ry1 + .001, ry1 + .008, .99, 1.38, "crumple"); m.sheet(lambda u, v: (sx * u, ry1, v), [.40, .46], [.48, 2.04], "steel", (0, 1, 0), back="steel")
        for x, z, h, mt in ((.80, .80, .06, "tail"), (.62, .80, .045, "amber")): m.lathe((sx * x, ry1 + .03, z), "y", [(-.03, h), (.0, h * 1.12), (.014, h)], (12, 8, 5)[lod], "chrome"); g = arc(0, 0, h, 0, 360, (12, 8, 5)[lod])[:-1]; m.poly([(sx * x + a, ry1 + .044, z + b) for a, b in g], mt, out=(0, 1, 0))
        if md:
            for x, d in ((.42, .05), (.50, .09)) if hi else ((.44, .07),): m.tube(curve([(sx * x, ry1, .55), (sx * x, ry1 + d, .66), (sx * x, ry1 + d, 1.40), (sx * x, ry1 + .01, 1.52), (sx * x, ry1 + .01, 2.04)], 3 if hi else 1), .017, "tube", t)
            m.box(sx * .62, sx * .90, 2.40, 2.412, .16, .44, "flap_" + L["flap"])
            m.tube([(sx * .27, y, 1.93) for y in (-.4, 2.95)], .016, "tube", t)                       # ceiling grab rail
            m.box(sx * .60, sx * .63, -.3, 2.9, 1.985, 2.0, "neonblue" if sx > 0 else "neonred")
        # mirrors on brackets, air horns
        m.box(sx * 1.09, sx * 1.23, -1.62, -1.55, 1.46, 1.78, "chrome", b="glass")
        if md: [m.tube([(sx * .95, -1.50, z), (sx * 1.12, -1.57, z)], .010, "chrome", t) for z in (1.52, 1.76)]
        if hi and "horns" in L: m.tube(curve([(sx * .94, -1.50, 2.12), (sx * 1.02, -1.68, 2.13), (sx * 1.06, -1.80, 2.17), (sx * 1.06, -1.83, 2.27)], 3), .024, "chrome", 7, True)
    # --- back door header, step, bumper, spare wheel under the tail
    m.box(-.44, .44, ry1 - .02, ry1 + .001, 1.94, 2.05, "steel"); m.box(-.80, .80, 3.285, 3.312, 1.95, 2.10, "steel", b="ban_" + L["back"])
    m.box(-.46, .46, ry1, 3.40, .36, .40, "steel", t="tread"); m.box(-.40, .40, 3.0, ry1, .40, .56, "steel"); [m.box(sx * .46, sx * .98, 3.14, 3.24, .44, .56, "steel") for sx in (1, -1)]; m.box(.52, .86, 3.24, 3.25, .46, .55, "plate", skip="lrtdf")
    if hi: [m.tube([(sx * .43, 3.05, .54), (sx * .43, 3.38, .40)], .014, "tube", 5) for sx in (1, -1)]; m.tube(curve([(-.55, -1.2, .40), (-.55, .9, .36), (-.42, 1.62, .54), (-.55, 2.4, .36), (-.55, 3.22, .34)], 4), .028, "dark", 6, True)
    # --- roof: steel gutter band all round, a crown rolled in from it, lining of quilted sheet
    q2 = (5, 3, 1)[lod]; y0, y1 = -1.74, 3.30; ring = lambda d, z: [(x, y, z) for x, y in rrect(1.05, y0, y1, .30, q2, d)]
    m.loft([ring(0, 1.995), ring(0, 2.085)], "steel", out=None); prof2 = [(0, 2.085), (.012, 2.105), (.05, 2.155), (.14, 2.205), (.32, 2.245), (.62, 2.265)] if hi else [(0, 2.085), (.05, 2.155), (.32, 2.25)] if md else [(0, 2.085), (.18, 2.23)]
    ctr = (0, .7, 1.2); rs = [ring(d, z) for d, z in prof2]
    for a, b in zip(rs, rs[1:]):
        for k in range(len(a)):
            j = (k + 1) % len(a); P = [a[k], a[j], b[j], b[k]]; m.poly(P, L["roof"], [((p[1] - y0) / (y1 - y0), .5 + p[0] / 2.2) for p in P], frm=ctr)
    m.poly(rs[-1], L["roof"], [((p[1] - y0) / (y1 - y0), .5 + p[0] / 2.2) for p in rs[-1]], out=(0, 0, 1))
    for a, b in zip(span(y0 + .05, y1 - .05, 6), span(y0 + .05, y1 - .05, 6)[1:]): [m.poly([(x, a, 2.0), (x + 1.0, a, 2.0), (x + 1.0, b, 2.0), (x, b, 2.0)], "quilt", out=(0, 0, -1)) for x in (-1.0, 0)]
    if md: m.tube([(x, y, 2.085) for x, y, _ in ring(-.004, 0)], .011, "chrome", 4, shut=True)
    if i == 2: [m.plate([(-.55, 2.0), (2.85, 2.0), (2.85, 2.08), (-.55, 2.08)], sx * 1.05, sx, "coop", .004) for sx in (1, -1)]
    # the painted name over the windscreen, following the crown of the roof
    hx = span(-.90, .90, (8, 4, 2)[lod]); top_ = lambda x: 2.215 - .07 * (abs(x) / .9) ** 3; hy = lambda x, z: -1.795 + .025 * (abs(x) / .9) ** 2 + (z - 1.985) * .12
    for a, b in zip(hx, hx[1:]): P = [(a, 1.985), (b, 1.985), (b, top_(b)), (a, top_(a))]; m.poly([(x, hy(x, z), z) for x, z in P], f"head{i}", [((x + .9) / 1.8, (z - 1.985) / (top_(x) - 1.985)) for x, z in P], out=(0, -1, 0)); m.poly([(a, hy(a, top_(a)), top_(a)), (b, hy(b, top_(b)), top_(b)), (b, -1.55, top_(b) + .02), (a, -1.55, top_(a) + .02)], "steel", out=(0, 0, 1)); m.poly([(a, hy(a, 1.985), 1.985), (b, hy(b, 1.985), 1.985), (b, -1.48, 1.985), (a, -1.48, 1.985)], "steel", out=(0, 0, -1))
    if md: m.tube([(x, hy(x, 1.985) - .004, 1.985) for x in hx], .012, "chrome", t); m.tube([(x, hy(x, top_(x)) - .002, top_(x)) for x in hx], .010, "chrome", t)
    if hi:
        for x, c1 in ((-.95, "neongreen"), (-.82, "amber"), (.82, "amber"), (.95, "neongreen")): m.lathe((x * 1.05, -1.66, 2.115), "y", [(-.06, 0), (-.045, .022), (0, .026), (.04, .01)], 7, c1)
        if i in (2, 3):                                                            # luggage rail
            for sx in (1, -1): m.tube([(sx * .78, y, 2.36) for y in (-1.2, 2.9)], .013, "tube", 5); [m.tube([(sx * .78, y, 2.20), (sx * .78, y, 2.36)], .010, "tube", 5) for y in (-1.2, -.2, .85, 1.9, 2.9)]
            for y in (-1.2, -.2, .85, 1.9, 2.9): m.tube([(-.78, y, 2.36), (.78, y, 2.36)], .010, "tube", 5)
    return m

def motorcycle(m, X, i, lod, cowl=False):
    hi, md = lod == 0, lod < 2; n = (20, 12, 7)[lod]; t = (6, 4, 3)[lod]; q = (3, 2, 1)[lod]; r = .30
    m.wheel("WheelF", X, -.86, r, .085, n, "bike"); m.wheel("WheelB", X, .42, r, .10, n, "bike")
    # --- motorcycle: forks, tank, saddle, engine, exhaust, guards
    if md:
        for d in (-.07, .07): m.tube([(X + d, -.86, r), (X + d, -.72, .60), (X + d, -.58, .92)], .017, "chrome", t)
        m.tube([(X, -.58, .88), (X, -.30, .62), (X, .02, .56), (X, .40, .62)], .022, "dark", t); m.tube([(X, -.56, .80), (X, -.38, .32), (X, .02, .26)], .022, "dark", t)
        for d in (-.08, .08): m.tube([(X + d, .42, r), (X + d, .02, .32)], .016, "dark", t); m.tube([(X + d, .42, r + .02), (X + d, .30, .66)], .024, "chrome", t)
        for (y, rr, a0, a1) in ((-.86, r + .035, 20, 165), (.42, r + .04, 0, 150)):
            m.sheet(lambda u, v: (X + v, y + rr * math.cos(math.radians(u)), r + (rr - .25 * abs(v)) * math.sin(math.radians(u))), span(a0, a1, 8 if hi else 4), [-.065, 0, .065] if hi else [-.065, .065], "paintp" if i else "chrome", lambda u, v: (v * 2, math.cos(math.radians(u)), math.sin(math.radians(u))), back="dark", thick=.006)
    tank = lambda y, w, z0, z1: [(X + a, y, z0 + (z1 - z0) * b) for a, b in ((-w * .8, 0), (-w, .35), (-w * .8, .8), (-w * .35, 1), (w * .35, 1), (w * .8, .8), (w, .35), (w * .8, 0))]
    m.loft([tank(*a) for a in ((-.50, .07, .74, .86), (-.42, .125, .68, .93), (-.25, .13, .66, .93), (-.08, .085, .68, .84))], "paintp", caps=True)
    m.loft([tank(*a) for a in ((-.12, .08, .70, .80), (.05, .12, .70, .795), (.30, .13, .70, .80), (.62, .12, .72, .84), (.70, .07, .76, .84))], "vinyl2", caps=True); m.box(X - .10, X + .10, .0, .30, .50, .70, "paint2p")
    m.box(X - .11, X + .11, -.30, .12, .24, .42, "engine"); m.box(X - .085, X + .085, -.30, -.12, .42, .62, "fins"); m.lathe((X + .11, -.02, .32), "x", [(0, .10), (.03, .09), (.035, 0)], (10, 8, 5)[lod], ["steel", "steel"])
    m.tube(curve([(X + .05, -.31, .50), (X + .08, -.42, .40), (X + .13, -.30, .22), (X + .14, .10, .22), (X + .15, .30, .26), (X + .15, .78, .33)], 3 if hi else 1), [.018] * (13 if hi else 5) + [.036] * (3 if hi else 1), "chrome", t + 1, True)
    if md:
        m.tube(curve([(X - .36, -.40, .99), (X - .28, -.46, 1.02), (X - .10, -.56, .98), (X + .10, -.56, .98), (X + .28, -.46, 1.02), (X + .36, -.40, .99)], 2), .012, "chrome", t); [m.tube([(X + s * .30, -.445, 1.01), (X + s * .40, -.37, .985)], .019, "dark", t, True) for s in (1, -1)]
        [m.tube([(X + s * .24, -.48, 1.02), (X + s * .27, -.47, 1.18)], .007, "chrome", 4) for s in (1, -1)]; [m.lathe((X + s * .28, -.47, 1.22), "y", [(-.02, 0), (-.012, .05), (.004, .052), (.005, 0)], 10, ["chrome", "chrome", "glass"]) for s in (1, -1)]
        m.box(X - .17, X + .17, -.36, -.30, .24, .27, "dark"); m.box(X - .05, X + .05, .70, .75, .70, .77, "tail")
    if not cowl: m.lamp(X, -.70, .88, .085, (14, 8, 6)[lod])
    else:                                                                          # square lamp in a boxy cowl with the unit number, rubber gaiters
        K = lambda y, w, z0, z1: [(X + a, y, z) for a, z in ((-w, z0 + .03), (-w, z1 - .05), (-w * .7, z1), (w * .7, z1), (w, z1 - .05), (w, z0 + .03), (w * .8, z0), (-w * .8, z0))]
        m.loft([K(-.52, .10, .80, 1.06), K(-.64, .135, .77, 1.09), K(-.735, .13, .75, 1.02), K(-.76, .115, .755, .90)], "dark", caps=True); m.box(X - .09, X + .09, -.775, -.755, .775, .885, "chrome", f="lamp"); m.poly([(X - .085, -.752, .925), (X + .085, -.752, .925), (X + .085, -.745, 1.01), (X - .085, -.745, 1.01)], "num17", out=(0, -1, .1))
        if md: [m.tube([(X + d, -.73, .58), (X + d, -.62, .84)], .030, "rubber", t) for d in (-.07, .07)]; [m.box(X + s_ * .15, X + s_ * .23, -.70, -.66, .84, .875, "amber") for s_ in (1, -1)]
def tricycle(i, lod):
    """The Manila kind, from the author's photograph: small low sidecar, a separate canopy for the driver.
    0: tarpaulin for a windscreen and half the house on the roof. 1: painted, chrome-edged, association number. 2: all stainless, driver has his own windscreen."""
    m = Mesh(); hi, md = lod == 0, lod < 2; n = (20, 12, 7)[lod]; t = (6, 4, 3)[lod]; q = (3, 2, 1)[lod]; X = .47; x0, x1 = -.66, .16; cx, w = (x0 + x1) / 2, (x1 - x0) / 2; r_ = random.Random(11 + i)
    motorcycle(m, X, i, lod, True); m.wheel("WheelS", -.74, .30, .30, .10, n, "bike"); p1, p2 = (("dark", "paint2p"), ("paint", "paint2"), ("steel", "steel"))[i]
    # tub: floor, leaning front board, inner side, open kerb side with a low tail panel
    m.box(x0, x1, -.72, .84, .27, .31, "floor"); LY = lambda z: -.80 + .26 * (z - .30) / 1.15
    m.poly([(x0, LY(.30), .30), (x1, LY(.30), .30), (x1, LY(.74), .74), (x0, LY(.74), .74)], p1, out=(0, -1, 0)); m.poly([(x0, LY(.30) + .02, .30), (x1, LY(.30) + .02, .30), (x1, LY(.74) + .02, .74), (x0, LY(.74) + .02, .74)], "floor", out=(0, 1, 0))
    m.box(x1 - .02, x1, -.72, .84, .30, .86, p1 if i else "steel", r="quilt"); E = curve([(-.02, .31), (.05, .50), (.10, .68), (.26, .84), (.84, .88)], (3, 2, 1)[lod])
    for a, b in zip(E, E[1:]):
        for x, mt, o in ((x0, ("paint", "paint", "steel")[i], (-1, 0, 0)), (x0 + .02, "quilt", (1, 0, 0))): m.poly([(x, *a), (x, .84, a[1]), (x, .84, b[1]), (x, *b)], mt, [(1 - (p + .02) / .86, (z - .31) / .57) for p, z in (a, (.84, a[1]), (.84, b[1]), b)], out=o)
    m.sign(x0, -1, .26, .80, .68, .80, ("ban_saudi", "tname1", "tname0")[i], hi, d=.006)
    m.sheet(lambda u, v: (u, .84, v), [x0, x1], [.30, 1.42], p1 if i else "paint", (0, 1, 0), back="quilt"); m.box(x0 + .12, x1 - .12, .845, .855, 1.02, 1.28, "dark", b="glass"); m.box(x0 + .06, x1 - .06, .845, .86, .74, .90, "steel", b=f"toda{i % 2}"); m.box(cx - .15, cx + .15, .845, .86, .56, .68, "plate"); m.box(x0 + .08, x1 - .08, .845, .858, .36, .50, "steel", b=("ban_heart", "ban_jestoni", "ban_hari")[i])
    for x in (x0 + .06, x1 - .06): m.box(x - .035, x + .035, .845, .87, .56, .66, "tail")
    m.loft([[(x0 + .03, y, z), (x1 - .03, y, z)] for y, z in ((.80, .56), (.34, .56), (.31, .60), (.34, .65), (.78, .65))], "vinyl2" if i else "vinyl", False, out=(0, -.4, 1)); m.box(x0 + .03, x1 - .03, .35, .37, .31, .56, "steel", skip="tdlrb"); m.box(x0 + .03, x1 - .03, .72, .82, .66, 1.05, "vinyl2" if i else "vinyl"); m.box(x0 + .10, x1 - .10, -.46, -.30, .42, .47, "vinyl2" if i else "vinyl")
    # posts, low roof with a sagging canvas edge
    if md: [m.tube([(x, LY(.74), .74), (x, LY(1.42), 1.42)], .015, "dark" if not i else "tube", t) for x in (x0, x1)]; [m.tube([(x, .82, .86), (x, .82, 1.42)], .015, "dark" if not i else "tube", t) for x in (x0, x1)]; m.tube([(x0, *p) for p in E], .013, "tube", t)
    ring = lambda d, z: [(cx + x, y, z) for x, y in rrect(w + .07, -.68, .92, .10, q, d)]
    m.loft([ring(0, 1.385), ring(0, 1.43), ring(.05, 1.465)], ("canvas", "paint", "steel")[i]); m.poly(ring(.05, 1.465), ("canvas", "paint", "steel")[i], out=(0, 0, 1)); m.poly(ring(.01, 1.39), "canvas", out=(0, 0, -1))
    # the front: a campaign tarpaulin tied over it, or clear plastic half rolled up
    if i == 0:
        U, V = span(0, 1, (6, 3, 1)[lod]), span(0, 1, (6, 3, 1)[lod]); wob = {(u, v): r_.uniform(-.012, .012) if 0 < u < 1 else 0 for u in U for v in V}; TP = lambda u, v: (x0 - .01 + (2 * w + .02) * u, LY(.60 + .80 * v) - .03 - .02 * math.sin(math.pi * u) + wob[(u, v)], .60 + .80 * v + (.018 * math.sin(u * 9) if v == 0 else 0)); m.sheet(TP, U, V, "tarp", (0, -1, .2), back="canvas", thick=.004)
    else:                                                                          # upright front with a small rubber-framed window and the body number
        fq = lambda xa, xb, za, zb, mt, d=.0, uv=None: m.poly([(xa, LY(za) - d, za), (xb, LY(za) - d, za), (xb, LY(zb) - d, zb), (xa, LY(zb) - d, zb)], mt, uv, out=(0, -1, 0)); fq(x0, x1, .74, 1.40, "paint" if i == 1 else "steel"); m.poly([(x0, LY(.74) + .02, .74), (x1, LY(.74) + .02, .74), (x1, LY(1.4) + .02, 1.40), (x0, LY(1.4) + .02, 1.40)], "quilt", out=(0, 1, 0))
        wx = w - .06; g_ = arc(cx + wx - .05, 1.23, .05, 0, 90, q) + arc(cx - wx + .05, 1.23, .05, 90, 180, q) + arc(cx - wx + .05, .99, .05, 180, 270, q) + arc(cx + wx - .05, .99, .05, 270, 360, q); m.poly([(x, LY(z) - .006, z) for x, z in g_], "glass", [((x - cx + wx) / 2 / wx, (z - .94) / .34) for x, z in g_], out=(0, -1, 0)); m.poly([(x, LY(z) + .026, z) for x, z in g_], "glass", out=(0, 1, 0)); md and m.tube([(x, LY(z) - .008, z) for x, z in g_], .013, "dark", t, shut=True)
        m.loft([[(x, LY(1.30) - .012, 1.30), (x, LY(1.30) - .075, 1.315), (x, LY(1.42) - .03, 1.43)] for x in (x0 - .02, x1 + .02)], "steel", False, out=(0, -1, .3)); fq(cx - .30, cx + .30, .955, 1.0, ("ban_fast", "ban_quiapo")[i - 1], .012)
        if i == 2: [fq(cx + a0, cx + a0 + .09, .46, .92, "yellow", .004) for a0 in (-.36, -.10, .22)]
        fq(cx - .19, cx + .19, .56, .86, ("body116", "body0143")[i - 1], .012); m.lamp(x1 - .04, LY(.90) - .05, .90, .045, (10, 6, 5)[lod], .05); hi and m.lathe((x0 + .02, LY(1.5) - .02, 1.54), "y", [(.05, .02), (.03, .042), (-.01, .046), (-.015, 0)], 10, ["dark", "chrome", "yellow"])
        if md: [m.tube([(x, LY(z) - .004, z) for z in (.31, .74, 1.40)], .014, "chrome", t) for x in (x0, x1)]; m.tube([(x0, LY(.92) - .004, .92), (x1, LY(.92) - .004, .92)], .008, "chrome", 4)
    # tattered side cloth, a towel by the driver
    def cloth(x, y0, y1, z0, z1, mat):
        k = 8 if hi else 3; g = [(x + .015 * math.sin(j * 2.2), y0 + (y1 - y0) * j / k) for j in range(k + 1)]; lo = [z0 + r_.uniform(0, .07) for _ in g]
        for a, b, c1, d1 in zip(g, g[1:], lo, lo[1:]): [m.poly([(a[0] + e * .002, a[1], z1), (b[0] + e * .002, b[1], z1), (b[0] + e * .002, b[1], d1), (a[0] + e * .002, a[1], c1)], mat, out=(e, 0, 0)) for e in (1, -1)]
    if i < 2: cloth(x0 - .03, -.60, -.38, .86 + .3 * i, 1.39, "sack" if not i else "roll"); cloth(x1 + .05, .10, .34, .80, 1.40, "cloth")
    # what lives on the roof
    if md:
        def bundle(p, rad, mat, k=8): m.tube([(x, y, z) for x, y, z in p], [rad * f * r_.uniform(.85, 1.15) for f in (.55, 1, 1.05, .95, .5)][:len(p)], mat, k if hi else 5, True)
        if i < 2: bundle([(x0 - .02 + .16 * k, -.50 + .3 * i + .02 * k, 1.53) for k in range(5)], .085, "sack")
        if i == 0: bundle([(x0 + .06 + .15 * k, -.28, 1.53) for k in range(5)], .075, "canvas"); m.box(x0 + .05, x0 + .62, -.12, .50, 1.47, 1.485, "ply"); m.box(x0 + .16, x0 + .74, .02, .66, 1.487, 1.502, "ply"); m.tube([(x1 - .06, -.02, 1.55), (x1 - .06, .16, 1.55), (x1 - .06, .19, 1.55), (x1 - .06, .24, 1.55)], [.075, .075, .03, .03], "roll", 8 if hi else 5, True)
        elif i == 2 and hi: [m.tube([(x, .6, 1.46), (x + .02, .68, 1.75), (x + .05, .80, 2.0)], .004, "chrome", 3) for x in (x0 + .1, x0 + .2)]; [m.tube([(x, -.4, 1.53), (x, .7, 1.53)], .011, "chrome", 5) for x in (x0 + .04, x1 - .04)]
        if hi and i == 0: [m.tube([(x0 - .07, y, 1.41), (x0 + .02, y, 1.60), (cx, y + .02, 1.625), (x1 - .02, y, 1.60), (x1 + .07, y, 1.41)], .005, "red" if y < -.4 else "dark", 3) for y in (-.52, -.26)]
    # nose bars: a hoop and three level rails swept round the front
    for z, d in ((.23, 0), (.29, .025), (.35, .04)) if md else ((.29, 0),): m.tube(curve([(x0 + .02, -.74, z + .03), (x0 + .10, -.93 + d, z), (cx, -.985 + d, z - .01), (x1 - .10, -.93 + d, z), (x1 - .02, -.74, z + .03)], 3 if hi else 1), .012 if md else .03, "dark" if not i else "chrome", t)
    if md: m.tube(curve([(cx - .28, -.90, .25), (cx - .28, -.93, .42), (cx - .22, -.93, .47), (cx + .22, -.93, .47), (cx + .28, -.93, .42), (cx + .28, -.90, .25)], 2 if hi else 1), .015, "dark" if not i else "chrome", t)
    # wheel guard and the struts to the motorcycle
    G = arc(.30, .28, .335, 8, 172, (10, 6, 3)[lod])
    for a, b in zip(G, G[1:]): o = unit((0, (a[0] + b[0]) / 2 - .30, (a[1] + b[1]) / 2 - .28)); m.poly([(-.82, *a), (x0, *a), (x0, *b), (-.82, *b)], "dark" if not i else "steel", out=o); m.poly([sub(p, mul(o, .01)) for p in ((-.82, *a), (x0, *a), (x0, *b), (-.82, *b))], "dark", out=mul(o, -1))
    if md: [m.tube([(x1, y, z), (X - .06, y, z)], .018, "dark", t) for y, z in ((-.30, .32), (.10, .32), (.30, .64))]
    # driver's own canopy: arched, higher, drooping at the front, with a plastic visor full of stickers
    cw = .36; CZ = lambda u, y: 1.80 - .10 * abs(u) ** 2.4 - (.10 * ((-.35 - y) / .40) ** 2 if y < -.35 else 0); us, ys = span(-1, 1, (8, 4, 2)[lod]), [-.75, -.62, -.35, .20, .62] if md else [-.75, -.35, .62]; cn = lambda u, v: (u * .6, -.3 if v < -.4 else 0, 1); m.sheet(lambda u, v: (X + cw * u, v, CZ(u, v)), us, ys, ("canvas", "dark", "steel")[i], cn, back="canvas", thick=.012)
    if md:
        m.tube([(X + cw * u, -.75, CZ(u, -.75)) for u in us], .012, "tube", t); m.tube([(X + cw * u, .62, CZ(u, .62)) for u in us], .010, "tube", t); m.tube([(x1 - .01, -.30, 1.42), (X - cw * .8, -.30, CZ(.8, -.30))], .014, "tube", t); m.tube([(x1 - .01, .50, 1.42), (X - cw * .8, .50, CZ(.8, .50))], .014, "tube", t); m.tube([(X + .16, .58, .70), (X + .24, .60, 1.2), (X + .26, .58, CZ(.72, .58))], .013, "tube", t)
        for e in (1, -1) if i < 2 else (): m.poly([(X - .30, -.752 - e * .002, 1.44), (X + .30, -.752 - e * .002, 1.44), (X + .31, -.752 - e * .002, 1.645), (X - .31, -.752 - e * .002, 1.645)], "glass", out=(0, -e, 0))
        for b_, x, z, h in ((("ban_bonjovi", -.12, 1.575, .046), ("toda0", .16, 1.56, .07), ("ban_hudas", .02, 1.475, .040)) if i == 0 else (("ban_driver", 0, 1.57, .05), ("ban_dubai", -.10, 1.49, .045)) if i == 1 else (("ban_bonjovi", 0, 1.335, .062), ("ban_hudas", 0, 1.25, .05))): ww = h * (8.9 if "ban" in b_ else 4.3) / 2 * .8; m.poly([(X + x - ww, -.757, z - h / 2), (X + x + ww, -.757, z - h / 2), (X + x + ww, -.757, z + h / 2), (X + x - ww, -.757, z + h / 2)], b_, out=(0, -1, 0))
    if i == 2:                                                                     # driver's windscreen: stainless board with a window, held on two struts
        for y, o in ((-.752, -1), (-.740, 1)): m.poly([(X - .31, y, 1.18), (X + .31, y, 1.18), (X + .345, y, 1.70), (X - .345, y, 1.70)], "steel", out=(0, o, 0))
        g_ = arc(X + .22, 1.61, .04, 0, 90, q) + arc(X - .22, 1.61, .04, 90, 180, q) + arc(X - .22, 1.44, .04, 180, 270, q) + arc(X + .22, 1.44, .04, 270, 360, q)
        for y, o in ((-.755, -1), (-.737, 1)): m.poly([(x, y, z) for x, z in g_], "glass", [((x - X + .26) / .52, (z - 1.40) / .25) for x, z in g_], out=(0, o, 0))
        if md: m.tube([(x, -.757, z) for x, z in g_], .010, "dark", t, shut=True); [m.tube([(X + e * .30, -.745, 1.20), (X + e * .30, -.70, .95), (X + e * .12, -.55, .80)], .011, "chrome", t) for e in (1, -1)]
    if hi: m.box(cx - .3, cx + .3, .20, .22, 1.37, 1.385, "neonblue" if i else "neonred"); m.box(X - .2, X + .22, -.10, .28, 1.79, 1.80, "ply") if i == 0 else None
    return m

def to_object(m, name, unit=1):
    """unit=100 for export: the game expects centimetres in the file."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c * unit for c in p) for p in m.v], [], m.f); L = me.uv_layers.new(name="UVMap"); k = 0
    for u in m.uv:
        for p in u: L.data[k].uv = p; k += 1
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(bpy.data.materials.get("Vehicle") or bpy.data.materials.new("Vehicle"))
    G = {b: o.vertex_groups.new(name=b) for b in sorted({*m.bone})}; by = {}
    for j, b in enumerate(m.bone): by.setdefault(b, []).append(j)
    for b, v in by.items(): G[b].add(v, 1, "REPLACE")
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008 * unit); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5 * unit); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38)); return o
def rig(o, m):
    a = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature")); bpy.context.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode="EDIT")
    for n, p in [("Root", (0, 0, 0))] + [(k, w["pivot"]) for k, w in m.wheels.items()]:
        b = a.data.edit_bones.new(n); b.head = [c * 100 for c in p]; b.tail = (p[0] * 100, p[1] * 100, p[2] * 100 + 20)
        if n != "Root": b.parent = a.data.edit_bones["Root"]
    bpy.ops.object.mode_set(mode="OBJECT"); o.modifiers.new("Armature", "ARMATURE").object = a; return a
def export(path, objs, kinds, bake):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, axis_forward="-Z", axis_up="Y", bake_space_transform=bake, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             object_types=kinds, use_triangles=True, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
MAPS = (("BaseColorMap", "BaseColor"), ("NormalMap", "Normal"), ("MaskMap", "MaskMap"), ("ControlMask", "ControlMask"), ("Emissive0", "Emissive0"))
MODELS = {f"BYHJeepney0{i + 1}": (jeepney, i) for i in range(5)} | {f"BYHTricycle0{i + 1}": (tricycle, i) for i in range(3)}
if __name__ == "__main__":
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.scale_length = .01; wheels = {}
    for name, (fn, i) in MODELS.items():
        d = f"{out}/{name}"; os.makedirs(d, exist_ok=True); cnt = []
        for lod in range(3):
            m = fn(i, lod); o = to_object(m, name + (f"_LOD{lod}" if lod else ""), 100); cnt.append(len(o.data.polygons)); vg = [g.name for g in o.vertex_groups]
            a = rig(o, m); export(f"{d}/{o.name}.fbx", [o, a], {"MESH", "ARMATURE"}, True); bpy.data.objects.remove(a)     # not parented: the mesh keeps the game's axes
            if lod == 0: size = [round(max(p[k] for p in m.v) - min(p[k] for p in m.v), 2) for k in range(3)]; assert min(p[2] for p in m.v) > -.002, min(p[2] for p in m.v); wheels[name] = dict(size_m=size, wheels=m.wheels)
            bpy.data.objects.remove(o)
        json.dump({"useProceduralAnimation": True, "sharedAssets": {f"*{{Model}}/_{k}": f"../BYHAtlas/BYHAtlas_{t}.png" for k, t in MAPS}}, open(f"{d}/settings.json", "w"), indent=2)
        print(name, "tris", cnt, "size", size)
    os.makedirs(f"{out}/BYHAtlas", exist_ok=True)
    for _, t in MAPS: shutil.copy(f"{HERE}/atlas/Atlas_{t}.png", f"{out}/BYHAtlas/BYHAtlas_{t}.png")
    json.dump(wheels, open(f"{out}/../wheels.json", "w"), indent=1)
