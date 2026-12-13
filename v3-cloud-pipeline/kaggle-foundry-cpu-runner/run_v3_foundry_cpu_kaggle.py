#!/usr/bin/env python3
"""
Project: 54 — V3 Zero-Queue Kernel 1 (Cloud CPU): Clean-Room Asset Foundry
==========================================================================
Owner: photoreal-tech-artist / project54-cloud-producer (MythForge Interactive)
Budget: $0.00 Out-of-Pocket (Zero Card Risk · 0% Local Laptop Load)
Target: Kaggle Cloud Linux CPU (4 vCPU / 30 GB RAM, enable_gpu=false, 6-sec startup!)
Kernel Slug: nhannt910/project-54-v3-foundry-cpu

Purpose:
  Bypasses Kaggle GPU batch queue congestion completely by building the 100%
  Zero-Procedural-Hero Phase 3A Asset Bank on Kaggle Cloud CPU (4 vCPU / 30 GB RAM):
    - 12/12 Live Zero-Auth allenai/objaverse museum .glb scans (CC0 1.0 / CC-BY 4.0)
    - 19 Poly Haven & ambientCG 4K CC0 PBR / HDRI / photogrammetry scans
    - MPFB2 CC0 3P PAVN 1954 Soldier (with olive pith_helmet_museum on HelmetSocket)
      & 1P Hero Hands/Sleeves via Cloud CPU Cycles + OpenImageDenoise
    - Rigged 1p_mosin_m44_rigged_v3.glb (3 bones + 8 sockets) & cloth-sim 1954 flag
    - Schema-verified ASSET_PROVENANCE.json & THIRD_PARTY_LICENSES.md (0 missing Phase-3A IDs)

Execution Graph:
  Step 0 : Enforce Linux-only Cloud CPU guard + log vCPU/RAM/disk + shallow clone
           NGrey9/mythforge-interactive -> /tmp/p54_repo.
  Step 1 : Install lightweight clean-room Python deps ONLY (pillow, opencv-python-headless,
           trimesh, scipy — ZERO torch/diffusers needed!).
  Step 2 : Run `v3-cloud-pipeline/v3_asset_foundry_t4x2.py --cloud-cpu-mode --out-dir
           /kaggle/working/v3_assets --cache-dir /tmp/p54_v3_cache --repo-dir /tmp/p54_repo
           --update-repo-provenance`.
  Step 3 : Mirror `3p_pavn_1954_v3_turntable.png`, `1p_hands_arms_v3_turntable.png`,
           `foundry_manifest_v3.json`, `ASSET_PROVENANCE.json`, and `THIRD_PARTY_LICENSES.md`
           directly to `/kaggle/working/`, and compact `/kaggle/working/v3_assets` <= 2.0 GB.
  Step 4 : Purge `/tmp` caches cleanly.

Usage:
  Local verification (0% GPU / 0% Blender / 0 downloads):
      python v3-cloud-pipeline/kaggle-foundry-cpu-runner/run_v3_foundry_cpu_kaggle.py --dry-run

  Kaggle Cloud CPU (script kernel, enable_gpu=false):
      python run_v3_foundry_cpu_kaggle.py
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
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# =============================================================================
# 1. CONSTANTS & ZERO-QUEUE LIGHTWEIGHT CLEAN-ROOM DEPENDENCIES
# =============================================================================
KERNEL_SLUG_EXPECTED = "nhannt910/project-54-v3-foundry-cpu"
REPO_URL_DEFAULT = "https://github.com/NGrey9/mythforge-interactive.git"

LIGHTWEIGHT_CPU_PIP_PACKAGES: Tuple[str, ...] = (
    "pillow",
    "opencv-python-headless",
    "trimesh",
    "scipy",
)

REQUIRED_REPO_SCRIPTS: Tuple[str, ...] = (
    "v3-cloud-pipeline/v3_asset_foundry_t4x2.py",
    "v3-cloud-pipeline/v3_mpfb2_character_rig_factory.py",
)

MAX_V3_ASSETS_GB = 2.0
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


def dir_bytes(root: Path) -> int:
    if not root.exists():
        return 0
    total = 0
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            fp = Path(dirpath) / fn
            try:
                if not fp.is_symlink():
                    total += fp.stat().st_size
            except OSError:
                pass
    return total


def dir_gb(root: Path) -> float:
    return round(dir_bytes(root) / (1024.0**3), 3)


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


def resolve_optional_sketchfab_token() -> Tuple[Optional[str], str]:
    env_tok = os.environ.get("SKETCHFAB_API_TOKEN", "").strip()
    if env_tok:
        return env_tok, "env"
    try:
        from kaggle_secrets import UserSecretsClient  # type: ignore

        sec_val = UserSecretsClient().get_secret("SKETCHFAB_API_TOKEN")
        if sec_val and str(sec_val).strip():
            return str(sec_val).strip(), "kaggle_secrets"
    except Exception:
        pass
    return None, "absent_zero_auth_mode"


# =============================================================================
# 2. INCREMENTAL RUN REPORT
# =============================================================================
class FoundryCpuRunReport:
    """Atomic incremental JSON report written to /kaggle/working/foundry_cpu_run_report.json."""

    def __init__(self, work_dir: Path, dry_run: bool) -> None:
        self.work_dir = work_dir
        self.logs_dir = work_dir / "logs"
        self.report_path = work_dir / "foundry_cpu_run_report.json"
        self.data: Dict[str, Any] = {
            "schema_version": "3.2.0",
            "project": "Project: 54",
            "studio": "MythForge Interactive",
            "kernel_role": "v3_asset_foundry_cpu",
            "kernel_slug": KERNEL_SLUG_EXPECTED,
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
# 3. STEP 0 — CLOUD CPU ENVIRONMENT CHECK & FRESH GIT CLONE
# =============================================================================
def step_0_verify_cloud_cpu_and_clone(
    args: argparse.Namespace,
    report: FoundryCpuRunReport,
) -> Path:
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
    log("STEP_0", f"Disk Free: {json.dumps(disks)}")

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

    report.record_step(
        "step_0_cloud_cpu_and_repo",
        {
            "status": "PASS",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "cloud_cpu_hardware": hw,
            "repo_dir": str(repo_dir),
            "git_commit_sha": git_sha,
            "log_file": str(log_path),
        },
    )
    return repo_dir


# =============================================================================
# 4. STEP 1 — LIGHTWEIGHT CLEAN-ROOM PYTHON DEPS (ZERO TORCH/DIFFUSERS!)
# =============================================================================
def step_1_install_lightweight_deps(args: argparse.Namespace, report: FoundryCpuRunReport) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()

    pip_cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "-q", *LIGHTWEIGHT_CPU_PIP_PACKAGES]
    rc_pip, out_pip, pip_log = run_logged_cmd("step_1_pip_deps", pip_cmd, report.logs_dir, timeout_sec=300)
    if rc_pip != 0:
        raise RuntimeError(f"pip install failed (exit={rc_pip}): {out_pip[-800:]}")

    info = {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pip_packages": list(LIGHTWEIGHT_CPU_PIP_PACKAGES),
        "log_file": str(pip_log),
    }
    report.record_step("step_1_lightweight_deps", info)
    return info


# =============================================================================
# 5. STEP 2 — V3 ASSET FOUNDRY (--cloud-cpu-mode)
# =============================================================================
def step_2_run_foundry_cloud_cpu(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    report: FoundryCpuRunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assets_dir.mkdir(parents=True, exist_ok=True)
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    token, tok_source = resolve_optional_sketchfab_token()
    sub_env: Dict[str, str] = {}
    if token:
        sub_env["SKETCHFAB_API_TOKEN"] = token
        log("STEP_2", f"Optional SKETCHFAB_API_TOKEN loaded from {tok_source} (redacted).")
    else:
        log("STEP_2", "Zero-Auth mode active: 12/12 allenai/objaverse museum GLBs + 19 CC0 PBR/scans + MPFB2 CC0.")

    sf_local_dir: Optional[Path] = None
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        for cand in sorted(kaggle_input.iterdir()):
            if cand.is_dir() and any(k in cand.name.lower() for k in ("sketchfab", "mosin", "objaverse")):
                sf_local_dir = cand
                break

    foundry_script = repo_dir / "v3-cloud-pipeline" / "v3_asset_foundry_t4x2.py"
    cmd: List[str] = [
        sys.executable,
        str(foundry_script),
        "--cloud-cpu-mode",
        "--out-dir",
        str(assets_dir),
        "--cache-dir",
        str(args.cache_dir),
        "--repo-dir",
        str(repo_dir),
        "--update-repo-provenance",
    ]
    if sf_local_dir is not None:
        cmd.extend(["--sketchfab-local-dir", str(sf_local_dir)])

    rc, out_tail, log_path = run_logged_cmd(
        "step_2_foundry_cloud_cpu", cmd, report.logs_dir, cwd=repo_dir, env=sub_env, timeout_sec=7200
    )

    manifest_p = assets_dir / "foundry_manifest_v3.json"
    prov_p = assets_dir / "ASSET_PROVENANCE.json"
    lic_p = assets_dir / "THIRD_PARTY_LICENSES.md"
    hero_glbs = sorted((assets_dir / "heroes").glob("*.glb")) if (assets_dir / "heroes").is_dir() else []

    payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "cloud_cpu_mode": True,
        "token_mode": tok_source,
        "local_input_dir": str(sf_local_dir) if sf_local_dir else None,
        "manifest_exists": manifest_p.is_file(),
        "provenance_exists": prov_p.is_file(),
        "licenses_exists": lic_p.is_file(),
        "hero_glb_count": len(hero_glbs),
        "hero_glb_files": [{"name": p.name, "size_mb": file_mb(p)} for p in hero_glbs],
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        payload["error"] = f"v3_asset_foundry_t4x2.py --cloud-cpu-mode exited with code {rc}"
    report.record_step("step_2_foundry_cloud_cpu", payload)
    return payload


# =============================================================================
# 6. STEP 3 — MIRROR ROOT ARTIFACTS & COMPACT v3_assets <= 2.0 GB
# =============================================================================
def _collect_manifest_referenced_paths(manifest_path: Path) -> Set[Path]:
    refs: Set[Path] = set()
    if not manifest_path.is_file():
        return refs
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return refs

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for v in obj:
                _walk(v)
        elif isinstance(obj, str) and ("/" in obj or "\\" in obj):
            p = Path(obj)
            if p.is_file():
                refs.add(p.resolve())

    _walk(data)
    return refs


def step_3_mirror_and_compact(
    args: argparse.Namespace,
    assets_dir: Path,
    report: FoundryCpuRunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    work_dir = args.work_dir

    mirrored: List[Dict[str, Any]] = []
    mirrored_names: Set[str] = set()

    priority_root_files: List[Tuple[str, List[Path]]] = [
        (
            "3p_pavn_1954_v3_turntable.png",
            [assets_dir / "heroes" / "3p_pavn_1954_v3_turntable.png", assets_dir / "3p_pavn_1954_v3_turntable.png"],
        ),
        (
            "1p_hands_arms_v3_turntable.png",
            [assets_dir / "heroes" / "1p_hands_arms_v3_turntable.png", assets_dir / "1p_hands_arms_v3_turntable.png"],
        ),
        ("foundry_manifest_v3.json", [assets_dir / "foundry_manifest_v3.json"]),
        ("ASSET_PROVENANCE.json", [assets_dir / "ASSET_PROVENANCE.json"]),
        ("THIRD_PARTY_LICENSES.md", [assets_dir / "THIRD_PARTY_LICENSES.md"]),
    ]

    for target_name, cands in priority_root_files:
        src = next((c for c in cands if c.is_file()), None)
        if src is None and target_name.endswith(".png"):
            hits = sorted(assets_dir.rglob(target_name))
            src = hits[0] if hits else None
        if src is not None:
            dst = work_dir / target_name
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            mirrored.append({"name": target_name, "source": str(src), "size_mb": file_mb(dst)})
            mirrored_names.add(target_name)
            report.register_artifact(Path(target_name).stem, dst)
            log("STEP_3", f"Mirrored root inspection artifact -> {dst.name} ({file_mb(dst):.2f} MB)")

    for extra_png in sorted(assets_dir.rglob("*turntable*.png")):
        if extra_png.name in mirrored_names:
            continue
        dst = work_dir / extra_png.name
        shutil.copy2(extra_png, dst)
        mirrored.append({"name": extra_png.name, "source": str(extra_png), "size_mb": file_mb(dst)})
        mirrored_names.add(extra_png.name)
        report.register_artifact(extra_png.stem, dst)

    # Compact v3_assets <= 2.0 GB without removing any file referenced by foundry_manifest_v3.json
    size_before_gb = dir_gb(assets_dir)
    pruned_items: List[str] = []

    for sd in (assets_dir / "_tmp", assets_dir / "heroes" / "_baked_textures"):
        if sd.is_dir():
            mb = round(dir_bytes(sd) / (1024.0 * 1024.0), 2)
            shutil.rmtree(sd, ignore_errors=True)
            pruned_items.append(f"{sd.relative_to(assets_dir).as_posix()} ({mb} MB)")

    for pyc in sorted(assets_dir.rglob("__pycache__")):
        if pyc.is_dir():
            shutil.rmtree(pyc, ignore_errors=True)
            pruned_items.append(pyc.relative_to(assets_dir).as_posix())

    for pat in ("*.zip", "*.tar.xz", "*.part", "*.tmp", "*.blend1"):
        for fp in sorted(assets_dir.rglob(pat)):
            if fp.is_file():
                pruned_items.append(f"{fp.relative_to(assets_dir).as_posix()} ({file_mb(fp)} MB)")
                fp.unlink(missing_ok=True)

    if dir_gb(assets_dir) > args.max_assets_gb:
        protected = _collect_manifest_referenced_paths(assets_dir / "foundry_manifest_v3.json")
        if (assets_dir / "polyhaven").is_dir():
            for blend_f in sorted((assets_dir / "polyhaven").rglob("*.blend")):
                if blend_f.resolve() not in protected:
                    pruned_items.append(f"{blend_f.relative_to(assets_dir).as_posix()} ({file_mb(blend_f)} MB)")
                    blend_f.unlink(missing_ok=True)
        if dir_gb(assets_dir) > args.max_assets_gb:
            for raw_glb in sorted(assets_dir.rglob("*_raw.glb")):
                if raw_glb.resolve() not in protected:
                    pruned_items.append(f"{raw_glb.relative_to(assets_dir).as_posix()} ({file_mb(raw_glb)} MB)")
                    raw_glb.unlink(missing_ok=True)
        if dir_gb(assets_dir) > args.max_assets_gb:
            for png in sorted(assets_dir.rglob("*turntable*.png")):
                if (work_dir / png.name).is_file() and png.resolve() not in protected:
                    pruned_items.append(f"{png.relative_to(assets_dir).as_posix()} ({file_mb(png)} MB)")
                    png.unlink(missing_ok=True)

    size_after_gb = dir_gb(assets_dir)
    within_budget = size_after_gb <= args.max_assets_gb

    subdir_breakdown: Dict[str, float] = {}
    if assets_dir.is_dir():
        for child in sorted(assets_dir.iterdir()):
            if child.is_dir():
                subdir_breakdown[child.name] = round(dir_bytes(child) / (1024.0 * 1024.0), 2)

    log(
        "STEP_3",
        f"v3_assets size: {size_before_gb:.3f} GB -> {size_after_gb:.3f} GB "
        f"(cap {args.max_assets_gb:.2f} GB, within_budget={within_budget}) | breakdown_mb={subdir_breakdown}",
    )

    payload: Dict[str, Any] = {
        "status": "PASS" if within_budget else "WARN",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "size_before_gb": size_before_gb,
        "size_after_gb": size_after_gb,
        "max_assets_gb": args.max_assets_gb,
        "within_budget": within_budget,
        "subdir_breakdown_mb": subdir_breakdown,
        "pruned_count": len(pruned_items),
        "pruned_items": pruned_items[:40],
        "root_mirrored_files": mirrored,
    }
    if not within_budget:
        payload["warning"] = f"v3_assets size {size_after_gb:.3f} GB exceeds {args.max_assets_gb:.2f} GB cap."
    report.record_step("step_3_mirror_and_compact", payload)
    return payload


# =============================================================================
# 7. STEP 4 — PURGE /tmp CACHES
# =============================================================================
def purge_tmp_caches(args: argparse.Namespace, report: FoundryCpuRunReport) -> None:
    targets = [
        args.cache_dir,
        Path("/tmp/blender42"),
        Path("/tmp/blender-4.2.3-linux-x64.tar.xz"),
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

    report.record_step(
        "step_4_purge_tmp_caches",
        {
            "status": "PASS",
            "ended_utc": utc_now_iso(),
            "removed_paths": removed,
            "disk_after_cleanup": disk_summary([Path("/"), Path("/tmp"), args.work_dir]),
        },
    )
    log("CLEANUP", f"Purged {len(removed)} temporary /tmp cache path(s).")


# =============================================================================
# 8. LOCAL --dry-run VALIDATOR (0% GPU · 0% BLENDER · 0 DOWNLOADS)
# =============================================================================
def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()

    repo_root = args.repo_dir
    if not (repo_root / "v3-cloud-pipeline").is_dir():
        repo_root = Path(__file__).resolve().parents[2]

    work_dir = args.work_dir
    if work_dir.as_posix() == "/kaggle/working" and platform.system().lower() != "linux":
        work_dir = Path(tempfile.mkdtemp(prefix="p54_foundry_cpu_dryrun_"))
    report = FoundryCpuRunReport(work_dir=work_dir, dry_run=True)

    missing_files: List[str] = []
    compiled_ok: List[str] = []
    compile_errors: List[str] = []

    for rel in REQUIRED_REPO_SCRIPTS:
        p = repo_root / rel
        if not p.is_file():
            missing_files.append(rel)
            continue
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
    for sid, rel_script, extra_args in (
        ("foundry_dryrun", "v3-cloud-pipeline/v3_asset_foundry_t4x2.py", ["--dry-run"]),
        ("mpfb2_dryrun", "v3-cloud-pipeline/v3_mpfb2_character_rig_factory.py", ["--dry-run", "--cloud-cpu-mode"]),
    ):
        sp = repo_root / rel_script
        if not sp.is_file():
            continue
        r = subprocess.run(
            [sys.executable, str(sp), *extra_args],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        sub_dryruns[sid] = {
            "exit_code": r.returncode,
            "ok": r.returncode == 0,
            "tail": (r.stdout or r.stderr or "")[-300:].strip(),
        }

    meta_path = Path(__file__).resolve().parent / "kernel-metadata.json"
    meta_ok = False
    meta_data: Dict[str, Any] = {}
    if meta_path.is_file():
        meta_data = json.loads(meta_path.read_text(encoding="utf-8"))
        meta_ok = (
            meta_data.get("id") == KERNEL_SLUG_EXPECTED
            and meta_data.get("code_file") == "run_v3_foundry_cpu_kaggle.py"
            and meta_data.get("language") == "python"
            and meta_data.get("kernel_type") == "script"
            and meta_data.get("is_private") is True
            and meta_data.get("enable_gpu") is False
            and meta_data.get("enable_internet") is True
        )

    all_ok = (
        not missing_files
        and not compile_errors
        and meta_ok
        and all(v["ok"] for v in sub_dryruns.values())
    )

    plan = {
        "mode": "dry_run",
        "kernel_role": "v3_asset_foundry_cpu",
        "budget_usd": 0.0,
        "commercial_cleanroom": True,
        "zero_queue_cloud_cpu": True,
        "enable_gpu": meta_data.get("enable_gpu"),
        "repo_root": str(repo_root),
        "kernel_metadata_valid": meta_ok,
        "kernel_slug": meta_data.get("id", ""),
        "required_scripts_missing": missing_files,
        "scripts_py_compiled": len(compiled_ok),
        "compile_errors": compile_errors,
        "downstream_dryruns": sub_dryruns,
        "lightweight_pip_packages": list(LIGHTWEIGHT_CPU_PIP_PACKAGES),
        "max_v3_assets_gb": args.max_assets_gb,
        "execution_steps": [
            "step_0: Enforce Linux Cloud CPU guard + git clone NGrey9/mythforge-interactive -> /tmp/p54_repo",
            f"step_1: Lightweight clean-room pip install ({', '.join(LIGHTWEIGHT_CPU_PIP_PACKAGES)})",
            "step_2: v3_asset_foundry_t4x2.py --cloud-cpu-mode --out-dir /kaggle/working/v3_assets --cache-dir /tmp/p54_v3_cache --repo-dir /tmp/p54_repo --update-repo-provenance",
            f"step_3: Mirror turntables/manifests/provenance/licenses to /kaggle/working/ + compact v3_assets <= {args.max_assets_gb} GB",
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
# 9. CLI & MAIN ORCHESTRATOR
# =============================================================================
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 — V3 Zero-Queue Cloud CPU Kernel 1: Clean-Room Asset Foundry ($0.00)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Local syntax, metadata & contract check (0% GPU)")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    parser.add_argument("--repo-branch", default="")
    parser.add_argument("--repo-dir", type=Path, default=Path("/tmp/p54_repo"))
    parser.add_argument("--work-dir", type=Path, default=Path("/kaggle/working"))
    parser.add_argument("--cache-dir", type=Path, default=Path("/tmp/p54_v3_cache"))
    parser.add_argument("--max-assets-gb", type=float, default=MAX_V3_ASSETS_GB)
    parser.add_argument("--keep-tmp", action="store_true", help="Keep /tmp caches after run (debug only)")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.dry_run:
        return run_dry_run(args)

    enforce_linux_cloud_runner_guard()

    work_dir = args.work_dir
    assets_dir = work_dir / "v3_assets"
    report = FoundryCpuRunReport(work_dir=work_dir, dry_run=False)
    had_fatal_error = False

    try:
        repo_dir = step_0_verify_cloud_cpu_and_clone(args, report)
        step_1_install_lightweight_deps(args, report)

        try:
            s2 = step_2_run_foundry_cloud_cpu(args, repo_dir, assets_dir, report)
            if s2["status"] == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_2", f"ERROR: {exc}")
            report.record_step("step_2_foundry_cloud_cpu", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        try:
            step_3_mirror_and_compact(args, assets_dir, report)
        except Exception as exc:
            had_fatal_error = True
            log("STEP_3", f"ERROR: {exc}")
            report.record_step("step_3_mirror_and_compact", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

    except SystemExit:
        raise
    except Exception as exc:
        had_fatal_error = True
        log("FATAL", f"Unhandled Cloud CPU Foundry exception: {exc}")
        report.record_step("unhandled_exception", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})
    finally:
        if not args.keep_tmp:
            try:
                purge_tmp_caches(args, report)
            except Exception as exc:
                log("CLEANUP", f"WARN: /tmp purge error: {exc}")
        final_status = "COMPLETED_WITH_ERRORS" if had_fatal_error else "COMPLETED_CLEAN"
        report.finalize(final_status)
        log("DONE", f"Cloud CPU Kernel 1 Foundry Runner finished ({final_status}) -> {report.report_path}")

    return 1 if had_fatal_error else 0


if __name__ == "__main__":
    sys.exit(main())
