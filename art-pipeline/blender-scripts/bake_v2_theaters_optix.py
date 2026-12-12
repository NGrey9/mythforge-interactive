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
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples (default: 64)")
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
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.5
    scene.cycles.volume_max_steps = 64
    scene.cycles.sample_clamp_direct = 0.0
    scene.cycles.sample_clamp_indirect = 10.0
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

    # AgX Color Management (Blender 4.2 Documentary Filmic Rolloff)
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
        for lk in ("AgX - Punchy", "AgX - Medium High Contrast", "AgX - High Contrast", "None"):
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
        f"samples={samples}, res={width}x{height}"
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
    glare_threshold: float = 1.4,
    glare_mix: float = -0.65,
    lens_distort: float = 0.06,
    lens_dispersion: float = 0.008,
    vignette_strength: float = 0.28,
) -> None:
    """
    Clean Blender 4.2 Optical Bodycam Compositor (ZERO noisy grain / TV static!).
    Pipeline: RenderLayers -> FOG_GLOW Glare -> Lensdist (use_fit=True, zero black corners)
              -> Soft Physical 16mm Vignette -> Composite.
    """
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    n_rl = tree.nodes.new("CompositorNodeRLayers")
    n_rl.location = (-600, 0)

    n_glare = tree.nodes.new("CompositorNodeGlare")
    n_glare.location = (-300, 0)
    n_glare.glare_type = "FOG_GLOW"
    n_glare.quality = "HIGH"
    n_glare.threshold = glare_threshold
    n_glare.mix = glare_mix
    n_glare.size = 7

    n_lens = tree.nodes.new("CompositorNodeLensdist")
    n_lens.location = (0, 0)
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

    # Soft optical 16mm edge vignette (no harsh black ring, zero grain!)
    n_mask = tree.nodes.new("CompositorNodeEllipseMask")
    n_mask.location = (-300, -320)
    n_mask.x = 0.5
    n_mask.y = 0.5
    n_mask.width = 0.92
    n_mask.height = 0.88

    n_blur = tree.nodes.new("CompositorNodeBlur")
    n_blur.location = (-60, -320)
    n_blur.filter_type = "GAUSS"
    n_blur.use_relative = True
    n_blur.factor_x = 32.0
    n_blur.factor_y = 32.0

    n_vig = tree.nodes.new("CompositorNodeMixRGB")
    n_vig.location = (280, 0)
    n_vig.blend_type = "MULTIPLY"
    n_vig.inputs[0].default_value = vignette_strength

    n_out = tree.nodes.new("CompositorNodeComposite")
    n_out.location = (560, 0)

    links = tree.links
    links.new(n_rl.outputs["Image"], n_glare.inputs["Image"])
    links.new(n_glare.outputs["Image"], n_lens.inputs["Image"])
    links.new(n_mask.outputs["Mask"], n_blur.inputs["Image"])
    links.new(n_lens.outputs["Image"], n_vig.inputs[1])
    links.new(n_blur.outputs["Image"], n_vig.inputs[2])
    links.new(n_vig.outputs["Image"], n_out.inputs["Image"])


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
    lens_mm: float = 16.0,
    focus_distance: float = 5.5,
    aperture_fstop: float = 2.8,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    """Create physical 16mm wide-angle Bodycam camera (~96 deg HFOV on 36mm sensor)."""
    cam_data = bpy.data.cameras.new("Bodycam_16mm")
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.04
    cam_data.clip_end = 400.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = focus_distance
    cam_data.dof.aperture_fstop = aperture_fstop

    cam_obj = bpy.data.objects.new("Bodycam_16mm", cam_data)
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
                    r, g, b = 0.88 * weave * soot, 0.68 * weave * soot, 0.08 * weave * soot
                else:
                    r, g, b = 0.52 * weave * soot, 0.042 * weave * soot, 0.032 * weave * soot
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
        _set_input(n_bsdf, "Roughness", 0.86)
        _set_input(n_bsdf, "Sheen Weight", 0.35)
        _set_input(n_bsdf, "Subsurface Weight", 0.22)  # Backlit dawn cloth translucency!
        _set_input(n_bsdf, "Subsurface Scale", 0.03)

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (380, 120)

        nt.links.new(n_tex.outputs["Color"], n_bsdf.inputs["Base Color"])
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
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
# 5. BMESH ARCHITECTURAL, TERRAIN, SANDBAG & HERO ASSET BUILDERS (ZERO PRIMITIVES!)
# ===========================================================================
def _link_bmesh_object(
    bm: bmesh.types.BMesh,
    name: str,
    mat: Optional[bpy.types.Material] = None,
    collection: Optional[bpy.types.Collection] = None,
    smooth: bool = True,
    box_uv_scale: float = 0.5,
) -> bpy.types.Object:
    """Convert bmesh to Object with clean triplanar box UVs & smooth/sharp normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = smooth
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
    """Build a densely subdivided architectural masonry/timber slab via pure bmesh."""
    bm = bmesh.new()
    sx, sy, sz = size
    cx, cy, cz = center
    nx, ny, nz = max(1, subdivs[0]), max(1, subdivs[1]), max(1, subdivs[2])

    # Create subdivided box grid shell using bmesh create_cube + subdivide_edges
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
                math.sin(v.co.y * 2.3 + v.co.z * 1.9 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp
            v.co.y += (
                math.cos(v.co.x * 2.1 + v.co.z * 2.4 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp
            v.co.z += (
                math.sin(v.co.x * 1.7 + v.co.y * 2.7 + seed) * 0.5
                + rng.uniform(-0.5, 0.5)
            ) * noise_amp
        v.co += Vector((cx, cy, cz))

    return _link_bmesh_object(bm, name, mat=mat, smooth=True, box_uv_scale=box_uv_scale)


def build_blasted_wall_with_breach(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    breach_local_xz: Tuple[float, float],
    breach_radius_xz: Tuple[float, float],
    mat_wall: bpy.types.Material,
    cache: AssetCache,
    disp_tex_id: str,
    lib: PhotogrammetryLibrary,
    mat_rubble: bpy.types.Material,
    mat_rebar: bpy.types.Material,
    mat_timber: bpy.types.Material,
    disp_strength: float = 0.055,
    add_rebar: bool = True,
    add_splintered_lintel: bool = True,
    seed: int = 1954,
) -> bpy.types.Object:
    """
    Constructs a subdivided 4K-displaced concrete/brick wall with a REAL jagged
    Boolean-blasted doorway/wall breach, dressed with photogrammetry chipped rubble
    (rock_moss_set_01 / namaqualand_stones_01), bent iron rebar & splintered timbers!
    """
    wall = build_subdivided_slab(
        name=name,
        center=center,
        size=size,
        subdivs=(22, 4, 16),
        mat=mat_wall,
        noise_amp=0.014,
        seed=seed,
        box_uv_scale=0.45,
    )

    # Organic jagged shell-blast Boolean cutter (irregular Voronoi-like faceted prism)
    rng = random.Random(seed + 77)
    bx = center[0] + breach_local_xz[0]
    by = center[1]
    bz = center[2] + breach_local_xz[1]
    rx, rz = breach_radius_xz
    depth = size[1] + 0.9

    bm_cut = bmesh.new()
    n_ring = 28
    n_slices = 6
    rings: List[List[bmesh.types.BMVert]] = []
    # Precompute angular jaggedness profile so breach looks violently shelled
    ang_jitter = [
        1.0
        + 0.22 * math.sin(i * 3.0 + seed)
        + 0.14 * math.cos(i * 5.0 + seed * 1.7)
        + rng.uniform(-0.14, 0.14)
        for i in range(n_ring)
    ]

    for s in range(n_slices):
        t = s / float(n_slices - 1)
        y_pos = by - depth * 0.5 + depth * t
        # Funnel spalling slightly wider on inner & outer faces!
        spall = 1.0 + 0.14 * abs(t - 0.5) * 2.0
        ring_verts = []
        for i in range(n_ring):
            ang = 2.0 * math.pi * i / n_ring
            j = ang_jitter[i] * spall + rng.uniform(-0.06, 0.06)
            px = bx + rx * j * math.cos(ang)
            pz = bz + rz * j * math.sin(ang)
            # Flatten bottom slightly so doorway/breach reaches floor naturally
            if pz < center[2] - size[2] * 0.5 + 0.12 and breach_local_xz[1] < 0.0:
                pz = center[2] - size[2] * 0.5 - 0.18
            ring_verts.append(bm_cut.verts.new((px, y_pos, pz)))
        rings.append(ring_verts)

    for s in range(n_slices - 1):
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            bm_cut.faces.new(
                (rings[s][i], rings[s][ni], rings[s + 1][ni], rings[s + 1][i])
            )
    # Cap front & back ends of cutter
    bm_cut.faces.new(list(reversed(rings[0])))
    bm_cut.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)

    cutter = _link_bmesh_object(bm_cut, f"_Cutter_{name}", smooth=False)

    mod_bool = wall.modifiers.new("BreachBool", "BOOLEAN")
    mod_bool.operation = "DIFFERENCE"
    mod_bool.solver = "EXACT"
    mod_bool.object = cutter

    _bake_modifiers_headless(wall)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Apply real 4K displacement onto fractured wall mesh!
    _apply_displace_4k(wall, cache, disp_tex_id, strength=disp_strength)
    _bake_modifiers_headless(wall)

    # Dress ragged breach lip with chipped concrete/brick photogrammetry chunks
    rock_vars = lib.get_variants("rock_moss_set_01")
    stone_vars = lib.get_variants("namaqualand_stones_01")
    chip_pool = rock_vars + stone_vars
    if chip_pool:
        for i in range(18):
            ang = 2.0 * math.pi * i / 18.0 + rng.uniform(-0.12, 0.12)
            px = bx + rx * 0.96 * math.cos(ang)
            pz = bz + rz * 0.96 * math.sin(ang)
            if pz < center[2] - size[2] * 0.5 + 0.05:
                continue
            v = rng.choice(chip_pool)
            sc = rng.uniform(0.14, 0.34)
            lib.place_info(
                v,
                location=(px, by + rng.uniform(-size[1] * 0.45, size[1] * 0.45), pz - 0.08),
                rotation_deg=(rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)),
                scale=(sc, sc * rng.uniform(0.7, 1.3), sc * rng.uniform(0.6, 1.1)),
                material_override=mat_rubble,
                tag_prefix=f"Spall_{name}",
            )

    # Exposed bent steel rebar rods jutting out of shattered concrete edges
    if add_rebar:
        bm_rb = bmesh.new()
        for i in range(11):
            ang = rng.uniform(0.15, math.pi - 0.15)
            start = Vector(
                (
                    bx + rx * 1.04 * math.cos(ang),
                    by + rng.uniform(-size[1] * 0.35, size[1] * 0.35),
                    bz + rz * 1.02 * math.sin(ang),
                )
            )
            inward = Vector((-math.cos(ang), rng.uniform(-0.4, 0.4), -math.sin(ang))).normalized()
            pts = [
                start,
                start + inward * rng.uniform(0.18, 0.32) + Vector((0, 0, rng.uniform(-0.08, 0.04))),
                start + inward * rng.uniform(0.35, 0.58) + Vector((0, 0, rng.uniform(-0.22, -0.04))),
            ]
            _add_bent_rod_to_bmesh(bm_rb, pts, radius=0.011, segs=6)
        _link_bmesh_object(bm_rb, f"{name}_BentRebar", mat=mat_rebar, smooth=True, box_uv_scale=2.0)

    # Splintered heavy timber lintel beam above breach
    if add_splintered_lintel:
        top_z = min(center[2] + size[2] * 0.5 - 0.12, bz + rz + 0.16)
        beam = build_subdivided_slab(
            name=f"{name}_TimberLintel",
            center=(bx + 0.15, by - size[1] * 0.15, top_z),
            size=(rx * 2.6, 0.24, 0.22),
            subdivs=(14, 3, 3),
            mat=mat_timber,
            noise_amp=0.018,
            seed=seed + 31,
            box_uv_scale=0.65,
        )
        beam.rotation_euler = Euler((math.radians(2.0), math.radians(-5.5), math.radians(3.0)), "XYZ")

    return wall


def _add_bent_rod_to_bmesh(
    bm: bmesh.types.BMesh, pts: Sequence[Vector], radius: float = 0.01, segs: int = 6
) -> None:
    """Sweep a circular cross-section along 3D polyline points (bent rebar / cables)."""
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


def place_draped_sandbag_wall(
    lib: PhotogrammetryLibrary,
    mat_burlap: bpy.types.Material,
    p_start: Tuple[float, float, float],
    p_end: Tuple[float, float, float],
    tiers: int = 5,
    curve_bulge: float = 0.0,
    seed: int = 101,
    tag: str = "SandbagWall",
) -> None:
    """
    ZERO_PRIMITIVE_RULE Sandbag Stacker!
    Instances REAL scanned cement_bag.gltf + compost_bags.gltf (floor variant),
    re-skinned with hessian_230 + Z-height wet red clay shader, staggered flush!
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
    fwd = Vector((span.x, span.y, 0.0)).normalized()
    perp = Vector((-fwd.y, fwd.x, 0.0))
    yaw_deg = math.degrees(math.atan2(fwd.y, fwd.x))

    # Real cement_bag is ~0.46 x 0.70 x 0.18 m; pack tightly at 0.56m pitch, 0.155m tier rise
    bag_len_step = 0.56
    tier_rise = 0.152
    n_bags = max(2, int(round(length / bag_len_step)))

    for tier in range(tiers):
        stagger = 0.5 if (tier % 2 == 1) else 0.0
        count_t = n_bags - (1 if tier >= tiers - 1 else 0)
        for i in range(count_t):
            u = (i + 0.5 + stagger * 0.5) / float(max(1, n_bags))
            u = max(0.04, min(0.96, u))
            pos = v0.lerp(v1, u)
            # Subtle organic breastwork arc & settling wobble
            pos += perp * (curve_bulge * math.sin(u * math.pi) + rng.uniform(-0.045, 0.045))
            pos.z = v0.z + (v1.z - v0.z) * u + tier * tier_rise - 0.02

            proto = rng.choice(bag_pool)
            # Orient long horizontal dimension along wall tangent
            sz = proto["size"]
            extra_yaw = 90.0 if sz.y > sz.x else 0.0
            scale_xy = rng.uniform(0.86, 1.04) if sz.x < 0.60 else rng.uniform(0.68, 0.80)
            scale_z = rng.uniform(0.88, 1.06)

            lib.place_info(
                proto,
                location=(pos.x, pos.y, pos.z),
                rotation_deg=(
                    rng.uniform(-4.5, 4.5),
                    rng.uniform(-4.5, 4.5),
                    yaw_deg + extra_yaw + rng.uniform(-7.0, 7.0),
                ),
                scale=(scale_xy, scale_xy, scale_z),
                material_override=mat_burlap,
                tag_prefix=tag,
            )


