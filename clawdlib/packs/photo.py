"""clawdlib.packs.photo: photoreal sets for Eevee. Scanned Poly Haven models as light instanced meshes, PBR textures with real normal maps, a room
or a sky photographed in 360 degrees, a real LCD screen, a glass, water, moss, a Clawd that looks like a real object.
Import: from clawdlib.packs.photo import * Desk sets are built with 1 unit = 10 cm (K = 10): shadows and depth of field behave better than in metres."""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from ..core import *
from .opera import _N, _m, soft_edges

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PH = os.path.join(ROOT, "assets", "polyhaven")
MODELS = os.path.join(ROOT, "clawdlib", "models"); K = 10.0


# ---------------- scanned models ----------------
def _bake(objs, k, ground=True, name="scan", drop=0.0):
    """Evaluated meshes of these objects joined in one datablock, scaled by k, standing on z = 0, centred in x and y."""
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(Matrix.Scale(k, 4) @ (o.matrix_world if ground or len(objs) > 1 else Matrix.Translation(-o.matrix_world.translation) @ o.matrix_world)); idx = []
        if len(me.uv_layers): me.uv_layers.active.name = "UVMap"
        for m in me.materials:
            if m not in mats: mats.append(m)
            idx.append(mats.index(m))
        if idx: mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_set("material_index", np.array(idx, np.int32)[np.clip(mi, 0, len(idx) - 1)])
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for m in mats: out.materials.append(m)
    v = np.empty(len(out.vertices) * 3, np.float32); out.vertices.foreach_get("co", v); v = v.reshape(-1, 3); lo, hi = v.min(0), v.max(0)
    if ground: out.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] - drop * (hi[2] - lo[2]))))
    out["size"] = [float(x) for x in hi - lo]; return out


_LIB = {}


def scan(aid, pick=None, k=K, each=False, ground=True, drop=0.0, res="2k"):
    """Poly Haven model as mesh datablocks ready for put()/scatter(). pick = words: every one must be in an object's name ('LOD0', '_a'); each=True: one mesh
    per object (dict name -> mesh), else all joined. ground=False keeps the object's own origin (a strand's root). drop = share of the height sunk under z = 0 (stones that sit in the ground)."""
    if aid not in _LIB:
        with bpy.data.libraries.load(os.path.join(PH, aid, f"{aid}_{res}.blend"), link=False) as (s, d): d.objects = list(s.objects)
        O = [o for o in d.objects if o]; col = bpy.data.collections.new("lib_" + aid); SC.collection.children.link(col)
        for o in O: col.objects.link(o)
        for im in bpy.data.images:
            if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
                p = os.path.join(PH, aid, "textures", os.path.basename(im.filepath.replace("\\", "/")))
                if os.path.exists(p): im.filepath = p
        bpy.context.view_layer.update(); _LIB[aid] = (col, O)
    col, O = _LIB[aid]; pick = [pick] if isinstance(pick, str) else (pick or []); S = [o for o in O if o.type == "MESH" and not o.name.startswith(("wdg", "Sphere_stash")) and all(p in o.name for p in pick)]
    if not S: raise ValueError(f"{aid}: nothing matches {pick}; objects: {[o.name for o in O][:40]}")
    return {o.name: _bake([o], k, ground, o.name, drop) for o in S} if each else _bake(S, k, ground, aid, drop)


def clear_scans():
    """Remove the source objects of every scan (call it once the set is built)."""
    for col, O in _LIB.values():
        for o in O:
            if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(col)
    _LIB.clear()


def put(me, loc=(0, 0, 0), rz=0.0, s=1.0, rot=None, parent=None, name=None):
    """An object that shares a mesh. rot = full Euler (else only rz)."""
    o = bpy.data.objects.new(name or me.name, me); COLL.objects.link(o); o.location = loc; o.rotation_euler = rot or (0, 0, rz); o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.parent = parent; return o


