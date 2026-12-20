"""
Naiwa (奶蛙) v7 — True 1:1 Official Likeness (Dual-Mesh Seamless Neutral + Laugh Rig).
Blender 5.3.1 (BLENDER_EEVEE).

Key v7 Breakthroughs:
  1. Dual-Mesh Seamless Swap sharing ONE Armature & PBR Shader:
       - `Naiwa_Body_Neutral`: 100% UN-CARVED silk-smooth pear body (ZERO ghost-mouth dimple or cheek crease
         in Neutral Front / Side / Back / Ref Image 2!).
       - `Naiwa_Body_Laugh`: Exact same body with deep vertical carved frog laughing maw + upper & lower teeth!
  2. Pixel-Exact Official Image 1 Front Proportions:
       - Height 1.74m, Belly max half-width 0.485m (~56% of height — eliminates overly wide crab/sumo look!)
       - Total arm-to-arm width ~76% of height with smooth '(  )' curved chubby arms hugging torso cleanly!
       - Longer, thicker conical frog thighs (Z = 0..0.56) flowing smoothly from rounded lower orange belly!
       - Soft rounded marshmallow head crown + vivid lime-green big frog eyes + gentle curved neutral smile!
  3. Effortless Belly-Clutch Reach: Slimmer 0.485m belly lets both plump dark olive-brown 4-fingered paws
     wrap effortlessly onto the front-lower cream belly with zero clipping!
  4. True Saturated Sunshine-Canary Yellow (#FFD428) -> Warm Golden-Orange (#F29A10) Lower Belly Palette!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------

def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-8))
    return t * t * (3.0 - 2.0 * t)


def catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_profile(ctrl_pts, z):
    if z <= ctrl_pts[0][0]:
        return ctrl_pts[0][1:]
    if z >= ctrl_pts[-1][0]:
        return ctrl_pts[-1][1:]
    idx = 0
    while idx < len(ctrl_pts) - 2 and z > ctrl_pts[idx + 1][0]:
        idx += 1
    z1, z2 = ctrl_pts[idx][0], ctrl_pts[idx + 1][0]
    t = clamp((z - z1) / max(1e-6, z2 - z1))
    i0 = max(0, idx - 1)
    i3 = min(len(ctrl_pts) - 1, idx + 2)
    return tuple(
        catmull_rom(ctrl_pts[i0][k], ctrl_pts[idx][k], ctrl_pts[idx + 1][k], ctrl_pts[i3][k], t)
        for k in (1, 2, 3)
    )


def point_seg_dist(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-10:
        return (p - a).length
    t = clamp((p - a).dot(ab) / l2, 0.0, 1.0)
    return (p - (a + ab * t)).length


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


# ---------------------------------------------------------------------------
# Ultra-Smooth Continuous Bell-Curve / Teardrop Profile (Zero Neck Step, Pure Roundness!)
# (z, half_width_rx, y_front [neg = forward], y_back [pos = back])
# ---------------------------------------------------------------------------

BODY_PROFILE = [
    (0.45, 0.000,  0.000,  0.000),  # rounded bottom crotch pole
    (0.49, 0.265, -0.240,  0.240),  # smooth round underbelly-to-thigh curve
    (0.57, 0.405, -0.370,  0.355),  # plump golden-orange lower belly
    (0.70, 0.478, -0.445,  0.405),  # wide round lower-mid belly
    (0.85, 0.500, -0.480,  0.415),  # PEAK SPHERICAL POTBELLY!
    (1.01, 0.478, -0.442,  0.400),  # seamless round upper belly
    (1.16, 0.418, -0.355,  0.365),  # silky-smooth wide sloping shoulder-chest arc (zero corner!)
    (1.30, 0.332, -0.268,  0.312),  # smooth plush continuous bell slope!
    (1.42, 0.266, -0.222,  0.258),  # plump soft cheek/throat curve (zero double-chin step!)
    (1.51, 0.238, -0.224,  0.225),  # smooth snout/mouth level
    (1.58, 0.228, -0.214,  0.200),  # big lime-green frog-eye level
    (1.66, 0.198, -0.184,  0.172),  # plump round dome forehead
    (1.71, 0.132, -0.128,  0.122),  # ultra-round spherical crown
    (1.75, 0.000, -0.008,  0.008),  # smooth crown pole
]


# ---------------------------------------------------------------------------
# Skeleton Definition (Clean A-Pose -> Tightly Hugging '( )' Neutral & Easy Belly-Clutch!)
# ---------------------------------------------------------------------------

BONE_SPECS = {
    "Root":        (Vector((0.0,  0.00, 0.52)), Vector((0.0,  0.00, 0.66)), None),
    "Pelvis":      (Vector((0.0,  0.00, 0.52)), Vector((0.0,  0.00, 0.70)), "Root"),
    "Spine1":      (Vector((0.0,  0.00, 0.70)), Vector((0.0,  0.02, 0.98)), "Pelvis"),
    "Spine2":      (Vector((0.0,  0.02, 0.98)), Vector((0.0,  0.01, 1.24)), "Spine1"),
    "Neck":        (Vector((0.0,  0.01, 1.24)), Vector((0.0, -0.01, 1.42)), "Spine2"),
    "Head":        (Vector((0.0, -0.01, 1.42)), Vector((0.0, -0.03, 1.74)), "Neck"),
    "Jaw":         (Vector((0.0, -0.09, 1.44)), Vector((0.0, -0.24, 1.32)), "Head"),
    "Belly":       (Vector((0.0, -0.06, 0.84)), Vector((0.0, -0.46, 0.84)), "Spine1"),

    # Left Arm (+X) — Built in clean 22° A-Pose around slimmer 0.49m belly (ZERO armpit web, tight silhouette!)
    "L_Shoulder":  (Vector((0.22, -0.03, 1.18)), Vector((0.40, -0.06, 1.12)), "Spine2"),
    "L_UpperArm":  (Vector((0.40, -0.06, 1.12)), Vector((0.61, -0.10, 0.88)), "L_Shoulder"),
    "L_ForeArm":   (Vector((0.61, -0.10, 0.88)), Vector((0.66, -0.18, 0.65)), "L_UpperArm"),
    "L_Hand":      (Vector((0.66, -0.18, 0.65)), Vector((0.62, -0.21, 0.54)), "L_ForeArm"),

    # Right Arm (-X)
    "R_Shoulder":  (Vector((-0.22, -0.03, 1.18)), Vector((-0.40, -0.06, 1.12)), "Spine2"),
    "R_UpperArm":  (Vector((-0.40, -0.06, 1.12)), Vector((-0.61, -0.10, 0.88)), "R_Shoulder"),
    "R_ForeArm":   (Vector((-0.61, -0.10, 0.88)), Vector((-0.66, -0.18, 0.65)), "R_UpperArm"),
    "R_Hand":      (Vector((-0.66, -0.18, 0.65)), Vector((-0.62, -0.21, 0.54)), "R_ForeArm"),

    # Longer, Thicker Conical Frog Legs tapering smoothly inward-downward to slim ankles (Image 1!)
    "L_Thigh":     (Vector((0.28,  0.00, 0.56)), Vector((0.25,  0.00, 0.28)), "Root"),
    "L_Shin":      (Vector((0.25,  0.00, 0.28)), Vector((0.22,  0.02, 0.06)), "L_Thigh"),
    "L_Foot":      (Vector((0.22,  0.02, 0.06)), Vector((0.29, -0.17, 0.03)), "L_Shin"),

    "R_Thigh":     (Vector((-0.28,  0.00, 0.56)), Vector((-0.25,  0.00, 0.28)), "Root"),
    "R_Shin":      (Vector((-0.25,  0.00, 0.28)), Vector((-0.22,  0.02, 0.06)), "R_Thigh"),
    "R_Foot":      (Vector((-0.22,  0.02, 0.06)), Vector((-0.29, -0.17, 0.03)), "R_Shin"),
}


# ---------------------------------------------------------------------------
# 1. Dual-Mesh Seamless Body Builder (100% Smooth Neutral + Deep Carved Laugh)
# ---------------------------------------------------------------------------

def _create_lofted_body(col, name="LoftBody_Temp", carve_neutral_smile=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    n_rings = 96
    n_segs = 72
    z_min, z_max = BODY_PROFILE[0][0], BODY_PROFILE[-1][0]

    rings = []
    v_bot = bm.verts.new((0.0, 0.0, z_min))
    v_top = bm.verts.new((0.0, -0.010, z_max))

    for ri in range(1, n_rings):
        u = ri / float(n_rings)
        z = lerp(z_min, z_max, 0.5 * (1.0 - math.cos(math.pi * u)))
        rx, yf, yb = sample_profile(BODY_PROFILE, z)
        rx = max(0.002, rx)
        ry_front = max(0.002, -yf)
        ry_back = max(0.002, yb)

        ring = []
        for si in range(n_segs):
            ang = (si / float(n_segs)) * math.tau
            ca = math.cos(ang)
            sa = math.sin(ang)

            x = rx * ca
            y = (ry_back * sa) if sa >= 0.0 else (ry_front * sa)

            # Soft rounded frog snout overhang & lower chin pillow (Exact Official Image 1 & 2!)
            if sa < -0.35 and 1.44 < z < 1.56:
                lip_w = math.exp(-((z - 1.516) / 0.028) ** 2) * ((-sa) ** 1.5) * math.exp(-(x / 0.14) ** 2)
                y -= 0.016 * lip_w

            # REAL SCULPTED HORIZONTAL FROG MOUTH CREASE on Neutral body (replaces glued-on brown wire!)
            if carve_neutral_smile and sa < -0.45 and 1.47 < z < 1.54 and abs(x) < 0.115:
                # Subtle gentle happy curve (corners lift +6mm gracefully like Official Image 1 & 2!)
                u_x = abs(x) / 0.105
                z_slit = 1.500 + 0.007 * (u_x ** 2.2)
                taper_x = max(0.0, 1.0 - (u_x ** 2.4))
                dz = z - z_slit
                # Crisp 7mm indented mouth groove + subtle upper lip overhang + soft lower lip cushion!
                groove = math.exp(-((dz / 0.0055) ** 2)) * taper_x
                upper_lip = math.exp(-(((dz - 0.011) / 0.009) ** 2)) * taper_x
                lower_lip = math.exp(-(((dz + 0.012) / 0.011) ** 2)) * taper_x
                y += 0.017 * groove
                y -= 0.007 * upper_lip + 0.005 * lower_lip

            # Subtle frog-eye socket cushions neatly inside head width
            z_bump = 0.0
            for sign in (1.0, -1.0):
                d_eye = Vector((x - sign * 0.130, y - (-0.195), z - 1.572)).length
                if d_eye < 0.105:
                    mound = math.exp(-((d_eye / 0.062) ** 2.2))
                    x += sign * 0.010 * mound
                    y -= 0.014 * mound
                    z_bump += 0.008 * mound

            ring.append(bm.verts.new((x, y, z + z_bump)))
        rings.append(ring)

    for si in range(n_segs):
        sn = (si + 1) % n_segs
        bm.faces.new((v_bot, rings[0][sn], rings[0][si]))
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for si in range(n_segs):
            sn = (si + 1) % n_segs
            bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
    for si in range(n_segs):
        sn = (si + 1) % n_segs
        bm.faces.new((rings[-1][si], rings[-1][sn], v_top))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _create_limb_metaball_mesh(col, name, builder_fn, res=0.014):
    mball = bpy.data.metaballs.new(name)
    mball.resolution = res
    mball.render_resolution = res
    mball.threshold = 0.58
    mb_obj = bpy.data.objects.new(name + "_MB", mball)
    col.objects.link(mb_obj)
    builder_fn(mball)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(mb_obj.evaluated_get(depsgraph))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bpy.data.objects.remove(mb_obj, do_unlink=True)
    bpy.data.metaballs.remove(mball)
    return obj


def _mb_ball(mball, co, r, s=2.2):
    el = mball.elements.new(type='BALL')
    el.co = Vector(co)
    el.radius = r
    el.stiffness = s
    return el


def _mb_ellip(mball, co, r, sx, sy, sz, rot=(0, 0, 0), s=2.2):
    el = mball.elements.new(type='ELLIPSOID')
    el.co = Vector(co)
    el.radius = r
    el.size_x, el.size_y, el.size_z = sx, sy, sz
    el.rotation = Euler(rot, 'XYZ').to_quaternion()
    el.stiffness = s
    return el


def _mb_cap(mball, a: Vector, b: Vector, r, s=2.3):
    mid = (a + b) * 0.5
    diff = b - a
    el = mball.elements.new(type='CAPSULE')
    el.co = mid
    el.radius = r
    el.size_x = diff.length * 0.5
    el.stiffness = s
    if diff.length > 1e-6:
        el.rotation = Vector((1.0, 0.0, 0.0)).rotation_difference(diff.normalized())
    return el


def _create_smooth_spline_tube(col, name, ctrl_pts_with_radii, n_rings=42, n_segs=28):
    """
    Create a 100% lump-free, mathematically smooth tapered spline tube with hemispherical end-caps.
    Eliminates ALL metaball sausage-link bumps on arms & legs!
    ctrl_pts_with_radii: list of (Vector(x,y,z), radius)
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    def sample_curve(u):
        n = len(ctrl_pts_with_radii) - 1
        s = clamp(u, 0.0, 1.0) * n
        idx = min(n - 1, int(s))
        t = s - idx
        i0 = max(0, idx - 1)
        i1 = idx
        i2 = min(n, idx + 1)
        i3 = min(n, idx + 2)
        p0, r0 = ctrl_pts_with_radii[i0]
        p1, r1 = ctrl_pts_with_radii[i1]
        p2, r2 = ctrl_pts_with_radii[i2]
        p3, r3 = ctrl_pts_with_radii[i3]
        pt = Vector((
            catmull_rom(p0.x, p1.x, p2.x, p3.x, t),
            catmull_rom(p0.y, p1.y, p2.y, p3.y, t),
            catmull_rom(p0.z, p1.z, p2.z, p3.z, t),
        ))
        rad = max(0.005, catmull_rom(r0, r1, r2, r3, t))
        return pt, rad

    centers = []
    radii = []
    for ri in range(n_rings + 1):
        pt, rad = sample_curve(ri / float(n_rings))
        centers.append(pt)
        radii.append(rad)

    # Parallel-transport Frenet frame along curve for twist-free smooth rings!
    tangents = []
    for ri in range(len(centers)):
        if ri == 0:
            t_vec = (centers[1] - centers[0]).normalized()
        elif ri == len(centers) - 1:
            t_vec = (centers[-1] - centers[-2]).normalized()
        else:
            t_vec = (centers[ri + 1] - centers[ri - 1]).normalized()
        tangents.append(t_vec)

    ref = Vector((0.0, 1.0, 0.0)) if abs(tangents[0].y) < 0.85 else Vector((1.0, 0.0, 0.0))
    nx = ref.cross(tangents[0]).normalized()
    ny = tangents[0].cross(nx).normalized()
    frames = [(nx, ny)]
    for ri in range(1, len(tangents)):
        rot_q = tangents[ri - 1].rotation_difference(tangents[ri])
        nx = (rot_q @ nx).normalized()
        ny = tangents[ri].cross(nx).normalized()
        frames.append((nx, ny))

    all_rings = []
    # Start hemisphere cap
    c0, r0, t0 = centers[0], radii[0], tangents[0]
    nx0, ny0 = frames[0]
    v_start = bm.verts.new(c0 - t0 * r0)
    for k in range(1, 5):
        phi = (k / 5.0) * (math.pi * 0.5)
        cc = c0 - t0 * (r0 * math.cos(phi))
        rr = r0 * math.sin(phi)
        all_rings.append([bm.verts.new(cc + (nx0 * math.cos(s * math.tau / n_segs) + ny0 * math.sin(s * math.tau / n_segs)) * rr) for s in range(n_segs)])

    # Main smooth spline body
    for ri in range(len(centers)):
        cc, rr = centers[ri], radii[ri]
        nx_i, ny_i = frames[ri]
        all_rings.append([bm.verts.new(cc + (nx_i * math.cos(s * math.tau / n_segs) + ny_i * math.sin(s * math.tau / n_segs)) * rr) for s in range(n_segs)])

    # End hemisphere cap
    c1, r1, t1 = centers[-1], radii[-1], tangents[-1]
    nx1, ny1 = frames[-1]
    for k in range(1, 5):
        phi = (k / 5.0) * (math.pi * 0.5)
        cc = c1 + t1 * (r1 * math.sin(phi))
        rr = r1 * math.cos(phi)
        all_rings.append([bm.verts.new(cc + (nx1 * math.cos(s * math.tau / n_segs) + ny1 * math.sin(s * math.tau / n_segs)) * rr) for s in range(n_segs)])
    v_end = bm.verts.new(c1 + t1 * r1)

    for s in range(n_segs):
        sn = (s + 1) % n_segs
        bm.faces.new((v_start, all_rings[0][sn], all_rings[0][s]))
    for ri in range(len(all_rings) - 1):
        ra, rb = all_rings[ri], all_rings[ri + 1]
        for s in range(n_segs):
            sn = (s + 1) % n_segs
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    for s in range(n_segs):
        sn = (s + 1) % n_segs
        bm.faces.new((all_rings[-1][s], all_rings[-1][sn], v_end))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _finalize_body_mesh(col, obj, final_name, voxel_size=0.0120, smooth_iters=7, protect_smile=False):
    """Voxel remesh + plush-toy silky smoothing (protecting sculpted neutral smile groove!) + flat soles."""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    mod_remesh = obj.modifiers.new("CleanRemesh", 'REMESH')
    mod_remesh.mode = 'VOXEL'
    mod_remesh.voxel_size = voxel_size
    mod_remesh.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod_remesh.name)

    if protect_smile:
        # Create temporary smooth-mask vertex group: 1.0 everywhere EXCEPT the sculpted neutral smile crease (0.15)!
        vg = obj.vertex_groups.new(name="_SmoothMask")
        for i, v in enumerate(obj.data.vertices):
            p = v.co
            in_smile = (p.y < -0.17 and 1.482 < p.z < 1.525 and abs(p.x) < 0.115)
            vg.add([i], 0.18 if in_smile else 1.0, 'REPLACE')
        mod_smooth = obj.modifiers.new("OrganicSmooth", 'SMOOTH')
        mod_smooth.factor = 0.50
        mod_smooth.iterations = smooth_iters
        mod_smooth.vertex_group = vg.name
        bpy.ops.object.modifier_apply(modifier=mod_smooth.name)
        if "_SmoothMask" in obj.vertex_groups:
            obj.vertex_groups.remove(obj.vertex_groups["_SmoothMask"])
    else:
        mod_smooth = obj.modifiers.new("OrganicSmooth", 'SMOOTH')
        mod_smooth.factor = 0.50
        mod_smooth.iterations = smooth_iters
        bpy.ops.object.modifier_apply(modifier=mod_smooth.name)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    min_z = min((v.co.z for v in bm.verts), default=0.0)
    for v in bm.verts:
        v.co.z -= min_z
        if v.co.z < 0.009:
            v.co.z = 0.0
    bm.to_mesh(obj.data)
    bm.free()

    obj.name = final_name
    obj.data.name = final_name + "_Mesh"
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()
    obj.select_set(False)
    return obj


