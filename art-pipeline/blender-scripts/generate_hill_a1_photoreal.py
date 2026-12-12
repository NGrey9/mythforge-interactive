#!/usr/bin/env python3
"""
Project: 54 — Hill A1 (Eliane 2, 1954) Photorealistic Bodycam v3 Cloud GPU Pipeline
====================================================================================
Owner  : photoreal-tech-artist (MythForge Interactive)
Host   : Kaggle Cloud GPU (NVIDIA T4 x2, 30 hrs/week free — 0 MB local laptop load!)
Engine : Blender 4.2.3+ LTS Headless Cycles CUDA + Poly Haven CC0 2K Photogrammetry Scans

Usage on Kaggle Cloud GPU:
  blender -b --factory-startup -P generate_hill_a1_photoreal.py -- \
      --input /kaggle/working/blockout-coordinates.json \
      --output-dir /kaggle/working \
      --samples 72 --width 1920 --height 1080 \
      --video-frames-act1 60 --video-frames-act4 48 --video-samples 24

Pipeline Stages:
  1. Parses design/levels/blockout-coordinates.json (155 primitives + 10 lighting zones).
  2. Downloads verified 100% Free CC0 Poly Haven 2K photogrammetry PBR scans
     (brown_mud_02, brown_mud_03, hessian_230, brown_planks_04, bark_brown_02,
      brick_wall_04) + 32-bit EXR sky HDRIs (dikhololo_night, fouriesburg_mountain_cloudy).
  3. Exports clean UE5-ready hill_a1_greybox.glb & hill_a1_greybox.fbx FIRST
     (strictly the 155 canonical primitives — zero stray look-dev props).
  4. Upgrades the scene into PHOTOREALISTIC BODYCAM v3 MODE:
       - Real scanned 2K Diffuse/NormalGL/Roughness/Displacement PBR shaders w/ box projection
       - Standing monsoon rainwater mirror puddles reflecting real EXR HDRI skies & flares
       - Hundreds of real individually stacked 3D beveled burlap sandbag pillows
       - Sunken weathered wooden duckboards, organic timber trench shoring & barbed-wire coils
       - Detailed 1st-person foreground Mosin-Nagant M44 carbine & wet olive sleeve cuff
         mounted at authentic 16mm chest-cam perspective w/ real optical Depth-of-Field
       - Height-stratified volumetric monsoon mist, cordite smoke & backlit rain streaks
       - Blender 4.2 Compositor 1954 Raw Lens (16mm Fisheye, Radial CA, Glare, Subtle Grain)
  5. Renders 4 hero 1920x1080 Bodycam frames (exact 142 cm AGL) + 2 continuous Path-Traced
     handheld Bodycam walk-through sequences (Act 1 Trench Advance & Act 4 Bunker-to-Dawn
     Sluggish Auto-Exposure transition) ready for H.264 MP4 encoding via ffmpeg.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# 0. Verified 100% Free CC0 Poly Haven Photogrammetry PBR Scans & EXR HDRIs
# ---------------------------------------------------------------------------
POLYHAVEN_TEXTURES: Dict[str, Dict[str, str]] = {
    "brown_mud_02": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_disp_2k.jpg",
    },
    "brown_mud_03": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_03/brown_mud_03_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_03/brown_mud_03_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_03/brown_mud_03_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_03/brown_mud_03_disp_2k.jpg",
    },
    "hessian_230": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_disp_2k.jpg",
    },
    "brown_planks_04": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_disp_2k.jpg",
    },
    "bark_brown_02": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_disp_2k.jpg",
    },
    "brick_wall_04": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_disp_2k.jpg",
    },
}

POLYHAVEN_HDRIS: Dict[str, str] = {
    "night": "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/dikhololo_night_2k.exr",
    "dawn": "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/fouriesburg_mountain_cloudy_2k.exr",
}


# ---------------------------------------------------------------------------
# 1. Four Iconic 16mm Wide-Angle Bodycam Look-Dev Cameras (ALL 142 cm AGL!)
# ---------------------------------------------------------------------------
LOOKDEV_CAMERAS = [
    {
        "name": "cam01_act1_trench",
        "title": "Act 1: Staging Zigzag Trench -> Fire Bay 1 (2600K Flare / Wet Clay & Duckboards)",
        "act": 1,
        "location_m": (10.50, 41.00, 2.67),
        "target_m": (23.25, 41.00, 3.05),
        "roll_deg": -1.4,
        "focal_mm": 16.0,
        "dof_distance_m": 8.5,
        "dof_fstop": 3.5,
        "hdri_key": "night",
        "hdri_rot_deg": 45.0,
        "world_color": (0.015, 0.024, 0.044, 1.0),
        "world_strength": 0.45,
        "exposure": 0.45,
        "mist_density": 0.014,
        "mist_color": (0.48, 0.44, 0.40, 1.0),
        "mist_base_z": 1.25,
        "glare_threshold": 1.00,
        "lights": [
            {"type": "POINT", "name": "L_Act1_FlareMain", "loc": (24.5, 41.2, 8.8),
             "color": (1.0, 0.62, 0.26), "energy": 95000.0, "radius": 0.42},
            {"type": "AREA", "name": "L_Act1_StormSkyFill", "loc": (14.5, 41.0, 6.2),
             "rot_euler": (0.0, 0.0, 0.0),
             "color": (0.50, 0.68, 0.96), "energy": 3600.0, "size": 5.5},
            {"type": "POINT", "name": "L_Act1_TinLantern", "loc": (14.2, 41.78, 2.15),
             "color": (1.0, 0.50, 0.16), "energy": 420.0, "radius": 0.10},
            {"type": "POINT", "name": "L_Act1_UphillFlare", "loc": (46.0, 43.0, 14.5),
             "color": (1.0, 0.58, 0.22), "energy": 145000.0, "radius": 0.90},
        ],
    },
    {
        "name": "cam02_act2_pillbox_breach",
        "title": "Act 2: Outpost Pillbox Breach — 90x35cm Muzzle Slit & Mud Puddles (142cm AGL)",
        "act": 2,
        "location_m": (45.50, 44.50, 5.42),
        "target_m": (52.25, 43.00, 6.295),
        "roll_deg": 1.6,
        "focal_mm": 16.0,
        "dof_distance_m": 6.8,
        "dof_fstop": 3.2,
        "hdri_key": "night",
        "hdri_rot_deg": 115.0,
        "world_color": (0.016, 0.026, 0.048, 1.0),
        "world_strength": 0.48,
        "exposure": 0.36,
        "mist_density": 0.016,
        "mist_color": (0.50, 0.46, 0.42, 1.0),
        "mist_base_z": 3.80,
        "glare_threshold": 0.92,
        "lights": [
            {"type": "POINT", "name": "L_Act2_FlareSlope", "loc": (47.5, 48.0, 12.2),
             "color": (1.0, 0.64, 0.28), "energy": 135000.0, "radius": 0.55},
            {"type": "POINT", "name": "L_Act2_SlitMuzzle", "loc": (52.85, 43.0, 6.295),
             "color": (1.0, 0.44, 0.12), "energy": 13500.0, "radius": 0.16},
            {"type": "POINT", "name": "L_Act2_StormRim", "loc": (58.5, 40.5, 14.2),
             "color": (0.52, 0.72, 1.0), "energy": 75000.0, "radius": 1.2},
        ],
    },
    {
        "name": "cam03_act3_960kg_crater",
        "title": "Act 3: 960 kg TNT Blast Crater & Charred Goc Cay Da Cut (Cordite Ember Haze)",
        "act": 3,
        "location_m": (72.50, 40.50, 8.42),
        "target_m": (86.00, 56.50, 10.20),
        "roll_deg": -1.8,
        "focal_mm": 16.0,
        "dof_distance_m": 15.0,
        "dof_fstop": 3.8,
        "hdri_key": "night",
        "hdri_rot_deg": 200.0,
        "world_color": (0.026, 0.018, 0.016, 1.0),
        "world_strength": 0.48,
        "exposure": 0.34,
        "mist_density": 0.020,
        "mist_color": (0.46, 0.38, 0.32, 1.0),
        "mist_base_z": 7.00,
        "glare_threshold": 0.88,
        "lights": [
            {"type": "POINT", "name": "L_Act3_CraterEmber", "loc": (81.0, 44.0, 8.6),
             "color": (1.0, 0.36, 0.09), "energy": 115000.0, "radius": 1.4},
            {"type": "POINT", "name": "L_Act3_BanyanFlare", "loc": (89.5, 59.5, 17.5),
             "color": (1.0, 0.66, 0.30), "energy": 230000.0, "radius": 0.85},
            {"type": "POINT", "name": "L_Act3_PreDawnFill", "loc": (74.0, 47.0, 13.5),
             "color": (0.56, 0.72, 0.94), "energy": 36000.0, "radius": 2.2},
        ],
    },
    {
        "name": "cam04_act4_dawn_crest",
        "title": "Act 4: Ham Ngam Brick Doorway -> Blinding 6500K Misty Dawn Crest (EV -1.8 -> +5.0)",
        "act": 4,
        "location_m": (113.50, 43.00, 12.57),
        "target_m": (131.00, 43.00, 14.40),
        "roll_deg": 0.8,
        "focal_mm": 16.0,
        "dof_distance_m": 16.0,
        "dof_fstop": 4.2,
        "hdri_key": "dawn",
        "hdri_rot_deg": -25.0,
        "world_color": (0.50, 0.62, 0.70, 1.0),
        "world_strength": 1.85,
        "exposure": -0.08,
        "mist_density": 0.013,
        "mist_color": (0.74, 0.82, 0.88, 1.0),
        "mist_base_z": 11.50,
        "glare_threshold": 0.82,
        "lights": [
            {"type": "SUN", "name": "L_Act4_DawnSun", "loc": (135.0, 50.0, 26.0),
             "rot_euler": (math.radians(70.0), math.radians(12.0), math.radians(110.0)),
             "color": (0.84, 0.93, 1.0), "energy": 4.8, "angle_deg": 16.0},
            {"type": "POINT", "name": "L_Act4_StormLantern", "loc": (112.1, 41.8, 12.8),
             "color": (1.0, 0.46, 0.14), "energy": 820.0, "radius": 0.16},
            {"type": "AREA", "name": "L_Act4_DawnPortal", "loc": (115.6, 43.0, 13.6),
             "rot_euler": (math.radians(84.0), 0.0, math.radians(-90.0)),
             "color": (0.82, 0.92, 1.0), "energy": 5200.0, "size": 3.4},
        ],
    },
]


# ---------------------------------------------------------------------------
# 2. CLI & Poly Haven CC0 Scan Downloader
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="Project: 54 Hill A1 Photorealistic Bodycam v3 Cloud GPU Generator & Renderer"
    )
    parser.add_argument("--input", type=str, default="", help="Path to blockout-coordinates.json.")
    parser.add_argument("--output-dir", type=str, default="/kaggle/working", help="Base output directory.")
    parser.add_argument("--samples", type=int, default=72, help="Cycles samples per 1080p hero still.")
    parser.add_argument("--width", type=int, default=1920, help="Hero still width in pixels.")
    parser.add_argument("--height", type=int, default=1080, help="Hero still height in pixels.")
    parser.add_argument("--distortion", type=float, default=0.65, help="Bodycam lens distortion [0..1].")
    parser.add_argument("--skip-render", action="store_true", help="Only export UE5 greybox (.glb/.fbx).")
    parser.add_argument("--skip-downloads", action="store_true", help="Skip Poly Haven downloads (offline test).")
    parser.add_argument("--video-frames-act1", type=int, default=0, help="Frames for Act 1 Bodycam walk clip (0=off).")
    parser.add_argument("--video-frames-act4", type=int, default=0, help="Frames for Act 4 Bunker-to-Dawn clip (0=off).")
    parser.add_argument("--video-samples", type=int, default=24, help="Cycles samples per 720p video frame.")
    parser.add_argument("--video-width", type=int, default=1280, help="Video width in pixels.")
    parser.add_argument("--video-height", type=int, default=720, help="Video height in pixels.")
    return parser.parse_args(argv)


def resolve_input_json(explicit_path: str) -> Path:
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    script_dir = Path(__file__).resolve().parent
    candidates.extend([
        Path("/kaggle/working/blockout-coordinates.json"),
        Path("/kaggle/working/mythforge-interactive/design/levels/blockout-coordinates.json"),
        script_dir.parent.parent / "design" / "levels" / "blockout-coordinates.json",
        Path("design/levels/blockout-coordinates.json"),
    ])
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(f"[Project54] Could not find blockout-coordinates.json in {candidates}")


def _download_file(url: str, dest: Path) -> Optional[Path]:
    if dest.is_file() and dest.stat().st_size > 1024:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Project54-MythForge/3.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())
        return dest
    except Exception as exc:
        print(f"[Project54][WARN] Download skipped for {dest.name}: {exc}")
        return None


def ensure_polyhaven_scans(cache_dir: Path, skip_downloads: bool = False) -> Tuple[Dict[str, Dict[str, Path]], Dict[str, Path]]:
    """Download & cache real Poly Haven CC0 2K Photogrammetry PBR textures + EXR HDRIs."""
    tex_paths: Dict[str, Dict[str, Path]] = {}
    hdri_paths: Dict[str, Path] = {}
    if skip_downloads:
        return tex_paths, hdri_paths

    t0 = time.time()
    print(f"[Project54] Syncing Poly Haven CC0 2K photogrammetry scans -> {cache_dir}")
    for asset_id, maps in POLYHAVEN_TEXTURES.items():
        asset_dict: Dict[str, Path] = {}
        for channel, url in maps.items():
            ext = Path(url).suffix or ".jpg"
            dest = cache_dir / asset_id / f"{asset_id}_{channel}{ext}"
            got = _download_file(url, dest)
            if got is not None:
                asset_dict[channel] = got
        if asset_dict:
            tex_paths[asset_id] = asset_dict

    for key, url in POLYHAVEN_HDRIS.items():
        dest = cache_dir / "hdris" / Path(url).name
        got = _download_file(url, dest)
        if got is not None:
            hdri_paths[key] = got

    print(
        f"[Project54] Poly Haven CC0 scans ready in {time.time() - t0:.1f}s "
        f"({len(tex_paths)} PBR sets, {len(hdri_paths)} EXR HDRIs)."
    )
    return tex_paths, hdri_paths


# ---------------------------------------------------------------------------
# 3. Scene Reset & Dual NVIDIA T4 CUDA Cycles Configuration (Blender 4.2.3+)
# ---------------------------------------------------------------------------
def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def configure_cycles_dual_t4(samples: int, width: int, height: int) -> List[str]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = max(1, samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True

    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.6
    scene.cycles.volume_max_steps = 80
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    try:
        scene.render.compositor_device = "CPU"
    except Exception:
        pass

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"

    detected_gpus: List[str] = []
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for dev in prefs.devices:
            is_cuda = dev.type == "CUDA"
            dev.use = is_cuda
            if is_cuda:
                detected_gpus.append(dev.name)
    except Exception as exc:
        print(f"[Project54][WARN] CUDA probe failed ({exc}); falling back to CPU.")

    if detected_gpus:
        scene.cycles.device = "GPU"
        print(f"[Project54] Cycles CUDA GPU enabled across {len(detected_gpus)} device(s): {detected_gpus}")
    else:
        scene.cycles.device = "CPU"
        print("[Project54][INFO] No CUDA GPU detected; rendering on CPU fallback.")
    return detected_gpus


# ---------------------------------------------------------------------------
# 4. Blender 4.2 Safe Shader Utilities & Real Poly Haven PBR Builder
# ---------------------------------------------------------------------------
def _set_bsdf_input(bsdf, names: Tuple[str, ...], value) -> None:
    for name in names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return


def _set_displacement_method(mat: bpy.types.Material, method: str = "BOTH") -> None:
    if hasattr(mat, "displacement_method"):
        mat.displacement_method = method
    elif hasattr(mat, "cycles") and hasattr(mat.cycles, "displacement_method"):
        mat.cycles.displacement_method = method


def _new_mix_rgba(nt, blend_type: str = "MIX", clamp_factor: bool = True):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.clamp_factor = clamp_factor
    return node, node.inputs[0], node.inputs[6], node.inputs[7], node.outputs[2]


def _new_mix_float(nt, clamp_factor: bool = True):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "FLOAT"
    node.clamp_factor = clamp_factor
    return node, node.inputs[0], node.inputs[2], node.inputs[3], node.outputs[0]


def _load_image_node(nt, img_path: Path, is_color: bool, vec_out, use_box: bool = True):
    node = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(img_path), check_existing=True)
    try:
        img.colorspace_settings.name = "sRGB" if is_color else "Non-Color"
    except Exception:
        pass
    node.image = img
    if use_box:
        node.projection = "BOX"
        node.projection_blend = 0.25
    nt.links.new(vec_out, node.inputs["Vector"])
    return node


def _add_ao_multiply(nt, base_color_out, distance: float = 0.60, strength: float = 0.72):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = distance
    ao.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.clamp = True
    ramp.inputs["From Min"].default_value = 0.12
    ramp.inputs["From Max"].default_value = 0.92
    ramp.inputs["To Min"].default_value = 1.0 - strength
    ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ramp.inputs["Value"])
    _, fac_in, col_a, col_b, out = _new_mix_rgba(nt, blend_type="MULTIPLY")
    fac_in.default_value = 1.0
    nt.links.new(base_color_out, col_a)
    nt.links.new(ramp.outputs["Result"], col_b)
    return out


def _canonical_material_family(tag: str) -> str:
    low = tag.lower()
    if "sandbag" in low:
        return "Sandbag_Wet"
    if "mud" in low or "clay" in low:
        return "Clay_Mud"
    if "brick" in low or "plaster" in low or "masonry" in low:
        return "Brick_Masonry"
    if "concrete" in low:
        return "BunkerConcrete"
    if "iron" in low or "steel" in low or "metal" in low:
        return "CorrugatedIron"
    if "thick" in low:
        return "Wood_Thick"
    if "medium" in low or "thin" in low:
        return "Wood_Medium"
    if "wood" in low or "timber" in low or "bamboo" in low:
        return "Wood_Timber"
    return "Clay_Mud"


def _build_scanned_pbr_material(
    mat_name: str,
    scan_maps: Dict[str, Path],
    uv_scale: float = 0.55,
    tint_rgba: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    rough_mult: float = 0.85,
    normal_strength: float = 1.15,
    disp_scale: float = 0.045,
    wet_puddles: bool = False,
    wet_coat: float = 0.25,
    use_box_world: bool = True,
) -> bpy.types.Material:
    """Build true photogrammetry-scanned Cycles Principled BSDF with optional monsoon puddles."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH" if disp_scale > 0.001 else "BUMP")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.54)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    if use_box_world:
        nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    else:
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])
    vec_out = mapping.outputs["Vector"]

    # Base Color from real 2K photogrammetry Diffuse scan + tint + Cycles AO
    if "diff" in scan_maps:
        diff_node = _load_image_node(nt, scan_maps["diff"], True, vec_out, use_box=use_box_world)
        _, tf, ta, tb, tinted = _new_mix_rgba(nt, blend_type="MULTIPLY")
        tf.default_value = 1.0
        nt.links.new(diff_node.outputs["Color"], ta)
        tb.default_value = tint_rgba
        col_socket = tinted
    else:
        col_socket = None

    # Roughness from real 2K Roughness scan
    rough_socket = None
    if "rough" in scan_maps:
        r_node = _load_image_node(nt, scan_maps["rough"], False, vec_out, use_box=use_box_world)
        r_mul = nt.nodes.new("ShaderNodeMath")
        r_mul.operation = "MULTIPLY"
        r_mul.use_clamp = True
        r_mul.inputs[1].default_value = rough_mult
        nt.links.new(r_node.outputs["Color"], r_mul.inputs[0])
        rough_socket = r_mul.outputs["Value"]

    # NormalGL from real 2K photogrammetry scan
    normal_socket = None
    if "nor_gl" in scan_maps:
        n_node = _load_image_node(nt, scan_maps["nor_gl"], False, vec_out, use_box=use_box_world)
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_node.outputs["Color"], n_map.inputs["Color"])
        normal_socket = n_map.outputs["Normal"]

    # Displacement height from real 2K photogrammetry Displacement scan
    disp_height_socket = None
    if "disp" in scan_maps:
        d_node = _load_image_node(nt, scan_maps["disp"], False, vec_out, use_box=use_box_world)
        disp_height_socket = d_node.outputs["Color"]

    if wet_puddles:
        # Standing rainwater puddles ONLY on horizontal upward-facing floor/mud surfaces!
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
        up_mask = nt.nodes.new("ShaderNodeMapRange")
        up_mask.clamp = True
        up_mask.interpolation_type = "SMOOTHSTEP"
        up_mask.inputs["From Min"].default_value = 0.80
        up_mask.inputs["From Max"].default_value = 0.94
        nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.inputs["Scale"].default_value = 0.62
        n_macro.inputs["Detail"].default_value = 6.0
        n_macro.inputs["Roughness"].default_value = 0.60
        nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

        puddle_raw = nt.nodes.new("ShaderNodeMapRange")
        puddle_raw.clamp = True
        puddle_raw.interpolation_type = "SMOOTHSTEP"
        puddle_raw.inputs["From Min"].default_value = 0.48
        puddle_raw.inputs["From Max"].default_value = 0.36
        puddle_raw.inputs["To Min"].default_value = 0.0
        puddle_raw.inputs["To Max"].default_value = 1.0
        nt.links.new(n_macro.outputs["Fac"], puddle_raw.inputs["Value"])

        puddle_mask = nt.nodes.new("ShaderNodeMath")
        puddle_mask.operation = "MULTIPLY"
        puddle_mask.use_clamp = True
        nt.links.new(puddle_raw.outputs["Result"], puddle_mask.inputs[0])
        nt.links.new(up_mask.outputs["Result"], puddle_mask.inputs[1])

        if col_socket is not None:
            _, pf, pa, pb, pcol = _new_mix_rgba(nt, blend_type="MULTIPLY")
            nt.links.new(puddle_mask.outputs["Value"], pf)
            nt.links.new(col_socket, pa)
            pb.default_value = (0.36, 0.34, 0.32, 1.0)
            col_socket = pcol

        if rough_socket is not None:
            _, rf, ra, rb, rout = _new_mix_float(nt)
            nt.links.new(puddle_mask.outputs["Value"], rf)
            nt.links.new(rough_socket, ra)
            rb.default_value = 0.025  # Mirror monsoon rainwater puddle!
            rough_socket = rout

        if "Coat Weight" in bsdf.inputs:
            _, cf, ca, cb, cout = _new_mix_float(nt)
            nt.links.new(puddle_mask.outputs["Value"], cf)
            ca.default_value = wet_coat
            cb.default_value = 1.0
            nt.links.new(cout, bsdf.inputs["Coat Weight"])
        _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.03)

        # Flatten normal inside standing puddles so sky/flare reflections are razor sharp!
        if normal_socket is not None:
            flat_mix = nt.nodes.new("ShaderNodeMix")
            flat_mix.data_type = "VECTOR"
            flat_mix.clamp_factor = True
            nt.links.new(puddle_mask.outputs["Value"], flat_mix.inputs[0])
            nt.links.new(normal_socket, flat_mix.inputs[4])
            nt.links.new(geom.outputs["Normal"], flat_mix.inputs[5])
            normal_socket = flat_mix.outputs[1]
    else:
        _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), wet_coat)
        _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.14)

    if col_socket is not None:
        ao_col = _add_ao_multiply(nt, col_socket, distance=0.65, strength=0.72)
        nt.links.new(ao_col, bsdf.inputs["Base Color"])
    else:
        _set_bsdf_input(bsdf, ("Base Color",), tint_rgba)

    if rough_socket is not None:
        nt.links.new(rough_socket, bsdf.inputs["Roughness"])
    else:
        _set_bsdf_input(bsdf, ("Roughness",), 0.55)

    if normal_socket is not None:
        nt.links.new(normal_socket, bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if disp_height_socket is not None and disp_scale > 0.001:
        disp = nt.nodes.new("ShaderNodeDisplacement")
        disp.inputs["Midlevel"].default_value = 0.5
        disp.inputs["Scale"].default_value = disp_scale
        nt.links.new(disp_height_socket, disp.inputs["Height"])
        nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])

    return mat


