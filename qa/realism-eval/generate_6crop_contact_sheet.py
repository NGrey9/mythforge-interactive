#!/usr/bin/env python3
"""
Project: 54 — V3 6-Crop 1:1 Uncompressed Macro Contact Sheet & Pixel Sanity Auditor
===================================================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)

Extracts 6 paired side-by-side macro crops (CONCEPT left vs V3 RENDER right, >= 384x384
per tile; strictly native 1:1 pixels at 1080p+, clean LANCZOS upscale only when source
height < 1080p) into a single lossless Contact Sheet PNG, and computes objective
anti-plastic / anti-crush / anti-clip pixel metrics on the raw native render pixels:
  - mean_luma (Rec.709, [0..1])
  - dark_crush_pct (luma < 0.04) & deep_black_pct (luma < 0.015)
  - white_clip_pct (luma > 0.98)
  - laplacian_sharpness_var (3x3 discrete Laplacian variance on [0..255] luma)
  - laplacian_ratio_vs_concept (detects OIDN smear / 36mm DoF blur / smooth plastic)

Flags:
  - DARK_CRUSH_FAIL    : dark_crush_pct > 65% (or deep_black_pct > 40%) on 1P sleeve/hand crop
  - WHITE_CLIP_FAIL    : white_clip_pct > 15% on lantern/flare crop (or > 25% on general crop)
  - SMOOTH_PLASTIC_WARN: laplacian_sharpness_var < 260.0 or laplacian_ratio_vs_concept < 0.25
  - DARK_CRUSH_WARN    : dark_crush_pct > 25% or deep_black_pct > 15% on 1P sleeve/hand crop

Zero commercial IP violations. Zero paid dependencies ($0.00).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

try:
    import numpy as np  # type: ignore

    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


@dataclass(frozen=True)
class CropSpec:
    crop_id: str
    title: str
    role: str  # 1p_hands_weapon | 3p_soldier | architecture | organic_props | lantern_flare_props | wetness_vfx_sky
    cx: float  # normalized center X [0..1]
    cy: float  # normalized center Y [0..1]
    h_frac: float  # square side as fraction of image height [0..1]


PRESETS: Dict[str, List[CropSpec]] = {
    "hill_a1_shot1": [
        CropSpec(
            crop_id="Crop1_1P_Hands_MosinM44",
            title="1P Hands, Sleeve & Mosin-Nagant M44 Receiver/Bolt",
            role="1p_hands_weapon",
            cx=0.68,
            cy=0.78,
            h_frac=0.44,
        ),
        CropSpec(
            crop_id="Crop2_3P_Soldier_Uniform",
            title="3P Kneeling Soldier Uniform, Helmet & Sandbags",
            role="3p_soldier",
            cx=0.59,
            cy=0.52,
            h_frac=0.34,
        ),
        CropSpec(
            crop_id="Crop3_Bunker_Concrete_Threshold",
            title="Bunker Concrete Doorway Spalling & Rubble Threshold",
            role="architecture",
            cx=0.35,
            cy=0.64,
            h_frac=0.40,
        ),
        CropSpec(
            crop_id="Crop4_Sandbags_BanyanStump",
            title="Charred Banyan Stump Roots & Sandbag Breastwork",
            role="organic_props",
            cx=0.46,
            cy=0.44,
            h_frac=0.38,
        ),
        CropSpec(
            crop_id="Crop5_HeroProps_Lantern_Radio",
            title="Ammo Crate, Hurricane Lantern, EE-8 Phone & Stick Grenade",
            role="lantern_flare_props",
            cx=0.125,
            cy=0.78,
            h_frac=0.44,
        ),
        CropSpec(
            crop_id="Crop6_WetMud_Flag_Sky",
            title="Bunker Floor Puddles, Red Laterite Mud Slope & 1954 Flag",
            role="wetness_vfx_sky",
            cx=0.49,
            cy=0.54,
            h_frac=0.64,
        ),
    ],
    "hanoi_shot3": [
        CropSpec(
            crop_id="Crop1_1P_Hands_StenMk2",
            title="1P Hands, Sleeve & Sten Mk II Receiver",
            role="1p_hands_weapon",
            cx=0.68,
            cy=0.78,
            h_frac=0.44,
        ),
        CropSpec(
            crop_id="Crop2_3P_Defender_Barricade",
            title="3P Kneeling Tu Ve Defender & Barricade",
            role="3p_soldier",
            cx=0.38,
            cy=0.62,
            h_frac=0.36,
        ),
        CropSpec(
            crop_id="Crop3_M8_Greyhound_Approach",
            title="M8 Greyhound Armored Car & French Escorts",
            role="organic_props",
            cx=0.49,
            cy=0.49,
            h_frac=0.32,
        ),
        CropSpec(
            crop_id="Crop4_Hanoi_Shophouse_Signage",
            title="Colonial Shophouse Shutters, Plaster & Wood Sign",
            role="architecture",
            cx=0.14,
            cy=0.38,
            h_frac=0.42,
        ),
        CropSpec(
            crop_id="Crop5_Fire_Smoke_Barrels",
            title="Barricade Fire, Smoke Plume & Oil Drums",
            role="lantern_flare_props",
            cx=0.61,
            cy=0.57,
            h_frac=0.36,
        ),
        CropSpec(
            crop_id="Crop6_Wet_Cobblestone_TramRails",
            title="Wet Cobblestones, Tram Rails & Fire Specular",
            role="wetness_vfx_sky",
            cx=0.44,
            cy=0.80,
            h_frac=0.40,
        ),
    ],
    "hanoi_shot4": [
        CropSpec(
            crop_id="Crop1_1P_Hands_StenMk2",
            title="1P Hands, Sleeve & Sten Mk II Receiver",
            role="1p_hands_weapon",
            cx=0.66,
            cy=0.77,
            h_frac=0.46,
        ),
        CropSpec(
            crop_id="Crop2_Wall_Breach_Brick_Layers",
            title="Multi-Layer Brick Wall Breach & Mortar Thickness",
            role="architecture",
            cx=0.38,
            cy=0.43,
            h_frac=0.44,
        ),
        CropSpec(
            crop_id="Crop3_Breach_View_M8_Soldier",
            title="Through-Breach M8 Greyhound & Kneeling French Soldier",
            role="3p_soldier",
            cx=0.39,
            cy=0.47,
            h_frac=0.30,
        ),
        CropSpec(
            crop_id="Crop4_Floor_Rubble_Debris",
            title="Interior Brick & Plaster Rubble Transition Pile",
            role="organic_props",
            cx=0.43,
            cy=0.80,
            h_frac=0.38,
        ),
        CropSpec(
            crop_id="Crop5_HeroProps_Lantern_Crate",
            title="Hurricane Lantern, Stick Grenade, Crate & Chair",
            role="lantern_flare_props",
            cx=0.19,
            cy=0.76,
            h_frac=0.44,
        ),
        CropSpec(
            crop_id="Crop6_Window_Rain_Shophouse",
            title="Shuttered Window, Exterior Rain & Shophouse Facade",
            role="wetness_vfx_sky",
            cx=0.81,
            cy=0.42,
            h_frac=0.44,
        ),
    ],
}


def detect_preset(preset_arg: str, concept_path: Path, render_path: Path) -> str:
    if preset_arg != "auto":
        if preset_arg not in PRESETS:
            raise ValueError(f"Unknown preset '{preset_arg}'. Allowed: {sorted(PRESETS.keys())}")
        return preset_arg
    hay = f"{concept_path.name} {render_path.name}".lower()
    if any(tok in hay for tok in ("shot4", "shot_4", "wall_breach", "breach")):
        return "hanoi_shot4"
    if any(tok in hay for tok in ("shot3", "shot_3", "hang_dao", "blackout", "street")):
        return "hanoi_shot3"
    return "hill_a1_shot1"


def compute_crop_metrics_numpy(rgb_crop: Image.Image) -> Dict[str, float]:
    arr = np.asarray(rgb_crop, dtype=np.float32) / 255.0
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    l255 = luma * 255.0
    if l255.shape[0] >= 3 and l255.shape[1] >= 3:
        lap = (
            -4.0 * l255[1:-1, 1:-1]
            + l255[:-2, 1:-1]
            + l255[2:, 1:-1]
            + l255[1:-1, :-2]
            + l255[1:-1, 2:]
        )
        lap_var = float(lap.var())
    else:
        lap_var = 0.0

    return {
        "mean_luma": round(float(luma.mean()), 4),
        "dark_crush_pct": round(float((luma < 0.04).mean() * 100.0), 2),
        "deep_black_pct": round(float((luma < 0.015).mean() * 100.0), 2),
        "white_clip_pct": round(float((luma > 0.98).mean() * 100.0), 2),
        "laplacian_sharpness_var": round(lap_var, 2),
    }


def compute_crop_metrics_pure(rgb_crop: Image.Image) -> Dict[str, float]:
    w, h = rgb_crop.size
    pixels = list(rgb_crop.getdata())
    n = len(pixels)
    if n == 0:
        return {
            "mean_luma": 0.0,
            "dark_crush_pct": 0.0,
            "deep_black_pct": 0.0,
            "white_clip_pct": 0.0,
            "laplacian_sharpness_var": 0.0,
        }

    luma_flat: List[float] = []
    dark = 0
    deep = 0
    white = 0
    s_luma = 0.0
    for r, g, b in pixels:
        y = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
        luma_flat.append(y * 255.0)
        s_luma += y
        if y < 0.04:
            dark += 1
        if y < 0.015:
            deep += 1
        if y > 0.98:
            white += 1

    lap_vals: List[float] = []
    if w >= 3 and h >= 3:
        for row in range(1, h - 1):
            base = row * w
            for col in range(1, w - 1):
                idx = base + col
                v = (
                    -4.0 * luma_flat[idx]
                    + luma_flat[idx - w]
                    + luma_flat[idx + w]
                    + luma_flat[idx - 1]
                    + luma_flat[idx + 1]
                )
                lap_vals.append(v)
        mean_lap = sum(lap_vals) / len(lap_vals)
        lap_var = sum((v - mean_lap) ** 2 for v in lap_vals) / len(lap_vals)
    else:
        lap_var = 0.0

    return {
        "mean_luma": round(s_luma / n, 4),
        "dark_crush_pct": round(dark * 100.0 / n, 2),
        "deep_black_pct": round(deep * 100.0 / n, 2),
        "white_clip_pct": round(white * 100.0 / n, 2),
        "laplacian_sharpness_var": round(lap_var, 2),
    }


def compute_crop_metrics(rgb_crop: Image.Image) -> Dict[str, float]:
    if HAS_NUMPY:
        return compute_crop_metrics_numpy(rgb_crop)
    return compute_crop_metrics_pure(rgb_crop)


def evaluate_flags(
    spec: CropSpec,
    render_m: Dict[str, float],
    concept_m: Dict[str, float],
) -> Tuple[List[str], str, float]:
    flags: List[str] = []
    concept_lap = concept_m["laplacian_sharpness_var"]
    render_lap = render_m["laplacian_sharpness_var"]
    lap_ratio = round(render_lap / max(concept_lap, 1e-6), 4)

    # 1. Dark crush checks (P0 fail on 1P sleeve/hand crush > 65% or deep black > 40%)
    if spec.role == "1p_hands_weapon":
        if render_m["dark_crush_pct"] > 65.0 or render_m["deep_black_pct"] > 40.0:
            flags.append("DARK_CRUSH_FAIL")
        elif render_m["dark_crush_pct"] > 25.0 or render_m["deep_black_pct"] > 15.0:
            flags.append("DARK_CRUSH_WARN")
    else:
        if render_m["dark_crush_pct"] > 80.0:
            flags.append("DARK_CRUSH_FAIL")

    # 2. White clip checks (P0 fail if clipped white > 15% on lantern/flare crop)
    if spec.role == "lantern_flare_props":
        if render_m["white_clip_pct"] > 15.0:
            flags.append("WHITE_CLIP_FAIL")
        elif render_m["white_clip_pct"] > 5.0:
            flags.append("WHITE_CLIP_WARN")
    else:
        if render_m["white_clip_pct"] > 25.0:
            flags.append("WHITE_CLIP_FAIL")
        elif render_m["white_clip_pct"] > 12.0:
            flags.append("WHITE_CLIP_WARN")

    # 3. Smooth plastic / 36mm DoF blur / OIDN-smear detection via Laplacian variance
    if render_lap < 260.0 or (concept_lap >= 400.0 and lap_ratio < 0.25):
        flags.append("SMOOTH_PLASTIC_WARN")
        if render_lap < 120.0 and concept_lap >= 400.0 and lap_ratio < 0.12:
            flags.append("SEVERE_BLUR_OR_PLASTIC_SMEAR")

    has_fail = any(f.endswith("_FAIL") for f in flags)
    has_warn = len(flags) > 0 and not has_fail
    status = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")
    return flags, status, lap_ratio


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/consola.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def extract_square_box(
    img_w: int, img_h: int, cx: float, cy: float, side_px: int
) -> Tuple[int, int, int, int]:
    side = max(16, min(side_px, img_w, img_h))
    x0 = int(round(cx * img_w - side / 2.0))
    y0 = int(round(cy * img_h - side / 2.0))
    x0 = max(0, min(img_w - side, x0))
    y0 = max(0, min(img_h - side, y0))
    return (x0, y0, x0 + side, y0 + side)


def generate_contact_sheet(
    concept_path: Path,
    render_path: Path,
    out_png: Path,
    metrics_out: Path,
    preset_arg: str = "auto",
    requested_tile_size: int = 384,
) -> Dict[str, Any]:
    if not concept_path.is_file():
        raise FileNotFoundError(f"Concept reference not found: {concept_path}")
    if not render_path.is_file():
        raise FileNotFoundError(f"Render image not found: {render_path}")

    tile_size = max(384, int(requested_tile_size))
    preset = detect_preset(preset_arg, concept_path, render_path)
    specs = PRESETS[preset]

    concept_im = Image.open(concept_path).convert("RGB")
    render_im = Image.open(render_path).convert("RGB")
    cw, ch = concept_im.size
    rw, rh = render_im.size
    is_1080p_plus = rh >= 1080

    # At 1080p+, enforce strictly native 1:1 crop tiles (no upscale, no downscale)
    if is_1080p_plus and requested_tile_size <= 384:
        tile_size = 448

    crop_records: List[Dict[str, Any]] = []
    paired_tiles: List[Tuple[CropSpec, Image.Image, Image.Image, Dict[str, Any]]] = []

    for spec in specs:
        if is_1080p_plus:
            # Strict 1:1 native pixel window on render at 1080p+
            render_side = min(tile_size, rw, rh)
            r_box = extract_square_box(rw, rh, spec.cx, spec.cy, render_side)
            r_native = render_im.crop(r_box)
            upscaled = False
            upscale_factor = 1.0
            r_tile = r_native if r_native.size == (tile_size, tile_size) else r_native.resize(
                (tile_size, tile_size), Image.Resampling.LANCZOS
            )
            # Align concept crop to exact same normalized bounding box
            nx0, ny0, nx1, ny1 = r_box[0] / rw, r_box[1] / rh, r_box[2] / rw, r_box[3] / rh
            c_box = (
                int(round(nx0 * cw)),
                int(round(ny0 * ch)),
                max(int(round(nx0 * cw)) + 16, int(round(nx1 * cw))),
                max(int(round(ny0 * ch)) + 16, int(round(ny1 * ch))),
            )
            c_native = concept_im.crop(c_box)
            c_tile = c_native.resize((tile_size, tile_size), Image.Resampling.LANCZOS)
        else:
            # Source < 1080p: extract ROI at native resolution, compute metrics raw, then clean upscale
            render_side = int(round(spec.h_frac * rh))
            r_box = extract_square_box(rw, rh, spec.cx, spec.cy, render_side)
            r_native = render_im.crop(r_box)
            actual_r_side = r_native.size[0]
            upscaled = actual_r_side < tile_size
            upscale_factor = round(tile_size / max(actual_r_side, 1), 3)
            r_tile = (
                r_native
                if r_native.size == (tile_size, tile_size)
                else r_native.resize((tile_size, tile_size), Image.Resampling.LANCZOS)
            )

            concept_side = int(round(spec.h_frac * ch))
            c_box = extract_square_box(cw, ch, spec.cx, spec.cy, concept_side)
            c_native = concept_im.crop(c_box)
            c_tile = (
                c_native
                if c_native.size == (tile_size, tile_size)
                else c_native.resize((tile_size, tile_size), Image.Resampling.LANCZOS)
            )

        # Compute objective metrics strictly on RAW NATIVE crops (before any upscale!)
        render_m = compute_crop_metrics(r_native)
        concept_m = compute_crop_metrics(c_native)
        flags, status, lap_ratio = evaluate_flags(spec, render_m, concept_m)

        rec: Dict[str, Any] = {
            "crop_id": spec.crop_id,
            "title": spec.title,
            "role": spec.role,
            "bbox_norm_render": [
                round(r_box[0] / rw, 4),
                round(r_box[1] / rh, 4),
                round(r_box[2] / rw, 4),
                round(r_box[3] / rh, 4),
            ],
            "native_render_crop_px": list(r_native.size),
            "native_concept_crop_px": list(c_native.size),
            "output_tile_px": [tile_size, tile_size],
            "upscaled": upscaled,
            "upscale_factor": upscale_factor,
            "render_metrics": render_m,
            "concept_metrics": concept_m,
            "laplacian_ratio_vs_concept": lap_ratio,
            "flags": flags,
            "status": status,
        }
        crop_records.append(rec)
        paired_tiles.append((spec, c_tile, r_tile, rec))

    # Build Contact Sheet PNG (2 columns x 3 rows of side-by-side CONCEPT | RENDER cards)
    cols = 2
    rows = math.ceil(len(paired_tiles) / cols)
    pad_outer = 24
    pad_card = 18
    pair_gap = 8
    card_header_h = 34
    card_footer_h = 46
    top_banner_h = 74
    bottom_banner_h = 38

    card_w = tile_size * 2 + pair_gap + 12
    card_h = card_header_h + tile_size + card_footer_h + 12

    sheet_w = pad_outer * 2 + cols * card_w + (cols - 1) * pad_card
    sheet_h = top_banner_h + pad_outer + rows * card_h + (rows - 1) * pad_card + pad_outer + bottom_banner_h

    sheet = Image.new("RGB", (sheet_w, sheet_h), (15, 17, 21))
    draw = ImageDraw.Draw(sheet)

    font_title = _load_font(22, bold=True)
    font_sub = _load_font(14, bold=False)
    font_card = _load_font(14, bold=True)
    font_mono = _load_font(12, bold=False)
    font_badge = _load_font(12, bold=True)

    # Count aggregate flags
    dark_fails = sum(1 for c in crop_records if "DARK_CRUSH_FAIL" in c["flags"])
    white_fails = sum(1 for c in crop_records if "WHITE_CLIP_FAIL" in c["flags"])
    plastic_warns = sum(1 for c in crop_records if "SMOOTH_PLASTIC_WARN" in c["flags"])
    severe_smears = sum(1 for c in crop_records if "SEVERE_BLUR_OR_PLASTIC_SMEAR" in c["flags"])
    dark_warns = sum(1 for c in crop_records if "DARK_CRUSH_WARN" in c["flags"])

    if dark_fails > 0 or white_fails > 0:
        overall_status = "FAIL"
        banner_accent = (210, 56, 56)
    elif severe_smears > 0 or plastic_warns > 0 or dark_warns > 0:
        overall_status = "WARN"
        banner_accent = (230, 152, 34)
    else:
        overall_status = "PASS"
        banner_accent = (46, 184, 102)

    # Top banner
    draw.rectangle([0, 0, sheet_w, top_banner_h], fill=(22, 25, 31))
    draw.rectangle([0, top_banner_h - 3, sheet_w, top_banner_h], fill=banner_accent)
    draw.text(
        (pad_outer, 12),
        f"PROJECT: 54 — V3 6-CROP 1:1 FORENSIC CONTACT SHEET  [{preset.upper()}]",
        fill=(240, 242, 246),
        font=font_title,
    )
    mode_tag = "NATIVE 1:1 (1080p+)" if is_1080p_plus else f"SOURCE {rw}x{rh} -> {tile_size}px LANCZOS (METRICS COMPUTED RAW)"
    draw.text(
        (pad_outer, 43),
        f"CONCEPT: {concept_path.name} ({cw}x{ch})  vs  RENDER: {render_path.name} ({rw}x{rh})  |  {mode_tag}",
        fill=(165, 174, 188),
        font=font_sub,
    )
    pill_txt = f"PIXEL SANITY: {overall_status} | DARK_FAIL:{dark_fails} WHITE_FAIL:{white_fails} PLASTIC_WARN:{plastic_warns}"
    draw.text((sheet_w - 580, 17), pill_txt, fill=banner_accent, font=font_card)

    # Draw 6 cards
    for idx, (spec, c_tile, r_tile, rec) in enumerate(paired_tiles):
        r_idx = idx // cols
        c_idx = idx % cols
        x0 = pad_outer + c_idx * (card_w + pad_card)
        y0 = top_banner_h + pad_outer + r_idx * (card_h + pad_card)

        st = rec["status"]
        border_col = (
            (220, 62, 62)
            if st == "FAIL"
            else ((235, 160, 40) if st == "WARN" else (48, 185, 108))
        )
        draw.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=(24, 27, 34), outline=border_col, width=2)

        # Card header
        draw.text(
            (x0 + 10, y0 + 8),
            f"{idx + 1}. {spec.crop_id}  —  [{st}]",
            fill=(238, 240, 244) if st == "PASS" else border_col,
            font=font_card,
        )

        # Paste CONCEPT (left) and V3 RENDER (right)
        img_y = y0 + card_header_h
        c_x = x0 + 6
        r_x = c_x + tile_size + pair_gap
        sheet.paste(c_tile, (c_x, img_y))
        sheet.paste(r_tile, (r_x, img_y))

        # Subtle corner badges on tiles
        draw.rectangle([c_x + 4, img_y + 4, c_x + 92, img_y + 24], fill=(20, 22, 26))
        draw.text((c_x + 10, img_y + 7), "CONCEPT", fill=(245, 198, 92), font=font_badge)

        draw.rectangle([r_x + 4, img_y + 4, r_x + 114, img_y + 24], fill=(20, 22, 26))
        draw.text((r_x + 10, img_y + 7), "V3 RENDER", fill=(104, 212, 248) if st == "PASS" else border_col, font=font_badge)

        # Metrics footer strip
        fy = img_y + tile_size + 6
        cm = rec["concept_metrics"]
        rm = rec["render_metrics"]
        line1 = (
            f"CONCEPT: luma={cm['mean_luma']:.3f} dark={cm['dark_crush_pct']:4.1f}% lap={cm['laplacian_sharpness_var']:6.1f}  |  "
            f"RENDER: luma={rm['mean_luma']:.3f} dark={rm['dark_crush_pct']:4.1f}% white={rm['white_clip_pct']:4.1f}% lap={rm['laplacian_sharpness_var']:6.1f} ({rec['laplacian_ratio_vs_concept']:.2f}x)"
        )
        flags_str = ", ".join(rec["flags"]) if rec["flags"] else "ALL PIXEL CHECKS CLEAN"
        draw.text((x0 + 10, fy), line1, fill=(196, 202, 214), font=font_mono)
        draw.text((x0 + 10, fy + 18), f"FLAGS: {flags_str}", fill=border_col if rec["flags"] else (112, 214, 152), font=font_mono)

    # Bottom footer
    draw.rectangle([0, sheet_h - bottom_banner_h, sheet_w, sheet_h], fill=(22, 25, 31))
    draw.text(
        (pad_outer, sheet_h - bottom_banner_h + 10),
        f"MythForge Interactive QA Harness (V3 Anti-Inflation Standard) | Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%SZ')} | Lossless PNG",
        fill=(140, 148, 164),
        font=font_mono,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Lossless uncompressed/fast PNG (compress_level=1 preserves exact 100% uncompressed pixels cleanly)
    sheet.save(out_png, format="PNG", compress_level=1)

    report: Dict[str, Any] = {
        "schema_version": "3.0.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "preset": preset,
        "concept_path": str(concept_path),
        "render_path": str(render_path),
        "contact_sheet_path": str(out_png),
        "concept_resolution": [cw, ch],
        "render_resolution": [rw, rh],
        "native_1_to_1_mode": is_1080p_plus,
        "tile_size_px": tile_size,
        "numpy_backend": HAS_NUMPY,
        "summary": {
            "crop_count": len(crop_records),
            "dark_crush_fail_count": dark_fails,
            "dark_crush_warn_count": dark_warns,
            "white_clip_fail_count": white_fails,
            "smooth_plastic_warn_count": plastic_warns,
            "severe_blur_or_plastic_smear_count": severe_smears,
            "overall_pixel_sanity": overall_status,
            "failed_crops": [c["crop_id"] for c in crop_records if c["status"] == "FAIL"],
            "warned_crops": [c["crop_id"] for c in crop_records if c["status"] == "WARN"],
        },
        "crops": crop_records,
    }

    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Project: 54 V3 — Generate 6-Crop 1:1 Side-by-Side Contact Sheet & Objective Pixel Metrics"
    )
    parser.add_argument("--concept", required=True, help="Path to locked Nano Banana concept reference image")
    parser.add_argument("--render", required=True, help="Path to render image (Cycles or Real-Time Godot Vulkan)")
    parser.add_argument("--out", required=True, help="Output path for lossless 6-Crop Contact Sheet PNG")
    parser.add_argument("--metrics-out", required=True, help="Output path for JSON pixel metrics & flags")
    parser.add_argument(
        "--preset",
        choices=["hill_a1_shot1", "hanoi_shot3", "hanoi_shot4", "auto"],
        default="auto",
        help="Crop coordinate preset (default: auto)",
    )
    parser.add_argument(
        "--tile-size",
        type=int,
        default=384,
        help="Square tile size in pixels (>= 384; auto-uses 448 native 1:1 on 1080p+ inputs)",
    )
    args = parser.parse_args(argv)

    report = generate_contact_sheet(
        concept_path=Path(args.concept),
        render_path=Path(args.render),
        out_png=Path(args.out),
        metrics_out=Path(args.metrics_out),
        preset_arg=args.preset,
        requested_tile_size=args.tile_size,
    )

    s = report["summary"]
    print("=" * 92)
    print(f"PROJECT: 54 — 6-CROP 1:1 CONTACT SHEET & PIXEL SANITY [{report['preset']}]")
    print("=" * 92)
    print(f"  Contact Sheet : {report['contact_sheet_path']}")
    print(f"  Metrics JSON  : {args.metrics_out}")
    print(f"  Render Size   : {report['render_resolution'][0]}x{report['render_resolution'][1]} | Tile: {report['tile_size_px']}x{report['tile_size_px']} | Native 1:1: {report['native_1_to_1_mode']}")
    print("-" * 92)
    for c in report["crops"]:
        rm = c["render_metrics"]
        cm = c["concept_metrics"]
        print(
            f"  [{c['status']:4s}] {c['crop_id']:32s} | "
            f"luma={rm['mean_luma']:.3f} dark={rm['dark_crush_pct']:5.1f}% white={rm['white_clip_pct']:4.1f}% "
            f"lap={rm['laplacian_sharpness_var']:6.1f} (vs {cm['laplacian_sharpness_var']:6.1f} -> {c['laplacian_ratio_vs_concept']:.2f}x) "
            f"flags={c['flags']}"
        )
    print("-" * 92)
    print(
        f"  OVERALL PIXEL SANITY: {s['overall_pixel_sanity']} | "
        f"DARK_CRUSH_FAIL={s['dark_crush_fail_count']} | WHITE_CLIP_FAIL={s['white_clip_fail_count']} | "
        f"SMOOTH_PLASTIC_WARN={s['smooth_plastic_warn_count']} | SEVERE_SMEAR={s['severe_blur_or_plastic_smear_count']}"
    )
    print("=" * 92)
    return 0


if __name__ == "__main__":
    sys.exit(main())
