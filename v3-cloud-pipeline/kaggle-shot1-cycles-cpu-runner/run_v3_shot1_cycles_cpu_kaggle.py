#!/usr/bin/env python3
"""
Project: 54 — V3 Zero-Queue Kernel 2 (Cloud CPU): Shot 1 Cycles + 6-Crop + Lightmap + glTF
==========================================================================================
Owner: photoreal-tech-artist / project54-cloud-producer (MythForge Interactive)
Budget: $0.00 Out-of-Pocket (Zero Card Risk · 0% Local Laptop Load)
Target: Kaggle Cloud Linux CPU (4 vCPU / 30 GB RAM, enable_gpu=false, 6-sec startup!)
Kernel Slug: nhannt910/project-54-v3-shot1-cycles-cpu
Upstream Kernel Source: nhannt910/project-54-v3-foundry-cpu

Purpose:
  Executes rapid zero-queue Cloud CPU look-dev & Asset-Gate iterations by mounting the
  pre-built Hero Asset Bank from Kernel 1 (`/kaggle/input/project-54-v3-foundry-cpu/v3_assets`),
  cloning the latest GitHub commit of `NGrey9/mythforge-interactive`, running Blender 4.2.3 LTS
  in explicit `--cloud-cpu-mode` (Cycles CPU + OpenImageDenoise), and exporting:
    - `shot1_v3_cycles_1080p.png` (96 spp OIDN)
    - `shot1_v3_ads_closeup.png` (48 spp OIDN)
    - `shot1_v3_cycles_6crop_contact_sheet.png` + `shot1_v3_cycles_6crop_metrics.json`
    - `shot1_v3_telemetry.json`
    - `hill_a1_shot1_static_v3.glb` (<= 45 MB clean glTF 2.0 PBR parity)
    - `hill_a1_shot1_lightmap_4k.exr` (2048x2048 @ 24 spp Cycles UV2 directional bounce)
    - `prefabs/*.glb` (`3p_pavn_1954_v3.glb`, `1p_hands_arms_v3.glb`, `1p_mosin_m44_rigged_v3.glb`)
    - `project54_v3_phase3a_assets.zip` (<= 180 MB ready for Godot 4.4.1 Forward+ Vulkan!)

Usage:
  Local verification (0% GPU / 0% Blender / 0 downloads):
      python v3-cloud-pipeline/kaggle-shot1-cycles-cpu-runner/run_v3_shot1_cycles_cpu_kaggle.py --dry-run

  Kaggle Cloud CPU (script kernel, enable_gpu=false):
      python run_v3_shot1_cycles_cpu_kaggle.py
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import platform
import py_compile
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# =============================================================================
# 1. CONSTANTS & APPROVED $0.00 CLEAN-ROOM TOOLING
# =============================================================================
KERNEL_SLUG_EXPECTED = "nhannt910/project-54-v3-shot1-cycles-cpu"
UPSTREAM_FOUNDRY_SLUG = "nhannt910/project-54-v3-foundry-cpu"
REPO_URL_DEFAULT = "https://github.com/NGrey9/mythforge-interactive.git"

BLENDER_VERSION = "4.2.3"
BLENDER_ARCHIVE_NAME = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_MIRRORS: Tuple[str, ...] = (
    f"https://download.blender.org/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirror.clarkson.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
)

LIGHTWEIGHT_SHOT1_PIP_PACKAGES: Tuple[str, ...] = (
    "pillow",
    "opencv-python-headless",
    "scipy",
)

INLINE_FALLBACK_EXTRA_PIP: Tuple[str, ...] = (
    "trimesh",
)

REQUIRED_REPO_SCRIPTS: Tuple[str, ...] = (
    "v3-cloud-pipeline/v3_assemble_shot1_diorama.py",
    "v3-cloud-pipeline/v3_asset_foundry_t4x2.py",
    "qa/realism-eval/generate_6crop_contact_sheet.py",
    "art-pipeline/concept-references/concept_01_hill_a1_bunker_dawn.jpg",
)

MAX_PHASE3A_ZIP_MB = 180.0
TAIL_LIMIT = 4000


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def log(stage: str, msg: str) -> None:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
    print(f"[{ts} UTC] [{stage}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_mb(path: Path) -> float:
    return round(path.stat().st_size / (1024.0 * 1024.0), 3) if path.is_file() else 0.0


def disk_summary(paths: Sequence[Path]) -> Dict[str, Any]:
    info: Dict[str, Any] = {}
    for p in paths:
        probe = p
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        try:
            du = shutil.disk_usage(probe)
            info[str(p)] = {
                "total_gb": round(du.total / (1024.0**3), 2),
                "used_gb": round(du.used / (1024.0**3), 2),
                "free_gb": round(du.free / (1024.0**3), 2),
            }
        except OSError as exc:
            info[str(p)] = {"error": str(exc)}
    return info


def read_linux_ram_gb() -> float:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return 0.0
    try:
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                return round(kb / (1024.0 * 1024.0), 2)
    except Exception:
        pass
    return 0.0


def enforce_linux_cloud_runner_guard() -> None:
    if platform.system() != "Linux":
        raise RuntimeError(
            "cloud-cpu-mode is strictly restricted to Linux cloud runners — NEVER run Blender on local Windows laptop!"
        )


# =============================================================================
# 2. INCREMENTAL RUN REPORT
# =============================================================================
class Shot1CyclesCpuReport:
    """Writes incremental JSON report to /kaggle/working/shot1_cycles_cpu_run_report.json."""

    def __init__(self, work_dir: Path, dry_run: bool) -> None:
        self.work_dir = work_dir
        self.logs_dir = work_dir / "logs"
        self.report_path = work_dir / "shot1_cycles_cpu_run_report.json"
        self.data: Dict[str, Any] = {
            "schema_version": "3.2.0",
            "project": "Project: 54",
            "studio": "MythForge Interactive",
            "kernel_role": "v3_shot1_cycles_cpu",
            "kernel_slug": KERNEL_SLUG_EXPECTED,
            "upstream_foundry_slug": UPSTREAM_FOUNDRY_SLUG,
            "theater": "hill_a1_shot1_1954",
            "mode": "dry_run" if dry_run else "kaggle_cloud_cpu_zero_queue",
            "budget_usd": 0.0,
            "commercial_cleanroom": True,
            "started_utc": utc_now_iso(),
            "finished_utc": None,
            "overall_status": "RUNNING",
            "host_platform": platform.platform(),
            "python_version": platform.python_version(),
            "cloud_cpu_hardware": None,
            "git_commit_sha": None,
            "foundry_mount": None,
            "steps": {},
            "artifacts": {},
            "warnings": [],
            "errors": [],
        }
        self._flush()

    def _flush(self) -> None:
        try:
            self.work_dir.mkdir(parents=True, exist_ok=True)
            tmp_path = self.report_path.with_suffix(".json.tmp")
            tmp_path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(tmp_path, self.report_path)
        except OSError as exc:
            log("REPORT", f"WARN: Could not flush report {self.report_path}: {exc}")

    def record_step(self, step_id: str, payload: Dict[str, Any]) -> None:
        self.data["steps"][step_id] = payload
        if payload.get("status") == "FAIL":
            self.data["errors"].append({"step": step_id, "error": payload.get("error", "unknown error")})
        elif payload.get("status") == "WARN" and payload.get("warning"):
            self.data["warnings"].append({"step": step_id, "warning": payload["warning"]})
        self._flush()

    def register_artifact(self, key: str, path: Path) -> None:
        if path.is_file():
            self.data["artifacts"][key] = {
                "path": str(path),
                "size_mb": file_mb(path),
                "sha256": sha256_file(path),
            }
            self._flush()

    def finalize(self, overall_status: str) -> None:
        self.data["overall_status"] = overall_status
        self.data["finished_utc"] = utc_now_iso()
        self._flush()


def run_logged_cmd(
    step_id: str,
    cmd: Sequence[str],
    logs_dir: Path,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout_sec: Optional[int] = None,
) -> Tuple[int, str, Path]:
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{step_id}.log"
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)

    cmd_str = " ".join(str(c) for c in cmd)
    log(step_id, f"$ {cmd_str}")

    proc = subprocess.Popen(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    chunks: List[str] = []
    t_start = time.monotonic()
    with log_path.open("w", encoding="utf-8", errors="replace") as lf:
        lf.write(f"# CMD: {cmd_str}\n# CWD: {cwd}\n# START: {utc_now_iso()}\n\n")
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lf.write(line)
            chunks.append(line)
            if timeout_sec and (time.monotonic() - t_start) > timeout_sec:
                proc.kill()
                lf.write(f"\n[TIMEOUT] Exceeded {timeout_sec}s limit.\n")
                break
        rc = proc.wait(timeout=30)
        lf.write(f"\n# EXIT: {rc} | END: {utc_now_iso()}\n")

    return rc, "".join(chunks)[-TAIL_LIMIT:], log_path


# =============================================================================
# 3. MOUNTED KERNEL 1 FOUNDRY AUTO-DISCOVERY & ZERO-COPY MANIFEST PATH REMAPPER
# =============================================================================
def _looks_like_v3_assets_dir(d: Path) -> bool:
    if not d.is_dir():
        return False
    return (
        (d / "foundry_manifest_v3.json").is_file()
        or (d / "heroes").is_dir()
        or (d / "pbr_ambientcg").is_dir()
        or (d / "polyhaven").is_dir()
    )


def discover_mounted_v3_assets(explicit_dir: Optional[Path] = None) -> Optional[Path]:
    """
    Auto-discover Kernel 1 mounted output `/kaggle/input/project-54-v3-foundry-cpu/v3_assets`
    across all Kaggle mount path conventions.
    """
    if explicit_dir is not None and _looks_like_v3_assets_dir(explicit_dir):
        return explicit_dir.resolve()

    priority_candidates = [
        Path("/kaggle/input/project-54-v3-foundry-cpu/v3_assets"),
        Path("/kaggle/input/notebooks/nhannt910/project-54-v3-foundry-cpu/v3_assets"),
        Path("/kaggle/input/project-54-v3-foundry-cpu"),
        Path("/kaggle/input/notebooks/nhannt910/project-54-v3-foundry-cpu"),
        Path("/kaggle/input/project-54-v3-asset-foundry/v3_assets"),
        Path("/kaggle/input/notebooks/nhannt910/project-54-v3-asset-foundry/v3_assets"),
    ]
    for cand in priority_candidates:
        if _looks_like_v3_assets_dir(cand):
            return cand.resolve()

    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        for root, dirs, files in os.walk(kaggle_input):
            rp = Path(root)
            rel_depth = len(rp.relative_to(kaggle_input).parts)
            if rel_depth > 4:
                dirs[:] = []
                continue
            if rp.name == "v3_assets" and _looks_like_v3_assets_dir(rp):
                return rp.resolve()
            if "foundry_manifest_v3.json" in files:
                sub = rp / "v3_assets"
                if _looks_like_v3_assets_dir(sub):
                    return sub.resolve()
                if _looks_like_v3_assets_dir(rp):
                    return rp.resolve()
    return None


def _remap_single_path_str(val: str, mounted_root: Path, old_prefixes: Sequence[str]) -> Tuple[str, bool]:
    norm = val.replace("\\", "/")
    if "/" not in norm:
        return val, False
    if Path(val).exists():
        return val, False

    for pref in old_prefixes:
        if not pref:
            continue
        pref_clean = pref.replace("\\", "/").rstrip("/")
        if norm == pref_clean:
            return str(mounted_root), True
        if norm.startswith(pref_clean + "/"):
            rel = norm[len(pref_clean) + 1 :]
            cand = mounted_root / rel
            if cand.exists():
                return str(cand), True

    marker = "/v3_assets/"
    if marker in norm:
        rel = norm.split(marker, 1)[1]
        cand = mounted_root / rel
        if cand.exists():
            return str(cand), True

    return val, False


def remap_manifest_paths(
    manifest_data: Any,
    mounted_root: Path,
    extra_old_prefixes: Sequence[str] = (),
) -> Tuple[Any, Dict[str, int]]:
    old_prefixes: List[str] = ["/kaggle/working/v3_assets"]
    if isinstance(manifest_data, dict):
        rec_out = manifest_data.get("out_dir")
        if isinstance(rec_out, str) and rec_out.strip():
            old_prefixes.append(rec_out.strip())
    for ep in extra_old_prefixes:
        if ep and ep not in old_prefixes:
            old_prefixes.append(ep)

    stats = {"remapped": 0, "existing_untouched": 0}

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(v) for v in node]
        if isinstance(node, str) and ("/" in node or "\\" in node):
            new_val, changed = _remap_single_path_str(node, mounted_root, old_prefixes)
            if changed:
                stats["remapped"] += 1
            elif Path(node).exists():
                stats["existing_untouched"] += 1
            return new_val
        return node

    return _walk(manifest_data), stats


def stage_mounted_v3_assets(mounted_dir: Path, stage_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    """
    Create a zero-copy symlink staging directory in /tmp/p54_mounted_v3_assets pointing to
    read-only Kernel 1 mounted assets, with a freshly rewritten `foundry_manifest_v3.json`.
    """
    if stage_dir.exists():
        shutil.rmtree(stage_dir, ignore_errors=True)
    stage_dir.mkdir(parents=True, exist_ok=True)

    linked_entries: List[str] = []
    for item in sorted(mounted_dir.iterdir()):
        if item.name == "foundry_manifest_v3.json":
            continue
        dst = stage_dir / item.name
        try:
            os.symlink(item.resolve(), dst, target_is_directory=item.is_dir())
        except OSError:
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        linked_entries.append(item.name)

    parent_mount = mounted_dir.parent
    for aux_name in ("ASSET_PROVENANCE.json", "THIRD_PARTY_LICENSES.md"):
        if not (stage_dir / aux_name).exists():
            cand = parent_mount / aux_name
            if cand.is_file():
                shutil.copy2(cand, stage_dir / aux_name)
                linked_entries.append(f"parent:{aux_name}")

    manifest_src = mounted_dir / "foundry_manifest_v3.json"
    if not manifest_src.is_file() and (parent_mount / "foundry_manifest_v3.json").is_file():
        manifest_src = parent_mount / "foundry_manifest_v3.json"

    remap_stats: Dict[str, int] = {"remapped": 0, "existing_untouched": 0}
    manifest_present = False
    if manifest_src.is_file():
        manifest_present = True
        raw_manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
        rewritten, remap_stats = remap_manifest_paths(raw_manifest, mounted_dir)
        (stage_dir / "foundry_manifest_v3.json").write_text(
            json.dumps(rewritten, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    hero_glbs = sorted((stage_dir / "heroes").glob("*.glb")) if (stage_dir / "heroes").is_dir() else []
    sf_glbs = sorted((stage_dir / "sketchfab_heroes").glob("*.glb")) if (stage_dir / "sketchfab_heroes").is_dir() else []

    return stage_dir, {
        "mounted_source": str(mounted_dir),
        "staged_dir": str(stage_dir),
        "manifest_present": manifest_present,
        "manifest_remap_stats": remap_stats,
        "linked_entries": linked_entries,
        "hero_glb_count": len(hero_glbs),
        "objaverse_glb_count": len(sf_glbs),
        "hero_glbs": [p.name for p in hero_glbs],
    }


# =============================================================================
# 4. STEP 0 — CLOUD CPU CHECK, FRESH CLONE & MOUNTED FOUNDRY DISCOVERY
# =============================================================================
def step_0_clone_and_mount(
    args: argparse.Namespace,
    report: Shot1CyclesCpuReport,
) -> Tuple[Path, Optional[Path], Dict[str, Any]]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    enforce_linux_cloud_runner_guard()

    cpu_count = os.cpu_count() or 1
    ram_gb = read_linux_ram_gb()
    disks = disk_summary([Path("/"), Path("/tmp"), args.work_dir])
    hw = {
        "mode": "kaggle_cloud_cpu_zero_queue",
        "cpus": cpu_count,
        "ram_gb": ram_gb,
        "gpu_count": 0,
        "disks": disks,
    }
    report.data["cloud_cpu_hardware"] = hw
    log("STEP_0", f"Kaggle Cloud CPU Ready: {cpu_count} vCPU | {ram_gb:.1f} GB RAM | 0-Queue ($0.00)")

    repo_dir = args.repo_dir
    if repo_dir.exists():
        shutil.rmtree(repo_dir, ignore_errors=True)
    repo_dir.parent.mkdir(parents=True, exist_ok=True)

    clone_cmd = ["git", "clone", "--depth", "1"]
    if args.repo_branch:
        clone_cmd.extend(["--branch", args.repo_branch])
    clone_cmd.extend([args.repo_url, str(repo_dir)])

    rc, out_tail, log_path = run_logged_cmd("step_0_git_clone", clone_cmd, report.logs_dir, timeout_sec=180)
    if rc != 0:
        raise RuntimeError(f"git clone failed (exit={rc}): {out_tail[-600:]}")

    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_dir), text=True).strip()
    report.data["git_commit_sha"] = git_sha
    log("STEP_0", f"Cloned {args.repo_url} @ {git_sha[:12]} -> {repo_dir}")

    mounted_dir = discover_mounted_v3_assets(args.assets_dir)
    staged_assets_dir: Optional[Path] = None
    mount_info: Dict[str, Any]

    if mounted_dir is not None:
        staged_assets_dir, mount_info = stage_mounted_v3_assets(mounted_dir, Path("/tmp/p54_mounted_v3_assets"))
        mount_info["mode"] = "mounted_kernel1_cpu_input"
        log(
            "STEP_0",
            f"Mounted Kernel 1 Foundry assets: {mounted_dir} -> {staged_assets_dir} "
            f"({mount_info['hero_glb_count']} hero GLBs, {mount_info['objaverse_glb_count']} museum GLBs, "
            f"{mount_info['manifest_remap_stats']['remapped']} manifest paths remapped!)",
        )
        for fname, repo_rel in (
            ("ASSET_PROVENANCE.json", "art-pipeline/ASSET_PROVENANCE.json"),
            ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.md"),
            ("foundry_manifest_v3.json", ""),
        ):
            src_f = staged_assets_dir / fname
            if src_f.is_file():
                shutil.copy2(src_f, args.work_dir / fname)
                if repo_rel:
                    shutil.copy2(src_f, repo_dir / repo_rel)
    else:
        mount_info = {
            "mode": "inline_cloud_cpu_fallback_needed",
            "mounted_source": None,
            "reason": "No mounted /kaggle/input/project-54-v3-foundry-cpu/v3_assets found; will run Cloud CPU Foundry inline.",
        }
        log("STEP_0", f"WARN: {mount_info['reason']}")

    report.data["foundry_mount"] = mount_info
    report.record_step(
        "step_0_cloud_cpu_repo_mount",
        {
            "status": "PASS",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "cloud_cpu_hardware": hw,
            "repo_dir": str(repo_dir),
            "git_commit_sha": git_sha,
            "foundry_mount": mount_info,
            "log_file": str(log_path),
        },
    )
    return repo_dir, staged_assets_dir, mount_info


# =============================================================================
# 5. STEP 1 — PORTABLE BLENDER 4.2.3 LTS + LIGHTWEIGHT PYTHON DEPS
# =============================================================================
def ensure_blender_42_binary(blender_bin: Path) -> Path:
    if blender_bin.is_file():
        os.chmod(blender_bin, 0o755)
        return blender_bin
    which_b = shutil.which("blender")
    if which_b:
        return Path(which_b)

    blender_dir = blender_bin.parent
    archive_path = Path(f"/tmp/{BLENDER_ARCHIVE_NAME}")
    downloaded = False
    for mirror in BLENDER_MIRRORS:
        try:
            log("BLENDER", f"Downloading portable Blender {BLENDER_VERSION} LTS from {mirror}...")
            urllib.request.urlretrieve(mirror, str(archive_path))
            downloaded = True
            break
        except Exception as exc:
            log("BLENDER", f"Mirror failed ({mirror}): {exc}")
    if not downloaded:
        raise RuntimeError(f"Could not download Blender {BLENDER_VERSION} from any official mirror.")

    extract_tmp = Path("/tmp/blender42_shot1_cpu_extract")
    if extract_tmp.exists():
        shutil.rmtree(extract_tmp, ignore_errors=True)
    extract_tmp.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:xz") as tf:
        tf.extractall(path=extract_tmp)
    top_dirs = [d for d in extract_tmp.iterdir() if d.is_dir()]
    src_dir = top_dirs[0] if top_dirs else extract_tmp
    if blender_dir.exists():
        shutil.rmtree(blender_dir, ignore_errors=True)
    blender_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src_dir), str(blender_dir))
    archive_path.unlink(missing_ok=True)
    shutil.rmtree(extract_tmp, ignore_errors=True)
    os.chmod(blender_bin, 0o755)
    return blender_bin


def step_1_setup_cpu_runtime(
    args: argparse.Namespace,
    need_inline_foundry: bool,
    report: Shot1CyclesCpuReport,
) -> Path:
    t0 = time.perf_counter()
    started = utc_now_iso()

    pip_pkgs = list(LIGHTWEIGHT_SHOT1_PIP_PACKAGES)
    if need_inline_foundry:
        pip_pkgs.extend(INLINE_FALLBACK_EXTRA_PIP)

    rc_pip, out_pip, pip_log = run_logged_cmd(
        "step_1a_pip_deps",
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "-q", *pip_pkgs],
        report.logs_dir,
        timeout_sec=300,
    )
    if rc_pip != 0:
        raise RuntimeError(f"pip install failed (exit={rc_pip}): {out_pip[-800:]}")

    blender_bin = ensure_blender_42_binary(args.blender_bin)
    log("STEP_1", f"Portable Blender ready -> {blender_bin}")

    report.record_step(
        "step_1_setup_cpu_runtime",
        {
            "status": "PASS",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "pip_packages": pip_pkgs,
            "blender_bin": str(blender_bin),
            "log_file": str(pip_log),
        },
    )
    return blender_bin


def step_1b_inline_cpu_foundry_fallback(
    args: argparse.Namespace,
    repo_dir: Path,
    blender_bin: Path,
    report: Shot1CyclesCpuReport,
) -> Path:
    t0 = time.perf_counter()
    started = utc_now_iso()
    inline_assets = Path("/tmp/p54_inline_v3_assets")
    inline_assets.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(repo_dir / "v3-cloud-pipeline" / "v3_asset_foundry_t4x2.py"),
        "--cloud-cpu-mode",
        "--out-dir",
        str(inline_assets),
        "--cache-dir",
        str(args.cache_dir),
        "--repo-dir",
        str(repo_dir),
        "--blender-bin",
        str(blender_bin),
        "--update-repo-provenance",
    ]
    rc, tail, log_p = run_logged_cmd(
        "step_1b_inline_cpu_foundry", cmd, report.logs_dir, cwd=repo_dir, timeout_sec=7200
    )
    for fname in ("ASSET_PROVENANCE.json", "THIRD_PARTY_LICENSES.md", "foundry_manifest_v3.json"):
        src = inline_assets / fname
        if src.is_file():
            shutil.copy2(src, args.work_dir / fname)

    report.record_step(
        "step_1b_inline_cpu_foundry",
        {
            "status": "PASS" if rc == 0 else "FAIL",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "exit_code": rc,
            "inline_assets_dir": str(inline_assets),
            "stdout_tail": tail,
            "log_file": str(log_p),
        },
    )
    if rc != 0:
        raise RuntimeError(f"Inline Cloud CPU Foundry fallback failed (exit={rc}).")
    return inline_assets


# =============================================================================
# 6. STEP 2 — SHOT 1 DIORAMA ASSEMBLY + CYCLES CPU OIDN + 2K LIGHTMAP + GLB
# =============================================================================
def step_2_assemble_shot1_cpu(
    args: argparse.Namespace,
    repo_dir: Path,
    blender_bin: Path,
    assets_dir: Path,
    shot1_out: Path,
    report: Shot1CyclesCpuReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    shot1_out.mkdir(parents=True, exist_ok=True)

    diorama_script = repo_dir / "v3-cloud-pipeline" / "v3_assemble_shot1_diorama.py"
    cmd: List[str] = [
        str(blender_bin),
        "-b",
        "--factory-startup",
        "-P",
        str(diorama_script),
        "--",
        "--cloud-cpu-mode",
        "--assets-dir",
        str(assets_dir),
        "--out-dir",
        str(shot1_out),
        "--repo-dir",
        str(repo_dir),
        "--samples",
        str(args.samples),
        "--ads-samples",
        str(args.ads_samples),
        "--lightmap-samples",
        str(args.lightmap_samples),
        "--lightmap-res",
        str(args.lightmap_res),
    ]
    if args.allow_partial_heroes:
        cmd.append("--allow-partial-heroes")

    rc, out_tail, log_path = run_logged_cmd(
        "step_2_shot1_cycles_cpu", cmd, report.logs_dir, cwd=repo_dir, timeout_sec=7200
    )

    payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "samples": args.samples,
        "ads_samples": args.ads_samples,
        "lightmap_samples": args.lightmap_samples,
        "lightmap_res": args.lightmap_res,
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        payload["error"] = f"v3_assemble_shot1_diorama.py --cloud-cpu-mode exited with code {rc}"
    report.record_step("step_2_shot1_cycles_cpu", payload)
    return payload


# =============================================================================
# 7. STEP 3 — MIRROR ALL OUTPUTS TO /kaggle/working/ & PACKAGE <= 180 MB ZIP
# =============================================================================
def package_phase3a_zip(
    assets_dir: Path,
    shot1_out: Path,
    zip_path: Path,
    max_mb: float,
) -> Dict[str, Any]:
    candidates: List[Tuple[str, Path, bool]] = []

    static_glb = shot1_out / "hill_a1_shot1_static_v3.glb"
    if static_glb.is_file():
        candidates.append(("hill_a1_shot1_static_v3.glb", static_glb, True))

    prefabs_dir = shot1_out / "prefabs"
    if prefabs_dir.is_dir():
        for glb in sorted(prefabs_dir.glob("*.glb")):
            candidates.append((f"prefabs/{glb.name}", glb, True))

    for fname in ("ASSET_PROVENANCE.json", "THIRD_PARTY_LICENSES.md", "foundry_manifest_v3.json"):
        p = assets_dir / fname
        if p.is_file():
            candidates.append((fname, p, True))

    for fname in ("shot1_v3_telemetry.json", "shot1_v3_cycles_6crop_metrics.json"):
        p = shot1_out / fname
        if p.is_file():
            candidates.append((fname, p, True))

    lm_exr = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
    if lm_exr.is_file():
        candidates.append(("hill_a1_shot1_lightmap_4k.exr", lm_exr, False))

    seen_hdris: set[str] = set()
    for hr in (assets_dir / "polyhaven" / "hdris", assets_dir / "hdris", shot1_out / "hdris"):
        if not hr.is_dir():
            continue
        for exr in sorted(list(hr.rglob("*.exr")) + list(hr.rglob("*.hdr"))):
            if "lightmap" in exr.name.lower() or exr.name in seen_hdris:
                continue
            candidates.append((f"hdris/{exr.name}", exr, False))
            seen_hdris.add(exr.name)

    max_bytes = int(max_mb * 1024 * 1024)
    included: List[Dict[str, Any]] = []
    skipped_for_budget: List[str] = []

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arcname, src, required in candidates:
            cur_size = zip_path.stat().st_size if zip_path.is_file() else 0
            est_add = int(src.stat().st_size * (0.95 if src.suffix.lower() in (".png", ".glb") else 0.72))
            if not required and (cur_size + est_add) > max_bytes:
                skipped_for_budget.append(f"{arcname} ({file_mb(src):.1f} MB)")
                continue
            zf.write(src, arcname=arcname)
            included.append({"arcname": arcname, "src_mb": file_mb(src)})

    final_mb = file_mb(zip_path)
    log("PACKAGE", f"Wrote {zip_path} ({final_mb:.2f} MB / {max_mb:.1f} MB cap, {len(included)} files)")
    return {
        "zip_path": str(zip_path),
        "zip_mb": final_mb,
        "max_mb": max_mb,
        "within_budget": final_mb <= max_mb,
        "included_count": len(included),
        "included_files": included,
        "skipped_for_budget": skipped_for_budget,
    }


def step_3_mirror_and_package(
    args: argparse.Namespace,
    assets_dir: Path,
    shot1_out: Path,
    report: Shot1CyclesCpuReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    work_dir = args.work_dir

    mirrored: List[Dict[str, Any]] = []
    mirror_names = (
        "shot1_v3_cycles_1080p.png",
        "shot1_v3_ads_closeup.png",
        "shot1_v3_cycles_6crop_contact_sheet.png",
        "shot1_v3_cycles_6crop_metrics.json",
        "shot1_v3_telemetry.json",
        "hill_a1_shot1_static_v3.glb",
        "hill_a1_shot1_lightmap_4k.exr",
    )
    for fname in mirror_names:
        src = shot1_out / fname
        if src.is_file():
            dst = work_dir / fname
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            mirrored.append({"name": fname, "size_mb": file_mb(dst)})
            report.register_artifact(Path(fname).stem, dst)
            log("STEP_3", f"Mirrored root output -> {dst.name} ({file_mb(dst):.2f} MB)")

    # Mirror prefabs/*.glb cleanly into /kaggle/working/prefabs/
    src_prefabs = shot1_out / "prefabs"
    dst_prefabs = work_dir / "prefabs"
    mirrored_prefabs: List[Dict[str, Any]] = []
    if src_prefabs.is_dir():
        dst_prefabs.mkdir(parents=True, exist_ok=True)
        for glb in sorted(src_prefabs.glob("*.glb")):
            dst = dst_prefabs / glb.name
            if glb.resolve() != dst.resolve():
                shutil.copy2(glb, dst)
            mirrored_prefabs.append({"name": f"prefabs/{glb.name}", "size_mb": file_mb(dst)})
            report.register_artifact(f"prefab_{glb.stem}", dst)
            log("STEP_3", f"Mirrored prefab -> prefabs/{glb.name} ({file_mb(dst):.2f} MB)")

    zip_path = work_dir / "project54_v3_phase3a_assets.zip"
    pkg_info = package_phase3a_zip(
        assets_dir=assets_dir,
        shot1_out=shot1_out,
        zip_path=zip_path,
        max_mb=args.max_zip_mb,
    )
    report.register_artifact("project54_v3_phase3a_assets_zip", zip_path)

    payload: Dict[str, Any] = {
        "status": "PASS" if pkg_info["within_budget"] else "WARN",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mirrored_root_files": mirrored,
        "mirrored_prefabs": mirrored_prefabs,
        "package_zip": pkg_info,
    }
    if not pkg_info["within_budget"]:
        payload["warning"] = f"Packaged zip {pkg_info['zip_mb']} MB exceeds {args.max_zip_mb} MB ceiling."
    report.record_step("step_3_mirror_and_package", payload)
    return payload


# =============================================================================
# 8. STEP 4 — PURGE /tmp CACHES
# =============================================================================
def purge_tmp_caches(args: argparse.Namespace, report: Shot1CyclesCpuReport) -> None:
    targets = [
        Path("/tmp/p54_mounted_v3_assets"),
        Path("/tmp/p54_inline_v3_assets"),
        args.cache_dir,
        args.blender_bin.parent,
        Path("/tmp/blender42_shot1_cpu_extract"),
        Path(f"/tmp/{BLENDER_ARCHIVE_NAME}"),
        args.repo_dir,
    ]
    removed: List[str] = []
    for t in targets:
        if not t.exists():
            continue
        if not t.as_posix().startswith("/tmp/"):
            continue
        try:
            if t.is_dir():
                shutil.rmtree(t, ignore_errors=True)
            else:
                t.unlink(missing_ok=True)
            removed.append(str(t))
        except OSError:
            pass

    gen_tex = args.work_dir / "v3_shot1_out" / "_generated_textures"
    if gen_tex.is_dir():
        shutil.rmtree(gen_tex, ignore_errors=True)
        removed.append(str(gen_tex))

    root_files = [
        {"name": p.name, "size_mb": file_mb(p)}
        for p in sorted(args.work_dir.iterdir())
        if p.is_file()
    ]
    report.record_step(
        "step_4_purge_tmp_caches",
        {
            "status": "PASS",
            "ended_utc": utc_now_iso(),
            "removed_paths": removed,
            "root_inspection_files": root_files,
            "disk_after_cleanup": disk_summary([Path("/"), Path("/tmp"), args.work_dir]),
        },
    )
    log("CLEANUP", f"Purged {len(removed)} /tmp cache path(s). Root files ready: {len(root_files)}")


# =============================================================================
# 9. LOCAL --dry-run VALIDATOR (0% GPU · 0% BLENDER · TESTS MOUNT REMAPPER)
# =============================================================================
def _self_test_mount_remapper() -> Dict[str, Any]:
    tmp_root = Path(tempfile.mkdtemp(prefix="p54_shot1_cpu_remap_test_"))
    try:
        fake_mount = tmp_root / "mounted_foundry_cpu" / "v3_assets"
        pbr_tex = fake_mount / "pbr_ambientcg" / "Concrete034" / "Concrete034_4K_Color.jpg"
        hero_glb = fake_mount / "heroes" / "1p_mosin_m44_rigged_v3.glb"
        sf_glb = fake_mount / "sketchfab_heroes" / "tree_stump_scan_clean.glb"
        for f in (pbr_tex, hero_glb, sf_glb):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"TEST")

        mock_manifest = {
            "out_dir": "/kaggle/working/v3_assets",
            "stage1_cc0": {
                "ambientcg": {
                    "Concrete034": {
                        "maps": {"color": "/kaggle/working/v3_assets/pbr_ambientcg/Concrete034/Concrete034_4K_Color.jpg"}
                    }
                }
            },
            "stage2_objaverse": {
                "models": {
                    "tree_stump_scan": {"file_path": "/kaggle/working/v3_assets/sketchfab_heroes/tree_stump_scan_clean.glb"}
                }
            },
            "stage4_rigs": {
                "mosin_m44": {"file_path": "/kaggle/working/v3_assets/heroes/1p_mosin_m44_rigged_v3.glb"}
            },
        }
        (fake_mount / "foundry_manifest_v3.json").write_text(json.dumps(mock_manifest), encoding="utf-8")

        stage_out = tmp_root / "staged"
        _, info = stage_mounted_v3_assets(fake_mount, stage_out)
        remapped_doc = json.loads((stage_out / "foundry_manifest_v3.json").read_text(encoding="utf-8"))
        remapped_tex = Path(remapped_doc["stage1_cc0"]["ambientcg"]["Concrete034"]["maps"]["color"])
        remapped_sf = Path(remapped_doc["stage2_objaverse"]["models"]["tree_stump_scan"]["file_path"])
        remapped_glb = Path(remapped_doc["stage4_rigs"]["mosin_m44"]["file_path"])
        ok = (
            remapped_tex.is_file()
            and remapped_sf.is_file()
            and remapped_glb.is_file()
            and info["manifest_remap_stats"]["remapped"] >= 3
            and info["hero_glb_count"] == 1
            and info["objaverse_glb_count"] == 1
        )
        return {
            "ok": ok,
            "remapped_count": info["manifest_remap_stats"]["remapped"],
            "remapped_tex_exists": remapped_tex.is_file(),
            "remapped_sf_exists": remapped_sf.is_file(),
            "remapped_glb_exists": remapped_glb.is_file(),
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()

    repo_root = args.repo_dir
    if not (repo_root / "v3-cloud-pipeline").is_dir():
        repo_root = Path(__file__).resolve().parents[2]

    work_dir = args.work_dir
    if work_dir.as_posix() == "/kaggle/working" and platform.system().lower() != "linux":
        work_dir = Path(tempfile.mkdtemp(prefix="p54_shot1_cycles_cpu_dryrun_"))
    report = Shot1CyclesCpuReport(work_dir=work_dir, dry_run=True)

    missing_files: List[str] = []
    compiled_ok: List[str] = []
    compile_errors: List[str] = []

    for rel in REQUIRED_REPO_SCRIPTS:
        p = repo_root / rel
        if not p.is_file():
            missing_files.append(rel)
            continue
        if p.suffix == ".py":
            try:
                py_compile.compile(str(p), doraise=True)
                compiled_ok.append(rel)
            except py_compile.PyCompileError as exc:
                compile_errors.append(f"{rel}: {exc}")

    try:
        py_compile.compile(str(Path(__file__).resolve()), doraise=True)
        compiled_ok.append(Path(__file__).name)
    except py_compile.PyCompileError as exc:
        compile_errors.append(f"{Path(__file__).name}: {exc}")

    sub_dryruns: Dict[str, Any] = {}
    diorama_sp = repo_root / "v3-cloud-pipeline" / "v3_assemble_shot1_diorama.py"
    if diorama_sp.is_file():
        r = subprocess.run(
            [sys.executable, str(diorama_sp), "--dry-run"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        sub_dryruns["diorama_dryrun"] = {
            "exit_code": r.returncode,
            "ok": r.returncode == 0,
            "tail": (r.stdout or r.stderr or "")[-300:].strip(),
        }

    remap_test = _self_test_mount_remapper()

    meta_path = Path(__file__).resolve().parent / "kernel-metadata.json"
    meta_ok = False
    meta_data: Dict[str, Any] = {}
    if meta_path.is_file():
        meta_data = json.loads(meta_path.read_text(encoding="utf-8"))
        ksources = meta_data.get("kernel_sources", [])
        meta_ok = (
            meta_data.get("id") == KERNEL_SLUG_EXPECTED
            and meta_data.get("code_file") == "run_v3_shot1_cycles_cpu_kaggle.py"
            and meta_data.get("language") == "python"
            and meta_data.get("kernel_type") == "script"
            and meta_data.get("is_private") is True
            and meta_data.get("enable_gpu") is False
            and meta_data.get("enable_internet") is True
            and isinstance(ksources, list)
            and UPSTREAM_FOUNDRY_SLUG in ksources
        )

    all_ok = (
        not missing_files
        and not compile_errors
        and meta_ok
        and remap_test["ok"]
        and all(v["ok"] for v in sub_dryruns.values())
    )

    plan = {
        "mode": "dry_run",
        "kernel_role": "v3_shot1_cycles_cpu",
        "budget_usd": 0.0,
        "commercial_cleanroom": True,
        "zero_queue_cloud_cpu": True,
        "enable_gpu": meta_data.get("enable_gpu"),
        "repo_root": str(repo_root),
        "kernel_metadata_valid": meta_ok,
        "kernel_slug": meta_data.get("id", ""),
        "kernel_sources": meta_data.get("kernel_sources", []),
        "required_scripts_missing": missing_files,
        "scripts_py_compiled": len(compiled_ok),
        "compile_errors": compile_errors,
        "downstream_dryruns": sub_dryruns,
        "mount_remapper_self_test": remap_test,
        "render_profile": {
            "samples": args.samples,
            "ads_samples": args.ads_samples,
            "lightmap_samples": args.lightmap_samples,
            "lightmap_res": args.lightmap_res,
            "max_zip_mb": args.max_zip_mb,
        },
        "execution_steps": [
            "step_0: Enforce Linux Cloud CPU guard + git clone -> /tmp/p54_repo + mount/remap /kaggle/input/project-54-v3-foundry-cpu/v3_assets",
            "step_1: Lightweight pip deps + portable Blender 4.2.3 LTS -> /tmp/blender42/blender",
            f"step_2: v3_assemble_shot1_diorama.py --cloud-cpu-mode --samples {args.samples} --ads-samples {args.ads_samples} --lightmap-samples {args.lightmap_samples} --lightmap-res {args.lightmap_res}",
            f"step_3: Mirror 1080p/ADS/6-crop/telemetry/static GLB/lightmap/prefabs to /kaggle/working/ + package project54_v3_phase3a_assets.zip <= {args.max_zip_mb:.0f} MB",
            "step_4: Purge all /tmp caches cleanly",
        ],
        "report_path": str(report.report_path),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "verdict": "PASS" if all_ok else "FAIL",
    }
    report.record_step("dry_run_validation", {"status": plan["verdict"], **plan})
    report.finalize("DRY_RUN_PASS" if all_ok else "DRY_RUN_FAIL")

    print(json.dumps(plan, indent=2, ensure_ascii=False))
    log("DRY-RUN", f"VERDICT: {plan['verdict']} ({plan['elapsed_sec']}s)")
    return 0 if all_ok else 1


# =============================================================================
# 10. CLI & MAIN ORCHESTRATOR
# =============================================================================
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 — V3 Zero-Queue Cloud CPU Kernel 2: Shot 1 Cycles + 6-Crop + Lightmap ($0.00)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Local syntax, metadata & mount-remap check (0% GPU)")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    parser.add_argument("--repo-branch", default="")
    parser.add_argument("--repo-dir", type=Path, default=Path("/tmp/p54_repo"))
    parser.add_argument("--assets-dir", type=Path, default=None, help="Optional explicit mounted v3_assets directory")
    parser.add_argument("--work-dir", type=Path, default=Path("/kaggle/working"))
    parser.add_argument("--cache-dir", type=Path, default=Path("/tmp/p54_v3_cache"))
    parser.add_argument("--blender-bin", type=Path, default=Path("/tmp/blender42/blender"))
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--ads-samples", type=int, default=48)
    parser.add_argument("--lightmap-samples", type=int, default=24)
    parser.add_argument("--lightmap-res", type=int, default=2048)
    parser.add_argument("--max-zip-mb", type=float, default=MAX_PHASE3A_ZIP_MB)
    parser.add_argument("--allow-partial-heroes", action="store_true")
    parser.add_argument("--keep-tmp", action="store_true", help="Keep /tmp caches after run (debug only)")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.dry_run:
        return run_dry_run(args)

    enforce_linux_cloud_runner_guard()

    work_dir = args.work_dir
    shot1_out = work_dir / "v3_shot1_out"
    report = Shot1CyclesCpuReport(work_dir=work_dir, dry_run=False)
    had_fatal_error = False

    try:
        repo_dir, staged_assets_dir, _ = step_0_clone_and_mount(args, report)
        need_inline_foundry = staged_assets_dir is None
        blender_bin = step_1_setup_cpu_runtime(args, need_inline_foundry, report)

        if staged_assets_dir is None:
            staged_assets_dir = step_1b_inline_cpu_foundry_fallback(args, repo_dir, blender_bin, report)

        try:
            s2 = step_2_assemble_shot1_cpu(args, repo_dir, blender_bin, staged_assets_dir, shot1_out, report)
            if s2["status"] == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_2", f"ERROR: {exc}")
            report.record_step("step_2_shot1_cycles_cpu", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        try:
            step_3_mirror_and_package(args, staged_assets_dir, shot1_out, report)
        except Exception as exc:
            had_fatal_error = True
            log("STEP_3", f"ERROR: {exc}")
            report.record_step("step_3_mirror_and_package", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

    except SystemExit:
        raise
    except Exception as exc:
        had_fatal_error = True
        log("FATAL", f"Unhandled Cloud CPU Shot 1 exception: {exc}")
        report.record_step("unhandled_exception", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})
    finally:
        if not args.keep_tmp:
            try:
                purge_tmp_caches(args, report)
            except Exception as exc:
                log("CLEANUP", f"WARN: /tmp purge error: {exc}")
        final_status = "COMPLETED_WITH_ERRORS" if had_fatal_error else "COMPLETED_CLEAN"
        report.finalize(final_status)
        log("DONE", f"Cloud CPU Kernel 2 Shot 1 Runner finished ({final_status}) -> {report.report_path}")

    return 1 if had_fatal_error else 0


if __name__ == "__main__":
    sys.exit(main())