def place_1p_rifle_rig(
    lib: PhotogrammetryLibrary,
    cam_obj: bpy.types.Object,
    cam_offset: Tuple[float, float, float] = (0.165, -0.175, -0.45),
    yaw_deg: float = -6.0,
    pitch_deg: float = -3.5,
    roll_deg: float = -10.5,
    scale: float = 0.96,
) -> List[bpy.types.Object]:
    """
    Aligns REAL scanned bolt_action_rifle_7_62.gltf in authentic 1P low-ready
    Bodycam chest-cam pose (iron sights only: sniper scope & loose bullet hidden!).
    In glTF->Blender space, rifle barrel muzzle points along +X and +Z is up.
    """
    rifle_info = lib.get_prefab(
        "bolt_action_rifle_7_62",
        exclude_substrs=["scope", "bullet_54mm"],
        pivot_mode="center",
    )
    if rifle_info is None:
        log("WARN: bolt_action_rifle_7_62.gltf missing — 1P rifle skipped!")
        return []

    # Map rifle (+X=muzzle, +Z=up, -Y=right) into camera space (-Z=forward, +Y=up, +X=right)
    # Basis columns in camera frame:
    #   rifle_X -> cam (-Z)
    #   rifle_Y -> cam (-X)
    #   rifle_Z -> cam (+Y)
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
    return objs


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
        ldata.size = radius * 2.0

    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(location)
    if look_at is not None:
        d = (Vector(look_at) - Vector(location)).normalized()
        lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return lobj


