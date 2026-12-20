"""
Master 44.00s (48 kHz Stereo WAV) Artistic Documentary + Commercial Finale Soundtrack.
Inspired by the lyrical, emotional piano-and-strings documentary aesthetic of BV1VxmdzSE6E,
seamlessly evolving into the infectious authentic Naiwa belly-laugh finale!

Timeline (24 fps, 1056 frames = 44.00s):
  Act 1 ( 0.00– 5.50s, f=  0..131): Tactile typing clicks + delicate solo felt-piano motif (D Major)
  Act 2 ( 5.50–10.50s, f=132..251): Warm cello/string swells + arpeggiated piano + subtle HUD pulse
  Act 3 (10.50–16.00s, f=252..383): Museum gallery chords + 3 crisp specimen lock-in chimes
  Act 4 (16.00–22.00s, f=384..527): Rising crystalline golden laser materialize shimmer + radiant reveal bloom
  Act 5A(22.00–25.25s, f=528..605): Suspended delicate piano breath + playful marimba anticipation + inhale!
  Act 5B-7 (25.25–40.00s, f=606..959): Authentic reference Naiwa belly-laugh audio synced at 25.25s,
                                        lifted by a soaring, sunlit joyful piano-strings-groove finale!
  Act 8 (40.00–44.00s, f=960..1055): Warm poetic felt-piano Dmaj9 resolution fading gently to silence.
"""

import os
import math
import wave
import numpy as np

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REF_WAV = r"C:\Users\dell\.gemini\antigravity\brain\5c03a03b-a816-4869-b3bc-c712e6fd4bcc\scratch\ref\ref_audio.wav"
OUT_WAV = os.path.join(THIS_DIR, "out", "audio", "artfilm_master.wav")

SR = 48000
DUR = 44.00
N = int(SR * DUR)


def _add_felt_piano(bl, br, t0, dur, freq, amp=0.14, pan=0.0, decay=1.8):
    """Warm, intimate soft-hammer felt piano tone (subtle 2nd/3rd harmonics + soft attack)."""
    i0 = int(t0 * SR)
    n = int(dur * SR)
    if i0 >= N or n <= 4:
        return
    i1 = min(N, i0 + n)
    n = i1 - i0
    t = np.arange(n, dtype=np.float64) / SR
    # Soft felt hammer thump + warm slightly detuned string pair
    sig = (
        1.00 * np.sin(2.0 * np.pi * freq * t)
        + 0.34 * np.sin(2.0 * np.pi * freq * 2.001 * t) * np.exp(-t * 2.2)
        + 0.12 * np.sin(2.0 * np.pi * freq * 3.002 * t) * np.exp(-t * 4.5)
        + 0.04 * np.sin(2.0 * np.pi * freq * 4.005 * t) * np.exp(-t * 8.0)
    )
    env = (1.0 - np.exp(-t * 95.0)) * np.exp(-t * decay)
    # Gentle release at end
    rel = min(n, int(0.06 * SR))
    env[-rel:] *= np.linspace(1.0, 0.0, rel)
    sig *= env * amp
    bl[i0:i1] += sig * math.sqrt(0.5 * (1.0 - pan))
    br[i0:i1] += sig * math.sqrt(0.5 * (1.0 + pan))


def _add_string_pad(bl, br, t0, dur, freqs, amp=0.065):
    """Lush cinematic warm string ensemble swell."""
    i0 = int(t0 * SR)
    n = int(dur * SR)
    if i0 >= N or n <= 4:
        return
    i1 = min(N, i0 + n)
    n = i1 - i0
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-6, t[-1])
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 1.15
    sl = np.zeros(n, dtype=np.float64)
    sr_b = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        vib = 1.0 + 0.0022 * np.sin(2.0 * np.pi * (4.6 + 0.3 * idx) * t)
        ph_l = 2.0 * np.pi * np.cumsum(f * 0.9985 * vib) / SR
        ph_r = 2.0 * np.pi * np.cumsum(f * 1.0015 * vib) / SR
        sl += (0.72 * np.sin(ph_l) + 0.22 * np.sin(2.0 * ph_l) + 0.08 * np.sin(3.0 * ph_l))
        sr_b += (0.72 * np.sin(ph_r) + 0.22 * np.sin(2.0 * ph_r) + 0.08 * np.sin(3.0 * ph_r))
    scale = (amp / max(1, len(freqs))) * env
    bl[i0:i1] += sl * scale
    br[i0:i1] += sr_b * scale


