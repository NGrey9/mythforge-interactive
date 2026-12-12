import * as THREE from './vendor/three.module.min.js';
import { createPhotorealMaterials } from './textures.js';
import {
  createBodycamPostMaterial,
  createBloomExtractMaterial,
  createBloomBlurMaterial,
} from './shaders.js';
import { uePosToThree, buildDetailedWeapons, buildTheaterWorld } from './worldBuilder.js';
import { Project54AudioEngine } from './audio.js';
import { DualTheaterAIManager } from './aiCombat.js';

// ============================================================================
// PROJECT: 54 — DUAL-THEATER BODYCAM TACTICAL FPS ENGINE (60 FPS WEBGL2)
// Theaters:
//   1. 'hanoi_1946' : Mat Tran I — Ha Noi 19/12/1946 Colonial Street & Breach CQB
//   2. 'hill_a1'    : Mat Tran II — Doi A1 (Eliane 2) Dien Bien Phu 06-07/05/1954
// ============================================================================

const cmToM = (v) => v / 100.0;
const $ = (id) => document.getElementById(id);

function toVec3(v) {
  if (!v) return new THREE.Vector3();
  if (v instanceof THREE.Vector3) return v.clone();
  if (Array.isArray(v)) return new THREE.Vector3(v[0] || 0, v[1] || 0, v[2] || 0);
  return new THREE.Vector3(v.x || 0, v.y || 0, v.z || 0);
}

// ============================================================================
// COMFORT, OPTICS & ACCESSIBILITY SETTINGS (ALL 5 MANDATORY P0 CONTROLS)
// ============================================================================
const comfort = {
  overlayMode: 'raw1954',      // 'raw1954' (default, zero REC) | 'bodycam' | 'clean'
  fisheyeStrength: 0.65,       // 0.0 .. 1.0
  cameraStability: 1.0,        // 0.15 .. 1.0
  fov: 92,                     // 75 .. 110
  chromaticAberration: true,   // independent R^3 CA toggle
  tinnitusSafeFilter: false,   // disables 4.2 kHz ear-ringing tone
  subtitles: 'vi',             // 'vi' | 'both' | 'off'
};

// ============================================================================
// THEATER DEFINITIONS, LOADOUTS & CHECKPOINTS
// ============================================================================
const THEATER_CONFIG = {
  hanoi_1946: {
    id: 'hanoi_1946',
    title: 'MẶT TRẬN I · HÀ NỘI 19/12/1946 — PHỐ CỔ ĐỤC TƯỜNG THÔNG NHÀ',
    shortLabel: 'HÀ NỘI 1946',
    timestamp: '1946-12-19 20:03:19 +07',
    camTag: 'CAM-54 // HN-1946-CQB',
    acousticProfile: 'cqb_brick',
    specialBtnLabel: '💥 Phá Tường / Bom Ba Càng',
    loadout: ['WPN_MosinM44', 'WPN_StenMkII', 'WPN_MAT49', 'WPN_BomBaCang'],
    defaultWeapon: 'WPN_StenMkII',
    spawnUE: [1120, 2860, 0],
    lookTargetUE: [5880, 2780, 125],
    ambientSky: 0x1e222a,
    fogColor: 0x1e222a,
    fogDensity: 0.016,
    openingCallout: 'LOC_VI_HN46_02',
    vantages: {
      1: { uePos: [1120, 2860, 0], lookTarget: [5880, 2780, 125], weapon: 'WPN_StenMkII', callout: 'LOC_VI_HN46_02' },
      2: { uePos: [1480, 4402, 20], lookTarget: [2200, 4402, 140], weapon: 'WPN_StenMkII', callout: 'LOC_VI_HN46_08' },
      3: { uePos: [2950, 3700, 300], lookTarget: [5880, 2780, 140], weapon: 'WPN_MosinM44', callout: 'LOC_VI_HN46_06' },
      4: { uePos: [4935, 1880, 20], lookTarget: [5880, 2780, 120], weapon: 'WPN_BomBaCang', callout: 'LOC_VI_HN46_03' },
    },
  },
  hill_a1: {
    id: 'hill_a1',
    title: 'MẶT TRẬN II · ĐỒI A1 (ELIANE 2) — ĐIỆN BIÊN PHỦ 06–07/05/1954',
    shortLabel: 'ĐỒI A1 1954',
    timestamp: '1954-05-06 20:25:14 +07',
    camTag: 'CAM-54 // A1-ELIANE2',
    acousticProfile: 'trench',
    specialBtnLabel: '💥 Kích Nổ 960kg TNT',
    loadout: ['WPN_MosinM44', 'WPN_MAT49', 'WPN_PPSh41'],
    defaultWeapon: 'WPN_MosinM44',
    spawnUE: [1050, 4100, 125],
    lookTargetUE: [2400, 4100, 395],
    ambientSky: 0x1b2430,
    fogColor: 0x1b2430,
    fogDensity: 0.018,
    openingCallout: 'LOC_VI_P0_01',
  },
};

const HILL_A1_ACTS = {
  1: {
    label: 'HỒI 1 · HÀO XUẤT PHÁT ĐÊM 06/05/1954 (DÂN CÔNG & PHÁO SÁNG)',
    objective: 'Hồi 1/4: Vượt hào đêm tiếp đạn Dân công tiến lên ngã ba sườn đồi',
    uePos: [1050, 4100, 125],
    lookTarget: [2400, 4100, 395],
    weapon: 'WPN_MosinM44',
    ambientSky: 0x1b2430,
    fogColor: 0x1b2430,
    fogDensity: 0.018,
    callout: 'LOC_VI_P0_01',
    timestamp: '1954-05-06 20:25:14 +07',
  },
  2: {
    label: 'HỒI 2 · ĐỘT PHÁ LÔ CỐT TIỀN TIÊU (SƯỜN HỐ PHÁO — MAT-49)',
    objective: 'Hồi 2/4: Đột phá Lô cốt tiền tiêu & thu giữ tiểu liên MAT-49',
    uePos: [4420, 4450, 400],
    lookTarget: [5280, 4300, 610],
    weapon: 'WPN_MAT49',
    ambientSky: 0x1b2430,
    fogColor: 0x1b2430,
    fogDensity: 0.018,
    callout: 'LOC_FR_TAC_04',
    timestamp: '1954-05-06 20:29:42 +07',
  },
  3: {
    label: 'HỒI 3 · ĐỊA CHẤN 960 KG TNT & HỐ PHÁO CÂY ĐA CỤT',
    objective: 'Hồi 3/4: Kích nổ 960 kg TNT [Phím F] & chiếm Hố Pháo Cây Đa Cụt',
    uePos: [7250, 4050, 700],
    lookTarget: [8350, 4900, 920],
    weapon: 'WPN_PPSh41',
    ambientSky: 0x1b2430,
    fogColor: 0x1b2430,
    fogDensity: 0.018,
    callout: 'LOC_VI_P0_05',
    timestamp: '1954-05-06 20:30:02 +07',
  },
  4: {
    label: 'HỒI 4 · HẦM NGẦM TỐI ĐEN → BÌNH MINH ĐỈNH ĐỒI A1 (07/05/1954)',
    objective: 'Hồi 4/4: Vượt Hầm Ngầm tối đen ra Bình Minh & cắm cờ Đỉnh Đồi A1',
    uePos: [11350, 4300, 1115],
    lookTarget: [13100, 4300, 1490],
    weapon: 'WPN_MosinM44',
    ambientSky: 0xb8cbd6,
    fogColor: 0xb8cbd6,
    fogDensity: 0.013,
    callout: 'LOC_VI_B3_03',
    timestamp: '1954-05-07 05:18:09 +07',
  },
};

const WEAPON_LABELS_VI = {
  WPN_MosinM44: 'Mosin-Nagant M44 (7.62×54mmR · Kẹp 5 viên)',
  WPN_StenMkII: 'Sten Mk II Tự Vệ Thành (9×19mm · Băng ngang 32 viên)',
  WPN_MAT49: 'MAT-49 Chiến Lợi Phẩm (9×19mm · 32 viên)',
  WPN_PPSh41: 'PPSh-41 (7.62×25mm · Băng trống 71 viên)',
  WPN_BomBaCang: 'Bom Ba Càng Chống Tăng (Nhấp Trái lao công phá xe giáp M8!)',
};

const FALLBACK_MUZZLE_OFFSETS = {
  WPN_MosinM44: new THREE.Vector3(0, 0.024, -0.92),
  WPN_StenMkII: new THREE.Vector3(0, 0.020, -0.66),
  WPN_MAT49: new THREE.Vector3(0, 0.018, -0.62),
  WPN_PPSh41: new THREE.Vector3(0, 0.024, -0.68),
  WPN_BomBaCang: new THREE.Vector3(0, 0.0, -1.45),
};

// ============================================================================
// RENDERER, SCENE, CAMERA & BODYCAM GLSL POST-PROCESS PIPELINE
// ============================================================================
const canvas = $('game-canvas');
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: false,
  powerPreference: 'high-performance',
});
renderer.setPixelRatio(1.0);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.autoUpdate = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping; // ACES filmic tonemapping happens in GLSL bodycam pass!

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1e222a);
scene.fog = new THREE.FogExp2(0x1e222a, 0.016);

const camera = new THREE.PerspectiveCamera(comfort.fov, window.innerWidth / window.innerHeight, 0.04, 450);
scene.add(camera);

