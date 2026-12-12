"""
Photogrammetry PBR Texture & Height/POM Map Loader for Project: 54 Cloud GPU Server.
Loads the 21 verified Poly Haven CC0 scans from docs/demo/assets/pbr/ (local $0)
and optionally upgrades to 2K scans on Cloud GPUs (Kaggle T4 x2 / Colab T4 16GB VRAM).
Derives true displacement/height maps into normal-map Alpha channel for 12-step POM!
"""
from __future__ import annotations

import math
import urllib.request
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
LOCAL_PBR_DIR = ROOT / "docs" / "demo" / "assets" / "pbr"
CLOUD_CACHE_DIR = Path(__file__).resolve().parent / "cache_pbr_2k"

POLYHAVEN_SETS = [
    "brick_wall_04",
    "brown_mud_02",
    "brown_mud_03",
    "brown_planks_04",
    "cobblestone_floor_02",
    "hessian_230",
    "bark_brown_02",
]


def _maybe_download_2k(name: str, suffix: str, allow_cloud_2k: bool) -> Path | None:
    # Local 1K Poly Haven scans are stored as <name>_diff.jpg / <name>_nor.jpg / <name>_rough.jpg
    local_suffix = "nor" if suffix == "nor_gl" else suffix
    local_1k = LOCAL_PBR_DIR / f"{name}_{local_suffix}.jpg"
    if allow_cloud_2k:
        CLOUD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cached_2k = CLOUD_CACHE_DIR / f"{name}_{suffix}_2k.jpg"
        if cached_2k.exists() and cached_2k.stat().st_size > 10_000:
            return cached_2k
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{name}/{name}_{suffix}_2k.jpg"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Project54CloudServer/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
                if len(data) > 10_000:
                    cached_2k.write_bytes(data)
                    return cached_2k
        except Exception:
            pass
    return local_1k if local_1k.exists() else None


def _derive_height_from_albedo_and_normal(diff_rgb: np.ndarray, nor_rgb: np.ndarray) -> np.ndarray:
    """Synthesizes a smooth physical heightmap [0..255] for 12-step Parallax Occlusion Mapping."""
    lum = (0.299 * diff_rgb[:, :, 0] + 0.587 * diff_rgb[:, :, 1] + 0.114 * diff_rgb[:, :, 2]) / 255.0
    nz = np.clip((nor_rgb[:, :, 2].astype(np.float32) / 255.0) * 2.0 - 1.0, 0.0, 1.0)
    # Multi-scale contrast preserves brick mortar pits and mud ridges cleanly
    img_lum = Image.fromarray((np.clip(lum, 0.0, 1.0) * 255.0).astype(np.uint8), mode="L")
    blur_wide = np.asarray(img_lum.filter(ImageFilter.GaussianBlur(radius=9)), dtype=np.float32) / 255.0
    blur_fine = np.asarray(img_lum.filter(ImageFilter.GaussianBlur(radius=2)), dtype=np.float32) / 255.0
    h = 0.52 + (blur_fine - blur_wide) * 1.45 + (lum - 0.5) * 0.45 + (nz - 0.85) * 0.65
    h = np.clip(h, 0.02, 0.98)
    return (h * 255.0).astype(np.uint8)


def _load_image_rgb(path: Path, max_dim: int) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if max(im.size) > max_dim:
        im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.uint8)