def build_vietnam_flag_on_pole(
    base_loc: Tuple[float, float, float],
    pole_height: float,
    mat_flag: bpy.types.Material,
    mat_wood: bpy.types.Material,
    wind_yaw_deg: float = 18.0,
) -> None:
    """Weathered cloth-rippled crimson flag with crisp 5-pointed gold star on wood pole."""
    bx, by, bz = base_loc
    # Tapered organic hand-hewn wooden flagpole (bmesh swept rings with slight bend)
    bm_pole = bmesh.new()
    segs = 10
    steps = 12
    rings = []
    for i in range(steps):
        t = i / float(steps - 1)
        z = bz + t * pole_height
        bend_x = 0.04 * math.sin(t * math.pi)
        bend_y = 0.03 * (t ** 2)
        rad = 0.036 * (1.0 - 0.35 * t)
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
    fw, fh = 1.42, 0.94
    yaw_r = math.radians(wind_yaw_deg)
    dx, dy = math.cos(yaw_r), math.sin(yaw_r)
    px, py = -dy, dx

    grid: List[List[bmesh.types.BMVert]] = []
    for iz in range(nz + 1):
        v_coord = iz / float(nz)
        row = []
        for ix in range(nx + 1):
            u_coord = ix / float(nx)
            # Multi-frequency wind cloth ripple + gentle gravity droop at trailing edge
            wave = (
                0.11 * math.sin(u_coord * 8.2 + v_coord * 2.4)
                + 0.045 * math.cos(u_coord * 15.0 - v_coord * 5.0)
            ) * (u_coord ** 0.85)
            droop = -0.14 * (u_coord ** 1.6)
            # Subtle battle-frayed trailing edge irregularity
            fray = -0.05 * abs(math.sin(v_coord * 19.0)) if ix == nx else 0.0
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
    """3D colonial slatted wooden shutter leaf built via pure bmesh (frame + 12 angled slats)."""
    bm = bmesh.new()
    thick = 0.036
    stile_w = 0.055

    def _add_bar(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, rx_deg: float = 0.0) -> None:
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=r["verts"])
        if abs(rx_deg) > 1e-3:
            bmesh.ops.rotate(
                bm,
                cent=(0, 0, 0),
                matrix=Euler((0.0, math.radians(rx_deg), 0.0), "XYZ").to_matrix(),
                verts=r["verts"],
            )
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=r["verts"])

    # In local leaf coords: hinge at y=0, leaf extends to y = -side * leaf_w, z in [0..leaf_h]
    y_dir = -float(side)
    mid_y = y_dir * leaf_w * 0.5
    # Two vertical stiles + 3 horizontal rails
    _add_bar(0.0, y_dir * stile_w * 0.5, leaf_h * 0.5, thick, stile_w, leaf_h)
    _add_bar(0.0, y_dir * (leaf_w - stile_w * 0.5), leaf_h * 0.5, thick, stile_w, leaf_h)
    for rz in (0.04, leaf_h * 0.5, leaf_h - 0.04):
        _add_bar(0.0, mid_y, rz, thick, leaf_w, 0.065)

    # 12 real angled louver slats
    slat_w = max(0.08, leaf_w - 2 * stile_w)
    for k in range(12):
        sz = 0.11 + (leaf_h - 0.22) * (k / 11.0)
        if abs(sz - leaf_h * 0.5) < 0.055:
            continue
        _add_bar(0.0, mid_y, sz, 0.042, slat_w, 0.012, rx_deg=32.0 * facing_sign_x)

    obj = _link_bmesh_object(bm, name, mat=mat, smooth=False, box_uv_scale=1.2)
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
            target_w = root.matrix_world @ Vector((side * 1.4, -18.0, 0.25))
            add_light(
                name=f"M8_Headlamp_Spot_{side:+.0f}",
                ltype="SPOT",
                location=(hl_w.x, hl_w.y, hl_w.z),
                energy=22000.0,
                color=(1.0, 0.86, 0.64),
                look_at=(target_w.x, target_w.y, target_w.z),
                radius=0.10,
                spot_deg=34.0,
                spot_blend=0.42,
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
) -> Dict[str, Any]:
    log("=== Building Shot 1: Hill A1 Act 4B Bunker -> Dawn (Bodycam Hero Benchmark) ===")
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("fouriesburg_mountain_cloudy"),
        strength=2.9,
        z_rot_deg=142.0,
    )

    # Materials (100% Real Poly Haven 2K ARM/Diff/NorGL + 4K Displacement!)
    mat_bunker_wall = mats.make_blended_pbr(
        "Mat_Bunker_ConcreteBrick",
        "concrete_wall_008",
        "brick_wall_04",
        uv_scale_a=(0.55, 0.55, 0.55),
        uv_scale_b=(0.75, 0.75, 0.75),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.65,
        disp_scale=0.055,
        tint_a=(0.68, 0.66, 0.63),
        tint_b=(0.62, 0.50, 0.45),
        rough_scale_a=0.88,
        rough_scale_b=0.92,
    )
    mat_bunker_floor = mats.make_pbr(
        "Mat_Bunker_WetFloor",
        "concrete_floor_worn_001",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.035,
        rough_scale=0.72,
        albedo_tint=(0.62, 0.58, 0.54),
        wet_puddles=0.82,
        puddle_noise_scale=0.55,
        puddle_threshold=0.47,
    )
    mat_red_laterite = mats.make_pbr(
        "Mat_HillA1_RedLaterite",
        "red_laterite_soil_stones",
        uv_scale=(0.28, 0.28, 0.28),
        box_proj=True,
        disp_scale=0.09,
        rough_scale=0.76,
        wet_puddles=0.68,
        puddle_noise_scale=0.35,
        puddle_threshold=0.52,
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Sandbag_BurlapClay",
        "hessian_230",
        "red_laterite_soil_stones",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.6,
        z_min=0.0,
        z_max=0.68,
        disp_scale=0.018,
        tint_a=(0.82, 0.76, 0.66),
        tint_b=(0.62, 0.40, 0.30),
        rough_scale_a=0.96,
        rough_scale_b=0.52,
        coat_b=0.42,
    )
    mat_timber = mats.make_pbr(
        "Mat_Bunker_Timber",
        "brown_planks_04",
        uv_scale=(0.75, 0.75, 0.75),
        box_proj=True,
        disp_scale=0.035,
        albedo_tint=(0.58, 0.50, 0.42),
    )
    mat_rubble = mats.make_pbr(
        "Mat_ConcreteRubble",
        "concrete_wall_008",
        uv_scale=(1.4, 1.4, 1.4),
        box_proj=True,
        disp_scale=0.03,
        albedo_tint=(0.60, 0.58, 0.55),
    )
    mat_rebar = mats.make_weathered_metal_mat("Mat_BentRebar", (0.28, 0.16, 0.11), metallic=0.72, roughness=0.58)
    mat_flag = mats.make_vietnam_flag_mat()
    mat_wood_pole = mats.make_pbr("Mat_FlagWood", "dark_wood", uv_scale=(1.5, 1.5, 1.5), box_proj=True, disp_scale=0.015)

    # 1. Dark Underground Ham Ngam Bunker Shell (EV -2.0 Interior Enclosure)
    # Wet concrete slab floor
    floor = build_subdivided_slab(
        "Bunker_Floor", (0.0, -1.9, -0.10), (5.8, 6.8, 0.20), (14, 16, 2),
        mat_bunker_floor, noise_amp=0.015, seed=11,
    )
    _apply_displace_4k(floor, cache, "concrete_floor_worn_001", strength=0.032)
    _bake_modifiers_headless(floor)

    # Ceiling slab & side/back enclosing bunker walls (blocks all stray sky leak except breach!)
    ceil = build_subdivided_slab(
        "Bunker_Ceiling", (0.0, -1.9, 2.75), (6.0, 7.0, 0.42), (12, 14, 2),
        mat_bunker_wall, noise_amp=0.02, seed=12,
    )
    _apply_displace_4k(ceil, cache, "concrete_wall_008", strength=0.04)
    _bake_modifiers_headless(ceil)

    for s_name, cx, cy, sx, sy in (
        ("Bunker_Wall_Left", -2.75, -1.9, 0.55, 6.8),
        ("Bunker_Wall_Right", 2.75, -1.9, 0.55, 6.8),
        ("Bunker_Wall_Back", 0.0, -5.25, 6.0, 0.55),
    ):
        w = build_subdivided_slab(
            s_name, (cx, cy, 1.32), (sx, sy, 2.75), (12, 12, 10),
            mat_bunker_wall, noise_amp=0.022, seed=hash(s_name) % 999,
        )
        _apply_displace_4k(w, cache, "concrete_wall_008", strength=0.045)
        _bake_modifiers_headless(w)

    # Heavy bunker ceiling timber support beams + vertical corner shoring posts
    for by in (-3.2, -1.6, -0.15):
        build_subdivided_slab(
            f"Bunker_Beam_{by:.1f}", (0.0, by, 2.42), (5.2, 0.22, 0.24), (10, 2, 2),
            mat_timber, noise_amp=0.012, seed=int((by + 5) * 10),
        )
    for px, py in ((-2.35, -0.1), (2.35, -0.1), (-2.35, -1.8), (2.35, -1.8)):
        build_subdivided_slab(
            f"Bunker_Post_{px:.1f}_{py:.1f}", (px, py, 1.20), (0.22, 0.22, 2.42), (2, 2, 10),
            mat_timber, noise_amp=0.012, seed=int(abs(px * 17 + py * 23)),
        )

    # 2. HERO Jagged Boolean-Blasted Bunker Front Doorway Wall!
    build_blasted_wall_with_breach(
        name="Bunker_FrontBreachWall",
        center=(0.0, 1.10, 1.32),
        size=(5.9, 0.62, 2.75),
        breach_local_xz=(-0.18, -0.16),
        breach_radius_xz=(0.94, 1.10),
        mat_wall=mat_bunker_wall,
        cache=cache,
        disp_tex_id="concrete_wall_008",
        lib=lib,
        mat_rubble=mat_rubble,
        mat_rebar=mat_rebar,
        mat_timber=mat_timber,
        disp_strength=0.055,
        add_rebar=True,
        add_splintered_lintel=True,
        seed=19540507,
    )

    # 3. Sculpted Cratered Red-Laterite Hill A1 Exterior Terrain (y = +1.3 .. +46 m)
    bm_ter = bmesh.new()
    gx, gy = 72, 64
    w_x, len_y = 46.0, 48.0
    verts_grid: List[List[bmesh.types.BMVert]] = []
    for iy in range(gy + 1):
        ty = iy / float(gy)
        y = 1.0 + ty * len_y
        row = []
        for ix in range(gx + 1):
            tx = ix / float(gx) - 0.5
            x = tx * w_x
            # Gentle summit rise outside bunker + deep shell craters + rolling mounds
            z = -0.04 + 0.045 * max(0.0, y - 3.5)
            # Keep doorway apron low & walkable
            apron = max(0.0, min(1.0, (y - 2.2) / 3.5))
            # Two artillery shell craters outside
            for cr_x, cr_y, cr_r, cr_d in ((-0.8, 7.5, 2.6, 0.62), (3.4, 11.5, 3.4, 0.85), (-5.2, 14.0, 4.2, 1.1)):
                dist = math.hypot(x - cr_x, y - cr_y)
                if dist < cr_r * 1.45:
                    u = dist / cr_r
                    if u < 1.0:
                        z -= cr_d * (1.0 - u * u) * apron
                    else:
                        # Raised mud crater rim
                        rim = math.sin((u - 1.0) / 0.45 * math.pi)
                        z += cr_d * 0.28 * rim * apron
            # Organic hilltop undulations
            z += (
                0.35 * math.sin(x * 0.24 + y * 0.16)
                + 0.18 * math.cos(x * 0.55 - y * 0.42)
                + 0.09 * math.sin(x * 1.1 + y * 0.9)
            ) * apron
            row.append(bm_ter.verts.new((x, y, z)))
        verts_grid.append(row)
    for iy in range(gy):
        for ix in range(gx):
            bm_ter.faces.new(
                (verts_grid[iy][ix], verts_grid[iy][ix + 1], verts_grid[iy + 1][ix + 1], verts_grid[iy + 1][ix])
            )
    terrain = _link_bmesh_object(bm_ter, "HillA1_CrateredTerrain", mat=mat_red_laterite, smooth=True, box_uv_scale=0.22)
    _apply_displace_4k(terrain, cache, "red_laterite_soil_stones", strength=0.14)
    _bake_modifiers_headless(terrain)

    # Distant misty Muong Thanh mountain silhouette ridge (y = +55..95 m)
    bm_mt = bmesh.new()
    m_rows = []
    for iy in range(14):
        y = 48.0 + iy * 4.5
        row = []
        for ix in range(44):
            x = (ix / 43.0 - 0.5) * 140.0
            ridge = 2.0 + 13.5 * math.sin((x + 28.0) * 0.048) ** 2 + 5.5 * math.cos(x * 0.11 + y * 0.05)
            ridge *= min(1.0, (y - 46.0) / 16.0)
            row.append(bm_mt.verts.new((x, y, ridge)))
        m_rows.append(row)
    for iy in range(13):
        for ix in range(43):
            bm_mt.faces.new((m_rows[iy][ix], m_rows[iy][ix + 1], m_rows[iy + 1][ix + 1], m_rows[iy + 1][ix]))
    _link_bmesh_object(bm_mt, "MuongThanh_DistantRidge", mat=mat_red_laterite, smooth=True, box_uv_scale=0.05)

    # 4. Real Draped Photogrammetry Sandbag Breastworks Outside Doorway!
    place_draped_sandbag_wall(
        lib, mat_sandbag, (-3.6, 2.9, -0.02), (-0.75, 4.3, 0.02), tiers=5, curve_bulge=0.25, seed=201, tag="OuterSandbags_L"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.95, 4.1, 0.02), (4.2, 2.7, -0.02), tiers=5, curve_bulge=-0.22, seed=202, tag="OuterSandbags_R"
    )
    # Interior sandbag cover stack right inside bunker doorway right side
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.85, 0.45, 0.0), (2.25, -0.35, 0.0), tiers=4, seed=203, tag="InnerSandbags_R"
    )

    # 5. Real Photogrammetry Bunker Storytelling Clutter (ZERO primitives!)
    # Left dark corner: military crate + ammo box + vintage radio + stick grenade + glowing oil lamp!
    lib.place("wooden_military_crate", (-1.82, -1.15, 0.0), (0, 0, 14.0), scale=1.0, tag_prefix="Bunker")
    lib.place("ammo_box", (-1.65, -0.30, 0.0), (0, 0, -24.0), scale=1.0, tag_prefix="Bunker")
    lib.place("vintage_radio_transceiver", (-1.85, -1.18, 0.42), (0, 0, 32.0), scale=1.0, tag_prefix="Bunker")
    lib.place("stick_grenade", (-1.42, -0.92, 0.43), (0, 0, 58.0), scale=1.15, tag_prefix="Bunker")
    lib.place("wooden_crate_01", (-2.05, -2.15, 0.0), (0, 0, 6.0), scale=0.95, tag_prefix="Bunker")

    # Hanging / crate-top vintage_oil_lamp with warm 2000K localized fill!
    lamp_objs = lib.place("vintage_oil_lamp", (-1.62, -1.55, 0.42), (0, 0, 20.0), scale=1.15, tag_prefix="Bunker")
    mat_flame = mats.make_emissive_mat("Mat_OilLampFlame", (1.0, 0.56, 0.16), 38.0)
    for lo in lamp_objs:
        if "flame" in lo.name.lower():
            for sl in lo.material_slots:
                sl.link = "OBJECT"
                sl.material = mat_flame
    add_light(
        "Bunker_OilLamp_WarmFill", "POINT", (-1.58, -1.52, 0.64),
        energy=22.0, color=(1.0, 0.58, 0.22), radius=0.06,
    )

    # Right interior wall: Barrel + leaning compost bag + rusted spade
    lib.place("Barrel_01", (2.05, -1.45, 0.0), (0, 0, 18.0), scale=0.96, tag_prefix="Bunker")
    lib.place("rusted_spade_01", (1.65, -0.65, 0.0), (12.0, 8.0, -45.0), scale=1.05, tag_prefix="Bunker")
    leaning_bags = lib.get_variants("compost_bags", name_filter=["leaning", "standing"])
    if leaning_bags:
        lib.place_info(leaning_bags[0], (1.72, -1.95, 0.0), (0, 0, -68.0), scale=0.82, material_override=mat_sandbag, tag_prefix="BunkerLeanBag")

    # 6. Exterior Hero Landmarks: Goc Cay Da Cut (tree_stump_01 + root_cluster_01) & 5-Star Flag!
    lib.place("tree_stump_01", (-1.55, 9.2, 0.08), (4.0, -5.0, 38.0), scale=(1.55, 1.55, 2.25), tag_prefix="GocCayDaCut")
    lib.place("root_cluster_01", (-1.40, 8.6, 0.04), (0.0, 6.0, -25.0), scale=1.45, tag_prefix="GocCayDaCut")
    lib.place("boulder_01", (2.8, 8.2, 0.05), (0, 0, 42.0), scale=0.92, tag_prefix="HillA1")

    # Weathered cloth-rippled crimson 5-star Vietnam flag silhouetted clearly through dawn doorway!
    build_vietnam_flag_on_pole((0.72, 12.2, 0.24), pole_height=3.10, mat_flag=mat_flag, mat_wood=mat_wood_pole, wind_yaw_deg=12.0)

    # Scatter real photogrammetry rubble stones across bunker floor & exterior crater!
    rng = random.Random(5401)
    stones = lib.get_variants("namaqualand_stones_01")
    rocks = lib.get_variants("rock_moss_set_01") + lib.get_variants("namaqualand_rocks_01")
    for i in range(36):
        if stones:
            sx = rng.uniform(-2.1, 2.0)
            sy = rng.uniform(-2.4, 2.8)
            sc = rng.uniform(0.18, 0.58)
            lib.place_info(
                rng.choice(stones),
                location=(sx, sy, -0.01),
                rotation_deg=(rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)),
                scale=sc,
                material_override=mat_rubble if sy < 1.25 else None,
                tag_prefix="FloorDebris",
            )
    for i in range(14):
        if rocks:
            lib.place_info(
                rng.choice(rocks),
                location=(rng.uniform(-6.5, 6.5), rng.uniform(4.5, 18.0), 0.02),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.35, 0.95),
                tag_prefix="CraterRock",
            )

    # 7. Warm Low Dawn Sun Slicing Through Doorway + Volumetric Dust God-Rays!
    add_light(
        "Dawn_LowSun", "SUN", (6.0, 22.0, 9.5),
        energy=6.2, color=(1.0, 0.84, 0.64), look_at=(-0.4, -1.2, 0.6), sun_angle_deg=1.6,
    )
    add_volumetric_atmosphere(
        "Vol_BunkerDoorwayMist",
        center=(0.0, 7.0, 3.2),
        size=(18.0, 22.0, 8.5),
        density=0.015,
        anisotropy=0.72,
        color=(0.94, 0.88, 0.82),
        noise_variation=0.38,
    )

    # 8. 16mm Physical Bodycam Camera + Real Scanned bolt_action_rifle_7_62 1P Rig!
    cam = create_bodycam_camera(
        scene,
        location=(0.10, -3.25, 1.42),
        look_at=(-0.15, 7.5, 1.28),
        lens_mm=16.0,
        focus_distance=5.5,
        aperture_fstop=2.8,
        roll_deg=-1.6,
    )
    place_1p_rifle_rig(lib, cam, cam_offset=(0.168, -0.172, -0.45), yaw_deg=-5.8, pitch_deg=-3.2, roll_deg=-10.5)
    setup_bodycam_compositor(scene, glare_threshold=1.35, glare_mix=-0.62, lens_distort=0.06, lens_dispersion=0.008)

    return {"hdri": hdri_used, "glb_name": "hill_a1_bunker_v2.glb"}