const supportsHalfFloatRT = Boolean(
  renderer.capabilities.isWebGL2 &&
  (renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float'))
);
const sceneColorType = supportsHalfFloatRT ? THREE.HalfFloatType : THREE.UnsignedByteType;

function makeSceneRT(w, h) {
  const safeW = Math.max(1, Math.floor(w));
  const safeH = Math.max(1, Math.floor(h));
  const depthTex = new THREE.DepthTexture(safeW, safeH);
  depthTex.format = THREE.DepthFormat;
  depthTex.type = THREE.UnsignedIntType;
  depthTex.minFilter = THREE.NearestFilter;
  depthTex.magFilter = THREE.NearestFilter;
  return new THREE.WebGLRenderTarget(safeW, safeH, {
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    type: sceneColorType,
    depthTexture: depthTex,
    depthBuffer: true,
  });
}

function makeBloomRT(w, h) {
  return new THREE.WebGLRenderTarget(
    Math.max(1, Math.floor(w * 0.5)),
    Math.max(1, Math.floor(h * 0.5)),
    {
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      format: THREE.RGBAFormat,
      type: sceneColorType,
      depthBuffer: false,
      stencilBuffer: false,
    }
  );
}

const initRTW = Math.max(1, Math.floor(window.innerWidth * renderer.getPixelRatio()));
const initRTH = Math.max(1, Math.floor(window.innerHeight * renderer.getPixelRatio()));
const initBloomW = Math.max(1, Math.floor(initRTW * 0.5));
const initBloomH = Math.max(1, Math.floor(initRTH * 0.5));

let rt = makeSceneRT(initRTW, initRTH);
const bloomRT_A = makeBloomRT(initRTW, initRTH);
const bloomRT_B = makeBloomRT(initRTW, initRTH);

const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const fullscreenQuadGeo = new THREE.PlaneGeometry(2, 2);

const mats = createPhotorealMaterials(renderer);

// Half-Resolution (0.5x) Optical Bloom / Halation Extract + Separable 9-Tap Gaussian Blur Pipeline
const bloomExtractMat = createBloomExtractMaterial(rt.texture);
if (bloomExtractMat.uniforms?.uTexelSize?.value?.set) {
  bloomExtractMat.uniforms.uTexelSize.value.set(1.0 / initRTW, 1.0 / initRTH);
}
const bloomExtractScene = new THREE.Scene();
bloomExtractScene.add(new THREE.Mesh(fullscreenQuadGeo, bloomExtractMat));

const bloomBlurHMat = createBloomBlurMaterial(bloomRT_A.texture, new THREE.Vector2(1.0, 0.0));
if (bloomBlurHMat.uniforms?.uTexelSize?.value?.set) {
  bloomBlurHMat.uniforms.uTexelSize.value.set(1.0 / initBloomW, 1.0 / initBloomH);
}
const bloomBlurHScene = new THREE.Scene();
bloomBlurHScene.add(new THREE.Mesh(fullscreenQuadGeo, bloomBlurHMat));

const bloomBlurVMat = createBloomBlurMaterial(bloomRT_B.texture, new THREE.Vector2(0.0, 1.0));
if (bloomBlurVMat.uniforms?.uTexelSize?.value?.set) {
  bloomBlurVMat.uniforms.uTexelSize.value.set(1.0 / initBloomW, 1.0 / initBloomH);
}
const bloomBlurVScene = new THREE.Scene();
bloomBlurVScene.add(new THREE.Mesh(fullscreenQuadGeo, bloomBlurVMat));

// Final TRUE-BODYCAM Composite Pass (tScene + WebGL2 tDepth SSAO/DOF/Mist + 0.5x tBloom Halation)
const postScene = new THREE.Scene();
const postMat = createBodycamPostMaterial(rt.texture, mats.lensMaskTex, rt.depthTexture, bloomRT_A.texture);
if (postMat.uniforms.uResolution?.value?.set) {
  postMat.uniforms.uResolution.value.set(initRTW, initRTH);
}
if (postMat.uniforms.uCameraNear) postMat.uniforms.uCameraNear.value = camera.near;
if (postMat.uniforms.uCameraFar) postMat.uniforms.uCameraFar.value = camera.far;
if (postMat.uniforms.uDistortionStrength) {
  postMat.uniforms.uDistortionStrength.value = comfort.fisheyeStrength;
}
postScene.add(new THREE.Mesh(fullscreenQuadGeo, postMat));

const audio = new Project54AudioEngine();

// ============================================================================
// LOADED JSON CONTRACT STORAGE
// ============================================================================
const theatersData = { hanoi_1946: null, hill_a1: null };
const weaponSpecs = {};
let penetrationMatrix = null;
const calloutMap = {};

// Active theater world & AI
let currentTheaterId = 'hanoi_1946';
let worldInfo = null;
let normalizedZones = [];
let aiManager = null;
let currentAcousticProfile = 'cqb_brick';
let isTheaterLoading = false;

// Pending timers cleared cleanly on theater switch (zero cross-theater leaks!)
const pendingTimers = new Set();
function scheduleTimer(fn, ms) {
  const id = setTimeout(() => {
    pendingTimers.delete(id);
    fn();
  }, ms);
  pendingTimers.add(id);
  return id;
}
function clearPendingTimers() {
  for (const id of pendingTimers) clearTimeout(id);
  pendingTimers.clear();
}

// ============================================================================
// FIRST-PERSON WEAPON RIG & VIEWMODELS (FROM worldBuilder.js)
// ============================================================================
const weaponRig = new THREE.Group();
camera.add(weaponRig);

// Tight chest-range fill light keeps oiled walnut, blued steel & hands crisp without glaring nearby trench/bunker walls
const weaponFillLight = new THREE.PointLight(0xc2b8a8, 0.24, 1.2, 2.0);
weaponFillLight.position.set(-0.18, 0.22, -0.08);
camera.add(weaponFillLight);

const muzzleFlashLight = new THREE.PointLight(0xffb454, 0, 14, 2);
weaponRig.add(muzzleFlashLight);

const muzzleFlashMat = new THREE.MeshBasicMaterial({
  color: 0xffd785,
  transparent: true,
  opacity: 0.0,
  blending: THREE.AdditiveBlending,
  depthWrite: false,
});
const muzzleFlashMesh = new THREE.Mesh(new THREE.ConeGeometry(0.058, 0.22, 6), muzzleFlashMat);
muzzleFlashMesh.rotation.x = -Math.PI / 2;
weaponRig.add(muzzleFlashMesh);

const explosionFlashLight = new THREE.PointLight(0xff8e36, 0, 42, 1.5);
scene.add(explosionFlashLight);

let weaponMeshes = {};
let mosinBoltGroup = null;
let mosinBoltBaseZ = -0.11;
let muzzleOffsets = {};

function getMuzzleLocalOffset(weaponId) {
  const raw = muzzleOffsets?.[weaponId];
  if (raw instanceof THREE.Vector3) return raw;
  if (Array.isArray(raw)) return new THREE.Vector3(raw[0], raw[1], raw[2]);
  if (raw && typeof raw.x === 'number') return new THREE.Vector3(raw.x, raw.y, raw.z);
  return FALLBACK_MUZZLE_OFFSETS[weaponId] || FALLBACK_MUZZLE_OFFSETS.WPN_MAT49;
}

// ============================================================================
// POOLED VFX, BRASS CASINGS, GRENADES & 96-DECAL INSTANCED RING BUFFER
// ============================================================================
const MAX_DECALS = 96;
const decalGeo = new THREE.PlaneGeometry(0.11, 0.11);
const decalInstanced = new THREE.InstancedMesh(
  decalGeo,
  mats.decalBulletMat || new THREE.MeshBasicMaterial({ color: 0x161210, transparent: true, opacity: 0.85, depthWrite: false }),
  MAX_DECALS
);
decalInstanced.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
decalInstanced.frustumCulled = false;
decalInstanced.castShadow = false;
decalInstanced.receiveShadow = false;
scene.add(decalInstanced);

let decalCursor = 0;
const _zeroMatrix = new THREE.Matrix4().makeScale(0, 0, 0);
const _decalMatrix = new THREE.Matrix4();
const _decalPos = new THREE.Vector3();
const _decalQuat = new THREE.Quaternion();
const _decalScale = new THREE.Vector3();
const _zAxis = new THREE.Vector3(0, 0, 1);
const _yAxis = new THREE.Vector3(0, 1, 0);

function resetDecalPool() {
  decalCursor = 0;
  for (let i = 0; i < MAX_DECALS; i++) {
    decalInstanced.setMatrixAt(i, _zeroMatrix);
  }
  decalInstanced.instanceMatrix.needsUpdate = true;
}
resetDecalPool();

function spawnBulletDecal(point, normal, scale = 1.0) {
  const n = normal.clone().normalize();
  _decalPos.copy(point).addScaledVector(n, 0.012);
  _decalQuat.setFromUnitVectors(_zAxis, n);
  const roll = new THREE.Quaternion().setFromAxisAngle(_zAxis, Math.random() * Math.PI * 2);
  _decalQuat.multiply(roll);
  const s = (0.78 + Math.random() * 0.45) * scale;
  _decalScale.set(s, s, 1);
  _decalMatrix.compose(_decalPos, _decalQuat, _decalScale);
  decalInstanced.setMatrixAt(decalCursor, _decalMatrix);
  decalInstanced.instanceMatrix.needsUpdate = true;
  decalCursor = (decalCursor + 1) % MAX_DECALS;
}

// Shared transient FX geometries/materials (zero runtime allocations in hot loop!)
const tracerGeo = new THREE.CylinderGeometry(0.0055, 0.011, 1.02, 5);
const tracerMatPlayer = new THREE.MeshBasicMaterial({
  color: new THREE.Color().setRGB(2.6, 2.05, 1.05),
  toneMapped: false,
});
const tracerMatEnemy = new THREE.MeshBasicMaterial({
  color: new THREE.Color().setRGB(3.1, 1.15, 0.28),
  toneMapped: false,
});
const casingGeo = new THREE.CylinderGeometry(0.0052, 0.0052, 0.024, 6);
const casingMat = mats.gunBrass || new THREE.MeshStandardMaterial({ color: 0xd4a948, roughness: 0.25, metalness: 0.9 });
const debrisGeo = new THREE.DodecahedronGeometry(0.16, 0);
const grenadeBodyGeo = new THREE.CylinderGeometry(0.036, 0.036, 0.11, 8);
const grenadeCapGeo = new THREE.CylinderGeometry(0.016, 0.018, 0.035, 6);
const fallbackSmokeGeo = new THREE.DodecahedronGeometry(0.35, 0);

const tracers = [];
const smokePuffs = [];
const debrisChunks = [];
const brassCasings = [];
const activeGrenades = [];
const burningWreckEmitters = [];

const MAX_TRACERS = 64;
const MAX_SMOKE = 96;
const MAX_DEBRIS = 96;
const MAX_CASINGS = 36;

function clearTransientFX() {
  for (const tr of tracers) scene.remove(tr.mesh);
  tracers.length = 0;

  for (const sp of smokePuffs) {
    scene.remove(sp.mesh);
    sp.mesh.material?.dispose?.();
  }
  smokePuffs.length = 0;

  for (const db of debrisChunks) scene.remove(db.mesh);
  debrisChunks.length = 0;

  for (const c of brassCasings) scene.remove(c.mesh);
  brassCasings.length = 0;

  for (const g of activeGrenades) scene.remove(g.mesh);
  activeGrenades.length = 0;

  burningWreckEmitters.length = 0;
  explosionFlashLight.intensity = 0;
  resetDecalPool();
}

function spawnTracer(origin, dir, isPlayer = false) {
  if (tracers.length >= MAX_TRACERS) {
    const old = tracers.shift();
    scene.remove(old.mesh);
  }
  const dirN = toVec3(dir).normalize();
  const mesh = new THREE.Mesh(tracerGeo, isPlayer ? tracerMatPlayer : tracerMatEnemy);
  mesh.position.copy(toVec3(origin));
  mesh.quaternion.setFromUnitVectors(_yAxis, dirN);
  scene.add(mesh);
  tracers.push({
    mesh,
    vel: dirN.multiplyScalar(isPlayer ? 92 : 58),
    life: 0.72,
    isPlayer,
  });
}

function spawnSmoke(pos, scale = 0.25, dark = false) {
  if (smokePuffs.length >= MAX_SMOKE) {
    const old = smokePuffs.shift();
    scene.remove(old.mesh);
    old.mesh.material?.dispose?.();
  }
  const p = toVec3(pos);
  let mesh;
  const maxOpacity = dark ? 0.56 : 0.44;
  if (mats.smokeTex) {
    const mat = new THREE.SpriteMaterial({
      map: mats.smokeTex,
      color: dark ? 0x352b23 : 0xd2cdc3,
      transparent: true,
      opacity: maxOpacity,
      depthWrite: false,
    });
    mesh = new THREE.Sprite(mat);
    mesh.scale.setScalar(scale * 2.6);
  } else {
    const mat = new THREE.MeshBasicMaterial({
      color: dark ? 0x2c241e : 0xc6c1b8,
      transparent: true,
      opacity: maxOpacity,
      depthWrite: false,
    });
    mesh = new THREE.Mesh(fallbackSmokeGeo, mat);
    mesh.scale.setScalar(scale);
  }
  mesh.position.copy(p);
  scene.add(mesh);
  smokePuffs.push({
    mesh,
    vel: new THREE.Vector3((Math.random() - 0.5) * 0.55, 0.45 + Math.random() * 0.55, (Math.random() - 0.5) * 0.55),
    life: 1.55 + Math.random() * 0.55,
    maxLife: 2.1,
    maxOpacity,
    growRate: dark ? 1.55 : 0.95,
  });
}

function spawnDebris(pos, count = 10, matTag = 'Clay_Mud', speedScale = 1.0) {
  const p = toVec3(pos);
  const mat = mats.byTag?.[matTag] || mats.clayWallMat || mats.mudFloorMat;
  for (let i = 0; i < count; i++) {
    if (debrisChunks.length >= MAX_DEBRIS) {
      const old = debrisChunks.shift();
      scene.remove(old.mesh);
    }
    const mesh = new THREE.Mesh(debrisGeo, mat);
    const s = (0.45 + Math.random() * 1.15) * (speedScale > 1.2 ? 1.35 : 0.85);
    mesh.scale.set(s, s * (0.6 + Math.random() * 0.7), s * (0.6 + Math.random() * 0.7));
    mesh.position.copy(p).add(new THREE.Vector3((Math.random() - 0.5) * 0.5, Math.random() * 0.4, (Math.random() - 0.5) * 0.5));
    scene.add(mesh);
    debrisChunks.push({
      mesh,
      vel: new THREE.Vector3(
        (Math.random() - 0.5) * 9.0 * speedScale,
        (4.5 + Math.random() * 7.5) * speedScale,
        (Math.random() - 0.5) * 9.0 * speedScale
      ),
      angVel: new THREE.Vector3((Math.random() - 0.5) * 9, (Math.random() - 0.5) * 9, (Math.random() - 0.5) * 9),
      life: 2.2 + Math.random() * 1.5,
      bounced: false,
    });
  }
}

function spawnBrassCasing(weaponId) {
  if (brassCasings.length >= MAX_CASINGS) {
    const old = brassCasings.shift();
    scene.remove(old.mesh);
  }
  const mesh = new THREE.Mesh(casingGeo, casingMat);
  const portLocal = new THREE.Vector3(0.045, 0.025, -0.18);
  const worldPos = portLocal.clone().applyMatrix4(weaponRig.matrixWorld);
  const rightWorld = new THREE.Vector3(1, 0, 0).applyQuaternion(weaponRig.getWorldQuaternion(_tmpQuat)).normalize();
  const upWorld = new THREE.Vector3(0, 1, 0).applyQuaternion(_tmpQuat).normalize();
  const backWorld = new THREE.Vector3(0, 0, 1).applyQuaternion(_tmpQuat).normalize();

  mesh.position.copy(worldPos);
  mesh.quaternion.copy(_tmpQuat);
  scene.add(mesh);

  const isRifle = weaponId === 'WPN_MosinM44';
  const ejectSpeed = isRifle ? 1.85 : 2.65;
  const vel = rightWorld.multiplyScalar(ejectSpeed + Math.random() * 0.7)
    .addScaledVector(upWorld, (isRifle ? 1.35 : 1.75) + Math.random() * 0.45)
    .addScaledVector(backWorld, 0.35 + Math.random() * 0.4);

  brassCasings.push({
    mesh,
    vel,
    angVel: new THREE.Vector3(14 + Math.random() * 16, 10 + Math.random() * 14, 18 + Math.random() * 18),
    life: 2.6,
    clinked: false,
  });
}

// ============================================================================
// PLAYER PHYSICS, FREE-AIM, 6-DOF SPRING RECOIL, FSM & SURVIVAL STATE
// ============================================================================
const player = {
  pos: new THREE.Vector3(11.2, 0.0, -28.6),
  velY: 0,
  yaw: -Math.PI / 2,
  pitch: 0.0,

  // Stances & Lean
  crouching: false,
  prone: false,
  sprinting: false,
  eyeHeight: 1.42,
  proneAlpha: 0.0,
  lean: 0.0,
  targetLean: 0.0,
  stepAccum: 0.0,

  // Free-Aim Deadzone (driven by weaponSpecs JSON)
  aimYawDeg: 0.0,
  aimPitchDeg: 0.0,
  adsAlpha: 0.0,
  isADS: false,
  obstructionAlpha: 0.0,

  // 2nd-Order 6-DOF Spring-Damper Recoil (substepped <= 8.33 ms)
  recoilX: 0, recoilXVel: 0,
  recoilY: 0, recoilYVel: 0,
  recoilZ: 0, recoilZVel: 0,
  recoilPitch: 0, recoilPitchVel: 0,
  recoilYaw: 0, recoilYawVel: 0,
  recoilRoll: 0, recoilRollVel: 0,
  camPunchPitch: 0, camPunchRoll: 0,

  // Deterministic Weapon FSM (Zero Soft-Lock!)
  weaponId: 'WPN_StenMkII',
  weaponState: 'Ready', // 'Ready'|'BoltCycling'|'Reloading'|'CheckingMag'|'Lunging'|'Bandaging'|'Throwing'
  stateTimer: 0.0,
  stateDuration: 0.0,
  stateTimeout: 0.0,
  ammo: {},
  maxAmmo: {},
  grenadesLeft: 4,
  fireCooldown: 0.0,
  boltTimer: 0.0,
  boltDuration: 1.0,
  boltCasingEjected: false,
  reloadAlpha: 0.0,
  magCheckAlpha: 0.0,
  lungeAlpha: 0.0,
  lungeHitDone: false,
  bandageAlpha: 0.0,
  bandageAudioPlayed: false,
  holdingR: false,
  holdRTimer: 0.0,
  holdingH: false,
  isFiringHeld: false,

  // Zero-HUD Realistic Survival (NO arcade health regen!)
  health: 100.0,
  bleeding: 0.0,
  woundDesat: 0.0,
  impactPulse: 0.0,
  isDead: false,
  deathTimer: 0.0,

  // Sluggish Auto-Exposure & Bodycam FX
  currentEV: -0.5,
  targetEV: -0.5,
  exposureGain: 1.0,
  flashWhiteout: 0.0,
  mudSplashBoost: 0.0,
  blastShake: 0.0,
  suppression: 0.0,
  velocityVignette: 0.0,
  bloomStrength: 0.54,
  mistDensity: 0.015,
  interiorFactor: 0.0,

  // Progression & Modes
  currentAct: 1,
  autoTour: false,
  tourTimer: 0.0,
  tourStepIdx: -1,
  bobPhase: 0.0,
  pointerLocked: false,
  fpsActive: false,
  pointerLockBlocked: false,
  isDraggingLook: false,
  dragArmed: false,
  dragDistanceSq: 0,
  lastMouseX: 0,
  lastMouseY: 0,
  checkpointPos: new THREE.Vector3(11.2, 0.0, -28.6),
  checkpointYaw: -Math.PI / 2,
};

const missionState = {
  hanoiStage: 1,        // 1: Hold barricade, 2: Breach wall, 3: Destroy M8 Armored Car, 4: Victory
  hillA1Act: 1,         // 1..4, 5: Victory
  tntDetonated: false,
  breachedIds: new Set(),
  breachedCount: 0,
  enemiesKilled: 0,
  victoryShown: false,
};

const keys = {};
let subtitleTimer = 0;
let hintTimer = 0;

// Reusable scratch objects (zero per-frame GC!)
const _tmpVecA = new THREE.Vector3();
const _tmpVecB = new THREE.Vector3();
const _tmpVecC = new THREE.Vector3();
const _tmpQuat = new THREE.Quaternion();
const _tmpEuler = new THREE.Euler(0, 0, 0, 'YXZ');
const _tmpRaycaster = new THREE.Raycaster();
const _tmpColorA = new THREE.Color();
const _tmpColorB = new THREE.Color();
const _targetMistColor = new THREE.Color(0x283642);
const _currentMistColor = new THREE.Color(0x283642);
const _pickedAnchorIdx = [];

// ============================================================================
// DOM ELEMENT HANDLES (LOCKED TO index.html CONTRACT #6)
// ============================================================================
const dom = {
  showcaseBar: $('showcase-bar'),
  actBar: $('act-bar'),
  theaterIndicator: $('theater-indicator'),
  objectivePill: $('objective-pill'),
  perfReadout: $('perf-readout'),
  btnPlayFps: $('btn-play-fps'),
  btnTriggerSpecial: $('btn-trigger-special'),
  btnSettings: $('btn-settings'),
  welcomeCard: $('welcome-card'),
  btnStartHanoi: $('btn-start-hanoi'),
  btnStartHillA1: $('btn-start-hilla1'),
  btnAutoTour: $('btn-auto-tour'),
  victoryModal: $('victory-modal'),
  victoryTitle: $('victory-title'),
  victoryBody: $('victory-body'),
  btnNextTheater: $('btn-next-theater'),
  btnReplayTheater: $('btn-replay-theater'),
  recOverlay: $('bodycam-rec-overlay'),
  recTimestamp: $('rec-timestamp'),
  bleedVignette: $('bleed-vignette'),
  bandageProgress: $('bandage-progress'),
  bandageBarFill: $('bandage-bar-fill'),
  subBox: $('subtitle-box'),
  subSpeaker: $('subtitle-speaker'),
  subVi: $('subtitle-vi'),
  subEn: $('subtitle-en'),
  diegeticHint: $('diegetic-hint'),
  settingsModal: $('settings-modal'),
  optOverlay: $('opt-overlay'),
  optFisheye: $('opt-fisheye'),
  valFisheye: $('val-fisheye'),
  optStability: $('opt-stability'),
  valStability: $('val-stability'),
  optFov: $('opt-fov'),
  valFov: $('val-fov'),
  optCa: $('opt-ca'),
  optTinnitusSafe: $('opt-tinnitus-safe'),
  optSubtitles: $('opt-subtitles'),
  btnCloseSettings: $('btn-close-settings'),
  btnResumePlay: $('btn-resume-play'),
};

// ============================================================================
// SUBTITLES, DIEGETIC HINTS & OBJECTIVE HUD
// ============================================================================
function formatCalloutSpeaker(entry) {
  const raw = String(entry?.speaker || entry?.faction || '').toUpperCase();
  if (raw.includes('DAN CONG') || raw.includes('CIV')) return 'DÂN CÔNG HỎA TUYẾN';
  if (raw.includes('TUNG') || raw.includes('ALLY-01')) return 'TỔ TRƯỞNG PHẠM ĐÌNH TÙNG';
  if (raw.includes('LOI') || raw.includes('ALLY-02')) return 'CHIẾN SĨ BÙI XUÂN LỢI';
  if (raw.includes('TIEN') || raw.includes('ALLY-03')) return 'CHIẾN SĨ ĐOÀN NGỌC TIẾN';
  if (raw.includes('BARRICADE') || raw.includes('HN46-ALLY')) return 'TỰ VỆ THỦ ĐÔ (HÀ NỘI 1946)';
  if (raw.includes('SAPPER') || raw.includes('HOA')) return 'CÔNG BINH BỘC PHÁ';
  if (raw.includes('CEFEO') || raw.includes('FR-') || raw.includes('FRENCH') || raw.includes('LEGION')) return 'QUÂN VIỄN CHINH PHÁP';
  if (raw.includes('SQUAD') || raw.includes('ALLY') || raw.includes('VIET')) return 'ĐỒNG ĐỘI XUNG KÍCH';
  return String(entry?.speaker || entry?.faction || 'CHIẾN TRƯỜNG').replace(/\s*\([^)]*\)/g, '').trim();
}

function showCallout(locId, duration = 4.0) {
  if (comfort.subtitles === 'off' || !dom.subBox) return;
  const entry = calloutMap[locId];
  if (!entry) return;
  if (dom.subSpeaker) dom.subSpeaker.textContent = formatCalloutSpeaker(entry);
  if (dom.subVi) dom.subVi.textContent = entry.vi || entry.orig || '';
  if (dom.subEn) {
    dom.subEn.textContent = comfort.subtitles === 'both' ? (entry.en || '') : '';
    dom.subEn.style.display = comfort.subtitles === 'both' ? 'block' : 'none';
  }
  dom.subBox.classList.remove('hidden');
  subtitleTimer = duration;
}

function showDiegeticHint(text, duration = 2.6) {
  if (!dom.diegeticHint) return;
  dom.diegeticHint.textContent = text;
  dom.diegeticHint.classList.remove('hidden');
  hintTimer = duration;
}

function updateObjectivePill() {
  if (!dom.objectivePill) return;
  if (currentTheaterId === 'hanoi_1946') {
    const labels = {
      1: 'Mục tiêu 1/3: Giữ chiến lũy phố cổ & áp chế lính Pháp',
      2: 'Mục tiêu 2/3: Đục tường thông nhà ([G] Thủ pháo hoặc [F] Phá tường gạch nứt)',
      3: 'Mục tiêu 3/3: Bọc sườn diệt xe thiết giáp M8 bằng Bom Ba Càng [Phím 4]',
      4: 'HOÀN THÀNH · Phố cổ Hà Nội 1946 giữ vững!',
    };
    dom.objectivePill.textContent = labels[missionState.hanoiStage] || labels[1];
  } else {
    if (missionState.hillA1Act >= 5) {
      dom.objectivePill.textContent = 'TOÀN THẮNG · Cờ đỏ tung bay trên đỉnh Đồi A1 (07/05/1954)!';
    } else {
      dom.objectivePill.textContent = HILL_A1_ACTS[missionState.hillA1Act]?.objective || HILL_A1_ACTS[1].objective;
    }
  }
}

function showVictoryModal(theaterId) {
  if (missionState.victoryShown) return;
  missionState.victoryShown = true;
  player.fpsActive = false;
  player.isFiringHeld = false;
  player.isADS = false;
  player.isDraggingLook = false;
  player.dragArmed = false;
  safeExitPointerLock();
  const stats = aiManager?.getStats?.() || { enemiesTotal: 0, enemiesAlive: 0, breachedCount: missionState.breachedCount };
  const neutralized = Math.max(missionState.enemiesKilled, (stats.enemiesTotal || 0) - (stats.enemiesAlive || 0));

  if (theaterId === 'hanoi_1946') {
    if (dom.victoryTitle) dom.victoryTitle.textContent = 'CHIẾN THẮNG MẶT TRẬN HÀ NỘI 19/12/1946!';
    if (dom.victoryBody) {
      dom.victoryBody.textContent =
        `Tổ Tự Vệ Thành đã giữ vững chiến lũy phố cổ, đục thông ${Math.max(1, missionState.breachedCount)} vách tường gạch 14 cm để bọc sườn, hạ gục ${neutralized} binh sĩ địch và đánh tan xe thiết giáp M8 Greyhound bằng Bom Ba Càng! Sẵn sàng hành quân lên Điện Biên Phủ 1954?`;
    }
    if (dom.btnNextTheater) dom.btnNextTheater.textContent = '▶ Chuyển Mặt Trận II: Đồi A1 (1954)';
  } else {
    if (dom.victoryTitle) dom.victoryTitle.textContent = 'TOÀN THẮNG ĐIỆN BIÊN PHỦ — ĐỈNH ĐỒI A1 (07/05/1954)!';
    if (dom.victoryBody) {
      dom.victoryBody.textContent =
        `Sau địa chấn 960 kg TNT và trận cận chiến nghẹt thở qua Hầm Ngầm tối đen, tổ xung kích đã bước ra bình minh 07/05/1954, loại khỏi vòng chiến ${neutralized} địch và cắm lá cờ đỏ sao vàng trên đỉnh Đồi A1 (Eliane 2)!`;
    }
    if (dom.btnNextTheater) dom.btnNextTheater.textContent = '▶ Quay Lại Mặt Trận I: Hà Nội 1946';
  }
  dom.victoryModal?.classList.remove('hidden');
}

// ============================================================================
// LIGHTING ZONE NORMALIZATION & ACOUSTICS
// ============================================================================
function normalizeLightingZones(worldZones, mapZones) {
  const source = (Array.isArray(worldZones) && worldZones.length > 0) ? worldZones : (mapZones || []);
  return source.map((lz) => {
    if (typeof lz.minX === 'number' && typeof lz.maxX === 'number') {
      return {
        id: lz.id || 'LZ',
        type: lz.type || 'exterior',
        targetEV: lz.targetEV ?? lz.target_ev100 ?? 0.0,
        speedUp: lz.speedUp ?? lz.transition_speed_up ?? 1.8,
        speedDown: lz.speedDown ?? lz.transition_speed_down ?? 0.9,
        minX: lz.minX,
        maxX: lz.maxX,
        minZ: lz.minZ,
        maxZ: lz.maxZ,
        minY: lz.minY ?? -50,
        maxY: lz.maxY ?? 50,
      };
    }
    const bMin = lz.bounds_min || [0, 0, -500];
    const bMax = lz.bounds_max || [0, 0, 500];
    return {
      id: lz.id || 'LZ',
      type: lz.type || 'exterior',
      targetEV: lz.target_ev100 ?? 0.0,
      speedUp: lz.transition_speed_up || 1.8,
      speedDown: lz.transition_speed_down || 0.9,
      minX: cmToM(bMin[0]),
      maxX: cmToM(bMax[0]),
      minZ: -cmToM(bMax[1]),
      maxZ: -cmToM(bMin[1]),
      minY: cmToM(bMin[2]),
      maxY: cmToM(bMax[2]),
    };
  });
}

function updateAcousticProfile(zoneType) {
  let desired = currentTheaterId === 'hanoi_1946' ? 'cqb_brick' : 'trench';
  if (currentTheaterId === 'hill_a1' && zoneType === 'dark_interior') {
    desired = 'bunker';
  }
  if (desired !== currentAcousticProfile) {
    currentAcousticProfile = desired;
    audio.setAcousticProfile?.(desired);
  }
}

// ============================================================================
// COLLISION, STEP-UP FLOOR GROUNDING & ANALYTICAL RAY-AABB BALLISTICS
// ============================================================================
function isWallColliderDisabled(idx, w) {
  if (!w) return true;
  if (w.disabled || w.breached) return true;
  if (worldInfo?.breachableWalls) {
    for (const bw of worldInfo.breachableWalls) {
      if (bw.breached && bw.colliderIndex === idx) return true;
    }
  }
  return false;
}

function sampleFloorY(x, z, currentY) {
  const boxes = worldInfo?.floorBoxes;
  if (!boxes || boxes.length === 0) return currentY;
  let bestY = null;
  for (let i = 0; i < boxes.length; i++) {
    const b = boxes[i];
    if (x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ) {
      if (b.topY <= currentY + 0.55) { // <= 55 cm step climb (stairs 35cm, terraces 40cm, firing steps 45cm)
        if (bestY === null || b.topY > bestY) bestY = b.topY;
      }
    }
  }
  return bestY !== null ? bestY : currentY;
}

function collidesWall(x, y, z, radius = 0.30) {
  const colliders = worldInfo?.wallColliders;
  const headClear = y + (player.prone ? 0.54 : player.crouching ? 1.18 : 1.70);
  const footStepClear = y + 0.44;
  if (colliders) {
    for (let i = 0; i < colliders.length; i++) {
      const w = colliders[i];
      if (isWallColliderDisabled(i, w)) continue;
      if (headClear > w.minY && footStepClear < w.maxY) {
        if (x + radius > w.minX && x - radius < w.maxX && z + radius > w.minZ && z - radius < w.maxZ) {
          return true;
        }
      }
    }
  }
  // Collide cleanly with M8 Greyhound Armored Car hull so player stops at lunge strike distance
  const car = worldInfo?.armoredCar;
  if (car) {
    const cp = toVec3(car.pos || car.group?.position);
    const dx = x - cp.x;
    const dz = z - cp.z;
    if (Math.abs(dx) < 2.45 + radius && Math.abs(dz) < 1.25 + radius && y < cp.y + 1.9) {
      return true;
    }
  }
  return false;
}

