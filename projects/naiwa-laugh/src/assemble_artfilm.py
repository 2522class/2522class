"""
Naiwa (奶蛙) v8 Artistic Documentary & Commercial Promo — 1920x1080 Editorial Compositor & H.264 Encoder.
Inspired by the refined obsidian-void breakdown, 3-column museum gallery, poetic subtitle, and
minimalist sunburst end-card aesthetic of BV1VxmdzSE6E.

Timeline (24 fps, 1056 frames = 44.00s, 1920x1080 Full HD):
  Act 1 (  0..131,  5.5s): Bright minimalist off-white UI typing prompt hook -> dissolve to obsidian
  Act 2 (132..251,  5.0s): Obsidian split-screen — real Python code (left) × 180° wireframe-to-PBR 3D (right)
  Act 3 (252..383,  5.5s): Obsidian 3-column museum gallery (`MODEL / 001`, `RIG / 002`, `FACE / 003`)
  Act 4 (384..527,  6.0s): Dark obsidian plinth materialize reveal + live scan HUD + v1..v8 evolution ribbon
  Act 5A(528..605,  3.25s): Radiant sunlit cyclorama — Neutral Official-Image-1 stare -> anticipation
  Act 5B(606..743,  5.75s): Explosive v8 捧腹大笑 synced to viral laugh audio
  Act 6 (744..863,  5.0s): 56mm Macro 14-Tooth Portrait + 115° 3D Orbit
  Act 7 (864..959,  4.0s): Poetic wide slow dolly-back + centered white editorial subtitle
  Act 8 (960..1055, 4.0s): Minimalist obsidian-gold sunburst brand end card

Usage:
  python assemble_artfilm.py --qa-sheet    # Render 6-panel visual layout QA contact sheet immediately
  python assemble_artfilm.py               # Encode full 1056-frame 1920x1080 H.264 + AAC 48kHz MP4
"""

import os
import sys
import math
import time
import argparse
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PASS_BASE = os.path.join(THIS_DIR, "out", "artfilm_passes")
AUDIO_WAV = os.path.join(THIS_DIR, "out", "audio", "artfilm_master.wav")
OUT_MP4 = os.path.join(THIS_DIR, "out", "naiwa_v8_artfilm_promo.mp4")
QA_SHEET = os.path.join(THIS_DIR, "out", "artfilm_layout_qa_6.png")
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

W, H = 1920, 1080
FPS = 24
TOTAL_FRAMES = 1056  # 44.00s

# Palette (inspired by BV1VxmdzSE6E)
BG_LIGHT = (245, 245, 247)       # #F5F5F7 Apple-clean minimalist opening
BG_DARK = (6, 7, 10)             # #06070A Deep museum obsidian void
CARD_DARK = (13, 15, 20)
INK_DARK = (26, 28, 34)
INK_MUTED = (118, 122, 134)
WHITE_SOFT = (244, 244, 242)
WHITE_PURE = (255, 255, 255)
GOLD = (224, 174, 84)            # Warm editorial amber-gold
GOLD_BRIGHT = (248, 208, 122)
GOLD_DIM = (146, 114, 58)
CROSS_GRAY = (118, 122, 132)

# Fonts
FONT_SERIF_CN = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
FONT_SANS_CN = r"C:\Windows\Fonts\msyh.ttc"
FONT_SANS_CN_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_SANS_CN_LIGHT = r"C:\Windows\Fonts\msyhl.ttc"
FONT_TECH = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_BOLD = r"C:\Windows\Fonts\consolab.ttf"

_FONT_CACHE = {}


def get_font(path, size, weight=None):
    key = (path, size, weight)
    if key not in _FONT_CACHE:
        p = path if os.path.exists(path) else FONT_SANS_CN
        f = ImageFont.truetype(p, size)
        if weight is not None:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
        _FONT_CACHE[key] = f
    return _FONT_CACHE[key]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-8))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-8))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def ease_out_cubic(x):
    t = clamp(x)
    return 1.0 - (1.0 - t) ** 3


# ---------------------------------------------------------------------------
# Reusable Editorial Vector Primitives
# ---------------------------------------------------------------------------