def get_or_create_photoreal_material(
    material_tag: str,
    cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
    is_vertical_wall: bool = False,
) -> bpy.types.Material:
    family = _canonical_material_family(material_tag)
    suffix = "_Wall" if (family == "Clay_Mud" and is_vertical_wall) else ""
    mat_name = f"M_P54_{family}{suffix}"
    if mat_name in cache:
        return cache[mat_name]

    if family == "Clay_Mud" and is_vertical_wall:
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_mud_03", scan_library.get("brown_mud_02", {})),
            uv_scale=0.52,
            tint_rgba=(0.86, 0.56, 0.38, 1.0),  # Northwest Vietnam laterite dug red clay
            rough_mult=0.92,
            normal_strength=1.35,
            disp_scale=0.055,
            wet_puddles=False,
            wet_coat=0.18,
            use_box_world=True,
        )
    elif family == "Clay_Mud":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_mud_02", {}),
            uv_scale=0.46,
            tint_rgba=(0.78, 0.50, 0.34, 1.0),  # Wet churned Dien Bien Phu mud floor
            rough_mult=0.72,
            normal_strength=1.25,
            disp_scale=0.045,
            wet_puddles=True,
            wet_coat=0.45,
            use_box_world=True,
        )
    elif family == "Sandbag_Wet":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("hessian_230", {}),
            uv_scale=1.65,
            tint_rgba=(0.64, 0.54, 0.40, 1.0),  # Rain-dampened muddy burlap jute
            rough_mult=0.96,
            normal_strength=1.20,
            disp_scale=0.014,
            wet_puddles=False,
            wet_coat=0.10,
            use_box_world=True,
        )
    elif family == "Wood_Thick":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("bark_brown_02", {}),
            uv_scale=0.68,
            tint_rgba=(0.32, 0.24, 0.19, 1.0),  # Charred wet artillery bark & timber logs
            rough_mult=0.76,
            normal_strength=1.40,
            disp_scale=0.040,
            wet_puddles=False,
            wet_coat=0.35,
            use_box_world=True,
        )
    elif family in ("Wood_Timber", "Wood_Medium"):
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_planks_04", {}),
            uv_scale=0.58,
            tint_rgba=(0.62, 0.48, 0.36, 1.0) if family == "Wood_Timber" else (0.82, 0.68, 0.50, 1.0),
            rough_mult=0.72,
            normal_strength=1.15,
            disp_scale=0.020,
            wet_puddles=False,
            wet_coat=0.32,
            use_box_world=True,
        )
    elif family == "Brick_Masonry":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brick_wall_04", {}),
            uv_scale=0.55,
            tint_rgba=(0.76, 0.64, 0.52, 1.0),  # Damp colonial bunker brick & mortar
            rough_mult=0.80,
            normal_strength=1.35,
            disp_scale=0.032,
            wet_puddles=False,
            wet_coat=0.28,
            use_box_world=True,
        )
    else:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            _set_bsdf_input(bsdf, ("Base Color",), (0.14, 0.13, 0.12, 1.0))
            _set_bsdf_input(bsdf, ("Metallic",), 0.78 if family == "CorrugatedIron" else 0.0)
            _set_bsdf_input(bsdf, ("Roughness",), 0.40 if family == "CorrugatedIron" else 0.62)
            _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.30)

    cache[mat_name] = mat
    return mat


