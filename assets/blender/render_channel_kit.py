"""Render 3D channel branding assets for HOWBOXLAB using the exact Pilot #1 Blender 5.0.1 kit.

Outputs into <out_dir>:
  1. mascot_bust_alpha.png      (1000x1000 RGBA) — Close-up mascot portrait for Avatar A/B & Banners
  2. mascot_peek_box_alpha.png  (1000x1000 RGBA) — Mascot peeking out of cutaway box for Avatar C
  3. diorama_hero_alpha.png     (1400x1100 RGBA) — Hero cutaway pool + underground plant for Banners
  4. shorts_cover_alpha.png     (1080x1920 RGBA) — Pure-visual 9:16 Hero Cutaway cover for Pilot #1
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_pilot_full as pf


def set_vis(obj, visible):
    obj.hide_viewport = not visible
    obj.hide_render = not visible
    for ch in obj.children:
        set_vis(ch, visible)


def aim_camera(cam, loc, target, lens=54.0):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def build_materials():
    water_mat = pf.make_mat("WaterDynamic", "#38C8E8", rough=0.07, coat=0.95, bump_scale=8.0, bump_strength=0.12)
    water_bsdf = next(n for n in water_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    cover_topsoil = pf.make_mat("CoverTopsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45)
    cover_clay = pf.make_mat("CoverClay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35)
    cover_grass = pf.make_mat("CoverGrass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55)
    cover_bsdfs = []
    for cm in (cover_topsoil, cover_clay, cover_grass):
        if hasattr(cm, "surface_render_method"):
            cm.surface_render_method = "BLENDED"
        cover_bsdfs.append(next(n for n in cm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"))

    mats = {
        "topsoil": pf.make_mat("Topsoil", "#5E3F28", rough=0.88, bump_scale=18.0, bump_strength=0.45),
        "cover_topsoil": cover_topsoil,
        "cover_clay": cover_clay,
        "cover_grass": cover_grass,
        "pit_dark": pf.make_mat("PitDark", "#432B1A", rough=0.92, bump_scale=22.0, bump_strength=0.50),
        "mud_wet": pf.make_mat("MudWet", "#4A311E", rough=0.32, coat=0.45, bump_scale=16.0, bump_strength=0.55),
        "clay": pf.make_mat("Clay", "#8F603C", rough=0.85, bump_scale=14.0, bump_strength=0.35),
        "sand": pf.make_mat("Sand", "#CCA270", rough=0.88, bump_scale=22.0, bump_strength=0.35),
        "filter_sand": pf.make_mat("FilterSand", "#E5BC6E", rough=0.85, bump_scale=30.0, bump_strength=0.45),
        "gravel": pf.make_mat("Gravel", "#A18C72", rough=0.90, bump_scale=40.0, bump_strength=0.55),
        "grass": pf.make_mat("Grass", "#6E9139", rough=0.78, bump_scale=35.0, bump_strength=0.55),
        "coping": pf.make_mat("Coping", "#E8DAC2", rough=0.52, bump_scale=12.0, bump_strength=0.12),
        "concrete": pf.make_mat("Concrete", "#95979A", rough=0.88, bump_scale=28.0, bump_strength=0.45),
        "concrete_rough": pf.make_mat("ConcreteRough", "#75787C", rough=0.95, bump_scale=45.0, bump_strength=0.75),
        "plaster": pf.make_mat("Plaster", "#F7F8F9", rough=0.18, coat=0.35),
        "tile": pf.make_tile_mat("Pool_Tile"),
        "rebar": pf.make_mat("Rebar", "#484C52", rough=0.36, metal=0.85),
        "water_dynamic": water_mat,
        "water_bright": pf.make_mat("WaterBright", "#6CE3FA", rough=0.06, coat=1.0, emission_hex="#4FD7F5", emission_strength=0.35),
        "swamp_green": pf.make_mat("SwampGreen", "#4E7B2C", rough=0.25, coat=0.55),
        "hose_green": pf.make_mat("HoseGreen", "#3D9A4B", rough=0.34, coat=0.30),
        "wood": pf.make_mat("Wood", "#A67648", rough=0.65),
        "cardboard": pf.make_mat("Cardboard", "#C99A63", rough=0.72, bump_scale=24.0, bump_strength=0.12),
        "cardboard_in": pf.make_mat("CardboardIn", "#9E7240", rough=0.78),
        "pvc_white": pf.make_mat("PVC_White", "#EEF1F4", rough=0.25, coat=0.30),
        "pvc_blue": pf.make_mat("PVC_Blue", "#2E6BE6", rough=0.24, coat=0.40),
        "dark_metal": pf.make_mat("Dark_Metal", "#3B3E42", rough=0.42, metal=0.65),
        "sand_tank": pf.make_mat("Sand_Tank", "#D2C4AA", rough=0.48),
        "red_accent": pf.make_mat("Red_Accent", "#D93829", rough=0.30),
        "red_glow": pf.make_mat("Red_Glow", "#FF442E", rough=0.20, emission_hex="#FF442E", emission_strength=2.2),
        "sun_glow": pf.make_mat("Sun_Glow", "#FFD34E", rough=0.20, emission_hex="#FFCC33", emission_strength=3.2),
        "moon_glow": pf.make_mat("Moon_Glow", "#DCEAFF", rough=0.30, emission_hex="#A7CBFF", emission_strength=2.4),
        "moon_crater": pf.make_mat("Moon_Crater", "#9AB8E0", rough=0.55),
        "leaf_brown": pf.make_mat("LeafBrown", "#7A5229", rough=0.72),
        "olive": pf.make_mat("Olive_Overalls", "#556B45", rough=0.54),
        "cream_tee": pf.make_mat("Cream_Tee", "#EFE6D5", rough=0.58),
        "mustard_matte": pf.make_mat("Mustard_Beanie", "#E5AA2B", rough=0.65, bump_scale=32.0, bump_strength=0.18),
        "mustard_gloss": pf.make_mat("Mustard_Gloss", "#F5BE32", rough=0.18, coat=0.55),
        "leather": pf.make_mat("Leather_Satchel", "#7A4B2A", rough=0.50, bump_scale=16.0, bump_strength=0.12),
        "skin": pf.make_mat("Vinyl_Skin", "#EEBF97", rough=0.36),
        "hair_brown": pf.make_mat("Hair_Brown", "#5A3820", rough=0.45),
        "eye_black": pf.make_mat("Eye_Black", "#141414", rough=0.06, coat=0.95),
    }
    return mats, water_bsdf, cover_bsdfs


def main():
    argv = sys.argv
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    out_dir = os.path.abspath(rest[0]) if rest else os.path.abspath("channel-kit/raw_3d")
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, water_bsdf, cover_bsdfs = build_materials()
    w = pf.build_world(mats)
    mascot = pf.build_mascot(mats)
    cam, lights = pf.setup_eevee_studio(1080)
    sc = bpy.context.scene
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32

    # ------------------------------------------------------------------
    # 1 & 2. HERO CUTAWAY DIORAMA (t=55.5s) — Shorts Cover 9:16 + Banner Prop
    # ------------------------------------------------------------------
    pf.apply_frame(55.5, cam, lights, w, mascot, water_bsdf, cover_bsdfs)

    # 1A. Pure-Visual 9:16 Shorts Cover (1080x1920) — centered for both 9:16 & 1:1 center-crop
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    aim_camera(cam, (6.0, -6.7, 4.15), (0.05, -0.10, -0.20), lens=42.0)
    sc.render.filepath = os.path.join(out_dir, "shorts_cover_alpha.png")
    bpy.ops.render.render(write_still=True)

    # 1B. Landscape Diorama Cutaway Prop for Banners (1400x1100)
    sc.render.resolution_x = 1400
    sc.render.resolution_y = 1100
    aim_camera(cam, (5.5, -6.2, 3.85), (0.05, -0.10, -0.25), lens=48.0)
    sc.render.filepath = os.path.join(out_dir, "diorama_hero_alpha.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 3. MASCOT CLOSE-UP PORTRAIT (1000x1000 RGBA) for Avatars A & B + Banners
    # ------------------------------------------------------------------
    set_vis(w["root"], False)
    set_vis(mascot["root"], True)
    set_vis(mascot["shovel_hand"], False)
    set_vis(mascot["nozzle"], False)
    set_vis(mascot["cup"], False)

    mascot["root"].location = (0.0, 0.0, 0.0)
    mascot["root"].rotation_euler = Euler((0.0, 0.0, -0.22), "XYZ")
    mascot["torso"].location = (0.0, 0.0, 0.52)
    mascot["torso"].rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    mascot["head"].rotation_euler = Euler((0.03, 0.04, 0.14), "XYZ")
    mascot["arm_l"].rotation_euler = Euler((0.18, 0.0, -0.16), "XYZ")
    mascot["arm_r"].rotation_euler = Euler((-2.25, 0.25, 0.35), "XYZ")  # Friendly wave!
    for leg in mascot["legs"]:
        leg.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    sc.render.resolution_x = 1000
    sc.render.resolution_y = 1000
    aim_camera(cam, (0.38, -2.05, 1.24), (0.02, 0.0, 1.14), lens=72.0)
    sc.render.filepath = os.path.join(out_dir, "mascot_bust_alpha.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # 4. MASCOT PEEKING OUT OF CUTAWAY BOX (1000x1000 RGBA) for Avatar C
    # ------------------------------------------------------------------
    box_grp = bpy.data.objects.new("PeekBox", None)
    sc.collection.objects.link(box_grp)
    # Open cardboard/studio cutaway cube around mascot waist
    pf.add_box("Box_Front", (1.15, 0.06, 0.72), (0.0, -0.52, 0.42), mats["cardboard"], box_grp, bevel=0.015)
    pf.add_box("Box_Back",  (1.15, 0.06, 0.72), (0.0,  0.52, 0.42), mats["cardboard_in"], box_grp, bevel=0.015)
    pf.add_box("Box_Left",  (0.06, 1.08, 0.72), (-0.54, 0.0, 0.42), mats["cardboard"], box_grp, bevel=0.015)
    pf.add_box("Box_Right", (0.06, 1.08, 0.72), ( 0.54, 0.0, 0.42), mats["cardboard"], box_grp, bevel=0.015)
    pf.add_box("Box_Bottom",(1.15, 1.08, 0.06), (0.0,  0.0, 0.08), mats["cardboard_in"], box_grp, bevel=0.01)
    # Open flaps hinged directly on box rim
    pf.add_box("Flap_L", (0.40, 1.04, 0.045), (-0.69, 0.0, 0.85), mats["cardboard"], box_grp,
               rot=(0.0, -0.52, 0.0), bevel=0.012)
    pf.add_box("Flap_R", (0.40, 1.04, 0.045), ( 0.69, 0.0, 0.85), mats["cardboard"], box_grp,
               rot=(0.0,  0.52, 0.0), bevel=0.012)
    pf.add_box("Flap_F", (1.12, 0.34, 0.045), (0.0, -0.64, 0.69), mats["cardboard"], box_grp,
               rot=(0.68, 0.0, 0.0), bevel=0.012)
    # Olive stripe accent on front of box
    pf.add_box("Box_Stripe", (1.17, 0.02, 0.12), (0.0, -0.555, 0.34), mats["olive"], box_grp, bevel=0.005)
    pf.add_box("Box_Badge",  (0.32, 0.025, 0.16), (0.0, -0.562, 0.34), mats["mustard_matte"], box_grp, bevel=0.01)

    # Pose mascot peeking over the rim with both hands resting near front edge
    mascot["root"].location = (0.0, 0.02, 0.06)
    mascot["root"].rotation_euler = Euler((0.0, 0.0, -0.10), "XYZ")
    mascot["head"].rotation_euler = Euler((0.06, -0.04, 0.08), "XYZ")
    mascot["arm_l"].rotation_euler = Euler((-0.95, 0.0, -0.25), "XYZ")
    mascot["arm_r"].rotation_euler = Euler((-0.95, 0.0,  0.25), "XYZ")

    aim_camera(cam, (0.95, -2.85, 1.65), (0.0, -0.05, 0.82), lens=58.0)
    sc.render.filepath = os.path.join(out_dir, "mascot_peek_box_alpha.png")
    bpy.ops.render.render(write_still=True)

    print("Channel 3D raw renders complete:", out_dir)


if __name__ == "__main__":
    main()
