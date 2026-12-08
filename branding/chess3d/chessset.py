"""Auxo Chess: a real Staunton set and boards, made in Blender (bpy) and rendered with Cycles.

  python3.11 chessset.py OUTDIR [sprites] [boards] [glb] [--size N] [--samples N]

  sprites   12 pieces (wK.png … bP.png), boxwood and ebony, seen from above at an angle, with their
            soft contact shadow: 1 square wide and 2 tall, the piece standing in the lower square
  boards    board-walnut.jpg, board-marble.jpg: the whole board from straight above, frame included
            (the frame is 6.5% of the side, like auxo_chess_art.board_geometry with coordinates)
  glb       the six pieces as glTF (pawn.glb …) for the 3D view, plus wood textures

A square is 1 unit. Everything is procedural: no downloaded models, textures or HDRIs.
"""
import math
import os
import random
import sys

import bpy

D = math.radians
KINDS = {"K": "king", "Q": "queen", "R": "rook", "B": "bishop", "N": "knight", "P": "pawn"}


# ── shapes ────────────────────────────────────────────────────────────────────────────────────
def catmull(pts, n=6):
    """A smooth curve through the profile's points (sharp where a point repeats)."""
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def arc(cx, cz, r, a0, a1, n=12):
    return [(cx + r * math.cos(D(a0 + (a1 - a0) * k / n)), cz + r * math.sin(D(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def base(rb):
    return [(0, 0), (rb, 0), (rb, 0.035), (rb - 0.015, 0.055), (rb - 0.005, 0.085), (rb - 0.045, 0.115),
            (rb - 0.03, 0.14), (rb - 0.075, 0.185)]


def lathe(name, profile, seg=96, smooth=True):
    pts = catmull(profile) if smooth else profile
    pts = [(max(0.0, r), z) for r, z in pts]
    verts, faces = [], []
    rings = []
    for r, z in pts:
        if r < 1e-4:
            verts.append((0, 0, z))
            rings.append([len(verts) - 1] * seg)
        else:
            ring = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
                ring.append(len(verts) - 1)
            rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            q = [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]]
            q = list(dict.fromkeys(q))
            if len(q) >= 3:
                faces.append(q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


def boolean(ob, cutter, op="DIFFERENCE"):
    m = ob.modifiers.new("cut", "BOOLEAN")
    m.operation = op
    m.object = cutter
    m.solver = "EXACT"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter)


def cube(size, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return ob


def ball(r, loc):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    return ob


def bevel_round(ob, width=0.008, seg=3):
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = seg
    m.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)


def pawn():
    p = base(0.33) + [(0.2, 0.24), (0.15, 0.36), (0.12, 0.5), (0.21, 0.525), (0.21, 0.56), (0.11, 0.595)]
    p += arc(0, 0.765, 0.18, -65, 90)
    return lathe("pawn", p)


def rook():
    p = base(0.37) + [(0.27, 0.24), (0.24, 0.42), (0.235, 0.62), (0.26, 0.72), (0.31, 0.765), (0.31, 0.8),
                      (0.28, 0.83), (0.31, 0.86), (0.32, 1.04), (0.32, 1.04), (0.23, 1.04), (0.23, 1.04), (0.23, 0.9),
                      (0.23, 0.9), (0, 0.9)]
    ob = lathe("rook", p)
    for k in range(4):                                  # the battlements: four slots cut in the rim
        a = D(90 * k)
        c = cube((0.13, 0.2, 0.09), (0.29 * math.sin(a), -0.29 * math.cos(a), 1.04), rot=(0, 0, a))
        boolean(ob, c)
    bevel_round(ob, 0.006, 2)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def bishop():
    p = base(0.36) + [(0.24, 0.24), (0.17, 0.4), (0.13, 0.62), (0.205, 0.655), (0.205, 0.69), (0.15, 0.71),
                      (0.215, 0.74), (0.11, 0.78), (0.16, 0.83), (0.19, 0.93), (0.18, 1.02), (0.13, 1.12),
                      (0.06, 1.19), (0.035, 1.205)]
    p += arc(0, 1.255, 0.055, -60, 90, 8)
    ob = lathe("bishop", p)
    c = cube((0.5, 0.035, 0.32), (0.08, 0, 1.07), rot=(0, D(-38), 0))       # the mitre's slit
    boolean(ob, c)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def queen():
    p = base(0.39) + [(0.27, 0.25), (0.19, 0.42), (0.145, 0.7), (0.135, 0.9), (0.215, 0.945), (0.215, 0.985),
                      (0.155, 1.01), (0.225, 1.05), (0.13, 1.09), (0.17, 1.18), (0.25, 1.33), (0.255, 1.36),
                      (0.19, 1.385), (0.12, 1.43), (0.05, 1.465)]
    p += arc(0, 1.51, 0.06, -50, 90, 8)
    obs = [lathe("queen", p)]
    for k in range(10):                                  # the crown's points
        a = 2 * math.pi * k / 10
        obs.append(ball(0.042, (0.235 * math.cos(a), 0.235 * math.sin(a), 1.38)))
    return join(obs, "queen")


def king():
    p = base(0.40) + [(0.28, 0.25), (0.2, 0.42), (0.155, 0.75), (0.145, 0.98), (0.225, 1.03), (0.225, 1.065),
                      (0.165, 1.09), (0.235, 1.13), (0.14, 1.17), (0.175, 1.26), (0.245, 1.4), (0.245, 1.44),
                      (0.16, 1.47), (0.085, 1.5), (0.0, 1.51)]
    obs = [lathe("king", p)]
    obs.append(lathe("kingneck", [(0, 1.5), (0.06, 1.5), (0.045, 1.54), (0, 1.55)], seg=48))
    v = cube((0.07, 0.07, 0.25), (0, 0, 1.66))
    h = cube((0.21, 0.07, 0.07), (0, 0, 1.69))
    for o in (v, h):
        bevel_round(o, 0.012, 3)
    obs += [v, h]
    return join(obs, "king")


def knight():
    """The horse's head: a side profile, thickened and rounded, on a turned base."""
    p = base(0.38) + [(0.27, 0.24), (0.25, 0.29), (0.28, 0.32), (0.28, 0.32), (0, 0.32)]
    b = lathe("knightbase", p)
    head = [(-0.24, 0.3), (-0.27, 0.48), (-0.25, 0.66), (-0.2, 0.84), (-0.12, 1.0), (-0.04, 1.1), (0.0, 1.17),
            (0.03, 1.1), (0.07, 1.16), (0.1, 1.06), (0.2, 0.98), (0.31, 0.87), (0.37, 0.78), (0.36, 0.72),
            (0.3, 0.68), (0.19, 0.67), (0.07, 0.63), (0.05, 0.56), (0.13, 0.48), (0.2, 0.38), (0.21, 0.3)]
    sm = catmull(head + [head[0]], n=5)
    cu = bpy.data.curves.new("head", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = 0.085
    cu.bevel_depth = 0.07
    cu.bevel_resolution = 5
    sp = cu.splines.new("POLY")
    sp.points.add(len(sm) - 2)
    for i, (x, z) in enumerate(sm[:-1]):
        sp.points[i].co = (x, z, 0, 1)
    sp.use_cyclic_u = True
    h = bpy.data.objects.new("head", cu)
    bpy.context.collection.objects.link(h)
    h.rotation_euler = (D(90), 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    h.select_set(True)
    bpy.context.view_layer.objects.active = h
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(rotation=True)
    sub = h.modifiers.new("smooth", "SUBSURF")
    sub.levels = 1
    bpy.ops.object.modifier_apply(modifier=sub.name)
    bpy.ops.object.shade_smooth()
    eyes = [ball(0.022, (0.17, s * 0.145, 0.9)) for s in (-1, 1)]
    ob = join([b, h] + eyes, "knight")
    ob.rotation_euler = (0, 0, D(180))                   # facing left, as in diagrams
    bpy.ops.object.transform_apply(rotation=True)
    return ob


MAKERS = {"pawn": pawn, "rook": rook, "knight": knight, "bishop": bishop, "queen": queen, "king": king}


# ── materials ─────────────────────────────────────────────────────────────────────────────────
def wood(name, dark, light, rough=0.32, coat=0.7, scale=(1, 1, 7), rings=3.0, seed=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Location"].default_value = (seed, seed * 0.7, seed * 1.3)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.inputs["Scale"].default_value = rings
    wv.inputs["Distortion"].default_value = 5.0
    wv.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 40
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.18
    nt.links.new(wv.outputs["Fac"], mix.inputs["A"])
    nt.links.new(nz.outputs["Fac"], mix.inputs["B"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = light
    nt.links.new(mix.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def boxwood():
    return wood("boxwood", (0.46, 0.28, 0.12, 1), (0.82, 0.62, 0.38, 1), rings=2.6)


def ebony():
    return wood("ebony", (0.012, 0.008, 0.006, 1), (0.05, 0.03, 0.02, 1), rough=0.28, coat=0.85, rings=2.6)


def plank(name, dark, light, along_x=True, seed=0.0, rough=0.42, coat=0.18):
    """A square of veneer: long, straight grain lines with a little wander, the way a cut board looks."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 12.0, 1.0) if along_x else (12.0, 1.0, 1.0)
    mp.inputs["Location"].default_value = (seed, seed * 1.7, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = nt.nodes.new("ShaderNodeTexNoise")              # the grain: streaks along the board
    n1.inputs["Scale"].default_value = 1.4
    n1.inputs["Detail"].default_value = 10
    n1.inputs["Roughness"].default_value = 0.68
    n1.inputs["Distortion"].default_value = 0.35
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")              # broad colour variation across the piece
    n2.inputs["Scale"].default_value = 1.1
    n2.inputs["Detail"].default_value = 2
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.35
    nt.links.new(n1.outputs["Fac"], mix.inputs["A"])
    nt.links.new(n2.outputs["Fac"], mix.inputs["B"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.3, dark
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.7, light
    nt.links.new(mix.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.04
    nt.links.new(n1.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.2
    return m


def marble(name, base_col, vein, rough=0.25):
    """Marble: thin, wandering veins (where a distorted noise crosses one value) over a soft mottle."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (hash(name) % 97 / 9.0, hash(name) % 53 / 7.0, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.9
    n.inputs["Detail"].default_value = 12
    n.inputs["Roughness"].default_value = 0.62
    n.inputs["Distortion"].default_value = 0.9
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.485, base_col
    els[1].position, els[1].color = 0.515, base_col
    e = els.new(0.5)
    e.color = vein
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    mott = nt.nodes.new("ShaderNodeTexNoise")
    mott.inputs["Scale"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], mott.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "OVERLAY"
    mx.inputs["Factor"].default_value = 0.25
    nt.links.new(ramp.outputs["Color"], mx.inputs["A"])
    nt.links.new(mott.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 0.2
    return m


def _old_marble(name, base_col, vein, rough=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 1.6
    wv.inputs["Distortion"].default_value = 14
    wv.inputs["Detail"].default_value = 8
    wv.inputs["Detail Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = vein
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].color = base_col
    ramp.color_ramp.elements[1].position = 0.12
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 0.5
    return m


def assign(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)


# ── scene ─────────────────────────────────────────────────────────────────────────────────────
def reset(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.075, 0.07, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    return sc


def lights(sc, key=900):
    """A big window to the top left (like a room), a soft fill, a little rim from behind."""
    def area(e, loc, size, col=(1, 1, 1)):
        li = bpy.data.lights.new("a", "AREA")
        li.energy = e
        li.size = size
        li.color = col
        ob = bpy.data.objects.new("a", li)
        sc.collection.objects.link(ob)
        ob.location = loc
        from mathutils import Vector
        ob.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area(key, (-4, -3.5, 6), 4.0, (1.0, 0.96, 0.9))
    area(key * 0.18, (4, -2, 3), 4.0, (0.85, 0.9, 1.0))
    area(key * 0.35, (1, 5, 4), 2.0)


ELEV = 52                         # how high the sprite camera looks from (degrees above the board)
SPRITE_W, SPRITE_H = 1.25, 2.5    # units: a square-and-a-bit wide, two tall


def sprite_camera(sc):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = SPRITE_H                      # the longer side
    e = D(ELEV)
    dist = 20
    # the piece's foot (the origin) lands three quarters of the way down the picture
    off = SPRITE_H * 0.25                                # below the picture's centre, on the picture plane
    cam.rotation_euler = (D(90) - e, 0, 0)
    up = (0, math.sin(e), math.cos(e))                   # the camera's up and forward
    fwd = (0, math.cos(e), -math.sin(e))
    cam.location = tuple(-fwd[i] * dist + up[i] * off for i in range(3))
    return cam


def sprites(out, size=256, samples=64):
    for colour, mk in (("w", boxwood), ("b", ebony)):
        for letter, kind in KINDS.items():
            sc = reset(samples)
            sc.render.resolution_x, sc.render.resolution_y = size, size * 2
            sc.render.film_transparent = True
            ob = MAKERS[kind]()
            assign(ob, mk())
            bpy.ops.mesh.primitive_plane_add(size=6)
            catcher = bpy.context.active_object
            catcher.is_shadow_catcher = True
            lights(sc)
            sprite_camera(sc)
            sc.render.filepath = os.path.join(out, f"{colour}{letter}.png")
            bpy.ops.render.render(write_still=True)
            print("sprite", sc.render.filepath, flush=True)


def board(out, theme="walnut", size=2048, samples=96):
    sc = reset(samples)
    sc.render.resolution_x = sc.render.resolution_y = size
    rnd = random.Random(3)
    frame = 8 * 0.065 / (1 - 2 * 0.065)                 # the frame, as a share of the board like the app's
    if theme == "walnut":
        light = lambda i: plank(f"maple{i}", (0.55, 0.38, 0.2, 1), (0.8, 0.62, 0.38, 1),  # noqa: E731
                                along_x=i % 2 == 0, seed=rnd.uniform(0, 40))
        dark = lambda i: plank(f"walnut{i}", (0.07, 0.035, 0.018, 1), (0.24, 0.13, 0.06, 1),  # noqa: E731
                               along_x=i % 2 == 0, seed=rnd.uniform(0, 40))
        frame_m = plank("frame", (0.04, 0.02, 0.01, 1), (0.14, 0.075, 0.035, 1), along_x=True, rough=0.35, coat=0.3)
    else:
        light = lambda i: marble(f"white{i}", (0.86, 0.85, 0.83, 1), (0.42, 0.42, 0.44, 1))  # noqa: E731
        dark = lambda i: marble(f"green{i}", (0.045, 0.075, 0.075, 1), (0.42, 0.5, 0.48, 1))  # noqa: E731
        frame_m = marble("frame", (0.035, 0.03, 0.028, 1), (0.36, 0.3, 0.22, 1))
    for r in range(8):
        for f in range(8):
            sq = cube((1, 1, 0.1), (f - 3.5, r - 3.5, -0.05))
            i = r * 8 + f
            assign(sq, light(i) if (r + f) % 2 else dark(i))
            bevel_round(sq, 0.004, 2)
    t = frame
    for x, y, w, h in ((0, 4 + t / 2, 8 + 2 * t, t), (0, -4 - t / 2, 8 + 2 * t, t), (4 + t / 2, 0, t, 8), (-4 - t / 2, 0, t, 8)):
        fr = cube((w, h, 0.14), (x, y, -0.06))
        bevel_round(fr, 0.03, 4)
        assign(fr, frame_m)
    inlay = mat_inlay = bpy.data.materials.new("inlay")
    mat_inlay.use_nodes = True
    mat_inlay.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.55, 0.28, 1)
    mat_inlay.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
    mat_inlay.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.3
    for x, y, w, h in ((0, 4.02, 8.08, 0.025), (0, -4.02, 8.08, 0.025), (4.02, 0, 0.025, 8.08), (-4.02, 0, 0.025, 8.08)):
        assign(cube((w, h, 0.142), (x, y, -0.06)), inlay)
    for e, loc in ((900, (-9, -6, 5)), (200, (8, -3, 4)), (150, (0, 9, 5))):
        li = bpy.data.lights.new("a", "AREA")
        li.energy = e
        li.size = 5
        lo = bpy.data.objects.new("a", li)
        sc.collection.objects.link(lo)
        lo.location = loc
        from mathutils import Vector
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 8 + 2 * t
    cam.location = (0, 0, 20)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = os.path.join(out, f"board-{theme}.jpg")
    bpy.ops.render.render(write_still=True)
    print("board", sc.render.filepath, flush=True)


def glbs(out):
    """The pieces for the 3D view: w-king.glb … b-pawn.glb (glTF carries plain PBR colours, not the
    procedural grain: boxwood and ebony as lacquered wood colours)."""
    looks = {"w": ((0.72, 0.52, 0.3, 1), 0.34), "b": ((0.035, 0.024, 0.018, 1), 0.28)}
    for kind, mk in MAKERS.items():
        for colour, (base, rough) in looks.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            ob = mk()
            m = bpy.data.materials.new(f"{colour}-{kind}")
            m.use_nodes = True
            bsdf = m.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = base
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Coat Weight"].default_value = 0.6
            assign(ob, m)
            dec = ob.modifiers.new("lighter", "DECIMATE")       # a quarter of the triangles, same shape
            dec.ratio = 0.3
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{colour}-{kind}.glb"), use_selection=True,
                                      export_normals=True, export_yup=True, export_apply=True)
            print("glb", colour, kind, flush=True)


def studio(out, samples=24):
    """studio.hdr: a room round the board (a big window, a warm lamp, dark walls), as an equirectangular
    HDR: the 3D view lights the set with it and the lacquer reflects it."""
    sc = reset(samples)
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.018, 0.016, 1)
    sc.render.resolution_x, sc.render.resolution_y = 1024, 512
    def em(size, loc, col, strength):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
        ob = bpy.context.active_object
        ob.scale = size
        from mathutils import Vector
        ob.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("Z", "Y").to_euler()
        m = bpy.data.materials.new("e")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs[0].default_value = col
        e.inputs[1].default_value = strength
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(e.outputs[0], o.inputs[0])
        assign(ob, m)
    em((6, 4, 1), (-7, -5, 5), (1.0, 0.97, 0.92, 1), 9)        # the window
    em((1.5, 1.5, 1), (6, 3, 4), (1.0, 0.7, 0.4, 1), 14)       # a warm lamp
    em((10, 2, 1), (0, 9, 3), (0.5, 0.55, 0.65, 1), 1.2)        # a cool wall
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -1))
    assign(bpy.context.active_object, wood("floor", (0.03, 0.018, 0.01, 1), (0.08, 0.05, 0.03, 1)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    cam.location = (0, 0, 0.5)
    cam.rotation_euler = (D(90), 0, D(-90))
    sc.render.image_settings.file_format = "HDR"
    sc.render.filepath = os.path.join(out, "studio.hdr")
    bpy.ops.render.render(write_still=True)
    print("studio", sc.render.filepath, flush=True)


def main():
    args = sys.argv[1:]
    size, samples = None, None
    if "--size" in args:
        i = args.index("--size")
        size = int(args[i + 1])
        del args[i:i + 2]
    if "--samples" in args:
        i = args.index("--samples")
        samples = int(args[i + 1])
        del args[i:i + 2]
    out, what = args[0], args[1:] or ["sprites", "boards", "glb", "studio"]
    os.makedirs(out, exist_ok=True)
    if "sprites" in what:
        sprites(out, size or 256, samples or 64)
    if "boards" in what:
        for t in ("walnut", "marble"):
            board(out, t, size or 2048, samples or 96)
    if "glb" in what:
        glbs(out)
    if "studio" in what:
        studio(out)


if __name__ == "__main__":
    main()
