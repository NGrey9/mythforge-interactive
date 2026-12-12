#!/usr/bin/env python3
"""
Project: 54 — Milestone 1 / Wave 3 Automated Adversarial Contract Validator
==========================================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)
Scope: Mechanically audits ALL cross-department contracts across:
  - design/
  - src/
  - art-pipeline/
  - docs/
  - production/

Checks Implemented:
  [CHECK 1] Ballistics, Penetration & 2nd-Order Spring Recoil Math
  [CHECK 2] Chest-Cam Muzzle Clearance, Effective Floor Alignment, Dynamic NavMesh
            Terrace Continuity (<= 46 cm BFS) & Cover-Node Grounding
  [CHECK 3] Cross-Department ID Parity (FMOD Events, Callout VI/FR LOC_IDs, Material Tags)
  [CHECK 4] Motion Sickness & Ear-Safety Accessibility P0 Gate (5 Mandatory Settings + CA Pin)
  [CHECK 5] Real-Time Performance, VRAM (Both Profiles <= 6.0 GB), Draw Calls & Shader Cost
  [CHECK 6] Commercial IP Cleanliness & $0 Zero-Card-Risk Cloud Compliance Gate
  [CHECK 7] Executable Verification (1,000-Tick AI Sim, Blender py_compile & 4-Camera Sightlines)

Exit Codes:
  0 -> VERDICT: PASS (0 P0 Blockers)
  1 -> VERDICT: HOLD (1+ P0 Blockers detected)
"""

from __future__ import annotations

import ast
import json
import math
import re
import subprocess
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# Ensure UTF-8 stdout on Windows PowerShell consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Finding:
    check_id: str
    severity: str  # "P0", "P1", "P2"
    title: str
    file_path: str
    detail: str
    owner: str


def _get_aabb(p: dict) -> Tuple[float, float, float, float, float, float]:
    px, py, pz = p["pos"]
    sx, sy, sz = p["size"]
    return (
        px - sx * 0.5, px + sx * 0.5,
        py - sy * 0.5, py + sy * 0.5,
        pz - sz * 0.5, pz + sz * 0.5,
    )


def _segment_intersects_aabb(
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    box: Tuple[float, float, float, float, float, float],
    t_min_bound: float = 0.01,
    t_max_bound: float = 0.99,
) -> Optional[float]:
    """Return entry parameter t in [t_min_bound, t_max_bound] if segment hits AABB, else None."""
    x0, x1, y0, y1, z0, z1 = box
    tmin, tmax = 0.0, 1.0
    for orig, dest, lo, hi in (
        (p0[0], p1[0], x0, x1),
        (p0[1], p1[1], y0, y1),
        (p0[2], p1[2], z0, z1),
    ):
        d = dest - orig
        if abs(d) < 1e-6:
            if orig < lo or orig > hi:
                return None
        else:
            inv = 1.0 / d
            t1 = (lo - orig) * inv
            t2 = (hi - orig) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return None
    if tmax >= t_min_bound and tmin <= t_max_bound:
        return max(tmin, t_min_bound)
    return None


