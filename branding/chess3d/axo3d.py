"""Axo in 3D, for Auxo Chess's 3D table: the Auxo helper bot (branding/axo/axo-wave.svg) as glTF parts.

  python3.11 axo3d.py OUTDIR [--preview FILE]

Each part is its own file, so the 3D view can move it: his head tilts, his eyes blink and change shape, his
hands float about, pick up pieces and smash the board when he loses.

  axo-head.glb        the glossy black head: the visor, the ear pods, the antenna (no ball: the view
                      draws it, so it can glow and blink). Its origin is the neck, so it nods.
  axo-body.glb        the little body under it, with the accent band and the glowing Auxo peak
  axo-hand.glb        one floating hand (both are this one)
  axo-eye.glb         an eye: a glowing pill
  axo-eye-happy.glb   a happy eye: ∩
  axo-mouth.glb       a smile (turned over, a frown)
  axo-mouth-o.glb     an "o" (shocked)
  axo-sign.glb        the Auxo mark in neon, for the wall behind him

The materials the view recolours to your accent are called "accent" (the ear pods, the bands) and "glow"
(the eyes, the mouth, the peak); "shell" and "visor" stay black.

A square is 1 unit, like chessset.py; glTF is Y up, and Axo faces +Z (towards you across the board).
ANCHORS below are where the parts go, in the same units: board3d.qml uses the same numbers.
"""
import math
import os
import sys

import bpy
import bmesh  # after bpy: the bpy module sets bmesh up

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chessset import assign  # noqa: E402

D = math.radians

# Blender is Z up and Axo faces -Y; glTF (and the view) is Y up and he faces +Z: (x, y, z) → (x, z, -y)
HEAD = dict(a=2.1, b=1.5, c=1.65, n=3.0)            # half width, half depth, half height
NECK = HEAD["c"]                                     # the head's centre above its origin (the neck)
VISOR_Y = -1.63                                      # just in front of the visor glass
ANCHORS = {                                          # in glTF units, relative to each part's origin
    "head": {"eyeL": (-0.7, NECK + 0.08, 1.63), "eyeR": (0.7, NECK + 0.08, 1.63),
             "mouth": (0.0, NECK - 0.55, 1.63), "ball": (0.42, NECK + 2.62, 0.0)},
    "body": {"top": (0.0, 0.0, 0.0), "jet": (0.0, -1.75, 0.0)},
}


# ── shapes ────────────────────────────────────────────────────────────────────────────────────
def superellipsoid(name, a, b, c, n=3.0, loc=(0, 0, 0), cuts=20, taper=0.0):
    """A rounded box: |x/a|^n + |y/b|^n + |z/c|^n = 1 (n=2 an ellipsoid, higher is boxier), made from a
    cube's grid pushed onto it, so it has no pinched poles. taper narrows the bottom (0.15 = 15%)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        d = v.co.normalized()
        p = [math.copysign(abs(t) ** (2.0 / n), t) for t in d]
        f = 1.0 - taper * (1 - (p[2] + 1) / 2)              # 1 at the top, 1 - taper at the bottom
        v.co = (p[0] * a * f + loc[0], p[1] * b * f + loc[1], p[2] * c + loc[2])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def tube(name, pts, radius, closed=False, res=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = res // 2
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1)
    sp.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.active_object
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def arc_pts(cx, cz, r, a0, a1, y=0.0, n=24):
    return [(cx + r * math.cos(D(a0 + (a1 - a0) * i / n)), y, cz + r * math.sin(D(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def ring(name, rx, ry, z, minor, seg=96):
    """A band round a rounded body (an ellipse, rx across and ry deep, at height z)."""
    pts = [(rx * math.cos(2 * math.pi * i / seg), ry * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    return tube(name, pts, minor, closed=True)


def hug(a, b, c, n, zc, taper, z, out=0.0):
    """How wide and deep superellipsoid(a, b, c, n, centre zc, taper) is at height z: for bands round it."""
    t = max(-1.0, min(1.0, (z - zc) / c))
    w = (1 - abs(t) ** n) ** (1 / n)
    f = 1.0 - taper * (1 - (t + 1) / 2)
    return a * w * f + out, b * w * f + out


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


# ── materials ─────────────────────────────────────────────────────────────────────────────────
def material(name, base, rough, coat=0.0, metal=0.0, emit=None, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*base, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.04
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = strength
    return m


def mats():
    return {
        "shell": material("shell", (0.03, 0.028, 0.034), 0.24, coat=1.0),
        "visor": material("visor", (0.004, 0.002, 0.003), 0.04, coat=1.0),
        "accent": material("accent", (0.75, 0.02, 0.035), 0.3, coat=0.7),
        "glow": material("glow", (0.0, 0.0, 0.0), 0.4, emit=(1.0, 0.13, 0.06), strength=1.0),
        "stalk": material("stalk", (0.04, 0.036, 0.045), 0.35, metal=0.6),
    }


# ── Axo's parts ───────────────────────────────────────────────────────────────────────────────
def head(m):
    h = HEAD
    shell = superellipsoid("head", h["a"], h["b"], h["c"], h["n"], loc=(0, 0, NECK), cuts=28)
    assign(shell, m["shell"])
    visor = superellipsoid("visor", 1.62, 0.32, 0.92, 3.6, loc=(0, -1.3, NECK - 0.05), cuts=20)
    assign(visor, m["visor"])
    ears = []
    for s in (-1, 1):
        e = superellipsoid("ear", 0.27, 0.5, 0.56, 2.4, loc=(s * 2.1, 0.0, NECK - 0.05), cuts=12)
        assign(e, m["accent"])
        ears.append(e)
    stalk = tube("stalk", [(0, 0, NECK + 1.45), (0.0, 0, NECK + 1.8), (0.06, 0, NECK + 2.1), (0.2, 0, NECK + 2.35),
                           (0.38, 0, NECK + 2.55)], 0.06)
    assign(stalk, m["stalk"])
    # a collar under the head, where it sits on the body
    collar = superellipsoid("collar", 0.75, 0.62, 0.16, 2.2, loc=(0, 0, 0.12), cuts=10)
    assign(collar, m["stalk"])
    return join([shell, visor, *ears, stalk, collar], "axo-head")


def body(m):
    shell = superellipsoid("body", 0.92, 0.76, 0.82, 2.8, loc=(0, 0, -0.84), cuts=20, taper=0.2)
    assign(shell, m["shell"])
    band = ring("band", *hug(0.92, 0.76, 0.82, 2.8, -0.84, 0.2, -1.42, 0.035), -1.42, 0.075)
    assign(band, m["accent"])
    peak = tube("peak", [(-0.26, -0.79, -0.78), (0.0, -0.81, -0.42), (0.26, -0.79, -0.78)], 0.055)
    dot = superellipsoid("dot", 0.06, 0.04, 0.06, 2.0, loc=(0, -0.8, -0.24), cuts=4)
    for o in (peak, dot):
        assign(o, m["glow"])
    return join([shell, band, peak, dot], "axo-body")


def hand(m):
    shell = superellipsoid("hand", 0.4, 0.37, 0.37, 2.0, cuts=14)
    assign(shell, m["shell"])
    band = ring("band", 0.33, 0.3, -0.17, 0.045)
    assign(band, m["accent"])
    return join([shell, band], "axo-hand")


def eye(m):
    e = superellipsoid("axo-eye", 0.25, 0.035, 0.37, 2.6, cuts=10)
    assign(e, m["glow"])
    return e


def eye_happy(m):
    e = tube("axo-eye-happy", arc_pts(0, -0.1, 0.24, 15, 165), 0.075)
    assign(e, m["glow"])
    return e


def mouth(m):
    e = tube("axo-mouth", arc_pts(0, 0.2, 0.3, 205, 335), 0.055)
    assign(e, m["glow"])
    return e


def mouth_o(m):
    e = tube("axo-mouth-o", [(0.14 * math.cos(2 * math.pi * i / 40), 0, 0.17 * math.sin(2 * math.pi * i / 40))
                             for i in range(40)], 0.05, closed=True)
    assign(e, m["glow"])
    return e


def neon_sign(m):
    """The Auxo mark as a neon sign, for the wall behind him (about 2 units tall, facing him... and you)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "walls3d"))
    import logo3d
    obs = []
    for o in logo3d.tubes(radius=0.045):
        if o.type == "CURVE":
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.convert(target="MESH")
            o = bpy.context.active_object
        assign(o, m["glow"])
        for poly in o.data.polygons:
            poly.use_smooth = True
        obs.append(o)
    ob = join(obs, "axo-sign")
    ob.rotation_euler = (D(90), 0, 0)           # drawn flat (x, y): stand it up, facing -Y (glTF +Z)
    bpy.ops.object.transform_apply(rotation=True)
    return ob


