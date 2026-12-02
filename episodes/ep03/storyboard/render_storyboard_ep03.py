"""HOWBOXLAB Episode 3 — 'Why a Mechanical Watch Doesn't Unwind in 1 Second'
Step 1: Static 3D Blender 5.3 EEVEE PBR Storyboard Generator (8 Distinct Camera Angles, Zero Mascot, Dark Charcoal Lab).

Renders 8 static frames (scene_01.png .. scene_08.png) matching the exact Causal Escalation beats
with ZERO premature reveals, real machined PBR watch anatomy, and distinct camera framing per scene.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

OUT_DIR = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT_DIR, exist_ok=True)


def srgb(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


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


def add_sphere(name, r, loc, mat, parent=None, segs=18, scale=(1, 1, 1)):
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


def add_gear(name, r, thick, teeth, loc, mat, parent, spokes=5, hole_r=None, rot=(0, 0, 0)):
    g = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(g)
    g.parent = parent
    g.location = loc
    g.rotation_euler = Euler(rot, "XYZ")
    # Outer ring + hub + spokes (authentic skeletonized watch gear!)
    add_torus(f"{name}_ring", r * 0.80, min(r * 0.12, thick * 0.65), (0, 0, 0), mat, g, maj_seg=48, min_seg=12)
    add_cyl(f"{name}_hub", r * 0.24, thick * 1.35, (0, 0, 0), mat, g, segs=24)
    for s in range(spokes):
        a = 2 * math.pi * s / spokes
        sx = math.cos(a) * r * 0.48
        sy = math.sin(a) * r * 0.48
        add_box(f"{name}_sp{s}", (r * 0.56, r * 0.08, thick * 0.72), (sx, sy, 0), mat, g, bevel=0.003, rot=(0, 0, a))
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        tx = math.cos(a) * r * 0.94
        ty = math.sin(a) * r * 0.94
        add_box(f"{name}_t{i}", (r * 0.14, r * 0.085, thick * 0.88), (tx, ty, 0), mat, g, bevel=0.002, rot=(0, 0, a))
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
        add_box(f"{name}_sp{s}", (r * 0.52, r * 0.06, thick * 0.7), (math.cos(a) * r * 0.44, math.sin(a) * r * 0.44, 0),
                mat, g, bevel=0.002, rot=(0, 0, a))
    # Angled Swiss club teeth!
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        tx = math.cos(a) * r * 0.90
        ty = math.sin(a) * r * 0.90
        add_box(f"{name}_et{i}", (r * 0.24, r * 0.055, thick * 0.85), (tx, ty, 0), mat, g, bevel=0.002, rot=(0, 0, a + 0.48))
    return g


def setup_dark_charcoal_studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True
    if hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = True

    sc.render.resolution_x = 540
    sc.render.resolution_y = 960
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
        return lo

    add_area("Key",  (4.0, -3.6, 5.2), (0, 0, 0.2), 520, 2.4, "#FFF6E8")
    add_area("Rim",  (-4.2, 3.8, 3.8), (0, 0, 0.3), 240, 2.4, "#FFE6C8")
    add_area("Fill", (-3.5, -3.5, 2.2), (0, 0, 0.2), 140, 3.6, "#F5EFE4")

    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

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
        "glass":         make_pbr("SapphireGlass", "#DCEEFF", rough=0.03, metal=0.0, coat=1.0, alpha=0.18),
        "red_alert":     make_pbr("RedAlert", "#FF3B28", rough=0.20, em_hex="#FF3B28", em_str=2.5),
    }

    root = bpy.data.objects.new("SceneRoot", None)
    sc.collection.objects.link(root)
    add_box("StudioFloor", (20, 20, 0.1), (0, 0, -0.45), mats["floor"], root)
    add_cyl("LabPedestal", 1.65, 0.26, (0, 0, -0.27), mats["pedestal"], root, segs=64)
    add_torus("PedestalRim", 1.66, 0.028, (0, 0, -0.14), mats["steel_brushed"], root, maj_seg=64, min_seg=12)

    return sc, cam, root, mats


def aim(cam, eye, tgt, lens=50.0):
    cam.data.lens = lens
    e = Vector(eye)
    t = Vector(tgt)
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()


def set_vis(obj, visible):
    obj.hide_render = not visible
    for c in obj.children:
        set_vis(c, visible)


def render_all():
    sc, cam, root, mats = setup_dark_charcoal_studio()

    # Mainplate (always present on pedestal)
    mainplate = bpy.data.objects.new("Mainplate", None)
    sc.collection.objects.link(mainplate)
    mainplate.parent = root
    add_cyl("Plate_Base", 1.28, 0.10, (0, 0, -0.08), mats["steel_brushed"], mainplate, segs=64)
    add_torus("Plate_Bevel", 1.28, 0.025, (0, 0, -0.03), mats["steel_dark"], mainplate, maj_seg=64, min_seg=12)

    # --- GROUP 1: Mainspring Barrel + Direct Spinning Watch Hands (Scene 1) ---
    g_s1 = bpy.data.objects.new("G_Scene1_Mainspring", None)
    sc.collection.objects.link(g_s1)
    g_s1.parent = mainplate
    add_cyl("Barrel_Rim", 0.56, 0.14, (0, 0, 0.04), mats["steel_dark"], g_s1, segs=48)
    add_spiral("Mainspring_Coil", 5.5, 0.10, 0.48, 0.016, 0.12, mats["steel_brushed"], g_s1)
    add_cyl("Center_Arbor", 0.07, 0.34, (0, 0, 0.14), mats["steel_brushed"], g_s1, segs=24)
    # Blur-trailed spinning hands (showing violent 1-second unwind!)
    for idx, ang in enumerate([0.0, 0.35, 0.70, 1.05, 1.40]):
        m_hand = mats["steel_brushed"] if idx == 0 else mats["hand_cyan"]
        add_box(f"MinuteHand_{idx}", (0.85, 0.045, 0.02), (math.cos(ang) * 0.36, math.sin(ang) * 0.36, 0.28),
                m_hand, g_s1, bevel=0.004, rot=(0, 0, ang))
    add_box("HourHand", (0.52, 0.065, 0.025), (-0.18, -0.14, 0.25), mats["brass"], g_s1, bevel=0.005, rot=(0, 0, 3.8))

    # --- GROUP 2: Interlocking Brass & Steel Gear Train (Scene 2+) ---
    g_gears = bpy.data.objects.new("G_GearTrain", None)
    sc.collection.objects.link(g_gears)
    g_gears.parent = mainplate
    add_cyl("Barrel_Drum", 0.44, 0.15, (-0.52, -0.22, 0.05), mats["brass"], g_gears, segs=42)
    add_spiral("Barrel_Spring_Inner", 4.5, 0.08, 0.36, 0.013, 0.13, mats["steel_brushed"], g_gears, loc=(-0.52, -0.22, 0))
    add_gear("Gear_Center", 0.42, 0.07, 22, (0.14, -0.20, 0.12), mats["brass"], g_gears)
    add_gear("Gear_Third",  0.34, 0.07, 18, (0.58,  0.22, 0.18), mats["steel_brushed"], g_gears)
    add_gear("Gear_Fourth", 0.28, 0.06, 16, (0.10,  0.54, 0.24), mats["copper"], g_gears)

    # --- GROUP 3: Swiss Lever Escapement + Ruby Pallet Fork (Scene 3+) ---
    g_escape = bpy.data.objects.new("G_Escapement", None)
    sc.collection.objects.link(g_escape)
    g_escape.parent = mainplate
    add_escape_wheel("EscapeWheel", 0.34, 0.06, 15, (-0.36, 0.44, 0.28), mats["brass"], g_escape)
    # Anchor-shaped steel Pallet Fork + 2 glowing Ruby Pallet Jewels
    fork = bpy.data.objects.new("PalletFork", None)
    sc.collection.objects.link(fork)
    fork.parent = g_escape
    fork.location = (-0.72, 0.18, 0.28)
    fork.rotation_euler = (0, 0, -0.35)
    add_box("Fork_Stem", (0.34, 0.05, 0.045), (-0.14, 0.0, 0), mats["steel_brushed"], fork, bevel=0.004)
    add_box("Fork_HornL", (0.24, 0.05, 0.045), (0.08,  0.14, 0), mats["steel_brushed"], fork, bevel=0.004, rot=(0, 0,  0.65))
    add_box("Fork_HornR", (0.24, 0.05, 0.045), (0.08, -0.14, 0), mats["steel_brushed"], fork, bevel=0.004, rot=(0, 0, -0.65))
    add_box("Ruby_PalletL", (0.09, 0.038, 0.055), (0.18,  0.22, 0.005), mats["ruby"], fork, bevel=0.003, rot=(0, 0,  0.45))
    add_box("Ruby_PalletR", (0.09, 0.038, 0.055), (0.18, -0.22, 0.005), mats["ruby"], fork, bevel=0.003, rot=(0, 0, -0.45))
    add_cyl("Fork_Pivot", 0.04, 0.14, (0, 0, 0), mats["steel_brushed"], fork, segs=20)

    # --- GROUP 4: Metal-on-Metal Friction & Sparks (Scene 4 ONLY) ---
    g_wear = bpy.data.objects.new("G_MetalWear", None)
    sc.collection.objects.link(g_wear)
    g_wear.parent = mainplate
    add_cyl("Wear_Plate", 0.50, 0.08, (0.14, -0.20, 0.18), mats["brass"], g_wear, segs=40)
    add_cyl("Wear_Pivot", 0.06, 0.36, (0.14, -0.20, 0.22), mats["steel_dark"], g_wear, segs=24)
    add_torus("Heat_Ring", 0.085, 0.022, (0.14, -0.20, 0.225), mats["heat_glow"], g_wear, maj_seg=32, min_seg=10)
    for k in range(14):
        ang = k * (2 * math.pi / 14) + 0.2
        dist = 0.11 + (k % 4) * 0.065
        hz = 0.24 + (k % 3) * 0.055
        add_sphere(f"Spark_{k}", 0.015 if k % 2 == 0 else 0.010,
                   (0.14 + math.cos(ang) * dist, -0.20 + math.sin(ang) * dist, hz),
                   mats["spark"] if k % 2 == 0 else mats["copper"], g_wear, segs=10)

    # --- GROUP 5: Synthetic Ruby Jewel Bearings (Scene 5+) ---
    g_rubies = bpy.data.objects.new("G_RubyJewels", None)
    sc.collection.objects.link(g_rubies)
    g_rubies.parent = mainplate
    for i, (rx, ry, rz) in enumerate([
        (0.14, -0.20, 0.20), (0.58, 0.22, 0.24), (0.10, 0.54, 0.30), (-0.36, 0.44, 0.34), (-0.72, 0.18, 0.34)
    ]):
        add_torus(f"RubyJewel_{i}", 0.075, 0.028, (rx, ry, rz), mats["ruby"], g_rubies, maj_seg=32, min_seg=12)
        add_torus(f"RubySetting_{i}", 0.105, 0.014, (rx, ry, rz), mats["brass"], g_rubies, maj_seg=32, min_seg=10)
        add_cyl(f"CleanPivot_{i}", 0.036, 0.16, (rx, ry, rz), mats["steel_brushed"], g_rubies, segs=20)

    # --- GROUP 6: Balance Wheel + Blued-Steel Hairspring (Scene 7+) ---
    g_balance = bpy.data.objects.new("G_BalanceHairspring", None)
    sc.collection.objects.link(g_balance)
    g_balance.parent = mainplate
    bx, by, bz = (-0.12, -0.18, 0.44)
    add_cyl("Balance_Axle", 0.04, 0.38, (bx, by, bz - 0.10), mats["steel_brushed"], g_balance, segs=24)
    add_torus("Balance_Wheel", 0.46, 0.032, (bx, by, bz), mats["brass"], g_balance, maj_seg=56, min_seg=14)
    for s in range(3):
        a = 2 * math.pi * s / 3
        add_box(f"BalSpoke_{s}", (0.44, 0.045, 0.03), (bx + math.cos(a) * 0.22, by + math.sin(a) * 0.22, bz),
                mats["brass"], g_balance, bevel=0.003, rot=(0, 0, a))
    # Tiny balance timing screws around rim
    for s in range(12):
        a = 2 * math.pi * s / 12
        add_cyl(f"BalScrew_{s}", 0.018, 0.045, (bx + math.cos(a) * 0.50, by + math.sin(a) * 0.50, bz),
                mats["steel_brushed"], g_balance, segs=12, rot=(0, math.pi / 2, a))
    # Iconic blued-steel hairspring spiral!
    add_spiral("BluedHairspring", 6.5, 0.07, 0.33, 0.011, bz + 0.055, mats["hairspring"], g_balance, loc=(bx, by, 0))
    add_torus("TopRuby", 0.055, 0.022, (bx, by, bz + 0.10), mats["ruby"], g_balance, maj_seg=28, min_seg=12)

    # --- GROUP 7: Finished Luxury Watch Case + Leather Strap + Hands (Scene 8 ONLY) ---
    g_case = bpy.data.objects.new("G_WatchCase", None)
    sc.collection.objects.link(g_case)
    g_case.parent = mainplate
    add_torus("Watch_Bezel", 1.38, 0.14, (0, 0, 0.32), mats["steel_brushed"], g_case, maj_seg=64, min_seg=18)
    add_cyl("Watch_Crown", 0.14, 0.22, (1.56, 0, 0.18), mats["steel_brushed"], g_case, segs=24, rot=(0, math.pi / 2, 0))
    # Lugs + Brown Leather Straps
    for sy in (-1.0, 1.0):
        add_box(f"Strap_{sy}", (1.15, 1.45, 0.14), (0, sy * 2.02, 0.04), mats["leather"], g_case, bevel=0.03)
        for sx in (-0.68, 0.68):
            add_box(f"Lug_{sx}_{sy}", (0.24, 0.55, 0.22), (sx, sy * 1.42, 0.12), mats["steel_brushed"], g_case, bevel=0.03)
    # Bridges & crisp watch hands
    add_box("TopBridge", (1.45, 0.24, 0.05), (0.30, 0.35, 0.38), mats["steel_brushed"], g_case, bevel=0.01, rot=(0, 0, 0.3))
    add_box("Final_MinHand", (0.95, 0.04, 0.018), (0.36, 0.22, 0.58), mats["steel_brushed"], g_case, bevel=0.003, rot=(0, 0, 0.55))
    add_box("Final_HourHand", (0.62, 0.055, 0.020), (-0.22, 0.16, 0.56), mats["brass"], g_case, bevel=0.004, rot=(0, 0, 2.55))
    add_box("Final_SecHand", (1.05, 0.018, 0.014), (0.10, -0.38, 0.60), mats["ruby"], g_case, bevel=0.002, rot=(0, 0, -1.3))

    # --- RENDER 8 DISTINCT STORYBOARD SCENES ---
    scenes = [
        # (filename, vis_flags(s1, gears, escape, wear, rubies, balance, case), tilt_mainplate, z_lift, eye, tgt, lens)
        ("scene_01.png", (True,  False, False, False, False, False, False), (0, 0, 0),        0.0,  (2.2, -3.4, 2.4),  (0.0, 0.0, 0.10),  46.0),
        ("scene_02.png", (False, True,  False, False, False, False, False), (0, 0, 0),        0.0,  (1.5, -2.6, 3.2),  (0.05, 0.08, 0.12), 50.0),
        ("scene_03.png", (False, True,  True,  False, False, False, False), (0, 0, 0),        0.0,  (-1.1, -1.3, 1.55),(-0.52, 0.32, 0.28), 68.0),
        ("scene_04.png", (False, True,  True,  True,  False, False, False), (0, 0, 0),        0.0,  (0.85, -1.35, 1.15),(0.14, -0.20, 0.22), 78.0),
        ("scene_05.png", (False, True,  True,  False, True,  False, False), (0, 0, 0),        0.0,  (0.85, -1.35, 1.15),(0.14, -0.20, 0.22), 78.0),
        ("scene_06.png", (False, True,  True,  False, True,  False, False), (0.42, -0.32, 0), 0.72, (2.6, -3.5, 2.5),  (-0.05, 0.08, 0.78), 46.0),
        ("scene_07.png", (False, True,  True,  False, True,  True,  False), (0, 0, 0),        0.0,  (0.95, -1.85, 1.55),(-0.12, -0.18, 0.44), 66.0),
        ("scene_08.png", (False, True,  True,  False, True,  True,  True ), (0, 0, 0),        0.0,  (0.0, -3.8, 4.9),  (0.0, 0.0, 0.22),  44.0),
    ]

    groups = [g_s1, g_gears, g_escape, g_wear, g_rubies, g_balance, g_case]
    for fname, flags, tilt, z_lift, eye, tgt, lens in scenes:
        for grp, vis in zip(groups, flags):
            set_vis(grp, vis)
        mainplate.rotation_euler = Euler(tilt, "XYZ")
        mainplate.location = (0.0, 0.0, z_lift)
        aim(cam, eye, tgt, lens=lens)
        out_path = os.path.join(OUT_DIR, fname)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print("Rendered storyboard:", fname, flush=True)


if __name__ == "__main__":
    render_all()
