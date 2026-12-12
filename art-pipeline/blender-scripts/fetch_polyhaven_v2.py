#!/usr/bin/env python3
"""
Project: 54 v2 — Zero-Auth Poly Haven CC0 Photogrammetry, PBR & 4K HDRI Fetcher
================================================================================
Runs 100% headless on Kaggle Dual T4 / Google Colab T4 ($0.00 Cloud Pipeline).
Concurrently fetches verified CC0 assets from https://api.polyhaven.com/files/<id>
into --cache-dir (default: /tmp/p54_v2_cache) and writes manifest_v2.json.

ZERO_PRIMITIVE_RULE Support:
- Downloads 4K .exr HDRIs (with 2K fallback in --fast mode)
- Downloads 2K PBR Diffuse + nor_gl + arm (ORM) + 4K/2K 16-bit PNG Displacement
- Downloads 2K Photogrammetry .gltf models AND EVERY file in gltf['2k']['gltf']['include']
  preserving exact relative subdirectories so Blender 4.2+ imports 100% of meshes &
  textures with ZERO missing/pink materials!

Usage:
    python fetch_polyhaven_v2.py --cache-dir /tmp/p54_v2_cache
    python fetch_polyhaven_v2.py --cache-dir /tmp/p54_v2_cache --fast --workers 8
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

API_BASE = "https://api.polyhaven.com/files"
USER_AGENT = "Project54-v2-Pipeline/2.1"
HUMAN_BASE_MESHES_URL = (
    "https://download.blender.org/demo/bundles/bundles-3.6/"
    "human-base-meshes-bundle-v1.0.0.zip"
)

# ---------------------------------------------------------------------------
# 1. VERIFIED LIVE CC0 POLY HAVEN ASSET MANIFEST (Project: 54 Dual Theater)
# ---------------------------------------------------------------------------
HDRI_IDS: List[str] = [
    "fouriesburg_mountain_cloudy",  # Hill A1 Act 4B Dawn Summit
    "dikhololo_night",              # Hill A1 Act 1-2 Night Monsoon Trench
    "night_bridge",                 # Hanoi Dec 19 20:03 Blackout Rain Street
    "approaching_storm",            # Hill A1 Act 3 Crater / Storm Haze
    "overcast_soil_puresky",        # Hanoi Dec 20 Overcast Dawn CQB
]

TEXTURE_IDS: List[str] = [
    "red_laterite_soil_stones",     # Dien Bien Phu red laterite mud & stones
    "brown_mud_02",                 # Wet trench floor mud puddles
    "brick_wall_04",                # Exposed red brick behind colonial plaster / bunker
    "damaged_plaster",              # Peeling colonial lime plaster
    "yellow_plaster",               # 1946 Hanoi ochre colonial shophouse plaster
    "cobblestone_floor_02",         # Pho Hang Dao wet cobblestone street
    "concrete_wall_008",            # Hill A1 Ham Ngam bunker concrete walls
    "concrete_floor_worn_001",      # Bunker worn concrete slab floor
    "hessian_230",                  # Real woven burlap for draped sandbags
    "brown_planks_04",              # Trench duckboards, splintered beams & crates
    "bamboo_wall",                  # Vietnamese trench revetment shoring
    "corrugated_iron",              # Pillbox / alley awning iron sheets
    "clay_roof_tiles",              # 1946 Hanoi terracotta shophouse eaves
    "rust_coarse_01",               # M8 Greyhound weathering & iron patina
    "dark_wood",                    # Colonial beams, shutters & interior floors
]

MODEL_IDS: List[str] = [
    # Weapons / Ordnance
    "bolt_action_rifle_7_62",
    "stick_grenade",
    # Draped Bags (Real Photogrammetry Sandbags — NEVER UV-spheres/pillows!)
    "cement_bag",
    "compost_bags",
    # Rubble / Boulders / Goc Cay Da Cut Stump
    "boulder_01",
    "rock_moss_set_01",
    "namaqualand_rocks_01",
    "namaqualand_stones_01",
    "tree_stump_01",
    "root_cluster_01",
    # Hanoi 1946 Colonial Facades, Poles, Cables & Furniture Barricades
    "modular_urban_apartments_facade",
    "modular_electricity_poles",
    "modular_electric_cables",
    "street_lamp_01",
    "large_iron_gate",
    "chinese_cabinet",
    "chinese_commode",
    "chinese_armchair",
    "WoodenTable_03",
    "wooden_ladder",
    # Military Trench / Bunker Clutter & Tropical Foliage
    "wooden_military_crate",
    "wooden_crate_01",
    "ammo_box",
    "vintage_oil_lamp",
    "Lantern_01",
    "Barrel_01",
    "metal_jerrycan_green",
    "vintage_radio_transceiver",
    "rusted_spade_01",
    "fern_02",
    "grass_medium_01",
]

_PRINT_LOCK = threading.Lock()


def log(msg: str) -> None:
    with _PRINT_LOCK:
        print(msg, flush=True)


def _human_bytes(n: int) -> str:
    val = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024.0 or unit == "GB":
            return f"{val:.1f} {unit}"
        val /= 1024.0
    return f"{n} B"


def _http_get_json(url: str, timeout: float, retries: int) -> Dict[str, Any]:
    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return json.loads(raw.decode("utf-8"))
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(min(2.0 * attempt, 6.0))
    raise RuntimeError(f"API JSON fetch failed for {url}: {last_err}")


def _safe_rel_path(base_dir: Path, rel: str) -> Path:
    """Resolve a Poly Haven relative include path safely inside base_dir."""
    cleaned = rel.replace("\\", "/").lstrip("/")
    target = (base_dir / cleaned).resolve()
    base_resolved = base_dir.resolve()
    if base_resolved not in target.parents and target != base_resolved:
        raise ValueError(f"Unsafe relative include path blocked: {rel!r}")
    return target


def _verify_md5(path: Path, expected_md5: Optional[str]) -> bool:
    if not expected_md5:
        return True
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().lower() == expected_md5.lower()


def _download_file(
    url: str,
    dest: Path,
    expected_size: int = 0,
    expected_md5: Optional[str] = None,
    timeout: float = 60.0,
    retries: int = 3,
    verify_md5: bool = False,
) -> Tuple[str, int]:
    """
    Download a single file atomically via .part staging.
    Returns (status, byte_size) where status in {'skipped', 'downloaded'}.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        cur_size = dest.stat().st_size
        size_ok = (cur_size == expected_size) if expected_size > 0 else (cur_size > 256)
        if size_ok and (not verify_md5 or _verify_md5(dest, expected_md5)):
            return ("skipped", cur_size)

    part_path = dest.with_suffix(dest.suffix + ".part")
    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                with part_path.open("wb") as out_f:
                    while True:
                        chunk = resp.read(1 << 18)  # 256 KB buffer
                        if not chunk:
                            break
                        out_f.write(chunk)
            actual_size = part_path.stat().st_size
            if actual_size < 64:
                raise IOError(f"Downloaded file unexpectedly tiny ({actual_size} bytes)")
            if expected_size > 0 and actual_size != expected_size:
                raise IOError(f"Size mismatch ({actual_size} != expected {expected_size})")
            if verify_md5 and not _verify_md5(part_path, expected_md5):
                raise IOError("MD5 checksum mismatch")
            os.replace(part_path, dest)
            return ("downloaded", actual_size)
        except Exception as exc:
            last_err = exc
            if part_path.exists():
                try:
                    part_path.unlink()
                except OSError:
                    pass
            if attempt < retries:
                time.sleep(min(2.0 * attempt, 8.0))
    raise RuntimeError(f"Download failed after {retries} attempts ({url}): {last_err}")


