"""Auxo logo wallpapers, rendered with Blender's Cycles (bpy).

  python3.11 scenes.py OUTDIR [scene…] [--size 2560x1440] [--samples N]

Scenes: obsidian, glass, chrome, neon, slate, bar (an AUXO LINUX LED sign in a bar), arcade. Each is a small studio: the Auxo mark (logo3d.py, from the
real SVG), a few lights, a camera; no downloaded textures or HDRIs, everything is procedural.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logo3d  # noqa: E402

RED = (1.0, 0.045, 0.06, 1)
D = math.radians


# ── helpers ───────────────────────────────────────────────────────────────────────────────────
def reset(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 10
    sc.cycles.transmission_bounces = 10
    sc.cycles.glossy_bounces = 6
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.5
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16"
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    return sc


def mat(name, base=(0.8, 0.8, 0.8, 1), rough=0.4, metal=0.0, trans=0.0, ior=1.45, coat=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = base
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = strength
    return m


def emission(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = color
    e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def textured(name, scale=6.0, dark=(0.012, 0.012, 0.014, 1), light=(0.05, 0.05, 0.055, 1), rough=(0.55, 0.85),
             bump=0.35, detail=8.0):
    """Concrete / slate: noise for colour and roughness, and a bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = light
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough
    nt.links.new(n.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = scale * 9
    n2.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = bump
    nt.links.new(n2.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


def assign(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)


def plane(size, loc=(0, 0, 0), rot=(0, 0, 0), m=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    ob = bpy.context.active_object
    if m:
        assign(ob, m)
    return ob


def area(energy, loc, rot, size=2.0, color=(1, 1, 1), shape="RECTANGLE", size_y=None):
    li = bpy.data.lights.new("area", "AREA")
    li.energy = energy
    li.color = color
    li.shape = shape
    li.size = size
    li.size_y = size_y or size
    ob = bpy.data.objects.new("area", li)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def aim(ob, target):
    from mathutils import Vector
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=50, dof=None, fstop=2.8):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = loc
    cam.data.lens = lens
    aim(cam, target)
    if dof is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = dof
        cam.data.dof.aperture_fstop = fstop
    return cam


def glow(sc, mix=-0.75, threshold=0.9, size=8):
    """A soft bloom around bright lights (the compositor's fog glow)."""
    sc.use_nodes = True
    nt = sc.node_tree
    rl = nt.nodes.get("Render Layers") or nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.get("Composite") or nt.nodes.new("CompositorNodeComposite")
    g = nt.nodes.new("CompositorNodeGlare")
    g.glare_type = "FOG_GLOW"
    g.quality = "HIGH"
    g.mix = mix
    g.threshold = threshold
    g.size = size
    nt.links.new(rl.outputs["Image"], g.inputs["Image"])
    nt.links.new(g.outputs["Image"], comp.inputs["Image"])


def upright(ob, z_floor=0.0, rot_z=0.0):
    """Stand the mark up on the floor."""
    ob.rotation_euler = (D(90), 0, D(rot_z))
    bpy.context.view_layer.update()
    zmin = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
    ob.location.z += z_floor - zmin


# ── scenes ────────────────────────────────────────────────────────────────────────────────────
def obsidian(sc):
    """Black glass-like obsidian on a black glossy floor, red light raking its edges from behind."""
    ob = logo3d.logo_object(depth=0.28, bevel=0.035)
    assign(ob, mat("obsidian", (0.004, 0.004, 0.005, 1), rough=0.08, coat=1.0))
    upright(ob, rot_z=-14)
    plane(60, m=mat("floor", (0.002, 0.002, 0.003, 1), rough=0.6))
    # two tall, thin strips of red light just behind it: they draw its edges and little else
    for x, e in ((-1.7, 1400), (1.9, 1000)):
        li = area(e, (x, 1.3, 1.1), (0, 0, 0), size=0.18, size_y=1.8, color=RED[:3])
        li.data.spread = D(28)                # a grid on the softbox: light the edges, not the floor
        aim(li, (x * 0.2, 0, 1.1))
    area(14, (0.5, -3.0, 4.5), (0, 0, 0), size=4)
    aim([o for o in sc.objects if o.type == "LIGHT"][-1], (0, 0, 1.0))
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.001, 0.001, 0.0012, 1)
    camera((1.3, -12.0, 1.0), (0.2, 0, 1.05), lens=58)


def glass(sc):
    """Clear glass, refracting a warm glowing wall behind it, out of focus."""
    ob = logo3d.logo_object(depth=0.34, bevel=0.07, bevel_res=8)
    assign(ob, mat("glass", (0.98, 0.96, 0.96, 1), rough=0.0, trans=1.0, ior=1.5))
    upright(ob, rot_z=-18)
    plane(60, m=mat("floor", (0.01, 0.01, 0.012, 1), rough=0.12))
    # the wall: a gradient of light, red to amber to dark, with a few brighter bars to refract
    wall = plane(14, loc=(0, 5.5, 4), rot=(D(90), 0, 0))
    m = bpy.data.materials.new("wall")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.0, 0.0, 0.0, 1)
    els[1].position, els[1].color = 1.0, (0.02, 0.0, 0.0, 1)
    for pos, col in ((0.25, (0.85, 0.03, 0.02, 1)), (0.42, (1.0, 0.18, 0.04, 1)), (0.6, (0.3, 0.005, 0.01, 1))):
        e = els.new(pos)
        e.color = col
    nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 1.1
    nt.links.new(ramp.outputs["Color"], em.inputs[0])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    assign(wall, m)
    for x in (-3.6, 2.7):
        plane(0.12, loc=(x, 5.3, 2.2), rot=(D(90), 0, 0), m=emission("bar", (1, 0.45, 0.3, 1), 6)).scale = (1, 40, 1)
    area(60, (2.5, -3, 4), (0, 0, 0), size=3)
    for li in [o for o in sc.objects if o.type == "LIGHT"]:
        aim(li, (0, 0, 1))
    camera((0.9, -10.6, 1.15), (0.15, 0, 1.0), lens=62, dof=10.6, fstop=2.2)