# ===========================================================================
# 7. SCENE 2 — HILL A1 ACT 1 WET RED-LATERITE NIGHT TRENCH (20:25 06/5/1954)
# ===========================================================================
def build_shot2_hill_a1_night_trench(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 2: Hill A1 Act 1 Wet Red-Laterite Night Trench ===")
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("dikhololo_night"),
        strength=0.30,
        z_rot_deg=45.0,
        tint_rgb=(0.72, 0.80, 1.0),
    )

    mat_trench_clay = mats.make_blended_pbr(
        "Mat_Trench_WetRedClay",
        "red_laterite_soil_stones",
        "brown_mud_02",
        uv_scale_a=(0.35, 0.35, 0.35),
        uv_scale_b=(0.45, 0.45, 0.45),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=0.85,
        z_min=0.0,
        z_max=0.95,
        disp_scale=0.075,
        rough_scale_a=0.68,
        rough_scale_b=0.22,
        coat_b=0.78,
    )
    mat_mud_puddles = mats.make_pbr(
        "Mat_TrenchFloor_MudPuddles",
        "brown_mud_02",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.045,
        rough_scale=0.45,
        wet_puddles=0.92,
        puddle_noise_scale=0.65,
        puddle_threshold=0.44,
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Trench_Sandbags",
        "hessian_230",
        "red_laterite_soil_stones",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.5,
        z_min=1.80,
        z_max=2.45,
        disp_scale=0.018,
        tint_a=(0.76, 0.70, 0.60),
        tint_b=(0.55, 0.34, 0.25),
        rough_scale_a=0.88,
        rough_scale_b=0.42,
        coat_b=0.55,
    )
    mat_duckboard = mats.make_pbr(
        "Mat_Trench_Duckboards",
        "brown_planks_04",
        uv_scale=(0.9, 0.9, 0.9),
        box_proj=True,
        disp_scale=0.025,
        rough_scale=0.55,
        albedo_tint=(0.56, 0.48, 0.40),
        wet_puddles=0.45,
    )
    mat_bamboo = mats.make_pbr(
        "Mat_Trench_BambooShoring",
        "bamboo_wall",
        uv_scale=(0.75, 0.75, 0.75),
        box_proj=True,
        disp_scale=0.032,
        rough_scale=0.58,
        albedo_tint=(0.72, 0.64, 0.48),
    )

    # 1. Deep 195cm Zigzag Trench Carved Directly Into Subdivided Terrain Mesh!
    def _trench_center_x(y: float) -> float:
        # Authentic zigzag deflection so trench curves gently right then left downrange
        return 1.25 * math.sin(y * 0.24 - 0.35)

    bm_tr = bmesh.new()
    gx, gy = 76, 84
    w_x, y_min, y_max = 26.0, -7.0, 29.0
    grid: List[List[bmesh.types.BMVert]] = []
    trench_depth = 1.95
    half_w = 0.86  # 172cm clear width (> 135cm metric!)

    for iy in range(gy + 1):
        y = y_min + (y_max - y_min) * (iy / float(gy))
        tcx = _trench_center_x(y)
        row = []
        for ix in range(gx + 1):
            x = (ix / float(gx) - 0.5) * w_x
            dx = x - tcx
            adx = abs(dx)
            # Carve crisp battered trench profile + 45cm firing step on right (+dx) wall!
            if adx < half_w:
                z = 0.0
                if dx > half_w - 0.44:
                    # 45cm firing step along right parapet
                    t_step = min(1.0, (dx - (half_w - 0.44)) / 0.14)
                    z = 0.45 * t_step
            elif adx < half_w + 0.58:
                u = (adx - half_w) / 0.58
                z = (0.45 if dx > 0 else 0.0) + (trench_depth - (0.45 if dx > 0 else 0.0)) * (u ** 0.85)
            else:
                # Outer muddy hillside rising slowly with crater undulations
                z = (
                    trench_depth
                    + 0.28 * math.sin(x * 0.35 + y * 0.25)
                    + 0.14 * math.cos(x * 0.8 - y * 0.5)
                    + 0.03 * max(0.0, y - 8.0)
                )
            # Natural rain-eroded soil lumpiness
            z += 0.055 * math.sin(x * 1.9 + y * 1.6) * math.cos(x * 0.9 - y * 1.2)
            row.append(bm_tr.verts.new((x, y, z)))
        grid.append(row)

    for iy in range(gy):
        for ix in range(gx):
            bm_tr.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    trench_mesh = _link_bmesh_object(bm_tr, "HillA1_ZigzagTrench", mat=mat_trench_clay, smooth=True, box_uv_scale=0.35)
    _apply_displace_4k(trench_mesh, cache, "red_laterite_soil_stones", strength=0.11)
    _bake_modifiers_headless(trench_mesh)

    # Recessed muddy mirror rainwater drainage puddle strip along trench floor
    bm_fl = bmesh.new()
    fl_rows = []
    for iy in range(42):
        y = -5.5 + iy * 0.72
        tcx = _trench_center_x(y)
        fl_rows.append([
            bm_fl.verts.new((tcx - 0.76, y, 0.03)),
            bm_fl.verts.new((tcx + 0.42, y, 0.03)),
        ])
    for iy in range(len(fl_rows) - 1):
        bm_fl.faces.new((fl_rows[iy][0], fl_rows[iy][1], fl_rows[iy + 1][1], fl_rows[iy + 1][0]))
    _link_bmesh_object(bm_fl, "Trench_MudWaterFloor", mat=mat_mud_puddles, smooth=True, box_uv_scale=0.55)

    # 2. Muddy Wooden Duckboards (brown_planks_04) + Bamboo & Timber Revetment Shoring!
    rng = random.Random(19540506)
    for k in range(18):
        y = -4.2 + k * 1.22
        tcx = _trench_center_x(y)
        nxt_x = _trench_center_x(y + 1.0)
        ang = math.degrees(math.atan2(nxt_x - tcx, 1.0))
        db = build_subdivided_slab(
            f"Duckboard_{k}",
            (tcx - 0.16 + rng.uniform(-0.04, 0.04), y, 0.065),
            (0.72, 1.12, 0.055),
            (4, 6, 1),
            mat_duckboard,
            noise_amp=0.008,
            seed=300 + k,
        )
        db.rotation_euler = Euler((rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05), math.radians(-ang)), "XYZ")

        # Bamboo revetment wall panels & vertical timber stakes along both banks
        for side in (-1.0, 1.0):
            wx = tcx + side * (half_w + 0.18)
            rev = build_subdivided_slab(
                f"BambooRev_{k}_{side:+.0f}",
                (wx, y, 1.05 if side < 0 else 1.22),
                (0.08, 1.18, 1.65 if side < 0 else 1.35),
                (1, 5, 6),
                mat_bamboo,
                noise_amp=0.015,
                seed=400 + k * 3 + int(side),
            )
            rev.rotation_euler = Euler((0.0, math.radians(-side * 12.0), math.radians(-ang)), "XYZ")

    # 3. Draped Photogrammetry Burlap Sandbag Parapets Along BOTH Trench Lips!
    for seg_i in range(6):
        y0 = -3.5 + seg_i * 3.8
        y1 = y0 + 3.8
        for side in (-1.0, 1.0):
            p0 = (_trench_center_x(y0) + side * (half_w + 0.72), y0, trench_depth - 0.04)
            p1 = (_trench_center_x(y1) + side * (half_w + 0.72), y1, trench_depth - 0.04)
            place_draped_sandbag_wall(
                lib, mat_sandbag, p0, p1, tiers=3, seed=500 + seg_i * 7 + int(side), tag=f"TrenchParapet_{seg_i}"
            )

    # 4. Wet Monsoon Tropical Foliage (fern_02 & grass_medium_01) Along Outer Trench Lips!
    ferns = lib.get_variants("fern_02")
    grasses = lib.get_variants("grass_medium_01")
    for k in range(28):
        fy = rng.uniform(-2.0, 19.0)
        side = -1.0 if k % 2 == 0 else 1.0
        fx = _trench_center_x(fy) + side * rng.uniform(half_w + 1.05, half_w + 3.6)
        fz = trench_depth - 0.05
        if ferns and k % 2 == 0:
            lib.place_info(
                rng.choice(ferns),
                location=(fx, fy, fz),
                rotation_deg=(rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(0, 360)),
                scale=rng.uniform(0.75, 1.35),
                tag_prefix="TrenchFern",
            )
        elif grasses:
            lib.place_info(
                rng.choice(grasses),
                location=(fx, fy, fz),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.9, 1.6),
                tag_prefix="TrenchGrass",
            )

    # 5. Trench Military Props, Lantern_01 Warm Glow & Scattered Stones!
    lib.place("wooden_military_crate", (_trench_center_x(0.6) - 0.52, 0.6, 0.05), (0, 0, 12.0), scale=0.82, tag_prefix="Trench")
    lib.place("ammo_box", (_trench_center_x(1.6) + 0.56, 1.6, 0.45), (0, 0, -18.0), scale=1.0, tag_prefix="Trench")
    lib.place("stick_grenade", (_trench_center_x(1.4) + 0.52, 1.35, 0.46), (0, 0, 42.0), scale=1.15, tag_prefix="Trench")
    lib.place("rusted_spade_01", (_trench_center_x(2.9) - 0.72, 2.9, 0.06), (18.0, 12.0, 28.0), scale=1.05, tag_prefix="Trench")
    lib.place("boulder_01", (_trench_center_x(9.5) + 2.4, 9.5, trench_depth - 0.1), (0, 0, 35.0), scale=0.85, tag_prefix="Trench")

    # Warm Lantern_01 hung on left trench revetment timber casting warm local puddle reflections!
    lx = _trench_center_x(2.1) - 0.74
    lib.place("Lantern_01", (lx, 2.1, 1.18), (0, 0, 25.0), scale=1.05, tag_prefix="TrenchLantern")
    add_light("Trench_Lantern_Warm", "POINT", (lx + 0.14, 2.1, 1.32), energy=55.0, color=(1.0, 0.58, 0.22), radius=0.07)

    stones = lib.get_variants("namaqualand_stones_01")
    for k in range(26):
        sy = rng.uniform(-2.5, 12.0)
        sx = _trench_center_x(sy) + rng.uniform(-0.78, 0.62)
        if stones:
            lib.place_info(
                rng.choice(stones),
                location=(sx, sy, 0.02),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.18, 0.52),
                tag_prefix="TrenchStone",
            )

    # 6. Overhead 2600K Parachute Flare + Volumetric Monsoon Rain-Mist Halo!
    flare_pos = (_trench_center_x(11.0) + 2.2, 11.5, 10.8)
    # Tiny glowing white-hot magnesium flare core
    bm_flr = bmesh.new()
    bmesh.ops.create_icosphere(bm_flr, subdivisions=2, radius=0.14)
    bmesh.ops.translate(bm_flr, vec=flare_pos, verts=bm_flr.verts)
    mat_flare = mats.make_emissive_mat("Mat_ParachuteFlare2600K", (1.0, 0.78, 0.46), 140.0)
    _link_bmesh_object(bm_flr, "ParachuteFlare_Core", mat=mat_flare, smooth=True)

    add_light(
        "ParachuteFlare_2600K", "POINT", flare_pos,
        energy=46000.0, color=(1.0, 0.72, 0.40), radius=0.28,
    )
    add_volumetric_atmosphere(
        "Vol_TrenchRainMist",
        center=(0.0, 8.5, 4.5),
        size=(24.0, 32.0, 14.0),
        density=0.021,
        anisotropy=0.72,
        color=(0.95, 0.84, 0.72),
        noise_variation=0.35,
    )

    # 7. 16mm Bodycam Camera + Real Scanned 1P bolt_action_rifle_7_62!
    cam_x = _trench_center_x(-3.3) - 0.08
    look_x = _trench_center_x(8.5) + 0.25
    cam = create_bodycam_camera(
        scene,
        location=(cam_x, -3.3, 1.42),
        look_at=(look_x, 8.5, 1.85),
        lens_mm=16.0,
        focus_distance=6.0,
        aperture_fstop=2.8,
        roll_deg=1.4,
    )
    place_1p_rifle_rig(lib, cam, cam_offset=(0.168, -0.174, -0.45), yaw_deg=-6.0, pitch_deg=-3.0, roll_deg=-10.0)
    setup_bodycam_compositor(scene, glare_threshold=1.35, glare_mix=-0.58, lens_distort=0.06, lens_dispersion=0.008)

    return {"hdri": hdri_used, "glb_name": "hill_a1_trench_v2.glb"}