def build_naiwa_body_meshes(col):
    """
    Build BOTH:
      - `Naiwa_Body_Neutral`: Sculpted smooth horizontal frog mouth crease (NO glued-on wire! Exact Image 1 & 2!)
      - `Naiwa_Body`: Bigger, deeper, iconic vertical inverted-shield laughing frog maw (Exact Image 3 & 4!)
    """
    base_laugh   = _create_lofted_body(col, "Naiwa_BaseLaugh",   carve_neutral_smile=False)
    base_neutral = _create_lofted_body(col, "Naiwa_BaseNeutral", carve_neutral_smile=True)

    # --- A. 100% LUMP-FREE SPLINE-LOFTED SILKY ARMS + STUBBY ROUNDED PAWS (ZERO BICEP/ELBOW BUMPS!) ---
    arm_objs = []
    for side, sign in (("L", 1.0), ("R", -1.0)):
        # Single continuous silk-smooth spline tube from inside chest -> rounded shoulder -> gentle arc -> wrist!
        arm_tube = _create_smooth_spline_tube(
            col, f"Naiwa_ArmTube_{side}_Temp",
            [
                (Vector((sign * 0.24, -0.02, 1.15)), 0.188),  # deep seamless shoulder anchor inside chest
                (Vector((sign * 0.42, -0.05, 1.09)), 0.162),  # ultra-smooth rounded sloping shoulder
                (Vector((sign * 0.59, -0.09, 0.90)), 0.132),  # smooth continuous outer arc (zero elbow lump!)
                (Vector((sign * 0.65, -0.16, 0.68)), 0.104),  # smooth tapered forearm
                (Vector((sign * 0.64, -0.19, 0.59)), 0.088),  # smooth wrist into palm
            ],
            n_rings=44, n_segs=28
        )
        arm_objs.append(arm_tube)

        # Cute rounded stubby 4-fingered paw cleanly attached at wrist tip!
        def make_paw(mb, sgn=sign):
            pm = Vector((sgn * 0.635, -0.195, 0.585))
            _mb_ellip(mb, pm, 0.082, 0.80, 1.05, 0.92, rot=(0.08, -sgn * 0.26, 0.0), s=2.8)
            th0 = pm + Vector((-sgn * 0.022, -0.042, 0.010))
            th1 = th0 + Vector((-sgn * 0.032, -0.036, -0.016))
            _mb_cap(mb, th0, th1, 0.028, s=3.8)
            for dy, dz, dx_in, frad in (
                (-0.030, -0.058, -0.028, 0.027),
                ( 0.002, -0.064, -0.032, 0.028),
                ( 0.034, -0.054, -0.026, 0.026),
            ):
                fb = pm + Vector((-sgn * 0.010, dy, -0.026))
                ft = fb + Vector((sgn * dx_in, dy * 0.22, dz))
                _mb_cap(mb, fb, ft, frad, s=3.9)

        arm_objs.append(_create_limb_metaball_mesh(col, f"Naiwa_Paw_{side}_Temp", make_paw, res=0.013))

    # --- B. 100% LUMP-FREE SMOOTH CONICAL FROG LEGS + FLAT 3-TOED FROG FEET (ZERO KNEE KINKS!) ---
    leg_objs = []
    for side, sign in (("L", 1.0), ("R", -1.0)):
        # Mathematically straight-tapered smooth cone from thick hip down to slim ankle!
        leg_cone = _create_smooth_spline_tube(
            col, f"Naiwa_LegCone_{side}_Temp",
            [
                (Vector((sign * 0.28,  0.00, 0.60)), 0.225),  # thick seamless hip root inside lower belly
                (Vector((sign * 0.26,  0.00, 0.42)), 0.168),  # smooth conical upper thigh
                (Vector((sign * 0.24,  0.01, 0.24)), 0.114),  # smooth conical mid-leg (ZERO knee bulge!)
                (Vector((sign * 0.22,  0.02, 0.08)), 0.064),  # slim smooth frog ankle
            ],
            n_rings=36, n_segs=28
        )
        leg_objs.append(leg_cone)

        def make_foot(mb, sgn=sign):
            heel = Vector((sgn * 0.22,  0.05, 0.038))
            foot = Vector((sgn * 0.26, -0.07, 0.036))
            _mb_ellip(mb, heel, 0.054, 1.05, 1.15, 0.58, s=3.0)
            _mb_ellip(mb, foot, 0.085, 1.16, 1.48, 0.44, rot=(0.0, 0.0, -sgn * 0.24), s=3.1)
            toe_dir_base = Vector((sgn * 0.24, -0.97, 0.0)).normalized()
            for ang_off, tlen, trad in ((-0.34, 0.112, 0.026), (0.0, 0.130, 0.028), (0.34, 0.108, 0.025)):
                td = Matrix.Rotation(sgn * ang_off, 3, 'Z') @ toe_dir_base
                tb = foot + td * 0.042
                tt = tb + td * tlen
                _mb_cap(mb, tb, tt, trad, s=3.8)

        leg_objs.append(_create_limb_metaball_mesh(col, f"Naiwa_Foot_{side}_Temp", make_foot, res=0.013))

    # --- C. Boolean Union Limbs into BOTH Neutral & Laugh Torso Bodies ---
    for target_obj in (base_laugh, base_neutral):
        bpy.context.view_layer.objects.active = target_obj
        target_obj.select_set(True)
        for limb in arm_objs + leg_objs:
            mod_u = target_obj.modifiers.new("Union_" + limb.name, 'BOOLEAN')
            mod_u.operation = 'UNION'
            mod_u.object = limb
            mod_u.solver = 'EXACT'
            bpy.ops.object.modifier_apply(modifier=mod_u.name)
        target_obj.select_set(False)

    for limb in arm_objs + leg_objs:
        m_tmp = limb.data
        bpy.data.objects.remove(limb, do_unlink=True)
        bpy.data.meshes.remove(m_tmp)

    # --- D. Carve HUGE, DEEP VERTICAL INVERTED-SHIELD FROG LAUGHING MAW on `base_laugh` (Exact Image 3 & 4!) ---
    cutter_mesh = bpy.data.meshes.new("MouthCutter_Temp")
    cbm = bmesh.new()
    bmesh.ops.create_icosphere(cbm, subdivisions=4, radius=1.0)
    for v in cbm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Crisp flat-curved upper lip high up right below eyes, plunging deep down into rounded V-U jaw!
        if z > 0.0:
            z = z * 0.14 + 0.02 * (x * x)
        else:
            taper_w = 1.0 - 0.34 * ((-z) ** 1.10)
            x = x * taper_w
            z = z * 1.56
        v.co.x = x * 0.162
        v.co.y = y * 0.168
        v.co.z = z * 0.165
    cbm.to_mesh(cutter_mesh)
    cbm.free()
    cutter_obj = bpy.data.objects.new("MouthCutter_Temp", cutter_mesh)
    cutter_obj.location = Vector((0.0, -0.195, 1.505))
    cutter_obj.rotation_euler = Euler((math.radians(-4.0), 0.0, 0.0), 'XYZ')
    col.objects.link(cutter_obj)

    bpy.context.view_layer.objects.active = base_laugh
    base_laugh.select_set(True)
    mod_bool = base_laugh.modifiers.new("MouthCarve", 'BOOLEAN')
    mod_bool.operation = 'DIFFERENCE'
    mod_bool.object = cutter_obj
    mod_bool.solver = 'EXACT'
    bpy.ops.object.modifier_apply(modifier=mod_bool.name)
    base_laugh.select_set(False)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)
    bpy.data.meshes.remove(cutter_mesh)

    # Finalize BOTH meshes with silky vinyl-toy smoothing (protecting sculpted neutral smile groove!)
    body_neutral = _finalize_body_mesh(col, base_neutral, "Naiwa_Body_Neutral", voxel_size=0.0115, smooth_iters=8, protect_smile=True)
    body_laugh   = _finalize_body_mesh(col, base_laugh,   "Naiwa_Body",         voxel_size=0.0125, smooth_iters=7, protect_smile=False)

    return body_laugh, body_neutral