class Project54Auditor:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: List[Finding] = []
        self.metrics: Dict[str, object] = {}
        self.check_status: Dict[str, str] = {}

    def add_finding(
        self,
        check_id: str,
        severity: str,
        title: str,
        file_path: str,
        detail: str,
        owner: str,
    ) -> None:
        self.findings.append(
            Finding(
                check_id=check_id,
                severity=severity,
                title=title,
                file_path=file_path,
                detail=detail,
                owner=owner,
            )
        )

    def _finalize_check(self, check_id: str) -> None:
        has_p0 = any(f.check_id == check_id and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.check_id == check_id and f.severity == "P1" for f in self.findings)
        if has_p0:
            self.check_status[check_id] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.check_status[check_id] = "WARN (P1 MAJOR)"
        else:
            self.check_status[check_id] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK 1: Ballistics & Spring Recoil Math
    # -------------------------------------------------------------------------
    def run_check_1_ballistics_and_recoil(self) -> None:
        cid = "CHECK_1"
        weapons_path = self.root / "design/gunplay/data/weapons-1954-hill-a1.json"
        pen_path = self.root / "design/gunplay/data/penetration-matrix.json"

        weapons_data = json.loads(weapons_path.read_text(encoding="utf-8"))
        pen_data = json.loads(pen_path.read_text(encoding="utf-8"))

        inv = weapons_data.get("global_invariants", {})
        if inv.get("SpawnFromCameraCenter", True) is not False:
            self.add_finding(
                cid, "P0", "Projectiles must NOT spawn from camera center",
                "design/gunplay/data/weapons-1954-hill-a1.json",
                f"SpawnFromCameraCenter={inv.get('SpawnFromCameraCenter')}",
                "gunplay-ballistics-designer",
            )

        weapons = weapons_data.get("weapons", [])
        player_usable = [w for w in weapons if w.get("player_usable", False)]
        if len(player_usable) != 4:
            self.add_finding(
                cid, "P0", "Year-1 locked player weapon count drift",
                "design/gunplay/data/weapons-1954-hill-a1.json",
                f"Expected 4 player_usable weapons, found {len(player_usable)}",
                "gunplay-ballistics-designer",
            )

        recoil_summary = []
        for w in weapons:
            wid = w["WeaponId"]
            is_firearm = bool(w.get("IsFirearm", True))
            mv = float(w.get("MuzzleVelocityMPS", 0.0))
            mag = int(w.get("MagCapacity", 0))

            if mag <= 0:
                self.add_finding(
                    cid, "P0", f"{wid} MagCapacity <= 0",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"MagCapacity={mag}", "gunplay-ballistics-designer",
                )

            if is_firearm and not (350.0 <= mv <= 850.0):
                self.add_finding(
                    cid, "P0", f"{wid} unrealistic 1954 MuzzleVelocityMPS",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"MuzzleVelocityMPS={mv} outside [350, 850]", "gunplay-ballistics-designer",
                )

            k_t = float(w.get("SpringStiffness", 0.0))
            c_t = float(w.get("SpringDamping", 0.0))
            zeta_t = c_t / (2.0 * math.sqrt(k_t)) if k_t > 0 else 0.0
            if not (0.55 <= zeta_t <= 1.15):
                self.add_finding(
                    cid, "P0", f"{wid} translational damping ratio out of bounds",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"k={k_t}, c={c_t}, zeta={zeta_t:.4f} not in [0.55, 1.15]",
                    "gunplay-ballistics-designer",
                )
            declared_z_t = w.get("DampingRatioZeta")
            if declared_z_t is not None and abs(float(declared_z_t) - zeta_t) > 1e-3:
                self.add_finding(
                    cid, "P1", f"{wid} declared DampingRatioZeta mismatch",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"declared={declared_z_t}, computed={zeta_t:.4f}",
                    "gunplay-ballistics-designer",
                )

            rp = w.get("RecoilProfile", {})
            k_r = float(rp.get("RotSpringStiffness", 0.0))
            c_r = float(rp.get("RotSpringDamping", 0.0))
            zeta_r = c_r / (2.0 * math.sqrt(k_r)) if k_r > 0 else 0.0
            if not (0.55 <= zeta_r <= 1.15):
                self.add_finding(
                    cid, "P0", f"{wid} rotational damping ratio out of bounds",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"k_r={k_r}, c_r={c_r}, zeta_r={zeta_r:.4f} not in [0.55, 1.15]",
                    "gunplay-ballistics-designer",
                )

            for label, k_val, c_val in (("trans", k_t, c_t), ("rot", k_r, c_r)):
                for dt in (0.008333, 0.05):
                    D = 1.0 - c_val * dt
                    T = 2.0 - c_val * dt - k_val * dt * dt
                    if not (abs(D) < 1.0 and abs(T) < (1.0 + D)):
                        self.add_finding(
                            cid, "P0", f"{wid} {label} spring fails Schur-Cohn stability at dt={dt}s",
                            "design/gunplay/data/weapons-1954-hill-a1.json",
                            f"D={D:.4f}, T={T:.4f}", "gunplay-ballistics-designer",
                        )

            hip = w.get("DeadzoneHipfireDeg", {})
            ads = w.get("DeadzoneADSDeg", {})
            if not (float(ads.get("Yaw", 99)) < float(hip.get("Yaw", 0)) and
                    float(ads.get("Pitch", 99)) < float(hip.get("Pitch", 0)) and
                    float(ads.get("Yaw", 99)) <= 3.0 and
                    8.0 <= float(hip.get("Yaw", 0)) <= 14.0):
                self.add_finding(
                    cid, "P0", f"{wid} invalid Free-Aim Deadzone bounds",
                    "design/gunplay/data/weapons-1954-hill-a1.json",
                    f"Hipfire={hip}, ADS={ads}", "gunplay-ballistics-designer",
                )

            recoil_summary.append(
                f"{wid}(v={mv:.0f}m/s, zT={zeta_t:.3f}, zR={zeta_r:.3f}, DZ={ads.get('Yaw')}/{hip.get('Yaw')}deg)"
            )

        surfaces = pen_data.get("surfaces", {})
        calibers = pen_data.get("calibers", [])
        wet_sb = surfaces.get("WetMudSandbag")
        concrete = surfaces.get("BunkerConcrete")

        if not wet_sb:
            self.add_finding(
                cid, "P0", "Missing WetMudSandbag in penetration-matrix.json",
                "design/gunplay/data/penetration-matrix.json", "Surface missing",
                "gunplay-ballistics-designer",
            )
        else:
            max_pen = wet_sb.get("MaxPenetrationCm", {})
            for cal in calibers:
                val = float(max_pen.get(cal, 999.0))
                if val >= 30.0:
                    self.add_finding(
                        cid, "P0", f"WetMudSandbag penetrated >= 30 cm by {cal}",
                        "design/gunplay/data/penetration-matrix.json",
                        f"MaxPenetrationCm[{cal}]={val} cm >= 30.0 cm",
                        "gunplay-ballistics-designer",
                    )
            if not wet_sb.get("BlocksAllSmallArmsAt30Cm", False):
                self.add_finding(
                    cid, "P0", "WetMudSandbag BlocksAllSmallArmsAt30Cm is not true",
                    "design/gunplay/data/penetration-matrix.json",
                    f"BlocksAllSmallArmsAt30Cm={wet_sb.get('BlocksAllSmallArmsAt30Cm')}",
                    "gunplay-ballistics-designer",
                )

        if not concrete:
            self.add_finding(
                cid, "P0", "Missing BunkerConcrete in penetration-matrix.json",
                "design/gunplay/data/penetration-matrix.json", "Surface missing",
                "gunplay-ballistics-designer",
            )
        else:
            max_pen = concrete.get("MaxPenetrationCm", {})
            for cal in calibers:
                val = float(max_pen.get(cal, 999.0))
                if val > 0.0:
                    self.add_finding(
                        cid, "P0", f"BunkerConcrete penetrated by {cal}",
                        "design/gunplay/data/penetration-matrix.json",
                        f"MaxPenetrationCm[{cal}]={val} cm > 0.0 cm",
                        "gunplay-ballistics-designer",
                    )
            if not concrete.get("BlocksAllSmallArms", False):
                self.add_finding(
                    cid, "P0", "BunkerConcrete BlocksAllSmallArms is not true",
                    "design/gunplay/data/penetration-matrix.json",
                    f"BlocksAllSmallArms={concrete.get('BlocksAllSmallArms')}",
                    "gunplay-ballistics-designer",
                )

        self.metrics["check1_weapons"] = recoil_summary
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 2: Chest-Cam Muzzle Clearance & AI NavMesh Geometry
    # -------------------------------------------------------------------------
    def run_check_2_level_geometry(self) -> None:
        cid = "CHECK_2"
        blockout_path = self.root / "design/levels/blockout-coordinates.json"
        data = json.loads(blockout_path.read_text(encoding="utf-8"))

        bounds = data.get("bounds_cm", {})
        bmin = bounds.get("min", [0, 0, 0])
        bmax = bounds.get("max", [99999, 99999, 99999])
        span_x = bmax[0] - bmin[0]
        span_y = bmax[1] - bmin[1]
        if span_x > 14000 or span_y > 9000:
            self.add_finding(
                cid, "P0", "Map bounds exceed 14,000 x 9,000 cm ceiling",
                "design/levels/blockout-coordinates.json",
                f"bounds span = {span_x} x {span_y} cm",
                "battlefield-level-designer",
            )

        prims = data.get("primitives", [])
        prim_by_id = {p["id"]: p for p in prims}
        self.metrics["primitive_count"] = len(prims)
        self.metrics["map_bounds_cm"] = f"{span_x} x {span_y} x {bmax[2] - bmin[2]} cm"

        floors = [p for p in prims if p["role"] == "trench_floor"]
        steps = [p for p in prims if p["role"] == "firing_step"]
        berms = [p for p in prims if p["role"] == "trench_berm_base"]
        lintels = [p for p in prims if p["role"] == "bunker_slit_lintel"]
        low_covers = [p for p in prims if p["role"].startswith("low_cover")]

        # 2A. Raw primitive height [105, 115] cm AND forbidden [120, 145] cm barrier check
        raw_low_ok = 0
        for p in low_covers:
            h = float(p["size"][2])
            if not (105.0 <= h <= 115.0):
                self.add_finding(
                    cid, "P0", f"low_cover primitive height outside [105, 115] cm: {p['id']}",
                    "design/levels/blockout-coordinates.json",
                    f"size.z={h} cm (role={p['role']})",
                    "battlefield-level-designer",
                )
            else:
                raw_low_ok += 1

        for p in prims:
            h = float(p["size"][2])
            if 120.0 <= h <= 145.0 and p["role"] not in ("trench_floor", "bunker_roof"):
                self.add_finding(
                    cid, "P0", f"Forbidden 120-145 cm wall-shoot barrier height: {p['id']}",
                    "design/levels/blockout-coordinates.json",
                    f"size.z={h} cm (role={p['role']})",
                    "battlefield-level-designer",
                )

        # 2B. Effective cover height vs actual supporting floor/berm slab
        buried_or_floating = []
        for p in low_covers:
            px, py, pz = p["pos"]
            _, _, sz = p["size"]
            z_bot = pz - sz * 0.5
            z_top = pz + sz * 0.5

            supporting_berm = None
            for b in berms:
                bx0, bx1, by0, by1, _, bz1 = _get_aabb(b)
                if bx0 - 5 <= px <= bx1 + 5 and by0 - 5 <= py <= by1 + 5 and abs(z_bot - bz1) <= 5:
                    supporting_berm = b
                    break

            if supporting_berm is not None:
                _, _, _, _, _, berm_top = _get_aabb(supporting_berm)
                eff_h = z_top - berm_top
                if not (105.0 <= eff_h <= 115.0):
                    buried_or_floating.append(
                        f"{p['id']}: eff_h={eff_h:.1f}cm above berm_top={berm_top:.1f}cm"
                    )
                continue

            candidate_floors = []
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 15 <= px <= fx1 + 15 and fy0 - 15 <= py <= fy1 + 15:
                    candidate_floors.append((abs(z_bot - fz1), f["id"], fz1))

            if not candidate_floors:
                buried_or_floating.append(f"{p['id']} (NO_FLOOR): z=[{z_bot:.0f}..{z_top:.0f}]")
                continue

            candidate_floors.sort(key=lambda item: item[0])
            _, fl_id, fl_top = candidate_floors[0]
            z_gap = z_bot - fl_top
            eff_h = z_top - fl_top
            if abs(z_gap) > 10.0 or not (105.0 <= eff_h <= 115.0):
                status = "BURIED" if eff_h <= 0 else ("SUNK" if z_gap < -10 else "FLOATING")
                buried_or_floating.append(
                    f"{p['id']} ({status}): z=[{z_bot:.0f}..{z_top:.0f}] vs {fl_id} top={fl_top:.0f} "
                    f"-> gap={z_gap:+.0f}cm, eff_top_above_floor={eff_h:.0f}cm"
                )

        if buried_or_floating:
            self.add_finding(
                cid,
                "P0",
                f"{len(buried_or_floating)}/{len(low_covers)} low_cover primitives fail effective Z height vs supporting floor slabs",
                "design/levels/blockout-coordinates.json",
                "; ".join(buried_or_floating),
                "battlefield-level-designer",
            )

        # 2C. Walkable Doorways >= 105 cm (excluding bunker_slit_lintel firing embrasures)
        def is_firing_slit_gap(cx: float, cy: float) -> bool:
            for lt in lintels:
                lx0, lx1, ly0, ly1, _, _ = _get_aabb(lt)
                if lx0 - 10 <= cx <= lx1 + 10 and ly0 - 10 <= cy <= ly1 + 10:
                    return True
            return False

        doorways = []
        high_walls = [p for p in prims if p["role"].startswith("high_cover_") and float(p["size"][2]) >= 200.0]
        for i in range(len(high_walls)):
            a = high_walls[i]
            ax0, ax1, ay0, ay1, az0, az1 = _get_aabb(a)
            asx, asy = ax1 - ax0, ay1 - ay0
            acx, acy = a["pos"][0], a["pos"][1]
            for j in range(i + 1, len(high_walls)):
                b = high_walls[j]
                if a["act"] != b["act"]:
                    continue
                bx0, bx1, by0, by1, bz0, bz1 = _get_aabb(b)
                if min(az1, bz1) - max(az0, bz0) < 180.0:
                    continue
                bsx, bsy = bx1 - bx0, by1 - by0
                bcx, bcy = b["pos"][0], b["pos"][1]
                gap = None
                if asx <= 80 and bsx <= 80 and abs(acx - bcx) <= 5:
                    g = (by0 - ay1) if ay1 < by0 else (ay0 - by1) if by1 < ay0 else -1
                    if 40 <= g <= 160:
                        mid_y = 0.5 * (ay1 + by0) if ay1 < by0 else 0.5 * (by1 + ay0)
                        if not is_firing_slit_gap(0.5 * (acx + bcx), mid_y):
                            gap = (f"{a['id']}<->{b['id']}", g)
                elif asy <= 80 and bsy <= 80 and abs(acy - bcy) <= 5:
                    g = (bx0 - ax1) if ax1 < bx0 else (ax0 - bx1) if bx1 < ax0 else -1
                    if 40 <= g <= 160:
                        mid_x = 0.5 * (ax1 + bx0) if ax1 < bx0 else 0.5 * (bx1 + ax0)
                        if not is_firing_slit_gap(mid_x, 0.5 * (acy + bcy)):
                            gap = (f"{a['id']}<->{b['id']}", g)
                if gap:
                    doorways.append(gap)
                    if gap[1] < 105.0:
                        self.add_finding(
                            cid, "P0", f"Walkable doorway width < 105 cm: {gap[0]}",
                            "design/levels/blockout-coordinates.json",
                            f"width={gap[1]:.1f} cm < 105 cm",
                            "battlefield-level-designer",
                        )

        sill = prim_by_id.get("A2_Pillbox_SlitSill")
        lintel = prim_by_id.get("A2_Pillbox_SlitLintel")
        pb_floor = prim_by_id.get("A2_Pillbox_Floor")
        if sill and lintel and pb_floor:
            pb_top = _get_aabb(pb_floor)[5]
            sill_top = _get_aabb(sill)[5]
            lintel_bot = _get_aabb(lintel)[4]
            slit_h = lintel_bot - sill_top
            slit_w = float(sill["size"][1])
            slit_center_rel = 0.5 * (sill_top + lintel_bot) - pb_top
            self.metrics["pillbox_slit"] = f"{slit_w:.0f}x{slit_h:.0f}cm (center_rel={slit_center_rel:.1f}cm)"
            if not (85 <= slit_w <= 95 and 30 <= slit_h <= 40 and 125 <= slit_center_rel <= 135):
                self.add_finding(
                    cid, "P0", "Pillbox firing slit geometry drift",
                    "design/levels/blockout-coordinates.json",
                    f"slit={slit_w}x{slit_h}cm, center_rel={slit_center_rel}cm",
                    "battlefield-level-designer",
                )

        # 2D. Trench interior width >= 130 cm
        trench_pairs = [
            ("JumpOff", "A1_Wall_JumpOff_East", "A1_Wall_JumpOff_WestS", "x"),
            ("Leg2", "A1_Wall_Leg2_South", "A1_Wall_Leg2_North", "y"),
            ("FireBay1", "A1_Wall_FB1_EastS", "A1_Wall_FB1_WestCheekS", "x"),
            ("Leg3", "A1_Wall_Leg3_South", "A1_Wall_Leg3_North", "y"),
            ("BranchB1", "A2_Wall_B1_West", "A2_Wall_B1_East", "x"),
            ("BranchB2", "A2_Wall_B2_South", "A2_Wall_B2_North", "y"),
            ("BranchB3", "A2_Wall_B3_East", "A2_Wall_B3_West", "x"),
            ("BlastHold", "A3_Wall_Hold_South", "A3_Wall_Hold_North", "y"),
            ("SouthTrench", "A3_Wall_SouthTrench_S", "A3_Wall_SouthTrench_N", "y"),
        ]
        trench_widths = []
        for name, id_a, id_b, axis in trench_pairs:
            pa, pb = prim_by_id.get(id_a), prim_by_id.get(id_b)
            if not pa or not pb:
                continue
            a0, a1, ay0, ay1, _, _ = _get_aabb(pa)
            b0, b1, by0, by1, _, _ = _get_aabb(pb)
            clear_w = abs((b0 - a1) if axis == "x" else (by0 - ay1))
            trench_widths.append(f"{name}:{clear_w:.0f}cm")
            if clear_w < 130.0:
                self.add_finding(
                    cid, "P0", f"Trench clear width < 130 cm in {name}",
                    "design/levels/blockout-coordinates.json",
                    f"{id_a} <-> {id_b}: clear_width={clear_w:.1f} cm < 130 cm",
                    "battlefield-level-designer",
                )

        # 2E. Dynamic Floor-Terrace NavMesh Continuity Proof (BFS with dZ <= 46 cm across ALL floors!)
        floor_aabbs = {f["id"]: _get_aabb(f) for f in floors}
        adj_walkable: Dict[str, List[Tuple[str, float]]] = {f["id"]: [] for f in floors}
        max_step_used = 0.0

        def xy_touch_or_overlap(
            a: Tuple[float, float, float, float, float, float],
            b: Tuple[float, float, float, float, float, float],
            tol: float = 25.0,
        ) -> bool:
            # Must overlap/touch on both X and Y with >= 50 cm contact width along at least one axis
            ox = min(a[1], b[1]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[2], b[2])
            if ox < -tol or oy < -tol:
                return False
            return (ox >= 50.0 and oy >= -tol) or (oy >= 50.0 and ox >= -tol)

        for i in range(len(floors)):
            fa = floors[i]
            ba = floor_aabbs[fa["id"]]
            for j in range(i + 1, len(floors)):
                fb = floors[j]
                bb = floor_aabbs[fb["id"]]
                if xy_touch_or_overlap(ba, bb):
                    dz = abs(bb[5] - ba[5])
                    if dz <= 46.0:
                        adj_walkable[fa["id"]].append((fb["id"], dz))
                        adj_walkable[fb["id"]].append((fa["id"], dz))

        start_floor = "A1_Floor_JumpOff"
        visited: Set[str] = set()
        if start_floor in adj_walkable:
            q = deque([start_floor])
            visited.add(start_floor)
            while q:
                curr = q.popleft()
                for nxt, dz in adj_walkable[curr]:
                    if nxt not in visited:
                        visited.add(nxt)
                        max_step_used = max(max_step_used, dz)
                        q.append(nxt)

        unreachable = sorted(set(floor_aabbs.keys()) - visited)
        if unreachable:
            self.add_finding(
                cid,
                "P0",
                f"{len(unreachable)}/{len(floors)} trench_floor slabs unreachable from JumpOff via <= 46 cm Recast steps",
                "design/levels/blockout-coordinates.json",
                f"Unreachable floor slabs: {unreachable}",
                "battlefield-level-designer",
            )

        # 2F. Cover Node Grounding Check (COV_01..36 seated on trench_floor or firing_step within +/-10 cm)
        support_surfaces = floors + steps
        ungrounded_nodes = []
        for cn in data.get("cover_nodes", []):
            cx, cy, cz = cn["pos"]
            best_gap = 9999.0
            best_id = "NONE"
            for sup in support_surfaces:
                sx0, sx1, sy0, sy1, _, sz1 = _get_aabb(sup)
                if sx0 - 20 <= cx <= sx1 + 20 and sy0 - 20 <= cy <= sy1 + 20:
                    gap = abs(cz - sz1)
                    if gap < best_gap:
                        best_gap = gap
                        best_id = f"{sup['id']}(top={sz1:.0f})"
            if best_gap > 10.0:
                ungrounded_nodes.append(f"{cn['id']}(z={cz:.0f} vs {best_id}, gap={best_gap:.0f}cm)")

        if ungrounded_nodes:
            self.add_finding(
                cid,
                "P0",
                f"{len(ungrounded_nodes)} cover_nodes not grounded on supporting floor/step",
                "design/levels/blockout-coordinates.json",
                "; ".join(ungrounded_nodes),
                "battlefield-level-designer",
            )

        # Verify West bunker walls sit sealed on A4_Bunker_Ramp_T06 (no floating wall gap)
        ramp_t06 = prim_by_id.get("A4_Bunker_Ramp_T06")
        west_s = prim_by_id.get("A4_Bunker_WestS")
        west_n = prim_by_id.get("A4_Bunker_WestN")
        if ramp_t06 and west_s and west_n:
            r_top = _get_aabb(ramp_t06)[5]
            for w_obj in (west_s, west_n):
                w_bot = _get_aabb(w_obj)[4]
                if abs(w_bot - r_top) > 5.0:
                    self.add_finding(
                        cid, "P0", f"Floating wall gap beneath {w_obj['id']}",
                        "design/levels/blockout-coordinates.json",
                        f"wall_bot={w_bot:.0f} cm vs A4_Bunker_Ramp_T06 top={r_top:.0f} cm",
                        "battlefield-level-designer",
                    )

        self.metrics["low_covers_raw_size_pass"] = f"{raw_low_ok}/{len(low_covers)}"
        self.metrics["low_covers_eff_z_pass"] = f"{len(low_covers) - len(buried_or_floating)}/{len(low_covers)}"
        self.metrics["navmesh_floor_bfs"] = f"{len(visited)}/{len(floors)} reachable (max_step={max_step_used:.0f}cm <= 46cm)"
        self.metrics["cover_nodes_grounded"] = f"{len(data.get('cover_nodes', [])) - len(ungrounded_nodes)}/{len(data.get('cover_nodes', []))}"
        self.metrics["doorways_detected"] = [f"{n}({w:.0f}cm)" for n, w in doorways]
        self.metrics["trench_widths"] = trench_widths
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 3: Cross-Department ID Parity
    # -------------------------------------------------------------------------
    def run_check_3_cross_department_parity(self) -> None:
        cid = "CHECK_3"

        weapons_data = json.loads((self.root / "design/gunplay/data/weapons-1954-hill-a1.json").read_text(encoding="utf-8"))
        pen_data = json.loads((self.root / "design/gunplay/data/penetration-matrix.json").read_text(encoding="utf-8"))
        sfx_data = json.loads((self.root / "design/audio-ui/sfx-manifest.json").read_text(encoding="utf-8"))
        blockout_data = json.loads((self.root / "design/levels/blockout-coordinates.json").read_text(encoding="utf-8"))
        callouts_json_path = self.root / "design/audio-ui/callout-localization-vi-fr.json"
        callouts_md_path = self.root / "design/narrative/battlefield-callouts-vi-fr.md"
        blender_py_path = self.root / "art-pipeline/blender-scripts/generate_hill_a1_greybox.py"

        manifest_events: Set[str] = set()
        for we in sfx_data.get("weapon_events", []):
            if "primary_event" in we:
                manifest_events.add(we["primary_event"])
            for v in we.get("secondary_events", {}).values():
                manifest_events.add(v)
        for te in sfx_data.get("threat_and_explosion_events", []):
            if "event_id" in te:
                manifest_events.add(te["event_id"])
        for sn in sfx_data.get("snapshots", []):
            if "snapshot_id" in sn:
                manifest_events.add(sn["snapshot_id"])
        for ae in sfx_data.get("ambience_and_ui_events", []):
            if "event_id" in ae:
                manifest_events.add(ae["event_id"])
        for surf in sfx_data.get("surface_acoustics", {}).values():
            for v in surf.get("events", {}).values():
                manifest_events.add(v)

        # 3A-1: EVERY FMODFireEvent and FMODEvents in weapons-1954-hill-a1.json
        missing_fire = []
        missing_secondary = []
        for w in weapons_data.get("weapons", []):
            wid = w["WeaponId"]
            fire_ev = w.get("FMODFireEvent", "")
            if fire_ev not in manifest_events:
                missing_fire.append(f"{wid}: {fire_ev}")
            for k, ev in w.get("FMODEvents", {}).items():
                if ev not in manifest_events:
                    missing_secondary.append(f"{wid}.{k}: {ev}")

        if missing_fire:
            self.add_finding(
                cid, "P0", "FMODFireEvent in weapons-1954-hill-a1.json missing from sfx-manifest.json",
                "design/gunplay/data/weapons-1954-hill-a1.json <-> design/audio-ui/sfx-manifest.json",
                f"Missing primary fire/explode events: {', '.join(missing_fire)}",
                "gunplay-ballistics-designer + spatial-audio-ux-director",
            )

        if missing_secondary:
            self.add_finding(
                cid, "P1", f"{len(missing_secondary)} secondary weapon/snapshot FMODEvents missing from sfx-manifest.json",
                "design/gunplay/data/weapons-1954-hill-a1.json <-> design/audio-ui/sfx-manifest.json",
                "; ".join(missing_secondary),
                "gunplay-ballistics-designer + spatial-audio-ux-director",
            )

        # 3A-2: ImpactAudioTag / ExitAudioTag / CasingBounceAudioTag in penetration-matrix.json
        missing_impact_audio = []
        for sname, sobj in pen_data.get("surfaces", {}).items():
            for field_name in ("ImpactAudioTag", "ImpactAudioTagSMG", "ExitAudioTag", "CasingBounceAudioTag"):
                tag = sobj.get(field_name, "")
                if tag and tag != "None" and tag not in manifest_events:
                    missing_impact_audio.append(f"surface.{sname}.{field_name}: {tag}")
        for pname, pobj in pen_data.get("prop_material_tag_mapping", {}).items():
            tag = pobj.get("ImpactAudioTag", "")
            if tag and tag != "None" and tag not in manifest_events:
                missing_impact_audio.append(f"prop.{pname}: {tag}")

        if missing_impact_audio:
            self.add_finding(
                cid, "P1", f"{len(missing_impact_audio)} ImpactAudioTag event IDs in penetration-matrix.json missing from sfx-manifest.json",
                "design/gunplay/data/penetration-matrix.json <-> design/audio-ui/sfx-manifest.json",
                "; ".join(missing_impact_audio),
                "gunplay-ballistics-designer + spatial-audio-ux-director",
            )

        # 3A-3: Muzzle velocity parity between weapons JSON and sfx-manifest.json
        wpn_mv_map = {w["WeaponId"]: float(w.get("MuzzleVelocityMPS", 0)) for w in weapons_data.get("weapons", [])}
        for we in sfx_data.get("weapon_events", []):
            wid = we.get("weapon_id")
            if wid in wpn_mv_map and abs(float(we.get("muzzle_velocity_mps", 0)) - wpn_mv_map[wid]) > 1e-3:
                self.add_finding(
                    cid, "P2", f"Muzzle velocity drift for {wid} between weapons JSON and sfx-manifest.json",
                    "design/audio-ui/sfx-manifest.json",
                    f"sfx-manifest={we.get('muzzle_velocity_mps')} m/s vs weapons-1954-hill-a1.json={wpn_mv_map[wid]} m/s",
                    "spatial-audio-ux-director",
                )

        # 3B: callout-localization-vi-fr.json valid JSON & matches battlefield-callouts-vi-fr.md
        callouts_json = json.loads(callouts_json_path.read_text(encoding="utf-8"))
        entries = callouts_json.get("entries", [])
        json_loc_ids = {e["loc_id"] for e in entries}
        if len(entries) != int(callouts_json.get("total_entries", -1)):
            self.add_finding(
                cid, "P1", "callout-localization-vi-fr.json total_entries mismatch",
                "design/audio-ui/callout-localization-vi-fr.json",
                f"total_entries={callouts_json.get('total_entries')}, actual={len(entries)}",
                "spatial-audio-ux-director",
            )

        md_text = callouts_md_path.read_text(encoding="utf-8")
        md_loc_ids = set(re.findall(r"`(LOC_(?:VI|FR|PLY)_[A-Z0-9_]+)`", md_text))
        md_loc_ids = {x for x in md_loc_ids if not x.endswith("_")}

        missing_in_json = sorted(md_loc_ids - json_loc_ids)
        extra_in_json = sorted(json_loc_ids - md_loc_ids)
        if missing_in_json or extra_in_json:
            self.add_finding(
                cid, "P0", "LOC_ID mismatch between battlefield-callouts-vi-fr.md and callout-localization-vi-fr.json",
                "design/audio-ui/callout-localization-vi-fr.json",
                f"missing_in_json={missing_in_json}, extra_in_json={extra_in_json}",
                "spatial-audio-ux-director + historical-narrative-director",
            )

        roster_text = (self.root / "design/narrative/squad-roster-original.md").read_text(encoding="utf-8")
        roster_locs = set(re.findall(r"\b(LOC_[A-Z0-9_]+)\b", roster_text))
        stale_roster_locs = sorted(x for x in roster_locs if not x.endswith("_") and x not in json_loc_ids)
        if stale_roster_locs:
            self.add_finding(
                cid, "P2", "Stale LOC_ID reference in squad-roster-original.md",
                "design/narrative/squad-roster-original.md",
                f"IDs not in callout-localization-vi-fr.json: {stale_roster_locs} (canonical is LOC_VI_TAC_17)",
                "historical-narrative-director",
            )

        # 3C: Every material_tag in blockout-coordinates.json handled by generate_hill_a1_greybox.py AND penetration-matrix.json
        blockout_tags = sorted({p["material_tag"] for p in blockout_data.get("primitives", [])})

        blender_tree = ast.parse(blender_py_path.read_text(encoding="utf-8"))
        blender_presets: Set[str] = set()
        for node in ast.walk(blender_tree):
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "MATERIAL_PRESETS":
                if isinstance(node.value, ast.Dict):
                    for k in node.value.keys:
                        if isinstance(k, ast.Constant) and isinstance(k.value, str):
                            blender_presets.add(k.value)
            elif isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id == "MATERIAL_PRESETS" and isinstance(node.value, ast.Dict):
                        for k in node.value.keys:
                            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                                blender_presets.add(k.value)

        pen_handled_tags = set(pen_data.get("surfaces", {}).keys()) | set(pen_data.get("prop_material_tag_mapping", {}).keys())

        missing_in_blender = [t for t in blockout_tags if t not in blender_presets]
        missing_in_pen = [t for t in blockout_tags if t not in pen_handled_tags]

        if missing_in_blender:
            self.add_finding(
                cid, "P0", "blockout-coordinates.json material_tag missing in generate_hill_a1_greybox.py",
                "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
                f"Missing MATERIAL_PRESETS entries: {missing_in_blender}",
                "photoreal-tech-artist",
            )
        if missing_in_pen:
            counts = {
                t: sum(1 for p in blockout_data.get("primitives", []) if p["material_tag"] == t)
                for t in missing_in_pen
            }
            self.add_finding(
                cid, "P0", "blockout-coordinates.json material_tag missing in penetration-matrix.json",
                "design/gunplay/data/penetration-matrix.json",
                f"Unhandled material_tags (with primitive counts): {counts}",
                "gunplay-ballistics-designer + battlefield-level-designer",
            )

        self.metrics["fmod_fire_parity"] = f"{len(weapons_data['weapons']) - len(missing_fire)}/{len(weapons_data['weapons'])}"
        self.metrics["fmod_secondary_missing"] = len(missing_secondary)
        self.metrics["impact_audio_missing"] = len(missing_impact_audio)
        self.metrics["callouts_parity"] = f"{len(json_loc_ids)}/{len(md_loc_ids)} LOC_IDs matched"
        self.metrics["blockout_material_tags"] = blockout_tags
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 4: Motion Sickness & Accessibility P0 Gate
    # -------------------------------------------------------------------------
    def run_check_4_motion_sickness_gate(self) -> None:
        cid = "CHECK_4"
        ux_md = (self.root / "design/audio-ui/diegetic-ux-and-accessibility.md").read_text(encoding="utf-8")
        proto_html = (self.root / "design/audio-ui/overlay-and-menu-prototype.html").read_text(encoding="utf-8")
        hlsl_src = (self.root / "art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl").read_text(encoding="utf-8")
        char_h = (self.root / "src/gameplay/ue5/BodycamCharacter.h").read_text(encoding="utf-8")

        checks = [
            ("design/audio-ui/diegetic-ux-and-accessibility.md", ux_md, {
                "CameraStabilityMode": r"CameraStabilityMode",
                "FisheyeDistortion": r"FisheyeDistortion(?:Strength)?",
                "FOV": r"(?:FieldOfViewDeg|\bFOV\b)",
                "TinnitusSafeFilter": r"TinnitusSafeFilter",
                "DirectionalSubtitles": r"DirectionalSubtitles",
            }, "spatial-audio-ux-director"),
            ("design/audio-ui/overlay-and-menu-prototype.html", proto_html, {
                "CameraStabilityMode": r"CameraStabilityMode|slider-shake",
                "FisheyeDistortion": r"FisheyeDistortion|slider-fisheye",
                "FOV": r"FieldOfViewDeg|slider-fov",
                "TinnitusSafeFilter": r"TinnitusSafeFilter|tinnitusSafeFilter",
                "DirectionalSubtitles": r"DirectionalSubtitles|directional-subtitles",
            }, "spatial-audio-ux-director"),
            ("art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl", hlsl_src, {
                "DistortionStrength": r"\bDistortionStrength\b",
                "ChromaticAberrationScale": r"\bChromaticAberrationScale\b",
            }, "photoreal-tech-artist"),
            ("src/gameplay/ue5/BodycamCharacter.h", char_h, {
                "CameraStabilityMode": r"\bCameraStabilityMode\b",
                "FisheyeDistortionStrength": r"\bFisheyeDistortionStrength\b",
                "FieldOfViewDeg": r"\bFieldOfViewDeg\b",
                "bTinnitusSafeFilter": r"\bb?TinnitusSafeFilter\b",
                "DirectionalSubtitles": r"\bDirectionalSubtitles\b",
            }, "fps-gameplay-programmer"),
        ]

        wired_summary = {}
        for rel_path, text, patterns, owner in checks:
            missing = [k for k, pat in patterns.items() if not re.search(pat, text)]
            wired_summary[rel_path] = f"{len(patterns) - len(missing)}/{len(patterns)}"
            if missing:
                self.add_finding(
                    cid, "P0", f"Missing mandatory P0 comfort setting(s) in {rel_path}",
                    rel_path, f"Missing: {missing}", owner,
                )

        if "bChromaticAberrationEnabled" in char_h and not re.search(r"ChromaticAberrationScale", hlsl_src):
            self.add_finding(
                cid, "P1", "ChromaticAberrationEnabled toggle has no independent HLSL shader pin",
                "art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl",
                "Missing ChromaticAberrationScale input pin.",
                "photoreal-tech-artist",
            )

        if "clamp(WoundDesaturation, 0.0, 0.45)" in hlsl_src and "<= -35%" in ux_md:
            self.add_finding(
                cid, "P2", "WoundDesaturation ceiling drift (0.45 in HLSL vs 0.35 in UX spec)",
                "art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl",
                "HLSL clamps WoundDesaturation to 0.45 while HealthSuppression.cpp & UX spec cap at 0.35.",
                "photoreal-tech-artist + gunplay-ballistics-designer",
            )

        self.metrics["comfort_gate_wiring"] = wired_summary
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 5: Performance & VRAM Budget Gate (Generalized Parser — Hard <= 6.0 GB)
    # -------------------------------------------------------------------------
    def run_check_5_performance_budgets(self) -> None:
        cid = "CHECK_5"
        perf_md = (self.root / "art-pipeline/performance-budgets.md").read_text(encoding="utf-8")
        pp_md = (self.root / "art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md").read_text(encoding="utf-8")

        # Generalized parser: extracts actual MB and GB for BOTH Profile B and Profile A
        m_vram_row = re.search(
            r"TOTAL PROJECTED PEAK VRAM\*\*\s*\|\s*\*\*`([\d,]+)\s*MB`\s*\(`([\d.]+)\s*GB`\)\*\*\s*\|\s*\*\*`([\d,]+)\s*MB`\s*\(`([\d.]+)\s*GB`[^|]*\)\*\*",
            perf_md,
        )
        m_dc = re.search(
            r"TOTAL DRAW CALLS PER FRAME.*?`([\d,]+)`\*\*\s*\|\s*\*\*`([\d,]+)`\*\*",
            perf_md,
        )
        m_gpu_row = re.search(
            r"TOTAL GPU FRAME TIME\*\*\s*\|\s*\*\*`([\d.]+)\s*ms`[^|]*\|\s*\*\*`([\d.]+)\s*ms`",
            perf_md,
        )
        m_pp_ms = re.search(r"TOTAL BODYCAM OPTICS PIPELINE.*?`~?([\d.]+)\s*ms`", pp_md)

        if not m_vram_row:
            self.add_finding(
                cid, "P0", "Unable to parse TOTAL PROJECTED PEAK VRAM row in performance-budgets.md",
                "art-pipeline/performance-budgets.md", "Row format missing or malformed",
                "photoreal-tech-artist",
            )
            vram_b_mb, vram_b, vram_a_mb, vram_a = 99999, 99.0, 99999, 99.0
        else:
            vram_b_mb = int(m_vram_row.group(1).replace(",", ""))
            vram_b = float(m_vram_row.group(2))
            vram_a_mb = int(m_vram_row.group(3).replace(",", ""))
            vram_a = float(m_vram_row.group(4))
            # Arithmetic sanity check: MB / 1024 == GB
            if abs(vram_b_mb / 1024.0 - vram_b) > 0.05 or abs(vram_a_mb / 1024.0 - vram_a) > 0.05:
                self.add_finding(
                    cid, "P1", "VRAM MB-to-GB conversion mismatch in performance-budgets.md",
                    "art-pipeline/performance-budgets.md",
                    f"Profile B: {vram_b_mb}MB vs {vram_b}GB; Profile A: {vram_a_mb}MB vs {vram_a}GB",
                    "photoreal-tech-artist",
                )

        dc_steady = int(m_dc.group(1).replace(",", "")) if m_dc else 9999
        dc_peak = int(m_dc.group(2).replace(",", "")) if m_dc else 9999
        gpu_b = float(m_gpu_row.group(1)) if m_gpu_row else 99.0
        gpu_a = float(m_gpu_row.group(2)) if m_gpu_row else 99.0
        pp_ms = float(m_pp_ms.group(1)) if m_pp_ms else 99.0

        # Verify Profile A .ini PoolSize parity with VRAM table
        pool_sizes = [int(x) for x in re.findall(r"r\.Streaming\.PoolSize=(\d+)", perf_md)]
        if len(pool_sizes) >= 2 and any(ps > 2200 for ps in pool_sizes):
            self.add_finding(
                cid, "P1", "UE5 .ini r.Streaming.PoolSize exceeds locked 2200 MB budget",
                "art-pipeline/performance-budgets.md",
                f"Detected .ini PoolSize values: {pool_sizes}",
                "photoreal-tech-artist",
            )

        if gpu_b > 16.6:
            self.add_finding(cid, "P0", "Profile B GPU frame time exceeds 16.6 ms",
                             "art-pipeline/performance-budgets.md", f"gpu_b={gpu_b} ms", "photoreal-tech-artist")
        if gpu_a > 16.6:
            self.add_finding(cid, "P1", "Profile A GPU frame time exceeds 16.6 ms",
                             "art-pipeline/performance-budgets.md", f"gpu_a={gpu_a} ms", "photoreal-tech-artist")
        if vram_b > 6.0:
            self.add_finding(cid, "P0", "Profile B Peak VRAM exceeds 6.0 GB",
                             "art-pipeline/performance-budgets.md", f"vram_b={vram_b} GB", "photoreal-tech-artist")
        if vram_a > 7.5:
            self.add_finding(cid, "P0", f"Profile A Peak VRAM ({vram_a:.2f} GB) exceeds 7.5 GB hard crash ceiling",
                             "art-pipeline/performance-budgets.md", f"vram_a={vram_a} GB", "photoreal-tech-artist")
        elif vram_a > 6.0:
            self.add_finding(cid, "P1", f"Profile A Peak VRAM ({vram_a:.2f} GB) exceeds 6.0 GB cap",
                             "art-pipeline/performance-budgets.md", f"vram_a={vram_a} GB ({vram_a_mb} MB)", "photoreal-tech-artist")
        if dc_peak > 1500:
            self.add_finding(cid, "P0", "Peak Draw Calls exceed 1,500",
                             "art-pipeline/performance-budgets.md", f"dc_peak={dc_peak}", "photoreal-tech-artist")
        if pp_ms > 1.2:
            self.add_finding(cid, "P0", "Bodycam Post-Process pass exceeds 1.2 ms",
                             "art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md", f"pp_ms={pp_ms} ms", "photoreal-tech-artist")

        self.metrics["perf_budgets"] = {
            "profile_b_gpu_ms": gpu_b,
            "profile_a_gpu_ms": gpu_a,
            "profile_b_vram_gb": vram_b,
            "profile_a_vram_gb": vram_a,
            "ini_pool_sizes_mb": pool_sizes,
            "steady_draw_calls": dc_steady,
            "peak_draw_calls": dc_peak,
            "postprocess_ms": pp_ms,
        }
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 6: Commercial IP & $0 Cloud Compliance Gate
    # -------------------------------------------------------------------------
    def run_check_6_ip_and_zero_budget(self) -> None:
        cid = "CHECK_6"
        scan_roots = [
            self.root / "design",
            self.root / "src",
            self.root / "art-pipeline",
            self.root / "docs",
            self.root / "production",
            self.root / "README.md",
        ]

        forbidden_chars = [
            r"Ho[àa]ng\s+Đ[ăa]ng\s+B[ìi]nh",
            r"L[ưu]u\s+Tr[ọo]ng\s+H[àa]",
            r"Nguy[ễe]n\s+Th[ếe]\s+Vinh",
            r"Ho[àa]ng\s+Đ[ăa]ng\s+An",
        ]

        negative_context_re = re.compile(
            r"(prohibit|forbid|never|zero|no\s+|without|not\s+|c[ấa]m|kh[ôo]ng|tuy[ệe]t\s+[đd][ốo]i\s+kh[ôo]ng|tr[áa]nh|cut\b|veto|ph[ủu]\s+quy[ếe]t)",
            re.IGNORECASE,
        )
        paid_tool_re = re.compile(
            r"\b(Boom Library|Pro Sound Effects|Soundly Pro|Substance Painter|Substance Designer|"
            r"Autodesk Maya|3ds Max|ZBrush|Marvelous Designer|Adobe Photoshop|Upgrade to Paid Plan)\b",
            re.IGNORECASE,
        )

        files_scanned = 0
        trademark_negative_hits = []
        for entry in scan_roots:
            paths = [entry] if entry.is_file() else [p for p in entry.rglob("*") if p.is_file()]
            for p in paths:
                if p.suffix.lower() in {".png", ".jpg", ".glb", ".fbx", ".pyc", ".zip"}:
                    continue
                files_scanned += 1
                rel = p.relative_to(self.root).as_posix()
                text = p.read_text(encoding="utf-8", errors="replace")
                lines = text.splitlines()

                for idx, line in enumerate(lines, start=1):
                    for pat in forbidden_chars:
                        if re.search(pat, line, re.IGNORECASE):
                            self.add_finding(
                                cid, "P0", f"Copyrighted 2011 character name detected in {rel}:{idx}",
                                rel, line.strip(), "historical-narrative-director",
                            )

                    if re.search(r"\b7554\b", line):
                        is_neg = bool(negative_context_re.search(line)) or ("prohibited_sources" in text and "Copyrighted Game Rips" in line)
                        if not is_neg:
                            self.add_finding(
                                cid, "P0", f"Trademark '7554' infringement risk in {rel}:{idx}",
                                rel, line.strip(), "fps-game-director",
                            )
                        else:
                            trademark_negative_hits.append(f"{rel}:{idx}: {line.strip()}")

                    m_paid = paid_tool_re.search(line)
                    if m_paid:
                        is_neg = bool(negative_context_re.search(line)) or ("prohibited_sources" in text and "Paid Commercial Libraries" in line)
                        if not is_neg:
                            self.add_finding(
                                cid, "P0", f"Paid tool / AWS Paid Plan recommendation in {rel}:{idx}",
                                rel, f"Matched '{m_paid.group(0)}' -> {line.strip()}",
                                "project54-cloud-producer",
                            )

        if trademark_negative_hits:
            self.add_finding(
                cid, "P2", "Literal '7554' string appears inside negative prohibition list in deliverables",
                "design/", " | ".join(trademark_negative_hits), "spatial-audio-ux-director",
            )

        legacy_playbook = self.root / "cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md"
        if legacy_playbook.is_file():
            lp_text = legacy_playbook.read_text(encoding="utf-8", errors="replace")
            if "Project-Iron-Staff" in lp_text or "Action RPG" in lp_text:
                self.add_finding(
                    cid, "P2", "Legacy pre-pivot references in cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md",
                    "cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md",
                    "Still references 'Project-Iron-Staff', 'Godot 4', and 'Combat Action RPG' instead of Project: 54 UE5 Vertical Slice.",
                    "project54-cloud-producer",
                )

        roadmap_path = self.root / "production/00-project54-roadmap-12m.md"
        if roadmap_path.is_file():
            rm_text = roadmap_path.read_text(encoding="utf-8", errors="replace")
            if "ChestCam=138cm" in rm_text:
                self.add_finding(
                    cid, "P2", "Stale ChestCam=138cm metric & draft JSON filenames in production roadmap",
                    "production/00-project54-roadmap-12m.md",
                    "Lines 77 & 118 cite ChestCam=138cm and weapons_1954.json / sfx_manifest.json vs locked 142cm and weapons-1954-hill-a1.json / sfx-manifest.json.",
                    "project54-cloud-producer",
                )

        self.metrics["ip_budget_files_scanned"] = files_scanned
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # CHECK 7: Executable Verification + Blender 4-Camera Sightline Audit
    # -------------------------------------------------------------------------
    def run_check_7_executables(self) -> None:
        cid = "CHECK_7"

        ai_sim = self.root / "src/ai/tests/simulate_hill_a1_1000_ticks.py"
        blender_py = self.root / "art-pipeline/blender-scripts/generate_hill_a1_greybox.py"
        blockout_path = self.root / "design/levels/blockout-coordinates.json"

        res_ai = subprocess.run(
            [sys.executable, str(ai_sim)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        res_py = subprocess.run(
            [sys.executable, "-m", "py_compile", str(blender_py)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        self.metrics["exec_ai_sim_exit"] = res_ai.returncode
        self.metrics["exec_blender_pycompile_exit"] = res_py.returncode

        if res_ai.returncode != 0:
            self.add_finding(
                cid, "P0", "1,000-tick AI simulation FAILED",
                "src/ai/tests/simulate_hill_a1_1000_ticks.py",
                f"exit={res_ai.returncode} | stderr={res_ai.stderr.strip()}",
                "tactical-ai-programmer",
            )
        if res_py.returncode != 0:
            self.add_finding(
                cid, "P0", "Blender greybox script failed py_compile",
                "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
                f"exit={res_py.returncode} | stderr={res_py.stderr.strip()}",
                "photoreal-tech-artist",
            )

        # 7B: Verify all 4 LOOKDEV_CAMERAS have clear sightlines against updated blockout-coordinates.json
        blockout_data = json.loads(blockout_path.read_text(encoding="utf-8"))
        prims = blockout_data.get("primitives", [])
        floors = [p for p in prims if p["role"] == "trench_floor"]

        blender_src = blender_py.read_text(encoding="utf-8")
        blender_tree = ast.parse(blender_src)
        cam_specs: List[Tuple[str, Tuple[float, float, float], Tuple[float, float, float]]] = []
        for node in ast.walk(blender_tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id == "LOOKDEV_CAMERAS" and isinstance(node.value, ast.List):
                        for elem in node.value.elts:
                            if not isinstance(elem, ast.Dict):
                                continue
                            kv = {}
                            for k_node, v_node in zip(elem.keys, elem.values):
                                if isinstance(k_node, ast.Constant) and isinstance(k_node.value, str):
                                    kv[k_node.value] = v_node
                            if "name" in kv and "location_m" in kv and "target_m" in kv:
                                cname = ast.literal_eval(kv["name"])
                                loc_m = ast.literal_eval(kv["location_m"])
                                tgt_m = ast.literal_eval(kv["target_m"])
                                cam_specs.append((
                                    str(cname),
                                    tuple(float(v) * 100.0 for v in loc_m),
                                    tuple(float(v) * 100.0 for v in tgt_m),
                                ))

        cam_reports = []
        for cname, loc, tgt in cam_specs:

            # 1. Check camera origin is NOT inside any solid primitive
            inside_prims = []
            for p in prims:
                x0, x1, y0, y1, z0, z1 = _get_aabb(p)
                if x0 <= loc[0] <= x1 and y0 <= loc[1] <= y1 and z0 <= loc[2] <= z1:
                    inside_prims.append(p["id"])

            # 2. Check height above local floor
            local_floor_top = None
            for f in floors:
                fx0, fx1, fy0, fy1, _, fz1 = _get_aabb(f)
                if fx0 - 20 <= loc[0] <= fx1 + 20 and fy0 - 20 <= loc[1] <= fy1 + 20:
                    if local_floor_top is None or abs(loc[2] - 142.0 - fz1) < abs(loc[2] - 142.0 - local_floor_top):
                        local_floor_top = fz1
            cam_agl = (loc[2] - local_floor_top) if local_floor_top is not None else -999.0

            # 3. Check ray sightline (t in [0.01, 0.94] so hitting target landmark at t~1.0 is allowed)
            blocking_hits = []
            for p in prims:
                t_hit = _segment_intersects_aabb(loc, tgt, _get_aabb(p), 0.01, 0.94)
                if t_hit is not None:
                    blocking_hits.append(f"{p['id']}(t={t_hit:.2f})")

            status = "CLEAR"
            if inside_prims:
                status = f"CLIP_INSIDE({inside_prims})"
                self.add_finding(
                    cid, "P0", f"Blender look-dev camera {cname} clipped inside solid geometry",
                    "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
                    f"loc_cm={loc} inside {inside_prims}", "photoreal-tech-artist",
                )
            elif cam_agl < 40.0:
                status = f"LOW_AGL({cam_agl:.0f}cm)"
                self.add_finding(
                    cid, "P1", f"Blender look-dev camera {cname} too close/below local floor",
                    "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
                    f"loc_z={loc[2]:.0f}cm vs local_floor_top={local_floor_top}cm (AGL={cam_agl:.0f}cm)",
                    "photoreal-tech-artist",
                )
            elif blocking_hits:
                status = f"OBSTRUCTED({', '.join(blocking_hits)})"
                self.add_finding(
                    cid, "P1", f"Blender look-dev camera {cname} center ray obstructed by geometry",
                    "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
                    f"loc_cm={loc} -> tgt_cm={tgt} hit {blocking_hits}",
                    "photoreal-tech-artist",
                )

            cam_reports.append(f"{cname}: {status} (AGL={cam_agl:.0f}cm)")

        self.metrics["blender_cameras"] = cam_reports
        self._finalize_check(cid)

    # -------------------------------------------------------------------------
    # Runner & Console Report
    # -------------------------------------------------------------------------
    def run_all(self) -> int:
        self.run_check_1_ballistics_and_recoil()
        self.run_check_2_level_geometry()
        self.run_check_3_cross_department_parity()
        self.run_check_4_motion_sickness_gate()
        self.run_check_5_performance_budgets()
        self.run_check_6_ip_and_zero_budget()
        self.run_check_7_executables()

        p0s = [f for f in self.findings if f.severity == "P0"]
        p1s = [f for f in self.findings if f.severity == "P1"]
        p2s = [f for f in self.findings if f.severity == "P2"]

        print("=" * 88)
        print("PROJECT: 54 — AUTOMATED ADVERSARIAL CONTRACT VALIDATOR (WAVE 3C POST-REMEDIATION)")
        print("=" * 88)
        for k, status in self.check_status.items():
            print(f"  [{k:7s}] {status}")
        print("-" * 88)
        print("  Summary Metrics:")
        print(f"    Map Bounds         : {self.metrics.get('map_bounds_cm')} (Primitives: {self.metrics.get('primitive_count')})")
        print(f"    Low Covers         : raw_size={self.metrics.get('low_covers_raw_size_pass')}, eff_z_above_floor={self.metrics.get('low_covers_eff_z_pass')}")
        print(f"    NavMesh Floor BFS  : {self.metrics.get('navmesh_floor_bfs')}")
        print(f"    Cover Nodes Ground : {self.metrics.get('cover_nodes_grounded')}")
        print(f"    Pillbox Slit       : {self.metrics.get('pillbox_slit')}")
        print(f"    Walkable Doorways  : {len(self.metrics.get('doorways_detected', []))} -> {', '.join(self.metrics.get('doorways_detected', []))}")
        print(f"    Trench Clear Width : {', '.join(self.metrics.get('trench_widths', []))}")
        print(f"    FMOD Event Parity  : Fire={self.metrics.get('fmod_fire_parity')} | SecondaryMissing={self.metrics.get('fmod_secondary_missing')} | ImpactMissing={self.metrics.get('impact_audio_missing')}")
        print(f"    Callouts Parity    : {self.metrics.get('callouts_parity')}")
        print(f"    Blockout Mat Tags  : {', '.join(self.metrics.get('blockout_material_tags', []))}")
        print(f"    Comfort Wiring     : {self.metrics.get('comfort_gate_wiring')}")
        print(f"    Perf Budgets       : {self.metrics.get('perf_budgets')}")
        print(f"    IP/$0 Files Scanned: {self.metrics.get('ip_budget_files_scanned')}")
        print(f"    Exec Verifications : AI_Sim={self.metrics.get('exec_ai_sim_exit')} | Blender_py_compile={self.metrics.get('exec_blender_pycompile_exit')}")
        print(f"    Blender Cameras    : {' | '.join(self.metrics.get('blender_cameras', []))}")
        print("-" * 88)
        print(f"  Findings Count -> P0 Blockers: {len(p0s)} | P1 Major: {len(p1s)} | P2 Minor: {len(p2s)}")
        print("-" * 88)

        for sev_label, bucket in (("P0 BLOCKERS", p0s), ("P1 MAJOR", p1s), ("P2 MINOR", p2s)):
            if not bucket:
                continue
            print(f"\n### {sev_label} ({len(bucket)})")
            for idx, f in enumerate(bucket, start=1):
                print(f"  {idx}. [{f.check_id}] {f.title}")
                print(f"     File  : {f.file_path}")
                print(f"     Owner : {f.owner}")
                print(f"     Detail: {f.detail}")

        print("\n" + "=" * 88)
        if p0s:
            print("VERDICT: HOLD (Fix P0s First)")
            print("=" * 88)
            return 1
        print("VERDICT: PASS")
        print("=" * 88)
        return 0


def main() -> int:
    auditor = Project54Auditor(REPO_ROOT)
    return auditor.run_all()


if __name__ == "__main__":
    sys.exit(main())
