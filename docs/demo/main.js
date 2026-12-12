import * as THREE from './vendor/three.module.min.js';
import { createHillA1Materials } from './textures.js';
import { createBodycamPostMaterial } from './shaders.js';
import { Project54AudioEngine } from './audio.js';

// ============================================================================
// COORDINATE HELPERS: UE5 (X, Y, Z in cm) -> Three.js (X, Z, -Y in meters)
// ============================================================================
const cmToM = (v) => v / 100.0;
function uePosToThree(pos) {
  return new THREE.Vector3(pos[0] / 100.0, pos[2] / 100.0, -pos[1] / 100.0);
}

// ============================================================================
// STATE & COMFORT SETTINGS (All 5 Mandatory P0 Accessibility Controls)
// ============================================================================
const comfort = {
  overlayMode: 'raw1954',      // 'raw1954' (default, zero REC) | 'bodycam' | 'clean'
  fisheyeStrength: 0.65,       // 0.0 .. 1.0
  cameraStability: 1.0,        // 0.15 .. 1.0
  fov: 92,                     // 75 .. 110
  chromaticAberration: true,   // independent toggle
  tinnitusSafeFilter: false,   // replaces 4.2kHz ring
  subtitles: 'vi',             // 'vi' | 'both' | 'off'
};

const ACTS = {
  1: {
    label: 'HỒI 1 · HÀO XUẤT PHÁT ĐÊM 06/05/1954 (DÂN CÔNG & PHÁO SÁNG)',
    uePos: [1050, 4100, 125],
    lookTarget: [2400, 4100, 395],
    weapon: 'WPN_MosinM44',
    ambientSky: 0x1a2634,
    fogColor: 0x1c232c,
    fogDensity: 0.020,
    callout: 'LOC_VI_P0_01',
    timestamp: '1954-05-06 20:25:14 +07',
  },
  2: {
    label: 'HỒI 2 · ĐỘT PHÁ LÔ CỐT TIỀN TIÊU (SƯỜN HỐ PHÁO — MAT-49)',
    uePos: [4420, 4450, 400],
    lookTarget: [5280, 4300, 610],
    weapon: 'WPN_MAT49',
    ambientSky: 0x1d2733,
    fogColor: 0x22252b,
    fogDensity: 0.021,
    callout: 'LOC_FR_TAC_04',
    timestamp: '1954-05-06 20:29:42 +07',
  },
  3: {
    label: 'HỒI 3 · ĐỊA CHẤN 960 KG TNT & GỐC CÂY ĐA CỤT',
    uePos: [7250, 4050, 700],
    lookTarget: [8350, 4900, 920],
    weapon: 'WPN_PPSh41',
    ambientSky: 0x232426,
    fogColor: 0x2b2520,
    fogDensity: 0.020,
    callout: 'LOC_VI_P0_05',
    timestamp: '1954-05-06 20:30:02 +07',
  },
  4: {
    label: 'HỒI 4 · HẦM NGẦM TỐI ĐEN → LÓA TRẮNG BÌNH MINH ĐỈNH ĐỒI A1 (07/05/1954)',
    uePos: [11350, 4300, 1115],
    lookTarget: [13100, 4300, 1490],
    weapon: 'WPN_MosinM44',
    ambientSky: 0x8ea4b0,
    fogColor: 0x99aeb8,
    fogDensity: 0.020,
    callout: 'LOC_VI_B3_03',
    timestamp: '1954-05-07 05:18:09 +07',
  },
};

// ============================================================================
// GLOBALS
// ============================================================================
const canvas = document.getElementById('game-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0f16);
scene.fog = new THREE.FogExp2(0x161412, 0.034);

const camera = new THREE.PerspectiveCamera(comfort.fov, window.innerWidth / window.innerHeight, 0.05, 180);
scene.add(camera);

// RenderTarget + Fullscreen GLSL 1954 Raw Lens Post-Process Pass
let rt = new THREE.WebGLRenderTarget(
  Math.floor(window.innerWidth * renderer.getPixelRatio()),
  Math.floor(window.innerHeight * renderer.getPixelRatio()),
  { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGBAFormat }
);
const postScene = new THREE.Scene();
const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

const mats = createHillA1Materials();
const postMat = createBodycamPostMaterial(rt.texture, mats.lensMaskTex);
postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));

const audio = new Project54AudioEngine();

// Loaded JSON contract data
let mapData = null;
let weaponSpecs = {};
let calloutMap = {};

// Dynamic scene actors & FX
const floorBoxes = [];     // { minX, maxX, minZ, maxZ, topY } in Three.js meters
const wallColliders = [];  // { minX, maxX, minY, maxY, minZ, maxZ }
const lightingZones = [];
const allies = [];
const enemies = [];
const tracers = [];
const smokePuffs = [];
const debrisChunks = [];
let rainLines = null;
let flareLight = null;
let flareBulb = null;
let dawnSun = null;
let hemiLight = null;
let bunkerLantern = null;
let victoryFlagMesh = null;

// Player Physics, Free-Aim Deadzone & 2nd-Order Spring Recoil State
const player = {
  pos: new THREE.Vector3(10.5, 1.25, -41.0),
  yaw: -Math.PI / 2,
  pitch: 0.0,
  crouching: false,
  sprinting: false,
  lean: 0.0,
  targetLean: 0.0,
  // Free-Aim Deadzone (exact ±11° x ±8° hipfire -> ±2.2° ADS)
  aimYawDeg: 0.0,
  aimPitchDeg: 0.0,
  adsAlpha: 0.0,
  isADS: false,
  // 2nd-Order Spring-Damper Recoil (6-DOF reduced to kickZ, pitchDeg, yawDeg, rollDeg)
  recoilZ: 0, recoilZVel: 0,
  recoilPitch: 0, recoilPitchVel: 0,
  recoilYaw: 0, recoilYawVel: 0,
  recoilRoll: 0, recoilRollVel: 0,
  // Weapon state
  weaponId: 'WPN_MosinM44',
  ammo: { WPN_MosinM44: 5, WPN_MAT49: 32, WPN_PPSh41: 71 },
  maxAmmo: { WPN_MosinM44: 5, WPN_MAT49: 32, WPN_PPSh41: 71 },
  fireCooldown: 0,
  boltTimer: 0,
  magCheckAlpha: 0,
  holdingR: false,
  holdRTimer: 0,
  isFiringHeld: false,
  // Auto-Exposure EV100 simulation
  currentEV: -1.5,
  targetEV: -1.5,
  exposureGain: 1.0,
  flashWhiteout: 0.0,
  mudSplashBoost: 0.0,
  blastShake: 0.0,
  suppression: 0.0,
  // Mode
  currentAct: 1,
  autoTour: false,
  tourTimer: 0,
  bobPhase: 0,
  pointerLocked: false,
};

const keys = {};
let subtitleTimer = 0;
let hintTimer = 0;

// ============================================================================
// FIRST-PERSON 3D VIEWMODEL BUILDER (Mosin-Nagant M44, MAT-49, PPSh-41)
// ============================================================================
const weaponRig = new THREE.Group();
camera.add(weaponRig);
// Subtle chest-mounted fill light so 1954 wood stock, blued steel bolt, and hands stay crisp inside dark trenches
const weaponFillLight = new THREE.PointLight(0xaec8dc, 2.2, 3.2, 1.4);
weaponFillLight.position.set(-0.22, 0.28, -0.05);
camera.add(weaponFillLight);
const muzzleFlashLight = new THREE.PointLight(0xffb454, 0, 12, 2);
weaponRig.add(muzzleFlashLight);
const muzzleFlashMesh = new THREE.Mesh(
  new THREE.ConeGeometry(0.06, 0.22, 6),
  new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0.0 })
);
muzzleFlashMesh.rotation.x = -Math.PI / 2;
weaponRig.add(muzzleFlashMesh);

const weaponMeshes = {};
let mosinBoltGroup = null;