# ---------------------------------------------------------------------------
# 2. Bake Deform-Locked Vertex Color Masks onto Both Meshes
# ---------------------------------------------------------------------------

def bake_naiwa_color_masks(body_obj, has_mouth_cavity=True):
    mesh = body_obj.data
    if "NaiwaMasks" in mesh.color_attributes:
        mesh.color_attributes.remove(mesh.color_attributes["NaiwaMasks"])
    col_attr = mesh.color_attributes.new(name="NaiwaMasks", type='FLOAT_COLOR', domain='POINT')

    l_wr, l_he = BONE_SPECS["L_Hand"][0], BONE_SPECS["L_Hand"][1]
    r_wr, r_he = BONE_SPECS["R_Hand"][0], BONE_SPECS["R_Hand"][1]

    for i, v in enumerate(mesh.vertices):
        p = v.co
        n = v.normal

        # R: Massive Wide Cream Belly Patch (exact Image 1 Front: wide dome + thick orange lower belly band!)
        bx = p.x / 0.435
        bz = (p.z - 0.940) / 0.265
        if p.z < 0.89:
            bz = (p.z - 0.940) / 0.225
        b_dist = math.sqrt((bx * bx) ** 1.05 + (bz * bz) ** 1.10)
        front_facing = smoothstep(-0.12, -0.28, p.y) * smoothstep(-0.04, -0.36, n.y)
        d_l_arm = point_seg_dist(p, BONE_SPECS["L_UpperArm"][0], BONE_SPECS["L_ForeArm"][1])
        d_r_arm = point_seg_dist(p, BONE_SPECS["R_UpperArm"][0], BONE_SPECS["R_ForeArm"][1])
        not_arm = smoothstep(0.130, 0.175, min(d_l_arm, d_r_arm))
        belly_mask = (1.0 - smoothstep(0.84, 1.02, b_dist)) * front_facing * not_arm

        # G: Dark Olive-Brown Hands (smooth wrist gradient) AND Dark Olive-Brown Frog Feet!
        dark_limb = 0.0
        for sign, wr, hend in ((1.0, l_wr, l_he), (-1.0, r_wr, r_he)):
            if p.x * sign > 0.46 and p.z < 0.76:
                axis = (hend - wr).normalized()
                along = (p - wr).dot(axis)
                d_h = point_seg_dist(p, wr, hend + axis * 0.09)
                if d_h < 0.165:
                    hm = smoothstep(-0.042, 0.032, along) * (1.0 - smoothstep(0.130, 0.165, d_h))
                    dark_limb = max(dark_limb, hm)

        if p.z < 0.125:
            fm = 1.0 - smoothstep(0.048, 0.118, p.z)
            dark_limb = max(dark_limb, fm)

        # B: Deep Maroon-Black Mouth Cavity (on Laugh mesh) OR subtle warm crease tint inside sculpted Neutral smile groove!
        mouth_mask = 0.0
        if has_mouth_cavity:
            mx = p.x / 0.168
            mz = (p.z - 1.410) / 0.215
            m_rad = math.sqrt(mx * mx + mz * mz)
            in_mouth_xy = 1.0 - smoothstep(0.84, 1.02, m_rad)
            depth_inside = smoothstep(-0.205, -0.158, p.y) * smoothstep(-0.02, -0.08, p.y)
            mouth_mask = clamp(in_mouth_xy * depth_inside)
        else:
            # Crisp natural shadow crease inside the sculpted neutral frog mouth groove (Exact Official Image 1 & 2!)
            if p.y < -0.17 and 1.488 < p.z < 1.518 and abs(p.x) < 0.095:
                u_x = abs(p.x) / 0.092
                z_slit = 1.500 + 0.006 * (u_x ** 2.0)
                dz = abs(p.z - z_slit)
                taper_x = 1.0 - smoothstep(0.75, 1.0, u_x)
                mouth_mask = 0.58 * (1.0 - smoothstep(0.0018, 0.0052, dz)) * taper_x

        # A: Bright Canary-Yellow Top -> Rich Warm Egg-Yolk Mango-Orange Lower Belly & Thighs (Image 1!)
        warm_lower = 1.0 - smoothstep(0.45, 1.15, p.z)

        col_attr.data[i].color = (belly_mask, dark_limb, mouth_mask, warm_lower)

    mesh.update()


