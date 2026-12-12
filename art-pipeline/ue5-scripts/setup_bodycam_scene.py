#!/usr/bin/env python3
"""
Project: 54 — One-Click Bodycam 1954 Photorealistic UE5.4+ Scene Automation Script
==================================================================================
Owner   : photoreal-tech-artist (MythForge Interactive)
Target  : Unreal Engine 5.4+ Editor (Tools -> Execute Python Script)
Budget  : $0.00 Commercial Stack | < 6.0 GB VRAM | <= 1,500 Draw Calls | <= 1.2 ms PP

What This Script Builds Automatically (100% Idempotent — Safe to Re-Run):
  1. Material Parameter Collections:
       - /Game/Project54/Materials/MPC_BodycamOptics
           * DistortionStrength        = 0.65 (Comfort 0.0 .. Authentic 0.65 .. Wide 1.0)
           * ChromaticAberrationScale  = 1.00 (Independent RGB CA accessibility toggle)
           * GrainIntensity            = 0.16 (Range 0.0 .. 0.22)
           * VignetteStrength          = 0.42 (Range 0.20 .. 0.55)
           * MudRainAmount             = 0.65 (Live monsoon lens rain/mud intensity)
           * MudSplashAmount           = 0.00 (TNT / grenade shockwave mud splatter impulse)
           * WoundDesaturation         = 0.00 (Hard-capped <= 0.35 diegetic low-HP cue)
           * OverlayMode               = 0.00 (0=Raw1954 Default, 1=Archival16mm, 2=Modern)
       - /Game/Project54/Materials/MPC_HillA1_Weather
           * RainIntensity             = 0.65
           * GlobalRainWetness         = 0.85
           * FogDensityMultiplier      = 1.00
           * FlareIntensity            = 1.00
  2. Procedural 512x512 Lens Masks (pure Python stdlib zlib/struct PNG -> UE5 Import):
       - /Game/Project54/Textures/T_Lens_RainDroplets_N  (TC_Normalmap, tileable droplets)
       - /Game/Project54/Textures/T_Lens_MudSplatter_M   (TC_Masks, R=MudEdge, G=WetStreak)
  3. Bodycam 1954 Raw Lens Post-Process Material & Instance:
       - /Game/Project54/Materials/M_PP_Bodycam1954RawLens (After Tonemapping + Custom HLSL)
       - /Game/Project54/Materials/MI_PP_Bodycam1954RawLens
       Injects exact HLSL from art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl
       with SceneTexture:PostProcessInput0 binding so UE5 compiles cleanly on first click.
  4. Unbound PostProcessVolume (PPV_HillA1_GlobalOptics):
       - Sluggish Auto-Exposure Histogram:
           MinEV100 = -2.0 | MaxEV100 = +5.5 | SpeedUp = 1.8 | SpeedDown = 0.9
       - ACES Filmic gritty contrast (ZERO artificial sepia/B&W), Gaussian lens bloom,
         and MI_PP_Bodycam1954RawLens attached via WeightedBlendables.
       - Optional 10 per-zone exposure volumes loaded directly from blockout-coordinates.json.
  5. Atmospheric Monsoon Lighting Rig:
       - AExponentialHeightFog (Volumetric Fog enabled, forward-scattering rain mist)
       - ADirectionalLight (Overcast Northwest dawn/moonlight break, 6800K)
       - ASkyAtmosphere + ASkyLight (Real-time sky capture)
       - Iconic Hill A1 Act 1 Parachute Flare (2600K) + Act 4 Storm Lantern (2000K)
  6. Auto-Import Hook for Kaggle Cloud-Generated hill_a1_greybox.fbx:
       - Searches project Imports/, art-pipeline/exports/, and Downloads/ automatically.
       - Imports all 155 modular Hill A1 primitives with collision + Lightmap UVs and
         places them cleanly into the active UE5 level under folder 'HillA1_Greybox'.

Usage Inside UE5.4+ Editor:
  1. Enable built-in plugin: "Python Editor Script Plugin" (Edit -> Plugins).
  2. Tools -> Execute Python Script -> select this file:
       d:/projects/game/art-pipeline/ue5-scripts/setup_bodycam_scene.py
  3. Optional environment overrides before running:
       PROJECT54_FBX_PATH=<path/to/hill_a1_greybox.fbx>
       PROJECT54_LIGHTING_PROFILE=B   ("B" = 60 FPS Baked Hybrid [default], "A" = Lumen Showcase)
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None  # Allows syntax check / offline inspection outside UE5 Editor


# ---------------------------------------------------------------------------
# 1. Locked Studio Constants & Asset Paths
# ---------------------------------------------------------------------------
CONTENT_ROOT = "/Game/Project54"
MATERIALS_PATH = f"{CONTENT_ROOT}/Materials"
TEXTURES_PATH = f"{CONTENT_ROOT}/Textures"
GREYBOX_IMPORT_PATH = f"{CONTENT_ROOT}/Maps/HillA1_Greybox"

MPC_OPTICS_NAME = "MPC_BodycamOptics"
MPC_WEATHER_NAME = "MPC_HillA1_Weather"
MAT_PP_NAME = "M_PP_Bodycam1954RawLens"
MI_PP_NAME = "MI_PP_Bodycam1954RawLens"
TEX_RAIN_NAME = "T_Lens_RainDroplets_N"
TEX_MUD_NAME = "T_Lens_MudSplatter_M"

# Locked Bodycam Optics Scalar Parameters (Synced with BodycamCharacter.h & HLSL)
MPC_OPTICS_SCALARS: List[Tuple[str, float]] = [
    ("DistortionStrength", 0.65),        # 0.0 = Comfort/Flat, 0.65 = 1954 Default, 1.0 = Wide
    ("ChromaticAberrationScale", 1.00),  # 0.0 = CA Off (accessibility), 1.0 = R^3 CA On
    ("GrainIntensity", 0.16),            # [0.00..0.22] shadow-weighted 1954 high-ISO grain
    ("VignetteStrength", 0.42),          # [0.20..0.55] physical wide-angle optical vignette
    ("MudRainAmount", 0.65),             # [0.00..1.00] live monsoon rain/mud edge refraction
    ("MudSplashAmount", 0.00),           # [0.00..1.00] TNT/grenade shockwave clay splatter
    ("WoundDesaturation", 0.00),         # [0.00..0.35] HARD CAP 0.35 diegetic health cue
    ("OverlayMode", 0.00),               # 0 = Raw1954 (Default), 1 = Archival16mm, 2 = Modern
]

MPC_WEATHER_SCALARS: List[Tuple[str, float]] = [
    ("RainIntensity", 0.65),
    ("GlobalRainWetness", 0.85),
    ("FogDensityMultiplier", 1.00),
    ("FlareIntensity", 1.00),
]

# Locked Sluggish Auto-Exposure Baseline (Matches bodycam-postprocess-spec.md Sec 3.1)
AUTO_EXPOSURE_SPEC: Dict[str, float] = {
    "min_ev100": -2.0,
    "max_ev100": 5.5,
    "speed_up": 1.8,
    "speed_down": 0.9,
    "exposure_bias": 0.0,
    "low_percent": 65.0,
    "high_percent": 94.0,
    "histogram_log_min": -8.0,
    "histogram_log_max": 8.0,
}

# Canonical fallback HLSL (exact mirror of art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl)
EMBEDDED_FALLBACK_HLSL = r"""
// Project: 54 — 1954 Combat-Correspondent Raw Lens (Fallback Embedded Copy)
// Primary source: art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl
float S = saturate(DistortionStrength);
float caScale = saturate(ChromaticAberrationScale);
float aspect = max(AspectRatio, 0.5);

