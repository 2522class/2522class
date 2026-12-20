"""
Naiwa (奶蛙) v4 Reference-Matching 6-View Visual QA Sheet:
  Row 1 (Matches Reference Image 1 Three-View Turnaround):
    1. Front Neutral (hanging arms, mint-green frog eyes, thin smile slit, dark 3-toed feet)
    2. Side Profile Neutral (smooth C-curve back, snout lip, protruding spherical belly)
    3. Back Neutral (smooth bell-curve pear silhouette)
  Row 2 (Matches Reference Images 2, 3, 4, 5):
    4. 3/4 Close-Up Neutral + Hands on Belly (Reference Image 2!)
    5. 3/4 Clutch-Belly Laughing Squint (Reference Images 3 & 4!)
    6. Snap-Back Roar Full Body + Frog Feet (Reference Image 5!)
"""

import os
import sys
import time
import bpy
from mathutils import Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from naiwa_character import create_naiwa_character, apply_naiwa_pose


def setup_qa_scene(res_x=560, res_y=560, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    ee = scene.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = True
    if hasattr(ee, "ray_tracing_options"):
        ee.ray_tracing_options.resolution_scale = "2"
    ee.use_shadows = True

    # Use Standard view transform + LightPath Pure-White Camera Backdrop so background is crisp #FFFFFF
    # while character lighting stays rich, warm, and saturated (ZERO white-ambient yellow washout!)
    # Direct assignment for Blender 5.3.1 OpenColorIO (bl_rna.enum_items returns ['NONE'] dynamically!)
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception as ex:
        print("[WARN] view_transform Standard failed:", ex, flush=True)
    scene.view_settings.exposure = -0.18
    print("[QA] Active view_transform:", scene.view_settings.view_transform, flush=True)

    world = bpy.data.worlds.new("RefWhiteWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.35  # pure crisp #FFFFFF under Standard!
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = (1.0, 0.96, 0.84, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.25
    mix_w = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_w.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
    nt.links.new(mix_w.outputs["Shader"], out_w.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=22.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    mat_fl = bpy.data.materials.new("WhiteFloor")
    mat_fl.use_nodes = True
    b = mat_fl.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.inputs["Roughness"].default_value = 0.95
    if "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        b.inputs["Emission Strength"].default_value = 1.25
    floor.data.materials.append(mat_fl)

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return lo

    add_area("Key_Softbox",  (-2.0, -3.8, 3.0), (0.0, 0.0, 0.95), 250.0, 3.4, (1.0, 0.96, 0.86))
    add_area("Fill_Softbox", ( 3.0, -3.0, 2.0), (0.0, 0.0, 0.85), 110.0, 4.0, (1.0, 0.96, 0.88))
    add_area("Rim_Back",     ( 0.4,  3.5, 2.6), (0.0, 0.0, 1.00), 160.0, 2.8, (1.0, 0.95, 0.84))

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.lens = 65.0
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene, cam_obj


def aim_camera(cam_obj, loc, target, lens=65.0):
    cam_obj.data.lens = lens
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def main():
    t0 = time.time()
    scene, cam = setup_qa_scene(res_x=560, res_y=560, samples=14)
    char = create_naiwa_character()
    arm, body, parts = char["armature"], char["body"], char["parts"]

    print(f"[QA v4] Character built in {time.time() - t0:.2f}s | Body verts: {len(body.data.vertices)}", flush=True)

    out_blend = os.path.join(THIS_DIR, "out", "naiwa_laugh_model_v4.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    qa_dir = os.path.join(THIS_DIR, "out", "qa_v4")
    os.makedirs(qa_dir, exist_ok=True)

    shots = [
        # Row 1: Exact 3-View Turnaround matching Reference Image 1!
        ("01_front_neutral", (0.0, -4.40, 0.88), (0.0, 0.0, 0.86), 65.0, dict(
            hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0
        )),
        ("02_side_neutral",  (4.40, 0.0, 0.88), (0.0, 0.0, 0.86), 65.0, dict(
            hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0
        )),
        ("03_back_neutral",  (0.0,  4.40, 0.88), (0.0, 0.0, 0.86), 65.0, dict(
            hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0
        )),
        # Row 2: Matches Reference Images 2, 3/4, 5!
        ("04_ref2_34_neutral_clutch", (2.15, -2.85, 1.16), (0.0, -0.05, 1.08), 65.0, dict(
            hands_clutch=0.95, mouth_open=0.0, eye_squint=0.0, pitch_fwd=4.0
        )),
        ("05_ref34_laugh_squint", (-1.85, -3.20, 1.08), (0.0, -0.05, 0.98), 60.0, dict(
            squat=0.22, pitch_fwd=22.0, sway_x=-5.0, head_pitch=4.0, head_yaw=-10.0,
            hands_clutch=1.0, mouth_open=0.96, eye_squint=1.0, belly_squish=0.6
        )),
        ("06_ref5_snapback_roar", (-1.55, -4.05, 0.92), (0.0, -0.02, 0.88), 60.0, dict(
            squat=0.08, pitch_fwd=-22.0, head_pitch=-22.0, head_yaw=-12.0,
            hands_clutch=0.95, mouth_open=1.0, eye_squint=1.0, belly_scale_xy=1.06, belly_squish=0.35
        )),
    ]

    for name, cam_loc, cam_tgt, lens, pose_kw in shots:
        ts = time.time()
        apply_naiwa_pose(arm, body, parts, **pose_kw)
        bpy.context.view_layer.update()
        lh = arm.matrix_world @ arm.pose.bones["L_Hand"].tail
        rh = arm.matrix_world @ arm.pose.bones["R_Hand"].tail
        aim_camera(cam, cam_loc, cam_tgt, lens=lens)
        scene.render.filepath = os.path.join(qa_dir, f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[QA v4] Rendered {name} in {time.time() - ts:.2f}s | L_Hand=({lh.x:.2f},{lh.y:.2f},{lh.z:.2f}) R_Hand=({rh.x:.2f},{rh.y:.2f},{rh.z:.2f})", flush=True)


if __name__ == "__main__":
    main()
