#!/usr/bin/env python3
"""
Project: 54 — Hill A1 (Eliane 2, 1954) Photorealistic Bodycam Look-Dev & Cloud GPU Pipeline
===========================================================================================
Owner  : photoreal-tech-artist (MythForge Interactive)
Host   : Kaggle Cloud GPU (NVIDIA T4 x2, 30 hrs/week free — 0 MB local laptop load!)
Engine : Blender 4.2.3+ LTS Headless Cycles CUDA

Usage on Kaggle Cloud GPU:
  blender -b --factory-startup -P generate_hill_a1_photoreal.py -- \
      --input /kaggle/working/blockout-coordinates.json \
      --output-dir /kaggle/working \
      --samples 96 --width 1920 --height 1080

Pipeline Stages:
  1. Parses design/levels/blockout-coordinates.json (155 primitives + 10 lighting zones).
  2. Converts UE5 centimeters -> Blender meters (/ 100.0) with clean world-scale UVs.
  3. Exports clean, low-poly UE5-ready hill_a1_greybox.glb & hill_a1_greybox.fbx FIRST
     (strictly the 155 canonical primitives — zero stray fog domains or look-dev props).
  4. Upgrades the scene into PHOTOREALISTIC BODYCAM LOOK-DEV MODE:
       - Multi-scale displaced wet Northwest Vietnam red-clay mud + mirror rainwater puddles
       - Procedural stacked burlap sandbags with cross-hatch micro-weave, stitching & mud rim
       - Splintered charred dark timber grain + jagged artillery-sheared Banyan stump
       - Pitted weathered French colonial brick & spalled ochre lime plaster w/ seepage drips
       - Height-stratified volumetric monsoon ground mist & drifting cordite smoke
       - Sodium-amber 2600K hanging parachute flares vs cold 6500K misty dawn horizon
       - Blender 4.2 Compositor 1954 Raw Lens post-process:
           * Brown-Conrady 16mm barrel fisheye (use_fit=True -> zero black corners)
           * Subtle edge-weighted radial RGB dispersion (sharp aiming center)
           * Shadow-weighted high-ISO 1954 film grain (stronger in dark trenches/cellars)
           * Harsh auto-exposure optical glare/halation & physical barrel vignette
  5. Renders 4 iconic 16mm wide-angle Bodycam frames (ALL verified at EXACT 142 cm AGL!)
     on dual NVIDIA T4 CUDA GPUs into <output-dir>/renders/.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------------------
# 1. Four Iconic 16mm Wide-Angle Bodycam Look-Dev Cameras
#    ALL 4 verified at EXACT 142 cm (1.42 m) AGL above the 155-primitive floors
#    with ZERO clipping and ZERO obstructing geometry along center sightline!
# ---------------------------------------------------------------------------
LOOKDEV_CAMERAS = [
    {
        "name": "cam01_act1_trench",
        "title": "Act 1: Staging Zigzag Trench -> Fire Bay 1 (2600K Flare / Wet Clay Mist)",
        "act": 1,
        # Floor A1_Floor_Leg2 top = 1.25 m -> 1.25 + 1.42 = 2.67 m EXACT (142 cm AGL)
        "location_m": (10.50, 41.00, 2.67),
        "target_m": (23.25, 41.00, 2.85),
        "roll_deg": -1.4,
        "focal_mm": 16.0,
        "dof_distance_m": 12.5,
        "dof_fstop": 4.0,
        "world_color": (0.010, 0.018, 0.036, 1.0),   # Cold overcast storm night sky (7000K)
        "world_strength": 0.34,
        "exposure": 0.42,
        "mist_density": 0.018,
        "mist_color": (0.48, 0.44, 0.40, 1.0),
        "mist_base_z": 1.25,
        "glare_threshold": 1.05,
        "lights": [
            # Overhead swaying 2600K sodium-amber magnesium parachute flare above Fire Bay 1
            {"type": "POINT", "name": "L_Act1_FlareMain", "loc": (24.5, 42.5, 11.2),
             "color": (1.0, 0.58, 0.22), "energy": 145000.0, "radius": 0.45},
            # Cold monsoon storm sky bounce down muddy trench corridor (6800K contrast!)
            {"type": "AREA", "name": "L_Act1_StormSkyFill", "loc": (14.5, 41.0, 6.2),
             "rot_euler": (0.0, 0.0, 0.0),
             "color": (0.48, 0.66, 0.96), "energy": 3800.0, "size": 5.5},
            # Distant uphill barrage amber glow catching trench silhouettes
            {"type": "POINT", "name": "L_Act1_UphillFlare", "loc": (46.0, 43.0, 15.5),
             "color": (1.0, 0.56, 0.20), "energy": 180000.0, "radius": 0.90},
        ],
    },
    {
        "name": "cam02_act2_pillbox_breach",
        "title": "Act 2: Outpost Pillbox Breach — 90x35cm Slit Muzzle Flash & Wet Mud Slope",
        "act": 2,
        # Floor A2_Floor_Slope_T07 top = 4.00 m -> 4.00 + 1.42 = 5.42 m EXACT (142 cm AGL)
        "location_m": (45.50, 44.50, 5.42),
        "target_m": (52.25, 43.00, 6.295),
        "roll_deg": 1.6,
        "focal_mm": 16.0,
        "dof_distance_m": 7.0,
        "dof_fstop": 3.5,
        "world_color": (0.012, 0.022, 0.042, 1.0),
        "world_strength": 0.38,
        "exposure": 0.32,
        "mist_density": 0.020,
        "mist_color": (0.50, 0.46, 0.42, 1.0),
        "mist_base_z": 3.80,
        "glare_threshold": 0.95,
        "lights": [
            # Raking 2600K parachute flare carving specular glare on wet mud puddles & burlap
            {"type": "POINT", "name": "L_Act2_FlareSlope", "loc": (47.5, 48.0, 13.0),
             "color": (1.0, 0.62, 0.25), "energy": 155000.0, "radius": 0.55},
            # Blazing orange-amber 2400K muzzle strobe spilling out of the 90x35cm firing slit!
            {"type": "POINT", "name": "L_Act2_SlitMuzzle", "loc": (52.85, 43.0, 6.295),
             "color": (1.0, 0.42, 0.10), "energy": 12500.0, "radius": 0.16},
            # Cold misty night rim light separating pillbox roof against stormy sky
            {"type": "POINT", "name": "L_Act2_StormRim", "loc": (58.5, 40.5, 14.2),
             "color": (0.52, 0.70, 1.0), "energy": 70000.0, "radius": 1.2},
        ],
    },
    {
        "name": "cam03_act3_960kg_crater",
        "title": "Act 3: 960 kg TNT Blast Crater & Charred Goc Cay Da Cut (Cordite Ember Haze)",
        "act": 3,
        # Floor A3_Floor_Crater_T01 top = 7.00 m -> 7.00 + 1.42 = 8.42 m EXACT (142 cm AGL)
        "location_m": (72.50, 40.50, 8.42),
        "target_m": (86.00, 56.50, 10.20),
        "roll_deg": -1.8,
        "focal_mm": 16.0,
        "dof_distance_m": 19.0,
        "dof_fstop": 4.0,
        "world_color": (0.026, 0.017, 0.014, 1.0),   # Smoldering cordite & ash overcast
        "world_strength": 0.42,
        "exposure": 0.28,
        "mist_density": 0.024,                       # Thick lingering 960kg TNT cordite smoke!
        "mist_color": (0.44, 0.36, 0.30, 1.0),
        "mist_base_z": 7.00,
        "glare_threshold": 0.90,
        "lights": [
            # Smoldering 960 kg TNT crater floor fire/ember under-lighting wet clay clods
            {"type": "POINT", "name": "L_Act3_CraterEmber", "loc": (81.0, 44.0, 8.6),
             "color": (1.0, 0.34, 0.08), "energy": 115000.0, "radius": 1.4},
            # High 2600K sodium-amber flare backlighting charred HERO_BANYAN_STUMP silhouette
            {"type": "POINT", "name": "L_Act3_BanyanFlare", "loc": (89.5, 59.5, 17.5),
             "color": (1.0, 0.66, 0.30), "energy": 240000.0, "radius": 0.85},
            # Cold wet pre-dawn rim cutting across crater rim mud mounds (6500K contrast!)
            {"type": "POINT", "name": "L_Act3_PreDawnFill", "loc": (74.0, 47.0, 13.5),
             "color": (0.56, 0.72, 0.94), "energy": 32000.0, "radius": 2.2},
        ],
    },
    {
        "name": "cam04_act4_dawn_crest",
        "title": "Act 4: Ham Ngam Brick Doorway -> Blinding 6500K Misty Dawn Crest (EV -1.8 -> +5.0)",
        "act": 4,
        # Floor A4_Bunker_Ramp_T05 top = 11.15 m -> 11.15 + 1.42 = 12.57 m EXACT (142 cm AGL)
        # Positioned 60cm inside dark brick doorway so jambs frame left/right edges while
        # center ray clears A4_Crest_ExitSandbag cleanly toward Western Summit Victory Flag!
        "location_m": (113.50, 43.00, 12.57),
        "target_m": (131.00, 43.00, 14.40),
        "roll_deg": 0.8,
        "focal_mm": 16.0,
        "dof_distance_m": 17.5,
        "dof_fstop": 4.5,
        "world_color": (0.48, 0.60, 0.68, 1.0),      # Cold 6500K misty Northwest monsoon dawn!
        "world_strength": 4.40,                      # Blinding overcast dawn sky contrast
        "exposure": -0.05,                           # Deliberate doorway white-out halation!
        "mist_density": 0.015,
        "mist_color": (0.72, 0.80, 0.86, 1.0),
        "mist_base_z": 11.50,
        "glare_threshold": 0.85,                     # Strong Bodycam Magic #2 doorway bloom!
        "lights": [
            # Overcast low 6500K dawn sun pouring across Western Summit straight into doorway
            {"type": "SUN", "name": "L_Act4_DawnSun", "loc": (135.0, 50.0, 26.0),
             "rot_euler": (math.radians(70.0), math.radians(12.0), math.radians(110.0)),
             "color": (0.82, 0.92, 1.0), "energy": 5.2, "angle_deg": 16.0},
            # Warm 2000K kerosene storm lantern grazing left foreground wet colonial brick!
            {"type": "POINT", "name": "L_Act4_StormLantern", "loc": (112.1, 41.8, 12.8),
             "color": (1.0, 0.44, 0.12), "energy": 780.0, "radius": 0.16},
            # Intense exterior 6500K dawn sky portal spilling through the 1.2m brick doorway
            {"type": "AREA", "name": "L_Act4_DawnPortal", "loc": (115.6, 43.0, 13.6),
             "rot_euler": (math.radians(84.0), 0.0, math.radians(-90.0)),
             "color": (0.80, 0.91, 1.0), "energy": 5600.0, "size": 3.4},
        ],
    },
]


# ---------------------------------------------------------------------------
# 2. CLI & Path Resolution
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="Project: 54 Hill A1 Photorealistic Bodycam Cloud GPU Generator & Renderer"
    )
    parser.add_argument(
        "--input",
        type=str,
        default="",
        help="Path to blockout-coordinates.json (auto-detected if omitted).",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="/kaggle/working",
        help="Base output directory for exports/ and renders/.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=96,
        help="Cycles samples per 1080p photoreal look-dev frame (default 96 on T4 x2).",
    )
    parser.add_argument("--width", type=int, default=1920, help="Render width in pixels.")
    parser.add_argument("--height", type=int, default=1080, help="Render height in pixels.")
    parser.add_argument(
        "--distortion",
        type=float,
        default=0.65,
        help="Bodycam lens distortion strength [0.0..1.0], default 0.65.",
    )
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Only build & export UE5 greybox (.glb/.fbx) without Cycles rendering.",
    )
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

    searched = "\n  - ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        f"[Project54] Could not find blockout-coordinates.json. Searched:\n  - {searched}"
    )


# ---------------------------------------------------------------------------
# 3. Scene Reset & Dual NVIDIA T4 CUDA Cycles Configuration (Blender 4.2.3+)
# ---------------------------------------------------------------------------
def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def configure_cycles_dual_t4(samples: int, width: int, height: int) -> List[str]:
    """Configure Blender 4.2.3+ Cycles CUDA across BOTH NVIDIA T4 GPUs w/ volumetrics."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = max(1, samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True

    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass

    # Balanced bounce budget for photoreal wet puddle reflections + volumetric mist on T4 x2
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.5
    scene.cycles.volume_max_steps = 96
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Keep Compositor on CPU so headless Kaggle Linux containers never require X11/EGL
    try:
        scene.render.compositor_device = "CPU"
    except Exception:
        pass

    # AgX High Contrast / Punchy for realistic highlight roll-off & crushed dark shadows
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        try:
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass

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
# 4. Blender 4.2 Safe Shader Node Utilities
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
    """Blender 4.2 ShaderNodeMix (RGBA) returning (node, fac, col_a, col_b, out)."""
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.clamp_factor = clamp_factor
    return node, node.inputs[0], node.inputs[6], node.inputs[7], node.outputs[2]