# ---------------------------------------------------------------------------
# 5. Build Clean 155-Primitive Hill A1 Greybox & Export UE5 (.GLB + .FBX)
# ---------------------------------------------------------------------------
def _apply_box_uvs(bm: bmesh.types.BMesh) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        nx, ny, nz = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
        for loop in face.loops:
            co = loop.vert.co
            if nz >= nx and nz >= ny:
                u, v = co.x, co.y
            elif nx >= ny:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            loop[uv_layer].uv = (u, v)


def _apply_cylindrical_uvs(bm: bmesh.types.BMesh, radius: float) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    circumference = max(0.1, 2.0 * math.pi * radius)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            if abs(face.normal.z) > 0.75:
                loop[uv_layer].uv = (co.x, co.y)
            else:
                angle = (math.atan2(co.y, co.x) + math.pi) / (2.0 * math.pi)
                loop[uv_layer].uv = (angle * circumference, co.z)


def build_hill_a1_greybox(
    blockout: dict,
    mat_cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
) -> List[bpy.types.Object]:
    scene = bpy.context.scene
    root_col = bpy.data.collections.new("HillA1_Greybox")
    scene.collection.children.link(root_col)

    act_collections: Dict[int, bpy.types.Collection] = {}
    for act_idx, cname in (
        (1, "Act1_StagingTrench"),
        (2, "Act2_PillboxBreach"),
        (3, "Act3_960kgCrater"),
        (4, "Act4_HamNgam_DawnCrest"),
    ):
        col = bpy.data.collections.new(cname)
        root_col.children.link(col)
        act_collections[act_idx] = col

    created_meshes: List[bpy.types.Object] = []
    for prim in blockout.get("primitives", []):
        prim_id = prim["id"]
        shape = prim.get("shape", "box").lower()
        role = prim.get("role", "greybox")
        mat_tag = prim.get("material_tag", "Clay_Mud")
        act = int(prim.get("act", 1))

        px, py, pz = (float(v) / 100.0 for v in prim["pos"])
        sx, sy, sz = (float(v) / 100.0 for v in prim["size"])
        rot_z_rad = math.radians(float(prim.get("rot_z", 0.0)))

        bm = bmesh.new()
        if shape == "cylinder":
            r1 = max(0.05, sx * 0.5)
            r2 = max(0.05, sy * 0.44)
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=32, radius1=r1, radius2=r2, depth=max(0.05, sz)
            )
            bm.normal_update()
            _apply_cylindrical_uvs(bm, r1)
        else:
            bmesh.ops.create_cube(bm, size=1.0)
            for vert in bm.verts:
                vert.co.x *= sx
                vert.co.y *= sy
                vert.co.z *= sz
            bm.normal_update()
            _apply_box_uvs(bm)

        mesh = bpy.data.meshes.new(name=f"SM_{prim_id}")
        bm.to_mesh(mesh)
        bm.free()

        is_smooth = shape == "cylinder"
        for poly in mesh.polygons:
            poly.use_smooth = is_smooth

        obj = bpy.data.objects.new(name=prim_id, object_data=mesh)
        obj.location = (px, py, pz)
        obj.rotation_euler = (0.0, 0.0, rot_z_rad)
        obj["p54_id"] = prim_id
        obj["p54_role"] = role
        obj["p54_material_tag"] = mat_tag
        obj["p54_act"] = act
        obj["p54_size_m"] = [sx, sy, sz]

        is_vert_wall = role in ("trench_wall_clay", "trench_berm_base")
        mat = get_or_create_photoreal_material(mat_tag, mat_cache, scan_library, is_vertical_wall=is_vert_wall)
        obj.data.materials.append(mat)
        act_collections.get(act, root_col).objects.link(obj)
        created_meshes.append(obj)

    print(f"[Project54] Built {len(created_meshes)} Hill A1 primitives with scanned 2K PBR materials.")
    return created_meshes


