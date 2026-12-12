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
from typing import Callable, Dict, List, Optional, Tuple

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
    crouch: float = 0.25
    muzzle_flash: float = 0.0
    hit_flinch: float = 0.0
    suppression: float = 0.0
    fire_timer: float = 1.6
    grenade_timer: float = 9.0
    patrol_origin: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    patrol_phase: float = 0.0
    act: int = 1
    shots_burst: int = 0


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
    max_exposure: float = 2.15
    ground_height_fn: Optional[Callable[[float, float], float]] = None
    flag_pos: Optional[np.ndarray] = None
    m8_pos: Optional[np.ndarray] = None
    breach_wall_batch: Optional[MeshBatch] = None
    m8_batch: Optional[MeshBatch] = None
    flag_batch: Optional[MeshBatch] = None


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


def _add_sandbag_stack(
    pool: Dict[str, _GeomAcc],
    x0: float,
    z0: float,
    x1: float,
    z1: float,
    base_y: float,
    rows: int,
    seed: int = 1,
    colliders: Optional[List[Tuple[np.ndarray, np.ndarray, int]]] = None,
):
    """Tightly interlocked burlap sandbag breastwork (bagH = 0.145m — zero light leaks + real cover collider!)."""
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
            tint = float(rng.uniform(0.66, 0.82))
            acc.add_pillow(
                (bx, by, bz),
                (bag_len * float(rng.uniform(1.04, 1.14)), bag_h * 1.38, bag_w * 1.06),
                rot_y=yaw + float(rng.uniform(-0.06, 0.06)),
                rot_z=float(rng.uniform(-0.04, 0.04)),
                color=(tint, tint * 0.92, tint * 0.78),
            )
    # Solid dark inner burlap core seals microscopic corner pinholes against bright backlight (ZERO light leaks!)
    core_h = max(0.20, rows * bag_h * 0.86)
    acc.add_box(
        ((x0 + x1) * 0.5, base_y + core_h * 0.5 + 0.02, (z0 + z1) * 0.5),
        (max(0.2, length - 0.18), core_h, bag_w * 0.62),
        rot_y=yaw,
        uv_scale=1.2,
        color=(0.48, 0.44, 0.36),
    )
    if colliders is not None:
        # Add real physical cover AABB collider so sandbags block bullets & player movement!
        total_h = max(0.55, rows * bag_h + 0.08)
        mn = np.array([min(x0, x1) - 0.24, base_y - 0.05, min(z0, z1) - 0.24], dtype=np.float32)
        mx = np.array([max(x0, x1) + 0.24, base_y + total_h, max(z0, z1) + 0.24], dtype=np.float32)
        colliders.append((mn, mx, 4))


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
    """Low wind-bent monsoon olive-earth grass tussocks along trench parapets (zero spiky needles!)."""
    rng = np.random.default_rng(seed)
    acc = _acc(pool, "grass_tufts", "bark_brown_02", pom=0.01, cast_shadow=False)
    for _ in range(count):
        px = cx + float(rng.uniform(-rx, rx))
        pz = cz + float(rng.uniform(-rz, rz))
        blades = int(rng.integers(3, 5))
        for _ in range(blades):
            ang = float(rng.uniform(0, 6.28))
            h = float(rng.uniform(0.09, 0.21))
            lean = float(rng.uniform(0.10, 0.22))
            p0 = (px, cy - 0.03, pz)
            p1 = (px + math.cos(ang) * lean, cy + h, pz + math.sin(ang) * lean)
            g = float(rng.uniform(0.32, 0.46))
            acc.add_cylinder(p0, p1, 0.015, 0.005, segs=4, color=(g * 0.82, g * 0.94, g * 0.56))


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
    """Authentic crouched tactical combat soldier (bent knees, forward torso lean, cheek-welded rifle, pith/M1 helmet)."""
    acc = _GeomAcc("cloth_vm", pom_scale=0.022)
    is_vm = faction == "VM"
    tunic = (0.31, 0.34, 0.22) if is_vm else (0.26, 0.29, 0.23)
    pants = (0.25, 0.27, 0.19) if is_vm else (0.23, 0.25, 0.20)
    helm = (0.27, 0.31, 0.18) if is_vm else (0.19, 0.22, 0.18)
    skin = (0.50, 0.38, 0.29)
    steel = (0.12, 0.13, 0.15)
    wood = (0.28, 0.16, 0.08)
    leather = (0.18, 0.14, 0.10)

    # Wide crouched combat stance: front left knee bent forward, rear right leg braced back
    # Left leg (forward knee)
    acc.add_cylinder((-0.17, 0.03, 0.12), (-0.18, 0.39, 0.24), 0.070, 0.086, 9, pants)
    acc.add_cylinder((-0.18, 0.39, 0.24), (-0.11, 0.78, 0.02), 0.088, 0.104, 9, pants)
    # Right leg (rear brace)
    acc.add_cylinder((0.18, 0.03, -0.18), (0.19, 0.38, -0.05), 0.070, 0.086, 9, pants)
    acc.add_cylinder((0.19, 0.38, -0.05), (0.12, 0.78, -0.04), 0.088, 0.104, 9, pants)
    # Muddy rubber-soled canvas/leather combat boots
    acc.add_box((-0.17, 0.05, 0.16), (0.11, 0.10, 0.25), color=(0.14, 0.12, 0.10))
    acc.add_box((0.18, 0.05, -0.14), (0.11, 0.10, 0.25), rot_y=-0.22, color=(0.14, 0.12, 0.10))

    # Pelvis, leather equipment belt, front cartridge pouches & flared tunic hem
    acc.add_pillow((0.0, 0.76, 0.00), (0.41, 0.24, 0.29), color=tunic)
    acc.add_pillow((0.0, 0.84, 0.02), (0.42, 0.08, 0.30), color=leather)
    acc.add_box((-0.13, 0.86, 0.16), (0.10, 0.11, 0.07), color=(0.24, 0.21, 0.14))
    acc.add_box((0.13, 0.86, 0.16), (0.10, 0.11, 0.07), color=(0.24, 0.21, 0.14))

    # Forward-leaning hunched combat torso & shoulder yoke
    acc.add_pillow((0.0, 1.03, 0.07), (0.43, 0.42, 0.28), rot_z=0.03, color=tunic)
    acc.add_pillow((0.0, 1.19, 0.12), (0.49, 0.20, 0.27), color=tunic)
    # Cross-body webbing strap + canvas rucksack
    acc.add_cylinder((-0.14, 1.24, 0.22), (0.14, 0.86, 0.17), 0.022, 0.022, 6, leather)
    acc.add_pillow((0.0, 1.04, -0.11), (0.31, 0.35, 0.17), color=(0.30, 0.26, 0.18))
    if is_vm:
        # Authentic Viet Minh dusty-cream night-IFF identification cloth band on rear pack
        acc.add_pillow((0.0, 1.14, -0.19), (0.24, 0.07, 0.06), color=(0.68, 0.64, 0.54))

    # Tucked neck, head & helmet canted into rifle cheek-weld
    acc.add_cylinder((0.0, 1.24, 0.12), (0.02, 1.34, 0.16), 0.062, 0.058, 8, skin)
    acc.add_pillow((0.02, 1.38, 0.18), (0.18, 0.21, 0.20), color=skin)
    if is_vm:
        # Iconic Viet Minh Pith Helmet (Mu Coi) with camouflage net rim
        acc.add_pillow((0.02, 1.47, 0.18), (0.31, 0.12, 0.33), color=helm)
        acc.add_pillow((0.02, 1.51, 0.18), (0.22, 0.11, 0.23), color=helm)
    else:
        # French Union M1 Steel Helmet (deeper silhouette rim)
        acc.add_pillow((0.02, 1.48, 0.18), (0.26, 0.17, 0.28), color=helm)

    # Tucked combat elbows gripping shouldered rifle
    acc.add_cylinder((-0.23, 1.19, 0.12), (-0.19, 0.99, 0.29), 0.060, 0.050, 7, tunic)
    acc.add_cylinder((-0.19, 0.99, 0.29), (-0.01, 1.10, 0.49), 0.048, 0.040, 7, tunic)
    acc.add_cylinder((0.23, 1.19, 0.11), (0.21, 1.00, 0.24), 0.060, 0.050, 7, tunic)
    acc.add_cylinder((0.21, 1.00, 0.24), (0.08, 1.11, 0.31), 0.048, 0.040, 7, tunic)

    # Shouldered rifle aimed forward (+Z in soldier local space)
    acc.add_box((0.04, 1.13, 0.36), (0.044, 0.068, 0.56), color=wood)
    acc.add_cylinder((0.04, 1.16, 0.40), (0.04, 1.16, 1.00), 0.015, 0.012, 7, steel)
    return acc.build()


