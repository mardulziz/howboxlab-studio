"""Render evergreen HOWBOXLAB 3D Cutaway Lab Box prop (gears, glowing bulb, mini pipe, blueprint) for YouTube Banner."""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_pilot_full as pf
import render_channel_kit as ck


def build_gear(name, radius, thickness, teeth, loc, mat, parent, rot=(0, 0, 0)):
    grp = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(grp)
    grp.parent = parent
    grp.location = loc
    grp.rotation_euler = Euler(rot, "XYZ")
    pf.add_cyl(f"{name}_Core", radius * 0.82, thickness, (0, 0, 0), mat, grp, segs=24)
    pf.add_torus(f"{name}_Hub", radius * 0.28, thickness * 0.32, (0, 0, thickness * 0.42), mat, grp, maj_seg=18, min_seg=8)
    for i in range(teeth):
        ang = 2 * math.pi * i / teeth
        tx = math.cos(ang) * radius * 0.88
        ty = math.sin(ang) * radius * 0.88
        pf.add_box(f"{name}_T{i}", (radius * 0.26, radius * 0.20, thickness * 0.96), (tx, ty, 0), mat, grp,
                   rot=(0, 0, ang), bevel=0.012)
    return grp


def main():
    proj_dir = os.path.dirname(os.path.dirname(SCRIPT_DIR))
    out_dir = os.path.join(proj_dir, "channel-kit", "raw_3d")
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, _, _ = ck.build_materials()
    mats["bulb_glow"] = pf.make_mat("BulbGlow", "#FFE066", rough=0.12, coat=0.9,
                                    emission_hex="#FFD24C", emission_strength=2.6)
    mats["blueprint_blue"] = pf.make_mat("BlueprintBlue", "#2E5B88", rough=0.55)
    mats["brass"] = pf.make_mat("Brass", "#D9A438", rough=0.28, metal=0.78)
    mats["copper"] = pf.make_mat("Copper", "#C76D45", rough=0.30, metal=0.75)

    cam, _ = pf.setup_eevee_studio(1400)
    sc = bpy.context.scene
    sc.render.resolution_x = 1400
    sc.render.resolution_y = 1100
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32

    root = bpy.data.objects.new("EvergreenLabBox", None)
    sc.collection.objects.link(root)

    # 1. Cutaway Diorama Cube (back-left & back-right walls + thick base, open front cutaway!)
    pf.add_box("Base_Plate", (2.15, 2.15, 0.22), (0.0, 0.0, -0.68), mats["olive"], root, bevel=0.04)
    pf.add_box("Base_Inner", (1.96, 1.96, 0.08), (0.0, 0.0, -0.54), mats["cream_tee"], root, bevel=0.02)
    pf.add_box("Wall_BackL", (0.14, 2.12, 1.48), (-1.00, 0.0, 0.14), mats["cardboard"], root, bevel=0.03)
    pf.add_box("Wall_BackR", (2.12, 0.14, 1.48), (0.0, 1.00, 0.14), mats["cardboard"], root, bevel=0.03)
    # Subtle cutaway rim trim on top
    pf.add_box("Trim_L", (0.18, 2.16, 0.07), (-1.00, 0.0, 0.89), mats["mustard_matte"], root, bevel=0.02)
    pf.add_box("Trim_R", (2.16, 0.18, 0.07), (0.0, 1.00, 0.89), mats["mustard_matte"], root, bevel=0.02)
    # Open cardboard flaps hinged directly on back wall rims
    pf.add_box("Flap_BackL", (0.56, 2.04, 0.05), (-1.22, 0.0, 0.99), mats["cardboard"], root,
               rot=(0.0, -0.42, 0.0), bevel=0.015)
    pf.add_box("Flap_BackR", (2.04, 0.56, 0.05), (0.0, 1.22, 0.99), mats["cardboard"], root,
               rot=(0.42, 0.0, 0.0), bevel=0.015)

    # 2. Engineering Props Inside the Cutaway Box (universal, multi-topic!)
    # A. Interlocking Brass & Steel Gears (Engineering / Mechanics)
    build_gear("Gear_Big",   0.46, 0.12, 10, (-0.36, 0.42, 0.12), mats["brass"], root, rot=(math.pi / 2, 0.0, 0.25))
    build_gear("Gear_Small", 0.30, 0.12,  8, ( 0.24, 0.52, -0.14), mats["dark_metal"], root, rot=(math.pi / 2, 0.0, -0.15))

    # B. Glowing Lightbulb on Pedestal (Science / Ideas)
    pf.add_cyl("Bulb_Base", 0.17, 0.20, (0.44, -0.18, -0.38), mats["dark_metal"], root, segs=20)
    pf.add_torus("Bulb_Ring", 0.17, 0.025, (0.44, -0.18, -0.28), mats["brass"], root, maj_seg=20, min_seg=8)
    pf.add_sphere("Bulb_Glass", 0.30, (0.44, -0.18, 0.04), mats["bulb_glow"], root, segs=24, scale=(1.0, 1.0, 1.12))

    # C. Mini Industrial Pipe + Pressure Gauge (Systems / How Things Work)
    pf.add_cyl("Pipe_V", 0.095, 0.72, (-0.52, -0.36, -0.16), mats["pvc_blue"], root, segs=18)
    pf.add_sphere("Pipe_Elbow", 0.11, (-0.52, -0.36, 0.20), mats["pvc_blue"], root, segs=16)
    pf.add_cyl("Pipe_H", 0.095, 0.52, (-0.28, -0.36, 0.20), mats["pvc_blue"], root, rot=(0, math.pi / 2, 0), segs=18)
    pf.add_torus("Pipe_Valve", 0.14, 0.028, (-0.52, -0.49, -0.08), mats["red_accent"], root, rot=(math.pi / 2, 0, 0), maj_seg=20, min_seg=8)

    # D. Rolled Blueprint Cylinder leaning in front-left (Design / Architecture)
    pf.add_cyl("Blueprint_Roll", 0.11, 0.92, (-0.08, -0.58, -0.36), mats["blueprint_blue"], root,
               rot=(0.15, math.pi / 2 - 0.12, 0.45), segs=20)
    pf.add_torus("Blueprint_Band", 0.115, 0.018, (-0.08, -0.58, -0.36), mats["mustard_matte"], root,
                 rot=(0.15, math.pi / 2 - 0.12, 0.45), maj_seg=20, min_seg=8)

    ck.aim_camera(cam, (4.0, -4.4, 2.75), (-0.05, 0.05, 0.05), lens=48.0)
    out_path = os.path.join(out_dir, "evergreen_lab_box_alpha.png")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