def glb(name, mats=None):
    """A Sculta model of clawdlib/models as {material name: object}, mats = {name: material} replaces them."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb")); new = [o for o in bpy.data.objects if o not in before]; root = empty(name)
    for o in new:
        if o.type != "MESH": continue
        M_ = o.matrix_world.copy(); o.parent = root; o.matrix_world = M_
        for s in o.material_slots:
            n = s.material.name.split(".")[0]
            if mats and n in mats: s.material = mats[n]
        soft_edges(o.data, 40)
    return root


def scatter(name, me, P, R=None, S=None, parent=None, wind=0.0):
    """Thousands of instances of one mesh: P (n, 3) places, R (n, 3) Euler angles, S (n,) sizes. wind = slow sway in radians (scene time)."""
    P = np.asarray(P, np.float32).reshape(-1, 3); n = len(P); R = np.zeros((n, 3), np.float32) if R is None else np.asarray(R, np.float32); S = np.ones(n, np.float32) if S is None else np.asarray(S, np.float32)
    pm = bpy.data.meshes.new(name + "_pts"); pm.vertices.add(n); pm.vertices.foreach_set("co", P.ravel()); pm.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", R.ravel()); pm.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", S.ravel())
    src = bpy.data.objects.new(name + "_src", me); o = bpy.data.objects.new(name, pm); COLL.objects.link(o); o.parent = parent; g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    i, u = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"); ob = g.nodes.new("GeometryNodeObjectInfo"); ob.inputs[0].default_value = src; ip = g.nodes.new("GeometryNodeInstanceOnPoints"); L = g.links.new

    def attr(nm, ty): a = g.nodes.new("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
    rot = attr("rot", "FLOAT_VECTOR")
    if wind:
        tm = g.nodes.new("GeometryNodeInputSceneTime"); ps = g.nodes.new("GeometryNodeInputPosition"); mx = g.nodes.new("ShaderNodeVectorMath"); mx.operation = "SCALE"; mx.inputs["Scale"].default_value = 0.22; L(ps.outputs[0], mx.inputs[0]); nz = g.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; L(mx.outputs[0], nz.inputs["Vector"]); ma = g.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY"; ma.inputs[1].default_value = 0.55; L(tm.outputs["Seconds"], ma.inputs[0]); L(ma.outputs[0], nz.inputs["W"])
        sb = g.nodes.new("ShaderNodeVectorMath"); sb.operation = "SUBTRACT"; sb.inputs[1].default_value = (0.5, 0.5, 0.5); L(nz.outputs["Color"], sb.inputs[0]); sc = g.nodes.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = (wind * 2, wind * 2, 0); L(sb.outputs[0], sc.inputs[0]); ad = g.nodes.new("ShaderNodeVectorMath"); L(rot, ad.inputs[0]); L(sc.outputs[0], ad.inputs[1]); rot = ad.outputs[0]
    L(i.outputs[0], ip.inputs["Points"]); L(ob.outputs["Geometry"], ip.inputs["Instance"]); L(rot, ip.inputs["Rotation"]); L(attr("scl", "FLOAT"), ip.inputs["Scale"]); L(ip.outputs[0], u.inputs[0]); o.modifiers.new("scatter", "NODES").node_group = g; return o


# ---------------- textures ----------------
def _tex(nt, aid, what, res, vec, data=False):
    d = os.path.join(PH, aid); p = next((q for q in (os.path.join(d, f"{aid}_{what}_{res}.{e}") for e in ("jpg", "png")) if os.path.exists(q)), None)
    if not p: return None
    im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; n = _N(nt, "ShaderNodeTexImage"); n.image = im; nt.links.new(vec, n.inputs[0]); return n.outputs[0]


def pbr(aid, tile=10.0, res="2k", nor=1.0, name=None, rough=(1.0, 0.0), sat=1.0, val=1.0, wet=False, uv="UVMap"):
    """Photographed surface on real UVs (1 UV unit = 1 scene unit, see slab/ground): colour, roughness * rough[0] + rough[1], tangent normal map.
    wet=True adds a value WET (0..1): a wet film, darker and shiny."""
    m = bpy.data.materials.new(name or aid); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; L = nt.links.new; u = _N(nt, "ShaderNodeUVMap"); u.uv_map = uv; mp = _N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; L(u.outputs[0], mp.inputs[0]); v = mp.outputs[0]
    c = _tex(nt, aid, "diff", res, v); h = _N(nt, "ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val; L(c, h.inputs["Color"]); c = h.outputs[0]; r = _tex(nt, aid, "rough", res, v, True); r = _m(nt, "ADD", _m(nt, "MULTIPLY", r, rough[0]), rough[1]) if r else None; n = _tex(nt, aid, "nor_gl", res, v, True)
    if wet:
        w = _N(nt, "ShaderNodeValue"); w.name = "WET"; w.outputs[0].default_value = 0.0; w = w.outputs[0]; dk = _N(nt, "ShaderNodeHueSaturation"); L(c, dk.inputs["Color"]); L(_m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", w, 0.5)), dk.inputs["Value"]); L(_m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", w, 0.25)), dk.inputs["Saturation"]); c = dk.outputs[0]; r = _m(nt, "MULTIPLY", r, _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", w, 0.8)))
    L(c, p.inputs["Base Color"])
    if r: L(r, p.inputs["Roughness"])
    if n: q = _N(nt, "ShaderNodeNormalMap"); q.uv_map = uv; q.inputs["Strength"].default_value = nor; L(n, q.inputs["Color"]); L(q.outputs[0], p.inputs["Normal"])
    return m


def slab(name, sx, sy, h, m, edge=0.04, z=0.0):
    """Table top: its upper face at z, soft edges, UVs in scene units (the grain runs along x)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, h), verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=edge, segments=4, profile=0.5, affect="EDGES"); bmesh.ops.translate(bm, vec=(0, 0, z - h / 2), verts=bm.verts); uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal; f.smooth = True
        for l in f.loops: c = l.vert.co; l[uv].uv = (c.x, c.y) if abs(n.z) > 0.5 else (c.x, c.z + 3.3) if abs(n.y) > 0.5 else (c.y, c.z + 7.1)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); soft_edges(me, 60); return put(me, name=name)


