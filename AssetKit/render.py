"""Preview pictures.  python render.py OUT.jpg MODEL,MODEL.. TURN [night] [lod=N] [size=WxH] [cam=x,y,z,tx,ty,tz,lens]
[icon]: on nothing, as PNG, for the vehicle picker. [line=NAME]: as with Write Everywhere and a line of that name, drawn from the real layout files (letters sized by the mod's own rule)."""
import sys, math, bpy, numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from build_kit import *
from build_signs import scale_for
import build_plates as BP
arg = dict(a.split("=") for a in sys.argv if "=" in a); night = "night" in sys.argv; names = sys.argv[2].split(","); turn = float(sys.argv[3]); lod = int(arg.get("lod", 0))
bpy.ops.wm.read_factory_settings(use_empty=True); AT = f"{HERE}/atlas/Atlas_"
b = np.array(Image.open(AT + "BaseColor.png").convert("RGB"), float); c = np.array(Image.open(AT + "ControlMask.png"))
TINT = {"BYHJeepney01": ((236, 232, 222), (242, 190, 20)), "BYHJeepney02": ((136, 14, 26), (136, 14, 26)), "BYHJeepney03": ((18, 92, 66), (52, 56, 60)), "BYHJeepney04": ((30, 60, 150), (200, 30, 40)), "BYHJeepney05": ((228, 62, 22), (236, 232, 222)), "BYHTricycle01": ((30, 56, 110), (60, 64, 70)), "BYHTricycle03": ((150, 20, 26), (236, 186, 30)), "BYHTricycle02": ((10, 122, 58), (232, 232, 226))}
xs = [0]; W = [2.9 if "Jeep" in n else 2.3 for n in names]
for a, b2 in zip(W, W[1:]): xs.append(xs[-1] + (a + b2) / 2)
xs = [x - xs[-1] / 2 for x in xs]
for k, n in enumerate(names):
    fn, i = MODELS[n]; t = b.copy()
    for ch in (0, 1): w = c[..., ch] > 128; t[w] = b[w] / 212 * TINT[n][ch]
    p = f"/tmp/tint_{n}_{sys.argv[1].split('/')[-1]}.png"; Image.fromarray(t.clip(0, 255).astype(np.uint8)).save(p); o = to_object(fn(i, lod), n)
    M = bpy.data.materials.new(n); M.use_nodes = True; M.use_backface_culling = True; nt = M.node_tree; B = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    def tex(path, raw=False):
        q = nt.nodes.new("ShaderNodeTexImage"); q.image = bpy.data.images.load(path)
        if raw: q.image.colorspace_settings.name = "Non-Color"
        return q
    nt.links.new(tex(p).outputs[0], B.inputs["Base Color"]); q = tex(AT + "MaskMap.png", True); q.image.alpha_mode = "CHANNEL_PACKED"; s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(q.outputs[0], s.inputs[0]); nt.links.new(s.outputs[0], B.inputs["Metallic"])
    iv = nt.nodes.new("ShaderNodeInvert"); nt.links.new(q.outputs[1], iv.inputs[1]); nt.links.new(iv.outputs[0], B.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex(AT + "Normal.png", True).outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], B.inputs["Normal"])
    if night: nt.links.new(tex(AT + "Emissive.png").outputs[0], B.inputs["Emission Color"]); B.inputs["Emission Strength"].default_value = 7
    # faces are single-sided in the game, so show them that way here
    g = nt.nodes.new("ShaderNodeNewGeometry"); T = nt.nodes.new("ShaderNodeBsdfTransparent"); X = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g.outputs["Backfacing"], X.inputs[0]); nt.links.new(B.outputs[0], X.inputs[1]); nt.links.new(T.outputs[0], X.inputs[2]); nt.links.new(X.outputs[0], out.inputs[0])
    o.data.materials[0] = M; o.location = (xs[k], 0, 0); o.rotation_euler[2] = math.radians(turn)
    # a number plate, as the game puts one on
    kq = (k * 7 + 3) % BP.JEEPNEYS if "Jeep" in n else BP.JEEPNEYS + (k * 5 + 2) % BP.TRICYCLES; po = BP.part("plate" + n, kq, (BP.FRONT, BP.BACK) if "Jeep" in n else (BP.SIDECAR,)); po.data.transform(Matrix.Scale(.01, 4)); po.location = (xs[k], 0, 0); po.rotation_euler[2] = math.radians(turn)
    pm = po.data.materials[0]; pm.use_nodes = True; pi = pm.node_tree.nodes.new("ShaderNodeTexImage"); pi.image = bpy.data.images.load(f"{HERE}/../Assets/BYHPlateSheet/BYHPlateSheet_BaseColor.png"); pm.node_tree.links.new(pi.outputs[0], pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    if "line" in arg:
        import xml.etree.ElementTree as ET
        side, _, own = arg["line"].partition("|"); side, own = side.strip().upper(), own.strip().upper(); board = own or side.split(" - ")[0]; side += " - " + own if own else ""; words = {"Side": side.replace(" - ", "  -  "), "Board": board}; turn_ = Matrix.Rotation(math.radians(turn), 4, "Z")
        def paint(c):
            z = bpy.data.materials.new("sign"); z.use_nodes = True; z.node_tree.nodes["Principled BSDF"].inputs[0].default_value = [(int(c[q:q + 2], 16) / 255) ** 2.2 for q in (0, 2, 4)] + [1]; return z
        def frame(self_, base):
            v = lambda t: [float(self_.find("transform/" + t).get(q)) for q in "xyz"]; p, (rx, ry, _), sc = v("offsetPosition"), v("offsetRotation"), v("scale"); rx, ry = math.radians(rx), math.radians(ry); g3 = lambda w_: Vector((-w_[0], -w_[2], w_[1]))
            if base is not None: return base @ Matrix.Translation((0, 0, p[2])), sc
            nn, uu = g3((math.sin(ry) * math.cos(rx), -math.sin(rx), math.cos(ry) * math.cos(rx))), g3((math.sin(ry) * math.sin(rx), math.cos(rx), math.cos(ry) * math.sin(rx))); M4 = Matrix((uu.cross(nn), uu, nn)).transposed().to_4x4(); M4.translation = g3(p); return Matrix.Translation((xs[k], 0, 0)) @ turn_ @ M4, sc
        for ch in ET.parse(f"{HERE}/../Mod/layouts/{n}.wedefault.xml").getroot():
            F4, sc = frame(ch.find("self"), None); own_text = ch.find("self/textMesh") is not None
            if not own_text: me = bpy.data.meshes.new("s"); me.from_pydata([(-sc[0] / 2, -sc[1] / 2, 0), (sc[0] / 2, -sc[1] / 2, 0), (sc[0] / 2, sc[1] / 2, 0), (-sc[0] / 2, sc[1] / 2, 0)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new("s", me); bpy.context.collection.objects.link(po); po.matrix_world = F4; me.materials.append(paint(ch.find("self/defaultStyle/color").text))
            t_ = ch.find("self") if own_text else ch.find("children/self")
            if t_ is None: continue
            F5, sc = frame(t_, None if own_text else F4); tx = t_.find("textMesh"); cu = bpy.data.curves.new("t", "FONT"); cu.body = words[tx.find("text").get("formulae").split(";")[1]]; cu.font = bpy.data.fonts.load(f"{HERE}/../Mod/fonts/{tx.get('fontName')}.ttf"); cu.size = 1; cu.body, keep = "H", cu.body; to_ = bpy.data.objects.new("h", cu); bpy.context.collection.objects.link(to_); bpy.context.view_layer.update(); cap1 = to_.dimensions.y; bpy.data.objects.remove(to_); cu.body = keep; cu.size = sc[1] / scale_for(tx.get("fontName"), 1) / cap1; cu.align_x, cu.align_y = "CENTER", "CENTER"; to = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(to); bpy.context.view_layer.update()
            q_ = min(sc[0] / sc[1], float(tx.get("maxWidthMeters")) / max(.001, to.dimensions.x)); to.matrix_world = F5 @ Matrix.Diagonal((q_, 1, 1, 1)); cu.materials.append(paint(t_.find("defaultStyle/color").text))
g = bpy.data.meshes.new("g"); g.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)]); G = bpy.data.objects.new("g", g); bpy.context.collection.objects.link(G); gm = bpy.data.materials.new("g"); gm.use_nodes = True; P = gm.node_tree.nodes["Principled BSDF"]; P.inputs[0].default_value = (.10, .10, .105, 1); P.inputs["Roughness"].default_value = .35 if night else .8; g.materials.append(gm)
S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; nt = w.node_tree
if night: bg.inputs[0].default_value = (.02, .03, .07, 1); bg.inputs[1].default_value = .7
else:                                                                             # sky over a darker street, so the steel has something to reflect
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(tc.outputs["Generated"], sp.inputs[0]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; nt.links.new(sp.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[0].color = .40, (.10, .10, .11, 1); e[1].position, e[1].color = 1, (.22, .42, .85, 1)
    for p, cc in ((.49, (.16, .15, .15, 1)), (.53, (.34, .32, .30, 1)), (.60, (.85, .87, .90, 1)), (.72, (.62, .76, .95, 1))): x = e.new(p); x.color = cc
L = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); L.data.energy = .06 if night else 3.2; L.data.angle = .02; L.rotation_euler = (.75, .2, -.5); bpy.context.collection.objects.link(L)
cam = [float(v) for v in arg.get("cam", "0,-13,2.6,0,0,1.1,42").split(",")]; K = bpy.data.objects.new("c", bpy.data.cameras.new("c")); bpy.context.collection.objects.link(K); K.location = cam[:3]; K.rotation_euler = (Vector(cam[3:6]) - K.location).to_track_quat("-Z", "Y").to_euler(); K.data.lens = cam[6]; S.camera = K
S.render.engine = "CYCLES"; S.cycles.samples = int(arg.get("spp", 32)); S.cycles.use_denoising = True; S.cycles.device = "CPU"; S.view_settings.view_transform = "AgX" if night else "Standard"; S.render.resolution_x, S.render.resolution_y = map(int, arg.get("size", "1500x800").split("x")); S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 90; icon = "icon" in sys.argv; G.hide_render = icon; S.render.film_transparent = icon; S.render.image_settings.file_format = "PNG" if icon else "JPEG"; S.render.image_settings.color_mode = "RGBA" if icon else "RGB"; S.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