def export_ue5_greybox(mesh_objects: List[bpy.types.Object], exports_dir: Path) -> Tuple[Path, Path]:
    exports_dir.mkdir(parents=True, exist_ok=True)
    glb_path = exports_dir / "hill_a1_greybox.glb"
    fbx_path = exports_dir / "hill_a1_greybox.fbx"

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objects:
        obj.select_set(True)
    if mesh_objects:
        bpy.context.view_layer.objects.active = mesh_objects[0]

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        bake_space_transform=False,
    )
    bpy.ops.object.select_all(action="DESELECT")
    print(f"[Project54] Exported UE5 GLB ({glb_path.stat().st_size/1024:.1f} KB) & FBX ({fbx_path.stat().st_size/1024:.1f} KB)")
    return glb_path, fbx_path


# ---------------------------------------------------------------------------
# 6. Photoreal Tactical Hero Props: Real 3D Sandbags, Duckboards, Timber Shoring,
#    Barbed Wire, Kerosene Lantern & First-Person Mosin-Nagant M44 Viewmodel!
# ---------------------------------------------------------------------------
def _create_master_sandbag_mesh(mat_sandbag: bpy.types.Material) -> bpy.types.Mesh:
    """Create 1 organic pillowy 3D sandbag mesh (instanced hundreds of times at zero VRAM cost!)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=4, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0  # [-1..1]
        # Pillowy middle bulge + pinched stitched ends along X
        bulge = 1.0 - 0.22 * (nx * nx) - 0.16 * (ny * ny)
        pinch_z = 0.55 + 0.45 * max(0.0, 1.0 - nx * nx * 0.72)
        sag_z = -0.025 * (nx * nx)
        v.co.x *= 0.58
        v.co.y *= 0.29 * (0.90 + 0.16 * bulge)
        v.co.z = v.co.z * 0.17 * pinch_z + sag_z
    bm.normal_update()
    _apply_box_uvs(bm)
    mesh = bpy.data.meshes.new("SM_Hero_SandbagPillow")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat_sandbag)
    return mesh


def _build_first_person_mosin_rig(
    scan_library: Dict[str, Dict[str, Path]],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build detailed smooth-shaded 1st-person Mosin-Nagant M44 carbine + wet olive sleeve."""
    rig = bpy.data.objects.new("Hero_Bodycam_MosinM44_Rig", None)
    col.objects.link(rig)

    # Rich wet oiled walnut stock material
    mat_walnut = _build_scanned_pbr_material(
        "M_Hero_MosinWalnut",
        scan_library.get("brown_planks_04", {}),
        uv_scale=2.8,
        tint_rgba=(0.46, 0.22, 0.10, 1.0),
        rough_mult=0.52,
        normal_strength=0.65,
        disp_scale=0.0,
        wet_puddles=False,
        wet_coat=0.38,
        use_box_world=True,
    )

    # Worn blued Soviet steel barrel & bolt
    mat_steel = bpy.data.materials.new("M_Hero_BluedSteel")
    mat_steel.use_nodes = True
    bsdf_s = mat_steel.node_tree.nodes.get("Principled BSDF")
    if bsdf_s is not None:
        _set_bsdf_input(bsdf_s, ("Base Color",), (0.085, 0.095, 0.110, 1.0))
        _set_bsdf_input(bsdf_s, ("Metallic",), 0.90)
        _set_bsdf_input(bsdf_s, ("Roughness",), 0.26)
        _set_bsdf_input(bsdf_s, ("Coat Weight", "Clearcoat"), 0.25)

    # Rain-soaked matte olive-drab Vietnamese soldier sleeve
    mat_cloth = _build_scanned_pbr_material(
        "M_Hero_VietMinhSleeve",
        scan_library.get("hessian_230", {}),
        uv_scale=6.5,
        tint_rgba=(0.14, 0.16, 0.10, 1.0),
        rough_mult=0.98,
        normal_strength=0.85,
        disp_scale=0.0,
        wet_puddles=False,
        wet_coat=0.06,
        use_box_world=True,
    )

    mat_skin = bpy.data.materials.new("M_Hero_MuddyHand")
    mat_skin.use_nodes = True
    bsdf_sk = mat_skin.node_tree.nodes.get("Principled BSDF")
    if bsdf_sk is not None:
        _set_bsdf_input(bsdf_sk, ("Base Color",), (0.28, 0.17, 0.11, 1.0))
        _set_bsdf_input(bsdf_sk, ("Roughness",), 0.58)
        _set_bsdf_input(bsdf_sk, ("Subsurface Weight",), 0.18)

    def add_part(name: str, bm_fn, loc, rot=(0.0, 0.0, 0.0), mat=mat_steel, bevel_w: float = 0.003):
        bm = bmesh.new()
        bm_fn(bm)
        bm.normal_update()
        _apply_box_uvs(bm)
        m = bpy.data.meshes.new(f"SM_{name}")
        bm.to_mesh(m)
        bm.free()
        for p in m.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, m)
        o.location = loc
        o.rotation_euler = rot
        o.data.materials.append(mat)
        if bevel_w > 0:
            bev = o.modifiers.new("Bevel", "BEVEL")
            bev.width = bevel_w
            bev.segments = 2
            bev.use_clamp_overlap = True
        o.parent = rig
        col.objects.link(o)
        return o

    # Weapon local space: -Z is forward muzzle direction (matching Blender Camera -Z forward!)
    # 1. Wooden forend & stock body
    def mk_box(sx, sy, sz):
        def _f(bm):
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co.x *= sx
                v.co.y *= sy
                v.co.z *= sz
        return _f

    def mk_cyl(r1, r2, depth, segs=20):
        def _f(bm):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=depth)
        return _f

    add_part("M44_StockMain", mk_box(0.044, 0.062, 0.62), (0.0, -0.020, -0.22), mat=mat_walnut, bevel_w=0.009)
    add_part("M44_Handguard", mk_cyl(0.020, 0.017, 0.34, 16), (0.0, 0.012, -0.35), (math.pi / 2, 0.0, 0.0), mat=mat_walnut, bevel_w=0.0)
    add_part("M44_Receiver", mk_cyl(0.019, 0.019, 0.22, 18), (0.0, 0.016, -0.06), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("M44_Barrel", mk_cyl(0.014, 0.010, 0.56, 20), (0.0, 0.019, -0.44), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("M44_CleaningRod", mk_cyl(0.003, 0.003, 0.44, 10), (0.0, 0.003, -0.46), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    # Barrel bands
    add_part("M44_BandRear", mk_cyl(0.022, 0.022, 0.016, 16), (0.0, 0.008, -0.24), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("M44_BandFront", mk_cyl(0.019, 0.019, 0.016, 16), (0.0, 0.009, -0.49), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    # Hooded front sight + rear tangent leaf sight
    add_part("M44_FrontSightBase", mk_box(0.009, 0.024, 0.022), (0.0, 0.032, -0.68), mat=mat_steel, bevel_w=0.0015)
    add_part("M44_FrontHood", mk_cyl(0.011, 0.011, 0.016, 16), (0.0, 0.044, -0.68), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("M44_RearSight", mk_box(0.022, 0.014, 0.056), (0.0, 0.034, -0.22), mat=mat_steel, bevel_w=0.002)
    # Iconic side-folded M44 bayonet along right side of forend!
    add_part("M44_FoldedBayonet", mk_cyl(0.006, 0.002, 0.36, 8), (0.024, 0.006, -0.47), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    # Bolt handle & knob
    add_part("M44_BoltStem", mk_cyl(0.005, 0.005, 0.055, 10), (0.032, 0.016, -0.02), (0.0, math.pi / 2, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("M44_BoltKnob", mk_cyl(0.010, 0.010, 0.020, 12), (0.058, 0.016, -0.02), (0.0, math.pi / 2, 0.0), mat=mat_steel, bevel_w=0.004)
    # Left forearm cuff & hand gripping the wooden forend
    add_part("M44_LeftHand", mk_box(0.068, 0.058, 0.11), (-0.015, -0.046, -0.34), (0.0, 0.0, 0.18), mat=mat_skin, bevel_w=0.016)
    add_part("M44_LeftSleeve", mk_cyl(0.052, 0.044, 0.34, 14), (-0.11, -0.14, -0.20), (math.radians(58.0), 0.0, math.radians(-32.0)), mat=mat_cloth, bevel_w=0.0)
    add_part("M44_RightHand", mk_box(0.062, 0.064, 0.095), (0.012, -0.048, 0.05), mat=mat_skin, bevel_w=0.014)
    return rig


def _mount_weapon_to_camera(
    rig: bpy.types.Object,
    cam_obj: bpy.types.Object,
    sway_yaw_deg: float = 0.0,
    sway_pitch_deg: float = 0.0,
    bob_z: float = 0.0,
) -> None:
    """Attach foreground Mosin-Nagant M44 at authentic 16mm chest-mount Bodycam hipfire pose."""
    rig.parent = cam_obj
    rig.location = (0.175, -0.195 + bob_z, -0.30)
    rig.rotation_euler = (
        math.radians(3.5 + sway_pitch_deg),
        math.radians(11.0 + sway_yaw_deg),
        math.radians(-4.0),
    )


def apply_photoreal_lookdev_detail(
    mesh_objects: List[bpy.types.Object],
    mat_cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
) -> Tuple[bpy.types.Object, bpy.types.Object]:
    """
    Post-export photoreal upgrade:
      - Organic displacement on clay walls/floors/mounds + Banyan stump
      - Real 3D stacked burlap sandbags, duckboards, timber shoring, barbed wire, lantern
      - First-person foreground Mosin-Nagant M44 rifle
      - Volumetric monsoon mist & rain streaks
    """
    scene = bpy.context.scene
    rng = random.Random(19540507)

    tex_mud_disp = bpy.data.textures.new("Tex_HillA1_MudDisplace", type="CLOUDS")
    tex_mud_disp.noise_scale = 0.72
    tex_mud_disp.noise_depth = 5

    tex_stump_disp = bpy.data.textures.new("Tex_HillA1_BanyanShatter", type="CLOUDS")
    tex_stump_disp.noise_scale = 0.34
    tex_stump_disp.noise_depth = 6

    for obj in mesh_objects:
        role = str(obj.get("p54_role", ""))
        mat_tag = str(obj.get("p54_material_tag", ""))
        pid = str(obj.get("p54_id", ""))

        if pid == "A3_Hero_BanyanStump":
            sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 3
            sub.render_levels = 3
            disp = obj.modifiers.new("LookDev_BanyanDisplace", "DISPLACE")
            disp.texture = tex_stump_disp
            disp.texture_coords = "GLOBAL"
            disp.strength = 0.26
            for p in obj.data.polygons:
                p.use_smooth = True
            continue

        if mat_tag == "Sandbag_Wet":
            bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
            bev.width = 0.055
            bev.segments = 3
            bev.use_clamp_overlap = True
            sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 2
            sub.render_levels = 2
            for p in obj.data.polygons:
                p.use_smooth = True
        elif mat_tag == "Clay_Mud":
            if role in ("low_cover_mud_mound", "trench_berm_base"):
                bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
                bev.width = 0.16
                bev.segments = 3
                bev.use_clamp_overlap = True
                sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
                sub.subdivision_type = "SIMPLE"
                sub.levels = 3
                sub.render_levels = 3
                disp = obj.modifiers.new("LookDev_MudDisp", "DISPLACE")
                disp.texture = tex_mud_disp
                disp.texture_coords = "GLOBAL"
                disp.strength = 0.11
                for p in obj.data.polygons:
                    p.use_smooth = True
            elif role in ("trench_wall_clay", "trench_floor"):
                sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
                sub.subdivision_type = "SIMPLE"
                sub.levels = 2
                sub.render_levels = 2
                disp = obj.modifiers.new("LookDev_MudDisp", "DISPLACE")
                disp.texture = tex_mud_disp
                disp.texture_coords = "GLOBAL"
                disp.strength = 0.055 if role == "trench_wall_clay" else 0.022
                for p in obj.data.polygons:
                    p.use_smooth = True
        elif mat_tag in ("Wood_Timber", "Wood_Thick", "Wood_Medium", "Brick_Masonry"):
            bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
            bev.width = 0.020 if mat_tag != "Brick_Masonry" else 0.015
            bev.segments = 2
            bev.use_clamp_overlap = True

    bg_col = bpy.data.collections.new("LookDev_PhotorealBackdrop")
    scene.collection.children.link(bg_col)

    mat_sandbag = get_or_create_photoreal_material("Sandbag_Wet", mat_cache, scan_library)
    mat_timber = get_or_create_photoreal_material("Wood_Timber", mat_cache, scan_library)
    mat_bark = get_or_create_photoreal_material("Wood_Thick", mat_cache, scan_library)
    mat_crate = get_or_create_photoreal_material("Wood_Medium", mat_cache, scan_library)
    mat_mud_floor = get_or_create_photoreal_material("Clay_Mud", mat_cache, scan_library, is_vertical_wall=False)
    mat_wire = get_or_create_photoreal_material("CorrugatedIron", mat_cache, scan_library)

    # --- A. Real 3D Individually Stacked Beveled Sandbag Pillows along all hero zones! ---
    sb_mesh = _create_master_sandbag_mesh(mat_sandbag)

    def place_sandbag_wall(x0: float, x1: float, y: float, z_base: float, rows: int = 3, along_x: bool = True):
        length = abs(x1 - x0)
        count = max(2, int(length / 0.56))
        for r in range(rows):
            stagger = 0.28 if (r % 2 == 1) else 0.0
            for i in range(count):
                t = (i * 0.56 + stagger)
                if t > length:
                    continue
                o = bpy.data.objects.new(f"SB_{r}_{i}_{int(x0)}", sb_mesh)
                if along_x:
                    o.location = (
                        min(x0, x1) + t + rng.uniform(-0.02, 0.02),
                        y + rng.uniform(-0.04, 0.04),
                        z_base + 0.08 + r * 0.145,
                    )
                    o.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.05, 0.05), rng.uniform(-0.14, 0.14))
                else:
                    o.location = (
                        y + rng.uniform(-0.04, 0.04),
                        min(x0, x1) + t + rng.uniform(-0.02, 0.02),
                        z_base + 0.08 + r * 0.145,
                    )
                    o.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.05, 0.05), math.pi / 2 + rng.uniform(-0.14, 0.14))
                bg_col.objects.link(o)

    # Act 1 Staging Trench parapet rims (both sides!) — destroys flat clay wall silhouette!
    place_sandbag_wall(10.5, 25.0, 40.02, 3.15, rows=3, along_x=True)
    place_sandbag_wall(10.5, 25.0, 41.98, 3.15, rows=3, along_x=True)
    # Act 2 Pillbox parapet & assault cover sandbags
    place_sandbag_wall(46.0, 52.0, 42.10, 4.95, rows=3, along_x=True)
    place_sandbag_wall(46.5, 52.5, 45.80, 5.05, rows=2, along_x=True)
    place_sandbag_wall(41.2, 44.8, 52.05, 7.10, rows=2, along_x=False)
    # Act 4 Western Dawn Crest sandbag emplacements right outside Hầm Ngầm doorway!
    place_sandbag_wall(116.5, 128.5, 41.2, 12.15, rows=3, along_x=True)
    place_sandbag_wall(116.5, 128.5, 44.8, 12.15, rows=3, along_x=True)

    # --- B. Act 1 Sunken Mud Duckboards + Crooked Shoring Logs + Crossbeams + Barbed Wire ---
    bm_plank = bmesh.new()
    bmesh.ops.create_cube(bm_plank, size=1.0)
    for v in bm_plank.verts:
        v.co.x *= 0.20
        v.co.y *= 1.18
        v.co.z *= 0.042
    bm_plank.normal_update()
    _apply_box_uvs(bm_plank)
    plank_mesh = bpy.data.meshes.new("SM_Hero_DuckboardPlank")
    bm_plank.to_mesh(plank_mesh)
    bm_plank.free()
    plank_mesh.materials.append(mat_timber)

    # Lay sunken weathered duckboards along Act 1 trench floor (X=10.5..24.5m, Z=1.25m)
    x_cur = 10.6
    idx_db = 0
    while x_cur < 24.4:
        # Leave natural muddy puddle gaps where rainwater reflects the 2600K parachute flare!
        if idx_db % 9 not in (4, 5):
            o = bpy.data.objects.new(f"Duckboard_{idx_db}", plank_mesh)
            o.location = (x_cur, 41.0 + rng.uniform(-0.08, 0.08), 1.255 + rng.uniform(-0.015, 0.008))
            o.rotation_euler = (rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05), rng.uniform(-0.08, 0.08))
            bg_col.objects.link(o)
        x_cur += 0.26
        idx_db += 1

    # Organic round timber trench shoring posts + overhead crossbeams (bark_brown_02 scanned!)
    bm_log = bmesh.new()
    bmesh.ops.create_cone(bm_log, cap_ends=True, segments=12, radius1=0.078, radius2=0.068, depth=2.25)
    bm_log.normal_update()
    _apply_cylindrical_uvs(bm_log, 0.075)
    log_mesh = bpy.data.meshes.new("SM_Hero_ShoringLog")
    bm_log.to_mesh(log_mesh)
    bm_log.free()
    for p in log_mesh.polygons:
        p.use_smooth = True
    log_mesh.materials.append(mat_bark)

    for tx in (11.8, 13.8, 15.8, 17.8, 19.8, 21.8, 23.8):
        for side_y in (40.28, 41.72):
            p_obj = bpy.data.objects.new(f"ShoringPost_{tx:.1f}_{side_y:.1f}", log_mesh)
            p_obj.location = (tx + rng.uniform(-0.06, 0.06), side_y, 2.34)
            p_obj.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.05, 0.05), rng.uniform(0.0, 6.28))
            bg_col.objects.link(p_obj)
        # Overhead timber brace beam every 4m (keeps sky & flare wide open!)
        if int(round(tx)) in (12, 16, 20):
            b_obj = bpy.data.objects.new(f"ShoringBeam_{tx:.1f}", log_mesh)
            b_obj.location = (tx, 41.0, 3.38)
            b_obj.rotation_euler = (math.pi / 2, rng.uniform(-0.03, 0.03), rng.uniform(-0.04, 0.04))
            b_obj.scale = (0.85, 0.85, 0.82)
            bg_col.objects.link(b_obj)

    # Barbed-wire X-stakes silhouetted atop Act 1, Act 2 & Act 4 parapets
    bm_stake = bmesh.new()
    bmesh.ops.create_cone(bm_stake, cap_ends=True, segments=8, radius1=0.028, radius2=0.020, depth=1.15)
    bm_stake.normal_update()
    stake_mesh = bpy.data.meshes.new("SM_Hero_BarbedStake")
    bm_stake.to_mesh(stake_mesh)
    bm_stake.free()
    stake_mesh.materials.append(mat_bark)

    for sx, sy, sz in (
        (13.2, 40.0, 3.72), (16.5, 42.0, 3.72), (19.6, 40.0, 3.72), (22.8, 42.0, 3.72),
        (48.5, 42.0, 5.45), (50.8, 45.6, 5.50),
        (119.0, 41.2, 12.65), (122.5, 44.8, 12.65), (126.0, 41.2, 12.65),
    ):
        for ang in (-0.52, 0.52):
            st = bpy.data.objects.new(f"Stake_{sx}_{ang:.1f}", stake_mesh)
            st.location = (sx, sy, sz)
            st.rotation_euler = (ang, rng.uniform(-0.08, 0.08), rng.uniform(-0.2, 0.2))
            bg_col.objects.link(st)

    # Act 1 Historical Props: Wooden ammo crate + Glowing Tin Kerosene Storm Lantern (2000K)
    bm_cr = bmesh.new()
    bmesh.ops.create_cube(bm_cr, size=1.0)
    for v in bm_cr.verts:
        v.co.x *= 0.62
        v.co.y *= 0.34
        v.co.z *= 0.30
    bm_cr.normal_update()
    _apply_box_uvs(bm_cr)
    cr_mesh = bpy.data.meshes.new("SM_Hero_AmmoCrate")
    bm_cr.to_mesh(cr_mesh)
    bm_cr.free()
    cr_mesh.materials.append(mat_crate)
    cr_obj = bpy.data.objects.new("Hero_Act1_AmmoCrate", cr_mesh)
    cr_obj.location = (14.2, 41.68, 1.42)
    cr_obj.rotation_euler = (0.0, 0.0, 0.12)
    bg_col.objects.link(cr_obj)

    mat_wick = bpy.data.materials.new("M_Hero_LanternFlame")
    mat_wick.use_nodes = True
    nt_w = mat_wick.node_tree
    nt_w.nodes.clear()
    em_w = nt_w.nodes.new("ShaderNodeEmission")
    em_w.inputs["Color"].default_value = (1.0, 0.52, 0.14, 1.0)
    em_w.inputs["Strength"].default_value = 42.0
    nt_w.links.new(em_w.outputs["Emission"], nt_w.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])

    bm_lan = bmesh.new()
    bmesh.ops.create_cone(bm_lan, cap_ends=True, segments=12, radius1=0.065, radius2=0.055, depth=0.18)
    m_lan = bpy.data.meshes.new("SM_Hero_TinLantern")
    bm_lan.to_mesh(m_lan)
    bm_lan.free()
    lan_obj = bpy.data.objects.new("Hero_Act1_KeroseneLantern", m_lan)
    lan_obj.location = (14.2, 41.72, 2.15)
    lan_obj.data.materials.append(mat_wick)
    bg_col.objects.link(lan_obj)

    # --- C. Valley Ground Skirt, Distant Misty Muong Thanh Ridges, Parachute Flares & Victory Flag ---
    bm_skirt = bmesh.new()
    bmesh.ops.create_grid(bm_skirt, x_segments=32, y_segments=32, size=260.0)
    _apply_box_uvs(bm_skirt)
    skirt_mesh = bpy.data.meshes.new("SM_LookDev_ValleySkirt")
    bm_skirt.to_mesh(skirt_mesh)
    bm_skirt.free()
    skirt_obj = bpy.data.objects.new("LookDev_ValleyFloorSkirt", skirt_mesh)
    skirt_obj.location = (70.0, 42.5, 0.45)
    skirt_obj.data.materials.append(mat_mud_floor)
    bg_col.objects.link(skirt_obj)

    bm_ridge = bmesh.new()
    bmesh.ops.create_grid(bm_ridge, x_segments=28, y_segments=48, size=1.0)
    for v in bm_ridge.verts:
        wx = v.co.x * 95.0
        wy = v.co.y * 280.0
        ridge_h = 18.0 + 14.0 * math.sin(wy * 0.035 + 0.7) * math.cos(wx * 0.04) + 7.5 * math.sin(wy * 0.085 - wx * 0.05)
        v.co = Vector((wx, wy, max(0.0, ridge_h)))
    bm_ridge.normal_update()
    ridge_mesh = bpy.data.meshes.new("SM_LookDev_MuongThanhRidges")
    bm_ridge.to_mesh(ridge_mesh)
    bm_ridge.free()
    for p in ridge_mesh.polygons:
        p.use_smooth = True
    ridge_obj = bpy.data.objects.new("LookDev_MuongThanhRidges", ridge_mesh)
    ridge_obj.location = (225.0, 43.0, 4.0)
    mat_ridge = bpy.data.materials.new("M_LookDev_DistantRidge")
    mat_ridge.use_nodes = True
    bsdf_r = mat_ridge.node_tree.nodes.get("Principled BSDF")
    if bsdf_r is not None:
        _set_bsdf_input(bsdf_r, ("Base Color",), (0.045, 0.068, 0.062, 1.0))
        _set_bsdf_input(bsdf_r, ("Roughness",), 0.92)
    ridge_obj.data.materials.append(mat_ridge)
    bg_col.objects.link(ridge_obj)

    # Parachute Flares
    mat_flare_core = bpy.data.materials.new("M_LookDev_FlareCore2600K")
    mat_flare_core.use_nodes = True
    nt_fc = mat_flare_core.node_tree
    nt_fc.nodes.clear()
    em_fc = nt_fc.nodes.new("ShaderNodeEmission")
    em_fc.inputs["Color"].default_value = (1.0, 0.65, 0.25, 1.0)
    em_fc.inputs["Strength"].default_value = 110.0
    nt_fc.links.new(em_fc.outputs["Emission"], nt_fc.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])

    mat_silk = bpy.data.materials.new("M_LookDev_FlareSilk")
    mat_silk.use_nodes = True
    bsdf_s = mat_silk.node_tree.nodes.get("Principled BSDF")
    if bsdf_s is not None:
        _set_bsdf_input(bsdf_s, ("Base Color",), (0.72, 0.66, 0.56, 1.0))
        _set_bsdf_input(bsdf_s, ("Roughness",), 0.78)
        _set_bsdf_input(bsdf_s, ("Subsurface Weight",), 0.55)

    for idx, (fx, fy, fz) in enumerate(((24.5, 41.2, 8.8), (47.5, 48.0, 12.2), (89.5, 59.5, 17.5)), 1):
        bm_f = bmesh.new()
        bmesh.ops.create_uvsphere(bm_f, u_segments=12, v_segments=8, radius=0.14)
        mf = bpy.data.meshes.new(f"SM_LookDev_FlareCore_{idx}")
        bm_f.to_mesh(mf)
        bm_f.free()
        fo = bpy.data.objects.new(f"LookDev_FlareCore_{idx}", mf)
        fo.location = (fx, fy, fz)
        fo.data.materials.append(mat_flare_core)
        bg_col.objects.link(fo)

        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=16, radius1=0.72, radius2=0.12, depth=0.52)
        mc = bpy.data.meshes.new(f"SM_LookDev_FlareChute_{idx}")
        bm_c.to_mesh(mc)
        bm_c.free()
        co = bpy.data.objects.new(f"LookDev_FlareChute_{idx}", mc)
        co.location = (fx, fy, fz + 1.20)
        co.data.materials.append(mat_silk)
        bg_col.objects.link(co)

    # Act 4 Victory Flag Landmark (at OBJ_ACT4_SUMMIT_FLAG)
    bm_pole = bmesh.new()
    bmesh.ops.create_cone(bm_pole, cap_ends=True, segments=10, radius1=0.04, radius2=0.03, depth=3.6)
    m_pole = bpy.data.meshes.new("SM_LookDev_FlagPole")
    bm_pole.to_mesh(m_pole)
    bm_pole.free()
    o_pole = bpy.data.objects.new("LookDev_SummitFlagPole", m_pole)
    o_pole.location = (131.0, 43.0, 15.8)
    o_pole.data.materials.append(mat_timber)
    bg_col.objects.link(o_pole)

    bm_flag = bmesh.new()
    bmesh.ops.create_grid(bm_flag, x_segments=12, y_segments=6, size=1.0)
    for v in bm_flag.verts:
        u = (v.co.x + 1.0) * 0.5
        v.co = Vector((u * 1.38, 0.08 * math.sin(u * 6.5), v.co.y * 0.45))
    bm_flag.normal_update()
    m_flag = bpy.data.meshes.new("SM_LookDev_VictoryFlag")
    bm_flag.to_mesh(m_flag)
    bm_flag.free()
    for p in m_flag.polygons:
        p.use_smooth = True
    o_flag = bpy.data.objects.new("LookDev_VictoryFlag", m_flag)
    o_flag.location = (131.0, 43.0, 17.1)
    o_flag.rotation_euler = (0.0, 0.0, math.radians(-22.0))
    mat_flag = bpy.data.materials.new("M_LookDev_VictoryFlagCrimson")
    mat_flag.use_nodes = True
    bsdf_fl = mat_flag.node_tree.nodes.get("Principled BSDF")
    if bsdf_fl is not None:
        _set_bsdf_input(bsdf_fl, ("Base Color",), (0.38, 0.022, 0.018, 1.0))
        _set_bsdf_input(bsdf_fl, ("Roughness",), 0.72)
    o_flag.data.materials.append(mat_flag)
    bg_col.objects.link(o_flag)

    # --- D. Volumetric Monsoon Ground Mist & Cordite Smoke Domain ---
    bm_vol = bmesh.new()
    bmesh.ops.create_cube(bm_vol, size=1.0)
    for v in bm_vol.verts:
        v.co.x *= 165.0
        v.co.y *= 85.0
        v.co.z *= 28.0
    m_vol = bpy.data.meshes.new("SM_LookDev_VolumetricMist")
    bm_vol.to_mesh(m_vol)
    bm_vol.free()
    vol_obj = bpy.data.objects.new("LookDev_VolumetricMist", m_vol)
    vol_obj.location = (74.0, 43.0, 13.5)

    mat_vol = bpy.data.materials.new("M_LookDev_VolumetricMist")
    mat_vol.use_nodes = True
    nt_v = mat_vol.node_tree
    nt_v.nodes.clear()
    v_out = nt_v.nodes.new("ShaderNodeOutputMaterial")
    v_princ = nt_v.nodes.new("ShaderNodeVolumePrincipled")
    v_princ.name = "P54_VolPrincipled"
    v_princ.inputs["Color"].default_value = (0.55, 0.52, 0.48, 1.0)
    v_princ.inputs["Anisotropy"].default_value = 0.70

    geom_v = nt_v.nodes.new("ShaderNodeNewGeometry")
    sep_v = nt_v.nodes.new("ShaderNodeSeparateXYZ")
    nt_v.links.new(geom_v.outputs["Position"], sep_v.inputs["Vector"])

    h_fade = nt_v.nodes.new("ShaderNodeMapRange")
    h_fade.name = "P54_MistHeightFade"
    h_fade.clamp = True
    h_fade.inputs["From Min"].default_value = 1.5
    h_fade.inputs["From Max"].default_value = 14.0
    h_fade.inputs["To Min"].default_value = 1.0
    h_fade.inputs["To Max"].default_value = 0.12
    nt_v.links.new(sep_v.outputs["Z"], h_fade.inputs["Value"])

    v_noise = nt_v.nodes.new("ShaderNodeTexNoise")
    v_noise.inputs["Scale"].default_value = 0.16
    v_noise.inputs["Detail"].default_value = 4.0
    v_noise.inputs["Roughness"].default_value = 0.60
    v_noise.inputs["Distortion"].default_value = 0.55
    nt_v.links.new(geom_v.outputs["Position"], v_noise.inputs["Vector"])

    v_billow = nt_v.nodes.new("ShaderNodeMapRange")
    v_billow.clamp = True
    v_billow.inputs["From Min"].default_value = 0.30
    v_billow.inputs["From Max"].default_value = 0.78
    v_billow.inputs["To Min"].default_value = 0.28
    v_billow.inputs["To Max"].default_value = 1.00
    nt_v.links.new(v_noise.outputs["Fac"], v_billow.inputs["Value"])

    mul_shape = nt_v.nodes.new("ShaderNodeMath")
    mul_shape.operation = "MULTIPLY"
    nt_v.links.new(h_fade.outputs["Result"], mul_shape.inputs[0])
    nt_v.links.new(v_billow.outputs["Result"], mul_shape.inputs[1])

    mul_dens = nt_v.nodes.new("ShaderNodeMath")
    mul_dens.name = "P54_MistDensityScale"
    mul_dens.operation = "MULTIPLY"
    mul_dens.inputs[1].default_value = 0.014
    nt_v.links.new(mul_shape.outputs["Value"], mul_dens.inputs[0])

    nt_v.links.new(mul_dens.outputs["Value"], v_princ.inputs["Density"])
    nt_v.links.new(v_princ.outputs["Volume"], v_out.inputs["Volume"])
    vol_obj.data.materials.append(mat_vol)
    bg_col.objects.link(vol_obj)

    # --- E. First-Person Foreground Mosin-Nagant M44 Rifle Rig ---
    weapon_rig = _build_first_person_mosin_rig(scan_library, bg_col)

    print("[Project54] Photoreal v3 tactical dressing (3D sandbags, duckboards, shoring, M44 rig) ready.")
    return vol_obj, weapon_rig


