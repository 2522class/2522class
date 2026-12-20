"""
Naiwa (奶蛙) v8 Artistic Documentary & Commercial Promo — Multi-Pass Blender 5.3.1 Renderer.
Inspired by the sleek dark-obsidian editorial breakdown & cinematic showcase aesthetic of BV1VxmdzSE6E.

Loads the approved v8 dual-mesh rigged model directly from `out/naiwa_laugh_model_v4.blend` (~0.6s startup!)
and renders 4 crisp 3D passes + saves the complete v8 animated master `.blend`:
  - Pass 1 (`pass_code3d`, 120 frames, 960x960): Dark obsidian void — smooth 180° turnaround with
    diagonal/vertical wireframe-to-shaded sweep for Act 2 (Python Code × 3D Breakdown split-screen).
  - Pass 2 (`pass_gallery`, 3 × 66 frames, 600x760): Three isolated dark-void rotating museum specimens
    for Act 3's 3-column `+`-crosshair gallery (`MODEL/001 Neutral`, `RIG/002 Wireframe+Bones`, `FACE/003 14-Tooth Laugh`).
  - Pass 3 (`pass_materialize`, 144 frames, 1280x720): Full-screen luxury dark obsidian turntable with
    glowing golden laser scan materializing wireframe/clay into radiant v8 sunshine-yellow Naiwa.
  - Pass 4 (`pass_finale`, 432 frames, 1280x720): Bright warm sunlit commercial cyclorama — full v8
    performance from Neutral Official-Image-1 stare -> playful buildup -> explosive 捧腹大笑 -> 75mm macro
    -> 120° 3D orbit -> poetic callback wide shot!

Usage:
  blender --background out/naiwa_laugh_model_v4.blend --python render_artfilm.py -- --mode preview
  blender --background out/naiwa_laugh_model_v4.blend --python render_artfilm.py -- --mode render --passes all
"""

import os
import sys
import math
import time
import random
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from naiwa_character import apply_naiwa_pose, clamp, lerp, smoothstep, ensure_collection

FPS = 24
OUT_BASE = os.path.join(THIS_DIR, "out", "artfilm_passes")


def smootherstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-8))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


# ---------------------------------------------------------------------------
# 1. Grab Loaded v8 Character Rig & Add Custom Visual Skeleton Sticks for Pass 2
# ---------------------------------------------------------------------------

def get_loaded_v8_character():
    arm = bpy.data.objects["Naiwa_Armature"]
    body_l = bpy.data.objects["Naiwa_Body"]
    body_n = bpy.data.objects["Naiwa_Body_Neutral"]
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
        "body_neutral": body_n,
    }
    return arm, body_l, body_n, parts