// Ultra-fast slab ray-vs-AABB intersection returning entry/exit t and hit normal
function rayIntersectAABB(origin, dir, minX, maxX, minY, maxY, minZ, maxZ, maxDist) {
  let tMin = 0.001;
  let tMax = maxDist;
  let hitAxis = -1;
  let hitSign = 1;

  // X slab
  if (Math.abs(dir.x) < 1e-7) {
    if (origin.x < minX || origin.x > maxX) return null;
  } else {
    const inv = 1.0 / dir.x;
    let t1 = (minX - origin.x) * inv;
    let t2 = (maxX - origin.x) * inv;
    let sign = -1;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; sign = 1; }
    if (t1 > tMin) { tMin = t1; hitAxis = 0; hitSign = sign; }
    if (t2 < tMax) tMax = t2;
    if (tMin > tMax) return null;
  }
  // Y slab
  if (Math.abs(dir.y) < 1e-7) {
    if (origin.y < minY || origin.y > maxY) return null;
  } else {
    const inv = 1.0 / dir.y;
    let t1 = (minY - origin.y) * inv;
    let t2 = (maxY - origin.y) * inv;
    let sign = -1;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; sign = 1; }
    if (t1 > tMin) { tMin = t1; hitAxis = 1; hitSign = sign; }
    if (t2 < tMax) tMax = t2;
    if (tMin > tMax) return null;
  }
  // Z slab
  if (Math.abs(dir.z) < 1e-7) {
    if (origin.z < minZ || origin.z > maxZ) return null;
  } else {
    const inv = 1.0 / dir.z;
    let t1 = (minZ - origin.z) * inv;
    let t2 = (maxZ - origin.z) * inv;
    let sign = -1;
    if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; sign = 1; }
    if (t1 > tMin) { tMin = t1; hitAxis = 2; hitSign = sign; }
    if (t2 < tMax) tMax = t2;
    if (tMin > tMax) return null;
  }

  if (hitAxis < 0 || tMin > maxDist) return null;
  const normal = new THREE.Vector3(
    hitAxis === 0 ? hitSign : 0,
    hitAxis === 1 ? hitSign : 0,
    hitAxis === 2 ? hitSign : 0
  );
  return { tNear: tMin, tFar: tMax, normal };
}

function mapMaterialTagToSurfaceKey(tag, role = '') {
  const r = String(role || '');
  if (r === 'wooden_shutter' || r === 'penetrable_wood_door' || r.includes('timber')) return 'Wood';
  if (r === 'breachable_brick_wall') return 'ColonialPlasterBrick_1946';
  if (r.includes('sandbag') || r.includes('mud') || r.includes('trench_wall_clay')) return 'WetMudSandbag';
  if (r.includes('brick') || r.includes('colonial_wall')) return 'ColonialBrick';
  if (!tag) return 'ColonialBrick';
  const t = String(tag);
  if (t.includes('Colonial_Plaster_Brick_1946')) return 'ColonialPlasterBrick_1946';
  if (t.includes('Wood') || t.includes('Barricade_Timber')) return 'Wood';
  if (t.includes('Sandbag') || t.includes('Clay_Mud')) return 'WetMudSandbag';
  if (t.includes('Concrete') || t.includes('Stone') || t.includes('Cobble')) return 'BunkerConcrete';
  if (t.includes('Iron') || t.includes('Metal')) return 'CorrugatedIron';
  if (t.includes('Armor') || t.includes('Tank')) return 'LightTankArmor_M24';
  if (t.includes('Brick')) return 'ColonialBrick';
  return 'ColonialBrick';
}

function traceSolidEnvironment(origin, dir, maxDist = 110) {
  let closest = null;
  const colliders = worldInfo?.wallColliders;
  if (colliders) {
    for (let i = 0; i < colliders.length; i++) {
      const w = colliders[i];
      if (isWallColliderDisabled(i, w)) continue;
      // Skip breachable walls here so aiManager.checkPlayerBulletHit can tag them cleanly OR handle penetration
      const isBreachWall = Boolean(worldInfo?.breachableWalls?.some((bw) => !bw.breached && bw.colliderIndex === i));
      const hit = rayIntersectAABB(origin, dir, w.minX, w.maxX, w.minY, w.maxY, w.minZ, w.maxZ, closest ? closest.tNear : maxDist);
      if (hit) {
        closest = {
          ...hit,
          colliderIndex: i,
          role: w.role || '',
          materialTag: w.materialTag || w.material_tag || (isBreachWall ? 'Colonial_Plaster_Brick_1946' : 'Brick_Masonry'),
          isBreachWall,
        };
      }
    }
  }
  // Check floor slabs for bullet ground decals
  const floors = worldInfo?.floorBoxes;
  if (floors) {
    for (let i = 0; i < floors.length; i++) {
      const f = floors[i];
      const hit = rayIntersectAABB(origin, dir, f.minX, f.maxX, f.topY - 0.6, f.topY, f.minZ, f.maxZ, closest ? closest.tNear : maxDist);
      if (hit) {
        closest = {
          ...hit,
          colliderIndex: -1,
          role: 'floor',
          materialTag: currentTheaterId === 'hanoi_1946' ? 'Cobble_Wet' : 'Clay_Mud',
          isBreachWall: false,
        };
      }
    }
  }
  return closest;
}

// ============================================================================
// WALL-BREACH SHATTERING, EXPLOSIONS, GRENADES & BOM BA CANG
// ============================================================================
function recordBreachedWall(breachId) {
  if (breachId) missionState.breachedIds.add(breachId);
  missionState.breachedCount = missionState.breachedIds.size;
  if (currentTheaterId === 'hanoi_1946' && missionState.hanoiStage < 3) {
    missionState.hanoiStage = 3;
    updateObjectivePill();
    player.checkpointPos.copy(player.pos);
    player.checkpointYaw = player.yaw;
    showCallout('LOC_VI_HN46_01', 3.6);
    scheduleTimer(() => showCallout('LOC_FR_HN46_03', 3.4), 1900);
    showDiegeticHint('Đục tường thông nhà thành công! Luồn qua lỗ gạch bọc sườn diệt xe M8 bằng Bom Ba Càng [Phím 4]!', 4.2);
  }
}

function shatterBreachableWall(bw) {
  if (!bw || bw.breached) return false;
  bw.breached = true;
  bw.hp = 0;

  if (bw.mesh) {
    bw.mesh.visible = false;
  }
  if (typeof bw.colliderIndex === 'number' && bw.colliderIndex >= 0 && worldInfo?.wallColliders?.[bw.colliderIndex]) {
    worldInfo.wallColliders[bw.colliderIndex].disabled = true;
    worldInfo.wallColliders[bw.colliderIndex].breached = true;
  }

  const wallPos = toVec3(bw.pos || bw.mesh?.position);
  audio.playWallBreach?.();
  spawnDebris(wallPos, 24, 'Colonial_Plaster_Brick_1946', 1.2);
  for (let i = 0; i < 10; i++) {
    spawnSmoke(
      wallPos.clone().add(new THREE.Vector3((Math.random() - 0.5) * 1.6, (Math.random() - 0.2) * 1.8, (Math.random() - 0.5) * 1.6)),
      0.55 + Math.random() * 0.45,
      false
    );
  }

  aiManager?.notifyWallBreached?.(bw.id, wallPos);
  recordBreachedWall(bw.id);
  return true;
}

function triggerExplosionFX(center, radius, isMassive = false) {
  const c = toVec3(center);
  const dist = camera.position.distanceTo(c);
  const prox = THREE.MathUtils.clamp(1.0 - dist / Math.max(radius * 2.4, 14), 0.15, 1.0);

  explosionFlashLight.position.copy(c).add(new THREE.Vector3(0, 1.2, 0));
  explosionFlashLight.intensity = isMassive ? 140 : 65;

  player.blastShake = Math.max(player.blastShake, (isMassive ? 1.0 : 0.65) * prox);
  player.flashWhiteout = Math.max(player.flashWhiteout, (isMassive ? 0.92 : 0.45) * prox);
  if (isMassive || dist < 8.5) {
    player.mudSplashBoost = Math.max(player.mudSplashBoost, (isMassive ? 1.0 : 0.6) * prox);
    player.suppression = Math.max(player.suppression, (isMassive ? 0.85 : 0.5) * prox);
  }

  const smokeCount = isMassive ? 18 : 10;
  for (let i = 0; i < smokeCount; i++) {
    const spread = isMassive ? 5.5 : 2.6;
    spawnSmoke(
      c.clone().add(new THREE.Vector3((Math.random() - 0.5) * spread, Math.random() * (isMassive ? 4.2 : 2.0), (Math.random() - 0.5) * spread)),
      isMassive ? 1.55 : 0.72,
      true
    );
  }
  spawnDebris(
    c,
    isMassive ? 34 : 16,
    currentTheaterId === 'hanoi_1946' ? 'Colonial_Plaster_Brick_1946' : 'Clay_Mud',
    isMassive ? 1.85 : 1.05
  );
}

function finalizeArmoredCarVictory(carPos) {
  const cp = toVec3(carPos || worldInfo?.armoredCar?.pos);
  if (!burningWreckEmitters.some((e) => e.pos.distanceTo(cp) < 3.0)) {
    burningWreckEmitters.push({ pos: cp.clone().add(new THREE.Vector3(0, 1.4, 0)), timer: 0 });
  }
  if (currentTheaterId === 'hanoi_1946' && missionState.hanoiStage < 4) {
    missionState.hanoiStage = 4;
    updateObjectivePill();
    showDiegeticHint('💥 XE THIẾT GIÁP M8 BỊ TIÊU DIỆT! CHIẾN THẮNG MẶT TRẬN HÀ NỘI 1946!', 4.5);
    scheduleTimer(() => showVictoryModal('hanoi_1946'), 2400);
  }
}

function detonateArmoredCar(blastCenter) {
  const car = worldInfo?.armoredCar;
  if (!car || car.destroyed) return;

  const carPos = toVec3(car.pos || car.group?.position || blastCenter);
  audio.playGunshot?.('WPN_BomBaCang', false);
  triggerExplosionFX(carPos, 11.0, true);

  // Let DualTheaterAIManager run full M8 hull charring, turret blast tilt, wreckFireLight & escort knockout!
  aiManager?.damageNearExplosion?.(carPos, 9.5, 1500, true);

  // Fallback visual destruction if AI manager didn't already mark destroyed
  if (!car.destroyed) {
    car.destroyed = true;
    car.hp = 0;
    audio.playDetonation?.(true);
    if (car.turret) {
      car.turret.rotation.z += 0.42;
      car.turret.rotation.x -= 0.18;
      car.turret.position.y += 0.22;
    }
  }

  // Brace survival impulse (push player slightly back without cheap unfair instant kill)
  const away = player.pos.clone().sub(carPos).setY(0);
  if (away.lengthSq() > 0.01) {
    away.normalize().multiplyScalar(2.4);
    const nx = player.pos.x + away.x;
    const nz = player.pos.z + away.z;
    if (!collidesWall(nx, player.pos.y, player.pos.z)) player.pos.x = nx;
    if (!collidesWall(player.pos.x, player.pos.y, nz)) player.pos.z = nz;
  }
  onPlayerDamaged(18, carPos, true);
  finalizeArmoredCarVictory(carPos);
}

function throwGrenade() {
  if (player.isDead || player.weaponState === 'Bandaging') return;
  if (player.grenadesLeft <= 0) {
    showDiegeticHint('Đã hết Thủ pháo OF-37! (Chuyển màn hoặc tới điểm kiểm soát để tiếp đạn)', 2.2);
    return;
  }
  player.grenadesLeft -= 1;
  player.weaponState = 'Throwing';
  player.stateTimer = 0;
  player.stateDuration = 0.34;
  player.stateTimeout = 0.75;

  audio.playMagCheck?.();
  showCallout('LOC_VI_TAC_03', 2.4);
  showDiegeticHint(`Ném Thủ pháo OF-37 (còn ${player.grenadesLeft} quả · kíp 1.8s)!`, 1.9);

  const gGroup = new THREE.Group();
  const body = new THREE.Mesh(grenadeBodyGeo, mats.gunSteel);
  const cap = new THREE.Mesh(grenadeCapGeo, mats.gunWalnut || mats.gunCopper);
  cap.position.y = 0.07;
  gGroup.add(body, cap);

  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion).normalize();
  const spawnPos = camera.position.clone().addScaledVector(forward, 0.48).add(new THREE.Vector3(0, -0.06, 0));
  gGroup.position.copy(spawnPos);
  scene.add(gGroup);

  const vel = forward.clone().multiplyScalar(15.8).add(new THREE.Vector3(0, 3.6, 0));
  const predictedLand = spawnPos.clone().addScaledVector(forward, 11.5);
  aiManager?.notifyGrenadeThrown?.(predictedLand);

  activeGrenades.push({
    mesh: gGroup,
    vel,
    fuse: 1.8, // Locked 1.8s fuse per contract!
    bounces: 0,
  });
}

function updateActiveGrenades(dt) {
  for (let i = activeGrenades.length - 1; i >= 0; i--) {
    const g = activeGrenades[i];
    g.fuse -= dt;
    g.vel.y -= 9.8 * dt;

    const prevX = g.mesh.position.x;
    const prevZ = g.mesh.position.z;
    const nextX = prevX + g.vel.x * dt;
    const nextY = g.mesh.position.y + g.vel.y * dt;
    const nextZ = prevZ + g.vel.z * dt;

    // Bounce off intact walls
    if (collidesWall(nextX, nextY - 0.45, prevZ, 0.08)) {
      g.vel.x *= -0.42;
      g.vel.z *= 0.78;
      if (g.bounces < 3) {
        audio.playShellClink?.();
        g.bounces++;
      }
    } else {
      g.mesh.position.x = nextX;
    }

    if (collidesWall(g.mesh.position.x, nextY - 0.45, nextZ, 0.08)) {
      g.vel.z *= -0.42;
      g.vel.x *= 0.78;
      if (g.bounces < 3) {
        audio.playShellClink?.();
        g.bounces++;
      }
    } else {
      g.mesh.position.z = nextZ;
    }

    // Floor bounce
    const floorY = sampleFloorY(g.mesh.position.x, g.mesh.position.z, g.mesh.position.y) + 0.06;
    if (nextY <= floorY) {
      g.mesh.position.y = floorY;
      if (Math.abs(g.vel.y) > 0.85) {
        g.vel.y = -g.vel.y * 0.38;
        g.vel.x *= 0.72;
        g.vel.z *= 0.72;
        if (g.bounces === 0) {
          audio.playShellClink?.();
          aiManager?.notifyGrenadeThrown?.(g.mesh.position.clone());
        }
        g.bounces++;
      } else {
        g.vel.y = 0;
        g.vel.x *= 0.88;
        g.vel.z *= 0.88;
      }
    } else {
      g.mesh.position.y = nextY;
    }

    g.mesh.rotation.x += dt * 7.5;
    g.mesh.rotation.z += dt * 5.2;

    if (g.fuse <= 0) {
      const blastPos = g.mesh.position.clone();
      scene.remove(g.mesh);
      activeGrenades.splice(i, 1);

      audio.playDetonation?.(false);
      triggerExplosionFX(blastPos, 6.5, false);
      aiManager?.damageNearExplosion?.(blastPos, 6.8, 220, false);

      // Shatter nearby intact Hanoi breachable walls (NH_Breach_* / SH_Breach_*)!
      if (worldInfo?.breachableWalls) {
        for (const bw of worldInfo.breachableWalls) {
          if (bw.breached) continue;
          const bwPos = toVec3(bw.pos || bw.mesh?.position);
          if (bwPos.distanceTo(blastPos) <= 5.5) {
            shatterBreachableWall(bw);
          }
        }
      }

      // Check close self-damage
      const pDist = player.pos.distanceTo(blastPos);
      if (pDist < 3.4) {
        onPlayerDamaged(Math.round((1.0 - pDist / 3.4) * 32), blastPos, false);
      }
    }
  }
}

function trigger960kgDetonation() {
  if (currentTheaterId !== 'hill_a1') return;
  showCallout('LOC_VI_P0_05', 3.0);
  showDiegeticHint('⚠ KÍCH NỔ 960 KG TNT ĐƯỜNG HẦM 49M — NẰM SẤP [Z] HOẶC CÚI XUỐNG [C]!', 3.2);

  scheduleTimer(() => {
    if (currentTheaterId !== 'hill_a1') return;
    audio.playDetonation?.(true);
    const epi = uePosToThree([8100, 4400, 780]);
    triggerExplosionFX(epi, 26.0, true);
    aiManager?.damageNearExplosion?.(epi, 22.0, 260, false);

    // Tall 45m red-clay & shattered timber eruption plume!
    for (let i = 0; i < 28; i++) {
      spawnDebris(
        epi.clone().add(new THREE.Vector3((Math.random() - 0.5) * 4, 1.0, (Math.random() - 0.5) * 4)),
        1,
        i % 3 === 0 ? 'Wood_Timber' : 'Clay_Mud',
        2.35
      );
    }

    missionState.tntDetonated = true;
    if (missionState.hillA1Act < 3) missionState.hillA1Act = 3;
    updateObjectivePill();
    scheduleTimer(() => showCallout('LOC_VI_B2_01', 4.0), 1700);
  }, 850);
}

function triggerHanoiSpecialAction(allowRemoteShowcase = false) {
  if (currentTheaterId !== 'hanoi_1946') return;

  // 1. Check if near M8 Greyhound Armored Car -> equip Bom Ba Cang & lunge!
  const car = worldInfo?.armoredCar;
  if (car && !car.destroyed) {
    const carPos = toVec3(car.pos || car.group?.position);
    if (player.pos.distanceTo(carPos) < 9.5) {
      selectWeapon('WPN_BomBaCang');
      triggerBomBaCangLunge();
      return;
    }
  }

  // 2. Find nearest intact breachable brick wall (NH_Breach_* / SH_Breach_*)
  const walls = worldInfo?.breachableWalls || [];
  let nearest = null;
  let nearestDist = Infinity;
  for (const bw of walls) {
    if (bw.breached) continue;
    const d = player.pos.distanceTo(toVec3(bw.pos || bw.mesh?.position));
    if (d < nearestDist) {
      nearestDist = d;
      nearest = bw;
    }
  }

  if (nearest && (nearestDist <= 10.5 || allowRemoteShowcase)) {
    const targetWall = nearest;
    const wPos = toVec3(targetWall.pos || targetWall.mesh?.position);
    showCallout('LOC_VI_HN46_11', 2.6);
    showDiegeticHint(`⚡ Đặt bộc phá đục tường [${targetWall.id}] — Lùi lại!`, 2.4);
    audio.playMagCheck?.();
    scheduleTimer(() => {
      if (currentTheaterId !== 'hanoi_1946' || targetWall.breached) return;
      audio.playDetonation?.(false);
      triggerExplosionFX(wPos, 6.2, false);
      aiManager?.damageNearExplosion?.(wPos, 6.0, 220, false);
      shatterBreachableWall(targetWall);
    }, 750);
  } else if (car && !car.destroyed) {
    selectWeapon('WPN_BomBaCang');
    showDiegeticHint('Đã trang bị Bom Ba Càng [Phím 4]! Bọc sườn áp sát xe thiết giáp M8 và Nhấp Trái lao công!', 3.6);
  } else if (nearest) {
    showDiegeticHint(`Tường gạch nứt gần nhất cách ${Math.round(nearestDist)}m — Tiến vào nhà phố cổ hoặc ném Thủ pháo [G]!`, 3.0);
  } else {
    showDiegeticHint('Toàn bộ vách tường thông nhà đã được phá mở!', 2.4);
  }
}

function handleSpecialAction(fromButton = false) {
  audio.ensureStarted();
  if (currentTheaterId === 'hill_a1') {
    if (fromButton && player.currentAct !== 3) {
      jumpToAct(3, false);
    }
    trigger960kgDetonation();
  } else {
    triggerHanoiSpecialAction(fromButton);
  }
}

// ============================================================================
// WEAPON FSM: SELECTION, FIRING, BOM BA CANG LUNGE, RELOAD, MAG-CHECK & BANDAGE
// ============================================================================
function getCurrentLoadout() {
  return THEATER_CONFIG[currentTheaterId]?.loadout || ['WPN_MosinM44', 'WPN_MAT49', 'WPN_PPSh41'];
}

function selectWeapon(weaponId) {
  const loadout = getCurrentLoadout();
  if (!loadout.includes(weaponId) || !weaponMeshes[weaponId]) return;
  if (player.weaponState === 'Bandaging') cancelBandage();

  player.weaponId = weaponId;
  player.weaponState = 'Ready';
  player.stateTimer = 0;
  player.stateDuration = 0;
  player.stateTimeout = 0;
  player.boltTimer = 0;
  player.reloadAlpha = 0;
  player.magCheckAlpha = 0;
  player.lungeAlpha = 0;

  for (const [id, mesh] of Object.entries(weaponMeshes)) {
    mesh.visible = id === weaponId;
  }
  audio.playMagCheck?.();
  showDiegeticHint(WEAPON_LABELS_VI[weaponId] || weaponId, 2.4);
}

function triggerBomBaCangLunge() {
  if (player.weaponState === 'Lunging' || player.isDead) return;
  player.weaponState = 'Lunging';
  player.stateTimer = 0;
  player.stateDuration = 0.65;
  player.stateTimeout = 1.1;
  player.lungeHitDone = false;
  player.prone = false;
  player.crouching = false;
  player.isADS = false;

  showCallout('LOC_VI_HN46_03', 2.8);
  showDiegeticHint('🔥 XUNG PHONG BOM BA CÀNG!', 1.5);
  player.recoilZVel -= 1.2;
  player.recoilPitchVel -= 28;
}

