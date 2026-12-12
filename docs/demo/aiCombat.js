import * as THREE from './vendor/three.module.min.js';
import { uePosToThree, createArticulatedSoldier } from './worldBuilder.js';

// ============================================================================
// Project: 54 — Dual-Theater Tactical Squad & Enemy AI Manager
// Theaters: 'hill_a1' (Dien Bien Phu 1954) & 'hanoi_1946' (Old Quarter CQB)
// Zero external deps, zero aimbot cheating, EQS cover scoring + Blackboard
// reservation, Fire-and-Maneuver flanking, Grenade evasion, Friendly Etiquette.
// ============================================================================

const TACTICAL = {
  // Humanized Perception (Zero Aimbot)
  FOCUS_HALF_ANGLE_RAD: THREE.MathUtils.degToRad(27.5),       // 55 deg total
  PERIPHERAL_HALF_ANGLE_RAD: THREE.MathUtils.degToRad(60.0),  // 120 deg total
  BASE_REACTION_SEC: 0.35,                                    // 350ms minimum human reaction
  PERIPHERAL_REACTION_SEC: 0.85,
  PRONE_DETECT_MULT: 2.2,
  DARK_DETECT_MULT: 1.65,
  MAX_VISION_EXTERIOR_M: 48.0,
  MAX_VISION_INTERIOR_M: 28.0,
  LKP_MEMORY_SEC: 14.0,
  INITIAL_WARNING_SHOTS: 2,
  INITIAL_SPREAD_DEG: 3.6,                                    // Intentional warning near-miss spread

  // EQS Cover Scoring Weights (matches tactical-squad-ai-and-cover SKILL)
  W_BLOCKS_LOS: 0.40,
  W_OPT_RANGE: 0.25,
  W_FLANK_GAIN: 0.20,
  W_DIST_PENALTY: 0.15,
  W_EXPOSED_FLANK: 0.50,
  W_BREACH_BONUS: 0.24,
  DIST_NORM_M: 25.0,

  // Hard Penalties & Anti-Oscillation
  PENALTY_RESERVED: -10000.0,
  PENALTY_PLAYER_BARREL: -1000.0,
  PENALTY_DOORWAY_JAM: -1000.0,
  PENALTY_GRENADE_ZONE: -1000.0,
  PENALTY_RECENT_TABOO: -0.65,
  COVER_SWITCH_COOLDOWN_SEC: 2.5,                             // >= 2.5s anti-oscillation floor
  PREV_COVER_TABOO_SEC: 6.5,

  // Suppression & Explosives
  SUPPRESSION_DECAY_PER_SEC: 15.0,
  SUPPRESSION_DUCK_THRESHOLD: 60.0,
  SUPPRESSION_RECOVER_THRESHOLD: 35.0,
  GRENADE_DETECT_RADIUS_M: 7.0,
  GRENADE_REACTION_DELAY_SEC: 0.35,
  ARMOR_BLAST_KILL_RADIUS_M: 5.5,

  // Friendly Squad Etiquette
  PLAYER_MUZZLE_CONE_HALF_RAD: THREE.MathUtils.degToRad(18.0), // +/-18 deg
  PLAYER_MUZZLE_CONE_RANGE_M: 4.0,                             // 400 cm
  DOORWAY_AVOID_RADIUS_M: 1.55,
  AGENT_RADIUS_M: 0.34,

  // Callout Cooldowns
  CALLOUT_COOLDOWN_STD: 4.8,
  CALLOUT_COOLDOWN_CRIT: 1.6,
};

const ENEMY_WEAPONS = {
  MAS36: {
    id: 'MAS36',
    roleTag: 'rifle',
    burstMin: 1,
    burstMax: 1,
    shotInterval: 0.85,
    burstCooldownMin: 1.65,
    burstCooldownMax: 2.45,
    magCapacity: 5,
    reloadSec: 3.1,
    damage: 18,
    optRange: 26.0,
    spreadDeg: 1.2,
    audioId: 'WPN_MosinM44',
  },
  MAT49: {
    id: 'MAT49',
    roleTag: 'smg',
    burstMin: 3,
    burstMax: 4,
    shotInterval: 0.11,
    burstCooldownMin: 1.45,
    burstCooldownMax: 2.25,
    magCapacity: 32,
    reloadSec: 2.6,
    damage: 11,
    optRange: 14.0,
    spreadDeg: 2.15,
    audioId: 'WPN_MAT49',
  },
  FM2429: {
    id: 'FM2429',
    roleTag: 'lmg',
    burstMin: 5,
    burstMax: 6,
    shotInterval: 0.125,
    burstCooldownMin: 1.9,
    burstCooldownMax: 2.85,
    magCapacity: 25,
    reloadSec: 3.4,
    damage: 14,
    optRange: 28.0,
    spreadDeg: 1.9,
    audioId: 'WPN_MAT49',
  },
};

// Module-scope scratch vectors to minimize per-frame GC allocations (60 FPS)
const _v1 = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _v3 = new THREE.Vector3();
const _v4 = new THREE.Vector3();
const _v5 = new THREE.Vector3();
const _q1 = new THREE.Quaternion();
const _up = new THREE.Vector3(0, 1, 0);