def _update_volumetric_mist(
    vol_obj: bpy.types.Object, density: float, color_rgba: Tuple[float, float, float, float], base_z: float
) -> None:
    mat = vol_obj.data.materials[0]
    nt = mat.node_tree
    princ = nt.nodes.get("P54_VolPrincipled")
    fade = nt.nodes.get("P54_MistHeightFade")
    dens = nt.nodes.get("P54_MistDensityScale")
    if princ is not None:
        princ.inputs["Color"].default_value = color_rgba
    if fade is not None:
        fade.inputs["From Min"].default_value = base_z
        fade.inputs["From Max"].default_value = base_z + 13.5
    if dens is not None:
        dens.inputs[1].default_value = density


# ---------------------------------------------------------------------------
# 7. Blender 4.2 Compositor — 1954 Bodycam Raw Lens Post-Process
# ---------------------------------------------------------------------------
def setup_bodycam_compositor(distortion_strength: float = 0.65) -> Dict[str, bpy.types.Node]:
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    S = max(0.0, min(1.0, float(distortion_strength)))

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-900, 0)

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.name = "P54_BodycamGlare"
    glare.location = (-660, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.00
    glare.mix = -0.30
    glare.size = 7
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])

    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.name = "P54_BodycamLensDist"
    lens.location = (-420, 0)
    lens.use_fit = True
    lens.use_projector = False
    lens.inputs["Distort"].default_value = 0.20 * S
    lens.inputs["Dispersion"].default_value = 0.022 * S
    nt.links.new(glare.outputs["Image"], lens.inputs["Image"])

    # Refined crisp high-ISO film texture (subtle 0.055 weight — sharp photoreal detail!)
    luma = nt.nodes.new("CompositorNodeRGBToBW")
    luma.location = (-420, -240)
    nt.links.new(lens.outputs["Image"], luma.inputs["Image"])

    inv_luma = nt.nodes.new("CompositorNodeMath")
    inv_luma.operation = "SUBTRACT"
    inv_luma.use_clamp = True
    inv_luma.inputs[0].default_value = 1.0
    nt.links.new(luma.outputs["Val"], inv_luma.inputs[1])

    shadow_pow = nt.nodes.new("CompositorNodeMath")
    shadow_pow.operation = "POWER"
    shadow_pow.use_clamp = True
    shadow_pow.inputs[1].default_value = 1.5
    nt.links.new(inv_luma.outputs["Value"], shadow_pow.inputs[0])

    grain_weight = nt.nodes.new("CompositorNodeMath")
    grain_weight.operation = "MULTIPLY"
    grain_weight.inputs[1].default_value = 0.055
    nt.links.new(shadow_pow.outputs["Value"], grain_weight.inputs[0])

    grain_tex = bpy.data.textures.new("Tex_Bodycam1954FilmGrain", type="NOISE")
    tex_node = nt.nodes.new("CompositorNodeTexture")
    tex_node.texture = grain_tex

    grain_mix = nt.nodes.new("CompositorNodeMixRGB")
    grain_mix.blend_type = "OVERLAY"
    nt.links.new(grain_weight.outputs["Value"], grain_mix.inputs["Fac"])
    nt.links.new(lens.outputs["Image"], grain_mix.inputs[1])
    nt.links.new(tex_node.outputs["Color"], grain_mix.inputs[2])

    ellipse = nt.nodes.new("CompositorNodeEllipseMask")
    ellipse.width = 0.90
    ellipse.height = 0.84
    ellipse.mask_type = "ADD"

    vig_blur = nt.nodes.new("CompositorNodeBlur")
    vig_blur.filter_type = "GAUSS"
    vig_blur.use_relative = False
    vig_blur.size_x = 280
    vig_blur.size_y = 280
    nt.links.new(ellipse.outputs["Mask"], vig_blur.inputs["Image"])

    vig_mix = nt.nodes.new("CompositorNodeMixRGB")
    vig_mix.blend_type = "MULTIPLY"
    vig_mix.inputs["Fac"].default_value = 0.28 + 0.14 * S
    nt.links.new(grain_mix.outputs["Image"], vig_mix.inputs[1])
    nt.links.new(vig_blur.outputs["Image"], vig_mix.inputs[2])

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.990, 0.995, 1.005)
    cb.gamma = (0.996, 1.000, 1.004)
    cb.gain = (1.02, 1.01, 1.00)
    nt.links.new(vig_mix.outputs["Image"], cb.inputs["Image"])

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(cb.outputs["Image"], comp.inputs["Image"])
    return {"glare": glare, "lens": lens}


