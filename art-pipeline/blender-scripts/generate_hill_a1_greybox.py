#!/usr/bin/env python3
"""
Project: 54 — Hill A1 (Eliane 2, 1954) Headless Blender 4.2.3+ Cloud GPU Pipeline
Owner: photoreal-tech-artist (MythForge Interactive)

Executes cleanly on Kaggle Cloud GPU (NVIDIA T4 x2, 30 hrs/week free) with 0 MB local overhead:
  blender -b --factory-startup -P generate_hill_a1_greybox.py -- \
      --input /kaggle/working/blockout-coordinates.json \
      --output-dir /kaggle/working \
      --samples 64 --width 1920 --height 1080

Pipeline Stages:
  1. Parses design/levels/blockout-coordinates.json (106 primitives + 10 lighting zones).
  2. Converts UE5 centimeters -> Blender meters (/ 100.0) with clean world-scale box/cylindrical UVs.
  3. Builds color-coded, wet-bumped PBR preview materials mapped by material_tag
     (supports all JSON tags: Clay_Mud, Sandbag_Wet, Wood_Timber, Wood_Thick, Wood_Medium,
      Brick_Masonry + canonical tags: WetMudSandbag, Wood, ColonialBrick, BunkerConcrete, CorrugatedIron).
  4. Auto-configures Cycles CUDA across BOTH NVIDIA T4 GPUs (with safe CPU fallback).
  5. Exports UE5-ready hill_a1_greybox.glb & hill_a1_greybox.fbx into <output-dir>/exports/.
  6. Renders 4 iconic 16mm wide-angle Bodycam look-dev frames (Act 1 Trench, Act 2 Pillbox Breach,
     Act 3 960kg Crater, Act 4 Dawn Crest) into <output-dir>/renders/.
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------------------
# 1. Color-Coded 1954 Hill A1 PBR Material Presets (Linear-Safe RGBA)
# ---------------------------------------------------------------------------
# Supports BOTH exact tags in blockout-coordinates.json AND canonical studio tags.
MATERIAL_PRESETS: Dict[str, Dict[str, float]] = {
    # Exact tags currently used in design/levels/blockout-coordinates.json
    "Clay_Mud": {
        "color": (0.145, 0.055, 0.028, 1.0),  # Saturated NW Vietnam red-ochre laterite clay
        "roughness": 0.28,
        "metallic": 0.00,
        "coat": 0.45,
        "noise_scale": 5.5,
        "bump_strength": 0.35,
    },
    "Sandbag_Wet": {
        "color": (0.215, 0.165, 0.105, 1.0),  # Rain-soaked coarse jute burlap
        "roughness": 0.84,
        "metallic": 0.00,
        "coat": 0.05,
        "noise_scale": 14.0,
        "bump_strength": 0.40,
    },
    "Wood_Timber": {
        "color": (0.110, 0.072, 0.045, 1.0),  # Wet tropical shoring hardwood logs & plank doors
        "roughness": 0.52,
        "metallic": 0.00,
        "coat": 0.20,
        "noise_scale": 9.0,
        "bump_strength": 0.30,
    },
    "Wood_Thick": {
        "color": (0.048, 0.038, 0.032, 1.0),  # Charred bunker lintels & HERO_BANYAN_STUMP charcoal wood
        "roughness": 0.62,
        "metallic": 0.00,
        "coat": 0.15,
        "noise_scale": 11.0,
        "bump_strength": 0.45,
    },
    "Wood_Medium": {
        "color": (0.195, 0.132, 0.074, 1.0),  # Weathered pine ammo crates / command table
        "roughness": 0.56,
        "metallic": 0.00,
        "coat": 0.12,
        "noise_scale": 10.0,
        "bump_strength": 0.22,
    },
    "Brick_Masonry": {
        "color": (0.285, 0.185, 0.115, 1.0),  # Faded colonial ochre lime plaster over red clay brick
        "roughness": 0.68,
        "metallic": 0.00,
        "coat": 0.10,
        "noise_scale": 7.5,
        "bump_strength": 0.38,
    },
    # Canonical taxonomy aliases / future expansion tags
    "WetMudSandbag": {
        "color": (0.185, 0.135, 0.085, 1.0),
        "roughness": 0.78,
        "metallic": 0.00,
        "coat": 0.12,
        "noise_scale": 12.0,
        "bump_strength": 0.38,
    },
    "Wood": {
        "color": (0.125, 0.082, 0.050, 1.0),
        "roughness": 0.54,
        "metallic": 0.00,
        "coat": 0.18,
        "noise_scale": 9.0,
        "bump_strength": 0.28,
    },
    "Wood_Thin": {
        "color": (0.220, 0.165, 0.090, 1.0),  # Split wet bamboo stakes / duckboards
        "roughness": 0.48,
        "metallic": 0.00,
        "coat": 0.25,
        "noise_scale": 13.0,
        "bump_strength": 0.26,
    },
    "ColonialBrick": {
        "color": (0.290, 0.170, 0.105, 1.0),
        "roughness": 0.68,
        "metallic": 0.00,
        "coat": 0.10,
        "noise_scale": 8.0,
        "bump_strength": 0.36,
    },
    "BunkerConcrete": {
        "color": (0.165, 0.172, 0.168, 1.0),  # Cold damp board-formed bunker concrete
        "roughness": 0.58,
        "metallic": 0.00,
        "coat": 0.12,
        "noise_scale": 6.5,
        "bump_strength": 0.32,
    },
    "CorrugatedIron": {
        "color": (0.180, 0.145, 0.120, 1.0),  # Rusted wet galvanized corrugated roof sheets
        "roughness": 0.42,
        "metallic": 0.72,
        "coat": 0.28,
        "noise_scale": 16.0,
        "bump_strength": 0.25,
    },
    "Corrugated_Steel": {
        "color": (0.180, 0.145, 0.120, 1.0),
        "roughness": 0.42,
        "metallic": 0.72,
        "coat": 0.28,
        "noise_scale": 16.0,
        "bump_strength": 0.25,
    },
    "DefaultGreybox": {
        "color": (0.25, 0.25, 0.25, 1.0),
        "roughness": 0.65,
        "metallic": 0.00,
        "coat": 0.00,
        "noise_scale": 6.0,
        "bump_strength": 0.15,
    },
}


# ---------------------------------------------------------------------------
# 2. 4 Iconic 16mm Wide-Angle Bodycam Look-Dev Cameras (Meters, Verified Clear)
# ---------------------------------------------------------------------------
LOOKDEV_CAMERAS = [
    {
        "name": "cam01_act1_trench",
        "title": "Act 1: Staging Zigzag Trench -> Fire Bay 1 (EV -1.5 / Flare +2.5)",
        "act": 1,
        "location_m": (10.50, 41.00, 2.67),  # Inside 195cm trench at 142cm chest-cam height
        "target_m": (23.25, 41.00, 2.85),    # Unobstructed sightline down Leg2 to Fire Bay 1 sandbags
        "roll_deg": -1.4,                    # Raw correspondent harness tilt
        "focal_mm": 16.0,
        "world_color": (0.014, 0.022, 0.042, 1.0),
        "world_strength": 0.40,
        "exposure": 0.35,
        "lights": [
            # Overhead swaying sodium-amber magnesium parachute flare above Fire Bay 1
            {"type": "POINT", "name": "L_Act1_FlareMain", "loc": (24.5, 42.5, 11.5),
             "color": (1.0, 0.72, 0.38), "energy": 95000.0, "radius": 0.65},
            # Subtle cool rain-sky bounce along jump-off corridor
            {"type": "POINT", "name": "L_Act1_RainFill", "loc": (12.0, 41.0, 5.2),
             "color": (0.45, 0.62, 0.90), "energy": 3200.0, "radius": 1.2},
            # Distant pillbox uphill flare wash
            {"type": "POINT", "name": "L_Act1_UphillGlow", "loc": (45.0, 43.0, 15.0),
             "color": (1.0, 0.65, 0.30), "energy": 140000.0, "radius": 1.0},
        ],
    },
    {
        "name": "cam02_act2_pillbox_breach",
        "title": "Act 2: Outpost Pillbox Breach — 90x35cm Firing Slit (EV +2.5 -> -2.0)",
        "act": 2,
        "location_m": (43.50, 45.00, 5.92),  # Crater slope at chest-cam height (+1.42m above upper slope)
        "target_m": (52.25, 43.00, 6.25),    # Aimed directly into East 90x35cm Pillbox Firing Slit
        "roll_deg": 1.6,
        "focal_mm": 16.0,
        "world_color": (0.016, 0.025, 0.045, 1.0),
        "world_strength": 0.45,
        "exposure": 0.25,
        "lights": [
            # Magnesium parachute flare raking mud crater covers and wet pillbox burlap
            {"type": "POINT", "name": "L_Act2_FlareSlope", "loc": (46.5, 47.0, 13.5),
             "color": (1.0, 0.78, 0.46), "energy": 120000.0, "radius": 0.75},
            # Fiery muzzle / interior amber glow spilling through the 90x35cm slit
            {"type": "POINT", "name": "L_Act2_SlitMuzzle", "loc": (53.2, 43.0, 6.25),
             "color": (1.0, 0.44, 0.12), "energy": 6500.0, "radius": 0.25},
            # Secondary back-rim flare separating pillbox roof against night sky
            {"type": "POINT", "name": "L_Act2_RoofRim", "loc": (58.0, 41.0, 14.0),
             "color": (0.65, 0.78, 1.0), "energy": 55000.0, "radius": 1.2},
        ],
    },
    {
        "name": "cam03_act3_960kg_crater",
        "title": "Act 3: 960 kg TNT Blast Crater & Goc Cay Da Cut (EV +2.8 Ember Haze)",
        "act": 3,
        "location_m": (72.50, 40.50, 8.42),  # Inside smoking crater bowl (+1.42m above 7.0m bowl floor)
        "target_m": (86.00, 56.50, 10.20),   # Framing crater mounds, timber debris & HERO_BANYAN_STUMP
        "roll_deg": -1.8,
        "focal_mm": 16.0,
        "world_color": (0.032, 0.020, 0.016, 1.0),
        "world_strength": 0.50,
        "exposure": 0.20,
        "lights": [
            # Smoldering 960 kg TNT crater epicenter ember light
            {"type": "POINT", "name": "L_Act3_CraterEmber", "loc": (81.0, 44.0, 9.2),
             "color": (1.0, 0.38, 0.10), "energy": 75000.0, "radius": 1.5},
            # High sodium-white flare backlighting HERO_BANYAN_STUMP & Ham Ngam brick wall
            {"type": "POINT", "name": "L_Act3_BanyanRim", "loc": (89.5, 59.5, 17.5),
             "color": (1.0, 0.84, 0.58), "energy": 180000.0, "radius": 1.0},
            # Soft cool smoke scatter fill near foreground mounds
            {"type": "POINT", "name": "L_Act3_SmokeFill", "loc": (74.0, 46.0, 12.5),
             "color": (0.62, 0.68, 0.82), "energy": 24000.0, "radius": 2.0},
        ],
    },
    {
        "name": "cam04_act4_dawn_crest",
        "title": "Act 4: Ham Ngam Exit -> Blinding Misty Dawn Crest (EV -1.8 -> +5.0)",
        "act": 4,
        "location_m": (113.00, 43.00, 13.65),  # Framed inside 1.2m dark brick Western Dawn Exit doorway
        "target_m": (131.00, 43.00, 14.40),    # Looking out over Exit Sandbag toward Western Summit Flag
        "roll_deg": 0.8,
        "focal_mm": 16.0,
        "world_color": (0.48, 0.58, 0.64, 1.0),  # Cold misty cyan-grey monsoon dawn May 7, 1954
        "world_strength": 3.80,
        "exposure": -0.20,                       # Slight bright highlight bloom evoking Bodycam Magic #2
        "lights": [
            # Overcast low pre-dawn sun spilling directly across Western Summit into bunker exit
            {"type": "SUN", "name": "L_Act4_DawnSun", "loc": (135.0, 50.0, 25.0),
             "rot_euler": (math.radians(68.0), math.radians(15.0), math.radians(115.0)),
             "color": (0.86, 0.93, 1.0), "energy": 4.2, "angle_deg": 18.0},
            # Warm 2000K kerosene storm lantern inside dark brick foreground (warm vs cold contrast!)
            {"type": "POINT", "name": "L_Act4_StormLantern", "loc": (111.4, 41.2, 13.1),
             "color": (1.0, 0.48, 0.14), "energy": 550.0, "radius": 0.18},
            # Bright exterior dawn portal bounce outside West Exit
            {"type": "AREA", "name": "L_Act4_DawnPortal", "loc": (115.8, 43.0, 14.6),
             "rot_euler": (math.radians(82.0), 0.0, math.radians(-90.0)),
             "color": (0.82, 0.91, 0.98), "energy": 3800.0, "size": 3.5},
        ],
    },
]


# ---------------------------------------------------------------------------
# 3. CLI & Path Resolution Helpers
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    """Parse arguments passed after Blender's '--' separator."""
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="Project: 54 Hill A1 Headless Blender 4.2+ Cloud GPU Generator & Renderer"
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
        help="Base directory for exports/ and renders/ outputs.",
    )
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples per look-dev frame.")
    parser.add_argument("--width", type=int, default=1920, help="Render width in pixels.")
    parser.add_argument("--height", type=int, default=1080, help="Render height in pixels.")
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Only build scene and export .glb/.fbx without rendering Cycles frames.",
    )
    return parser.parse_args(argv)