function buildWeaponsViewmodels() {
  // 1. Mosin-Nagant M44 (Wooden carbine stock, blued steel barrel, bolt handle, folded bayonet)
  const mosin = new THREE.Group();
  const stock = new THREE.Mesh(new THREE.BoxGeometry(0.052, 0.072, 0.72), mats.gunWood);
  stock.position.set(0, -0.02, -0.22);
  mosin.add(stock);
  const receiver = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.24, 10), mats.gunSteel);
  receiver.rotation.x = Math.PI / 2;
  receiver.position.set(0, 0.018, -0.14);
  mosin.add(receiver);
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.017, 0.62, 10), mats.gunSteel);
  barrel.rotation.x = Math.PI / 2;
  barrel.position.set(0, 0.022, -0.56);
  mosin.add(barrel);
  // Front hooded sight & rear iron sight
  const frontSight = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.026, 0.012), mats.gunSteel);
  frontSight.position.set(0, 0.042, -0.82);
  mosin.add(frontSight);
  const rearSight = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.016, 0.04), mats.gunSteel);
  rearSight.position.set(0, 0.036, -0.30);
  mosin.add(rearSight);
  // Animated Bolt Handle
  mosinBoltGroup = new THREE.Group();
  mosinBoltGroup.position.set(0.02, 0.02, -0.10);
  const boltArm = new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.06, 8), mats.gunSteel);
  boltArm.rotation.z = -Math.PI / 2;
  boltArm.position.set(0.03, 0, 0);
  const boltKnob = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 8), mats.gunSteel);
  boltKnob.position.set(0.06, 0, 0);
  mosinBoltGroup.add(boltArm, boltKnob);
  mosin.add(mosinBoltGroup);
  // Muddy left & right sleeves/hands
  const leftHand = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.068, 0.14), mats.skinMat);
  leftHand.position.set(-0.02, -0.055, -0.44);
  const leftSleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.055, 0.28, 8), mats.vietMinhCloth);
  leftSleeve.rotation.x = Math.PI / 2.2;
  leftSleeve.rotation.z = 0.25;
  leftSleeve.position.set(-0.09, -0.12, -0.26);
  const rightHand = new THREE.Mesh(new THREE.BoxGeometry(0.068, 0.075, 0.11), mats.skinMat);
  rightHand.position.set(0.015, -0.05, 0.06);
  mosin.add(leftHand, leftSleeve, rightHand);
  weaponRig.add(mosin);
  weaponMeshes.WPN_MosinM44 = mosin;

  // 2. MAT-49 (French 9mm SMG — tubular receiver, perforated shroud, vertical 32-rd mag, wire stock)
  const mat49 = new THREE.Group();
  const mBody = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.075, 0.34), mats.gunSteel);
  mBody.position.set(0, 0.0, -0.18);
  const mBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.018, 0.30, 10), mats.gunSteel);
  mBarrel.rotation.x = Math.PI / 2;
  mBarrel.position.set(0, 0.012, -0.46);
  const mMag = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.21, 0.038), mats.gunSteel);
  mMag.position.set(0, -0.12, -0.34);
  mMag.rotation.x = 0.08;
  const mSight = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.025, 0.01), mats.gunSteel);
  mSight.position.set(0, 0.036, -0.58);
  const mWireL = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.32, 6), mats.gunSteel);
  mWireL.rotation.x = Math.PI / 2; mWireL.position.set(-0.025, -0.01, 0.12);
  const mWireR = mWireL.clone(); mWireR.position.x = 0.025;
  const mHandL = leftHand.clone(); mHandL.position.set(-0.015, -0.10, -0.34);
  const mSleeveL = leftSleeve.clone(); mSleeveL.position.set(-0.09, -0.15, -0.20);
  const mHandR = rightHand.clone(); mHandR.position.set(0.01, -0.07, -0.04);
  mat49.add(mBody, mBarrel, mMag, mSight, mWireL, mWireR, mHandL, mSleeveL, mHandR);
  mat49.visible = false;
  weaponRig.add(mat49);
  weaponMeshes.WPN_MAT49 = mat49;

  // 3. PPSh-41 (Wooden stock, vented steel barrel jacket, iconic 71-round drum magazine!)
  const ppsh = new THREE.Group();
  const pStock = new THREE.Mesh(new THREE.BoxGeometry(0.056, 0.078, 0.42), mats.gunWood);
  pStock.position.set(0, -0.025, -0.06);
  const pShroud = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.025, 0.44, 10), mats.gunSteel);
  pShroud.rotation.x = Math.PI / 2;
  pShroud.position.set(0, 0.022, -0.44);
  const pDrum = new THREE.Mesh(new THREE.CylinderGeometry(0.082, 0.082, 0.045, 16), mats.gunSteel);
  pDrum.rotation.x = Math.PI / 2;
  pDrum.position.set(0, -0.08, -0.32);
  const pSight = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.026, 0.012), mats.gunSteel);
  pSight.position.set(0, 0.048, -0.63);
  const pHandL = leftHand.clone(); pHandL.position.set(-0.02, -0.09, -0.42);
  const pSleeveL = leftSleeve.clone(); pSleeveL.position.set(-0.09, -0.14, -0.24);
  const pHandR = rightHand.clone(); pHandR.position.set(0.015, -0.05, 0.05);
  ppsh.add(pStock, pShroud, pDrum, pSight, pHandL, pSleeveL, pHandR);
  ppsh.visible = false;
  weaponRig.add(ppsh);
  weaponMeshes.WPN_PPSh41 = ppsh;
}

// ============================================================================
// 3D SOLDIER BUILDER (Zero-HUD Historical Silhouette IFF!)
// ============================================================================
function createSoldierMesh(faction, roleTag = 'rifle') {
  const g = new THREE.Group();
  const isViet = faction === 'viet';
  const uniformMat = isViet ? mats.vietMinhCloth : mats.frenchUniform;

  // Legs (crouched combat stance)
  const legGeo = new THREE.CylinderGeometry(0.09, 0.08, 0.72, 7);
  const legL = new THREE.Mesh(legGeo, uniformMat); legL.position.set(-0.12, 0.36, 0);
  const legR = new THREE.Mesh(legGeo, uniformMat); legR.position.set(0.12, 0.36, 0.08);
  g.add(legL, legR);

  // Torso
  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.56, 0.25), uniformMat);
  torso.position.set(0, 0.96, 0);
  torso.castShadow = true;
  g.add(torso);

  // Authentic Historical Night-Combat IFF: White cloth cross/armband on Việt Minh backs!
  if (isViet) {
    const backCloth = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.22, 0.025), mats.whiteNightBand);
    backCloth.position.set(0, 1.02, -0.135);
    const armBand = new THREE.Mesh(new THREE.CylinderGeometry(0.082, 0.082, 0.08, 8), mats.whiteNightBand);
    armBand.position.set(-0.26, 1.05, 0);
    g.add(backCloth, armBand);
  }

  // Head
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.115, 10, 10), mats.skinMat);
  head.position.set(0, 1.38, 0);
  g.add(head);

  // Headgear Silhouette IFF: Matte wide-brim Pith Helmet vs Glossy wet rounded M1 Steel Helmet
  if (isViet) {
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.22, 0.055, 12), mats.vietMinhPith);
    brim.position.set(0, 1.43, 0);
    const crown = new THREE.Mesh(new THREE.SphereGeometry(0.145, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), mats.vietMinhPith);
    crown.position.set(0, 1.44, 0);
    g.add(brim, crown);
    // Dân công hỏa tuyến bamboo shoulder pole & supply baskets (aligned along body front-back so it fits cleanly in 150cm trench!)
    if (roleTag === 'dancong') {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.35, 6), mats.gunWood);
      pole.rotation.x = Math.PI / 2;
      pole.position.set(0.18, 1.28, 0.0);
      const basketF = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.11, 0.24, 8), mats.byTag.Sandbag_Wet);
      basketF.position.set(0.18, 0.90, 0.56);
      const basketB = basketF.clone(); basketB.position.z = -0.56;
      g.add(pole, basketF, basketB);
    }
  } else {
    const m1 = new THREE.Mesh(new THREE.SphereGeometry(0.145, 12, 10, 0, Math.PI * 2, 0, Math.PI * 0.62), mats.frenchHelmetWet);
    m1.position.set(0, 1.41, 0);
    g.add(m1);
  }

  // Rifle in hands (except dân công)
  if (roleTag !== 'dancong') {
    const gun = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.92), isViet ? mats.gunWood : mats.gunSteel);
    gun.position.set(0.14, 1.04, 0.36);
    g.add(gun);
  }

  return g;
}

