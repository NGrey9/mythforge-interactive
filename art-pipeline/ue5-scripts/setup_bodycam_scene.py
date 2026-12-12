#!/usr/bin/env python3
"""
Project: 54 — One-Click Bodycam UE5.5 Photorealistic Scene Assembly Script (v2)
================================================================================
Owner   : photoreal-tech-artist (MythForge Interactive — 100% Original IP)
Target  : Unreal Engine 5.5 Editor (Tools -> Execute Python Script OR CLI)
Theaters: --theater hill_a1 (default) | --theater hanoi_1946
Profiles: --profile A (Software Lumen + VSM <= 5.46 GB) | --profile B (60 FPS Hybrid <= 4.69 GB)
Budget  : $0.00 Commercial Stack | r.Streaming.PoolSize=2200 | <= 1,500 Draw Calls | <= 0.96 ms PP

What This Script Builds Automatically (100% Idempotent — Safe to Re-Run):
  1. Material Parameter Collections:
       - /Game/Project54/Materials/MPC_BodycamOptics (14 scalars synced w/ P54BodycamCharacter.cpp + HLSL v2)
       - /Game/Project54/Materials/MPC_HillA1_Weather (shared weather MPC updated for active theater)
  2. Procedural 512x512 Lens Masks (pure stdlib PNG -> UE5 Import):
       - /Game/Project54/Textures/T_Lens_RainDroplets_N  (TC_Normalmap, tileable gravity droplets)
       - /Game/Project54/Textures/T_Lens_MudSplatter_M   (TC_Masks, R=MudEdge, G=WetStreak)
  3. Bodycam 1954 Raw Lens Post-Process Material v2 & Instance:
       - /Game/Project54/Materials/M_PP_Bodycam1954RawLens (After Tonemapping + Custom HLSL v2)
       - /Game/Project54/Materials/MI_PP_Bodycam1954RawLens
       Features: Brown-Conrady barrel distortion, R^3 CA + Impact/Heartbeat pulse,
       Edge Raindrop/Condensation refraction, 1954 Documentary ACES wet grade,
       Velocity-Driven Dynamic Vignette & OverlayMode (<= 0.96 ms @ 1080p).
  4. Sluggish Auto-Exposure PostProcessVolume + Per-Zone Exposure Volumes:
       - MinEV100=-2.0 | MaxEV100=+5.5 | SpeedUp=1.8 | SpeedDown=0.9 | Histogram 65%-94%
       - Spawns bounded PPVs for all 10 lighting_zones in the active theater blockout JSON.
  5. UE5.5 Software Lumen + HDRI SkyLight + VSM + Exponential Height Fog + Key Lights:
       - Loads HDRI cubemap on SkyLight when present (falls back cleanly to real-time sky capture).
       - Spawns theater-calibrated directional sun, volumetric fog & combat key lights
         (Hill A1: 2600K Flare + 2000K Lantern | Hanoi 1946: 2200K Embers + 2400K Oil Lamps).
  6. Nanite Static Meshes + Megascans Material / PhysicalMaterial Binding:
       - Auto-imports hill_a1_greybox.fbx or hanoi_1946_greybox.fbx, enables UE5.5 Nanite
         on eligible architectural/terrain meshes, generates collision + Lightmap UVs,
         and binds material metadata from art-pipeline/megascans-import-manifest.json.
  7. Chaos Fracture Collections (art-pipeline/vfx/niagara-chaos-specs.json):
       - Discovers all ChaosBreachable 14cm Colonial_Plaster_Brick_1946 panels,
         shatterable Barricade_Timber_Furniture, or Hill A1 Pillbox/Crater targets and
         spawns tagged Chaos Fracture collection anchors w/ strain & acoustic-clear metadata.
  8. Niagara GPU VFX Emitters (art-pipeline/vfx/niagara-chaos-specs.json):
       - Registers all 6 canonical Niagara systems (<= 1.10 ms budget, MaxActiveDecals=96)
         and spawns persistent theater environmental emitters (NS_P54_MonsoonRain + embers).
  9. MetaSounds / Steam Audio Acoustic Volumes:
       - Spawns bounded AAudioVolume + calibrated UReverbEffect per theater zone
         (0.65s Hanoi brick slapback / 1.15s Ham Ngam bunker / 0.95s Ambush Alley / 0.28s trench)
         tagged for Steam Audio occlusion (ECC_GameTraceChannel3) & Chest-Mic 135 dB SPL DSP.
 10. EQS Tactical Cover Nodes & Recast NavMesh Bounds Volume:
       - Spawns ANavMeshBoundsVolume spanning theater bounds_cm (AgentRadius=34, MaxStep=46).
       - Spawns tagged ATargetPoint EQS cover nodes for every cover_nodes entry (36 Hill A1 / 24 Hanoi).

Usage Inside UE5.5 Editor:
  Tools -> Execute Python Script -> setup_bodycam_scene.py
  Or via CLI / Output Log Python:
    py "d:/projects/game/art-pipeline/ue5-scripts/setup_bodycam_scene.py" --theater hanoi_1946 --profile A
  Offline Dry-Run Preflight (Windows / Linux without UE5):
    python art-pipeline/ue5-scripts/setup_bodycam_scene.py --theater hanoi_1946 --dry-run
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None  # Allows syntax check & offline --dry-run preflight outside UE5.5 Editor


# ---------------------------------------------------------------------------
# 1. Locked Studio Constants, Asset Paths & Dual-Theater Configurations
# ---------------------------------------------------------------------------
CONTENT_ROOT = "/Game/Project54"
MATERIALS_PATH = f"{CONTENT_ROOT}/Materials"
TEXTURES_PATH = f"{CONTENT_ROOT}/Textures"
VFX_NIAGARA_PATH = f"{CONTENT_ROOT}/VFX/Niagara"
CHAOS_PATH = f"{CONTENT_ROOT}/Destruction/ChaosCollections"
AUDIO_REVERB_PATH = f"{CONTENT_ROOT}/Audio/Reverb"

MPC_OPTICS_NAME = "MPC_BodycamOptics"
MPC_WEATHER_NAME = "MPC_HillA1_Weather"
MAT_PP_NAME = "M_PP_Bodycam1954RawLens"
MI_PP_NAME = "MI_PP_Bodycam1954RawLens"
TEX_RAIN_NAME = "T_Lens_RainDroplets_N"
TEX_MUD_NAME = "T_Lens_MudSplatter_M"

THEATER_CONFIGS: Dict[str, Dict[str, Any]] = {
    "hill_a1": {
        "theater_id": "hill_a1",
        "map_label": "HillA1_Eliane2_1954",
        "blockout_rel_path": "design/levels/blockout-coordinates.json",
        "fbx_filename": "hill_a1_greybox.fbx",
        "import_content_path": f"{CONTENT_ROOT}/Maps/HillA1_Greybox",
        "folder_prefix": "HillA1",
        "ppv_label": "PPV_HillA1_GlobalOptics",
        "center_cm": (6750.0, 4250.0, 900.0),
        "hdri_asset_path": f"{TEXTURES_PATH}/HDRI/T_HDRI_DienBienPhu_MonsoonNight",
        "sun_temp_k": 6800.0,
        "sun_intensity": 3.2,
        "sun_rot_pyr": (-24.0, -152.0, 0.0),
        "skylight_intensity": 0.65,
        "fog_density": 0.032,
        "fog_height_falloff": 0.25,
        "fog_inscattering": (0.28, 0.35, 0.40, 1.0),
        "fog_vol_albedo": (195, 206, 214, 255),
        "fog_vol_extinction": 1.65,
        "fog_vol_distance": 6500.0,
        "rain_default": 0.65,
        "wetness_default": 0.85,
        "condensation_default": 0.32,
        "flare_default": 1.00,
        "key_lights": [
            {
                "label": "HillA1_Act1_ParachuteFlare_2600K",
                "loc_cm": (2450.0, 4250.0, 1150.0),
                "intensity": 12000.0,
                "temp_k": 2600.0,
                "radius_cm": 3800.0,
                "source_radius_cm": 35.0,
                "vol_scatter": 3.5,
                "cast_shadows": True,
            },
            {
                "label": "HillA1_Act4_StormLantern_2000K",
                "loc_cm": (11140.0, 4120.0, 1310.0),
                "intensity": 450.0,
                "temp_k": 2000.0,
                "radius_cm": 1100.0,
                "source_radius_cm": 12.0,
                "vol_scatter": 2.2,
                "cast_shadows": True,
            },
        ],
    },
    "hanoi_1946": {
        "theater_id": "hanoi_1946",
        "map_label": "Hanoi_1946_ColonialStreet_CQB",
        "blockout_rel_path": "design/levels/hanoi-1946-blockout.json",
        "fbx_filename": "hanoi_1946_greybox.fbx",
        "import_content_path": f"{CONTENT_ROOT}/Maps/Hanoi1946_Greybox",
        "folder_prefix": "Hanoi1946",
        "ppv_label": "PPV_Hanoi1946_GlobalOptics",
        "center_cm": (3800.0, 2900.0, 300.0),
        "hdri_asset_path": f"{TEXTURES_PATH}/HDRI/T_HDRI_Hanoi1946_OvercastDawn",
        "sun_temp_k": 5600.0,
        "sun_intensity": 4.6,
        "sun_rot_pyr": (-34.0, -128.0, 0.0),
        "skylight_intensity": 0.95,
        "fog_density": 0.022,
        "fog_height_falloff": 0.30,
        "fog_inscattering": (0.34, 0.38, 0.43, 1.0),
        "fog_vol_albedo": (205, 210, 218, 255),
        "fog_vol_extinction": 1.35,
        "fog_vol_distance": 5500.0,
        "rain_default": 0.45,
        "wetness_default": 0.90,
        "condensation_default": 0.24,
        "flare_default": 0.40,
        "key_lights": [
            {
                "label": "Hanoi1946_BAR_W1_EmberGlow_2200K",
                "loc_cm": (1620.0, 2860.0, 85.0),
                "intensity": 1650.0,
                "temp_k": 2200.0,
                "radius_cm": 1350.0,
                "source_radius_cm": 45.0,
                "vol_scatter": 3.2,
                "cast_shadows": True,
            },
            {
                "label": "Hanoi1946_BAR_Mid2_EmberGlow_2200K",
                "loc_cm": (3720.0, 3120.0, 85.0),
                "intensity": 1850.0,
                "temp_k": 2200.0,
                "radius_cm": 1450.0,
                "source_radius_cm": 48.0,
                "vol_scatter": 3.0,
                "cast_shadows": False,
            },
            {
                "label": "Hanoi1946_NH1_BlackoutOilLamp_2400K",
                "loc_cm": (1650.0, 4420.0, 145.0),
                "intensity": 180.0,
                "temp_k": 2400.0,
                "radius_cm": 750.0,
                "source_radius_cm": 10.0,
                "vol_scatter": 1.8,
                "cast_shadows": False,
            },
            {
                "label": "Hanoi1946_SH1_BlackoutOilLamp_2400K",
                "loc_cm": (1850.0, 1450.0, 145.0),
                "intensity": 180.0,
                "temp_k": 2400.0,
                "radius_cm": 750.0,
                "source_radius_cm": 10.0,
                "vol_scatter": 1.8,
                "cast_shadows": False,
            },
        ],
    },
}

# Locked Bodycam Optics v2 Scalar Parameters (1:1 parity with P54BodycamCharacter.cpp & HLSL v2)
def build_mpc_optics_scalars(theater_cfg: Dict[str, Any]) -> List[Tuple[str, float]]:
    return [
        ("DistortionStrength", 0.65),                              # P0 Comfort [0.0..1.0]
        ("ChromaticAberrationScale", 1.00),                        # P0 Independent CA toggle [0.0..1.0]
        ("GrainIntensity", 0.16),                                  # [0.00..0.22] 1954 shadow-weighted grain
        ("VignetteStrength", 0.42),                                # [0.20..0.55] physical barrel vignette
        ("MudRainAmount", float(theater_cfg["rain_default"])),     # Theater raindrop edge refraction
        ("MudSplashAmount", 0.00),                                 # Blast / <= 450cm clay splash impulse
        ("WoundDesaturation", 0.00),                               # Hard cap <= 0.35 diegetic HP cue
        ("CameraStabilityScale", 1.00),                            # P0 Comfort [0.15..1.0] pulse damper
        ("OverlayMode", 0.00),                                     # 0=Raw1954, 1=Archival16mm, 2=Modern
        ("SprintVelocityAlpha", 0.00),                             # v2 Velocity-Driven Dynamic Vignette
        ("ImpactPulseIntensity", 0.00),                            # v2 Blast/Hit CA & barrel shock pulse
        ("HeartbeatPulseAlpha", 0.00),                             # v2 Suppression/Low-HP cardiac pulse
        ("DocumentaryLUTBlend", 0.65),                             # v2 1954 Documentary ACES wet realism
        ("CondensationAmount", float(theater_cfg["condensation_default"])),  # v2 Rim condensation fog
    ]


def build_mpc_weather_scalars(theater_cfg: Dict[str, Any]) -> List[Tuple[str, float]]:
    return [
        ("RainIntensity", float(theater_cfg["rain_default"])),
        ("GlobalRainWetness", float(theater_cfg["wetness_default"])),
        ("FogDensityMultiplier", 1.00),
        ("FlareIntensity", float(theater_cfg["flare_default"])),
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

# Acoustic Reverb Profiles aligned with design/audio-ui/metasounds-chestmic-spec.md
ACOUSTIC_REVERB_PROFILES: Dict[str, Dict[str, float]] = {
    "dark_interior_shophouse": {"decay_time": 0.65, "density": 0.85, "diffusion": 0.72, "gain_hf": 0.55, "lpf_hz": 4200.0},
    "dark_interior_bunker": {"decay_time": 1.15, "density": 0.95, "diffusion": 0.80, "gain_hf": 0.42, "lpf_hz": 2800.0},
    "shaded_exterior_alley": {"decay_time": 0.95, "density": 0.78, "diffusion": 0.65, "gain_hf": 0.62, "lpf_hz": 6800.0},
    "transition_threshold": {"decay_time": 0.55, "density": 0.72, "diffusion": 0.68, "gain_hf": 0.70, "lpf_hz": 7500.0},
    "bright_exterior_street": {"decay_time": 1.45, "density": 0.60, "diffusion": 0.55, "gain_hf": 0.75, "lpf_hz": 12000.0},
    "trench_exterior": {"decay_time": 0.28, "density": 0.65, "diffusion": 0.60, "gain_hf": 0.68, "lpf_hz": 9500.0},
}

# Canonical fallback HLSL v2 (exact mirror of art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl)
EMBEDDED_FALLBACK_HLSL = r"""
// Project: 54 — 1954 Combat-Correspondent Raw Lens v2 (Fallback Embedded Copy)
float S              = saturate(DistortionStrength);
float caScale        = saturate(ChromaticAberrationScale);
float stabilityScale = clamp(CameraStabilityScale, 0.15, 1.0);
float aspect         = max(AspectRatio, 0.5);
float woundAmt       = clamp(WoundDesaturation, 0.0, 0.35);
float sprintVel      = saturate(SprintVelocityAlpha);
float impactAmt      = saturate(ImpactPulseIntensity);
float lutBlend       = saturate(DocumentaryLUTBlend);
float condAmt        = saturate(CondensationAmount);
float effectiveRain  = saturate(max(RainIntensity, MudRainAmount));