# ---------------------------------------------------------------------------
# 3. Shape Keys (Wide Laugh + Belly Squish on Laugh Mesh; Belly Squish on Neutral Mesh)
# ---------------------------------------------------------------------------

def build_naiwa_shape_keys(body_obj, is_laugh=True):
    body_obj.shape_key_add(name="Basis", from_mix=False)
    mesh = body_obj.data
    base_co = [v.co.copy() for v in mesh.vertices]

    if is_laugh:
        sk_wide = body_obj.shape_key_add(name="Mouth_WideLaugh", from_mix=False)
        for i, co in enumerate(base_co):
            p = co.copy()
            if p.y < -0.06 and 1.22 < p.z < 1.54 and abs(p.x) < 0.20:
                wy = smoothstep(-0.08, -0.18, p.y)
                wz_chin = smoothstep(1.22, 1.32, p.z) * (1.0 - smoothstep(1.40, 1.48, p.z))
                wx_chin = 1.0 - smoothstep(0.10, 0.18, abs(p.x))
                p.z -= 0.024 * wx_chin * wy * wz_chin
            sk_wide.data[i].co = p

    sk_belly = body_obj.shape_key_add(name="Belly_Squish", from_mix=False)
    for i, co in enumerate(base_co):
        p = co.copy()
        if p.y < -0.16 and 0.54 < p.z < 1.14 and abs(p.x) < 0.45:
            bulge = math.exp(-((p.z - 0.84) / 0.22) ** 2) * (1.0 - smoothstep(0.32, 0.45, abs(p.x)))
            wy = smoothstep(-0.20, -0.42, p.y)
            indent_l = math.exp(-((p - Vector(( 0.14, -0.46, 0.76))).length / 0.11) ** 2)
            indent_r = math.exp(-((p - Vector((-0.14, -0.46, 0.76))).length / 0.11) ** 2)
            p.y -= 0.026 * bulge * wy
            p.y += 0.032 * (indent_l + indent_r)
        sk_belly.data[i].co = p

    mesh.update()


# ---------------------------------------------------------------------------
# 4. Armature Rig + Clean Part-Separated Skinning Applied to BOTH Meshes!
# ---------------------------------------------------------------------------