// ============================================================================
// BUILD HILL A1 WORLD FROM REAL blockout-coordinates.json (155 PRIMITIVES)
// ============================================================================
function buildHillA1World(data) {
  // Huge distant red-clay hillside ground base so there is never an empty void below trenches
  const terrainBase = new THREE.Mesh(new THREE.PlaneGeometry(360, 260), mats.mudFloorMat);
  terrainBase.rotation.x = -Math.PI / 2;
  terrainBase.position.set(68, -0.2, -42.5);
  terrainBase.receiveShadow = true;
  scene.add(terrainBase);

  // Distant Muong Thanh misty mountain ridge silhouettes around Hill A1
  const ridgeMat = new THREE.MeshStandardMaterial({ color: 0x222c36, roughness: 0.98 });
  for (let i = 0; i < 16; i++) {
    const ang = (i / 16) * Math.PI * 2;
    const dist = 105 + (i % 3) * 18;
    const peak = new THREE.Mesh(new THREE.ConeGeometry(28 + (i % 4) * 10, 24 + (i % 5) * 9, 6), ridgeMat);
    peak.position.set(68 + Math.cos(ang) * dist, 8, -42.5 + Math.sin(ang) * dist);
    scene.add(peak);
  }

  // Build all 155 exact primitives from blockout-coordinates.json
  for (const p of data.primitives) {
    const sx = cmToM(p.size[0]);
    const sy = cmToM(p.size[2]); // UE Z -> Three Y
    const sz = cmToM(p.size[1]); // UE Y -> Three Z
    const pos = uePosToThree(p.pos);

    let geo;
    if (p.shape === 'cylinder') {
      geo = new THREE.CylinderGeometry(sx * 0.45, sx * 0.55, sy, 12);
    } else {
      geo = new THREE.BoxGeometry(sx, sy, sz);
    }

    const isHorizontalMud = (p.role === 'trench_floor' || p.role === 'firing_step') && p.material_tag === 'Clay_Mud';
    const baseMat = isHorizontalMud ? mats.mudFloorMat : (mats.byTag[p.material_tag] || mats.clayWallMat);
    // Clone texture repeat per primitive scale so mud/sandbags/bricks never stretch!
    const mat = baseMat.clone();
    const repX = Math.max(1, Math.round(Math.max(sx, sz) / 2.2));
    const repY = Math.max(1, Math.round(sy / 1.8));
    if (mat.map) {
      mat.map = mat.map.clone();
      mat.map.repeat.set(repX, repY);
      mat.map.needsUpdate = true;
    }
    if (mat.bumpMap) {
      mat.bumpMap = mat.bumpMap.clone();
      mat.bumpMap.repeat.set(repX, repY);
      mat.bumpMap.needsUpdate = true;
    }
    if (mat.roughnessMap) {
      mat.roughnessMap = mat.roughnessMap.clone();
      mat.roughnessMap.repeat.set(repX, repY);
      mat.roughnessMap.needsUpdate = true;
    }
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.copy(pos);
    mesh.rotation.y = -THREE.MathUtils.degToRad(p.rot_z || 0);
    mesh.castShadow = p.role !== 'trench_floor';
    mesh.receiveShadow = true;
    scene.add(mesh);

    // Register walkable floor/step surfaces for smooth gravity & ramp walking
    if (p.role === 'trench_floor' || p.role === 'firing_step' || p.role === 'bunker_floor') {
      floorBoxes.push({
        minX: pos.x - sx * 0.52,
        maxX: pos.x + sx * 0.52,
        minZ: pos.z - sz * 0.52,
        maxZ: pos.z + sz * 0.52,
        topY: pos.y + sy * 0.5,
      });
    } else if (p.role.includes('wall') || p.role.includes('bunker_') || p.role.includes('low_cover')) {
      if (!p.role.includes('roof')) {
        wallColliders.push({
          minX: pos.x - sx * 0.5, maxX: pos.x + sx * 0.5,
          minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
          minZ: pos.z - sz * 0.5, maxZ: pos.z + sz * 0.5,
        });
      }
    }

    // Add authentic bamboo X-frame barbed wire atop trench clay walls!
    if (p.role === 'trench_wall_clay' && sx > 4.0) {
      const count = Math.min(4, Math.floor(sx / 3.5));
      for (let k = 0; k < count; k++) {
        const bx = pos.x - sx * 0.35 + (k / Math.max(1, count - 1)) * sx * 0.7;
        const stakeGroup = new THREE.Group();
        const s1 = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.1, 5), mats.gunWood);
        s1.rotation.z = 0.52;
        const s2 = s1.clone(); s2.rotation.z = -0.52;
        stakeGroup.add(s1, s2);
        stakeGroup.position.set(bx, pos.y + sy * 0.5 + 0.32, pos.z);
        scene.add(stakeGroup);
      }
    }
  }

  // Register 10 lighting zones for real Sluggish Auto-Exposure EV100
  for (const lz of data.lighting_zones) {
    lightingZones.push({
      id: lz.id,
      type: lz.type,
      targetEV: lz.target_ev100,
      speedUp: lz.transition_speed_up || 1.8,
      speedDown: lz.transition_speed_down || 0.9,
      minX: cmToM(lz.bounds_min[0]), maxX: cmToM(lz.bounds_max[0]),
      minZ: -cmToM(lz.bounds_max[1]), maxZ: -cmToM(lz.bounds_min[1]),
    });
  }

  // Add authentic timber trench shoring frames along Act 1 starting trench for crisp Bodycam framing
  for (const tx of [12.4, 15.8, 19.2, 22.6]) {
    const postL = new THREE.Mesh(new THREE.BoxGeometry(0.14, 2.2, 0.14), mats.byTag.Wood_Timber);
    postL.position.set(tx, 2.3, -40.25);
    const postR = postL.clone();
    postR.position.z = -41.75;
    const beam = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.14, 1.75), mats.byTag.Wood_Timber);
    beam.position.set(tx, 3.35, -41.0);
    scene.add(postL, postR, beam);
  }

  // Lighting Setup: Monsoon Moonlight -> Sodium Parachute Flare -> Bunker Storm Lantern -> Blinding Dawn
  hemiLight = new THREE.HemisphereLight(0x88aac4, 0x453022, 1.25);
  scene.add(hemiLight);

  dawnSun = new THREE.DirectionalLight(0xa9cbe2, 1.15);
  dawnSun.position.set(165, 58, -18);
  dawnSun.castShadow = true;
  dawnSun.shadow.mapSize.set(1024, 1024);
  dawnSun.shadow.camera.left = -80;
  dawnSun.shadow.camera.right = 80;
  dawnSun.shadow.camera.top = 60;
  dawnSun.shadow.camera.bottom = -60;
  scene.add(dawnSun);

  // Act 1/2 Golden-Amber Parachute Flare (2700K) + Soft Volumetric Halo Sprite (framed right in Act 1 sky!)
  flareLight = new THREE.PointLight(0xffc778, 76, 78, 1.35);
  flareLight.position.set(34.0, 8.8, -41.0);
  scene.add(flareLight);

  flareBulb = new THREE.Group();
  const bulbMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.28, 10, 10),
    new THREE.MeshBasicMaterial({ color: 0xfff3cc })
  );
  const flareHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: mats.flareGlowTex,
      color: 0xffd794,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  flareHalo.scale.set(6.5, 6.5, 1.0);
  const chute = new THREE.Mesh(
    new THREE.SphereGeometry(1.15, 10, 6, 0, Math.PI * 2, 0, Math.PI * 0.45),
    new THREE.MeshStandardMaterial({ color: 0xe6dfd0, roughness: 0.9, side: THREE.DoubleSide })
  );
  chute.position.y = 1.6;
  flareBulb.add(bulbMesh, flareHalo, chute);
  flareBulb.position.copy(flareLight.position);
  scene.add(flareBulb);

  // Act 1 Dân Công Hỏa Tuyến Shaded Tin Kerosene Lamp (Warm intimate pool on squad & rice baskets!)
  const tinLamp = new THREE.PointLight(0xffae52, 16, 15, 1.6);
  tinLamp.position.set(14.6, 2.6, -40.9);
  scene.add(tinLamp);

  // Act 2 Pillbox interior firelight
  const pillboxGlow = new THREE.PointLight(0xff9442, 22, 18, 1.6);
  pillboxGlow.position.set(55.0, 6.2, -43.0);
  scene.add(pillboxGlow);

  // Act 4 Swinging Storm Lantern inside Dark Hầm Ngầm (2000K)
  bunkerLantern = new THREE.PointLight(0xffa64d, 24, 18, 1.6);
  bunkerLantern.position.set(106.5, 11.4, -43.0);
  scene.add(bunkerLantern);

  // Act 4 Blinding Dawn Floodlight right outside Hầm Ngầm West Doorway!
  const dawnExitFlood = new THREE.PointLight(0xe0f2fc, 150, 48, 1.3);
  dawnExitFlood.position.set(123.0, 17.5, -43.0);
  scene.add(dawnExitFlood);

  // Victory Flag planted on Hill A1 Western Crest (OBJ_ACT4_SUMMIT_FLAG)
  const flagGroup = new THREE.Group();
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.035, 3.4, 8), mats.gunWood);
  pole.position.y = 1.7;
  victoryFlagMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.45, 0.95, 10, 4), mats.flagMat);
  victoryFlagMesh.position.set(0.74, 2.85, 0);
  flagGroup.add(pole, victoryFlagMesh);
  flagGroup.position.set(131.0, 14.0, -43.0);
  scene.add(flagGroup);

  // Spawn Allied Việt Minh Squad + Dân Công Hỏa Tuyến (Positioned cleanly INSIDE trench clear width, zero wall clipping!)
  const allySpecs = [
    { name: 'Dân công hỏa tuyến', role: 'dancong', ue: [1390, 4065, 125], yaw: -Math.PI * 0.42 },
    { name: 'Tổ trưởng Tùng', role: 'rifle', ue: [1640, 4135, 125], yaw: Math.PI / 2 },
    { name: 'Bùi Xuân Lợi', role: 'rifle', ue: [2040, 4070, 125], yaw: Math.PI / 2 },
    { name: 'Đoàn Ngọc Tiến', role: 'rifle', ue: [4650, 4650, 450], yaw: Math.PI / 2 },
    { name: 'Tổ Xung Kích (Bình Minh)', role: 'rifle', ue: [12050, 4150, 1250], yaw: Math.PI / 2 },
    { name: 'Tổ Xung Kích (Đỉnh A1)', role: 'rifle', ue: [12480, 4420, 1300], yaw: Math.PI / 2 },
  ];
  for (const a of allySpecs) {
    const m = createSoldierMesh('viet', a.role);
    m.position.copy(uePosToThree(a.ue));
    m.rotation.y = a.yaw;
    scene.add(m);
    allies.push({ mesh: m, basePos: m.position.clone(), phase: Math.random() * 6 });
  }

  // Spawn French Defenders (Glossy Wet M1 Steel Helmets firing tracers!)
  const enemySpecs = [
    { id: 'FR_PILLBOX', ue: [5320, 4300, 500], yaw: Math.PI / 2, hp: 100 },
    { id: 'FR_CRATER_1', ue: [8650, 5400, 900], yaw: Math.PI * 0.65, hp: 100 },
    { id: 'FR_CRATER_2', ue: [8950, 4550, 950], yaw: Math.PI / 2, hp: 100 },
    { id: 'FR_BUNKER_1', ue: [10620, 4300, 950], yaw: Math.PI / 2, hp: 100 },
    { id: 'FR_CREST_1', ue: [12780, 4180, 1360], yaw: Math.PI / 2, hp: 100 },
    { id: 'FR_CREST_2', ue: [12980, 4580, 1400], yaw: Math.PI * 0.55, hp: 100 },
  ];
  for (const e of enemySpecs) {
    const m = createSoldierMesh('french', 'rifle');
    m.position.copy(uePosToThree(e.ue));
    m.rotation.y = e.yaw;
    scene.add(m);
    enemies.push({ ...e, mesh: m, alive: true, fireTimer: 1.5 + Math.random() * 2.5 });
  }

  // Monsoon Rain Streak Particle System
  const rainCount = 900;
  const rainPos = new Float32Array(rainCount * 6);
  for (let i = 0; i < rainCount; i++) {
    const rx = (Math.random() - 0.5) * 34;
    const ry = Math.random() * 18;
    const rz = (Math.random() - 0.5) * 34;
    rainPos[i * 6 + 0] = rx; rainPos[i * 6 + 1] = ry; rainPos[i * 6 + 2] = rz;
    rainPos[i * 6 + 3] = rx - 0.06; rainPos[i * 6 + 4] = ry - 0.52; rainPos[i * 6 + 5] = rz;
  }
  const rainGeo = new THREE.BufferGeometry();
  rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
  rainLines = new THREE.LineSegments(
    rainGeo,
    new THREE.LineBasicMaterial({ color: 0xbacbd6, transparent: true, opacity: 0.24 })
  );
  scene.add(rainLines);
}