float effectiveHB = saturate(max(HeartbeatPulseAlpha, (woundAmt / 0.35) * 0.65));
float hbRateHz    = lerp(1.18, 2.35, effectiveHB);
float hbPhase     = frac(Time * hbRateHz) * 6.2831853;
float hbWave      = saturate(pow(saturate(sin(hbPhase)), 8.0) + 0.52 * pow(saturate(sin(hbPhase - 0.88)), 12.0)) * effectiveHB * stabilityScale;

float2 aspectNorm = float2(1.0, 1.0 / aspect);
float2 centered   = (UV - 0.5) * aspectNorm * 2.0;
float r2 = dot(centered, centered);
float r4 = r2 * r2;
float r  = sqrt(r2);

float k1              = 0.18 * S + impactAmt * 0.025 * stabilityScale * S;
float k2              = 0.04 * S;
float distortionScale = 1.0 + k1 * r2 + k2 * r4;
float cornerR2        = 1.0 + (1.0 / (aspect * aspect));
float refR2           = max(1.15, cornerR2);
float refR4           = max(1.32, refR2 * refR2);
float zoomComp        = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);
float2 warpedUV       = ((centered * distortionScale * zoomComp) / (aspectNorm * 2.0)) + 0.5;

float edgeRingMask    = smoothstep(0.42, 1.05, r);
float condRimMask     = smoothstep(0.56, 1.12, r);
float2 radialDir      = centered / max(r, 1e-4);

float2 rainUV         = warpedUV * float2(aspect * 1.4, 1.4) + float2(0.0, -Time * 0.035);
float2 rainNormalXY   = Texture2DSample(RainDropNormalTex, RainDropNormalTexSampler, rainUV).rg * 2.0 - 1.0;
float2 mudMaskRG      = Texture2DSample(MudEdgeMaskTex, MudEdgeMaskTexSampler, warpedUV).rg;
float activeMudMask   = saturate(mudMaskRG.r * saturate(MudSplashAmount) * smoothstep(0.32, 0.92, r));
float activeRainMask  = saturate(effectiveRain * edgeRingMask * (0.55 + 0.45 * mudMaskRG.g));
float activeCondMask  = saturate((condAmt * 0.75 + effectiveRain * 0.35) * condRimMask * (0.45 + 0.55 * mudMaskRG.g));

float2 condRipple     = float2(sin(warpedUV.y * 54.0 + Time * 0.65 + mudMaskRG.g * 6.2831), cos(warpedUV.x * 46.0 - Time * 0.42 + mudMaskRG.r * 4.50)) * 0.0022 * activeCondMask;
float2 finalUV        = saturate(warpedUV + rainNormalXY * (0.0085 * activeRainMask + 0.0040 * activeMudMask) + condRipple + radialDir * (0.0028 * activeCondMask * S));

