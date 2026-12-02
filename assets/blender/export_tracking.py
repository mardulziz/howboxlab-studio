"""Export exact 3D-to-2D camera-tracked screen coordinates for all 192 frames (runs in ~1 second, no render!)."""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# Import exact camera & framing constants from build_scene2.py
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_scene2 as s2

W, H = 1080, 1920
DW, DH = W * 0.90, H * 0.90
DX, DY = (W - DW) / 2.0, 165.0

# Exact 3D anchor points in world space on the actual objects
ANCHORS = {
    "rebar": Vector((-0.64, -1.28, -0.63)),      # Center of front-left steel rebar grid
    "skimmer": Vector((1.18, -0.78, -0.14)),     # Surface skimmer box on right deck
    "pump": Vector((1.16, -1.20, -1.04)),        # Pump & sand filter unit in cutaway bay
    "return_jet": Vector((0.46, -0.45, -0.44)),  # Return jet aerated bubble stream inside pool
}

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

tracks = {k: [] for k in ANCHORS}

for f in range(1, s2.TOTAL_FRAMES + 1):
    t = (f - 1) / s2.FPS
    u = t / s2.DURATION
    az = 0.52 - 0.22 * math.sin(u * math.pi)
    push = s2.smoothstep(0.15, 0.72, u) * (1.0 - 0.35 * s2.smoothstep(0.80, 1.0, u))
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
    bpy.context.view_layer.update()

    for name, pt in ANCHORS.items():
        co = world_to_camera_view(sc, cam, pt)
        # Map normalized Blender camera UV (origin bottom-left) -> 1080x1920 canvas pixels (origin top-left)
        px = DX + co.x * DW
        py = DY + (1.0 - co.y) * DH
        tracks[name].append([round(px, 1), round(py, 1)])

out_path = os.path.join(os.path.dirname(HERE), "tracking.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(tracks, f)
print(f"Exported exact 3D->2D tracking for {s2.TOTAL_FRAMES} frames -> {out_path}")
