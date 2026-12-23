"""
Sakuga Fight Animation Renderer: The Silent Void vs. The Umbral Witch
Renders a 1280x720 30fps MP4 with synthesized 132 BPM soundtrack & synced SFX.
"""

import math
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_VIDEO = BASE_DIR / "silent_void_vs_umbral_witch.mp4"
TEMP_AUDIO = BASE_DIR / "fight_audio.wav"

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION = 27.0
TOTAL_FRAMES = int(FPS * DURATION)
SAMPLE_RATE = 44100


# ---------------------------------------------------------------------------
# Easing & math helpers
# ---------------------------------------------------------------------------
def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t ** 3


def ease_in_out_quint(t: float) -> float:
    t = clamp01(t)
    return 16 * t ** 5 if t < 0.5 else 1 - (-2 * t + 2) ** 5 / 2


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t == 1.0 else 1.0 - 2.0 ** (-10.0 * t)


def spring_shake(dt: float, freq: float = 34.0, decay: float = 9.0, amp: float = 18.0, seed: int = 0) -> tuple[float, float]:
    if dt < 0 or dt > 1.2:
        return 0.0, 0.0
    env = amp * math.exp(-decay * dt)
    dx = env * math.sin(dt * freq + seed * 1.7) * math.cos(dt * freq * 0.43)
    dy = env * math.cos(dt * freq * 1.17 + seed * 2.3)
    return dx, dy


# ---------------------------------------------------------------------------
# Audio Synthesis (132 BPM dark electronic-orchestral + synced fight SFX)
# ---------------------------------------------------------------------------
def add_wave(buf: np.ndarray, start_s: float, sig: np.ndarray, pan: float = 0.0) -> None:
    idx = int(start_s * SAMPLE_RATE)
    if idx >= len(buf) or idx + len(sig) <= 0:
        return
    src_start = max(0, -idx)
    dst_start = max(0, idx)
    length = min(len(sig) - src_start, len(buf) - dst_start)
    if length <= 0:
        return
    l_gain = math.cos((pan + 1.0) * math.pi / 4.0)
    r_gain = math.sin((pan + 1.0) * math.pi / 4.0)
    chunk = sig[src_start : src_start + length]
    buf[dst_start : dst_start + length, 0] += chunk * l_gain
    buf[dst_start : dst_start + length, 1] += chunk * r_gain