def _generate_colonial_plaster(size: int = 512) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Weathered 1946 Hanoi ochre lime plaster with damp base moss & peeling brick patches."""
    rng = np.random.default_rng(19461219)
    y = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]

    # Periodic multi-octave value noise
    noise = np.zeros((size, size), dtype=np.float32)
    for oct_i, freq in enumerate([4, 8, 16, 32, 64]):
        grid = rng.uniform(0.0, 1.0, (freq, freq)).astype(np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC)
        noise += (np.asarray(im, dtype=np.float32) / 255.0) * (0.5 ** oct_i)
    noise = (noise - noise.min()) / max(1e-5, (noise.max() - noise.min()))

    # Ochre colonial plaster RGB + damp dark moss along bottom & top eaves
    damp_bot = np.exp(-y * 5.2) * (0.45 + 0.55 * noise)
    damp_top = np.exp(-(1.0 - y) * 6.5) * (0.35 + 0.65 * noise)
    rain_streak = np.sin(x * math.pi * 24.0 + noise * 4.5) * 0.5 + 0.5
    streak_mask = damp_top * (0.4 + 0.6 * rain_streak)

    r = 0.66 - 0.18 * noise - 0.34 * damp_bot - 0.22 * streak_mask
    g = 0.57 - 0.16 * noise - 0.26 * damp_bot - 0.20 * streak_mask
    b = 0.37 - 0.12 * noise - 0.19 * damp_bot - 0.15 * streak_mask

    # Exposed weathered brick patches where noise peaks
    brick_mask = np.clip((noise - 0.72) * 8.0, 0.0, 1.0)
    brick_row = ((y * 18.0) % 1.0)
    brick_col = ((x * 9.0 + (np.floor(y * 18.0) % 2) * 0.5) % 1.0)
    mortar = ((brick_row < 0.11) | (brick_col < 0.06)).astype(np.float32)
    br_r = 0.42 * (1.0 - mortar) + 0.25 * mortar
    br_g = 0.22 * (1.0 - mortar) + 0.23 * mortar
    br_b = 0.16 * (1.0 - mortar) + 0.20 * mortar

    r = r * (1.0 - brick_mask) + br_r * brick_mask
    g = g * (1.0 - brick_mask) + br_g * brick_mask
    b = b * (1.0 - brick_mask) + br_b * brick_mask

    diff = np.stack([np.clip(r, 0.04, 0.92), np.clip(g, 0.04, 0.90), np.clip(b, 0.03, 0.85)], axis=-1)
    diff_u8 = (diff * 255.0).astype(np.uint8)

    height = np.clip(0.70 - 0.35 * brick_mask - 0.18 * brick_mask * mortar + (noise - 0.5) * 0.20, 0.05, 0.98)
    gx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    gy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -gx * 5.5
    ny = -gy * 5.5
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nor_rgba = np.stack([
        ((nx / nlen) * 0.5 + 0.5) * 255.0,
        ((ny / nlen) * 0.5 + 0.5) * 255.0,
        ((nz / nlen) * 0.5 + 0.5) * 255.0,
        height * 255.0,
    ], axis=-1).astype(np.uint8)

    rough = np.clip(0.84 - 0.28 * damp_bot - 0.12 * streak_mask + 0.08 * brick_mask, 0.35, 0.96)
    ao = np.clip(1.0 - 0.30 * brick_mask * mortar - 0.22 * damp_bot, 0.35, 1.0)
    wet = np.clip(damp_bot * 0.85 + streak_mask * 0.45, 0.0, 0.90)
    orm_u8 = np.stack([ao * 255.0, rough * 255.0, np.zeros_like(rough), wet * 255.0], axis=-1).astype(np.uint8)
    return diff_u8, nor_rgba, orm_u8


def _height_to_normal_rgba(height_01: np.ndarray, strength: float = 4.5) -> np.ndarray:
    gx = np.roll(height_01, -1, axis=1) - np.roll(height_01, 1, axis=1)
    gy = np.roll(height_01, -1, axis=0) - np.roll(height_01, 1, axis=0)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([
        ((nx / nlen) * 0.5 + 0.5) * 255.0,
        ((ny / nlen) * 0.5 + 0.5) * 255.0,
        ((nz / nlen) * 0.5 + 0.5) * 255.0,
        np.clip(height_01, 0.0, 1.0) * 255.0,
    ], axis=-1).astype(np.uint8)


def _generate_gunmetal_and_walnut(size: int = 256) -> Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(19540507)
    y = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]

    # Authentic dark parkerized blued WWII gunmetal steel with subtle brushed normal map!
    brush = rng.normal(0.0, 0.07, (size, size)).astype(np.float32)
    brush_s = np.asarray(Image.fromarray(((np.clip(brush + 0.5, 0, 1)) * 255).astype(np.uint8)).resize((size, size // 5)).resize((size, size)), dtype=np.float32) / 255.0
    scratches = np.clip((rng.uniform(0.0, 1.0, (size, size)).astype(np.float32) - 0.985) * 28.0, 0.0, 1.0)
    m_h = np.clip(0.5 + (brush_s - 0.5) * 0.35 - scratches * 0.16, 0.12, 0.90)
    m_diff = np.stack([
        0.048 + 0.024 * brush_s + 0.036 * scratches,
        0.052 + 0.024 * brush_s + 0.036 * scratches,
        0.062 + 0.028 * brush_s + 0.040 * scratches,
    ], axis=-1)
    m_nor = _height_to_normal_rgba(m_h, strength=1.65)
    m_orm = np.stack([
        np.full((size, size), 225, dtype=np.uint8),
        (np.clip(0.48 + 0.18 * (1.0 - brush_s) - 0.18 * scratches, 0.34, 0.68) * 255).astype(np.uint8),
        np.full((size, size), 185, dtype=np.uint8),
        np.full((size, size), 35, dtype=np.uint8),
    ], axis=-1)

    # Dark battle-scarred oiled WWII walnut stock (longitudinal grain along barrel axis, ZERO zebra rings!)
    grain = np.sin((x * 16.0 + np.sin(y * 4.0 + x * 2.5) * 0.75) * math.pi) * 0.5 + 0.5
    grain = 0.48 * grain + 0.52 * brush_s
    w_h = np.clip(0.5 + (grain - 0.5) * 0.28 - scratches * 0.14, 0.15, 0.90)
    w_diff = np.stack([0.20 + 0.085 * grain, 0.105 + 0.048 * grain, 0.055 + 0.026 * grain], axis=-1)
    w_nor = _height_to_normal_rgba(w_h, strength=1.15)
    w_orm = np.stack([
        np.full((size, size), 232, dtype=np.uint8),
        (np.clip(0.54 + 0.16 * (1.0 - grain), 0.44, 0.74) * 255).astype(np.uint8),
        np.zeros((size, size), dtype=np.uint8),
        np.full((size, size), 20, dtype=np.uint8),
    ], axis=-1)

    # Weathered olive-khaki Viet Minh cotton twill uniform cloth (fine natural weave, zero chunky ribs!)
    folds = np.sin(x * 5.0 + np.sin(y * 4.0) * 1.1) * 0.5 + 0.5
    weave = ((np.sin(x * size * 2.2) * np.sin(y * size * 2.2)) * 0.5 + 0.5) * 0.10
    c_h = np.clip(0.48 + 0.18 * folds + weave + (brush_s - 0.5) * 0.14, 0.15, 0.90)
    c_diff = np.stack([0.24 + 0.07 * c_h, 0.26 + 0.07 * c_h, 0.17 + 0.05 * c_h], axis=-1)
    c_nor = _height_to_normal_rgba(c_h, strength=1.25)
    c_orm = np.stack([
        (np.clip(0.84 + 0.16 * folds, 0.72, 1.0) * 255).astype(np.uint8),
        np.full((size, size), 236, dtype=np.uint8),
        np.zeros((size, size), dtype=np.uint8),
        np.full((size, size), 25, dtype=np.uint8),
    ], axis=-1)

    # Weathered 1946 Hanoi accented Vietnamese wooden shophouse sign
    s_img = Image.new("RGB", (512, 256), (42, 54, 46))
    dr = ImageDraw.Draw(s_img)
    for slat in range(0, 256, 16):
        dr.rectangle([0, slat, 512, slat + 12], fill=(34 + (slat % 10), 50 + (slat % 9), 40))
        dr.line([0, slat + 13, 512, slat + 13], fill=(16, 22, 18), width=2)
    dr.rectangle([20, 24, 492, 232], outline=(158, 140, 102), width=4)
    try:
        font_lg = ImageFont.truetype("segoeui.ttf", 38)
        font_sm = ImageFont.truetype("segoeui.ttf", 22)
    except Exception:
        try:
            font_lg = ImageFont.truetype("arial.ttf", 38)
            font_sm = ImageFont.truetype("arial.ttf", 22)
        except Exception:
            font_lg = ImageFont.load_default()
            font_sm = ImageFont.load_default()
    dr.text((54, 70), "HÀNG ĐÀO · TƠ LỤA", fill=(198, 180, 132), font=font_lg)
    dr.text((104, 138), "HIỆU THUỐC BẮC · 1946", fill=(166, 150, 110), font=font_sm)
    s_arr = np.asarray(s_img, dtype=np.uint8)
    s_nor = np.full((256, 512, 4), [128, 128, 255, 135], dtype=np.uint8)
    s_orm = np.full((256, 512, 4), [220, 215, 0, 40], dtype=np.uint8)

    return {
        "gunmetal": ((np.clip(m_diff, 0, 1) * 255).astype(np.uint8), m_nor, m_orm),
        "walnut": ((np.clip(w_diff, 0, 1) * 255).astype(np.uint8), w_nor, w_orm),
        "cloth_vm": ((np.clip(c_diff, 0, 1) * 255).astype(np.uint8), c_nor, c_orm),
        "shophouse_sign": (s_arr, s_nor, s_orm),
    }


def load_material_library(allow_cloud_2k: bool = False, max_dim: int = 1024) -> Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """
    Returns dict: mat_name -> (albedo_rgb_u8, normal_height_rgba_u8, orm_wet_rgba_u8)
      - normal_height_rgba: RGB = tangent-space normal, A = POM height [0..255]
      - orm_wet_rgba:       R = AO, G = Roughness, B = Metallic, A = Wetness/Puddle mask
    """
    lib: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    for name in POLYHAVEN_SETS:
        p_diff = _maybe_download_2k(name, "diff", allow_cloud_2k)
        p_nor = _maybe_download_2k(name, "nor_gl", allow_cloud_2k)
        p_rough = _maybe_download_2k(name, "rough", allow_cloud_2k)

        if p_diff and p_nor and p_rough:
            diff = _load_image_rgb(p_diff, max_dim)
            nor = _load_image_rgb(p_nor, max_dim)
            rough_rgb = _load_image_rgb(p_rough, max_dim)
            if nor.shape[:2] != diff.shape[:2]:
                nor = np.asarray(Image.fromarray(nor).resize((diff.shape[1], diff.shape[0])), dtype=np.uint8)
            if rough_rgb.shape[:2] != diff.shape[:2]:
                rough_rgb = np.asarray(Image.fromarray(rough_rgb).resize((diff.shape[1], diff.shape[0])), dtype=np.uint8)

            h = _derive_height_from_albedo_and_normal(diff, nor)
            nor_rgba = np.dstack([nor, h])
            rough_g = rough_rgb[:, :, 0]
            # Derive micro-AO from height cavities and wetness from low troughs
            ao = np.clip(0.55 + (h.astype(np.float32) / 255.0) * 0.45, 0.35, 1.0)
            is_wet_mat = name in ("brown_mud_02", "brown_mud_03", "cobblestone_floor_02")
            wet_base = 0.72 if is_wet_mat else 0.18
            # Puddles form in low height basins!
            puddle = np.clip((0.52 - h.astype(np.float32) / 255.0) * 3.8, 0.0, 1.0) if is_wet_mat else np.zeros_like(ao)
            wet = np.clip(wet_base * 0.45 + puddle * 0.85, 0.0, 0.96)
            orm_rgba = np.dstack([
                (ao * 255.0).astype(np.uint8),
                rough_g,
                np.zeros_like(rough_g),
                (wet * 255.0).astype(np.uint8),
            ])
            lib[name] = (diff, nor_rgba, orm_rgba)

    # Colonial weathered plaster & hero weapon/uniform PBR sets
    lib["colonial_plaster"] = _generate_colonial_plaster(512)
    lib.update(_generate_gunmetal_and_walnut(256))

    # Material aliases for semantic scene roles
    if "brown_mud_03" in lib:
        d, n, o = lib["brown_mud_03"]
        # Authentic dark wet earthy Dien Bien Phu mud (zero raw-meat orange saturation!)
        clay = d.astype(np.float32)
        clay[:, :, 0] = np.clip(clay[:, :, 0] * 0.66, 0, 255)
        clay[:, :, 1] = np.clip(clay[:, :, 1] * 0.56, 0, 255)
        clay[:, :, 2] = np.clip(clay[:, :, 2] * 0.48, 0, 255)
        # Keep mud matte-damp (roughness >= 0.42) so it never looks like glossy lava!
        o_mud = o.copy()
        o_mud[:, :, 1] = np.maximum(o_mud[:, :, 1], 115)
        lib["red_clay_trench"] = (clay.astype(np.uint8), n, o_mud)
    if "brick_wall_04" in lib:
        d, n, o = lib["brick_wall_04"]
        # Soot-darkened humid underground bunker brick
        dark = np.clip(d.astype(np.float32) * 0.56, 0, 255).astype(np.uint8)
        lib["bunker_brick"] = (dark, n, o)

    return lib
