import * as THREE from './vendor/three.module.min.js';

// ============================================================================
// PROJECT 54 — PHOTOREALISTIC 3D WORLD, SOLDIER & 1P VIEWMODEL BUILDER
// Supports Dual Theaters: 'hill_a1' (1954 Dien Bien Phu) & 'hanoi_1946' (CQB)
// Zero blocky flat cubes · InstancedMesh 60 FPS optimization · Zero CDN deps
// ============================================================================

const cmToM = (v) => v / 100.0;

// Locked Coordinate Contract: UE5 (X, Y, Z in cm) -> Three.js (X, Z, -Y in meters)
export function uePosToThree(pos) {
  return new THREE.Vector3(pos[0] / 100.0, pos[2] / 100.0, -pos[1] / 100.0);
}

function seededRand(seed) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

// Lightweight dependency-free BufferGeometry merger (position + normal + uv)
function mergeGeometriesSimple(geometries) {
  if (!geometries || geometries.length === 0) return new THREE.BufferGeometry();
  const parts = [];
  let totalVerts = 0;

  for (const raw of geometries) {
    if (!raw || !raw.attributes?.position) continue;
    const g = raw.index ? raw.toNonIndexed() : raw.clone();
    if (!g.attributes.normal) g.computeVertexNormals();
    const pos = g.attributes.position;
    const norm = g.attributes.normal;
    let uv = g.attributes.uv;
    if (!uv) {
      uv = new THREE.BufferAttribute(new Float32Array(pos.count * 2), 2);
    }
    totalVerts += pos.count;
    parts.push({ g, pos, norm, uv, count: pos.count });
  }

  const outPos = new Float32Array(totalVerts * 3);
  const outNorm = new Float32Array(totalVerts * 3);
  const outUv = new Float32Array(totalVerts * 2);

  let offset = 0;
  for (const p of parts) {
    outPos.set(p.pos.array, offset * 3);
    outNorm.set(p.norm.array, offset * 3);
    outUv.set(p.uv.array, offset * 2);
    offset += p.count;
    p.g.dispose();
  }

  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.BufferAttribute(outPos, 3));
  merged.setAttribute('normal', new THREE.BufferAttribute(outNorm, 3));
  merged.setAttribute('uv', new THREE.BufferAttribute(outUv, 2));
  return merged;
}

const _mergeMat4 = new THREE.Matrix4();
const _mergePos = new THREE.Vector3();
const _mergeQuat = new THREE.Quaternion();
const _mergeEuler = new THREE.Euler();
const _mergeScale = new THREE.Vector3();

// Bake local transform into geometry & merge same-material sub-parts into 1 draw call per material
function addMergedMaterialParts(parent, specs) {
  const buckets = new Map();
  for (let i = 0; i < specs.length; i++) {
    const s = specs[i];
    if (!s || !s.geo || !s.mat) continue;
    const g = s.geo;
    if (s.pos || s.rot || s.scale) {
      _mergePos.set(s.pos ? s.pos[0] : 0, s.pos ? s.pos[1] : 0, s.pos ? s.pos[2] : 0);
      _mergeEuler.set(s.rot ? s.rot[0] : 0, s.rot ? s.rot[1] : 0, s.rot ? s.rot[2] : 0, 'XYZ');
      _mergeQuat.setFromEuler(_mergeEuler);
      _mergeScale.set(s.scale ? s.scale[0] : 1, s.scale ? s.scale[1] : 1, s.scale ? s.scale[2] : 1);
      _mergeMat4.compose(_mergePos, _mergeQuat, _mergeScale);
      g.applyMatrix4(_mergeMat4);
    }
    let entry = buckets.get(s.mat);
    if (!entry) {
      entry = { mat: s.mat, geos: [], castShadow: false, receiveShadow: false };
      buckets.set(s.mat, entry);
    }
    entry.geos.push(g);
    if (s.castShadow) entry.castShadow = true;
    if (s.receiveShadow !== false) entry.receiveShadow = true;
  }

  const meshes = [];
  for (const entry of buckets.values()) {
    const mergedGeo = entry.geos.length === 1 ? entry.geos[0] : mergeGeometriesSimple(entry.geos);
    if (entry.geos.length > 1) {
      for (const g of entry.geos) g.dispose();
    }
    const m = new THREE.Mesh(mergedGeo, entry.mat);
    m.castShadow = entry.castShadow;
    m.receiveShadow = entry.receiveShadow;
    parent.add(m);
    meshes.push(m);
  }
  return meshes;
}

// Static world geometry batcher: collapses ~155 static primitives + dressing into 1 draw call per (material, shadow)
function createStaticWorldBatcher(centerX, centerZ) {
  const buckets = new Map();
  let nextMatKey = 1;
  const matIds = new WeakMap();

  function getMatKey(mat) {
    let id = matIds.get(mat);
    if (!id) {
      id = nextMatKey++;
      matIds.set(mat, id);
    }
    return id;
  }

  return {
    addGeo(geo, mat, worldMatrix, castShadow = false, receiveShadow = true) {
      if (!geo || !mat) return;
      const g = geo.clone();
      if (worldMatrix) g.applyMatrix4(worldMatrix);
      // Shift vertices relative to theater center so committed Mesh stays at (centerX, 0, centerZ) for shadow culling!
      g.translate(-centerX, 0, -centerZ);
      const key = `${getMatKey(mat)}_${castShadow ? 1 : 0}_${receiveShadow ? 1 : 0}`;
      let b = buckets.get(key);
      if (!b) {
        b = { mat, castShadow, receiveShadow, geos: [] };
        buckets.set(key, b);
      }
      b.geos.push(g);
    },
    addBoxTransform(geo, mat, px, py, pz, rotY = 0, castShadow = false, receiveShadow = true) {
      _mergePos.set(px, py, pz);
      _mergeEuler.set(0, rotY, 0, 'XYZ');
      _mergeQuat.setFromEuler(_mergeEuler);
      _mergeScale.set(1, 1, 1);
      _mergeMat4.compose(_mergePos, _mergeQuat, _mergeScale);
      this.addGeo(geo, mat, _mergeMat4, castShadow, receiveShadow);
      geo.dispose();
    },
    addGroup(group, forceCastShadow = null) {
      if (!group) return;
      group.updateMatrixWorld(true);
      group.traverse((child) => {
        if (child.isMesh && !child.isSprite && child.geometry && child.material && !Array.isArray(child.material)) {
          const cast = forceCastShadow !== null ? forceCastShadow : Boolean(child.castShadow);
          this.addGeo(child.geometry, child.material, child.matrixWorld, cast, child.receiveShadow !== false);
          child.geometry.dispose();
        }
      });
    },
    commit(worldGroup) {
      for (const b of buckets.values()) {
        if (!b.geos.length) continue;
        const merged = b.geos.length === 1 ? b.geos[0] : mergeGeometriesSimple(b.geos);
        if (b.geos.length > 1) {
          for (const g of b.geos) g.dispose();
        }
        const mesh = new THREE.Mesh(merged, b.mat);
        mesh.position.set(centerX, 0, centerZ);
        mesh.castShadow = b.castShadow;
        mesh.receiveShadow = b.receiveShadow;
        worldGroup.add(mesh);
      }
      buckets.clear();
    },
  };
}

// World-space box UV projection so ALL primitives share the same PBR materials
// without cloning textures or stretching bricks/mud/planks!
function applyWorldScaleBoxUVs(geo, sx, sy, sz, tileMeters = 2.0) {
  const pos = geo.attributes.position;
  const norm = geo.attributes.normal;
  const uv = geo.attributes.uv;
  if (!pos || !norm || !uv) return geo;

  const inv = 1.0 / Math.max(0.25, tileMeters);
  for (let i = 0; i < pos.count; i++) {
    const px = pos.getX(i);
    const py = pos.getY(i);
    const pz = pos.getZ(i);
    const nx = Math.abs(norm.getX(i));
    const ny = Math.abs(norm.getY(i));
    if (ny > 0.5) {
      uv.setXY(i, (px + sx * 0.5) * inv, (pz + sz * 0.5) * inv);
    } else if (nx > 0.5) {
      uv.setXY(i, (pz + sz * 0.5) * inv, (py + sy * 0.5) * inv);
    } else {
      uv.setXY(i, (px + sx * 0.5) * inv, (py + sy * 0.5) * inv);
    }
  }
  uv.needsUpdate = true;
  return geo;
}

// ============================================================================
// PROCEDURAL SCULPTED GEOMETRY LIBRARY (InstancedMesh-Ready, Zero Blockiness!)
// ============================================================================

// 1. Organically sculpted 10x7 burlap sandbag with cloth wrinkles, tied pinched ear-ends & flattened settled contact (2x faster 60 FPS mesh!)
function createPillowedSandbagGeometry() {
  const geo = new THREE.SphereGeometry(0.32, 10, 7);
  const pos = geo.attributes.position;
  const uv = geo.attributes.uv;
  for (let i = 0; i < pos.count; i++) {
    const ox = pos.getX(i);
    const oy = pos.getY(i);
    const oz = pos.getZ(i);
    const len = Math.hypot(ox, oy, oz) || 1.0;
    const nx = ox / len;
    const ny = oy / len;
    const nz = oz / len;
    const absX = Math.abs(nx);

    // Heavy settled soil-filled sack (~0.57m long x 0.165m tall x 0.29m deep) with flattened top/bottom contact faces!
    const sx = Math.sign(nx) * Math.pow(absX, 0.70) * 0.288;
    let sz = Math.sign(nz) * Math.pow(Math.abs(nz), 0.72) * 0.148;
    // Lower exponent on |ny| creates flat settled contact faces instead of round hotdog-bun cylinders
    let sy = Math.sign(ny) * Math.pow(Math.abs(ny), 0.56) * 0.086;
    if (ny < 0) {
      sy *= 0.80; // Flattened heavy base pressed into stack below
      sz *= 1.05; // Gravity belly spread along bottom rim
    } else {
      // Gentle central settling slump where upper bag rests on top
      sy -= 0.008 * Math.max(0.0, 1.0 - absX * absX * 1.4) * (1.0 - nz * nz * 0.6);
    }

    // Tied burlap cord pinch near |nx| ~ 0.78 + subtle flared tied corner "ears" at extreme tips
    const neckPinch = Math.exp(-Math.pow((absX - 0.78) / 0.14, 2.0));
    const endTaper = Math.max(0.0, (absX - 0.66) / 0.34);
    const earFlare = Math.max(0.0, (absX - 0.86) / 0.14) * Math.abs(nz) * 0.022;
    let finalY = sy * (1.0 - endTaper * 0.36 - neckPinch * 0.12);
    let finalZ = sz * (1.0 - endTaper * 0.26 - neckPinch * 0.10) + Math.sign(nz) * earFlare;

    // Asymmetric cloth fold wrinkles + stitched burlap side-seam ridge (eliminates smooth loaf appearance!)
    const sideSeam = Math.exp(-Math.pow(ny * 5.5, 2.0)) * 0.0065;
    const wrinkle =
      0.0075 * Math.sin(nx * 11.5 + nz * 7.2) +
      0.0052 * Math.cos(nx * 17.4 - ny * 8.6 + 0.7) +
      0.0042 * Math.sin(nz * 15.2 + nx * 6.4 - 0.5);
    const asymSlump = 0.0055 * Math.sin(nx * 4.2 + 0.9) * (1.0 - absX * 0.4);

    finalY += wrinkle * 0.75 + asymSlump;
    finalZ += (wrinkle * 0.55 + sideSeam) * (nz >= 0 ? 1 : -1);

    pos.setXYZ(i, sx, finalY, finalZ);
    if (uv) {
      // Crisp 3.2x UV scaling paired with 2x2 hessian_230 reveals true tactile woven jute grain up close!
      uv.setXY(i, (sx + 0.30) * 3.2, (finalZ + 0.16) * 3.2 + (finalY + 0.09) * 2.0);
    }
  }
  geo.computeVertexNormals();

  // Gentle hemisphere bounce normal wrap so tight burlap wrinkles hold contrast without crushing to #000000
  const norm = geo.attributes.normal;
  for (let i = 0; i < norm.count; i++) {
    const nX = norm.getX(i);
    const nY = norm.getY(i) * 0.86 + 0.16;
    const nZ = norm.getZ(i);
    const inv = 1.0 / (Math.hypot(nX, nY, nZ) || 1.0);
    norm.setXYZ(i, nX * inv, nY * inv, nZ * inv);
  }
  norm.needsUpdate = true;
  if (uv) uv.needsUpdate = true;
  return geo;
}

// 1b. Hanoi 1946 Colonial Shophouse Vertical Pilaster (breaks facade repetition into authentic 4.5-5.5m nha ong bays!)
function createColonialPilasterGeometry() {
  const parts = [];
  const shaft = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.36, 5.58, 0.24), 0.36, 5.58, 0.24, 2.0);
  shaft.translate(0, 2.79, 0);
  parts.push(shaft);

  const plinth = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.46, 0.54, 0.30), 0.46, 0.54, 0.30, 1.8);
  plinth.translate(0, 0.27, 0);
  parts.push(plinth);

  const midBelt = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.46, 0.24, 0.30), 0.46, 0.24, 0.30, 1.8);
  midBelt.translate(0, 2.72, 0);
  parts.push(midBelt);

  const capital = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.48, 0.28, 0.32), 0.48, 0.28, 0.32, 1.8);
  capital.translate(0, 5.44, 0);
  parts.push(capital);

  const merged = mergeGeometriesSimple(parts);
  for (const g of parts) g.dispose();
  return merged;
}

// 2. Slatted Wooden Trench Duckboard (2 stringers + 5 worn cross-planks)
function createDuckboardGeometry() {
  const pieces = [];
  const runnerL = new THREE.BoxGeometry(1.48, 0.045, 0.075);
  runnerL.translate(0, 0.022, -0.30);
  pieces.push(runnerL);
  const runnerR = new THREE.BoxGeometry(1.48, 0.045, 0.075);
  runnerR.translate(0, 0.022, 0.30);
  pieces.push(runnerR);

  for (let i = 0; i < 6; i++) {
    const slat = new THREE.BoxGeometry(0.19, 0.032, 0.86);
    const sx = -0.60 + i * 0.24;
    const tilt = ((i % 3) - 1) * 0.025;
    slat.rotateY(tilt);
    slat.translate(sx, 0.056, ((i % 2) - 0.5) * 0.025);
    pieces.push(slat);
  }
  return mergeGeometriesSimple(pieces);
}

// 3. Crooked Gnarled Bark Shoring Log (unit height = 1.0m, scaled per instance)
function createCrookedLogGeometry() {
  const geo = new THREE.CylinderGeometry(0.078, 0.098, 1.0, 7, 5);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const bendX = Math.sin((y + 0.5) * Math.PI) * 0.036;
    const bendZ = Math.cos((y + 0.5) * Math.PI * 1.4) * 0.022;
    const knot = 1.0 + 0.09 * Math.sin(y * 14.0 + Math.atan2(z, x) * 3.0);
    pos.setXYZ(i, x * knot + bendX, y, z * knot + bendZ);
  }
  geo.computeVertexNormals();
  return geo;
}

// 4. Barbed-Wire Timber X-Stake
function createBarbedWireStakeGeometry() {
  const s1 = new THREE.CylinderGeometry(0.028, 0.036, 1.08, 6);
  s1.rotateZ(0.50);
  const s2 = new THREE.CylinderGeometry(0.028, 0.036, 1.08, 6);
  s2.rotateZ(-0.50);
  const cross = new THREE.CylinderGeometry(0.022, 0.024, 0.85, 5);
  cross.rotateX(Math.PI / 2);
  cross.translate(0, 0.05, 0);
  return mergeGeometriesSimple([s1, s2, cross]);
}

// 5. Twisted Rusty Concertina Barbed-Wire Coil
function createWireCoilGeometry() {
  const parts = [];
  for (let i = 0; i < 3; i++) {
    const ring = new THREE.TorusGeometry(0.32, 0.013, 5, 14);
    ring.rotateY(i * 0.42);
    ring.rotateX(0.35 - i * 0.28);
    ring.translate((i - 1) * 0.24, 0, (i % 2) * 0.06);
    parts.push(ring);
  }
  return mergeGeometriesSimple(parts);
}

// 6. Organic Irregular Wet Rainwater Puddle Disc
function createOrganicPuddleGeometry() {
  const geo = new THREE.CircleGeometry(1.0, 18);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 1; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    const ang = Math.atan2(z, x);
    const rScale = 0.78 + 0.16 * Math.sin(ang * 3.0 + 0.5) + 0.11 * Math.cos(ang * 5.0 - 0.8);
    pos.setXYZ(i, x * rScale, 0, z * rScale);
  }
  geo.computeVertexNormals();
  return geo;
}

// 7. Military Wooden Ammo Crate with Lid & Corner Ribs
function createAmmoCrateGeometry() {
  const body = new THREE.BoxGeometry(0.72, 0.36, 0.42);
  body.translate(0, 0.18, 0);
  const lid = new THREE.BoxGeometry(0.76, 0.055, 0.46);
  lid.translate(0, 0.385, 0);
  const cleatL = new THREE.BoxGeometry(0.07, 0.37, 0.45);
  cleatL.translate(-0.31, 0.185, 0);
  const cleatR = new THREE.BoxGeometry(0.07, 0.37, 0.45);
  cleatR.translate(0.31, 0.185, 0);
  return mergeGeometriesSimple([body, lid, cleatL, cleatR]);
}

// 8. Sculpted Blasted Red-Clay Berm / Mud Mound (Never a flat cube!)
function createOrganicMudMoundGeometry(sx, sy, sz, seed) {
  const geo = new THREE.BoxGeometry(sx, sy, sz, 5, 3, 5);
  const pos = geo.attributes.position;
  const rnd = seededRand(seed);
  const phaseA = rnd() * 6.28;
  const phaseB = rnd() * 6.28;

  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);

    const nx = x / Math.max(0.01, sx * 0.5);
    const ny = THREE.MathUtils.clamp((y + sy * 0.5) / Math.max(0.01, sy), 0.0, 1.0); // 0 bottom -> 1 top
    const nz = z / Math.max(0.01, sz * 0.5);

    // Natural angle of repose: wider base, gently sloped & rounded earthen crown
    const taper = 1.06 - ny * 0.28;
    const crownDrop = (nx * nx * 0.14 + nz * nz * 0.14) * sy * Math.pow(ny, 1.4);
    const lump = Math.sin(nx * 3.4 + phaseA) * Math.cos(nz * 3.1 + phaseB) * 0.08 * ny;

    x *= taper;
    z *= taper;
    y = y - crownDrop + lump;
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return applyWorldScaleBoxUVs(geo, sx, sy, sz, 2.0);
}

// Shared deterministic world-space trench parapet crest height wave (keeps grass, clods & sandbags 100% planted — ZERO floating!)
function sampleTrenchCrestWave(wx, wz) {
  return (
    Math.sin(wx * 0.85 + wz * 0.78 + 1.35) * 0.14 +
    Math.cos(wx * 2.15 - wz * 1.95 + 2.70) * 0.11 +
    Math.sin(wx * 4.35 + wz * 3.85 + 0.65) * 0.065
  );
}

// 9. Sculpted Organic Trench Clay Wall (Heavy multi-octave slumped parapet crest & jagged hand-dug earth contour!)
function createOrganicTrenchWallGeometry(sx, sy, sz, seed, worldX = 0, worldZ = 0) {
  const segX = Math.min(28, Math.max(4, Math.round(sx * 1.9)));
  const segY = 5;
  const segZ = Math.min(12, Math.max(2, Math.round(sz * 1.5)));
  const geo = new THREE.BoxGeometry(sx, sy, sz, segX, segY, segZ);
  const pos = geo.attributes.position;
  const rnd = seededRand(seed);
  const p2 = rnd() * 12.0;
  const p3 = rnd() * 12.0;
  const alongX = sx >= sz;

  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);

    const wx = x + worldX;
    const wz = z + worldZ;
    const ny = THREE.MathUtils.clamp((y + sy * 0.5) / Math.max(0.01, sy), 0.0, 1.0); // 0 bottom -> 1 top

    // Keep base firmly embedded in floor (ny < 0.06), heavily erode upper rim & faces!
    const groundLock = THREE.MathUtils.smoothstep(ny, 0.05, 0.22);

    // Multi-octave parapet crest erosion (+/-0.28..0.32m, exact shared world-space wave so lip scatter never floats!)
    if (ny > 0.52) {
      const crestT = Math.pow((ny - 0.52) / 0.48, 1.15);
      const crestWave = sampleTrenchCrestWave(wx, wz);
      // Slight rounded earthen crown drop along outer edges so lips look rain-slumped, never razor-cut
      const crossFrac = alongX
        ? Math.abs(z) / Math.max(0.05, sz * 0.5)
        : Math.abs(x) / Math.max(0.05, sx * 0.5);
      const edgeSlump = -0.055 * crossFrac * crossFrac * crestT;
      y += (crestWave + edgeSlump) * crestT;
    }

    // Irregular wet-clay bank undulation + subtle top earth-slump overhang (capped so trench lane stays walkable!)
    const bankWave =
      Math.sin(wx * 1.15 + wz * 1.10 + y * 1.85 + p2) * 0.068 +
      Math.cos(wx * 2.45 - wz * 2.25 + y * 3.10 + p3) * 0.036;
    const slumpOverhang = Math.sin(ny * Math.PI) * 0.035 + (ny > 0.78 ? (ny - 0.78) * 0.16 : 0.0);
    const latDisp = THREE.MathUtils.clamp(bankWave, -0.092, 0.092) * groundLock;

    if (alongX) {
      z += latDisp + Math.sign(z || 1) * slumpOverhang * 0.42 * groundLock;
    } else {
      x += latDisp + Math.sign(x || 1) * slumpOverhang * 0.42 * groundLock;
    }
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return applyWorldScaleBoxUVs(geo, sx, sy, sz, 2.1);
}

// 10. Irregular Chipped Brick / Masonry Rubble & Mud Clod Chunk (InstancedMesh-ready!)
function createRubbleChunkGeometry() {
  const geo = new THREE.DodecahedronGeometry(0.115, 0);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const n = Math.sin(x * 23.1 + z * 19.7) * 0.24 + Math.cos(y * 27.3 - x * 14.5) * 0.16;
    x *= 1.18 + n;
    z *= 0.92 - n * 0.6;
    // Flatten underside so rubble & mud clods rest heavily on cobbles/floors instead of rolling like spheres
    y = y < 0 ? y * 0.46 : y * (0.72 + n * 0.5);
    pos.setXYZ(i, x, y + 0.048, z);
  }
  geo.computeVertexNormals();
  return geo;
}

// 11. War-Torn Splintered Timber Plank & Roof Tile Debris Shard (InstancedMesh-ready!)
function createSplinteredPlankGeometry() {
  const geo = new THREE.BoxGeometry(0.68, 0.028, 0.135, 4, 1, 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    // Jagged broken splinter tips at both +/-X ends + subtle monsoon warpage
    const endMask = Math.max(0, (Math.abs(x) - 0.18) / 0.16);
    if (endMask > 0.01) {
      x += Math.sign(x) * Math.sin(z * 42.0 + (x > 0 ? 1.2 : 3.7)) * 0.085 * endMask;
      z *= 1.0 - endMask * 0.26;
    }
    y += Math.sin(x * 5.2 + z * 8.0) * 0.008;
    pos.setXYZ(i, x, y + 0.016, z);
  }
  geo.computeVertexNormals();
  return geo;
}

// 12. 3-Card Crossed Organic Wet Grass / Scrub Weed Tuft (reads 3D from every Bodycam angle!)
function createCrossedGrassTuftGeometry() {
  const cards = [];
  for (let i = 0; i < 3; i++) {
    const plane = new THREE.PlaneGeometry(0.42, 0.36, 1, 2);
    const pPos = plane.attributes.position;
    for (let v = 0; v < pPos.count; v++) {
      const py = pPos.getY(v);
      const tTop = THREE.MathUtils.clamp((py + 0.18) / 0.36, 0, 1);
      // Gentle drooping curve near top of blades so scrub reads heavy & rain-soaked
      pPos.setZ(v, tTop * tTop * 0.075);
      pPos.setY(v, py + 0.16);
    }
    plane.rotateY((i * Math.PI) / 3 + 0.22);
    plane.computeVertexNormals();
    cards.push(plane);
  }
  const merged = mergeGeometriesSimple(cards);
  for (const g of cards) g.dispose();
  return merged;
}

// Helper: Populate InstancedMesh cleanly from transform array
function createInstancedFromTransforms(geo, mat, transforms, castShadow = true, receiveShadow = true) {
  if (!transforms.length) return null;
  const inst = new THREE.InstancedMesh(geo, mat, transforms.length);
  inst.castShadow = castShadow;
  inst.receiveShadow = receiveShadow;
  const dummy = new THREE.Object3D();
  const col = new THREE.Color();

  for (let i = 0; i < transforms.length; i++) {
    const t = transforms[i];
    dummy.position.set(t.x, t.y, t.z);
    dummy.rotation.set(t.rx || 0, t.ry || 0, t.rz || 0);
    dummy.scale.set(t.sx ?? 1, t.sy ?? 1, t.sz ?? 1);
    dummy.updateMatrix();
    inst.setMatrixAt(i, dummy.matrix);
    if (t.tint !== undefined) {
      col.setHex(t.tint);
      inst.setColorAt(i, col);
    }
  }
  inst.instanceMatrix.needsUpdate = true;
  if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
  return inst;
}