def build_first_person_weapon_batches(weapon_id: str) -> List[MeshBatch]:
    """Sculpted historical 1P weapon (tapered walnut stock, blued steel bands/shroud) + anatomical cuffed hands."""
    metal = _GeomAcc("gunmetal", pom_scale=0.012, cast_shadow=False)
    wood = _GeomAcc("walnut", pom_scale=0.014, cast_shadow=False)
    cloth = _GeomAcc("cloth_vm", pom_scale=0.022, cast_shadow=False)

    is_smg = weapon_id in ("sten_mk2", "ppsh41", "mat49")
    is_lunge = weapon_id == "bom_ba_cang"

    if is_lunge:
        # 1946 Hanoi Bom Ba Cang (bamboo pole + conical anti-armor mine + 3 contact prongs)
        wood.add_cylinder((0.0, -0.02, 0.28), (0.0, 0.01, -0.96), 0.022, 0.020, 12, (0.64, 0.52, 0.30))
        for z_node in (0.05, -0.25, -0.55, -0.82):
            wood.add_cylinder((0.0, -0.005, z_node), (0.0, -0.005, z_node - 0.025), 0.025, 0.025, 10, (0.48, 0.38, 0.22))
        metal.add_cylinder((0.0, 0.01, -0.96), (0.0, 0.01, -1.25), 0.032, 0.106, 14, (0.58, 0.62, 0.54))
        for ang in (0.0, 2.094, 4.188):
            px, py = math.cos(ang) * 0.082, 0.01 + math.sin(ang) * 0.082
            metal.add_cylinder((px, py, -1.23), (px * 1.15, py, -1.37), 0.010, 0.008, 6, (0.72, 0.72, 0.74))
    elif is_smg:
        # Authentic stamped-steel WWII SMG (Sten Mk II / PPSh-41 / MAT-49) with cooling vents & machined details
        metal.add_cylinder((0.0, 0.004, 0.22), (0.0, 0.004, -0.24), 0.023, 0.022, 16, (0.76, 0.78, 0.82))
        metal.add_cylinder((0.0, 0.005, -0.24), (0.0, 0.005, -0.56), 0.020, 0.019, 16, (0.68, 0.70, 0.74))
        # Perforated barrel shroud cooling slot rings + welded receiver collar
        metal.add_cylinder((0.0, 0.005, -0.23), (0.0, 0.005, -0.26), 0.025, 0.025, 14, (0.85, 0.86, 0.90))
        for z_vent in (-0.31, -0.37, -0.43, -0.49):
            metal.add_cylinder((0.0, 0.005, z_vent), (0.0, 0.005, z_vent - 0.026), 0.0212, 0.0212, 14, (0.28, 0.30, 0.33))
        metal.add_cylinder((0.0, 0.005, -0.56), (0.0, 0.005, -0.68), 0.0105, 0.0095, 12, (0.62, 0.65, 0.68))
        # Machined bolt slot & steel cocking handle
        metal.add_box((0.020, 0.006, -0.02), (0.008, 0.009, 0.14), color=(0.24, 0.25, 0.27))
        metal.add_cylinder((0.020, 0.004, -0.06), (0.064, 0.004, -0.06), 0.0055, 0.005, 8, (0.88, 0.90, 0.94))
        if weapon_id == "ppsh41":
            wood.add_pillow((0.0, -0.048, 0.19), (0.044, 0.082, 0.34), color=(0.76, 0.56, 0.42))
            metal.add_cylinder((0.0, -0.095, -0.18), (0.0, -0.095, -0.245), 0.078, 0.078, 18, (0.70, 0.72, 0.75))
            metal.add_cylinder((0.0, -0.095, -0.175), (0.0, -0.095, -0.25), 0.052, 0.052, 14, (0.55, 0.58, 0.62))
        elif weapon_id == "sten_mk2":
            # Iconic left horizontal 32-round Sten magazine housing, ribbed mag body & tubular loop stock
            metal.add_box((-0.046, 0.002, -0.22), (0.068, 0.040, 0.056), color=(0.70, 0.72, 0.76))
            metal.add_box((-0.165, 0.002, -0.22), (0.215, 0.024, 0.036), color=(0.58, 0.61, 0.64))
            metal.add_box((-0.165, 0.015, -0.22), (0.195, 0.006, 0.012), color=(0.42, 0.44, 0.46))  # mag rib
            metal.add_box((-0.272, 0.002, -0.22), (0.014, 0.028, 0.040), color=(0.78, 0.80, 0.84))  # baseplate
            metal.add_cylinder((0.0, -0.036, 0.16), (0.0, -0.046, 0.39), 0.013, 0.013, 10, (0.64, 0.66, 0.70))
        else:
            metal.add_box((0.0, -0.11, -0.22), (0.028, 0.19, 0.042), rot_x=0.14, color=(0.64, 0.66, 0.70))
        # Crisp rear aperture ring + hooded front blade sight
        metal.add_box((-0.009, 0.034, 0.02), (0.005, 0.016, 0.012), color=(0.58, 0.60, 0.64))
        metal.add_box((0.009, 0.034, 0.02), (0.005, 0.016, 0.012), color=(0.58, 0.60, 0.64))
        metal.add_box((0.0, 0.032, -0.55), (0.004, 0.020, 0.007), color=(0.54, 0.56, 0.58))
    else:
        # Mosin-Nagant M44 Carbine (1954 Dien Bien Phu Hero Rifle — Rounded Sculpted Walnut + Blued Steel!)
        # Keep rear geometry <= +0.16 so it NEVER clips camera near plane!
        wood.add_pillow((0.0, -0.050, 0.06), (0.044, 0.082, 0.20), color=(0.82, 0.64, 0.50))
        wood.add_cylinder((0.0, -0.032, 0.06), (0.0, -0.018, -0.06), 0.023, 0.026, 12, (0.84, 0.66, 0.52))
        # Rounded tapered lower forend & upper walnut handguard wrapping barrel
        wood.add_cylinder((0.0, -0.014, -0.05), (0.0, -0.008, -0.54), 0.025, 0.019, 14, (0.86, 0.68, 0.54))
        wood.add_cylinder((0.0, 0.008, -0.08), (0.0, 0.006, -0.51), 0.021, 0.0175, 12, (0.80, 0.62, 0.48))
        # Dark blued steel receiver, stepped barrel & barrel clamping bands
        metal.add_cylinder((0.0, 0.010, 0.04), (0.0, 0.010, -0.17), 0.020, 0.0185, 14, (0.72, 0.76, 0.82))
        metal.add_pillow((0.0, 0.010, 0.04), (0.040, 0.040, 0.030), color=(0.56, 0.58, 0.62))  # closed rear receiver tang cap!
        metal.add_cylinder((0.0, 0.010, -0.17), (0.0, 0.010, -0.78), 0.0135, 0.0098, 14, (0.66, 0.70, 0.76))
        metal.add_cylinder((0.0, 0.002, -0.26), (0.0, 0.002, -0.295), 0.0255, 0.0255, 14, (0.86, 0.88, 0.92))
        metal.add_cylinder((0.0, 0.002, -0.49), (0.0, 0.002, -0.525), 0.0225, 0.0225, 14, (0.86, 0.88, 0.92))
        # Polished steel bolt stem & spherical knob
        metal.add_cylinder((0.016, 0.012, -0.02), (0.070, -0.004, -0.01), 0.0065, 0.0055, 10, (0.94, 0.96, 0.98))
        metal.add_pillow((0.076, -0.006, -0.01), (0.022, 0.022, 0.022), color=(0.95, 0.97, 1.0))
        # Iconic folded M44 side cruciform bayonet + hinge collar
        metal.add_cylinder((0.023, 0.004, -0.30), (0.021, 0.004, -0.68), 0.0055, 0.0035, 6, (0.72, 0.75, 0.80))
        # Rear tangent iron sight + hooded M44 globe front sight
        metal.add_box((-0.011, 0.035, -0.17), (0.005, 0.015, 0.044), color=(0.54, 0.56, 0.60))
        metal.add_box((0.011, 0.035, -0.17), (0.005, 0.015, 0.044), color=(0.54, 0.56, 0.60))
        metal.add_box((0.0, 0.033, -0.74), (0.0038, 0.023, 0.009), color=(0.48, 0.50, 0.54))
        metal.add_cylinder((0.0, 0.031, -0.73), (0.0, 0.031, -0.756), 0.014, 0.014, 12, (0.64, 0.66, 0.70))

    # Realistic 1P Khaki Forearm Sleeve, Rolled Cuff, Tapered Wrist, Palm & Curled Fingers!
    sleeve_col = (0.33, 0.35, 0.24)
    cuff_col = (0.27, 0.29, 0.20)
    skin_col = (0.50, 0.37, 0.28)
    # Left support arm
    cloth.add_cylinder((-0.16, -0.22, 0.14), (-0.052, -0.068, -0.24), 0.054, 0.042, 12, sleeve_col)
    cloth.add_pillow((-0.050, -0.068, -0.235), (0.096, 0.088, 0.055), rot_z=0.35, color=cuff_col)
    cloth.add_cylinder((-0.044, -0.062, -0.26), (-0.024, -0.042, -0.31), 0.032, 0.030, 10, skin_col)  # wrist
    cloth.add_pillow((-0.014, -0.034, -0.325), (0.064, 0.048, 0.078), color=skin_col)  # palm
    # Curled fingers & thumb wrapping weapon forend naturally
    for fi, zf in enumerate((-0.30, -0.322, -0.344)):
        cloth.add_cylinder((0.014, -0.044, zf), (0.025, -0.014, zf - 0.006), 0.010, 0.0085, 7, skin_col)
    cloth.add_cylinder((-0.034, -0.026, -0.31), (-0.024, -0.002, -0.345), 0.011, 0.009, 7, skin_col)  # thumb
    # Right trigger arm
    cloth.add_cylinder((0.125, -0.20, 0.28), (0.028, -0.068, 0.05), 0.050, 0.040, 12, sleeve_col)
    cloth.add_pillow((0.028, -0.066, 0.055), (0.090, 0.084, 0.052), rot_z=-0.25, color=cuff_col)
    cloth.add_pillow((0.018, -0.052, 0.015), (0.058, 0.050, 0.072), color=skin_col)
    cloth.add_cylinder((0.018, -0.038, 0.00), (0.012, -0.026, -0.038), 0.0095, 0.008, 7, skin_col)  # trigger finger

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
        plank_acc.add_box((cx, y_fl + 0.04, z), (1.36, 0.06, 1.36), uv_scale=0.8, color=(0.64, 0.56, 0.48))
        # Left & Right sloped overlapping earth revetments pushed back so timber shoring & planks are CLEARLY exposed!
        for side in (-1.0, 1.0):
            wx = cx + side * 1.44
            clay_acc.add_box(
                (wx, y_fl + 0.92, z), (0.88, 1.88, 1.62),
                uv_scale=0.52, rot_z=side * -0.10, color=(0.68, 0.60, 0.52), erode_top=0.18, subdiv=2, seed=iz * 7 + int(side > 0),
            )
            add_col(wx, y_fl + 0.92, z, 0.88, 1.88, 1.62, surf=2)
            # Continuous horizontal weathered timber revetment planks lining both trench walls
            plank_acc.add_box((cx + side * 0.88, y_fl + 0.44, z), (0.09, 0.24, 1.38), rot_z=side * -0.05, color=(0.56, 0.47, 0.37))
            plank_acc.add_box((cx + side * 0.92, y_fl + 0.92, z), (0.09, 0.24, 1.38), rot_z=side * -0.05, color=(0.52, 0.44, 0.35))
            plank_acc.add_box((cx + side * 0.96, y_fl + 1.38, z), (0.09, 0.22, 1.38), rot_z=side * -0.05, color=(0.48, 0.40, 0.32))
            if iz % 2 == 0:
                bark_acc.add_cylinder((cx + side * 0.78, y_fl, z), (cx + side * 0.90, y_fl + 1.84, z), 0.082, 0.070, 8, (0.58, 0.48, 0.38))

    # Grounded burlap sandbag parapets strictly resting FLUSH on LEFT & RIGHT trench lips (ZERO floating air gaps!)
    def _lip_y(z_ref: float) -> float:
        cx_ref = math.sin(z_ref * 0.22) * 1.4
        return terrain_h(cx_ref, z_ref) + 1.76

    _add_sandbag_stack(pool, math.sin(3.8 * 0.22) * 1.4 - 1.32, 3.8, math.sin(-0.4 * 0.22) * 1.4 - 1.32, -0.4, _lip_y(1.7), rows=3, seed=101, colliders=colliders)
    _add_sandbag_stack(pool, math.sin(3.8 * 0.22) * 1.4 + 1.32, 3.8, math.sin(-0.4 * 0.22) * 1.4 + 1.32, -0.4, _lip_y(1.7), rows=3, seed=104, colliders=colliders)
    _add_sandbag_stack(pool, math.sin(-5.5 * 0.22) * 1.4 - 1.32, -5.5, math.sin(-9.8 * 0.22) * 1.4 - 1.32, -9.8, _lip_y(-7.6), rows=4, seed=102, colliders=colliders)
    _add_sandbag_stack(pool, math.sin(-6.8 * 0.22) * 1.4 + 1.32, -6.8, math.sin(-11.5 * 0.22) * 1.4 + 1.32, -11.5, _lip_y(-9.2), rows=4, seed=103, colliders=colliders)
    # Low olive grass tufts strictly on outer left & right parapet shoulders (never floating in trench!)
    _add_grass_and_roots(pool, -2.15, _lip_y(1.0), 1.0, 0.65, 5.5, 22, seed=201)
    _add_grass_and_roots(pool, 2.75, _lip_y(1.0), 1.0, 0.65, 5.5, 22, seed=203)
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
    # Back & Side Bunker Walls (enclose dark interior + full colliders so player can NEVER back out through rear wall!)
    brick_acc.add_box((0.0, by + 1.35, -26.8), (7.6, 2.9, 0.55), uv_scale=0.55, color=(0.62, 0.60, 0.58))
    brick_acc.add_box((-3.55, by + 1.35, -29.4), (0.65, 2.9, 5.4), uv_scale=0.55, color=(0.64, 0.62, 0.60))
    brick_acc.add_box((3.55, by + 1.35, -29.4), (0.65, 2.9, 5.4), uv_scale=0.55, color=(0.64, 0.62, 0.60))
    add_col(0.0, by + 1.35, -26.8, 7.6, 2.9, 0.55, surf=3)
    add_col(-3.55, by + 1.35, -29.4, 0.65, 2.9, 5.4, surf=3)
    add_col(3.55, by + 1.35, -29.4, 0.65, 2.9, 5.4, surf=3)

    # Jagged, Chipped Broken-Brick Doorway Jambs (x = -1.25 left, +1.25 right; opening ~2.1m wide!)
    brick_acc.add_box((-2.35, by + 1.35, -31.85), (2.25, 2.9, 0.68), uv_scale=0.65, color=(0.78, 0.72, 0.68))
    brick_acc.add_box((2.35, by + 1.35, -31.85), (2.25, 2.9, 0.68), uv_scale=0.65, color=(0.78, 0.72, 0.68))
    brick_acc.add_box((0.0, by + 2.68, -31.85), (2.8, 0.55, 0.72), uv_scale=0.65, color=(0.74, 0.70, 0.66))
    add_col(-2.35, by + 1.35, -31.85, 2.25, 2.9, 0.68, surf=1)
    add_col(2.35, by + 1.35, -31.85, 2.25, 2.9, 0.68, surf=1)

    # Asymmetric battle-shattered concrete/brick chunks + twisted exposed iron rebar rods (ZERO uniform Lego blocks!)
    rebar_acc = _acc(pool, "bunker_rebar", "gunmetal", pom=0.0, cast_shadow=True)
    jagged_left = [
        (0.18, 0.24, 0.28, 0.54, 0.14, 0.09),
        (0.66, 0.12, 0.42, 0.46, -0.18, -0.06),
        (1.32, 0.21, 0.22, 0.58, 0.22, 0.11),
        (1.86, 0.09, 0.36, 0.42, -0.12, 0.05),
        (2.38, 0.26, 0.28, 0.62, 0.16, -0.14),
    ]
    jagged_right = [
        (0.26, 0.16, 0.38, 0.50, -0.20, -0.08),
        (0.92, 0.25, 0.24, 0.58, 0.15, 0.10),
        (1.56, 0.11, 0.44, 0.44, -0.14, -0.05),
        (2.18, 0.22, 0.30, 0.56, 0.24, 0.12),
    ]
    for side, chunks in [(-1.0, jagged_left), (1.0, jagged_right)]:
        for h_step, jut, ch_h, ch_d, ry, rz in chunks:
            brick_acc.add_box(
                (side * (1.26 - jut * 0.42), by + h_step, -31.80 + ry * 0.25),
                (0.18 + jut, ch_h, ch_d),
                uv_scale=0.85, rot_y=ry, rot_z=rz,
                color=(0.64, 0.60, 0.56), erode_top=0.05, subdiv=2, seed=int(h_step * 100 + side * 37),
            )
    # Bent protruding rusted iron rebar rods sticking out of blasted doorway lintel & jambs
    rebar_acc.add_cylinder((-1.28, by + 2.32, -31.82), (-0.86, by + 2.18, -31.78), 0.012, 0.010, 6, (0.28, 0.21, 0.17))
    rebar_acc.add_cylinder((1.28, by + 1.62, -31.80), (0.96, by + 1.54, -31.76), 0.011, 0.009, 6, (0.28, 0.21, 0.17))
    rebar_acc.add_cylinder((0.55, by + 2.48, -31.82), (0.38, by + 2.14, -31.78), 0.011, 0.009, 6, (0.26, 0.20, 0.16))
    # Splintered diagonal roof timber beam hanging across top-left of doorway
    plank_acc.add_box((-0.45, by + 2.38, -31.65), (1.95, 0.16, 0.18), rot_z=-0.16, rot_y=0.08, color=(0.54, 0.44, 0.35))
    bark_acc.add_cylinder((-1.32, by, -31.35), (-1.28, by + 2.55, -31.35), 0.11, 0.10, 8, (0.52, 0.42, 0.34))
    bark_acc.add_cylinder((1.34, by, -31.35), (1.30, by + 2.55, -31.35), 0.11, 0.10, 8, (0.52, 0.42, 0.34))

    # Tightly stacked sandbag breastwork 4.5m outside bunker doorway + summit command sandbags + Victory Flagpole
    _add_sandbag_stack(pool, -2.3, -36.2, 2.3, -36.2, by - 0.02, rows=7, seed=401, colliders=colliders)
    _add_sandbag_stack(pool, -3.2, -39.8, -0.4, -40.5, by + 0.15, rows=6, seed=402, colliders=colliders)
    _add_sandbag_stack(pool, 0.8, -41.0, 3.6, -40.2, by + 0.15, rows=6, seed=403, colliders=colliders)
    # Summit Flagpole (static pole) & Dynamic 3D Waving Crimson Victory Flag with Crisp Two-Sided Gold Star!
    bark_acc.add_cylinder((0.15, by + 0.1, -41.2), (0.18, by + 5.8, -41.2), 0.045, 0.032, 8, (0.42, 0.34, 0.25))
    flag_acc = _GeomAcc("hessian_230", pom_scale=0.01, emissive=(0.06, 0.01, 0.005))
    # 5-segment rippling cloth banner (organic wave folds + deep crimson woven burlap/cloth!)
    for fseg in range(5):
        fx0 = 0.04 + fseg * 0.28
        fz_wave = math.sin(fseg * 1.15) * 0.085
        frot = math.cos(fseg * 1.15) * 0.24
        shade = 0.86 + 0.14 * math.cos(fseg * 1.15)
        flag_acc.add_box((fx0 + 0.14, 0.0, fz_wave), (0.30, 0.92, 0.024), rot_y=frot, color=(1.05 * shade, 0.07 * shade, 0.06 * shade))
    # Crisp 5-pointed gold star proud of BOTH faces of the flag banner (unmistakable yellow star!)
    star_cx, star_cz = 0.72, math.sin(2.0 * 1.15) * 0.085
    gold_col = (2.15, 1.75, 0.18)
    for face_s in (-1.0, 1.0):
        flag_acc.add_pillow((star_cx, 0.0, star_cz + face_s * 0.052), (0.19, 0.19, 0.024), color=gold_col)
        for k_arm in range(5):
            ang = math.radians(90.0 + k_arm * 72.0)
            ax = star_cx + math.cos(ang) * 0.135
            ay = math.sin(ang) * 0.135
            flag_acc.add_box((ax, ay, star_cz + face_s * 0.054), (0.085, 0.24, 0.018), rot_z=ang - math.pi * 0.5, color=gold_col)
    flag_batch = flag_acc.build()
    flag_pos = np.array([0.16, by + 2.2, -41.15], dtype=np.float32)

    # Dense shattered brick & concrete rubble spilling across bunker threshold & floor!
    _add_jagged_rubble_scatter(pool, 0.0, by - 0.02, -32.2, 2.1, 2.4, 70, "bunker_brick", seed=405)
    _add_jagged_rubble_scatter(pool, 0.0, by - 0.02, -29.8, 2.2, 1.5, 28, "bunker_brick", seed=406)

    # Soldiers (Viet Minh Squadmates tucked behind cover + French Garrison Defenders behind sandbags!)
    t_cx1 = math.sin(1.4 * 0.22) * 1.4
    t_cx2 = math.sin(-2.8 * 0.22) * 1.4
    soldiers.extend([
        DynamicSoldier("VM_Lead_Tung", "VM", np.array([t_cx1 - 0.42, terrain_h(t_cx1, 1.4) + 0.05, 1.4], dtype=np.float32), math.pi + 0.12, crouch=0.38, act=1),
        DynamicSoldier("VM_Sapper_Loi", "VM", np.array([t_cx2 + 0.42, terrain_h(t_cx2, -2.8) + 0.05, -2.8], dtype=np.float32), math.pi - 0.10, crouch=0.40, act=1),
        DynamicSoldier("FR_Rifle_01", "FR", np.array([-0.8, terrain_h(-0.8, -6.2) + 0.05, -6.2], dtype=np.float32), 0.08, crouch=0.35, fire_timer=1.8, act=1),
        DynamicSoldier("FR_Sweeper_02", "FR", np.array([1.2, terrain_h(1.2, -9.8) + 0.05, -9.8], dtype=np.float32), -0.10, crouch=0.35, fire_timer=2.4, act=1),
        DynamicSoldier("FR_Pillbox_01", "FR", np.array([-1.4, pb_y + 0.05, -13.6], dtype=np.float32), 0.12, crouch=0.35, fire_timer=1.8, act=2),
        DynamicSoldier("FR_Bunker_03", "FR", np.array([0.5, pb_y + 0.05, -16.8], dtype=np.float32), 0.0, crouch=0.30, fire_timer=2.4, act=2),
        DynamicSoldier("FR_Crater_01", "FR", np.array([1.4, terrain_h(1.4, -22.2) + 0.05, -22.2], dtype=np.float32), -0.08, crouch=0.38, fire_timer=2.0, act=3),
        # Act 4: VM ally tucked BEHIND the sandbag breastwork (z=-36.75 -> real chest-high cover!), FR behind summit sandbags!
        DynamicSoldier("VM_Summit_01", "VM", np.array([-1.45, by + 0.02, -36.85], dtype=np.float32), math.pi + 0.18, crouch=0.52, act=4),
        DynamicSoldier("FR_Summit_01", "FR", np.array([1.82, by + 0.15, -40.55], dtype=np.float32), 0.14, crouch=0.45, fire_timer=1.9, act=4),
        DynamicSoldier("FR_Summit_02", "FR", np.array([-1.92, by + 0.15, -40.45], dtype=np.float32), -0.14, crouch=0.45, fire_timer=2.6, act=4),
    ])
    for s in soldiers:
        s.patrol_origin = s.pos.copy()

    # Act-specific Spawn, Lighting & Auto-Exposure Ceiling
    max_exp = 2.05
    if act == 1:
        # Spawn DEEP inside the 195cm wet zigzag red-clay trench looking down the timber-shored corridor!
        sp_z = 4.6
        sp_x = math.sin(sp_z * 0.22) * 1.4
        spawn = np.array([sp_x, terrain_h(sp_x, sp_z) + 0.06, sp_z], dtype=np.float32)
        syaw, spitch = 0.24, 0.03
        # True deep wartime night sky under glowing 2600K parachute flare (capped max_exposure prevents gray washout!)
        sun_dir = np.array([-0.38, 0.62, -0.68], dtype=np.float32)
        sun_col = np.array([0.48, 0.45, 0.42], dtype=np.float32)
        sky_z = np.array([0.014, 0.022, 0.044], dtype=np.float32)
        sky_h = np.array([0.046, 0.054, 0.072], dtype=np.float32)
        fog_c = np.array([0.042, 0.046, 0.056], dtype=np.float32)
        fog_d, vol_s, rain, ev, max_exp = 0.022, 0.48, 0.72, -1.6, 1.32
        lights = [
            (flare_pos, np.array([38.0, 26.0, 12.0], dtype=np.float32), 32.0),
            (np.array([sp_x + 0.45, terrain_h(sp_x, 2.6) + 1.05, 2.6], dtype=np.float32), np.array([12.5, 6.8, 2.6], dtype=np.float32), 11.5),
            (np.array([math.sin(-1.2 * 0.22) * 1.4, terrain_h(0.0, -1.2) + 1.25, -1.2], dtype=np.float32), np.array([9.5, 5.2, 2.0], dtype=np.float32), 11.0),
            (np.array([0.1, pb_y + 1.2, -15.5], dtype=np.float32), np.array([7.0, 3.5, 1.4], dtype=np.float32), 11.0),
        ]
    elif act == 2:
        spawn = np.array([-0.2, terrain_h(-0.2, -8.5), -8.5], dtype=np.float32)
        syaw, spitch = 0.0, 0.05
        sun_dir = np.array([-0.32, 0.58, -0.74], dtype=np.float32)
        sun_col = np.array([1.20, 0.96, 0.72], dtype=np.float32)
        sky_z = np.array([0.04, 0.06, 0.10], dtype=np.float32)
        sky_h = np.array([0.16, 0.14, 0.14], dtype=np.float32)
        fog_c = np.array([0.11, 0.11, 0.11], dtype=np.float32)
        fog_d, vol_s, rain, ev, max_exp = 0.022, 0.55, 0.55, 0.0, 1.65
        lights = [
            (flare_pos, np.array([32.0, 22.5, 12.0], dtype=np.float32), 28.0),
            (np.array([0.1, pb_y + 1.2, -15.5], dtype=np.float32), np.array([8.0, 3.8, 1.5], dtype=np.float32), 11.0),
        ]
    elif act == 3:
        spawn = np.array([-0.3, terrain_h(-0.3, -15.0), -15.0], dtype=np.float32)
        syaw, spitch = 0.02, 0.04
        sun_dir = np.array([0.25, 0.45, -0.85], dtype=np.float32)
        sun_col = np.array([1.95, 1.35, 0.84], dtype=np.float32)
        sky_z = np.array([0.08, 0.08, 0.10], dtype=np.float32)
        sky_h = np.array([0.36, 0.24, 0.16], dtype=np.float32)
        fog_c = np.array([0.20, 0.16, 0.13], dtype=np.float32)
        fog_d, vol_s, rain, ev, max_exp = 0.024, 0.65, 0.35, 0.8, 1.80
        lights = [
            (np.array([1.2, terrain_h(1.2, -20.0) + 1.4, -20.0], dtype=np.float32), np.array([24.0, 10.5, 3.2], dtype=np.float32), 18.0),
        ]
    else:
        # ACT 4: DARK UNDERGROUND BUNKER -> SILKY OVERCAST 1954 DAWN (ZERO CLIPPED #FFFFFF SKY!)
        spawn = np.array([0.08, by, -29.35], dtype=np.float32)
        syaw, spitch = 0.01, 0.02
        sun_dir = np.array([-0.24, 0.36, -0.90], dtype=np.float32)
        sun_col = np.array([2.45, 2.38, 2.25], dtype=np.float32)
        sky_z = np.array([0.48, 0.54, 0.62], dtype=np.float32)
        sky_h = np.array([1.16, 1.13, 1.08], dtype=np.float32)
        fog_c = np.array([0.46, 0.50, 0.54], dtype=np.float32)
        fog_d, vol_s, rain, ev, max_exp = 0.014, 0.68, 0.0, -1.5, 1.80
        lights = [
            # Subtle doorway portal bounce + dim amber underground oil lamp behind bunker left wall
            (np.array([0.0, by + 1.2, -32.9], dtype=np.float32), np.array([2.8, 2.7, 2.6], dtype=np.float32), 6.0),
            (np.array([-2.8, by + 0.65, -27.8], dtype=np.float32), np.array([1.8, 0.92, 0.40], dtype=np.float32), 4.2),
        ]

    def hill_ground_h(x: float, z: float) -> float:
        if -38.5 < z < -25.5 and abs(x) < 5.5:
            return by
        return terrain_h(x, z) + 0.04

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
        max_exposure=max_exp,
        ground_height_fn=hill_ground_h,
        flag_pos=flag_pos,
        flag_batch=flag_batch,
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
            # Special real dark shophouse breach alcove behind NH_Breach_01 (idx==2, left side, z_c=-9.6)
            if idx == 2 and side == -1.0:
                # Upper floor above breach opening + left/right piers + deep recessed dark interior room!
                plaster.add_box((fx, (h + 2.35) * 0.5, z_c), (2.4, h - 2.35, 6.6), uv_scale=0.32, color=(0.94, 0.90, 0.82))
                plaster.add_box((fx, 1.18, z_c + 2.05), (2.4, 2.36, 2.5), uv_scale=0.32, color=(0.94, 0.90, 0.82))
                plaster.add_box((fx, 1.18, z_c - 2.05), (2.4, 2.36, 2.5), uv_scale=0.32, color=(0.94, 0.90, 0.82))
                # Dark interior brick back wall & side walls of shophouse breach room
                brick.add_box((-7.6, 1.2, z_c), (0.4, 2.4, 2.4), uv_scale=0.6, color=(0.30, 0.25, 0.22))
                brick.add_box((-6.2, 0.08, z_c), (2.6, 0.16, 2.4), uv_scale=0.6, color=(0.34, 0.30, 0.28))
                add_col(fx, 1.18, z_c + 2.05, 2.4, 2.36, 2.5, surf=5)
                add_col(fx, 1.18, z_c - 2.05, 2.4, 2.36, 2.5, surf=5)
                add_col(-7.6, 1.2, z_c, 0.4, 2.4, 2.4, surf=5)
            else:
                plaster.add_box((fx, h * 0.5, z_c), (2.4, h, 6.6), uv_scale=0.32, color=(0.94, 0.90, 0.82))
                add_col(fx, h * 0.5, z_c, 2.4, h, 6.6, surf=5)

            brick.add_box((side * 5.32, h + 0.12, z_c), (0.42, 0.34, 6.7), uv_scale=0.7, color=(0.68, 0.58, 0.50))
            brick.add_box((side * 5.32, 3.65, z_c), (0.36, 0.24, 6.7), uv_scale=0.7, color=(0.72, 0.64, 0.56))

            # 2F Balcony overhang + authentic open wrought-iron balustrade bars (ZERO solid flat slabs!)
            brick.add_box((side * 4.95, 3.55, z_c), (0.95, 0.18, 4.4), color=(0.66, 0.62, 0.58))
            steel.add_box((side * 4.52, 4.42, z_c), (0.05, 0.05, 4.35), color=(0.14, 0.16, 0.18))  # top rail
            steel.add_box((side * 4.52, 3.68, z_c), (0.05, 0.05, 4.35), color=(0.14, 0.16, 0.18))  # bottom rail
            for ib in range(11):
                bz = z_c - 2.05 + ib * 0.41
                steel.add_cylinder((side * 4.52, 3.66, bz), (side * 4.52, 4.44, bz), 0.016, 0.016, 5, (0.14, 0.16, 0.18))

            # Crooked green colonial louvred shutters (some hanging off hinges!)
            for wy in (1.75, 4.95):
                if idx == 2 and side == -1.0 and wy < 3.0:
                    continue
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
    flag_acc = _acc(pool, "vm_flag", "cloth_vm", pom=0.01, emissive=(0.24, 0.04, 0.03))
    flag_acc.add_box((4.42, 4.55, -18.48), (1.15, 0.78, 0.04), rot_y=0.12, color=(0.84, 0.13, 0.09))

    # 4. Street Barricades: Overturned wooden furniture, stacked sandbags (with real cover colliders!), glowing fire!
    _add_sandbag_stack(pool, -4.4, -5.8, -0.6, -6.4, 0.0, rows=7, seed=501, colliders=colliders)
    _add_sandbag_stack(pool, 0.8, -11.2, 4.5, -10.5, 0.0, rows=7, seed=502, colliders=colliders)
    # Overturned wooden cabinets, doors & dining tables forming Hanoi 1946 street barricade
    plank.add_box((-2.2, 0.62, -6.8), (1.85, 1.15, 0.65), rot_y=0.28, rot_z=0.12, color=(0.48, 0.36, 0.25))
    plank.add_box((-0.6, 0.55, -7.2), (1.45, 0.98, 0.18), rot_y=-0.35, rot_x=0.42, color=(0.44, 0.33, 0.23))
    plank.add_box((2.4, 0.65, -11.8), (1.95, 1.12, 0.72), rot_y=-0.22, rot_z=-0.10, color=(0.46, 0.35, 0.24))
    add_col(-2.2, 0.62, -6.8, 2.2, 1.2, 1.0, surf=6)
    add_col(2.4, 0.65, -11.8, 2.2, 1.2, 1.0, surf=6)

    # Barricade burning timber embers (HDR emissive -> warm orange SSGI bounce across rainy blackout cobblestones!)
    fire_pos = np.array([-2.9, 0.55, -7.8], dtype=np.float32)
    fire_acc = _acc(pool, "barricade_embers", "bark_brown_02", pom=0.0, emissive=(24.0, 8.5, 1.6), cast_shadow=False)
    fire_acc.add_pillow(tuple(fire_pos), (0.76, 0.48, 0.62), color=(1.0, 0.58, 0.22))

    # 5. French M8 Greyhound Armored Car + Twin Glowing Headlights cutting through 20:03 blackout rain!
    m8_z = -24.5
    m8_acc = _GeomAcc("gunmetal", pom_scale=0.015)
    m8_acc.add_box((0.0, 0.98, 0.0), (2.25, 1.12, 4.65), rot_y=0.06, color=(0.24, 0.28, 0.23))
    m8_acc.add_box((0.0, 1.72, 0.15), (1.45, 0.58, 1.55), rot_y=-0.12, color=(0.22, 0.26, 0.21))
    m8_acc.add_cylinder((0.0, 1.76, 0.8), (-0.12, 1.78, 2.55), 0.06, 0.05, 8, (0.18, 0.20, 0.19))
    for wx in (-1.05, 1.05):
        for wz in (-1.55, 0.05, 1.55):
            m8_acc.add_cylinder((wx, 0.44, wz), (wx + (0.25 if wx > 0 else -0.25), 0.44, wz), 0.44, 0.44, 12, (0.09, 0.09, 0.10))
    m8_batch = m8_acc.build()
    m8_pos = np.array([0.4, 0.0, m8_z], dtype=np.float32)
    add_col(0.4, 1.1, m8_z, 2.4, 2.0, 4.8, surf=7)
    # Twin emissive M8 Armored Car headlights pointing down Hang Dao street toward player!
    hl_acc = _acc(pool, "m8_headlights", "hessian_230", pom=0.0, emissive=(26.0, 20.0, 9.5), cast_shadow=False)
    hl_acc.add_pillow((0.4 - 0.72, 1.18, m8_z + 2.38), (0.24, 0.24, 0.14), color=(1.0, 0.94, 0.72))
    hl_acc.add_pillow((0.4 + 0.72, 1.18, m8_z + 2.38), (0.24, 0.24, 0.14), color=(1.0, 0.94, 0.72))

    # Dynamic Breachable 14cm brick shophouse interior doorway wall (NH_Breach_01 — blasts open into dark room with [F]!)
    bw_center = np.array([-5.32, 1.15, -9.6], dtype=np.float32)
    bw_size = np.array([0.24, 2.30, 1.62], dtype=np.float32)
    breach_walls.append(BreachableWall("NH_Breach_01", bw_center, bw_size))
    bw_acc = _GeomAcc("brick_wall_04", pom_scale=0.05)
    bw_acc.add_box(tuple(bw_center), tuple(bw_size), uv_scale=0.8, color=(0.82, 0.46, 0.34))
    # White chalk "X" breaching charge target mark painted by Viet Minh sappers!
    bw_acc.add_box((float(bw_center[0]) + 0.15, 1.25, float(bw_center[2])), (0.04, 0.65, 0.08), rot_x=0.785, color=(0.95, 0.88, 0.52))
    bw_acc.add_box((float(bw_center[0]) + 0.15, 1.25, float(bw_center[2])), (0.04, 0.65, 0.08), rot_x=-0.785, color=(0.95, 0.88, 0.52))
    breach_wall_batch = bw_acc.build()

    # Rich street debris: broken clay roof tiles, smashed bricks, splintered furniture across cobblestones
    _add_jagged_rubble_scatter(pool, 0.0, 0.02, -4.0, 4.2, 7.0, 85, "brick_wall_04", seed=505)
    _add_jagged_rubble_scatter(pool, 0.0, 0.02, -16.0, 4.2, 8.0, 75, "brick_wall_04", seed=506)

    # Soldiers: Viet Minh Tu Ve Thu Do tucked behind barricades + French Union Street Patrol
    soldiers = [
        DynamicSoldier("VM_TuVe_Minh", "VM", np.array([3.35, 0.02, -9.8], dtype=np.float32), math.pi - 0.18, crouch=0.45, act=1),
        DynamicSoldier("VM_TuVe_Lan", "VM", np.array([-2.35, 0.02, -5.2], dtype=np.float32), math.pi + 0.18, crouch=0.48, act=1),
        DynamicSoldier("FR_Patrol_01", "FR", np.array([-1.6, 0.02, -14.8], dtype=np.float32), 0.08, crouch=0.35, fire_timer=1.8, act=1),
        DynamicSoldier("FR_Patrol_02", "FR", np.array([1.95, 0.02, -17.6], dtype=np.float32), -0.10, crouch=0.35, fire_timer=2.5, act=1),
        DynamicSoldier("FR_Armored_Escort", "FR", np.array([-1.65, 0.02, -22.8], dtype=np.float32), 0.05, crouch=0.32, fire_timer=3.0, act=1),
    ]
    for s in soldiers:
        s.patrol_origin = s.pos.copy()

    def hanoi_ground_h(x: float, z: float) -> float:
        return 0.16 if abs(x) > 4.6 else 0.02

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
        # AUTHENTIC 20:03 DEC 19, 1946 BLACKOUT RAINY NIGHT (warm barricade fire + twin M8 headlights on wet cobbles!)
        sun_dir=np.array([-0.36, 0.48, -0.80], dtype=np.float32) / math.sqrt(0.36**2 + 0.48**2 + 0.80**2),
        sun_color=np.array([0.46, 0.54, 0.68], dtype=np.float32),
        sky_zenith=np.array([0.022, 0.036, 0.068], dtype=np.float32),
        sky_horizon=np.array([0.095, 0.115, 0.155], dtype=np.float32),
        fog_color=np.array([0.075, 0.088, 0.112], dtype=np.float32),
        fog_density=0.017,
        volumetric_strength=0.62,
        rain_intensity=0.68,
        target_ev100=-0.8,
        point_lights=[
            (fire_pos + np.array([0.0, 0.60, 0.0], dtype=np.float32), np.array([34.0, 13.5, 3.2], dtype=np.float32), 16.5),
            # Gentle warm firelight bounce onto front of left sandbag barricade (eliminates flat black silhouette!)
            (np.array([-2.4, 0.95, -4.6], dtype=np.float32), np.array([10.5, 4.8, 1.5], dtype=np.float32), 7.8),
            (np.array([0.4, 1.35, m8_z + 3.2], dtype=np.float32), np.array([26.0, 20.0, 9.8], dtype=np.float32), 18.0),
            (np.array([-4.0, 1.55, -9.6], dtype=np.float32), np.array([7.5, 4.2, 1.6], dtype=np.float32), 8.0),
            (np.array([3.1, 2.4, -12.0], dtype=np.float32), np.array([6.0, 3.0, 1.2], dtype=np.float32), 9.5),
        ],
        max_exposure=1.48,
        ground_height_fn=hanoi_ground_h,
        m8_pos=m8_pos,
        breach_wall_batch=breach_wall_batch,
        m8_batch=m8_batch,
    )


