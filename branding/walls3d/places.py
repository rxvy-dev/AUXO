"""Two Auxo places for scenes.py: a bar with an AUXO LINUX LED sign, and an arcade cabinet.

Everything is built from primitives and procedural materials; the arcade screen and marquee are
pixel art drawn here with Pillow (Auxo's own Pixelify Sans font).
"""
import math
import os
import random
import tempfile

import bpy
from PIL import Image, ImageDraw, ImageFont

import logo3d
from scenes import D, RED, aim, area, assign, camera, emission, glow, mat, plane, textured

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PIXEL_FONT = os.path.join(REPO, "packages/auxo-tools/files/share/fonts/auxo/PixelifySans-Bold.ttf")
SIGN_FONTS = ("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/inter/InterVariable.ttf")


def box(size, loc, m=None, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bm = ob.modifiers.new("bevel", "BEVEL")
        bm.width = bevel
        bm.segments = 3
    if m:
        assign(ob, m)
    return ob


def cylinder(r, h, loc, m=None, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    if m:
        assign(ob, m)
    return ob


def sphere(r, loc, m=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    if m:
        assign(ob, m)
    return ob


def wood(name="wood", dark=(0.02, 0.008, 0.004, 1), light=(0.09, 0.035, 0.014, 1), rough=0.35, coat=0.6):
    """Dark varnished wood: rings and grain from a wave texture bent by noise."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 8.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 2.5
    wv.inputs["Distortion"].default_value = 6.0
    wv.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = light
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    return m


def bricks(name="brick"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.06, 0.018, 0.012, 1)
    br.inputs["Color2"].default_value = (0.03, 0.01, 0.008, 1)
    br.inputs["Mortar"].default_value = (0.012, 0.011, 0.01, 1)
    br.inputs["Scale"].default_value = 4.0
    br.inputs["Mortar Size"].default_value = 0.012
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.5
    bm.invert = True
    nt.links.new(br.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def text(body, size, loc, rot, m, font=None, extrude=0.01, align="CENTER"):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    for f in ([font] if font else []) + list(SIGN_FONTS):
        if f and os.path.exists(f):
            cu.font = bpy.data.fonts.load(f)
            break
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.data.materials.append(m)
    return ob


def person(x, y, seat_z, facing=0.0, scale=1.0, standing=False, seed=0):
    """A person, from behind or the front: soft metaball body, head, shoulders and arms; out of focus they
    read as people (they're there for the room, not for close-ups)."""
    rnd = random.Random(seed)
    mb = bpy.data.metaballs.new("person")
    mb.resolution = 0.03
    mb.render_resolution = 0.015
    mb.threshold = 0.5
    ob = bpy.data.objects.new("person", mb)
    bpy.context.collection.objects.link(ob)
    base = 0.0 if standing else seat_z
    s = scale

    def el(kind, co, r, size=None):
        e = mb.elements.new(type=kind)
        e.co = co
        e.radius = r
        if size:
            e.size_x, e.size_y, e.size_z = size
        return e
    hip = (0.95 if standing else 0.1)
    el("ELLIPSOID", (0, 0, hip * s), 0.3 * s, (0.8, 0.6, 0.6))                         # hips
    el("ELLIPSOID", (0, 0.02, (hip + 0.3) * s), 0.32 * s, (0.78, 0.5, 0.95))           # torso
    el("ELLIPSOID", (0, 0.03, (hip + 0.5) * s), 0.2 * s, (1.9, 0.75, 0.55))            # shoulders
    el("ELLIPSOID", (0, 0.02, (hip + 0.64) * s), 0.11 * s, (0.8, 0.8, 1.2))            # neck
    el("ELLIPSOID", (0, 0.0, (hip + 0.8) * s), 0.15 * s, (0.8, 0.88, 1.0))             # head
    if rnd.random() < 0.6:                                                              # hair
        el("ELLIPSOID", (0, 0.035, (hip + 0.76) * s), 0.15 * s, (0.85, 0.75, 1.15 + rnd.random() * 0.6))
    for side in (-1, 1):                                                                # arms, forward to the counter
        el("ELLIPSOID", (side * 0.24 * s, -0.06 * s, (hip + 0.33) * s), 0.09 * s, (0.75, 1.0, 2.2))
        el("ELLIPSOID", (side * 0.2 * s, -0.2 * s, (hip + 0.2) * s), 0.075 * s, (0.8, 2.0, 0.8))
    if standing:
        for side in (-1, 1):
            el("ELLIPSOID", (side * 0.1 * s, 0, 0.45 * s), 0.11 * s, (1, 1, 4.2))
    ob.location = (x, y, base)
    ob.rotation_euler = (0, 0, facing)
    cloth = mat(f"cloth{seed}", rnd.choice(((0.015, 0.015, 0.02, 1), (0.03, 0.02, 0.018, 1), (0.01, 0.012, 0.02, 1),
                                            (0.04, 0.01, 0.01, 1))), rough=0.8)
    ob.data.materials.append(cloth)
    return ob


# ── the bar ───────────────────────────────────────────────────────────────────────────────────
def bar(sc):
    """A dim bar at night: a red AUXO LINUX LED sign on the brick wall, bottles glowing on the shelves,
    people at the counter, warm lamps."""
    rnd = random.Random(7)
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.0015, 0.0012, 1)
    plane(30, m=wood("floor", (0.01, 0.006, 0.004, 1), (0.03, 0.016, 0.01, 1), rough=0.5, coat=0.2))
    plane(14, loc=(0, 3.2, 2.5), rot=(D(90), 0, 0), m=bricks())
    plane(14, loc=(0, 0, 3.6), rot=(D(180), 0, 0), m=mat("ceil", (0.01, 0.01, 0.01, 1), rough=0.9))
    # the sign: the mark in neon and AUXO LINUX in lit letters on a dark acrylic panel
    box((3.3, 0.03, 0.78), (0.0, 3.17, 2.75), mat("acrylic", (0.004, 0.004, 0.005, 1), rough=0.12, coat=1), bevel=0.01)
    led = emission("led", (1.0, 0.06, 0.08, 1), 16)
    text("AUXO LINUX", 0.42, (0.33, 3.13, 2.73), (D(90), 0, 0), led, extrude=0.012)
    for o in logo3d.tubes(radius=0.016):
        o.scale = (0.3, 0.3, 0.3)
        if o.type == "MESH":
            o.location = (o.location.x * 0.3 - 1.25, 3.13, o.location.y * 0.3 + 2.75)
        else:
            o.location = (-1.25, 3.13, 2.75)
        o.rotation_euler = (D(90), 0, 0)
        assign(o, led)
    # shelves of bottles, lit from behind
    shelf_m = wood("shelf")
    glass_tints = [(0.9, 0.45, 0.1, 1), (0.25, 0.6, 0.2, 1), (0.95, 0.95, 0.95, 1), (0.6, 0.15, 0.05, 1),
                   (0.3, 0.45, 0.8, 1)]
    for z in (1.25, 1.75):
        box((4.6, 0.32, 0.04), (0, 3.0, z), shelf_m)
        back = plane(1, loc=(0, 3.16, z + 0.22), rot=(D(90), 0, 0), m=emission("backlight", (1, 0.42, 0.15, 1), 0.9))
        back.scale = (4.6, 0.42, 1)
        x = -2.2
        while x < 2.2:
            h = rnd.uniform(0.22, 0.34)
            r = rnd.uniform(0.03, 0.045)
            g = mat("bottle", rnd.choice(glass_tints), rough=0.05, trans=1.0, ior=1.5)
            cylinder(r, h, (x, 3.0 + rnd.uniform(-0.04, 0.04), z + 0.02 + h / 2), g)
            cylinder(r * 0.35, h * 0.35, (x, 3.0, z + 0.02 + h + h * 0.15), g)
            x += r * 2 + rnd.uniform(0.02, 0.07)
    # the counter, its glossy top, and stools
    box((6.0, 0.6, 1.0), (0, 1.55, 0.5), wood("counter", (0.012, 0.005, 0.003, 1), (0.05, 0.02, 0.01, 1)))
    box((6.2, 0.75, 0.06), (0, 1.5, 1.03), wood("top", (0.008, 0.004, 0.003, 1), (0.04, 0.016, 0.008, 1), rough=0.15, coat=1),
        bevel=0.01)
    metal = mat("brass", (0.8, 0.55, 0.25, 1), rough=0.25, metal=1)
    seat = mat("leather", (0.05, 0.008, 0.006, 1), rough=0.5)
    people = [(-1.7, 0.9, 0.2, 0.0), (-0.55, 0.85, -0.15, 1.0), (1.35, 0.9, 0.1, 0.96)]
    for x in (-2.6, -1.7, -0.55, 0.4, 1.35, 2.3):
        cylinder(0.02, 0.72, (x, 0.85, 0.36), metal)
        cylinder(0.19, 0.06, (x, 0.85, 0.75), seat, verts=48)
    for i, (x, y, turn, sc_) in enumerate(people):
        person(x, y, 0.78, facing=turn + math.pi, scale=sc_, seed=i + 3)
    person(0.85, 2.35, 0, facing=0.25, scale=1.0, standing=True, seed=11)          # behind the bar
    # drinks on the counter
    for x in (-1.6, -0.45, 1.45, 2.2):
        g = mat("drink", (1, 0.6, 0.25, 1), rough=0.02, trans=1, ior=1.4)
        cylinder(0.035, 0.11, (x + 0.1, 1.42, 1.115), g)
    # warm pendant lamps over the counter
    lamp = emission("lamp", (1.0, 0.55, 0.22, 1), 12)
    for x in (-2.0, 0.0, 2.0):
        cylinder(0.004, 1.0, (x, 1.45, 3.1), mat("cable", (0.01, 0.01, 0.01, 1)))
        sphere(0.07, (x, 1.45, 2.55), lamp)
        li = bpy.data.lights.new("pend", "POINT")
        li.energy = 60
        li.color = (1.0, 0.6, 0.3)
        li.shadow_soft_size = 0.1
        lo = bpy.data.objects.new("pend", li)
        bpy.context.collection.objects.link(lo)
        lo.location = (x, 1.45, 2.45)
    li = area(25, (0, 2.6, 3.4), (0, 0, 0), size=3.5, size_y=0.6, color=(1.0, 0.25, 0.2))
    aim(li, (0, 3.2, 2.0))
    camera((0.7, -2.3, 1.5), (-0.1, 3.1, 2.25), lens=30, dof=5.85, fstop=2.0)
    glow(sc, mix=-0.6, threshold=1.0, size=8)


# ── the arcade ────────────────────────────────────────────────────────────────────────────────
def _pixel_screen(path, w=320, h=240, hue="red"):
    """The cabinet's game: AUXO in pixel letters, the mark, mountains, stars, INSERT COIN, scanlines."""
    pal = {"red": ((255, 52, 64), (120, 10, 24), (255, 170, 120)), "cyan": ((60, 220, 255), (10, 60, 110), (200, 255, 255)),
           "violet": ((190, 110, 255), (50, 15, 100), (255, 200, 255))}[hue]
    im = Image.new("RGB", (w, h), (4, 3, 10))
    d = ImageDraw.Draw(im)
    rnd = random.Random(hash(hue) & 0xffff)
    for _ in range(70):
        d.point((rnd.randrange(w), rnd.randrange(h // 2 + 30)), fill=(200, 200, 230) if rnd.random() < .7 else pal[2])
    for i, (amp, col) in enumerate(((30, pal[1]), (18, (20, 8, 26)))):
        pts = [(0, h)]
        for x in range(0, w + 8, 8):
            y = int(h * (0.62 + 0.1 * i) - amp * abs(math.sin(x / (37 + 13 * i) + i)) - rnd.randrange(6))
            pts.append((x, y))
        pts.append((w, h))
        d.polygon(pts, fill=col)
    # the mark, pixel-sharp
    from shapely.affinity import scale as sscale, translate
    g = sscale(logo3d.logo_outline(), 0.62, 0.62, origin=(0, 0))
    g = translate(g, w / 2 - 64 * 0.62, 36)
    for poly in (g.geoms if hasattr(g, "geoms") else [g]):
        d.polygon([(round(x), round(y)) for x, y in poly.exterior.coords], fill=pal[0])
        for ring in poly.interiors:
            d.polygon([(round(x), round(y)) for x, y in ring.coords], fill=(4, 3, 10))
    f_big = ImageFont.truetype(PIXEL_FONT, 30)
    f_s = ImageFont.truetype(PIXEL_FONT, 12)
    d.text((w / 2, 128), "AUXO", font=f_big, fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=pal[1])
    d.text((w / 2, 176), "INSERT COIN", font=f_s, fill=pal[2], anchor="mm")
    d.text((8, 6), "1UP 004200", font=f_s, fill=(255, 255, 255))
    d.text((w - 8, 6), "HI 999999", font=f_s, fill=pal[2], anchor="ra")
    im = im.resize((w * 4, h * 4), Image.NEAREST)
    px = im.load()
    for y in range(0, h * 4, 4):                     # scanlines
        for yy in (y + 3,):
            for x in range(w * 4):
                r, gg, b = px[x, yy]
                px[x, yy] = (r // 3, gg // 3, b // 3)
    im.save(path)
    return path


def _marquee(path, w=600, h=170):
    im = Image.new("RGB", (w, h), (20, 2, 6))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = abs(y / h - 0.5) * 2
        d.line([(0, y), (w, y)], fill=(int(150 * (1 - t) + 20), int(12 * (1 - t)), int(20 * (1 - t) + 6)))
    f = ImageFont.truetype(PIXEL_FONT, 92)
    d.text((w / 2, h / 2 + 4), "AUXO", font=f, fill=(255, 245, 235), anchor="mm", stroke_width=5, stroke_fill=(90, 0, 10))
    f2 = ImageFont.truetype(PIXEL_FONT, 22)
    d.text((w / 2, h - 18), "★ ARCADE ★", font=f2, fill=(255, 190, 150), anchor="mm")
    im.save(path)
    return path


def _image_emission(name, path, strength, nearest=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.interpolation = "Closest" if nearest else "Linear"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = strength
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    # a glass front over the picture: a little reflection
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.08
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.06
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def cabinet(x, y, turn, screen_m, marquee_m, side_m, glow_m):
    """One upright cabinet, its front at y, facing -y (turned by `turn` around its own middle)."""
    parts = []
    prof = [(0, 0), (0, 0.9), (-0.16, 0.95), (-0.13, 1.03), (0.05, 1.06), (0.22, 1.56), (0.12, 1.6), (0.12, 1.82),
            (0.8, 1.82), (0.8, 0)]
    for side in (-1, 1):
        cu = bpy.data.curves.new("side", "CURVE")
        cu.dimensions = "2D"
        cu.fill_mode = "BOTH"
        cu.extrude = 0.012
        sp = cu.splines.new("POLY")
        sp.points.add(len(prof) - 1)
        for i, (u, v) in enumerate(prof):
            sp.points[i].co = (u, v, 0, 1)
        sp.use_cyclic_u = True
        ob = bpy.data.objects.new("side", cu)
        bpy.context.collection.objects.link(ob)
        ob.rotation_euler = (D(90), 0, D(90))
        ob.location = (side * 0.34, 0, 0)
        ob.data.materials.append(side_m)
        parts.append(ob)
        # a glowing edge along the front of each side (lit T-molding)
        ed = bpy.data.curves.new("edge", "CURVE")
        ed.dimensions = "3D"
        ed.bevel_depth = 0.006
        ep = ed.splines.new("POLY")
        front = prof[:8]
        ep.points.add(len(front) - 1)
        for i, (u, v) in enumerate(front):
            ep.points[i].co = (side * (0.34 + 0.013), u - 0.002, v, 1)
        eo = bpy.data.objects.new("edge", ed)
        bpy.context.collection.objects.link(eo)
        eo.data.materials.append(glow_m)
        parts.append(eo)
    body = mat("body", (0.01, 0.01, 0.012, 1), rough=0.4)
    parts.append(box((0.66, 0.56, 1.8), (0, 0.52, 0.9), body))            # behind the screen
    parts.append(box((0.66, 0.24, 0.9), (0, 0.12, 0.45), body))           # the lower front
    parts.append(box((0.66, 0.12, 0.2), (0, 0.18, 1.71), body))           # behind the marquee
    # coin door
    parts.append(box((0.24, 0.02, 0.3), (0, -0.012, 0.5), mat("door", (0.03, 0.03, 0.035, 1), rough=0.3, metal=0.8)))
    for cx in (-0.05, 0.05):
        parts.append(box((0.025, 0.01, 0.05), (cx, -0.024, 0.57), emission("coin", (1.0, 0.45, 0.1, 1), 6)))
    # control panel, joystick and buttons
    cp = box((0.66, 0.26, 0.05), (0, -0.07, 0.985), mat("panel", (0.02, 0.02, 0.025, 1), rough=0.3), rot=(D(-14), 0, 0))
    parts.append(cp)
    parts.append(cylinder(0.01, 0.09, (-0.17, -0.09, 1.05), mat("stick", (0.1, 0.1, 0.1, 1), metal=1, rough=0.2)))
    parts.append(sphere(0.026, (-0.17, -0.09, 1.1), mat("ball", (0.8, 0.02, 0.03, 1), rough=0.15, coat=1)))
    for i, (bx, by) in enumerate(((0.0, -0.05), (0.08, -0.06), (0.16, -0.065), (0.02, -0.12), (0.1, -0.13), (0.18, -0.135))):
        col = (1.0, 0.06, 0.08, 1) if i < 3 else (0.95, 0.95, 1.0, 1)
        parts.append(cylinder(0.022, 0.02, (bx, by, 1.025 - by * 0.25), mat("btn", col[:3] + (1,), rough=0.2, emit=col, strength=0.6),
                              rot=(D(-14), 0, 0)))
    # screen (tilted back) in its bezel, and the lit marquee
    tilt = D(71.2)
    parts.append(box((0.62, 0.02, 0.56), (0, 0.142, 1.30), mat("bezel", (0.005, 0.005, 0.006, 1), rough=0.3), rot=(tilt - D(90), 0, 0)))
    scr = plane(1, loc=(0, 0.128, 1.305), rot=(tilt, 0, 0), m=screen_m)
    scr.scale = (0.5, 0.375, 1)
    parts.append(scr)
    mq = plane(1, loc=(0, 0.112, 1.71), rot=(D(90), 0, 0), m=marquee_m)
    mq.scale = (0.64, 0.19, 1)
    parts.append(mq)
    # group and place it
    root = bpy.data.objects.new("cabinet", None)
    bpy.context.collection.objects.link(root)
    for p in parts:
        p.parent = root
    root.location = (x, y, 0)
    root.rotation_euler = (0, 0, turn)
    return root


def arcade(sc):
    """An Auxo arcade cabinet in a dark arcade: its game on the screen, the marquee lit, more machines behind."""
    tmp = tempfile.mkdtemp()
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.002, 0.004, 1)
    # arcade carpet: dark, with bright specks
    carpet = textured("carpet", scale=40, dark=(0.01, 0.006, 0.02, 1), light=(0.05, 0.01, 0.08, 1), rough=(0.85, 0.95),
                      bump=0.2, detail=3)
    plane(30, m=carpet)
    plane(30, loc=(0, 2.4, 3), rot=(D(90), 0, 0), m=mat("wall", (0.012, 0.01, 0.016, 1), rough=0.9))
    st = plane(1, loc=(0, 2.38, 2.4), rot=(D(90), 0, 0), m=emission("wallneon", RED, 14))
    st.scale = (9, 0.025, 1)
    side_m = mat("sideart", (0.012, 0.012, 0.016, 1), rough=0.35, coat=0.5)
    glow_red = emission("edge", RED, 10)
    marquee = _image_emission("marquee", _marquee(os.path.join(tmp, "marquee.png")), 2.2, nearest=False)
    cabinet(0, 0, D(-16), _image_emission("screen", _pixel_screen(os.path.join(tmp, "s1.png")), 2.4), marquee, side_m, glow_red)
    cabinet(-1.25, 0.9, D(6), _image_emission("screen2", _pixel_screen(os.path.join(tmp, "s2.png"), hue="cyan"), 1.6),
            marquee, side_m, emission("edge2", (0.1, 0.6, 1.0, 1), 8))
    cabinet(1.3, 0.9, D(-4), _image_emission("screen3", _pixel_screen(os.path.join(tmp, "s3.png"), hue="violet"), 1.6),
            marquee, side_m, emission("edge3", (0.6, 0.2, 1.0, 1), 8))
    li = area(18, (-1.5, -2.0, 2.6), (0, 0, 0), size=2.5, color=(0.5, 0.55, 1.0))
    aim(li, (0, 0, 1.0))
    li = area(30, (1.6, 1.2, 2.2), (0, 0, 0), size=0.6, size_y=2.5, color=RED[:3])
    aim(li, (0, 0, 1.2))
    camera((-0.8, -2.45, 1.48), (0.1, 0.2, 1.2), lens=35, dof=2.6, fstop=2.8)
    glow(sc, mix=-0.6, threshold=1.0, size=8)
