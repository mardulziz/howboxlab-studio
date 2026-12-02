"""HOWBOXLAB Episode 3 — Full 68.00s (1632 frames @ 24fps) Multi-Angle 3D PBR Animation.
'Why a Mechanical Watch Doesn't Unwind in 1 Second'
Visual DNA v2.0: Zero-Mascot PBR Cutaway | Warm Editorial Studio | Blender 5.3 EEVEE Raytracing ON (32 TAA).

Synced frame-accurately to Rami's real 67.89s VO (`episodes/ep03/audio/vo_ep03_final.wav`):
  Scene 1 ( 0.00 -  9.80s): Mainspring winds tight -> violent 1-second snap & blurred hands
  Scene 2 ( 9.80 - 18.65s): Interlocking brass/steel/copper gear train drops in -> freewheels out of control
  Scene 3 (18.65 - 27.30s): Macro Swiss lever escapement + ruby pallet fork -> crisp tick-tock pulses
  Scene 4 (27.30 - 36.00s): Ultra-macro metal-on-metal pivot grinding -> orange heat glow, sparks & stall
  Scene 5 (36.00 - 44.55s): Exact same macro -> visual swap to synthetic ruby jewel bearing -> silky spin
  Scene 6 (44.55 - 52.80s): Floating dynamic tilt -> gravity throws escapement rhythm fast/slow
  Scene 7 (52.80 - 60.85s): Hero macro balance wheel + breathing blued-steel hairspring -> steady 6Hz heartbeat
  Scene 8 (60.85 - 68.00s): Full-circle hero pull-back -> luxury skeleton watch assembled & sweeping smoothly

Usage:
  blender -b -P build_ep03.py -- <out_dir> <width> <start_frame> <end_frame>
  blender -b -P build_ep03.py -- --tracking <tracking_json_path>
  blender -b -P build_ep03.py -- --stills <out_dir> <width> <t1> <t2> ...
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

FPS = 24
DURATION = 68.0
TOTAL_FRAMES = int(round(FPS * DURATION))  # 1632 frames
CANVAS_W, CANVAS_H = 1080, 1920


def srgb(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def mix(a, b, k):
    return a + (b - a) * k


def lerp_vec(v0, v1, k):
    return (mix(v0[0], v1[0], k), mix(v0[1], v1[1], k), mix(v0[2], v1[2], k))


def make_pbr(name, hex_c, rough=0.25, metal=0.0, coat=0.0, bump_scale=0.0, bump_str=0.0,
             em_hex=None, em_str=0.0, aniso=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb(hex_c), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if aniso > 0 and "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if em_hex and em_str > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*srgb(em_hex), 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    if alpha < 0.99 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    if bump_scale > 0 and bump_str > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_box(name, size, loc, mat, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_cyl(name, r, depth, loc, mat, parent=None, segs=36, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_torus(name, maj_r, min_r, loc, mat, parent=None, maj_seg=48, min_seg=14, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=maj_r, minor_radius=min_r,
        major_segments=maj_seg, minor_segments=min_seg,
        location=loc, rotation=rot,
    )
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_sphere(name, r, loc, mat, parent=None, segs=16, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_spiral(name, turns, r_start, r_end, tube_r, z, mat, parent, loc=(0, 0, 0)):
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = tube_r
    curve_data.bevel_resolution = 4
    poly = curve_data.splines.new("POLY")
    steps = int(turns * 48)
    poly.points.add(steps)
    for i in range(steps + 1):
        u = i / steps
        ang = u * turns * 2.0 * math.pi
        rad = r_start + (r_end - r_start) * u
        poly.points[i].co = (math.cos(ang) * rad, math.sin(ang) * rad, z, 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_gear(name, r, thick, teeth, loc, mat, parent, spokes=5):
    g = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(g)
    g.parent = parent
    g.location = loc
    add_torus(f"{name}_ring", r * 0.80, min(r * 0.12, thick * 0.65), (0, 0, 0), mat, g, maj_seg=48, min_seg=12)
    add_cyl(f"{name}_hub", r * 0.24, thick * 1.35, (0, 0, 0), mat, g, segs=24)
    for s in range(spokes):
        a = 2 * math.pi * s / spokes
        add_box(f"{name}_sp{s}", (r * 0.56, r * 0.08, thick * 0.72),
                (math.cos(a) * r * 0.48, math.sin(a) * r * 0.48, 0), mat, g, bevel=0.003, rot=(0, 0, a))
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        add_box(f"{name}_t{i}", (r * 0.14, r * 0.085, thick * 0.88),
                (math.cos(a) * r * 0.94, math.sin(a) * r * 0.94, 0), mat, g, bevel=0.002, rot=(0, 0, a))
    return g


def add_escape_wheel(name, r, thick, teeth, loc, mat, parent):
    g = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(g)
    g.parent = parent
    g.location = loc
    add_torus(f"{name}_ring", r * 0.72, thick * 0.55, (0, 0, 0), mat, g, maj_seg=42, min_seg=12)
    add_cyl(f"{name}_hub", r * 0.22, thick * 1.4, (0, 0, 0), mat, g, segs=24)
    for s in range(4):
        a = 2 * math.pi * s / 4
        add_box(f"{name}_sp{s}", (r * 0.52, r * 0.06, thick * 0.7),
                (math.cos(a) * r * 0.44, math.sin(a) * r * 0.44, 0), mat, g, bevel=0.002, rot=(0, 0, a))
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        add_box(f"{name}_et{i}", (r * 0.24, r * 0.055, thick * 0.85),
                (math.cos(a) * r * 0.90, math.sin(a) * r * 0.90, 0), mat, g, bevel=0.002, rot=(0, 0, a + 0.48))
    return g


def set_vis(obj, visible):
    obj.hide_render = not visible
    for c in obj.children:
        set_vis(c, visible)


def setup_studio(width):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 16
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True
    if hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = True
    if hasattr(sc.eevee, "raytracing_options") and hasattr(sc.eevee.raytracing_options, "resolution_scale"):
        sc.eevee.raytracing_options.resolution_scale = "2"

    sc.render.resolution_x = width
    sc.render.resolution_y = int(round(width * 16 / 9))
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass

    world = bpy.data.worlds.new("WarmEditorialStudio")
    sc.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*srgb("#E7DFD1"), 1.0)
    bg.inputs["Strength"].default_value = 0.56

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = srgb(color)
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return ld

    l_key = add_area("Key",  (4.0, -3.6, 5.2), (0, 0, 0.2), 520, 2.4, "#FFF6E8")
    add_area("Rim",  (-4.2, 3.8, 3.8), (0, 0, 0.3), 240, 2.4, "#FFE6C8")
    add_area("Fill", (-3.5, -3.5, 2.2), (0, 0, 0.2), 140, 3.6, "#F5EFE4")

    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam, l_key


def build_watch_world():
    mats = {
        "floor":         make_pbr("Floor", "#DED4C4", rough=0.62, metal=0.0, bump_scale=25.0, bump_str=0.04),
        "pedestal":      make_pbr("Pedestal", "#323741", rough=0.38, metal=0.35, bump_scale=40.0, bump_str=0.10),
        "steel_brushed": make_pbr("SteelBrushed", "#D6DCE4", rough=0.22, metal=0.92, bump_scale=70.0, bump_str=0.07, aniso=0.50),
        "steel_dark":    make_pbr("SteelDark", "#363C47", rough=0.30, metal=0.88, bump_scale=50.0, bump_str=0.08),
        "brass":         make_pbr("Brass", "#E8B94E", rough=0.19, metal=0.94, coat=0.25, bump_scale=60.0, bump_str=0.05),
        "copper":        make_pbr("Copper", "#D87C4E", rough=0.22, metal=0.92, bump_scale=55.0, bump_str=0.06),
        "ruby":          make_pbr("Ruby", "#E6173C", rough=0.04, metal=0.0, coat=1.0, em_hex="#FF2248", em_str=1.8),
        "hairspring":    make_pbr("Hairspring", "#1C62F2", rough=0.14, metal=0.94, em_hex="#2D7BFF", em_str=0.55),
        "heat_glow":     make_pbr("HeatGlow", "#FF5A1F", rough=0.20, metal=0.2, em_hex="#FF6A20", em_str=4.0),
        "spark":         make_pbr("Spark", "#FFD95A", rough=0.10, em_hex="#FFE066", em_str=6.0),
        "hand_cyan":     make_pbr("HandCyan", "#22B8CF", rough=0.18, metal=0.2, em_hex="#22B8CF", em_str=0.8, alpha=0.55),
        "leather":       make_pbr("Leather", "#6A4228", rough=0.58, bump_scale=38.0, bump_str=0.25),
    }

    sc = bpy.context.scene
    root = bpy.data.objects.new("SceneRoot", None)
    sc.collection.objects.link(root)
    add_box("StudioFloor", (20, 20, 0.1), (0, 0, -0.45), mats["floor"], root)
    add_cyl("LabPedestal", 1.65, 0.26, (0, 0, -0.27), mats["pedestal"], root, segs=64)
    add_torus("PedestalRim", 1.66, 0.028, (0, 0, -0.14), mats["steel_brushed"], root, maj_seg=64, min_seg=12)

    mainplate = bpy.data.objects.new("Mainplate", None)
    sc.collection.objects.link(mainplate)
    mainplate.parent = root
    add_cyl("Plate_Base", 1.28, 0.10, (0, 0, -0.08), mats["steel_brushed"], mainplate, segs=64)
    add_torus("Plate_Bevel", 1.28, 0.025, (0, 0, -0.03), mats["steel_dark"], mainplate, maj_seg=64, min_seg=12)

    # --- Scene 1: Mainspring & Direct Hands ---
    g_s1 = bpy.data.objects.new("G_S1", None)
    sc.collection.objects.link(g_s1)
    g_s1.parent = mainplate
    add_cyl("S1_Barrel", 0.56, 0.14, (0, 0, 0.04), mats["steel_dark"], g_s1, segs=48)
    s1_coil = add_spiral("S1_Coil", 5.5, 0.10, 0.48, 0.016, 0.12, mats["steel_brushed"], g_s1)
    add_cyl("S1_Arbor", 0.07, 0.34, (0, 0, 0.14), mats["steel_brushed"], g_s1, segs=24)
    s1_hands = bpy.data.objects.new("S1_Hands", None)
    sc.collection.objects.link(s1_hands)
    s1_hands.parent = g_s1
    s1_hands.location = (0, 0, 0.28)
    add_box("S1_MinHand", (0.85, 0.045, 0.02), (0.36, 0.0, 0.0), mats["steel_brushed"], s1_hands, bevel=0.004)
    add_box("S1_HourHand", (0.52, 0.065, 0.025), (-0.18, -0.14, -0.03), mats["brass"], s1_hands, bevel=0.005, rot=(0, 0, 3.8))
    s1_blur = bpy.data.objects.new("S1_BlurTrails", None)
    sc.collection.objects.link(s1_blur)
    s1_blur.parent = s1_hands
    for idx, ang in enumerate([-0.22, -0.44, -0.66, -0.88]):
        add_box(f"S1_Trail_{idx}", (0.85, 0.04, 0.016), (math.cos(ang) * 0.36, math.sin(ang) * 0.36, -0.004),
                mats["hand_cyan"], s1_blur, bevel=0.003, rot=(0, 0, ang))

    # --- Scene 2+: Physically Connected Horology Gear Train (ZERO floating/disconnected parts!) ---
    # Power chain: Toothed Barrel (-0.66, 0) -> Center Wheel at DEAD CENTER (0, 0) [vertical shaft drives Watch Hands!]
    #              -> Third Wheel (0.54, 0.24) -> Fourth Wheel (0.26, 0.66) -> Escape Wheel (-0.22, 0.66)
    g_gears = bpy.data.objects.new("G_GearTrain", None)
    sc.collection.objects.link(g_gears)
    g_gears.parent = mainplate

    # 1. Toothed Mainspring Barrel (24 outer gear teeth visibly driving Center Wheel!)
    barrel_grp = bpy.data.objects.new("BarrelGrp", None)
    sc.collection.objects.link(barrel_grp)
    barrel_grp.parent = g_gears
    barrel_grp.location = (-0.66, 0.00, 0.12)
    add_cyl("Barrel_Drum", 0.30, 0.12, (0, 0, -0.02), mats["brass"], barrel_grp, segs=42)
    add_cyl("Barrel_Axle", 0.045, 0.24, (0, 0, -0.04), mats["steel_brushed"], barrel_grp, segs=20)
    add_spiral("Barrel_Spring", 4.5, 0.06, 0.26, 0.011, 0.048, mats["steel_brushed"], barrel_grp)
    for i in range(24):
        a = 2 * math.pi * i / 24
        add_box(f"Barrel_T{i}", (0.075, 0.032, 0.06), (math.cos(a) * 0.325, math.sin(a) * 0.325, 0.0),
                mats["brass"], barrel_grp, bevel=0.002, rot=(0, 0, a))

    # 2. Center Wheel at DEAD CENTER (0, 0) with tall vertical Cannon Pinion shaft driving the Watch Hands!
    gear_center = add_gear("Gear_Center", 0.34, 0.06, 22, (0.00, 0.00, 0.12), mats["brass"], g_gears)
    add_cyl("Center_CannonShaft", 0.042, 0.62, (0.00, 0.00, 0.22), mats["steel_brushed"], gear_center, segs=24)

    # 3. Third Wheel meshing cleanly with Center Wheel (dist = 0.591, r1+r2 = 0.61)
    gear_third = add_gear("Gear_Third", 0.27, 0.06, 18, (0.54, 0.24, 0.12), mats["steel_brushed"], g_gears)
    add_cyl("Third_Axle", 0.036, 0.26, (0, 0, -0.02), mats["steel_brushed"], gear_third, segs=20)

    # 4. Fourth Wheel meshing with Third Wheel + upper pinion gear meshing with Escape Wheel!
    gear_fourth = add_gear("Gear_Fourth", 0.24, 0.055, 16, (0.26, 0.66, 0.12), mats["copper"], g_gears)
    add_cyl("Fourth_Axle", 0.036, 0.30, (0, 0, 0.01), mats["steel_brushed"], gear_fourth, segs=20)
    add_gear("Fourth_UpperPinion", 0.24, 0.045, 16, (0, 0, 0.08), mats["copper"], gear_fourth, spokes=4)

    # --- Scene 3+: Swiss Lever Escapement (meshed to Fourth Wheel, tail connected to Balance Impulse Pin!) ---
    g_escape = bpy.data.objects.new("G_Escapement", None)
    sc.collection.objects.link(g_escape)
    g_escape.parent = mainplate
    escape_wheel = add_escape_wheel("EscapeWheel", 0.24, 0.055, 15, (-0.22, 0.66, 0.20), mats["brass"], g_escape)
    add_cyl("Escape_Axle", 0.032, 0.30, (0, 0, -0.06), mats["steel_brushed"], escape_wheel, segs=20)

    fork = bpy.data.objects.new("PalletFork", None)
    sc.collection.objects.link(fork)
    fork.parent = g_escape
    fork.location = (-0.56, 0.36, 0.20)
    # Local +X points at EscapeWheel (+0.34, +0.30 -> dist 0.453, angle +0.72 rad)
    # Local -X tail extends to (-0.80, 0.14) where Balance Wheel's Roller & Ruby Impulse Pin physically engage it!
    add_box("Fork_Stem", (0.34, 0.038, 0.038), (-0.16, 0.0, 0), mats["steel_brushed"], fork, bevel=0.003)
    add_box("Fork_SlotL", (0.08, 0.022, 0.038), (-0.34,  0.032, 0), mats["steel_brushed"], fork, bevel=0.002)
    add_box("Fork_SlotR", (0.08, 0.022, 0.038), (-0.34, -0.032, 0), mats["steel_brushed"], fork, bevel=0.002)
    add_box("Fork_HornL", (0.20, 0.036, 0.038), (0.08,  0.105, 0), mats["steel_brushed"], fork, bevel=0.003, rot=(0, 0,  0.74))
    add_box("Fork_HornR", (0.20, 0.036, 0.038), (0.08, -0.105, 0), mats["steel_brushed"], fork, bevel=0.003, rot=(0, 0, -0.74))
    add_box("Ruby_PalletL", (0.070, 0.028, 0.046), (0.165,  0.17, 0.004), mats["ruby"], fork, bevel=0.002, rot=(0, 0,  0.35))
    add_box("Ruby_PalletR", (0.070, 0.028, 0.046), (0.165, -0.17, 0.004), mats["ruby"], fork, bevel=0.002, rot=(0, 0, -0.35))
    add_cyl("Fork_Pivot", 0.034, 0.26, (0, 0, -0.06), mats["steel_brushed"], fork, segs=20)

    # --- Scene 4: Metal-on-Metal Friction & Sparks (aligned with Center Wheel at 0.00, 0.00) ---
    g_wear = bpy.data.objects.new("G_MetalWear", None)
    sc.collection.objects.link(g_wear)
    g_wear.parent = mainplate
    add_cyl("Wear_Plate", 0.35, 0.06, (0.00, 0.00, 0.16), mats["brass"], g_wear, segs=40)
    wear_pivot = add_cyl("Wear_Pivot", 0.055, 0.34, (0.00, 0.00, 0.20), mats["steel_dark"], g_wear, segs=24)
    heat_ring = add_torus("Heat_Ring", 0.078, 0.020, (0.00, 0.00, 0.205), mats["heat_glow"], g_wear, maj_seg=32, min_seg=10)
    sparks = []
    for k in range(14):
        sp = add_sphere(f"Spark_{k}", 0.014 if k % 2 == 0 else 0.009, (0.00, 0.00, 0.22),
                        mats["spark"] if k % 2 == 0 else mats["copper"], g_wear, segs=10)
        sparks.append(sp)

    # --- Scene 5+: Synthetic Ruby Jewel Bearings (aligned to all 5 real pivot posts!) ---
    g_rubies = bpy.data.objects.new("G_RubyJewels", None)
    sc.collection.objects.link(g_rubies)
    g_rubies.parent = mainplate
    ruby_coords = [
        (0.00, 0.00, 0.165), (0.54, 0.24, 0.165), (0.26, 0.66, 0.245), (-0.22, 0.66, 0.245), (-0.56, 0.36, 0.245)
    ]
    ruby_units = []
    for i, (rx, ry, rz) in enumerate(ruby_coords):
        ru = bpy.data.objects.new(f"RubyUnit_{i}", None)
        sc.collection.objects.link(ru)
        ru.parent = g_rubies
        ru.location = (rx, ry, rz)
        add_torus(f"RubyJewel_{i}", 0.072, 0.026, (0, 0, 0), mats["ruby"], ru, maj_seg=32, min_seg=12)
        add_torus(f"RubySetting_{i}", 0.100, 0.014, (0, 0, 0), mats["brass"], ru, maj_seg=32, min_seg=10)
        add_cyl(f"CleanPivot_{i}", 0.036, 0.16, (0, 0, 0), mats["steel_brushed"], ru, segs=20)
        ruby_units.append((ru, (rx, ry, rz)))

    # --- Scene 7+: Balance Wheel + Roller Impulse Pin physically engaging Pallet Fork tail + Blued Hairspring! ---
    g_balance = bpy.data.objects.new("G_BalanceHairspring", None)
    sc.collection.objects.link(g_balance)
    g_balance.parent = mainplate
    bx, by, bz = (-0.82, 0.13, 0.36)
    g_balance.location = (bx, by, bz)
    add_cyl("Balance_Axle", 0.036, 0.50, (0, 0, -0.14), mats["steel_brushed"], g_balance, segs=24)
    bal_wheel = bpy.data.objects.new("BalWheelRot", None)
    sc.collection.objects.link(bal_wheel)
    bal_wheel.parent = g_balance
    # Roller disc & Red Ruby Impulse Pin at z = -0.16 (world z = 0.20 — exact height of Pallet Fork slot!)
    add_cyl("Balance_Roller", 0.09, 0.032, (0, 0, -0.16), mats["steel_brushed"], bal_wheel, segs=24)
    add_cyl("Impulse_Pin", 0.018, 0.055, (0.06, 0.05, -0.16), mats["ruby"], bal_wheel, segs=16)
    add_torus("Balance_Wheel", 0.36, 0.028, (0, 0, 0), mats["brass"], bal_wheel, maj_seg=56, min_seg=14)
    for s in range(3):
        a = 2 * math.pi * s / 3
        add_box(f"BalSpoke_{s}", (0.34, 0.038, 0.026), (math.cos(a) * 0.17, math.sin(a) * 0.17, 0),
                mats["brass"], bal_wheel, bevel=0.003, rot=(0, 0, a))
    for s in range(12):
        a = 2 * math.pi * s / 12
        add_cyl(f"BalScrew_{s}", 0.015, 0.038, (math.cos(a) * 0.39, math.sin(a) * 0.39, 0),
                mats["steel_brushed"], bal_wheel, segs=12, rot=(0, math.pi / 2, a))
    hairspring = add_spiral("BluedHairspring", 6.0, 0.06, 0.26, 0.0095, 0.050, mats["hairspring"], g_balance)
    # Inner Collet clamping inner end of hairspring directly to rotating Balance Axle
    add_cyl("Hairspring_Collet", 0.058, 0.028, (0, 0, 0.050), mats["brass"], g_balance, segs=24)
    # Outer Hairspring Stud + Balance Cock (stationary steel bridge bolted to mainplate holding Top Ruby & outer spring tip!)
    add_cyl("Hairspring_Stud", 0.026, 0.055, (0.26, 0.0, 0.068), mats["brass"], g_balance, segs=18)
    add_box("Stud_Carrier", (0.28, 0.036, 0.022), (0.14, 0.0, 0.092), mats["steel_brushed"], g_balance, bevel=0.003)
    add_cyl("BalanceCock_Pillar", 0.075, 0.44, (-0.36, -0.26, -0.12), mats["steel_brushed"], g_balance, segs=24)
    add_cyl("BalanceCock_Screw", 0.042, 0.025, (-0.36, -0.26, 0.115), mats["brass"], g_balance, segs=18)
    add_box("BalanceCock_Arm", (0.50, 0.095, 0.032), (-0.18, -0.13, 0.095), mats["steel_brushed"], g_balance, bevel=0.005, rot=(0, 0, 0.62))
    add_torus("TopRuby", 0.050, 0.020, (0, 0, 0.108), mats["ruby"], g_balance, maj_seg=28, min_seg=12)

    # --- Scene 8: Luxury Watch Case, 12 Hour Indices, Strap & Coaxial Hub-Mounted Hands on Center Shaft (0,0)! ---
    g_case = bpy.data.objects.new("G_WatchCase", None)
    sc.collection.objects.link(g_case)
    g_case.parent = mainplate
    add_torus("Watch_Bezel", 1.38, 0.14, (0, 0, 0.32), mats["steel_brushed"], g_case, maj_seg=64, min_seg=18)
    add_cyl("Watch_Crown", 0.14, 0.22, (1.56, 0, 0.18), mats["steel_brushed"], g_case, segs=24, rot=(0, math.pi / 2, 0))
    # 12 crisp metallic hour-marker indices around inner bezel
    for h_idx in range(12):
        ha = 2 * math.pi * h_idx / 12.0
        is_card = (h_idx % 3 == 0)
        add_box(f"HourIdx_{h_idx}", (0.14 if is_card else 0.08, 0.042 if is_card else 0.026, 0.03),
                (math.cos(ha) * 1.18, math.sin(ha) * 1.18, 0.30),
                mats["brass"] if is_card else mats["steel_dark"], g_case, bevel=0.003, rot=(0, 0, ha))
    for sy in (-1.0, 1.0):
        add_box(f"Strap_{sy}", (1.15, 1.45, 0.14), (0, sy * 2.02, 0.04), mats["leather"], g_case, bevel=0.03)
        for sx in (-0.68, 0.68):
            add_box(f"Lug_{sx}_{sy}", (0.24, 0.55, 0.22), (sx, sy * 1.42, 0.12), mats["steel_brushed"], g_case, bevel=0.03)

    # Coaxial hands physically clamped with concentric hub collars onto Center Wheel's vertical shaft at (0, 0)!
    final_hour = bpy.data.objects.new("FinalHourPivot", None)
    sc.collection.objects.link(final_hour)
    final_hour.parent = g_case
    final_hour.location = (0, 0, 0.52)
    add_cyl("Hour_HubCollar", 0.075, 0.040, (0, 0, 0), mats["brass"], final_hour, segs=28)
    add_box("Final_HourHand", (0.64, 0.068, 0.022), (0.30, 0.0, 0.0), mats["brass"], final_hour, bevel=0.004)

    final_min = bpy.data.objects.new("FinalMinPivot", None)
    sc.collection.objects.link(final_min)
    final_min.parent = g_case
    final_min.location = (0, 0, 0.56)
    add_cyl("Min_HubCollar", 0.062, 0.036, (0, 0, 0), mats["steel_dark"], final_min, segs=28)
    add_box("Final_MinHand", (0.98, 0.048, 0.020), (0.46, 0.0, 0.0), mats["steel_dark"], final_min, bevel=0.003)

    final_sec = bpy.data.objects.new("FinalSecPivot", None)
    sc.collection.objects.link(final_sec)
    final_sec.parent = g_case
    final_sec.location = (0, 0, 0.60)
    add_cyl("Sec_HubCap", 0.048, 0.034, (0, 0, 0.004), mats["ruby"], final_sec, segs=28)
    add_box("Final_SecHand", (1.16, 0.020, 0.014), (0.38, 0.0, 0.0), mats["ruby"], final_sec, bevel=0.002)

    return {
        "mainplate": mainplate, "g_s1": g_s1, "s1_coil": s1_coil, "s1_hands": s1_hands, "s1_blur": s1_blur,
        "g_gears": g_gears, "barrel_grp": barrel_grp, "gear_center": gear_center, "gear_third": gear_third, "gear_fourth": gear_fourth,
        "g_escape": g_escape, "escape_wheel": escape_wheel, "fork": fork,
        "g_wear": g_wear, "wear_pivot": wear_pivot, "heat_ring": heat_ring, "sparks": sparks,
        "g_rubies": g_rubies, "ruby_units": ruby_units,
        "g_balance": g_balance, "bal_wheel": bal_wheel, "hairspring": hairspring, "bal_base": (bx, by, bz),
        "g_case": g_case, "final_min": final_min, "final_hour": final_hour, "final_sec": final_sec,
        "mats": mats,
    }


def camera_at(t):
    # 8 distinct camera angles with gentle micro-motion & smooth transitions (2-4s visual rhythm!)
    if t < 9.80:
        k = smoothstep(0.0, 9.80, t)
        eye = lerp_vec((2.35, -3.65, 2.55), (1.95, -3.05, 2.20), k)
        tgt = (0.0, 0.0, 0.12)
        lens = mix(45.0, 50.0, k)
    elif t < 18.65:
        k = smoothstep(9.80, 18.65, t)
        eye = lerp_vec((1.65, -2.75, 3.35), (1.25, -2.35, 2.95), k)
        tgt = (0.05, 0.08, 0.14)
        lens = mix(48.0, 53.0, k)
    elif t < 27.30:
        k = smoothstep(18.65, 27.30, t)
        eye = lerp_vec((-0.90, -0.58, 1.40), (-0.75, -0.45, 1.25), k)
        tgt = (-0.38, 0.52, 0.20)
        lens = mix(62.0, 70.0, k)
    elif t < 36.00:
        k = smoothstep(27.30, 36.00, t)
        eye = lerp_vec((0.72, -1.15, 1.08), (0.62, -1.02, 0.96), k)
        tgt = (0.00, 0.00, 0.20)
        lens = mix(76.0, 84.0, k)
    elif t < 44.55:
        k = smoothstep(36.00, 44.55, t)
        eye = lerp_vec((0.64, -1.04, 0.98), (0.78, -1.22, 1.14), k)
        tgt = (0.00, 0.00, 0.18)
        lens = mix(82.0, 72.0, k)
    elif t < 52.80:
        k = smoothstep(44.55, 52.80, t)
        eye = lerp_vec((2.55, -3.45, 2.45), (2.75, -3.65, 2.60), k)
        tgt = (-0.05, 0.15, 0.78)
        lens = 46.0
    elif t < 60.85:
        # Hero macro framing Balance Wheel + Hairspring AND showing its Impulse Pin engaged with Pallet Fork!
        k = smoothstep(52.80, 60.85, t)
        eye = lerp_vec((-0.10, -1.55, 1.48), (-0.25, -1.30, 1.28), k)
        tgt = (-0.72, 0.22, 0.32)
        lens = mix(60.0, 68.0, k)
    else:
        # Hero Pull-Back Finale!
        k = smoothstep(60.85, 68.00, t)
        eye = lerp_vec((0.35, -3.15, 3.85), (0.0, -4.05, 5.15), k)
        tgt = (0.0, 0.0, 0.22)
        lens = mix(48.0, 43.0, k)
    return Vector(eye), Vector(tgt), lens


def apply_frame(t, cam, l_key, w):
    eye, tgt, lens = camera_at(t)
    cam.data.lens = lens
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()

    # Subtle 0.8s exposure highlight pulses on key VO callouts!
    pulse = 0.0
    for tp in (2.2, 10.6, 19.6, 29.8, 36.8, 47.6, 53.6, 61.5):
        if tp <= t <= tp + 0.85:
            pulse = max(pulse, math.sin(math.pi * (t - tp) / 0.85))
    l_key.energy = 520.0 + 130.0 * pulse

    # Strict Zero-Premature-Reveal visibility flags
    show_s1      = (t < 9.80)
    show_gears   = (t >= 9.80)
    show_escape  = (t >= 18.65)
    show_wear    = (27.30 <= t < 36.00)
    show_rubies  = (t >= 36.00)
    show_balance = (t >= 52.80)
    show_case    = (t >= 60.85)

    set_vis(w["g_s1"], show_s1)
    set_vis(w["g_gears"], show_gears)
    set_vis(w["g_escape"], show_escape)
    set_vis(w["g_wear"], show_wear)
    set_vis(w["g_rubies"], show_rubies)
    set_vis(w["g_balance"], show_balance)
    set_vis(w["g_case"], show_case)

    # Scene 1 animation: wind tight -> violent snap at 7.55s!
    if show_s1:
        if t < 5.80:
            wind = smoothstep(0.4, 5.5, t)
            sc_c = mix(1.0, 0.72, wind)
            w["s1_coil"].scale = (sc_c, sc_c, 1.0)
            w["s1_coil"].rotation_euler = (0, 0, wind * 5.0)
            w["s1_hands"].rotation_euler = (0, 0, -wind * 1.4)
            set_vis(w["s1_blur"], False)
        elif t < 7.55:
            w["s1_coil"].scale = (0.72, 0.72, 1.0)
            w["s1_coil"].rotation_euler = (0, 0, 5.0)
            w["s1_hands"].rotation_euler = (0, 0, -1.4)
            set_vis(w["s1_blur"], False)
        else:
            dt = t - 7.55
            snap = ease_out(dt / 1.2)
            sc_c = mix(0.72, 1.12, snap)
            w["s1_coil"].scale = (sc_c, sc_c, 1.0)
            w["s1_coil"].rotation_euler = (0, 0, 5.0 - snap * 24.0)
            w["s1_hands"].rotation_euler = (0, 0, -1.4 - dt * 28.0)
            set_vis(w["s1_blur"], True)

    # Scene 2+: Gear Train drops in & animates according to current phase!
    if show_gears:
        d0 = ease_out((t - 9.80) / 0.8)
        d1 = ease_out((t - 10.30) / 0.8)
        d2 = ease_out((t - 10.80) / 0.8)
        d3 = ease_out((t - 11.30) / 0.8)
        w["barrel_grp"].location  = (-0.66, 0.00, mix(1.2, 0.12, d0))
        w["gear_center"].location = ( 0.00, 0.00, mix(1.4, 0.12, d1))
        w["gear_third"].location  = ( 0.54, 0.24, mix(1.6, 0.12, d2))
        w["gear_fourth"].location = ( 0.26, 0.66, mix(1.8, 0.12, d3))

        # Compute angular phase of gear train per scene!
        if t < 18.65:
            # Accelerating freewheel out of control after 13.8s
            dt = max(0.0, t - 11.5)
            accel = max(0.0, t - 13.8) ** 2.2 * 2.4
            ang = dt * 1.4 + accel
        elif t < 27.30:
            # Discrete Swiss lever escapement tick-tock pulses (4 Hz)!
            ticks = math.floor(max(0.0, t - 19.4) * 4.0)
            frac = smoothstep(0.0, 0.35, (max(0.0, t - 19.4) * 4.0) % 1.0)
            ang = (ticks + frac) * 0.22
        elif t < 36.00:
            # Metal-on-metal drag slowing down to complete stall at 34.8s
            u = clamp((t - 27.30) / 7.5)
            ang = 7.0 + (1.0 - (1.0 - u) ** 2.6) * 3.8
        elif t < 44.55:
            # Silky smooth spin after ruby bearings!
            ang = 11.0 + (t - 36.00) * 2.2
        elif t < 52.80:
            # Erratic gravity-drift jitter (fast then slow!)
            dt = t - 44.55
            ang = 30.0 + dt * 2.4 + 2.2 * math.sin(dt * 1.8)
        else:
            # Rock-solid 6 Hz Swiss chronometer precision!
            dt = t - 52.80
            ticks = math.floor(dt * 6.0)
            frac = smoothstep(0.0, 0.35, (dt * 6.0) % 1.0)
            ang = 50.0 + (ticks + frac) * 0.14

        w["barrel_grp"].rotation_euler  = (0, 0, -ang * 0.45)
        w["gear_center"].rotation_euler = (0, 0,  ang * 1.00)
        w["gear_third"].rotation_euler  = (0, 0, -ang * 1.35)
        w["gear_fourth"].rotation_euler = (0, 0,  ang * 1.80)

    # Scene 3+: Escapement & Pallet Fork rocking (base angle +0.72 rad points cleanly at EscapeWheel & tail to Balance!)
    if show_escape:
        ed = ease_out((t - 18.65) / 0.75)
        w["escape_wheel"].location = (-0.22, 0.66, mix(1.5, 0.20, ed))
        w["fork"].location = (-0.56, 0.36, mix(1.5, 0.20, ed))
        fork_base = 0.72
        if t < 27.30:
            ticks = math.floor(max(0.0, t - 19.4) * 4.0)
            frac = smoothstep(0.0, 0.35, (max(0.0, t - 19.4) * 4.0) % 1.0)
            w["escape_wheel"].rotation_euler = (0, 0, -(ticks + frac) * (2 * math.pi / 15.0))
            fork_sign = 1.0 if (ticks % 2 == 0) else -1.0
            w["fork"].rotation_euler = (0, 0, fork_base + fork_sign * 0.12)
        elif t < 52.80:
            w["escape_wheel"].rotation_euler = (0, 0, -t * 1.6)
            w["fork"].rotation_euler = (0, 0, fork_base + 0.11 * math.sin(t * 14.0))
        else:
            dt = t - 52.80
            ticks = math.floor(dt * 6.0)
            frac = smoothstep(0.0, 0.35, (dt * 6.0) % 1.0)
            w["escape_wheel"].rotation_euler = (0, 0, -(ticks + frac) * (2 * math.pi / 15.0))
            fork_sign = 1.0 if (ticks % 2 == 0) else -1.0
            w["fork"].rotation_euler = (0, 0, fork_base + fork_sign * 0.11)

    # Scene 4: Metal-on-Metal Heat Glow + Flying Sparks (at Center Wheel 0, 0)
    if show_wear:
        u = clamp((t - 28.5) / 6.2)
        stall = 1.0 - smoothstep(34.0, 35.4, t)
        w["wear_pivot"].rotation_euler = (0, 0, (t - 27.3) * 8.0 * (1.0 - 0.85 * u))
        h_sc = mix(0.85, 1.18, smoothstep(28.8, 33.5, t)) * (0.95 + 0.08 * math.sin(t * 16.0))
        w["heat_ring"].scale = (h_sc, h_sc, 1.0)
        for k, sp in enumerate(w["sparks"]):
            cy = ((t * 1.8 + k * 0.17) % 1.0)
            ang = k * (2 * math.pi / 14.0) + t * 0.6
            dist = 0.08 + cy * 0.30 * stall
            hz = 0.21 + math.sin(cy * math.pi) * 0.16 * stall
            sp.location = (math.cos(ang) * dist, math.sin(ang) * dist, hz)
            s_sz = (1.0 - cy) * stall
            sp.scale = (s_sz, s_sz, s_sz)

    # Scene 5+: Synthetic Ruby Bearings press-fit cleanly from above!
    if show_rubies:
        for i, (ru, (rx, ry, rz)) in enumerate(w["ruby_units"]):
            rd = ease_out((t - (36.15 + i * 0.22)) / 0.65)
            ru.location = (rx, ry, mix(rz + 0.95, rz, rd))

    # Scene 6: Floating Dynamic Tilt (zero floor intersection!)
    if 44.55 <= t < 52.80:
        lift_in = smoothstep(44.55, 45.6, t)
        lift_out = 1.0 - smoothstep(51.8, 52.80, t)
        lift = lift_in * lift_out
        w["mainplate"].location = (0.0, 0.0, 0.72 * lift)
        rock = math.sin((t - 45.2) * 1.75)
        w["mainplate"].rotation_euler = Euler((0.42 * rock * lift, -0.34 * math.cos((t - 45.2) * 1.35) * lift, 0.0), "XYZ")
    else:
        w["mainplate"].location = (0.0, 0.0, 0.0)
        w["mainplate"].rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    # Scene 7+: Balance Wheel & Breathing Blued-Steel Hairspring!
    if show_balance:
        bx, by, bz = w["bal_base"]
        bd = ease_out((t - 52.80) / 0.85)
        w["g_balance"].location = (bx, by, mix(bz + 1.25, bz, bd))
        osc = math.sin((t - 53.0) * 2.0 * math.pi * 3.0)  # 3 Hz = 6 beats/sec!
        w["bal_wheel"].rotation_euler = (0, 0, osc * 0.95)
        hs_sc = 1.0 + 0.10 * osc
        w["hairspring"].scale = (hs_sc, hs_sc, 1.0)

    # Scene 8: Watch Case drops in & Hands sweep smoothly!
    if show_case:
        cd = ease_out((t - 60.85) / 1.1)
        w["g_case"].location = (0.0, 0.0, mix(2.2, 0.0, cd))
        dt = max(0.0, t - 60.85)
        w["final_hour"].rotation_euler = (0, 0, 2.55 - dt * 0.01)
        w["final_min"].rotation_euler  = (0, 0, 0.55 - dt * 0.08)
        # Smooth 6 Hz Swiss mechanical seconds sweep!
        ticks = math.floor(dt * 6.0)
        w["final_sec"].rotation_euler  = (0, 0, -1.30 - ticks * (2 * math.pi / 360.0))


def export_tracking(out_json):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam, _ = setup_studio(1080)
    sc = bpy.context.scene
    anchors = {
        "mainspring": Vector((0.0, 0.0, 0.14)),
        "gears":      Vector((0.00, 0.00, 0.16)),
        "escapement": Vector((-0.38, 0.52, 0.22)),
        "wear":       Vector((0.00, 0.00, 0.21)),
        "ruby":       Vector((0.00, 0.00, 0.19)),
        "drift":      Vector((0.00, 0.15, 0.88)),
        "balance":    Vector((-0.82, 0.13, 0.42)),
        "watch":      Vector((0.0, 0.0, 0.58)),
    }
    tracks = {k: [] for k in anchors}
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        eye, tgt, lens = camera_at(t)
        cam.data.lens = lens
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        for name, pt in anchors.items():
            co = world_to_camera_view(sc, cam, pt)
            tracks[name].append([round(co.x * CANVAS_W, 1), round((1.0 - co.y) * CANVAS_H, 1)])
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(tracks, f)
    print(f"Exported 3D->2D tracking ({TOTAL_FRAMES} frames) -> {out_json}", flush=True)


def main():
    rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not rest:
        sys.exit("Missing arguments")
    if rest[0] == "--tracking":
        export_tracking(os.path.abspath(rest[1]))
        return

    stills_mode = (rest[0] == "--stills")
    if stills_mode:
        out_dir = os.path.abspath(rest[1])
        width = int(rest[2])
        frames = sorted({max(1, min(TOTAL_FRAMES, round(float(a) * FPS) + 1)) for a in rest[3:]})
    else:
        out_dir = os.path.abspath(rest[0])
        width = int(rest[1])
        f_start = int(rest[2])
        f_end = int(rest[3])
        frames = list(range(f_start, f_end + 1))

    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam, l_key = setup_studio(width)
    w = build_watch_world()
    sc = bpy.context.scene

    for f in frames:
        out_path = os.path.join(out_dir, f"{f:04d}.png")
        if os.path.exists(out_path) and not stills_mode:
            continue
        t = (f - 1) / FPS
        apply_frame(t, cam, l_key, w)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