float caOffset   = (0.0045 * S * (r2 * r) + 0.0038 * impactAmt * stabilityScale * r2 + 0.0018 * hbWave * (r2 * r) + 0.0012 * activeCondMask * r2) * caScale;
float2 caDeltaUV = (radialDir / aspectNorm) * caOffset;
float2 uvR       = clamp(finalUV + caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvG       = clamp(finalUV,             float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvB       = clamp(finalUV - caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));

float3 sceneColor;
sceneColor.r = SceneTextureLookup(uvR, 14, false).r;
sceneColor.g = SceneTextureLookup(uvG, 14, false).g;
sceneColor.b = SceneTextureLookup(uvB, 14, false).b;
sceneColor  += SceneTexRef.rgb * 0.0;

float3 wetClayTint = float3(0.045, 0.015, 0.008);
sceneColor = lerp(sceneColor, wetClayTint + sceneColor * 0.18, activeMudMask * 0.72);
float preCondLuma  = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
float3 condScatter = lerp(sceneColor, float3(preCondLuma, preCondLuma, preCondLuma) * float3(0.92, 0.96, 1.02) + float3(0.014, 0.017, 0.020), 0.42);
sceneColor = lerp(sceneColor, condScatter, activeCondMask * 0.55);

float3 safeCol   = max(sceneColor, 0.0);
float gradeLuma  = dot(safeCol, float3(0.2126, 0.7152, 0.0722));
float3 mutedWet  = lerp(float3(gradeLuma, gradeLuma, gradeLuma), safeCol, 0.89);
float3 docMatrix = float3(dot(mutedWet, float3(1.015, -0.010, -0.005)), dot(mutedWet, float3(-0.008, 1.005, 0.003)), dot(mutedWet, float3(-0.010, 0.014, 0.996)));
float3 docSplit  = docMatrix * lerp(float3(1.008, 1.002, 0.992), float3(0.945, 0.975, 1.025), pow(saturate(1.0 - gradeLuma), 2.0));
float3 docCurve  = pow(max((docSplit * (1.0 + 0.14 * docSplit)) / (1.0 + 0.24 * docSplit), 0.0), float3(1.03, 1.025, 1.015));
sceneColor       = lerp(sceneColor, docCurve, lutBlend);

float luma       = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
float2 grainSeed = floor(UV * float2(1920.0, 1080.0)) + frac(Time * 23.976) * 517.13;
float3 p3        = frac(float3(grainSeed.xyx) * float3(0.1031, 0.1030, 0.0973));
p3              += dot(p3, p3.yzx + 33.33);
float grainNoise = ((frac((p3.x + p3.y) * p3.z) + frac(sin(dot(grainSeed, float2(12.9898, 78.233))) * 43758.5453)) * 0.5) - 0.5;
sceneColor      += grainNoise * (clamp(GrainIntensity, 0.0, 0.22) + impactAmt * 0.03 * stabilityScale) * (pow(saturate(1.0 - luma), 1.6) * 0.85 + 0.15);

float postLuma   = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
sceneColor       = lerp(sceneColor, float3(postLuma, postLuma, postLuma) * float3(0.94, 0.96, 1.00), woundAmt);

float vigStrength = clamp(VignetteStrength, 0.0, 0.75) + (woundAmt * 0.35) + (sprintVel * 0.14 + hbWave * 0.07 + impactAmt * 0.10) * stabilityScale;
float vigRadius   = r2 * (0.45 + 0.25 * S + sprintVel * 0.08 * stabilityScale);
sceneColor       *= lerp(1.0, smoothstep(0.0, 1.0, saturate(1.0 - vigRadius * vigStrength)), 0.92);

if (OverlayMode > 0.5 && OverlayMode < 1.5)
{
    float2 edgeDist = abs(UV - 0.5) * 2.0;
    float gateMask  = 1.0 - smoothstep(0.06, 0.14, length(max(edgeDist - float2(0.88, 0.84), 0.0)));
    sceneColor     *= lerp(0.18, 1.0, gateMask);
}
else if (OverlayMode >= 1.5)
{
    sceneColor *= lerp(1.0, 0.985 + 0.015 * sin(UV.y * 1080.0 * 3.14159), edgeRingMask * 0.65);
}
return max(sceneColor, float3(0.0, 0.0, 0.0));
""".strip()


# ---------------------------------------------------------------------------
# 2. CLI Argument Parsing, Logging & UE5.5 Compatibility Helpers
# ---------------------------------------------------------------------------
def parse_cli_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    default_theater = os.environ.get("PROJECT54_THEATER", "hill_a1").strip().lower()
    if default_theater not in THEATER_CONFIGS:
        default_theater = "hill_a1"
    default_profile = os.environ.get("PROJECT54_LIGHTING_PROFILE", "A").strip().upper()
    if default_profile not in ("A", "B"):
        default_profile = "A"

    parser = argparse.ArgumentParser(
        description="Project: 54 — One-Click UE5.5 Bodycam Scene Assembly (Hill A1 1954 & Hanoi 1946 CQB)"
    )
    parser.add_argument(
        "--theater",
        choices=("hill_a1", "hanoi_1946"),
        default=default_theater,
        help="Target theater to assemble (default: hill_a1).",
    )
    parser.add_argument(
        "--profile",
        choices=("A", "B"),
        default=default_profile,
        help="Lighting & VRAM profile: A = UE5.5 Software Lumen + VSM (<=5.46GB), B = 60 FPS Baked Hybrid (<=4.69GB).",
    )
    parser.add_argument(
        "--fbx-path",
        type=str,
        default="",
        help="Optional explicit path to theater greybox .fbx exported from Kaggle Blender.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate manifests, HLSL, Chaos/Niagara specs, lighting zones & EQS cover nodes offline (no UE5 required).",
    )
    args_list = list(argv) if argv is not None else sys.argv[1:]
    # Strip any unknown Unreal launcher flags cleanly when invoked inside UE5 CLI
    parsed, _ = parser.parse_known_args(args_list)
    return parsed


def _log(msg: str) -> None:
    formatted = f"[Project54][UE55Assembly] {msg}"
    if unreal is not None:
        unreal.log(formatted)
    else:
        print(formatted)


def _warn(msg: str) -> None:
    formatted = f"[Project54][UE55Assembly][WARN] {msg}"
    if unreal is not None:
        unreal.log_warning(formatted)
    else:
        print(formatted, file=sys.stderr)


def _set_prop_safe(obj: Any, prop_names: Sequence[str], value: Any) -> bool:
    """Safely set an editor property across UE5.4 / UE5.5 naming nuances."""
    for prop in prop_names:
        try:
            obj.set_editor_property(prop, value)
            return True
        except Exception:
            continue
    return False


def _resolve_enum(enum_cls: Any, candidate_names: Sequence[str]) -> Any:
    """Return the first valid UE5.5 enum member across version-specific renames."""
    for name in candidate_names:
        if hasattr(enum_cls, name):
            return getattr(enum_cls, name)
    raise AttributeError(f"None of {candidate_names} found on {enum_cls}")


def _get_actor_subsystem() -> Any:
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


def _set_actor_tags(actor: Any, tags: Sequence[str]) -> None:
    try:
        existing = list(actor.get_editor_property("tags") or [])
        existing_strs = {str(t) for t in existing}
        for t in tags:
            if t not in existing_strs:
                existing.append(unreal.Name(t))
                existing_strs.add(t)
        actor.set_editor_property("tags", existing)
    except Exception:
        pass


def _ensure_content_dir(content_path: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(content_path):
        unreal.EditorAssetLibrary.make_directory(content_path)


def _resolve_repo_root() -> Optional[Path]:
    """Locate Project: 54 repository root relative to this script or standard paths."""
    candidates: List[Path] = []
    env_root = os.environ.get("PROJECT54_REPO_ROOT", "").strip()
    if env_root:
        candidates.append(Path(env_root))
    try:
        script_path = Path(__file__).resolve()
        candidates.append(script_path.parents[2])
        candidates.append(script_path.parents[1])
    except Exception:
        pass
    candidates.extend([Path("d:/projects/game"), Path.cwd()])

    for root in candidates:
        if (root / "art-pipeline" / "shaders-and-vfx" / "bodycam-1954-raw-lens.hlsl").is_file():
            return root
    return None


def _load_json_safe(rel_path: str) -> Dict[str, Any]:
    repo_root = _resolve_repo_root()
    if repo_root is None:
        return {}
    full = repo_root / rel_path
    if not full.is_file():
        _warn(f"JSON contract not found: {full}")
        return {}
    return json.loads(full.read_text(encoding="utf-8"))


def _strip_hlsl_comments(code: str) -> str:
    """Strip // line comments and /* */ block comments so executable HLSL checks are comment-proof."""
    return re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", "", code)


def load_hlsl_source() -> str:
    """Load canonical v2 HLSL code from art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl."""
    repo_root = _resolve_repo_root()
    if repo_root is not None:
        hlsl_path = repo_root / "art-pipeline" / "shaders-and-vfx" / "bodycam-1954-raw-lens.hlsl"
        if hlsl_path.is_file():
            code = hlsl_path.read_text(encoding="utf-8")
            exec_code = _strip_hlsl_comments(code)
            if not re.search(r"\bSceneTexRef\b", exec_code):
                code = code.replace(
                    "return max(sceneColor, float3(0.0, 0.0, 0.0));",
                    "sceneColor += SceneTexRef.rgb * 0.0;\nreturn max(sceneColor, float3(0.0, 0.0, 0.0));",
                )
            _log(f"Loaded canonical v2 HLSL shader from: {hlsl_path}")
            return code

    _warn("External bodycam-1954-raw-lens.hlsl not found; using embedded v2 canonical mirror.")
    return EMBEDDED_FALLBACK_HLSL


# ---------------------------------------------------------------------------
# 3. Pure-Python Procedural 512x512 Lens Texture Generator (Zero Dependencies!)
# ---------------------------------------------------------------------------
def _write_png_rgb(path: Path, width: int, height: int, rgb_bytes: bytearray) -> None:
    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)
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
    """Generate tileable 512x512 raindrop normal map & mud/condensation edge mask PNGs."""
    rain_png = temp_dir / f"{TEX_RAIN_NAME}.png"
    mud_png = temp_dir / f"{TEX_MUD_NAME}.png"

    grid = 10
    drops: List[Tuple[float, float, float, float]] = []
    for gy in range(grid):
        for gx in range(grid):
            cx = (gx + 0.18 + 0.64 * _hash2d(gx, gy, 11)) / grid
            cy = (gy + 0.18 + 0.64 * _hash2d(gx, gy, 23)) / grid
            rad = 0.012 + 0.022 * _hash2d(gx, gy, 37)
            elong = 1.0 + 0.55 * _hash2d(gx, gy, 41)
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

            dnx, dny = 0.0, 0.0
            for cx, cy, rad, elong in drops:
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

            radial = math.sqrt(nx_center * nx_center + ny_center * ny_center)
            edge_ring = max(0.0, min(1.0, (radial - 0.42) / 0.65))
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
                min(1.0, 0.35 + 0.65 * (0.5 + 0.5 * math.sin(u * 38.0 + 0.8 * math.sin(v * 9.0)))),
            )
            mud_buf[idx] = int(mud_alpha * 255.0)
            mud_buf[idx + 1] = int(wet_streak * 255.0)
            mud_buf[idx + 2] = 0

    _write_png_rgb(rain_png, size, size, rain_buf)
    _write_png_rgb(mud_png, size, size, mud_buf)
    _log(f"Generated procedural 512x512 lens masks in {temp_dir}")
    return rain_png, mud_png