function applyWeaponRecoilImpulse(spec) {
  const k = spec?.SpringStiffness || 160;
  const rotK = spec?.RecoilProfile?.RotSpringStiffness || k;
  const kickBackM = (spec?.KickBackCm || 2.4) / 100.0;
  const rp = spec?.RecoilProfile || {};

  let stanceMult = 1.0;
  if (player.isADS) stanceMult *= (rp.ADSMultiplier ?? 0.78);
  if (player.prone) stanceMult *= (rp.ProneMultiplier ?? 0.65);
  else if (player.crouching) stanceMult *= (rp.CrouchMultiplier ?? 0.84);

  const omegaPos = Math.sqrt(k);
  const omegaRot = Math.sqrt(rotK);

  player.recoilZVel += kickBackM * omegaPos * 1.45 * stanceMult;
  player.recoilXVel += (Math.random() - 0.5) * kickBackM * omegaPos * 0.30 * stanceMult;
  player.recoilYVel += kickBackM * omegaPos * 0.18 * stanceMult;

  const pitchDeg = rp.PitchKickDeg ?? 2.0;
  const yawMin = rp.YawKickMinDeg ?? -0.9;
  const yawMax = rp.YawKickMaxDeg ?? 0.9;
  const rollMin = rp.RollSnapMinDeg ?? -1.0;
  const rollMax = rp.RollSnapMaxDeg ?? 1.0;

  player.recoilPitchVel += pitchDeg * omegaRot * 1.30 * stanceMult;
  player.recoilYawVel += THREE.MathUtils.lerp(yawMin, yawMax, Math.random()) * omegaRot * 1.20 * stanceMult;
  player.recoilRollVel += THREE.MathUtils.lerp(rollMin, rollMax, Math.random()) * omegaRot * 1.25 * stanceMult;

  const stab = comfort.cameraStability;
  player.camPunchPitch += THREE.MathUtils.degToRad((rp.CameraPunchPitchDeg ?? 0.8) * 0.45 * stanceMult * stab);
  player.camPunchRoll += THREE.MathUtils.degToRad((Math.random() > 0.5 ? 1 : -1) * (rp.CameraPunchRollDeg ?? 0.35) * 0.5 * stanceMult * stab);
}

function fireWeapon() {
  if (player.isDead) return;
  if (player.weaponState === 'CheckingMag') {
    player.weaponState = 'Ready';
    player.holdingR = false;
  }
  if (player.weaponState === 'Bandaging') cancelBandage();
  if (player.weaponState !== 'Ready' || player.fireCooldown > 0 || player.boltTimer > 0) return;

  // Special melee-explosive lunge for Bom Ba Cang!
  if (player.weaponId === 'WPN_BomBaCang') {
    triggerBomBaCangLunge();
    return;
  }

  const spec = weaponSpecs[player.weaponId] || {};
  const curAmmo = player.ammo[player.weaponId] ?? 0;
  if (curAmmo <= 0) {
    audio.playMagCheck?.();
    showDiegeticHint('Hết đạn! Bấm [R] để nạp lại', 1.8);
    player.fireCooldown = 0.28;
    return;
  }

  player.ammo[player.weaponId] = curAmmo - 1;
  const rpm = spec.RPM || 500;
  const minTime = spec.MinTimeBetweenShotsSec || (60.0 / Math.max(1, rpm));
  player.fireCooldown = minTime;

  // Mosin-Nagant M44 Bolt-Action cycle FSM
  const boltSec = spec.BoltCycleSec || 0;
  if (boltSec > 0) {
    player.weaponState = 'BoltCycling';
    player.boltDuration = boltSec;
    player.boltTimer = boltSec;
    player.boltCasingEjected = false;
    player.stateTimer = 0;
    player.stateDuration = boltSec;
    player.stateTimeout = boltSec + 0.45;
    scheduleTimer(() => {
      if (player.weaponId === 'WPN_MosinM44') audio.playBoltCycle?.();
    }, 260);
  } else {
    spawnBrassCasing(player.weaponId);
  }

  // 2nd-Order Spring-Damper 6-DOF Recoil Impulse from JSON
  applyWeaponRecoilImpulse(spec);

  // 5-Layer Gunshot Audio
  const isIndoor = currentAcousticProfile === 'bunker' || player.currentEV <= -1.5;
  audio.playGunshot?.(player.weaponId, isIndoor);

  // Muzzle Flash & Cordite Smoke
  const flashIntensity = spec.Ballistics?.MuzzleFlashIntensity ?? 0.7;
  muzzleFlashLight.intensity = 16 + flashIntensity * 16;
  muzzleFlashMat.opacity = 0.92;
  muzzleFlashMesh.rotation.z = Math.random() * Math.PI;

  // STRICT 3D Muzzle Origin & Barrel Forward Vector (NEVER camera center!)
  weaponRig.updateMatrixWorld(true);
  const muzzleWorld = new THREE.Vector3();
  muzzleFlashMesh.getWorldPosition(muzzleWorld);
  const aimDir = new THREE.Vector3(0, 0, -1).applyQuaternion(weaponRig.getWorldQuaternion(_tmpQuat)).normalize();

  spawnTracer(muzzleWorld, aimDir, true);
  spawnSmoke(muzzleWorld, 0.14 + (spec.Ballistics?.SmokePerShot ?? 0.06), false);

  // Notify Tactical AI for suppression & hearing stimulus
  const supRad = (spec.Suppression?.WhizRadiusAICm || 200) / 100.0;
  aiManager?.notifyPlayerFired?.(muzzleWorld, aimDir, supRad);

  // Real Physical Wall Penetration & Hit Resolution
  const baseDamage = spec.DamageZones?.Torso ?? 50;
  const caliber = spec.Caliber || '9x19mm';
  let effectiveDamage = baseDamage;
  let maxRayDist = 115.0;

  const wallHit = traceSolidEnvironment(muzzleWorld, aimDir, maxRayDist);
  let wallStoppedBullet = false;

  if (wallHit && !wallHit.isBreachWall) {
    const hitPoint = muzzleWorld.clone().addScaledVector(aimDir, wallHit.tNear);
    const thicknessCm = Math.max(2.0, (wallHit.tFar - wallHit.tNear) * 100.0);
    const surfKey = mapMaterialTagToSurfaceKey(wallHit.materialTag, wallHit.role);
    const surfSpec = penetrationMatrix?.surfaces?.[surfKey];
    const maxPenCm = surfSpec?.MaxPenetrationCm?.[caliber] ?? 0.0;

    if (maxPenCm >= thicknessCm && thicknessCm > 0) {
      // Penetrated thin wood shutter / pillbox door / thin partition!
      const lossPct = Math.max(
        surfSpec?.MinPerPassEnergyLossPercent ?? 15,
        ((surfSpec?.EnergyLossPercentPer10Cm ?? 30) * thicknessCm) / 10.0
      );
      effectiveDamage = Math.max(10, baseDamage * (1.0 - lossPct / 100.0));
      spawnBulletDecal(hitPoint, wallHit.normal, 0.9);
      const exitPoint = muzzleWorld.clone().addScaledVector(aimDir, wallHit.tFar + 0.04);
      spawnSmoke(exitPoint, 0.22, false);
    } else {
      // Blocked by thick sandbag / masonry / concrete
      wallStoppedBullet = true;
      maxRayDist = wallHit.tNear + 0.04;
    }
  }

  _tmpRaycaster.set(muzzleWorld, aimDir);
  _tmpRaycaster.near = 0.15;
  _tmpRaycaster.far = maxRayDist;

  const hitResult = aiManager?.checkPlayerBulletHit?.(_tmpRaycaster, effectiveDamage, player.weaponId) || { hitType: 'none' };

  if (hitResult.hitType === 'enemy') {
    audio.playHitConfirm?.(Boolean(hitResult.killed));
    if (hitResult.point) spawnSmoke(hitResult.point, 0.20, true);
  } else if (hitResult.hitType === 'armor') {
    if (hitResult.point) {
      spawnBulletDecal(hitResult.point, aimDir.clone().negate(), 1.15);
      spawnSmoke(hitResult.point, 0.16, false);
      spawnDebris(hitResult.point, 3, 'CorrugatedIron', 0.45);
    }
    audio.playShellClink?.();
    showDiegeticHint('Đạn bộ binh dội khỏi giáp thép M8! Bọc sườn dùng Bom Ba Càng [Phím 4]!', 2.6);
  } else if (hitResult.hitType === 'breach') {
    if (hitResult.point) {
      spawnBulletDecal(hitResult.point, aimDir.clone().negate(), 1.15);
      spawnSmoke(hitResult.point, 0.26, false);
      spawnDebris(hitResult.point, 4, 'Colonial_Plaster_Brick_1946', 0.4);
    }
    showDiegeticHint('Tường gạch nứt 14 cm — Ném Thủ pháo [G] hoặc bấm [F] để đục tường thông nhà!', 2.6);
  } else if (wallStoppedBullet && wallHit) {
    const hitPoint = muzzleWorld.clone().addScaledVector(aimDir, wallHit.tNear);
    spawnBulletDecal(hitPoint, wallHit.normal, 1.0);
    spawnSmoke(hitPoint, 0.18, wallHit.materialTag === 'Clay_Mud' || wallHit.materialTag === 'Sandbag_Wet');
    if (wallHit.materialTag === 'CorrugatedIron') {
      audio.playShellClink?.();
    }
  }
}

function startReload() {
  if (player.isDead || player.weaponId === 'WPN_BomBaCang') return;
  if (player.weaponState === 'Reloading' || player.weaponState === 'Bandaging') return;
  const maxMag = player.maxAmmo[player.weaponId] || 5;
  if ((player.ammo[player.weaponId] ?? 0) >= maxMag) {
    showDiegeticHint('Băng đạn đã đầy!', 1.5);
    return;
  }

  const spec = weaponSpecs[player.weaponId] || {};
  const isEmpty = (player.ammo[player.weaponId] ?? 0) <= 0;
  const dur = Math.min(3.2, isEmpty ? (spec.ReloadEmptySec || spec.ReloadSec || 2.4) : (spec.ReloadTacticalSec || spec.ReloadSec || 1.9));

  player.weaponState = 'Reloading';
  player.stateTimer = 0;
  player.stateDuration = dur;
  player.stateTimeout = dur + 0.5;
  player.isADS = false;
  audio.playReload?.();
  showCallout('LOC_VI_TAC_04', 2.4);
  showDiegeticHint(`Đang nạp đạn (${dur.toFixed(1)}s)...`, dur);
}

function startBandage() {
  if (player.isDead) return;
  if (player.health >= 100 && player.bleeding <= 0.01) {
    showDiegeticHint('Không có vết thương hở.', 1.4);
    return;
  }
  if (player.weaponState === 'Bandaging') return;

  player.weaponState = 'Bandaging';
  player.stateTimer = 0;
  player.stateDuration = 1.6; // Exact 1.6s hold-H tourniquet bandage!
  player.stateTimeout = 2.4;
  player.isADS = false;
  player.sprinting = false;
  player.bandageAudioPlayed = false;

  dom.bandageProgress?.classList.remove('hidden');
  if (dom.bandageBarFill) dom.bandageBarFill.style.width = '0%';
}

function cancelBandage() {
  if (player.weaponState === 'Bandaging') {
    player.weaponState = 'Ready';
    player.stateTimer = 0;
  }
  dom.bandageProgress?.classList.add('hidden');
  if (dom.bandageBarFill) dom.bandageBarFill.style.width = '0%';
}

// ============================================================================
// ZERO-HUD REALISTIC SURVIVAL, DAMAGE, BLEEDING & TACTICAL RESPAWN
// ============================================================================
function onPlayerDamaged(dmg, sourcePos = null, suppressCallout = false) {
  if (player.isDead || player.autoTour) return;
  const amount = Math.max(4, Number(dmg) || 12);
  player.health = Math.max(0, player.health - amount);
  player.impactPulse = Math.min(1.0, player.impactPulse + 0.82);
  player.blastShake = Math.max(player.blastShake, 0.34);
  player.suppression = Math.min(1.0, player.suppression + 0.35);
  player.bleeding = Math.min(1.0, player.bleeding + (amount >= 14 ? 0.65 : 0.38));

  // Brief flinch punch
  player.camPunchPitch -= THREE.MathUtils.degToRad(2.2 * comfort.cameraStability);
  player.camPunchRoll += THREE.MathUtils.degToRad((Math.random() > 0.5 ? 1 : -1) * 3.5 * comfort.cameraStability);

  if (player.health <= 0) {
    player.isDead = true;
    player.deathTimer = 2.2;
    player.isADS = false;
    player.isFiringHeld = false;
    cancelBandage();
    showDiegeticHint('Bị thương nặng — Đang hồi vị trí điểm kiểm soát chiến thuật...', 2.2);
  } else if (!suppressCallout) {
    showCallout('LOC_VI_TAC_15', 2.8);
    showDiegeticHint('⚠ Trúng đạn — Đang chảy máu! Giữ [H] 1.6 giây để quấn băng cầm máu', 3.4);
  }
}

function respawnAtCheckpoint() {
  player.isDead = false;
  player.deathTimer = 0;
  player.health = 100.0;
  player.bleeding = 0.0;
  player.woundDesat = 0.0;
  player.impactPulse = 0.0;
  player.suppression = 0.0;
  player.prone = false;
  player.crouching = false;
  player.weaponState = 'Ready';
  player.pos.copy(player.checkpointPos);
  player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
  player.yaw = player.checkpointYaw;
  player.pitch = 0;
  player.grenadesLeft = Math.max(player.grenadesLeft, 3);
  for (const wId of getCurrentLoadout()) {
    player.ammo[wId] = player.maxAmmo[wId] || 30;
  }
  showDiegeticHint('Đã trở lại vị trí chiến đấu — Sẵn sàng tiếp tục!', 2.2);
}

// ============================================================================
// ACT TELEPORT, ATMOSPHERE, SKY DOME & HILL A1 LIGHTING SHIFT
// ============================================================================
function applyTheaterAtmosphere(theaterId, actNum = 1) {
  const isDawn = theaterId === 'hill_a1' && Number(actNum) === 4;

  // Switch Sky Dome material cleanly between Dawn & Stormy Night (when present)
  if (worldInfo?.skyDomeMesh) {
    const desiredSkyMat = isDawn
      ? (mats.skyDomeDawnMat || mats.skyDomeNightMat)
      : (mats.skyDomeNightMat || mats.skyDomeDawnMat);
    if (desiredSkyMat && worldInfo.skyDomeMesh.material !== desiredSkyMat) {
      worldInfo.skyDomeMesh.material = desiredSkyMat;
    }
  }

  // Switch PMREM IBL environment cleanly between Dawn & Night
  const desiredEnv = isDawn
    ? (mats.envDawn || mats.envNight || null)
    : (mats.envNight || mats.envDawn || null);
  if (scene.environment !== desiredEnv) {
    scene.environment = desiredEnv;
  }

  // Atmospheric pale-blue misty dawn / stormy night fog & backdrop (NEVER black void!)
  const fogHex = isDawn ? 0xb8cbd6 : (theaterId === 'hill_a1' ? 0x1b2430 : 0x1e222a);
  const fogDensity = isDawn ? 0.013 : (theaterId === 'hill_a1' ? 0.018 : 0.016);
  scene.background.setHex(fogHex);
  scene.fog.color.setHex(fogHex);
  scene.fog.density = fogDensity;
}

function applyHillA1DawnLighting(dawnBlend) {
  const blend = THREE.MathUtils.clamp(dawnBlend, 0, 1);
  const isDawn = blend >= 0.5;

  if (worldInfo?.skyDomeMesh) {
    const desiredSkyMat = isDawn
      ? (mats.skyDomeDawnMat || mats.skyDomeNightMat)
      : (mats.skyDomeNightMat || mats.skyDomeDawnMat);
    if (desiredSkyMat && worldInfo.skyDomeMesh.material !== desiredSkyMat) {
      worldInfo.skyDomeMesh.material = desiredSkyMat;
    }
  }

  const desiredEnv = isDawn
    ? (mats.envDawn || mats.envNight || null)
    : (mats.envNight || mats.envDawn || null);
  if (scene.environment !== desiredEnv) {
    scene.environment = desiredEnv;
  }

  const nightBg = _tmpColorA.setHex(0x1b2430);
  const dawnBg = _tmpColorB.setHex(0xb8cbd6);
  scene.background.copy(nightBg).lerp(dawnBg, blend);
  scene.fog.color.copy(nightBg).lerp(dawnBg, blend);
  scene.fog.density = THREE.MathUtils.lerp(0.018, 0.013, blend);

  const lights = worldInfo?.lights;
  if (!lights) return;

  if (lights.mainDirLight) {
    _tmpColorA.setHex(0x9fc2de);
    _tmpColorB.setHex(0xf0f6fc);
    lights.mainDirLight.color.copy(_tmpColorA).lerp(_tmpColorB, blend);
    lights.mainDirLight.intensity = THREE.MathUtils.lerp(1.16, 2.4, blend);
  }
  if (lights.hemiLight) {
    _tmpColorA.setHex(0x86acc9);
    _tmpColorB.setHex(0xd0e2ee);
    lights.hemiLight.color.copy(_tmpColorA).lerp(_tmpColorB, blend);
    _tmpColorA.setHex(0x4a3424);
    _tmpColorB.setHex(0x584a3c);
    lights.hemiLight.groundColor.copy(_tmpColorA).lerp(_tmpColorB, blend);
    const outdoorHemi = THREE.MathUtils.lerp(1.12, 1.35, blend);
    lights.hemiLight.intensity = THREE.MathUtils.lerp(outdoorHemi, 0.28, player.interiorFactor * blend);
  }
  if (lights.flareLight) {
    lights.flareLight.intensity = THREE.MathUtils.lerp(48, 2, blend);
  }
  if (lights.dawnExitFlood && currentTheaterId === 'hill_a1') {
    lights.dawnExitFlood.position.set(119.0, 15.0, -43.0);
    lights.dawnExitFlood.distance = 26;
    lights.dawnExitFlood.intensity = THREE.MathUtils.lerp(0, 38, blend);
  }
}

function optimizeWorldShadows(info, theaterId) {
  if (!info?.worldGroup) return;
  if (info.skyDomeMesh) {
    info.skyDomeMesh.castShadow = false;
    info.skyDomeMesh.receiveShadow = false;
    info.skyDomeMesh.frustumCulled = false;
  }
  if (info.rainLines) {
    info.rainLines.castShadow = false;
    info.rainLines.receiveShadow = false;
  }

  const centerX = theaterId === 'hanoi_1946' ? 38 : 66;
  const centerZ = theaterId === 'hanoi_1946' ? -29 : -43;
  const maxShadowDist = theaterId === 'hanoi_1946' ? 62 : 95;

  info.worldGroup.updateMatrixWorld(true);
  info.worldGroup.traverse((obj) => {
    if (!obj.isMesh || !obj.castShadow) return;
    if (obj === info.skyDomeMesh || obj === info.victoryFlagMesh) {
      obj.castShadow = false;
      return;
    }
    if (!obj.geometry) return;
    if (!obj.geometry.boundingSphere) {
      obj.geometry.computeBoundingSphere();
    }
    const baseRadius = obj.geometry.boundingSphere?.radius ?? 1.0;
    if (obj.isInstancedMesh) {
      // Skip shadow casting on thin distant/small decorative scatter (e.g. wire stakes) for 60 FPS
      if (baseRadius < 0.62 && obj.count <= 24) {
        obj.castShadow = false;
      }
      return;
    }
    obj.getWorldScale(_tmpVecB);
    const maxScale = Math.max(Math.abs(_tmpVecB.x), Math.abs(_tmpVecB.y), Math.abs(_tmpVecB.z), 1e-4);
    const worldRadius = baseRadius * maxScale;
    obj.getWorldPosition(_tmpVecA);
    const distFromCenter = Math.hypot(_tmpVecA.x - centerX, _tmpVecA.z - centerZ);
    if (worldRadius < 0.35 || distFromCenter > maxShadowDist) {
      obj.castShadow = false;
    }
  });
}

function jumpToAct(actNum, triggerDemoEffect = false) {
  const idx = Math.max(1, Math.min(4, Number(actNum) || 1));

  // If in Hanoi 1946, jump between the 4 verified Hanoi lookdev/combat sectors!
  if (currentTheaterId === 'hanoi_1946') {
    const v = THEATER_CONFIG.hanoi_1946.vantages[idx];
    if (!v) return;
    player.currentAct = idx;
    player.pos.copy(uePosToThree(v.uePos));
    player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
    const target = uePosToThree(v.lookTarget);
    const dir = target.clone().sub(player.pos);
    player.yaw = Math.atan2(-dir.x, -dir.z);
    player.pitch = Math.atan2(dir.y - 1.42, Math.hypot(dir.x, dir.z));
    player.aimYawDeg = 0;
    player.aimPitchDeg = 0;
    player.checkpointPos.copy(player.pos);
    player.checkpointYaw = player.yaw;
    player.interiorFactor = idx === 2 ? 0.85 : 0.0;
    player.bloomStrength = 0.54;
    player.mistDensity = 0.016;
    _currentMistColor.setHex(0x232b36);
    applyTheaterAtmosphere('hanoi_1946', idx);
    selectWeapon(v.weapon);
    if (v.callout) showCallout(v.callout, 4.0);
    if (triggerDemoEffect && idx === 2) triggerHanoiSpecialAction(true);
    return;
  }

  const act = HILL_A1_ACTS[idx];
  if (!act) return;
  player.currentAct = idx;
  missionState.hillA1Act = Math.max(missionState.hillA1Act, idx);
  player.pos.copy(uePosToThree(act.uePos));
  player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
  const target = uePosToThree(act.lookTarget);
  const dir = target.clone().sub(player.pos);
  player.yaw = Math.atan2(-dir.x, -dir.z);
  player.pitch = Math.atan2(dir.y - 1.42, Math.hypot(dir.x, dir.z));
  player.aimYawDeg = 0;
  player.aimPitchDeg = 0;
  player.checkpointPos.copy(player.pos);
  player.checkpointYaw = player.yaw;

  selectWeapon(act.weapon);
  player.interiorFactor = idx === 4 ? 1.0 : 0.0;
  player.bloomStrength = idx === 4 ? 0.72 : 0.54;
  player.mistDensity = idx === 4 ? 0.014 : 0.018;
  _currentMistColor.setHex(idx === 4 ? 0xb8cbd6 : 0x243342);
  applyTheaterAtmosphere('hill_a1', idx);
  applyHillA1DawnLighting(idx === 4 ? 1.0 : 0.0);

  if (idx === 4) {
    player.currentEV = -1.9;
    player.flashWhiteout = 0.0;
  } else {
    player.currentEV = -1.2;
    player.flashWhiteout = 0.0;
  }

  if (dom.theaterIndicator) dom.theaterIndicator.textContent = act.label;
  if (dom.recTimestamp) dom.recTimestamp.textContent = act.timestamp;
  document.querySelectorAll('.act-btn').forEach((b) => {
    b.classList.toggle('active', Number(b.dataset.act) === idx);
  });
  updateObjectivePill();
  showCallout(act.callout, 4.2);

  if (idx === 3 && triggerDemoEffect) {
    trigger960kgDetonation();
  }
}