# ---------------------------------------------------------------------------
# 8. Real EXR HDRI World Lighting, 1080p Hero Stills & Path-Traced Bodycam Video
# ---------------------------------------------------------------------------
def _set_world_hdri(
    hdri_path: Optional[Path],
    fallback_rgba: Tuple[float, float, float, float],
    strength: float,
    rot_z_deg: float = 0.0,
) -> None:
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World_HillA1")
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    if hdri_path is not None and hdri_path.is_file():
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_path), check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = fallback_rgba

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _spawn_shot_lights(light_specs: List[dict], col: bpy.types.Collection) -> List[bpy.types.Object]:
    created: List[bpy.types.Object] = []
    for spec in light_specs:
        ltype = spec["type"]
        ldata = bpy.data.lights.new(name=spec["name"], type=ltype)
        ldata.color = spec["color"]
        ldata.energy = spec["energy"]
        if ltype == "POINT":
            ldata.shadow_soft_size = spec.get("radius", 0.45)
        elif ltype == "SUN":
            ldata.angle = math.radians(spec.get("angle_deg", 14.0))
        elif ltype == "AREA":
            ldata.size = spec.get("size", 2.5)
        lobj = bpy.data.objects.new(name=spec["name"], object_data=ldata)
        lobj.location = spec["loc"]
        if "rot_euler" in spec:
            lobj.rotation_euler = spec["rot_euler"]
        col.objects.link(lobj)
        created.append(lobj)
    return created