def draw_tracked_text(draw, x, y, text, font, fill, tracking=3, anchor="lt"):
    """Draw Latin/uppercase technical text with generous gallery tracking."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    bbox = draw.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]

    if anchor[0] == "m":
        cx = x - total_w * 0.5
    elif anchor[0] == "r":
        cx = x - total_w
    else:
        cx = float(x)

    if len(anchor) > 1 and anchor[1] == "m":
        cy = y - th * 0.5 - bbox[1]
    elif len(anchor) > 1 and anchor[1] == "b":
        cy = y - th - bbox[1]
    else:
        cy = float(y)

    for ch, cw in zip(text, widths):
        draw.text((cx, cy), ch, font=font, fill=fill)
        cx += cw + tracking
    return total_w


def draw_crosshair(draw, cx, cy, arm=7, color=(120, 124, 134, 150), width=1):
    """Subtle museum-grade corner `+` crosshair from BV1VxmdzSE6E."""
    draw.line([(cx - arm, cy), (cx + arm, cy)], fill=color, width=width)
    draw.line([(cx, cy - arm), (cx, cy + arm)], fill=color, width=width)


def draw_corner_crosshairs(draw, x0, y0, x1, y1, arm=7, alpha=145):
    col = (*CROSS_GRAY, int(alpha))
    draw_crosshair(draw, x0, y0, arm, col)
    draw_crosshair(draw, x1, y0, arm, col)
    draw_crosshair(draw, x0, y1, arm, col)
    draw_crosshair(draw, x1, y1, arm, col)


def draw_sunburst(overlay, cx, cy, radius=18, angle_deg=0.0, alpha=1.0, glow=True):
    """Minimalist warm golden-amber radial sunburst emblem inspired by BV1VxmdzSE6E."""
    if alpha <= 0.01:
        return
    if glow:
        g_size = int(radius * 5.2)
        g_img = Image.new("RGBA", (g_size, g_size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g_img)
        gc = g_size // 2
        for k in range(4, 0, -1):
            rr = radius * (0.45 + 0.38 * k)
            ga = int(alpha * (38 / k))
            gd.ellipse((gc - rr, gc - rr, gc + rr, gc + rr), fill=(235, 178, 72, ga))
        g_img = g_img.filter(ImageFilter.GaussianBlur(radius=max(2, radius * 0.35)))
        overlay.alpha_composite(g_img, (int(cx - gc), int(cy - gc)))

    d = ImageDraw.Draw(overlay)
    n_rays = 24
    for i in range(n_rays):
        ang = math.radians(angle_deg + i * (360.0 / n_rays))
        is_major = (i % 2 == 0)
        r_in = radius * (0.30 if is_major else 0.42)
        r_out = radius * (1.00 if is_major else 0.72)
        x0 = cx + r_in * math.cos(ang)
        y0 = cy + r_in * math.sin(ang)
        x1 = cx + r_out * math.cos(ang)
        y1 = cy + r_out * math.sin(ang)
        c = GOLD_BRIGHT if is_major else GOLD
        a = int(alpha * (235 if is_major else 155))
        w = max(1, int(radius * 0.065)) if is_major else 1
        d.line([(x0, y0), (x1, y1)], fill=(*c, a), width=w)
    r_core = max(2.0, radius * 0.22)
    d.ellipse((cx - r_core, cy - r_core, cx + r_core, cy + r_core), fill=(*GOLD_BRIGHT, int(alpha * 245)))


def draw_header_bar(overlay, section_left, section_num, right_tag, alpha=1.0, angle_deg=0.0):
    """Consistent BV1VxmdzSE6E editorial top bar: tiny sunburst + SECTION / 02 on left, faint tag on right."""
    if alpha <= 0.01:
        return
    draw_sunburst(overlay, 86, 62, radius=13, angle_deg=angle_deg, alpha=alpha, glow=True)
    d = ImageDraw.Draw(overlay)
    f_tag = get_font(FONT_TECH, 19)
    a_main = int(alpha * 225)
    a_dim = int(alpha * 115)
    w1 = draw_tracked_text(d, 114, 52, section_left, f_tag, (*WHITE_SOFT, a_main), tracking=4)
    draw_tracked_text(d, 114 + w1 + 20, 52, "/", f_tag, (*GOLD_DIM, a_dim), tracking=2)
    draw_tracked_text(d, 114 + w1 + 48, 52, section_num, f_tag, (*GOLD, a_main), tracking=4)
    draw_tracked_text(d, W - 82, 52, right_tag, f_tag, (*CROSS_GRAY, int(alpha * 110)), tracking=4, anchor="rt")


def make_radial_vignette_bg(base_rgb, center_rgb, strength=1.0):
    """Precompute smooth 1920x1080 radial studio gradient."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.55)
    ny = (yy - H * 0.46) / (H * 0.58)
    r = np.clip(np.sqrt(nx * nx + ny * ny), 0.0, 1.2)
    w = np.clip(1.0 - (r ** 1.65) * 0.85 * strength, 0.0, 1.0)[..., None]
    c0 = np.array(base_rgb, dtype=np.float32)
    c1 = np.array(center_rgb, dtype=np.float32)
    img = np.clip(c0 * (1.0 - w) + c1 * w, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGB")


# Cached backgrounds & soft edge masks
BG_LIGHT_IMG = make_radial_vignette_bg((232, 234, 240), (250, 250, 252), strength=0.9)
BG_DARK_IMG = make_radial_vignette_bg((4, 5, 8), (11, 13, 19), strength=0.85)


def make_edge_feather_mask(w, h, pad=44, pad_bottom=None):
    """Soft edge alpha mask so obsidian 3D pass frames melt invisibly into #06070A canvas."""
    pb = pad if pad_bottom is None else pad_bottom
    x = np.minimum(np.arange(w), np.arange(w)[::-1]).astype(np.float32)
    y_top = np.arange(h).astype(np.float32)
    y_bot = np.arange(h)[::-1].astype(np.float32)
    mx = np.clip(x / float(pad), 0.0, 1.0)
    my = np.minimum(np.clip(y_top / float(pad), 0.0, 1.0), np.clip(y_bot / float(pb), 0.0, 1.0))
    mx = mx * mx * (3.0 - 2.0 * mx)
    my = my * my * (3.0 - 2.0 * my)
    m = (np.outer(my, mx) * 255.0).astype(np.uint8)
    return Image.fromarray(m, "L")


MASK_CODE3D = make_edge_feather_mask(840, 840, pad=54)
MASK_GAL = make_edge_feather_mask(524, 664, pad=42, pad_bottom=82)

# Subtle warm cinema vignette overlay for sunlit Finale
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W * 0.5) / (W * 0.62)) ** 2 + ((_yy - H * 0.48) / (H * 0.64)) ** 2)
_vig_a = np.clip((_r - 0.72) / 0.58, 0.0, 1.0) ** 1.8 * 68.0
FINALE_VIGNETTE = Image.fromarray(
    np.dstack([
        np.full((H, W), 18, dtype=np.uint8),
        np.full((H, W), 14, dtype=np.uint8),
        np.full((H, W), 10, dtype=np.uint8),
        _vig_a.astype(np.uint8),
    ]),
    "RGBA",
)


def load_pass_frame(pass_name, idx, fallback_indices=None):
    """Load a rendered Blender pass PNG; in QA mode falls back gracefully to nearest preview frame."""
    d = os.path.join(PASS_BASE, pass_name)
    p = os.path.join(d, f"f_{idx:04d}.png")
    if os.path.exists(p) and os.path.getsize(p) > 2500:
        return Image.open(p).convert("RGB")
    if fallback_indices:
        for fi in fallback_indices:
            pf = os.path.join(d, f"f_{fi:04d}.png")
            if os.path.exists(pf) and os.path.getsize(pf) > 2500:
                return Image.open(pf).convert("RGB")
    # Last resort: pick any existing png in folder
    if os.path.isdir(d):
        files = sorted([fn for fn in os.listdir(d) if fn.endswith(".png")])
        if files:
            return Image.open(os.path.join(d, files[0])).convert("RGB")
    return Image.new("RGB", (960, 960), BG_DARK)


