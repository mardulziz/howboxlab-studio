"""HOWBOXLAB Pilot #1 — Full 60.0s Animation in Blender 5.0.1 EEVEE (v2 Multi-Shot + Cutaway Anatomy).

Synced frame-accurately to Rami's real 59.97s VO (`audio/vo_pilot1_full.wav`, 1440 frames @ 24 fps):
  Shot  1 ( 0.00 -  2.00s): Drone establishing fly-in; mascot walks in briskly with shovel (never static)
  Shot  2 ( 2.00 -  3.55s): Side close-up on digging; isometric soil cutaway OPENS
  Shot  3 ( 3.55 -  5.65s): Front-left 3/4 medium shot; garden hose fills open dirt cutaway
  Shot  4 ( 5.65 -  7.55s): Low hero medium close-up on proud mascot ("Easy, right?")
  Shot  5 ( 7.55 - 10.20s): Tight cross-section cutaway; water drains & seeps through soil strata
  Shot  6 (10.20 - 13.30s): High-angle reverse shot; dirt walls cave in to mud, mascot shocked
  Shot  7 (13.30 - 16.00s): Low-angle hero shot; steel rebar cage drops into open cutaway
  Shot  8 (16.00 - 18.25s): Opposite-side close-up; thick gray concrete shell forms
  Shot  9 (18.25 - 19.90s): High overhead 3/4 check-in ("Problem solved?")
  Shot 10 (19.90 - 21.80s): Medium shot into open pit; mascot hops onto raw concrete
  Shot 11 (21.80 - 24.70s): Tight low close-up on feet & rough concrete floor ("sandpaper for your feet")
  Shot 12 (24.70 - 28.55s): Sweeping diagonal cutaway close-up; waterproof plaster & turquoise tiles
  Shot 13 (28.55 - 32.45s): Sunny wide resort hero; grass closes, mascot swims/relaxes in floatie (fake ending!)
  Shot 14 (32.45 - 36.80s): Wide sky-framed timelapse; 3D Sun & Moon alternate 3 full Day/Night cycles
  Shot 15 (36.80 - 39.10s): Tight close-up on green mosquito swamp surface & floating leaves
  Shot 16 (39.10 - 42.80s): Hero underground cutaway reveal; earth slides open showing circulation system
  Shot 17A(42.80 - 45.45s): Tight close-up on cutaway Surface Skimmer (hinged weir flap + strainer basket catching leaves)
  Shot 17B(45.45 - 48.05s): Tight close-up on cutaway Pump (spinning impeller) & Sand Filter (gravel/sand strata)
  Shot 17C(48.05 - 52.50s): Tight close-up on Return Jet nozzle shooting high-velocity bubble streams clearing the pool
  Shot 18 (52.50 - 60.00s): Hero pull-back finale; mascot chills in floatie above working underground plant

Usage:
  blender -b -P build_pilot_full.py -- <out_dir> <width> <start_frame> <end_frame>
  blender -b -P build_pilot_full.py -- --tracking <tracking_json_path>
  blender -b -P build_pilot_full.py -- --stills <out_dir> <width> <t1> <t2> ...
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

# Canvas mapping used in scenes/01-pilot-full.html (full-bleed 9:16)
CANVAS_W, CANVAS_H = 1080, 1920
DW, DH = float(CANVAS_W), float(CANVAS_H)
DX, DY = 0.0, 0.0


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def lerp_hex_linear(hex_a, hex_b, k):
    a, b = srgb_to_linear(hex_a), srgb_to_linear(hex_b)
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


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


def make_tile_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = (*srgb_to_linear("#2EB8CD"), 1.0)
    brick.inputs["Color2"].default_value = (*srgb_to_linear("#25A4B8"), 1.0)
    brick.inputs["Mortar"].default_value = (*srgb_to_linear("#E2F7FA"), 1.0)
    brick.inputs["Scale"].default_value = 10.0
    brick.inputs["Mortar Size"].default_value = 0.055
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def add_box(name, size, loc, mat, parent=None, bevel=0.014, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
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


def add_sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1), segs=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=14, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_torus(name, major_r, minor_r, loc, mat, parent=None, rot=(0, 0, 0), maj_seg=28, min_seg=14):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=maj_seg, minor_segments=min_seg,
        location=loc, rotation=rot
    )
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_limb(name, p0, p1, r, mat, parent=None, segs=20):
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    mid = (v0 + v1) * 0.5
    rot = diff.to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, r, diff.length, mid, mat, parent, rot=rot, segs=segs)


def build_world(mats):
    root = bpy.data.objects.new("PoolWorld", None)
    bpy.context.scene.collection.objects.link(root)

    # 3.4 x 3.4 floating diorama. Pool cavity: X -0.96..0.72, Y -1.10..0.52, Z -1.04..0.0
    # Base strata below Z = -1.24 (always visible)
    add_box("Soil_Gravel", (3.40, 3.40, 0.24), (0, 0, -1.72), mats["gravel"], root, bevel=0.01)
    add_box("Soil_Sand", (3.40, 3.40, 0.36), (0, 0, -1.42), mats["sand"], root, bevel=0.01)

    # Permanent back & left outer earth blocks (leaving inner left pit wall as a real collapsing slab!)
    add_box("Soil_Clay_Back", (3.40, 1.06, 0.70), (0, 1.17, -0.89), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_Back", (3.40, 1.06, 0.54), (0, 1.17, -0.27), mats["topsoil"], root, bevel=0.01)
    # Outer left earth strip (X: -1.70..-1.32, always intact) + front/back left corners
    add_box("Soil_Clay_LeftOuter", (0.38, 2.34, 0.70), (-1.51, -0.53, -0.89), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_LeftOuter", (0.38, 2.34, 0.54), (-1.51, -0.53, -0.27), mats["topsoil"], root, bevel=0.01)
    add_box("Soil_Clay_LeftFront", (0.26, 0.70, 0.70), (-1.19, -1.35, -0.89), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_LeftFront", (0.26, 0.70, 0.54), (-1.19, -1.35, -0.27), mats["topsoil"], root, bevel=0.01)
    add_box("Soil_Clay_LeftBack", (0.26, 0.36, 0.70), (-1.19, 0.46, -0.89), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_LeftBack", (0.26, 0.36, 0.54), (-1.19, 0.46, -0.27), mats["topsoil"], root, bevel=0.01)

    # Real Collapsing Left Pit Wall Slab (X: -1.32..-1.06, Y: -1.00..0.28) — physically caves in & drops at 10.4-12.5s!
    left_cave_wall = bpy.data.objects.new("LeftWallCave", None)
    bpy.context.scene.collection.objects.link(left_cave_wall)
    left_cave_wall.parent = root
    left_cave_wall.location = (-1.19, -0.36, 0.0)
    add_box("Cave_Grass", (0.28, 1.28, 0.08), (0, 0, 0.04), mats["grass"], left_cave_wall, bevel=0.02)
    add_box("Cave_Top", (0.26, 1.28, 0.54), (0, 0, -0.27), mats["topsoil"], left_cave_wall, bevel=0.01)
    add_box("Cave_Clay", (0.26, 1.28, 0.70), (0, 0, -0.89), mats["clay"], left_cave_wall, bevel=0.01)

    # Front & Right earth walls — solid 0-8.8s, X-Ray translucent 8.8-28.8s, solid 28.8-39.25s, fully open 39.25-60s!
    cutaway_cover = bpy.data.objects.new("CutawayCover", None)
    bpy.context.scene.collection.objects.link(cutaway_cover)
    cutaway_cover.parent = root
    add_box("Cover_Front_Top", (2.76, 0.56, 0.54), (0.32, -1.42, -0.27), mats["cover_topsoil"], cutaway_cover, bevel=0.01)
    add_box("Cover_Front_Clay", (2.76, 0.56, 0.70), (0.32, -1.42, -0.89), mats["cover_clay"], cutaway_cover, bevel=0.01)
    add_box("Cover_Right_Top", (0.94, 1.78, 0.54), (1.23, -0.25, -0.27), mats["cover_topsoil"], cutaway_cover, bevel=0.01)
    add_box("Cover_Right_Clay", (0.94, 1.78, 0.70), (1.23, -0.25, -0.89), mats["cover_clay"], cutaway_cover, bevel=0.01)
    add_box("Cover_Grass_Front", (2.78, 0.58, 0.08), (0.32, -1.42, 0.04), mats["cover_grass"], cutaway_cover, bevel=0.02)
    add_box("Cover_Grass_Right", (0.96, 1.80, 0.08), (1.23, -0.25, 0.04), mats["cover_grass"], cutaway_cover, bevel=0.02)

    # Permanent grass back & outer left corners (inner left strip belongs to left_cave_wall so it caves in!)
    add_box("Grass_Back", (3.42, 1.08, 0.08), (0, 1.17, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_LeftOuter", (0.40, 2.36, 0.08), (-1.51, -0.53, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_LeftFront", (0.28, 0.72, 0.08), (-1.19, -1.35, 0.04), mats["grass"], root, bevel=0.02)
    add_box("Grass_LeftBack", (0.28, 0.38, 0.08), (-1.19, 0.46, 0.04), mats["grass"], root, bevel=0.02)

    # Pit floor dark soil
    add_box("Pit_Floor_Dirt", (1.72, 1.66, 0.20), (-0.12, -0.29, -1.14), mats["pit_dark"], root, bevel=0.005)

    # Removable grass+dirt plug (Beat 1 digging)
    pit_plug = bpy.data.objects.new("PitPlug", None)
    bpy.context.scene.collection.objects.link(pit_plug)
    pit_plug.parent = root
    add_box("Plug_Grass", (1.72, 1.66, 0.085), (-0.12, -0.29, 0.04), mats["grass"], pit_plug, bevel=0.015)
    add_box("Plug_Dirt", (1.70, 1.64, 0.98), (-0.12, -0.29, -0.50), mats["topsoil"], pit_plug, bevel=0.01)

    # Dirt mound placed on PERMANENT left grass edge (never floats when cutaway opens!)
    mound = bpy.data.objects.new("DirtMound", None)
    bpy.context.scene.collection.objects.link(mound)
    mound.parent = root
    mound.location = (-1.34, 0.15, 0.09)
    add_sphere("Mound_Main", 0.30, (0, 0, 0.02), mats["topsoil"], mound, scale=(1.05, 1.25, 0.58))
    add_sphere("Mound_Sub", 0.20, (0.08, -0.18, -0.01), mats["clay"], mound, scale=(1.0, 1.1, 0.52))

    clods = [add_sphere(f"Clod_{i}", 0.048, (0, 0, -2.5), mats["topsoil"], root, segs=10) for i in range(6)]

    # Water seepage droplets draining down through soil strata (Beat 2)
    seep_drops = [add_sphere(f"Seep_{i}", 0.042, (0, 0, -2.5), mats["water_bright"], root, scale=(0.8, 0.8, 1.45), segs=10) for i in range(12)]

    # Mud collapse debris chunks (Beat 2: walls cave in!)
    mud_grp = bpy.data.objects.new("MudCollapse", None)
    bpy.context.scene.collection.objects.link(mud_grp)
    mud_grp.parent = root
    for i, (mx, my, sx, sy) in enumerate([
        (-0.72, -0.35, 0.42, 0.55), (0.48, -0.45, 0.46, 0.48),
        (-0.15, 0.32, 0.65, 0.36), (-0.20, -0.82, 0.58, 0.38),
        (0.10, -0.15, 0.45, 0.42),
    ]):
        add_sphere(f"Mud_{i}", 0.30, (mx, my, -0.85), mats["mud_wet"], mud_grp, scale=(sx * 2.1, sy * 2.1, 0.65))

    # Beat 3: Steel Rebar Cage (split front-right bars so cutaway window is unobstructed after concrete forms!)
    rebar_grp = bpy.data.objects.new("RebarCage", None)
    bpy.context.scene.collection.objects.link(rebar_grp)
    rebar_grp.parent = root
    rebar_fr = bpy.data.objects.new("RebarFrontRight", None)
    bpy.context.scene.collection.objects.link(rebar_fr)
    rebar_fr.parent = rebar_grp
    for i in range(7):
        rx = -0.92 + i * 0.26
        fr_parent = rebar_fr if rx > -0.22 else rebar_grp
        add_cyl(f"RB_FL_V_{i}", 0.013, 0.92, (rx, -1.08, -0.56), mats["rebar"], fr_parent, segs=8)
        add_cyl(f"RB_BK_V_{i}", 0.013, 0.92, (rx, 0.50, -0.56), mats["rebar"], rebar_grp, segs=8)
        add_cyl(f"RB_FLR_Y_{i}", 0.013, 1.58, (rx, -0.29, -1.00), mats["rebar"], rebar_grp, rot=(math.pi / 2, 0, 0), segs=8)
    for j in range(5):
        rz = -0.96 + j * 0.21
        # Left portion of front horizontal bars stays in cutaway slab; right portion is in rebar_fr
        add_cyl(f"RB_FR_HL_{j}", 0.013, 0.74, (-0.56, -1.08, rz), mats["rebar"], rebar_grp, rot=(0, math.pi / 2, 0), segs=8)
        add_cyl(f"RB_FR_HR_{j}", 0.013, 0.88, (0.24, -1.08, rz), mats["rebar"], rebar_fr, rot=(0, math.pi / 2, 0), segs=8)
        add_cyl(f"RB_BK_H_{j}", 0.013, 1.62, (-0.12, 0.50, rz), mats["rebar"], rebar_grp, rot=(0, math.pi / 2, 0), segs=8)
        add_cyl(f"RB_L_H_{j}", 0.013, 1.58, (-0.92, -0.29, rz), mats["rebar"], rebar_grp, rot=(math.pi / 2, 0, 0), segs=8)
        add_cyl(f"RB_R_H_{j}", 0.013, 1.58, (0.68, -0.29, rz), mats["rebar"], rebar_grp, rot=(math.pi / 2, 0, 0), segs=8)

    # Beat 3-4: Rough Concrete Shell + tactile gravel/pebble grit on floor for foot close-up!
    concrete_grp = bpy.data.objects.new("ConcreteShell", None)
    bpy.context.scene.collection.objects.link(concrete_grp)
    concrete_grp.parent = root
    add_box("Conc_Floor", (1.84, 1.80, 0.14), (-0.12, -0.29, -1.08), mats["concrete"], concrete_grp, bevel=0.01)
    add_box("Conc_Back", (1.84, 0.13, 1.08), (-0.12, 0.56, -0.54), mats["concrete"], concrete_grp, bevel=0.01)
    add_box("Conc_Left", (0.13, 1.80, 1.08), (-0.98, -0.29, -0.54), mats["concrete"], concrete_grp, bevel=0.01)
    add_box("Conc_Right", (0.13, 1.80, 1.08), (0.74, -0.29, -0.54), mats["concrete"], concrete_grp, bevel=0.01)
    add_box("Conc_CutFront", (0.82, 0.09, 0.90), (-0.58, -1.14, -0.60), mats["concrete"], concrete_grp, bevel=0.01)
    # Extra rough aggregate pebbles on concrete floor around the mascot's feet (visible in Shot 11 close-up!)
    for idx, (gx, gy, gr) in enumerate([
        (-0.08, -0.45, 0.024), (0.06, -0.52, 0.020), (0.24, -0.40, 0.026),
        (0.16, -0.18, 0.022), (-0.02, -0.22, 0.018), (0.32, -0.28, 0.021),
        (0.08, -0.34, 0.019), (0.22, -0.56, 0.023), (-0.14, -0.36, 0.020),
    ]):
        add_sphere(f"ConcGrit_{idx}", gr, (gx, gy, -1.005), mats["concrete_rough"], concrete_grp, scale=(1.2, 0.9, 0.45), segs=8)

    # Comic pain sparks around feet during Shot 11 ("sandpaper for your feet")
    ouch_sparks = [add_box(f"OuchSpark_{i}", (0.028, 0.028, 0.135), (0, 0, -2.5), mats["red_glow"], root, bevel=0.005) for i in range(6)]

    # Beat 5: Smooth White Plaster + Turquoise Ceramic Tiles + Stone Coping
    plaster_grp = bpy.data.objects.new("PlasterAndTiles", None)
    bpy.context.scene.collection.objects.link(plaster_grp)
    plaster_grp.parent = root
    add_box("Cut_Plaster", (0.44, 0.07, 0.72), (-0.38, -1.10, -0.70), mats["plaster"], plaster_grp, bevel=0.012)
    add_box("Tile_Floor", (1.62, 1.60, 0.04), (-0.12, -0.29, -1.00), mats["tile"], plaster_grp, bevel=0.005)
    add_box("Tile_Back", (1.62, 0.04, 1.00), (-0.12, 0.49, -0.50), mats["tile"], plaster_grp, bevel=0.005)
    add_box("Tile_Left", (0.04, 1.60, 1.00), (-0.91, -0.29, -0.50), mats["tile"], plaster_grp, bevel=0.005)
    add_box("Tile_Right", (0.04, 1.60, 1.00), (0.67, -0.29, -0.50), mats["tile"], plaster_grp, bevel=0.005)
    add_box("Coping_Back", (2.46, 0.46, 0.09), (-0.02, 0.80, 0.045), mats["coping"], plaster_grp, bevel=0.012)
    add_box("Coping_Left", (0.28, 1.80, 0.09), (-1.11, -0.33, 0.045), mats["coping"], plaster_grp, bevel=0.012)
    add_box("Coping_Right", (0.42, 1.24, 0.09), (0.98, -0.05, 0.045), mats["coping"], plaster_grp, bevel=0.012)

    # Pool Water (morphs color between bright blue & murky green swamp!)
    water = add_box("Pool_Water", (1.56, 1.54, 0.84), (-0.12, -0.29, -0.50), mats["water_dynamic"], root, bevel=0.008)

    # Yellow inflatable floatie (Beat 5-8)
    floatie = add_torus("Yellow_Floatie", 0.27, 0.095, (-0.16, -0.10, -0.08), mats["mustard_gloss"], root, maj_seg=32, min_seg=18)

    # Beat 6-7: Floating swamp leaves + tiny mosquitoes
    leaves = []
    for i, (lx, ly) in enumerate([(-0.45, -0.20), (0.18, -0.55), (-0.10, 0.15), (0.35, -0.15), (-0.52, -0.68)]):
        lf = add_sphere(f"Leaf_{i}", 0.09, (lx, ly, -0.07), mats["leaf_brown"], root, scale=(1.3, 0.75, 0.12), segs=10)
        leaves.append(lf)

    mosquitoes = [add_sphere(f"Mosq_{i}", 0.032, (0, 0, -2.5), mats["eye_black"], root, scale=(1.4, 0.7, 0.7), segs=8) for i in range(5)]

    # Beat 6 (Shot 14): 3D Sun & Crescent Moon for "3 days later" Day/Night timelapse!
    sun_grp = bpy.data.objects.new("Celestial_Sun", None)
    bpy.context.scene.collection.objects.link(sun_grp)
    sun_grp.parent = root
    add_sphere("Sun_Core", 0.34, (0, 0, 0), mats["sun_glow"], sun_grp, segs=22)
    for r_idx in range(8):
        ang = r_idx * (math.pi / 4.0)
        add_box(f"Sun_Ray_{r_idx}", (0.065, 0.065, 0.20), (0.48 * math.cos(ang), 0, 0.48 * math.sin(ang)),
                mats["sun_glow"], sun_grp, bevel=0.01, rot=(0, -ang + math.pi / 2, 0))

    moon_grp = bpy.data.objects.new("Celestial_Moon", None)
    bpy.context.scene.collection.objects.link(moon_grp)
    moon_grp.parent = root
    add_sphere("Moon_Body", 0.32, (0, 0, 0), mats["moon_glow"], moon_grp, segs=22)
    add_sphere("Moon_Crater1", 0.070, (-0.09, -0.27, 0.07), mats["moon_crater"], moon_grp, segs=12)
    add_sphere("Moon_Crater2", 0.052, (0.08, -0.28, -0.08), mats["moon_crater"], moon_grp, segs=12)
    for s_idx, (sx, sz) in enumerate([(-0.50, 0.28), (0.46, 0.34), (0.50, -0.22)]):
        add_sphere(f"Star_{s_idx}", 0.055, (sx, 0, sz), mats["sun_glow"], moon_grp, segs=8)

    # Beat 7-8: Underground Plumbing Cutaway WITH WORKING INTERNAL ANATOMY!
    plumb = bpy.data.objects.new("PlumbingSystem", None)
    bpy.context.scene.collection.objects.link(plumb)
    plumb.parent = root

    # --- A. CUTAWAY SURFACE SKIMMER (open front window + hinged weir flap + internal mesh strainer basket!) ---
    skim_grp = bpy.data.objects.new("Skimmer_Anatomy", None)
    bpy.context.scene.collection.objects.link(skim_grp)
    skim_grp.parent = plumb
    skim_grp.location = (1.14, -0.78, -0.14)
    add_box("Skim_Back",   (0.36, 0.04, 0.38), (0.0,  0.16, 0.0),  mats["pvc_white"], skim_grp, bevel=0.008)
    add_box("Skim_Right",  (0.04, 0.36, 0.38), (0.16, 0.0,  0.0),  mats["pvc_white"], skim_grp, bevel=0.008)
    add_box("Skim_Bottom", (0.36, 0.36, 0.04), (0.0,  0.0, -0.17), mats["pvc_white"], skim_grp, bevel=0.008)
    add_box("Skim_TopRim", (0.38, 0.38, 0.035),(0.0,  0.0,  0.18), mats["pvc_blue"],  skim_grp, bevel=0.008)
    add_box("Skim_Throat_Bot", (0.28, 0.24, 0.03), (-0.24, 0.0, -0.05), mats["pvc_white"], skim_grp, bevel=0.005)
    add_box("Skim_Throat_Top", (0.28, 0.24, 0.03), (-0.24, 0.0,  0.13), mats["pvc_white"], skim_grp, bevel=0.005)
    skimmer_weir = bpy.data.objects.new("Skimmer_WeirPivot", None)
    bpy.context.scene.collection.objects.link(skimmer_weir)
    skimmer_weir.parent = skim_grp
    skimmer_weir.location = (-0.17, 0.0, -0.03)
    add_box("Weir_Flap", (0.022, 0.20, 0.14), (0.0, 0.0, 0.07), mats["pvc_blue"], skimmer_weir, bevel=0.004)
    basket = bpy.data.objects.new("Skimmer_Basket", None)
    bpy.context.scene.collection.objects.link(basket)
    basket.parent = skim_grp
    basket.location = (0.01, -0.01, -0.03)
    for bz in (-0.10, -0.03, 0.04, 0.10):
        add_torus(f"BaskRing_{bz}", 0.105, 0.009, (0, 0, bz), mats["mustard_gloss"], basket, maj_seg=20, min_seg=8)
    for r_i in range(6):
        ang = r_i * (math.pi / 3.0)
        add_cyl(f"BaskRib_{r_i}", 0.008, 0.21, (0.105 * math.cos(ang), 0.105 * math.sin(ang), 0.0), mats["mustard_gloss"], basket, segs=8)
    add_cyl("Skim_WaterLevel", 0.13, 0.02, (0.01, -0.01, 0.05), mats["water_bright"], skim_grp, segs=18)

    # PVC Pipe Run
    add_cyl("Pipe_Skimmer_Down", 0.046, 0.84, (1.14, -0.78, -0.75), mats["pvc_white"], plumb)
    add_cyl("Elbow_B1", 0.064, 0.10, (1.14, -0.78, -0.44), mats["pvc_blue"], plumb)
    add_cyl("Elbow_B2", 0.064, 0.10, (1.14, -0.78, -1.16), mats["pvc_blue"], plumb)
    add_cyl("Pipe_Skim_Pump", 0.046, 0.42, (1.14, -0.99, -1.16), mats["pvc_white"], plumb, rot=(math.pi / 2, 0, 0))
    add_cyl("Pipe_Pump_Front", 0.046, 0.72, (0.72, -1.24, -1.18), mats["pvc_white"], plumb, rot=(0, math.pi / 2, 0))
    add_cyl("Pipe_Ret_Up", 0.046, 0.60, (0.38, -1.24, -0.89), mats["pvc_white"], plumb)
    add_cyl("Elbow_B3", 0.064, 0.10, (0.38, -1.24, -1.18), mats["pvc_blue"], plumb)
    add_cyl("Elbow_B4", 0.064, 0.10, (0.38, -1.24, -0.60), mats["pvc_blue"], plumb)
    # Horizontal stub connecting Elbow_B4 straight into the visible front cutaway water face!
    add_cyl("Pipe_Ret_IntoPool", 0.044, 0.22, (0.38, -1.15, -0.60), mats["pvc_white"], plumb, rot=(math.pi / 2, 0, 0))

    # --- B. CUTAWAY PUMP WITH SPINNING IMPELLER ROTOR ---
    add_box("Pump_Base", (0.68, 0.46, 0.07), (1.14, -1.24, -1.22), mats["dark_metal"], plumb, bevel=0.01)
    pump_motor = add_cyl("Pump_Motor", 0.11, 0.24, (0.94, -1.24, -1.06), mats["dark_metal"], plumb, rot=(0, math.pi / 2, 0))
    add_torus("Pump_Volute_Rim", 0.115, 0.022, (0.96, -1.35, -1.06), mats["pvc_blue"], plumb, rot=(math.pi / 2, 0, 0), maj_seg=24, min_seg=10)
    add_cyl("Pump_Chamber_Back", 0.11, 0.03, (0.96, -1.32, -1.06), mats["rebar"], plumb, rot=(math.pi / 2, 0, 0), segs=20)
    pump_impeller = bpy.data.objects.new("Pump_Impeller", None)
    bpy.context.scene.collection.objects.link(pump_impeller)
    pump_impeller.parent = plumb
    pump_impeller.location = (0.96, -1.355, -1.06)
    add_cyl("Impeller_Hub", 0.032, 0.04, (0, 0, 0), mats["mustard_gloss"], pump_impeller, rot=(math.pi / 2, 0, 0), segs=14)
    for b_i in range(6):
        ang = b_i * (math.pi / 3.0)
        add_box(f"Imp_Blade_{b_i}", (0.018, 0.026, 0.085),
                (0.055 * math.cos(ang), 0.0, 0.055 * math.sin(ang)),
                mats["mustard_gloss"], pump_impeller, bevel=0.003, rot=(0, -ang + math.pi / 2, 0))

    # --- C. CUTAWAY SAND FILTER TANK (clean stacked strata: gravel -> golden sand -> dirty water!) ---
    filt_grp = bpy.data.objects.new("SandFilter_Anatomy", None)
    bpy.context.scene.collection.objects.link(filt_grp)
    filt_grp.parent = plumb
    filt_grp.location = (1.30, -1.18, -0.94)
    add_sphere("Filter_Shell_Back", 0.21, (0.02, 0.06, 0.0), mats["sand_tank"], filt_grp, scale=(1.02, 0.85, 1.24))
    add_cyl("Filter_Layer_Gravel", 0.160, 0.08, (-0.01, -0.05, -0.14), mats["gravel"], filt_grp, segs=22)
    add_cyl("Filter_Layer_Sand",   0.168, 0.15, (-0.01, -0.05, -0.02), mats["filter_sand"], filt_grp, segs=22)
    add_cyl("Filter_Layer_Dirty",  0.156, 0.08, (-0.01, -0.05,  0.10), mats["swamp_green"], filt_grp, segs=22)
    add_cyl("Filter_Standpipe", 0.024, 0.30, (-0.01, -0.14, -0.02), mats["water_bright"], filt_grp, segs=12)
    filt_dirty_beads = [add_sphere(f"FDirty_{i}", 0.022, (0, 0, -2.5), mats["leaf_brown"], filt_grp, segs=8) for i in range(6)]
    filt_clean_beads = [add_sphere(f"FClean_{i}", 0.024, (0, 0, -2.5), mats["water_bright"], filt_grp, segs=8) for i in range(6)]

    # Filter neck + Pressure Gauge with clearly visible front-mounted red needle!
    add_cyl("Filter_Neck", 0.075, 0.14, (1.30, -1.18, -0.66), mats["dark_metal"], plumb)
    add_cyl("Gauge_Body", 0.082, 0.030, (1.30, -1.18, -0.53), mats["pvc_white"], plumb, rot=(math.pi / 2, 0, 0.35))
    add_torus("Gauge_Rim", 0.082, 0.010, (1.306, -1.196, -0.53), mats["dark_metal"], plumb, rot=(math.pi / 2, 0, 0.35), maj_seg=22, min_seg=8)
    needle = bpy.data.objects.new("Gauge_NeedlePivot", None)
    bpy.context.scene.collection.objects.link(needle)
    needle.parent = plumb
    needle.location = (1.309, -1.204, -0.53)
    needle.rotation_euler = Euler((0, 0, 0.35), "XYZ")
    add_box("Gauge_Needle", (0.013, 0.008, 0.064), (0.0, 0.0, 0.026), mats["red_glow"], needle, bevel=0.002)
    add_sphere("Gauge_Pin", 0.015, (0.0, 0.0, 0.0), mats["dark_metal"], needle, segs=12)

    # --- D. RETURN JET EYEBALL NOZZLE + HIGH-VELOCITY JET RINGS (mounted on visible front cutaway!) ---
    add_torus("Return_Eyeball_Rim", 0.068, 0.018, (0.38, -1.07, -0.60), mats["pvc_blue"], plumb, rot=(math.pi / 2, 0, 0), maj_seg=20, min_seg=10)
    add_cyl("Return_Orifice", 0.044, 0.05, (0.38, -1.05, -0.60), mats["water_bright"], plumb, rot=(math.pi / 2, 0, 0), segs=16)
    jet_rings = [add_torus(f"JetRing_{i}", 0.055, 0.014, (0, 0, -2.5), mats["water_bright"], root, rot=(0, math.pi / 2, 0), maj_seg=20, min_seg=8) for i in range(5)]

    flow_beads = [add_sphere(f"Flow_{i}", 0.044, (0, 0, -2.5), mats["water_bright"], plumb, segs=10) for i in range(8)]
    bubbles = [add_sphere(f"Bub_{i}", 0.026 + (i % 3) * 0.011, (0, 0, -2.5), mats["plaster"], root, segs=10) for i in range(24)]

    # Hose coil & stream drops (Beat 1 & 5)
    hose_coil = bpy.data.objects.new("HoseCoil", None)
    bpy.context.scene.collection.objects.link(hose_coil)
    hose_coil.parent = root
    hose_coil.location = (-0.58, 0.85, 0.11)
    for r in (0.26, 0.19, 0.12):
        add_torus(f"HoseRing_{r}", r, 0.030, (0, 0, 0), mats["hose_green"], hose_coil, maj_seg=24, min_seg=10)
    stream_drops = [add_sphere(f"Stream_{i}", 0.038, (0, 0, -2.5), mats["water_bright"], root, segs=10) for i in range(14)]

    return {
        "root": root, "cutaway_cover": cutaway_cover, "left_cave_wall": left_cave_wall, "pit_plug": pit_plug, "mound": mound, "clods": clods,
        "seep_drops": seep_drops, "mud_grp": mud_grp, "rebar_grp": rebar_grp, "rebar_fr": rebar_fr,
        "concrete_grp": concrete_grp, "ouch_sparks": ouch_sparks, "plaster_grp": plaster_grp, "water": water,
        "floatie": floatie, "leaves": leaves, "mosquitoes": mosquitoes, "sun_grp": sun_grp, "moon_grp": moon_grp,
        "plumb": plumb, "skimmer_weir": skimmer_weir, "pump_motor": pump_motor, "pump_impeller": pump_impeller,
        "filt_dirty_beads": filt_dirty_beads, "filt_clean_beads": filt_clean_beads,
        "needle": needle, "flow_beads": flow_beads, "jet_rings": jet_rings,
        "bubbles": bubbles, "hose_coil": hose_coil, "stream_drops": stream_drops,
    }


def build_mascot(mats):
    mroot = bpy.data.objects.new("HOWBOXLAB_Mascot", None)
    bpy.context.scene.collection.objects.link(mroot)
    mroot.location = (0.35, 0.82, 0.09)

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
    bpy.ops.object.text_add(location=(0.22, -0.128, 0.064), rotation=(math.pi / 2, 0, -0.28))
    txt = bpy.context.active_object
    txt.data.body = "HOWBOXLAB"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 0.024
    txt.data.extrude = 0.002
    txt.data.materials.append(mats["leather"])
    txt.parent = torso

    # Seamlessly connected Left Arm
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
    shovel_hand.rotation_euler = Euler((0.45, 0.1, 0), "XYZ")
    add_cyl("SH_Handle", 0.022, 0.78, (0, 0, 0.02), mats["wood"], shovel_hand)
    add_box("SH_Blade", (0.17, 0.025, 0.23), (0, 0, -0.42), mats["rebar"], shovel_hand, bevel=0.008)

    nozzle = bpy.data.objects.new("HoseNozzle", None)
    bpy.context.scene.collection.objects.link(nozzle)
    nozzle.parent = arm_l
    nozzle.location = p2_l
    nozzle.rotation_euler = Euler((1.15, 0.0, 0.0), "XYZ")
    add_cyl("Nozzle_Pipe", 0.036, 0.24, (0, 0, -0.02), mats["hose_green"], nozzle)
    nozzle_tip = add_cyl("Nozzle_Tip", 0.044, 0.07, (0, 0, -0.14), mats["mustard_gloss"], nozzle)

    cup = bpy.data.objects.new("TeaCup", None)
    bpy.context.scene.collection.objects.link(cup)
    cup.parent = arm_l
    cup.location = p2_l
    add_cyl("Cup_Body", 0.055, 0.14, (0, -0.02, 0.05), mats["mustard_gloss"], cup)
    add_cyl("Cup_Straw", 0.010, 0.12, (0.015, -0.02, 0.15), mats["red_accent"], cup, rot=(0.2, 0, 0))

    # Seamlessly connected Right Arm
    arm_r = bpy.data.objects.new("Arm_R_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (0.20, 0.0, 0.37)
    p0_r, p1_r, p2_r = (0, 0, 0), (0.09, -0.02, -0.11), (0.18, -0.06, -0.26)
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
        add_sphere(f"Eye_{sx}", 0.026, (sx, -0.215, 0.22), mats["eye_black"], head, segs=14)
        add_sphere(f"Catch_{sx}", 0.008, (sx + 0.009, -0.238, 0.231), mats["plaster"], head, segs=10)
    smile = add_torus("Smile", 0.052, 0.009, (0, -0.218, 0.155), mats["hair_brown"], head,
                      rot=(math.pi / 2 - 0.15, 0, 0), maj_seg=18, min_seg=10)
    smile.scale = (1.0, 0.6, 0.7)

    add_sphere("Hair_Base", 0.248, (0, 0.02, 0.26), mats["hair_brown"], head, scale=(1.01, 0.98, 0.92))
    for i, bx in enumerate((-0.11, -0.04, 0.04, 0.11)):
        add_sphere(f"Bang_{i}", 0.055, (bx, -0.20, 0.32), mats["hair_brown"], head, scale=(0.8, 0.5, 1.1))
    add_sphere("Beanie_Dome", 0.258, (0, 0.01, 0.34), mats["mustard_matte"], head, scale=(1.02, 1.0, 0.85))
    add_torus("Beanie_Cuff", 0.235, 0.058, (0, 0.0, 0.33), mats["mustard_matte"], head, rot=(0.08, 0, 0))

    return {
        "root": mroot, "legs": legs, "torso": torso, "head": head,
        "arm_l": arm_l, "arm_r": arm_r,
        "shovel_hand": shovel_hand, "nozzle": nozzle, "nozzle_tip": nozzle_tip, "cup": cup,
    }


def setup_eevee_studio(width):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 20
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
        return lo, ld

    _, key_ld = add_area("Key_Light", (5.0, -5.5, 6.8), (0.0, -0.2, -0.2), energy=980, size=4.2, color="#FFF4E2")
    _, fill_ld = add_area("Fill_Light", (-5.5, -3.8, 3.8), (0.0, -0.2, -0.2), energy=340, size=5.2, color="#EEF4FF")
    _, rim_ld = add_area("Rim_Light", (-1.5, 5.2, 4.5), (0.0, 0.2, 0.3), energy=260, size=3.4, color="#FFEED6")

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 54.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam, {"key": key_ld, "fill": fill_ld, "rim": rim_ld, "bg": bg}


def camera_at(t):
    """Multi-shot cinema director synced to real vo_pilot1_full.wav speech segments (1440 frames @ 24fps)."""
    if t < 2.10:
        # Shot 1 (0.00-2.10s): High Drone Establishing Fly-In as mascot walks in (Seg 1: 0.05-1.85s)
        k = smoothstep(0.0, 2.10, t)
        az = mix(0.86, 0.46, k)
        elev = mix(0.76, 0.48, k)
        dist = mix(12.2, 9.4, k)
        tx, ty, tz = mix(-0.15, 0.05, k), mix(-0.05, -0.10, k), mix(0.10, -0.05, k)
    elif t < 3.50:
        # Shot 2 (2.10-3.50s): Side-Profile Close-Up on Digging + Open Isometric Cutaway (Seg 2: 2.40-3.20s)
        k = (t - 2.10) / 1.40
        az = mix(-0.18, 0.10, k)
        elev = mix(0.24, 0.30, k)
        dist = mix(6.3, 5.7, k)
        tx, ty, tz = 0.05, 0.05, -0.12
    elif t < 6.35:
        # Shot 3 (3.50-6.35s): Front-Left 3/4 Medium Shot — Filling Open Cutaway Pit (Seg 3: 3.55-6.10s)
        k = (t - 3.50) / 2.85
        az = mix(-0.66, -0.46, k)
        elev = 0.40
        dist = mix(8.0, 7.2, k)
        tx, ty, tz = -0.05, -0.15, -0.22
    elif t < 8.05:
        # Shot 4 (6.35-8.05s): Low Hero Medium Close-Up on Proud Mascot (Seg 4: 6.80-7.35s "Easy, right?")
        k = (t - 6.35) / 1.70
        az = mix(0.16, 0.28, k)
        elev = 0.22
        dist = mix(5.7, 5.3, k)
        tx, ty, tz = 0.22, 0.50, 0.48
    elif t < 10.50:
        # Shot 5 (8.05-10.50s): Tight Cutaway Cross-Section — Water Soaks Into Dirt (Seg 5-6a: 8.30-10.50s)
        k = (t - 8.05) / 2.45
        az = mix(0.46, 0.56, k)
        elev = 0.22
        dist = mix(6.9, 6.3, k)
        tx, ty, tz = 0.00, -0.35, -0.52
    elif t < 13.50:
        # Shot 6 (10.50-13.50s): Dramatic High-Angle Reverse Shot — Walls Cave In + Shocked Mascot (Seg 6b: 10.50-12.75s)
        k = (t - 10.50) / 3.00
        az = mix(-0.48, -0.32, k)
        elev = 0.56
        dist = mix(7.8, 8.4, k)
        shake = 0.045 * math.sin(t * 42.0) * smoothstep(10.5, 10.8, t) * (1.0 - smoothstep(11.6, 12.1, t))
        tx, ty, tz = -0.05 + shake, -0.10, -0.20 + shake * 0.5
    elif t < 16.20:
        # Shot 7 (13.50-16.20s): Low-Angle Hero Drop Shot — Steel Rebar Cage Drops In (Seg 7a: 13.90-16.20s)
        k = (t - 13.50) / 2.70
        az = mix(0.68, 0.54, k)
        elev = mix(0.24, 0.34, k)
        dist = mix(7.4, 6.9, k)
        tx, ty, tz = -0.05, -0.25, -0.32
    elif t < 18.55:
        # Shot 8 (16.20-18.55s): Opposite-Side Close-Up — Concrete Shell Rises From Floor (Seg 7b: 16.20-18.35s)
        k = (t - 16.20) / 2.35
        az = mix(-0.42, -0.22, k)
        elev = 0.34
        dist = mix(6.7, 6.2, k)
        tx, ty, tz = -0.08, -0.28, -0.42
    elif t < 20.00:
        # Shot 9 (18.55-20.00s): High Overhead 3/4 Check-In (Seg 8: 18.90-19.40s "Problem solved?")
        k = (t - 18.55) / 1.45
        az = mix(0.24, 0.34, k)
        elev = 0.64
        dist = mix(8.3, 7.8, k)
        tx, ty, tz = 0.05, 0.05, -0.15
    elif t < 21.85:
        # Shot 10 (20.00-21.85s): Medium Shot Into Open Pit — Mascot Hops Onto Raw Concrete (Seg 9a: 20.25-21.85s)
        k = (t - 20.00) / 1.85
        az = mix(0.42, 0.36, k)
        elev = 0.35
        dist = mix(6.8, 6.1, k)
        tx, ty, tz = 0.08, -0.28, -0.52
    elif t < 24.65:
        # Shot 11 (21.85-24.65s): TIGHT LOW CLOSE-UP on Shoes, Rough Concrete Pebbles & Pain Bursts (Seg 9b: 21.85-24.10s)
        k = (t - 21.85) / 2.80
        az = mix(0.30, 0.42, k)
        elev = 0.14
        dist = mix(3.15, 2.95, k)
        tx, ty, tz = 0.12, -0.32, -0.88
    elif t < 28.80:
        # Shot 12 (24.65-28.80s): Sweeping Diagonal Cutaway Close-Up — Plaster & Tiles Rise From Floor (Seg 10: 25.05-28.40s)
        k = (t - 24.65) / 4.15
        az = mix(-0.36, 0.22, k)
        elev = 0.38
        dist = mix(6.8, 6.4, k)
        tx, ty, tz = -0.08, -0.25, -0.36
    elif t < 33.20:
        # Shot 13 (28.80-33.20s): Sunny Resort Wide Hero — Mascot Swims/Relaxes in Floatie (Fake Happy Ending! Seg 11-13)
        k = (t - 28.80) / 4.40
        az = mix(0.48, 0.32, k)
        elev = mix(0.48, 0.40, k)
        dist = mix(8.8, 7.6, k)
        tx, ty, tz = -0.05, -0.12, -0.06
    elif t < 36.70:
        # Shot 14 (33.20-36.70s): Sky-Framed Timelapse — Sun & Moon Alternate 3 Full Day/Night Cycles! (Seg 14-15)
        k = (t - 33.20) / 3.50
        az = mix(0.24, 0.34, k)
        elev = 0.16
        dist = mix(10.2, 9.8, k)
        tx, ty, tz = 0.0, -0.05, 0.68
    elif t < 39.25:
        # Shot 15 (36.70-39.25s): Tight Close-Up on Murky Green Mosquito Swamp + Disgusted Mascot (Seg 16: 35.40-38.70s)
        k = (t - 36.70) / 2.55
        az = mix(-0.30, -0.16, k)
        elev = 0.44
        dist = mix(6.1, 5.6, k)
        tx, ty, tz = -0.04, -0.08, 0.14
    elif t < 43.30:
        # Shot 16 (39.25-43.30s): Hero Underground Cutaway Reveal (Earth Slides Open! Seg 17: 39.70-43.00s)
        k = (t - 39.25) / 4.05
        az = mix(0.58, 0.44, k)
        elev = 0.34
        dist = mix(8.8, 7.9, k)
        tx, ty, tz = 0.22, -0.35, -0.45
    elif t < 45.65:
        # Shot 17A (43.30-45.65s): TIGHT CLOSE-UP on Cutaway Surface Skimmer Anatomy! (Seg 18: 43.65-45.50s)
        k = (t - 43.30) / 2.35
        az = mix(0.44, 0.56, k)
        elev = 0.26
        dist = mix(3.35, 3.05, k)
        tx, ty, tz = 1.06, -0.78, -0.20
    elif t < 47.85:
        # Shot 17B (45.65-47.85s): TIGHT CLOSE-UP on Cutaway Pump Impeller & Sand Filter Strata + Pressure Gauge! (Seg 19)
        k = (t - 45.65) / 2.20
        az = mix(0.32, 0.44, k)
        elev = 0.16
        dist = mix(3.25, 3.00, k)
        tx, ty, tz = 1.12, -1.20, -0.92
    elif t < 52.50:
        # Shot 17C (47.85-52.50s): TIGHT CLOSE-UP on Return Jet Nozzle & Clearing Bubble Current! (Seg 20-21)
        k = (t - 47.85) / 4.65
        az = mix(0.28, 0.12, k)
        elev = 0.20
        dist = mix(3.95, 4.35, k)
        tx, ty, tz = 0.18, -0.92, -0.52
    else:
        # Shot 18 (52.50-60.00s): Hero Pull-Back Finale — Mascot Chills Above Working Underground Plant (Seg 22-25)
        k = smoothstep(52.50, 58.80, t)
        az = mix(0.46, 0.34, k)
        elev = mix(0.38, 0.46, k)
        dist = mix(7.6, 9.9, k)
        tx, ty, tz = mix(0.12, 0.04, k), -0.20, mix(-0.30, -0.16, k)

    target = Vector((tx, ty, tz))
    eye = target + Vector((
        dist * math.cos(elev) * math.sin(az),
        -dist * math.cos(elev) * math.cos(az),
        dist * math.sin(elev),
    ))
    return eye, target


def apply_frame(t, cam, lights, w, mascot, water_bsdf, cover_bsdfs=None):
    eye, target = camera_at(t)
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()

    # 1. Isometric Cutaway Cover (Approved Mark #22 Combo):
    #    - 0.00-8.80s:  CLOSED & SOLID (water naturally enclosed in dug earth!)
    #    - 8.80-28.80s: CLOSED & X-RAY TRANSLUCENT (Alpha 0.26 so soil boundary stays intact while inner action is clearly visible!)
    #    - 28.80-39.25s: CLOSED & SOLID (finished-pool swim fakeout & 3-day timelapse)
    #    - 39.25-60.00s: FULLY OPEN Hero Underground Cutaway (Skimmer, Pump, Filter, Return Jets)
    xray_p = smoothstep(8.75, 9.30, t) * (1.0 - smoothstep(28.50, 29.20, t))
    if cover_bsdfs:
        alpha_val = mix(1.0, 0.26, xray_p)
        for cb in cover_bsdfs:
            cb.inputs["Alpha"].default_value = alpha_val

    open_late = smoothstep(39.25, 40.40, t)
    if open_late >= 0.99:
        w["cutaway_cover"].scale = (0.0, 0.0, 0.0)
    else:
        w["cutaway_cover"].location.z = -1.95 * open_late
        w["cutaway_cover"].scale = (1.0, 1.0, max(0.01, 1.0 - open_late))

    # 1b. Real Collapsing Left Pit Wall Slab (Mark #23 — wall visibly slumps & drops into pit at 10.2-13.2s!)
    cave_p = smoothstep(10.20, 11.75, t) * (1.0 - smoothstep(13.25, 13.85, t))
    w["left_cave_wall"].location = (-1.19 + 0.34 * cave_p, -0.36, -0.46 * cave_p)
    w["left_cave_wall"].rotation_euler = Euler((0.0, 0.48 * cave_p, 0.0), "XYZ")

    # 2. Beat 1 digging plug & dirt mound
    dig_p = smoothstep(2.15, 3.40, t)
    w["pit_plug"].location.z = -1.10 * dig_p
    w["pit_plug"].scale = (1.0, 1.0, max(0.001, 1.0 - dig_p))
    mound_vis = dig_p * (1.0 - smoothstep(13.2, 14.0, t))
    w["mound"].scale = (mound_vis, mound_vis, mound_vis)

    # 3. Beat 2 water seepage droplets through dirt strata (8.20 - 10.90s)
    seep_active = (8.20 <= t <= 10.90)
    for i, sd in enumerate(w["seep_drops"]):
        if seep_active:
            p = ((t - 8.20) * 1.15 + i / len(w["seep_drops"])) % 1.0
            sx = -0.68 + (i % 6) * 0.26
            sy = -1.12 if i < 6 else -0.85 + (i - 6) * 0.24
            if i >= 6:
                sx = 0.74
            sz = -0.96 - p * 0.74
            sd.location = (sx, sy, sz)
            s = math.sin(p * math.pi)
            sd.scale = (0.8 * s, 0.8 * s, 1.45 * s)
        else:
            sd.scale = (0, 0, 0)

    # 4. Beat 2 mud collapse debris (visible 10.5s -> cleared by 13.8s)
    mud_p = smoothstep(10.5, 11.7, t) * (1.0 - smoothstep(13.2, 13.8, t))
    w["mud_grp"].scale = (mud_p, mud_p, mud_p)
    w["mud_grp"].location.z = -0.35 * (1.0 - mud_p)

    # 5. Beat 3 rebar drops in (13.8-15.6s); front-right window opens cleanly once concrete forms (17.8s+)
    reb_p = smoothstep(13.8, 15.6, t)
    w["rebar_grp"].location.z = 1.65 * (1.0 - reb_p)
    w["rebar_grp"].scale = (1, 1, 1) if reb_p > 0.01 else (0, 0, 0)
    w["rebar_fr"].scale = (0, 0, 0) if t >= 17.8 else (1, 1, 1)

    # 6. Beat 3 concrete shell rises cleanly UPWARD from floor Z=-1.08 (16.2-18.3s) & stays forever
    conc_p = smoothstep(16.2, 18.3, t)
    if conc_p > 0.01:
        w["concrete_grp"].location.z = -1.08 * (1.0 - conc_p)
        w["concrete_grp"].scale = (1.0, 1.0, max(0.001, conc_p))
    else:
        w["concrete_grp"].scale = (0, 0, 0)

    # 7. Beat 5 plaster, ceramic tiles, & coping rise cleanly UPWARD from floor Z=-1.00 (25.0-28.3s) & stays forever
    plas_p = smoothstep(25.0, 28.3, t)
    if plas_p > 0.01:
        w["plaster_grp"].location.z = -1.00 * (1.0 - plas_p)
        w["plaster_grp"].scale = (1.0, 1.0, max(0.001, plas_p))
    else:
        w["plaster_grp"].scale = (0, 0, 0)

    # 8. Pool water height & color across all beats (origin at -0.50 after add_box location=False fix)
    fill1 = smoothstep(3.55, 5.80, t) * (1.0 - smoothstep(8.20, 10.50, t))
    fill2 = smoothstep(28.85, 30.35, t)
    w_level = max(fill1, fill2)
    if w_level > 0.01:
        w["water"].scale = (1.0, 1.0, 1.0)
        w["water"].location.z = -0.50 - 0.88 * (1.0 - w_level)
    else:
        w["water"].scale = (0, 0, 0)

    # Water color morph: clean turquoise (#38C8E8) -> green swamp (#4E7B2C) at 34.0-36.6s -> crystal clear at 48.2-51.5s!
    swamp_p = smoothstep(34.0, 36.6, t) * (1.0 - smoothstep(48.2, 51.5, t))
    water_bsdf.inputs["Base Color"].default_value = (*lerp_hex_linear("#38C8E8", "#4E7B2C", swamp_p), 1.0)

    # 9. Yellow floatie (pops in at 29.7s, bobs gently; mascot swims in it at 30.25-33.20s AND 52.50-60.00s!)
    fl_p = smoothstep(29.7, 30.25, t)
    w["floatie"].scale = (fl_p, fl_p, fl_p)
    w["floatie"].location = (
        -0.16 + 0.04 * math.sin(t * 1.2),
        -0.10 + 0.03 * math.cos(t * 0.9),
        -0.08 + 0.022 * math.sin(t * 2.8),
    )
    w["floatie"].rotation_euler = Euler((0.05 * math.sin(t * 2.0), 0.05 * math.cos(t * 1.8), t * 0.28), "XYZ")

    # 10. 3D Sun & Moon 3-Day Timelapse Cycle (33.20 - 36.70s = 3 full Day/Night cycles!)
    if 33.20 <= t <= 36.70:
        fade_cel = smoothstep(33.20, 33.45, t) * (1.0 - smoothstep(36.45, 36.70, t))
        day_angle = ((t - 33.30) / 1.10) * (2.0 * math.pi)
        arc_rx, arc_rz = 1.28, 0.92
        cx, cy, cz = -0.05, 0.55, 1.32
        sx = cx + arc_rx * math.cos(day_angle)
        sz = cz + arc_rz * math.sin(day_angle)
        mx = cx - arc_rx * math.cos(day_angle)
        mz = cz - arc_rz * math.sin(day_angle)

        sun_vis = fade_cel * smoothstep(-0.15, 0.22, math.sin(day_angle))
        moon_vis = fade_cel * smoothstep(-0.15, 0.22, -math.sin(day_angle))

        w["sun_grp"].location = (sx, cy, sz)
        w["sun_grp"].scale = (sun_vis, sun_vis, sun_vis)
        w["sun_grp"].rotation_euler = Euler((0, t * 2.5, 0), "XYZ")

        w["moon_grp"].location = (mx, cy, mz)
        w["moon_grp"].scale = (moon_vis, moon_vis, moon_vis)

        night_k = fade_cel * smoothstep(0.15, -0.55, math.sin(day_angle))
        lights["key"].energy = mix(980.0, 260.0, night_k)
        lights["key"].color = lerp_hex_linear("#FFF4E2", "#6A94FF", night_k)
        lights["bg"].inputs["Color"].default_value = (*lerp_hex_linear("#FFF6E8", "#182747", night_k), 1.0)
        lights["bg"].inputs["Strength"].default_value = mix(0.72, 0.42, night_k)
    else:
        w["sun_grp"].scale = (0, 0, 0)
        w["moon_grp"].scale = (0, 0, 0)
        lights["key"].energy = 980.0
        lights["key"].color = srgb_to_linear("#FFF4E2")
        lights["bg"].inputs["Color"].default_value = (*srgb_to_linear("#FFF6E8"), 1.0)
        lights["bg"].inputs["Strength"].default_value = 0.72

    # 11. Swamp leaves (fall at 34.4s, get sucked past weir flap & trapped swirling INSIDE skimmer basket at 43.3-45.5s!)
    leaf_in = smoothstep(34.4, 35.8, t)
    suck_p = smoothstep(43.3, 45.0, t)
    base_leaves = [(-0.45, -0.20), (0.18, -0.55), (-0.10, 0.15), (0.35, -0.15), (-0.52, -0.68)]
    for i, lf in enumerate(w["leaves"]):
        if leaf_in > 0.01 and t < 48.0:
            if t < 43.3:
                lx, ly = base_leaves[i]
                lz = -0.06 + (1.0 - leaf_in) * 0.85
                s = leaf_in
            elif t < 45.0:
                lx = mix(base_leaves[i][0], 1.15 + 0.04 * math.cos(i * 1.4), suck_p)
                ly = mix(base_leaves[i][1], -0.79 + 0.04 * math.sin(i * 1.4), suck_p)
                lz = mix(-0.06, -0.16 - (i % 3) * 0.025, suck_p)
                s = mix(1.0, 0.65, suck_p)
            else:
                ang = t * 3.5 + i * 1.25
                lx = 1.15 + 0.055 * math.cos(ang)
                ly = -0.79 + 0.055 * math.sin(ang)
                lz = -0.19 + 0.02 * math.sin(t * 5.0 + i)
                s = 0.65 * (1.0 - smoothstep(46.8, 47.8, t))
            lf.location = (lx, ly, lz)
            lf.scale = (1.3 * s, 0.75 * s, 0.12 * s)
        else:
            lf.scale = (0, 0, 0)

    # Mosquitoes orbit during swamp beat (35.0-40.8s)
    mosq_p = smoothstep(35.0, 36.0, t) * (1.0 - smoothstep(39.8, 41.0, t))
    for i, mq in enumerate(w["mosquitoes"]):
        if mosq_p > 0.01:
            ang = t * (4.6 + i * 0.75) + i * 1.3
            mq.location = (-0.12 + 0.45 * math.cos(ang), -0.25 + 0.35 * math.sin(ang), 0.18 + 0.12 * math.sin(t * 8 + i))
            mq.scale = (1.4 * mosq_p, 0.7 * mosq_p, 0.7 * mosq_p)
        else:
            mq.scale = (0, 0, 0)

    # 12. Underground Plumbing & Working Mechanical Anatomy (visible 39.25s+)
    plumb_vis = smoothstep(39.25, 39.75, t)
    w["plumb"].scale = (1, 1, 1) if plumb_vis > 0.05 else (0, 0, 0)

    weir_tilt = 0.48 + 0.22 * math.sin(t * 7.5) if t >= 43.0 else 0.05
    w["skimmer_weir"].rotation_euler = Euler((0, weir_tilt, 0), "XYZ")

    pump_on = (t >= 45.0)
    w["pump_motor"].location.z = -1.06 + (0.005 * math.sin(t * 44.0) if pump_on else 0.0)
    w["pump_impeller"].rotation_euler = Euler((0, (t - 45.0) * 16.0 if pump_on else 0.0, 0), "XYZ")
    needle_ang = -0.35 + 1.05 * (0.5 + 0.5 * math.sin(t * 5.2)) if pump_on else -0.75
    w["needle"].rotation_euler = Euler((0, needle_ang, 0.35), "XYZ")

    for i, db in enumerate(w["filt_dirty_beads"]):
        if t >= 45.4:
            p = ((t * 0.85) + i / len(w["filt_dirty_beads"])) % 1.0
            ang = i * 1.05 + t * 1.5
            db.location = (-0.01 + 0.08 * math.cos(ang), -0.155, mix(0.14, 0.02, p))
            s = math.sin(p * math.pi)
            db.scale = (s, s, s)
        else:
            db.scale = (0, 0, 0)
    for i, cb in enumerate(w["filt_clean_beads"]):
        if t >= 45.6:
            p = ((t * 0.95) + i / len(w["filt_clean_beads"])) % 1.0
            ang = i * 1.05 - t * 1.8
            cb.location = (-0.01 + 0.06 * math.cos(ang), -0.16, mix(-0.04, -0.18, p))
            s = math.sin(p * math.pi)
            cb.scale = (s, s, s)
        else:
            cb.scale = (0, 0, 0)

    path_pts = [
        Vector((1.14, -0.78, -0.28)), Vector((1.14, -0.78, -1.16)),
        Vector((1.14, -1.24, -1.18)), Vector((0.38, -1.24, -1.18)), Vector((0.38, -1.24, -0.60)),
    ]
    for i, bead in enumerate(w["flow_beads"]):
        if t >= 45.0:
            p = ((t * 0.65) + i / len(w["flow_beads"])) % 1.0
            seg = p * (len(path_pts) - 1)
            idx = min(int(seg), len(path_pts) - 2)
            bead.location = path_pts[idx].lerp(path_pts[idx + 1], seg - idx)
            bead.scale = (1, 1, 1)
        else:
            bead.scale = (0, 0, 0)

    # Return jet high-velocity stream rings + sparkling bubbles cleanly INSIDE the front cutaway water window!
    for i, jr in enumerate(w["jet_rings"]):
        if t >= 47.8:
            phase = ((t * 1.45) + i / len(w["jet_rings"])) % 1.0
            jr.location = (0.35 - phase * 0.38, -1.07, -0.60 + (phase ** 1.15) * 0.40)
            jr.rotation_euler = Euler((0, math.pi / 2 - 0.62 * phase, 0), "XYZ")
            sc_r = 0.55 + phase * 0.92
            jr.scale = (sc_r, sc_r, sc_r)
        else:
            jr.scale = (0, 0, 0)

    for i, bub in enumerate(w["bubbles"]):
        if t >= 47.8:
            phase = ((t * 1.10) + i / len(w["bubbles"])) % 1.0
            bx = 0.36 - phase * 0.44 + 0.04 * math.sin(i * 2.1 + phase * 8.0)
            by = -1.075 - 0.015 * math.sin(i * 1.3)
            bz = -0.60 + (phase ** 1.15) * 0.48 + 0.03 * math.cos(i * 1.7 + phase * 6.0)
            bub.location = (bx, by, bz)
            s = math.sin(phase * math.pi)
            bub.scale = (s, s, s)
        else:
            bub.scale = (0, 0, 0)

    # 13. Mascot location, walking, swimming joke, ouch close-up, & acting!
    is_walk_in = t < 2.05
    is_dig = 2.05 <= t < 3.50
    is_fill = (3.50 <= t < 6.35) or (28.80 <= t < 30.20)
    is_proud = (6.35 <= t < 8.05) or (18.55 <= t < 20.00)
    is_ouch = 20.15 <= t < 24.65
    is_swim_joke = 30.20 <= t < 33.20
    is_timelapse_away = 33.20 <= t < 36.70
    is_relax_end = t >= 52.50

    mascot["root"].scale = (0, 0, 0) if is_timelapse_away else (1, 1, 1)
    mascot["shovel_hand"].scale = (1, 1, 1) if (is_walk_in or is_dig) else (0, 0, 0)
    mascot["nozzle"].scale = (1, 1, 1) if is_fill else (0, 0, 0)
    mascot["cup"].scale = (1, 1, 1) if (is_swim_joke or is_relax_end) else (0, 0, 0)
    w["hose_coil"].scale = (1, 1, 1) if t < 30.4 else (0, 0, 0)

    # Reset legs default
    mascot["legs"][0].rotation_euler = Euler((0, 0, 0), "XYZ")
    mascot["legs"][1].rotation_euler = Euler((0, 0, 0), "XYZ")

    if is_walk_in:
        # Actively walks in from off-edge carrying shovel — NEVER standing still!
        wk = smoothstep(0.0, 2.02, t)
        stride = math.sin(t * 10.5)
        bounce = abs(math.cos(t * 10.5)) * 0.035
        mx = mix(-1.62, 0.35, wk)
        my = mix(0.95, 0.82, wk)
        yaw = mix(1.42, 0.30, smoothstep(1.50, 2.05, t))
        mascot["root"].location = (mx, my, 0.09 + bounce)
        mascot["root"].rotation_euler = Euler((0, 0, yaw), "XYZ")
        mascot["legs"][0].rotation_euler = Euler((0.52 * stride, 0, 0), "XYZ")
        mascot["legs"][1].rotation_euler = Euler((-0.52 * stride, 0, 0), "XYZ")
        mascot["torso"].location.z = 0.52
        mascot["torso"].rotation_euler = Euler((0.08, 0.06 * stride, 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((-0.38 - 0.18 * stride, 0, 0.12), "XYZ")
        mascot["arm_r"].rotation_euler = Euler((0.42 * stride, 0, 0), "XYZ")
        mascot["head"].rotation_euler = Euler((0.06, 0, -0.08 * stride), "XYZ")
    elif is_ouch:
        # Mascot hops down onto rough concrete floor at (0.12, -0.32) — unobstructed for tight foot close-up!
        hop = abs(math.sin((t - 20.15) * 9.5))
        mascot["root"].location = (0.12, -0.32, -0.98 + 0.13 * hop)
        mascot["root"].rotation_euler = Euler((0, 0, 0.28), "XYZ")
        mascot["legs"][0].rotation_euler = Euler((-0.72, 0, 0), "XYZ")
        mascot["legs"][1].rotation_euler = Euler((0.18 * hop, 0, 0), "XYZ")
        mascot["torso"].location.z = 0.52
        mascot["torso"].rotation_euler = Euler((0.14, 0.11 * math.sin(t * 14.0), 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((-0.95, 0, 0.52), "XYZ")
        mascot["arm_r"].rotation_euler = Euler((-0.95, 0, -0.52), "XYZ")
        mascot["head"].rotation_euler = Euler((0.26, 0, 0.16 * math.sin(t * 16.0)), "XYZ")
    elif is_swim_joke or is_relax_end:
        # Mascot lounges happily in the yellow inflatable ring with iced tea!
        mascot["root"].location = (
            w["floatie"].location.x,
            w["floatie"].location.y,
            w["floatie"].location.z - 0.52,
        )
        mascot["root"].rotation_euler = Euler((0.08, 0, 0.30), "XYZ")
        mascot["legs"][0].rotation_euler = Euler((0.28 * math.sin(t * 6.0), 0, 0), "XYZ")
        mascot["legs"][1].rotation_euler = Euler((-0.28 * math.sin(t * 6.0), 0, 0), "XYZ")
        mascot["torso"].location.z = 0.52
        mascot["torso"].rotation_euler = Euler((-0.18, 0, 0), "XYZ")
        mascot["arm_l"].rotation_euler = Euler((-0.55 + 0.12 * math.sin(t * 2.8), 0, 0.15), "XYZ")
        mascot["arm_r"].rotation_euler = Euler((-0.35 + 0.10 * math.cos(t * 3.0), 0, -0.25), "XYZ")
        mascot["head"].rotation_euler = Euler((-0.05, 0, 0.09 * math.sin(t * 2.0)), "XYZ")
    else:
        # Standing on back deck edge overlooking the pool
        mascot["root"].location = (0.35, 0.82, 0.09)
        mascot["root"].rotation_euler = Euler((0, 0, 0.30), "XYZ")
        if is_dig:
            swing = math.sin((t - 2.05) * math.pi * 2.65)
            mascot["torso"].location.z = 0.52 - 0.03 * max(0, swing)
            mascot["torso"].rotation_euler = Euler((0.18 + 0.15 * max(0, swing), 0, 0), "XYZ")
            mascot["arm_l"].rotation_euler = Euler((-0.35 + 0.68 * swing, 0, 0.15 * swing), "XYZ")
            mascot["arm_r"].rotation_euler = Euler((0.08, 0, 0), "XYZ")
            mascot["head"].rotation_euler = Euler((0.26 + 0.08 * swing, 0, 0), "XYZ")
        elif is_fill:
            mascot["torso"].location.z = 0.52 + 0.012 * math.sin(t * 4.0)
            mascot["torso"].rotation_euler = Euler((0.06, 0, 0), "XYZ")
            mascot["arm_l"].rotation_euler = Euler((0.22 + 0.05 * math.sin(t * 5.0), 0, 0.10 * math.sin(t * 3.0)), "XYZ")
            mascot["arm_r"].rotation_euler = Euler((0.0, 0, 0), "XYZ")
            mascot["head"].rotation_euler = Euler((0.22, 0, -0.05), "XYZ")
        elif is_proud:
            mascot["torso"].location.z = 0.52 + 0.015 * math.sin(t * 5.0)
            mascot["torso"].rotation_euler = Euler((-0.06, 0, 0), "XYZ")
            mascot["arm_l"].rotation_euler = Euler((0.15, 0, -0.45), "XYZ")
            mascot["arm_r"].rotation_euler = Euler((0.15, 0, 0.45), "XYZ")
            mascot["head"].rotation_euler = Euler((0.04 + 0.08 * math.sin(t * 4.5), 0, 0.06), "XYZ")
        elif (10.5 <= t < 13.5) or (36.70 <= t < 39.25):
            # Shocked / disgusted recoil (walls cave in or green swamp!)
            mascot["torso"].location.z = 0.52
            mascot["torso"].rotation_euler = Euler((-0.14, 0, 0), "XYZ")
            mascot["arm_l"].rotation_euler = Euler((-1.15, 0, 0.35), "XYZ")
            mascot["arm_r"].rotation_euler = Euler((-1.15, 0, -0.35), "XYZ")
            mascot["head"].rotation_euler = Euler((0.10, 0, 0.14 * math.sin(t * 10.0)), "XYZ")
        else:
            mascot["torso"].location.z = 0.52 + 0.012 * math.sin(t * 3.0)
            mascot["torso"].rotation_euler = Euler((0.05, 0, 0), "XYZ")
            mascot["arm_l"].rotation_euler = Euler((0.14 * math.sin(t * 3.0), 0, 0.08 * math.sin(t * 2.4)), "XYZ")
            mascot["arm_r"].rotation_euler = Euler((0.05 * math.cos(t * 2.5), 0, 0), "XYZ")
            mascot["head"].rotation_euler = Euler((0.18 + 0.05 * math.sin(t * 2.2), 0, 0.08 * math.sin(t * 1.4)), "XYZ")

    # Pain sparks bursting around mascot's shoes on each hop during Shot 11!
    for i, sp in enumerate(w["ouch_sparks"]):
        if 21.85 <= t < 24.65:
            pulse = ((t - 21.85) * 3.0) % 1.0
            ang = i * (math.pi / 3.0) + 0.35
            rad = 0.13 + pulse * 0.19
            sp.location = (0.12 + rad * math.cos(ang), -0.32 + rad * math.sin(ang), -0.92 + pulse * 0.12)
            sp.rotation_euler = Euler((0.65 * math.sin(ang), -0.65 * math.cos(ang), ang), "XYZ")
            s = math.sin(pulse * math.pi)
            sp.scale = (s, s, s)
        else:
            sp.scale = (0, 0, 0)

    # Flying dirt clods during Beat 1 digging (arcs from pit onto permanent left mound!)
    for i, c in enumerate(w["clods"]):
        if is_dig:
            p = ((t - 2.05) * 1.45 + i / len(w["clods"])) % 1.0
            c.location = (mix(-0.15, -1.30, p), mix(-0.30, 0.15, p) + 0.10 * math.sin(i * 2.1), -0.05 + math.sin(p * math.pi) * 0.65)
            s = math.sin(p * math.pi)
            c.scale = (s, s, s)
        else:
            c.scale = (0, 0, 0)

    # Arching water stream from nozzle tip during Beat 1 & Beat 5 filling
    bpy.context.view_layer.update()
    start_pt = mascot["nozzle_tip"].matrix_world.translation.copy()
    end_pt = Vector((-0.18, -0.35, -0.60 + 0.52 * w_level))
    for i, d in enumerate(w["stream_drops"]):
        if is_fill:
            p = ((t * 2.4) + i / len(w["stream_drops"])) % 1.0
            pos = start_pt.lerp(end_pt, p)
            pos.z += math.sin(p * math.pi) * 0.22
            d.location = pos
            d.scale = (1.0, 1.35, 1.0)
        else:
            d.scale = (0, 0, 0)


def export_tracking(out_json):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1280
    sc.render.resolution_percentage = 100
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 54.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    anchors = {
        "ouch": Vector((0.12, -0.32, -0.82)),
        "skimmer": Vector((1.14, -0.78, -0.14)),
        "pump": Vector((1.12, -1.24, -0.98)),
        "return_jet": Vector((0.38, -1.07, -0.60)),
    }
    tracks = {k: [] for k in anchors}
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        eye, target = camera_at(t)
        cam.location = eye
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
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

    water_mat = make_mat("WaterDynamic", "#38C8E8", rough=0.07, coat=0.95, bump_scale=8.0, bump_strength=0.12)
    water_bsdf = next(n for n in water_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    # Dedicated X-Ray-capable cover materials (fade smoothly between Solid Alpha=1.0 and X-Ray Alpha=0.26)
    cover_topsoil = make_mat("CoverTopsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45)
    cover_clay = make_mat("CoverClay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35)
    cover_grass = make_mat("CoverGrass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55)
    cover_bsdfs = []
    for cm in (cover_topsoil, cover_clay, cover_grass):
        if hasattr(cm, "surface_render_method"):
            cm.surface_render_method = "BLENDED"
        cover_bsdfs.append(next(n for n in cm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"))

    mats = {
        "topsoil": make_mat("Topsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45),
        "cover_topsoil": cover_topsoil,
        "cover_clay": cover_clay,
        "cover_grass": cover_grass,
        "pit_dark": make_mat("PitDark", "#432B1A", rough=0.92, bump_scale=22.0, bump_strength=0.50),
        "mud_wet": make_mat("MudWet", "#4A311E", rough=0.32, coat=0.45, bump_scale=16.0, bump_strength=0.55),
        "clay": make_mat("Clay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35),
        "sand": make_mat("Sand", "#CCA270", rough=0.88, bump_scale=22.0, bump_strength=0.35),
        "filter_sand": make_mat("FilterSand", "#E5BC6E", rough=0.85, bump_scale=30.0, bump_strength=0.45),
        "gravel": make_mat("Gravel", "#A18C72", rough=0.90, bump_scale=40.0, bump_strength=0.55),
        "grass": make_mat("Grass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55),
        "coping": make_mat("Coping", "#E8DAC2", rough=0.52, bump_scale=12.0, bump_strength=0.12),
        "concrete": make_mat("Concrete", "#95979A", rough=0.88, bump_scale=28.0, bump_strength=0.45),
        "concrete_rough": make_mat("ConcreteRough", "#75787C", rough=0.95, bump_scale=45.0, bump_strength=0.75),
        "plaster": make_mat("Plaster", "#F7F8F9", rough=0.18, coat=0.35),
        "tile": make_tile_mat("Pool_Tile"),
        "rebar": make_mat("Rebar", "#484C52", rough=0.36, metal=0.85),
        "water_dynamic": water_mat,
        "water_bright": make_mat("WaterBright", "#6CE3FA", rough=0.06, coat=1.0, emission_hex="#4FD7F5", emission_strength=0.35),
        "swamp_green": make_mat("SwampGreen", "#4E7B2C", rough=0.25, coat=0.55),
        "hose_green": make_mat("HoseGreen", "#3D9A4B", rough=0.34, coat=0.30),
        "wood": make_mat("Wood", "#A67648", rough=0.65),
        "pvc_white": make_mat("PVC_White", "#EEF1F4", rough=0.25, coat=0.30),
        "pvc_blue": make_mat("PVC_Blue", "#2E6BE6", rough=0.24, coat=0.40),
        "dark_metal": make_mat("Dark_Metal", "#3B3E42", rough=0.42, metal=0.65),
        "sand_tank": make_mat("Sand_Tank", "#D2C4AA", rough=0.48),
        "red_accent": make_mat("Red_Accent", "#D93829", rough=0.30),
        "red_glow": make_mat("Red_Glow", "#FF442E", rough=0.20, emission_hex="#FF442E", emission_strength=2.2),
        "sun_glow": make_mat("Sun_Glow", "#FFD34E", rough=0.20, emission_hex="#FFCC33", emission_strength=3.2),
        "moon_glow": make_mat("Moon_Glow", "#DCEAFF", rough=0.30, emission_hex="#A7CBFF", emission_strength=2.4),
        "moon_crater": make_mat("Moon_Crater", "#9AB8E0", rough=0.55),
        "leaf_brown": make_mat("LeafBrown", "#7A5229", rough=0.72),
        "olive": make_mat("Olive_Overalls", "#556B45", rough=0.54),
        "cream_tee": make_mat("Cream_Tee", "#EFE6D5", rough=0.58),
        "mustard_matte": make_mat("Mustard_Beanie", "#E5AA2B", rough=0.65, bump_scale=32.0, bump_strength=0.18),
        "mustard_gloss": make_mat("Mustard_Gloss", "#F5BE32", rough=0.18, coat=0.55),
        "leather": make_mat("Leather_Satchel", "#7A4B2A", rough=0.50, bump_scale=16.0, bump_strength=0.12),
        "skin": make_mat("Vinyl_Skin", "#EEBF97", rough=0.36),
        "hair_brown": make_mat("Hair_Brown", "#5A3820", rough=0.45),
        "eye_black": make_mat("Eye_Black", "#141414", rough=0.06, coat=0.95),
    }

    w = build_world(mats)
    mascot = build_mascot(mats)
    cam, lights = setup_eevee_studio(width)
    sc = bpy.context.scene

    for f in frames:
        out_path = os.path.join(out_dir, f"{f:04d}.png")
        if os.path.exists(out_path) and not stills_mode:
            continue
        t = (f - 1) / FPS
        apply_frame(t, cam, lights, w, mascot, water_bsdf, cover_bsdfs)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