PARTS = {"axo-head": head, "axo-body": body, "axo-hand": hand, "axo-eye": eye, "axo-eye-happy": eye_happy,
         "axo-mouth": mouth, "axo-mouth-o": mouth_o, "axo-sign": neon_sign}


def export(ob, path):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_normals=True, export_yup=True,
                              export_apply=True)


def build(out):
    os.makedirs(out, exist_ok=True)
    for name, make in PARTS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ob = make(mats())
        export(ob, os.path.join(out, name + ".glb"))
        print("axo", name, len(ob.data.polygons), "faces", flush=True)


def preview(path, samples=48):
    """A quick Cycles portrait of the assembled Axo (to look at him; the view assembles him itself)."""
    from chessset import reset
    sc = reset(samples)
    m = mats()
    hb = body(m)
    hb.location = (0, 0, 1.75)
    hd = head(m)
    hd.location = (0, 0, 1.75)
    for x in (-1.75, 1.75):
        h = hand(m)
        h.location = (x, -0.5, 1.0 + (0.4 if x > 0 else 0))
    for (x, y, z) in (ANCHORS["head"]["eyeL"], ANCHORS["head"]["eyeR"]):
        e = eye(m)
        e.location = (x, -z, y + 1.75)
    mo = mouth(m)
    mx, my, mz = ANCHORS["head"]["mouth"]
    mo.location = (mx, -mz, my + 1.75)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0.42, 0, 1.75 + NECK + 2.62))
    ball = bpy.context.active_object
    assign(ball, m["glow"])
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.2))
    fl = bpy.context.active_object
    assign(fl, material("floor", (0.05, 0.045, 0.045), 0.5))
    for loc, e, size in (((-5, -6, 8), 1400, 5), ((6, -2, 5), 500, 3), ((2, 6, 6), 900, 3)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        li = bpy.context.active_object
        li.data.energy = e
        li.data.size = size
        li.rotation_euler = (0, 0, 0)
        c = li.constraints.new("TRACK_TO")
        tgt = bpy.data.objects.new("t", None)
        bpy.context.collection.objects.link(tgt)
        tgt.location = (0, 0, 3)
        c.target = tgt
    bpy.ops.object.camera_add(location=(4.5, -11.5, 5.2))
    cam = bpy.context.active_object
    c = cam.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.new("ct", None)
    bpy.context.collection.objects.link(tgt)
    tgt.location = (0, 0, 3.2)
    c.target = tgt
    cam.data.lens = 50
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 600, 600
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--preview" in args:
        preview(args[args.index("--preview") + 1])
        return
    build(args[0] if args else ".")


if __name__ == "__main__":
    main()