def _add_keystroke(bl, br, t0, amp=0.055, pitch=1.0, rng=None):
    """Delicate tactile Apple-style UI mechanical keystroke click."""
    if rng is None:
        rng = np.random.default_rng(1)
    i0 = int(t0 * SR)
    n = int(0.024 * SR)
    if i0 >= N:
        return
    i1 = min(N, i0 + n)
    n = i1 - i0
    t = np.arange(n, dtype=np.float64) / SR
    click = (
        0.65 * np.sin(2.0 * np.pi * (1450.0 * pitch) * t) * np.exp(-t * 280.0)
        + 0.45 * rng.standard_normal(n) * np.exp(-t * 360.0)
    ) * amp
    bl[i0:i1] += click
    br[i0:i1] += click


def _add_kick(bl, br, t0, amp=0.22):
    i0 = int(t0 * SR)
    n = int(0.18 * SR)
    if i0 >= N:
        return
    i1 = min(N, i0 + n)
    n = i1 - i0
    t = np.arange(n, dtype=np.float64) / SR
    f = 46.0 + 108.0 * np.exp(-t * 28.0)
    sig = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 16.0) * amp
    bl[i0:i1] += sig
    br[i0:i1] += sig


def _add_whoosh(bl, br, t_center, dur=0.45, amp=0.11, rng=None):
    if rng is None:
        rng = np.random.default_rng(7)
    i0 = max(0, int((t_center - dur * 0.5) * SR))
    i1 = min(N, int((t_center + dur * 0.5) * SR))
    n = i1 - i0
    if n <= 8:
        return
    u = np.linspace(0.0, 1.0, n)
    env = np.sin(np.pi * u) ** 2.0
    noise = rng.standard_normal(n)
    k = np.hanning(25)
    k /= k.sum()
    smooth = np.convolve(noise, k, mode='same')
    tone = 0.25 * np.sin(2.0 * np.pi * np.cumsum(220.0 + 620.0 * u) / SR)
    sig = (smooth * 0.85 + tone * 0.30) * env * amp
    pan = np.linspace(-0.35, 0.35, n)
    bl[i0:i1] += sig * np.sqrt(0.5 * (1.0 - pan))
    br[i0:i1] += sig * np.sqrt(0.5 * (1.0 + pan))