def ground(name, H, x0, x1, y0, y1, m, parent=None):
    """Height field H[iy, ix] as a smooth mesh, UVs in scene units."""
    ny, nx = H.shape; X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); co = np.stack([X, Y, H], -1).astype(np.float32).reshape(-1, 3); i = np.arange(nx * ny).reshape(ny, nx); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32)); me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); me.update()
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", co[q.ravel(), :2].ravel()); me.materials.append(m); return put(me, name=name, parent=parent)


# ---------------- light and air ----------------
def photo_world(aid, strength=1.0, rot=0.0, res="4k", tint=(1, 1, 1), cam=None, elev=0.0):
    """A place photographed in 360 degrees as the world: lights the set and is the background. cam = strength seen by the camera (default: the same).
    Value nodes S (light) and C (camera) can be keyed; rot turns it, elev tips it (radians)."""
    w = bpy.data.worlds.new(aid); SC.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links.new; bg = nt.nodes["Background"]; tc = _N(nt, "ShaderNodeTexCoord"); mp = _N(nt, "ShaderNodeMapping"); mp.name = "MAP"; mp.inputs["Rotation"].default_value = (elev, 0, rot); env = _N(nt, "ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(PH, aid, f"{aid}_{res}.hdr"), check_existing=True)
    L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0]); mu = _N(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); mu.inputs[1].default_value = tint; L(env.outputs[0], mu.inputs[0]); L(mu.outputs[0], bg.inputs["Color"]); V = {}
    for n, v in (("S", strength), ("C", strength if cam is None else cam)): q = _N(nt, "ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; V[n] = q.outputs[0]
    lp = _N(nt, "ShaderNodeLightPath").outputs["Is Camera Ray"]; L(_m(nt, "ADD", _m(nt, "MULTIPLY", lp, V["C"]), _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, lp), V["S"])), bg.inputs["Strength"]); return w