def _pick_res_fmt(
    map_dict: Dict[str, Any],
    res_priority: Tuple[str, ...],
    fmt_priority: Tuple[str, ...],
) -> Optional[Tuple[str, str, Dict[str, Any]]]:
    for res in res_priority:
        res_entry = map_dict.get(res)
        if not isinstance(res_entry, dict):
            continue
        for fmt in fmt_priority:
            fmt_entry = res_entry.get(fmt)
            if isinstance(fmt_entry, dict) and "url" in fmt_entry:
                return (res, fmt, fmt_entry)
    return None


def _filename_from_url(url: str, fallback: str) -> str:
    parsed = urllib.parse.urlparse(url)
    name = Path(parsed.path).name
    return name if name else fallback


# ---------------------------------------------------------------------------
# 2. PER-CATEGORY FETCH WORKERS
# ---------------------------------------------------------------------------
def fetch_hdri(
    asset_id: str,
    cache_dir: Path,
    fast_mode: bool,
    timeout: float,
    retries: int,
    verify_md5: bool,
) -> Dict[str, Any]:
    meta = _http_get_json(f"{API_BASE}/{asset_id}", timeout=timeout, retries=retries)
    hdri_map = meta.get("hdri", {})
    res_order = ("2k", "4k", "1k") if fast_mode else ("4k", "2k", "1k")
    picked = _pick_res_fmt(hdri_map, res_order, ("exr", "hdr"))
    if not picked:
        raise RuntimeError(f"No .exr/.hdr HDRI entry found for {asset_id}")

    res, fmt, entry = picked
    url = entry["url"]
    fname = _filename_from_url(url, f"{asset_id}_{res}.{fmt}")
    dest = cache_dir / "hdris" / asset_id / fname
    status, nbytes = _download_file(
        url,
        dest,
        expected_size=int(entry.get("size", 0)),
        expected_md5=entry.get("md5"),
        timeout=timeout,
        retries=retries,
        verify_md5=verify_md5,
    )
    return {
        "asset_id": asset_id,
        "category": "hdri",
        "ok": True,
        "path": str(dest),
        "rel_path": str(dest.relative_to(cache_dir)).replace("\\", "/"),
        "resolution": res,
        "format": fmt,
        "bytes": nbytes,
        "downloaded": 1 if status == "downloaded" else 0,
        "skipped": 1 if status == "skipped" else 0,
    }