// ============================================================================
// SEAMLESS DUAL-THEATER LOADER & MEMORY-SAFE DISPOSAL
// ============================================================================
function disposeWorldGroup(group) {
  if (!group) return;
  scene.remove(group);
  group.traverse((obj) => {
    // Dispose per-world geometries cleanly while preserving shared PBR materials & textures in `mats`
    if (obj.geometry && typeof obj.geometry.dispose === 'function') {
      obj.geometry.dispose();
    }
  });
}

async function loadTheater(theaterId) {
  const cfg = THEATER_CONFIG[theaterId];
  if (!cfg || isTheaterLoading) return;
  isTheaterLoading = true;

  try {
    clearPendingTimers();
    clearTransientFX();

    if (aiManager) {
      aiManager.dispose();
    }
    if (worldInfo?.worldGroup) {
      disposeWorldGroup(worldInfo.worldGroup);
    }

    currentTheaterId = theaterId;
    const mapData = theatersData[theaterId];

    // Reset player & mission progression cleanly
    player.health = 100.0;
    player.bleeding = 0.0;
    player.woundDesat = 0.0;
    player.impactPulse = 0.0;
    player.isDead = false;
    player.deathTimer = 0.0;
    player.prone = false;
    player.crouching = false;
    player.sprinting = false;
    player.isADS = false;
    player.adsAlpha = 0.0;
    player.isFiringHeld = false;
    player.isDraggingLook = false;
    player.dragArmed = false;
    player.dragDistanceSq = 0;
    player.eyeHeight = 1.42;
    player.proneAlpha = 0.0;
    player.lean = 0.0;
    player.targetLean = 0.0;
    player.obstructionAlpha = 0.0;
    player.weaponState = 'Ready';
    player.stateTimer = 0;
    player.fireCooldown = 0;
    player.boltTimer = 0;
    player.flashWhiteout = 0;
    player.mudSplashBoost = 0;
    player.blastShake = 0;
    player.suppression = 0;
    player.bloomStrength = 0.54;
    player.interiorFactor = 0.0;
    player.mistDensity = theaterId === 'hill_a1' ? 0.018 : 0.016;
    _currentMistColor.setHex(theaterId === 'hill_a1' ? 0x243342 : 0x232b36);
    scene.environmentIntensity = 1.0;
    weaponFillLight.intensity = 0.24;
    player.grenadesLeft = 4;
    player.recoilX = player.recoilY = player.recoilZ = 0;
    player.recoilXVel = player.recoilYVel = player.recoilZVel = 0;
    player.recoilPitch = player.recoilYaw = player.recoilRoll = 0;
    player.recoilPitchVel = player.recoilYawVel = player.recoilRollVel = 0;
    player.camPunchPitch = player.camPunchRoll = 0;

    missionState.hanoiStage = 1;
    missionState.hillA1Act = 1;
    missionState.tntDetonated = false;
    missionState.breachedIds.clear();
    missionState.breachedCount = 0;
    missionState.enemiesKilled = 0;
    missionState.victoryShown = false;
    dom.victoryModal?.classList.add('hidden');
    dom.bandageProgress?.classList.add('hidden');

    // Initialize magazine capacities straight from weapons-full-campaign-1946-1954.json
    for (const wId of cfg.loadout) {
      const cap = weaponSpecs[wId]?.MagCapacity || 30;
      player.maxAmmo[wId] = cap;
      player.ammo[wId] = cap;
    }

    // Build complete 3D theater geometry inside disposable worldGroup
    worldInfo = buildTheaterWorld(scene, mats, theaterId, mapData);
    optimizeWorldShadows(worldInfo, theaterId);
    normalizedZones = normalizeLightingZones(worldInfo?.lightingZones, mapData?.lighting_zones);

    // Sky dome, PMREM IBL environment, atmospheric fog & acoustic profile
    applyTheaterAtmosphere(theaterId, 1);
    currentAcousticProfile = cfg.acousticProfile;
    audio.setAcousticProfile?.(cfg.acousticProfile);

    // Initialize AI Squads & Enemies for this theater
    if (!aiManager) {
      aiManager = new DualTheaterAIManager(scene, mats, audio, {
        spawnTracer,
        spawnSmoke,
        spawnDebris,
        onPlayerDamaged: (dmg, src) => onPlayerDamaged(dmg, src),
        onCallout: (locId, dur) => showCallout(locId, dur || 3.8),
        onObjectiveEvent: (evt, payload) => handleAIObjectiveEvent(evt, payload),
        onEnemyKilled: () => {
          missionState.enemiesKilled += 1;
          if (currentTheaterId === 'hanoi_1946' && missionState.hanoiStage === 1) {
            missionState.hanoiStage = 2;
            updateObjectivePill();
            showDiegeticHint('Đã áp chế địch ngoài phố! Vào nhà phố cổ dùng [G] hoặc [F] đục tường thông nhà!', 3.6);
          }
        },
      });
    }
    aiManager.initTheater(theaterId, worldInfo, mapData);

    // Update UI chrome for selected theater
    document.querySelectorAll('.theater-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.theater === theaterId);
    });
    if (dom.actBar) dom.actBar.classList.toggle('hidden', theaterId !== 'hill_a1');
    if (dom.btnTriggerSpecial) dom.btnTriggerSpecial.textContent = cfg.specialBtnLabel;
    if (dom.theaterIndicator) dom.theaterIndicator.textContent = cfg.title;
    if (dom.recTimestamp) dom.recTimestamp.textContent = cfg.timestamp;
    const recPill = document.querySelector('.rec-pill');
    if (recPill) {
      recPill.innerHTML = `<span class="rec-dot"></span>${cfg.camTag}`;
    }

    // Place player at theater opening spawn
    if (theaterId === 'hill_a1') {
      jumpToAct(1, false);
    } else {
      player.currentAct = 1;
      player.pos.copy(uePosToThree(cfg.spawnUE));
      player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
      const target = uePosToThree(cfg.lookTargetUE);
      const dir = target.clone().sub(player.pos);
      player.yaw = Math.atan2(-dir.x, -dir.z);
      player.pitch = Math.atan2(dir.y - 1.42, Math.hypot(dir.x, dir.z));
      player.aimYawDeg = 0;
      player.aimPitchDeg = 0;
      player.currentEV = 1.2;
      player.checkpointPos.copy(player.pos);
      player.checkpointYaw = player.yaw;
      selectWeapon(cfg.defaultWeapon);
      updateObjectivePill();
      showCallout(cfg.openingCallout, 4.4);
    }
  } finally {
    isTheaterLoading = false;
  }
}

function handleAIObjectiveEvent(eventName, payload = null) {
  if (!eventName) return;
  if (eventName === 'armored_car_destroyed' && currentTheaterId === 'hanoi_1946') {
    finalizeArmoredCarVictory(payload?.pos || worldInfo?.armoredCar?.pos);
  } else if (eventName === 'wall_breached' && currentTheaterId === 'hanoi_1946') {
    recordBreachedWall(payload?.breachId || `breach_${missionState.breachedIds.size + 1}`);
  } else if (eventName === 'armor_ricochet') {
    if (payload?.hint) showDiegeticHint(payload.hint, 2.8);
  } else if (eventName === 'all_enemies_cleared') {
    if (currentTheaterId === 'hanoi_1946' && worldInfo?.armoredCar && !worldInfo.armoredCar.destroyed) {
      showDiegeticHint('Đã quét sạch bộ binh địch! Bọc sườn diệt xe thiết giáp M8 bằng Bom Ba Càng [Phím 4]!', 4.0);
    } else if (currentTheaterId === 'hill_a1' && !missionState.victoryShown) {
      showDiegeticHint('Quân địch trên sườn đồi đã tan rã! Tiến lên cắm cờ trên đỉnh Đồi A1 (07/05/1954)!', 4.0);
    }
  }
}

// ============================================================================
// PROGRESSIVE MISSION OBJECTIVES TRACKER
// ============================================================================
function updateMissionProgression() {
  if (missionState.victoryShown || player.autoTour) return;

  if (currentTheaterId === 'hanoi_1946') {
    // Stage 1 -> Stage 2: pushed into shophouse row or past west barricade
    if (missionState.hanoiStage === 1) {
      const enteredShophouse = player.pos.z < -37.2 || player.pos.z > -20.8;
      if (enteredShophouse || player.pos.x >= 21.0 || missionState.enemiesKilled >= 1) {
        missionState.hanoiStage = 2;
        updateObjectivePill();
        player.checkpointPos.copy(player.pos);
        player.checkpointYaw = player.yaw;
        showCallout('LOC_VI_HN46_08', 3.4);
        showDiegeticHint('Tìm vách tường gạch nứt 14 cm — Ném Thủ pháo [G] hoặc bấm [F] để đục tường thông nhà!', 3.8);
      }
    }
    // Check if armored car was destroyed externally
    if (worldInfo?.armoredCar?.destroyed && missionState.hanoiStage < 4) {
      missionState.hanoiStage = 4;
      updateObjectivePill();
      scheduleTimer(() => showVictoryModal('hanoi_1946'), 1800);
    }
  } else if (currentTheaterId === 'hill_a1') {
    // Act 1 -> Act 2: reach slope fork
    if (missionState.hillA1Act === 1 && player.pos.x >= 33.0) {
      missionState.hillA1Act = 2;
      player.currentAct = 2;
      player.checkpointPos.copy(player.pos);
      player.checkpointYaw = player.yaw;
      updateObjectivePill();
      document.querySelectorAll('.act-btn').forEach((b) => b.classList.toggle('active', Number(b.dataset.act) === 2));
      showCallout('LOC_VI_B1_02', 3.6);
    }
    // Act 2 -> Act 3: pass pillbox into blast hold trench
    if (missionState.hillA1Act === 2 && player.pos.x >= 60.0) {
      missionState.hillA1Act = 3;
      player.currentAct = 3;
      player.checkpointPos.copy(player.pos);
      player.checkpointYaw = player.yaw;
      updateObjectivePill();
      document.querySelectorAll('.act-btn').forEach((b) => b.classList.toggle('active', Number(b.dataset.act) === 3));
      showCallout('LOC_VI_P0_05', 3.8);
      showDiegeticHint('Đã tới hào xuất kích Hồi 3! Bấm [F] để kích nổ khối bộc phá 960 kg TNT!', 3.8);
    }
    // Act 3 -> Act 4: enter Ham Ngam underground bunker
    if (missionState.hillA1Act === 3 && player.pos.x >= 94.5) {
      missionState.hillA1Act = 4;
      player.currentAct = 4;
      player.checkpointPos.copy(player.pos);
      player.checkpointYaw = player.yaw;
      applyTheaterAtmosphere('hill_a1', 4);
      applyHillA1DawnLighting(1.0);
      updateObjectivePill();
      document.querySelectorAll('.act-btn').forEach((b) => b.classList.toggle('active', Number(b.dataset.act) === 4));
      showCallout('LOC_VI_B2_01', 3.8);
    }
    // Act 4 -> Victory: reach summit victory flag on Hill A1 Western Crest!
    if (missionState.hillA1Act === 4) {
      const flagPos = uePosToThree([13100, 4300, 1400]);
      if (player.pos.distanceTo(flagPos) < 5.5 || player.pos.x >= 128.5) {
        missionState.hillA1Act = 5;
        updateObjectivePill();
        showCallout('LOC_VI_B3_03', 4.5);
        scheduleTimer(() => showVictoryModal('hill_a1'), 2200);
      }
    }
  }
}

// ============================================================================
// UI, INPUT, SAFE POINTER-LOCK & EMBEDDED WEBVIEW FALLBACK WIRING
// ============================================================================
function safeRequestPointerLock() {
  if (!canvas || !canvas.isConnected) {
    player.pointerLockBlocked = true;
    return;
  }
  try {
    const p = canvas.requestPointerLock?.();
    if (p && typeof p.catch === 'function') {
      p.catch((err) => {
        if (!err || err.name === 'WrongDocumentError' || err.name === 'SecurityError') {
          player.pointerLockBlocked = true;
        }
      });
    }
  } catch (_e) {
    player.pointerLockBlocked = true;
  }
}

function safeExitPointerLock() {
  try {
    if (document.pointerLockElement === canvas) {
      const p = document.exitPointerLock?.();
      if (p && typeof p.catch === 'function') p.catch(() => {});
    }
  } catch (_e) {}
}

function isModalOpen() {
  const welcomeOpen = Boolean(dom.welcomeCard && !dom.welcomeCard.classList.contains('hidden'));
  const settingsOpen = Boolean(dom.settingsModal && !dom.settingsModal.classList.contains('hidden'));
  const victoryOpen = Boolean(dom.victoryModal && !dom.victoryModal.classList.contains('hidden'));
  return welcomeOpen || settingsOpen || victoryOpen;
}

function isPlayControlsActive() {
  if (player.isDead || player.autoTour) return false;
  if (player.pointerLocked) return true;
  return Boolean(player.fpsActive && !isModalOpen());
}

function applyFreeAimDelta(dX, dY) {
  if (player.isDead) return;
  const spec = weaponSpecs[player.weaponId];
  const sens = player.isADS ? 0.062 : 0.11;
  const dYaw = -dX * sens;
  const dPitch = -dY * sens;

  const maxYaw = player.isADS
    ? (spec?.DeadzoneAdsDeg?.Yaw ?? 2.2)
    : (spec?.DeadzoneHipDeg?.Yaw ?? 11.0);
  const maxPitch = player.isADS
    ? (spec?.DeadzoneAdsDeg?.Pitch ?? 1.8)
    : (spec?.DeadzoneHipDeg?.Pitch ?? 8.0);

  const nextY = player.aimYawDeg + dYaw;
  const nextP = player.aimPitchDeg + dPitch;

  const norm = Math.hypot(nextY / maxYaw, nextP / maxPitch);
  if (norm > 1.0) {
    const clampedY = nextY / norm;
    const clampedP = nextP / norm;
    const overY = nextY - clampedY;
    const overP = nextP - clampedP;
    player.yaw += THREE.MathUtils.degToRad(overY);
    player.pitch = THREE.MathUtils.clamp(player.pitch + THREE.MathUtils.degToRad(overP), -1.18, 1.18);
    player.aimYawDeg = clampedY;
    player.aimPitchDeg = clampedP;
  } else {
    player.aimYawDeg = nextY;
    player.aimPitchDeg = nextP;
  }
}

function enterFPSPlay() {
  audio.ensureStarted();
  player.autoTour = false;
  player.fpsActive = true;
  dom.welcomeCard?.classList.add('hidden');
  dom.settingsModal?.classList.add('hidden');
  dom.victoryModal?.classList.add('hidden');
  safeRequestPointerLock();
}

dom.btnStartHanoi?.addEventListener('click', async () => {
  audio.ensureStarted();
  if (currentTheaterId !== 'hanoi_1946') await loadTheater('hanoi_1946');
  enterFPSPlay();
});

dom.btnStartHillA1?.addEventListener('click', async () => {
  audio.ensureStarted();
  if (currentTheaterId !== 'hill_a1') await loadTheater('hill_a1');
  enterFPSPlay();
});

dom.btnPlayFps?.addEventListener('click', enterFPSPlay);
dom.btnResumePlay?.addEventListener('click', enterFPSPlay);

dom.btnAutoTour?.addEventListener('click', async () => {
  audio.ensureStarted();
  dom.welcomeCard?.classList.add('hidden');
  dom.settingsModal?.classList.add('hidden');
  dom.victoryModal?.classList.add('hidden');
  player.autoTour = true;
  player.tourTimer = 0;
  player.tourStepIdx = -1;
  showDiegeticHint('🎥 Tự động tham quan 2 Mặt Trận: Hà Nội 1946 → Đồi A1 Điện Biên Phủ 1954 (Bấm Chơi FPS bất cứ lúc nào)', 5.0);
});

dom.btnTriggerSpecial?.addEventListener('click', () => {
  dom.welcomeCard?.classList.add('hidden');
  handleSpecialAction(true);
});

dom.btnSettings?.addEventListener('click', () => {
  dom.welcomeCard?.classList.add('hidden');
  dom.settingsModal?.classList.toggle('hidden');
  if (dom.settingsModal && !dom.settingsModal.classList.contains('hidden')) {
    player.isFiringHeld = false;
    player.isADS = false;
    player.isDraggingLook = false;
    player.dragArmed = false;
  }
});
dom.btnCloseSettings?.addEventListener('click', () => dom.settingsModal?.classList.add('hidden'));

dom.btnNextTheater?.addEventListener('click', async () => {
  audio.ensureStarted();
  const nextId = currentTheaterId === 'hanoi_1946' ? 'hill_a1' : 'hanoi_1946';
  await loadTheater(nextId);
  enterFPSPlay();
});

dom.btnReplayTheater?.addEventListener('click', async () => {
  audio.ensureStarted();
  await loadTheater(currentTheaterId);
  enterFPSPlay();
});

document.querySelectorAll('.theater-btn').forEach((btn) => {
  btn.addEventListener('click', async () => {
    audio.ensureStarted();
    player.autoTour = false;
    dom.welcomeCard?.classList.add('hidden');
    const targetTheater = btn.dataset.theater;
    if (targetTheater && targetTheater !== currentTheaterId) {
      await loadTheater(targetTheater);
    }
  });
});

document.querySelectorAll('.act-btn').forEach((btn) => {
  btn.addEventListener('click', async () => {
    audio.ensureStarted();
    player.autoTour = false;
    dom.welcomeCard?.classList.add('hidden');
    if (currentTheaterId !== 'hill_a1') await loadTheater('hill_a1');
    const a = Number(btn.dataset.act);
    jumpToAct(a, a === 3);
  });
});

// Motion-Sickness, Optics & Audio Accessibility Controls (P0)
dom.optOverlay?.addEventListener('change', (e) => {
  comfort.overlayMode = e.target.value;
  dom.recOverlay?.classList.toggle('hidden', comfort.overlayMode !== 'bodycam');
  if (postMat.uniforms.uGrainIntensity) {
    postMat.uniforms.uGrainIntensity.value = comfort.overlayMode === 'clean' ? 0.0 : 0.030;
  }
});
dom.optFisheye?.addEventListener('input', (e) => {
  comfort.fisheyeStrength = Number(e.target.value) / 100.0;
  if (dom.valFisheye) dom.valFisheye.textContent = `${e.target.value}%`;
  if (postMat.uniforms.uDistortionStrength) {
    postMat.uniforms.uDistortionStrength.value = comfort.fisheyeStrength;
  }
});
dom.optStability?.addEventListener('input', (e) => {
  comfort.cameraStability = Number(e.target.value) / 100.0;
  if (dom.valStability) dom.valStability.textContent = `${e.target.value}%`;
});
dom.optFov?.addEventListener('input', (e) => {
  comfort.fov = Number(e.target.value);
  if (dom.valFov) dom.valFov.textContent = `${comfort.fov}°`;
  camera.fov = comfort.fov;
  camera.updateProjectionMatrix();
});
dom.optCa?.addEventListener('change', (e) => {
  comfort.chromaticAberration = e.target.checked;
  if (postMat.uniforms.uChromaticScale) {
    postMat.uniforms.uChromaticScale.value = comfort.chromaticAberration ? 1.0 : 0.0;
  }
});
dom.optTinnitusSafe?.addEventListener('change', (e) => {
  comfort.tinnitusSafeFilter = e.target.checked;
  audio.tinnitusSafeFilter = comfort.tinnitusSafeFilter;
});
dom.optSubtitles?.addEventListener('change', (e) => {
  comfort.subtitles = e.target.value;
  if (comfort.subtitles === 'off') dom.subBox?.classList.add('hidden');
});

document.addEventListener('pointerlockchange', () => {
  const wasLocked = player.pointerLocked;
  player.pointerLocked = document.pointerLockElement === canvas;
  dom.showcaseBar?.classList.toggle('locked-hidden', player.pointerLocked);
  if (player.pointerLocked) {
    player.fpsActive = true;
    player.pointerLockBlocked = false;
    player.isDraggingLook = false;
    player.dragArmed = false;
    player.dragDistanceSq = 0;
  } else {
    if (wasLocked) {
      player.fpsActive = false;
    }
    player.isFiringHeld = false;
    player.isADS = false;
    player.isDraggingLook = false;
    player.dragArmed = false;
  }
});

document.addEventListener('pointerlockerror', () => {
  player.pointerLockBlocked = true;
});

window.addEventListener('blur', () => {
  player.isFiringHeld = false;
  player.isADS = false;
  player.isDraggingLook = false;
  player.dragArmed = false;
  for (const k of Object.keys(keys)) keys[k] = false;
});