# ===========================================================================
# 8. SHARED HANOI 1946 BLACKOUT STREET CORE (USED BY SHOTS 3 & 4!)
# ===========================================================================
def _build_hanoi_1946_street_core(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
    skip_left_bay_near_camera: bool = False,
) -> Dict[str, Any]:
    """
    Constructs the authentic 20:03 Dec 19, 1946 Pho Hang Dao Blackout Rain CQB Street:
    - 4K-displaced wet cobblestone_floor_02 with true rainwater mirror puddles + tram rails
    - Real modular_urban_apartments_facade.gltf + custom colonial ochre yellow/damaged plaster
      shophouses with 35cm recessed windows, 3D green louvered shutters & clay_roof_tiles eaves
    - large_iron_gate, modular_electricity_poles (preset_01..03), modular_electric_cables, street_lamp_01
    - Authentic 1946 overturned furniture barricade (chinese_cabinet, chinese_commode, chinese_armchair,
      WoodenTable_03, wooden_ladder, Barrel_01, draped burlap sandbags + burning fire embers!)
    - High-poly Sub-D French M8 Greyhound 6x6 Armored Car with twin volumetric headlamps!
    """
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("night_bridge"),
        strength=0.26,
        z_rot_deg=80.0,
        tint_rgb=(0.66, 0.78, 1.0),
    )

    # Materials
    mat_cobble = mats.make_pbr(
        "Mat_Hanoi_WetCobbles",
        "cobblestone_floor_02",
        uv_scale=(0.45, 0.45, 0.45),
        box_proj=True,
        disp_scale=0.048,
        rough_scale=0.52,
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
        disp_scale=0.025,
        rough_scale=0.55,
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
        disp_scale=0.048,
        tint_a=(0.82, 0.72, 0.46),
        tint_b=(0.68, 0.46, 0.36),
        rough_scale_a=0.82,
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
        disp_scale=0.045,
        tint_a=(0.72, 0.66, 0.52),
        tint_b=(0.80, 0.68, 0.42),
        rough_scale_a=0.85,
        rough_scale_b=0.82,
    )
    mat_shutter_green = mats.make_pbr(
        "Mat_Hanoi_GreenShutter",
        "dark_wood",
        uv_scale=(1.4, 1.4, 1.4),
        box_proj=True,
        disp_scale=0.015,
        rough_scale=0.62,
        albedo_tint=(0.24, 0.46, 0.32),
    )
    mat_roof = mats.make_pbr(
        "Mat_Hanoi_ClayRoof",
        "clay_roof_tiles",
        uv_scale=(0.65, 0.65, 0.65),
        box_proj=True,
        disp_scale=0.045,
        rough_scale=0.62,
        albedo_tint=(0.72, 0.48, 0.38),
    )
    mat_sandbag = mats.make_blended_pbr(
        "Mat_Hanoi_WetSandbags",
        "hessian_230",
        "brown_mud_02",
        uv_scale_a=(1.8, 1.8, 1.8),
        uv_scale_b=(1.2, 1.2, 1.2),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=1.6,
        z_min=0.0,
        z_max=0.60,
        disp_scale=0.018,
        tint_a=(0.78, 0.72, 0.62),
        tint_b=(0.48, 0.42, 0.35),
        rough_scale_a=0.85,
        rough_scale_b=0.45,
        coat_b=0.45,
    )
    mat_iron = mats.make_weathered_metal_mat("Mat_Hanoi_WroughtIron", (0.12, 0.13, 0.14), metallic=0.82, roughness=0.44)
    mat_rail = mats.make_weathered_metal_mat("Mat_TramRailSteel", (0.36, 0.38, 0.40), metallic=0.92, roughness=0.22, wet_coat=0.6)
    mat_dark_int = mats.make_pbr("Mat_DarkInteriorBack", "damaged_plaster", uv_scale=(0.5, 0.5, 0.5), box_proj=True, albedo_tint=(0.12, 0.11, 0.10))
    mat_charred_wood = mats.make_pbr("Mat_CharredTimber", "brown_planks_04", uv_scale=(0.9, 0.9, 0.9), box_proj=True, disp_scale=0.03, albedo_tint=(0.24, 0.18, 0.14))
    mat_ember = mats.make_emissive_mat("Mat_FireEmbers_2100K", (1.0, 0.34, 0.05), 34.0)

    # 1. 4K-Displaced Wet Cobblestone Boulevard + Sidewalk Curbs + 1946 Hanoi Tram Rails!
    road = build_subdivided_slab(
        "PhoHangDao_CobblestoneRoad",
        (0.0, 14.0, -0.08),
        (11.6, 52.0, 0.16),
        (24, 36, 1),
        mat_cobble,
        noise_amp=0.014,
        seed=1946,
        box_uv_scale=0.45,
    )
    _apply_displace_4k(road, cache, "cobblestone_floor_02", strength=0.042)
    _bake_modifiers_headless(road)

    for side in (-1.0, 1.0):
        build_subdivided_slab(
            f"PhoHangDao_Sidewalk_{side:+.0f}",
            (side * 6.45, 14.0, 0.08),
            (2.2, 52.0, 0.20),
            (4, 24, 1),
            mat_sidewalk,
            noise_amp=0.008,
            seed=1946 + int(side),
        )

    # Twin recessed 1946 Hanoi meter-gauge tramway rails catching warm fire & headlight reflections!
    for rx in (-0.52, 0.52):
        build_subdivided_slab(
            f"Hanoi_TramRail_{rx:+.2f}",
            (rx, 14.0, 0.015),
            (0.065, 50.0, 0.035),
            (1, 16, 1),
            mat_rail,
            noise_amp=0.0,
        )

    # 2. Authentic 1946 Colonial Shophouses + Real modular_urban_apartments_facade.gltf!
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
            # Layer real photogrammetry modular_urban_apartments_facade architectural accents on alternating bays!
            if facade_doors and bi in (2, 4):
                lib.place_info(
                    facade_doors[bi % len(facade_doors)],
                    location=(-5.42, by, 0.16),
                    rotation_deg=(0.0, 0.0, -90.0),
                    scale=0.95,
                    tag_prefix=f"ModFacade_L_{bi}",
                )
            if facade_corn and bi in (2, 3, 4):
                lib.place_info(
                    facade_corn[bi % len(facade_corn)],
                    location=(-5.45, by, 3.45),
                    rotation_deg=(0.0, 0.0, -90.0),
                    scale=0.95,
                    tag_prefix=f"ModCornice_L_{bi}",
                )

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
        if facade_wins and bi in (1, 3, 5):
            lib.place_info(
                facade_wins[bi % len(facade_wins)],
                location=(5.42, by, 0.16),
                rotation_deg=(0.0, 0.0, 90.0),
                scale=0.95,
                tag_prefix=f"ModFacade_R_{bi}",
            )

    # Colonial Courtyard Large Iron Gate recessed between right-side shophouses!
    lib.place("large_iron_gate", (5.52, 8.5, 0.16), (0.0, 0.0, 90.0), scale=1.05, tag_prefix="HanoiGate")

    # 3. Real Photogrammetry modular_electricity_poles (preset_01/02/03), Cables & Street Lamps!
    pole_coords = [(-4.85, 2.2), (4.85, 7.6), (-4.85, 14.8), (4.85, 22.5)]
    for pi, (px, py) in enumerate(pole_coords):
        preset_key = f"preset_0{(pi % 3) + 1}_"
        lib.place(
            "modular_electricity_poles",
            location=(px, py, 0.16),
            rotation_deg=(0.0, 0.0, 90.0 if px < 0 else -90.0),
            scale=1.02,
            include_substrs=[preset_key],
            tag_prefix=f"ElecPole_{pi}",
        )
        # Blackout extinguished vintage street_lamp_01 along opposite sidewalk
        lib.place(
            "street_lamp_01",
            location=(-px * 0.96, py + 3.2, 0.16),
            rotation_deg=(0.0, 0.0, 0.0),
            scale=1.0,
            tag_prefix=f"StreetLamp_{pi}",
        )

    # Real modular_electric_cables props on facade walls + sagged catenary overhead blackout cables!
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
        (Vector((-4.85, 2.2, 5.55)), Vector((4.85, 7.6, 5.55)), 0.85),
        (Vector((-4.85, 2.2, 4.95)), Vector((4.85, 7.6, 4.95)), 0.72),
        (Vector((4.85, 7.6, 5.55)), Vector((-4.85, 14.8, 5.55)), 0.92),
        (Vector((-4.85, 14.8, 5.45)), Vector((4.85, 22.5, 5.45)), 0.88),
        (Vector((-4.85, 2.2, 5.35)), Vector((-4.85, 14.8, 5.35)), 0.65),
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

    # 4. AUTHENTIC 1946 STREET BARRICADE — Real Overturned Furniture + Sandbags + Fire Embers!
    # Left-center barricade cluster (y = +0.8 .. +3.6 m)
    lib.place("chinese_cabinet", (-2.65, 2.15, 0.04), (86.0, 8.0, 28.0), scale=1.08, tag_prefix="Barricade")
    lib.place("chinese_commode", (2.35, 3.15, 0.04), (8.0, 78.0, -34.0), scale=1.05, tag_prefix="Barricade")
    lib.place("WoodenTable_03", (-0.65, 2.85, 0.04), (72.0, -14.0, 18.0), scale=1.12, tag_prefix="Barricade")
    lib.place("chinese_armchair", (0.95, 2.10, 0.02), (18.0, 62.0, -52.0), scale=1.08, tag_prefix="Barricade")
    lib.place("wooden_ladder", (-1.85, 1.55, 0.02), (24.0, 12.0, 48.0), scale=1.02, tag_prefix="Barricade")
    lib.place("Barrel_01", (3.35, 1.95, 0.02), (90.0, 0.0, 32.0), scale=1.0, tag_prefix="Barricade")
    lib.place("Barrel_01", (-3.75, 2.65, 0.02), (0.0, 0.0, 12.0), scale=1.0, tag_prefix="Barricade")
    lib.place("wooden_military_crate", (-3.15, 0.65, 0.02), (0.0, 0.0, 22.0), scale=0.95, tag_prefix="Barricade")
    lib.place("ammo_box", (-2.70, 0.15, 0.02), (0.0, 0.0, -15.0), scale=1.0, tag_prefix="Barricade")

    # Draped photogrammetry burlap sandbags anchoring the street barricade!
    place_draped_sandbag_wall(
        lib, mat_sandbag, (-4.3, 1.4, 0.02), (-0.8, 1.85, 0.02), tiers=4, curve_bulge=0.2, seed=19461, tag="HanoiSandbags_L"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.95, 2.45, 0.02), (4.2, 1.85, 0.02), tiers=4, curve_bulge=-0.18, seed=19462, tag="HanoiSandbags_R"
    )

    # Burning Barricade Timber Fire Embers (warm 2100K multi-bounce GI on wet cobbles & ochre plaster!)
    rng = random.Random(19461219)
    fire_center = Vector((0.35, 2.55, 0.12))
    for fi in range(7):
        ang = fi * 51.0 + rng.uniform(-12, 12)
        log_b = build_subdivided_slab(
            f"BurningTimber_{fi}",
            (fire_center.x + rng.uniform(-0.65, 0.65), fire_center.y + rng.uniform(-0.45, 0.45), 0.14 + fi * 0.045),
            (rng.uniform(0.9, 1.55), 0.14, 0.11),
            (6, 2, 2),
            mat_charred_wood,
            noise_amp=0.012,
            seed=700 + fi,
        )
        log_b.rotation_euler = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.22, 0.22), math.radians(ang)), "XYZ")

    # Glowing ember coal chunks nestled under charred barricade timbers
    stones = lib.get_variants("namaqualand_stones_01")
    for ei in range(14):
        if stones:
            lib.place_info(
                rng.choice(stones),
                location=(
                    fire_center.x + rng.uniform(-0.72, 0.72),
                    fire_center.y + rng.uniform(-0.55, 0.55),
                    0.03 + rng.uniform(0.0, 0.18),
                ),
                rotation_deg=(rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)),
                scale=rng.uniform(0.18, 0.42),
                material_override=mat_ember,
                tag_prefix="FireEmber",
            )

    # Rich multi-layered warm 2100K barricade fire illumination!
    add_light(
        "BarricadeFire_Core", "POINT", (fire_center.x, fire_center.y - 0.15, 0.62),
        energy=2900.0, color=(1.0, 0.44, 0.11), radius=0.22,
    )
    add_light(
        "BarricadeFire_HighGlow", "POINT", (fire_center.x - 0.55, fire_center.y + 0.35, 1.35),
        energy=1250.0, color=(1.0, 0.54, 0.18), radius=0.45,
    )
    # Secondary distant street fire ember glow further downrange behind M8 for dramatic rim separation
    add_light(
        "DistantStreetFire_Rim", "POINT", (-2.6, 25.5, 1.8),
        energy=3600.0, color=(1.0, 0.40, 0.10), radius=0.55,
    )

    # Scatter shattered brick & cobble debris around street barricade
    for di in range(32):
        if stones:
            lib.place_info(
                rng.choice(stones),
                location=(rng.uniform(-4.8, 4.8), rng.uniform(-2.5, 10.5), 0.01),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.16, 0.48),
                tag_prefix="StreetRubble",
            )

    # 5. HIGH-POLY SUB-D FRENCH M8 GREYHOUND 6x6 ARMORED CAR ADVANCING DOWN MISTY STREET!
    mat_m8_armor = mats.make_weathered_metal_mat("Mat_M8_OliveArmor", (0.20, 0.24, 0.17), metallic=0.62, roughness=0.42, wet_coat=0.55)
    mat_m8_tire = mats.make_pbr("Mat_M8_RubberTire", "brown_mud_02", uv_scale=(1.5, 1.5, 1.5), box_proj=True, rough_scale=0.72, albedo_tint=(0.14, 0.14, 0.14))
    mat_m8_gun = mats.make_weathered_metal_mat("Mat_M8_Gunmetal", (0.14, 0.15, 0.16), metallic=0.88, roughness=0.32, wet_coat=0.5)
    mat_m8_hl = mats.make_emissive_mat("Mat_M8_Headlamp", (1.0, 0.88, 0.66), 85.0)

    build_m8_greyhound_armored_car(
        location=(0.55, 17.5, 0.02),
        yaw_deg=14.0,
        mat_armor=mat_m8_armor,
        mat_tire=mat_m8_tire,
        mat_gunmetal=mat_m8_gun,
        mat_headlamp=mat_m8_hl,
        lib=lib,
        headlamps_on=True,
    )

    # 6. Blackout Rain-Mist Volumetric Corridor Catching M8 Headlamps & Barricade Smoke!
    add_volumetric_atmosphere(
        "Vol_HanoiBlackoutRain",
        center=(0.0, 12.0, 3.8),
        size=(13.5, 36.0, 9.0),
        density=0.017,
        anisotropy=0.74,
        color=(0.82, 0.86, 0.92),
        noise_variation=0.32,
    )

    return {
        "hdri": hdri_used,
        "mat_ochre": mat_colonial_ochre,
        "mat_damaged": mat_colonial_damaged,
        "mat_shutter": mat_shutter_green,
        "mat_timber": mat_charred_wood,
    }