def _create_bodycam_camera(cam_spec: dict, col: bpy.types.Collection) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name=cam_spec["name"])
    cam_data.lens = cam_spec.get("focal_mm", 16.0)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.04
    cam_data.clip_end = 600.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = float(cam_spec.get("dof_distance_m", 9.0))
    cam_data.dof.aperture_fstop = float(cam_spec.get("dof_fstop", 3.5))

    cam_obj = bpy.data.objects.new(name=cam_spec["name"], object_data=cam_data)
    origin = Vector(cam_spec["location_m"])
    target = Vector(cam_spec["target_m"])
    direction = (target - origin).normalized()
    quat = direction.to_track_quat("-Z", "Y")
    cam_obj.location = origin
    cam_obj.rotation_euler = quat.to_euler()
    cam_obj.rotation_euler.rotate_axis("Z", math.radians(cam_spec.get("roll_deg", 0.0)))
    col.objects.link(cam_obj)
    return cam_obj


def render_photoreal_lookdev_cameras(
    renders_dir: Path,
    vol_obj: bpy.types.Object,
    weapon_rig: bpy.types.Object,
    comp_nodes: Dict[str, bpy.types.Node],
    hdri_library: Dict[str, Path],
) -> List[Dict[str, object]]:
    renders_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.use_motion_blur = False

    cam_col = bpy.data.collections.new("LookDev_Cameras")
    scene.collection.children.link(cam_col)
    light_col = bpy.data.collections.new("LookDev_ShotLights")
    scene.collection.children.link(light_col)

    results: List[Dict[str, object]] = []
    for spec in LOOKDEV_CAMERAS:
        t0 = time.time()
        cam_obj = _create_bodycam_camera(spec, cam_col)
        scene.camera = cam_obj
        _mount_weapon_to_camera(weapon_rig, cam_obj)
        scene.view_settings.exposure = spec.get("exposure", 0.0)
        _set_world_hdri(
            hdri_library.get(spec.get("hdri_key", "night")),
            spec["world_color"],
            spec["world_strength"],
            spec.get("hdri_rot_deg", 0.0),
        )
        _update_volumetric_mist(
            vol_obj,
            density=spec.get("mist_density", 0.015),
            color_rgba=spec.get("mist_color", (0.55, 0.52, 0.48, 1.0)),
            base_z=spec.get("mist_base_z", 1.5),
        )
        if "glare" in comp_nodes:
            comp_nodes["glare"].threshold = spec.get("glare_threshold", 1.0)

        shot_lights = _spawn_shot_lights(spec["lights"], light_col)
        out_png = renders_dir / f"{spec['name']}.png"
        scene.render.filepath = str(out_png)
        print(f"[Project54] Rendering PHOTOREAL v3 {spec['name']} -> {out_png}")
        bpy.ops.render.render(write_still=True)

        elapsed = round(time.time() - t0, 2)
        results.append({
            "camera": spec["name"],
            "title": spec["title"],
            "act": spec["act"],
            "focal_mm": spec["focal_mm"],
            "agl_cm": 142.0,
            "output_png": str(out_png),
            "render_seconds": elapsed,
        })
        print(f"[Project54] Completed {spec['name']} in {elapsed:.2f}s")

        for lobj in shot_lights:
            ldata = lobj.data
            bpy.data.objects.remove(lobj, do_unlink=True)
            bpy.data.lights.remove(ldata, do_unlink=True)

    return results