# ---------------- things ----------------
def lcd(name, image, w, h, strength=6.0, px=None, col=(1, 1, 1)):
    """A real screen facing -y (centre at the origin): the picture on a grid of pixels made of red, green and blue bars that show in close-up and melt from afar.
    Text can be typed: values N (letters shown), X0, ADV (first letter and step in 0..1), CUR (0/1 cursor). px = (columns, rows), default the picture's."""
    im = bpy.data.images.load(image, check_existing=True); im.colorspace_settings.name = "sRGB"; px = px or tuple(im.size); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; p = nt.nodes["Principled BSDF"]; V = {}
    for n, v in (("N", 0.0), ("X0", 0.0), ("ADV", 0.02), ("CUR", 1.0), ("Y0", 0.45), ("Y1", 0.55), ("ES", strength), ("GRID", 1.0)): q = _N(nt, "ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; V[n] = q.outputs[0]
    u = _N(nt, "ShaderNodeUVMap"); u.uv_map = "UVMap"; s = _N(nt, "ShaderNodeSeparateXYZ"); L(u.outputs[0], s.inputs[0]); ux, uy = _m(nt, "MULTIPLY", s.outputs[0], px[0]), _m(nt, "MULTIPLY", s.outputs[1], px[1]); cx, cy = (_m(nt, "DIVIDE", _m(nt, "ADD", _m(nt, "FLOOR", a), 0.5), b) for a, b in ((ux, px[0]), (uy, px[1])))
    cv = _N(nt, "ShaderNodeCombineXYZ"); L(cx, cv.inputs[0]); L(cy, cv.inputs[1]); t = _N(nt, "ShaderNodeTexImage"); t.image = im; t.interpolation = "Closest"; L(cv.outputs[0], t.inputs[0]); edge = _m(nt, "ADD", V["X0"], _m(nt, "MULTIPLY", V["N"], V["ADV"])); shown = _m(nt, "LESS_THAN", cx, edge)
    cur = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", cx, edge), _m(nt, "LESS_THAN", cx, _m(nt, "ADD", edge, V["ADV"]))), _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", cy, V["Y0"]), _m(nt, "LESS_THAN", cy, V["Y1"])), V["CUR"]))
    c1 = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); L(t.outputs[0], c1.inputs[0]); L(shown, c1.inputs["Scale"]); c2 = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); c2.inputs[0].default_value = lin((215, 119, 87)); L(cur, c2.inputs["Scale"]); ad = _N(nt, "ShaderNodeVectorMath"); L(c1.outputs[0], ad.inputs[0]); L(c2.outputs[0], ad.inputs[1]); base = _N(nt, "ShaderNodeVectorMath"); base.inputs[1].default_value = (0.0016, 0.0018, 0.0026); L(ad.outputs[0], base.inputs[0])
    fx, fy = _m(nt, "FRACT", ux), _m(nt, "FRACT", uy); bar = lambda k: _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", fx, (k + 0.5) / 3)), 0.125), _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", fy, 0.5)), 0.43)); rgb = _N(nt, "ShaderNodeCombineXYZ"); [L(_m(nt, "MULTIPLY", bar(k), 4.65), rgb.inputs[k]) for k in range(3)]
    mx = _N(nt, "ShaderNodeMix", data_type="RGBA"); L(V["GRID"], mx.inputs["Factor"]); mx.inputs[6].default_value = (1, 1, 1, 1); L(rgb.outputs[0], mx.inputs[7]); mu = _N(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); L(base.outputs[0], mu.inputs[0]); L(mx.outputs[2], mu.inputs[1]); L(mu.outputs[0], p.inputs["Emission Color"]); L(V["ES"], p.inputs["Emission Strength"]); p.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1); p.inputs["Roughness"].default_value = 0.12
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(m); o = put(me, name=name); return o, m


def liquid(name="water", col=(0.86, 0.95, 0.97), rough=0.0, ior=1.333):
    """Clear water with refraction (screen space)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; p = P_(m); p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Transmission Weight"].default_value = 1.0; p.inputs["IOR"].default_value = ior; p.inputs["Roughness"].default_value = rough
    try: m.use_raytrace_refraction = True; m.surface_render_method = "DITHERED"; m.thickness_mode = "SLAB"
    except Exception as ex: print("liquid setting skipped", ex)
    return m


def thin_water(name, tint=(0.80, 0.91, 0.93), ior=1.333, rough=0.03, body=(0.02, 0.10, 0.12), amount=0.10, method="DITHERED"):
    """A thin clear layer (a puddle, a glass wall): what is behind it shows, tinted, under real reflections; no refraction, so clear things can be seen through each other."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; t = _N(nt, "ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (*tint, 1); g = _N(nt, "ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = rough; g.inputs["Color"].default_value = (1, 1, 1, 1); d = _N(nt, "ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*body, 1)
    a = _N(nt, "ShaderNodeMixShader"); a.inputs[0].default_value = amount; L(t.outputs[0], a.inputs[1]); L(d.outputs[0], a.inputs[2]); f = _N(nt, "ShaderNodeFresnel"); f.inputs["IOR"].default_value = ior; b = _N(nt, "ShaderNodeBump"); b.name = "BUMP"; b.inputs["Strength"].default_value = 0.0; L(b.outputs[0], g.inputs["Normal"]); L(b.outputs[0], f.inputs["Normal"]); x = _N(nt, "ShaderNodeMixShader"); L(f.outputs[0], x.inputs[0]); L(a.outputs[0], x.inputs[1]); L(g.outputs[0], x.inputs[2]); o = _N(nt, "ShaderNodeOutputMaterial"); L(x.outputs[0], o.inputs[0]); m.surface_render_method = method; return m