def synth_kick(dur: float = 0.28, punch: float = 1.0) -> np.ndarray:
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    freq = 44.0 + 130.0 * np.exp(-t * 36.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    env = np.exp(-t * 11.0)
    click = np.exp(-t * 180.0) * 0.45
    return np.tanh((np.sin(phase) * env + click) * 1.8 * punch) * 0.55


def synth_snare(dur: float = 0.22) -> np.ndarray:
    rng = np.random.default_rng(7)
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    noise = rng.standard_normal(len(t))
    # simple high-pass flavor via diff
    hp = np.concatenate([[0.0], np.diff(noise)])
    body = np.sin(2.0 * np.pi * (185.0 * np.exp(-t * 18.0)) * t) * np.exp(-t * 22.0)
    return (hp * np.exp(-t * 16.0) * 0.35 + body * 0.45) * 0.55


def synth_whoosh(dur: float = 0.35, pitch_up: bool = True, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    noise = rng.standard_normal(len(t))
    # moving resonant bandpass via AM/FM carrier
    f0 = 260.0 if pitch_up else 950.0
    f1 = 1400.0 if pitch_up else 220.0
    freq = np.linspace(f0, f1, len(t))
    carrier = np.sin(2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
    env = np.sin(np.pi * (t / dur)) ** 1.4
    # lowpass smoothing of noise
    kernel = np.ones(18) / 18.0
    smooth_n = np.convolve(noise, kernel, mode="same")
    return (smooth_n * carrier * 1.9 + smooth_n * 0.35) * env * 0.55


def synth_clang(dur: float = 0.85, base_f: float = 820.0) -> np.ndarray:
    rng = np.random.default_rng(42)
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    ratios = [1.0, 1.47, 2.09, 2.86, 3.74, 5.12]
    sig = np.zeros_like(t)
    for i, r in enumerate(ratios):
        f = base_f * r
        mod = 140.0 * np.sin(2.0 * np.pi * (f * 0.37) * t) * np.exp(-t * 14.0)
        sig += np.sin(2.0 * np.pi * f * t + mod) * np.exp(-t * (4.5 + i * 2.2)) / (1.0 + i * 0.45)
    burst = rng.standard_normal(len(t)) * np.exp(-t * 65.0) * 0.55
    return np.tanh((sig * 0.45 + burst) * 1.6) * 0.65


def synth_bass_drop(dur: float = 1.4, f_start: float = 110.0, f_end: float = 34.0) -> np.ndarray:
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    freq = f_end + (f_start - f_end) * np.exp(-t * 5.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    env = np.exp(-t * 2.1) * (1.0 - np.exp(-t * 180.0))
    return np.tanh(np.sin(phase) * 2.1) * env * 0.72


def synth_shatter(dur: float = 0.75) -> np.ndarray:
    rng = np.random.default_rng(99)
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    sig = np.zeros_like(t)
    for i in range(14):
        delay = i * 0.028
        f = rng.uniform(1800, 5600)
        mask = t >= delay
        dt = np.maximum(0.0, t - delay)
        sig[mask] += np.sin(2.0 * np.pi * f * dt[mask]) * np.exp(-dt[mask] * 18.0) * 0.16
    noise = rng.standard_normal(len(t)) * np.exp(-t * 24.0) * 0.35
    return (sig + noise) * 0.6


def generate_audio(out_wav: Path) -> None:
    total_samples = int(SAMPLE_RATE * DURATION)
    buf = np.zeros((total_samples, 2), dtype=np.float32)

    # D minor dark synth bass & arp (132 BPM -> beat = 0.4545s)
    beat = 60.0 / 132.0
    # D2=73.42, Bb1=58.27, C2=65.41, A1=55.00
    prog = [73.42, 73.42, 58.27, 65.41, 73.42, 73.42, 55.00, 65.41]
    arp_ratios = [2.0, 2.5, 3.0, 4.0, 3.0, 2.5]

    step = beat / 2.0  # eighth notes
    n_steps = int(DURATION / step)
    for i in range(n_steps):
        t_pos = i * step
        # Sound Erasure silence gap before Final Blitz (21.95s - 22.35s)
        if 21.92 <= t_pos <= 22.36:
            continue
        if t_pos > 25.6:
            continue

        bar_idx = (i // 8) % len(prog)
        root = prog[bar_idx]

        # Driving sub-bass pulse after 4.0s
        if t_pos >= 4.0:
            dur_n = step * 0.92
            tt = np.linspace(0, dur_n, int(SAMPLE_RATE * dur_n), endpoint=False)
            saw = 2.0 * ((tt * root) % 1.0) - 1.0
            sub = np.sin(2.0 * np.pi * root * tt)
            env = np.exp(-tt * 7.5) * (1.0 - np.exp(-tt * 140.0))
            intensity = 0.28 if t_pos < 13.8 else 0.38
            note = np.tanh((saw * 0.45 + sub * 0.85) * 1.4) * env * intensity
            add_wave(buf, t_pos, note, pan=0.0)

        # Dark high arp
        if 1.0 <= t_pos < 21.92:
            af = root * 2.0 * arp_ratios[i % len(arp_ratios)]
            dur_a = step * 0.78
            tt = np.linspace(0, dur_a, int(SAMPLE_RATE * dur_a), endpoint=False)
            tone = np.sin(2.0 * np.pi * af * tt) + 0.35 * np.sin(2.0 * np.pi * af * 2.0 * tt)
            env = np.exp(-tt * 11.0) * (1.0 - np.exp(-tt * 200.0))
            pan = 0.35 * math.sin(i * 0.7)
            add_wave(buf, t_pos, tone * env * (0.14 if t_pos < 13.8 else 0.20), pan=pan)

        # Kick on beats, Snare on off-beats
        if t_pos >= 4.0 and i % 2 == 0:
            add_wave(buf, t_pos, synth_kick(punch=1.15 if t_pos >= 13.8 else 0.9), pan=0.0)
        if t_pos >= 4.0 and i % 4 == 2:
            add_wave(buf, t_pos, synth_snare(), pan=0.0)
        # Double-time rapid kicks during Act VI-VII climax (13.8 - 21.8)
        if 13.8 <= t_pos <= 21.8 and i % 2 == 1:
            add_wave(buf, t_pos, synth_kick(dur=0.18, punch=0.65) * 0.65, pan=0.0)

    # Atmospheric opening pad (0s - 4.2s) & outro decay (25.0s - 27.0s)
    t_pad = np.linspace(0, 4.4, int(SAMPLE_RATE * 4.4), endpoint=False)
    pad = (
        np.sin(2 * np.pi * 73.42 * t_pad)
        + 0.6 * np.sin(2 * np.pi * 110.0 * t_pad)
        + 0.4 * np.sin(2 * np.pi * 146.83 * t_pad)
    ) * np.sin(np.pi * t_pad / 4.4) * 0.16
    add_wave(buf, 0.0, pad, pan=0.0)

    # Synced Fight Choreography SFX!
    sfx_events = [
        (0.20, synth_whoosh(0.85, pitch_up=True, seed=2) * 0.6, -0.2),      # Cathedral pan
        (2.20, synth_whoosh(0.28, pitch_up=True, seed=3), -0.4),            # Void close-up
        (2.90, synth_whoosh(0.28, pitch_up=False, seed=4), 0.4),            # Witch eye flare
        (4.15, synth_bass_drop(0.9, 130.0, 38.0), 0.0),                     # Void Step launch
        (4.20, synth_whoosh(0.45, pitch_up=True, seed=5) * 1.15, -0.2),     # Supersonic dash
        (6.15, synth_bass_drop(1.2, 160.0, 32.0), 0.0),                     # Null Domain pulse
        (6.18, synth_clang(0.65, 640.0) * 0.7, 0.0),
        (7.50, synth_whoosh(0.55, pitch_up=False, seed=6), 0.0),            # Top-down crater spin
        (10.50, synth_bass_drop(1.0, 95.0, 40.0), 0.35),                    # Umbral Witch spell
        (10.60, synth_shatter(0.5) * 0.55, 0.35),                           # Purple lightning
        (13.80, synth_whoosh(0.32, pitch_up=True, seed=8) * 1.2, -0.5),     # Blitz exchange
        (14.50, synth_whoosh(0.32, pitch_up=False, seed=9) * 1.2, 0.5),
        (15.20, synth_clang(0.9, 980.0), 0.0),                              # Mid-air clash!
        (15.20, synth_bass_drop(1.1, 150.0, 34.0), 0.0),
        (17.80, synth_clang(0.75, 1180.0), -0.3),                           # Spatial Sever slash 1
        (18.55, synth_clang(0.75, 1320.0), 0.3),                            # Spatial Sever slash 2
        (19.30, synth_shatter(0.95) * 1.15, 0.0),                           # Space shatter 3!
        (19.30, synth_bass_drop(1.3, 140.0, 30.0), 0.0),
        # 21.92 - 22.36 is Sound Erasure silence!
        (22.36, synth_clang(1.3, 1050.0) * 1.25, 0.0),                      # FINAL BLITZ CROSS-SLASH!
        (22.36, synth_bass_drop(1.9, 175.0, 28.0) * 1.2, 0.0),
        (22.42, synth_shatter(1.0) * 1.1, 0.0),
        (24.00, synth_whoosh(1.2, pitch_up=False, seed=15) * 0.7, 0.0),     # Aftermath wind
    ]
    for ts, wave_arr, pan in sfx_events:
        add_wave(buf, ts, wave_arr, pan=pan)

    # Soft limiter & WAV export
    buf = np.tanh(buf * 0.92)
    pcm = np.clip(buf * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Sakuga Image & VFX Compositing Helpers
# ---------------------------------------------------------------------------
def load_scene(name: str) -> Image.Image:
    return Image.open(ASSETS_DIR / name).convert("RGB")


def transform_camera(
    img: Image.Image,
    zoom: float = 1.0,
    cx_norm: float = 0.5,
    cy_norm: float = 0.5,
    dx: float = 0.0,
    dy: float = 0.0,
    angle_deg: float = 0.0,
    warp_phase: float = 0.0,
    warp_amp: float = 0.0,
) -> np.ndarray:
    """Affine camera transform (zoom, focus point, shake, tilt) + optional living wind ripple."""
    sw, sh = img.size
    # Map output pixel (x, y) -> source pixel (sx, sy)
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    # Fit output 1280x720 into source aspect cleanly
    base_scale = min(sw / WIDTH, sh / HEIGHT)
    inv_scale = base_scale / max(zoom, 0.2)

    # Center in source image
    src_cx = sw * cx_norm - dx * inv_scale
    src_cy = sh * cy_norm - dy * inv_scale
    dst_cx = WIDTH * 0.5
    dst_cy = HEIGHT * 0.5

    a = inv_scale * cos_a
    b = inv_scale * sin_a
    c = src_cx - a * dst_cx - b * dst_cy
    d = -inv_scale * sin_a
    e = inv_scale * cos_a
    f = src_cy - d * dst_cx - e * dst_cy

    out = img.transform(
        (WIDTH, HEIGHT),
        Image.Transform.AFFINE,
        (a, b, c, d, e, f),
        resample=Image.Resampling.BILINEAR,
    )
    arr = np.array(out, dtype=np.uint8, copy=True)

    if warp_amp > 0.05:
        # Subtle multi-frequency horizontal wave displacement simulating cloth/hair wind flow
        ys = np.arange(HEIGHT, dtype=np.float32)
        shifts = (
            np.sin(ys * 0.025 + warp_phase) * 0.65
            + np.sin(ys * 0.06 - warp_phase * 1.6) * 0.35
        ) * warp_amp
        xs = np.arange(WIDTH, dtype=np.float32)[None, :] + shifts[:, None]
        xs_i = np.clip(np.round(xs).astype(np.int32), 0, WIDTH - 1)
        rows = np.arange(HEIGHT, dtype=np.int32)[:, None]
        arr = arr[rows, xs_i]

    return arr


def apply_radial_zoom_blur(arr: np.ndarray, strength: float, fx: float = 0.5, fy: float = 0.5) -> np.ndarray:
    """Fast vectorized radial zoom blur centered on (fx, fy)."""
    if strength <= 0.01:
        return arr
    base = Image.fromarray(arr)
    acc = arr.astype(np.float32)
    steps = 4
    for i in range(1, steps + 1):
        s = 1.0 + strength * (i / steps)
        # crop & resize around (fx, fy)
        cw = int(WIDTH / s)
        ch = int(HEIGHT / s)
        x0 = int(clamp01(fx) * (WIDTH - cw))
        y0 = int(clamp01(fy) * (HEIGHT - ch))
        cropped = base.crop((x0, y0, x0 + cw, y0 + ch)).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
        acc += np.asarray(cropped, dtype=np.float32)
    return np.clip(acc / (steps + 1), 0, 255).astype(np.uint8)


def apply_chromatic_aberration(arr: np.ndarray, shift_px: int) -> np.ndarray:
    if shift_px <= 0:
        return arr
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]   # Red shifted right
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]   # Blue shifted left
    return out


def make_impact_frame(arr: np.ndarray, tint: tuple[int, int, int] = (255, 35, 55), invert: bool = False) -> np.ndarray:
    """Authentic sakuga high-contrast 2-tone impact frame."""
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])
    mask = lum > 112.0
    if invert:
        mask = ~mask
    out = np.zeros_like(arr)
    out[mask] = tint
    # Subtle dark silhouette on low-lum areas
    out[~mask] = (8, 4, 12)
    return out


def add_overlay(base_arr: np.ndarray, overlay: Image.Image, mode: str = "screen") -> np.ndarray:
    if mode == "alpha":
        comp = Image.alpha_composite(Image.fromarray(base_arr).convert("RGBA"), overlay)
        return np.array(comp.convert("RGB"), dtype=np.uint8, copy=True)
    # additive / screen blend in numpy for speed
    ov = np.asarray(overlay.convert("RGBA"), dtype=np.float32)
    alpha = ov[:, :, 3:4] / 255.0
    rgb = ov[:, :, :3] * alpha
    if mode == "add":
        res = base_arr.astype(np.float32) + rgb
        return np.clip(res, 0, 255).astype(np.uint8)
    # screen
    b = base_arr.astype(np.float32) / 255.0
    o = rgb / 255.0
    res = 1.0 - (1.0 - b) * (1.0 - o)
    return np.clip(res * 255.0, 0, 255).astype(np.uint8)


def draw_speed_lines(draw: ImageDraw.ImageDraw, cx: float, cy: float, t: float, color=(255, 235, 240, 175), count: int = 56, inner_r: float = 210.0) -> None:
    rng = np.random.default_rng(int(t * 24) + 101)
    for i in range(count):
        ang = (i / count) * 2.0 * math.pi + rng.uniform(-0.04, 0.04)
        r0 = inner_r + rng.uniform(0, 160)
        r1 = r0 + rng.uniform(190, 520)
        w = int(rng.choice([1, 2, 2, 3, 4]))
        x0 = cx + math.cos(ang) * r0
        y0 = cy + math.sin(ang) * r0
        x1 = cx + math.cos(ang) * r1
        y1 = cy + math.sin(ang) * r1
        draw.line([(x0, y0), (x1, y1)], fill=color, width=w)


def draw_lightning(draw: ImageDraw.ImageDraw, p0: tuple[float, float], p1: tuple[float, float], seed: int, color_outer, color_core=(255, 255, 255, 255), jag: float = 34.0, width: int = 4) -> None:
    rng = np.random.default_rng(seed)
    pts = [p0, p1]
    disp = jag
    for _ in range(4):
        new_pts = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            mx = (a[0] + b[0]) * 0.5
            my = (a[1] + b[1]) * 0.5
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            length = math.hypot(dx, dy) + 1e-5
            nx, ny = -dy / length, dx / length
            offset = rng.uniform(-disp, disp)
            new_pts.append((mx + nx * offset, my + ny * offset))
            new_pts.append(b)
        pts = new_pts
        disp *= 0.52
    draw.line(pts, fill=color_outer, width=width * 2 + 2)
    draw.line(pts, fill=color_core, width=max(1, width // 2 + 1))


def draw_slash_arc(
    overlay: Image.Image,
    p0: tuple[float, float],
    p1: tuple[float, float],
    bend: float,
    progress: float,
    glow_color=(255, 45, 70, 230),
    core_color=(255, 248, 250, 255),
    thickness: int = 18,
) -> None:
    """Draws a dramatic anime tapered katana slash arc along a quadratic curve."""
    draw = ImageDraw.Draw(overlay)
    mx = (p0[0] + p1[0]) * 0.5
    my = (p0[1] + p1[1]) * 0.5
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) + 1e-5
    ctrl = (mx - dy / L * bend, my + dx / L * bend)

    steps = 36
    t_end = clamp01(progress)
    t_start = clamp01(progress - 0.55) if progress > 0.55 else 0.0
    if t_end <= t_start:
        return

    pts = []
    for i in range(steps + 1):
        u = lerp(t_start, t_end, i / steps)
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctrl[0] + u ** 2 * p1[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctrl[1] + u ** 2 * p1[1]
        pts.append((x, y))

    for i in range(len(pts) - 1):
        frac = i / max(1, len(pts) - 1)
        taper = math.sin(math.pi * frac) ** 0.65
        w_out = max(2, int(thickness * taper))
        w_in = max(1, int(thickness * 0.42 * taper))
        draw.line([pts[i], pts[i + 1]], fill=glow_color, width=w_out)
        draw.line([pts[i], pts[i + 1]], fill=core_color, width=w_in)


def draw_magic_circle(overlay: Image.Image, cx: float, cy: float, radius: float, rot: float, alpha: int = 200) -> None:
    draw = ImageDraw.Draw(overlay)
    c1 = (195, 105, 255, alpha)
    c2 = (240, 210, 255, min(255, alpha + 40))
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=c1, width=3)
    r2 = radius * 0.84
    draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=c2, width=2)
    # Rotating inscribed hexagram / star
    for k in range(2):
        pts = []
        base_a = rot + k * (math.pi / 3.0)
        for v in range(3):
            a = base_a + v * (2.0 * math.pi / 3.0)
            pts.append((cx + math.cos(a) * r2, cy + math.sin(a) * r2))
        pts.append(pts[0])
        draw.line(pts, fill=c1, width=2)
    # Tick runes
    for i in range(12):
        a = -rot * 1.4 + i * (math.pi / 6.0)
        x0, y0 = cx + math.cos(a) * radius * 0.86, cy + math.sin(a) * radius * 0.86
        x1, y1 = cx + math.cos(a) * radius * 0.98, cy + math.sin(a) * radius * 0.98
        draw.line([(x0, y0), (x1, y1)], fill=c2, width=2)


def draw_particles(overlay: Image.Image, t: float, mode: str = "mixed", count: int = 42) -> None:
    draw = ImageDraw.Draw(overlay)
    for i in range(count):
        seed_x = ((i * 197 + 31) % 1000) / 1000.0
        seed_y = ((i * 313 + 79) % 1000) / 1000.0
        speed = 0.25 + ((i * 53) % 100) / 120.0
        if mode == "rush_right":
            x = ((seed_x + t * speed * 1.8) % 1.15 - 0.05) * WIDTH
            y = seed_y * HEIGHT
            lx, ly = -28 - (i % 4) * 14, (i % 3 - 1) * 2
            col = (255, 70, 90, 210) if i % 2 == 0 else (255, 220, 225, 190)
            draw.line([(x, y), (x + lx, y + ly)], fill=col, width=2)
        elif mode == "witch":
            x = seed_x * WIDTH + math.sin(t * 2.5 + i) * 24
            y = ((seed_y - t * speed * 0.45) % 1.1) * HEIGHT
            r = 2 + (i % 4)
            col = (195, 95, 255, 210) if i % 3 != 0 else (255, 225, 130, 200)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=col)
        else:
            x = (seed_x * WIDTH + t * (40 + (i % 5) * 30) * (1 if i % 2 == 0 else -0.4)) % WIDTH
            y = ((seed_y - t * speed * 0.38) % 1.05) * HEIGHT
            r = 1.8 + (i % 3) * 1.1
            col = (255, 65, 85, 205) if i % 2 == 0 else (185, 100, 255, 195)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=col)