def _new_mix_float(nt, clamp_factor: bool = True):
    """Blender 4.2 ShaderNodeMix (FLOAT) returning (node, fac, a, b, out)."""
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "FLOAT"
    node.clamp_factor = clamp_factor
    return node, node.inputs[0], node.inputs[2], node.inputs[3], node.outputs[0]


def _add_ao_multiply(nt, base_color_out, distance: float = 0.55, strength: float = 0.72):
    """Multiply Cycles Ambient Occlusion into Base Color for grounded muddy crevices."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = distance
    ao.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.clamp = True
    ramp.inputs["From Min"].default_value = 0.15
    ramp.inputs["From Max"].default_value = 0.95
    ramp.inputs["To Min"].default_value = 1.0 - strength
    ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ramp.inputs["Value"])

    mix_ao, fac_in, col_a, col_b, out = _new_mix_rgba(nt, blend_type="MULTIPLY")
    fac_in.default_value = 1.0
    nt.links.new(base_color_out, col_a)
    nt.links.new(ramp.outputs["Result"], col_b)
    return out


# ---------------------------------------------------------------------------
# 5. Photorealistic 1954 Hill A1 Procedural PBR Shader Suite
# ---------------------------------------------------------------------------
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


def _build_clay_mud_material(mat_name: str) -> bpy.types.Material:
    """Multi-scale displaced wet red laterite clay mud + mirror monsoon rainwater puddles."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("IOR",), 1.38)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.58)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Upward-facing horizontal mask so standing monsoon puddles ONLY pool on floors/terraces
    up_mask = nt.nodes.new("ShaderNodeMapRange")
    up_mask.clamp = True
    up_mask.interpolation_type = "SMOOTHSTEP"
    up_mask.inputs["From Min"].default_value = 0.78
    up_mask.inputs["From Max"].default_value = 0.94
    nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

    # Octave 1: Macro churned artillery mud craters & boot ruts (world-space)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.noise_type = "FBM"
    n_macro.inputs["Scale"].default_value = 0.65
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    n_macro.inputs["Distortion"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    # Octave 2: Meso wet red-clay clods & footprints
    n_meso = nt.nodes.new("ShaderNodeTexNoise")
    n_meso.noise_type = "MULTIFRACTAL"
    n_meso.inputs["Scale"].default_value = 3.8
    n_meso.inputs["Detail"].default_value = 10.0
    n_meso.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_meso.inputs["Vector"])

    # Octave 3: Micro pebbles & clay grit
    v_grit = nt.nodes.new("ShaderNodeTexVoronoi")
    v_grit.feature = "F1"
    v_grit.inputs["Scale"].default_value = 24.0
    nt.links.new(geom.outputs["Position"], v_grit.inputs["Vector"])

    # Standing rainwater puddle basins in lower macro depressions
    puddle_raw = nt.nodes.new("ShaderNodeMapRange")
    puddle_raw.clamp = True
    puddle_raw.interpolation_type = "SMOOTHSTEP"
    puddle_raw.inputs["From Min"].default_value = 0.47
    puddle_raw.inputs["From Max"].default_value = 0.35  # Inverted: low areas fill with water!
    puddle_raw.inputs["To Min"].default_value = 0.0
    puddle_raw.inputs["To Max"].default_value = 1.0
    nt.links.new(n_macro.outputs["Fac"], puddle_raw.inputs["Value"])

    puddle_mask = nt.nodes.new("ShaderNodeMath")
    puddle_mask.operation = "MULTIPLY"
    puddle_mask.use_clamp = True
    nt.links.new(puddle_raw.outputs["Result"], puddle_mask.inputs[0])
    nt.links.new(up_mask.outputs["Result"], puddle_mask.inputs[1])

    # Color: Rich NW Vietnam iron-oxide red laterite clay (damp vs waterlogged dark puddles)
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.20
    col_ramp.color_ramp.elements[0].color = (0.052, 0.017, 0.008, 1.0)  # Deep wet trench mud
    col_ramp.color_ramp.elements[1].position = 0.80
    col_ramp.color_ramp.elements[1].color = (0.175, 0.068, 0.032, 1.0)  # Damp red laterite clay
    nt.links.new(n_meso.outputs["Fac"], col_ramp.inputs["Fac"])

    mix_puddle_col, pf, pa, pb, pcol_out = _new_mix_rgba(nt, blend_type="MIX")
    nt.links.new(puddle_mask.outputs["Value"], pf)
    nt.links.new(col_ramp.outputs["Color"], pa)
    pb.default_value = (0.028, 0.011, 0.006, 1.0)  # Dark reflective muddy water tint

    ao_col = _add_ao_multiply(nt, pcol_out, distance=0.65, strength=0.72)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    # Roughness: Damp clay (0.24..0.44) -> Mirror monsoon puddle (0.035!)
    clay_rough = nt.nodes.new("ShaderNodeMapRange")
    clay_rough.clamp = True
    clay_rough.inputs["From Min"].default_value = 0.20
    clay_rough.inputs["From Max"].default_value = 0.82
    clay_rough.inputs["To Min"].default_value = 0.20
    clay_rough.inputs["To Max"].default_value = 0.44
    nt.links.new(n_meso.outputs["Fac"], clay_rough.inputs["Value"])

    mix_rough, rf, ra, rb, rough_out = _new_mix_float(nt)
    nt.links.new(puddle_mask.outputs["Value"], rf)
    nt.links.new(clay_rough.outputs["Result"], ra)
    rb.default_value = 0.032
    nt.links.new(rough_out, bsdf.inputs["Roughness"])

    # Wet monsoon clearcoat water film
    coat_mix, cf, ca, cb, coat_out = _new_mix_float(nt)
    nt.links.new(puddle_mask.outputs["Value"], cf)
    ca.default_value = 0.55
    cb.default_value = 1.00
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(coat_out, bsdf.inputs["Coat Weight"])
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04)

    # Combined multi-scale height (flattened inside standing rainwater puddles w/ subtle rain ripples!)
    h_mix1, hf1, ha1, hb1, h1_out = _new_mix_float(nt)
    hf1.default_value = 0.42
    nt.links.new(n_macro.outputs["Fac"], ha1)
    nt.links.new(n_meso.outputs["Fac"], hb1)

    h_mix2, hf2, ha2, hb2, h2_out = _new_mix_float(nt)
    hf2.default_value = 0.16
    nt.links.new(h1_out, ha2)
    nt.links.new(v_grit.outputs["Distance"], hb2)

    # Tiny concentric raindrop ripple perturbation on standing puddle surface
    ripple = nt.nodes.new("ShaderNodeTexWave")
    ripple.wave_type = "RINGS"
    ripple.rings_direction = "Z"
    ripple.inputs["Scale"].default_value = 8.5
    ripple.inputs["Distortion"].default_value = 4.5
    ripple.inputs["Detail"].default_value = 2.0
    nt.links.new(geom.outputs["Position"], ripple.inputs["Vector"])

    ripple_subtle = nt.nodes.new("ShaderNodeMapRange")
    ripple_subtle.inputs["From Min"].default_value = 0.0
    ripple_subtle.inputs["From Max"].default_value = 1.0
    ripple_subtle.inputs["To Min"].default_value = 0.48
    ripple_subtle.inputs["To Max"].default_value = 0.52
    nt.links.new(ripple.outputs["Fac"], ripple_subtle.inputs["Value"])

    # Flatten height in puddles so reflections look mirror-like
    h_final, hff, hfa, hfb, height_out = _new_mix_float(nt)
    nt.links.new(puddle_mask.outputs["Value"], hff)
    nt.links.new(h2_out, hfa)
    nt.links.new(ripple_subtle.outputs["Result"], hfb)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.045
    nt.links.new(height_out, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.045
    nt.links.new(height_out, disp.inputs["Height"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def _build_sandbag_burlap_material(mat_name: str) -> bpy.types.Material:
    """Stacked wet burlap sandbags: micro-weave jute, pillowy courses, torn stitching & clay soak."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.35)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.08)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.32)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # 1. Stacked pillowed sandbag courses via staggered Brick texture in UV space
    bags = nt.nodes.new("ShaderNodeTexBrick")
    bags.offset = 0.5
    bags.squash = 1.0
    bags.inputs["Scale"].default_value = 1.0
    bags.inputs["Brick Width"].default_value = 0.58
    bags.inputs["Row Height"].default_value = 0.19
    bags.inputs["Mortar Size"].default_value = 0.042
    bags.inputs["Mortar Smooth"].default_value = 0.88
    bags.inputs["Color1"].default_value = (0.215, 0.165, 0.102, 1.0)  # Damp khaki burlap
    bags.inputs["Color2"].default_value = (0.145, 0.108, 0.068, 1.0)  # Mud-darkened burlap
    bags.inputs["Mortar"].default_value = (0.045, 0.025, 0.015, 1.0)  # Deep mud crevice seam
    nt.links.new(tc.outputs["UV"], bags.inputs["Vector"])

    # 2. Orthogonal cross-hatched burlap jute micro-weave
    weave_x = nt.nodes.new("ShaderNodeTexWave")
    weave_x.wave_type = "BANDS"
    weave_x.bands_direction = "X"
    weave_x.inputs["Scale"].default_value = 58.0
    weave_x.inputs["Distortion"].default_value = 1.6
    weave_x.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["UV"], weave_x.inputs["Vector"])

    weave_y = nt.nodes.new("ShaderNodeTexWave")
    weave_y.wave_type = "BANDS"
    weave_y.bands_direction = "Y"
    weave_y.inputs["Scale"].default_value = 58.0
    weave_y.inputs["Distortion"].default_value = 1.6
    weave_y.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["UV"], weave_y.inputs["Vector"])

    weave_mul = nt.nodes.new("ShaderNodeMath")
    weave_mul.operation = "MULTIPLY"
    nt.links.new(weave_x.outputs["Fac"], weave_mul.inputs[0])
    nt.links.new(weave_y.outputs["Fac"], weave_mul.inputs[1])

    # 3. Torn stitching & mud splatter blotches (world-space red-clay contamination)
    mud_noise = nt.nodes.new("ShaderNodeTexNoise")
    mud_noise.inputs["Scale"].default_value = 2.6
    mud_noise.inputs["Detail"].default_value = 8.0
    mud_noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], mud_noise.inputs["Vector"])

    mud_mask = nt.nodes.new("ShaderNodeMapRange")
    mud_mask.clamp = True
    mud_mask.interpolation_type = "SMOOTHSTEP"
    mud_mask.inputs["From Min"].default_value = 0.44
    mud_mask.inputs["From Max"].default_value = 0.68
    nt.links.new(mud_noise.outputs["Fac"], mud_mask.inputs["Value"])

    # Stitch tear lines along bag seams
    stitch_noise = nt.nodes.new("ShaderNodeTexNoise")
    stitch_noise.inputs["Scale"].default_value = 115.0
    stitch_noise.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["UV"], stitch_noise.inputs["Vector"])

    # Blend burlap bags with wet red-clay mud smears
    mix_col, cf, ca, cb, col_out = _new_mix_rgba(nt, blend_type="MIX")
    nt.links.new(mud_mask.outputs["Result"], cf)
    nt.links.new(bags.outputs["Color"], ca)
    cb.default_value = (0.075, 0.030, 0.015, 1.0)

    ao_col = _add_ao_multiply(nt, col_out, distance=0.45, strength=0.78)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    # Roughness: Ultra-matte jute burlap (0.86..0.95) vs damp mud stains (0.34)
    mix_r, rf, ra, rb, r_out = _new_mix_float(nt)
    nt.links.new(mud_mask.outputs["Result"], rf)
    ra.default_value = 0.90
    rb.default_value = 0.34
    nt.links.new(r_out, bsdf.inputs["Roughness"])

    # Pillow silhouette height (1 - mortar_fac) + burlap weave micro-bump
    inv_mortar = nt.nodes.new("ShaderNodeMath")
    inv_mortar.operation = "SUBTRACT"
    inv_mortar.inputs[0].default_value = 1.0
    nt.links.new(bags.outputs["Fac"], inv_mortar.inputs[1])

    h_comb, hcf, hca, hcb, h_out = _new_mix_float(nt)
    hcf.default_value = 0.24
    nt.links.new(inv_mortar.outputs["Value"], hca)
    nt.links.new(weave_mul.outputs["Value"], hcb)

    h_fine, hff, hfa, hfb, hf_out = _new_mix_float(nt)
    hff.default_value = 0.12
    nt.links.new(h_out, hfa)
    nt.links.new(stitch_noise.outputs["Fac"], hfb)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.80
    bump.inputs["Distance"].default_value = 0.032
    nt.links.new(hf_out, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.038
    nt.links.new(inv_mortar.outputs["Value"], disp.inputs["Height"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def _build_timber_wood_material(mat_name: str, variant: str = "Wood_Timber") -> bpy.types.Material:
    """Splintered charred dark timber grain, wet shoring logs, or weathered pine crates."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BUMP")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.48)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 8.5, 1.6)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    # Stretched splintered wood fibers
    grain = nt.nodes.new("ShaderNodeTexWave")
    grain.wave_type = "BANDS"
    grain.bands_direction = "X"
    grain.inputs["Scale"].default_value = 6.5
    grain.inputs["Distortion"].default_value = 7.5
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Detail Roughness"].default_value = 0.65
    nt.links.new(mapping.outputs["Vector"], grain.inputs["Vector"])

    splinter = nt.nodes.new("ShaderNodeTexNoise")
    splinter.noise_type = "RIDGED_MULTIFRACTAL"
    splinter.inputs["Scale"].default_value = 26.0
    splinter.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], splinter.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    if variant == "Wood_Thick":
        # Charred artillery-blasted hardwood & HERO_BANYAN_STUMP charcoal bark
        col_ramp.color_ramp.elements[0].position = 0.18
        col_ramp.color_ramp.elements[0].color = (0.014, 0.011, 0.010, 1.0)
        col_ramp.color_ramp.elements[1].position = 0.85
        col_ramp.color_ramp.elements[1].color = (0.068, 0.045, 0.032, 1.0)
        rough_range = (0.34, 0.78)
        coat_w = 0.30
        bump_str = 0.82
    elif variant == "Wood_Medium":
        # Weathered military pine crate / field phone table
        col_ramp.color_ramp.elements[0].position = 0.20
        col_ramp.color_ramp.elements[0].color = (0.095, 0.062, 0.034, 1.0)
        col_ramp.color_ramp.elements[1].position = 0.82
        col_ramp.color_ramp.elements[1].color = (0.215, 0.145, 0.082, 1.0)
        rough_range = (0.42, 0.68)
        coat_w = 0.18
        bump_str = 0.45
    else:
        # Wet dark tropical shoring timber logs & plank doors
        col_ramp.color_ramp.elements[0].position = 0.22
        col_ramp.color_ramp.elements[0].color = (0.042, 0.026, 0.016, 1.0)
        col_ramp.color_ramp.elements[1].position = 0.82
        col_ramp.color_ramp.elements[1].color = (0.135, 0.086, 0.050, 1.0)
        rough_range = (0.30, 0.64)
        coat_w = 0.32
        bump_str = 0.62

    nt.links.new(grain.outputs["Fac"], col_ramp.inputs["Fac"])
    ao_col = _add_ao_multiply(nt, col_ramp.outputs["Color"], distance=0.50, strength=0.75)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.15
    r_map.inputs["From Max"].default_value = 0.85
    r_map.inputs["To Min"].default_value = rough_range[0]
    r_map.inputs["To Max"].default_value = rough_range[1]
    nt.links.new(splinter.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat_w)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.12)

    # Combine wood grain + char alligator cracks for Wood_Thick
    h_mix, hf, ha, hb, h_out = _new_mix_float(nt)
    hf.default_value = 0.45
    nt.links.new(grain.outputs["Fac"], ha)
    nt.links.new(splinter.outputs["Fac"], hb)

    if variant == "Wood_Thick":
        char_crack = nt.nodes.new("ShaderNodeTexVoronoi")
        char_crack.feature = "DISTANCE_TO_EDGE"
        char_crack.inputs["Scale"].default_value = 18.0
        nt.links.new(tc.outputs["Object"], char_crack.inputs["Vector"])
        h_char, hcf, hca, hcb, h_final = _new_mix_float(nt)
        hcf.default_value = 0.42
        nt.links.new(h_out, hca)
        nt.links.new(char_crack.outputs["Distance"], hcb)
        height_socket = h_final
    else:
        height_socket = h_out

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.035
    nt.links.new(height_socket, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_colonial_brick_material(mat_name: str) -> bpy.types.Material:
    """Pitted weathered French colonial brick + spalled soot-streaked ochre lime plaster."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    _set_displacement_method(mat, "BOTH")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf_input(bsdf, ("Metallic",), 0.0)
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.45)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # 1. Exposed pitted French colonial red-clay masonry courses
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.24
    brick.inputs["Row Height"].default_value = 0.085
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Color1"].default_value = (0.185, 0.058, 0.032, 1.0)
    brick.inputs["Color2"].default_value = (0.095, 0.032, 0.019, 1.0)
    brick.inputs["Mortar"].default_value = (0.115, 0.105, 0.090, 1.0)
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])

    # 2. Spalling mask separating surviving colonial ochre plaster vs exposed brick patches
    spall_noise = nt.nodes.new("ShaderNodeTexNoise")
    spall_noise.inputs["Scale"].default_value = 1.45
    spall_noise.inputs["Detail"].default_value = 8.0
    spall_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], spall_noise.inputs["Vector"])

    plaster_mask = nt.nodes.new("ShaderNodeMapRange")
    plaster_mask.clamp = True
    plaster_mask.interpolation_type = "SMOOTHSTEP"
    plaster_mask.inputs["From Min"].default_value = 0.44
    plaster_mask.inputs["From Max"].default_value = 0.56
    nt.links.new(spall_noise.outputs["Fac"], plaster_mask.inputs["Value"])

    # 3. Damp soot-stained colonial ochre lime plaster color
    plaster_n = nt.nodes.new("ShaderNodeTexNoise")
    plaster_n.inputs["Scale"].default_value = 6.0
    plaster_n.inputs["Detail"].default_value = 9.0
    nt.links.new(geom.outputs["Position"], plaster_n.inputs["Vector"])

    plaster_ramp = nt.nodes.new("ShaderNodeValToRGB")
    plaster_ramp.color_ramp.elements[0].position = 0.20
    plaster_ramp.color_ramp.elements[0].color = (0.068, 0.052, 0.034, 1.0)  # Cordite soot stain
    plaster_ramp.color_ramp.elements[1].position = 0.78
    plaster_ramp.color_ramp.elements[1].color = (0.280, 0.205, 0.115, 1.0)  # Colonial ochre lime
    nt.links.new(plaster_n.outputs["Fac"], plaster_ramp.inputs["Fac"])

    mix_col, cf, ca, cb, col_out = _new_mix_rgba(nt, blend_type="MIX")
    nt.links.new(plaster_mask.outputs["Result"], cf)
    nt.links.new(brick.outputs["Color"], ca)
    nt.links.new(plaster_ramp.outputs["Color"], cb)

    # 4. Vertical rainwater seepage streaks (glossy damp trails inside Ham Ngam!)
    drip_map = nt.nodes.new("ShaderNodeMapping")
    drip_map.inputs["Scale"].default_value = (5.5, 5.5, 0.45)
    nt.links.new(geom.outputs["Position"], drip_map.inputs["Vector"])

    drip_n = nt.nodes.new("ShaderNodeTexNoise")
    drip_n.inputs["Scale"].default_value = 1.6
    drip_n.inputs["Detail"].default_value = 6.0
    nt.links.new(drip_map.outputs["Vector"], drip_n.inputs["Vector"])

    drip_wet = nt.nodes.new("ShaderNodeMapRange")
    drip_wet.clamp = True
    drip_wet.inputs["From Min"].default_value = 0.52
    drip_wet.inputs["From Max"].default_value = 0.76
    nt.links.new(drip_n.outputs["Fac"], drip_wet.inputs["Value"])

    # Darken wet seepage streaks
    mix_drip, df, da, db, d_out = _new_mix_rgba(nt, blend_type="MULTIPLY")
    nt.links.new(drip_wet.outputs["Result"], df)
    nt.links.new(col_out, da)
    db.default_value = (0.48, 0.46, 0.44, 1.0)

    ao_col = _add_ao_multiply(nt, d_out, distance=0.65, strength=0.80)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    # Roughness: Dry dusty brick/plaster (0.76) -> Wet rain seepage streak (0.22!)
    r_mix, rf, ra, rb, r_out = _new_mix_float(nt)
    nt.links.new(drip_wet.outputs["Result"], rf)
    ra.default_value = 0.76
    rb.default_value = 0.22
    nt.links.new(r_out, bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        nt.links.new(drip_wet.outputs["Result"], bsdf.inputs["Coat Weight"])
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.10)

    # Multi-layer pitted masonry + mortar recess + plaster lip step bump
    pit_n = nt.nodes.new("ShaderNodeTexNoise")
    pit_n.inputs["Scale"].default_value = 34.0
    pit_n.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], pit_n.inputs["Vector"])

    inv_mortar = nt.nodes.new("ShaderNodeMath")
    inv_mortar.operation = "SUBTRACT"
    inv_mortar.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv_mortar.inputs[1])

    brick_h, bhf, bha, bhb, brick_h_out = _new_mix_float(nt)
    bhf.default_value = 0.30
    nt.links.new(inv_mortar.outputs["Value"], bha)
    nt.links.new(pit_n.outputs["Fac"], bhb)

    # Raised plaster slab over recessed exposed brick
    surf_h, shf, sha, shb, surf_h_out = _new_mix_float(nt)
    nt.links.new(plaster_mask.outputs["Result"], shf)
    nt.links.new(brick_h_out, sha)
    shb.default_value = 0.92

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.78
    bump.inputs["Distance"].default_value = 0.032
    nt.links.new(surf_h_out, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.018
    nt.links.new(surf_h_out, disp.inputs["Height"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def _build_metal_or_concrete_material(mat_name: str, is_metal: bool) -> bpy.types.Material:
    """Fallback weathered corrugated iron or damp board-formed bunker concrete."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    if is_metal:
        _set_bsdf_input(bsdf, ("Base Color",), (0.16, 0.13, 0.11, 1.0))
        _set_bsdf_input(bsdf, ("Metallic",), 0.75)
        _set_bsdf_input(bsdf, ("Roughness",), 0.40)
        _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    else:
        _set_bsdf_input(bsdf, ("Base Color",), (0.15, 0.16, 0.15, 1.0))
        _set_bsdf_input(bsdf, ("Metallic",), 0.0)
        _set_bsdf_input(bsdf, ("Roughness",), 0.58)
        _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.18)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_or_create_photoreal_material(
    material_tag: str, cache: Dict[str, bpy.types.Material]
) -> bpy.types.Material:
    mat_name = f"M_P54_{material_tag}"
    if mat_name in cache:
        return cache[mat_name]

    family = _canonical_material_family(material_tag)
    if family == "Clay_Mud":
        mat = _build_clay_mud_material(mat_name)
    elif family == "Sandbag_Wet":
        mat = _build_sandbag_burlap_material(mat_name)
    elif family in ("Wood_Timber", "Wood_Thick", "Wood_Medium"):
        mat = _build_timber_wood_material(mat_name, variant=family)
    elif family == "Brick_Masonry":
        mat = _build_colonial_brick_material(mat_name)
    elif family == "CorrugatedIron":
        mat = _build_metal_or_concrete_material(mat_name, is_metal=True)
    else:
        mat = _build_metal_or_concrete_material(mat_name, is_metal=False)

    cache[mat_name] = mat
    return mat