def build_combat_fx_meshes() -> Dict[str, MeshBatch]:
    """Reusable GPU-resident dynamic 3D combat VFX meshes (tracers, muzzle flash, grenades, smoke/fireballs)."""
    out = {}
    # 1. Glowing 3D Ballistic Tracer Bolt (elongated along -Z)
    tr = _GeomAcc("gunmetal", pom_scale=0.0, emissive=(24.0, 14.0, 4.2), cast_shadow=False)
    tr.add_box((0.0, 0.0, 0.0), (0.028, 0.028, 1.65), color=(1.0, 0.85, 0.45))
    out["tracer"] = tr.build()

    # 2. Volumetric 3D Muzzle Flash Cross-Starburst
    mf = _GeomAcc("gunmetal", pom_scale=0.0, emissive=(32.0, 20.0, 7.0), cast_shadow=False)
    mf.add_box((0.0, 0.0, 0.0), (0.28, 0.04, 0.34), rot_z=0.3, color=(1.0, 0.88, 0.5))
    mf.add_box((0.0, 0.0, 0.0), (0.04, 0.28, 0.34), rot_z=0.3, color=(1.0, 0.88, 0.5))
    mf.add_pillow((0.0, 0.0, 0.0), (0.14, 0.14, 0.22), color=(1.0, 0.96, 0.8))
    out["muzzle_flash"] = mf.build()

    # 3. 3D OF-37 / Thu Phao Grenade Body
    gr = _GeomAcc("gunmetal", pom_scale=0.0, cast_shadow=True)
    gr.add_pillow((0.0, 0.0, 0.0), (0.11, 0.16, 0.11), color=(0.24, 0.28, 0.19))
    gr.add_box((0.0, 0.10, 0.0), (0.04, 0.06, 0.04), color=(0.35, 0.34, 0.32))
    out["grenade"] = gr.build()

    # 4. Explosion Fireball & Cordite Smoke Plume
    fb = _GeomAcc("bark_brown_02", pom_scale=0.0, emissive=(28.0, 10.5, 2.2), cast_shadow=False)
    fb.add_pillow((0.0, 0.0, 0.0), (1.0, 0.9, 1.0), color=(1.0, 0.6, 0.2))
    out["fireball"] = fb.build()

    sm = _GeomAcc("brown_mud_02", pom_scale=0.0, cast_shadow=False)
    sm.add_pillow((0.0, 0.0, 0.0), (1.15, 0.95, 1.15), color=(0.16, 0.15, 0.15))
    out["smoke"] = sm.build()
    return out