def load_ref_laugh(start_sec=4.72, dur_sec=14.40):
    if not os.path.exists(REF_WAV):
        return np.zeros(int(dur_sec * SR)), np.zeros(int(dur_sec * SR))
    with wave.open(REF_WAV, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    data = raw.reshape(-1, ch)
    l_ch = data[:, 0]
    r_ch = data[:, 1] if ch > 1 else data[:, 0]
    s0 = int(start_sec * sr)
    s1 = min(len(l_ch), s0 + int(dur_sec * sr))
    sl, sr_c = l_ch[s0:s1].copy(), r_ch[s0:s1].copy()
    fi, fo = min(len(sl), int(0.08 * sr)), min(len(sl), int(1.10 * sr))
    sl[:fi] *= np.linspace(0.0, 1.0, fi)
    sr_c[:fi] *= np.linspace(0.0, 1.0, fi)
    sl[-fo:] *= np.linspace(1.0, 0.0, fo)
    sr_c[-fo:] *= np.linspace(1.0, 0.0, fo)
    pk = max(np.max(np.abs(sl)), np.max(np.abs(sr_c)), 1e-6)
    return (sl / pk) * 0.80, (sr_c / pk) * 0.80


def main():
    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    rng = np.random.default_rng(20261220)

    mus_l = np.zeros(N, dtype=np.float64)
    mus_r = np.zeros(N, dtype=np.float64)
    sfx_l = np.zeros(N, dtype=np.float64)
    sfx_r = np.zeros(N, dtype=np.float64)
    vox_l = np.zeros(N, dtype=np.float64)
    vox_r = np.zeros(N, dtype=np.float64)

    # --- 1. ACT 1 (0.00–5.50s): Tactile Typing Clicks + Intimate Solo Felt-Piano Motif (D Major!) ---
    for k in range(36):
        tk = 0.45 + k * 0.11 + rng.uniform(-0.015, 0.015)
        if tk < 4.75:
            _add_keystroke(sfx_l, sfx_r, tk, amp=0.042, pitch=rng.uniform(0.90, 1.12), rng=rng)
    # Soft enter-key chime at t=4.95s
    _add_felt_piano(sfx_l, sfx_r, 4.95, 1.2, 880.0, amp=0.075, pan=0.0, decay=3.2)

    # Lyrical Felt Piano Arpeggio Motif (Dmaj9 -> Bm9 -> Gmaj7 -> A6 — emotional cinema documentary vibe!)
    piano_act1 = [
        (0.40, 293.66, -0.15), (0.95, 440.00, 0.10), (1.50, 554.37, 0.25), (2.05, 659.25, -0.10),
        (2.80, 246.94, -0.20), (3.35, 369.99, 0.15), (3.90, 440.00, -0.05), (4.45, 587.33, 0.20),
    ]
    for pt, pf, pp in piano_act1:
        _add_felt_piano(mus_l, mus_r, pt, 2.2, pf, amp=0.115, pan=pp, decay=1.45)

    # --- 2. ACTS 2–4 (5.50–22.00s): Lush Documentary Strings + Poetic Piano + Materialize Shimmer ---
    _add_whoosh(sfx_l, sfx_r, 5.50, dur=0.50, amp=0.11, rng=rng)
    _add_whoosh(sfx_l, sfx_r, 10.50, dur=0.45, amp=0.10, rng=rng)
    _add_whoosh(sfx_l, sfx_r, 16.00, dur=0.50, amp=0.12, rng=rng)

    # String chord swells across Acts 2, 3, 4 (Dmaj7 -> Bm7 -> Gmaj7 -> A7sus4 -> Dmaj9!)
    _add_string_pad(mus_l, mus_r,  5.50, 5.20, [146.83, 220.00, 293.66, 369.99, 554.37], amp=0.16)
    _add_string_pad(mus_l, mus_r, 10.50, 5.60, [123.47, 185.00, 246.94, 329.63, 440.00], amp=0.18)
    _add_string_pad(mus_l, mus_r, 16.00, 6.00, [196.00, 246.94, 293.66, 369.99, 440.00], amp=0.20)

    # Flowing arpeggiated piano across Acts 2-4
    arp_bars = [
        ( 5.60, [293.66, 369.99, 440.00, 554.37, 587.33, 440.00, 369.99, 554.37]),
        ( 8.10, [246.94, 329.63, 369.99, 440.00, 587.33, 440.00, 369.99, 329.63]),
        (10.60, [196.00, 293.66, 369.99, 440.00, 587.33, 493.88, 369.99, 440.00]),
        (13.10, [220.00, 293.66, 369.99, 440.00, 659.25, 554.37, 440.00, 369.99]),
        (16.10, [293.66, 369.99, 440.00, 587.33, 659.25, 739.99, 587.33, 440.00]),
        (18.60, [196.00, 293.66, 369.99, 493.88, 587.33, 739.99, 880.00, 659.25]),
    ]
    for t_bar, notes in arp_bars:
        for ni, nf in enumerate(notes):
            _add_felt_piano(mus_l, mus_r, t_bar + ni * 0.31, 1.4, nf, amp=0.095, pan=-0.25 + 0.07 * ni, decay=1.8)

    # Act 3: Three delicate museum specimen lock-in chimes (MODEL/001, RIG/002, FACE/003)!
    for ct, cf, cp in ((10.95, 739.99, -0.35), (11.35, 880.00, 0.0), (11.75, 1174.66, 0.35)):
        _add_felt_piano(sfx_l, sfx_r, ct, 1.0, cf, amp=0.065, pan=cp, decay=3.5)

    # Act 4 (16.6s -> 20.8s): Rising golden laser materialize shimmer + sparkle hit at 20.8s!
    s0, s1 = int(16.60 * SR), int(20.80 * SR)
    ts = np.linspace(0.0, 1.0, s1 - s0)
    f_sw = 293.66 + 1180.0 * (ts ** 1.5)
    ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
    shim = (0.55 * np.sin(ph) + 0.28 * np.sin(ph * 1.501) + 0.15 * np.sin(ph * 2.004)) * (np.sin(np.pi * ts) ** 0.85) * 0.095
    sfx_l[s0:s1] += shim * (0.85 + 0.15 * np.sin(2.0 * np.pi * 5.0 * ts))
    sfx_r[s0:s1] += shim * (0.85 - 0.15 * np.sin(2.0 * np.pi * 5.0 * ts))
    for freq, pan in ((587.33, -0.3), (739.99, 0.0), (880.00, 0.3), (1174.66, 0.0)):
        _add_felt_piano(sfx_l, sfx_r, 20.80, 1.5, freq, amp=0.075, pan=pan, decay=2.4)

    # --- 3. ACT 5A (22.00–25.25s): Radiant Sunlit Opening -> Playful Anticipation -> Comic Inhale! ---
    _add_whoosh(sfx_l, sfx_r, 22.00, dur=0.45, amp=0.12, rng=rng)
    # Bright suspended Dmaj9 opening chord, then playful pizzicato buildup plucks
    for freq, pan in ((293.66, -0.25), (440.00, 0.0), (554.37, 0.25), (659.25, -0.1)):
        _add_felt_piano(mus_l, mus_r, 22.08, 2.2, freq, amp=0.09, pan=pan, decay=1.4)
    for pt, pf in ((23.30, 440.0), (23.60, 493.88), (23.90, 587.33), (24.20, 659.25), (24.48, 739.99)):
        _add_felt_piano(mus_l, mus_r, pt, 0.30, pf, amp=0.13, pan=0.0, decay=9.0)
    # Comic inhale swell (24.65s -> 25.18s) + punchy burst drop at 25.25s!
    in0, in1 = int(24.65 * SR), int(25.18 * SR)
    tin = np.linspace(0.0, 1.0, in1 - in0)
    sig_in = np.sin(2.0 * np.pi * np.cumsum(380.0 + 740.0 * (tin ** 1.8)) / SR) * (tin ** 1.2) * (1.0 - tin ** 8) * 0.12
    sfx_l[in0:in1] += sig_in
    sfx_r[in0:in1] += sig_in
    _add_kick(sfx_l, sfx_r, 25.25, amp=0.38)

    # --- 4. ACTS 5B–7 (25.25–40.00s): Authentic Viral Naiwa Belly-Laugh + Soaring Joyful Orchestra-Pop! ---
    ll, lr = load_ref_laugh(start_sec=4.72, dur_sec=14.40)
    v0 = int(25.25 * SR)
    v1 = min(N, v0 + len(ll))
    vox_l[v0:v1] = ll[:v1 - v0]
    vox_r[v0:v1] = lr[:v1 - v0]

    # Joyful uplifting D Major / Bm / G / A groove & warm strings underneath!
    beat = 0.50  # 120 BPM
    chords_fin = [
        (146.83, [293.66, 369.99, 440.00, 554.37]),  # Dmaj7
        (123.47, [246.94, 293.66, 369.99, 440.00]),  # Bm7
        ( 98.00, [196.00, 246.94, 293.66, 369.99]),  # Gmaj7
        (110.00, [220.00, 277.18, 329.63, 440.00]),  # A6
    ]
    tg = 25.25
    st = 0
    while tg < 39.80:
        b_i = (st // 4) % 4
        b_in = st % 4
        bf, cfs = chords_fin[b_i]
        # Gentle buoyant groove (calms down on Act 7 poetic callback t >= 36.0s!)
        calm = 1.0 if tg < 36.0 else 0.35
        if calm > 0.5:
            _add_kick(mus_l, mus_r, tg, amp=0.18)
        _add_felt_piano(mus_l, mus_r, tg, 0.55, bf, amp=0.12 * calm, pan=0.0, decay=4.5)
        if b_in == 0:
            _add_string_pad(mus_l, mus_r, tg, 2.05, cfs, amp=0.16)
            for ci, cf in enumerate(cfs):
                _add_felt_piano(mus_l, mus_r, tg, 0.9, cf * 2.0, amp=0.055, pan=-0.3 + 0.2 * ci, decay=2.4)
        elif b_in == 2:
            for ci, cf in enumerate(cfs):
                _add_felt_piano(mus_l, mus_r, tg + 0.25, 0.55, cf * 2.0, amp=0.045 * calm, pan=0.3 - 0.2 * ci, decay=3.5)
        tg += beat
        st += 1

    # Subtle cut whooshes at Act 6A (31.0s), Act 6B (33.5s), Act 7 (36.0s), Act 8 (40.0s)
    for ct in (31.00, 33.50, 36.00, 40.00):
        _add_whoosh(sfx_l, sfx_r, ct, dur=0.38, amp=0.09, rng=rng)

    # --- 5. ACT 8 (40.00–44.00s): Poetic Obsidian-Gold End-Card Dmaj9 Felt-Piano Resolution! ---
    _add_string_pad(mus_l, mus_r, 40.00, 3.80, [146.83, 220.00, 293.66, 369.99, 554.37], amp=0.14)
    end_notes = [
        (40.10, 293.66, -0.30), (40.28, 440.00, -0.15), (40.46, 554.37, 0.00),
        (40.64, 659.25,  0.15), (40.84, 739.99,  0.30), (41.08, 1174.66, 0.00),
    ]
    for et, ef, ep in end_notes:
        _add_felt_piano(mus_l, mus_r, et, 3.2, ef, amp=0.085, pan=ep, decay=1.15)

    # Smooth sidechain ducking of music under authentic viral laugh peaks!
    v_abs = np.maximum(np.abs(vox_l), np.abs(vox_r))
    win = int(0.085 * SR)
    v_env = np.convolve(v_abs, np.ones(win) / win, mode='same')
    duck = 1.0 - 0.42 * np.clip(v_env * 3.0, 0.0, 1.0)

    mix_l = mus_l * duck + sfx_l + vox_l * 0.90
    mix_r = mus_r * duck + sfx_r + vox_r * 0.90

    # Clean final fadeout (last 0.7s) + warm broadcast soft-limiter
    fo = int(0.70 * SR)
    mix_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    mix_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    pk = max(np.max(np.abs(mix_l)), np.max(np.abs(mix_r)), 1e-6)
    mix_l = np.tanh((mix_l / pk) * 1.15) * 0.88
    mix_r = np.tanh((mix_r / pk) * 1.15) * 0.88

    pcm = np.clip(np.stack([mix_l, mix_r], axis=1) * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    print(f"[ARTFILM AUDIO] Mastered 44.00s cinematic score -> {OUT_WAV} ({os.path.getsize(OUT_WAV)/1e6:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
