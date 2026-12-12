#!/usr/bin/env python3
"""
Project: 54 — Hanoi Dec 19-20, 1946 Colonial Street & Shophouse Wall-Breach CQB
Photorealistic Bodycam v3 Cloud GPU Pipeline
===================================================================================
Owner  : photoreal-tech-artist (MythForge Interactive — 100% Original IP)
Host   : Kaggle Cloud GPU (NVIDIA T4 x2, 30 hrs/week free — 0 MB local laptop load!)
Engine : Blender 4.2.3+ LTS Headless Cycles CUDA + Poly Haven CC0 2K Photogrammetry Scans

Usage on Kaggle Cloud GPU:
  blender -b --factory-startup -P generate_hanoi_1946_photoreal.py -- \
      --input /kaggle/working/hanoi-1946-blockout.json \
      --output-dir /kaggle/working \
      --samples 72 --width 1920 --height 1080 --viewmodel auto

Pipeline Stages:
  1. Parses design/levels/hanoi-1946-blockout.json (136 primitives + 10 lighting zones
     + verified 142 cm AGL lookdev_cameras).
  2. Downloads verified 100% Free CC0 Poly Haven 2K photogrammetry PBR scans
     (brick_wall_04, brown_planks_04, hessian_230, brown_mud_02) + 32-bit EXR sky HDRIs
     (dikhololo_night_2k.exr & fouriesburg_mountain_cloudy_2k.exr).
  3. Exports clean UE5-ready exports/hanoi_1946_greybox.glb & hanoi_1946_greybox.fbx FIRST
     (strictly the 136 canonical primitives — zero stray look-dev props).
  4. Upgrades the scene into HANOI 1946 PHOTOREALISTIC BODYCAM MODE:
       - Wet French colonial cobblestone street w/ mirror rainwater puddles reflecting
         overcast Dec 20 dawn HDRI & 2200K burning street barricade embers
       - Weathered Hanoi mustard-ochre plaster peeling over damp red clay brick
       - Real 3D beveled burlap sandbags & colonial mahogany furniture street barricades
         (strictly <= 112 cm cover height preserving +20..32 cm Bodycam sightline clearance)
       - True 3D colonial weathered-green louvered shutters (hollow frames + 14 angled louver
         slats admitting razor-sharp volumetric EV +4.0 dawn shafts into EV -2.0 NH1!)
       - Jagged breached-brick rubble opening around NH_Breach_1F_01 w/ fractured brick teeth,
         peeled plaster shards & floor rubble pile lit from NH2
       - Burning 2200K ember piles w/ charred beams & glowing coal beds
       - Detailed 1946 French CEFEO M8 Greyhound 6x6 armored car downrange
       - Detailed 1st-person foreground Mosin-Nagant M44 carbine & Sten Mk II SMG viewmodels
       - Blender 4.2 Compositor 1954 Raw Lens (16mm Fisheye, Radial CA, Fog Glow, Subtle Grain)
  5. Renders 2 photorealistic 1920x1080 16mm Bodycam frames (exact 142 cm AGL):
       - renders/hanoi_cam01_street_barricade.png  (CAM_LD_01_BoulevardBarricade)
       - renders/hanoi_cam02_shutter_breach.png    (CAM_LD_02_ShophouseBreachLouver)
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
# 0. Verified 100% Free CC0 Poly Haven 2K Photogrammetry Scans & EXR HDRIs
# ---------------------------------------------------------------------------
POLYHAVEN_TEXTURES: Dict[str, Dict[str, str]] = {
    "brick_wall_04": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brick_wall_04/brick_wall_04_disp_2k.jpg",
    },
    "brown_planks_04": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_planks_04/brown_planks_04_disp_2k.jpg",
    },
    "hessian_230": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/hessian_230/hessian_230_disp_2k.jpg",
    },
    "brown_mud_02": {
        "diff": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_diff_2k.jpg",
        "nor_gl": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_nor_gl_2k.jpg",
        "rough": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_rough_2k.jpg",
        "disp": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/brown_mud_02/brown_mud_02_disp_2k.jpg",
    },
}

POLYHAVEN_HDRIS: Dict[str, str] = {
    "night": "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/dikhololo_night_2k.exr",
    "dawn": "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/fouriesburg_mountain_cloudy_2k.exr",
}


# ---------------------------------------------------------------------------
# 1. Two Hero 16mm Wide-Angle Bodycam Look-Dev Shot Presets (142 cm AGL!)
#    Coordinates are dynamically synced from hanoi-1946-blockout.json lookdev_cameras!
# ---------------------------------------------------------------------------
HANOI_SHOT_PRESETS: List[Dict[str, object]] = [
    {
        "output_name": "hanoi_cam01_street_barricade",
        "blockout_cam_id": "CAM_LD_01_BoulevardBarricade",
        "title": "Hanoi 1946: Rain-Slicked Colonial Boulevard Barricade, 2200K Embers & M8 Greyhound (142cm AGL)",
        "default_location_m": (11.80, 25.80, 1.42),
        "default_target_m": (58.80, 27.80, 1.30),
        "default_viewmodel": "mosin",
        "roll_deg": -1.2,
        "focal_mm": 16.0,
        "dof_distance_m": 12.0,
        "dof_fstop": 3.6,
        "hdri_key": "dawn",
        "hdri_rot_deg": 18.0,
        "world_color": (0.36, 0.43, 0.50, 1.0),
        "world_strength": 1.35,
        "exposure": -0.18,
        "mist_density": 0.011,
        "mist_color": (0.64, 0.68, 0.72, 1.0),
        "mist_base_z": 0.0,
        "glare_threshold": 0.88,
        "lights": [
            # Cold overcast Dec 20 dawn sky sun grazing wet ochre colonial facades
            {"type": "SUN", "name": "L_HN_DawnOvercastSun", "loc": (40.0, 29.0, 22.0),
             "rot_euler": (math.radians(56.0), math.radians(-14.0), math.radians(122.0)),
             "color": (0.82, 0.90, 1.00), "energy": 3.2, "angle_deg": 18.0},
            # Burning 2200K street barricade #1 ember glow reflecting on wet cobble puddles!
            {"type": "POINT", "name": "L_HN_EmberBarricadeW1", "loc": (16.20, 28.60, 0.78),
             "color": (1.00, 0.42, 0.10), "energy": 14500.0, "radius": 0.35},
            # Mid-street tram barricade #2 smoldering timber ember pile
            {"type": "POINT", "name": "L_HN_EmberBarricadeMid2", "loc": (37.20, 31.20, 0.82),
             "color": (1.00, 0.40, 0.09), "energy": 24000.0, "radius": 0.48},
            # Subtle cool sky bounce over foreground barricade #1 so weapon & sandbags read crisply
            {"type": "AREA", "name": "L_HN_SkyBoulevardFill", "loc": (13.80, 27.50, 7.20),
             "rot_euler": (0.0, 0.0, 0.0),
             "color": (0.66, 0.78, 0.94), "energy": 4200.0, "size": 6.5},
            # Warm distant muzzle/ember glint near East armored car silhouette
            {"type": "POINT", "name": "L_HN_EastArmoredRim", "loc": (56.50, 29.80, 2.40),
             "color": (1.00, 0.56, 0.22), "energy": 18000.0, "radius": 0.80},
        ],
    },
    {
        "output_name": "hanoi_cam02_shutter_breach",
        "blockout_cam_id": "CAM_LD_02_ShophouseBreachLouver",
        "title": "Hanoi 1946: Pitch-Dark NH1 Shophouse (EV -2.0) — Louver Dawn Shafts & Jagged NH_Breach_1F_01 (142cm AGL)",
        "default_location_m": (13.00, 44.80, 1.62),
        "default_target_m": (20.40, 41.20, 1.40),
        "default_viewmodel": "sten",
        "roll_deg": 1.3,
        "focal_mm": 16.0,
        "dof_distance_m": 6.2,
        "dof_fstop": 3.0,
        "hdri_key": "dawn",
        "hdri_rot_deg": -15.0,
        "world_color": (0.42, 0.50, 0.58, 1.0),
        "world_strength": 1.45,
        "exposure": 0.55,
        "mist_density": 0.028,
        "mist_color": (0.72, 0.70, 0.65, 1.0),
        "mist_base_z": 0.20,
        "glare_threshold": 0.78,
        "lights": [
            # Intense EV +4.0 dawn portal blasting straight through NH1_Win1F_ShutterL/R louvers!
            {"type": "SPOT", "name": "L_HN_LouverDawnShaftMain", "loc": (17.55, 34.80, 2.75),
             "target": (17.75, 42.60, 1.05),
             "color": (0.85, 0.93, 1.00), "energy": 95000.0, "radius": 0.22,
             "spot_size_deg": 44.0, "spot_blend": 0.25},
            # Secondary exterior street bounce right outside the louvered window opening
            {"type": "AREA", "name": "L_HN_LouverDawnBounce", "loc": (17.60, 36.85, 2.05),
             "rot_euler": (math.radians(-82.0), 0.0, 0.0),
             "color": (0.82, 0.90, 1.00), "energy": 3200.0, "size": 2.0},
            # Warm 2200K oil-lamp spill inside NH2 backlighting the jagged brick breach NH_Breach_1F_01!
            {"type": "POINT", "name": "L_HN_BreachNH2Backglow", "loc": (23.45, 44.10, 1.55),
             "color": (1.00, 0.48, 0.16), "energy": 2800.0, "radius": 0.28},
            # Faint cool street fill sneaking through NH2 doorway behind the breach hole
            {"type": "POINT", "name": "L_HN_BreachNH2CoolFill", "loc": (24.80, 41.20, 2.10),
             "color": (0.64, 0.78, 0.96), "energy": 1600.0, "radius": 0.65},
            # Subtle blackout oil-lamp grazing foreground Sten Mk II receiver & dark plaster texture
            {"type": "POINT", "name": "L_HN_NH1_InteriorOilLamp", "loc": (14.40, 46.70, 1.45),
             "color": (1.00, 0.52, 0.18), "energy": 145.0, "radius": 0.12},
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
        description="Project: 54 Hanoi 1946 Colonial Street & Shophouse Photoreal Bodycam Cloud GPU Pipeline"
    )
    parser.add_argument("--input", type=str, default="", help="Path to hanoi-1946-blockout.json.")
    parser.add_argument("--output-dir", type=str, default="/kaggle/working", help="Base output directory.")
    parser.add_argument("--samples", type=int, default=72, help="Cycles samples per 1080p hero still.")
    parser.add_argument("--width", type=int, default=1920, help="Hero still width in pixels.")
    parser.add_argument("--height", type=int, default=1080, help="Hero still height in pixels.")
    parser.add_argument("--distortion", type=float, default=0.65, help="Bodycam lens distortion [0..1].")
    parser.add_argument(
        "--viewmodel",
        choices=("auto", "mosin", "sten"),
        default="auto",
        help="Foreground 1P viewmodel: auto (Mosin cam01 / Sten cam02), mosin, or sten.",
    )
    parser.add_argument("--skip-render", action="store_true", help="Only export UE5 greybox (.glb/.fbx).")
    parser.add_argument("--skip-downloads", action="store_true", help="Skip Poly Haven downloads (offline test).")
    return parser.parse_args(argv)


def resolve_input_json(explicit_path: str) -> Path:
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    script_dir = Path(__file__).resolve().parent
    candidates.extend([
        Path("/kaggle/working/hanoi-1946-blockout.json"),
        Path("/kaggle/working/mythforge-interactive/design/levels/hanoi-1946-blockout.json"),
        script_dir.parent.parent / "design" / "levels" / "hanoi-1946-blockout.json",
        Path("design/levels/hanoi-1946-blockout.json"),
    ])
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(f"[Project54][Hanoi1946] Could not find hanoi-1946-blockout.json in {candidates}")


def _download_file(url: str, dest: Path) -> Optional[Path]:
    if dest.is_file() and dest.stat().st_size > 1024:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Project54-MythForge-Hanoi1946/3.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())
        return dest
    except Exception as exc:
        print(f"[Project54][Hanoi1946][WARN] Download skipped for {dest.name}: {exc}")
        return None


def ensure_polyhaven_scans(
    cache_dir: Path,
    skip_downloads: bool = False,
) -> Tuple[Dict[str, Dict[str, Path]], Dict[str, Path]]:
    """Download & cache verified Poly Haven CC0 2K photogrammetry scans & EXR HDRIs."""
    tex_paths: Dict[str, Dict[str, Path]] = {}
    hdri_paths: Dict[str, Path] = {}
    if skip_downloads:
        return tex_paths, hdri_paths

    t0 = time.time()
    print(f"[Project54][Hanoi1946] Syncing Poly Haven CC0 2K scans -> {cache_dir}")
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
        f"[Project54][Hanoi1946] Poly Haven CC0 scans ready in {time.time() - t0:.1f}s "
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
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.4
    scene.cycles.volume_max_steps = 96
    scene.cycles.sample_clamp_direct = 20.0
    scene.cycles.sample_clamp_indirect = 9.0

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
        print(f"[Project54][Hanoi1946][WARN] CUDA probe failed ({exc}); using CPU fallback.")

    if detected_gpus:
        scene.cycles.device = "GPU"
        print(f"[Project54][Hanoi1946] Cycles CUDA GPU enabled across {len(detected_gpus)} device(s): {detected_gpus}")
    else:
        scene.cycles.device = "CPU"
        print("[Project54][Hanoi1946][INFO] No CUDA GPU detected; rendering on CPU fallback.")
    return detected_gpus


# ---------------------------------------------------------------------------
# 4. Blender 4.2 Safe Shader Utilities & Hanoi 1946 Photogrammetry Shaders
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


def _add_ao_multiply(nt, base_color_out, distance: float = 0.65, strength: float = 0.72):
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


def _build_scanned_pbr_material(
    mat_name: str,
    scan_maps: Dict[str, Path],
    uv_scale: float = 0.55,
    tint_rgba: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    rough_mult: float = 0.85,
    normal_strength: float = 1.15,
    disp_scale: float = 0.035,
    wet_puddles: bool = False,
    wet_coat: float = 0.25,
    metallic: float = 0.0,
    use_box_world: bool = True,
) -> bpy.types.Material:
    """Build true photogrammetry-scanned Cycles Principled BSDF with optional rain mirror puddles."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH" if disp_scale > 0.001 else "BUMP")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), metallic)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.56)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    if use_box_world:
        nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    else:
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])
    vec_out = mapping.outputs["Vector"]

    col_socket = None
    if "diff" in scan_maps:
        diff_node = _load_image_node(nt, scan_maps["diff"], True, vec_out, use_box=use_box_world)
        _, tf, ta, tb, tinted = _new_mix_rgba(nt, blend_type="MULTIPLY")
        tf.default_value = 1.0
        nt.links.new(diff_node.outputs["Color"], ta)
        tb.default_value = tint_rgba
        col_socket = tinted

    rough_socket = None
    if "rough" in scan_maps:
        r_node = _load_image_node(nt, scan_maps["rough"], False, vec_out, use_box=use_box_world)
        r_mul = nt.nodes.new("ShaderNodeMath")
        r_mul.operation = "MULTIPLY"
        r_mul.use_clamp = True
        r_mul.inputs[1].default_value = rough_mult
        nt.links.new(r_node.outputs["Color"], r_mul.inputs[0])
        rough_socket = r_mul.outputs["Value"]

    normal_socket = None
    if "nor_gl" in scan_maps:
        n_node = _load_image_node(nt, scan_maps["nor_gl"], False, vec_out, use_box=use_box_world)
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_node.outputs["Color"], n_map.inputs["Color"])
        normal_socket = n_map.outputs["Normal"]

    disp_height_socket = None
    if "disp" in scan_maps:
        d_node = _load_image_node(nt, scan_maps["disp"], False, vec_out, use_box=use_box_world)
        disp_height_socket = d_node.outputs["Color"]

    if wet_puddles:
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
        up_mask = nt.nodes.new("ShaderNodeMapRange")
        up_mask.clamp = True
        up_mask.interpolation_type = "SMOOTHSTEP"
        up_mask.inputs["From Min"].default_value = 0.80
        up_mask.inputs["From Max"].default_value = 0.94
        nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.inputs["Scale"].default_value = 0.42
        n_macro.inputs["Detail"].default_value = 6.0
        n_macro.inputs["Roughness"].default_value = 0.58
        nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

        puddle_raw = nt.nodes.new("ShaderNodeMapRange")
        puddle_raw.clamp = True
        puddle_raw.interpolation_type = "SMOOTHSTEP"
        puddle_raw.inputs["From Min"].default_value = 0.52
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
            pb.default_value = (0.34, 0.36, 0.40, 1.0)
            col_socket = pcol

        if rough_socket is not None:
            _, rf, ra, rb, rout = _new_mix_float(nt)
            nt.links.new(puddle_mask.outputs["Value"], rf)
            nt.links.new(rough_socket, ra)
            rb.default_value = 0.020  # Razor-sharp wet street puddle reflections!
            rough_socket = rout

        if "Coat Weight" in bsdf.inputs:
            _, cf, ca, cb, cout = _new_mix_float(nt)
            nt.links.new(puddle_mask.outputs["Value"], cf)
            ca.default_value = wet_coat
            cb.default_value = 1.0
            nt.links.new(cout, bsdf.inputs["Coat Weight"])
        _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.025)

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
        _set_bsdf_input(bsdf, ("Roughness",), 0.52)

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