def _make_emissive_mat(name, color, strength=3.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _make_pbr_mat(name, color, roughness=0.35, metallic=0.0, coat=0.0, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if coat > 0.0 and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if emission is not None and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = em_strength
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m


def build_visible_rig_overlay(arm_obj):
    """
    Create glowing golden-amber 3D joint spheres + bone connector rods parented to each bone
    so Pass 2's `RIG / 002` museum showcase renders a real glowing 22-bone armature inside Naiwa!
    """
    col = ensure_collection("Rig_Visual_Overlay")
    mat_bone = _make_emissive_mat("Rig_BoneGold", (1.0, 0.72, 0.16), strength=4.2)
    mat_joint = _make_emissive_mat("Rig_JointAmber", (1.0, 0.90, 0.55), strength=6.0)
    rig_objs = []

    for bone in arm_obj.data.bones:
        h = bone.head_local
        t = bone.tail_local
        length = (t - h).length
        if length < 0.01:
            continue

        # Joint sphere at bone head
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.022)
        m_j = bpy.data.meshes.new(f"RigJoint_{bone.name}")
        bm.to_mesh(m_j)
        bm.free()
        m_j.polygons.foreach_set("use_smooth", [True] * len(m_j.polygons))
        oj = bpy.data.objects.new(f"RigJoint_{bone.name}", m_j)
        oj.location = h
        oj.data.materials.append(mat_joint)
        col.objects.link(oj)

        # Tapered bone octahedron / rod from head -> tail
        bm2 = bmesh.new()
        bmesh.ops.create_cone(
            bm2, cap_ends=True, cap_tris=False, segments=8,
            radius1=0.014, radius2=0.006, depth=length
        )
        m_r = bpy.data.meshes.new(f"RigRod_{bone.name}")
        bm2.to_mesh(m_r)
        bm2.free()
        o_r = bpy.data.objects.new(f"RigRod_{bone.name}", m_r)
        o_r.location = (h + t) * 0.5
        o_r.rotation_euler = (t - h).to_track_quat('Z', 'Y').to_euler()
        o_r.data.materials.append(mat_bone)
        col.objects.link(o_r)

        # Parent both to bone cleanly
        tail_mat = arm_obj.matrix_world @ Matrix.Translation(bone.tail_local) @ bone.matrix_local.to_3x3().to_4x4()
        bpy.context.view_layer.update()
        for obj in (oj, o_r):
            wm = obj.matrix_world.copy()
            obj.parent = arm_obj
            obj.parent_type = 'BONE'
            obj.parent_bone = bone.name
            obj.matrix_parent_inverse = Matrix.Identity(4)
            lm = tail_mat.inverted() @ wm
            loc, rot, scl = lm.decompose()
            obj.location = loc
            obj.rotation_euler = rot.to_euler('XYZ')
            obj.scale = scl
            obj.hide_viewport = True
            obj.hide_render = True
            rig_objs.append(obj)

    return rig_objs


def build_xray_wireframe_material():
    """Sleek translucent dark obsidian-blue fresnel shell so all 22 glowing golden bones shine clearly inside!"""
    m = bpy.data.materials.new("Naiwa_XrayRigMat")
    m.use_nodes = True
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    try:
        m.blend_method = 'BLEND'
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.08, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.28, 0.58, 0.96, 1.0)
        mul_em = nt.nodes.new("ShaderNodeMath")
        mul_em.operation = 'MULTIPLY'
        mul_em.inputs[1].default_value = 0.95
        nt.links.new(lw.outputs["Fresnel"], mul_em.inputs[0])
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Alpha: 0.12 center (crystal-clear view of 22 golden bones!) -> 0.55 rim silhouette!
    map_a = nt.nodes.new("ShaderNodeMapRange")
    map_a.inputs["To Min"].default_value = 0.12
    map_a.inputs["To Max"].default_value = 0.58
    nt.links.new(lw.outputs["Fresnel"], map_a.inputs["Value"])
    nt.links.new(map_a.outputs["Result"], bsdf.inputs["Alpha"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# 2. Clean Studio Environments (Obsidian Void vs Sunlit Commercial Cyclorama)
# ---------------------------------------------------------------------------

def clear_qa_environment():
    """Remove old QA floor & lights while keeping the v8 character intact."""
    for obj in list(bpy.data.objects):
        if obj.name in ("Studio_Floor", "Key_Softbox", "Fill_Softbox", "Rim_Back", "QA_Cam"):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)


def setup_base_render_settings(scene, res_x, res_y, samples=10, use_bloom=True):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    ee = scene.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = True
    if hasattr(ee, "ray_tracing_options"):
        ee.ray_tracing_options.resolution_scale = "4"
    ee.use_shadows = True
    ee.shadow_resolution_scale = 0.85

    # CRITICAL: Standard view transform preserves 100% pure blazing sunshine-yellow & crisp obsidian blacks!
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass

    if use_bloom:
        ng = bpy.data.node_groups.get("ArtFilmComp")
        if ng is None:
            ng = bpy.data.node_groups.new("ArtFilmComp", "CompositorNodeTree")
            ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            out_n = ng.nodes.new("NodeGroupOutput")
            try:
                gl.inputs["Type"].default_value = "FOG_GLOW"
                gl.inputs["Quality"].default_value = "MEDIUM"
            except Exception:
                pass
            gl.inputs["Threshold"].default_value = 1.25
            gl.inputs["Strength"].default_value = 0.14
            if "Size" in gl.inputs:
                gl.inputs["Size"].default_value = 0.70
            ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
            ng.links.new(gl.outputs["Image"], out_n.inputs["Image"])
        scene.compositing_node_group = ng
    else:
        scene.compositing_node_group = None


def build_artfilm_sets(scene):
    """Build reusable Obsidian Void Showroom + Sunlit Commercial Finale Set + Camera + Lights."""
    col = ensure_collection("ArtFilm_Studio")
    refs = {}

    # World: dual-mode Obsidian Void (#07090D) <-> Sunlit Ivory-White Commercial Cyclorama!
    world = bpy.data.worlds.new("ArtFilmWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")

    val_mode = nt.nodes.new("ShaderNodeValue")
    val_mode.name = "WorldMode"  # 0 = Obsidian Void (#07090D), 1 = Bright Sunlit Studio!
    val_mode.outputs[0].default_value = 0.0

    # Camera background color
    mix_cam = nt.nodes.new("ShaderNodeMix")
    mix_cam.data_type = 'RGBA'
    mix_cam.inputs["A"].default_value = (0.0022, 0.0028, 0.0042, 1.0)  # deep #07090D obsidian void!
    mix_cam.inputs["B"].default_value = (0.98, 0.94, 0.85, 1.0)        # warm luminous ivory!
    nt.links.new(val_mode.outputs[0], mix_cam.inputs["Factor"])

    map_cam_str = nt.nodes.new("ShaderNodeMapRange")
    map_cam_str.inputs["To Min"].default_value = 1.0
    map_cam_str.inputs["To Max"].default_value = 1.15
    nt.links.new(val_mode.outputs[0], map_cam_str.inputs["Value"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(mix_cam.outputs["Result"], bg_cam.inputs["Color"])
    nt.links.new(map_cam_str.outputs["Result"], bg_cam.inputs["Strength"])

    # Lighting ambient color (controlled so yellow NEVER washes out!)
    mix_lit = nt.nodes.new("ShaderNodeMix")
    mix_lit.data_type = 'RGBA'
    mix_lit.inputs["A"].default_value = (0.04, 0.045, 0.06, 1.0)
    mix_lit.inputs["B"].default_value = (1.00, 0.95, 0.82, 1.0)
    nt.links.new(val_mode.outputs[0], mix_lit.inputs["Factor"])

    map_lit_str = nt.nodes.new("ShaderNodeMapRange")
    map_lit_str.inputs["To Min"].default_value = 0.25
    map_lit_str.inputs["To Max"].default_value = 0.24
    nt.links.new(val_mode.outputs[0], map_lit_str.inputs["Value"])

    bg_lit = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(mix_lit.outputs["Result"], bg_lit.inputs["Color"])
    nt.links.new(map_lit_str.outputs["Result"], bg_lit.inputs["Strength"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_w.inputs["Surface"])
    refs["world_mode"] = val_mode

    # --- A. Seamless Bright Sunlit Commercial Cyclorama (for Pass 4 Finale!) ---
    cyc_mesh = bpy.data.meshes.new("Finale_Cyclorama")
    bm = bmesh.new()
    width = 24.0
    pts_yz = [(-12.0, 0.0), (-3.0, 0.0), (1.8, 0.0)]
    r_sweep = 4.2
    for k in range(1, 15):
        ang = (math.pi * 0.5) * (k / 14.0)
        pts_yz.append((1.8 + r_sweep * math.sin(ang), r_sweep * (1.0 - math.cos(ang))))
    pts_yz.append((1.8 + r_sweep, r_sweep + 8.0))
    prev = None
    for y, z in pts_yz:
        row = [bm.verts.new((-width * 0.5, y, z)), bm.verts.new((width * 0.5, y, z))]
        if prev is not None:
            bm.faces.new((prev[0], prev[1], row[1], row[0]))
        prev = row
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(cyc_mesh)
    bm.free()
    cyc_mesh.polygons.foreach_set("use_smooth", [True] * len(cyc_mesh.polygons))
    cyc_obj = bpy.data.objects.new("Finale_Cyclorama", cyc_mesh)
    col.objects.link(cyc_obj)

    mat_cyc = bpy.data.materials.new("Finale_CycMat")
    mat_cyc.use_nodes = True
    nt_c = mat_cyc.node_tree
    nt_c.nodes.clear()
    out_c = nt_c.nodes.new("ShaderNodeOutputMaterial")
    b_c = nt_c.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt_c.nodes.new("ShaderNodeTexCoord")
    grad = nt_c.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = 'QUADRATIC_SPHERE'
    mp = nt_c.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.14, 0.14, 0.14)
    nt_c.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt_c.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    mc = nt_c.nodes.new("ShaderNodeMix")
    mc.data_type = 'RGBA'
    mc.inputs["A"].default_value = (0.93, 0.86, 0.72, 1.0)
    mc.inputs["B"].default_value = (1.00, 0.98, 0.94, 1.0)
    nt_c.links.new(grad.outputs["Fac"], mc.inputs["Factor"])
    nt_c.links.new(mc.outputs["Result"], b_c.inputs["Base Color"])
    b_c.inputs["Roughness"].default_value = 0.72
    if "Emission Color" in b_c.inputs:
        nt_c.links.new(mc.outputs["Result"], b_c.inputs["Emission Color"])
        b_c.inputs["Emission Strength"].default_value = 0.42
    nt_c.links.new(b_c.outputs["BSDF"], out_c.inputs["Surface"])
    cyc_obj.data.materials.append(mat_cyc)
    refs["cyclorama"] = cyc_obj

    # --- B. Luxury Dark Obsidian Reflective Turntable + Golden Measurement Rings (for Pass 3 Materialize!) ---
    bpy.ops.mesh.primitive_cylinder_add(vertices=84, radius=1.12, depth=0.05, location=(0.0, 0.0, -0.025))
    plinth = bpy.context.active_object
    plinth.name = "Obsidian_Plinth"
    col.objects.link(plinth)
    scene.collection.objects.unlink(plinth)
    plinth.data.polygons.foreach_set("use_smooth", [True] * len(plinth.data.polygons))
    plinth.data.materials.append(_make_pbr_mat("ObsidianPlinthMat", (0.018, 0.020, 0.026), roughness=0.14, metallic=0.45, coat=0.8))
    refs["plinth"] = plinth

    mat_gold_ring = _make_emissive_mat("GoldRingEm", (1.0, 0.74, 0.18), strength=3.8)
    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=14, major_radius=1.13, minor_radius=0.008, location=(0.0, 0.0, 0.003))
    r1 = bpy.context.active_object
    r1.name = "Plinth_Ring1"
    col.objects.link(r1)
    scene.collection.objects.unlink(r1)
    r1.data.materials.append(mat_gold_ring)
    refs["ring1"] = r1

    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=12, major_radius=1.62, minor_radius=0.004, location=(0.0, 0.0, 0.002))
    r2 = bpy.context.active_object
    r2.name = "Plinth_Ring2"
    col.objects.link(r2)
    scene.collection.objects.unlink(r2)
    r2.data.materials.append(_make_emissive_mat("GoldRingSubtle", (0.95, 0.70, 0.22), strength=1.8))
    refs["ring2"] = r2

    # --- C. Floating Glossy 3D Background Orbs & Rings (Strictly BEHIND Naiwa in Finale!) ---
    prop_mats = [
        _make_pbr_mat("ArtProp_Gold",   (1.00, 0.74, 0.18), roughness=0.10, metallic=0.95, coat=0.6),
        _make_pbr_mat("ArtProp_Butter", (1.00, 0.76, 0.10), roughness=0.16, metallic=0.05, coat=0.85),
        _make_pbr_mat("ArtProp_Pearl",  (0.99, 0.95, 0.86), roughness=0.14, metallic=0.08, coat=0.85),
        _make_pbr_mat("ArtProp_Amber",  (1.00, 0.68, 0.14), roughness=0.15, emission=(1.0, 0.72, 0.18), em_strength=1.8),
    ]
    rng = random.Random(20261220)
    props = []
    for i in range(22):
        ang = rng.uniform(-math.pi * 0.56, math.pi * 0.56)
        rad = rng.uniform(1.85, 3.60)
        x = rad * math.sin(ang)
        y = max(1.05, rad * math.cos(ang) + 0.65)
        if abs(x) < 1.15 and y < 1.80:
            y = rng.uniform(1.85, 3.05)
        z = rng.uniform(0.38, 2.40)
        sz = rng.uniform(0.065, 0.165)
        if i % 2 == 0:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=sz, location=(x, y, z))
        else:
            bpy.ops.mesh.primitive_torus_add(major_segments=30, minor_segments=12, major_radius=sz * 1.15, minor_radius=sz * 0.28, location=(x, y, z))
        po = bpy.context.active_object
        po.name = f"ArtJoyProp_{i:02d}"
        col.objects.link(po)
        scene.collection.objects.unlink(po)
        po.data.polygons.foreach_set("use_smooth", [True] * len(po.data.polygons))
        po.data.materials.append(prop_mats[i % len(prop_mats)])
        po["base_pos"] = (x, y, z)
        po["phase"] = rng.uniform(0.0, math.tau)
        po["freq"] = rng.uniform(0.6, 1.5)
        po["spin"] = (rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2))
        props.append(po)
    refs["joy_props"] = props

    # --- D. Studio Lighting Rig ---
    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        col.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return lo

    refs["key"]   = add_area("AF_Key",   (-2.2, -3.8, 3.1), (0.0, 0.0, 0.95), 260.0, 3.2, (1.00, 0.96, 0.86))
    refs["fill"]  = add_area("AF_Fill",  ( 3.2, -2.8, 2.0), (0.0, 0.0, 0.85), 115.0, 3.8, (0.94, 0.96, 1.00))
    refs["rim1"]  = add_area("AF_Rim1",  ( 1.8,  2.8, 2.6), (0.0, 0.0, 1.00), 340.0, 2.2, (1.00, 0.84, 0.45))
    refs["rim2"]  = add_area("AF_Rim2",  (-2.2,  2.4, 2.4), (0.0, 0.0, 0.95), 260.0, 2.0, (0.82, 0.90, 1.00))
    refs["top"]   = add_area("AF_Top",   ( 0.0, -0.3, 4.2), (0.0, 0.0, 0.85), 180.0, 1.8, (1.00, 0.94, 0.80))

    cam_data = bpy.data.cameras.new("ArtFilm_Cam")
    cam_data.lens = 55.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.0
    cam_obj = bpy.data.objects.new("ArtFilm_Cam", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    refs["camera"] = cam_obj

    return refs


def set_studio_preset(scene, refs, preset):
    """Switch cleanly between 'void' (obsidian gallery), 'materialize' (obsidian plinth), and 'finale' (sunlit cyclorama)."""
    if preset == "void":
        refs["world_mode"].outputs[0].default_value = 0.0
        scene.view_settings.exposure = -0.10
        refs["cyclorama"].hide_render = True
        refs["plinth"].hide_render = True
        refs["ring1"].hide_render = True
        refs["ring2"].hide_render = True
        for p in refs["joy_props"]:
            p.hide_render = True
        refs["key"].data.energy  = 220.0
        refs["fill"].data.energy = 60.0
        refs["rim1"].data.energy = 420.0
        refs["rim2"].data.energy = 320.0
        refs["top"].data.energy  = 210.0

    elif preset == "materialize":
        refs["world_mode"].outputs[0].default_value = 0.0
        scene.view_settings.exposure = -0.08
        refs["cyclorama"].hide_render = True
        refs["plinth"].hide_render = False
        refs["ring1"].hide_render = False
        refs["ring2"].hide_render = False
        for p in refs["joy_props"]:
            p.hide_render = True
        refs["key"].data.energy  = 240.0
        refs["fill"].data.energy = 65.0
        refs["rim1"].data.energy = 480.0
        refs["rim2"].data.energy = 340.0
        refs["top"].data.energy  = 260.0

    elif preset == "finale":
        refs["world_mode"].outputs[0].default_value = 1.0
        scene.view_settings.exposure = -0.24
        refs["cyclorama"].hide_render = False
        refs["plinth"].hide_render = True
        refs["ring1"].hide_render = True
        refs["ring2"].hide_render = True
        for p in refs["joy_props"]:
            p.hide_render = False
        refs["key"].data.energy  = 240.0
        refs["fill"].data.energy = 105.0
        refs["rim1"].data.energy = 210.0
        refs["rim2"].data.energy = 120.0
        refs["top"].data.energy  = 95.0


def aim_cam(cam, loc, tgt, lens=55.0, fstop=4.0):
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = (fstop < 16.0)
    cam.data.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# 3. Finale Performance Choreography (432 frames = 18.0s of Pure v8 Naiwa Joy!)
# ---------------------------------------------------------------------------

def evaluate_finale_pose(local_f):
    """
    432-frame (18.0s) Grand Finale Performance using our approved v8 Dual-Mesh Naiwa!
      0.. 77 (3.2s): Neutral Official-Image-1 Froggy Stare -> Hands rise onto cream belly -> holding back laugh!
     78..215 (5.7s): EXPLOSIVE SEAMLESS SWAP INTO v8 TOOTHY LAUGHING MAW -> Mid-Hunch Chuckle -> 62° Deep Bend -> Snap-Back Roar!
    216..335 (5.0s): Multi-Angle Cuts (75mm Macro Toothy Face + 120° 3D Orbit Deep-Hunch-to-Roar!)
    336..431 (4.0s): Poetic Callback Wide Shot — Hearty joyful chuckling & happy belly-clutch!
    """
    t = local_f / float(FPS)

    # --- 0..77: Neutral Froggy Stare -> Playful Anticipation Buildup! ---
    if local_f < 78:
        u = local_f / 78.0
        # 0.0..0.38: Official Image 1 neutral frog stare (hanging silky arms, vivid green frog eyes!)
        # 0.38..0.85: Hands glide smoothly onto cream belly, eyes glance slightly, belly swells on comic inhale!
        # 0.85..1.00: Two suppressed shoulder twitches -> BURST!
        clutch = smootherstep(0.32, 0.72, u)
        twitch1 = math.exp(-((u - 0.68) / 0.065) ** 2)
        twitch2 = math.exp(-((u - 0.84) / 0.065) ** 2)
        inhale = smoothstep(0.76, 0.94, u)
        return dict(
            squat=0.05 * clutch + 0.09 * (twitch1 + twitch2),
            pitch_fwd=3.0 * clutch + 6.0 * (twitch1 + twitch2) - 8.0 * inhale,
            sway_x=-3.5 * twitch1 + 4.5 * twitch2,
            twist_z=5.0 * math.sin(u * math.pi * 1.4),
            head_pitch=-2.0 * inhale + 5.0 * twitch2,
            head_yaw=9.0 * math.sin(u * math.pi * 1.8) * (1.0 - inhale),
            head_roll=-4.0 * twitch1 + 5.0 * twitch2,
            belly_bounce_z=0.012 * (twitch1 + twitch2),
            belly_scale_xy=1.0 + 0.07 * inhale + 0.03 * (twitch1 + twitch2),
            belly_squish=0.45 * clutch + 0.30 * (twitch1 + twitch2),
            hands_clutch=clutch,
            hand_pat_z=0.025 * (twitch1 + twitch2),
            shoulder_shrug=2.0 * clutch + 9.0 * (twitch1 + twitch2) + 8.0 * inhale,
            mouth_open=0.0,   # stays on silky 100% un-carved Naiwa_Body_Neutral!
            eye_squint=0.0,   # vivid bright lime-green frog eyes!
            jaw_chatter=0.0,
            materialize_z=10.0,
        )

    # --- 78..431: FULL EXPLOSIVE v8 "捧腹大笑" PERFORMANCE (with 8+6 sculpted teeth!) ---
    ha = math.sin(t * 38.0)
    ha2 = math.sin(t * 19.0)
    shudder = math.sin(t * 50.0)

    milestones = [
        # (f,   pitch, squat, sway,  hpitch, hyaw,  hroll, squint, mopen)
        ( 78,   18.0,  0.22,  -4.0,    4.0,  -6.0,  -4.0,  1.0,  0.92),
        (106,   26.0,  0.30,   5.0,    6.0,   6.0,   5.0,  1.0,  0.96),
        # Deep 62° Double-Over Belly Laugh!
        (134,   62.0,  0.54,   8.0,   14.0,   5.0,   8.0,  1.0,  0.95),
        (158,   58.0,  0.50,  -8.0,   12.0,  -6.0,  -8.0,  1.0,  0.94),
        # Explosive Snap-Back Belly-Thrust Roar (Exact Official Image 5!)
        (180,  -24.0,  0.06,   2.0,  -20.0,  -8.0,   3.0,  1.0,  1.00),
        (206,  -20.0,  0.08,  -3.0,  -16.0,   6.0,  -2.0,  1.0,  0.98),
        # Cut 6A (216..275): 75mm Intimate Macro Portrait — Rapid Ha-Ha-Ha!
        (224,   20.0,  0.24,  -5.0,    5.0,  -8.0,  -4.0,  1.0,  0.96),
        (250,  -14.0,  0.10,   4.0,  -12.0,   6.0,   4.0,  1.0,  1.00),
        (274,   22.0,  0.26,  -4.0,    6.0,  -5.0,  -3.0,  1.0,  0.95),
        # Cut 6B (276..335): Dynamic 120° 3D Orbit (Deep Hunch -> Giant Snap-Back!)
        (296,   60.0,  0.52,   7.0,   14.0,   4.0,   7.0,  1.0,  0.95),
        (324,  -24.0,  0.06,  -2.0,  -18.0,  -6.0,  -2.0,  1.0,  1.00),
        # Act 7 (336..431): Poetic Callback Wide Shot — Warm Joyful Chuckle!
        (356,   24.0,  0.28,   5.0,    5.0,   5.0,   4.0,  1.0,  0.94),
        (392,  -16.0,  0.10,  -3.0,  -12.0,  -4.0,  -3.0,  1.0,  0.98),
        (431,   16.0,  0.20,   2.0,    4.0,   2.0,   2.0,  1.0,  0.90),
    ]
    idx = 0
    while idx < len(milestones) - 2 and local_f >= milestones[idx + 1][0]:
        idx += 1
    k0, k1 = milestones[idx], milestones[idx + 1]
    u = smootherstep(k0[0], k1[0], local_f)

    pitch  = lerp(k0[1], k1[1], u) + 3.6 * ha
    squat  = clamp(lerp(k0[2], k1[2], u) + 0.05 * ha, 0.02, 0.64)
    sway   = lerp(k0[3], k1[3], u) + 2.2 * ha2 + (1.5 * shudder if pitch > 42.0 else 0.0)
    hpitch = lerp(k0[4], k1[4], u) + 3.0 * ha
    hyaw   = lerp(k0[5], k1[5], u) + 2.0 * ha2
    hroll  = lerp(k0[6], k1[6], u) + 2.0 * ha2
    squint = lerp(k0[7], k1[7], u)
    mopen  = clamp(lerp(k0[8], k1[8], u) - 0.08 * (0.5 - 0.5 * ha), 0.78, 1.0)

    return dict(
        squat=squat,
        pitch_fwd=pitch,
        sway_x=sway,
        twist_z=3.0 * math.sin(t * 4.2),
        head_pitch=hpitch,
        head_yaw=hyaw,
        head_roll=hroll,
        belly_bounce_z=0.028 * ha,
        belly_scale_xy=1.03 + 0.055 * ha + (0.04 if pitch < -10.0 else 0.0),
        belly_squish=clamp(0.55 + 0.30 * (0.5 + 0.5 * ha) + 0.20 * clamp(pitch / 62.0)),
        hands_clutch=1.0,
        hand_pat_z=0.032 * ha,
        shoulder_shrug=7.0 + 4.0 * abs(ha),
        mouth_open=mopen,
        eye_squint=squint,
        jaw_chatter=5.5 * ha,
        materialize_z=10.0,
    )


def animate_finale_camera_and_props(refs, local_f):
    t = local_f / float(FPS)
    cam = refs["camera"]

    # Animate floating glossy background props (strictly behind Naiwa!)
    prop_scl = smootherstep(45, 96, local_f) * 1.05
    for po in refs["joy_props"]:
        bx, by, bz = po["base_pos"]
        ph, fr, (sx, sy, sz) = po["phase"], po["freq"], po["spin"]
        bob = 0.13 * math.sin(t * fr * 1.5 + ph)
        sw = 0.15 * math.cos(t * fr * 0.7 + ph)
        po.location = Vector((bx + sw, max(1.05, by + 0.08 * math.sin(t * fr + ph)), bz + bob))
        po.rotation_euler = Euler((t * sx, t * sy, t * sz), 'XYZ')
        s = max(0.001, prop_scl)
        po.scale = Vector((s, s, s))

    if local_f < 78:
        # Act 5A: Crisp Front Neutral Stare -> Gentle Intimate Push-In (full feet-to-crown headroom!)
        u = smootherstep(0, 77, local_f)
        loc = Vector((lerp(0.0, -0.45, u), lerp(-4.95, -4.15, u), lerp(0.92, 1.04, u)))
        tgt = Vector((0.0, -0.04, lerp(0.88, 0.96, u)))
        aim_cam(cam, loc, tgt, lens=lerp(48.0, 54.0, u), fstop=3.4)

    elif local_f < 216:
        # Act 5B: Iconic Reference Master Belly-Laugh Shot + Subtle Energetic Laugh-Shake!
        u = (local_f - 78) / 138.0
        sx = 0.020 * math.sin(t * 23.0)
        sz = 0.016 * math.cos(t * 31.0)
        zoom = 0.25 * smootherstep(0.55, 0.85, u)
        loc = Vector((-0.65 + 0.35 * math.sin(u * math.pi) + sx, -4.65 + zoom, 1.00 + sz))
        tgt = Vector((0.0, -0.04, 0.90 - 0.05 * math.sin(u * math.pi * 2.0)))
        aim_cam(cam, loc, tgt, lens=49.0, fstop=3.8)

    elif local_f < 276:
        # Act 6A: Intimate 56mm Macro Portrait (Full Head Crown + 8+6 Sculpted White Teeth + Hands on Cream Belly!)
        u = smootherstep(216, 275, local_f)
        loc = Vector((lerp(-0.95, 0.55, u), lerp(-3.55, -3.35, u), lerp(1.26, 1.20, u)))
        tgt = Vector((0.0, -0.10, 1.26))
        aim_cam(cam, loc, tgt, lens=56.0, fstop=2.6)

    elif local_f < 336:
        # Act 6B: Dynamic 115° 3D Gimbal Orbit Around Deep-Hunch-to-Roar!
        u = smootherstep(276, 335, local_f)
        ang = math.radians(lerp(-58.0, 56.0, u))
        dist = 4.10
        loc = Vector((dist * math.sin(ang), -dist * math.cos(ang), lerp(1.16, 0.90, u)))
        tgt = Vector((0.0, -0.02, 0.90))
        aim_cam(cam, loc, tgt, lens=50.0, fstop=3.2)

    else:
        # Act 7: Poetic Callback Slow Dolly-Back Wide Shot (generous clean bottom margin for centered subtitle!)
        u = smootherstep(336, 431, local_f)
        ang = math.radians(lerp(-14.0, 10.0, u))
        dist = lerp(4.35, 5.25, u)
        loc = Vector((dist * math.sin(ang), -dist * math.cos(ang), lerp(1.02, 1.12, u)))
        tgt = Vector((0.0, 0.0, 0.86))
        aim_cam(cam, loc, tgt, lens=48.0, fstop=3.8)


# ---------------------------------------------------------------------------
# 4. Individual Render Passes (Resume-Safe & Ultra-Fast!)
# ---------------------------------------------------------------------------

def render_pass_code3d(scene, arm, body_l, body_n, parts, refs, preview_only=False, samples=10):
    """Pass 1: 120 frames (960x960) Obsidian Void 180° Turntable with Live Wireframe->Shaded Sweep for Act 2!"""
    out_dir = os.path.join(OUT_BASE, "pass_code3d")
    os.makedirs(out_dir, exist_ok=True)
    setup_base_render_settings(scene, 960, 960, samples=samples, use_bloom=True)
    scene.render.use_motion_blur = False
    set_studio_preset(scene, refs, "void")

    frame_list = [15, 60, 105] if preview_only else list(range(120))
    t0 = time.time()
    for i in frame_list:
        out_p = os.path.join(out_dir, f"f_{i:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 4000:
            continue
        u = i / 119.0
        # Sweeps smoothly from wireframe (-0.05) -> half-split (1.0) -> full silky v8 Neutral Naiwa (2.1)!
        mat_z = lerp(-0.08, 2.05, smootherstep(0.08, 0.86, u))
        ang = math.radians(lerp(-45.0, 145.0, u))
        apply_naiwa_pose(arm, body_l, parts, hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0, materialize_z=mat_z)
        bpy.context.view_layer.update()
        dist = 4.05
        aim_cam(refs["camera"], (dist * math.sin(ang), -dist * math.cos(ang), 0.96), (0.0, 0.0, 0.90), lens=58.0, fstop=4.0)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print(f"[PASS 1 code3d] Done ({len(frame_list)} frames) in {time.time()-t0:.1f}s", flush=True)


def render_pass_gallery(scene, arm, body_l, body_n, parts, refs, rig_objs, xray_mat, skin_mat, preview_only=False, samples=10):
    """
    Pass 2: Three isolated 600x760 Obsidian-Void Museum Specimens (66 frames each, looped 2x = 132 frames for Act 3!):
      - spec1_neutral: Silky v8 Neutral body rotating 360° (Official Image 1 likeness!)
      - spec2_rig:     Translucent blue-wireframe body + glowing golden 22-bone armature flexing!
      - spec3_head:    Tight macro of v8 Laughing Head (8+6 sculpted white teeth chattering!)
    """
    setup_base_render_settings(scene, 600, 760, samples=samples, use_bloom=True)
    scene.render.use_motion_blur = False
    set_studio_preset(scene, refs, "void")

    n_loop = 66
    frame_list = [12] if preview_only else list(range(n_loop))

    # --- Specimen 1: Silky Neutral Full Body 360° ---
    d1 = os.path.join(OUT_BASE, "pass_gal_01")
    os.makedirs(d1, exist_ok=True)
    t0 = time.time()
    for i in frame_list:
        out_p = os.path.join(d1, f"f_{i:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 3000:
            continue
        ang = (i / float(n_loop)) * math.tau - math.radians(25.0)
        apply_naiwa_pose(arm, body_l, parts, hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0, materialize_z=10.0)
        bpy.context.view_layer.update()
        dist = 4.25
        aim_cam(refs["camera"], (dist * math.sin(ang), -dist * math.cos(ang), 0.94), (0.0, 0.0, 0.88), lens=62.0, fstop=5.6)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print(f"[PASS 2.1 gal_neutral] Done ({len(frame_list)} frames) in {time.time()-t0:.1f}s", flush=True)

    # --- Specimen 2: Glowing Golden 22-Bone Rig + Translucent X-Ray Wireframe Body! ---
    d2 = os.path.join(OUT_BASE, "pass_gal_02")
    os.makedirs(d2, exist_ok=True)
    t0 = time.time()
    for ro in rig_objs:
        ro.hide_render = False
    body_n.data.materials[0] = xray_mat
    body_l.data.materials[0] = xray_mat
    for i in frame_list:
        out_p = os.path.join(d2, f"f_{i:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 3000:
            continue
        u = i / float(n_loop)
        ang = u * math.tau - math.radians(20.0)
        # Gentle flexing pose showing all 22 bones moving cleanly inside!
        cy = 0.5 - 0.5 * math.cos(u * math.tau)
        apply_naiwa_pose(
            arm, body_l, parts,
            squat=0.22 * cy, pitch_fwd=22.0 * cy, hands_clutch=cy,
            mouth_open=0.0, eye_squint=0.0, materialize_z=0.0  # hides facial attachments cleanly on X-ray!
        )
        bpy.context.view_layer.update()
        dist = 4.25
        aim_cam(refs["camera"], (dist * math.sin(ang), -dist * math.cos(ang), 0.94), (0.0, 0.0, 0.88), lens=62.0, fstop=5.6)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    # Restore normal skin material & hide rig sticks!
    body_n.data.materials[0] = skin_mat
    body_l.data.materials[0] = skin_mat
    for ro in rig_objs:
        ro.hide_render = True
    print(f"[PASS 2.2 gal_rig] Done ({len(frame_list)} frames) in {time.time()-t0:.1f}s", flush=True)

    # --- Specimen 3: Macro Laughing Head (8+6 Sculpted White Teeth + Compact '∩ ∩' Squints!) ---
    d3 = os.path.join(OUT_BASE, "pass_gal_03")
    os.makedirs(d3, exist_ok=True)
    t0 = time.time()
    for i in frame_list:
        out_p = os.path.join(d3, f"f_{i:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 3000:
            continue
        u = i / float(n_loop)
        ang = math.radians(32.0 * math.sin(u * math.tau))
        ha = math.sin(u * math.tau * 3.0)
        apply_naiwa_pose(
            arm, body_l, parts,
            pitch_fwd=8.0 + 3.0 * ha, head_pitch=-4.0 + 3.0 * ha,
            hands_clutch=1.0, mouth_open=0.96, eye_squint=1.0, jaw_chatter=5.0 * ha, materialize_z=10.0
        )
        bpy.context.view_layer.update()
        dist = 2.05
        aim_cam(refs["camera"], (dist * math.sin(ang), -dist * math.cos(ang), 1.48), (0.0, -0.06, 1.44), lens=72.0, fstop=3.2)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print(f"[PASS 2.3 gal_head] Done ({len(frame_list)} frames) in {time.time()-t0:.1f}s", flush=True)


def render_pass_materialize(scene, arm, body_l, body_n, parts, refs, preview_only=False, samples=10):
    """Pass 3: 144 frames (1280x720) Luxury Obsidian Plinth Materialize Reveal for Act 4!"""
    out_dir = os.path.join(OUT_BASE, "pass_materialize")
    os.makedirs(out_dir, exist_ok=True)
    setup_base_render_settings(scene, 1280, 720, samples=samples, use_bloom=True)
    scene.render.use_motion_blur = False
    set_studio_preset(scene, refs, "materialize")

    frame_list = [20, 72, 128] if preview_only else list(range(144))
    t0 = time.time()
    for i in frame_list:
        out_p = os.path.join(out_dir, f"f_{i:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 4000:
            continue
        u = i / 143.0
        mat_z = lerp(-0.10, 2.05, smootherstep(0.10, 0.78, u)) if u < 0.80 else 10.0
        wake = smootherstep(0.76, 0.96, u)
        ang = math.radians(lerp(-48.0, 8.0, smootherstep(0.0, 1.0, u)))
        dist = lerp(4.15, 4.45, u)
        apply_naiwa_pose(
            arm, body_l, parts,
            squat=0.04 * wake, pitch_fwd=3.0 * wake, head_yaw=-6.0 * wake,
            hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0, materialize_z=mat_z
        )
        bpy.context.view_layer.update()
        aim_cam(refs["camera"], (dist * math.sin(ang), -dist * math.cos(ang), lerp(0.92, 1.08, u)), (0.0, 0.0, 0.88), lens=50.0, fstop=3.2)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print(f"[PASS 3 materialize] Done ({len(frame_list)} frames) in {time.time()-t0:.1f}s", flush=True)


def render_pass_finale(scene, arm, body_l, body_n, parts, refs, preview_only=False, samples=10):
    """Pass 4: 432 frames (1280x720) Sunlit Grand Finale v8 Performance + Saves Complete Animated Master .blend!"""
    out_dir = os.path.join(OUT_BASE, "pass_finale")
    os.makedirs(out_dir, exist_ok=True)
    setup_base_render_settings(scene, 1280, 720, samples=samples, use_bloom=True)
    set_studio_preset(scene, refs, "finale")

    if not preview_only:
        # Bake complete 432-frame animated v8 performance into master .blend!
        scene.frame_start = 0
        scene.frame_end = 431
        for lf in range(0, 432, 2):
            apply_naiwa_pose(arm, body_l, parts, frame=lf, **evaluate_finale_pose(lf))
        apply_naiwa_pose(arm, body_l, parts, frame=431, **evaluate_finale_pose(431))
        scene.frame_set(110)
        animate_finale_camera_and_props(refs, 110)
        master_blend = os.path.join(THIS_DIR, "out", "naiwa_v8_laugh_master.blend")
        bpy.ops.wm.save_as_mainfile(filepath=master_blend)
        print(f"[MASTER BLEND] Saved complete v8 animated model -> {master_blend}", flush=True)

        # Dense per-frame keyframes for clean EEVEE motion blur!
        for lf in range(432):
            apply_naiwa_pose(arm, body_l, parts, frame=lf, **evaluate_finale_pose(lf))

    cut_frames = {0, 77, 78, 215, 216, 275, 276, 335, 336}
    frame_list = [20, 108, 140, 186, 240, 304, 376] if preview_only else list(range(432))

    t0 = time.time()
    rendered = 0
    for lf in frame_list:
        out_p = os.path.join(out_dir, f"f_{lf:04d}.png")
        if not preview_only and os.path.exists(out_p) and os.path.getsize(out_p) > 4000:
            continue
        scene.render.use_motion_blur = (not preview_only) and (lf not in cut_frames)
        if preview_only:
            apply_naiwa_pose(arm, body_l, parts, **evaluate_finale_pose(lf))
        else:
            scene.frame_set(lf)
        animate_finale_camera_and_props(refs, lf)
        bpy.context.view_layer.update()
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if not preview_only and (rendered % 36 == 0 or lf == frame_list[-1]):
            el = time.time() - t0
            rem = (len(frame_list) - rendered) * (el / max(1, rendered))
            print(f"[PASS 4 finale] f={lf:03d}/431 | {el/max(1,rendered):.2f}s/f | ETA {rem/60:.1f}m", flush=True)

    print(f"[PASS 4 finale] Done ({len(frame_list)} frames) in {(time.time()-t0)/60:.2f}m", flush=True)


# ---------------------------------------------------------------------------
# 5. CLI Entrypoint
# ---------------------------------------------------------------------------

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["preview", "render"], default="preview")
    p.add_argument("--passes", default="all")  # comma-separated: code3d,gallery,materialize,finale or all
    p.add_argument("--samples", type=int, default=10)
    return p.parse_args(argv)


def main():
    args = parse_args()
    os.makedirs(OUT_BASE, exist_ok=True)

    scene = bpy.context.scene
    clear_qa_environment()
    arm, body_l, body_n, parts = get_loaded_v8_character()
    skin_mat = body_l.data.materials[0]
    xray_mat = build_xray_wireframe_material()
    rig_objs = build_visible_rig_overlay(arm)
    refs = build_artfilm_sets(scene)

    wanted = {"code3d", "gallery", "materialize", "finale"} if args.passes == "all" else set(args.passes.split(","))
    prev = (args.mode == "preview")

    if "code3d" in wanted:
        render_pass_code3d(scene, arm, body_l, body_n, parts, refs, preview_only=prev, samples=args.samples)
    if "gallery" in wanted:
        render_pass_gallery(scene, arm, body_l, body_n, parts, refs, rig_objs, xray_mat, skin_mat, preview_only=prev, samples=args.samples)
    if "materialize" in wanted:
        render_pass_materialize(scene, arm, body_l, body_n, parts, refs, preview_only=prev, samples=args.samples)
    if "finale" in wanted:
        render_pass_finale(scene, arm, body_l, body_n, parts, refs, preview_only=prev, samples=args.samples)


if __name__ == "__main__":
    main()