# ---------------------------------------------------------------------------
# 6. Build Clean 155-Primitive Hill A1 Greybox (cm -> m + World-Scale UVs)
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
    blockout: dict, mat_cache: Dict[str, bpy.types.Material]
) -> List[bpy.types.Object]:
    """Instantiate all 155 primitives from blockout-coordinates.json into Act collections."""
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
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=32,
                radius1=r1,
                radius2=r2,
                depth=max(0.05, sz),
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
        obj.scale = (1.0, 1.0, 1.0)

        obj["p54_id"] = prim_id
        obj["p54_role"] = role
        obj["p54_material_tag"] = mat_tag
        obj["p54_act"] = act

        mat = get_or_create_photoreal_material(mat_tag, mat_cache)
        obj.data.materials.append(mat)

        act_collections.get(act, root_col).objects.link(obj)
        created_meshes.append(obj)

    print(
        f"[Project54] Built {len(created_meshes)} Hill A1 primitives across "
        f"{len(mat_cache)} procedural photoreal PBR materials."
    )
    return created_meshes


# ---------------------------------------------------------------------------
# 7. Clean UE5-Ready Export (.GLB + .FBX) BEFORE Look-Dev Subdivision/Fog
# ---------------------------------------------------------------------------
def export_ue5_greybox(
    mesh_objects: List[bpy.types.Object], exports_dir: Path
) -> Tuple[Path, Path]:
    """Export strictly the 155 canonical Hill A1 meshes as clean UE5-ready .glb & .fbx."""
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
    print(f"[Project54] Exported UE5 GLB: {glb_path} ({glb_path.stat().st_size / 1024:.1f} KB)")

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
    print(f"[Project54] Exported UE5 FBX: {fbx_path} ({fbx_path.stat().st_size / 1024:.1f} KB)")

    bpy.ops.object.select_all(action="DESELECT")
    return glb_path, fbx_path