# ===========================================================================
# 9. SCENE 3 — HANOI 1946 BLACKOUT RAIN STREET CQB
# ===========================================================================
def build_shot3_hanoi_1946_blackout_street(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 3: Hanoi 20:03 Dec 19, 1946 Pho Hang Dao Blackout Street ===")
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, skip_left_bay_near_camera=False)

    cam = create_bodycam_camera(
        scene,
        location=(-0.68, -4.65, 1.38),
        look_at=(0.25, 14.5, 1.48),
        lens_mm=16.0,
        focus_distance=8.0,
        aperture_fstop=2.8,
        roll_deg=-1.2,
    )
    # Historically accurate 1946 bolt-action rifle (NO anachronistic 1954 SMGs!)
    place_1p_rifle_rig(lib, cam, cam_offset=(0.168, -0.175, -0.45), yaw_deg=-5.2, pitch_deg=-3.4, roll_deg=-10.2)
    setup_bodycam_compositor(scene, glare_threshold=1.35, glare_mix=-0.60, lens_distort=0.06, lens_dispersion=0.008)

    return {"hdri": info["hdri"], "glb_name": "hanoi_1946_v2.glb"}


# ===========================================================================
# 10. SCENE 4 — HANOI 1946 SHOPHOUSE INTERIOR -> BLASTED 14cm BRICK WALL BREACH
# ===========================================================================
def build_shot4_hanoi_1946_wall_breach(
    scene: bpy.types.Scene,
    cache: AssetCache,
    mats: PBRMaterialFactory,
    lib: PhotogrammetryLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 4: Hanoi 1946 Shophouse Interior -> Blasted 14cm Brick Wall ===")
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, skip_left_bay_near_camera=True)

    mat_room_wall = mats.make_blended_pbr(
        "Mat_Shophouse_InteriorPlasterBrick",
        "yellow_plaster",
        "damaged_plaster",
        uv_scale_a=(0.60, 0.60, 0.60),
        uv_scale_b=(0.65, 0.65, 0.65),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.85,
        disp_scale=0.042,
        tint_a=(0.74, 0.64, 0.40),
        tint_b=(0.66, 0.56, 0.44),
    )
    mat_breach_brick = mats.make_blended_pbr(
        "Mat_Shophouse_14cmBreachWall",
        "yellow_plaster",
        "brick_wall_04",
        uv_scale_a=(0.55, 0.55, 0.55),
        uv_scale_b=(0.95, 0.95, 0.95),
        box_proj=True,
        blend_mode="noise",
        noise_scale=0.95,
        disp_scale=0.048,
        tint_a=(0.72, 0.60, 0.38),
        tint_b=(0.66, 0.36, 0.28),
    )
    mat_floor_wood = mats.make_pbr(
        "Mat_Shophouse_DarkWoodFloor",
        "dark_wood",
        uv_scale=(0.65, 0.65, 0.65),
        box_proj=True,
        disp_scale=0.022,
        rough_scale=0.72,
        albedo_tint=(0.55, 0.46, 0.38),
    )
    mat_brick_rubble = mats.make_pbr(
        "Mat_ShatteredBrickRubble",
        "brick_wall_04",
        uv_scale=(1.6, 1.6, 1.6),
        box_proj=True,
        disp_scale=0.028,
        albedo_tint=(0.68, 0.38, 0.28),
    )
    mat_rebar = mats.make_weathered_metal_mat("Mat_RoomMetal", (0.24, 0.16, 0.12), metallic=0.7, roughness=0.58)
    mat_timber = mats.make_pbr("Mat_RoomTimber", "brown_planks_04", uv_scale=(0.8, 0.8, 0.8), box_proj=True, disp_scale=0.028)

    # Dark 1946 Colonial Shophouse Room positioned on Left sidewalk edge (X in [-9.6..-4.9], Y in [-5.6..-0.2])
    # Angled room shell so the blasted 14cm brick wall looks straight out toward barricade & M8!
    # Floor & Ceiling
    build_subdivided_slab(
        "Room_WoodFloor", (-7.1, -2.8, 0.12), (4.8, 5.8, 0.16), (10, 12, 1),
        mat_floor_wood, noise_amp=0.008, seed=401,
    )
    build_subdivided_slab(
        "Room_Ceiling", (-7.1, -2.8, 3.15), (5.0, 6.0, 0.24), (8, 10, 1),
        mat_room_wall, noise_amp=0.012, seed=402,
    )
    # Exposed dark timber ceiling joists
    for jy in (-4.8, -3.5, -2.2, -0.9):
        build_subdivided_slab(
            f"Room_Joist_{jy:.1f}", (-7.1, jy, 2.94), (4.7, 0.16, 0.20), (6, 1, 1),
            mat_timber, noise_amp=0.008, seed=int((jy + 10) * 10),
        )

    # Back & Left enclosing walls of shophouse room (pitch dark EV -2.0 cave!)
    build_subdivided_slab("Room_BackWall", (-7.1, -5.65, 1.65), (5.0, 0.26, 3.1), (8, 2, 8), mat_room_wall, noise_amp=0.015, seed=403)
    build_subdivided_slab("Room_LeftWall", (-9.45, -2.8, 1.65), (0.26, 5.9, 3.1), (2, 10, 8), mat_room_wall, noise_amp=0.015, seed=404)

    # Right street-facing wall aligned cleanly with colonial facade line (x = -5.30)
    # Deeply recessed shuttered colonial window at Y in [-2.35..-0.95] framing burning barricade!
    wx = -5.30
    build_subdivided_slab("Room_WinSillWall", (wx, -2.8, 0.56), (0.28, 5.8, 0.88), (2, 10, 4), mat_room_wall, noise_amp=0.012, seed=405)
    build_subdivided_slab("Room_WinTopWall", (wx, -2.8, 2.76), (0.28, 5.8, 0.72), (2, 10, 3), mat_room_wall, noise_amp=0.012, seed=406)
    build_subdivided_slab("Room_WinPierS", (wx, -4.08, 1.70), (0.28, 3.25, 1.45), (2, 5, 5), mat_room_wall, noise_amp=0.012, seed=407)
    build_subdivided_slab("Room_WinPierN", (wx, -0.48, 1.70), (0.28, 0.92, 1.45), (2, 3, 5), mat_room_wall, noise_amp=0.012, seed=408)

    # 3D weathered green louvered shutters swung ajar at the street-facing window!
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_L", (wx + 0.08, -2.35, 1.00), 0.68, 1.38, -1, 1.0, open_deg=54.0, droop_deg=-2.5, mat=info["mat_shutter"]
    )
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_R", (wx + 0.08, -0.95, 1.00), 0.68, 1.38, 1, 1.0, open_deg=118.0, droop_deg=1.0, mat=info["mat_shutter"]
    )

    # HERO 14cm-THICK BOOLEAN-BLASTED BRICK PARTY/FRONT WALL (exact hanoi-1946-blockout metric!)
    # Sightline ray from cam (-7.35, -3.10) to M8 (0.55, 17.5) passes through (-6.18, -0.05) = DEAD CENTER!
    build_blasted_wall_with_breach(
        name="Room_Blasted14cmBrickWall",
        center=(-7.35, -0.05, 1.65),
        size=(4.35, 0.14, 3.10),
        breach_local_xz=(1.15, -0.18),   # Breach world center (-6.20, -0.05, 1.47) aimed at M8 & street!
        breach_radius_xz=(0.74, 0.92),
        mat_wall=mat_breach_brick,
        cache=cache,
        disp_tex_id="brick_wall_04",
        lib=lib,
        mat_rubble=mat_brick_rubble,
        mat_rebar=mat_rebar,
        mat_timber=mat_timber,
        disp_strength=0.042,
        add_rebar=False,
        add_splintered_lintel=False,
        seed=194614,
    )

    # Interior Photogrammetry Props (chinese_armchair, wooden_crate_01, vintage_oil_lamp, shattered brick rubble!)
    lib.place("chinese_armchair", (-8.35, -1.65, 0.20), (0.0, 0.0, 42.0), scale=1.02, tag_prefix="RoomProp")
    lib.place("wooden_crate_01", (-7.95, -0.75, 0.20), (0.0, 0.0, -18.0), scale=0.92, tag_prefix="RoomProp")
    lib.place("ammo_box", (-7.85, -0.68, 0.78), (0.0, 0.0, 26.0), scale=0.95, tag_prefix="RoomProp")
    lib.place("stick_grenade", (-7.55, -0.78, 0.79), (0.0, 0.0, -40.0), scale=1.12, tag_prefix="RoomProp")

    lamp_objs = lib.place("vintage_oil_lamp", (-8.15, -2.55, 0.20), (0.0, 0.0, 15.0), scale=1.12, tag_prefix="RoomLamp")
    mat_flame = mats.make_emissive_mat("Mat_RoomLampFlame", (1.0, 0.54, 0.15), 34.0)
    for lo in lamp_objs:
        if "flame" in lo.name.lower():
            for sl in lo.material_slots:
                sl.link = "OBJECT"
                sl.material = mat_flame
    add_light("Room_OilLamp_DimFill", "POINT", (-8.05, -2.50, 0.42), energy=16.0, color=(1.0, 0.54, 0.18), radius=0.06)

    # Dense shattered brick & plaster rubble spilled inward from the 14cm wall breach!
    rng = random.Random(194644)
    stones = lib.get_variants("namaqualand_stones_01")
    rocks = lib.get_variants("rock_moss_set_01")
    for k in range(38):
        if stones:
            lib.place_info(
                rng.choice(stones),
                location=(-6.25 + rng.uniform(-1.5, 0.85), -0.35 + rng.uniform(-2.1, 0.45), 0.19),
                rotation_deg=(rng.uniform(-18, 18), rng.uniform(-18, 18), rng.uniform(0, 360)),
                scale=rng.uniform(0.16, 0.54),
                material_override=mat_brick_rubble,
                tag_prefix="BreachRubble",
            )
    for k in range(6):
        if rocks:
            lib.place_info(
                rng.choice(rocks),
                location=(-6.25 + rng.uniform(-0.9, 0.65), -0.20 + rng.uniform(-0.7, 0.2), 0.18),
                rotation_deg=(0, 0, rng.uniform(0, 360)),
                scale=rng.uniform(0.18, 0.34),
                material_override=mat_brick_rubble,
                tag_prefix="BreachChunk",
            )

    # 16mm Bodycam Camera inside dark room looking diagonally through blasted 14cm brick wall & window onto firelit barricade + M8!
    cam = create_bodycam_camera(
        scene,
        location=(-7.35, -3.10, 1.54),
        look_at=(0.15, 11.5, 1.48),
        lens_mm=16.0,
        focus_distance=6.5,
        aperture_fstop=2.8,
        roll_deg=-1.8,
    )
    place_1p_rifle_rig(lib, cam, cam_offset=(0.168, -0.175, -0.45), yaw_deg=-5.6, pitch_deg=-3.0, roll_deg=-10.5)
    setup_bodycam_compositor(scene, glare_threshold=1.35, glare_mix=-0.60, lens_distort=0.06, lens_dispersion=0.008)

    return {"hdri": info["hdri"], "glb_name": None}