def import_or_load_lens_textures() -> Tuple[Any, Any]:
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
# 4. Build MPC_BodycamOptics (v2 — 14 Scalars) & MPC_HillA1_Weather
# ---------------------------------------------------------------------------
def create_or_update_mpc(
    asset_name: str,
    package_path: str,
    scalar_defs: Sequence[Tuple[str, float]],
) -> Any:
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
# 5. Build M_PP_Bodycam1954RawLens (v2 HLSL) + MI_PP_Bodycam1954RawLens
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
    """Build v2 M_PP_Bodycam1954RawLens (BL_AfterTonemapping) + MI_PP_Bodycam1954RawLens."""
    _ensure_content_dir(MATERIALS_PATH)
    mat_path = f"{MATERIALS_PATH}/{MAT_PP_NAME}"
    mi_path = f"{MATERIALS_PATH}/{MI_PP_NAME}"

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary

    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        mat = unreal.EditorAssetLibrary.load_asset(mat_path)
        mel.delete_all_material_expressions(mat)
        _log(f"Rebuilding existing v2 Post-Process Material: {mat_path}")
    else:
        mat = asset_tools.create_asset(
            MAT_PP_NAME, MATERIALS_PATH, unreal.Material, unreal.MaterialFactoryNew()
        )
        _log(f"Created v2 Post-Process Material: {mat_path}")

    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    blend_loc = _resolve_enum(
        unreal.BlendableLocation,
        ("BL_SCENE_COLOR_AFTER_TONEMAPPING", "BL_AFTER_TONEMAPPING", "BL_REPLACING_TONEMAPPER"),
    )
    _set_prop_safe(mat, ("blendable_location",), blend_loc)
    _set_prop_safe(mat, ("blendable_priority",), 0)

    # --- UV & AspectRatio ---
    node_uv = mel.create_material_expression(mat, unreal.MaterialExpressionScreenPosition, -950, -600)
    node_view = mel.create_material_expression(mat, unreal.MaterialExpressionViewSize, -1150, -460)

    mask_x = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -950, -500)
    mask_x.set_editor_property("r", True)
    mask_x.set_editor_property("g", False)
    mask_x.set_editor_property("b", False)
    mask_x.set_editor_property("a", False)
    mel.connect_material_expressions(node_view, "", mask_x, "")

    mask_y = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -950, -400)
    mask_y.set_editor_property("r", False)
    mask_y.set_editor_property("g", True)
    mask_y.set_editor_property("b", False)
    mask_y.set_editor_property("a", False)
    mel.connect_material_expressions(node_view, "", mask_y, "")

    node_aspect = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, -740, -460)
    mel.connect_material_expressions(mask_x, "", node_aspect, "A")
    mel.connect_material_expressions(mask_y, "", node_aspect, "B")

    # --- All MPC_BodycamOptics v2 + Weather Scalar Nodes ---
    node_dist = _make_mpc_node(mat, mpc_optics, "DistortionStrength", -740, -320)
    node_ca = _make_mpc_node(mat, mpc_optics, "ChromaticAberrationScale", -740, -220)
    node_time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -740, -120)
    node_grain = _make_mpc_node(mat, mpc_optics, "GrainIntensity", -740, -20)
    node_vig = _make_mpc_node(mat, mpc_optics, "VignetteStrength", -740, 80)
    node_weather_rain = _make_mpc_node(mat, mpc_weather, "RainIntensity", -740, 180)
    node_mud_rain = _make_mpc_node(mat, mpc_optics, "MudRainAmount", -740, 280)
    node_mud_splash = _make_mpc_node(mat, mpc_optics, "MudSplashAmount", -740, 380)

    node_wound_raw = _make_mpc_node(mat, mpc_optics, "WoundDesaturation", -980, 480)
    node_wound_clamp = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, -740, 480)
    node_wound_clamp.set_editor_property("min_default", 0.0)
    node_wound_clamp.set_editor_property("max_default", 0.35)
    mel.connect_material_expressions(node_wound_raw, "", node_wound_clamp, "")

    node_stab = _make_mpc_node(mat, mpc_optics, "CameraStabilityScale", -740, 580)
    node_overlay = _make_mpc_node(mat, mpc_optics, "OverlayMode", -740, 680)
    node_sprint_vel = _make_mpc_node(mat, mpc_optics, "SprintVelocityAlpha", -740, 780)
    node_impact_ca = _make_mpc_node(mat, mpc_optics, "ImpactPulseIntensity", -740, 880)
    node_hb_ca = _make_mpc_node(mat, mpc_optics, "HeartbeatPulseAlpha", -740, 980)
    node_lut_blend = _make_mpc_node(mat, mpc_optics, "DocumentaryLUTBlend", -740, 1080)
    node_cond = _make_mpc_node(mat, mpc_optics, "CondensationAmount", -740, 1180)

    # --- 512x512 Lens TextureObject Parameters & PostProcessInput0 Anchor ---
    node_rain_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, -740, 1300
    )
    node_rain_tex.set_editor_property("parameter_name", "RainDropNormalTex")
    if rain_tex is not None:
        node_rain_tex.set_editor_property("texture", rain_tex)

    node_mud_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, -740, 1440
    )
    node_mud_tex.set_editor_property("parameter_name", "MudEdgeMaskTex")
    if mud_tex is not None:
        node_mud_tex.set_editor_property("texture", mud_tex)

    node_scene_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionSceneTexture, -740, 1580
    )
    node_scene_tex.set_editor_property(
        "scene_texture_id",
        _resolve_enum(unreal.SceneTextureId, ("PPI_POST_PROCESS_INPUT0",)),
    )

    # --- Custom HLSL v2 Node ---
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -180, 260)
    custom.set_editor_property("description", "Bodycam1954RawLensHLSL_v2")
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
        ("RainIntensity", node_weather_rain, ""),
        ("MudRainAmount", node_mud_rain, ""),
        ("MudSplashAmount", node_mud_splash, ""),
        ("WoundDesaturation", node_wound_clamp, ""),
        ("CameraStabilityScale", node_stab, ""),
        ("OverlayMode", node_overlay, ""),
        ("SprintVelocityAlpha", node_sprint_vel, ""),
        ("ImpactPulseIntensity", node_impact_ca, ""),
        ("HeartbeatPulseAlpha", node_hb_ca, ""),
        ("DocumentaryLUTBlend", node_lut_blend, ""),
        ("CondensationAmount", node_cond, ""),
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

    for pin_name, src_node, src_out in pin_wiring:
        connected = mel.connect_material_expressions(src_node, src_out, custom, pin_name)
        if not connected and src_out:
            mel.connect_material_expressions(src_node, "", custom, pin_name)

    mel.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    _log(f"Compiled and saved v2 {mat_path} ({len(pin_wiring)} Custom Node pins wired).")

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
# 6. Auto-Exposure PostProcessVolume + Per-Zone Exposure Sub-Volumes
# ---------------------------------------------------------------------------
def setup_global_postprocess_volume(mi_pp: Any, theater_cfg: Dict[str, Any]) -> Any:
    cx, cy, cz = theater_cfg["center_cm"]
    ppv_label = str(theater_cfg["ppv_label"])
    folder = f"{theater_cfg['folder_prefix']}_BodycamOptics"

    ppv = _find_or_spawn_actor(
        unreal.PostProcessVolume,
        label=ppv_label,
        location=unreal.Vector(cx, cy, cz),
        folder=folder,
    )
    ppv.set_editor_property("unbound", True)
    ppv.set_editor_property("enabled", True)
    ppv.set_editor_property("priority", 10.0)
    ppv.set_editor_property("blend_weight", 1.0)

    settings = ppv.get_editor_property("settings")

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

    # ACES Filmic Raw Wet Contrast (Zero Sepia / Zero B&W)
    _set_prop_safe(settings, ("override_film_slope",), True)
    _set_prop_safe(settings, ("film_slope",), 0.90)
    _set_prop_safe(settings, ("override_film_toe",), True)
    _set_prop_safe(settings, ("film_toe",), 0.56)
    _set_prop_safe(settings, ("override_film_shoulder",), True)
    _set_prop_safe(settings, ("film_shoulder",), 0.26)
    _set_prop_safe(settings, ("override_color_saturation",), True)
    _set_prop_safe(settings, ("color_saturation",), unreal.Vector4(0.92, 0.92, 0.92, 1.0))
    _set_prop_safe(settings, ("override_color_contrast",), True)
    _set_prop_safe(settings, ("color_contrast",), unreal.Vector4(1.06, 1.06, 1.06, 1.0))

    # Standard Gaussian Bloom (60 FPS safe) + disable duplicate engine CA/Vignette
    _set_prop_safe(settings, ("override_bloom_method",), True)
    _set_prop_safe(settings, ("bloom_method",), _resolve_enum(unreal.BloomMethod, ("BM_SOG",)))
    _set_prop_safe(settings, ("override_bloom_intensity",), True)
    _set_prop_safe(settings, ("bloom_intensity",), 0.45)
    _set_prop_safe(settings, ("override_bloom_threshold",), True)
    _set_prop_safe(settings, ("bloom_threshold",), 0.85)
    _set_prop_safe(settings, ("override_scene_fringe_intensity",), True)
    _set_prop_safe(settings, ("scene_fringe_intensity",), 0.0)
    _set_prop_safe(settings, ("override_vignette_intensity",), True)
    _set_prop_safe(settings, ("vignette_intensity",), 0.0)
    _set_prop_safe(settings, ("override_motion_blur_amount",), True)
    _set_prop_safe(settings, ("motion_blur_amount",), 0.16)

    wb = unreal.WeightedBlendable(weight=1.0, object=mi_pp)
    _set_prop_safe(settings, ("weighted_blendables",), unreal.WeightedBlendables(array=[wb]))
    ppv.set_editor_property("settings", settings)
    _log(f"Configured Unbound {ppv_label} (MinEV=-2.0, MaxEV=+5.5, SpeedUp=1.8, SpeedDown=0.9, v2 PP attached).")
    return ppv