def foamy(m, amount=1.0, edge=None):
    """White water where the surface is steep and broken, clear water elsewhere (for a simulated liquid). edge = a y below which it fades out unevenly: hides the cut side of a simulation box."""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); p = P_(m); ge = _N(nt, "ShaderNodeNewGeometry"); s = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(ge.outputs["Normal"], s.inputs[0]); q = _N(nt, "ShaderNodeTexNoise"); q.inputs["Scale"].default_value = 14; q.inputs["Detail"].default_value = 6; nt.links.new(ge.outputs["Position"], q.inputs["Vector"])
    st = _m(nt, "SUBTRACT", 1.0, _m(nt, "ABSOLUTE", s.outputs[2])); k = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _m(nt, "ADD", _m(nt, "MULTIPLY", st, 1.1), _m(nt, "MULTIPLY", q.outputs[0], 1.5)), 1.12), 1.7, clamp=True); d = _N(nt, "ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (0.90, 0.95, 1.0, 1); tr = _N(nt, "ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (0.85, 0.95, 1.0, 1); w = _N(nt, "ShaderNodeMixShader"); w.inputs[0].default_value = 0.5; nt.links.new(d.outputs[0], w.inputs[1]); nt.links.new(tr.outputs[0], w.inputs[2])
    x = _N(nt, "ShaderNodeMixShader"); nt.links.new(_m(nt, "MULTIPLY", k, 0.9 * amount), x.inputs[0]); nt.links.new(p.outputs[0], x.inputs[1]); nt.links.new(w.outputs[0], x.inputs[2])
    if edge is None: nt.links.new(x.outputs[0], out.inputs[0]); return m
    y = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(ge.outputs["Position"], y.inputs[0]); q2 = _N(nt, "ShaderNodeTexNoise"); q2.inputs["Scale"].default_value = 2.2; q2.inputs["Detail"].default_value = 4; nt.links.new(ge.outputs["Position"], q2.inputs["Vector"])
    ed = _m(nt, "MULTIPLY", _m(nt, "ADD", _m(nt, "ADD", y.outputs[1], _m(nt, "MULTIPLY", q2.outputs[0], 0.9)), -edge - 0.45), 9.0, clamp=True); t0 = _N(nt, "ShaderNodeBsdfTransparent"); z = _N(nt, "ShaderNodeMixShader"); nt.links.new(ed, z.inputs[0]); nt.links.new(t0.outputs[0], z.inputs[1]); nt.links.new(x.outputs[0], z.inputs[2]); nt.links.new(z.outputs[0], out.inputs[0]); return m


def flat(me):
    """Lay a scanned leaf down: its longest axis along x, its thinnest one up, the hollow side up, centred on the origin."""
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); v = v - v.mean(0); w, e = np.linalg.eigh(np.cov(v.T)); q = np.stack([v @ e[:, 2], v @ e[:, 1], v @ np.cross(e[:, 2], e[:, 1])], 1)
    k = np.polyfit(q[:, 1], q[:, 2], 2)[0]
    if k < 0: q[:, 1:] *= -1
    q[:, 2] -= np.quantile(q[:, 2], 0.02); me.vertices.foreach_set("co", q.astype(np.float32).ravel()); me.update(); me["size"] = [float(x) for x in np.ptp(q, 0)]


