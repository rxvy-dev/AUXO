"""The Auxo mark in 3D, for Blender (bpy): the peak, the trail and the dot from branding/logo/auxo-mark.svg,
outlined with shapely (round caps and joins, like the SVG's strokes) and made a solid with a soft bevel.

  logo_outline()                 → shapely geometry in SVG units (128 wide, y down)
  logo_object(depth, bevel, …)   → a Blender object, centred, about 2 units tall
  tubes(radius)                  → the mark as round tubes (for neon)
"""
import bpy
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

PEAK = [(16, 112), (64, 22), (112, 112)]
TRAIL = [(40, 96), (56, 78), (68, 90), (86, 68)]
DOT = (64, 9)
W_PEAK, W_TRAIL, R_DOT = 13, 8, 6.5
SCALE = 2.0 / 110          # the mark is ~110 units tall: make it 2 Blender units


def logo_outline(gap=0.0):
    peak = LineString(PEAK).buffer(W_PEAK / 2, cap_style="round", join_style="round", quad_segs=24)
    trail = LineString(TRAIL).buffer(W_TRAIL / 2, cap_style="round", join_style="round", quad_segs=24)
    dot = Point(DOT).buffer(R_DOT + gap * 0, quad_segs=32)
    return unary_union([peak, trail, dot])


def _xy(x, y):
    return ((x - 64) * SCALE, (61 - y) * SCALE)       # centred, y up


def logo_object(name="AuxoMark", depth=0.12, bevel=0.025, bevel_res=6, geo=None):
    geo = geo if geo is not None else logo_outline()
    polys = list(geo.geoms) if hasattr(geo, "geoms") else [geo]
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = depth / 2
    cu.bevel_depth = bevel
    cu.bevel_resolution = bevel_res
    cu.offset = -bevel * 0.8
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            pts = list(ring.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for i, (x, y) in enumerate(pts):
                px, py = _xy(x, y)
                sp.points[i].co = (px, py, 0, 1)
            sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    for o in bpy.context.selected_objects:      # convert (and smooth) only this one
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.active_object
    bpy.ops.object.shade_auto_smooth(angle=0.6)
    return ob


def tubes(name="AuxoNeon", radius=0.035):
    """The strokes as tubes along their centre lines (the dot: a sphere), for neon signs."""
    obs = []
    for pts in (PEAK, TRAIL):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = radius
        cu.bevel_resolution = 8
        cu.use_fill_caps = True
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (x, y) in enumerate(pts):
            px, py = _xy(x, y)
            sp.points[i].co = (px, py, 0, 1)
        ob = bpy.data.objects.new(name, cu)
        bpy.context.collection.objects.link(ob)
        obs.append(ob)
        for (x, y) in (pts[0], pts[-1]):          # round ends
            bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=(*_xy(x, y), 0))
            obs.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R_DOT * SCALE * 0.55, location=(*_xy(*DOT), 0))
    obs.append(bpy.context.active_object)
    return obs


def slab_with_mark(name="Slab", width=14.0, height=9.0, depth=0.4, bevel=0.01):
    """A slab with the mark cut right through it (a shape with holes, thickened: no boolean)."""
    from shapely.geometry import box
    half_w, half_h = width / 2 / SCALE, height / 2 / SCALE
    slab = box(64 - half_w, 61 - half_h, 64 + half_w, 61 + half_h).difference(logo_outline())
    return logo_object(name, depth=depth, bevel=bevel, bevel_res=2, geo=slab)