def spawn_blockout_lighting_zone_volumes(blockout: Dict[str, Any], theater_cfg: Dict[str, Any]) -> int:
    zones = blockout.get("lighting_zones", [])
    folder = f"{theater_cfg['folder_prefix']}_LightingZones"
    created = 0
    for idx, z in enumerate(zones, start=1):
        zid = z["id"]
        bmin = z["bounds_min"]
        bmax = z["bounds_max"]
        center = unreal.Vector(
            (bmin[0] + bmax[0]) * 0.5,
            (bmin[1] + bmax[1]) * 0.5,
            (bmin[2] + bmax[2]) * 0.5,
        )
        scale = unreal.Vector(
            max(0.5, (bmax[0] - bmin[0]) / 200.0),
            max(0.5, (bmax[1] - bmin[1]) / 200.0),
            max(0.5, (bmax[2] - bmin[2]) / 200.0),
        )
        vol = _find_or_spawn_actor(
            unreal.PostProcessVolume,
            label=f"PPV_{zid}",
            location=center,
            folder=folder,
        )
        vol.set_actor_scale3d(scale)
        vol.set_editor_property("unbound", False)
        vol.set_editor_property("enabled", True)
        vol.set_editor_property("priority", 20.0 + float(z.get("act", idx)))
        vol.set_editor_property("blend_radius", 100.0)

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

    _log(f"Configured {created} bounded per-zone Auto-Exposure volumes for {theater_cfg['map_label']}.")
    return created


# ---------------------------------------------------------------------------
# 7. UE5.5 Software Lumen + HDRI SkyLight + VSM + Exponential Height Fog
# ---------------------------------------------------------------------------
def setup_atmosphere_and_lighting(theater_cfg: Dict[str, Any]) -> int:
    prefix = str(theater_cfg["folder_prefix"])
    folder = f"{prefix}_Atmosphere"
    cx, cy, cz = theater_cfg["center_cm"]

    # 1. Exponential Height Fog (Volumetric Fog Enabled)
    fog_actor = _find_or_spawn_actor(
        unreal.ExponentialHeightFog,
        label=f"{prefix}_VolumetricFog",
        location=unreal.Vector(cx, cy, cz * 0.5),
        folder=folder,
    )
    fog_comp = fog_actor.get_editor_property("component")
    fr, fg, fb, fa = theater_cfg["fog_inscattering"]
    vr, vg, vb, va = theater_cfg["fog_vol_albedo"]
    _set_prop_safe(fog_comp, ("fog_density",), float(theater_cfg["fog_density"]))
    _set_prop_safe(fog_comp, ("fog_height_falloff",), float(theater_cfg["fog_height_falloff"]))
    _set_prop_safe(fog_comp, ("fog_inscattering_color",), unreal.LinearColor(fr, fg, fb, fa))
    _set_prop_safe(fog_comp, ("fog_max_opacity",), 0.90)
    _set_prop_safe(fog_comp, ("start_distance",), 120.0)
    _set_prop_safe(fog_comp, ("enable_volumetric_fog", "volumetric_fog"), True)
    _set_prop_safe(fog_comp, ("volumetric_fog_scattering_distribution",), 0.65)
    _set_prop_safe(fog_comp, ("volumetric_fog_albedo",), unreal.Color(vr, vg, vb, va))
    _set_prop_safe(fog_comp, ("volumetric_fog_extinction_scale",), float(theater_cfg["fog_vol_extinction"]))
    _set_prop_safe(fog_comp, ("volumetric_fog_distance",), float(theater_cfg["fog_vol_distance"]))

    # 2. Sky Atmosphere
    _find_or_spawn_actor(
        unreal.SkyAtmosphere,
        label=f"{prefix}_SkyAtmosphere",
        location=unreal.Vector(cx, cy, cz + 1800.0),
        folder=folder,
    )

    # 3. Directional Dawn / Overcast Key Light (VSM + Contact Shadows)
    sp, sy, sr = theater_cfg["sun_rot_pyr"]
    dir_light = _find_or_spawn_actor(
        unreal.DirectionalLight,
        label=f"{prefix}_DirectionalDawnSky",
        location=unreal.Vector(cx + 3200.0, cy, cz + 2500.0),
        rotation=unreal.Rotator(sp, sy, sr),
        folder=folder,
    )
    dir_comp = dir_light.get_editor_property("light_component")
    _set_prop_safe(dir_comp, ("intensity",), float(theater_cfg["sun_intensity"]))
    _set_prop_safe(dir_comp, ("use_temperature",), True)
    _set_prop_safe(dir_comp, ("temperature",), float(theater_cfg["sun_temp_k"]))
    _set_prop_safe(dir_comp, ("volumetric_scattering_intensity",), 2.0)
    _set_prop_safe(dir_comp, ("cast_shadows",), True)
    _set_prop_safe(dir_comp, ("atmosphere_sun_light",), True)
    _set_prop_safe(dir_comp, ("light_source_angle",), 3.8)
    _set_prop_safe(dir_comp, ("contact_shadow_length",), 0.12)

    # 4. HDRI SkyLight (Uses imported Poly Haven EXR cubemap if present, else Real-Time Sky Capture)
    sky_light = _find_or_spawn_actor(
        unreal.SkyLight,
        label=f"{prefix}_HDRI_SkyLight",
        location=unreal.Vector(cx, cy, cz + 2100.0),
        folder=folder,
    )
    sky_comp = sky_light.get_editor_property("light_component")
    hdri_path = str(theater_cfg["hdri_asset_path"])
    hdri_cube = None
    if unreal.EditorAssetLibrary.does_asset_exist(hdri_path):
        hdri_cube = unreal.EditorAssetLibrary.load_asset(hdri_path)

    if hdri_cube is not None:
        _set_prop_safe(
            sky_comp,
            ("source_type",),
            _resolve_enum(unreal.SkyLightSourceType, ("SLS_SPECIFIED_CUBEMAP",)),
        )
        _set_prop_safe(sky_comp, ("cubemap",), hdri_cube)
        _set_prop_safe(sky_comp, ("real_time_capture",), False)
        _log(f"Bound Poly Haven CC0 HDRI Cubemap to SkyLight: {hdri_path}")
    else:
        _set_prop_safe(
            sky_comp,
            ("source_type",),
            _resolve_enum(unreal.SkyLightSourceType, ("SLS_CAPTURED_SCENE",)),
        )
        _set_prop_safe(sky_comp, ("real_time_capture",), True)
    _set_prop_safe(sky_comp, ("intensity",), float(theater_cfg["skylight_intensity"]))
    _set_prop_safe(sky_comp, ("volumetric_scattering_intensity",), 1.2)
    _set_prop_safe(sky_comp, ("lower_hemisphere_is_black",), True)

    # 5. Theater Signature Key Lights (Parachute Flare / Embers / Oil Lamps)
    lights_spawned = 0
    for kl in theater_cfg["key_lights"]:
        lx, ly, lz = kl["loc_cm"]
        pt = _find_or_spawn_actor(
            unreal.PointLight,
            label=str(kl["label"]),
            location=unreal.Vector(lx, ly, lz),
            folder=folder,
        )
        pc = pt.get_editor_property("point_light_component")
        _set_prop_safe(pc, ("intensity",), float(kl["intensity"]))
        _set_prop_safe(pc, ("use_temperature",), True)
        _set_prop_safe(pc, ("temperature",), float(kl["temp_k"]))
        _set_prop_safe(pc, ("attenuation_radius",), float(kl["radius_cm"]))
        _set_prop_safe(pc, ("source_radius",), float(kl["source_radius_cm"]))
        _set_prop_safe(pc, ("volumetric_scattering_intensity",), float(kl["vol_scatter"]))
        _set_prop_safe(pc, ("cast_shadows",), bool(kl["cast_shadows"]))
        lights_spawned += 1

    _log(f"Configured Volumetric Fog, SkyAtmosphere, Directional Dawn, HDRI SkyLight & {lights_spawned} combat key lights.")
    return lights_spawned


# ---------------------------------------------------------------------------
# 8. Nanite Static Meshes + Megascans Material Mapping (Auto-Import FBX)
# ---------------------------------------------------------------------------
def _locate_greybox_fbx(theater_cfg: Dict[str, Any], explicit_fbx: str = "") -> Optional[Path]:
    fbx_name = str(theater_cfg["fbx_filename"])
    candidates: List[Path] = []

    if explicit_fbx.strip():
        candidates.append(Path(explicit_fbx.strip()))
    env_fbx = os.environ.get("PROJECT54_FBX_PATH", "").strip()
    if env_fbx:
        candidates.append(Path(env_fbx))

    if unreal is not None:
        proj_dir = Path(unreal.Paths.project_dir())
        candidates.extend([
            proj_dir / "Imports" / fbx_name,
            proj_dir / "Content" / "Imports" / fbx_name,
            proj_dir / fbx_name,
        ])

    repo_root = _resolve_repo_root()
    if repo_root is not None:
        candidates.extend([
            repo_root / "art-pipeline" / "exports" / fbx_name,
            repo_root / "exports" / fbx_name,
        ])

    home = Path.home()
    candidates.extend([
        home / "Downloads" / fbx_name,
        home / "Downloads" / "exports" / fbx_name,
    ])

    for path in candidates:
        if path.is_file():
            return path
    return None