def blend_with_color(img_rgb, target_rgb, factor):
    if factor <= 0.001:
        return img_rgb
    if factor >= 0.999:
        return Image.new("RGB", img_rgb.size, target_rgb)
    bg = Image.new("RGB", img_rgb.size, target_rgb)
    return Image.blend(img_rgb, bg, factor)


# ---------------------------------------------------------------------------
# ACT 1 (f=0..131, 5.5s): Minimalist Off-White Prompt UI Opening Hook
# ---------------------------------------------------------------------------

PROMPT_TEXT = "用 Blender 从零代码雕刻奶蛙角色，打磨潮玩级圆润轮廓与 14 颗独立白牙，演绎极具感染力的捧腹大笑。"


def _wrap_cn_text(draw, text, font, max_w):
    lines = []
    cur = ""
    no_start = set("，。、；：！？）】》")
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if draw.textlength(cur + ch, font=font) > max_w and cur and ch not in no_start:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def render_act1(f):
    """f in 0..131 (0.00s..5.50s)."""
    canvas = BG_LIGHT_IMG.copy().convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # Top subtle badge
    f_top_en = get_font(FONT_TECH, 18)
    f_head = get_font(FONT_SERIF_CN, 58, weight=500)
    f_prompt = get_font(FONT_SANS_CN, 31)
    f_chip = get_font(FONT_TECH, 19)
    f_chip_cn = get_font(FONT_SANS_CN, 19)

    intro_a = ease_out_cubic(f / 18.0)
    y_shift = int((1.0 - intro_a) * 18)

    # Subtle top-left brand cue
    draw_tracked_text(
        d, W // 2, 192 + y_shift,
        "PROCEDURAL 3D  /  MAKING-OF DOCUMENTARY",
        f_top_en, (142, 146, 158, int(intro_a * 220)), tracking=5, anchor="mt"
    )
    # Centered clean prompt headline (echoing BV1VxmdzSE6E opening hook)
    d.text(
        (W // 2, 246 + y_shift),
        "今天想构建什么？",
        font=f_head, fill=(24, 26, 32, int(intro_a * 255)), anchor="mt"
    )

    # Floating minimalist white prompt card with soft ambient drop shadow
    cx0, cy0, cx1, cy1 = 380, 386 + y_shift, 1540, 682 + y_shift
    rad = 34

    # Soft shadow layer
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((cx0, cy0 + 14, cx1, cy1 + 18), radius=rad, fill=(24, 30, 48, int(intro_a * 26)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=24))
    canvas.alpha_composite(sh)

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(
        (cx0, cy0, cx1, cy1), radius=rad,
        fill=(255, 255, 255, int(intro_a * 252)),
        outline=(226, 229, 236, int(intro_a * 255)), width=2
    )

    # Typing progress synced to keystrokes in build_artfilm_audio.py (f=11..114 -> 0.45s..4.75s)
    type_u = clamp((f - 10) / 102.0)
    n_chars = int(round(type_u * len(PROMPT_TEXT)))
    shown = PROMPT_TEXT[:n_chars]
    lines = _wrap_cn_text(d, shown, f_prompt, (cx1 - cx0) - 110)

    ty = cy0 + 48
    last_x = cx0 + 54
    last_y = ty
    for li, line in enumerate(lines):
        ly = ty + li * 52
        d.text((cx0 + 54, ly), line, font=f_prompt, fill=(32, 35, 42, 255))
        last_x = cx0 + 54 + d.textlength(line, font=f_prompt)
        last_y = ly

    # Blinking cursor
    if f < 119:
        cursor_on = (f < 114) or ((f // 6) % 2 == 0)
        if cursor_on:
            d.rectangle((last_x + 4, last_y + 4, last_x + 7, last_y + 38), fill=(214, 154, 48, 255))

    # Bottom row inside card: attachment chips + circular warm-gold submit button
    chip_y = cy1 - 74
    chips = [
        ("Blender 5.3", (244, 245, 248), (68, 72, 84)),
        ("naiwa_character.py", (244, 245, 248), (68, 72, 84)),
        ("v8 · 双网格精雕", (253, 243, 218), (154, 100, 16)),
    ]
    kx = cx0 + 52
    for label, bg_c, fg_c in chips:
        is_cn = any(ord(c) > 127 for c in label)
        cf = f_chip_cn if is_cn else f_chip
        tw = d.textlength(label, font=cf)
        cw = int(tw + 34)
        d.rounded_rectangle((kx, chip_y, kx + cw, chip_y + 40), radius=20, fill=(*bg_c, 255), outline=(228, 228, 232, 255), width=1)
        d.text((kx + cw * 0.5, chip_y + 20), label, font=cf, fill=(*fg_c, 255), anchor="mm")
        kx += cw + 14

    # Enter / Send button pulses warmly on audio enter-chime at f=119 (t=4.95s)!
    bx, by = cx1 - 68, chip_y + 20
    br = 25
    pressed = smoothstep(115, 119, f)
    btn_fill = (
        int(lerp(32, 226, pressed)),
        int(lerp(34, 166, pressed)),
        int(lerp(42, 62, pressed)),
        255,
    )
    if pressed > 0.05:
        ring_r = br + int(18 * smoothstep(118, 126, f))
        ring_a = int(170 * (1.0 - smoothstep(118, 128, f)))
        if ring_a > 2:
            d.ellipse((bx - ring_r, by - ring_r, bx + ring_r, by + ring_r), outline=(226, 166, 62, ring_a), width=3)
    d.ellipse((bx - br, by - br, bx + br, by + br), fill=btn_fill)
    # Clean upward arrow vector inside button
    d.line([(bx, by + 9), (bx, by - 8)], fill=(255, 255, 255, 255), width=3)
    d.line([(bx - 7, by - 2), (bx, by - 9), (bx + 7, by - 2)], fill=(255, 255, 255, 255), width=3)

    # Bottom quiet footnote
    draw_tracked_text(
        d, W // 2, 770 + y_shift,
        "PYTHON PROCEDURAL MODELING  ·  22-BONE ARMATURE  ·  EEVEE REALTIME",
        get_font(FONT_TECH, 17), (150, 154, 164, int(intro_a * 210)), tracking=4, anchor="mt"
    )

    out = canvas.convert("RGB")
    # Smooth fade-in from white on first 10 frames, dissolve into #06070A obsidian void on f=120..131!
    if f < 10:
        out = blend_with_color(out, BG_LIGHT, 1.0 - f / 10.0)
    if f >= 120:
        out = blend_with_color(out, BG_DARK, smootherstep(120, 131, f))
    return out


# ---------------------------------------------------------------------------
# ACT 2 (f=132..251, 5.0s): Obsidian Split-Screen — Python Code × 3D Model
# ---------------------------------------------------------------------------

CODE_LINES = [
    ("# naiwa_character.py — v8 Procedural Spline-Loft Architecture", "cmt"),
    ("BODY_PROFILE = [", "code"),
    ("    # (z,    rx,    ry_f,  ry_b)  — Silk Pear Silhouette", "cmt"),
    ("    (0.32,  0.54,  0.52,  0.50),  # Lower belly base", "num"),
    ("    (0.74,  0.71,  0.72,  0.60),  # Peak chubby belly", "num"),
    ("    (1.26,  0.46,  0.43,  0.40),  # Soft frog shoulder", "num"),
    ("    (1.68,  0.29,  0.28,  0.28),  # Wide-set eye brow", "num"),
    ("    (1.86,  0.00,  0.00,  0.00),  # Smooth dome crown", "num"),
    ("]", "code"),
    ("", "code"),
    ("def build_naiwa_body_meshes(col):", "def"),
    ("    # Dual-Mesh Architecture: zero dimple in neutral pose", "cmt"),
    ("    body_neutral = loft_analytical_body(BODY_PROFILE, sub=3)", "code"),
    ("    carve_horizontal_frog_smile(body_neutral, depth=0.022)", "call"),
    ("    body_laugh   = carve_triangular_laugh_maw(body_neutral)", "call"),
    ("    teeth_set    = sculpt_individual_teeth(upper=8, lower=6)", "call"),
    ("    arms, legs   = create_catmull_rom_limbs(knots=28)", "call"),
    ("    bind_armature(rig_bones=22, dual_mesh=True)", "call"),
    ("    return body_neutral, body_laugh, teeth_set", "kw"),
]


def _color_for_code(kind):
    if kind == "cmt":
        return (108, 118, 134)
    if kind == "def":
        return (242, 198, 108)
    if kind == "kw":
        return (230, 148, 92)
    if kind == "call":
        return (148, 206, 238)
    if kind == "num":
        return (196, 214, 178)
    return (218, 222, 230)


def render_act2(f, qa_mode=False):
    """f in 132..251 -> local_f in 0..119 (pass_code3d 1-to-1!)."""
    lf = clamp(f - 132, 0, 119)
    lf_i = int(lf)
    canvas = BG_DARK_IMG.copy().convert("RGBA")

    # Right side: 3D wireframe->PBR turntable (960x960 -> 840x840 feathered into obsidian void!)
    img3d = load_pass_frame("pass_code3d", lf_i, fallback_indices=[60, 15, 105] if qa_mode else None)
    img3d = img3d.resize((840, 840), Image.Resampling.LANCZOS).convert("RGBA")
    img3d.putalpha(MASK_CODE3D)
    rx0, ry0 = 995, 112
    canvas.alpha_composite(img3d, (rx0, ry0))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ent = ease_out_cubic(lf / 18.0)
    draw_header_bar(overlay, "PYTHON", "01", "PROCEDURAL TOPOLOGY", alpha=ent, angle_deg=lf * 0.6)

    d = ImageDraw.Draw(overlay)
    # Left editorial title + big amber hero metrics
    f_title = get_font(FONT_SERIF_CN, 50, weight=500)
    f_sub = get_font(FONT_SANS_CN_LIGHT, 21)
    f_num = get_font(FONT_TECH, 54)
    f_unit = get_font(FONT_SANS_CN, 20)
    f_code = get_font(FONT_MONO, 19)
    f_meta = get_font(FONT_TECH, 17)

    lx = 92
    d.text((lx, 134), "代码即雕刻 · 程序化建模", font=f_title, fill=(*WHITE_SOFT, int(ent * 255)))
    d.text((lx, 206), "从解析廓形方程到 Catmull-Rom 样条放样，全程纯 Python 在 Blender 5.3 内构建", font=f_sub, fill=(158, 162, 174, int(ent * 230)))

    # Hero counter animation
    cnt_u = smootherstep(0, 48, lf)
    verts_val = int(round(47450 * cnt_u))
    iter_val = max(1, int(round(8 * cnt_u)))
    bones_val = int(round(22 * cnt_u))

    stats = [
        (f"{verts_val:,}", "精雕顶点"),
        (f"0{iter_val}", "轮形体迭代"),
        (f"{bones_val:02d}", "根骨骼绑定"),
    ]
    sx = lx
    for sval, slabel in stats:
        d.text((sx, 266), sval, font=f_num, fill=(*GOLD_BRIGHT, int(ent * 255)))
        d.text((sx + 2, 326), slabel, font=f_unit, fill=(166, 170, 182, int(ent * 220)))
        sx += 250

    # Code panel frame with delicate `+` corner crosshairs (zero heavy border clutter!)
    px0, py0, px1, py1 = lx, 388, 930, 962
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(11, 13, 18, int(ent * 215)), outline=(34, 38, 48, int(ent * 220)), width=1)
    draw_corner_crosshairs(d, px0, py0, px1, py1, arm=7, alpha=ent * 165)

    # Top tiny file indicator inside code panel
    draw_tracked_text(d, px0 + 26, py0 + 18, "SRC  /  NAIWA_CHARACTER.PY", f_meta, (*GOLD, int(ent * 210)), tracking=3)
    d.line([(px0 + 24, py0 + 46), (px1 - 24, py0 + 46)], fill=(34, 38, 48, int(ent * 220)), width=1)

    # Reveal code lines progressively across Act 2
    n_vis = int(clamp((lf + 8) / 4.2, 1, len(CODE_LINES)))
    cy = py0 + 62
    for idx in range(n_vis):
        line_txt, kind = CODE_LINES[idx]
        line_a = int(ent * clamp(((lf + 8) / 4.2 - idx) * 2.2) * 245)
        col = _color_for_code(kind)
        # Line number
        d.text((px0 + 24, cy), f"{idx + 1:02d}", font=f_code, fill=(70, 76, 90, line_a))
        # Active subtle highlight on newest revealed line
        if idx == n_vis - 1 and lf < 92:
            d.rectangle((px0 + 58, cy - 2, px1 - 24, cy + 23), fill=(224, 174, 84, int(ent * 24)))
        d.text((px0 + 64, cy), line_txt, font=f_code, fill=(*col, line_a))
        cy += 26

    # Right 3D viewport subtle corner crosshairs & sweep readout
    vx0, vy0, vx1, vy1 = 1008, 136, 1830, 946
    draw_corner_crosshairs(d, vx0, vy0, vx1, vy1, arm=8, alpha=ent * 160)
    sweep_u = smootherstep(0.08, 0.86, lf / 119.0)
    mode_lbl = "WIREFRAME TOPOLOGY" if sweep_u < 0.25 else ("SPLINE LOFT SWEEP" if sweep_u < 0.85 else "V8 SILK PBR SHADER")
    draw_tracked_text(d, (vx0 + vx1) // 2, vy1 + 20, f"VIEWPORT  /  {mode_lbl}", f_meta, (*GOLD, int(ent * 220)), tracking=4, anchor="mt")

    canvas.alpha_composite(overlay)
    out = canvas.convert("RGB")
    if lf < 10:
        out = blend_with_color(out, BG_DARK, 1.0 - lf / 10.0)
    if lf >= 110:
        out = blend_with_color(out, BG_DARK, smootherstep(110, 119, lf))
    return out


# ---------------------------------------------------------------------------
# ACT 3 (f=252..383, 5.5s): 3-Column Museum Asset Gallery (BV1VxmdzSE6E Homage!)
# ---------------------------------------------------------------------------

def render_act3(f, qa_mode=False):
    """f in 252..383 (132 frames = 2 full 360° loops of 66-frame museum specimens)."""
    lf = int(clamp(f - 252, 0, 131))
    loop_i = lf % 66
    canvas = BG_DARK_IMG.copy().convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    ent = ease_out_cubic(lf / 16.0)
    draw_header_bar(overlay, "BLENDER", "02", "ASSET BREAKDOWN", alpha=ent, angle_deg=72.0 + lf * 0.6)

    d = ImageDraw.Draw(overlay)
    f_title = get_font(FONT_SERIF_CN, 52, weight=500)
    f_cap = get_font(FONT_SERIF_CN, 28, weight=500)
    f_tag = get_font(FONT_TECH, 17)

    # Centered refined serif title (echoing "112 个可复用模型" in final_step_31.png!)
    d.text((W // 2, 118), "三大核心工艺拆解", font=f_title, fill=(*WHITE_SOFT, int(ent * 255)), anchor="mt")

    # 3 Symmetrical Museum Columns synced to the 3 audio lock-in chimes (f=263, 272, 282 -> lf=11, 20, 30)
    specs = [
        ("pass_gal_01", 344,  "圆润主体", "MODEL", "001",  6),
        ("pass_gal_02", 960,  "透视骨骼", "RIG",   "002", 16),
        ("pass_gal_03", 1576, "狂笑头雕", "FACE",  "003", 26),
    ]

    for pname, cx, cn_title, en_lbl, en_num, start_lf in specs:
        sp_a = ease_out_cubic((lf - start_lf) / 14.0)
        if sp_a <= 0.01:
            continue
        im = load_pass_frame(pname, loop_i, fallback_indices=[12] if qa_mode else None)
        im = im.resize((524, 664), Image.Resampling.LANCZOS).convert("RGBA")
        if sp_a < 0.999:
            arr_m = (np.array(MASK_GAL, dtype=np.float32) * sp_a).astype(np.uint8)
            im.putalpha(Image.fromarray(arr_m, "L"))
        else:
            im.putalpha(MASK_GAL)

        y_off = int((1.0 - sp_a) * 16)
        px = cx - 262
        py = 212 + y_off
        canvas.alpha_composite(im, (px, py))

        # Subtle `+` corner crosshairs framing each specimen (exact BV1VxmdzSE6E style!)
        draw_corner_crosshairs(d, cx - 252, 224 + y_off, cx + 252, 862 + y_off, arm=7, alpha=sp_a * 145)

        # Centered Chinese title + warm-gold tracked metadata below
        d.text((cx, 902 + y_off), cn_title, font=f_cap, fill=(*WHITE_SOFT, int(sp_a * 245)), anchor="mt")
        meta_txt = f"{en_lbl}   /   {en_num}"
        draw_tracked_text(d, cx, 948 + y_off, meta_txt, f_tag, (*GOLD, int(sp_a * 220)), tracking=3, anchor="mt")

    canvas.alpha_composite(overlay)
    out = canvas.convert("RGB")
    if lf < 10:
        out = blend_with_color(out, BG_DARK, 1.0 - lf / 10.0)
    if lf >= 120:
        out = blend_with_color(out, BG_DARK, smootherstep(120, 131, lf))
    return out


# ---------------------------------------------------------------------------
# ACT 4 (f=384..527, 6.0s): Obsidian Plinth Materialize Reveal + Evolution HUD
# ---------------------------------------------------------------------------

def render_act4(f, qa_mode=False):
    """f in 384..527 -> local_f in 0..143 (pass_materialize 1-to-1!)."""
    lf = int(clamp(f - 384, 0, 143))
    base = load_pass_frame("pass_materialize", lf, fallback_indices=[72, 128, 20] if qa_mode else None)
    base = base.resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # Sleek cinema letterbox bars that gently open out on f=506..527 into sunlit Act 5!
    open_u = smootherstep(122, 143, lf)
    bar_h = int(lerp(56, 0, open_u))
    if bar_h > 0:
        d.rectangle((0, 0, W, bar_h), fill=(4, 5, 8, 255))
        d.rectangle((0, H - bar_h, W, H), fill=(4, 5, 8, 255))

    hud_a = ease_out_cubic(lf / 16.0) * (1.0 - smootherstep(120, 136, lf))
    if hud_a > 0.01:
        # Subtle dark bottom atmospheric scrim behind HUD readouts for 100% legibility
        scrim4 = np.zeros((240, W, 4), dtype=np.uint8)
        g4 = np.linspace(0.0, 1.0, 240) ** 1.35
        scrim4[:, :, 0] = 5
        scrim4[:, :, 1] = 6
        scrim4[:, :, 2] = 9
        scrim4[:, :, 3] = (g4 * 165.0 * hud_a).astype(np.uint8)[:, None]
        overlay.alpha_composite(Image.fromarray(scrim4, "RGBA"), (0, H - 240 - bar_h))

        # Left subtle technical readout (stays cleanly in left obsidian margin!)
        f_tag = get_font(FONT_TECH, 19)
        f_title = get_font(FONT_SERIF_CN, 44, weight=500)
        f_sub = get_font(FONT_SANS_CN_LIGHT, 20)
        f_pct = get_font(FONT_TECH, 46)

        draw_sunburst(overlay, 86, 108, radius=12, angle_deg=140.0 + lf * 0.8, alpha=hud_a, glow=True)
        d = ImageDraw.Draw(overlay)
        w1 = draw_tracked_text(d, 114, 98, "BLENDER", f_tag, (*WHITE_SOFT, int(hud_a * 225)), tracking=4)
        draw_tracked_text(d, 114 + w1 + 18, 98, "/   03", f_tag, (*GOLD, int(hud_a * 225)), tracking=4)

        d.text((76, 146), "质感重塑", font=f_title, fill=(*WHITE_SOFT, int(hud_a * 245)))
        d.text((76, 208), "次表面散射硅胶肤质 · 黄金扫描合成", font=f_sub, fill=(176, 180, 192, int(hud_a * 225)))

        # Laser scan progress synced to render_artfilm.py (u=0.10..0.78 -> lf=14..112) & audio sparkle at lf=115!
        scan_u = smootherstep(14, 114, lf)
        pct = int(round(scan_u * 100))
        d.text((76, 824), f"{pct:03d}%", font=f_pct, fill=(*GOLD_BRIGHT, int(hud_a * 250)))

        # Minimal golden hairline progress bar
        bx0, by0, bx1 = 76, 888, 404
        d.line([(bx0, by0), (bx1, by0)], fill=(70, 74, 88, int(hud_a * 200)), width=2)
        if scan_u > 0.005:
            bx_cur = int(lerp(bx0, bx1, scan_u))
            d.line([(bx0, by0), (bx_cur, by0)], fill=(*GOLD_BRIGHT, int(hud_a * 255)), width=3)
            d.ellipse((bx_cur - 4, by0 - 4, bx_cur + 4, by0 + 4), fill=(255, 236, 180, int(hud_a * 255)))

        stage_txt = "WIREFRAME SCAN" if scan_u < 0.35 else ("PBR SKIN SYNTHESIS" if scan_u < 0.98 else "COMPLETE  /  V8 FINAL")
        draw_tracked_text(d, 76, 906, stage_txt, get_font(FONT_TECH, 17), (*GOLD, int(hud_a * 235)), tracking=3)

        # Bottom-right compact iteration evolution ribbon (v1 -> v8), positioned cleanly right of legs!
        steps = [
            ("v1", "初版雏形"),
            ("v4", "蛙形重构"),
            ("v7", "双网格绑定"),
            ("v7.5", "独立分瓣牙"),
            ("v8", "圆润定稿"),
        ]
        f_ver = get_font(FONT_TECH, 17)
        f_vcn = get_font(FONT_SANS_CN, 16)
        active_idx = min(4, int(scan_u * 4.95))
        rx_start = 1358
        ry = 880
        for idx, (ver, vlbl) in enumerate(steps):
            cx = rx_start + idx * 116
            is_act = (idx <= active_idx)
            is_cur = (idx == active_idx)
            dot_c = GOLD_BRIGHT if is_cur else (GOLD if is_act else (94, 98, 112))
            if idx < len(steps) - 1:
                line_c = GOLD if idx < active_idx else (62, 66, 78)
                d.line([(cx + 8, ry), (cx + 108, ry)], fill=(*line_c, int(hud_a * 210)), width=1)
            r_dot = 5 if is_cur else 3
            d.ellipse((cx - r_dot, ry - r_dot, cx + r_dot, ry + r_dot), fill=(*dot_c, int(hud_a * 250)))
            d.text((cx, ry - 25), ver, font=f_ver, fill=(*(GOLD_BRIGHT if is_cur else WHITE_SOFT if is_act else (142, 146, 158)), int(hud_a * 240)), anchor="mm")
            d.text((cx, ry + 25), vlbl, font=f_vcn, fill=(*(WHITE_SOFT if is_cur else (172, 176, 188) if is_act else (116, 120, 132)), int(hud_a * 230)), anchor="mm")

    base.alpha_composite(overlay)
    out = base.convert("RGB")
    if lf < 10:
        out = blend_with_color(out, BG_DARK, 1.0 - lf / 10.0)
    # Radiant warm-white flash bloom dissolve into sunlit Act 5 on final 8 frames!
    if lf >= 136:
        out = blend_with_color(out, (252, 250, 246), smootherstep(136, 143, lf) * 0.85)
    return out


# ---------------------------------------------------------------------------
# ACTS 5–7 (f=528..959, 18.0s): Radiant Sunlit Grand Finale + Poetic Subtitle
# ---------------------------------------------------------------------------

def render_acts5_to_7(f, qa_mode=False):
    """f in 528..959 -> local_f in 0..431 (pass_finale 1-to-1!)."""
    lf = int(clamp(f - 528, 0, 431))
    fb = [20, 108, 140, 186, 240, 304, 376] if qa_mode else None
    base = load_pass_frame("pass_finale", lf, fallback_indices=fb)
    base = base.resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
    base.alpha_composite(FINALE_VIGNETTE)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    f_tag = get_font(FONT_TECH, 18)
    f_note = get_font(FONT_SANS_CN, 21)

    # Subtle top-left unobtrusive dark-frosted pill during Act 5A & early 5B (leaves character 100% pure!)
    if lf < 145:
        a = ease_out_cubic(lf / 14.0) * (1.0 - smootherstep(126, 145, lf))
        lbl = "FINAL RENDER  /  NEUTRAL RIG" if lf < 78 else "FINAL PERFORMANCE  /  LAUGH RIG"
        sub = "标准蛙形待机 · 憋笑蓄力" if lf < 78 else "双网格无缝切换 · 捧腹大笑"
        d.rounded_rectangle((68, 52, 428, 122), radius=14, fill=(18, 20, 26, int(a * 145)))
        draw_tracked_text(d, 90, 64, lbl, f_tag, (*GOLD_BRIGHT, int(a * 240)), tracking=2)
        d.text((90, 88), sub, font=f_note, fill=(*WHITE_PURE, int(a * 235)))

    # Act 6A (lf=216..275): 56mm Macro 14-Tooth Portrait — minimal bottom-left note
    elif 220 <= lf <= 272:
        a = ease_out_cubic((lf - 220) / 10.0) * (1.0 - smootherstep(262, 272, lf))
        d.rounded_rectangle((68, 954, 488, 1014), radius=12, fill=(18, 20, 26, int(a * 140)))
        draw_tracked_text(d, 90, 974, "01  /", f_tag, (*GOLD_BRIGHT, int(a * 240)), tracking=2)
        d.text((146, 970), "14 颗独立分瓣白牙 · 表情绑定特写", font=f_note, fill=(*WHITE_PURE, int(a * 235)))

    # Act 6B (lf=276..335): 115° 3D Orbit — minimal bottom-left note
    elif 280 <= lf <= 332:
        a = ease_out_cubic((lf - 280) / 10.0) * (1.0 - smootherstep(322, 332, lf))
        d.rounded_rectangle((68, 954, 470, 1014), radius=12, fill=(18, 20, 26, int(a * 140)))
        draw_tracked_text(d, 90, 974, "02  /", f_tag, (*GOLD_BRIGHT, int(a * 240)), tracking=2)
        d.text((146, 970), "360° 潮玩级样条放样圆润轮廓", font=f_note, fill=(*WHITE_PURE, int(a * 235)))

    # Act 7 (lf=336..431): Poetic Callback Slow Pullback — Centered Serif Editorial Subtitle (BV1VxmdzSE6E 01:27!)
    elif lf >= 344:
        sub_a = ease_out_cubic((lf - 344) / 20.0) * (1.0 - smootherstep(416, 430, lf))
        if sub_a > 0.01:
            # Refined warm-charcoal bottom atmospheric scrim so white NotoSerifSC floats with IMAX cinema poise
            sc_arr = np.zeros((250, W, 4), dtype=np.uint8)
            grad = np.linspace(0.0, 1.0, 250) ** 1.35
            sc_arr[:, :, 0] = 12
            sc_arr[:, :, 1] = 11
            sc_arr[:, :, 2] = 15
            sc_arr[:, :, 3] = (grad * 176.0 * sub_a).astype(np.uint8)[:, None]
            overlay.alpha_composite(Image.fromarray(sc_arr, "RGBA"), (0, H - 250))

            d = ImageDraw.Draw(overlay)
            f_poetic = get_font(FONT_SERIF_CN, 42, weight=500)
            poetic_txt = "每一道圆润弧线，都为这一声大笑而生。"
            d.text((W // 2 + 2, 982), poetic_txt, font=f_poetic, fill=(8, 8, 12, int(sub_a * 190)), anchor="mm")
            d.text((W // 2, 980), poetic_txt, font=f_poetic, fill=(255, 253, 248, int(sub_a * 255)), anchor="mm")

    base.alpha_composite(overlay)
    out = base.convert("RGB")
    # Smooth bright bloom settle on first 8 frames
    if lf < 8:
        out = blend_with_color(out, (252, 250, 246), (1.0 - lf / 8.0) * 0.78)
    # Graceful poetic dissolve into obsidian dark end card on final 14 frames!
    if lf >= 418:
        out = blend_with_color(out, BG_DARK, smootherstep(418, 431, lf))
    return out


# ---------------------------------------------------------------------------
# ACT 8 (f=960..1055, 4.0s): Minimalist Obsidian-Gold Sunburst End Card
# ---------------------------------------------------------------------------

def render_act8(f):
    """f in 960..1055 -> local_f in 0..95 (echoing BV1VxmdzSE6E 01:36 end card!)."""
    lf = int(clamp(f - 960, 0, 95))
    canvas = BG_DARK_IMG.copy().convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    ent = ease_out_cubic(lf / 22.0)
    fade_out = 1.0 - smootherstep(78, 95, lf)
    a = ent * fade_out

    # Centered animated warm-gold radial sunburst emblem
    breath = 1.0 + 0.04 * math.sin(lf * 0.10)
    draw_sunburst(overlay, W // 2, 376, radius=int(56 * breath), angle_deg=lf * 0.55, alpha=a, glow=True)

    d = ImageDraw.Draw(overlay)
    f_brand = get_font(FONT_SERIF_CN, 64, weight=600)
    f_sub = get_font(FONT_TECH, 23)
    f_cred = get_font(FONT_TECH, 16)

    y_off = int((1.0 - ent) * 14)
    d.text((W // 2, 490 + y_off), "奶蛙 · 捧腹大笑", font=f_brand, fill=(*WHITE_SOFT, int(a * 255)), anchor="mt")

    draw_tracked_text(
        d, W // 2, 586 + y_off,
        "NAIWA V8   /   PYTHON × BLENDER 5.3",
        f_sub, (*GOLD, int(a * 235)), tracking=6, anchor="mt"
    )

    # Whisper-thin centered golden rule
    rule_w = int(140 * ent)
    d.line([(W // 2 - rule_w, 650 + y_off), (W // 2 + rule_w, 650 + y_off)], fill=(*GOLD_DIM, int(a * 165)), width=1)

    # Bottom quiet museum credits
    draw_tracked_text(
        d, W // 2, 956,
        "47,450 VERTICES   ·   22 BONES   ·   14 SCULPTED TEETH   ·   DUAL-MESH PROCEDURAL FILM",
        f_cred, (*CROSS_GRAY, int(a * 195)), tracking=4, anchor="mt"
    )

    # Subtle outer frame crosshairs
    draw_corner_crosshairs(d, 96, 84, W - 96, H - 84, arm=8, alpha=a * 105)

    canvas.alpha_composite(overlay)
    out = canvas.convert("RGB")
    if lf < 10:
        out = blend_with_color(out, BG_DARK, 1.0 - lf / 10.0)
    if lf >= 80:
        out = blend_with_color(out, (0, 0, 0), smootherstep(80, 95, lf))
    return out


# ---------------------------------------------------------------------------
# Master Frame Router
# ---------------------------------------------------------------------------

def render_frame(f, qa_mode=False):
    if f < 132:
        return render_act1(f)
    if f < 252:
        return render_act2(f, qa_mode=qa_mode)
    if f < 384:
        return render_act3(f, qa_mode=qa_mode)
    if f < 528:
        return render_act4(f, qa_mode=qa_mode)
    if f < 960:
        return render_acts5_to_7(f, qa_mode=qa_mode)
    return render_act8(f)


def build_qa_sheet():
    """Generate a crisp 3x2 visual QA contact sheet across all 6 distinct editorial layouts."""
    sample_frames = [
        (114,  "ACT 1 · Minimalist Prompt UI (f=0114)"),
        (192,  "ACT 2 · Python Code × 3D Split (f=0192)"),
        (318,  "ACT 3 · 3-Column Museum Gallery (f=0318)"),
        (456,  "ACT 4 · Obsidian Materialize HUD (f=0456)"),
        (904,  "ACT 7 · Sunlit Poetic Subtitle (f=0904)"),
        (1008, "ACT 8 · Obsidian-Gold End Card (f=1008)"),
    ]
    tw, th = 960, 540
    sheet = Image.new("RGB", (tw * 2, th * 3), (12, 14, 18))
    for idx, (fr, _lbl) in enumerate(sample_frames):
        im = render_frame(fr, qa_mode=True).resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, 2)
        sheet.paste(im, (c * tw, r * th))
    os.makedirs(os.path.dirname(QA_SHEET), exist_ok=True)
    sheet.save(QA_SHEET, quality=95)
    print(f"[ARTFILM QA] Saved 6-panel layout QA sheet -> {QA_SHEET}", flush=True)


def verify_all_passes():
    expected = {
        "pass_code3d": 120,
        "pass_gal_01": 66,
        "pass_gal_02": 66,
        "pass_gal_03": 66,
        "pass_materialize": 144,
        "pass_finale": 432,
    }
    missing = []
    for pname, cnt in expected.items():
        d = os.path.join(PASS_BASE, pname)
        for i in range(cnt):
            p = os.path.join(d, f"f_{i:04d}.png")
            if not (os.path.exists(p) and os.path.getsize(p) > 2500):
                missing.append(f"{pname}/f_{i:04d}.png")
    if missing:
        raise RuntimeError(f"Missing {len(missing)} rendered frames (first 5: {missing[:5]})")
    if not os.path.exists(AUDIO_WAV):
        raise RuntimeError(f"Missing mastered audio: {AUDIO_WAV}")
    print("[ARTFILM] Verified all 894 3D pass frames + 44.00s stereo audio!", flush=True)


def encode_full_film():
    verify_all_passes()
    os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", AUDIO_WAV,
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "256k",
        "-ar", "48000",
        "-shortest",
        OUT_MP4,
    ]

    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f in range(TOTAL_FRAMES):
            im = render_frame(f, qa_mode=False)
            proc.stdin.write(im.tobytes())
            if (f + 1) % 96 == 0 or f == TOTAL_FRAMES - 1:
                el = time.time() - t0
                fps_rate = (f + 1) / max(0.01, el)
                rem = (TOTAL_FRAMES - (f + 1)) / max(0.01, fps_rate)
                print(f"[ARTFILM ENCODE] f={f+1:4d}/{TOTAL_FRAMES} | {fps_rate:.1f} fps | ETA {rem:.0f}s", flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()

    if rc != 0:
        raise RuntimeError(f"FFmpeg exited with status {rc}")

    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[ARTFILM DONE] Saved 1080p Full HD Art Film -> {OUT_MP4} ({sz_mb:.2f} MB) in {time.time()-t0:.1f}s", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--qa-sheet", action="store_true")
    args = p.parse_args()
    if args.qa_sheet:
        build_qa_sheet()
    else:
        encode_full_film()


if __name__ == "__main__":
    main()
