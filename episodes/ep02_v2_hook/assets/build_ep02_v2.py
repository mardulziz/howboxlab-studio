"""HOWBOXLAB Episode 2 — Full 60.0s Multi-Angle 3D Animation in Blender 5.0.1 EEVEE.
'Drilling 300 Feet Through Solid Bedrock for Clean Water'
(Why You Can't Just Dig a Shallow Backyard Well)

Synced frame-accurately to Rami's real 59.93s VO (`episodes/ep02/audio/vo_ep02_final.wav`, 1440 frames @ 24 fps):
  Scene 1 ( 0.00 -  6.65s): Aerial Establishing Push-In from world-scale Homestead Diorama -> backyard mascot digs 20ft pit
  Scene 2 ( 6.65 - 14.95s): Tight Close-Up Cutaway — neighbor's septic tank & lawn fertilizer leach into shallow pit; mascot plugs nose
  Scene 3 (14.95 - 21.10s): Tight Underground Impact — shaft hits Solid Granite Bedrock; shovel slams, sparks fly & bends in half
  Scene 4 (21.10 - 29.25s): Hero Wide Truck-Mounted Rotary Drill Rig Reveal -> Vertical Tracking Descent on 3-cone Tri-Cone Bit
  Scene 5 (29.25 - 36.95s): Tight Shaft Cutaway — glowing 300ft Deep Aquifer opens, but loose upper walls collapse & leak dirty runoff
  Scene 6 (36.95 - 43.70s): Mechanical Assembly Close-Up — Sealed Steel Casing slides in, Cement Grout seals annulus, Slotted Screen locks
  Scene 7 (43.70 - 49.40s): Vertical Cutaway (Physics Bottleneck) — Surface Suction Pump sputters & stalls at 25 FT physics limit
  Scene 8 (49.40 - 54.85s): Macro Submersible Pump Cutaway — stainless multi-stage pump in aquifer pushes pressurized cyan flow upward
  Scene 9 (54.85 - 60.00s): Hero Pull-Back Finale — smiling mascot fills glass at brass yard tap above full 300ft natural stone filter

Usage:
  blender -b -P build_ep02.py -- <out_dir> <width> <start_frame> <end_frame>
  blender -b -P build_ep02.py -- --tracking <tracking_json_path>
  blender -b -P build_ep02.py -- --stills <out_dir> <width> <t1> <t2> ...
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

FPS = 24
DURATION = 60.0
TOTAL_FRAMES = int(round(FPS * DURATION))  # 1440 frames

CANVAS_W, CANVAS_H = 1080, 1920
DW, DH = float(CANVAS_W), float(CANVAS_H)
DX, DY = 0.0, 0.0


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, k):
    return a + (b - a) * k


def make_mat(name, hex_color, rough=0.45, metal=0.0, coat=0.0, bump_scale=0.0, bump_strength=0.0,
             emission_hex=None, emission_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hex_color), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_hex and emission_strength > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*srgb_to_linear(emission_hex), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.99 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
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


def add_cyl(name, r, depth, loc, mat, parent=None, segs=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_cone(name, r1, r2, depth, loc, mat, parent=None, segs=18, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_sphere(name, r, loc, mat, parent=None, segs=24, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=max(12, segs // 2), radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_torus(name, maj_r, min_r, loc, mat, parent=None, rot=(0, 0, 0), maj_seg=28, min_seg=14):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj_r, minor_radius=min_r, major_segments=maj_seg,
                                     minor_segments=min_seg, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_limb(name, p0, p1, r, mat, parent=None, segs=14):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    L = dv.length
    if L < 1e-5:
        return None
    mid = (v0 + v1) * 0.5
    rot = dv.to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, r, L, mid, mat, parent=parent, segs=segs, rot=rot)


def set_vis(obj, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    for ch in obj.children:
        set_vis(ch, visible)


# =====================================================================
# BUILD WORLD-SCALE HOMESTEAD DIORAMA + DEEP GEOLOGICAL CUTAWAY
# =====================================================================
# Coordinate convention:
#   Surface grass top: Z = 0.0
#   Well center axis:  X = 0.0, Y = 0.0 (cutaway front plane at Y = -0.02 so front half opens cleanly!)
#   Strata Z ranges:
#     Grass:    +0.00 .. -0.10
#     Topsoil:  -0.10 .. -0.55
#     Clay:     -0.55 .. -1.15
#     Sand:     -1.15 .. -1.75
#     Gravel:   -1.75 .. -2.20
#     Bedrock:  -2.20 .. -3.85  (Solid Granite!)
#     Aquifer:  -3.85 .. -4.75  (Glowing Cyan Deep Aquifer!)
def build_world(mats):
    root = bpy.data.objects.new("Ep02_World", None)
    bpy.context.scene.collection.objects.link(root)

    # Back half of geological block (Y: 0.0 .. +4.6, X: -4.2 .. +4.2) — ALWAYS visible as crisp cutaway wall!
    strata_defs = [
        ("Grass_Back",   -0.05, 0.10, mats["grass"]),
        ("Topsoil_Back", -0.325, 0.45, mats["topsoil"]),
        ("Clay_Back",    -0.85, 0.60, mats["clay"]),
        ("Sand_Back",    -1.45, 0.60, mats["sand"]),
        ("Gravel_Back",  -1.975, 0.45, mats["gravel"]),
        ("Bedrock_Back", -3.025, 1.65, mats["bedrock"]),
        ("Aquifer_Back", -4.30, 0.90, mats["aquifer"]),
    ]
    for nm, zc, hz, mat in strata_defs:
        add_box(nm, (8.4, 4.6, hz), (0.0, 2.30, zc), mat, root)

    # Front half of diorama block (Y: -3.8 .. 0.0) — visible during Aerial Establishing Shot (Scene 1),
    # then slides/hides cleanly for full-bleed underground cutaway (Scenes 2-9)!
    front_cover = bpy.data.objects.new("FrontEarthCover", None)
    bpy.context.scene.collection.objects.link(front_cover)
    front_cover.parent = root
    for nm, zc, hz, mat in strata_defs:
        add_box(nm.replace("Back", "Front"), (8.4, 3.8, hz), (0.0, -1.90, zc), mat, front_cover)

    # Street strip along front edge of world diorama
    add_box("Neighborhood_Road", (8.4, 1.15, 0.04), (0.0, -3.15, 0.02), mats["road"], front_cover)
    for sx in (-2.8, -1.4, 0.0, 1.4, 2.8):
        add_box(f"RoadDash_{sx}", (0.55, 0.08, 0.045), (sx, -3.15, 0.025), mats["mustard_gloss"], front_cover)

    # Main Suburban House (back-right on yard)
    house = bpy.data.objects.new("MainHouse", None)
    bpy.context.scene.collection.objects.link(house)
    house.parent = root
    house.location = (2.15, 2.35, 0.0)
    add_box("House_Body", (2.1, 1.7, 1.35), (0, 0, 0.675), mats["house_wall"], house, bevel=0.04)
    add_box("House_Roof_L", (2.35, 1.12, 0.14), (0, -0.45, 1.62), mats["house_roof"], house, bevel=0.03, rot=(0.56, 0, 0))
    add_box("House_Roof_R", (2.35, 1.12, 0.14), (0, 0.45, 1.62), mats["house_roof"], house, bevel=0.03, rot=(-0.56, 0, 0))
    add_box("House_Gable", (2.08, 1.25, 0.65), (0, 0, 1.35), mats["house_wall"], house, rot=(0, 0, 0))
    add_box("House_Chimney", (0.28, 0.28, 0.72), (0.65, 0.28, 1.88), mats["house_roof"], house, bevel=0.02)
    add_box("House_Door", (0.36, 0.06, 0.68), (-0.52, -0.86, 0.34), mats["leather"], house, bevel=0.015)
    for wx in (0.12, 0.65):
        add_box(f"House_Win_{wx}", (0.34, 0.06, 0.34), (wx, -0.86, 0.72), mats["window_glass"], house, bevel=0.01)

    # Neighbor's House (back-left across fence!)
    nhouse = bpy.data.objects.new("NeighborHouse", None)
    bpy.context.scene.collection.objects.link(nhouse)
    nhouse.parent = root
    nhouse.location = (-2.65, 2.55, 0.0)
    add_box("NHouse_Body", (1.85, 1.55, 1.20), (0, 0, 0.60), mats["cream_tee"], nhouse, bevel=0.04)
    add_box("NHouse_Roof_L", (2.05, 1.02, 0.12), (0, -0.40, 1.44), mats["neighbor_roof"], nhouse, bevel=0.03, rot=(0.54, 0, 0))
    add_box("NHouse_Roof_R", (2.05, 1.02, 0.12), (0, 0.40, 1.44), mats["neighbor_roof"], nhouse, bevel=0.03, rot=(-0.54, 0, 0))
    for wx in (-0.38, 0.38):
        add_box(f"NHouse_Win_{wx}", (0.30, 0.06, 0.30), (wx, -0.78, 0.64), mats["window_glass"], nhouse, bevel=0.01)

    # White Picket Fence separating neighbor's yard (X = -1.20)
    fence = bpy.data.objects.new("PicketFence", None)
    bpy.context.scene.collection.objects.link(fence)
    fence.parent = root
    for fy in [0.15, 0.55, 0.95, 1.35, 1.75, 2.15, 2.55]:
        add_box(f"Picket_{fy}", (0.05, 0.10, 0.52), (-1.25, fy, 0.26), mats["pvc_white"], fence, bevel=0.01)
    add_box("FenceRail_Top", (0.04, 2.50, 0.05), (-1.25, 1.35, 0.42), mats["pvc_white"], fence)
    add_box("FenceRail_Bot", (0.04, 2.50, 0.05), (-1.25, 1.35, 0.16), mats["pvc_white"], fence)

    # Stylized Trees around the homestead
    for tx, ty, ts in [(-3.3, 0.65, 1.05), (3.45, 0.55, 1.12), (0.35, 3.25, 0.92), (-1.35, 3.45, 0.85)]:
        tgrp = bpy.data.objects.new(f"Tree_{tx}_{ty}", None)
        bpy.context.scene.collection.objects.link(tgrp)
        tgrp.parent = root
        tgrp.location = (tx, ty, 0.0)
        add_cyl("Trunk", 0.10 * ts, 0.65 * ts, (0, 0, 0.32 * ts), mats["leather"], tgrp, segs=12)
        add_sphere("Canopy1", 0.42 * ts, (0, 0, 0.85 * ts), mats["grass_dark"], tgrp, segs=16)
        add_sphere("Canopy2", 0.32 * ts, (0.14 * ts, -0.08 * ts, 1.08 * ts), mats["grass"], tgrp, segs=14)

    # --- NEIGHBOR'S BURIED SEPTIC TANK & CUTAWAY LEACH PIPE (Scene 2!) ---
    septic = bpy.data.objects.new("SepticSystem", None)
    bpy.context.scene.collection.objects.link(septic)
    septic.parent = root
    add_box("Septic_Shell", (1.25, 0.36, 0.72), (-1.85, -0.04, -0.78), mats["concrete"], septic, bevel=0.04)
    # Septic liquid bottom at Z = -1.10, height 0.44 -> top at -0.66; slowly drains as flow enters pit!
    septic_liquid = add_box("Septic_Liquid", (1.06, 0.08, 0.44), (-1.85, -0.23, -0.88), mats["toxic_green"], septic)
    # Open-front cutaway dark pipe channel so green flow visibly travels STRICTLY INSIDE the pipe!
    add_box("Septic_Pipe_Back", (0.86, 0.04, 0.16), (-0.84, -0.04, -0.68), mats["dark_metal"], septic)
    add_box("Septic_Pipe_Top",  (0.86, 0.14, 0.034), (-0.84, -0.10, -0.595), mats["dark_metal"], septic)
    add_box("Septic_Pipe_Bot",  (0.86, 0.14, 0.034), (-0.84, -0.10, -0.765), mats["dark_metal"], septic)
    # Animated toxic flow droplets traveling strictly INSIDE the pipe then pouring into pit
    toxic_drops = []
    for i in range(8):
        d_obj = add_sphere(f"ToxicDrop_{i}", 0.046, (-1.15, -0.10, -0.68), mats["toxic_green"], septic, segs=12)
        toxic_drops.append(d_obj)

    # --- SHALLOW 20FT WELL (Scenes 1-2): Clean Blue Water + Classic Wooden Pulley & Bucket + Rain/Runoff! ---
    shallow_pit = bpy.data.objects.new("ShallowPit", None)
    bpy.context.scene.collection.objects.link(shallow_pit)
    shallow_pit.parent = root
    pit_recess = add_box("Pit_Recess", (0.94, 0.56, 0.96), (0.0, 0.24, -0.465), mats["pit_dark"], shallow_pit)
    # Clean blue well water (Scenes 1A-1B) vs murky toxic water (Scenes 2A-2B)
    shallow_water_clean = add_box("ShallowWaterClean", (0.88, 0.44, 0.36), (0.0, 0.14, -0.76), mats["water_bright"], shallow_pit)
    shallow_water = add_box("ShallowWater", (0.88, 0.44, 0.36), (0.0, 0.14, -0.76), mats["toxic_green"], shallow_pit)

    # Classic Miniature Wooden Well Pulley Frame + Rope + Water Bucket (Scenes 1A: 0.00-3.85s!)
    well_pulley = bpy.data.objects.new("WellPulleyRig", None)
    bpy.context.scene.collection.objects.link(well_pulley)
    well_pulley.parent = shallow_pit
    for px in (-0.54, 0.54):
        add_box(f"WellPost_{px}", (0.08, 0.08, 1.15), (px, 0.18, 0.575), mats["wood"], well_pulley, bevel=0.015)
    add_box("WellBeam", (1.28, 0.09, 0.09), (0.0, 0.18, 1.15), mats["wood"], well_pulley, bevel=0.015)
    pulley_wheel = add_cyl("PulleyWheel", 0.12, 0.06, (0.0, 0.12, 1.04), mats["dark_metal"], well_pulley, segs=18, rot=(math.pi / 2, 0, 0))
    add_cyl("PulleyCrank", 0.022, 0.28, (0.64, 0.18, 0.96), mats["dark_metal"], well_pulley, segs=10, rot=(0, math.pi / 2, 0))
    well_rope = add_cyl("WellRope", 0.016, 1.40, (0.0, 0.12, 0.35), mats["sand"], well_pulley, segs=10)
    well_bucket = bpy.data.objects.new("WellBucket", None)
    bpy.context.scene.collection.objects.link(well_bucket)
    well_bucket.parent = well_pulley
    well_bucket.location = (0.0, 0.12, -0.45)
    add_cyl("Bucket_Body", 0.13, 0.24, (0, 0, 0), mats["wood"], well_bucket, segs=18)
    add_cyl("Bucket_Water", 0.115, 0.04, (0, 0, 0.11), mats["water_bright"], well_bucket, segs=18)
    add_torus("Bucket_Rim", 0.132, 0.014, (0, 0, 0.11), mats["dark_metal"], well_bucket, maj_seg=18, min_seg=8)

    # Dedicated Brief Exposure Highlight Light for the Shallow Hole (Mark #5: 0.75-2.20s!)
    hl_data = bpy.data.lights.new("PitHighlightLight", "POINT")
    hl_data.energy = 0.0
    hl_data.color = srgb_to_linear("#D8F8FF")
    hl_data.shadow_soft_size = 0.45
    pit_hl_light = bpy.data.objects.new("PitHighlightLight", hl_data)
    bpy.context.scene.collection.objects.link(pit_hl_light)
    pit_hl_light.location = (0.0, -0.75, -0.35)

    # --- SCENE 2A: RAIN CLOUDS + RAIN STREAKS + LAWN FERTILIZER & ROAD RUNOFF (6.45-10.85s!) ---
    rain_grp = bpy.data.objects.new("RainAndRunoff_Sc2A", None)
    bpy.context.scene.collection.objects.link(rain_grp)
    rain_grp.parent = root
    # Stylized dark rain cloud cluster above the yard
    for cx_c, cz_c, cr in [(-0.85, 2.05, 0.42), (-0.30, 2.18, 0.50), (0.35, 2.12, 0.46), (0.85, 2.02, 0.36)]:
        add_sphere(f"RainCloud_{cx_c}", cr, (cx_c, 0.35, cz_c), mats["bedrock_light"], rain_grp, segs=16, scale=(1.15, 0.75, 0.72))
    rain_drops = []
    for i in range(18):
        rd = add_cyl(f"RainStreak_{i}", 0.015, 0.22, (-1.1 + 0.13 * i, -0.05, 1.5), mats["water_bright"], rain_grp, segs=8)
        rain_drops.append(rd)
    runoff_drops = []
    for i in range(12):
        # Half green fertilizer pellets, half dark grey road runoff drops leaching through topsoil into pit!
        mat_r = mats["toxic_green"] if i % 2 == 0 else mats["road"]
        rf = add_sphere(f"RunoffDrop_{i}", 0.045, (-0.55 + 0.10 * i, -0.08, -0.15), mat_r, rain_grp, segs=10)
        runoff_drops.append(rf)

    # --- DEEP HAND-DUG SHAFT + BENT SHOVEL + SPARKS (Scene 3) ---
    deep_shaft = bpy.data.objects.new("DeepShaft_Sc3", None)
    bpy.context.scene.collection.objects.link(deep_shaft)
    deep_shaft.parent = root
    # Shaft front face at Y = -0.04; BentShovel strictly in front at Y = -0.16 (0.12m clearance = ZERO z-fighting!)
    add_box("Shaft_Wall_Sc3", (0.66, 0.48, 2.24), (0.0, 0.20, -1.10), mats["pit_dark"], deep_shaft)
    for bx, bz, br in [(-0.22, -2.22, 0.18), (0.0, -2.25, 0.22), (0.24, -2.21, 0.17)]:
        add_sphere(f"GraniteLip_{bx}", br, (bx, -0.06, bz), mats["bedrock_light"], deep_shaft, segs=16, scale=(1.2, 0.8, 0.65))
    bent_shovel = bpy.data.objects.new("BentShovel", None)
    bpy.context.scene.collection.objects.link(bent_shovel)
    bent_shovel.parent = deep_shaft
    bent_shovel.location = (0.0, -0.16, -2.18)
    add_cyl("Shovel_LowerHandle", 0.028, 0.65, (0.0, 0.0, 0.55), mats["wood"], bent_shovel, segs=14)
    shovel_upper = bpy.data.objects.new("Shovel_UpperPivot", None)
    bpy.context.scene.collection.objects.link(shovel_upper)
    shovel_upper.parent = bent_shovel
    shovel_upper.location = (0.0, 0.0, 0.86)
    add_cyl("Shovel_UpperHandle", 0.028, 0.65, (0.0, 0.0, 0.32), mats["wood"], shovel_upper, segs=14)
    add_box("Shovel_Grip", (0.14, 0.04, 0.04), (0.0, 0.0, 0.65), mats["red_accent"], shovel_upper, bevel=0.01)
    add_box("Shovel_Blade", (0.24, 0.045, 0.30), (0.0, 0.0, 0.15), mats["steel_bright"], bent_shovel, bevel=0.01)
    sparks = []
    for i in range(10):
        sp = add_box(f"Spark_{i}", (0.03, 0.03, 0.16), (0.0, -0.22, -2.18), mats["spark_glow"], deep_shaft)
        sparks.append(sp)

    # --- REAL TRUCK-MOUNTED ROTARY WELL-DRILLING RIG (Scene 4!) ---
    rig = bpy.data.objects.new("RotaryDrillRig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig.parent = root
    rig.location = (0.0, 0.25, 0.0)  # Drill mast sits directly over X = 0.0!

    # Heavy flatbed chassis (extends from X = -2.35 to +0.55)
    add_box("Rig_Chassis", (2.95, 0.96, 0.22), (-0.90, 0.0, 0.42), mats["dark_metal"], rig, bevel=0.03)
    # 6 Rubber Tires + Chrome Hubs (3 left, 3 right)
    for wx in (-1.95, -1.25, -0.25):
        for wy in (-0.48, 0.48):
            add_cyl(f"Tire_{wx}_{wy}", 0.24, 0.18, (wx, wy, 0.24), mats["tire_black"], rig, segs=20, rot=(math.pi / 2, 0, 0))
            add_cyl(f"Hub_{wx}_{wy}", 0.11, 0.20, (wx, wy, 0.24), mats["steel_bright"], rig, segs=16, rot=(math.pi / 2, 0, 0))
    # 4 Orange Hydraulic Outrigger Stabilizer Jacks planted cleanly UNDER chassis (ZERO coplanar blink!)
    for ox in (-2.28, 0.42):
        for oy in (-0.38, 0.38):
            add_box(f"Outrigger_Leg_{ox}_{oy}", (0.12, 0.12, 0.30), (ox, oy, 0.15), mats["rig_orange"], rig, bevel=0.015)
            add_box(f"Outrigger_Pad_{ox}_{oy}", (0.26, 0.24, 0.05), (ox, oy, 0.025), mats["dark_metal"], rig, bevel=0.01)
    # Detailed Yellow Truck Cab (left side)
    add_box("Rig_Cab", (0.92, 0.94, 0.82), (-1.88, 0.0, 0.94), mats["rig_yellow"], rig, bevel=0.06)
    add_box("Rig_Windshield", (0.20, 0.80, 0.36), (-2.26, 0.0, 1.06), mats["window_glass"], rig, bevel=0.02)
    add_box("Rig_SideWin", (0.45, 0.96, 0.32), (-1.92, 0.0, 1.06), mats["window_glass"], rig, bevel=0.02)
    add_box("Rig_Bumper", (0.14, 0.98, 0.14), (-2.38, 0.0, 0.44), mats["steel_bright"], rig, bevel=0.02)
    # Diesel Air-Compressor Deck (middle)
    add_box("Rig_Compressor", (0.95, 0.84, 0.62), (-0.88, 0.0, 0.84), mats["rig_orange"], rig, bevel=0.04)
    for vz in (0.68, 0.78, 0.88, 0.98):
        add_box(f"Rig_Vent_{vz}", (0.62, 0.88, 0.035), (-0.88, 0.0, vz), mats["dark_metal"], rig)
    # Tall Steel Lattice Derrick Mast centered at X = 0.0!
    mast_h = 2.65
    for mx in (-0.22, 0.22):
        for my in (-0.20, 0.20):
            add_cyl(f"MastRail_{mx}_{my}", 0.032, mast_h, (mx, my, 0.52 + mast_h * 0.5), mats["rig_yellow"], rig, segs=10)
    # X-bracing steel trusses up the derrick mast
    for i in range(6):
        z0 = 0.60 + i * 0.42
        z1 = z0 + 0.42
        add_limb(f"BraceF1_{i}", (-0.22, -0.20, z0), (0.22, -0.20, z1), 0.018, mats["dark_metal"], rig, segs=8)
        add_limb(f"BraceF2_{i}", (0.22, -0.20, z0), (-0.22, -0.20, z1), 0.018, mats["dark_metal"], rig, segs=8)
    # Crown Block Pulley at top of derrick
    add_box("Rig_CrownBlock", (0.54, 0.48, 0.18), (0.0, 0.0, 0.52 + mast_h + 0.06), mats["dark_metal"], rig, bevel=0.03)
    # Red Hydraulic Top-Drive Rotary Head (slides down mast!)
    rotary_head = bpy.data.objects.new("RotaryTopDrive", None)
    bpy.context.scene.collection.objects.link(rotary_head)
    rotary_head.parent = rig
    rotary_head.location = (0.0, 0.0, 2.25)
    add_box("TopDrive_Body", (0.42, 0.42, 0.34), (0, 0, 0), mats["red_accent"], rotary_head, bevel=0.04)
    add_cyl("TopDrive_Gear", 0.14, 0.22, (0, 0, -0.22), mats["steel_bright"], rotary_head, segs=18)
    # Arched compressed-air hose from compressor to mast
    for i in range(8):
        a0 = math.pi * (i / 8.0)
        a1 = math.pi * ((i + 1) / 8.0)
        p0 = (-0.52 + 0.44 * math.cos(math.pi - a0), -0.15, 1.15 + 0.65 * math.sin(a0))
        p1 = (-0.52 + 0.44 * math.cos(math.pi - a1), -0.15, 1.15 + 0.65 * math.sin(a1))
        add_limb(f"AirHose_{i}", p0, p1, 0.032, mats["tire_black"], rig, segs=10)

    # --- DEEP 300FT BOREHOLE + DRILL STRING + 3-CONE TRI-CONE BIT (Scenes 4-5) ---
    bore_300 = bpy.data.objects.new("Borehole_300ft", None)
    bpy.context.scene.collection.objects.link(bore_300)
    bore_300.parent = root
    bore_cut = add_box("Bore_Dark", (0.36, 0.34, 4.35), (0.0, 0.14, -2.175), mats["pit_dark"], bore_300)

    drill_assembly = bpy.data.objects.new("DrillStringAssembly", None)
    bpy.context.scene.collection.objects.link(drill_assembly)
    drill_assembly.parent = root
    drill_assembly.location = (0.0, -0.08, -0.60)
    # Fluted steel drill pipe extending UPWARD from bit (proud of cutaway bore!)
    add_cyl("Drill_Pipe", 0.072, 5.2, (0.0, 0.0, 2.65), mats["steel_bright"], drill_assembly, segs=18)
    # Detailed 3-Cone Rolling Tungsten-Carbide Tri-Cone Bit at Z = 0 of drill_assembly!
    add_cyl("Bit_Collar", 0.135, 0.22, (0.0, 0.0, 0.16), mats["steel_bright"], drill_assembly, segs=18)
    for k in range(3):
        ang = k * (2 * math.pi / 3.0)
        cx_c = 0.105 * math.cos(ang)
        cy_c = 0.105 * math.sin(ang)
        cone_rot = Euler((0.42 * math.sin(ang), -0.42 * math.cos(ang), ang), "XYZ")
        add_cone(f"TriCone_{k}", 0.125, 0.020, 0.28, (cx_c, cy_c, -0.05), mats["red_accent"] if k == 0 else mats["dark_metal"], drill_assembly, segs=14, rot=cone_rot)
        for rz in (-0.01, -0.09):
            tx = cx_c * 1.38
            ty = cy_c * 1.38
            add_sphere(f"Tooth_{k}_{rz}", 0.028, (tx, ty, rz), mats["mustard_gloss"], drill_assembly, segs=8)

    # Crushed rock dust chips blasting upward during drilling
    rock_chips = []
    for i in range(16):
        rc = add_sphere(f"RockChip_{i}", 0.045, (0.14 * (-1 if i % 2 else 1), -0.04, -0.5), mats["bedrock_light"], root, segs=8)
        rock_chips.append(rc)

    # --- WALL COLLAPSE CLODS & LEAK STREAKS (Scene 5) ---
    collapse_grp = bpy.data.objects.new("WallCollapse_Sc5", None)
    bpy.context.scene.collection.objects.link(collapse_grp)
    collapse_grp.parent = root
    collapse_clods = []
    for i in range(14):
        cl = add_sphere(f"CollapseClod_{i}", 0.075, (0.18 * (-1 if i % 2 else 1), -0.03, -0.6 - 0.12 * i), mats["sand"], collapse_grp, segs=10)
        collapse_clods.append(cl)
    collapse_leaks = []
    for i in range(10):
        lk = add_sphere(f"CollapseLeak_{i}", 0.045, (-0.11 if i % 2 else 0.11, -0.05, -0.4 - 0.25 * i), mats["toxic_green"], collapse_grp, segs=8)
        collapse_leaks.append(lk)

    # --- SEALED CASING + CEMENT GROUT SEAL + SLOTTED SCREEN (Scenes 6-9) ---
    well_sys = bpy.data.objects.new("SealedWellSystem", None)
    bpy.context.scene.collection.objects.link(well_sys)
    well_sys.parent = root
    # Grout front at Y = -0.06 (proud of earth Y = 0.00, cleanly behind casing interior Y = -0.09)
    grout_seal = add_box("CementGroutSeal", (0.50, 0.08, 2.45), (0.0, -0.02, -1.30), mats["concrete"], well_sys, bevel=0.02)
    casing_pipe = bpy.data.objects.new("SealedCasingPipe", None)
    bpy.context.scene.collection.objects.link(casing_pipe)
    casing_pipe.parent = well_sys
    # Cutaway steel casing (Z: +0.18 .. -3.82): dark interior half-pipe wall proud of earth/grout so ZERO soil shows inside!
    add_box("Casing_Back",   (0.27, 0.04, 4.00), (0.0, -0.07, -1.82), mats["casing_dark"], casing_pipe)
    add_box("Casing_Wall_L", (0.055, 0.10, 4.00), (-0.145, -0.10, -1.82), mats["pvc_blue"], casing_pipe)
    add_box("Casing_Wall_R", (0.055, 0.10, 4.00), (0.145, -0.10, -1.82), mats["pvc_blue"], casing_pipe)
    # Simplified Slotted Intake Screen inside deep aquifer (Z: -3.82 .. -4.54) — appears strictly on VO cue "and leave a slotted..."
    slotted_screen = bpy.data.objects.new("SlottedScreen", None)
    bpy.context.scene.collection.objects.link(slotted_screen)
    slotted_screen.parent = well_sys
    slotted_screen.location = (0.0, 0.0, -3.82)
    add_box("Screen_Back",   (0.26, 0.04, 0.72), (0.0, -0.07, -0.36), mats["water_bright"], slotted_screen)
    add_box("Screen_Wall_L", (0.055, 0.10, 0.72), (-0.145, -0.10, -0.36), mats["pvc_blue"], slotted_screen)
    add_box("Screen_Wall_R", (0.055, 0.10, 0.72), (0.145, -0.10, -0.36), mats["pvc_blue"], slotted_screen)
    # 4 bold, simplified intake bars (clean & instantly readable)
    for k in range(4):
        sz = -0.13 - k * 0.17
        add_box(f"SlotBar_{k}", (0.28, 0.06, 0.042), (0.0, -0.11, sz), mats["pvc_blue"], slotted_screen)

    # --- SURFACE SUCTION PUMP (FLUSH-CONNECTED) + 25FT VACUUM CAVITATION BARRIER (Scene 7!) ---
    surf_pump_grp = bpy.data.objects.new("SurfacePumpFail_Sc7", None)
    bpy.context.scene.collection.objects.link(surf_pump_grp)
    surf_pump_grp.parent = root
    surf_pump_body = add_box("SurfacePump_Body", (0.58, 0.42, 0.44), (-0.65, -0.10, 0.22), mats["red_accent"], surf_pump_grp, bevel=0.05)
    add_cyl("SurfacePump_Motor", 0.16, 0.26, (-0.98, -0.10, 0.22), mats["dark_metal"], surf_pump_grp, segs=18, rot=(0, math.pi / 2, 0))
    # Flush-connected intake pipe (zero gap into red pump body!)
    add_cyl("Suction_Horiz", 0.048, 0.46, (-0.21, -0.12, 0.28), mats["steel_bright"], surf_pump_grp, segs=14, rot=(0, math.pi / 2, 0))
    add_sphere("Suction_Elbow", 0.062, (0.0, -0.12, 0.28), mats["steel_bright"], surf_pump_grp, segs=14)
    add_cyl("Suction_DropPipe", 0.042, 4.45, (0.0, -0.13, -1.94), mats["dark_metal"], surf_pump_grp, segs=14)
    stalled_water = add_cyl("StalledWaterCol", 0.052, 0.78, (0.0, -0.14, -3.90), mats["water_bright"], surf_pump_grp, segs=14)
    # Glowing red 25 FT physics limit bar + vacuum cavitation bubbles snapping underneath!
    add_box("PhysicsLimit_Bar", (3.2, 0.05, 0.045), (0.0, -0.20, -3.50), mats["red_glow"], surf_pump_grp)
    vac_bubbles = []
    for i in range(6):
        vb = add_sphere(f"VacBubble_{i}", 0.042, (0.0, -0.19, -3.45), mats["pvc_white"], surf_pump_grp, segs=12)
        vac_bubbles.append(vb)
    pump_puffs = []
    for i in range(6):
        pf = add_sphere(f"PumpSteam_{i}", 0.09, (-0.75, -0.10, 0.55), mats["pvc_white"], surf_pump_grp, segs=12)
        pump_puffs.append(pf)

    # --- SUBMERSIBLE PUMP (CUTAWAY SPINNING IMPELLERS!) + PRESSURIZED RISER PIPE + TAP (Scenes 8-9!) ---
    sub_sys = bpy.data.objects.new("SubmersibleSystem", None)
    bpy.context.scene.collection.objects.link(sub_sys)
    sub_sys.parent = root
    sub_pump = bpy.data.objects.new("SubmersiblePump", None)
    bpy.context.scene.collection.objects.link(sub_pump)
    sub_pump.parent = sub_sys
    sub_pump.location = (0.0, -0.13, -4.18)
    # Upper & lower stainless housings with an open cutaway window in the center exposing spinning impellers!
    add_cyl("SubPump_TopCap", 0.092, 0.14, (0, 0, 0.24), mats["steel_bright"], sub_pump, segs=22)
    add_cyl("SubPump_BotMotor", 0.092, 0.20, (0, 0, -0.22), mats["steel_bright"], sub_pump, segs=22)
    add_box("SubPump_CutBack", (0.16, 0.04, 0.32), (0, 0.03, 0.02), mats["dark_metal"], sub_pump)
    # 4 bright golden spinning impeller stages inside the cutaway window!
    sub_impellers = bpy.data.objects.new("SubPump_Impellers", None)
    bpy.context.scene.collection.objects.link(sub_impellers)
    sub_impellers.parent = sub_pump
    for rz in (-0.08, -0.01, 0.06, 0.13):
        add_box(f"ImpellerBladeA_{rz}", (0.15, 0.035, 0.026), (0, -0.02, rz), mats["mustard_gloss"], sub_impellers, bevel=0.005)
        add_box(f"ImpellerBladeB_{rz}", (0.035, 0.15, 0.026), (0, -0.02, rz), mats["mustard_gloss"], sub_impellers, bevel=0.005)
    add_cyl("SubPump_Shaft", 0.020, 0.34, (0, -0.02, 0.02), mats["steel_bright"], sub_impellers, segs=12)
    # Yellow waterproof power cable running up beside riser pipe
    add_cyl("SubPump_Cable", 0.016, 4.35, (0.095, -0.14, -1.95), mats["mustard_gloss"], sub_sys, segs=10)
    # Glowing pressurized central riser pipe (Z: -3.88 .. +0.42)
    add_cyl("Riser_Pipe", 0.044, 4.30, (0.0, -0.13, -1.73), mats["water_bright"], sub_sys, segs=16)
    flow_beads = []
    for i in range(18):
        fb = add_sphere(f"FlowBead_{i}", 0.054, (0.0, -0.18, -3.8 + 0.24 * i), mats["pvc_white"], sub_sys, segs=10)
        flow_beads.append(fb)

    # Surface Pressure Tank + Brass Backyard Tap (Scene 9!)
    tap_grp = bpy.data.objects.new("YardTapSystem", None)
    bpy.context.scene.collection.objects.link(tap_grp)
    tap_grp.parent = sub_sys
    add_cyl("PressureTank", 0.22, 0.62, (-0.42, -0.04, 0.31), mats["pvc_blue"], tap_grp, segs=20)
    add_sphere("PressureTank_Cap", 0.22, (-0.42, -0.04, 0.62), mats["pvc_blue"], tap_grp, segs=18, scale=(1, 1, 0.45))
    add_cyl("Tap_Horiz", 0.035, 0.88, (0.02, -0.10, 0.42), mats["mustard_gloss"], tap_grp, segs=14, rot=(0, math.pi / 2, 0))
    add_cyl("Tap_Spout", 0.030, 0.16, (0.45, -0.10, 0.35), mats["mustard_gloss"], tap_grp, segs=14)
    add_box("Tap_Handle", (0.14, 0.04, 0.04), (0.36, -0.10, 0.50), mats["red_accent"], tap_grp, bevel=0.01)
    tap_stream = add_cyl("Tap_Stream", 0.022, 0.30, (0.45, -0.10, 0.14), mats["water_bright"], tap_grp, segs=12)

    return {
        "root": root, "front_cover": front_cover, "septic": septic, "septic_liquid": septic_liquid, "toxic_drops": toxic_drops,
        "shallow_pit": shallow_pit, "pit_recess": pit_recess, "shallow_water_clean": shallow_water_clean,
        "shallow_water": shallow_water, "well_pulley": well_pulley, "pulley_wheel": pulley_wheel,
        "well_rope": well_rope, "well_bucket": well_bucket, "pit_hl_light": hl_data,
        "rain_grp": rain_grp, "rain_drops": rain_drops, "runoff_drops": runoff_drops,
        "deep_shaft": deep_shaft, "bent_shovel": bent_shovel, "shovel_upper": shovel_upper, "sparks": sparks,
        "rig": rig, "rotary_head": rotary_head, "bore_300": bore_300, "bore_cut": bore_cut,
        "drill_assembly": drill_assembly, "rock_chips": rock_chips,
        "collapse_grp": collapse_grp, "collapse_clods": collapse_clods, "collapse_leaks": collapse_leaks,
        "well_sys": well_sys, "grout_seal": grout_seal, "casing_pipe": casing_pipe, "slotted_screen": slotted_screen,
        "surf_pump_grp": surf_pump_grp, "surf_pump_body": surf_pump_body, "stalled_water": stalled_water,
        "vac_bubbles": vac_bubbles, "pump_puffs": pump_puffs,
        "sub_sys": sub_sys, "sub_pump": sub_pump, "sub_impellers": sub_impellers, "flow_beads": flow_beads,
        "tap_grp": tap_grp, "tap_stream": tap_stream,
    }


# =====================================================================
# BUILD LOCKED PLAYMOBIL-SLIM HOWBOXLAB EXPLORER MASCOT (Reused from Pilot #1)
# =====================================================================
def build_mascot(mats):
    mroot = bpy.data.objects.new("HOWBOXLAB_Mascot", None)
    bpy.context.scene.collection.objects.link(mroot)
    mroot.location = (0.78, 0.15, 0.0)

    legs = []
    for side, sx in [("L", -0.10), ("R", 0.10)]:
        lp = bpy.data.objects.new(f"LegPivot_{side}", None)
        bpy.context.scene.collection.objects.link(lp)
        lp.parent = mroot
        lp.location = (sx, 0.0, 0.50)
        add_limb(f"Leg_{side}", (0, 0, 0), (0, 0, -0.40), 0.076, mats["olive"], lp)
        add_box(f"Shoe_{side}", (0.14, 0.22, 0.10), (0, -0.03, -0.45), mats["leather"], lp, bevel=0.035)
        legs.append(lp)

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

    add_box("Satchel_Strap", (0.038, 0.285, 0.45), (0.02, 0.0, 0.20), mats["leather"], torso, bevel=0.012, rot=(0, 0.72, 0))
    add_box("Satchel_Bag", (0.24, 0.13, 0.21), (0.22, -0.05, 0.06), mats["leather"], torso, bevel=0.03, rot=(0, 0, -0.28))
    add_box("Satchel_Badge", (0.145, 0.014, 0.046), (0.22, -0.118, 0.07), mats["cream_tee"], torso, bevel=0.004, rot=(0, 0, -0.28))

    # Left Arm + Shovel
    arm_l = bpy.data.objects.new("Arm_L_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_l)
    arm_l.parent = torso
    arm_l.location = (-0.20, 0.0, 0.37)
    p0_l, p1_l, p2_l = (0, 0, 0), (-0.08, -0.06, -0.10), (-0.17, -0.19, -0.23)
    add_sphere("Shoulder_L", 0.072, p0_l, mats["cream_tee"], arm_l)
    add_limb("Sleeve_L", p0_l, p1_l, 0.068, mats["cream_tee"], arm_l)
    add_sphere("Elbow_L", 0.056, p1_l, mats["skin"], arm_l)
    add_limb("Forearm_L", p1_l, p2_l, 0.054, mats["skin"], arm_l)
    add_sphere("Hand_L", 0.062, p2_l, mats["skin"], arm_l)

    shovel_hand = bpy.data.objects.new("ShovelHand", None)
    bpy.context.scene.collection.objects.link(shovel_hand)
    shovel_hand.parent = arm_l
    shovel_hand.location = p2_l
    add_cyl("HandShovel_Pole", 0.022, 0.95, (0, -0.04, -0.10), mats["wood"], shovel_hand, segs=12, rot=(0.35, 0.18, 0))
    add_box("HandShovel_Blade", (0.19, 0.03, 0.24), (-0.08, -0.20, -0.58), mats["steel_bright"], shovel_hand, bevel=0.008, rot=(0.35, 0.18, 0))

    # Right Arm + Crystal-Clear Water Glass (Scene 9!)
    arm_r = bpy.data.objects.new("Arm_R_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (0.20, 0.0, 0.37)
    p0_r, p1_r, p2_r = (0, 0, 0), (0.08, -0.06, -0.10), (0.16, -0.18, -0.22)
    add_sphere("Shoulder_R", 0.072, p0_r, mats["cream_tee"], arm_r)
    add_limb("Sleeve_R", p0_r, p1_r, 0.068, mats["cream_tee"], arm_r)
    add_sphere("Elbow_R", 0.056, p1_r, mats["skin"], arm_r)
    add_limb("Forearm_R", p1_r, p2_r, 0.054, mats["skin"], arm_r)
    add_sphere("Hand_R", 0.062, p2_r, mats["skin"], arm_r)

    glass = add_cyl("WaterGlass", 0.055, 0.14, (0.16, -0.24, -0.18), mats["water_bright"], arm_r, segs=18)

    # Head — 100% IDENTICAL TO LOCKED EPISODE 1 HOWBOXLAB EXPLORER MASCOT!
    head = bpy.data.objects.new("Mascot_Head", None)
    bpy.context.scene.collection.objects.link(head)
    head.parent = torso
    head.location = (0, 0, 0.49)
    add_cyl("Neck", 0.075, 0.10, (0, 0, 0.02), mats["skin"], head)
    add_sphere("Head_Vinyl", 0.24, (0, 0, 0.22), mats["skin"], head, scale=(1.0, 0.96, 1.02))
    for sx in (-0.075, 0.075):
        add_sphere(f"Eye_{sx}", 0.026, (sx, -0.215, 0.22), mats["eye_black"], head, segs=16)
        add_sphere(f"Catch_{sx}", 0.008, (sx + 0.009, -0.238, 0.231), mats["pvc_white"], head, segs=12)
    smile = add_torus("Smile", 0.052, 0.009, (0, -0.218, 0.155), mats["hair_brown"], head,
                      rot=(math.pi / 2 - 0.15, 0, 0), maj_seg=22, min_seg=12)
    smile.scale = (1.0, 0.6, 0.7)

    add_sphere("Hair_Base", 0.248, (0, 0.02, 0.26), mats["hair_brown"], head, scale=(1.01, 0.98, 0.92))
    for i, bx in enumerate((-0.11, -0.04, 0.04, 0.11)):
        add_sphere(f"Bang_{i}", 0.055, (bx, -0.20, 0.32), mats["hair_brown"], head, scale=(0.8, 0.5, 1.1))
    add_sphere("Beanie_Dome", 0.258, (0, 0.01, 0.34), mats["mustard_matte"], head, scale=(1.02, 1.0, 0.85))
    add_torus("Beanie_Cuff", 0.235, 0.058, (0, 0.0, 0.33), mats["mustard_matte"], head, rot=(0.08, 0, 0))

    return {
        "root": mroot, "legs": legs, "torso": torso, "head": head,
        "arm_l": arm_l, "arm_r": arm_r, "shovel_hand": shovel_hand, "glass": glass,
    }


def setup_eevee_studio(width):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 16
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
    bg.inputs["Strength"].default_value = 0.78

    def add_area(name, loc, target, energy, size, color="#FFF8EE"):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = srgb_to_linear(color)
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo, ld

    add_area("Key_Light",  (7.0, -9.0, 8.5),  (0.0, 0.0, -1.5), energy=2200, size=6.0, color="#FFF4E2")
    add_area("Fill_Light", (-7.5, -7.5, 4.5), (0.0, 0.0, -1.8), energy=900,  size=7.0, color="#EEF4FF")
    add_area("Low_Cutaway", (0.0, -8.0, -2.8), (0.0, 0.0, -2.8), energy=650, size=6.0, color="#FFF8F0")
    add_area("Rim_Light",  (-2.0, 7.5, 6.0),  (0.0, 0.5, 0.2),  energy=500,  size=4.5, color="#FFEED6")

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 50.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


# =====================================================================
# 9-SCENE MULTI-ANGLE CINEMATIC CAMERA DIRECTOR (v2_hook — Zero "No Clue" Opening!)
# Synced to vo_ep02_v2_final.wav (59.75s)
# =====================================================================
def camera_at(t):
    if t < 3.85:
        # Scene 1A (0.00-3.85s): CENTERED WELL + PULLEY & BUCKET HOISTING BLUE WATER (Mascot near vertical center line!)
        k = smoothstep(0.0, 3.85, t)
        eye = Vector((mix(1.35, 0.85, k), mix(-5.85, -5.45, k), mix(1.05, 0.95, k)))
        tgt = Vector((0.28, 0.12, 0.25))
    elif t < 6.45:
        # Scene 1B (3.85-6.45s): NEW DRINKING SCENE -> HAPPY HOP ("technically, you already have a well. Easy, right?")
        # Mascot comfortably centered near the middle line (NEVER crowding top edge!)
        k = smoothstep(3.85, 6.45, t)
        eye = Vector((mix(1.05, 0.85, k), mix(-4.95, -5.25, k), mix(1.05, 1.00, k)))
        tgt = Vector((0.55, 0.10, 0.42))
    elif t < 10.85:
        # Scene 2A (6.45-10.85s): NEW RAIN + FERTILIZER + ROAD RUNOFF SCENE (BEFORE Neighbor's Septic!)
        k = smoothstep(6.45, 10.85, t)
        eye = Vector((mix(0.35, -0.15, k), mix(-6.6, -6.2, k), mix(0.85, 0.35, k)))
        tgt = Vector((0.0, 0.05, mix(0.35, -0.10, k)))
    elif t < 14.15:
        # Scene 2B (10.85-14.15s): NEIGHBOR'S SEPTIC TANK REVEAL ("and... whatever your neighbor's septic tank is up to.")
        k = smoothstep(10.85, 14.15, t)
        eye = Vector((mix(-0.55, -0.80, k), mix(-7.3, -6.9, k), mix(0.15, -0.20, k)))
        tgt = Vector((mix(-0.60, -0.75, k), 0.0, -0.35))
    elif t < 20.15:
        # Scene 3 (14.15-20.15s): TIGHT UNDERGROUND IMPACT SHOT ON SOLID GRANITE BEDROCK
        k = smoothstep(14.15, 20.15, t)
        eye = Vector((mix(0.45, 0.15, k), mix(-4.2, -3.4, k), mix(-0.60, -1.75, k)))
        tgt = Vector((0.0, 0.0, mix(-0.90, -1.95, k)))
    elif t < 22.35:
        # Scene 4A (20.15-22.35s): HERO WIDE REVEAL OF TRUCK-MOUNTED ROTARY DRILL RIG
        k = smoothstep(20.15, 22.35, t)
        eye = Vector((mix(-1.25, -0.85, k), mix(-9.8, -9.0, k), mix(1.55, 1.25, k)))
        tgt = Vector((-0.85, 0.20, 0.85))
    elif t < 27.95:
        # Scene 4B (22.35-27.95s): VERTICAL TRACKING DESCENT FOLLOWING 3-CONE TRI-CONE BIT TO 300FT!
        k = smoothstep(22.35, 27.95, t)
        bit_z = mix(-0.85, -3.75, k)
        eye = Vector((0.35, -4.5, bit_z + 0.55))
        tgt = Vector((0.0, 0.0, bit_z))
    elif t < 35.20:
        # Scene 5 (27.95-35.20s): TIGHT SHAFT CUTAWAY — AQUIFER BURST THEN PAN UP TO WALL COLLAPSE
        k = smoothstep(29.85, 34.00, t)
        eye = Vector((-0.25, -4.8, mix(-3.45, -1.15, k)))
        tgt = Vector((0.0, 0.0, mix(-3.65, -1.35, k)))
    elif t < 41.75:
        # Scene 6 (35.20-41.75s): CRISP MECHANICAL ASSEMBLY CLOSE-UP (CASING + GROUT + 4-BAR SLOTTED SCREEN)
        k = smoothstep(35.20, 41.75, t)
        eye = Vector((0.40, -5.2, mix(-1.20, -3.55, k)))
        tgt = Vector((0.0, 0.05, mix(-1.40, -3.70, k)))
    elif t < 47.50:
        # Scene 7 (41.75-47.50s): VERTICAL CUTAWAY — FLUSH SURFACE PUMP STALLS AT 25 FT VACUUM LIMIT (MASCOT HEAD CLEAR!)
        k = smoothstep(41.75, 47.50, t)
        eye = Vector((-0.05, -8.8, mix(0.45, -1.95, k)))
        tgt = Vector((-0.05, 0.05, mix(-0.35, -2.15, k)))
    elif t < 53.65:
        # Scene 8 (47.50-53.65s): MACRO SUBMERSIBLE PUMP CUTAWAY (SPINNING IMPELLERS PUSHING PRESSURIZED WATER!)
        k = smoothstep(47.50, 53.65, t)
        eye = Vector((mix(0.32, -0.22, k), -2.75, mix(-4.05, -3.55, k)))
        tgt = Vector((0.0, -0.05, mix(-4.12, -3.65, k)))
    else:
        # Scene 9 (53.65-60.00s): FULL-CIRCLE MIRROR OF FRAME 0 -> HERO PULL-BACK FINALE + CTA!
        k = smoothstep(55.60, 59.50, t)
        eye = Vector((mix(1.45, 1.15, k), mix(-3.45, -9.8, k), mix(1.05, -1.05, k)))
        tgt = Vector((mix(0.65, 0.10, k), 0.10, mix(0.55, -1.85, k)))
    return eye, tgt


def apply_frame(t, cam, w, m):
    eye, tgt = camera_at(t)
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()

    # Front Earth Cover OFF from Frame 0 so the water-filled backyard hole is instantly visible on Mute!
    set_vis(w["front_cover"], False)

    # Scene visibility toggles (synced to vo_ep02_v2_final.wav)
    set_vis(w["shallow_pit"], t < 14.15)
    set_vis(w["well_pulley"], t < 6.45)
    set_vis(w["rain_grp"], 6.45 <= t < 10.85)
    set_vis(w["septic"], 10.85 <= t < 14.15)
    set_vis(w["deep_shaft"], 14.15 <= t < 20.15)
    set_vis(w["rig"], 20.15 <= t < 27.95)
    set_vis(w["bore_300"], 20.15 <= t < 35.20)
    set_vis(w["drill_assembly"], 20.15 <= t < 27.95)
    set_vis(w["collapse_grp"], 27.95 <= t < 35.20)
    set_vis(w["well_sys"], t >= 35.20)
    set_vis(w["slotted_screen"], t >= 40.00)
    set_vis(w["surf_pump_grp"], 41.75 <= t < 48.60)  # Visibly lifts out during 47.50-48.60 swap!
    set_vis(w["sub_sys"], t >= 47.50)
    set_vis(w["tap_grp"], t >= 53.65)

    # Brief bright exposure highlight pulse on the shallow hole (Mark #5: 0.75-2.20s!)
    if 0.75 <= t <= 2.20:
        hl_k = math.sin(((t - 0.75) / 1.45) * math.pi)
        w["pit_hl_light"].energy = 260.0 * hl_k
    else:
        w["pit_hl_light"].energy = 0.0

    # --- Scene 1A (Pulley Hoisting Clean Blue Water), 1B (Drinking), 2A (Rain/Runoff), 2B (Septic) ---
    if t < 14.15:
        w["pit_recess"].scale.z = 1.0
        w["pit_recess"].location.z = 0.015 - 0.48
        # Clean blue water in Scenes 1A-1B (0..6.45s), murky green water in Scenes 2A-2B (6.45..14.15s)
        set_vis(w["shallow_water_clean"], t < 7.80)
        set_vis(w["shallow_water"], t >= 7.80)
        if t < 6.45:
            w["shallow_water_clean"].scale.z = 0.62
            w["shallow_water_clean"].location.z = -0.945 + 0.18 * 0.62
            # Hoist bucket brimming with blue water up from the hole using pulley! (0.20 -> 3.60s)
            hk = smoothstep(0.20, 3.60, t)
            bz = mix(-0.52, 0.48, hk)
            w["well_bucket"].location.z = bz
            rope_len = max(0.15, 1.04 - (bz + 0.12))
            w["well_rope"].scale.z = rope_len / 1.40
            w["well_rope"].location.z = 1.04 - rope_len * 0.5
            w["pulley_wheel"].rotation_euler = (math.pi / 2, hk * 6.0 * math.pi, 0)
        elif t < 10.85:
            # Scene 2A: Rain falls + washes green fertilizer & dark grey road runoff into the shallow well!
            rk = smoothstep(6.45, 10.85, t)
            pit_fill = mix(0.62, 0.74, rk)
            w["shallow_water_clean"].scale.z = pit_fill
            w["shallow_water_clean"].location.z = -0.945 + 0.18 * pit_fill
            w["shallow_water"].scale.z = pit_fill
            w["shallow_water"].location.z = -0.945 + 0.18 * pit_fill
            for i, rd in enumerate(w["rain_drops"]):
                ph = ((t - 6.45) * 2.1 + i * 0.19) % 1.0
                rd.location = (-1.10 + 0.13 * i, -0.06, mix(1.95, 0.05, ph))
            for i, rf in enumerate(w["runoff_drops"]):
                ph = ((t - 6.45) * 1.15 + i * 0.17) % 1.0
                start_x = -0.65 + 0.12 * i
                rf.location = (mix(start_x, start_x * 0.45, ph), -0.08, mix(0.02, -0.72, ph))
        else:
            # Scene 2B (10.85-14.15s): Neighbor's Septic Tank drains through cutaway black pipe into pit!
            drain_k = smoothstep(10.85, 14.05, t)
            sep_sz = mix(1.0, 0.62, drain_k)
            w["septic_liquid"].scale.z = sep_sz
            w["septic_liquid"].location.z = -1.10 + 0.22 * sep_sz
            pit_fill = mix(0.74, 0.94, drain_k)
            w["shallow_water"].scale.z = pit_fill
            w["shallow_water"].location.z = -0.945 + 0.18 * pit_fill
            water_top_z = -0.945 + 0.36 * pit_fill
            for i, d_obj in enumerate(w["toxic_drops"]):
                ph = ((t - 10.85) * 0.85 + i * (1.0 / len(w["toxic_drops"]))) % 1.0
                if ph < 0.72:
                    p1 = ph / 0.72
                    d_obj.location = (mix(-1.22, -0.42, p1), -0.10, -0.68)
                else:
                    p2 = (ph - 0.72) / 0.28
                    d_obj.location = (mix(-0.42, -0.24, p2), -0.10, mix(-0.68, water_top_z, p2 * p2))

    # --- Scene 3: Shovel slams into bedrock & bends! ---
    if 14.15 <= t < 20.15:
        hit_k = smoothstep(17.50, 17.95, t)
        drop_k = smoothstep(14.40, 17.50, t)
        w["bent_shovel"].location.z = mix(-0.95, -2.16, drop_k)
        w["shovel_upper"].rotation_euler = (0.0, 1.15 * hit_k, 0.0)
        for i, sp in enumerate(w["sparks"]):
            vis_sp = (17.50 <= t <= 18.85)
            set_vis(sp, vis_sp)
            if vis_sp:
                sk = (t - 17.50) / 1.35
                ang = (i / 10.0) * math.pi
                r = 0.08 + 0.52 * sk
                sp.location = (math.cos(ang) * r, -0.22, -2.14 + math.sin(ang) * r)
                sp.rotation_euler = (0, ang, 0)
                sp.scale = (1.0 - 0.7 * sk, 1.0, 1.0 - 0.5 * sk)

    # --- Scene 4: Truck-Mounted Rotary Rig & 3-Cone Bit Descent ---
    if 20.15 <= t < 27.95:
        dk = smoothstep(22.25, 27.80, t)
        bit_z = mix(-0.65, -3.75, dk)
        w["drill_assembly"].location.z = bit_z
        w["drill_assembly"].rotation_euler = (0, 0, t * 14.0)
        w["rotary_head"].location.z = mix(2.55, 0.85, dk)
        for i, rc in enumerate(w["rock_chips"]):
            set_vis(rc, t >= 22.25)
            ph = ((t * 1.9) + i * 0.13) % 1.0
            side = -0.14 if i % 2 == 0 else 0.14
            rc.location = (side + 0.03 * math.sin(t * 9 + i), -0.12, mix(bit_z + 0.15, -0.15, ph))
    else:
        for rc in w["rock_chips"]:
            set_vis(rc, False)

    # --- Scene 5: Loose Upper Walls Cave In -> Dirty Surface Water Leaks strictly at 33.00s! ---
    if 27.95 <= t < 35.20:
        ck = smoothstep(30.00, 34.80, t)
        for i, cl in enumerate(w["collapse_clods"]):
            vis_cl = (t >= 30.00)
            set_vis(cl, vis_cl)
            if vis_cl:
                side = -1 if i % 2 == 0 else 1
                ph = ((t - 30.00) * 0.85 + i * 0.11) % 1.0
                cl.location = (side * mix(0.22, 0.04, ck * ph), -0.05, -0.55 - 0.14 * i - 0.35 * ph * ck)
        for i, lk in enumerate(w["collapse_leaks"]):
            t_spawn = 33.00 + i * 0.15
            vis_lk = (t >= t_spawn)
            set_vis(lk, vis_lk)
            if vis_lk:
                age = (t - t_spawn) * 0.72
                ph = age % 1.0
                lk.location = (-0.10 if i % 2 else 0.10, -0.07, mix(-0.25, -3.45, ph))

    # --- Scene 6: Casing Slides Down + Grout Seals + 4-Bar Slotted Screen at 40.00s! ---
    if t >= 35.20:
        ck = smoothstep(35.3, 37.8, t)
        gk = smoothstep(37.7, 39.8, t)
        w["casing_pipe"].location.z = mix(2.2, 0.0, ck)
        g_sz = max(0.02, gk)
        w["grout_seal"].scale = (1.0, 1.0, g_sz)
        w["grout_seal"].location.z = -0.075 - 1.225 * g_sz
        if t >= 40.00:
            sk = smoothstep(40.00, 40.75, t)
            w["slotted_screen"].scale = (1.0, 1.0, max(0.05, sk))

    # --- Scene 7: Flush Surface Pump Sputters + Vacuum Cavitation Bubbles under 25 FT Limit! ---
    if 41.75 <= t < 48.60:
        swap_out = smoothstep(47.50, 48.55, t)
        w["surf_pump_grp"].location.z = mix(0.0, 2.2, swap_out)
        vib = 0.020 * math.sin(t * 48.0) * (1.0 - swap_out)
        w["surf_pump_body"].location = (-0.65 + vib, -0.10, 0.22 + abs(vib))
        # Water tries to pulse up toward 25ft bar and snaps back with vacuum cavitation bubbles!
        pulse = 0.06 * math.sin(t * 14.0)
        w["stalled_water"].location.z = -3.90 + pulse
        for i, vb in enumerate(w["vac_bubbles"]):
            ph = ((t * 2.2) + i * 0.17) % 1.0
            vb.location = (0.04 * math.sin(t * 12 + i * 2.1), -0.19, mix(-3.58, -3.22, ph))
            s = 0.5 + 0.7 * math.sin(ph * math.pi)
            vb.scale = (s, s, s)
        for i, pf in enumerate(w["pump_puffs"]):
            ph = ((t * 1.5) + i * 0.21) % 1.0
            pf.location = (-0.75 - 0.35 * ph, -0.10, 0.50 + 0.65 * ph)
            s = 0.6 + 1.1 * ph
            pf.scale = (s, s, s)

    # --- Scene 8-9: Submersible Pump Drops In + Spinning Impellers Push Pressurized Flow Upward! ---
    if t >= 47.50:
        sk = smoothstep(47.50, 49.10, t)
        w["sub_pump"].location.z = mix(-2.60, -4.18, sk)
        w["sub_impellers"].rotation_euler = (0.0, 0.0, t * 22.0)  # Rapidly spinning golden impellers!
        for i, fb in enumerate(w["flow_beads"]):
            ph = ((t * 1.9) + i * (1.0 / len(w["flow_beads"]))) % 1.0
            fb.location = (0.0, -0.18, mix(-3.82, 0.38, ph))

    # --- MASCOT POSES & PLACEMENT (Pulley Crank -> Drinking Water -> Happy Hop -> Plug Nose) ---
    set_vis(m["shovel_hand"], False)
    set_vis(m["glass"], (3.85 <= t < 6.45) or (t >= 53.65))
    m["arm_l"].rotation_euler = (0, 0, 0)
    m["arm_r"].rotation_euler = (0, 0, 0)
    m["head"].rotation_euler = (0, 0, 0)
    for leg in m["legs"]:
        leg.rotation_euler = (0, 0, 0)

    if t < 3.85:
        # Scene 1A (0.00-3.85s): Mascot cranks wooden well pulley hoisting blue bucket out of shallow hole!
        crank = math.sin(t * 7.5) * 0.45
        m["root"].location = (0.78, 0.14, 0.0)
        m["root"].rotation_euler = (0, 0, 0.42)
        m["arm_l"].rotation_euler = (-1.15 + crank, 0, -0.15)
        m["arm_r"].rotation_euler = (-0.55 - crank * 0.4, 0, 0.15)
        m["head"].rotation_euler = (0.10, 0, 0.18)
    elif t < 5.55:
        # Scene 1B (3.85-5.55s): NEW DRINKING SCENE — Mascot brings clear blue glass to mouth & takes a refreshing sip!
        sip = math.sin(smoothstep(3.85, 5.40, t) * math.pi)
        m["root"].location = (0.78, 0.10, 0.0)
        m["root"].rotation_euler = (0, 0, 0.12)
        m["arm_r"].rotation_euler = (-1.35 - 0.55 * sip, -0.35 * sip, 0.25)
        m["arm_l"].rotation_euler = (-0.35, 0, -0.18)
        m["head"].rotation_euler = (-0.25 * sip, 0, 0.0)
    elif t < 6.45:
        # "Easy, right?" — Happy gentle hop (stays comfortably near center line, NEVER hits top edge!)
        hop = abs(math.sin(((t - 5.55) / 0.90) * math.pi)) * 0.22
        m["root"].location = (0.78, 0.10, hop)
        m["root"].rotation_euler = (0, 0, 0.12)
        m["arm_r"].rotation_euler = (-1.85, 0, 0.25)
        m["arm_l"].rotation_euler = (-1.85, 0, -0.25)
        m["head"].rotation_euler = (-0.08, 0, 0.0)
    elif t < 10.85:
        # Scene 2A: Looking up startled at rain & fertilizer runoff pouring into well!
        m["root"].location = (0.88, 0.10, 0.0)
        m["root"].rotation_euler = (0, 0, 0.25)
        m["arm_l"].rotation_euler = (-1.20, 0, -0.25)
        m["arm_r"].rotation_euler = (-1.20, 0, 0.25)
        m["head"].rotation_euler = (-0.28, 0, 0.10)
    elif t < 14.15:
        # Scene 2B: Plugging nose in disgust at neighbor's septic tank!
        m["root"].location = (0.88, 0.10, 0.0)
        m["root"].rotation_euler = (0, 0, 0.25)
        m["arm_l"].rotation_euler = (-1.35, 0.35, 0.25)
        m["head"].rotation_euler = (0.15, 0, -0.25)
    elif t < 27.95:
        # Standing back watching the rotary drill rig in awe!
        m["root"].location = (1.35, 0.15, 0.0)
        m["root"].rotation_euler = (0, 0, 0.55)
        m["head"].rotation_euler = (-0.15, 0, 0.20)
    elif t < 47.50:
        # Panicked arms up during wall collapse & surface pump stall!
        m["root"].location = (0.95, 0.12, 0.0)
        m["root"].rotation_euler = (0, 0, 0.15)
        wave = 0.22 * math.sin(t * 10.0)
        m["arm_l"].rotation_euler = (-2.35 + wave, 0, -0.25)
        m["arm_r"].rotation_euler = (-2.35 - wave, 0, 0.25)
    else:
        # Scene 9 Full-Circle Mirror: Joyfully raising crystal-clear glass of tap water!
        m["root"].location = (0.82, 0.10, 0.0)
        m["root"].rotation_euler = (0, 0, 0.12)
        m["arm_r"].rotation_euler = (-1.15, 0, 0.15)
        m["arm_l"].rotation_euler = (-0.65, 0, -0.35)


def export_tracking(out_json):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = setup_eevee_studio(1080)
    sc = bpy.context.scene
    anchors = {
        "septic":       Vector((-2.15, 0.0, -0.78)),
        "shallow_pit":  Vector((0.0, 0.0, -0.68)),
        "bedrock":      Vector((0.0, 0.0, -2.18)),
        "rig":          Vector((-0.90, 0.25, 1.35)),
        "tricone":      Vector((0.0, 0.0, -2.80)),
        "collapse":     Vector((0.0, 0.0, -1.25)),
        "aquifer":      Vector((0.0, 0.0, -4.15)),
        "grout":        Vector((-0.24, 0.0, -1.45)),
        "screen":       Vector((0.15, 0.0, -4.15)),
        "surf_pump":    Vector((-0.65, 0.05, 0.35)),
        "limit_25ft":   Vector((0.0, 0.0, -3.50)),
        "sub_pump":     Vector((0.0, 0.04, -4.18)),
        "stone_filter": Vector((0.0, 0.0, -3.95)),
    }
    tracks = {k: [] for k in anchors}
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        eye, tgt = camera_at(t)
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        # Track moving tricone bit accurately during Scene 4B!
        dk = smoothstep(22.25, 27.80, t)
        anchors["tricone"] = Vector((0.0, 0.04, mix(-0.65, -3.75, dk)))
        bpy.context.view_layer.update()
        for name, pt in anchors.items():
            co = world_to_camera_view(sc, cam, pt)
            tracks[name].append([round(DX + co.x * DW, 1), round(DY + (1.0 - co.y) * DH, 1)])
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(tracks, f)
    print(f"Exported 3D->2D tracking ({TOTAL_FRAMES} frames) -> {out_json}")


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

    mats = {
        "grass":         make_mat("Grass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.50),
        "grass_dark":    make_mat("GrassDark", "#4F6E28", rough=0.80, bump_scale=28.0, bump_strength=0.40),
        "topsoil":       make_mat("Topsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45),
        "clay":          make_mat("Clay", "#8F5A38", rough=0.85, bump_scale=14.0, bump_strength=0.35),
        "sand":          make_mat("Sand", "#CFA674", rough=0.88, bump_scale=22.0, bump_strength=0.35),
        "gravel":        make_mat("Gravel", "#8E8272", rough=0.90, bump_scale=40.0, bump_strength=0.55),
        "bedrock":       make_mat("Bedrock", "#4E535C", rough=0.92, bump_scale=16.0, bump_strength=0.65),
        "bedrock_light": make_mat("BedrockLight", "#707682", rough=0.88, bump_scale=20.0, bump_strength=0.55),
        "aquifer":       make_mat("Aquifer", "#1AA6C4", rough=0.14, coat=0.85, emission_hex="#2AC8E8", emission_strength=0.45),
        "water_bright":  make_mat("WaterBright", "#6CE3FA", rough=0.06, coat=1.0, emission_hex="#4FD7F5", emission_strength=0.55),
        "pit_dark":      make_mat("PitDark", "#3A2618", rough=0.92, bump_scale=22.0, bump_strength=0.45),
        "mud_wet":       make_mat("MudWet", "#564328", rough=0.26, coat=0.55),
        "toxic_green":   make_mat("ToxicGreen", "#6F9A2C", rough=0.22, coat=0.65, emission_hex="#7DB82F", emission_strength=0.25),
        "concrete":      make_mat("Concrete", "#9DA2A8", rough=0.86, bump_scale=26.0, bump_strength=0.42),
        "road":          make_mat("Road", "#5C6066", rough=0.85),
        "house_wall":    make_mat("HouseWall", "#F2EAD9", rough=0.62),
        "house_roof":    make_mat("HouseRoof", "#A64F38", rough=0.72),
        "neighbor_roof": make_mat("NeighborRoof", "#5F6F85", rough=0.72),
        "window_glass":  make_mat("WindowGlass", "#8ED0E8", rough=0.10, coat=0.90),
        "pvc_white":     make_mat("PVCWhite", "#F2F4F7", rough=0.26, coat=0.30),
        "pvc_blue":      make_mat("PVCBlue", "#286CE2", rough=0.24, coat=0.45),
        "casing_dark":   make_mat("CasingDark", "#173D73", rough=0.40),
        "dark_metal":    make_mat("DarkMetal", "#3B3F46", rough=0.42, metal=0.70),
        "steel_bright":  make_mat("SteelBright", "#C4CCD6", rough=0.22, metal=0.90),
        "tire_black":    make_mat("TireBlack", "#222428", rough=0.85),
        "rig_yellow":    make_mat("RigYellow", "#E8AE2A", rough=0.26, coat=0.45),
        "rig_orange":    make_mat("RigOrange", "#D67222", rough=0.30, coat=0.35),
        "red_accent":    make_mat("RedAccent", "#D93829", rough=0.28, coat=0.35),
        "red_glow":      make_mat("RedGlow", "#FF3B28", rough=0.20, emission_hex="#FF3B28", emission_strength=2.4),
        "spark_glow":    make_mat("SparkGlow", "#FFD43B", rough=0.15, emission_hex="#FFD43B", emission_strength=4.5),
        "wood":          make_mat("Wood", "#A67648", rough=0.65),
        "olive":         make_mat("OliveOveralls", "#556B45", rough=0.54),
        "cream_tee":     make_mat("CreamTee", "#EFE6D5", rough=0.58),
        "mustard_matte": make_mat("MustardMatte", "#E5AA2B", rough=0.65, bump_scale=32.0, bump_strength=0.18),
        "mustard_gloss": make_mat("MustardGloss", "#F5BE32", rough=0.18, coat=0.55),
        "leather":       make_mat("Leather", "#7A4B2A", rough=0.50, bump_scale=16.0, bump_strength=0.12),
        "skin":          make_mat("VinylSkin", "#EEBF97", rough=0.36),
        "hair_brown":    make_mat("HairBrown", "#5A3820", rough=0.45),
        "eye_black":     make_mat("EyeBlack", "#141414", rough=0.06, coat=0.95),
    }

    w = build_world(mats)
    mascot = build_mascot(mats)
    cam = setup_eevee_studio(width)
    sc = bpy.context.scene

    for f in frames:
        out_path = os.path.join(out_dir, f"{f:04d}.png")
        if os.path.exists(out_path) and not stills_mode:
            continue
        t = (f - 1) / FPS
        apply_frame(t, cam, w, mascot)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
