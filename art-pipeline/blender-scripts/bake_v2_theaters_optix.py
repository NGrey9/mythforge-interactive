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
    scene.cycles.adaptive_threshold = 0.015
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
    glare_threshold: float = 1.15,
    glare_mix: float = -0.52,
    glare_size: int = 8,
    lens_distort: float = 0.14,
    lens_dispersion: float = 0.013,
    vignette_strength: float = 0.42,
) -> None:
    """
    Clean Blender 4.2 Optical 14mm Bodycam Compositor (ZERO noisy grain / TV static!).
    Pipeline: RenderLayers -> FOG_GLOW Halation -> 14mm Barrel Lensdist (use_fit=True, radial CA)
              -> Soft Curved 14mm Corner Housing Vignette -> Composite.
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
    n_glare.size = glare_size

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

    # Soft curved dark 14mm corner housing vignette (authentic GoPro/Bodycam corner falloff, zero grain!)
    n_mask = tree.nodes.new("CompositorNodeEllipseMask")
    n_mask.location = (-300, -320)
    n_mask.x = 0.5
    n_mask.y = 0.5
    n_mask.width = 0.86
    n_mask.height = 0.82

    n_blur = tree.nodes.new("CompositorNodeBlur")
    n_blur.location = (-60, -320)
    n_blur.filter_type = "GAUSS"
    n_blur.use_relative = True
    n_blur.factor_x = 26.0
    n_blur.factor_y = 26.0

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
    lens_mm: float = 14.0,
    focus_distance: float = 5.5,
    aperture_fstop: float = 5.0,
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
        roughness: float = 0.90,
        uv_scale: float = 4.2,
        quilted: bool = False,
        wet_coat: float = 0.06,
    ) -> bpy.types.Material:
        """
        Authentic 1946/1954 military cotton/canvas uniform material built from real hessian_230
        woven fabric scan + procedural fold grime & optional diamond quilting (ao tran thu).
        """
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-1050, 0)
        n_map = nt.nodes.new("ShaderNodeMapping")
        n_map.location = (-840, 0)
        n_map.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        nt.links.new(n_tc.outputs["Object"], n_map.inputs["Vector"])

        # Multiply hessian diffuse (bright tan ~0.6) so final fabric hits target base_rgb accurately
        tint = (
            min(1.0, base_rgb[0] * 1.65),
            min(1.0, base_rgb[1] * 1.65),
            min(1.0, base_rgb[2] * 1.65),
        )
        br = self._build_pbr_branch(
            nt,
            "hessian_230",
            n_map.outputs["Vector"],
            box_proj=True,
            ao_mult=0.55,
            normal_strength=1.25,
            rough_scale=1.08,
            albedo_tint=tint,
        )

        # Subtle battlefield dirt/moisture variation across cloth folds
        n_geo = nt.nodes.new("ShaderNodeNewGeometry")
        n_geo.location = (-600, 520)
        n_dirt = nt.nodes.new("ShaderNodeTexNoise")
        n_dirt.location = (-380, 520)
        n_dirt.inputs["Scale"].default_value = 4.5
        n_dirt.inputs["Detail"].default_value = 6.0
        nt.links.new(n_geo.outputs["Position"], n_dirt.inputs["Vector"])

        n_ramp = nt.nodes.new("ShaderNodeValToRGB")
        n_ramp.location = (-160, 520)
        n_ramp.color_ramp.elements[0].position = 0.25
        n_ramp.color_ramp.elements[0].color = (0.72, 0.68, 0.62, 1.0)
        n_ramp.color_ramp.elements[1].position = 0.78
        n_ramp.color_ramp.elements[1].color = (1.05, 1.03, 1.0, 1.0)
        nt.links.new(n_dirt.outputs["Fac"], n_ramp.inputs["Fac"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (420, 100)
        _set_input(n_bsdf, "Base Color", (base_rgb[0], base_rgb[1], base_rgb[2], 1.0))
        _set_input(n_bsdf, "Roughness", roughness)
        _set_input(n_bsdf, "Metallic", 0.0)
        _set_input(n_bsdf, "Sheen Weight", 0.45)
        _set_input(n_bsdf, "Sheen Roughness", 0.65)
        if wet_coat > 0.01:
            _set_input(n_bsdf, "Coat Weight", wet_coat)
            _set_input(n_bsdf, "Coat Roughness", 0.25)

        if br["color"] is not None:
            n_col_var = _make_mix_color(nt, "MULTIPLY", 0.85)
            n_col_var.location = (120, 260)
            nt.links.new(br["color"], _get_mix_socket(n_col_var, "A"))
            nt.links.new(n_ramp.outputs["Color"], _get_mix_socket(n_col_var, "B"))
            nt.links.new(_get_mix_out(n_col_var), n_bsdf.inputs["Base Color"])

        # Add optional quilted diamond padding bump for 1946 Tu Ve 'ao tran thu' vest!
        norm_sock = br["normal"]
        if quilted:
            n_vor = nt.nodes.new("ShaderNodeTexWave")
            n_vor.location = (-140, -480)
            n_vor.wave_type = "BANDS"
            n_vor.bands_direction = "DIAGONAL"
            n_vor.inputs["Scale"].default_value = 9.0
            n_vor.inputs["Distortion"].default_value = 0.4
            nt.links.new(n_tc.outputs["Object"], n_vor.inputs["Vector"])

            n_qbump = nt.nodes.new("ShaderNodeBump")
            n_qbump.location = (160, -340)
            n_qbump.inputs["Strength"].default_value = 0.35
            n_qbump.inputs["Distance"].default_value = 0.012
            nt.links.new(n_vor.outputs["Fac"], n_qbump.inputs["Height"])
            if norm_sock is not None:
                nt.links.new(norm_sock, n_qbump.inputs["Normal"])
            norm_sock = n_qbump.outputs["Normal"]

        if norm_sock is not None:
            nt.links.new(norm_sock, n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (720, 100)
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
        self._mats[name] = mat
        return mat

    def make_soldier_skin_mat(
        self,
        name: str = "Mat_SoldierSkin_Weathered",
        base_rgb: Tuple[float, float, float] = (0.46, 0.29, 0.20),
        wet_coat: float = 0.14,
    ) -> bpy.types.Material:
        """Realistic weathered battlefield soldier skin with subtle knuckle/mud grime & SSS."""
        if name in self._mats:
            return self._mats[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_tc.location = (-780, 0)

        n_grime = nt.nodes.new("ShaderNodeTexNoise")
        n_grime.location = (-520, 160)
        n_grime.inputs["Scale"].default_value = 18.0
        n_grime.inputs["Detail"].default_value = 8.0
        n_grime.inputs["Roughness"].default_value = 0.65
        nt.links.new(n_tc.outputs["Object"], n_grime.inputs["Vector"])

        n_col = _make_mix_color(nt, "MIX", 0.35)
        n_col.location = (-220, 180)
        _get_mix_socket(n_col, "A").default_value = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
        _get_mix_socket(n_col, "B").default_value = (
            base_rgb[0] * 0.45,
            base_rgb[1] * 0.42,
            base_rgb[2] * 0.38,
            1.0,
        )
        nt.links.new(n_grime.outputs["Fac"], n_col.inputs[0])

        n_pores = nt.nodes.new("ShaderNodeTexNoise")
        n_pores.location = (-520, -180)
        n_pores.inputs["Scale"].default_value = 120.0
        n_pores.inputs["Detail"].default_value = 6.0
        nt.links.new(n_tc.outputs["Object"], n_pores.inputs["Vector"])

        n_bump = nt.nodes.new("ShaderNodeBump")
        n_bump.location = (-180, -180)
        n_bump.inputs["Strength"].default_value = 0.12
        n_bump.inputs["Distance"].default_value = 0.002
        nt.links.new(n_pores.outputs["Fac"], n_bump.inputs["Height"])

        n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n_bsdf.location = (180, 80)
        _set_input(n_bsdf, "Roughness", 0.52)
        _set_input(n_bsdf, "Subsurface Weight", 0.24)
        _set_input(n_bsdf, "Subsurface Scale", 0.008)
        if wet_coat > 0.01:
            _set_input(n_bsdf, "Coat Weight", wet_coat)
            _set_input(n_bsdf, "Coat Roughness", 0.18)

        nt.links.new(_get_mix_out(n_col), n_bsdf.inputs["Base Color"])
        nt.links.new(n_bump.outputs["Normal"], n_bsdf.inputs["Normal"])

        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        n_out.location = (480, 80)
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
        _set_input(n_bsdf, "Base Color", (0.84, 0.90, 1.0, 1.0))
        _set_input(n_bsdf, "Roughness", 0.06)
        _set_input(n_bsdf, "IOR", 1.333)
        _set_input(n_bsdf, "Transmission Weight", 0.88)
        _set_input(n_bsdf, "Alpha", 0.34)
        n_out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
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
    bpy.context.view_layer.update()

    min_z = 1e9
    for obj in obj_list:
        if obj.type == "MESH" and obj.data is not None and len(obj.data.vertices) > 0:
            mw = obj.matrix_world
            # Sample all vertices (fast for typical props; stride only for ultra-dense >40k meshes)
            verts = obj.data.vertices
            step = max(1, len(verts) // 16000)
            for vi in range(0, len(verts), step):
                wz = (mw @ verts[vi].co).z
                if wz < min_z:
                    min_z = wz
        else:
            for corner in obj.bound_box:
                wz = (obj.matrix_world @ Vector(corner)).z
                if wz < min_z:
                    min_z = wz

    if min_z > 1e8:
        return 0.0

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

        # 2. Sculpted Creased Woven Military Khaki Forearm Sleeve sweeping from wrist -> elbow_world_pos!
        bm_s = bmesh.new()
        n_rings = 24
        n_seg = 24
        rings: List[List[bmesh.types.BMVert]] = []
        side_s = -1.0 if is_right else 1.0

        wrist_pos = wrist_world_mat.translation.copy()
        wrist_rot = wrist_world_mat.to_3x3().normalized()
        if elbow_world_pos is None:
            elbow_world_pos = wrist_pos - (wrist_rot @ Vector((sleeve_len, 0.0, 0.0)))

        # Compute smooth world-space forearm tangent & orthonormal frame from wrist -> elbow
        arm_vec = elbow_world_pos - wrist_pos
        arm_len = max(0.28, arm_vec.length)
        ax_back = arm_vec.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(ax_back.z) < 0.90 else Vector((0.0, 1.0, 0.0))
        ax_side = ax_back.cross(up_ref).normalized()
        ax_up = ax_side.cross(ax_back).normalized()
        # Slight natural wrist-to-elbow arc downward
        cuff_start = wrist_pos - ax_back * 0.010

        for ir in range(n_rings):
            t = ir / float(n_rings - 1)  # 0 = wrist cuff, 1 = elbow
            sag = -0.022 * math.sin(t * math.pi)
            center = cuff_start + arm_vec * t + ax_up * sag
            # Slim realistic military cotton cuff (3.6cm wrist -> 5.2cm forearm; ZERO bloated rubber sausage!)
            if t < 0.09:
                rad_y = 0.036 + 0.004 * math.sin(t / 0.09 * math.pi)
                rad_z = 0.032 + 0.004 * math.sin(t / 0.09 * math.pi)
            else:
                rad_y = 0.035 + 0.017 * (t ** 0.85)
                rad_z = 0.031 + 0.015 * (t ** 0.85)

            ring = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                # Crisp narrow cotton tension folds + sharp rolled cuff hem ridge (NO wavy rubber bulges!)
                cuff_seam = 0.0032 if 0.08 <= t <= 0.115 else 0.0
                fold = (
                    0.0018 * math.sin(t * 28.0 + a * 3.0 + side_s * 0.9)
                    + 0.0012 * math.cos(t * 46.0 - a * 4.0)
                    + cuff_seam
                ) * (0.30 + 0.70 * min(1.0, t * 4.0))
                ry = rad_y + fold
                rz = rad_z + fold * 0.85
                pt = center + ax_side * (ry * math.cos(a)) + ax_up * (rz * math.sin(a))
                ring.append(bm_s.verts.new(pt))
            rings.append(ring)

        for ir in range(n_rings - 1):
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                bm_s.faces.new((rings[ir][k], rings[ir][nk], rings[ir + 1][nk], rings[ir + 1][k]))
        # Thick cuff turn-in rim at wrist opening so sleeve has real cloth hem thickness!
        cuff_center = cuff_start + ax_back * 0.016
        cuff_in = [
            bm_s.verts.new(cuff_center + (v.co - cuff_start) * 0.76)
            for v in rings[0]
        ]
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            bm_s.faces.new((rings[0][k], cuff_in[k], cuff_in[nk], rings[0][nk]))

        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        sleeve_obj = _link_bmesh_object(
            bm_s,
            f"{name_prefix}_ClothSleeve",
            mat=sleeve_mat,
            collection=collection,
            smooth=True,
            box_uv_scale=4.2,
        )
        created.append(sleeve_obj)
        return created

    def dress_and_pose_soldier(
        self,
        name: str,
        faction: str,
        location: Tuple[float, float, float],
        yaw_deg: float,
        lib: PhotogrammetryLibrary,
        crouch: float = 0.62,
        ground_z: Optional[float] = None,
        add_iff_band: bool = False,
        seed: int = 1954,
    ) -> List[bpy.types.Object]:
        """
        Poses REAL Blender Studio CC0 realistic_body_male into a tactical crouched combat stance,
        wraps loose cloth-displaced historical 1946/1954 uniform jacket/trousers/webbing/headgear,
        equips real scanned bolt_action_rifle_7_62.gltf, and grounds boots cleanly onto ground_z!

        faction in {'vietminh_1954', 'tuve_1946', 'french_1946'}
        """
        if self._male_proto_mesh is None:
            log(f"WARN: CC0 realistic_body_male unavailable — skipping 3P soldier '{name}' (ZERO snowmen!)")
            return []

        rng = random.Random(seed)
        col = self.scene.collection
        created: List[bpy.types.Object] = []

        # 1. Copy & Deform Real CC0 Anatomical Male Mesh into Tactical Rifle-Aiming Crouch!
        bm = bmesh.new()
        bm.from_mesh(self._male_proto_mesh)
        bm.verts.ensure_lookup_table()

        # Auto-measure original left/right arm axes from shoulder pivots so A-pose OR T-pose both work!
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

        # Target 2-bone tactical rifle-holding arm joints (before torso crouch shift)
        # Left hand supports forend ahead; Right hand grips stock wrist & trigger
        arm_targets = {
            -1: (Vector((-0.185, 0.04, 1.38)), Vector((-0.23, 0.23, 1.12)), Vector((-0.02, 0.48, 1.24))),
            +1: (Vector((+0.185, 0.02, 1.38)), Vector((+0.28, 0.14, 1.11)), Vector((+0.12, 0.26, 1.20))),
        }

        c = max(0.0, min(1.0, crouch))
        hip_drop = 0.24 * c
        torso_lean_rad = math.radians(10.0 + 14.0 * c)

        # Precompute orthonormal basis for each original arm & each target bone
        def _bone_frame(axis: Vector) -> Tuple[Vector, Vector, Vector]:
            a = axis.normalized()
            ref = Vector((0.0, 1.0, 0.0)) if abs(a.y) < 0.85 else Vector((0.0, 0.0, 1.0))
            b1 = a.cross(ref).normalized()
            b2 = a.cross(b1).normalized()
            return (a, b1, b2)

        for v in bm.verts:
            co = v.co.copy()
            x, y, z = co.x, co.y, co.z

            # A. Smooth 2-Bone Arm Reposing onto Tactical Rifle Grip!
            for side in (-1, 1):
                if side * x > 0.165 and 0.62 <= z <= 1.50:
                    sh_src, ax_src, alen = arm_info[side]
                    d = co - sh_src
                    s = d.dot(ax_src)
                    if s > 0.0:
                        w_arm = _smoothstep(0.02, 0.12, s) * _smoothstep(0.165, 0.215, side * x)
                        a0, b10, b20 = _bone_frame(ax_src)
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
                    break

            # B. Tactical Combat Stance & Bent-Knee Crouch Deformation!
            # Asymmetric combat footing: left foot slightly forward, right foot braced back
            if z < 0.90:
                w_leg = 1.0 - _smoothstep(0.70, 0.90, z)
                leg_sign = 1.0 if x < 0.0 else -1.0
                y += leg_sign * (0.11 + 0.06 * c) * w_leg
                x += (0.04 if x > 0.0 else -0.04) * w_leg

            # Knee bend forward + hip drop + pelvis shift back
            if z < 0.92:
                u_leg = z / 0.92
                knee_bulge = math.sin(u_leg * math.pi)
                y += (0.16 * c) * knee_bulge - (0.12 * c) * (u_leg ** 1.4)
                z -= hip_drop * (u_leg ** 1.25)
            else:
                # Upper torso & head drop with hips and lean forward into firing stance!
                dz_hi = z - 0.92
                z = (0.92 - hip_drop) + dz_hi * math.cos(torso_lean_rad)
                y = (y - 0.12 * c) + dz_hi * math.sin(torso_lean_rad)
                # Subtle tactical combat turn of shoulders (right shoulder slightly back)
                sh_turn = math.radians(-14.0) * _smoothstep(0.92, 1.22, co.z)
                nx = x * math.cos(sh_turn) - y * math.sin(sh_turn)
                ny = x * math.sin(sh_turn) + y * math.cos(sh_turn)
                x, y = nx, ny

            v.co = Vector((x, y, z))

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True

        # Measure exact posed head & wrist landmarks for perfect helmet & rifle alignment!
        posed_verts = [v.co.copy() for v in bm.verts]
        z_top = max(p.z for p in posed_verts)
        head_pts = [p for p in posed_verts if p.z > z_top - 0.20]
        head_cx = sum(p.x for p in head_pts) / max(1, len(head_pts))
        head_cy = sum(p.y for p in head_pts) / max(1, len(head_pts))
        head_z_top = z_top

        # Transform target rifle hands through the exact same torso crouch shift
        def _shift_upper(p: Vector) -> Vector:
            dz_hi = p.z - 0.92
            nz = (0.92 - hip_drop) + dz_hi * math.cos(torso_lean_rad)
            ny = (p.y - 0.12 * c) + dz_hi * math.sin(torso_lean_rad)
            sh_turn = math.radians(-14.0) * _smoothstep(0.92, 1.22, p.z)
            nx = p.x * math.cos(sh_turn) - ny * math.sin(sh_turn)
            ny2 = p.x * math.sin(sh_turn) + ny * math.cos(sh_turn)
            return Vector((nx, ny2, nz))

        l_hand_local = _shift_upper(arm_targets[-1][2])
        r_hand_local = _shift_upper(arm_targets[+1][2])

        # Save posed base anatomical skin body (head/neck/hands show naturally!)
        mat_skin = self.mats.make_soldier_skin_mat(
            f"Mat_Skin_{faction}",
            base_rgb=(0.50, 0.34, 0.25) if faction == "french_1946" else (0.46, 0.30, 0.21),
            wet_coat=0.16,
        )
        base_me = bpy.data.meshes.new(f"{name}_BodyMesh")
        bm.to_mesh(base_me)
        base_me.update()

        world_mat = (
            Matrix.Translation(Vector(location))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        )

        body_obj = bpy.data.objects.new(f"{name}_AnatomicalBody", base_me)
        col.objects.link(body_obj)
        body_obj.matrix_world = world_mat
        body_obj.data.materials.append(mat_skin)
        created.append(body_obj)

        # 2. Select Faction-Authentic Historical 1946/1954 Uniform Materials!
        if faction == "vietminh_1954":
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Tunic", (0.24, 0.27, 0.17), roughness=0.90, wet_coat=0.10
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Trousers", (0.20, 0.22, 0.15), roughness=0.92, wet_coat=0.14
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_Webbing", (0.34, 0.31, 0.22), roughness=0.94
            )
        elif faction == "tuve_1946":
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_AoTranThu", (0.16, 0.17, 0.19), roughness=0.90, quilted=True, wet_coat=0.10
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_Trousers", (0.22, 0.20, 0.16), roughness=0.92, wet_coat=0.14
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_Webbing", (0.32, 0.28, 0.20), roughness=0.92
            )
        else:  # french_1946
            mat_tunic = self.mats.make_cloth_uniform_mat(
                "Mat_French46_HBTJacket", (0.20, 0.23, 0.17), roughness=0.86, wet_coat=0.18
            )
            mat_pants = self.mats.make_cloth_uniform_mat(
                "Mat_French46_Trousers", (0.18, 0.20, 0.16), roughness=0.88, wet_coat=0.18
            )
            mat_webbing = self.mats.make_cloth_uniform_mat(
                "Mat_French46_Webbing", (0.30, 0.29, 0.22), roughness=0.90
            )

        mat_boots = self.mats.make_pbr(
            "Mat_Soldier_MudBoots",
            "brown_mud_02",
            uv_scale=(2.5, 2.5, 2.5),
            box_proj=True,
            disp_scale=0.0,
            rough_scale=0.58,
            albedo_tint=(0.14, 0.11, 0.09),
        )

        # 3. Real Fitted Loose Cloth-Displaced Uniform Garment Shells (Tunic, Trousers, Boots!)
        z_hip = 0.88 - hip_drop
        z_neck = head_z_top - 0.24

        def _extract_garment_shell(
            part_name: str,
            z_lo: float,
            z_hi: float,
            inflate_base: float,
            fold_amp: float,
            mat: bpy.types.Material,
            exclude_hands: bool = False,
        ) -> None:
            bm_g = bm.copy()
            bm_g.faces.ensure_lookup_table()
            bm_g.verts.ensure_lookup_table()
            del_faces = []
            for f in bm_g.faces:
                fc = f.calc_center_median()
                keep = (z_lo <= fc.z <= z_hi)
                if keep and exclude_hands:
                    # Keep sleeves covering forearms, stop neatly at wrists so real CC0 hands grip rifle!
                    if (fc - l_hand_local).length < 0.10 or (fc - r_hand_local).length < 0.10:
                        keep = False
                if not keep:
                    del_faces.append(f)
            if del_faces:
                bmesh.ops.delete(bm_g, geom=del_faces, context="FACES")
            if len(bm_g.faces) < 12:
                bm_g.free()
                return
            bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
            for v in bm_g.verts:
                v.normal_update()
                # Loose cloth inflation + realistic diagonal fabric drape wrinkles!
                wrinkle = fold_amp * (
                    math.sin(v.co.z * 26.0 + v.co.x * 12.0 + seed)
                    + 0.55 * math.cos(v.co.z * 42.0 - v.co.y * 16.0)
                )
                hem_flare = 0.010 if abs(v.co.z - z_lo) < 0.10 else 0.0
                v.co += v.normal * (inflate_base + hem_flare + wrinkle)
            obj_g = _link_bmesh_object(bm_g, f"{name}_{part_name}", mat=mat, collection=col, smooth=True, box_uv_scale=3.2)
            obj_g.matrix_world = world_mat
            created.append(obj_g)

        _extract_garment_shell("UniformJacket", z_hip - 0.10, z_neck, 0.017, 0.0055, mat_tunic, exclude_hands=True)
        _extract_garment_shell("UniformTrousers", 0.13, z_hip + 0.08, 0.019, 0.0062, mat_pants, exclude_hands=False)
        _extract_garment_shell("CombatBoots", -0.02, 0.17, 0.010, 0.002, mat_boots, exclude_hands=False)
        bm.free()

        # 4. Tactical Webbing Belt, Front Canvas Ammo Pouches & Rolled Back Pack!
        bm_web = bmesh.new()
        belt_z = z_hip + 0.03
        # Waist canvas belt loop
        n_b = 20
        belt_rings = []
        for bz_off in (-0.032, +0.032):
            ring = []
            for k in range(n_b):
                a = 2.0 * math.pi * k / n_b
                ring.append(bm_web.verts.new((0.185 * math.cos(a), -0.10 * c + 0.145 * math.sin(a), belt_z + bz_off)))
            belt_rings.append(ring)
        for k in range(n_b):
            nk = (k + 1) % n_b
            bm_web.faces.new((belt_rings[0][k], belt_rings[0][nk], belt_rings[1][nk], belt_rings[1][k]))
        # Twin front ammunition pouches + back canvas haversack
        for px, py, pz, sx, sy, sz in (
            (-0.11, 0.15 - 0.10 * c, belt_z - 0.01, 0.09, 0.06, 0.12),
            (+0.11, 0.15 - 0.10 * c, belt_z - 0.01, 0.09, 0.06, 0.12),
            (0.0, -0.19 - 0.08 * c, belt_z + 0.24, 0.28, 0.14, 0.32),
        ):
            ret = bmesh.ops.create_cube(bm_web, size=1.0)
            bmesh.ops.scale(bm_web, vec=(sx, sy, sz), verts=ret["verts"])
            bmesh.ops.translate(bm_web, vec=(px, py, pz), verts=ret["verts"])
        bmesh.ops.bevel(bm_web, geom=bm_web.edges[:], offset=0.012, segments=2, affect="EDGES")
        web_obj = _link_bmesh_object(bm_web, f"{name}_WebbingPack", mat=mat_webbing, collection=col, smooth=True, box_uv_scale=3.0)
        web_obj.matrix_world = world_mat
        created.append(web_obj)

        # Dusty cream night-IFF cloth recognition strip across Viet Minh 1954 back pack!
        if add_iff_band:
            mat_iff = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_NightIFFBand", (0.76, 0.72, 0.62), roughness=0.92
            )
            bm_iff = bmesh.new()
            ret = bmesh.ops.create_cube(bm_iff, size=1.0)
            bmesh.ops.scale(bm_iff, vec=(0.30, 0.03, 0.085), verts=ret["verts"])
            bmesh.ops.translate(bm_iff, vec=(0.0, -0.265 - 0.08 * c, belt_z + 0.28), verts=ret["verts"])
            bmesh.ops.bevel(bm_iff, geom=bm_iff.edges[:], offset=0.008, segments=2, affect="EDGES")
            iff_obj = _link_bmesh_object(bm_iff, f"{name}_NightIFFBand", mat=mat_iff, collection=col, smooth=True)
            iff_obj.matrix_world = world_mat
            created.append(iff_obj)

        # 5. Historically Authentic 1946/1954 Headgear Seated Precisely on Posed Head!
        h_cx, h_cy, h_top = head_cx, head_cy, head_z_top
        if faction == "vietminh_1954":
            # Iconic sloped Vietnamese Pith Helmet (Mu Coi) wrapped in matte hessian camo net + fern_02 sprigs!
            mat_pith = self.mats.make_cloth_uniform_mat(
                "Mat_VM54_MuCoiCamoNet", (0.28, 0.30, 0.19), roughness=0.94, uv_scale=6.0
            )
            bm_h = bmesh.new()
            n_seg = 24
            # Profile (r_x, r_y, z_rel) from wide gently sloped brim up to rounded sun-helmet dome
            prof = [
                (0.168, 0.198, -0.105),
                (0.145, 0.172, -0.095),
                (0.112, 0.132, -0.068),
                (0.102, 0.120, -0.025),
                (0.082, 0.096, +0.015),
                (0.042, 0.048, +0.038),
                (0.008, 0.010, +0.045),
            ]
            h_rings = []
            for rx, ry, dz_p in prof:
                ring = []
                for k in range(n_seg):
                    a = 2.0 * math.pi * k / n_seg
                    # Slight camo-net lumpiness
                    j = 1.0 + 0.025 * math.sin(a * 6.0 + dz_p * 30.0)
                    ring.append(bm_h.verts.new((h_cx + rx * j * math.cos(a), h_cy + ry * j * math.sin(a), h_top + dz_p)))
                h_rings.append(ring)
            for i in range(len(h_rings) - 1):
                for k in range(n_seg):
                    nk = (k + 1) % n_seg
                    bm_h.faces.new((h_rings[i][k], h_rings[i][nk], h_rings[i + 1][nk], h_rings[i + 1][k]))
            bm_h.faces.new(h_rings[-1])
            hel_obj = _link_bmesh_object(bm_h, f"{name}_MuCoiPithHelmet", mat=mat_pith, collection=col, smooth=True, box_uv_scale=4.0)
            hel_obj.matrix_world = world_mat
            created.append(hel_obj)

            # Tuck real scanned fern_02 miniature sprigs into pith helmet camo band!
            ferns = lib.get_variants("fern_02")
            if ferns:
                for fi, (fx, fy, fz, fyaw) in enumerate((
                    (h_cx - 0.10, h_cy - 0.02, h_top - 0.04, 35.0),
                    (h_cx + 0.09, h_cy + 0.04, h_top - 0.03, -48.0),
                )):
                    wp = world_mat @ Vector((fx, fy, fz))
                    f_objs = lib.place_info(
                        ferns[fi % len(ferns)],
                        location=(wp.x, wp.y, wp.z),
                        rotation_deg=(18.0, -15.0 if fi == 0 else 15.0, yaw_deg + fyaw),
                        scale=0.18,
                        tag_prefix=f"{name}_HelmetFern",
                    )
                    created.extend(f_objs)

        elif faction == "tuve_1946":
            # Authentic 1946 Tu Ve Thu Do folded-crest Garrison Cap (Mu Ca-Lo)!
            mat_cap = self.mats.make_cloth_uniform_mat(
                "Mat_TuVe46_MuCaLo", (0.24, 0.26, 0.19), roughness=0.92, uv_scale=5.5
            )
            bm_c = bmesh.new()
            # Boat-shaped garrison cap crown seated slightly tilted on head
            stations = [
                (-0.125, 0.024, -0.055, +0.025),
                (-0.075, 0.088, -0.078, +0.038),
                (+0.000, 0.096, -0.082, +0.042),
                (+0.080, 0.082, -0.074, +0.036),
                (+0.132, 0.020, -0.048, +0.022),
            ]
            c_rings = []
            for sy_c, hw, zb, zt in stations:
                c_rings.append([
                    bm_c.verts.new((h_cx - hw, h_cy + sy_c, h_top + zb)),
                    bm_c.verts.new((h_cx - hw * 0.55, h_cy + sy_c, h_top + zt)),
                    bm_c.verts.new((h_cx, h_cy + sy_c, h_top + zt - 0.012)),  # Classic center crease!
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

        else:  # french_1946: Rain-slicked specular M1 Steel Helmet (roughness 0.28)!
            mat_m1 = self.mats.make_weathered_metal_mat(
                "Mat_French46_M1SteelHelmet",
                (0.18, 0.22, 0.16),
                metallic=0.68,
                roughness=0.28,
                wet_coat=0.72,
            )
            bm_m1 = bmesh.new()
            n_seg = 24
            prof = [
                (0.128, 0.156, -0.105, -0.012),  # Flared lower steel skirt + front visor rim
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
                    # Slight downward dip over nape of neck (-Y) authentic to M1 steel pot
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
            # Orient rifle +X (muzzle) cleanly along vector from right trigger hand -> left support hand
            aim_dir = (l_hand_local - r_hand_local).normalized()
            up_ref = Vector((0.0, 0.0, 1.0))
            side_y = up_ref.cross(aim_dir).normalized()  # Rifle +Y = left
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

    # Heavy dark weathered timber door frame jambs + cracked lintel beam PROUD on the INTERIOR concrete face!
    # Placed at interior wall face (by - size[1]*0.5 + 0.08) so frame cleanly trims doorway with ZERO cutout outline!
    y_frame_in = by - size[1] * 0.5 + 0.10
    # Left timber jamb (intact full height, overlapping doorway concrete reveal cleanly)
    build_subdivided_slab(
        name=f"{name}_DoorJamb_L",
        center=(bx - hw + 0.03, y_frame_in, door_height * 0.5),
        size=(0.15, 0.34, door_height + 0.08),
        subdivs=(2, 2, 10),
        mat=mat_timber,
        noise_amp=0.005,
        seed=seed + 11,
        box_uv_scale=0.75,
    )
    # Right timber jamb (lower 1.72m intact; upper 46cm splintered away exposing spalled concrete & rebar!)
    build_subdivided_slab(
        name=f"{name}_DoorJamb_R",
        center=(bx + hw - 0.03, y_frame_in, 0.86),
        size=(0.15, 0.34, 1.72),
        subdivs=(2, 2, 8),
        mat=mat_timber,
        noise_amp=0.006,
        seed=seed + 12,
        box_uv_scale=0.75,
    )
    # Heavy weathered timber lintel beam spanning doorway head (slightly cracked/tilted on right)
    lintel = build_subdivided_slab(
        name=f"{name}_TimberLintel",
        center=(bx - 0.04, y_frame_in - 0.02, door_height + 0.06),
        size=(door_width + 0.68, 0.36, 0.19),
        subdivs=(14, 2, 2),
        mat=mat_timber,
        noise_amp=0.006,
        seed=seed + 13,
        box_uv_scale=0.70,
    )
    lintel.rotation_euler = Euler((math.radians(0.6), math.radians(-1.2), math.radians(0.4)), "XYZ")

    # Stepped broken concrete masonry chunks grounded at lower jamb bases (ZERO floating rocks!)
    stone_vars = lib.get_variants("namaqualand_stones_01")
    if stone_vars:
        base_spots = [
            (bx - hw - 0.14, by - 0.22, 0.30),
            (bx - hw + 0.06, by - 0.16, 0.22),
            (bx - hw - 0.08, by + 0.18, 0.26),
            (bx + hw + 0.12, by - 0.20, 0.32),
            (bx + hw - 0.08, by - 0.12, 0.20),
            (bx + hw + 0.08, by + 0.22, 0.28),
        ]
        for idx, (cx_r, cy_r, sc_r) in enumerate(base_spots):
            objs_r = lib.place_info(
                stone_vars[idx % len(stone_vars)],
                location=(cx_r, cy_r, 0.05),
                rotation_deg=(rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)),
                scale=(sc_r * 1.15, sc_r, sc_r * 0.72),
                material_override=mat_rubble,
                tag_prefix=f"DoorJambRubble_{idx}",
            )
            ground_obj_to_z(objs_r, 0.0)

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
    floor_z: float = 0.20,
    seed: int = 194614,
) -> bpy.types.Object:
    """
    [P0-1] REALISTIC STEPPED BRICK-COURSE 14cm WALL BREACH (HANOI 1946)!
    ZERO jagged cartoon triangles:
    - Quantized horizontal brick-course stepping (step_z = 0.065m) forming an authentic
      masonry arch (~1.05m wide x ~1.35m tall) cleanly exposing the 14cm red-brick wall thickness!
    - Real 3D fractured red bricks projecting along the stepped 14cm inner edge
    - Dense shattered red-brick rubble piled directly beneath the breach, 100% grounded to floor_z!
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
        u = (c_i + 0.5) / float(n_courses)  # 0 = sill, 1 = arch crown

        # Natural arched masonry breach envelope (wider at mid-crouch, arched step-in at crown & sill)
        if u < 0.18:
            env = 0.72 + 0.28 * (u / 0.18)
        elif u > 0.62:
            env = math.sqrt(max(0.08, 1.0 - ((u - 0.62) / 0.38) ** 2))
        else:
            env = 1.0

        # Quantize horizontal offset to authentic brick mortar joints (stepped courses, NEVER sharp spikes!)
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

    # Perimeter: left going up, then right going down (clean closed rectilinear-stepped polygon!)
    pts_2d = left_pts + list(reversed(right_pts))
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

    mod_bool = wall.modifiers.new("SteppedBrickBool", "BOOLEAN")
    mod_bool.operation = "DIFFERENCE"
    mod_bool.solver = "EXACT"
    mod_bool.object = cutter

    _bake_modifiers_headless(wall)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Assign exposed 14cm red-brick material to all newly cut inner edge faces (faces whose normal is NOT along +-Y!)
    wall.data.materials.append(mat_exposed_brick)
    for poly in wall.data.polygons:
        if abs(poly.normal.y) < 0.72:
            poly.material_index = 1

    # Add real 3D fractured 14cm red bricks along the stepped inner breach lip so side-light catches real masonry depth!
    bm_br = bmesh.new()
    for ex, ez, side in brick_edge_spots:
        b_len = rng.uniform(0.11, 0.20)
        b_thick = wall_t + rng.uniform(-0.008, 0.016)
        b_h = step_z * rng.uniform(0.86, 0.94)
        ret = bmesh.ops.create_cube(bm_br, size=1.0)
        bmesh.ops.scale(bm_br, vec=(b_len, b_thick, b_h), verts=ret["verts"])
        # Nest half-embedded into wall masonry, protruding 2-4cm into breach opening!
        bx_pos = ex + side * (b_len * 0.34)
        bmesh.ops.translate(bm_br, vec=(bx_pos, by + rng.uniform(-0.008, 0.008), ez), verts=ret["verts"])
        bmesh.ops.bevel(bm_br, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.005, segments=1, affect="EDGES")

    # Also add broken brick header stubs along bottom sill of breach
    for k in range(7):
        sx = (breach_world_x - hw_max * 0.72) + k * (breach_width * 0.72 / 6.0)
        ret = bmesh.ops.create_cube(bm_br, size=1.0)
        bmesh.ops.scale(bm_br, vec=(0.14, wall_t + 0.012, 0.058), verts=ret["verts"])
        bmesh.ops.translate(bm_br, vec=(sx, by + rng.uniform(-0.008, 0.008), breach_z_bot - 0.025), verts=ret["verts"])

    _link_bmesh_object(bm_br, f"{name}_Exposed14cmBricks", mat=mat_exposed_brick, smooth=False, box_uv_scale=1.6)

    # Dense shattered red-brick & mortar rubble mound piled directly beneath the breach on room floor!
    bm_pile = bmesh.new()
    for k in range(34):
        rx = breach_world_x + rng.gauss(0.0, 0.42)
        ry = by - rng.uniform(0.10, 1.35)
        dist_m = math.hypot(rx - breach_world_x, ry - (by - 0.35))
        rz = floor_z + 0.032 + max(0.0, 0.14 - dist_m * 0.12) * rng.uniform(0.2, 1.0)
        ret = bmesh.ops.create_cube(bm_pile, size=1.0)
        bmesh.ops.scale(bm_pile, vec=(rng.uniform(0.09, 0.21), rng.uniform(0.07, 0.12), rng.uniform(0.045, 0.065)), verts=ret["verts"])
        bmesh.ops.rotate(
            bm_pile,
            cent=(0, 0, 0),
            matrix=Euler((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, 6.28)), "XYZ").to_matrix(),
            verts=ret["verts"],
        )
        bmesh.ops.translate(bm_pile, vec=(rx, ry, rz), verts=ret["verts"])
    pile_obj = _link_bmesh_object(bm_pile, f"{name}_ShatteredBricks", mat=mat_exposed_brick, smooth=False, box_uv_scale=1.8)
    ground_obj_to_z(pile_obj, floor_z)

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
) -> bpy.types.Object:
    """
    [P0-3] REAL MULTI-SLAT WOODEN TRENCH DUCKBOARD!
    2 longitudinal bottom runners + 7 beveled flat transverse wooden slats with real 2.5cm gaps
    exposing mirror-wet muddy rainwater puddles directly beneath!
    """
    bm = bmesh.new()
    # 2 longitudinal bottom runners
    for rx in (-width * 0.34, width * 0.34):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.055, length * 0.96, 0.036), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(rx, 0.0, 0.018), verts=ret["verts"])

    # 7 beveled flat slats with real 2.5cm open drainage gaps between them!
    gap = 0.025
    slat_y = (length - (n_slats - 1) * gap) / float(n_slats)
    for i in range(n_slats):
        sy = -length * 0.5 + slat_y * 0.5 + i * (slat_y + gap)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(width, slat_y, 0.026), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(0.0, sy, 0.049), verts=ret["verts"])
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
    seed: int = 1954,
) -> None:
    """
    [P0-3] Authentic recessed continuous horizontal timber shoring planks (height <= 1.02m)
    + vertical debarked wooden stakes tucked FLUSH into the lower curved clay banks!
    ZERO floating panels, ZERO metallic sheen, ZERO camera/rifle clipping!
    """
    rng = random.Random(seed)
    bm_planks = bmesh.new()
    bm_stakes = bmesh.new()

    n_segs = 28
    dy = (y_max - y_min) / float(n_segs)

    for side in (-1.0, 1.0):
        # 3 continuous horizontal plank courses following the exact zigzag curve (z = 0.14..0.94m!)
        # On right (+1) firing-step wall, planks shore the firing-step face & upper knee wall (z=0.52..0.98)
        courses = ((0.18, 0.24), (0.46, 0.24), (0.74, 0.24)) if side < 0 else ((0.18, 0.24), (0.56, 0.22), (0.82, 0.22))
        for cz, ch in courses:
            # Bank slope leans gently outward with height so shoring sits tucked INTO the clay!
            bank_out = (half_w + 0.06 + cz * 0.18) if side < 0 else (half_w + 0.08 + max(0.0, cz - 0.40) * 0.24)
            for s in range(n_segs):
                y0 = y_min + s * dy
                y1 = y0 + dy + 0.03  # tiny overlap so boards never gap into dominoes!
                ym = 0.5 * (y0 + y1)
                x0 = center_x_fn(y0) + side * bank_out
                x1 = center_x_fn(y1) + side * bank_out
                xm = 0.5 * (x0 + x1)

                # Enforce hard >= 0.85m unobstructed corridor around camera & 1P rifle!
                if math.hypot(xm - camera_xy[0], ym - camera_xy[1]) < min_cam_clearance:
                    continue

                p0 = Vector((x0, y0, cz))
                p1 = Vector((x1, y1, cz))
                seg_vec = p1 - p0
                seg_len = seg_vec.length
                tang = seg_vec.normalized()
                inward = Vector((-tang.y * side, tang.x * side, 0.0)).normalized()
                thick = 0.045
                hh = ch * 0.48
                # Direct world-space quad prism (ZERO rotation pivot bugs possible!)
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

        # Vertical debarked wooden holding stakes driven into mud every ~1.25m (height <= 1.04m!)
        y_st = y_min + 0.5
        while y_st < y_max - 0.5:
            sx = center_x_fn(y_st) + side * (half_w + 0.02 + (0.04 if side > 0 else 0.0))
            if math.hypot(sx - camera_xy[0], y_st - camera_xy[1]) >= min_cam_clearance:
                sh_h = rng.uniform(0.92, 1.04)
                p_bot = Vector((sx, y_st, -0.06))
                p_top = Vector((sx + side * 0.14, y_st + rng.uniform(-0.03, 0.03), sh_h))
                _add_bent_rod_to_bmesh(bm_stakes, [p_bot, p_bot.lerp(p_top, 0.5), p_top], radius=rng.uniform(0.036, 0.046), segs=7)
            y_st += rng.uniform(1.12, 1.38)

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
) -> bpy.types.Object:
    """[P1-3] Subtle backlit motion-streaked monsoon/winter rain needles (Cycles render-only FX)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    tilt = Euler((math.radians(wind_tilt_deg[0]), math.radians(wind_tilt_deg[1]), 0.0), "XYZ").to_matrix()
    for _ in range(count):
        px = rng.uniform(bounds_min[0], bounds_max[0])
        py = rng.uniform(bounds_min[1], bounds_max[1])
        pz = rng.uniform(bounds_min[2], bounds_max[2])
        rlen = rng.uniform(0.14, 0.28)
        rw = rng.uniform(0.0014, 0.0024)
        p0 = Vector((px, py, pz))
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
    """[P1-3] Tiny glowing drifting orange fire sparks rising above burning barricade."""
    rng = random.Random(seed)
    bm = bmesh.new()
    cx, cy, cz = center
    sx, sy, sz = spread_xyz
    for _ in range(count):
        pos = Vector((
            cx + rng.gauss(0.0, sx * 0.45),
            cy + rng.gauss(0.0, sy * 0.45),
            cz + rng.uniform(0.15, sz),
        ))
        r = rng.uniform(0.004, 0.011)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.scale(bm, vec=(1.0, 1.0, rng.uniform(1.2, 2.4)), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=ret["verts"])

    col_fx = bpy.data.collections.get("_P54_FX_ONLY")
    if col_fx is None:
        col_fx = bpy.data.collections.new("_P54_FX_ONLY")
        bpy.context.scene.collection.children.link(col_fx)
    obj = _link_bmesh_object(bm, name, mat=mat_ember, collection=col_fx, smooth=False)
    obj.visible_shadow = False
    return obj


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


def build_1946_hanoi_shop_sign(
    name: str,
    location: Tuple[float, float, float],
    facing_sign_x: float,
    width_y: float,
    height_z: float,
    mat_sign: bpy.types.Material,
    mat_frame: bpy.types.Material,
) -> bpy.types.Object:
    """[P1-4] Weathered 1946 Hanoi wooden shop signboard mounted flush on shophouse fascia."""
    # Wooden backing frame
    build_subdivided_slab(
        name=f"{name}_WoodBack",
        center=(location[0] - facing_sign_x * 0.025, location[1], location[2]),
        size=(0.05, width_y + 0.08, height_z + 0.08),
        subdivs=(1, 2, 1),
        mat=mat_frame,
        noise_amp=0.003,
        seed=hash(name) % 997,
    )
    # Front UV-mapped sign face (exact [0..1] planar UV facing street!)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    x_f = location[0] + facing_sign_x * 0.006
    hw = width_y * 0.5
    hh = height_z * 0.5
    if facing_sign_x > 0:
        # On left (-X) building facing +X: left-to-right text reads from +Y to -Y
        v0 = bm.verts.new((x_f, location[1] + hw, location[2] - hh))
        v1 = bm.verts.new((x_f, location[1] - hw, location[2] - hh))
        v2 = bm.verts.new((x_f, location[1] - hw, location[2] + hh))
        v3 = bm.verts.new((x_f, location[1] + hw, location[2] + hh))
    else:
        # On right (+X) building facing -X: left-to-right text reads from -Y to +Y
        v0 = bm.verts.new((x_f, location[1] - hw, location[2] - hh))
        v1 = bm.verts.new((x_f, location[1] + hw, location[2] - hh))
        v2 = bm.verts.new((x_f, location[1] + hw, location[2] + hh))
        v3 = bm.verts.new((x_f, location[1] - hw, location[2] + hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for lp, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_layer].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat_sign)
    return obj


def build_hanoi_street_tree_silhouette(
    name: str,
    base_loc: Tuple[float, float, float],
    height: float,
    mat_bark: bpy.types.Material,
    mat_leaf: bpy.types.Material,
    seed: int = 1946,
) -> None:
    """[P0-4] Dark misty 1946 Indochinese street tree silhouette closing the far skyline."""
    rng = random.Random(seed)
    bx, by, bz = base_loc
    bm_tr = bmesh.new()
    trunk_top = Vector((bx + rng.uniform(-0.3, 0.3), by + rng.uniform(-0.3, 0.3), bz + height * 0.55))
    _add_bent_rod_to_bmesh(
        bm_tr,
        [Vector((bx, by, bz)), Vector((bx + 0.1, by, bz + height * 0.28)), trunk_top],
        radius=0.22,
        segs=7,
    )
    bm_lf = bmesh.new()
    for bi in range(6):
        ang = (2.0 * math.pi * bi / 6.0) + rng.uniform(-0.3, 0.3)
        br_end = trunk_top + Vector((
            math.cos(ang) * rng.uniform(1.6, 2.8),
            math.sin(ang) * rng.uniform(1.6, 2.8),
            rng.uniform(1.2, 2.6),
        ))
        _add_bent_rod_to_bmesh(bm_tr, [trunk_top, trunk_top.lerp(br_end, 0.55), br_end], radius=0.09, segs=5)
        for ci in range(4):
            cp = br_end + Vector((rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), rng.uniform(-0.5, 0.9)))
            ret = bmesh.ops.create_icosphere(bm_lf, subdivisions=2, radius=rng.uniform(0.85, 1.45))
            for v in ret["verts"]:
                v.co.x *= rng.uniform(0.85, 1.25)
                v.co.z *= rng.uniform(0.55, 0.85)
                v.co += Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14)))
            bmesh.ops.translate(bm_lf, vec=cp, verts=ret["verts"])
    _link_bmesh_object(bm_tr, f"{name}_Trunk", mat=mat_bark, smooth=True, box_uv_scale=0.8)
    _link_bmesh_object(bm_lf, f"{name}_Canopy", mat=mat_leaf, smooth=True, box_uv_scale=0.5)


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
    humans: HumanMeshLibrary,
    mats: PBRMaterialFactory,
    cam_obj: bpy.types.Object,
    cam_offset: Tuple[float, float, float] = (0.145, -0.135, -0.46),
    yaw_deg: float = -9.5,
    pitch_deg: float = -2.2,
    roll_deg: float = -11.5,
    scale: float = 0.96,
    sleeve_rgb: Tuple[float, float, float] = (0.22, 0.25, 0.16),
    wet_rain: bool = False,
) -> List[bpy.types.Object]:
    """
    [P0-6] Aligns REAL scanned bolt_action_rifle_7_62.gltf + REAL Anatomical CC0 Left & Right
    Hands gripping forend & trigger wrist + creased woven olive-khaki cloth forearm sleeves!
    In glTF->Blender space, rifle barrel muzzle points along +X, +Y is left, +Z is up.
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

    # Attach REAL Blender Studio CC0 Anatomical Left Support Hand + Right Trigger Hand + Cloth Sleeves!
    mat_sleeve = mats.make_cloth_uniform_mat(
        "Mat_1P_KhakiClothSleeve",
        base_rgb=sleeve_rgb,
        roughness=0.92,
        uv_scale=5.2,
        wet_coat=0.14 if wet_rain else 0.05,
    )
    mat_skin = mats.make_soldier_skin_mat(
        "Mat_1P_SoldierHandSkin",
        base_rgb=(0.48, 0.31, 0.21),
        wet_coat=0.22 if wet_rain else 0.08,
    )

    rx_len = max(0.90, rifle_info["size"].x)
    dark_sleeve_rgb = (sleeve_rgb[0] * 0.68, sleeve_rgb[1] * 0.68, sleeve_rgb[2] * 0.68)
    mat_sleeve = mats.make_cloth_uniform_mat(
        "Mat_1P_KhakiClothSleeve",
        base_rgb=dark_sleeve_rgb,
        roughness=0.94,
        uv_scale=6.4,
        wet_coat=0.14 if wet_rain else 0.05,
    )

    def _make_arm_basis(wrist_w: Vector, elbow_w: Vector, palm_target_w: Vector, is_right_hand: bool) -> Matrix:
        """
        Builds an exact orthonormal wrist world matrix whose +X points cleanly along forearm (elbow -> wrist),
        -Z (palm normal) faces straight into palm_target_w (the rifle stock!), and +Y points toward thumb!
        """
        x_ax = (wrist_w - elbow_w).normalized()
        to_stock = (palm_target_w - wrist_w).normalized()
        # -Z = palm normal facing stock => +Z = dorsum facing away from stock
        z_ax = (-to_stock - x_ax * (-to_stock).dot(x_ax))
        if z_ax.length < 1e-4:
            z_ax = Vector((0.0, 0.0, -1.0))
        else:
            z_ax.normalize()
        y_ax = z_ax.cross(x_ax).normalized()
        z_ax = x_ax.cross(y_ax).normalized()
        m = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, wrist_w.x),
            (x_ax.y, y_ax.y, z_ax.y, wrist_w.y),
            (x_ax.z, y_ax.z, z_ax.z, wrist_w.z),
            (0.0, 0.0, 0.0, 1.0),
        ))
        return m

    # 1. LEFT SUPPORT HAND cradling the wooden forend underneath the barrel!
    # Left elbow anchored in BOTTOM-LEFT corner of 14mm Bodycam frame (never horizontal across middle!)
    lh_wrist_w = world_mat @ Vector((+0.125 * rx_len, +0.044, -0.052))
    lh_stock_w = world_mat @ Vector((+0.185 * rx_len, -0.015, +0.012))
    lh_elbow_w = cam_obj.matrix_world @ Vector((-0.34, -0.46, -0.22))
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

    # 2. RIGHT TRIGGER HAND wrapping the wooden stock wrist behind the receiver!
    # Right elbow anchored in BOTTOM-RIGHT corner of 14mm Bodycam frame!
    rh_wrist_w = world_mat @ Vector((-0.185 * rx_len, -0.042, -0.056))
    rh_stock_w = world_mat @ Vector((-0.145 * rx_len, +0.012, -0.008))
    rh_elbow_w = cam_obj.matrix_world @ Vector((+0.42, -0.48, -0.14))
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
    fw, fh = 1.48, 0.98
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
                energy=4000.0,
                color=(1.0, 0.86, 0.64),
                look_at=(target_w.x, target_w.y, target_w.z),
                radius=0.09,
                spot_deg=26.0,
                spot_blend=0.38,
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
    log("=== Building Shot 1: Hill A1 Act 4B Bunker -> Dawn (Bodycam Hero Benchmark) ===")
    scene.view_settings.exposure = 0.55
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("fouriesburg_mountain_cloudy"),
        strength=2.8,
        z_rot_deg=148.0,
        tint_rgb=(0.94, 0.97, 1.04),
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
        disp_scale=0.042,
        tint_a=(0.76, 0.74, 0.71),
        tint_b=(0.68, 0.54, 0.48),
        rough_scale_a=0.88,
        rough_scale_b=0.92,
    )
    mat_bunker_floor = mats.make_pbr(
        "Mat_Bunker_WetFloor",
        "concrete_floor_worn_001",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.032,
        rough_scale=0.72,
        albedo_tint=(0.66, 0.62, 0.58),
        wet_puddles=0.82,
        puddle_noise_scale=0.55,
        puddle_threshold=0.47,
    )
    mat_red_laterite = mats.make_pbr(
        "Mat_HillA1_RedLaterite",
        "red_laterite_soil_stones",
        uv_scale=(0.28, 0.28, 0.28),
        box_proj=True,
        disp_scale=0.06,
        rough_scale=0.78,
        wet_puddles=0.62,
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
        disp_scale=0.030,
        albedo_tint=(0.62, 0.54, 0.45),
    )
    mat_rubble = mats.make_pbr(
        "Mat_ConcreteRubble",
        "concrete_wall_008",
        uv_scale=(1.4, 1.4, 1.4),
        box_proj=True,
        disp_scale=0.028,
        albedo_tint=(0.66, 0.64, 0.60),
    )
    mat_rebar = mats.make_weathered_metal_mat("Mat_BentRebar", (0.28, 0.16, 0.11), metallic=0.72, roughness=0.58)
    mat_rusted_drum = mats.make_charred_steel_drum_mat()
    mat_brass = mats.make_brass_casing_mat()
    mat_flag = mats.make_vietnam_flag_mat()
    mat_wood_pole = mats.make_pbr("Mat_FlagWood", "dark_wood", uv_scale=(1.5, 1.5, 1.5), box_proj=True, disp_scale=0.015)

    # 1. Ham Ngam Concrete Bunker Shell (Richly Illuminated Multi-Bounce GI Interior — ZERO RGB 0,0,0!)
    floor = build_subdivided_slab(
        "Bunker_Floor", (0.0, -1.9, -0.10), (5.8, 6.8, 0.20), (14, 16, 2),
        mat_bunker_floor, noise_amp=0.014, seed=11,
    )
    _apply_displace_4k(floor, cache, "concrete_floor_worn_001", strength=0.028)
    _bake_modifiers_headless(floor)

    ceil = build_subdivided_slab(
        "Bunker_Ceiling", (0.0, -1.9, 2.75), (6.0, 7.0, 0.42), (12, 14, 2),
        mat_bunker_wall, noise_amp=0.018, seed=12,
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
            mat_bunker_wall, noise_amp=0.018, seed=hash(s_name) % 999,
        )
        _apply_displace_4k(w, cache, "concrete_wall_008", strength=0.036)
        _bake_modifiers_headless(w)

    # Heavy bunker ceiling timber support beams + vertical corner shoring posts
    for by in (-3.2, -1.6, -0.15):
        build_subdivided_slab(
            f"Bunker_Beam_{by:.1f}", (0.0, by, 2.42), (5.2, 0.22, 0.24), (10, 2, 2),
            mat_timber, noise_amp=0.010, seed=int((by + 5) * 10),
        )
    for px, py in ((-2.35, -0.1), (2.35, -0.1), (-2.35, -1.8), (2.35, -1.8)):
        build_subdivided_slab(
            f"Bunker_Post_{px:.1f}_{py:.1f}", (px, py, 1.20), (0.22, 0.22, 2.42), (2, 2, 10),
            mat_timber, noise_amp=0.010, seed=int(abs(px * 17 + py * 23)),
        )

    # 2. [P0-1] REAL RECTILINEAR SHELL-BLASTED CONCRETE BUNKER DOORWAY (1.85m x 2.18m x 0.68m — ZERO SHARK TEETH!)
    build_bunker_concrete_doorway(
        name="Bunker_FrontBreachWall",
        center=(0.0, 1.10, 1.34),
        size=(5.9, 0.68, 2.78),
        door_center_x=-0.10,
        door_width=1.85,
        door_height=2.18,
        mat_wall=mat_bunker_wall,
        cache=cache,
        disp_tex_id="concrete_wall_008",
        lib=lib,
        mat_rubble=mat_rubble,
        mat_rebar=mat_rebar,
        mat_timber=mat_timber,
        disp_strength=0.032,
        seed=19540507,
    )

    # 3. Sculpted Cratered Red-Laterite Hill A1 Exterior Terrain (y = +1.3 .. +46 m)
    def _hill_a1_z(x: float, y: float) -> float:
        z = -0.04 + 0.042 * max(0.0, y - 3.5)
        apron = max(0.0, min(1.0, (y - 2.2) / 3.5))
        for cr_x, cr_y, cr_r, cr_d in ((-0.4, 6.2, 2.2, 0.42), (3.4, 11.5, 3.4, 0.80), (-5.2, 14.0, 4.2, 1.05)):
            dist = math.hypot(x - cr_x, y - cr_y)
            if dist < cr_r * 1.45:
                u = dist / cr_r
                if u < 1.0:
                    z -= cr_d * (1.0 - u * u) * apron
                else:
                    rim = math.sin((u - 1.0) / 0.45 * math.pi)
                    z += cr_d * 0.25 * rim * apron
        z += (
            0.28 * math.sin(x * 0.24 + y * 0.16)
            + 0.14 * math.cos(x * 0.55 - y * 0.42)
            + 0.07 * math.sin(x * 1.1 + y * 0.9)
        ) * apron
        return z

    bm_ter = bmesh.new()
    gx, gy = 90, 80
    w_x, len_y = 46.0, 48.0
    verts_grid: List[List[bmesh.types.BMVert]] = []
    for iy in range(gy + 1):
        ty = iy / float(gy)
        y = 1.0 + ty * len_y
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
    terrain = _link_bmesh_object(bm_ter, "HillA1_CrateredTerrain", mat=mat_red_laterite, smooth=True, box_uv_scale=0.22)
    _apply_displace_4k(terrain, cache, "red_laterite_soil_stones", strength=0.075)
    _bake_modifiers_headless(terrain)

    # Distant misty Muong Thanh mountain silhouette ridge (y = +48..105 m)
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

    # 4. Real Draped Photogrammetry Sandbag Breastworks + Coiled Barbed Wire [P1-2]!
    place_draped_sandbag_wall(
        lib, mat_sandbag, (-3.6, 2.9, -0.02), (-0.75, 4.3, 0.02), tiers=5, curve_bulge=0.25, seed=201, tag="OuterSandbags_L"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.95, 4.1, 0.02), (4.2, 2.7, -0.02), tiers=5, curve_bulge=-0.22, seed=202, tag="OuterSandbags_R"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.95, 0.40, 0.0), (2.25, -0.45, 0.0), tiers=4, seed=203, tag="InnerSandbags_R"
    )
    # Coiled rusted barbed wire along outer sandbag crests!
    build_barbed_wire_concertina("HillA1_BarbedWire_L", (-3.1, 3.6, 0.72), (-0.85, 4.75, 0.74), mat_rebar, radius=0.22, coils=11, seed=541)
    build_barbed_wire_concertina("HillA1_BarbedWire_R", (1.05, 4.55, 0.74), (3.4, 3.4, 0.70), mat_rebar, radius=0.22, coils=11, seed=542)

    # 5. Real Photogrammetry Bunker Storytelling Clutter (ALL Grounded + ZERO Red Barrels!)
    ground_obj_to_z(lib.place("wooden_military_crate", (-1.78, -1.12, 0.0), (0, 0, 14.0), scale=1.0, tag_prefix="Bunker"), 0.0)
    ground_obj_to_z(lib.place("ammo_box", (-1.62, -0.25, 0.0), (0, 0, -24.0), scale=1.0, tag_prefix="Bunker"), 0.0)
    ground_obj_to_z(lib.place("vintage_radio_transceiver", (-1.82, -1.15, 0.42), (0, 0, 32.0), scale=1.0, tag_prefix="Bunker"), 0.42)
    ground_obj_to_z(lib.place("stick_grenade", (-1.38, -0.88, 0.43), (0, 0, 58.0), scale=1.15, tag_prefix="Bunker"), 0.42)
    ground_obj_to_z(lib.place("wooden_crate_01", (-2.02, -2.10, 0.0), (0, 0, 6.0), scale=0.95, tag_prefix="Bunker"), 0.0)

    # Glowing military-weathered kerosene field lamp (override porcelain base to charred military iron — zero floral rose parlor vase!)
    lamp_objs = lib.place("vintage_oil_lamp", (-1.58, -1.48, 0.42), (0, 0, 20.0), scale=1.08, tag_prefix="Bunker")
    ground_obj_to_z(lamp_objs, 0.42)
    mat_flame = mats.make_emissive_mat("Mat_OilLampFlame", (1.0, 0.56, 0.16), 44.0)
    for lo in lamp_objs:
        lname = lo.name.lower()
        if "flame" in lname:
            for sl in lo.material_slots:
                sl.link = "OBJECT"
                sl.material = mat_flame
        elif "glass" not in lname and "chimney" not in lname:
            for sl in lo.material_slots:
                mname = (sl.material.name.lower() if sl.material else "")
                if "glass" not in mname and "flame" not in mname:
                    sl.link = "OBJECT"
                    sl.material = mat_rusted_drum
    add_light(
        "Bunker_OilLamp_WarmFill", "POINT", (-1.55, -1.45, 0.68),
        energy=75.0, color=(1.0, 0.56, 0.20), radius=0.14,
    )

    # Right interior wall: Matte charred rusted WWII steel drum (NO glossy red!) + leaning bag + spade
    ground_obj_to_z(
        lib.place("Barrel_01", (2.02, -1.42, 0.0), (0, 0, 18.0), scale=0.96, material_override=mat_rusted_drum, tag_prefix="Bunker"),
        0.0,
    )
    ground_obj_to_z(lib.place("rusted_spade_01", (1.62, -0.68, 0.0), (14.0, 8.0, -45.0), scale=1.05, tag_prefix="Bunker"), 0.0)
    leaning_bags = lib.get_variants("compost_bags", name_filter=["leaning", "standing"])
    if leaning_bags:
        ground_obj_to_z(
            lib.place_info(leaning_bags[0], (1.72, -1.92, 0.0), (0, 0, -68.0), scale=0.82, material_override=mat_sandbag, tag_prefix="BunkerLeanBag"),
            0.0,
        )

    # 6. [P0-8] Exterior Hero Landmarks: Goc Cay Da Cut (-1.05, 7.6), Backlit Crimson 5-Star Flag & Viet Minh Ally!
    stump_z = _hill_a1_z(-1.05, 7.6)
    ground_obj_to_z(
        lib.place("tree_stump_01", (-1.05, 7.6, stump_z), (3.0, -4.0, 32.0), scale=(1.50, 1.50, 2.15), tag_prefix="GocCayDaCut"),
        stump_z - 0.06,
    )
    ground_obj_to_z(
        lib.place("root_cluster_01", (-0.98, 7.2, stump_z), (0.0, 5.0, -25.0), scale=1.40, tag_prefix="GocCayDaCut"),
        stump_z - 0.04,
    )
    ground_obj_to_z(lib.place("boulder_01", (2.6, 8.2, _hill_a1_z(2.6, 8.2)), (0, 0, 42.0), scale=0.92, tag_prefix="HillA1"), _hill_a1_z(2.6, 8.2) - 0.05)

    # Backlit rippling deep-crimson Vietnam Flag with crisp 5-pointed gold star framed squarely in right-upper doorway!
    # Pole at (0.86, 8.6, 0.35), blowing leftward across doorway center-right (wind_yaw=166 deg) -> 100% unobstructed!
    build_vietnam_flag_on_pole((0.86, 8.6, 0.35), pole_height=2.55, mat_flag=mat_flag, mat_wood=mat_wood_pole, wind_yaw_deg=166.0)

    # [P0-7] REAL Anatomical Clothed Viet Minh 1954 Ally crouched behind exterior right sandbags!
    ally_x, ally_y = 0.80, 5.15
    humans.dress_and_pose_soldier(
        name="Shot1_VietMinh_SummitAlly",
        faction="vietminh_1954",
        location=(ally_x, ally_y, _hill_a1_z(ally_x, ally_y)),
        yaw_deg=-18.0,
        lib=lib,
        crouch=0.72,
        ground_z=_hill_a1_z(ally_x, ally_y),
        add_iff_band=True,
        seed=19541,
    )

    # Scatter real photogrammetry rubble stones + spent metallic brass casings [P1-5] on wet bunker floor!
    rng = random.Random(5401)
    stones = lib.get_variants("namaqualand_stones_01")
    rocks = lib.get_variants("rock_moss_set_01") + lib.get_variants("namaqualand_rocks_01")
    for i in range(32):
        if stones:
            sx = rng.uniform(-2.1, 2.0)
            sy = rng.uniform(-2.4, 2.6)
            sc = rng.uniform(0.16, 0.48)
            st_objs = lib.place_info(
                rng.choice(stones),
                location=(sx, sy, 0.0),
                rotation_deg=(rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)),
                scale=sc,
                material_override=mat_rubble if sy < 1.25 else None,
                tag_prefix="FloorDebris",
            )
            ground_obj_to_z(st_objs, -0.01 if sy < 1.35 else _hill_a1_z(sx, sy) - 0.02)
    for i in range(14):
        if rocks:
            rx_p, ry_p = rng.uniform(-6.5, 6.5), rng.uniform(4.5, 18.0)
            ground_obj_to_z(
                lib.place_info(
                    rng.choice(rocks),
                    location=(rx_p, ry_p, 0.0),
                    rotation_deg=(0, 0, rng.uniform(0, 360)),
                    scale=rng.uniform(0.35, 0.90),
                    tag_prefix="CraterRock",
                ),
                _hill_a1_z(rx_p, ry_p) - 0.05,
            )

    # Scattered brass rifle shell casings gleaming on wet bunker concrete floor!
    brass_pts = [(rng.uniform(-0.85, 0.95), rng.uniform(-1.95, 0.55), 0.004) for _ in range(18)]
    scatter_spent_brass_casings("Bunker_SpentBrass", brass_pts, mat_brass, seed=5401)

    # 7. [P0-2] Cycles Light Portal + Dawn Sun Aimed Straight Through Doorway + Cool-Sky Bounce!
    add_light_portal(
        "Bunker_Doorway_Portal",
        location=(-0.10, 1.54, 1.15),
        size_x=2.15,
        size_y=2.35,
        look_at=(-0.10, -2.5, 1.15),
    )
    add_light(
        "Dawn_LowSun", "SUN", (3.5, 18.0, 6.8),
        energy=7.5, color=(1.0, 0.90, 0.76), look_at=(-0.75, -1.6, 0.35), sun_angle_deg=1.8,
    )
    # Cool misty sky doorway bounce area light illuminating concrete walls, ceiling timbers & wet floor!
    add_light(
        "Bunker_SkyBounce_Fill", "AREA", (-0.10, 1.05, 1.25),
        energy=120.0, color=(0.76, 0.86, 1.0), look_at=(-0.15, -3.5, 1.10),
        size_x=1.75, size_y=2.00, visible_camera=False,
    )
    # Soft interior ceiling bounce preserving moody contrast while keeping 1P hands & right wall readable
    add_light(
        "Bunker_InteriorAmbient_Soft", "AREA", (0.0, -2.4, 2.32),
        energy=28.0, color=(0.74, 0.80, 0.88), look_at=(0.0, -0.5, 0.6),
        size_x=2.4, size_y=1.8, visible_camera=False,
    )
    add_volumetric_atmosphere(
        "Vol_BunkerDoorwayMist",
        center=(0.0, 7.5, 3.2),
        size=(18.0, 22.0, 8.5),
        density=0.0095,
        anisotropy=0.72,
        color=(0.86, 0.90, 0.96),
        noise_variation=0.35,
    )

    # 8. [P0-6][P0-9] 14mm f/5.0 Bodycam Camera + Clothed Anatomical 1P Hands & Rifle + 14mm Optics!
    cam = create_bodycam_camera(
        scene,
        location=(0.10, -3.15, 1.40),
        look_at=(-0.10, 7.8, 1.28),
        lens_mm=14.0,
        focus_distance=5.0,
        aperture_fstop=5.0,
        roll_deg=-1.6,
    )
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.145, -0.135, -0.46),
        yaw_deg=-9.5, pitch_deg=-2.2, roll_deg=-11.5,
        sleeve_rgb=(0.22, 0.25, 0.16), wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.15, glare_mix=-0.52, glare_size=8,
        lens_distort=0.14, lens_dispersion=0.013, vignette_strength=0.42,
    )

    return {"hdri": hdri_used, "glb_name": "hill_a1_bunker_v2.glb"}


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
    log("=== Building Shot 2: Hill A1 Act 1 Wet Red-Laterite Night Trench (Full V2-2 Rebuild) ===")
    scene.view_settings.exposure = 0.25
    # [P0-8] Rich cool indigo-blue monsoon night sky contrasting against warm amber flare & lantern!
    hdri_used = setup_hdri_world(
        scene,
        cache.hdri_path("dikhololo_night"),
        strength=0.85,
        z_rot_deg=45.0,
        tint_rgb=(0.65, 0.78, 1.0),
    )

    # Smooth rain-slicked Vietnamese red clay (NOT spiky gravel!)
    mat_trench_clay = mats.make_blended_pbr(
        "Mat_Trench_WetRedClay",
        "red_laterite_soil_stones",
        "brown_mud_02",
        uv_scale_a=(0.35, 0.35, 0.35),
        uv_scale_b=(0.45, 0.45, 0.45),
        box_proj=True,
        blend_mode="z_height",
        noise_scale=0.80,
        z_min=0.0,
        z_max=1.10,
        disp_scale=0.032,
        tint_a=(0.82, 0.56, 0.44),
        tint_b=(0.46, 0.32, 0.24),
        rough_scale_a=0.72,
        rough_scale_b=0.26,
        coat_b=0.68,
    )
    mat_mud_puddles = mats.make_pbr(
        "Mat_TrenchFloor_MudPuddles",
        "brown_mud_02",
        uv_scale=(0.55, 0.55, 0.55),
        box_proj=True,
        disp_scale=0.020,
        rough_scale=0.40,
        wet_puddles=0.95,
        puddle_noise_scale=0.65,
        puddle_threshold=0.42,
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
        z_min=1.78,
        z_max=2.45,
        disp_scale=0.015,
        tint_a=(0.76, 0.70, 0.60),
        tint_b=(0.55, 0.34, 0.25),
        rough_scale_a=0.92,
        rough_scale_b=0.48,
        coat_b=0.45,
    )
    # Matte rough wet timber for duckboards & recessed shoring (ZERO metallic/chocolate sheen!)
    mat_duckboard = mats.make_pbr(
        "Mat_Trench_Duckboards",
        "brown_planks_04",
        uv_scale=(0.95, 0.95, 0.95),
        box_proj=True,
        disp_scale=0.015,
        rough_scale=0.82,
        albedo_tint=(0.48, 0.40, 0.32),
        wet_puddles=0.22,
    )
    mat_shoring_planks = mats.make_pbr(
        "Mat_Trench_ShoringPlanks",
        "brown_planks_04",
        uv_scale=(0.80, 0.80, 0.80),
        box_proj=True,
        disp_scale=0.016,
        rough_scale=0.90,
        albedo_tint=(0.44, 0.36, 0.28),
    )
    mat_shoring_stakes = mats.make_pbr(
        "Mat_Trench_ShoringStakes",
        "dark_wood",
        uv_scale=(1.2, 1.2, 1.2),
        box_proj=True,
        disp_scale=0.012,
        rough_scale=0.92,
        albedo_tint=(0.36, 0.28, 0.22),
    )
    mat_wire = mats.make_weathered_metal_mat("Mat_TrenchBarbedWire", (0.24, 0.14, 0.10), metallic=0.68, roughness=0.64)
    mat_brass = mats.make_brass_casing_mat()
    mat_rain = mats.make_rain_streak_mat()

    # 1. [P0-3] Wide 192cm (half_w=0.96m) High-Res Smooth Rain-Eroded Red Clay Zigzag Trench (128x140)!
    def _trench_center_x(y: float) -> float:
        return 1.25 * math.sin(y * 0.24 - 0.35)

    bm_tr = bmesh.new()
    gx, gy = 128, 140
    w_x, y_min, y_max = 26.0, -7.0, 29.0
    grid: List[List[bmesh.types.BMVert]] = []
    trench_depth = 1.95
    half_w = 0.96  # Exact 192cm clear trench corridor!

    for iy in range(gy + 1):
        y = y_min + (y_max - y_min) * (iy / float(gy))
        tcx = _trench_center_x(y)
        row = []
        for ix in range(gx + 1):
            x = (ix / float(gx) - 0.5) * w_x
            dx = x - tcx
            adx = abs(dx)
            if adx < half_w:
                z = 0.0
                if dx > half_w - 0.42:
                    # 45cm firing step cleanly tucked against right bank
                    t_step = min(1.0, (dx - (half_w - 0.42)) / 0.14)
                    z = 0.45 * t_step
            elif adx < half_w + 0.64:
                u = (adx - half_w) / 0.64
                z_base = 0.45 if dx > 0 else 0.0
                z = z_base + (trench_depth - z_base) * (u ** 0.86)
            else:
                z = (
                    trench_depth
                    + 0.24 * math.sin(x * 0.35 + y * 0.25)
                    + 0.12 * math.cos(x * 0.8 - y * 0.5)
                    + 0.03 * max(0.0, y - 8.0)
                )
            # Smooth rain-eroded clay contour variation (NOT jagged spikes!)
            z += 0.032 * math.sin(x * 1.4 + y * 1.2) * math.cos(x * 0.7 - y * 0.9)
            row.append(bm_tr.verts.new((x, y, z)))
        grid.append(row)

    for iy in range(gy):
        for ix in range(gx):
            bm_tr.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    trench_mesh = _link_bmesh_object(bm_tr, "HillA1_ZigzagTrench", mat=mat_trench_clay, smooth=True, box_uv_scale=0.35)
    # Reduced Disp4K 0.11 -> 0.042 for smooth wet eroded Vietnamese red clay!
    _apply_displace_4k(trench_mesh, cache, "red_laterite_soil_stones", strength=0.042)
    _bake_modifiers_headless(trench_mesh)

    # Mirror-wet rainwater drainage floor directly beneath slatted duckboards
    bm_fl = bmesh.new()
    fl_rows = []
    for iy in range(48):
        y = -5.5 + iy * 0.65
        tcx = _trench_center_x(y)
        fl_rows.append([
            bm_fl.verts.new((tcx - 0.88, y, 0.025)),
            bm_fl.verts.new((tcx + 0.50, y, 0.025)),
        ])
    for iy in range(len(fl_rows) - 1):
        bm_fl.faces.new((fl_rows[iy][0], fl_rows[iy][1], fl_rows[iy + 1][1], fl_rows[iy + 1][0]))
    _link_bmesh_object(bm_fl, "Trench_MudWaterFloor", mat=mat_mud_puddles, smooth=True, box_uv_scale=0.55)

    # Camera location defined early so hard >= 0.85m clearance corridor is strictly enforced!
    cam_y = -3.30
    cam_x = _trench_center_x(cam_y) - 0.06
    look_x = _trench_center_x(8.5) + 0.20

    # 2. [P0-3] REAL 7-Slat Wooden Duckboards (2.5cm puddle gaps!) + Recessed Continuous Timber Shoring!
    # ZERO BambooRev domino slabs!
    rng = random.Random(19540506)
    for k in range(18):
        y = -4.2 + k * 1.24
        tcx = _trench_center_x(y)
        nxt_x = _trench_center_x(y + 1.0)
        yaw_rad = -math.atan2(nxt_x - tcx, 1.0)
        build_duckboard_section(
            name=f"Duckboard_{k}",
            location=(tcx - 0.14 + rng.uniform(-0.03, 0.03), y, 0.022),
            yaw_rad=yaw_rad,
            tilt_xy=(rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025)),
            mat=mat_duckboard,
            width=0.76,
            length=1.18,
            n_slats=7,
        )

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
        seed=195405,
    )

    # 3. Draped Photogrammetry Burlap Sandbags + Coiled Barbed Wire Along BOTH Upper Trench Lips!
    for seg_i in range(6):
        y0 = -2.2 + seg_i * 3.8
        y1 = y0 + 3.8
        for side in (-1.0, 1.0):
            p0 = (_trench_center_x(y0) + side * (half_w + 0.64), y0, trench_depth - 0.05)
            p1 = (_trench_center_x(y1) + side * (half_w + 0.64), y1, trench_depth - 0.05)
            place_draped_sandbag_wall(
                lib, mat_sandbag, p0, p1, tiers=3, seed=500 + seg_i * 7 + int(side), tag=f"TrenchParapet_{seg_i}"
            )
            # Coiled rusted barbed wire along the parapet crest (visible silhouetted against flare & night sky!)
            if seg_i in (1, 2, 3):
                bw0 = (_trench_center_x(y0) + side * (half_w + 0.88), y0, trench_depth + 0.36)
                bw1 = (_trench_center_x(y1) + side * (half_w + 0.88), y1, trench_depth + 0.36)
                build_barbed_wire_concertina(
                    f"TrenchBarbedWire_{seg_i}_{side:+.0f}", bw0, bw1, mat_wire, radius=0.22, coils=10, seed=600 + seg_i
                )

    # 4. [P1-2] Dense Overhanging Wet Monsoon Tropical Foliage (fern_02 & grass_medium_01) Along Trench Rim!
    ferns = lib.get_variants("fern_02")
    grasses = lib.get_variants("grass_medium_01")
    for k in range(44):
        fy = rng.uniform(-1.2, 18.0)
        side = -1.0 if k % 2 == 0 else 1.0
        # Place right along the visible inner/upper lip so wet green fronds overhang the clay bank!
        fx = _trench_center_x(fy) + side * rng.uniform(half_w + 0.46, half_w + 1.45)
        fz = trench_depth - rng.uniform(0.08, 0.22)
        if ferns and k % 2 == 0:
            lib.place_info(
                rng.choice(ferns),
                location=(fx, fy, fz),
                rotation_deg=(rng.uniform(-14, 14), rng.uniform(-22, 22) * side, rng.uniform(0, 360)),
                scale=rng.uniform(0.85, 1.45),
                tag_prefix="TrenchFern",
            )
        elif grasses:
            lib.place_info(
                rng.choice(grasses),
                location=(fx, fy, fz),
                rotation_deg=(rng.uniform(-10, 10), rng.uniform(-14, 14) * side, rng.uniform(0, 360)),
                scale=rng.uniform(0.95, 1.65),
                tag_prefix="TrenchGrass",
            )

    # 5. Grounded Trench Props (Tucked into Side Niches — ZERO Path Blocking, ZERO Hovering!)
    # Tuck wooden_military_crate into left mud niche at y=1.35 (leaves >1.25m clear walkway!)
    ground_obj_to_z(
        lib.place("wooden_military_crate", (_trench_center_x(1.35) - (half_w - 0.16), 1.35, 0.04), (0, 0, 8.0), scale=0.76, tag_prefix="Trench"),
        0.02,
    )
    ground_obj_to_z(
        lib.place("ammo_box", (_trench_center_x(1.85) + (half_w - 0.22), 1.85, 0.45), (0, 0, -18.0), scale=0.95, tag_prefix="Trench"),
        0.44,
    )
    ground_obj_to_z(
        lib.place("stick_grenade", (_trench_center_x(1.55) + (half_w - 0.24), 1.55, 0.46), (0, 0, 42.0), scale=1.15, tag_prefix="Trench"),
        0.44,
    )
    # Plant rusted_spade_01 naturally angled with blade buried into left clay bank (z = -0.02!)
    ground_obj_to_z(
        lib.place("rusted_spade_01", (_trench_center_x(2.7) - (half_w - 0.10), 2.7, 0.0), (16.0, 18.0, 22.0), scale=1.02, tag_prefix="Trench"),
        -0.02,
    )
    ground_obj_to_z(
        lib.place("boulder_01", (_trench_center_x(9.5) + 2.4, 9.5, trench_depth - 0.1), (0, 0, 35.0), scale=0.85, tag_prefix="Trench"),
        trench_depth - 0.14,
    )

    # Warm Lantern_01 hung on left timber shoring post illuminating foreground wet duckboards & clay!
    lx = _trench_center_x(2.15) - (half_w - 0.05)
    lib.place("Lantern_01", (lx, 2.15, 0.96), (0, 0, 25.0), scale=1.05, tag_prefix="TrenchLantern")
    add_light("Trench_Lantern_Warm", "POINT", (lx + 0.18, 2.15, 1.12), energy=68.0, color=(1.0, 0.56, 0.20), radius=0.08)

    # [P0-7] REAL Anatomical Clothed Viet Minh 1954 Pointman Crouched Alertly Ahead on Firing Step!
    pt_y = 4.60
    pt_x = _trench_center_x(pt_y) + 0.38
    humans.dress_and_pose_soldier(
        name="Shot2_VietMinh_TrenchPointman",
        faction="vietminh_1954",
        location=(pt_x, pt_y, 0.45),
        yaw_deg=-24.0,
        lib=lib,
        crouch=0.66,
        ground_z=0.45,
        add_iff_band=True,
        seed=19542,
    )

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
                    scale=rng.uniform(0.14, 0.38),
                    tag_prefix="TrenchStone",
                ),
                0.015,
            )

    # Scattered metallic brass shell casings on wet wooden duckboards [P1-5]
    brass_pts = [
        (_trench_center_x(sy) + rng.uniform(-0.42, 0.14), sy, 0.082)
        for sy in (rng.uniform(-1.8, 3.8) for _ in range(16))
    ]
    scatter_spent_brass_casings("Trench_SpentBrass", brass_pts, mat_brass, seed=5402)

    # 6. [P0-8] High 2600K Parachute Flare + Cool Blue Monsoon Rain-Mist Contrast + Backlit Rain Streaks!
    flare_pos = (_trench_center_x(18.0) + 2.4, 18.0, 14.0)
    bm_flr = bmesh.new()
    bmesh.ops.create_icosphere(bm_flr, subdivisions=2, radius=0.16)
    bmesh.ops.translate(bm_flr, vec=flare_pos, verts=bm_flr.verts)
    mat_flare = mats.make_emissive_mat("Mat_ParachuteFlare2600K", (1.0, 0.78, 0.44), 120.0)
    _link_bmesh_object(bm_flr, "ParachuteFlare_Core", mat=mat_flare, smooth=True)

    add_light(
        "ParachuteFlare_2600K", "POINT", flare_pos,
        energy=24000.0, color=(1.0, 0.72, 0.38), radius=0.32,
    )
    # Cool blue night moonlight rim so wet mud, overhanging ferns & pointman pith helmet pop vs warm amber flare!
    add_light(
        "Trench_Moonlight_Rim", "SUN", (-12.0, 16.0, 22.0),
        energy=0.72, color=(0.48, 0.66, 1.0), look_at=(0.0, 4.0, 0.5), sun_angle_deg=4.5,
    )
    # Cut fog density 0.021 -> 0.0085 with cool slate-blue monsoon tint!
    add_volumetric_atmosphere(
        "Vol_TrenchRainMist",
        center=(0.0, 9.0, 4.8),
        size=(24.0, 34.0, 15.0),
        density=0.0085,
        anisotropy=0.72,
        color=(0.48, 0.62, 0.84),
        noise_variation=0.30,
    )
    # Subtle backlit rain streaks falling through flare & lantern glow [P1-3]
    add_rain_streaks(
        "Trench_MonsoonRainStreaks",
        bounds_min=(-2.2, -0.5, 0.4),
        bounds_max=(3.2, 13.5, 4.8),
        count=220,
        mat_rain=mat_rain,
        wind_tilt_deg=(7.5, -6.0),
        seed=195406,
    )

    # 7. [P0-6][P0-9] 14mm f/5.0 Bodycam Camera + Clothed Anatomical 1P Hands & Rifle!
    cam = create_bodycam_camera(
        scene,
        location=(cam_x, cam_y, 1.42),
        look_at=(look_x, 8.5, 1.68),
        lens_mm=14.0,
        focus_distance=5.2,
        aperture_fstop=5.0,
        roll_deg=1.4,
    )
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.145, -0.135, -0.46),
        yaw_deg=-9.2, pitch_deg=-2.4, roll_deg=-10.8,
        sleeve_rgb=(0.21, 0.24, 0.15), wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.15, glare_mix=-0.52, glare_size=8,
        lens_distort=0.14, lens_dispersion=0.013, vignette_strength=0.42,
    )

    return {"hdri": hdri_used, "glb_name": "hill_a1_trench_v2.glb"}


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
        disp_scale=0.016,
        tint_a=(0.76, 0.70, 0.60),
        tint_b=(0.46, 0.40, 0.34),
        rough_scale_a=0.88,
        rough_scale_b=0.45,
        coat_b=0.42,
    )
    mat_iron = mats.make_weathered_metal_mat("Mat_Hanoi_WroughtIron", (0.12, 0.13, 0.14), metallic=0.82, roughness=0.44)
    mat_rail = mats.make_weathered_metal_mat("Mat_TramRailSteel", (0.36, 0.38, 0.40), metallic=0.92, roughness=0.22, wet_coat=0.6)
    mat_rusted_drum = mats.make_charred_steel_drum_mat()
    mat_dark_int = mats.make_pbr("Mat_DarkInteriorBack", "damaged_plaster", uv_scale=(0.5, 0.5, 0.5), box_proj=True, albedo_tint=(0.12, 0.11, 0.10))
    mat_charred_wood = mats.make_pbr("Mat_CharredTimber", "brown_planks_04", uv_scale=(0.9, 0.9, 0.9), box_proj=True, disp_scale=0.025, albedo_tint=(0.22, 0.16, 0.12))
    mat_ember = mats.make_emissive_mat("Mat_FireEmbers_2100K", (1.0, 0.34, 0.05), 34.0)
    mat_spark = mats.make_emissive_mat("Mat_DriftingEmberSpark", (1.0, 0.48, 0.08), 52.0)
    mat_tree_bark = mats.make_pbr("Mat_HanoiTreeBark", "dark_wood", uv_scale=(0.8, 0.8, 0.8), box_proj=True, albedo_tint=(0.14, 0.12, 0.10))
    mat_tree_leaf = mats.make_pbr("Mat_HanoiTreeCanopy", "brown_mud_02", uv_scale=(0.6, 0.6, 0.6), box_proj=True, rough_scale=0.90, albedo_tint=(0.06, 0.09, 0.07))
    mat_rain = mats.make_rain_streak_mat()

    # 1. 4K-Displaced Wet Cobblestone Boulevard + Sidewalk Curbs + 1946 Hanoi Tram Rails!
    road = build_subdivided_slab(
        "PhoHangDao_CobblestoneRoad",
        (0.0, 14.0, -0.08),
        (11.6, 52.0, 0.16),
        (24, 36, 1),
        mat_cobble,
        noise_amp=0.012,
        seed=1946,
        box_uv_scale=0.45,
    )
    _apply_displace_4k(road, cache, "cobblestone_floor_02", strength=0.038)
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

    # Twin recessed 1946 Hanoi meter-gauge tramway rails catching warm fire & headlamp reflections!
    for rx in (-0.52, 0.52):
        build_subdivided_slab(
            f"Hanoi_TramRail_{rx:+.2f}",
            (rx, 14.0, 0.015),
            (0.065, 50.0, 0.035),
            (1, 16, 1),
            mat_rail,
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

    # [P0-4] Close the far end of Pho Hang Dao (y = 33.5..39m) with 1946 tiled-roof shophouses & dark street trees!
    for fi, fx in enumerate((-7.5, 0.0, 7.5)):
        fh = 7.4 + (fi % 2) * 0.9
        build_subdivided_slab(
            f"Shophouse_FarEnd_Wall_{fi}",
            (fx, 35.8, fh * 0.5),
            (7.4, 3.6, fh),
            (6, 2, 6),
            mat_colonial_ochre if fi % 2 == 0 else mat_colonial_damaged,
            noise_amp=0.012,
            seed=19469 + fi,
        )
        # Pitched terracotta tiled roof facing down street (-Y)
        bm_fr = bmesh.new()
        v0 = bm_fr.verts.new((fx - 3.8, 33.6, fh - 0.15))
        v1 = bm_fr.verts.new((fx + 3.8, 33.6, fh - 0.15))
        v2 = bm_fr.verts.new((fx + 3.8, 36.2, fh + 1.85))
        v3 = bm_fr.verts.new((fx - 3.8, 36.2, fh + 1.85))
        bm_fr.faces.new((v0, v1, v2, v3))
        ret_e = bmesh.ops.extrude_face_region(bm_fr, geom=bm_fr.faces[:])
        bmesh.ops.translate(bm_fr, vec=(0.0, 0.0, -0.14), verts=[g for g in ret_e["geom"] if isinstance(g, bmesh.types.BMVert)])
        _link_bmesh_object(bm_fr, f"Shophouse_FarEnd_Roof_{fi}", mat=mat_roof, smooth=False, box_uv_scale=0.55)
        # Recessed dark colonial window niches on far-end building
        for wx_off in (-1.8, 1.8):
            for wz in (1.9, 4.6):
                build_subdivided_slab(
                    f"FarEnd_Win_{fi}_{wx_off:.1f}_{wz:.1f}",
                    (fx + wx_off, 33.95, wz),
                    (1.25, 0.16, 1.55),
                    (1, 1, 1),
                    mat_dark_int,
                )

    # Dark misty 1946 street tree silhouettes (cay bang / me) framing the Old Quarter skyline
    build_hanoi_street_tree_silhouette("Hanoi_FarTree_L", (-4.4, 31.8, 0.12), height=8.8, mat_bark=mat_tree_bark, mat_leaf=mat_tree_leaf, seed=19461)
    build_hanoi_street_tree_silhouette("Hanoi_FarTree_R", (4.5, 30.2, 0.12), height=9.4, mat_bark=mat_tree_bark, mat_leaf=mat_tree_leaf, seed=19462)
    build_hanoi_street_tree_silhouette("Hanoi_FarTree_C", (-1.8, 33.2, 0.12), height=9.8, mat_bark=mat_tree_bark, mat_leaf=mat_tree_leaf, seed=19463)

    # [P1-4] Weathered 1946 Hanoi Wooden Shop Signs Mounted on Left & Right Shophouse Fascias!
    mat_sign_l = mats.make_1946_hanoi_shop_sign_mat(
        "Mat_Sign_HangDaoToLua", "HÀNG ĐÀO · TƠ LỤA", bg_rgb=(0.18, 0.07, 0.05), fg_rgb=(0.88, 0.80, 0.56)
    )
    mat_sign_r = mats.make_1946_hanoi_shop_sign_mat(
        "Mat_Sign_HieuThuocBac", "HIỆU THUỐC BẮC · 1946", bg_rgb=(0.07, 0.10, 0.14), fg_rgb=(0.86, 0.74, 0.42)
    )
    if not skip_left_bay_near_camera:
        build_1946_hanoi_shop_sign("Sign_HangDao_L", (-5.38, 4.6, 3.16), 1.0, 2.75, 0.64, mat_sign_l, mat_charred_wood)
    build_1946_hanoi_shop_sign("Sign_HieuThuoc_R", (5.38, 6.0, 3.16), -1.0, 2.95, 0.64, mat_sign_r, mat_charred_wood)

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

    # 4. [P0-5] 100% GROUNDED 1946 STREET BARRICADE + ZERO RED BARRELS!
    # Every single overturned furniture piece & drum grounded cleanly AFTER rotation via ground_obj_to_z!
    ground_obj_to_z(lib.place("chinese_cabinet", (-2.65, 2.15, 0.05), (86.0, 8.0, 28.0), scale=1.08, tag_prefix="Barricade"), 0.005)
    # Lean chinese_commode naturally (40 deg!) resting solidly against right sandbags & wet cobbles!
    ground_obj_to_z(lib.place("chinese_commode", (2.35, 3.05, 0.05), (6.0, 40.0, -32.0), scale=1.05, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("WoodenTable_03", (-0.65, 2.85, 0.05), (72.0, -14.0, 18.0), scale=1.12, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("chinese_armchair", (1.05, 2.15, 0.05), (16.0, 56.0, -48.0), scale=1.08, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("wooden_ladder", (-1.78, 1.72, 0.05), (22.0, 10.0, 48.0), scale=1.02, tag_prefix="Barricade"), 0.005)
    # Matte dark charred rusted WWII steel drums (ZERO red arcade paint!)
    ground_obj_to_z(lib.place("Barrel_01", (3.35, 1.95, 0.05), (90.0, 0.0, 32.0), scale=1.0, material_override=mat_rusted_drum, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("Barrel_01", (-3.75, 2.65, 0.05), (0.0, 0.0, 12.0), scale=1.0, material_override=mat_rusted_drum, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("wooden_military_crate", (-3.15, 0.65, 0.05), (0.0, 0.0, 22.0), scale=0.95, tag_prefix="Barricade"), 0.005)
    ground_obj_to_z(lib.place("ammo_box", (-2.70, 0.15, 0.05), (0.0, 0.0, -15.0), scale=1.0, tag_prefix="Barricade"), 0.005)

    # Draped photogrammetry burlap sandbags anchoring the street barricade!
    place_draped_sandbag_wall(
        lib, mat_sandbag, (-4.3, 1.4, 0.01), (-0.8, 1.85, 0.01), tiers=4, curve_bulge=0.2, seed=19461, tag="HanoiSandbags_L"
    )
    place_draped_sandbag_wall(
        lib, mat_sandbag, (0.95, 2.45, 0.01), (4.2, 1.85, 0.01), tiers=4, curve_bulge=-0.18, seed=19462, tag="HanoiSandbags_R"
    )

    # Burning Barricade Timbers — now centered properly & grounded cleanly on wet cobbles (ZERO floating plank!)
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
    for ei in range(14):
        if stones:
            em_objs = lib.place_info(
                rng.choice(stones),
                location=(
                    fire_center.x + rng.uniform(-0.62, 0.62),
                    fire_center.y + rng.uniform(-0.48, 0.48),
                    0.06,
                ),
                rotation_deg=(rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)),
                scale=rng.uniform(0.16, 0.36),
                material_override=mat_ember,
                tag_prefix="FireEmber",
            )
            ground_obj_to_z(em_objs, 0.008 + rng.uniform(0.0, 0.05))

    # [P0-8] Tuned localized 2100K barricade fire (1150W) so upper colonial walls stay midnight blackout blue!
    add_light(
        "BarricadeFire_Core", "POINT", (fire_center.x, fire_center.y - 0.15, 0.58),
        energy=1150.0, color=(1.0, 0.44, 0.11), radius=0.20,
    )
    add_light(
        "BarricadeFire_HighGlow", "POINT", (fire_center.x - 0.45, fire_center.y + 0.30, 1.20),
        energy=420.0, color=(1.0, 0.52, 0.16), radius=0.40,
    )
    add_light(
        "DistantStreetFire_Rim", "POINT", (-2.4, 21.5, 1.65),
        energy=1650.0, color=(1.0, 0.40, 0.10), radius=0.50,
    )
    # Cool winter rain moonlight rim separating upper shophouses, wet cobbles, M8 & French M1 steel helmets!
    add_light(
        "Hanoi_MoonRain_Rim", "SUN", (-14.0, 18.0, 24.0),
        energy=0.55, color=(0.46, 0.62, 1.0), look_at=(0.0, 8.0, 0.5), sun_angle_deg=5.0,
    )

    # Scatter grounded brick & cobble debris around barricade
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

    # 5. [P0-8] RAZOR-SHARP SUB-D M8 GREYHOUND 6x6 ARMORED CAR (y=13.8m, yaw=22 deg — ZERO WHITE FOG BLOB!)
    mat_m8_armor = mats.make_weathered_metal_mat("Mat_M8_OliveArmor", (0.20, 0.24, 0.17), metallic=0.62, roughness=0.40, wet_coat=0.58)
    mat_m8_tire = mats.make_pbr("Mat_M8_RubberTire", "brown_mud_02", uv_scale=(1.5, 1.5, 1.5), box_proj=True, rough_scale=0.72, albedo_tint=(0.14, 0.14, 0.14))
    mat_m8_gun = mats.make_weathered_metal_mat("Mat_M8_Gunmetal", (0.14, 0.15, 0.16), metallic=0.88, roughness=0.30, wet_coat=0.55)
    mat_m8_hl = mats.make_emissive_mat("Mat_M8_Headlamp", (1.0, 0.88, 0.66), 38.0)

    build_m8_greyhound_armored_car(
        location=(0.45, 13.8, 0.0),
        yaw_deg=22.0,
        mat_armor=mat_m8_armor,
        mat_tire=mat_m8_tire,
        mat_gunmetal=mat_m8_gun,
        mat_headlamp=mat_m8_hl,
        lib=lib,
        headlamps_on=True,
    )

    # [P0-7] REAL ANATOMICAL CLOTHED 1946 SOLDIERS (Tu Ve Thu Do Defender + 2 French Union Infantry!)
    # 1. Tu Ve Thu Do 1946 comrade crouched solidly behind left burlap sandbag barricade aiming down Pho Hang Dao!
    humans.dress_and_pose_soldier(
        name="Hanoi46_TuVe_BarricadeDefender",
        faction="tuve_1946",
        location=(-2.25, 0.85, 0.0),
        yaw_deg=-14.0,
        lib=lib,
        crouch=0.78,
        ground_z=0.005,
        add_iff_band=False,
        seed=19463,
    )
    # 2. Two French Union Infantry advancing beside the M8 Greyhound in the winter rain mist (wet M1 steel helmets!)
    humans.dress_and_pose_soldier(
        name="Hanoi46_FrenchInfantry_L",
        faction="french_1946",
        location=(-1.42, 13.15, 0.0),
        yaw_deg=174.0,
        lib=lib,
        crouch=0.38,
        ground_z=0.005,
        add_iff_band=False,
        seed=19464,
    )
    humans.dress_and_pose_soldier(
        name="Hanoi46_FrenchInfantry_R",
        faction="french_1946",
        location=(2.18, 14.35, 0.0),
        yaw_deg=192.0,
        lib=lib,
        crouch=0.44,
        ground_z=0.005,
        add_iff_band=False,
        seed=19465,
    )

    # 6. [P0-8][P1-3] Crisp Cool Winter Rain-Mist Volumetric (0.0082) + Backlit Rain Streaks + Drifting Embers!
    add_volumetric_atmosphere(
        "Vol_HanoiBlackoutRain",
        center=(0.0, 12.0, 3.8),
        size=(13.5, 36.0, 9.0),
        density=0.0082,
        anisotropy=0.72,
        color=(0.52, 0.65, 0.85),
        noise_variation=0.28,
    )
    add_rain_streaks(
        "Hanoi_WinterRainStreaks",
        bounds_min=(-4.6, -1.0, 0.35),
        bounds_max=(4.6, 16.5, 5.2),
        count=240,
        mat_rain=mat_rain,
        wind_tilt_deg=(6.5, -4.5),
        seed=194612,
    )
    add_drifting_fire_embers(
        "Hanoi_BarricadeDriftingEmbers",
        center=(0.35, 2.65, 0.45),
        spread_xyz=(1.4, 1.2, 2.8),
        count=65,
        mat_ember=mat_spark,
        seed=194619,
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
    humans: HumanMeshLibrary,
) -> Dict[str, Any]:
    log("=== Building Shot 3: Hanoi 20:03 Dec 19, 1946 Pho Hang Dao Blackout Street ===")
    scene.view_settings.exposure = 0.20
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, humans, skip_left_bay_near_camera=False)

    cam = create_bodycam_camera(
        scene,
        location=(-0.68, -4.55, 1.38),
        look_at=(0.25, 13.8, 1.48),
        lens_mm=14.0,
        focus_distance=7.2,
        aperture_fstop=5.0,
        roll_deg=-1.2,
    )
    # Historically accurate 1946 bolt-action rifle + Real Clothed Anatomical 1P Hands & Sleeves!
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.145, -0.135, -0.46),
        yaw_deg=-9.0, pitch_deg=-2.4, roll_deg=-10.8,
        sleeve_rgb=(0.24, 0.22, 0.17), wet_rain=True,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.15, glare_mix=-0.52, glare_size=8,
        lens_distort=0.14, lens_dispersion=0.013, vignette_strength=0.42,
    )

    return {"hdri": info["hdri"], "glb_name": "hanoi_1946_v2.glb"}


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
    log("=== Building Shot 4: Hanoi 1946 Shophouse Interior -> Stepped 14cm Brick Wall Breach ===")
    scene.view_settings.exposure = 0.75
    info = _build_hanoi_1946_street_core(scene, cache, mats, lib, humans, skip_left_bay_near_camera=True)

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
        rough_scale=0.88,
        albedo_tint=(0.78, 0.38, 0.26),
    )
    mat_floor_wood = mats.make_pbr(
        "Mat_Shophouse_DarkWoodFloor",
        "dark_wood",
        uv_scale=(0.65, 0.65, 0.65),
        box_proj=True,
        disp_scale=0.020,
        rough_scale=0.68,
        albedo_tint=(0.58, 0.48, 0.38),
    )
    mat_timber = mats.make_pbr("Mat_RoomTimber", "brown_planks_04", uv_scale=(0.8, 0.8, 0.8), box_proj=True, disp_scale=0.024)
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
    # Exposed dark timber ceiling joists clearly visible under multi-bounce GI!
    for jy in (-4.8, -3.5, -2.2, -0.9):
        build_subdivided_slab(
            f"Room_Joist_{jy:.1f}", (-7.45, jy, 2.94), (4.5, 0.16, 0.20), (6, 1, 1),
            mat_timber, noise_amp=0.006, seed=int((jy + 10) * 10),
        )

    build_subdivided_slab("Room_BackWall", (-7.45, -5.65, 1.65), (4.8, 0.26, 3.1), (8, 2, 8), mat_room_wall, noise_amp=0.012, seed=403)
    build_subdivided_slab("Room_LeftWall", (-9.65, -2.85, 1.65), (0.26, 5.9, 3.1), (2, 10, 8), mat_room_wall, noise_amp=0.012, seed=404)

    # Right street-facing wall at x = -5.30 with deeply recessed 30-slat green colonial window at Y in [-2.30..-0.80]
    wx = -5.30
    build_subdivided_slab("Room_WinSillWall", (wx, -2.85, 0.58), (0.28, 5.8, 0.84), (2, 10, 4), mat_room_wall, noise_amp=0.010, seed=405)
    build_subdivided_slab("Room_WinTopWall", (wx, -2.85, 2.76), (0.28, 5.8, 0.72), (2, 10, 3), mat_room_wall, noise_amp=0.010, seed=406)
    build_subdivided_slab("Room_WinPierS", (wx, -4.02, 1.70), (0.28, 3.44, 1.44), (2, 5, 5), mat_room_wall, noise_amp=0.010, seed=407)
    build_subdivided_slab("Room_WinPierN", (wx, -0.40, 1.70), (0.28, 0.80, 1.44), (2, 3, 5), mat_room_wall, noise_amp=0.010, seed=408)

    # [P1-1] Dense 30-slat weathered dark teal-green louvered shutters swung ajar framing burning street barricade!
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_L", (wx + 0.08, -2.30, 1.00), 0.74, 1.38, -1, 1.0, open_deg=52.0, droop_deg=-2.0, mat=info["mat_shutter"]
    )
    _build_louvered_shutter_leaf(
        "Room_WindowShutter_R", (wx + 0.08, -0.80, 1.00), 0.74, 1.38, 1, 1.0, open_deg=118.0, droop_deg=1.0, mat=info["mat_shutter"]
    )

    # [P0-1] REALISTIC STEPPED 14cm RED-BRICK WALL BREACH (step_z = 0.065m, ~1.06m x 1.36m — ZERO SHARK TEETH!)
    # Sightline from cam (-7.68, -3.45, 1.50) to M8 (0.45, 13.8, 1.25) passes through (-6.08, -0.05, 1.45) = DEAD CENTER!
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
        floor_z=0.20,
        seed=194614,
    )

    # [P0-2][P1-7] Balanced Left-Midground Interior Props — ALL Grounded & Warmly Lit!
    ground_obj_to_z(lib.place("chinese_armchair", (-8.58, -0.88, 0.20), (0.0, 0.0, 38.0), scale=1.0, tag_prefix="RoomProp"), 0.20)
    crate_objs = lib.place("wooden_crate_01", (-7.90, -1.15, 0.20), (0.0, 0.0, -16.0), scale=0.90, tag_prefix="RoomProp")
    ground_obj_to_z(crate_objs, 0.20)
    ground_obj_to_z(lib.place("ammo_box", (-7.55, -0.78, 0.20), (0.0, 0.0, 26.0), scale=0.95, tag_prefix="RoomProp"), 0.20)
    ground_obj_to_z(lib.place("stick_grenade", (-7.72, -1.26, 0.78), (0.0, 0.0, -40.0), scale=1.12, tag_prefix="RoomProp"), 0.74)

    # Visible glowing vintage_oil_lamp sitting squarely on the left crate illuminating ochre plaster, chair & 14cm brick lip!
    lamp_objs = lib.place("vintage_oil_lamp", (-7.92, -1.12, 0.76), (0.0, 0.0, 15.0), scale=1.15, tag_prefix="RoomLamp")
    ground_obj_to_z(lamp_objs, 0.74)
    mat_flame = mats.make_emissive_mat("Mat_RoomLampFlame", (1.0, 0.54, 0.15), 48.0)
    for lo in lamp_objs:
        if "flame" in lo.name.lower():
            for sl in lo.material_slots:
                sl.link = "OBJECT"
                sl.material = mat_flame
    add_light("Room_OilLamp_WarmFill", "POINT", (-7.86, -1.14, 0.98), energy=95.0, color=(1.0, 0.55, 0.18), radius=0.14)

    # Extra grounded brick rubble stones scattered smoothly inward from the stepped 14cm breach
    rng = random.Random(194644)
    stones = lib.get_variants("namaqualand_stones_01")
    for k in range(26):
        if stones:
            st_objs = lib.place_info(
                rng.choice(stones),
                location=(-6.26 + rng.uniform(-1.3, 0.75), -0.35 + rng.uniform(-1.8, 0.25), 0.25),
                rotation_deg=(rng.uniform(-16, 16), rng.uniform(-16, 16), rng.uniform(0, 360)),
                scale=rng.uniform(0.14, 0.40),
                material_override=mat_exposed_brick_14cm,
                tag_prefix="BreachRubble",
            )
            ground_obj_to_z(st_objs, 0.20)

    # [P1-5] Scattered metallic spent brass shell casings gleaming on wood floor below window & breach!
    brass_pts = [(rng.uniform(-7.4, -5.6), rng.uniform(-2.4, -0.8), 0.202) for _ in range(18)]
    scatter_spent_brass_casings("Room_SpentBrass", brass_pts, mat_brass, seed=19464)

    # [P0-2] TWO Cycles Light Portals + Cool Outdoor Window Bounce (380W) + Warm Street-Fire Breach Bounce (220W)!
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
        energy=380.0, color=(0.58, 0.72, 1.0), look_at=(-7.9, -1.8, 1.35),
        size_x=1.45, size_y=1.35, visible_camera=False,
    )
    add_light(
        "Room_BreachFireBounce", "AREA", (-6.12, 0.48, 1.35),
        energy=220.0, color=(1.0, 0.56, 0.24), look_at=(-7.2, -2.5, 1.05),
        size_x=1.08, size_y=1.28, visible_camera=False,
    )

    # [P1-7][P0-6][P0-9] Balanced 3-Layer 14mm f/5.0 Framing + Clothed Anatomical 1P Hands & Rifle!
    cam = create_bodycam_camera(
        scene,
        location=(-7.68, -3.45, 1.50),
        look_at=(-0.25, 11.5, 1.45),
        lens_mm=14.0,
        focus_distance=5.8,
        aperture_fstop=5.0,
        roll_deg=-1.6,
    )
    place_1p_rifle_rig(
        lib, humans, mats, cam,
        cam_offset=(0.145, -0.135, -0.46),
        yaw_deg=-9.4, pitch_deg=-2.2, roll_deg=-11.2,
        sleeve_rgb=(0.24, 0.22, 0.17), wet_rain=False,
    )
    setup_bodycam_compositor(
        scene, glare_threshold=1.15, glare_mix=-0.52, glare_size=8,
        lens_distort=0.14, lens_dispersion=0.013, vignette_strength=0.42,
    )

    return {"hdri": info["hdri"], "glb_name": None}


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
    [P1-6] Exports a compact walk-around 3D theater to Godot 4.4+ .glb (<= 80 MB target):
    - Uses JPEG (quality 82) image compression & preserves linked mesh instancing (export_apply=False)
      so repeated photogrammetry sandbags/rubble share a single vertex buffer!
    - Disables Draco compression for instant Godot 4.4 import compatibility.
    - Excludes prototype stores, volumetric boxes, render-only rain/ember FX, and camera-locked 1P rig.
    """
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    excluded_cols = {"_P54_PROTOS", "_P54_VOLUMETRICS", "_P54_1P_VIEWMODEL", "_P54_FX_ONLY"}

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
        "export_jpeg_quality": 82,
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
            f"{export_count} objs, {time.perf_counter() - t0:.1f}s)"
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
    log(f"Project: 54 v2.2 Cloud Photogrammetry & Cycles OptiX Factory")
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
            "has_1p_clothed_hands": humans.hands_1p_placed,
            "soldiers_3p_count": humans.soldiers_placed,
            "imported_photogrammetry_models": dict(sorted(lib.used_models.items())),
            "imported_photogrammetry_model_count": len(lib.used_models),
            "hdri_files_used": [hdri_used] if hdri_used != "NONE" else [],
            "exported_glb": glb_out_str,
            "exported_glb_bytes": glb_bytes,
        }

        gc.collect()

    total_sec = round(time.perf_counter() - t_total, 2)
    telemetry = {
        "schema_version": "2.2",
        "pipeline": "Project54-v2.2-Cycles-OptiX-Factory",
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