def real_clawd(ch, grain=1.0):
    """Turns the character into a real object seen by a macro lens: soft-touch matte skin with pores, faint marks and soft edges, wet black eyes."""
    m = M["or"]; nt = m.node_tree; p = P_(m); L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord"); base = p.inputs["Base Color"]; col = tuple(base.default_value)
    def nz(sc, det, rough=0.5): n = _N(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough; L(tc.outputs["Object"], n.inputs["Vector"]); return n.outputs[0]
    h = _N(nt, "ShaderNodeHueSaturation"); h.inputs["Color"].default_value = col; h.inputs["Saturation"].default_value = 1.12; L(_m(nt, "ADD", 0.93, _m(nt, "MULTIPLY", nz(3.1, 4), 0.14)), h.inputs["Value"]); L(h.outputs[0], base); L(_m(nt, "ADD", 0.46, _m(nt, "MULTIPLY", nz(5.5, 6, 0.65), 0.32)), p.inputs["Roughness"]); p.inputs["Specular IOR Level"].default_value = 0.42
    b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.22 * grain; b.inputs["Distance"].default_value = 0.012; L(_m(nt, "ADD", _m(nt, "MULTIPLY", nz(85, 3, 0.6), 0.75), _m(nt, "MULTIPLY", nz(11, 5), 0.9)), b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); p.inputs["Subsurface Weight"].default_value = 0.08; p.inputs["Subsurface Radius"].default_value = (0.05, 0.02, 0.012); p.inputs["Sheen Weight"].default_value = 0.06; p.inputs["Sheen Roughness"].default_value = 0.5
    e = BLACK if isinstance(BLACK, bpy.types.Material) else None
    if e: q = P_(e); q.inputs["Base Color"].default_value = (0.006, 0.006, 0.007, 1); q.inputs["Roughness"].default_value = 0.16; q.inputs["Coat Weight"].default_value = 1.0; q.inputs["Coat Roughness"].default_value = 0.03
    return ch


def moss_pad(name, r=(1.0, 0.8), h=0.35, n=2600, seed=1, size=1.0, soil="forrest_ground_01", tall=0.25, parent=None):
    """A clump of real moss: an uneven cushion of earth covered with scanned strands. r = half sizes, h = height. Returns its root (lift it, tilt it)."""
    rng = np.random.default_rng(seed); root = empty(name, parent=parent); off = Vector((seed * 7.3, seed * 1.9, 0))

    def top(x, y):
        a = math.atan2(y, x); e = 1 + 0.22 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 0)) + off); d = math.hypot(x / r[0], y / r[1]) / e; q = max(0.0, 1 - d ** 2.6)
        return q ** 0.55 * h * (0.72 + 0.6 * noise.noise(Vector((x * 1.4, y * 1.4, 3)) + off) + 0.25 * noise.noise(Vector((x * 4, y * 4, 1)) + off)), d
    g = 54; xs, ys = np.linspace(-1.3 * r[0], 1.3 * r[0], g), np.linspace(-1.3 * r[1], 1.3 * r[1], g); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = {}
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z, d = top(x, y)
            if d < 1.06: V[i, j] = bm.verts.new((x, y, z - 0.03 if d < 1 else -0.03))
    for i, j in list(V):
        c = [V.get(q) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        if all(c):
            f = bm.faces.new(c); f.smooth = True
            for l in f.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
    me = bpy.data.meshes.new(name + "_soil"); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.get("soil_" + soil) or pbr(soil, 6.0, name="soil_" + soil, val=0.55)); put(me, parent=root)
    P, N_ = [], []
    while len(P) < n:
        x, y = rng.uniform(-1.2, 1.2) * r[0], rng.uniform(-1.2, 1.2) * r[1]; z, d = top(x, y)
        if d < 0.99: e = 0.03; gx, gy = (top(x + e, y)[0] - top(x - e, y)[0]) / (2 * e), (top(x, y + e)[0] - top(x, y - e)[0]) / (2 * e); P.append((x, y, z - 0.035)); N_.append((-gx, -gy, 1.0))
    P = np.array(P); ST = _strands(); names = sorted(ST); small = [q for q in names if "tall" not in q]; big = [q for q in names if "tall" in q]; w = np.where(rng.random(n) < tall * 0.12, rng.integers(0, len(big), n) + len(small), rng.integers(0, len(small), n)); eu = []
    for q in N_: up = Vector(q).normalized().lerp(Vector((0, 0, 1)), 0.35) + Vector(rng.normal(0, 0.16, 3)); eu.append(tuple((up.to_track_quat("Z", "Y") @ Euler((0, 0, rng.uniform(0, 6.28))).to_quaternion()).to_euler()))
    eu = np.array(eu); sc = rng.uniform(0.75, 1.35, n) * size
    for k, q in enumerate(small + big):
        i = np.flatnonzero(w == k)
        if len(i): scatter(f"{name}_{k}", ST[q], P[i], eu[i], sc[i] * (0.8 if k >= len(small) else 1.0), root)
    root["top"] = h; return root


def _strands():
    if "moss_strands" not in _CACHE: _CACHE["moss_strands"] = scan("moss_01", ["moss_strand", "LOD0"], each=True, ground=False)
    return _CACHE["moss_strands"]


_CACHE = {}