// Mouse Free-Aim Deadzone Controller (Full PointerLock in Chrome + Drag-Look Fallback in embedded iframes)
document.addEventListener('mousemove', (e) => {
  if (player.isDead) return;
  if (player.pointerLocked) {
    applyFreeAimDelta(e.movementX, e.movementY);
    return;
  }
  if (!player.isDraggingLook || !isPlayControlsActive()) return;
  const dx = typeof e.clientX === 'number' ? (e.clientX - player.lastMouseX) : (e.movementX || 0);
  const dy = typeof e.clientY === 'number' ? (e.clientY - player.lastMouseY) : (e.movementY || 0);
  player.lastMouseX = e.clientX;
  player.lastMouseY = e.clientY;
  player.dragDistanceSq += dx * dx + dy * dy;
  applyFreeAimDelta(dx * 1.45, dy * 1.45);
});

document.addEventListener('mousedown', (e) => {
  if (player.isDead) return;
  if (player.pointerLocked) {
    if (e.button === 0) {
      player.isFiringHeld = true;
      fireWeapon();
    } else if (e.button === 2 && player.weaponId !== 'WPN_BomBaCang') {
      player.isADS = true;
    }
    return;
  }

  // Unlocked / embedded iframe fallback: click or drag directly on 3D canvas when modals are closed
  if (e.target !== canvas || isModalOpen()) return;
  audio.ensureStarted();
  player.autoTour = false;
  player.fpsActive = true;

  if (e.button === 0) {
    player.isDraggingLook = true;
    player.dragArmed = true;
    player.dragDistanceSq = 0;
    player.lastMouseX = e.clientX;
    player.lastMouseY = e.clientY;
    if (!player.pointerLockBlocked) {
      safeRequestPointerLock();
    }
  } else if (e.button === 2) {
    player.isDraggingLook = true;
    player.dragArmed = false;
    player.lastMouseX = e.clientX;
    player.lastMouseY = e.clientY;
    if (player.weaponId !== 'WPN_BomBaCang') {
      player.isADS = true;
    }
  }
});

document.addEventListener('mouseup', (e) => {
  if (e.button === 0) {
    player.isFiringHeld = false;
    if (!player.pointerLocked && player.dragArmed && isPlayControlsActive() && player.dragDistanceSq <= 36) {
      fireWeapon();
    }
    player.isDraggingLook = false;
    player.dragArmed = false;
    player.dragDistanceSq = 0;
  }
  if (e.button === 2) {
    player.isADS = false;
    player.isDraggingLook = false;
  }
});
window.addEventListener('contextmenu', (e) => e.preventDefault());

document.addEventListener('keydown', (e) => {
  const isFormControl = Boolean(e.target && ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName));
  if (e.code === 'F9') {
    e.preventDefault();
    const isHidden = dom.showcaseBar?.classList.toggle('hidden');
    if (dom.perfReadout) dom.perfReadout.classList.toggle('hidden', isHidden);
    if (dom.diegeticHint && isHidden) dom.diegeticHint.classList.add('hidden');
    return;
  }
  if (e.code === 'Escape' && dom.settingsModal && !dom.settingsModal.classList.contains('hidden')) {
    dom.settingsModal.classList.add('hidden');
    return;
  }
  if (isFormControl) return;
  if (e.repeat && ['KeyC', 'KeyZ', 'KeyG', 'KeyF', 'KeyR', 'KeyH', 'Space'].includes(e.code)) return;
  keys[e.code] = true;

  // Seamless keyboard movement & look fallback in embedded iframes when pointer lock is blocked
  if (
    ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code) &&
    !isModalOpen() &&
    !player.isDead
  ) {
    if (e.code.startsWith('Arrow')) e.preventDefault();
    audio.ensureStarted();
    player.autoTour = false;
    player.fpsActive = true;
  }

  if (e.code === 'Space' && !player.pointerLocked && isPlayControlsActive()) {
    e.preventDefault();
    player.isFiringHeld = true;
    fireWeapon();
  }

  const loadout = getCurrentLoadout();
  if (e.code === 'Digit1' && loadout[0]) selectWeapon(loadout[0]);
  if (e.code === 'Digit2' && loadout[1]) selectWeapon(loadout[1]);
  if (e.code === 'Digit3' && loadout[2]) selectWeapon(loadout[2]);
  if (e.code === 'Digit4' && loadout[3]) selectWeapon(loadout[3]);

  // Crouch (C) and full 360° Prone Crawl (Z)
  if (e.code === 'KeyC' && !player.isDead) {
    player.crouching = !player.crouching;
    if (player.crouching) player.prone = false;
  }
  if (e.code === 'KeyZ' && !player.isDead) {
    player.prone = !player.prone;
    if (player.prone) {
      player.crouching = false;
      player.sprinting = false;
      showDiegeticHint('Tư thế Nằm Bò Trườn (38 cm AGL · Bò 360° — Giảm độ giật & né hỏa lực!)', 2.0);
    }
  }

  if (e.code === 'KeyG' && isPlayControlsActive()) throwGrenade();
  if (e.code === 'KeyF') handleSpecialAction(false);

  // Hold H (1.6s) Diegetic Tourniquet Bandage
  if (e.code === 'KeyH' && !player.holdingH) {
    player.holdingH = true;
    startBandage();
  }

  // Tap R Reload vs Hold R (>= 0.35s) Diegetic Mag-Check
  if (e.code === 'KeyR' && !player.holdingR) {
    player.holdingR = true;
    player.holdRTimer = 0;
  }
});

document.addEventListener('keyup', (e) => {
  keys[e.code] = false;
  if (e.code === 'Space') {
    player.isFiringHeld = false;
  }
  if (e.code === 'KeyH') {
    player.holdingH = false;
    if (player.weaponState === 'Bandaging') {
      cancelBandage();
      showDiegeticHint('Đã hủy quấn băng — Giữ [H] đủ 1.6 giây để cầm máu!', 1.8);
    }
  }
  if (e.code === 'KeyR' && player.holdingR) {
    player.holdingR = false;
    if (player.holdRTimer < 0.35) {
      startReload();
    } else if (player.weaponState === 'CheckingMag') {
      player.weaponState = 'Ready';
    }
    player.holdRTimer = 0;
  }
});

window.addEventListener('resize', () => {
  renderer.setPixelRatio(1.0);
  const w = Math.max(1, window.innerWidth);
  const h = Math.max(1, window.innerHeight);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);

  const rtW = Math.max(1, Math.floor(w * renderer.getPixelRatio()));
  const rtH = Math.max(1, Math.floor(h * renderer.getPixelRatio()));
  const bloomW = Math.max(1, Math.floor(rtW * 0.5));
  const bloomH = Math.max(1, Math.floor(rtH * 0.5));

  // Safely rebuild primary scene RT + WebGL2 DepthTexture (Three.js r170 setSize does not resize DepthTexture!)
  if (rt.width !== rtW || rt.height !== rtH) {
    const oldRT = rt;
    rt = makeSceneRT(rtW, rtH);
    oldRT.depthTexture?.dispose?.();
    oldRT.dispose();
  }

  // Resize lightweight half-resolution (0.5x) Bloom ping-pong RenderTargets
  if (bloomRT_A.width !== bloomW || bloomRT_A.height !== bloomH) {
    bloomRT_A.setSize(bloomW, bloomH);
  }
  if (bloomRT_B.width !== bloomW || bloomRT_B.height !== bloomH) {
    bloomRT_B.setSize(bloomW, bloomH);
  }

  // Rebind textures & update texel sizes / resolution across all multi-pass shaders
  if (bloomExtractMat.uniforms?.tScene) bloomExtractMat.uniforms.tScene.value = rt.texture;
  if (bloomExtractMat.uniforms?.uTexelSize?.value?.set) {
    bloomExtractMat.uniforms.uTexelSize.value.set(1.0 / rtW, 1.0 / rtH);
  }
  if (bloomBlurHMat.uniforms?.tInput) bloomBlurHMat.uniforms.tInput.value = bloomRT_A.texture;
  if (bloomBlurHMat.uniforms?.uTexelSize?.value?.set) {
    bloomBlurHMat.uniforms.uTexelSize.value.set(1.0 / bloomW, 1.0 / bloomH);
  }
  if (bloomBlurVMat.uniforms?.tInput) bloomBlurVMat.uniforms.tInput.value = bloomRT_B.texture;
  if (bloomBlurVMat.uniforms?.uTexelSize?.value?.set) {
    bloomBlurVMat.uniforms.uTexelSize.value.set(1.0 / bloomW, 1.0 / bloomH);
  }

  const u = postMat.uniforms;
  if (u.tScene) u.tScene.value = rt.texture;
  if (u.tDepth) u.tDepth.value = rt.depthTexture;
  if (u.tBloom) u.tBloom.value = bloomRT_A.texture;
  if (u.uAspect) u.uAspect.value = w / h;
  if (u.uResolution?.value?.set) u.uResolution.value.set(rtW, rtH);
  if (u.uCameraNear) u.uCameraNear.value = camera.near;
  if (u.uCameraFar) u.uCameraFar.value = camera.far;
});

// ============================================================================
// MAIN 60 FPS SIMULATION & RENDER LOOP
// ============================================================================
let lastTime = performance.now();
let fpsAcc = 0, fpsFrames = 0, fpsDisplay = 60;
let lastSceneDraws = 0;
let lastSceneTriangles = 0;
let perfReadoutInitialized = false;

function stepWeaponFSM(dt) {
  if (player.fireCooldown > 0) player.fireCooldown = Math.max(0, player.fireCooldown - dt);

  // Safety timeout invariant: NO state can ever soft-lock!
  if (player.weaponState !== 'Ready') {
    player.stateTimer += dt;
    if (player.stateTimeout > 0 && player.stateTimer >= player.stateTimeout) {
      if (player.weaponState === 'Bandaging') cancelBandage();
      player.weaponState = 'Ready';
      player.boltTimer = 0;
    }
  }

  // Bolt-Action cycle (Mosin-Nagant M44) + mid-cycle brass casing ejection
  if (player.boltTimer > 0) {
    player.boltTimer = Math.max(0, player.boltTimer - dt);
    if (!player.boltCasingEjected && player.boltTimer <= player.boltDuration * 0.55) {
      player.boltCasingEjected = true;
      spawnBrassCasing('WPN_MosinM44');
    }
    if (player.boltTimer <= 0 && player.weaponState === 'BoltCycling') {
      player.weaponState = 'Ready';
    }
  }

  // Reloading completion
  if (player.weaponState === 'Reloading' && player.stateTimer >= player.stateDuration) {
    player.ammo[player.weaponId] = player.maxAmmo[player.weaponId] || 30;
    player.weaponState = 'Ready';
    showDiegeticHint('Đã nạp đầy băng đạn!', 1.5);
  }

  // Grenade throw recovery
  if (player.weaponState === 'Throwing' && player.stateTimer >= player.stateDuration) {
    player.weaponState = 'Ready';
  }

  // Bom Ba Cang Lunge Charge Thrust!
  if (player.weaponState === 'Lunging') {
    const fwd = _tmpVecA.set(-Math.sin(player.yaw), 0, -Math.cos(player.yaw)).normalize();
    const lungeStep = 6.2 * dt;
    const nx = player.pos.x + fwd.x * lungeStep;
    const nz = player.pos.z + fwd.z * lungeStep;
    if (!collidesWall(nx, player.pos.y, player.pos.z)) player.pos.x = nx;
    if (!collidesWall(player.pos.x, player.pos.y, nz)) player.pos.z = nz;
    player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);

    if (!player.lungeHitDone) {
      const tipPos = player.pos.clone().add(new THREE.Vector3(0, 1.15, 0)).addScaledVector(fwd, 1.45);
      // 1. Check M8 Greyhound Armored Car within 4.2 m!
      const car = worldInfo?.armoredCar;
      if (car && !car.destroyed) {
        const carPos = toVec3(car.pos || car.group?.position);
        if (player.pos.distanceTo(carPos) <= 4.2 || tipPos.distanceTo(carPos) <= 4.2) {
          player.lungeHitDone = true;
          player.weaponState = 'Ready';
          detonateArmoredCar(carPos);
        }
      }
      // 2. Check intact breachable brick walls within 3.2 m!
      if (!player.lungeHitDone && worldInfo?.breachableWalls) {
        for (const bw of worldInfo.breachableWalls) {
          if (bw.breached) continue;
          const bwPos = toVec3(bw.pos || bw.mesh?.position);
          if (tipPos.distanceTo(bwPos) <= 2.8 || player.pos.distanceTo(bwPos) <= 3.3) {
            player.lungeHitDone = true;
            player.weaponState = 'Ready';
            audio.playGunshot?.('WPN_BomBaCang', false);
            audio.playDetonation?.(false);
            triggerExplosionFX(bwPos, 6.8, false);
            aiManager?.damageNearExplosion?.(bwPos, 6.5, 400, true);
            shatterBreachableWall(bw);
            break;
          }
        }
      }
    }
    if (player.stateTimer >= player.stateDuration) {
      player.weaponState = 'Ready';
    }
  }

  // Diegetic Hold-H Tourniquet Bandage (1.6s)
  if (player.weaponState === 'Bandaging') {
    if (!player.holdingH) {
      cancelBandage();
    } else {
      if (!player.bandageAudioPlayed && player.stateTimer >= 0.05) {
        player.bandageAudioPlayed = true;
        audio.playBandage?.();
        showCallout('LOC_PLY_FOLEY_03', 2.0);
      }
      const pct = THREE.MathUtils.clamp((player.stateTimer / player.stateDuration) * 100, 0, 100);
      if (dom.bandageBarFill) dom.bandageBarFill.style.width = `${pct.toFixed(1)}%`;
      if (player.stateTimer >= player.stateDuration) {
        player.bleeding = 0.0;
        player.health = Math.min(90.0, Math.max(player.health + 40.0, 68.0));
        cancelBandage();
        showDiegeticHint('✔ Đã quấn băng cầm máu — Thị lực ổn định!', 2.4);
      }
    }
  }

  // Diegetic Hold-R Mag Check (>= 0.35s)
  if (player.holdingR && player.weaponState !== 'Reloading' && player.weaponState !== 'Bandaging') {
    player.holdRTimer += dt;
    if (player.holdRTimer >= 0.35 && player.weaponState !== 'CheckingMag') {
      player.weaponState = 'CheckingMag';
      player.stateTimer = 0;
      player.stateDuration = 2.0;
      player.stateTimeout = 4.0;
      audio.playMagCheck?.();
      showCallout('LOC_PLY_FOLEY_04', 2.0);
      const rem = player.ammo[player.weaponId] ?? 0;
      const max = player.maxAmmo[player.weaponId] ?? 30;
      const desc = player.weaponId === 'WPN_BomBaCang'
        ? 'Kiểm tra 3 càng kích nổ & chốt an toàn Bom Ba Càng: Sẵn sàng!'
        : player.weaponId === 'WPN_MosinM44'
          ? `Kiểm tra kẹp đạn đồng Mosin: còn đúng ${rem}/${max} viên`
          : rem > max * 0.72
            ? 'Cảm giác băng đạn còn gần đầy (nặng tay)'
            : rem > max * 0.32
              ? 'Cảm giác băng đạn còn khoảng nửa'
              : rem > 0
                ? 'Băng đạn rất nhẹ — sắp cạn!'
                : 'Băng đạn rỗng không — Cần nạp ngay!';
      showDiegeticHint(desc, 2.4);
    }
  }

  // Full-auto fire when trigger held for SMGs
  if (
    player.isFiringHeld &&
    isPlayControlsActive() &&
    player.weaponState === 'Ready' &&
    player.weaponId !== 'WPN_MosinM44' &&
    player.weaponId !== 'WPN_BomBaCang'
  ) {
    fireWeapon();
  }

  // Smooth animation alphas
  player.magCheckAlpha += ((player.weaponState === 'CheckingMag' ? 1 : 0) - player.magCheckAlpha) * Math.min(1, dt * 10);
  player.reloadAlpha += ((player.weaponState === 'Reloading' ? 1 : 0) - player.reloadAlpha) * Math.min(1, dt * 9);
  player.lungeAlpha += ((player.weaponState === 'Lunging' ? 1 : 0) - player.lungeAlpha) * Math.min(1, dt * 14);
  player.bandageAlpha += ((player.weaponState === 'Bandaging' ? 1 : 0) - player.bandageAlpha) * Math.min(1, dt * 8);
}

function stepAutoTour(dt, t) {
  player.tourTimer += dt;
  const stepDuration = 8.5;
  const totalSteps = 6; // 2 Hanoi vantage beats + 4 Hill A1 Acts!
  const stepIdx = Math.floor(player.tourTimer / stepDuration) % totalSteps;

  if (stepIdx !== player.tourStepIdx && !isTheaterLoading) {
    player.tourStepIdx = stepIdx;
    if (stepIdx === 0) {
      if (currentTheaterId !== 'hanoi_1946') {
        loadTheater('hanoi_1946').then(() => jumpToAct(1, false));
      } else {
        jumpToAct(1, false);
      }
    } else if (stepIdx === 1) {
      if (currentTheaterId !== 'hanoi_1946') {
        loadTheater('hanoi_1946').then(() => jumpToAct(2, true));
      } else {
        jumpToAct(2, true);
      }
    } else {
      const hillAct = stepIdx - 1; // 1..4
      if (currentTheaterId !== 'hill_a1') {
        loadTheater('hill_a1').then(() => jumpToAct(hillAct, hillAct === 3));
      } else {
        jumpToAct(hillAct, hillAct === 3);
      }
    }
  }

  player.aimYawDeg = Math.sin(t * 0.72) * 5.8;
  player.aimPitchDeg = Math.cos(t * 0.54) * 2.2;

  if (currentTheaterId === 'hill_a1' && player.currentAct === 4) {
    const nx = Math.min(119.0, player.pos.x + dt * 0.65);
    player.pos.x = nx;
    player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
    return 0.65;
  }
  return 0.0;
}

