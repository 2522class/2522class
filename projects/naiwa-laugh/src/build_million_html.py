"""
Builds `e:\antigrivity\naiwa_laugh_promo\naiwa_million_laugh.html`:
A completely self-contained, zero-dependency, offline-ready FULL 3D WebGL2 + Web Audio API app
capable of rendering up to 1,000,000 real 8-angle 3D-rendered v8 Naiwas inside a rich 3D world
(reflective 3D stage floor, glowing architectural rings, floating 3D sky halos, atmospheric depth fog,
true 3D perspective camera, 5 true 3D formations, and a 5-shot Cinematic 3D Auto-Director)
paired with authentic 16-voice "哈哈大笑" chorus audio!
"""

import os
import base64
import numpy as np
from PIL import Image

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ATLAS_3D_DIR = os.path.join(THIS_DIR, "out", "web_atlas_3d")
CELL_MOSAIC = os.path.join(THIS_DIR, "out", "web_atlas", "cell_01.png")
LAUGH_MP3 = os.path.join(THIS_DIR, "out", "web_atlas", "naiwa_laugh_loop.mp3")
OUT_HTML = os.path.join(THIS_DIR, "naiwa_million_laugh.html")


def build_3d_8angle_atlas_b64():
    """
    Stitch all 64 HD cells (8 yaw angles × 8 animation frames, 256×256 each = 2048×2048 RGBA)
    with warm sunshine-yellow RGB bleed into transparent (alpha=0) pixels so close-ups are razor-sharp
    and distant mipmaps stay vibrant sunshine yellow!
      - row (0..7): yaw angle 0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°
      - col (0..7): frame 0 = Neutral Frog Stare, frames 1..7 = Seamless 捧腹大笑 loop
    """
    if os.path.exists(os.path.join(ATLAS_3D_DIR, "naiwa_atlas_3d_8x8.webp")) and os.path.getsize(os.path.join(ATLAS_3D_DIR, "naiwa_atlas_3d_8x8.webp")) > 100000:
        with open(os.path.join(ATLAS_3D_DIR, "naiwa_atlas_3d_8x8.webp"), "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    atlas = Image.new("RGBA", (2048, 2048), (255, 206, 36, 0))
    for a_idx in range(8):
        for f_idx in range(8):
            p = os.path.join(ATLAS_3D_DIR, f"a{a_idx}_f{f_idx}.png")
            cell = Image.open(p).convert("RGBA")
            if cell.size != (256, 256):
                cell = cell.resize((256, 256), Image.Resampling.LANCZOS)
            arr = np.array(cell, dtype=np.uint8)
            trans = arr[:, :, 3] < 8
            arr[trans, 0] = 255
            arr[trans, 1] = 206
            arr[trans, 2] = 36
            arr[trans, 3] = 0
            atlas.paste(Image.fromarray(arr, "RGBA"), (f_idx * 256, a_idx * 256))

    out_webp = os.path.join(ATLAS_3D_DIR, "naiwa_atlas_3d_8x8.webp")
    atlas.save(out_webp, quality=88, method=6)

    qa = Image.new("RGBA", (1024, 1024), (16, 18, 26, 255))
    qa.alpha_composite(atlas.resize((1024, 1024), Image.Resampling.LANCZOS))
    qa.save(os.path.join(ATLAS_3D_DIR, "naiwa_atlas_3d_qa.png"))

    with open(out_webp, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def build_mosaic_texture_b64():
    """
    Build seamless 128×128 RGBA lookup texture for the 3D Giant Laughing Naiwa Monument:
      - Top 64 rows: R = normalized X [0..255], G = normalized Y [0..255], B = 3D pear-body radial thickness [0..255]
      - Bottom 64 rows: exact RGB color of our iconic laughing v8 Naiwa
    Sub-pixel dithered so ZERO quantization seams appear even at 1,000,000 instances!
    """
    im = Image.open(CELL_MOSAIC).convert("RGBA").resize((192, 192), Image.Resampling.LANCZOS)
    arr = np.array(im, dtype=np.uint8)
    ys, xs = np.where(arr[:, :, 3] > 140)
    n_pts = len(xs)

    x_min, x_max = float(xs.min()), float(xs.max())
    y_min, y_max = float(ys.min()), float(ys.max())
    span = max(x_max - x_min, y_max - y_min, 1.0)
    cx = 0.5 * (x_min + x_max)

    # Compute per-row horizontal width to estimate true 3D roundness (thick chubby belly, slender head/legs!)
    row_halfw = np.ones(192, dtype=np.float32) * 20.0
    row_cx = np.ones(192, dtype=np.float32) * cx
    for r in range(192):
        rx = np.where(arr[r, :, 3] > 140)[0]
        if len(rx) >= 2:
            row_halfw[r] = max(4.0, 0.5 * (rx.max() - rx.min()))
            row_cx[r] = 0.5 * (rx.max() + rx.min())

    rng = np.random.default_rng(20261220)
    perm = rng.permutation(n_pts)
    xs = xs[perm]
    ys = ys[perm]

    target_n = 128 * 64
    idx = np.arange(target_n) % n_pts
    sx = xs[idx]
    sy = ys[idx]
    cols = arr[sy, sx, :3]

    dx = rng.uniform(-0.5, 0.5, size=target_n)
    dy = rng.uniform(-0.5, 0.5, size=target_n)

    # Normalized X centered at 0.5, Y anchored so feet sit cleanly at 0.0 on the 3D floor!
    nx = np.clip(0.5 + (sx + dx - cx) / span * 0.96, 0.0, 1.0)
    ny = np.clip((y_max - (sy + dy)) / span * 0.98, 0.0, 1.0)

    # Spherical cross-section thickness sqrt(1 - u^2) * local radius
    local_u = np.clip((sx + dx - row_cx[sy]) / np.maximum(4.0, row_halfw[sy]), -1.0, 1.0)
    thick = np.sqrt(np.maximum(0.0, 1.0 - local_u * local_u)) * (row_halfw[sy] / (span * 0.5))
    thick = np.clip(thick, 0.0, 1.0)

    tex = np.zeros((128, 128, 4), dtype=np.uint8)
    tex[0:64, :, 0] = np.round(nx * 255.0).astype(np.uint8).reshape(64, 128)
    tex[0:64, :, 1] = np.round(ny * 255.0).astype(np.uint8).reshape(64, 128)
    tex[0:64, :, 2] = np.round(thick * 255.0).astype(np.uint8).reshape(64, 128)
    tex[0:64, :, 3] = 255

    tex[64:128, :, 0:3] = cols.reshape(64, 128, 3)
    tex[64:128, :, 3] = 255

    out_p = os.path.join(ATLAS_3D_DIR, "mosaic_3d_lut.png")
    Image.fromarray(tex, "RGBA").save(out_p, optimize=True)
    with open(out_p, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def main():
    atlas_b64 = build_3d_8angle_atlas_b64()
    mosaic_b64 = build_mosaic_texture_b64()
    with open(LAUGH_MP3, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("ascii")

    html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>奶蛙 · 百万 3D 哈哈大笑剧场 (1 → 1,000,000 全 3D GPU 实时世界)</title>
<style>
  :root {
    --bg: #06080f;
    --panel-bg: rgba(12, 15, 24, 0.76);
    --panel-border: rgba(255, 212, 96, 0.24);
    --text: #f5f5f7;
    --text-muted: #9aa2b4;
    --gold: #ffca3a;
    --gold-soft: rgba(255, 202, 58, 0.16);
    --chip-bg: rgba(255, 255, 255, 0.06);
    --chip-hover: rgba(255, 202, 58, 0.18);
    --shadow: 0 18px 46px rgba(0, 0, 0, 0.56);
  }
  body.theme-light {
    --bg: #efe8d8;
    --panel-bg: rgba(255, 255, 255, 0.84);
    --panel-border: rgba(212, 150, 28, 0.28);
    --text: #1c1e26;
    --text-muted: #626878;
    --gold: #e49400;
    --gold-soft: rgba(228, 148, 0, 0.14);
    --chip-bg: rgba(24, 28, 38, 0.06);
    --chip-hover: rgba(228, 148, 0, 0.18);
    --shadow: 0 16px 38px rgba(48, 38, 16, 0.14);
  }
  * { box-sizing: border-box; user-select: none; -webkit-user-select: none; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
    background: var(--bg); color: var(--text);
    font-family: "Microsoft YaHei", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }
  #glCanvas {
    position: fixed; inset: 0; width: 100%; height: 100%; display: block;
    cursor: grab; touch-action: none;
  }
  #glCanvas:active { cursor: grabbing; }

  #fxLayer {
    position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 4;
  }
  .ha-pop {
    position: absolute; font-weight: 900; color: #ffd83b;
    text-shadow: 0 3px 12px rgba(0, 0, 0, 0.6), 0 0 2px #8a4b00;
    white-space: nowrap; will-change: transform, opacity;
    animation: haFloat 0.95s cubic-bezier(0.18, 0.88, 0.32, 1) forwards;
  }
  @keyframes haFloat {
    0%   { opacity: 0; transform: translate(-50%, -20%) scale(0.45) rotate(var(--rot)); }
    18%  { opacity: 1; transform: translate(-50%, -55%) scale(1.18) rotate(var(--rot)); }
    100% { opacity: 0; transform: translate(-50%, -155%) scale(0.95) rotate(var(--rot)); }
  }

  .top-hud {
    position: fixed; top: 16px; left: 18px; right: 18px;
    display: flex; align-items: flex-start; justify-content: space-between;
    gap: 12px; pointer-events: none; z-index: 10; flex-wrap: wrap;
  }
  .hud-card {
    pointer-events: auto;
    background: var(--panel-bg);
    backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
    border: 1px solid var(--panel-border);
    border-radius: 18px; padding: 11px 16px;
    box-shadow: var(--shadow);
  }
  .brand-row { display: flex; align-items: center; gap: 10px; }
  .brand-dot {
    width: 11px; height: 11px; border-radius: 50%;
    background: var(--gold); box-shadow: 0 0 14px var(--gold);
    transition: transform 0.12s ease;
  }
  .brand-title { font-size: 15px; font-weight: 800; letter-spacing: 0.4px; }
  .brand-sub { font-size: 10px; color: var(--text-muted); letter-spacing: 1.2px; text-transform: uppercase; margin-top: 2px; }
  .counter-wrap { margin-top: 6px; display: flex; align-items: baseline; gap: 8px; }
  .counter-num {
    font-size: 32px; font-weight: 900; line-height: 1;
    font-variant-numeric: tabular-nums;
    background: linear-gradient(135deg, #fff1a8 0%, #ffcb33 48%, #ff9500 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }
  body.theme-light .counter-num {
    background: linear-gradient(135deg, #f3a600 0%, #e07b00 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }
  .counter-unit { font-size: 13px; font-weight: 700; color: var(--text-muted); }

  .top-right {
    display: flex; align-items: center; gap: 8px; pointer-events: auto; flex-wrap: wrap;
  }
  .stat-pill {
    background: var(--panel-bg);
    backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--panel-border);
    border-radius: 999px; padding: 8px 13px;
    font-size: 12px; font-weight: 700; font-variant-numeric: tabular-nums;
    display: flex; align-items: center; gap: 8px; box-shadow: var(--shadow);
  }
  .eq-bars { display: inline-flex; align-items: flex-end; gap: 2px; height: 14px; width: 18px; }
  .eq-bars span { display: block; width: 3px; height: 4px; border-radius: 2px; background: var(--gold); transition: height 0.07s linear; }
  .shot-tag { color: var(--gold); font-weight: 800; }

  .icon-btn {
    background: var(--panel-bg);
    backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--panel-border);
    color: var(--text); border-radius: 999px;
    padding: 8px 13px; font-size: 12px; font-weight: 700;
    cursor: pointer; box-shadow: var(--shadow);
    transition: all 0.18s ease;
  }
  .icon-btn:hover { border-color: var(--gold); background: var(--chip-hover); transform: translateY(-1px); }
  .icon-btn.active {
    border-color: var(--gold); background: var(--gold-soft); color: var(--gold);
    box-shadow: 0 0 18px rgba(255, 202, 58, 0.24), var(--shadow);
  }

  #centerHint {
    position: fixed; left: 50%; top: 50%; transform: translate(-50%, 145px);
    z-index: 8; pointer-events: auto;
    display: flex; align-items: center; gap: 10px;
    background: rgba(12, 14, 22, 0.74); backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 204, 58, 0.45); color: #ffe382;
    padding: 10px 20px; border-radius: 999px; font-size: 14px; font-weight: 700;
    cursor: pointer; box-shadow: 0 12px 32px rgba(0, 0, 0, 0.48);
    transition: opacity 0.35s ease, transform 0.25s ease;
  }
  #centerHint:hover { transform: translate(-50%, 142px) scale(1.04); border-color: #ffd54f; }
  #centerHint.hidden { opacity: 0; pointer-events: none; transform: translate(-50%, 160px) scale(0.95); }

  .dock {
    position: fixed; left: 50%; bottom: 16px; transform: translateX(-50%);
    width: min(1020px, calc(100vw - 24px));
    background: var(--panel-bg);
    backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
    border: 1px solid var(--panel-border); border-radius: 22px;
    padding: 13px 16px 11px; box-shadow: var(--shadow); z-index: 10;
    transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.25s ease;
  }
  .dock.collapsed { transform: translate(-50%, calc(100% + 26px)); opacity: 0; pointer-events: none; }
  .dock-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .dock-row + .dock-row { margin-top: 10px; }

  .play-btn {
    flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    min-width: 168px; height: 42px; padding: 0 18px;
    border: none; border-radius: 13px;
    background: linear-gradient(135deg, #ffd84a 0%, #ffa800 100%);
    color: #1a1202; font-size: 15px; font-weight: 900; cursor: pointer;
    box-shadow: 0 8px 24px rgba(255, 178, 0, 0.36);
    transition: transform 0.15s ease, filter 0.2s ease;
  }
  .play-btn:hover { transform: translateY(-1px) scale(1.02); filter: brightness(1.05); }
  .play-btn.playing {
    background: linear-gradient(135deg, #ff6b4a 0%, #e63946 100%); color: #ffffff;
    box-shadow: 0 8px 24px rgba(230, 57, 70, 0.38);
  }

  .slider-block { flex: 1 1 250px; display: flex; flex-direction: column; gap: 4px; }
  .slider-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px; font-size: 12px; color: var(--text-muted); font-weight: 700; }
  .num-input-wrap { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
  #countInput {
    width: 104px; padding: 3px 8px; border-radius: 8px;
    border: 1px solid var(--panel-border); background: var(--chip-bg); color: var(--text);
    font-size: 13px; font-weight: 800; text-align: right; font-variant-numeric: tabular-nums; outline: none;
  }
  #countInput:focus { border-color: var(--gold); }

  input[type="range"] {
    -webkit-appearance: none; appearance: none; width: 100%; height: 7px; border-radius: 999px;
    background: rgba(140, 148, 168, 0.28); outline: none; cursor: pointer;
  }
  input[type="range"]::-webkit-slider-thumb {
    -webkit-appearance: none; appearance: none; width: 17px; height: 17px; border-radius: 50%;
    background: var(--gold); border: 2px solid #ffffff; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.4);
  }

  .pill-group { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
  .pill {
    padding: 6px 10px; border-radius: 10px; border: 1px solid transparent;
    background: var(--chip-bg); color: var(--text); font-size: 12px; font-weight: 700;
    cursor: pointer; transition: all 0.15s ease;
  }
  .pill:hover { background: var(--chip-hover); border-color: var(--panel-border); }
  .pill.active { background: var(--gold-soft); border-color: var(--gold); color: var(--gold); }
  .pill.million-btn { border-color: rgba(255, 202, 58, 0.45); color: var(--gold); }
  .pill.million-btn.active {
    background: linear-gradient(135deg, #ffd84a 0%, #ffa800 100%); color: #1a1202; font-weight: 900;
  }

  .mini-ctrl { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-muted); font-weight: 700; }
  .mini-ctrl input[type="range"] { width: 78px; height: 5px; }
  .mini-ctrl select {
    background: var(--chip-bg); color: var(--text);
    border: 1px solid var(--panel-border); border-radius: 8px;
    padding: 4px 8px; font-size: 12px; font-weight: 700; outline: none; cursor: pointer;
  }
  .mini-ctrl select option { background: #12151f; color: #f5f5f7; }

  .dock-footer {
    margin-top: 8px; padding-top: 7px; border-top: 1px solid rgba(140, 148, 168, 0.16);
    display: flex; align-items: center; justify-content: space-between;
    gap: 10px; font-size: 11px; color: var(--text-muted); flex-wrap: wrap;
  }
  .chorus-badge { color: var(--gold); font-weight: 700; }

  #showDockBtn { position: fixed; right: 18px; bottom: 18px; z-index: 12; display: none; }
  #showDockBtn.visible { display: inline-flex; }

  /* Mobile Compact Bottom Action Bar (keeps ~86% of phone screen completely clear!) */
  .mobile-bar {
    display: none;
    position: fixed;
    left: 50%;
    bottom: calc(12px + env(safe-area-inset-bottom, 0px));
    transform: translateX(-50%);
    width: min(440px, calc(100vw - 20px));
    background: var(--panel-bg);
    backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
    border: 1px solid var(--panel-border);
    border-radius: 999px;
    padding: 6px 8px;
    box-shadow: var(--shadow);
    z-index: 12;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.22s ease;
  }
  .mobile-bar.hidden {
    transform: translate(-50%, calc(100% + 24px));
    opacity: 0; pointer-events: none;
  }
  .m-play-btn {
    flex: 1 1 auto;
    height: 38px; border: none; border-radius: 999px;
    background: linear-gradient(135deg, #ffd84a 0%, #ffa800 100%);
    color: #1a1202; font-size: 13px; font-weight: 900;
    cursor: pointer; white-space: nowrap; padding: 0 14px;
    box-shadow: 0 6px 16px rgba(255, 178, 0, 0.32);
  }
  .m-play-btn.playing {
    background: linear-gradient(135deg, #ff6b4a 0%, #e63946 100%);
    color: #fff;
  }
  .m-btn {
    flex: 0 0 auto;
    height: 38px; padding: 0 11px; border-radius: 999px;
    border: 1px solid var(--panel-border);
    background: var(--chip-bg); color: var(--text);
    font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap;
  }
  .m-btn.accent { color: var(--gold); border-color: rgba(255, 202, 58, 0.45); }

  .dock-mobile-head {
    display: none;
    align-items: center; justify-content: space-between;
    margin-bottom: 10px; padding-bottom: 8px;
    border-bottom: 1px solid rgba(140, 148, 168, 0.18);
    font-size: 13px; font-weight: 800; color: var(--gold);
  }
  .dock-close-btn {
    border: 1px solid var(--panel-border); background: var(--chip-bg); color: var(--text);
    border-radius: 999px; padding: 5px 12px; font-size: 12px; font-weight: 700; cursor: pointer;
  }

  /* Responsive Mobile Portrait & Compact Landscape Adaptation */
  @media (max-width: 768px), (max-height: 520px) {
    .top-hud {
      top: calc(10px + env(safe-area-inset-top, 0px));
      left: 10px; right: 10px; gap: 6px;
      flex-wrap: nowrap; align-items: center;
    }
    .hud-card {
      padding: 7px 11px; border-radius: 14px;
      min-width: 0; flex: 0 1 auto;
    }
    .brand-row { gap: 7px; }
    .brand-dot { width: 8px; height: 8px; }
    .brand-title { font-size: 12px; white-space: nowrap; }
    .brand-sub { display: none; }
    .counter-wrap { margin-top: 3px; gap: 5px; }
    .counter-num { font-size: 20px; }
    .counter-unit { font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 115px; }

    .top-right { gap: 5px; justify-content: flex-end; flex-wrap: nowrap; flex-shrink: 0; }
    .stat-pill { padding: 6px 9px; font-size: 11px; gap: 5px; }
    .stat-pill .shot-tag, .stat-pill .sep-pipe { display: none; }
    .icon-btn { padding: 6px 9px; font-size: 11px; }
    #autoCamBtn, #nextShotBtn, #focusOneBtn, #resetCamBtn, #hideDockBtn { display: none; }
    .m-hide { display: none; }
    .stat-pill .eq-bars { display: none; }

    #centerHint { display: none !important; }
    #showDockBtn { display: none !important; }
    .mobile-bar { display: flex; }

    .dock {
      bottom: calc(10px + env(safe-area-inset-bottom, 0px));
      width: calc(100vw - 16px);
      max-height: 46vh;
      overflow-y: auto;
      -webkit-overflow-scrolling: touch;
      border-radius: 20px;
      padding: 12px 14px 12px;
    }
    .dock-mobile-head { display: flex; }
    .play-btn { min-width: 100%; height: 40px; font-size: 14px; }
    .dock-footer { font-size: 10px; }
  }
</style>
</head>
<body>
<canvas id="glCanvas"></canvas>
<div id="fxLayer"></div>

<div class="top-hud">
  <div class="hud-card">
    <div class="brand-row">
      <div class="brand-dot" id="brandDot"></div>
      <div>
        <div class="brand-title">奶蛙 · 百万 3D 狂笑剧场</div>
        <div class="brand-sub">TRUE 3D STAGE × 8-ANGLE TURNTABLE × 1,000,000 WEBGL2</div>
      </div>
    </div>
    <div class="counter-wrap">
      <div class="counter-num" id="heroCount">100</div>
      <div class="counter-unit" id="heroUnit">只 3D 奶蛙</div>
    </div>
  </div>

  <div class="top-right">
    <div class="stat-pill">
      <div class="eq-bars" id="eqBars"><span></span><span></span><span></span><span></span></div>
      <span id="fpsLabel">60 FPS</span>
      <span class="sep-pipe" style="opacity:0.35">|</span>
      <span class="shot-tag" id="shotLabel">机位 1/5 · 低仰角穿行</span>
    </div>
    <button class="icon-btn active" id="autoCamBtn" title="开启/关闭 5 机位自动拉近特写运镜（快捷键 C）">🎬 运镜中</button>
    <button class="icon-btn" id="nextShotBtn" title="切换下一个 3D 机位并自动拉近展示单只奶蛙细节（快捷键 V）">🎥 切机位</button>
    <button class="icon-btn" id="focusOneBtn" title="随机瞬移贴脸观察另一只 3D 奶蛙（快捷键 Z）">🔍 贴脸</button>
    <button class="icon-btn" id="themeBtn" title="切换暗黑金殿 / 暖阳剧场">☀<span class="m-hide"> 亮色</span></button>
    <button class="icon-btn" id="resetCamBtn" title="重置 3D 相机视角">⌖ 重置</button>
    <button class="icon-btn" id="hideDockBtn" title="收起控制台">▾ 收起</button>
  </div>
</div>

<button id="centerHint">▶ 点击播放「哈哈大笑」原声合唱（或按空格键）</button>

<div class="dock" id="controlDock">
  <div class="dock-mobile-head">
    <span>⚙ 奶蛙参数与阵型设置</span>
    <button class="dock-close-btn" id="mobileCloseDockBtn">▾ 收起看画面</button>
  </div>
  <div class="dock-row">
    <button class="play-btn" id="playBtn">▶ 播放哈哈大笑</button>

    <div class="slider-block">
      <div class="slider-head">
        <span>3D 奶蛙数量调节（1 → 1,000,000 实时 GPU 渲染）</span>
        <span class="num-input-wrap">
          精确输入：
          <input id="countInput" type="number" min="1" max="1000000" value="100" />
          只
        </span>
      </div>
      <input id="countSlider" type="range" min="0" max="6" step="0.001" value="2" />
    </div>
  </div>

  <div class="dock-row" style="justify-content: space-between;">
    <div class="pill-group" id="presetGroup">
      <button class="pill" data-count="1">1 只</button>
      <button class="pill" data-count="10">10</button>
      <button class="pill active" data-count="100">100</button>
      <button class="pill" data-count="1000">1千</button>
      <button class="pill" data-count="10000">1万</button>
      <button class="pill" data-count="100000">10万</button>
      <button class="pill" data-count="500000">50万</button>
      <button class="pill million-btn" data-count="1000000">🔥 100万</button>
    </div>

    <div class="pill-group" id="formationGroup">
      <button class="pill active" data-mode="0">3D竞技场</button>
      <button class="pill" data-mode="1">3D百万广场</button>
      <button class="pill" data-mode="2">3D巨型雕塑</button>
      <button class="pill" data-mode="3">3D狂笑星球</button>
      <button class="pill" data-mode="4">3D通天螺旋</button>
    </div>
  </div>

  <div class="dock-row" style="justify-content: space-between;">
    <div class="pill-group" style="gap: 13px;">
      <label class="mini-ctrl">
        声线
        <select id="voiceMode">
          <option value="chorus" selected>随数量自动叠音合唱</option>
          <option value="pure">纯净原声 (1.0×)</option>
          <option value="chipmunk">魔性高音 (1.28×)</option>
          <option value="deep">低沉狂笑 (0.76×)</option>
        </select>
      </label>
      <label class="mini-ctrl">
        音量 <input id="volSlider" type="range" min="0" max="1" step="0.01" value="0.85" />
      </label>
      <label class="mini-ctrl">
        狂笑倍速 <input id="speedSlider" type="range" min="0.4" max="2.4" step="0.05" value="1.0" />
      </label>
      <label class="mini-ctrl">
        体型 <input id="sizeSlider" type="range" min="0.5" max="2.2" step="0.05" value="1.0" />
      </label>
    </div>
    <button class="pill" id="burstBtn" style="border-color: rgba(255,202,58,0.4);">⚡ 3D 地面大笑冲击波</button>
  </div>

  <div class="dock-footer">
    <span>左键拖拽 360° 自由环绕 · 右键平移 · 滚轮贴脸缩放 · 空格播放 · V 键切机位拉近细节 · Z 键换只贴脸特写 · C 键自动运镜</span>
    <span class="chorus-badge" id="chorusStatus">声学状态：待机</span>
  </div>
</div>

<button class="icon-btn" id="showDockBtn">▴ 展开 3D 控制台</button>

<div class="mobile-bar" id="mobileBar">
  <button class="m-play-btn" id="mobilePlayBtn">▶ 哈哈大笑</button>
  <button class="m-btn accent" id="mobileMillionBtn" title="切换 100万 / 100只">🔥100万</button>
  <button class="m-btn" id="mobileShotBtn" title="切机位贴脸看细节">🎥机位</button>
  <button class="m-btn" id="mobileSettingsBtn" title="展开/收起参数设置">⚙参数</button>
</div>

<script>
(() => {
  const ATLAS_URI  = "data:image/webp;base64,__ATLAS_B64__";
  const MOSAIC_URI = "data:image/png;base64,__MOSAIC_B64__";
  const AUDIO_B64  = "__AUDIO_B64__";

  const MAX_COUNT = 1000000;

  // ---------------- DOM Refs ----------------
  const canvas      = document.getElementById("glCanvas");
  const fxLayer     = document.getElementById("fxLayer");
  const heroCount   = document.getElementById("heroCount");
  const heroUnit    = document.getElementById("heroUnit");
  const brandDot    = document.getElementById("brandDot");
  const fpsLabel    = document.getElementById("fpsLabel");
  const shotLabel   = document.getElementById("shotLabel");
  const eqBars      = Array.from(document.querySelectorAll("#eqBars span"));
  const playBtn     = document.getElementById("playBtn");
  const centerHint  = document.getElementById("centerHint");
  const countSlider = document.getElementById("countSlider");
  const countInput  = document.getElementById("countInput");
  const presetBtns  = Array.from(document.querySelectorAll("#presetGroup .pill"));
  const modeBtns    = Array.from(document.querySelectorAll("#formationGroup .pill"));
  const voiceModeEl = document.getElementById("voiceMode");
  const volSlider   = document.getElementById("volSlider");
  const speedSlider = document.getElementById("speedSlider");
  const sizeSlider  = document.getElementById("sizeSlider");
  const chorusStat  = document.getElementById("chorusStatus");
  const autoCamBtn  = document.getElementById("autoCamBtn");
  const nextShotBtn = document.getElementById("nextShotBtn");
  const focusOneBtn = document.getElementById("focusOneBtn");
  const themeBtn    = document.getElementById("themeBtn");
  const resetCamBtn = document.getElementById("resetCamBtn");
  const hideDockBtn = document.getElementById("hideDockBtn");
  const showDockBtn = document.getElementById("showDockBtn");
  const controlDock = document.getElementById("controlDock");
  const burstBtn    = document.getElementById("burstBtn");
  const mobileBar         = document.getElementById("mobileBar");
  const mobilePlayBtn     = document.getElementById("mobilePlayBtn");
  const mobileMillionBtn  = document.getElementById("mobileMillionBtn");
  const mobileShotBtn     = document.getElementById("mobileShotBtn");
  const mobileSettingsBtn = document.getElementById("mobileSettingsBtn");
  const mobileCloseDockBtn= document.getElementById("mobileCloseDockBtn");

  function isMobileLayout() {
    return window.innerWidth <= 768 || window.innerHeight <= 520;
  }

  function setDockOpen(open) {
    controlDock.classList.toggle("collapsed", !open);
    if (isMobileLayout()) {
      mobileBar.classList.toggle("hidden", open);
      showDockBtn.classList.remove("visible");
    } else {
      mobileBar.classList.add("hidden");
      showDockBtn.classList.toggle("visible", !open);
    }
  }

  // ---------------- 3D Camera & App State ----------------
  const SHOT_NAMES = [
    "机位 1/5 · 贴脸微距正面特写",
    "机位 2/5 · 单只 360° 立体细节环绕",
    "机位 3/5 · 队列低视角穿行微距",
    "机位 4/5 · 贴脸细节 → 高空俯瞰拉升",
    "机位 5/5 · 侧背转身微距 → 全景展开",
  ];

  const state = {
    count: 100,
    isLaughing: false,
    modeFrom: 0,
    modeTo: 0,     // 0=3D Colosseum, 1=3D Grand Plaza, 2=3D Giant Monument, 3=3D Planet, 4=3D Spiral Tower
    morph: 1.0,
    animSpeed: 1.0,
    sizeMult: 1.0,
    volume: 0.85,
    voiceMode: "chorus",
    lightTheme: false,

    // Real 3D Spherical Orbit Camera (smooth spring damped)
    yaw: 0.45,
    pitch: 0.34,
    dist: 24.0,
    target: [0, 3.0, 0],
    tYaw: 0.45,
    tPitch: 0.34,
    tDist: 24.0,
    tTarget: [0, 3.0, 0],

    autoCam: true,
    shotIdx: 0,
    shotTimer: 0.0,
    camTotalTime: 0.0,
    focusSlot: 0,

    audioEnergy: 0.0,
    laughTime: 0.0,
    ripples: [
      { x: 0, z: 0, t: -10, s: 0 },
      { x: 0, z: 0, t: -10, s: 0 },
      { x: 0, z: 0, t: -10, s: 0 },
      { x: 0, z: 0, t: -10, s: 0 },
    ],
    rippleIdx: 0,
  };

  // ---------------- Minimal 3D Matrix Math ----------------
  function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad * 0.5);
    const nf = 1.0 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, (2 * far * near) * nf, 0,
    ]);
  }

  function mat4LookAt(eye, target, up) {
    let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2];
    const zLen = Math.hypot(zx, zy, zz) || 1;
    zx /= zLen; zy /= zLen; zz /= zLen;

    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    const xLen = Math.hypot(xx, xy, xz) || 1;
    xx /= xLen; xy /= xLen; xz /= xLen;

    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;

    const view = new Float32Array([
      xx, yx, zx, 0,
      xy, yy, zy, 0,
      xz, yz, zz, 0,
      -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
      -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
      -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
      1,
    ]);
    return { view, right: [xx, xy, xz], up: [yx, yy, yz], forward: [-zx, -zy, -zz] };
  }

  function mat4Mul(a, b) {
    const out = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        out[c * 4 + r] =
          a[0 * 4 + r] * b[c * 4 + 0] +
          a[1 * 4 + r] * b[c * 4 + 1] +
          a[2 * 4 + r] * b[c * 4 + 2] +
          a[3 * 4 + r] * b[c * 4 + 3];
      }
    }
    return out;
  }

  // ---------------- Web Audio Multi-Voice "哈哈大笑" Chorus Engine ----------------
  class NaiwaLaughAudio {
    constructor() {
      this.ctx = null;
      this.buffer = null;
      this.masterGain = null;
      this.compressor = null;
      this.analyser = null;
      this.freqData = null;
      this.voices = [];
      this.decoding = false;
      this.active = false;
      this.lastTier = -1;
      this.lastVoiceMode = "";
    }

    async ensureInit() {
      if (!this.ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        this.ctx = new AC();
        this.compressor = this.ctx.createDynamicsCompressor();
        this.compressor.threshold.value = -14;
        this.compressor.knee.value = 18;
        this.compressor.ratio.value = 6;
        this.compressor.attack.value = 0.008;
        this.compressor.release.value = 0.18;

        this.masterGain = this.ctx.createGain();
        this.masterGain.gain.value = state.volume;

        this.analyser = this.ctx.createAnalyser();
        this.analyser.fftSize = 128;
        this.analyser.smoothingTimeConstant = 0.72;
        this.freqData = new Uint8Array(this.analyser.frequencyBinCount);

        this.compressor.connect(this.masterGain);
        this.masterGain.connect(this.analyser);
        this.analyser.connect(this.ctx.destination);
      }
      if (this.ctx.state === "suspended") await this.ctx.resume();
      if (!this.buffer && !this.decoding) {
        this.decoding = true;
        const bin = atob(AUDIO_B64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        this.buffer = await this.ctx.decodeAudioData(bytes.buffer.slice(0));
        this.decoding = false;
      }
    }

    getVoiceConfig(count, mode) {
      if (mode === "pure") return { n: 1, baseRate: 1.0, spread: 0.0, label: "纯净原声单人爆笑" };
      if (mode === "chipmunk") {
        const n = count > 1000 ? 6 : (count > 5 ? 3 : 1);
        return { n, baseRate: 1.28, spread: count > 5 ? 0.12 : 0.0, label: `魔性高音 × ${n} 声部` };
      }
      if (mode === "deep") {
        const n = count > 1000 ? 6 : (count > 5 ? 3 : 1);
        return { n, baseRate: 0.76, spread: count > 5 ? 0.10 : 0.0, label: `低沉猛男狂笑 × ${n} 声部` };
      }
      if (count <= 1)       return { n: 1,  baseRate: 1.00, spread: 0.00, label: "1 只原声单人捧腹大笑" };
      if (count <= 10)      return { n: 3,  baseRate: 1.01, spread: 0.09, label: "小队 3 声部立体声狂笑" };
      if (count <= 200)     return { n: 6,  baseRate: 1.02, spread: 0.15, label: "百蛙 6 声部欢笑浪潮" };
      if (count <= 10000)   return { n: 10, baseRate: 1.01, spread: 0.22, label: "万蛙 10 声部交响狂笑" };
      if (count <= 200000)  return { n: 13, baseRate: 1.00, spread: 0.28, label: "十万级 13 声部体育场共鸣" };
      return                       { n: 16, baseRate: 1.00, spread: 0.34, label: "🔥 百万奶蛙 16 声部终极狂笑合唱团" };
    }

    async start() {
      await this.ensureInit();
      if (!this.buffer) return;
      this.active = true;
      this.rebuildVoices(true);
    }

    stop() {
      this.active = false;
      const now = this.ctx ? this.ctx.currentTime : 0;
      for (const v of this.voices) {
        try {
          v.gain.gain.cancelScheduledValues(now);
          v.gain.gain.setTargetAtTime(0.0001, now, 0.04);
          v.src.stop(now + 0.16);
        } catch (_) {}
      }
      this.voices = [];
      this.lastTier = -1;
      this.updateStatusText();
    }

    rebuildVoices(force = false) {
      const cfg = this.getVoiceConfig(state.count, state.voiceMode);
      this.updateStatusText();
      if (!this.active || !this.ctx || !this.buffer) return;
      if (!force && cfg.n === this.lastTier && state.voiceMode === this.lastVoiceMode) return;

      const now = this.ctx.currentTime;
      for (const v of this.voices) {
        try {
          v.gain.gain.cancelScheduledValues(now);
          v.gain.gain.setTargetAtTime(0.0001, now, 0.07);
          v.src.stop(now + 0.26);
        } catch (_) {}
      }
      this.voices = [];
      this.lastTier = cfg.n;
      this.lastVoiceMode = state.voiceMode;

      const dur = this.buffer.duration;
      const perVoiceGain = Math.min(0.95, 1.38 / Math.sqrt(cfg.n));

      for (let i = 0; i < cfg.n; i++) {
        const src = this.ctx.createBufferSource();
        src.buffer = this.buffer;
        src.loop = true;
        src.loopStart = 0.04;
        src.loopEnd = Math.max(1.0, dur - 0.12);

        const frac = cfg.n === 1 ? 0.0 : (i / (cfg.n - 1)) * 2.0 - 1.0;
        const jitter = Math.sin(i * 12.9898) * 0.03;
        const rate = Math.max(0.55, Math.min(1.75, (cfg.baseRate + frac * cfg.spread + jitter) * (0.72 + 0.28 * state.animSpeed)));
        src.playbackRate.value = rate;

        const gain = this.ctx.createGain();
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.exponentialRampToValueAtTime(perVoiceGain, now + 0.12 + i * 0.025);

        if (this.ctx.createStereoPanner) {
          const pan = this.ctx.createStereoPanner();
          pan.pan.value = cfg.n === 1 ? 0.0 : frac * 0.86;
          src.connect(gain); gain.connect(pan); pan.connect(this.compressor);
        } else {
          src.connect(gain); gain.connect(this.compressor);
        }
        const offset = i === 0 ? 0.0 : ((i * 0.6180339 * dur) % (dur - 0.3));
        src.start(now, offset);
        this.voices.push({ src, gain, baseRate: cfg.baseRate + frac * cfg.spread + jitter });
      }
    }

    updateSpeed() {
      if (!this.active || !this.ctx) return;
      const mult = 0.72 + 0.28 * state.animSpeed;
      for (const v of this.voices) {
        try { v.src.playbackRate.setTargetAtTime(Math.max(0.55, Math.min(1.75, v.baseRate * mult)), this.ctx.currentTime, 0.06); } catch (_) {}
      }
    }

    setVolume(val) {
      if (this.masterGain && this.ctx) this.masterGain.gain.setTargetAtTime(val, this.ctx.currentTime, 0.03);
    }

    async triggerPop(pitchJitter = 0) {
      if (!this.ctx || !this.buffer) { if (!state.isLaughing) return; }
      try {
        await this.ensureInit();
        if (!this.buffer) return;
        const now = this.ctx.currentTime;
        const src = this.ctx.createBufferSource();
        src.buffer = this.buffer;
        src.playbackRate.value = 1.05 + pitchJitter * 0.25;
        const g = this.ctx.createGain();
        g.gain.setValueAtTime(0.45, now);
        g.gain.exponentialRampToValueAtTime(0.001, now + 0.72);
        src.connect(g); g.connect(this.compressor);
        src.start(now, Math.random() * 2.5, 0.75);
      } catch (_) {}
    }

    sampleEnergy() {
      if (!this.active || !this.analyser || !this.freqData) {
        for (let i = 0; i < eqBars.length; i++) eqBars[i].style.height = "3px";
        return 0.0;
      }
      this.analyser.getByteFrequencyData(this.freqData);
      let sum = 0;
      const n = Math.min(28, this.freqData.length);
      for (let i = 1; i < n; i++) sum += this.freqData[i];
      const energy = Math.min(1.0, (sum / (n * 165.0)));
      for (let i = 0; i < eqBars.length; i++) {
        const v = this.freqData[2 + i * 4] / 255.0;
        eqBars[i].style.height = `${Math.max(3, Math.round(3 + v * 13))}px`;
      }
      return energy;
    }

    updateStatusText() {
      const cfg = this.getVoiceConfig(state.count, state.voiceMode);
      chorusStat.textContent = this.active
        ? `声学状态：正在播放 · ${cfg.label}`
        : `声学状态：待机（${cfg.label}就绪）`;
    }
  }
  const audioEngine = new NaiwaLaughAudio();

  // ---------------- WebGL2 Full 3D Context ----------------
  const gl = canvas.getContext("webgl2", {
    alpha: false,
    antialias: true,
    depth: true,
    powerPreference: "high-performance",
  });
  if (!gl) {
    alert("当前浏览器不支持 WebGL2，请使用最新版 Edge / Chrome 打开。");
    return;
  }

  function makeProgram(vsSrc, fsSrc) {
    const compile = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
      return sh;
    };
    const p = gl.createProgram();
    gl.attachShader(p, compile(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }

  // ==================== PASS 1: 3D SKY DOME ====================
  const skyProg = makeProgram(`#version 300 es
  precision highp float;
  const vec2 P[3] = vec2[3](vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
  out vec2 vNdc;
  void main() {
    vNdc = P[gl_VertexID];
    gl_Position = vec4(vNdc, 0.9999, 1.0);
  }`, `#version 300 es
  precision highp float;
  uniform vec3  uCamFwd;
  uniform vec3  uCamRight;
  uniform vec3  uCamUp;
  uniform float uAspect;
  uniform float uTime;
  uniform float uLightTheme;
  uniform float uAudioEnergy;
  in vec2 vNdc;
  out vec4 fragColor;

  float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
  }

  void main() {
    float tanHalfFov = 0.4452; // tan(24 deg)
    vec3 rd = normalize(uCamFwd + uCamRight * (vNdc.x * uAspect * tanHalfFov) + uCamUp * (vNdc.y * tanHalfFov));
    float h = clamp(rd.y, -1.0, 1.0);

    // Dark Obsidian Gold Arena Sky vs Sunlit Ivory Studio Sky
    vec3 darkZenith  = vec3(0.020, 0.028, 0.058);
    vec3 darkHoriz   = vec3(0.115, 0.092, 0.068) + vec3(0.06, 0.04, 0.01) * uAudioEnergy;
    vec3 darkNadir   = vec3(0.018, 0.020, 0.032);
    vec3 colDark = h >= 0.0
      ? mix(darkHoriz, darkZenith, pow(h, 0.52))
      : mix(darkHoriz, darkNadir, pow(-h, 0.55));

    // Soft warm sun glow behind the arena horizon
    vec3 sunDir = normalize(vec3(0.35, 0.22, -0.90));
    float sunAmt = max(0.0, dot(rd, sunDir));
    colDark += vec3(1.0, 0.72, 0.26) * pow(sunAmt, 14.0) * (0.35 + 0.25 * uAudioEnergy);

    // Subtle 3D starfield above horizon in dark mode
    if (h > 0.04) {
      vec2 sp = vec2(atan(rd.x, rd.z) * 26.0, rd.y * 42.0);
      vec2 cell = floor(sp);
      vec2 f = fract(sp) - 0.5;
      float r = hash21(cell);
      if (r > 0.965) {
        float d = length(f);
        float tw = 0.55 + 0.45 * sin(uTime * 2.5 + r * 90.0);
        colDark += vec3(1.0, 0.92, 0.72) * smoothstep(0.16, 0.02, d) * tw * smoothstep(0.04, 0.28, h);
      }
    }

    vec3 lightZenith = vec3(0.74, 0.84, 0.96);
    vec3 lightHoriz  = vec3(0.98, 0.95, 0.87);
    vec3 lightNadir  = vec3(0.90, 0.86, 0.78);
    vec3 colLight = h >= 0.0
      ? mix(lightHoriz, lightZenith, pow(h, 0.55))
      : mix(lightHoriz, lightNadir, pow(-h, 0.55));
    colLight += vec3(1.0, 0.94, 0.75) * pow(sunAmt, 8.0) * 0.25;

    fragColor = vec4(mix(colDark, colLight, uLightTheme), 1.0);
  }`);

  // ==================== PASS 2: 3D REFLECTIVE GOLDEN STAGE FLOOR (y = 0) ====================
  const floorProg = makeProgram(`#version 300 es
  precision highp float;
  const vec2 FP[6] = vec2[6](
    vec2(-420.0, -420.0), vec2( 420.0, -420.0), vec2(-420.0,  420.0),
    vec2(-420.0,  420.0), vec2( 420.0, -420.0), vec2( 420.0,  420.0)
  );
  uniform mat4 uViewProj;
  out vec3 vWorld;
  void main() {
    vec2 p = FP[gl_VertexID];
    vWorld = vec3(p.x, 0.0, p.y);
    gl_Position = uViewProj * vec4(vWorld, 1.0);
  }`, `#version 300 es
  precision highp float;
  uniform vec3  uCamPos;
  uniform float uTime;
  uniform float uLightTheme;
  uniform float uAudioEnergy;
  uniform vec4  uRipples[4];
  in vec3 vWorld;
  out vec4 fragColor;

  void main() {
    vec2 p = vWorld.xz;
    float r = length(p);
    float camDist = length(vWorld - uCamPos);

    // Anti-aliased 3D perspective studio grid (never shimmers at horizon!)
    vec2 g4 = abs(fract(p / 4.0 - 0.5) - 0.5) / max(vec2(0.001), fwidth(p / 4.0));
    float gridMinor = 1.0 - min(min(g4.x, g4.y), 1.0);
    vec2 g20 = abs(fract(p / 20.0 - 0.5) - 0.5) / max(vec2(0.001), fwidth(p / 20.0));
    float gridMajor = 1.0 - min(min(g20.x, g20.y), 1.0);

    // Glowing architectural concentric stage rings
    float ringFade = 0.0;
    float radii[5] = float[5](4.5, 13.0, 26.0, 52.0, 96.0);
    for (int i = 0; i < 5; i++) {
      float dr = abs(r - radii[i]) / max(0.05, fwidth(r) * 1.4);
      ringFade = max(ringFade, (1.0 - clamp(dr * 0.45, 0.0, 1.0)) * (1.0 - float(i) * 0.14));
    }

    // 3D Ground Shockwave Rings triggered on click!
    float ripGlow = 0.0;
    for (int i = 0; i < 4; i++) {
      vec4 rp = uRipples[i];
      float age = uTime - rp.z;
      if (age > 0.0 && age < 2.2) {
        float d = length(p - rp.xy);
        float front = age * 26.0;
        ripGlow += exp(-pow((d - front) / 1.8, 2.0)) * (1.0 - age / 2.2) * rp.w;
      }
    }

    // Warm golden spotlight pool on the center stage
    float spot = exp(-r * r / 900.0) * (0.45 + 0.35 * uAudioEnergy);

    vec3 darkBase  = vec3(0.028, 0.032, 0.048) + vec3(0.14, 0.10, 0.03) * spot;
    vec3 darkLine  = vec3(0.95, 0.74, 0.24);
    vec3 colDark   = darkBase
                   + darkLine * gridMinor * 0.065 * exp(-r * 0.012)
                   + darkLine * gridMajor * 0.19  * exp(-r * 0.006)
                   + vec3(1.0, 0.82, 0.34) * ringFade * (0.65 + 0.35 * uAudioEnergy)
                   + vec3(1.0, 0.85, 0.38) * ripGlow * 1.25;

    vec3 lightBase = vec3(0.93, 0.90, 0.83) + vec3(0.07, 0.06, 0.03) * spot;
    vec3 lightLine = vec3(0.84, 0.60, 0.12);
    vec3 colLight  = lightBase
                   - vec3(0.07, 0.06, 0.04) * gridMinor * 0.35 * exp(-r * 0.012)
                   + lightLine * gridMajor * 0.16 * exp(-r * 0.006)
                   + vec3(0.95, 0.68, 0.12) * ringFade * 0.55
                   + vec3(1.0, 0.76, 0.18) * ripGlow * 0.85;

    vec3 col = mix(colDark, colLight, uLightTheme);

    // Seamless 3D exponential horizon fog matching the Sky Dome!
    vec3 fogDark  = vec3(0.115, 0.092, 0.068) + vec3(0.06, 0.04, 0.01) * uAudioEnergy;
    vec3 fogLight = vec3(0.98, 0.95, 0.87);
    vec3 fogCol   = mix(fogDark, fogLight, uLightTheme);
    float fogAmt  = 1.0 - exp(-pow(camDist * 0.0044, 1.45));
    col = mix(col, fogCol, clamp(fogAmt, 0.0, 1.0));

    fragColor = vec4(col, 1.0);
  }`);

  // ==================== PASS 3: 3D FLOATING GOLDEN SKY HALO RINGS (3D Parallax Landmarks) ====================
  const ringProg = makeProgram(`#version 300 es
  precision highp float;
  uniform mat4  uViewProj;
  uniform float uTime;
  uniform float uAudioEnergy;
  out float vGlow;

  void main() {
    // 5 floating 3D golden torus/ribbon rings, each 96 segments × 6 verts = 576 verts
    int segs = 96;
    int ringId = gl_InstanceID;
    int seg = gl_VertexID / 6;
    int corner = gl_VertexID % 6;

    float radii[5]  = float[5](16.0, 28.0, 44.0, 68.0, 105.0);
    float heights[5]= float[5](14.0, 22.0, 31.0, 42.0, 56.0);
    float tilts[5]  = float[5](0.18, -0.24, 0.14, -0.19, 0.11);
    float widths[5] = float[5](0.16, 0.22, 0.30, 0.42, 0.58);

    float R = radii[ringId];
    float Y = heights[ringId] + sin(uTime * 0.7 + float(ringId) * 1.4) * 1.6;
    float tilt = tilts[ringId];
    float W = widths[ringId] * (1.0 + uAudioEnergy * 0.45);
    float spin = uTime * (0.14 - float(ringId) * 0.022) * (ringId % 2 == 0 ? 1.0 : -1.0);

    int s0 = seg;
    int s1 = (seg + 1) % segs;
    float a0 = float(s0) / float(segs) * 6.2831853 + spin;
    float a1 = float(s1) / float(segs) * 6.2831853 + spin;

    float a = (corner == 1 || corner == 4 || corner == 5) ? a1 : a0;
    float dy = (corner == 2 || corner == 3 || corner == 5) ? W : -W;

    vec3 p = vec3(cos(a) * R, dy, sin(a) * R);
    float ct = cos(tilt), st = sin(tilt);
    p = vec3(p.x, p.y * ct - p.z * st, p.y * st + p.z * ct);
    p.y += Y;

    gl_Position = uViewProj * vec4(p, 1.0);
    vGlow = 0.65 + 0.35 * sin(a * 4.0 + uTime * 2.0) + uAudioEnergy * 0.35;
  }`, `#version 300 es
  precision highp float;
  uniform float uLightTheme;
  in float vGlow;
  out vec4 fragColor;
  void main() {
    vec3 cDark  = vec3(1.0, 0.80, 0.28) * vGlow;
    vec3 cLight = vec3(0.96, 0.68, 0.12) * (0.75 + 0.25 * vGlow);
    fragColor = vec4(mix(cDark, cLight, uLightTheme), 0.72);
  }`);

  // ==================== PASS 4: 1,000,000 TRUE 3D MULTI-ANGLE NAIWAS ====================
  const naiwaProg = makeProgram(`#version 300 es
  precision highp float;

  const vec2 QUAD[6] = vec2[6](
    vec2(-0.5, 0.0), vec2( 0.5, 0.0), vec2(-0.5, 1.0),
    vec2(-0.5, 1.0), vec2( 0.5, 0.0), vec2( 0.5, 1.0)
  );
  const vec2 QUV[6] = vec2[6](
    vec2(0.0, 1.0), vec2(1.0, 1.0), vec2(0.0, 0.0),
    vec2(0.0, 0.0), vec2(1.0, 1.0), vec2(1.0, 0.0)
  );

  uniform sampler2D uMosaicLUT;
  uniform mat4  uViewProj;
  uniform vec3  uCamPos;
  uniform vec3  uCamRight;
  uniform vec3  uCamUp;
  uniform vec3  uCamFwd;
  uniform float uViewportH;
  uniform float uCount;
  uniform float uTime;
  uniform float uLaughTime;
  uniform float uIsLaughing;
  uniform float uAudioEnergy;
  uniform float uModeFrom;
  uniform float uModeTo;
  uniform float uMorph;
  uniform float uSizeMult;
  uniform vec4  uRipples[4];

  out vec2  vUv;
  out vec2  vLocalUv;
  out vec3  vTint;
  out vec3  vExactCol;
  out float vUseExact;
  out float vGlow;
  out float vPxSize;
  out float vCamDist;

  float hash11(uint n) {
    n = (n << 13u) ^ n;
    n = n * (n * n * 15731u + 789221u) + 1376312589u;
    return float(n & 0x7fffffffu) / 2147483647.0;
  }
  vec3 hash31(uint id) {
    return vec3(
      hash11(id * 1664525u + 1013904223u),
      hash11(id * 22695477u + 1u),
      hash11(id * 1103515245u + 12345u)
    );
  }

  // Evaluate true 3D position (feet anchored at wy), 3D facing yaw, 3D size, and color!
  void eval3D(int mode, uint id, float fid, float count, vec3 rnd,
              out vec3 pos, out float facingYaw, out float sz, out vec3 tint, out vec3 exactCol, out float useExact) {
    pos = vec3(0.0);
    facingYaw = 0.0;
    sz = 3.2;
    tint = vec3(1.0);
    exactCol = vec3(1.0, 0.82, 0.14);
    useExact = 0.0;

    if (count < 1.5) {
      pos = vec3(0.0, 0.0, 0.0);
      sz = 4.6;
      return;
    }

    if (mode == 0) {
      // 0: 3D 圆形竞技场 (Tiered 3D Amphitheater Stadium — EVERY Naiwa faces inward toward center stage!)
      float norm = (fid + 0.5) / count;
      float maxR = clamp(7.0 + pow(count, 0.44) * 0.24, 10.0, 96.0);
      float minR = min(5.0, maxR * 0.25);
      float r = mix(minR, maxR, sqrt(norm));
      float ang = fid * 2.39996323;
      // Stepped amphitheater tiers rising upward in 3D!
      float tier = floor((r - minR) / max(1.2, (maxR - minR) / 28.0));
      float y = tier * 0.48 + pow(max(0.0, (r - minR) / max(1.0, maxR - minR)), 1.55) * 14.0;
      pos = vec3(cos(ang) * r, y, sin(ang) * r);
      facingYaw = atan(-pos.x, -pos.z); // face center of Colosseum!
      sz = clamp(3.6 / pow(count, 0.17), 0.34, 2.8);
      float wave = 0.86 + 0.22 * sin(r * 0.35 - uLaughTime * 7.5);
      exactCol = mix(vec3(1.0, 0.78, 0.12), vec3(1.0, 0.94, 0.48), rnd.y) * wave;
    } else if (mode == 1) {
      // 1: 3D 百万大广场 (Vast 3D Grand Plaza stretching from foreground to golden horizon!)
      float cols = ceil(sqrt(count));
      float rows = ceil(count / cols);
      float c = mod(fid, cols);
      float r = floor(fid / cols);
      float span = clamp(4.0 + pow(count, 0.46) * 0.34, 8.0, 196.0);
      float u = (cols > 1.0) ? (c / (cols - 1.0) - 0.5) : 0.0;
      float v = (rows > 1.0) ? (r / (rows - 1.0) - 0.5) : 0.0;
      pos = vec3(u * span, 0.0, v * span);
      // Slight organic variation in facing direction so crowds feel alive in 3D!
      facingYaw = (rnd.z - 0.5) * 0.45;
      sz = clamp(3.5 / pow(count, 0.17), 0.32, 2.8);
      float wave = 0.85 + 0.22 * sin(pos.x * 0.16 + pos.z * 0.16 - uLaughTime * 7.0);
      exactCol = mix(vec3(1.0, 0.76, 0.10), vec3(1.0, 0.94, 0.46), rnd.y) * wave;
    } else if (mode == 2) {
      // 2: 3D 巨型奶蛙雕塑 (Towering 24m Volumetric 3D Statue built from up to 1,000,000 Naiwas!)
      uint lutIdx = id & 8191u;
      ivec2 uvPos = ivec2(int(lutIdx & 127u), int(lutIdx >> 7u));
      vec4 pDat = texelFetch(uMosaicLUT, uvPos, 0);
      vec4 cDat = texelFetch(uMosaicLUT, ivec2(uvPos.x, uvPos.y + 64), 0);
      float Hstat = 24.0;
      float wx = (pDat.r - 0.5) * Hstat + (rnd.x - 0.5) * 0.22;
      float wy = pDat.g * Hstat + (rnd.y - 0.5) * 0.22;
      // True 3D pear-body thickness! Shell bias puts more Naiwas near the 3D surface for crisp 360° volume!
      float shell = (rnd.z > 0.5 ? 1.0 : -1.0) * pow(abs(rnd.z * 2.0 - 1.0), 0.42);
      float wz = shell * pDat.b * (Hstat * 0.34);
      // Giant monument itself laughs & hops gently!
      float gHop = uIsLaughing * abs(sin(uLaughTime * 6.5)) * (0.45 + 0.55 * uAudioEnergy);
      pos = vec3(wx, max(0.0, wy + gHop), wz);
      facingYaw = atan(wx, wz + 0.001);
      sz = clamp(2.8 / pow(count, 0.24), 0.18, 2.2);
      float tStr = smoothstep(30.0, 1200.0, count);
      exactCol = cDat.rgb;
      useExact = tStr;
      tint = mix(vec3(1.0), clamp(cDat.rgb * 1.18 + vec3(0.03), 0.05, 1.35), tStr);
    } else if (mode == 3) {
      // 3: 3D 狂笑星球 (Floating 3D Planetary Globe hovering over the Golden Stage!)
      float norm = (fid + 0.5) / count;
      float y = 1.0 - 2.0 * norm;
      float radXZ = sqrt(max(0.0, 1.0 - y * y));
      float phi = fid * 2.39996323;
      float R = clamp(5.5 + pow(count, 0.26) * 0.52, 6.5, 22.0);
      float pulse = 1.0 + uIsLaughing * 0.04 * sin(uLaughTime * 10.0 + y * 5.0) * (0.5 + uAudioEnergy);
      vec3 dir = vec3(cos(phi) * radXZ, y, sin(phi) * radXZ);
      // Gentle planetary spin
      float sp = uTime * (0.18 + 0.24 * uIsLaughing);
      float cs = cos(sp), sn = sin(sp);
      dir = vec3(dir.x * cs - dir.z * sn, dir.y, dir.x * sn + dir.z * cs);
      pos = dir * (R * pulse) + vec3(0.0, R + 3.2, 0.0);
      facingYaw = atan(dir.x, dir.z);
      sz = clamp(3.2 / pow(count, 0.22), 0.22, 2.4);
      exactCol = mix(vec3(1.0, 0.78, 0.12), vec3(1.0, 0.94, 0.50), 0.5 + 0.5 * y);
    } else {
      // 4: 3D 螺旋通天塔 (Dramatic Double-Helix Golden Tornado soaring 55m into the sky!)
      float norm = (fid + 0.5) / count;
      float strand = float(id & 1u) * 3.14159265;
      float turns = 6.5;
      float ang = norm * turns * 6.2831853 + strand + uTime * (0.35 + 0.45 * uIsLaughing);
      float maxH = clamp(16.0 + pow(count, 0.24) * 1.4, 18.0, 56.0);
      float R = mix(4.5, 28.0, pow(norm, 0.85)) + (rnd.x - 0.5) * 2.6;
      float y = norm * maxH + (rnd.y - 0.5) * 1.2;
      pos = vec3(cos(ang) * R, max(0.0, y), sin(ang) * R);
      facingYaw = ang + 1.5708;
      sz = clamp(3.2 / pow(count, 0.20), 0.24, 2.4);
      exactCol = mix(vec3(1.0, 0.95, 0.62), vec3(1.0, 0.68, 0.08), norm);
    }
  }

  void main() {
    uint id = uint(gl_InstanceID);
    float fid = float(id);
    vec3 rnd = hash31(id + 23u);

    vec3 p0, p1, c0, c1, ec0, ec1;
    float f0, f1, s0, s1, ue0, ue1;
    int m0 = int(uModeFrom + 0.5);
    int m1 = int(uModeTo + 0.5);

    eval3D(m1, id, fid, uCount, rnd, p1, f1, s1, c1, ec1, ue1);
    if (m0 == m1 || uMorph >= 0.999) {
      p0 = p1; f0 = f1; s0 = s1; c0 = c1; ec0 = ec1; ue0 = ue1;
    } else {
      eval3D(m0, id, fid, uCount, rnd, p0, f0, s0, c0, ec0, ue0);
    }

    float mt = uMorph * uMorph * (3.0 - 2.0 * uMorph);
    vec3 worldPos  = mix(p0, p1, mt);
    float facing   = mix(f0, f1, mt);
    float baseSz   = mix(s0, s1, mt) * uSizeMult;
    vec3 tint      = mix(c0, c1, mt);
    vec3 exactCol  = mix(ec0, ec1, mt);
    float useExact = mix(ue0, ue1, mt);

    // Joyful 3D belly-laugh hop!
    float phase = rnd.x * 6.283185;
    float laughWave = sin(uLaughTime * (11.0 + rnd.y * 4.5) + phase);
    float hop = uIsLaughing * abs(laughWave) * baseSz * (0.14 + 0.20 * uAudioEnergy);
    worldPos.y += hop;

    // 3D Ground Shockwave Ripples launch nearby Naiwas up & outward!
    float ripBoost = 0.0;
    for (int i = 0; i < 4; i++) {
      vec4 rp = uRipples[i];
      float age = uTime - rp.z;
      if (age > 0.0 && age < 2.2) {
        vec2 d = worldPos.xz - rp.xy;
        float dist = length(d) + 0.01;
        float front = age * 26.0;
        float band = exp(-pow((dist - front) / 3.8, 2.0)) * (1.0 - age / 2.2) * rp.w;
        worldPos.xz += (d / dist) * band * 1.4;
        worldPos.y  += band * (2.6 + baseSz * 0.6);
        ripBoost += band;
      }
    }

    // Distance & Frustum Cull in 3D space!
    vec3 toCam = uCamPos - worldPos;
    float camDist = length(toCam);
    vec4 centerClip = uViewProj * vec4(worldPos + vec3(0.0, baseSz * 0.5, 0.0), 1.0);
    if (centerClip.w <= 0.025) {
      gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      vUv = vec2(0.0); vLocalUv = vec2(0.0); vTint = vec3(1.0); vExactCol = vec3(1.0);
      vUseExact = 0.0; vGlow = 0.0; vPxSize = 0.0; vCamDist = 999.0;
      return;
    }
    vec2 centerNdc = centerClip.xy / centerClip.w;
    // Approximate projected pixel size of this Naiwa on screen
    float pxSize = (baseSz * 1.12 / max(0.25, centerClip.w)) * uViewportH;
    float ndcPad = clamp(pxSize / max(1.0, uViewportH) * 1.4, 0.04, 0.85);
    if (abs(centerNdc.x) > 1.06 + ndcPad || abs(centerNdc.y) > 1.06 + ndcPad) {
      gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      vUv = vec2(0.0); vLocalUv = vec2(0.0); vTint = vec3(1.0); vExactCol = vec3(1.0);
      vUseExact = 0.0; vGlow = 0.0; vPxSize = 0.0; vCamDist = 999.0;
      return;
    }

    // Ensure far-horizon Naiwas remain at least ~2.6px visible dots so 1,000,000 reads clearly!
    float minWorldSz = (2.6 / max(1.0, uViewportH)) * centerClip.w;
    float sz = max(baseSz * (1.0 + ripBoost * 0.35), minWorldSz);

    // Blend upright world-Y billboard with camera-Up billboard when camera looks steeply down from aerial drone!
    float aerialMix = smoothstep(0.35, 0.85, abs(uCamFwd.y));
    vec3 bbRight = uCamRight;
    vec3 bbUp    = normalize(mix(vec3(0.0, 1.0, 0.0), uCamUp, aerialMix));

    // Squash-and-stretch + joyful laugh rock
    float sq = uIsLaughing * (0.06 * laughWave + 0.045 * uAudioEnergy);
    vec2 q = QUAD[gl_VertexID];
    float lx = q.x * sz * (1.0 - sq);
    float ly = q.y * sz * (1.0 + sq);
    float tilt = uIsLaughing * sin(uLaughTime * (7.0 + rnd.z * 3.0) + phase) * 0.12;
    float ct = cos(tilt), st = sin(tilt);
    float rx = lx * ct - (ly - sz * 0.5) * st;
    float ry = lx * st + (ly - sz * 0.5) * ct + sz * 0.5;

    vec3 vertWorld = worldPos + bbRight * rx + bbUp * ry;
    gl_Position = uViewProj * vec4(vertWorld, 1.0);

    // REAL 8-ANGLE 3D TURNTABLE SELECTION!
    // Orbiting behind a Naiwa displays its ACTUAL 3D back; orbiting sideways displays its 3D profile!
    float camYaw = atan(toCam.x, toCam.z);
    float relYaw = mod(camYaw - facing + 6.2831853, 6.2831853);
    float angleRow = mod(floor(relYaw / 0.78539816 + 0.5), 8.0); // 0..7

    float frameCol = 0.0;
    if (uIsLaughing > 0.5) {
      float fRate = 12.0 + rnd.z * 4.0;
      frameCol = 1.0 + floor(mod(uLaughTime * fRate + rnd.x * 7.0 + ripBoost * 3.0, 7.0));
    }

    vec2 localUv = QUV[gl_VertexID] * 0.984 + 0.008;
    vUv = (vec2(frameCol, angleRow) + localUv) * 0.125;
    vLocalUv = QUV[gl_VertexID];

    vTint = tint;
    vExactCol = exactCol;
    vUseExact = useExact;
    vGlow = ripBoost * 0.42 + uIsLaughing * uAudioEnergy * 0.15;
    vPxSize = pxSize;
    vCamDist = camDist;
  }`, `#version 300 es
  precision highp float;

  uniform sampler2D uAtlas;
  uniform float uLightTheme;
  uniform float uAudioEnergy;

  in vec2  vUv;
  in vec2  vLocalUv;
  in vec3  vTint;
  in vec3  vExactCol;
  in float vUseExact;
  in float vGlow;
  in float vPxSize;
  in float vCamDist;

  out vec4 fragColor;

  void main() {
    vec3 col;
    if (vPxSize < 4.8) {
      // Distant 1,000,000-scale fast 3D golden capsule LOD
      vec2 p = (vLocalUv - 0.5) * 2.0;
      float r2 = dot(p, p);
      if (r2 > 0.80) discard;
      col = vExactCol + vec3(1.0, 0.88, 0.42) * vGlow;
    } else {
      vec4 tex = texture(uAtlas, vUv);
      // Crisp depth-tested alpha cutout so 1,000,000 Naiwas sort cleanly in 360° 3D!
      if (tex.a < 0.34) discard;
      vec3 spriteCol = tex.rgb * vTint;
      float detailBlend = smoothstep(4.8, 16.0, vPxSize);
      col = mix(mix(spriteCol, vExactCol, vUseExact * 0.72), spriteCol, detailBlend);
      col += vec3(1.0, 0.84, 0.35) * vGlow;
    }

    // Seamless 3D atmospheric depth fog into the arena horizon!
    vec3 fogDark  = vec3(0.115, 0.092, 0.068) + vec3(0.06, 0.04, 0.01) * uAudioEnergy;
    vec3 fogLight = vec3(0.98, 0.95, 0.87);
    vec3 fogCol   = mix(fogDark, fogLight, uLightTheme);
    float fogAmt  = 1.0 - exp(-pow(vCamDist * 0.0040, 1.45));
    col = mix(col, fogCol, clamp(fogAmt * 0.92, 0.0, 0.92));

    fragColor = vec4(col, 1.0);
  }`);

  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);

  function getUniforms(prog, names) {
    const out = {};
    for (const n of names) out[n] = gl.getUniformLocation(prog, n);
    return out;
  }

  const USky = getUniforms(skyProg, ["uCamFwd", "uCamRight", "uCamUp", "uAspect", "uTime", "uLightTheme", "uAudioEnergy"]);
  const UFloor = getUniforms(floorProg, ["uViewProj", "uCamPos", "uTime", "uLightTheme", "uAudioEnergy", "uRipples"]);
  const URing = getUniforms(ringProg, ["uViewProj", "uTime", "uAudioEnergy", "uLightTheme"]);
  const UNaiwa = getUniforms(naiwaProg, [
    "uAtlas", "uMosaicLUT", "uViewProj", "uCamPos", "uCamRight", "uCamUp", "uCamFwd",
    "uViewportH", "uCount", "uTime", "uLaughTime", "uIsLaughing", "uAudioEnergy",
    "uModeFrom", "uModeTo", "uMorph", "uSizeMult", "uRipples", "uLightTheme"
  ]);

  function loadTex(uri, unit, nearest = false, mipmap = true) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        const tex = gl.createTexture();
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        if (nearest) {
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
        } else {
          if (mipmap) {
            gl.generateMipmap(gl.TEXTURE_2D);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
          } else {
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
          }
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        }
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        resolve(tex);
      };
      img.onerror = reject;
      img.src = uri;
    });
  }

  // ---------------- Exact Individual-Naiwa Locator + 5-Shot Close-Up Detail Auto-Director ----------------
  function clampVal(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }

  function getSceneScale() {
    if (state.count <= 1) return 6.4;
    if (state.modeTo === 2) return 26.0;
    if (state.modeTo === 3) return Math.min(36.0, 12.0 + Math.pow(state.count, 0.25) * 1.1);
    if (state.modeTo === 4) return Math.min(48.0, 18.0 + Math.pow(state.count, 0.24) * 1.3);
    return Math.min(92.0, 12.0 + Math.pow(state.count, 0.36) * 0.65);
  }

  // Exact JS twin of GLSL `eval3D()` so camera switches lock dead-center onto a REAL individual 3D Naiwa!
  function sampleIndividualNaiwa(mode, count, slot) {
    if (count <= 1) {
      return { pos: [0, 0, 0], facing: 0.0, sz: 4.6 * state.sizeMult };
    }
    const fracs = [0.02, 0.11, 0.27, 0.44, 0.63, 0.81, 0.05, 0.35];
    const id = Math.min(count - 1, Math.floor(fracs[Math.abs(slot) % fracs.length] * count));
    const fid = id;
    const norm = (fid + 0.5) / count;

    if (mode === 0) {
      // 3D Colosseum exact instance
      const maxR = clampVal(7.0 + Math.pow(count, 0.44) * 0.24, 10.0, 96.0);
      const minR = Math.min(5.0, maxR * 0.25);
      const r = minR + (maxR - minR) * Math.sqrt(norm);
      const ang = fid * 2.39996323;
      const tier = Math.floor((r - minR) / Math.max(1.2, (maxR - minR) / 28.0));
      const y = tier * 0.48 + Math.pow(Math.max(0.0, (r - minR) / Math.max(1.0, maxR - minR)), 1.55) * 14.0;
      const x = Math.cos(ang) * r, z = Math.sin(ang) * r;
      const sz = clampVal(3.6 / Math.pow(count, 0.17), 0.34, 2.8) * state.sizeMult;
      return { pos: [x, y, z], facing: Math.atan2(-x, -z), sz };
    }
    if (mode === 1) {
      // 3D Grand Plaza exact instance
      const cols = Math.ceil(Math.sqrt(count));
      const rows = Math.ceil(count / cols);
      const c = fid % cols, r = Math.floor(fid / cols);
      const span = clampVal(4.0 + Math.pow(count, 0.46) * 0.34, 8.0, 196.0);
      const u = cols > 1 ? (c / (cols - 1) - 0.5) : 0.0;
      const v = rows > 1 ? (r / (rows - 1) - 0.5) : 0.0;
      const sz = clampVal(3.5 / Math.pow(count, 0.17), 0.32, 2.8) * state.sizeMult;
      return { pos: [u * span, 0.0, v * span], facing: 0.0, sz };
    }
    if (mode === 2) {
      // 3D Giant Naiwa Monument surface landmarks (zooming right onto mini Naiwas forming teeth/belly/paws!)
      const spots = [
        [ 0.4, 16.5,  3.6,  0.12], // Laughing mouth & teeth surface
        [ 0.0,  9.2,  5.2,  0.00], // Cream belly center
        [-3.8, 11.4,  3.4, -0.55], // Plump golden left arm
        [ 3.6,  8.5,  3.8,  0.55], // Dark olive right paw
        [ 0.0, 11.8, -4.6,  3.14], // Round yellow back surface
      ];
      const sp = spots[Math.abs(slot) % spots.length];
      const sz = clampVal(2.8 / Math.pow(count, 0.24), 0.18, 2.2) * state.sizeMult;
      return { pos: [sp[0], sp[1], sp[2]], facing: sp[3], sz };
    }
    if (mode === 3) {
      // 3D Planet exact surface Naiwa (with current spin!)
      const y0 = 1.0 - 2.0 * norm;
      const radXZ = Math.sqrt(Math.max(0.0, 1.0 - y0 * y0));
      const phi = fid * 2.39996323;
      const R = clampVal(5.5 + Math.pow(count, 0.26) * 0.52, 6.5, 22.0);
      let dx = Math.cos(phi) * radXZ, dy = y0, dz = Math.sin(phi) * radXZ;
      const sp = currentSimTime * (0.18 + 0.24 * (state.isLaughing ? 1.0 : 0.0));
      const cs = Math.cos(sp), sn = Math.sin(sp);
      const rx = dx * cs - dz * sn, rz = dx * sn + dz * cs;
      const sz = clampVal(3.2 / Math.pow(count, 0.22), 0.22, 2.4) * state.sizeMult;
      return { pos: [rx * R, dy * R + R + 3.2, rz * R], facing: Math.atan2(rx, rz), sz };
    }
    // 3D Spiral Helix exact instance
    const strand = (id & 1) * Math.PI;
    const ang = norm * 6.5 * Math.PI * 2.0 + strand + currentSimTime * (0.35 + 0.45 * (state.isLaughing ? 1.0 : 0.0));
    const maxH = clampVal(16.0 + Math.pow(count, 0.24) * 1.4, 18.0, 56.0);
    const R = 4.5 + (28.0 - 4.5) * Math.pow(norm, 0.85);
    const y = norm * maxH;
    const sz = clampVal(3.2 / Math.pow(count, 0.20), 0.24, 2.4) * state.sizeMult;
    return { pos: [Math.cos(ang) * R, y, Math.sin(ang) * R], facing: ang + 1.5708, sz };
  }

  function smooth01(x) {
    const t = clampVal(x, 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
  }

  function updateAutoDirector(dt) {
    if (!state.autoCam) return;
    const speed = state.isLaughing ? 1.0 : 0.72;
    state.camTotalTime += dt * speed;
    state.shotTimer += dt * speed;

    const SHOT_DUR = 8.5;
    if (state.shotTimer >= SHOT_DUR) {
      state.shotTimer = 0.0;
      state.shotIdx = (state.shotIdx + 1) % 5;
      state.focusSlot++;
      shotLabel.textContent = SHOT_NAMES[state.shotIdx];
    }

    const u = state.shotTimer / SHOT_DUR; // 0..1 inside current shot
    const S = getSceneScale();
    const hero = sampleIndividualNaiwa(state.modeTo, state.count, state.focusSlot + state.shotIdx);
    const hPos = [hero.pos[0], hero.pos[1] + hero.sz * 0.52, hero.pos[2]];
    // Exact macro framing distance so a SINGLE 3D Naiwa fills ~60% of screen height with crisp HD teeth/eyes!
    const closeDist = Math.max(0.42, hero.sz * 2.15);
    const baseY = state.modeTo === 2 ? 11.5 : (state.modeTo === 3 ? (6.5 + Math.pow(state.count, 0.26) * 0.52) : (state.modeTo === 4 ? 18.0 : 2.8));

    if (state.shotIdx === 0) {
      // Shot 1: Hero Close-Up Front Detail Showcase -> gentle orbital drift around ONE laughing Naiwa!
      const pull = smooth01((u - 0.68) / 0.32);
      state.tYaw   = hero.facing + Math.sin(u * Math.PI * 1.4) * 0.55;
      state.tPitch = 0.14 + 0.10 * Math.sin(u * Math.PI) + pull * 0.18;
      state.tDist  = closeDist * (1.05 + 0.15 * Math.cos(u * Math.PI * 2.0)) * (1.0 - pull) + (closeDist * 4.5) * pull;
      state.tTarget = [hPos[0], hPos[1], hPos[2]];
    } else if (state.shotIdx === 1) {
      // Shot 2: Full 360° Close-Up Orbital Inspection around ONE Naiwa (shows front -> side -> back -> front in HD!)
      state.tYaw   = hero.facing - 0.6 + u * Math.PI * 2.0;
      state.tPitch = 0.18 + 0.14 * Math.sin(u * Math.PI * 2.0);
      state.tDist  = closeDist * (1.15 + 0.28 * Math.sin(u * Math.PI));
      state.tTarget = [hPos[0], hPos[1], hPos[2]];
    } else if (state.shotIdx === 2) {
      // Shot 3: Low-Angle Street-Level Dolly Glide PAST individual Naiwas in the crowd!
      const nextHero = sampleIndividualNaiwa(state.modeTo, state.count, state.focusSlot + state.shotIdx + 1);
      const glide = smooth01(u);
      const gx = hPos[0] + (nextHero.pos[0] - hPos[0]) * glide * 0.22;
      const gy = hPos[1] + (nextHero.pos[1] + nextHero.sz * 0.52 - hPos[1]) * glide * 0.22;
      const gz = hPos[2] + (nextHero.pos[2] - hPos[2]) * glide * 0.22;
      state.tYaw   = hero.facing + 0.45 - u * 0.9;
      state.tPitch = 0.10 + 0.08 * Math.sin(u * Math.PI);
      state.tDist  = closeDist * (1.35 + 0.55 * Math.sin(u * Math.PI));
      state.tTarget = [gx, gy, gz];
    } else if (state.shotIdx === 3) {
      // Shot 4: Close-Up Detail Hold (0..0.42) -> Breathtaking High Aerial Drone Pullback to 1,000,000 Vista!
      const pull = smooth01((u - 0.36) / 0.54);
      const logD = Math.log(closeDist * 1.1) * (1.0 - pull) + Math.log(Math.max(closeDist * 3.0, S * 1.12)) * pull;
      state.tYaw   = hero.facing + 0.25 + pull * 1.25;
      state.tPitch = 0.16 * (1.0 - pull) + 0.86 * pull;
      state.tDist  = Math.exp(logD);
      state.tTarget = [
        hPos[0] * (1.0 - pull),
        hPos[1] * (1.0 - pull) + baseY * 0.65 * pull,
        hPos[2] * (1.0 - pull),
      ];
    } else {
      // Shot 5: 3/4 Back-to-Front Close-Up Detail (0..0.48) -> Sweeping Spiral Reveal Panorama!
      const pull = smooth01((u - 0.42) / 0.52);
      const logD = Math.log(closeDist * 1.15) * (1.0 - pull) + Math.log(Math.max(closeDist * 2.8, S * 0.98)) * pull;
      state.tYaw   = hero.facing + 2.35 - u * 2.6;
      state.tPitch = 0.20 * (1.0 - pull) + 0.46 * pull;
      state.tDist  = Math.exp(logD);
      state.tTarget = [
        hPos[0] * (1.0 - pull),
        hPos[1] * (1.0 - pull) + baseY * pull,
        hPos[2] * (1.0 - pull),
      ];
    }
  }

  function setAutoCam(on) {
    state.autoCam = !!on;
    autoCamBtn.classList.toggle("active", state.autoCam);
    autoCamBtn.textContent = state.autoCam ? "🎬 运镜中" : "🎬 运镜";
    shotLabel.textContent = state.autoCam ? SHOT_NAMES[state.shotIdx] : "手动 3D 自由视角";
  }

  function nextCameraShot() {
    state.shotIdx = (state.shotIdx + 1) % 5;
    state.shotTimer = 0.0;
    state.focusSlot++;
    setAutoCam(true);
    shotLabel.textContent = SHOT_NAMES[state.shotIdx];
    // Immediately pull target camera right onto the next individual Naiwa's close-up details!
    updateAutoDirector(0.0);
  }

  function focusRandomNaiwa() {
    state.focusSlot++;
    state.shotIdx = 1; // 360° HD close-up orbit around that single Naiwa!
    state.shotTimer = 0.0;
    setAutoCam(true);
    shotLabel.textContent = `贴脸特写 · 第 #${((state.focusSlot * 7919) % state.count) + 1} 号奶蛙`;
    updateAutoDirector(0.0);
  }

  // ---------------- UI Helpers & Interactions ----------------
  function formatCountCn(n) {
    if (n === 1000000) return "只 3D 奶蛙（满编一百万！）";
    if (n >= 10000) return `只 3D 奶蛙（${(n / 10000).toFixed(n % 10000 === 0 ? 0 : 1)} 万）`;
    return "只 3D 奶蛙";
  }

  function setCount(n, fromSlider = false) {
    n = Math.max(1, Math.min(MAX_COUNT, Math.round(n)));
    state.count = n;
    heroCount.textContent = n.toLocaleString("en-US");
    heroUnit.textContent = formatCountCn(n);
    countInput.value = String(n);
    if (!fromSlider) countSlider.value = Math.log10(n).toFixed(4);
    presetBtns.forEach(b => b.classList.toggle("active", Number(b.dataset.count) === n));
    if (mobileMillionBtn) {
      mobileMillionBtn.textContent = (n === MAX_COUNT) ? "100只" : "🔥100万";
    }
    if (!state.autoCam) {
      state.tDist = getSceneScale() * 1.05;
    }
    audioEngine.rebuildVoices(false);
  }

  function setFormation(mode) {
    if (mode === state.modeTo) return;
    state.modeFrom = state.modeTo;
    state.modeTo = mode;
    state.morph = 0.0;
    modeBtns.forEach(b => b.classList.toggle("active", Number(b.dataset.mode) === mode));
    if (mode === 2 && state.count < 1000) setCount(10000);
    if (!state.autoCam) {
      state.tDist = getSceneScale() * 1.05;
      state.tTarget = [0, mode === 2 ? 11.5 : (mode === 3 ? 14.0 : 3.0), 0];
    }
  }

  async function togglePlay() {
    if (!state.isLaughing) {
      state.isLaughing = true;
      playBtn.textContent = "⏸ 暂停（集体凝视）";
      playBtn.classList.add("playing");
      if (mobilePlayBtn) { mobilePlayBtn.textContent = "⏸ 暂停"; mobilePlayBtn.classList.add("playing"); }
      centerHint.classList.add("hidden");
      await audioEngine.start();
      spawnShockwave3D(0, 0, window.innerWidth * 0.5, window.innerHeight * 0.45, false);
    } else {
      state.isLaughing = false;
      playBtn.textContent = "▶ 播放哈哈大笑";
      playBtn.classList.remove("playing");
      if (mobilePlayBtn) { mobilePlayBtn.textContent = "▶ 哈哈大笑"; mobilePlayBtn.classList.remove("playing"); }
      audioEngine.stop();
    }
  }

  const HA_WORDS = ["哈哈哈!", "哈哈哈哈哈!", "鹅鹅鹅!", "笑死我了!", "HA HA HA!", "绷不住了!"];
  function spawnHaPop(px, py) {
    const el = document.createElement("div");
    el.className = "ha-pop";
    el.textContent = HA_WORDS[Math.floor(Math.random() * HA_WORDS.length)];
    el.style.left = px + "px";
    el.style.top = py + "px";
    el.style.fontSize = (18 + Math.random() * 18) + "px";
    el.style.setProperty("--rot", (Math.random() * 24 - 12).toFixed(1) + "deg");
    fxLayer.appendChild(el);
    setTimeout(() => el.remove(), 980);
  }

  function spawnShockwave3D(wx, wz, screenX, screenY, withPopAudio = true) {
    const rp = state.ripples[state.rippleIdx % 4];
    state.rippleIdx++;
    rp.x = wx; rp.z = wz; rp.t = currentSimTime; rp.s = 1.0;
    spawnHaPop(screenX, screenY);
    if (withPopAudio) audioEngine.triggerPop(Math.random() * 2 - 1);
  }

  // Event Wiring
  playBtn.addEventListener("click", togglePlay);
  centerHint.addEventListener("click", togglePlay);
  autoCamBtn.addEventListener("click", () => setAutoCam(!state.autoCam));
  nextShotBtn.addEventListener("click", nextCameraShot);
  focusOneBtn.addEventListener("click", focusRandomNaiwa);

  countSlider.addEventListener("input", () => {
    const v = parseFloat(countSlider.value);
    setCount(v >= 5.998 ? MAX_COUNT : Math.round(Math.pow(10, v)), true);
  });
  countInput.addEventListener("change", () => {
    const v = parseInt(countInput.value, 10);
    setCount(isNaN(v) ? 1 : v, false);
  });
  presetBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      setCount(Number(btn.dataset.count), false);
      spawnShockwave3D(0, 0, window.innerWidth * 0.5, window.innerHeight * 0.48, state.isLaughing);
    });
  });
  modeBtns.forEach(btn => btn.addEventListener("click", () => setFormation(Number(btn.dataset.mode))));

  voiceModeEl.addEventListener("change", () => { state.voiceMode = voiceModeEl.value; audioEngine.rebuildVoices(true); });
  volSlider.addEventListener("input", () => { state.volume = parseFloat(volSlider.value); audioEngine.setVolume(state.volume); });
  speedSlider.addEventListener("input", () => { state.animSpeed = parseFloat(speedSlider.value); audioEngine.updateSpeed(); });
  sizeSlider.addEventListener("input", () => { state.sizeMult = parseFloat(sizeSlider.value); });

  themeBtn.addEventListener("click", () => {
    state.lightTheme = !state.lightTheme;
    document.body.classList.toggle("theme-light", state.lightTheme);
    themeBtn.innerHTML = state.lightTheme ? '☾<span class="m-hide"> 暗黑</span>' : '☀<span class="m-hide"> 亮色</span>';
  });

  resetCamBtn.addEventListener("click", () => {
    setAutoCam(false);
    state.tYaw = 0.45; state.tPitch = 0.34;
    state.tDist = getSceneScale() * 1.05;
    state.tTarget = [0, state.modeTo === 2 ? 11.5 : 3.0, 0];
  });

  hideDockBtn.addEventListener("click", () => setDockOpen(false));
  showDockBtn.addEventListener("click", () => setDockOpen(true));
  mobileCloseDockBtn.addEventListener("click", () => setDockOpen(false));
  mobileSettingsBtn.addEventListener("click", () => setDockOpen(true));
  mobilePlayBtn.addEventListener("click", togglePlay);
  mobileShotBtn.addEventListener("click", nextCameraShot);
  mobileMillionBtn.addEventListener("click", () => {
    setCount(state.count === MAX_COUNT ? 100 : MAX_COUNT, false);
    spawnShockwave3D(0, 0, window.innerWidth * 0.5, window.innerHeight * 0.45, state.isLaughing);
  });

  burstBtn.addEventListener("click", () => {
    if (!state.isLaughing) togglePlay();
    const S = getSceneScale() * 0.35;
    for (let i = 0; i < 3; i++) {
      setTimeout(() => {
        spawnShockwave3D((Math.random() - 0.5) * S, (Math.random() - 0.5) * S,
          window.innerWidth * (0.3 + Math.random() * 0.4), window.innerHeight * (0.28 + Math.random() * 0.34), true);
      }, i * 140);
    }
  });

  window.addEventListener("keydown", (e) => {
    if (document.activeElement === countInput) return;
    if (e.code === "Space") { e.preventDefault(); togglePlay(); }
    else if (e.code === "KeyC") setAutoCam(!state.autoCam);
    else if (e.code === "KeyV") nextCameraShot();
    else if (e.code === "KeyZ") focusRandomNaiwa();
  });

  // ---------------- 3D Orbit / Pan / Dolly + Mobile 2-Finger Pinch-to-Zoom ----------------
  let dragMode = 0; // 0=none, 1=orbit, 2=pan
  let dragDist = 0, lastX = 0, lastY = 0;
  let lastCamEye = [0, 8, 24], lastCamRight = [1, 0, 0], lastCamUp = [0, 1, 0], lastCamFwd = [0, 0, -1];
  const activePointers = new Map();
  let lastPinchDist = 0;

  canvas.addEventListener("contextmenu", e => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    // On mobile, tapping the 3D canvas while settings drawer is open dismisses the drawer immediately!
    if (isMobileLayout() && !controlDock.classList.contains("collapsed")) {
      setDockOpen(false);
    }
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (activePointers.size === 1) {
      dragMode = (e.button === 2 || e.shiftKey) ? 2 : 1;
      dragDist = 0; lastX = e.clientX; lastY = e.clientY;
    } else if (activePointers.size === 2) {
      const pts = Array.from(activePointers.values());
      lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      dragMode = 0; dragDist = 99;
    }
    canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener("pointermove", (e) => {
    if (!activePointers.has(e.pointerId)) return;
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    if (activePointers.size === 2) {
      const pts = Array.from(activePointers.values());
      const curDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      if (lastPinchDist > 8 && curDist > 8) {
        if (state.autoCam) setAutoCam(false);
        const ratio = lastPinchDist / curDist;
        state.tDist = Math.max(0.26, Math.min(220.0, state.tDist * ratio));
      }
      lastPinchDist = curDist;
      return;
    }

    if (!dragMode) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    dragDist += Math.hypot(dx, dy);
    lastX = e.clientX; lastY = e.clientY;
    if (dragDist > 5 && state.autoCam) setAutoCam(false);

    if (dragMode === 1) {
      state.tYaw -= dx * 0.0062;
      state.tPitch = Math.max(0.03, Math.min(1.46, state.tPitch + dy * 0.0055));
    } else {
      const panSpd = state.dist * 0.0016;
      state.tTarget[0] -= lastCamRight[0] * dx * panSpd - lastCamUp[0] * dy * panSpd;
      state.tTarget[1] = Math.max(0.0, state.tTarget[1] + lastCamUp[1] * dy * panSpd);
      state.tTarget[2] -= lastCamRight[2] * dx * panSpd - lastCamUp[2] * dy * panSpd;
    }
  });

  function onPointerEnd(e) {
    const wasSingleTap = (activePointers.size === 1 && dragDist < 7);
    activePointers.delete(e.pointerId);
    if (activePointers.size === 0) {
      dragMode = 0;
      lastPinchDist = 0;
    } else if (activePointers.size === 1) {
      const rem = Array.from(activePointers.values())[0];
      lastX = rem.x; lastY = rem.y;
      dragMode = 1;
    }
    if (wasSingleTap) {
      if (!state.isLaughing) {
        togglePlay();
      } else {
        const w = window.innerWidth, h = Math.max(1, window.innerHeight);
        const aspect = w / h, tf = 0.4452;
        const nx = (e.clientX / w) * 2.0 - 1.0;
        const ny = 1.0 - (e.clientY / h) * 2.0;
        let rx = lastCamFwd[0] + lastCamRight[0] * nx * aspect * tf + lastCamUp[0] * ny * tf;
        let ry = lastCamFwd[1] + lastCamRight[1] * nx * aspect * tf + lastCamUp[1] * ny * tf;
        let rz = lastCamFwd[2] + lastCamRight[2] * nx * aspect * tf + lastCamUp[2] * ny * tf;
        let wx = state.target[0], wz = state.target[2];
        if (ry < -0.02) {
          const hitT = Math.min(180, -lastCamEye[1] / ry);
          wx = lastCamEye[0] + rx * hitT;
          wz = lastCamEye[2] + rz * hitT;
        }
        spawnShockwave3D(wx, wz, e.clientX, e.clientY, true);
      }
    }
  }
  canvas.addEventListener("pointerup", onPointerEnd);
  canvas.addEventListener("pointercancel", onPointerEnd);

  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    if (state.autoCam) setAutoCam(false);
    const factor = e.deltaY < 0 ? 0.84 : 1.18;
    state.tDist = Math.max(0.26, Math.min(220.0, state.tDist * factor));
  }, { passive: false });

  // ---------------- Resize & Main 3D Render Loop ----------------
  let canvasW = 1, canvasH = 1;
  let lastWasMobile = null;
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2.0);
    canvasW = Math.max(1, Math.floor(window.innerWidth * dpr));
    canvasH = Math.max(1, Math.floor(window.innerHeight * dpr));
    canvas.width = canvasW; canvas.height = canvasH;
    gl.viewport(0, 0, canvasW, canvasH);
    const mob = isMobileLayout();
    if (mob !== lastWasMobile) {
      lastWasMobile = mob;
      setDockOpen(!mob);
    }
  }
  window.addEventListener("resize", resize);
  resize();

  let currentSimTime = 0;
  let lastTs = performance.now();
  let fpsFrames = 0, fpsAcc = 0;
  const rippleBuf = new Float32Array(16);

  async function boot() {
    await Promise.all([
      loadTex(ATLAS_URI, 0, false, true),
      loadTex(MOSAIC_URI, 1, true, false),
    ]);
    gl.useProgram(naiwaProg);
    gl.uniform1i(UNaiwa.uAtlas, 0);
    gl.uniform1i(UNaiwa.uMosaicLUT, 1);

    setCount(100, false);

    function frame(now) {
      const dt = Math.min(0.05, (now - lastTs) / 1000.0);
      lastTs = now;
      currentSimTime += dt;

      if (state.isLaughing) state.laughTime += dt * state.animSpeed;
      if (state.morph < 1.0) state.morph = Math.min(1.0, state.morph + dt * 2.2);

      updateAutoDirector(dt);

      // Smooth spring 3D camera interpolation: target centers ~2x faster than distance swoop so Naiwa stays dead-center!
      const damp = 1.0 - Math.exp(-dt * (state.autoCam ? 3.8 : 12.0));
      const tgtDamp = 1.0 - Math.exp(-dt * (state.autoCam ? 7.8 : 14.0));
      state.yaw   += (state.tYaw   - state.yaw)   * damp;
      state.pitch += (state.tPitch - state.pitch) * damp;
      state.dist  = Math.exp(Math.log(Math.max(0.1, state.dist)) + (Math.log(Math.max(0.1, state.tDist)) - Math.log(Math.max(0.1, state.dist))) * damp);
      state.target[0] += (state.tTarget[0] - state.target[0]) * tgtDamp;
      state.target[1] += (state.tTarget[1] - state.target[1]) * tgtDamp;
      state.target[2] += (state.tTarget[2] - state.target[2]) * tgtDamp;

      // Compute true 3D eye position above ground plane (allows eye-level macro on tiny 0.34m Naiwas!)
      const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
      const eye = [
        state.target[0] + Math.sin(state.yaw) * cp * state.dist,
        Math.max(0.08, state.target[1] + sp * state.dist),
        state.target[2] + Math.cos(state.yaw) * cp * state.dist,
      ];
      const aspect = canvasW / Math.max(1, canvasH);
      const proj = mat4Perspective(48.0 * Math.PI / 180.0, aspect, 0.025, 700.0);
      const cam = mat4LookAt(eye, state.target, [0, 1, 0]);
      const viewProj = mat4Mul(proj, cam.view);
      lastCamEye = eye; lastCamRight = cam.right; lastCamUp = cam.up; lastCamFwd = cam.forward;

      const rawE = audioEngine.sampleEnergy();
      const targetE = state.isLaughing ? Math.max(0.22, rawE) : 0.0;
      state.audioEnergy += (targetE - state.audioEnergy) * (1.0 - Math.exp(-dt * 18.0));
      brandDot.style.transform = `scale(${(1.0 + state.audioEnergy * 0.45).toFixed(2)})`;

      fpsFrames++; fpsAcc += dt;
      if (fpsAcc >= 0.35) {
        fpsLabel.textContent = `${Math.round(fpsFrames / fpsAcc)} FPS`;
        fpsFrames = 0; fpsAcc = 0;
      }

      for (let i = 0; i < 4; i++) {
        rippleBuf[i * 4 + 0] = state.ripples[i].x;
        rippleBuf[i * 4 + 1] = state.ripples[i].z;
        rippleBuf[i * 4 + 2] = state.ripples[i].t;
        rippleBuf[i * 4 + 3] = state.ripples[i].s;
      }

      const lightF = state.lightTheme ? 1.0 : 0.0;

      gl.clearDepth(1.0);
      gl.clear(gl.DEPTH_BUFFER_BIT);

      // 1. Render 3D Sky Dome (no depth write)
      gl.disable(gl.DEPTH_TEST);
      gl.disable(gl.BLEND);
      gl.useProgram(skyProg);
      gl.uniform3fv(USky.uCamFwd, cam.forward);
      gl.uniform3fv(USky.uCamRight, cam.right);
      gl.uniform3fv(USky.uCamUp, cam.up);
      gl.uniform1f(USky.uAspect, aspect);
      gl.uniform1f(USky.uTime, currentSimTime);
      gl.uniform1f(USky.uLightTheme, lightF);
      gl.uniform1f(USky.uAudioEnergy, state.audioEnergy);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // 2. Render 3D Reflective Perspective Floor Stage (writes depth!)
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.depthMask(true);
      gl.useProgram(floorProg);
      gl.uniformMatrix4fv(UFloor.uViewProj, false, viewProj);
      gl.uniform3fv(UFloor.uCamPos, eye);
      gl.uniform1f(UFloor.uTime, currentSimTime);
      gl.uniform1f(UFloor.uLightTheme, lightF);
      gl.uniform1f(UFloor.uAudioEnergy, state.audioEnergy);
      gl.uniform4fv(UFloor.uRipples, rippleBuf);
      gl.drawArrays(gl.TRIANGLES, 0, 6);

      // 3. Render 1,000,000 True 3D Multi-Angle Naiwas (with real depth occlusion!)
      gl.useProgram(naiwaProg);
      gl.uniformMatrix4fv(UNaiwa.uViewProj, false, viewProj);
      gl.uniform3fv(UNaiwa.uCamPos, eye);
      gl.uniform3fv(UNaiwa.uCamRight, cam.right);
      gl.uniform3fv(UNaiwa.uCamUp, cam.up);
      gl.uniform3fv(UNaiwa.uCamFwd, cam.forward);
      gl.uniform1f(UNaiwa.uViewportH, canvasH);
      gl.uniform1f(UNaiwa.uCount, state.count);
      gl.uniform1f(UNaiwa.uTime, currentSimTime);
      gl.uniform1f(UNaiwa.uLaughTime, state.laughTime);
      gl.uniform1f(UNaiwa.uIsLaughing, state.isLaughing ? 1.0 : 0.0);
      gl.uniform1f(UNaiwa.uAudioEnergy, state.audioEnergy);
      gl.uniform1f(UNaiwa.uModeFrom, state.modeFrom);
      gl.uniform1f(UNaiwa.uModeTo, state.modeTo);
      gl.uniform1f(UNaiwa.uMorph, state.morph);
      gl.uniform1f(UNaiwa.uSizeMult, state.sizeMult);
      gl.uniform4fv(UNaiwa.uRipples, rippleBuf);
      gl.uniform1f(UNaiwa.uLightTheme, lightF);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, state.count);

      // 4. Render Floating 3D Golden Sky Halo Rings (translucent additive glow, depth-tested!)
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      gl.useProgram(ringProg);
      gl.uniformMatrix4fv(URing.uViewProj, false, viewProj);
      gl.uniform1f(URing.uTime, currentSimTime);
      gl.uniform1f(URing.uAudioEnergy, state.audioEnergy);
      gl.uniform1f(URing.uLightTheme, lightF);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 96 * 6, 5);
      gl.depthMask(true);

      requestAnimationFrame(frame);
    }

    requestAnimationFrame(frame);
  }

  boot().catch(err => console.error("WebGL2 3D boot failed:", err));
})();
</script>
</body>
</html>
"""

    html = (
        html.replace("__ATLAS_B64__", atlas_b64)
            .replace("__MOSAIC_B64__", mosaic_b64)
            .replace("__AUDIO_B64__", audio_b64)
    )
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[3D HTML BUILT] {OUT_HTML} ({os.path.getsize(OUT_HTML)/1024:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