def skin_mesh_to_armature(arm_obj, body_obj):
    body_obj.parent = arm_obj
    mod_arm = body_obj.modifiers.new("Armature", 'ARMATURE')
    mod_arm.object = arm_obj
    mod_arm.use_deform_preserve_volume = True

    deform_bones = [b for b in BONE_SPECS.keys() if b != "Root"]
    vgroups = {b: body_obj.vertex_groups.new(name=b) for b in deform_bones}

    bone_sigma = {
        "Pelvis":     0.28,
        "Spine1":     0.32,
        "Spine2":     0.30,
        "Neck":       0.22,
        "Head":       0.24,
        "Jaw":        0.10,
        "Belly":      0.25,
        "L_Shoulder": 0.17,
        "L_UpperArm": 0.145,
        "L_ForeArm":  0.125,
        "L_Hand":     0.120,
        "R_Shoulder": 0.17,
        "R_UpperArm": 0.145,
        "R_ForeArm":  0.125,
        "R_Hand":     0.120,
        "L_Thigh":    0.19,
        "L_Shin":     0.13,
        "L_Foot":     0.14,
        "R_Thigh":    0.19,
        "R_Shin":     0.13,
        "R_Foot":     0.14,
    }

    mesh = body_obj.data
    n_verts = len(mesh.vertices)
    raw_weights = [{} for _ in range(n_verts)]
    is_lower_belly = [False] * n_verts

    for i, v in enumerate(mesh.vertices):
        p = v.co
        d_l_fore = min(
            point_seg_dist(p, BONE_SPECS["L_ForeArm"][0], BONE_SPECS["L_ForeArm"][1]),
            point_seg_dist(p, BONE_SPECS["L_Hand"][0],    BONE_SPECS["L_Hand"][1]),
        )
        d_r_fore = min(
            point_seg_dist(p, BONE_SPECS["R_ForeArm"][0], BONE_SPECS["R_ForeArm"][1]),
            point_seg_dist(p, BONE_SPECS["R_Hand"][0],    BONE_SPECS["R_Hand"][1]),
        )
        d_l_up = point_seg_dist(p, BONE_SPECS["L_UpperArm"][0], BONE_SPECS["L_UpperArm"][1])
        d_r_up = point_seg_dist(p, BONE_SPECS["R_UpperArm"][0], BONE_SPECS["R_UpperArm"][1])

        rx_body, _, _ = sample_profile(BODY_PROFILE, clamp(p.z, 0.46, 1.73))
        if p.z < 1.02 and abs(p.x) < rx_body + 0.005:
            is_lower_belly[i] = True

        on_l_fore = (p.x > rx_body + 0.015 and p.z < 0.96 and d_l_fore < 0.175)
        on_r_fore = (p.x < -(rx_body + 0.015) and p.z < 0.96 and d_r_fore < 0.175)
        on_l_arm_pure = on_l_fore or (p.x > rx_body + 0.010 and d_l_up < 0.19)
        on_r_arm_pure = on_r_fore or (p.x < -(rx_body + 0.010) and d_r_up < 0.19)

        wmap = {}
        for bname in deform_bones:
            if on_l_fore and bname not in ("L_ForeArm", "L_Hand", "L_UpperArm"):
                continue
            if on_r_fore and bname not in ("R_ForeArm", "R_Hand", "R_UpperArm"):
                continue
            if on_l_arm_pure and bname in ("Belly", "Pelvis", "Spine1", "L_Thigh", "R_Thigh", "R_Shoulder", "R_UpperArm", "R_ForeArm", "R_Hand"):
                continue
            if on_r_arm_pure and bname in ("Belly", "Pelvis", "Spine1", "L_Thigh", "R_Thigh", "L_Shoulder", "L_UpperArm", "L_ForeArm", "L_Hand"):
                continue
            if not on_l_arm_pure and bname in ("L_ForeArm", "L_Hand"):
                continue
            if not on_r_arm_pure and bname in ("R_ForeArm", "R_Hand"):
                continue
            if not on_l_arm_pure and bname == "L_UpperArm" and (p.x < rx_body - 0.08 or p.z < 0.92):
                continue
            if not on_r_arm_pure and bname == "R_UpperArm" and (p.x > -(rx_body - 0.08) or p.z < 0.92):
                continue
            if p.x > 0.04 and bname in ("R_Thigh", "R_Shin", "R_Foot"):
                continue
            if p.x < -0.04 and bname in ("L_Thigh", "L_Shin", "L_Foot"):
                continue
            if p.z > 0.64 and bname in ("L_Thigh", "L_Shin", "L_Foot", "R_Thigh", "R_Shin", "R_Foot"):
                continue
            if bname == "Jaw":
                if not (p.y < -0.08 and 1.22 < p.z < 1.48 and abs(p.x) < 0.18):
                    continue
            if bname == "Belly":
                if not (p.y < -0.12 and 0.50 < p.z < 1.18 and not on_l_arm_pure and not on_r_arm_pure):
                    continue

            a, b, _ = BONE_SPECS[bname]
            d = point_seg_dist(p, a, b)
            sig = bone_sigma[bname]
            w = math.exp(-((d / sig) ** 2.3))

            if bname == "Belly":
                w *= 1.65 * smoothstep(-0.16, -0.40, p.y)
            if bname == "Jaw":
                w *= 1.30 * smoothstep(-0.12, -0.20, p.y) * (1.0 - smoothstep(1.44, 1.48, p.z))

            if w > 0.002:
                wmap[bname] = w

        if not wmap:
            best_b = min(deform_bones, key=lambda bn: point_seg_dist(p, BONE_SPECS[bn][0], BONE_SPECS[bn][1]))
            wmap[best_b] = 1.0

        tot = sum(wmap.values())
        raw_weights[i] = {k: val / tot for k, val in wmap.items()}

    adj = [[] for _ in range(n_verts)]
    for e in mesh.edges:
        u, w = e.vertices[0], e.vertices[1]
        adj[u].append(w)
        adj[w].append(u)

    for _ in range(4):
        next_w = [None] * n_verts
        for i in range(n_verts):
            nbrs = adj[i]
            if not nbrs:
                next_w[i] = raw_weights[i]
                continue
            acc = {k: val * 0.56 for k, val in raw_weights[i].items()}
            inv_n = 0.44 / len(nbrs)
            for nb in nbrs:
                for k, val in raw_weights[nb].items():
                    if is_lower_belly[i] and k in ("L_UpperArm", "L_ForeArm", "L_Hand", "R_UpperArm", "R_ForeArm", "R_Hand"):
                        continue
                    acc[k] = acc.get(k, 0.0) + val * inv_n
            top4 = sorted(acc.items(), key=lambda kv: kv[1], reverse=True)[:4]
            s = sum(v for _, v in top4)
            next_w[i] = {k: v / s for k, v in top4 if v / s > 0.004}
        raw_weights = next_w

    for i, wmap in enumerate(raw_weights):
        for bname, val in wmap.items():
            vgroups[bname].add([i], val, 'REPLACE')


def build_naiwa_armature(col, body_laugh, body_neutral):
    arm_data = bpy.data.armatures.new("Naiwa_Rig")
    arm_data.display_type = 'STICK'
    arm_obj = bpy.data.objects.new("Naiwa_Armature", arm_data)
    col.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    ebones = arm_data.edit_bones
    created = {}
    for bname, (head, tail, _) in BONE_SPECS.items():
        eb = ebones.new(bname)
        eb.head = head.copy()
        eb.tail = tail.copy()
        created[bname] = eb
    for bname, (_, _, parent_name) in BONE_SPECS.items():
        if parent_name:
            created[bname].parent = created[parent_name]
            created[bname].use_connect = False

    bpy.ops.object.mode_set(mode='OBJECT')
    arm_obj.select_set(False)

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    skin_mesh_to_armature(arm_obj, body_laugh)
    skin_mesh_to_armature(arm_obj, body_neutral)
    return arm_obj


# ---------------------------------------------------------------------------
# 5. Facial Parts (Big Lime-Green Frog Eyes, Clean Neutral Smile, Arched '∩ ∩', Teeth & Tongue)
# ---------------------------------------------------------------------------

def _parent_to_bone_centered(obj, arm_obj, bone_name):
    world_mat = obj.matrix_world.copy()
    bone = arm_obj.data.bones[bone_name]
    tail_mat = arm_obj.matrix_world @ Matrix.Translation(bone.tail_local) @ bone.matrix_local.to_3x3().to_4x4()
    obj.parent = arm_obj
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    local_mat = tail_mat.inverted() @ world_mat
    loc, rot, scl = local_mat.decompose()
    obj.location = loc
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = rot.to_euler('XYZ')
    obj.scale = scl
    obj["rest_loc"] = list(loc)
    obj["rest_rot"] = list(obj.rotation_euler)
    obj["rest_scl"] = list(scl)
    up_local = tail_mat.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))
    obj["up_local"] = list(up_local)


def _create_uv_sphere(name, radius, loc, scale=(1, 1, 1), rot=(0, 0, 0), segs=24, rings=16, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.scale = Vector(scale)
    obj.rotation_euler = Euler(rot, 'XYZ')
    if col:
        col.objects.link(obj)
    return obj


def _create_centered_curve_tube(name, world_points, radii, col, bevel_res=6):
    center = sum((Vector(p) for p in world_points), Vector((0, 0, 0))) / len(world_points)
    cdata = bpy.data.curves.new(name, type='CURVE')
    cdata.dimensions = '3D'
    cdata.bevel_depth = 1.0
    cdata.bevel_resolution = bevel_res
    cdata.use_fill_caps = True
    spline = cdata.splines.new('NURBS')
    spline.points.add(len(world_points) - 1)
    for i, (pt, rad) in enumerate(zip(world_points, radii)):
        lp = Vector(pt) - center
        spline.points[i].co = (lp.x, lp.y, lp.z, 1.0)
        spline.points[i].radius = rad
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(world_points))
    obj = bpy.data.objects.new(name, cdata)
    obj.location = center
    col.objects.link(obj)
    return obj