// ============================================================================
// CALLOUT SUBTITLES & DIEGETIC HINTS
// ============================================================================
const subBox = document.getElementById('subtitle-box');
const subSpeaker = document.getElementById('subtitle-speaker');
const subVi = document.getElementById('subtitle-vi');
const subEn = document.getElementById('subtitle-en');
const diegeticHint = document.getElementById('diegetic-hint');

function showCallout(locId, duration = 4.2) {
  if (comfort.subtitles === 'off') return;
  const entry = calloutMap[locId];
  if (!entry) return;
  subSpeaker.textContent = `${entry.speaker || entry.faction} · [${locId}]`;
  subVi.textContent = entry.vi || entry.orig || '';
  subEn.textContent = comfort.subtitles === 'both' ? (entry.en || '') : '';
  subEn.style.display = comfort.subtitles === 'both' ? 'block' : 'none';
  subBox.classList.remove('hidden');
  subtitleTimer = duration;
}

function showDiegeticHint(text, duration = 2.6) {
  diegeticHint.textContent = text;
  diegeticHint.classList.remove('hidden');
  hintTimer = duration;
}

// ============================================================================
// WEAPON SWITCHING, FIRING, SPRING RECOIL & 960KG TNT BLAST
// ============================================================================
function selectWeapon(weaponId) {
  if (!weaponMeshes[weaponId]) return;
  player.weaponId = weaponId;
  for (const [id, mesh] of Object.entries(weaponMeshes)) {
    mesh.visible = id === weaponId;
  }
  const labelMap = {
    WPN_MosinM44: 'Mosin-Nagant M44 (7.62×54mmR · Kẹp 5 viên)',
    WPN_MAT49: 'MAT-49 Chiến Lợi Phẩm (9×19mm · 32 viên)',
    WPN_PPSh41: 'PPSh-41 (7.62×25mm · Băng trống 71 viên)',
  };
  showDiegeticHint(labelMap[weaponId] || weaponId, 2.2);
}

function spawnTracer(origin, dir, isPlayer) {
  const mat = new THREE.MeshBasicMaterial({ color: isPlayer ? 0xffe49e : 0xff7733 });
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.9, 5), mat);
  mesh.position.copy(origin);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  scene.add(mesh);
  tracers.push({ mesh, vel: dir.clone().normalize().multiplyScalar(isPlayer ? 85 : 55), life: 0.75, isPlayer });
}

function spawnSmokePuff(pos, scale = 0.22, dark = false) {
  const mesh = new THREE.Mesh(
    new THREE.DodecahedronGeometry(scale, 0),
    new THREE.MeshBasicMaterial({ color: dark ? 0x2c241e : 0xc6c1b8, transparent: true, opacity: 0.42 })
  );
  mesh.position.copy(pos);
  scene.add(mesh);
  smokePuffs.push({ mesh, vel: new THREE.Vector3((Math.random() - 0.5) * 0.4, 0.45 + Math.random() * 0.4, (Math.random() - 0.5) * 0.4), life: 1.4, maxLife: 1.4 });
}