def chrome(sc):
    """Polished chrome on a black mirror floor, softboxes and red strips reflected in it."""
    ob = logo3d.logo_object(depth=0.26, bevel=0.05, bevel_res=8)
    assign(ob, mat("chrome", (0.95, 0.95, 0.97, 1), rough=0.04, metal=1.0))
    upright(ob, rot_z=-22)
    plane(60, m=mat("mirror", (0.004, 0.004, 0.005, 1), rough=0.06, coat=1.0))
    # what the chrome reflects: two big soft boxes and three red strips
    for x, s in ((-4, 1.0), (4.2, 0.7)):
        b = plane(3, loc=(x, -1.5, 2.2), rot=(D(90), 0, D(-90 if x < 0 else 90)), m=emission("box", (1, 1, 1, 1), 6 * s))
        b.scale = (0.6, 1.6, 1)
    for x in (-2.4, 2.6):
        st = plane(1, loc=(x, 4.5, 2.0), rot=(D(90), 0, 0), m=emission("strip", RED, 22))
        st.scale = (0.05, 4.5, 1)
    top = plane(4, loc=(0, -0.5, 6), rot=(0, D(180), 0), m=emission("top", (1, 1, 1, 1), 3))
    top.scale = (1.4, 0.6, 1)
    # a dim, cool studio all around, so the chrome has something to show besides black
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.013, 0.016, 1)
    plane(30, loc=(0, 7, 5), rot=(D(90), 0, 0), m=mat("back", (0.01, 0.01, 0.012, 1), rough=0.9))
    camera((1.6, -11.5, 0.75), (0.15, 0, 1.0), lens=62)


def neon(sc):
    """The mark as a red neon sign on a bare concrete wall."""
    wall = plane(12, rot=(D(90), 0, 0))
    wall.location.y = 0.0
    assign(wall, textured("concrete", scale=2.2, dark=(0.03, 0.03, 0.032, 1), light=(0.11, 0.105, 0.1, 1), bump=0.25))
    tube_m = emission("neon", (1.0, 0.07, 0.09, 1), 28)
    core_m = emission("core", (1.0, 0.75, 0.7, 1), 40)
    def mount(obs, y, m):
        for o in obs:                       # the tubes are drawn flat (x, y): stand them on the wall
            o.rotation_euler = (D(90), 0, 0)
            o.location = (o.location.x, y, o.location.y + 1.6) if o.type == "MESH" else (0, y, 1.6)
            assign(o, m)
    mount(logo3d.tubes(radius=0.032), -0.12, tube_m)
    core = logo3d.tubes(radius=0.012)
    mount(core[:-1], -0.13, core_m)          # the glass tube's bright core along the strokes
    bpy.data.objects.remove(core[-1])        # (the dot has no core: it stays red)
    # small brackets holding it to the wall
    for x, z in ((-0.6, 0.65), (0.6, 0.65), (0, 2.25)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.12, location=(x, -0.06, z), rotation=(D(90), 0, 0))
        assign(bpy.context.active_object, mat("metal", (0.6, 0.6, 0.62, 1), rough=0.3, metal=1.0))
    area(22, (3, -4, 3), (0, 0, 0), size=5, color=(0.55, 0.65, 1.0))
    aim([o for o in sc.objects if o.type == "LIGHT"][0], (0, 0, 1.5))
    camera((1.0, -6.6, 1.5), (0.1, 0, 1.6), lens=38)
    glow(sc, mix=-0.55, threshold=1.2, size=9)


