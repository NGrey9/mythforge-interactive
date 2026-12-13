#!/usr/bin/env python3
"""
Project: 54 v3 — Zero-Cost ($0.00) CC0 Spatial Audio Bank & Stereo IR Builder
=============================================================================
Builds a 100% commercially clean, IP-safe, <= 18 MB runtime audio bank served
at /audio/ for the V3 WebAudio 3D HRTF + Dual ConvolverNode client:

  1. Reads design/audio-ui/sfx-manifest-v3.json as the single source of truth.
  2. Source Resolution Priority (strictly CC0-1.0 / Public-Domain / Royalty-Free):
       a) Local drop-in directory (--dropin-dir) for Sonniss GDC Free / CC0 WAVs
       b) Verified CC0 remote URLs listed in manifest (skipped in --offline-synth-only)
       c) Deterministic Physics-Based Acoustic & Stereo Room-IR Synthesizer
          (Friedlander blast waves, Schroeder/image-source + velvet-noise stereo IRs,
           modal steel/brass resonances, two-phase footsteps, Mach-cone N-waves —
           ZERO arcade tones, ZERO paid plugins, ZERO pip dependencies!)
  3. Transcodes SFX to .opus (80 kbps via ffmpeg libopus when available, cleanly
     falling back to 48 kHz 16-bit PCM .wav) while preserving lossless stereo .wav
     for Impulse Responses (/audio/ir/*.wav).
  4. Enforces hard <= 18.0 MB total bank ceiling and writes:
       - <output-dir>/bank_index.json        (runtime index loaded by index.html)
       - <output-dir>/PROVENANCE_AUDIO_V3.json (QA CHECK_12 legal compliance manifest)

Usage:
  python cloud-server/v2/fetch_cc0_audio_bank.py --dry-run
  python cloud-server/v2/fetch_cc0_audio_bank.py --output-dir cloud-server/client/audio
  python cloud-server/v2/fetch_cc0_audio_bank.py --ir-only --output-dir cloud-server/client/audio
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
CLOUD_SERVER_DIR = SCRIPT_DIR.parent
REPO_ROOT = CLOUD_SERVER_DIR.parent
DEFAULT_MANIFEST = REPO_ROOT / "design" / "audio-ui" / "sfx-manifest-v3.json"
DEFAULT_OUTPUT_DIR = CLOUD_SERVER_DIR / "client" / "audio"

SAMPLE_RATE = 48000
APPROVED_LICENSES = {
    "CC0-1.0",
    "Public-Domain",
    "MythForge-Original-Physics-DSP-CC0",
    "Sonniss-GDC-RoyaltyFree",
}


# ============================================================================
# 1. Pure-Python Unconditionally Stable Acoustic DSP Primitives (Zero Deps!)
# ============================================================================
def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val


def _seed_from_id(item_id: str) -> int:
    digest = hashlib.sha256(f"Project54-V3-Audio::{item_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "little")


def _one_pole_lowpass(samples: List[float], fc_hz: float, sr: int = SAMPLE_RATE) -> List[float]:
    if not samples:
        return []
    fc = max(20.0, min(fc_hz, sr * 0.48))
    w = 2.0 * math.pi * fc / sr
    alpha = w / (1.0 + w)
    out = [0.0] * len(samples)
    y = 0.0
    for i, x in enumerate(samples):
        y += alpha * (x - y)
        out[i] = y
    return out


def _one_pole_highpass(samples: List[float], fc_hz: float, sr: int = SAMPLE_RATE) -> List[float]:
    if not samples:
        return []
    fc = max(10.0, min(fc_hz, sr * 0.45))
    w = 2.0 * math.pi * fc / sr
    alpha = 1.0 / (1.0 + w)
    out = [0.0] * len(samples)
    y = 0.0
    prev_x = 0.0
    for i, x in enumerate(samples):
        y = alpha * (y + x - prev_x)
        prev_x = x
        out[i] = y
    return out


def _biquad_bandpass(samples: List[float], fc_hz: float, q: float, sr: int = SAMPLE_RATE) -> List[float]:
    if not samples:
        return []
    fc = max(25.0, min(fc_hz, sr * 0.45))
    w0 = 2.0 * math.pi * fc / sr
    cos_w0 = math.cos(w0)
    alpha = math.sin(w0) / (2.0 * max(0.25, q))
    a0 = 1.0 + alpha
    b0 = alpha / a0
    b2 = -alpha / a0
    a1 = (-2.0 * cos_w0) / a0
    a2 = (1.0 - alpha) / a0

    out = [0.0] * len(samples)
    x1 = x2 = y1 = y2 = 0.0
    for i, x0 in enumerate(samples):
        y0 = b0 * x0 + b2 * x2 - a1 * y1 - a2 * y2
        out[i] = y0
        x2, x1 = x1, x0
        y2, y1 = y1, y0
    return out


def _normalize_mono(samples: List[float], target_peak: float = 0.891) -> List[float]:
    peak = max((abs(s) for s in samples), default=0.0)
    if peak < 1e-9:
        return samples
    scale = target_peak / peak
    return [_clamp(s * scale, -0.99, 0.99) for s in samples]


def _fade_edges(samples: List[float], fade_in_ms: float = 1.5, fade_out_ms: float = 12.0, sr: int = SAMPLE_RATE) -> List[float]:
    n = len(samples)
    fi = min(n // 4, max(1, int(sr * fade_in_ms * 0.001)))
    fo = min(n // 2, max(1, int(sr * fade_out_ms * 0.001)))
    for i in range(fi):
        samples[i] *= i / fi
    for i in range(fo):
        samples[n - 1 - i] *= i / fo
    return samples


def _write_wav(path: Path, channels_data: Sequence[Sequence[float]], sr: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    n_ch = len(channels_data)
    n_frames = len(channels_data[0]) if n_ch else 0
    pcm = array.array("h")
    if n_ch == 1:
        ch0 = channels_data[0]
        pcm.extend(int(_clamp(s) * 32767.0) for s in ch0)
    else:
        ch0, ch1 = channels_data[0], channels_data[1]
        for i in range(n_frames):
            pcm.append(int(_clamp(ch0[i]) * 32767.0))
            pcm.append(int(_clamp(ch1[i]) * 32767.0))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(n_ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ============================================================================
# 2. Physics-Based Stereo Impulse Response Generators (Indoor + Outdoor)
# ============================================================================
def synth_ir_indoor_concrete_brick(duration_sec: float = 0.72, rt60_sec: float = 0.65, sr: int = SAMPLE_RATE) -> Tuple[List[float], List[float]]:
    """
    Image-Source Early Reflections (4.2m x 5.8m x 2.5m Hill A1 concrete/brick bunker)
    + Frequency-Damped Stereo Velvet-Noise Diffuse Tail (RT60 = 0.65s).
    """
    rng_l = random.Random(_seed_from_id("ir_indoor_L"))
    rng_r = random.Random(_seed_from_id("ir_indoor_R"))
    n = int(sr * duration_sec)
    left = [0.0] * n
    right = [0.0] * n

    # 14 discrete bunker early reflection taps (time_ms, gain_l, gain_r, itd_ms)
    early_taps = [
        (6.2, 0.72, 0.56, 0.4),
        (9.4, -0.52, -0.66, -0.5),
        (12.8, 0.58, 0.44, 0.8),
        (15.6, -0.46, 0.52, -0.6),
        (19.1, 0.42, -0.38, 1.1),
        (22.7, -0.36, -0.44, -0.9),
        (26.5, 0.34, 0.29, 1.2),
        (30.2, -0.28, 0.33, -1.0),
        (34.8, 0.25, -0.26, 0.7),
        (39.4, -0.22, -0.20, -1.1),
        (43.9, 0.19, 0.22, 0.9),
        (48.3, -0.17, 0.15, -0.8),
        (53.1, 0.14, -0.16, 1.3),
        (58.0, -0.12, -0.13, -0.7),
    ]
    for t_ms, gl, gr, itd_ms in early_taps:
        idx_l = int(sr * t_ms * 0.001)
        idx_r = int(sr * (t_ms + itd_ms) * 0.001)
        if 0 <= idx_l < n:
            left[idx_l] += gl
        if 0 <= idx_r < n:
            right[idx_r] += gr

    # Stereo Velvet-Noise diffuse tail (~2400 impulses/sec per channel, grid step = 20 samples)
    grid = 20
    tail_start = int(sr * 0.018)
    decay_k = 6.907755278982137 / max(0.15, rt60_sec)
    for base in range(tail_start, n - grid, grid):
        t = base / sr
        env = math.exp(-decay_k * t) * 0.42
        il = base + rng_l.randrange(grid)
        ir = base + rng_r.randrange(grid)
        left[il] += (1.0 if rng_l.random() > 0.5 else -1.0) * env
        right[ir] += (1.0 if rng_r.random() > 0.5 else -1.0) * env

    # Concrete/brick air & wall high-frequency progressive damping (9500 Hz -> 2200 Hz)
    def _damp_concrete(buf: List[float]) -> List[float]:
        out = [0.0] * len(buf)
        y = 0.0
        for i, x in enumerate(buf):
            frac = i / max(1, len(buf) - 1)
            fc = 9500.0 * ((2200.0 / 9500.0) ** frac)
            w = 2.0 * math.pi * fc / sr
            a = w / (1.0 + w)
            y += a * (x - y)
            out[i] = y
        return out

    left = _one_pole_highpass(_damp_concrete(left), 85.0, sr)
    right = _one_pole_highpass(_damp_concrete(right), 85.0, sr)

    # Energy-balance normalization for WebAudio ConvolverNode
    energy = math.sqrt(sum(l * l + r * r for l, r in zip(left, right)) * 0.5)
    scale = 1.15 / max(energy, 1e-6)
    left = _fade_edges([_clamp(s * scale, -0.95, 0.95) for s in left], 0.5, 45.0, sr)
    right = _fade_edges([_clamp(s * scale, -0.95, 0.95) for s in right], 0.5, 45.0, sr)
    return left, right


def synth_ir_outdoor_valley(duration_sec: float = 2.55, rt60_sec: float = 2.40, sr: int = SAMPLE_RATE) -> Tuple[List[float], List[float]]:
    """
    Hill A1 / Muong Thanh Valley Slapback Ridges + Air-Absorbed Rolling Exterior Tail (RT60 = 2.40s).
    """
    rng_l = random.Random(_seed_from_id("ir_outdoor_L"))
    rng_r = random.Random(_seed_from_id("ir_outdoor_R"))
    n = int(sr * duration_sec)
    left = [0.0] * n
    right = [0.0] * n

    # Valley wall & hill-crest slapback reflection clusters
    ridge_clusters = [
        (28.0, 0.55, 0.42, 3.2),
        (64.0, -0.38, -0.49, -4.1),
        (118.0, 0.31, 0.24, 6.5),
        (185.0, -0.23, 0.27, -5.8),
        (290.0, 0.18, -0.15, 9.2),
        (440.0, -0.12, -0.14, -7.4),
    ]
    for center_ms, gl, gr, offset_ms in ridge_clusters:
        for sub in range(5):
            jitter_l = rng_l.uniform(-4.0, 4.0)
            jitter_r = rng_r.uniform(-4.0, 4.0)
            il = int(sr * (center_ms + sub * 2.4 + jitter_l) * 0.001)
            ir = int(sr * (center_ms + offset_ms + sub * 2.4 + jitter_r) * 0.001)
            att = 0.42 * (0.82 ** sub)
            if 0 <= il < n:
                left[il] += gl * att * (1.0 if sub % 2 == 0 else -1.0)
            if 0 <= ir < n:
                right[ir] += gr * att * (1.0 if sub % 2 == 1 else -1.0)

    # Diffuse valley velvet-noise tail (~1800 impulses/sec, grid step = 26)
    grid = 26
    tail_start = int(sr * 0.036)
    decay_k = 6.907755278982137 / max(0.5, rt60_sec)
    for base in range(tail_start, n - grid, grid):
        t = base / sr
        swell = min(1.0, (t - 0.036) / 0.14)
        env = math.exp(-decay_k * t) * swell * 0.34
        il = base + rng_l.randrange(grid)
        ir = base + rng_r.randrange(grid)
        left[il] += (1.0 if rng_l.random() > 0.5 else -1.0) * env
        right[ir] += (1.0 if rng_r.random() > 0.5 else -1.0) * env

    # Atmospheric air absorption low-pass sweep (5200 Hz -> 580 Hz)
    def _air_absorb(buf: List[float]) -> List[float]:
        out = [0.0] * len(buf)
        y = 0.0
        for i, x in enumerate(buf):
            frac = i / max(1, len(buf) - 1)
            fc = 5200.0 * ((580.0 / 5200.0) ** frac)
            w = 2.0 * math.pi * fc / sr
            a = w / (1.0 + w)
            y += a * (x - y)
            out[i] = y
        return out

    left = _one_pole_highpass(_air_absorb(left), 55.0, sr)
    right = _one_pole_highpass(_air_absorb(right), 55.0, sr)

    energy = math.sqrt(sum(l * l + r * r for l, r in zip(left, right)) * 0.5)
    scale = 1.05 / max(energy, 1e-6)
    left = _fade_edges([_clamp(s * scale, -0.95, 0.95) for s in left], 2.0, 120.0, sr)
    right = _fade_edges([_clamp(s * scale, -0.95, 0.95) for s in right], 2.0, 120.0, sr)
    return left, right


# ============================================================================
# 3. Physics-Modeled Combat & Foley Audio Generators (ZERO Arcade Beeps!)
# ============================================================================
def synth_gunshot_5layer(item_id: str, profile: Dict[str, Any], duration_sec: float, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id(item_id))
    n = int(sr * duration_sec)
    tau = float(profile.get("friedlander_tau_ms", 2.0)) * 0.001
    crack_hp = float(profile.get("crack_hp_hz", 1000.0))
    crack_lp = float(profile.get("crack_lp_hz", 6800.0))
    body_hz = float(profile.get("body_hz", 150.0))
    sub_hz = float(profile.get("sub_hz", 65.0))
    mech_hz = float(profile.get("mech_click_hz", 2800.0))
    drive = float(profile.get("drive", 2.8))

    # Layer 1: Mechanical firing-pin & breech click (0..18ms)
    mech_raw = [0.0] * n
    for idx in (0, int(sr * 0.0012), int(sr * 0.0045)):
        if idx < n:
            mech_raw[idx] = rng.uniform(0.7, 1.0)
    for i in range(min(n, int(sr * 0.018))):
        t = i / sr
        mech_raw[i] += rng.uniform(-1.0, 1.0) * math.exp(-t * 240.0) * 0.35
    layer_mech = _biquad_bandpass(mech_raw, mech_hz, 3.2, sr)

    # Layer 2: Friedlander shockwave + broadband muzzle crack (0..120ms)
    crack_noise = [0.0] * n
    for i in range(n):
        t = i / sr
        # Instantaneous shock blast + rarefaction phase
        env = math.exp(-t / 0.026) + 0.24 * math.exp(-t / 0.145)
        crack_noise[i] = rng.uniform(-1.0, 1.0) * env
    layer_crack = _one_pole_highpass(_one_pole_lowpass(crack_noise, crack_lp, sr), crack_hp, sr)

    # Layer 3/4: Near-field breech/stock pressure body + early decay
    body_raw = [0.0] * n
    for i in range(n):
        t = i / sr
        body_raw[i] = rng.uniform(-1.0, 1.0) * math.exp(-t / 0.085)
    layer_body = _biquad_bandpass(body_raw, body_hz, 1.4, sr)

    # Mix all 5 layers with Friedlander N-wave + Sub-Bass clavicle punch (45..115 Hz)
    out = [0.0] * n
    sub_phase = 0.0
    for i in range(n):
        t = i / sr
        u = t / max(1e-4, tau)
        friedlander = (1.0 - u) * math.exp(-u) if u < 14.0 else 0.0

        # Damped sub-bass chest-harness punch (exponentially pitched pressure thump)
        inst_sub_hz = sub_hz * (0.72 + 0.78 * math.exp(-t * 28.0))
        sub_phase += 2.0 * math.pi * inst_sub_hz / sr
        sub_env = math.exp(-t * 15.5) * min(1.0, t / 0.002)
        layer_sub = math.sin(sub_phase) * sub_env

        # Subtle late acoustic air-tail
        tail = rng.uniform(-1.0, 1.0) * 0.09 * math.exp(-t / max(0.18, duration_sec * 0.35))

        raw = (
            0.42 * layer_mech[i]
            + 0.95 * friedlander
            + 1.35 * layer_crack[i]
            + 0.65 * layer_body[i]
            + 0.72 * layer_sub
            + tail
        )
        # Asymmetric chest-mic capsule soft-clipping (authentic Bodycam pressure grit)
        out[i] = math.tanh((raw + 0.06 * raw * raw) * drive)

    out = _one_pole_highpass(out, 32.0, sr)
    return _fade_edges(_normalize_mono(out, 0.91), 0.3, 25.0, sr)


def synth_bolt_cycle(duration_sec: float = 0.78, sr: int = SAMPLE_RATE) -> List[float]:
    """4-phase Mosin/MAS steel bolt-action lift -> pull -> eject -> push -> lock."""
    rng = random.Random(_seed_from_id("bolt_cycle"))
    n = int(sr * duration_sec)
    buf = [0.0] * n
    # (start_s, dur_s, fc_hz, q, amp)
    stages = [
        (0.02, 0.055, 2900.0, 4.5, 0.85),  # Handle unlock lift
        (0.11, 0.140, 1850.0, 2.2, 0.60),  # Steel rail slide back
        (0.24, 0.045, 4400.0, 6.0, 0.55),  # Ejector kick
        (0.36, 0.150, 1650.0, 2.4, 0.65),  # Feed fresh 7.62x54mmR forward
        (0.54, 0.065, 2400.0, 4.0, 0.95),  # Bolt handle lock down
    ]
    for st, dur, fc, q, amp in stages:
        i0 = int(sr * st)
        length = min(n - i0, int(sr * dur))
        if length <= 8:
            continue
        seg = [rng.uniform(-1.0, 1.0) * math.exp(-(k / sr) * (18.0 / max(0.03, dur))) for k in range(length)]
        seg[0] += 1.4
        filt = _biquad_bandpass(seg, fc, q, sr)
        for k in range(length):
            buf[i0 + k] += filt[k] * amp
    return _fade_edges(_normalize_mono(buf, 0.84), 1.0, 15.0, sr)


def synth_reload_clip(duration_sec: float = 1.15, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id("reload"))
    n = int(sr * duration_sec)
    buf = [0.0] * n
    stages = [
        (0.03, 0.05, 3200.0, 5.0, 0.70),   # Mag latch / clip seat
        (0.14, 0.24, 2300.0, 2.8, 0.55),   # Brass cartridges stripping down
        (0.42, 0.05, 5100.0, 7.5, 0.45),   # Empty steel stripper clip ping
        (0.62, 0.18, 1750.0, 2.4, 0.65),   # Bolt forward / mag seat slide
        (0.84, 0.07, 2150.0, 4.2, 0.95),   # Solid mechanical lock
    ]
    for st, dur, fc, q, amp in stages:
        i0 = int(sr * st)
        length = min(n - i0, int(sr * dur))
        if length <= 8:
            continue
        seg = [rng.uniform(-1.0, 1.0) * math.exp(-(k / sr) * (14.0 / max(0.03, dur))) for k in range(length)]
        seg[0] += 1.2
        filt = _biquad_bandpass(seg, fc, q, sr)
        for k in range(length):
            buf[i0 + k] += filt[k] * amp
    return _fade_edges(_normalize_mono(buf, 0.84), 1.0, 18.0, sr)


def synth_mag_check(duration_sec: float = 0.62, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id("mag_check"))
    n = int(sr * duration_sec)
    buf = [0.0] * n
    # Subtle tactile cloth brush + quiet metallic bolt-peek click + brass shift
    for st, dur, fc, q, amp in [
        (0.02, 0.16, 950.0, 1.1, 0.35),
        (0.18, 0.05, 3400.0, 5.5, 0.68),
        (0.32, 0.08, 4900.0, 8.0, 0.38),
        (0.44, 0.06, 2600.0, 4.8, 0.72),
    ]:
        i0 = int(sr * st)
        length = min(n - i0, int(sr * dur))
        if length <= 8:
            continue
        seg = [rng.uniform(-1.0, 1.0) * math.exp(-(k / sr) * (20.0 / max(0.03, dur))) for k in range(length)]
        filt = _biquad_bandpass(seg, fc, q, sr)
        for k in range(length):
            buf[i0 + k] += filt[k] * amp
    return _fade_edges(_normalize_mono(buf, 0.72), 2.0, 15.0, sr)


def synth_dry_fire(duration_sec: float = 0.14, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id("dry_fire"))
    n = int(sr * duration_sec)
    imp = [0.0] * n
    imp[int(sr * 0.002)] = 1.0
    imp[int(sr * 0.005)] = -0.65
    for i in range(min(n, int(sr * 0.014))):
        imp[i] += rng.uniform(-0.3, 0.3) * math.exp(-i / (sr * 0.004))
    hi = _biquad_bandpass(imp, 3900.0, 5.5, sr)
    mid = _biquad_bandpass(imp, 1600.0, 3.0, sr)
    out = [hi[i] * 0.85 + mid[i] * 0.55 for i in range(n)]
    return _fade_edges(_normalize_mono(out, 0.80), 0.2, 8.0, sr)


def synth_shell_drop(surface: str, duration_sec: float, sr: int = SAMPLE_RATE) -> List[float]:
    """Bouncing brass casing physics (geometric gravity bounce intervals + modal brass ring)."""
    rng = random.Random(_seed_from_id(f"shell_{surface}"))
    n = int(sr * duration_sec)
    buf = [0.0] * n
    restitution = {"mud": 0.35, "wood": 0.58, "brick": 0.66, "concrete": 0.72, "metal": 0.74}.get(surface, 0.62)
    ring_gain = {"mud": 0.15, "wood": 0.65, "brick": 0.90, "concrete": 1.0, "metal": 1.15}.get(surface, 0.8)
    floor_fc = {"mud": 420.0, "wood": 980.0, "brick": 2400.0, "concrete": 3100.0, "metal": 4600.0}.get(surface, 1800.0)
    bounces = 2 if surface == "mud" else 5

    t_b = 0.015
    dt = 0.145
    amp = 1.0
    modes = (3850.0, 6240.0, 9120.0)
    for _ in range(bounces):
        i0 = int(sr * t_b)
        if i0 >= n - 16:
            break
        ring_len = min(n - i0, int(sr * (0.04 if surface == "mud" else 0.11)))
        for k in range(ring_len):
            tk = k / sr
            env = math.exp(-tk * (95.0 if surface == "mud" else 34.0))
            brass = (
                math.sin(2.0 * math.pi * modes[0] * tk) * 0.55
                + math.sin(2.0 * math.pi * modes[1] * tk) * 0.32
                + math.sin(2.0 * math.pi * modes[2] * tk) * 0.18
            ) * ring_gain
            floor_hit = rng.uniform(-1.0, 1.0) * math.exp(-tk * 160.0) * 0.55
            buf[i0 + k] += (brass + floor_hit) * env * amp
        t_b += dt
        dt *= restitution
        amp *= restitution * 0.88

    floor_colored = _biquad_bandpass(buf, floor_fc, 1.6, sr)
    mixed = [buf[i] * 0.65 + floor_colored[i] * 0.55 for i in range(n)]
    return _fade_edges(_normalize_mono(mixed, 0.76), 0.5, 14.0, sr)


def synth_footstep(surface: str, duration_sec: float, sr: int = SAMPLE_RATE) -> List[float]:
    """Two-phase heel-strike + toe-off terrain footstep acoustics."""
    rng = random.Random(_seed_from_id(f"footstep_{surface}"))
    n = int(sr * duration_sec)
    raw = [0.0] * n
    # Heel at 0.01s, toe-roll at 0.075s
    for start_s, width_s, weight in [(0.008, 0.032, 1.0), (0.072, 0.048, 0.62)]:
        i0 = int(sr * start_s)
        length = min(n - i0, int(sr * width_s * 3.5))
        for k in range(length):
            tk = k / sr
            env = (tk / max(0.003, width_s)) * math.exp(1.0 - tk / max(0.003, width_s))
            raw[i0 + k] += rng.uniform(-1.0, 1.0) * env * weight

    if surface == "mud":
        low = _one_pole_lowpass(raw, 480.0, sr)
        squelch = _biquad_bandpass(raw, 1350.0, 2.4, sr)
        out = [low[i] * 1.15 + squelch[i] * 0.42 for i in range(n)]
    elif surface == "wood":
        thump = _biquad_bandpass(raw, 185.0, 2.8, sr)
        grit = _biquad_bandpass(raw, 1450.0, 1.3, sr)
        out = [thump[i] * 1.2 + grit[i] * 0.45 for i in range(n)]
    elif surface == "brick":
        grit = _biquad_bandpass(raw, 2850.0, 1.4, sr)
        heel = _biquad_bandpass(raw, 620.0, 1.8, sr)
        out = [grit[i] * 0.95 + heel[i] * 0.70 for i in range(n)]
    elif surface == "metal":
        ring = _biquad_bandpass(raw, 780.0, 5.5, sr)
        clatter = _biquad_bandpass(raw, 3400.0, 2.2, sr)
        out = [ring[i] * 0.95 + clatter[i] * 0.80 for i in range(n)]
    else:  # concrete
        tap = _biquad_bandpass(raw, 1950.0, 1.8, sr)
        base = _one_pole_lowpass(raw, 620.0, sr)
        out = [tap[i] * 0.95 + base[i] * 0.65 for i in range(n)]

    return _fade_edges(_normalize_mono(_one_pole_highpass(out, 45.0, sr), 0.78), 1.0, 15.0, sr)


def synth_gear_rustle(duration_sec: float = 0.42, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id("gear_rustle"))
    n = int(sr * duration_sec)
    raw = [0.0] * n
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * min(1.0, t / duration_sec)) ** 1.6
        mod = 0.65 + 0.35 * math.sin(2.0 * math.pi * 6.5 * t)
        raw[i] = rng.uniform(-1.0, 1.0) * env * mod
    cloth = _biquad_bandpass(raw, 1150.0, 0.9, sr)
    strap = _biquad_bandpass(raw, 3100.0, 1.8, sr)
    out = [cloth[i] * 0.8 + strap[i] * 0.25 for i in range(n)]
    return _fade_edges(_normalize_mono(out, 0.68), 6.0, 24.0, sr)


def synth_bullet_crack(duration_sec: float = 0.24, sr: int = SAMPLE_RATE) -> List[float]:
    """Supersonic Mach-Cone N-wave (< 1.5 ms whip crack) + turbulent air wake."""
    rng = random.Random(_seed_from_id("bullet_crack"))
    n = int(sr * duration_sec)
    wake = [0.0] * n
    for i in range(n):
        t = i / sr
        wake[i] = rng.uniform(-1.0, 1.0) * math.exp(-t / 0.038)
    wake_bp = _biquad_bandpass(wake, 2850.0, 1.1, sr)

    out = [0.0] * n
    tau = 0.00055  # 0.55 ms sharp supersonic N-wave
    for i in range(n):
        t = i / sr
        u = t / tau
        n_wave = (1.0 - 2.0 * u) * math.exp(-u * 1.6) if u < 10.0 else 0.0
        out[i] = math.tanh((1.55 * n_wave + 0.72 * wake_bp[i]) * 2.2)
    return _fade_edges(_normalize_mono(_one_pole_highpass(out, 180.0, sr), 0.92), 0.1, 14.0, sr)


def synth_impact(surface: str, duration_sec: float, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id(f"impact_{surface}"))
    n = int(sr * duration_sec)
    raw = [rng.uniform(-1.0, 1.0) * math.exp(-(i / sr) / 0.025) for i in range(n)]
    raw[0] = 1.0

    if surface == "metal":
        out = _biquad_bandpass(raw, 2350.0, 9.0, sr)
        h2 = _biquad_bandpass(raw, 4120.0, 11.0, sr)
        out = [out[i] * 0.8 + h2[i] * 0.65 for i in range(n)]
    elif surface == "concrete":
        spall = _biquad_bandpass(raw, 2600.0, 1.6, sr)
        ric = [math.sin(2.0 * math.pi * (1650.0 - 900.0 * (i / n)) * (i / sr)) * math.exp(-(i / sr) * 14.0) * 0.25 for i in range(n)]
        out = [spall[i] * 0.95 + ric[i] for i in range(n)]
    elif surface == "wood":
        crack = _biquad_bandpass(raw, 1150.0, 2.2, sr)
        low = _one_pole_lowpass(raw, 420.0, sr)
        out = [crack[i] * 0.95 + low[i] * 0.65 for i in range(n)]
    elif surface == "brick":
        dust = [rng.uniform(-1.0, 1.0) * math.exp(-(i / sr) / 0.12) * 0.45 for i in range(n)]
        crumble = _biquad_bandpass(dust, 1750.0, 1.2, sr)
        hit = _biquad_bandpass(raw, 880.0, 1.5, sr)
        out = [hit[i] * 0.9 + crumble[i] * 0.65 for i in range(n)]
    elif surface == "flesh":
        thud = _one_pole_lowpass(raw, 340.0, sr)
        slap = _biquad_bandpass(raw, 920.0, 1.6, sr)
        out = [thud[i] * 1.1 + slap[i] * 0.35 for i in range(n)]
    else:  # mud
        out = _one_pole_lowpass(raw, 520.0, sr)

    return _fade_edges(_normalize_mono(_one_pole_highpass(out, 40.0, sr), 0.85), 0.2, 16.0, sr)


def synth_grenade_bounce(duration_sec: float = 0.45, sr: int = SAMPLE_RATE) -> List[float]:
    rng = random.Random(_seed_from_id("grenade_bounce"))
    n = int(sr * duration_sec)
    buf = [0.0] * n
    for t0, amp in [(0.01, 1.0), (0.16, 0.56), (0.27, 0.30)]:
        i0 = int(sr * t0)
        length = min(n - i0, int(sr * 0.09))
        for k in range(length):
            tk = k / sr
            can = (math.sin(2.0 * math.pi * 640.0 * tk) * 0.5 + math.sin(2.0 * math.pi * 1490.0 * tk) * 0.35)
            thud = rng.uniform(-1.0, 1.0) * math.exp(-tk * 120.0) * 0.7
            buf[i0 + k] += (can * math.exp(-tk * 38.0) + thud) * amp
    return _fade_edges(_normalize_mono(buf, 0.82), 0.5, 16.0, sr)


def synth_explosion(is_tnt_960kg: bool, duration_sec: float, sr: int = SAMPLE_RATE) -> List[float]:
    """HE Brisance grenade OR historical May 6, 1954 960kg underground TNT seismic detonation."""
    rng = random.Random(_seed_from_id("tnt960" if is_tnt_960kg else "grenade_blast"))
    n = int(sr * duration_sec)
    eruption_delay = 0.36 if is_tnt_960kg else 0.0

    # Broadband roar + debris scatter bed
    roar = [0.0] * n
    debris = [0.0] * n
    for i in range(n):
        t = i / sr
        if t < eruption_delay:
            # Underground seismic ground-coupled heave (before soil breaks surface!)
            heave_env = (t / max(0.01, eruption_delay)) ** 1.4
            roar[i] = rng.uniform(-1.0, 1.0) * heave_env * 0.55
        else:
            te = t - eruption_delay
            tau_roar = 1.15 if is_tnt_960kg else 0.36
            roar[i] = rng.uniform(-1.0, 1.0) * (math.exp(-te / tau_roar) + 0.35 * math.exp(-te / 0.045))
            if te > 0.25 and rng.random() < (0.008 if is_tnt_960kg else 0.004):
                debris[i] = rng.uniform(-1.0, 1.0) * math.exp(-(te - 0.25) / (1.8 if is_tnt_960kg else 0.8))

    roar_lp = _one_pole_lowpass(roar, 310.0 if is_tnt_960kg else 620.0, sr)
    crack_bp = _biquad_bandpass(roar, 1180.0 if is_tnt_960kg else 1950.0, 0.9, sr)
    debris_bp = _biquad_bandpass(debris, 2200.0, 1.4, sr)

    out = [0.0] * n
    sub_phase = 0.0
    for i in range(n):
        t = i / sr
        te = max(0.0, t - eruption_delay)
        # Seismic sub-bass wave (26-78 Hz)
        f_sub = (32.0 + 42.0 * math.exp(-te * 3.5)) if is_tnt_960kg else (42.0 + 58.0 * math.exp(-te * 11.0))
        sub_phase += 2.0 * math.pi * f_sub / sr
        if t < eruption_delay:
            sub_env = 0.65 * (t / max(0.01, eruption_delay))
            brisance = 0.0
        else:
            sub_env = math.exp(-te / (1.25 if is_tnt_960kg else 0.32))
            u = te / (0.006 if is_tnt_960kg else 0.003)
            brisance = (1.0 - u) * math.exp(-u) if u < 14.0 else 0.0

        val = (
            1.15 * brisance
            + 1.30 * roar_lp[i]
            + (0.55 if is_tnt_960kg else 0.85) * crack_bp[i] * math.exp(-te * 5.0)
            + 0.95 * math.sin(sub_phase) * sub_env
            + 0.45 * debris_bp[i]
        )
        out[i] = math.tanh(val * (2.6 if is_tnt_960kg else 2.2))

    out = _one_pole_highpass(out, 26.0, sr)
    return _fade_edges(_normalize_mono(out, 0.94), 1.0, 90.0, sr)


def synth_ee8_radio_french(duration_sec: float = 2.80, sr: int = SAMPLE_RATE) -> List[float]:
    """1954 EE-8 field telephone carbon-mic handset static, click & muffled cadence."""
    rng = random.Random(_seed_from_id("ee8_radio_french"))
    n = int(sr * duration_sec)
    raw = [0.0] * n
    for i in range(n):
        t = i / sr
        # Carbon microphone hiss + intermittent wire crackle
        crackle = rng.uniform(-1.0, 1.0) * (3.5 if rng.random() < 0.003 else 0.22)
        # Syllabic cadence envelope mimicking distant muffled French radio traffic
        cadence = max(0.0, math.sin(2.0 * math.pi * 3.4 * t) * math.sin(2.0 * math.pi * 0.72 * t))
        glottal = math.sin(2.0 * math.pi * (142.0 + 18.0 * math.sin(2.0 * math.pi * 1.9 * t)) * t)
        raw[i] = crackle + (0.55 * glottal + 0.35 * rng.uniform(-1.0, 1.0)) * cadence

    # Classic 320-2600 Hz military carbon-handset bandpass
    band = _one_pole_highpass(_one_pole_lowpass(raw, 2550.0, sr), 340.0, sr)
    nasal = _biquad_bandpass(band, 1320.0, 2.2, sr)
    out = [math.tanh((band[i] * 0.75 + nasal[i] * 0.65) * 1.9) for i in range(n)]
    return _fade_edges(_normalize_mono(out, 0.74), 8.0, 35.0, sr)


def synth_breath_heartbeat(duration_sec: float = 2.40, sr: int = SAMPLE_RATE) -> List[float]:
    """Seamless loopable low-passed cardiac lub-dub + close-mic ragged breathing."""
    rng = random.Random(_seed_from_id("breath_heartbeat"))
    n = int(sr * duration_sec)
    breath_raw = [0.0] * n
    for i in range(n):
        t = i / sr
        # Inhale (0..0.9s) and exhale (1.1..2.2s)
        phase = t / duration_sec
        inhale = math.sin(math.pi * phase / 0.38) ** 2 if phase < 0.38 else 0.0
        exhale = math.sin(math.pi * (phase - 0.44) / 0.48) ** 2 if 0.44 <= phase < 0.92 else 0.0
        breath_raw[i] = rng.uniform(-1.0, 1.0) * (inhale * 0.55 + exhale * 0.85)
    breath = _biquad_bandpass(breath_raw, 880.0, 0.85, sr)

    out = [0.0] * n
    # Two heartbeats inside 2.4s loop (base 50 BPM, playbackRate scaled dynamically in WebAudio!)
    for beat_t in (0.15, 1.35):
        for offset, freq, amp in ((0.0, 56.0, 0.95), (0.21, 72.0, 0.62)):
            i0 = int(sr * (beat_t + offset))
            length = min(n - i0, int(sr * 0.16))
            for k in range(length):
                tk = k / sr
                env = math.sin(math.pi * min(1.0, tk / 0.03)) * math.exp(-tk * 26.0) if tk < 0.03 else math.exp(-tk * 26.0)
                out[i0 + k] += math.sin(2.0 * math.pi * freq * tk) * env * amp

    for i in range(n):
        out[i] += breath[i] * 0.36
    return _fade_edges(_normalize_mono(out, 0.78), 18.0, 18.0, sr)


def synth_rain_ambience(duration_sec: float = 6.00, sr: int = SAMPLE_RATE) -> Tuple[List[float], List[float]]:
    """Seamless stereo monsoon rain bed with randomized micro-droplet impulses."""
    n = int(sr * duration_sec)
    xfade = int(sr * 0.35)
    total = n + xfade

    def _gen_ch(seed_key: str) -> List[float]:
        rng = random.Random(_seed_from_id(seed_key))
        # Paul Kellet pink-ish rain noise + droplet impulses
        b0 = b1 = b2 = 0.0
        buf = [0.0] * total
        for i in range(total):
            w = rng.uniform(-1.0, 1.0)
            b0 = 0.99765 * b0 + w * 0.0990460
            b1 = 0.96300 * b1 + w * 0.2965164
            b2 = 0.57000 * b2 + w * 1.0526913
            pink = (b0 + b1 + b2 + w * 0.1848) * 0.16
            drop = rng.uniform(-0.85, 0.85) if rng.random() < 0.0022 else 0.0
            buf[i] = pink + drop
        buf = _one_pole_highpass(_one_pole_lowpass(buf, 8800.0, sr), 140.0, sr)
        # Equal-power seamless loop crossfade
        looped = buf[:n]
        for i in range(xfade):
            frac = i / xfade
            g_in = math.sin(0.5 * math.pi * frac)
            g_out = math.cos(0.5 * math.pi * frac)
            looped[i] = looped[i] * g_in + buf[n + i] * g_out
        return _normalize_mono(looped, 0.62)

    return _gen_ch("rain_L"), _gen_ch("rain_R")


def synthesize_entry(entry: Dict[str, Any], out_wav: Path) -> None:
    prof = entry.get("synth_profile", {})
    kind = str(prof.get("kind", ""))
    dur = float(entry.get("duration_sec", 0.5))
    eid = str(entry["id"])

    if kind == "gunshot_5layer":
        _write_wav(out_wav, [synth_gunshot_5layer(eid, prof, dur)])
    elif kind == "bolt_cycle":
        _write_wav(out_wav, [synth_bolt_cycle(dur)])
    elif kind == "reload_clip":
        _write_wav(out_wav, [synth_reload_clip(dur)])
    elif kind == "mag_check":
        _write_wav(out_wav, [synth_mag_check(dur)])
    elif kind == "dry_fire":
        _write_wav(out_wav, [synth_dry_fire(dur)])
    elif kind == "shell_drop":
        _write_wav(out_wav, [synth_shell_drop(str(prof.get("surface", "concrete")), dur)])
    elif kind == "footstep":
        _write_wav(out_wav, [synth_footstep(str(prof.get("surface", "mud")), dur)])
    elif kind == "gear_rustle":
        _write_wav(out_wav, [synth_gear_rustle(dur)])
    elif kind == "bullet_crack":
        _write_wav(out_wav, [synth_bullet_crack(dur)])
    elif kind == "impact":
        _write_wav(out_wav, [synth_impact(str(prof.get("surface", "brick")), dur)])
    elif kind == "grenade_bounce":
        _write_wav(out_wav, [synth_grenade_bounce(dur)])
    elif kind == "explosion_grenade":
        _write_wav(out_wav, [synth_explosion(False, dur)])
    elif kind == "explosion_960kg_tnt":
        _write_wav(out_wav, [synth_explosion(True, dur)])
    elif kind == "ee8_radio_french":
        _write_wav(out_wav, [synth_ee8_radio_french(dur)])
    elif kind == "breath_heartbeat":
        _write_wav(out_wav, [synth_breath_heartbeat(dur)])
    elif kind == "rain_ambience":
        l_ch, r_ch = synth_rain_ambience(dur)
        _write_wav(out_wav, [l_ch, r_ch])
    else:
        raise ValueError(f"Unknown synth_profile kind '{kind}' for entry '{eid}'")


# ============================================================================
# 4. Legal CC0 Download / Local Drop-In / Opus Transcode Pipeline
# ============================================================================
def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _ffmpeg_supports_opus() -> Optional[str]:
    ff = shutil.which("ffmpeg")
    if not ff:
        return None
    try:
        r = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5)
        if "libopus" in r.stdout:
            return ff
    except Exception:
        pass
    return None


def _try_fetch_cc0_url(url: str, dest: Path, timeout_sec: float = 10.0) -> bool:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Project54-V3-CC0AudioBuilder/3.0 (+https://mythforge.local)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            if resp.status != 200:
                return False
            data = resp.read(12 * 1024 * 1024)
            if len(data) < 256:
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def _transcode_to_opus(ffmpeg_bin: str, src_path: Path, dst_opus: Path, bitrate_kbps: int = 80) -> bool:
    dst_opus.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src_path),
        "-ar",
        str(SAMPLE_RATE),
        "-c:a",
        "libopus",
        "-b:a",
        f"{bitrate_kbps}k",
        "-vbr",
        "on",
        str(dst_opus),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0 and dst_opus.is_file() and dst_opus.stat().st_size > 128


def build_audio_bank(
    manifest_path: Path,
    output_dir: Path,
    target_format: str = "auto",
    dropin_dir: Optional[Path] = None,
    offline_synth_only: bool = False,
    ir_only: bool = False,
    dry_run: bool = False,
    max_mb: float = 18.0,
) -> Dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ir_entries: List[Dict[str, Any]] = manifest.get("impulse_responses", [])
    sfx_entries: List[Dict[str, Any]] = [] if ir_only else manifest.get("samples", [])
    bitrate_kbps = int(manifest.get("budget", {}).get("target_bitrate_kbps", 80))

    # Legal compliance pre-check
    for group in (ir_entries, sfx_entries):
        for entry in group:
            lic = str(entry.get("license", ""))
            if lic not in APPROVED_LICENSES:
                raise RuntimeError(
                    f"[LEGAL-ABORT] Entry '{entry.get('id')}' has unapproved license '{lic}'. "
                    f"Allowed: {sorted(APPROVED_LICENSES)}"
                )

    ffmpeg_opus = _ffmpeg_supports_opus() if target_format in ("auto", "opus") else None
    use_opus = bool(ffmpeg_opus) and target_format != "wav"
    sfx_ext = ".opus" if use_opus else ".wav"

    if dry_run:
        est_ir_bytes = sum(int(e.get("duration_sec", 1.0) * SAMPLE_RATE * e.get("channels", 2) * 2) for e in ir_entries)
        if use_opus:
            est_sfx_bytes = sum(int(e.get("duration_sec", 0.5) * (bitrate_kbps * 1000 / 8)) for e in sfx_entries)
        else:
            est_sfx_bytes = sum(int(e.get("duration_sec", 0.5) * SAMPLE_RATE * e.get("channels", 1) * 2) for e in sfx_entries)
        est_total_mb = (est_ir_bytes + est_sfx_bytes) / (1024 * 1024)
        summary = {
            "mode": "dry_run",
            "manifest": str(manifest_path),
            "output_dir": str(output_dir),
            "ffmpeg_opus_available": bool(ffmpeg_opus),
            "selected_sfx_format": sfx_ext,
            "impulse_responses_count": len(ir_entries),
            "samples_count": len(sfx_entries),
            "estimated_total_mb": round(est_total_mb, 3),
            "budget_max_mb": max_mb,
            "within_budget": est_total_mb <= max_mb,
            "legal_check": "PASS (100% CC0-1.0 / $0.00)",
        }
        print(json.dumps(summary, indent=2))
        if est_total_mb > max_mb:
            raise RuntimeError(f"Estimated audio bank ({est_total_mb:.2f} MB) exceeds {max_mb} MB budget!")
        return summary

    output_dir.mkdir(parents=True, exist_ok=True)
    bank_index: Dict[str, Any] = {
        "schema_version": "3.0.0",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sample_rate_hz": SAMPLE_RATE,
        "sfx_format": sfx_ext.lstrip("."),
        "ir": {},
        "sfx": {},
    }
    provenance_items: List[Dict[str, Any]] = []
    total_bytes = 0

    # 1. Build Stereo Convolution Impulse Responses (Lossless 48 kHz WAV)
    for ir in ir_entries:
        ir_id = str(ir["id"])
        rel_path = str(ir["rel_path"])
        out_path = output_dir / rel_path
        dur = float(ir.get("duration_sec", 0.72))
        rt60 = float(ir.get("rt60_sec", 0.65))
        if "indoor" in ir_id:
            l_ch, r_ch = synth_ir_indoor_concrete_brick(dur, rt60, SAMPLE_RATE)
        else:
            l_ch, r_ch = synth_ir_outdoor_valley(dur, rt60, SAMPLE_RATE)
        _write_wav(out_path, [l_ch, r_ch], SAMPLE_RATE)
        size_b = out_path.stat().st_size
        total_bytes += size_b
        web_url = f"/audio/{rel_path.replace(os.sep, '/')}"
        bank_index["ir"][ir_id] = web_url
        provenance_items.append({
            "id": ir_id,
            "rel_path": rel_path,
            "origin": "physics_synthesized_stereo_ir",
            "license": ir["license"],
            "source": ir["source"],
            "bytes": size_b,
            "sha256": _sha256_file(out_path),
            "cost_usd": 0.0,
        })
        print(f"[P54-AUDIO-IR] Generated {rel_path} ({size_b / 1024:.1f} KB, RT60={rt60}s)")

    # 2. Build / Fetch / Transcode 5-Layer & Foley SFX Bank
    for entry in sfx_entries:
        sid = str(entry["id"])
        rel_base = str(entry["rel_path_base"])
        tmp_wav = output_dir / f"{rel_base}.wav"
        final_rel = f"{rel_base}{sfx_ext}"
        final_path = output_dir / final_rel
        origin = "physics_synthesized_cc0"

        # Priority A: Local CC0 / Sonniss GDC drop-in file
        fetched_src: Optional[Path] = None
        if dropin_dir and dropin_dir.is_dir():
            cand_exts = (".opus", ".ogg", ".wav") if use_opus else (".wav",)
            for ext in cand_exts:
                cand = dropin_dir / f"{sid}{ext}"
                if cand.is_file():
                    fetched_src = cand
                    origin = f"local_cc0_dropin:{cand.name}"
                    break

        # Priority B: Verified CC0 remote URL (if provided & online allowed)
        if fetched_src is None and not offline_synth_only:
            for url in entry.get("remote_cc0_candidates", []):
                dl_tmp = output_dir / f"{rel_base}.dl.tmp"
                if _try_fetch_cc0_url(str(url), dl_tmp):
                    fetched_src = dl_tmp
                    origin = f"remote_cc0:{url}"
                    break

        # Priority C: Deterministic Physics-Modeled CC0 Synthesis (zero fail!)
        if fetched_src is None:
            synthesize_entry(entry, tmp_wav)
            fetched_src = tmp_wav

        if use_opus and ffmpeg_opus:
            if fetched_src.suffix.lower() == ".opus":
                final_path.parent.mkdir(parents=True, exist_ok=True)
                if fetched_src.resolve() != final_path.resolve():
                    shutil.copy2(fetched_src, final_path)
            else:
                ok = _transcode_to_opus(ffmpeg_opus, fetched_src, final_path, bitrate_kbps)
                if not ok:
                    final_rel = f"{rel_base}.wav"
                    final_path = tmp_wav
                    if fetched_src != tmp_wav:
                        shutil.copy2(fetched_src, tmp_wav)
            if tmp_wav.is_file() and final_path != tmp_wav:
                tmp_wav.unlink(missing_ok=True)
            if fetched_src.name.endswith(".dl.tmp"):
                fetched_src.unlink(missing_ok=True)
        else:
            if fetched_src != final_path:
                final_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fetched_src, final_path)
                if fetched_src.name.endswith(".dl.tmp"):
                    fetched_src.unlink(missing_ok=True)

        size_b = final_path.stat().st_size
        total_bytes += size_b
        web_url = f"/audio/{final_rel.replace(os.sep, '/')}"
        bank_index["sfx"][sid] = web_url
        provenance_items.append({
            "id": sid,
            "rel_path": final_rel,
            "fmod_event": entry.get("fmod_event", ""),
            "origin": origin,
            "license": entry["license"],
            "source": entry["source"],
            "bytes": size_b,
            "sha256": _sha256_file(final_path),
            "cost_usd": 0.0,
        })

    total_mb = total_bytes / (1024 * 1024)
    if total_mb > max_mb:
        raise RuntimeError(f"[BUDGET-ABORT] Audio bank size {total_mb:.2f} MB exceeds hard cap {max_mb:.2f} MB!")

    bank_index["total_bytes"] = total_bytes
    bank_index["total_mb"] = round(total_mb, 3)
    (output_dir / "bank_index.json").write_text(json.dumps(bank_index, indent=2), encoding="utf-8")

    provenance = {
        "schema_version": "3.0.0",
        "project": "Project: 54",
        "generated_utc": bank_index["generated_utc"],
        "commercial_steam_safe": True,
        "total_cost_usd": 0.0,
        "total_bytes": total_bytes,
        "total_mb": round(total_mb, 3),
        "budget_max_mb": max_mb,
        "items_count": len(provenance_items),
        "items": provenance_items,
    }
    (output_dir / "PROVENANCE_AUDIO_V3.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    print(
        f"[P54-AUDIO-OK] Built {len(provenance_items)} CC0 audio assets ({total_mb:.2f} MB <= {max_mb:.1f} MB) -> {output_dir}"
    )
    return provenance


def main() -> None:
    parser = argparse.ArgumentParser(description="Project: 54 v3 CC0 Spatial Audio Bank & Stereo IR Builder ($0.00)")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to sfx-manifest-v3.json")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Output directory served at /audio/")
    parser.add_argument("--format", choices=["auto", "opus", "wav"], default="auto", help="SFX output codec (IRs stay WAV)")
    parser.add_argument("--dropin-dir", type=Path, default=None, help="Optional local directory of CC0/Sonniss WAV/Opus drop-ins")
    parser.add_argument("--offline-synth-only", action="store_true", help="Skip remote URL fetches and build deterministic physics CC0 audio")
    parser.add_argument("--ir-only", action="store_true", help="Generate only the stereo Indoor/Outdoor Impulse Response WAV files")
    parser.add_argument("--max-mb", type=float, default=18.0, help="Hard runtime bank budget ceiling in MB (default: 18.0)")
    parser.add_argument("--dry-run", action="store_true", help="Validate manifest licenses & estimate bank size without writing files")
    args = parser.parse_args()

    build_audio_bank(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
        target_format=args.format,
        dropin_dir=args.dropin_dir,
        offline_synth_only=args.offline_synth_only,
        ir_only=args.ir_only,
        dry_run=args.dry_run,
        max_mb=args.max_mb,
    )


if __name__ == "__main__":
    main()