function fireWeapon() {
  if (player.fireCooldown > 0 || player.boltTimer > 0) return;
  const spec = weaponSpecs[player.weaponId];
  if (player.ammo[player.weaponId] <= 0) {
    audio.playMagCheck();
    showDiegeticHint('Hết đạn! Bấm R để nạp lại', 1.8);
    player.fireCooldown = 0.25;
    return;
  }

  player.ammo[player.weaponId] -= 1;
  const rpm = spec?.RPM || (player.weaponId === 'WPN_MosinM44' ? 20 : player.weaponId === 'WPN_MAT49' ? 600 : 900);
  player.fireCooldown = player.weaponId === 'WPN_MosinM44' ? 1.05 : 60.0 / rpm;
  if (player.weaponId === 'WPN_MosinM44') player.boltTimer = 0.88;

  // Apply 2nd-Order Spring-Damper Recoil Impulse!
  const kickScale = player.weaponId === 'WPN_MosinM44' ? 1.0 : player.weaponId === 'WPN_MAT49' ? 0.42 : 0.36;
  player.recoilZVel += 1.35 * kickScale;
  player.recoilPitchVel += (125 * kickScale);
  player.recoilYawVel += ((Math.random() - 0.5) * 48 * kickScale);
  player.recoilRollVel += ((Math.random() - 0.5) * 65 * kickScale);

  // Audio 5-Layer Gunshot
  const isIndoor = player.currentEV <= -1.6;
  audio.playGunshot(player.weaponId, isIndoor);

  // Muzzle flash & Cordite Smoke
  muzzleFlashLight.intensity = player.weaponId === 'WPN_MosinM44' ? 26 : 14;
  muzzleFlashMesh.material.opacity = 0.92;
  muzzleFlashMesh.rotation.z = Math.random() * Math.PI;

  // Fire physical tracer STRICTLY along 3D muzzle forward (respecting Free-Aim Deadzone!)
  const muzzleWorld = new THREE.Vector3();
  muzzleFlashMesh.getWorldPosition(muzzleWorld);
  const aimDir = new THREE.Vector3(0, 0, -1).applyQuaternion(weaponRig.getWorldQuaternion(new THREE.Quaternion())).normalize();
  spawnTracer(muzzleWorld, aimDir, true);
  spawnSmokePuff(muzzleWorld, 0.14, false);

  // Check hit against French defenders
  const ray = new THREE.Raycaster(muzzleWorld, aimDir, 0.2, 95);
  for (const en of enemies) {
    if (!en.alive) continue;
    const hits = ray.intersectObject(en.mesh, true);
    if (hits.length > 0) {
      en.hp -= player.weaponId === 'WPN_MosinM44' ? 100 : 48;
      spawnSmokePuff(hits[0].point, 0.18, true);
      if (en.hp <= 0) {
        en.alive = false;
        en.mesh.rotation.x = Math.PI / 2;
        en.mesh.position.y -= 0.45;
        showCallout('LOC_VI_TAC_06', 2.8);
      }
      break;
    }
  }
}

function reloadWeapon() {
  audio.playMagCheck();
  player.ammo[player.weaponId] = player.maxAmmo[player.weaponId];
  showCallout('LOC_VI_TAC_09', 2.5);
  showDiegeticHint('Đã nạp đầy đạn', 1.8);
}

function throwGrenade() {
  audio.playMagCheck();
  showCallout('LOC_VI_TAC_12', 2.6);
  showDiegeticHint('Đang ném Thủ pháo OF-37...', 1.8);
  setTimeout(() => {
    audio.playDetonation(false);
    player.blastShake = Math.max(player.blastShake, 0.45);
    showCallout('LOC_FR_TAC_01', 2.6);
    const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
    const blastPos = camera.position.clone().add(forward.multiplyScalar(14));
    for (let i = 0; i < 8; i++) spawnSmokePuff(blastPos.clone().add(new THREE.Vector3((Math.random() - 0.5) * 3, Math.random() * 2, (Math.random() - 0.5) * 3)), 0.7, true);
  }, 1400);
}

function trigger960kgDetonation() {
  showCallout('LOC_VI_P0_05', 3.0);
  showDiegeticHint('⚠ KÍCH NỔ 960 KG TNT ĐƯỜNG HẦM 49M — CÚI XUỐNG!', 3.2);
  setTimeout(() => {
    audio.playDetonation(true);
    player.flashWhiteout = 0.95;
    player.mudSplashBoost = 1.0;
    player.blastShake = 1.0;
    player.suppression = 0.85;
    // Launch red-clay debris plume from FX_960KG_TNT_EPICENTER [8100, 4400, 750]
    const epi = uePosToThree([8100, 4400, 780]);
    for (let i = 0; i < 36; i++) {
      const chunk = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.18 + Math.random() * 0.35, 0),
        i % 3 === 0 ? mats.byTag.Wood_Timber : mats.byTag.Clay_Mud
      );
      chunk.position.copy(epi);
      scene.add(chunk);
      debrisChunks.push({
        mesh: chunk,
        vel: new THREE.Vector3((Math.random() - 0.5) * 14, 9 + Math.random() * 14, (Math.random() - 0.5) * 14),
        life: 3.6,
      });
    }
    for (let i = 0; i < 16; i++) {
      spawnSmokePuff(epi.clone().add(new THREE.Vector3((Math.random() - 0.5) * 6, Math.random() * 4, (Math.random() - 0.5) * 6)), 1.5, true);
    }
    setTimeout(() => showCallout('LOC_VI_B2_01', 4.0), 1600);
  }, 900);
}

// ============================================================================
// ACT TELEPORT & GUIDED DEMO TOUR
// ============================================================================
function jumpToAct(actNum, triggerDemoEffect = false) {
  const act = ACTS[actNum];
  if (!act) return;
  player.currentAct = actNum;
  player.pos.copy(uePosToThree(act.uePos));
  const target = uePosToThree(act.lookTarget);
  const dir = target.clone().sub(player.pos);
  player.yaw = Math.atan2(-dir.x, -dir.z);
  player.pitch = Math.atan2(dir.y - 1.42, Math.hypot(dir.x, dir.z));
  player.aimYawDeg = 0;
  player.aimPitchDeg = 0;
  selectWeapon(act.weapon);

  // Shift sky & fog authentically (Moonlit Night 6/5 -> Blinding Dawn 7/5 in Act 4!)
  scene.background.setHex(act.ambientSky);
  scene.fog.color.setHex(act.fogColor);
  scene.fog.density = act.fogDensity;
  dawnSun.color.setHex(actNum === 4 ? 0xe5f2fa : 0xa3c6df);
  dawnSun.intensity = actNum === 4 ? 2.55 : 1.15;
  hemiLight.intensity = actNum === 4 ? 1.75 : 1.25;
  flareLight.intensity = actNum <= 2 ? 72 : (actNum === 3 ? 48 : 4);

  // Trigger brief realistic Auto-Exposure shift when jumping into Act 4 Dawn!
  if (actNum === 4) {
    player.currentEV = -1.8;
    player.flashWhiteout = 0.55;
  }

  document.getElementById('act-indicator').textContent = act.label;
  document.getElementById('rec-timestamp').textContent = act.timestamp;
  document.querySelectorAll('.act-btn').forEach((b) => {
    b.classList.toggle('active', Number(b.dataset.act) === actNum);
  });

  showCallout(act.callout, 4.5);
  if (actNum === 3 && triggerDemoEffect) {
    trigger960kgDetonation();
  }
}

// ============================================================================
// FLOOR GROUNDING & MOVEMENT
// ============================================================================
function sampleFloorY(x, z, currentY) {
  let bestY = null;
  for (const b of floorBoxes) {
    if (x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ) {
      if (b.topY <= currentY + 0.55) { // <= 55cm step climb (fits 40cm terraces!)
        if (bestY === null || b.topY > bestY) bestY = b.topY;
      }
    }
  }
  return bestY !== null ? bestY : currentY;
}

function collidesWall(x, y, z) {
  const r = 0.30;
  for (const w of wallColliders) {
    if (y + 1.55 > w.minY && y + 0.48 < w.maxY) {
      if (x + r > w.minX && x - r < w.maxX && z + r > w.minZ && z - r < w.maxZ) {
        return true;
      }
    }
  }
  return false;
}

// ============================================================================
// INPUT & UI WIRING
// ============================================================================
const welcomeCard = document.getElementById('welcome-card');
const showcaseBar = document.getElementById('showcase-bar');
const settingsModal = document.getElementById('settings-modal');
const recOverlay = document.getElementById('bodycam-rec-overlay');

function enterFPSPlay() {
  audio.ensureStarted();
  player.autoTour = false;
  welcomeCard.classList.add('hidden');
  settingsModal.classList.add('hidden');
  canvas.requestPointerLock?.();
}