def _build_wet_cobblestone_material(
    mat_name: str,
    scan_maps: Dict[str, Path],
) -> bpy.types.Material:
    """Build rain-slicked 1946 Hanoi French colonial granite cobblestones w/ mirror puddles."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.62)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.045
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 0.42
    brick.inputs["Row Height"].default_value = 0.22
    brick.inputs["Color1"].default_value = (0.095, 0.102, 0.112, 1.0)
    brick.inputs["Color2"].default_value = (0.055, 0.058, 0.064, 1.0)
    brick.inputs["Mortar"].default_value = (0.025, 0.024, 0.022, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    # Blend wet grime from brown_mud_02 if downloaded
    col_sock = brick.outputs["Color"]
    if "diff" in scan_maps:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.45, 0.45, 0.45)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        mud_d = _load_image_node(nt, scan_maps["diff"], True, mp.outputs["Vector"], use_box=True)
        _, mf, ma, mb, col_sock = _new_mix_rgba(nt, blend_type="MULTIPLY")
        mf.default_value = 0.58
        nt.links.new(brick.outputs["Color"], ma)
        nt.links.new(mud_d.outputs["Color"], mb)

    # Standing rainwater puddles across wet boulevard cobbles (reflects dawn sky + 2200K embers!)
    n_puddle = nt.nodes.new("ShaderNodeTexNoise")
    n_puddle.inputs["Scale"].default_value = 0.34
    n_puddle.inputs["Detail"].default_value = 6.0
    n_puddle.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_puddle.inputs["Vector"])

    puddle_mask = nt.nodes.new("ShaderNodeMapRange")
    puddle_mask.clamp = True
    puddle_mask.interpolation_type = "SMOOTHSTEP"
    puddle_mask.inputs["From Min"].default_value = 0.54
    puddle_mask.inputs["From Max"].default_value = 0.39
    puddle_mask.inputs["To Min"].default_value = 0.0
    puddle_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(n_puddle.outputs["Fac"], puddle_mask.inputs["Value"])

    # Darken submerged puddles & drop roughness to 0.018 mirror water
    _, pf, pa, pb, pcol = _new_mix_rgba(nt, blend_type="MULTIPLY")
    nt.links.new(puddle_mask.outputs["Result"], pf)
    nt.links.new(col_sock, pa)
    pb.default_value = (0.42, 0.45, 0.50, 1.0)

    ao_col = _add_ao_multiply(nt, pcol, distance=0.55, strength=0.68)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    _, rf, ra, rb, rout = _new_mix_float(nt)
    nt.links.new(puddle_mask.outputs["Result"], rf)
    ra.default_value = 0.28  # Wet granite cobble outside puddles
    rb.default_value = 0.018  # Mirror rainwater puddle
    nt.links.new(rout, bsdf.inputs["Roughness"])

    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.92)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.03)

    # Cobble bump flattened cleanly inside standing water puddles
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])

    flat_mix = nt.nodes.new("ShaderNodeMix")
    flat_mix.data_type = "VECTOR"
    flat_mix.clamp_factor = True
    nt.links.new(puddle_mask.outputs["Result"], flat_mix.inputs[0])
    nt.links.new(bump.outputs["Normal"], flat_mix.inputs[4])
    nt.links.new(geom.outputs["Normal"], flat_mix.inputs[5])
    nt.links.new(flat_mix.outputs[1], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_colonial_plaster_brick_material(
    mat_name: str,
    brick_maps: Dict[str, Path],
    is_interior_party: bool = False,
) -> bpy.types.Material:
    """Weathered Hanoi 1946 mustard-ochre colonial plaster peeling over damp red brick."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.50)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.58, 0.58, 0.58)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    # Peeling plaster vs exposed brick mask (more exposed brick on interior 14cm party walls)
    peel_noise = nt.nodes.new("ShaderNodeTexNoise")
    peel_noise.inputs["Scale"].default_value = 0.55 if is_interior_party else 0.32
    peel_noise.inputs["Detail"].default_value = 7.0
    peel_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], peel_noise.inputs["Vector"])

    peel_mask = nt.nodes.new("ShaderNodeMapRange")
    peel_mask.clamp = True
    peel_mask.interpolation_type = "SMOOTHSTEP"
    peel_mask.inputs["From Min"].default_value = 0.44 if is_interior_party else 0.52
    peel_mask.inputs["From Max"].default_value = 0.60 if is_interior_party else 0.68
    nt.links.new(peel_noise.outputs["Fac"], peel_mask.inputs["Value"])

    # Classic Hanoi colonial ochre plaster color w/ water-seepage blotches
    plaster_tint = (0.36, 0.28, 0.16, 1.0) if not is_interior_party else (0.30, 0.25, 0.17, 1.0)
    if "diff" in brick_maps:
        b_diff = _load_image_node(nt, brick_maps["diff"], True, mp.outputs["Vector"], use_box=True)
        _, pf, pa, pb, plaster_col = _new_mix_rgba(nt, blend_type="MIX")
        pf.default_value = 0.78
        nt.links.new(b_diff.outputs["Color"], pa)
        pb.default_value = plaster_tint

        _, mf, ma, mb, final_col = _new_mix_rgba(nt, blend_type="MIX")
        nt.links.new(peel_mask.outputs["Result"], mf)
        nt.links.new(plaster_col, ma)
        nt.links.new(b_diff.outputs["Color"], mb)
    else:
        _, mf, ma, mb, final_col = _new_mix_rgba(nt, blend_type="MIX")
        nt.links.new(peel_mask.outputs["Result"], mf)
        ma.default_value = plaster_tint
        mb.default_value = (0.28, 0.11, 0.08, 1.0)

    ao_col = _add_ao_multiply(nt, final_col, distance=0.75, strength=0.78)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    if "rough" in brick_maps:
        r_node = _load_image_node(nt, brick_maps["rough"], False, mp.outputs["Vector"], use_box=True)
        r_mul = nt.nodes.new("ShaderNodeMath")
        r_mul.operation = "MULTIPLY"
        r_mul.use_clamp = True
        r_mul.inputs[1].default_value = 0.80 if not is_interior_party else 0.90
        nt.links.new(r_node.outputs["Color"], r_mul.inputs[0])
        nt.links.new(r_mul.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        _set_bsdf_input(bsdf, ("Roughness",), 0.78)

    if "nor_gl" in brick_maps:
        n_node = _load_image_node(nt, brick_maps["nor_gl"], False, mp.outputs["Vector"], use_box=True)
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = 1.25 if is_interior_party else 0.95
        nt.links.new(n_node.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.24 if not is_interior_party else 0.06)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if "disp" in brick_maps:
        d_node = _load_image_node(nt, brick_maps["disp"], False, mp.outputs["Vector"], use_box=True)
        disp = nt.nodes.new("ShaderNodeDisplacement")
        disp.inputs["Midlevel"].default_value = 0.5
        disp.inputs["Scale"].default_value = 0.025
        nt.links.new(d_node.outputs["Color"], disp.inputs["Height"])
        nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def _build_colonial_tile_material(mat_name: str, mud_maps: Dict[str, Path]) -> bpy.types.Material:
    """1946 Hanoi tube-house patterned colonial cement/terracotta floor tile dusted w/ plaster."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 3.6
    chk.inputs["Color1"].default_value = (0.24, 0.20, 0.16, 1.0)
    chk.inputs["Color2"].default_value = (0.12, 0.11, 0.095, 1.0)
    nt.links.new(geom.outputs["Position"], chk.inputs["Vector"])

    col_sock = chk.outputs["Color"]
    if "diff" in mud_maps:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.55, 0.55, 0.55)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        dust_d = _load_image_node(nt, mud_maps["diff"], True, mp.outputs["Vector"], use_box=True)
        _, df, da, db, col_sock = _new_mix_rgba(nt, blend_type="MIX")
        df.default_value = 0.34
        nt.links.new(chk.outputs["Color"], da)
        nt.links.new(dust_d.outputs["Color"], db)

    ao_col = _add_ao_multiply(nt, col_sock, distance=0.55, strength=0.72)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])
    _set_bsdf_input(bsdf, ("Roughness",), 0.56)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.14)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_or_create_hanoi_material(
    material_tag: str,
    role: str,
    cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
) -> bpy.types.Material:
    key = f"{material_tag}__ROOF" if role == "roof_colonial_tile" else material_tag
    mat_name = f"M_HN46_{key}"
    if mat_name in cache:
        return cache[mat_name]

    if material_tag == "Cobble_Wet":
        mat = _build_wet_cobblestone_material(mat_name, scan_library.get("brown_mud_02", {}))
    elif material_tag == "Colonial_Plaster_Brick_1946":
        mat = _build_colonial_plaster_brick_material(mat_name, scan_library.get("brick_wall_04", {}), is_interior_party=True)
    elif material_tag == "Brick_Masonry" and role == "roof_colonial_tile":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brick_wall_04", {}),
            uv_scale=0.70,
            tint_rgba=(0.48, 0.22, 0.14, 1.0),  # Rain-darkened colonial terracotta roof tiles
            rough_mult=0.76,
            normal_strength=1.25,
            disp_scale=0.025,
            wet_coat=0.35,
        )
    elif material_tag == "Brick_Masonry":
        mat = _build_colonial_plaster_brick_material(mat_name, scan_library.get("brick_wall_04", {}), is_interior_party=False)
    elif material_tag == "Colonial_Stone":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brick_wall_04", {}),
            uv_scale=0.52,
            tint_rgba=(0.36, 0.36, 0.34, 1.0),  # Damp colonial limestone curb & balcony
            rough_mult=0.64,
            normal_strength=0.95,
            disp_scale=0.015,
            wet_puddles=True,
            wet_coat=0.55,
        )
    elif material_tag == "Colonial_Tile":
        mat = _build_colonial_tile_material(mat_name, scan_library.get("brown_mud_02", {}))
    elif material_tag == "Barricade_Timber_Furniture":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_planks_04", {}),
            uv_scale=0.95,
            tint_rgba=(0.34, 0.18, 0.10, 1.0),  # Wet colonial mahogany furniture & carts
            rough_mult=0.58,
            normal_strength=1.10,
            disp_scale=0.015,
            wet_coat=0.40,
        )
    elif material_tag == "Sandbag_Wet":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("hessian_230", {}),
            uv_scale=1.65,
            tint_rgba=(0.58, 0.50, 0.38, 1.0),  # Rain-dampened burlap sandbags
            rough_mult=0.95,
            normal_strength=1.20,
            disp_scale=0.014,
            wet_coat=0.12,
        )
    elif material_tag == "Wood_Thin":
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_planks_04", {}),
            uv_scale=1.25,
            tint_rgba=(0.11, 0.24, 0.16, 1.0),  # Iconic weathered Hanoi colonial green shutters!
            rough_mult=0.72,
            normal_strength=0.95,
            disp_scale=0.008,
            wet_coat=0.22,
        )
    elif material_tag in ("Wood_Timber", "Wood_Medium"):
        tint = (0.48, 0.36, 0.26, 1.0) if material_tag == "Wood_Timber" else (0.14, 0.10, 0.08, 1.0)
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_planks_04", {}),
            uv_scale=0.68,
            tint_rgba=tint,
            rough_mult=0.75,
            normal_strength=1.15,
            disp_scale=0.018,
            wet_coat=0.25,
        )
    elif material_tag == "Light_Tank_Armor_M24":
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            _set_bsdf_input(bsdf, ("Base Color",), (0.14, 0.165, 0.115, 1.0))  # Wet French CEFEO olive RHA
            _set_bsdf_input(bsdf, ("Metallic",), 0.42)
            _set_bsdf_input(bsdf, ("Roughness",), 0.34)
            _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.50)
            _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.10)
    else:
        mat = _build_scanned_pbr_material(
            mat_name,
            scan_library.get("brown_mud_02", {}),
            uv_scale=0.55,
            tint_rgba=(0.55, 0.45, 0.38, 1.0),
        )

    cache[mat_name] = mat
    return mat


# ---------------------------------------------------------------------------
# 5. Build Clean 136-Primitive Hanoi 1946 Greybox & Export UE5 (.GLB + .FBX)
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


def build_hanoi_1946_greybox(
    blockout: dict,
    mat_cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
) -> List[bpy.types.Object]:
    scene = bpy.context.scene
    root_col = bpy.data.collections.new("Hanoi1946_Greybox")
    scene.collection.children.link(root_col)

    sector_cols: Dict[str, bpy.types.Collection] = {}
    created_meshes: List[bpy.types.Object] = []

    for prim in blockout.get("primitives", []):
        prim_id = prim["id"]
        role = prim.get("role", "greybox")
        mat_tag = prim.get("material_tag", "Brick_Masonry")
        sector = prim.get("sector", "boulevard")

        if sector not in sector_cols:
            scol = bpy.data.collections.new(f"Sector_{sector}")
            root_col.children.link(scol)
            sector_cols[sector] = scol

        px, py, pz = (float(v) / 100.0 for v in prim["pos"])
        sx, sy, sz = (float(v) / 100.0 for v in prim["size"])
        rot_z_rad = math.radians(float(prim.get("rot_z", 0.0)))

        bm = bmesh.new()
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

        obj = bpy.data.objects.new(name=prim_id, object_data=mesh)
        obj.location = (px, py, pz)
        obj.rotation_euler = (0.0, 0.0, rot_z_rad)
        obj["p54_id"] = prim_id
        obj["p54_role"] = role
        obj["p54_material_tag"] = mat_tag
        obj["p54_sector"] = sector
        obj["p54_size_m"] = [sx, sy, sz]
        obj["p54_rot_z_deg"] = float(prim.get("rot_z", 0.0))

        mat = get_or_create_hanoi_material(mat_tag, role, mat_cache, scan_library)
        obj.data.materials.append(mat)
        sector_cols[sector].objects.link(obj)
        created_meshes.append(obj)

    print(f"[Project54][Hanoi1946] Built {len(created_meshes)} Hanoi 1946 primitives with scanned 2K PBR materials.")
    return created_meshes


def export_ue5_greybox(mesh_objects: List[bpy.types.Object], exports_dir: Path) -> Tuple[Path, Path]:
    exports_dir.mkdir(parents=True, exist_ok=True)
    glb_path = exports_dir / "hanoi_1946_greybox.glb"
    fbx_path = exports_dir / "hanoi_1946_greybox.fbx"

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
    print(
        f"[Project54][Hanoi1946] Exported UE5 GLB ({glb_path.stat().st_size / 1024:.1f} KB) "
        f"& FBX ({fbx_path.stat().st_size / 1024:.1f} KB)"
    )
    return glb_path, fbx_path


# ---------------------------------------------------------------------------
# 6. Hanoi 1946 Photoreal Hero Props:
#    - Real 3D Beveled Sandbag Pillows & Mahogany Timber Furniture Barricades
#    - Real 3D Hollow Colonial Louvered Shutters (14 Angled Slats Admitting Dawn Shafts!)
#    - Jagged Breached-Brick Rubble Edges & Fallen Masonry Around NH_Breach_1F_01
#    - Burning 2200K Ember Glow Piles & 1946 French M8 Greyhound Armored Car Detail
#    - Detailed 1st-Person Foreground Mosin-Nagant M44 & Sten Mk II SMG Viewmodels!
# ---------------------------------------------------------------------------
def _create_master_sandbag_mesh(mat_sandbag: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=4, use_grid_fill=True)
    for v in bm.verts:
        nx, ny = v.co.x * 2.0, v.co.y * 2.0
        bulge = 1.0 - 0.22 * (nx * nx) - 0.16 * (ny * ny)
        pinch_z = 0.55 + 0.45 * max(0.0, 1.0 - nx * nx * 0.72)
        sag_z = -0.022 * (nx * nx)
        v.co.x *= 0.56
        v.co.y *= 0.28 * (0.90 + 0.16 * bulge)
        v.co.z = v.co.z * 0.165 * pinch_z + sag_z
    bm.normal_update()
    _apply_box_uvs(bm)
    mesh = bpy.data.meshes.new("SM_Hanoi_SandbagPillow")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat_sandbag)
    return mesh


def _build_louvered_shutter_mesh(
    name: str,
    width_m: float,
    thickness_m: float,
    height_m: float,
    mat_shutter: bpy.types.Material,
    slat_count: int = 14,
) -> bpy.types.Mesh:
    """Build real hollow colonial louvered wooden shutter w/ angled slats so light beams pass through!"""
    bm = bmesh.new()
    stile_w = min(0.065, width_m * 0.12)
    rail_h = 0.075
    frame_d = max(0.045, thickness_m)

    def add_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, rot_x: float = 0.0) -> None:
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        rot_m = Matrix.Rotation(rot_x, 3, "X")
        for v in verts:
            p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
            p = rot_m @ p
            v.co = Vector((p.x + cx, p.y + cy, p.z + cz))

    # Left & Right outer stiles
    add_box(-width_m * 0.5 + stile_w * 0.5, 0.0, 0.0, stile_w, frame_d, height_m)
    add_box(+width_m * 0.5 - stile_w * 0.5, 0.0, 0.0, stile_w, frame_d, height_m)
    # Top, Center & Bottom rails
    inner_w = max(0.08, width_m - 2.0 * stile_w)
    add_box(0.0, 0.0, +height_m * 0.5 - rail_h * 0.5, inner_w, frame_d, rail_h)
    add_box(0.0, 0.0, 0.0, inner_w, frame_d, rail_h * 0.85)
    add_box(0.0, 0.0, -height_m * 0.5 + rail_h * 0.5, inner_w, frame_d, rail_h)

    # Angled wooden louver slats leaving crisp 1.8-2.6 cm light slots between blades!
    usable_h = max(0.20, height_m - 2.0 * rail_h)
    step_z = usable_h / float(slat_count + 1)
    for i in range(1, slat_count + 1):
        z_pos = -usable_h * 0.5 + i * step_z
        if abs(z_pos) < rail_h * 0.55:
            continue
        add_box(0.0, 0.0, z_pos, inner_w + 0.008, frame_d * 0.92, 0.012, rot_x=math.radians(32.0))

    bm.normal_update()
    _apply_box_uvs(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_shutter)
    return mesh


def _build_jagged_breach_opening_nh1(
    breach_obj: bpy.types.Object,
    mat_plaster_brick: bpy.types.Material,
    mat_raw_brick: bpy.types.Material,
    col: bpy.types.Collection,
    rng: random.Random,
) -> None:
    """
    Replace solid NH_Breach_1F_01 blockout visual with jagged breached-brick opening,
    exposed fractured clay brick teeth around the perimeter, and fallen floor rubble!
    (Called strictly AFTER clean UE5 .glb/.fbx export.)
    """
    bx, by, bz = breach_obj.location
    sx, sy, sz = (float(v) for v in breach_obj["p54_size_m"])
    floor_z = bz - sz * 0.5
    top_z = bz + sz * 0.5
    y_south = by - sy * 0.5
    y_north = by + sy * 0.5

    # Hide solid greybox filler slab during photoreal render so camera sees through into NH2!
    breach_obj.hide_render = True
    breach_obj.hide_viewport = True

    def spawn_chunk(
        name: str,
        loc: Tuple[float, float, float],
        size: Tuple[float, float, float],
        rot: Tuple[float, float, float],
        mat: bpy.types.Material,
        bevel_w: float = 0.012,
    ) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= size[0] * rng.uniform(0.88, 1.12)
            v.co.y *= size[1] * rng.uniform(0.88, 1.12)
            v.co.z *= size[2] * rng.uniform(0.88, 1.12)
        bm.normal_update()
        _apply_box_uvs(bm)
        m = bpy.data.meshes.new(f"SM_{name}")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        o.location = loc
        o.rotation_euler = rot
        o.data.materials.append(mat)
        bev = o.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.use_clamp_overlap = True
        col.objects.link(o)

    # Top jagged lintel remnant above irregular ~1.88m blast breach arch
    lintel_h = max(0.32, sz - 1.92)
    spawn_chunk(
        "Breach_NH1_TopRemnant",
        (bx, by, top_z - lintel_h * 0.5),
        (sx * 1.04, sy * 1.02, lintel_h),
        (0.0, 0.0, 0.0),
        mat_plaster_brick,
        bevel_w=0.018,
    )

    # Low jagged brick threshold lip at bottom of breach (ankle-height blown masonry stub)
    for k in range(5):
        fy = y_south + (k + 0.5) * (sy / 5.0)
        stub_h = rng.uniform(0.08, 0.22)
        spawn_chunk(
            f"Breach_NH1_FloorStub_{k}",
            (bx + rng.uniform(-0.02, 0.02), fy, floor_z + stub_h * 0.5),
            (sx * rng.uniform(1.0, 1.45), sy / 5.0 * rng.uniform(0.75, 1.15), stub_h),
            (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(-0.14, 0.14)),
            mat_raw_brick,
            bevel_w=0.010,
        )

    # Protruding jagged red-clay brick teeth along South & North edges of the 125cm breach!
    for side_idx, edge_y in enumerate((y_south, y_north)):
        inward_dir = 1.0 if side_idx == 0 else -1.0
        for row in range(16):
            z_row = floor_z + 0.16 + row * 0.115
            if z_row > top_z - lintel_h + 0.06:
                continue
            protrude = rng.uniform(0.06, 0.23) * (1.0 if row % 2 == 0 else 0.55)
            spawn_chunk(
                f"Breach_NH1_Tooth_{side_idx}_{row}",
                (bx + rng.uniform(-0.015, 0.015), edge_y + inward_dir * (protrude * 0.5 - 0.02), z_row),
                (sx * rng.uniform(0.95, 1.15), protrude + 0.08, rng.uniform(0.075, 0.11)),
                (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(-0.12, 0.12)),
                mat_raw_brick if row % 3 != 0 else mat_plaster_brick,
                bevel_w=0.008,
            )

    # Jagged upper arch teeth overhanging top of breach
    for j in range(9):
        ty = y_south + 0.12 + j * ((sy - 0.24) / 8.0)
        drop_h = rng.uniform(0.08, 0.24)
        spawn_chunk(
            f"Breach_NH1_ArchTooth_{j}",
            (bx + rng.uniform(-0.015, 0.015), ty, top_z - lintel_h - drop_h * 0.35),
            (sx * rng.uniform(0.95, 1.12), rng.uniform(0.11, 0.19), drop_h),
            (rng.uniform(-0.10, 0.10), rng.uniform(-0.08, 0.08), rng.uniform(-0.15, 0.15)),
            mat_raw_brick if j % 2 == 0 else mat_plaster_brick,
            bevel_w=0.008,
        )

    # Fallen broken brick chunks & plaster rubble mound spilled onto NH1 & NH2 tile floor!
    for r_idx in range(64):
        side_x = -1.0 if r_idx < 46 else 1.0  # Majority spilled inward toward camera in NH1
        dist_x = rng.uniform(0.10, 1.45) * (0.65 if r_idx < 28 else 1.0)
        rx = bx + side_x * dist_x
        ry = by + rng.uniform(-0.95, 0.95)
        r_h = rng.uniform(0.04, 0.13) * max(0.35, 1.0 - dist_x * 0.45)
        rz = floor_z + r_h * 0.48
        spawn_chunk(
            f"Breach_NH1_Rubble_{r_idx}",
            (rx, ry, rz),
            (rng.uniform(0.09, 0.24), rng.uniform(0.08, 0.21), r_h),
            (rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), rng.uniform(0.0, 6.28)),
            mat_raw_brick if r_idx % 3 != 0 else mat_plaster_brick,
            bevel_w=0.006,
        )


def _dress_burning_ember_pile(
    ember_obj: bpy.types.Object,
    mat_charred: bpy.types.Material,
    mat_ember_glow: bpy.types.Material,
    col: bpy.types.Collection,
    rng: random.Random,
) -> None:
    """Dress BAR_W1_EmberPile & BAR_Mid2_EmberPile w/ charred broken beams & 2200K coal glow."""
    ex, ey, ez = ember_obj.location
    sx, sy, sz = (float(v) for v in ember_obj["p54_size_m"])
    base_z = ez - sz * 0.5

    # Glowing coal core chunks peeking through broken charred timber
    for i in range(14):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.08, 0.16))
        for v in bm.verts:
            v.co.z *= 0.48
        bm.normal_update()
        m = bpy.data.meshes.new(f"SM_Coal_{ember_obj.name}_{i}")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"Coal_{ember_obj.name}_{i}", m)
        o.location = (
            ex + rng.uniform(-sx * 0.42, sx * 0.42),
            ey + rng.uniform(-sy * 0.42, sy * 0.42),
            base_z + rng.uniform(0.06, 0.24),
        )
        o.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0.0, 6.28))
        o.data.materials.append(mat_ember_glow)
        col.objects.link(o)

    # Criss-crossed charred wooden furniture beams resting over the glowing coals
    for j in range(10):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= rng.uniform(0.65, 1.35)
            v.co.y *= rng.uniform(0.07, 0.13)
            v.co.z *= rng.uniform(0.06, 0.11)
        bm.normal_update()
        _apply_box_uvs(bm)
        m = bpy.data.meshes.new(f"SM_CharBeam_{ember_obj.name}_{j}")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"CharBeam_{ember_obj.name}_{j}", m)
        o.location = (
            ex + rng.uniform(-sx * 0.35, sx * 0.35),
            ey + rng.uniform(-sy * 0.35, sy * 0.35),
            base_z + rng.uniform(0.18, 0.48),
        )
        o.rotation_euler = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0.0, 6.28))
        o.data.materials.append(mat_charred)
        col.objects.link(o)


def _dress_m8_greyhound_armored_car(
    hull_obj: bpy.types.Object,
    mat_armor: bpy.types.Material,
    mat_steel: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Add authentic 1946 French CEFEO M8 Greyhound 6x6 wheels, 37mm barrel & fender detail."""
    hx, hy, hz = hull_obj.location
    rot_z = hull_obj.rotation_euler.z
    cos_z, sin_z = math.cos(rot_z), math.sin(rot_z)

    def local_to_world(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        return (hx + lx * cos_z - ly * sin_z, hy + lx * sin_z + ly * cos_z, hz + lz)

    mat_rubber = bpy.data.materials.new("M_HN46_ArmoredTireRubber")
    mat_rubber.use_nodes = True
    bsdf_r = mat_rubber.node_tree.nodes.get("Principled BSDF")
    if bsdf_r is not None:
        _set_bsdf_input(bsdf_r, ("Base Color",), (0.032, 0.034, 0.036, 1.0))
        _set_bsdf_input(bsdf_r, ("Roughness",), 0.44)
        _set_bsdf_input(bsdf_r, ("Coat Weight", "Clearcoat"), 0.35)

    # 6 heavy rubber tires (3 per side on authentic 6x6 M8 Greyhound chassis)
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, segments=20, radius1=0.46, radius2=0.46, depth=0.28)
    bm_w.normal_update()
    wheel_mesh = bpy.data.meshes.new("SM_M8Greyhound_Wheel")
    bm_w.to_mesh(wheel_mesh)
    bm_w.free()
    for p in wheel_mesh.polygons:
        p.use_smooth = True
    wheel_mesh.materials.append(mat_rubber)

    for ax_x in (-1.65, 0.65, 1.75):
        for side_y in (-1.18, 1.18):
            w = bpy.data.objects.new(f"M8_Wheel_{ax_x:.1f}_{side_y:.1f}", wheel_mesh)
            w.location = local_to_world(ax_x, side_y, -0.29)
            w.rotation_euler = (math.pi / 2, 0.0, rot_z)
            col.objects.link(w)

    # 37mm M6 main cannon barrel aimed West down the colonial boulevard toward Barricade #1!
    bm_gun = bmesh.new()
    bmesh.ops.create_cone(bm_gun, cap_ends=True, segments=16, radius1=0.055, radius2=0.036, depth=2.15)
    bm_gun.normal_update()
    gun_mesh = bpy.data.meshes.new("SM_M8Greyhound_37mmBarrel")
    bm_gun.to_mesh(gun_mesh)
    bm_gun.free()
    for p in gun_mesh.polygons:
        p.use_smooth = True
    gun_mesh.materials.append(mat_steel)

    gun = bpy.data.objects.new("M8_Greyhound_37mmBarrel", gun_mesh)
    gun.location = local_to_world(-1.95, 0.02, 1.12)
    gun.rotation_euler = (0.0, math.pi / 2, rot_z + math.radians(6.0))
    col.objects.link(gun)

    # Bevel armored car hull & turret for authentic riveted steel catchlights
    bev = hull_obj.modifiers.new("ArmorBevel", "BEVEL")
    bev.width = 0.065
    bev.segments = 2
    bev.use_clamp_overlap = True
    _ = mat_armor


def _build_first_person_mosin_rig(
    scan_library: Dict[str, Dict[str, Path]],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build detailed smooth-shaded 1st-person Mosin-Nagant M44 carbine + wet Tu ve Thanh sleeve."""
    rig = bpy.data.objects.new("Hero_Hanoi_MosinM44_Rig", None)
    col.objects.link(rig)

    mat_walnut = _build_scanned_pbr_material(
        "M_HN46_Hero_MosinWalnut",
        scan_library.get("brown_planks_04", {}),
        uv_scale=2.8,
        tint_rgba=(0.44, 0.20, 0.09, 1.0),
        rough_mult=0.50,
        normal_strength=0.65,
        disp_scale=0.0,
        wet_coat=0.40,
    )
    mat_steel = bpy.data.materials.new("M_HN46_Hero_BluedSteel")
    mat_steel.use_nodes = True
    bsdf_s = mat_steel.node_tree.nodes.get("Principled BSDF")
    if bsdf_s is not None:
        _set_bsdf_input(bsdf_s, ("Base Color",), (0.085, 0.095, 0.112, 1.0))
        _set_bsdf_input(bsdf_s, ("Metallic",), 0.90)
        _set_bsdf_input(bsdf_s, ("Roughness",), 0.24)
        _set_bsdf_input(bsdf_s, ("Coat Weight", "Clearcoat"), 0.28)

    mat_cloth = _build_scanned_pbr_material(
        "M_HN46_Hero_TuVeSleeve",
        scan_library.get("hessian_230", {}),
        uv_scale=6.5,
        tint_rgba=(0.10, 0.12, 0.14, 1.0),  # Rain-dampened dark cotton Hanoi Self-Defense jacket
        rough_mult=0.96,
        normal_strength=0.85,
        disp_scale=0.0,
        wet_coat=0.08,
    )
    mat_skin = bpy.data.materials.new("M_HN46_Hero_HandSkin")
    mat_skin.use_nodes = True
    bsdf_sk = mat_skin.node_tree.nodes.get("Principled BSDF")
    if bsdf_sk is not None:
        _set_bsdf_input(bsdf_sk, ("Base Color",), (0.28, 0.17, 0.11, 1.0))
        _set_bsdf_input(bsdf_sk, ("Roughness",), 0.56)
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

    add_part("HN_M44_StockMain", mk_box(0.044, 0.062, 0.62), (0.0, -0.020, -0.22), mat=mat_walnut, bevel_w=0.009)
    add_part("HN_M44_Handguard", mk_cyl(0.020, 0.017, 0.34, 16), (0.0, 0.012, -0.35), (math.pi / 2, 0.0, 0.0), mat=mat_walnut, bevel_w=0.0)
    add_part("HN_M44_Receiver", mk_cyl(0.019, 0.019, 0.22, 18), (0.0, 0.016, -0.06), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_Barrel", mk_cyl(0.014, 0.010, 0.56, 20), (0.0, 0.019, -0.44), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_BandRear", mk_cyl(0.022, 0.022, 0.016, 16), (0.0, 0.008, -0.24), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_BandFront", mk_cyl(0.019, 0.019, 0.016, 16), (0.0, 0.009, -0.49), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_FrontSightBase", mk_box(0.009, 0.024, 0.022), (0.0, 0.032, -0.68), mat=mat_steel, bevel_w=0.0015)
    add_part("HN_M44_FrontHood", mk_cyl(0.011, 0.011, 0.016, 16), (0.0, 0.044, -0.68), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_RearSight", mk_box(0.022, 0.014, 0.056), (0.0, 0.034, -0.22), mat=mat_steel, bevel_w=0.002)
    add_part("HN_M44_FoldedBayonet", mk_cyl(0.006, 0.002, 0.36, 8), (0.024, 0.006, -0.47), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_BoltStem", mk_cyl(0.005, 0.005, 0.055, 10), (0.032, 0.016, -0.02), (0.0, math.pi / 2, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("HN_M44_BoltKnob", mk_cyl(0.010, 0.010, 0.020, 12), (0.058, 0.016, -0.02), (0.0, math.pi / 2, 0.0), mat=mat_steel, bevel_w=0.004)
    add_part("HN_M44_LeftHand", mk_box(0.068, 0.058, 0.11), (-0.015, -0.046, -0.34), (0.0, 0.0, 0.18), mat=mat_skin, bevel_w=0.016)
    add_part("HN_M44_LeftSleeve", mk_cyl(0.052, 0.044, 0.34, 14), (-0.11, -0.14, -0.20), (math.radians(58.0), 0.0, math.radians(-32.0)), mat=mat_cloth, bevel_w=0.0)
    add_part("HN_M44_RightHand", mk_box(0.062, 0.064, 0.095), (0.012, -0.048, 0.05), mat=mat_skin, bevel_w=0.014)
    return rig


def _build_first_person_sten_rig(
    scan_library: Dict[str, Dict[str, Path]],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build detailed smooth-shaded 1st-person 1946 Sten Mk II 9mm SMG w/ side-mounted magazine!"""
    rig = bpy.data.objects.new("Hero_Hanoi_StenMkII_Rig", None)
    col.objects.link(rig)

    mat_steel = bpy.data.materials.new("M_HN46_Sten_StampedSteel")
    mat_steel.use_nodes = True
    bsdf_s = mat_steel.node_tree.nodes.get("Principled BSDF")
    if bsdf_s is not None:
        _set_bsdf_input(bsdf_s, ("Base Color",), (0.078, 0.084, 0.094, 1.0))
        _set_bsdf_input(bsdf_s, ("Metallic",), 0.88)
        _set_bsdf_input(bsdf_s, ("Roughness",), 0.30)
        _set_bsdf_input(bsdf_s, ("Coat Weight", "Clearcoat"), 0.20)

    mat_cloth = _build_scanned_pbr_material(
        "M_HN46_Sten_TuVeSleeve",
        scan_library.get("hessian_230", {}),
        uv_scale=6.5,
        tint_rgba=(0.10, 0.12, 0.14, 1.0),
        rough_mult=0.96,
        normal_strength=0.85,
        disp_scale=0.0,
        wet_coat=0.08,
    )
    mat_skin = bpy.data.materials.new("M_HN46_Sten_HandSkin")
    mat_skin.use_nodes = True
    bsdf_sk = mat_skin.node_tree.nodes.get("Principled BSDF")
    if bsdf_sk is not None:
        _set_bsdf_input(bsdf_sk, ("Base Color",), (0.28, 0.17, 0.11, 1.0))
        _set_bsdf_input(bsdf_sk, ("Roughness",), 0.56)
        _set_bsdf_input(bsdf_sk, ("Subsurface Weight",), 0.18)

    def add_part(name: str, bm_fn, loc, rot=(0.0, 0.0, 0.0), mat=mat_steel, bevel_w: float = 0.002):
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

    # Iconic tubular stamped receiver, barrel shroud, barrel & horizontal LEFT 32-round box mag!
    add_part("Sten_ReceiverTube", mk_cyl(0.020, 0.020, 0.34, 20), (0.0, 0.010, -0.14), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("Sten_BarrelShroud", mk_cyl(0.018, 0.018, 0.18, 18), (0.0, 0.010, -0.39), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("Sten_Barrel", mk_cyl(0.0095, 0.009, 0.22, 16), (0.0, 0.010, -0.52), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("Sten_BarrelNut", mk_cyl(0.023, 0.023, 0.024, 16), (0.0, 0.010, -0.30), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    # Iconic horizontal left-side magazine housing + 32-round 9mm stick magazine
    add_part("Sten_MagHousing", mk_box(0.068, 0.036, 0.044), (-0.042, 0.008, -0.26), mat=mat_steel, bevel_w=0.003)
    add_part("Sten_SideMagazine", mk_box(0.215, 0.024, 0.036), (-0.155, 0.008, -0.26), mat=mat_steel, bevel_w=0.002)
    # Charging handle right side + aperture rear sight + front blade
    add_part("Sten_BoltHandle", mk_cyl(0.0055, 0.0055, 0.048, 10), (0.036, 0.012, -0.10), (0.0, math.pi / 2, 0.0), mat=mat_steel, bevel_w=0.0)
    add_part("Sten_FrontSight", mk_box(0.006, 0.018, 0.014), (0.0, 0.028, -0.46), mat=mat_steel, bevel_w=0.001)
    add_part("Sten_RearSight", mk_box(0.016, 0.018, 0.012), (0.0, 0.030, -0.02), mat=mat_steel, bevel_w=0.001)
    # Trigger housing + skeleton T-stock strut
    add_part("Sten_TriggerHousing", mk_box(0.030, 0.048, 0.14), (0.0, -0.024, -0.04), mat=mat_steel, bevel_w=0.003)
    add_part("Sten_StockStrut", mk_cyl(0.010, 0.010, 0.24, 12), (0.0, -0.010, 0.12), (math.pi / 2, 0.0, 0.0), mat=mat_steel, bevel_w=0.0)
    # Hands gripping Sten barrel shroud & trigger housing (authentic CQB posture)
    add_part("Sten_LeftHand", mk_box(0.064, 0.056, 0.095), (-0.028, -0.032, -0.34), (0.0, 0.0, 0.22), mat=mat_skin, bevel_w=0.015)
    add_part("Sten_LeftSleeve", mk_cyl(0.050, 0.042, 0.34, 14), (-0.12, -0.13, -0.20), (math.radians(56.0), 0.0, math.radians(-30.0)), mat=mat_cloth, bevel_w=0.0)
    add_part("Sten_RightHand", mk_box(0.060, 0.062, 0.090), (0.012, -0.044, 0.04), mat=mat_skin, bevel_w=0.014)
    return rig


def _mount_weapon_to_camera(
    active_rig: bpy.types.Object,
    inactive_rig: bpy.types.Object,
    cam_obj: bpy.types.Object,
) -> None:
    inactive_rig.hide_render = True
    inactive_rig.hide_viewport = True
    active_rig.hide_render = False
    active_rig.hide_viewport = False

    active_rig.parent = cam_obj
    active_rig.location = (0.172, -0.192, -0.305)
    active_rig.rotation_euler = (
        math.radians(3.4),
        math.radians(10.8),
        math.radians(-3.8),
    )


def apply_hanoi_photoreal_detail(
    mesh_objects: List[bpy.types.Object],
    mat_cache: Dict[str, bpy.types.Material],
    scan_library: Dict[str, Dict[str, Path]],
) -> Tuple[bpy.types.Object, Dict[str, bpy.types.Object]]:
    """
    Post-export Hanoi 1946 photoreal dressing:
      - Real 3D beveled sandbag & timber/furniture barricades (<= 112cm sightline safe!)
      - True 3D hollow colonial louvered shutters (real louver light shafts!)
      - Jagged breached-brick rubble opening around NH_Breach_1F_01
      - Burning 2200K ember glow piles & M8 Greyhound 6x6 armored car detailing
      - Colonial wrought-iron balcony rails, facade cornices & blackout power cables
      - First-person Mosin-Nagant M44 & Sten Mk II SMG rigs + Volumetric mist domain
    """
    scene = bpy.context.scene
    rng = random.Random(19461219)

    dress_col = bpy.data.collections.new("Hanoi1946_PhotorealDressing")
    scene.collection.children.link(dress_col)

    mat_sandbag = get_or_create_hanoi_material("Sandbag_Wet", "low_cover_barricade", mat_cache, scan_library)
    mat_furn = get_or_create_hanoi_material("Barricade_Timber_Furniture", "low_cover_barricade", mat_cache, scan_library)
    mat_shutter = get_or_create_hanoi_material("Wood_Thin", "wooden_shutter", mat_cache, scan_library)
    mat_plaster_brick = get_or_create_hanoi_material("Colonial_Plaster_Brick_1946", "breachable_brick_wall", mat_cache, scan_library)
    mat_charred = get_or_create_hanoi_material("Wood_Medium", "burning_ember_prop", mat_cache, scan_library)
    mat_armor = get_or_create_hanoi_material("Light_Tank_Armor_M24", "armored_car_wreck", mat_cache, scan_library)

    # Exposed fractured dark-red clay brick material for breach edges & fallen shards
    mat_raw_brick = _build_scanned_pbr_material(
        "M_HN46_ExposedFracturedBrick",
        scan_library.get("brick_wall_04", {}),
        uv_scale=1.15,
        tint_rgba=(0.56, 0.24, 0.16, 1.0),
        rough_mult=0.92,
        normal_strength=1.40,
        disp_scale=0.025,
        wet_coat=0.06,
    )

    # Wrought-iron colonial balcony railing & blackout cable material
    mat_iron = bpy.data.materials.new("M_HN46_WroughtIron")
    mat_iron.use_nodes = True
    bsdf_i = mat_iron.node_tree.nodes.get("Principled BSDF")
    if bsdf_i is not None:
        _set_bsdf_input(bsdf_i, ("Base Color",), (0.042, 0.045, 0.048, 1.0))
        _set_bsdf_input(bsdf_i, ("Metallic",), 0.84)
        _set_bsdf_input(bsdf_i, ("Roughness",), 0.36)
        _set_bsdf_input(bsdf_i, ("Coat Weight", "Clearcoat"), 0.30)

    # 2200K Incandescent Burning Ember Glow Material
    mat_ember_glow = bpy.data.materials.new("M_HN46_EmberGlow2200K")
    mat_ember_glow.use_nodes = True
    nt_e = mat_ember_glow.node_tree
    nt_e.nodes.clear()
    em_e = nt_e.nodes.new("ShaderNodeEmission")
    em_e.inputs["Color"].default_value = (1.00, 0.34, 0.06, 1.0)
    em_e.inputs["Strength"].default_value = 52.0
    nt_e.links.new(em_e.outputs["Emission"], nt_e.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])

    sb_mesh = _create_master_sandbag_mesh(mat_sandbag)

    def dress_sandbag_barricade(obj: bpy.types.Object) -> None:
        ox, oy, oz = obj.location
        sx, sy, sz = (float(v) for v in obj["p54_size_m"])
        rot_z = obj.rotation_euler.z
        cos_z, sin_z = math.cos(rot_z), math.sin(rot_z)
        z_bot = oz - sz * 0.5
        length = max(sx, sy)
        along_y = sy >= sx
        rows = max(4, min(6, int(sz / 0.165)))
        count = max(2, int(length / 0.54))

        for r in range(rows):
            z_row = z_bot + 0.08 + r * 0.162
            if z_row + 0.085 > z_bot + sz + 0.02:  # Never exceed 112 cm cover height!
                break
            stagger = 0.27 if (r % 2 == 1) else 0.0
            for i in range(count):
                t = -length * 0.5 + 0.27 + i * 0.54 + stagger
                if t > length * 0.5 - 0.15:
                    continue
                for layer_off in (-0.16, 0.16):
                    lx, ly = (layer_off, t) if along_y else (t, layer_off)
                    wx = ox + lx * cos_z - ly * sin_z + rng.uniform(-0.02, 0.02)
                    wy = oy + lx * sin_z + ly * cos_z + rng.uniform(-0.02, 0.02)
                    sb = bpy.data.objects.new(f"SB_{obj.name}_{r}_{i}_{layer_off:.1f}", sb_mesh)
                    sb.location = (wx, wy, z_row)
                    yaw = rot_z + (math.pi / 2 if along_y else 0.0) + rng.uniform(-0.10, 0.10)
                    sb.rotation_euler = (rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04), yaw)
                    dress_col.objects.link(sb)

    def dress_furniture_barricade(obj: bpy.types.Object) -> None:
        ox, oy, oz = obj.location
        sx, sy, sz = (float(v) for v in obj["p54_size_m"])
        rot_z = obj.rotation_euler.z
        cos_z, sin_z = math.cos(rot_z), math.sin(rot_z)
        z_bot = oz - sz * 0.5
        length = max(sx, sy)
        # Bevel main barricade mass + add overturned mahogany cabinet ribs & timber cart planks (strictly <= 1.10m!)
        bev = obj.modifiers.new("FurnBevel", "BEVEL")
        bev.width = 0.028
        bev.segments = 2
        bev.use_clamp_overlap = True

        plank_count = max(5, int(length / 0.45))
        for i in range(plank_count):
            t = -length * 0.46 + (i / max(1, plank_count - 1)) * (length * 0.92)
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            p_len = rng.uniform(0.65, 1.15)
            p_w = rng.uniform(0.11, 0.22)
            p_d = rng.uniform(0.04, 0.07)
            for v in bm.verts:
                v.co.x *= p_d
                v.co.y *= p_w
                v.co.z *= min(sz * 0.94, p_len)
            bm.normal_update()
            _apply_box_uvs(bm)
            m = bpy.data.meshes.new(f"SM_FurnPlank_{obj.name}_{i}")
            bm.to_mesh(m)
            bm.free()
            o = bpy.data.objects.new(f"FurnPlank_{obj.name}_{i}", m)
            lx = (-sx * 0.52) if (i % 2 == 0) else (sx * 0.52)
            wx = ox + lx * cos_z - t * sin_z
            wy = oy + lx * sin_z + t * cos_z
            o.location = (wx, wy, z_bot + min(sz * 0.48, p_len * 0.48))
            o.rotation_euler = (rng.uniform(-0.24, 0.24), rng.uniform(-0.12, 0.12), rot_z + rng.uniform(-0.18, 0.18))
            o.data.materials.append(mat_furn)
            dress_col.objects.link(o)

    for obj in mesh_objects:
        pid = str(obj.get("p54_id", ""))
        role = str(obj.get("p54_role", ""))
        mat_tag = str(obj.get("p54_material_tag", ""))

        # 1. Transform NH_Breach_1F_01 into real jagged breached-brick opening + fallen floor rubble!
        if pid == "NH_Breach_1F_01":
            _build_jagged_breach_opening_nh1(obj, mat_plaster_brick, mat_raw_brick, dress_col, rng)
            continue

        # 2. Replace solid wooden_shutter boxes with true hollow 3D colonial louvered shutters!
        if role == "wooden_shutter":
            sx, sy, sz = (float(v) for v in obj["p54_size_m"])
            louver_mesh = _build_louvered_shutter_mesh(
                f"SM_Louver_{pid}", sx, sy, sz, mat_shutter, slat_count=14 if sz < 1.6 else 22
            )
            louver_obj = bpy.data.objects.new(f"Louver_{pid}", louver_mesh)
            louver_obj.location = obj.location.copy()
            louver_obj.rotation_euler = obj.rotation_euler.copy()
            dress_col.objects.link(louver_obj)
            obj.hide_render = True
            obj.hide_viewport = True
            continue

        # 3. Dress sandbag & timber/furniture street barricades
        if role == "low_cover_barricade" and mat_tag == "Sandbag_Wet":
            dress_sandbag_barricade(obj)
            bev = obj.modifiers.new("SBBevel", "BEVEL")
            bev.width = 0.045
            bev.segments = 2
            bev.use_clamp_overlap = True
        elif role == "low_cover_barricade" and mat_tag == "Barricade_Timber_Furniture":
            dress_furniture_barricade(obj)
        elif role == "burning_ember_prop":
            _dress_burning_ember_pile(obj, mat_charred, mat_ember_glow, dress_col, rng)
        elif pid == "VEH_French_ArmoredCar_Hull":
            _dress_m8_greyhound_armored_car(obj, mat_armor, mat_iron, dress_col)
        elif mat_tag in ("Brick_Masonry", "Colonial_Plaster_Brick_1946", "Colonial_Stone", "Wood_Timber"):
            bev = obj.modifiers.new("ArchBevel", "BEVEL")
            bev.width = 0.016
            bev.segments = 2
            bev.use_clamp_overlap = True

    # 4. Colonial Architectural Cornices, Wrought-Iron 2F Balcony Railings & Blackout Cables
    for y_fac, dir_s in ((37.82, -1.0), (20.18, 1.0)):
        for z_corn in (2.82, 5.45):
            bm_c = bmesh.new()
            bmesh.ops.create_cube(bm_c, size=1.0)
            for v in bm_c.verts:
                v.co.x *= 54.2
                v.co.y *= 0.22
                v.co.z *= 0.16
            bm_c.normal_update()
            _apply_box_uvs(bm_c)
            mc = bpy.data.meshes.new(f"SM_Cornice_{y_fac:.1f}_{z_corn:.1f}")
            bm_c.to_mesh(mc)
            bm_c.free()
            co = bpy.data.objects.new(f"Colonial_Cornice_{y_fac:.1f}_{z_corn:.1f}", mc)
            co.location = (37.0, y_fac + dir_s * 0.08, z_corn)
            co.data.materials.append(get_or_create_hanoi_material("Colonial_Stone", "interior_floor", mat_cache, scan_library))
            dress_col.objects.link(co)

    # Overhead blackout telegraph / power-line cables silhouetted across the 14m colonial boulevard
    for wire_x in (18.5, 29.0, 41.5, 52.0):
        bm_w = bmesh.new()
        bmesh.ops.create_cone(bm_w, cap_ends=True, segments=6, radius1=0.012, radius2=0.012, depth=18.2)
        bm_w.normal_update()
        mw = bpy.data.meshes.new(f"SM_BlackoutCable_{wire_x:.1f}")
        bm_w.to_mesh(mw)
        bm_w.free()
        wo = bpy.data.objects.new(f"BlackoutCable_{wire_x:.1f}", mw)
        wo.location = (wire_x, 29.0, 5.15)
        wo.rotation_euler = (math.pi / 2, 0.0, rng.uniform(-0.08, 0.08))
        wo.data.materials.append(mat_iron)
        dress_col.objects.link(wo)

    # 5. Volumetric Rain Mist & Interior Shophouse Dust-Shaft Domain
    bm_vol = bmesh.new()
    bmesh.ops.create_cube(bm_vol, size=1.0)
    for v in bm_vol.verts:
        v.co.x *= 82.0
        v.co.y *= 62.0
        v.co.z *= 14.0
    m_vol = bpy.data.meshes.new("SM_Hanoi1946_VolumetricMist")
    bm_vol.to_mesh(m_vol)
    bm_vol.free()
    vol_obj = bpy.data.objects.new("Hanoi1946_VolumetricMist", m_vol)
    vol_obj.location = (38.0, 29.0, 5.5)

    mat_vol = bpy.data.materials.new("M_Hanoi1946_VolumetricMist")
    mat_vol.use_nodes = True
    nt_v = mat_vol.node_tree
    nt_v.nodes.clear()
    v_out = nt_v.nodes.new("ShaderNodeOutputMaterial")
    v_princ = nt_v.nodes.new("ShaderNodeVolumePrincipled")
    v_princ.name = "P54_VolPrincipled"
    v_princ.inputs["Color"].default_value = (0.64, 0.68, 0.72, 1.0)
    v_princ.inputs["Anisotropy"].default_value = 0.72

    geom_v = nt_v.nodes.new("ShaderNodeNewGeometry")
    sep_v = nt_v.nodes.new("ShaderNodeSeparateXYZ")
    nt_v.links.new(geom_v.outputs["Position"], sep_v.inputs["Vector"])

    h_fade = nt_v.nodes.new("ShaderNodeMapRange")
    h_fade.name = "P54_MistHeightFade"
    h_fade.clamp = True
    h_fade.inputs["From Min"].default_value = 0.0
    h_fade.inputs["From Max"].default_value = 10.0
    h_fade.inputs["To Min"].default_value = 1.0
    h_fade.inputs["To Max"].default_value = 0.16
    nt_v.links.new(sep_v.outputs["Z"], h_fade.inputs["Value"])

    v_noise = nt_v.nodes.new("ShaderNodeTexNoise")
    v_noise.inputs["Scale"].default_value = 0.22
    v_noise.inputs["Detail"].default_value = 4.0
    v_noise.inputs["Roughness"].default_value = 0.58
    nt_v.links.new(geom_v.outputs["Position"], v_noise.inputs["Vector"])

    v_billow = nt_v.nodes.new("ShaderNodeMapRange")
    v_billow.clamp = True
    v_billow.inputs["From Min"].default_value = 0.28
    v_billow.inputs["From Max"].default_value = 0.78
    v_billow.inputs["To Min"].default_value = 0.35
    v_billow.inputs["To Max"].default_value = 1.00
    nt_v.links.new(v_noise.outputs["Fac"], v_billow.inputs["Value"])

    mul_shape = nt_v.nodes.new("ShaderNodeMath")
    mul_shape.operation = "MULTIPLY"
    nt_v.links.new(h_fade.outputs["Result"], mul_shape.inputs[0])
    nt_v.links.new(v_billow.outputs["Result"], mul_shape.inputs[1])

    mul_dens = nt_v.nodes.new("ShaderNodeMath")
    mul_dens.name = "P54_MistDensityScale"
    mul_dens.operation = "MULTIPLY"
    mul_dens.inputs[1].default_value = 0.012
    nt_v.links.new(mul_shape.outputs["Value"], mul_dens.inputs[0])

    nt_v.links.new(mul_dens.outputs["Value"], v_princ.inputs["Density"])
    nt_v.links.new(v_princ.outputs["Volume"], v_out.inputs["Volume"])
    vol_obj.data.materials.append(mat_vol)
    dress_col.objects.link(vol_obj)

    # 6. Detailed 1st-Person Foreground Mosin-Nagant M44 & Sten Mk II SMG Rigs
    weapon_rigs = {
        "mosin": _build_first_person_mosin_rig(scan_library, dress_col),
        "sten": _build_first_person_sten_rig(scan_library, dress_col),
    }

    print(
        "[Project54][Hanoi1946] Photoreal dressing complete "
        "(3D sandbags, mahogany barricades, 3D louvered shutters, NH_Breach_1F_01 rubble, embers, M8 Greyhound, M44 + Sten rigs)."
    )
    return vol_obj, weapon_rigs


def _update_volumetric_mist(
    vol_obj: bpy.types.Object,
    density: float,
    color_rgba: Tuple[float, float, float, float],
    base_z: float,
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
        fade.inputs["From Max"].default_value = base_z + 10.5
    if dens is not None:
        dens.inputs[1].default_value = density


# ---------------------------------------------------------------------------
# 7. Blender 4.2 Compositor — 1954 Documentary Bodycam Raw Lens Post-Process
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
    glare.threshold = 0.88
    glare.mix = -0.28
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

    luma = nt.nodes.new("CompositorNodeRGBToBW")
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

    grain_tex = bpy.data.textures.new("Tex_Hanoi1946_BodycamGrain", type="NOISE")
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

    # Raw muted wet documentary balance (ZERO sepia, ZERO B&W)
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.985, 0.994, 1.008)
    cb.gamma = (0.995, 1.000, 1.004)
    cb.gain = (1.015, 1.008, 1.000)
    nt.links.new(vig_mix.outputs["Image"], cb.inputs["Image"])

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(cb.outputs["Image"], comp.inputs["Image"])
    return {"glare": glare, "lens": lens}


# ---------------------------------------------------------------------------
# 8. EXR HDRI World Lighting & 2 Photoreal 1920x1080 16mm Bodycam Renders
# ---------------------------------------------------------------------------
def _set_world_hdri(
    hdri_path: Optional[Path],
    fallback_rgba: Tuple[float, float, float, float],
    strength: float,
    rot_z_deg: float = 0.0,
) -> None:
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World_Hanoi1946")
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
            ldata.shadow_soft_size = spec.get("radius", 0.35)
        elif ltype == "SPOT":
            ldata.shadow_soft_size = spec.get("radius", 0.25)
            ldata.spot_size = math.radians(spec.get("spot_size_deg", 45.0))
            ldata.spot_blend = spec.get("spot_blend", 0.25)
        elif ltype == "SUN":
            ldata.angle = math.radians(spec.get("angle_deg", 16.0))
        elif ltype == "AREA":
            ldata.size = spec.get("size", 2.5)

        lobj = bpy.data.objects.new(name=spec["name"], object_data=ldata)
        lobj.location = spec["loc"]
        if "target" in spec:
            direction = (Vector(spec["target"]) - Vector(spec["loc"])).normalized()
            lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        elif "rot_euler" in spec:
            lobj.rotation_euler = spec["rot_euler"]
        col.objects.link(lobj)
        created.append(lobj)
    return created


def _resolve_camera_coords_from_blockout(
    blockout: dict,
    preset: Dict[str, object],
) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], float]:
    """Read verified 142 cm AGL camera coordinates directly from hanoi-1946-blockout.json."""
    target_id = str(preset["blockout_cam_id"])
    for cam in blockout.get("lookdev_cameras", []):
        if cam.get("id") == target_id:
            pos_m = tuple(float(v) / 100.0 for v in cam["pos"])
            tgt_m = tuple(float(v) / 100.0 for v in cam["target"])
            agl_cm = float(cam.get("height_agl_cm", 142.0))
            return pos_m, tgt_m, agl_cm
    return preset["default_location_m"], preset["default_target_m"], 142.0  # type: ignore[return-value]


def _create_bodycam_camera(
    cam_name: str,
    origin_m: Tuple[float, float, float],
    target_m: Tuple[float, float, float],
    preset: Dict[str, object],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name=cam_name)
    cam_data.lens = float(preset.get("focal_mm", 16.0))
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.04
    cam_data.clip_end = 450.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = float(preset.get("dof_distance_m", 9.0))
    cam_data.dof.aperture_fstop = float(preset.get("dof_fstop", 3.4))

    cam_obj = bpy.data.objects.new(name=cam_name, object_data=cam_data)
    origin = Vector(origin_m)
    target = Vector(target_m)
    direction = (target - origin).normalized()
    quat = direction.to_track_quat("-Z", "Y")
    cam_obj.location = origin
    cam_obj.rotation_euler = quat.to_euler()
    cam_obj.rotation_euler.rotate_axis("Z", math.radians(float(preset.get("roll_deg", 0.0))))
    col.objects.link(cam_obj)
    return cam_obj


def render_hanoi_lookdev_cameras(
    blockout: dict,
    renders_dir: Path,
    vol_obj: bpy.types.Object,
    weapon_rigs: Dict[str, bpy.types.Object],
    comp_nodes: Dict[str, bpy.types.Node],
    hdri_library: Dict[str, Path],
    viewmodel_mode: str = "auto",
) -> List[Dict[str, object]]:
    renders_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.use_motion_blur = False

    cam_col = bpy.data.collections.new("Hanoi1946_LookDev_Cameras")
    scene.collection.children.link(cam_col)
    light_col = bpy.data.collections.new("Hanoi1946_LookDev_Lights")
    scene.collection.children.link(light_col)

    results: List[Dict[str, object]] = []
    for preset in HANOI_SHOT_PRESETS:
        t0 = time.time()
        out_name = str(preset["output_name"])
        pos_m, tgt_m, agl_cm = _resolve_camera_coords_from_blockout(blockout, preset)
        cam_obj = _create_bodycam_camera(out_name, pos_m, tgt_m, preset, cam_col)
        scene.camera = cam_obj

        chosen_vm = str(preset["default_viewmodel"]) if viewmodel_mode == "auto" else viewmodel_mode
        other_vm = "sten" if chosen_vm == "mosin" else "mosin"
        _mount_weapon_to_camera(weapon_rigs[chosen_vm], weapon_rigs[other_vm], cam_obj)

        scene.view_settings.exposure = float(preset.get("exposure", 0.0))
        _set_world_hdri(
            hdri_library.get(str(preset.get("hdri_key", "dawn"))),
            preset["world_color"],  # type: ignore[arg-type]
            float(preset["world_strength"]),
            float(preset.get("hdri_rot_deg", 0.0)),
        )
        _update_volumetric_mist(
            vol_obj,
            density=float(preset.get("mist_density", 0.012)),
            color_rgba=preset["mist_color"],  # type: ignore[arg-type]
            base_z=float(preset.get("mist_base_z", 0.0)),
        )
        if "glare" in comp_nodes:
            comp_nodes["glare"].threshold = float(preset.get("glare_threshold", 0.88))

        shot_lights = _spawn_shot_lights(preset["lights"], light_col)  # type: ignore[arg-type]
        out_png = renders_dir / f"{out_name}.png"
        scene.render.filepath = str(out_png)
        print(
            f"[Project54][Hanoi1946] Rendering {out_name}.png "
            f"(AGL={agl_cm:.0f}cm, 16mm, viewmodel={chosen_vm}) -> {out_png}"
        )
        bpy.ops.render.render(write_still=True)

        elapsed = round(time.time() - t0, 2)
        results.append({
            "camera": out_name,
            "blockout_cam_id": preset["blockout_cam_id"],
            "title": preset["title"],
            "focal_mm": preset["focal_mm"],
            "agl_cm": agl_cm,
            "viewmodel": chosen_vm,
            "output_png": str(out_png),
            "render_seconds": elapsed,
        })
        print(f"[Project54][Hanoi1946] Completed {out_name}.png in {elapsed:.2f}s")

        for lobj in shot_lights:
            ldata = lobj.data
            bpy.data.objects.remove(lobj, do_unlink=True)
            bpy.data.lights.remove(ldata, do_unlink=True)

    return results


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
    mesh_objects = build_hanoi_1946_greybox(blockout, mat_cache, scan_library)

    # Export clean 136-primitive UE5 greybox FIRST (zero stray look-dev props)
    glb_path, fbx_path = export_ue5_greybox(mesh_objects, exports_dir)

    render_results: List[Dict[str, object]] = []
    if not args.skip_render:
        vol_obj, weapon_rigs = apply_hanoi_photoreal_detail(mesh_objects, mat_cache, scan_library)
        comp_nodes = setup_bodycam_compositor(distortion_strength=args.distortion)
        render_results = render_hanoi_lookdev_cameras(
            blockout,
            renders_dir,
            vol_obj,
            weapon_rigs,
            comp_nodes,
            hdri_library,
            viewmodel_mode=args.viewmodel,
        )

    manifest = {
        "project": "Project: 54 — Hanoi Dec 19-20, 1946 CQB Photoreal Bodycam v3 (Poly Haven CC0 + Cycles)",
        "pipeline_mode": "hanoi_1946_photoreal_bodycam_v3_polyhaven_cycles",
        "blender_version": bpy.app.version_string,
        "input_json": str(input_path),
        "primitives_built": len(mesh_objects),
        "polyhaven_pbr_sets": sorted(scan_library.keys()),
        "polyhaven_hdris": sorted(hdri_library.keys()),
        "cuda_gpus_detected": detected_gpus,
        "compositor_distortion_strength": args.distortion,
        "exports": {"glb": str(glb_path), "fbx": str(fbx_path)},
        "renders": render_results,
        "total_elapsed_seconds": round(time.time() - t_start, 2),
    }

    manifest_path = output_dir / "hanoi_1946_pipeline_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    print(
        f"[Project54][Hanoi1946] DONE in {manifest['total_elapsed_seconds']:.2f}s | Manifest: {manifest_path}\n"
        "[Project54][Kaggle Reminder] Click 'Stop Session' on Kaggle after downloading outputs to conserve 30 hrs/week free T4 x2 quota!"
    )


if __name__ == "__main__":
    main()
