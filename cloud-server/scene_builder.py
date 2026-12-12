"""
High-Detail Sculpted 3D Dual-Theater Scene Builder for Project: 54 Cloud GPU Server.
Constructs BOTH historical theaters directly from verified UE5 cm contracts:
  - Theater 1: Hill A1 (Eliane 2, Dien Bien Phu 1954) — Acts 1..4 (Wet Night Trench,
               Pillbox, 960 kg TNT Crater, Underground Bunker -> Dawn Summit)
  - Theater 2: Hanoi 19/12/1946 Colonial Street CQB (Hang Dao Shophouses, Breachable
               Brick Walls, Overturned Tram Barricade, M8 Armored Car)
Zero straight razor-box silhouettes: subdivided eroded trench rims, tight pillowed
sandbags, chipped jagged bunker doorway jambs, 350+ scattered rubble/grass/splinters,
sagging Hanoi powerlines, organic hunched Viet Minh & French soldiers, and detailed
3D First-Person weapons (Mosin-Nagant M44, Sten Mk II, PPSh-41, Bom Ba Cang).

Vertex layout (interleaved float32, 14 floats = 56 bytes):
  pos(3), normal(3), uv(2), tangent(3), color(3)
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class MeshBatch:
    material: str
    vertices: np.ndarray  # (N, 14) float32
    indices: np.ndarray   # (M,) uint32
    pom_scale: float = 0.035
    emissive: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    cast_shadow: bool = True
    is_dynamic: bool = False


@dataclass
class DynamicSoldier:
    agent_id: str
    faction: str  # "VM" or "FR"
    pos: np.ndarray  # [x, y, z] meters (Y-up OpenGL)
    yaw: float
    hp: float = 100.0
    alive: bool = True
    crouch: float = 0.3
    muzzle_flash: float = 0.0
    hit_flinch: float = 0.0
    fire_timer: float = 1.2
    patrol_origin: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    patrol_phase: float = 0.0
    act: int = 1


@dataclass
class BreachableWall:
    wall_id: str
    center: np.ndarray
    size: np.ndarray
    breached: bool = False


@dataclass
class TheaterScene:
    theater_id: str
    act: int
    batches: Dict[str, MeshBatch]
    soldiers: List[DynamicSoldier]
    breach_walls: List[BreachableWall]
    colliders: List[Tuple[np.ndarray, np.ndarray, int]]  # (min_xyz, max_xyz, surface_type)
    spawn_pos: np.ndarray
    spawn_yaw: float
    spawn_pitch: float
    sun_dir: np.ndarray
    sun_color: np.ndarray
    sky_zenith: np.ndarray
    sky_horizon: np.ndarray
    fog_color: np.ndarray
    fog_density: float
    volumetric_strength: float
    rain_intensity: float
    target_ev100: float
    point_lights: List[Tuple[np.ndarray, np.ndarray, float]]  # (pos, color_hdr, radius)


class _GeomAcc:
    """Fast numpy mesh accumulator computing smooth/hard normals & tangents."""
    def __init__(self, material: str, pom_scale: float = 0.035, emissive=(0.0, 0.0, 0.0), cast_shadow: bool = True):
        self.material = material
        self.pom_scale = pom_scale
        self.emissive = emissive
        self.cast_shadow = cast_shadow
        self._verts: List[np.ndarray] = []
        self._idxs: List[np.ndarray] = []
        self._vcount = 0

    def add_raw(self, verts: np.ndarray, idxs: np.ndarray):
        self._verts.append(verts.astype(np.float32, copy=False))
        self._idxs.append((idxs + self._vcount).astype(np.uint32))
        self._vcount += len(verts)

    def add_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        uv_scale: float = 0.5,
        rot_y: float = 0.0,
        rot_z: float = 0.0,
        rot_x: float = 0.0,
        color: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        erode_top: float = 0.0,
        subdiv: int = 1,
        seed: int = 0,
    ):
        cx, cy, cz = center
        sx, sy, sz = size
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

        # Build 6 faces with optional subdivision & top crest erosion for jagged natural walls
        faces = [
            # (normal, u_axis, v_axis, origin_offset, u_len, v_len)
            ((0, 0, 1), (1, 0, 0), (0, 1, 0), (0, 0, hz), sx, sy),
            ((0, 0, -1), (-1, 0, 0), (0, 1, 0), (0, 0, -hz), sx, sy),
            ((1, 0, 0), (0, 0, -1), (0, 1, 0), (hx, 0, 0), sz, sy),
            ((-1, 0, 0), (0, 0, 1), (0, 1, 0), (-hx, 0, 0), sz, sy),
            ((0, 1, 0), (1, 0, 0), (0, 0, -1), (0, hy, 0), sx, sz),
            ((0, -1, 0), (1, 0, 0), (0, 0, 1), (0, -hy, 0), sx, sz),
        ]

        ca, sa = math.cos(rot_y), math.sin(rot_y)
        cb, sb = math.cos(rot_x), math.sin(rot_x)
        cc, sc = math.cos(rot_z), math.sin(rot_z)
        # Rotation matrix R = Ry * Rx * Rz
        R = np.array([
            [ca * cc + sa * sb * sc, -ca * sc + sa * sb * cc, sa * cb],
            [cb * sc, cb * cc, -sb],
            [-sa * cc + ca * sb * sc, sa * sc + ca * sb * cc, ca * cb],
        ], dtype=np.float32)

        def crest_wave(lx: float, lz: float) -> float:
            if erode_top <= 0.0:
                return 0.0
            wx = lx + cx + seed * 1.7
            wz = lz + cz + seed * 2.3
            return erode_top * (
                0.50 * math.sin(wx * 1.15 + wz * 0.85)
                + 0.30 * math.cos(wx * 2.6 - wz * 1.9)
                + 0.20 * math.sin(wx * 5.2 + wz * 4.7)
            )

        verts_all = []
        idxs_all = []
        base = 0
        col = np.array(color, dtype=np.float32)

        for n_t, u_t, v_t, off_t, ulen, vlen in faces:
            nv = np.array(n_t, dtype=np.float32)
            uv = np.array(u_t, dtype=np.float32)
            vv = np.array(v_t, dtype=np.float32)
            ov = np.array(off_t, dtype=np.float32)

            nu = max(1, int(subdiv * max(1.0, min(6.0, ulen * 0.45)))) if erode_top > 0 else 1
            nv_seg = max(1, int(subdiv * max(1.0, min(4.0, vlen * 0.45)))) if erode_top > 0 else 1

            rw_n = R @ nv
            rw_t = R @ uv

            for iy in range(nv_seg + 1):
                fv = iy / nv_seg - 0.5
                for ix in range(nu + 1):
                    fu = ix / nu - 0.5
                    lp = ov + uv * (fu * ulen) + vv * (fv * vlen)
                    if erode_top > 0.0 and lp[1] > 0.0:
                        # Slump & erode upper rim organically (eliminates razor-straight edges!)
                        top_t = min(1.0, max(0.0, (lp[1] / max(0.05, hy))))
                        w = crest_wave(float(lp[0]), float(lp[2]))
                        lp[1] += w * top_t
                        lp[0] += math.sin(lp[2] * 1.8 + seed) * erode_top * 0.32 * top_t
                    wp = (R @ lp) + np.array([cx, cy, cz], dtype=np.float32)
                    tu = (fu + 0.5) * ulen * uv_scale
                    tv = (fv + 0.5) * vlen * uv_scale
                    verts_all.append(np.concatenate([wp, rw_n, [tu, tv], rw_t, col]))

            stride = nu + 1
            for iy in range(nv_seg):
                for ix in range(nu):
                    i0 = base + iy * stride + ix
                    i1 = i0 + 1
                    i2 = i0 + stride + 1
                    i3 = i0 + stride
                    idxs_all.extend([i0, i1, i2, i0, i2, i3])
            base += (nu + 1) * (nv_seg + 1)

        self.add_raw(np.asarray(verts_all, dtype=np.float32), np.asarray(idxs_all, dtype=np.uint32))

    def add_pillow(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        rot_y: float = 0.0,
        rot_z: float = 0.0,
        color: Tuple[float, float, float] = (0.86, 0.80, 0.70),
        uv_scale: float = 1.6,
    ):
        """Sculpted rounded burlap sandbag pillow (no boxy edges, stacks tight!)."""
        cx, cy, cz = center
        rx, ry, rz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        rings, segs = 6, 10
        ca, sa = math.cos(rot_y), math.sin(rot_y)
        cc, sc = math.cos(rot_z), math.sin(rot_z)
        R = np.array([
            [ca * cc, -ca * sc, sa],
            [sc, cc, 0.0],
            [-sa * cc, sa * sc, ca],
        ], dtype=np.float32)
        col = np.array(color, dtype=np.float32)
        verts = []
        idxs = []
        for ir in range(rings + 1):
            phi = math.pi * (ir / rings - 0.5)
            cp, sp = math.cos(phi), math.sin(phi)
            # Superellipsoid pillow pinch makes realistic sagging sandbag corners
            py = math.copysign(abs(sp) ** 0.72, sp) * ry
            rad_h = (abs(cp) ** 0.78)
            for iseg in range(segs + 1):
                th = 2.0 * math.pi * (iseg / segs)
                ct, st = math.cos(th), math.sin(th)
                px = math.copysign(abs(ct) ** 0.82, ct) * rx * rad_h
                pz = math.copysign(abs(st) ** 0.82, st) * rz * rad_h
                # Slight organic center sag
                sag = -0.015 * math.cos(px * 4.5) * (1.0 - abs(sp))
                lp = np.array([px, py + sag, pz], dtype=np.float32)
                ln = np.array([px / max(0.05, rx * rx), py / max(0.05, ry * ry), pz / max(0.05, rz * rz)], dtype=np.float32)
                nlen = float(np.linalg.norm(ln))
                ln = ln / max(1e-4, nlen)
                lt = np.array([-st, 0.0, ct], dtype=np.float32)
                wp = R @ lp + np.array([cx, cy, cz], dtype=np.float32)
                wn = R @ ln
                wt = R @ lt
                verts.append(np.concatenate([wp, wn, [(iseg / segs) * uv_scale, (ir / rings) * uv_scale], wt, col]))
        stride = segs + 1
        for ir in range(rings):
            for iseg in range(segs):
                i0 = ir * stride + iseg
                i1 = i0 + 1
                i2 = i0 + stride + 1
                i3 = i0 + stride
                idxs.extend([i0, i2, i1, i0, i3, i2])
        self.add_raw(np.asarray(verts, dtype=np.float32), np.asarray(idxs, dtype=np.uint32))

    def add_cylinder(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: float,
        segs: int = 10,
        color: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        uv_scale: float = 1.0,
    ):
        a = np.array(p0, dtype=np.float32)
        b = np.array(p1, dtype=np.float32)
        axis = b - a
        length = float(np.linalg.norm(axis))
        if length < 1e-4:
            return
        up = axis / length
        ref = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(up[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        right = np.cross(up, ref)
        right /= max(1e-5, float(np.linalg.norm(right)))
        fwd = np.cross(right, up)
        col = np.array(color, dtype=np.float32)

        verts = []
        idxs = []
        for i in range(segs + 1):
            th = 2.0 * math.pi * (i / segs)
            ct, st = math.cos(th), math.sin(th)
            radial = right * ct + fwd * st
            tang = -right * st + fwd * ct
            v0 = a + radial * r0
            v1 = b + radial * r1
            u = (i / segs) * uv_scale
            verts.append(np.concatenate([v0, radial, [u, 0.0], tang, col]))
            verts.append(np.concatenate([v1, radial, [u, length * uv_scale], tang, col]))
        for i in range(segs):
            k = i * 2
            idxs.extend([k, k + 2, k + 3, k, k + 3, k + 1])
        self.add_raw(np.asarray(verts, dtype=np.float32), np.asarray(idxs, dtype=np.uint32))

    def add_terrain_grid(
        self,
        x0: float, x1: float, z0: float, z1: float,
        nx: int, nz: int,
        height_fn,
        uv_scale: float = 0.25,
        color_fn=None,
    ):
        xs = np.linspace(x0, x1, nx + 1, dtype=np.float32)
        zs = np.linspace(z0, z1, nz + 1, dtype=np.float32)
        H = np.zeros((nz + 1, nx + 1), dtype=np.float32)
        for iz in range(nz + 1):
            for ix in range(nx + 1):
                H[iz, ix] = float(height_fn(float(xs[ix]), float(zs[iz])))

        dx = (x1 - x0) / nx
        dz = (z1 - z0) / nz
        verts = []
        idxs = []
        for iz in range(nz + 1):
            for ix in range(nx + 1):
                x, z = float(xs[ix]), float(zs[iz])
                y = float(H[iz, ix])
                hl = float(H[iz, max(0, ix - 1)])
                hr = float(H[iz, min(nx, ix + 1)])
                hd = float(H[max(0, iz - 1), ix])
                hu = float(H[min(nz, iz + 1), ix])
                n = np.array([hl - hr, 2.0 * dx, hd - hu], dtype=np.float32)
                n /= max(1e-5, float(np.linalg.norm(n)))
                t = np.array([1.0, (hr - hl) / max(1e-4, 2.0 * dx), 0.0], dtype=np.float32)
                t /= max(1e-5, float(np.linalg.norm(t)))
                col = np.array(color_fn(x, y, z) if color_fn else (1.0, 1.0, 1.0), dtype=np.float32)
                verts.append(np.concatenate([[x, y, z], n, [x * uv_scale, z * uv_scale], t, col]))

        stride = nx + 1
        for iz in range(nz):
            for ix in range(nx):
                i0 = iz * stride + ix
                i1 = i0 + 1
                i2 = i0 + stride + 1
                i3 = i0 + stride
                idxs.extend([i0, i3, i2, i0, i2, i1])
        self.add_raw(np.asarray(verts, dtype=np.float32), np.asarray(idxs, dtype=np.uint32))

    def build(self) -> MeshBatch | None:
        if not self._verts:
            return None
        return MeshBatch(
            material=self.material,
            vertices=np.vstack(self._verts),
            indices=np.concatenate(self._idxs),
            pom_scale=self.pom_scale,
            emissive=self.emissive,
            cast_shadow=self.cast_shadow,
        )


def _acc(pool: Dict[str, _GeomAcc], key: str, mat: str, pom: float = 0.035, emissive=(0.0, 0.0, 0.0), cast_shadow: bool = True) -> _GeomAcc:
    if key not in pool:
        pool[key] = _GeomAcc(mat, pom, emissive, cast_shadow)
    return pool[key]


def _add_sandbag_stack(pool: Dict[str, _GeomAcc], x0: float, z0: float, x1: float, z1: float, base_y: float, rows: int, seed: int = 1):
    """Tightly interlocked burlap sandbag breastwork (bagH = 0.145m — zero light leaks!)."""
    rng = np.random.default_rng(seed)
    dx, dz = x1 - x0, z1 - z0
    length = math.hypot(dx, dz)
    if length < 0.3:
        return
    yaw = math.atan2(-dz, dx)
    bag_len = 0.56
    bag_h = 0.145
    bag_w = 0.34
    cols = max(1, int(round(length / (bag_len * 0.88))))
    acc = _acc(pool, "hessian_230", "hessian_230", pom=0.042)
    for r in range(rows):
        offset = 0.5 if (r % 2 == 1) else 0.0
        for c in range(cols):
            t = (c + 0.5 + offset * 0.45) / max(1, cols)
            if t > 1.02:
                continue
            bx = x0 + dx * t + float(rng.uniform(-0.02, 0.02))
            bz = z0 + dz * t + float(rng.uniform(-0.02, 0.02))
            by = base_y + (r + 0.46) * bag_h
            tint = float(rng.uniform(0.68, 0.86))
            acc.add_pillow(
                (bx, by, bz),
                (bag_len * float(rng.uniform(0.95, 1.06)), bag_h * 1.18, bag_w),
                rot_y=yaw + float(rng.uniform(-0.07, 0.07)),
                rot_z=float(rng.uniform(-0.05, 0.05)),
                color=(tint, tint * 0.93, tint * 0.80),
            )


def _add_jagged_rubble_scatter(pool: Dict[str, _GeomAcc], cx: float, cy: float, cz: float, rx: float, rz: float, count: int, mat: str, seed: int):
    rng = np.random.default_rng(seed)
    acc = _acc(pool, mat, mat, pom=0.03)
    for _ in range(count):
        px = cx + float(rng.uniform(-rx, rx))
        pz = cz + float(rng.uniform(-rz, rz))
        sx = float(rng.uniform(0.09, 0.32))
        sy = float(rng.uniform(0.05, 0.16))
        sz = float(rng.uniform(0.09, 0.28))
        sh = float(rng.uniform(0.45, 0.82))
        acc.add_box(
            (px, cy + sy * 0.38, pz),
            (sx, sy, sz),
            uv_scale=1.2,
            rot_y=float(rng.uniform(0, 6.28)),
            rot_x=float(rng.uniform(-0.35, 0.35)),
            rot_z=float(rng.uniform(-0.35, 0.35)),
            color=(sh, sh * 0.94, sh * 0.88),
        )


def _add_grass_and_roots(pool: Dict[str, _GeomAcc], cx: float, cy: float, cz: float, rx: float, rz: float, count: int, seed: int):
    rng = np.random.default_rng(seed)
    acc = _acc(pool, "grass_tufts", "bark_brown_02", pom=0.01, cast_shadow=False)
    for _ in range(count):
        px = cx + float(rng.uniform(-rx, rx))
        pz = cz + float(rng.uniform(-rz, rz))
        blades = int(rng.integers(3, 6))
        for _ in range(blades):
            ang = float(rng.uniform(0, 6.28))
            h = float(rng.uniform(0.18, 0.44))
            lean = float(rng.uniform(0.06, 0.22))
            p0 = (px, cy - 0.03, pz)
            p1 = (px + math.cos(ang) * lean, cy + h, pz + math.sin(ang) * lean)
            g = float(rng.uniform(0.24, 0.40))
            acc.add_cylinder(p0, p1, 0.018, 0.004, segs=4, color=(g * 0.78, g * 0.95, g * 0.56))


def _add_sagging_wire(pool: Dict[str, _GeomAcc], p0: Tuple[float, float, float], p1: Tuple[float, float, float], sag: float, segs: int = 12):
    acc = _acc(pool, "wire_dark", "gunmetal", pom=0.0, cast_shadow=False)
    pts = []
    for i in range(segs + 1):
        t = i / segs
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t - sag * 4.0 * t * (1.0 - t)
        z = p0[2] + (p1[2] - p0[2]) * t
        pts.append((x, y, z))
    for i in range(segs):
        acc.add_cylinder(pts[i], pts[i + 1], 0.014, 0.014, segs=4, color=(0.14, 0.14, 0.15))


def build_soldier_mesh(faction: str) -> MeshBatch:
    """Organic hunched combat soldier (zero waist gap: connected pelvis, tunic skirt, pith/M1 helmet, rifle)."""
    acc = _GeomAcc("cloth_vm", pom_scale=0.02)
    is_vm = faction == "VM"
    tunic = (0.32, 0.35, 0.23) if is_vm else (0.29, 0.32, 0.25)
    pants = (0.26, 0.28, 0.20) if is_vm else (0.25, 0.26, 0.21)
    helm = (0.28, 0.32, 0.19) if is_vm else (0.21, 0.24, 0.20)
    skin = (0.56, 0.42, 0.32)
    steel = (0.14, 0.15, 0.17)
    wood = (0.30, 0.17, 0.09)

    # Planted tactical stance legs extending deeply up into pelvis/tunic skirt (ZERO hip gap!)
    acc.add_cylinder((-0.14, 0.0, 0.05), (-0.16, 0.44, 0.10), 0.072, 0.088, 9, pants)
    acc.add_cylinder((-0.16, 0.44, 0.10), (-0.11, 0.90, 0.01), 0.090, 0.105, 9, pants)
    acc.add_cylinder((0.15, 0.0, -0.07), (0.16, 0.44, 0.00), 0.072, 0.088, 9, pants)
    acc.add_cylinder((0.16, 0.44, 0.00), (0.11, 0.90, -0.01), 0.090, 0.105, 9, pants)
    # Boots
    acc.add_box((-0.14, 0.06, 0.09), (0.11, 0.11, 0.24), color=(0.14, 0.12, 0.10))
    acc.add_box((0.15, 0.06, -0.03), (0.11, 0.11, 0.24), color=(0.14, 0.12, 0.10))

    # Pelvis, leather belt, ammo pouches & tunic skirt overlapping thighs cleanly
    acc.add_pillow((0.0, 0.84, 0.01), (0.40, 0.26, 0.27), color=tunic)
    acc.add_pillow((0.0, 0.93, 0.01), (0.41, 0.08, 0.28), color=(0.20, 0.16, 0.11))  # combat belt
    # Hunched torso & shoulder rigging
    acc.add_pillow((0.0, 1.12, 0.03), (0.43, 0.44, 0.28), rot_z=0.02, color=tunic)
    acc.add_pillow((0.0, 1.28, 0.06), (0.49, 0.20, 0.27), color=tunic)
    # Field pack + Viet Minh dusty-cream night-IFF cloth sash
    acc.add_pillow((0.0, 1.12, -0.15), (0.31, 0.36, 0.17), color=(0.34, 0.29, 0.20))
    if is_vm:
        acc.add_pillow((0.0, 1.22, -0.22), (0.24, 0.08, 0.07), color=(0.74, 0.70, 0.60))

    # Neck, Head & Helmet hunched forward
    acc.add_cylinder((0.0, 1.32, 0.06), (0.0, 1.43, 0.08), 0.065, 0.060, 8, skin)
    acc.add_pillow((0.0, 1.47, 0.09), (0.19, 0.22, 0.21), color=skin)
    if is_vm:
        acc.add_pillow((0.0, 1.56, 0.09), (0.30, 0.13, 0.32), color=helm)
        acc.add_pillow((0.0, 1.60, 0.09), (0.22, 0.11, 0.23), color=helm)
    else:
        acc.add_pillow((0.0, 1.57, 0.09), (0.25, 0.16, 0.27), color=helm)

    # Arms gripping rifle
    acc.add_cylinder((-0.23, 1.28, 0.05), (-0.18, 1.06, 0.23), 0.062, 0.052, 7, tunic)
    acc.add_cylinder((-0.18, 1.06, 0.23), (-0.02, 1.13, 0.43), 0.050, 0.042, 7, tunic)
    acc.add_cylinder((0.23, 1.28, 0.05), (0.20, 1.07, 0.19), 0.062, 0.052, 7, tunic)
    acc.add_cylinder((0.20, 1.07, 0.19), (0.06, 1.12, 0.27), 0.050, 0.042, 7, tunic)

    # Rifle held forward (+Z in local soldier space)
    acc.add_box((0.02, 1.13, 0.30), (0.045, 0.07, 0.56), color=wood)
    acc.add_cylinder((0.02, 1.16, 0.34), (0.02, 1.16, 0.94), 0.016, 0.013, 7, steel)
    return acc.build()


def build_first_person_weapon_batches(weapon_id: str) -> List[MeshBatch]:
    """Detailed sculpted 1P weapon + realistic cuffed Viet Minh forearm/hand."""
    metal = _GeomAcc("gunmetal", pom_scale=0.01, cast_shadow=False)
    wood = _GeomAcc("walnut", pom_scale=0.01, cast_shadow=False)
    cloth = _GeomAcc("cloth_vm", pom_scale=0.02, cast_shadow=False)

    is_smg = weapon_id in ("sten_mk2", "ppsh41", "mat49")
    is_lunge = weapon_id == "bom_ba_cang"

    if is_lunge:
        wood.add_cylinder((0.0, -0.02, 0.25), (0.0, 0.01, -0.95), 0.022, 0.020, 10, (0.58, 0.48, 0.28))
        metal.add_cylinder((0.0, 0.01, -0.95), (0.0, 0.01, -1.24), 0.032, 0.105, 14, (0.26, 0.28, 0.24))
        for ang in (0.0, 2.094, 4.188):
            px, py = math.cos(ang) * 0.082, 0.01 + math.sin(ang) * 0.082
            metal.add_cylinder((px, py, -1.22), (px * 1.15, py, -1.36), 0.010, 0.008, 6, (0.35, 0.35, 0.36))
    elif is_smg:
        # Authentic cylindrical stamped-steel Sten Mk II / PPSh-41 / MAT-49 SMG!
        metal.add_cylinder((0.0, 0.004, 0.22), (0.0, 0.004, -0.24), 0.024, 0.023, 14, (0.26, 0.28, 0.31))  # round steel receiver tube
        metal.add_cylinder((0.0, 0.005, -0.24), (0.0, 0.005, -0.58), 0.021, 0.019, 14, (0.22, 0.24, 0.27))  # perforated barrel shroud
        metal.add_cylinder((0.0, 0.005, -0.58), (0.0, 0.005, -0.68), 0.011, 0.010, 12, (0.18, 0.20, 0.22))  # protruding barrel
        metal.add_cylinder((0.02, 0.004, -0.05), (0.062, 0.004, -0.05), 0.006, 0.005, 8, (0.36, 0.38, 0.42))  # cocking handle
        if weapon_id == "ppsh41":
            wood.add_box((0.0, -0.050, 0.18), (0.044, 0.086, 0.32), color=(0.52, 0.32, 0.18))
            metal.add_cylinder((0.0, -0.095, -0.18), (0.0, -0.095, -0.24), 0.078, 0.078, 16, (0.24, 0.26, 0.28))
        elif weapon_id == "sten_mk2":
            # Iconic left horizontal Sten 32-round stick magazine + magazine housing collar
            metal.add_box((-0.045, 0.002, -0.23), (0.065, 0.042, 0.054), color=(0.24, 0.26, 0.29))
            metal.add_box((-0.165, 0.002, -0.23), (0.21, 0.026, 0.036), color=(0.20, 0.22, 0.24))
            metal.add_cylinder((0.0, -0.042, 0.16), (0.0, -0.048, 0.38), 0.014, 0.014, 10, (0.22, 0.24, 0.26))  # tubular wire stock
        else:
            metal.add_box((0.0, -0.11, -0.22), (0.028, 0.19, 0.042), rot_x=0.14, color=(0.22, 0.24, 0.26))
        # Crisp rear aperture ring + front blade sight
        metal.add_box((-0.009, 0.036, 0.02), (0.005, 0.018, 0.012), color=(0.20, 0.22, 0.24))
        metal.add_box((0.009, 0.036, 0.02), (0.005, 0.018, 0.012), color=(0.20, 0.22, 0.24))
        metal.add_box((0.0, 0.034, -0.57), (0.004, 0.020, 0.007), color=(0.18, 0.20, 0.22))
    else:
        # Mosin-Nagant M44 Carbine (1954 Dien Bien Phu Hero Rifle!)
        wood.add_box((0.0, -0.052, 0.22), (0.042, 0.092, 0.34), color=(0.52, 0.30, 0.16))
        wood.add_box((0.0, -0.022, -0.18), (0.046, 0.056, 0.56), color=(0.54, 0.32, 0.17))
        wood.add_cylinder((0.0, 0.008, -0.05), (0.0, 0.006, -0.50), 0.023, 0.019, 12, (0.50, 0.29, 0.15))
        metal.add_cylinder((0.0, 0.010, 0.08), (0.0, 0.010, -0.16), 0.021, 0.019, 12, (0.28, 0.31, 0.35))
        metal.add_cylinder((0.0, 0.010, -0.16), (0.0, 0.010, -0.78), 0.014, 0.010, 12, (0.26, 0.29, 0.33))
        metal.add_cylinder((0.0, 0.003, -0.26), (0.0, 0.003, -0.29), 0.025, 0.025, 12, (0.34, 0.36, 0.40))
        metal.add_cylinder((0.0, 0.003, -0.49), (0.0, 0.003, -0.52), 0.022, 0.022, 12, (0.34, 0.36, 0.40))
        metal.add_cylinder((0.016, 0.012, -0.02), (0.072, -0.004, -0.01), 0.007, 0.006, 8, (0.40, 0.42, 0.46))
        metal.add_pillow((0.078, -0.006, -0.01), (0.024, 0.024, 0.024), color=(0.42, 0.44, 0.48))
        metal.add_cylinder((0.024, 0.004, -0.30), (0.022, 0.004, -0.68), 0.006, 0.004, 6, (0.30, 0.32, 0.36))
        metal.add_box((-0.011, 0.036, -0.16), (0.006, 0.016, 0.042), color=(0.20, 0.22, 0.24))
        metal.add_box((0.011, 0.036, -0.16), (0.006, 0.016, 0.042), color=(0.20, 0.22, 0.24))
        metal.add_box((0.0, 0.034, -0.74), (0.004, 0.024, 0.010), color=(0.18, 0.20, 0.22))
        metal.add_cylinder((0.0, 0.032, -0.73), (0.0, 0.032, -0.755), 0.014, 0.014, 10, (0.24, 0.26, 0.28))

    # Realistic 1P Left Forearm Cloth Cuff & Weathered Support Hand gripping forend
    cloth.add_cylinder((-0.15, -0.22, 0.14), (-0.045, -0.065, -0.26), 0.056, 0.044, 10, (0.34, 0.36, 0.25))
    cloth.add_pillow((-0.048, -0.072, -0.25), (0.105, 0.095, 0.068), rot_z=0.35, color=(0.28, 0.30, 0.21))
    cloth.add_pillow((-0.018, -0.038, -0.32), (0.072, 0.060, 0.092), color=(0.60, 0.45, 0.35))
    cloth.add_cylinder((0.12, -0.20, 0.28), (0.025, -0.068, 0.04), 0.052, 0.042, 10, (0.33, 0.35, 0.24))
    cloth.add_pillow((0.018, -0.052, 0.02), (0.066, 0.058, 0.082), color=(0.58, 0.44, 0.34))

    out = []
    for g in (metal, wood, cloth):
        b = g.build()
        if b is not None:
            out.append(b)
    return out


def build_hill_a1_theater(act: int = 4) -> TheaterScene:
    """
    Constructs Hill A1 (Eliane 2, Dien Bien Phu 1954) in OpenGL Y-up meters:
      - Act 1: Night Staging Wet Red-Clay Trench under hanging 2600K parachute flare
      - Act 2: Crater Slope & Forward Concrete Pillbox Assault
      - Act 3: 960 kg TNT Underground Mine Hold & Blast Crater
      - Act 4: Dark Underground Bunker ('Ham Ngam') -> Blazing Dawn Summit Flag (Hero Bodycam Doorway!)
    """
    pool: Dict[str, _GeomAcc] = {}
    colliders: List[Tuple[np.ndarray, np.ndarray, int]] = []
    soldiers: List[DynamicSoldier] = []

    def add_col(cx, cy, cz, sx, sy, sz, surf=2):
        mn = np.array([cx - sx * 0.5, cy - sy * 0.5, cz - sz * 0.5], dtype=np.float32)
        mx = np.array([cx + sx * 0.5, cy + sy * 0.5, cz + sz * 0.5], dtype=np.float32)
        colliders.append((mn, mx, surf))

    # 1. Sculpted wet red-clay hillside terrain with organic bomb craters & trench cut
    def terrain_h(x: float, z: float) -> float:
        # Uphill toward -Z (summit at z = -34m)
        slope = max(0.0, (-z - 4.0) * 0.14)
        # Main zigzag trench cut around x in [-1.5, 1.5], z in [6, -18]
        trench_cx = math.sin(z * 0.22) * 1.4
        dist_trench = abs(x - trench_cx)
        trench_cut = -1.65 * math.exp(-((dist_trench / 1.35) ** 4)) if (-19.0 < z < 8.5) else 0.0
        # Act 3 960kg TNT Crater centered around (0, -20)
        d_crater = math.hypot(x - 1.2, z + 20.0)
        crater = -2.2 * math.exp(-((d_crater / 4.2) ** 2)) + 0.65 * math.exp(-(((d_crater - 4.8) / 1.4) ** 2))
        # Natural wet hillside undulations
        undul = 0.24 * math.sin(x * 0.35 + z * 0.28) + 0.12 * math.cos(x * 0.9 - z * 0.7)
        # Flat concrete threshold around Act 4 Bunker (z in [-28, -36], x in [-4.5, 4.5])
        if -38.0 < z < -25.0 and abs(x) < 6.0:
            blend = max(0.0, min(1.0, (min(abs(x - (-6.0)), abs(x - 6.0)) / 2.0)))
            return (slope + undul) * (1.0 - blend) + 3.4 * blend
        return slope + trench_cut + crater + undul

    t_acc = _acc(pool, "red_clay_trench", "red_clay_trench", pom=0.048)
    t_acc.add_terrain_grid(
        -28.0, 28.0, -48.0, 14.0, 72, 76, terrain_h, uv_scale=0.35,
        color_fn=lambda x, y, z: (0.76, 0.66, 0.58) if y < 0.2 else (0.86, 0.78, 0.70),
    )

    # Distant Northwest Vietnam mountain ridges (smooth multi-harmonic silhouettes!)
    m_acc = _acc(pool, "mountain_ridges", "brown_mud_02", pom=0.0, cast_shadow=False)
    for ring_r, h_base, col in [(68.0, 14.0, (0.28, 0.31, 0.34)), (95.0, 24.0, (0.36, 0.39, 0.43))]:
        segs = 64
        verts, idxs = [], []
        for i in range(segs + 1):
            ang = -math.pi * 1.15 + (math.pi * 1.30) * (i / segs)
            mx = math.sin(ang) * ring_r
            mz = -math.cos(ang) * ring_r - 12.0
            mh = h_base + 5.5 * math.sin(ang * 3.0 + 0.5) + 3.2 * math.cos(ang * 7.0 - 0.8) + 1.8 * math.sin(ang * 13.0)
            verts.append([mx, -2.0, mz, 0, 1, 0, i * 0.2, 0.0, 1, 0, 0, col[0], col[1], col[2]])
            verts.append([mx, mh, mz, 0, 1, 0, i * 0.2, 1.0, 1, 0, 0, col[0], col[1], col[2]])
        for i in range(segs):
            k = i * 2
            idxs.extend([k, k + 2, k + 3, k, k + 3, k + 1])
        m_acc.add_raw(np.asarray(verts, dtype=np.float32), np.asarray(idxs, dtype=np.uint32))

    # 2. ACT 1 — Wet Red-Clay Staging Trench: Continuous slumped revetments, duckboards, timber shoring
    clay_acc = _acc(pool, "red_clay_walls", "red_clay_trench", pom=0.032)
    plank_acc = _acc(pool, "brown_planks_04", "brown_planks_04", pom=0.032)
    bark_acc = _acc(pool, "bark_brown_02", "bark_brown_02", pom=0.034)

    for iz in range(18):
        z = 7.0 - iz * 1.32
        cx = math.sin(z * 0.22) * 1.4
        y_fl = terrain_h(cx, z)
        plank_acc.add_box((cx, y_fl + 0.04, z), (1.32, 0.06, 1.36), uv_scale=0.8, color=(0.64, 0.56, 0.48))
        # Left & Right sloped overlapping earth revetments (zero sharp vertical corner seams!)
        for side in (-1.0, 1.0):
            wx = cx + side * 1.24
            clay_acc.add_box(
                (wx, y_fl + 0.92, z), (0.86, 1.88, 1.62),
                uv_scale=0.52, rot_z=side * -0.11, color=(0.74, 0.64, 0.56), erode_top=0.22, subdiv=2, seed=iz * 7 + int(side > 0),
            )
            add_col(wx, y_fl + 0.92, z, 0.86, 1.88, 1.62, surf=2)
            if iz % 2 == 0:
                bark_acc.add_cylinder((cx + side * 0.82, y_fl, z), (cx + side * 0.96, y_fl + 1.82, z), 0.078, 0.068, 7, (0.58, 0.48, 0.38))
                plank_acc.add_box((cx + side * 0.86, y_fl + 0.52, z), (0.08, 0.22, 1.48), color=(0.56, 0.46, 0.36))
                plank_acc.add_box((cx + side * 0.90, y_fl + 1.08, z), (0.08, 0.22, 1.48), color=(0.52, 0.43, 0.34))

    # Stacked burlap sandbag parapets on trench lip + grass tufts + mud rubble
    _add_sandbag_stack(pool, -0.9, 1.5, 1.8, -0.5, terrain_h(0.5, 0.5) + 1.65, rows=4, seed=101)
    _add_sandbag_stack(pool, -2.5, -5.5, -1.2, -9.5, terrain_h(-1.8, -7.5) + 1.55, rows=4, seed=102)
    _add_sandbag_stack(pool, 1.4, -7.0, 2.8, -11.5, terrain_h(2.1, -9.2) + 1.55, rows=4, seed=103)
    _add_grass_and_roots(pool, 0.0, terrain_h(0.0, 2.0) + 1.65, 2.0, 2.8, 7.0, 65, seed=201)
    _add_jagged_rubble_scatter(pool, 0.0, terrain_h(0.0, 1.0) + 0.05, 1.0, 1.1, 6.5, 42, "brown_mud_02", seed=202)

    # Ammo crates & storm lantern post in Act 1 staging trench
    t_y0 = terrain_h(math.sin(3.5 * 0.22) * 1.4, 3.5)
    plank_acc.add_box((0.72, t_y0 + 0.26, 3.2), (0.58, 0.38, 0.42), rot_y=0.22, color=(0.55, 0.50, 0.36))
    plank_acc.add_box((-0.68, t_y0 + 0.22, 1.8), (0.52, 0.34, 0.38), rot_y=-0.35, color=(0.52, 0.48, 0.34))

    # Hanging 2600K Parachute Flare (Act 1/2 illumination source with 4 shroud cords + canopy)
    flare_pos = np.array([-2.2, 9.8, -6.5], dtype=np.float32)
    em_flare = _acc(pool, "flare_glow", "hessian_230", pom=0.0, emissive=(16.0, 11.5, 5.2), cast_shadow=False)
    em_flare.add_pillow(tuple(flare_pos), (0.28, 0.32, 0.28), color=(1.0, 0.92, 0.72))
    # Parachute canopy + 4 shroud lines
    chute_acc = _acc(pool, "chute_canopy", "hessian_230", pom=0.0, cast_shadow=False)
    chute_acc.add_pillow((float(flare_pos[0]), float(flare_pos[1]) + 1.6, float(flare_pos[2])), (1.6, 0.55, 1.6), color=(0.76, 0.72, 0.64))
    for ang in (0.4, 1.97, 3.54, 5.11):
        _add_sagging_wire(
            pool,
            (float(flare_pos[0]), float(flare_pos[1]) + 0.14, float(flare_pos[2])),
            (float(flare_pos[0]) + math.cos(ang) * 0.72, float(flare_pos[1]) + 1.45, float(flare_pos[2]) + math.sin(ang) * 0.72),
            sag=0.04, segs=5,
        )

    # 3. ACT 2 — Forward Concrete Pillbox & Firing Slit
    pb_y = terrain_h(0.5, -15.5)
    brick_acc = _acc(pool, "bunker_brick", "bunker_brick", pom=0.055)
    brick_acc.add_box((-1.8, pb_y + 1.1, -15.5), (1.9, 2.2, 2.8), color=(0.74, 0.70, 0.66), erode_top=0.14, subdiv=2, seed=301)
    brick_acc.add_box((2.1, pb_y + 1.1, -15.5), (1.9, 2.2, 2.8), color=(0.74, 0.70, 0.66), erode_top=0.14, subdiv=2, seed=302)
    brick_acc.add_box((0.15, pb_y + 2.1, -15.5), (5.9, 0.68, 3.2), color=(0.70, 0.66, 0.62), erode_top=0.18, subdiv=2, seed=303)
    add_col(-1.8, pb_y + 1.1, -15.5, 1.9, 2.2, 2.8, surf=3)
    add_col(2.1, pb_y + 1.1, -15.5, 1.9, 2.2, 2.8, surf=3)

    # 4. ACT 4 — HERO BODYCAM SHOWPIECE: DARK UNDERGROUND BUNKER ('HAM NGAM') -> BLAZING DAWN SUMMIT!
    # Floor at y = 3.40m, Bunker spans x in [-3.4, +3.4], z in [-27.5 (back), -31.8 (jagged doorway)]
    # Looking toward -Z through jagged broken-brick doorway out onto sandbags, flagpole & misty dawn mountains!
    by = 3.40
    # Concrete / packed earth bunker floor
    mud_acc = _acc(pool, "brown_mud_02", "brown_mud_02", pom=0.046)
    mud_acc.add_box((0.0, by - 0.15, -31.0), (11.5, 0.32, 13.0), uv_scale=0.55, color=(0.66, 0.62, 0.58))

    # Solid Bunker Roof (CASTS TRUE SHADOWS! Stops direct sun from bleaching 1P Mosin!)
    brick_acc.add_box((0.0, by + 2.82, -29.4), (7.6, 0.62, 5.2), uv_scale=0.45, color=(0.68, 0.66, 0.64))
    # Back & Side Bunker Walls (enclose dark interior so SSGI + Volumetric God-Rays shine!)
    brick_acc.add_box((0.0, by + 1.35, -26.8), (7.6, 2.9, 0.55), uv_scale=0.55, color=(0.62, 0.60, 0.58))
    brick_acc.add_box((-3.55, by + 1.35, -29.4), (0.65, 2.9, 5.4), uv_scale=0.55, color=(0.64, 0.62, 0.60))
    brick_acc.add_box((3.55, by + 1.35, -29.4), (0.65, 2.9, 5.4), uv_scale=0.55, color=(0.64, 0.62, 0.60))
    add_col(-3.55, by + 1.35, -29.4, 0.65, 2.9, 5.4, surf=3)
    add_col(3.55, by + 1.35, -29.4, 0.65, 2.9, 5.4, surf=3)

    # Jagged, Chipped Broken-Brick Doorway Jambs (x = -1.25 left, +1.25 right; opening ~2.1m wide!)
    brick_acc.add_box((-2.35, by + 1.35, -31.85), (2.25, 2.9, 0.68), uv_scale=0.65, color=(0.78, 0.72, 0.68))
    brick_acc.add_box((2.35, by + 1.35, -31.85), (2.25, 2.9, 0.68), uv_scale=0.65, color=(0.78, 0.72, 0.68))
    brick_acc.add_box((0.0, by + 2.68, -31.85), (2.8, 0.55, 0.72), uv_scale=0.65, color=(0.74, 0.70, 0.66))
    add_col(-2.35, by + 1.35, -31.85, 2.25, 2.9, 0.68, surf=1)
    add_col(2.35, by + 1.35, -31.85, 2.25, 2.9, 0.68, surf=1)

    # Protruding irregular chipped concrete/masonry chunks along doorway edges (organic battle damage!)
    rng_b = np.random.default_rng(19540507)
    for side in (-1.0, 1.0):
        for h_step in [0.22, 0.56, 1.05, 1.52, 1.98, 2.34]:
            jut = float(rng_b.uniform(0.05, 0.16))
            brick_acc.add_box(
                (side * (1.24 - jut * 0.45), by + h_step, -31.82 + float(rng_b.uniform(-0.07, 0.07))),
                (0.22 + jut, float(rng_b.uniform(0.18, 0.34)), float(rng_b.uniform(0.42, 0.62))),
                uv_scale=0.85, rot_y=float(rng_b.uniform(-0.18, 0.18)), rot_z=float(rng_b.uniform(-0.08, 0.08)),
                color=(0.68, 0.64, 0.60),
            )
    # Splintered diagonal roof timber beam hanging across top-left of doorway
    plank_acc.add_box((-0.45, by + 2.38, -31.65), (1.95, 0.16, 0.18), rot_z=-0.16, rot_y=0.08, color=(0.54, 0.44, 0.35))
    bark_acc.add_cylinder((-1.32, by, -31.35), (-1.28, by + 2.55, -31.35), 0.11, 0.10, 8, (0.52, 0.42, 0.34))
    bark_acc.add_cylinder((1.34, by, -31.35), (1.30, by + 2.55, -31.35), 0.11, 0.10, 8, (0.52, 0.42, 0.34))

    # Tightly stacked sandbag breastwork 4.5m outside bunker doorway + summit command sandbags + Victory Flagpole
    _add_sandbag_stack(pool, -2.3, -36.2, 2.3, -36.2, by - 0.02, rows=7, seed=401)
    _add_sandbag_stack(pool, -3.2, -39.8, -0.4, -40.5, by + 0.15, rows=6, seed=402)
    _add_sandbag_stack(pool, 0.8, -41.0, 3.6, -40.2, by + 0.15, rows=6, seed=403)
    # Summit Flagpole & Red Flag fluttering in dawn mist
    bark_acc.add_cylinder((0.15, by + 0.1, -41.2), (0.18, by + 5.8, -41.2), 0.045, 0.032, 8, (0.42, 0.34, 0.25))
    flag_acc = _acc(pool, "vm_flag", "cloth_vm", pom=0.01, emissive=(0.25, 0.04, 0.03))
    flag_acc.add_box((0.88, by + 5.15, -41.15), (1.42, 0.92, 0.04), rot_y=0.18, color=(0.86, 0.14, 0.10))

    # Dense shattered brick & concrete rubble spilling across bunker threshold & floor!
    _add_jagged_rubble_scatter(pool, 0.0, by - 0.02, -32.2, 2.1, 2.4, 70, "bunker_brick", seed=405)
    _add_jagged_rubble_scatter(pool, 0.0, by - 0.02, -29.8, 2.2, 1.5, 28, "bunker_brick", seed=406)

    # Soldiers (Viet Minh Squadmates + French Garrison Defenders)
    t_cx1 = math.sin(1.4 * 0.22) * 1.4
    t_cx2 = math.sin(-2.8 * 0.22) * 1.4
    soldiers.extend([
        DynamicSoldier("VM_Lead_Tung", "VM", np.array([t_cx1 - 0.32, terrain_h(t_cx1, 1.4) + 0.05, 1.4], dtype=np.float32), math.pi + 0.12, act=1),
        DynamicSoldier("VM_Sapper_Loi", "VM", np.array([t_cx2 + 0.32, terrain_h(t_cx2, -2.8) + 0.05, -2.8], dtype=np.float32), math.pi - 0.10, act=1),
        DynamicSoldier("FR_Rifle_01", "FR", np.array([-1.6, terrain_h(-1.6, -11.2), -11.2], dtype=np.float32), 0.0, act=1),
        DynamicSoldier("FR_Sweeper_02", "FR", np.array([1.9, terrain_h(1.9, -13.4), -13.4], dtype=np.float32), 0.0, act=2),
        DynamicSoldier("FR_Bunker_03", "FR", np.array([0.2, pb_y + 0.05, -16.8], dtype=np.float32), 0.0, act=2),
        DynamicSoldier("VM_Summit_01", "VM", np.array([-1.55, by + 0.02, -35.0], dtype=np.float32), math.pi + 0.12, act=4),
        DynamicSoldier("FR_Summit_01", "FR", np.array([1.85, by + 0.15, -39.6], dtype=np.float32), 0.15, act=4),
    ])
    for s in soldiers:
        s.patrol_origin = s.pos.copy()

    # Act-specific Spawn & Lighting Atmosphere
    if act == 1:
        # Spawn DEEP inside the 195cm wet zigzag red-clay trench looking down the timber-shored corridor!
        sp_z = 4.6
        sp_x = math.sin(sp_z * 0.22) * 1.4
        spawn = np.array([sp_x, terrain_h(sp_x, sp_z) + 0.06, sp_z], dtype=np.float32)
        syaw, spitch = 0.24, 0.03
        # Deep moody night sky lit by warm hanging 2600K parachute flare!
        sun_dir = np.array([-0.38, 0.62, -0.68], dtype=np.float32)
        sun_col = np.array([0.85, 0.74, 0.60], dtype=np.float32)
        sky_z = np.array([0.02, 0.035, 0.065], dtype=np.float32)
        sky_h = np.array([0.09, 0.095, 0.11], dtype=np.float32)
        fog_c = np.array([0.07, 0.075, 0.085], dtype=np.float32)
        fog_d, vol_s, rain, ev = 0.022, 0.45, 0.72, -1.6
        lights = [
            (flare_pos, np.array([32.0, 22.5, 11.5], dtype=np.float32), 28.0),
            (np.array([sp_x + 0.58, terrain_h(sp_x, 2.8) + 0.95, 2.8], dtype=np.float32), np.array([6.5, 3.4, 1.2], dtype=np.float32), 8.5),
            (np.array([0.1, pb_y + 1.2, -15.5], dtype=np.float32), np.array([6.5, 3.2, 1.4], dtype=np.float32), 10.0),
        ]
    elif act == 2:
        spawn = np.array([-0.2, terrain_h(-0.2, -8.5), -8.5], dtype=np.float32)
        syaw, spitch = 0.0, 0.05
        sun_dir = np.array([-0.32, 0.58, -0.74], dtype=np.float32)
        sun_col = np.array([1.45, 1.12, 0.82], dtype=np.float32)
        sky_z = np.array([0.06, 0.08, 0.12], dtype=np.float32)
        sky_h = np.array([0.22, 0.19, 0.17], dtype=np.float32)
        fog_c = np.array([0.14, 0.13, 0.12], dtype=np.float32)
        fog_d, vol_s, rain, ev = 0.022, 0.55, 0.55, 0.0
        lights = [
            (flare_pos, np.array([30.0, 21.5, 12.0], dtype=np.float32), 28.0),
            (np.array([0.1, pb_y + 1.2, -15.5], dtype=np.float32), np.array([8.0, 3.8, 1.5], dtype=np.float32), 11.0),
        ]
    elif act == 3:
        spawn = np.array([-0.3, terrain_h(-0.3, -15.0), -15.0], dtype=np.float32)
        syaw, spitch = 0.02, 0.04
        sun_dir = np.array([0.25, 0.45, -0.85], dtype=np.float32)
        sun_col = np.array([2.2, 1.45, 0.88], dtype=np.float32)
        sky_z = np.array([0.10, 0.09, 0.10], dtype=np.float32)
        sky_h = np.array([0.42, 0.27, 0.18], dtype=np.float32)
        fog_c = np.array([0.22, 0.17, 0.14], dtype=np.float32)
        fog_d, vol_s, rain, ev = 0.024, 0.65, 0.35, 0.8
        lights = [
            (np.array([1.2, terrain_h(1.2, -20.0) + 1.4, -20.0], dtype=np.float32), np.array([24.0, 10.5, 3.2], dtype=np.float32), 18.0),
        ]
    else:
        # ACT 4: DARK UNDERGROUND BUNKER -> BLAZING MISTY 1954 DAWN (AUTHENTIC HIGH-CONTRAST BODYCAM!)
        spawn = np.array([0.08, by, -29.35], dtype=np.float32)
        syaw, spitch = 0.01, 0.02
        sun_dir = np.array([-0.24, 0.36, -0.90], dtype=np.float32)
        sun_col = np.array([4.8, 4.6, 4.4], dtype=np.float32)
        sky_z = np.array([0.78, 0.85, 0.92], dtype=np.float32)
        sky_h = np.array([2.55, 2.48, 2.35], dtype=np.float32)
        fog_c = np.array([0.62, 0.65, 0.68], dtype=np.float32)
        fog_d, vol_s, rain, ev = 0.014, 0.78, 0.0, -1.8
        lights = [
            # Subtle realistic doorway portal bounce (keeps bunker walls dramatically dark so SSGI + Halation POP!)
            (np.array([0.0, by + 1.2, -32.9], dtype=np.float32), np.array([3.2, 3.1, 3.0], dtype=np.float32), 6.2),
            (np.array([-2.8, by + 0.65, -27.8], dtype=np.float32), np.array([1.6, 0.85, 0.38], dtype=np.float32), 4.0),
        ]

    batches = {}
    for k, acc in pool.items():
        b = acc.build()
        if b is not None:
            batches[k] = b

    return TheaterScene(
        theater_id="hill_a1",
        act=act,
        batches=batches,
        soldiers=soldiers,
        breach_walls=[],
        colliders=colliders,
        spawn_pos=spawn,
        spawn_yaw=syaw,
        spawn_pitch=spitch,
        sun_dir=sun_dir / max(1e-5, float(np.linalg.norm(sun_dir))),
        sun_color=sun_col,
        sky_zenith=sky_z,
        sky_horizon=sky_h,
        fog_color=fog_c,
        fog_density=fog_d,
        volumetric_strength=vol_s,
        rain_intensity=rain,
        target_ev100=ev,
        point_lights=lights,
    )


def build_hanoi_1946_theater() -> TheaterScene:
    """
    Constructs Hanoi 19/12/1946 Colonial Street & Shophouse Wall-Breach CQB:
      - Wet cobblestone Hang Dao street, staggered ochre French-Vietnamese shophouses,
      - Crooked green colonial shutters, weathered 1946 Vietnamese shop signs,
      - Sagging telegraph powerlines + snapped dangling cable,
      - Overturned wooden furniture & tram barricade with glowing fire embers,
      - Breachable 14cm party brick walls + French M8 Greyhound Armored Car!
    """
    pool: Dict[str, _GeomAcc] = {}
    colliders: List[Tuple[np.ndarray, np.ndarray, int]] = []
    breach_walls: List[BreachableWall] = []

    def add_col(cx, cy, cz, sx, sy, sz, surf=1):
        mn = np.array([cx - sx * 0.5, cy - sy * 0.5, cz - sz * 0.5], dtype=np.float32)
        mx = np.array([cx + sx * 0.5, cy + sy * 0.5, cz + sz * 0.5], dtype=np.float32)
        colliders.append((mn, mx, surf))

    # 1. Rain-slicked cobblestone street & elevated stone sidewalks
    cobble = _acc(pool, "cobblestone_floor_02", "cobblestone_floor_02", pom=0.044)
    cobble.add_terrain_grid(
        -12.0, 12.0, -46.0, 12.0, 32, 64,
        lambda x, z: (0.16 if abs(x) > 4.6 else 0.0) + 0.03 * math.sin(x * 1.1) * math.cos(z * 0.7),
        uv_scale=0.55,
        color_fn=lambda x, y, z: (0.76, 0.74, 0.72) if abs(x) < 4.6 else (0.84, 0.80, 0.74),
    )

    # Tram rails running along Hang Dao street
    steel = _acc(pool, "gunmetal", "gunmetal", pom=0.01)
    for rx in (-0.75, 0.75):
        steel.add_box((rx, 0.03, -18.0), (0.08, 0.04, 56.0), color=(0.32, 0.34, 0.36))

    # 2. Staggered 1946 Colonial Shophouses ('Nha Ong') on Left (-X) and Right (+X)
    plaster = _acc(pool, "colonial_plaster", "colonial_plaster", pom=0.042)
    brick = _acc(pool, "brick_wall_04", "brick_wall_04", pom=0.048)
    plank = _acc(pool, "brown_planks_04", "brown_planks_04", pom=0.036)
    sign_acc = _acc(pool, "shophouse_sign", "shophouse_sign", pom=0.015)

    rng = np.random.default_rng(19461219)
    heights_l = [7.4, 8.8, 6.9, 9.2, 7.8, 8.4, 7.1]
    heights_r = [8.2, 7.0, 9.0, 7.6, 8.6, 6.8, 8.1]

    for idx in range(7):
        z_c = 4.0 - idx * 6.8
        for side, h_list in [(-1.0, heights_l), (1.0, heights_r)]:
            h = h_list[idx]
            fx = side * 6.6
            # Main shophouse facade & cornice
            plaster.add_box((fx, h * 0.5, z_c), (2.4, h, 6.6), uv_scale=0.32, color=(0.94, 0.90, 0.82))
            brick.add_box((side * 5.32, h + 0.12, z_c), (0.42, 0.34, 6.7), uv_scale=0.7, color=(0.68, 0.58, 0.50))
            brick.add_box((side * 5.32, 3.65, z_c), (0.36, 0.24, 6.7), uv_scale=0.7, color=(0.72, 0.64, 0.56))
            add_col(fx, h * 0.5, z_c, 2.4, h, 6.6, surf=5)

            # 2F Balcony overhang & iron balustrade
            brick.add_box((side * 4.95, 3.55, z_c), (0.95, 0.18, 4.4), color=(0.66, 0.62, 0.58))
            steel.add_box((side * 4.52, 4.05, z_c), (0.06, 0.85, 4.3), color=(0.16, 0.18, 0.19))

            # Crooked green colonial louvred shutters (some hanging off hinges!)
            for wy in (1.75, 4.95):
                for wz_off in (-1.55, 1.55):
                    # Dark shuttered window recess
                    steel.add_box((side * 5.36, wy, z_c + wz_off), (0.14, 1.55, 1.08), color=(0.04, 0.04, 0.05))
                    # Left/right green shutters with organic tilt
                    tilt = float(rng.uniform(-0.14, 0.14)) if rng.random() < 0.45 else 0.0
                    plank.add_box((side * 5.26, wy, z_c + wz_off - 0.64), (0.07, 1.50, 0.48), rot_x=tilt, color=(0.24, 0.42, 0.32))
                    plank.add_box((side * 5.26, wy, z_c + wz_off + 0.64), (0.07, 1.50, 0.48), rot_x=-tilt * 0.7, color=(0.24, 0.42, 0.32))

            # Authentic 1946 weathered Vietnamese shop signs on select facades
            if idx in (1, 3) and side == -1.0:
                sign_acc.add_box((side * 5.24, 3.12, z_c), (0.08, 0.92, 2.6), color=(0.90, 0.88, 0.82))
            if idx == 2 and side == 1.0:
                sign_acc.add_box((side * 5.24, 3.15, z_c), (0.08, 0.92, 2.6), color=(0.88, 0.86, 0.80))

    # 3. Sagging overhead 1946 telegraph & tram powerlines + 1 snapped cable hanging down!
    for z_w in (-1.5, -7.8, -14.2, -21.5, -28.0, -35.0):
        _add_sagging_wire(pool, (-5.4, 5.9, z_w), (5.4, 6.2, z_w - 0.8), sag=0.85, segs=12)
    _add_sagging_wire(pool, (-5.3, 6.1, -6.5), (-3.1, 1.25, -8.2), sag=0.45, segs=10)  # snapped dangling wire

    # Red Viet Minh flag mounted on RIGHT colonial facade (never blocks center sightline!)
    bark = _acc(pool, "bark_brown_02", "bark_brown_02", pom=0.03)
    bark.add_cylinder((5.3, 4.1, -18.5), (3.85, 5.25, -18.5), 0.035, 0.025, 6, (0.45, 0.35, 0.26))
    flag_acc = _acc(pool, "vm_flag", "cloth_vm", pom=0.01, emissive=(0.28, 0.04, 0.03))
    flag_acc.add_box((4.42, 4.55, -18.48), (1.15, 0.78, 0.04), rot_y=0.12, color=(0.86, 0.14, 0.10))

    # 4. Street Barricades: Overturned wooden furniture, stacked sandbags, sandbagged tram car, glowing fire!
    _add_sandbag_stack(pool, -4.4, -5.8, -0.6, -6.4, 0.0, rows=7, seed=501)
    _add_sandbag_stack(pool, 0.8, -11.2, 4.5, -10.5, 0.0, rows=7, seed=502)
    # Overturned wooden cabinets, doors & dining tables forming Hanoi 1946 street barricade
    plank.add_box((-2.2, 0.62, -6.8), (1.85, 1.15, 0.65), rot_y=0.28, rot_z=0.12, color=(0.48, 0.36, 0.25))
    plank.add_box((-0.6, 0.55, -7.2), (1.45, 0.98, 0.18), rot_y=-0.35, rot_x=0.42, color=(0.44, 0.33, 0.23))
    plank.add_box((2.4, 0.65, -11.8), (1.95, 1.12, 0.72), rot_y=-0.22, rot_z=-0.10, color=(0.46, 0.35, 0.24))
    add_col(-2.2, 0.62, -6.8, 2.2, 1.2, 1.0, surf=6)
    add_col(2.4, 0.65, -11.8, 2.2, 1.2, 1.0, surf=6)

    # Barricade burning timber embers (HDR emissive -> SSGI orange bounce + Optical Halation!)
    fire_pos = np.array([-2.9, 0.55, -7.8], dtype=np.float32)
    fire_acc = _acc(pool, "barricade_embers", "bark_brown_02", pom=0.0, emissive=(18.0, 6.2, 1.2), cast_shadow=False)
    fire_acc.add_pillow(tuple(fire_pos), (0.68, 0.42, 0.55), color=(1.0, 0.55, 0.20))

    # 5. French M8 Greyhound Armored Car advancing down Hang Dao (target for Bom Ba Cang!)
    m8_z = -24.5
    steel.add_box((0.4, 0.98, m8_z), (2.25, 1.12, 4.65), rot_y=0.06, color=(0.24, 0.28, 0.23))
    steel.add_box((0.4, 1.72, m8_z + 0.15), (1.45, 0.58, 1.55), rot_y=-0.12, color=(0.22, 0.26, 0.21))
    steel.add_cylinder((0.4, 1.76, m8_z + 0.8), (0.28, 1.78, m8_z + 2.55), 0.06, 0.05, 8, (0.18, 0.20, 0.19))
    for wx in (-1.05, 1.05):
        for wz in (-1.55, 0.05, 1.55):
            steel.add_cylinder((0.4 + wx, 0.44, m8_z + wz), (0.4 + wx + (0.25 if wx > 0 else -0.25), 0.44, m8_z + wz), 0.44, 0.44, 12, (0.09, 0.09, 0.10))
    add_col(0.4, 1.1, m8_z, 2.4, 2.0, 4.8, surf=7)

    # Breachable 14cm brick shophouse interior doorway wall (NH_Breach_01)
    bw_center = np.array([-4.9, 1.15, -9.8], dtype=np.float32)
    bw_size = np.array([0.18, 2.2, 1.35], dtype=np.float32)
    breach_walls.append(BreachableWall("NH_Breach_01", bw_center, bw_size))
    brick.add_box(tuple(bw_center), tuple(bw_size), color=(0.76, 0.52, 0.40))

    # Rich street debris: broken clay roof tiles, smashed bricks, splintered furniture across cobblestones
    _add_jagged_rubble_scatter(pool, 0.0, 0.02, -4.0, 4.2, 7.0, 85, "brick_wall_04", seed=505)
    _add_jagged_rubble_scatter(pool, 0.0, 0.02, -16.0, 4.2, 8.0, 75, "brick_wall_04", seed=506)

    # Soldiers: Viet Minh Tu Ve Thu Do & French Union Patrol
    soldiers = [
        DynamicSoldier("VM_TuVe_Minh", "VM", np.array([2.55, 0.05, -5.2], dtype=np.float32), math.pi - 0.15, act=1),
        DynamicSoldier("VM_TuVe_Lan", "VM", np.array([-2.6, 0.05, -4.8], dtype=np.float32), math.pi + 0.18, act=1),
        DynamicSoldier("FR_Patrol_01", "FR", np.array([-1.7, 0.05, -16.8], dtype=np.float32), 0.08, act=1),
        DynamicSoldier("FR_Patrol_02", "FR", np.array([2.1, 0.05, -19.2], dtype=np.float32), -0.10, act=1),
        DynamicSoldier("FR_Armored_Escort", "FR", np.array([-1.6, 0.05, -25.8], dtype=np.float32), 0.05, act=1),
    ]
    for s in soldiers:
        s.patrol_origin = s.pos.copy()

    batches = {}
    for k, acc in pool.items():
        b = acc.build()
        if b is not None:
            batches[k] = b

    return TheaterScene(
        theater_id="hanoi_1946",
        act=1,
        batches=batches,
        soldiers=soldiers,
        breach_walls=breach_walls,
        colliders=colliders,
        spawn_pos=np.array([-0.15, 0.02, 2.2], dtype=np.float32),
        spawn_yaw=0.02,
        spawn_pitch=0.04,
        sun_dir=np.array([-0.42, 0.54, -0.73], dtype=np.float32) / math.sqrt(0.42**2 + 0.54**2 + 0.73**2),
        sun_color=np.array([2.6, 2.55, 2.48], dtype=np.float32),  # Overcast cold Hanoi Dec 20 dawn (crisp, non-washed!)
        sky_zenith=np.array([0.38, 0.44, 0.50], dtype=np.float32),
        sky_horizon=np.array([1.25, 1.24, 1.20], dtype=np.float32),
        fog_color=np.array([0.34, 0.36, 0.39], dtype=np.float32),
        fog_density=0.015,
        volumetric_strength=0.45,
        rain_intensity=0.58,
        target_ev100=1.2,
        point_lights=[
            (fire_pos + np.array([0.0, 0.45, 0.0], dtype=np.float32), np.array([26.0, 10.5, 2.8], dtype=np.float32), 14.0),
            (np.array([0.4, 2.4, m8_z + 2.5], dtype=np.float32), np.array([9.0, 7.8, 5.2], dtype=np.float32), 12.0),
            (np.array([3.2, 2.6, -12.0], dtype=np.float32), np.array([5.5, 2.8, 1.1], dtype=np.float32), 9.0),
        ],
    )
