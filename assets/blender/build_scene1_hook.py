"""HOWBOXLAB Pilot #1 — Scene 1 (5.5s Opening Hook) in Blender 5.0.1 EEVEE (fast!).

Synced to Rami's real VO (vo_pilot1_full.wav 0.0s - 5.5s):
  0.00 - 1.95s: "Suppose you want a backyard pool." (Diorama settles, mascot looks at empty grass)
  1.95 - 3.50s: "So you grab a shovel, dig a big rectangular hole..." (2 energetic shovel digs, pit carves open, dirt mound grows)
  3.50 - 5.50s: "...and fill it with water." (Shovel drops by mound, mascot aims green garden hose, blue water stream fills the pit)

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene1_hook.py -- <out_dir> <width> [times...]
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

FPS = 24
DURATION = 5.5
TOTAL_FRAMES = int(round(FPS * DURATION))  # 132 frames


def parse_args():
    rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(rest) < 2:
        sys.exit("Usage: blender -b -P build_scene1_hook.py -- <out_dir> <width> [times...]")
    return os.path.abspath(rest[0]), int(rest[1]), [float(a) for a in rest[2:]]


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def make_mat(name, hex_color, rough=0.45, metal=0.0, coat=0.0, bump_scale=0.0, bump_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hex_color), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_scale > 0 and bump_strength > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 5.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_box(name, size, loc, mat, parent=None, bevel=0.015, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_cyl(name, r, h, loc, mat, parent=None, rot=(0, 0, 0), segs=22):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1), segs=22):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=14, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_limb(name, p0, p1, r, mat, parent=None, segs=22):
    """Connect two exact 3D points with a seamless smooth cylinder + end-cap spheres (never detaches!)."""
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    mid = (v0 + v1) * 0.5
    length = diff.length
    rot = diff.to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, r, length, mid, mat, parent, rot=rot, segs=segs)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def build_yard_diorama(mats):
    root = bpy.data.objects.new("YardRoot", None)
    bpy.context.scene.collection.objects.link(root)

    # Floating 3.4 x 3.4 earth cross-section with a built-in rectangular pit (X: -0.95..0.55, Y: -1.05..-0.05)
    # Full base below pit (Z: -1.45..-0.55)
    add_box("Soil_Gravel", (3.40, 3.40, 0.24), (0, 0, -1.33), mats["gravel"], root, bevel=0.01)
    add_box("Soil_Sand", (3.40, 3.40, 0.34), (0, 0, -1.04), mats["sand"], root, bevel=0.01)
    add_box("Soil_Clay", (3.40, 3.40, 0.34), (0, 0, -0.70), mats["clay"], root, bevel=0.01)

    # Topsoil rim surrounding the rectangular pit (Z: -0.53..0.0)
    # Back strip (Y: -0.05..1.70 -> depth 1.75, center Y=0.825)
    add_box("Top_Back", (3.40, 1.75, 0.53), (0, 0.825, -0.265), mats["topsoil"], root, bevel=0.01)
    # Front strip (Y: -1.70..-1.05 -> depth 0.65, center Y=-1.375)
    add_box("Top_Front", (3.40, 0.65, 0.53), (0, -1.375, -0.265), mats["topsoil"], root, bevel=0.01)
    # Left strip beside pit (X: -1.70..-0.95 -> w=0.75, Y: -1.05..-0.05 -> d=1.00)
    add_box("Top_Left", (0.75, 1.00, 0.53), (-1.325, -0.55, -0.265), mats["topsoil"], root, bevel=0.01)
    # Right strip beside pit (X: 0.55..1.70 -> w=1.15, Y: -1.05..-0.05 -> d=1.00)
    add_box("Top_Right", (1.15, 1.00, 0.53), (1.125, -0.55, -0.265), mats["topsoil"], root, bevel=0.01)

    # Grass lawn rim on top (Z: 0.0..0.08)
    add_box("Grass_Back", (3.42, 1.77, 0.08), (0, 0.825, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_Front", (3.42, 0.67, 0.08), (0, -1.375, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_Left", (0.77, 1.02, 0.08), (-1.325, -0.55, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_Right", (1.17, 1.02, 0.08), (1.125, -0.55, 0.04), mats["grass"], root, bevel=0.02)

    # Removable grass+dirt plug covering the pit before digging (sinks cleanly as mascot digs!)
    pit_plug = bpy.data.objects.new("PitPlug", None)
    bpy.context.scene.collection.objects.link(pit_plug)
    pit_plug.parent = root
    add_box("Plug_Grass", (1.52, 1.02, 0.085), (-0.20, -0.55, 0.04), mats["grass"], pit_plug, bevel=0.015)
    add_box("Plug_Dirt", (1.50, 1.00, 0.48), (-0.20, -0.55, -0.25), mats["topsoil"], pit_plug, bevel=0.01)

    # Pit floor dark soil
    add_box("Pit_Floor", (1.52, 1.02, 0.06), (-0.20, -0.55, -0.52), mats["pit_dark"], root, bevel=0.005)

    # Rising glossy blue water inside the rectangular pit (created at full-filled Z=-0.26, top at -0.04)
    water = add_box("Pit_Water", (1.48, 0.98, 0.44), (-0.20, -0.55, -0.26), mats["water"], root, bevel=0.012)

    # Growing dirt mound on the right side of the pit
    mound = bpy.data.objects.new("DirtMound", None)
    bpy.context.scene.collection.objects.link(mound)
    mound.parent = root
    mound.location = (1.10, -0.52, 0.07)
    add_sphere("Mound_Main", 0.34, (0, 0, 0.02), mats["topsoil"], mound, scale=(1.15, 0.95, 0.58))
    add_sphere("Mound_Sub1", 0.22, (0.18, 0.12, -0.01), mats["clay"], mound, scale=(1.1, 0.9, 0.55))
    add_sphere("Mound_Sub2", 0.18, (-0.16, -0.10, -0.02), mats["topsoil"], mound, scale=(1.0, 1.0, 0.50))

    # Flying dirt clods during digging
    clods = []
    for i in range(6):
        c = add_sphere(f"Clod_{i}", 0.045 + (i % 2) * 0.015, (0, 0, -2.0), mats["topsoil"], root, segs=10)
        clods.append(c)

    # Coiled green garden hose sitting behind mascot
    hose_coil = bpy.data.objects.new("HoseCoil", None)
    bpy.context.scene.collection.objects.link(hose_coil)
    hose_coil.parent = root
    hose_coil.location = (-0.55, 0.45, 0.11)
    for r in (0.28, 0.21, 0.14):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r, minor_radius=0.032, major_segments=28, minor_segments=12, location=(0, 0, 0)
        )
        t_obj = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        t_obj.data.materials.append(mats["hose_green"])
        t_obj.parent = hose_coil

    # Arching blue water stream droplets from nozzle into the pit
    stream_drops = []
    for i in range(14):
        d = add_sphere(f"Stream_{i}", 0.038, (0, 0, -2.0), mats["water_bright"], root, scale=(1.0, 1.35, 1.0), segs=12)
        stream_drops.append(d)

    # Shovel on ground (shown resting beside dirt mound after digging finishes)
    shovel_ground = bpy.data.objects.new("ShovelGround", None)
    bpy.context.scene.collection.objects.link(shovel_ground)
    shovel_ground.parent = root
    shovel_ground.location = (1.02, -0.95, 0.11)
    shovel_ground.rotation_euler = Euler((0.0, 1.52, -0.55), "XYZ")
    add_cyl("SG_Handle", 0.022, 0.72, (0, 0, 0.36), mats["wood"], shovel_ground)
    add_box("SG_Blade", (0.16, 0.025, 0.22), (0, 0, -0.05), mats["rebar"], shovel_ground, bevel=0.008)

    return {
        "root": root,
        "pit_plug": pit_plug,
        "water": water,
        "mound": mound,
        "clods": clods,
        "stream_drops": stream_drops,
        "shovel_ground": shovel_ground,
    }


def build_mascot_scene1(mats):
    mroot = bpy.data.objects.new("HOWBOXLAB_Mascot", None)
    bpy.context.scene.collection.objects.link(mroot)
    mroot.location = (0.18, 0.42, 0.08)
    mroot.rotation_euler = Euler((0, 0, -0.18), "XYZ")

    for side, sx in [("L", -0.10), ("R", 0.10)]:
        add_box(f"Shoe_{side}", (0.14, 0.22, 0.10), (sx, -0.03, 0.05), mats["leather"], mroot, bevel=0.035)
        add_cyl(f"Leg_{side}", 0.078, 0.44, (sx, 0.0, 0.30), mats["olive"], mroot)

    torso = bpy.data.objects.new("Mascot_Torso", None)
    bpy.context.scene.collection.objects.link(torso)
    torso.parent = mroot
    torso.location = (0, 0, 0.52)

    add_box("Torso_Cream", (0.38, 0.24, 0.44), (0, 0, 0.22), mats["cream_tee"], torso, bevel=0.07)
    add_box("Overalls_Lower", (0.40, 0.26, 0.26), (0, 0, 0.12), mats["olive"], torso, bevel=0.06)
    add_box("Overalls_Bib", (0.24, 0.27, 0.22), (0, -0.01, 0.31), mats["olive"], torso, bevel=0.03)
    for sx in (-0.09, 0.09):
        add_box(f"Strap_{sx}", (0.045, 0.27, 0.20), (sx, 0, 0.38), mats["olive"], torso, bevel=0.01)
        add_sphere(f"Btn_{sx}", 0.018, (sx, -0.142, 0.36), mats["mustard_gloss"], torso, segs=12)

    # Satchel + HOWBOXLAB badge
    add_box("Satchel_Strap", (0.038, 0.285, 0.45), (0.02, 0.0, 0.20), mats["leather"], torso, bevel=0.012, rot=(0, 0.72, 0))
    add_box("Satchel_Bag", (0.24, 0.13, 0.21), (0.22, -0.05, 0.06), mats["leather"], torso, bevel=0.03, rot=(0, 0, -0.28))
    add_box("Satchel_Badge", (0.145, 0.014, 0.046), (0.22, -0.118, 0.07), mats["cream_tee"], torso, bevel=0.004, rot=(0, 0, -0.28))
    bpy.ops.object.text_add(location=(0.22, -0.128, 0.064), rotation=(math.pi / 2, 0, -0.28))
    txt = bpy.context.active_object
    txt.data.body = "HOWBOXLAB"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 0.024
    txt.data.extrude = 0.002
    txt.data.materials.append(mats["leather"])
    txt.parent = torso

    # Left arm (mathematically connected shoulder -> elbow -> hand via add_limb, zero gaps!)
    arm_l = bpy.data.objects.new("Arm_L_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_l)
    arm_l.parent = torso
    arm_l.location = (-0.20, 0.0, 0.37)
    p0_l, p1_l, p2_l = (0.0, 0.0, 0.0), (-0.08, -0.06, -0.10), (-0.17, -0.19, -0.23)
    add_sphere("Shoulder_L", 0.072, p0_l, mats["cream_tee"], arm_l)
    add_limb("Sleeve_L", p0_l, p1_l, 0.068, mats["cream_tee"], arm_l)
    add_sphere("Elbow_L", 0.056, p1_l, mats["skin"], arm_l)
    add_limb("Forearm_L", p1_l, p2_l, 0.054, mats["skin"], arm_l)
    add_sphere("Hand_L", 0.062, p2_l, mats["skin"], arm_l)

    # Shovel held right in Hand_L
    shovel_hand = bpy.data.objects.new("ShovelHand", None)
    bpy.context.scene.collection.objects.link(shovel_hand)
    shovel_hand.parent = arm_l
    shovel_hand.location = p2_l
    shovel_hand.rotation_euler = Euler((0.45, 0.1, 0), "XYZ")
    add_cyl("SH_Handle", 0.022, 0.78, (0, 0, 0.02), mats["wood"], shovel_hand)
    add_box("SH_Blade", (0.17, 0.025, 0.23), (0, 0, -0.42), mats["rebar"], shovel_hand, bevel=0.008)

    # Hose nozzle held right in Hand_L
    nozzle = bpy.data.objects.new("HoseNozzle", None)
    bpy.context.scene.collection.objects.link(nozzle)
    nozzle.parent = arm_l
    nozzle.location = p2_l
    nozzle.rotation_euler = Euler((1.15, 0.0, 0.0), "XYZ")
    add_cyl("Nozzle_Pipe", 0.036, 0.24, (0, 0, -0.02), mats["hose_green"], nozzle)
    nozzle_tip = add_cyl("Nozzle_Tip", 0.044, 0.07, (0, 0, -0.14), mats["mustard_gloss"], nozzle)

    # Right arm (mathematically connected shoulder -> elbow -> hand via add_limb, zero gaps!)
    arm_r = bpy.data.objects.new("Arm_R_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (0.20, 0.0, 0.37)
    p0_r, p1_r, p2_r = (0.0, 0.0, 0.0), (0.09, -0.02, -0.11), (0.18, -0.06, -0.26)
    add_sphere("Shoulder_R", 0.072, p0_r, mats["cream_tee"], arm_r)
    add_limb("Sleeve_R", p0_r, p1_r, 0.068, mats["cream_tee"], arm_r)
    add_sphere("Elbow_R", 0.056, p1_r, mats["skin"], arm_r)
    add_limb("Forearm_R", p1_r, p2_r, 0.054, mats["skin"], arm_r)
    add_sphere("Hand_R", 0.060, p2_r, mats["skin"], arm_r)

    # Head
    head = bpy.data.objects.new("Mascot_Head", None)
    bpy.context.scene.collection.objects.link(head)
    head.parent = torso
    head.location = (0, 0, 0.49)
    add_cyl("Neck", 0.075, 0.10, (0, 0, 0.02), mats["skin"], head)
    add_sphere("Head_Vinyl", 0.24, (0, 0, 0.22), mats["skin"], head, scale=(1.0, 0.96, 1.02))
    for sx in (-0.075, 0.075):
        add_sphere(f"Eye_{sx}", 0.026, (sx, -0.215, 0.22), mats["eye_black"], head, segs=16)
        add_sphere(f"Catch_{sx}", 0.008, (sx + 0.009, -0.238, 0.231), mats["plaster"], head, segs=10)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.052, minor_radius=0.009, major_segments=20, minor_segments=10,
        location=(0, -0.218, 0.155), rotation=(math.pi / 2 - 0.15, 0, 0)
    )
    smile = bpy.context.active_object
    smile.scale = (1.0, 0.6, 0.7)
    smile.data.materials.append(mats["hair_brown"])
    smile.parent = head

    add_sphere("Hair_Base", 0.248, (0, 0.02, 0.26), mats["hair_brown"], head, scale=(1.01, 0.98, 0.92))
    for i, bx in enumerate((-0.11, -0.04, 0.04, 0.11)):
        add_sphere(f"Bang_{i}", 0.055, (bx, -0.20, 0.32), mats["hair_brown"], head, scale=(0.8, 0.5, 1.1))
    add_sphere("Beanie_Dome", 0.258, (0, 0.01, 0.34), mats["mustard_matte"], head, scale=(1.02, 1.0, 0.85))
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.235, minor_radius=0.058, major_segments=32, minor_segments=16,
        location=(0, 0.0, 0.33), rotation=(0.08, 0, 0)
    )
    cuff = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    cuff.data.materials.append(mats["mustard_matte"])
    cuff.parent = head

    return {
        "root": mroot, "torso": torso, "head": head,
        "arm_l": arm_l, "arm_r": arm_r,
        "shovel_hand": shovel_hand, "nozzle": nozzle, "nozzle_tip": nozzle_tip,
    }


def setup_eevee_studio(width):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 24
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True

    sc.render.resolution_x = width
    sc.render.resolution_y = int(round(width * 16 / 9))
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass

    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*srgb_to_linear("#FFF6E8"), 1.0)
    bg.inputs["Strength"].default_value = 0.72

    def add_area(name, loc, target, energy, size, color="#FFF8EE"):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = srgb_to_linear(color)
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("Key_Light", (4.8, -5.5, 6.6), (0.0, -0.2, -0.2), energy=950, size=4.0, color="#FFF4E2")
    add_area("Fill_Light", (-5.2, -3.5, 3.8), (0.0, -0.2, -0.2), energy=320, size=5.0, color="#EEF4FF")
    add_area("Rim_Light", (-1.5, 5.2, 4.5), (0.0, 0.2, 0.3), energy=260, size=3.2, color="#FFEED6")

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 54.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def apply_frame(t, cam, yard, mascot):
    u = t / DURATION

    # Smooth miniature camera arc: gentle push-in toward the digging & water-filling pit
    az = 0.44 - 0.16 * smoothstep(0.0, 1.0, u)
    push = smoothstep(0.18, 0.88, u)
    dist = 9.4 - 1.35 * push
    elev = 0.48 - 0.07 * push
    target = Vector((0.02, -0.15 - 0.10 * push, -0.05))
    eye = target + Vector((
        dist * math.cos(elev) * math.sin(az),
        -dist * math.cos(elev) * math.cos(az),
        dist * math.sin(elev),
    ))
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()

    # Beat phases synced to Rami VO:
    # 0.00 - 1.95s: "Suppose you want a backyard pool." (Curious idle)
    # 1.95 - 3.50s: "So you grab a shovel, dig a big rectangular hole..." (Digging!)
    # 3.50 - 5.50s: "...and fill it with water." (Water hose filling!)
    dig_p = smoothstep(2.05, 3.35, t)
    fill_p = smoothstep(3.55, 5.25, t)

    # Pit plug sinks away as mascot digs (exposing the dark dirt hole)
    yard["pit_plug"].location.z = -0.62 * dig_p
    yard["pit_plug"].scale = (1.0, 1.0, max(0.01, 1.0 - dig_p * 0.98))

    # Dirt mound grows cleanly as pit is excavated
    ms = 0.01 + 0.99 * dig_p
    yard["mound"].scale = (ms, ms, ms)

    # Water rises cleanly inside pit during fill phase (relative to initial Z=-0.26: offset -0.48 -> 0.0)
    if fill_p > 0.01:
        yard["water"].scale = (1.0, 1.0, 1.0)
        yard["water"].location.z = -0.48 * (1.0 - fill_p)
    else:
        yard["water"].scale = (0.0, 0.0, 0.0)

    # Mascot tools visibility via scale (100% deterministic in EEVEE!)
    is_dig = 1.90 <= t < 3.50
    is_fill = t >= 3.50
    mascot["shovel_hand"].scale = (1, 1, 1) if is_dig else (0, 0, 0)
    mascot["nozzle"].scale = (1, 1, 1) if is_fill else (0, 0, 0)
    yard["shovel_ground"].scale = (1, 1, 1) if is_fill else (0, 0, 0)

    # Mascot body & arm animation
    if is_dig:
        # Two crisp shovel swings between 1.95s and 3.45s
        swing = math.sin((t - 1.95) * math.pi * 2.65)
        mascot["torso"].location.z = 0.52 - 0.03 * max(0, swing)
        mascot["torso"].rotation_euler = Euler((0.16 + 0.14 * max(0, swing), 0, 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((-0.35 + 0.65 * swing, 0, 0.15 * swing), "XYZ")
        mascot["head"].rotation_euler = Euler((0.28 + 0.08 * swing, 0, 0), "XYZ")
    elif is_fill:
        # Proudly holding hose aimed into the pit, gently bobbing
        mascot["torso"].location.z = 0.52 + 0.012 * math.sin(t * 4.0)
        mascot["torso"].rotation_euler = Euler((0.06, 0, 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((0.22 + 0.05 * math.sin(t * 5.0), 0, 0.10 * math.sin(t * 3.0)), "XYZ")
        mascot["head"].rotation_euler = Euler((0.22 + 0.05 * math.sin(t * 2.8), 0, -0.05), "XYZ")
    else:
        # Curious idle looking down at the empty grass
        mascot["torso"].location.z = 0.52 + 0.012 * math.sin(t * 3.0)
        mascot["torso"].rotation_euler = Euler((0.04, 0, 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((0.05 * math.sin(t * 2.2), 0, 0), "XYZ")
        mascot["head"].rotation_euler = Euler((0.20 + 0.05 * math.sin(t * 2.0), 0, 0.10 * math.sin(t * 1.6)), "XYZ")

    # Flying dirt clods arcing from pit -> dirt mound during digging
    for i, c in enumerate(yard["clods"]):
        if is_dig:
            p = ((t - 1.95) * 1.45 + i / len(yard["clods"])) % 1.0
            cx = -0.15 + p * 1.22
            cy = -0.55 + 0.12 * math.sin(i * 2.1)
            cz = -0.10 + math.sin(p * math.pi) * 0.62
            c.location = (cx, cy, cz)
            s = math.sin(p * math.pi)
            c.scale = (s, s, s)
        else:
            c.location = (0, 0, -2.5)
            c.scale = (0, 0, 0)

    # Arching blue water stream directly from exact world position of mascot's yellow nozzle tip into the pit!
    bpy.context.view_layer.update()
    start_pt = mascot["nozzle_tip"].matrix_world.translation.copy()
    end_pt = Vector((-0.24, -0.55, -0.45 + 0.40 * fill_p))
    for i, d in enumerate(yard["stream_drops"]):
        if is_fill:
            p = ((t - 3.50) * 2.4 + i / len(yard["stream_drops"])) % 1.0
            pos = start_pt.lerp(end_pt, p)
            pos.z += math.sin(p * math.pi) * 0.22
            d.location = pos
            d.scale = (1.0, 1.35, 1.0)
        else:
            d.location = (0, 0, -2.5)
            d.scale = (0, 0, 0)


def main():
    out_dir, width, times = parse_args()
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "topsoil": make_mat("Topsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45),
        "pit_dark": make_mat("PitDark", "#432B1A", rough=0.92, bump_scale=22.0, bump_strength=0.50),
        "clay": make_mat("Clay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35),
        "sand": make_mat("Sand", "#CCA270", rough=0.88, bump_scale=22.0, bump_strength=0.35),
        "gravel": make_mat("Gravel", "#A18C72", rough=0.90, bump_scale=40.0, bump_strength=0.55),
        "grass": make_mat("Grass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55),
        "water": make_mat("Water", "#38C8E8", rough=0.08, coat=0.95, bump_scale=8.0, bump_strength=0.12),
        "water_bright": make_mat("WaterBright", "#6CE3FA", rough=0.06, coat=1.0),
        "hose_green": make_mat("HoseGreen", "#3D9A4B", rough=0.34, coat=0.30),
        "wood": make_mat("Wood", "#A67648", rough=0.65),
        "rebar": make_mat("Metal", "#4F555C", rough=0.35, metal=0.80),
        "plaster": make_mat("White", "#F7F8F9", rough=0.20),
        "olive": make_mat("Olive_Overalls", "#556B45", rough=0.54),
        "cream_tee": make_mat("Cream_Tee", "#EFE6D5", rough=0.58),
        "mustard_matte": make_mat("Mustard_Beanie", "#E5AA2B", rough=0.65, bump_scale=32.0, bump_strength=0.18),
        "mustard_gloss": make_mat("Mustard_Gloss", "#F5BE32", rough=0.18, coat=0.55),
        "leather": make_mat("Leather_Satchel", "#7A4B2A", rough=0.50, bump_scale=16.0, bump_strength=0.12),
        "skin": make_mat("Vinyl_Skin", "#EEBF97", rough=0.36),
        "hair_brown": make_mat("Hair_Brown", "#5A3820", rough=0.45),
        "eye_black": make_mat("Eye_Black", "#141414", rough=0.06, coat=0.95),
    }

    yard = build_yard_diorama(mats)
    mascot = build_mascot_scene1(mats)
    cam = setup_eevee_studio(width)

    frames = (
        sorted({max(1, min(TOTAL_FRAMES, round(t * FPS) + 1)) for t in times})
        if times
        else list(range(1, TOTAL_FRAMES + 1))
    )

    sc = bpy.context.scene
    for f in frames:
        out_path = os.path.join(out_dir, f"{f:04d}.png")
        if os.path.exists(out_path) and not times:
            continue
        t = (f - 1) / FPS
        apply_frame(t, cam, yard, mascot)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