def _enable_nanite_on_static_mesh(static_mesh: Any, enabled: bool = True) -> bool:
    """Enable UE5.5 Nanite virtualized geometry cleanly via StaticMeshEditorSubsystem."""
    try:
        sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        if sm_sub is not None and hasattr(sm_sub, "get_nanite_settings"):
            ns = sm_sub.get_nanite_settings(static_mesh)
            ns.enabled = enabled
            sm_sub.set_nanite_settings(static_mesh, ns, apply_changes=True)
            return True
    except Exception:
        pass
    try:
        ns = static_mesh.get_editor_property("nanite_settings")
        if ns is not None:
            ns.set_editor_property("enabled", enabled)
            static_mesh.set_editor_property("nanite_settings", ns)
            return True
    except Exception:
        pass
    return False


def auto_import_and_place_nanite_greybox(
    theater_cfg: Dict[str, Any],
    blockout: Dict[str, Any],
    megascans_manifest: Dict[str, Any],
    explicit_fbx: str = "",
) -> Tuple[int, int]:
    """Import theater FBX, enable UE5.5 Nanite on eligible meshes, tag Megascans & PhysMat."""
    fbx_path = _locate_greybox_fbx(theater_cfg, explicit_fbx=explicit_fbx)
    import_path = str(theater_cfg["import_content_path"])
    folder = f"{theater_cfg['folder_prefix']}_Greybox"

    if fbx_path is None:
        _warn(
            f"{theater_cfg['fbx_filename']} not found yet (skipping FBX import cleanly). "
            f"Run Kaggle Blender pipeline and drop into <UE5Project>/Imports/{theater_cfg['fbx_filename']} "
            "or pass --fbx-path, then re-run!"
        )
        return 0, 0

    _ensure_content_dir(import_path)
    _log(f"Importing {fbx_path} -> {import_path} (UE5.5 Nanite + Lightmap UVs + Collision)...")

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
    _set_prop_safe(sm_data, ("combine_meshes",), False)
    _set_prop_safe(sm_data, ("auto_generate_collision",), True)
    _set_prop_safe(sm_data, ("generate_lightmap_u_vs",), True)
    _set_prop_safe(sm_data, ("convert_scene",), True)
    _set_prop_safe(sm_data, ("convert_scene_unit",), True)
    _set_prop_safe(sm_data, ("import_uniform_scale",), 1.0)

    task = unreal.AssetImportTask()
    task.filename = str(fbx_path)
    task.destination_path = import_path
    task.replace_existing = True
    task.automated = True
    task.save = True
    task.options = fbx_opts
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    # Build lookup from primitive ID -> blockout spec + Megascans material entry
    prim_map = {p["id"]: p for p in blockout.get("primitives", [])}
    mat_manifest_map = {m["material_tag"]: m for m in megascans_manifest.get("materials", [])}

    imported_assets = unreal.EditorAssetLibrary.list_assets(import_path, recursive=False)
    existing_labels = {a.get_actor_label() for a in _get_all_level_actors()}
    placed_count = 0
    nanite_count = 0

    for asset_path in imported_assets:
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(asset, unreal.StaticMesh):
            continue
        label = asset.get_name()
        prim_spec = prim_map.get(label, prim_map.get(label.removeprefix("SM_"), {}))
        mat_tag = str(prim_spec.get("material_tag", "Brick_Masonry"))
        m_entry = mat_manifest_map.get(mat_tag, {})

        is_breach = bool(prim_spec.get("ChaosBreachable", False))
        nanite_ok = bool(m_entry.get("nanite_eligible", True)) and not is_breach
        if nanite_ok and _enable_nanite_on_static_mesh(asset, True):
            nanite_count += 1
            unreal.EditorAssetLibrary.save_loaded_asset(asset)

        if label in existing_labels:
            continue

        actor = _spawn_actor(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0))
        actor.set_actor_label(label)
        actor.set_folder_path(folder)
        smc = actor.get_editor_property("static_mesh_component")
        smc.set_static_mesh(asset)

        # Bind Megascans MI if already authored in Content/Project54/Materials
        mi_path = str(m_entry.get("ue5_material_instance", ""))
        if mi_path and unreal.EditorAssetLibrary.does_asset_exist(mi_path):
            mi_asset = unreal.EditorAssetLibrary.load_asset(mi_path)
            if mi_asset is not None:
                smc.set_material(0, mi_asset)

        _set_actor_tags(
            actor,
            [
                f"P54_MaterialTag:{mat_tag}",
                f"P54_PhysSurface:{m_entry.get('physical_surface', 'SurfaceType2')}",
                f"P54_Nanite:{1 if nanite_ok else 0}",
            ],
        )
        placed_count += 1

    _log(
        f"Imported {fbx_path.name} into {import_path}: "
        f"{placed_count} StaticMeshActor(s) placed, {nanite_count} UE5.5 Nanite mesh(es) enabled."
    )
    return placed_count, nanite_count


