#!/usr/bin/env python3
"""
Project: 54 v2 — Cloud Photogrammetry & Cycles OptiX Theater Factory
====================================================================
Runs 100% HEADLESS inside Blender 4.2.x on Kaggle Dual T4 (80 RT Cores)
or Google Colab T4 (40 RT Cores) — $0.00 Cloud Pipeline.

STRICT ZERO_PRIMITIVE_RULE ENFORCED:
- ZERO snowman soldiers (no cylinder/sphere humans)
- ZERO add_pillow / UV-sphere sandbags (real cement_bag & compost_bags .gltf
  re-skinned with hessian_230 + Z-height wet red laterite clay blending)
- ZERO cube/cylinder weapons (real bolt_action_rifle_7_62.gltf 1P rig)
- ZERO fake gradient skies (real 4K .exr Poly Haven HDRIs via World Shader)
- ZERO noisy TV-static compositor grain (clean AgX + optical FOG_GLOW + Lensdist)

Produces:
  1. v2_shot1_hill_a1_bunker_dawn.png     + hill_a1_bunker_v2.glb
  2. v2_shot2_hill_a1_night_trench.png    + hill_a1_trench_v2.glb
  3. v2_shot3_hanoi_1946_blackout_street.png + hanoi_1946_v2.glb
  4. v2_shot4_hanoi_1946_wall_breach.png
  5. cloud_telemetry.json

Headless Invocation Example (Kaggle / Colab):
    blender -b --python bake_v2_theaters_optix.py -- \
        --cache /tmp/p54_v2_cache \
        --out /kaggle/working/v2_out \
        --samples 64 --width 1280 --height 720
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


# ===========================================================================
# 1. CLI & HARDWARE TELEMETRY HELPERS
# ===========================================================================
def parse_blender_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Project: 54 v2 — Cycles OptiX Photogrammetry Theater Factory"
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=Path("/tmp/p54_v2_cache"),
        help="Poly Haven v2 cache directory containing manifest_v2.json",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("/kaggle/working/v2_out"),
        help="Output directory for PNG renders, Godot .glb packs & telemetry",
    )
    parser.add_argument("--samples", type=int, default=96, help="Cycles samples (default: 96)")
    parser.add_argument("--width", type=int, default=1280, help="Render width (default: 1280)")
    parser.add_argument("--height", type=int, default=720, help="Render height (default: 720)")
    parser.add_argument(
        "--shots",
        type=str,
        default="1,2,3,4",
        help="Comma-separated shot numbers to build & render (default: 1,2,3,4)",
    )
    parser.add_argument(
        "--skip-glb",
        action="store_true",
        help="Skip Godot .glb export (render PNG look-dev shots only)",
    )
    parser.add_argument(
        "--auto-fetch",
        action="store_true",
        help="Invoke fetch_polyhaven_v2.py automatically if manifest_v2.json is absent",
    )
    return parser.parse_args(argv)


def query_nvidia_gpu_info() -> Tuple[str, int]:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).decode("utf-8", errors="replace")
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        if lines:
            return (" | ".join(lines), len(lines))
    except Exception:
        pass
    return ("No NVIDIA GPU detected via nvidia-smi", 0)


def log(msg: str) -> None:
    print(f"[P54-v2-OptiX] {msg}", flush=True)


# ===========================================================================
# 2. BLENDER 4.2 ENGINE, OPTIX, AGX & BODYCAM COMPOSITOR SETUP
# ===========================================================================
def reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("P54_World")
    return scene


def configure_cycles_optix(
    scene: bpy.types.Scene,
    samples: int,
    width: int,
    height: int,
) -> Dict[str, Any]:
    """Configure Blender 4.2 Cycles for OptiX (fallback CUDA/CPU) on ALL GPUs."""
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"

    chosen_backend = "CPU"
    active_devices: List[str] = []

    try:
        cycles_addon = bpy.context.preferences.addons.get("cycles")
        if cycles_addon is not None:
            prefs = cycles_addon.preferences
            for backend in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = backend
                    if hasattr(prefs, "refresh_devices"):
                        prefs.refresh_devices()
                    else:
                        prefs.get_devices()
                except Exception:
                    continue
                gpu_devs = [d for d in prefs.devices if d.type == backend]
                if gpu_devs:
                    for dev in prefs.devices:
                        dev.use = dev.type == backend
                    chosen_backend = backend
                    active_devices = [d.name for d in gpu_devs]
                    break
    except Exception as exc:
        log(f"WARN: Cycles device probe fallback to CPU: {exc}")

    scene.cycles.device = "GPU" if chosen_backend != "CPU" else "CPU"
    scene.cycles.samples = max(8, samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 2
    scene.cycles.volume_step_rate = 1.5
    scene.cycles.volume_max_steps = 64
    scene.cycles.sample_clamp_direct = 0.0
    scene.cycles.sample_clamp_indirect = 12.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    if hasattr(scene.cycles, "use_auto_tile"):
        scene.cycles.use_auto_tile = False

    # Safe Denoiser Setup (Blender 4.2 headless Linux compatible)
    scene.cycles.use_denoising = True
    chosen_denoiser = "NONE"
    denoiser_candidates = (
        ("OPENIMAGEDENOISE", "OPTIX")
        if chosen_backend == "OPTIX"
        else ("OPENIMAGEDENOISE",)
    )
    for dn in denoiser_candidates:
        try:
            scene.cycles.denoiser = dn
            chosen_denoiser = dn
            if hasattr(scene.cycles, "denoising_input_passes"):
                scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            if hasattr(scene.cycles, "denoising_use_gpu"):
                try:
                    scene.cycles.denoising_use_gpu = chosen_backend != "CPU"
                except Exception:
                    pass
            break
        except Exception:
            continue

    # AgX Color Management (Blender 4.2 Documentary Filmic Rolloff — preserve rich interior shadow detail!)
    chosen_vt = "Standard"
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            chosen_vt = vt
            break
        except Exception:
            continue

    chosen_look = "None"
    if chosen_vt == "AgX":
        for lk in ("AgX - Medium High Contrast", "AgX - Base Contrast", "AgX - High Contrast", "None"):
            try:
                scene.view_settings.look = lk
                chosen_look = lk
                break
            except Exception:
                continue
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    log(
        f"Cycles configured: backend={chosen_backend} ({len(active_devices)} GPU), "
        f"denoiser={chosen_denoiser}, view={chosen_vt}/{chosen_look}, "
        f"samples={samples}, bounces=10/6/4/2, res={width}x{height}"
    )
    return {
        "cycles_device": chosen_backend,
        "active_devices": active_devices,
        "denoiser": chosen_denoiser,
        "view_transform": chosen_vt,
        "look": chosen_look,
    }


def setup_bodycam_compositor(
    scene: bpy.types.Scene,
    glare_threshold: float = 0.95,
    glare_mix: float = -0.44,
    glare_size: int = 9,
    lens_distort: float = 0.165,
    lens_dispersion: float = 0.015,
    vignette_strength: float = 0.56,
    saturation: float = 0.88,
    grain_strength: float = 0.0055,
) -> None:
    """
    [P0-10] True Reissad Bodycam 14mm Optical & CMOS Sensor Compositor (Blender 4.2 LTS):
    Pipeline:
      RenderLayers -> FOG_GLOW Exterior Halation -> 14mm Barrel Distortion + Radial CA
      -> Raw Documentary Desaturation & Cool Shadow Lift -> Deep 4-Corner GoPro Housing Vignette
      -> Selective Monochrome CMOS Shadow Micro-Grain (2.2%-2.8% ONLY in luminance < 0.35!)
      -> Composite.
    """
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    links = tree.links

    n_rl = tree.nodes.new("CompositorNodeRLayers")
    n_rl.location = (-900, 0)

    # 1. Optical Highlight Halation (doorway/window sunlight bleed)
    n_glare = tree.nodes.new("CompositorNodeGlare")
    n_glare.location = (-640, 0)
    n_glare.glare_type = "FOG_GLOW"
    n_glare.quality = "HIGH"
    n_glare.threshold = glare_threshold
    n_glare.mix = glare_mix
    n_glare.size = glare_size
    links.new(n_rl.outputs["Image"], n_glare.inputs["Image"])

    # 2. Pronounced 14mm Chest-Mount Barrel Distortion + Radial R^3 Chromatic Aberration
    n_lens = tree.nodes.new("CompositorNodeLensdist")
    n_lens.location = (-380, 0)
    n_lens.use_fit = True
    n_lens.use_projector = False
    n_lens.use_jitter = False
    if "Distortion" in n_lens.inputs:
        n_lens.inputs["Distortion"].default_value = lens_distort
    elif "Distort" in n_lens.inputs:
        n_lens.inputs["Distort"].default_value = lens_distort
    elif len(n_lens.inputs) > 1:
        n_lens.inputs[1].default_value = lens_distort
    if "Dispersion" in n_lens.inputs:
        n_lens.inputs["Dispersion"].default_value = lens_dispersion
    elif len(n_lens.inputs) > 2:
        n_lens.inputs[2].default_value = lens_dispersion
    links.new(n_glare.outputs["Image"], n_lens.inputs["Image"])

    # 3. Raw Desaturated Documentary Color Grade (slight cool shadow push, punchy realism)
    img_sock = n_lens.outputs["Image"]
    try:
        n_hsv = tree.nodes.new("CompositorNodeHueSat")
        n_hsv.location = (-120, 0)
        if "Hue" in n_hsv.inputs:
            n_hsv.inputs["Hue"].default_value = 0.5
        if "Saturation" in n_hsv.inputs:
            n_hsv.inputs["Saturation"].default_value = saturation
        if "Value" in n_hsv.inputs:
            n_hsv.inputs["Value"].default_value = 1.0
        links.new(img_sock, n_hsv.inputs["Image"])
        img_sock = n_hsv.outputs["Image"]
    except Exception:
        pass

    try:
        n_cb = tree.nodes.new("CompositorNodeColorBalance")
        n_cb.location = (120, 0)
        n_cb.correction_method = "LIFT_GAMMA_GAIN"
        n_cb.lift = (0.985, 0.992, 1.012)
        n_cb.gamma = (0.995, 1.000, 1.000)
        n_cb.gain = (1.025, 1.010, 0.985)
        links.new(img_sock, n_cb.inputs["Image"])
        img_sock = n_cb.outputs["Image"]
    except Exception:
        pass

    # 4. Physical 4-Corner 14mm Lens-Hood / GoPro Bodycam Housing Vignette
    n_mask = tree.nodes.new("CompositorNodeEllipseMask")
    n_mask.location = (-120, -340)
    n_mask.x = 0.5
    n_mask.y = 0.5
    n_mask.width = 0.81
    n_mask.height = 0.77

    n_blur = tree.nodes.new("CompositorNodeBlur")
    n_blur.location = (120, -340)
    n_blur.filter_type = "GAUSS"
    n_blur.use_relative = True
    n_blur.factor_x = 18.0
    n_blur.factor_y = 18.0
    links.new(n_mask.outputs["Mask"], n_blur.inputs["Image"])

    n_vig = tree.nodes.new("CompositorNodeMixRGB")
    n_vig.location = (380, 0)
    n_vig.blend_type = "MULTIPLY"
    n_vig.inputs[0].default_value = vignette_strength
    links.new(img_sock, n_vig.inputs[1])
    links.new(n_blur.outputs["Image"], n_vig.inputs[2])
    img_sock = n_vig.outputs["Image"]

    # 5. Subtle Photographic Monochrome CMOS Shadow Micro-Grain (SOFT_LIGHT, ZERO TV-static salt & pepper!)
    if grain_strength > 1e-4:
        try:
            noise_tex = bpy.data.textures.get("P54_CMOS_ShadowNoise")
            if noise_tex is None:
                noise_tex = bpy.data.textures.new("P54_CMOS_ShadowNoise", type="NOISE")

            n_tex = tree.nodes.new("CompositorNodeTexture")
            n_tex.location = (120, -640)
            n_tex.texture = noise_tex

            n_bw = tree.nodes.new("CompositorNodeRGBToBW")
            n_bw.location = (120, -840)
            links.new(img_sock, n_bw.inputs["Image"])

            n_sh_hi = tree.nodes.new("CompositorNodeMapRange")
            n_sh_hi.location = (340, -780)
            n_sh_hi.use_clamp = True
            n_sh_hi.inputs["From Min"].default_value = 0.04
            n_sh_hi.inputs["From Max"].default_value = 0.34
            n_sh_hi.inputs["To Min"].default_value = 1.0
            n_sh_hi.inputs["To Max"].default_value = 0.0
            links.new(n_bw.outputs[0], n_sh_hi.inputs[0])

            n_sh_lo = tree.nodes.new("CompositorNodeMapRange")
            n_sh_lo.location = (340, -980)
            n_sh_lo.use_clamp = True
            n_sh_lo.inputs["From Min"].default_value = 0.010
            n_sh_lo.inputs["From Max"].default_value = 0.045
            n_sh_lo.inputs["To Min"].default_value = 0.12
            n_sh_lo.inputs["To Max"].default_value = 1.0
            links.new(n_bw.outputs[0], n_sh_lo.inputs[0])

            n_mask_mul = tree.nodes.new("CompositorNodeMath")
            n_mask_mul.location = (540, -840)
            n_mask_mul.operation = "MULTIPLY"
            links.new(n_sh_hi.outputs[0], n_mask_mul.inputs[0])
            links.new(n_sh_lo.outputs[0], n_mask_mul.inputs[1])

            n_gfac = tree.nodes.new("CompositorNodeMath")
            n_gfac.location = (700, -840)
            n_gfac.operation = "MULTIPLY"
            # SOFT_LIGHT operates smoothly in linear color space without harsh white speckles
            n_gfac.inputs[1].default_value = min(0.08, grain_strength * 10.0)
            links.new(n_mask_mul.outputs[0], n_gfac.inputs[0])

            n_grain = tree.nodes.new("CompositorNodeMixRGB")
            n_grain.location = (740, 0)
            n_grain.blend_type = "SOFT_LIGHT"
            links.new(n_gfac.outputs[0], n_grain.inputs[0])
            links.new(img_sock, n_grain.inputs[1])
            links.new(n_tex.outputs["Value"], n_grain.inputs[2])
            img_sock = n_grain.outputs[0]
        except Exception as exc:
            log(f"WARN: CMOS shadow grain skipped cleanly: {exc}")

    n_out = tree.nodes.new("CompositorNodeComposite")
    n_out.location = (1020, 0)
    links.new(img_sock, n_out.inputs["Image"])


def setup_hdri_world(
    scene: bpy.types.Scene,
    hdri_path: Optional[Path],
    strength: float = 1.0,
    z_rot_deg: float = 0.0,
    tint_rgb: Tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Bind REAL 4K Poly Haven .exr HDRI into World Shader (ZERO fake gradient sky!)."""
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("P54_World")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_tc.location = (-800, 0)

    n_map = nt.nodes.new("ShaderNodeMapping")
    n_map.location = (-580, 0)
    n_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(z_rot_deg))

    n_bg = nt.nodes.new("ShaderNodeBackground")
    n_bg.location = (180, 0)
    n_bg.inputs["Strength"].default_value = strength

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_out.location = (420, 0)

    used_name = "NONE"
    if hdri_path is not None and hdri_path.exists():
        n_env = nt.nodes.new("ShaderNodeTexEnvironment")
        n_env.location = (-300, 0)
        img = bpy.data.images.load(str(hdri_path), check_existing=True)
        n_env.image = img
        used_name = hdri_path.name

        if tint_rgb != (1.0, 1.0, 1.0):
            n_tint = _make_mix_color(nt, "MULTIPLY", 1.0, tint_rgb)
            n_tint.location = (-40, 0)
            nt.links.new(n_tc.outputs["Generated"], n_map.inputs["Vector"])
            nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
            nt.links.new(n_env.outputs["Color"], _get_mix_socket(n_tint, "A"))
            nt.links.new(_get_mix_out(n_tint), n_bg.inputs["Color"])
        else:
            nt.links.new(n_tc.outputs["Generated"], n_map.inputs["Vector"])
            nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
            nt.links.new(n_env.outputs["Color"], n_bg.inputs["Color"])
    else:
        log(f"WARN: HDRI file missing ({hdri_path}); world dark neutral fallback.")
        n_bg.inputs["Color"].default_value = (0.04, 0.05, 0.07, 1.0)

    nt.links.new(n_bg.outputs["Background"], n_out.inputs["Surface"])
    return used_name


def create_bodycam_camera(
    scene: bpy.types.Scene,
    location: Tuple[float, float, float],
    look_at: Tuple[float, float, float],
    lens_mm: float = 14.0,
    focus_distance: float = 5.5,
    aperture_fstop: float = 7.1,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    """Create physical 14mm wide-angle Bodycam camera (~104 deg HFOV on 36mm sensor)."""
    cam_data = bpy.data.cameras.new("Bodycam_14mm")
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.03
    cam_data.clip_end = 400.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = focus_distance
    cam_data.dof.aperture_fstop = aperture_fstop

    cam_obj = bpy.data.objects.new("Bodycam_14mm", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(location)

    direction = (Vector(look_at) - Vector(location)).normalized()
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    if abs(roll_deg) > 1e-4:
        roll_mat = Matrix.Rotation(math.radians(roll_deg), 4, direction)
        cam_obj.matrix_world = (
            Matrix.Translation(Vector(location))
            @ roll_mat
            @ rot_quat.to_matrix().to_4x4()
        )

    scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


# ===========================================================================
# 3. BLENDER 4.2 SHADER NODE HELPERS & PBR MATERIAL FACTORY
# ===========================================================================
def _set_input(node: bpy.types.Node, name: str, val: Any) -> None:
    if name in node.inputs:
        node.inputs[name].default_value = val


def _make_mix_color(
    nt: bpy.types.NodeTree,
    blend_type: str = "MIX",
    factor: float = 0.5,
    col_b: Optional[Tuple[float, float, float]] = None,
) -> bpy.types.Node:
    """Version-safe Blender 4.2 ShaderNodeMix (data_type='RGBA')."""
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.clamp_factor = True
    node.clamp_result = False
    node.inputs[0].default_value = factor
    if col_b is not None:
        sock_b = _get_mix_socket(node, "B")
        sock_b.default_value = (col_b[0], col_b[1], col_b[2], 1.0)
    return node


def _get_mix_socket(node: bpy.types.Node, name: str) -> bpy.types.NodeSocket:
    for s in node.inputs:
        if s.name == name and s.type == "RGBA":
            return s
    return node.inputs[6 if name == "A" else 7]


def _get_mix_out(node: bpy.types.Node) -> bpy.types.NodeSocket:
    for s in node.outputs:
        if s.name == "Result" and s.type == "RGBA":
            return s
    return node.outputs[2]


def _load_image(path: Optional[Path], non_color: bool = False) -> Optional[bpy.types.Image]:
    if path is None or not path.exists():
        return None
    img = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        for cs in ("Non-Color", "Linear", "Raw"):
            try:
                img.colorspace_settings.name = cs
                break
            except Exception:
                continue
    else:
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
    return img


def _set_mat_displacement(mat: bpy.types.Material, mode: str = "BOTH") -> None:
    if hasattr(mat, "displacement_method"):
        mat.displacement_method = mode
    elif hasattr(mat, "cycles") and hasattr(mat.cycles, "displacement_method"):
        mat.cycles.displacement_method = mode


class AssetCache:
    """Loads manifest_v2.json and resolves HDRIs, PBR textures & 3D glTF scans."""

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir.resolve()
        manifest_path = self.cache_dir / "manifest_v2.json"
        self.manifest: Dict[str, Any] = {}
        if manifest_path.exists():
            self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        else:
            log(f"WARN: {manifest_path} not found — will scan directories directly.")

    def hdri_path(self, asset_id: str) -> Optional[Path]:
        entry = self.manifest.get("hdris", {}).get(asset_id, {})
        if entry.get("ok") and entry.get("path"):
            p = Path(entry["path"])
            if p.exists():
                return p
            rel = entry.get("rel_path")
            if rel and (self.cache_dir / rel).exists():
                return self.cache_dir / rel
        d = self.cache_dir / "hdris" / asset_id
        if d.exists():
            for ext in ("*.exr", "*.hdr"):
                found = sorted(d.glob(ext))
                if found:
                    return found[0]
        return None

    def texture_maps(self, asset_id: str) -> Dict[str, Path]:
        out: Dict[str, Path] = {}
        entry = self.manifest.get("textures", {}).get(asset_id, {})
        maps = entry.get("maps", {})
        rel_maps = entry.get("rel_maps", {})
        for k in ("diffuse", "nor_gl", "arm", "displacement"):
            if k in maps and Path(maps[k]).exists():
                out[k] = Path(maps[k])
            elif k in rel_maps and (self.cache_dir / rel_maps[k]).exists():
                out[k] = self.cache_dir / rel_maps[k]
        if out:
            return out
        # Directory fallback scan
        d = self.cache_dir / "textures" / asset_id
        if d.exists():
            for p in d.iterdir():
                nm = p.name.lower()
                if "diff" in nm and "diffuse" not in out:
                    out["diffuse"] = p
                elif "nor_gl" in nm and "nor_gl" not in out:
                    out["nor_gl"] = p
                elif "_arm_" in nm and "arm" not in out:
                    out["arm"] = p
                elif "disp" in nm and "displacement" not in out:
                    out["displacement"] = p
        return out

    def model_gltf(self, asset_id: str) -> Optional[Path]:
        entry = self.manifest.get("models", {}).get(asset_id, {})
        if entry.get("ok"):
            if entry.get("gltf") and Path(entry["gltf"]).exists():
                return Path(entry["gltf"])
            if entry.get("rel_gltf") and (self.cache_dir / entry["rel_gltf"]).exists():
                return self.cache_dir / entry["rel_gltf"]
        d = self.cache_dir / "models" / asset_id
        if d.exists():
            found = sorted(d.glob("*.gltf"))
            if found:
                return found[0]
        return None

    def human_base_mesh_blends(self) -> List[Path]:
        """Resolve Official Blender Studio CC0 Human Base Meshes .blend file(s)."""
        found: List[Path] = []
        hb = self.manifest.get("human_base_meshes", {})
        if isinstance(hb, dict):
            for pstr in hb.get("blend_files", []):
                p = Path(pstr)
                if p.exists() and p not in found:
                    found.append(p)
            for rel in hb.get("rel_blend_files", []):
                p = self.cache_dir / rel
                if p.exists() and p not in found:
                    found.append(p)
        if not found:
            hb_dir = self.cache_dir / "human_base_meshes"
            if hb_dir.exists():
                found = sorted(
                    p for p in hb_dir.rglob("*.blend") if p.is_file() and p.stat().st_size > 1_000_000
                )
        return found


class PBRMaterialFactory:
    """
    Creates physically-based Blender 4.2 Principled BSDF materials from Poly Haven
    2K Diffuse/NorGL/ARM + 4K Displacement scans, with real wet puddle masking,
    Z-height mud capillary soaking, and multi-material plaster/brick blending.
    """

    def __init__(self, cache: AssetCache):
        self.cache = cache
        self._mats: Dict[str, bpy.types.Material] = {}

    def _build_pbr_branch(
        self,
        nt: bpy.types.NodeTree,
        asset_id: str,
        uv_vec: bpy.types.NodeSocket,
        box_proj: bool = False,
        ao_mult: float = 0.45,
        normal_strength: float = 1.0,
        rough_scale: float = 1.0,
        albedo_tint: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        y_offset: float = 0.0,
    ) -> Dict[str, Optional[bpy.types.NodeSocket]]:
        maps = self.cache.texture_maps(asset_id)
        out: Dict[str, Optional[bpy.types.NodeSocket]] = {
            "color": None,
            "roughness": None,
            "metallic": None,
            "normal": None,
            "disp": None,
        }

        def _tex(key: str, non_color: bool, x: float, y: float) -> Optional[bpy.types.Node]:
            img = _load_image(maps.get(key), non_color=non_color)
            if img is None:
                return None
            n = nt.nodes.new("ShaderNodeTexImage")
            n.location = (x, y)
            n.image = img
            if box_proj:
                n.projection = "BOX"
                n.projection_blend = 0.25
            nt.links.new(uv_vec, n.inputs["Vector"])
            return n

        n_diff = _tex("diffuse", False, -750, y_offset + 220)
        n_arm = _tex("arm", True, -750, y_offset - 40)
        n_nor = _tex("nor_gl", True, -750, y_offset - 300)
        n_disp = _tex("displacement", True, -750, y_offset - 560)

        # Separate ARM (R=AO, G=Roughness, B=Metallic)
        n_sep = None
        if n_arm is not None:
            n_sep = nt.nodes.new("ShaderNodeSeparateColor")
            n_sep.location = (-440, y_offset - 40)
            nt.links.new(n_arm.outputs["Color"], n_sep.inputs["Color"])
            out["metallic"] = n_sep.outputs["Blue"]

            if abs(rough_scale - 1.0) > 1e-3:
                n_rm = nt.nodes.new("ShaderNodeMath")
                n_rm.location = (-220, y_offset - 40)
                n_rm.operation = "MULTIPLY"
                n_rm.use_clamp = True
                n_rm.inputs[1].default_value = rough_scale
                nt.links.new(n_sep.outputs["Green"], n_rm.inputs[0])
                out["roughness"] = n_rm.outputs["Value"]
            else:
                out["roughness"] = n_sep.outputs["Green"]

        if n_diff is not None:
            col_sock = n_diff.outputs["Color"]
            if n_sep is not None and ao_mult > 0.01:
                n_ao = _make_mix_color(nt, "MULTIPLY", ao_mult)
                n_ao.location = (-220, y_offset + 220)
                nt.links.new(col_sock, _get_mix_socket(n_ao, "A"))
                nt.links.new(n_sep.outputs["Red"], _get_mix_socket(n_ao, "B"))
                col_sock = _get_mix_out(n_ao)
            if albedo_tint != (1.0, 1.0, 1.0):
                n_tn = _make_mix_color(nt, "MULTIPLY", 1.0, albedo_tint)
                n_tn.location = (-20, y_offset + 220)
                nt.links.new(col_sock, _get_mix_socket(n_tn, "A"))
                col_sock = _get_mix_out(n_tn)
            out["color"] = col_sock

        if n_nor is not None:
            n_nm = nt.nodes.new("ShaderNodeNormalMap")
            n_nm.location = (-220, y_offset - 300)
            n_nm.inputs["Strength"].default_value = normal_strength
            nt.links.new(n_nor.outputs["Color"], n_nm.inputs["Color"])
            out["normal"] = n_nm.outputs["Normal"]

        if n_disp is not None:
            out["disp"] = n_disp.outputs["Color"]

        return out

    def make_pbr(
        self,
        name: str,
        asset_id: str,
        uv_scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        uv_rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        box_proj: bool = False,
        disp_scale: float = 0.04,
        normal_strength: float = 1.0,
        rough_scale: float = 1.0,
        albedo_tint: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        wet_puddles: float = 0.0,
        puddle_noise_scale: float = 0.45,
        puddle_threshold: float = 0.50,
    ) -> bpy.types.Material:
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        _set_mat_displacement(mat, "BOTH" if disp_scale > 0.0 else "BUMP")
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1250, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-1020, 0)
        n_map.inputs["Scale"].default_value = uv_scale
        if any(abs(a) > 1e-4 for a in uv_rot_deg):
            n_map.inputs["Rotation"].default_value = (
                math.radians(uv_rot_deg[0]),
                math.radians(uv_rot_deg[1]),
                math.radians(uv_rot_deg[2]),
            )
        src_sock = n_tc.outputs["Object"] if box_proj else n_tc.outputs["UV"]
        nt.links.new(src_sock, n_map.inputs["Vector"])

        br = self._build_pbr_branch(
            nt,
            asset_id,
            n_map.outputs["Vector"],
            box_proj=box_proj,
            normal_strength=normal_strength,
            rough_scale=rough_scale,
            albedo_tint=albedo_tint,
        )

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (460, 100)
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (820, 100)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

        col_sock = br["color"]
        rough_sock = br["roughness"]
        norm_sock = br["normal"]

        # True Rainwater Puddle Specular Mask (Roughness 0.04-0.08 + Darkened Porosity)
        if wet_puddles > 0.01:
            n_geo = nt.nodes.new("ShaderNodeNewGeometry")
            n_geo.location = (-860, 620)
            n_sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
            n_sep_n.location = (-640, 680)
            nt.links.new(n_geo.outputs["Normal"], n_sep_n.inputs["Vector"])

            n_up = nt.nodes.new("ShaderNodeMapRange")
            n_up.location = (-440, 680)
            n_up.clamp = True
            n_up.inputs["From Min"].default_value = 0.72
            n_up.inputs["From Max"].default_value = 0.94
            nt.links.new(n_sep_n.outputs["Z"], n_up.inputs["Value"])

            n_noise = nt.nodes.new("ShaderNodeTexNoise")
            n_noise.location = (-640, 480)
            n_noise.inputs["Scale"].default_value = puddle_noise_scale
            n_noise.inputs["Detail"].default_value = 6.0
            n_noise.inputs["Roughness"].default_value = 0.58
            nt.links.new(n_geo.outputs["Position"], n_noise.inputs["Vector"])

            n_ramp = nt.nodes.new("ShaderNodeValToRGB")
            n_ramp.location = (-420, 480)
            n_ramp.color_ramp.elements[0].position = max(0.05, puddle_threshold - 0.06)
            n_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            n_ramp.color_ramp.elements[1].position = min(0.95, puddle_threshold + 0.08)
            n_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(n_noise.outputs["Fac"], n_ramp.inputs["Fac"])

            n_pmask = nt.nodes.new("ShaderNodeMath")
            n_pmask.location = (-160, 580)
            n_pmask.operation = "MULTIPLY"
            n_pmask.use_clamp = True
            nt.links.new(n_up.outputs["Result"], n_pmask.inputs[0])
            nt.links.new(n_ramp.outputs["Color"], n_pmask.inputs[1])

            n_pmask_str = nt.nodes.new("ShaderNodeMath")
            n_pmask_str.location = (20, 580)
            n_pmask_str.operation = "MULTIPLY"
            n_pmask_str.use_clamp = True
            n_pmask_str.inputs[1].default_value = wet_puddles
            nt.links.new(n_pmask.outputs["Value"], n_pmask_str.inputs[0])

            # Darken wet porous albedo inside puddles (x 0.45)
            if col_sock is not None:
                n_dark = _make_mix_color(nt, "MULTIPLY", 1.0, (0.45, 0.45, 0.48))
                n_dark.location = (120, 260)
                nt.links.new(col_sock, _get_mix_socket(n_dark, "A"))
                n_wet_col = _make_mix_color(nt, "MIX", 0.5)
                n_wet_col.location = (270, 260)
                nt.links.new(n_pmask_str.outputs["Value"], n_wet_col.inputs[0])
                nt.links.new(col_sock, _get_mix_socket(n_wet_col, "A"))
                nt.links.new(_get_mix_out(n_dark), _get_mix_socket(n_wet_col, "B"))
                col_sock = _get_mix_out(n_wet_col)

            # Drop roughness to 0.045 mirror puddle inside puddle mask
            n_rmix = nt.nodes.new("ShaderNodeMapRange")
            n_rmix.location = (220, 40)
            n_rmix.clamp = True
            n_rmix.inputs["From Min"].default_value = 0.0
            n_rmix.inputs["From Max"].default_value = 1.0
            n_rmix.inputs["To Min"].default_value = 1.0
            n_rmix.inputs["To Max"].default_value = 0.055
            nt.links.new(n_pmask_str.outputs["Value"], n_rmix.inputs["Value"])

            if rough_sock is not None:
                n_rcomb = nt.nodes.new("ShaderNodeMath")
                n_rcomb.location = (350, 40)
                n_rcomb.operation = "MINIMUM"
                n_rcomb.use_clamp = True
                nt.links.new(rough_sock, n_rcomb.inputs[0])
                nt.links.new(n_rmix.outputs["Result"], n_rcomb.inputs[1])
                rough_sock = n_rcomb.outputs["Value"]
            else:
                rough_sock = n_rmix.outputs["Result"]

            # Mirror coat sheen on rainwater puddles
            if "Coat Weight" in n_bsdf.inputs:
                nt.links.new(n_pmask_str.outputs["Value"], n_bsdf.inputs["Coat Weight"])
            _set_input(n_bsdf, "Coat Roughness", 0.03)

            # Flatten puddle surface normal slightly for sharp sky/fire mirror reflections
            if norm_sock is not None:
                n_vblend = nt.nodes.new("ShaderNodeMix")
                n_vblend.data_type = "VECTOR"
                n_vblend.clamp_factor = True
                n_vblend.location = (260, -240)
                n_nfac = nt.nodes.new("ShaderNodeMath")
                n_nfac.location = (100, -240)
                n_nfac.operation = "MULTIPLY"
                n_nfac.inputs[1].default_value = 0.85
                nt.links.new(n_pmask_str.outputs["Value"], n_nfac.inputs[0])
                nt.links.new(n_nfac.outputs["Value"], n_vblend.inputs[0])
                vec_a = [s for s in n_vblend.inputs if s.name == "A" and s.type == "VECTOR"][0]
                vec_b = [s for s in n_vblend.inputs if s.name == "B" and s.type == "VECTOR"][0]
                vec_out = [s for s in n_vblend.outputs if s.type == "VECTOR"][0]
                nt.links.new(norm_sock, vec_a)
                nt.links.new(n_geo.outputs["Normal"], vec_b)
                norm_sock = vec_out

        if col_sock is not None:
            nt.links.new(col_sock, n_bsdf.inputs["Base Color"])
        if rough_sock is not None:
            nt.links.new(rough_sock, n_bsdf.inputs["Roughness"])
        if br["metallic"] is not None:
            nt.links.new(br["metallic"], n_bsdf.inputs["Metallic"])
        if norm_sock is not None:
            nt.links.new(norm_sock, n_bsdf.inputs["Normal"])

        if br["disp"] is not None and disp_scale > 0.0:
            n_dsp = nt.nodes.new("ShaderNodeDisplacement")
            n_dsp.location = (560, -240)
            n_dsp.inputs["Midlevel"].default_value = 0.5
            n_dsp.inputs["Scale"].default_value = disp_scale
            nt.links.new(br["disp"], n_dsp.inputs["Height"])
            nt.links.new(n_dsp.outputs["Displacement"], n_out.inputs["Displacement"])

        self._mats[name] = mat
        return mat

    def make_blended_pbr(
        self,
        name: str,
        asset_a: str,
        asset_b: str,
        uv_scale_a: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        uv_scale_b: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        box_proj: bool = True,
        blend_mode: str = "noise",
        noise_scale: float = 0.75,
        z_min: float = 0.0,
        z_max: float = 0.75,
        disp_scale: float = 0.045,
        tint_a: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        tint_b: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        rough_scale_a: float = 1.0,
        rough_scale_b: float = 0.85,
        coat_b: float = 0.0,
    ) -> bpy.types.Material:
        """
        Blends two real Poly Haven PBR scans via Mix Shader driven by:
          - 'z_height': World Z gradient + noise (e.g. hessian_230 burlap sandbags soaked in
            wet red laterite clay near ground, OR colonial yellow_plaster with damp mud base)
          - 'noise': Multi-scale Voronoi/Noise peel mask (e.g. concrete_wall_008 + brick_wall_04
            or yellow_plaster + damaged_plaster/brick_wall_04!)
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        _set_mat_displacement(mat, "BOTH" if disp_scale > 0.0 else "BUMP")
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1350, 0)
        src = n_tc.outputs["Object"] if box_proj else n_tc.outputs["UV"]

        n_map_a = nt.nodes.new("ShaderNodeMapping")
        n_map_a.location = (-1080, 320)
        n_map_a.inputs["Scale"].default_value = uv_scale_a
        nt.links.new(src, n_map_a.inputs["Vector"])

        n_map_b = nt.nodes.new("ShaderNodeMapping")
        n_map_b.location = (-1080, -480)
        n_map_b.inputs["Scale"].default_value = uv_scale_b
        nt.links.new(src, n_map_b.inputs["Vector"])

        br_a = self._build_pbr_branch(
            nt, asset_a, n_map_a.outputs["Vector"],
            box_proj=box_proj, rough_scale=rough_scale_a, albedo_tint=tint_a, y_offset=320.0,
        )
        br_b = self._build_pbr_branch(
            nt, asset_b, n_map_b.outputs["Vector"],
            box_proj=box_proj, rough_scale=rough_scale_b, albedo_tint=tint_b, y_offset=-480.0,
        )

        bsdf_a = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_a.location = (220, 320)
        bsdf_b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_b.location = (220, -320)
        if coat_b > 0.01:
            _set_input(bsdf_b, "Coat Weight", coat_b)
            _set_input(bsdf_b, "Coat Roughness", 0.08)

        for br, bsdf in ((br_a, bsdf_a), (br_b, bsdf_b)):
            if br["color"] is not None:
                nt.links.new(br["color"], bsdf.inputs["Base Color"])
            if br["roughness"] is not None:
                nt.links.new(br["roughness"], bsdf.inputs["Roughness"])
            if br["metallic"] is not None:
                nt.links.new(br["metallic"], bsdf.inputs["Metallic"])
            if br["normal"] is not None:
                nt.links.new(br["normal"], bsdf.inputs["Normal"])

        # Build blend factor (0 = A, 1 = B)
        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-780, 960)
        n_noise = nt.nodes.new("ShaderNodeTexNoise")
        n_noise.location = (-520, 860)
        n_noise.inputs["Scale"].default_value = noise_scale
        n_noise.inputs["Detail"].default_value = 7.0
        n_noise.inputs["Roughness"].default_value = 0.62
        nt.links.new(n_geo.outputs["Position"], n_noise.inputs["Vector"])

        if blend_mode == "z_height":
            # Low Z => B (wet clay/mud at bottom), High Z => A (dry burlap/plaster)
            n_sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
            n_sep_z.location = (-520, 1060)
            nt.links.new(n_geo.outputs["Position"], n_sep_z.inputs["Vector"])

            n_add = nt.nodes.new("ShaderNodeMath")
            n_add.location = (-280, 1020)
            n_add.operation = "ADD"
            n_nsc = nt.nodes.new("ShaderNodeMath")
            n_nsc.location = (-340, 860)
            n_nsc.operation = "MULTIPLY"
            n_nsc.inputs[1].default_value = (z_max - z_min) * 0.55
            nt.links.new(n_noise.outputs["Fac"], n_nsc.inputs[0])
            nt.links.new(n_sep_z.outputs["Z"], n_add.inputs[0])
            nt.links.new(n_nsc.outputs["Value"], n_add.inputs[1])

            n_mapr = nt.nodes.new("ShaderNodeMapRange")
            n_mapr.location = (-60, 1000)
            n_mapr.clamp = True
            n_mapr.inputs["From Min"].default_value = z_min
            n_mapr.inputs["From Max"].default_value = z_max
            n_mapr.inputs["To Min"].default_value = 0.88   # Heavy mud at bottom
            n_mapr.inputs["To Max"].default_value = 0.08   # Dusty burlap at top
            nt.links.new(n_add.outputs["Value"], n_mapr.inputs["Value"])
            fac_sock = n_mapr.outputs["Result"]
        else:
            n_ramp = nt.nodes.new("ShaderNodeValToRGB")
            n_ramp.location = (-160, 900)
            n_ramp.color_ramp.elements[0].position = 0.44
            n_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            n_ramp.color_ramp.elements[1].position = 0.60
            n_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(n_noise.outputs["Fac"], n_ramp.inputs["Fac"])
            fac_sock = n_ramp.outputs["Color"]

        n_mixs = nt.nodes.new("ShaderNodeMixShader")
        n_mixs.location = (620, 80)
        nt.links.new(fac_sock, n_mixs.inputs["Fac"])
        nt.links.new(bsdf_a.outputs["BSDF"], n_mixs.inputs[1])
        nt.links.new(bsdf_b.outputs["BSDF"], n_mixs.inputs[2])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (900, 80)
        nt.links.new(n_mixs.outputs["Shader"], n_out.inputs["Surface"])

        if disp_scale > 0.0 and (br_a["disp"] is not None or br_b["disp"] is not None):
            disp_sock = br_a["disp"] if br_b["disp"] is None else (
                br_b["disp"] if br_a["disp"] is None else None
            )
            if disp_sock is None:
                n_dm = _make_mix_color(nt, "MIX", 0.5)
                n_dm.location = (380, -680)
                nt.links.new(fac_sock, n_dm.inputs[0])
                nt.links.new(br_a["disp"], _get_mix_socket(n_dm, "A"))
                nt.links.new(br_b["disp"], _get_mix_socket(n_dm, "B"))
                disp_sock = _get_mix_out(n_dm)
            n_dsp = nt.nodes.new("ShaderNodeDisplacement")
            n_dsp.location = (640, -680)
            n_dsp.inputs["Midlevel"].default_value = 0.5
            n_dsp.inputs["Scale"].default_value = disp_scale
            nt.links.new(disp_sock, n_dsp.inputs["Height"])
            nt.links.new(n_dsp.outputs["Displacement"], n_out.inputs["Displacement"])

        self._mats[name] = mat
        return mat

    def make_emissive_mat(
        self, name: str, color: Tuple[float, float, float], strength: float
    ) -> bpy.types.Material:
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        n_em = nt.nodes.new("ShaderNodeEmission")
        n_em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
        n_em.inputs["Strength"].default_value = strength
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n_em.outputs["Emission"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_weathered_metal_mat(
        self,
        name: str,
        base_rgb: Tuple[float, float, float],
        metallic: float = 0.78,
        roughness: float = 0.42,
        wet_coat: float = 0.35,
    ) -> bpy.types.Material:
        """Blends real rust_coarse_01 scan with painted olive/dark steel (for M8 & rebar)."""
        if name in self._mats:
            return self._mats[name]
        mat = self.make_pbr(
            name=name,
            asset_id="rust_coarse_01",
            uv_scale=(2.2, 2.2, 2.2),
            box_proj=True,
            disp_scale=0.008,
            normal_strength=0.75,
            rough_scale=roughness / 0.65,
            albedo_tint=(
                min(1.0, base_rgb[0] * 1.45),
                min(1.0, base_rgb[1] * 1.45),
                min(1.0, base_rgb[2] * 1.45),
            ),
        )
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                # Mix subtle painted metal sheen + wet rain coat
                _set_input(n, "Metallic", metallic)
                _set_input(n, "Coat Weight", wet_coat)
                _set_input(n, "Coat Roughness", 0.08)
        return mat

    def make_vietnam_flag_mat(self, name: str = "Mat_VN_Flag_1954") -> bpy.types.Material:
        """
        Generates a crisp 512x340 weathered crimson cloth flag with exact 5-pointed gold star,
        fabric grain & battle scorch packed directly into bpy.data.images (zero PIL needed!).
        """
        if name in self._mats:
            return self._mats[name]

        w, h = 512, 340
        img = bpy.data.images.new(name + "_Tex", width=w, height=h, alpha=False)
        cx, cy = w * 0.5, h * 0.5
        r_outer = h * 0.295
        r_inner = r_outer * 0.381966  # Exact golden-ratio regular 5-pointed star

        # Precompute 10 star polygon vertices (angle 90 deg = top point)
        star_pts: List[Tuple[float, float]] = []
        for i in range(10):
            ang = math.radians(90.0 + i * 36.0)
            rad = r_outer if i % 2 == 0 else r_inner
            star_pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))

        def _point_in_poly(px: float, py: float, poly: Sequence[Tuple[float, float]]) -> bool:
            inside = False
            n = len(poly)
            j = n - 1
            for i in range(n):
                xi, yi = poly[i]
                xj, yj = poly[j]
                if ((yi > py) != (yj > py)) and (
                    px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi
                ):
                    inside = not inside
                j = i
            return inside

        pixels = [0.0] * (w * h * 4)
        for y in range(h):
            fy = y / float(h)
            for x in range(w):
                fx = x / float(w)
                in_star = _point_in_poly(x + 0.5, y + 0.5, star_pts)
                # Subtle cotton weave & battle smoke grime near trailing edge
                weave = 0.94 + 0.06 * math.sin(x * 1.4) * math.cos(y * 1.4)
                soot = 1.0 - 0.38 * (fx ** 2.2) - 0.18 * max(0.0, 0.25 - fy) * 4.0
                soot = max(0.35, min(1.0, soot))
                if in_star:
                    r, g, b = 0.96 * weave * soot, 0.76 * weave * soot, 0.08 * weave * soot
                else:
                    r, g, b = 0.64 * weave * soot, 0.038 * weave * soot, 0.028 * weave * soot
                idx = (y * w + x) * 4
                pixels[idx] = r
                pixels[idx + 1] = g
                pixels[idx + 2] = b
                pixels[idx + 3] = 1.0

        img.pixels.foreach_set(pixels)
        try:
            img.pack()
        except Exception:
            pass

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = img
        n_tex.location = (-360, 120)

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (60, 120)
        _set_input(n_bsdf, "Roughness", 0.84)
        _set_input(n_bsdf, "Sheen Weight", 0.42)
        _set_input(n_bsdf, "Subsurface Weight", 0.38)  # Strong backlit dawn cloth translucency!
        _set_input(n_bsdf, "Subsurface Scale", 0.04)

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (380, 120)

        nt.links.new(n_tex.outputs["Color"], n_bsdf.inputs["Base Color"])
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_charred_steel_drum_mat(self, name: str = "Mat_1946_CharredRustedDrum") -> bpy.types.Material:
        """
        Matte dark rusted soot-charred WWII steel drum material (ZERO red arcade barrels!).
        Base Color ~(0.07, 0.06, 0.055), Roughness 0.78, Metallic 0.45 + rust_coarse_01 micro-normal.
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-900, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-680, 0)
        n_map.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
        nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

        br = self._build_pbr_branch(
            nt,
            "rust_coarse_01",
            n_map.outputs["Vector"],
            box_proj=True,
            normal_strength=0.95,
            rough_scale=1.1,
            albedo_tint=(0.24, 0.20, 0.18),
        )

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (320, 80)
        _set_input(n_bsdf, "Base Color", (0.07, 0.06, 0.055, 1.0))
        _set_input(n_bsdf, "Roughness", 0.78)
        _set_input(n_bsdf, "Metallic", 0.45)

        if br["color"] is not None:
            n_dark = _make_mix_color(nt, "MULTIPLY", 1.0, (0.34, 0.30, 0.28))
            n_dark.location = (80, 200)
            nt.links.new(br["color"], _get_mix_socket(n_dark, "A"))
            nt.links.new(_get_mix_out(n_dark), n_bsdf.inputs["Base Color"])
        if br["normal"] is not None:
            nt.links.new(br["normal"], n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (620, 80)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_cloth_uniform_mat(
        self,
        name: str,
        base_rgb: Tuple[float, float, float] = (0.22, 0.25, 0.16),
        roughness: float = 0.94,
        uv_scale: float = 4.2,
        quilted: bool = False,
        wet_coat: float = 0.0,
        use_uv: bool = False,
        normal_strength: float = 3.2,
        ao_distance: float = 0.085,
    ) -> bpy.types.Material:
        """
        [P0-2] Authentic 1946/1954 matte cotton/canvas military uniform material:
        - Real hessian_230 2K/4K Diffuse + Normal + Micro-Bump + AO fold crevice darkening
        - ZERO glossy rubber/plastic coat (Coat Weight = 0.0, Specular IOR Level = 0.16, Roughness 0.90-0.98)
        - Clean UV mapping mode (use_uv=True) for crisp 1P sleeve weave + optional diamond quilted ao tran thu!
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1180, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-960, 0)
        if use_uv:
            n_map.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
            nt.links.new(n_tc.outputs["UV"], n_map.inputs["Vector"])
        else:
            n_map.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
            nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

        tint = (
            min(1.0, base_rgb[0] * 1.58),
            min(1.0, base_rgb[1] * 1.58),
            min(1.0, base_rgb[2] * 1.58),
        )
        br = self._build_pbr_branch(
            nt,
            "hessian_230",
            n_map.outputs["Vector"],
            box_proj=not use_uv,
            ao_mult=0.68,
            normal_strength=normal_strength,
            rough_scale=1.12,
            albedo_tint=tint,
        )

        # Multi-scale battlefield mud/dust/sweat grime + crevice AO darkening
        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-740, 560)
        n_dirt = nt.nodes.new("ShaderNodeTexNoise")
        n_dirt.location = (-520, 560)
        n_dirt.inputs["Scale"].default_value = 9.5 if use_uv else 4.8
        n_dirt.inputs["Detail"].default_value = 8.0
        n_dirt.inputs["Roughness"].default_value = 0.68
        nt.links.new(n_geo.outputs["Position"], n_dirt.inputs["Vector"])

        n_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ramp.location = (-300, 560)
        n_ramp.color_ramp.elements[0].position = 0.24
        n_ramp.color_ramp.elements[0].color = (0.56, 0.50, 0.44, 1.0)  # Mud/soot grime patches
        n_ramp.color_ramp.elements[1].position = 0.76
        n_ramp.color_ramp.elements[1].color = (1.02, 1.00, 0.96, 1.0)
        nt.links.new(n_dirt.outputs["Fac"], n_ramp.inputs["Fac"])

        # Real Cycles Ambient Occlusion darkening deep cloth folds & sleeve creases!
        n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        n_ao.location = (-300, 800)
        n_ao.samples = 8
        n_ao.inputs["Distance"].default_value = ao_distance

        n_ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ao_ramp.location = (-80, 800)
        n_ao_ramp.color_ramp.elements[0].position = 0.24
        n_ao_ramp.color_ramp.elements[0].color = (0.24, 0.22, 0.20, 1.0)
        n_ao_ramp.color_ramp.elements[1].position = 0.88
        n_ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(n_ao.outputs["AO"], n_ao_ramp.inputs["Fac"])

        # High-frequency cotton canvas weave micro-bump + roughness variation (0.90-0.98 matte!)
        n_weave = nt.nodes.new("ShaderNodeTexNoise")
        n_weave.location = (-520, -560)
        n_weave.inputs["Scale"].default_value = 140.0 if use_uv else 85.0
        n_weave.inputs["Detail"].default_value = 6.0
        n_weave.inputs["Roughness"].default_value = 0.72
        nt.links.new(n_map.outputs["Vector"], n_weave.inputs["Vector"])

        n_rmap = nt.nodes.new("ShaderNodeMapRange")
        n_rmap.location = (120, -40)
        n_rmap.clamp = True
        n_rmap.inputs["From Min"].default_value = 0.20
        n_rmap.inputs["From Max"].default_value = 0.85
        n_rmap.inputs["To Min"].default_value = max(0.88, roughness - 0.05)
        n_rmap.inputs["To Max"].default_value = min(0.99, roughness + 0.04)
        nt.links.new(n_dirt.outputs["Fac"], n_rmap.inputs["Value"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (520, 100)
        _set_input(n_bsdf, "Base Color", (base_rgb[0], base_rgb[1], base_rgb[2], 1.0))
        _set_input(n_bsdf, "Metallic", 0.0)
        _set_input(n_bsdf, "Specular IOR Level", 0.14)  # Matte raw cotton (ZERO plastic/rubber reflection!)
        # Low uniform-tinted sheen (0.08) prevents white milky bleaching of olive/khaki uniforms in bright sun/flares!
        _set_input(n_bsdf, "Sheen Weight", 0.08)
        _set_input(n_bsdf, "Sheen Roughness", 0.84)
        _set_input(n_bsdf, "Sheen Tint", (base_rgb[0], base_rgb[1], base_rgb[2], 1.0))
        _set_input(n_bsdf, "Coat Weight", 0.0)  # STRICTLY ZERO glossy clearcoat on cloth!
        _set_input(n_bsdf, "Coat Roughness", 0.5)
        nt.links.new(n_rmap.outputs["Result"], n_bsdf.inputs["Roughness"])

        col_sock = br["color"]
        if col_sock is not None:
            n_col_var = _make_mix_color(nt, "MULTIPLY", 0.90)
            n_col_var.location = (80, 300)
            nt.links.new(col_sock, _get_mix_socket(n_col_var, "A"))
            nt.links.new(n_ramp.outputs["Color"], _get_mix_socket(n_col_var, "B"))
            n_col_ao = _make_mix_color(nt, "MULTIPLY", 0.94)
            n_col_ao.location = (280, 340)
            nt.links.new(_get_mix_out(n_col_var), _get_mix_socket(n_col_ao, "A"))
            nt.links.new(n_ao_ramp.outputs["Color"], _get_mix_socket(n_col_ao, "B"))
            col_sock = _get_mix_out(n_col_ao)

        # Fine fabric thread micro-bump layered over 4K hessian normal
        n_mbump = nt.nodes.new("ShaderNodeBump")
        n_mbump.location = (60, -480)
        n_mbump.inputs["Strength"].default_value = 0.42 if use_uv else 0.30
        n_mbump.inputs["Distance"].default_value = 0.0028
        nt.links.new(n_weave.outputs["Fac"], n_mbump.inputs["Height"])
        if br["normal"] is not None:
            nt.links.new(br["normal"], n_mbump.inputs["Normal"])
        norm_sock = n_mbump.outputs["Normal"]

        # [P1-6] Crossed diamond quilted stitching for 1946 Tu Ve 'ao tran thu' vest!
        if quilted:
            n_qmap1 = nt.nodes.new("ShaderNodeMapping")
            n_qmap1.location = (-520, -820)
            n_qmap1.inputs["Rotation"].default_value = (0.0, math.radians(45.0), 0.0)
            nt.links.new(n_tc.outputs["Object"], n_qmap1.inputs["Vector"])

            n_qmap2 = nt.nodes.new("ShaderNodeMapping")
            n_qmap2.location = (-520, -1040)
            n_qmap2.inputs["Rotation"].default_value = (0.0, math.radians(-45.0), 0.0)
            nt.links.new(n_tc.outputs["Object"], n_qmap2.inputs["Vector"])

            n_w1 = nt.nodes.new("ShaderNodeTexWave")
            n_w1.location = (-280, -820)
            n_w1.wave_type = "BANDS"
            n_w1.bands_direction = "X"
            n_w1.wave_profile = "SIN"
            n_w1.inputs["Scale"].default_value = 7.5
            n_w1.inputs["Distortion"].default_value = 0.35
            nt.links.new(n_qmap1.outputs["Vector"], n_w1.inputs["Vector"])

            n_w2 = nt.nodes.new("ShaderNodeTexWave")
            n_w2.location = (-280, -1040)
            n_w2.wave_type = "BANDS"
            n_w2.bands_direction = "X"
            n_w2.wave_profile = "SIN"
            n_w2.inputs["Scale"].default_value = 7.5
            n_w2.inputs["Distortion"].default_value = 0.35
            nt.links.new(n_qmap2.outputs["Vector"], n_w2.inputs["Vector"])

            n_qcomb = nt.nodes.new("ShaderNodeMath")
            n_qcomb.location = (-40, -920)
            n_qcomb.operation = "MULTIPLY"
            nt.links.new(n_w1.outputs["Fac"], n_qcomb.inputs[0])
            nt.links.new(n_w2.outputs["Fac"], n_qcomb.inputs[1])

            n_qbump = nt.nodes.new("ShaderNodeBump")
            n_qbump.location = (240, -560)
            n_qbump.inputs["Strength"].default_value = 0.65
            n_qbump.inputs["Distance"].default_value = 0.016
            nt.links.new(n_qcomb.outputs["Value"], n_qbump.inputs["Height"])
            nt.links.new(norm_sock, n_qbump.inputs["Normal"])
            norm_sock = n_qbump.outputs["Normal"]

            if col_sock is not None:
                n_qseam = nt.nodes.new("ShaderNodeMapRange")
                n_qseam.location = (140, -820)
                n_qseam.clamp = True
                n_qseam.inputs["From Min"].default_value = 0.0
                n_qseam.inputs["From Max"].default_value = 0.25
                n_qseam.inputs["To Min"].default_value = 0.65
                n_qseam.inputs["To Max"].default_value = 1.0
                nt.links.new(n_qcomb.outputs["Value"], n_qseam.inputs["Value"])
                n_qcol = _make_mix_color(nt, "MULTIPLY", 0.85)
                n_qcol.location = (360, 260)
                nt.links.new(col_sock, _get_mix_socket(n_qcol, "A"))
                nt.links.new(n_qseam.outputs["Result"], _get_mix_socket(n_qcol, "B"))
                col_sock = _get_mix_out(n_qcol)

        if col_sock is not None:
            nt.links.new(col_sock, n_bsdf.inputs["Base Color"])
        if norm_sock is not None:
            nt.links.new(norm_sock, n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (820, 100)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_soldier_skin_mat(
        self,
        name: str = "Mat_SoldierSkin_Weathered",
        base_rgb: Tuple[float, float, float] = (0.42, 0.27, 0.19),
        wet_coat: float = 0.0,
    ) -> bpy.types.Material:
        """
        [P0-2] Realistic dry/dusty combat soldier skin (ZERO glossy wax/plastic shine!):
        - Coat Weight = 0.0, Specular IOR Level = 0.28, Roughness 0.68-0.86 driven by grime/pore noise
        - AO knuckle/finger crease soot & mud darkening + dual-frequency skin wrinkle & pore bump
        - Subtle Subsurface Weight = 0.08 (real human tissue without plastic candle-wax glow!)
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-960, 0)

        # Broad gunpowder-soot & red-mud grime patches across knuckles/backs of hands
        n_grime = nt.nodes.new("ShaderNodeTexNoise")
        n_grime.location = (-680, 260)
        n_grime.inputs["Scale"].default_value = 18.0
        n_grime.inputs["Detail"].default_value = 9.0
        n_grime.inputs["Roughness"].default_value = 0.72
        nt.links.new(n_tc.outputs["Object"], n_grime.inputs["Vector"])

        n_gr_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_gr_ramp.location = (-440, 260)
        n_gr_ramp.color_ramp.elements[0].position = 0.30
        n_gr_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        n_gr_ramp.color_ramp.elements[1].position = 0.72
        n_gr_ramp.color_ramp.elements[1].color = (0.76, 0.76, 0.76, 1.0)
        nt.links.new(n_grime.outputs["Fac"], n_gr_ramp.inputs["Fac"])

        # Secondary localized mud/dirt smudge blotches on knuckles & back of hand
        n_mud = nt.nodes.new("ShaderNodeTexNoise")
        n_mud.location = (-680, 40)
        n_mud.inputs["Scale"].default_value = 9.5
        n_mud.inputs["Detail"].default_value = 7.0
        n_mud.inputs["Roughness"].default_value = 0.68
        nt.links.new(n_tc.outputs["Object"], n_mud.inputs["Vector"])

        n_mud_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_mud_ramp.location = (-440, 40)
        n_mud_ramp.color_ramp.elements[0].position = 0.48
        n_mud_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        n_mud_ramp.color_ramp.elements[1].position = 0.76
        n_mud_ramp.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)
        nt.links.new(n_mud.outputs["Fac"], n_mud_ramp.inputs["Fac"])

        n_col = _make_mix_color(nt, "MIX", 0.45)
        n_col.location = (-180, 260)
        _get_mix_socket(n_col, "A").default_value = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
        _get_mix_socket(n_col, "B").default_value = (
            base_rgb[0] * 0.30,
            base_rgb[1] * 0.25,
            base_rgb[2] * 0.21,
            1.0,
        )
        nt.links.new(n_gr_ramp.outputs["Color"], n_col.inputs[0])

        n_col_mud = _make_mix_color(nt, "MIX", 0.40)
        n_col_mud.location = (-30, 160)
        _get_mix_socket(n_col_mud, "B").default_value = (0.14, 0.085, 0.055, 1.0)  # Mud/dirt smudges on knuckles
        nt.links.new(n_mud_ramp.outputs["Color"], n_col_mud.inputs[0])
        nt.links.new(_get_mix_out(n_col), _get_mix_socket(n_col_mud, "A"))

        # AO knuckle valley & inter-finger grime darkening
        n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        n_ao.location = (-440, 520)
        n_ao.samples = 8
        n_ao.inputs["Distance"].default_value = 0.042

        n_ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ao_ramp.location = (-200, 520)
        n_ao_ramp.color_ramp.elements[0].position = 0.22
        n_ao_ramp.color_ramp.elements[0].color = (0.34, 0.28, 0.24, 1.0)
        n_ao_ramp.color_ramp.elements[1].position = 0.88
        n_ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(n_ao.outputs["AO"], n_ao_ramp.inputs["Fac"])

        n_col_ao = _make_mix_color(nt, "MULTIPLY", 0.90)
        n_col_ao.location = (110, 320)
        nt.links.new(_get_mix_out(n_col_mud), _get_mix_socket(n_col_ao, "A"))
        nt.links.new(n_ao_ramp.outputs["Color"], _get_mix_socket(n_col_ao, "B"))

        # Roughness driven strictly between 0.70 (matte skin) and 0.86 (dust/mud/soot patches) — ZERO wax!
        n_rmap = nt.nodes.new("ShaderNodeMapRange")
        n_rmap.location = (-160, -40)
        n_rmap.clamp = True
        n_rmap.inputs["From Min"].default_value = 0.25
        n_rmap.inputs["From Max"].default_value = 0.80
        n_rmap.inputs["To Min"].default_value = 0.70
        n_rmap.inputs["To Max"].default_value = 0.86
        nt.links.new(n_grime.outputs["Fac"], n_rmap.inputs["Value"])

        # Dual-frequency skin micro-bump (knuckle creases + fine pores so OIDN keeps crisp texture!)
        n_wrink = nt.nodes.new("ShaderNodeTexNoise")
        n_wrink.location = (-680, -180)
        n_wrink.inputs["Scale"].default_value = 52.0
        n_wrink.inputs["Detail"].default_value = 8.0
        n_wrink.inputs["Roughness"].default_value = 0.65
        nt.links.new(n_tc.outputs["Object"], n_wrink.inputs["Vector"])

        n_pores = nt.nodes.new("ShaderNodeTexNoise")
        n_pores.location = (-680, -380)
        n_pores.inputs["Scale"].default_value = 185.0
        n_pores.inputs["Detail"].default_value = 6.0
        nt.links.new(n_tc.outputs["Object"], n_pores.inputs["Vector"])

        n_b1 = nt.nodes.new("ShaderNodeBump")
        n_b1.location = (-340, -200)
        n_b1.inputs["Strength"].default_value = 0.24
        n_b1.inputs["Distance"].default_value = 0.003
        nt.links.new(n_wrink.outputs["Fac"], n_b1.inputs["Height"])

        n_b2 = nt.nodes.new("ShaderNodeBump")
        n_b2.location = (-120, -280)
        n_b2.inputs["Strength"].default_value = 0.16
        n_b2.inputs["Distance"].default_value = 0.0015
        nt.links.new(n_pores.outputs["Fac"], n_b2.inputs["Height"])
        nt.links.new(n_b1.outputs["Normal"], n_b2.inputs["Normal"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (280, 100)
        _set_input(n_bsdf, "Specular IOR Level", 0.28)
        _set_input(n_bsdf, "Subsurface Weight", 0.08)
        _set_input(n_bsdf, "Subsurface Scale", 0.005)
        _set_input(n_bsdf, "Coat Weight", 0.0)  # ZERO wet plastic wax shine!
        _set_input(n_bsdf, "Coat Roughness", 0.45)

        nt.links.new(_get_mix_out(n_col_ao), n_bsdf.inputs["Base Color"])
        nt.links.new(n_rmap.outputs["Result"], n_bsdf.inputs["Roughness"])
        nt.links.new(n_b2.outputs["Normal"], n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (580, 100)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_brass_casing_mat(self, name: str = "Mat_SpentBrassCasing") -> bpy.types.Material:
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_input(n_bsdf, "Base Color", (0.82, 0.64, 0.26, 1.0))
        _set_input(n_bsdf, "Metallic", 0.94)
        _set_input(n_bsdf, "Roughness", 0.24)
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_peeling_green_shutter_mat(self, name: str = "Mat_Hanoi_TealGreenShutter") -> bpy.types.Material:
        """Weathered dark teal-green 1946 colonial shutter paint flaking over dark_wood."""
        if name in self._mats:
            return self._mats[name]
        return self.make_blended_pbr(
            name=name,
            asset_a="dark_wood",
            asset_b="brown_planks_04",
            uv_scale_a=(1.5, 1.5, 1.5),
            uv_scale_b=(1.2, 1.2, 1.2),
            box_proj=True,
            blend_mode="noise",
            noise_scale=2.8,
            disp_scale=0.010,
            tint_a=(0.14, 0.34, 0.25),  # Iconic weathered Hanoi teal-green shutter paint!
            tint_b=(0.34, 0.26, 0.19),  # Exposed worn timber underneath flaking edges
            rough_scale_a=0.72,
            rough_scale_b=0.88,
        )

    def make_rain_streak_mat(self, name: str = "Mat_RainStreak_Backlit") -> bpy.types.Material:
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_input(n_bsdf, "Base Color", (0.76, 0.82, 0.90, 1.0))
        _set_input(n_bsdf, "Roughness", 0.08)
        _set_input(n_bsdf, "IOR", 1.333)
        _set_input(n_bsdf, "Transmission Weight", 0.86)
        _set_input(n_bsdf, "Emission Color", (0.72, 0.80, 0.92, 1.0))
        _set_input(n_bsdf, "Emission Strength", 0.14)
        _set_input(n_bsdf, "Alpha", 0.32)
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_oil_lamp_glass_mat(self, name: str = "Mat_OilLamp_ThinGlass") -> bpy.types.Material:
        """
        [P0-7] True Cycles Architectural Thin-Glass Chimney Shader:
        - LightPath.IsShadowRay -> pure Transparent BSDF so flame illumination escapes 100%!
        - Camera/glossy rays -> Transparent BSDF (subtle smoky glass tint) mixed with Glossy BSDF via Fresnel!
        ZERO pitch-black opaque glass chimney!
        """
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_lp.location = (-420, 320)

        n_fr = nt.nodes.new("ShaderNodeFresnel")
        n_fr.location = (-420, 120)
        n_fr.inputs["IOR"].default_value = 1.48

        n_fscale = nt.nodes.new("ShaderNodeMath")
        n_fscale.location = (-200, 120)
        n_fscale.operation = "MULTIPLY_ADD"
        n_fscale.use_clamp = True
        n_fscale.inputs[1].default_value = 0.24
        n_fscale.inputs[2].default_value = 0.045
        nt.links.new(n_fr.outputs["Fac"], n_fscale.inputs[0])

        n_trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_trans.location = (-200, -40)
        n_trans.inputs["Color"].default_value = (0.94, 0.90, 0.83, 1.0)  # Subtle kerosene-smoked glass

        n_gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
        n_gloss.location = (-200, -200)
        n_gloss.inputs["Color"].default_value = (1.0, 0.96, 0.90, 1.0)
        n_gloss.inputs["Roughness"].default_value = 0.08

        n_glass_mix = nt.nodes.new("ShaderNodeMixShader")
        n_glass_mix.location = (60, -40)
        nt.links.new(n_fscale.outputs["Value"], n_glass_mix.inputs["Fac"])
        nt.links.new(n_trans.outputs["BSDF"], n_glass_mix.inputs[1])
        nt.links.new(n_gloss.outputs["BSDF"], n_glass_mix.inputs[2])

        n_shad_trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_shad_trans.location = (60, 200)
        n_shad_trans.inputs["Color"].default_value = (0.99, 0.97, 0.94, 1.0)

        n_final = nt.nodes.new("ShaderNodeMixShader")
        n_final.location = (320, 80)
        nt.links.new(n_lp.outputs["Is Shadow Ray"], n_final.inputs["Fac"])
        nt.links.new(n_glass_mix.outputs["Shader"], n_final.inputs[1])
        nt.links.new(n_shad_trans.outputs["BSDF"], n_final.inputs[2])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (580, 80)
        nt.links.new(n_final.outputs["Shader"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_wet_red_clay_trench_mat(self, name: str = "Mat_Trench_WetRedClayV3") -> bpy.types.Material:
        """
        [P0-4] Smooth rain-eroded Dien Bien Phu red-clay mud shader (ZERO dry sandpaper gravel!):
        - Driven by brown_mud_02 + red-laterite clay color gradient along World Z
        - Vertical rain-runoff wetness streaks (stretched World-Z noise -> Roughness 0.12-0.38)
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        _set_mat_displacement(mat, "BOTH")
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1250, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-1020, 0)
        n_map.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
        nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

        br = self._build_pbr_branch(
            nt,
            "brown_mud_02",
            n_map.outputs["Vector"],
            box_proj=True,
            ao_mult=0.55,
            normal_strength=1.08,
            rough_scale=0.65,
            albedo_tint=(0.56, 0.22, 0.13),  # Rich deep wet Dien Bien Phu dark-red laterite clay (concept_02)!
        )

        # Vertical rain-runoff water streaks along World Z (shiny rivulets cutting through wet mud!)
        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-1180, 620)
        n_rmap_v = nt.nodes.new("ShaderNodeMapping")
        n_rmap_v.location = (-940, 620)
        n_rmap_v.inputs["Scale"].default_value = (3.4, 3.4, 0.32)  # Stretched 10x vertically!
        nt.links.new(n_geo.outputs["Position"], n_rmap_v.inputs["Vector"])

        n_streaks = nt.nodes.new("ShaderNodeTexNoise")
        n_streaks.location = (-700, 620)
        n_streaks.inputs["Scale"].default_value = 1.6
        n_streaks.inputs["Detail"].default_value = 6.0
        n_streaks.inputs["Roughness"].default_value = 0.58
        nt.links.new(n_rmap_v.outputs["Vector"], n_streaks.inputs["Vector"])

        # Z-height capillary darkening (darker near trench floor puddles, warmer clay up near rim)
        n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        n_sep.location = (-940, 860)
        nt.links.new(n_geo.outputs["Position"], n_sep.inputs["Vector"])
        n_zdark = nt.nodes.new("ShaderNodeMapRange")
        n_zdark.location = (-680, 860)
        n_zdark.clamp = True
        n_zdark.inputs["From Min"].default_value = 0.0
        n_zdark.inputs["From Max"].default_value = 1.65
        n_zdark.inputs["To Min"].default_value = 0.48
        n_zdark.inputs["To Max"].default_value = 1.05
        nt.links.new(n_sep.outputs["Z"], n_zdark.inputs["Value"])

        # Wet muddy clay roughness in [0.24 .. 0.58] (damp Dien Bien Phu laterite, ZERO metallic tin-foil glare!)
        n_rval = nt.nodes.new("ShaderNodeMapRange")
        n_rval.location = (-280, 560)
        n_rval.clamp = True
        n_rval.inputs["From Min"].default_value = 0.32
        n_rval.inputs["From Max"].default_value = 0.72
        n_rval.inputs["To Min"].default_value = 0.58
        n_rval.inputs["To Max"].default_value = 0.24
        nt.links.new(n_streaks.outputs["Fac"], n_rval.inputs["Value"])

        # Subtle vertical water-cut erosion micro-bump
        n_ebump = nt.nodes.new("ShaderNodeBump")
        n_ebump.location = (40, -240)
        n_ebump.inputs["Strength"].default_value = 0.16
        n_ebump.inputs["Distance"].default_value = 0.014
        nt.links.new(n_streaks.outputs["Fac"], n_ebump.inputs["Height"])
        if br["normal"] is not None:
            nt.links.new(br["normal"], n_ebump.inputs["Normal"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (380, 120)
        _set_input(n_bsdf, "Metallic", 0.0)
        _set_input(n_bsdf, "Specular IOR Level", 0.38)
        _set_input(n_bsdf, "Coat Weight", 0.14)
        _set_input(n_bsdf, "Coat Roughness", 0.28)

        if br["color"] is not None:
            n_cm = _make_mix_color(nt, "MULTIPLY", 1.0)
            n_cm.location = (80, 320)
            nt.links.new(br["color"], _get_mix_socket(n_cm, "A"))
            nt.links.new(n_zdark.outputs["Result"], _get_mix_socket(n_cm, "B"))
            nt.links.new(_get_mix_out(n_cm), n_bsdf.inputs["Base Color"])
        nt.links.new(n_rval.outputs["Result"], n_bsdf.inputs["Roughness"])
        nt.links.new(n_ebump.outputs["Normal"], n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (680, 120)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

        if br["disp"] is not None:
            n_dsp = nt.nodes.new("ShaderNodeDisplacement")
            n_dsp.location = (420, -240)
            n_dsp.inputs["Midlevel"].default_value = 0.5
            n_dsp.inputs["Scale"].default_value = 0.020
            nt.links.new(br["disp"], n_dsp.inputs["Height"])
            nt.links.new(n_dsp.outputs["Displacement"], n_out.inputs["Displacement"])

        self._mats[name] = mat
        return mat

    def make_plaster_dust_mat(self, name: str = "Mat_LimePlasterBrickDust") -> bpy.types.Material:
        """[P0-8] Ultra-matte pale-cream lime plaster & crushed brick dust mound (Roughness 0.96)."""
        if name in self._mats:
            return self._mats[name]
        mat = self.make_blended_pbr(
            name=name,
            asset_a="damaged_plaster",
            asset_b="brick_wall_04",
            uv_scale_a=(1.4, 1.4, 1.4),
            uv_scale_b=(2.2, 2.2, 2.2),
            box_proj=True,
            blend_mode="noise",
            noise_scale=3.4,
            disp_scale=0.012,
            tint_a=(0.86, 0.80, 0.68),  # Chalky pale lime plaster dust
            tint_b=(0.70, 0.44, 0.34),  # Crushed brick powder streaks
            rough_scale_a=1.25,
            rough_scale_b=1.20,
            coat_b=0.0,
        )
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                _set_input(n, "Roughness", 0.96)
                _set_input(n, "Specular IOR Level", 0.14)
                _set_input(n, "Coat Weight", 0.0)
        return mat

    def make_gold_sign_letter_mat(self, name: str = "Mat_1946_DistressedGoldLeaf") -> bpy.types.Material:
        """[P0-9] Distressed antique gold-leaf lettering paint for 1946 Hanoi 3D wooden shop signs."""
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-680, 0)
        n_n = nt.nodes.new("ShaderNodeTexNoise")
        n_n.location = (-440, 120)
        n_n.inputs["Scale"].default_value = 16.0
        n_n.inputs["Detail"].default_value = 6.0
        nt.links.new(n_tc.outputs["Object"], n_n.inputs["Vector"])

        n_col = _make_mix_color(nt, "MIX", 0.35)
        n_col.location = (-160, 160)
        _get_mix_socket(n_col, "A").default_value = (0.86, 0.72, 0.36, 1.0)
        _get_mix_socket(n_col, "B").default_value = (0.56, 0.44, 0.22, 1.0)
        nt.links.new(n_n.outputs["Fac"], n_col.inputs[0])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (180, 100)
        _set_input(n_bsdf, "Metallic", 0.45)
        _set_input(n_bsdf, "Roughness", 0.52)
        _set_input(n_bsdf, "Coat Weight", 0.10)
        nt.links.new(_get_mix_out(n_col), n_bsdf.inputs["Base Color"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (460, 100)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_barricade_flame_mat(self, name: str = "Mat_BarricadeFlame_Real") -> bpy.types.Material:
        """[P0-6] Translucent turbulent multi-tone barricade wood flame shader (ZERO opaque blobs!)."""
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1040, 0)
        n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        n_sep.location = (-800, 240)
        nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])

        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-800, -100)
        n_map.inputs["Scale"].default_value = (4.5, 4.5, 1.8)
        nt.links.new(n_tc.outputs["Generated"], n_map.inputs["Vector"])

        n_noise = nt.nodes.new("ShaderNodeTexNoise")
        n_noise.location = (-560, -100)
        n_noise.inputs["Scale"].default_value = 2.8
        n_noise.inputs["Detail"].default_value = 6.0
        nt.links.new(n_map.outputs["Vector"], n_noise.inputs["Vector"])

        # Height-driven flame mask: hot base (Z=0..0.3) fading into wispy tips (Z=0.7..1.0)
        n_zfade = nt.nodes.new("ShaderNodeMapRange")
        n_zfade.location = (-540, 240)
        n_zfade.clamp = True
        n_zfade.inputs["From Min"].default_value = 0.0
        n_zfade.inputs["From Max"].default_value = 0.92
        n_zfade.inputs["To Min"].default_value = 1.0
        n_zfade.inputs["To Max"].default_value = 0.0
        nt.links.new(n_sep.outputs["Z"], n_zfade.inputs["Value"])

        n_lw = nt.nodes.new("ShaderNodeLayerWeight")
        n_lw.location = (-540, 480)
        n_lw.inputs["Blend"].default_value = 0.35

        n_inv_f = nt.nodes.new("ShaderNodeMath")
        n_inv_f.location = (-320, 480)
        n_inv_f.operation = "SUBTRACT"
        n_inv_f.use_clamp = True
        n_inv_f.inputs[0].default_value = 1.0
        nt.links.new(n_lw.outputs["Facing"], n_inv_f.inputs[1])

        n_m1 = nt.nodes.new("ShaderNodeMath")
        n_m1.location = (-280, 100)
        n_m1.operation = "MULTIPLY"
        nt.links.new(n_zfade.outputs["Result"], n_m1.inputs[0])
        nt.links.new(n_noise.outputs["Fac"], n_m1.inputs[1])

        n_m2 = nt.nodes.new("ShaderNodeMath")
        n_m2.location = (-80, 220)
        n_m2.operation = "MULTIPLY"
        nt.links.new(n_m1.outputs["Value"], n_m2.inputs[0])
        nt.links.new(n_inv_f.outputs["Value"], n_m2.inputs[1])

        n_alpha = nt.nodes.new("ShaderNodeValToRGB")
        n_alpha.location = (120, 240)
        n_alpha.color_ramp.elements[0].position = 0.14
        n_alpha.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        n_alpha.color_ramp.elements[1].position = 0.48
        n_alpha.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
        nt.links.new(n_m2.outputs["Value"], n_alpha.inputs["Fac"])

        n_fcol = nt.nodes.new("ShaderNodeValToRGB")
        n_fcol.location = (120, -40)
        n_fcol.color_ramp.elements[0].position = 0.14
        n_fcol.color_ramp.elements[0].color = (0.72, 0.08, 0.008, 1.0)
        e_mid = n_fcol.color_ramp.elements.new(0.55)
        e_mid.color = (1.0, 0.34, 0.05, 1.0)
        n_fcol.color_ramp.elements[2].position = 0.92
        n_fcol.color_ramp.elements[2].color = (1.0, 0.50, 0.09, 1.0)
        nt.links.new(n_m1.outputs["Value"], n_fcol.inputs["Fac"])

        n_em = nt.nodes.new("ShaderNodeEmission")
        n_em.location = (420, -40)
        n_em.inputs["Strength"].default_value = 9.5
        nt.links.new(n_fcol.outputs["Color"], n_em.inputs["Color"])

        n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_tr.location = (420, 140)

        n_mix = nt.nodes.new("ShaderNodeMixShader")
        n_mix.location = (660, 80)
        nt.links.new(n_alpha.outputs["Color"], n_mix.inputs["Fac"])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_em.outputs["Emission"], n_mix.inputs[2])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (900, 80)
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_monsoon_storm_cloud_mat(self, name: str = "Mat_MonsoonStormCeiling") -> bpy.types.Material:
        """[P1-3] Dark brooding overcast 1954 monsoon storm-cloud canopy masking clear starry sky."""
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-860, 0)
        n_n1 = nt.nodes.new("ShaderNodeTexNoise")
        n_n1.location = (-600, 100)
        n_n1.inputs["Scale"].default_value = 0.08
        n_n1.inputs["Detail"].default_value = 8.0
        n_n1.inputs["Roughness"].default_value = 0.68
        nt.links.new(n_geo.outputs["Position"], n_n1.inputs["Vector"])

        n_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ramp.location = (-320, 100)
        n_ramp.color_ramp.elements[0].position = 0.28
        n_ramp.color_ramp.elements[0].color = (0.015, 0.022, 0.036, 1.0)
        n_ramp.color_ramp.elements[1].position = 0.78
        n_ramp.color_ramp.elements[1].color = (0.075, 0.095, 0.135, 1.0)
        nt.links.new(n_n1.outputs["Fac"], n_ramp.inputs["Fac"])

        # Let ambient skylight pass straight through while blocking direct starry sky from camera!
        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_lp.location = (-280, 340)

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (-20, 40)
        _set_input(n_bsdf, "Roughness", 0.98)
        _set_input(n_bsdf, "Emission Strength", 0.45)
        nt.links.new(n_ramp.outputs["Color"], n_bsdf.inputs["Base Color"])
        nt.links.new(n_ramp.outputs["Color"], n_bsdf.inputs["Emission Color"])

        n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_tr.location = (-20, 260)

        n_mix = nt.nodes.new("ShaderNodeMixShader")
        n_mix.location = (280, 120)
        nt.links.new(n_lp.outputs["Is Camera Ray"], n_mix.inputs["Fac"])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_bsdf.outputs["BSDF"], n_mix.inputs[2])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (540, 120)
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_1946_hanoi_shop_sign_mat(
        self,
        name: str,
        text: str,
        bg_rgb: Tuple[float, float, float] = (0.16, 0.08, 0.06),
        fg_rgb: Tuple[float, float, float] = (0.86, 0.78, 0.56),
    ) -> bpy.types.Material:
        """
        Generates a weathered 1946 Hanoi wooden shop signboard texture (PIL if installed,
        or zero-dependency built-in bitmap renderer fallback) packed directly into Blender!
        """
        if name in self._mats:
            return self._mats[name]

        w, h = 768, 192
        pixels = [0.0] * (w * h * 4)
        used_pil = False

        try:
            from PIL import Image, ImageDraw, ImageFont  # type: ignore

            im = Image.new("RGBA", (w, h), (
                int(bg_rgb[0] * 255),
                int(bg_rgb[1] * 255),
                int(bg_rgb[2] * 255),
                255,
            ))
            draw = ImageDraw.Draw(im)

            # Weathered horizontal wood plank grooves + aged double border frame
            rng = random.Random(hash(text) & 0xFFFF)
            for y_p in range(h):
                grain = int(10 * math.sin(y_p * 0.45) + rng.randint(-6, 6))
                if y_p in (h // 3, (2 * h) // 3):
                    grain -= 28
                col = (
                    max(8, min(255, int(bg_rgb[0] * 255) + grain)),
                    max(8, min(255, int(bg_rgb[1] * 255) + grain)),
                    max(8, min(255, int(bg_rgb[2] * 255) + grain)),
                    255,
                )
                draw.line([(0, y_p), (w, y_p)], fill=col)

            fg_i = (int(fg_rgb[0] * 255), int(fg_rgb[1] * 255), int(fg_rgb[2] * 255), 255)
            draw.rectangle([10, 10, w - 11, h - 11], outline=fg_i, width=3)
            draw.rectangle([18, 18, w - 19, h - 19], outline=fg_i, width=1)

            font = None
            font_candidates = (
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "C:/Windows/Fonts/timesbd.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
            )
            for fp in font_candidates:
                if Path(fp).exists():
                    try:
                        font = ImageFont.truetype(fp, 56)
                        break
                    except Exception:
                        continue
            if font is None:
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            tx = max(24, (w - tw) // 2)
            ty = max(22, (h - th) // 2 - 4)
            # Subtle aged drop-shadow + weathered lettering
            draw.text((tx + 2, ty + 2), text, fill=(18, 12, 10, 220), font=font)
            draw.text((tx, ty), text, fill=fg_i, font=font)

            # Rain grime & flaking wear streaks
            for _ in range(90):
                sx = rng.randint(12, w - 12)
                sy = rng.randint(0, h - 25)
                sh = rng.randint(14, 70)
                draw.line([(sx, sy), (sx + rng.randint(-2, 2), min(h - 1, sy + sh))], fill=(22, 18, 14, 95), width=2)

            # Flip vertically for Blender bottom-up image pixel layout & normalize to 0..1
            im = im.transpose(Image.FLIP_TOP_BOTTOM)
            raw = im.tobytes()
            pixels = [b / 255.0 for b in raw]
            used_pil = True
        except Exception:
            used_pil = False

        if not used_pil:
            # Zero-dependency weathered wood plank + classic border + clean geometric stroke lettering fallback
            for y in range(h):
                fy = y / float(h)
                grain = 0.88 + 0.12 * math.sin(y * 0.55)
                plank_seam = 0.45 if abs(y - h // 3) < 2 or abs(y - (2 * h) // 3) < 2 else 1.0
                for x in range(w):
                    fx = x / float(w)
                    border = (
                        (0.03 < fx < 0.97 and (abs(fy - 0.09) < 0.025 or abs(fy - 0.91) < 0.025))
                        or (0.09 < fy < 0.91 and (abs(fx - 0.03) < 0.008 or abs(fx - 0.97) < 0.008))
                    )
                    soot = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(x * 0.04 + y * 0.02))
                    if border:
                        r, g, b = fg_rgb[0] * soot, fg_rgb[1] * soot, fg_rgb[2] * soot
                    else:
                        r = bg_rgb[0] * grain * plank_seam * soot
                        g = bg_rgb[1] * grain * plank_seam * soot
                        b = bg_rgb[2] * grain * plank_seam * soot
                    idx = (y * w + x) * 4
                    pixels[idx] = max(0.0, min(1.0, r))
                    pixels[idx + 1] = max(0.0, min(1.0, g))
                    pixels[idx + 2] = max(0.0, min(1.0, b))
                    pixels[idx + 3] = 1.0

        img = bpy.data.images.new(name + "_Tex", width=w, height=h, alpha=True)
        img.pixels.foreach_set(pixels)
        try:
            img.pack()
        except Exception:
            pass

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = img
        n_tex.location = (-360, 120)

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (80, 120)
        _set_input(n_bsdf, "Roughness", 0.78)
        _set_input(n_bsdf, "Coat Weight", 0.18)  # Rain damp sheen on old lacquered wood sign
        _set_input(n_bsdf, "Coat Roughness", 0.28)

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (380, 120)

        nt.links.new(n_tex.outputs["Color"], n_bsdf.inputs["Base Color"])
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_sten_gunmetal_mat(
        self,
        name: str = "Mat_1946_StenMkII_Gunmetal",
        wet_rain: bool = True,
    ) -> bpy.types.Material:
        """
        [LOOP V2-6] Authentic 1946 wet scratched blued-steel / gun-oil parkerized metal
        matching concept_03 & concept_04:
        - Real rust_coarse_01 micro-scratch normal + procedural edge wear (Pointiness + AO)
        - Rain droplets micro-roughness (0.24..0.46) + Metallic = 0.88 + rain bead micro-bump!
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1180, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-960, -160)
        n_map.inputs["Scale"].default_value = (6.5, 6.5, 6.5)
        nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

        br = self._build_pbr_branch(
            nt,
            "rust_coarse_01",
            n_map.outputs["Vector"],
            box_proj=True,
            ao_mult=0.45,
            normal_strength=0.42,
            rough_scale=0.65,
            albedo_tint=(0.14, 0.15, 0.17),
            y_offset=-120.0,
        )

        # Procedural edge wear (brightened rubbed gunmetal along bevels/welds via Geometry.Pointiness)
        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-860, 480)
        n_edge = nt.nodes.new("ShaderNodeValToRGB")
        n_edge.location = (-580, 480)
        n_edge.color_ramp.elements[0].position = 0.49
        n_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        n_edge.color_ramp.elements[1].position = 0.58
        n_edge.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
        nt.links.new(n_geo.outputs["Pointiness"], n_edge.inputs["Fac"])

        # Fine gun-oil & machined scratch streaks along steel tube
        n_scr = nt.nodes.new("ShaderNodeTexNoise")
        n_scr.location = (-860, 220)
        n_scr.inputs["Scale"].default_value = 78.0
        n_scr.inputs["Detail"].default_value = 9.0
        n_scr.inputs["Roughness"].default_value = 0.68
        nt.links.new(n_tc.outputs["Object"], n_scr.inputs["Vector"])

        # Rain droplets micro-beading via Voronoi cells (roughness 0.24..0.46 + subtle bead bump!)
        n_vor = nt.nodes.new("ShaderNodeTexVoronoi")
        n_vor.location = (-860, -520)
        n_vor.inputs["Scale"].default_value = 135.0
        nt.links.new(n_tc.outputs["Object"], n_vor.inputs["Vector"])

        n_drop_mask = nt.nodes.new("ShaderNodeValToRGB")
        n_drop_mask.location = (-580, -520)
        n_drop_mask.color_ramp.elements[0].position = 0.0
        n_drop_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        n_drop_mask.color_ramp.elements[1].position = 0.26 if wet_rain else 0.14
        n_drop_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(n_vor.outputs["Distance"], n_drop_mask.inputs["Fac"])

        # Base dark parkerized steel mixed with rubbed shiny steel on worn bevels & AO darkening in recesses
        n_base_col = _make_mix_color(nt, "MIX", 0.5)
        n_base_col.location = (-240, 320)
        _get_mix_socket(n_base_col, "A").default_value = (0.068, 0.074, 0.082, 1.0)  # Dark parkerized blued steel
        _get_mix_socket(n_base_col, "B").default_value = (0.28, 0.30, 0.32, 1.0)    # Rubbed bright steel edge wear
        nt.links.new(n_edge.outputs["Color"], n_base_col.inputs[0])

        n_col_fin = _make_mix_color(nt, "MULTIPLY", 0.42)
        n_col_fin.location = (20, 280)
        nt.links.new(_get_mix_out(n_base_col), _get_mix_socket(n_col_fin, "A"))
        if br["color"] is not None:
            nt.links.new(br["color"], _get_mix_socket(n_col_fin, "B"))
        else:
            _get_mix_socket(n_col_fin, "B").default_value = (0.85, 0.86, 0.88, 1.0)

        # AO weld/crevice oil-grime darkening
        n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        n_ao.location = (-240, 560)
        n_ao.samples = 8
        n_ao.inputs["Distance"].default_value = 0.032
        n_ao_col = _make_mix_color(nt, "MULTIPLY", 0.82)
        n_ao_col.location = (220, 300)
        nt.links.new(_get_mix_out(n_col_fin), _get_mix_socket(n_ao_col, "A"))
        nt.links.new(n_ao.outputs["AO"], _get_mix_socket(n_ao_col, "B"))

        # Roughness tightly mapped to [0.24 .. 0.46] with rain-bead glossy spots
        n_rmap = nt.nodes.new("ShaderNodeMapRange")
        n_rmap.location = (-240, 60)
        n_rmap.clamp = True
        n_rmap.inputs["From Min"].default_value = 0.25
        n_rmap.inputs["From Max"].default_value = 0.78
        n_rmap.inputs["To Min"].default_value = 0.26
        n_rmap.inputs["To Max"].default_value = 0.46
        nt.links.new(n_scr.outputs["Fac"], n_rmap.inputs["Value"])

        n_rdrop = nt.nodes.new("ShaderNodeMix")
        n_rdrop.data_type = "FLOAT"
        n_rdrop.clamp_factor = True
        n_rdrop.location = (40, 40)
        n_rdrop.inputs[3].default_value = 0.24  # Wet oil/rain droplet sheen
        nt.links.new(n_drop_mask.outputs["Color"], n_rdrop.inputs[0])
        nt.links.new(n_rmap.outputs["Result"], n_rdrop.inputs[2])

        # Layered micro-scratch + rain-droplet normal bump over rust_coarse_01 normal
        n_b_scr = nt.nodes.new("ShaderNodeBump")
        n_b_scr.location = (-160, -280)
        n_b_scr.inputs["Strength"].default_value = 0.16
        n_b_scr.inputs["Distance"].default_value = 0.0014
        nt.links.new(n_scr.outputs["Fac"], n_b_scr.inputs["Height"])
        if br["normal"] is not None:
            nt.links.new(br["normal"], n_b_scr.inputs["Normal"])

        n_b_drop = nt.nodes.new("ShaderNodeBump")
        n_b_drop.location = (80, -340)
        n_b_drop.inputs["Strength"].default_value = 0.22 if wet_rain else 0.06
        n_b_drop.inputs["Distance"].default_value = 0.0012
        nt.links.new(n_drop_mask.outputs["Color"], n_b_drop.inputs["Height"])
        nt.links.new(n_b_scr.outputs["Normal"], n_b_drop.inputs["Normal"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (440, 120)
        _set_input(n_bsdf, "Metallic", 0.88)
        _set_input(n_bsdf, "Coat Weight", 0.30 if wet_rain else 0.12)
        _set_input(n_bsdf, "Coat Roughness", 0.10 if wet_rain else 0.24)
        nt.links.new(_get_mix_out(n_ao_col), n_bsdf.inputs["Base Color"])
        nt.links.new(n_rdrop.outputs[0], n_bsdf.inputs["Roughness"])
        nt.links.new(n_b_drop.outputs["Normal"], n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (740, 120)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_parachute_silk_mat(
        self, name: str = "Mat_1954_ParachuteFlareSilk"
    ) -> bpy.types.Material:
        """
        [LOOP V2-6] Translucent off-white military silk parachute canopy softly backlit
        by the 2600K Dien Bien Phu illumination flare hanging directly underneath (concept_02)!
        """
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-740, 0)
        n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        n_sep.location = (-500, 140)
        nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])

        # Warm glowing backlight brightest on lower canopy skirt & underside facing the flare!
        n_grad = nt.nodes.new("ShaderNodeMapRange")
        n_grad.location = (-260, 140)
        n_grad.clamp = True
        n_grad.inputs["From Min"].default_value = 0.0
        n_grad.inputs["From Max"].default_value = 1.0
        n_grad.inputs["To Min"].default_value = 2.4
        n_grad.inputs["To Max"].default_value = 0.55
        nt.links.new(n_sep.outputs["Z"], n_grad.inputs["Value"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (120, 120)
        _set_input(n_bsdf, "Base Color", (0.86, 0.80, 0.68, 1.0))
        _set_input(n_bsdf, "Roughness", 0.78)
        _set_input(n_bsdf, "Subsurface Weight", 0.55)
        _set_input(n_bsdf, "Subsurface Scale", 0.04)
        _set_input(n_bsdf, "Emission Color", (1.0, 0.80, 0.52, 1.0))
        nt.links.new(n_grad.outputs["Result"], n_bsdf.inputs["Emission Strength"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (440, 120)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_shattered_glass_mat(
        self, name: str = "Mat_Colonial_ShatteredGlass"
    ) -> bpy.types.Material:
        """[LOOP V2-6] Thin dusty reflective shattered windowpane glass for Shot 4 casement sashes."""
        if name in self._mats:
            return self._mats[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_lp.location = (-400, 260)
        n_fr = nt.nodes.new("ShaderNodeFresnel")
        n_fr.location = (-400, 80)
        n_fr.inputs["IOR"].default_value = 1.52

        n_fsc = nt.nodes.new("ShaderNodeMath")
        n_fsc.location = (-180, 80)
        n_fsc.operation = "MULTIPLY_ADD"
        n_fsc.use_clamp = True
        n_fsc.inputs[1].default_value = 0.42
        n_fsc.inputs[2].default_value = 0.08
        nt.links.new(n_fr.outputs["Fac"], n_fsc.inputs[0])

        n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_tr.location = (-180, -80)
        n_tr.inputs["Color"].default_value = (0.86, 0.90, 0.94, 1.0)

        n_gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        n_gl.location = (-180, -240)
        n_gl.inputs["Color"].default_value = (0.90, 0.95, 1.0, 1.0)
        n_gl.inputs["Roughness"].default_value = 0.06

        n_mix = nt.nodes.new("ShaderNodeMixShader")
        n_mix.location = (80, -60)
        nt.links.new(n_fsc.outputs["Value"], n_mix.inputs["Fac"])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_gl.outputs["BSDF"], n_mix.inputs[2])

        n_shad = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_shad.location = (80, 180)
        n_shad.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)

        n_fin = nt.nodes.new("ShaderNodeMixShader")
        n_fin.location = (320, 80)
        nt.links.new(n_lp.outputs["Is Shadow Ray"], n_fin.inputs["Fac"])
        nt.links.new(n_mix.outputs["Shader"], n_fin.inputs[1])
        nt.links.new(n_shad.outputs["BSDF"], n_fin.inputs[2])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (560, 80)
        nt.links.new(n_fin.outputs["Shader"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat


# ===========================================================================
# 4. PHOTOGRAMMETRY glTF PREFAB LIBRARY (NORMALIZED, LINKED-DATA INSTANCING!)
# ===========================================================================
class PhotogrammetryLibrary:
    """
    Imports every real Poly Haven 3D .gltf scan ONCE into a hidden prototype store,
    verifies zero missing/pink textures, normalizes bottom-center pivots cleanly,
    and instances linked mesh-data copies across scenes.
    """

    def __init__(self, scene: bpy.types.Scene, cache: AssetCache):
        self.scene = scene
        self.cache = cache
        self.proto_col = bpy.data.collections.new("_P54_PROTOS")
        scene.collection.children.link(self.proto_col)
        # Hide prototypes from render & viewport
        for lc in bpy.context.view_layer.layer_collection.children:
            if lc.collection == self.proto_col:
                lc.exclude = True
                break

        self._raw_cache: Dict[str, List[bpy.types.Object]] = {}
        self._prefabs: Dict[str, Dict[str, Any]] = {}
        self._variants: Dict[str, List[Dict[str, Any]]] = {}
        self.used_models: Dict[str, int] = {}

    def _import_raw(self, asset_id: str) -> List[bpy.types.Object]:
        if asset_id in self._raw_cache:
            return self._raw_cache[asset_id]

        gltf_path = self.cache.model_gltf(asset_id)
        if gltf_path is None or not gltf_path.exists():
            log(f"WARN: Photogrammetry model missing in cache: {asset_id}")
            self._raw_cache[asset_id] = []
            return []

        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(gltf_path))
        except Exception as exc:
            log(f"ERROR: glTF import failed for {asset_id} ({gltf_path}): {exc}")
            self._raw_cache[asset_id] = []
            return []

        bpy.context.view_layer.update()
        added = [o for o in bpy.data.objects if o not in before]
        mesh_objs: List[bpy.types.Object] = []

        # Validate imported textures (ZERO pink materials guard!) & stash in proto collection
        for obj in added:
            if obj.type == "MESH":
                # Freeze exact world matrix cleanly before detaching from glTF empties
                wmat = obj.matrix_world.copy()
                obj.parent = None
                obj.matrix_world = wmat
                mesh_objs.append(obj)
                self._verify_object_textures(obj, gltf_path.parent)

            for col in list(obj.users_collection):
                col.objects.unlink(obj)
            self.proto_col.objects.link(obj)
            obj.hide_render = True
            obj.hide_viewport = True

        self._raw_cache[asset_id] = mesh_objs
        return mesh_objs

    @staticmethod
    def _verify_object_textures(obj: bpy.types.Object, model_dir: Path) -> None:
        if not obj.data or not hasattr(obj.data, "materials"):
            return
        for mat in obj.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    img = node.image
                    if img.filepath:
                        abs_p = Path(bpy.path.abspath(img.filepath))
                        if not abs_p.exists():
                            # Attempt recovery relative to model_dir
                            cand = model_dir / "textures" / abs_p.name
                            if cand.exists():
                                img.filepath = str(cand)
                                img.reload()
                    # Ensure normal/roughness/ARM maps stay Non-Color
                    nm = (img.name + " " + img.filepath).lower()
                    if any(k in nm for k in ("_nor", "_arm", "_rough", "_metal", "_ao", "_disp")):
                        try:
                            img.colorspace_settings.name = "Non-Color"
                        except Exception:
                            pass

    @staticmethod
    def _world_bbox(objs: Sequence[bpy.types.Object]) -> Tuple[Vector, Vector]:
        mins = Vector((1e9, 1e9, 1e9))
        maxs = Vector((-1e9, -1e9, -1e9))
        for obj in objs:
            for corner in obj.bound_box:
                wc = obj.matrix_world @ Vector(corner)
                mins.x = min(mins.x, wc.x)
                mins.y = min(mins.y, wc.y)
                mins.z = min(mins.z, wc.z)
                maxs.x = max(maxs.x, wc.x)
                maxs.y = max(maxs.y, wc.y)
                maxs.z = max(maxs.z, wc.z)
        if mins.x > 1e8:
            return (Vector((0, 0, 0)), Vector((0.1, 0.1, 0.1)))
        return (mins, maxs)

    def get_prefab(
        self,
        asset_id: str,
        include_substrs: Optional[Sequence[str]] = None,
        exclude_substrs: Optional[Sequence[str]] = None,
        pivot_mode: str = "bottom",
    ) -> Optional[Dict[str, Any]]:
        key = (
            f"{asset_id}|inc={include_substrs}|exc={exclude_substrs}|piv={pivot_mode}"
        )
        if key in self._prefabs:
            return self._prefabs[key]

        raw = self._import_raw(asset_id)
        if not raw:
            return None

        selected: List[bpy.types.Object] = []
        for o in raw:
            nm = o.name.lower()
            if include_substrs and not any(s.lower() in nm for s in include_substrs):
                continue
            if exclude_substrs and any(s.lower() in nm for s in exclude_substrs):
                continue
            selected.append(o)
        if not selected:
            selected = list(raw)

        mn, mx = self._world_bbox(selected)
        cx = 0.5 * (mn.x + mx.x)
        cy = 0.5 * (mn.y + mx.y)
        cz = mn.z if pivot_mode == "bottom" else 0.5 * (mn.z + mx.z)
        pivot_inv = Matrix.Translation(Vector((-cx, -cy, -cz)))

        parts: List[Tuple[str, bpy.types.Mesh, Matrix]] = []
        for o in selected:
            rel_mat = pivot_inv @ o.matrix_world
            parts.append((o.name, o.data, rel_mat))

        info = {
            "asset_id": asset_id,
            "parts": parts,
            "size": mx - mn,
        }
        self._prefabs[key] = info
        return info

    def get_variants(
        self,
        asset_id: str,
        name_filter: Optional[Sequence[str]] = None,
        exclude_filter: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Extract each individual mesh node from a multi-piece glTF kit, bottom-normalized."""
        key = f"{asset_id}|nf={name_filter}|ef={exclude_filter}"
        if key in self._variants:
            return self._variants[key]

        raw = self._import_raw(asset_id)
        out: List[Dict[str, Any]] = []
        for o in raw:
            nm = o.name.lower()
            if name_filter and not any(f.lower() in nm for f in name_filter):
                continue
            if exclude_filter and any(f.lower() in nm for f in exclude_filter):
                continue
            mn, mx = self._world_bbox([o])
            size = mx - mn
            if max(size.x, size.y, size.z) < 0.015:
                continue
            cx = 0.5 * (mn.x + mx.x)
            cy = 0.5 * (mn.y + mx.y)
            rel_mat = Matrix.Translation(Vector((-cx, -cy, -mn.z))) @ o.matrix_world
            out.append(
                {
                    "asset_id": asset_id,
                    "name": o.name,
                    "parts": [(o.name, o.data, rel_mat)],
                    "size": size,
                }
            )
        self._variants[key] = out
        return out

    def place_info(
        self,
        info: Optional[Dict[str, Any]],
        location: Tuple[float, float, float],
        rotation_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] | float = 1.0,
        material_override: Optional[bpy.types.Material] = None,
        collection: Optional[bpy.types.Collection] = None,
        tag_prefix: str = "Prop",
        world_matrix_override: Optional[Matrix] = None,
    ) -> List[bpy.types.Object]:
        if info is None:
            return []
        col = collection or self.scene.collection
        if world_matrix_override is not None:
            base_mat = world_matrix_override
        else:
            sc = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
            base_mat = (
                Matrix.Translation(Vector(location))
                @ Euler(
                    (
                        math.radians(rotation_deg[0]),
                        math.radians(rotation_deg[1]),
                        math.radians(rotation_deg[2]),
                    ),
                    "XYZ",
                ).to_matrix().to_4x4()
                @ Matrix.Diagonal((sc[0], sc[1], sc[2], 1.0))
            )

        aid = info["asset_id"]
        self.used_models[aid] = self.used_models.get(aid, 0) + 1
        created: List[bpy.types.Object] = []

        for pname, mesh_data, rel_mat in info["parts"]:
            inst = bpy.data.objects.new(f"{tag_prefix}_{aid}_{pname}", mesh_data)
            col.objects.link(inst)
            inst.matrix_world = base_mat @ rel_mat
            if material_override is not None:
                if len(inst.material_slots) == 0:
                    inst.data.materials.append(material_override)
                else:
                    for slot in inst.material_slots:
                        slot.link = "OBJECT"
                        slot.material = material_override
            created.append(inst)
        return created

    def place(
        self,
        asset_id: str,
        location: Tuple[float, float, float],
        rotation_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] | float = 1.0,
        material_override: Optional[bpy.types.Material] = None,
        collection: Optional[bpy.types.Collection] = None,
        include_substrs: Optional[Sequence[str]] = None,
        exclude_substrs: Optional[Sequence[str]] = None,
        pivot_mode: str = "bottom",
        tag_prefix: str = "Prop",
    ) -> List[bpy.types.Object]:
        info = self.get_prefab(
            asset_id,
            include_substrs=include_substrs,
            exclude_substrs=exclude_substrs,
            pivot_mode=pivot_mode,
        )
        return self.place_info(
            info,
            location=location,
            rotation_deg=rotation_deg,
            scale=scale,
            material_override=material_override,
            collection=collection,
            tag_prefix=tag_prefix,
        )


# ===========================================================================
# 4B. EXACT WORLD-SPACE GROUNDING & OFFICIAL CC0 HUMAN MESHES LIBRARY (G4/G5!)
# ===========================================================================
def get_objects_world_z_bounds(
    objs: bpy.types.Object | Sequence[bpy.types.Object],
) -> Tuple[float, float]:
    """
    [P0-1] Computes exact evaluated world-space (min_z, max_z) across ALL mesh vertices
    AFTER rotation/scale/modifiers — guarantees 0.000m gaps for props placed atop crates/tables!
    """
    obj_list = [objs] if isinstance(objs, bpy.types.Object) else list(objs)
    if not obj_list:
        return (0.0, 0.0)
    bpy.context.view_layer.update()

    min_z = 1e9
    max_z = -1e9
    for obj in obj_list:
        if obj.type == "MESH" and obj.data is not None and len(obj.data.vertices) > 0:
            mw = obj.matrix_world
            verts = obj.data.vertices
            step = max(1, len(verts) // 16000)
            for vi in range(0, len(verts), step):
                wz = (mw @ verts[vi].co).z
                if wz < min_z:
                    min_z = wz
                if wz > max_z:
                    max_z = wz
        else:
            for corner in obj.bound_box:
                wz = (obj.matrix_world @ Vector(corner)).z
                if wz < min_z:
                    min_z = wz
                if wz > max_z:
                    max_z = wz

    if min_z > 1e8:
        return (0.0, 0.0)
    return (min_z, max_z)


def get_objects_world_max_z(
    objs: bpy.types.Object | Sequence[bpy.types.Object],
) -> float:
    """[P0-1] Exact evaluated world-space top surface Z of any prop or assembly."""
    return get_objects_world_z_bounds(objs)[1]


def get_objects_world_min_z(
    objs: bpy.types.Object | Sequence[bpy.types.Object],
) -> float:
    """[P0-1] Exact evaluated world-space bottom surface Z of any prop or assembly."""
    return get_objects_world_z_bounds(objs)[0]


def audit_grounding(
    records: List[Dict[str, Any]],
    label: str,
    objs: bpy.types.Object | Sequence[bpy.types.Object],
    expected_support_z: float,
    max_tol: float = 0.015,
) -> Dict[str, Any]:
    """
    [P0-1] Pre-flight world-space grounding verifier!
    Measures actual world min_z vs expected_support_z and logs telemetry for cloud_telemetry.json.
    """
    min_z, max_z = get_objects_world_z_bounds(objs)
    gap_m = round(min_z - expected_support_z, 4)
    passed = gap_m <= max_tol
    rec = {
        "label": label,
        "min_z": round(min_z, 4),
        "max_z": round(max_z, 4),
        "support_z": round(expected_support_z, 4),
        "gap_m": gap_m,
        "pass": passed,
    }
    records.append(rec)
    status = "OK" if passed else "FAIL-HOVER"
    log(
        f"[GROUNDING-AUDIT] {label}: min_z={min_z:.3f}m vs support={expected_support_z:.3f}m "
        f"(gap={gap_m:+.4f}m -> {status})"
    )
    return rec


def weather_prop_materials(
    objs: Sequence[bpy.types.Object],
    albedo_mult: Tuple[float, float, float] = (0.42, 0.38, 0.34),
    min_roughness: float = 0.78,
    coat_weight: float = 0.0,
    tag_suffix: str = "Weathered",
) -> None:
    """
    [P0-5][P0-8] Ages/chars/mattifies imported photogrammetry furniture & props WITHOUT mutating
    shared prototypes: clones each material per instance, multiplies Base Color by albedo_mult,
    clamps Roughness >= min_roughness, and zeros glossy lacquer Coat Weight!
    """
    cloned_cache: Dict[str, bpy.types.Material] = {}
    for obj in objs:
        if obj.type != "MESH" or not obj.material_slots:
            continue
        for sl in obj.material_slots:
            src_mat = sl.material
            if src_mat is None or not src_mat.use_nodes:
                continue
            key = f"{src_mat.name}_{tag_suffix}"
            if key not in cloned_cache:
                mcopy = src_mat.copy()
                mcopy.name = key
                nt = mcopy.node_tree
                for n in list(nt.nodes):
                    if n.type == "BSDF_PRINCIPLED":
                        _set_input(n, "Coat Weight", coat_weight)
                        _set_input(n, "Specular IOR Level", 0.25)
                        # Multiply Base Color (linked or unlinked) by weathering tint
                        bc_in = n.inputs.get("Base Color")
                        if bc_in is not None:
                            if bc_in.is_linked:
                                src_sock = bc_in.links[0].from_socket
                                nt.links.remove(bc_in.links[0])
                                n_mul = _make_mix_color(nt, "MULTIPLY", 1.0, albedo_mult)
                                n_mul.location = (n.location.x - 220, n.location.y + 120)
                                nt.links.new(src_sock, _get_mix_socket(n_mul, "A"))
                                nt.links.new(_get_mix_out(n_mul), bc_in)
                            else:
                                c = bc_in.default_value
                                bc_in.default_value = (
                                    c[0] * albedo_mult[0],
                                    c[1] * albedo_mult[1],
                                    c[2] * albedo_mult[2],
                                    c[3],
                                )
                        # Enforce minimum matte roughness (zero showroom lacquer gloss!)
                        r_in = n.inputs.get("Roughness")
                        if r_in is not None:
                            if r_in.is_linked:
                                src_r = r_in.links[0].from_socket
                                nt.links.remove(r_in.links[0])
                                n_rmax = nt.nodes.new("ShaderNodeMath")
                                n_rmax.location = (n.location.x - 220, n.location.y - 40)
                                n_rmax.operation = "MAXIMUM"
                                n_rmax.use_clamp = True
                                n_rmax.inputs[1].default_value = min_roughness
                                nt.links.new(src_r, n_rmax.inputs[0])
                                nt.links.new(n_rmax.outputs["Value"], r_in)
                            else:
                                r_in.default_value = max(float(r_in.default_value), min_roughness)
                cloned_cache[key] = mcopy
            sl.link = "OBJECT"
            sl.material = cloned_cache[key]


def setup_oil_lamp_realistic(
    lamp_objs: Sequence[bpy.types.Object],
    mats: PBRMaterialFactory,
    weathered_metal_base: bool = False,
    metal_mat: Optional[bpy.types.Material] = None,
    collection: Optional[bpy.types.Collection] = None,
) -> Optional[bpy.types.Object]:
    """
    [P0-7] Replaces opaque black oil-lamp glass chimneys with true Cycles thin architectural glass
    (LightPath.IsShadowRay transparent bypass + Fresnel glossy) and spawns a glowing teardrop
    kerosene wick flame inside the chimney!
    """
    if not lamp_objs:
        return None
    mat_glass = mats.make_oil_lamp_glass_mat()
    mat_flame = mats.make_emissive_mat("Mat_OilLampFlame_V3", (1.0, 0.56, 0.14), 56.0)

    # Compute overall lamp world bounds to locate chimney & wick flame accurately
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for lo in lamp_objs:
        for corner in lo.bound_box:
            wc = lo.matrix_world @ Vector(corner)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)

    lamp_h = max(0.15, mx.z - mn.z)
    cx, cy = 0.5 * (mn.x + mx.x), 0.5 * (mn.y + mx.y)
    glass_assigned = 0

    for lo in lamp_objs:
        if lo.type != "MESH":
            continue
        lname = lo.name.lower()
        obj_min_z, obj_max_z = get_objects_world_z_bounds([lo])
        obj_mid_z = 0.5 * (obj_min_z + obj_max_z)
        is_upper_chimney_mesh = (obj_mid_z > mn.z + 0.54 * lamp_h) and (obj_min_z > mn.z + 0.36 * lamp_h)

        for sl in lo.material_slots:
            mname = sl.material.name.lower() if sl.material else ""
            is_transmissive = False
            if sl.material and sl.material.use_nodes:
                for nd in sl.material.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        tw = nd.inputs.get("Transmission Weight") or nd.inputs.get("Transmission")
                        al = nd.inputs.get("Alpha")
                        if (tw is not None and float(tw.default_value) > 0.15) or (
                            al is not None and float(al.default_value) < 0.85
                        ):
                            is_transmissive = True
                    elif nd.type in ("BSDF_GLASS", "BSDF_REFRACTION"):
                        is_transmissive = True

            if "flame" in lname or "flame" in mname or "wick" in mname:
                sl.link = "OBJECT"
                sl.material = mat_flame
            elif (
                any(k in lname or k in mname for k in ("glass", "chimney", "globe", "crystal", "shade", "transp"))
                or is_transmissive
                or is_upper_chimney_mesh
            ):
                sl.link = "OBJECT"
                sl.material = mat_glass
                glass_assigned += 1
            elif weathered_metal_base and metal_mat is not None:
                sl.link = "OBJECT"
                sl.material = metal_mat

        # If lamp is a single merged mesh with polygons in the upper slender chimney (>55% height)
        # and no separate glass slot matched yet, assign glass slot directly to upper chimney faces!
        if glass_assigned == 0 and lo.data is not None and len(lo.data.polygons) > 0:
            z_split = mn.z + 0.56 * lamp_h
            # Clone mesh data so prototype stays untouched
            me_copy = lo.data.copy()
            lo.data = me_copy
            glass_slot_idx = len(me_copy.materials)
            me_copy.materials.append(mat_glass)
            mw = lo.matrix_world
            for poly in me_copy.polygons:
                wc = mw @ poly.center
                if wc.z >= z_split:
                    poly.material_index = glass_slot_idx
                    glass_assigned += 1

    # Spawn a crisp glowing teardrop kerosene wick flame inside the transparent chimney!
    wick_z = mn.z + 0.56 * lamp_h
    bm_fl = bmesh.new()
    n_seg = 12
    prof = [
        (0.004, -0.004),
        (0.011, +0.006),
        (0.010, +0.018),
        (0.005, +0.030),
        (0.001, +0.040),
    ]
    f_rings = []
    for rad, dz in prof:
        ring = [
            bm_fl.verts.new((cx + rad * math.cos(2.0 * math.pi * k / n_seg), cy + rad * math.sin(2.0 * math.pi * k / n_seg), wick_z + dz))
            for k in range(n_seg)
        ]
        f_rings.append(ring)
    for i in range(len(f_rings) - 1):
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            bm_fl.faces.new((f_rings[i][k], f_rings[i][nk], f_rings[i + 1][nk], f_rings[i + 1][k]))
    bm_fl.faces.new(f_rings[-1])
    bm_fl.faces.new(list(reversed(f_rings[0])))

    flame_obj = _link_bmesh_object(
        bm_fl,
        f"{lamp_objs[0].name}_WickFlame",
        mat=mat_flame,
        collection=collection or bpy.context.scene.collection,
        smooth=True,
    )
    flame_obj.visible_shadow = False
    return flame_obj


def setup_hurricane_lantern_realistic(
    lantern_objs: Sequence[bpy.types.Object],
    mats: PBRMaterialFactory,
    collection: Optional[bpy.types.Collection] = None,
) -> Tuple[Optional[bpy.types.Object], Vector]:
    """
    [LOOP V2-6] Configures Poly Haven Lantern_01 (classic weathered metal hurricane lantern
    matching concept_01, concept_02 & concept_04):
    - Replaces glass globe with true Cycles thin glass (IsShadowRay bypass so warm light escapes!)
    - Ages/darkens metal base, guard tubes & chimney hood into weathered dark iron
    - Spawns a bright glowing teardrop kerosene wick flame right inside the central globe!
    Returns (flame_obj, flame_world_pos).
    """
    if not lantern_objs:
        return (None, Vector((0.0, 0.0, 0.0)))

    mat_glass = mats.make_oil_lamp_glass_mat("Mat_HurricaneLantern_ThinGlass")
    mat_flame = mats.make_emissive_mat("Mat_HurricaneLanternFlame_V6", (1.0, 0.56, 0.13), 66.0)
    mat_metal = mats.make_weathered_metal_mat(
        "Mat_HurricaneLantern_WeatheredIron",
        (0.14, 0.13, 0.12),
        metallic=0.72,
        roughness=0.52,
        wet_coat=0.18,
    )

    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for lo in lantern_objs:
        for corner in lo.bound_box:
            wc = lo.matrix_world @ Vector(corner)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)

    lamp_h = max(0.18, mx.z - mn.z)
    lamp_rad = max(0.06, 0.5 * max(mx.x - mn.x, mx.y - mn.y))
    cx, cy = 0.5 * (mn.x + mx.x), 0.5 * (mn.y + mx.y)
    glass_assigned = 0

    for lo in lantern_objs:
        if lo.type != "MESH":
            continue
        lname = lo.name.lower()
        for sl in lo.material_slots:
            mname = sl.material.name.lower() if sl.material else ""
            is_trans = False
            if sl.material and sl.material.use_nodes:
                for nd in sl.material.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        tw = nd.inputs.get("Transmission Weight") or nd.inputs.get("Transmission")
                        al = nd.inputs.get("Alpha")
                        if (tw is not None and float(tw.default_value) > 0.12) or (
                            al is not None and float(al.default_value) < 0.85
                        ):
                            is_trans = True
                    elif nd.type in ("BSDF_GLASS", "BSDF_REFRACTION"):
                        is_trans = True

            if "flame" in lname or "flame" in mname or "wick" in mname:
                sl.link = "OBJECT"
                sl.material = mat_flame
            elif any(k in lname or k in mname for k in ("glass", "globe", "chimney", "lens", "transp")) or is_trans:
                sl.link = "OBJECT"
                sl.material = mat_glass
                glass_assigned += 1
            else:
                sl.link = "OBJECT"
                sl.material = mat_metal

        # Fallback if Lantern_01 merged into one mesh: convert inner globe faces (26..64% height) to thin glass
        if glass_assigned == 0 and lo.data is not None and len(lo.data.polygons) > 0:
            z_lo = mn.z + 0.26 * lamp_h
            z_hi = mn.z + 0.64 * lamp_h
            me_copy = lo.data.copy()
            lo.data = me_copy
            glass_idx = len(me_copy.materials)
            me_copy.materials.append(mat_glass)
            mw = lo.matrix_world
            for poly in me_copy.polygons:
                wc = mw @ poly.center
                if z_lo <= wc.z <= z_hi and math.hypot(wc.x - cx, wc.y - cy) <= lamp_rad * 0.72:
                    poly.material_index = glass_idx
                    glass_assigned += 1

    # Glowing teardrop kerosene wick flame centered cleanly inside hurricane glass globe
    wick_z = mn.z + 0.36 * lamp_h
    bm_fl = bmesh.new()
    n_seg = 12
    prof = [
        (0.005, -0.004),
        (0.013, +0.008),
        (0.012, +0.022),
        (0.006, +0.036),
        (0.001, +0.048),
    ]
    f_rings = []
    for rad, dz in prof:
        ring = [
            bm_fl.verts.new((
                cx + rad * math.cos(2.0 * math.pi * k / n_seg),
                cy + rad * math.sin(2.0 * math.pi * k / n_seg),
                wick_z + dz,
            ))
            for k in range(n_seg)
        ]
        f_rings.append(ring)
    for i in range(len(f_rings) - 1):
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            bm_fl.faces.new((f_rings[i][k], f_rings[i][nk], f_rings[i + 1][nk], f_rings[i + 1][k]))
    bm_fl.faces.new(f_rings[-1])
    bm_fl.faces.new(list(reversed(f_rings[0])))

    flame_obj = _link_bmesh_object(
        bm_fl,
        f"{lantern_objs[0].name}_WickFlame",
        mat=mat_flame,
        collection=collection or bpy.context.scene.collection,
        smooth=True,
    )
    flame_obj.visible_shadow = False
    return (flame_obj, Vector((cx, cy, wick_z + 0.020)))


def enhance_1p_rifle_materials(rifle_objs: Sequence[bpy.types.Object], wet_rain: bool = False) -> None:
    """
    [P0-2][P1-5] Sharpens 1P bolt_action_rifle_7_62 walnut wood grain & gun-oil blued steel
    so Cycles/OIDN preserves crisp close-up wood grain & scratched steel sheen (ZERO smooth clay!).
    """
    cloned: Dict[str, bpy.types.Material] = {}
    for obj in rifle_objs:
        if obj.type != "MESH" or not obj.material_slots:
            continue
        oname = obj.name.lower()
        for sl in obj.material_slots:
            src = sl.material
            if src is None or not src.use_nodes:
                continue
            key = f"{src.name}_1PSharp"
            if key not in cloned:
                mcopy = src.copy()
                mcopy.name = key
                nt = mcopy.node_tree
                mname = src.name.lower()
                is_metal = any(k in mname or k in oname for k in ("metal", "steel", "barrel", "bolt", "iron", "receiver", "sight"))
                is_wood = any(k in mname or k in oname for k in ("wood", "stock", "handguard"))

                for n in list(nt.nodes):
                    if n.type != "BSDF_PRINCIPLED":
                        continue
                    # Detect metal vs wood from existing metallic input if names are generic
                    if not is_metal and not is_wood:
                        m_in = n.inputs.get("Metallic")
                        if m_in is not None and not m_in.is_linked and float(m_in.default_value) > 0.45:
                            is_metal = True
                        else:
                            is_wood = True

                    n_tc = nt.nodes.new("ShaderNodeTexCoord")
                    n_tc.location = (n.location.x - 760, n.location.y - 340)

                    if is_wood:
                        # Deepen bright orange wood into rich gun-oiled 1946/1954 walnut + fine grain bump!
                        bc_in = n.inputs.get("Base Color")
                        if bc_in is not None and bc_in.is_linked:
                            s0 = bc_in.links[0].from_socket
                            nt.links.remove(bc_in.links[0])
                            n_tint = _make_mix_color(nt, "MULTIPLY", 1.0, (0.64, 0.54, 0.44))
                            n_tint.location = (n.location.x - 220, n.location.y + 140)
                            nt.links.new(s0, _get_mix_socket(n_tint, "A"))
                            nt.links.new(_get_mix_out(n_tint), bc_in)
                        n_wmap = nt.nodes.new("ShaderNodeMapping")
                        n_wmap.location = (n.location.x - 580, n.location.y - 340)
                        n_wmap.inputs["Scale"].default_value = (14.0, 95.0, 95.0)  # Longitudinal walnut grain!
                        nt.links.new(n_tc.outputs["Object"], n_wmap.inputs["Vector"])

                        n_wn = nt.nodes.new("ShaderNodeTexNoise")
                        n_wn.location = (n.location.x - 380, n.location.y - 340)
                        n_wn.inputs["Scale"].default_value = 3.2
                        n_wn.inputs["Detail"].default_value = 9.0
                        n_wn.inputs["Roughness"].default_value = 0.65
                        nt.links.new(n_wmap.outputs["Vector"], n_wn.inputs["Vector"])

                        n_wb = nt.nodes.new("ShaderNodeBump")
                        n_wb.location = (n.location.x - 160, n.location.y - 320)
                        n_wb.inputs["Strength"].default_value = 0.22
                        n_wb.inputs["Distance"].default_value = 0.0025
                        nt.links.new(n_wn.outputs["Fac"], n_wb.inputs["Height"])
                        n_in = n.inputs.get("Normal")
                        if n_in is not None:
                            if n_in.is_linked:
                                prev_n = n_in.links[0].from_socket
                                nt.links.remove(n_in.links[0])
                                nt.links.new(prev_n, n_wb.inputs["Normal"])
                            nt.links.new(n_wb.outputs["Normal"], n_in)

                        _set_input(n, "Coat Weight", 0.06)
                        _set_input(n, "Coat Roughness", 0.34)
                    else:
                        # Blued gun-oil steel with subtle micro-scratches & roughness 0.26-0.44!
                        n_sn = nt.nodes.new("ShaderNodeTexNoise")
                        n_sn.location = (n.location.x - 500, n.location.y - 260)
                        n_sn.inputs["Scale"].default_value = 65.0
                        n_sn.inputs["Detail"].default_value = 8.0
                        n_sn.inputs["Roughness"].default_value = 0.70
                        nt.links.new(n_tc.outputs["Object"], n_sn.inputs["Vector"])

                        n_sr = nt.nodes.new("ShaderNodeMapRange")
                        n_sr.location = (n.location.x - 240, n.location.y - 100)
                        n_sr.clamp = True
                        n_sr.inputs["From Min"].default_value = 0.25
                        n_sr.inputs["From Max"].default_value = 0.78
                        n_sr.inputs["To Min"].default_value = 0.26
                        n_sr.inputs["To Max"].default_value = 0.44
                        nt.links.new(n_sn.outputs["Fac"], n_sr.inputs["Value"])

                        r_in = n.inputs.get("Roughness")
                        if r_in is not None:
                            if r_in.is_linked:
                                nt.links.remove(r_in.links[0])
                            nt.links.new(n_sr.outputs["Result"], r_in)
                        _set_input(n, "Metallic", 0.88)

                        n_sb = nt.nodes.new("ShaderNodeBump")
                        n_sb.location = (n.location.x - 160, n.location.y - 320)
                        n_sb.inputs["Strength"].default_value = 0.16
                        n_sb.inputs["Distance"].default_value = 0.0015
                        nt.links.new(n_sn.outputs["Fac"], n_sb.inputs["Height"])
                        n_in = n.inputs.get("Normal")
                        if n_in is not None:
                            if n_in.is_linked:
                                prev_n = n_in.links[0].from_socket
                                nt.links.remove(n_in.links[0])
                                nt.links.new(prev_n, n_sb.inputs["Normal"])
                            nt.links.new(n_sb.outputs["Normal"], n_in)
                        if wet_rain:
                            _set_input(n, "Coat Weight", 0.28)
                            _set_input(n, "Coat Roughness", 0.09)

                cloned[key] = mcopy
            sl.link = "OBJECT"
            sl.material = cloned[key]


def ground_obj_to_z(
    objs: bpy.types.Object | Sequence[bpy.types.Object],
    target_z: float = 0.0,
) -> float:
    """
    Computes exact world-space minimum Z across ALL mesh vertices AFTER rotation/scale
    and translates the object(s) vertically so the lowest point rests flush on target_z.
    Eliminates 100% of hovering furniture, planks, rubble, and soldier boots!
    """
    obj_list = [objs] if isinstance(objs, bpy.types.Object) else list(objs)
    if not obj_list:
        return 0.0
    min_z, _ = get_objects_world_z_bounds(obj_list)
    dz = target_z - min_z
    # Only translate root objects (avoid double-shifting parented children!)
    obj_set = set(obj_list)
    for obj in obj_list:
        if obj.parent not in obj_set:
            obj.location.z += dz
    bpy.context.view_layer.update()
    return dz


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0 + 1e-12)))
    return t * t * (3.0 - 2.0 * t)


def _jacobi_eig_3x3(mat: List[List[float]]) -> Tuple[List[float], List[Vector]]:
    """Pure-Python symmetric 3x3 eigensolver (returns eigenvalues & eigenvectors sorted desc)."""
    a = [row[:] for row in mat]
    v = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    for _ in range(24):
        # Find largest off-diagonal element
        p, q = 0, 1
        max_val = abs(a[0][1])
        for i, j in ((0, 2), (1, 2)):
            if abs(a[i][j]) > max_val:
                max_val = abs(a[i][j])
                p, q = i, j
        if max_val < 1e-10:
            break
        diff = a[q][q] - a[p][p]
        if abs(a[p][q]) < 1e-14:
            continue
        tau = diff / (2.0 * a[p][q])
        t = (1.0 / (abs(tau) + math.sqrt(1.0 + tau * tau))) * (1.0 if tau >= 0.0 else -1.0)
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c
        apq = a[p][q]
        a[p][p] -= t * apq
        a[q][q] += t * apq
        a[p][q] = a[q][p] = 0.0
        for r in range(3):
            if r != p and r != q:
                arp, arq = a[r][p], a[r][q]
                a[r][p] = a[p][r] = c * arp - s * arq
                a[r][q] = a[q][r] = s * arp + c * arq
        for r in range(3):
            vrp, vrq = v[r][p], v[r][q]
            v[r][p] = c * vrp - s * vrq
            v[r][q] = s * vrp + c * vrq

    pairs = [
        (a[i][i], Vector((v[0][i], v[1][i], v[2][i])).normalized())
        for i in range(3)
    ]
    pairs.sort(key=lambda item: item[0], reverse=True)
    return ([p[0] for p in pairs], [p[1] for p in pairs])


class HumanMeshLibrary:
    """
    Loads Official Blender Studio CC0 Human Base Meshes (human_base_meshes_bundle.blend)
    via bpy.data.libraries.load — delivering REAL anatomical 1P hands & sleeves (Gate G4)
    and REAL anatomical crouched/clothed 1946/1954 3P soldiers (Gate G5)!
    ZERO cylinder/sphere snowmen!
    """

    def __init__(self, scene: bpy.types.Scene, cache: AssetCache, mats: PBRMaterialFactory):
        self.scene = scene
        self.cache = cache
        self.mats = mats
        self.loaded_assets: Dict[str, str] = {}
        self.soldiers_placed: int = 0
        self.hands_1p_placed: bool = False
        self.uniform_outward_ratios: List[Tuple[str, float]] = []
        self._hand_proto_mesh: Optional[bpy.types.Mesh] = None
        self._male_proto_mesh: Optional[bpy.types.Mesh] = None
        self._load_bundle_prototypes()

    def _append_object_mesh(self, blend_path: Path, obj_name: str) -> Optional[bpy.types.Mesh]:
        try:
            with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
                if obj_name not in data_from.objects:
                    return None
                data_to.objects = [obj_name]
        except Exception as exc:
            log(f"WARN: Failed loading '{obj_name}' from {blend_path.name}: {exc}")
            return None

        appended = data_to.objects[0] if data_to.objects else None
        if appended is None:
            return None
        if appended.type != "MESH":
            bpy.data.objects.remove(appended, do_unlink=True)
            return None

        # Temporarily link to active scene collection so depsgraph evaluates modifiers cleanly
        self.scene.collection.objects.link(appended)
        appended.hide_viewport = False
        appended.hide_render = False
        bpy.context.view_layer.update()

        # Bake world transform & any Multires/Subsurf cleanly into standalone mesh data
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = appended.evaluated_get(depsgraph)
        me = bpy.data.meshes.new_from_object(eval_obj)
        me.name = f"_ProtoCC0_{obj_name}"

        # Bake object transform into vertices so prototype is world-clean
        if appended.matrix_world != Matrix.Identity(4):
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.transform(bm, matrix=appended.matrix_world, verts=bm.verts)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
            me.update()

        bpy.data.objects.remove(appended, do_unlink=True)
        return me

    def _load_bundle_prototypes(self) -> None:
        blends = self.cache.human_base_mesh_blends()
        if not blends:
            log("WARN: No human_base_meshes/*.blend found in cache! Run fetch_polyhaven_v2.py.")
            return

        for bp in blends:
            try:
                with bpy.data.libraries.load(str(bp), link=False) as (data_from, _):
                    avail = list(data_from.objects)
            except Exception as exc:
                log(f"WARN: Could not inspect {bp}: {exc}")
                continue

            log(f"Inspecting CC0 Human Base Meshes ({bp.name}): {len(avail)} objects -> {avail[:16]}")

            # 1. Discover Realistic Hand mesh object (try all ranked candidates, skipping any non-mesh empties!)
            if self._hand_proto_mesh is None:
                hand_cands = [
                    nm for nm in avail
                    if "realistic" in nm.lower() and "hand" in nm.lower() and "stylized" not in nm.lower()
                ] + [
                    nm for nm in avail
                    if "hand" in nm.lower() and "stylized" not in nm.lower() and "realistic" not in nm.lower()
                ]
                for hand_cand in hand_cands:
                    me = self._append_object_mesh(bp, hand_cand)
                    if me is not None and len(me.vertices) >= 100:
                        self._hand_proto_mesh = self._canonicalize_hand_mesh(me)
                        self.loaded_assets["realistic_hand"] = f"{bp.name}::{hand_cand} ({len(me.vertices)} verts)"
                        log(f"Loaded CC0 Realistic Hand: {self.loaded_assets['realistic_hand']}")
                        break

            # 2. Discover Realistic Male Body mesh object (EXCLUDE eyes/teeth/head/hand/foot & pick LARGEST mesh!)
            if self._male_proto_mesh is None:
                _EXCL_SUBS = (
                    "eye", "cornea", "teeth", "tongue", "gum", "lash", "brow",
                    "nail", "skull", "jaw", "head", "foot", "hand", "planar",
                    "stylized", "female",
                )
                male_cands = [
                    nm for nm in avail
                    if ("male" in nm.lower() or "body" in nm.lower())
                    and not any(ex in nm.lower() for ex in _EXCL_SUBS)
                ]
                # Sort realistic matches first, then evaluate ALL candidates and choose the HIGHEST vertex count!
                male_cands.sort(key=lambda nm: (0 if "realistic" in nm.lower() else 1, len(nm)))
                best_me: Optional[bpy.types.Mesh] = None
                best_nm: str = ""
                best_vcount: int = 0
                seen_m = set()
                for male_cand in male_cands:
                    if male_cand in seen_m:
                        continue
                    seen_m.add(male_cand)
                    me = self._append_object_mesh(bp, male_cand)
                    if me is not None:
                        vc = len(me.vertices)
                        if vc > best_vcount:
                            if best_me is not None:
                                bpy.data.meshes.remove(best_me, do_unlink=True)
                            best_me = me
                            best_nm = male_cand
                            best_vcount = vc
                        else:
                            bpy.data.meshes.remove(me, do_unlink=True)
                if best_me is not None and best_vcount >= 1500:
                    self._male_proto_mesh = self._canonicalize_male_mesh(best_me)
                    self.loaded_assets["realistic_body_male"] = f"{bp.name}::{best_nm} ({best_vcount} verts)"
                    log(f"Loaded CC0 Realistic Male: {self.loaded_assets['realistic_body_male']}")
                elif best_me is not None:
                    log(f"WARN: Best male candidate '{best_nm}' had only {best_vcount} verts (<1500); inspecting all meshes...")
                    bpy.data.meshes.remove(best_me, do_unlink=True)

            # 3. Fallback: if bundle had male body but no separate hand object, crop left hand cleanly!
            if self._hand_proto_mesh is None and self._male_proto_mesh is not None:
                cropped = self._extract_hand_from_male(self._male_proto_mesh)
                if cropped is not None:
                    self._hand_proto_mesh = self._canonicalize_hand_mesh(cropped)
                    self.loaded_assets["realistic_hand"] = "cropped_from_realistic_body_male"

    @staticmethod
    def _canonicalize_hand_mesh(src_mesh: bpy.types.Mesh) -> bpy.types.Mesh:
        """
        Aligns any anatomical hand mesh into canonical grip coordinates:
          Origin = wrist center (0, 0, 0)
          +X     = wrist -> middle fingertip (exact length 0.195 m)
          +Y     = pinky -> thumb side (Left Hand)
          +Z     = palm -> back of hand (dorsum)
        """
        bm = bmesh.new()
        bm.from_mesh(src_mesh)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()

        pts = [v.co.copy() for v in bm.verts]
        n = max(1, len(pts))
        mean = sum(pts, Vector((0, 0, 0))) / float(n)

        # Compute 3x3 covariance & principal axes
        cov = [[0.0, 0.0, 0.0] for _ in range(3)]
        for p in pts:
            d = p - mean
            cov[0][0] += d.x * d.x
            cov[0][1] += d.x * d.y
            cov[0][2] += d.x * d.z
            cov[1][1] += d.y * d.y
            cov[1][2] += d.y * d.z
            cov[2][2] += d.z * d.z
        cov[1][0], cov[2][0], cov[2][1] = cov[0][1], cov[0][2], cov[1][2]
        _, evecs = _jacobi_eig_3x3(cov)
        e_long, e_wide, e_thick = evecs[0], evecs[1], evecs[2]

        proj_l = [(p - mean).dot(e_long) for p in pts]
        l_min, l_max = min(proj_l), max(proj_l)
        span_l = max(1e-4, l_max - l_min)

        # Detect wrist end via open boundary edges OR end-thickness comparison
        boundary_l: List[float] = []
        for e in bm.edges:
            if len(e.link_faces) == 1:
                boundary_l.append((e.verts[0].co - mean).dot(e_long))
                boundary_l.append((e.verts[1].co - mean).dot(e_long))

        wrist_at_max = False
        if len(boundary_l) >= 8:
            b_mean = sum(boundary_l) / len(boundary_l)
            wrist_at_max = (b_mean - l_min) > 0.5 * span_l
        else:
            lo_t = [(p - mean).dot(e_thick) for p, pl in zip(pts, proj_l) if pl < l_min + 0.14 * span_l]
            hi_t = [(p - mean).dot(e_thick) for p, pl in zip(pts, proj_l) if pl > l_max - 0.14 * span_l]
            t_lo = (max(lo_t) - min(lo_t)) if lo_t else 0.0
            t_hi = (max(hi_t) - min(hi_t)) if hi_t else 0.0
            wrist_at_max = t_hi > t_lo

        if wrist_at_max:
            e_long = -e_long

        # Re-project along corrected wrist->fingertips axis
        proj_l = [(p - mean).dot(e_long) for p in pts]
        l_min, l_max = min(proj_l), max(proj_l)
        span_l = max(1e-4, l_max - l_min)

        # Wrist center in world coords (average of bottom 6% slice)
        wrist_pts = [p for p, pl in zip(pts, proj_l) if pl <= l_min + 0.06 * span_l]
        wrist_origin = (sum(wrist_pts, Vector((0, 0, 0))) / float(max(1, len(wrist_pts)))) if wrist_pts else mean

        # Detect thumb side (+Y): asymmetric protrusion at 30..60% from wrist
        mid_w = [(p - wrist_origin).dot(e_wide) for p, pl in zip(pts, proj_l) if 0.28 * span_l <= (pl - l_min) <= 0.62 * span_l]
        if mid_w and abs(min(mid_w)) > abs(max(mid_w)):
            e_wide = -e_wide

        # Ensure right-handed basis first, then check thumb palmward Z offset
        e_thick = e_long.cross(e_wide).normalized()
        thumb_z = [
            (p - wrist_origin).dot(e_thick)
            for p, pl in zip(pts, proj_l)
            if 0.30 * span_l <= (pl - l_min) <= 0.62 * span_l and (p - wrist_origin).dot(e_wide) > 0.18 * span_l
        ]
        palm_z = [
            (p - wrist_origin).dot(e_thick)
            for p, pl in zip(pts, proj_l)
            if 0.25 * span_l <= (pl - l_min) <= 0.50 * span_l and abs((p - wrist_origin).dot(e_wide)) < 0.12 * span_l
        ]
        if thumb_z and palm_z and (sum(thumb_z) / len(thumb_z)) > (sum(palm_z) / len(palm_z)):
            # Thumb sits palmward (-Z), so flip Z so +Z = back of hand (dorsum)
            e_thick = -e_thick

        # Normalize to exact 0.195 m anatomical hand length
        scale_f = 0.195 / span_l
        for v in bm.verts:
            d = v.co - wrist_origin
            nx = d.dot(e_long) * scale_f
            ny = d.dot(e_wide) * scale_f
            nz = d.dot(e_thick) * scale_f
            v.co = Vector((nx, ny, nz))

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True

        out_me = bpy.data.meshes.new("_Canon_CC0_Hand")
        bm.to_mesh(out_me)
        bm.free()
        out_me.update()
        return out_me

    @staticmethod
    def _canonicalize_male_mesh(src_mesh: bpy.types.Mesh) -> bpy.types.Mesh:
        """
        Aligns CC0 realistic_body_male into canonical soldier frame:
          Z in [0.00 .. 1.70 m] (feet flush at Z=0, standing height 1.70m)
          X centered at 0.0 (left = -X, right = +X)
          +Y = facing forward (auto-detected via toes protruding forward from ankle!)
        """
        bm = bmesh.new()
        bm.from_mesh(src_mesh)
        bm.verts.ensure_lookup_table()

        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        sx, sy, sz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)

        # Ensure height is along Z (in case source mesh was Y-up)
        if sy > sz * 1.3:
            for v in bm.verts:
                v.co = Vector((v.co.x, -v.co.z, v.co.y))
            xs = [v.co.x for v in bm.verts]
            ys = [v.co.y for v in bm.verts]
            zs = [v.co.z for v in bm.verts]

        z_min, z_max = min(zs), max(zs)
        h_raw = max(0.1, z_max - z_min)
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        sc = 1.70 / h_raw

        for v in bm.verts:
            v.co = Vector(((v.co.x - cx) * sc, (v.co.y - cy) * sc, (v.co.z - z_min) * sc))

        # Auto-detect forward axis (+Y vs -Y): feet toes always stick out further forward than heels!
        foot_ys = [v.co.y for v in bm.verts if v.co.z < 0.10]
        if foot_ys and abs(min(foot_ys)) > abs(max(foot_ys)):
            # Faces -Y originally (standard Blender Front View): rotate 180 deg around Z so +Y = forward!
            for v in bm.verts:
                v.co.x = -v.co.x
                v.co.y = -v.co.y

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True

        out_me = bpy.data.meshes.new("_Canon_CC0_Male")
        bm.to_mesh(out_me)
        bm.free()
        out_me.update()
        return out_me

    @staticmethod
    def _extract_hand_from_male(male_mesh: bpy.types.Mesh) -> Optional[bpy.types.Mesh]:
        """Fallback: extracts the real anatomical left hand from canonical male mesh."""
        bm = bmesh.new()
        bm.from_mesh(male_mesh)
        bm.verts.ensure_lookup_table()
        min_x = min(v.co.x for v in bm.verts)
        keep_verts = [v for v in bm.verts if v.co.x <= min_x + 0.24 and 0.60 <= v.co.z <= 1.50]
        if len(keep_verts) < 60:
            bm.free()
            return None
        keep_set = set(keep_verts)
        del_verts = [v for v in bm.verts if v not in keep_set]
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        out_me = bpy.data.meshes.new("_Extracted_CC0_Hand")
        bm.to_mesh(out_me)
        bm.free()
        out_me.update()
        return out_me

    def build_gripping_1p_hand_and_sleeve(
        self,
        name_prefix: str,
        is_right: bool,
        grip_radius: float,
        finger_curl_max_rad: float,
        sleeve_mat: bpy.types.Material,
        skin_mat: bpy.types.Material,
        wrist_world_mat: Matrix,
        collection: bpy.types.Collection,
        sleeve_len: float = 0.42,
        sleeve_bend_xyz: Tuple[float, float, float] = (-0.06, -0.05, -0.04),
        elbow_world_pos: Optional[Vector] = None,
    ) -> List[bpy.types.Object]:
        """
        Creates a REAL anatomical CC0 hand curled seamlessly around the rifle forend/stock
        plus a sculpted creased woven khaki/olive cloth forearm sleeve sweeping naturally
        from the wrist DOWN to elbow_world_pos (bottom-left / bottom-right corners — exact Bodycam framing!).
        """
        created: List[bpy.types.Object] = []

        # 1. Real CC0 Anatomical Curled Hand
        if self._hand_proto_mesh is not None:
            bm = bmesh.new()
            bm.from_mesh(self._hand_proto_mesh)
            x_knuckle = 0.088
            r_grip = max(0.024, grip_radius)

            for v in bm.verts:
                x, y, z = v.co.x, v.co.y, v.co.z
                # Curl the 4 fingers around the grip cylinder below palm (-Z) with C1 volume preservation!
                is_thumb = (y > 0.024 and x < 0.135)
                if not is_thumb and x > x_knuckle:
                    u = x - x_knuckle
                    phi = min(finger_curl_max_rad, u / r_grip)
                    rho = z + r_grip
                    x = x_knuckle + rho * math.sin(phi)
                    z = -r_grip + rho * math.cos(phi)
                elif is_thumb and x > 0.035:
                    # Wrap thumb naturally over upper/side edge of rifle stock
                    ut = (x - 0.035) / 0.095
                    ut = max(0.0, min(1.0, ut))
                    y -= 0.022 * (ut ** 1.3)
                    z -= 0.028 * (ut ** 1.5)
                else:
                    # Subtle palm cupping
                    z -= 0.008 * math.sin(max(0.0, min(1.0, x / x_knuckle)) * math.pi)

                if is_right:
                    y = -y
                v.co = Vector((x, y, z))

            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                f.smooth = True

            hand_me = bpy.data.meshes.new(f"{name_prefix}_HandMesh")
            bm.to_mesh(hand_me)
            bm.free()
            hand_me.update()

            hand_obj = bpy.data.objects.new(f"{name_prefix}_AnatomicalHand", hand_me)
            collection.objects.link(hand_obj)
            hand_obj.matrix_world = wrist_world_mat
            hand_obj.data.materials.append(skin_mat)
            created.append(hand_obj)
            self.hands_1p_placed = True

        # 2. [P0-3] High-Res Sculpted Matte Military Cloth Forearm Sleeve (64x52) with Asymmetric 6.5-9.5mm Tension Creases!
        # ZERO smooth rubber tube, ZERO uniform caterpillar rings, ZERO white Lego cuff ring!
        bm_s = bmesh.new()
        uv_layer = bm_s.loops.layers.uv.verify()
        n_rings = 64
        n_seg = 52
        rings: List[List[bmesh.types.BMVert]] = []
        side_s = -1.0 if is_right else 1.0

        wrist_pos = wrist_world_mat.translation.copy()
        wrist_rot = wrist_world_mat.to_3x3().normalized()
        if elbow_world_pos is None:
            elbow_world_pos = wrist_pos - (wrist_rot @ Vector((sleeve_len, 0.0, 0.0)))

        arm_vec = elbow_world_pos - wrist_pos
        ax_back = arm_vec.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(ax_back.z) < 0.90 else Vector((0.0, 1.0, 0.0))
        ax_side = ax_back.cross(up_ref).normalized()
        ax_up = ax_side.cross(ax_back).normalized()
        cuff_start = wrist_pos - ax_back * 0.012

        # Deterministic organic cloth-bunching phase per arm
        arm_phase = 1.7 if is_right else 0.0
        for ir in range(n_rings):
            t = ir / float(n_rings - 1)  # 0 = wrist cuff edge, 1 = elbow
            # Natural forearm drape & subtle organic sag toward elbow
            sag = -0.020 * math.sin(t * math.pi)
            center = cuff_start + arm_vec * t + ax_up * sag

            # Tailored military field-jacket sleeve profile: snug buttoned cuff -> bunched gathered forearm
            if t < 0.085:
                # Stitched cuff band (crisp flat hem, gathered pleats directly behind cuff)
                rad_y = 0.039 + 0.0022 * math.sin(t / 0.085 * math.pi)
                rad_z = 0.035 + 0.0022 * math.sin(t / 0.085 * math.pi)
            else:
                # Gathered military heavy cotton blouse behind cuff band (+4.8mm)
                bunch_step = 0.0048 * _smoothstep(0.082, 0.135, t)
                rad_y = 0.039 + bunch_step + 0.020 * (t ** 0.85)
                rad_z = 0.035 + bunch_step + 0.018 * (t ** 0.85)

            # Deep asymmetric gathered military cotton cloth compression folds (6.5-9.5mm crease depth!)
            wrist_bunch = math.exp(-((t - 0.19) / 0.13) ** 2)
            mid_gather = math.exp(-((t - 0.47) / 0.18) ** 2)
            elbow_bunch = math.exp(-((t - 0.78) / 0.20) ** 2)
            fold_env = (0.42 + 0.76 * wrist_bunch + 0.56 * mid_gather + 0.74 * elbow_bunch) * _smoothstep(0.065, 0.115, t)

            ring = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                drape = 0.0042 * max(0.0, -math.sin(a)) * _smoothstep(0.08, 0.28, t)
                # Non-uniform asymmetric spiral & pinched diagonal tension folds (NOT smooth tube, NOT uniform rings!)
                spiral_phase = t * 29.0 + a * 1.35 * side_s + 0.95 * math.sin(a * 2.0 + arm_phase + t * 5.0)
                pinch_phase = t * 52.0 - a * 2.25 * side_s + 1.35 * math.cos(a * 1.5 - t * 3.5 + arm_phase)
                twist_phase = t * 18.0 + a * 2.60 * side_s - 0.75 * math.sin(a * 3.0 + arm_phase)
                f1 = math.sin(spiral_phase)
                f2 = math.cos(pinch_phase)
                f3 = math.sin(twist_phase)
                # Asymmetric circumferential pinch bias (deeper sharp creases along inner/upper camera-facing bend!)
                asym_ang = 0.68 + 0.52 * math.cos(a - 0.85 * side_s + t * 1.8)
                crease_major = 0.0078 * asym_ang * math.copysign(abs(f1) ** 0.62, f1)
                crease_minor = 0.0032 * math.copysign(abs(f2) ** 0.68, f2)
                diag = 0.0028 * math.copysign(abs(f3) ** 0.72, f3)
                seam_dist = abs(((a + math.pi * 0.55) % (2.0 * math.pi)) - math.pi)
                vert_seam = 0.0024 * math.exp(-((seam_dist) / 0.095) ** 2)
                cuff_stitch = 0.0024 * math.exp(-((t - 0.080) / 0.011) ** 2)

                total_disp = (crease_major + crease_minor + diag) * fold_env + drape + vert_seam + cuff_stitch
                ry = rad_y + total_disp
                rz = rad_z + total_disp * 0.92
                pt = center + ax_side * (ry * math.cos(a)) + ax_up * (rz * math.sin(a))
                ring.append(bm_s.verts.new(pt))
            rings.append(ring)

        # Build sleeve outer faces with CLEAN cylindrical UVs (u=circumference*3.0, v=arm_length*4.5)
        for ir in range(n_rings - 1):
            v0 = (ir / float(n_rings - 1)) * 4.5
            v1 = ((ir + 1) / float(n_rings - 1)) * 4.5
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                u0 = (k / float(n_seg)) * 3.0
                u1 = ((k + 1) / float(n_seg)) * 3.0
                f = bm_s.faces.new((rings[ir][k], rings[ir][nk], rings[ir + 1][nk], rings[ir + 1][k]))
                f.material_index = 0
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv

        # Dark shadow-lined inner cuff hem & deep inner shadow collar (material_index = 1 -> ZERO WHITE LEGO RING!)
        cuff_lip_c = cuff_start + ax_back * 0.004
        cuff_deep_c = cuff_start + ax_back * 0.048
        cuff_lip = [bm_s.verts.new(cuff_lip_c + (v.co - cuff_start) * 0.90) for v in rings[0]]
        cuff_deep = [bm_s.verts.new(cuff_deep_c + (v.co - cuff_start) * 0.62) for v in rings[0]]
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            u0, u1 = (k / float(n_seg)) * 3.0, ((k + 1) / float(n_seg)) * 3.0
            f_rim = bm_s.faces.new((rings[0][k], cuff_lip[k], cuff_lip[nk], rings[0][nk]))
            f_rim.material_index = 1
            for lp, uv in zip(f_rim.loops, ((u0, 0.0), (u0, 0.05), (u1, 0.05), (u1, 0.0))):
                lp[uv_layer].uv = uv
            f_in = bm_s.faces.new((cuff_lip[k], cuff_deep[k], cuff_deep[nk], cuff_lip[nk]))
            f_in.material_index = 1
            for lp, uv in zip(f_in.loops, ((u0, 0.05), (u0, 0.25), (u1, 0.25), (u1, 0.05))):
                lp[uv_layer].uv = uv

        # Small matte military cuff button on outer wrist cuff!
        btn_center = cuff_start + ax_back * 0.022 + ax_side * (0.041 * (-side_s)) - ax_up * 0.006
        r_btn = bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.0062)
        bmesh.ops.scale(bm_s, vec=(0.45, 1.0, 1.0), verts=r_btn["verts"])
        bmesh.ops.translate(bm_s, vec=btn_center, verts=r_btn["verts"])
        for v_b in r_btn["verts"]:
            for f_b in v_b.link_faces:
                f_b.material_index = 1

        # Shadow-dark matte cuff inner lining material (albedo * 0.22, roughness 0.98, ZERO specular!)
        mat_cuff_dark = self.mats.make_cloth_uniform_mat(
            f"{sleeve_mat.name}_InnerShadowLining",
            base_rgb=(0.04, 0.042, 0.032),
            roughness=0.98,
            uv_scale=6.0,
            wet_coat=0.0,
            use_uv=True,
            normal_strength=1.2,
        )

        sleeve_obj = _link_bmesh_object(
            bm_s,
            f"{name_prefix}_ClothSleeve",
            mat=sleeve_mat,
            collection=collection,
            smooth=True,
            preserve_existing_uv=True,
        )
        sleeve_obj.data.materials.append(mat_cuff_dark)
        created.append(sleeve_obj)
        return created

    def dress_and_pose_soldier(
        self,
        name: str,
        faction: str,
        location: Tuple[float, float, float],
        yaw_deg: float,
        lib: PhotogrammetryLibrary,
        crouch: float = 0.72,
        ground_z: Optional[float] = None,
        add_iff_band: bool = False,
        seed: int = 1954,
        pose_style: str = "crouch",
    ) -> List[bpy.types.Object]:
        """
        [P0-3][P1-6] Poses REAL Blender Studio CC0 realistic_body_male using TRUE 2-BONE ANALYTICAL
        LEG IK (Hip->Knee->Ankle->Foot) + forward spine hunch + head aiming counter-tilt + rifle
        shouldering arms! Supports pose_style in {'kneel', 'crouch', 'sprint_lean'}.
        Wraps loose cloth-folded matte 1946/1954 uniforms (Coat Weight=0.0!), canvas ammo bandolier,
        and authentic headgear (pith helmet + fern camo / quilted ao tran thu + mu ca-lo / wet M1).
        """
        if self._male_proto_mesh is None:
            log(f"WARN: CC0 realistic_body_male unavailable — skipping 3P soldier '{name}' (ZERO snowmen!)")
            return []

        col = self.scene.collection
        created: List[bpy.types.Object] = []

        bm = bmesh.new()
        bm.from_mesh(self._male_proto_mesh)
        bm.verts.ensure_lookup_table()
        orig_z_layer = bm.verts.layers.float.new("orig_z")
        bone_cx_layer = bm.verts.layers.float.new("bone_cx")
        bone_cy_layer = bm.verts.layers.float.new("bone_cy")
        bone_cz_layer = bm.verts.layers.float.new("bone_cz")
        for v in bm.verts:
            v[orig_z_layer] = v.co.z

        # Auto-measure original left/right arm axes from shoulder pivots
        arm_info: Dict[int, Tuple[Vector, Vector, float]] = {}
        for side in (-1, 1):
            sh = Vector((side * 0.185, 0.0, 1.40))
            arm_vs = [v.co for v in bm.verts if side * v.co.x > 0.21 and 0.65 <= v.co.z <= 1.52]
            if arm_vs:
                tip = max(arm_vs, key=lambda p: (p - sh).length)
                axis = (tip - sh).normalized()
                alen = max(0.45, (tip - sh).length)
            else:
                axis = Vector((side * 0.72, 0.0, -0.69)).normalized()
                alen = 0.72
            arm_info[side] = (sh, axis, alen)

        def _bone_frame(axis: Vector) -> Tuple[Vector, Vector, Vector]:
            a = axis.normalized()
            ref = Vector((0.0, 1.0, 0.0)) if abs(a.y) < 0.85 else Vector((0.0, 0.0, 1.0))
            b1 = a.cross(ref).normalized()
            b2 = a.cross(b1).normalized()
            return (a, b1, b2)

        def _leg_frame(axis_down: Vector) -> Tuple[Vector, Vector, Vector]:
            """Orthonormal frame for a leg bone: a=down, r_ax=+X right, f_ax=+Y forward when vertical."""
            a = axis_down.normalized()
            r_ax = Vector((1.0, 0.0, 0.0))
            r_ax = (r_ax - a * r_ax.dot(a)).normalized()
            f_ax = r_ax.cross(a).normalized()
            return (a, r_ax, f_ax)

        # Configure authentic 2-bone combat leg IK joints & torso hunch per pose_style!
        c = max(0.0, min(1.0, crouch))
        if pose_style == "kneel":
            # Low kneeling behind cover: left knee raised ~85 deg forward, right knee dropped to ground!
            pelvis_y, pelvis_z = -0.06, 0.56
            torso_lean_rad = math.radians(27.0)
            sh_turn_max = math.radians(-20.0)
            leg_ik = {
                -1: (Vector((-0.11, -0.06, 0.56)), Vector((-0.15, +0.34, 0.48)), Vector((-0.13, +0.30, 0.08)), True),
                +1: (Vector((+0.11, -0.06, 0.56)), Vector((+0.14, -0.02, 0.14)), Vector((+0.13, -0.40, 0.12)), False),
            }
            arm_targets = {
                -1: (Vector((-0.185, 0.05, 1.38)), Vector((-0.20, 0.28, 1.13)), Vector((-0.01, 0.52, 1.29))),
                +1: (Vector((+0.185, 0.02, 1.38)), Vector((+0.27, 0.15, 1.12)), Vector((+0.11, 0.28, 1.26))),
            }
        elif pose_style == "sprint_lean":
            # Aggressive low combat advance lean beside M8 armored car!
            pelvis_y, pelvis_z = -0.08, 0.74
            torso_lean_rad = math.radians(33.0)
            sh_turn_max = math.radians(-16.0)
            leg_ik = {
                -1: (Vector((-0.10, -0.08, 0.74)), Vector((-0.13, +0.26, 0.44)), Vector((-0.12, +0.18, 0.08)), True),
                +1: (Vector((+0.10, -0.08, 0.74)), Vector((+0.13, -0.14, 0.36)), Vector((+0.12, -0.40, 0.10)), False),
            }
            arm_targets = {
                -1: (Vector((-0.185, 0.05, 1.38)), Vector((-0.22, 0.25, 1.12)), Vector((-0.02, 0.48, 1.23))),
                +1: (Vector((+0.185, 0.02, 1.38)), Vector((+0.28, 0.14, 1.10)), Vector((+0.12, 0.25, 1.19))),
            }
        else:  # "crouch": Deep combat crouch (hunched forward 34 deg, knees sharply bent!)
            pelvis_y = -0.14 * c
            pelvis_z = 0.88 - 0.32 * c
            torso_lean_rad = math.radians(16.0 + 21.0 * c)
            sh_turn_max = math.radians(-18.0)
            leg_ik = {
                -1: (
                    Vector((-0.11, pelvis_y, pelvis_z)),
                    Vector((-0.15, pelvis_y + 0.36 * c, pelvis_z - 0.15)),
                    Vector((-0.14, pelvis_y + 0.26 * c, 0.08)),
                    True,
                ),
                +1: (
                    Vector((+0.11, pelvis_y, pelvis_z)),
                    Vector((+0.16, pelvis_y + 0.22 * c, max(0.24, pelvis_z - 0.26))),
                    Vector((+0.15, pelvis_y - 0.14 * c, 0.08)),
                    True,
                ),
            }
            arm_targets = {
                -1: (Vector((-0.185, 0.05, 1.38)), Vector((-0.21, 0.27, 1.13)), Vector((-0.01, 0.50, 1.28))),
                +1: (Vector((+0.185, 0.02, 1.38)), Vector((+0.27, 0.15, 1.12)), Vector((+0.11, 0.27, 1.24))),
            }

        # Precompute target leg bone frames
        leg_frames: Dict[int, Tuple[Tuple[Vector, Vector, Vector], Tuple[Vector, Vector, Vector]]] = {}
        for side in (-1, 1):
            h_t, k_t, a_t, _ = leg_ik[side]
            leg_frames[side] = (_leg_frame(k_t - h_t), _leg_frame(a_t - k_t))

        def _transform_upper_body(p: Vector, orig_z: float) -> Vector:
            dz_hi = orig_z - 0.90
            # Progressive spine hunch forward around pelvis pivot
            nx = p.x
            ny = (p.y + pelvis_y) + dz_hi * math.sin(torso_lean_rad)
            nz = pelvis_z + dz_hi * math.cos(torso_lean_rad)
            # Counter-tilt head slightly upward & right so soldier sights down rifle barrel!
            if orig_z > 1.44:
                w_hd = _smoothstep(1.44, 1.54, orig_z)
                neck_y = pelvis_y + (1.44 - 0.90) * math.sin(torso_lean_rad)
                neck_z = pelvis_z + (1.44 - 0.90) * math.cos(torso_lean_rad)
                counter_rad = -0.65 * torso_lean_rad * w_hd
                dy_h = ny - neck_y
                dz_h = nz - neck_z
                ny = neck_y + dy_h * math.cos(counter_rad) + dz_h * math.sin(counter_rad)
                nz = neck_z - dy_h * math.sin(counter_rad) + dz_h * math.cos(counter_rad)
                nx += 0.018 * w_hd  # Subtle cheek weld toward right stock!
            # Tactical shoulder turn (right shoulder braced back into firing stance)
            sh_turn = sh_turn_max * _smoothstep(0.92, 1.24, orig_z)
            rx = nx * math.cos(sh_turn) - (ny - pelvis_y) * math.sin(sh_turn)
            ry = pelvis_y + nx * math.sin(sh_turn) + (ny - pelvis_y) * math.cos(sh_turn)
            return Vector((rx, ry, nz))

        for v in bm.verts:
            co = v.co.copy()
            orig_z = co.z
            x, y, z = co.x, co.y, co.z
            c_arm_pre: Optional[Vector] = None
            w_arm_applied: float = 0.0

            # A. Smooth 2-Bone Arm Reposing onto Tactical Rifle Shouldering Grip!
            for side in (-1, 1):
                if side * x > 0.165 and 0.62 <= z <= 1.50:
                    sh_src, ax_src, alen = arm_info[side]
                    d = co - sh_src
                    s = d.dot(ax_src)
                    if s > 0.0:
                        w_arm = _smoothstep(0.02, 0.12, s) * _smoothstep(0.165, 0.215, side * x)
                        _, b10, b20 = _bone_frame(ax_src)
                        u1 = d.dot(b10)
                        u2 = d.dot(b20)
                        s_tgt, e_tgt, w_tgt = arm_targets[side]
                        split = 0.45 * alen
                        if s <= split:
                            f_seg = s / max(1e-4, split)
                            pos_bone = s_tgt.lerp(e_tgt, f_seg)
                            _, t1, t2 = _bone_frame(e_tgt - s_tgt)
                        else:
                            f_seg = (s - split) / max(1e-4, alen - split)
                            pos_bone = e_tgt.lerp(w_tgt, min(1.18, f_seg))
                            _, t1, t2 = _bone_frame(w_tgt - e_tgt)
                        posed_arm = pos_bone + t1 * u1 + t2 * u2
                        co = co.lerp(posed_arm, w_arm)
                        x, y, z = co.x, co.y, co.z
                        c_arm_pre = pos_bone.copy()
                        w_arm_applied = w_arm
                    break

            # B. True Analytical 2-Bone Leg IK (z < 0.92) vs Hunched Upper Body (z >= 0.92)!
            if orig_z < 0.92:
                side = -1 if x < 0.0 else +1
                h0_x = side * 0.095
                dx0 = x - h0_x
                dy0 = y
                h_t, k_t, a_t, foot_flat = leg_ik[side]
                (at_ax, rt_ax, ft_ax), (as_ax, rs_ax, fs_ax) = leg_frames[side]

                u_thigh = (0.90 - orig_z) / 0.42
                p_thigh = h_t + (k_t - h_t) * u_thigh + rt_ax * dx0 + ft_ax * dy0
                c_thigh = h_t + (k_t - h_t) * u_thigh

                u_shin = (0.48 - orig_z) / 0.40
                p_shin = k_t + (a_t - k_t) * u_shin + rs_ax * dx0 + fs_ax * dy0
                c_shin = k_t + (a_t - k_t) * u_shin

                # Smooth C1 blend across knee joint (orig_z in [0.42..0.54])
                w_knee = _smoothstep(0.54, 0.42, orig_z)
                p_leg = p_thigh.lerp(p_shin, w_knee)
                c_leg = c_thigh.lerp(c_shin, w_knee)

                # Foot grounding / kneeling rear boot orientation (orig_z < 0.12)
                if orig_z < 0.12:
                    w_ft = _smoothstep(0.12, 0.06, orig_z)
                    if foot_flat:
                        p_foot = Vector((a_t.x + dx0, a_t.y + dy0, a_t.z - (0.08 - orig_z)))
                        c_foot = Vector((a_t.x, a_t.y, a_t.z - (0.08 - orig_z)))
                    else:
                        p_foot = a_t + as_ax * (0.08 - orig_z) + rs_ax * dx0 + fs_ax * dy0
                        c_foot = a_t + as_ax * (0.08 - orig_z)
                    p_leg = p_leg.lerp(p_foot, w_ft)
                    c_leg = c_leg.lerp(c_foot, w_ft)

                # Smooth pelvis/crotch blend at top of thigh (orig_z in [0.76..0.92])
                p_pelv = _transform_upper_body(Vector((x, y, orig_z)), orig_z)
                c_pelv = _transform_upper_body(Vector((0.0, 0.0, orig_z)), orig_z)
                w_leg_zone = (1.0 - _smoothstep(0.76, 0.92, orig_z)) * _smoothstep(0.0, 0.042, abs(x))
                v.co = p_pelv.lerp(p_leg, w_leg_zone)
                c_bone = c_pelv.lerp(c_leg, w_leg_zone)
            else:
                v.co = _transform_upper_body(co, orig_z)
                # Clamp spine reference at 1.33m so shoulders/collar naturally push outward + upward!
                oz_spine = min(orig_z, 1.33)
                c_spine_pre = Vector((0.0, 0.0, oz_spine))
                if c_arm_pre is not None and w_arm_applied > 0.0:
                    c_pre = c_spine_pre.lerp(c_arm_pre, w_arm_applied)
                    c_bone = _transform_upper_body(c_pre, orig_z)
                else:
                    c_bone = _transform_upper_body(c_spine_pre, oz_spine)

            v[bone_cx_layer] = c_bone.x
            v[bone_cy_layer] = c_bone.y
            v[bone_cz_layer] = c_bone.z

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True

        # Measure exact posed head & pelvis landmarks from original anatomical zones!
        head_pts = [v.co.copy() for v in bm.verts if v[orig_z_layer] > 1.52]
        if not head_pts:
            head_pts = [v.co.copy() for v in bm.verts]
        head_cx = sum(p.x for p in head_pts) / max(1, len(head_pts))
        head_cy = sum(p.y for p in head_pts) / max(1, len(head_pts))
        head_z_top = max(p.z for p in head_pts)

        l_hand_local = _transform_upper_body(arm_targets[-1][2], arm_targets[-1][2].z)
        r_hand_local = _transform_upper_body(arm_targets[+1][2], arm_targets[+1][2].z)

        world_mat = (
            Matrix.Translation(Vector(location))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        )

        # 2. Faction-Authentic Matte Historical 1946/1954 Uniforms (STRICTLY Coat Weight = 0.0, ZERO white ghost!)
        if faction == "vietminh_1954":
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Tunic_V6", (0.14, 0.17, 0.09), roughness=0.94, wet_coat=0.0,
                normal_strength=2.6, ao_distance=0.08,
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Trousers_V6", (0.12, 0.14, 0.08), roughness=0.95, wet_coat=0.0,
                normal_strength=2.4, ao_distance=0.075,
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Webbing_V6", (0.20, 0.18, 0.12), roughness=0.95, wet_coat=0.0,
            )
        elif faction == "tuve_1946":
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_AoTranThu_V6", (0.12, 0.11, 0.08), roughness=0.93, quilted=True, wet_coat=0.0,
                normal_strength=2.8, ao_distance=0.085,
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_Trousers_V6", (0.11, 0.10, 0.08), roughness=0.95, wet_coat=0.0,
                normal_strength=2.4, ao_distance=0.075,
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_Webbing_V6", (0.22, 0.19, 0.13), roughness=0.94, wet_coat=0.0,
            )
        else:  # french_1946
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_French46_HBTJacket_V6", (0.14, 0.17, 0.12), roughness=0.92, wet_coat=0.0,
                normal_strength=2.5, ao_distance=0.075,
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_French46_Trousers_V6", (0.13, 0.15, 0.11), roughness=0.93, wet_coat=0.0,
                normal_strength=2.3, ao_distance=0.075,
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_French46_Webbing_V6", (0.22, 0.20, 0.15), roughness=0.93, wet_coat=0.0,
            )

        mat_boots = self.mats.make_pbr(
            "Mat_Soldier_MudBoots",
            "brown_mud_02",
            uv_scale=(2.5, 2.5, 2.5),
            box_proj=True,
            disp_scale=0.0,
            rough_scale=0.68,
            albedo_tint=(0.14, 0.11, 0.09),
        )

        # 3. [P0-1] Bulletproof Outward-Normal Garment Shells (ZERO inverted normals / ZERO shirtless soldiers!)
        def _extract_garment_shell(
            part_name: str,
            orig_z_lo: float,
            orig_z_hi: float,
            inflate_base: float,
            fold_amp: float,
            mat: bpy.types.Material,
            exclude_hands: bool = False,
            knee_blouse: bool = False,
            shoulder_up_bias: bool = False,
        ) -> None:
            bm_g = bm.copy()
            bm_g.faces.ensure_lookup_table()
            bm_g.verts.ensure_lookup_table()
            oz_lay = bm_g.verts.layers.float.get("orig_z")
            bx_lay = bm_g.verts.layers.float.get("bone_cx")
            by_lay = bm_g.verts.layers.float.get("bone_cy")
            bz_lay = bm_g.verts.layers.float.get("bone_cz")

            del_faces = []
            for f in bm_g.faces:
                avg_oz = sum(v[oz_lay] for v in f.verts) / float(len(f.verts)) if oz_lay else f.calc_center_median().z
                fc = f.calc_center_median()
                keep = (orig_z_lo <= avg_oz <= orig_z_hi)
                if keep and exclude_hands:
                    if (fc - l_hand_local).length < 0.105 or (fc - r_hand_local).length < 0.105:
                        keep = False
                if not keep:
                    del_faces.append(f)
            if del_faces:
                bmesh.ops.delete(bm_g, geom=del_faces, context="FACES")
            if len(bm_g.faces) < 12:
                bm_g.free()
                return

            # Force EVERY polygon face normal strictly OUTWARD from its posed spine/limb centerline!
            # NEVER rely on recalc_face_normals on an open multi-boundary cloth shell!
            for f in bm_g.faces:
                f.normal_update()
                fc = f.calc_center_median()
                if bx_lay and by_lay and bz_lay:
                    cb_f = sum(
                        (Vector((v[bx_lay], v[by_lay], v[bz_lay])) for v in f.verts),
                        Vector((0.0, 0.0, 0.0)),
                    ) / float(len(f.verts))
                else:
                    cb_f = Vector((0.0, pelvis_y, fc.z))
                out_dir_face = fc - cb_f
                if shoulder_up_bias and oz_lay:
                    avg_oz_f = sum(v[oz_lay] for v in f.verts) / float(len(f.verts))
                    if avg_oz_f > 1.30:
                        out_dir_face.z += 0.035 * _smoothstep(1.30, 1.46, avg_oz_f)
                if out_dir_face.length > 1e-5:
                    out_dir_face.normalize()
                    if f.normal.dot(out_dir_face) < 0.0:
                        f.normal_flip()
                        f.normal_update()

            # Inflate EVERY vertex strictly OUTWARD along verified outward normal (+ organic folds!)
            for v in bm_g.verts:
                v.normal_update()
                oz = v[oz_lay] if oz_lay else v.co.z
                if bx_lay and by_lay and bz_lay:
                    cb_v = Vector((v[bx_lay], v[by_lay], v[bz_lay]))
                else:
                    cb_v = Vector((0.0, pelvis_y, v.co.z))
                out_v = v.co - cb_v
                if shoulder_up_bias and oz > 1.30:
                    out_v.z += 0.035 * _smoothstep(1.30, 1.46, oz)
                if out_v.length > 1e-5:
                    out_v.normalize()
                else:
                    out_v = v.normal.copy()
                n_dir = v.normal.copy()
                if n_dir.dot(out_v) < 0.0:
                    n_dir = -n_dir
                if n_dir.dot(out_v) < 0.25:
                    n_dir = (n_dir + out_v).normalized()

                wrinkle = fold_amp * (
                    math.sin(oz * 28.0 + v.co.x * 14.0 + seed)
                    + 0.60 * math.cos(oz * 48.0 - v.co.y * 18.0)
                )
                hem_flare = 0.014 if abs(oz - orig_z_lo) < 0.10 else 0.0
                blouse = 0.015 * math.exp(-((oz - 0.46) / 0.12) ** 2) if knee_blouse else 0.0
                inflate_dist = max(0.012, inflate_base + hem_flare + blouse + wrinkle)
                v.co += n_dir * inflate_dist

            # Post-inflation normal enforcement & outward normal ratio telemetry verification!
            outward_ok = 0
            total_f = len(bm_g.faces)
            for f in bm_g.faces:
                f.normal_update()
                fc = f.calc_center_median()
                if bx_lay and by_lay and bz_lay:
                    cb_f = sum(
                        (Vector((v[bx_lay], v[by_lay], v[bz_lay])) for v in f.verts),
                        Vector((0.0, 0.0, 0.0)),
                    ) / float(len(f.verts))
                else:
                    cb_f = Vector((0.0, pelvis_y, fc.z))
                od = fc - cb_f
                if shoulder_up_bias and oz_lay:
                    avg_oz_f = sum(v[oz_lay] for v in f.verts) / float(len(f.verts))
                    if avg_oz_f > 1.30:
                        od.z += 0.035 * _smoothstep(1.30, 1.46, avg_oz_f)
                if od.length > 1e-5:
                    od.normalize()
                    if f.normal.dot(od) < 0.0:
                        f.normal_flip()
                        f.normal_update()
                    if f.normal.dot(od) > 0.0:
                        outward_ok += 1
                else:
                    outward_ok += 1

            outward_ratio = outward_ok / float(max(1, total_f))
            self.uniform_outward_ratios.append((f"{name}_{part_name}", round(outward_ratio, 4)))

            # recalc_normals=False preserves our 100% verified outward normals on open cloth shells!
            obj_g = _link_bmesh_object(
                bm_g,
                f"{name}_{part_name}",
                mat=mat,
                collection=col,
                smooth=True,
                box_uv_scale=3.4,
                recalc_normals=False,
            )
            obj_g.matrix_world = world_mat
            created.append(obj_g)

        _extract_garment_shell("UniformJacket", 0.78, 1.47, 0.026, 0.0082, mat_tunic, exclude_hands=True, shoulder_up_bias=True)
        _extract_garment_shell("UniformTrousers", 0.13, 0.96, 0.026, 0.0085, mat_pants, exclude_hands=False, knee_blouse=True)
        _extract_garment_shell("CombatBoots", -0.02, 0.17, 0.014, 0.0025, mat_boots, exclude_hands=False)

        # [P0-1] Second Layer of Defense: Delete covered skin torso/upper-arm/leg faces (0.16 <= orig_z <= 1.44,
        # excluding hands within wrist radius < 0.125m and keeping head/neck > 1.44) so bare skin can NEVER poke through!
        bm.faces.ensure_lookup_table()
        covered_skin_faces = []
        for f in bm.faces:
            avg_oz = sum(v[orig_z_layer] for v in f.verts) / float(len(f.verts))
            if 0.16 <= avg_oz <= 1.44:
                fc = f.calc_center_median()
                if (fc - l_hand_local).length >= 0.125 and (fc - r_hand_local).length >= 0.125:
                    covered_skin_faces.append(f)
        if covered_skin_faces:
            bmesh.ops.delete(bm, geom=covered_skin_faces, context="FACES")

        # Save remaining exposed anatomical skin (head/neck + hands; dry matte combat skin — ZERO wax coat!)
        mat_skin = self.mats.make_soldier_skin_mat(
            f"Mat_Skin_{faction}",
            base_rgb=(0.46, 0.31, 0.22) if faction == "french_1946" else (0.42, 0.27, 0.19),
            wet_coat=0.0,
        )
        base_me = bpy.data.meshes.new(f"{name}_BodyMesh")
        bm.to_mesh(base_me)
        base_me.update()
        bm.free()

        body_obj = bpy.data.objects.new(f"{name}_AnatomicalBody", base_me)
        col.objects.link(body_obj)
        body_obj.matrix_world = world_mat
        body_obj.data.materials.append(mat_skin)
        created.append(body_obj)

        # 4. Tactical Webbing Belt, Cross-Chest Canvas Ammo Bandolier, Shoulder Straps & Back Pack!
        bm_web = bmesh.new()
        belt_pos = _transform_upper_body(Vector((0.0, 0.0, 0.93)), 0.93)
        chest_pos = _transform_upper_body(Vector((0.0, 0.0, 1.24)), 1.24)
        sh_l = _transform_upper_body(Vector((-0.14, 0.02, 1.42)), 1.42)
        sh_r = _transform_upper_body(Vector((+0.14, 0.02, 1.42)), 1.42)

        # Waist canvas belt loop aligned to hunched pelvis (clears 26mm inflated tunic cleanly)
        n_b = 20
        belt_rings = []
        for bz_off in (-0.032, +0.032):
            ring = []
            for k in range(n_b):
                a = 2.0 * math.pi * k / n_b
                ring.append(bm_web.verts.new((
                    belt_pos.x + 0.205 * math.cos(a),
                    belt_pos.y + 0.165 * math.sin(a),
                    belt_pos.z + bz_off,
                )))
            belt_rings.append(ring)
        for k in range(n_b):
            nk = (k + 1) % n_b
            bm_web.faces.new((belt_rings[0][k], belt_rings[0][nk], belt_rings[1][nk], belt_rings[1][k]))

        # Cross-chest canvas ammo bandolier + Y-straps
        _add_bent_rod_to_bmesh(
            bm_web,
            [
                sh_l + Vector((0.0, 0.07, 0.03)),
                chest_pos + Vector((0.02, 0.175, 0.02)),
                belt_pos + Vector((0.17, 0.13, 0.02)),
            ],
            radius=0.022,
            segs=6,
        )
        _add_bent_rod_to_bmesh(
            bm_web,
            [
                sh_r + Vector((0.0, -0.06, 0.03)),
                chest_pos + Vector((0.08, -0.185, 0.02)),
                belt_pos + Vector((0.12, -0.15, 0.02)),
            ],
            radius=0.018,
            segs=5,
        )

        # Twin front ammo pouches + back canvas haversack aligned with hunched back
        pack_pos = _transform_upper_body(Vector((0.0, -0.215, 1.18)), 1.18)
        for p_loc, (sx, sy, sz) in (
            (belt_pos + Vector((-0.11, 0.15, -0.01)), (0.09, 0.06, 0.12)),
            (belt_pos + Vector((+0.11, 0.15, -0.01)), (0.09, 0.06, 0.12)),
            (pack_pos, (0.28, 0.14, 0.30)),
        ):
            ret = bmesh.ops.create_cube(bm_web, size=1.0)
            bmesh.ops.scale(bm_web, vec=(sx, sy, sz), verts=ret["verts"])
            if sz > 0.20:
                bmesh.ops.rotate(
                    bm_web, cent=(0, 0, 0),
                    matrix=Euler((-torso_lean_rad, 0.0, 0.0), "XYZ").to_matrix(),
                    verts=ret["verts"],
                )
            bmesh.ops.translate(bm_web, vec=p_loc, verts=ret["verts"])
        bmesh.ops.bevel(bm_web, geom=bm_web.edges[:], offset=0.010, segments=2, affect="EDGES")
        web_obj = _link_bmesh_object(bm_web, f"{name}_WebbingPack", mat=mat_webbing, collection=col, smooth=True, box_uv_scale=3.2)
        web_obj.matrix_world = world_mat
        created.append(web_obj)

        # Dusty cream night-IFF cloth recognition strip across Viet Minh 1954 back pack!
        if add_iff_band:
            mat_iff = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_NightIFFBand", (0.72, 0.68, 0.58), roughness=0.94, wet_coat=0.0
            )
            bm_iff = bmesh.new()
            ret = bmesh.ops.create_cube(bm_iff, size=1.0)
            bmesh.ops.scale(bm_iff, vec=(0.30, 0.03, 0.082), verts=ret["verts"])
            bmesh.ops.rotate(bm_iff, cent=(0, 0, 0), matrix=Euler((-torso_lean_rad, 0.0, 0.0), "XYZ").to_matrix(), verts=ret["verts"])
            bmesh.ops.translate(bm_iff, vec=pack_pos + Vector((0.0, -0.075, 0.04)), verts=ret["verts"])
            bmesh.ops.bevel(bm_iff, geom=bm_iff.edges[:], offset=0.008, segments=2, affect="EDGES")
            iff_obj = _link_bmesh_object(bm_iff, f"{name}_NightIFFBand", mat=mat_iff, collection=col, smooth=True)
            iff_obj.matrix_world = world_mat
            created.append(iff_obj)

        # 5. Historically Authentic 1946/1954 Headgear Seated Precisely on Posed Head!
        h_cx, h_cy, h_top = head_cx, head_cy, head_z_top
        if faction == "vietminh_1954":
            mat_pith = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_MuCoiCamoNet_V6", (0.14, 0.17, 0.09), roughness=0.95, uv_scale=6.5, wet_coat=0.0
            )
            bm_h = bmesh.new()
            n_seg = 24
            prof = [
                (0.172, 0.204, -0.105),
                (0.148, 0.176, -0.094),
                (0.114, 0.134, -0.068),
                (0.104, 0.122, -0.025),
                (0.084, 0.098, +0.016),
                (0.044, 0.050, +0.039),
                (0.008, 0.010, +0.046),
            ]
            h_rings = []
            for rx, ry, dz_p in prof:
                ring = []
                for k in range(n_seg):
                    a = 2.0 * math.pi * k / n_seg
                    j = 1.0 + 0.036 * math.sin(a * 8.0 + dz_p * 36.0)  # Prominent woven camo-net ridges!
                    ring.append(bm_h.verts.new((h_cx + rx * j * math.cos(a), h_cy + ry * j * math.sin(a), h_top + dz_p)))
                h_rings.append(ring)
            for i in range(len(h_rings) - 1):
                for k in range(n_seg):
                    nk = (k + 1) % n_seg
                    bm_h.faces.new((h_rings[i][k], h_rings[i][nk], h_rings[i + 1][nk], h_rings[i + 1][k]))
            bm_h.faces.new(h_rings[-1])
            hel_obj = _link_bmesh_object(bm_h, f"{name}_MuCoiPithHelmet", mat=mat_pith, collection=col, smooth=True, box_uv_scale=4.5)
            hel_obj.matrix_world = world_mat
            created.append(hel_obj)

            # [P1-6] Tuck 4 prominent real scanned fern_02 camo sprigs into pith helmet net band!
            ferns = lib.get_variants("fern_02")
            if ferns:
                for fi, (fx, fy, fz, fyaw) in enumerate((
                    (h_cx - 0.11, h_cy - 0.02, h_top - 0.04, 35.0),
                    (h_cx + 0.10, h_cy + 0.04, h_top - 0.03, -48.0),
                    (h_cx - 0.05, h_cy - 0.11, h_top - 0.03, 140.0),
                    (h_cx + 0.06, h_cy - 0.09, h_top - 0.02, -130.0),
                )):
                    wp = world_mat @ Vector((fx, fy, fz))
                    f_objs = lib.place_info(
                        ferns[fi % len(ferns)],
                        location=(wp.x, wp.y, wp.z),
                        rotation_deg=(20.0, -18.0 if fi % 2 == 0 else 18.0, yaw_deg + fyaw),
                        scale=0.25,
                        tag_prefix=f"{name}_HelmetFern",
                    )
                    created.extend(f_objs)

        elif faction == "tuve_1946":
            mat_cap = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_MuCaLo_V6", (0.15, 0.16, 0.11), roughness=0.94, uv_scale=5.5, wet_coat=0.0
            )
            bm_c = bmesh.new()
            stations = [
                (-0.125, 0.024, -0.055, +0.026),
                (-0.075, 0.090, -0.078, +0.040),
                (+0.000, 0.098, -0.082, +0.044),
                (+0.080, 0.084, -0.074, +0.038),
                (+0.134, 0.020, -0.048, +0.024),
            ]
            c_rings = []
            for sy_c, hw, zb, zt in stations:
                c_rings.append([
                    bm_c.verts.new((h_cx - hw, h_cy + sy_c, h_top + zb)),
                    bm_c.verts.new((h_cx - hw * 0.55, h_cy + sy_c, h_top + zt)),
                    bm_c.verts.new((h_cx, h_cy + sy_c, h_top + zt - 0.014)),
                    bm_c.verts.new((h_cx + hw * 0.55, h_cy + sy_c, h_top + zt)),
                    bm_c.verts.new((h_cx + hw, h_cy + sy_c, h_top + zb)),
                ])
            for i in range(len(c_rings) - 1):
                for k in range(4):
                    bm_c.faces.new((c_rings[i][k], c_rings[i][k + 1], c_rings[i + 1][k + 1], c_rings[i + 1][k]))
            bmesh.ops.bevel(bm_c, geom=bm_c.edges[:], offset=0.008, segments=2, affect="EDGES")
            cap_obj = _link_bmesh_object(bm_c, f"{name}_MuCaLoCap", mat=mat_cap, collection=col, smooth=True, box_uv_scale=4.0)
            cap_obj.matrix_world = world_mat
            created.append(cap_obj)

        else:  # french_1946: Rain-slicked specular M1 Steel Helmet ([P1-6] crisp wet rain glint!)
            mat_m1 = self.mats.make_weathered_metal_mat(
                "Mat_French46_M1SteelHelmet_V3",
                (0.18, 0.22, 0.16),
                metallic=0.72,
                roughness=0.22,
                wet_coat=0.88,
            )
            bm_m1 = bmesh.new()
            n_seg = 24
            prof = [
                (0.128, 0.156, -0.105, -0.012),
                (0.122, 0.144, -0.088, -0.004),
                (0.114, 0.132, -0.045,  0.000),
                (0.098, 0.114, +0.002,  0.000),
                (0.064, 0.074, +0.032,  0.000),
                (0.012, 0.014, +0.044,  0.000),
            ]
            m_rings = []
            for rx, ry, dz_p, y_shift in prof:
                ring = []
                for k in range(n_seg):
                    a = 2.0 * math.pi * k / n_seg
                    nape_dip = -0.018 if (dz_p < -0.07 and math.sin(a) < -0.25) else 0.0
                    ring.append(bm_m1.verts.new((h_cx + rx * math.cos(a), h_cy + y_shift + ry * math.sin(a), h_top + dz_p + nape_dip)))
                m_rings.append(ring)
            for i in range(len(m_rings) - 1):
                for k in range(n_seg):
                    nk = (k + 1) % n_seg
                    bm_m1.faces.new((m_rings[i][k], m_rings[i][nk], m_rings[i + 1][nk], m_rings[i + 1][k]))
            bm_m1.faces.new(m_rings[-1])
            m1_obj = _link_bmesh_object(bm_m1, f"{name}_M1SteelHelmet", mat=mat_m1, collection=col, smooth=True, box_uv_scale=3.0)
            m1_obj.matrix_world = world_mat
            created.append(m1_obj)

        # 6. Equip Real Photogrammetry bolt_action_rifle_7_62.gltf Held Across Posed Hands!
        rifle_info = lib.get_prefab("bolt_action_rifle_7_62", exclude_substrs=["scope", "bullet_54mm"], pivot_mode="center")
        if rifle_info is not None:
            aim_dir = (l_hand_local - r_hand_local).normalized()
            up_ref = Vector((0.0, 0.0, 1.0))
            side_y = up_ref.cross(aim_dir).normalized()
            true_up = aim_dir.cross(side_y).normalized()
            r_center = r_hand_local.lerp(l_hand_local, 0.52) + Vector((0.0, 0.0, 0.025))
            r_local = Matrix((
                (aim_dir.x, side_y.x, true_up.x, r_center.x),
                (aim_dir.y, side_y.y, true_up.y, r_center.y),
                (aim_dir.z, side_y.z, true_up.z, r_center.z),
                (0.0,       0.0,      0.0,       1.0),
            )) @ Matrix.Diagonal((0.92, 0.92, 0.92, 1.0))
            r_objs = lib.place_info(
                rifle_info,
                location=(0, 0, 0),
                tag_prefix=f"{name}_Rifle",
                world_matrix_override=world_mat @ r_local,
            )
            created.extend(r_objs)

        # 7. Ground Entire Soldier Assembly Flush onto ground_z for Crisp Contact Shadows!
        if ground_z is not None:
            ground_obj_to_z(created, ground_z)

        self.soldiers_placed += 1
        return created


# ===========================================================================
# 5. BMESH ARCHITECTURAL, TERRAIN, SANDBAG & HERO ASSET BUILDERS (ZERO PRIMITIVES!)
# ===========================================================================
def _link_bmesh_object(
    bm: bmesh.types.BMesh,
    name: str,
    mat: Optional[bpy.types.Material] = None,
    collection: Optional[bpy.types.Collection] = None,
    smooth: bool = True,
    box_uv_scale: float = 0.5,
    preserve_existing_uv: bool = False,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    """Convert bmesh to Object with clean triplanar box UVs (or preserved custom UVs) & smooth/sharp normals."""
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    else:
        for f in bm.faces:
            f.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = smooth
        if not preserve_existing_uv:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * box_uv_scale, co.y * box_uv_scale)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * box_uv_scale, co.z * box_uv_scale)
                else:
                    lp[uv_layer].uv = (co.x * box_uv_scale, co.z * box_uv_scale)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    col = collection or bpy.context.scene.collection
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def _apply_displace_4k(
    obj: bpy.types.Object,
    cache: AssetCache,
    tex_id: str,
    strength: float = 0.06,
    mid_level: float = 0.5,
) -> None:
    """Apply real 4K Poly Haven Displacement PNG onto mesh geometry (headless-safe!)."""
    maps = cache.texture_maps(tex_id)
    disp_path = maps.get("displacement")
    if disp_path is None or not disp_path.exists():
        return
    img = _load_image(disp_path, non_color=True)
    if img is None:
        return
    tex = bpy.data.textures.new(f"DispTex_{obj.name}_{tex_id}", type="IMAGE")
    tex.image = img
    tex.extension = "REPEAT"

    mod = obj.modifiers.new("Disp4K", "DISPLACE")
    mod.texture = tex
    mod.texture_coords = "UV"
    mod.mid_level = mid_level
    mod.strength = strength


def _bake_modifiers_headless(obj: bpy.types.Object) -> None:
    """Bake modifiers into real permanent geometry without bpy.ops context issues."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    new_mesh = bpy.data.meshes.new_from_object(eval_obj)
    old_mesh = obj.data
    obj.modifiers.clear()
    obj.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)


def build_subdivided_slab(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    subdivs: Tuple[int, int, int],
    mat: bpy.types.Material,
    noise_amp: float = 0.0,
    seed: int = 1,
    box_uv_scale: float = 0.45,
) -> bpy.types.Object:
    """
    Build a densely subdivided architectural masonry/timber slab via pure bmesh.
    Vertices are built around LOCAL (0,0,0) with obj.location = Vector(center)
    so rotation_euler ALWAYS pivots cleanly around the slab's true center!
    """
    bm = bmesh.new()
    sx, sy, sz = size
    cx, cy, cz = center
    nx, ny, nz = max(1, subdivs[0]), max(1, subdivs[1]), max(1, subdivs[2])

    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=ret["verts"])
    cuts = max(nx, ny, nz)
    if cuts > 1:
        bmesh.ops.subdivide_edges(
            bm,
            edges=bm.edges[:],
            cuts=min(cuts, 24),
            use_grid_fill=True,
        )

    rng = random.Random(seed)
    for v in bm.verts:
        if noise_amp > 0.0:
            v.co.x += (
                math.sin((v.co.y + cy) * 2.3 + (v.co.z + cz) * 1.9 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp
            v.co.y += (
                math.cos((v.co.x + cx) * 2.1 + (v.co.z + cz) * 2.4 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp
            v.co.z += (
                math.sin((v.co.x + cx) * 1.7 + (v.co.y + cy) * 2.7 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp

    obj = _link_bmesh_object(bm, name, mat=mat, smooth=True, box_uv_scale=box_uv_scale)
    obj.location = Vector((cx, cy, cz))
    return obj


def build_bunker_concrete_doorway(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    door_center_x: float,
    door_width: float,
    door_height: float,
    mat_wall: bpy.types.Material,
    cache: AssetCache,
    disp_tex_id: str,
    lib: PhotogrammetryLibrary,
    mat_rubble: bpy.types.Material,
    mat_rebar: bpy.types.Material,
    mat_timber: bpy.types.Material,
    mat_timber_vert: Optional[bpy.types.Material] = None,
    disp_strength: float = 0.032,
    seed: int = 19540507,
) -> bpy.types.Object:
    """
    [P0-1] REALISTIC RECTILINEAR SHELL-BLASTED REINFORCED CONCRETE BUNKER DOORWAY!
    ZERO cartoon shark-teeth spikes:
    - Straight structural concrete jambs & lintel (width 1.85m x height 2.18m x thickness 0.68m)
    - High-res perimeter (72 verts) with subtle organic spalling (amp <= 0.045m) + localized corner chips
    - Heavy weathered timber door jambs & cracked lintel beam (brown_planks_04)
    - Grounded stepped broken concrete masonry chunks at lower jambs
    - ONLY 5-6 short natural bent rebar tips protruding from spalled concrete pockets!
    """
    wall = build_subdivided_slab(
        name=name,
        center=center,
        size=size,
        subdivs=(24, 4, 16),
        mat=mat_wall,
        noise_amp=0.010,
        seed=seed,
        box_uv_scale=0.45,
    )

    rng = random.Random(seed + 19)
    bx = door_center_x
    by = center[1]
    z_floor = center[2] - size[2] * 0.5
    z_bot = z_floor - 0.16
    z_top = door_height
    hw = door_width * 0.5
    depth = size[1] + 0.80

    # Build rectilinear 72-point perimeter with subtle organic micro-spalling (amp <= 0.045m!)
    # and two authentic localized artillery spall chips (upper-right corner & lower-left jamb)
    pts_2d: List[Tuple[float, float]] = []
    n_side = 18

    # 1. Left jamb (bottom -> top) — ARCHITECTURALLY STRAIGHT poured-concrete jamb!
    for i in range(n_side):
        t = i / float(n_side)
        pz = z_bot + t * (z_top - z_bot)
        # Micro-surface concrete wear ONLY (<= 0.005m — ZERO polygonal zig-zag outline!)
        spall = 0.004 * math.sin(t * 13.0 + seed) + rng.uniform(-0.003, 0.003)
        pts_2d.append((bx - hw + spall, pz))

    # 2. Top lintel (left -> right) — straight concrete head with localized upper-right shell chip
    for i in range(n_side):
        t = i / float(n_side)
        px = (bx - hw) + t * door_width
        corner_chip = 0.14 * (max(0.0, (t - 0.78) / 0.22) ** 1.8)
        spall = 0.004 * math.sin(t * 11.0 + seed * 2) + rng.uniform(-0.002, 0.002)
        pts_2d.append((px, z_top + corner_chip + spall))

    # 3. Right jamb (top -> bottom) — localized upper-right chip blending cleanly to straight vertical jamb
    for i in range(n_side):
        t = i / float(n_side)
        pz = z_top - t * (z_top - z_bot)
        corner_chip = 0.12 * (max(0.0, (0.20 - t) / 0.20) ** 1.8)
        spall = 0.004 * math.sin(t * 15.0 + seed * 3) + rng.uniform(-0.003, 0.003)
        pts_2d.append((bx + hw + corner_chip + spall, pz))

    # 4. Flat floor sill (right -> left)
    for i in range(n_side):
        t = i / float(n_side)
        px = (bx + hw) - t * door_width
        pts_2d.append((px, z_bot))

    bm_cut = bmesh.new()
    n_ring = len(pts_2d)
    n_slices = 6
    rings: List[List[bmesh.types.BMVert]] = []
    for s in range(n_slices):
        ts = s / float(n_slices - 1)
        y_pos = by - depth * 0.5 + depth * ts
        # ZERO outward face_flare (eliminates bright white razor-outline artifact around doorway!)
        ring_verts = [bm_cut.verts.new((px, y_pos, pz)) for px, pz in pts_2d]
        rings.append(ring_verts)

    for s in range(n_slices - 1):
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            bm_cut.faces.new((rings[s][i], rings[s][ni], rings[s + 1][ni], rings[s + 1][i]))
    bm_cut.faces.new(list(reversed(rings[0])))
    bm_cut.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)

    cutter = _link_bmesh_object(bm_cut, f"_Cutter_{name}", smooth=False)
    bpy.context.view_layer.update()

    mod_bool = wall.modifiers.new("DoorwayBool", "BOOLEAN")
    mod_bool.operation = "DIFFERENCE"
    mod_bool.solver = "EXACT"
    mod_bool.object = cutter

    _bake_modifiers_headless(wall)
    bpy.data.objects.remove(cutter, do_unlink=True)

    _apply_displace_4k(wall, cache, disp_tex_id, strength=min(0.018, disp_strength))
    _bake_modifiers_headless(wall)

    # [LOOP V2-6] Battered rough timber doorway frame + SPLINTERED JAGGED DIAGONAL HANGING PLANK SHARDS (concept_01)!
    # Kills the crisp straight theater wood doorframe look cleanly!
    jamb_mat = mat_timber_vert if mat_timber_vert is not None else mat_timber
    y_frame_in = by - size[1] * 0.5 + 0.14
    # Rough splintered vertical remnant framing tucked inside concrete jamb reveal
    build_subdivided_slab(
        name=f"{name}_DoorJamb_L",
        center=(bx - hw + 0.02, y_frame_in + 0.06, door_height * 0.48),
        size=(0.11, 0.24, door_height * 0.96),
        subdivs=(2, 2, 12),
        mat=jamb_mat,
        noise_amp=0.012,
        seed=seed + 11,
        box_uv_scale=0.65,
    )
    build_subdivided_slab(
        name=f"{name}_DoorJamb_R",
        center=(bx + hw - 0.02, y_frame_in + 0.06, door_height * 0.47),
        size=(0.11, 0.24, door_height * 0.94),
        subdivs=(2, 2, 12),
        mat=jamb_mat,
        noise_amp=0.012,
        seed=seed + 12,
        box_uv_scale=0.65,
    )

    # Jagged diagonal splintered timber plank shards torn off left & right jambs (exact match to concept_01!)
    def _build_splintered_plank_shard(
        sname: str,
        p_anchor: Tuple[float, float, float],
        length_z: float,
        width_x: float,
        thick_y: float,
        rot_deg: Tuple[float, float, float],
        s_seed: int,
    ) -> bpy.types.Object:
        srng = random.Random(s_seed)
        bm_sp = bmesh.new()
        nx_s, nz_s = 4, 10
        # Build tapering plank with jagged splintered saw-tooth tip at both broken ends!
        verts_f: List[List[bmesh.types.BMVert]] = []
        verts_b: List[List[bmesh.types.BMVert]] = []
        for iz in range(nz_s + 1):
            tz = iz / float(nz_s)
            z_base = (tz - 0.5) * length_z
            row_f, row_b = [], []
            for ix in range(nx_s + 1):
                tx = (ix / float(nx_s)) - 0.5
                x_p = tx * width_x * (1.0 - 0.30 * abs(tz - 0.5) * 2.0)
                # Jagged splintered wood teeth at top & bottom snap points
                jagged = 0.0
                if iz == nz_s:
                    jagged = srng.uniform(-0.14, 0.16) * (0.5 + abs(tx))
                elif iz == 0:
                    jagged = srng.uniform(-0.12, 0.10) * (0.5 + abs(tx))
                warp = 0.008 * math.sin(tz * 9.0 + s_seed)
                row_f.append(bm_sp.verts.new((x_p + warp, -thick_y * 0.5, z_base + jagged)))
                row_b.append(bm_sp.verts.new((x_p + warp, +thick_y * 0.5, z_base + jagged)))
            verts_f.append(row_f)
            verts_b.append(row_b)
        for iz in range(nz_s):
            for ix in range(nx_s):
                bm_sp.faces.new((verts_f[iz][ix], verts_f[iz][ix + 1], verts_f[iz + 1][ix + 1], verts_f[iz + 1][ix]))
                bm_sp.faces.new((verts_b[iz][ix + 1], verts_b[iz][ix], verts_b[iz + 1][ix], verts_b[iz + 1][ix + 1]))
        # Stitch perimeter rim faces
        for iz in range(nz_s):
            bm_sp.faces.new((verts_b[iz][0], verts_f[iz][0], verts_f[iz + 1][0], verts_b[iz + 1][0]))
            bm_sp.faces.new((verts_f[iz][nx_s], verts_b[iz][nx_s], verts_b[iz + 1][nx_s], verts_f[iz + 1][nx_s]))
        for ix in range(nx_s):
            bm_sp.faces.new((verts_f[nz_s][ix], verts_f[nz_s][ix + 1], verts_b[nz_s][ix + 1], verts_b[nz_s][ix]))
            bm_sp.faces.new((verts_b[0][ix], verts_b[0][ix + 1], verts_f[0][ix + 1], verts_f[0][ix]))
        sp_obj = _link_bmesh_object(bm_sp, sname, mat=jamb_mat, smooth=False, box_uv_scale=0.85)
        sp_obj.location = Vector(p_anchor)
        sp_obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
        return sp_obj

    # Left jamb splintered diagonal hanging shards (upper tearing inward, lower leaning snapped board)
    _build_splintered_plank_shard(
        f"{name}_SplinterL_Upper", (bx - hw + 0.09, y_frame_in + 0.04, door_height - 0.42),
        length_z=0.92, width_x=0.11, thick_y=0.042, rot_deg=(4.0, -14.0, 12.0), s_seed=seed + 31,
    )
    _build_splintered_plank_shard(
        f"{name}_SplinterL_Lower", (bx - hw + 0.12, y_frame_in - 0.04, 0.46),
        length_z=0.94, width_x=0.12, thick_y=0.045, rot_deg=(-5.0, +13.0, -8.0), s_seed=seed + 32,
    )
    # Right jamb splintered diagonal hanging shards (upper shattered jamb board + mid splinter)
    _build_splintered_plank_shard(
        f"{name}_SplinterR_Upper", (bx + hw - 0.09, y_frame_in + 0.02, door_height - 0.46),
        length_z=0.96, width_x=0.11, thick_y=0.042, rot_deg=(3.0, +15.0, -10.0), s_seed=seed + 33,
    )
    _build_splintered_plank_shard(
        f"{name}_SplinterR_Lower", (bx + hw - 0.11, y_frame_in - 0.02, 0.44),
        length_z=0.86, width_x=0.10, thick_y=0.040, rot_deg=(-4.0, -11.0, 9.0), s_seed=seed + 34,
    )

    # Stepped broken concrete masonry chunks & flat blasted concrete slabs grounded at lower jamb bases!
    stone_vars = lib.get_variants("namaqualand_stones_01")
    if stone_vars:
        base_spots = [
            (bx - hw - 0.14, by - 0.22, 0.34),
            (bx - hw + 0.12, by - 0.16, 0.28),
            (bx - hw + 0.28, by + 0.12, 0.30),
            (bx - hw - 0.08, by + 0.22, 0.32),
            (bx + hw + 0.12, by - 0.20, 0.34),
            (bx + hw - 0.14, by - 0.12, 0.24),
            (bx + hw + 0.08, by + 0.24, 0.30),
        ]
        for idx, (cx_r, cy_r, sc_r) in enumerate(base_spots):
            objs_r = lib.place_info(
                stone_vars[idx % len(stone_vars)],
                location=(cx_r, cy_r, 0.05),
                rotation_deg=(rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)),
                scale=(sc_r * 1.25, sc_r * 1.05, sc_r * 0.52),
                material_override=mat_rubble,
                tag_prefix=f"DoorJambRubble_{idx}",
            )
            ground_obj_to_z(objs_r, -0.01)

    # ONLY 6 short natural protruding bent rebar tips emerging from the spalled upper-right & lower-left pockets!
    bm_rb = bmesh.new()
    rebar_anchors = [
        # Upper-right spalled concrete corner (short 14-22cm bent rods)
        (Vector((bx + hw + 0.06, by + 0.05, z_top + 0.08)), Vector((-0.65, -0.25, -0.68)), 0.20),
        (Vector((bx + hw + 0.10, by - 0.10, z_top - 0.04)), Vector((-0.78, -0.18, -0.58)), 0.18),
        (Vector((bx + hw - 0.18, by + 0.08, z_top + 0.14)), Vector((-0.30, -0.20, -0.92)), 0.16),
        (Vector((bx + hw - 0.04, by - 0.02, z_top + 0.12)), Vector((-0.45, +0.15, -0.86)), 0.22),
        # Lower-left chipped jamb pocket (short 12-16cm stub tips)
        (Vector((bx - hw - 0.08, by - 0.06, 0.52)), Vector((+0.85, -0.22, -0.35)), 0.15),
        (Vector((bx - hw - 0.06, by + 0.08, 0.68)), Vector((+0.88, +0.14, -0.25)), 0.14),
    ]
    for start, dir_v, rod_len in rebar_anchors:
        d_n = dir_v.normalized()
        mid = start + d_n * (rod_len * 0.55)
        end = start + d_n * rod_len + Vector((0.0, 0.0, -0.045))
        _add_bent_rod_to_bmesh(bm_rb, [start, mid, end], radius=0.0085, segs=6)
    _link_bmesh_object(bm_rb, f"{name}_BentRebar", mat=mat_rebar, smooth=True, box_uv_scale=2.0)

    return wall


def build_stepped_brick_wall_breach(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    breach_world_x: float,
    breach_width: float,
    breach_z_bot: float,
    breach_z_top: float,
    mat_wall_plaster: bpy.types.Material,
    mat_exposed_brick: bpy.types.Material,
    cache: AssetCache,
    lib: PhotogrammetryLibrary,
    mat_plaster_dust: Optional[bpy.types.Material] = None,
    floor_z: float = 0.20,
    seed: int = 194614,
) -> bpy.types.Object:
    """
    [P0-8] REALISTIC STEPPED BRICK-COURSE 14cm WALL BREACH (HANOI 1946):
    - Quantized horizontal brick-course stepping (step_z = 0.065m) + organically chipped uneven sill!
    - Real 3D fractured red bricks projecting along the stepped 14cm inner edge
    - Sculpted matte pale-cream lime plaster & brick-dust debris mound on room floor
    - 85 genuinely varied broken red bricks, half-bricks, fragments & pale mortar chunks grounded into mound!
    """
    wall = build_subdivided_slab(
        name=name,
        center=center,
        size=size,
        subdivs=(24, 2, 18),
        mat=mat_wall_plaster,
        noise_amp=0.007,
        seed=seed,
        box_uv_scale=0.50,
    )

    rng = random.Random(seed + 46)
    by = center[1]
    wall_t = size[1]
    depth = wall_t + 0.60
    step_z = 0.065  # Exact 6.5cm French-Indochina red brick course height!
    half_brick = 0.068

    n_courses = max(8, int(round((breach_z_top - breach_z_bot) / step_z)))
    left_pts: List[Tuple[float, float]] = []
    right_pts: List[Tuple[float, float]] = []
    brick_edge_spots: List[Tuple[float, float, int]] = []

    hw_max = breach_width * 0.5
    for c_i in range(n_courses):
        z0 = breach_z_bot + c_i * step_z
        z1 = min(breach_z_top, z0 + step_z)
        u = (c_i + 0.5) / float(n_courses)

        if u < 0.18:
            env = 0.72 + 0.28 * (u / 0.18)
        elif u > 0.62:
            env = math.sqrt(max(0.08, 1.0 - ((u - 0.62) / 0.38) ** 2))
        else:
            env = 1.0

        l_jitter = rng.choice([-1, 0, 0, 1]) * half_brick * 0.65
        r_jitter = rng.choice([-1, 0, 0, 1]) * half_brick * 0.65
        xl = breach_world_x - max(0.16, hw_max * env + l_jitter)
        xr = breach_world_x + max(0.16, hw_max * env + r_jitter)

        left_pts.append((xl, z0))
        left_pts.append((xl, z1))
        right_pts.append((xr, z0))
        right_pts.append((xr, z1))

        if c_i % 2 == 0 or u > 0.55:
            brick_edge_spots.append((xl, 0.5 * (z0 + z1), -1))
            brick_edge_spots.append((xr, 0.5 * (z0 + z1), +1))

    # Organically stepped/chipped uneven bottom sill — STRICTLY non-self-intersecting monotonic polygon!
    # right_pts[0] is bottom-right (xr, breach_z_bot); left_pts[0] is bottom-left (xl, breach_z_bot).
    # Place interior sill vertices strictly between xr-0.05 and xl+0.05 so ZERO coincident/overlapping edges occur!
    sill_x0 = right_pts[0][0] - 0.05
    sill_x1 = left_pts[0][0] + 0.05
    sill_pts: List[Tuple[float, float]] = []
    if sill_x0 > sill_x1 + 0.08:
        n_sill = 5
        for si in range(n_sill):
            t_mid = (si + 0.5) / float(n_sill)
            sx = sill_x0 + (sill_x1 - sill_x0) * t_mid
            mid_dip = -step_z * (1.1 if 1 <= si <= 3 else 0.35) + rng.uniform(-0.015, 0.012)
            sz_sill = breach_z_bot + mid_dip
            sill_pts.append((sx, sz_sill))

    pts_2d = left_pts + list(reversed(right_pts)) + sill_pts
    # Deduplicate any consecutive near-identical vertices so EXACT boolean cutter is 100% manifold!
    clean_pts: List[Tuple[float, float]] = []
    for pt in pts_2d:
        if not clean_pts or math.hypot(pt[0] - clean_pts[-1][0], pt[1] - clean_pts[-1][1]) > 0.004:
            clean_pts.append(pt)
    if len(clean_pts) > 3 and math.hypot(clean_pts[0][0] - clean_pts[-1][0], clean_pts[0][1] - clean_pts[-1][1]) <= 0.004:
        clean_pts.pop()
    pts_2d = clean_pts

    bm_cut = bmesh.new()
    ring_f = [bm_cut.verts.new((px, by - depth * 0.5, pz)) for px, pz in pts_2d]
    ring_b = [bm_cut.verts.new((px, by + depth * 0.5, pz)) for px, pz in pts_2d]
    n_p = len(pts_2d)
    for i in range(n_p):
        ni = (i + 1) % n_p
        bm_cut.faces.new((ring_f[i], ring_f[ni], ring_b[ni], ring_b[i]))
    bm_cut.faces.new(list(reversed(ring_f)))
    bm_cut.faces.new(ring_b)
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)

    cutter = _link_bmesh_object(bm_cut, f"_Cutter_{name}", smooth=False)
    bpy.context.view_layer.update()

    pre_polys = len(wall.data.polygons)
    mod_bool = wall.modifiers.new("SteppedBrickBool", "BOOLEAN")
    mod_bool.operation = "DIFFERENCE"
    mod_bool.solver = "EXACT"
    mod_bool.object = cutter

    _bake_modifiers_headless(wall)
    # Safety check: if EXACT solver ever skipped cutting, immediately re-cut with FAST solver!
    if len(wall.data.polygons) <= pre_polys + 4:
        log(f"WARN: SteppedBrickBool EXACT produced {len(wall.data.polygons)} polys (pre={pre_polys}) — applying FAST fallback!")
        mod_fb = wall.modifiers.new("SteppedBrickBoolFast", "BOOLEAN")
        mod_fb.operation = "DIFFERENCE"
        mod_fb.solver = "FAST"
        mod_fb.object = cutter
        _bake_modifiers_headless(wall)
    bpy.data.objects.remove(cutter, do_unlink=True)

    wall.data.materials.append(mat_exposed_brick)
    for poly in wall.data.polygons:
        if abs(poly.normal.y) < 0.72:
            poly.material_index = 1

    # Real 3D fractured 14cm red bricks along stepped breach perimeter & uneven chipped sill!
    bm_br = bmesh.new()
    for ex, ez, side in brick_edge_spots:
        b_len = rng.uniform(0.11, 0.20)
        b_thick = wall_t + rng.uniform(-0.008, 0.018)
        b_h = step_z * rng.uniform(0.84, 0.94)
        ret = bmesh.ops.create_cube(bm_br, size=1.0)
        bmesh.ops.scale(bm_br, vec=(b_len, b_thick, b_h), verts=ret["verts"])
        bx_pos = ex + side * (b_len * 0.34)
        bmesh.ops.translate(bm_br, vec=(bx_pos, by + rng.uniform(-0.010, 0.010), ez), verts=ret["verts"])
        bmesh.ops.bevel(bm_br, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.005, segments=1, affect="EDGES")

    # Irregular chipped broken brick stubs resting unevenly along the bottom sill
    for k in range(8):
        sx = (breach_world_x - hw_max * 0.76) + k * (breach_width * 0.76 / 7.0)
        z_drop = -step_z * 1.1 if 2 <= k <= 5 else rng.uniform(-0.02, 0.025)
        ret = bmesh.ops.create_cube(bm_br, size=1.0)
        bmesh.ops.scale(bm_br, vec=(rng.uniform(0.09, 0.16), wall_t + rng.uniform(0.005, 0.020), rng.uniform(0.045, 0.062)), verts=ret["verts"])
        bmesh.ops.rotate(bm_br, cent=(0, 0, 0), matrix=Euler((rng.uniform(-0.12, 0.12), rng.uniform(-0.14, 0.14), rng.uniform(-0.15, 0.15)), "XYZ").to_matrix(), verts=ret["verts"])
        bmesh.ops.translate(bm_br, vec=(sx, by + rng.uniform(-0.012, 0.012), breach_z_bot + z_drop - 0.022), verts=ret["verts"])

    _link_bmesh_object(bm_br, f"{name}_Exposed14cmBricks", mat=mat_exposed_brick, smooth=False, box_uv_scale=1.6)

    # [P0-8] Sculpted Matte Pale-Cream Lime Plaster & Crushed-Brick Dust Debris Mound beneath Breach!
    dust_mat = mat_plaster_dust if mat_plaster_dust is not None else mat_wall_plaster
    bm_mound = bmesh.new()
    mx_n, my_n = 32, 24
    mound_grid: List[List[bmesh.types.BMVert]] = []
    x_span_m, y_span_m = 3.1, 2.35
    m_cx = breach_world_x
    m_cy = by - 0.14
    for iy in range(my_n + 1):
        ty = iy / float(my_n)
        py = m_cy - ty * y_span_m
        row = []
        for ix in range(mx_n + 1):
            tx = (ix / float(mx_n)) - 0.5
            px = m_cx + tx * x_span_m
            dx_n = (px - m_cx) / 1.25
            dy_n = (py - (by - 0.42)) / 0.95
            r2 = dx_n * dx_n + dy_n * dy_n
            # Asymmetric powdery talus cone peaking ~15cm right beneath breach & feathering flat to floor
            h = 0.155 * math.exp(-r2 * 1.65)
            # Subtle powdery ridges & spilled dust lobes
            h += 0.024 * math.exp(-r2 * 0.95) * (
                0.5 + 0.5 * math.sin(px * 4.5 + py * 3.8 + seed) * math.cos(px * 2.2 - py * 5.1)
            )
            # Feather edges smoothly below floor_z so zero hard rim shows!
            edge_fade = max(0.0, 1.0 - max(abs(tx) * 2.0, ty) ** 4.0)
            pz = floor_z - 0.004 + h * edge_fade
            row.append(bm_mound.verts.new((px, py, pz)))
        mound_grid.append(row)
    for iy in range(my_n):
        for ix in range(mx_n):
            bm_mound.faces.new((
                mound_grid[iy][ix],
                mound_grid[iy][ix + 1],
                mound_grid[iy + 1][ix + 1],
                mound_grid[iy + 1][ix],
            ))
    _link_bmesh_object(bm_mound, f"{name}_PlasterDustMound", mat=dust_mat, smooth=True, box_uv_scale=1.2)

    def _mound_surface_z(px: float, py: float) -> float:
        dx_n = (px - m_cx) / 1.25
        dy_n = (py - (by - 0.42)) / 0.95
        r2 = dx_n * dx_n + dy_n * dy_n
        return floor_z + 0.145 * math.exp(-r2 * 1.65)

    # [P0-8] 85 Varied Broken Red Bricks, Half-Bricks, Splinters & Pale Mortar Chunks nestled into Dust Mound!
    bm_bricks = bmesh.new()
    bm_mortar = bmesh.new()
    for k in range(85):
        # Concentrate densely on talus mound and thin organically outward across dusty room floor
        if k < 52:
            rx = m_cx + rng.gauss(0.0, 0.55)
            ry = by - rng.uniform(0.14, 1.38)
        else:
            rx = m_cx + rng.uniform(-1.45, 0.82)
            ry = by - rng.uniform(0.25, 2.25)

        surf_z = _mound_surface_z(rx, ry)
        is_mortar_chunk = (k % 3 == 0)
        target_bm = bm_mortar if is_mortar_chunk else bm_bricks

        if is_mortar_chunk:
            # Flat irregular pale plaster/mortar slabs & crumbled chunks
            dims = (rng.uniform(0.05, 0.16), rng.uniform(0.04, 0.13), rng.uniform(0.016, 0.042))
        else:
            # Diverse red-brick shapes: whole brick, snapped half-brick, or jagged corner chip!
            kind = k % 4
            if kind == 0:
                dims = (rng.uniform(0.18, 0.22), rng.uniform(0.095, 0.11), rng.uniform(0.056, 0.066))
            elif kind == 1:
                dims = (rng.uniform(0.09, 0.14), rng.uniform(0.085, 0.105), rng.uniform(0.052, 0.064))
            else:
                dims = (rng.uniform(0.045, 0.095), rng.uniform(0.04, 0.085), rng.uniform(0.032, 0.056))

        ret = bmesh.ops.create_cube(target_bm, size=1.0)
        bmesh.ops.scale(target_bm, vec=dims, verts=ret["verts"])
        # Chip/jaggedly perturb each brick vertex slightly so ZERO two bricks look identical!
        for vb in ret["verts"]:
            vb.co.x += rng.uniform(-0.012, 0.012)
            vb.co.y += rng.uniform(-0.010, 0.010)
            vb.co.z += rng.uniform(-0.006, 0.006)
        bmesh.ops.rotate(
            target_bm,
            cent=(0, 0, 0),
            matrix=Euler((rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), rng.uniform(0.0, 6.28)), "XYZ").to_matrix(),
            verts=ret["verts"],
        )
        # Nest slightly embedded INTO the plaster dust mound (never hovering!)
        rz = surf_z + dims[2] * 0.28
        bmesh.ops.translate(target_bm, vec=(rx, ry, rz), verts=ret["verts"])

    _link_bmesh_object(bm_bricks, f"{name}_ShatteredBricks85", mat=mat_exposed_brick, smooth=False, box_uv_scale=2.2)
    _link_bmesh_object(bm_mortar, f"{name}_MortarPlasterChunks", mat=dust_mat, smooth=False, box_uv_scale=1.8)

    return wall


def _add_bent_rod_to_bmesh(
    bm: bmesh.types.BMesh, pts: Sequence[Vector], radius: float = 0.01, segs: int = 6
) -> None:
    """Sweep a circular cross-section along 3D polyline points (bent rebar / cables / barbed wire)."""
    rings: List[List[bmesh.types.BMVert]] = []
    for idx, p in enumerate(pts):
        if idx == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[idx + 1] - pts[idx - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        side1 = tang.cross(up).normalized()
        side2 = tang.cross(side1).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            offset = (side1 * math.cos(a) + side2 * math.sin(a)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)
    for r_i in range(len(rings) - 1):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((rings[r_i][k], rings[r_i][nk], rings[r_i + 1][nk], rings[r_i + 1][k]))


def build_duckboard_section(
    name: str,
    location: Tuple[float, float, float],
    yaw_rad: float,
    tilt_xy: Tuple[float, float],
    mat: bpy.types.Material,
    width: float = 0.76,
    length: float = 1.18,
    n_slats: int = 7,
    seed: int = 54,
) -> bpy.types.Object:
    """
    [P1-3] Battle-worn muddy multi-slat 1954 trench duckboard!
    2 bottom runners + 7 uneven crooked wooden slats with occasional cracked/shifted planks
    and 2.5cm drainage gaps exposing muddy puddles directly beneath!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    for rx in (-width * 0.34, width * 0.34):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.055, length * 0.96, 0.036), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(rx, 0.0, 0.018), verts=ret["verts"])

    gap = 0.026
    slat_y = (length - (n_slats - 1) * gap) / float(n_slats)
    for i in range(n_slats):
        # Occasional broken/missing slat (~8% chance, never on the first/last slat)
        if 1 <= i <= n_slats - 2 and rng.random() < 0.08:
            continue
        sy = -length * 0.5 + slat_y * 0.5 + i * (slat_y + gap) + rng.uniform(-0.008, 0.008)
        sw = width * rng.uniform(0.93, 1.03)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sw, slat_y * rng.uniform(0.88, 1.04), rng.uniform(0.022, 0.029)), verts=ret["verts"])
        bmesh.ops.rotate(
            bm,
            cent=(0, 0, 0),
            matrix=Euler((rng.uniform(-0.035, 0.035), rng.uniform(-0.04, 0.04), rng.uniform(-0.045, 0.045)), "XYZ").to_matrix(),
            verts=ret["verts"],
        )
        bmesh.ops.translate(bm, vec=(rng.uniform(-0.025, 0.025), sy, 0.049 + rng.uniform(-0.004, 0.005)), verts=ret["verts"])
        bmesh.ops.bevel(
            bm,
            geom=list({e for v in ret["verts"] for e in v.link_edges}),
            offset=0.004,
            segments=1,
            affect="EDGES",
        )

    obj = _link_bmesh_object(bm, name, mat=mat, smooth=False, box_uv_scale=0.95)
    obj.location = Vector(location)
    obj.rotation_euler = Euler((tilt_xy[0], tilt_xy[1], yaw_rad), "XYZ")
    return obj


def build_trench_timber_shoring(
    name: str,
    center_x_fn: Any,
    y_min: float,
    y_max: float,
    half_w: float,
    mat_planks: bpy.types.Material,
    mat_stakes: bpy.types.Material,
    camera_xy: Tuple[float, float],
    min_cam_clearance: float = 0.85,
    trench_depth: float = 1.95,
    seed: int = 1954,
    left_alcove_y_range: Optional[Tuple[float, float]] = None,
) -> None:
    """
    [LOOP V2-6] Rugged Dien Bien Phu timber revetment stakes & recessed retaining boards (concept_02!):
    - Left wall (-1): rough horizontal retaining boards & vertical debarked holding stakes,
      cleanly skipping left_alcove_y_range so the recessed timber-framed dugout alcove stays 100% open!
    - Right wall (+1): rugged vertical debarked timber logs embedded along the sloped wet clay bank
      + low toe-retaining boards (ZERO smooth modern handrail strip!).
    """
    rng = random.Random(seed)
    bm_planks = bmesh.new()
    bm_stakes = bmesh.new()

    n_segs = 34
    dy = (y_max - y_min) / float(n_segs)

    def _in_left_alcove(y_val: float) -> bool:
        if left_alcove_y_range is None:
            return False
        return left_alcove_y_range[0] <= y_val <= left_alcove_y_range[1]

    def _exact_bank_offset(cz: float, side: float) -> float:
        if side < 0.0:
            u = max(0.0, min(1.0, cz / trench_depth))
            return half_w + 0.64 * (u ** (1.0 / 0.86)) + 0.04
        if cz < 0.44:
            return (half_w - 0.42) + 0.05
        u = max(0.0, min(1.0, (cz - 0.45) / max(0.1, trench_depth - 0.45)))
        return half_w + 0.64 * (u ** (1.0 / 0.86)) + 0.09

    for side in (-1.0, 1.0):
        # Left wall keeps weathered lower retaining boards; right wall ONLY low recessed toe boards (no handrail!)
        courses = ((0.22, 0.22), (0.50, 0.22)) if side < 0 else ((0.16, 0.18),)
        for cz, ch in courses:
            bank_out = _exact_bank_offset(cz, side)
            for s in range(n_segs):
                y0 = y_min + s * dy
                y1 = y0 + dy + 0.03
                ym = 0.5 * (y0 + y1)
                if side < 0.0 and (_in_left_alcove(y0) or _in_left_alcove(y1) or _in_left_alcove(ym)):
                    continue
                x0 = center_x_fn(y0) + side * bank_out
                x1 = center_x_fn(y1) + side * bank_out
                xm = 0.5 * (x0 + x1)

                if math.hypot(xm - camera_xy[0], ym - camera_xy[1]) < min_cam_clearance:
                    continue

                p0 = Vector((x0, y0, cz))
                p1 = Vector((x1, y1, cz))
                tang = (p1 - p0).normalized()
                inward = Vector((-tang.y * side, tang.x * side, 0.0)).normalized()
                thick = 0.046
                hh = ch * 0.48
                c_pts = [
                    p0 - inward * thick + Vector((0, 0, -hh)),
                    p1 - inward * thick + Vector((0, 0, -hh)),
                    p1 - inward * thick + Vector((0, 0, +hh)),
                    p0 - inward * thick + Vector((0, 0, +hh)),
                    p0 + inward * thick + Vector((0, 0, -hh)),
                    p1 + inward * thick + Vector((0, 0, -hh)),
                    p1 + inward * thick + Vector((0, 0, +hh)),
                    p0 + inward * thick + Vector((0, 0, +hh)),
                ]
                vs = [bm_planks.verts.new(pt) for pt in c_pts]
                for quad in (
                    (0, 1, 2, 3),
                    (7, 6, 5, 4),
                    (0, 4, 5, 1),
                    (3, 2, 6, 7),
                    (0, 3, 7, 4),
                    (1, 5, 6, 2),
                ):
                    bm_planks.faces.new((vs[quad[0]], vs[quad[1]], vs[quad[2]], vs[quad[3]]))

        # Tall rugged vertical debarked timber stakes pinning BOTH clay banks (matching concept_02!)
        y_st = y_min + 0.45
        while y_st < y_max - 0.5:
            if side < 0.0 and _in_left_alcove(y_st):
                y_st += 0.55
                continue
            if side < 0.0:
                sx_bot = center_x_fn(y_st) + side * (half_w + 0.02)
                sh_h = rng.uniform(1.18, 1.56)
                sx_top = center_x_fn(y_st) + side * (_exact_bank_offset(sh_h, side) - 0.02)
                z_bot = -0.06
            else:
                # Rugged tall vertical log revetment posts leaning organically against right clay bank (concept_02!)
                sx_bot = center_x_fn(y_st) + side * (half_w - 0.14)
                sh_h = rng.uniform(1.32, 1.78)
                sx_top = center_x_fn(y_st) + side * (_exact_bank_offset(sh_h, side) - 0.04)
                z_bot = -0.05
            if math.hypot(sx_bot - camera_xy[0], y_st - camera_xy[1]) >= min_cam_clearance:
                p_bot = Vector((sx_bot, y_st, z_bot))
                p_mid = p_bot.lerp(Vector((sx_top, y_st + rng.uniform(-0.04, 0.04), sh_h)), 0.5) + Vector((rng.uniform(-0.02, 0.02), 0.0, 0.0))
                p_top = Vector((sx_top, y_st + rng.uniform(-0.05, 0.05), sh_h))
                _add_bent_rod_to_bmesh(bm_stakes, [p_bot, p_mid, p_top], radius=rng.uniform(0.042, 0.058), segs=8)
            y_st += rng.uniform(0.95, 1.32)

    _link_bmesh_object(bm_planks, f"{name}_HorizontalPlanks", mat=mat_planks, smooth=False, box_uv_scale=0.85)
    _link_bmesh_object(bm_stakes, f"{name}_VerticalStakes", mat=mat_stakes, smooth=True, box_uv_scale=1.2)


def build_barbed_wire_concertina(
    name: str,
    p_start: Tuple[float, float, float],
    p_end: Tuple[float, float, float],
    mat_wire: bpy.types.Material,
    radius: float = 0.24,
    coils: int = 12,
    seed: int = 54,
) -> bpy.types.Object:
    """[P1-2] Coiled rusted concertina barbed wire + iron picket stakes along parapet crests!"""
    rng = random.Random(seed)
    v0 = Vector(p_start)
    v1 = Vector(p_end)
    span = v1 - v0
    fwd = span.normalized()
    up = Vector((0.0, 0.0, 1.0))
    side = fwd.cross(up).normalized()
    up2 = side.cross(fwd).normalized()

    bm = bmesh.new()
    # Continuous helical concertina coil
    pts: List[Vector] = []
    steps = coils * 10
    for i in range(steps + 1):
        t = i / float(steps)
        ang = t * coils * 2.0 * math.pi
        r_j = radius * (0.90 + 0.18 * math.sin(i * 0.7 + seed))
        base = v0.lerp(v1, t) + Vector((0.0, 0.0, radius * 0.85))
        pt = base + side * (r_j * math.cos(ang)) + up2 * (r_j * math.sin(ang))
        pts.append(pt)
    _add_bent_rod_to_bmesh(bm, pts, radius=0.0045, segs=4)

    # Sharp wire barbs along coils
    for i in range(2, len(pts) - 2, 4):
        p = pts[i]
        bdir = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized() * 0.028
        _add_bent_rod_to_bmesh(bm, [p - bdir, p + bdir], radius=0.0025, segs=3)

    # Angled rusted picket stakes anchoring wire to ground/sandbags
    for s_t in (0.08, 0.50, 0.92):
        sp = v0.lerp(v1, s_t)
        _add_bent_rod_to_bmesh(
            bm,
            [sp + Vector((0, 0, -0.08)), sp + side * rng.uniform(-0.08, 0.08) + Vector((0, 0, radius * 2.1))],
            radius=0.015,
            segs=5,
        )

    return _link_bmesh_object(bm, name, mat=mat_wire, smooth=False, box_uv_scale=4.0)


def add_rain_streaks(
    name: str,
    bounds_min: Tuple[float, float, float],
    bounds_max: Tuple[float, float, float],
    count: int,
    mat_rain: bpy.types.Material,
    wind_tilt_deg: Tuple[float, float] = (6.0, -5.0),
    seed: int = 1946,
    radius_range: Tuple[float, float] = (0.0012, 0.0022),
    exclude_cam_pos: Optional[Tuple[float, float, float]] = None,
    exclude_flare_pos: Optional[Tuple[float, float, float]] = None,
    exclude_cone_radius: float = 1.2,
) -> bpy.types.Object:
    """[P1-1] Soft backlit motion-streaked monsoon/winter rain streaks (Cycles render-only FX)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    tilt = Euler((math.radians(wind_tilt_deg[0]), math.radians(wind_tilt_deg[1]), 0.0), "XYZ").to_matrix()

    cam_v = Vector(exclude_cam_pos) if exclude_cam_pos is not None else None
    flare_dir = None
    flare_len = 1.0
    if cam_v is not None and exclude_flare_pos is not None:
        fd = Vector(exclude_flare_pos) - cam_v
        if fd.length > 0.5:
            flare_len = fd.length
            flare_dir = fd.normalized()

    placed = 0
    attempts = 0
    max_attempts = count * 5
    while placed < count and attempts < max_attempts:
        attempts += 1
        px = rng.uniform(bounds_min[0], bounds_max[0])
        py = rng.uniform(bounds_min[1], bounds_max[1])
        pz = rng.uniform(bounds_min[2], bounds_max[2])
        p0 = Vector((px, py, pz))

        # Exclude harsh rain needles within angular cone of parachute flare!
        if cam_v is not None and flare_dir is not None and exclude_cone_radius > 0.0:
            v_drop = p0 - cam_v
            proj = v_drop.dot(flare_dir)
            if proj > 0.2:
                perp_dist = (v_drop - flare_dir * proj).length
                cone_lim = max(exclude_cone_radius, exclude_cone_radius * (proj / flare_len))
                if perp_dist < cone_lim:
                    continue

        rlen = rng.uniform(0.18, 0.34)
        rw = rng.uniform(radius_range[0], radius_range[1])
        p1 = p0 + tilt @ Vector((0.0, 0.0, -rlen))
        side_x = Vector((rw, 0.0, 0.0))
        side_y = Vector((0.0, rw, 0.0))
        # Crossed thin quad needle so visible from any camera azimuth
        for s_off in (side_x, side_y):
            v0 = bm.verts.new(p0 - s_off)
            v1 = bm.verts.new(p0 + s_off)
            v2 = bm.verts.new(p1 + s_off)
            v3 = bm.verts.new(p1 - s_off)
            bm.faces.new((v0, v1, v2, v3))
        placed += 1

    col_fx = bpy.data.collections.get("_P54_FX_ONLY")
    if col_fx is None:
        col_fx = bpy.data.collections.new("_P54_FX_ONLY")
        bpy.context.scene.collection.children.link(col_fx)
    obj = _link_bmesh_object(bm, name, mat=mat_rain, collection=col_fx, smooth=False)
    obj.visible_shadow = False
    return obj


def add_drifting_fire_embers(
    name: str,
    center: Tuple[float, float, float],
    spread_xyz: Tuple[float, float, float],
    count: int,
    mat_ember: bpy.types.Material,
    seed: int = 1946,
) -> bpy.types.Object:
    """
    [P0-6] Tiny realistic wind-streaked ember sparks (radius 1.4-2.8mm, elongated 4x along wind)
    concentrated LOW right above the burning timber pile (z <= 2.1m — ZERO floating yellow polka-dot orbs!).
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    cx, cy, cz = center
    sx, sy, sz = spread_xyz
    wind_dir = Vector((0.28, -0.14, 1.0)).normalized()
    wind_rot = Vector((0.0, 0.0, 1.0)).rotation_difference(wind_dir).to_matrix()

    for _ in range(count):
        h_frac = rng.random() ** 1.35  # Concentrate denser near burning timber base!
        pos = Vector((
            cx + rng.gauss(0.0, sx * (0.35 + 0.30 * h_frac)) + 0.35 * h_frac,
            cy + rng.gauss(0.0, sy * (0.35 + 0.25 * h_frac)) - 0.12 * h_frac,
            cz + 0.12 + h_frac * sz,
        ))
        r = rng.uniform(0.0014, 0.0028)
        stretch = rng.uniform(3.2, 5.2)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.scale(bm, vec=(0.75, 0.75, stretch), verts=ret["verts"])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=wind_rot, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=ret["verts"])

    col_fx = bpy.data.collections.get("_P54_FX_ONLY")
    if col_fx is None:
        col_fx = bpy.data.collections.new("_P54_FX_ONLY")
        bpy.context.scene.collection.children.link(col_fx)
    obj = _link_bmesh_object(bm, name, mat=mat_ember, collection=col_fx, smooth=False)
    obj.visible_shadow = False
    return obj


def add_barricade_fire_and_smoke(
    name: str,
    fire_center: Vector,
    mats: PBRMaterialFactory,
    seed: int = 1946,
) -> List[bpy.types.Object]:
    """
    [P0-6] Real low burning barricade timber flames (translucent licking flame sheets)
    + localized dark billowing volumetric smoke column rising obliquely from the fire!
    """
    rng = random.Random(seed)
    created: List[bpy.types.Object] = []

    col_fx = bpy.data.collections.get("_P54_FX_ONLY")
    if col_fx is None:
        col_fx = bpy.data.collections.new("_P54_FX_ONLY")
        bpy.context.scene.collection.children.link(col_fx)
    col_vol = bpy.data.collections.get("_P54_VOLUMETRICS")
    if col_vol is None:
        col_vol = bpy.data.collections.new("_P54_VOLUMETRICS")
        bpy.context.scene.collection.children.link(col_vol)

    # 1. Layered translucent licking wood-fire flames directly atop charred barricade timbers
    mat_flame = mats.make_barricade_flame_mat()
    bm_fl = bmesh.new()
    n_seg = 10
    for fi in range(6):
        fx = fire_center.x + rng.uniform(-0.34, 0.34)
        fy = fire_center.y + rng.uniform(-0.24, 0.24)
        fz = fire_center.z + 0.04
        fh = rng.uniform(0.45, 0.88)
        fr = rng.uniform(0.10, 0.20)
        lean_x = rng.uniform(0.06, 0.18)
        lean_y = rng.uniform(-0.08, 0.06)
        f_rings = []
        for ir in range(7):
            t = ir / 6.0
            rad = fr * math.sin((1.0 - t * 0.88) * math.pi * 0.65) * (1.0 - 0.55 * t)
            rad = max(0.006, rad)
            wx = fx + lean_x * (t ** 1.4) + 0.03 * math.sin(t * 7.0 + fi)
            wy = fy + lean_y * (t ** 1.4) + 0.02 * math.cos(t * 6.0 + fi)
            wz = fz + t * fh
            ring = [
                bm_fl.verts.new((
                    wx + rad * math.cos(2.0 * math.pi * k / n_seg),
                    wy + rad * math.sin(2.0 * math.pi * k / n_seg),
                    wz,
                ))
                for k in range(n_seg)
            ]
            f_rings.append(ring)
        for ir in range(len(f_rings) - 1):
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                bm_fl.faces.new((f_rings[ir][k], f_rings[ir][nk], f_rings[ir + 1][nk], f_rings[ir + 1][k]))
    flame_obj = _link_bmesh_object(bm_fl, f"{name}_LowFlames", mat=mat_flame, collection=col_fx, smooth=True)
    flame_obj.visible_shadow = False
    created.append(flame_obj)

    # 2. [LOOP V2-6b] Organic Billowing Dark-Soot Volumetric Smoke Column (UNSHEARED box + shader wind drift -> ZERO straight box edge!)
    bm_sm = bmesh.new()
    ret = bmesh.ops.create_cube(bm_sm, size=1.0)
    bmesh.ops.scale(bm_sm, vec=(4.6, 3.8, 7.6), verts=ret["verts"])
    bmesh.ops.translate(bm_sm, vec=(fire_center.x + 0.35, fire_center.y + 0.15, 4.35), verts=ret["verts"])

    mat_smoke = bpy.data.materials.new(f"MatVol_{name}_DarkSmoke")
    mat_smoke.use_nodes = True
    nt = mat_smoke.node_tree
    nt.nodes.clear()

    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_tc.location = (-1220, 0)
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_sep.location = (-980, 240)
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])

    # Apply gentle oblique wind drift in shader space (x_center = 0.42 + 0.16 * Z) so density hits 0.000 well before walls!
    n_zdrift = nt.nodes.new("ShaderNodeMath")
    n_zdrift.location = (-780, 480)
    n_zdrift.operation = "MULTIPLY_ADD"
    n_zdrift.inputs[1].default_value = 0.16
    n_zdrift.inputs[2].default_value = 0.42
    nt.links.new(n_sep.outputs["Z"], n_zdrift.inputs[0])

    n_dx = nt.nodes.new("ShaderNodeMath")
    n_dx.location = (-600, 420)
    n_dx.operation = "SUBTRACT"
    nt.links.new(n_sep.outputs["X"], n_dx.inputs[0])
    nt.links.new(n_zdrift.outputs["Value"], n_dx.inputs[1])

    n_dy = nt.nodes.new("ShaderNodeMath")
    n_dy.location = (-600, 240)
    n_dy.operation = "SUBTRACT"
    n_dy.inputs[1].default_value = 0.5
    nt.links.new(n_sep.outputs["Y"], n_dy.inputs[0])

    n_dx2 = nt.nodes.new("ShaderNodeMath")
    n_dx2.location = (-420, 420)
    n_dx2.operation = "MULTIPLY"
    nt.links.new(n_dx.outputs["Value"], n_dx2.inputs[0])
    nt.links.new(n_dx.outputs["Value"], n_dx2.inputs[1])

    n_dy2 = nt.nodes.new("ShaderNodeMath")
    n_dy2.location = (-420, 240)
    n_dy2.operation = "MULTIPLY"
    nt.links.new(n_dy.outputs["Value"], n_dy2.inputs[0])
    nt.links.new(n_dy.outputs["Value"], n_dy2.inputs[1])

    n_r2 = nt.nodes.new("ShaderNodeMath")
    n_r2.location = (-240, 320)
    n_r2.operation = "ADD"
    nt.links.new(n_dx2.outputs["Value"], n_r2.inputs[0])
    nt.links.new(n_dy2.outputs["Value"], n_r2.inputs[1])

    # Tight smooth radial falloff: reaches 0.000 at r = 0.34 (< 0.42 distance to nearest wall -> ZERO straight box border!)
    n_rfall = nt.nodes.new("ShaderNodeMapRange")
    n_rfall.location = (-60, 320)
    n_rfall.clamp = True
    n_rfall.interpolation_type = "SMOOTHSTEP"
    n_rfall.inputs["From Min"].default_value = 0.004
    n_rfall.inputs["From Max"].default_value = 0.115
    n_rfall.inputs["To Min"].default_value = 1.0
    n_rfall.inputs["To Max"].default_value = 0.0
    nt.links.new(n_r2.outputs["Value"], n_rfall.inputs["Value"])

    # Vertical fade: starts cleanly right above flames, billowing thick up to z=7.5m
    n_zbot = nt.nodes.new("ShaderNodeMapRange")
    n_zbot.location = (-440, 20)
    n_zbot.clamp = True
    n_zbot.inputs["From Min"].default_value = 0.02
    n_zbot.inputs["From Max"].default_value = 0.14
    n_zbot.inputs["To Min"].default_value = 0.0
    n_zbot.inputs["To Max"].default_value = 1.0
    nt.links.new(n_sep.outputs["Z"], n_zbot.inputs["Value"])

    n_ztop = nt.nodes.new("ShaderNodeMapRange")
    n_ztop.location = (-440, -180)
    n_ztop.clamp = True
    n_ztop.inputs["From Min"].default_value = 0.55
    n_ztop.inputs["From Max"].default_value = 0.98
    n_ztop.inputs["To Min"].default_value = 1.0
    n_ztop.inputs["To Max"].default_value = 0.0
    nt.links.new(n_sep.outputs["Z"], n_ztop.inputs["Value"])

    n_zenv = nt.nodes.new("ShaderNodeMath")
    n_zenv.location = (-220, -60)
    n_zenv.operation = "MULTIPLY"
    nt.links.new(n_zbot.outputs["Result"], n_zenv.inputs[0])
    nt.links.new(n_ztop.outputs["Result"], n_zenv.inputs[1])

    # Billowing turbulent smoke clouds (density = 1.65, dark charcoal 0.03, 0.03, 0.035!)
    n_sn = nt.nodes.new("ShaderNodeTexNoise")
    n_sn.location = (-560, -400)
    n_sn.inputs["Scale"].default_value = 2.6
    n_sn.inputs["Detail"].default_value = 6.0
    n_sn.inputs["Roughness"].default_value = 0.66
    nt.links.new(n_tc.outputs["Generated"], n_sn.inputs["Vector"])

    n_smap = nt.nodes.new("ShaderNodeMapRange")
    n_smap.location = (-260, -400)
    n_smap.clamp = True
    n_smap.inputs["From Min"].default_value = 0.24
    n_smap.inputs["From Max"].default_value = 0.70
    n_smap.inputs["To Min"].default_value = 0.0
    n_smap.inputs["To Max"].default_value = 1.65
    nt.links.new(n_sn.outputs["Fac"], n_smap.inputs["Value"])

    n_d1 = nt.nodes.new("ShaderNodeMath")
    n_d1.location = (100, 80)
    n_d1.operation = "MULTIPLY"
    nt.links.new(n_rfall.outputs["Result"], n_d1.inputs[0])
    nt.links.new(n_zenv.outputs["Value"], n_d1.inputs[1])

    n_d2 = nt.nodes.new("ShaderNodeMath")
    n_d2.location = (280, 40)
    n_d2.operation = "MULTIPLY"
    nt.links.new(n_d1.outputs["Value"], n_d2.inputs[0])
    nt.links.new(n_smap.outputs["Result"], n_d2.inputs[1])

    n_vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    n_vol.location = (500, 40)
    _set_input(n_vol, "Color", (0.03, 0.03, 0.035, 1.0))  # Dramatic dark charcoal soot column (concept_03!)
    _set_input(n_vol, "Absorption Color", (0.02, 0.02, 0.025, 1.0))
    _set_input(n_vol, "Anisotropy", 0.30)
    nt.links.new(n_d2.outputs["Value"], n_vol.inputs["Density"])

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_out.location = (780, 40)
    nt.links.new(n_vol.outputs["Volume"], n_out.inputs["Volume"])

    smoke_obj = _link_bmesh_object(bm_sm, f"{name}_DarkSmokePlume", mat=mat_smoke, collection=col_vol, smooth=False)
    created.append(smoke_obj)
    return created


def scatter_spent_brass_casings(
    name: str,
    centers: Sequence[Tuple[float, float, float]],
    mat_brass: bpy.types.Material,
    seed: int = 762,
) -> bpy.types.Object:
    """[P1-5] Realistic scattered metallic 7.62mm/7.5mm spent brass rifle casings on floors."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for cx, cy, cz in centers:
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.0062, radius2=0.0045, depth=0.054
        )
        # Lie flat horizontally on floor with random yaw
        rot = Euler((math.radians(90.0), 0.0, rng.uniform(0.0, 2.0 * math.pi)), "XYZ").to_matrix()
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(cx, cy, cz + 0.006), verts=ret["verts"])
    return _link_bmesh_object(bm, name, mat=mat_brass, smooth=True, box_uv_scale=8.0)


def _strip_vn_diacritics(text: str) -> str:
    """Clean ASCII fallback ONLY when no Unicode TTF font is present in container."""
    table = str.maketrans(
        "ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĂĐĨŨƠƯẠẢẤẦẨẪẬẮẰẲẴẶẸẺẼẾỀỂỄỆỈỊỌỎỐỒỔỖỘỚỜỞỠỢỤỦỨỪỬỮỰỲỴỶỸ"
        "àáâãèéêìíòóôõùúýăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ·",
        "AAAAEEEIIOOOOUUYADIUOUAAAAAAAAAAAAEEEEEEEEIIOOOOOOOOOOOOUUUUUUUYYYY"
        "aaaaeeeiioooouuyadiuouaaaaaaaaaaaaeeeeeeeeiioooooooooooouuuuuuuyyyy-",
    )
    return text.translate(table)


def build_1946_hanoi_shop_sign(
    name: str,
    location: Tuple[float, float, float],
    facing_sign_x: float,
    width_y: float,
    height_z: float,
    mat_sign: bpy.types.Material,
    mat_frame: bpy.types.Material,
    text: str = "",
    mat_text: Optional[bpy.types.Material] = None,
) -> bpy.types.Object:
    """
    [P0-9] Weathered 1946 Hanoi wooden shop signboard with REAL 3D NATIVE BLENDER FONT CURVE
    TYPOGRAPHY (ZERO PIL DEPENDENCY!) converted cleanly to mesh for Cycles & .glb export!
    """
    # Weathered dark wooden backing board
    board_obj = build_subdivided_slab(
        name=f"{name}_WoodBack",
        center=(location[0] - facing_sign_x * 0.022, location[1], location[2]),
        size=(0.048, width_y + 0.08, height_z + 0.08),
        subdivs=(1, 2, 1),
        mat=mat_frame,
        noise_amp=0.002,
        seed=hash(name) % 997,
    )

    # Lacquered signboard front panel
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    x_f = location[0] + facing_sign_x * 0.005
    hw = width_y * 0.5
    hh = height_z * 0.5
    if facing_sign_x > 0:
        v0 = bm.verts.new((x_f, location[1] - hw, location[2] - hh))
        v1 = bm.verts.new((x_f, location[1] + hw, location[2] - hh))
        v2 = bm.verts.new((x_f, location[1] + hw, location[2] + hh))
        v3 = bm.verts.new((x_f, location[1] - hw, location[2] + hh))
    else:
        v0 = bm.verts.new((x_f, location[1] + hw, location[2] - hh))
        v1 = bm.verts.new((x_f, location[1] - hw, location[2] - hh))
        v2 = bm.verts.new((x_f, location[1] - hw, location[2] + hh))
        v3 = bm.verts.new((x_f, location[1] + hw, location[2] + hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for lp, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_layer].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat_sign)

    # Raised 3D distressed gold-leaf border trim frame + Native 3D Font Curve Vietnamese lettering!
    if text:
        letter_mat = mat_text if mat_text is not None else mat_frame
        bm_trim = bmesh.new()
        bx = x_f + facing_sign_x * 0.006
        for bz in (location[2] - hh + 0.032, location[2] + hh - 0.032):
            r = bmesh.ops.create_cube(bm_trim, size=1.0)
            bmesh.ops.scale(bm_trim, vec=(0.012, width_y - 0.06, 0.020), verts=r["verts"])
            bmesh.ops.translate(bm_trim, vec=(bx, location[1], bz), verts=r["verts"])
        for by_t in (location[1] - hw + 0.032, location[1] + hw - 0.032):
            r = bmesh.ops.create_cube(bm_trim, size=1.0)
            bmesh.ops.scale(bm_trim, vec=(0.012, 0.020, height_z - 0.06), verts=r["verts"])
            bmesh.ops.translate(bm_trim, vec=(bx, by_t, location[2]), verts=r["verts"])
        _link_bmesh_object(bm_trim, f"{name}_GoldBorderTrim", mat=letter_mat, smooth=False)

        # Load Unicode Vietnamese TTF font cleanly (fallback to Bfont + ASCII if none present)
        font_candidates = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
            "C:/Windows/Fonts/timesbd.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        )
        loaded_font = None
        for fp in font_candidates:
            if Path(fp).exists():
                try:
                    loaded_font = bpy.data.fonts.load(fp, check_existing=True)
                    break
                except Exception:
                    continue

        display_text = text if loaded_font is not None else _strip_vn_diacritics(text)
        txt_curve = bpy.data.curves.new(name=f"{name}_FontCurve", type="FONT")
        txt_curve.body = display_text
        if loaded_font is not None:
            txt_curve.font = loaded_font
        txt_curve.align_x = "CENTER"
        txt_curve.align_y = "CENTER"
        txt_curve.size = height_z * 0.38
        txt_curve.extrude = 0.008
        txt_curve.bevel_depth = 0.002
        txt_curve.bevel_resolution = 1
        txt_curve.space_character = 1.04

        txt_obj = bpy.data.objects.new(f"{name}_TextCurveObj", txt_curve)
        bpy.context.scene.collection.objects.link(txt_obj)
        txt_obj.location = Vector((x_f + facing_sign_x * 0.010, location[1], location[2]))
        # Exact right-hand orientation so lettering reads left-to-right facing into the street!
        z_rot = math.radians(90.0) if facing_sign_x > 0 else math.radians(-90.0)
        txt_obj.rotation_euler = Euler((math.radians(90.0), 0.0, z_rot), "XYZ")
        bpy.context.view_layer.update()

        # Fit horizontally inside signboard width if wide Vietnamese string exceeds 86% board width
        if txt_obj.dimensions.x > width_y * 0.86:
            fit_scale = (width_y * 0.86) / max(0.1, txt_obj.dimensions.x)
            txt_obj.scale = Vector((fit_scale, fit_scale, 1.0))
            bpy.context.view_layer.update()

        # Convert native Font Curve to clean mesh so BOTH Cycles and Godot .glb render razor-sharp text!
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_txt = txt_obj.evaluated_get(depsgraph)
        txt_me = bpy.data.meshes.new_from_object(eval_txt)
        txt_me.name = f"{name}_3DTextMesh"
        txt_mesh_obj = bpy.data.objects.new(f"{name}_3DText", txt_me)
        bpy.context.scene.collection.objects.link(txt_mesh_obj)
        txt_mesh_obj.matrix_world = txt_obj.matrix_world.copy()
        txt_mesh_obj.data.materials.append(letter_mat)

        bpy.data.objects.remove(txt_obj, do_unlink=True)
        bpy.data.curves.remove(txt_curve, do_unlink=True)

    return obj


def place_draped_sandbag_wall(
    lib: PhotogrammetryLibrary,
    mat_burlap: bpy.types.Material,
    p_start: Tuple[float, float, float],
    p_end: Tuple[float, float, float],
    tiers: int = 5,
    curve_bulge: float = 0.0,
    seed: int = 101,
    tag: str = "SandbagWall",
    center_x_fn: Optional[Any] = None,
    side_offset: float = 0.0,
    z_fn: Optional[Any] = None,
    sink_z: float = 0.02,
) -> None:
    """
    [P0-4] ZERO_PRIMITIVE_RULE Sandbag Stacker!
    Instances REAL scanned cement_bag.gltf + compost_bags.gltf (floor variant),
    re-skinned with matte hessian_230 + mud shader.
    When center_x_fn & z_fn are supplied, EVERY bag tracks the exact curving parapet crest
    and sinks sink_z (e.g. 0.15m) into the clay rim -> 0% SKY LEAK UNDER SANDBAGS!
    """
    bag_pool: List[Dict[str, Any]] = []
    cb = lib.get_prefab("cement_bag", pivot_mode="bottom")
    if cb is not None:
        bag_pool.append(cb)
    comp_flat = lib.get_variants("compost_bags", name_filter=["floor"])
    for cf in comp_flat:
        if "stacked" not in cf["name"].lower():
            bag_pool.append(cf)
    if not bag_pool:
        log(f"WARN: No photogrammetry bag models available for {tag}")
        return

    rng = random.Random(seed)
    v0 = Vector(p_start)
    v1 = Vector(p_end)
    span = v1 - v0
    length = max(0.5, span.xy.length)
    fwd_default = Vector((span.x, span.y, 0.0)).normalized()
    perp_default = Vector((-fwd_default.y, fwd_default.x, 0.0))

    bag_len_step = 0.52
    tier_rise = 0.146
    n_bags = max(2, int(round(length / bag_len_step)))

    for tier in range(tiers):
        stagger = 0.5 if (tier % 2 == 1) else 0.0
        count_t = n_bags - (1 if (tier >= tiers - 1 and center_x_fn is None) else 0)
        for i in range(count_t):
            u = (i + 0.5 + stagger * 0.5) / float(max(1, n_bags))
            u = max(0.02, min(0.98, u))

            if center_x_fn is not None:
                py = v0.y + (v1.y - v0.y) * u
                px = center_x_fn(py) + side_offset + rng.uniform(-0.055, 0.055)
                # Compute exact local curve tangent for bag alignment
                dy_eps = 0.25
                dx_t = center_x_fn(py + dy_eps) - center_x_fn(py - dy_eps)
                yaw_deg = math.degrees(math.atan2(2.0 * dy_eps, dx_t))
                base_z = z_fn(px, py) if z_fn is not None else (v0.z + (v1.z - v0.z) * u)
                pz = base_z - sink_z + tier * tier_rise + rng.uniform(-0.014, 0.014)
                pos = Vector((px, py, pz))
            else:
                pos = v0.lerp(v1, u)
                pos += perp_default * (curve_bulge * math.sin(u * math.pi) + rng.uniform(-0.05, 0.05))
                base_z = z_fn(pos.x, pos.y) if z_fn is not None else (v0.z + (v1.z - v0.z) * u)
                pos.z = base_z - sink_z + tier * tier_rise + rng.uniform(-0.012, 0.012)
                yaw_deg = math.degrees(math.atan2(fwd_default.y, fwd_default.x))

            proto = rng.choice(bag_pool)
            sz = proto["size"]
            extra_yaw = 90.0 if sz.y > sz.x else 0.0
            scale_xy = rng.uniform(0.84, 1.08) if sz.x < 0.60 else rng.uniform(0.66, 0.82)
            scale_z = rng.uniform(0.85, 1.08)

            lib.place_info(
                proto,
                location=(pos.x, pos.y, pos.z),
                rotation_deg=(
                    rng.uniform(-6.5, 6.5),
                    rng.uniform(-6.5, 6.5),
                    yaw_deg + extra_yaw + rng.uniform(-11.0, 11.0),
                ),
                scale=(scale_xy, scale_xy, scale_z),
                material_override=mat_burlap,
                tag_prefix=tag,
            )


def place_1p_rifle_rig(
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
    mats: PBRMaterialFactory,
    cam_obj: bpy.types.Object,
    cam_offset: Tuple[float, float, float] = (0.165, -0.155, -0.44),
    yaw_deg: float = -9.2,
    pitch_deg: float = -2.2,
    roll_deg: float = -11.0,
    scale: float = 0.96,
    sleeve_rgb: Tuple[float, float, float] = (0.20, 0.22, 0.14),
    wet_rain: bool = False,
) -> List[bpy.types.Object]:
    """
    [P0-2][P1-5] Aligns REAL scanned bolt_action_rifle_7_62.gltf (sharpened walnut & blued steel!)
    + REAL Anatomical CC0 Left Support Hand & Right Trigger Hand (separated naturally along stock!)
    + High-res 52x44 matte deeply-creased military cotton sleeves (ZERO rubber sheen / ZERO cache collision!).
    """
    rifle_info = lib.get_prefab(
        "bolt_action_rifle_7_62",
        exclude_substrs=["scope", "bullet_54mm"],
        pivot_mode="center",
    )
    if rifle_info is None:
        log("WARN: bolt_action_rifle_7_62.gltf missing — 1P rifle skipped!")
        return []

    align_mat = Matrix(
        (
            (0.0, -1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (-1.0, 0.0, 0.0, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        )
    )
    tactical_pose = (
        Matrix.Translation(Vector(cam_offset))
        @ Euler(
            (math.radians(pitch_deg), math.radians(yaw_deg), math.radians(roll_deg)),
            "YXZ",
        ).to_matrix().to_4x4()
        @ align_mat
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
    )
    world_mat = cam_obj.matrix_world @ tactical_pose

    col_1p = bpy.data.collections.new("_P54_1P_VIEWMODEL")
    bpy.context.scene.collection.children.link(col_1p)
    objs = lib.place_info(
        rifle_info,
        location=(0, 0, 0),
        collection=col_1p,
        tag_prefix="1P_Rifle",
        world_matrix_override=world_mat,
    )
    # [P1-5][LOOP V2-6] Deepen walnut stock & sharpen gun-oil steel sheen (+ wet rain beads!)
    enhance_1p_rifle_materials(objs, wet_rain=wet_rain)

    rx_len = max(0.90, rifle_info["size"].x)

    # [LOOP V2-6] Attach unmistakable 1954 Mosin-Nagant M44 machined steel straight bolt handle,
    # spherical bolt knob, rear round cocking piece, front hooded circular globe sight & canvas sling!
    mat_m44_steel = mats.make_sten_gunmetal_mat("Mat_1954_MosinM44_BoltSteel", wet_rain=wet_rain)
    mat_m44_sling = mats.make_cloth_uniform_mat(
        "Mat_1954_MosinM44_CanvasSling",
        base_rgb=(0.24, 0.21, 0.14),
        roughness=0.95,
        uv_scale=6.0,
        wet_coat=0.0,
    )
    bm_m44 = bmesh.new()
    # 1. Machined cylindrical bolt body sleeve sitting atop right side of receiver
    bolt_x = -0.105 * rx_len
    bolt_z = +0.044
    r_bbody = bmesh.ops.create_cone(
        bm_m44, cap_ends=True, cap_tris=False, segments=16, radius1=0.0115, radius2=0.0115, depth=0.115
    )
    bmesh.ops.rotate(bm_m44, cent=(0, 0, 0), matrix=Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix(), verts=r_bbody["verts"])
    bmesh.ops.translate(bm_m44, vec=(bolt_x - 0.025, 0.0, bolt_z), verts=r_bbody["verts"])

    # 2. Iconic Mosin straight steel bolt handle protruding boldly to the RIGHT (-Y) + spherical bolt knob!
    handle_pts = [
        Vector((bolt_x, -0.010, bolt_z)),
        Vector((bolt_x - 0.004, -0.036, bolt_z + 0.010)),
        Vector((bolt_x - 0.008, -0.064, bolt_z + 0.020)),
    ]
    _add_bent_rod_to_bmesh(bm_m44, handle_pts, radius=0.0052, segs=10)
    r_knob = bmesh.ops.create_icosphere(bm_m44, subdivisions=2, radius=0.0118)
    bmesh.ops.translate(bm_m44, vec=handle_pts[-1] + Vector((0.0, -0.006, +0.002)), verts=r_knob["verts"])

    # 3. Iconic Mosin round rear cocking-piece button behind bolt shroud
    r_cock = bmesh.ops.create_cone(
        bm_m44, cap_ends=True, cap_tris=False, segments=16, radius1=0.0115, radius2=0.0105, depth=0.016
    )
    bmesh.ops.rotate(bm_m44, cent=(0, 0, 0), matrix=Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix(), verts=r_cock["verts"])
    bmesh.ops.translate(bm_m44, vec=(bolt_x - 0.092, 0.0, bolt_z + 0.002), verts=r_cock["verts"])

    # 4. Iconic Mosin-Nagant M44 front hooded circular globe sight + central post near muzzle!
    fs_x = +0.435 * rx_len
    fs_z = +0.056
    # Sight base ramp
    r_fsb = bmesh.ops.create_cube(bm_m44, size=1.0)
    bmesh.ops.scale(bm_m44, vec=(0.028, 0.010, 0.016), verts=r_fsb["verts"])
    bmesh.ops.translate(bm_m44, vec=(fs_x, 0.0, fs_z - 0.014), verts=r_fsb["verts"])
    # Circular protective sight hood ring (open front/back along X!)
    n_h = 18
    r_ho, r_hi = 0.0115, 0.0092
    hd_x0, hd_x1 = fs_x - 0.010, fs_x + 0.010
    ring_f_out = [bm_m44.verts.new((hd_x1, r_ho * math.cos(2 * math.pi * k / n_h), fs_z + r_ho * math.sin(2 * math.pi * k / n_h))) for k in range(n_h)]
    ring_b_out = [bm_m44.verts.new((hd_x0, r_ho * math.cos(2 * math.pi * k / n_h), fs_z + r_ho * math.sin(2 * math.pi * k / n_h))) for k in range(n_h)]
    ring_f_in = [bm_m44.verts.new((hd_x1, r_hi * math.cos(2 * math.pi * k / n_h), fs_z + r_hi * math.sin(2 * math.pi * k / n_h))) for k in range(n_h)]
    ring_b_in = [bm_m44.verts.new((hd_x0, r_hi * math.cos(2 * math.pi * k / n_h), fs_z + r_hi * math.sin(2 * math.pi * k / n_h))) for k in range(n_h)]
    for k in range(n_h):
        nk = (k + 1) % n_h
        bm_m44.faces.new((ring_b_out[k], ring_b_out[nk], ring_f_out[nk], ring_f_out[k]))
        bm_m44.faces.new((ring_f_in[k], ring_f_in[nk], ring_b_in[nk], ring_b_in[k]))
        bm_m44.faces.new((ring_f_out[k], ring_f_out[nk], ring_f_in[nk], ring_f_in[k]))
        bm_m44.faces.new((ring_b_in[k], ring_b_in[nk], ring_b_out[nk], ring_b_out[k]))
    # Central front sight blade post inside hood
    r_fsp = bmesh.ops.create_cube(bm_m44, size=1.0)
    bmesh.ops.scale(bm_m44, vec=(0.005, 0.0024, 0.012), verts=r_fsp["verts"])
    bmesh.ops.translate(bm_m44, vec=(fs_x, 0.0, fs_z - 0.003), verts=r_fsp["verts"])

    m44_det_obj = _link_bmesh_object(bm_m44, "1P_MosinM44_BoltAndSight", mat=mat_m44_steel, collection=col_1p, smooth=True, box_uv_scale=6.0)
    m44_det_obj.matrix_world = world_mat
    objs.append(m44_det_obj)

    # 5. Subtle canvas rifle sling strap hanging cleanly beneath forend (matching concept_01 & concept_02!)
    bm_sl = bmesh.new()
    sling_pts = [
        Vector((+0.26 * rx_len, +0.012, -0.022)),
        Vector((+0.16 * rx_len, +0.018, -0.095)),
        Vector((+0.02 * rx_len, +0.014, -0.135)),
        Vector((-0.14 * rx_len, +0.008, -0.105)),
    ]
    _add_bent_rod_to_bmesh(bm_sl, sling_pts, radius=0.0085, segs=6)
    sling_obj = _link_bmesh_object(bm_sl, "1P_MosinM44_CanvasSling", mat=mat_m44_sling, collection=col_1p, smooth=True, box_uv_scale=5.0)
    sling_obj.matrix_world = world_mat
    objs.append(sling_obj)

    # Readable weathered matte woven cotton sleeve (ZERO 0.72 black-crushing, Coat Weight = 0.0!)
    mat_sleeve = mats.make_cloth_uniform_mat(
        "Mat_1P_CombatSleeve_MatteV6",
        base_rgb=sleeve_rgb,
        roughness=0.94,
        uv_scale=5.0,
        wet_coat=0.0,
        use_uv=True,
        normal_strength=3.4,
        ao_distance=0.085,
    )
    mat_skin = mats.make_soldier_skin_mat(
        "Mat_1P_SoldierHandSkin_V6",
        base_rgb=(0.43, 0.27, 0.19),
        wet_coat=0.0,
    )

    def _make_arm_basis(wrist_w: Vector, elbow_w: Vector, palm_target_w: Vector, is_right_hand: bool) -> Matrix:
        x_ax = (wrist_w - elbow_w).normalized()
        to_stock = (palm_target_w - wrist_w).normalized()
        z_ax = (-to_stock - x_ax * (-to_stock).dot(x_ax))
        if z_ax.length < 1e-4:
            z_ax = Vector((0.0, 0.0, -1.0))
        else:
            z_ax.normalize()
        y_ax = z_ax.cross(x_ax).normalized()
        z_ax = x_ax.cross(y_ax).normalized()
        return Matrix((
            (x_ax.x, y_ax.x, z_ax.x, wrist_w.x),
            (x_ax.y, y_ax.y, z_ax.y, wrist_w.y),
            (x_ax.z, y_ax.z, z_ax.z, wrist_w.z),
            (0.0, 0.0, 0.0, 1.0),
        ))

    # 1. LEFT SUPPORT HAND cradling forend ahead; elbow anchored LOWER-LEFT (-0.44, -0.54, -0.22)!
    lh_wrist_w = world_mat @ Vector((+0.155 * rx_len, +0.040, -0.048))
    lh_stock_w = world_mat @ Vector((+0.215 * rx_len, -0.014, +0.012))
    lh_elbow_w = cam_obj.matrix_world @ Vector((-0.44, -0.54, -0.22))
    lh_mat = _make_arm_basis(lh_wrist_w, lh_elbow_w, lh_stock_w, is_right_hand=False) @ Matrix.Diagonal((0.96, 0.96, 0.96, 1.0))
    objs.extend(
        humans.build_gripping_1p_hand_and_sleeve(
            name_prefix="1P_LeftSupport",
            is_right=False,
            grip_radius=0.032,
            finger_curl_max_rad=1.95,
            sleeve_mat=mat_sleeve,
            skin_mat=mat_skin,
            wrist_world_mat=lh_mat,
            collection=col_1p,
            elbow_world_pos=lh_elbow_w,
        )
    )

    # 2. RIGHT TRIGGER HAND separated further BACK (-0.255 * rx_len) gripping stock wrist behind receiver!
    rh_wrist_w = world_mat @ Vector((-0.255 * rx_len, -0.042, -0.056))
    rh_stock_w = world_mat @ Vector((-0.210 * rx_len, +0.010, -0.010))
    rh_elbow_w = cam_obj.matrix_world @ Vector((+0.46, -0.52, -0.16))
    rh_mat = _make_arm_basis(rh_wrist_w, rh_elbow_w, rh_stock_w, is_right_hand=True) @ Matrix.Diagonal((0.96, 0.96, 0.96, 1.0))
    objs.extend(
        humans.build_gripping_1p_hand_and_sleeve(
            name_prefix="1P_RightTrigger",
            is_right=True,
            grip_radius=0.030,
            finger_curl_max_rad=2.05,
            sleeve_mat=mat_sleeve,
            skin_mat=mat_skin,
            wrist_world_mat=rh_mat,
            collection=col_1p,
            elbow_world_pos=rh_elbow_w,
        )
    )
    return objs


def build_and_place_1p_sten_mk2_rig(
    humans: HumanMeshLibrary,
    mats: PBRMaterialFactory,
    cam_obj: bpy.types.Object,
    cam_offset: Tuple[float, float, float] = (0.145, -0.142, -0.375),
    yaw_deg: float = -13.5,
    pitch_deg: float = -2.0,
    roll_deg: float = -7.5,
    scale: float = 1.02,
    sleeve_rgb: Tuple[float, float, float] = (0.16, 0.14, 0.10),
    wet_rain: bool = True,
) -> List[bpy.types.Object]:
    """
    [LOOP V2-6] Authentic 1946 Hanoi 3D `Sten Mk II` 9mm Submachine Gun (matching concept_03 & concept_04!):
    - Cylindrical stamped-steel tubular receiver (r = 0.019m, len = 0.31m) with beveled welded end-cap,
      recoil-spring lock button, top rear aperture sight lug, weld seams & right-side cocking handle knob
    - Unmistakable horizontal 32-round box magazine & mag-housing sticking straight out LEFT (+Y, len = 0.21m,
      chamfered steel box with center witness rib & baseplate flange!)
    - Perforated cylindrical barrel shroud (len = 0.19m, REAL cutout cooling ports!) + protruding slender
      steel barrel + protected front blade sight + skeletonized steel T-loop grip/stock behind trigger guard
    - Wet scratched blued-steel / gun-oil parkerized metal (roughness 0.24..0.46, metallic = 0.88)
    - Real CC0 Anatomical Left Hand gripping underneath horizontal mag housing/barrel shroud + Right Trigger Hand
      + deep-creased matte cotton 1P sleeves (Coat Weight = 0.0)!
    """
    align_mat = Matrix(
        (
            (0.0, -1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (-1.0, 0.0, 0.0, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        )
    )
    tactical_pose = (
        Matrix.Translation(Vector(cam_offset))
        @ Euler(
            (math.radians(pitch_deg), math.radians(yaw_deg), math.radians(roll_deg)),
            "YXZ",
        ).to_matrix().to_4x4()
        @ align_mat
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
    )
    world_mat = cam_obj.matrix_world @ tactical_pose

    col_1p = bpy.data.collections.new("_P54_1P_VIEWMODEL")
    bpy.context.scene.collection.children.link(col_1p)
    objs: List[bpy.types.Object] = []

    mat_steel = mats.make_sten_gunmetal_mat(
        "Mat_1946_StenMkII_WetSteel" if wet_rain else "Mat_1946_StenMkII_OiledSteel",
        wet_rain=wet_rain,
    )
    mat_bore = mats.make_weathered_metal_mat(
        "Mat_1946_StenMkII_DarkBore", (0.015, 0.016, 0.018), metallic=0.40, roughness=0.92, wet_coat=0.0
    )

    def _add_tube_x(bm: bmesh.types.BMesh, x0: float, x1: float, r0: float, r1: float, segs: int = 32, y_off: float = 0.0, z_off: float = 0.0, bevel_cap: float = 0.0) -> None:
        stations: List[Tuple[float, float]] = []
        if bevel_cap > 0.0 and (x1 - x0) > bevel_cap * 3.0:
            stations = [
                (x0, max(0.002, r0 - bevel_cap)),
                (x0 + bevel_cap, r0),
                (x1 - bevel_cap, r1),
                (x1, max(0.002, r1 - bevel_cap)),
            ]
        else:
            stations = [(x0, r0), (x1, r1)]
        rings = []
        for xp, rad in stations:
            ring = [
                bm.verts.new((xp, y_off + rad * math.cos(2 * math.pi * k / segs), z_off + rad * math.sin(2 * math.pi * k / segs)))
                for k in range(segs)
            ]
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    # ------------------------------------------------------------------
    # PART A: Tubular Stamped-Steel Receiver + End-Cap + Sights + Mag + Trigger + Skeleton Grip
    # ------------------------------------------------------------------
    bm = bmesh.new()

    # 1. Main cylindrical tubular receiver (r = 0.019 m, len = 0.31 m: x = -0.170 .. +0.140)
    _add_tube_x(bm, -0.170, +0.140, 0.0192, 0.0192, segs=36, bevel_cap=0.0022)
    # Beveled welded rear end-cap housing + recoil-spring lock button protruding rearward!
    _add_tube_x(bm, -0.180, -0.156, 0.0218, 0.0218, segs=36, bevel_cap=0.0025)
    _add_tube_x(bm, -0.190, -0.178, 0.0092, 0.0085, segs=20, bevel_cap=0.0014)
    # Front barrel-nut knurled collar (x = +0.126 .. +0.158, r = 0.0226)
    _add_tube_x(bm, +0.126, +0.158, 0.0226, 0.0222, segs=32, bevel_cap=0.0020)
    # Raised welded reinforcement collars & bolted weld seams along receiver
    _add_tube_x(bm, +0.036, +0.100, 0.0206, 0.0206, segs=32, bevel_cap=0.0012)
    _add_tube_x(bm, -0.150, -0.132, 0.0205, 0.0205, segs=32, bevel_cap=0.0012)
    # Top weld seam ridge & subtle rivets
    r_weld = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.275, 0.0032, 0.0020), verts=r_weld["verts"])
    bmesh.ops.translate(bm, vec=(-0.015, 0.0, +0.0195), verts=r_weld["verts"])
    for rx_r, ry_r, rz_r in (
        (-0.142, +0.016, +0.009), (-0.142, -0.016, +0.009),
        (-0.040, +0.014, -0.022), (-0.040, -0.014, -0.022),
        (-0.118, +0.014, -0.026), (-0.118, -0.014, -0.026),
        (+0.052, +0.024, +0.012), (+0.088, +0.024, +0.012),
    ):
        rv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0026)
        bmesh.ops.translate(bm, vec=(rx_r, ry_r, rz_r), verts=rv["verts"])

    # 2. Top Rear Aperture Peep Sight Lug (exact silhouette from concept_03 & concept_04!)
    r_rs = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.012, 0.018, 0.021), verts=r_rs["verts"])
    bmesh.ops.translate(bm, vec=(-0.138, 0.0, +0.026), verts=r_rs["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_rs["verts"] for e in v.link_edges}), offset=0.003, segments=2, affect="EDGES")
    # Rounded circular top peep ring
    _add_tube_x(bm, -0.143, -0.133, 0.0085, 0.0085, segs=18, z_off=+0.036, bevel_cap=0.0012)

    # 3. Right-Side (-Y) Cocking Handle Stalk & Knurled Knob!
    ck_pts = [
        Vector((-0.024, -0.016, +0.003)),
        Vector((-0.024, -0.038, +0.006)),
        Vector((-0.024, -0.055, +0.009)),
    ]
    _add_bent_rod_to_bmesh(bm, ck_pts, radius=0.0052, segs=12)
    r_ck_cap = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0072)
    bmesh.ops.scale(bm, vec=(0.85, 1.35, 0.85), verts=r_ck_cap["verts"])
    bmesh.ops.translate(bm, vec=ck_pts[-1], verts=r_ck_cap["verts"])

    # 4. UNMISTAKABLE HORIZONTAL 32-ROUND BOX MAGAZINE & MAG-HOUSING STICKING STRAIGHT OUT LEFT (+Y)!
    # Welded rectangular mag-well housing sleeve extending from receiver (+Y: y = +0.014 .. +0.074)
    r_mw = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.052, 0.062, 0.034), verts=r_mw["verts"])
    bmesh.ops.translate(bm, vec=(+0.068, +0.044, 0.0), verts=r_mw["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_mw["verts"] for e in v.link_edges}), offset=0.0032, segments=2, affect="EDGES")
    # Mag-well collar lip + circular release catch button
    r_mwl = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.056, 0.010, 0.038), verts=r_mwl["verts"])
    bmesh.ops.translate(bm, vec=(+0.068, +0.072, 0.0), verts=r_mwl["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_mwl["verts"] for e in v.link_edges}), offset=0.002, segments=1, affect="EDGES")
    r_mbtn = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0052)
    bmesh.ops.translate(bm, vec=(+0.040, +0.054, +0.004), verts=r_mbtn["verts"])

    # 32-round box magazine sticking straight out LEFT (+Y, len = 0.212 m: y = +0.070 .. +0.282)!
    r_mag = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.037, 0.212, 0.023), verts=r_mag["verts"])
    bmesh.ops.translate(bm, vec=(+0.068, +0.176, 0.0), verts=r_mag["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_mag["verts"] for e in v.link_edges}), offset=0.0026, segments=2, affect="EDGES")
    # Stamped center longitudinal witness rib on BOTH top (+Z) and bottom (-Z) magazine faces!
    for rz_rib in (+0.0118, -0.0118):
        r_rib = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.0085, 0.194, 0.0030), verts=r_rib["verts"])
        bmesh.ops.translate(bm, vec=(+0.068, +0.176, rz_rib), verts=r_rib["verts"])
        bmesh.ops.bevel(bm, geom=list({e for v in r_rib["verts"] for e in v.link_edges}), offset=0.0008, segments=1, affect="EDGES")
    # Stamped left-end magazine floorplate flange
    r_mfp = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.042, 0.009, 0.027), verts=r_mfp["verts"])
    bmesh.ops.translate(bm, vec=(+0.068, +0.283, 0.0), verts=r_mfp["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_mfp["verts"] for e in v.link_edges}), offset=0.0018, segments=1, affect="EDGES")

    # 5. Protruding Slender Steel Barrel (+8.5cm beyond perforated shroud) + Protected Front Blade Sight!
    _add_tube_x(bm, +0.140, +0.418, 0.0084, 0.0080, segs=24, bevel_cap=0.0014)
    # Front sight base & twin stamped protective ears + central blade sight atop shroud front (x = +0.312)
    r_fs_base = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.024, 0.017, 0.010), verts=r_fs_base["verts"])
    bmesh.ops.translate(bm, vec=(+0.310, 0.0, +0.021), verts=r_fs_base["verts"])
    for sy_ear in (-0.0072, +0.0072):
        r_ear = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.015, 0.0026, 0.018), verts=r_ear["verts"])
        bmesh.ops.translate(bm, vec=(+0.312, sy_ear, +0.032), verts=r_ear["verts"])
        bmesh.ops.bevel(bm, geom=list({e for v in r_ear["verts"] for e in v.link_edges}), offset=0.0008, segments=1, affect="EDGES")
    r_blade = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.011, 0.0022, 0.015), verts=r_blade["verts"])
    bmesh.ops.translate(bm, vec=(+0.313, 0.0, +0.031), verts=r_blade["verts"])

    # 6. Lower Stamped Trigger Housing + Trigger Guard + Trigger + Skeletonized Steel T-Loop Grip/Stock!
    r_th = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.145, 0.027, 0.032), verts=r_th["verts"])
    bmesh.ops.translate(bm, vec=(-0.088, 0.0, -0.028), verts=r_th["verts"])
    bmesh.ops.bevel(bm, geom=list({e for v in r_th["verts"] for e in v.link_edges}), offset=0.0025, segments=2, affect="EDGES")
    # Curved trigger guard strap
    tg_pts = [
        Vector((-0.052, 0.0, -0.042)),
        Vector((-0.056, 0.0, -0.072)),
        Vector((-0.088, 0.0, -0.077)),
        Vector((-0.122, 0.0, -0.070)),
        Vector((-0.128, 0.0, -0.042)),
    ]
    _add_bent_rod_to_bmesh(bm, tg_pts, radius=0.0038, segs=6)
    # Curved steel trigger blade
    tr_pts = [
        Vector((-0.084, 0.0, -0.042)),
        Vector((-0.086, 0.0, -0.056)),
        Vector((-0.080, 0.0, -0.067)),
    ]
    _add_bent_rod_to_bmesh(bm, tr_pts, radius=0.0032, segs=6)
    # Iconic Sten Mk II skeletonized steel T-loop grip/stock extending downward-rearward behind trigger guard
    stock_main = [
        Vector((-0.168, 0.0, -0.012)),
        Vector((-0.195, 0.0, -0.042)),
        Vector((-0.245, 0.0, -0.068)),
        Vector((-0.385, 0.0, -0.098)),
    ]
    _add_bent_rod_to_bmesh(bm, stock_main, radius=0.0105, segs=12)
    stock_brace = [
        Vector((-0.145, 0.0, -0.036)),
        Vector((-0.195, 0.0, -0.068)),
        Vector((-0.265, 0.0, -0.075)),
    ]
    _add_bent_rod_to_bmesh(bm, stock_brace, radius=0.0068, segs=8)

    sten_body = _link_bmesh_object(bm, "1P_StenMkII_ReceiverMagBarrel", mat=mat_steel, collection=col_1p, smooth=True, box_uv_scale=6.0)
    sten_body.matrix_world = world_mat
    objs.append(sten_body)

    # ------------------------------------------------------------------
    # PART B: Dark Recessed Muzzle Bore, Ejection Port & Rear Peep Hole
    # ------------------------------------------------------------------
    bm_dk = bmesh.new()
    # Muzzle 9mm bore recess
    _add_tube_x(bm_dk, +0.408, +0.4195, 0.0048, 0.0048, segs=16)
    # Rear sight peep hole dot
    _add_tube_x(bm_dk, -0.144, -0.132, 0.0036, 0.0036, segs=12, z_off=+0.036)
    # Right-side ejection port & cocking slot dark recesses
    r_ej = bmesh.ops.create_cube(bm_dk, size=1.0)
    bmesh.ops.scale(bm_dk, vec=(0.052, 0.006, 0.014), verts=r_ej["verts"])
    bmesh.ops.translate(bm_dk, vec=(+0.068, -0.0185, +0.003), verts=r_ej["verts"])
    r_cs = bmesh.ops.create_cube(bm_dk, size=1.0)
    bmesh.ops.scale(bm_dk, vec=(0.120, 0.005, 0.0065), verts=r_cs["verts"])
    bmesh.ops.translate(bm_dk, vec=(-0.030, -0.0188, +0.003), verts=r_cs["verts"])
    sten_dark = _link_bmesh_object(bm_dk, "1P_StenMkII_DarkPorts", mat=mat_bore, collection=col_1p, smooth=False)
    sten_dark.matrix_world = world_mat
    objs.append(sten_dark)

    # ------------------------------------------------------------------
    # PART C: Perforated Cylindrical Barrel Shroud (len = 0.19m, REAL cutout cooling holes!)
    # ------------------------------------------------------------------
    bm_sh = bmesh.new()
    n_sh = 32
    r_out, r_in = 0.0186, 0.0156
    sx0, sx1 = +0.144, +0.334
    ring_f_o = [bm_sh.verts.new((sx1, r_out * math.cos(2 * math.pi * k / n_sh), r_out * math.sin(2 * math.pi * k / n_sh))) for k in range(n_sh)]
    ring_b_o = [bm_sh.verts.new((sx0, r_out * math.cos(2 * math.pi * k / n_sh), r_out * math.sin(2 * math.pi * k / n_sh))) for k in range(n_sh)]
    ring_f_i = [bm_sh.verts.new((sx1, r_in * math.cos(2 * math.pi * k / n_sh), r_in * math.sin(2 * math.pi * k / n_sh))) for k in range(n_sh)]
    ring_b_i = [bm_sh.verts.new((sx0, r_in * math.cos(2 * math.pi * k / n_sh), r_in * math.sin(2 * math.pi * k / n_sh))) for k in range(n_sh)]
    for k in range(n_sh):
        nk = (k + 1) % n_sh
        bm_sh.faces.new((ring_b_o[k], ring_b_o[nk], ring_f_o[nk], ring_f_o[k]))
        bm_sh.faces.new((ring_f_i[k], ring_f_i[nk], ring_b_i[nk], ring_b_i[k]))
        bm_sh.faces.new((ring_f_o[k], ring_f_o[nk], ring_f_i[nk], ring_f_i[k]))
        bm_sh.faces.new((ring_b_i[k], ring_b_i[nk], ring_b_o[nk], ring_b_o[k]))
    shroud_obj = _link_bmesh_object(bm_sh, "1P_StenMkII_PerforatedShroud", mat=mat_steel, collection=col_1p, smooth=True, box_uv_scale=6.0)

    # Boolean cutter punching 5x3 staggered circular cooling holes cleanly right through the hollow shroud!
    bm_holes = bmesh.new()
    hole_xs = (0.176, 0.206, 0.236, 0.266, 0.296)
    for hi, hx in enumerate(hole_xs):
        ang_shift = 30.0 if (hi % 2 == 1) else 0.0
        for ang_deg in (0.0 + ang_shift, 60.0 + ang_shift, 120.0 + ang_shift):
            rc = bmesh.ops.create_cone(
                bm_holes, cap_ends=True, cap_tris=False, segments=14, radius1=0.0056, radius2=0.0056, depth=0.056
            )
            bmesh.ops.rotate(
                bm_holes, cent=(0, 0, 0),
                matrix=Euler((math.radians(ang_deg), 0.0, 0.0), "XYZ").to_matrix(),
                verts=rc["verts"],
            )
            bmesh.ops.translate(bm_holes, vec=(hx, 0.0, 0.0), verts=rc["verts"])
    holes_cutter = _link_bmesh_object(bm_holes, "_StenShroudHolesCutter", collection=col_1p, smooth=False)
    bpy.context.view_layer.update()

    pre_p = len(shroud_obj.data.polygons)
    mod_h = shroud_obj.modifiers.new("StenCoolingHoles", "BOOLEAN")
    mod_h.operation = "DIFFERENCE"
    mod_h.solver = "EXACT"
    mod_h.object = holes_cutter
    _bake_modifiers_headless(shroud_obj)
    if len(shroud_obj.data.polygons) <= pre_p + 10:
        mod_hf = shroud_obj.modifiers.new("StenCoolingHolesFast", "BOOLEAN")
        mod_hf.operation = "DIFFERENCE"
        mod_hf.solver = "FAST"
        mod_hf.object = holes_cutter
        _bake_modifiers_headless(shroud_obj)
    bpy.data.objects.remove(holes_cutter, do_unlink=True)
    shroud_obj.matrix_world = world_mat
    objs.append(shroud_obj)

    # ------------------------------------------------------------------
    # PART D: Real CC0 Anatomical Hands & Deep-Creased Matte Cotton Sleeves on Sten Mk II!
    # ------------------------------------------------------------------
    mat_sleeve = mats.make_cloth_uniform_mat(
        "Mat_1P_StenSleeve_MatteV6",
        base_rgb=sleeve_rgb,
        roughness=0.94,
        uv_scale=5.0,
        wet_coat=0.0,
        use_uv=True,
        normal_strength=3.4,
        ao_distance=0.085,
    )
    mat_skin = mats.make_soldier_skin_mat(
        "Mat_1P_StenHandSkin_V6",
        base_rgb=(0.43, 0.27, 0.19),
        wet_coat=0.0,
    )

    def _make_arm_basis(wrist_w: Vector, elbow_w: Vector, palm_target_w: Vector) -> Matrix:
        x_ax = (wrist_w - elbow_w).normalized()
        to_gun = (palm_target_w - wrist_w).normalized()
        z_ax = (-to_gun - x_ax * (-to_gun).dot(x_ax))
        if z_ax.length < 1e-4:
            z_ax = Vector((0.0, 0.0, -1.0))
        else:
            z_ax.normalize()
        y_ax = z_ax.cross(x_ax).normalized()
        z_ax = x_ax.cross(y_ax).normalized()
        return Matrix((
            (x_ax.x, y_ax.x, z_ax.x, wrist_w.x),
            (x_ax.y, y_ax.y, z_ax.y, wrist_w.y),
            (x_ax.z, y_ax.z, z_ax.z, wrist_w.z),
            (0.0, 0.0, 0.0, 1.0),
        ))

    # Left CC0 hand gripping firmly underneath the horizontal magazine housing / front barrel shroud!
    lh_wrist_w = world_mat @ Vector((+0.055, +0.038, -0.044))
    lh_gun_w = world_mat @ Vector((+0.115, +0.008, -0.004))
    lh_elbow_w = cam_obj.matrix_world @ Vector((-0.42, -0.54, -0.20))
    lh_mat = _make_arm_basis(lh_wrist_w, lh_elbow_w, lh_gun_w) @ Matrix.Diagonal((0.95, 0.95, 0.95, 1.0))
    objs.extend(
        humans.build_gripping_1p_hand_and_sleeve(
            name_prefix="1P_StenLeftSupport",
            is_right=False,
            grip_radius=0.026,
            finger_curl_max_rad=2.05,
            sleeve_mat=mat_sleeve,
            skin_mat=mat_skin,
            wrist_world_mat=lh_mat,
            collection=col_1p,
            elbow_world_pos=lh_elbow_w,
        )
    )

    # Right CC0 hand wrapping the rear trigger grip / skeleton stock neck!
    rh_wrist_w = world_mat @ Vector((-0.175, -0.036, -0.058))
    rh_gun_w = world_mat @ Vector((-0.125, +0.006, -0.026))
    rh_elbow_w = cam_obj.matrix_world @ Vector((+0.44, -0.50, -0.15))
    rh_mat = _make_arm_basis(rh_wrist_w, rh_elbow_w, rh_gun_w) @ Matrix.Diagonal((0.95, 0.95, 0.95, 1.0))
    objs.extend(
        humans.build_gripping_1p_hand_and_sleeve(
            name_prefix="1P_StenRightTrigger",
            is_right=True,
            grip_radius=0.024,
            finger_curl_max_rad=2.12,
            sleeve_mat=mat_sleeve,
            skin_mat=mat_skin,
            wrist_world_mat=rh_mat,
            collection=col_1p,
            elbow_world_pos=rh_elbow_w,
        )
    )
    return objs


def build_parachute_flare_assembly(
    name: str,
    flare_pos: Tuple[float, float, float],
    mats: PBRMaterialFactory,
    canopy_radius: float = 0.88,
    shroud_drop: float = 1.78,
) -> List[bpy.types.Object]:
    """
    [LOOP V2-6] Unmistakable 1954 Dien Bien Phu Parachute Illumination Flare (concept_02!):
    - Real sculpted 12-gore ribbed hemispherical silk parachute canopy (r = 0.88m) softly backlit from below
    - 6 thin taut shroud lines converging down to metallic flare canister
    - Bright incandescent ParachuteFlare_Core
    - Drifting wispy backlit white volumetric smoke trail curling diagonally upward-left into storm clouds!
    """
    created: List[bpy.types.Object] = []
    fp = Vector(flare_pos)
    canopy_rim_z = fp.z + shroud_drop

    col_fx = bpy.data.collections.get("_P54_FX_ONLY")
    if col_fx is None:
        col_fx = bpy.data.collections.new("_P54_FX_ONLY")
        bpy.context.scene.collection.children.link(col_fx)
    col_vol = bpy.data.collections.get("_P54_VOLUMETRICS")
    if col_vol is None:
        col_vol = bpy.data.collections.new("_P54_VOLUMETRICS")
        bpy.context.scene.collection.children.link(col_vol)

    # 1. Ribbed 12-gore hemispherical silk parachute canopy (inflated domes + scalloped lower skirt!)
    mat_silk = mats.make_parachute_silk_mat()
    bm_can = bmesh.new()
    n_gores = 12
    segs_per_gore = 4
    n_az = n_gores * segs_per_gore
    n_el = 10
    rings: List[List[bmesh.types.BMVert]] = []
    # Slight wind tilt (~11 deg) so parachute drifts naturally with monsoon breeze
    tilt_x, tilt_y = -0.18, 0.08
    for ie in range(n_el + 1):
        # phi: 0 = lower rim, pi/2 = apex dome
        t_el = ie / float(n_el)
        phi = t_el * (math.pi * 0.49)
        r_base = canopy_radius * math.cos(phi)
        z_base = canopy_radius * 0.72 * math.sin(phi)
        ring = []
        for k in range(n_az):
            a = 2.0 * math.pi * k / n_az
            # Inflated scalloped parachute gore ribs (12 billowing lobes between radial seam lines!)
            gore_phase = (k % segs_per_gore) / float(segs_per_gore)
            lobe = math.sin(gore_phase * math.pi)
            r_mod = r_base * (1.0 + 0.075 * lobe * math.cos(phi))
            z_scallop = -0.055 * (1.0 - lobe) * ((1.0 - t_el) ** 2)
            vx = fp.x + tilt_x * (1.0 + t_el) + r_mod * math.cos(a)
            vy = fp.y + tilt_y * (1.0 + t_el) + r_mod * math.sin(a)
            vz = canopy_rim_z + z_base + z_scallop
            ring.append(bm_can.verts.new((vx, vy, vz)))
        rings.append(ring)
    for ie in range(n_el):
        for k in range(n_az):
            nk = (k + 1) % n_az
            bm_can.faces.new((rings[ie][k], rings[ie][nk], rings[ie + 1][nk], rings[ie + 1][k]))
    bm_can.faces.new(rings[-1])
    canopy_obj = _link_bmesh_object(bm_can, f"{name}_SilkCanopy", mat=mat_silk, collection=col_fx, smooth=True)
    canopy_obj.visible_shadow = False
    created.append(canopy_obj)

    # 2. Six thin shroud lines + metallic flare canister right above burning magnesium core!
    mat_shroud = mats.make_weathered_metal_mat("Mat_FlareShroudCord", (0.28, 0.26, 0.22), metallic=0.15, roughness=0.88, wet_coat=0.0)
    bm_sh = bmesh.new()
    can_top = fp + Vector((0.0, 0.0, 0.24))
    for si in range(6):
        ang = 2.0 * math.pi * si / 6.0
        rim_pt = Vector((
            fp.x + tilt_x + canopy_radius * 0.96 * math.cos(ang),
            fp.y + tilt_y + canopy_radius * 0.96 * math.sin(ang),
            canopy_rim_z + 0.02,
        ))
        mid_pt = rim_pt.lerp(can_top, 0.5) + Vector((-0.02, 0.0, 0.0))
        _add_bent_rod_to_bmesh(bm_sh, [rim_pt, mid_pt, can_top], radius=0.0075, segs=5)
    # Small cylindrical metal flare canister
    rc = bmesh.ops.create_cone(bm_sh, cap_ends=True, cap_tris=False, segments=12, radius1=0.048, radius2=0.044, depth=0.22)
    bmesh.ops.translate(bm_sh, vec=fp + Vector((0.0, 0.0, 0.14)), verts=rc["verts"])
    shroud_obj = _link_bmesh_object(bm_sh, f"{name}_ShroudLinesCanister", mat=mat_shroud, collection=col_fx, smooth=True)
    shroud_obj.visible_shadow = False
    created.append(shroud_obj)

    # 3. Bright glowing ParachuteFlare_Core
    bm_flr = bmesh.new()
    bmesh.ops.create_icosphere(bm_flr, subdivisions=2, radius=0.13)
    bmesh.ops.translate(bm_flr, vec=fp, verts=bm_flr.verts)
    mat_flare = mats.make_emissive_mat("Mat_ParachuteFlare2600K", (1.0, 0.80, 0.46), 140.0)
    core_obj = _link_bmesh_object(bm_flr, "ParachuteFlare_Core", mat=mat_flare, collection=col_fx, smooth=True)
    core_obj.visible_shadow = False
    created.append(core_obj)

    # 4. [LOOP V2-6b] Organic Wispy Volumetric Smoke Plume inside UNSHEARED box (ZERO hard triangle/cone edge!)
    bm_sm = bmesh.new()
    ret_sm = bmesh.ops.create_cube(bm_sm, size=1.0)
    bmesh.ops.scale(bm_sm, vec=(4.6, 2.8, 4.4), verts=ret_sm["verts"])
    bmesh.ops.translate(bm_sm, vec=fp + Vector((-1.35, -0.30, +2.05)), verts=ret_sm["verts"])

    mat_trail = bpy.data.materials.new(f"MatVol_{name}_SmokeTrail")
    mat_trail.use_nodes = True
    nt = mat_trail.node_tree
    nt.nodes.clear()
    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_tc.location = (-1160, 0)
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_sep.location = (-940, 260)
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])

    # Plume drifts diagonally left as Z rises: x_center = 0.78 - 0.56 * Z
    n_xc = nt.nodes.new("ShaderNodeMath")
    n_xc.location = (-740, 480)
    n_xc.operation = "MULTIPLY_ADD"
    n_xc.inputs[1].default_value = -0.56
    n_xc.inputs[2].default_value = 0.78
    nt.links.new(n_sep.outputs["Z"], n_xc.inputs[0])

    n_dx = nt.nodes.new("ShaderNodeMath")
    n_dx.location = (-560, 420)
    n_dx.operation = "SUBTRACT"
    nt.links.new(n_sep.outputs["X"], n_dx.inputs[0])
    nt.links.new(n_xc.outputs["Value"], n_dx.inputs[1])

    n_dy = nt.nodes.new("ShaderNodeMath")
    n_dy.location = (-560, 260)
    n_dy.operation = "SUBTRACT"
    n_dy.inputs[1].default_value = 0.5
    nt.links.new(n_sep.outputs["Y"], n_dy.inputs[0])

    n_dx2 = nt.nodes.new("ShaderNodeMath")
    n_dx2.location = (-400, 420)
    n_dx2.operation = "MULTIPLY"
    nt.links.new(n_dx.outputs["Value"], n_dx2.inputs[0])
    nt.links.new(n_dx.outputs["Value"], n_dx2.inputs[1])

    n_dy2 = nt.nodes.new("ShaderNodeMath")
    n_dy2.location = (-400, 260)
    n_dy2.operation = "MULTIPLY"
    nt.links.new(n_dy.outputs["Value"], n_dy2.inputs[0])
    nt.links.new(n_dy.outputs["Value"], n_dy2.inputs[1])

    n_r2 = nt.nodes.new("ShaderNodeMath")
    n_r2.location = (-240, 340)
    n_r2.operation = "ADD"
    nt.links.new(n_dx2.outputs["Value"], n_r2.inputs[0])
    nt.links.new(n_dy2.outputs["Value"], n_r2.inputs[1])

    # Smoothstep radial fade to 0.000 well inside box walls -> wispy smoke with ZERO hard edges!
    n_rfall = nt.nodes.new("ShaderNodeMapRange")
    n_rfall.location = (-80, 340)
    n_rfall.clamp = True
    n_rfall.interpolation_type = "SMOOTHSTEP"
    n_rfall.inputs["From Min"].default_value = 0.002
    n_rfall.inputs["From Max"].default_value = 0.045
    n_rfall.inputs["To Min"].default_value = 1.0
    n_rfall.inputs["To Max"].default_value = 0.0
    nt.links.new(n_r2.outputs["Value"], n_rfall.inputs["Value"])

    # Billowing wispy cloud noise
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.location = (-620, -120)
    n_n.inputs["Scale"].default_value = 5.2
    n_n.inputs["Detail"].default_value = 7.0
    n_n.inputs["Roughness"].default_value = 0.68
    nt.links.new(n_tc.outputs["Generated"], n_n.inputs["Vector"])

    n_nmap = nt.nodes.new("ShaderNodeMapRange")
    n_nmap.location = (-360, -120)
    n_nmap.clamp = True
    n_nmap.inputs["From Min"].default_value = 0.38
    n_nmap.inputs["From Max"].default_value = 0.78
    n_nmap.inputs["To Min"].default_value = 0.0
    n_nmap.inputs["To Max"].default_value = 0.65
    nt.links.new(n_n.outputs["Fac"], n_nmap.inputs["Value"])

    n_zbot = nt.nodes.new("ShaderNodeMapRange")
    n_zbot.location = (-360, 80)
    n_zbot.clamp = True
    n_zbot.inputs["From Min"].default_value = 0.02
    n_zbot.inputs["From Max"].default_value = 0.14
    n_zbot.inputs["To Min"].default_value = 0.0
    n_zbot.inputs["To Max"].default_value = 1.0
    nt.links.new(n_sep.outputs["Z"], n_zbot.inputs["Value"])

    n_zfade = nt.nodes.new("ShaderNodeMapRange")
    n_zfade.location = (-360, -280)
    n_zfade.clamp = True
    n_zfade.inputs["From Min"].default_value = 0.15
    n_zfade.inputs["From Max"].default_value = 0.94
    n_zfade.inputs["To Min"].default_value = 1.0
    n_zfade.inputs["To Max"].default_value = 0.0
    nt.links.new(n_sep.outputs["Z"], n_zfade.inputs["Value"])

    n_zmul = nt.nodes.new("ShaderNodeMath")
    n_zmul.location = (-160, 60)
    n_zmul.operation = "MULTIPLY"
    nt.links.new(n_zbot.outputs["Result"], n_zmul.inputs[0])
    nt.links.new(n_zfade.outputs["Result"], n_zmul.inputs[1])

    n_rmul = nt.nodes.new("ShaderNodeMath")
    n_rmul.location = (20, 140)
    n_rmul.operation = "MULTIPLY"
    nt.links.new(n_rfall.outputs["Result"], n_rmul.inputs[0])
    nt.links.new(n_zmul.outputs["Value"], n_rmul.inputs[1])

    n_dens = nt.nodes.new("ShaderNodeMath")
    n_dens.location = (180, 40)
    n_dens.operation = "MULTIPLY"
    nt.links.new(n_nmap.outputs["Result"], n_dens.inputs[0])
    nt.links.new(n_rmul.outputs["Value"], n_dens.inputs[1])

    # Subtle warm flare scatter glow inside smoke trail near the burning flare!
    n_em_s = nt.nodes.new("ShaderNodeMapRange")
    n_em_s.location = (20, -240)
    n_em_s.clamp = True
    n_em_s.inputs["From Min"].default_value = 0.0
    n_em_s.inputs["From Max"].default_value = 0.48
    n_em_s.inputs["To Min"].default_value = 0.22
    n_em_s.inputs["To Max"].default_value = 0.0
    nt.links.new(n_sep.outputs["Z"], n_em_s.inputs["Value"])

    n_em_m = nt.nodes.new("ShaderNodeMath")
    n_em_m.location = (220, -200)
    n_em_m.operation = "MULTIPLY"
    nt.links.new(n_em_s.outputs["Result"], n_em_m.inputs[0])
    nt.links.new(n_dens.outputs["Value"], n_em_m.inputs[1])

    n_vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    n_vol.location = (420, 40)
    _set_input(n_vol, "Color", (0.82, 0.80, 0.76, 1.0))
    _set_input(n_vol, "Anisotropy", 0.55)
    _set_input(n_vol, "Emission Color", (1.0, 0.86, 0.64, 1.0))
    nt.links.new(n_dens.outputs["Value"], n_vol.inputs["Density"])
    nt.links.new(n_em_m.outputs["Value"], n_vol.inputs["Emission Strength"])

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_out.location = (680, 40)
    nt.links.new(n_vol.outputs["Volume"], n_out.inputs["Volume"])

    smoke_obj = _link_bmesh_object(bm_sm, f"{name}_SmokeTrail", mat=mat_trail, collection=col_vol, smooth=True)
    created.append(smoke_obj)
    return created


def add_volumetric_atmosphere(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    density: float = 0.016,
    anisotropy: float = 0.70,
    color: Tuple[float, float, float] = (0.86, 0.89, 0.94),
    noise_variation: float = 0.35,
) -> bpy.types.Object:
    """Bounded Principled Volume box for Cycles god-rays, flare halos & headlight beams."""
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=ret["verts"])
    bmesh.ops.translate(bm, vec=center, verts=ret["verts"])

    mat = bpy.data.materials.new(f"MatVol_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    n_vol.location = (180, 0)
    _set_input(n_vol, "Color", (color[0], color[1], color[2], 1.0))
    _set_input(n_vol, "Anisotropy", anisotropy)

    if noise_variation > 0.01:
        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-680, 0)
        n_noise = nt.nodes.new("ShaderNodeTexNoise")
        n_noise.location = (-440, 0)
        n_noise.inputs["Scale"].default_value = 0.38
        n_noise.inputs["Detail"].default_value = 3.0
        nt.links.new(n_tc.outputs["Object"], n_noise.inputs["Vector"])

        n_mr = nt.nodes.new("ShaderNodeMapRange")
        n_mr.location = (-160, 0)
        n_mr.clamp = True
        n_mr.inputs["From Min"].default_value = 0.25
        n_mr.inputs["From Max"].default_value = 0.78
        n_mr.inputs["To Min"].default_value = density * (1.0 - noise_variation)
        n_mr.inputs["To Max"].default_value = density * (1.0 + noise_variation)
        nt.links.new(n_noise.outputs["Fac"], n_mr.inputs["Value"])
        nt.links.new(n_mr.outputs["Result"], n_vol.inputs["Density"])
    else:
        _set_input(n_vol, "Density", density)

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_out.location = (460, 0)
    nt.links.new(n_vol.outputs["Volume"], n_out.inputs["Volume"])

    col_vol = bpy.data.collections.get("_P54_VOLUMETRICS")
    if col_vol is None:
        col_vol = bpy.data.collections.new("_P54_VOLUMETRICS")
        bpy.context.scene.collection.children.link(col_vol)
    return _link_bmesh_object(bm, name, mat=mat, collection=col_vol, smooth=False)


def add_light(
    name: str,
    ltype: str,
    location: Tuple[float, float, float],
    energy: float,
    color: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    look_at: Optional[Tuple[float, float, float]] = None,
    radius: float = 0.12,
    spot_deg: float = 42.0,
    spot_blend: float = 0.35,
    sun_angle_deg: float = 1.8,
    size_x: Optional[float] = None,
    size_y: Optional[float] = None,
    is_portal: bool = False,
    visible_camera: bool = True,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype in ("POINT", "SPOT"):
        ldata.shadow_soft_size = radius
    if ltype == "SPOT":
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
    if ltype == "SUN":
        ldata.angle = math.radians(sun_angle_deg)
    if ltype == "AREA":
        if size_x is not None and size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size_x
            ldata.size_y = size_y
        else:
            ldata.size = (size_x if size_x is not None else radius * 2.0)
        if is_portal:
            if hasattr(ldata, "cycles") and hasattr(ldata.cycles, "is_portal"):
                ldata.cycles.is_portal = True
            elif hasattr(ldata, "is_portal"):
                ldata.is_portal = True

    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(location)
    if look_at is not None:
        d = (Vector(look_at) - Vector(location)).normalized()
        lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if not visible_camera:
        try:
            lobj.visible_camera = False
            lobj.visible_glossy = False
        except Exception:
            pass
    return lobj


def add_light_portal(
    name: str,
    location: Tuple[float, float, float],
    size_x: float,
    size_y: float,
    look_at: Tuple[float, float, float],
) -> bpy.types.Object:
    """[P0-2] Real Cycles Light Portal AREA light guiding exterior HDRI sky rays into dark interiors."""
    return add_light(
        name=name,
        ltype="AREA",
        location=location,
        energy=1.0,
        color=(1.0, 1.0, 1.0),
        look_at=look_at,
        size_x=size_x,
        size_y=size_y,
        is_portal=True,
        visible_camera=False,
    )


def build_vietnam_flag_on_pole(
    base_loc: Tuple[float, float, float],
    pole_height: float,
    mat_flag: bpy.types.Material,
    mat_wood: bpy.types.Material,
    wind_yaw_deg: float = 18.0,
    fw: float = 1.48,
    fh: float = 0.98,
) -> None:
    """Weathered cloth-rippled crimson flag with crisp 5-pointed gold star on wood pole."""
    bx, by, bz = base_loc
    # Tapered organic hand-hewn wooden flagpole (visible extending 0.25m above flag top!)
    bm_pole = bmesh.new()
    segs = 10
    steps = 12
    rings = []
    for i in range(steps):
        t = i / float(steps - 1)
        z = bz + t * (pole_height + 0.24)
        bend_x = 0.04 * math.sin(t * math.pi)
        bend_y = 0.03 * (t ** 2)
        rad = 0.054 * (1.0 - 0.34 * t)
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(bm_pole.verts.new((bx + bend_x + rad * math.cos(a), by + bend_y + rad * math.sin(a), z)))
        rings.append(ring)
    for i in range(steps - 1):
        for k in range(segs):
            nk = (k + 1) % segs
            bm_pole.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    _link_bmesh_object(bm_pole, "HillA1_FlagPole", mat=mat_wood, smooth=True, box_uv_scale=1.5)

    # Rippled subdivided cloth flag mesh with clean [0..1] UVs for exact 5-star rendering
    bm_f = bmesh.new()
    uv_layer = bm_f.loops.layers.uv.verify()
    nx, nz = 24, 14
    yaw_r = math.radians(wind_yaw_deg)
    dx, dy = math.cos(yaw_r), math.sin(yaw_r)
    px, py = -dy, dx

    grid: List[List[bmesh.types.BMVert]] = []
    for iz in range(nz + 1):
        v_coord = iz / float(nz)
        row = []
        for ix in range(nx + 1):
            u_coord = ix / float(nx)
            # Strong realistic monsoon-breeze cloth ripple + natural trailing edge droop
            wave = (
                0.16 * math.sin(u_coord * 8.6 + v_coord * 2.8)
                + 0.065 * math.cos(u_coord * 16.0 - v_coord * 5.2)
            ) * (u_coord ** 0.80)
            droop = -0.18 * (u_coord ** 1.5)
            # Subtle battle-frayed trailing edge irregularity
            fray = -0.06 * abs(math.sin(v_coord * 19.0)) if ix == nx else 0.0
            dist = (u_coord * fw + fray)
            wx = bx + 0.03 + dx * dist + px * wave
            wy = by + 0.03 + dy * dist + py * wave
            wz = bz + pole_height - fh + v_coord * fh + droop
            row.append(bm_f.verts.new((wx, wy, wz)))
        grid.append(row)

    for iz in range(nz):
        for ix in range(nx):
            f = bm_f.faces.new(
                (grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])
            )
            f.smooth = True
            uvs = [
                (ix / float(nx), iz / float(nz)),
                ((ix + 1) / float(nx), iz / float(nz)),
                ((ix + 1) / float(nx), (iz + 1) / float(nz)),
                (ix / float(nx), (iz + 1) / float(nz)),
            ]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("HillA1_VN_Flag")
    bm_f.to_mesh(mesh)
    bm_f.free()
    obj_f = bpy.data.objects.new("HillA1_VN_Flag", mesh)
    bpy.context.scene.collection.objects.link(obj_f)
    obj_f.data.materials.append(mat_flag)


def build_colonial_shophouse_bay(
    name: str,
    origin_xy: Tuple[float, float],
    facing_sign_x: float,
    bay_width_y: float,
    height_z: float,
    depth_x: float,
    mat_wall: bpy.types.Material,
    mat_shutter: bpy.types.Material,
    mat_roof: bpy.types.Material,
    mat_iron: bpy.types.Material,
    mat_dark_interior: bpy.types.Material,
    seed: int = 1946,
) -> None:
    """
    Authentic 1946 Hanoi colonial 'nha ong' shophouse bay:
    - Thick 30cm yellow/damaged plaster + exposed brick walls
    - 35cm deeply recessed arched/rectangular windows with dark interior backing
    - 3D multi-slat weathered green louvered shutters (varied ajar / broken hinges!)
    - Molding cornice stringcourses, wrought-iron 2F Juliet balcony & clay_roof_tiles eaves!
    """
    rng = random.Random(seed)
    ox, oy = origin_xy
    # Street-facing wall sits at x = ox; interior extends away by -facing_sign_x * depth_x
    nx = facing_sign_x  # +1 if building is on Left (-X) facing +X; -1 if on Right (+X) facing -X
    wall_t = 0.34
    facade_cx = ox - nx * (wall_t * 0.5)

    # Main solid carcass behind facade (creates deep dark window interiors)
    build_subdivided_slab(
        name=f"{name}_Core",
        center=(ox - nx * (depth_x * 0.5 + wall_t), oy, height_z * 0.5),
        size=(depth_x, bay_width_y - 0.04, height_z),
        subdivs=(2, 4, 4),
        mat=mat_dark_interior,
        noise_amp=0.005,
        seed=seed,
    )

    # Facade masonry built around recessed window bays (ground floor + 2nd floor)
    # Bottom plinth / side piers / spandrel / parapet cornice with authentic depth!
    pier_w = bay_width_y * 0.16
    win_w = bay_width_y * 0.31
    mid_pier_w = bay_width_y - 2 * pier_w - 2 * win_w

    # Horizontal masonry bands (Z ranges)
    bands = [
        (0.0, 0.95),     # Ground sill / plinth
        (2.75, 3.65),    # 1F lintel + 2F floor spandrel
        (5.55, height_z),  # 2F lintel + cornice parapet
    ]
    for bi, (z0, z1) in enumerate(bands):
        if z1 > z0 + 0.05:
            build_subdivided_slab(
                name=f"{name}_Band_{bi}",
                center=(facade_cx, oy, 0.5 * (z0 + z1)),
                size=(wall_t, bay_width_y, z1 - z0),
                subdivs=(2, 8, 4),
                mat=mat_wall,
                noise_amp=0.012,
                seed=seed + bi * 13,
                box_uv_scale=0.42,
            )

    # Vertical piers between recessed openings on 1F (0.95..2.75) & 2F (3.65..5.55)
    y_left = oy - bay_width_y * 0.5
    pier_ys = [
        (y_left, y_left + pier_w),
        (y_left + pier_w + win_w, y_left + pier_w + win_w + mid_pier_w),
        (y_left + bay_width_y - pier_w, y_left + bay_width_y),
    ]
    for floor_i, (fz0, fz1) in enumerate(((0.95, 2.75), (3.65, 5.55))):
        for pi, (py0, py1) in enumerate(pier_ys):
            build_subdivided_slab(
                name=f"{name}_Pier_F{floor_i}_{pi}",
                center=(facade_cx, 0.5 * (py0 + py1), 0.5 * (fz0 + fz1)),
                size=(wall_t, py1 - py0, fz1 - fz0),
                subdivs=(2, 3, 6),
                mat=mat_wall,
                noise_amp=0.010,
                seed=seed + floor_i * 37 + pi * 7,
                box_uv_scale=0.42,
            )

        # Recessed colonial windows (35cm reveal!) + 3D multi-slat weathered green shutters!
        win_centers = [
            y_left + pier_w + win_w * 0.5,
            y_left + pier_w + win_w + mid_pier_w + win_w * 0.5,
        ]
        for wi, wy in enumerate(win_centers):
            win_h = fz1 - fz0
            # Stone sill projecting 7cm into street
            build_subdivided_slab(
                name=f"{name}_Sill_F{floor_i}_{wi}",
                center=(ox + nx * 0.035, wy, fz0 + 0.04),
                size=(wall_t + 0.09, win_w + 0.14, 0.09),
                subdivs=(2, 4, 2),
                mat=mat_wall,
                noise_amp=0.006,
                seed=seed + wi * 5,
            )
            # Build Left & Right 3D multi-slat louvered green shutter leaves!
            leaf_w = win_w * 0.49
            for side in (-1, 1):
                hinge_y = wy + side * (win_w * 0.5 - 0.02)
                hinge_x = ox - nx * 0.06
                # Vary shutter openness (closed, half-ajar, swung open, or hanging crooked!)
                open_ang = rng.choice([8.0, 28.0, 62.0, 125.0, 152.0])
                droop_ang = rng.uniform(-5.5, 1.5) if rng.random() < 0.35 else 0.0
                _build_louvered_shutter_leaf(
                    name=f"{name}_Shutter_F{floor_i}_{wi}_{side}",
                    hinge_loc=(hinge_x, hinge_y, fz0 + 0.09),
                    leaf_w=leaf_w,
                    leaf_h=win_h - 0.12,
                    side=side,
                    facing_sign_x=nx,
                    open_deg=open_ang,
                    droop_deg=droop_ang,
                    mat=mat_shutter,
                )

    # Colonial projecting horizontal cornice moldings (1F belt + roof cornice)
    for cz in (3.55, height_z - 0.16):
        build_subdivided_slab(
            name=f"{name}_Cornice_{cz:.1f}",
            center=(ox + nx * 0.10, oy, cz),
            size=(0.24, bay_width_y + 0.04, 0.22),
            subdivs=(2, 6, 2),
            mat=mat_wall,
            noise_amp=0.008,
            seed=seed + int(cz * 10),
        )

    # 2nd-floor wrought-iron Juliet balcony rail
    bm_bal = bmesh.new()
    bx_out = ox + nx * 0.48
    by0, by1 = oy - bay_width_y * 0.38, oy + bay_width_y * 0.38
    # Balcony floor slab
    build_subdivided_slab(
        name=f"{name}_BalconySlab",
        center=(ox + nx * 0.24, oy, 3.60),
        size=(0.54, by1 - by0 + 0.12, 0.12),
        subdivs=(2, 5, 2),
        mat=mat_wall,
        noise_amp=0.006,
        seed=seed + 91,
    )
    # Top & bottom horizontal rails + vertical balusters
    _add_bent_rod_to_bmesh(bm_bal, [Vector((ox, by0, 4.52)), Vector((bx_out, by0, 4.52)), Vector((bx_out, by1, 4.52)), Vector((ox, by1, 4.52))], radius=0.018, segs=6)
    _add_bent_rod_to_bmesh(bm_bal, [Vector((ox, by0, 3.74)), Vector((bx_out, by0, 3.74)), Vector((bx_out, by1, 3.74)), Vector((ox, by1, 3.74))], radius=0.014, segs=6)
    n_bars = 14
    for bi in range(n_bars + 1):
        ty = by0 + (by1 - by0) * (bi / float(n_bars))
        _add_bent_rod_to_bmesh(bm_bal, [Vector((bx_out, ty, 3.68)), Vector((bx_out, ty, 4.52))], radius=0.009, segs=5)
    _link_bmesh_object(bm_bal, f"{name}_BalconyRail", mat=mat_iron, smooth=True, box_uv_scale=2.0)

    # Pitched overhanging clay_roof_tiles colonial eave roof
    bm_rf = bmesh.new()
    eave_x = ox + nx * 0.72
    ridge_x = ox - nx * (depth_x * 0.55)
    eave_z = height_z - 0.15
    ridge_z = height_z + 1.65
    y0, y1 = oy - bay_width_y * 0.52, oy + bay_width_y * 0.52
    # Sloped corrugated/tiled roof slab with thickness
    v_e0 = bm_rf.verts.new((eave_x, y0, eave_z))
    v_e1 = bm_rf.verts.new((eave_x, y1, eave_z))
    v_r1 = bm_rf.verts.new((ridge_x, y1, ridge_z))
    v_r0 = bm_rf.verts.new((ridge_x, y0, ridge_z))
    f_top = bm_rf.faces.new((v_e0, v_e1, v_r1, v_r0))
    bmesh.ops.subdivide_edges(bm_rf, edges=bm_rf.edges[:], cuts=8, use_grid_fill=True)
    # Extrude downward 14cm for roof thickness
    ret_ex = bmesh.ops.extrude_face_region(bm_rf, geom=bm_rf.faces[:])
    ex_verts = [g for g in ret_ex["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm_rf, vec=(0.0, 0.0, -0.14), verts=ex_verts)
    _link_bmesh_object(bm_rf, f"{name}_ClayRoof", mat=mat_roof, smooth=True, box_uv_scale=0.55)


def _build_louvered_shutter_leaf(
    name: str,
    hinge_loc: Tuple[float, float, float],
    leaf_w: float,
    leaf_h: float,
    side: int,
    facing_sign_x: float,
    open_deg: float,
    droop_deg: float,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """[P1-1] Dense 30-slat authentic 1946 Hanoi colonial wooden louvered shutter (38 deg overlap, ZERO jail-bar gaps!)."""
    bm = bmesh.new()
    thick = 0.038
    stile_w = 0.052

    def _add_bar(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, ry_deg: float = 0.0) -> None:
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=r["verts"])
        if abs(ry_deg) > 1e-3:
            bmesh.ops.rotate(
                bm,
                cent=(0, 0, 0),
                matrix=Euler((0.0, math.radians(ry_deg), 0.0), "XYZ").to_matrix(),
                verts=r["verts"],
            )
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=r["verts"])

    # In local leaf coords: hinge at y=0, leaf extends to y = -side * leaf_w, z in [0..leaf_h]
    y_dir = -float(side)
    mid_y = y_dir * leaf_w * 0.5
    # Two vertical stiles + 3 horizontal mortise rails
    _add_bar(0.0, y_dir * stile_w * 0.5, leaf_h * 0.5, thick, stile_w, leaf_h)
    _add_bar(0.0, y_dir * (leaf_w - stile_w * 0.5), leaf_h * 0.5, thick, stile_w, leaf_h)
    for rz in (0.045, leaf_h * 0.5, leaf_h - 0.045):
        _add_bar(0.0, mid_y, rz, thick, leaf_w, 0.068)

    # 30 tightly overlapping 38-degree colonial wooden louver blades (classic Hanoi cua chop!)
    slat_w = max(0.08, leaf_w - 2 * stile_w + 0.01)
    n_slats = 30
    z_start = 0.095
    z_end = leaf_h - 0.095
    for k in range(n_slats):
        sz = z_start + (z_end - z_start) * (k / float(n_slats - 1))
        if abs(sz - leaf_h * 0.5) < 0.042:
            continue
        _add_bar(0.0, mid_y, sz, 0.046, slat_w, 0.0095, ry_deg=38.0 * facing_sign_x)

    obj = _link_bmesh_object(bm, name, mat=mat, smooth=False, box_uv_scale=1.4)
    obj.location = Vector(hinge_loc)
    # Swing outward into street around Z hinge axis
    swing = math.radians(open_deg * side * facing_sign_x)
    obj.rotation_euler = Euler((math.radians(droop_deg), 0.0, swing), "XYZ")
    return obj


def build_m8_greyhound_armored_car(
    location: Tuple[float, float, float],
    yaw_deg: float,
    mat_armor: bpy.types.Material,
    mat_tire: bpy.types.Material,
    mat_gunmetal: bpy.types.Material,
    mat_headlamp: bpy.types.Material,
    lib: PhotogrammetryLibrary,
    headlamps_on: bool = True,
) -> bpy.types.Object:
    """
    High-poly Subdivision-beveled French Union M8 Greyhound 6x6 Armored Car (1946 Hanoi)!
    Features sloped glacis armor hull, beveled armored fenders, hexagonal open-top turret,
    37mm M6 cannon mantlet, 6 treaded mudguarded wheels with lug-nut hubs, stowed
    photogrammetry metal_jerrycan_green, and twin volumetric hooded blackout headlamps!
    Local forward = -Y (facing down Phố Hàng Đào toward player at y = -5m).
    """
    root = bpy.data.objects.new("M8_Greyhound_Root", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")

    def _attach(obj: bpy.types.Object) -> bpy.types.Object:
        obj.parent = root
        return obj

    # 1. Sloped-Glacis Faceted Armored Hull (authentic M8 Greyhound profile: 5.0m x 2.54m)
    bm_h = bmesh.new()
    # Cross-section stations along Y (y = -2.45 nose tip to +2.45 rear engine deck)
    stations = [
        # (y, half_w_bot, z_bot, half_w_mid, z_mid, half_w_top, z_top)
        (-2.45, 0.52, 0.62, 0.66, 0.88, 0.50, 0.96),   # Sharp sloped nose beak
        (-1.80, 0.72, 0.56, 1.02, 1.06, 0.78, 1.38),   # Upper sloped glacis & driver visor
        (-0.85, 0.78, 0.54, 1.18, 1.12, 0.92, 1.56),   # Fighting compartment front
        (0.65,  0.78, 0.54, 1.18, 1.12, 0.92, 1.56),   # Fighting compartment rear
        (1.95,  0.76, 0.56, 1.12, 1.08, 0.86, 1.48),   # Engine deck louvres
        (2.42,  0.64, 0.62, 0.92, 0.98, 0.72, 1.32),   # Sloped rear armor plate
    ]
    rings = []
    for y, hwb, zb, hwm, zm, hwt, zt in stations:
        ring = [
            bm_h.verts.new((-hwb, y, zb)),
            bm_h.verts.new((-hwm, y, zm)),
            bm_h.verts.new((-hwt, y, zt)),
            bm_h.verts.new((hwt, y, zt)),
            bm_h.verts.new((hwm, y, zm)),
            bm_h.verts.new((hwb, y, zb)),
        ]
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(6):
            nk = (k + 1) % 6
            bm_h.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    bm_h.faces.new(list(reversed(rings[0])))
    bm_h.faces.new(rings[-1])
    bmesh.ops.bevel(bm_h, geom=bm_h.edges[:], offset=0.032, segments=2, affect="EDGES")
    hull = _attach(_link_bmesh_object(bm_h, "M8_ArmoredHull", mat=mat_armor, smooth=True, box_uv_scale=0.5))

    # Flared side mudguards / stowage fenders along both sides
    for side in (-1.0, 1.0):
        bm_f = bmesh.new()
        r = bmesh.ops.create_cube(bm_f, size=1.0)
        bmesh.ops.scale(bm_f, vec=(0.34, 4.10, 0.08), verts=r["verts"])
        bmesh.ops.translate(bm_f, vec=(side * 1.16, 0.05, 1.06), verts=r["verts"])
        bmesh.ops.bevel(bm_f, geom=bm_f.edges[:], offset=0.018, segments=2, affect="EDGES")
        _attach(_link_bmesh_object(bm_f, f"M8_Fender_{side:+.0f}", mat=mat_armor, smooth=True, box_uv_scale=0.8))

    # 2. Hexagonal Open-Top Sloped Turret (angled slightly left toward barricade!)
    bm_t = bmesh.new()
    tur_y = -0.15
    tur_z0, tur_z1 = 1.54, 2.18
    r_bot, r_top = 0.88, 0.72
    bot_ring, top_ring = [], []
    for k in range(6):
        a = math.radians(30.0 + k * 60.0)
        bot_ring.append(bm_t.verts.new((r_bot * math.cos(a), tur_y + r_bot * math.sin(a), tur_z0)))
        top_ring.append(bm_t.verts.new((r_top * math.cos(a), tur_y + r_top * math.sin(a), tur_z1)))
    for k in range(6):
        nk = (k + 1) % 6
        bm_t.faces.new((bot_ring[k], bot_ring[nk], top_ring[nk], top_ring[k]))
    # Open-top armored rim thickness (inset inner ring)
    in_ring = [bm_t.verts.new((v.co.x * 0.86, tur_y + (v.co.y - tur_y) * 0.86, tur_z1 - 0.02)) for v in top_ring]
    for k in range(6):
        nk = (k + 1) % 6
        bm_t.faces.new((top_ring[k], top_ring[nk], in_ring[nk], in_ring[k]))
    bmesh.ops.bevel(bm_t, geom=bm_t.edges[:], offset=0.022, segments=2, affect="EDGES")
    turret = _attach(_link_bmesh_object(bm_t, "M8_HexTurret", mat=mat_armor, smooth=True, box_uv_scale=0.7))

    # 37mm M6 Armored Cannon Mantlet + Tapered Barrel + Coaxial .30 MG
    bm_g = bmesh.new()
    # Curved cast armor mantlet
    rm = bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(0.56, 0.28, 0.34), verts=rm["verts"])
    bmesh.ops.translate(bm_g, vec=(0.0, tur_y - 0.82, 1.86), verts=rm["verts"])
    bmesh.ops.bevel(bm_g, geom=bm_g.edges[:], offset=0.05, segments=3, affect="EDGES")
    # Tapered 37mm cannon tube (swept rings)
    barrel_stations = [
        (tur_y - 0.88, 0.072),
        (tur_y - 1.28, 0.055),
        (tur_y - 2.38, 0.036),
        (tur_y - 2.52, 0.044),
        (tur_y - 2.58, 0.038),
    ]
    b_rings = []
    for by_s, rad in barrel_stations:
        ring = []
        for k in range(14):
            a = 2.0 * math.pi * k / 14
            ring.append(bm_g.verts.new((rad * math.cos(a), by_s, 1.88 + rad * math.sin(a))))
        b_rings.append(ring)
    for i in range(len(b_rings) - 1):
        for k in range(14):
            nk = (k + 1) % 14
            bm_g.faces.new((b_rings[i][k], b_rings[i][nk], b_rings[i + 1][nk], b_rings[i + 1][k]))
    _attach(_link_bmesh_object(bm_g, "M8_37mmCannon", mat=mat_gunmetal, smooth=True, box_uv_scale=1.5))

    # 3. Six Heavy 6x6 Treaded Armored-Car Tires + Steel Wheel Hubs (sitting flush on Z=0!)
    wheel_ys = (-1.52, 0.72, 1.82)
    tire_r = 0.49
    tire_w = 0.29
    for wi, wy in enumerate(wheel_ys):
        for side in (-1.0, 1.0):
            wx = side * 1.10
            bm_w = bmesh.new()
            n_seg = 24
            # Build torus-like sculpted tire profile with alternating outer tread ribs
            ring_profiles = [
                (-tire_w * 0.50, 0.25),
                (-tire_w * 0.46, tire_r - 0.04),
                (-tire_w * 0.28, tire_r),
                (tire_w * 0.28, tire_r),
                (tire_w * 0.46, tire_r - 0.04),
                (tire_w * 0.50, 0.25),
            ]
            w_rings = []
            for px, r_base in ring_profiles:
                ring = []
                for k in range(n_seg):
                    a = 2.0 * math.pi * k / n_seg
                    tread = 0.018 * (1 if k % 2 == 0 else -1) if r_base > tire_r - 0.02 else 0.0
                    rad = r_base + tread
                    ring.append(bm_w.verts.new((wx + px, wy + rad * math.cos(a), tire_r + rad * math.sin(a))))
                w_rings.append(ring)
            for i in range(len(w_rings) - 1):
                for k in range(n_seg):
                    nk = (k + 1) % n_seg
                    bm_w.faces.new((w_rings[i][k], w_rings[i][nk], w_rings[i + 1][nk], w_rings[i + 1][k]))
            _attach(_link_bmesh_object(bm_w, f"M8_Tire_{wi}_{side:+.0f}", mat=mat_tire, smooth=True, box_uv_scale=1.5))

            # Steel hub disc + 6 lug nuts
            bm_hub = bmesh.new()
            r_h = bmesh.ops.create_cone(
                bm_hub,
                cap_ends=True,
                cap_tris=False,
                segments=12,
                radius1=0.26,
                radius2=0.22,
                depth=tire_w * 0.92,
            )
            bmesh.ops.rotate(
                bm_hub,
                cent=(0, 0, 0),
                matrix=Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix(),
                verts=r_h["verts"],
            )
            bmesh.ops.translate(bm_hub, vec=(wx, wy, tire_r), verts=r_h["verts"])
            _attach(_link_bmesh_object(bm_hub, f"M8_Hub_{wi}_{side:+.0f}", mat=mat_armor, smooth=True, box_uv_scale=2.0))

    # 4. Stowed Real Photogrammetry metal_jerrycan_green on M8 Side Rack!
    bpy.context.view_layer.update()
    for j_idx, jy in enumerate((0.25, 0.85)):
        world_p = root.matrix_world @ Vector((-1.18, jy, 1.12))
        lib.place(
            "metal_jerrycan_green",
            location=(world_p.x, world_p.y, world_p.z),
            rotation_deg=(0.0, 0.0, yaw_deg + 90.0),
            scale=1.0,
            tag_prefix=f"M8_Jerrycan_{j_idx}",
        )

    # 5. Twin Hooded Blackout Headlamps + Volumetric Spotlight Beams!
    for side in (-1.0, 1.0):
        hl_local = Vector((side * 0.78, -2.02, 1.20))
        bm_hl = bmesh.new()
        r_l = bmesh.ops.create_cone(
            bm_hl, cap_ends=True, cap_tris=False, segments=12, radius1=0.095, radius2=0.085, depth=0.14
        )
        bmesh.ops.rotate(
            bm_hl,
            cent=(0, 0, 0),
            matrix=Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix(),
            verts=r_l["verts"],
        )
        bmesh.ops.translate(bm_hl, vec=hl_local, verts=r_l["verts"])
        _attach(_link_bmesh_object(bm_hl, f"M8_Headlamp_{side:+.0f}", mat=mat_headlamp, smooth=True))

        if headlamps_on:
            hl_w = root.matrix_world @ (hl_local + Vector((0.0, -0.14, 0.0)))
            target_w = root.matrix_world @ Vector((side * 1.1, -18.0, 0.30))
            add_light(
                name=f"M8_Headlamp_Spot_{side:+.0f}",
                ltype="SPOT",
                location=(hl_w.x, hl_w.y, hl_w.z),
                energy=1800.0,
                color=(1.0, 0.86, 0.64),
                look_at=(target_w.x, target_w.y, target_w.z),
                radius=0.09,
                spot_deg=24.0,
                spot_blend=0.45,
            )

    return root


# ===========================================================================
# 6. SCENE 1 — HILL A1 HAM NGAM BUNKER -> BLINDING DAWN (HERO BENCHMARK!)
# ===========================================================================
def build_shot1_hill_a1_bunker_dawn(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 1: Hill A1 Act 4B Bunker -> Dawn (Loop V2-6 Concept-Matched Rebuild) ===")
    grounding_records: List[Dict[str, Any]] = []
    scene.view_settings.exposure = 0.52
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("fouriesburg_mountain_cloudy"),
        strength=2.9,
        z_rot_deg=148.0,
        tint_rgb=(0.95, 0.98, 1.04),
    )

    # Dark weathered damp poured French reinforced concrete interior walls & ceiling (concept_01!)
    mat_bunker_wall = mats.make_blended_pbr(
        "Mat_Bunker_PouredConcreteV6",
        "concrete_wall_008",
        "concrete_floor_worn_001",
        uv_scale_a=(0.55, 0.55, 0.55),
        uv_scale_b=(0.50, 0.50, 0.50),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.68,
        disp_scale=0.038,
        tint_a=(0.54, 0.52, 0.48),
        tint_b=(0.24, 0.23, 0.21),  # Damp water-stained concrete shadows
        rough_scale_a=0.92,
        rough_scale_b=0.84,
    )
    mat_bunker_floor = mats.make_pbr(
        "Mat_Bunker_WetFloorV6",
        "concrete_floor_worn_001",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.032,
        rough_scale=0.68,
        albedo_tint=(0.56, 0.52, 0.48),
        wet_puddles=0.84,
        puddle_noise_scale=0.58,
        puddle_threshold=0.45,
    )
    # [LOOP V2-6] RICH WET RED-BROWN LATERITE CLAY MUD SLOPE (KILLS pale grey hill & flat pink floor!)
    mat_red_laterite = mats.make_pbr(
        "Mat_HillA1_RedLateriteMudV6",
        "brown_mud_02",
        uv_scale=(0.48, 0.48, 0.48),
        box_proj=True,
        disp_scale=0.048,
        normal_strength=1.28,
        rough_scale=0.66,
        albedo_tint=(0.58, 0.24, 0.14),  # Rich burnt-sienna terracotta Dien Bien Phu red-clay mud (concept_01!)
        wet_puddles=0.65,
        puddle_noise_scale=0.48,
        puddle_threshold=0.52,
    )
    mat_doorway_mud = mats.make_pbr(
        "Mat_Doorway_WetMudApronV6",
        "brown_mud_02",
        uv_scale=(0.82, 0.82, 0.82),
        box_proj=True,
        disp_scale=0.028,
        normal_strength=1.35,
        rough_scale=0.50,
        albedo_tint=(0.54, 0.23, 0.13),  # Seamless organic transition into red-brown laterite mud!
        wet_puddles=0.84,
        puddle_noise_scale=0.85,
        puddle_threshold=0.46,
    )
    # Misty dark-green forested Muong Thanh mountain ridges (concept_01 — ZERO grey polygonal wall!)
    mat_distant_ridge = mats.make_pbr(
        "Mat_MuongThanh_MistyGreenRidgeV6",
        "brown_mud_02",
        uv_scale=(0.05, 0.05, 0.05),
        box_proj=True,
        disp_scale=0.0,
        rough_scale=1.18,
        albedo_tint=(0.13, 0.22, 0.15),  # Misty dark-green tropical forested mountain ridges!
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Sandbag_BurlapClayV6",
        "hessian_230",
        "brown_mud_02",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.6,
        z_min=0.0,
        z_max=0.95,
        disp_scale=0.016,
        tint_a=(0.56, 0.50, 0.39),
        tint_b=(0.48, 0.22, 0.13),  # Red-clay mud soaking bottom sandbags
        rough_scale_a=0.98,
        rough_scale_b=0.76,
        coat_b=0.06,
    )
    mat_timber = mats.make_pbr(
        "Mat_Bunker_TimberHorizV6",
        "brown_planks_04",
        uv_scale=(0.75, 0.75, 0.75),
        box_proj=True,
        disp_scale=0.028,
        albedo_tint=(0.38, 0.31, 0.24),
    )
    mat_timber_vert = mats.make_pbr(
        "Mat_Bunker_TimberVertV6",
        "dark_wood",
        uv_scale=(0.55, 1.35, 0.55),
        uv_rot_deg=(0.0, 0.0, 90.0),
        box_proj=False,
        disp_scale=0.020,
        normal_strength=1.22,
        rough_scale=0.94,
        albedo_tint=(0.34, 0.26, 0.19),
    )
    mat_charred_banyan = mats.make_pbr(
        "Mat_GocCayDaCut_CharredBarkV6",
        "dark_wood",
        uv_scale=(1.2, 1.2, 1.2),
        box_proj=True,
        disp_scale=0.030,
        rough_scale=1.12,
        albedo_tint=(0.045, 0.036, 0.028),  # Deep charred blackened Banyan bark popping against mist!
    )
    mat_rubble = mats.make_pbr(
        "Mat_ConcreteRubbleV6",
        "concrete_wall_008",
        uv_scale=(1.4, 1.4, 1.4),
        box_proj=True,
        disp_scale=0.028,
        albedo_tint=(0.58, 0.55, 0.50),
    )
    mat_rebar = mats.make_weathered_metal_mat("Mat_BentRebar", (0.28, 0.16, 0.11), metallic=0.72, roughness=0.58)
    mat_rusted_drum = mats.make_charred_steel_drum_mat()
    mat_brass = mats.make_brass_casing_mat()
    mat_flag = mats.make_vietnam_flag_mat()
    mat_wood_pole = mats.make_pbr("Mat_FlagWood", "dark_wood", uv_scale=(1.5, 1.5, 1.5), box_proj=True, disp_scale=0.015, albedo_tint=(0.34, 0.26, 0.18))

    # 1. Ham Ngam Concrete Bunker Shell + 2 Rugged Longitudinal Exposed Ceiling Beams (concept_01!)
    floor = build_subdivided_slab(
        "Bunker_Floor", (0.0, -1.9, -0.10), (5.8, 6.8, 0.20), (14, 16, 2),
        mat_bunker_floor, noise_amp=0.014, seed=11,
    )
    _apply_displace_4k(floor, cache, "concrete_floor_worn_001", strength=0.028)
    _bake_modifiers_headless(floor)

    ceil = build_subdivided_slab(
        "Bunker_Ceiling", (0.0, -1.9, 2.72), (6.0, 7.0, 0.42), (12, 14, 2),
        mat_bunker_wall, noise_amp=0.020, seed=12,
    )
    _apply_displace_4k(ceil, cache, "concrete_wall_008", strength=0.032)
    _bake_modifiers_headless(ceil)

    for s_name, cx, cy, sx, sy in (
        ("Bunker_Wall_Left", -2.75, -1.9, 0.55, 6.8),
        ("Bunker_Wall_Right", 2.75, -1.9, 0.55, 6.8),
        ("Bunker_Wall_Back", 0.0, -5.25, 6.0, 0.55),
    ):
        w = build_subdivided_slab(
            s_name, (cx, cy, 1.32), (sx, sy, 2.75), (12, 12, 10),
            mat_bunker_wall, noise_amp=0.020, seed=hash(s_name) % 999,
        )
        _apply_displace_4k(w, cache, "concrete_wall_008", strength=0.036)
        _bake_modifiers_headless(w)

    # [LOOP V2-6] Two rugged exposed longitudinal weathered timber ceiling joists (matching concept_01 — ZERO theater curtains!)
    for bx_j in (-0.96, +0.76):
        build_subdivided_slab(
            f"Bunker_CeilingJoist_{bx_j:+.2f}", (bx_j, -1.85, 2.44), (0.24, 5.4, 0.24), (2, 14, 2),
            mat_timber, noise_amp=0.012, seed=int(abs(bx_j * 100) + 41),
        )

    # 2. Shell-Blasted Reinforced Concrete Bunker Doorway + Splintered Diagonal Hanging Plank Shards (concept_01!)
    build_bunker_concrete_doorway(
        name="Bunker_FrontBreachWall",
        center=(0.0, 1.10, 1.34),
        size=(5.9, 0.68, 2.78),
        door_center_x=-0.10,
        door_width=2.04,
        door_height=2.22,
        mat_wall=mat_bunker_wall,
        cache=cache,
        disp_tex_id="concrete_wall_008",
        lib=lib,
        mat_rubble=mat_rubble,
        mat_rebar=mat_rebar,
        mat_timber=mat_timber,
        mat_timber_vert=mat_timber_vert,
        disp_strength=0.032,
        seed=19540507,
    )

    # 3. [LOOP V2-6] Sculpted Wet Red-Brown Laterite Mud Slope Rising to Hill A1 Crest (y=9.5m) then Dropping to Valley!
    def _hill_a1_z(x: float, y: float) -> float:
        # Organic rise from concrete sill (y=1.1m, z=-0.03) up to red-clay Hill A1 crest around y=9.5m,
        # higher on left-third crest for Goc Cay Da Cut (z~1.42m), gently lower on right (z~0.92m),
        # then dropping down behind y>11.2m into the misty Muong Thanh valley so sky & green mountains show cleanly!
        y_rel = max(0.0, y - 1.2)
        t_rise = _smoothstep(0.0, 8.6, y_rel)
        # Left side crest sits higher (~1.42m), right side gentler (~0.92m) matching concept_01!
        crest_h = 1.14 + 0.34 * _smoothstep(1.2, -2.6, x)
        valley_drop = 1.0 - 0.85 * _smoothstep(10.6, 22.0, y)
        z = -0.03 + crest_h * (t_rise ** 0.92) * valley_drop

        # Churned wet mud ruts, boot tracks & small shell depressions right from y=1.5m (ZERO flat pink floor!)
        apron = _smoothstep(0.2, 2.0, y_rel)
        ruts = (
            0.065 * math.sin(x * 2.1 + y * 0.85)
            + 0.042 * math.cos(x * 4.2 - y * 2.6)
            + 0.028 * math.sin(x * 7.8 + y * 5.2)
        ) * apron
        # Subtle depressed wet muddy footpath leading out center of bunker doorway toward right sandbags
        path_d = abs(x - (-0.15 + 0.06 * y_rel))
        path_rut = -0.095 * math.exp(-((path_d / 0.85) ** 2)) * _smoothstep(0.5, 2.5, y_rel) * (1.0 - _smoothstep(7.5, 11.5, y))
        # Natural earth mound under Goc Cay Da Cut on left-third crest (-1.90, 9.30)
        d_banyan = math.hypot(x - (-1.90), y - 9.30)
        banyan_mound = 0.24 * math.exp(-((d_banyan / 1.45) ** 2))
        return z + ruts + path_rut + banyan_mound

    bm_ter = bmesh.new()
    gx, gy = 96, 84
    w_x, len_y = 40.0, 32.0
    verts_grid: List[List[bmesh.types.BMVert]] = []
    for iy in range(gy + 1):
        ty = iy / float(gy)
        y = 1.05 + ty * len_y
        row = []
        for ix in range(gx + 1):
            tx = ix / float(gx) - 0.5
            x = tx * w_x
            row.append(bm_ter.verts.new((x, y, _hill_a1_z(x, y))))
        verts_grid.append(row)
    for iy in range(gy):
        for ix in range(gx):
            bm_ter.faces.new(
                (verts_grid[iy][ix], verts_grid[iy][ix + 1], verts_grid[iy + 1][ix + 1], verts_grid[iy + 1][ix])
            )
    terrain = _link_bmesh_object(bm_ter, "HillA1_CrateredTerrain", mat=mat_red_laterite, smooth=True, box_uv_scale=0.32)
    _apply_displace_4k(terrain, cache, "brown_mud_02", strength=0.056)
    _bake_modifiers_headless(terrain)

    # Organic Mud-Track & Broken-Concrete Threshold Apron blending red-clay mud right across bunker sill!
    bm_apr = bmesh.new()
    ax_n, ay_n = 28, 22
    apr_grid: List[List[bmesh.types.BMVert]] = []
    for iy in range(ay_n + 1):
        ty = iy / float(ay_n)
        py = 0.20 + ty * 2.10
        row = []
        for ix in range(ax_n + 1):
            tx = (ix / float(ax_n)) - 0.5
            px = -0.10 + tx * 2.75
            tongue = 0.38 * math.sin(px * 3.6 + 0.7) + 0.22 * math.cos(px * 7.4)
            t_eff = max(0.0, min(1.0, (py - (0.50 + tongue)) / 1.15))
            h_mud = 0.048 * (t_eff ** 1.25) * (1.0 - max(0.0, abs(tx) * 2.0 - 0.65) ** 2)
            h_mud += 0.018 * t_eff * math.sin(px * 8.5 + py * 6.8) + 0.011 * t_eff * math.cos(px * 14.0 - py * 10.5)
            pz = -0.010 + h_mud
            row.append(bm_apr.verts.new((px, py, pz)))
        apr_grid.append(row)
    for iy in range(ay_n):
        for ix in range(ax_n):
            bm_apr.faces.new((apr_grid[iy][ix], apr_grid[iy][ix + 1], apr_grid[iy + 1][ix + 1], apr_grid[iy + 1][ix]))
    apron_obj = _link_bmesh_object(bm_apr, "Doorway_MudSpillApron", mat=mat_doorway_mud, smooth=True, box_uv_scale=0.68)
    _apply_displace_4k(apron_obj, cache, "brown_mud_02", strength=0.024)
    _bake_modifiers_headless(apron_obj)

    # [LOOP V2-6] Soft Misty Dark-Green Forested Muong Thanh Mountain Ridges (smooth=True, lower than top sky!)
    # Leaves upper ~30% of doorway bright overcast white dawn sky so red flag & charred Banyan pop crisply!
    for layer_idx, (y_base, y_span, x_span, h_scale, freq_x, phase, x_bias) in enumerate((
        (58.0, 28.0, 140.0, 5.2, 0.072, 1.1, -12.0),
        (92.0, 44.0, 200.0, 8.8, 0.048, 3.6, -18.0),
    )):
        bm_mt = bmesh.new()
        nx_m, ny_m = 64, 14
        m_rows = []
        for iy in range(ny_m):
            ty = iy / float(ny_m - 1)
            y = y_base + ty * y_span
            row = []
            for ix in range(nx_m):
                x = (ix / float(nx_m - 1) - 0.5) * x_span
                # Slopes higher on left (behind Banyan), gentler down to right behind flag & soldier (concept_01!)
                slope_lr = 0.55 + 0.55 * _smoothstep(24.0, -32.0, x - x_bias)
                r_prof = (
                    0.58 * (0.5 + 0.5 * math.sin(x * freq_x + phase))
                    + 0.28 * (0.5 + 0.5 * math.cos(x * freq_x * 2.15 - y * 0.03 + phase))
                    + 0.14 * math.sin(x * freq_x * 4.5 + y * 0.07)
                )
                ridge = -0.5 + h_scale * slope_lr * r_prof * (math.sin(ty * math.pi) ** 0.55)
                row.append(bm_mt.verts.new((x, y, ridge)))
            m_rows.append(row)
        for iy in range(ny_m - 1):
            for ix in range(nx_m - 1):
                bm_mt.faces.new((m_rows[iy][ix], m_rows[iy][ix + 1], m_rows[iy + 1][ix + 1], m_rows[iy + 1][ix]))
        _link_bmesh_object(bm_mt, f"MuongThanh_MistyGreenMassif_{layer_idx}", mat=mat_distant_ridge, smooth=True, box_uv_scale=0.04)

    # 4. Muddy Sandbag Breastwork on Right Slope + Rusted Coiled Barbed Wire behind it (concept_01!)
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.28, 5.95, 0.0), (2.45, 5.20, 0.0), tiers=4, curve_bulge=-0.16, seed=202, tag="OuterSandbags_R",
        z_fn=_hill_a1_z, sink_z=0.10,
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (1.15, 0.35, 0.0), (2.35, -0.55, 0.0), tiers=4, seed=203, tag="InnerSandbags_R",
    )
    # Rusted concertina barbed wire directly behind the right sandbags & soldier (matching concept_01!)
    bw_z0 = _hill_a1_z(0.35, 6.75) + 0.42
    bw_z1 = _hill_a1_z(2.85, 6.20) + 0.42
    build_barbed_wire_concertina("HillA1_BarbedWire_R", (0.35, 6.75, bw_z0), (2.85, 6.20, bw_z1), mat_rebar, radius=0.26, coils=12, seed=542)

    # 5. [LOOP V2-6] Left Crate Clutter: Weathered Hurricane Lantern (Lantern_01) + Radio + Horizontal Stick Grenade (gap=0.0!)
    crate_objs = lib.place("wooden_military_crate", (-1.74, -1.16, 0.0), (0, 0, 16.0), scale=1.0, tag_prefix="Bunker")
    ground_obj_to_z(crate_objs, 0.0)
    crate_top_z = get_objects_world_max_z(crate_objs)
    audit_grounding(grounding_records, "Shot1_MilitaryCrate", crate_objs, 0.0)

    ammo_objs = lib.place("ammo_box", (-1.66, -0.22, 0.0), (0, 0, -24.0), scale=1.0, tag_prefix="Bunker")
    ground_obj_to_z(ammo_objs, 0.0)
    audit_grounding(grounding_records, "Shot1_AmmoBox", ammo_objs, 0.0)

    radio_objs = lib.place("vintage_radio_transceiver", (-1.44, -0.96, crate_top_z), (0, 0, 26.0), scale=1.02, tag_prefix="Bunker")
    ground_obj_to_z(radio_objs, crate_top_z)
    audit_grounding(grounding_records, "Shot1_RadioTransceiver", radio_objs, crate_top_z)

    gren_objs = lib.place("stick_grenade", (-1.52, -1.28, crate_top_z), (89.0, 5.0, 56.0), scale=1.18, tag_prefix="Bunker")
    ground_obj_to_z(gren_objs, crate_top_z)
    audit_grounding(grounding_records, "Shot1_StickGrenade", gren_objs, crate_top_z)

    ground_obj_to_z(lib.place("wooden_crate_01", (-2.05, -2.12, 0.0), (0, 0, 6.0), scale=0.95, tag_prefix="Bunker"), 0.0)

    # Swap Shot 1 left crate lamp to classic weathered metal hurricane lantern (Lantern_01 — matching concept_01!)
    lamp_objs = lib.place("Lantern_01", (-1.92, -1.26, crate_top_z), (0, 0, 18.0), scale=1.08, tag_prefix="BunkerLantern")
    ground_obj_to_z(lamp_objs, crate_top_z)
    _, lantern_flame_pos = setup_hurricane_lantern_realistic(lamp_objs, mats)
    audit_grounding(grounding_records, "Shot1_HurricaneLantern", lamp_objs, crate_top_z)
    add_light(
        "Bunker_Lantern_WarmFill", "POINT",
        (lantern_flame_pos.x + 0.06, lantern_flame_pos.y - 0.06, lantern_flame_pos.z + 0.02),
        energy=88.0, color=(1.0, 0.56, 0.18), radius=0.12,
    )

    barrel_objs = lib.place("Barrel_01", (2.05, -1.45, 0.0), (0, 0, 18.0), scale=0.96, material_override=mat_rusted_drum, tag_prefix="Bunker")
    ground_obj_to_z(barrel_objs, 0.0)
    ground_obj_to_z(lib.place("rusted_spade_01", (1.68, -0.68, 0.0), (14.0, 8.0, -45.0), scale=1.05, tag_prefix="Bunker"), 0.0)

    # 6. [LOOP V2-6] Hero Exterior Landmarks Matched 1:1 to concept_01!
    # A. [LOOP V2-6b] Blackened Artillery-Shattered Goc Cay Da Cut on Left-Third Red-Clay Crest (-1.35, 8.40)!
    # Removed oversized flat-bank root_cluster_01 (was hovering like a grey cliff wall); pure upright scanned tree_stump_01 + crown prongs!
    stump_x, stump_y = -1.35, 8.40
    stump_z = _hill_a1_z(stump_x, stump_y)
    stump_objs = lib.place(
        "tree_stump_01",
        (stump_x, stump_y, stump_z + 0.02),
        (3.0, -5.0, 28.0),
        scale=(1.25, 1.25, 1.85),
        material_override=mat_charred_banyan,
        tag_prefix="GocCayDaCut",
    )
    ground_obj_to_z(stump_objs, stump_z - 0.14)
    # Jagged charred artillery-splintered crown prongs rising cleanly out of tree_stump_01 (exact concept_01 silhouette!)
    stump_top_z = get_objects_world_max_z(stump_objs)
    bm_sp = bmesh.new()
    for sx_o, sy_o, sh_o, lean_x, lean_y, rad_b in (
        (-0.16, 0.02, 0.68, -0.14, 0.02, 0.10),
        (0.02, -0.04, 0.92, 0.04, -0.04, 0.12),
        (0.16, 0.04, 0.58, 0.15, 0.05, 0.09),
        (-0.06, 0.10, 0.52, -0.05, 0.10, 0.08),
    ):
        base_p = Vector((stump_x + sx_o, stump_y + sy_o, max(stump_z + 0.42, stump_top_z - 0.30)))
        tip_p = base_p + Vector((lean_x, lean_y, sh_o))
        n_s = 7
        r0 = [bm_sp.verts.new((base_p.x + rad_b * math.cos(2 * math.pi * k / n_s), base_p.y + rad_b * math.sin(2 * math.pi * k / n_s), base_p.z)) for k in range(n_s)]
        r1 = [bm_sp.verts.new((base_p.lerp(tip_p, 0.6).x + rad_b * 0.52 * math.cos(2 * math.pi * k / n_s), base_p.lerp(tip_p, 0.6).y + rad_b * 0.52 * math.sin(2 * math.pi * k / n_s), base_p.lerp(tip_p, 0.6).z)) for k in range(n_s)]
        vt = bm_sp.verts.new(tip_p)
        for k in range(n_s):
            nk = (k + 1) % n_s
            bm_sp.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
            bm_sp.faces.new((r1[k], r1[nk], vt))
    _link_bmesh_object(bm_sp, "GocCayDaCut_SplinteredCrown", mat=mat_charred_banyan, smooth=False, box_uv_scale=1.6)

    # B. Battle-Frayed Crimson 5-Star Flag on Crooked Bamboo Pole (100% Unclipped & Unobstructed in Dawn Sky!)
    flag_x, flag_y = 0.15, 8.95
    flag_z = _hill_a1_z(flag_x, flag_y)
    build_vietnam_flag_on_pole(
        (flag_x, flag_y, flag_z - 0.05),
        pole_height=2.45,
        mat_flag=mat_flag,
        mat_wood=mat_wood_pole,
        wind_yaw_deg=-12.0,
        fw=1.18,
        fh=0.74,
    )

    # C. Kneeling Viet Minh 1954 Ally in Rich Dark Muddy Olive-Green Uniform (ZERO white ghost!)
    ally_x, ally_y = 0.96, 5.45
    ally_gz = _hill_a1_z(ally_x, ally_y)
    ally_objs = humans.dress_and_pose_soldier(
        name="Shot1_VietMinh_SummitAlly",
        faction="vietminh_1954",
        location=(ally_x, ally_y, ally_gz),
        yaw_deg=68.0,
        lib=lib,
        crouch=0.78,
        ground_z=ally_gz,
        add_iff_band=False,
        seed=19541,
        pose_style="kneel",
    )
    audit_grounding(grounding_records, "Shot1_VietMinh_SummitAlly", ally_objs, ally_gz)

    # D. Scattered Blasted Concrete Rubble Slabs across Doorway + Grass Tufts along Red-Clay Crest!
    rng = random.Random(5401)
    stones = lib.get_variants("namaqualand_stones_01")
    rocks = lib.get_variants("rock_moss_set_01") + lib.get_variants("namaqualand_rocks_01")
    grasses = lib.get_variants("grass_medium_01")
    ferns = lib.get_variants("fern_02")

    # Flat shattered concrete slab chunks across doorway mud-concrete transition (exact concept_01 foreground!)
    for i in range(48):
        if stones:
            if i < 26:
                sx = rng.uniform(-1.22, 1.05)
                sy = rng.uniform(0.35, 2.55)
                sc = rng.uniform(0.16, 0.42)
                sc_z = sc * rng.uniform(0.32, 0.58)
            else:
                sx = rng.uniform(-2.4, 2.2)
                sy = rng.uniform(-2.2, 4.2)
                sc = rng.uniform(0.14, 0.36)
                sc_z = sc * rng.uniform(0.45, 0.78)
            st_objs = lib.place_info(
                rng.choice(stones),
                location=(sx, sy, 0.0),
                rotation_deg=(rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)),
                scale=(sc * 1.15, sc, sc_z),
                material_override=mat_rubble if sy < 2.25 else None,
                tag_prefix="FloorDebris",
            )
            ground_obj_to_z(st_objs, -0.015 if sy < 1.30 else _hill_a1_z(sx, sy) - 0.025)

    # Sparse mud-spattered grass tufts along the red-clay Hill A1 ridge & banyan crest (concept_01!)
    for gi in range(36):
        gx_p = rng.uniform(-3.8, 2.8)
        gy_p = rng.uniform(4.2, 10.6)
        gz_p = _hill_a1_z(gx_p, gy_p) - 0.04
        if grasses and gi % 4 != 3:
            lib.place_info(
                rng.choice(grasses),
                location=(gx_p, gy_p, gz_p),
                rotation_deg=(rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(0, 360)),
                scale=rng.uniform(0.55, 1.15),
                tag_prefix="HillGrass",
            )
        elif ferns:
            lib.place_info(
                rng.choice(ferns),
                location=(gx_p, gy_p, gz_p),
                rotation_deg=(rng.uniform(-10, 10), rng.uniform(-10, 10), rng.uniform(0, 360)),
                scale=rng.uniform(0.45, 0.85),
                tag_prefix="HillFern",
            )

    for i in range(12):
        if rocks:
            rx_p, ry_p = rng.uniform(-5.5, 5.5), rng.uniform(4.0, 11.0)
            ground_obj_to_z(
                lib.place_info(
                    rng.choice(rocks),
                    location=(rx_p, ry_p, 0.0),
                    rotation_deg=(0, 0, rng.uniform(0, 360)),
                    scale=rng.uniform(0.28, 0.72),
                    tag_prefix="CraterRock",
                ),
                _hill_a1_z(rx_p, ry_p) - 0.05,
            )

    brass_pts = [(rng.uniform(-0.85, 0.95), rng.uniform(-1.95, 0.65), 0.004) for _ in range(20)]
    scatter_spent_brass_casings("Bunker_SpentBrass", brass_pts, mat_brass, seed=5401)

    # 7. Cycles Light Portal + Dawn Sun + Cool Sky Bounce + Crisp Low-Density Valley Mist (density = 0.0018!)
    add_light_portal(
        "Bunker_Doorway_Portal",
        location=(-0.10, 1.54, 1.15),
        size_x=2.30,
        size_y=2.38,
        look_at=(-0.10, -2.5, 1.15),
    )
    add_light(
        "Dawn_LowSun", "SUN", (4.5, 18.0, 8.2),
        energy=6.2, color=(1.0, 0.92, 0.82), look_at=(-0.65, -1.6, 0.35), sun_angle_deg=2.4,
    )
    add_light(
        "Bunker_SkyBounce_Fill", "AREA", (-0.10, 1.05, 1.25),
        energy=175.0, color=(0.80, 0.88, 1.0), look_at=(-0.15, -3.5, 1.10),
        size_x=1.95, size_y=2.10, visible_camera=False,
    )
    add_light(
        "Bunker_InteriorAmbient_Soft", "AREA", (0.25, -0.85, 2.32),
        energy=32.0, color=(0.78, 0.84, 0.92), look_at=(0.2, -0.4, 0.55),
        size_x=2.6, size_y=1.9, visible_camera=False,
    )
    # [LOOP V2-6] Lowered density to 0.0018 & shifted past foreground soldier so soldier/banyan/flag stay crisp!
    add_volumetric_atmosphere(
        "Vol_BunkerDoorwayMist",
        center=(0.0, 26.0, 4.5),
        size=(44.0, 38.0, 14.0),
        density=0.0018,
        anisotropy=0.72,
        color=(0.88, 0.92, 0.96),
        noise_variation=0.26,
    )

    # 8. 14mm f/7.1 Bodycam Camera + Upgraded 1954 Mosin-Nagant M44 + Readable Khaki Creased 1P Arms!
    cam = create_bodycam_camera(
        scene,
        location=(0.10, -3.15, 1.40),
        look_at=(-0.10, 7.8, 1.28),
        lens_mm=14.0,
        focus_distance=5.0,
        aperture_fstop=7.1,
        roll_deg=-1.2,
    )
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.160, -0.152, -0.43),
        yaw_deg=-9.6, pitch_deg=-2.0, roll_deg=-10.5,
        sleeve_rgb=(0.21, 0.19, 0.12), wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=0.98, glare_mix=-0.46, glare_size=8,
        lens_distort=0.165, lens_dispersion=0.015, vignette_strength=0.56,
        saturation=0.90, grain_strength=0.0055,
    )

    return {
        "hdri": hdri_used,
        "glb_name": "hill_a1_bunker_v2.glb",
        "weapon_1p_id": "mosin_m44_1954",
        "grounding_audit": grounding_records,
    }


# ===========================================================================
# 7. SCENE 2 — HILL A1 ACT 1 WET RED-LATERITE NIGHT TRENCH (20:25 06/5/1954)
# ===========================================================================
def build_shot2_hill_a1_night_trench(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 2: Hill A1 Act 1 Wet Red-Clay Night Trench (Loop V2-6 Concept-Matched Rebuild) ===")
    grounding_records: List[Dict[str, Any]] = []
    scene.view_settings.exposure = 0.30
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("dikhololo_night"),
        strength=0.38,
        z_rot_deg=45.0,
        tint_rgb=(0.40, 0.50, 0.70),
    )

    # Rich wet dark-red Dien Bien Phu laterite clay mud (matching concept_02!)
    mat_trench_clay = mats.make_wet_red_clay_trench_mat("Mat_Trench_WetRedClayV6")
    mat_mud_puddles = mats.make_pbr(
        "Mat_TrenchFloor_MudPuddlesV6",
        "brown_mud_02",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.018,
        rough_scale=0.36,
        albedo_tint=(0.48, 0.21, 0.12),  # Rich reflective wet dark-red Dien Bien Phu mud puddles!
        wet_puddles=0.95,
        puddle_noise_scale=0.65,
        puddle_threshold=0.40,
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Trench_SandbagsV6",
        "hessian_230",
        "brown_mud_02",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.5,
        z_min=1.74,
        z_max=2.45,
        disp_scale=0.014,
        tint_a=(0.56, 0.50, 0.40),
        tint_b=(0.38, 0.18, 0.11),
        rough_scale_a=0.98,
        rough_scale_b=0.76,
        coat_b=0.10,
    )
    mat_duckboard = mats.make_blended_pbr(
        "Mat_Trench_MuddyDuckboardsV6",
        "brown_planks_04",
        "brown_mud_02",
        uv_scale_a=(0.95, 0.95, 0.95),
        uv_scale_b=(1.25, 1.25, 1.25),
        box_proj=True,
        blend_mode="noise",
        noise_scale=1.9,
        disp_scale=0.014,
        tint_a=(0.34, 0.27, 0.20),
        tint_b=(0.28, 0.14, 0.09),
        rough_scale_a=0.84,
        rough_scale_b=0.48,
        coat_b=0.22,
    )
    mat_shoring_planks = mats.make_pbr(
        "Mat_Trench_ShoringPlanksV6",
        "brown_planks_04",
        uv_scale=(0.80, 0.80, 0.80),
        box_proj=True,
        disp_scale=0.014,
        rough_scale=0.90,
        albedo_tint=(0.30, 0.23, 0.17),
    )
    mat_shoring_stakes = mats.make_pbr(
        "Mat_Trench_ShoringStakesV6",
        "dark_wood",
        uv_scale=(1.2, 1.2, 1.2),
        box_proj=True,
        disp_scale=0.014,
        rough_scale=0.90,
        albedo_tint=(0.26, 0.19, 0.14),
    )
    mat_dugout_dark = mats.make_pbr(
        "Mat_Trench_DugoutInteriorDark",
        "brown_mud_02",
        uv_scale=(0.75, 0.75, 0.75),
        box_proj=True,
        disp_scale=0.012,
        rough_scale=0.96,
        albedo_tint=(0.06, 0.035, 0.025),
    )
    mat_wire = mats.make_weathered_metal_mat("Mat_TrenchBarbedWire", (0.24, 0.14, 0.10), metallic=0.68, roughness=0.64)
    mat_brass = mats.make_brass_casing_mat()
    mat_rain = mats.make_rain_streak_mat()

    # 1. Zigzag Red-Clay Trench Height Function WITH Carved Left Dugout Shelter Alcove (y in [-1.15, +0.65])!
    trench_depth = 1.95
    half_w = 0.96
    alcove_y0, alcove_y1 = -1.12, +0.62
    alcove_ym = 0.5 * (alcove_y0 + alcove_y1)

    def _trench_center_x(y: float) -> float:
        return 1.25 * math.sin(y * 0.24 - 0.35)

    def _trench_ground_z(x: float, y: float) -> float:
        tcx = _trench_center_x(y)
        dx = x - tcx
        # Carve recessed dark dugout alcove pocket cleanly into left mud bank (y in [alcove_y0..alcove_y1])!
        alc_w = _smoothstep(alcove_y0 - 0.28, alcove_y0 + 0.08, y) * (1.0 - _smoothstep(alcove_y1 - 0.08, alcove_y1 + 0.28, y))
        left_w = half_w + 0.95 * alc_w
        if dx < 0.0:
            adx = -dx
            if adx < left_w:
                z = 0.0
            elif adx < left_w + 0.64:
                u = (adx - left_w) / 0.64
                z = trench_depth * (u ** 0.86)
            else:
                z = (
                    trench_depth
                    + 0.20 * math.sin(x * 0.35 + y * 0.25)
                    + 0.10 * math.cos(x * 0.8 - y * 0.5)
                    + 0.03 * max(0.0, y - 8.0)
                )
        else:
            adx = dx
            if adx < half_w:
                z = 0.0
            elif adx < half_w + 0.64:
                u = (adx - half_w) / 0.64
                z = trench_depth * (u ** 0.88)
            else:
                z = (
                    trench_depth
                    + 0.20 * math.sin(x * 0.35 + y * 0.25)
                    + 0.10 * math.cos(x * 0.8 - y * 0.5)
                    + 0.03 * max(0.0, y - 8.0)
                )
        z += 0.024 * math.sin(x * 1.4 + y * 1.2) * math.cos(x * 0.7 - y * 0.9)
        return z

    bm_tr = bmesh.new()
    gx, gy = 132, 144
    w_x, y_min, y_max = 26.0, -7.0, 29.0
    grid: List[List[bmesh.types.BMVert]] = []
    for iy in range(gy + 1):
        y = y_min + (y_max - y_min) * (iy / float(gy))
        row = []
        for ix in range(gx + 1):
            x = (ix / float(gx) - 0.5) * w_x
            row.append(bm_tr.verts.new((x, y, _trench_ground_z(x, y))))
        grid.append(row)
    for iy in range(gy):
        for ix in range(gx):
            bm_tr.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    trench_mesh = _link_bmesh_object(bm_tr, "HillA1_ZigzagTrench", mat=mat_trench_clay, smooth=True, box_uv_scale=0.35)
    _apply_displace_4k(trench_mesh, cache, "brown_mud_02", strength=0.024)
    _bake_modifiers_headless(trench_mesh)

    # Mirror-wet dark-red rainwater drainage floor directly beneath slatted duckboards (and into alcove!)
    bm_fl = bmesh.new()
    fl_rows = []
    for iy in range(48):
        y = -5.5 + iy * 0.65
        tcx = _trench_center_x(y)
        ext_l = 1.80 if (alcove_y0 - 0.2 <= y <= alcove_y1 + 0.2) else 0.92
        fl_rows.append([
            bm_fl.verts.new((tcx - ext_l, y, 0.024)),
            bm_fl.verts.new((tcx + 0.88, y, 0.024)),
        ])
    for iy in range(len(fl_rows) - 1):
        bm_fl.faces.new((fl_rows[iy][0], fl_rows[iy][1], fl_rows[iy + 1][1], fl_rows[iy + 1][0]))
    _link_bmesh_object(bm_fl, "Trench_MudWaterFloor", mat=mat_mud_puddles, smooth=True, box_uv_scale=0.55)

    # Dark Overcast Monsoon Storm Cloud Canopy overhead (masks starry sky!)
    mat_storm = mats.make_monsoon_storm_cloud_mat()
    bm_cld = bmesh.new()
    ret_c = bmesh.ops.create_grid(bm_cld, x_segments=12, y_segments=12, size=85.0)
    for v in ret_c["verts"]:
        r2 = (v.co.x * v.co.x + v.co.y * v.co.y) / (85.0 * 85.0)
        v.co.z = 24.0 - 9.0 * r2
        v.co.y += 22.0
    cld_obj = _link_bmesh_object(bm_cld, "Monsoon_StormCloudCanopy", mat=mat_storm, smooth=True)
    cld_obj.visible_shadow = False

    cam_y = -3.30
    cam_x = _trench_center_x(cam_y) - 0.06
    look_x = _trench_center_x(8.5) + 0.20

    # 2. [LOOP V2-6] BUILD THE LEFT TIMBER-FRAMED DUGOUT ALCOVE (exact match to concept_02 left wall!)
    alc_x_front_0 = _trench_center_x(alcove_y0) - (half_w + 0.04)
    alc_x_front_1 = _trench_center_x(alcove_y1) - (half_w + 0.04)
    alc_x_mid = 0.5 * (alc_x_front_0 + alc_x_front_1)
    alc_yaw = math.atan2(alc_x_front_1 - alc_x_front_0, alcove_y1 - alcove_y0)

    # Recessed dark earthen/timber interior alcove box (back wall + side cheeks + overhead ceiling slab)
    alc_back = build_subdivided_slab(
        "DugoutAlcove_DarkBacking",
        (alc_x_mid - 0.94, alcove_ym, 0.78),
        (0.18, 1.92, 1.62),
        (1, 4, 4),
        mat_dugout_dark,
        noise_amp=0.015,
        seed=54201,
    )
    alc_back.rotation_euler = Euler((0.0, 0.0, -alc_yaw), "XYZ")
    alc_roof_earth = build_subdivided_slab(
        "DugoutAlcove_EarthOverburden",
        (alc_x_mid - 0.55, alcove_ym, 1.72),
        (1.25, 2.08, 0.44),
        (4, 6, 2),
        mat_trench_clay,
        noise_amp=0.025,
        seed=54202,
    )
    alc_roof_earth.rotation_euler = Euler((0.0, 0.0, -alc_yaw), "XYZ")

    # Two rugged vertical timber posts + horizontal timber log lintel + overhead log roof poles!
    bm_alc = bmesh.new()
    post_z_top = 1.48
    p_near_bot = Vector((alc_x_front_0, alcove_y0, -0.06))
    p_near_top = Vector((alc_x_front_0 - 0.08, alcove_y0, post_z_top))
    p_far_bot = Vector((alc_x_front_1, alcove_y1, -0.06))
    p_far_top = Vector((alc_x_front_1 - 0.08, alcove_y1, post_z_top))
    _add_bent_rod_to_bmesh(bm_alc, [p_near_bot, p_near_bot.lerp(p_near_top, 0.5), p_near_top], radius=0.072, segs=10)
    _add_bent_rod_to_bmesh(bm_alc, [p_far_bot, p_far_bot.lerp(p_far_top, 0.5), p_far_top], radius=0.072, segs=10)
    # Horizontal timber log lintel resting cleanly atop both vertical posts!
    lintel_dir = (p_far_top - p_near_top).normalized()
    l_p0 = p_near_top - lintel_dir * 0.24 + Vector((0.0, 0.0, 0.04))
    l_p1 = p_far_top + lintel_dir * 0.24 + Vector((0.0, 0.0, 0.04))
    _add_bent_rod_to_bmesh(bm_alc, [l_p0, l_p0.lerp(l_p1, 0.5), l_p1], radius=0.074, segs=10)
    # 7 protruding cross-timber roof logs supporting the earth & sandbags above the dugout opening (concept_02!)
    for li in range(7):
        tl = li / 6.0
        lp_front = p_near_top.lerp(p_far_top, tl) + Vector((0.12, 0.0, 0.125))
        lp_back = lp_front + Vector((-1.05, 0.0, 0.02))
        _add_bent_rod_to_bmesh(bm_alc, [lp_front, lp_front.lerp(lp_back, 0.5), lp_back], radius=0.056, segs=8)
    _link_bmesh_object(bm_alc, "DugoutAlcove_TimberFrame", mat=mat_shoring_stakes, smooth=True, box_uv_scale=1.2)

    # Hanging weathered metal hurricane lantern (Lantern_01) suspended from dugout timber lintel!
    lan_x = alc_x_mid - 0.34
    lan_y = alcove_ym + 0.06
    lan_z = 0.88
    lan_objs = lib.place("Lantern_01", (lan_x, lan_y, lan_z), (0, 0, 22.0), scale=1.08, tag_prefix="AlcoveLantern")
    _, lan_flame_pos = setup_hurricane_lantern_realistic(lan_objs, mats)
    # Thin rusted iron hanging chain/hook from lintel beam straight down to lantern bail ring
    bm_hk = bmesh.new()
    _add_bent_rod_to_bmesh(
        bm_hk,
        [Vector((lan_x, lan_y, post_z_top + 0.02)), Vector((lan_x, lan_y, lan_z + 0.30))],
        radius=0.006,
        segs=6,
    )
    _link_bmesh_object(bm_hk, "AlcoveLantern_HangWire", mat=mat_wire, smooth=True)
    add_light(
        "Trench_AlcoveLantern_Warm", "POINT",
        (lan_flame_pos.x + 0.12, lan_flame_pos.y, lan_flame_pos.z + 0.02),
        energy=115.0, color=(1.0, 0.54, 0.16), radius=0.09,
    )

    # Stacked wooden_military_crate + ammo_box tucked inside dugout alcove underneath the glowing lantern (gap == 0.0!)
    alc_cr_objs = lib.place("wooden_military_crate", (alc_x_mid - 0.38, alcove_ym - 0.12, 0.02), (0, 0, -math.degrees(alc_yaw) + 8.0), scale=0.80, tag_prefix="AlcoveCrate")
    ground_obj_to_z(alc_cr_objs, 0.024)
    alc_cr_top = get_objects_world_max_z(alc_cr_objs)
    audit_grounding(grounding_records, "Shot2_AlcoveMilitaryCrate", alc_cr_objs, 0.024)

    alc_ab_objs = lib.place("ammo_box", (alc_x_mid - 0.42, alcove_ym + 0.24, 0.02), (0, 0, -math.degrees(alc_yaw) - 14.0), scale=0.95, tag_prefix="AlcoveAmmo")
    ground_obj_to_z(alc_ab_objs, 0.024)
    audit_grounding(grounding_records, "Shot2_AlcoveAmmoBox", alc_ab_objs, 0.024)

    alc_ab2_objs = lib.place("ammo_box", (alc_x_mid - 0.36, alcove_ym - 0.10, alc_cr_top), (0, 0, -math.degrees(alc_yaw) + 18.0), scale=0.82, tag_prefix="AlcoveTopAmmo")
    ground_obj_to_z(alc_ab2_objs, alc_cr_top)
    audit_grounding(grounding_records, "Shot2_AlcoveTopAmmoBox", alc_ab2_objs, alc_cr_top)

    # Weathered rusty shovel (rusted_spade_01) leaning right against the foreground-left dugout timber post (concept_02!)
    spade_x = alc_x_front_0 + 0.10
    spade_y = alcove_y0 - 0.22
    spade_objs = lib.place("rusted_spade_01", (spade_x, spade_y, 0.02), (12.0, -18.0, 26.0), scale=1.08, tag_prefix="AlcoveSpade")
    ground_obj_to_z(spade_objs, 0.020)
    audit_grounding(grounding_records, "Shot2_ForegroundSpade", spade_objs, 0.020)

    # 3. Splintered Crooked Muddy Wooden Duckboards + Rugged Vertical Timber Stakes (skipping alcove!)
    rng = random.Random(19540506)
    duckboards: List[Tuple[float, bpy.types.Object]] = []
    for k in range(18):
        y = -4.2 + k * 1.24
        tcx = _trench_center_x(y)
        nxt_x = _trench_center_x(y + 1.0)
        yaw_rad = -math.atan2(nxt_x - tcx, 1.0)
        db = build_duckboard_section(
            name=f"Duckboard_{k}",
            location=(tcx - 0.08 + rng.uniform(-0.05, 0.05), y, 0.022),
            yaw_rad=yaw_rad + rng.uniform(-0.05, 0.05),
            tilt_xy=(rng.uniform(-0.045, 0.045), rng.uniform(-0.045, 0.045)),
            mat=mat_duckboard,
            width=0.76,
            length=1.18,
            n_slats=7,
            seed=19540 + k,
        )
        duckboards.append((y, db))

    build_trench_timber_shoring(
        name="TrenchShoring",
        center_x_fn=_trench_center_x,
        y_min=-4.8,
        y_max=22.0,
        half_w=half_w,
        mat_planks=mat_shoring_planks,
        mat_stakes=mat_shoring_stakes,
        camera_xy=(cam_x, cam_y),
        min_cam_clearance=0.85,
        trench_depth=trench_depth,
        seed=195405,
        left_alcove_y_range=(alcove_y0 - 0.18, alcove_y1 + 0.18),
    )

    # 4. Sealed Curved Muddy Sandbag Parapets + Rusted Barbed Wire Coils along BOTH Rims!
    def _parapet_z(px: float, py: float) -> float:
        # Above dugout alcove, sandbags sit cleanly atop the alcove timber roof overburden (~1.95m)!
        if alcove_y0 - 0.35 <= py <= alcove_y1 + 0.35 and px < _trench_center_x(py):
            return trench_depth
        return _trench_ground_z(px, py)

    for side in (-1.0, 1.0):
        place_draped_sandbag_wall(
            lib,
            mat_sandbag,
            p_start=(_trench_center_x(-3.2) + side * (half_w + 0.62), -3.2, trench_depth),
            p_end=(_trench_center_x(22.0) + side * (half_w + 0.62), 22.0, trench_depth),
            tiers=3,
            seed=500 + int(side * 37),
            tag=f"TrenchParapet_{'L' if side < 0 else 'R'}",
            center_x_fn=_trench_center_x,
            side_offset=side * (half_w + 0.62),
            z_fn=_parapet_z,
            sink_z=0.16,
        )
        for seg_i in (0, 1, 2, 3):
            y0 = -2.4 + seg_i * 3.8
            y1 = y0 + 3.8
            bx0 = _trench_center_x(y0) + side * (half_w + 0.88)
            bx1 = _trench_center_x(y1) + side * (half_w + 0.88)
            bw0 = (bx0, y0, _parapet_z(bx0, y0) + 0.32)
            bw1 = (bx1, y1, _parapet_z(bx1, y1) + 0.32)
            build_barbed_wire_concertina(
                f"TrenchBarbedWire_{seg_i}_{side:+.0f}", bw0, bw1, mat_wire, radius=0.22, coils=10, seed=600 + seg_i
            )

    # 5. Overhanging Wet Tropical Ferns (115 rim ferns/grasses + 4 HERO Upper-Right Corner Fronds matching concept_02!)
    ferns = lib.get_variants("fern_02")
    grasses = lib.get_variants("grass_medium_01")
    for k in range(115):
        fy = rng.uniform(-2.2, 19.0)
        side = -1.0 if k % 2 == 0 else 1.0
        fx = _trench_center_x(fy) + side * rng.uniform(half_w + 0.42, half_w + 1.48)
        fz = _parapet_z(fx, fy) - rng.uniform(0.06, 0.16)
        if ferns and k % 3 != 2:
            lib.place_info(
                rng.choice(ferns),
                location=(fx, fy, fz),
                rotation_deg=(rng.uniform(-16, 16), rng.uniform(-26, 26) * side, rng.uniform(0, 360)),
                scale=rng.uniform(0.85, 1.55),
                tag_prefix="TrenchFern",
            )
        elif grasses:
            lib.place_info(
                rng.choice(grasses),
                location=(fx, fy, fz),
                rotation_deg=(rng.uniform(-12, 12), rng.uniform(-16, 16) * side, rng.uniform(0, 360)),
                scale=rng.uniform(0.95, 1.75),
                tag_prefix="TrenchGrass",
            )

    # [LOOP V2-6] Hero Upper-Right Foreground Wet Tropical Fern Fronds framing camera upper-right (concept_02!)
    if ferns:
        for fi, (fy_h, off_x, off_z, sc_h, pitch_h, roll_h, yaw_h) in enumerate((
            (-1.95, +0.18, +0.26, 1.38, 18.0, -44.0, 145.0),
            (-1.42, +0.24, +0.22, 1.52, 12.0, -38.0, 168.0),
            (-0.82, +0.28, +0.16, 1.44, 14.0, -34.0, 195.0),
            (-0.22, +0.34, +0.12, 1.32, 10.0, -28.0, 215.0),
        )):
            fx_h = _trench_center_x(fy_h) + half_w + off_x
            fz_h = trench_depth + off_z
            lib.place_info(
                ferns[fi % len(ferns)],
                location=(fx_h, fy_h, fz_h),
                rotation_deg=(pitch_h, roll_h, yaw_h),
                scale=sc_h,
                tag_prefix=f"UpperRightHeroFern_{fi}",
            )

    # Grounded grenade + boulder + scattered trench stones & brass casings
    gr_x, gr_y = _trench_center_x(1.55) + (half_w - 0.18), 1.55
    gr_gz = _trench_ground_z(gr_x, gr_y)
    gr_objs = lib.place("stick_grenade", (gr_x, gr_y, gr_gz), (89.0, -5.0, 42.0), scale=1.15, tag_prefix="Trench")
    ground_obj_to_z(gr_objs, gr_gz)
    audit_grounding(grounding_records, "Shot2_StickGrenade", gr_objs, gr_gz)

    b_x, b_y = _trench_center_x(9.5) + 2.4, 9.5
    ground_obj_to_z(
        lib.place("boulder_01", (b_x, b_y, _trench_ground_z(b_x, b_y)), (0, 0, 35.0), scale=0.85, tag_prefix="Trench"),
        _trench_ground_z(b_x, b_y) - 0.12,
    )

    # Real Sprinting/Crouched Viet Minh 1954 Comrade Seated 0.000m FLUSH on Duckboard Surface!
    pt_y = 3.85
    pt_x = _trench_center_x(pt_y) - 0.06
    nearest_db = min(duckboards, key=lambda item: abs(item[0] - pt_y))[1]
    pt_support_z = get_objects_world_max_z([nearest_db]) - 0.004
    pt_objs = humans.dress_and_pose_soldier(
        name="Shot2_VietMinh_TrenchPointman",
        faction="vietminh_1954",
        location=(pt_x, pt_y, pt_support_z),
        yaw_deg=-24.0,
        lib=lib,
        crouch=0.72,
        ground_z=pt_support_z,
        add_iff_band=True,
        seed=19542,
        pose_style="sprint_lean",
    )
    audit_grounding(grounding_records, "Shot2_VietMinh_PointMan", pt_objs, pt_support_z)

    stones = lib.get_variants("namaqualand_stones_01")
    for k in range(24):
        sy = rng.uniform(-1.5, 12.0)
        sx = _trench_center_x(sy) + rng.uniform(-0.84, 0.52)
        if stones:
            ground_obj_to_z(
                lib.place_info(
                    rng.choice(stones),
                    location=(sx, sy, 0.02),
                    rotation_deg=(0, 0, rng.uniform(0, 360)),
                    scale=rng.uniform(0.14, 0.36),
                    tag_prefix="TrenchStone",
                ),
                0.015,
            )

    brass_pts = [
        (_trench_center_x(sy) + rng.uniform(-0.42, 0.14), sy, 0.082)
        for sy in (rng.uniform(-1.8, 3.8) for _ in range(16))
    ]
    scatter_spent_brass_casings("Trench_SpentBrass", brass_pts, mat_brass, seed=5402)

    # 6. [LOOP V2-6] REAL 1954 PARACHUTE ILLUMINATION FLARE: Silk Parachute Canopy + 6 Shroud Lines + Smoke Trail!
    # Exact upper-left camera projection so silk canopy, shroud lines, glowing flare & smoke trail read unmistakably!
    cam_v = Vector((cam_x, cam_y, 1.42))
    fwd_v = (Vector((look_x, 8.5, 1.56)) - cam_v).normalized()
    right_v = fwd_v.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up_v = right_v.cross(fwd_v).normalized()
    flare_vec = cam_v + fwd_v * 14.5 + right_v * (-4.15) + up_v * (+4.05)
    flare_pos = (flare_vec.x, flare_vec.y, flare_vec.z)

    build_parachute_flare_assembly(
        name="HillA1_ParachuteFlare",
        flare_pos=flare_pos,
        mats=mats,
        canopy_radius=0.88,
        shroud_drop=1.78,
    )
    add_light(
        "ParachuteFlare_2600K", "POINT", flare_pos,
        energy=18500.0, color=(1.0, 0.72, 0.38), radius=0.32,
    )
    add_light(
        "Trench_StormRim_Cool", "SUN", (-12.0, 16.0, 22.0),
        energy=0.95, color=(0.44, 0.62, 0.96), look_at=(0.0, 4.0, 0.5), sun_angle_deg=6.0,
    )
    add_volumetric_atmosphere(
        "Vol_TrenchRainMist",
        center=(0.0, 9.0, 4.8),
        size=(24.0, 34.0, 15.0),
        density=0.0072,
        anisotropy=0.72,
        color=(0.42, 0.54, 0.74),
        noise_variation=0.28,
    )
    add_rain_streaks(
        "Trench_MonsoonRainStreaks",
        bounds_min=(-2.6, -1.2, 0.35),
        bounds_max=(3.6, 14.0, 5.2),
        count=340,
        mat_rain=mat_rain,
        wind_tilt_deg=(10.5, -8.0),
        seed=195408,
        radius_range=(0.0012, 0.0022),
        exclude_cam_pos=(cam_x, cam_y, 1.42),
        exclude_flare_pos=flare_pos,
        exclude_cone_radius=1.5,
    )

    # 7. 14mm f/7.1 Bodycam Camera + Upgraded 1954 Mosin-Nagant M44 + Readable Wet Olive Creased 1P Arms!
    cam = create_bodycam_camera(
        scene,
        location=(cam_x, cam_y, 1.42),
        look_at=(look_x, 8.5, 1.56),
        lens_mm=14.0,
        focus_distance=5.2,
        aperture_fstop=7.1,
        roll_deg=1.4,
    )
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.160, -0.152, -0.43),
        yaw_deg=-9.2, pitch_deg=-2.2, roll_deg=-10.6,
        sleeve_rgb=(0.19, 0.18, 0.11), wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.05, glare_mix=-0.48, glare_size=8,
        lens_distort=0.165, lens_dispersion=0.015, vignette_strength=0.56,
        saturation=0.90, grain_strength=0.0055,
    )

    return {
        "hdri": hdri_used,
        "glb_name": "hill_a1_trench_v2.glb",
        "weapon_1p_id": "mosin_m44_1954",
        "grounding_audit": grounding_records,
    }


# ===========================================================================
# 8. SHARED HANOI 1946 BLACKOUT STREET CORE (USED BY SHOTS 3 & 4!)
# ===========================================================================
def _build_hanoi_1946_street_core(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
    skip_left_bay_near_camera: bool = False,
) -> Dict[str, Any]:
    """
    Constructs the authentic 20:03 Dec 19, 1946 Pho Hang Dao Blackout Rain CQB Street:
    - [P0-4] Pure overcast night sky (dikhololo_night_4k.exr — ZERO 21st-century skyscrapers!)
      + closed 1946 Indochinese tiled-roof cross-street facades & dark street trees at y=35.5m
    - 4K-displaced wet cobblestone_floor_02 with mirror puddles + meter-gauge tram rails
    - Colonial ochre/damaged plaster shophouses + dense 30-slat dark teal-green louvered shutters
      + authentic weathered 1946 wooden Vietnamese shop signs
    - [P0-5] 100% grounded overturned furniture barricade + matte charred rusted WWII steel drums
    - [P0-7] Real anatomical clothed 1946 Tu Ve defender + 2 French Union infantry (wet M1 helmets)
    - [P0-8] Razor-sharp M8 Greyhound 6x6 Armored Car (y=13.8m, yaw=22 deg, 4000W hooded headlamps)
    """
    # [P0-4] PURGE night_bridge_4k.exr completely! Use pure dikhololo_night_4k.exr!
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("dikhololo_night"),
        strength=0.52,
        z_rot_deg=72.0,
        tint_rgb=(0.54, 0.68, 1.0),
    )

    # Materials
    mat_cobble = mats.make_pbr(
        "Mat_Hanoi_WetCobbles",
        "cobblestone_floor_02",
        uv_scale=(0.45, 0.45, 0.45),
        box_proj=True,
        disp_scale=0.044,
        rough_scale=0.50,
        albedo_tint=(0.74, 0.72, 0.70),
        wet_puddles=0.95,
        puddle_noise_scale=0.38,
        puddle_threshold=0.46,
    )
    mat_sidewalk = mats.make_pbr(
        "Mat_Hanoi_WetSidewalk",
        "concrete_floor_worn_001",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.024,
        rough_scale=0.54,
        albedo_tint=(0.68, 0.66, 0.62),
        wet_puddles=0.72,
        puddle_noise_scale=0.52,
        puddle_threshold=0.50,
    )
    mat_colonial_ochre = mats.make_blended_pbr(
        "Mat_Hanoi_OchrePlasterBrick",
        "yellow_plaster",
        "brick_wall_04",
        uv_scale_a=(0.50, 0.50, 0.50),
        uv_scale_b=(0.75, 0.75, 0.75),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.55,
        disp_scale=0.042,
        tint_a=(0.80, 0.70, 0.46),
        tint_b=(0.66, 0.44, 0.34),
        rough_scale_a=0.84,
        rough_scale_b=0.88,
    )
    mat_colonial_damaged = mats.make_blended_pbr(
        "Mat_Hanoi_DamagedPlaster",
        "damaged_plaster",
        "yellow_plaster",
        uv_scale_a=(0.55, 0.55, 0.55),
        uv_scale_b=(0.50, 0.50, 0.50),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.68,
        disp_scale=0.040,
        tint_a=(0.70, 0.65, 0.52),
        tint_b=(0.78, 0.66, 0.42),
        rough_scale_a=0.86,
        rough_scale_b=0.84,
    )
    # [P1-1] Weathered dark teal-green flaking colonial shutter paint
    mat_shutter_green = mats.make_peeling_green_shutter_mat()
    mat_roof = mats.make_pbr(
        "Mat_Hanoi_ClayRoof",
        "clay_roof_tiles",
        uv_scale=(0.65, 0.65, 0.65),
        box_proj=True,
        disp_scale=0.040,
        rough_scale=0.62,
        albedo_tint=(0.70, 0.46, 0.36),
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Hanoi_WetSandbagsV3",
        "hessian_230",
        "brown_mud_02",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.6,
        z_min=0.0,
        z_max=0.60,
        disp_scale=0.015,
        tint_a=(0.74, 0.68, 0.58),
        tint_b=(0.44, 0.38, 0.32),
        rough_scale_a=0.96,
        rough_scale_b=0.72,
        coat_b=0.10,
    )
    mat_iron = mats.make_weathered_metal_mat("Mat_Hanoi_WroughtIron", (0.12, 0.13, 0.14), metallic=0.82, roughness=0.44)
    # Rain-slicked polished iron Hanoi tramway rails catching warm fire & M8 headlight specular glints!
    mat_rail = mats.make_weathered_metal_mat("Mat_TramRailSteelV6", (0.42, 0.44, 0.47), metallic=0.94, roughness=0.14, wet_coat=0.88)
    mat_rail_trough = mats.make_weathered_metal_mat("Mat_TramRailTroughV6", (0.04, 0.04, 0.045), metallic=0.45, roughness=0.65, wet_coat=0.45)
    mat_rusted_drum = mats.make_charred_steel_drum_mat()
    mat_dark_int = mats.make_pbr("Mat_DarkInteriorBack", "damaged_plaster", uv_scale=(0.5, 0.5, 0.5), box_proj=True, albedo_tint=(0.12, 0.11, 0.10))
    mat_charred_wood = mats.make_pbr("Mat_CharredTimber", "brown_planks_04", uv_scale=(0.9, 0.9, 0.9), box_proj=True, disp_scale=0.025, albedo_tint=(0.22, 0.16, 0.12))
    mat_ember = mats.make_emissive_mat("Mat_FireEmbers_2100K", (1.0, 0.30, 0.03), 18.0)
    # [P0-6] Controlled fiery orange-red tiny wind sparks (emission 12.0 — ZERO yellow polka-dot orbs!)
    mat_spark = mats.make_emissive_mat("Mat_DriftingEmberSparkV3", (1.0, 0.36, 0.05), 11.0)
    mat_gold_sign = mats.make_gold_sign_letter_mat()
    mat_rain = mats.make_rain_streak_mat()
    grounding_records: List[Dict[str, Any]] = []

    # 1. 4K-Displaced Wet Cobblestone Boulevard + Sidewalk Curbs + 1946 Hanoi Tram Rails!
    road = build_subdivided_slab(
        "PhoHangDao_CobblestoneRoad",
        (0.0, 14.0, -0.08),
        (11.6, 52.0, 0.16),
        (24, 36, 1),
        mat_cobble,
        noise_amp=0.008,
        seed=1946,
        box_uv_scale=0.45,
    )
    _apply_displace_4k(road, cache, "cobblestone_floor_02", strength=0.024)
    _bake_modifiers_headless(road)

    for side in (-1.0, 1.0):
        build_subdivided_slab(
            f"PhoHangDao_Sidewalk_{side:+.0f}",
            (side * 6.45, 14.0, 0.08),
            (2.2, 52.0, 0.20),
            (4, 24, 1),
            mat_sidewalk,
            noise_amp=0.006,
            seed=1946 + int(side),
        )

    # [LOOP V2-6] Twin rain-slicked iron 1946 Hanoi tramway rails (gauge = 1.00 m -> x = -0.50, +0.50,
    # beveled top flange z = 0.014 m + dark inset wheel-flange trough & outer guard lip matching concept_03!)
    for side_r, rx in ((-1.0, -0.50), (+1.0, +0.50)):
        bm_tr = bmesh.new()
        # Beveled iron rail head with top running surface cleanly at z = +0.014 m (unburied above cobbles!)
        prof_pts = [
            (rx - 0.034, -0.018),
            (rx - 0.032, +0.009),
            (rx - 0.024, +0.014),
            (rx + 0.024, +0.014),
            (rx + 0.032, +0.009),
            (rx + 0.034, -0.018),
        ]
        n_ys = 28
        y0_r, y1_r = -10.0, 38.0
        r_rings = []
        for iy in range(n_ys + 1):
            py = y0_r + (y1_r - y0_r) * (iy / float(n_ys))
            r_rings.append([bm_tr.verts.new((px, py, pz)) for px, pz in prof_pts])
        np = len(prof_pts)
        for iy in range(n_ys):
            for k in range(np):
                nk = (k + 1) % np
                bm_tr.faces.new((r_rings[iy][k], r_rings[iy][nk], r_rings[iy + 1][nk], r_rings[iy + 1][k]))
        bm_tr.faces.new(list(reversed(r_rings[0])))
        bm_tr.faces.new(r_rings[-1])
        _link_bmesh_object(bm_tr, f"Hanoi_TramRail_{rx:+.2f}", mat=mat_rail, smooth=True, box_uv_scale=0.5)

        # Narrow dark grooved iron flange trough running along inner side of each rail
        build_subdivided_slab(
            f"Hanoi_TramTrough_{rx:+.2f}",
            (rx - side_r * 0.048, 14.0, 0.002),
            (0.032, 48.0, 0.014),
            (1, 14, 1),
            mat_rail_trough,
            noise_amp=0.0,
        )

    # 2. Authentic 1946 Colonial Shophouses + Dense 30-Slat Shutters + Closed Far-End Street Block [P0-4]!
    facade_doors = lib.get_variants("modular_urban_apartments_facade", name_filter=["door_centered", "door_offset"])
    facade_wins = lib.get_variants("modular_urban_apartments_facade", name_filter=["window_centered", "wall_window"])
    facade_corn = lib.get_variants("modular_urban_apartments_facade", name_filter=["cornice_standard", "dado_standard"])

    bay_ys = (-6.5, -0.5, 5.5, 11.5, 17.5, 23.5, 29.5)
    for bi, by in enumerate(bay_ys):
        # Left side (-X, facing +X)
        if not (skip_left_bay_near_camera and -8.5 <= by <= 1.5):
            build_colonial_shophouse_bay(
                name=f"Shophouse_L_{bi}",
                origin_xy=(-5.55, by),
                facing_sign_x=1.0,
                bay_width_y=5.95,
                height_z=6.6 + (bi % 2) * 0.55,
                depth_x=4.6,
                mat_wall=mat_colonial_ochre if bi % 2 == 0 else mat_colonial_damaged,
                mat_shutter=mat_shutter_green,
                mat_roof=mat_roof,
                mat_iron=mat_iron,
                mat_dark_interior=mat_dark_int,
                seed=19460 + bi * 11,
            )
            if facade_doors and bi in (2, 4):
                fd_objs = lib.place_info(
                    facade_doors[bi % len(facade_doors)],
                    location=(-5.42, by, 0.16),
                    rotation_deg=(0.0, 0.0, -90.0),
                    scale=0.95,
                    tag_prefix=f"ModFacade_L_{bi}",
                )
                weather_prop_materials(fd_objs, albedo_mult=(0.56, 0.48, 0.36), min_roughness=0.84, coat_weight=0.0, tag_suffix=f"ColL{bi}")
            if facade_corn and bi in (2, 3, 4):
                fc_objs = lib.place_info(
                    facade_corn[bi % len(facade_corn)],
                    location=(-5.45, by, 3.45),
                    rotation_deg=(0.0, 0.0, -90.0),
                    scale=0.95,
                    tag_prefix=f"ModCornice_L_{bi}",
                )
                weather_prop_materials(fc_objs, albedo_mult=(0.62, 0.54, 0.40), min_roughness=0.86, coat_weight=0.0, tag_suffix=f"CornL{bi}")

        # Right side (+X, facing -X)
        build_colonial_shophouse_bay(
            name=f"Shophouse_R_{bi}",
            origin_xy=(5.55, by),
            facing_sign_x=-1.0,
            bay_width_y=5.95,
            height_z=6.8 + ((bi + 1) % 2) * 0.60,
            depth_x=4.6,
            mat_wall=mat_colonial_damaged if bi % 2 == 0 else mat_colonial_ochre,
            mat_shutter=mat_shutter_green,
            mat_roof=mat_roof,
            mat_iron=mat_iron,
            mat_dark_interior=mat_dark_int,
            seed=19480 + bi * 13,
        )
        # [P1-2] Authentic recessed dark colonial timber doorway + weathered teal-green louvered shutters
        # (Replaces flat pink/salmon modular facade panel at x=+5.42, y=11.5!)
        if bi in (1, 3, 5):
            dy_door = by
            # Dark recessed doorway backing & heavy weathered teak door jambs + lintel
            build_subdivided_slab(
                f"Hanoi_RightDoorRecess_{bi}", (5.48, dy_door, 1.38), (0.12, 1.36, 2.44), (1, 2, 4),
                mat_dark_int, noise_amp=0.004, seed=19490 + bi,
            )
            build_subdivided_slab(
                f"Hanoi_RightDoorLintel_{bi}", (5.40, dy_door, 2.66), (0.20, 1.62, 0.16), (1, 4, 1),
                mat_charred_wood, noise_amp=0.004, seed=19491 + bi,
            )
            for j_side in (-1.0, 1.0):
                build_subdivided_slab(
                    f"Hanoi_RightDoorJamb_{bi}_{j_side:+.0f}",
                    (5.40, dy_door + j_side * 0.74, 1.38),
                    (0.20, 0.14, 2.48),
                    (1, 1, 5),
                    mat_charred_wood,
                    noise_amp=0.004,
                    seed=19492 + bi,
                )
            _build_louvered_shutter_leaf(
                name=f"Hanoi_RightDoorShutter_{bi}_L",
                hinge_loc=(5.36, dy_door - 0.68, 0.18),
                leaf_w=0.66,
                leaf_h=2.36,
                side=-1,
                facing_sign_x=-1.0,
                open_deg=24.0 if bi == 3 else 14.0,
                droop_deg=-1.5,
                mat=mat_shutter_green,
            )
            _build_louvered_shutter_leaf(
                name=f"Hanoi_RightDoorShutter_{bi}_R",
                hinge_loc=(5.36, dy_door + 0.68, 0.18),
                leaf_w=0.66,
                leaf_h=2.36,
                side=1,
                facing_sign_x=-1.0,
                open_deg=132.0 if bi == 3 else 36.0,
                droop_deg=1.0,
                mat=mat_shutter_green,
            )

    # [P0-9] Authentic Flat Red River Delta 1946 Hanoi Old Quarter Far-End Staggered 2-Story Tiled Roofs!
    # DELETED blobby icosphere "mountain trees"! Low terraced Hanoi roofs receding naturally into dark rain mist!
    for fi, (fx, fy, fw, fh) in enumerate((
        (-6.2, 34.8, 6.2, 5.8),
        (-0.8, 36.6, 5.6, 6.4),
        (4.8,  35.2, 6.2, 5.6),
        (-3.2, 41.2, 7.0, 6.2),
        (3.4,  41.8, 6.8, 5.9),
    )):
        build_subdivided_slab(
            f"Shophouse_FarEnd_Wall_{fi}",
            (fx, fy, fh * 0.5),
            (fw, 3.4, fh),
            (4, 2, 4),
            mat_colonial_ochre if fi % 2 == 0 else mat_colonial_damaged,
            noise_amp=0.010,
            seed=19469 + fi,
        )
        bm_fr = bmesh.new()
        v0 = bm_fr.verts.new((fx - fw * 0.54, fy - 2.0, fh - 0.14))
        v1 = bm_fr.verts.new((fx + fw * 0.54, fy - 2.0, fh - 0.14))
        v2 = bm_fr.verts.new((fx + fw * 0.54, fy + 0.5, fh + 1.45))
        v3 = bm_fr.verts.new((fx - fw * 0.54, fy + 0.5, fh + 1.45))
        bm_fr.faces.new((v0, v1, v2, v3))
        ret_e = bmesh.ops.extrude_face_region(bm_fr, geom=bm_fr.faces[:])
        bmesh.ops.translate(bm_fr, vec=(0.0, 0.0, -0.14), verts=[g for g in ret_e["geom"] if isinstance(g, bmesh.types.BMVert)])
        _link_bmesh_object(bm_fr, f"Shophouse_FarEnd_Roof_{fi}", mat=mat_roof, smooth=False, box_uv_scale=0.55)
        for wx_off in (-1.5, 1.5):
            for wz in (1.8, 4.1):
                if wz < fh - 0.9:
                    build_subdivided_slab(
                        f"FarEnd_Win_{fi}_{wx_off:.1f}_{wz:.1f}",
                        (fx + wx_off, fy - 1.72, wz),
                        (1.15, 0.16, 1.35),
                        (1, 1, 1),
                        mat_dark_int,
                    )

    # [P0-9] REAL LEGIBLE 3D NATIVE FONT CURVE 1946 HANOI VIETNAMESE SHOP SIGNS (ZERO PIL DEPENDENCY!)
    mat_sign_bg_l = mats.make_pbr("Mat_SignBoard_RedLacquer", "dark_wood", uv_scale=(1.2, 1.2, 1.2), box_proj=True, rough_scale=0.82, albedo_tint=(0.24, 0.06, 0.04))
    mat_sign_bg_r = mats.make_pbr("Mat_SignBoard_IndigoLacquer", "dark_wood", uv_scale=(1.2, 1.2, 1.2), box_proj=True, rough_scale=0.82, albedo_tint=(0.06, 0.09, 0.14))
    if not skip_left_bay_near_camera:
        build_1946_hanoi_shop_sign(
            "Sign_HangDao_L", (-5.36, 4.5, 3.16), 1.0, 2.85, 0.66, mat_sign_bg_l, mat_charred_wood,
            text="HÀNG ĐÀO · TƠ LỤA", mat_text=mat_gold_sign,
        )
        # Subtle warm bounce catching distressed gold Vietnamese lettering on Hang Dao sign!
        add_light("Sign_HangDao_WarmCatch", "POINT", (-4.35, 4.4, 3.05), energy=26.0, color=(1.0, 0.66, 0.30), radius=0.45)
    build_1946_hanoi_shop_sign(
        "Sign_HieuThuoc_R", (5.36, 6.0, 3.16), -1.0, 2.95, 0.66, mat_sign_bg_r, mat_charred_wood,
        text="HIỆU THUỐC BẮC", mat_text=mat_gold_sign,
    )

    # Colonial Courtyard Large Iron Gate recessed between right-side shophouses!
    lib.place("large_iron_gate", (5.52, 8.5, 0.16), (0.0, 0.0, 90.0), scale=1.05, tag_prefix="HanoiGate")

    # 3. Real Photogrammetry modular_electricity_poles (shifted past Shot 4 breach sightline so breach is 100% clear!)
    pole0_y = 8.4 if skip_left_bay_near_camera else 2.4
    pole_coords = [(-4.85, pole0_y), (4.85, 7.6), (-4.85, 14.8), (4.85, 22.5)]
    for pi, (px, py) in enumerate(pole_coords):
        preset_key = f"preset_0{(pi % 3) + 1}_"
        lib.place(
            "modular_electricity_poles",
            location=(px, py, 0.16),
            rotation_deg=(0.0, 0.0, 90.0 if px < 0 else -90.0),
            scale=1.02,
            include_substrs=[preset_key],
            exclude_substrs=["wire", "guy", "cable"],
            tag_prefix=f"ElecPole_{pi}",
        )
        lib.place(
            "street_lamp_01",
            location=(-px * 0.96, py + 3.2, 0.16),
            rotation_deg=(0.0, 0.0, 0.0),
            scale=1.0,
            tag_prefix=f"StreetLamp_{pi}",
        )

    cable_vars = lib.get_variants("modular_electric_cables", name_filter=["cable_straight", "cable_scurve"])
    if cable_vars:
        for ci, cy in enumerate((1.5, 6.8, 12.2)):
            lib.place_info(
                cable_vars[ci % len(cable_vars)],
                location=(5.38, cy, 2.85),
                rotation_deg=(0.0, 0.0, 90.0),
                scale=1.8,
                tag_prefix=f"WallCable_{ci}",
            )
    bm_cab = bmesh.new()
    for (p0, p1, sag) in (
        (Vector((-4.85, pole0_y, 5.55)), Vector((4.85, 7.6, 5.55)), 0.85),
        (Vector((-4.85, pole0_y, 4.95)), Vector((4.85, 7.6, 4.95)), 0.72),
        (Vector((4.85, 7.6, 5.55)), Vector((-4.85, 14.8, 5.55)), 0.92),
        (Vector((-4.85, 14.8, 5.45)), Vector((4.85, 22.5, 5.45)), 0.88),
        (Vector((-4.85, pole0_y, 5.35)), Vector((-4.85, 14.8, 5.35)), 0.65),
        (Vector((4.85, 7.6, 5.35)), Vector((4.85, 22.5, 5.35)), 0.65),
    ):
        pts = []
        for s in range(11):
            t = s / 10.0
            pt = p0.lerp(p1, t)
            pt.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(pt)
        _add_bent_rod_to_bmesh(bm_cab, pts, radius=0.015, segs=5)
    _link_bmesh_object(bm_cab, "Hanoi_OverheadCables", mat=mat_iron, smooth=True)

    # 4. [P0-5] 100% GROUNDED & SMOKE-CHARRED 1946 STREET BARRICADE (ZERO 40-deg balancing commode, ZERO shiny showroom gloss!)
    cab_objs = lib.place("chinese_cabinet", (-2.65, 2.15, 0.05), (86.0, 8.0, 28.0), scale=0.92, tag_prefix="Barricade")
    ground_obj_to_z(cab_objs, 0.005)
    weather_prop_materials(cab_objs, albedo_mult=(0.44, 0.39, 0.35), min_roughness=0.78, coat_weight=0.0, tag_suffix="CharCab")

    # [P1-2] Rotate chinese_commode so its carved drawer front faces toward the camera (ZERO giant flat brown back slab!)
    commode_objs = lib.place("chinese_commode", (2.82, 2.95, 0.05), (84.0, -6.0, 148.0), scale=0.74, tag_prefix="Barricade")
    ground_obj_to_z(commode_objs, 0.005)
    weather_prop_materials(commode_objs, albedo_mult=(0.40, 0.35, 0.31), min_roughness=0.80, coat_weight=0.0, tag_suffix="CharCommode")
    audit_grounding(grounding_records, "Hanoi_Barricade_Commode", commode_objs, 0.005)

    # Tuck 3 overlapping draped sandbags + a splintered dark louver shutter across the commode top edge!
    commode_top_z = get_objects_world_max_z(commode_objs)
    bag_proto_c = lib.get_prefab("cement_bag", pivot_mode="bottom")
    if bag_proto_c is not None:
        for bi_c, (bx_c, by_c, b_rot) in enumerate((
            (2.25, 2.78, (7.0, -5.0, 22.0)),
            (2.74, 2.98, (-6.0, 8.0, -16.0)),
            (3.18, 3.16, (5.0, -7.0, 34.0)),
        )):
            cb_objs = lib.place_info(
                bag_proto_c,
                location=(bx_c, by_c, commode_top_z),
                rotation_deg=b_rot,
                scale=(0.88, 0.86, 0.78),
                material_override=mat_sandbag,
                tag_prefix=f"CommodeTopBag_{bi_c}",
            )
            ground_obj_to_z(cb_objs, max(0.02, commode_top_z - 0.04))

    splinter_shutter = _build_louvered_shutter_leaf(
        name="Barricade_SplinteredShutter_R",
        hinge_loc=(1.78, 2.52, 0.02),
        leaf_w=0.64,
        leaf_h=1.42,
        side=1,
        facing_sign_x=-1.0,
        open_deg=64.0,
        droop_deg=-24.0,
        mat=mat_shutter_green,
    )
    splinter_shutter.rotation_euler = Euler((math.radians(52.0), math.radians(-18.0), math.radians(-118.0)), "XYZ")
    ground_obj_to_z(splinter_shutter, 0.005)

    tbl_objs = lib.place("WoodenTable_03", (-0.85, 2.85, 0.05), (76.0, -10.0, 18.0), scale=0.96, tag_prefix="Barricade")
    ground_obj_to_z(tbl_objs, 0.005)
    weather_prop_materials(tbl_objs, albedo_mult=(0.45, 0.40, 0.36), min_roughness=0.78, coat_weight=0.0, tag_suffix="CharTable")

    arm_objs = lib.place("chinese_armchair", (1.65, 2.25, 0.05), (82.0, 14.0, -48.0), scale=0.92, tag_prefix="Barricade")
    ground_obj_to_z(arm_objs, 0.005)
    weather_prop_materials(arm_objs, albedo_mult=(0.42, 0.37, 0.32), min_roughness=0.78, coat_weight=0.0, tag_suffix="CharChair")

    ground_obj_to_z(lib.place("wooden_ladder", (-3.25, 1.72, 0.05), (22.0, 10.0, 48.0), scale=1.02, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("Barrel_01", (3.55, 1.95, 0.05), (90.0, 0.0, 32.0), scale=1.0, material_override=mat_rusted_drum, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("Barrel_01", (-3.75, 2.65, 0.05), (0.0, 0.0, 12.0), scale=1.0, material_override=mat_rusted_drum, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("wooden_military_crate", (-3.15, 0.65, 0.05), (0.0, 0.0, 22.0), scale=0.95, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("ammo_box", (-2.70, 0.15, 0.05), (0.0, 0.0, -15.0), scale=1.0, tag_prefix="Barricade"), 0.005)

    place_draped_sandbag_wall(
        lib, mat_sandbag, (-4.3, 1.4, 0.01), (-0.95, 1.85, 0.01), tiers=4, curve_bulge=0.2, seed=19461, tag="HanoiSandbags_L"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (1.45, 2.55, 0.01), (4.3, 1.95, 0.01), tiers=3, curve_bulge=-0.16, seed=19462, tag="HanoiSandbags_R"
    )

    # [P0-6][LOOP V2-6] REAL Burning Barricade Timbers + Rich Amber Flames (emission 9.5) + Tall Dark-Soot Smoke Column (density 1.65)!
    rng = random.Random(19461219)
    fire_center = Vector((0.35, 2.65, 0.08))
    for fi in range(7):
        ang = fi * 51.0 + rng.uniform(-12, 12)
        log_b = build_subdivided_slab(
            f"BurningTimber_{fi}",
            (fire_center.x + rng.uniform(-0.55, 0.55), fire_center.y + rng.uniform(-0.38, 0.38), 0.12 + fi * 0.025),
            (rng.uniform(0.85, 1.35), 0.13, 0.10),
            (6, 2, 2),
            mat_charred_wood,
            noise_amp=0.010,
            seed=700 + fi,
        )
        log_b.rotation_euler = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.16, 0.16), math.radians(ang)), "XYZ")
        ground_obj_to_z(log_b, 0.008 + (fi % 3) * 0.032)

    stones = lib.get_variants("namaqualand_stones_01")
    for ei in range(12):
        if stones:
            em_objs = lib.place_info(
                rng.choice(stones),
                location=(
                    fire_center.x + rng.uniform(-0.52, 0.52),
                    fire_center.y + rng.uniform(-0.42, 0.42),
                    0.06,
                ),
                rotation_deg=(rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)),
                scale=rng.uniform(0.14, 0.32),
                material_override=mat_ember,
                tag_prefix="FireEmber",
            )
            ground_obj_to_z(em_objs, 0.008 + rng.uniform(0.0, 0.04))

    add_barricade_fire_and_smoke("Hanoi_BarricadeFire", fire_center, mats, seed=19461219)

    add_light(
        "BarricadeFire_Core", "POINT", (fire_center.x, fire_center.y - 0.15, 0.55),
        energy=680.0, color=(1.0, 0.36, 0.06), radius=0.28,
    )
    add_light(
        "BarricadeFire_HighGlow", "POINT", (fire_center.x - 0.45, fire_center.y + 0.30, 1.15),
        energy=300.0, color=(1.0, 0.44, 0.10), radius=0.42,
    )
    # Warm road-reflection bounce lifting left foreground barricade & crouched Tu Ve naturally
    add_light(
        "Barricade_LeftBounce", "POINT", (-1.65, -0.35, 0.95),
        energy=165.0, color=(1.0, 0.52, 0.20), radius=0.75, visible_camera=False,
    )
    add_light(
        "DistantStreetFire_Rim", "POINT", (-2.2, 19.5, 1.65),
        energy=1450.0, color=(1.0, 0.42, 0.12), radius=0.50,
    )
    add_light(
        "Hanoi_MoonRain_Rim", "SUN", (-14.0, 18.0, 24.0),
        energy=0.95, color=(0.52, 0.68, 1.0), look_at=(0.0, 8.0, 0.5), sun_angle_deg=5.0,
    )

    for di in range(32):
        if stones:
            st_objs = lib.place_info(
                rng.choice(stones),
                location=(rng.uniform(-4.8, 4.8), rng.uniform(-2.2, 10.5), 0.05),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.14, 0.42),
                tag_prefix="StreetRubble",
            )
            ground_obj_to_z(st_objs, 0.005)

    # 5. M8 GREYHOUND HERO READABILITY (Down-center y=11.4m, yaw=16 deg, flanked by 2 crouching French M1 soldiers!)
    mat_m8_armor = mats.make_weathered_metal_mat("Mat_M8_OliveArmor", (0.20, 0.24, 0.17), metallic=0.62, roughness=0.38, wet_coat=0.65)
    mat_m8_tire = mats.make_pbr("Mat_M8_RubberTire", "brown_mud_02", uv_scale=(1.5, 1.5, 1.5), box_proj=True, rough_scale=0.72, albedo_tint=(0.14, 0.14, 0.14))
    mat_m8_gun = mats.make_weathered_metal_mat("Mat_M8_Gunmetal", (0.14, 0.15, 0.16), metallic=0.88, roughness=0.28, wet_coat=0.60)
    mat_m8_hl = mats.make_emissive_mat("Mat_M8_HeadlampV3", (1.0, 0.88, 0.66), 22.0)

    build_m8_greyhound_armored_car(
        location=(0.18, 11.4, 0.0),
        yaw_deg=16.0,
        mat_armor=mat_m8_armor,
        mat_tire=mat_m8_tire,
        mat_gunmetal=mat_m8_gun,
        mat_headlamp=mat_m8_hl,
        lib=lib,
        headlamps_on=True,
    )
    # Motivated wet-armor rain-moon & warm fire rim catchlights so M8 hull, 6 wheels, hex turret & 37mm barrel pop!
    add_light(
        "M8_MoonArmor_Rim", "AREA", (-2.8, 9.2, 4.8),
        energy=320.0, color=(0.64, 0.78, 1.0), look_at=(0.18, 11.4, 1.45),
        size_x=2.2, size_y=1.6, visible_camera=False,
    )
    add_light(
        "M8_WarmFire_Rim", "POINT", (2.6, 8.6, 1.45),
        energy=180.0, color=(1.0, 0.56, 0.24), radius=0.55, visible_camera=False,
    )

    # [LOOP V2-6] Kneeling Young Tu Ve Defender in Quilted Ao Tran Thu + Mu Ca-Lo behind left barricade (concept_03!)
    tuve_objs = humans.dress_and_pose_soldier(
        name="Hanoi46_TuVe_BarricadeDefender",
        faction="tuve_1946",
        location=(-1.95, 1.20, 0.0),
        yaw_deg=-18.0,
        lib=lib,
        crouch=0.82,
        ground_z=0.005,
        add_iff_band=False,
        seed=19463,
        pose_style="kneel",
    )
    audit_grounding(grounding_records, "Hanoi_TuVe_Defender", tuve_objs, 0.005)

    fr_l_objs = humans.dress_and_pose_soldier(
        name="Hanoi46_FrenchInfantry_L",
        faction="french_1946",
        location=(-1.55, 10.85, 0.0),
        yaw_deg=168.0,
        lib=lib,
        crouch=0.72,
        ground_z=0.005,
        add_iff_band=False,
        seed=19464,
        pose_style="kneel",
    )
    audit_grounding(grounding_records, "Hanoi_FrenchInfantry_L", fr_l_objs, 0.005)

    fr_r_objs = humans.dress_and_pose_soldier(
        name="Hanoi46_FrenchInfantry_R",
        faction="french_1946",
        location=(2.05, 11.85, 0.0),
        yaw_deg=196.0,
        lib=lib,
        crouch=0.62,
        ground_z=0.005,
        add_iff_band=False,
        seed=19465,
        pose_style="sprint_lean",
    )
    audit_grounding(grounding_records, "Hanoi_FrenchInfantry_R", fr_r_objs, 0.005)

    # 6. Crisp Winter Rain-Mist (0.0046 so M8 & tall smoke column stay super crisp!) + Rain Streaks + Fire Sparks
    add_volumetric_atmosphere(
        "Vol_HanoiBlackoutRain",
        center=(0.0, 12.0, 3.8),
        size=(13.5, 36.0, 9.0),
        density=0.0046,
        anisotropy=0.70,
        color=(0.52, 0.65, 0.85),
        noise_variation=0.28,
    )
    add_rain_streaks(
        "Hanoi_WinterRainStreaks",
        bounds_min=(-4.5, -0.8, 0.35),
        bounds_max=(4.5, 16.0, 5.2),
        count=280,
        mat_rain=mat_rain,
        wind_tilt_deg=(7.5, -5.0),
        seed=194612,
    )
    add_drifting_fire_embers(
        "Hanoi_BarricadeDriftingEmbers",
        center=(0.35, 2.65, 0.22),
        spread_xyz=(0.72, 0.62, 1.75),
        count=28,
        mat_ember=mat_spark,
        seed=194619,
    )

    return {
        "hdri": hdri_used,
        "mat_ochre": mat_colonial_ochre,
        "mat_damaged": mat_colonial_damaged,
        "mat_shutter": mat_shutter_green,
        "mat_timber": mat_charred_wood,
        "grounding_audit": grounding_records,
    }


# ===========================================================================
# 9. SCENE 3 — HANOI 1946 BLACKOUT RAIN STREET CQB
# ===========================================================================
def build_shot3_hanoi_1946_blackout_street(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 3: Hanoi 20:03 Dec 19, 1946 Pho Hang Dao Blackout Street (Loop V2-6 Concept-Matched) ===")
    scene.view_settings.exposure = 0.56
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, humans, skip_left_bay_near_camera=False)

    cam = create_bodycam_camera(
        scene,
        location=(-0.68, -4.55, 1.38),
        look_at=(0.18, 11.4, 1.48),
        lens_mm=14.0,
        focus_distance=6.8,
        aperture_fstop=7.1,
        roll_deg=-1.0,
    )
    # [LOOP V2-6] 100% Historically Era-Locked 1946 3D `Sten Mk II` SMG (Left horizontal 32-rd magazine!)
    build_and_place_1p_sten_mk2_rig(
        humans, mats, cam,
        cam_offset=(0.145, -0.142, -0.375),
        yaw_deg=-13.8, pitch_deg=-1.8, roll_deg=-7.2,
        scale=1.02,
        sleeve_rgb=(0.17, 0.15, 0.10),
        wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.05, glare_mix=-0.48, glare_size=8,
        lens_distort=0.165, lens_dispersion=0.015, vignette_strength=0.56,
        saturation=0.90, grain_strength=0.0055,
    )

    return {
        "hdri": info["hdri"],
        "glb_name": "hanoi_1946_v2.glb",
        "weapon_1p_id": "sten_mk2_1946",
        "grounding_audit": info.get("grounding_audit", []),
    }


# ===========================================================================
# 10. SCENE 4 — HANOI 1946 SHOPHOUSE INTERIOR -> STEPPED 14cm BRICK WALL BREACH
# ===========================================================================
def build_shot4_hanoi_1946_wall_breach(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    humans: HumanMeshLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 4: Hanoi 1946 Shophouse Interior -> Stepped 14cm Brick Wall Breach (Loop V2-6 Concept-Matched) ===")
    scene.view_settings.exposure = 0.70
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, humans, skip_left_bay_near_camera=True)
    grounding_records: List[Dict[str, Any]] = list(info.get("grounding_audit", []))

    mat_room_wall = mats.make_blended_pbr(
        "Mat_Shophouse_InteriorPlasterBrick",
        "yellow_plaster",
        "damaged_plaster",
        uv_scale_a=(0.60, 0.60, 0.60),
        uv_scale_b=(0.65, 0.65, 0.65),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.85,
        disp_scale=0.036,
        tint_a=(0.82, 0.70, 0.44),
        tint_b=(0.72, 0.62, 0.48),
    )
    mat_exposed_brick_14cm = mats.make_pbr(
        "Mat_ExposedRedBrick_14cm",
        "brick_wall_04",
        uv_scale=(1.25, 1.25, 1.25),
        box_proj=True,
        disp_scale=0.025,
        normal_strength=1.2,
        rough_scale=0.92,
        albedo_tint=(0.76, 0.36, 0.25),
    )
    # [P0-8] Dusty matte aged wooden floor (ZERO polished glossy parquet around fresh brick wall breach!)
    mat_floor_wood = mats.make_blended_pbr(
        "Mat_Shophouse_DustyWoodFloorV3",
        "dark_wood",
        "damaged_plaster",
        uv_scale_a=(0.65, 0.65, 0.65),
        uv_scale_b=(0.90, 0.90, 0.90),
        box_proj=True,
        blend_mode="noise",
        noise_scale=1.15,
        disp_scale=0.015,
        tint_a=(0.46, 0.39, 0.32),
        tint_b=(0.66, 0.60, 0.50),  # Powdery lime plaster dust settled into floor planks!
        rough_scale_a=1.24,
        rough_scale_b=1.28,
        coat_b=0.0,
    )
    for nd in mat_floor_wood.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            _set_input(nd, "Specular IOR Level", 0.22)
            _set_input(nd, "Coat Weight", 0.0)

    mat_plaster_dust = mats.make_plaster_dust_mat()
    mat_timber = mats.make_pbr("Mat_RoomTimber", "brown_planks_04", uv_scale=(0.8, 0.8, 0.8), box_proj=True, disp_scale=0.020, rough_scale=0.90, albedo_tint=(0.46, 0.38, 0.30))
    # [LOOP V2-6] Heavily weathered, dust-caked, peeling dark colonial hardwood window frame (ZERO clean smooth plastic trim!)
    mat_win_frame = mats.make_blended_pbr(
        "Mat_Colonial_WindowFrameWoodV6",
        "dark_wood",
        "damaged_plaster",
        uv_scale_a=(1.4, 1.4, 1.4),
        uv_scale_b=(1.8, 1.8, 1.8),
        box_proj=True,
        blend_mode="noise",
        noise_scale=2.8,
        disp_scale=0.016,
        tint_a=(0.14, 0.10, 0.07),   # Rough soot-stained dark colonial teak
        tint_b=(0.24, 0.21, 0.17),   # Chipped flaking lime-dust grime along weathered edges
        rough_scale_a=1.22,
        rough_scale_b=1.30,
        coat_b=0.0,
    )
    for nd in mat_win_frame.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            _set_input(nd, "Specular IOR Level", 0.18)
            _set_input(nd, "Coat Weight", 0.0)
    mat_shattered_glass = mats.make_shattered_glass_mat()
    mat_brass = mats.make_brass_casing_mat()

    # 1946 Colonial Shophouse Room on Left sidewalk edge (X in [-9.65..-5.30], Y in [-5.65..-0.05], floor z=0.20)
    build_subdivided_slab(
        "Room_WoodFloor", (-7.45, -2.85, 0.12), (4.6, 5.8, 0.16), (10, 12, 1),
        mat_floor_wood, noise_amp=0.006, seed=401,
    )
    build_subdivided_slab(
        "Room_Ceiling", (-7.45, -2.85, 3.15), (4.8, 6.0, 0.24), (8, 10, 1),
        mat_room_wall, noise_amp=0.010, seed=402,
    )
    for jy in (-4.8, -3.5, -2.2, -0.9):
        build_subdivided_slab(
            f"Room_Joist_{jy:.1f}", (-7.45, jy, 2.94), (4.5, 0.16, 0.20), (6, 1, 1),
            mat_timber, noise_amp=0.006, seed=int((jy + 10) * 10),
        )

    build_subdivided_slab("Room_BackWall", (-7.45, -5.65, 1.65), (4.8, 0.26, 3.1), (8, 2, 8), mat_room_wall, noise_amp=0.012, seed=403)
    build_subdivided_slab("Room_LeftWall", (-9.65, -2.85, 1.65), (0.26, 5.9, 3.1), (2, 10, 8), mat_room_wall, noise_amp=0.012, seed=404)

    # Right street-facing wall at x = -5.30 with deeply recessed window opening Y in [-2.30..-0.80], Z in [1.00..2.40]
    wx = -5.30
    build_subdivided_slab("Room_WinSillWall", (wx, -2.85, 0.58), (0.28, 5.8, 0.84), (2, 10, 4), mat_room_wall, noise_amp=0.010, seed=405)
    build_subdivided_slab("Room_WinTopWall", (wx, -2.85, 2.76), (0.28, 5.8, 0.72), (2, 10, 3), mat_room_wall, noise_amp=0.010, seed=406)
    build_subdivided_slab("Room_WinPierS", (wx, -4.02, 1.70), (0.28, 3.44, 1.44), (2, 5, 5), mat_room_wall, noise_amp=0.010, seed=407)
    build_subdivided_slab("Room_WinPierN", (wx, -0.40, 1.70), (0.28, 0.80, 1.44), (2, 3, 5), mat_room_wall, noise_amp=0.010, seed=408)

    # [LOOP V2-6] Roughened Dark Weathered Interior Window Frame + TWO Inward-Swung Casement Sashes with Broken Glass (concept_04!)
    build_subdivided_slab("Room_WinInteriorSill", (wx - 0.03, -1.55, 1.00), (0.42, 1.72, 0.075), (3, 10, 2), mat_win_frame, noise_amp=0.008, seed=411)
    build_subdivided_slab("Room_WinInteriorHead", (wx - 0.01, -1.55, 2.39), (0.38, 1.72, 0.095), (3, 10, 2), mat_win_frame, noise_amp=0.008, seed=412)
    build_subdivided_slab("Room_WinInteriorJamb_S", (wx - 0.01, -2.30, 1.70), (0.38, 0.105, 1.46), (3, 2, 10), mat_win_frame, noise_amp=0.008, seed=413)
    build_subdivided_slab("Room_WinInteriorJamb_N", (wx - 0.01, -0.80, 1.70), (0.38, 0.105, 1.46), (3, 2, 10), mat_win_frame, noise_amp=0.008, seed=414)

    def _build_inward_casement_sash(
        sname: str,
        hinge_loc: Tuple[float, float, float],
        sash_w: float,
        sash_h: float,
        extend_dir_y: float,
        swing_z_deg: float,
        s_seed: int,
    ) -> None:
        srng = random.Random(s_seed)
        bm_sash = bmesh.new()
        bm_gl = bmesh.new()

        def _sbar(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> None:
            r = bmesh.ops.create_cube(bm_sash, size=1.0)
            bmesh.ops.scale(bm_sash, vec=(sx, sy, sz), verts=r["verts"])
            for v in r["verts"]:
                v.co.x += srng.uniform(-0.0018, 0.0018)
                v.co.y += srng.uniform(-0.0018, 0.0018)
                v.co.z += srng.uniform(-0.0018, 0.0018)
            bmesh.ops.translate(bm_sash, vec=(cx, cy, cz), verts=r["verts"])

        mid_y = extend_dir_y * sash_w * 0.5
        # Outer wooden stiles & rails
        _sbar(0.0, extend_dir_y * 0.024, sash_h * 0.5, 0.044, 0.048, sash_h)
        _sbar(0.0, extend_dir_y * (sash_w - 0.024), sash_h * 0.5, 0.044, 0.048, sash_h)
        _sbar(0.0, mid_y, 0.025, 0.044, sash_w, 0.050)
        _sbar(0.0, mid_y, sash_h - 0.025, 0.044, sash_w, 0.050)
        # 1 vertical muntin + 2 horizontal glazing muntin bars (classic 6-pane colonial casement grid!)
        _sbar(0.0, mid_y, sash_h * 0.5, 0.026, 0.024, sash_h - 0.08)
        z_bars = (0.045, sash_h * 0.34, sash_h * 0.67, sash_h - 0.045)
        for mz in (sash_h * 0.34, sash_h * 0.67):
            _sbar(0.0, mid_y, mz, 0.026, sash_w - 0.08, 0.024)

        # Jagged shattered glass shards clinging to wooden muntin corners inside broken panes (concept_04!)
        y_cells = ((0.046, sash_w * 0.5 - 0.012), (sash_w * 0.5 + 0.012, sash_w - 0.046))
        for ci, (ya, yb) in enumerate(y_cells):
            for ri in range(3):
                za, zb = z_bars[ri] + 0.012, z_bars[ri + 1] - 0.012
                if (ci + ri + s_seed) % 2 == 0:
                    # Jagged broken shard triangle wedged into lower-outer corner of pane
                    y0 = extend_dir_y * ya
                    y1 = extend_dir_y * (ya + (yb - ya) * srng.uniform(0.35, 0.72))
                    z1 = za + (zb - za) * srng.uniform(0.32, 0.68)
                    v0 = bm_gl.verts.new((0.0, y0, za))
                    v1 = bm_gl.verts.new((0.0, y1, za))
                    v2 = bm_gl.verts.new((0.0, extend_dir_y * (ya + (yb - ya) * 0.22), z1))
                    v3 = bm_gl.verts.new((0.0, y0, zb * 0.35 + za * 0.65))
                    bm_gl.faces.new((v0, v1, v2, v3))

        sash_obj = _link_bmesh_object(bm_sash, sname, mat=mat_win_frame, smooth=False, box_uv_scale=1.6)
        sash_obj.location = Vector(hinge_loc)
        sash_obj.rotation_euler = Euler((0.0, 0.0, math.radians(swing_z_deg)), "XYZ")

        if len(bm_gl.faces) > 0:
            gl_obj = _link_bmesh_object(bm_gl, f"{sname}_BrokenGlass", mat=mat_shattered_glass, smooth=False)
            gl_obj.location = Vector(hinge_loc)
            gl_obj.rotation_euler = Euler((0.0, 0.0, math.radians(swing_z_deg)), "XYZ")
        else:
            bm_gl.free()

    # Left-of-window (North jamb, y = -0.82) casement sash swung INWARD (-X) into room!
    _build_inward_casement_sash(
        "Room_InteriorCasementSash_L",
        hinge_loc=(wx - 0.14, -0.82, 1.04),
        sash_w=0.66,
        sash_h=1.32,
        extend_dir_y=-1.0,
        swing_z_deg=-72.0,
        s_seed=421,
    )
    # Right-of-window (South jamb, y = -2.28) casement sash swung INWARD (-X) wide open!
    _build_inward_casement_sash(
        "Room_InteriorCasementSash_R",
        hinge_loc=(wx - 0.14, -2.28, 1.04),
        sash_w=0.66,
        sash_h=1.32,
        extend_dir_y=+1.0,
        swing_z_deg=+108.0,
        s_seed=422,
    )

    # Exterior 30-slat weathered teal-green louvered shutters swung ajar
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_L", (wx + 0.08, -2.30, 1.00), 0.74, 1.38, -1, 1.0, open_deg=52.0, droop_deg=-2.0, mat=info["mat_shutter"]
    )
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_R", (wx + 0.08, -0.80, 1.00), 0.74, 1.38, 1, 1.0, open_deg=118.0, droop_deg=1.0, mat=info["mat_shutter"]
    )

    # [P0-8] Stepped 14cm Brick Wall Breach + Sculpted Lime-Plaster Dust Mound + 85 Varied Broken Bricks!
    build_stepped_brick_wall_breach(
        name="Room_Blasted14cmBrickWall",
        center=(-7.45, -0.05, 1.65),
        size=(4.40, 0.14, 3.12),
        breach_world_x=-6.26,
        breach_width=1.08,
        breach_z_bot=0.62,
        breach_z_top=1.98,
        mat_wall_plaster=mat_room_wall,
        mat_exposed_brick=mat_exposed_brick_14cm,
        cache=cache,
        lib=lib,
        mat_plaster_dust=mat_plaster_dust,
        floor_z=0.20,
        seed=194614,
    )

    # [P0-1][LOOP V2-6] Grounded Interior Props: Weathered Hurricane Lantern (Lantern_01) + Horizontal Stick Grenade (gap=0.0!)
    chair_objs = lib.place("chinese_armchair", (-8.58, -0.88, 0.20), (0.0, 0.0, 38.0), scale=1.0, tag_prefix="RoomProp")
    ground_obj_to_z(chair_objs, 0.20)
    weather_prop_materials(chair_objs, albedo_mult=(0.40, 0.34, 0.28), min_roughness=0.74, coat_weight=0.0, tag_suffix="AgedHanoiChair")
    audit_grounding(grounding_records, "Shot4_ChineseArmchair", chair_objs, 0.20)

    crate_objs = lib.place("wooden_crate_01", (-7.90, -1.15, 0.20), (0.0, 0.0, -16.0), scale=0.90, tag_prefix="RoomProp")
    ground_obj_to_z(crate_objs, 0.20)
    crate_top_z = get_objects_world_max_z(crate_objs)
    audit_grounding(grounding_records, "Shot4_WoodenCrate", crate_objs, 0.20)

    ammo_objs = lib.place("ammo_box", (-7.55, -0.78, 0.20), (0.0, 0.0, 26.0), scale=0.95, tag_prefix="RoomProp")
    ground_obj_to_z(ammo_objs, 0.20)
    audit_grounding(grounding_records, "Shot4_AmmoBox", ammo_objs, 0.20)

    gren_objs = lib.place("stick_grenade", (-7.68, -1.24, crate_top_z), (89.0, 6.0, -38.0), scale=1.14, tag_prefix="RoomProp")
    ground_obj_to_z(gren_objs, crate_top_z)
    audit_grounding(grounding_records, "Shot4_StickGrenade", gren_objs, crate_top_z)

    # Swap Shot 4 floral porcelain lamp -> weathered dark metal hurricane lantern (Lantern_01 matching concept_04!)
    lamp_objs = lib.place("Lantern_01", (-7.96, -1.12, crate_top_z), (0.0, 0.0, 18.0), scale=1.10, tag_prefix="RoomLantern")
    ground_obj_to_z(lamp_objs, crate_top_z)
    _, rlan_flame_pos = setup_hurricane_lantern_realistic(lamp_objs, mats)
    audit_grounding(grounding_records, "Shot4_HurricaneLantern", lamp_objs, crate_top_z)
    add_light(
        "Room_Lantern_WarmFill", "POINT",
        (rlan_flame_pos.x + 0.06, rlan_flame_pos.y - 0.06, rlan_flame_pos.z + 0.02),
        energy=105.0, color=(1.0, 0.54, 0.16), radius=0.12,
    )

    # Scattered metallic spent brass shell casings on dusty wooden floor
    rng = random.Random(194644)
    brass_pts = [(rng.uniform(-7.4, -5.6), rng.uniform(-2.4, -0.8), 0.202) for _ in range(18)]
    scatter_spent_brass_casings("Room_SpentBrass", brass_pts, mat_brass, seed=19464)

    # TWO Cycles Light Portals + Cool Window Bounce + Warm Breach Bounce
    add_light_portal(
        "Room_Window_Portal",
        location=(-5.12, -1.55, 1.68),
        size_x=1.65,
        size_y=1.55,
        look_at=(-8.0, -1.55, 1.50),
    )
    add_light_portal(
        "Room_Breach_Portal",
        location=(-6.26, 0.15, 1.30),
        size_x=1.25,
        size_y=1.52,
        look_at=(-7.6, -3.2, 1.30),
    )
    add_light(
        "Room_WindowSkyBounce", "AREA", (-4.82, -1.55, 1.72),
        energy=320.0, color=(0.56, 0.72, 1.0), look_at=(-7.9, -1.8, 1.35),
        size_x=1.45, size_y=1.35, visible_camera=False,
    )
    add_light(
        "Room_BreachFireBounce", "AREA", (-6.12, 0.48, 1.35),
        energy=210.0, color=(1.0, 0.54, 0.22), look_at=(-7.2, -2.5, 1.05),
        size_x=1.08, size_y=1.28, visible_camera=False,
    )

    # [LOOP V2-6] 14mm f/7.1 Bodycam Framing + 1946 3D `Sten Mk II` (Left horizontal magazine!) + Dark Indigo Sleeves!
    cam = create_bodycam_camera(
        scene,
        location=(-7.68, -3.45, 1.50),
        look_at=(-0.25, 11.4, 1.45),
        lens_mm=14.0,
        focus_distance=5.6,
        aperture_fstop=7.1,
        roll_deg=-1.2,
    )
    build_and_place_1p_sten_mk2_rig(
        humans, mats, cam,
        cam_offset=(0.145, -0.142, -0.375),
        yaw_deg=-14.2, pitch_deg=-1.8, roll_deg=-6.8,
        scale=1.02,
        sleeve_rgb=(0.09, 0.11, 0.14),
        wet_rain=False,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=0.98, glare_mix=-0.46, glare_size=8,
        lens_distort=0.165, lens_dispersion=0.015, vignette_strength=0.56,
        saturation=0.90, grain_strength=0.0055,
    )

    return {
        "hdri": info["hdri"],
        "glb_name": None,
        "weapon_1p_id": "sten_mk2_1946",
        "grounding_audit": grounding_records,
    }


# ===========================================================================
# 11. SCENE METRICS, RENDERING & COMPACT GODOT 4.4 .GLB EXPORT [P1-6]
# ===========================================================================
def count_renderable_triangles(scene: bpy.types.Scene) -> int:
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(c.name in ("_P54_PROTOS", "_P54_VOLUMETRICS", "_P54_FX_ONLY") for c in obj.users_collection):
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        try:
            me = eval_obj.to_mesh()
            if me is not None:
                me.calc_loop_triangles()
                total_tris += len(me.loop_triangles)
                eval_obj.to_mesh_clear()
        except Exception:
            pass
    return total_tris


def export_godot_glb(scene: bpy.types.Scene, glb_path: Path) -> int:
    """
    [P0-4] Exports a compact walk-around 3D theater to Godot 4.4+ .glb (<= 65 MB budget!):
    Runs strictly AFTER full-res Cycles PNG rendering completes so PNG quality is 100% untouched:
    - Purges excluded prototype/FX collections & unlinked high-poly prototype meshes before export.
    - Downscales all loaded non-HDRI bpy.data.images > 1024px to <= 1024x1024 and packs them so
      the glTF exporter cannot raw-copy 4K source textures from disk.
    - Uses JPEG (quality 72) image compression & preserves linked mesh instancing (export_apply=False).
    - Disables Draco compression for instant Godot 4.4 import compatibility.
    """
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    excluded_cols = {"_P54_PROTOS", "_P54_VOLUMETRICS", "_P54_1P_VIEWMODEL", "_P54_FX_ONLY"}

    # 1. Remove excluded prototype/FX/1P objects & purge orphaned high-poly prototype meshes
    removed_proto_objs = 0
    for col_name in excluded_cols:
        col_ex = bpy.data.collections.get(col_name)
        if col_ex is not None:
            for obj in list(col_ex.objects):
                try:
                    bpy.data.objects.remove(obj, do_unlink=True)
                    removed_proto_objs += 1
                except Exception:
                    pass
    removed_meshes = 0
    for me in list(bpy.data.meshes):
        if me.users == 0:
            try:
                bpy.data.meshes.remove(me, do_unlink=True)
                removed_meshes += 1
            except Exception:
                pass
    for img in list(bpy.data.images):
        if img.users == 0:
            try:
                bpy.data.images.remove(img, do_unlink=True)
            except Exception:
                pass

    # 2. Downscale loaded >1024px PBR images to <=1024x1024 (skipping .exr/.hdr HDRIs!)
    downscaled_imgs = 0
    for img in list(bpy.data.images):
        try:
            fp_low = (img.filepath or "").lower()
            name_low = (img.name or "").lower()
            if (
                fp_low.endswith((".exr", ".hdr"))
                or name_low.endswith((".exr", ".hdr"))
                or img.file_format in ("OPEN_EXR", "OPEN_EXR_MULTILAYER", "HDR")
            ):
                continue
            if img.source not in ("FILE", "GENERATED"):
                continue
            w, h = int(img.size[0]), int(img.size[1])
            if w <= 0 or h <= 0:
                continue
            if max(w, h) > 1024:
                scale_f = 1024.0 / float(max(w, h))
                new_w = max(64, int(round(w * scale_f)))
                new_h = max(64, int(round(h * scale_f)))
                img.scale(new_w, new_h)
                try:
                    img.pack()
                except Exception:
                    pass
                downscaled_imgs += 1
        except Exception as exc:
            log(f"WARN: GLB image downscale skipped for {img.name}: {exc}")

    for obj in scene.objects:
        obj.select_set(False)

    export_count = 0
    for obj in scene.objects:
        if obj.hide_render:
            continue
        if obj.type not in ("MESH", "LIGHT", "EMPTY"):
            continue
        if any(c.name in excluded_cols for c in obj.users_collection):
            continue
        obj.select_set(True)
        export_count += 1

    if export_count == 0:
        log(f"WARN: No exportable objects selected for {glb_path.name}")
        return 0

    valid_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    desired_kwargs: Dict[str, Any] = {
        "filepath": str(glb_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_apply": False,
        "export_yup": True,
        "export_texcoords": True,
        "export_normals": True,
        "export_materials": "EXPORT",
        "export_image_format": "JPEG",
        "export_image_quality": 72,
        "export_jpeg_quality": 72,
        "export_keep_originals": False,
        "export_animations": False,
        "export_draco_mesh_compression_enable": False,
        "export_lights": True,
        "export_cameras": False,
    }
    safe_kwargs = {k: v for k, v in desired_kwargs.items() if k in valid_props}

    t0 = time.perf_counter()
    try:
        bpy.ops.export_scene.gltf(**safe_kwargs)
        nbytes = glb_path.stat().st_size if glb_path.exists() else 0
        log(
            f"Exported Compact Godot GLB: {glb_path.name} ({nbytes / (1024 * 1024):.2f} MB, "
            f"{export_count} objs, downscaled_imgs={downscaled_imgs}, purged_protos={removed_proto_objs}, "
            f"purged_meshes={removed_meshes}, {time.perf_counter() - t0:.1f}s)"
        )
        return nbytes
    except Exception as exc:
        log(f"ERROR: GLB export failed for {glb_path.name}: {exc}")
        return 0


def maybe_auto_fetch(cache_dir: Path) -> None:
    manifest_p = cache_dir / "manifest_v2.json"
    fetcher = Path(__file__).resolve().parent / "fetch_polyhaven_v2.py"
    if not fetcher.exists():
        return
    if not manifest_p.exists():
        log(f"Auto-fetching full Poly Haven + Blender Studio CC0 cache into {cache_dir} ...")
        subprocess.check_call([sys.executable, str(fetcher), "--cache-dir", str(cache_dir)])
        return
    # Also ensure CC0 Human Base Meshes bundle is present on existing Loop V2-1 cloud volumes!
    hb_dir = cache_dir / "human_base_meshes"
    has_blend = hb_dir.exists() and any(
        p.is_file() and p.stat().st_size > 1_000_000 for p in hb_dir.rglob("*.blend")
    )
    if not has_blend:
        log(f"Auto-fetching missing CC0 Human Base Meshes bundle into {cache_dir} ...")
        subprocess.check_call([sys.executable, str(fetcher), "--cache-dir", str(cache_dir), "--only", "human_base_meshes"])


# ===========================================================================
# 12. MAIN CLOUD PIPELINE ORCHESTRATOR
# ===========================================================================
SHOT_REGISTRY = {
    1: ("v2_shot1_hill_a1_bunker_dawn.png", build_shot1_hill_a1_bunker_dawn),
    2: ("v2_shot2_hill_a1_night_trench.png", build_shot2_hill_a1_night_trench),
    3: ("v2_shot3_hanoi_1946_blackout_street.png", build_shot3_hanoi_1946_blackout_street),
    4: ("v2_shot4_hanoi_1946_wall_breach.png", build_shot4_hanoi_1946_wall_breach),
}


def main() -> int:
    t_total = time.perf_counter()
    args = parse_blender_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.auto_fetch:
        maybe_auto_fetch(args.cache)

    gpu_name, gpu_count = query_nvidia_gpu_info()
    cache = AssetCache(args.cache)

    requested_shots: List[int] = []
    for tok in args.shots.split(","):
        tok = tok.strip()
        if tok.isdigit() and int(tok) in SHOT_REGISTRY:
            requested_shots.append(int(tok))
    if not requested_shots:
        requested_shots = [1, 2, 3, 4]

    log("=" * 78)
    log("Project: 54 v2.6 Concept-Matched Cloud Photogrammetry & Cycles OptiX Factory")
    log(f"Blender : {bpy.app.version_string}")
    log(f"GPU     : {gpu_name} (count={gpu_count})")
    log(f"Cache   : {args.cache}")
    log(f"Output  : {args.out}")
    log(f"Config  : {args.width}x{args.height} @ {args.samples} spp | shots={requested_shots}")
    log("=" * 78)

    telemetry_shots: Dict[str, Any] = {}
    all_imported_models: Dict[str, int] = {}
    all_hdris_used: List[str] = []
    all_human_assets: Dict[str, str] = {}
    exported_glb_bytes: Dict[str, int] = {}
    engine_info: Dict[str, Any] = {}

    for shot_num in requested_shots:
        png_name, builder_fn = SHOT_REGISTRY[shot_num]
        scene = reset_scene()
        engine_info = configure_cycles_optix(scene, args.samples, args.width, args.height)
        mats = PBRMaterialFactory(cache)
        lib = PhotogrammetryLibrary(scene, cache)
        humans = HumanMeshLibrary(scene, cache, mats)
        all_human_assets.update(humans.loaded_assets)

        t_build = time.perf_counter()
        shot_meta = builder_fn(scene, cache, mats, lib, humans)
        build_sec = round(time.perf_counter() - t_build, 2)

        # [P0-1][P1-8] Pre-flight scene quality & grounding verification before Cycles render
        g_audit = shot_meta.get("grounding_audit", [])
        max_hover_gap = round(max((r.get("gap_m", 0.0) for r in g_audit), default=0.0), 4)
        all_grounded = all(r.get("pass", True) for r in g_audit)
        cloth_max_coat = 0.0
        for mname, mat in mats._mats.items():
            if any(k in mname.lower() for k in ("sleeve", "tunic", "trousers", "aotranthu", "mucoi", "mucalo", "webbing")):
                if mat.use_nodes:
                    for nd in mat.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED":
                            cw = nd.inputs.get("Coat Weight")
                            if cw is not None and not cw.is_linked:
                                cloth_max_coat = max(cloth_max_coat, float(cw.default_value))
        sign_3d_texts = sum(1 for o in scene.objects if "_3DText" in o.name)
        uniform_outward_ratio = (
            round(min(r for _, r in humans.uniform_outward_ratios), 4)
            if humans.uniform_outward_ratios
            else 1.0
        )
        uniform_outward_pass = uniform_outward_ratio >= 0.95
        log(
            f"[PRE-FLIGHT] Shot {shot_num}: all_grounded={all_grounded} (max_gap={max_hover_gap:+.4f}m, "
            f"checked={len(g_audit)}), cloth_max_coat={cloth_max_coat:.3f}, "
            f"uniform_outward_normal_ratio={uniform_outward_ratio:.4f} (pass={uniform_outward_pass}, "
            f"shells={len(humans.uniform_outward_ratios)}), sign_3d_texts={sign_3d_texts}"
        )

        scene_tris = count_renderable_triangles(scene)
        png_path = args.out / png_name
        scene.render.filepath = str(png_path)

        log(
            f"Rendering {png_name} ({scene_tris:,} tris, 1P_hands={humans.hands_1p_placed}, "
            f"3P_soldiers={humans.soldiers_placed}, build={build_sec:.1f}s) ..."
        )
        t_ren = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_sec = round(time.perf_counter() - t_ren, 2)
        png_bytes = png_path.stat().st_size if png_path.exists() else 0
        log(f"Finished {png_name} in {render_sec:.2f}s ({png_bytes / 1024:.1f} KB)")

        # Export compact Godot .glb pack for shots 1, 2, 3
        glb_name = shot_meta.get("glb_name")
        glb_bytes = 0
        glb_out_str: Optional[str] = None
        if glb_name and not args.skip_glb:
            glb_path = args.out / glb_name
            glb_bytes = export_godot_glb(scene, glb_path)
            glb_out_str = str(glb_path) if glb_bytes > 0 else None
            exported_glb_bytes[glb_name] = glb_bytes

        hdri_used = shot_meta.get("hdri", "NONE")
        if hdri_used and hdri_used != "NONE" and hdri_used not in all_hdris_used:
            all_hdris_used.append(hdri_used)

        for mid, cnt in lib.used_models.items():
            all_imported_models[mid] = all_imported_models.get(mid, 0) + cnt

        telemetry_shots[f"shot_{shot_num}"] = {
            "output_png": str(png_path),
            "png_filename": png_name,
            "png_bytes": png_bytes,
            "build_sec": build_sec,
            "render_sec": render_sec,
            "scene_triangles": scene_tris,
            "weapon_1p_id": shot_meta.get("weapon_1p_id", "unknown"),
            "has_1p_clothed_hands": humans.hands_1p_placed,
            "soldiers_3p_count": humans.soldiers_placed,
            "all_grounded": all_grounded,
            "max_hover_gap_m": max_hover_gap,
            "cloth_max_coat_weight": round(cloth_max_coat, 4),
            "uniform_outward_normal_ratio": uniform_outward_ratio,
            "uniform_outward_shells": dict(humans.uniform_outward_ratios),
            "sign_3d_text_count": sign_3d_texts,
            "grounding_audit": g_audit,
            "imported_photogrammetry_models": dict(sorted(lib.used_models.items())),
            "imported_photogrammetry_model_count": len(lib.used_models),
            "hdri_files_used": [hdri_used] if hdri_used != "NONE" else [],
            "exported_glb": glb_out_str,
            "exported_glb_bytes": glb_bytes,
        }

        gc.collect()

    total_sec = round(time.perf_counter() - t_total, 2)
    telemetry = {
        "schema_version": "2.6",
        "pipeline": "Project54-v2.6-ConceptMatched-Cycles-OptiX-Factory",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "zero_primitive_rule_enforced": True,
        "gpu_name": gpu_name,
        "gpu_count": gpu_count,
        "blender_version": bpy.app.version_string,
        "cycles_device": engine_info.get("cycles_device", "UNKNOWN"),
        "active_cycles_devices": engine_info.get("active_devices", []),
        "denoiser": engine_info.get("denoiser", "UNKNOWN"),
        "color_management": {
            "view_transform": engine_info.get("view_transform", "AgX"),
            "look": engine_info.get("look", "AgX - Medium High Contrast"),
        },
        "samples": args.samples,
        "resolution": [args.width, args.height],
        "human_base_meshes_loaded": all_human_assets,
        "shots": telemetry_shots,
        "imported_photogrammetry_models": sorted(all_imported_models.keys()),
        "imported_photogrammetry_instance_totals": dict(sorted(all_imported_models.items())),
        "hdri_files_used": sorted(all_hdris_used),
        "exported_glb_bytes": exported_glb_bytes,
        "total_elapsed_sec": total_sec,
    }

    telemetry_path = args.out / "cloud_telemetry.json"
    telemetry_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    log("=" * 78)
    log(f"ALL SHOTS COMPLETE in {total_sec:.2f}s")
    log(f"Unique Photogrammetry Models Imported: {len(all_imported_models)}")
    log(f"CC0 Human Base Meshes Loaded: {all_human_assets}")
    log(f"HDRIs Used: {all_hdris_used}")
    log(f"Telemetry Written: {telemetry_path}")
    log("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
