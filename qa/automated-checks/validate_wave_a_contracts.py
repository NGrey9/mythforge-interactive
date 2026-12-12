#!/usr/bin/env python3
"""
Project: 54 — Wave A Automated Adversarial Contract Validator
=============================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)
Scope: Mechanically audits ALL Wave A deliverables + invokes baseline validator:
  - design/vision/02-full-campaign-12-chapters.md
  - design/narrative/four-protagonists-1946-1954.md
  - design/gunplay/data/weapons-full-campaign-1946-1954.json
  - design/gunplay/data/penetration-matrix.json
  - design/levels/02-hanoi-1946-cqb-layout.md
  - design/levels/hanoi-1946-blockout.json
  - production/loop-state.json
  - Baseline: qa/automated-checks/validate_project54_contracts.py

Exit Codes:
  0 -> VERDICT: PASS (0 P0 Blockers AND 0 P1 Major)
  1 -> VERDICT: HOLD (1+ P0/P1 detected)
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]

WAVE_A_FILES = [
    "design/vision/02-full-campaign-12-chapters.md",
    "design/narrative/four-protagonists-1946-1954.md",
    "design/gunplay/data/weapons-full-campaign-1946-1954.json",
    "design/gunplay/data/penetration-matrix.json",
    "design/levels/02-hanoi-1946-cqb-layout.md",
    "design/levels/hanoi-1946-blockout.json",
    "production/loop-state.json",
]


@dataclass
class Finding:
    check_id: str
    severity: str  # P0, P1, P2
    title: str
    file_path: str
    detail: str
    owner: str


def _get_aabb(p: dict) -> Tuple[float, float, float, float, float, float]:
    px, py, pz = p["pos"]
    sx, sy, sz = p["size"]
    rot_deg = float(p.get("rot_z", 0.0))
    if abs(rot_deg) < 1e-6:
        hx, hy = sx * 0.5, sy * 0.5
    else:
        rad = math.radians(rot_deg)
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        hx = 0.5 * (sx * c + sy * s)
        hy = 0.5 * (sx * s + sy * c)
    hz = sz * 0.5
    return (px - hx, px + hx, py - hy, py + hy, pz - hz, pz + hz)


def _obb_corners_xy(p: dict) -> List[Tuple[float, float]]:
    cx, cy = float(p["pos"][0]), float(p["pos"][1])
    hx, hy = float(p["size"][0]) * 0.5, float(p["size"][1]) * 0.5
    rad = math.radians(float(p.get("rot_z", 0.0)))
    c, s = math.cos(rad), math.sin(rad)
    return [
        (cx + lx * c - ly * s, cy + lx * s + ly * c)
        for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))
    ]


def _point_in_obb(pt: Tuple[float, float, float], p: dict, pad: float = 0.0) -> bool:
    px, py, pz = p["pos"]
    sx, sy, sz = p["size"]
    dx, dy, dz = pt[0] - px, pt[1] - py, pt[2] - pz
    if abs(dz) > sz * 0.5 + pad:
        return False
    rad = -math.radians(float(p.get("rot_z", 0.0)))
    c, s = math.cos(rad), math.sin(rad)
    lx = dx * c - dy * s
    ly = dx * s + dy * c
    return abs(lx) <= sx * 0.5 + pad and abs(ly) <= sy * 0.5 + pad


def _dist_pt_to_obb_xy(pt: Tuple[float, float], p: dict) -> float:
    cx, cy = float(p["pos"][0]), float(p["pos"][1])
    hx, hy = float(p["size"][0]) * 0.5, float(p["size"][1]) * 0.5
    rad = -math.radians(float(p.get("rot_z", 0.0)))
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = pt[0] - cx, pt[1] - cy
    lx = dx * c - dy * s
    ly = dx * s + dy * c
    qx = max(abs(lx) - hx, 0.0)
    qy = max(abs(ly) - hy, 0.0)
    return math.hypot(qx, qy)


def _segment_intersects_obb(
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    p: dict,
    t_min_bound: float = 0.005,
    t_max_bound: float = 0.995,
) -> Optional[float]:
    """Exact ray-segment intersection against Z-rotated OBB."""
    cx, cy, cz = p["pos"]
    sx, sy, sz = p["size"]
    rad = -math.radians(float(p.get("rot_z", 0.0)))
    c, s = math.cos(rad), math.sin(rad)

    def to_local(pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
        dx, dy, dz = pt[0] - cx, pt[1] - cy, pt[2] - cz
        return (dx * c - dy * s, dx * s + dy * c, dz)

    a = to_local(p0)
    b = to_local(p1)
    half = (sx * 0.5, sy * 0.5, sz * 0.5)

    tmin, tmax = 0.0, 1.0
    for orig, dest, h in ((a[0], b[0], half[0]), (a[1], b[1], half[1]), (a[2], b[2], half[2])):
        d = dest - orig
        if abs(d) < 1e-7:
            if orig < -h or orig > h:
                return None
        else:
            inv = 1.0 / d
            t1 = (-h - orig) * inv
            t2 = (h - orig) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return None

    if tmax >= t_min_bound and tmin <= t_max_bound:
        return max(tmin, t_min_bound)
    return None


class WaveAAuditor:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: List[Finding] = []
        self.metrics: Dict[str, object] = {}
        self.check_status: Dict[str, str] = {}

    def add(self, check_id: str, severity: str, title: str, file_path: str, detail: str, owner: str) -> None:
        self.findings.append(Finding(check_id, severity, title, file_path, detail, owner))

    def _finalize(self, check_id: str) -> None:
        has_p0 = any(f.check_id == check_id and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.check_id == check_id and f.severity == "P1" for f in self.findings)
        if has_p0:
            self.check_status[check_id] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.check_status[check_id] = "FAIL (P1 MAJOR)"
        else:
            self.check_status[check_id] = "PASS"

    # -------------------------------------------------------------------------
    # WA_0: Baseline Validator Preservation
    # -------------------------------------------------------------------------
    def run_baseline_validator(self) -> None:
        cid = "WA_0_BASELINE"
        script = self.root / "qa/automated-checks/validate_project54_contracts.py"
        res = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.metrics["baseline_exit_code"] = res.returncode
        if res.returncode != 0:
            self.add(
                cid, "P0", "Baseline validate_project54_contracts.py FAILED",
                "qa/automated-checks/validate_project54_contracts.py",
                f"Exit={res.returncode} | tail={res.stdout[-500:]}",
                "project54-cloud-producer",
            )
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WA_1: JSON Validity & Schema Presence
    # -------------------------------------------------------------------------
    def run_json_validity(self) -> Dict[str, dict]:
        cid = "WA_1_JSON"
        json_targets = [
            ("design/gunplay/data/weapons-full-campaign-1946-1954.json", "gunplay-ballistics-designer"),
            ("design/gunplay/data/penetration-matrix.json", "gunplay-ballistics-designer"),
            ("design/levels/hanoi-1946-blockout.json", "battlefield-level-designer"),
            ("production/loop-state.json", "project54-cloud-producer"),
        ]
        parsed: Dict[str, dict] = {}
        for rel, owner in json_targets:
            p = self.root / rel
            if not p.is_file():
                self.add(cid, "P0", f"Missing required Wave A JSON: {rel}", rel, "File does not exist", owner)
                continue
            try:
                parsed[rel] = json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:
                self.add(cid, "P0", f"Invalid JSON syntax in {rel}", rel, str(exc), owner)
        self.metrics["json_valid_count"] = f"{len(parsed)}/{len(json_targets)}"
        self._finalize(cid)
        return parsed

    # -------------------------------------------------------------------------
    # WA_2: Full-Campaign Arsenal & Penetration Matrix Audit
    # -------------------------------------------------------------------------
    def run_weapons_and_penetration(self, parsed: Dict[str, dict]) -> None:
        cid = "WA_2_ARSENAL"
        wf_rel = "design/gunplay/data/weapons-full-campaign-1946-1954.json"
        pm_rel = "design/gunplay/data/penetration-matrix.json"
        if wf_rel not in parsed or pm_rel not in parsed:
            self._finalize(cid)
            return

        wf = parsed[wf_rel]
        pm = parsed[pm_rel]
        wa1 = json.loads((self.root / "design/gunplay/data/weapons-1954-hill-a1.json").read_text(encoding="utf-8"))

        expected_ids = [
            "WPN_MosinM44", "WPN_MAT49", "WPN_PPSh41", "WPN_OF37_ThuPhao", "WPN_MAS36",
            "WPN_StenMkII", "WPN_FM2429_LMG", "WPN_M1Carbine", "WPN_RubyPistol",
            "WPN_BomBaCang", "WPN_BangaloreTorpedo", "WPN_AA37mm_M1939",
        ]
        weapons = wf.get("weapons", [])
        wids = [w.get("WeaponId") for w in weapons]
        missing_ids = sorted(set(expected_ids) - set(wids))
        if len(weapons) != 12 or missing_ids:
            self.add(
                cid, "P0", "Full-campaign arsenal weapon set mismatch", wf_rel,
                f"count={len(weapons)} (expected 12), missing={missing_ids}",
                "gunplay-ballistics-designer",
            )

        req_fields = [
            "Caliber", "MuzzleVelocityMPS", "RPM", "MagCapacity", "PenetrationPower",
            "DeadzoneHipDeg", "DeadzoneAdsDeg", "SpringStiffness", "SpringDamping",
            "ReloadSec", "DiegeticCheckAction", "ChaosDestructionTag",
        ]
        all_pen_calibers = set(pm.get("calibers", [])) | set(pm.get("heavy_ordnance_calibers", [])) | {"HE_TNT_Blast"}

        zeta_report = []
        for w in weapons:
            wid = w.get("WeaponId", "UNKNOWN")
            miss = [k for k in req_fields if k not in w or w[k] in ("", None)]
            if miss:
                self.add(cid, "P0", f"{wid} missing required Wave A contract field(s)", wf_rel, f"Missing: {miss}", "gunplay-ballistics-designer")

            if int(w.get("MagCapacity", 0)) <= 0:
                self.add(cid, "P0", f"{wid} MagCapacity <= 0", wf_rel, f"MagCapacity={w.get('MagCapacity')}", "gunplay-ballistics-designer")

            is_firearm = bool(w.get("IsFirearm", True))
            mv = float(w.get("MuzzleVelocityMPS", 0.0))
            cat = w.get("WeaponCategory", "")
            if is_firearm:
                if cat == "PistolSidearm":
                    if not (250.0 <= mv <= 400.0):
                        self.add(cid, "P0", f"{wid} unrealistic pistol MuzzleVelocityMPS", wf_rel, f"mv={mv}", "gunplay-ballistics-designer")
                elif cat == "EmplacedAutocannon":
                    if not (750.0 <= mv <= 950.0):
                        self.add(cid, "P0", f"{wid} unrealistic 37mm AA MuzzleVelocityMPS", wf_rel, f"mv={mv}", "gunplay-ballistics-designer")
                else:
                    if not (350.0 <= mv <= 850.0):
                        self.add(cid, "P0", f"{wid} unrealistic small-arms MuzzleVelocityMPS", wf_rel, f"mv={mv}", "gunplay-ballistics-designer")

            kt = float(w.get("SpringStiffness", 0.0))
            ct = float(w.get("SpringDamping", 0.0))
            zt = ct / (2.0 * math.sqrt(kt)) if kt > 0 else 0.0
            if not (0.60 <= zt <= 1.05):
                self.add(
                    cid, "P0", f"{wid} translational damping ratio outside [0.60, 1.05]", wf_rel,
                    f"k={kt}, c={ct}, zeta={zt:.4f}", "gunplay-ballistics-designer",
                )
            decl_zt = w.get("DampingRatioZeta")
            if decl_zt is not None and abs(float(decl_zt) - zt) > 1e-3:
                self.add(
                    cid, "P1", f"{wid} declared DampingRatioZeta mismatch", wf_rel,
                    f"declared={decl_zt}, computed={zt:.4f}", "gunplay-ballistics-designer",
                )

            rp = w.get("RecoilProfile", {})
            kr = float(rp.get("RotSpringStiffness", 0.0))
            cr = float(rp.get("RotSpringDamping", 0.0))
            zr = cr / (2.0 * math.sqrt(kr)) if kr > 0 else 0.0
            if not (0.60 <= zr <= 1.05):
                self.add(
                    cid, "P0", f"{wid} rotational damping ratio outside [0.60, 1.05]", wf_rel,
                    f"k_r={kr}, c_r={cr}, zeta_r={zr:.4f}", "gunplay-ballistics-designer",
                )
            decl_zr = rp.get("RotDampingRatioZeta")
            if decl_zr is not None and abs(float(decl_zr) - zr) > 1e-3:
                self.add(
                    cid, "P1", f"{wid} declared RotDampingRatioZeta mismatch", wf_rel,
                    f"declared={decl_zr}, computed={zr:.4f}", "gunplay-ballistics-designer",
                )

            for lbl, kv, cv in (("trans", kt, ct), ("rot", kr, cr)):
                for dt in (0.008333, 0.05):
                    D = 1.0 - cv * dt
                    T = 2.0 - cv * dt - kv * dt * dt
                    if not (abs(D) < 1.0 and abs(T) < (1.0 + D)):
                        self.add(
                            cid, "P0", f"{wid} {lbl} spring fails Schur-Cohn stability at dt={dt}s", wf_rel,
                            f"D={D:.4f}, T={T:.4f}", "gunplay-ballistics-designer",
                        )

            hip = w.get("DeadzoneHipDeg", {})
            ads = w.get("DeadzoneAdsDeg", {})
            if not (
                float(ads.get("Yaw", 99)) < float(hip.get("Yaw", 0))
                and float(ads.get("Pitch", 99)) < float(hip.get("Pitch", 0))
                and float(ads.get("Yaw", 99)) <= 3.0
                and 8.0 <= float(hip.get("Yaw", 0)) <= 14.0
            ):
                self.add(cid, "P0", f"{wid} invalid DeadzoneHipDeg/DeadzoneAdsDeg bounds", wf_rel, f"hip={hip}, ads={ads}", "gunplay-ballistics-designer")

            if w.get("Caliber") not in all_pen_calibers:
                self.add(cid, "P0", f"{wid} caliber missing in penetration-matrix.json", wf_rel, f"Caliber={w.get('Caliber')}", "gunplay-ballistics-designer")

            zeta_report.append(f"{wid}(zT={zt:.3f}, zR={zr:.3f})")

        # Verify Hill A1 5 weapons numeric parity
        fc_map = {w["WeaponId"]: w for w in weapons}
        for w1 in wa1.get("weapons", []):
            wid = w1["WeaponId"]
            w2 = fc_map.get(wid)
            if not w2:
                continue
            for field in ("Caliber", "MuzzleVelocityMPS", "RPM", "MagCapacity", "ReloadSec", "PenetrationPower", "SpringStiffness", "SpringDamping", "KickBackCm", "FMODFireEvent"):
                if w1.get(field) != w2.get(field):
                    self.add(
                        cid, "P0", f"Hill A1 verbatim contract drift for {wid}.{field}", wf_rel,
                        f"hill_a1={w1.get(field)} vs full_campaign={w2.get(field)}", "gunplay-ballistics-designer",
                    )

        # Penetration matrix additions & preservation
        surfaces = pm.get("surfaces", {})
        for req_s in ("Wood", "ColonialBrick", "WetMudSandbag", "BunkerConcrete", "CorrugatedIron", "ColonialPlasterBrick_1946", "BarricadeTimberFurniture", "LightTankArmor_M24"):
            if req_s not in surfaces:
                self.add(cid, "P0", f"Missing required surface '{req_s}' in penetration-matrix.json", pm_rel, "Surface missing", "gunplay-ballistics-designer")

        if "LightTankArmor_M24" in surfaces:
            mp = surfaces["LightTankArmor_M24"].get("MaxPenetrationCm", {})
            for cal in pm.get("calibers", []):
                if float(mp.get(cal, 999.0)) > 0.0:
                    self.add(cid, "P0", f"LightTankArmor_M24 penetrated by infantry caliber {cal}", pm_rel, f"MaxPen={mp.get(cal)}", "gunplay-ballistics-designer")

        if "WetMudSandbag" in surfaces:
            mp = surfaces["WetMudSandbag"].get("MaxPenetrationCm", {})
            for cal in pm.get("calibers", []):
                if float(mp.get(cal, 999.0)) >= 30.0:
                    self.add(cid, "P0", f"WetMudSandbag penetrated >= 30cm by {cal}", pm_rel, f"MaxPen={mp.get(cal)}", "gunplay-ballistics-designer")

        self.metrics["wave_a_weapons_count"] = len(weapons)
        self.metrics["wave_a_weapons_zeta"] = zeta_report
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WA_3: Hanoi 1946 CQB Geometry, Cover Grounding, Breaches, Stairs & Cameras
    # -------------------------------------------------------------------------
    def run_hanoi_1946_level_audit(self, parsed: Dict[str, dict]) -> None:
        cid = "WA_3_HANOI_CQB"
        hb_rel = "design/levels/hanoi-1946-blockout.json"
        pm_rel = "design/gunplay/data/penetration-matrix.json"
        if hb_rel not in parsed:
            self._finalize(cid)
            return

        hb = parsed[hb_rel]
        pm = parsed.get(pm_rel, {})
        prims = hb.get("primitives", [])
        cover_nodes = hb.get("cover_nodes", [])
        lzones = hb.get("lighting_zones", [])
        cams = hb.get("lookdev_cameras", [])
        spawns = hb.get("spawn_and_objectives", [])

        # Count gates
        if len(prims) < 45:
            self.add(cid, "P0", f"Hanoi 1946 primitive count {len(prims)} < 45", hb_rel, f"count={len(prims)}", "battlefield-level-designer")
        if len(cover_nodes) < 16:
            self.add(cid, "P0", f"Hanoi 1946 cover_nodes count {len(cover_nodes)} < 16", hb_rel, f"count={len(cover_nodes)}", "battlefield-level-designer")
        if len(lzones) < 6:
            self.add(cid, "P0", f"Hanoi 1946 lighting_zones count {len(lzones)} < 6", hb_rel, f"count={len(lzones)}", "battlefield-level-designer")
        if len(cams) < 3:
            self.add(cid, "P0", f"Hanoi 1946 lookdev_cameras count {len(cams)} < 3", hb_rel, f"count={len(cams)}", "battlefield-level-designer")

        bmin = hb.get("bounds_cm", {}).get("min", [0, 0, 0])
        bmax = hb.get("bounds_cm", {}).get("max", [99999, 99999, 99999])
        span_x, span_y = bmax[0] - bmin[0], bmax[1] - bmin[1]
        if span_x > 14000 or span_y > 9000:
            self.add(cid, "P0", "Hanoi 1946 bounds exceed 14000x9000 cm ceiling", hb_rel, f"{span_x}x{span_y}cm", "battlefield-level-designer")

        floors = [p for p in prims if p["role"] in ("street_floor", "interior_floor")]
        low_covers = [p for p in prims if p["role"].startswith("low_cover")]
        breaches = [p for p in prims if p["role"] == "breachable_brick_wall"]
        stairs = [p for p in prims if p["role"] == "stair_step"]
        high_walls = [p for p in prims if p["role"] == "high_cover_colonial_wall"]
        shutters = [p for p in prims if p["role"] == "wooden_shutter"]

        # 3A: Low covers height [105..115] cm AND grounded gap <= 5 cm
        low_raw_ok = 0
        low_ground_fail = []
        max_low_gap = 0.0
        for p in low_covers:
            px, py, pz = p["pos"]
            sz = float(p["size"][2])
            z_bot, z_top = pz - sz * 0.5, pz + sz * 0.5
            if not (105.0 <= sz <= 115.0):
                self.add(cid, "P0", f"Hanoi low_cover height outside [105, 115] cm: {p['id']}", hb_rel, f"size.z={sz}cm", "battlefield-level-designer")
            else:
                low_raw_ok += 1

            cands = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= px <= fx1 + 20 and fy0 - 20 <= py <= fy1 + 20:
                    cands.append((abs(z_bot - fz1), f["id"], fz1))
            if not cands:
                low_ground_fail.append(f"{p['id']}(NO_FLOOR z_bot={z_bot:.1f})")
            else:
                cands.sort(key=lambda x: x[0])
                gap, fid, ftop = cands[0]
                max_low_gap = max(max_low_gap, gap)
                eff_h = z_top - ftop
                if gap > 5.0 or not (105.0 <= eff_h <= 115.0):
                    low_ground_fail.append(f"{p['id']}(z_bot={z_bot:.1f} vs {fid}.top={ftop:.1f}, gap={gap:.1f}cm, eff_h={eff_h:.1f}cm)")

        if low_ground_fail:
            self.add(
                cid, "P0", f"{len(low_ground_fail)}/{len(low_covers)} Hanoi low_cover primitives fail grounding (<=5cm) or effective height [105..115cm]",
                hb_rel, "; ".join(low_ground_fail), "battlefield-level-designer",
            )

        # 3B: Forbidden 120-145 cm floor-level wall-shoot barrier check
        for p in prims:
            role = p["role"]
            if role in ("street_floor", "interior_floor", "roof_colonial_tile", "wooden_shutter", "stair_step"):
                continue
            h = float(p["size"][2])
            if 120.0 <= h <= 145.0:
                self.add(cid, "P0", f"Forbidden 120-145 cm barrier height in Hanoi blockout: {p['id']}", hb_rel, f"size.z={h}cm, role={role}", "battlefield-level-designer")

        # 3C: Breachable brick walls >= 110 cm wide & ChaosBreachable == true & grounded
        breach_report = []
        for b in breaches:
            sx, sy, sz = b["size"]
            width = max(sx, sy)
            is_chaos = b.get("ChaosBreachable") is True
            decl_w = b.get("breach_width_cm")
            z_bot = b["pos"][2] - sz * 0.5
            breach_report.append(f"{b['id']}({width:.0f}x{sz:.0f}cm)")
            if not is_chaos:
                self.add(cid, "P0", f"breachable_brick_wall missing ChaosBreachable=true: {b['id']}", hb_rel, f"ChaosBreachable={b.get('ChaosBreachable')}", "battlefield-level-designer")
            if width < 110.0:
                self.add(cid, "P0", f"Breachable wall width < 110 cm: {b['id']}", hb_rel, f"width={width}cm < 110cm", "battlefield-level-designer")
            if decl_w is not None and abs(float(decl_w) - width) > 1e-3:
                self.add(cid, "P1", f"Breachable wall declared breach_width_cm mismatch: {b['id']}", hb_rel, f"declared={decl_w}, actual={width}", "battlefield-level-designer")
            if sz < 230.0:
                self.add(cid, "P1", f"Breachable wall height < 230 cm: {b['id']}", hb_rel, f"height={sz}cm", "battlefield-level-designer")
            cands = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= b["pos"][0] <= fx1 + 20 and fy0 - 20 <= b["pos"][1] <= fy1 + 20:
                    cands.append((abs(z_bot - fz1), f["id"], fz1))
            if not cands or min(cands)[0] > 5.0:
                self.add(cid, "P0", f"Breachable wall not grounded on floor: {b['id']}", hb_rel, f"z_bot={z_bot}, best={min(cands) if cands else None}", "battlefield-level-designer")

        # 3D: Detect ALL walkable doorways & verify BOTH raw aperture AND effective shutter-clear width >= 110 cm!
        def has_sill_or_breach_in_gap(cx: float, cy: float, cz_mid: float) -> Optional[str]:
            for obj in low_covers + breaches:
                ox0, ox1, oy0, oy1, oz0, oz1 = _get_aabb(obj)
                if ox0 - 5 <= cx <= ox1 + 5 and oy0 - 5 <= cy <= oy1 + 5 and oz0 <= cz_mid <= oz1 + 130:
                    return obj["id"]
            return None

        doorways = []
        shutter_narrowed = []
        wall_overlaps = []
        for i in range(len(high_walls)):
            a = high_walls[i]
            ax0, ax1, ay0, ay1, az0, az1 = _get_aabb(a)
            asx, asy = ax1 - ax0, ay1 - ay0
            acx, acy = a["pos"][0], a["pos"][1]
            for j in range(i + 1, len(high_walls)):
                b = high_walls[j]
                bx0, bx1, by0, by1, bz0, bz1 = _get_aabb(b)
                z_ov = min(az1, bz1) - max(az0, bz0)
                if z_ov < 180.0:
                    continue
                bsx, bsy = bx1 - bx0, by1 - by0
                bcx, bcy = b["pos"][0], b["pos"][1]
                z_lo, z_hi = max(az0, bz0), min(az1, bz1)
                z_mid = 0.5 * (z_lo + z_hi)

                if asx <= 40 and bsx <= 40 and abs(acx - bcx) <= 5:
                    g = (by0 - ay1) if ay1 <= by0 else (ay0 - by1) if by1 <= ay0 else -(min(ay1, by1) - max(ay0, by0))
                    if g < -35.0:
                        wall_overlaps.append(f"{a['id']}<->{b['id']}(ov={-g:.0f}cm)")
                    elif 10.0 <= g <= 260.0:
                        lo_y, hi_y = (ay1, by0) if ay1 <= by0 else (by1, ay0)
                        mid_y = 0.5 * (lo_y + hi_y)
                        wall_x = 0.5 * (acx + bcx)
                        if not has_sill_or_breach_in_gap(wall_x, mid_y, z_mid):
                            doorways.append((f"{a['id']}<->{b['id']}", g, "y", lo_y, hi_y, wall_x, z_lo, z_hi))
                elif asy <= 40 and bsy <= 40 and abs(acy - bcy) <= 5:
                    g = (bx0 - ax1) if ax1 <= bx0 else (ax0 - bx1) if bx1 <= ax0 else -(min(ax1, bx1) - max(ax0, bx0))
                    if g < -35.0:
                        wall_overlaps.append(f"{a['id']}<->{b['id']}(ov={-g:.0f}cm)")
                    elif 10.0 <= g <= 260.0:
                        lo_x, hi_x = (ax1, bx0) if ax1 <= bx0 else (bx1, ax0)
                        mid_x = 0.5 * (lo_x + hi_x)
                        wall_y = 0.5 * (acy + bcy)
                        if not has_sill_or_breach_in_gap(mid_x, wall_y, z_mid):
                            doorways.append((f"{a['id']}<->{b['id']}", g, "x", lo_x, hi_x, wall_y, z_lo, z_hi))

        for name, width, axis, lo, hi, fixed_coord, z_lo, z_hi in doorways:
            if width < 110.0:
                self.add(
                    cid, "P0", f"Walkable doorway raw width < 110 cm in Hanoi 1946: {name}", hb_rel,
                    f"width={width:.1f} cm < 110 cm", "battlefield-level-designer",
                )
            # Check shutter encroachment into walkable doorway corridor (within +/-65 cm perpendicular to wall)
            if axis == "x":
                eff_lo, eff_hi = lo, hi
                enc_ids = []
                for sh in shutters:
                    sh_x0, sh_x1, sh_y0, sh_y1, sh_z0, sh_z1 = _get_aabb(sh)
                    if min(sh_z1, z_hi) - max(sh_z0, z_lo) < 100.0:
                        continue
                    if sh_y1 < fixed_coord - 65.0 or sh_y0 > fixed_coord + 65.0:
                        continue
                    if sh_x1 > eff_lo + 1.0 and sh_x0 < eff_hi - 1.0:
                        mid_gap = 0.5 * (lo + hi)
                        if sh["pos"][0] < mid_gap:
                            eff_lo = max(eff_lo, sh_x1)
                        else:
                            eff_hi = min(eff_hi, sh_x0)
                        enc_ids.append(sh["id"])
                eff_w = eff_hi - eff_lo
                if enc_ids and eff_w < 110.0:
                    shutter_narrowed.append(f"{name}: raw={width:.0f}cm -> shutter-clear={eff_w:.1f}cm via {enc_ids}")

        if shutter_narrowed:
            self.add(
                cid, "P0",
                f"{len(shutter_narrowed)} walkable 2F balcony doorways narrowed below 110 cm by inward-swinging wooden_shutter geometry",
                hb_rel,
                "; ".join(shutter_narrowed) + " — hinge shutters outward against adjacent brick piers so clear passage stays >= 115 cm and shutters do not clip into brick piers.",
                "battlefield-level-designer",
            )

        if wall_overlaps:
            self.add(cid, "P1", "Coplanar high_cover_colonial_wall overlap detected", hb_rel, "; ".join(wall_overlaps), "battlefield-level-designer")

        # 3E: Stair Geometry & NavMesh Walkable Floor BFS
        max_stair_rise = 0.0
        for st in stairs:
            rise = float(st.get("step_rise_cm", 99))
            max_stair_rise = max(max_stair_rise, rise)
            if rise > 40.0:
                self.add(cid, "P0", f"Stair step rise > 40 cm: {st['id']}", hb_rel, f"step_rise_cm={rise}", "battlefield-level-designer")
            w_st = float(st["size"][1])
            if w_st < 110.0:
                self.add(cid, "P0", f"Stair width < 110 cm: {st['id']}", hb_rel, f"width={w_st}cm", "battlefield-level-designer")

        walkables = floors + stairs
        w_aabbs = {p["id"]: _get_aabb(p) for p in walkables}
        adj: Dict[str, List[Tuple[str, float]]] = {p["id"]: [] for p in walkables}

        def xy_contact(a, b, tol=25.0) -> bool:
            ox = min(a[1], b[1]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[2], b[2])
            if ox < -tol or oy < -tol:
                return False
            return (ox >= 45.0 and oy >= -tol) or (oy >= 45.0 and ox >= -tol)

        for i in range(len(walkables)):
            pa = walkables[i]
            ba = w_aabbs[pa["id"]]
            for j in range(i + 1, len(walkables)):
                pb = walkables[j]
                bb = w_aabbs[pb["id"]]
                if xy_contact(ba, bb):
                    dz = abs(bb[5] - ba[5])
                    if dz <= 46.0:
                        adj[pa["id"]].append((pb["id"], dz))
                        adj[pb["id"]].append((pa["id"], dz))

        visited: Set[str] = set()
        start_slab = "HN_Boulevard_Roadway"
        max_bfs_step = 0.0
        if start_slab in adj:
            q = deque([start_slab])
            visited.add(start_slab)
            while q:
                curr = q.popleft()
                for nxt, dz in adj[curr]:
                    if nxt not in visited:
                        visited.add(nxt)
                        max_bfs_step = max(max_bfs_step, dz)
                        q.append(nxt)

        unreachable_walk = sorted(set(w_aabbs.keys()) - visited)
        if unreachable_walk:
            self.add(
                cid, "P0", f"{len(unreachable_walk)} Hanoi floor/stair slabs unreachable from Boulevard via <= 46cm NavMesh steps",
                hb_rel, f"Unreachable: {unreachable_walk}", "battlefield-level-designer",
            )

        # Stairwell headroom check
        headroom_fails = []
        ceilings = [p for p in prims if p["role"] in ("interior_floor", "roof_colonial_tile")]
        for st in stairs:
            _, _, _, _, _, sz1 = _get_aabb(st)
            scx, scy = st["pos"][0], st["pos"][1]
            for cl in ceilings:
                cx0, cx1, cy0, cy1, cz0, _ = _get_aabb(cl)
                if cx0 + 5 < scx < cx1 - 5 and cy0 + 5 < scy < cy1 - 5 and cz0 > sz1 - 10:
                    headroom = cz0 - sz1
                    if headroom < 180.0:
                        headroom_fails.append(f"{st['id']}(top={sz1:.0f}) under {cl['id']}(bot={cz0:.0f}) headroom={headroom:.0f}cm")
        if headroom_fails:
            self.add(cid, "P0", "Stairwell headroom < 180 cm", hb_rel, "; ".join(headroom_fails), "battlefield-level-designer")

        # 3F: Cover Nodes grounding <= 5cm & R=34cm capsule clearance
        lz_ids = {z["id"] for z in lzones}
        ungrounded_cn = []
        clipped_cn = []
        invalid_lz_cn = []
        non_floor_solids = [p for p in prims if p["role"] not in ("street_floor", "interior_floor", "roof_colonial_tile")]
        for cn in cover_nodes:
            cx, cy, cz = cn["pos"]
            if cn.get("zone_id") not in lz_ids:
                invalid_lz_cn.append(f"{cn['id']}->{cn.get('zone_id')}")
            cands = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= cx <= fx1 + 20 and fy0 - 20 <= cy <= fy1 + 20:
                    cands.append((abs(cz - fz1), f["id"], fz1))
            if not cands or min(cands)[0] > 5.0:
                ungrounded_cn.append(f"{cn['id']}(z={cz}, best={min(cands) if cands else None})")
            for sp in non_floor_solids:
                pz0, pz1 = sp["pos"][2] - sp["size"][2] * 0.5, sp["pos"][2] + sp["size"][2] * 0.5
                if pz1 <= cz + 5.0 or pz0 >= cz + 175.0:
                    continue
                if _dist_pt_to_obb_xy((cx, cy), sp) < 34.0:
                    clipped_cn.append(f"{cn['id']} clashes with {sp['id']}")

        if ungrounded_cn:
            self.add(cid, "P0", f"{len(ungrounded_cn)} Hanoi cover_nodes ungrounded (>5cm gap)", hb_rel, "; ".join(ungrounded_cn), "battlefield-level-designer")
        if clipped_cn:
            self.add(cid, "P0", f"{len(clipped_cn)} Hanoi cover_nodes violate R=34cm capsule clearance", hb_rel, "; ".join(clipped_cn), "battlefield-level-designer")
        if invalid_lz_cn:
            self.add(cid, "P1", "Hanoi cover_nodes reference unknown lighting_zone IDs", hb_rel, "; ".join(invalid_lz_cn), "battlefield-level-designer")

        # 3G: Look-Dev Cameras (exact 142cm AGL, not inside geometry, unobstructed ray to target)
        cam_summaries = []
        for cam in cams:
            cid_name = cam["id"]
            pos = tuple(float(v) for v in cam["pos"])
            tgt = tuple(float(v) for v in cam["target"])

            floor_cands = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= pos[0] <= fx1 + 20 and fy0 - 20 <= pos[1] <= fy1 + 20:
                    floor_cands.append((abs((pos[2] - 142.0) - fz1), f["id"], fz1))
            actual_agl = (pos[2] - min(floor_cands)[2]) if floor_cands else -999.0
            if abs(actual_agl - 142.0) > 2.0:
                self.add(cid, "P0", f"Hanoi lookdev camera {cid_name} AGL != 142 cm", hb_rel, f"actual_agl={actual_agl:.1f}cm", "battlefield-level-designer")

            inside = [p["id"] for p in prims if _point_in_obb(pos, p)]
            if inside:
                self.add(cid, "P0", f"Hanoi lookdev camera {cid_name} inside solid geometry", hb_rel, f"pos={pos} inside {inside}", "battlefield-level-designer")

            # Identify primitives containing the target point (hitting the intended target face is NOT an obstruction!)
            target_prims = {p["id"] for p in prims if _point_in_obb(tgt, p, pad=5.0)}
            blocking_hits = []
            for p in prims:
                if p["id"] in target_prims:
                    continue
                t_hit = _segment_intersects_obb(pos, tgt, p, 0.005, 0.96)
                if t_hit is not None:
                    blocking_hits.append(f"{p['id']}(t={t_hit:.3f})")
            if blocking_hits:
                self.add(
                    cid, "P1", f"Hanoi lookdev camera {cid_name} center ray obstructed by geometry", hb_rel,
                    f"pos={pos} -> tgt={tgt} hit {blocking_hits}", "battlefield-level-designer",
                )
            cam_summaries.append(f"{cid_name}(AGL={actual_agl:.0f}cm, {'CLEAR' if not blocking_hits else blocking_hits})")

        # 3H: Spawns & objectives grounding
        for sp_obj in spawns:
            sx, sy, sz = sp_obj["pos"]
            floor_cands = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= sx <= fx1 + 20 and fy0 - 20 <= sy <= fy1 + 20:
                    floor_cands.append((abs(sz - fz1), f["id"], fz1))
            if not floor_cands or min(floor_cands)[0] > 5.0:
                self.add(cid, "P1", f"Hanoi spawn/objective ungrounded: {sp_obj['id']}", hb_rel, f"pos={sp_obj['pos']}", "battlefield-level-designer")

        # 3I: Material tag parity against penetration-matrix.json (P0 — matches M1 P0-04 standard!)
        hanoi_mat_tags = sorted({p["material_tag"] for p in prims})
        pen_handled = set(pm.get("surfaces", {}).keys()) | set(pm.get("prop_material_tag_mapping", {}).keys())
        unhandled_hanoi_tags = [t for t in hanoi_mat_tags if t not in pen_handled]
        if unhandled_hanoi_tags:
            tag_counts = {t: sum(1 for p in prims if p["material_tag"] == t) for t in unhandled_hanoi_tags}
            self.add(
                cid, "P0", "Hanoi 1946 blockout material_tags unhandled in penetration-matrix.json",
                f"{hb_rel} <-> {pm_rel}",
                f"Unhandled material_tags in hanoi-1946-blockout.json: {tag_counts} (including hero Armored Car 'Armor_Steel'!). "
                f"Align hanoi-1946-blockout.json to use Light_Tank_Armor_M24 / Colonial_Plaster_Brick_1946 / Barricade_Timber_Furniture AND map Cobble_Wet, Colonial_Stone, Colonial_Tile, Armor_Steel in penetration-matrix.json prop_material_tag_mapping.",
                "battlefield-level-designer + gunplay-ballistics-designer",
            )

        # 3J: Lighting zones EV range
        evs = [float(z["target_ev100"]) for z in lzones]
        if min(evs) > -2.0 or max(evs) < 4.0:
            self.add(cid, "P1", "Hanoi lighting_zones EV range does not span -2.0 to +4.0", hb_rel, f"min={min(evs)}, max={max(evs)}", "battlefield-level-designer")

        self.metrics["hanoi_primitives"] = len(prims)
        self.metrics["hanoi_low_covers"] = f"raw={low_raw_ok}/{len(low_covers)}, grounded={len(low_covers)-len(low_ground_fail)}/{len(low_covers)} (max_gap={max_low_gap:.1f}cm)"
        self.metrics["hanoi_breaches"] = breach_report
        self.metrics["hanoi_doorways_raw"] = [f"{n}({w:.0f}cm)" for n, w, *_ in doorways]
        self.metrics["hanoi_shutter_narrowed"] = shutter_narrowed
        self.metrics["hanoi_navmesh_bfs"] = f"{len(visited)}/{len(walkables)} slabs reachable (max_stair_rise={max_stair_rise:.0f}cm, max_bfs_step={max_bfs_step:.0f}cm)"
        self.metrics["hanoi_cover_nodes"] = f"{len(cover_nodes)-len(ungrounded_cn)-len(clipped_cn)}/{len(cover_nodes)} grounded & capsule-clear"
        self.metrics["hanoi_cameras"] = cam_summaries
        self.metrics["hanoi_material_tags"] = hanoi_mat_tags
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WA_4: Cross-Document Continuity & Motion Sickness Gate
    # -------------------------------------------------------------------------
    def run_cross_doc_and_comfort(self) -> None:
        cid = "WA_4_CONTINUITY"
        vis_rel = "design/vision/02-full-campaign-12-chapters.md"
        nar_rel = "design/narrative/four-protagonists-1946-1954.md"
        lvl_rel = "design/levels/02-hanoi-1946-cqb-layout.md"
        vis_txt = (self.root / vis_rel).read_text(encoding="utf-8")
        nar_txt = (self.root / nar_rel).read_text(encoding="utf-8")
        lvl_txt = (self.root / lvl_rel).read_text(encoding="utf-8")

        # 4A: 4 Canonical Protagonist Parity across Vision vs Narrative
        canonical_protags = [
            ("Trần Minh Khải", r"Tr[ầa]n\s+Minh\s+Kh[ảa]i"),
            ("Lê Quốc Bảo", r"L[êe]\s+Qu[ốo]c\s+B[ảa]o"),
            ("Nguyễn Văn Hòa", r"Nguy[ễe]n\s+V[ăa]n\s+H[òo]a"),
            ("Võ Thành Sơn", r"V[õo]\s+Th[àa]nh\s+S[ơo]n"),
        ]
        missing_in_vis = [name for name, pat in canonical_protags if not re.search(pat, vis_txt, re.IGNORECASE)]
        missing_in_nar = [name for name, pat in canonical_protags if not re.search(pat, nar_txt, re.IGNORECASE)]
        if missing_in_vis:
            self.add(
                cid, "P1", "Protagonist roster contradiction between Vision 12-Chapter doc and Narrative 4-Protagonists bible",
                vis_rel,
                f"Missing canonical Wave A protagonists in {vis_rel}: {missing_in_vis} "
                f"(uses conflicting names 'Lê Hữu Sơn' & 'Vũ Quang Hưng' instead of Lê Quốc Bảo, Nguyễn Văn Hòa, Võ Thành Sơn).",
                "fps-game-director",
            )
        if missing_in_nar:
            self.add(cid, "P0", "Missing canonical protagonist(s) in Narrative bible", nar_rel, f"Missing: {missing_in_nar}", "historical-narrative-director")

        # 4B: 24 New Callout IDs in four-protagonists-1946-1954.md
        expected_locs = (
            [f"LOC_VI_HN46_{i:02d}" for i in range(1, 13)]
            + [f"LOC_FR_HN46_{i:02d}" for i in range(1, 7)]
            + [f"LOC_VI_AA54_{i:02d}" for i in range(1, 7)]
        )
        missing_locs = [loc for loc in expected_locs if loc not in nar_txt]
        if missing_locs:
            self.add(cid, "P0", "Missing Wave A campaign callout LOC_ID(s)", nar_rel, f"Missing: {missing_locs}", "historical-narrative-director")

        # 4C: Motion Sickness 5 Comfort Toggles in 02-full-campaign-12-chapters.md
        comfort_pats = {
            "CameraStabilityMode": r"CameraStabilityMode",
            "FisheyeDistortion": r"FisheyeDistortion(?:Strength)?",
            "FieldOfViewDeg": r"FieldOfViewDeg",
            "TinnitusSafeFilter": r"TinnitusSafeFilter",
            "DirectionalSubtitles": r"DirectionalSubtitles",
        }
        missing_comfort = [k for k, pat in comfort_pats.items() if not re.search(pat, vis_txt)]
        if missing_comfort:
            self.add(cid, "P0", "Missing mandatory Motion Sickness comfort setting(s) in 12-chapter vision doc", vis_rel, f"Missing: {missing_comfort}", "fps-game-director")

        # 4D: Hanoi PoC footprint parity between Vision doc and Level blockout
        if re.search(r"45\s*m\s*[×x]\s*35\s*m", vis_txt) and re.search(r"76\s*m\s*[×x]\s*56\s*m", lvl_txt):
            self.add(
                cid, "P1", "Hanoi 1946 PoC footprint dimension conflict between Vision doc (45x35m) and Level blockout (76x56m)",
                vis_rel,
                f"{vis_rel} specifies Ch1 Hanoi PoC as '~45 m × 35 m' (lines 108/249/281) whereas {lvl_rel} & hanoi-1946-blockout.json built '76 m × 56 m' (7,600 x 5,600 cm).",
                "fps-game-director",
            )

        # 4E: Chapter numbering alignment check in four-protagonists-1946-1954.md vs 12-Chapter Master Campaign
        if "Chapter V — Hill A1" in nar_txt or "Chapter III-B" in nar_txt:
            self.add(
                cid, "P1", "Chapter numbering & Year-1 scope mismatch in four-protagonists-1946-1954.md vs 12-Chapter Master Campaign",
                nar_rel,
                "Uses legacy Roman labels ('Chapter I-B', 'Chapter III-B', 'Chapter IV-A/B', 'Chapter V — Hill A1') instead of canonical Ch1..Ch12 (Ch1-2 Hanoi, Ch3 Highway 4, Ch4 Dong Khe, Ch6 Haul/Him Lam, Ch8 37mm AA, Ch9 Nam Rom, Ch11 Hill A1), and states Year-1 builds ONLY Hill A1 while Vision includes Ch1 Hanoi 1946 CQB PoC.",
                "historical-narrative-director",
            )

        # 4F: Non-canonical WeaponId references in Narrative Section 7
        bad_wpn_ids = [
            f"{bad} -> {canon}"
            for bad, canon in (("WPN_BocPhaOng", "WPN_BangaloreTorpedo"), ("WPN_37mm_M1939", "WPN_AA37mm_M1939"))
            if bad in nar_txt
        ]
        if bad_wpn_ids:
            self.add(
                cid, "P1", "Non-canonical WeaponId names in four-protagonists-1946-1954.md Section 7 handoff",
                nar_rel,
                f"Mismatched IDs vs weapons-full-campaign-1946-1954.json: {', '.join(bad_wpn_ids)}.",
                "historical-narrative-director",
            )

        # 4G: Hanoi wall-breach aperture height drift in Narrative Section 7 (110x160cm crouch hole vs 125x240cm standing breach)
        if re.search(r"110\s*[×x]\s*160\s*cm", nar_txt):
            self.add(
                cid, "P1", "Hanoi wall-breach aperture dimension conflict in four-protagonists-1946-1954.md Section 7 (110x160cm vs 125x240cm)",
                nar_rel,
                "Section 7 cites '110 x 160 cm' crouch holes whereas hanoi-1946-blockout.json & 02-hanoi-1946-cqb-layout.md lock '125 x 240 cm' standing-passable breaches (required for NavMesh AgentHeight=180cm).",
                "historical-narrative-director",
            )

        # 4H: Minor arithmetic typo in 02-hanoi-1946-cqb-layout.md line 166
        if "+31 cm` camera" in lvl_txt:
            self.add(
                cid, "P2", "Minor camera clearance arithmetic typo in 02-hanoi-1946-cqb-layout.md",
                lvl_rel, "Line 166 says '+31 cm camera' instead of '+32 cm' (142 - 110 = 32 cm, matching hanoi-1946-blockout.json line 353).",
                "battlefield-level-designer",
            )

        self.metrics["wave_a_callouts_found"] = f"{len(expected_locs) - len(missing_locs)}/{len(expected_locs)}"
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WA_5: STRICT Commercial IP / Trademark & $0.00 Zero-Cost Gate
    # -------------------------------------------------------------------------
    def run_ip_and_zero_cost(self) -> None:
        cid = "WA_5_IP_COST"
        trademark_literal = "7" + "554"
        forbidden_chars = [
            r"Ho[àa]ng\s+[ĐD][ăa]ng\s+B[ìi]nh",
            r"L[ưu]u\s+Tr[ọo]ng\s+H[àa]",
            r"Nguy[ễe]n\s+Th[ếe]\s+Vinh",
            r"Ho[àa]ng\s+[ĐD][ăa]ng\s+An",
            r"\bEmobi\b",
            r"\bHiker\s+Games\b",
        ]
        paid_tools_re = re.compile(
            r"\b(Boom Library|Pro Sound Effects|Soundly Pro|Substance Painter|Substance Designer|"
            r"Autodesk Maya|3ds Max|ZBrush|Marvelous Designer|Adobe Photoshop|Upgrade to Paid Plan)\b",
            re.IGNORECASE,
        )
        neg_ctx_re = re.compile(
            r"(prohibit|forbid|never|zero|no\s+|without|not\s+|c[ấa]m|kh[ôo]ng|tuy[ệe]t\s+[đd][ốo]i|tr[áa]nh|veto)",
            re.IGNORECASE,
        )

        owner_map = {
            "design/vision/02-full-campaign-12-chapters.md": "fps-game-director",
            "design/narrative/four-protagonists-1946-1954.md": "historical-narrative-director",
            "design/gunplay/data/weapons-full-campaign-1946-1954.json": "gunplay-ballistics-designer",
            "design/gunplay/data/penetration-matrix.json": "gunplay-ballistics-designer",
            "design/levels/02-hanoi-1946-cqb-layout.md": "battlefield-level-designer",
            "design/levels/hanoi-1946-blockout.json": "battlefield-level-designer",
            "production/loop-state.json": "project54-cloud-producer",
        }

        scanned = 0
        for rel in WAVE_A_FILES:
            p = self.root / rel
            if not p.is_file():
                continue
            scanned += 1
            owner = owner_map.get(rel, "project54-cloud-producer")
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            for idx, line in enumerate(lines, start=1):
                if trademark_literal in line:
                    self.add(
                        cid, "P0", f"Forbidden literal trademark string in {rel}:{idx}",
                        rel, f"Line {idx}: {line.strip()}", owner,
                    )
                for pat in forbidden_chars:
                    if re.search(pat, line, re.IGNORECASE):
                        self.add(
                            cid, "P0", f"Forbidden copyrighted character/studio string in {rel}:{idx}",
                            rel, f"Line {idx}: {line.strip()}", owner,
                        )
                m = paid_tools_re.search(line)
                if m and not neg_ctx_re.search(line):
                    self.add(
                        cid, "P0", f"Paid software/cloud recommendation in {rel}:{idx}",
                        rel, f"Matched '{m.group(0)}' on line {idx}: {line.strip()}", owner,
                    )

        self.metrics["wave_a_ip_cost_files_scanned"] = scanned
        self._finalize(cid)

    def run_all(self) -> int:
        self.run_baseline_validator()
        parsed = self.run_json_validity()
        self.run_weapons_and_penetration(parsed)
        self.run_hanoi_1946_level_audit(parsed)
        self.run_cross_doc_and_comfort()
        self.run_ip_and_zero_cost()

        p0s = [f for f in self.findings if f.severity == "P0"]
        p1s = [f for f in self.findings if f.severity == "P1"]
        p2s = [f for f in self.findings if f.severity == "P2"]

        print("=" * 90)
        print("PROJECT: 54 — WAVE A AUTOMATED ADVERSARIAL CONTRACT VALIDATOR")
        print("=" * 90)
        for k, st in self.check_status.items():
            print(f"  [{k:16s}] {st}")
        print("-" * 90)
        for mk, mv in self.metrics.items():
            print(f"  {mk:28s}: {mv}")
        print("-" * 90)
        print(f"  Findings -> P0: {len(p0s)} | P1: {len(p1s)} | P2: {len(p2s)} | Total P0+P1: {len(p0s) + len(p1s)}")
        print("-" * 90)

        for label, bucket in (("P0 BLOCKERS", p0s), ("P1 MAJOR", p1s), ("P2 MINOR", p2s)):
            if not bucket:
                continue
            print(f"\n### {label} ({len(bucket)})")
            for i, f in enumerate(bucket, start=1):
                print(f"  {i}. [{f.check_id}] {f.title}")
                print(f"     File  : {f.file_path}")
                print(f"     Owner : {f.owner}")
                print(f"     Detail: {f.detail}")

        print("\n" + "=" * 90)
        if p0s or p1s:
            print("VERDICT: HOLD (Fix P0/P1s First)")
            print("=" * 90)
            return 1
        print("VERDICT: PASS")
        print("=" * 90)
        return 0


def main() -> int:
    return WaveAAuditor(REPO_ROOT).run_all()


if __name__ == "__main__":
    sys.exit(main())