// Helper: Scatter tightly-interlocked staggered pillowed sandbags over any rectangular cover footprint
function packSandbagsIntoBox(bagList, cx, cy, cz, sx, sy, sz, rotY, rnd) {
  const cosR = Math.cos(rotY);
  const sinR = Math.sin(rotY);
  const bagLen = 0.54;
  const bagH = 0.148;
  const bagDepth = 0.27;

  const alongX = sx >= sz;
  const mainLen = alongX ? sx : sz;
  const crossLen = alongX ? sz : sx;

  const rows = Math.max(2, Math.min(9, Math.round(sy / bagH)));
  const cols = Math.max(1, Math.min(26, Math.round(mainLen / (bagLen * 0.90))));
  const depthCourses = Math.max(1, Math.min(3, Math.round(crossLen / (bagDepth * 0.92))));

  // Warm earthy khaki-burlap & dusty clay tint palette (prevents dark charcoal sandbag slabs in Act 4 dawn!)
  const tintsAll = [0xd8c8ac, 0xc7b392, 0xb29c7d, 0x9c8568, 0x8e775d, 0xbcab8d, 0xe0d2b8];
  const tintsMudBase = [0x9e876a, 0x8d765c, 0xaf9a7c, 0x9c8468, 0xb7a386];
  const tintsMid = [0xc7b392, 0xb29c7d, 0xbcab8d, 0xa28b6e, 0xd8c8ac, 0x967e63];
  const tintsTop = [0xd8c8ac, 0xe2d4ba, 0xc7b392, 0xbcab8d, 0xb29c7d, 0xa28b6e];

  for (let r = 0; r < rows; r++) {
    const localY = -sy * 0.5 + (r + 0.5) * (sy / rows);
    const stagger = (r % 2) * (bagLen * 0.42);
    const rowPalette = r === 0 ? tintsMudBase : (r >= rows - 2 ? tintsTop : tintsMid);
    for (let d = 0; d < depthCourses; d++) {
      const dFrac = depthCourses === 1 ? 0 : (d / (depthCourses - 1) - 0.5) * Math.max(0.06, crossLen - bagDepth * 0.82);
      for (let c = 0; c < cols; c++) {
        const span = Math.max(0.05, mainLen - bagLen * 0.52);
        let mPos = cols === 1 ? 0 : -span * 0.5 + (c / (cols - 1)) * span;
        mPos += (r % 2 === 1 ? 0.13 : -0.13) * (cols > 1 ? 1 : 0);
        if (Math.abs(mPos) > mainLen * 0.52) continue;

        const lx = (alongX ? mPos : dFrac) + (rnd() - 0.5) * 0.044;
        const lz = (alongX ? dFrac : mPos) + (rnd() - 0.5) * 0.044;
        const wx = cx + lx * cosR + lz * sinR;
        const wz = cz - lx * sinR + lz * cosR;
        const wy = cy + localY + (rnd() - 0.5) * 0.016;

        const baseYaw = rotY + (alongX ? 0 : Math.PI * 0.5);
        const palette = rnd() > 0.25 ? rowPalette : tintsAll;
        bagList.push({
          x: wx,
          y: wy,
          z: wz,
          rx: (rnd() - 0.5) * 0.20,
          ry: baseYaw + (rnd() - 0.5) * 0.36 + stagger * 0.02,
          rz: (rnd() - 0.5) * 0.20,
          sx: 0.86 + rnd() * 0.30,
          sy: 0.88 + rnd() * 0.24,
          sz: 0.86 + rnd() * 0.30,
          tint: palette[Math.floor(rnd() * palette.length)],
        });
      }
    }
  }
}

// ============================================================================
// SCULPTED ORGANIC 3D INFANTRY SOLDIER BUILDER (Hunched Combat Silhouettes!)
// Zero raw sphere/cylinder mannequins · Grounded contact shadow · Merged draws
// ============================================================================

function createSculptedTunicGeometry() {
  // Tailored 1946-1954 military field tunic profile: flared skirt -> belted waist -> chest -> sloped shoulders -> collar
  const profile = [
    new THREE.Vector2(0.001, -0.11),
    new THREE.Vector2(0.188, -0.10), // Flared tunic skirt hem
    new THREE.Vector2(0.178, -0.02),
    new THREE.Vector2(0.152,  0.07), // Waist belt cinch
    new THREE.Vector2(0.168,  0.18),
    new THREE.Vector2(0.188,  0.34), // Broad chest & ribcage
    new THREE.Vector2(0.194,  0.44), // Muscular upper back / deltoid line
    new THREE.Vector2(0.152,  0.50), // Sloped military shoulder cap
    new THREE.Vector2(0.095,  0.54), // Tunic collar base
    new THREE.Vector2(0.082,  0.59), // Stand-up folded military collar rim
    new THREE.Vector2(0.001,  0.59),
  ];
  const geo = new THREE.LatheGeometry(profile, 18);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const ang = Math.atan2(z, x);

    // Anatomical elliptical torso cross-section (wider shoulders/chest, flatter front-to-back)
    const upperT = THREE.MathUtils.clamp((y - 0.08) / 0.40, 0, 1);
    const widthScale = 1.12 + upperT * 0.16;
    const depthScale = 0.76 - upperT * 0.04;
    x *= widthScale;
    z *= depthScale;

    // Slight natural forward chest arch + upper back curve
    if (y > 0.16 && y < 0.50) {
      z += Math.sin(((y - 0.16) / 0.34) * Math.PI) * 0.018 * (z >= 0 ? 1.0 : -0.6);
    }

    // Organic heavy cotton tunic folds, belt bunching & diagonal shoulder drape creases
    const beltBunch = Math.exp(-Math.pow((y - 0.09) / 0.07, 2.0)) * 0.011 * Math.cos(ang * 7.0 + 0.5);
    const clothFold =
      (0.009 * Math.sin(ang * 5.0 + y * 9.5) + 0.006 * Math.cos(ang * 3.0 - y * 14.0)) *
      (y > 0.52 ? 0.25 : 1.0);
    const skirtPleat = y < 0.05 ? 0.010 * Math.sin(ang * 6.0) * (1.0 - (y + 0.11) / 0.16) : 0.0;

    const rScale = 1.0 + beltBunch + clothFold + skirtPleat;
    pos.setXYZ(i, x * rScale, y, z * rScale);
  }
  geo.computeVertexNormals();
  return geo;
}

function createSculptedTrouserSegment(rTop, rBot, height, foldAmp = 0.012) {
  const geo = new THREE.CylinderGeometry(rTop, rBot, height, 12, 6);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const ang = Math.atan2(z, x);
    const ny = (y + height * 0.5) / Math.max(0.01, height);
    // Baggy pleated combat trouser drape (fuller mid-thigh & knee fold, cinched at hem)
    const bagginess = 1.0 + Math.sin(ny * Math.PI) * 0.10;
    const pleat = 1.0 + foldAmp * (Math.sin(ang * 4.0 + y * 16.0) * 6.5 + Math.cos(ang * 6.0 - y * 11.0) * 4.0);
    pos.setXYZ(i, x * bagginess * pleat * 0.96, y, z * bagginess * pleat * 1.04);
  }
  geo.computeVertexNormals();
  return geo;
}

function createSculptedPutteeShinGeometry() {
  // Wrapped spiral canvas puttee shin tapering cleanly into combat boot collar
  const geo = new THREE.CylinderGeometry(0.072, 0.054, 0.34, 12, 8);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const ang = Math.atan2(z, x);
    // Spiral puttee wrap ridges + anatomical calf swell
    const ny = (y + 0.17) / 0.34;
    const calfSwell = 1.0 + Math.exp(-Math.pow((ny - 0.66) / 0.24, 2.0)) * 0.12;
    const spiralWrap = 1.0 + 0.032 * Math.sin(y * 78.0 + ang * 1.0);
    pos.setXYZ(i, x * calfSwell * spiralWrap * 0.95, y, z * calfSwell * spiralWrap * 1.05);
  }
  geo.computeVertexNormals();
  return geo;
}

function createSculptedHeadGeometry() {
  // Anatomically contoured combat soldier head: tapered jaw & chin, sculpted brow recess & cheekbones (ZERO smooth ball!)
  const geo = new THREE.SphereGeometry(0.106, 16, 12);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const len = Math.hypot(x, y, z) || 1.0;
    const nx = x / len;
    const ny = y / len;
    const nz = z / len;

    // Narrow temple sides, slightly elongated vertical cranium-to-jaw proportion
    x *= 0.86;
    y *= 1.12;
    z *= 0.96;

    // Tapered masculine jaw & sculpted chin along lower face (ny < -0.15)
    if (ny < -0.10) {
      const jawT = THREE.MathUtils.clamp((-ny - 0.10) / 0.85, 0, 1);
      x *= 1.0 - jawT * 0.34;
      if (nz > 0.1) {
        z += jawT * nz * 0.016; // Forward chin & jawbone definition
        y -= jawT * 0.008;
      } else {
        z *= 1.0 - jawT * 0.20; // Tucked occipital neck underside
      }
    }

    // Recessed shadowed brow / eye-socket plane & pronounced brow ridge under helmet brim
    if (nz > 0.45 && ny > -0.05 && ny < 0.32) {
      const eyeMask = Math.exp(-Math.pow((ny - 0.08) / 0.11, 2.0)) * Math.exp(-Math.pow((Math.abs(nx) - 0.32) / 0.26, 2.0));
      z -= eyeMask * 0.014;
      const browRidge = Math.exp(-Math.pow((ny - 0.24) / 0.08, 2.0)) * Math.max(0, 1.0 - Math.abs(nx) * 1.2);
      z += browRidge * 0.011;
    }

    // Subtle zygomatic cheekbone planes
    if (nz > 0.25 && ny > -0.22 && ny < 0.04) {
      const cheekMask = Math.exp(-Math.pow((Math.abs(nx) - 0.56) / 0.22, 2.0));
      x += Math.sign(x) * cheekMask * 0.007;
      z += cheekMask * 0.006;
    }

    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return geo;
}

function createCurvedRucksackSashGeometry() {
  // Curved knotted dusty-cream muslin night-IFF sash conforming cleanly over the curved rucksack flap
  const curve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.118, 0.335, -0.182),
    new THREE.Vector3(-0.042, 0.315, -0.214),
    new THREE.Vector3( 0.042, 0.292, -0.216),
    new THREE.Vector3( 0.102, 0.268, -0.194),
    new THREE.Vector3( 0.114, 0.205, -0.198),
  ]);
  const tube = new THREE.TubeGeometry(curve, 14, 0.016, 6, false);
  // Flatten tube slightly into a woven cloth ribbon
  const p = tube.attributes.position;
  for (let i = 0; i < p.count; i++) {
    p.setZ(i, p.getZ(i) * 0.99);
  }
  tube.computeVertexNormals();
  return tube;
}

export function createArticulatedSoldier(mats, faction, roleTag = 'rifle') {
  const group = new THREE.Group();
  const isViet = faction === 'viet';
  const isDanCong = roleTag === 'dancong';
  const uniformMat = isViet ? mats.vietMinhCloth : mats.frenchUniform;
  const leatherMat = mats.bootLeatherMat || mats.gunWalnut;
  const gearCanvasMat = mats.sandbagMat;
  const scarfMat = isViet ? (mats.vietMinhCuffMat || uniformMat) : gearCanvasMat;

  // --- SOFT GROUNDING CONTACT SHADOW DISC (Anchors soldier boots solidly to wet mud/cobbles!) ---
  if (mats.contactShadowMat) {
    const shadowDisc = new THREE.Mesh(new THREE.CircleGeometry(0.42, 14), mats.contactShadowMat);
    shadowDisc.rotation.x = -Math.PI / 2;
    shadowDisc.position.set(0, 0.016, 0.03);
    shadowDisc.castShadow = false;
    shadowDisc.receiveShadow = false;
    group.add(shadowDisc);
  }

  // --- BENT-KNEE PLEATED TROUSERS, WRAPPED PUTTEES & MUDDY COMBAT BOOTS (Pivoted at hips y = 0.76m) ---
  function buildLeg(side) {
    const leg = new THREE.Group();
    // Staggered grounded combat footing (left foot forward, right braced back!)
    const footZ = side < 0 ? 0.045 : -0.035;
    leg.position.set(side * 0.118, 0.76, footZ);
    if (side > 0) leg.rotation.y = 0.14;

    addMergedMaterialParts(leg, [
      // Baggy creased upper thigh pitched forward into natural bent-knee crouch readiness
      { geo: createSculptedTrouserSegment(0.094, 0.078, 0.36, 0.014), mat: uniformMat, pos: [0, -0.16, 0.038], rot: [-0.22, 0, side * -0.03], castShadow: false },
      // Creased folded trouser knee pad
      { geo: new THREE.SphereGeometry(0.076, 10, 7), mat: uniformMat, pos: [0, -0.34, 0.074], scale: [0.94, 0.90, 1.12], castShadow: false },
      // Tightly wrapped spiral canvas puttee shin (merges into uniformMat -> 2 draws per leg!)
      { geo: createSculptedPutteeShinGeometry(), mat: uniformMat, pos: [0, -0.51, 0.032], rot: [0.22, 0, 0], castShadow: false },
      // Heavy muddy combat leather boot ankle collar, toe box & thick treaded sole resting cleanly at y = 0
      { geo: new THREE.CylinderGeometry(0.062, 0.068, 0.11, 9), mat: leatherMat, pos: [0, -0.68, -0.006], castShadow: false },
      { geo: new THREE.CapsuleGeometry(0.052, 0.11, 5, 9), mat: leatherMat, pos: [0, -0.725, 0.058], rot: [Math.PI / 2, 0, 0], scale: [1.02, 1.0, 0.68], castShadow: false },
      { geo: new THREE.BoxGeometry(0.106, 0.026, 0.23), mat: leatherMat, pos: [0, -0.746, 0.042], castShadow: false },
    ]);

    return leg;
  }

  const legL = buildLeg(-1);
  const legR = buildLeg(1);
  if (isDanCong) {
    // Heavier weight-shifted stride carrying loaded bamboo supply baskets
    legL.rotation.x = -0.18;
    legL.position.z = 0.065;
    legR.rotation.x = 0.16;
    legR.position.z = -0.050;
  } else {
    // Grounded subtle knee flexion for every rifleman/SMG soldier
    legL.rotation.x = -0.08;
    legR.rotation.x = 0.09;
  }
  group.add(legL, legR);

  // --- SCULPTED HUNCHED MILITARY TUNIC TORSO & FIELD WEBBING (Pivoted at waist y = 0.77m) ---
  const torso = new THREE.Group();
  torso.position.set(0, 0.77, 0.015);
  torso.rotation.x = isDanCong ? 0.26 : 0.22;
  torso.rotation.y = isDanCong ? 0.0 : -0.08;
  if (isDanCong) torso.rotation.z = -0.05;

  const pouchMat = isViet ? gearCanvasMat : leatherMat;
  const torsoParts = [
    // Organically lofted/creased military tunic with flared skirt, belted waist, sloped shoulders & thick scarf collar (1 uniformMat draw!)
    { geo: createSculptedTunicGeometry(), mat: uniformMat, pos: [0, 0.0, 0], castShadow: true },
    { geo: new THREE.BoxGeometry(0.042, 0.44, 0.016), mat: uniformMat, pos: [0, 0.28, 0.136], castShadow: false },
    { geo: new THREE.TorusGeometry(0.092, 0.030, 6, 12), mat: uniformMat, pos: [0, 0.56, 0.014], rot: [Math.PI / 2 + 0.14, 0, 0], scale: [1.06, 0.94, 0.92], castShadow: false },
    // Heavy canvas/leather waist belt + buckle + webbing + rear rucksack (1 pouchMat draw!)
    { geo: new THREE.CylinderGeometry(0.168, 0.172, 0.056, 14), mat: pouchMat, pos: [0, 0.085, 0], scale: [1.15, 1.0, 0.78], castShadow: false },
    { geo: new THREE.BoxGeometry(0.054, 0.060, 0.020), mat: pouchMat, pos: [0, 0.085, 0.135], castShadow: false },
    { geo: new THREE.TorusGeometry(0.245, 0.017, 5, 14), mat: pouchMat, pos: [0, 0.29, 0.0], rot: [0.10, 0.28, 0.62], scale: [0.88, 1.14, 0.64], castShadow: false },
    { geo: new THREE.CapsuleGeometry(0.112, 0.17, 6, 10), mat: pouchMat, pos: [0, 0.29, -0.155], scale: [1.26, 1.02, 0.54], castShadow: false },
    { geo: new THREE.BoxGeometry(0.235, 0.075, 0.095), mat: pouchMat, pos: [0, 0.37, -0.168], rot: [0.16, 0, 0], castShadow: false },
  ];

  // Twin authentic rectangular front chest/waist ammo pouches (merges cleanly into pouchMat!)
  for (const side of [-1, 1]) {
    torsoParts.push(
      { geo: new THREE.BoxGeometry(0.082, 0.115, 0.048), mat: pouchMat, pos: [side * 0.095, 0.135, 0.142], rot: [0.05, side * -0.16, 0], castShadow: false },
      { geo: new THREE.BoxGeometry(0.086, 0.032, 0.054), mat: pouchMat, pos: [side * 0.095, 0.188, 0.145], rot: [0.10, side * -0.16, 0], castShadow: false }
    );
  }

  if (isViet) {
    // Authentic 1946-1954 Night-Combat Friendly IFF: Curved knotted dusty-cream muslin sash conforming snugly over pack!
    torsoParts.push(
      { geo: createCurvedRucksackSashGeometry(), mat: mats.whiteNightBand, castShadow: false },
      { geo: new THREE.SphereGeometry(0.022, 7, 5), mat: mats.whiteNightBand, pos: [0.102, 0.268, -0.196], scale: [1.1, 0.85, 0.72], castShadow: false }
    );
  } else {
    // French CEFEO rolled shelter-half bedroll strapped atop rucksack
    torsoParts.push({
      geo: new THREE.CylinderGeometry(0.052, 0.050, 0.34, 10),
      mat: uniformMat,
      pos: [0, 0.445, -0.152],
      rot: [0, 0, Math.PI / 2],
      castShadow: false,
    });
  }

  addMergedMaterialParts(torso, torsoParts);
  group.add(torso);

  // --- SCULPTED HEAD & DEEPER SHADOWED HISTORICAL HEADGEAR (Tucked cleanly into collar, 2 merged draws!) ---
  const head = new THREE.Group();
  head.position.set(0, 1.325, isDanCong ? 0.135 : 0.118);
  head.rotation.x = isDanCong ? 0.05 : -0.10; // Eyes gaze intently forward under helmet brow while torso hunches!

  const headParts = [
    // Compact tucked neck + anatomically sculpted head (tapered jaw, cheekbones, recessed dark brow) + nose & ears
    { geo: new THREE.CylinderGeometry(0.054, 0.066, 0.072, 9), mat: mats.skinMat, pos: [0, -0.025, -0.008], castShadow: false },
    { geo: createSculptedHeadGeometry(), mat: mats.skinMat, pos: [0, 0.075, 0.004], castShadow: false },
    { geo: new THREE.ConeGeometry(0.015, 0.036, 5), mat: mats.skinMat, pos: [0, 0.070, 0.102], rot: [Math.PI / 2 + 0.14, 0, 0], castShadow: false },
    { geo: new THREE.SphereGeometry(0.016, 6, 5), mat: mats.skinMat, pos: [-0.088, 0.074, -0.005], scale: [0.45, 1.35, 0.85], castShadow: false },
    { geo: new THREE.SphereGeometry(0.016, 6, 5), mat: mats.skinMat, pos: [ 0.088, 0.074, -0.005], scale: [0.45, 1.35, 0.85], castShadow: false },
  ];

  if (isViet) {
    // Deeper shadowed Viet Minh Pith Helmet (Mu Coi) + cloth scrim band + chinstrap + foliage sprigs (1 merged vietMinhPith draw!)
    const pithProfile = [
      new THREE.Vector2(0.001, 0.150),
      new THREE.Vector2(0.064, 0.142),
      new THREE.Vector2(0.118, 0.106),
      new THREE.Vector2(0.136, 0.046),
      new THREE.Vector2(0.162, 0.022),
      new THREE.Vector2(0.214, 0.002),
      new THREE.Vector2(0.222, -0.014),
      new THREE.Vector2(0.134, 0.004),
    ];
    headParts.push(
      { geo: new THREE.LatheGeometry(pithProfile, 16), mat: mats.vietMinhPith, pos: [0, 0.096, -0.004], rot: [0.08, 0, 0], scale: [0.97, 1.0, 1.10], castShadow: true },
      { geo: new THREE.TorusGeometry(0.138, 0.015, 6, 14), mat: mats.vietMinhPith, pos: [0, 0.134, -0.002], rot: [Math.PI / 2 + 0.08, 0, 0], scale: [0.96, 1.08, 0.9], castShadow: false },
      { geo: new THREE.TorusGeometry(0.094, 0.007, 5, 12, Math.PI), mat: mats.vietMinhPith, pos: [0, 0.054, 0.020], rot: [0.24, 0, Math.PI], castShadow: false }
    );

    for (let i = 0; i < 5; i++) {
      const ang = -1.1 + i * 0.56;
      headParts.push({
        geo: new THREE.ConeGeometry(0.036, 0.125, 4),
        mat: mats.vietMinhPith,
        pos: [Math.sin(ang) * 0.152, 0.144 + (i % 2) * 0.016, Math.cos(ang) * 0.156],
        rot: [0.58, ang, (i % 2 === 0 ? 1 : -1) * 0.44],
        scale: [1.0, 1.0, 0.22],
        castShadow: false,
      });
    }
  } else {
    // Deeper shadowed rain-wet French M1 Steel Helmet + scrim strap + chinstrap (1 merged frenchHelmetWet draw!)
    const m1Profile = [
      new THREE.Vector2(0.001, 0.144),
      new THREE.Vector2(0.072, 0.136),
      new THREE.Vector2(0.124, 0.096),
      new THREE.Vector2(0.140, 0.030),
      new THREE.Vector2(0.148, -0.018),
      new THREE.Vector2(0.162, -0.030),
      new THREE.Vector2(0.134, -0.024),
    ];
    headParts.push(
      { geo: new THREE.LatheGeometry(m1Profile, 16), mat: mats.frenchHelmetWet, pos: [0, 0.098, -0.002], rot: [0.06, 0, 0], scale: [0.97, 1.0, 1.08], castShadow: true },
      { geo: new THREE.TorusGeometry(0.142, 0.009, 5, 14), mat: mats.frenchHelmetWet, pos: [0, 0.122, -0.002], rot: [Math.PI / 2 + 0.06, 0, 0], scale: [0.96, 1.06, 1.0], castShadow: false },
      { geo: new THREE.TorusGeometry(0.098, 0.008, 5, 12, Math.PI), mat: mats.frenchHelmetWet, pos: [0, 0.054, 0.022], rot: [0.20, 0, Math.PI], castShadow: false }
    );
  }

  addMergedMaterialParts(head, headParts);
  group.add(head);

  // --- WIDER SLOPED SHOULDERS & CREASED BENT-ELBOW ARMS (Aligned cleanly with hunched torso!) ---
  function buildArm(side) {
    const arm = new THREE.Group();
    const shoulderZ = side < 0 ? 0.095 : 0.065; // Asymmetric shoulder twist matching hunched rifle grip
    arm.position.set(side * 0.238, 1.245, shoulderZ);

    const isLeft = side < 0;
    const armParts = [
      // Broad sloped military deltoid shoulder cap
      { geo: new THREE.SphereGeometry(0.074, 9, 7), mat: uniformMat, scale: [1.08, 0.94, 1.02], castShadow: false },
      // Creased upper tunic sleeve angled down & forward toward hunched ribcage
      { geo: createSculptedTrouserSegment(0.064, 0.056, 0.27, 0.011), mat: uniformMat, pos: [side * -0.01, -0.135, 0.045], rot: [-0.36, 0, side * 0.12], castShadow: false },
      // Wrinkled elbow bend fold
      { geo: new THREE.SphereGeometry(0.056, 8, 6), mat: uniformMat, pos: [side * -0.028, -0.245, 0.105], castShadow: false },
      // Bent forearm reaching cleanly across chest to cradle rifle forend (L) / trigger wrist (R)
      { geo: createSculptedTrouserSegment(0.054, 0.044, 0.26, 0.010), mat: uniformMat, pos: [isLeft ? 0.085 : -0.075, -0.235, isLeft ? 0.255 : 0.215], rot: [-Math.PI * 0.44, isLeft ? 0.44 : -0.34, side * 0.18], castShadow: false },
      // Sculpted weathered gripping hand
      { geo: new THREE.CapsuleGeometry(0.036, 0.044, 5, 8), mat: mats.skinMat, pos: [isLeft ? 0.155 : -0.118, -0.228, isLeft ? 0.375 : 0.315], rot: [Math.PI * 0.46, isLeft ? 0.35 : -0.25, 0], scale: [0.88, 1.0, 0.76], castShadow: false },
    ];

    // Dusty-cream night-ID cloth armband on left upper sleeve for Viet Minh
    if (isViet && isLeft) {
      armParts.push({
        geo: new THREE.CylinderGeometry(0.066, 0.063, 0.074, 10),
        mat: mats.whiteNightBand,
        pos: [0.01, -0.135, 0.045],
        rot: [-0.36, 0, -0.12],
        castShadow: false,
      });
    }

    addMergedMaterialParts(arm, armParts);
    return arm;
  }

  const armL = buildArm(-1);
  const armR = buildArm(1);
  if (isDanCong) {
    armR.rotation.x = -0.48;
    armL.rotation.x = 0.16;
  }
  group.add(armL, armR);

  // --- DETAILED 3RD-PERSON RIFLE OR DAN CONG SUPPLY POLE (Aligned to hunched combat stance!) ---
  const gun = new THREE.Group();
  const muzzleLocal = new THREE.Vector3(0.09, 1.07, 1.08);

  if (isDanCong) {
    // Dan Cong Hoa Tuyen: bamboo shoulder pole + twin woven supply baskets
    const poleParts = [
      { geo: new THREE.CylinderGeometry(0.020, 0.023, 1.52, 7), mat: mats.gunWalnut, pos: [0.20, 1.32, 0.08], rot: [Math.PI / 2 + 0.06, 0, 0], castShadow: false },
    ];
    for (const dirZ of [-0.62, 0.62]) {
      poleParts.push(
        { geo: new THREE.CylinderGeometry(0.005, 0.005, 0.38, 4), mat: mats.sandbagMat, pos: [0.20, 1.12, 0.08 + dirZ - 0.08], rot: [0.22, 0, 0], castShadow: false },
        { geo: new THREE.CylinderGeometry(0.005, 0.005, 0.38, 4), mat: mats.sandbagMat, pos: [0.20, 1.12, 0.08 + dirZ + 0.08], rot: [-0.22, 0, 0], castShadow: false },
        { geo: new THREE.CylinderGeometry(0.175, 0.115, 0.24, 10), mat: mats.byTag.Wood_Timber, pos: [0.20, 0.88, 0.08 + dirZ], castShadow: false },
        { geo: new THREE.SphereGeometry(0.145, 8, 6), mat: mats.sandbagMat, pos: [0.20, 0.99, 0.08 + dirZ], scale: [1.0, 0.68, 1.0], castShadow: false }
      );
    }
    addMergedMaterialParts(gun, poleParts);
    group.add(gun);
  } else {
    // Detailed 3rd-person period carbine/SMG pointing along +Z (cradled snugly across hunched arms!)
    gun.position.set(0.09, 1.035, 0.32);
    const gunParts = [
      { geo: new THREE.BoxGeometry(0.048, 0.072, 0.64), mat: mats.gunWalnut, pos: [0, -0.012, 0.12], castShadow: false },
      { geo: new THREE.BoxGeometry(0.044, 0.098, 0.23), mat: mats.gunWalnut, pos: [0, -0.028, -0.22], rot: [0.14, 0, 0], castShadow: false },
      { geo: new THREE.CylinderGeometry(0.014, 0.018, 0.74, 8), mat: mats.gunSteel, pos: [0, 0.026, 0.39], rot: [Math.PI / 2, 0, 0], castShadow: false },
      { geo: new THREE.BoxGeometry(0.052, 0.056, 0.25), mat: mats.gunSteel, pos: [0, 0.022, 0.08], castShadow: false },
      { geo: new THREE.BoxGeometry(0.008, 0.028, 0.014), mat: mats.gunSteel, pos: [0, 0.050, 0.72], castShadow: false },
    ];
    if (!isViet) {
      gunParts.push({ geo: new THREE.BoxGeometry(0.028, 0.17, 0.038), mat: mats.gunSteel, pos: [0, -0.078, 0.22], castShadow: false });
    } else {
      gunParts.push({ geo: new THREE.CylinderGeometry(0.024, 0.024, 0.030, 8), mat: mats.gunSteel, pos: [0, 0.018, 0.57], rot: [Math.PI / 2, 0, 0], castShadow: false });
    }
    addMergedMaterialParts(gun, gunParts);
    group.add(gun);
  }

  return { group, head, torso, armL, armR, legL, legR, gun, muzzleLocal };
}