def draw_spatial_crack(overlay: Image.Image, cx: float, cy: float, progress: float, seed: int = 12) -> None:
    """Draws jagged white-crimson 'Spatial Sever' glass fracture lines."""
    draw = ImageDraw.Draw(overlay)
    rng = np.random.default_rng(seed)
    n_rays = 11
    for i in range(n_rays):
        ang = (i / n_rays) * 2.0 * math.pi + rng.uniform(-0.18, 0.18)
        max_len = rng.uniform(240, 620) * ease_out_expo(progress)
        pts = [(cx, cy)]
        cur_r = 0.0
        segs = 5
        for s in range(1, segs + 1):
            cur_r = max_len * (s / segs)
            jitter = rng.uniform(-0.14, 0.14)
            pts.append((cx + math.cos(ang + jitter) * cur_r, cy + math.sin(ang + jitter) * cur_r))
        draw.line(pts, fill=(255, 45, 75, 220), width=6)
        draw.line(pts, fill=(255, 252, 255, 255), width=2)


# ---------------------------------------------------------------------------
# Main Choreography Timeline (0.0s - 27.0s)
# ---------------------------------------------------------------------------
def render_video() -> None:
    scenes = {
        "bg": load_scene("bg_cathedral.jpg"),
        "s1": load_scene("scene1_standoff.jpg"),
        "s2": load_scene("scene2_dash_attack.jpg"),
        "s3": load_scene("scene3_witch_spell.jpg"),
        "s4": load_scene("scene4_clash_impact.jpg"),
        "s5": load_scene("scene5_topdown_crater.jpg"),
        "s6": load_scene("scene6_void_closeup.jpg"),
        "s7": load_scene("scene7_witch_eye_closeup.jpg"),
    }

    # Try loading crisp font for end card
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 44)
        font_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 20)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    print("Generating synced audio...")
    generate_audio(TEMP_AUDIO)

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(TEMP_AUDIO),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(OUTPUT_VIDEO),
    ]

    ffmpeg_log = BASE_DIR / "ffmpeg.log"
    print(f"Rendering {TOTAL_FRAMES} frames at {WIDTH}x{HEIGHT} @ {FPS}fps -> {OUTPUT_VIDEO.name}...", flush=True)
    with open(ffmpeg_log, "wb") as log_f:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_f)

        for frame_idx in range(TOTAL_FRAMES):
            if frame_idx % 150 == 0:
                print(f"  Frame {frame_idx}/{TOTAL_FRAMES}", flush=True)
            t = frame_idx / FPS
            ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            ov_draw = ImageDraw.Draw(ov)

            # ---- ACT I: Cathedral Reveal & Standoff (0.0s - 2.2s) ----
            if t < 1.15:
                u = t / 1.15
                zoom = lerp(1.38, 1.04, ease_out_cubic(u))
                cy = lerp(0.76, 0.44, ease_out_cubic(u))
                arr = transform_camera(scenes["bg"], zoom=zoom, cx_norm=0.5, cy_norm=cy)
                # Expanding Black Eclipse rising over rose window
                er = lerp(24, 96, ease_out_cubic(u))
                ex, ey = WIDTH * 0.5, HEIGHT * lerp(0.45, 0.25, ease_out_cubic(u))
                ov_draw.ellipse([ex - er - 18, ey - er - 18, ex + er + 18, ey + er + 18], fill=(175, 70, 255, 110))
                ov_draw.ellipse([ex - er - 5, ey - er - 5, ex + er + 5, ey + er + 5], fill=(245, 200, 255, 220))
                ov_draw.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(10, 5, 16, 255))
                draw_particles(ov, t, "mixed", 34)
                arr = add_overlay(arr, ov, "alpha")
                if t < 0.35:
                    arr = (arr.astype(np.float32) * (t / 0.35)).astype(np.uint8)

            elif t < 2.20:
                u = (t - 1.15) / 1.05
                cx = lerp(0.41, 0.54, ease_in_out_quint(u))
                zoom = lerp(1.26, 1.04, ease_out_cubic(u))
                arr = transform_camera(scenes["s1"], zoom=zoom, cx_norm=cx, cy_norm=0.52, warp_phase=t * 7.5, warp_amp=2.2)
                draw_magic_circle(ov, WIDTH * (0.72 - (cx - 0.5) * 0.8), HEIGHT * 0.72, 90, rot=t * 1.8, alpha=130)
                draw_lightning(ov_draw, (WIDTH * 0.22, HEIGHT * 0.72), (WIDTH * 0.38, HEIGHT * 0.52), frame_idx, (255, 45, 65, 210), width=2)
                draw_particles(ov, t, "mixed", 38)
                arr = add_overlay(arr, ov, "screen")

            # ---- ACT II: Eye Lock & Tension (2.20s - 4.20s) ----
            elif t < 2.90:
                u = (t - 2.20) / 0.70
                zoom = lerp(1.06, 1.24, ease_out_cubic(u))
                arr = transform_camera(scenes["s6"], zoom=zoom, cx_norm=0.49, cy_norm=0.45, angle_deg=-2.5 + u * 2.5, warp_phase=t * 9.0, warp_amp=1.8)
                draw_particles(ov, t, "rush_right", 28)
                arr = add_overlay(arr, ov, "screen")

            elif t < 3.60:
                u = (t - 2.90) / 0.70
                zoom = lerp(1.08, 1.28, ease_out_cubic(u))
                arr = transform_camera(scenes["s7"], zoom=zoom, cx_norm=0.47, cy_norm=0.42, angle_deg=2.0 - u * 2.0, warp_phase=t * 8.0, warp_amp=2.2)
                # Golden eye flare pulse
                flare_r = 16 + 14 * math.sin(u * math.pi)
                fx, fy = WIDTH * 0.50, HEIGHT * 0.39
                ov_draw.ellipse([fx - flare_r * 2.8, fy - 4, fx + flare_r * 2.8, fy + 4], fill=(255, 215, 130, 175))
                ov_draw.ellipse([fx - flare_r, fy - flare_r, fx + flare_r, fy + flare_r], fill=(220, 120, 255, 120))
                draw_particles(ov, t, "witch", 30)
                arr = add_overlay(arr, ov, "screen")

            elif t < 4.20:
                u = (t - 3.60) / 0.60
                zoom = lerp(1.05, 1.45, ease_in_cubic(u))
                sx, sy = spring_shake(u, amp=6.0, seed=3)
                arr = transform_camera(scenes["s1"], zoom=zoom, cx_norm=lerp(0.45, 0.33, u), cy_norm=0.58, dx=sx, dy=sy, warp_phase=t * 11, warp_amp=3.0)
                if u > 0.85:
                    arr = make_impact_frame(arr, tint=(255, 50, 70), invert=(frame_idx % 2 == 0))
                else:
                    draw_speed_lines(ov_draw, WIDTH * 0.35, HEIGHT * 0.55, t, (255, 80, 95, 150), count=36)
                    arr = add_overlay(arr, ov, "screen")

            # ---- ACT III: "VOID STEP" Supersonic Blitz + NULL DOMAIN (4.20s - 7.50s) ----
            elif t < 6.15:
                u = (t - 4.20) / 1.95
                sx, sy = spring_shake(t - 4.20, amp=22.0, decay=4.5, seed=5)
                zoom = lerp(1.04, 1.38, ease_out_cubic(u))
                arr = transform_camera(
                    scenes["s2"],
                    zoom=zoom,
                    cx_norm=lerp(0.46, 0.55, u),
                    cy_norm=0.47,
                    dx=sx,
                    dy=sy,
                    angle_deg=lerp(-4.0, 2.5, u),
                    warp_phase=t * 15.0,
                    warp_amp=3.6,
                )
                arr = apply_radial_zoom_blur(arr, strength=0.065 * (1.0 - 0.5 * u), fx=0.62, fy=0.44)
                arr = apply_chromatic_aberration(arr, shift_px=int(8 * math.exp(-(t - 4.20) * 3.0)) + 2)
                draw_speed_lines(ov_draw, WIDTH * 0.62, HEIGHT * 0.44, t, (255, 215, 220, 195), count=64, inner_r=170)
                draw_lightning(ov_draw, (WIDTH * 0.14, HEIGHT * 0.56), (WIDTH * 0.46, HEIGHT * 0.38), frame_idx, (255, 40, 65, 230), width=3)
                draw_particles(ov, t, "rush_right", 48)
                arr = add_overlay(arr, ov, "screen")

            elif t < 7.50:
                # NULL DOMAIN activation!
                dt = t - 6.15
                if dt < 0.08:
                    arr = make_impact_frame(transform_camera(scenes["s2"], zoom=1.35), tint=(255, 255, 255), invert=(frame_idx % 2 == 1))
                else:
                    u = dt / 1.35
                    sx, sy = spring_shake(dt, amp=26.0, decay=6.0, seed=9)
                    arr = transform_camera(scenes["s2"], zoom=lerp(1.38, 1.15, ease_out_cubic(u)), cx_norm=0.52, cy_norm=0.48, dx=sx, dy=sy)
                    # Desaturate edges to represent Sound Erasure / Null Domain dome!
                    gray = np.mean(arr, axis=2, keepdims=True)
                    yy, xx = np.ogrid[:HEIGHT, :WIDTH]
                    dist = np.hypot(xx - WIDTH * 0.52, yy - HEIGHT * 0.46)
                    ring_r = ease_out_expo(u) * 860.0
                    dome_mask = np.clip((dist - (ring_r - 120)) / 140.0, 0.0, 1.0)[:, :, None]
                    arr = np.clip(arr * (1.0 - dome_mask * 0.72) + gray * (dome_mask * 0.72), 0, 255).astype(np.uint8)
                    arr = apply_chromatic_aberration(arr, shift_px=int(10 * math.exp(-dt * 4.5)))
                    ov_draw.ellipse([WIDTH * 0.52 - ring_r, HEIGHT * 0.46 - ring_r, WIDTH * 0.52 + ring_r, HEIGHT * 0.46 + ring_r], outline=(255, 240, 245, 240), width=12)
                    ov_draw.ellipse([WIDTH * 0.52 - ring_r * 0.96, HEIGHT * 0.46 - ring_r * 0.96, WIDTH * 0.52 + ring_r * 0.96, HEIGHT * 0.46 + ring_r * 0.96], outline=(255, 40, 70, 200), width=6)
                    arr = add_overlay(arr, ov, "screen")

            # ---- ACT IV: Top-Down Crater Orbital Blitz (7.50s - 10.50s) ----
            elif t < 10.50:
                u = (t - 7.50) / 3.00
                sx, sy = spring_shake(t - 7.50, amp=14.0, decay=4.0, seed=11)
                arr = transform_camera(
                    scenes["s5"],
                    zoom=lerp(1.02, 1.36, ease_in_out_quint(u)),
                    cx_norm=lerp(0.47, 0.56, u),
                    cy_norm=0.50,
                    dx=sx,
                    dy=sy,
                    angle_deg=lerp(-5.0, 7.0, u),
                    warp_phase=t * 10.0,
                    warp_amp=2.0,
                )
                draw_magic_circle(ov, WIDTH * 0.65, HEIGHT * 0.49, 130 * lerp(0.95, 1.15, u), rot=t * 3.0, alpha=170)
                draw_lightning(ov_draw, (WIDTH * 0.25, HEIGHT * 0.64), (WIDTH * 0.56, HEIGHT * 0.50), frame_idx, (255, 45, 70, 225), width=3)
                draw_particles(ov, t, "mixed", 44)
                arr = add_overlay(arr, ov, "screen")

            # ---- ACT V: "UMBRAL ECLIPSE" Counter-Spell (10.50s - 13.80s) ----
            elif t < 13.80:
                dt = t - 10.50
                u = dt / 3.30
                if dt < 0.08:
                    arr = make_impact_frame(transform_camera(scenes["s3"], zoom=1.12), tint=(195, 95, 255), invert=False)
                else:
                    sx, sy = spring_shake(dt, amp=18.0, decay=2.8, seed=17)
                    arr = transform_camera(
                        scenes["s3"],
                        zoom=lerp(1.06, 1.28, ease_out_cubic(u)),
                        cx_norm=lerp(0.47, 0.52, u),
                        cy_norm=0.47,
                        dx=sx,
                        dy=sy,
                        angle_deg=1.8 * math.sin(dt * 3.2),
                        warp_phase=t * 9.5,
                        warp_amp=3.2,
                    )
                    arr = apply_chromatic_aberration(arr, shift_px=int(6 * math.exp(-dt * 2.5)) + 1)
                    draw_magic_circle(ov, WIDTH * 0.63, HEIGHT * 0.31, 145, rot=-t * 2.6, alpha=175)
                    draw_lightning(ov_draw, (WIDTH * 0.63, HEIGHT * 0.31), (WIDTH * 0.16, HEIGHT * 0.12), frame_idx, (190, 80, 255, 230), width=4)
                    draw_lightning(ov_draw, (WIDTH * 0.63, HEIGHT * 0.31), (WIDTH * 0.88, HEIGHT * 0.72), frame_idx + 3, (190, 80, 255, 230), width=4)
                    draw_particles(ov, t, "witch", 48)
                    arr = add_overlay(arr, ov, "screen")

            # ---- ACT VI: High-Speed Aerial Exchange & Impact Frames (13.80s - 17.80s) ----
            elif t < 14.50:
                # Crimson Void Streak racing across cathedral!
                u = (t - 13.80) / 0.70
                arr = transform_camera(scenes["bg"], zoom=1.56, cx_norm=lerp(0.33, 0.67, ease_out_cubic(u)), cy_norm=0.54, angle_deg=-3.5)
                arr = apply_radial_zoom_blur(arr, 0.08, fx=u, fy=0.52)
                draw_slash_arc(ov, (WIDTH * 0.02, HEIGHT * 0.78), (WIDTH * 0.98, HEIGHT * 0.25), bend=-110, progress=u * 1.4, glow_color=(255, 35, 65, 240), thickness=28)
                draw_speed_lines(ov_draw, WIDTH * u, HEIGHT * 0.52, t, (255, 190, 200, 200), count=60)
                arr = add_overlay(arr, ov, "screen")

            elif t < 15.20:
                # Rapid close-up back-and-forth (0.35s Witch eye, 0.35s Void face)
                if t < 14.85:
                    u = (t - 14.50) / 0.35
                    arr = transform_camera(scenes["s7"], zoom=lerp(1.22, 1.42, u), cx_norm=0.49, cy_norm=0.40, angle_deg=-3.0)
                    draw_particles(ov, t, "witch", 30)
                else:
                    u = (t - 14.85) / 0.35
                    arr = transform_camera(scenes["s6"], zoom=lerp(1.20, 1.42, u), cx_norm=0.50, cy_norm=0.44, angle_deg=3.5)
                    draw_particles(ov, t, "rush_right", 32)
                arr = add_overlay(arr, ov, "screen")

            elif t < 17.80:
                # CLANG! Mid-air Clash + Hit-Stop + Violent Shake
                dt = t - 15.20
                if dt < 0.10:
                    arr = make_impact_frame(transform_camera(scenes["s4"], zoom=1.18), tint=(255, 250, 252), invert=(frame_idx % 2 == 0))
                elif dt < 0.24:
                    # 4-frame Hit-Stop freeze on tight clash!
                    arr = transform_camera(scenes["s4"], zoom=1.26, cx_norm=0.50, cy_norm=0.46)
                    arr = apply_chromatic_aberration(arr, shift_px=12)
                    draw_slash_arc(ov, (WIDTH * 0.25, HEIGHT * 0.85), (WIDTH * 0.72, HEIGHT * 0.15), bend=75, progress=0.85, thickness=24)
                    arr = add_overlay(arr, ov, "screen")
                else:
                    u = (dt - 0.24) / 2.36
                    sx, sy = spring_shake(dt - 0.24, amp=26.0, decay=3.6, seed=21)
                    arr = transform_camera(
                        scenes["s4"],
                        zoom=lerp(1.28, 1.05, ease_out_cubic(u)),
                        cx_norm=0.50,
                        cy_norm=0.48,
                        dx=sx,
                        dy=sy,
                        angle_deg=2.2 * math.sin(dt * 14.0) * math.exp(-dt * 2.0),
                        warp_phase=t * 14.0,
                        warp_amp=3.4,
                    )
                    arr = apply_chromatic_aberration(arr, shift_px=int(10 * math.exp(-dt * 1.8)) + 2)
                    draw_lightning(ov_draw, (WIDTH * 0.50, HEIGHT * 0.44), (WIDTH * 0.18, HEIGHT * 0.15), frame_idx, (255, 50, 80, 230), width=4)
                    draw_lightning(ov_draw, (WIDTH * 0.50, HEIGHT * 0.44), (WIDTH * 0.86, HEIGHT * 0.20), frame_idx + 5, (190, 85, 255, 230), width=4)
                    draw_particles(ov, t, "mixed", 55)
                    arr = add_overlay(arr, ov, "screen")

            # ---- ACT VII: "SPATIAL SEVER" 3-Combo Shatter (17.80s - 21.80s) ----
            elif t < 21.80:
                dt = t - 17.80
                # Three sharp spatial slashes at 0.0s, 0.75s, 1.50s
                if dt < 0.75:
                    sub = dt / 0.75
                    sx, sy = spring_shake(dt, amp=20.0, seed=31)
                    arr = transform_camera(scenes["s4"], zoom=lerp(1.18, 1.32, sub), cx_norm=0.40, cy_norm=0.42, dx=sx, dy=sy, angle_deg=-5.0)
                    if dt < 0.07:
                        arr = make_impact_frame(arr, tint=(255, 45, 70), invert=False)
                    else:
                        draw_slash_arc(ov, (WIDTH * 0.10, HEIGHT * 0.12), (WIDTH * 0.88, HEIGHT * 0.85), bend=-95, progress=min(1.0, sub * 2.1), thickness=26)
                        arr = add_overlay(arr, ov, "screen")
                elif dt < 1.50:
                    sub = (dt - 0.75) / 0.75
                    sx, sy = spring_shake(dt - 0.75, amp=22.0, seed=32)
                    arr = transform_camera(scenes["s2"], zoom=lerp(1.18, 1.35, sub), cx_norm=0.52, cy_norm=0.45, dx=sx, dy=sy, angle_deg=5.0)
                    if dt - 0.75 < 0.07:
                        arr = make_impact_frame(arr, tint=(210, 110, 255), invert=True)
                    else:
                        draw_slash_arc(ov, (WIDTH * 0.88, HEIGHT * 0.12), (WIDTH * 0.12, HEIGHT * 0.86), bend=105, progress=min(1.0, sub * 2.1), glow_color=(210, 80, 255, 240), thickness=26)
                        arr = add_overlay(arr, ov, "screen")
                else:
                    sub = (dt - 1.50) / 2.50
                    dt2 = dt - 1.50
                    if dt2 < 0.10:
                        arr = make_impact_frame(transform_camera(scenes["s4"], zoom=1.28), tint=(255, 255, 255), invert=(frame_idx % 2 == 1))
                    else:
                        sx, sy = spring_shake(dt2, amp=28.0, decay=3.2, seed=33)
                        arr = transform_camera(scenes["s4"], zoom=lerp(1.30, 1.08, ease_out_cubic(sub)), cx_norm=0.50, cy_norm=0.47, dx=sx, dy=sy, warp_phase=t * 16.0, warp_amp=3.5)
                        arr = apply_chromatic_aberration(arr, shift_px=int(12 * math.exp(-dt2 * 2.0)) + 2)
                        draw_spatial_crack(ov, WIDTH * 0.50, HEIGHT * 0.45, min(1.0, sub * 2.4), seed=77)
                        draw_particles(ov, t, "mixed", 60)
                        arr = add_overlay(arr, ov, "screen")

            # ---- ACT VIII: Sound Erasure & FINAL BLITZ Cross-Slash (21.80s - 25.20s) ----
            elif t < 22.36:
                # Tight standoff -> Sound Erasure pitch-black cut!
                if t < 21.95:
                    arr = transform_camera(scenes["s1"], zoom=1.35, cx_norm=0.50, cy_norm=0.50)
                else:
                    # 0.4s pure tension blackout with glowing red/gold eye glints!
                    arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
                    if t > 22.12:
                        p = (t - 22.12) / 0.24
                        # Two thin horizontal eye glints (crimson left, gold-violet right)
                        ov_draw.line([(WIDTH * 0.22, HEIGHT * 0.48), (WIDTH * (0.22 + 0.14 * p), HEIGHT * 0.48)], fill=(255, 60, 80, 255), width=4)
                        ov_draw.line([(WIDTH * 0.78, HEIGHT * 0.46), (WIDTH * (0.78 - 0.14 * p), HEIGHT * 0.46)], fill=(235, 165, 255, 255), width=4)
                        arr = add_overlay(arr, ov, "screen")

            elif t < 25.20:
                dt = t - 22.36
                if dt < 0.12:
                    # Double Impact Frame Cross-Slash!
                    base_bg = transform_camera(scenes["bg"], zoom=1.18)
                    arr = make_impact_frame(base_bg, tint=(255, 255, 255) if frame_idx % 2 == 0 else (255, 45, 75), invert=(frame_idx % 2 == 1))
                    draw_slash_arc(ov, (0, HEIGHT * 0.80), (WIDTH, HEIGHT * 0.20), bend=-120, progress=0.95, thickness=34)
                    draw_slash_arc(ov, (WIDTH, HEIGHT * 0.80), (0, HEIGHT * 0.20), bend=120, progress=0.95, glow_color=(200, 80, 255, 245), thickness=34)
                    arr = add_overlay(arr, ov, "screen")
                else:
                    u = (dt - 0.12) / 2.72
                    sx, sy = spring_shake(dt - 0.12, amp=32.0, decay=3.0, seed=55)
                    arr = transform_camera(scenes["s5"], zoom=lerp(1.42, 1.02, ease_out_cubic(u)), cx_norm=0.50, cy_norm=0.50, dx=sx, dy=sy, angle_deg=lerp(6.0, 0.0, ease_out_cubic(u)), warp_phase=t * 10, warp_amp=2.4)
                    arr = apply_radial_zoom_blur(arr, strength=0.08 * math.exp(-dt * 2.5), fx=0.5, fy=0.5)
                    arr = apply_chromatic_aberration(arr, shift_px=int(14 * math.exp(-dt * 2.2)))
                    ring_r = ease_out_expo(u) * 950.0
                    ov_draw.ellipse([WIDTH * 0.5 - ring_r, HEIGHT * 0.5 - ring_r, WIDTH * 0.5 + ring_r, HEIGHT * 0.5 + ring_r], outline=(255, 235, 245, int(230 * (1.0 - u))), width=16)
                    draw_spatial_crack(ov, WIDTH * 0.50, HEIGHT * 0.50, min(1.0, u * 1.8), seed=88)
                    draw_particles(ov, t, "mixed", 65)
                    arr = add_overlay(arr, ov, "screen")

            # ---- ACT IX: Atmospheric Aftermath & End Card (25.20s - 27.00s) ----
            else:
                u = (t - 25.20) / 1.80
                arr = transform_camera(scenes["s1"], zoom=lerp(1.12, 1.00, ease_out_cubic(u)), cx_norm=0.50, cy_norm=0.49, warp_phase=t * 4.0, warp_amp=1.4)
                # Dark cinematic fade + clean end title
                fade = lerp(1.0, 0.25, ease_in_out_quint(u))
                arr = (arr.astype(np.float32) * fade).astype(np.uint8)
                draw_particles(ov, t, "mixed", 32)
                alpha_txt = int(255 * clamp01((u - 0.15) / 0.45))
                if alpha_txt > 0:
                    t1 = "THE SILENT VOID  ×  THE UMBRAL WITCH"
                    t2 = "GOTHIC CATHEDRAL DUEL  •  SAKUGA EDITION"
                    b1 = ov_draw.textbbox((0, 0), t1, font=font_title)
                    b2 = ov_draw.textbbox((0, 0), t2, font=font_sub)
                    ov_draw.text(((WIDTH - (b1[2] - b1[0])) / 2, HEIGHT * 0.43), t1, font=font_title, fill=(245, 238, 255, alpha_txt))
                    ov_draw.text(((WIDTH - (b2[2] - b2[0])) / 2, HEIGHT * 0.53), t2, font=font_sub, fill=(210, 140, 255, alpha_txt))
                arr = add_overlay(arr, ov, "alpha")

            # Subtle anime widescreen cinema bars (top/bottom 24px) for authentic film feel
            arr[:22, :, :] = 0
            arr[-22:, :, :] = 0

            proc.stdin.write(arr.tobytes())

        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}:\n" + ffmpeg_log.read_text(errors="ignore"))
    if ffmpeg_log.exists():
        ffmpeg_log.unlink()
    if TEMP_AUDIO.exists():
        TEMP_AUDIO.unlink()
    print(f"Done! Saved: {OUTPUT_VIDEO} ({OUTPUT_VIDEO.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    render_video()