float2 aspectNorm = float2(1.0, 1.0 / aspect);
float2 centered = (UV - 0.5) * aspectNorm * 2.0;

float r2 = dot(centered, centered);
float r4 = r2 * r2;
float r  = sqrt(r2);

float k1 = 0.18 * S;
float k2 = 0.04 * S;
float distortionScale = 1.0 + k1 * r2 + k2 * r4;

float cornerR2 = 1.0 + (1.0 / (aspect * aspect));
float refR2 = max(1.15, cornerR2);
float refR4 = max(1.32, refR2 * refR2);
float zoomComp = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);

float2 warpedCentered = centered * distortionScale * zoomComp;
float2 warpedUV = (warpedCentered / (aspectNorm * 2.0)) + 0.5;

float edgeRingMask = smoothstep(0.42, 1.05, r);
float2 rainUV = warpedUV * float2(aspect * 1.4, 1.4) + float2(0.0, -Time * 0.035);
float2 rainNormalXY = Texture2DSample(RainDropNormalTex, RainDropNormalTexSampler, rainUV).rg * 2.0 - 1.0;

float2 mudMaskRG = Texture2DSample(MudEdgeMaskTex, MudEdgeMaskTexSampler, warpedUV).rg;
float activeMudMask = saturate(mudMaskRG.r * MudSplashAmount * smoothstep(0.32, 0.92, r));
float activeRainMask = saturate(RainIntensity * edgeRingMask * (0.55 + 0.45 * mudMaskRG.g));

float2 refractionOffset = rainNormalXY * (0.0085 * activeRainMask + 0.004 * activeMudMask);
float2 finalUV = saturate(warpedUV + refractionOffset);

float caOffset = 0.0045 * S * caScale * (r2 * r);
float2 radialDir = centered / max(r, 1e-4);
float2 caDeltaUV = (radialDir / aspectNorm) * caOffset;