// ============================================================================
// HYPER-DETAILED MULTI-PART 1ST-PERSON VIEWMODELS (5 HISTORICAL WEAPONS!)
// ============================================================================

function createOrganicSleeveGeometry(rTop, rBot, length) {
  const geo = new THREE.CylinderGeometry(rTop, rBot, length, 14, 6);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const ang = Math.atan2(z, x);
    // Natural heavy cotton tunic forearm wrinkles & seam pinch (zero smooth plastic pipe!)
    const fold = 1.0 + 0.048 * Math.sin(ang * 5.0 + y * 10.5) + 0.032 * Math.cos(ang * 3.0 - y * 15.0);
    pos.setXYZ(i, x * fold, y, z * fold * 0.92);
  }
  geo.computeVertexNormals();
  return geo;
}

function createRolledCuffGeometry(radius, length) {
  const geo = new THREE.CylinderGeometry(radius * 1.03, radius * 1.08, length, 14, 3);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const ny = y / (length * 0.5);
    const ang = Math.atan2(z, x);
    const bulge = 1.0 + (1.0 - ny * ny) * 0.10 + 0.028 * Math.sin(ang * 6.0);
    pos.setXYZ(i, x * bulge, y, z * bulge * 0.94);
  }
  geo.computeVertexNormals();
  return geo;
}

// Collapse all static child meshes inside a Group into 1 draw call per unique Material (skipping animated excludeObj)
function mergeStaticGroupByMaterial(rootGroup, excludeObj = null) {
  rootGroup.updateMatrixWorld(true);
  const rootInv = new THREE.Matrix4().copy(rootGroup.matrixWorld).invert();
  const buckets = new Map();
  const toRemove = [];
  const disposedGeos = new Set();

  function walk(obj) {
    if (obj === excludeObj) return;
    for (const child of [...obj.children]) {
      if (child === excludeObj) continue;
      if (child.isMesh && !child.isSprite && child.geometry && child.material && !Array.isArray(child.material)) {
        const relMat = new THREE.Matrix4().multiplyMatrices(rootInv, child.matrixWorld);
        const g = child.geometry.clone();
        g.applyMatrix4(relMat);
        let b = buckets.get(child.material);
        if (!b) {
          b = { mat: child.material, geos: [], castShadow: false, receiveShadow: false };
          buckets.set(child.material, b);
        }
        b.geos.push(g);
        if (child.castShadow) b.castShadow = true;
        if (child.receiveShadow) b.receiveShadow = true;
        toRemove.push(child);
      } else if (child.isGroup || child.type === 'Object3D') {
        walk(child);
      }
    }
  }

  walk(rootGroup);
  for (const obj of toRemove) {
    if (obj.parent) obj.parent.remove(obj);
    if (obj.isMesh && obj.geometry && !disposedGeos.has(obj.geometry)) {
      disposedGeos.add(obj.geometry);
      obj.geometry.dispose();
    }
  }
  for (const child of [...rootGroup.children]) {
    if (child !== excludeObj && child.isGroup && child.children.length === 0) {
      rootGroup.remove(child);
    }
  }
  for (const b of buckets.values()) {
    const merged = b.geos.length === 1 ? b.geos[0] : mergeGeometriesSimple(b.geos);
    if (b.geos.length > 1) {
      for (const g of b.geos) g.dispose();
    }
    const m = new THREE.Mesh(merged, b.mat);
    m.castShadow = b.castShadow;
    m.receiveShadow = b.receiveShadow;
    rootGroup.add(m);
  }
}

function buildFirstPersonHands(mats, leftHandPos, rightHandPos, leftGripRotZ = 0.25, is1946 = false) {
  const g = new THREE.Group();
  const clothMat = is1946 ? (mats.tuVeCloth1946 || mats.vietMinhCloth) : mats.vietMinhCloth;
  const cuffMat = is1946
    ? (mats.tuVeCuff1946 || mats.tuVeCloth1946 || mats.vietMinhCuffMat || mats.vietMinhCloth)
    : (mats.vietMinhCuffMat || mats.vietMinhCloth);

  // Slightly lowered ergonomic left arm grip so sleeve feels grounded in 16mm frame
  const lh = leftHandPos.clone();
  lh.y -= 0.020;

  // Left Support Sleeve (chunkier folded heavy cotton tunic framing bottom-left 16mm lens!) + Cuff + Hand
  const lSleeve = new THREE.Mesh(createOrganicSleeveGeometry(0.047, 0.062, 0.35), clothMat);
  lSleeve.rotation.set(Math.PI * 0.44, 0.18, leftGripRotZ);
  lSleeve.position.set(lh.x - 0.088, lh.y - 0.078, lh.z + 0.205);

  const lCuff = new THREE.Mesh(createRolledCuffGeometry(0.048, 0.056), cuffMat);
  lCuff.rotation.copy(lSleeve.rotation);
  lCuff.position.set(lh.x - 0.036, lh.y - 0.032, lh.z + 0.076);

  const lWrist = new THREE.Mesh(new THREE.CylinderGeometry(0.031, 0.036, 0.055, 10), mats.skinMat);
  lWrist.rotation.copy(lSleeve.rotation);
  lWrist.position.set(lh.x - 0.018, lh.y - 0.015, lh.z + 0.038);

  const lPalm = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.050, 5, 10), mats.skinMat);
  lPalm.scale.set(1.08, 0.76, 1.16);
  lPalm.rotation.set(Math.PI * 0.42, 0.15, 0.28);
  lPalm.position.copy(lh);

  // Articulated 2-phalanx thumb wrapping naturally along forend left shoulder
  const lThumbBase = new THREE.Mesh(new THREE.CapsuleGeometry(0.013, 0.026, 4, 8), mats.skinMat);
  lThumbBase.position.set(lh.x - 0.024, lh.y + 0.020, lh.z - 0.004);
  lThumbBase.rotation.set(0.38, 0.18, -0.42);

  const lThumbTip = new THREE.Mesh(new THREE.CapsuleGeometry(0.011, 0.022, 4, 8), mats.skinMat);
  lThumbTip.position.set(lh.x - 0.030, lh.y + 0.034, lh.z - 0.026);
  lThumbTip.rotation.set(0.82, 0.25, -0.62);

  g.add(lSleeve, lCuff, lWrist, lPalm, lThumbBase, lThumbTip);

  for (let f = 0; f < 4; f++) {
    const finger = new THREE.Mesh(new THREE.CapsuleGeometry(0.0095, 0.036, 4, 7), mats.skinMat);
    finger.position.set(lh.x + 0.029, lh.y + 0.016, lh.z - 0.030 + f * 0.0175);
    finger.rotation.set(0.08 * (f - 1.5), 0.0, 0.68);
    g.add(finger);
  }

  // Right Trigger Sleeve (chunkier rolled cuff) + Palm + Trigger Finger
  const rSleeve = new THREE.Mesh(createOrganicSleeveGeometry(0.047, 0.060, 0.31), clothMat);
  rSleeve.rotation.set(Math.PI * 0.45, -0.14, -0.22);
  rSleeve.position.set(rightHandPos.x + 0.065, rightHandPos.y - 0.078, rightHandPos.z + 0.175);

  const rCuff = new THREE.Mesh(createRolledCuffGeometry(0.047, 0.050), cuffMat);
  rCuff.rotation.copy(rSleeve.rotation);
  rCuff.position.set(rightHandPos.x + 0.026, rightHandPos.y - 0.034, rightHandPos.z + 0.062);

  const rPalm = new THREE.Mesh(new THREE.CapsuleGeometry(0.034, 0.046, 5, 9), mats.skinMat);
  rPalm.scale.set(0.92, 1.05, 1.05);
  rPalm.rotation.set(0.32, 0, -0.18);
  rPalm.position.copy(rightHandPos);

  const rTrigFinger = new THREE.Mesh(new THREE.CapsuleGeometry(0.0088, 0.040, 4, 7), mats.skinMat);
  rTrigFinger.rotation.x = Math.PI * 0.45;
  rTrigFinger.position.set(rightHandPos.x - 0.008, rightHandPos.y + 0.022, rightHandPos.z - 0.048);

  g.add(rSleeve, rCuff, rPalm, rTrigFinger);
  return g;
}

export function buildDetailedWeapons(mats, weaponRig) {
  const meshes = {};
  const walnut = mats.gunWalnut || mats.gunWood;
  const steel = mats.gunSteel;
  const brass = mats.gunBrass;
  const copper = mats.gunCopper;
  // Note: Removed cold blue weaponRig rimLight so narrow trench clay & bunker brick walls never glare like chrome!

  // --------------------------------------------------------------------------
  // 1. WPN_MosinM44 — Mosin-Nagant M44 Carbine (7.62x54mmR, Bolt + Folded Bayonet)
  // --------------------------------------------------------------------------
  const mosin = new THREE.Group();

  // Carved walnut main stock, buttstock comb, wrist, and chunkier upper handguard
  const mButt = new THREE.Mesh(new THREE.BoxGeometry(0.048, 0.102, 0.26), walnut);
  mButt.position.set(0, -0.038, 0.12);
  mButt.rotation.x = 0.08;
  const mWrist = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.029, 0.14, 8), walnut);
  mWrist.rotation.x = Math.PI / 2 - 0.18;
  mWrist.position.set(0, -0.022, -0.02);
  const mForend = new THREE.Mesh(new THREE.BoxGeometry(0.054, 0.060, 0.62), walnut);
  mForend.position.set(0, -0.010, -0.36);
  const mHandguard = new THREE.Mesh(
    new THREE.CylinderGeometry(0.025, 0.028, 0.44, 12, 1, false, -Math.PI / 2, Math.PI),
    walnut
  );
  mHandguard.rotation.x = -Math.PI / 2;
  mHandguard.position.set(0, 0.018, -0.44);

  // Steel receiver, fluted receiver bridge, tapered barrel, dual barrel bands + retainers, nose cap & sling swivels
  const mReceiver = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.025, 0.24, 12), steel);
  mReceiver.rotation.x = Math.PI / 2;
  mReceiver.position.set(0, 0.020, -0.14);
  const mRecvBridge = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.022, 0.075), steel);
  mRecvBridge.position.set(0, 0.030, -0.12);
  const mBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.017, 0.66, 12), steel);
  mBarrel.rotation.x = Math.PI / 2;
  mBarrel.position.set(0, 0.023, -0.57);
  const mCleanRod = new THREE.Mesh(new THREE.CylinderGeometry(0.0042, 0.0042, 0.56, 6), steel);
  mCleanRod.rotation.x = Math.PI / 2;
  mCleanRod.position.set(0, -0.005, -0.56);

  const mBandRear = new THREE.Mesh(new THREE.CylinderGeometry(0.030, 0.030, 0.026, 12), steel);
  mBandRear.rotation.x = Math.PI / 2;
  mBandRear.position.set(0, 0.010, -0.42);
  const mBandFront = new THREE.Mesh(new THREE.CylinderGeometry(0.027, 0.027, 0.028, 12), steel);
  mBandFront.rotation.x = Math.PI / 2;
  mBandFront.position.set(0, 0.012, -0.64);
  const mBandSpring = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.009, 0.065), steel);
  mBandSpring.position.set(-0.027, 0.010, -0.39);
  const mSlingEscutcheon = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.016, 0.044), steel);
  mSlingEscutcheon.position.set(0, -0.012, -0.53);
  const mSlingLoop = new THREE.Mesh(new THREE.TorusGeometry(0.018, 0.0032, 5, 10), mats.bootLeatherMat || steel);
  mSlingLoop.position.set(-0.030, -0.020, -0.53);
  mSlingLoop.rotation.y = Math.PI / 2;
  const mNoseCap = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.026, 0.028, 10), brass);
  mNoseCap.rotation.x = Math.PI / 2;
  mNoseCap.position.set(0, 0.014, -0.68);

  // Internal magazine box + trigger guard + brass breech glimpse
  const mMagBox = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.048, 0.12), steel);
  mMagBox.position.set(0, -0.044, -0.18);
  const mTrigGuard = new THREE.Mesh(new THREE.TorusGeometry(0.023, 0.0038, 5, 10, Math.PI), steel);
  mTrigGuard.rotation.y = Math.PI / 2;
  mTrigGuard.rotation.x = Math.PI;
  mTrigGuard.position.set(0, -0.035, -0.09);
  const mBrassClip = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.045, 6), brass);
  mBrassClip.rotation.x = Math.PI / 2;
  mBrassClip.position.set(0, 0.022, -0.16);

  // Tangent rear iron sight + elevation ladder ribs + hooded circular front sight globe (aligned at y = 0.045 for crisp ADS!)
  const mRearBase = new THREE.Mesh(new THREE.BoxGeometry(0.027, 0.016, 0.074), steel);
  mRearBase.position.set(0, 0.036, -0.31);
  const mRearSlide = new THREE.Mesh(new THREE.BoxGeometry(0.031, 0.010, 0.016), steel);
  mRearSlide.position.set(0, 0.041, -0.32);
  const mRearEarL = new THREE.Mesh(new THREE.BoxGeometry(0.0065, 0.013, 0.014), steel);
  mRearEarL.position.set(-0.0075, 0.045, -0.285);
  const mRearEarR = mRearEarL.clone();
  mRearEarR.position.x = 0.0075;
  const mFrontHood = new THREE.Mesh(new THREE.TorusGeometry(0.0135, 0.0026, 6, 14), steel);
  mFrontHood.position.set(0, 0.044, -0.84);
  const mFrontPost = new THREE.Mesh(new THREE.BoxGeometry(0.0032, 0.018, 0.006), steel);
  mFrontPost.position.set(0, 0.040, -0.84);

  // Iconic M44 Side-Folded Cruciform Bayonet on right side!
  const mBayoLug = new THREE.Mesh(new THREE.CylinderGeometry(0.019, 0.019, 0.038, 8), steel);
  mBayoLug.rotation.x = Math.PI / 2;
  mBayoLug.position.set(0.015, 0.018, -0.81);
  const mBayoBlade = new THREE.Mesh(new THREE.CylinderGeometry(0.0032, 0.0085, 0.34, 6), steel);
  mBayoBlade.rotation.x = Math.PI / 2;
  mBayoBlade.position.set(0.033, 0.010, -0.62);

  // Animated Bolt Handle Group (pivoted cleanly for cycle rotation & pullback!)
  const mosinBoltGroup = new THREE.Group();
  mosinBoltGroup.position.set(0.018, 0.022, -0.11);
  const boltBody = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.088, 8), steel);
  boltBody.rotation.x = Math.PI / 2;
  boltBody.position.set(-0.018, 0, -0.01);
  const boltStem = new THREE.Mesh(new THREE.CylinderGeometry(0.0048, 0.0058, 0.060, 8), steel);
  boltStem.rotation.z = -Math.PI / 2;
  boltStem.position.set(0.028, 0, 0);
  const boltKnob = new THREE.Mesh(new THREE.SphereGeometry(0.013, 10, 8), steel);
  boltKnob.position.set(0.058, 0, 0);
  mosinBoltGroup.add(boltBody, boltStem, boltKnob);

  mosin.add(
    mButt, mWrist, mForend, mHandguard, mReceiver, mRecvBridge, mBarrel, mCleanRod,
    mBandRear, mBandFront, mBandSpring, mSlingEscutcheon, mSlingLoop, mNoseCap, mMagBox, mTrigGuard, mBrassClip,
    mRearBase, mRearSlide, mRearEarL, mRearEarR, mFrontHood, mFrontPost,
    mBayoLug, mBayoBlade, mosinBoltGroup,
    buildFirstPersonHands(mats, new THREE.Vector3(-0.022, -0.044, -0.45), new THREE.Vector3(0.015, -0.050, 0.02))
  );
  weaponRig.add(mosin);
  meshes.WPN_MosinM44 = mosin;

  // --------------------------------------------------------------------------
  // 2. WPN_MAT49 — French 9x19mm SMG (Perforated Shroud, Vertical Mag, Wire Stock)
  // --------------------------------------------------------------------------
  const mat49 = new THREE.Group();
  const matRecv = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.076, 0.34), steel);
  matRecv.position.set(0, 0.002, -0.16);
  const matRecvRib = new THREE.Mesh(new THREE.BoxGeometry(0.062, 0.014, 0.24), steel);
  matRecvRib.position.set(0, -0.014, -0.15);
  const matTopTube = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.34, 12), steel);
  matTopTube.rotation.x = Math.PI / 2;
  matTopTube.position.set(0, 0.022, -0.16);
  const matShroud = new THREE.Mesh(new THREE.CylinderGeometry(0.021, 0.022, 0.25, 12), steel);
  matShroud.rotation.x = Math.PI / 2;
  matShroud.position.set(0, 0.018, -0.45);
  const matShroudCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.026, 12), steel);
  matShroudCollar.rotation.x = Math.PI / 2;
  matShroudCollar.position.set(0, 0.018, -0.335);
  const matSlingSwivel = new THREE.Mesh(new THREE.TorusGeometry(0.015, 0.003, 5, 10), steel);
  matSlingSwivel.position.set(-0.025, 0.002, -0.52);
  const matBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.012, 0.32, 10), steel);
  matBarrel.rotation.x = Math.PI / 2;
  matBarrel.position.set(0, 0.018, -0.49);

  // Vent bands along shroud
  for (let i = 0; i < 4; i++) {
    const vent = new THREE.Mesh(new THREE.CylinderGeometry(0.0222, 0.0222, 0.016, 10), mats.bootLeatherMat);
    vent.rotation.x = Math.PI / 2;
    vent.position.set(0, 0.018, -0.37 - i * 0.048);
    mat49.add(vent);
  }

  // Forward-angled vertical 32-rd magazine + magwell grip housing
  const matMagWell = new THREE.Mesh(new THREE.BoxGeometry(0.044, 0.098, 0.058), steel);
  matMagWell.position.set(0, -0.055, -0.34);
  matMagWell.rotation.x = 0.08;
  const matMag = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.22, 0.040), steel);
  matMag.position.set(0, -0.145, -0.35);
  matMag.rotation.x = 0.08;

  // Pistol grip & grip safety
  const matGrip = new THREE.Mesh(new THREE.BoxGeometry(0.040, 0.125, 0.050), walnut);
  matGrip.position.set(0, -0.075, -0.04);
  matGrip.rotation.x = -0.22;

  // Retractable twin wire stock rods
  const matWireL = new THREE.Mesh(new THREE.CylinderGeometry(0.0048, 0.0048, 0.34, 6), steel);
  matWireL.rotation.x = Math.PI / 2;
  matWireL.position.set(-0.028, -0.004, 0.14);
  const matWireR = matWireL.clone();
  matWireR.position.x = 0.028;

  // Flip rear peep sight + hooded front post (aligned at y = 0.045!)
  const matRearL = new THREE.Mesh(new THREE.BoxGeometry(0.0065, 0.014, 0.014), steel);
  matRearL.position.set(-0.008, 0.045, -0.05);
  const matRearR = matRearL.clone();
  matRearR.position.x = 0.008;
  const matFrontHood = new THREE.Mesh(new THREE.TorusGeometry(0.0135, 0.0026, 6, 12), steel);
  matFrontHood.position.set(0, 0.044, -0.57);
  const matFrontPost = new THREE.Mesh(new THREE.BoxGeometry(0.0032, 0.016, 0.006), steel);
  matFrontPost.position.set(0, 0.040, -0.57);

  mat49.add(
    matRecv, matRecvRib, matTopTube, matShroud, matShroudCollar, matSlingSwivel, matBarrel,
    matMagWell, matMag, matGrip, matWireL, matWireR, matRearL, matRearR, matFrontHood, matFrontPost,
    buildFirstPersonHands(mats, new THREE.Vector3(-0.018, -0.085, -0.35), new THREE.Vector3(0.012, -0.075, -0.03))
  );
  mat49.visible = false;
  weaponRig.add(mat49);
  meshes.WPN_MAT49 = mat49;

  // --------------------------------------------------------------------------
  // 3. WPN_PPSh41 — 7.62x25mm SMG (Vented Shroud, Muzzle Brake & Ribbed 71-rd Drum!)
  // --------------------------------------------------------------------------
  const ppsh = new THREE.Group();
  const pStock = new THREE.Mesh(new THREE.BoxGeometry(0.054, 0.082, 0.44), walnut);
  pStock.position.set(0, -0.026, -0.04);
  const pButt = new THREE.Mesh(new THREE.BoxGeometry(0.050, 0.108, 0.22), walnut);
  pButt.position.set(0, -0.045, 0.18);
  pButt.rotation.x = 0.10;

  const pRecv = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.026, 0.24, 12), steel);
  pRecv.rotation.x = Math.PI / 2;
  pRecv.position.set(0, 0.022, -0.14);
  const pShroud = new THREE.Mesh(new THREE.BoxGeometry(0.048, 0.052, 0.44), steel);
  pShroud.position.set(0, 0.022, -0.46);
  const pBrake = new THREE.Mesh(new THREE.BoxGeometry(0.050, 0.056, 0.058), steel);
  pBrake.position.set(0, 0.024, -0.69);
  pBrake.rotation.x = 0.24;

  // Deep machined cooling vent slots on PPSh shroud + front sling loop
  for (let i = 0; i < 5; i++) {
    const slot = new THREE.Mesh(new THREE.BoxGeometry(0.050, 0.016, 0.036), mats.bootLeatherMat);
    slot.position.set(0, 0.026, -0.32 - i * 0.072);
    ppsh.add(slot);
  }
  const pSlingSwivel = new THREE.Mesh(new THREE.TorusGeometry(0.015, 0.003, 5, 10), steel);
  pSlingSwivel.position.set(-0.028, 0.008, -0.58);

  // Iconic 71-Round Ribbed Steel Drum Magazine!
  const pDrum = new THREE.Mesh(new THREE.CylinderGeometry(0.090, 0.090, 0.048, 20), steel);
  pDrum.rotation.x = Math.PI / 2;
  pDrum.position.set(0, -0.085, -0.32);
  const pDrumRib1 = new THREE.Mesh(new THREE.TorusGeometry(0.064, 0.0045, 6, 18), steel);
  pDrumRib1.position.set(0, -0.085, -0.345);
  const pDrumRib2 = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.0045, 6, 16), steel);
  pDrumRib2.position.set(0, -0.085, -0.346);
  const pDrumHub = new THREE.Mesh(new THREE.CylinderGeometry(0.019, 0.019, 0.056, 10), brass);
  pDrumHub.rotation.x = Math.PI / 2;
  pDrumHub.position.set(0, -0.085, -0.32);

  // Charging handle & sights (y = 0.045!)
  const pCharge = new THREE.Mesh(new THREE.CylinderGeometry(0.0065, 0.0065, 0.045, 6), steel);
  pCharge.rotation.z = Math.PI / 2;
  pCharge.position.set(0.036, 0.024, -0.14);
  const pRearSight = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.015, 0.032), steel);
  pRearSight.position.set(0, 0.044, -0.22);
  const pFrontHood = new THREE.Mesh(new THREE.TorusGeometry(0.013, 0.0026, 6, 12), steel);
  pFrontHood.position.set(0, 0.045, -0.66);
  const pFrontPost = new THREE.Mesh(new THREE.BoxGeometry(0.0032, 0.015, 0.006), steel);
  pFrontPost.position.set(0, 0.041, -0.66);

  ppsh.add(
    pStock, pButt, pRecv, pShroud, pBrake, pSlingSwivel, pDrum, pDrumRib1, pDrumRib2, pDrumHub,
    pCharge, pRearSight, pFrontHood, pFrontPost,
    buildFirstPersonHands(mats, new THREE.Vector3(-0.026, -0.085, -0.42), new THREE.Vector3(0.015, -0.055, 0.04))
  );
  ppsh.visible = false;
  weaponRig.add(ppsh);
  meshes.WPN_PPSh41 = ppsh;

  // --------------------------------------------------------------------------
  // 4. WPN_StenMkII — 1946 Hanoi Tu Ve Thanh Side-Feed 9mm SMG (Chunky Welded Steel!)
  // --------------------------------------------------------------------------
  const sten = new THREE.Group();
  const sTube = new THREE.Mesh(new THREE.CylinderGeometry(0.023, 0.023, 0.42, 14), steel);
  sTube.rotation.x = Math.PI / 2;
  sTube.position.set(0, 0.018, -0.18);
  const sShroud = new THREE.Mesh(new THREE.CylinderGeometry(0.021, 0.022, 0.21, 12), steel);
  sShroud.rotation.x = Math.PI / 2;
  sShroud.position.set(0, 0.018, -0.48);
  // Knurled barrel-nut locking collar & receiver end-cap ring
  const sBarrelNut = new THREE.Mesh(new THREE.CylinderGeometry(0.0265, 0.0265, 0.032, 12), steel);
  sBarrelNut.rotation.x = Math.PI / 2;
  sBarrelNut.position.set(0, 0.018, -0.385);
  const sEndCap = new THREE.Mesh(new THREE.CylinderGeometry(0.0255, 0.0255, 0.028, 12), steel);
  sEndCap.rotation.x = Math.PI / 2;
  sEndCap.position.set(0, 0.018, 0.02);
  // Dark recessed perforated cooling holes along Sten barrel shroud & right-side cocking track / ejection port
  for (let i = 0; i < 4; i++) {
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.0222, 0.0222, 0.014, 10), mats.bootLeatherMat);
    hole.rotation.x = Math.PI / 2;
    hole.position.set(0, 0.018, -0.42 - i * 0.042);
    sten.add(hole);
  }
  const sCockSlot = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.010, 0.145), mats.bootLeatherMat);
  sCockSlot.position.set(0.021, 0.020, -0.15);
  const sEjectPort = new THREE.Mesh(new THREE.BoxGeometry(0.010, 0.016, 0.056), mats.bootLeatherMat);
  sEjectPort.position.set(0.020, 0.022, -0.32);

  const sBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.0105, 0.011, 0.28, 10), steel);
  sBarrel.rotation.x = Math.PI / 2;
  sBarrel.position.set(0, 0.018, -0.54);

  // Iconic Horizontal Left-Side 32-rd Box Magazine + Chunkier Welded Magwell Housing!
  const sMagHousing = new THREE.Mesh(new THREE.BoxGeometry(0.080, 0.046, 0.058), steel);
  sMagHousing.position.set(-0.044, 0.014, -0.34);
  const sSideMag = new THREE.Mesh(new THREE.BoxGeometry(0.225, 0.028, 0.042), steel);
  sSideMag.position.set(-0.156, 0.014, -0.34);
  const sMagCatch = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.012, 0.024), steel);
  sMagCatch.position.set(-0.055, 0.040, -0.34);
  const sBrassTip = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.018, 0.026), brass);
  sBrassTip.position.set(-0.025, 0.020, -0.34);

  // Cocking handle right side + welded T-bar skeleton buttstock + sling swivel ring
  const sCock = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.048, 6), steel);
  sCock.rotation.z = Math.PI / 2;
  sCock.position.set(0.034, 0.018, -0.16);
  const sStockTube = new THREE.Mesh(new THREE.CylinderGeometry(0.0125, 0.0125, 0.30, 8), steel);
  sStockTube.rotation.x = Math.PI / 2;
  sStockTube.position.set(0, -0.012, 0.14);
  const sTrigBox = new THREE.Mesh(new THREE.BoxGeometry(0.038, 0.072, 0.145), steel);
  sTrigBox.position.set(0, -0.032, -0.06);
  const sSlingLoop = new THREE.Mesh(new THREE.TorusGeometry(0.016, 0.003, 5, 10), steel);
  sSlingLoop.position.set(-0.024, 0.002, -0.54);

  // Stamped rear peep aperture housing & front triangular blade (aligned at y = 0.045!)
  const sRearPeep = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.018, 0.010), steel);
  sRearPeep.position.set(0, 0.045, -0.06);
  const sFrontBlade = new THREE.Mesh(new THREE.ConeGeometry(0.0075, 0.019, 3), steel);
  sFrontBlade.position.set(0, 0.044, -0.57);

  sten.add(
    sTube, sShroud, sBarrelNut, sEndCap, sCockSlot, sEjectPort, sBarrel,
    sMagHousing, sSideMag, sMagCatch, sBrassTip, sCock,
    sStockTube, sTrigBox, sSlingLoop, sRearPeep, sFrontBlade,
    buildFirstPersonHands(mats, new THREE.Vector3(-0.020, -0.030, -0.45), new THREE.Vector3(0.014, -0.052, -0.02), 0.25, true)
  );
  sten.visible = false;
  weaponRig.add(sten);
  meshes.WPN_StenMkII = sten;

  // --------------------------------------------------------------------------
  // 5. WPN_BomBaCang — 1946 Hanoi Quyet Tu Quan Anti-Armor Lunge Mine!
  // --------------------------------------------------------------------------
  const bom = new THREE.Group();

  // Long hardwood thrusting pole extending forward into view
  const bPole = new THREE.Mesh(new THREE.CylinderGeometry(0.020, 0.023, 1.38, 10), walnut);
  bPole.rotation.x = Math.PI / 2;
  bPole.position.set(0, -0.015, -0.36);

  // Cloth hand-wrap grip bands along shaft
  const bWrap1 = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.14, 10), mats.whiteNightBand);
  bWrap1.rotation.x = Math.PI / 2;
  bWrap1.position.set(0, -0.015, -0.44);
  const bWrap2 = bWrap1.clone();
  bWrap2.position.z = -0.04;

  // Welded steel socket collar & detonator safety pin sleeve
  const bCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.034, 0.028, 0.12, 10), steel);
  bCollar.rotation.x = Math.PI / 2;
  bCollar.position.set(0, -0.015, -0.96);

  // Hammered Copper Conical Shaped-Charge Warhead!
  const bCone = new THREE.Mesh(new THREE.ConeGeometry(0.115, 0.24, 16), copper);
  bCone.rotation.x = Math.PI / 2; // Pointed back into socket, wide blast mouth forward!
  bCone.position.set(0, -0.015, -1.11);
  const bRim = new THREE.Mesh(new THREE.TorusGeometry(0.114, 0.008, 6, 18), steel);
  bRim.position.set(0, -0.015, -1.23);

  // Iconic Three Steel Standoff Prongs (Ba Cang) projecting forward from cone rim!
  for (let i = 0; i < 3; i++) {
    const ang = (i * Math.PI * 2) / 3 + Math.PI / 6;
    const px = Math.cos(ang) * 0.105;
    const py = -0.015 + Math.sin(ang) * 0.105;

    const prong = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.008, 0.18, 6), steel);
    prong.rotation.x = Math.PI / 2;
    prong.position.set(px, py, -1.30);

    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.011, 6, 6), brass);
    tip.position.set(px, py, -1.39);
    bom.add(prong, tip);
  }

  bom.add(
    bPole, bWrap1, bWrap2, bCollar, bCone, bRim,
    buildFirstPersonHands(mats, new THREE.Vector3(-0.022, -0.040, -0.44), new THREE.Vector3(0.020, -0.045, -0.04), 0.25, true)
  );
  bom.visible = false;
  weaponRig.add(bom);
  meshes.WPN_BomBaCang = bom;

  // Collapse static sub-meshes inside every 1P weapon viewmodel into 1 draw call per material (35 -> ~6-7 draws/frame!)
  mergeStaticGroupByMaterial(mosinBoltGroup);
  mergeStaticGroupByMaterial(mosin, mosinBoltGroup);
  mergeStaticGroupByMaterial(mat49);
  mergeStaticGroupByMaterial(ppsh);
  mergeStaticGroupByMaterial(sten);
  mergeStaticGroupByMaterial(bom);

  const muzzleOffsets = {
    WPN_MosinM44: new THREE.Vector3(0, 0.025, -0.92),
    WPN_MAT49: new THREE.Vector3(0, 0.020, -0.64),
    WPN_PPSh41: new THREE.Vector3(0, 0.026, -0.73),
    WPN_StenMkII: new THREE.Vector3(0, 0.020, -0.68),
    WPN_BomBaCang: new THREE.Vector3(0, -0.015, -1.38),
  };

  return { meshes, mosinBoltGroup, muzzleOffsets };
}