document.getElementById('btn-enter-zero-hud').addEventListener('click', enterFPSPlay);
document.getElementById('btn-play-fps').addEventListener('click', enterFPSPlay);
document.getElementById('btn-resume-play').addEventListener('click', enterFPSPlay);

document.getElementById('btn-auto-tour').addEventListener('click', () => {
  audio.ensureStarted();
  welcomeCard.classList.add('hidden');
  settingsModal.classList.add('hidden');
  player.autoTour = true;
  player.tourTimer = 0;
  jumpToAct(1, false);
  showDiegeticHint('🎥 Chế độ Xem Tự Động 4 Hồi Đồi A1 (Bấm nút Chơi Trực Tiếp để tự điều khiển)', 4.5);
});

document.getElementById('btn-detonate-tnt').addEventListener('click', () => {
  audio.ensureStarted();
  welcomeCard.classList.add('hidden');
  if (player.currentAct !== 3) jumpToAct(3, false);
  trigger960kgDetonation();
});

document.getElementById('btn-settings').addEventListener('click', () => {
  welcomeCard.classList.add('hidden');
  settingsModal.classList.toggle('hidden');
});
document.getElementById('btn-close-settings').addEventListener('click', () => settingsModal.classList.add('hidden'));

document.querySelectorAll('.act-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    audio.ensureStarted();
    player.autoTour = false;
    welcomeCard.classList.add('hidden');
    jumpToAct(Number(btn.dataset.act), Number(btn.dataset.act) === 3);
  });
});

// Settings Bindings (All 5 P0 Motion-Sickness & Accessibility Controls!)
document.getElementById('opt-overlay').addEventListener('change', (e) => {
  comfort.overlayMode = e.target.value;
  recOverlay.classList.toggle('hidden', comfort.overlayMode !== 'bodycam');
  postMat.uniforms.uGrainIntensity.value = comfort.overlayMode === 'clean' ? 0.0 : 0.036;
});
document.getElementById('opt-fisheye').addEventListener('input', (e) => {
  comfort.fisheyeStrength = Number(e.target.value) / 100.0;
  document.getElementById('val-fisheye').textContent = `${e.target.value}%`;
  postMat.uniforms.uDistortionStrength.value = comfort.fisheyeStrength;
});
document.getElementById('opt-stability').addEventListener('input', (e) => {
  comfort.cameraStability = Number(e.target.value) / 100.0;
  document.getElementById('val-stability').textContent = `${e.target.value}%`;
});
document.getElementById('opt-fov').addEventListener('input', (e) => {
  comfort.fov = Number(e.target.value);
  document.getElementById('val-fov').textContent = `${comfort.fov}°`;
  camera.fov = comfort.fov;
  camera.updateProjectionMatrix();
});
document.getElementById('opt-ca').addEventListener('change', (e) => {
  comfort.chromaticAberration = e.target.checked;
  postMat.uniforms.uChromaticScale.value = comfort.chromaticAberration ? 1.0 : 0.0;
});
document.getElementById('opt-tinnitus-safe').addEventListener('change', (e) => {
  comfort.tinnitusSafeFilter = e.target.checked;
  audio.tinnitusSafeFilter = comfort.tinnitusSafeFilter;
});
document.getElementById('opt-subtitles').addEventListener('change', (e) => {
  comfort.subtitles = e.target.value;
  if (comfort.subtitles === 'off') subBox.classList.add('hidden');
});

document.addEventListener('pointerlockchange', () => {
  player.pointerLocked = document.pointerLockElement === canvas;
  showcaseBar.classList.toggle('locked-hidden', player.pointerLocked);
  if (!player.pointerLocked && welcomeCard.classList.contains('hidden') && !player.autoTour) {
    // Allow quick settings or switching Acts when pressing ESC
  }
});

// Mouse Free-Aim Deadzone Controller (ported 1:1 from FreeAimController.cpp!)
document.addEventListener('mousemove', (e) => {
  if (!player.pointerLocked) return;
  const sens = player.isADS ? 0.065 : 0.11;
  const dYaw = -e.movementX * sens;
  const dPitch = -e.movementY * sens;

  const maxYaw = player.isADS ? 2.2 : 11.0;
  const maxPitch = player.isADS ? 1.8 : 8.0;

  let nextY = player.aimYawDeg + dYaw;
  let nextP = player.aimPitchDeg + dPitch;

  // Elliptical overflow transfers directly to torso/camera rotation
  const norm = Math.hypot(nextY / maxYaw, nextP / maxPitch);
  if (norm > 1.0) {
    const clampedY = nextY / norm;
    const clampedP = nextP / norm;
    const overY = nextY - clampedY;
    const overP = nextP - clampedP;
    player.yaw += THREE.MathUtils.degToRad(overY);
    player.pitch = THREE.MathUtils.clamp(player.pitch + THREE.MathUtils.degToRad(overP), -1.15, 1.15);
    player.aimYawDeg = clampedY;
    player.aimPitchDeg = clampedP;
  } else {
    player.aimYawDeg = nextY;
    player.aimPitchDeg = nextP;
  }
});

document.addEventListener('mousedown', (e) => {
  if (!player.pointerLocked) return;
  if (e.button === 0) {
    player.isFiringHeld = true;
    fireWeapon();
  } else if (e.button === 2) {
    player.isADS = true;
  }
});
document.addEventListener('mouseup', (e) => {
  if (e.button === 0) player.isFiringHeld = false;
  if (e.button === 2) player.isADS = false;
});
window.addEventListener('contextmenu', (e) => e.preventDefault());

document.addEventListener('keydown', (e) => {
  keys[e.code] = true;
  if (e.code === 'Digit1') selectWeapon('WPN_MosinM44');
  if (e.code === 'Digit2') selectWeapon('WPN_MAT49');
  if (e.code === 'Digit3') selectWeapon('WPN_PPSh41');
  if (e.code === 'KeyC') player.crouching = !player.crouching;
  if (e.code === 'KeyG' && player.pointerLocked) throwGrenade();
  if (e.code === 'KeyF') trigger960kgDetonation();
  if (e.code === 'KeyR' && !player.holdingR) {
    player.holdingR = true;
    player.holdRTimer = 0;
  }
});
document.addEventListener('keyup', (e) => {
  keys[e.code] = false;
  if (e.code === 'KeyR' && player.holdingR) {
    player.holdingR = false;
    if (player.holdRTimer < 0.35) {
      reloadWeapon();
    }
    player.holdRTimer = 0;
  }
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  rt.setSize(
    Math.floor(window.innerWidth * renderer.getPixelRatio()),
    Math.floor(window.innerHeight * renderer.getPixelRatio())
  );
  postMat.uniforms.uAspect.value = window.innerWidth / window.innerHeight;
});

// ============================================================================
// MAIN 60 FPS SIMULATION & RENDER LOOP
// ============================================================================
let lastTime = performance.now();
let fpsAcc = 0, fpsFrames = 0, fpsDisplay = 60;
const perfEl = document.getElementById('perf-readout');

