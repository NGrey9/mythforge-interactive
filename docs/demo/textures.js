import * as THREE from './vendor/three.module.min.js';

function seededRand(seed) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

function makeCanvas(size = 512) {
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  return [c, c.getContext('2d')];
}

function finalizeTex(canvas, repeatX = 1, repeatY = 1, isColor = true) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

export function createHillA1Materials() {
  // 1A. Vertical Dug Northwest Red-Clay Trench Wall (Matte layered laterite soil, pickaxe scars, NO glossy puddles)
  const [wallC, wallCtx] = makeCanvas(512);
  const [wallBC, wallBCtx] = makeCanvas(512);
  const rndWall = seededRand(19540505);

  wallCtx.fillStyle = '#5c3422';
  wallCtx.fillRect(0, 0, 512, 512);
  wallBCtx.fillStyle = '#808080';
  wallBCtx.fillRect(0, 0, 512, 512);

  // Horizontal earth strata bands
  for (let y = 0; y < 512; y += 16) {
    const shade = 0.82 + rndWall() * 0.34;
    wallCtx.fillStyle = `rgba(${Math.floor(96 * shade)}, ${Math.floor(54 * shade)}, ${Math.floor(35 * shade)}, 0.45)`;
    wallCtx.fillRect(0, y, 512, 10 + rndWall() * 14);
  }
  // Organic clumped red clay + pebbles
  for (let i = 0; i < 1800; i++) {
    const x = rndWall() * 512;
    const y = rndWall() * 512;
    const r = 3 + rndWall() * 18;
    const dark = rndWall() > 0.48;
    wallCtx.fillStyle = dark ? 'rgba(54, 27, 16, 0.30)' : 'rgba(132, 74, 47, 0.25)';
    wallCtx.beginPath();
    wallCtx.ellipse(x, y, r, r * (0.45 + rndWall() * 0.65), rndWall() * Math.PI, 0, Math.PI * 2);
    wallCtx.fill();

    const b = Math.floor(72 + rndWall() * 120);
    wallBCtx.fillStyle = `rgba(${b},${b},${b},0.38)`;
    wallBCtx.beginPath();
    wallBCtx.arc(x, y, r * 0.65, 0, Math.PI * 2);
    wallBCtx.fill();
  }
  // Vertical pickaxe/shovel excavation striations + dark rainwater runoff streaks
  for (let s = 0; s < 140; s++) {
    const sx = rndWall() * 512;
    const sy = rndWall() * 440;
    const sh = 40 + rndWall() * 160;
    wallCtx.fillStyle = rndWall() > 0.4 ? 'rgba(34, 18, 11, 0.22)' : 'rgba(146, 86, 56, 0.16)';
    wallCtx.fillRect(sx, sy, 2 + rndWall() * 5, sh);
    wallBCtx.fillStyle = 'rgba(42,42,42,0.32)';
    wallBCtx.fillRect(sx, sy, 3, sh);
  }

  const clayWallMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(wallC, 2, 2, true),
    bumpMap: finalizeTex(wallBC, 2, 2, false),
    bumpScale: 0.18,
    roughness: 0.94,
    metalness: 0.02,
  });

  // 1B. Horizontal Wet Red-Clay Trench Floor (Subtle organic rainwater sheen streaks, never harsh circles)
  const [mudC, mudCtx] = makeCanvas(512);
  const [mudRC, mudRCtx] = makeCanvas(512);
  const [mudBC, mudBCtx] = makeCanvas(512);
  const rndMud = seededRand(19540506);

  mudCtx.fillStyle = '#472718';
  mudCtx.fillRect(0, 0, 512, 512);
  mudRCtx.fillStyle = '#d4d4d4'; // damp matte earth default (~0.83)
  mudRCtx.fillRect(0, 0, 512, 512);
  mudBCtx.fillStyle = '#808080';
  mudBCtx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 1600; i++) {
    const x = rndMud() * 512;
    const y = rndMud() * 512;
    const r = 4 + rndMud() * 22;
    const dark = rndMud() > 0.5;
    mudCtx.fillStyle = dark ? 'rgba(44, 21, 12, 0.30)' : 'rgba(112, 60, 38, 0.24)';
    mudCtx.beginPath();
    mudCtx.ellipse(x, y, r, r * (0.5 + rndMud() * 0.7), rndMud() * Math.PI, 0, Math.PI * 2);
    mudCtx.fill();

    const b = Math.floor(85 + rndMud() * 110);
    mudBCtx.fillStyle = `rgba(${b},${b},${b},0.35)`;
    mudBCtx.beginPath();
    mudBCtx.arc(x, y, r * 0.65, 0, Math.PI * 2);
    mudBCtx.fill();
  }
  // Subtle damp boot-trodden rainwater channels along trench floor (soft gradient edges!)
  for (let i = 0; i < 24; i++) {
    const x = rndMud() * 512;
    const y = rndMud() * 512;
    const rx = 18 + rndMud() * 38;
    const gCol = mudCtx.createRadialGradient(x, y, 2, x, y, rx);
    gCol.addColorStop(0, 'rgba(24, 14, 10, 0.45)');
    gCol.addColorStop(1, 'rgba(24, 14, 10, 0.0)');
    mudCtx.fillStyle = gCol;
    mudCtx.beginPath();
    mudCtx.arc(x, y, rx, 0, Math.PI * 2);
    mudCtx.fill();

    const gRough = mudRCtx.createRadialGradient(x, y, 2, x, y, rx);
    gRough.addColorStop(0, 'rgba(92, 92, 92, 0.68)'); // damp sheen (~0.36), soft transition
    gRough.addColorStop(1, 'rgba(212, 212, 212, 0.0)');
    mudRCtx.fillStyle = gRough;
    mudRCtx.beginPath();
    mudRCtx.arc(x, y, rx, 0, Math.PI * 2);
    mudRCtx.fill();
  }

  const mudFloorMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(mudC, 2, 2, true),
    roughnessMap: finalizeTex(mudRC, 2, 2, false),
    bumpMap: finalizeTex(mudBC, 2, 2, false),
    bumpScale: 0.14,
    roughness: 0.88,
    metalness: 0.04,
  });

  // 2. Stacked Wet Burlap Sandbags
  const [sbC, sbCtx] = makeCanvas(512);
  const [sbBC, sbBCtx] = makeCanvas(512);
  const rndSb = seededRand(540507);
  sbCtx.fillStyle = '#5c4c37';
  sbCtx.fillRect(0, 0, 512, 512);
  sbBCtx.fillStyle = '#303030';
  sbBCtx.fillRect(0, 0, 512, 512);

  const rows = 8;
  const cols = 4;
  const bagH = 512 / rows;
  const bagW = 512 / cols;
  for (let row = 0; row < rows; row++) {
    const offset = (row % 2) * (bagW * 0.5);
    for (let col = -1; col <= cols; col++) {
      const bx = col * bagW + offset + 4;
      const by = row * bagH + 4;
      const bw = bagW - 8;
      const bh = bagH - 8;
      const shade = 0.82 + rndSb() * 0.28;
      const rCol = Math.floor(118 * shade);
      const gCol = Math.floor(97 * shade);
      const bCol = Math.floor(69 * shade);
      const grad = sbCtx.createRadialGradient(
        bx + bw * 0.5, by + bh * 0.45, 6,
        bx + bw * 0.5, by + bh * 0.5, bw * 0.65
      );
      grad.addColorStop(0, `rgb(${rCol},${gCol},${bCol})`);
      grad.addColorStop(1, `rgb(${Math.floor(rCol * 0.55)},${Math.floor(gCol * 0.5)},${Math.floor(bCol * 0.45)})`);
      sbCtx.fillStyle = grad;
      sbCtx.beginPath();
      sbCtx.roundRect(bx, by, bw, bh, 14);
      sbCtx.fill();

      // Mud streaks on burlap
      sbCtx.fillStyle = 'rgba(72, 38, 22, 0.34)';
      sbCtx.fillRect(bx + 4, by + bh * 0.55, bw - 8, bh * 0.38);

      const bGrad = sbBCtx.createRadialGradient(
        bx + bw * 0.5, by + bh * 0.5, 4,
        bx + bw * 0.5, by + bh * 0.5, bw * 0.6
      );
      bGrad.addColorStop(0, '#f0f0f0');
      bGrad.addColorStop(1, '#3a3a3a');
      sbBCtx.fillStyle = bGrad;
      sbBCtx.beginPath();
      sbBCtx.roundRect(bx, by, bw, bh, 14);
      sbBCtx.fill();
    }
  }
  // Fine jute weave crosshatch
  sbCtx.strokeStyle = 'rgba(28, 22, 14, 0.16)';
  for (let i = 0; i < 512; i += 6) {
    sbCtx.beginPath(); sbCtx.moveTo(i, 0); sbCtx.lineTo(i, 512); sbCtx.stroke();
    sbCtx.beginPath(); sbCtx.moveTo(0, i); sbCtx.lineTo(512, i); sbCtx.stroke();
  }

  const sandbagMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(sbC, 1, 1, true),
    bumpMap: finalizeTex(sbBC, 1, 1, false),
    bumpScale: 0.18,
    roughness: 0.86,
    metalness: 0.02,
  });

  // 3. Charred Wet Trench Timber
  const [wdC, wdCtx] = makeCanvas(512);
  const [wdBC, wdBCtx] = makeCanvas(512);
  const rndWd = seededRand(19461219);
  wdCtx.fillStyle = '#332419';
  wdCtx.fillRect(0, 0, 512, 512);
  wdBCtx.fillStyle = '#787878';
  wdBCtx.fillRect(0, 0, 512, 512);

  for (let p = 0; p < 6; p++) {
    const py = (p / 6) * 512;
    const ph = 512 / 6;
    const tone = 0.78 + rndWd() * 0.35;
    wdCtx.fillStyle = `rgb(${Math.floor(58 * tone)},${Math.floor(42 * tone)},${Math.floor(29 * tone)})`;
    wdCtx.fillRect(0, py + 2, 512, ph - 4);
    for (let g = 0; g < 70; g++) {
      const gy = py + rndWd() * ph;
      wdCtx.fillStyle = rndWd() > 0.5 ? 'rgba(20,14,10,0.32)' : 'rgba(96,72,50,0.22)';
      wdCtx.fillRect(0, gy, 512, 1 + rndWd() * 2.5);
      const bv = Math.floor(60 + rndWd() * 130);
      wdBCtx.fillStyle = `rgba(${bv},${bv},${bv},0.4)`;
      wdBCtx.fillRect(0, gy, 512, 2);
    }
    wdCtx.fillStyle = '#120d09';
    wdCtx.fillRect(0, py, 512, 3);
  }

  const woodMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(wdC, 1, 1, true),
    bumpMap: finalizeTex(wdBC, 1, 1, false),
    bumpScale: 0.12,
    roughness: 0.78,
    metalness: 0.04,
  });

  // 4. Colonial Weathered Brick Masonry (Hầm Ngầm)
  const [brC, brCtx] = makeCanvas(512);
  const [brBC, brBCtx] = makeCanvas(512);
  const rndBr = seededRand(195407);
  brCtx.fillStyle = '#6f6553'; // damp mortar
  brCtx.fillRect(0, 0, 512, 512);
  brBCtx.fillStyle = '#2a2a2a';
  brBCtx.fillRect(0, 0, 512, 512);

  const bRows = 16;
  const bCols = 8;
  const bh = 512 / bRows;
  const bw = 512 / bCols;
  for (let r = 0; r < bRows; r++) {
    const off = (r % 2) * (bw * 0.5);
    for (let c = -1; c <= bCols; c++) {
      const x = c * bw + off + 2;
      const y = r * bh + 2;
      const t = 0.75 + rndBr() * 0.4;
      const isPlaster = rndBr() > 0.72;
      brCtx.fillStyle = isPlaster
        ? `rgb(${Math.floor(150 * t)},${Math.floor(126 * t)},${Math.floor(88 * t)})`
        : `rgb(${Math.floor(118 * t)},${Math.floor(58 * t)},${Math.floor(42 * t)})`;
      brCtx.fillRect(x, y, bw - 4, bh - 4);
      const bv = Math.floor(155 + rndBr() * 70);
      brBCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
      brBCtx.fillRect(x, y, bw - 4, bh - 4);
    }
  }
  // Vertical damp soot streaks
  for (let s = 0; s < 40; s++) {
    const sx = rndBr() * 512;
    brCtx.fillStyle = 'rgba(18, 16, 14, 0.22)';
    brCtx.fillRect(sx, 0, 6 + rndBr() * 16, 512);
  }

  const brickMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(brC, 2, 1, true),
    bumpMap: finalizeTex(brBC, 2, 1, false),
    bumpScale: 0.12,
    roughness: 0.68,
    metalness: 0.06,
  });

  // 5. Lens Rain & Red-Clay Mud Edge Mask (for GLSL Bodycam Post-Process)
  const [lmC, lmCtx] = makeCanvas(512);
  const rndLm = seededRand(195499);
  lmCtx.fillStyle = '#000000';
  lmCtx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 180; i++) {
    const ang = rndLm() * Math.PI * 2;
    const dist = 0.48 + rndLm() * 0.50;
    const x = 256 + Math.cos(ang) * dist * 256;
    const y = 256 + Math.sin(ang) * dist * 256;
    const rad = 3 + rndLm() * 15;
    const isMud = rndLm() > 0.58;
    const g = lmCtx.createRadialGradient(x, y, 0.5, x, y, rad);
    if (isMud) {
      g.addColorStop(0, 'rgba(235, 40, 0, 0.95)'); // R = mud opacity
      g.addColorStop(1, 'rgba(0, 0, 0, 0)');
    } else {
      g.addColorStop(0, 'rgba(0, 220, 0, 0.85)'); // G = rainwater droplet sheen
      g.addColorStop(1, 'rgba(0, 0, 0, 0)');
    }
    lmCtx.fillStyle = g;
    lmCtx.beginPath();
    lmCtx.arc(x, y, rad, 0, Math.PI * 2);
    lmCtx.fill();
  }
  const lensMaskTex = new THREE.CanvasTexture(lmC);

  // 6. Victory Flag Texture (1954 weathered crimson & gold star)
  const [flC, flCtx] = makeCanvas(256);
  flCtx.fillStyle = '#a81b1b';
  flCtx.fillRect(0, 0, 256, 256);
  flCtx.fillStyle = '#e5be3b';
  flCtx.beginPath();
  const cx = 128, cy = 128, outer = 58, inner = 23;
  for (let i = 0; i < 10; i++) {
    const r = i % 2 === 0 ? outer : inner;
    const a = (i * Math.PI) / 5 - Math.PI / 2;
    const px = cx + Math.cos(a) * r;
    const py = cy + Math.sin(a) * r;
    if (i === 0) flCtx.moveTo(px, py);
    else flCtx.lineTo(px, py);
  }
  flCtx.closePath();
  flCtx.fill();
  // Mud weathering on lower hem
  flCtx.fillStyle = 'rgba(58, 30, 18, 0.35)';
  flCtx.fillRect(0, 196, 256, 60);
  const flagMat = new THREE.MeshStandardMaterial({
    map: finalizeTex(flC, 1, 1, true),
    roughness: 0.88,
    side: THREE.DoubleSide,
  });

  // 7. Parachute Flare Volumetric Halo Texture
  const [fhC, fhCtx] = makeCanvas(256);
  const fhGrad = fhCtx.createRadialGradient(128, 128, 4, 128, 128, 126);
  fhGrad.addColorStop(0.0, 'rgba(255, 250, 224, 1.0)');
  fhGrad.addColorStop(0.22, 'rgba(255, 210, 128, 0.72)');
  fhGrad.addColorStop(0.55, 'rgba(255, 165, 76, 0.22)');
  fhGrad.addColorStop(1.0, 'rgba(255, 130, 40, 0.0)');
  fhCtx.fillStyle = fhGrad;
  fhCtx.fillRect(0, 0, 256, 256);
  const flareGlowTex = new THREE.CanvasTexture(fhC);

  return {
    byTag: {
      Clay_Mud: clayWallMat,
      WetMudSandbag: clayWallMat,
      Sandbag_Wet: sandbagMat,
      Wood_Timber: woodMat,
      Wood_Thick: woodMat,
      Wood_Medium: woodMat,
      Wood: woodMat,
      Brick_Masonry: brickMat,
      ColonialBrick: brickMat,
      BunkerConcrete: brickMat,
      CorrugatedIron: new THREE.MeshStandardMaterial({ color: 0x5d656a, roughness: 0.52, metalness: 0.68 }),
    },
    mudFloorMat,
    clayWallMat,
    flareGlowTex,
    flagMat,
    lensMaskTex,
    gunWood: new THREE.MeshStandardMaterial({ map: finalizeTex(wdC, 1, 1, true), color: 0x995e35, roughness: 0.44, metalness: 0.06 }),
    gunSteel: new THREE.MeshStandardMaterial({ color: 0x454e58, roughness: 0.30, metalness: 0.80 }),
    vietMinhCloth: new THREE.MeshStandardMaterial({ color: 0x5c6647, roughness: 0.90, metalness: 0.0 }),
    vietMinhPith: new THREE.MeshStandardMaterial({ color: 0x4e593a, roughness: 0.92, metalness: 0.0 }),
    whiteNightBand: new THREE.MeshStandardMaterial({ color: 0xe4dfd1, emissive: 0x181612, roughness: 0.86, metalness: 0.0 }),
    frenchUniform: new THREE.MeshStandardMaterial({ color: 0x8f8064, roughness: 0.82, metalness: 0.0 }),
    frenchHelmetWet: new THREE.MeshStandardMaterial({ color: 0x4b5548, roughness: 0.26, metalness: 0.28 }),
    skinMat: new THREE.MeshStandardMaterial({ color: 0xa67859, roughness: 0.72, metalness: 0.0 }),
  };
}