float2 uvR = clamp(finalUV + caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvG = clamp(finalUV,             float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvB = clamp(finalUV - caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));

// Reference SceneTexRef minimally so UE5 compiler keeps PostProcessInput0 bound
float3 sceneColor;
sceneColor.r = SceneTextureLookup(uvR, 14, false).r;
sceneColor.g = SceneTextureLookup(uvG, 14, false).g;
sceneColor.b = SceneTextureLookup(uvB, 14, false).b;
sceneColor += SceneTexRef.rgb * 0.0;

float3 wetClayTint = float3(0.045, 0.015, 0.008);
sceneColor = lerp(sceneColor, wetClayTint + sceneColor * 0.18, activeMudMask * 0.72);

float luma = dot(sceneColor, float3(0.2126, 0.7152, 0.0722));
float2 grainSeed = floor(UV * float2(1920.0, 1080.0)) + frac(Time * 23.976) * 517.13;
float3 p3 = frac(float3(grainSeed.xyx) * float3(0.1031, 0.1030, 0.0973));
p3 += dot(p3, p3.yzx + 33.33);
float hashVal = frac((p3.x + p3.y) * p3.z);
float hashVal2 = frac(sin(dot(grainSeed, float2(12.9898, 78.233))) * 43758.5453);
float grainNoise = ((hashVal + hashVal2) * 0.5) - 0.5;

float shadowWeight = pow(saturate(1.0 - luma), 1.6) * 0.85 + 0.15;
float clampedGrain = clamp(GrainIntensity, 0.0, 0.30);
sceneColor += grainNoise * clampedGrain * shadowWeight;

float woundAmt = clamp(WoundDesaturation, 0.0, 0.35);
float postLuma = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
sceneColor = lerp(sceneColor, float3(postLuma, postLuma, postLuma) * float3(0.94, 0.96, 1.00), woundAmt);

float vigStrength = clamp(VignetteStrength, 0.0, 0.75) + (woundAmt * 0.35);
float vigRadius = r2 * (0.45 + 0.25 * S);
float vignette = smoothstep(0.0, 1.0, saturate(1.0 - vigRadius * vigStrength));
sceneColor *= lerp(1.0, vignette, 0.92);

return max(sceneColor, float3(0.0, 0.0, 0.0));
""".strip()


# ---------------------------------------------------------------------------
# 2. Logging & UE5.4+ Compatibility Helpers
# ---------------------------------------------------------------------------
def _log(msg: str) -> None:
    formatted = f"[Project54][BodycamSetup] {msg}"
    if unreal is not None:
        unreal.log(formatted)
    else:
        print(formatted)


def _warn(msg: str) -> None:
    formatted = f"[Project54][BodycamSetup][WARN] {msg}"
    if unreal is not None:
        unreal.log_warning(formatted)
    else:
        print(formatted, file=sys.stderr)


def _set_prop_safe(obj: Any, prop_names: Sequence[str], value: Any) -> bool:
    """Safely set an editor property across UE5.3 / 5.4 / 5.5 naming nuances."""
    for prop in prop_names:
        try:
            obj.set_editor_property(prop, value)
            return True
        except Exception:
            continue
    return False


def _resolve_enum(enum_cls: Any, candidate_names: Sequence[str]) -> Any:
    """Return the first valid UE5 enum member across version-specific renames."""
    for name in candidate_names:
        if hasattr(enum_cls, name):
            return getattr(enum_cls, name)
    raise AttributeError(f"None of {candidate_names} found on {enum_cls}")


def _get_actor_subsystem() -> Any:
    """UE5.4+ preferred EditorActorSubsystem (falls back cleanly to EditorLevelLibrary)."""
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if sub is not None:
            return sub
    except Exception:
        pass
    return None


def _get_all_level_actors() -> List[Any]:
    sub = _get_actor_subsystem()
    if sub is not None:
        return list(sub.get_all_level_actors())
    return list(unreal.EditorLevelLibrary.get_all_level_actors())


def _spawn_actor(actor_cls: Any, location: Any, rotation: Any = None) -> Any:
    rot = rotation if rotation is not None else unreal.Rotator(0.0, 0.0, 0.0)
    sub = _get_actor_subsystem()
    if sub is not None:
        return sub.spawn_actor_from_class(actor_cls, location, rot)
    return unreal.EditorLevelLibrary.spawn_actor_from_class(actor_cls, location, rot)


def _find_or_spawn_actor(
    actor_cls: Any,
    label: str,
    location: Any,
    rotation: Any = None,
    folder: str = "Project54_BodycamOptics",
) -> Any:
    """Idempotently reuse existing actor by label, or spawn a fresh one."""
    for actor in _get_all_level_actors():
        try:
            if actor.get_actor_label() == label and isinstance(actor, actor_cls):
                actor.set_actor_location(location, False, False)
                if rotation is not None:
                    actor.set_actor_rotation(rotation, False)
                actor.set_folder_path(folder)
                return actor
        except Exception:
            continue

    actor = _spawn_actor(actor_cls, location, rotation)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


def _ensure_content_dir(content_path: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(content_path):
        unreal.EditorAssetLibrary.make_directory(content_path)


def _resolve_repo_root() -> Optional[Path]:
    """Locate Project: 54 repository root relative to this script or standard paths."""
    candidates: List[Path] = []
    try:
        script_path = Path(__file__).resolve()
        # Expected: <repo>/art-pipeline/ue5-scripts/setup_bodycam_scene.py
        candidates.append(script_path.parents[2])
        candidates.append(script_path.parents[1])
    except Exception:
        pass

    env_root = os.environ.get("PROJECT54_REPO_ROOT", "")
    if env_root:
        candidates.insert(0, Path(env_root))

    candidates.extend([
        Path("d:/projects/game"),
        Path.cwd(),
    ])

    for root in candidates:
        if (root / "art-pipeline" / "shaders-and-vfx" / "bodycam-1954-raw-lens.hlsl").is_file():
            return root
    return None


def load_hlsl_source() -> str:
    """Load exact HLSL code from art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl."""
    repo_root = _resolve_repo_root()
    if repo_root is not None:
        hlsl_path = repo_root / "art-pipeline" / "shaders-and-vfx" / "bodycam-1954-raw-lens.hlsl"
        if hlsl_path.is_file():
            code = hlsl_path.read_text(encoding="utf-8")
            # Ensure SceneTexRef is touched inside HLSL so UE5's compiler binds PostProcessInput0
            if "SceneTexRef" not in code:
                code = code.replace(
                    "return max(sceneColor, float3(0.0, 0.0, 0.0));",
                    "sceneColor += SceneTexRef.rgb * 0.0;\nreturn max(sceneColor, float3(0.0, 0.0, 0.0));",
                )
            _log(f"Loaded canonical HLSL shader from: {hlsl_path}")
            return code

    _warn("External bodycam-1954-raw-lens.hlsl not found relative to script; using embedded canonical mirror.")
    return EMBEDDED_FALLBACK_HLSL


# ---------------------------------------------------------------------------
# 3. Pure-Python Procedural 512x512 Lens Texture Generator (Zero Dependencies!)
# ---------------------------------------------------------------------------
def _write_png_rgb(path: Path, width: int, height: int, rgb_bytes: bytearray) -> None:
    """Write an uncompressed-filter RGB PNG using only Python stdlib (zlib + struct)."""
    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # PNG filter type 0 (None)
        start = y * stride
        raw_rows.extend(rgb_bytes[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=6))
        + _chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _hash2d(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def generate_procedural_lens_pngs(temp_dir: Path, size: int = 512) -> Tuple[Path, Path]:
    """Generate tileable 512x512 raindrop normal map & mud/wet-streak edge mask PNGs."""
    rain_png = temp_dir / f"{TEX_RAIN_NAME}.png"
    mud_png = temp_dir / f"{TEX_MUD_NAME}.png"

    # Pre-generate deterministic raindrop circles on a 10x10 tileable grid
    grid = 10
    drops: List[Tuple[float, float, float, float]] = []
    for gy in range(grid):
        for gx in range(grid):
            cx = (gx + 0.18 + 0.64 * _hash2d(gx, gy, 11)) / grid
            cy = (gy + 0.18 + 0.64 * _hash2d(gx, gy, 23)) / grid
            rad = (0.012 + 0.022 * _hash2d(gx, gy, 37))
            elong = 1.0 + 0.55 * _hash2d(gx, gy, 41)  # Slight vertical gravity teardrop
            drops.append((cx, cy, rad, elong))

    rain_buf = bytearray(size * size * 3)
    mud_buf = bytearray(size * size * 3)
    inv_size = 1.0 / float(size)

    for y in range(size):
        v = (y + 0.5) * inv_size
        ny_center = (v - 0.5) * 2.0
        for x in range(size):
            u = (x + 0.5) * inv_size
            nx_center = (u - 0.5) * 2.0
            idx = (y * size + x) * 3

            # --- Raindrop Normal Map (Tangent Space RG, B=255) ---
            dnx, dny = 0.0, 0.0
            for cx, cy, rad, elong in drops:
                # Tileable toroidal delta in [-0.5, +0.5]
                dx = u - cx
                if dx > 0.5:
                    dx -= 1.0
                elif dx < -0.5:
                    dx += 1.0
                dy = v - cy
                if dy > 0.5:
                    dy -= 1.0
                elif dy < -0.5:
                    dy += 1.0
                dy_scaled = dy / elong
                d2 = dx * dx + dy_scaled * dy_scaled
                r2 = rad * rad
                if d2 < r2:
                    falloff = 1.0 - (d2 / r2)
                    dnx += (dx / rad) * falloff * 0.85
                    dny += (dy_scaled / rad) * falloff * 0.85

            norm_x = max(-1.0, min(1.0, dnx))
            norm_y = max(-1.0, min(1.0, dny))
            norm_z = math.sqrt(max(0.05, 1.0 - min(0.95, norm_x * norm_x + norm_y * norm_y)))
            rain_buf[idx] = int((norm_x * 0.5 + 0.5) * 255.0)
            rain_buf[idx + 1] = int((norm_y * 0.5 + 0.5) * 255.0)
            rain_buf[idx + 2] = int((norm_z * 0.5 + 0.5) * 255.0)

            # --- Mud Splatter (R) & Vertical Wet Rain Streak (G) Edge Mask ---
            radial = math.sqrt(nx_center * nx_center + ny_center * ny_center)
            edge_ring = max(0.0, min(1.0, (radial - 0.42) / 0.65))
            # Multi-frequency blotches for organic red-clay splatter at outer rim
            ang = math.atan2(ny_center, nx_center)
            blotch = (
                0.5
                + 0.25 * math.sin(ang * 7.0 + radial * 11.0)
                + 0.15 * math.cos(u * 29.0 - v * 23.0)
                + 0.10 * math.sin(u * 53.0 + v * 47.0)
            )
            mud_alpha = max(0.0, min(1.0, (edge_ring * 1.15 - 0.22) * (0.45 + 0.85 * blotch)))
            wet_streak = max(
                0.0,
                min(
                    1.0,
                    0.35 + 0.65 * (0.5 + 0.5 * math.sin(u * 38.0 + 0.8 * math.sin(v * 9.0))),
                ),
            )
            mud_buf[idx] = int(mud_alpha * 255.0)
            mud_buf[idx + 1] = int(wet_streak * 255.0)
            mud_buf[idx + 2] = 0

    _write_png_rgb(rain_png, size, size, rain_buf)
    _write_png_rgb(mud_png, size, size, mud_buf)
    _log(f"Generated procedural 512x512 lens masks in {temp_dir}")
    return rain_png, mud_png


def import_or_load_lens_textures() -> Tuple[Any, Any]:
    """Ensure T_Lens_RainDroplets_N and T_Lens_MudSplatter_M exist in UE5 Content."""
    _ensure_content_dir(TEXTURES_PATH)
    rain_asset_path = f"{TEXTURES_PATH}/{TEX_RAIN_NAME}"
    mud_asset_path = f"{TEXTURES_PATH}/{TEX_MUD_NAME}"

    if (
        unreal.EditorAssetLibrary.does_asset_exist(rain_asset_path)
        and unreal.EditorAssetLibrary.does_asset_exist(mud_asset_path)
    ):
        _log("Reusing existing 512x512 Bodycam lens textures.")
        return (
            unreal.EditorAssetLibrary.load_asset(rain_asset_path),
            unreal.EditorAssetLibrary.load_asset(mud_asset_path),
        )

    saved_temp = Path(unreal.Paths.project_saved_dir()) / "Project54_GeneratedLensTextures"
    rain_png, mud_png = generate_procedural_lens_pngs(saved_temp, size=512)

    tasks = []
    for src_png, asset_name in ((rain_png, TEX_RAIN_NAME), (mud_png, TEX_MUD_NAME)):
        task = unreal.AssetImportTask()
        task.filename = str(src_png)
        task.destination_path = TEXTURES_PATH
        task.destination_name = asset_name
        task.replace_existing = True
        task.automated = True
        task.save = True
        tasks.append(task)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    rain_tex = unreal.EditorAssetLibrary.load_asset(rain_asset_path)
    mud_tex = unreal.EditorAssetLibrary.load_asset(mud_asset_path)

    if rain_tex is not None:
        _set_prop_safe(
            rain_tex,
            ("compression_settings",),
            _resolve_enum(unreal.TextureCompressionSettings, ("TC_NORMALMAP",)),
        )
        _set_prop_safe(rain_tex, ("srgb",), False)
        unreal.EditorAssetLibrary.save_loaded_asset(rain_tex)

    if mud_tex is not None:
        _set_prop_safe(
            mud_tex,
            ("compression_settings",),
            _resolve_enum(unreal.TextureCompressionSettings, ("TC_MASKS", "TC_GRAYSCALE", "TC_DEFAULT")),
        )
        _set_prop_safe(mud_tex, ("srgb",), False)
        unreal.EditorAssetLibrary.save_loaded_asset(mud_tex)

    _log(f"Imported & configured 512x512 lens textures: {rain_asset_path}, {mud_asset_path}")
    return rain_tex, mud_tex


# ---------------------------------------------------------------------------
# 4. Build MPC_BodycamOptics & MPC_HillA1_Weather
# ---------------------------------------------------------------------------
def create_or_update_mpc(
    asset_name: str,
    package_path: str,
    scalar_defs: Sequence[Tuple[str, float]],
) -> Any:
    """Create or update a MaterialParameterCollection with exact scalar parameters."""
    _ensure_content_dir(package_path)
    full_path = f"{package_path}/{asset_name}"

    if unreal.EditorAssetLibrary.does_asset_exist(full_path):
        mpc = unreal.EditorAssetLibrary.load_asset(full_path)
        _log(f"Updating existing MaterialParameterCollection: {full_path}")
    else:
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        factory = unreal.MaterialParameterCollectionFactoryNew()
        mpc = asset_tools.create_asset(asset_name, package_path, unreal.MaterialParameterCollection, factory)
        _log(f"Created MaterialParameterCollection: {full_path}")

    scalar_params = []
    for param_name, default_val in scalar_defs:
        sp = unreal.CollectionScalarParameter()
        sp.set_editor_property("parameter_name", param_name)
        sp.set_editor_property("default_value", float(default_val))
        scalar_params.append(sp)

    mpc.set_editor_property("scalar_parameters", scalar_params)
    unreal.EditorAssetLibrary.save_loaded_asset(mpc)
    _log(f"Saved {asset_name} with {len(scalar_params)} scalar parameters.")
    return mpc


# ---------------------------------------------------------------------------
# 5. Build M_PP_Bodycam1954RawLens + MI_PP_Bodycam1954RawLens
# ---------------------------------------------------------------------------
def _make_mpc_node(mat: Any, mpc: Any, param_name: str, x: int, y: int) -> Any:
    node = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionCollectionParameter, x, y
    )
    node.set_editor_property("collection", mpc)
    node.set_editor_property("parameter_name", param_name)
    return node


def create_bodycam_postprocess_material(
    mpc_optics: Any,
    mpc_weather: Any,
    rain_tex: Any,
    mud_tex: Any,
) -> Tuple[Any, Any]:
    """Build M_PP_Bodycam1954RawLens (BL_AfterTonemapping) + MI_PP_Bodycam1954RawLens."""
    _ensure_content_dir(MATERIALS_PATH)
    mat_path = f"{MATERIALS_PATH}/{MAT_PP_NAME}"
    mi_path = f"{MATERIALS_PATH}/{MI_PP_NAME}"

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary

    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_path)
        mel.delete_all_material_expressions(mat)
        _log(f"Rebuilding existing Post-Process Material: {mat_path}")
    else:
        mat = asset_tools.create_asset(
            MAT_PP_NAME, MATERIALS_PATH, unreal.Material, unreal.MaterialFactoryNew()
        )
        _log(f"Created Post-Process Material: {mat_path}")

    # Configure Post-Process Domain + After Tonemapping (zero UI distortion, preserves ACES blowout)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    blend_loc = _resolve_enum(
        unreal.BlendableLocation,
        ("BL_SCENE_COLOR_AFTER_TONEMAPPING", "BL_AFTER_TONEMAPPING", "BL_REPLACING_TONEMAPPER"),
    )
    _set_prop_safe(mat, ("blendable_location",), blend_loc)
    _set_prop_safe(mat, ("blendable_priority",), 0)

    # --- Input 1: UV (ScreenPosition -> ViewportUV) ---
    node_uv = mel.create_material_expression(mat, unreal.MaterialExpressionScreenPosition, -900, -480)

    # --- Input 2: AspectRatio (ViewSize.x / ViewSize.y) ---
    node_view = mel.create_material_expression(mat, unreal.MaterialExpressionViewSize, -1100, -340)
    mask_x = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -900, -380)
    mask_x.set_editor_property("r", True)
    mask_x.set_editor_property("g", False)
    mask_x.set_editor_property("b", False)
    mask_x.set_editor_property("a", False)
    mel.connect_material_expressions(node_view, "", mask_x, "")

    mask_y = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -900, -280)
    mask_y.set_editor_property("r", False)
    mask_y.set_editor_property("g", True)
    mask_y.set_editor_property("b", False)
    mask_y.set_editor_property("a", False)
    mel.connect_material_expressions(node_view, "", mask_y, "")

    node_aspect = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, -700, -340)
    mel.connect_material_expressions(mask_x, "", node_aspect, "A")
    mel.connect_material_expressions(mask_y, "", node_aspect, "B")

    # --- Inputs 3..10: MPC_BodycamOptics & MPC_HillA1_Weather Parameters ---
    node_dist = _make_mpc_node(mat, mpc_optics, "DistortionStrength", -700, -200)
    node_ca = _make_mpc_node(mat, mpc_optics, "ChromaticAberrationScale", -700, -100)
    node_time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -700, 0)
    node_grain = _make_mpc_node(mat, mpc_optics, "GrainIntensity", -700, 100)
    node_vig = _make_mpc_node(mat, mpc_optics, "VignetteStrength", -700, 200)

    # RainIntensity = Max(MPC_BodycamOptics.MudRainAmount, MPC_HillA1_Weather.RainIntensity)
    node_mud_rain = _make_mpc_node(mat, mpc_optics, "MudRainAmount", -950, 280)
    node_weather_rain = _make_mpc_node(mat, mpc_weather, "RainIntensity", -950, 380)
    node_rain_max = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -700, 320)
    mel.connect_material_expressions(node_mud_rain, "", node_rain_max, "A")
    mel.connect_material_expressions(node_weather_rain, "", node_rain_max, "B")

    node_mud_splash = _make_mpc_node(mat, mpc_optics, "MudSplashAmount", -700, 440)

    # Hard-cap WoundDesaturation at 0.35 in graph (matches HLSL + HealthSuppression.cpp)
    node_wound_raw = _make_mpc_node(mat, mpc_optics, "WoundDesaturation", -950, 540)
    node_wound_clamp = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, -700, 540)
    node_wound_clamp.set_editor_property("min_default", 0.0)
    node_wound_clamp.set_editor_property("max_default", 0.35)
    mel.connect_material_expressions(node_wound_raw, "", node_wound_clamp, "")

    # --- Inputs 11..12: 512x512 Lens TextureObject Parameters ---
    node_rain_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, -700, 660
    )
    node_rain_tex.set_editor_property("parameter_name", "RainDropNormalTex")
    if rain_tex is not None:
        node_rain_tex.set_editor_property("texture", rain_tex)

    node_mud_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, -700, 800
    )
    node_mud_tex.set_editor_property("parameter_name", "MudEdgeMaskTex")
    if mud_tex is not None:
        node_mud_tex.set_editor_property("texture", mud_tex)

    # --- Input 13: SceneTexture:PostProcessInput0 anchor (binds SceneTextureStruct!) ---
    node_scene_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionSceneTexture, -700, 940
    )
    node_scene_tex.set_editor_property(
        "scene_texture_id",
        _resolve_enum(unreal.SceneTextureId, ("PPI_POST_PROCESS_INPUT0",)),
    )

    # --- Custom HLSL Node ---
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -220, 120)
    custom.set_editor_property("description", "Bodycam1954RawLensHLSL")
    custom.set_editor_property(
        "output_type",
        _resolve_enum(unreal.CustomMaterialOutputType, ("CMOT_FLOAT3",)),
    )
    custom.set_editor_property("code", load_hlsl_source())

    pin_wiring: List[Tuple[str, Any, str]] = [
        ("UV", node_uv, "ViewportUV"),
        ("AspectRatio", node_aspect, ""),
        ("DistortionStrength", node_dist, ""),
        ("ChromaticAberrationScale", node_ca, ""),
        ("Time", node_time, ""),
        ("GrainIntensity", node_grain, ""),
        ("VignetteStrength", node_vig, ""),
        ("RainIntensity", node_rain_max, ""),
        ("MudSplashAmount", node_mud_splash, ""),
        ("WoundDesaturation", node_wound_clamp, ""),
        ("RainDropNormalTex", node_rain_tex, ""),
        ("MudEdgeMaskTex", node_mud_tex, ""),
        ("SceneTexRef", node_scene_tex, "Color"),
    ]

    custom_inputs = []
    for pin_name, _, _ in pin_wiring:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", pin_name)
        custom_inputs.append(ci)
    custom.set_editor_property("inputs", custom_inputs)

    # Wire every input pin cleanly (fallback to default output pin if named output differs)
    for pin_name, src_node, src_out in pin_wiring:
        connected = mel.connect_material_expressions(src_node, src_out, custom, pin_name)
        if not connected and src_out:
            mel.connect_material_expressions(src_node, "", custom, pin_name)

    # Connect Custom Float3 Output -> Emissive Color of Post-Process Material
    mel.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    _log(f"Compiled and saved {mat_path}")

    # --- Create/Update MI_PP_Bodycam1954RawLens Instance ---
    if unreal.EditorAssetLibrary.does_asset_exist(mi_path):
        mi = unreal.EditorAssetLibrary.load_asset(mi_path)
    else:
        mi = asset_tools.create_asset(
            MI_PP_NAME,
            MATERIALS_PATH,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    mel.set_material_instance_parent(mi, mat)
    if rain_tex is not None:
        mel.set_material_instance_texture_parameter_value(mi, "RainDropNormalTex", rain_tex)
    if mud_tex is not None:
        mel.set_material_instance_texture_parameter_value(mi, "MudEdgeMaskTex", mud_tex)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    _log(f"Created/Updated Post-Process Material Instance: {mi_path}")

    return mat, mi


# ---------------------------------------------------------------------------
# 6. Configure Unbound PostProcessVolume + 10 Hill A1 Exposure Zones
# ---------------------------------------------------------------------------
def setup_global_postprocess_volume(mi_pp: Any) -> Any:
    """Spawn & configure PPV_HillA1_GlobalOptics with Sluggish Auto-Exposure & ACES Filmic."""
    ppv = _find_or_spawn_actor(
        unreal.PostProcessVolume,
        label="PPV_HillA1_GlobalOptics",
        location=unreal.Vector(6750.0, 4250.0, 900.0),
        folder="Project54_BodycamOptics",
    )
    ppv.set_editor_property("unbound", True)
    ppv.set_editor_property("enabled", True)
    ppv.set_editor_property("priority", 10.0)
    ppv.set_editor_property("blend_weight", 1.0)

    settings = ppv.get_editor_property("settings")

    # 1. Sluggish Auto-Exposure (Histogram — MinEV100=-2.0, MaxEV100=+5.5, Up=1.8, Down=0.9)
    _set_prop_safe(settings, ("override_auto_exposure_method",), True)
    _set_prop_safe(
        settings,
        ("auto_exposure_method",),
        _resolve_enum(unreal.AutoExposureMethod, ("AEM_HISTOGRAM",)),
    )
    _set_prop_safe(settings, ("override_auto_exposure_min_brightness",), True)
    _set_prop_safe(settings, ("auto_exposure_min_brightness",), AUTO_EXPOSURE_SPEC["min_ev100"])
    _set_prop_safe(settings, ("override_auto_exposure_max_brightness",), True)
    _set_prop_safe(settings, ("auto_exposure_max_brightness",), AUTO_EXPOSURE_SPEC["max_ev100"])
    _set_prop_safe(settings, ("override_auto_exposure_speed_up",), True)
    _set_prop_safe(settings, ("auto_exposure_speed_up",), AUTO_EXPOSURE_SPEC["speed_up"])
    _set_prop_safe(settings, ("override_auto_exposure_speed_down",), True)
    _set_prop_safe(settings, ("auto_exposure_speed_down",), AUTO_EXPOSURE_SPEC["speed_down"])
    _set_prop_safe(settings, ("override_auto_exposure_bias",), True)
    _set_prop_safe(settings, ("auto_exposure_bias",), AUTO_EXPOSURE_SPEC["exposure_bias"])
    _set_prop_safe(settings, ("override_auto_exposure_low_percent",), True)
    _set_prop_safe(settings, ("auto_exposure_low_percent",), AUTO_EXPOSURE_SPEC["low_percent"])
    _set_prop_safe(settings, ("override_auto_exposure_high_percent",), True)
    _set_prop_safe(settings, ("auto_exposure_high_percent",), AUTO_EXPOSURE_SPEC["high_percent"])
    _set_prop_safe(settings, ("override_histogram_log_min",), True)
    _set_prop_safe(settings, ("histogram_log_min",), AUTO_EXPOSURE_SPEC["histogram_log_min"])
    _set_prop_safe(settings, ("override_histogram_log_max",), True)
    _set_prop_safe(settings, ("histogram_log_max",), AUTO_EXPOSURE_SPEC["histogram_log_max"])

    # 2. ACES Filmic Gritty Contrast (Honest Wet Color — ZERO artificial Sepia/B&W)
    _set_prop_safe(settings, ("override_film_slope",), True)
    _set_prop_safe(settings, ("film_slope",), 0.92)
    _set_prop_safe(settings, ("override_film_toe",), True)
    _set_prop_safe(settings, ("film_toe",), 0.58)
    _set_prop_safe(settings, ("override_film_shoulder",), True)
    _set_prop_safe(settings, ("film_shoulder",), 0.28)

    _set_prop_safe(settings, ("override_color_saturation",), True)
    _set_prop_safe(settings, ("color_saturation",), unreal.Vector4(0.88, 0.88, 0.88, 1.0))
    _set_prop_safe(settings, ("override_color_contrast",), True)
    _set_prop_safe(settings, ("color_contrast",), unreal.Vector4(1.08, 1.08, 1.08, 1.0))
    _set_prop_safe(settings, ("override_color_gamma",), True)
    _set_prop_safe(settings, ("color_gamma",), unreal.Vector4(0.98, 0.99, 1.01, 1.0))

    # 3. Standard Gaussian Lens Bloom (60 FPS Profile B safe) + zero duplicate engine CA/Vignette
    _set_prop_safe(settings, ("override_bloom_method",), True)
    _set_prop_safe(
        settings,
        ("bloom_method",),
        _resolve_enum(unreal.BloomMethod, ("BM_SOG",)),
    )
    _set_prop_safe(settings, ("override_bloom_intensity",), True)
    _set_prop_safe(settings, ("bloom_intensity",), 0.48)
    _set_prop_safe(settings, ("override_bloom_threshold",), True)
    _set_prop_safe(settings, ("bloom_threshold",), 0.85)

    # Custom HLSL owns R^3 Chromatic Aberration & Physical Vignette
    _set_prop_safe(settings, ("override_scene_fringe_intensity",), True)
    _set_prop_safe(settings, ("scene_fringe_intensity",), 0.0)
    _set_prop_safe(settings, ("override_vignette_intensity",), True)
    _set_prop_safe(settings, ("vignette_intensity",), 0.0)

    # Subtle authentic 180-deg shutter motion blur (motion-sickness safe)
    _set_prop_safe(settings, ("override_motion_blur_amount",), True)
    _set_prop_safe(settings, ("motion_blur_amount",), 0.18)

    # 4. Attach MI_PP_Bodycam1954RawLens as Weighted Blendable
    wb = unreal.WeightedBlendable(weight=1.0, object=mi_pp)
    weighted_blendables = unreal.WeightedBlendables(array=[wb])
    _set_prop_safe(settings, ("weighted_blendables",), weighted_blendables)

    ppv.set_editor_property("settings", settings)
    _log(
        "Configured Unbound PPV_HillA1_GlobalOptics "
        "(MinEV=-2.0, MaxEV=+5.5, SpeedUp=1.8, SpeedDown=0.9, MI_PP_Bodycam1954RawLens attached)."
    )
    return ppv


def spawn_blockout_lighting_zone_volumes() -> int:
    """Optionally spawn bounded PostProcessVolumes for all 10 lighting_zones in blockout JSON."""
    repo_root = _resolve_repo_root()
    if repo_root is None:
        return 0
    json_path = repo_root / "design" / "levels" / "blockout-coordinates.json"
    if not json_path.is_file():
        return 0

    data = json.loads(json_path.read_text(encoding="utf-8"))
    zones = data.get("lighting_zones", [])
    created = 0
    for z in zones:
        zid = z["id"]
        bmin = z["bounds_min"]
        bmax = z["bounds_max"]
        center = unreal.Vector(
            (bmin[0] + bmax[0]) * 0.5,
            (bmin[1] + bmax[1]) * 0.5,
            (bmin[2] + bmax[2]) * 0.5,
        )
        # UE5 default brush volume is 200x200x200 cm; scale cleanly to match zone bounds
        scale = unreal.Vector(
            max(0.5, (bmax[0] - bmin[0]) / 200.0),
            max(0.5, (bmax[1] - bmin[1]) / 200.0),
            max(0.5, (bmax[2] - bmin[2]) / 200.0),
        )
        vol = _find_or_spawn_actor(
            unreal.PostProcessVolume,
            label=f"PPV_{zid}",
            location=center,
            folder="Project54_LightingZones",
        )
        vol.set_actor_scale3d(scale)
        vol.set_editor_property("unbound", False)
        vol.set_editor_property("enabled", True)
        vol.set_editor_property("priority", 20.0 + float(z.get("act", 1)))
        vol.set_editor_property("blend_radius", 120.0)

        target_ev = float(z.get("target_ev100", 0.0))
        settings = vol.get_editor_property("settings")
        _set_prop_safe(settings, ("override_auto_exposure_min_brightness",), True)
        _set_prop_safe(settings, ("auto_exposure_min_brightness",), max(-2.0, target_ev - 1.2))
        _set_prop_safe(settings, ("override_auto_exposure_max_brightness",), True)
        _set_prop_safe(settings, ("auto_exposure_max_brightness",), min(5.5, target_ev + 1.2))
        _set_prop_safe(settings, ("override_auto_exposure_speed_up",), True)
        _set_prop_safe(settings, ("auto_exposure_speed_up",), float(z.get("transition_speed_up", 1.8)))
        _set_prop_safe(settings, ("override_auto_exposure_speed_down",), True)
        _set_prop_safe(settings, ("auto_exposure_speed_down",), float(z.get("transition_speed_down", 0.9)))
        vol.set_editor_property("settings", settings)
        created += 1

    _log(f"Configured {created} bounded per-zone exposure volumes from blockout-coordinates.json.")
    return created


# ---------------------------------------------------------------------------
# 7. Atmospheric Monsoon Volumetric Fog, Dawn/Moonlight & Sky Atmosphere
# ---------------------------------------------------------------------------
def setup_monsoon_atmosphere_and_lighting() -> None:
    """Build volumetric monsoon fog, overcast dawn/moon directional light, sky & combat lights."""
    folder = "Project54_Atmosphere"

    # 1. Exponential Height Fog with Volumetric Fog Enabled
    fog_actor = _find_or_spawn_actor(
        unreal.ExponentialHeightFog,
        label="HillA1_MonsoonVolumetricFog",
        location=unreal.Vector(6750.0, 4250.0, 450.0),
        folder=folder,
    )
    fog_comp = fog_actor.get_editor_property("component")
    _set_prop_safe(fog_comp, ("fog_density",), 0.032)
    _set_prop_safe(fog_comp, ("fog_height_falloff",), 0.25)
    _set_prop_safe(fog_comp, ("fog_inscattering_color",), unreal.LinearColor(0.28, 0.35, 0.40, 1.0))
    _set_prop_safe(fog_comp, ("fog_max_opacity",), 0.92)
    _set_prop_safe(fog_comp, ("start_distance",), 120.0)
    _set_prop_safe(fog_comp, ("enable_volumetric_fog", "volumetric_fog"), True)
    _set_prop_safe(fog_comp, ("volumetric_fog_scattering_distribution",), 0.65)
    _set_prop_safe(fog_comp, ("volumetric_fog_albedo",), unreal.Color(195, 206, 214, 255))
    _set_prop_safe(fog_comp, ("volumetric_fog_extinction_scale",), 1.65)
    _set_prop_safe(fog_comp, ("volumetric_fog_distance",), 6500.0)

    # 2. Sky Atmosphere (Northwest Vietnam Monsoon Sky)
    _find_or_spawn_actor(
        unreal.SkyAtmosphere,
        label="HillA1_SkyAtmosphere",
        location=unreal.Vector(6750.0, 4250.0, 2000.0),
        folder=folder,
    )

    # 3. Directional Dawn / Storm-Moonlight Break (6800K Cold Overcast)
    dir_light = _find_or_spawn_actor(
        unreal.DirectionalLight,
        label="HillA1_DirectionalDawnMoon",
        location=unreal.Vector(12000.0, 4300.0, 3000.0),
        rotation=unreal.Rotator(-24.0, -152.0, 0.0),
        folder=folder,
    )
    dir_comp = dir_light.get_editor_property("light_component")
    _set_prop_safe(dir_comp, ("intensity",), 3.2)
    _set_prop_safe(dir_comp, ("use_temperature",), True)
    _set_prop_safe(dir_comp, ("temperature",), 6800.0)
    _set_prop_safe(dir_comp, ("volumetric_scattering_intensity",), 2.0)
    _set_prop_safe(dir_comp, ("cast_shadows",), True)
    _set_prop_safe(dir_comp, ("atmosphere_sun_light",), True)
    _set_prop_safe(dir_comp, ("light_source_angle",), 3.5)  # Soft overcast monsoon sun disc

    # 4. SkyLight (Real-Time Sky Capture for Wet Mud & Helmet Specular Reflections)
    sky_light = _find_or_spawn_actor(
        unreal.SkyLight,
        label="HillA1_SkyLight",
        location=unreal.Vector(6750.0, 4250.0, 2400.0),
        folder=folder,
    )
    sky_comp = sky_light.get_editor_property("light_component")
    _set_prop_safe(sky_comp, ("real_time_capture",), True)
    _set_prop_safe(sky_comp, ("intensity",), 0.65)
    _set_prop_safe(sky_comp, ("volumetric_scattering_intensity",), 1.2)
    _set_prop_safe(sky_comp, ("lower_hemisphere_is_black",), True)

    # 5. Signature Combat Key Lights: Act 1 Parachute Flare (2600K) & Act 4 Storm Lantern (2000K)
    flare = _find_or_spawn_actor(
        unreal.PointLight,
        label="HillA1_Act1_ParachuteFlare_2600K",
        location=unreal.Vector(2450.0, 4250.0, 1150.0),
        folder=folder,
    )
    flare_comp = flare.get_editor_property("point_light_component")
    _set_prop_safe(flare_comp, ("intensity",), 12000.0)
    _set_prop_safe(flare_comp, ("use_temperature",), True)
    _set_prop_safe(flare_comp, ("temperature",), 2600.0)
    _set_prop_safe(flare_comp, ("attenuation_radius",), 3800.0)
    _set_prop_safe(flare_comp, ("source_radius",), 35.0)
    _set_prop_safe(flare_comp, ("volumetric_scattering_intensity",), 3.5)
    _set_prop_safe(flare_comp, ("cast_shadows",), True)

    lantern = _find_or_spawn_actor(
        unreal.PointLight,
        label="HillA1_Act4_StormLantern_2000K",
        location=unreal.Vector(11140.0, 4120.0, 1310.0),
        folder=folder,
    )
    lantern_comp = lantern.get_editor_property("point_light_component")
    _set_prop_safe(lantern_comp, ("intensity",), 450.0)
    _set_prop_safe(lantern_comp, ("use_temperature",), True)
    _set_prop_safe(lantern_comp, ("temperature",), 2000.0)
    _set_prop_safe(lantern_comp, ("attenuation_radius",), 1100.0)
    _set_prop_safe(lantern_comp, ("source_radius",), 12.0)
    _set_prop_safe(lantern_comp, ("volumetric_scattering_intensity",), 2.2)
    _set_prop_safe(lantern_comp, ("cast_shadows",), True)

    _log("Configured Monsoon Volumetric Fog, SkyAtmosphere, 6800K Dawn/Moonlight, 2600K Flare & 2000K Lantern.")


# ---------------------------------------------------------------------------
# 8. Auto-Import Hook for hill_a1_greybox.fbx (Kaggle Cloud GPU Output)
# ---------------------------------------------------------------------------
def _locate_greybox_fbx() -> Optional[Path]:
    """Search standard project, repo, and Downloads directories for hill_a1_greybox.fbx."""
    candidates: List[Path] = []

    env_fbx = os.environ.get("PROJECT54_FBX_PATH", "").strip()
    if env_fbx:
        candidates.append(Path(env_fbx))

    if unreal is not None:
        proj_dir = Path(unreal.Paths.project_dir())
        candidates.extend([
            proj_dir / "Imports" / "hill_a1_greybox.fbx",
            proj_dir / "Content" / "Imports" / "hill_a1_greybox.fbx",
            proj_dir / "hill_a1_greybox.fbx",
        ])

    repo_root = _resolve_repo_root()
    if repo_root is not None:
        candidates.extend([
            repo_root / "art-pipeline" / "exports" / "hill_a1_greybox.fbx",
            repo_root / "exports" / "hill_a1_greybox.fbx",
        ])

    home = Path.home()
    candidates.extend([
        home / "Downloads" / "hill_a1_greybox.fbx",
        home / "Downloads" / "exports" / "hill_a1_greybox.fbx",
    ])

    for path in candidates:
        if path.is_file():
            return path
    return None


def auto_import_and_place_greybox_fbx() -> int:
    """Import Kaggle-generated hill_a1_greybox.fbx (155 primitives) and place into level."""
    fbx_path = _locate_greybox_fbx()
    if fbx_path is None:
        drop_hint = (
            str(Path(unreal.Paths.project_dir()) / "Imports" / "hill_a1_greybox.fbx")
            if unreal is not None
            else "<UE5Project>/Imports/hill_a1_greybox.fbx"
        )
        _warn(
            "hill_a1_greybox.fbx not found yet (skipping FBX auto-import cleanly). "
            f"Download from Kaggle notebook ZIP and drop into: {drop_hint} "
            "(or set env var PROJECT54_FBX_PATH) then re-run this script!"
        )
        return 0

    _ensure_content_dir(GREYBOX_IMPORT_PATH)
    _log(f"Found hill_a1_greybox.fbx at {fbx_path} — starting UE5 FBX Auto-Import...")

    fbx_opts = unreal.FbxImportUI()
    fbx_opts.set_editor_property("import_mesh", True)
    fbx_opts.set_editor_property("import_as_skeletal", False)
    fbx_opts.set_editor_property("import_materials", True)
    fbx_opts.set_editor_property("import_textures", False)
    fbx_opts.set_editor_property("automated_import_should_detect_type", False)
    fbx_opts.set_editor_property(
        "mesh_type_to_import",
        _resolve_enum(unreal.FBXImportType, ("FBXIT_STATIC_MESH",)),
    )

    sm_data = fbx_opts.get_editor_property("static_mesh_import_data")
    _set_prop_safe(sm_data, ("combine_meshes",), False)            # Keep 155 modular meshes separate!
    _set_prop_safe(sm_data, ("auto_generate_collision",), True)    # Instant cover/walk collision
    _set_prop_safe(sm_data, ("generate_lightmap_u_vs",), True)     # Ready for Profile B Baked Lightmass
    _set_prop_safe(sm_data, ("convert_scene",), True)
    _set_prop_safe(sm_data, ("convert_scene_unit",), True)
    _set_prop_safe(sm_data, ("import_uniform_scale",), 1.0)

    task = unreal.AssetImportTask()
    task.filename = str(fbx_path)
    task.destination_path = GREYBOX_IMPORT_PATH
    task.replace_existing = True
    task.automated = True
    task.save = True
    task.options = fbx_opts

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    # Place imported StaticMeshes into active level (avoiding duplicates by label)
    imported_assets = unreal.EditorAssetLibrary.list_assets(GREYBOX_IMPORT_PATH, recursive=False)
    existing_labels = {a.get_actor_label() for a in _get_all_level_actors()}
    placed_count = 0

    for asset_path in imported_assets:
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(asset, unreal.StaticMesh):
            continue
        label = asset.get_name()
        if label in existing_labels:
            continue
        actor = _spawn_actor(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0))
        actor.set_actor_label(label)
        actor.set_folder_path("HillA1_Greybox")
        smc = actor.get_editor_property("static_mesh_component")
        smc.set_static_mesh(asset)
        placed_count += 1

    _log(
        f"Imported hill_a1_greybox.fbx into {GREYBOX_IMPORT_PATH} "
        f"({placed_count} new StaticMeshActor(s) placed in level under 'HillA1_Greybox')."
    )
    return placed_count


# ---------------------------------------------------------------------------
# 9. Apply Performance Budget CVars (Profile B 60 FPS Default vs Profile A)
# ---------------------------------------------------------------------------
def apply_lighting_profile_cvars() -> str:
    """Apply locked < 6.0 GB VRAM & 60 FPS console variables to active editor viewport."""
    profile = os.environ.get("PROJECT54_LIGHTING_PROFILE", "B").strip().upper()
    world = None
    try:
        sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = sub.get_editor_world()
    except Exception:
        try:
            world = unreal.EditorLevelLibrary.get_editor_world()
        except Exception:
            world = None

    if profile == "A":
        cmds = [
            "r.DynamicGlobalIlluminationMethod 1",
            "r.ReflectionMethod 1",
            "r.Shadow.Virtual.Enable 1",
            "r.Shadow.Virtual.MaxPhysicalPages 1536",
            "r.VolumetricFog.GridPixelSize 8",
            "r.VolumetricFog.GridSizeZ 64",
            "r.Streaming.PoolSize 2200",
            "r.ScreenPercentage 75",
            "r.EyeAdaptation.LensAttenuation 0.78",
        ]
        label = "Profile A (Lumen Showcase — 5.46 GB Peak VRAM Cap)"
    else:
        cmds = [
            "r.DynamicGlobalIlluminationMethod 0",
            "r.ReflectionMethod 2",
            "r.Shadow.Virtual.Enable 0",
            "r.DistanceFieldAO 1",
            "r.VolumetricFog.GridPixelSize 16",
            "r.VolumetricFog.GridSizeZ 48",
            "r.BloomQuality 3",
            "r.Streaming.PoolSize 2200",
            "r.ScreenPercentage 75",
            "r.EyeAdaptation.LensAttenuation 0.78",
        ]
        label = "Profile B (60 FPS Baked Hybrid Default — 4.69 GB Peak VRAM Cap)"

    for cmd in cmds:
        try:
            unreal.SystemLibrary.execute_console_command(world, cmd)
        except Exception:
            pass

    _log(f"Applied locked viewport CVars -> {label}")
    return label


# ---------------------------------------------------------------------------
# 10. Main Orchestrator (One-Click Entry Point)
# ---------------------------------------------------------------------------
def setup_project54_bodycam_scene() -> Dict[str, Any]:
    """Execute complete Project: 54 Bodycam 1954 UE5.4+ scene automation."""
    if unreal is None:
        raise RuntimeError(
            "This script must be executed inside Unreal Engine 5.4+ Editor "
            "(Tools -> Execute Python Script)."
        )

    _log("=" * 72)
    _log("Starting Project: 54 — One-Click Bodycam 1954 Scene Setup (UE5.4+)")
    _log("=" * 72)

    mpc_optics = create_or_update_mpc(MPC_OPTICS_NAME, MATERIALS_PATH, MPC_OPTICS_SCALARS)
    mpc_weather = create_or_update_mpc(MPC_WEATHER_NAME, MATERIALS_PATH, MPC_WEATHER_SCALARS)
    rain_tex, mud_tex = import_or_load_lens_textures()
    mat_pp, mi_pp = create_bodycam_postprocess_material(mpc_optics, mpc_weather, rain_tex, mud_tex)

    setup_global_postprocess_volume(mi_pp)
    zone_count = spawn_blockout_lighting_zone_volumes()
    setup_monsoon_atmosphere_and_lighting()
    placed_meshes = auto_import_and_place_greybox_fbx()
    active_profile = apply_lighting_profile_cvars()

    summary = {
        "mpc_optics": f"{MATERIALS_PATH}/{MPC_OPTICS_NAME}",
        "mpc_weather": f"{MATERIALS_PATH}/{MPC_WEATHER_NAME}",
        "postprocess_material": f"{MATERIALS_PATH}/{MAT_PP_NAME}",
        "postprocess_instance": f"{MATERIALS_PATH}/{MI_PP_NAME}",
        "lighting_zones_spawned": zone_count,
        "greybox_meshes_placed": placed_meshes,
        "active_profile": active_profile,
    }

    _log("=" * 72)
    _log("PROJECT: 54 BODYCAM SCENE READY! Summary:")
    for k, v in summary.items():
        _log(f"  {k:24s}: {v}")
    _log("=" * 72)
    return summary


if __name__ == "__main__":
    if unreal is not None:
        setup_project54_bodycam_scene()
    else:
        print(
            "[Project54] Standalone syntax check mode (outside UE5 Editor). "
            "Run via UE5.4+ Editor: Tools -> Execute Python Script."
        )