def render_bodycam_walk_sequence(
    clip_name: str,
    base_spec: dict,
    start_xyz: Tuple[float, float, float],
    end_xyz: Tuple[float, float, float],
    target_xyz: Tuple[float, float, float],
    num_frames: int,
    frames_dir: Path,
    vol_obj: bpy.types.Object,
    weapon_rig: bpy.types.Object,
    comp_nodes: Dict[str, bpy.types.Node],
    hdri_library: Dict[str, Path],
    video_width: int,
    video_height: int,
    video_samples: int,
    auto_exposure_bunker_exit: bool = False,
) -> Dict[str, object]:
    """Render continuous Path-Traced handheld Bodycam walk-through frame sequence."""
    t0 = time.time()
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.resolution_x = video_width
    scene.render.resolution_y = video_height
    scene.cycles.samples = max(8, video_samples)
    scene.cycles.adaptive_threshold = 0.025
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35

    col = bpy.data.collections.new(f"Video_{clip_name}")
    scene.collection.children.link(col)
    cam_obj = _create_bodycam_camera(base_spec, col)
    scene.camera = cam_obj
    _set_world_hdri(
        hdri_library.get(base_spec.get("hdri_key", "night")),
        base_spec["world_color"],
        base_spec["world_strength"],
        base_spec.get("hdri_rot_deg", 0.0),
    )
    _update_volumetric_mist(
        vol_obj,
        density=base_spec.get("mist_density", 0.015),
        color_rgba=base_spec.get("mist_color", (0.55, 0.52, 0.48, 1.0)),
        base_z=base_spec.get("mist_base_z", 1.5),
    )
    shot_lights = _spawn_shot_lights(base_spec["lights"], col)

    p0 = Vector(start_xyz)
    p1 = Vector(end_xyz)
    tgt_base = Vector(target_xyz)

    # Keyframe full camera + foreground rifle trajectory first so Cycles generates TRUE physical Motion Blur!
    for f in range(num_frames):
        u = f / max(1, num_frames - 1)
        sec = f / 24.0
        step_phase = sec * 6.8
        bob_z = math.sin(step_phase) * 0.032 + math.sin(step_phase * 2.0 + 0.4) * 0.010
        sway_y = math.cos(step_phase * 0.5) * 0.026
        roll_deg = base_spec.get("roll_deg", 0.0) + math.sin(step_phase * 0.5) * 1.9

        pos = p0.lerp(p1, u) + Vector((0.0, sway_y, bob_z))
        look_offset = Vector((0.0, math.sin(sec * 1.15) * 1.15, math.cos(sec * 0.85) * 0.35))
        direction = ((tgt_base + look_offset) - pos).normalized()
        quat = direction.to_track_quat("-Z", "Y")
        cam_obj.location = pos
        cam_obj.rotation_euler = quat.to_euler()
        cam_obj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
        cam_obj.keyframe_insert(data_path="location", frame=f + 1)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f + 1)

        _mount_weapon_to_camera(
            weapon_rig,
            cam_obj,
            sway_yaw_deg=math.sin(sec * 1.15 - 0.35) * 5.2,
            sway_pitch_deg=math.cos(step_phase) * 1.8,
            bob_z=bob_z * 0.45,
        )
        weapon_rig.keyframe_insert(data_path="location", frame=f + 1)
        weapon_rig.keyframe_insert(data_path="rotation_euler", frame=f + 1)

    print(f"[Project54] Rendering Bodycam Video '{clip_name}' ({num_frames} frames @ {video_width}x{video_height}, {video_samples} spp)")
    for f in range(num_frames):
        u = f / max(1, num_frames - 1)
        sec = f / 24.0
        # Flickering parachute flare or bunker lantern life
        for lobj in shot_lights:
            if "Flare" in lobj.name:
                lobj.data.energy = base_spec["lights"][0]["energy"] * (0.92 + 0.14 * math.sin(sec * 19.0))
            elif "Lantern" in lobj.name:
                lobj.data.energy = 680.0 * (0.88 + 0.22 * math.sin(sec * 13.0))

        # Bodycam Magic #2: Sluggish Auto-Exposure Whiteout exiting Dark Ham Ngam into Blinding Dawn!
        if auto_exposure_bunker_exit:
            if u < 0.38:
                exp = 0.55
            elif u < 0.72:
                k = (u - 0.38) / 0.34
                exp = 0.55 + (1.25 - 0.55) * math.sin(k * math.pi) - 0.85 * k
            else:
                k = (u - 0.72) / 0.28
                exp = -0.30 + (-0.12 - (-0.30)) * k
            scene.view_settings.exposure = exp
            if "glare" in comp_nodes:
                comp_nodes["glare"].threshold = max(0.35, 0.90 - 0.45 * math.exp(-((u - 0.46) / 0.16) ** 2))
        else:
            scene.view_settings.exposure = base_spec.get("exposure", 0.45)

        scene.frame_set(f + 1)
        scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)

    # Clear animation data on shared weapon rig before next clip
    if weapon_rig.animation_data:
        weapon_rig.animation_data_clear()

    for lobj in shot_lights:
        ldata = lobj.data
        bpy.data.objects.remove(lobj, do_unlink=True)
        bpy.data.lights.remove(ldata, do_unlink=True)

    elapsed = round(time.time() - t0, 2)
    print(f"[Project54] Completed Bodycam Video '{clip_name}' ({num_frames} frames) in {elapsed:.2f}s")
    return {
        "clip": clip_name,
        "frames": num_frames,
        "fps": 24,
        "resolution": f"{video_width}x{video_height}",
        "frames_dir": str(frames_dir),
        "render_seconds": elapsed,
    }


# ---------------------------------------------------------------------------
# 9. Main Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    t_start = time.time()
    args = parse_args()
    input_path = resolve_input_json(args.input)
    output_dir = Path(args.output_dir)
    exports_dir = output_dir / "exports"
    renders_dir = output_dir / "renders"
    scans_dir = output_dir / "pbr_scans"

    with input_path.open("r", encoding="utf-8") as fh:
        blockout = json.load(fh)

    reset_scene()
    detected_gpus = configure_cycles_dual_t4(args.samples, args.width, args.height)
    scan_library, hdri_library = ensure_polyhaven_scans(scans_dir, skip_downloads=args.skip_downloads)

    mat_cache: Dict[str, bpy.types.Material] = {}
    mesh_objects = build_hill_a1_greybox(blockout, mat_cache, scan_library)

    # Export clean 155-primitive UE5 greybox FIRST
    glb_path, fbx_path = export_ue5_greybox(mesh_objects, exports_dir)

    render_results: List[Dict[str, object]] = []
    video_results: List[Dict[str, object]] = []
    if not args.skip_render:
        vol_obj, weapon_rig = apply_photoreal_lookdev_detail(mesh_objects, mat_cache, scan_library)
        comp_nodes = setup_bodycam_compositor(distortion_strength=args.distortion)
        render_results = render_photoreal_lookdev_cameras(
            renders_dir, vol_obj, weapon_rig, comp_nodes, hdri_library
        )

        if args.video_frames_act1 > 0:
            video_results.append(
                render_bodycam_walk_sequence(
                    clip_name="act1_trench_bodycam",
                    base_spec=LOOKDEV_CAMERAS[0],
                    start_xyz=(10.50, 41.00, 2.67),
                    end_xyz=(17.20, 41.00, 2.67),
                    target_xyz=(24.50, 41.00, 3.20),
                    num_frames=args.video_frames_act1,
                    frames_dir=output_dir / "video_frames" / "act1_trench_bodycam",
                    vol_obj=vol_obj,
                    weapon_rig=weapon_rig,
                    comp_nodes=comp_nodes,
                    hdri_library=hdri_library,
                    video_width=args.video_width,
                    video_height=args.video_height,
                    video_samples=args.video_samples,
                    auto_exposure_bunker_exit=False,
                )
            )
        if args.video_frames_act4 > 0:
            video_results.append(
                render_bodycam_walk_sequence(
                    clip_name="act4_bunker_to_dawn_bodycam",
                    base_spec=LOOKDEV_CAMERAS[3],
                    start_xyz=(111.40, 43.00, 12.15),
                    end_xyz=(116.80, 43.00, 12.85),
                    target_xyz=(131.00, 43.00, 14.60),
                    num_frames=args.video_frames_act4,
                    frames_dir=output_dir / "video_frames" / "act4_bunker_to_dawn_bodycam",
                    vol_obj=vol_obj,
                    weapon_rig=weapon_rig,
                    comp_nodes=comp_nodes,
                    hdri_library=hdri_library,
                    video_width=args.video_width,
                    video_height=args.video_height,
                    video_samples=args.video_samples,
                    auto_exposure_bunker_exit=True,
                )
            )

    manifest = {
        "project": "Project: 54 — Hill A1 (Eliane 2, 1954) Photoreal Bodycam v3 (Poly Haven CC0 + Cycles)",
        "pipeline_mode": "photoreal_bodycam_lookdev_v3_polyhaven_cycles",
        "blender_version": bpy.app.version_string,
        "input_json": str(input_path),
        "primitives_built": len(mesh_objects),
        "polyhaven_pbr_sets": sorted(scan_library.keys()),
        "polyhaven_hdris": sorted(hdri_library.keys()),
        "cuda_gpus_detected": detected_gpus,
        "compositor_distortion_strength": args.distortion,
        "exports": {"glb": str(glb_path), "fbx": str(fbx_path)},
        "renders": render_results,
        "videos": video_results,
        "total_elapsed_seconds": round(time.time() - t_start, 2),
    }

    manifest_path = output_dir / "hill_a1_pipeline_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    print(f"[Project54] DONE in {manifest['total_elapsed_seconds']:.2f}s | Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