// ============================================================================
// HERO LANDMARK & SPECIAL PROP BUILDERS (Lantern, Banyan Stump, M8 Greyhound)
// ============================================================================

function createKeroseneLantern(mats, pos, intensity = 14, distance = 15, colorHex = 0xffa64a, createLight = false, decay = 1.6) {
  const g = new THREE.Group();
  g.position.copy(pos);

  addMergedMaterialParts(g, [
    { geo: new THREE.CylinderGeometry(0.085, 0.105, 0.09, 10), mat: mats.gunSteel, pos: [0, -0.14, 0], castShadow: false },
    { geo: new THREE.ConeGeometry(0.115, 0.085, 10), mat: mats.gunSteel, pos: [0, 0.13, 0], castShadow: false },
    { geo: new THREE.TorusGeometry(0.09, 0.008, 5, 10, Math.PI), mat: mats.gunSteel, pos: [0, 0.16, 0], castShadow: false },
    { geo: new THREE.CylinderGeometry(0.068, 0.074, 0.18, 10), mat: mats.lanternGlassMat, castShadow: false },
  ]);

  const halo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: mats.emberGlowTex,
      color: colorHex,
      transparent: true,
      opacity: 0.44,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  halo.scale.set(0.82, 0.82, 1);

  let light = null;
  if (createLight) {
    light = new THREE.PointLight(colorHex, intensity, distance, decay);
    g.add(light);
  }
  g.add(halo);
  return {
    group: g,
    light,
    anchor: {
      pos: pos.clone(),
      color: colorHex,
      baseIntensity: intensity,
      distance,
      decay,
      flicker: true,
    },
  };
}

function createCharredBanyanStump(mats, pos, sx, sy, sz) {
  const g = new THREE.Group();
  g.position.set(pos.x, pos.y - sy * 0.5, pos.z);
  const barkMat = mats.byTag.Wood_Thick;
  const charMat = mats.charredBarkMat || barkMat;
  const radius = Math.max(sx, sz) * 0.42;

  // Main gnarled hollow trunk tapering upward
  const trunkGeo = new THREE.CylinderGeometry(radius * 0.72, radius * 1.15, sy * 0.88, 12, 5);
  const tPos = trunkGeo.attributes.position;
  for (let i = 0; i < tPos.count; i++) {
    const x = tPos.getX(i);
    const y = tPos.getY(i);
    const z = tPos.getZ(i);
    const ang = Math.atan2(z, x);
    const flute = 1.0 + 0.18 * Math.sin(ang * 5.0 + y * 1.4) + 0.10 * Math.cos(ang * 3.0 - y * 2.2);
    tPos.setXYZ(i, x * flute, y, z * flute);
  }
  trunkGeo.computeVertexNormals();
  const trunk = new THREE.Mesh(trunkGeo, barkMat);
  trunk.position.y = sy * 0.44;
  trunk.castShadow = true;
  trunk.receiveShadow = true;
  g.add(trunk);

  // 7 Flared Banyan Buttress Roots clutching the crater rim
  for (let i = 0; i < 7; i++) {
    const ang = (i / 7) * Math.PI * 2 + 0.3;
    const root = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.24, 1.45, 6), barkMat);
    root.position.set(Math.cos(ang) * radius * 1.05, 0.42, Math.sin(ang) * radius * 1.05);
    root.rotation.set(Math.sin(ang) * 0.55, -ang, -Math.cos(ang) * 0.55);
    root.castShadow = true;
    g.add(root);
  }

  // 9 Jagged Splintered Artillery-Blasted Crown Spires
  const rnd = seededRand(19540506);
  for (let i = 0; i < 9; i++) {
    const ang = (i / 9) * Math.PI * 2 + rnd() * 0.35;
    const spH = 0.55 + rnd() * 0.95;
    const spire = new THREE.Mesh(new THREE.ConeGeometry(0.12 + rnd() * 0.08, spH, 5), charMat);
    spire.position.set(
      Math.cos(ang) * radius * (0.42 + rnd() * 0.25),
      sy * 0.78 + spH * 0.36,
      Math.sin(ang) * radius * (0.42 + rnd() * 0.25)
    );
    spire.rotation.set((rnd() - 0.5) * 0.45, ang, (rnd() - 0.5) * 0.45);
    spire.castShadow = true;
    g.add(spire);
  }

  // Charred smoldering glow nestled at scarred stump base
  const emberSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: mats.emberGlowTex,
      color: 0xff6e24,
      transparent: true,
      opacity: 0.45,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  emberSprite.position.set(0.35, 0.42, 0.45);
  emberSprite.scale.set(1.4, 1.4, 1);
  g.add(emberSprite);

  // Merge trunk + 7 buttress roots + 9 splintered crown spires into 2 draw calls (bark + charred bark!)
  mergeStaticGroupByMaterial(g);

  return g;
}

// Detailed Green-Painted French-Colonial Louvered Wooden Shutter (Hanoi 1946 — 2 merged draw calls!)
function createColonialShutterGroup(mats, sx, sy, sz) {
  const g = new THREE.Group();
  const shutterMat = mats.shutterGreenMat || mats.byTag.Wood_Thin;

  const isWideX = sx >= sz;
  const w = isWideX ? sx : sz;
  const t = Math.max(0.05, isWideX ? sz : sx);

  // Merge outer frame + angled louvered wooden slats into 1 draw call
  const woodParts = [applyWorldScaleBoxUVs(new THREE.BoxGeometry(w, sy, t), w, sy, t, 1.2)];
  const slats = Math.max(5, Math.min(11, Math.floor(sy / 0.15)));
  for (let i = 0; i < slats; i++) {
    const ly = -sy * 0.38 + (i / (slats - 1)) * (sy * 0.76);
    const slat = new THREE.BoxGeometry(w * 0.80, 0.026, t + 0.020);
    slat.rotateX(0.32);
    slat.translate(0, ly, 0);
    woodParts.push(slat);
  }
  const shutterMesh = new THREE.Mesh(mergeGeometriesSimple(woodParts), shutterMat);
  shutterMesh.castShadow = true;
  shutterMesh.receiveShadow = true;
  g.add(shutterMesh);

  // Merge iron hinge straps into 1 tiny steel mesh
  const hingeParts = [];
  for (const hy of [-sy * 0.34, sy * 0.34]) {
    const hGeo = new THREE.BoxGeometry(w * 0.24, 0.032, t + 0.024);
    hGeo.translate(-w * 0.36, hy, 0);
    hingeParts.push(hGeo);
  }
  g.add(new THREE.Mesh(mergeGeometriesSimple(hingeParts), mats.gunSteel));

  if (!isWideX) g.rotation.y = Math.PI / 2;
  return g;
}

// Cluttered Hanoi 1946 Barricade Dressing (Merged timber/wheel geometry = 2 draw calls!)
function createHanoiTimberBarricadeDressing(mats, sx, sy, sz, seed) {
  const g = new THREE.Group();
  const rnd = seededRand(seed);
  const woodMat = mats.byTag.Barricade_Timber_Furniture;
  const ironMat = mats.byTag.CorrugatedIron;

  const woodParts = [];
  // Recessed inner core so cover stops sightlines cleanly
  const core = applyWorldScaleBoxUVs(new THREE.BoxGeometry(sx * 0.78, sy * 0.84, sz * 0.86), sx, sy, sz, 1.8);
  core.translate(0, -sy * 0.08, 0);
  woodParts.push(core);

  // Tilted overturned wooden furniture planks & cross-timbers
  const span = Math.max(sx, sz);
  const alongZ = sz >= sx;
  const plankCount = Math.max(4, Math.min(11, Math.round(span / 0.48)));
  for (let i = 0; i < plankCount; i++) {
    const offset = -span * 0.42 + (i / Math.max(1, plankCount - 1)) * span * 0.84;
    const pLen = 0.85 + rnd() * 0.65;
    const plank = new THREE.BoxGeometry(0.16, 0.055, pLen);
    plank.rotateX((rnd() - 0.5) * 0.7);
    plank.rotateY((rnd() - 0.5) * 0.9);
    plank.rotateZ((rnd() - 0.5) * 0.65);
    plank.translate(
      alongZ ? (rnd() - 0.5) * sx * 0.55 : offset,
      -sy * 0.1 + (rnd() - 0.3) * sy * 0.55,
      alongZ ? offset : (rnd() - 0.5) * sz * 0.55
    );
    woodParts.push(plank);
  }

  // Iconic overturned wooden cyclo / handcart wheel propped on barricade face!
  const wheelMat4 = new THREE.Matrix4().compose(
    new THREE.Vector3(alongZ ? -sx * 0.44 : 0.25, -0.02, alongZ ? -span * 0.18 : -sz * 0.44),
    new THREE.Quaternion().setFromEuler(new THREE.Euler(0.22, alongZ ? Math.PI * 0.42 : 0.18, 0.15)),
    new THREE.Vector3(1, 1, 1)
  );
  const rim = new THREE.TorusGeometry(0.42, 0.032, 6, 12);
  rim.applyMatrix4(wheelMat4);
  woodParts.push(rim);
  for (let s = 0; s < 6; s++) {
    const spoke = new THREE.CylinderGeometry(0.012, 0.012, 0.82, 5);
    spoke.rotateZ((s * Math.PI) / 6);
    spoke.applyMatrix4(wheelMat4);
    woodParts.push(spoke);
  }

  const woodMesh = new THREE.Mesh(mergeGeometriesSimple(woodParts), woodMat);
  woodMesh.castShadow = true;
  woodMesh.receiveShadow = true;
  g.add(woodMesh);

  // Corrugated iron sheet leaned across barricade shoulder
  const sheet = new THREE.Mesh(new THREE.BoxGeometry(0.04, sy * 0.88, Math.min(1.35, span * 0.36)), ironMat);
  sheet.position.set(alongZ ? -sx * 0.40 : 0.1, -0.04, alongZ ? span * 0.22 : 0);
  sheet.rotation.set(0, alongZ ? 0.12 : Math.PI * 0.5, 0.24);
  sheet.castShadow = true;
  g.add(sheet);

  return g;
}

// Detailed 6x6 French CEFEO M8 Greyhound Armored Car (Hanoi 1946 Boss Target!)
function createM8GreyhoundArmoredCar(mats, hullPrim, turretPrim) {
  const armorMat = mats.byTag.Light_Tank_Armor_M24;
  const steelMat = mats.gunSteel;
  const rubberMat = new THREE.MeshStandardMaterial({ color: 0x1b1d1e, roughness: 0.88, metalness: 0.05 });

  const hullPos = uePosToThree(hullPrim.pos);
  const groundY = hullPos.y - cmToM(hullPrim.size[2]) * 0.5;
  const carGroup = new THREE.Group();
  carGroup.position.set(hullPos.x, groundY, hullPos.z);
  carGroup.rotation.y = -THREE.MathUtils.degToRad(hullPrim.rot_z || 0);

  // Local -X is front of M8 Greyhound (pointing West down the Hanoi boulevard toward player!)
  // Main lower armored chassis tub
  const lowerHull = new THREE.Mesh(new THREE.BoxGeometry(4.65, 0.62, 1.98), armorMat);
  lowerHull.position.set(0.05, 0.78, 0);
  lowerHull.castShadow = true;
  lowerHull.receiveShadow = true;

  // Sloped upper armored superstructure
  const upperHull = new THREE.Mesh(new THREE.BoxGeometry(3.85, 0.52, 1.76), armorMat);
  upperHull.position.set(0.18, 1.24, 0);
  upperHull.castShadow = true;

  // Sloped Front Glacis Nose Plate (angled toward -X!)
  const glacis = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.54, 1.84), armorMat);
  glacis.position.set(-2.06, 1.06, 0);
  glacis.rotation.z = 0.56;
  glacis.castShadow = true;

  // Armored side fenders / mudguards & storage bins
  for (const side of [-1, 1]) {
    const skirt = new THREE.Mesh(new THREE.BoxGeometry(4.40, 0.14, 0.28), armorMat);
    skirt.position.set(0.05, 1.02, side * 1.04);
    const stowBin = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.26, 0.20), armorMat);
    stowBin.position.set(0.55, 1.22, side * 0.96);
    carGroup.add(skirt, stowBin);
  }

  // Driver's armored visor slit + twin glowing headlights pointing -X
  const visor = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.14, 0.88), steelMat);
  visor.position.set(-1.68, 1.32, 0);
  carGroup.add(lowerHull, upperHull, glacis, visor);

  const lampMat = new THREE.MeshStandardMaterial({
    color: 0xfff0c4,
    emissive: 0xffd278,
    emissiveIntensity: 3.4,
    roughness: 0.2,
  });
  for (const side of [-0.74, 0.74]) {
    const lampHousing = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.10, 0.16, 10), armorMat);
    lampHousing.rotation.z = Math.PI / 2;
    lampHousing.position.set(-2.38, 1.08, side);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(0.082, 10), lampMat);
    lens.rotation.y = -Math.PI / 2;
    lens.position.set(-2.465, 1.08, side);
    const glow = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: mats.flareGlowTex,
        color: 0xffe09c,
        transparent: true,
        opacity: 0.55,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    glow.position.set(-2.55, 1.08, side);
    glow.scale.set(1.25, 1.25, 1);
    carGroup.add(lampHousing, lens, glow);
  }

  // Rear armored engine deck louvers & spare jerrycan
  const engineDeck = new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.16, 1.56), steelMat);
  engineDeck.position.set(1.52, 1.48, 0);
  const exhaust = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.95, 8), steelMat);
  exhaust.rotation.z = Math.PI / 2;
  exhaust.position.set(2.10, 1.18, 0.86);
  carGroup.add(engineDeck, exhaust);

  // 6 Heavy 6x6 Rubber-Tired Armored Wheels (3 axles x 2 sides, resting cleanly at y = 0!)
  const wheelX = [-1.76, 0.42, 1.72];
  const tireGeo = new THREE.CylinderGeometry(0.47, 0.47, 0.30, 16);
  tireGeo.rotateX(Math.PI / 2);
  const rimGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.32, 10);
  rimGeo.rotateX(Math.PI / 2);
  const hubGeo = new THREE.CylinderGeometry(0.10, 0.10, 0.35, 8);
  hubGeo.rotateX(Math.PI / 2);

  for (const wx of wheelX) {
    for (const side of [-1, 1]) {
      const wGroup = new THREE.Group();
      wGroup.position.set(wx, 0.47, side * 1.05);
      const tire = new THREE.Mesh(tireGeo, rubberMat);
      tire.castShadow = true;
      const rim = new THREE.Mesh(rimGeo, armorMat);
      const hub = new THREE.Mesh(hubGeo, steelMat);
      wGroup.add(tire, rim, hub);
      carGroup.add(wGroup);
    }
  }

  // Rotating Open-Topped Octagonal Turret (local +Z points cannon barrel so turret.lookAt(target) aims cleanly!)
  const turret = new THREE.Group();
  const turretY = turretPrim ? (uePosToThree(turretPrim.pos).y - groundY - 0.18) : 1.56;
  turret.position.set(-0.18, turretY, 0);
  // Start aiming West (-X in car local space => rotation.y = -PI/2 maps turret +Z to car -X!)
  turret.rotation.y = -Math.PI / 2;

  const tBody = new THREE.Mesh(new THREE.CylinderGeometry(0.74, 0.88, 0.56, 8), armorMat);
  tBody.position.y = 0.26;
  tBody.castShadow = true;

  const tRing = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.045, 6, 12), steelMat);
  tRing.rotation.x = Math.PI / 2;
  tRing.position.y = 0.56;

  // Gun mantlet shield facing turret +Z
  const mantlet = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.34, 0.26), armorMat);
  mantlet.position.set(0, 0.26, 0.78);

  // 37mm M6 Anti-Tank Cannon Barrel pointing along turret +Z
  const cannon = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.056, 1.85, 10), steelMat);
  cannon.rotation.x = Math.PI / 2;
  cannon.position.set(0, 0.26, 1.68);
  cannon.castShadow = true;
  const recoilCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.052, 0.65, 8), armorMat);
  recoilCyl.rotation.x = Math.PI / 2;
  recoilCyl.position.set(0, 0.18, 1.10);

  // Coaxial .30-cal MG right beside 37mm cannon
  const coaxMg = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.022, 0.78, 8), steelMat);
  coaxMg.rotation.x = Math.PI / 2;
  coaxMg.position.set(0.20, 0.24, 1.18);

  // Radio whip antenna on rear of turret
  const antenna = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.010, 1.95, 5), steelMat);
  antenna.position.set(-0.48, 1.25, -0.52);

  // Cannon / Coaxial Muzzle Flash Cone & Light (for living combat bursts!)
  const muzzleFlash = new THREE.Mesh(
    new THREE.ConeGeometry(0.22, 0.78, 7),
    new THREE.MeshBasicMaterial({ color: 0xffd274, transparent: true, opacity: 0.0 })
  );
  muzzleFlash.rotation.x = Math.PI / 2;
  muzzleFlash.position.set(0, 0.26, 2.75);

  turret.add(tBody, tRing, mantlet, cannon, recoilCyl, coaxMg, antenna, muzzleFlash);
  carGroup.add(turret);

  // Merge static hull/wheels and static turret sub-parts by material (36 -> 6 draws while keeping turret rotation & muzzleFlash!)
  mergeStaticGroupByMaterial(turret, muzzleFlash);
  mergeStaticGroupByMaterial(carGroup, turret);

  return {
    group: carGroup,
    pos: new THREE.Vector3(hullPos.x, groundY + 0.9, hullPos.z),
    turret,
    hp: 100,
    destroyed: false,
    fireTimer: 2.0,
    muzzleLocal: new THREE.Vector3(0, 0.26, 2.62),
    muzzleFlash,
  };
}