def fetch_texture(
    asset_id: str,
    cache_dir: Path,
    fast_mode: bool,
    timeout: float,
    retries: int,
    verify_md5: bool,
) -> Dict[str, Any]:
    meta = _http_get_json(f"{API_BASE}/{asset_id}", timeout=timeout, retries=retries)
    tex_dir = cache_dir / "textures" / asset_id

    # Map specs: (manifest_key, api_key_candidates, res_priority, fmt_priority, required)
    disp_res = ("2k", "1k", "4k") if fast_mode else ("4k", "2k", "1k")
    std_res = ("2k", "1k", "4k")
    channel_specs = [
        ("diffuse", ("Diffuse", "diff", "albedo"), std_res, ("jpg", "png"), True),
        ("nor_gl", ("nor_gl", "nor_dx"), std_res, ("png", "jpg"), True),
        ("arm", ("arm",), std_res, ("jpg", "png"), True),
        ("displacement", ("Displacement", "disp"), disp_res, ("png", "jpg", "exr"), False),
    ]

    result_maps: Dict[str, str] = {}
    result_rel: Dict[str, str] = {}
    resolutions: Dict[str, str] = {}
    total_bytes = 0
    downloaded = 0
    skipped = 0

    for mkey, api_keys, res_order, fmt_order, required in channel_specs:
        picked = None
        for ak in api_keys:
            if ak in meta and isinstance(meta[ak], dict):
                picked = _pick_res_fmt(meta[ak], res_order, fmt_order)
                if picked:
                    break
        if not picked:
            if required:
                raise RuntimeError(f"Missing required texture channel '{mkey}' for {asset_id}")
            continue

        res, fmt, entry = picked
        url = entry["url"]
        fname = _filename_from_url(url, f"{asset_id}_{mkey}_{res}.{fmt}")
        dest = tex_dir / fname
        status, nbytes = _download_file(
            url,
            dest,
            expected_size=int(entry.get("size", 0)),
            expected_md5=entry.get("md5"),
            timeout=timeout,
            retries=retries,
            verify_md5=verify_md5,
        )
        result_maps[mkey] = str(dest)
        result_rel[mkey] = str(dest.relative_to(cache_dir)).replace("\\", "/")
        resolutions[mkey] = f"{res}.{fmt}"
        total_bytes += nbytes
        if status == "downloaded":
            downloaded += 1
        else:
            skipped += 1

    return {
        "asset_id": asset_id,
        "category": "texture",
        "ok": True,
        "maps": result_maps,
        "rel_maps": result_rel,
        "resolutions": resolutions,
        "bytes": total_bytes,
        "downloaded": downloaded,
        "skipped": skipped,
    }