# ---------------------------------------------------------------------------
# 8. Photoreal Look-Dev Geometry Pass (Post-Export Render-Only Enhancement)
# ---------------------------------------------------------------------------
def apply_photoreal_lookdev_detail(
    mesh_objects: List[bpy.types.Object],
    mat_cache: Dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """
    Upgrade exported greybox meshes with organic bevels, mud displacement,
    artillery-shattered Banyan stump, volumetric mist domain & 1954 hero silhouettes.
    Runs strictly AFTER UE5 .glb/.fbx export!
    """
    scene = bpy.context.scene
    tex_mud_disp = bpy.data.textures.new("Tex_HillA1_MudDisplace", type="CLOUDS")
    tex_mud_disp.noise_scale = 0.75
    tex_mud_disp.noise_depth = 5

    tex_stump_disp = bpy.data.textures.new("Tex_HillA1_BanyanShatter", type="CLOUDS")
    tex_stump_disp.noise_scale = 0.35
    tex_stump_disp.noise_depth = 6

    for obj in mesh_objects:
        role = str(obj.get("p54_role", ""))
        mat_tag = str(obj.get("p54_material_tag", ""))
        pid = str(obj.get("p54_id", ""))

        if pid == "A3_Hero_BanyanStump":
            # Sculpt dramatic artillery-sheared trunk silhouette
            sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 3
            sub.render_levels = 3
            disp = obj.modifiers.new("LookDev_BanyanDisplace", "DISPLACE")
            disp.texture = tex_stump_disp
            disp.texture_coords = "GLOBAL"
            disp.strength = 0.24
            disp.mid_level = 0.5
            for p in obj.data.polygons:
                p.use_smooth = True
            continue

        if mat_tag == "Sandbag_Wet":
            # Rounded pillowy sandbag edges that catch wet parachute flare rims
            bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
            bev.width = 0.048
            bev.segments = 3
            bev.use_clamp_overlap = True
            sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = 2
            sub.render_levels = 2
            for p in obj.data.polygons:
                p.use_smooth = True

        elif mat_tag == "Clay_Mud":
            # Organic mud lumps on mounds/berms/walls; subtle micro-unevenness on floors
            if role in ("low_cover_mud_mound", "trench_berm_base"):
                bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
                bev.width = 0.14
                bev.segments = 3
                bev.use_clamp_overlap = True
                sub = obj.modifiers.new("LookDev_Subsurf", "SUBSURF")
                sub.subdivision_type = "SIMPLE"
                sub.levels = 3
                sub.render_levels = 3
                disp = obj.modifiers.new("LookDev_MudDisp", "DISPLACE")
                disp.texture = tex_mud_disp
                disp.texture_coords = "GLOBAL"
                disp.strength = 0.09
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
                # Conservative amplitude on trench walls/floors preserves exact 142cm AGL & clear sightlines
                disp.strength = 0.032 if role == "trench_wall_clay" else 0.018
                for p in obj.data.polygons:
                    p.use_smooth = True

        elif mat_tag in ("Wood_Timber", "Wood_Thick", "Wood_Medium", "Brick_Masonry"):
            bev = obj.modifiers.new("LookDev_Bevel", "BEVEL")
            bev.width = 0.016 if mat_tag != "Brick_Masonry" else 0.012
            bev.segments = 2
            bev.use_clamp_overlap = True

    # --- Non-Exported Atmospheric & 1954 Historical Silhouette Backdrop ---
    bg_col = bpy.data.collections.new("LookDev_PhotorealBackdrop")
    scene.collection.children.link(bg_col)

    # 1. Valley Ground Skirt (prevents empty void around Hill A1 slopes)
    bm_skirt = bmesh.new()
    bmesh.ops.create_grid(bm_skirt, x_segments=32, y_segments=32, size=260.0)
    _apply_box_uvs(bm_skirt)
    skirt_mesh = bpy.data.meshes.new("SM_LookDev_ValleySkirt")
    bm_skirt.to_mesh(skirt_mesh)
    bm_skirt.free()
    skirt_obj = bpy.data.objects.new("LookDev_ValleyFloorSkirt", skirt_mesh)
    skirt_obj.location = (70.0, 42.5, 0.45)
    skirt_obj.data.materials.append(get_or_create_photoreal_material("Clay_Mud", mat_cache))
    bg_col.objects.link(skirt_obj)

    # 2. Distant Misty Muong Thanh Mountain Ridges (beyond X = 165m for Act 4 Dawn Vista)
    bm_ridge = bmesh.new()
    bmesh.ops.create_grid(bm_ridge, x_segments=28, y_segments=48, size=1.0)
    for v in bm_ridge.verts:
        wx = v.co.x * 95.0
        wy = v.co.y * 280.0
        ridge_h = (
            18.0
            + 14.0 * math.sin(wy * 0.035 + 0.7) * math.cos(wx * 0.04)
            + 7.5 * math.sin(wy * 0.085 - wx * 0.05)
        )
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

    # 3. Hanging Sodium-Amber 2600K Parachute Flare Cores + Silk Canopies (Acts 1, 2, 3)
    mat_flare_core = bpy.data.materials.new("M_LookDev_FlareCore2600K")
    mat_flare_core.use_nodes = True
    nt_fc = mat_flare_core.node_tree
    nt_fc.nodes.clear()
    em_fc = nt_fc.nodes.new("ShaderNodeEmission")
    em_fc.inputs["Color"].default_value = (1.0, 0.60, 0.20, 1.0)
    em_fc.inputs["Strength"].default_value = 95.0
    out_fc = nt_fc.nodes.new("ShaderNodeOutputMaterial")
    nt_fc.links.new(em_fc.outputs["Emission"], out_fc.inputs["Surface"])

    mat_silk = bpy.data.materials.new("M_LookDev_FlareSilk")
    mat_silk.use_nodes = True
    bsdf_s = mat_silk.node_tree.nodes.get("Principled BSDF")
    if bsdf_s is not None:
        _set_bsdf_input(bsdf_s, ("Base Color",), (0.72, 0.66, 0.56, 1.0))
        _set_bsdf_input(bsdf_s, ("Roughness",), 0.78)
        _set_bsdf_input(bsdf_s, ("Subsurface Weight",), 0.55)

    for idx, (fx, fy, fz) in enumerate(((24.5, 42.5, 11.2), (47.5, 48.0, 13.0), (89.5, 59.5, 17.5)), 1):
        bm_f = bmesh.new()
        bmesh.ops.create_uvsphere(bm_f, u_segments=12, v_segments=8, radius=0.14)
        mf = bpy.data.meshes.new(f"SM_LookDev_FlareCore_{idx}")
        bm_f.to_mesh(mf)
        bm_f.free()
        fo = bpy.data.objects.new(f"LookDev_FlareCore_{idx}", mf)
        fo.location = (fx, fy, fz)
        fo.data.materials.append(mat_flare_core)
        bg_col.objects.link(fo)

        # Translucent silk flare parachute dome 1.2m above burning magnesium core
        bm_c = bmesh.new()
        bmesh.ops.create_cone(
            bm_c, cap_ends=False, segments=16, radius1=0.75, radius2=0.12, depth=0.55
        )
        mc = bpy.data.meshes.new(f"SM_LookDev_FlareChute_{idx}")
        bm_c.to_mesh(mc)
        bm_c.free()
        co = bpy.data.objects.new(f"LookDev_FlareChute_{idx}", mc)
        co.location = (fx, fy, fz + 1.25)
        co.data.materials.append(mat_silk)
        bg_col.objects.link(co)

    # 4. Act 4 Western Summit Crimson Victory Flag Landmark (at OBJ_ACT4_SUMMIT_FLAG)
    bm_pole = bmesh.new()
    bmesh.ops.create_cone(bm_pole, cap_ends=True, segments=10, radius1=0.04, radius2=0.03, depth=3.6)
    m_pole = bpy.data.meshes.new("SM_LookDev_FlagPole")
    bm_pole.to_mesh(m_pole)
    bm_pole.free()
    o_pole = bpy.data.objects.new("LookDev_SummitFlagPole", m_pole)
    o_pole.location = (131.0, 43.0, 15.8)
    o_pole.data.materials.append(get_or_create_photoreal_material("Wood_Timber", mat_cache))
    bg_col.objects.link(o_pole)

    bm_flag = bmesh.new()
    bmesh.ops.create_grid(bm_flag, x_segments=12, y_segments=6, size=1.0)
    for v in bm_flag.verts:
        u = (v.co.x + 1.0) * 0.5  # [0..1] along flag length
        v.co = Vector((u * 1.35, 0.08 * math.sin(u * 6.5), v.co.y * 0.45))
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
        _set_bsdf_input(bsdf_fl, ("Base Color",), (0.38, 0.022, 0.018, 1.0))  # Rain-wet #A81E1E
        _set_bsdf_input(bsdf_fl, ("Roughness",), 0.72)
    o_flag.data.materials.append(mat_flag)
    bg_col.objects.link(o_flag)

    # 5. Height-Stratified Volumetric Rolling Ground Mist & Cordite Smoke Domain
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
    v_princ.inputs["Anisotropy"].default_value = 0.68  # Crisp forward-scatter flare halos!
    v_princ.inputs["Emission Strength"].default_value = 0.0

    geom_v = nt_v.nodes.new("ShaderNodeNewGeometry")
    sep_v = nt_v.nodes.new("ShaderNodeSeparateXYZ")
    nt_v.links.new(geom_v.outputs["Position"], sep_v.inputs["Vector"])

    # Height attenuation: denser mist near wet trench/crater ground, fading gracefully above
    h_fade = nt_v.nodes.new("ShaderNodeMapRange")
    h_fade.name = "P54_MistHeightFade"
    h_fade.clamp = True
    h_fade.inputs["From Min"].default_value = 1.5
    h_fade.inputs["From Max"].default_value = 14.0
    h_fade.inputs["To Min"].default_value = 1.0
    h_fade.inputs["To Max"].default_value = 0.12
    nt_v.links.new(sep_v.outputs["Z"], h_fade.inputs["Value"])

    # Swirling 3D rolling mist + cordite smoke billows
    v_noise = nt_v.nodes.new("ShaderNodeTexNoise")
    v_noise.inputs["Scale"].default_value = 0.14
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
    mul_dens.inputs[1].default_value = 0.018
    nt_v.links.new(mul_shape.outputs["Value"], mul_dens.inputs[0])

    nt_v.links.new(mul_dens.outputs["Value"], v_princ.inputs["Density"])
    nt_v.links.new(v_princ.outputs["Volume"], v_out.inputs["Volume"])
    vol_obj.data.materials.append(mat_vol)
    bg_col.objects.link(vol_obj)

    print("[Project54] Photoreal look-dev detail, volumetric mist & 1954 hero silhouettes ready.")
    return vol_obj


def _update_volumetric_mist(
    vol_obj: bpy.types.Object, density: float, color_rgba: Tuple[float, float, float, float], base_z: float
) -> None:
    """Tune rolling ground mist & cordite density per Act camera."""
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
# 9. Blender 4.2 Compositor — 1954 Bodycam Raw Lens Post-Process
#    Replicates bodycam-1954-raw-lens.hlsl:
#      1. Harsh Auto-Exposure Optical Glare / Halation
#      2. Brown-Conrady 16mm Fisheye Barrel Distortion + Radial RGB Dispersion (use_fit=True)
#      3. Shadow-Weighted High-ISO 1954 Film Grain
#      4. Physical Optical Barrel Vignette + Honest Cool Monsoon Grade (NO sepia/REC!)
# ---------------------------------------------------------------------------
def setup_bodycam_compositor(distortion_strength: float = 0.65) -> Dict[str, bpy.types.Node]:
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    S = max(0.0, min(1.0, float(distortion_strength)))

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-900, 0)

    # 1. Optical Auto-Exposure Glare / Fog Glow (blooms 2600K flares, muzzle flash & dawn doorway)
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.name = "P54_BodycamGlare"
    glare.location = (-660, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.00
    glare.mix = -0.32
    glare.size = 7
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # 2. Brown-Conrady 16mm Barrel Fisheye + Subtle Edge Radial RGB Chromatic Dispersion
    #    use_fit=True mirrors our HLSL zoomComp -> ZERO black corners!
    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.name = "P54_BodycamLensDist"
    lens.location = (-420, 0)
    lens.use_fit = True
    lens.use_projector = False
    lens.inputs["Distort"].default_value = 0.22 * S      # ~0.143 at S=0.65 (authentic 16mm barrel)
    lens.inputs["Dispersion"].default_value = 0.026 * S  # ~0.017 at S=0.65 (sharp center, prism rim)
    nt.links.new(glare.outputs["Image"], lens.inputs["Image"])

    # 3. Shadow-Weighted High-ISO 1954 Film Grain (stronger in EV -2.0 darks, clean in dawn mist)
    luma = nt.nodes.new("CompositorNodeRGBToBW")
    luma.location = (-420, -240)
    nt.links.new(lens.outputs["Image"], luma.inputs["Image"])

    inv_luma = nt.nodes.new("CompositorNodeMath")
    inv_luma.operation = "SUBTRACT"
    inv_luma.use_clamp = True
    inv_luma.inputs[0].default_value = 1.0
    inv_luma.location = (-220, -240)
    nt.links.new(luma.outputs["Val"], inv_luma.inputs[1])

    shadow_pow = nt.nodes.new("CompositorNodeMath")
    shadow_pow.operation = "POWER"
    shadow_pow.use_clamp = True
    shadow_pow.inputs[1].default_value = 1.6
    shadow_pow.location = (-40, -240)
    nt.links.new(inv_luma.outputs["Value"], shadow_pow.inputs[0])

    grain_weight = nt.nodes.new("CompositorNodeMath")
    grain_weight.operation = "MULTIPLY"
    grain_weight.inputs[1].default_value = 0.13  # Authentic film grain weight
    grain_weight.location = (140, -240)
    nt.links.new(shadow_pow.outputs["Value"], grain_weight.inputs[0])

    grain_tex = bpy.data.textures.new("Tex_Bodycam1954FilmGrain", type="NOISE")
    tex_node = nt.nodes.new("CompositorNodeTexture")
    tex_node.texture = grain_tex
    tex_node.location = (-220, -440)

    grain_mix = nt.nodes.new("CompositorNodeMixRGB")
    grain_mix.blend_type = "OVERLAY"
    grain_mix.location = (220, 0)
    nt.links.new(grain_weight.outputs["Value"], grain_mix.inputs["Fac"])
    nt.links.new(lens.outputs["Image"], grain_mix.inputs[1])
    nt.links.new(tex_node.outputs["Color"], grain_mix.inputs[2])

    # 4. Physical Wide-Angle Optical Barrel Vignette
    ellipse = nt.nodes.new("CompositorNodeEllipseMask")
    ellipse.location = (-40, 260)
    ellipse.width = 0.88
    ellipse.height = 0.82
    ellipse.mask_type = "ADD"

    vig_blur = nt.nodes.new("CompositorNodeBlur")
    vig_blur.location = (160, 260)
    vig_blur.filter_type = "GAUSS"
    vig_blur.use_relative = False
    vig_blur.size_x = 280
    vig_blur.size_y = 280
    nt.links.new(ellipse.outputs["Mask"], vig_blur.inputs["Image"])

    vig_mix = nt.nodes.new("CompositorNodeMixRGB")
    vig_mix.blend_type = "MULTIPLY"
    vig_mix.inputs["Fac"].default_value = 0.36 + 0.16 * S  # ~0.46 physical vignette depth
    vig_mix.location = (440, 0)
    nt.links.new(grain_mix.outputs["Image"], vig_mix.inputs[1])
    nt.links.new(vig_blur.outputs["Image"], vig_mix.inputs[2])

    # 5. Subtle Gritty Monsoon Color Balance (Honest Linear Color — ZERO Sepia/B&W!)
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (660, 0)
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.985, 0.992, 1.006)
    cb.gamma = (0.995, 1.000, 1.005)
    cb.gain = (1.03, 1.02, 1.01)
    nt.links.new(vig_mix.outputs["Image"], cb.inputs["Image"])

    comp = nt.nodes.new("CompositorNodeComposite")
    comp.location = (900, 0)
    nt.links.new(cb.outputs["Image"], comp.inputs["Image"])

    print(
        f"[Project54] Enabled 1954 Bodycam Raw Lens Compositor "
        f"(DistortionStrength={S:.2f}, Distort={0.22 * S:.3f}, Dispersion={0.026 * S:.3f}, Zero Black Corners)."
    )
    return {"glare": glare, "lens": lens}