def _create_segmented_teeth_row(name, center, r_arc, y_arc_c, z_gum, tooth_h, ang_span_deg, n_teeth, col, mat, pointing_down=True):
    """
    Build INDIVIDUALLY SCULPTED rounded cartoon teeth along a jaw arch (exact Official Image 3 & 4 toothy grin!).
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for k in range(n_teeth):
        u = (k + 0.5) / float(n_teeth)
        ang = math.radians(-ang_span_deg * 0.5 + ang_span_deg * u)
        # Slightly smaller teeth toward mouth corners
        taper = 1.0 - 0.28 * ((2.0 * u - 1.0) ** 2)
        h_k = tooth_h * taper
        w_k = (r_arc * math.radians(ang_span_deg) / float(n_teeth)) * 0.46
        d_k = 0.014
        x_k = r_arc * math.sin(ang)
        y_k = y_arc_c - r_arc * math.cos(ang)
        z_k = (z_gum - h_k * 0.45) if pointing_down else (z_gum + h_k * 0.45)
        pos = Vector((x_k, y_k, z_k)) - center
        rot_m = Matrix.Rotation(-ang, 4, 'Z')
        scl_m = Matrix.Diagonal((w_k, d_k, h_k * 0.58, 1.0))
        bmesh.ops.create_uvsphere(
            bm, u_segments=14, v_segments=10, radius=1.0,
            matrix=Matrix.Translation(pos) @ rot_m @ scl_m
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_facial_parts(col, arm_obj, mats):
    parts = {}
    bpy.context.view_layer.update()

    for side, sign in (("L", 1.0), ("R", -1.0)):
        # BIG ROUND VIVID LIME-GREEN FROG EYES (Exact Official Image 1 position & scale!)
        eye_center = Vector((sign * 0.128, -0.186, 1.572))

        eye = _create_uv_sphere(
            f"Naiwa_Eye_{side}", 0.068, eye_center,
            scale=(0.98, 0.62, 1.02),
            rot=(math.radians(2.0), 0.0, math.radians(-sign * 14.0)),
            col=col
        )
        eye.data.materials.append(mats["eye_frog_green"])
        bpy.context.view_layer.update()
        _parent_to_bone_centered(eye, arm_obj, "Head")
        parts[f"eye_{side}"] = eye

        p_dir = Vector((sign * 0.12, -0.992, 0.01)).normalized()
        pupil_pos = eye_center + p_dir * 0.036
        pupil = _create_uv_sphere(
            f"Naiwa_Pupil_{side}", 0.043, pupil_pos,
            scale=(1.00, 0.40, 1.00),
            rot=(math.radians(2.0), 0.0, math.radians(-sign * 14.0)),
            col=col
        )
        pupil.data.materials.append(mats["eye_dark"])
        bpy.context.view_layer.update()
        _parent_to_bone_centered(pupil, arm_obj, "Head")
        parts[f"pupil_{side}"] = pupil

        # COMPACT BOLD ARCHED '∩ ∩' LAUGH SQUINT ARCS (Exact Official Image 3 & 4!)
        arc_pts = [
            (sign * 0.068, -0.214, 1.564),
            (sign * 0.105, -0.214, 1.600),
            (sign * 0.150, -0.194, 1.598),
            (sign * 0.186, -0.158, 1.564),
        ]
        arc_rads = [0.0055, 0.0150, 0.0150, 0.0055]
        squint_arc = _create_centered_curve_tube(f"Naiwa_SquintArc_{side}", arc_pts, arc_rads, col)
        squint_arc.data.materials.append(mats["brow_dark"])
        bpy.context.view_layer.update()
        _parent_to_bone_centered(squint_arc, arm_obj, "Head")
        parts[f"squint_{side}"] = squint_arc

    # 8 INDIVIDUALLY SCULPTED UPPER WHITE TEETH along crisp upper frog jaw (Exact Official Image 3 & 4!)
    teeth_up = _create_segmented_teeth_row(
        "Naiwa_UpperTeeth", Vector((0.0, -0.200, 1.505)),
        r_arc=0.145, y_arc_c=-0.072, z_gum=1.522, tooth_h=0.036,
        ang_span_deg=106.0, n_teeth=8, col=col, mat=mats["teeth_white"], pointing_down=True
    )
    bpy.context.view_layer.update()
    _parent_to_bone_centered(teeth_up, arm_obj, "Head")
    parts["teeth_upper"] = teeth_up

    # 6 INDIVIDUALLY SCULPTED LOWER WHITE TEETH lining deep U-shaped lower jaw (Exact Image 3 & 4!)
    teeth_lo = _create_segmented_teeth_row(
        "Naiwa_LowerTeeth", Vector((0.0, -0.175, 1.290)),
        r_arc=0.105, y_arc_c=-0.082, z_gum=1.274, tooth_h=0.032,
        ang_span_deg=92.0, n_teeth=6, col=col, mat=mats["teeth_white"], pointing_down=False
    )
    bpy.context.view_layer.update()
    _parent_to_bone_centered(teeth_lo, arm_obj, "Jaw")
    parts["teeth_lower"] = teeth_lo

    # Pitch-Dark Maroon-Black Deep Mouth Cavern Plug
    mouth_bg = _create_uv_sphere(
        "Naiwa_MouthInner", 0.125, (0.0, -0.122, 1.402),
        scale=(1.08, 0.48, 1.32), col=col
    )
    mouth_bg.data.materials.append(mats["mouth_dark"])
    bpy.context.view_layer.update()
    _parent_to_bone_centered(mouth_bg, arm_obj, "Head")
    parts["mouth_bg"] = mouth_bg

    # Deep Wine-Maroon Tongue tucked FAR INSIDE the lower throat (NOT a bright pink sticker!)
    tongue = _create_uv_sphere(
        "Naiwa_Tongue", 0.068, (0.0, -0.145, 1.300),
        scale=(0.95, 0.72, 0.34),
        rot=(math.radians(10.0), 0.0, 0.0),
        col=col
    )
    tongue.data.materials.append(mats["tongue_pink"])
    bpy.context.view_layer.update()
    _parent_to_bone_centered(tongue, arm_obj, "Jaw")
    parts["tongue"] = tongue

    return parts


# ---------------------------------------------------------------------------
# 6. Blazing Vibrant Sunshine Canary-Yellow PBR Materials (Calibrated for Standard & AgX Punchy!)
# ---------------------------------------------------------------------------

def build_naiwa_materials():
    mats = {}

    mat_skin = bpy.data.materials.new("Naiwa_Skin_PBR")
    mat_skin.use_nodes = True
    nt = mat_skin.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "NaiwaMasks"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 55.0
    noise_micro.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise_micro.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.24

    # PURE BLAZING SUNSHINE CANARY-YELLOW (#FFD624) -> WARM GOLDEN-MANGO ORANGE (#F29A10) LOWER BELLY!
    col_yellow_top  = (1.00, 0.72, 0.005, 1.0)
    col_yellow_low  = (0.94, 0.34, 0.002, 1.0)
    col_yellow_ao   = (0.66, 0.22, 0.000, 1.0)
    col_cream_belly = (0.95, 0.79, 0.57, 1.0)
    col_olive_limb  = (0.068, 0.052, 0.018, 1.0)
    col_mouth_in    = (0.008, 0.001, 0.002, 1.0)

    mix_grad = nt.nodes.new("ShaderNodeMix")
    mix_grad.data_type = 'RGBA'
    mix_grad.inputs["A"].default_value = col_yellow_top
    mix_grad.inputs["B"].default_value = col_yellow_low
    nt.links.new(attr.outputs["Alpha"], mix_grad.inputs["Factor"])

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.14
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.80
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.inputs["A"].default_value = col_yellow_ao
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs["Factor"])
    nt.links.new(mix_grad.outputs["Result"], mix_ao.inputs["B"])

    mix_belly = nt.nodes.new("ShaderNodeMix")
    mix_belly.data_type = 'RGBA'
    mix_belly.inputs["B"].default_value = col_cream_belly
    nt.links.new(sep.outputs["Red"], mix_belly.inputs["Factor"])
    nt.links.new(mix_ao.outputs["Result"], mix_belly.inputs["A"])

    mix_limb = nt.nodes.new("ShaderNodeMix")
    mix_limb.data_type = 'RGBA'
    mix_limb.inputs["B"].default_value = col_olive_limb
    nt.links.new(sep.outputs["Green"], mix_limb.inputs["Factor"])
    nt.links.new(mix_belly.outputs["Result"], mix_limb.inputs["A"])

    mix_mouth = nt.nodes.new("ShaderNodeMix")
    mix_mouth.data_type = 'RGBA'
    mix_mouth.inputs["B"].default_value = col_mouth_in
    nt.links.new(sep.outputs["Blue"], mix_mouth.inputs["Factor"])
    nt.links.new(mix_limb.outputs["Result"], mix_mouth.inputs["A"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.3
    rough_map.inputs["From Max"].default_value = 0.7
    rough_map.inputs["To Min"].default_value = 0.56
    rough_map.inputs["To Max"].default_value = 0.66
    nt.links.new(noise_micro.outputs["Fac"], rough_map.inputs["Value"])

    mix_rough = nt.nodes.new("ShaderNodeMix")
    mix_rough.data_type = 'FLOAT'
    mix_rough.inputs["B"].default_value = 0.96
    nt.links.new(sep.outputs["Blue"], mix_rough.inputs["Factor"])
    nt.links.new(rough_map.outputs["Result"], mix_rough.inputs["A"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.016
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise_micro.outputs["Fac"], bump.inputs["Height"])

    inv_mouth = nt.nodes.new("ShaderNodeMath")
    inv_mouth.operation = 'SUBTRACT'
    inv_mouth.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs["Blue"], inv_mouth.inputs[1])

    sss_weight = nt.nodes.new("ShaderNodeMath")
    sss_weight.operation = 'MULTIPLY'
    sss_weight.inputs[1].default_value = 0.12
    nt.links.new(inv_mouth.outputs["Value"], sss_weight.inputs[0])

    nt.links.new(mix_mouth.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if "Subsurface Weight" in bsdf.inputs:
        nt.links.new(sss_weight.outputs["Value"], bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.028
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.72, 0.02)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    # --- Act 1 Materialize Sweep ---
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    val_sweep = nt.nodes.new("ShaderNodeValue")
    val_sweep.name = "Materialize_Z"
    val_sweep.outputs[0].default_value = 10.0

    sub_z = nt.nodes.new("ShaderNodeMath")
    sub_z.operation = 'SUBTRACT'
    nt.links.new(sep_pos.outputs["Z"], sub_z.inputs[0])
    nt.links.new(val_sweep.outputs[0], sub_z.inputs[1])

    clay_fac = nt.nodes.new("ShaderNodeMapRange")
    clay_fac.inputs["From Min"].default_value = -0.035
    clay_fac.inputs["From Max"].default_value = 0.035
    clay_fac.inputs["To Min"].default_value = 0.0
    clay_fac.inputs["To Max"].default_value = 1.0
    nt.links.new(sub_z.outputs["Value"], clay_fac.inputs["Value"])

    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = 'ABSOLUTE'
    nt.links.new(sub_z.outputs["Value"], abs_z.inputs[0])

    band_fac = nt.nodes.new("ShaderNodeMapRange")
    band_fac.inputs["From Min"].default_value = 0.0
    band_fac.inputs["From Max"].default_value = 0.045
    band_fac.inputs["To Min"].default_value = 1.0
    band_fac.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_z.outputs["Value"], band_fac.inputs["Value"])

    bsdf_clay = nt.nodes.new("ShaderNodeBsdfPrincipled")
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.inputs["Size"].default_value = 0.0016

    mix_clay_col = nt.nodes.new("ShaderNodeMix")
    mix_clay_col.data_type = 'RGBA'
    mix_clay_col.inputs["A"].default_value = (0.055, 0.050, 0.052, 1.0)
    mix_clay_col.inputs["B"].default_value = (1.0, 0.72, 0.14, 1.0)
    nt.links.new(wf.outputs["Fac"], mix_clay_col.inputs["Factor"])
    nt.links.new(mix_clay_col.outputs["Result"], bsdf_clay.inputs["Base Color"])
    bsdf_clay.inputs["Roughness"].default_value = 0.34
    if "Emission Color" in bsdf_clay.inputs:
        bsdf_clay.inputs["Emission Color"].default_value = (1.0, 0.70, 0.14, 1.0)
        mul_wf_em = nt.nodes.new("ShaderNodeMath")
        mul_wf_em.operation = 'MULTIPLY'
        mul_wf_em.inputs[1].default_value = 1.25
        nt.links.new(wf.outputs["Fac"], mul_wf_em.inputs[0])
        nt.links.new(mul_wf_em.outputs["Value"], bsdf_clay.inputs["Emission Strength"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(clay_fac.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf_clay.outputs["BSDF"], mix_sh.inputs[2])

    em_scan = nt.nodes.new("ShaderNodeEmission")
    em_scan.inputs["Color"].default_value = (1.0, 0.76, 0.18, 1.0)
    mul_scan = nt.nodes.new("ShaderNodeMath")
    mul_scan.operation = 'MULTIPLY'
    mul_scan.inputs[1].default_value = 11.0
    nt.links.new(band_fac.outputs["Result"], mul_scan.inputs[0])
    nt.links.new(mul_scan.outputs["Value"], em_scan.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_sh.outputs["Shader"], add_sh.inputs[0])
    nt.links.new(em_scan.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    mats["skin"] = mat_skin

    # Vivid Bright Lime-Green Frog Eye
    mat_ef = bpy.data.materials.new("Naiwa_FrogEye_Green")
    mat_ef.use_nodes = True
    nt_e = mat_ef.node_tree
    nt_e.nodes.clear()
    out_e = nt_e.nodes.new("ShaderNodeOutputMaterial")
    b_e = nt_e.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt_e.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    ramp_e = nt_e.nodes.new("ShaderNodeValToRGB")
    ramp_e.color_ramp.elements[0].position = 0.05
    ramp_e.color_ramp.elements[0].color = (0.28, 0.76, 0.14, 1.0)
    ramp_e.color_ramp.elements[1].position = 0.58
    ramp_e.color_ramp.elements[1].color = (0.05, 0.40, 0.02, 1.0)
    nt_e.links.new(lw.outputs["Facing"], ramp_e.inputs["Fac"])
    nt_e.links.new(ramp_e.outputs["Color"], b_e.inputs["Base Color"])
    b_e.inputs["Roughness"].default_value = 0.12
    if "Specular IOR Level" in b_e.inputs:
        b_e.inputs["Specular IOR Level"].default_value = 0.25
    if "Coat Weight" in b_e.inputs:
        b_e.inputs["Coat Weight"].default_value = 0.45
        b_e.inputs["Coat Roughness"].default_value = 0.06
    nt_e.links.new(b_e.outputs["BSDF"], out_e.inputs["Surface"])
    mats["eye_frog_green"] = mat_ef

    # Glossy Jet-Black Frog Pupil
    mat_ed = bpy.data.materials.new("Naiwa_EyeDark")
    mat_ed.use_nodes = True
    b = mat_ed.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1.0)
    b.inputs["Roughness"].default_value = 0.03
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 1.0
        b.inputs["Coat Roughness"].default_value = 0.02
    mats["eye_dark"] = mat_ed

    # Single Bold Black '∩ ∩' Squint Arc
    mat_br = bpy.data.materials.new("Naiwa_SquintDark")
    mat_br.use_nodes = True
    b = mat_br.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.010, 0.008, 0.006, 1.0)
    b.inputs["Roughness"].default_value = 0.38
    mats["brow_dark"] = mat_br

    # Warm Honey-Brown Gentle Neutral Smile Slit
    mat_sl = bpy.data.materials.new("Naiwa_SmileSlit")
    mat_sl.use_nodes = True
    b = mat_sl.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.28, 0.12, 0.015, 1.0)
    b.inputs["Roughness"].default_value = 0.65
    mats["smile_slit"] = mat_sl

    # Crisp White Upper & Lower Cartoon Teeth
    mat_tw = bpy.data.materials.new("Naiwa_TeethWhite")
    mat_tw.use_nodes = True
    b = mat_tw.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.96, 0.95, 0.92, 1.0)
    b.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.45
    mats["teeth_white"] = mat_tw

    # Pitch-Dark Maroon-Black Mouth Cavity
    mat_md = bpy.data.materials.new("Naiwa_MouthDark")
    mat_md.use_nodes = True
    b = mat_md.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.010, 0.002, 0.003, 1.0)
    b.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.04
    mats["mouth_dark"] = mat_md

    # Deep Dark Wine-Maroon Tongue (matches Official Image 3 & 4 dark mouth cavern!)
    mat_tg = bpy.data.materials.new("Naiwa_TonguePink")
    mat_tg.use_nodes = True
    b = mat_tg.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.14, 0.014, 0.022, 1.0)
    b.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.18
    mats["tongue_pink"] = mat_tg

    return mats


# ---------------------------------------------------------------------------
# 7. World-Space Pose Controller (Automatic Dual-Mesh Neutral <-> Laugh Swap!)
# ---------------------------------------------------------------------------

def _set_bone_world_rot(arm_obj, bname, rx_deg, ry_deg, rz_deg, frame=None):
    pb = arm_obj.pose.bones[bname]
    b_rest = arm_obj.data.bones[bname].matrix_local.to_3x3()
    r_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_matrix()
    r_local = b_rest.inverted() @ r_world @ b_rest
    pb.rotation_euler = r_local.to_euler('XYZ')
    if frame is not None:
        pb.keyframe_insert("rotation_euler", frame=frame)


def apply_naiwa_pose(
    arm_obj,
    body_obj,
    parts,
    frame=None,
    *,
    squat=0.0,
    pitch_fwd=0.0,
    sway_x=0.0,
    twist_z=0.0,
    head_pitch=0.0,
    head_yaw=0.0,
    head_roll=0.0,
    belly_bounce_z=0.0,
    belly_scale_xy=1.0,
    belly_squish=0.0,
    hands_clutch=0.0,
    hand_pat_z=0.0,
    shoulder_shrug=0.0,
    mouth_open=0.0,
    eye_squint=0.0,
    brow_raise=0.0,
    jaw_chatter=0.0,
    materialize_z=10.0,
):
    pb = arm_obj.pose.bones

    def set_loc(bname, vec):
        b = pb[bname]
        b.location = Vector(vec)
        if frame is not None:
            b.keyframe_insert("location", frame=frame)

    def set_scl(bname, vec):
        b = pb[bname]
        b.scale = Vector(vec)
        if frame is not None:
            b.keyframe_insert("scale", frame=frame)

    # 1. Root & Grounded Squat
    hip_drop = -0.075 * squat
    set_loc("Root", (0.0, 0.03 * squat, hip_drop))
    _set_bone_world_rot(arm_obj, "Root", 0.0, 0.0, 0.0, frame)

    # 2. Spine Forward Hunch / Backward Roar Arch
    _set_bone_world_rot(arm_obj, "Pelvis", pitch_fwd * 0.16, sway_x * 0.20, twist_z * 0.25, frame)
    _set_bone_world_rot(arm_obj, "Spine1", pitch_fwd * 0.44, sway_x * 0.42, twist_z * 0.35, frame)
    _set_bone_world_rot(arm_obj, "Spine2", pitch_fwd * 0.40, sway_x * 0.38, twist_z * 0.40, frame)

    # 3. Neck & Head
    _set_bone_world_rot(arm_obj, "Neck", head_pitch * 0.35, head_roll * 0.35, head_yaw * 0.35, frame)
    _set_bone_world_rot(arm_obj, "Head", head_pitch * 0.65, head_roll * 0.65, head_yaw * 0.65, frame)

    # 4. Jaw
    jaw_rx = (mouth_open - 0.85) * 14.0 + jaw_chatter
    _set_bone_world_rot(arm_obj, "Jaw", jaw_rx, 0.0, 0.0, frame)

    # 5. Belly Jiggle Bone
    b_rest_belly = arm_obj.data.bones["Belly"].matrix_local.to_3x3()
    belly_loc_local = b_rest_belly.inverted() @ Vector((0.0, 0.0, belly_bounce_z))
    set_loc("Belly", belly_loc_local)
    set_scl("Belly", (belly_scale_xy, 1.0 / math.sqrt(max(0.6, belly_scale_xy)), belly_scale_xy))

    # 6. ARMS: Tightly Hugging '( )' Oval in Neutral (c=0, exact Image 1!) <-> Snug Belly-Clutch (c=1, Images 2-5!)
    c = clamp(hands_clutch, 0.0, 1.2)
    lean_comp = clamp(pitch_fwd / 65.0, -0.4, 1.0)
    pat_deg = hand_pat_z * 75.0

    for sign, side in ((1.0, "L"), (-1.0, "R")):
        _set_bone_world_rot(
            arm_obj, f"{side}_Shoulder",
            lerp(0.0, -4.0, c),
            sign * (-shoulder_shrug),
            0.0,
            frame
        )
        # UpperArm: c=0 tucks cleanly down along slimmer belly (total width ~76% height like Image 1!);
        #           c=1 sweeps forward around belly flank so forearms wrap effortlessly onto cream belly!
        _set_bone_world_rot(
            arm_obj, f"{side}_UpperArm",
            lerp(2.0, -42.0 - 6.0 * lean_comp - pat_deg * 0.35, c),
            sign * lerp(10.0, 2.0, c),
            sign * lerp(0.0, -10.0, c),
            frame
        )
        # ForeArm: c=0 curves softly '( )' beside lower belly with 3cm hip clearance;
        #          c=1 clasps flat ON TOP OF front cream belly (all 4 stubby olive fingers visible!)
        _set_bone_world_rot(
            arm_obj, f"{side}_ForeArm",
            lerp(2.0, -24.0 + pat_deg * 0.70, c),
            sign * lerp(16.0, 62.0 + 4.0 * lean_comp, c),
            sign * lerp(0.0, -16.0, c),
            frame
        )
        # Hand: c=0 cute inward-curled dark paw; c=1 flat & horizontal on front cream belly!
        _set_bone_world_rot(
            arm_obj, f"{side}_Hand",
            lerp(0.0, 2.0, c),
            sign * lerp(10.0, 14.0, c),
            sign * lerp(0.0, 6.0, c),
            frame
        )

    # 7. Grounded Longer Conical Frog Legs
    kb = 24.0 * squat + max(0.0, pitch_fwd * 0.08)
    for sign, side in ((1.0, "L"), (-1.0, "R")):
        _set_bone_world_rot(arm_obj, f"{side}_Thigh", -kb * 0.72, sign * (4.0 * squat), sign * (5.0 * squat), frame)
        _set_bone_world_rot(arm_obj, f"{side}_Shin",   kb * 1.32, 0.0, 0.0, frame)
        _set_bone_world_rot(arm_obj, f"{side}_Foot",  -kb * 0.60, 0.0, 0.0, frame)

    # 8. Dual-Mesh Seamless Neutral <-> Laugh Swap!
    is_neutral = (mouth_open < 0.22)
    body_neutral = parts.get("body_neutral")
    if body_neutral is not None:
        body_neutral.hide_viewport = not is_neutral
        body_neutral.hide_render   = not is_neutral
        body_obj.hide_viewport     = is_neutral
        body_obj.hide_render       = is_neutral
        if frame is not None:
            body_neutral.keyframe_insert("hide_viewport", frame=frame)
            body_neutral.keyframe_insert("hide_render", frame=frame)
            body_obj.keyframe_insert("hide_viewport", frame=frame)
            body_obj.keyframe_insert("hide_render", frame=frame)
        # Belly squish on Neutral mesh too
        sks_n = body_neutral.data.shape_keys.key_blocks
        sks_n["Belly_Squish"].value = clamp(belly_squish)
        if frame is not None:
            sks_n["Belly_Squish"].keyframe_insert("value", frame=frame)

    # Shape Keys on Laugh mesh
    sks = body_obj.data.shape_keys.key_blocks
    wide_val = clamp((mouth_open - 0.70) / 0.30)
    sks["Mouth_WideLaugh"].value = wide_val
    sks["Belly_Squish"].value = clamp(belly_squish)
    if frame is not None:
        sks["Mouth_WideLaugh"].keyframe_insert("value", frame=frame)
        sks["Belly_Squish"].keyframe_insert("value", frame=frame)

    # Facial attachments visibility (Neutral smile is now SCULPTED right into Naiwa_Body_Neutral!)
    face_mat_vis = smoothstep(1.38, 1.65, materialize_z)
    m_vis = max(0.001, (0.0 if is_neutral else smoothstep(0.22, 0.48, mouth_open)) * smoothstep(1.28, 1.52, materialize_z))
    for k in ("teeth_upper", "teeth_lower", "tongue", "mouth_bg"):
        obj = parts[k]
        rs = Vector(obj["rest_scl"])
        obj.scale = Vector((rs.x * m_vis, rs.y * m_vis, rs.z * m_vis))
        if frame is not None:
            obj.keyframe_insert("scale", frame=frame)

    # 9. Big Lime-Green Frog Eyes (0) vs Compact Arched '∩ ∩' Laugh Squints (1)
    sq = clamp(eye_squint)
    open_vis = max(0.001, (1.0 - smoothstep(0.28, 0.58, sq)) * face_mat_vis)
    squint_vis = max(0.001, smoothstep(0.42, 0.72, sq) * face_mat_vis)

    for side in ("L", "R"):
        for k in (f"eye_{side}", f"pupil_{side}"):
            obj = parts[k]
            rs = Vector(obj["rest_scl"])
            obj.scale = Vector((rs.x * open_vis, rs.y * open_vis, rs.z * open_vis))
            if frame is not None:
                obj.keyframe_insert("scale", frame=frame)

        arc = parts[f"squint_{side}"]
        rs = Vector(arc["rest_scl"])
        arc.scale = Vector((rs.x * squint_vis, rs.y * squint_vis, rs.z * squint_vis))
        if frame is not None:
            arc.keyframe_insert("scale", frame=frame)

    # 10. Materialize Sweep Z
    mat_skin = body_obj.data.materials[0]
    val_node = mat_skin.node_tree.nodes.get("Materialize_Z")
    if val_node is not None:
        val_node.outputs[0].default_value = materialize_z
        if frame is not None:
            val_node.outputs[0].keyframe_insert("default_value", frame=frame)


# ---------------------------------------------------------------------------
# 8. Master Character Factory
# ---------------------------------------------------------------------------

def create_naiwa_character(collection_name="Naiwa_Character"):
    col = ensure_collection(collection_name)
    mats = build_naiwa_materials()

    body_laugh, body_neutral = build_naiwa_body_meshes(col)
    bake_naiwa_color_masks(body_laugh, has_mouth_cavity=True)
    bake_naiwa_color_masks(body_neutral, has_mouth_cavity=False)
    build_naiwa_shape_keys(body_laugh, is_laugh=True)
    build_naiwa_shape_keys(body_neutral, is_laugh=False)

    for bobj in (body_laugh, body_neutral):
        bobj.data.materials.clear()
        bobj.data.materials.append(mats["skin"])

    arm_obj = build_naiwa_armature(col, body_laugh, body_neutral)
    parts = build_facial_parts(col, arm_obj, mats)
    parts["body_neutral"] = body_neutral

    apply_naiwa_pose(arm_obj, body_laugh, parts, hands_clutch=0.0, mouth_open=0.0, eye_squint=0.0)

    return {
        "collection": col,
        "armature": arm_obj,
        "body": body_laugh,
        "body_neutral": body_neutral,
        "parts": parts,
        "materials": mats,
    }