def resolve_input_json(explicit_path: str) -> Path:
    """Auto-locate blockout-coordinates.json across Kaggle or local workspace layouts."""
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
# 4. Blender 4.2+ Scene Reset & Dual NVIDIA T4 CUDA Cycles Setup
# ---------------------------------------------------------------------------
def reset_scene() -> None:
    """Clear default Blender startup objects and configure metric units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def configure_cycles_dual_t4(samples: int, width: int, height: int) -> List[str]:
    """Configure Blender 4.2+ Cycles across ALL available NVIDIA CUDA GPUs (T4 x2)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = max(1, samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True

    # OpenImageDenoise works seamlessly across Kaggle T4 headless Linux containers
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass

    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0

    # Resolution & Color Management (Blender 4.2 AgX default with Filmic fallback)
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        try:
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass

    detected_gpus: List[str] = []
    try:
        cycles_addon = bpy.context.preferences.addons["cycles"]
        prefs = cycles_addon.preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for dev in prefs.devices:
            is_cuda = (dev.type == "CUDA")
            dev.use = is_cuda
            if is_cuda:
                detected_gpus.append(dev.name)
    except Exception as exc:
        print(f"[Project54][WARN] CUDA preference probe failed ({exc}); falling back to CPU.")

    if detected_gpus:
        scene.cycles.device = "GPU"
        print(f"[Project54] Cycles CUDA GPU enabled across {len(detected_gpus)} device(s): {detected_gpus}")
    else:
        scene.cycles.device = "CPU"
        print("[Project54][INFO] No CUDA GPU detected; rendering on CPU fallback.")

    return detected_gpus


# ---------------------------------------------------------------------------
# 5. Procedural Wet PBR Material Builder (Blender 4.2 Safe)
# ---------------------------------------------------------------------------
def _set_bsdf_input(bsdf, names: Tuple[str, ...], value) -> None:
    """Safely assign Principled BSDF socket across Blender 4.0 / 4.2+ naming."""
    for name in names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return


def _resolve_material_key(tag: str) -> str:
    """Resolve exact material_tag or substring match to canonical Hill A1 preset."""
    if tag in MATERIAL_PRESETS:
        return tag
    low = tag.lower()
    if "sandbag" in low:
        return "WetMudSandbag"
    if "mud" in low or "clay" in low:
        return "Clay_Mud"
    if "brick" in low or "plaster" in low:
        return "ColonialBrick"
    if "concrete" in low:
        return "BunkerConcrete"
    if "iron" in low or "steel" in low or "metal" in low:
        return "CorrugatedIron"
    if "wood" in low or "timber" in low or "bamboo" in low:
        return "Wood"
    return "DefaultGreybox"


def get_or_create_material(material_tag: str, cache: Dict[str, bpy.types.Material]) -> bpy.types.Material:
    """Build tactile wet-bumped PBR preview material once per material_tag."""
    preset_key = _resolve_material_key(material_tag)
    mat_name = f"M_P54_{material_tag}"
    if mat_name in cache:
        return cache[mat_name]

    cfg = MATERIAL_PRESETS[preset_key]
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (520, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    _set_bsdf_input(bsdf, ("Base Color",), cfg["color"])
    _set_bsdf_input(bsdf, ("Metallic",), cfg["metallic"])
    _set_bsdf_input(bsdf, ("Roughness",), cfg["roughness"])
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.50)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), cfg["coat"])
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.14)

    # Procedural object-space micro-variation (wetness puddles + organic grit bump)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-580, -80)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-360, -80)
    noise.inputs["Scale"].default_value = cfg["noise_scale"]
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    # Subtle roughness breakup for realistic wet rain patches
    rough_ramp = nt.nodes.new("ShaderNodeMapRange")
    rough_ramp.location = (-120, 40)
    rough_ramp.inputs["From Min"].default_value = 0.25
    rough_ramp.inputs["From Max"].default_value = 0.75
    rough_ramp.inputs["To Min"].default_value = max(0.08, cfg["roughness"] - 0.16)
    rough_ramp.inputs["To Max"].default_value = min(0.96, cfg["roughness"] + 0.12)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -180)
    bump.inputs["Strength"].default_value = cfg["bump_strength"]
    bump.inputs["Distance"].default_value = 0.04

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Value"])
    nt.links.new(rough_ramp.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    cache[mat_name] = mat
    return mat


# ---------------------------------------------------------------------------
# 6. Greybox Geometry Builder (cm -> meters + World-Scale Box/Cyl UVs)
# ---------------------------------------------------------------------------
def _apply_box_uvs(bm: bmesh.types.BMesh) -> None:
    """Assign clean 1-meter-per-tile triplanar box UVs ready for UE5 trim sheets."""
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
    """Assign cylindrical UVs for HERO_BANYAN_STUMP and round bunker pillars."""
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


def build_hill_a1_greybox(blockout: dict) -> List[bpy.types.Object]:
    """Instantiate all primitives from blockout-coordinates.json into Act collections."""
    scene = bpy.context.scene
    root_col = bpy.data.collections.new("HillA1_Greybox")
    scene.collection.children.link(root_col)

    act_collections: Dict[int, bpy.types.Collection] = {}
    act_names = {
        1: "Act1_StagingTrench",
        2: "Act2_PillboxBreach",
        3: "Act3_960kgCrater",
        4: "Act4_HamNgam_DawnCrest",
    }
    for act_idx, cname in act_names.items():
        col = bpy.data.collections.new(cname)
        root_col.children.link(col)
        act_collections[act_idx] = col

    mat_cache: Dict[str, bpy.types.Material] = {}
    created_meshes: List[bpy.types.Object] = []

    for prim in blockout.get("primitives", []):
        prim_id = prim["id"]
        shape = prim.get("shape", "box").lower()
        role = prim.get("role", "greybox")
        mat_tag = prim.get("material_tag", "DefaultGreybox")
        act = int(prim.get("act", 1))

        # Exact cm -> meters conversion (/ 100.0)
        px, py, pz = (float(v) / 100.0 for v in prim["pos"])
        sx, sy, sz = (float(v) / 100.0 for v in prim["size"])
        rot_z_rad = math.radians(float(prim.get("rot_z", 0.0)))

        bm = bmesh.new()
        if shape == "cylinder":
            r1 = max(0.05, sx * 0.5)
            r2 = max(0.05, sy * 0.46)  # Slight charred trunk taper for HERO_BANYAN_STUMP
            bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=24,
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

        is_smooth = (shape == "cylinder")
        for poly in mesh.polygons:
            poly.use_smooth = is_smooth

        obj = bpy.data.objects.new(name=prim_id, object_data=mesh)
        obj.location = (px, py, pz)
        obj.rotation_euler = (0.0, 0.0, rot_z_rad)
        obj.scale = (1.0, 1.0, 1.0)  # Clean unit scale for UE5 import

        # Custom pipeline metadata attributes
        obj["p54_id"] = prim_id
        obj["p54_role"] = role
        obj["p54_material_tag"] = mat_tag
        obj["p54_act"] = act

        mat = get_or_create_material(mat_tag, mat_cache)
        obj.data.materials.append(mat)

        target_col = act_collections.get(act, root_col)
        target_col.objects.link(obj)
        created_meshes.append(obj)

    # Create non-exported reference ground skirt beneath the hill so wide-angle horizons never show void
    skirt_col = bpy.data.collections.new("LookDev_Background")
    scene.collection.children.link(skirt_col)

    bm_skirt = bmesh.new()
    bmesh.ops.create_grid(bm_skirt, x_segments=1, y_segments=1, size=240.0)
    _apply_box_uvs(bm_skirt)
    skirt_mesh = bpy.data.meshes.new("SM_ValleyFloorSkirt")
    bm_skirt.to_mesh(skirt_mesh)
    bm_skirt.free()
    skirt_obj = bpy.data.objects.new("ValleyFloorSkirt", skirt_mesh)
    skirt_obj.location = (70.0, 42.5, 0.55)
    skirt_obj.data.materials.append(get_or_create_material("Clay_Mud", mat_cache))
    skirt_col.objects.link(skirt_obj)

    print(
        f"[Project54] Generated {len(created_meshes)} greybox primitives across "
        f"{len(mat_cache)} color-coded PBR materials."
    )
    return created_meshes


# ---------------------------------------------------------------------------
# 7. UE5-Ready Export (.GLB + .FBX)
# ---------------------------------------------------------------------------
def export_ue5_greybox(mesh_objects: List[bpy.types.Object], exports_dir: Path) -> Tuple[Path, Path]:
    """Export ONLY the 106 Hill A1 greybox meshes as clean UE5-ready .glb and .fbx."""
    exports_dir.mkdir(parents=True, exist_ok=True)
    glb_path = exports_dir / "hill_a1_greybox.glb"
    fbx_path = exports_dir / "hill_a1_greybox.fbx"

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objects:
        obj.select_set(True)
    if mesh_objects:
        bpy.context.view_layer.objects.active = mesh_objects[0]

    # glTF 2.0 Binary (.glb) — lossless PBR preview & web/UE5 interchange
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    print(f"[Project54] Exported GLB: {glb_path} ({glb_path.stat().st_size / 1024:.1f} KB)")

    # UE5-Ready FBX (.fbx) — metric 1m -> 100cm UE5 import standard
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
    print(f"[Project54] Exported FBX: {fbx_path} ({fbx_path.stat().st_size / 1024:.1f} KB)")

    bpy.ops.object.select_all(action="DESELECT")
    return glb_path, fbx_path


# ---------------------------------------------------------------------------
# 8. 16mm Wide-Angle Bodycam Look-Dev Renderer (4 Iconic Frames)
# ---------------------------------------------------------------------------
def _set_world_background(color_rgba: Tuple[float, float, float, float], strength: float) -> None:
    """Configure scene world ambient sky matching each Act's Art Bible color script."""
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
    """Create temporary per-camera lighting rig (flares, muzzle slit, crater ember, dawn sun)."""
    created: List[bpy.types.Object] = []
    for spec in light_specs:
        ltype = spec["type"]
        ldata = bpy.data.lights.new(name=spec["name"], type=ltype)
        ldata.color = spec["color"]
        ldata.energy = spec["energy"]

        if ltype == "POINT":
            ldata.shadow_soft_size = spec.get("radius", 0.5)
        elif ltype == "SUN":
            ldata.angle = math.radians(spec.get("angle_deg", 12.0))
        elif ltype == "AREA":
            ldata.size = spec.get("size", 2.0)

        lobj = bpy.data.objects.new(name=spec["name"], object_data=ldata)
        lobj.location = spec["loc"]
        if "rot_euler" in spec:
            lobj.rotation_euler = spec["rot_euler"]
        col.objects.link(lobj)
        created.append(lobj)
    return created


def _create_bodycam_camera(cam_spec: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """Build a 16mm wide-angle Bodycam camera oriented cleanly at its landmark target."""
    cam_data = bpy.data.cameras.new(name=cam_spec["name"])
    cam_data.lens = cam_spec.get("focal_mm", 16.0)
    cam_data.sensor_width = 36.0  # 16mm on 36mm full-frame ~= 96.7 deg horizontal FOV
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0

    cam_obj = bpy.data.objects.new(name=cam_spec["name"], object_data=cam_data)
    origin = Vector(cam_spec["location_m"])
    target = Vector(cam_spec["target_m"])
    direction = (target - origin).normalized()

    quat = direction.to_track_quat("-Z", "Y")
    cam_obj.location = origin
    cam_obj.rotation_euler = quat.to_euler()

    # Apply subtle correspondent harness roll around camera forward axis
    roll_rad = math.radians(cam_spec.get("roll_deg", 0.0))
    cam_obj.rotation_euler.rotate_axis("Z", roll_rad)

    col.objects.link(cam_obj)
    return cam_obj


def render_lookdev_cameras(renders_dir: Path) -> List[Dict[str, object]]:
    """Render all 4 iconic Hill A1 16mm wide-angle Bodycam frames into renders_dir."""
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

        shot_lights = _spawn_shot_lights(spec["lights"], light_col)

        out_png = renders_dir / f"{spec['name']}.png"
        scene.render.filepath = str(out_png)
        print(f"[Project54] Rendering {spec['name']} ({spec['title']}) -> {out_png}")
        bpy.ops.render.render(write_still=True)

        elapsed = round(time.time() - t0, 2)
        results.append({
            "camera": spec["name"],
            "title": spec["title"],
            "act": spec["act"],
            "focal_mm": spec["focal_mm"],
            "location_m": list(spec["location_m"]),
            "target_m": list(spec["target_m"]),
            "output_png": str(out_png),
            "render_seconds": elapsed,
        })
        print(f"[Project54] Completed {spec['name']} in {elapsed:.2f}s")

        # Remove per-shot lights cleanly before next Act lighting pass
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

    print(f"[Project54] Loading blockout JSON: {input_path}")
    with input_path.open("r", encoding="utf-8") as fh:
        blockout = json.load(fh)

    primitives_count = len(blockout.get("primitives", []))
    zones_count = len(blockout.get("lighting_zones", []))
    print(f"[Project54] Map: {blockout.get('map_name')} | Primitives: {primitives_count} | Lighting Zones: {zones_count}")

    reset_scene()
    detected_gpus = configure_cycles_dual_t4(args.samples, args.width, args.height)
    mesh_objects = build_hill_a1_greybox(blockout)
    glb_path, fbx_path = export_ue5_greybox(mesh_objects, exports_dir)

    render_results: List[Dict[str, object]] = []
    if not args.skip_render:
        render_results = render_lookdev_cameras(renders_dir)
    else:
        print("[Project54] --skip-render flag set; skipping Cycles image rendering.")

    manifest = {
        "project": "Project: 54 — Hill A1 (Eliane 2, 1954)",
        "blender_version": bpy.app.version_string,
        "input_json": str(input_path),
        "primitives_built": len(mesh_objects),
        "lighting_zones_count": zones_count,
        "cuda_gpus_detected": detected_gpus,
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