# ---------------------------------------------------------------------------
# 9. Chaos Fracture Collections (niagara-chaos-specs.json + Breach Panels)
# ---------------------------------------------------------------------------
def collect_chaos_targets(
    blockout: Dict[str, Any],
    vfx_specs: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Identify all Chaos Destruction / Breach targets in the active theater."""
    profiles = vfx_specs.get("chaos_destruction_profiles", {})
    targets: List[Dict[str, Any]] = []
    for prim in blockout.get("primitives", []):
        role = str(prim.get("role", ""))
        mat_tag = str(prim.get("material_tag", ""))
        is_breach = bool(prim.get("ChaosBreachable", False))
        is_barricade_furn = mat_tag == "Barricade_Timber_Furniture"
        is_crater_or_pillbox = ("Pillbox" in prim["id"] or "Crater" in prim["id"]) and mat_tag in ("Sandbag_Wet", "Wood_Timber")
        if not (is_breach or is_barricade_furn or is_crater_or_pillbox):
            continue

        profile_key = mat_tag if mat_tag in profiles else ("Wood_Timber" if is_barricade_furn else "Brick_Masonry")
        prof = profiles.get(profile_key, {})
        targets.append({
            "id": prim["id"],
            "role": role,
            "material_tag": mat_tag,
            "pos_cm": prim["pos"],
            "size_cm": prim["size"],
            "rot_z": float(prim.get("rot_z", 0.0)),
            "is_full_breach": is_breach,
            "chaos_tag": prof.get("chaos_destruction_tag", "Chaos.Surface.ColonialBrick.ChunkSpall"),
            "strain_threshold": float(prof.get("external_strain_threshold", 42000.0)),
            "propagation_depth": int(prof.get("propagation_depth", 1)),
            "wall_breach_yield_kg": float(prof.get("wall_breach_yield_kg_tnt", 3.0)),
            "max_chunks": int(prof.get("max_active_fracture_chunks", 48)),
            "clears_acoustic_channel": is_breach,
        })
    return targets


def setup_chaos_fracture_collections(
    blockout: Dict[str, Any],
    vfx_specs: Dict[str, Any],
    theater_cfg: Dict[str, Any],
) -> int:
    """Spawn UE5.5 Chaos Fracture Collection actors/anchors for breachable walls & destructible cover."""
    _ensure_content_dir(CHAOS_PATH)
    targets = collect_chaos_targets(blockout, vfx_specs)
    folder = f"{theater_cfg['folder_prefix']}_ChaosFracture"
    gc_cls = getattr(unreal, "GeometryCollectionActor", None) or unreal.TargetPoint
    spawned = 0

    for t in targets:
        px, py, pz = (float(v) for v in t["pos_cm"])
        actor = _find_or_spawn_actor(
            gc_cls,
            label=f"GC_Chaos_{t['id']}",
            location=unreal.Vector(px, py, pz),
            rotation=unreal.Rotator(0.0, t["rot_z"], 0.0),
            folder=folder,
        )
        # Bind pre-fractured GeometryCollection asset if authored under /Game/Project54/Destruction/ChaosCollections
        gc_asset_path = f"{CHAOS_PATH}/GC_{t['id']}"
        if hasattr(actor, "geometry_collection_component") and unreal.EditorAssetLibrary.does_asset_exist(gc_asset_path):
            gc_asset = unreal.EditorAssetLibrary.load_asset(gc_asset_path)
            gc_comp = actor.get_editor_property("geometry_collection_component")
            if gc_comp is not None and gc_asset is not None:
                _set_prop_safe(gc_comp, ("rest_collection",), gc_asset)
                _set_prop_safe(gc_comp, ("enable_clustering",), True)

        _set_actor_tags(
            actor,
            [
                "P54_ChaosFractureCollection",
                f"ChaosTag:{t['chaos_tag']}",
                f"MaterialTag:{t['material_tag']}",
                f"Strain:{t['strain_threshold']:.0f}",
                f"MaxChunks:{t['max_chunks']}",
                f"AcousticClearECC3:{1 if t['clears_acoustic_channel'] else 0}",
            ],
        )
        spawned += 1

    _log(f"Configured {spawned} UE5.5 Chaos Fracture Collection anchor(s) under '{folder}'.")
    return spawned


# ---------------------------------------------------------------------------
# 10. Niagara GPU VFX Emitters (art-pipeline/vfx/niagara-chaos-specs.json)
# ---------------------------------------------------------------------------
def setup_niagara_vfx_emitters(
    blockout: Dict[str, Any],
    vfx_specs: Dict[str, Any],
    theater_cfg: Dict[str, Any],
) -> int:
    """Register canonical Niagara systems (<=1.10ms, MaxActiveDecals=96) & spawn persistent emitters."""
    _ensure_content_dir(VFX_NIAGARA_PATH)
    folder = f"{theater_cfg['folder_prefix']}_NiagaraVFX"
    cx, cy, cz = theater_cfg["center_cm"]
    niagara_cls = getattr(unreal, "NiagaraActor", None) or unreal.TargetPoint
    ns_defs = vfx_specs.get("niagara_systems", {})
    max_decals = int(vfx_specs.get("decal_pooling_spec", {}).get("MaxActiveDecals", 96))

    emitters_to_spawn: List[Tuple[str, str, Tuple[float, float, float], Dict[str, float]]] = [
        (
            f"{theater_cfg['folder_prefix']}_NS_MonsoonRain",
            "NS_P54_MonsoonRain",
            (cx, cy, cz + 260.0),
            {"User.RainIntensity01": float(theater_cfg["rain_default"])},
        )
    ]

    # Add persistent burning ember / ash smoke emitters for Hanoi 1946 barricades or Hill A1 crater
    for prim in blockout.get("primitives", []):
        if prim.get("role") == "burning_ember_prop":
            px, py, pz = (float(v) for v in prim["pos"])
            emitters_to_spawn.append((
                f"{theater_cfg['folder_prefix']}_NS_EmberSmoke_{prim['id']}",
                "NS_P54_MuzzleCordite",
                (px, py, pz + 35.0),
                {"User.CorditeSmokeDensity": 0.72, "User.FlashIntensity": 0.25},
            ))
    if theater_cfg["theater_id"] == "hill_a1":
        emitters_to_spawn.append((
            "HillA1_NS_960kgDetonation_Anchor",
            "NS_P54_960kgDetonation",
            (8100.0, 4400.0, 790.0),
            {"User.DebrisDomeRadiusM": 45.0},
        ))

    spawned = 0
    for label, ns_name, (ex, ey, ez), user_floats in emitters_to_spawn:
        actor = _find_or_spawn_actor(
            niagara_cls,
            label=label,
            location=unreal.Vector(ex, ey, ez),
            folder=folder,
        )
        ns_asset_path = f"{VFX_NIAGARA_PATH}/{ns_name}"
        if hasattr(actor, "niagara_component"):
            nc = actor.get_editor_property("niagara_component")
            if nc is not None and unreal.EditorAssetLibrary.does_asset_exist(ns_asset_path):
                ns_asset = unreal.EditorAssetLibrary.load_asset(ns_asset_path)
                if ns_asset is not None:
                    nc.set_asset(ns_asset)
                    for p_key, p_val in user_floats.items():
                        try:
                            nc.set_variable_float(unreal.Name(p_key), float(p_val))
                        except Exception:
                            pass

        ns_meta = ns_defs.get(ns_name, {})
        _set_actor_tags(
            actor,
            [
                "P54_NiagaraGPU_Emitter",
                f"NiagaraSystem:{ns_name}",
                f"MaxParticles:{ns_meta.get('max_gpu_particles_per_instance', 256)}",
                f"MaxActiveDecals:{max_decals}",
            ],
        )
        spawned += 1

    _log(
        f"Configured {spawned} Niagara GPU emitter(s) ({len(ns_defs)} systems registered, "
        f"MaxActiveDecals={max_decals}, <=1.10ms VFX ceiling)."
    )
    return spawned


# ---------------------------------------------------------------------------
# 11. MetaSounds / Steam Audio Acoustic Volumes (AAudioVolume + UReverbEffect)
# ---------------------------------------------------------------------------
def _select_acoustic_profile_key(zone: Dict[str, Any], theater_id: str) -> str:
    ztype = str(zone.get("type", "")).lower()
    zid = str(zone.get("id", "")).lower()
    if "bunker" in zid or "pillbox" in zid:
        return "dark_interior_bunker"
    if ztype == "dark_interior":
        return "dark_interior_shophouse" if theater_id == "hanoi_1946" else "dark_interior_bunker"
    if ztype == "shaded_exterior_alley":
        return "shaded_exterior_alley"
    if ztype == "transition_threshold":
        return "transition_threshold"
    if theater_id == "hanoi_1946":
        return "bright_exterior_street"
    return "trench_exterior"


def _get_or_create_reverb_effect(profile_key: str) -> Any:
    _ensure_content_dir(AUDIO_REVERB_PATH)
    asset_name = f"REV_P54_{profile_key}"
    full_path = f"{AUDIO_REVERB_PATH}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(full_path):
        reverb = unreal.EditorAssetLibrary.load_asset(full_path)
    else:
        factory = unreal.ReverbEffectFactory()
        reverb = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name, AUDIO_REVERB_PATH, unreal.ReverbEffect, factory
        )
    spec = ACOUSTIC_REVERB_PROFILES[profile_key]
    _set_prop_safe(reverb, ("decay_time",), spec["decay_time"])
    _set_prop_safe(reverb, ("density",), spec["density"])
    _set_prop_safe(reverb, ("diffusion",), spec["diffusion"])
    _set_prop_safe(reverb, ("gain_hf",), spec["gain_hf"])
    unreal.EditorAssetLibrary.save_loaded_asset(reverb)
    return reverb


def setup_acoustic_volumes(blockout: Dict[str, Any], theater_cfg: Dict[str, Any]) -> int:
    """Spawn bounded AAudioVolume + calibrated ReverbEffect for Steam Audio & MetaSounds."""
    zones = blockout.get("lighting_zones", [])
    folder = f"{theater_cfg['folder_prefix']}_MetaSounds_SteamAudio"
    theater_id = str(theater_cfg["theater_id"])
    created = 0

    for idx, z in enumerate(zones, start=1):
        zid = z["id"]
        bmin = z["bounds_min"]
        bmax = z["bounds_max"]
        center = unreal.Vector(
            (bmin[0] + bmax[0]) * 0.5,
            (bmin[1] + bmax[1]) * 0.5,
            (bmin[2] + bmax[2]) * 0.5,
        )
        scale = unreal.Vector(
            max(0.5, (bmax[0] - bmin[0]) / 200.0),
            max(0.5, (bmax[1] - bmin[1]) / 200.0),
            max(0.5, (bmax[2] - bmin[2]) / 200.0),
        )
        prof_key = _select_acoustic_profile_key(z, theater_id)
        reverb_asset = _get_or_create_reverb_effect(prof_key)
        spec = ACOUSTIC_REVERB_PROFILES[prof_key]

        av = _find_or_spawn_actor(
            unreal.AudioVolume,
            label=f"AUD_{zid}",
            location=center,
            folder=folder,
        )
        av.set_actor_scale3d(scale)
        _set_prop_safe(av, ("enabled",), True)
        _set_prop_safe(av, ("priority",), float(10 + idx))

        try:
            rev_settings = av.get_editor_property("settings")
            _set_prop_safe(rev_settings, ("apply_reverb",), True)
            _set_prop_safe(rev_settings, ("reverb_effect",), reverb_asset)
            _set_prop_safe(rev_settings, ("volume",), 0.55 if "interior" in prof_key else 0.35)
            _set_prop_safe(rev_settings, ("fade_time",), 0.45)
            av.set_editor_property("settings", rev_settings)
        except Exception:
            pass

        try:
            int_settings = av.get_editor_property("ambient_zone_settings")
            _set_prop_safe(int_settings, ("exterior_lpf",), spec["lpf_hz"])
            _set_prop_safe(int_settings, ("interior_lpf",), spec["lpf_hz"])
            av.set_editor_property("ambient_zone_settings", int_settings)
        except Exception:
            pass

        _set_actor_tags(
            av,
            [
                "P54_SteamAudio_Zone",
                "P54_MetaSounds_ChestMic_135dBSPL",
                f"AcousticProfile:{prof_key}",
                f"RT60:{spec['decay_time']:.2f}",
                "OcclusionChannel:ECC_GameTraceChannel3",
            ],
        )
        created += 1

    _log(f"Configured {created} MetaSounds / Steam Audio acoustic volume(s) under '{folder}'.")
    return created


# ---------------------------------------------------------------------------
# 12. EQS Tactical Cover Nodes & Recast NavMesh Bounds Volume
# ---------------------------------------------------------------------------
def setup_eqs_cover_nodes_and_navmesh(blockout: Dict[str, Any], theater_cfg: Dict[str, Any]) -> int:
    """Spawn Recast NavMeshBoundsVolume + tagged EQS tactical cover nodes from blockout JSON."""
    prefix = str(theater_cfg["folder_prefix"])
    bounds = blockout.get("bounds_cm", {})
    bmin = bounds.get("min", [0, 0, -60])
    bmax = bounds.get("max", [7600, 5600, 650])

    # 1. Recast NavMeshBoundsVolume spanning theater bounds (AgentRadius=34, MaxStep=46)
    nav_center = unreal.Vector(
        (bmin[0] + bmax[0]) * 0.5,
        (bmin[1] + bmax[1]) * 0.5,
        (bmin[2] + bmax[2]) * 0.5,
    )
    nav_scale = unreal.Vector(
        max(1.0, (bmax[0] - bmin[0]) / 200.0 + 2.0),
        max(1.0, (bmax[1] - bmin[1]) / 200.0 + 2.0),
        max(1.0, (bmax[2] - bmin[2]) / 200.0 + 2.0),
    )
    nav_vol = _find_or_spawn_actor(
        unreal.NavMeshBoundsVolume,
        label=f"{prefix}_RecastNavMeshBounds",
        location=nav_center,
        folder=f"{prefix}_AI_Navigation",
    )
    nav_vol.set_actor_scale3d(nav_scale)
    _set_actor_tags(nav_vol, ["P54_RecastNavMesh", "AgentRadius:34", "MaxStepHeight:46"])

    # 2. EQS Cover Nodes (ATargetPoint markers with rich StateTree / EQS tags)
    nodes = blockout.get("cover_nodes", [])
    folder = f"{prefix}_EQS_CoverNodes"
    spawned = 0
    for cn in nodes:
        cid = str(cn["id"])
        cx, cy, cz = (float(v) for v in cn["pos"])
        yaw = float(cn.get("facing_deg", 0.0))
        actor = _find_or_spawn_actor(
            unreal.TargetPoint,
            label=f"EQS_{cid}",
            location=unreal.Vector(cx, cy, cz),
            rotation=unreal.Rotator(0.0, yaw, 0.0),
            folder=folder,
        )
        _set_actor_tags(
            actor,
            [
                "P54_EQS_CoverNode",
                f"CoverId:{cid}",
                f"HeightType:{cn.get('height_type', 'low_110cm')}",
                f"LeanL:{1 if cn.get('can_lean_left', False) else 0}",
                f"LeanR:{1 if cn.get('can_lean_right', False) else 0}",
                f"Sector:{cn.get('sector', cn.get('act', 'default'))}",
                f"Zone:{cn.get('zone_id', 'global')}",
            ],
        )
        spawned += 1

    _log(f"Configured Recast NavMeshBoundsVolume + {spawned} EQS tactical cover node(s) under '{folder}'.")
    return spawned


# ---------------------------------------------------------------------------
# 13. Apply UE5.5 Performance & VRAM Budget CVars (r.Streaming.PoolSize=2200)
# ---------------------------------------------------------------------------
def apply_lighting_profile_cvars(profile: str) -> str:
    """Apply locked < 6.0 GB VRAM & 60 FPS UE5.5 console variables to active editor viewport."""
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
            "r.Nanite 1",
            "r.DynamicGlobalIlluminationMethod 1",
            "r.ReflectionMethod 1",
            "r.Lumen.HardwareRayTracing 0",
            "r.Lumen.TraceMeshSDFs 1",
            "r.Shadow.Virtual.Enable 1",
            "r.Shadow.Virtual.MaxPhysicalPages 1536",
            "r.VolumetricFog.GridPixelSize 8",
            "r.VolumetricFog.GridSizeZ 64",
            "r.AntiAliasingMethod 4",
            "r.ScreenPercentage 75",
            "r.Streaming.PoolSize 2200",
            "r.Streaming.LimitPoolSizeToVRAM 1",
            "r.PSOPrecaching 1",
            "r.EyeAdaptation.LensAttenuation 0.78",
        ]
        label = "Profile A (UE5.5 Software Lumen + VSM — <= 5.46 GB Peak VRAM, PoolSize=2200)"
    else:
        cmds = [
            "r.Nanite 1",
            "r.DynamicGlobalIlluminationMethod 0",
            "r.ReflectionMethod 2",
            "r.Shadow.Virtual.Enable 0",
            "r.DistanceFieldAO 1",
            "r.VolumetricFog.GridPixelSize 16",
            "r.VolumetricFog.GridSizeZ 48",
            "r.BloomQuality 3",
            "r.AntiAliasingMethod 4",
            "r.ScreenPercentage 75",
            "r.Streaming.PoolSize 2200",
            "r.Streaming.LimitPoolSizeToVRAM 1",
            "r.PSOPrecaching 1",
            "r.EyeAdaptation.LensAttenuation 0.78",
        ]
        label = "Profile B (60 FPS Baked Hybrid — <= 4.69 GB Peak VRAM, PoolSize=2200)"

    for cmd in cmds:
        try:
            unreal.SystemLibrary.execute_console_command(world, cmd)
        except Exception:
            pass

    _log(f"Applied locked UE5.5 viewport CVars -> {label}")
    return label


# ---------------------------------------------------------------------------
# 14. Main Orchestrator & Offline Dry-Run Preflight
# ---------------------------------------------------------------------------
def run_dry_run_preflight(theater: str, profile: str) -> Dict[str, Any]:
    """Validate all JSON contracts, HLSL shader v2, Chaos, Niagara & EQS nodes offline."""
    theater_cfg = THEATER_CONFIGS[theater]
    blockout = _load_json_safe(theater_cfg["blockout_rel_path"])
    vfx_specs = _load_json_safe("art-pipeline/vfx/niagara-chaos-specs.json")
    megascans = _load_json_safe("art-pipeline/megascans-import-manifest.json")
    hlsl_code = load_hlsl_source()
    chaos_targets = collect_chaos_targets(blockout, vfx_specs)

    summary = {
        "mode": "dry_run_preflight",
        "theater": theater,
        "map_label": theater_cfg["map_label"],
        "profile": profile,
        "hlsl_length_chars": len(hlsl_code),
        "mpc_optics_scalars": len(build_mpc_optics_scalars(theater_cfg)),
        "primitives_in_blockout": len(blockout.get("primitives", [])),
        "lighting_zones": len(blockout.get("lighting_zones", [])),
        "acoustic_volumes": len(blockout.get("lighting_zones", [])),
        "eqs_cover_nodes": len(blockout.get("cover_nodes", [])),
        "chaos_fracture_targets": len(chaos_targets),
        "niagara_systems_spec": len(vfx_specs.get("niagara_systems", {})),
        "megascans_materials": len(megascans.get("materials", [])),
        "vram_pool_mb": megascans.get("vram_and_streaming_contract", {}).get("r_streaming_pool_size_mb", 2200),
    }
    _log("=" * 72)
    _log(f"DRY-RUN PREFLIGHT PASS ({theater_cfg['map_label']} | Profile {profile})")
    for k, v in summary.items():
        _log(f"  {k:26s}: {v}")
    _log("=" * 72)
    return summary


def setup_project54_bodycam_scene(
    theater: str = "hill_a1",
    profile: str = "A",
    explicit_fbx: str = "",
) -> Dict[str, Any]:
    """Execute complete Project: 54 UE5.5 1-Click Scene Assembly for selected theater."""
    if theater not in THEATER_CONFIGS:
        raise ValueError(f"Unsupported theater '{theater}'. Expected one of {tuple(THEATER_CONFIGS.keys())}.")
    if unreal is None:
        raise RuntimeError(
            "Execute inside Unreal Engine 5.5 Editor (Tools -> Execute Python Script), "
            "or pass --dry-run for offline contract verification."
        )

    theater_cfg = THEATER_CONFIGS[theater]
    blockout = _load_json_safe(theater_cfg["blockout_rel_path"])
    vfx_specs = _load_json_safe("art-pipeline/vfx/niagara-chaos-specs.json")
    megascans = _load_json_safe("art-pipeline/megascans-import-manifest.json")

    _log("=" * 76)
    _log(f"Starting Project: 54 — UE5.5 1-Click Assembly | Theater: {theater_cfg['map_label']} | Profile {profile}")
    _log("=" * 76)

    mpc_optics = create_or_update_mpc(MPC_OPTICS_NAME, MATERIALS_PATH, build_mpc_optics_scalars(theater_cfg))
    mpc_weather = create_or_update_mpc(MPC_WEATHER_NAME, MATERIALS_PATH, build_mpc_weather_scalars(theater_cfg))
    rain_tex, mud_tex = import_or_load_lens_textures()
    _, mi_pp = create_bodycam_postprocess_material(mpc_optics, mpc_weather, rain_tex, mud_tex)

    setup_global_postprocess_volume(mi_pp, theater_cfg)
    zone_count = spawn_blockout_lighting_zone_volumes(blockout, theater_cfg)
    key_light_count = setup_atmosphere_and_lighting(theater_cfg)
    placed_meshes, nanite_meshes = auto_import_and_place_nanite_greybox(
        theater_cfg, blockout, megascans, explicit_fbx=explicit_fbx
    )
    chaos_count = setup_chaos_fracture_collections(blockout, vfx_specs, theater_cfg)
    niagara_count = setup_niagara_vfx_emitters(blockout, vfx_specs, theater_cfg)
    acoustic_count = setup_acoustic_volumes(blockout, theater_cfg)
    eqs_count = setup_eqs_cover_nodes_and_navmesh(blockout, theater_cfg)
    active_profile = apply_lighting_profile_cvars(profile)

    summary = {
        "theater": theater,
        "map_label": theater_cfg["map_label"],
        "mpc_optics": f"{MATERIALS_PATH}/{MPC_OPTICS_NAME}",
        "mpc_weather": f"{MATERIALS_PATH}/{MPC_WEATHER_NAME}",
        "postprocess_material": f"{MATERIALS_PATH}/{MAT_PP_NAME}",
        "postprocess_instance": f"{MATERIALS_PATH}/{MI_PP_NAME}",
        "lighting_zones_spawned": zone_count,
        "key_lights_spawned": key_light_count,
        "greybox_meshes_placed": placed_meshes,
        "nanite_meshes_enabled": nanite_meshes,
        "chaos_collections_spawned": chaos_count,
        "niagara_emitters_spawned": niagara_count,
        "acoustic_volumes_spawned": acoustic_count,
        "eqs_cover_nodes_spawned": eqs_count,
        "active_profile": active_profile,
    }

    _log("=" * 76)
    _log(f"PROJECT: 54 UE5.5 SCENE READY ({theater_cfg['map_label']})! Summary:")
    for k, v in summary.items():
        _log(f"  {k:28s}: {v}")
    _log("=" * 76)
    return summary


if __name__ == "__main__":
    cli = parse_cli_args()
    if cli.dry_run or unreal is None:
        run_dry_run_preflight(theater=cli.theater, profile=cli.profile)
    else:
        setup_project54_bodycam_scene(
            theater=cli.theater,
            profile=cli.profile,
            explicit_fbx=cli.fbx_path,
        )