function animate(now) {
  requestAnimationFrame(animate);
  const rawDt = Math.min((now - lastTime) / 1000.0, 0.05);
  lastTime = now;
  const t = now * 0.001;

  fpsAcc += rawDt; fpsFrames++;
  if (fpsAcc >= 0.5) {
    fpsDisplay = Math.round(fpsFrames / fpsAcc);
    fpsAcc = 0; fpsFrames = 0;
    perfEl.textContent = `FPS: ${fpsDisplay} | Primitives: ${mapData?.primitives?.length || 155} | EV100: ${player.currentEV.toFixed(1)}`;
  }

  // Auto-fire for MAT-49 / PPSh-41
  if (player.fireCooldown > 0) player.fireCooldown -= rawDt;
  if (player.boltTimer > 0) player.boltTimer = Math.max(0, player.boltTimer - rawDt);
  if (player.isFiringHeld && player.pointerLocked && player.weaponId !== 'WPN_MosinM44') {
    fireWeapon();
  }

  // Diegetic Hold-R Mag Check (>= 0.35s)
  if (player.holdingR) {
    player.holdRTimer += rawDt;
    if (player.holdRTimer >= 0.35 && player.magCheckAlpha < 0.1) {
      audio.playMagCheck();
      const rem = player.ammo[player.weaponId];
      const max = player.maxAmmo[player.weaponId];
      const desc = player.weaponId === 'WPN_MosinM44'
        ? `Kiểm tra kẹp đạn đồng: còn đúng ${rem}/${max} viên`
        : rem > max * 0.7 ? 'Băng đạn còn gần đầy (nặng tay)' : rem > max * 0.3 ? 'Băng đạn còn khoảng nửa' : 'Băng đạn rất nhẹ — sắp cạn!';
      showDiegeticHint(desc, 2.2);
    }
  }
  const targetMagCheck = (player.holdingR && player.holdRTimer >= 0.35) ? 1.0 : 0.0;
  player.magCheckAlpha += (targetMagCheck - player.magCheckAlpha) * Math.min(1, rawDt * 10);

  // Locomotion or Auto-Tour
  let moveSpeed = 0;
  if (player.autoTour) {
    player.tourTimer += rawDt;
    // Gentle cinematic patrol sway + step through Acts 1 -> 2 -> 3 -> 4 every 9 seconds
    const phaseIdx = (Math.floor(player.tourTimer / 9.5) % 4) + 1;
    if (phaseIdx !== player.currentAct) {
      jumpToAct(phaseIdx, phaseIdx === 3);
    }
    player.aimYawDeg = Math.sin(t * 0.75) * 6.5;
    player.aimPitchDeg = Math.cos(t * 0.55) * 2.4;
    if (player.currentAct === 4) {
      // Slowly advance out of Hầm Ngầm doorway into blinding dawn mist!
      const nx = Math.min(118.5, player.pos.x + rawDt * 0.55);
      player.pos.x = nx;
      player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
      moveSpeed = 0.55;
    }
  } else if (player.pointerLocked) {
    // 35% outer soft-rim continuous torso pull (Bodycam inertia)
    const maxYaw = player.isADS ? 2.2 : 11.0;
    const normR = Math.hypot(player.aimYawDeg / maxYaw, player.aimPitchDeg / (player.isADS ? 1.8 : 8.0));
    if (normR > 0.65) {
      const pull = (normR - 0.65) / 0.35;
      player.yaw += THREE.MathUtils.degToRad(player.aimYawDeg * 0.24 * pull * rawDt * 4.5);
    }

    const fwd = new THREE.Vector3(-Math.sin(player.yaw), 0, -Math.cos(player.yaw));
    const right = new THREE.Vector3(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
    const move = new THREE.Vector3();
    if (keys.KeyW) move.add(fwd);
    if (keys.KeyS) move.sub(fwd);
    if (keys.KeyD) move.add(right);
    if (keys.KeyA) move.sub(right);

    player.sprinting = Boolean(keys.ShiftLeft && keys.KeyW && !player.isADS && !player.crouching);
    const speed = player.crouching ? 1.85 : (player.sprinting ? 4.8 : 3.0);
    if (move.lengthSq() > 0) {
      move.normalize().multiplyScalar(speed * rawDt);
      const tryX = player.pos.x + move.x;
      const tryZ = player.pos.z + move.z;
      if (!collidesWall(tryX, player.pos.y, player.pos.z)) player.pos.x = tryX;
      if (!collidesWall(player.pos.x, player.pos.y, tryZ)) player.pos.z = tryZ;
      player.pos.y = sampleFloorY(player.pos.x, player.pos.z, player.pos.y);
      moveSpeed = speed;
    }
    player.targetLean = (keys.KeyE ? 1 : 0) - (keys.KeyQ ? 1 : 0);
  } else {
    // Idle living chest camera breathing before user clicks Play
    player.aimYawDeg = Math.sin(t * 0.5) * 3.5;
    player.aimPitchDeg = Math.cos(t * 0.4) * 1.4;
  }

  player.lean += (player.targetLean - player.lean) * Math.min(1, rawDt * 10);
  player.adsAlpha += ((player.isADS ? 1 : 0) - player.adsAlpha) * Math.min(1, rawDt * 11);

  // 2nd-Order Spring-Damper Procedural Recoil Integration (substepped <= 0.00833s!)
  const spec = weaponSpecs[player.weaponId];
  const k = spec?.SpringStiffness || 160;
  const c = spec?.SpringDamping || 18;
  let remDt = rawDt;
  while (remDt > 0.0001) {
    const step = Math.min(remDt, 0.008333);
    player.recoilZVel += (-k * player.recoilZ - c * player.recoilZVel) * step;
    player.recoilZ += player.recoilZVel * step;
    player.recoilPitchVel += (-k * player.recoilPitch - c * player.recoilPitchVel) * step;
    player.recoilPitch += player.recoilPitchVel * step;
    player.recoilYawVel += (-k * player.recoilYaw - c * player.recoilYawVel) * step;
    player.recoilYaw += player.recoilYawVel * step;
    player.recoilRollVel += (-k * player.recoilRoll - c * player.recoilRollVel) * step;
    player.recoilRoll += player.recoilRollVel * step;
    remDt -= step;
  }

  // Bodycam Harness Height (142cm Hipfire -> 165cm ADS -> 105cm Crouch) + Perlin-like Bob
  player.bobPhase += rawDt * (moveSpeed > 0.2 ? (player.sprinting ? 11.5 : 7.8) : 1.7);
  const bobAmp = (moveSpeed > 0.2 ? (player.sprinting ? 0.042 : 0.022) : 0.006) * comfort.cameraStability;
  const bobY = Math.sin(player.bobPhase) * bobAmp + Math.sin(player.bobPhase * 2.13) * bobAmp * 0.35;
  const bobX = Math.cos(player.bobPhase * 0.5) * bobAmp * 0.7;
  const blastJolt = player.blastShake * comfort.cameraStability;

  const baseHeight = player.crouching ? 1.05 : THREE.MathUtils.lerp(1.42, 1.65, player.adsAlpha);
  const rightVec = new THREE.Vector3(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
  camera.position.copy(player.pos)
    .add(new THREE.Vector3(0, baseHeight + bobY + (Math.random() - 0.5) * blastJolt * 0.14, 0))
    .add(rightVec.multiplyScalar(player.lean * 0.28 + bobX + 0.06 * (1 - player.adsAlpha)));

  const camEuler = new THREE.Euler(
    player.pitch + THREE.MathUtils.degToRad(player.recoilPitch * 0.18 * comfort.cameraStability) + (Math.random() - 0.5) * blastJolt * 0.08,
    player.yaw + THREE.MathUtils.degToRad(player.recoilYaw * 0.12 * comfort.cameraStability),
    -player.lean * THREE.MathUtils.degToRad(20) + Math.sin(player.bobPhase * 0.5) * bobAmp * 0.65,
    'YXZ'
  );
  camera.quaternion.setFromEuler(camEuler);

  // Position 3D First-Person Weapon Viewmodel with Free-Aim + Recoil + Mag Check Tilt
  const hipX = 0.20, hipY = -0.22, hipZ = -0.18;
  const adsX = 0.0, adsY = -0.045, adsZ = -0.08;
  weaponRig.position.set(
    THREE.MathUtils.lerp(hipX, adsX, player.adsAlpha) - player.magCheckAlpha * 0.08,
    THREE.MathUtils.lerp(hipY, adsY, player.adsAlpha) + player.magCheckAlpha * 0.04,
    THREE.MathUtils.lerp(hipZ, adsZ, player.adsAlpha) + player.recoilZ * 0.055
  );
  weaponRig.rotation.set(
    THREE.MathUtils.degToRad(player.aimPitchDeg + player.recoilPitch * 0.45) + player.magCheckAlpha * 0.35,
    THREE.MathUtils.degToRad(player.aimYawDeg + player.recoilYaw * 0.45) + player.magCheckAlpha * 0.55,
    THREE.MathUtils.degToRad(player.recoilRoll * 0.4) - player.magCheckAlpha * 0.65
  );

  // Mosin Bolt-Cycle Visual Animation
  if (mosinBoltGroup) {
    const bp = player.boltTimer > 0 ? Math.sin((player.boltTimer / 0.88) * Math.PI) : 0;
    mosinBoltGroup.rotation.z = bp * 1.15;
    mosinBoltGroup.position.z = -0.10 + bp * 0.08;
  }

  // Update Muzzle Flash decay
  muzzleFlashLight.intensity *= Math.pow(0.0005, rawDt);
  muzzleFlashMesh.material.opacity *= Math.pow(0.0002, rawDt);
  muzzleFlashMesh.position.set(0, 0.024, player.weaponId === 'WPN_MosinM44' ? -0.92 : -0.68);
  muzzleFlashLight.position.copy(muzzleFlashMesh.position);

  // Sluggish Auto-Exposure EV100 based on real lighting_zones!
  let zoneEV = player.currentAct === 4 ? 4.5 : -0.5;
  for (const lz of lightingZones) {
    if (player.pos.x >= lz.minX && player.pos.x <= lz.maxX && player.pos.z >= lz.minZ && player.pos.z <= lz.maxZ) {
      zoneEV = lz.targetEV;
      break;
    }
  }
  const prevEV = player.currentEV;
  const adaptRate = zoneEV > player.currentEV ? 1.8 : 0.9; // Sluggish Bodycam eye adaptation!
  player.currentEV += (zoneEV - player.currentEV) * Math.min(1, rawDt * adaptRate);
  // Sudden transition from dark bunker (-1.8) to blinding dawn (+5.0) spikes whiteout glare!
  const evDelta = zoneEV - prevEV;
  if (evDelta > 3.0) {
    player.flashWhiteout = Math.min(0.85, player.flashWhiteout + evDelta * 0.14 * rawDt * 8);
  }
  // Map currentEV lag into exposure gain (overexposed while adapting upward, dark while adapting downward)
  const lagDiff = zoneEV - player.currentEV;
  player.exposureGain = THREE.MathUtils.clamp(1.0 + lagDiff * 0.16, 0.58, 1.85);

  // Decay FX
  player.flashWhiteout = Math.max(0, player.flashWhiteout - rawDt * 0.95);
  player.mudSplashBoost = Math.max(0, player.mudSplashBoost - rawDt * 0.14);
  player.blastShake = Math.max(0, player.blastShake - rawDt * 0.65);
  player.suppression = Math.max(0, player.suppression - rawDt * 0.28);

  // Animate Swaying Parachute Flare, Flickering Bunker Lantern, Flag & Rain
  if (flareLight && flareBulb) {
    const fx = 34.0 + Math.sin(t * 0.7) * 1.1;
    const fy = 8.8 + Math.cos(t * 0.5) * 0.35;
    flareLight.position.set(fx, fy, -41.0);
    flareBulb.position.copy(flareLight.position);
    if (player.currentAct <= 2) flareLight.intensity = 76 + Math.sin(t * 23) * 8;
  }
  if (bunkerLantern) {
    bunkerLantern.intensity = 16 + Math.sin(t * 11) * 3.5 + Math.cos(t * 17) * 2.0;
  }
  if (victoryFlagMesh) {
    const attr = victoryFlagMesh.geometry.attributes.position;
    for (let i = 0; i < attr.count; i++) {
      const vx = attr.getX(i);
      attr.setZ(i, Math.sin(vx * 3.5 - t * 5.2) * 0.08 * (vx + 0.75));
    }
    attr.needsUpdate = true;
  }
  if (rainLines) {
    rainLines.position.set(player.pos.x, player.pos.y, player.pos.z);
    const posArr = rainLines.geometry.attributes.position.array;
    for (let i = 0; i < posArr.length; i += 6) {
      posArr[i + 1] -= rawDt * 18.0;
      posArr[i + 4] -= rawDt * 18.0;
      if (posArr[i + 1] < -1.0) {
        posArr[i + 1] += 18.0;
        posArr[i + 4] += 18.0;
      }
    }
    rainLines.geometry.attributes.position.needsUpdate = true;
  }

  // Living breathing animation on Allied Việt Minh & French Defenders firing tracers
  for (const a of allies) {
    a.mesh.position.y = a.basePos.y + Math.sin(t * 2.2 + a.phase) * 0.025;
  }
  for (const en of enemies) {
    if (!en.alive) continue;
    const dist = en.mesh.position.distanceTo(player.pos);
    en.fireTimer -= rawDt;
    if (dist < 36 && en.fireTimer <= 0) {
      en.fireTimer = 2.0 + Math.random() * 2.4;
      const from = en.mesh.position.clone().add(new THREE.Vector3(0, 1.25, 0));
      const toPlayer = camera.position.clone().sub(from).normalize();
      // Intentional humanized initial near-miss spread (Bodycam near-miss terror!)
      toPlayer.x += (Math.random() - 0.5) * 0.14;
      toPlayer.y += (Math.random() - 0.5) * 0.09;
      toPlayer.z += (Math.random() - 0.5) * 0.14;
      spawnTracer(from, toPlayer, false);
      if (dist < 28 && player.pointerLocked) {
        audio.playSupersonicWhiz();
        player.suppression = Math.min(1, player.suppression + 0.32);
      }
    }
  }

  // Update Tracers, Smoke, Debris
  for (let i = tracers.length - 1; i >= 0; i--) {
    const tr = tracers[i];
    tr.mesh.position.addScaledVector(tr.vel, rawDt);
    tr.life -= rawDt;
    if (tr.life <= 0) { scene.remove(tr.mesh); tracers.splice(i, 1); }
  }
  for (let i = smokePuffs.length - 1; i >= 0; i--) {
    const sp = smokePuffs[i];
    sp.mesh.position.addScaledVector(sp.vel, rawDt);
    sp.mesh.scale.addScalar(rawDt * 1.1);
    sp.life -= rawDt;
    sp.mesh.material.opacity = Math.max(0, (sp.life / sp.maxLife) * 0.40);
    if (sp.life <= 0) { scene.remove(sp.mesh); smokePuffs.splice(i, 1); }
  }
  for (let i = debrisChunks.length - 1; i >= 0; i--) {
    const db = debrisChunks[i];
    db.vel.y -= 9.8 * rawDt;
    db.mesh.position.addScaledVector(db.vel, rawDt);
    db.mesh.rotation.x += rawDt * 4;
    db.mesh.rotation.y += rawDt * 3;
    db.life -= rawDt;
    if (db.life <= 0) { scene.remove(db.mesh); debrisChunks.splice(i, 1); }
  }

  // Subtitle & Hint timers
  if (subtitleTimer > 0) {
    subtitleTimer -= rawDt;
    if (subtitleTimer <= 0) subBox.classList.add('hidden');
  }
  if (hintTimer > 0) {
    hintTimer -= rawDt;
    if (hintTimer <= 0) diegeticHint.classList.add('hidden');
  }

  // Update Bodycam 1954 GLSL Post-Process Uniforms
  postMat.uniforms.uTime.value = t;
  postMat.uniforms.uExposureGain.value = player.exposureGain;
  postMat.uniforms.uFlashWhiteout.value = player.flashWhiteout;
  postMat.uniforms.uMudSplashBoost.value = player.mudSplashBoost;
  postMat.uniforms.uSuppressionBlur.value = player.suppression;

  // Two-pass Render: 3D Scene -> WebGLRenderTarget -> Fullscreen Bodycam 1954 Raw Lens GLSL
  renderer.setRenderTarget(rt);
  renderer.render(scene, camera);
  renderer.setRenderTarget(null);
  renderer.render(postScene, postCam);
}

// ============================================================================
// BOOTSTRAP: LOAD REAL PROJECT 54 JSON CONTRACTS & START 60 FPS RENDER
// ============================================================================
async function boot() {
  const [blockoutRes, weaponsRes, calloutsRes] = await Promise.all([
    fetch('./data/blockout-coordinates.json'),
    fetch('./data/weapons-1954-hill-a1.json'),
    fetch('./data/callout-localization-vi-fr.json'),
  ]);
  mapData = await blockoutRes.json();
  const wJson = await weaponsRes.json();
  for (const w of (wJson.weapons || [])) weaponSpecs[w.WeaponId] = w;
  const cJson = await calloutsRes.json();
  for (const c of (cJson.entries || [])) calloutMap[c.loc_id] = c;

  buildWeaponsViewmodels();
  buildHillA1World(mapData);
  jumpToAct(1, false);
  requestAnimationFrame(animate);
}

boot().catch((err) => {
  console.error('Project 54 Boot Error:', err);
  showDiegeticHint(`Lỗi tải dữ liệu Đồi A1: ${err.message}`, 10);
});
