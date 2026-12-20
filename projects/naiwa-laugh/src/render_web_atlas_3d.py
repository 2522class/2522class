"""
Render a 64-cell (8 Yaw Angles × 8 Animation Frames = 1024x1024 RGBA) TRUE 3D multi-angle
v8 Naiwa sprite atlas directly from `out/naiwa_laugh_model_v4.blend`!
  - Rows (0..7): 8 camera yaw angles around Naiwa (0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°)
                 so orbiting a 3D camera around 1,000,000 Naiwas reveals real 3D sides, 3/4s & backs!
  - Cols (0..7): Col 0 = Official Neutral Frog Stare; Cols 1..7 = Seamless 7-frame 捧腹大笑 loop!
"""

import os
import sys
import math
import time
import bpy
from mathutils import Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from naiwa_character import apply_naiwa_pose

OUT_DIR = os.path.join(THIS_DIR, "out", "web_atlas_3d")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_bg_objects():
    keep_prefixes = ("Naiwa_",)
    for obj in list(bpy.data.objects):
        if not any(obj.name.startswith(p) for p in keep_prefixes):
            bpy.data.objects.remove(obj, do_unlink=True)


def setup_studio(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 256
    scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_motion_blur = False
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 6

    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    scene.view_settings.exposure = -0.15

    # Balanced 360° studio lighting so front, side, and back all glow with rich sunshine-yellow 3D form!
    def add_area(name, loc, tgt, energy, size, color=(1.0, 0.99, 0.96)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("KeyFront", (-2.6, -3.5, 2.8), (0.0, 0.0, 0.92), 250.0, 3.4, (1.0, 0.98, 0.94))
    add_area("FillRight",( 3.2, -2.0, 2.0), (0.0, 0.0, 0.90), 155.0, 3.8, (0.98, 0.99, 1.0))
    add_area("KeyBack",  ( 2.2,  3.4, 2.6), (0.0, 0.0, 0.95), 220.0, 3.4, (1.0, 0.96, 0.86))
    add_area("FillLeft", (-3.0,  2.2, 2.0), (0.0, 0.0, 0.90), 140.0, 3.6, (0.98, 0.98, 1.0))
    add_area("TopSoft",  ( 0.0,  0.0, 4.2), (0.0, 0.0, 0.90), 110.0, 3.8, (1.0, 0.99, 0.96))

    cd = bpy.data.cameras.new("Cam3D")
    cd.lens = 52.0
    co = bpy.data.objects.new("Cam3D", cd)
    bpy.context.scene.collection.objects.link(co)
    scene.camera = co
    return co


def main():
    t0 = time.time()
    scene = bpy.context.scene
    clear_bg_objects()
    cam = setup_studio(scene)

    arm = bpy.data.objects["Naiwa_Armature"]
    body_l = bpy.data.objects["Naiwa_Body"]
    parts = {
        "eye_L":        bpy.data.objects["Naiwa_Eye_L"],
        "eye_R":        bpy.data.objects["Naiwa_Eye_R"],
        "pupil_L":      bpy.data.objects["Naiwa_Pupil_L"],
        "pupil_R":      bpy.data.objects["Naiwa_Pupil_R"],
        "squint_L":     bpy.data.objects["Naiwa_SquintArc_L"],
        "squint_R":     bpy.data.objects["Naiwa_SquintArc_R"],
        "teeth_upper":  bpy.data.objects["Naiwa_UpperTeeth"],
        "teeth_lower":  bpy.data.objects["Naiwa_LowerTeeth"],
        "mouth_bg":     bpy.data.objects["Naiwa_MouthInner"],
        "tongue":       bpy.data.objects["Naiwa_Tongue"],
        "body_neutral": bpy.data.objects["Naiwa_Body_Neutral"],
    }

    dist = 4.20
    tgt = Vector((0.0, 0.0, 0.90))

    # Loop over 8 animation frames (outer) -> 8 yaw angles (inner) so pose only evaluates 8 times!
    for f_idx in range(8):
        if f_idx == 0:
            apply_naiwa_pose(
                arm, body_l, parts,
                squat=0.0, pitch_fwd=0.0, sway_x=0.0, twist_z=0.0,
                head_pitch=0.0, head_yaw=0.0, head_roll=0.0,
                belly_bounce_z=0.0, belly_scale_xy=1.0, belly_squish=0.0,
                hands_clutch=0.0, hand_pat_z=0.0, shoulder_shrug=0.0,
                mouth_open=0.0, eye_squint=0.0, jaw_chatter=0.0, materialize_z=10.0,
            )
        else:
            u = (f_idx - 1) / 7.0
            a1 = math.tau * u
            a2 = math.tau * u * 2.0
            s1 = math.sin(a1)
            c1 = math.cos(a1)
            ha = math.sin(a2)

            apply_naiwa_pose(
                arm, body_l, parts,
                squat=max(0.05, 0.27 + 0.19 * s1 + 0.04 * ha),
                pitch_fwd=14.0 + 28.0 * s1 + 4.0 * ha,
                sway_x=6.5 * c1,
                twist_z=5.0 * c1,
                head_pitch=-4.0 + 14.0 * s1 + 3.0 * ha,
                head_yaw=6.0 * math.sin(a1 + 0.5),
                head_roll=6.0 * c1,
                belly_bounce_z=0.026 * ha,
                belly_scale_xy=1.04 + 0.05 * ha,
                belly_squish=0.66 + 0.22 * (0.5 + 0.5 * ha),
                hands_clutch=1.0,
                hand_pat_z=0.030 * ha,
                shoulder_shrug=7.0 + 4.0 * abs(ha),
                mouth_open=0.92 + 0.08 * (0.5 + 0.5 * ha),
                eye_squint=1.0,
                jaw_chatter=5.0 * ha,
                materialize_z=10.0,
            )
        bpy.context.view_layer.update()

        for a_idx in range(8):
            # a_idx=0: front (-Y in Blender); a_idx=2: right (+X); a_idx=4: back (+Y); a_idx=6: left (-X)
            ang = a_idx * (math.tau / 8.0)
            loc = Vector((dist * math.sin(ang), -dist * math.cos(ang), 1.06))
            cam.location = loc
            cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
            out_p = os.path.join(OUT_DIR, f"a{a_idx}_f{f_idx}.png")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)

    print(f"[WEB ATLAS 3D] Rendered 64 cells (8 angles x 8 frames) in {time.time()-t0:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