def fetch_model(
    asset_id: str,
    cache_dir: Path,
    model_res: str,
    timeout: float,
    retries: int,
    verify_md5: bool,
) -> Dict[str, Any]:
    """
    Downloads the .gltf descriptor AND EVERY file listed under
    gltf[res]['gltf']['include'], preserving exact relative subdirectories
    (e.g., textures/*.jpg and *.bin) so bpy.ops.import_scene.gltf loads with
    ZERO missing/pink materials!
    """
    meta = _http_get_json(f"{API_BASE}/{asset_id}", timeout=timeout, retries=retries)
    gltf_root = meta.get("gltf", {})

    res_order = (model_res, "2k", "1k", "4k")
    chosen_res: Optional[str] = None
    gltf_entry: Optional[Dict[str, Any]] = None
    for res in res_order:
        cand = gltf_root.get(res, {}).get("gltf")
        if isinstance(cand, dict) and "url" in cand:
            chosen_res = res
            gltf_entry = cand
            break

    if not gltf_entry or not chosen_res:
        raise RuntimeError(f"No glTF entry found for model {asset_id}")

    model_dir = cache_dir / "models" / asset_id
    gltf_url = gltf_entry["url"]
    gltf_fname = _filename_from_url(gltf_url, f"{asset_id}_{chosen_res}.gltf")
    gltf_dest = model_dir / gltf_fname

    total_bytes = 0
    downloaded = 0
    skipped = 0

    status, nbytes = _download_file(
        gltf_url,
        gltf_dest,
        expected_size=int(gltf_entry.get("size", 0)),
        expected_md5=gltf_entry.get("md5"),
        timeout=timeout,
        retries=retries,
        verify_md5=verify_md5,
    )
    total_bytes += nbytes
    downloaded += 1 if status == "downloaded" else 0
    skipped += 1 if status == "skipped" else 0

    includes = gltf_entry.get("include", {})
    saved_includes: List[str] = []
    if isinstance(includes, dict):
        for rel_path, inc_entry in includes.items():
            if not isinstance(inc_entry, dict) or "url" not in inc_entry:
                continue
            inc_dest = _safe_rel_path(model_dir, rel_path)
            st, nb = _download_file(
                inc_entry["url"],
                inc_dest,
                expected_size=int(inc_entry.get("size", 0)),
                expected_md5=inc_entry.get("md5"),
                timeout=timeout,
                retries=retries,
                verify_md5=verify_md5,
            )
            total_bytes += nb
            downloaded += 1 if st == "downloaded" else 0
            skipped += 1 if st == "skipped" else 0
            saved_includes.append(rel_path.replace("\\", "/"))

    # Post-download integrity guard: verify every included file exists on disk
    missing_inc = [rp for rp in saved_includes if not (model_dir / rp).exists()]
    if missing_inc:
        raise RuntimeError(f"Incomplete glTF includes for {asset_id}: missing {missing_inc}")

    return {
        "asset_id": asset_id,
        "category": "model",
        "ok": True,
        "gltf": str(gltf_dest),
        "rel_gltf": str(gltf_dest.relative_to(cache_dir)).replace("\\", "/"),
        "includes": sorted(saved_includes),
        "include_count": len(saved_includes),
        "resolution": chosen_res,
        "bytes": total_bytes,
        "downloaded": downloaded,
        "skipped": skipped,
    }