def slate(sc):
    """The mark carved into dark slate, glowing red at the bottom of the cut, lit low from the side."""
    slab = logo3d.slab_with_mark(depth=0.3, bevel=0.012)
    slab.location.z = -0.15                 # its top at z = 0, the cut 0.3 deep
    assign(slab, textured("slate", scale=0.55, dark=(0.012, 0.013, 0.016, 1), light=(0.05, 0.053, 0.06, 1),
                          rough=(0.35, 0.75), bump=0.18, detail=6))
    # the walls of the cut catch the glow: a dark red stone under the slab
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, -0.31))
    assign(bpy.context.active_object, mat("under", (0.03, 0.0, 0.0, 1), rough=0.6))
    # the floor of the cut, glowing
    floor = logo3d.logo_object("glowfloor", depth=0.01, bevel=0.0, bevel_res=1)
    floor.location.z = -0.29
    assign(floor, emission("ember", (1.0, 0.06, 0.05, 1), 2.4))
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.0
    sun.angle = D(2.5)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (D(78), 0, D(-58))
    camera((0.3, -3.0, 5.0), (0.03, 0.1, 0), lens=34)
    glow(sc, mix=-0.7, threshold=0.8, size=8)


def bar(sc):
    import places
    places.bar(sc)


def arcade(sc):
    import places
    places.arcade(sc)


def web(sc):
    """A website background (5.10, for auxolinux.com): wide, dark on the left for the page's text, the mark in
    black lacquer on the right third, rim-lit red, standing on a wet black floor; red light columns far behind
    it melt into bokeh and streak faintly across the wet floor."""
    ob = logo3d.logo_object(depth=0.3, bevel=0.045, bevel_res=6)
    assign(ob, mat("lacquer", (0.006, 0.005, 0.006, 1), rough=0.12, coat=1.0))
    upright(ob, rot_z=-28)
    ob.location.x += 3.3
    ob.location.y += 0.4
    # the floor: black stone, polished in places, a little wet
    plane(120, m=textured("wet", scale=2.2, dark=(0.003, 0.003, 0.0035, 1), light=(0.01, 0.009, 0.01, 1),
                          rough=(0.16, 0.55), bump=0.1))
    # light columns far behind, mostly to the right (the left stays dark for text): out of focus, they glow
    import random
    rng = random.Random(510)
    for row, (y, e, n, x0, x1) in enumerate(((14, 5.0, 7, -1, 15), (22, 4.0, 9, -6, 20), (32, 3.2, 11, -14, 26))):
        for i in range(n):
            x = x0 + (x1 - x0) * (i + rng.uniform(-0.3, 0.3)) / (n - 1)
            fade = min(1.0, max(0.04, (x - 0.5) / 10)) ** 1.5   # dark to the left, where the page's words go
            h = rng.uniform(2.6, 5.0) + row * 0.8
            col = plane(1, loc=(x, y + rng.uniform(-1, 1), h / 2), rot=(D(90), 0, 0),
                        m=emission(f"col{row}{i}", RED, e * fade * rng.uniform(0.6, 1.1)))
            col.scale = (0.08 + row * 0.03, h, 1)
    # rim lights behind the mark, and a soft cool key from the front so the lacquer shows its shape
    for x, e in ((1.6, 110), (5.0, 120)):
        li = area(e, (x, 2.3, 1.3), (0, 0, 0), size=0.7, size_y=2.4, color=RED[:3])
        li.data.spread = D(30)
        aim(li, (3.3, 0.4, 1.1))
    key = area(16, (6.0, -4.5, 4.0), (0, 0, 0), size=3.0, color=(0.85, 0.9, 1.0))
    aim(key, (3.3, 0.4, 1.0))
    top = area(5, (3.3, 0.2, 5.5), (0, 0, 0), size=2.5)
    aim(top, (3.3, 0.4, 0))
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.0008, 0.0005, 0.0006, 1)
    camera((-2.4, -20.5, 0.72), (0.9, 0, 1.25), lens=85, dof=20.8, fstop=0.55)     # wide open: the columns melt
    glow(sc, mix=-0.8, threshold=1.6, size=9)


SCENES = {"obsidian": obsidian, "glass": glass, "chrome": chrome, "neon": neon, "slate": slate, "bar": bar,
          "arcade": arcade, "web": web}
SAMPLES = {"obsidian": 64, "glass": 96, "chrome": 64, "neon": 64, "slate": 48, "bar": 96, "arcade": 64, "web": 64}


def main():
    args = [a for a in sys.argv[1:]]
    size, samples = (2560, 1440), None
    if "--size" in args:
        i = args.index("--size")
        size = tuple(int(v) for v in args[i + 1].split("x"))
        del args[i:i + 2]
    if "--samples" in args:
        i = args.index("--samples")
        samples = int(args[i + 1])
        del args[i:i + 2]
    out, names = args[0], args[1:] or list(SCENES)
    os.makedirs(out, exist_ok=True)
    for name in names:
        sc = reset(size, samples or SAMPLES[name])
        SCENES[name](sc)
        sc.render.filepath = os.path.join(out, f"auxo-logo-{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath, flush=True)


if __name__ == "__main__":
    main()