# ---------------------------------------------------------------------------
# 10. Per-Act Look-Dev Lighting & 16mm Wide-Angle Bodycam Renderer
# ---------------------------------------------------------------------------
def _set_world_background(color_rgba: Tuple[float, float, float, float], strength: float) -> None:
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World_HillA1")
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = color_rgba
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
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
    cam_data.sensor_width = 36.0  # 16mm on 36mm full-frame ~= 96.7 deg HFOV
    cam_data.clip_start = 0.05
    cam_data.clip_end = 600.0

    # Subtle authentic 16mm wide-angle Depth of Field (deep hyperfocal clarity!)
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = float(cam_spec.get("dof_distance_m", 10.0))
    cam_data.dof.aperture_fstop = float(cam_spec.get("dof_fstop", 4.0))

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
    comp_nodes: Dict[str, bpy.types.Node],
) -> List[Dict[str, object]]:
    renders_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    cam_col = bpy.data.collections.new("LookDev_Cameras")
    scene.collection.children.link(cam_col)
    light_col = bpy.data.collections.new("LookDev_ShotLights")
    scene.collection.children.link(light_col)

    results: List[Dict[str, object]] = []
    for spec in LOOKDEV_CAMERAS:
        t0 = time.time()
        cam_obj = _create_bodycam_camera(spec, cam_col)
        scene.camera = cam_obj
        scene.view_settings.exposure = spec.get("exposure", 0.0)
        _set_world_background(spec["world_color"], spec["world_strength"])
        _update_volumetric_mist(
            vol_obj,
            density=spec.get("mist_density", 0.018),
            color_rgba=spec.get("mist_color", (0.55, 0.52, 0.48, 1.0)),
            base_z=spec.get("mist_base_z", 1.5),
        )
        if "glare" in comp_nodes:
            comp_nodes["glare"].threshold = spec.get("glare_threshold", 1.0)

        shot_lights = _spawn_shot_lights(spec["lights"], light_col)

        out_png = renders_dir / f"{spec['name']}.png"
        scene.render.filepath = str(out_png)
        print(f"[Project54] Rendering PHOTOREAL {spec['name']} ({spec['title']}) -> {out_png}")
        bpy.ops.render.render(write_still=True)

        elapsed = round(time.time() - t0, 2)
        results.append({
            "camera": spec["name"],
            "title": spec["title"],
            "act": spec["act"],
            "focal_mm": spec["focal_mm"],
            "agl_cm": 142.0,
            "location_m": list(spec["location_m"]),
            "target_m": list(spec["target_m"]),
            "output_png": str(out_png),
            "render_seconds": elapsed,
        })
        print(f"[Project54] Completed {spec['name']} in {elapsed:.2f}s")

        for lobj in shot_lights:
            ldata = lobj.data
            bpy.data.objects.remove(lobj, do_unlink=True)
            bpy.data.lights.remove(ldata, do_unlink=True)

    return results