function clamp(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

function wrapAngleRad(a) {
  while (a > Math.PI) a -= Math.PI * 2;
  while (a < -Math.PI) a += Math.PI * 2;
  return a;
}

function lerpAngleRad(cur, target, alpha) {
  const diff = wrapAngleRad(target - cur);
  return cur + diff * clamp(alpha, 0, 1);
}

function ueFacingDegToDir(deg) {
  const r = THREE.MathUtils.degToRad(deg || 0);
  // UE5 +X = 0 deg -> Three +X; UE5 +Y = 90 deg -> Three -Z
  return new THREE.Vector3(Math.cos(r), 0, -Math.sin(r)).normalize();
}

// Fast 3D segment vs AABB slab intersection (zero allocations)
function segmentIntersectsAABB(ax, ay, az, bx, by, bz, box) {
  const dx = bx - ax;
  const dy = by - ay;
  const dz = bz - az;
  let tmin = 0.0;
  let tmax = 1.0;

  if (Math.abs(dx) < 1e-6) {
    if (ax < box.minX || ax > box.maxX) return false;
  } else {
    const inv = 1.0 / dx;
    let t1 = (box.minX - ax) * inv;
    let t2 = (box.maxX - ax) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return false;
  }

  if (Math.abs(dy) < 1e-6) {
    if (ay < box.minY || ay > box.maxY) return false;
  } else {
    const inv = 1.0 / dy;
    let t1 = (box.minY - ay) * inv;
    let t2 = (box.maxY - ay) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return false;
  }

  if (Math.abs(dz) < 1e-6) {
    if (az < box.minZ || az > box.maxZ) return false;
  } else {
    const inv = 1.0 / dz;
    let t1 = (box.minZ - az) * inv;
    let t2 = (box.maxZ - az) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return false;
  }
  return true;
}

// Ray vs AABB distance (returns hit distance or Infinity)
function rayDistanceAABB(origin, dir, box, maxDist) {
  let tmin = 0.0;
  let tmax = maxDist;

  if (Math.abs(dir.x) < 1e-6) {
    if (origin.x < box.minX || origin.x > box.maxX) return Infinity;
  } else {
    const inv = 1.0 / dir.x;
    let t1 = (box.minX - origin.x) * inv;
    let t2 = (box.maxX - origin.x) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return Infinity;
  }

  if (Math.abs(dir.y) < 1e-6) {
    if (origin.y < box.minY || origin.y > box.maxY) return Infinity;
  } else {
    const inv = 1.0 / dir.y;
    let t1 = (box.minY - origin.y) * inv;
    let t2 = (box.maxY - origin.y) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return Infinity;
  }

  if (Math.abs(dir.z) < 1e-6) {
    if (origin.z < box.minZ || origin.z > box.maxZ) return Infinity;
  } else {
    const inv = 1.0 / dir.z;
    let t1 = (box.minZ - origin.z) * inv;
    let t2 = (box.maxZ - origin.z) * inv;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
    tmin = Math.max(tmin, t1);
    tmax = Math.min(tmax, t2);
    if (tmin > tmax) return Infinity;
  }

  return tmin >= 0 ? tmin : Infinity;
}

// Point-to-ray perpendicular distance (with forward segment clamp)
function distPointToRay(pt, rayOrigin, rayDir, maxRange) {
  const vx = pt.x - rayOrigin.x;
  const vy = pt.y - rayOrigin.y;
  const vz = pt.z - rayOrigin.z;
  const proj = vx * rayDir.x + vy * rayDir.y + vz * rayDir.z;
  if (proj < 0 || proj > maxRange) return Infinity;
  const px = vx - rayDir.x * proj;
  const py = vy - rayDir.y * proj;
  const pz = vz - rayDir.z * proj;
  return Math.hypot(px, py, pz);
}

// Capture initial rest pose of an articulated soldier rig so all animations
// are relative offsets (zero detached limbs regardless of rig joint heights)
function captureRigRestPose(rig) {
  const parts = ['head', 'torso', 'armL', 'armR', 'legL', 'legR', 'gun'];
  const rest = {};
  for (const key of parts) {
    const obj = rig[key];
    if (obj) {
      rest[key] = {
        pos: obj.position.clone(),
        rot: obj.rotation.clone(),
      };
    }
  }
  return rest;
}

// ============================================================================
// MAIN EXPORT: DualTheaterAIManager
// ============================================================================
export class DualTheaterAIManager {
  constructor(scene, mats, audio, callbacks = {}) {
    this.scene = scene;
    this.mats = mats;
    this.audio = audio;
    this.callbacks = callbacks || {};

    this.theaterId = null;
    this.worldInfo = null;
    this.mapData = null;

    this.aiGroup = new THREE.Group();
    this.aiGroup.name = 'DualTheaterAIGroup';
    this.scene.add(this.aiGroup);

    // Pooled dynamic lights (kept strictly <= 2 for 60 FPS Radeon 780M budget)
    this.muzzleLight = new THREE.PointLight(0xffa947, 0, 9.5, 1.8);
    this.muzzleLightTimer = 0;
    this.wreckFireLight = new THREE.PointLight(0xff6b1a, 0, 16.0, 1.5);
    this.aiGroup.add(this.muzzleLight, this.wreckFireLight);

    // Track disposable resources owned strictly by aiCombat.js (never shared mats!)
    this.ownedMaterials = [];
    this.ownedGeometries = [];

    // Grounded cover graph & blackboard reservations
    this.coverNodes = [];
    this.coverById = new Map();
    this.doorwayZones = [];
    this.breachedIds = new Set();
    this.breachWaypoints = new Map();

    // Entities
    this.allies = [];
    this.enemies = [];
    this.armoredCar = null;
    this.armorMeshes = [];
    this.turretState = null;

    // Active tactical threats & state
    this.activeGrenades = []; // { pos, timer }
    this.lastPlayerPos = new THREE.Vector3();
    this.hasLastPlayerPos = false;
    this.lastPlayerForward = new THREE.Vector3(1, 0, 0);
    this.lastPlayerShotTime = -99.0;
    this.simTime = 0.0;

    // Anti-spam callout gates
    this.lastGlobalCalloutTime = -99.0;
    this.calloutCooldownById = new Map();
    this.triggeredStoryBeats = new Set();

    // Auto-detected soldier rig forward sign (+1 if local +Z is forward, -1 if -Z)
    this.rigForwardSign = 1;
    this.sceneCamera = null;
  }

  // --------------------------------------------------------------------------
  // INITIALIZE THEATER ('hill_a1' or 'hanoi_1946')
  // --------------------------------------------------------------------------
  initTheater(theaterId, worldInfo, mapData) {
    this.dispose();

    this.theaterId = theaterId;
    this.worldInfo = worldInfo || {};
    this.mapData = mapData || {};

    this.aiGroup = new THREE.Group();
    this.aiGroup.name = `DualTheaterAI_${theaterId}`;
    this.scene.add(this.aiGroup);

    this.muzzleLight = new THREE.PointLight(0xffa947, 0, 9.5, 1.8);
    this.muzzleLightTimer = 0;
    this.wreckFireLight = new THREE.PointLight(0xff6b1a, 0, 16.0, 1.5);
    this.aiGroup.add(this.muzzleLight, this.wreckFireLight);

    this.sceneCamera = this._findSceneCamera();
    this.simTime = 0;
    this.lastPlayerShotTime = -99;
    this.lastGlobalCalloutTime = -99;
    this.hasLastPlayerPos = false;
    this.calloutCooldownById.clear();
    this.triggeredStoryBeats.clear();
    this.breachedIds.clear();
    this.breachWaypoints.clear();
    this.activeGrenades = [];

    // 1. Parse real grounded cover_nodes via uePosToThree
    this._buildCoverGraph(theaterId, this.mapData, this.worldInfo);
    this._buildDoorwayZones(theaterId, this.worldInfo);

    // 2. Spawn Allied Viet Minh Squad & Enemy French Defenders
    if (theaterId === 'hanoi_1946') {
      this._spawnHanoi1946Entities();
    } else {
      this._spawnHillA1Entities();
    }

    // 3. Configure M8 Greyhound Armored Car (Hanoi 1946)
    this._initArmoredCar(this.worldInfo.armoredCar || null);
  }

  _findSceneCamera() {
    if (!this.scene) return null;
    for (const child of this.scene.children) {
      if (child && child.isCamera) return child;
    }
    return null;
  }

  // --------------------------------------------------------------------------
  // COVER GRAPH CONSTRUCTION (UE5 cm -> Three.js meters via uePosToThree)
  // --------------------------------------------------------------------------
  _buildCoverGraph(theaterId, mapData, worldInfo) {
    this.coverNodes = [];
    this.coverById.clear();

    const rawNodes = Array.isArray(mapData?.cover_nodes) ? mapData.cover_nodes : [];
    for (const n of rawNodes) {
      if (!n || !Array.isArray(n.pos)) continue;
      const worldPos = uePosToThree(n.pos);
      const groundedY = this._sampleFloorY(worldPos.x, worldPos.z, worldPos.y + 0.25);
      if (Math.abs(groundedY - worldPos.y) <= 0.65) {
        worldPos.y = groundedY;
      }
      this._declipFromWalls(worldPos, 0.36);

      const node = {
        id: n.id,
        pos: worldPos,
        facingDeg: n.facing_deg || 0,
        forwardDir: ueFacingDegToDir(n.facing_deg || 0),
        heightType: n.height_type || 'low_110cm',
        canLeanLeft: n.can_lean_left !== false,
        canLeanRight: n.can_lean_right !== false,
        act: n.act || 1,
        sector: n.sector || `act_${n.act || 1}`,
        zoneId: n.zone_id || '',
        reservedBy: null,
        requiresBreachId: null,
        roomTag: this._classifyRoomTag(theaterId, worldPos),
      };
      this.coverNodes.push(node);
      this.coverById.set(node.id, node);
    }

    // Add curated defender-side grounded flank nodes on verified floors so
    // Fire-and-Maneuver flanking always has clean cover without clipping
    const extraNodes = theaterId === 'hanoi_1946'
      ? [
          { id: 'COV_H_NH2_DEF', pos: [3060, 4250, 20], facing_deg: 180, height_type: 'low_110cm', sector: 'north_shophouse_1f', zone_id: 'LZ_NorthRow_1F_Shuttered' },
          { id: 'COV_H_NH3_2F_DEF', pos: [4160, 4350, 300], facing_deg: 180, height_type: 'high_corner', sector: 'north_shophouse_2f', zone_id: 'LZ_NorthRow_2F_Overwatch' },
          { id: 'COV_H_ESCORT_S', pos: [6240, 2520, 0], facing_deg: 180, height_type: 'low_110cm', sector: 'boulevard_east', zone_id: 'LZ_Boulevard_East_ArmoredCar' },
          { id: 'COV_H_NH1_ALLY', pos: [1680, 4250, 20], facing_deg: 0, height_type: 'high_corner', sector: 'north_shophouse_1f', zone_id: 'LZ_NorthRow_1F_Shuttered' },
        ]
      : [
          { id: 'COV_A2_SLOPE_DEF', pos: [5080, 5280, 500], facing_deg: 195, height_type: 'low_110cm', sector: 'act_2', act: 2, zone_id: 'LZ_Act2_CraterSlope' },
          { id: 'COV_A3_SOUTH_DEF', pos: [8750, 3540, 800], facing_deg: 180, height_type: 'low_110cm', sector: 'act_3', act: 3, zone_id: 'LZ_Act3_CraterZone' },
        ];

    for (const ex of extraNodes) {
      if (this.coverById.has(ex.id)) continue;
      const worldPos = uePosToThree(ex.pos);
      const groundedY = this._sampleFloorY(worldPos.x, worldPos.z, worldPos.y + 0.25);
      if (Math.abs(groundedY - worldPos.y) <= 0.65) {
        worldPos.y = groundedY;
      }
      this._declipFromWalls(worldPos, 0.36);
      const node = {
        id: ex.id,
        pos: worldPos,
        facingDeg: ex.facing_deg,
        forwardDir: ueFacingDegToDir(ex.facing_deg),
        heightType: ex.height_type,
        canLeanLeft: true,
        canLeanRight: true,
        act: ex.act || 1,
        sector: ex.sector || `act_${ex.act || 1}`,
        zoneId: ex.zone_id || '',
        reservedBy: null,
        requiresBreachId: null,
        roomTag: this._classifyRoomTag(theaterId, worldPos),
      };
      this.coverNodes.push(node);
      this.coverById.set(node.id, node);
    }

    // Fallback if mapData had no cover_nodes but worldInfo provided coverNodes
    if (this.coverNodes.length === 0 && Array.isArray(worldInfo?.coverNodes)) {
      for (let i = 0; i < worldInfo.coverNodes.length; i++) {
        const cn = worldInfo.coverNodes[i];
        const p = cn.pos?.isVector3 ? cn.pos.clone() : (Array.isArray(cn.pos) ? uePosToThree(cn.pos) : null);
        if (!p) continue;
        const node = {
          id: cn.id || `COV_AUTO_${i}`,
          pos: p,
          facingDeg: cn.facing_deg || 0,
          forwardDir: ueFacingDegToDir(cn.facing_deg || 0),
          heightType: cn.height_type || 'low_110cm',
          canLeanLeft: true,
          canLeanRight: true,
          act: cn.act || 1,
          sector: cn.sector || 'default',
          zoneId: cn.zone_id || '',
          reservedBy: null,
          requiresBreachId: null,
          roomTag: this._classifyRoomTag(theaterId, p),
        };
        this.coverNodes.push(node);
        this.coverById.set(node.id, node);
      }
    }
  }

  _classifyRoomTag(theaterId, threePos) {
    if (theaterId !== 'hanoi_1946') return 'open';
    const ux = threePos.x * 100;
    const uy = -threePos.z * 100;
    const uz = threePos.y * 100;
    const is2F = uz >= 220;
    if (uy >= 3800) {
      if (ux < 2200) return is2F ? 'NH1_2F' : 'NH1_1F';
      if (ux < 3600) return is2F ? 'NH2_2F' : 'NH2_1F';
      if (ux < 5000) return is2F ? 'NH3_2F' : 'NH3_1F';
      return is2F ? 'NH4_2F' : 'NH4_1F';
    }
    if (uy <= 2000) {
      if (ux < 2800) return 'SH1_1F';
      if (ux < 4800) return is2F ? 'SH2_2F' : 'SH2_1F';
      if (ux < 5070) return 'ALLEY';
      return 'SH3_1F';
    }
    return 'BOULEVARD';
  }

  _buildDoorwayZones(theaterId, worldInfo) {
    this.doorwayZones = [];
    const rawDoors = theaterId === 'hanoi_1946'
      ? [
          [1300, 3800, 20], [3200, 3800, 20], [4700, 3800, 20], [5500, 3800, 20],
          [1500, 2000, 20], [3600, 2000, 20], [5800, 2000, 20],
          [2200, 4402, 20], [3600, 4402, 20], [5000, 4402, 20],
          [3600, 4402, 300], [5000, 4402, 300],
          [2800, 1402, 20], [4800, 1402, 20],
        ]
      : [
          [5600, 3825, 500],
          [9570, 3400, 950], [9570, 5400, 950],
          [10250, 3400, 950], [10250, 5200, 950],
          [10850, 4300, 950], [11430, 4300, 1150],
        ];
    for (const d of rawDoors) {
      this.doorwayZones.push(uePosToThree(d));
    }
    if (Array.isArray(worldInfo?.breachableWalls)) {
      for (const bw of worldInfo.breachableWalls) {
        if (bw?.pos) {
          const p = bw.pos.isVector3 ? bw.pos.clone() : uePosToThree(bw.pos);
          this.doorwayZones.push(p);
        }
      }
    }
  }

  // --------------------------------------------------------------------------
  // SPAWN HELPERS (Grounded + Zero Wall Clipping!)
  // --------------------------------------------------------------------------
  _createSoldierActor(faction, roleTag, worldPos, facingDeg) {
    const rig = createArticulatedSoldier(this.mats, faction, roleTag);
    if (!rig || !rig.group) return null;

    // Auto-detect rig forward axis once from any armed soldier's muzzleLocal / gun
    if (roleTag !== 'dancong') {
      if (rig.muzzleLocal && Math.abs(rig.muzzleLocal.z) > 0.05) {
        this.rigForwardSign = rig.muzzleLocal.z >= 0 ? 1 : -1;
      } else if (rig.gun && Math.abs(rig.gun.position.z) > 0.05) {
        this.rigForwardSign = rig.gun.position.z >= 0 ? 1 : -1;
      }
    }

    const pos = worldPos.clone();
    const floorY = this._sampleFloorY(pos.x, pos.z, pos.y + 0.35);
    if (Math.abs(floorY - pos.y) <= 0.75) {
      pos.y = floorY;
    }
    this._declipFromWalls(pos, 0.36);

    const dir = ueFacingDegToDir(facingDeg);
    const yaw = this._dirToYaw(dir.x, dir.z);

    rig.group.position.copy(pos);
    rig.group.rotation.y = yaw;
    this.aiGroup.add(rig.group);

    return {
      rig,
      rest: captureRigRestPose(rig),
      pos,
      yaw,
      targetYaw: yaw,
      muzzleLocal: rig.muzzleLocal
        ? rig.muzzleLocal.clone()
        : new THREE.Vector3(0.14, 1.18, 0.72 * this.rigForwardSign),
    };
  }

  _dirToYaw(dx, dz) {
    if (this.rigForwardSign >= 0) {
      return Math.atan2(dx, dz);
    }
    return Math.atan2(-dx, -dz);
  }

  _yawToForwardXZ(yaw, out) {
    if (this.rigForwardSign >= 0) {
      out.set(Math.sin(yaw), 0, Math.cos(yaw));
    } else {
      out.set(-Math.sin(yaw), 0, -Math.cos(yaw));
    }
    return out;
  }

  // --------------------------------------------------------------------------
  // HILL A1 (1954) SQUAD & 10 FRENCH DEFENDERS
  // --------------------------------------------------------------------------
  _spawnHillA1Entities() {
    this.allies = [];
    this.enemies = [];

    // Allied Viet Minh Squad: Dan Cong Hoa Tuyen (Act 1) + To Truong Tung, Bui Xuan Loi, Doan Ngoc Tien
    const allyDefs = [
      {
        id: 'ALLY_DANCONG',
        name: 'Dân công hỏa tuyến',
        roleTag: 'dancong',
        stationary: true,
        uePos: [1390, 4075, 125], // Cleanly inside 150cm trench Leg2 (south inner 4025 -> +50cm, north inner 4175 -> +100cm pass lane!)
        facingDeg: 180,
        homeCoverId: null,
        squadSlot: 0,
      },
      {
        id: 'ALLY_TUNG',
        name: 'Tổ trưởng Tùng',
        roleTag: 'rifle',
        stationary: false,
        uePos: [1680, 4125, 125],
        facingDeg: 0,
        homeCoverId: null,
        squadSlot: 1,
      },
      {
        id: 'ALLY_LOI',
        name: 'Bùi Xuân Lợi',
        roleTag: 'smg',
        stationary: false,
        uePos: [2275, 4050, 205],
        facingDeg: 0,
        homeCoverId: 'COV_01',
        squadSlot: 2,
      },
      {
        id: 'ALLY_TIEN',
        name: 'Đoàn Ngọc Tiến',
        roleTag: 'rifle',
        stationary: false,
        uePos: [2275, 4320, 205],
        facingDeg: 0,
        homeCoverId: 'COV_02',
        squadSlot: 3,
      },
    ];

    for (const def of allyDefs) {
      const startPos = uePosToThree(def.uePos);
      const actor = this._createSoldierActor('viet', def.roleTag, startPos, def.facingDeg);
      if (!actor) continue;

      const ally = {
        ...actor,
        id: def.id,
        name: def.name,
        roleTag: def.roleTag,
        stationary: def.stationary,
        squadSlot: def.squadSlot,
        alive: true,
        hp: 150,
        coverId: null,
        previousCoverId: null,
        previousCoverTabooTimer: 0,
        coverSwitchCooldown: 1.5,
        moveTarget: null,
        moveSpeed: 3.15,
        crouchAlpha: def.stationary ? 0.08 : 0.45,
        leanAlpha: 0,
        recoilAlpha: 0,
        walkPhase: Math.random() * Math.PI * 2,
        breathPhase: Math.random() * Math.PI * 2,
        fireCooldown: 1.0 + Math.random() * 1.4,
        burstRemaining: 0,
        burstShotTimer: 0,
        targetEnemyId: null,
        sidestepOffset: new THREE.Vector3(),
      };

      if (def.homeCoverId && this.coverById.has(def.homeCoverId)) {
        const node = this.coverById.get(def.homeCoverId);
        if (!node.reservedBy) {
          this._reserveCover(ally, node.id);
        }
      }
      this.allies.push(ally);
    }

    // 10 Smart French Defenders across Hill A1 Strongpoints:
    // Act 2 Outpost Pillbox & firing slit (3)
    // Act 3 Crater & Banyan rim (3)
    // Act 4 Ham Ngam interior & Western Summit crest (4)
    const enemyDefs = [
      // --- Act 2: Outpost Pillbox & Firing Slit (3) ---
      {
        id: 'FR_A2_SLIT',
        name: 'Xạ thủ FM 24-29 (Lô cốt)',
        squadId: 'SQ_A2',
        role: 'suppressor',
        weaponKey: 'FM2429',
        act: 2,
        coverId: 'COV_12',
        uePos: [5300, 4300, 500],
        facingDeg: 180,
        flankPool: ['COV_12', 'COV_13'],
        stationaryPost: true,
      },
      {
        id: 'FR_A2_PILLBOX',
        name: 'Lính dù MAT-49 (Trong lô cốt)',
        squadId: 'SQ_A2',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 2,
        coverId: 'COV_13',
        uePos: [5600, 4290, 500],
        facingDeg: 270,
        flankPool: ['COV_13', 'COV_14', 'COV_11'],
      },
      {
        id: 'FR_A2_SLOPE',
        name: 'Lính trường MAS-36 (Sườn đồi)',
        squadId: 'SQ_A2',
        role: 'flanker',
        weaponKey: 'MAS36',
        act: 2,
        coverId: 'COV_A2_SLOPE_DEF',
        uePos: [5080, 5280, 500],
        facingDeg: 195,
        flankPool: ['COV_A2_SLOPE_DEF', 'COV_14', 'COV_11'],
      },

      // --- Act 3: Crater & Banyan Rim (3) ---
      {
        id: 'FR_A3_BANYAN',
        name: 'Tiểu đội trưởng (Gốc cây đa cụt)',
        squadId: 'SQ_A3',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 3,
        coverId: 'COV_20',
        uePos: [8720, 5650, 900],
        facingDeg: 180,
        flankPool: ['COV_20', 'COV_19', 'COV_24'],
      },
      {
        id: 'FR_A3_CRATER_RIM',
        name: 'Xạ thủ MAS-36 (Bờ hố bộc phá)',
        squadId: 'SQ_A3',
        role: 'suppressor',
        weaponKey: 'MAS36',
        act: 3,
        coverId: 'COV_24',
        uePos: [9280, 4450, 950],
        facingDeg: 180,
        flankPool: ['COV_24', 'COV_23', 'COV_20'],
      },
      {
        id: 'FR_A3_SOUTH',
        name: 'Lính dù MAS-36 (Nam hố pháo)',
        squadId: 'SQ_A3',
        role: 'flanker',
        weaponKey: 'MAS36',
        act: 3,
        coverId: 'COV_A3_SOUTH_DEF',
        uePos: [8750, 3540, 800],
        facingDeg: 180,
        flankPool: ['COV_A3_SOUTH_DEF', 'COV_24', 'COV_22'],
      },

      // --- Act 4: Ham Ngam Interior & Western Summit Crest (4) ---
      {
        id: 'FR_A4_BUNKER_1',
        name: 'Cận vệ MAT-49 (Hầm Ngầm)',
        squadId: 'SQ_A4_BUNKER',
        role: 'suppressor',
        weaponKey: 'MAT49',
        act: 4,
        coverId: 'COV_28',
        uePos: [10630, 4300, 950],
        facingDeg: 180,
        flankPool: ['COV_28', 'COV_26', 'COV_29'],
      },
      {
        id: 'FR_A4_BUNKER_CMD',
        name: 'Hạ sĩ quan Pháp (Phòng chỉ huy)',
        squadId: 'SQ_A4_BUNKER',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 4,
        coverId: 'COV_29',
        uePos: [11080, 4740, 1000],
        facingDeg: 270,
        flankPool: ['COV_29', 'COV_28'],
      },
      {
        id: 'FR_A4_CREST_MG',
        name: 'Xạ thủ FM 24-29 (Đỉnh Tây A1)',
        squadId: 'SQ_A4_CREST',
        role: 'suppressor',
        weaponKey: 'FM2429',
        act: 4,
        coverId: 'COV_35',
        uePos: [13040, 4150, 1400],
        facingDeg: 180,
        flankPool: ['COV_35', 'COV_34', 'COV_36'],
      },
      {
        id: 'FR_A4_CREST_FLANK',
        name: 'Lính phản kích MAS-36 (Mỏm Bắc)',
        squadId: 'SQ_A4_CREST',
        role: 'flanker',
        weaponKey: 'MAS36',
        act: 4,
        coverId: 'COV_36',
        uePos: [13240, 4700, 1400],
        facingDeg: 205,
        flankPool: ['COV_36', 'COV_34', 'COV_31', 'COV_35'],
      },
    ];

    for (const def of enemyDefs) {
      this._spawnEnemyFromDef(def);
    }
  }

  // --------------------------------------------------------------------------
  // HANOI 1946 SQUAD, 8 FRENCH DEFENDERS + M8 GREYHOUND ARMORED CAR
  // --------------------------------------------------------------------------
  _spawnHanoi1946Entities() {
    this.allies = [];
    this.enemies = [];

    // Allied Viet Minh / Tu Ve Thanh Squad (To truong Tung, Bui Xuan Loi, Doan Ngoc Tien)
    const allyDefs = [
      {
        id: 'ALLY_TUNG',
        name: 'Tổ trưởng Tùng',
        roleTag: 'rifle',
        stationary: false,
        uePos: [1360, 3220, 0], // Grounded at COV_H02 behind West North Sandbag Barricade
        facingDeg: 0,
        homeCoverId: 'COV_H02',
        squadSlot: 1,
      },
      {
        id: 'ALLY_LOI',
        name: 'Bùi Xuân Lợi',
        roleTag: 'rifle',
        stationary: false,
        uePos: [1330, 2550, 0], // Grounded at COV_H01 behind West South Furniture Barricade
        facingDeg: 0,
        homeCoverId: 'COV_H01',
        squadSlot: 2,
      },
      {
        id: 'ALLY_TIEN',
        name: 'Đoàn Ngọc Tiến',
        roleTag: 'sapper',
        stationary: false,
        uePos: [1680, 4250, 20], // Inside NH1 shophouse prepping wall-breach flank at NH_Breach_1F_01!
        facingDeg: 0,
        homeCoverId: 'COV_H_NH1_ALLY',
        squadSlot: 3,
      },
    ];

    for (const def of allyDefs) {
      const startPos = uePosToThree(def.uePos);
      const actor = this._createSoldierActor('viet', def.roleTag, startPos, def.facingDeg);
      if (!actor) continue;

      const ally = {
        ...actor,
        id: def.id,
        name: def.name,
        roleTag: def.roleTag,
        stationary: false,
        squadSlot: def.squadSlot,
        alive: true,
        hp: 150,
        coverId: null,
        previousCoverId: null,
        previousCoverTabooTimer: 0,
        coverSwitchCooldown: 1.5,
        moveTarget: null,
        moveSpeed: 3.35,
        crouchAlpha: 0.55,
        leanAlpha: 0,
        recoilAlpha: 0,
        walkPhase: Math.random() * Math.PI * 2,
        breathPhase: Math.random() * Math.PI * 2,
        fireCooldown: 0.9 + Math.random() * 1.2,
        burstRemaining: 0,
        burstShotTimer: 0,
        targetEnemyId: null,
        sidestepOffset: new THREE.Vector3(),
      };

      if (def.homeCoverId && this.coverById.has(def.homeCoverId)) {
        this._reserveCover(ally, def.homeCoverId);
      }
      this.allies.push(ally);
    }

    // 8 Smart French Defenders for Hanoi 1946:
    // Street barricade patrol (2)
    // Shophouse 1F/2F ambush rooms behind NH_Breach_1F_01 & NH_Breach_2F_01 (4)
    // Armored-car infantry escort (2)
    const enemyDefs = [
      // --- Street Barricade Patrol (2) ---
      {
        id: 'FR_HN_BAR_1',
        name: 'Tuần tra CEFEO MAS-36 (Chiến lũy tàu điện)',
        squadId: 'SQ_HN_STREET',
        role: 'suppressor',
        weaponKey: 'MAS36',
        act: 1,
        coverId: 'COV_H06',
        uePos: [3990, 2920, 0],
        facingDeg: 180,
        flankPool: ['COV_H06', 'COV_H07', 'COV_H09'],
      },
      {
        id: 'FR_HN_BAR_2',
        name: 'Xung kích MAT-49 (Phố Hàng Đào)',
        squadId: 'SQ_HN_STREET',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 1,
        coverId: 'COV_H07',
        uePos: [4470, 3360, 0],
        facingDeg: 190,
        flankPool: ['COV_H07', 'COV_H06', 'COV_H09'],
      },

      // --- Shophouse 1F/2F Ambush Rooms behind NH_Breach_1F_01 & NH_Breach_2F_01 (4) ---
      {
        id: 'FR_HN_NH2_1F',
        name: 'Lính phục kích MAT-49 (Nhà phố NH2 - Tầng 1)',
        squadId: 'SQ_HN_NORTH_1F',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 1,
        coverId: 'COV_H_NH2_DEF',
        uePos: [3060, 4250, 20],
        facingDeg: 180,
        watchBreachId: 'NH_Breach_1F_01',
        flankPool: ['COV_H_NH2_DEF', 'COV_H13', 'COV_H14'],
      },
      {
        id: 'FR_HN_NH3_1F',
        name: 'Lính CQB MAT-49 (Nhà phố NH3 - Tầng 1)',
        squadId: 'SQ_HN_NORTH_1F',
        role: 'suppressor',
        weaponKey: 'MAT49',
        act: 1,
        coverId: 'COV_H14',
        uePos: [4440, 4250, 20],
        facingDeg: 180,
        watchBreachId: 'NH_Breach_1F_02',
        flankPool: ['COV_H14', 'COV_H15', 'COV_H_NH2_DEF'],
      },
      {
        id: 'FR_HN_NH3_2F',
        name: 'Xạ thủ MAS-36 (Gác 2 sau NH_Breach_2F_01)',
        squadId: 'SQ_HN_OVERWATCH',
        role: 'flanker',
        weaponKey: 'MAS36',
        act: 1,
        coverId: 'COV_H_NH3_2F_DEF',
        uePos: [4160, 4350, 300],
        facingDeg: 180,
        watchBreachId: 'NH_Breach_2F_01',
        flankPool: ['COV_H_NH3_2F_DEF', 'COV_H17', 'COV_H18'],
      },
      {
        id: 'FR_HN_SH2_2F',
        name: 'Bắn tỉa MAS-36 (Ban công Gác 2 Nam)',
        squadId: 'SQ_HN_OVERWATCH',
        role: 'suppressor',
        weaponKey: 'MAS36',
        act: 1,
        coverId: 'COV_H22',
        uePos: [3800, 2085, 300],
        facingDeg: 90,
        flankPool: ['COV_H22'],
        stationaryPost: true,
      },

      // --- Armored-Car Infantry Escort (2) ---
      {
        id: 'FR_HN_ESCORT_N',
        name: 'Xạ thủ FM 24-29 (Hộ tống thiết giáp Bắc)',
        squadId: 'SQ_HN_ESCORT',
        role: 'suppressor',
        weaponKey: 'FM2429',
        act: 1,
        coverId: 'COV_H09',
        uePos: [5720, 3320, 0],
        facingDeg: 180,
        flankPool: ['COV_H09', 'COV_H10', 'COV_H07'],
      },
      {
        id: 'FR_HN_ESCORT_S',
        name: 'Hộ vệ MAT-49 (Hộ tống thiết giáp Nam)',
        squadId: 'SQ_HN_ESCORT',
        role: 'flanker',
        weaponKey: 'MAT49',
        act: 1,
        coverId: 'COV_H_ESCORT_S',
        uePos: [6240, 2520, 0],
        facingDeg: 180,
        flankPool: ['COV_H_ESCORT_S', 'COV_H10', 'COV_H09'],
      },
    ];

    for (const def of enemyDefs) {
      this._spawnEnemyFromDef(def);
    }
  }

  _spawnEnemyFromDef(def) {
    const weapon = ENEMY_WEAPONS[def.weaponKey] || ENEMY_WEAPONS.MAS36;
    const node = def.coverId ? this.coverById.get(def.coverId) : null;
    const startPos = node ? node.pos.clone() : uePosToThree(def.uePos);
    const actor = this._createSoldierActor('french', weapon.roleTag, startPos, def.facingDeg);
    if (!actor) return;

    const enemy = {
      ...actor,
      id: def.id,
      name: def.name,
      squadId: def.squadId,
      role: def.role || 'suppressor',
      weapon,
      act: def.act || 1,
      flankPool: def.flankPool || [],
      watchBreachId: def.watchBreachId || null,
      stationaryPost: !!def.stationaryPost,

      // Combat & FSM State: COVER | PEEK_FIRE | SUPPRESSED | FLANK_MOVE | GRENADE_EVADE | DEAD
      state: 'COVER',
      alive: true,
      hp: 100,
      maxHp: 100,
      ammoInMag: weapon.magCapacity,
      reloadTimer: 0,

      // Perception & LKP (Zero Aimbot)
      aware: false,
      acquireTimer: 0,
      lostLosTimer: 0,
      warningShotsFired: 0,
      lkpPos: null,
      lkpAge: 99,

      // Cover & Anti-Oscillation Blackboard
      coverId: null,
      previousCoverId: null,
      previousCoverTabooTimer: 0,
      coverSwitchCooldown: 2.5 + Math.random() * 1.5,
      moveTarget: null,
      moveSpeed: 3.1,
      flankPath: [],

      // Suppression & Grenade Evasion
      suppression: 0,
      grenadeDelayTimer: 0,
      grenadeEvadeTimer: 0,
      grenadeEvadeTarget: null,

      // Firing rhythm
      stateTimer: 0.9 + Math.random() * 1.4,
      burstRemaining: 0,
      burstShotTimer: 0,

      // Procedural Articulated Animation State
      crouchAlpha: 0.85,
      leanAlpha: 0,
      leanSide: Math.random() < 0.5 ? -1 : 1,
      recoilAlpha: 0,
      flinchTimer: 0,
      walkPhase: Math.random() * Math.PI * 2,
      breathPhase: Math.random() * Math.PI * 2,
      fallProgress: 0,
      fallDir: Math.random() < 0.5 ? -1 : 1,
      baseFloorY: actor.pos.y,
    };

    if (node && !node.reservedBy) {
      this._reserveCover(enemy, node.id);
    }
    this.enemies.push(enemy);
  }

  // --------------------------------------------------------------------------
  // M8 GREYHOUND ARMORED CAR INITIALIZATION (HANOI 1946)
  // --------------------------------------------------------------------------
  _initArmoredCar(armoredCar) {
    this.armoredCar = armoredCar || null;
    this.armorMeshes = [];
    this.turretState = null;
    if (!this.armoredCar || !this.armoredCar.group) return;

    // Cache solid mesh children only (excludes headlight THREE.Sprite & muzzleFlash cone
    // so raycasting NEVER throws when raycaster.camera is null and bullets never hit glow halos!)
    const flashMesh = this.armoredCar.muzzleFlash || null;
    this.armoredCar.group.traverse((child) => {
      if (child && child.isMesh && !child.isSprite && child !== flashMesh) {
        this.armorMeshes.push(child);
      }
    });

    // Normalize pos vector
    const hullPos = this.armoredCar.pos?.isVector3
      ? this.armoredCar.pos.clone()
      : (Array.isArray(this.armoredCar.pos)
          ? uePosToThree(this.armoredCar.pos)
          : this.armoredCar.group.position.clone());
    this.armoredCar.pos = hullPos;
    if (typeof this.armoredCar.hp !== 'number') this.armoredCar.hp = 100;
    if (typeof this.armoredCar.destroyed !== 'boolean') this.armoredCar.destroyed = false;
    if (typeof this.armoredCar.fireTimer !== 'number') this.armoredCar.fireTimer = 2.0;

    // Auto-detect barrel forward orientation inside armoredCar.turret (prefer explicit muzzleLocal!)
    let barrelLocalAngle = -Math.PI / 2;
    let barrelTipLocal = new THREE.Vector3(-1.45, 0.08, 0);
    const turret = this.armoredCar.turret;
    if (this.armoredCar.muzzleLocal?.isVector3) {
      barrelTipLocal = this.armoredCar.muzzleLocal.clone();
      barrelLocalAngle = Math.atan2(barrelTipLocal.x, barrelTipLocal.z);
    } else if (turret) {
      let bestDistSq = 0.04;
      const pt = new THREE.Vector3();
      turret.updateMatrixWorld(true);
      const invTurret = turret.matrixWorld.clone().invert();
      turret.traverse((child) => {
        if (!child.isMesh || !child.geometry) return;
        child.geometry.computeBoundingBox();
        const bb = child.geometry.boundingBox;
        if (!bb) return;
        const xs = [bb.min.x, bb.max.x];
        const ys = [bb.min.y, bb.max.y];
        const zs = [bb.min.z, bb.max.z];
        for (const x of xs) {
          for (const y of ys) {
            for (const z of zs) {
              pt.set(x, y, z).applyMatrix4(child.matrixWorld).applyMatrix4(invTurret);
              const d2 = pt.x * pt.x + pt.z * pt.z;
              if (d2 > bestDistSq) {
                bestDistSq = d2;
                barrelLocalAngle = Math.atan2(pt.x, pt.z);
                barrelTipLocal.set(pt.x, pt.y, pt.z);
              }
            }
          }
        }
      });
    }

    this.turretState = {
      barrelLocalAngle,
      barrelTipLocal,
      burstRemaining: 0,
      burstShotTimer: 0,
      sweepPhase: 0,
      fireCooldown: this.armoredCar.fireTimer || 2.0,
      ricochetHintCooldown: 0,
      smokeTimer: 0,
      warnedRunner: false,
      wreckVisualsApplied: false,
      muzzleFlashTimer: 0,
    };
  }

  // --------------------------------------------------------------------------
  // BLACKBOARD RESERVATION & EQS COVER SCORING
  // --------------------------------------------------------------------------
  _releaseCover(agent) {
    if (!agent.coverId) return;
    const prev = this.coverById.get(agent.coverId);
    if (prev && prev.reservedBy === agent.id) {
      prev.reservedBy = null;
    }
    agent.previousCoverId = agent.coverId;
    agent.previousCoverTabooTimer = TACTICAL.PREV_COVER_TABOO_SEC;
    agent.coverId = null;
  }

  _reserveCover(agent, nodeId) {
    const node = this.coverById.get(nodeId);
    if (!node) return false;
    if (node.reservedBy && node.reservedBy !== agent.id) return false;
    if (agent.coverId && agent.coverId !== nodeId) {
      this._releaseCover(agent);
    }
    node.reservedBy = agent.id;
    agent.coverId = nodeId;
    return true;
  }

  _isNodeBlockedByUnbreachedWall(fromPos, toPos) {
    if (this.theaterId !== 'hanoi_1946') return false;
    const walls = this.worldInfo?.breachableWalls;
    if (!Array.isArray(walls) || walls.length === 0) return false;

    const fromTag = this._classifyRoomTag('hanoi_1946', fromPos);
    const toTag = this._classifyRoomTag('hanoi_1946', toPos);
    if (fromTag === toTag) return false;

    // Check party-wall crossings in North & South shophouse rows
    const pairs = [
      ['NH1_1F', 'NH2_1F', 'NH_Breach_1F_01'],
      ['NH2_1F', 'NH3_1F', 'NH_Breach_1F_02'],
      ['NH3_1F', 'NH4_1F', 'NH_Breach_1F_03'],
      ['NH2_2F', 'NH3_2F', 'NH_Breach_2F_01'],
      ['NH3_2F', 'NH4_2F', 'NH_Breach_2F_02'],
      ['SH1_1F', 'SH2_1F', 'SH_Breach_1F_01'],
      ['SH2_1F', 'ALLEY', 'SH2_Breach_Alley_01'],
    ];
    for (const [a, b, breachId] of pairs) {
      if ((fromTag === a && toTag === b) || (fromTag === b && toTag === a)) {
        return !this.breachedIds.has(breachId);
      }
    }
    return false;
  }

  _scoreCoverNodeForEnemy(enemy, node, threatPos) {
    if (node.reservedBy && node.reservedBy !== enemy.id) {
      return TACTICAL.PENALTY_RESERVED;
    }
    if (Math.abs(node.pos.y - enemy.pos.y) > 2.4) {
      return -500.0; // Stay on same floor elevation unless stair route
    }
    if (this._isNodeBlockedByUnbreachedWall(enemy.pos, node.pos)) {
      return -800.0;
    }

    // Avoid active grenade blast radius
    for (const g of this.activeGrenades) {
      if (node.pos.distanceTo(g.pos) < TACTICAL.GRENADE_DETECT_RADIUS_M) {
        return TACTICAL.PENALTY_GRENADE_ZONE;
      }
    }

    const toThreatX = threatPos.x - node.pos.x;
    const toThreatZ = threatPos.z - node.pos.z;
    const threatDist = Math.hypot(toThreatX, toThreatZ) || 0.001;
    const threatDirX = toThreatX / threatDist;
    const threatDirZ = toThreatZ / threatDist;

    // 1. BlocksThreatLOS (cover facing toward threat protects crouched soldier)
    const coverDot = node.forwardDir.x * threatDirX + node.forwardDir.z * threatDirZ;
    const blocksThreatLOS = clamp((coverDot + 0.25) / 1.25, 0, 1);

    // 2. OptimalWeaponRange
    const optRange = enemy.weapon.optRange;
    const rangeErr = Math.abs(threatDist - optRange) / Math.max(optRange, 10.0);
    const optimalRangeScore = clamp(1.0 - rangeErr, 0, 1);

    // 3. FlankAngleGain (angle between current enemy->threat and node->threat)
    const curX = threatPos.x - enemy.pos.x;
    const curZ = threatPos.z - enemy.pos.z;
    const curLen = Math.hypot(curX, curZ) || 0.001;
    const cosAngle = clamp((curX * toThreatX + curZ * toThreatZ) / (curLen * threatDist), -1, 1);
    const angleDeg = THREE.MathUtils.radToDeg(Math.acos(cosAngle));
    const flankGain = enemy.role === 'flanker'
      ? clamp(angleDeg / 65.0, 0, 1)
      : clamp(1.0 - angleDeg / 90.0, 0, 0.5);

    // 4. DistancePenalty
    const moveDist = enemy.pos.distanceTo(node.pos);
    const distPenalty = clamp(moveDist / TACTICAL.DIST_NORM_M, 0, 1.4);

    // 5. ExposedToFlank (cover faces AWAY from threat!)
    const exposedToFlank = coverDot < -0.15 ? clamp(-coverDot, 0, 1) : 0.0;

    let score =
      TACTICAL.W_BLOCKS_LOS * blocksThreatLOS +
      TACTICAL.W_OPT_RANGE * optimalRangeScore +
      TACTICAL.W_FLANK_GAIN * flankGain -
      TACTICAL.W_DIST_PENALTY * distPenalty -
      TACTICAL.W_EXPOSED_FLANK * exposedToFlank;

    // Recent cover taboo prevents A -> B -> A oscillation
    if (node.id === enemy.previousCoverId && enemy.previousCoverTabooTimer > 0) {
      score += TACTICAL.PENALTY_RECENT_TABOO;
    }

    // Bonus for freshly unlocked breach flank angles in Hanoi 1946
    for (const wp of this.breachWaypoints.values()) {
      if (node.pos.distanceTo(wp.center) < 9.5) {
        score += TACTICAL.W_BREACH_BONUS;
        break;
      }
    }

    return score;
  }

  _scoreCoverNodeForAlly(ally, node, playerPos, playerForward, nearestEnemyPos) {
    if (node.reservedBy && node.reservedBy !== ally.id) {
      return TACTICAL.PENALTY_RESERVED;
    }

    // Strictly avoid active grenade danger
    for (const g of this.activeGrenades) {
      if (node.pos.distanceTo(g.pos) < TACTICAL.GRENADE_DETECT_RADIUS_M) {
        return TACTICAL.PENALTY_GRENADE_ZONE;
      }
    }

    // Friendly Squad Etiquette: NEVER stand inside player's +/-18 deg, 400cm muzzle cone
    if (this._isInPlayerMuzzleCone(node.pos, playerPos, playerForward)) {
      return TACTICAL.PENALTY_PLAYER_BARREL;
    }

    // Friendly Squad Etiquette: NEVER jam 110cm colonial doorways or breach gaps
    for (const door of this.doorwayZones) {
      if (node.pos.distanceTo(door) < TACTICAL.DOORWAY_AVOID_RADIUS_M) {
        return TACTICAL.PENALTY_DOORWAY_JAM;
      }
    }

    const distToPlayer = node.pos.distanceTo(playerPos);
    if (distToPlayer < 2.2 || distToPlayer > 22.0) {
      return -20.0 - Math.abs(distToPlayer - 8.0);
    }

    // Prefer same elevation band as player
    const elevDiff = Math.abs(node.pos.y - playerPos.y);
    if (elevDiff > 2.2) return -40.0;

    // Prefer staying near player's flanking arc (slightly ahead or beside)
    const idealDist = 5.5 + ally.squadSlot * 2.1;
    const spacingScore = clamp(1.0 - Math.abs(distToPlayer - idealDist) / 14.0, 0, 1);

    let coverOrientScore = 0.5;
    if (nearestEnemyPos) {
      const dx = nearestEnemyPos.x - node.pos.x;
      const dz = nearestEnemyPos.z - node.pos.z;
      const len = Math.hypot(dx, dz) || 0.001;
      const dot = (node.forwardDir.x * dx + node.forwardDir.z * dz) / len;
      coverOrientScore = clamp((dot + 0.3) / 1.3, 0, 1);
    }

    const moveCost = clamp(ally.pos.distanceTo(node.pos) / 22.0, 0, 1);
    let score = 0.50 * spacingScore + 0.35 * coverOrientScore - 0.15 * moveCost;

    if (node.id === ally.previousCoverId && ally.previousCoverTabooTimer > 0) {
      score += TACTICAL.PENALTY_RECENT_TABOO;
    }
    return score;
  }

  _isInPlayerMuzzleCone(point, playerPos, playerForward) {
    const dx = point.x - playerPos.x;
    const dz = point.z - playerPos.z;
    const dist = Math.hypot(dx, dz);
    if (dist < 0.25 || dist > TACTICAL.PLAYER_MUZZLE_CONE_RANGE_M) return false;
    const dy = Math.abs(point.y - playerPos.y);
    if (dy > 1.8) return false;
    const dot = (dx * playerForward.x + dz * playerForward.z) / dist;
    return dot >= Math.cos(TACTICAL.PLAYER_MUZZLE_CONE_HALF_RAD);
  }

  // --------------------------------------------------------------------------
  // EXTERNAL EVENTS (LOCKED CONTRACT METHODS)
  // --------------------------------------------------------------------------
  notifyWallBreached(breachId, worldPos, emitObjectiveEvent = false) {
    if (!breachId) return;
    const alreadyBreached = this.breachedIds.has(breachId);
    this.breachedIds.add(breachId);

    // Sync worldInfo.breachableWalls mesh & collider state cleanly
    let pos = worldPos?.isVector3 ? worldPos.clone() : null;
    const walls = this.worldInfo?.breachableWalls;
    if (Array.isArray(walls)) {
      for (const bw of walls) {
        if (bw && (bw.id === breachId || bw.linkedBreachId === breachId)) {
          if (!pos && bw.pos) {
            pos = bw.pos.isVector3 ? bw.pos.clone() : uePosToThree(bw.pos);
          }
          this._disableBreachWallGeometry(bw);
        }
      }
    }

    if (!pos) pos = new THREE.Vector3();

    // Register flanking waypoint right through the freshly opened breach hole!
    const westPoint = new THREE.Vector3(pos.x - 1.35, pos.y, pos.z);
    const eastPoint = new THREE.Vector3(pos.x + 1.35, pos.y, pos.z);
    westPoint.y = this._sampleFloorY(westPoint.x, westPoint.z, pos.y + 0.35);
    eastPoint.y = this._sampleFloorY(eastPoint.x, eastPoint.z, pos.y + 0.35);
    this.breachWaypoints.set(breachId, {
      id: breachId,
      center: pos.clone(),
      westPoint,
      eastPoint,
    });

    if (alreadyBreached) return;

    // Alert French defenders watching or near this breach & unlock flank moves!
    let alertedFrench = false;
    for (const en of this.enemies) {
      if (!en.alive) continue;
      const dist = en.pos.distanceTo(pos);
      if (en.watchBreachId === breachId || dist < 18.0) {
        en.aware = true;
        en.lkpPos = pos.clone();
        en.lkpAge = 0;
        en.suppression = Math.min(100, en.suppression + (dist < 6.0 ? 55 : 22));
        if (!alertedFrench) {
          this._emitCallout('LOC_FR_HN46_03', 3.4, true);
          alertedFrench = true;
        }
        // Trigger flanking maneuver through or around the new breach!
        if (!en.stationaryPost && en.role === 'flanker' && en.coverSwitchCooldown <= 0.5) {
          en.coverSwitchCooldown = 0;
        }
      }
    }

    // Trigger authentic Vietnamese wall-breach callout from squad!
    this._emitCallout('LOC_VI_HN46_01', 3.6, true);
    if (emitObjectiveEvent) {
      this.callbacks?.onObjectiveEvent?.('wall_breached', {
        breachId,
        pos: pos.clone(),
        breachedCount: this.breachedIds.size,
      });
    }
  }

  _disableBreachWallGeometry(bw) {
    if (!bw) return;
    bw.breached = true;
    bw.hp = 0;
    if (bw.mesh) {
      bw.mesh.visible = false;
    }
    const colliders = this.worldInfo?.wallColliders;
    if (Array.isArray(colliders) && typeof bw.colliderIndex === 'number') {
      const col = colliders[bw.colliderIndex];
      if (col) {
        col.disabled = true;
        col.minX = 1e9; col.maxX = -1e9;
        col.minY = 1e9; col.maxY = -1e9;
        col.minZ = 1e9; col.maxZ = -1e9;
      }
    }
  }

  _shatterBreachableWall(bw) {
    if (!bw || bw.breached) return;
    const pos = bw.pos?.isVector3 ? bw.pos.clone() : (Array.isArray(bw.pos) ? uePosToThree(bw.pos) : new THREE.Vector3());
    this._disableBreachWallGeometry(bw);
    this.audio?.playWallBreach?.();
    this.callbacks?.spawnDebris?.(pos, 18, 'Brick_Masonry');
    for (let i = 0; i < 6; i++) {
      const p = pos.clone().add(new THREE.Vector3((Math.random() - 0.5) * 1.4, Math.random() * 1.6, (Math.random() - 0.5) * 1.4));
      this.callbacks?.spawnSmoke?.(p, 0.55 + Math.random() * 0.35, false);
    }
    this.notifyWallBreached(bw.id, pos, true);
  }

  notifyGrenadeThrown(blastPos) {
    if (!blastPos) return;
    const pos = blastPos.isVector3 ? blastPos.clone() : new THREE.Vector3(blastPos.x || 0, blastPos.y || 0, blastPos.z || 0);
    this.activeGrenades.push({ pos, timer: 2.8 });

    let shouted = false;
    for (const en of this.enemies) {
      if (!en.alive) continue;
      const dist = en.pos.distanceTo(pos);
      if (dist <= TACTICAL.GRENADE_DETECT_RADIUS_M) {
        en.aware = true;
        en.state = 'GRENADE_EVADE';
        en.grenadeDelayTimer = TACTICAL.GRENADE_REACTION_DELAY_SEC;
        en.grenadeEvadeTimer = 2.35;
        this._releaseCover(en);

        // Compute escape target away from blast center along walkable space
        const away = en.pos.clone().sub(pos);
        away.y = 0;
        if (away.lengthSq() < 0.01) away.set(1, 0, 0);
        away.normalize();
        const escapeDist = 6.5;
        let escapeTarget = en.pos.clone().addScaledVector(away, escapeDist);
        escapeTarget.y = this._sampleFloorY(escapeTarget.x, escapeTarget.z, en.pos.y + 0.35);

        // If straight escape hits a wall, try +/-55 deg lateral escape vector
        if (this._collidesWall(escapeTarget.x, escapeTarget.y, escapeTarget.z)) {
          for (const ang of [0.95, -0.95, 1.55, -1.55]) {
            const alt = away.clone().applyAxisAngle(_up, ang);
            const cand = en.pos.clone().addScaledVector(alt, 5.2);
            cand.y = this._sampleFloorY(cand.x, cand.z, en.pos.y + 0.35);
            if (!this._collidesWall(cand.x, cand.y, cand.z)) {
              escapeTarget = cand;
              break;
            }
          }
        }
        en.grenadeEvadeTarget = escapeTarget;

        if (!shouted) {
          this._emitCallout(Math.random() < 0.65 ? 'LOC_FR_TAC_01' : 'LOC_FR_TAC_12', 2.8, true);
          shouted = true;
        }
      }
    }
  }

  notifyPlayerFired(muzzleWorld, aimDir, suppressionRadius = 3.0) {
    if (!muzzleWorld || !aimDir) return;
    this.lastPlayerShotTime = this.simTime;
    this.lastPlayerForward.copy(aimDir).setY(0).normalize();

    const effRadius = Math.max(1.8, suppressionRadius || 3.0);
    let shoutedSuppress = false;

    for (const en of this.enemies) {
      if (!en.alive) continue;

      const distToMuzzle = en.pos.distanceTo(muzzleWorld);
      // Hearing alert on nearby gunfire (realistic hearing radius 34m)
      if (distToMuzzle < 34.0) {
        en.aware = true;
        en.lkpPos = muzzleWorld.clone();
        en.lkpAge = 0;
      }

      // Near-miss bullet whiz suppression check
      _v1.set(en.pos.x, en.pos.y + 1.15, en.pos.z);
      const rayDist = distPointToRay(_v1, muzzleWorld, aimDir, 65.0);
      if (rayDist <= effRadius) {
        const gain = 26.0 + (1.0 - rayDist / effRadius) * 28.0;
        en.suppression = clamp(en.suppression + gain, 0, 100);
        if (en.suppression >= TACTICAL.SUPPRESSION_DUCK_THRESHOLD && en.state !== 'GRENADE_EVADE') {
          en.state = 'SUPPRESSED';
          en.burstRemaining = 0;
          if (!shoutedSuppress) {
            this._emitCallout('LOC_FR_TAC_11', 2.8, false);
            shoutedSuppress = true;
          }
        }
      }
    }

    // Friendly fire near-miss warning (diegetic immersion!)
    for (const ally of this.allies) {
      if (!ally.alive || ally.stationary) continue;
      _v1.set(ally.pos.x, ally.pos.y + 1.2, ally.pos.z);
      const d = distPointToRay(_v1, muzzleWorld, aimDir, 18.0);
      if (d < 0.65) {
        this._emitCallout(Math.random() < 0.5 ? 'LOC_VI_TAC_17' : 'LOC_VI_TAC_18', 2.2, true);
        break;
      }
    }
  }

  // --------------------------------------------------------------------------
  // PLAYER BULLET HIT DETECTION (LOCKED CONTRACT RETURN SHAPE)
  // --------------------------------------------------------------------------
  checkPlayerBulletHit(raycaster, damage, weaponId) {
    const miss = { hitType: 'none', point: null, killed: false, targetId: null };
    if (!raycaster || !raycaster.ray) return miss;

    // Ensure raycaster.camera is populated if any child group ever contains a THREE.Sprite
    if (!raycaster.camera) {
      if (!this.sceneCamera) this.sceneCamera = this._findSceneCamera();
      if (this.sceneCamera) raycaster.camera = this.sceneCamera;
    }

    const ray = raycaster.ray;
    const maxRange = weaponId === 'WPN_BomBaCang' ? 4.8 : 95.0;

    // 1. Find closest solid wall occlusion so rounds don't snipe through buildings
    let closestWallDist = maxRange;
    const colliders = this.worldInfo?.wallColliders;
    const breachableSet = new Set();
    if (Array.isArray(this.worldInfo?.breachableWalls)) {
      for (const bw of this.worldInfo.breachableWalls) {
        if (bw && !bw.breached && typeof bw.colliderIndex === 'number') {
          breachableSet.add(bw.colliderIndex);
        }
      }
    }
    if (Array.isArray(colliders)) {
      for (let i = 0; i < colliders.length; i++) {
        if (breachableSet.has(i)) continue; // Tested explicitly against breachableWalls below
        const w = colliders[i];
        if (!w || w.disabled) continue;
        // Skip armored car hull collider here so slanted armor meshes test accurately in step 3
        if (w.role === 'armored_car_wreck' || (w.id && w.id.includes('ArmoredCar'))) continue;
        const d = rayDistanceAABB(ray.origin, ray.direction, w, closestWallDist);
        if (d < closestWallDist) closestWallDist = d;
      }
    }

    let bestHit = null; // { dist, hitType, point, entity, hitObj }

    // 2. Test Breachable Brick Walls (Hanoi 1946)
    if (Array.isArray(this.worldInfo?.breachableWalls)) {
      for (const bw of this.worldInfo.breachableWalls) {
        if (!bw || bw.breached || !bw.mesh || !bw.mesh.visible) continue;
        const hits = raycaster.intersectObject(bw.mesh, true);
        if (hits.length > 0 && hits[0].distance < closestWallDist) {
          if (!bestHit || hits[0].distance < bestHit.dist) {
            bestHit = { dist: hits[0].distance, hitType: 'breach', point: hits[0].point.clone(), entity: bw };
          }
        }
      }
    }

    // 3. Test M8 Greyhound Armored Car solid meshes (Hanoi 1946)
    if (this.armoredCar && !this.armoredCar.destroyed && this.armorMeshes.length > 0) {
      const hits = raycaster.intersectObjects(this.armorMeshes, false);
      if (hits.length > 0 && hits[0].distance < closestWallDist) {
        if (!bestHit || hits[0].distance < bestHit.dist) {
          bestHit = { dist: hits[0].distance, hitType: 'armor', point: hits[0].point.clone(), entity: this.armoredCar };
        }
      }
    }

    // 4. Test Alive French Defenders
    for (const en of this.enemies) {
      if (!en.alive || !en.rig?.group) continue;
      const hits = raycaster.intersectObject(en.rig.group, true);
      if (hits.length > 0 && hits[0].distance < closestWallDist) {
        if (!bestHit || hits[0].distance < bestHit.dist) {
          bestHit = {
            dist: hits[0].distance,
            hitType: 'enemy',
            point: hits[0].point.clone(),
            entity: en,
            hitObj: hits[0].object,
          };
        }
      }
    }

    if (!bestHit) return miss;

    // Resolve Breachable Wall hit
    if (bestHit.hitType === 'breach') {
      const bw = bestHit.entity;
      const wallDmg = weaponId === 'WPN_BomBaCang' ? 240 : Math.max(18, (damage || 40) * 0.48);
      bw.hp = (typeof bw.hp === 'number' ? bw.hp : 100) - wallDmg;
      this.callbacks?.spawnSmoke?.(bestHit.point, 0.24, false);
      this.callbacks?.spawnDebris?.(bestHit.point, 5, 'Brick_Masonry');
      if (bw.hp <= 0) {
        this._shatterBreachableWall(bw);
      }
      return {
        hitType: 'breach',
        point: bestHit.point,
        killed: !!bw.breached,
        targetId: bw.id || 'BREACH_WALL',
      };
    }

    // Resolve M8 Greyhound Armored Car hit
    if (bestHit.hitType === 'armor') {
      if (weaponId === 'WPN_BomBaCang') {
        this._destroyArmoredCar(bestHit.point, weaponId);
        return {
          hitType: 'armor',
          point: bestHit.point,
          killed: true,
          targetId: 'VEH_M8_GREYHOUND',
        };
      }
      // Bulletproof against rifle/SMG rounds: sparks & Bom Ba Cang tactical hint!
      this.callbacks?.spawnSmoke?.(bestHit.point, 0.18, false);
      this.callbacks?.spawnDebris?.(bestHit.point, 4, 'Armor_Steel');
      if (!this.turretState || this.turretState.ricochetHintCooldown <= 0) {
        if (this.turretState) this.turretState.ricochetHintCooldown = 2.6;
        this.callbacks?.onObjectiveEvent?.('armor_ricochet', {
          hint: 'Đạn thường không xuyên giáp! Đục tường bọc sườn dùng Bom Ba Càng [Phím 4]!',
          pos: bestHit.point.clone(),
        });
      }
      return {
        hitType: 'armor',
        point: bestHit.point,
        killed: false,
        targetId: 'VEH_M8_GREYHOUND',
      };
    }

    // Resolve Enemy Soldier hit
    const en = bestHit.entity;
    const headThresholdY = en.pos.y + (en.crouchAlpha > 0.5 ? 0.90 : 1.30);
    const isHeadshot = (bestHit.hitObj && en.rig.head && (bestHit.hitObj === en.rig.head || bestHit.hitObj.parent === en.rig.head))
      || bestHit.point.y >= headThresholdY;
    const finalDamage = (damage || 50) * (isHeadshot ? 2.2 : 1.0);

    en.hp -= finalDamage;
    en.aware = true;
    en.suppression = clamp(en.suppression + 48, 0, 100);
    en.flinchTimer = 0.24;
    this.callbacks?.spawnSmoke?.(bestHit.point, 0.16, true);

    if (en.hp <= 0) {
      this._killEnemy(en, weaponId, false);
      return {
        hitType: 'enemy',
        point: bestHit.point,
        killed: true,
        targetId: en.id,
      };
    }

    this._emitCallout('LOC_FR_TAC_15', 2.4, false);
    return {
      hitType: 'enemy',
      point: bestHit.point,
      killed: false,
      targetId: en.id,
    };
  }

  // --------------------------------------------------------------------------
  // EXPLOSION DAMAGE: ENEMIES, BREACHABLE WALLS & M8 GREYHOUND ARMORED CAR
  // --------------------------------------------------------------------------
  damageNearExplosion(center, radius = 6.5, maxDamage = 140, isBomBaCang = false) {
    if (!center) return { enemiesKilled: 0, wallsBreached: 0, armoredCarDestroyed: false };
    const blastPos = center.isVector3 ? center.clone() : new THREE.Vector3(center.x || 0, center.y || 0, center.z || 0);
    const effRadius = Math.max(2.0, radius || 6.5);

    let enemiesKilled = 0;
    let wallsBreached = 0;
    let armoredCarDestroyed = false;

    // 1. Damage nearby French defenders
    for (const en of this.enemies) {
      if (!en.alive) continue;
      const dist = en.pos.distanceTo(blastPos);
      if (dist <= effRadius) {
        const falloff = clamp(1.0 - (dist / effRadius) * 0.75, 0.25, 1.0);
        en.hp -= (maxDamage || 140) * falloff;
        en.suppression = 100;
        en.flinchTimer = 0.35;
        if (en.hp <= 0) {
          this._killEnemy(en, isBomBaCang ? 'WPN_BomBaCang' : 'EXPLOSIVE');
          enemiesKilled++;
        } else {
          en.state = 'SUPPRESSED';
        }
      } else if (dist <= effRadius * 1.75) {
        en.suppression = clamp(en.suppression + 60, 0, 100);
        if (en.state !== 'GRENADE_EVADE') en.state = 'SUPPRESSED';
      }
    }

    // 2. Shatter nearby breachable brick walls (Hanoi 1946)
    if (Array.isArray(this.worldInfo?.breachableWalls)) {
      const breachRadius = Math.max(effRadius, 4.8);
      for (const bw of this.worldInfo.breachableWalls) {
        if (!bw || bw.breached) continue;
        const bwPos = bw.pos?.isVector3 ? bw.pos : (Array.isArray(bw.pos) ? uePosToThree(bw.pos) : null);
        if (!bwPos) continue;
        if (bwPos.distanceTo(blastPos) <= breachRadius) {
          this._shatterBreachableWall(bw);
          wallsBreached++;
        }
      }
    }

    // 3. M8 Greyhound Armored Car destruction via Bom Ba Cang or heavy explosive within 5.5m!
    if (this.armoredCar && !this.armoredCar.destroyed) {
      const distToCenter = this.armoredCar.pos.distanceTo(blastPos);
      // Hull half-length is ~2.6m, so surface distance ~ distToCenter - 1.5m
      const surfaceDist = Math.max(0, distToCenter - 1.5);
      const isHeavyCharge = isBomBaCang || (maxDamage >= 350);
      if (isHeavyCharge && surfaceDist <= Math.max(TACTICAL.ARMOR_BLAST_KILL_RADIUS_M, effRadius)) {
        this._destroyArmoredCar(blastPos, isBomBaCang ? 'WPN_BomBaCang' : 'HEAVY_EXPLOSIVE');
        armoredCarDestroyed = true;
      } else if (surfaceDist <= effRadius) {
        // Light grenade shakes armor & reminds player to use Bom Ba Cang
        this.armoredCar.hp = Math.max(20, this.armoredCar.hp - 15);
        this.callbacks?.spawnDebris?.(this.armoredCar.pos, 8, 'Armor_Steel');
        this.callbacks?.onObjectiveEvent?.('armor_ricochet', {
          hint: 'Lựu đạn chỉ làm trầy giáp! Dùng Bom Ba Càng [Phím 4] áp sát phá hủy xe thiết giáp!',
          pos: this.armoredCar.pos.clone(),
        });
      }
    }

    return { enemiesKilled, wallsBreached, armoredCarDestroyed };
  }

  _killEnemy(en, weaponId, playConfirmAudio = true) {
    if (!en.alive) return;
    en.alive = false;
    en.hp = 0;
    en.state = 'DEAD';
    en.fallProgress = 0;
    en.baseFloorY = this._sampleFloorY(en.pos.x, en.pos.z, en.pos.y + 0.35);
    this._releaseCover(en);

    if (playConfirmAudio) {
      this.audio?.playHitConfirm?.(true);
    }

    const remaining = this.enemies.filter((e) => e.alive).length;
    this.callbacks?.onEnemyKilled?.({
      id: en.id,
      name: en.name,
      weaponId: weaponId || 'unknown',
      pos: en.pos.clone(),
      remaining,
      total: this.enemies.length,
    });

    // Squadmate reaction callouts (French "Man down!" or Allied "One down!")
    const nearbyFrench = this.enemies.find((o) => o.alive && o.id !== en.id && o.pos.distanceTo(en.pos) < 18.0);
    if (nearbyFrench && Math.random() < 0.45) {
      this._emitCallout('LOC_FR_TAC_14', 2.8, false);
    } else {
      this._emitCallout('LOC_VI_TAC_11', 2.6, false);
    }

    if (remaining === 0) {
      this.callbacks?.onObjectiveEvent?.('all_enemies_cleared', {
        theaterId: this.theaterId,
      });
      if (this.theaterId === 'hill_a1') {
        this._emitCallout('LOC_VI_B3_03', 4.5, true);
      }
    }
  }

  _destroyArmoredCar(impactPos, weaponId) {
    if (!this.armoredCar || this.armoredCar.destroyed) return;
    this.armoredCar.destroyed = true;
    this.armoredCar.hp = 0;

    const pos = this.armoredCar.pos.clone();
    this.audio?.playDetonation?.(true);

    // Massive dramatic fireball & steel debris burst!
    this.callbacks?.spawnDebris?.(pos.clone().add(new THREE.Vector3(0, 1.0, 0)), 32, 'Armor_Steel');
    this.callbacks?.spawnDebris?.(pos.clone().add(new THREE.Vector3(0, 0.8, 0)), 16, 'Brick_Masonry');
    for (let i = 0; i < 16; i++) {
      const p = pos.clone().add(new THREE.Vector3(
        (Math.random() - 0.5) * 4.2,
        0.5 + Math.random() * 3.2,
        (Math.random() - 0.5) * 3.2
      ));
      this.callbacks?.spawnSmoke?.(p, 0.9 + Math.random() * 0.9, i % 3 !== 0);
    }

    // Visually blow turret askew & char wreck hull (cloning materials safely so shared mats stay clean!)
    if (this.turretState) this.turretState.wreckVisualsApplied = true;
    if (this.armoredCar.turret) {
      this.armoredCar.turret.rotation.z += 0.28;
      this.armoredCar.turret.rotation.x -= 0.16;
      this.armoredCar.turret.position.y += 0.14;
    }
    if (this.armoredCar.group) {
      this.armoredCar.group.traverse((child) => {
        if (child.isMesh && child.material && !Array.isArray(child.material)) {
          const charred = child.material.clone();
          if (charred.color) charred.color.multiplyScalar(0.28);
          if (typeof charred.roughness === 'number') charred.roughness = 0.95;
          if (typeof charred.metalness === 'number') charred.metalness = 0.15;
          child.material = charred;
          this.ownedMaterials.push(charred);
        }
      });
    }

    // Activate persistent flickering wreck blaze light
    this.wreckFireLight.position.set(pos.x, pos.y + 2.1, pos.z);
    this.wreckFireLight.intensity = 42.0;

    // Knock out nearby escort crew caught inside blast shockwave
    for (const en of this.enemies) {
      if (en.alive && en.pos.distanceTo(pos) < 5.2) {
        this._killEnemy(en, weaponId);
      }
    }

    this._emitCallout('LOC_VI_TAC_11', 3.5, true);
    this.callbacks?.onObjectiveEvent?.('armored_car_destroyed', {
      pos,
      impactPos: impactPos ? impactPos.clone() : pos,
      weaponId,
      hint: '💥 Xe thiết giáp M8 Greyhound bị tiêu diệt! Phố Hàng Đào đã mở thông!',
    });
  }

  // --------------------------------------------------------------------------
  // MAIN TICK UPDATE (60 FPS, ZERO GC SPIKES)
  // --------------------------------------------------------------------------
  update(dt, t, playerPos, playerCamPos, playerProne, pointerLocked) {
    if (!playerPos || !playerCamPos) return;
    const step = clamp(dt || 0.016, 0.001, 0.1);
    this.simTime += step;

    // Determine live player forward vector (from scene camera or velocity fallback)
    const playerForward = this._getPlayerForward(playerPos);

    // Decay transient pooled muzzle flash light
    if (this.muzzleLightTimer > 0) {
      this.muzzleLightTimer = Math.max(0, this.muzzleLightTimer - step);
      this.muzzleLight.intensity = this.muzzleLightTimer > 0 ? 22.0 * (this.muzzleLightTimer / 0.07) : 0;
    }

    // Update active grenade danger timers
    for (let i = this.activeGrenades.length - 1; i >= 0; i--) {
      this.activeGrenades[i].timer -= step;
      if (this.activeGrenades[i].timer <= 0) {
        this.activeGrenades.splice(i, 1);
      }
    }

    // Detect player darkness multiplier from lightingZones
    const playerLightMult = this._getPlayerDetectionMultiplier(playerPos, !!playerProne);

    // 1. Update contextual sector/story beats
    this._updateStoryBeats(playerPos);

    // 2. Coordinate Fire-and-Maneuver enemy squads + update every enemy FSM
    this._updateEnemySquads(step, t, playerPos, playerCamPos, !!playerProne, !!pointerLocked, playerLightMult);

    // 3. Update Allied Viet Minh squad (bounding cover, player muzzle cone avoidance, covering fire)
    this._updateAlliedSquad(step, t, playerPos, playerForward);

    // 4. Update Hanoi 1946 M8 Greyhound Armored Car turret & MG bursts
    if (this.armoredCar) {
      this._updateArmoredCar(step, t, playerPos, playerCamPos, !!playerProne, !!pointerLocked);
    }

    this.lastPlayerPos.copy(playerPos);
    this.hasLastPlayerPos = true;
  }

  _getPlayerForward(playerPos) {
    if (!this.sceneCamera) this.sceneCamera = this._findSceneCamera();
    if (this.sceneCamera) {
      this.sceneCamera.getWorldQuaternion(_q1);
      _v5.set(0, 0, -1).applyQuaternion(_q1);
      _v5.y = 0;
      if (_v5.lengthSq() > 1e-4) {
        this.lastPlayerForward.copy(_v5.normalize());
        return this.lastPlayerForward;
      }
    }
    if (this.hasLastPlayerPos) {
      _v5.subVectors(playerPos, this.lastPlayerPos);
      _v5.y = 0;
      if (_v5.lengthSq() > 0.0004) {
        this.lastPlayerForward.copy(_v5.normalize());
      }
    }
    return this.lastPlayerForward;
  }

  _getPlayerDetectionMultiplier(playerPos, playerProne) {
    let mult = 1.0;
    if (playerProne) mult *= TACTICAL.PRONE_DETECT_MULT;

    const zones = this.worldInfo?.lightingZones || this.mapData?.lighting_zones;
    if (Array.isArray(zones)) {
      const ux = playerPos.x * 100;
      const uy = -playerPos.z * 100;
      const uz = playerPos.y * 100;
      for (const z of zones) {
        if (!z || !Array.isArray(z.bounds_min) || !Array.isArray(z.bounds_max)) continue;
        if (
          ux >= z.bounds_min[0] && ux <= z.bounds_max[0] &&
          uy >= z.bounds_min[1] && uy <= z.bounds_max[1] &&
          uz >= z.bounds_min[2] && uz <= z.bounds_max[2]
        ) {
          if ((z.target_ev100 || 0) <= -1.4) {
            mult *= TACTICAL.DARK_DETECT_MULT;
          }
          break;
        }
      }
    }

    // Firing muzzle flash temporarily exposes shooter to nearby alert defenders!
    if (this.simTime - this.lastPlayerShotTime < 1.6) {
      mult *= 0.35;
    }
    return mult;
  }

  _updateStoryBeats(playerPos) {
    if (this.theaterId === 'hill_a1') {
      // Act 1 Dan Cong Hoa Tuyen warm rice & ammo greeting
      if (!this.triggeredStoryBeats.has('a1_dancong') && playerPos.x > 10.0 && playerPos.x < 17.5) {
        this.triggeredStoryBeats.add('a1_dancong');
        this._emitCallout('LOC_VI_P0_01', 4.2, false);
      }
      // Act 2 Outpost Pillbox contact
      if (!this.triggeredStoryBeats.has('a1_pillbox') && playerPos.x > 38.0 && playerPos.x < 52.0) {
        this.triggeredStoryBeats.add('a1_pillbox');
        this._emitCallout('LOC_VI_B1_02', 3.8, true);
      }
      // Act 4 Ham Ngam entry
      if (!this.triggeredStoryBeats.has('a1_bunker') && playerPos.x > 94.0 && playerPos.x < 103.0) {
        this.triggeredStoryBeats.add('a1_bunker');
        this._emitCallout('LOC_VI_B2_01', 3.8, true);
      }
      // Act 4 Dawn Crest counter-attack
      if (!this.triggeredStoryBeats.has('a1_crest') && playerPos.x > 115.5) {
        this.triggeredStoryBeats.add('a1_crest');
        this._emitCallout('LOC_VI_B3_01', 3.8, true);
      }
    } else if (this.theaterId === 'hanoi_1946') {
      // Boulevard Armored Car warning
      if (!this.triggeredStoryBeats.has('hn_armor_spot') && playerPos.x > 18.0 && playerPos.z > -37.0 && playerPos.z < -21.0) {
        this.triggeredStoryBeats.add('hn_armor_spot');
        this._emitCallout('LOC_VI_HN46_02', 3.8, true);
      }
      // 2nd-floor marksman warning
      if (!this.triggeredStoryBeats.has('hn_2f_spot') && playerPos.x > 28.0 && playerPos.x < 44.0) {
        const sh2Marksman = this.enemies.find((e) => e.id === 'FR_HN_SH2_2F' && e.alive);
        if (sh2Marksman) {
          this.triggeredStoryBeats.add('hn_2f_spot');
          this._emitCallout('LOC_VI_HN46_06', 3.6, false);
        }
      }
      // Anti-Armor Ambush Alley Bom Ba Cang rally callout
      if (!this.triggeredStoryBeats.has('hn_alley_charge') && playerPos.x > 47.0 && playerPos.z > -20.5) {
        this.triggeredStoryBeats.add('hn_alley_charge');
        this._emitCallout('LOC_VI_HN46_03', 3.8, true);
      }
    }
  }

  // --------------------------------------------------------------------------
  // ENEMY TACTICAL FSM + FIRE-AND-MANEUVER SQUAD COORDINATOR
  // --------------------------------------------------------------------------
  _updateEnemySquads(dt, t, playerPos, playerCamPos, playerProne, pointerLocked, playerLightMult) {
    // Dynamic squad role balancing: ensure each engaged squad splits into Suppressor + Flanker
    const squads = new Map();
    for (const en of this.enemies) {
      if (!en.alive) continue;
      if (!squads.has(en.squadId)) squads.set(en.squadId, []);
      squads.get(en.squadId).push(en);
    }
    for (const members of squads.values()) {
      if (members.length >= 2) {
        let hasSuppressor = false;
        let hasFlanker = false;
        for (const m of members) {
          if (m.role === 'suppressor') hasSuppressor = true;
          if (m.role === 'flanker') hasFlanker = true;
        }
        if (!hasSuppressor) members[0].role = 'suppressor';
        if (!hasFlanker && !members[members.length - 1].stationaryPost) {
          members[members.length - 1].role = 'flanker';
        }
      }
    }

    for (const en of this.enemies) {
      if (!en.alive) {
        this._updateDeadCollapse(en, dt);
        continue;
      }

      // Tick cooldowns & suppression decay
      en.coverSwitchCooldown = Math.max(0, en.coverSwitchCooldown - dt);
      en.previousCoverTabooTimer = Math.max(0, en.previousCoverTabooTimer - dt);
      en.suppression = Math.max(0, en.suppression - TACTICAL.SUPPRESSION_DECAY_PER_SEC * dt);
      en.recoilAlpha *= Math.exp(-13.0 * dt);
      if (en.flinchTimer > 0) en.flinchTimer = Math.max(0, en.flinchTimer - dt);

      // Reload timer
      if (en.reloadTimer > 0) {
        en.reloadTimer -= dt;
        if (en.reloadTimer <= 0) {
          en.ammoInMag = en.weapon.magCapacity;
        }
      }

      // 1. Humanized Perception (Visual Cone + Lighting + LOS)
      const distToPlayer = en.pos.distanceTo(playerPos);
      const isDarkPost = en.pos.y >= 9.0 && en.pos.x >= 95.0 && en.pos.x <= 114.5; // Ham Ngam dark bunker
      const visionRange = isDarkPost ? TACTICAL.MAX_VISION_INTERIOR_M : TACTICAL.MAX_VISION_EXTERIOR_M;

      let canSeePlayer = false;
      if (distToPlayer <= visionRange) {
        // Eye origin (rises slightly when peeking)
        const eyeY = en.pos.y + (en.state === 'PEEK_FIRE' ? 1.48 : 1.24);
        _v1.set(en.pos.x, eyeY, en.pos.z);

        // Angle relative to facing
        this._yawToForwardXZ(en.yaw, _v2);
        const dx = playerCamPos.x - en.pos.x;
        const dz = playerCamPos.z - en.pos.z;
        const flatDist = Math.hypot(dx, dz) || 0.001;
        const cosAng = (dx * _v2.x + dz * _v2.z) / flatDist;
        const inPeripheral = cosAng >= Math.cos(TACTICAL.PERIPHERAL_HALF_ANGLE_RAD) || en.aware || distToPlayer < 6.0;
        const inFocus = cosAng >= Math.cos(TACTICAL.FOCUS_HALF_ANGLE_RAD);

        if (inPeripheral && this._hasLineOfSight(_v1, playerCamPos, true)) {
          canSeePlayer = true;
          en.aware = true;
          en.lkpPos = playerPos.clone();
          en.lkpAge = 0;
          en.lostLosTimer = 0;

          const reqReaction = (inFocus ? TACTICAL.BASE_REACTION_SEC : TACTICAL.PERIPHERAL_REACTION_SEC) * playerLightMult;
          en.acquireTimer += dt;
          en._readyToFire = en.acquireTimer >= Math.max(TACTICAL.BASE_REACTION_SEC, reqReaction);

          // Share sighting with nearby squadmates
          for (const mate of this.enemies) {
            if (mate.alive && mate.squadId === en.squadId && !mate.aware) {
              mate.aware = true;
              mate.lkpPos = playerPos.clone();
              mate.lkpAge = 0.5;
            }
          }
        }
      }

      if (!canSeePlayer) {
        en.lostLosTimer += dt;
        en.lkpAge += dt;
        en._readyToFire = false;
        if (en.lostLosTimer > 3.2) {
          en.acquireTimer = 0;
          en.warningShotsFired = 0;
        }
        if (en.lkpAge > TACTICAL.LKP_MEMORY_SEC) {
          en.lkpPos = null;
        }
      }

      // 2. State Machine Execution
      let speed = 0;
      const threatPos = canSeePlayer ? playerPos : en.lkpPos;

      switch (en.state) {
        case 'GRENADE_EVADE': {
          if (en.grenadeDelayTimer > 0) {
            en.grenadeDelayTimer -= dt;
            en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, 0.9, 10 * dt);
          } else {
            en.grenadeEvadeTimer -= dt;
            if (en.grenadeEvadeTarget) {
              speed = this._stepSoldierToward(en, en.grenadeEvadeTarget, en.moveSpeed * 1.38, dt);
            }
            en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, 0.15, 8 * dt);
            if (en.grenadeEvadeTimer <= 0 || (en.grenadeEvadeTarget && en.pos.distanceTo(en.grenadeEvadeTarget) < 0.75)) {
              en.state = 'COVER';
              en.grenadeEvadeTarget = null;
              en.coverSwitchCooldown = 0; // Pick safe cover immediately after escaping blast
            }
          }
          break;
        }

        case 'SUPPRESSED': {
          en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, 1.0, 12 * dt);
          en.leanAlpha = THREE.MathUtils.lerp(en.leanAlpha, 0, 10 * dt);
          en.burstRemaining = 0;
          if (en.suppression <= TACTICAL.SUPPRESSION_RECOVER_THRESHOLD) {
            en.state = 'COVER';
            en.stateTimer = 0.8 + Math.random() * 0.9;
          }
          break;
        }

        case 'FLANK_MOVE': {
          en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, 0.12, 8 * dt);
          en.leanAlpha = THREE.MathUtils.lerp(en.leanAlpha, 0, 8 * dt);
          if (en.suppression >= TACTICAL.SUPPRESSION_DUCK_THRESHOLD) {
            en.state = 'SUPPRESSED';
            break;
          }
          const nextPt = en.flankPath.length > 0 ? en.flankPath[0] : en.moveTarget;
          if (!nextPt) {
            en.state = 'COVER';
            en.stateTimer = 0.7 + Math.random() * 0.7;
            break;
          }
          speed = this._stepSoldierToward(en, nextPt, en.moveSpeed, dt);
          if (en.pos.distanceTo(nextPt) < 0.55 || speed < 0.05) {
            if (en.flankPath.length > 0) {
              en.flankPath.shift();
            } else {
              en.moveTarget = null;
              en.state = 'COVER';
              en.stateTimer = 0.65 + Math.random() * 0.8;
            }
          }
          break;
        }

        case 'PEEK_FIRE': {
          if (en.suppression >= TACTICAL.SUPPRESSION_DUCK_THRESHOLD) {
            en.state = 'SUPPRESSED';
            en.burstRemaining = 0;
            break;
          }
          if (en.reloadTimer > 0) {
            en.state = 'COVER';
            break;
          }

          en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, 0.14, 9 * dt);
          en.leanAlpha = THREE.MathUtils.lerp(en.leanAlpha, en.stationaryPost ? 0 : en.leanSide * 0.55, 8 * dt);

          // Determine aim target (player if visible, LKP if recently lost, or allied squadmate for living firefight!)
          const allyTarget = !canSeePlayer ? this._findVisibleAllyForEnemy(en) : null;
          const aimWorld = canSeePlayer
            ? _v3.copy(playerCamPos)
            : (allyTarget
                ? _v3.set(allyTarget.pos.x, allyTarget.pos.y + 1.25, allyTarget.pos.z)
                : (threatPos ? _v3.set(threatPos.x, threatPos.y + 1.2, threatPos.z) : null));

          if (!aimWorld) {
            en.state = 'COVER';
            en.stateTimer = 1.2;
            break;
          }

          // Smoothly rotate toward target
          en.targetYaw = this._dirToYaw(aimWorld.x - en.pos.x, aimWorld.z - en.pos.z);

          // Respect 0.35s human reaction delay before firing at player
          const canShootNow = canSeePlayer ? en._readyToFire : (!!allyTarget || (threatPos && en.lkpAge < 4.5));
          if (canShootNow) {
            en.burstShotTimer -= dt;
            if (en.burstRemaining > 0 && en.burstShotTimer <= 0) {
              this._fireEnemyRound(en, aimWorld, canSeePlayer, playerCamPos, playerProne, pointerLocked);
              en.burstRemaining--;
              en.burstShotTimer = en.weapon.shotInterval;
              en.ammoInMag--;
              if (en.ammoInMag <= 0) {
                en.reloadTimer = en.weapon.reloadSec;
                en.burstRemaining = 0;
                this._emitCallout(Math.random() < 0.5 ? 'LOC_FR_TAC_03' : 'LOC_FR_TAC_04', 2.6, false);
              }
            }
          }

          en.stateTimer -= dt;
          if (en.burstRemaining <= 0 && en.stateTimer <= 0) {
            en.state = 'COVER';
            en.stateTimer = en.weapon.burstCooldownMin
              + Math.random() * (en.weapon.burstCooldownMax - en.weapon.burstCooldownMin);
          }
          break;
        }

        case 'COVER':
        default: {
          en.crouchAlpha = THREE.MathUtils.lerp(en.crouchAlpha, en.stationaryPost ? 0.28 : 0.86, 8 * dt);
          en.leanAlpha = THREE.MathUtils.lerp(en.leanAlpha, 0, 8 * dt);

          // Face cover direction or threat
          if (threatPos) {
            en.targetYaw = this._dirToYaw(threatPos.x - en.pos.x, threatPos.z - en.pos.z);
          } else if (en.coverId && this.coverById.has(en.coverId)) {
            const cn = this.coverById.get(en.coverId);
            en.targetYaw = this._dirToYaw(cn.forwardDir.x, cn.forwardDir.z);
          }

          en.stateTimer -= dt;
          if (en.stateTimer <= 0 && en.reloadTimer <= 0) {
            // Check Fire-and-Maneuver flanking opportunity (respecting >= 2.5s anti-oscillation cooldown!)
            const shouldConsiderFlank =
              !en.stationaryPost &&
              en.coverSwitchCooldown <= 0 &&
              threatPos &&
              distToPlayer < 44.0 &&
              (en.role === 'flanker' || en.lostLosTimer > 4.0);

            if (shouldConsiderFlank && this._tryAssignEnemyFlank(en, threatPos)) {
              break;
            }

            // Otherwise peek & fire disciplined burst if player or ally is in engagement range
            const allyInRange = this._findVisibleAllyForEnemy(en);
            const hasCombatTarget = (canSeePlayer && distToPlayer <= visionRange)
              || (threatPos && en.lkpAge < 4.5 && distToPlayer <= visionRange)
              || !!allyInRange;

            if (hasCombatTarget) {
              en.state = 'PEEK_FIRE';
              en.leanSide = Math.random() < 0.5 ? -1 : 1;
              en.burstRemaining = en.weapon.burstMin
                + Math.floor(Math.random() * (en.weapon.burstMax - en.weapon.burstMin + 1));
              en.burstShotTimer = canSeePlayer ? 0.12 : 0.25;
              en.stateTimer = en.burstRemaining * en.weapon.shotInterval + 0.55;
            } else {
              en.stateTimer = 0.8 + Math.random() * 0.9;
            }
          }
          break;
        }
      }

      // Smooth yaw turning & articulated limb animation
      en.yaw = lerpAngleRad(en.yaw, en.targetYaw, 8.5 * dt);
      en.rig.group.position.copy(en.pos);
      en.rig.group.rotation.y = en.yaw;
      this._animateArticulatedSoldier(en, speed, dt, t);
    }
  }

  _tryAssignEnemyFlank(enemy, threatPos) {
    const candidates = [];
    for (const cid of enemy.flankPool) {
      const n = this.coverById.get(cid);
      if (n) candidates.push(n);
    }
    // Also consider nearby grounded cover nodes in same theater sector
    for (const n of this.coverNodes) {
      if (n.id === enemy.coverId) continue;
      if (enemy.pos.distanceTo(n.pos) <= 18.0 && Math.abs(n.pos.y - enemy.pos.y) <= 2.2) {
        if (!candidates.includes(n)) candidates.push(n);
      }
    }

    const currentNode = enemy.coverId ? this.coverById.get(enemy.coverId) : null;
    const currentScore = currentNode ? this._scoreCoverNodeForEnemy(enemy, currentNode, threatPos) : -1.0;

    let bestNode = null;
    let bestScore = currentScore + 0.16; // Minimum score gain floor prevents jittery switching

    for (const node of candidates) {
      if (node.id === enemy.coverId) continue;
      const sc = this._scoreCoverNodeForEnemy(enemy, node, threatPos);
      if (sc > bestScore) {
        bestScore = sc;
        bestNode = node;
      }
    }

    if (!bestNode) return false;
    if (!this._reserveCover(enemy, bestNode.id)) return false;

    enemy.coverSwitchCooldown = TACTICAL.COVER_SWITCH_COOLDOWN_SEC + Math.random() * 1.4;
    enemy.moveTarget = bestNode.pos.clone();
    enemy.flankPath = [];

    // Route smoothly through unlocked Hanoi breach hole if crossing a breached party wall!
    if (this.theaterId === 'hanoi_1946') {
      const fromTag = this._classifyRoomTag('hanoi_1946', enemy.pos);
      const toTag = this._classifyRoomTag('hanoi_1946', bestNode.pos);
      if (fromTag !== toTag) {
        for (const wp of this.breachWaypoints.values()) {
          if (Math.abs(wp.center.y - enemy.pos.y) < 1.6) {
            enemy.flankPath.push(wp.center.clone());
            break;
          }
        }
      }
    }

    enemy.state = 'FLANK_MOVE';
    this._emitCallout('LOC_FR_TAC_06', 2.8, false);
    return true;
  }

  _fireEnemyRound(en, aimWorld, targetingPlayer, playerCamPos, playerProne, pointerLocked) {
    // World muzzle position from articulated soldier rig
    const muzzleWorld = en.muzzleLocal.clone().applyMatrix4(en.rig.group.matrixWorld);

    // Direction to target with humanized spread & First-Shot Warning Rule!
    const dir = _v4.subVectors(aimWorld, muzzleWorld);
    const dist = dir.length() || 1.0;
    dir.divideScalar(dist);

    const isWarningShot = targetingPlayer && en.warningShotsFired < TACTICAL.INITIAL_WARNING_SHOTS;
    if (targetingPlayer) en.warningShotsFired++;

    let spreadDeg = en.weapon.spreadDeg;
    if (isWarningShot) {
      spreadDeg = TACTICAL.INITIAL_SPREAD_DEG;
    } else if (!targetingPlayer) {
      spreadDeg = 3.2;
    }
    if (en.suppression > 35) spreadDeg += 2.6;

    const spreadRad = THREE.MathUtils.degToRad(spreadDeg);
    let yawErr = (Math.random() - 0.5) * 2.0 * spreadRad;
    let pitchErr = (Math.random() - 0.5) * 1.6 * spreadRad;

    // On initial warning shots, intentionally bias slightly past the player's shoulder
    // so they hear the terrifying supersonic whiz instead of taking cheap instant damage!
    if (isWarningShot) {
      const side = (en.warningShotsFired % 2 === 0 ? 1 : -1);
      yawErr = side * THREE.MathUtils.degToRad(2.4 + Math.random() * 1.6);
      pitchErr = THREE.MathUtils.degToRad(0.6 + Math.random() * 1.0);
    }

    dir.applyAxisAngle(_up, yawErr);
    dir.y = clamp(dir.y + pitchErr, -0.65, 0.65);
    dir.normalize();

    // Visual tracer, muzzle flash & cordite smoke
    this.callbacks?.spawnTracer?.(muzzleWorld, dir, false);
    this.callbacks?.spawnSmoke?.(muzzleWorld, 0.14, false);
    en.recoilAlpha = 1.0;

    this.muzzleLight.position.copy(muzzleWorld);
    this.muzzleLight.intensity = 20.0;
    this.muzzleLightTimer = 0.065;

    // Distance-gated gunshot audio
    if (dist < 36.0) {
      this.audio?.playGunshot?.(en.weapon.audioId, dist < 14.0 && this.theaterId === 'hanoi_1946');
    }

    // Check near-miss supersonic whiz & hit probability against player (ONLY while pointerLocked!)
    if (targetingPlayer) {
      const rayMissDist = distPointToRay(playerCamPos, muzzleWorld, dir, dist + 2.5);
      if (rayMissDist < 2.2) {
        this.audio?.playSupersonicWhiz?.();
      }
      if (pointerLocked && !isWarningShot) {
        const hitThreshold = playerProne ? 0.24 : 0.44;
        const distFactor = clamp(1.0 - dist / 65.0, 0.35, 1.0);
        if (rayMissDist < hitThreshold && Math.random() < 0.72 * distFactor) {
          this.callbacks?.onPlayerDamaged?.(en.weapon.damage, muzzleWorld.clone(), en.weapon.id);
        }
      }
    }
  }

  _findVisibleAllyForEnemy(en) {
    let best = null;
    let bestDist = 36.0;
    _v1.set(en.pos.x, en.pos.y + 1.38, en.pos.z);
    for (const ally of this.allies) {
      if (!ally.alive || ally.stationary) continue;
      const d = en.pos.distanceTo(ally.pos);
      if (d < bestDist) {
        _v2.set(ally.pos.x, ally.pos.y + 1.25, ally.pos.z);
        if (this._hasLineOfSight(_v1, _v2, true)) {
          bestDist = d;
          best = ally;
        }
      }
    }
    return best;
  }

  // --------------------------------------------------------------------------
  // ALLIED VIET MINH SQUAD (BOUNDING COVER, ZERO-BLOCKING ETIQUETTE, SUPPORT FIRE)
  // --------------------------------------------------------------------------
  _updateAlliedSquad(dt, t, playerPos, playerForward) {
    const nearestEnemyToPlayer = this._findNearestAliveEnemy(playerPos, 55.0);

    for (const ally of this.allies) {
      if (!ally.alive) continue;

      ally.coverSwitchCooldown = Math.max(0, ally.coverSwitchCooldown - dt);
      ally.previousCoverTabooTimer = Math.max(0, ally.previousCoverTabooTimer - dt);
      ally.recoilAlpha *= Math.exp(-13.0 * dt);

      // Stationary Act 1 Dan Cong Hoa Tuyen (warm supply carrier, subtle alive look & breathe)
      if (ally.stationary) {
        const dPlayer = ally.pos.distanceTo(playerPos);
        if (dPlayer < 9.0) {
          ally.targetYaw = this._dirToYaw(playerPos.x - ally.pos.x, playerPos.z - ally.pos.z);
        }
        ally.yaw = lerpAngleRad(ally.yaw, ally.targetYaw, 3.5 * dt);
        ally.rig.group.position.copy(ally.pos);
        ally.rig.group.rotation.y = ally.yaw;
        this._animateArticulatedSoldier(ally, 0, dt, t);
        continue;
      }

      const distToPlayer = ally.pos.distanceTo(playerPos);

      // Act-Jump / Fast-Catchup: if player teleported across Acts (> 28m away), cleanly
      // redeploy squadmate to an open grounded cover node near the player!
      if (distToPlayer > 28.0) {
        const catchupNode = this._pickBestAllyCoverNode(ally, playerPos, playerForward, nearestEnemyToPlayer?.pos || null);
        if (catchupNode) {
          this._reserveCover(ally, catchupNode.id);
          ally.pos.copy(catchupNode.pos);
          ally.moveTarget = null;
          ally.coverSwitchCooldown = TACTICAL.COVER_SWITCH_COOLDOWN_SEC;
        }
      }

      // Friendly Squad Etiquette #1: Actively clear player's +/-18 deg, 400cm muzzle cone or personal space!
      const inMuzzleCone = this._isInPlayerMuzzleCone(ally.pos, playerPos, playerForward);
      const tooCloseToPlayer = distToPlayer < 1.35;
      let speed = 0;

      if (inMuzzleCone || tooCloseToPlayer) {
        // Compute perpendicular lateral sidestep vector out of player's line of fire
        const rightX = -playerForward.z;
        const rightZ = playerForward.x;
        const relX = ally.pos.x - playerPos.x;
        const relZ = ally.pos.z - playerPos.z;
        const side = (relX * rightX + relZ * rightZ) >= 0 ? 1 : -1;
        _v1.set(
          ally.pos.x + rightX * side * 1.45,
          ally.pos.y,
          ally.pos.z + rightZ * side * 1.45
        );
        speed = this._stepSoldierToward(ally, _v1, ally.moveSpeed * 1.1, dt);
        ally.crouchAlpha = THREE.MathUtils.lerp(ally.crouchAlpha, 0.25, 8 * dt);
      } else {
        // Dynamically pick a forward grounded cover node as the player advances
        const currentCover = ally.coverId ? this.coverById.get(ally.coverId) : null;
        const needsAdvance = !currentCover
          || currentCover.pos.distanceTo(playerPos) > 16.5
          || this._isInPlayerMuzzleCone(currentCover.pos, playerPos, playerForward);

        if (needsAdvance && ally.coverSwitchCooldown <= 0) {
          const nextNode = this._pickBestAllyCoverNode(ally, playerPos, playerForward, nearestEnemyToPlayer?.pos || null);
          if (nextNode && nextNode.id !== ally.coverId) {
            this._reserveCover(ally, nextNode.id);
            ally.moveTarget = nextNode.pos.clone();
            ally.coverSwitchCooldown = TACTICAL.COVER_SWITCH_COOLDOWN_SEC;
          }
        }

        if (ally.moveTarget) {
          speed = this._stepSoldierToward(ally, ally.moveTarget, ally.moveSpeed, dt);
          ally.crouchAlpha = THREE.MathUtils.lerp(ally.crouchAlpha, 0.14, 8 * dt);
          if (ally.pos.distanceTo(ally.moveTarget) < 0.55 || speed < 0.04) {
            ally.moveTarget = null;
          }
        } else {
          // Hold cover & fire covering tracers toward visible French enemies!
          const visibleEnemy = this._findVisibleEnemyForAlly(ally);
          if (visibleEnemy) {
            ally.targetYaw = this._dirToYaw(visibleEnemy.pos.x - ally.pos.x, visibleEnemy.pos.z - ally.pos.z);
            ally.fireCooldown -= dt;
            if (ally.fireCooldown <= 0) {
              ally.crouchAlpha = THREE.MathUtils.lerp(ally.crouchAlpha, 0.18, 10 * dt);
              this._fireAllyCoveringShot(ally, visibleEnemy);
              ally.fireCooldown = ally.roleTag === 'smg'
                ? (0.14 + (ally.burstRemaining > 0 ? 0 : 1.4 + Math.random() * 1.2))
                : (1.5 + Math.random() * 1.6);
            } else {
              ally.crouchAlpha = THREE.MathUtils.lerp(ally.crouchAlpha, 0.65, 6 * dt);
            }
          } else {
            // Watch cover facing direction
            ally.crouchAlpha = THREE.MathUtils.lerp(ally.crouchAlpha, 0.52, 6 * dt);
            if (currentCover) {
              ally.targetYaw = this._dirToYaw(currentCover.forwardDir.x, currentCover.forwardDir.z);
            } else {
              ally.targetYaw = this._dirToYaw(playerForward.x, playerForward.z);
            }
          }
        }
      }

      ally.yaw = lerpAngleRad(ally.yaw, ally.targetYaw, 8.0 * dt);
      ally.rig.group.position.copy(ally.pos);
      ally.rig.group.rotation.y = ally.yaw;
      this._animateArticulatedSoldier(ally, speed, dt, t);
    }
  }

  _pickBestAllyCoverNode(ally, playerPos, playerForward, nearestEnemyPos) {
    let best = null;
    let bestScore = -15.0;
    for (const node of this.coverNodes) {
      const sc = this._scoreCoverNodeForAlly(ally, node, playerPos, playerForward, nearestEnemyPos);
      if (sc > bestScore) {
        bestScore = sc;
        best = node;
      }
    }
    return best;
  }

  _findVisibleEnemyForAlly(ally) {
    let best = null;
    let bestDist = 42.0;
    _v1.set(ally.pos.x, ally.pos.y + 1.38, ally.pos.z);
    for (const en of this.enemies) {
      if (!en.alive) continue;
      const d = ally.pos.distanceTo(en.pos);
      if (d < bestDist) {
        _v2.set(en.pos.x, en.pos.y + 1.2, en.pos.z);
        if (this._hasLineOfSight(_v1, _v2, true)) {
          bestDist = d;
          best = en;
        }
      }
    }
    return best;
  }

  _findNearestAliveEnemy(pos, maxDist) {
    let best = null;
    let bestDist = maxDist;
    for (const en of this.enemies) {
      if (!en.alive) continue;
      const d = en.pos.distanceTo(pos);
      if (d < bestDist) {
        bestDist = d;
        best = en;
      }
    }
    return best;
  }

  _fireAllyCoveringShot(ally, targetEnemy) {
    const muzzleWorld = ally.muzzleLocal.clone().applyMatrix4(ally.rig.group.matrixWorld);
    const targetPt = _v4.set(targetEnemy.pos.x, targetEnemy.pos.y + 1.22, targetEnemy.pos.z);
    const dir = targetPt.sub(muzzleWorld).normalize();

    // Slight realistic dispersion so allied fire looks authentic and suppresses enemies
    const spread = THREE.MathUtils.degToRad(2.8);
    dir.applyAxisAngle(_up, (Math.random() - 0.5) * spread);
    dir.y += (Math.random() - 0.5) * spread * 0.7;
    dir.normalize();

    this.callbacks?.spawnTracer?.(muzzleWorld, dir, true);
    this.callbacks?.spawnSmoke?.(muzzleWorld, 0.13, false);
    ally.recoilAlpha = 1.0;

    // Genuinely suppress targeted French defender so Fire-and-Maneuver feels alive!
    targetEnemy.suppression = clamp(targetEnemy.suppression + 22, 0, 100);
    if (targetEnemy.suppression >= TACTICAL.SUPPRESSION_DUCK_THRESHOLD && targetEnemy.state !== 'GRENADE_EVADE') {
      targetEnemy.state = 'SUPPRESSED';
      if (Math.random() < 0.25) {
        this._emitCallout('LOC_VI_TAC_10', 2.8, false);
      }
    }

    // Light chip damage (keeps player as decisive finisher while allies help soften targets)
    if (targetEnemy.hp > 25 && Math.random() < 0.28) {
      targetEnemy.hp -= 12;
      targetEnemy.flinchTimer = 0.18;
    }

    // Periodic contextual Vietnamese covering-fire callouts
    if (Math.random() < 0.18) {
      const viPool = this.theaterId === 'hanoi_1946'
        ? ['LOC_VI_TAC_06', 'LOC_VI_HN46_04', 'LOC_VI_TAC_19']
        : ['LOC_VI_TAC_06', 'LOC_VI_B1_03', 'LOC_VI_TAC_08', 'LOC_VI_TAC_10'];
      const pick = viPool[Math.floor(Math.random() * viPool.length)];
      this._emitCallout(pick, 3.0, false);
    }
  }

  // --------------------------------------------------------------------------
  // HANOI 1946 M8 GREYHOUND ARMORED CAR TURRET & MG BURSTS
  // --------------------------------------------------------------------------
  _updateArmoredCar(dt, t, playerPos, playerCamPos, playerProne, pointerLocked) {
    const car = this.armoredCar;
    const ts = this.turretState;
    if (!car || !ts) return;

    if (ts.ricochetHintCooldown > 0) ts.ricochetHintCooldown -= dt;
    if (car.muzzleFlash?.material) {
      if (ts.muzzleFlashTimer > 0) {
        ts.muzzleFlashTimer = Math.max(0, ts.muzzleFlashTimer - dt);
        car.muzzleFlash.material.opacity = ts.muzzleFlashTimer > 0 ? 0.88 * (ts.muzzleFlashTimer / 0.06) : 0.0;
      } else {
        car.muzzleFlash.material.opacity = 0.0;
      }
    }

    // Wreck blaze flicker & rising dark oil smoke after destruction
    if (car.destroyed) {
      if (car.muzzleFlash?.material) car.muzzleFlash.material.opacity = 0.0;
      if (!ts.wreckVisualsApplied) {
        ts.wreckVisualsApplied = true;
        this.wreckFireLight.position.set(car.pos.x, car.pos.y + 2.1, car.pos.z);
        if (car.group) {
          car.group.traverse((child) => {
            if (child.isMesh && child.material && !Array.isArray(child.material)) {
              const charred = child.material.clone();
              if (charred.color) charred.color.multiplyScalar(0.28);
              if (typeof charred.roughness === 'number') charred.roughness = 0.95;
              child.material = charred;
              this.ownedMaterials.push(charred);
            }
          });
        }
      }
      this.wreckFireLight.intensity = 28.0 + Math.sin(t * 14.0) * 8.0 + Math.cos(t * 23.0) * 5.0;
      ts.smokeTimer -= dt;
      if (ts.smokeTimer <= 0) {
        ts.smokeTimer = 0.35;
        const sp = car.pos.clone().add(new THREE.Vector3((Math.random() - 0.5) * 1.5, 1.6, (Math.random() - 0.5) * 1.2));
        this.callbacks?.spawnSmoke?.(sp, 0.75 + Math.random() * 0.45, true);
      }
      return;
    }

    // Check if player is rushing close with Bom Ba Cang (shout French anti-tank alarm!)
    const distToPlayer = car.pos.distanceTo(playerPos);
    if (!ts.warnedRunner && distToPlayer < 14.5) {
      ts.warnedRunner = true;
      this._emitCallout('LOC_FR_HN46_01', 3.4, true);
    }

    // Determine turret tracking target:
    // If player is exposed on the open colonial boulevard, track player aggressively!
    // Otherwise sweep menacingly across the boulevard & mid-street tram barricade!
    const turretOrigin = car.turret
      ? car.turret.getWorldPosition(_v1)
      : _v1.set(car.pos.x - 0.2, car.pos.y + 0.95, car.pos.z);
    const playerOnBoulevard = playerPos.x < 57.5 && playerPos.z > -37.2 && playerPos.z < -20.8;
    const canSeePlayer = playerOnBoulevard && distToPlayer < 50.0 && this._hasLineOfSight(turretOrigin, playerCamPos, true, true);

    ts.sweepPhase += dt * 0.55;
    const targetPos = canSeePlayer
      ? _v2.copy(playerCamPos)
      : _v2.set(32.0 + Math.sin(ts.sweepPhase * 0.7) * 8.0, 1.15, -29.0 + Math.sin(ts.sweepPhase) * 5.4);

    // Smoothly rotate turret toward targetPos in turret parent local space
    if (car.turret) {
      const parentYaw = car.group ? car.group.rotation.y : 0;
      const worldDirX = targetPos.x - turretOrigin.x;
      const worldDirZ = targetPos.z - turretOrigin.z;
      const worldAngle = Math.atan2(worldDirX, worldDirZ);
      const desiredLocalYaw = wrapAngleRad(worldAngle - parentYaw - ts.barrelLocalAngle);
      car.turret.rotation.y = lerpAngleRad(car.turret.rotation.y, desiredLocalYaw, 2.8 * dt);
    }

    // Coaxial MG Tracer Burst Rhythm
    if (ts.burstRemaining > 0) {
      ts.burstShotTimer -= dt;
      if (ts.burstShotTimer <= 0) {
        ts.burstRemaining--;
        ts.burstShotTimer = 0.105;

        // Compute world muzzle position from turret barrel tip
        const muzzleWorld = car.turret
          ? ts.barrelTipLocal.clone().applyMatrix4(car.turret.matrixWorld)
          : turretOrigin.clone().add(new THREE.Vector3(-1.4, 0, 0));

        const dir = _v4.subVectors(targetPos, muzzleWorld).normalize();
        const spreadDeg = canSeePlayer ? (ts.burstRemaining >= 5 ? 3.2 : 1.7) : 3.5;
        const spreadRad = THREE.MathUtils.degToRad(spreadDeg);
        dir.applyAxisAngle(_up, (Math.random() - 0.5) * 2.0 * spreadRad);
        dir.y += (Math.random() - 0.5) * spreadRad;
        dir.normalize();

        this.callbacks?.spawnTracer?.(muzzleWorld, dir, false);
        this.callbacks?.spawnSmoke?.(muzzleWorld, 0.18, false);
        this.muzzleLight.position.copy(muzzleWorld);
        this.muzzleLight.intensity = 28.0;
        this.muzzleLightTimer = 0.06;
        if (car.muzzleFlash?.material) {
          ts.muzzleFlashTimer = 0.06;
          car.muzzleFlash.material.opacity = 0.92;
          car.muzzleFlash.rotation.z = Math.random() * Math.PI;
        }

        if (distToPlayer < 45.0) {
          this.audio?.playGunshot?.('WPN_MAT49', false);
        }

        // Punish running blindly down the open boulevard; reward flanking through shophouses!
        if (canSeePlayer) {
          const missDist = distPointToRay(playerCamPos, muzzleWorld, dir, distToPlayer + 3.0);
          if (missDist < 2.6) {
            this.audio?.playSupersonicWhiz?.();
          }
          if (pointerLocked && ts.burstRemaining < 5) {
            const hitRad = playerProne ? 0.26 : 0.52;
            if (missDist < hitRad && Math.random() < 0.65) {
              this.callbacks?.onPlayerDamaged?.(15, muzzleWorld.clone(), 'M8_COAX_MG');
            }
          }
        }
      }
    } else {
      ts.fireCooldown -= dt;
      if (ts.fireCooldown <= 0) {
        ts.burstRemaining = canSeePlayer ? 7 : 5;
        ts.burstShotTimer = 0.06;
        ts.fireCooldown = canSeePlayer ? (1.9 + Math.random() * 1.1) : (2.8 + Math.random() * 1.4);
        if (canSeePlayer && Math.random() < 0.45) {
          this._emitCallout('LOC_VI_HN46_04', 3.0, false);
        }
      }
    }
  }

  // --------------------------------------------------------------------------
  // MOVEMENT, FLOOR GROUNDING, COLLISION & LOS HELPERS
  // --------------------------------------------------------------------------
  _stepSoldierToward(agent, target, maxSpeed, dt) {
    const dx = target.x - agent.pos.x;
    const dz = target.z - agent.pos.z;
    const dist = Math.hypot(dx, dz);
    if (dist < 0.05) return 0;

    const stepDist = Math.min(dist, maxSpeed * dt);
    const nx = dx / dist;
    const nz = dz / dist;

    agent.targetYaw = this._dirToYaw(nx, nz);

    const tryX = agent.pos.x + nx * stepDist;
    const tryZ = agent.pos.z + nz * stepDist;
    const nextY = this._sampleFloorY(tryX, tryZ, agent.pos.y);

    // Full diagonal move
    if (!this._collidesWall(tryX, nextY, tryZ)) {
      agent.pos.set(tryX, nextY, tryZ);
      return stepDist / dt;
    }

    // Smooth wall-slide along X
    const slideXY = this._sampleFloorY(tryX, agent.pos.z, agent.pos.y);
    if (!this._collidesWall(tryX, slideXY, agent.pos.z)) {
      agent.pos.set(tryX, slideXY, agent.pos.z);
      return Math.abs(nx * stepDist) / dt;
    }

    // Smooth wall-slide along Z
    const slideZY = this._sampleFloorY(agent.pos.x, tryZ, agent.pos.y);
    if (!this._collidesWall(agent.pos.x, slideZY, tryZ)) {
      agent.pos.set(agent.pos.x, slideZY, tryZ);
      return Math.abs(nz * stepDist) / dt;
    }

    return 0;
  }

  _sampleFloorY(x, z, currentY) {
    const floors = this.worldInfo?.floorBoxes;
    if (!Array.isArray(floors) || floors.length === 0) return currentY;
    let bestY = null;
    for (let i = 0; i < floors.length; i++) {
      const b = floors[i];
      if (x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ) {
        if (b.topY <= currentY + 0.60) {
          if (bestY === null || b.topY > bestY) bestY = b.topY;
        }
      }
    }
    return bestY !== null ? bestY : currentY;
  }

  _collidesWall(x, y, z) {
    const walls = this.worldInfo?.wallColliders;
    if (!Array.isArray(walls)) return false;
    const r = TACTICAL.AGENT_RADIUS_M;
    for (let i = 0; i < walls.length; i++) {
      const w = walls[i];
      if (!w || w.disabled) continue;
      if (y + 1.55 > w.minY && y + 0.45 < w.maxY) {
        if (x + r > w.minX && x - r < w.maxX && z + r > w.minZ && z - r < w.maxZ) {
          return true;
        }
      }
    }
    return false;
  }

  // Gently push a grounded cover node or spawn position out of any overlapping
  // sandbag/wall collider along the shortest horizontal penetration axis (zero wall clipping!)
  _declipFromWalls(pos, radius = 0.36) {
    const walls = this.worldInfo?.wallColliders;
    if (!Array.isArray(walls) || walls.length === 0) return;

    for (let pass = 0; pass < 3; pass++) {
      let pushed = false;
      for (let i = 0; i < walls.length; i++) {
        const w = walls[i];
        if (!w || w.disabled) continue;
        if (!(pos.y + 1.55 > w.minY && pos.y + 0.45 < w.maxY)) continue;
        if (pos.x + radius > w.minX && pos.x - radius < w.maxX && pos.z + radius > w.minZ && pos.z - radius < w.maxZ) {
          const penLeft = (pos.x + radius) - w.minX;
          const penRight = w.maxX - (pos.x - radius);
          const penBack = (pos.z + radius) - w.minZ;
          const penFront = w.maxZ - (pos.z - radius);
          const minPen = Math.min(penLeft, penRight, penBack, penFront);
          const pad = 0.03;
          if (minPen === penLeft) pos.x -= (penLeft + pad);
          else if (minPen === penRight) pos.x += (penRight + pad);
          else if (minPen === penBack) pos.z -= (penBack + pad);
          else pos.z += (penFront + pad);
          pushed = true;
        }
      }
      if (!pushed) break;
      const gy = this._sampleFloorY(pos.x, pos.z, pos.y + 0.35);
      if (Math.abs(gy - pos.y) <= 0.75) pos.y = gy;
    }
  }

  _hasLineOfSight(fromPos, toPos, ignoreLowCover = true, ignoreArmoredCar = false) {
    const walls = this.worldInfo?.wallColliders;
    if (!Array.isArray(walls)) return true;

    const ax = fromPos.x, ay = fromPos.y, az = fromPos.z;
    const bx = toPos.x, by = toPos.y, bz = toPos.z;

    for (let i = 0; i < walls.length; i++) {
      const w = walls[i];
      if (!w || w.disabled) continue;
      if (ignoreArmoredCar && (w.role === 'armored_car_wreck' || (w.id && w.id.includes('ArmoredCar')))) continue;
      // When ignoreLowCover is true, let standing/peeking sightlines clear 110cm sandbags
      if (ignoreLowCover && (w.maxY - w.minY) <= 1.22) continue;
      if (segmentIntersectsAABB(ax, ay, az, bx, by, bz, w)) {
        return false;
      }
    }
    return true;
  }

  // --------------------------------------------------------------------------
  // PROCEDURAL ARTICULATED SOLDIER ANIMATION & DYNAMIC COLLAPSE
  // --------------------------------------------------------------------------
  _animateArticulatedSoldier(agent, speed, dt, t) {
    const { rig, rest } = agent;
    if (!rig || !rest) return;

    const isMoving = speed > 0.15;
    if (isMoving) {
      agent.walkPhase += dt * (4.8 + speed * 1.65);
    }

    const strideAmp = isMoving ? clamp(speed / 3.4, 0.25, 0.72) : 0.0;
    const strideSin = Math.sin(agent.walkPhase) * strideAmp;
    const bob = isMoving ? Math.abs(Math.cos(agent.walkPhase)) * 0.045 * strideAmp : 0.0;
    const breathe = Math.sin(t * 2.3 + agent.breathPhase) * 0.012;

    const crouchDrop = (agent.crouchAlpha || 0) * 0.36;
    const leanRoll = -(agent.leanAlpha || 0) * 0.24;
    const leanShiftX = (agent.leanAlpha || 0) * 0.14;
    const recoil = agent.recoilAlpha || 0;
    const flinch = agent.flinchTimer > 0 ? Math.sin((agent.flinchTimer / 0.24) * Math.PI) * 0.28 : 0;

    // Legs: smooth stride swing when moving, knee bend when crouched
    if (rig.legL && rest.legL) {
      rig.legL.rotation.x = rest.legL.rot.x + strideSin - (agent.crouchAlpha || 0) * 0.28;
      rig.legL.position.y = rest.legL.pos.y - crouchDrop * 0.35;
    }
    if (rig.legR && rest.legR) {
      rig.legR.rotation.x = rest.legR.rot.x - strideSin - (agent.crouchAlpha || 0) * 0.28;
      rig.legR.position.y = rest.legR.pos.y - crouchDrop * 0.35;
    }

    // Torso: breathing, crouch hunch, cover peek lean, hit flinch
    if (rig.torso && rest.torso) {
      rig.torso.position.x = rest.torso.pos.x + leanShiftX;
      rig.torso.position.y = rest.torso.pos.y - crouchDrop + bob + breathe;
      rig.torso.rotation.x = rest.torso.rot.x + (agent.crouchAlpha || 0) * 0.22 - flinch;
      rig.torso.rotation.z = rest.torso.rot.z + leanRoll;
    }

    // Head: watchful scanning & crouch tuck
    if (rig.head && rest.head) {
      const scanYaw = isMoving ? 0 : Math.sin(t * 0.85 + agent.breathPhase) * 0.22;
      rig.head.position.x = rest.head.pos.x + leanShiftX * 1.15;
      rig.head.position.y = rest.head.pos.y - crouchDrop + bob + breathe;
      rig.head.rotation.y = rest.head.rot.y + scanYaw;
      rig.head.rotation.x = rest.head.rot.x + (agent.crouchAlpha || 0) * 0.15 - flinch * 0.7;
    }

    // Arms & Weapon: counter-swing while sprinting, sharp kick recoil when firing
    const armRecoilX = -recoil * 0.26 * this.rigForwardSign;
    const armSwing = isMoving ? strideSin * 0.42 : 0;
    if (rig.armL && rest.armL) {
      rig.armL.position.x = rest.armL.pos.x + leanShiftX;
      rig.armL.position.y = rest.armL.pos.y - crouchDrop + bob + breathe;
      rig.armL.rotation.x = rest.armL.rot.x - armSwing + armRecoilX * 0.65;
    }
    if (rig.armR && rest.armR) {
      rig.armR.position.x = rest.armR.pos.x + leanShiftX;
      rig.armR.position.y = rest.armR.pos.y - crouchDrop + bob + breathe;
      rig.armR.rotation.x = rest.armR.rot.x + armSwing + armRecoilX;
    }
    if (rig.gun && rest.gun) {
      rig.gun.position.x = rest.gun.pos.x + leanShiftX;
      rig.gun.position.y = rest.gun.pos.y - crouchDrop + bob + breathe + recoil * 0.025;
      rig.gun.position.z = rest.gun.pos.z - recoil * 0.065 * this.rigForwardSign;
      rig.gun.rotation.x = rest.gun.rot.x + armRecoilX * 0.85;
    }
  }

  _updateDeadCollapse(en, dt) {
    if (en.fallProgress >= 1.0) return;
    en.fallProgress = Math.min(1.0, en.fallProgress + dt * 1.95);
    // Ease-in quadratic gravity fall with cushioned final settle
    const ease = en.fallProgress < 0.82
      ? (en.fallProgress / 0.82) * (en.fallProgress / 0.82)
      : 1.0 - Math.sin(((en.fallProgress - 0.82) / 0.18) * Math.PI) * 0.03;

    const grp = en.rig.group;
    grp.rotation.x = ease * (Math.PI * 0.48) * en.fallDir;
    grp.rotation.z = ease * 0.22 * en.fallDir;
    grp.position.y = en.baseFloorY + (1.0 - ease) * 0.02 + ease * 0.14;

    if (en.rig.armL && en.rest.armL) {
      en.rig.armL.rotation.z = en.rest.armL.rot.z + ease * 0.65;
    }
    if (en.rig.armR && en.rest.armR) {
      en.rig.armR.rotation.z = en.rest.armR.rot.z - ease * 0.55;
    }
    if (en.rig.legL && en.rest.legL) {
      en.rig.legL.rotation.x = en.rest.legL.rot.x + ease * 0.25;
    }
    if (en.rig.legR && en.rest.legR) {
      en.rig.legR.rotation.x = en.rest.legR.rot.x - ease * 0.18;
    }
  }

  // --------------------------------------------------------------------------
  // ANTI-SPAM CALLOUT DISPATCH
  // --------------------------------------------------------------------------
  _emitCallout(locId, duration = 3.2, isCritical = false) {
    if (!locId || !this.callbacks?.onCallout) return;
    const globalGap = isCritical ? TACTICAL.CALLOUT_COOLDOWN_CRIT : TACTICAL.CALLOUT_COOLDOWN_STD;
    if (this.simTime - this.lastGlobalCalloutTime < globalGap) return;

    const lastSpecific = this.calloutCooldownById.get(locId) ?? -99;
    if (this.simTime - lastSpecific < (isCritical ? 4.0 : 12.0)) return;

    this.lastGlobalCalloutTime = this.simTime;
    this.calloutCooldownById.set(locId, this.simTime);
    this.callbacks.onCallout(locId, duration);
  }

  // --------------------------------------------------------------------------
  // STATS & CLEAN DISPOSAL (LOCKED CONTRACT METHODS)
  // --------------------------------------------------------------------------
  getStats() {
    let enemiesAlive = 0;
    for (const e of this.enemies) {
      if (e.alive) enemiesAlive++;
    }
    let alliesAlive = 0;
    for (const a of this.allies) {
      if (a.alive) alliesAlive++;
    }
    return {
      enemiesAlive,
      enemiesTotal: this.enemies.length,
      alliesAlive,
      armoredCarDestroyed: !!(this.armoredCar && this.armoredCar.destroyed),
      breachedCount: this.breachedIds.size,
    };
  }

  dispose() {
    if (this.aiGroup && this.scene) {
      this.scene.remove(this.aiGroup);
    }
    for (const m of this.ownedMaterials) {
      m?.dispose?.();
    }
    for (const g of this.ownedGeometries) {
      g?.dispose?.();
    }
    this.ownedMaterials = [];
    this.ownedGeometries = [];

    this.allies = [];
    this.enemies = [];
    this.coverNodes = [];
    this.coverById.clear();
    this.doorwayZones = [];
    this.breachedIds.clear();
    this.breachWaypoints.clear();
    this.activeGrenades = [];
    this.armoredCar = null;
    this.armorMeshes = [];
    this.turretState = null;
    this.aiGroup = null;
  }
}