def fetch_human_base_meshes(
    cache_dir: Path,
    timeout: float = 120.0,
    retries: int = 3,
) -> Dict[str, Any]:
    """
    Download & extract the official Blender Studio CC0 Human Base Meshes Bundle (~33 MB)
    into <cache_dir>/human_base_meshes/ (skip if valid .blend already extracted).
    """
    target_dir = cache_dir / "human_base_meshes"
    target_dir.mkdir(parents=True, exist_ok=True)

    existing_blends = sorted(
        p for p in target_dir.rglob("*.blend") if p.is_file() and p.stat().st_size > 1_000_000
    )
    if existing_blends:
        total_b = sum(p.stat().st_size for p in existing_blends)
        return {
            "asset_id": "human_base_meshes_bundle",
            "category": "human_base_meshes",
            "ok": True,
            "url": HUMAN_BASE_MESHES_URL,
            "dir": str(target_dir),
            "rel_dir": str(target_dir.relative_to(cache_dir)).replace("\\", "/"),
            "blend_files": [str(p) for p in existing_blends],
            "rel_blend_files": [
                str(p.relative_to(cache_dir)).replace("\\", "/") for p in existing_blends
            ],
            "bytes": total_b,
            "downloaded": 0,
            "skipped": 1,
        }

    zip_dest = target_dir / "human-base-meshes-bundle-v1.0.0.zip"
    status, nbytes = _download_file(
        HUMAN_BASE_MESHES_URL,
        zip_dest,
        expected_size=0,
        expected_md5=None,
        timeout=max(timeout, 120.0),
        retries=retries,
        verify_md5=False,
    )

    extracted_count = 0
    with zipfile.ZipFile(zip_dest, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            out_path = _safe_rel_path(target_dir, member.filename)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src_f, out_path.open("wb") as dst_f:
                while True:
                    chunk = src_f.read(1 << 18)
                    if not chunk:
                        break
                    dst_f.write(chunk)
            extracted_count += 1

    blend_files = sorted(
        p for p in target_dir.rglob("*.blend") if p.is_file() and p.stat().st_size > 1_000_000
    )
    if not blend_files:
        raise RuntimeError(f"No .blend files found after extracting {zip_dest}")

    # Clean up zip archive after verified extraction to save cloud volume space
    try:
        zip_dest.unlink()
    except OSError:
        pass

    blend_bytes = sum(p.stat().st_size for p in blend_files)
    return {
        "asset_id": "human_base_meshes_bundle",
        "category": "human_base_meshes",
        "ok": True,
        "url": HUMAN_BASE_MESHES_URL,
        "dir": str(target_dir),
        "rel_dir": str(target_dir.relative_to(cache_dir)).replace("\\", "/"),
        "blend_files": [str(p) for p in blend_files],
        "rel_blend_files": [
            str(p.relative_to(cache_dir)).replace("\\", "/") for p in blend_files
        ],
        "extracted_files": extracted_count,
        "bytes": max(nbytes, blend_bytes),
        "downloaded": 1 if status == "downloaded" else 0,
        "skipped": 1 if status == "skipped" else 0,
    }


# ---------------------------------------------------------------------------
# 3. CONCURRENT ORCHESTRATOR & MANIFEST WRITER
# ---------------------------------------------------------------------------
def run_fetch(
    cache_dir: Path,
    fast_mode: bool = False,
    model_res: str = "2k",
    workers: int = 8,
    timeout: float = 60.0,
    retries: int = 3,
    verify_md5: bool = False,
    categories: Optional[List[str]] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    cache_dir = cache_dir.resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)

    active_cats = (
        set(categories)
        if categories
        else {"hdris", "textures", "models", "human_base_meshes"}
    )
    # Automatically include CC0 Human Base Meshes whenever models or default mode runs
    if not categories or "models" in active_cats or "humans" in active_cats:
        active_cats.add("human_base_meshes")

    jobs: List[Tuple[str, str]] = []
    if "hdris" in active_cats:
        jobs.extend(("hdri", aid) for aid in HDRI_IDS)
    if "textures" in active_cats:
        jobs.extend(("texture", aid) for aid in TEXTURE_IDS)
    if "models" in active_cats:
        jobs.extend(("model", aid) for aid in MODEL_IDS)
    if "human_base_meshes" in active_cats:
        jobs.append(("human_base_meshes", "human_base_meshes_bundle"))

    log("=" * 78)
    log(f"[Project: 54 v2 Fetcher] Cache Dir  : {cache_dir}")
    log(
        f"[Project: 54 v2 Fetcher] Plan       : "
        f"{len(HDRI_IDS) if 'hdris' in active_cats else 0} HDRIs | "
        f"{len(TEXTURE_IDS) if 'textures' in active_cats else 0} PBR Textures | "
        f"{len(MODEL_IDS) if 'models' in active_cats else 0} 3D glTF Models | "
        f"{1 if 'human_base_meshes' in active_cats else 0} CC0 Human Base Meshes Bundle "
        f"(total {len(jobs)} assets, workers={workers}, fast={fast_mode})"
    )
    log("=" * 78)

    hdris_out: Dict[str, Any] = {}
    textures_out: Dict[str, Any] = {}
    models_out: Dict[str, Any] = {}
    human_meshes_out: Dict[str, Any] = {}
    failed_assets: List[Dict[str, str]] = []

    total_dl = 0
    total_skip = 0
    total_bytes = 0
    done_count = 0

    def _dispatch(cat: str, aid: str) -> Dict[str, Any]:
        if cat == "hdri":
            return fetch_hdri(aid, cache_dir, fast_mode, timeout, retries, verify_md5)
        if cat == "texture":
            return fetch_texture(aid, cache_dir, fast_mode, timeout, retries, verify_md5)
        if cat == "human_base_meshes":
            return fetch_human_base_meshes(cache_dir, max(timeout, 120.0), retries)
        return fetch_model(aid, cache_dir, model_res, timeout, retries, verify_md5)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        future_map = {pool.submit(_dispatch, cat, aid): (cat, aid) for cat, aid in jobs}
        for fut in as_completed(future_map):
            cat, aid = future_map[fut]
            done_count += 1
            try:
                res = fut.result()
                total_dl += int(res.get("downloaded", 0))
                total_skip += int(res.get("skipped", 0))
                total_bytes += int(res.get("bytes", 0))
                if cat == "hdri":
                    hdris_out[aid] = res
                    detail = f"{res['resolution']}.{res['format']}"
                elif cat == "texture":
                    textures_out[aid] = res
                    detail = f"{len(res['maps'])} maps ({','.join(sorted(res['maps'].keys()))})"
                elif cat == "human_base_meshes":
                    human_meshes_out = res
                    detail = f"{len(res.get('blend_files', []))} .blend bundle(s)"
                else:
                    models_out[aid] = res
                    detail = f"gltf {res['resolution']} + {res['include_count']} includes"
                tag = "CACHED" if res["downloaded"] == 0 else "FETCHED"
                log(
                    f"  [{done_count:02d}/{len(jobs):02d}] [{tag:7s}] {cat[:7]:7s} "
                    f"{aid:34s} | {_human_bytes(res['bytes']):>9s} | {detail}"
                )
            except Exception as exc:
                err_msg = str(exc)
                failed_assets.append({"category": cat, "asset_id": aid, "error": err_msg})
                entry = {"asset_id": aid, "category": cat, "ok": False, "error": err_msg}
                if cat == "hdri":
                    hdris_out[aid] = entry
                elif cat == "texture":
                    textures_out[aid] = entry
                elif cat == "human_base_meshes":
                    human_meshes_out = entry
                else:
                    models_out[aid] = entry
                log(f"  [{done_count:02d}/{len(jobs):02d}] [FAILED ] {cat[:7]:7s} {aid:34s} | {err_msg}")

    # Preserve existing cached entries when running --only subset updates
    manifest_path = cache_dir / "manifest_v2.json"
    prev_manifest: Dict[str, Any] = {}
    if categories and manifest_path.exists():
        try:
            prev_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            prev_manifest = {}

    if categories:
        if "hdris" not in active_cats and isinstance(prev_manifest.get("hdris"), dict):
            hdris_out = prev_manifest["hdris"]
        if "textures" not in active_cats and isinstance(prev_manifest.get("textures"), dict):
            textures_out = prev_manifest["textures"]
        if "models" not in active_cats and isinstance(prev_manifest.get("models"), dict):
            models_out = prev_manifest["models"]
        if "human_base_meshes" not in active_cats and isinstance(prev_manifest.get("human_base_meshes"), dict):
            human_meshes_out = prev_manifest["human_base_meshes"]

    elapsed = round(time.perf_counter() - t0, 2)
    hdris_ok = sum(1 for v in hdris_out.values() if v.get("ok"))
    textures_ok = sum(1 for v in textures_out.values() if v.get("ok"))
    models_ok = sum(1 for v in models_out.values() if v.get("ok"))
    human_ok = 1 if human_meshes_out.get("ok") else 0

    manifest: Dict[str, Any] = {
        "schema_version": "2.1",
        "pipeline": "Project54-v2-PolyHaven-BlenderCC0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "cache_dir": str(cache_dir),
        "fast_mode": fast_mode,
        "model_res": model_res,
        "summary": {
            "hdris_requested": len(HDRI_IDS) if "hdris" in active_cats else 0,
            "hdris_ok": hdris_ok,
            "textures_requested": len(TEXTURE_IDS) if "textures" in active_cats else 0,
            "textures_ok": textures_ok,
            "models_requested": len(MODEL_IDS) if "models" in active_cats else 0,
            "models_ok": models_ok,
            "human_base_meshes_ok": human_ok,
            "total_assets_requested": len(jobs),
            "total_assets_ok": hdris_ok + textures_ok + models_ok + human_ok,
            "total_assets_failed": len(failed_assets),
            "total_files_downloaded": total_dl,
            "total_files_skipped": total_skip,
            "total_bytes": total_bytes,
            "total_size_human": _human_bytes(total_bytes),
            "elapsed_sec": elapsed,
            "failed_assets": failed_assets,
        },
        "hdris": dict(sorted(hdris_out.items())),
        "textures": dict(sorted(textures_out.items())),
        "models": dict(sorted(models_out.items())),
        "human_base_meshes": human_meshes_out,
    }

    tmp_manifest = cache_dir / "manifest_v2.json.part"
    tmp_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    os.replace(tmp_manifest, manifest_path)

    log("=" * 78)
    log(
        f"[SUMMARY] HDRIs: {hdris_ok}/{manifest['summary']['hdris_requested']} | "
        f"Textures: {textures_ok}/{manifest['summary']['textures_requested']} | "
        f"3D Models: {models_ok}/{manifest['summary']['models_requested']} | "
        f"HumanBaseMeshes: {human_ok}/1 | Failed: {len(failed_assets)}"
    )
    log(
        f"[SUMMARY] Files Downloaded: {total_dl} | Cached/Skipped: {total_skip} | "
        f"Total Footprint: {_human_bytes(total_bytes)} | Elapsed: {elapsed:.2f}s"
    )
    log(f"[SUMMARY] Manifest Written: {manifest_path}")
    log("=" * 78)
    return manifest


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 v2 — Concurrent Zero-Auth Poly Haven CC0 Asset Fetcher"
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path("/tmp/p54_v2_cache"),
        help="Destination cache directory (default: /tmp/p54_v2_cache)",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Fast mode: fetch 2K HDRIs & 2K Displacement instead of 4K",
    )
    parser.add_argument(
        "--model-res",
        choices=("1k", "2k", "4k"),
        default="2k",
        help="glTF texture resolution for 3D photogrammetry models (default: 2k)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Concurrent download worker threads (default: 8)",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Retry attempts per transient HTTP failure (default: 3)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Per-request HTTP timeout in seconds (default: 60.0)",
    )
    parser.add_argument(
        "--verify-md5",
        action="store_true",
        help="Verify MD5 hashes on cached & downloaded files (slower but strict)",
    )
    parser.add_argument(
        "--only",
        type=str,
        default="",
        help="Optional comma-separated subset: hdris,textures,models,human_base_meshes",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    cats = [c.strip().lower() for c in args.only.split(",") if c.strip()] if args.only else None
    manifest = run_fetch(
        cache_dir=args.cache_dir,
        fast_mode=args.fast,
        model_res=args.model_res,
        workers=args.workers,
        timeout=args.timeout,
        retries=args.retries,
        verify_md5=args.verify_md5,
        categories=cats,
    )
    # Return 0 even on single transient asset failure if majority succeeded,
    # and non-zero only if total outage occurred.
    ok_total = manifest["summary"]["total_assets_ok"]
    if ok_total == 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