# ---------------------------------------------------------------------------
# 11. Main Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    t_start = time.time()
    args = parse_args()
    input_path = resolve_input_json(args.input)
    output_dir = Path(args.output_dir)
    exports_dir = output_dir / "exports"
    renders_dir = output_dir / "renders"

    print(f"[Project54] Loading blockout JSON: {input_path}")
    with input_path.open("r", encoding="utf-8") as fh:
        blockout = json.load(fh)

    primitives_count = len(blockout.get("primitives", []))
    zones_count = len(blockout.get("lighting_zones", []))
    print(
        f"[Project54] Map: {blockout.get('map_name')} | "
        f"Primitives: {primitives_count} | Lighting Zones: {zones_count}"
    )

    reset_scene()
    detected_gpus = configure_cycles_dual_t4(args.samples, args.width, args.height)

    mat_cache: Dict[str, bpy.types.Material] = {}
    mesh_objects = build_hill_a1_greybox(blockout, mat_cache)

    # Export clean UE5-ready greybox FIRST (exact 155 primitives, clean topology, zero fog bloat)
    glb_path, fbx_path = export_ue5_greybox(mesh_objects, exports_dir)

    render_results: List[Dict[str, object]] = []
    if not args.skip_render:
        vol_obj = apply_photoreal_lookdev_detail(mesh_objects, mat_cache)
        comp_nodes = setup_bodycam_compositor(distortion_strength=args.distortion)
        render_results = render_photoreal_lookdev_cameras(renders_dir, vol_obj, comp_nodes)
    else:
        print("[Project54] --skip-render set; skipped Cycles photoreal look-dev rendering.")

    manifest = {
        "project": "Project: 54 — Hill A1 (Eliane 2, 1954) Photoreal Bodycam Look-Dev",
        "pipeline_mode": "photoreal_bodycam_lookdev_v2",
        "blender_version": bpy.app.version_string,
        "input_json": str(input_path),
        "primitives_built": len(mesh_objects),
        "lighting_zones_count": zones_count,
        "cuda_gpus_detected": detected_gpus,
        "compositor_distortion_strength": args.distortion,
        "exports": {
            "glb": str(glb_path),
            "fbx": str(fbx_path),
        },
        "renders": render_results,
        "total_elapsed_seconds": round(time.time() - t_start, 2),
    }

    manifest_path = output_dir / "hill_a1_pipeline_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    print(f"[Project54] DONE in {manifest['total_elapsed_seconds']:.2f}s | Manifest: {manifest_path}")
    print("[Project54] REMINDER: Click 'Stop Session' on Kaggle after downloading outputs to save your 30 hrs/week GPU quota!")


if __name__ == "__main__":
    main()