function animate(now) {
  requestAnimationFrame(animate);
  const rawDt = Math.min(Math.max((now - lastTime) / 1000.0, 0.0005), 0.05);
  lastTime = now;
  const t = now * 0.001;

  // FPS accumulator (#perf-readout updated right after 3D scene pass with real scene draw calls!)
  fpsAcc += rawDt;
  fpsFrames++;
  let shouldRefreshPerf = !perfReadoutInitialized;
  if (fpsAcc >= 0.5) {
    fpsDisplay = Math.round(fpsFrames / fpsAcc);
    fpsAcc = 0;
    fpsFrames = 0;
    shouldRefreshPerf = true;
  }

  // Death / Tactical Checkpoint Respawn
  if (player.isDead) {
    player.deathTimer -= rawDt;
    if (player.deathTimer <= 0) respawnAtCheckpoint();
  } else {
    // Bleeding drain (Zero-HUD Survival — NO auto-regen!)
    if (player.bleeding > 0.01) {
      player.health = Math.max(0, player.health - 2.2 * player.bleeding * rawDt);
      if (player.health <= 0) {
        onPlayerDamaged(1, null, true);
      }
    }
  }

  stepWeaponFSM(rawDt);

  // Locomotion, Prone Crawl, Step-Up Grounding & Lean
  let moveSpeed = 0.0;
  if (player.autoTour) {
    moveSpeed = stepAutoTour(rawDt, t);
  } else if (isPlayControlsActive()) {
    // Smooth keyboard arrow look fallback when pointer lock is blocked in embedded iframes
    const keyLookYaw = (keys.ArrowRight ? 1 : 0) - (keys.ArrowLeft ? 1 : 0);
    const keyLookPitch = (keys.ArrowDown ? 1 : 0) - (keys.ArrowUp ? 1 : 0);
    if (keyLookYaw !== 0 || keyLookPitch !== 0) {
      const turnScale = player.isADS ? 420 : 680;
      applyFreeAimDelta(keyLookYaw * turnScale * rawDt, keyLookPitch * turnScale * 0.72 * rawDt);
    }

    // Outer 35% soft-rim torso follow
    const spec = weaponSpecs[player.weaponId];
    const maxYaw = player.isADS ? (spec?.DeadzoneAdsDeg?.Yaw ?? 2.2) : (spec?.DeadzoneHipDeg?.Yaw ?? 11.0);
    const maxPitch = player.isADS ? (spec?.DeadzoneAdsDeg?.Pitch ?? 1.8) : (spec?.DeadzoneHipDeg?.Pitch ?? 8.0);
    const normR = Math.hypot(player.aimYawDeg / maxYaw, player.aimPitchDeg / maxPitch);
    if (normR > 0.65) {
      const pull = (normR - 0.65) / 0.35;
      player.yaw += THREE.MathUtils.degToRad(player.aimYawDeg * 0.24 * pull * rawDt * 4.5);
    }

    const fwd = _tmpVecA.set(-Math.sin(player.yaw), 0, -Math.cos(player.yaw));
    const right = _tmpVecB.set(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
    const move = _tmpVecC.set(0, 0, 0);
    if (keys.KeyW) move.add(fwd);
    if (keys.KeyS) move.sub(fwd);
    if (keys.KeyD) move.add(right);
    if (keys.KeyA) move.sub(right);

    const wantsSprint = Boolean((keys.ShiftLeft || keys.ShiftRight) && keys.KeyW && !player.isADS && player.weaponState !== 'Bandaging');
    if (wantsSprint && (player.prone || player.crouching)) {
      player.prone = false;
      player.crouching = false;
    }
    player.sprinting = wantsSprint;

    let speed = 3.0;
    if (player.weaponState === 'Bandaging') speed = 1.15;
    else if (player.prone) speed = 1.15; // Exact 360° crawl speed 1.15 m/s!
    else if (player.crouching) speed = 1.85;
    else if (player.sprinting) speed = 4.85;
    else if (player.isADS) speed = 1.95;

    if (move.lengthSq() > 0 && player.weaponState !== 'Lunging') {
      move.normalize();
      const stepDist = speed * rawDt;
      const tryX = player.pos.x + move.x * stepDist;
      const tryZ = player.pos.z + move.z * stepDist;
      if (!collidesWall(tryX, player.pos.y, player.pos.z)) player.pos.x = tryX;
      if (!collidesWall(player.pos.x, player.pos.y, tryZ)) player.pos.z = tryZ;
      moveSpeed = speed;

      // Gentle auto-center of Free-Aim when moving
      player.aimYawDeg *= Math.max(0, 1.0 - rawDt * 1.4);
      player.aimPitchDeg *= Math.max(0, 1.0 - rawDt * 1.4);

      // Footstep / Prone Crawl cadence audio
      player.stepAccum += stepDist;
      const stride = player.prone ? 0.56 : player.sprinting ? 1.28 : player.crouching ? 0.78 : 0.96;
      if (player.stepAccum >= stride) {
        player.stepAccum = 0;
        const surf = currentTheaterId === 'hanoi_1946'
          ? (player.pos.z < -37.2 || player.pos.z > -20.8 ? 'wood' : 'cobble')
          : (currentAcousticProfile === 'bunker' ? 'brick' : 'mud');
        audio.playFootstep?.(surf, player.prone);
      }
    }

    // Tactical Lean Q / E (±20° roll, ±28cm lateral peek)
    player.targetLean = player.prone ? 0 : ((keys.KeyE ? 1 : 0) - (keys.KeyQ ? 1 : 0));
  } else if (!player.isDead) {
    // Living idle breathing before Play click
    player.aimYawDeg = Math.sin(t * 0.5) * 3.2;
    player.aimPitchDeg = Math.cos(t * 0.4) * 1.2;
    player.targetLean = 0;
  }

  // Smooth Step-Up & Gravity Floor Grounding
  const targetFloorY = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
  if (targetFloorY > player.pos.y) {
    player.pos.y += (targetFloorY - player.pos.y) * Math.min(1, rawDt * 16);
    player.velY = 0;
  } else if (player.pos.y - targetFloorY > 0.04) {
    player.velY -= 14.0 * rawDt;
    player.pos.y = Math.max(targetFloorY, player.pos.y + player.velY * rawDt);
  } else {
    player.pos.y = targetFloorY;
    player.velY = 0;
  }

  // Smooth Stance, Lean & ADS transitions
  const spec = weaponSpecs[player.weaponId];
  const adsRate = 1.0 / Math.max(0.10, spec?.ADSTransitionSec ?? 0.20);
  player.adsAlpha += ((player.isADS ? 1 : 0) - player.adsAlpha) * Math.min(1, rawDt * adsRate * 2.2);
  player.proneAlpha += ((player.prone ? 1 : 0) - player.proneAlpha) * Math.min(1, rawDt * 8.5);
  player.lean += (player.targetLean - player.lean) * Math.min(1, rawDt * 10);

  // Prevent lean clipping into solid walls
  let effectiveLean = player.lean;
  if (Math.abs(effectiveLean) > 0.05) {
    const leanRightX = Math.cos(player.yaw) * effectiveLean * 0.28;
    const leanRightZ = -Math.sin(player.yaw) * effectiveLean * 0.28;
    if (collidesWall(player.pos.x + leanRightX, player.pos.y, player.pos.z + leanRightZ, 0.16)) {
      effectiveLean *= 0.28;
    }
  }

  const desiredEyeHeight = player.isDead
    ? 0.28
    : player.prone
      ? THREE.MathUtils.lerp(0.38, 0.41, player.adsAlpha) // Exact 38 cm AGL Prone Crawl!
      : player.crouching
        ? THREE.MathUtils.lerp(1.05, 1.12, player.adsAlpha)
        : THREE.MathUtils.lerp(1.42, 1.65, player.adsAlpha);
  player.eyeHeight += (desiredEyeHeight - player.eyeHeight) * Math.min(1, rawDt * 10);

  // 2nd-Order Spring-Damper 6-DOF Procedural Recoil Integration (substepped <= 8.33 ms!)
  const k = spec?.SpringStiffness || 160;
  const c = spec?.SpringDamping || 18;
  const rotK = spec?.RecoilProfile?.RotSpringStiffness || k;
  const rotC = spec?.RecoilProfile?.RotSpringDamping || c;

  let remDt = rawDt;
  while (remDt > 0.0001) {
    const step = Math.min(remDt, 0.008333);
    player.recoilXVel += (-k * player.recoilX - c * player.recoilXVel) * step;
    player.recoilX += player.recoilXVel * step;
    player.recoilYVel += (-k * player.recoilY - c * player.recoilYVel) * step;
    player.recoilY += player.recoilYVel * step;
    player.recoilZVel += (-k * player.recoilZ - c * player.recoilZVel) * step;
    player.recoilZ += player.recoilZVel * step;

    player.recoilPitchVel += (-rotK * player.recoilPitch - rotC * player.recoilPitchVel) * step;
    player.recoilPitch += player.recoilPitchVel * step;
    player.recoilYawVel += (-rotK * player.recoilYaw - rotC * player.recoilYawVel) * step;
    player.recoilYaw += player.recoilYawVel * step;
    player.recoilRollVel += (-rotK * player.recoilRoll - rotC * player.recoilRollVel) * step;
    player.recoilRoll += player.recoilRollVel * step;
    remDt -= step;
  }

  // NaN / Divergence guard
  if (!Number.isFinite(player.recoilZ) || !Number.isFinite(player.recoilPitch)) {
    player.recoilX = player.recoilY = player.recoilZ = 0;
    player.recoilXVel = player.recoilYVel = player.recoilZVel = 0;
    player.recoilPitch = player.recoilYaw = player.recoilRoll = 0;
    player.recoilPitchVel = player.recoilYawVel = player.recoilRollVel = 0;
  }

  player.camPunchPitch *= Math.pow(0.001, rawDt);
  player.camPunchRoll *= Math.pow(0.001, rawDt);

  // Camera Position & Bodycam Bob / Crawl Sway
  player.bobPhase += rawDt * (moveSpeed > 0.2 ? (player.sprinting ? 11.5 : player.prone ? 5.2 : 7.8) : 1.65);
  const woundHeartMult = 1.0 + (1.0 - player.health / 100.0) * 0.65;
  const bobAmp = (moveSpeed > 0.2 ? (player.sprinting ? 0.042 : player.prone ? 0.024 : 0.021) : 0.0055) * comfort.cameraStability * woundHeartMult;
  const bobY = Math.sin(player.bobPhase) * bobAmp + Math.sin(player.bobPhase * 2.13) * bobAmp * 0.35;
  const bobX = Math.cos(player.bobPhase * 0.5) * bobAmp * 0.72;
  const blastJolt = player.blastShake * comfort.cameraStability;

  const rightVec = _tmpVecA.set(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
  const harnessSideOffset = (player.prone ? 0.04 : player.crouching ? 0.06 : 0.08) * (1 - player.adsAlpha);
  camera.position.copy(player.pos)
    .add(_tmpVecB.set(0, player.eyeHeight + bobY + (Math.random() - 0.5) * blastJolt * 0.14, 0))
    .addScaledVector(rightVec, effectiveLean * 0.28 + bobX + harnessSideOffset);

  const deathRoll = player.isDead ? 0.92 : 0;
  const crawlRoll = player.prone && moveSpeed > 0.2 ? Math.sin(player.bobPhase * 0.5) * 0.055 * comfort.cameraStability : 0;
  _tmpEuler.set(
    player.pitch + player.camPunchPitch + THREE.MathUtils.degToRad(player.recoilPitch * 0.18 * comfort.cameraStability) + (Math.random() - 0.5) * blastJolt * 0.075,
    player.yaw + THREE.MathUtils.degToRad(player.recoilYaw * 0.12 * comfort.cameraStability),
    -effectiveLean * THREE.MathUtils.degToRad(20) + player.camPunchRoll + crawlRoll + deathRoll + Math.sin(player.bobPhase * 0.5) * bobAmp * 0.6,
    'YXZ'
  );
  camera.quaternion.setFromEuler(_tmpEuler);

  // Subtle ADS FOV zoom (mechanical iron sight focus)
  const targetFov = THREE.MathUtils.lerp(comfort.fov, Math.max(66, comfort.fov - 14), player.adsAlpha);
  if (Math.abs(camera.fov - targetFov) > 0.05) {
    camera.fov = targetFov;
    camera.updateProjectionMatrix();
  }

  // Wall-Obstruction Pullback (High/Low-Ready Compression so barrels NEVER clip brick walls!)
  let targetObstruction = 0.0;
  if (player.weaponId !== 'WPN_BomBaCang' && player.weaponState !== 'Lunging') {
    const pullCm = spec?.ObstructionPullbackCm || 64.0;
    const pullM = Math.min(0.85, pullCm / 100.0);
    const camFwd = _tmpVecA.set(0, 0, -1).applyQuaternion(camera.quaternion).normalize();
    const obsHit = traceSolidEnvironment(camera.position, camFwd, pullM);
    if (obsHit && obsHit.tNear < pullM) {
      targetObstruction = THREE.MathUtils.clamp(1.0 - obsHit.tNear / pullM, 0, 1);
    }
  }
  player.obstructionAlpha += (targetObstruction - player.obstructionAlpha) * Math.min(1, rawDt * 12);

  // Position 3D First-Person Weapon Viewmodel (Free-Aim + 6-DOF Recoil + Wall Pullback + MagCheck + Reload + Lunge + Bandage)
  const hipX = 0.20, hipY = -0.21, hipZ = -0.18;
  const adsX = 0.0, adsY = -0.044, adsZ = -0.085;
  const obs = player.obstructionAlpha;
  const dip = Math.max(player.reloadAlpha * 0.24, player.bandageAlpha * 0.34);

  weaponRig.position.set(
    THREE.MathUtils.lerp(hipX, adsX, player.adsAlpha) + player.recoilX - player.magCheckAlpha * 0.08 - obs * 0.05,
    THREE.MathUtils.lerp(hipY, adsY, player.adsAlpha) + player.recoilY + player.magCheckAlpha * 0.04 - dip - player.proneAlpha * 0.025 + obs * 0.04,
    THREE.MathUtils.lerp(hipZ, adsZ, player.adsAlpha) + player.recoilZ + obs * 0.19 - player.lungeAlpha * 0.38
  );
  weaponRig.rotation.set(
    THREE.MathUtils.degToRad(player.aimPitchDeg + player.recoilPitch * 0.45) + player.magCheckAlpha * 0.34 - player.reloadAlpha * 0.48 - player.bandageAlpha * 0.65 + obs * 0.58 - player.lungeAlpha * 0.14,
    THREE.MathUtils.degToRad(player.aimYawDeg + player.recoilYaw * 0.45) + player.magCheckAlpha * 0.54 + obs * 0.34,
    THREE.MathUtils.degToRad(player.recoilRoll * 0.42) - player.magCheckAlpha * 0.64 + player.reloadAlpha * 0.35 - obs * 0.45
  );

  // Mosin-Nagant M44 Bolt-Cycle Animation
  if (mosinBoltGroup) {
    const bp = player.boltTimer > 0 ? Math.sin((player.boltTimer / Math.max(0.1, player.boltDuration)) * Math.PI) : 0;
    mosinBoltGroup.rotation.z = bp * 1.18;
    mosinBoltGroup.position.z = mosinBoltBaseZ + bp * 0.085;
  }

  // Update Muzzle Flash transform & decay
  muzzleFlashLight.intensity *= Math.pow(0.0004, rawDt);
  muzzleFlashMat.opacity *= Math.pow(0.00018, rawDt);
  const mOff = getMuzzleLocalOffset(player.weaponId);
  muzzleFlashMesh.position.copy(mOff);
  muzzleFlashLight.position.copy(mOff);
  explosionFlashLight.intensity *= Math.pow(0.008, rawDt);

  // Sluggish Auto-Exposure EV100 & Dynamic Acoustic Profile
  let zoneEV = currentTheaterId === 'hanoi_1946' ? 2.2 : (player.currentAct === 4 ? 4.5 : -0.8);
  let zoneType = 'exterior';
  let zoneSpeedUp = 1.8;
  let zoneSpeedDown = 0.9;
  for (let i = 0; i < normalizedZones.length; i++) {
    const lz = normalizedZones[i];
    if (
      player.pos.x >= lz.minX && player.pos.x <= lz.maxX &&
      player.pos.z >= lz.minZ && player.pos.z <= lz.maxZ &&
      player.pos.y + 1.0 >= lz.minY && player.pos.y <= lz.maxY
    ) {
      zoneEV = lz.targetEV;
      zoneType = lz.type;
      zoneSpeedUp = lz.speedUp;
      zoneSpeedDown = lz.speedDown;
      break;
    }
  }
  updateAcousticProfile(zoneType);

  // Dark-Interior Silhouette Contrast (prevents outdoor sky IBL & fill lamp from washing out 1P weapons in bunkers!)
  const targetInterior = zoneType === 'dark_interior'
    ? 1.0
    : (zoneType === 'transition_threshold' ? 0.55 : 0.0);
  player.interiorFactor += (targetInterior - player.interiorFactor) * Math.min(1, rawDt * 6.0);
  scene.environmentIntensity = THREE.MathUtils.lerp(1.0, 0.14, player.interiorFactor);
  weaponFillLight.intensity = THREE.MathUtils.lerp(0.24, 0.05, player.interiorFactor);

  // Continuous Hill A1 Bunker -> Dawn lighting blend (Act 4 is full May 7 Dawn — never reset to night at doorway x=113.5!)
  if (currentTheaterId === 'hill_a1') {
    if (player.currentAct === 4 || player.pos.x >= 111.0) {
      applyHillA1DawnLighting(1.0);
      if (zoneType === 'dark_interior') {
        zoneEV = -1.9;
      }
    } else if (player.pos.x > 102.0) {
      const dawnBlend = THREE.MathUtils.clamp((player.pos.x - 102.0) / 9.0, 0, 1);
      applyHillA1DawnLighting(dawnBlend);
    }
  }

  const prevEV = player.currentEV;
  const adaptRate = zoneEV > player.currentEV ? zoneSpeedUp : zoneSpeedDown;
  player.currentEV += (zoneEV - player.currentEV) * Math.min(1, rawDt * adaptRate);
  const evDelta = zoneEV - prevEV;
  if (evDelta > 2.8) {
    player.flashWhiteout = Math.min(0.85, player.flashWhiteout + evDelta * 0.13 * rawDt * 8);
  }
  const lagDiff = zoneEV - player.currentEV;
  player.exposureGain = THREE.MathUtils.clamp(1.0 + lagDiff * 0.15, 0.58, 1.85);

  // Decay & compute dynamic Bodycam post-process FX
  player.flashWhiteout = Math.max(0, player.flashWhiteout - rawDt * 0.95);
  player.mudSplashBoost = Math.max(0, player.mudSplashBoost - rawDt * 0.14);
  player.blastShake = Math.max(0, player.blastShake - rawDt * 0.65);
  player.suppression = Math.max(0, player.suppression - rawDt * 0.28);
  player.impactPulse = Math.max(0, player.impactPulse - rawDt * 2.2);

  const targetVelVig = player.sprinting ? 0.45 : (moveSpeed > 2.2 ? 0.16 : 0.0);
  player.velocityVignette += (targetVelVig - player.velocityVignette) * Math.min(1, rawDt * 5);

  const missingHpRatio = THREE.MathUtils.clamp((100.0 - player.health) / 100.0, 0, 1);
  const targetWoundDesat = player.isDead ? 0.95 : THREE.MathUtils.clamp(missingHpRatio * 0.72 + player.bleeding * 0.22, 0, 0.85);
  player.woundDesat += (targetWoundDesat - player.woundDesat) * Math.min(1, rawDt * 4);

  if (dom.bleedVignette) {
    const pulse = player.bleeding > 0 ? (0.5 + 0.5 * Math.sin(t * 5.5)) * 0.18 * player.bleeding : 0;
    const vigAlpha = THREE.MathUtils.clamp(missingHpRatio * 0.72 + player.bleeding * 0.28 + player.impactPulse * 0.45 + pulse, 0, 0.92);
    dom.bleedVignette.style.opacity = vigAlpha.toFixed(3);
  }

  // Animate World Lights, Parachute Flare, Embers, Victory Flag & Monsoon Rain
  const lights = worldInfo?.lights;
  if (lights?.flareLight && lights?.flareBulb) {
    const fx = 34.0 + Math.sin(t * 0.7) * 1.1;
    const fy = 8.8 + Math.cos(t * 0.5) * 0.35;
    lights.flareLight.position.set(fx, fy, -41.0);
    lights.flareBulb.position.copy(lights.flareLight.position);
    if (currentTheaterId === 'hill_a1' && player.currentAct <= 2) {
      lights.flareLight.intensity = 48 + Math.sin(t * 23) * 5.0;
    }
  }
  const pooled = worldInfo?.pooledLights;
  const anchors = worldInfo?.lightAnchors;
  if (Array.isArray(pooled) && pooled.length > 0 && Array.isArray(anchors) && anchors.length > 0) {
    _pickedAnchorIdx.length = 0;
    for (let slot = 0; slot < pooled.length; slot++) {
      let bestIdx = -1;
      let bestDistSq = Infinity;
      for (let aIdx = 0; aIdx < anchors.length; aIdx++) {
        if (_pickedAnchorIdx.includes(aIdx)) continue;
        const a = anchors[aIdx];
        if (!a || !a.pos) continue;
        const dx = a.pos.x - camera.position.x;
        const dy = a.pos.y - camera.position.y;
        const dz = a.pos.z - camera.position.z;
        const dSq = dx * dx + dy * dy + dz * dz;
        if (dSq < bestDistSq) {
          bestDistSq = dSq;
          bestIdx = aIdx;
        }
      }
      _pickedAnchorIdx.push(bestIdx);
      const pl = pooled[slot];
      if (!pl) continue;
      if (bestIdx >= 0) {
        const a = anchors[bestIdx];
        pl.position.copy(a.pos);
        pl.color.setHex(a.color ?? 0xff9c42);

        let scale = 1.0;
        let dist = a.distance || 16;
        let decay = a.decay || 1.6;
        if (currentTheaterId === 'hill_a1') {
          if (a.isBunkerLantern || (!a.flicker && a.pos.x > 95)) {
            // Keep Act 4 bunker interior moody dark for crisp dark-to-bright dawn contrast
            scale = 0.45;
            dist = Math.min(dist, 14);
            decay = 2.0;
          } else if (!a.flicker && a.pos.x < 25) {
            // Smooth Act 1 warm-cool trench balance without close-range clay wall glare hotspots
            scale = 0.52;
            dist = Math.min(dist, 12);
            decay = 2.0;
          } else if (a.flicker && a.pos.x < 25) {
            scale = 0.68;
            decay = 1.85;
          }
        }
        pl.distance = dist;
        pl.decay = decay;

        const base = (a.baseIntensity ?? 14) * scale;
        if (a.flicker) {
          pl.intensity = base * (1.0 + Math.sin(t * 9.5 + bestIdx * 2.1) * 0.14 + Math.cos(t * 16 + bestIdx) * 0.07);
        } else if (a.isBunkerLantern) {
          pl.intensity = base * (1.0 + Math.sin(t * 11) * 0.12 + Math.cos(t * 17) * 0.08);
        } else {
          pl.intensity = base * (1.0 + Math.sin(t * 7.2 + bestIdx * 1.7) * 0.05);
        }
      } else {
        pl.intensity = 0;
      }
    }
  } else {
    if (lights?.bunkerLantern) {
      lights.bunkerLantern.intensity = 9.0 + Math.sin(t * 11) * 1.6 + Math.cos(t * 17) * 1.0;
    }
    if (Array.isArray(lights?.emberLights)) {
      for (let i = 0; i < lights.emberLights.length; i++) {
        const el = lights.emberLights[i];
        if (!el) continue;
        if (typeof el.userData.baseIntensity !== 'number') {
          el.userData.baseIntensity = el.intensity || 14;
        }
        const base = el.userData.baseIntensity;
        el.intensity = base * (1.0 + Math.sin(t * 9.5 + i * 2.1) * 0.14 + Math.cos(t * 16 + i) * 0.07);
      }
    }
  }
  if (Array.isArray(worldInfo?.fireSprites)) {
    for (let i = 0; i < worldInfo.fireSprites.length; i++) {
      const entry = worldInfo.fireSprites[i];
      if (!entry) continue;
      const sprite = entry.isObject3D ? entry : (entry.sprite || entry.mesh);
      if (!sprite || !sprite.scale) continue;

      const ud = sprite.userData || (sprite.userData = {});
      if (typeof ud.p54BaseScaleX !== 'number') {
        ud.p54BaseScaleX = entry.baseScaleX ?? entry.baseScale ?? sprite.scale.x;
        ud.p54BaseScaleY = entry.baseScaleY ?? entry.baseScale ?? sprite.scale.y;
        ud.p54BaseY = entry.baseY ?? sprite.position.y;
        ud.p54BaseOpacity = entry.baseOpacity ?? sprite.material?.opacity ?? 0.72;
        ud.p54Phase = entry.phase ?? (i * 1.73);
      }

      const phase = ud.p54Phase;
      const explicitFire = entry.type === 'fire' || entry.type === 'flame' || ud.type === 'fire' || ud.type === 'flame';
      const isSmoke = !explicitFire && Boolean(
        entry.isSmoke ||
        entry.type === 'smoke' ||
        ud.isSmoke ||
        ud.type === 'smoke' ||
        (sprite.material && sprite.material.blending !== THREE.AdditiveBlending)
      );

      if (isSmoke) {
        const billow = 0.5 + 0.5 * Math.sin(t * 1.55 + phase);
        sprite.scale.set(
          ud.p54BaseScaleX * (0.90 + billow * 0.26),
          ud.p54BaseScaleY * (0.94 + billow * 0.30),
          1
        );
        sprite.position.y = ud.p54BaseY + billow * 0.28;
        if (sprite.material) {
          sprite.material.opacity = THREE.MathUtils.clamp(
            ud.p54BaseOpacity * (0.78 + 0.22 * Math.cos(t * 1.9 + phase)),
            0.10,
            0.95
          );
        }
      } else {
        const flicker = 0.90 + Math.sin(t * 10.5 + phase) * 0.08 + Math.cos(t * 17.3 + phase * 1.4) * 0.05;
        const swayX = 0.94 + Math.cos(t * 8.2 + phase) * 0.06;
        const stretchY = 0.92 + Math.sin(t * 12.4 + phase * 0.7) * 0.10 + Math.cos(t * 19.1 + phase) * 0.04;
        sprite.scale.set(ud.p54BaseScaleX * swayX, ud.p54BaseScaleY * stretchY, 1);
        sprite.position.y = ud.p54BaseY + Math.sin(t * 6.8 + phase) * 0.035;
        if (sprite.material) {
          sprite.material.opacity = THREE.MathUtils.clamp(ud.p54BaseOpacity * flicker, 0.12, 1.0);
        }
      }
    }
  }
  if (Array.isArray(worldInfo?.mistSprites)) {
    for (let i = 0; i < worldInfo.mistSprites.length; i++) {
      const entry = worldInfo.mistSprites[i];
      if (!entry) continue;
      const sprite = entry.isObject3D ? entry : (entry.sprite || entry.mesh);
      if (!sprite || !sprite.position) continue;

      const ud = sprite.userData || (sprite.userData = {});
      if (typeof ud.p54MistBaseX !== 'number') {
        ud.p54MistBaseX = entry.baseX ?? entry.originX ?? sprite.position.x;
        ud.p54MistBaseY = entry.baseY ?? entry.originY ?? sprite.position.y;
        ud.p54MistBaseZ = entry.baseZ ?? entry.originZ ?? sprite.position.z;
        ud.p54MistScaleX = entry.baseScaleX ?? entry.baseScale ?? sprite.scale.x;
        ud.p54MistScaleY = entry.baseScaleY ?? entry.baseScale ?? sprite.scale.y;
        ud.p54MistBaseOpacity = entry.baseOpacity ?? sprite.material?.opacity ?? 0.22;
        ud.p54MistPhase = entry.phase ?? ud.phase ?? (i * 1.37);
        ud.p54MistSpeed = entry.driftSpeed ?? entry.speed ?? ud.driftSpeed ?? (0.18 + (i % 5) * 0.045);
        ud.p54MistAmp = entry.driftAmp ?? entry.amp ?? ud.driftAmp ?? (0.55 + (i % 4) * 0.18);
      }

      const phase = ud.p54MistPhase;
      const speed = ud.p54MistSpeed;
      const amp = ud.p54MistAmp;
      sprite.position.set(
        ud.p54MistBaseX + Math.sin(t * speed + phase) * amp,
        ud.p54MistBaseY + Math.sin(t * speed * 0.62 + phase * 0.8) * 0.12,
        ud.p54MistBaseZ + Math.cos(t * speed * 0.78 + phase * 1.3) * amp * 0.65
      );
      const breathe = 0.94 + 0.08 * Math.sin(t * speed * 0.85 + phase);
      sprite.scale.set(
        ud.p54MistScaleX * breathe,
        ud.p54MistScaleY * (0.96 + 0.05 * Math.cos(t * speed + phase)),
        1
      );
      if (sprite.material && typeof sprite.material.opacity === 'number') {
        sprite.material.opacity = THREE.MathUtils.clamp(
          ud.p54MistBaseOpacity * (0.86 + 0.14 * Math.sin(t * speed * 0.9 + phase)),
          0.03,
          0.65
        );
      }
    }
  }
  if (worldInfo?.victoryFlagMesh?.geometry?.attributes?.position) {
    const attr = worldInfo.victoryFlagMesh.geometry.attributes.position;
    for (let i = 0; i < attr.count; i++) {
      const vx = attr.getX(i);
      attr.setZ(i, Math.sin(vx * 3.5 - t * 5.2) * 0.08 * (vx + 0.75));
    }
    attr.needsUpdate = true;
  }
  if (worldInfo?.rainLines?.geometry?.attributes?.position) {
    const showRain = zoneType !== 'dark_interior' && !(currentTheaterId === 'hill_a1' && (player.currentAct === 4 || player.pos.x >= 111.0));
    worldInfo.rainLines.visible = showRain;
    if (showRain) {
      worldInfo.rainLines.position.set(player.pos.x, player.pos.y, player.pos.z);
      const posArr = worldInfo.rainLines.geometry.attributes.position.array;
      for (let i = 0; i < posArr.length; i += 6) {
        posArr[i + 1] -= rawDt * 18.0;
        posArr[i + 4] -= rawDt * 18.0;
        if (posArr[i + 1] < -1.0) {
          posArr[i + 1] += 18.0;
          posArr[i + 4] += 18.0;
        }
      }
      worldInfo.rainLines.geometry.attributes.position.needsUpdate = true;
    }
  }

  // Persistent dark smoke rising from destroyed M8 Armored Car
  for (const em of burningWreckEmitters) {
    em.timer -= rawDt;
    if (em.timer <= 0) {
      em.timer = 0.28;
      spawnSmoke(em.pos, 0.75, true);
    }
  }

  // Update Dual-Theater Tactical AI (Squadmates, Enemies, M8 Armored Car Turret!)
  aiManager?.update?.(rawDt, t, player.pos, camera.position, player.prone, isPlayControlsActive());
  updateMissionProgression();

  // Update Physical Grenades, Brass Casings, Tracers, Smoke & Debris
  updateActiveGrenades(rawDt);

  for (let i = brassCasings.length - 1; i >= 0; i--) {
    const bc = brassCasings[i];
    bc.vel.y -= 9.8 * rawDt;
    bc.mesh.position.addScaledVector(bc.vel, rawDt);
    bc.mesh.rotation.x += bc.angVel.x * rawDt;
    bc.mesh.rotation.y += bc.angVel.y * rawDt;
    bc.mesh.rotation.z += bc.angVel.z * rawDt;
    const fy = sampleFloorY(bc.mesh.position.x, bc.mesh.position.z, bc.mesh.position.y) + 0.01;
    if (bc.mesh.position.y <= fy) {
      bc.mesh.position.y = fy;
      if (!bc.clinked) {
        bc.clinked = true;
        audio.playShellClink?.();
      }
      bc.vel.y = -bc.vel.y * 0.36;
      bc.vel.x *= 0.62;
      bc.vel.z *= 0.62;
      bc.angVel.multiplyScalar(0.5);
    }
    bc.life -= rawDt;
    if (bc.life <= 0) {
      scene.remove(bc.mesh);
      brassCasings.splice(i, 1);
    }
  }

  for (let i = tracers.length - 1; i >= 0; i--) {
    const tr = tracers[i];
    tr.mesh.position.addScaledVector(tr.vel, rawDt);
    tr.life -= rawDt;
    if (tr.life <= 0) {
      scene.remove(tr.mesh);
      tracers.splice(i, 1);
    }
  }

  for (let i = smokePuffs.length - 1; i >= 0; i--) {
    const sp = smokePuffs[i];
    sp.mesh.position.addScaledVector(sp.vel, rawDt);
    sp.mesh.scale.addScalar(rawDt * sp.growRate);
    sp.life -= rawDt;
    if (sp.mesh.material) {
      sp.mesh.material.opacity = Math.max(0, (sp.life / sp.maxLife) * sp.maxOpacity);
    }
    if (sp.life <= 0) {
      scene.remove(sp.mesh);
      sp.mesh.material?.dispose?.();
      smokePuffs.splice(i, 1);
    }
  }

  for (let i = debrisChunks.length - 1; i >= 0; i--) {
    const db = debrisChunks[i];
    db.vel.y -= 9.8 * rawDt;
    db.mesh.position.addScaledVector(db.vel, rawDt);
    db.mesh.rotation.x += db.angVel.x * rawDt;
    db.mesh.rotation.y += db.angVel.y * rawDt;
    db.mesh.rotation.z += db.angVel.z * rawDt;
    const fy = sampleFloorY(db.mesh.position.x, db.mesh.position.z, db.mesh.position.y) + 0.08;
    if (db.mesh.position.y < fy) {
      db.mesh.position.y = fy;
      db.vel.y = -db.vel.y * 0.28;
      db.vel.x *= 0.65;
      db.vel.z *= 0.65;
    }
    db.life -= rawDt;
    if (db.life <= 0) {
      scene.remove(db.mesh);
      debrisChunks.splice(i, 1);
    }
  }

  // Subtitle & Diegetic Hint timers
  if (subtitleTimer > 0) {
    subtitleTimer -= rawDt;
    if (subtitleTimer <= 0) dom.subBox?.classList.add('hidden');
  }
  if (hintTimer > 0) {
    hintTimer -= rawDt;
    if (hintTimer <= 0) dom.diegeticHint?.classList.add('hidden');
  }

  // Smoothly update dynamic Bloom Halation Strength & World-Space Ground Mist parameters
  const dawnDoorwayFactor = currentTheaterId === 'hill_a1'
    ? (player.currentAct === 4 || player.pos.x >= 111.0
        ? 1.0
        : (player.pos.x > 102.0 ? THREE.MathUtils.clamp((player.pos.x - 102.0) / 9.0, 0.0, 1.0) : 0.0))
    : 0.0;
  const explosionBloomFactor = THREE.MathUtils.clamp(
    Math.max(
      explosionFlashLight.intensity / 45.0,
      player.flashWhiteout * 1.35,
      player.blastShake * 0.85
    ),
    0.0,
    1.0
  );
  const targetBloomStrength = THREE.MathUtils.lerp(0.54, 0.72, Math.max(dawnDoorwayFactor, explosionBloomFactor));
  player.bloomStrength += (targetBloomStrength - player.bloomStrength) * Math.min(1, rawDt * 6.0);

  if (currentTheaterId === 'hanoi_1946') {
    _targetMistColor.setHex(0x232b36);
  } else {
    _tmpColorA.setHex(0x243342);
    _tmpColorB.setHex(0xb8cbd6);
    _targetMistColor.copy(_tmpColorA).lerp(_tmpColorB, dawnDoorwayFactor);
  }
  _currentMistColor.lerp(_targetMistColor, Math.min(1, rawDt * 4.0));

  const targetMistDensity = currentTheaterId === 'hanoi_1946'
    ? (zoneType === 'dark_interior' ? 0.011 : 0.016)
    : THREE.MathUtils.lerp(
        zoneType === 'dark_interior' ? 0.011 : 0.019,
        zoneType === 'dark_interior' ? 0.013 : 0.017,
        dawnDoorwayFactor
      );
  player.mistDensity += (targetMistDensity - player.mistDensity) * Math.min(1, rawDt * 4.0);

  // ============================================================================
  // 5-PASS TRUE-BODYCAM MULTI-PASS RENDER PIPELINE (WebGL2 Depth + 0.5x Bloom)
  // ============================================================================
  // Pass 1: Render 3D Scene -> Offscreen Color + WebGL2 DepthTexture RT
  if (worldInfo?.skyDomeMesh) {
    worldInfo.skyDomeMesh.position.copy(camera.position);
  }
  renderer.setRenderTarget(rt);
  renderer.render(scene, camera);
  const sceneDraws = renderer.info.render.calls;
  const sceneTriangles = renderer.info.render.triangles;
  lastSceneDraws = sceneDraws;
  lastSceneTriangles = sceneTriangles;

  // Pass 2: Extract Bright Highlights (rt.texture) -> bloomRT_A (0.5x Half-Res)
  if (bloomExtractMat.uniforms?.uExposureGain) {
    bloomExtractMat.uniforms.uExposureGain.value = player.exposureGain;
  }
  renderer.setRenderTarget(bloomRT_A);
  renderer.render(bloomExtractScene, postCam);

  // Pass 3: Horizontal 9-Tap Gaussian Blur (bloomRT_A) -> bloomRT_B (0.5x Half-Res)
  renderer.setRenderTarget(bloomRT_B);
  renderer.render(bloomBlurHScene, postCam);

  // Pass 4: Vertical 9-Tap Gaussian Blur (bloomRT_B) -> bloomRT_A (0.5x Half-Res)
  renderer.setRenderTarget(bloomRT_A);
  renderer.render(bloomBlurVScene, postCam);

  // Push GLSL Bodycam Post-Process Uniforms (null-safe for all locked + new depth/bloom uniforms!)
  const u = postMat.uniforms;
  if (u.uTime) u.uTime.value = t;
  if (u.uExposureGain) u.uExposureGain.value = player.exposureGain;
  if (u.uFlashWhiteout) u.uFlashWhiteout.value = player.flashWhiteout;
  if (u.uMudSplashBoost) u.uMudSplashBoost.value = player.mudSplashBoost;
  if (u.uSuppressionBlur) u.uSuppressionBlur.value = player.suppression;
  if (u.uWoundDesat) u.uWoundDesat.value = player.woundDesat;
  if (u.uImpactPulse) u.uImpactPulse.value = player.impactPulse;
  if (u.uVelocityVignette) u.uVelocityVignette.value = player.velocityVignette;
  if (u.uResolution?.value?.set) u.uResolution.value.set(rt.width, rt.height);
  if (u.uCameraNear) u.uCameraNear.value = camera.near;
  if (u.uCameraFar) u.uCameraFar.value = camera.far;
  if (u.uBloomStrength) u.uBloomStrength.value = player.bloomStrength;
  if (u.uAdsAlpha) u.uAdsAlpha.value = player.adsAlpha;
  if (u.uMistColor?.value?.copy) u.uMistColor.value.copy(_currentMistColor);
  if (u.uMistDensity) u.uMistDensity.value = player.mistDensity;
  if (u.uInvProjection?.value?.copy) u.uInvProjection.value.copy(camera.projectionMatrixInverse);
  if (u.uCameraMatrixWorld?.value?.copy) u.uCameraMatrixWorld.value.copy(camera.matrixWorld);
  if (u.uUseWorldMist) u.uUseWorldMist.value = 1.0;

  // Pass 5: Final Bodycam Composite (tScene + tDepth SSAO/16mm DOF/Mist + tBloom Halation + Fisheye + CA + ACES) -> Screen
  renderer.setRenderTarget(null);
  renderer.render(postScene, postCam);

  if (shouldRefreshPerf && dom.perfReadout) {
    perfReadoutInitialized = true;
    const prims = theatersData[currentTheaterId]?.primitives?.length || 0;
    dom.perfReadout.textContent = `FPS: ${fpsDisplay} | Draws: ${sceneDraws} | Prims: ${prims} | EV100: ${player.currentEV.toFixed(1)}`;
  }
}

// ============================================================================
// LIGHTWEIGHT READ-ONLY & AUTOMATED QA / REALISM EVALUATOR DEBUG HOOK
// ============================================================================
window.__P54_DEBUG = {
  getState() {
    const aiStats = aiManager?.getStats?.() || {
      enemiesAlive: 0,
      enemiesTotal: 0,
      alliesAlive: 0,
      armoredCarDestroyed: Boolean(worldInfo?.armoredCar?.destroyed),
      breachedCount: missionState.breachedCount,
    };
    return {
      theaterId: currentTheaterId,
      currentAct: player.currentAct,
      hanoiStage: missionState.hanoiStage,
      hillA1Act: missionState.hillA1Act,
      missionComplete: missionState.victoryShown,
      fps: fpsDisplay,
      drawCalls: lastSceneDraws,
      triangles: lastSceneTriangles,
      primitives: theatersData[currentTheaterId]?.primitives?.length || 0,
      pos: { x: Number(player.pos.x.toFixed(2)), y: Number(player.pos.y.toFixed(2)), z: Number(player.pos.z.toFixed(2)) },
      eyeHeight: Number(player.eyeHeight.toFixed(2)),
      yaw: Number(player.yaw.toFixed(3)),
      pitch: Number(player.pitch.toFixed(3)),
      stance: player.prone ? 'prone' : (player.crouching ? 'crouch' : 'stand'),
      prone: player.prone,
      crouching: player.crouching,
      isADS: player.isADS,
      adsAlpha: Number(player.adsAlpha.toFixed(2)),
      lean: Number(player.lean.toFixed(2)),
      weaponId: player.weaponId,
      weaponState: player.weaponState,
      ammo: player.ammo[player.weaponId] ?? 0,
      maxAmmo: player.maxAmmo[player.weaponId] ?? 0,
      grenadesLeft: player.grenadesLeft,
      health: Number(player.health.toFixed(1)),
      bleeding: Number(player.bleeding.toFixed(2)),
      isDead: player.isDead,
      currentEV: Number(player.currentEV.toFixed(2)),
      exposureGain: Number(player.exposureGain.toFixed(2)),
      flashWhiteout: Number(player.flashWhiteout.toFixed(2)),
      obstructionAlpha: Number(player.obstructionAlpha.toFixed(2)),
      acousticProfile: currentAcousticProfile,
      tntDetonated: missionState.tntDetonated,
      breachedCount: missionState.breachedCount,
      breachableWalls: (worldInfo?.breachableWalls || []).map((bw) => ({ id: bw.id, breached: Boolean(bw.breached) })),
      armoredCarDestroyed: Boolean(worldInfo?.armoredCar?.destroyed),
      aiStats,
      pointerLocked: player.pointerLocked,
      fpsActive: player.fpsActive,
      autoTour: player.autoTour,
      comfort: { ...comfort },
    };
  },
  loadTheater: (theaterId) => loadTheater(theaterId),
  jumpToAct: (actNum, triggerFx = false) => jumpToAct(actNum, triggerFx),
  setADS: (flag) => {
    player.isADS = Boolean(flag);
    return player.isADS;
  },
  setProne: (flag) => {
    player.prone = Boolean(flag);
    if (player.prone) {
      player.crouching = false;
      player.sprinting = false;
    }
    return player.prone;
  },
  setCrouch: (flag) => {
    player.crouching = Boolean(flag);
    if (player.crouching) player.prone = false;
    return player.crouching;
  },
  setLean: (dir) => {
    player.targetLean = THREE.MathUtils.clamp(Number(dir) || 0, -1, 1);
    return player.targetLean;
  },
  selectWeapon: (wId) => selectWeapon(wId),
  triggerSpecial: () => handleSpecialAction(true),
  throwGrenade: () => throwGrenade(),
  fireOnce: () => fireWeapon(),
  dismissWelcome: () => {
    dom.welcomeCard?.classList.add('hidden');
  },
};

// ============================================================================
// BOOTSTRAP: LOAD ALL 5 REAL JSON CONTRACTS & START 60 FPS DUAL-THEATER LOOP
// ============================================================================
async function boot() {
  const [hanoiRes, hillA1Res, weaponsRes, penRes, calloutsRes] = await Promise.all([
    fetch('./data/hanoi-1946-blockout.json'),
    fetch('./data/blockout-coordinates.json'),
    fetch('./data/weapons-full-campaign-1946-1954.json'),
    fetch('./data/penetration-matrix.json'),
    fetch('./data/callout-localization-vi-fr.json'),
  ]);

  if (!hanoiRes.ok || !hillA1Res.ok || !weaponsRes.ok || !penRes.ok || !calloutsRes.ok) {
    throw new Error('Không thể tải đủ 5 tệp hợp đồng JSON chiến trường & đạn đạo.');
  }

  theatersData.hanoi_1946 = await hanoiRes.json();
  theatersData.hill_a1 = await hillA1Res.json();

  const wJson = await weaponsRes.json();
  for (const w of (wJson.weapons || [])) {
    weaponSpecs[w.WeaponId] = w;
  }

  penetrationMatrix = await penRes.json();

  const cJson = await calloutsRes.json();
  for (const c of (cJson.entries || [])) calloutMap[c.loc_id] = c;
  for (const c of (cJson.campaign_extension_entries || [])) calloutMap[c.loc_id] = c;

  // Build detailed 3D first-person weapon viewmodels (Mosin, Sten, MAT-49, PPSh-41, Bom Ba Cang)
  const builtWeapons = buildDetailedWeapons(mats, weaponRig);
  weaponMeshes = builtWeapons?.meshes || {};
  mosinBoltGroup = builtWeapons?.mosinBoltGroup || null;
  if (mosinBoltGroup) mosinBoltBaseZ = mosinBoltGroup.position.z;
  muzzleOffsets = builtWeapons?.muzzleOffsets || {};

  // Allow optional ?theater=hill_a1 or ?theater=hanoi_1946 URL query param (defaults to Hanoi 1946)
  const params = new URLSearchParams(window.location.search);
  const initialTheater = params.get('theater') === 'hill_a1' ? 'hill_a1' : 'hanoi_1946';

  await loadTheater(initialTheater);
  requestAnimationFrame(animate);
}

boot().catch((err) => {
  console.error('Project 54 Boot Error:', err);
  showDiegeticHint(`Lỗi khởi chạy Project 54: ${err.message}`, 10);
});