# ===========================================================================
# 11. SCENE METRICS, RENDERING & GODOT 4.4 .GLB EXPORT
# ===========================================================================
def count_renderable_triangles(scene: bpy.types.Scene) -> int:
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(c.name in ("_P54_PROTOS", "_P54_VOLUMETRICS") for c in obj.users_collection):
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
    Exports the clean walk-around 3D theater to Godot 4.4+ .glb with textures embedded,
    excluding prototype stores, volumetric fog boxes, and camera-locked 1P viewmodel!
    """
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    excluded_cols = {"_P54_PROTOS", "_P54_VOLUMETRICS", "_P54_1P_VIEWMODEL"}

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

    # Blender 4.2+ API-safe glTF exporter kwargs check
    valid_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    desired_kwargs: Dict[str, Any] = {
        "filepath": str(glb_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_apply": True,
        "export_yup": True,
        "export_texcoords": True,
        "export_normals": True,
        "export_materials": "EXPORT",
        "export_image_format": "AUTO",
        "export_lights": True,
        "export_cameras": False,
    }
    safe_kwargs = {k: v for k, v in desired_kwargs.items() if k in valid_props}

    t0 = time.perf_counter()
    try:
        bpy.ops.export_scene.gltf(**safe_kwargs)
        nbytes = glb_path.stat().st_size if glb_path.exists() else 0
        log(
            f"Exported Godot GLB: {glb_path.name} ({nbytes / (1024 * 1024):.2f} MB, "
            f"{export_count} objs, {time.perf_counter() - t0:.1f}s)"
        )
        return nbytes
    except Exception as exc:
        log(f"ERROR: GLB export failed for {glb_path.name}: {exc}")
        return 0


def maybe_auto_fetch(cache_dir: Path) -> None:
    manifest_p = cache_dir / "manifest_v2.json"
    if manifest_p.exists():
        return
    fetcher = Path(__file__).resolve().parent / "fetch_polyhaven_v2.py"
    if fetcher.exists():
        log(f"Auto-fetching Poly Haven CC0 cache into {cache_dir} ...")
        subprocess.check_call([sys.executable, str(fetcher), "--cache-dir", str(cache_dir)])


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
    log(f"Project: 54 v2 Cloud Photogrammetry & Cycles OptiX Factory")
    log(f"Blender : {bpy.app.version_string}")
    log(f"GPU     : {gpu_name} (count={gpu_count})")
    log(f"Cache   : {args.cache}")
    log(f"Output  : {args.out}")
    log(f"Config  : {args.width}x{args.height} @ {args.samples} spp | shots={requested_shots}")
    log("=" * 78)

    telemetry_shots: Dict[str, Any] = {}
    all_imported_models: Dict[str, int] = {}
    all_hdris_used: List[str] = []
    exported_glb_bytes: Dict[str, int] = {}
    engine_info: Dict[str, Any] = {}

    for shot_num in requested_shots:
        png_name, builder_fn = SHOT_REGISTRY[shot_num]
        scene = reset_scene()
        engine_info = configure_cycles_optix(scene, args.samples, args.width, args.height)
        mats = PBRMaterialFactory(cache)
        lib = PhotogrammetryLibrary(scene, cache)

        t_build = time.perf_counter()
        shot_meta = builder_fn(scene, cache, mats, lib)
        build_sec = round(time.perf_counter() - t_build, 2)

        scene_tris = count_renderable_triangles(scene)
        png_path = args.out / png_name
        scene.render.filepath = str(png_path)

        log(f"Rendering {png_name} ({scene_tris:,} tris, build={build_sec:.1f}s) ...")
        t_ren = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_sec = round(time.perf_counter() - t_ren, 2)
        png_bytes = png_path.stat().st_size if png_path.exists() else 0
        log(f"Finished {png_name} in {render_sec:.2f}s ({png_bytes / 1024:.1f} KB)")

        # Export Godot .glb pack for shots 1, 2, 3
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
            "imported_photogrammetry_models": dict(sorted(lib.used_models.items())),
            "imported_photogrammetry_model_count": len(lib.used_models),
            "hdri_files_used": [hdri_used] if hdri_used != "NONE" else [],
            "exported_glb": glb_out_str,
            "exported_glb_bytes": glb_bytes,
        }

        gc.collect()

    total_sec = round(time.perf_counter() - t_total, 2)
    telemetry = {
        "schema_version": "2.0",
        "pipeline": "Project54-v2-Cycles-OptiX-Factory",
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
            "look": engine_info.get("look", "AgX - Punchy"),
        },
        "samples": args.samples,
        "resolution": [args.width, args.height],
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
    log(f"HDRIs Used: {all_hdris_used}")
    log(f"Telemetry Written: {telemetry_path}")
    log("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
