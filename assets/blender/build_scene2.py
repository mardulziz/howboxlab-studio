"""HOWBOXLAB Ep01 — Scene 2: Hero Architectural Pool Cutaway Diorama (Blender 5.0.1 Cycles).

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_scene2.py -- <out_dir> <width> <samples> [times...]
  If times are omitted, renders all 192 frames (8.0s @ 24fps) and exports reusable .glb asset kit.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

FPS = 24
DURATION = 8.0
TOTAL_FRAMES = int(FPS * DURATION)


def parse_args():
    rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(rest) < 3:
        sys.exit("Usage: blender -b -P build_scene2.py -- <out_dir> <width> <samples> [times...]")
    out_dir = os.path.abspath(rest[0])
    width = int(rest[1])
    samples = int(rest[2])
    times = [float(a) for a in rest[3:]]
    return out_dir, width, samples, times


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def make_mat(name, hex_color, rough=0.45, metal=0.0, coat=0.0, sss=0.0, bump_scale=0.0, bump_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hex_color), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    if bump_scale > 0 and bump_strength > 0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_tile_mat(name, tile_hex="#2EB8CD", grout_hex="#E2F7FA"):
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
    brick.inputs["Color1"].default_value = (*srgb_to_linear(tile_hex), 1.0)
    brick.inputs["Color2"].default_value = (*srgb_to_linear("#25A4B8"), 1.0)
    brick.inputs["Mortar"].default_value = (*srgb_to_linear(grout_hex), 1.0)
    brick.inputs["Scale"].default_value = 10.0
    brick.inputs["Mortar Size"].default_value = 0.055
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    # Use UV coordinates so square tiles wrap cleanly on both floor AND vertical walls
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def make_water_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear("#5FE0EE"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.86
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 0.86
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m, noise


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


def add_cyl(name, r, h, loc, mat, parent=None, rot=(0, 0, 0), segs=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def add_sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1), segs=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=16, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def build_diorama(mats):
    root = bpy.data.objects.new("DioramaRoot", None)
    bpy.context.scene.collection.objects.link(root)

    # Coordinate layout (3.4 x 3.4 block, X: -1.7..1.7, Y: -1.7..1.7, Z: -1.85..0.0)
    # Pool sits at X: -0.95..0.75, Y: -1.15..0.60, Z: -1.06..0.0
    # Front-Left face (-Y): stepped rebar -> concrete -> plaster -> tile cutaway
    # Right-Front recessed bay (X: 0.78..1.68, Y: -1.68..0.60): exposed skimmer, PVC pipes, pump & sand filter!

    # 1. Layered earth base (full footprint below Z = -1.25)
    add_box("Soil_Gravel", (3.40, 3.40, 0.22), (0, 0, -1.74), mats["gravel"], root, bevel=0.01)
    add_box("Soil_Sand", (3.40, 3.40, 0.38), (0, 0, -1.44), mats["sand"], root, bevel=0.01)

    # Back earth block (cleanly BEHIND pool concrete back wall at Y=0.72 -> Y: 0.74..1.70, depth 0.96)
    add_box("Soil_Clay_Back", (3.40, 0.96, 0.70), (0, 1.22, -0.90), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_Back", (3.40, 0.96, 0.55), (0, 1.22, -0.275), mats["topsoil"], root, bevel=0.01)

    # Left earth strip (cleanly LEFT of pool concrete left wall at X=-1.06 -> X: -1.70..-1.08, width 0.62)
    add_box("Soil_Clay_Left", (0.62, 2.44, 0.70), (-1.39, -0.48, -0.90), mats["clay"], root, bevel=0.01)
    add_box("Soil_Top_Left", (0.62, 2.44, 0.55), (-1.39, -0.48, -0.275), mats["topsoil"], root, bevel=0.01)

    # Lush grass strips on top (Back & Left only, keeping Right-Front open for plumbing cutaway)
    add_box("Grass_Back", (3.42, 0.64, 0.08), (0, 1.38, 0.04), mats["grass"], root, bevel=0.025)
    add_box("Grass_Left", (0.50, 2.76, 0.08), (-1.45, -0.32, 0.04), mats["grass"], root, bevel=0.025)

    # Travertine stone coping deck around pool (non-overlapping to prevent z-fighting)
    add_box("Coping_Back", (2.68, 0.52, 0.09), (0.04, 0.88, 0.045), mats["coping"], root, bevel=0.012)
    add_box("Coping_Left", (0.30, 1.98, 0.09), (-1.12, -0.38, 0.045), mats["coping"], root, bevel=0.012)
    add_box("Coping_Right", (0.48, 1.24, 0.09), (1.06, -0.01, 0.045), mats["coping"], root, bevel=0.012)

    # 2. Pool Shell (Interior X: -0.92..0.72, Y: -1.12..0.56, Z: -1.04..0.0)
    add_box("Concrete_Floor", (1.96, 1.96, 0.16), (-0.10, -0.28, -1.14), mats["concrete"], root, bevel=0.01)
    add_box("Concrete_Back", (1.96, 0.14, 1.14), (-0.10, 0.66, -0.57), mats["concrete"], root, bevel=0.01)
    add_box("Concrete_Left", (0.14, 1.96, 1.14), (-1.01, -0.28, -0.57), mats["concrete"], root, bevel=0.01)
    add_box("Concrete_Right", (0.14, 1.96, 1.14), (0.81, -0.28, -0.57), mats["concrete"], root, bevel=0.01)

    # Square-tiled inner lining
    add_box("Tile_Floor", (1.66, 1.68, 0.04), (-0.10, -0.28, -1.04), mats["tile"], root, bevel=0.005)
    add_box("Tile_Back", (1.66, 0.04, 1.04), (-0.10, 0.57, -0.52), mats["tile"], root, bevel=0.005)
    add_box("Tile_Left", (0.04, 1.68, 1.04), (-0.92, -0.28, -0.52), mats["tile"], root, bevel=0.005)
    add_box("Tile_Right", (0.04, 1.68, 1.04), (0.72, -0.28, -0.52), mats["tile"], root, bevel=0.005)

    # 3. Stepped Architectural Cutaway Showcase on Front-Left (-Y)
    cutaway_grp = bpy.data.objects.new("CutawayShowcase", None)
    bpy.context.scene.collection.objects.link(cutaway_grp)
    cutaway_grp.parent = root

    add_box("Cut_Concrete", (0.86, 0.08, 0.92), (-0.62, -1.22, -0.62), mats["concrete"], cutaway_grp, bevel=0.01)
    add_box("Cut_Plaster", (0.48, 0.07, 0.72), (-0.42, -1.17, -0.72), mats["plaster"], cutaway_grp, bevel=0.015)
    add_box("Cut_TileStrip", (0.16, 0.06, 0.54), (-0.22, -1.13, -0.81), mats["tile"], cutaway_grp, bevel=0.008)

    # Steel rebar grid on front-left cutaway
    for i in range(6):
        rx = -0.98 + i * 0.135
        add_cyl(f"Rebar_V_{i}", 0.012, 0.82, (rx, -1.28, -0.63), mats["rebar"], cutaway_grp, segs=10)
    for j in range(6):
        rz = -1.00 + j * 0.145
        add_cyl(f"Rebar_H_{j}", 0.012, 0.74, (-0.64, -1.28, rz), mats["rebar"], cutaway_grp, rot=(0, math.pi / 2, 0), segs=10)

    # 4. Pool Water Block + Floating Yellow Ring
    water = add_box("Pool_Water", (1.60, 1.64, 0.86), (-0.10, -0.28, -0.57), mats["water"], root, bevel=0.006)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.25, minor_radius=0.09, major_segments=36, minor_segments=20, location=(-0.16, -0.05, -0.14)
    )
    floatie = bpy.context.active_object
    floatie.name = "Yellow_Floatie"
    bpy.ops.object.shade_smooth()
    floatie.data.materials.append(mats["mustard_gloss"])
    floatie.parent = root

    # 5. Exposed Underground Plumbing in Open Right-Front Cutaway Bay!
    plumb = bpy.data.objects.new("PlumbingSystem", None)
    bpy.context.scene.collection.objects.link(plumb)
    plumb.parent = root

    # Skimmer box on right deck edge
    add_box("Skimmer_Box", (0.34, 0.34, 0.34), (1.18, -0.78, -0.14), mats["pvc_white"], plumb, bevel=0.015)
    add_box("Skimmer_Water", (0.26, 0.26, 0.04), (1.18, -0.78, -0.01), mats["water"], plumb, bevel=0.004)

    # Vertical drain pipe from skimmer down to pump/filter bay
    add_cyl("Pipe_Skimmer_Down", 0.048, 0.90, (1.18, -0.78, -0.74), mats["pvc_white"], plumb)
    add_cyl("Elbow_Blue_1", 0.065, 0.10, (1.18, -0.78, -0.44), mats["pvc_blue"], plumb)
    add_cyl("Elbow_Blue_2", 0.065, 0.10, (1.18, -0.78, -1.16), mats["pvc_blue"], plumb)

    # Horizontal pipes connecting skimmer -> pump -> sand filter -> return pipe
    add_cyl("Pipe_Skimmer_To_Pump", 0.048, 0.42, (1.18, -0.98, -1.16), mats["pvc_white"], plumb, rot=(math.pi / 2, 0, 0))
    add_cyl("Pipe_Pump_To_Front", 0.048, 0.72, (0.76, -1.24, -1.18), mats["pvc_white"], plumb, rot=(0, math.pi / 2, 0))
    add_cyl("Pipe_Return_Up", 0.048, 0.62, (0.42, -1.24, -0.88), mats["pvc_white"], plumb)
    add_cyl("Elbow_Blue_3", 0.065, 0.10, (0.42, -1.24, -1.18), mats["pvc_blue"], plumb)
    add_cyl("Elbow_Blue_4", 0.065, 0.10, (0.42, -1.24, -0.60), mats["pvc_blue"], plumb)

    # Return jet nozzle inside right pool wall
    add_cyl("Return_Nozzle", 0.072, 0.14, (0.70, -0.45, -0.52), mats["pvc_white"], plumb, rot=(0, math.pi / 2, 0))

    # Miniature Pump + Sand Filter unit sitting proudly on the sand shelf (Z = -1.25)
    add_box("Pump_Base", (0.64, 0.46, 0.07), (1.18, -1.24, -1.22), mats["dark_metal"], plumb, bevel=0.01)
    pump_motor = add_cyl("Pump_Motor", 0.11, 0.28, (1.02, -1.26, -1.06), mats["dark_metal"], plumb, rot=(0, math.pi / 2, 0))
    add_sphere("Sand_Filter_Tank", 0.19, (1.32, -1.18, -0.96), mats["sand_tank"], plumb, scale=(0.95, 0.95, 1.18))
    add_cyl("Filter_Neck", 0.075, 0.14, (1.32, -1.18, -0.71), mats["dark_metal"], plumb)

    # Analog Pressure Gauge facing the front-right camera
    add_cyl("Gauge_Body", 0.075, 0.032, (1.32, -1.18, -0.58), mats["pvc_white"], plumb, rot=(math.pi / 2, 0, -0.45))
    add_cyl("Gauge_Rim", 0.082, 0.02, (1.31, -1.17, -0.58), mats["dark_metal"], plumb, rot=(math.pi / 2, 0, -0.45))
    needle = add_box("Gauge_Needle", (0.012, 0.01, 0.055), (1.33, -1.205, -0.565), mats["red_accent"], plumb, bevel=0.002, rot=(0, 0, -0.45))

    # Glowing water flow beads traveling through plumbing
    flow_beads = []
    for i in range(7):
        b = add_sphere(f"Flow_Bead_{i}", 0.044, (1.18, -0.78, -0.45 - i * 0.12), mats["flow_glow"], plumb, segs=12)
        flow_beads.append(b)

    # Aerated return jet bubbles shooting across pool
    bubbles = []
    for i in range(18):
        r = 0.020 + (i % 3) * 0.009
        bub = add_sphere(f"Jet_Bubble_{i}", r, (0.65 - i * 0.03, -0.45, -0.52), mats["bubble"], root, segs=12)
        bubbles.append(bub)

    return {
        "root": root,
        "water": water,
        "floatie": floatie,
        "pump_motor": pump_motor,
        "needle": needle,
        "flow_beads": flow_beads,
        "bubbles": bubbles,
    }


def build_mascot(mats):
    """Build the Playmobil-Slim HOWBOXLAB Explorer Mascot (Tactile Olive & Mustard)."""
    mroot = bpy.data.objects.new("HOWBOXLAB_Mascot", None)
    bpy.context.scene.collection.objects.link(mroot)
    mroot.location = (0.45, 0.88, 0.09)
    mroot.rotation_euler = Euler((0, 0, 0.35), "XYZ")

    # Legs & Shoes
    for side, sx in [("L", -0.10), ("R", 0.10)]:
        add_box(f"Shoe_{side}", (0.14, 0.22, 0.10), (sx, -0.03, 0.05), mats["leather"], mroot, bevel=0.035)
        add_cyl(f"Leg_{side}", 0.078, 0.44, (sx, 0.0, 0.30), mats["olive"], mroot)

    # Torso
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

    # Clean tucked crossbody satchel strap + leather bag + crisp "HOWBOXLAB" badge
    add_box("Satchel_Strap", (0.038, 0.285, 0.45), (0.02, 0.0, 0.20), mats["leather"], torso, bevel=0.012, rot=(0, 0.72, 0))
    add_box("Satchel_Bag", (0.24, 0.13, 0.21), (0.22, -0.05, 0.06), mats["leather"], torso, bevel=0.03, rot=(0, 0, -0.28))
    add_box("Satchel_Badge", (0.145, 0.014, 0.046), (0.22, -0.118, 0.07), mats["cream_tee"], torso, bevel=0.004, rot=(0, 0, -0.28))

    bpy.ops.object.text_add(location=(0.22, -0.128, 0.064), rotation=(math.pi / 2, 0, -0.28))
    txt = bpy.context.active_object
    txt.name = "Satchel_Text"
    txt.data.body = "HOWBOXLAB"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 0.024
    txt.data.extrude = 0.002
    txt.data.materials.append(mats["leather"])
    txt.parent = torso

    # Arms with rounded shoulder spheres (no gaps!)
    arm_l = bpy.data.objects.new("Arm_L_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_l)
    arm_l.parent = torso
    arm_l.location = (-0.21, 0.0, 0.37)
    add_sphere("Shoulder_L", 0.078, (0, 0, 0), mats["cream_tee"], arm_l)
    add_cyl("Sleeve_L", 0.070, 0.14, (-0.05, -0.03, -0.06), mats["cream_tee"], arm_l, rot=(0.45, 0.65, 0))
    add_cyl("Forearm_L", 0.054, 0.27, (-0.16, -0.13, -0.18), mats["skin"], arm_l, rot=(0.55, 0.65, 0))
    add_sphere("Hand_L", 0.060, (-0.26, -0.21, -0.27), mats["skin"], arm_l, scale=(1.0, 1.2, 0.85))

    arm_r = bpy.data.objects.new("Arm_R_Pivot", None)
    bpy.context.scene.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (0.21, 0.0, 0.37)
    add_sphere("Shoulder_R", 0.078, (0, 0, 0), mats["cream_tee"], arm_r)
    add_cyl("Sleeve_R", 0.070, 0.14, (0.05, -0.02, -0.06), mats["cream_tee"], arm_r, rot=(0.2, -0.55, 0))
    add_cyl("Forearm_R", 0.054, 0.25, (0.15, -0.04, -0.18), mats["skin"], arm_r, rot=(0.15, -0.45, 0))
    add_sphere("Hand_R", 0.058, (0.21, -0.07, -0.29), mats["skin"], arm_r)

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
    smile.name = "Smile"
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
    cuff.name = "Beanie_Cuff"
    bpy.ops.object.shade_smooth()
    cuff.data.materials.append(mats["mustard_matte"])
    cuff.parent = head

    return {"root": mroot, "torso": torso, "head": head, "arm_l": arm_l, "arm_r": arm_r}


def setup_studio(width, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("METAL", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            if any(d.type == backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == backend)
                sc.cycles.device = "GPU"
                break
        except Exception:
            continue

    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6

    sc.render.resolution_x = width
    sc.render.resolution_y = int(round(width * 16 / 9))
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    # Transparent background so motlab renders the exact warm #EFEAE1 studio gradient cleanly!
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
    bg.inputs["Strength"].default_value = 0.75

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

    add_area("Key_Light", (5.0, -5.5, 6.8), (0.1, -0.2, -0.3), energy=1200, size=4.2, color="#FFF5E4")
    add_area("Fill_Light", (-5.5, -4.0, 3.8), (0.0, -0.2, -0.4), energy=380, size=5.5, color="#EEF4FF")
    add_area("Rim_Light", (-1.5, 5.5, 4.8), (0.2, 0.0, 0.2), energy=300, size=3.5, color="#FFEED6")

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 54.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 8.4
    cam_d.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def apply_frame(t, cam, diorama, mascot, water_noise):
    u = t / DURATION

    # Camera sits at front-RIGHT (+X, -Y) with generous margins so the whole floating diorama stays cleanly framed
    az = 0.52 - 0.22 * math.sin(u * math.pi)
    push = smoothstep(0.15, 0.72, u) * (1.0 - 0.35 * smoothstep(0.80, 1.0, u))
    dist = 9.7 - 1.50 * push
    elev = 0.44 - 0.11 * push
    target = Vector((0.08 + 0.14 * push, -0.18 - 0.16 * push, -0.24 - 0.24 * push))
    eye = target + Vector((
        dist * math.cos(elev) * math.sin(az),
        -dist * math.cos(elev) * math.cos(az),
        dist * math.sin(elev),
    ))
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (target - eye).length

    # Water ripple + bobbing floatie
    water_noise.inputs["Scale"].default_value = 6.5 + 0.35 * math.sin(t * 2.4)
    fl = diorama["floatie"]
    fl.location = (-0.16 + 0.04 * math.sin(t * 1.1), -0.05 + 0.03 * math.cos(t * 0.9), -0.14 + 0.022 * math.sin(t * 2.8))
    fl.rotation_euler = Euler((0.06 * math.sin(t * 2.1), 0.05 * math.cos(t * 1.9), t * 0.35), "XYZ")

    # Mascot subtle animation
    mascot["torso"].location.z = 0.52 + 0.012 * math.sin(t * 3.0)
    mascot["head"].rotation_euler = Euler((0.16 + 0.06 * math.sin(t * 2.2), 0.0, -0.10 + 0.10 * math.sin(t * 1.3)), "XYZ")
    mascot["arm_l"].rotation_euler = Euler((0.10 * math.sin(t * 3.4), 0.0, 0.08 * math.sin(t * 2.6)), "XYZ")

    # Pump vibration + pressure gauge needle
    diorama["pump_motor"].location.z = -1.06 + 0.005 * math.sin(t * 42.0)
    diorama["needle"].rotation_euler = Euler((0, -0.5 + 1.1 * (0.5 + 0.5 * math.sin(t * 4.5)), -0.45), "XYZ")

    # Glowing water flow beads moving down skimmer -> pump -> filter -> return pipe
    path_pts = [
        Vector((1.18, -0.78, -0.28)),
        Vector((1.18, -0.78, -1.16)),
        Vector((1.18, -1.24, -1.18)),
        Vector((0.42, -1.24, -1.18)),
        Vector((0.42, -1.24, -0.60)),
    ]
    for i, bead in enumerate(diorama["flow_beads"]):
        p = ((t * 0.55) + i / len(diorama["flow_beads"])) % 1.0
        seg = p * (len(path_pts) - 1)
        idx = min(int(seg), len(path_pts) - 2)
        frac = seg - idx
        bead.location = path_pts[idx].lerp(path_pts[idx + 1], frac)

    # Return jet bubbles shooting left & rising
    for i, bub in enumerate(diorama["bubbles"]):
        phase = ((t * 0.95) + i / len(diorama["bubbles"])) % 1.0
        bx = 0.68 - phase * 0.68 - 0.04 * math.sin(i * 2.1 + t * 5.0)
        by = -0.45 + 0.09 * math.sin(i * 1.7 + phase * 6.0)
        bz = -0.52 + (phase ** 1.4) * 0.37
        bub.location = (bx, by, bz)
        s = math.sin(phase * math.pi)
        bub.scale = (s, s, s)


def main():
    out_dir, width, samples, times = parse_args()
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    water_mat, water_noise = make_water_mat("Pool_Water")
    mats = {
        "topsoil": make_mat("Topsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45),
        "clay": make_mat("Clay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35),
        "sand": make_mat("Sand", "#CCA270", rough=0.88, bump_scale=22.0, bump_strength=0.35),
        "gravel": make_mat("Gravel", "#A18C72", rough=0.90, bump_scale=40.0, bump_strength=0.55),
        "grass": make_mat("Grass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55),
        "coping": make_mat("Coping", "#E8DAC2", rough=0.52, bump_scale=12.0, bump_strength=0.12),
        "concrete": make_mat("Concrete", "#9A9B9C", rough=0.82, bump_scale=20.0, bump_strength=0.30),
        "plaster": make_mat("Plaster", "#F7F8F9", rough=0.20, coat=0.35),
        "tile": make_tile_mat("Pool_Tile"),
        "rebar": make_mat("Rebar", "#484C52", rough=0.36, metal=0.85),
        "water": water_mat,
        "pvc_white": make_mat("PVC_White", "#EEF1F4", rough=0.25, coat=0.30),
        "pvc_blue": make_mat("PVC_Blue", "#2E6BE6", rough=0.24, coat=0.40),
        "dark_metal": make_mat("Dark_Metal", "#3B3E42", rough=0.42, metal=0.65),
        "sand_tank": make_mat("Sand_Tank", "#D2C4AA", rough=0.48),
        "red_accent": make_mat("Red_Accent", "#D93829", rough=0.30),
        "flow_glow": make_mat("Flow_Glow", "#38D6FF", rough=0.12, coat=0.85),
        "bubble": make_mat("Bubble", "#ECFCFF", rough=0.04, coat=1.0),
        "olive": make_mat("Olive_Overalls", "#556B45", rough=0.54),
        "cream_tee": make_mat("Cream_Tee", "#EFE6D5", rough=0.58),
        "mustard_matte": make_mat("Mustard_Beanie", "#E5AA2B", rough=0.65, bump_scale=32.0, bump_strength=0.18),
        "mustard_gloss": make_mat("Mustard_Gloss", "#F5BE32", rough=0.18, coat=0.55),
        "leather": make_mat("Leather_Satchel", "#7A4B2A", rough=0.50, bump_scale=16.0, bump_strength=0.12),
        "skin": make_mat("Vinyl_Skin", "#EEBF97", rough=0.36, sss=0.15),
        "hair_brown": make_mat("Hair_Brown", "#5A3820", rough=0.45),
        "eye_black": make_mat("Eye_Black", "#141414", rough=0.06, coat=0.95),
    }

    diorama = build_diorama(mats)
    mascot = build_mascot(mats)
    cam = setup_studio(width, samples)

    if not times:
        assets_dir = os.path.dirname(os.path.dirname(out_dir))
        glb_path = os.path.join(assets_dir, "assets", "howboxlab_scene2_kit.glb")
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")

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
        apply_frame(t, cam, diorama, mascot, water_noise)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