// ============================================================================
// MAIN DUAL-THEATER WORLD BUILDER (Disposable worldGroup, Instanced 60 FPS!)
// ============================================================================
export function buildTheaterWorld(scene, mats, theaterId, mapData) {
  const isHanoi = theaterId === 'hanoi_1946';
  const worldGroup = new THREE.Group();
  worldGroup.name = `World_${theaterId}`;
  scene.add(worldGroup);

  const floorBoxes = [];
  const wallColliders = [];
  const breachableWalls = [];
  const lightingZones = [];
  const coverNodes = [];
  const emberLights = [];
  const lightAnchors = [];
  const fireSprites = [];

  const rnd = seededRand(isHanoi ? 19461219 : 19540506);

  // Instanced scatter transform collectors (keeps Draw Calls ultra low for 60 FPS!)
  const sandbagTransforms = [];
  const duckboardTransforms = [];
  const logTransforms = [];
  const stakeTransforms = [];
  const wireTransforms = [];
  const puddleTransforms = [];
  const crateTransforms = [];
  const pilasterTransforms = [];
  const rubbleTransforms = [];
  const debrisPlankTransforms = [];
  const grassTuftTransforms = [];

  // Static world geometry batcher (collapses ~155 static primitives + shutters + barricades into ~10-14 batched meshes!)
  const theaterCenterX = isHanoi ? 38 : 66;
  const theaterCenterZ = isHanoi ? -29 : -43;
  const staticBatcher = createStaticWorldBatcher(theaterCenterX, theaterCenterZ);

  // Configure Atmosphere, Atmospheric SkyDome Gradient, Fog & PMREM IBL Environment Reflections
  scene.environment = mats.envNight;
  if (isHanoi) {
    scene.background = new THREE.Color(0x1b2633);
    scene.fog = new THREE.FogExp2(0x232f3b, 0.0145);
  } else {
    scene.background = new THREE.Color(0x162434);
    scene.fog = new THREE.FogExp2(0x1e2a36, 0.0155);
  }

  // Atmospheric BackSide SkyDome Sphere (radius = 240m encompasses both mountain rings cleanly, fog: false!)
  const skyDomeMat = mats.skyDomeNightMat || new THREE.MeshBasicMaterial({
    map: mats.skyNightTex || null,
    color: 0xffffff,
    side: THREE.BackSide,
    fog: false,
    depthWrite: false,
  });
  const skyDome = new THREE.Mesh(new THREE.SphereGeometry(240, 32, 18), skyDomeMat);
  skyDome.position.set(isHanoi ? 38 : 70, isHanoi ? 0 : 4, isHanoi ? -29 : -42.5);
  skyDome.renderOrder = -10;
  skyDome.castShadow = false;
  skyDome.receiveShadow = false;
  skyDome.frustumCulled = false;
  skyDome.userData.isSkyDome = true;
  worldGroup.add(skyDome);

  // --------------------------------------------------------------------------
  // 1. CONTINUOUS TERRAIN / CITY SURROUND & DISTANT SILHOUETTES (Zero Void!)
  // --------------------------------------------------------------------------
  if (isHanoi) {
    // Rain-slicked colonial street apron extending beyond playable bounds
    const cityGround = new THREE.Mesh(
      applyWorldScaleBoxUVs(new THREE.BoxGeometry(190, 0.4, 150), 190, 0.4, 150, 2.6),
      mats.cobbleFloorMat
    );
    cityGround.position.set(38, -0.62, -29);
    cityGround.castShadow = false;
    cityGround.receiveShadow = true;
    worldGroup.add(cityGround);

    // Distant 1946 Hanoi pitched-roof colonial shophouse skyline silhouettes + faint shuttered oil-lamp window slits (8 -> 2 draws!)
    const skylineMat = new THREE.MeshStandardMaterial({
      color: 0x1b222a,
      roughness: 0.96,
      metalness: 0.02,
      fog: true,
    });
    const windowSlitMat = new THREE.MeshStandardMaterial({
      color: 0xd99244,
      emissive: 0xa85f1c,
      emissiveIntensity: 0.65,
      roughness: 0.8,
      metalness: 0.0,
      fog: true,
    });

    const skylineBodyGeos = [];
    const skylineWindowGeos = [];

    // [cx, cz, wX, hWall, dZ, ridgeH, ridgeAlongZ, faceDirX, faceDirZ]
    const colonialSkylineBlocks = [
      // East street-end colonial block silhouettes (framed prominently down the boulevard!)
      [82, -29.0, 12, 9.6, 13.0, 2.8, true, -1, 0],
      [84, -42.5, 13, 11.4, 15.0, 3.2, true, -1, 0],
      [83, -15.5, 12, 10.6, 14.5, 2.9, true, -1, 0],
      [94, -35.0, 14, 13.2, 24.0, 3.6, true, -1, 0],
      [94, -20.0, 14, 12.2, 22.0, 3.4, true, -1, 0],
      // West horizon blocks behind spawn
      [-12, -29.0, 14, 10.2, 26.0, 3.0, true, 1, 0],
      [-10, -48.0, 14, 12.0, 18.0, 3.1, true, 1, 0],
      [-10, -10.0, 14, 11.5, 18.0, 3.0, true, 1, 0],
      // North distant shophouse roofs
      [22, -68.0, 28, 11.2, 14.0, 3.2, false, 0, 1],
      [52, -68.0, 30, 12.6, 15.0, 3.6, false, 0, 1],
      [78, -56.0, 16, 12.8, 16.0, 3.4, false, -1, 1],
      // South distant shophouse roofs
      [22, 12.0, 28, 10.8, 14.0, 3.0, false, 0, -1],
      [52, 12.0, 30, 12.2, 15.0, 3.4, false, 0, -1],
      [78, 0.0, 16, 12.4, 16.0, 3.2, false, -1, -1],
    ];

    for (let bi = 0; bi < colonialSkylineBlocks.length; bi++) {
      const [bx, bz, bw, bh, bd, ridgeH, ridgeAlongZ, fdx, fdz] = colonialSkylineBlocks[bi];
      // Lower colonial masonry body
      const body = new THREE.BoxGeometry(bw, bh, bd);
      body.translate(bx, bh * 0.5 - 0.5, bz);
      skylineBodyGeos.push(body);

      // Pitched terracotta-style gable roof prism atop each shophouse silhouette
      const span = ridgeAlongZ ? bw : bd;
      const runLen = ridgeAlongZ ? bd : bw;
      const rShape = new THREE.Shape();
      rShape.moveTo(-span * 0.53, 0);
      rShape.lineTo(span * 0.53, 0);
      rShape.lineTo(0, ridgeH);
      rShape.closePath();
      const roof = new THREE.ExtrudeGeometry(rShape, { depth: runLen * 1.02, bevelEnabled: false });
      roof.translate(0, 0, -runLen * 0.51);
      if (!ridgeAlongZ) roof.rotateY(Math.PI / 2);
      roof.translate(bx, bh - 0.52, bz);
      skylineBodyGeos.push(roof);

      // Stepped colonial parapet / roof chimney accent
      const chimney = new THREE.BoxGeometry(1.1, 1.8, 1.1);
      chimney.translate(bx + (bi % 2 === 0 ? 1.8 : -1.8), bh + ridgeH * 0.55, bz + ((bi % 3) - 1) * 2.2);
      skylineBodyGeos.push(chimney);

      // Sparse faint shuttered warm oil-lamp window slits facing the boulevard
      if (fdx !== 0 || fdz !== 0) {
        const winCount = 2 + (bi % 3);
        for (let w = 0; w < winCount; w++) {
          if (rnd() > 0.62) continue;
          const frac = (w / Math.max(1, winCount - 1) - 0.5) * (ridgeAlongZ ? bd * 0.58 : bw * 0.58);
          const wy = 4.6 + (w % 2) * 2.6 + (rnd() - 0.5) * 0.35;
          if (wy > bh - 1.2) continue;
          const slit = new THREE.BoxGeometry(fdx !== 0 ? 0.12 : 0.28, 0.72, fdz !== 0 ? 0.12 : 0.28);
          const wx = fdx !== 0 ? bx + fdx * (bw * 0.5 + 0.08) : bx + frac;
          const wz = fdz !== 0 ? bz + fdz * (bd * 0.5 + 0.08) : bz + frac;
          slit.translate(wx, wy, wz);
          skylineWindowGeos.push(slit);
        }
      }
    }

    const skylineMesh = new THREE.Mesh(mergeGeometriesSimple(skylineBodyGeos), skylineMat);
    skylineMesh.castShadow = false;
    skylineMesh.receiveShadow = false;
    worldGroup.add(skylineMesh);
    for (const g of skylineBodyGeos) g.dispose();

    if (skylineWindowGeos.length > 0) {
      const slitMesh = new THREE.Mesh(mergeGeometriesSimple(skylineWindowGeos), windowSlitMat);
      slitMesh.castShadow = false;
      slitMesh.receiveShadow = false;
      worldGroup.add(slitMesh);
      for (const g of skylineWindowGeos) g.dispose();
    }
  } else {
    // Sloped Northwest red-clay hillside terrain rising smoothly from Act 1 (0.7m) to Act 4 Summit (13.7m)
    const terrGeo = new THREE.PlaneGeometry(340, 240, 42, 30);
    terrGeo.rotateX(-Math.PI / 2);
    const tp = terrGeo.attributes.position;
    for (let i = 0; i < tp.count; i++) {
      const wx = tp.getX(i) + 68;
      const wz = tp.getZ(i) - 42.5;
      // Follow Hill A1 longitudinal slope profile cleanly below trench floors
      const tX = THREE.MathUtils.clamp((wx - 5.0) / 128.0, 0, 1);
      let h = -0.35 + tX * 13.3;
      // Subtle lateral hill dropoff north/south of main ridge
      const lat = Math.abs(wz + 42.5);
      h -= Math.max(0, lat - 22) * 0.14;
      // Organic hillside undulation
      h += Math.sin(wx * 0.09) * Math.cos(wz * 0.11) * 0.45;
      tp.setY(i, h);
    }
    terrGeo.computeVertexNormals();
    const uvAttr = terrGeo.attributes.uv;
    for (let i = 0; i < uvAttr.count; i++) {
      uvAttr.setXY(i, uvAttr.getX(i) * 44, uvAttr.getY(i) * 32);
    }
    const terrainBase = new THREE.Mesh(terrGeo, mats.clayWallMat);
    terrainBase.position.set(68, -0.45, -42.5);
    terrainBase.castShadow = false;
    terrainBase.receiveShadow = true;
    worldGroup.add(terrainBase);

    // 2 Continuous Open-Ended Cylindrical Muong Thanh Horizon Mountain Ridge Ribbons (18 pyramid cones -> 2 smooth fBm ribbons!)
    function createHorizonMountainRibbon(rTop, rBot, height, baseY, harmonics, baseHex, topHex) {
      const geo = new THREE.CylinderGeometry(rTop, rBot, height, 96, 6, true);
      const pos = geo.attributes.position;
      const colors = new Float32Array(pos.count * 3);
      const cBase = new THREE.Color(baseHex);
      const cTop = new THREE.Color(topHex);
      const cTmp = new THREE.Color();

      for (let i = 0; i < pos.count; i++) {
        const vx = pos.getX(i);
        const vy = pos.getY(i);
        const vz = pos.getZ(i);
        const theta = Math.atan2(vz, vx);
        const vNorm = THREE.MathUtils.clamp((vy + height * 0.5) / height, 0.0, 1.0);

        // Smooth multi-octave periodic fBm rolling Northwest highland mountain crest (ZERO sharp triangles or pyramids!)
        let crest = 0.54;
        for (let hIdx = 0; hIdx < harmonics.length; hIdx++) {
          const [freq, amp, phase] = harmonics[hIdx];
          crest += amp * Math.sin(freq * theta + phase);
        }
        crest = THREE.MathUtils.clamp(crest, 0.24, 1.05);

        // Subtle organic valley spur radial modulation
        const rMod = 1.0 + 0.038 * Math.sin(4.0 * theta + vNorm * 1.4) + 0.022 * Math.cos(9.0 * theta - 0.6);
        const finalY = baseY + Math.pow(vNorm, 0.92) * height * crest;
        pos.setXYZ(i, vx * rMod, finalY, vz * rMod);

        // Soft vertical atmospheric mist fade from valley fog (#a8bcc8) up to muted slate slope (#536b7a)
        const gradT = Math.pow(vNorm, 0.85);
        cTmp.copy(cBase).lerp(cTop, gradT);
        colors[i * 3 + 0] = cTmp.r;
        colors[i * 3 + 1] = cTmp.g;
        colors[i * 3 + 2] = cTmp.b;
      }

      geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
      geo.computeVertexNormals();
      return geo;
    }

    const ridgeMat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      color: 0xffffff,
      roughness: 0.99,
      metalness: 0.0,
      envMapIntensity: 0.12,
      side: THREE.BackSide,
      fog: true,
    });

    // Inner Muong Thanh basin rolling hills (118m..126m radius)
    const innerRidgeGeo = createHorizonMountainRibbon(
      118, 126, 26, 2.0,
      [
        [3, 0.19, 0.55],
        [5, 0.12, -0.80],
        [9, 0.075, 1.90],
        [13, 0.042, 0.40],
        [19, 0.022, -0.60],
      ],
      0xa8bcc8,
      0x536b7a
    );
    const innerRidge = new THREE.Mesh(innerRidgeGeo, ridgeMat);
    innerRidge.position.set(70, 0, -42.5);
    innerRidge.castShadow = false;
    innerRidge.receiveShadow = false;
    worldGroup.add(innerRidge);

    // Outer distant Northwest highland mountain range behind inner ridge (136m..144m radius)
    const outerRidgeGeo = createHorizonMountainRibbon(
      136, 144, 34, 2.5,
      [
        [2, 0.21, 1.65],
        [6, 0.13, 0.35],
        [11, 0.08, -1.35],
        [17, 0.045, 2.15],
        [23, 0.020, 0.85],
      ],
      0xb4c7d2,
      0x67808f
    );
    const outerRidge = new THREE.Mesh(outerRidgeGeo, ridgeMat);
    outerRidge.position.set(70, 0, -42.5);
    outerRidge.castShadow = false;
    outerRidge.receiveShadow = false;
    worldGroup.add(outerRidge);
  }

  // --------------------------------------------------------------------------
  // 2. BUILD ALL PRIMITIVES FROM MAP JSON + ARCHITECTURAL & ORGANIC DRESSING
  // --------------------------------------------------------------------------
  let hullPrim = null;
  let turretPrim = null;
  const primitives = mapData?.primitives || [];

  for (let idx = 0; idx < primitives.length; idx++) {
    const p = primitives[idx];
    const sx = cmToM(p.size[0]);
    const sy = cmToM(p.size[2]); // UE Z -> Three Y
    const sz = cmToM(p.size[1]); // UE Y -> Three Z
    const pos = uePosToThree(p.pos);
    const rotY = -THREE.MathUtils.degToRad(p.rot_z || 0);
    const role = p.role || '';
    const tag = p.material_tag || 'Clay_Mud';
    const id = p.id || `PRIM_${idx}`;

    // Defer M8 Greyhound hull & turret to dedicated high-detail 6x6 vehicle builder
    if (role === 'armored_car_wreck') {
      if (id.includes('Turret')) {
        turretPrim = p;
      } else {
        hullPrim = p;
        const c = Math.abs(Math.cos(rotY));
        const s = Math.abs(Math.sin(rotY));
        const hx = (sx * c + sz * s) * 0.45;
        const hz = (sx * s + sz * c) * 0.45;
        wallColliders.push({
          minX: pos.x - hx, maxX: pos.x + hx,
          minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
          minZ: pos.z - hz, maxZ: pos.z + hz,
          id, role, disabled: false,
        });
      }
      continue;
    }

    // Hero Landmark: Charred Splintered Banyan Stump (A3_Hero_BanyanStump)
    if (id === 'A3_Hero_BanyanStump' || role === 'high_cover_landmark_banyan') {
      const banyan = createCharredBanyanStump(mats, pos, sx, sy, sz);
      worldGroup.add(banyan);
      wallColliders.push({
        minX: pos.x - sx * 0.46, maxX: pos.x + sx * 0.46,
        minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
        minZ: pos.z - sz * 0.46, maxZ: pos.z + sz * 0.46,
        id, role, disabled: false,
      });
      continue;
    }

    // Burning Barricade Ember Piles (Hanoi 1946 2200K Firelight — Matte Charred Ash + Ember Fissures + Billowing Flame/Smoke!)
    if (role === 'burning_ember_prop') {
      const emberGroup = new THREE.Group();
      emberGroup.position.set(pos.x, pos.y - sy * 0.5, pos.z);
      emberGroup.rotation.y = rotY;

      // Flattened low matte charred ash & glowing ember-fissure bed (batched into staticBatcher!)
      const coalGeo = createOrganicMudMoundGeometry(sx * 0.92, sy * 0.40, sz * 0.92, idx + 77);
      const coalMat = mats.emberCoalMat || mats.charredBarkMat;
      const coalTmp = new THREE.Group();
      coalTmp.position.copy(emberGroup.position);
      coalTmp.rotation.y = rotY;
      const coal = new THREE.Mesh(coalGeo, coalMat);
      coal.position.y = sy * 0.14;
      coal.castShadow = false;
      coal.receiveShadow = true;
      coalTmp.add(coal);

      // Crossed charred rubble timbers nestled low across the smoldering ash bed (batched into staticBatcher!)
      for (let k = 0; k < 6; k++) {
        const ang = (k / 6) * Math.PI * 2 + (rnd() - 0.5) * 0.45;
        const beamLen = 0.72 + rnd() * 0.44;
        const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.068, beamLen, 6), mats.charredBarkMat);
        beam.position.set(Math.cos(ang) * 0.18, 0.10 + (k % 3) * 0.045, Math.sin(ang) * 0.18);
        beam.rotation.set(1.22 + (rnd() - 0.5) * 0.25, ang, 0.35 + (rnd() - 0.5) * 0.30);
        beam.castShadow = false;
        beam.receiveShadow = true;
        coalTmp.add(beam);
      }
      staticBatcher.addGroup(coalTmp, false);

      // Soft low base coal glow halo
      const coalHalo = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: mats.emberGlowTex,
          color: 0xff6218,
          transparent: true,
          opacity: 0.36,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      coalHalo.position.set(0, 0.28, 0);
      coalHalo.scale.set(1.35, 0.72, 1);
      emberGroup.add(coalHalo);

      // 2 Layered vertically-stretched organic flame tongues (HDR-boosted fireSpriteTex, AdditiveBlending -> Optical Halation!)
      const flameTex = mats.fireSpriteTex || mats.emberGlowTex;
      const flameSpecs = [
        { ox: 0.0, oy: 0.62, oz: 0.0, sx: 0.90, sy: 1.48, rgb: [2.2, 1.55, 0.72], op: 0.86 },
        { ox: -0.14, oy: 0.50, oz: 0.08, sx: 0.78, sy: 1.24, rgb: [1.95, 0.85, 0.24], op: 0.66 },
      ];
      for (const fs of flameSpecs) {
        const flame = new THREE.Sprite(
          new THREE.SpriteMaterial({
            map: flameTex,
            color: new THREE.Color().setRGB(fs.rgb[0], fs.rgb[1], fs.rgb[2]),
            transparent: true,
            opacity: fs.op,
            blending: THREE.AdditiveBlending,
            depthWrite: false,
            toneMapped: false,
          })
        );
        flame.position.set(fs.ox, fs.oy, fs.oz);
        flame.scale.set(fs.sx, fs.sy, 1);
        flame.userData.type = 'flame';
        emberGroup.add(flame);
        fireSprites.push({
          sprite: flame,
          type: 'flame',
          baseScaleX: fs.sx,
          baseScaleY: fs.sy,
          baseY: fs.oy,
          baseOpacity: fs.op,
          phase: idx * 1.9 + fs.oy * 3.1,
        });
      }

      // Soft rising dark charcoal smoke plume above the campfire
      const smoke = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: mats.smokeTex,
          color: 0x36302b,
          transparent: true,
          opacity: 0.40,
          depthWrite: false,
        })
      );
      smoke.position.set(0.0, 1.42, 0.0);
      smoke.scale.set(1.55, 1.85, 1);
      smoke.userData.type = 'smoke';
      emberGroup.add(smoke);
      fireSprites.push({
        sprite: smoke,
        type: 'smoke',
        baseScaleX: 1.55,
        baseScaleY: 1.85,
        baseY: 1.42,
        baseOpacity: 0.40,
        phase: idx * 2.3,
      });

      // Register in dynamic PointLight anchor pool (eliminates excess per-frame shader lights!)
      lightAnchors.push({
        pos: new THREE.Vector3(pos.x, pos.y + 0.95, pos.z),
        color: 0xff842d,
        baseIntensity: 24,
        distance: 18,
        decay: 1.6,
        flicker: true,
        priority: 2,
      });

      worldGroup.add(emberGroup);
      continue;
    }

    // Colonial Green Louvered Wooden Shutters (Hanoi 1946 — 30% crooked/broken off hinges for war-torn realism!)
    if (role === 'wooden_shutter') {
      const shutter = createColonialShutterGroup(mats, sx, sy, sz);
      shutter.position.copy(pos);
      shutter.rotation.y += rotY;
      if (rnd() < 0.32) {
        // War-damaged shutter hanging crooked off one iron strap hinge
        shutter.rotation.z = (rnd() > 0.5 ? 1 : -1) * (0.14 + rnd() * 0.22);
        shutter.rotation.x = (rnd() - 0.5) * 0.14;
        shutter.position.y -= 0.05 + rnd() * 0.05;
      }
      staticBatcher.addGroup(shutter, false);
      continue;
    }

    // Sandbag Low Cover / Pillbox Sandbag Walls: batched recessed core + instanced sculpted 3D burlap sandbags!
    const isSandbagStack = (role === 'low_cover_sandbag' || (role === 'low_cover_barricade' && tag === 'Sandbag_Wet'));
    if (isSandbagStack) {
      // Recessed inner earth/burlap core batched into 1 shadow-casting static mesh (prevents micro-gaps & casts crisp shadow!)
      const coreGeo = applyWorldScaleBoxUVs(new THREE.BoxGeometry(sx * 0.82, sy * 0.86, sz * 0.82), sx, sy, sz, 1.4);
      staticBatcher.addBoxTransform(coreGeo, mats.sandbagMat, pos.x, pos.y, pos.z, rotY, true, true);

      packSandbagsIntoBox(sandbagTransforms, pos.x, pos.y, pos.z, sx, sy, sz, rotY, rnd);

      // Ground exterior sandbag bases with scattered dirt/rubble clods & sparse scrub tufts (eliminates floating look!)
      const baseTopY = pos.y - sy * 0.5;
      const span = Math.max(sx, sz);
      const baseItems = Math.min(5, Math.max(2, Math.floor(span / 1.1)));
      const rubblePalette = isHanoi ? [0x826554, 0x6f584a, 0x98826b, 0x5d4c42] : [0x684333, 0x563628, 0x7a5640, 0x4d3428];
      for (let k = 0; k < baseItems; k++) {
        const ang = rnd() * Math.PI * 2;
        const rad = 0.28 + rnd() * (Math.min(sx, sz) * 0.48 + 0.35);
        const rx = pos.x + Math.cos(ang) * (sx * 0.45 + 0.22 * rnd());
        const rz = pos.z + Math.sin(ang) * (sz * 0.45 + 0.22 * rnd());
        rubbleTransforms.push({
          x: rx,
          y: baseTopY,
          z: rz,
          rx: (rnd() - 0.5) * 0.6,
          ry: rnd() * Math.PI * 2,
          rz: (rnd() - 0.5) * 0.6,
          sx: 0.75 + rnd() * 1.15,
          sy: 0.55 + rnd() * 0.75,
          sz: 0.75 + rnd() * 1.15,
          tint: rubblePalette[Math.floor(rnd() * rubblePalette.length)],
        });
        if (!isHanoi && !id.includes('Bunker') && rnd() < 0.55) {
          grassTuftTransforms.push({
            x: pos.x + (rnd() - 0.5) * (sx + 0.65),
            y: baseTopY - 0.02,
            z: pos.z + (rnd() - 0.5) * (sz + 0.65),
            ry: rnd() * Math.PI * 2,
            sx: 0.85 + rnd() * 0.55,
            sy: 0.75 + rnd() * 0.55,
            sz: 0.85 + rnd() * 0.55,
            tint: rnd() > 0.4 ? 0xd2cab4 : 0xa89f88,
          });
        }
        void rad;
      }

      const c = Math.abs(Math.cos(rotY));
      const s = Math.abs(Math.sin(rotY));
      const hx = (sx * c + sz * s) * 0.47;
      const hz = (sx * s + sz * c) * 0.47;
      wallColliders.push({
        minX: pos.x - hx, maxX: pos.x + hx,
        minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
        minZ: pos.z - hz, maxZ: pos.z + hz,
        id, role, disabled: false,
      });
      continue;
    }

    // Cluttered Hanoi 1946 Timber & Furniture Street Barricades (batched into staticBatcher!)
    if (role === 'low_cover_barricade' && tag === 'Barricade_Timber_Furniture') {
      const barGroup = createHanoiTimberBarricadeDressing(mats, sx, sy, sz, idx + 460);
      barGroup.position.copy(pos);
      barGroup.rotation.y = rotY;
      staticBatcher.addGroup(barGroup, true);

      // Anchor barricade flanks with a small staggered cluster of sandbags + splintered wood/brick debris!
      packSandbagsIntoBox(
        sandbagTransforms,
        pos.x + Math.sin(rotY) * 0.35,
        pos.y - sy * 0.14,
        pos.z + Math.cos(rotY) * 0.35,
        Math.min(sx, 0.72),
        sy * 0.72,
        Math.min(sz, 1.45),
        rotY,
        rnd
      );

      const barBaseY = pos.y - sy * 0.5;
      for (let k = 0; k < 5; k++) {
        debrisPlankTransforms.push({
          x: pos.x + (rnd() - 0.5) * (sx + 1.8),
          y: barBaseY + 0.01,
          z: pos.z + (rnd() - 0.5) * (sz + 1.6),
          rx: (rnd() - 0.5) * 0.14,
          ry: rnd() * Math.PI * 2,
          rz: (rnd() - 0.5) * 0.12,
          sx: 0.7 + rnd() * 1.1,
          sy: 0.8 + rnd() * 0.6,
          sz: 0.7 + rnd() * 0.9,
          tint: k % 2 === 0 ? 0xc8b298 : 0x9b826a,
        });
        rubbleTransforms.push({
          x: pos.x + (rnd() - 0.5) * (sx + 1.6),
          y: barBaseY,
          z: pos.z + (rnd() - 0.5) * (sz + 1.4),
          rx: (rnd() - 0.5) * 0.5,
          ry: rnd() * Math.PI * 2,
          rz: (rnd() - 0.5) * 0.5,
          sx: 0.8 + rnd() * 1.1,
          sy: 0.6 + rnd() * 0.7,
          sz: 0.8 + rnd() * 1.1,
          tint: k % 2 === 0 ? 0x8e6b58 : 0x6c5346,
        });
      }

      const c = Math.abs(Math.cos(rotY));
      const s = Math.abs(Math.sin(rotY));
      const hx = (sx * c + sz * s) * 0.46;
      const hz = (sx * s + sz * c) * 0.46;
      wallColliders.push({
        minX: pos.x - hx, maxX: pos.x + hx,
        minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
        minZ: pos.z - hz, maxZ: pos.z + hz,
        id, role, disabled: false,
      });
      continue;
    }

    // Breachable 14cm Colonial Plaster-Brick Walls (Hanoi 1946 duc tuong thong nha!)
    const isBreachable = role === 'breachable_brick_wall' || id.includes('Breach');
    if (isBreachable) {
      const bGroup = new THREE.Group();
      bGroup.position.copy(pos);
      bGroup.rotation.y = rotY;

      const wallGeo = applyWorldScaleBoxUVs(new THREE.BoxGeometry(sx, sy, sz), sx, sy, sz, 1.8);
      const wallMesh = new THREE.Mesh(wallGeo, mats.byTag[tag] || mats.byTag.Colonial_Plaster_Brick_1946);
      wallMesh.castShadow = false;
      wallMesh.receiveShadow = true;
      bGroup.add(wallMesh);

      // Diegetic cracked-mortar & white chalk tactical sapper X-cue merged for BOTH faces (1 draw call!)
      const cueW = Math.max(sx, sz) * 0.92;
      const cueH = Math.min(sy * 0.78, 1.65);
      const cueGeoA = new THREE.PlaneGeometry(cueW, cueH);
      const cueGeoB = new THREE.PlaneGeometry(cueW, cueH);
      const thinAlongX = sx < sz;
      const offset = (thinAlongX ? sx : sz) * 0.5 + 0.014;

      if (thinAlongX) {
        cueGeoA.rotateY(Math.PI / 2);
        cueGeoA.translate(offset, -0.08, 0);
        cueGeoB.rotateY(-Math.PI / 2);
        cueGeoB.translate(-offset, -0.08, 0);
      } else {
        cueGeoA.translate(0, -0.08, offset);
        cueGeoB.rotateY(Math.PI);
        cueGeoB.translate(0, -0.08, -offset);
      }
      const cueMerged = new THREE.Mesh(mergeGeometriesSimple([cueGeoA, cueGeoB]), mats.breachCueMat);
      cueGeoA.dispose();
      cueGeoB.dispose();
      bGroup.add(cueMerged);

      const colliderIndex = wallColliders.length;
      wallColliders.push({
        minX: pos.x - sx * 0.5, maxX: pos.x + sx * 0.5,
        minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
        minZ: pos.z - sz * 0.5, maxZ: pos.z + sz * 0.5,
        id, role, disabled: false,
      });

      bGroup.userData = { isBreachable: true, breachId: id, colliderIndex };
      wallMesh.userData = bGroup.userData;
      cueMerged.userData = bGroup.userData;

      worldGroup.add(bGroup);
      breachableWalls.push({
        id,
        mesh: bGroup,
        colliderIndex,
        pos: pos.clone(),
        size: new THREE.Vector3(sx, sy, sz),
        hp: 100,
        breached: false,
        linkedBreachId: id,
      });
      continue;
    }

    // Standard, Sculpted Organic, and Architectural Primitives
    const isFloor =
      role === 'trench_floor' ||
      role === 'firing_step' ||
      role === 'bunker_floor' ||
      role === 'street_floor' ||
      role === 'interior_floor' ||
      role === 'stair_step';

    let geo;
    let mat;

    if (role === 'low_cover_mud_mound' || role === 'trench_berm_base') {
      geo = createOrganicMudMoundGeometry(sx, sy, sz, idx * 31 + 1954);
      mat = mats.clayWallMat;
    } else if (role === 'trench_wall_clay') {
      geo = createOrganicTrenchWallGeometry(sx, sy, sz, idx * 17 + 5405, pos.x, pos.z);
      mat = mats.clayWallMat;
    } else if (p.shape === 'cylinder') {
      geo = new THREE.CylinderGeometry(sx * 0.46, sx * 0.54, sy, 12);
      mat = mats.byTag[tag] || mats.clayWallMat;
    } else {
      const tileScale = tag === 'Cobble_Wet' ? 2.6 : tag === 'Colonial_Tile' ? 2.4 : (isHanoi && tag === 'Brick_Masonry' && role !== 'roof_colonial_tile') ? 3.2 : 2.0;
      geo = applyWorldScaleBoxUVs(new THREE.BoxGeometry(sx, sy, sz), sx, sy, sz, tileScale);
      if (isFloor && tag === 'Clay_Mud') {
        mat = mats.mudFloorMat;
      } else if (!isHanoi && id.startsWith('A4_Bunker_') && tag === 'Brick_Masonry' && mats.bunkerBrickMat) {
        // Dark damp underground masonry for Act 4 Ham Ngam interior -> iconic Bodycam dark-doorway -> blazing-dawn contrast!
        mat = mats.bunkerBrickMat;
      } else if (
        isHanoi &&
        tag === 'Brick_Masonry' &&
        (role === 'high_cover_colonial_wall' || (role === 'low_cover_barricade' && p.sector !== 'boulevard')) &&
        mats.colonialFacadeMat
      ) {
        // Authentic 1946 Hanoi French-colonial ochre-yellow lime plaster facades & balcony parapets!
        mat = mats.colonialFacadeMat;
      } else {
        mat = mats.byTag[tag] || mats.clayWallMat;
      }
    }

    let placeX = pos.x;
    let placeY = pos.y;
    let placeZ = pos.z;
    let placeRotY = rotY;

    // Crack open Act 2 Pillbox wood door ajar on hinges so players can storm right inside!
    if (role === 'penetrable_wood_door') {
      placeRotY = rotY - 0.92;
      placeX -= sx * 0.35;
      placeZ -= sx * 0.28;
    }

    const isAct4BunkerRoof = role === 'bunker_roof' && String(id || '').startsWith('A4_');
    const shouldCastShadow = isAct4BunkerRoof || (!isFloor && role !== 'roof_colonial_tile' && role !== 'bunker_roof' && role !== 'prop_crate_80cm');
    // Batch all static non-breachable world geometry by (material, castShadow) -> cuts ~155 draws down to ~10-14!
    staticBatcher.addBoxTransform(geo, mat, placeX, placeY, placeZ, placeRotY, shouldCastShadow, true);

    // Register Walkable Floors & Solid Wall Colliders
    if (isFloor) {
      floorBoxes.push({
        minX: pos.x - sx * 0.52,
        maxX: pos.x + sx * 0.52,
        minZ: pos.z - sz * 0.52,
        maxZ: pos.z + sz * 0.52,
        topY: pos.y + sy * 0.5,
        role,
        id,
      });

      // Scatter Instanced Wooden Duckboards & Reflective Wet Puddles on Hill A1 Trench Floors!
      const floorTopY = pos.y + sy * 0.5;
      if (!isHanoi && role === 'trench_floor' && tag === 'Clay_Mud') {
        const isNarrowTrench = Math.min(sx, sz) <= 3.2 && Math.max(sx, sz) >= 2.2;
        if (isNarrowTrench) {
          const alongX = sx >= sz;
          const len = alongX ? sx : sz;
          const count = Math.max(1, Math.min(12, Math.floor(len / 1.75)));
          for (let k = 0; k < count; k++) {
            const frac = count === 1 ? 0 : (k / (count - 1) - 0.5) * (len - 1.4);
            const dx = pos.x + (alongX ? frac : (rnd() - 0.5) * 0.16);
            const dz = pos.z + (alongX ? (rnd() - 0.5) * 0.16 : frac);
            duckboardTransforms.push({
              x: dx,
              y: floorTopY - 0.018,
              z: dz,
              rx: (rnd() - 0.5) * 0.04,
              ry: (alongX ? 0 : Math.PI / 2) + (rnd() - 0.5) * 0.09,
              rz: (rnd() - 0.5) * 0.04,
              sx: 0.95 + rnd() * 0.12,
              sy: 1.0,
              sz: 0.92 + rnd() * 0.12,
              tint: k % 2 === 0 ? 0xffffff : 0xdccbb8,
            });
          }
        }
        // Scatter organic reflective rainwater puddles across mud floors & crater slope
        const pCount = Math.min(5, Math.max(1, Math.floor((sx * sz) / 28)));
        for (let k = 0; k < pCount; k++) {
          puddleTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.4, sx - 1.2),
            y: floorTopY + 0.014,
            z: pos.z + (rnd() - 0.5) * Math.max(0.4, sz - 1.2),
            ry: rnd() * Math.PI * 2,
            sx: 0.65 + rnd() * 1.25,
            sy: 1.0,
            sz: 0.55 + rnd() * 1.10,
          });
        }

        // Scatter blasted mud clods, shrapnel planks & crater scrub across Hill A1 floors & open slopes!
        const mudClodCount = isNarrowTrench ? Math.min(6, Math.max(2, Math.floor(Math.max(sx, sz) / 2.2))) : Math.min(6, Math.max(2, Math.floor((sx * sz) / 24)));
        const mudTints = [0x684333, 0x563628, 0x7a513d, 0x4b2f23];
        for (let k = 0; k < mudClodCount; k++) {
          // Keep narrow trench mud clods hugging side drainage edges so duckboards remain clean & walkable
          const latFrac = isNarrowTrench ? ((k % 2 === 0 ? 1 : -1) * (0.34 + rnd() * 0.14)) : (rnd() - 0.5) * 0.86;
          const lonFrac = (rnd() - 0.5) * 0.88;
          const cx = pos.x + (sx >= sz ? lonFrac * sx : latFrac * sx);
          const cz = pos.z + (sx >= sz ? latFrac * sz : lonFrac * sz);
          rubbleTransforms.push({
            x: cx,
            y: floorTopY,
            z: cz,
            rx: (rnd() - 0.5) * 0.6,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.6,
            sx: 0.72 + rnd() * 1.05,
            sy: 0.50 + rnd() * 0.72,
            sz: 0.72 + rnd() * 1.05,
            tint: mudTints[Math.floor(rnd() * mudTints.length)],
          });
        }
        if (rnd() < 0.72) {
          const plankCount = isNarrowTrench ? 2 : Math.min(4, Math.max(1, Math.floor((sx * sz) / 48)));
          for (let k = 0; k < plankCount; k++) {
            debrisPlankTransforms.push({
              x: pos.x + (rnd() - 0.5) * Math.max(0.4, sx - 0.8),
              y: floorTopY + 0.008,
              z: pos.z + (rnd() - 0.5) * Math.max(0.4, sz - 0.8),
              rx: (rnd() - 0.5) * 0.12,
              ry: rnd() * Math.PI * 2,
              rz: (rnd() - 0.5) * 0.10,
              sx: 0.65 + rnd() * 0.95,
              sy: 0.85 + rnd() * 0.45,
              sz: 0.72 + rnd() * 0.75,
              tint: k % 2 === 0 ? 0xa48c74 : 0x7d6854,
            });
          }
        }
        if (!isNarrowTrench && sx * sz >= 16) {
          // Sparse crater rim scrub grass along open slopes & Act 4 dawn crest!
          const gCount = Math.min(5, Math.max(1, Math.floor((sx * sz) / 38)));
          for (let k = 0; k < gCount; k++) {
            grassTuftTransforms.push({
              x: pos.x + (rnd() - 0.5) * Math.max(0.5, sx - 0.9),
              y: floorTopY - 0.015,
              z: pos.z + (rnd() - 0.5) * Math.max(0.5, sz - 0.9),
              ry: rnd() * Math.PI * 2,
              sx: 0.82 + rnd() * 0.62,
              sy: 0.70 + rnd() * 0.58,
              sz: 0.82 + rnd() * 0.62,
              tint: rnd() > 0.45 ? 0xcac2ac : 0x9b927c,
            });
          }
        }
      }

      // Scatter Chipped Brick Rubble & Splintered Shoring Planks across Act 4 Ham Ngam Bunker Floor!
      if (!isHanoi && id.startsWith('A4_Bunker_') && role === 'trench_floor') {
        const bRubble = Math.min(12, Math.max(3, Math.floor((sx * sz) / 9)));
        for (let k = 0; k < bRubble; k++) {
          rubbleTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.3, sx - 0.4),
            y: floorTopY,
            z: pos.z + (rnd() - 0.5) * Math.max(0.6, sz - 1.2),
            rx: (rnd() - 0.5) * 0.35,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.35,
            sx: 0.44 + rnd() * 0.50,
            sy: 0.28 + rnd() * 0.28,
            sz: 0.44 + rnd() * 0.50,
            tint: k % 2 === 0 ? 0x7c5c4c : 0x624a3e,
          });
        }
        const bPlanks = Math.min(6, Math.max(1, Math.floor((sx * sz) / 22)));
        for (let k = 0; k < bPlanks; k++) {
          debrisPlankTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.3, sx - 0.4),
            y: floorTopY + 0.008,
            z: pos.z + (rnd() - 0.5) * Math.max(0.6, sz - 1.4),
            rx: (rnd() - 0.5) * 0.10,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.10,
            sx: 0.68 + rnd() * 0.90,
            sy: 0.85 + rnd() * 0.40,
            sz: 0.75 + rnd() * 0.70,
            tint: 0x7b6552,
          });
        }
      }

      // Scatter Rain-Slicked Reflective Puddles, Broken Bricks, Shrapnel Planks & Curb Weeds on Hanoi 1946 Streets!
      if (isHanoi && role === 'street_floor' && tag === 'Cobble_Wet') {
        const pCount = id.includes('Roadway') ? 26 : 5;
        for (let k = 0; k < pCount; k++) {
          puddleTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.5, sx - 2.2),
            y: floorTopY + 0.014,
            z: pos.z + (rnd() - 0.5) * Math.max(0.5, sz - 1.2),
            ry: rnd() * Math.PI * 2,
            sx: 0.9 + rnd() * 2.1,
            sy: 1.0,
            sz: 0.7 + rnd() * 1.6,
          });
        }
        // Dense broken brick/plaster chunks & splintered shutter planks across rain-slicked cobblestones & gutters!
        const rCount = id.includes('Roadway') ? 86 : 16;
        const hRubbleTints = [0x8b6754, 0x745848, 0xa89274, 0x624d42, 0x957a62];
        for (let k = 0; k < rCount; k++) {
          // Cluster 65% of debris along street gutters/curbs & 35% scattered across road center
          const nearCurb = rnd() < 0.65;
          const gz = nearCurb
            ? pos.z + (rnd() > 0.5 ? 1 : -1) * (sz * 0.42 + (rnd() - 0.5) * 1.5)
            : pos.z + (rnd() - 0.5) * (sz - 1.0);
          rubbleTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.6, sx - 3.0),
            y: floorTopY,
            z: gz,
            rx: (rnd() - 0.5) * 0.7,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.7,
            sx: 0.65 + rnd() * 1.25,
            sy: 0.45 + rnd() * 0.78,
            sz: 0.65 + rnd() * 1.25,
            tint: hRubbleTints[Math.floor(rnd() * hRubbleTints.length)],
          });
        }
        const dCount = id.includes('Roadway') ? 54 : 10;
        for (let k = 0; k < dCount; k++) {
          const nearCurb = rnd() < 0.70;
          const gz = nearCurb
            ? pos.z + (rnd() > 0.5 ? 1 : -1) * (sz * 0.40 + (rnd() - 0.5) * 1.8)
            : pos.z + (rnd() - 0.5) * (sz - 1.2);
          debrisPlankTransforms.push({
            x: pos.x + (rnd() - 0.5) * Math.max(0.6, sx - 3.5),
            y: floorTopY + 0.008,
            z: gz,
            rx: (rnd() - 0.5) * 0.14,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.12,
            sx: 0.60 + rnd() * 1.20,
            sy: 0.85 + rnd() * 0.45,
            sz: 0.68 + rnd() * 0.85,
            tint: k % 3 === 0 ? 0x6d826e : (k % 2 === 0 ? 0xb59b80 : 0x8a725c),
          });
        }
      }
    } else if (
      !role.includes('roof') &&
      role !== 'bunker_slit_lintel' &&
      role !== 'penetrable_wood_door' &&
      (role.includes('wall') ||
        role.includes('bunker_') ||
        role.includes('low_cover') ||
        role.includes('high_cover') ||
        role.includes('berm') ||
        role.includes('prop_crate'))
    ) {
      const c = Math.abs(Math.cos(rotY));
      const s = Math.abs(Math.sin(rotY));
      const hx = (sx * c + sz * s) * 0.49;
      const hz = (sx * s + sz * c) * 0.49;
      wallColliders.push({
        minX: pos.x - hx, maxX: pos.x + hx,
        minY: pos.y - sy * 0.5, maxY: pos.y + sy * 0.5,
        minZ: pos.z - hz, maxZ: pos.z + hz,
        id, role, disabled: false,
      });
    }

    // ------------------------------------------------------------------------
    // PER-PRIMITIVE PHOTOREALISTIC DETAIL SCATTER (Trench Parapets, Shoring, Barbed Wire)
    // ------------------------------------------------------------------------
    if (role === 'trench_wall_clay') {
      const alongX = sx >= sz;
      const wallLen = alongX ? sx : sz;
      const topY = pos.y + sy * 0.5;

      // Crooked bark vertical trench shoring posts hugging inner clay bank every ~2.8m
      if (wallLen >= 2.6) {
        const postCount = Math.min(10, Math.max(2, Math.floor(wallLen / 2.8)));
        for (let k = 0; k < postCount; k++) {
          const frac = -wallLen * 0.44 + (k / Math.max(1, postCount - 1)) * wallLen * 0.88;
          const px = pos.x + (alongX ? frac : 0);
          const pz = pos.z + (alongX ? 0 : frac);
          logTransforms.push({
            x: px,
            y: pos.y + 0.04,
            z: pz,
            rx: (rnd() - 0.5) * 0.06,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.06,
            sx: 1.0,
            sy: sy * 1.04,
            sz: 1.0,
            tint: k % 2 === 0 ? 0xffffff : 0xd8c8b6,
          });
        }
      }

      // Scatter Organic Wet Grass/Fern Tufts, Exposed Mud-Bank Roots & Slumped Mud Clods along ALL Trench Lips!
      const lipGrassCount = Math.min(20, Math.max(4, Math.floor(wallLen * 1.15)));
      const lipMudTints = [0x6b4534, 0x563527, 0x7c533e, 0x4b2f23];
      for (let k = 0; k < lipGrassCount; k++) {
        const frac = -wallLen * 0.46 + (k / Math.max(1, lipGrassCount - 1)) * wallLen * 0.92 + (rnd() - 0.5) * 0.35;
        const gx = pos.x + (alongX ? frac : (rnd() - 0.5) * 0.16);
        const gz = pos.z + (alongX ? (rnd() - 0.5) * 0.16 : frac);
        // Exact shared world-space crest wave so roots, grass & clods sit 100% embedded into the clay parapet (ZERO floating!)
        const exactCrestY = topY + sampleTrenchCrestWave(gx, gz);
        grassTuftTransforms.push({
          x: gx,
          y: exactCrestY - 0.09,
          z: gz,
          rx: (rnd() - 0.5) * 0.22,
          ry: rnd() * Math.PI * 2,
          rz: (rnd() - 0.5) * 0.22,
          sx: 0.78 + rnd() * 0.56,
          sy: 0.62 + rnd() * 0.52,
          sz: 0.78 + rnd() * 0.56,
          tint: k % 2 === 0 ? 0xd2cab0 : 0xa49b80,
        });

        // Scattered red-clay mud clods clinging to upper trench rim
        if (k % 2 === 0) {
          rubbleTransforms.push({
            x: gx + (rnd() - 0.5) * 0.16,
            y: exactCrestY - 0.08,
            z: gz + (rnd() - 0.5) * 0.16,
            rx: (rnd() - 0.5) * 0.7,
            ry: rnd() * Math.PI * 2,
            rz: (rnd() - 0.5) * 0.7,
            sx: 0.75 + rnd() * 0.85,
            sy: 0.52 + rnd() * 0.65,
            sz: 0.75 + rnd() * 0.85,
            tint: lipMudTints[Math.floor(rnd() * lipMudTints.length)],
          });
        }

        // Exposed gnarly tree roots poking out of eroded red-clay trench lips (batched into logTransforms -> 0 extra draws!)
        if (k % 3 === 0) {
          logTransforms.push({
            x: gx,
            y: exactCrestY - 0.22 - rnd() * 0.18,
            z: gz,
            rx: (alongX ? 1.15 : 0.35) + (rnd() - 0.5) * 0.45,
            ry: rnd() * Math.PI * 2,
            rz: (alongX ? 0.35 : 1.15) + (rnd() - 0.5) * 0.45,
            sx: 0.28 + rnd() * 0.16,
            sy: 0.44 + rnd() * 0.32,
            sz: 0.28 + rnd() * 0.16,
            tint: 0x6b5342,
          });
        }
      }

      // Crown long trench parapets with staggered instanced sandbags & barbed-wire X-stakes!
      if (wallLen >= 4.0) {
        const stakeCount = Math.min(5, Math.max(2, Math.floor(wallLen / 3.8)));
        for (let k = 0; k < stakeCount; k++) {
          const frac = -wallLen * 0.38 + (k / Math.max(1, stakeCount - 1)) * wallLen * 0.76;
          const bx = pos.x + (alongX ? frac : 0);
          const bz = pos.z + (alongX ? 0 : frac);
          stakeTransforms.push({
            x: bx,
            y: topY + 0.34,
            z: bz,
            ry: (alongX ? 0 : Math.PI / 2) + (rnd() - 0.5) * 0.25,
            sx: 1.0,
            sy: 1.0,
            sz: 1.0,
          });
          if (k % 2 === 0) {
            wireTransforms.push({
              x: bx + (alongX ? 0.55 : 0),
              y: topY + 0.28,
              z: bz + (alongX ? 0 : 0.55),
              ry: (alongX ? 0 : Math.PI / 2) + (rnd() - 0.5) * 0.3,
              sx: 1.0,
              sy: 1.0,
              sz: 1.0,
            });
          }
        }

        // Low mud-bedded parapet sandbag clusters breaking straight lips across ALL trench walls (removed spawn bare gap!)
        const bagClusterCount = Math.min(9, Math.floor(wallLen / 1.8));
        for (let k = 0; k < bagClusterCount; k++) {
          if (rnd() > 0.64) continue;
          const frac = -wallLen * 0.42 + (k / Math.max(1, bagClusterCount - 1)) * wallLen * 0.84;
          const bx = pos.x + (alongX ? frac : 0);
          const bz = pos.z + (alongX ? 0 : frac);
          const nearAct1Spawn = !isHanoi && (Math.hypot(bx - 10.5, bz + 41.0) < 3.4 || Math.hypot(bx - 6.0, bz + 42.0) < 3.2);

          const parapetTints = [0xcab99b, 0xb59f7e, 0x9b8668, 0x866d54, 0x745d48, 0xa8967a];
          for (let b = 0; b < 2; b++) {
            const offset = (b - 0.5) * 0.42;
            const sxPos = bx + (alongX ? offset : (rnd() - 0.5) * 0.05);
            const szPos = bz + (alongX ? (rnd() - 0.5) * 0.05 : offset);
            const bagCrestY = topY + sampleTrenchCrestWave(sxPos, szPos);
            sandbagTransforms.push({
              x: sxPos,
              y: bagCrestY + (nearAct1Spawn ? -0.08 : -0.04),
              z: szPos,
              rx: (rnd() - 0.5) * 0.18,
              ry: (alongX ? 0 : Math.PI / 2) + (rnd() - 0.5) * 0.30,
              rz: (rnd() - 0.5) * 0.18,
              sx: (nearAct1Spawn ? 0.68 : 0.76) + rnd() * 0.14,
              sy: (nearAct1Spawn ? 0.58 : 0.68) + rnd() * 0.12,
              sz: (nearAct1Spawn ? 0.68 : 0.76) + rnd() * 0.14,
              tint: parapetTints[Math.floor(rnd() * parapetTints.length)],
            });
          }
        }
      }
    }

    // Pillbox high sandbag walls get external pillowed sandbag cladding on visible front/sides
    if (!isHanoi && role === 'high_cover_timber' && tag === 'Sandbag_Wet') {
      packSandbagsIntoBox(sandbagTransforms, pos.x, pos.y, pos.z, sx, sy, sz, rotY, rnd);
    }
  }

  // --------------------------------------------------------------------------
  // 3. THEATER-SPECIFIC ARCHITECTURAL DETAILS, HERO VEHICLES & PROPS
  // --------------------------------------------------------------------------
  let armoredCar = null;
  let victoryFlagMesh = null;

  if (isHanoi) {
    // Detailed 6x6 French M8 Greyhound Armored Car!
    if (hullPrim) {
      armoredCar = createM8GreyhoundArmoredCar(mats, hullPrim, turretPrim);
      worldGroup.add(armoredCar.group);
    }

    // Colonial Shophouse Architectural Cornices, Roof Fascia & Wrought-Iron 2F Balcony Railings!
    const trimMat = mats.byTag.Colonial_Stone;
    const ironRailMat = mats.gunSteel;
    const tileRoofMat = mats.byTag.Brick_Masonry;

    // North & South 2F floor cornice ledges & roofline eaves (batched into staticBatcher!)
    const corniceSpecs = [
      [37.0, 2.72, -37.82, 54.4, 0.22, 0.26],
      [37.0, 5.48, -37.76, 54.6, 0.28, 0.42],
      [29.0, 2.72, -20.18, 38.2, 0.22, 0.26],
      [29.0, 5.48, -20.24, 38.4, 0.28, 0.42],
      [57.35, 2.72, -20.18, 13.5, 0.22, 0.26],
      [57.35, 5.48, -20.24, 13.7, 0.28, 0.42],
    ];
    for (const [x, y, z, w, h, d] of corniceSpecs) {
      staticBatcher.addBoxTransform(
        applyWorldScaleBoxUVs(new THREE.BoxGeometry(w, h, d), w, h, d, 2.0),
        trimMat, x, y, z, 0, false, true
      );
    }

    // Vertical 1946 Hanoi Colonial Shophouse Bay Pilasters every 4.5-5.5m (1 InstancedMesh breaking facade repetition, clear of all doorways!)
    const pilasterTints = [0xe4dac6, 0xd8cbb4, 0xcdc0a8, 0xdfd3be];
    const northPilasterXs = [10.2, 15.2, 20.2, 25.2, 29.8, 34.8, 39.8, 44.8, 49.8, 52.8, 57.8, 63.2];
    for (let i = 0; i < northPilasterXs.length; i++) {
      pilasterTransforms.push({
        x: northPilasterXs[i],
        y: 0.0,
        z: -37.82,
        ry: 0,
        sx: 1.0,
        sy: 1.0,
        sz: 1.0,
        tint: pilasterTints[i % pilasterTints.length],
      });
    }
    const southPilasterXs = [10.2, 17.5, 22.5, 27.8, 33.2, 38.6, 43.6, 47.6, 51.0, 55.8, 60.8, 63.8];
    for (let i = 0; i < southPilasterXs.length; i++) {
      pilasterTransforms.push({
        x: southPilasterXs[i],
        y: 0.0,
        z: -20.18,
        ry: Math.PI,
        sx: 1.0,
        sy: 1.0,
        sz: 1.0,
        tint: pilasterTints[(i + 1) % pilasterTints.length],
      });
    }

    // Individual 4.5-5.5m Hanoi 'nha ong' Shophouse Bay Roofs, Varied Parapet Heights (+/-0.35-0.65m),
    // Weathered Wooden Awnings & Faded Shopfront Signs (ALL batched into staticBatcher -> 0 extra draws!)
    function addPitchedRoofToBatch(lengthX, ridgeH, depthZ, px, py, pz) {
      const shape = new THREE.Shape();
      const hd = depthZ * 0.5;
      shape.moveTo(-hd, 0);
      shape.lineTo(hd, 0);
      shape.lineTo(0, ridgeH);
      shape.closePath();
      const g = new THREE.ExtrudeGeometry(shape, { depth: lengthX, bevelEnabled: false });
      g.translate(0, 0, -lengthX * 0.5);
      g.rotateY(Math.PI / 2);
      g.computeVertexNormals();
      staticBatcher.addBoxTransform(g, tileRoofMat, px, py, pz, 0, false, true);
    }

    const facadeMat = mats.colonialFacadeMat || mats.byTag.Colonial_Plaster_Brick_1946;
    const awningMat = mats.byTag.Wood_Timber;
    const signMat = mats.shutterGreenMat || mats.byTag.Wood_Thin;

    function buildVariedShophouseRow(pilasterXs, facadeZ, roofCenterZ, faceSign) {
      // faceSign: +1 for North row facing South (+Z into street), -1 for South row facing North (-Z)
      for (let i = 0; i < pilasterXs.length - 1; i++) {
        const x0 = pilasterXs[i];
        const x1 = pilasterXs[i + 1];
        const bayW = x1 - x0;
        if (bayW < 2.5 || bayW > 8.5) continue;
        const cx = (x0 + x1) * 0.5;

        // Deterministic bay height variation (+/-0.35..0.65m breaks uniform flat rooftop corridor!)
        const hStep = ((i * 7 + (faceSign > 0 ? 1 : 3)) % 5 - 2) * 0.24 + (rnd() - 0.5) * 0.16;
        const parapetH = Math.max(0.24, 0.58 + hStep);
        const ridgeH = 1.48 + ((i * 3) % 4) * 0.26 + rnd() * 0.18;
        const roofBaseY = 5.64 + hStep * 0.65;

        // Stepped colonial parapet wall rising organically above 2F cornice per bay
        staticBatcher.addBoxTransform(
          applyWorldScaleBoxUVs(new THREE.BoxGeometry(bayW - 0.08, parapetH, 0.34), bayW, parapetH, 0.34, 2.2),
          facadeMat, cx, 5.56 + parapetH * 0.5, facadeZ, 0, false, true
        );
        // Stone coping cap crowning each varied bay parapet
        staticBatcher.addBoxTransform(
          applyWorldScaleBoxUVs(new THREE.BoxGeometry(bayW + 0.06, 0.14, 0.44), bayW, 0.14, 0.44, 2.0),
          trimMat, cx, 5.56 + parapetH + 0.06, facadeZ, 0, false, true
        );
        // Individual bay pitched terracotta gable roof at varied eave & ridge height
        addPitchedRoofToBatch(bayW + 0.06, ridgeH, 12.6, cx, roofBaseY, roofCenterZ);

        // Weathered tilted shopfront awning canopy & wooden shop sign on alternating bays
        if (i % 2 === 0) {
          const awningGeo = applyWorldScaleBoxUVs(new THREE.BoxGeometry(bayW * 0.72, 0.08, 1.05), bayW * 0.72, 0.08, 1.05, 1.6);
          awningGeo.rotateX(faceSign * 0.28);
          staticBatcher.addBoxTransform(awningGeo, awningMat, cx, 2.52, facadeZ + faceSign * 0.58, 0, false, true);
        }
        if (i % 3 === 1) {
          staticBatcher.addBoxTransform(
            applyWorldScaleBoxUVs(new THREE.BoxGeometry(bayW * 0.56, 0.42, 0.08), bayW * 0.56, 0.42, 0.08, 1.4),
            signMat, cx, 2.98, facadeZ + faceSign * 0.20, 0, false, true
          );
        }
      }
    }

    buildVariedShophouseRow(northPilasterXs, -37.84, -44.0, 1);
    buildVariedShophouseRow(southPilasterXs.slice(0, 8), -20.16, -14.0, -1);
    buildVariedShophouseRow(southPilasterXs.slice(8), -20.16, -14.0, -1);

    // 7 Sagging Overhead 1946 Telegraph / Power Cables crisscrossing Hanoi Boulevard + 1 Snapped Dangling Wire!
    const cableSpans = [
      [[15.2, 5.25, -37.7], [17.5, 5.15, -20.3], 0.85],
      [[20.2, 5.38, -37.7], [22.5, 5.28, -20.3], 1.05],
      [[25.2, 5.22, -37.7], [33.2, 5.32, -20.3], 1.25],
      [[29.8, 5.45, -37.7], [27.8, 5.18, -20.3], 0.92],
      [[34.8, 5.30, -37.7], [38.6, 5.40, -20.3], 1.12],
      [[44.8, 5.42, -37.7], [43.6, 5.25, -20.3], 0.98],
      [[52.8, 5.28, -37.7], [55.8, 5.35, -20.3], 1.18],
    ];
    for (const [pA, pB, sag] of cableSpans) {
      const midX = (pA[0] + pB[0]) * 0.5;
      const midY = (pA[1] + pB[1]) * 0.5 - sag;
      const midZ = (pA[2] + pB[2]) * 0.5;
      const q1 = new THREE.Vector3(
        THREE.MathUtils.lerp(pA[0], pB[0], 0.25),
        THREE.MathUtils.lerp(pA[1], pB[1], 0.25) - sag * 0.72,
        THREE.MathUtils.lerp(pA[2], pB[2], 0.25)
      );
      const q3 = new THREE.Vector3(
        THREE.MathUtils.lerp(pA[0], pB[0], 0.75),
        THREE.MathUtils.lerp(pA[1], pB[1], 0.75) - sag * 0.72,
        THREE.MathUtils.lerp(pA[2], pB[2], 0.75)
      );
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(pA[0], pA[1], pA[2]),
        q1,
        new THREE.Vector3(midX, midY, midZ),
        q3,
        new THREE.Vector3(pB[0], pB[1], pB[2]),
      ]);
      const cableGeo = new THREE.TubeGeometry(curve, 14, 0.017, 4, false);
      staticBatcher.addGeo(cableGeo, ironRailMat, null, false, false);
      cableGeo.dispose();
    }
    // Snapped dangling telegraph cable hanging dramatically from North cornice down beside West Barricade!
    const snappedCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(18.6, 5.30, -37.65),
      new THREE.Vector3(18.2, 3.65, -35.80),
      new THREE.Vector3(17.7, 2.05, -34.60),
      new THREE.Vector3(17.4, 0.85, -34.15),
    ]);
    const snappedGeo = new THREE.TubeGeometry(snappedCurve, 12, 0.016, 4, false);
    staticBatcher.addGeo(snappedGeo, ironRailMat, null, false, false);
    snappedGeo.dispose();

    // Wrought-iron balcony railings on 2F overhangs (batched into staticBatcher!)
    staticBatcher.addBoxTransform(new THREE.BoxGeometry(42.0, 0.055, 0.055), ironRailMat, 43.0, 4.18, -36.35, 0, false, true);
    staticBatcher.addBoxTransform(new THREE.BoxGeometry(20.0, 0.055, 0.055), ironRailMat, 38.0, 4.18, -21.65, 0, false, true);

    // Hanoi 1946 Barricade Storytelling Props: Overturned Broken Wooden Table + Leaning Splintered Shutter!
    const tableGroup = new THREE.Group();
    tableGroup.position.set(17.2, 0.42, -23.1);
    tableGroup.rotation.set(0.55, 0.42, 0.88);
    const tTop = new THREE.Mesh(applyWorldScaleBoxUVs(new THREE.BoxGeometry(1.18, 0.06, 0.76), 1.18, 0.06, 0.76, 1.2), mats.byTag.Barricade_Timber_Furniture);
    tableGroup.add(tTop);
    for (const [lx, lz] of [[-0.50, -0.30], [0.50, -0.30], [-0.50, 0.30]]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.74, 0.06), mats.byTag.Barricade_Timber_Furniture);
      leg.position.set(lx, -0.38, lz);
      tableGroup.add(leg);
    }
    staticBatcher.addGroup(tableGroup, true);

    // Leaning splintered green shutter propped against North colonial wall near sidewalk
    const leanedShutter = createColonialShutterGroup(mats, 0.96, 1.38, 0.07);
    leanedShutter.position.set(19.2, 0.66, -37.25);
    leanedShutter.rotation.set(-0.26, 0.14, 0.12);
    staticBatcher.addGroup(leanedShutter, true);

    // Dark Damp Monsoon Grime Baseboard Strips along North & South Colonial Shophouse Wall Bases (1 merged transparent draw!)
    if (mats.grimeDecalMat) {
      const grimeGeos = [];
      const addGrimeStrip = (lenX, h, px, py, pz, rotY) => {
        const g = new THREE.PlaneGeometry(lenX, h);
        const uv = g.attributes.uv;
        const repX = Math.max(1, lenX / 3.2);
        for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * repX);
        g.rotateY(rotY);
        g.translate(px, py, pz);
        grimeGeos.push(g);
      };
      addGrimeStrip(53.8, 0.64, 37.0, 0.50, -37.81, 0);
      addGrimeStrip(37.8, 0.64, 29.0, 0.50, -20.19, Math.PI);
      addGrimeStrip(13.2, 0.64, 57.35, 0.50, -20.19, Math.PI);
      const grimeMesh = new THREE.Mesh(mergeGeometriesSimple(grimeGeos), mats.grimeDecalMat);
      grimeMesh.renderOrder = 1;
      worldGroup.add(grimeMesh);
      for (const g of grimeGeos) g.dispose();
    }

    // Sparse Muddy Curb Weeds & Grass Tufts sprouting along Hanoi Sidewalk Cracks!
    for (let i = 0; i < 42; i++) {
      const isNorth = i % 2 === 0;
      const gx = 10.5 + rnd() * 54.0;
      const gz = isNorth ? (-36.02 + (rnd() - 0.5) * 0.35) : (-21.98 + (rnd() - 0.5) * 0.35);
      grassTuftTransforms.push({
        x: gx,
        y: 0.02,
        z: gz,
        ry: rnd() * Math.PI * 2,
        sx: 0.65 + rnd() * 0.52,
        sy: 0.55 + rnd() * 0.45,
        sz: 0.65 + rnd() * 0.52,
        tint: i % 3 === 0 ? 0xa6a088 : 0x8d8872,
      });
    }

    // Barbed-wire & ammo crates beside Hanoi barricades + Bom Ba Cang ambush alley
    const hanoiWirePos = [
      [15.4, 0.45, -24.5], [15.6, 0.45, -33.2], [28.4, 0.45, -25.0],
      [39.3, 0.45, -29.2], [55.2, 0.45, -33.2], [66.6, 0.45, -29.0],
    ];
    for (const [x, y, z] of hanoiWirePos) {
      stakeTransforms.push({ x, y, z, ry: rnd() * 0.6 });
      wireTransforms.push({ x: x + 0.3, y: y - 0.05, z: z + 0.4, ry: rnd() * 1.2 });
    }

    const hanoiCratePos = [
      [12.8, 0.0, -26.2, 0.2], [13.1, 0.0, -31.8, -0.3], [19.4, 0.20, -44.2, 0.1],
      [28.5, 0.20, -43.0, 0.4], [48.8, 0.20, -16.8, 0.05], [56.8, 0.0, -33.8, -0.2],
    ];
    for (const [x, y, z, ry] of hanoiCratePos) {
      crateTransforms.push({ x, y, z, ry, sx: 1.0, sy: 1.0, sz: 1.0 });
    }

    // Extra foreground chipped brick/plaster chunks strewn across West Hanoi cobblestones (Shot 2!)
    for (let k = 0; k < 28; k++) {
      rubbleTransforms.push({
        x: 12.2 + rnd() * 14.5,
        y: 0.0,
        z: -34.2 + rnd() * 10.6,
        rx: (rnd() - 0.5) * 0.38,
        ry: rnd() * Math.PI * 2,
        rz: (rnd() - 0.5) * 0.38,
        sx: 0.46 + rnd() * 0.62,
        sy: 0.30 + rnd() * 0.34,
        sz: 0.46 + rnd() * 0.62,
        tint: k % 3 === 0 ? 0x9c8468 : (k % 2 === 0 ? 0x8a6452 : 0x6e5446),
      });
    }

    // Tu Ve Thanh Red Flag relocated from dead-center z=-28.8 to z=-24.6 on South barricade flank (stops bisecting Shot 2!)
    staticBatcher.addBoxTransform(new THREE.CylinderGeometry(0.028, 0.034, 3.2, 8), mats.gunWalnut, 14.1, 1.6, -24.6, 0, false, true);
    victoryFlagMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 0.92, 12, 5), mats.flagMat);
    victoryFlagMesh.position.set(14.1 + 0.72, 2.72, -24.6);
    worldGroup.add(victoryFlagMesh);
  } else {
    // HILL A1: Authentic crooked-bark trench shoring arches (posts + overhead crossbeams!)
    for (const tx of [10.8, 13.8, 16.8, 19.8, 26.8, 30.2]) {
      const tzCenter = tx > 24 ? -45.25 : -41.0;
      const baseY = tx > 24 ? 2.0 : 1.25;
      // Left & Right crooked bark posts
      logTransforms.push({ x: tx, y: baseY + 1.08, z: tzCenter - 0.82, sy: 2.25, ry: rnd() * 6 });
      logTransforms.push({ x: tx, y: baseY + 1.08, z: tzCenter + 0.82, sy: 2.25, ry: rnd() * 6 });
      // Overhead timber crossbeam spanning trench ceiling
      logTransforms.push({ x: tx, y: baseY + 2.15, z: tzCenter, rx: Math.PI / 2, sy: 1.95, ry: 0.04 });
    }

    // Act 4 Ham Ngam West Doorway Battle-Damage Framing (x=114.30, z=-43.60..-42.40, y=11.50..14.10)
    // Destroys razor 90-deg box silhouette in Shot 3 with chipped masonry jamb blocks & visible cracked timber lintel!
    const bunkerMat = mats.bunkerBrickMat || mats.byTag.Brick_Masonry;
    const timberMat = mats.byTag.Wood_Thick;
    // Cracked heavy sagging timber doorway lintel framing upper Shot 3 dawn sky (y=13.76 leaves > 2.20m clear headroom!)
    const lintelBeam = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.50, 0.22, 1.94), 0.50, 0.22, 1.94, 1.4);
    lintelBeam.rotateX(0.048);
    lintelBeam.rotateZ(-0.025);
    staticBatcher.addBoxTransform(lintelBeam, timberMat, 114.28, 13.76, -43.0, 0, true, true);
    // Secondary splintered ceiling timber beam hanging diagonally at upper left header
    const splinterHeader = applyWorldScaleBoxUVs(new THREE.BoxGeometry(0.32, 0.13, 0.88), 0.32, 0.13, 0.88, 1.2);
    splinterHeader.rotateX(-0.14);
    splinterHeader.rotateY(0.16);
    staticBatcher.addBoxTransform(splinterHeader, timberMat, 114.20, 13.62, -43.34, 0, false, true);

    // Chipped staggered masonry jamb blocks hugging BOTH sides of doorway (keeps >= 1.12m clear walkable width!)
    const jambBlocks = [
      // South jamb (z around -42.36)
      [114.26, 11.78, -42.38, 0.44, 0.24, 0.18,  0.04],
      [114.31, 12.26, -42.39, 0.46, 0.28, 0.16, -0.06],
      [114.27, 12.82, -42.38, 0.48, 0.26, 0.18,  0.08],
      [114.32, 13.38, -42.40, 0.45, 0.30, 0.16, -0.05],
      // North jamb (z around -43.62)
      [114.28, 11.88, -43.61, 0.45, 0.26, 0.18, -0.05],
      [114.24, 12.44, -43.62, 0.48, 0.24, 0.16,  0.07],
      [114.31, 13.02, -43.60, 0.46, 0.30, 0.18, -0.08],
      [114.27, 13.54, -43.61, 0.44, 0.26, 0.16,  0.05],
    ];
    for (const [bx, by, bz, bw, bh, bd, rot] of jambBlocks) {
      staticBatcher.addBoxTransform(
        applyWorldScaleBoxUVs(new THREE.BoxGeometry(bw, bh, bd), bw, bh, bd, 1.2),
        bunkerMat, bx, by, bz, rot, true, true
      );
    }

    // Dark Damp Grime Baseboard Strips along Act 4 Bunker Interior Doorway Bulkhead Walls (1 draw!)
    if (mats.grimeDecalMat) {
      const bGrimeGeos = [];
      const addBGrime = (len, h, px, py, pz, rotY) => {
        const g = new THREE.PlaneGeometry(len, h);
        const uv = g.attributes.uv;
        for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * Math.max(1, len / 2.6));
        g.rotateY(rotY);
        g.translate(px, py, pz);
        bGrimeGeos.push(g);
      };
      addBGrime(12.2, 0.65, 114.08, 11.82, -36.2, -Math.PI / 2);
      addBGrime(12.2, 0.65, 114.08, 11.82, -49.8, -Math.PI / 2);
      const bGrimeMesh = new THREE.Mesh(mergeGeometriesSimple(bGrimeGeos), mats.grimeDecalMat);
      bGrimeMesh.renderOrder = 1;
      worldGroup.add(bGrimeMesh);
      for (const g of bGrimeGeos) g.dispose();
    }

    // Authentic chipped brick halves & mortar debris strewn across Act 4 bunker doorway floor & exterior dawn apron!
    for (let k = 0; k < 28; k++) {
      const sideZ = k % 2 === 0 ? -42.52 - rnd() * 0.42 : -43.48 + rnd() * 0.42;
      const rx = 112.6 + rnd() * 4.8;
      const floorEstY = rx < 113.8 ? 11.15 : (rx < 114.6 ? 11.50 : 11.80);
      rubbleTransforms.push({
        x: rx,
        y: floorEstY,
        z: sideZ + (rnd() - 0.5) * 1.15,
        rx: (rnd() - 0.5) * 0.35,
        ry: rnd() * Math.PI * 2,
        rz: (rnd() - 0.5) * 0.35,
        sx: 0.42 + rnd() * 0.48,
        sy: 0.28 + rnd() * 0.28,
        sz: 0.42 + rnd() * 0.48,
        tint: k % 2 === 0 ? 0x7c5c4c : 0x624a3e,
      });
    }

    // Scatter supply crates at Act 1 staging bay, Act 2 MAT-49 pickup, Act 3 PPSh-41 cache, Act 4 Bunker!
    const a1Crates = [
      [12.2, 1.25, -40.55, 0.15], [14.4, 1.25, -41.45, -0.25], [22.2, 1.60, -40.6, 0.1],
      [56.2, 5.00, -45.6, 0.25], [56.8, 5.00, -45.4, -0.4], [64.8, 6.00, -42.4, 0.08],
      [90.6, 9.50, -43.5, 0.3], [110.5, 10.00, -38.5, 0.0], [118.2, 11.80, -44.2, -0.3],
    ];
    for (const [x, y, z, ry] of a1Crates) {
      crateTransforms.push({ x, y, z, ry, sx: 1.0, sy: 1.0, sz: 1.0 });
    }

    // Extra barbed-wire X-stakes & concertina coils across Act 2 Crater Slope & Act 4 Dawn Crest
    const slopeWires = [
      [38.5, 3.2, -44.0], [42.5, 3.6, -49.5], [46.2, 4.2, -43.2], [50.0, 5.0, -48.5],
      [76.5, 7.2, -44.8], [84.0, 7.9, -49.2], [122.0, 12.8, -39.5], [127.5, 13.5, -46.0],
    ];
    for (const [x, y, z] of slopeWires) {
      stakeTransforms.push({ x, y, z, ry: rnd() * 2.4 });
      wireTransforms.push({ x: x + 0.45, y: y - 0.05, z: z + 0.3, ry: rnd() * 2.4 });
    }

    // Historic Victory Flag on Hill A1 Western Summit Redoubt (static pole batched!)
    staticBatcher.addBoxTransform(new THREE.CylinderGeometry(0.030, 0.036, 3.6, 8), mats.gunWalnut, 131.0, 14.0 + 1.8, -43.0, 0, false, true);
    victoryFlagMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.52, 0.98, 12, 5), mats.flagMat);
    victoryFlagMesh.position.set(131.0 + 0.77, 14.0 + 3.05, -43.0);
    worldGroup.add(victoryFlagMesh);
  }

  // --------------------------------------------------------------------------
  // 3b. DRIFTING LOW-LYING VOLUMETRIC MIST / CORDITE SMOKE BILLBOARDS (18-22 Soft Sprites!)
  //     Catches parachute flare, campfire & May 7 dawn light across humid Indochina air!
  // --------------------------------------------------------------------------
  const mistSpecs = isHanoi
    ? [
        [18.5, 1.35, -28.6, 6.2, 3.8, 0x56463a, 0.11],
        [23.5, 1.65, -31.2, 7.2, 4.2, 0x3b4856, 0.10],
        [28.5, 1.45, -26.5, 6.8, 4.0, 0x4b423c, 0.11],
        [33.8, 1.80, -29.4, 7.8, 4.4, 0x384552, 0.10],
        [38.5, 1.50, -31.5, 7.0, 4.2, 0x5c4636, 0.12],
        [44.0, 1.95, -27.8, 8.2, 4.6, 0x3c4a58, 0.10],
        [49.5, 1.60, -30.5, 7.5, 4.4, 0x424e5a, 0.11],
        [55.0, 1.85, -28.2, 8.4, 4.8, 0x4c545c, 0.11],
        [61.5, 2.05, -29.8, 8.8, 5.0, 0x3e4b58, 0.10],
        [21.0, 3.20, -33.5, 8.5, 4.8, 0x33414f, 0.10],
        [35.5, 3.40, -25.0, 8.5, 4.8, 0x344250, 0.10],
        [50.5, 3.30, -32.0, 8.8, 5.0, 0x384654, 0.10],
        [16.8, 1.25, -25.2, 5.4, 3.2, 0x5a4638, 0.11],
        [26.2, 1.35, -33.8, 6.0, 3.6, 0x384452, 0.10],
        [41.5, 1.40, -24.8, 6.6, 3.8, 0x3a4654, 0.10],
        [49.4, 1.45, -16.5, 5.2, 3.4, 0x484440, 0.11],
        [31.5, 2.25, -28.8, 7.6, 4.2, 0x444c54, 0.10],
        [57.8, 1.75, -25.5, 7.4, 4.2, 0x544a40, 0.11],
      ]
    : [
        // Act 1 Night Monsoon Trench Mist & Cordite Haze (kept >= 5m from spawn x=10.5!)
        [16.2, 2.35, -41.0, 5.8, 3.4, 0x485460, 0.11],
        [21.8, 2.65, -41.6, 6.6, 3.8, 0x4c5864, 0.11],
        [28.5, 3.10, -45.2, 7.0, 4.0, 0x505a62, 0.11],
        [35.0, 3.85, -46.8, 7.8, 4.4, 0x565c62, 0.11],
        // Act 2 Crater Slope & Flare-Lit Cordite Drift
        [42.0, 4.95, -44.5, 8.4, 4.8, 0x625c54, 0.11],
        [48.5, 5.80, -47.2, 8.8, 5.0, 0x565a60, 0.10],
        [54.2, 6.40, -41.5, 7.6, 4.4, 0x50565e, 0.10],
        // Act 3 960kg TNT Crater & Banyan Stump Smoke Veil
        [68.5, 7.40, -43.0, 8.2, 4.8, 0x52565c, 0.11],
        [76.0, 8.30, -45.2, 9.0, 5.2, 0x5c544e, 0.12],
        [83.5, 9.20, -48.5, 9.2, 5.4, 0x62564c, 0.12],
        [88.0, 9.80, -54.0, 8.6, 5.0, 0x5c524a, 0.11],
        [91.5, 10.60, -42.5, 7.8, 4.4, 0x4c545c, 0.10],
        // Act 4 May 7 Dawn Summit Highland Mist (luminous cool silver-blue mist visible right outside doorway!)
        [119.5, 13.20, -43.0, 8.4, 4.8, 0xcadce6, 0.12],
        [123.5, 13.80, -40.2, 9.2, 5.2, 0xc6d8e4, 0.11],
        [125.0, 14.10, -46.2, 9.4, 5.4, 0xc8dae6, 0.11],
        [128.5, 14.60, -42.8, 9.6, 5.6, 0xcfe0ec, 0.12],
        [132.0, 15.20, -44.0, 9.8, 5.8, 0xd4e4ee, 0.11],
        [121.0, 14.80, -44.5, 8.8, 4.6, 0xc4d6e2, 0.10],
        [126.8, 15.60, -39.0, 9.0, 5.0, 0xc8dae6, 0.10],
      ];

  for (let mIdx = 0; mIdx < mistSpecs.length; mIdx++) {
    const [mx, my, mz, msx, msy, mCol, mOp] = mistSpecs[mIdx];
    const mistSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: mats.smokeTex,
        color: mCol,
        transparent: true,
        opacity: mOp,
        depthWrite: false,
      })
    );
    mistSprite.position.set(mx, my, mz);
    mistSprite.scale.set(msx, msy, 1);
    mistSprite.userData.type = 'smoke';
    worldGroup.add(mistSprite);
    fireSprites.push({
      sprite: mistSprite,
      type: 'smoke',
      baseScaleX: msx,
      baseScaleY: msy,
      baseY: my,
      baseOpacity: mOp,
      phase: mIdx * 1.47 + 0.8,
    });
  }

  // --------------------------------------------------------------------------
  // 4. COMMIT INSTANCED MESHES (Static World Batches committed right after lanterns!)
  // --------------------------------------------------------------------------
  // Inner core meshes cast crisp ground shadows while instanced sandbags receive lighting/shadows (4x faster shadow pass!)
  const sandbagInst = createInstancedFromTransforms(createPillowedSandbagGeometry(), mats.sandbagMat, sandbagTransforms, false, true);
  if (sandbagInst) worldGroup.add(sandbagInst);

  const duckboardInst = createInstancedFromTransforms(createDuckboardGeometry(), mats.byTag.Wood_Timber, duckboardTransforms, false, true);
  if (duckboardInst) worldGroup.add(duckboardInst);

  const logInst = createInstancedFromTransforms(createCrookedLogGeometry(), mats.byTag.Wood_Thick, logTransforms, true, true);
  if (logInst) worldGroup.add(logInst);

  const stakeInst = createInstancedFromTransforms(createBarbedWireStakeGeometry(), mats.byTag.Wood_Thick, stakeTransforms, false, false);
  if (stakeInst) worldGroup.add(stakeInst);

  const wireInst = createInstancedFromTransforms(createWireCoilGeometry(), mats.byTag.CorrugatedIron, wireTransforms, false, false);
  if (wireInst) worldGroup.add(wireInst);

  const puddleInst = createInstancedFromTransforms(createOrganicPuddleGeometry(), mats.puddleMat, puddleTransforms, false, true);
  if (puddleInst) worldGroup.add(puddleInst);

  const crateInst = createInstancedFromTransforms(createAmmoCrateGeometry(), mats.byTag.Wood_Medium, crateTransforms, false, true);
  if (crateInst) worldGroup.add(crateInst);

  const pilasterInst = createInstancedFromTransforms(createColonialPilasterGeometry(), mats.byTag.Colonial_Stone, pilasterTransforms, false, true);
  if (pilasterInst) worldGroup.add(pilasterInst);

  // 3 New War-Torn Battlefield Clutter InstancedMesh Passes (ONLY 3 Draw Calls Total!)
  const rubbleInst = createInstancedFromTransforms(
    createRubbleChunkGeometry(),
    mats.rubbleBrickMat || mats.byTag.Brick_Masonry,
    rubbleTransforms,
    false,
    true
  );
  if (rubbleInst) worldGroup.add(rubbleInst);

  const debrisPlankInst = createInstancedFromTransforms(
    createSplinteredPlankGeometry(),
    mats.byTag.Wood_Timber,
    debrisPlankTransforms,
    false,
    true
  );
  if (debrisPlankInst) worldGroup.add(debrisPlankInst);

  const grassTuftInst = createInstancedFromTransforms(
    createCrossedGrassTuftGeometry(),
    mats.grassTuftMat || mats.vietMinhPith,
    grassTuftTransforms,
    false,
    true
  );
  if (grassTuftInst) worldGroup.add(grassTuftInst);

  // --------------------------------------------------------------------------
  // 5. CINEMATIC 60 FPS BODYCAM LIGHTING ARCHITECTURE (<= 5 Active PointLights!)
  //    (Moonlit Storm Blue + 2600K Parachute Flare + 3-Light Anchor Pool + Dawn)
  // --------------------------------------------------------------------------
  const hemiLight = new THREE.HemisphereLight(
    isHanoi ? 0x8eaec7 : 0x8cb0cc,
    isHanoi ? 0x5c4a3c : 0x5e4838,
    isHanoi ? 1.24 : 1.28
  );
  worldGroup.add(hemiLight);

  const mainDirLight = new THREE.DirectionalLight(isHanoi ? 0xb4cfe4 : 0xabcaea, isHanoi ? 1.26 : 1.18);
  mainDirLight.position.set(isHanoi ? 88 : 165, isHanoi ? 46 : 58, isHanoi ? -12 : -18);
  mainDirLight.castShadow = true;
  mainDirLight.shadow.mapSize.set(1024, 1024);
  mainDirLight.shadow.bias = -0.0006;
  mainDirLight.shadow.normalBias = 0.024;
  const shadowSpan = isHanoi ? 52 : 85;
  mainDirLight.shadow.camera.left = -shadowSpan;
  mainDirLight.shadow.camera.right = shadowSpan;
  mainDirLight.shadow.camera.top = shadowSpan;
  mainDirLight.shadow.camera.bottom = -shadowSpan;
  mainDirLight.shadow.camera.near = 2;
  mainDirLight.shadow.camera.far = 220;
  mainDirLight.target.position.set(isHanoi ? 38 : 66, isHanoi ? 2 : 6, isHanoi ? -29 : -43);
  worldGroup.add(mainDirLight, mainDirLight.target);

  // Golden-Amber 2600K Parachute Flare (High Altitude + Ribbed Khaki Canopy + 8 Shroud Cords + Steel Canister + Smoke!)
  // Parented inside flareAnchorGroup offset relative to legacy (34, 8.8, -41) so Hanoi & Hill A1 BOTH frame high in sky!
  const flareOrigin = isHanoi ? new THREE.Vector3(48.0, 15.5, -29.0) : new THREE.Vector3(36.0, 13.8, -41.0);
  const legacyFlareRef = new THREE.Vector3(34.0, 8.8, -41.0);
  const flareAnchorGroup = new THREE.Group();
  flareAnchorGroup.position.copy(flareOrigin).sub(legacyFlareRef);
  worldGroup.add(flareAnchorGroup);

  const flareLight = new THREE.PointLight(0xffc674, isHanoi ? 56 : 52, isHanoi ? 64 : 76, 1.45);
  flareLight.position.copy(legacyFlareRef);
  flareAnchorGroup.add(flareLight);

  const flareBulb = new THREE.Group();
  flareBulb.userData.baseOrigin = flareOrigin.clone();

  // Burning HDR magnesium-phosphor flare core (> 1.0 linear triggers true Optical Halation!) & steel canister
  const bulbCore = new THREE.Mesh(
    new THREE.SphereGeometry(0.18, 10, 10),
    new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(2.8, 2.45, 1.75), toneMapped: false })
  );
  const flareCanister = new THREE.Mesh(
    new THREE.CylinderGeometry(0.062, 0.068, 0.38, 8),
    mats.gunSteel
  );
  flareCanister.position.y = 0.25;

  // Soft layered HDR volumetric glow halo
  const flareHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: mats.flareGlowTex,
      color: new THREE.Color().setRGB(1.65, 1.32, 0.82),
      transparent: true,
      opacity: 0.76,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    })
  );
  flareHalo.scale.set(6.4, 6.4, 1.0);

  // Matte backlit khaki-olive ribbed gore parachute canopy (NEVER pure clipped white!)
  const chuteGeo = new THREE.SphereGeometry(1.16, 16, 6, 0, Math.PI * 2, 0, Math.PI * 0.44);
  const cPos = chuteGeo.attributes.position;
  for (let i = 0; i < cPos.count; i++) {
    const cx = cPos.getX(i);
    const cy = cPos.getY(i);
    const cz = cPos.getZ(i);
    const ang = Math.atan2(cz, cx);
    const gore = 1.0 + 0.045 * Math.abs(Math.sin(ang * 4.0));
    cPos.setXYZ(i, cx * gore, cy, cz * gore);
  }
  chuteGeo.computeVertexNormals();
  const chute = new THREE.Mesh(
    chuteGeo,
    new THREE.MeshStandardMaterial({
      color: 0x6f6758,
      emissive: 0x5a3610,
      emissiveIntensity: 0.32,
      roughness: 0.96,
      metalness: 0.0,
      side: THREE.DoubleSide,
    })
  );
  chute.position.y = 2.6;

  // 8 Thin Dark Suspension Shroud Cords connecting canopy rim down to flare canister collar
  const cordVerts = new Float32Array(8 * 6);
  const rimR = 1.12;
  const rimY = 2.6 + Math.cos(Math.PI * 0.44) * 1.16;
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    cordVerts[i * 6 + 0] = Math.cos(a) * rimR;
    cordVerts[i * 6 + 1] = rimY;
    cordVerts[i * 6 + 2] = Math.sin(a) * rimR;
    cordVerts[i * 6 + 3] = Math.cos(a) * 0.055;
    cordVerts[i * 6 + 4] = 0.40;
    cordVerts[i * 6 + 5] = Math.sin(a) * 0.055;
  }
  const cordGeo = new THREE.BufferGeometry();
  cordGeo.setAttribute('position', new THREE.BufferAttribute(cordVerts, 3));
  const shroudCords = new THREE.LineSegments(
    cordGeo,
    new THREE.LineBasicMaterial({ color: 0x36322c, transparent: true, opacity: 0.85 })
  );

  // 2 Rising Phosphor Smoke Trail Sprites drifting gently above flare core
  for (let s = 0; s < 2; s++) {
    const pSmoke = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: mats.smokeTex,
        color: 0xd6cab6,
        transparent: true,
        opacity: s === 0 ? 0.34 : 0.22,
        depthWrite: false,
      })
    );
    pSmoke.position.set(0.18 + s * 0.35, 0.92 + s * 0.88, -0.10 - s * 0.16);
    pSmoke.scale.set(1.65 + s * 0.85, 1.55 + s * 0.75, 1.0);
    flareBulb.add(pSmoke);
  }

  flareBulb.add(bulbCore, flareCanister, flareHalo, chute, shroudCords);
  flareBulb.position.copy(legacyFlareRef);
  flareAnchorGroup.add(flareBulb);

  let bunkerLantern = null;
  let dawnExitFlood = null;

  if (isHanoi) {
    // Intimate warm 2000K kerosene lanterns inside dark shuttered shophouses & ambush alley (pooled via lightAnchors!)
    const lanternPositions = [
      [16.2, 2.05, -44.2, 14, 14, false], // NH1 dark breach room
      [26.4, 2.20, -48.6, 16, 15, true],  // NH2 stairwell (bunkerLantern anchor)
      [43.6, 2.05, -43.8, 14, 14, false], // NH3 garrison room
      [21.6, 2.05, -14.8, 14, 14, false], // SH1 south breach room
      [49.35, 1.85, -16.5, 13, 12, false], // Anti-armor ambush alley Bom Ba Cang staging
    ];
    lanternPositions.forEach(([lx, ly, lz, inten, dist, isBunker]) => {
      const l = createKeroseneLantern(mats, new THREE.Vector3(lx, ly, lz), inten, dist, 0xffa245, false);
      // Batch static lantern metal & glass meshes into staticBatcher while keeping soft glow Sprite!
      staticBatcher.addGroup(l.group, false);
      for (const ch of [...l.group.children]) {
        if (ch.isMesh && !ch.isSprite) l.group.remove(ch);
      }
      worldGroup.add(l.group);
      l.anchor.isBunkerLantern = isBunker;
      l.anchor.priority = isBunker ? 1 : 0;
      lightAnchors.push(l.anchor);
    });

    // Overcast Dec 20 Dawn Boulevard Fill
    dawnExitFlood = new THREE.PointLight(0xd2e7f7, 46, 52, 1.40);
    dawnExitFlood.position.set(54.0, 13.5, -29.0);
    worldGroup.add(dawnExitFlood);

    // Armored Car Headlight Pool registered as anchor
    lightAnchors.push({
      pos: new THREE.Vector3(55.2, 1.45, -27.2),
      color: 0xffe0a6,
      baseIntensity: 26,
      distance: 22,
      decay: 1.5,
      flicker: false,
      priority: 1,
    });
  } else {
    // Hill A1 2000K Shaded Kerosene Lanterns (Act 1 softened to 6.5 @ x=16.5 decay=2.0 -> zero mud glare; Act 4 deep inside bunker -> dark doorway!)
    const a1LanternSpecs = [
      [16.5, 2.45, -40.85, 6.5, 11, 0xffa44a, false, 2.0],
      [55.4, 6.25, -43.0, 14, 15, 0xff9842, false, 1.8],
      [84.8, 9.65, -55.8, 13, 14, 0xff8534, false, 1.8],
      [104.5, 11.45, -43.0, 10, 13, 0xff8f34, true, 2.0],
    ];
    a1LanternSpecs.forEach(([lx, ly, lz, inten, dist, colHex, isBunker, dec]) => {
      const l = createKeroseneLantern(mats, new THREE.Vector3(lx, ly, lz), inten, dist, colHex, false, dec);
      staticBatcher.addGroup(l.group, false);
      for (const ch of [...l.group.children]) {
        if (ch.isMesh && !ch.isSprite) l.group.remove(ch);
      }
      worldGroup.add(l.group);
      l.anchor.isBunkerLantern = isBunker;
      l.anchor.priority = isBunker ? 2 : 1;
      lightAnchors.push(l.anchor);
    });

    // Act 4 Misty Overcast 6500K Dawn Daylight Spill OUTSIDE Ham Ngam West Doorway (x=119.5, distance=22 -> NEVER washes out dark bunker interior!)
    dawnExitFlood = new THREE.PointLight(0xe0eff8, 26, 22, 1.6);
    dawnExitFlood.position.set(119.5, 15.2, -43.0);
    worldGroup.add(dawnExitFlood);
  }

  // Commit ALL static world geometry batches (walls, floors, shutters, barricades, sandbag cores, roofs, poles, lanterns -> ~10-14 draws!)
  staticBatcher.commit(worldGroup);

  // Reusable 3-PointLight Dynamic Pool (follows 3 nearest lightAnchors in main.js -> cuts shader lights from 14 to <= 5!)
  const pooledLights = [];
  const sortedInit = [...lightAnchors].sort((a, b) => (b.priority || 0) - (a.priority || 0));
  for (let i = 0; i < 3; i++) {
    const a = sortedInit[i] || lightAnchors[i];
    const pl = new THREE.PointLight(
      a ? a.color : 0xff9c42,
      a ? a.baseIntensity : 0,
      a ? a.distance : 16,
      a ? a.decay : 1.6
    );
    if (a) {
      pl.position.copy(a.pos);
      pl.userData.baseIntensity = a.baseIntensity;
      pl.userData.flicker = Boolean(a.flicker);
    } else {
      pl.position.set(0, -100, 0);
      pl.userData.baseIntensity = 0;
    }
    worldGroup.add(pl);
    pooledLights.push(pl);
    emberLights.push(pl);
    if (a && a.isBunkerLantern) bunkerLantern = pl;
  }
  if (!bunkerLantern && pooledLights.length) bunkerLantern = pooledLights[pooledLights.length - 1];

  // --------------------------------------------------------------------------
  // 6. LIGHTING ZONES, COVER NODES & MONSOON RAIN STREAKS
  // --------------------------------------------------------------------------
  for (const lz of (mapData?.lighting_zones || [])) {
    lightingZones.push({
      id: lz.id,
      type: lz.type,
      targetEV: lz.target_ev100,
      speedUp: lz.transition_speed_up || 1.8,
      speedDown: lz.transition_speed_down || 0.9,
      minX: cmToM(lz.bounds_min[0]),
      maxX: cmToM(lz.bounds_max[0]),
      minY: cmToM(lz.bounds_min[2]),
      maxY: cmToM(lz.bounds_max[2]),
      minZ: -cmToM(lz.bounds_max[1]),
      maxZ: -cmToM(lz.bounds_min[1]),
    });
  }

  for (const cn of (mapData?.cover_nodes || [])) {
    coverNodes.push({
      id: cn.id,
      pos: uePosToThree(cn.pos),
      facingDeg: cn.facing_deg || 0,
      facingRad: -THREE.MathUtils.degToRad(cn.facing_deg || 0),
      heightType: cn.height_type || 'low_110cm',
      canLeanLeft: Boolean(cn.can_lean_left),
      canLeanRight: Boolean(cn.can_lean_right),
      sector: cn.sector || '',
      act: cn.act || 1,
      zoneId: cn.zone_id || '',
    });
  }

  // Monsoon Rain Streak Particle System (480 delicate droplets with >= 3.6m near-camera exclusion so rain NEVER cuts across interior bunker walls!)
  const rainCount = 480;
  const rainPos = new Float32Array(rainCount * 6);
  for (let i = 0; i < rainCount; i++) {
    let rx = (rnd() - 0.5) * 32;
    let rz = (rnd() - 0.5) * 32;
    const distXZ = Math.hypot(rx, rz);
    if (distXZ < 3.6) {
      const ang = distXZ > 0.01 ? Math.atan2(rz, rx) : rnd() * Math.PI * 2;
      const pushR = 3.8 + rnd() * 11.0;
      rx = Math.cos(ang) * pushR;
      rz = Math.sin(ang) * pushR;
    }
    const ry = rnd() * 18;
    rainPos[i * 6 + 0] = rx;
    rainPos[i * 6 + 1] = ry;
    rainPos[i * 6 + 2] = rz;
    rainPos[i * 6 + 3] = rx - 0.055;
    rainPos[i * 6 + 4] = ry - 0.42;
    rainPos[i * 6 + 5] = rz;
  }
  const rainGeo = new THREE.BufferGeometry();
  rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
  const rainLines = new THREE.LineSegments(
    rainGeo,
    new THREE.LineBasicMaterial({
      color: 0xb0c4d2,
      transparent: true,
      opacity: isHanoi ? 0.13 : 0.15,
    })
  );
  worldGroup.add(rainLines);

  return {
    worldGroup,
    skyDomeMesh: skyDome,
    fireSprites,
    floorBoxes,
    wallColliders,
    breachableWalls,
    lightingZones,
    lightAnchors,
    pooledLights,
    lights: {
      hemiLight,
      mainDirLight,
      flareLight,
      flareBulb,
      bunkerLantern,
      dawnExitFlood,
      emberLights,
      skyDome,
      lightAnchors,
      pooledLights,
    },
    armoredCar,
    victoryFlagMesh,
    rainLines,
    coverNodes,
  };
}
