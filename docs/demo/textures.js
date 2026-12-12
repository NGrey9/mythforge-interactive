import * as THREE from './vendor/three.module.min.js';

// ============================================================================
// PROJECT 54 — PHOTOREALISTIC PBR MATERIAL & IBL PIPELINE (WebGL2 / Three.js)
// 100% Free CC0 Local Poly Haven 1K Scans (21 Textures) + PMREM Night/Dawn IBL
// Zero external CDN fetches · Zero paid assets · 60 FPS GPU-friendly budgets
// ============================================================================

function seededRand(seed) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

function makeCanvas(width = 512, height = width) {
  const c = document.createElement('canvas');
  c.width = width;
  c.height = height;
  return [c, c.getContext('2d')];
}

function finalizeCanvasTex(canvas, repeatX = 1, repeatY = 1, isColor = true, maxAniso = 8) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = maxAniso;
  tex.needsUpdate = true;
  return tex;
}

// Deterministic horizontally-tileable 2D multi-octave value-noise fBm for photographic SkyDomes
function makePeriodicFbmSampler(seed) {
  const rnd = seededRand(seed);
  const TABLE_SIZE = 4096;
  const table = new Float32Array(TABLE_SIZE);
  for (let i = 0; i < TABLE_SIZE; i++) table[i] = rnd();

  function hash2(ix, iy, off) {
    let h = Math.imul(ix, 374761393) + Math.imul(iy, 668265263) + Math.imul(off, 1442695041);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return table[(h ^ (h >>> 16)) & 4095];
  }

  function valueNoisePeriodicX(x, y, periodX, off) {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const fx = x - ix;
    const fy = y - iy;
    // Quintic C2 fade for ultra-silky organic atmospheric clouds (zero grid creases)
    const ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0);
    const uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0);

    const x0 = ((ix % periodX) + periodX) % periodX;
    const x1 = (x0 + 1) % periodX;
    const y0 = iy;
    const y1 = iy + 1;

    const a = hash2(x0, y0, off);
    const b = hash2(x1, y0, off);
    const c = hash2(x0, y1, off);
    const d = hash2(x1, y1, off);

    const ab = a + (b - a) * ux;
    const cd = c + (d - c) * ux;
    return ab + (cd - ab) * uy;
  }

  return function fbm(u, v, basePx, basePy, octaves, off = 0) {
    let sum = 0.0;
    let amp = 0.5;
    let norm = 0.0;
    let px = basePx;
    let py = basePy;
    for (let o = 0; o < octaves; o++) {
      sum += amp * valueNoisePeriodicX(u * px, v * py, px, off + o * 17);
      norm += amp;
      amp *= 0.52;
      px <<= 1;
      py <<= 1;
    }
    return sum / norm;
  };
}

function smoothstep(edge0, edge1, x) {
  const t = Math.max(0.0, Math.min(1.0, (x - edge0) / (edge1 - edge0)));
  return t * t * (3.0 - 2.0 * t);
}

// Synthesize Equirectangular HDR-like Environment Map for PMREM IBL reflections
// AND export photographic fBm Atmospheric SkyDome textures (Night Monsoon + May 7 6500K Dawn)
function synthesizeEnvironmentMap(pmrem, mode) {
  const W = 1024;
  const H = 512;
  const [c, ctx] = makeCanvas(W, H);
  const skyGrad = ctx.createLinearGradient(0, 0, 0, H);

  if (mode === 'night') {
    // Stormy Indochina monsoon night sky (slate-navy zenith -> smoky blue-grey mist -> subtle horizon glow, NEVER #000000!)
    skyGrad.addColorStop(0.00, '#0d1621');
    skyGrad.addColorStop(0.20, '#162434');
    skyGrad.addColorStop(0.38, '#233446');
    skyGrad.addColorStop(0.47, '#344454');
    skyGrad.addColorStop(0.51, '#433b35');
    skyGrad.addColorStop(0.57, '#271f19');
    skyGrad.addColorStop(0.76, '#1a1410');
    skyGrad.addColorStop(1.00, '#110d0b');
    ctx.fillStyle = skyGrad;
    ctx.fillRect(0, 0, W, H);

    // Subtle diffused moonlit cloud break high in upper storm hemisphere
    const moonGlow = ctx.createRadialGradient(690, 118, 12, 690, 118, 220);
    moonGlow.addColorStop(0.0, 'rgba(176, 206, 228, 0.54)');
    moonGlow.addColorStop(0.38, 'rgba(104, 140, 170, 0.28)');
    moonGlow.addColorStop(1.0, 'rgba(28, 44, 62, 0.0)');
    ctx.fillStyle = moonGlow;
    ctx.fillRect(0, 0, W, 320);

    // Distant warm horizon artillery / burning barricade haze (softly diffused — no blinding white specular spike!)
    const flareGlow = ctx.createRadialGradient(285, 244, 10, 285, 244, 220);
    flareGlow.addColorStop(0.0, 'rgba(232, 160, 84, 0.50)');
    flareGlow.addColorStop(0.34, 'rgba(184, 102, 44, 0.28)');
    flareGlow.addColorStop(0.68, 'rgba(116, 58, 26, 0.11)');
    flareGlow.addColorStop(1.0, 'rgba(46, 26, 16, 0.0)');
    ctx.fillStyle = flareGlow;
    ctx.fillRect(0, 80, 620, 340);

    // Secondary distant ember/artillery horizon glow on opposite ridge
    const emberHorizon = ctx.createRadialGradient(840, 250, 8, 840, 250, 155);
    emberHorizon.addColorStop(0.0, 'rgba(208, 120, 52, 0.40)');
    emberHorizon.addColorStop(0.5, 'rgba(128, 62, 26, 0.15)');
    emberHorizon.addColorStop(1.0, 'rgba(34, 20, 14, 0.0)');
    ctx.fillStyle = emberHorizon;
    ctx.fillRect(620, 120, 404, 260);
  } else {
    // Overcast misty 6500K May 7, 1954 Dien Bien Phu morning dawn sky
    skyGrad.addColorStop(0.00, '#68889e');
    skyGrad.addColorStop(0.22, '#92b1c4');
    skyGrad.addColorStop(0.39, '#c3dae7');
    skyGrad.addColorStop(0.49, '#e4eff5');
    skyGrad.addColorStop(0.54, '#bacbd4');
    skyGrad.addColorStop(0.62, '#6f655c');
    skyGrad.addColorStop(0.80, '#4a3c32');
    skyGrad.addColorStop(1.00, '#2e241d');
    ctx.fillStyle = skyGrad;
    ctx.fillRect(0, 0, W, H);

    // Diffused pale morning sun glow breaking through high monsoon mist
    const dawnSun = ctx.createRadialGradient(512, 194, 22, 512, 194, 330);
    dawnSun.addColorStop(0.0, 'rgba(255, 253, 246, 0.86)');
    dawnSun.addColorStop(0.38, 'rgba(226, 240, 247, 0.54)');
    dawnSun.addColorStop(1.0, 'rgba(164, 194, 212, 0.0)');
    ctx.fillStyle = dawnSun;
    ctx.fillRect(0, 16, W, 344);
  }

  // Write horizontally-tileable 5-octave domain-warped fBm cloud field directly to ImageData (ZERO ellipse banding or seam!)
  const imgData = ctx.getImageData(0, 0, W, H);
  const data = imgData.data;
  const fbm = makePeriodicFbmSampler(mode === 'night' ? 19540506 : 19540507);
  const skyMaxY = 266;

  for (let y = 0; y < skyMaxY; y++) {
    const vNorm = y / 256.0; // 0 zenith -> 1 horizon
    const elev = Math.max(0.02, (262.0 - y) / 262.0);
    // Perspective cloud-plane foreshortening toward horizon
    const vProj = 0.34 / (elev + 0.17);
    const horizonFade = smoothstep(0.02, 0.24, elev);
    const zenithFade = smoothstep(0.0, 0.11, vNorm);
    const envelope = horizonFade * zenithFade;

    // Gentle highland horizon mist veil for Dawn mode right around y = 212..264
    const dawnMistBand = mode === 'dawn'
      ? smoothstep(0.76, 0.98, vNorm) * (1.0 - smoothstep(0.99, 1.04, vNorm))
      : 0.0;

    const rowOffset = y * W * 4;
    for (let x = 0; x < W; x++) {
      const u = x / W;
      const idx = rowOffset + x * 4;

      if (envelope > 0.002) {
        // Subtle 2-octave domain warp creates billowing organic stratocumulus breaks
        const wx = (fbm(u, vProj * 0.48, 4, 4, 2, 11) - 0.5) * 0.055;
        const wy = (fbm(u + 0.27, vProj * 0.48 + 0.19, 4, 4, 2, 37) - 0.5) * 0.20;
        let uw = u + wx;
        if (uw < 0.0) uw += 1.0;
        else if (uw >= 1.0) uw -= 1.0;

        // 5-octave macro cloud mass + 4-octave high wispy cloud detail (100% periodic in X)
        const nMain = fbm(uw, vProj + wy, 6, 4, 5, 73);
        const nWisp = fbm((uw + 0.43) % 1.0, vProj * 1.6 + 1.7, 8, 6, 4, 131);
        const densityRaw = nMain * 0.76 + nWisp * 0.24;

        let r = data[idx];
        let g = data[idx + 1];
        let b = data[idx + 2];

        if (mode === 'night') {
          const cloudAlpha = smoothstep(0.36, 0.78, densityRaw) * envelope * 0.68;
          // Edge highlight vs dense stormy belly
          const rimNoise = smoothstep(0.34, 0.62, nWisp) * (1.0 - smoothstep(0.56, 0.84, nMain));

          // Periodic angular distance to Moon break (690/1024, 118/512)
          let dMoonU = Math.abs(u - 690 / W);
          if (dMoonU > 0.5) dMoonU = 1.0 - dMoonU;
          const dMoonV = (y - 118) / H;
          const moonGlowAmt = Math.exp(-(dMoonU * dMoonU * 22.0 + dMoonV * dMoonV * 28.0));

          // Periodic angular distance to distant horizon artillery/fire glow (285/1024, 244/512)
          let dFireU = Math.abs(u - 285 / W);
          if (dFireU > 0.5) dFireU = 1.0 - dFireU;
          const dFireV = (y - 244) / H;
          const fireGlowAmt = Math.exp(-(dFireU * dFireU * 20.0 + dFireV * dFireV * 34.0));

          // Base stormy cloud shadow (deep blue-slate) + silver moonlit edges + faint warm horizon bounce
          const thick = smoothstep(0.45, 0.82, nMain);
          let cR = 46 * (1.0 - thick) + 17 * thick + rimNoise * 38 + moonGlowAmt * (58 + rimNoise * 46) + fireGlowAmt * 66;
          let cG = 64 * (1.0 - thick) + 27 * thick + rimNoise * 48 + moonGlowAmt * (74 + rimNoise * 56) + fireGlowAmt * 38;
          let cB = 82 * (1.0 - thick) + 40 * thick + rimNoise * 58 + moonGlowAmt * (92 + rimNoise * 64) + fireGlowAmt * 18;

          r = r + (cR - r) * cloudAlpha;
          g = g + (cG - g) * cloudAlpha;
          b = b + (cB - b) * cloudAlpha;
        } else {
          // Misty 6500K May 7 Dawn overcast cloud strata with soft backlit silver-warm bloom
          const cloudAlpha = smoothstep(0.30, 0.80, densityRaw) * envelope * 0.62;
          const wispBright = smoothstep(0.38, 0.78, nWisp);
          const bellyShade = smoothstep(0.44, 0.84, nMain);

          // Periodic angular distance to diffused morning sun (0.5, 194/512)
          let dSunU = Math.abs(u - 0.5);
          if (dSunU > 0.5) dSunU = 1.0 - dSunU;
          const dSunV = (y - 194) / H;
          const sunRim = Math.exp(-(dSunU * dSunU * 14.0 + dSunV * dSunV * 24.0));

          // Silky cool slate-blue cloud undersides transitioning to luminous pale morning silver-cream
          let cR = 228 * (1.0 - bellyShade * 0.34) + wispBright * 20 + sunRim * 32;
          let cG = 238 * (1.0 - bellyShade * 0.27) + wispBright * 18 + sunRim * 28;
          let cB = 245 * (1.0 - bellyShade * 0.20) + wispBright * 14 + sunRim * 20;

          r = r + (cR - r) * cloudAlpha;
          g = g + (cG - g) * cloudAlpha;
          b = b + (cB - b) * cloudAlpha;
        }

        if (dawnMistBand > 0.002) {
          const mistA = dawnMistBand * 0.36;
          r = r + (226 - r) * mistA;
          g = g + (238 - g) * mistA;
          b = b + (244 - b) * mistA;
        }

        data[idx] = Math.max(0, Math.min(255, r));
        data[idx + 1] = Math.max(0, Math.min(255, g));
        data[idx + 2] = Math.max(0, Math.min(255, b));
      }
    }
  }
  ctx.putImageData(imgData, 0, 0);

  const skyTex = new THREE.CanvasTexture(c);
  skyTex.mapping = THREE.EquirectangularReflectionMapping;
  skyTex.wrapS = THREE.RepeatWrapping;
  skyTex.wrapT = THREE.ClampToEdgeWrapping;
  skyTex.colorSpace = THREE.SRGBColorSpace;
  skyTex.needsUpdate = true;

  if (!pmrem) return { envTex: skyTex, skyTex };
  const envRT = pmrem.fromEquirectangular(skyTex);
  return { envTex: envRT.texture, skyTex };
}

// Procedural 1946 Hanoi Colonial Cement-Tile Floor (warm weathered ochre & slate)
function createColonialTileTexture(maxAniso) {
  const [c, ctx] = makeCanvas(512, 512);
  const rnd = seededRand(19461219);
  ctx.fillStyle = '#4f483e';
  ctx.fillRect(0, 0, 512, 512);

  const cells = 8;
  const step = 512 / cells;
  for (let y = 0; y < cells; y++) {
    for (let x = 0; x < cells; x++) {
      const alt = (x + y) % 2 === 0;
      const shade = 0.84 + rnd() * 0.24;
      const r = Math.floor((alt ? 156 : 92) * shade);
      const g = Math.floor((alt ? 132 : 86) * shade);
      const b = Math.floor((alt ? 98 : 76) * shade);
      ctx.fillStyle = `rgb(${r},${g},${b})`;
      ctx.fillRect(x * step + 2, y * step + 2, step - 4, step - 4);

      // Subtle inner colonial border motif
      ctx.strokeStyle = alt ? 'rgba(84, 66, 46, 0.25)' : 'rgba(176, 156, 120, 0.16)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x * step + 8, y * step + 8, step - 16, step - 16);
    }
  }
  // Dust, plaster rubble & damp grime streaks
  for (let i = 0; i < 420; i++) {
    ctx.fillStyle = rnd() > 0.5 ? 'rgba(34, 26, 20, 0.16)' : 'rgba(176, 152, 118, 0.12)';
    ctx.beginPath();
    ctx.arc(rnd() * 512, rnd() * 512, 3 + rnd() * 14, 0, Math.PI * 2);
    ctx.fill();
  }
  return finalizeCanvasTex(c, 2, 2, true, maxAniso);
}

// Procedural Corrugated Galvanized Iron Normal/Bump & Albedo
function createCorrugatedIronTextures(maxAniso) {
  const [c, ctx] = makeCanvas(256, 256);
  const [b, bCtx] = makeCanvas(256, 256);
  const rnd = seededRand(195411);

  for (let x = 0; x < 256; x++) {
    const wave = Math.sin((x / 256) * Math.PI * 2 * 14) * 0.5 + 0.5;
    const base = Math.floor(78 + wave * 42);
    ctx.fillStyle = `rgb(${base},${base + 5},${base + 9})`;
    ctx.fillRect(x, 0, 1, 256);
    const bv = Math.floor(40 + wave * 195);
    bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
    bCtx.fillRect(x, 0, 1, 256);
  }
  // Rust streaks & bullet weathering
  for (let i = 0; i < 95; i++) {
    const rx = rnd() * 256;
    const ry = rnd() * 256;
    ctx.fillStyle = `rgba(${104 + Math.floor(rnd() * 35)}, ${52 + Math.floor(rnd() * 24)}, 28, ${0.18 + rnd() * 0.25})`;
    ctx.fillRect(rx, ry, 4 + rnd() * 14, 14 + rnd() * 68);
  }
  return {
    map: finalizeCanvasTex(c, 2, 2, true, maxAniso),
    bumpMap: finalizeCanvasTex(b, 2, 2, false, maxAniso),
  };
}

// Diegetic Cracked-Mortar & Faint White Chalk Breach Cue Overlay (Hanoi 1946 duc tuong thong nha)
function createBreachCueTexture(maxAniso) {
  const [c, ctx] = makeCanvas(512, 512);
  const rnd = seededRand(19461220);
  ctx.clearRect(0, 0, 512, 512);

  // Dark chipped plaster & mortar cracks radiating from center
  ctx.strokeStyle = 'rgba(22, 14, 10, 0.82)';
  for (let i = 0; i < 16; i++) {
    let x = 256 + (rnd() - 0.5) * 65;
    let y = 256 + (rnd() - 0.5) * 85;
    const ang = (i / 16) * Math.PI * 2 + (rnd() - 0.5) * 0.35;
    ctx.lineWidth = 2.0 + rnd() * 3.5;
    ctx.beginPath();
    ctx.moveTo(x, y);
    for (let s = 0; s < 5; s++) {
      x += Math.cos(ang + (rnd() - 0.5) * 0.6) * (22 + rnd() * 26);
      y += Math.sin(ang + (rnd() - 0.5) * 0.6) * (22 + rnd() * 26);
      ctx.lineTo(x, y);
    }
    ctx.stroke();
  }

  // Exposed raw dark-red brick hollow patch in middle
  for (let i = 0; i < 36; i++) {
    ctx.fillStyle = rnd() > 0.45 ? 'rgba(98, 42, 26, 0.52)' : 'rgba(32, 20, 14, 0.48)';
    ctx.fillRect(185 + rnd() * 135, 175 + rnd() * 160, 18 + rnd() * 26, 8 + rnd() * 14);
  }

  // Hand-drawn weathered white chalk sapper X mark (authentic Tu Ve Thanh breach cue)
  ctx.save();
  ctx.strokeStyle = 'rgba(232, 224, 202, 0.72)';
  ctx.lineWidth = 9;
  ctx.lineCap = 'round';
  ctx.setLineDash([14, 6]);
  ctx.beginPath();
  ctx.moveTo(175, 175);
  ctx.lineTo(337, 337);
  ctx.moveTo(337, 175);
  ctx.lineTo(175, 337);
  ctx.stroke();

  // Chalk outer ring
  ctx.lineWidth = 5;
  ctx.setLineDash([12, 9]);
  ctx.beginPath();
  ctx.arc(256, 256, 118, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  tex.needsUpdate = true;
  return tex;
}

// Procedural 512x512 Rain-Soaked Woven Military Twill Cloth + Mud Spatter & Seam Detail
function createUniformClothTextures(maxAniso, baseHex = '#424b31', seed = 195401) {
  const [c, ctx] = makeCanvas(512, 512);
  const [rC, rCtx] = makeCanvas(512, 512);
  const rnd = seededRand(seed);

  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);
  rCtx.fillStyle = '#ebeceb';
  rCtx.fillRect(0, 0, 512, 512);

  // Fine diagonal cotton-twill fabric weave & warp/weft grain
  for (let i = -512; i < 1024; i += 4) {
    ctx.strokeStyle = i % 8 === 0 ? 'rgba(255, 252, 240, 0.045)' : 'rgba(12, 16, 10, 0.075)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i + 512, 512);
    ctx.stroke();
  }
  for (let y = 0; y < 512; y += 3) {
    ctx.fillStyle = y % 6 === 0 ? 'rgba(18, 22, 14, 0.06)' : 'rgba(220, 218, 200, 0.03)';
    ctx.fillRect(0, y, 512, 1);
  }

  // Subtle vertical cloth-fold shading & stitched seam lines
  for (let s = 0; s < 5; s++) {
    const sx = 52 + s * 102 + (rnd() - 0.5) * 14;
    const foldGrad = ctx.createLinearGradient(sx - 24, 0, sx + 24, 0);
    foldGrad.addColorStop(0.0, 'rgba(12, 16, 10, 0.0)');
    foldGrad.addColorStop(0.45, 'rgba(12, 16, 10, 0.22)');
    foldGrad.addColorStop(0.65, 'rgba(220, 216, 194, 0.07)');
    foldGrad.addColorStop(1.0, 'rgba(12, 16, 10, 0.0)');
    ctx.fillStyle = foldGrad;
    ctx.fillRect(sx - 24, 0, 48, 512);
  }
  // Double-stitched military tunic seam
  ctx.strokeStyle = 'rgba(24, 28, 18, 0.42)';
  ctx.setLineDash([7, 5]);
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(252, 0);
  ctx.lineTo(252, 512);
  ctx.moveTo(260, 0);
  ctx.lineTo(260, 512);
  ctx.stroke();
  ctx.setLineDash([]);

  // Damp rain-soaked mottling & Northwest red-clay mud spatters
  for (let i = 0; i < 160; i++) {
    const mx = rnd() * 512;
    const my = rnd() * 512;
    const rad = 5 + rnd() * 24;
    const isMud = rnd() > 0.62;
    ctx.fillStyle = isMud
      ? `rgba(74, 46, 30, ${0.12 + rnd() * 0.20})`
      : `rgba(18, 22, 14, ${0.08 + rnd() * 0.14})`;
    ctx.beginPath();
    ctx.ellipse(mx, my, rad, rad * (0.55 + rnd() * 0.6), rnd() * Math.PI, 0, Math.PI * 2);
    ctx.fill();

    // Wet patches lower roughness slightly on roughnessMap while mud raises it
    rCtx.fillStyle = isMud ? 'rgba(246, 246, 246, 0.45)' : 'rgba(195, 195, 195, 0.28)';
    rCtx.beginPath();
    rCtx.arc(mx, my, rad * 0.85, 0, Math.PI * 2);
    rCtx.fill();
  }

  return {
    map: finalizeCanvasTex(c, 2, 2, true, maxAniso),
    roughnessMap: finalizeCanvasTex(rC, 2, 2, false, maxAniso),
  };
}

// Procedural 256x256 Weathered Battlefield Skin (Knuckle creases, dirt, gunpowder soot)
function createWeatheredSkinTexture(maxAniso) {
  const [c, ctx] = makeCanvas(256, 256);
  const rnd = seededRand(195408);
  ctx.fillStyle = '#97694d';
  ctx.fillRect(0, 0, 256, 256);

  // Subtle tonal mottling (warm blood-flow variation + outdoor tan)
  for (let i = 0; i < 190; i++) {
    const x = rnd() * 256;
    const y = rnd() * 256;
    const rad = 3 + rnd() * 14;
    ctx.fillStyle = rnd() > 0.5
      ? `rgba(128, 82, 58, ${0.10 + rnd() * 0.12})`
      : `rgba(176, 128, 96, ${0.07 + rnd() * 0.10})`;
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }

  // Fine horizontal skin & knuckle crease folds
  for (let i = 0; i < 28; i++) {
    const cy = rnd() * 256;
    ctx.strokeStyle = `rgba(62, 38, 24, ${0.14 + rnd() * 0.16})`;
    ctx.lineWidth = 1.0 + rnd() * 1.2;
    ctx.beginPath();
    ctx.moveTo(0, cy);
    ctx.bezierCurveTo(85, cy + (rnd() - 0.5) * 8, 170, cy + (rnd() - 0.5) * 8, 256, cy);
    ctx.stroke();
  }

  // Authentic trench red-clay dust & cordite grime in creases
  for (let i = 0; i < 65; i++) {
    ctx.fillStyle = rnd() > 0.4
      ? `rgba(54, 34, 22, ${0.12 + rnd() * 0.22})`
      : `rgba(34, 30, 26, ${0.10 + rnd() * 0.18})`;
    ctx.beginPath();
    ctx.ellipse(rnd() * 256, rnd() * 256, 3 + rnd() * 11, 2 + rnd() * 6, rnd() * Math.PI, 0, Math.PI * 2);
    ctx.fill();
  }

  return finalizeCanvasTex(c, 1, 1, true, maxAniso);
}

// Procedural 512x512 Matte Charred Wood-Ash + Sparse ~18% Glowing Ember Fissure EmissiveMap
function createCharcoalEmberTextures(maxAniso) {
  const [c, ctx] = makeCanvas(512, 512);
  const [eC, eCtx] = makeCanvas(512, 512);
  const rnd = seededRand(19462200);

  // Diffuse: deep matte soot-black charred ash base
  ctx.fillStyle = '#1a1512';
  ctx.fillRect(0, 0, 512, 512);

  // Emissive: 100% black background so ONLY narrow deep fissures glow (~18% surface!)
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, 512, 512);

  // Glowing ember cracks winding beneath charcoal chunks
  for (let i = 0; i < 34; i++) {
    let x = rnd() * 512;
    let y = rnd() * 512;
    const segs = 4 + Math.floor(rnd() * 5);
    const baseAng = rnd() * Math.PI * 2;

    // Outer cherry-red ember glow inside crevice
    eCtx.strokeStyle = `rgba(205, 42, 6, ${0.55 + rnd() * 0.35})`;
    eCtx.lineWidth = 4.5 + rnd() * 5.0;
    eCtx.lineCap = 'round';
    eCtx.beginPath();
    eCtx.moveTo(x, y);
    const pts = [[x, y]];
    for (let s = 0; s < segs; s++) {
      x += Math.cos(baseAng + (rnd() - 0.5) * 1.4) * (16 + rnd() * 28);
      y += Math.sin(baseAng + (rnd() - 0.5) * 1.4) * (16 + rnd() * 28);
      pts.push([x, y]);
      eCtx.lineTo(x, y);
    }
    eCtx.stroke();

    // Hot orange-amber inner core along deepest fissure line
    eCtx.strokeStyle = `rgba(255, 118, 22, ${0.65 + rnd() * 0.35})`;
    eCtx.lineWidth = 1.6 + rnd() * 2.0;
    eCtx.beginPath();
    eCtx.moveTo(pts[0][0], pts[0][1]);
    for (let s = 1; s < pts.length; s++) eCtx.lineTo(pts[s][0], pts[s][1]);
    eCtx.stroke();
  }

  // Scattered matte dark charcoal lumps & pale grey wood-ash chunks masking ~82% of emissive surface
  for (let i = 0; i < 320; i++) {
    const cx = rnd() * 512;
    const cy = rnd() * 512;
    const rx = 6 + rnd() * 20;
    const ry = 5 + rnd() * 16;
    const ang = rnd() * Math.PI;
    const tone = rnd();
    ctx.fillStyle = tone > 0.78
      ? `rgb(${54 + Math.floor(rnd() * 24)}, ${48 + Math.floor(rnd() * 20)}, ${43 + Math.floor(rnd() * 18)})`
      : `rgb(${20 + Math.floor(rnd() * 18)}, ${16 + Math.floor(rnd() * 14)}, ${13 + Math.floor(rnd() * 12)})`;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, ang, 0, Math.PI * 2);
    ctx.fill();

    // Charcoal lump tops block emissive glow so embers peek strictly from cracks
    if (rnd() > 0.22) {
      eCtx.fillStyle = '#000000';
      eCtx.beginPath();
      eCtx.ellipse(cx, cy, rx * 0.86, ry * 0.86, ang, 0, Math.PI * 2);
      eCtx.fill();
    }
  }

  return {
    map: finalizeCanvasTex(c, 2, 2, true, maxAniso),
    emissiveMap: finalizeCanvasTex(eC, 2, 2, true, maxAniso),
  };
}

// Procedural 512x512 Seamless 1946 Hanoi French-Colonial Ochre-Yellow Lime Plaster Facade
// (ZERO repetitive oval/peanut spall stamps — purely seamless multi-scale plaster, rain grime & hairline cracks!)
function createColonialFacadeTextures(maxAniso) {
  const S = 512;
  const [c, ctx] = makeCanvas(S, S);
  const [b, bCtx] = makeCanvas(S, S);
  const rnd = seededRand(19461219);

  // Seamless periodic multi-scale lime-wash base written directly to ImageData (zero tile seams!)
  const fbm = makePeriodicFbmSampler(19461221);
  const imgC = ctx.createImageData(S, S);
  const imgB = bCtx.createImageData(S, S);
  const dc = imgC.data;
  const db = imgB.data;

  for (let y = 0; y < S; y++) {
    const v = y / S;
    // Gentle damp moss/mineral weathering near lower plinth & cornice drip line
    const baseDamp = smoothstep(0.76, 1.0, v);
    const eaveShade = 1.0 - smoothstep(0.0, 0.14, v);
    for (let x = 0; x < S; x++) {
      const u = x / S;
      const idx = (y * S + x) * 4;

      // Wrap both X & Y seamlessly via periodic fBm (using v periodic via periodic-in-Y trick: blend sin/cos or high freq)
      const nMacro = fbm(u, v, 4, 4, 4, 19);
      const nFine = fbm(u, v * 2.0, 12, 12, 3, 97);
      const trowel = (nMacro - 0.5) * 28.0 + (nFine - 0.5) * 14.0;

      // Authentic weathered Hanoi French-colonial ochre-yellow lime wash (#bfa068)
      let r = 192 + trowel - baseDamp * 52 - eaveShade * 20;
      let g = 160 + trowel * 0.86 - baseDamp * 44 - eaveShade * 18;
      let bl = 104 + trowel * 0.62 - baseDamp * 34 - eaveShade * 14;

      // Subtle damp green-olive moss patina near ground splash line
      const mossMask = baseDamp * smoothstep(0.46, 0.78, nMacro);
      r = r * (1.0 - mossMask * 0.34) + 56 * (mossMask * 0.34);
      g = g * (1.0 - mossMask * 0.24) + 64 * (mossMask * 0.24);
      bl = bl * (1.0 - mossMask * 0.30) + 42 * (mossMask * 0.30);

      dc[idx] = Math.max(0, Math.min(255, r));
      dc[idx + 1] = Math.max(0, Math.min(255, g));
      dc[idx + 2] = Math.max(0, Math.min(255, bl));
      dc[idx + 3] = 255;

      const bv = Math.max(0, Math.min(255, 128 + (nMacro - 0.5) * 48 + (nFine - 0.5) * 32));
      db[idx] = bv;
      db[idx + 1] = bv;
      db[idx + 2] = bv;
      db[idx + 3] = 255;
    }
  }
  ctx.putImageData(imgC, 0, 0);
  bCtx.putImageData(imgB, 0, 0);

  // Helper to wrap soft canvas draws seamlessly across X=0/512
  function drawWrappedRect(targetCtx, sx, sy, sw, sh, fill) {
    targetCtx.fillStyle = fill;
    targetCtx.fillRect(sx, sy, sw, sh);
    if (sx + sw > S) targetCtx.fillRect(sx - S, sy, sw, sh);
    if (sx < 0) targetCtx.fillRect(sx + S, sy, sw, sh);
  }

  // Soft monsoon vertical rain-grime streaks weeping downward from eaves & ledges (delicate alpha 0.04..0.11!)
  for (let i = 0; i < 110; i++) {
    const sx = rnd() * S;
    const sy = rnd() * 210;
    const sw = 3 + rnd() * 14;
    const sh = 95 + rnd() * 260;
    const a0 = 0.04 + rnd() * 0.07;
    const grad = ctx.createLinearGradient(0, sy, 0, sy + sh);
    grad.addColorStop(0.0, `rgba(60, 52, 36, ${a0.toFixed(3)})`);
    grad.addColorStop(0.55, `rgba(68, 60, 42, ${(a0 * 0.58).toFixed(3)})`);
    grad.addColorStop(1.0, 'rgba(60, 52, 36, 0.0)');
    drawWrappedRect(ctx, sx, sy, sw, sh, grad);
  }

  // Subtle horizontal lime-wash aging courses & mineral chalking (breaks vertical stripes naturally)
  for (let i = 0; i < 26; i++) {
    const ry = rnd() * S;
    const rh = 4 + rnd() * 16;
    const isLight = rnd() > 0.52;
    ctx.fillStyle = isLight
      ? `rgba(218, 198, 152, ${(0.03 + rnd() * 0.05).toFixed(3)})`
      : `rgba(98, 82, 56, ${(0.03 + rnd() * 0.05).toFixed(3)})`;
    ctx.fillRect(0, ry, S, rh);
  }

  // Delicate hairline plaster aging cracks (low-contrast & non-focal so wall tiling stays invisible!)
  ctx.strokeStyle = 'rgba(72, 58, 40, 0.16)';
  bCtx.strokeStyle = 'rgba(78, 78, 78, 0.24)';
  for (let i = 0; i < 18; i++) {
    let x = rnd() * S;
    let y = rnd() * S;
    const lw = 0.7 + rnd() * 0.7;
    ctx.lineWidth = lw;
    bCtx.lineWidth = lw;
    ctx.beginPath();
    bCtx.beginPath();
    ctx.moveTo(x, y);
    bCtx.moveTo(x, y);
    for (let s = 0; s < 4; s++) {
      x += (rnd() - 0.5) * 24;
      y += 8 + rnd() * 18;
      ctx.lineTo(x, y);
      bCtx.lineTo(x, y);
    }
    ctx.stroke();
    bCtx.stroke();
  }

  return {
    map: finalizeCanvasTex(c, 1, 1, true, maxAniso),
    bumpMap: finalizeCanvasTex(b, 1, 1, false, maxAniso),
  };
}

// Organic Multi-Tongue Billowing Fire Flame Sprite Texture (Zero flat circles or yellow polygons!)
function createFireFlameSpriteTexture() {
  const [c, ctx] = makeCanvas(256, 256);
  ctx.clearRect(0, 0, 256, 256);

  // Soft outer crimson-amber heat bloom
  const outer = ctx.createRadialGradient(128, 178, 8, 128, 152, 118);
  outer.addColorStop(0.0, 'rgba(255, 146, 36, 0.58)');
  outer.addColorStop(0.45, 'rgba(214, 62, 12, 0.28)');
  outer.addColorStop(1.0, 'rgba(110, 18, 4, 0.0)');
  ctx.fillStyle = outer;
  ctx.fillRect(0, 0, 256, 256);

  // Draw 5 organic layered curling flame tongues tapering upward
  const tongues = [
    { x: 128, baseY: 222, topY: 26, w: 58, colTop: 'rgba(220, 56, 10, 0.0)', colMid: 'rgba(255, 126, 22, 0.72)', colBot: 'rgba(255, 242, 186, 0.96)' },
    { x: 96, baseY: 224, topY: 64, w: 38, colTop: 'rgba(205, 42, 8, 0.0)', colMid: 'rgba(248, 108, 20, 0.62)', colBot: 'rgba(255, 214, 124, 0.84)' },
    { x: 162, baseY: 220, topY: 56, w: 40, colTop: 'rgba(205, 46, 8, 0.0)', colMid: 'rgba(252, 114, 24, 0.64)', colBot: 'rgba(255, 218, 132, 0.85)' },
    { x: 118, baseY: 226, topY: 88, w: 32, colTop: 'rgba(255, 168, 48, 0.0)', colMid: 'rgba(255, 216, 116, 0.78)', colBot: 'rgba(255, 252, 232, 0.98)' },
    { x: 142, baseY: 226, topY: 96, w: 28, colTop: 'rgba(255, 152, 38, 0.0)', colMid: 'rgba(255, 206, 102, 0.72)', colBot: 'rgba(255, 248, 218, 0.94)' },
  ];

  for (const t of tongues) {
    const g = ctx.createLinearGradient(t.x, t.topY, t.x, t.baseY);
    g.addColorStop(0.0, t.colTop);
    g.addColorStop(0.45, t.colMid);
    g.addColorStop(0.82, t.colBot);
    g.addColorStop(1.0, 'rgba(255, 140, 28, 0.0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(t.x, t.topY);
    ctx.bezierCurveTo(t.x + t.w * 0.78, t.topY + (t.baseY - t.topY) * 0.42, t.x + t.w, t.baseY - 26, t.x, t.baseY);
    ctx.bezierCurveTo(t.x - t.w, t.baseY - 26, t.x - t.w * 0.78, t.topY + (t.baseY - t.topY) * 0.42, t.x, t.topY);
    ctx.closePath();
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Procedural 256x256 Battle-Worn Scratched & Oiled Blued Gunmetal Roughness + Bump Maps
function createGunmetalWearTextures(maxAniso) {
  const [rC, rCtx] = makeCanvas(256, 256);
  const [bC, bCtx] = makeCanvas(256, 256);
  const rnd = seededRand(195444);

  // Mid-matte oiled steel baseline (roughness ~0.46..0.72 before scalar multiply)
  rCtx.fillStyle = '#929292';
  rCtx.fillRect(0, 0, 256, 256);
  bCtx.fillStyle = '#808080';
  bCtx.fillRect(0, 0, 256, 256);

  // Subtle horizontal lathe/machining grain along receiver & barrel tubes
  for (let y = 0; y < 256; y += 2) {
    const tone = 124 + Math.floor((rnd() - 0.5) * 34);
    rCtx.fillStyle = `rgba(${tone},${tone},${tone},0.28)`;
    rCtx.fillRect(0, y, 256, 1);
    const bt = 122 + Math.floor((rnd() - 0.5) * 26);
    bCtx.fillStyle = `rgba(${bt},${bt},${bt},0.35)`;
    bCtx.fillRect(0, y, 256, 1);
  }

  // Oiled thumb-smudges & dull gunpowder-soot matte patches
  for (let i = 0; i < 65; i++) {
    const x = rnd() * 256;
    const y = rnd() * 256;
    const rad = 8 + rnd() * 26;
    const isOiled = rnd() > 0.48;
    const v = isOiled ? 74 + Math.floor(rnd() * 34) : 168 + Math.floor(rnd() * 44);
    rCtx.fillStyle = `rgba(${v},${v},${v},${0.16 + rnd() * 0.22})`;
    rCtx.beginPath();
    rCtx.ellipse(x, y, rad, rad * (0.45 + rnd() * 0.65), rnd() * Math.PI, 0, Math.PI * 2);
    rCtx.fill();
  }

  // Fine metallic handling scratches & edge scuff marks
  for (let i = 0; i < 85; i++) {
    const x0 = rnd() * 256;
    const y0 = rnd() * 256;
    const ang = (rnd() - 0.5) * 0.75 + (rnd() > 0.75 ? Math.PI * 0.5 : 0);
    const len = 10 + rnd() * 46;
    const x1 = x0 + Math.cos(ang) * len;
    const y1 = y0 + Math.sin(ang) * len;

    // Scratches reveal slightly shinier raw steel (darker roughness) + indented bump line
    rCtx.strokeStyle = `rgba(54, 54, 54, ${(0.22 + rnd() * 0.36).toFixed(2)})`;
    rCtx.lineWidth = 0.8 + rnd() * 1.1;
    rCtx.beginPath();
    rCtx.moveTo(x0, y0);
    rCtx.lineTo(x1, y1);
    rCtx.stroke();

    bCtx.strokeStyle = `rgba(42, 42, 42, ${(0.26 + rnd() * 0.34).toFixed(2)})`;
    bCtx.lineWidth = 0.8 + rnd() * 1.0;
    bCtx.beginPath();
    bCtx.moveTo(x0, y0);
    bCtx.lineTo(x1, y1);
    bCtx.stroke();
  }

  return {
    roughnessMap: finalizeCanvasTex(rC, 2, 2, false, maxAniso),
    bumpMap: finalizeCanvasTex(bC, 2, 2, false, maxAniso),
  };
}

// Procedural 256x256 Wet Weathered Dark Olive-Brown Dead Scrub Grass & Fern Tuft (Alpha-Tested)
function createGrassTuftTexture(maxAniso) {
  const [c, ctx] = makeCanvas(256, 256);
  const rnd = seededRand(195406);
  ctx.clearRect(0, 0, 256, 256);

  // Muddy root clump silhouette at bottom edge so tufts sit grounded into red clay & cobblestones
  const baseGrad = ctx.createRadialGradient(128, 252, 12, 128, 252, 86);
  baseGrad.addColorStop(0.0, 'rgba(38, 30, 18, 0.96)');
  baseGrad.addColorStop(0.65, 'rgba(46, 39, 22, 0.78)');
  baseGrad.addColorStop(1.0, 'rgba(46, 39, 22, 0.0)');
  ctx.fillStyle = baseGrad;
  ctx.beginPath();
  ctx.ellipse(128, 250, 74, 24, 0, 0, Math.PI * 2);
  ctx.fill();

  // 34 overlapping wet curving grass/scrub blades tapering to drooping natural tips
  for (let i = 0; i < 34; i++) {
    const frac = i / 33;
    const baseX = 48 + frac * 160 + (rnd() - 0.5) * 18;
    const height = 96 + rnd() * 142;
    const lean = (frac - 0.5) * 115 + (rnd() - 0.5) * 48;
    const tipX = Math.max(8, Math.min(248, baseX + lean));
    const tipY = Math.max(10, 254 - height);
    const ctrlX = baseX + lean * 0.42;
    const ctrlY = 254 - height * 0.64;
    const baseW = 5.0 + rnd() * 5.2;

    const shade = 0.72 + rnd() * 0.44;
    const isDryStraw = rnd() > 0.62;
    const r0 = Math.floor((isDryStraw ? 66 : 44) * shade);
    const g0 = Math.floor((isDryStraw ? 56 : 48) * shade);
    const b0 = Math.floor((isDryStraw ? 32 : 24) * shade);
    const r1 = Math.floor((isDryStraw ? 102 : 76) * shade);
    const g1 = Math.floor((isDryStraw ? 88 : 80) * shade);
    const b1 = Math.floor((isDryStraw ? 50 : 42) * shade);

    const grad = ctx.createLinearGradient(baseX, 256, tipX, tipY);
    grad.addColorStop(0.0, `rgba(${Math.floor(r0 * 0.75)}, ${Math.floor(g0 * 0.72)}, ${Math.floor(b0 * 0.68)}, 1.0)`);
    grad.addColorStop(0.55, `rgba(${r0}, ${g0}, ${b0}, 1.0)`);
    grad.addColorStop(1.0, `rgba(${r1}, ${g1}, ${b1}, 0.94)`);

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(baseX - baseW * 0.5, 256);
    ctx.quadraticCurveTo(ctrlX - baseW * 0.25, ctrlY, tipX, tipY);
    ctx.quadraticCurveTo(ctrlX + baseW * 0.28, ctrlY, baseX + baseW * 0.5, 256);
    ctx.closePath();
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  tex.needsUpdate = true;
  return tex;
}

// Procedural 256x256 Soft Dark Wet Mud/Soot/Moss Wall-Baseboard Grime Gradient
function createGrimeDecalTexture(maxAniso) {
  const [c, ctx] = makeCanvas(256, 256);
  const rnd = seededRand(194699);
  ctx.clearRect(0, 0, 256, 256);

  // Capillary rising damp & monsoon splash band anchored cleanly along bottom contact edge (y=256)
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0.00, 'rgba(18, 15, 11, 0.0)');
  g.addColorStop(0.28, 'rgba(24, 19, 14, 0.10)');
  g.addColorStop(0.62, 'rgba(22, 18, 12, 0.42)');
  g.addColorStop(0.86, 'rgba(16, 13, 9, 0.76)');
  g.addColorStop(1.00, 'rgba(10, 8, 6, 0.94)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);

  // Irregular wet mud splashes, damp moss tongues & soot streaks wrapping cleanly in X
  for (let i = 0; i < 85; i++) {
    const sx = rnd() * 256;
    const sy = 110 + rnd() * 146;
    const rx = 8 + rnd() * 28;
    const ry = 10 + rnd() * 44;
    const isMoss = rnd() > 0.70;
    const col = isMoss ? 'rgba(26, 32, 18,' : 'rgba(18, 13, 9,';
    const a = (0.14 + rnd() * 0.28).toFixed(3);
    const rg = ctx.createRadialGradient(sx, sy, 2, sx, sy, Math.max(rx, ry));
    rg.addColorStop(0.0, `${col} ${a})`);
    rg.addColorStop(1.0, `${col} 0.0)`);
    ctx.fillStyle = rg;
    ctx.beginPath();
    ctx.ellipse(sx, sy, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    if (sx + rx > 256) {
      ctx.beginPath();
      ctx.ellipse(sx - 256, sy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
    } else if (sx - rx < 0) {
      ctx.beginPath();
      ctx.ellipse(sx + 256, sy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  tex.needsUpdate = true;
  return tex;
}

// Procedural 128x128 Soft Grounding Contact Shadow Disc for Articulated Soldiers
function createContactShadowTexture() {
  const [c, ctx] = makeCanvas(128, 128);
  ctx.clearRect(0, 0, 128, 128);
  const g = ctx.createRadialGradient(64, 64, 6, 64, 64, 60);
  g.addColorStop(0.00, 'rgba(6, 5, 4, 0.72)');
  g.addColorStop(0.45, 'rgba(8, 7, 6, 0.42)');
  g.addColorStop(0.78, 'rgba(10, 9, 8, 0.14)');
  g.addColorStop(1.00, 'rgba(10, 9, 8, 0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createPhotorealMaterials(renderer) {
  const maxAniso = Math.min(8, renderer?.capabilities?.getMaxAnisotropy?.() || 8);
  const loader = new THREE.TextureLoader();

  // Helper to load ALL 3 PBR channels (_diff, _nor, _rough) from local Poly Haven CC0 1K scans
  function loadPBRSet(baseName, repeatX = 2, repeatY = 2) {
    const configure = (tex, isColor) => {
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.RepeatWrapping;
      tex.repeat.set(repeatX, repeatY);
      tex.anisotropy = maxAniso;
      tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      return tex;
    };
    return {
      map: configure(loader.load(`./assets/pbr/${baseName}_diff.jpg`), true),
      normalMap: configure(loader.load(`./assets/pbr/${baseName}_nor.jpg`), false),
      roughnessMap: configure(loader.load(`./assets/pbr/${baseName}_rough.jpg`), false),
    };
  }

  // Load ALL 7 real Poly Haven CC0 1K PBR sets (21 texture files total!)
  const pbrMud02 = loadPBRSet('brown_mud_02', 2, 2);
  const pbrMud03 = loadPBRSet('brown_mud_03', 2, 2);
  const pbrHessian = loadPBRSet('hessian_230', 2, 2);
  const hessianClothNormal = loader.load('./assets/pbr/hessian_230_nor.jpg');
  hessianClothNormal.wrapS = THREE.RepeatWrapping;
  hessianClothNormal.wrapT = THREE.RepeatWrapping;
  hessianClothNormal.repeat.set(4, 4);
  hessianClothNormal.anisotropy = maxAniso;
  hessianClothNormal.colorSpace = THREE.NoColorSpace;
  const pbrPlanks = loadPBRSet('brown_planks_04', 2, 2);
  const pbrBark = loadPBRSet('bark_brown_02', 2, 2);
  const pbrBrick = loadPBRSet('brick_wall_04', 2, 2);
  const pbrCobble = loadPBRSet('cobblestone_floor_02', 3, 3);

  // Synthesize TWO PMREM IBL environment maps + Atmospheric SkyDome textures (Night Monsoon + May 7 6500K Dawn)
  let pmrem = null;
  if (renderer && typeof THREE.PMREMGenerator === 'function') {
    pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
  }
  const nightSkyEnv = synthesizeEnvironmentMap(pmrem, 'night');
  const dawnSkyEnv = synthesizeEnvironmentMap(pmrem, 'dawn');
  const envNight = nightSkyEnv.envTex;
  const envDawn = dawnSkyEnv.envTex;
  const skyNightTex = nightSkyEnv.skyTex;
  const skyDawnTex = dawnSkyEnv.skyTex;
  if (pmrem) pmrem.dispose();

  const skyDomeNightMat = new THREE.MeshBasicMaterial({
    map: skyNightTex,
    side: THREE.BackSide,
    fog: false,
    depthWrite: false,
  });

  // HDR-boosted May 7 Dawn SkyDome (> 1.0 linear, toneMapped: false) so HalfFloat Optical Halation
  // bleeds true creamy dawn glare physically across Act 4 Ham Ngam dark brick doorway jambs!
  const skyDomeDawnMat = new THREE.MeshBasicMaterial({
    map: skyDawnTex,
    color: new THREE.Color().setRGB(1.42, 1.48, 1.54),
    side: THREE.BackSide,
    fog: false,
    depthWrite: false,
    toneMapped: false,
  });

  // --------------------------------------------------------------------------
  // CALIBRATED 60 FPS WET TERRAIN & HERO WEAPON/ARMOR PBR MATERIALS
  // (World terrain uses fast MeshStandardMaterial — zero metallic foil glare or neon egg-blobs!)
  // --------------------------------------------------------------------------

  // 1. Wet Red-Clay Trench Floor (brown_mud_02 calibrated matte-damp earth, zero clearcoat foil!)
  const mudFloorMat = new THREE.MeshStandardMaterial({
    map: pbrMud02.map,
    normalMap: pbrMud02.normalMap,
    normalScale: new THREE.Vector2(0.55, 0.55),
    roughnessMap: pbrMud02.roughnessMap,
    color: new THREE.Color(0x885c47),
    roughness: 0.78,
    metalness: 0.0,
    envMapIntensity: 0.42,
  });

  // 2. Rain-Damp Hanoi 1946 Cobblestone Roadway (cobblestone_floor_02 fast MeshStandardMaterial!)
  const cobbleFloorMat = new THREE.MeshStandardMaterial({
    map: pbrCobble.map,
    normalMap: pbrCobble.normalMap,
    normalScale: new THREE.Vector2(0.56, 0.56),
    roughnessMap: pbrCobble.roughnessMap,
    color: new THREE.Color(0x9ca6b0),
    roughness: 0.70,
    metalness: 0.02,
    envMapIntensity: 0.48,
  });

  // 3. Battle-Worn Oiled Walnut Rifle Stock (deep dark walnut holds Reissad Bodycam silhouette contrast!)
  const gunWalnut = new THREE.MeshPhysicalMaterial({
    map: pbrPlanks.map,
    normalMap: pbrPlanks.normalMap,
    normalScale: new THREE.Vector2(0.42, 0.42),
    roughnessMap: pbrPlanks.roughnessMap,
    color: new THREE.Color(0x6b3b22),
    roughness: 0.68,
    metalness: 0.03,
    clearcoat: 0.08,
    clearcoatRoughness: 0.42,
    envMapIntensity: 0.25,
  });

  // 4. Battle-Worn Scratched & Oiled Blued Gunmetal Steel, Brass & Hammered Copper (1P Weapons & M8 Cannon)
  const gunmetalWear = createGunmetalWearTextures(maxAniso);
  const gunSteel = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x262c32),
    roughness: 0.48,
    roughnessMap: gunmetalWear.roughnessMap,
    bumpMap: gunmetalWear.bumpMap,
    bumpScale: 0.009,
    metalness: 0.84,
    clearcoat: 0.04,
    clearcoatRoughness: 0.44,
    envMapIntensity: 0.46,
  });

  const gunBrass = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xb88f3e),
    roughness: 0.34,
    metalness: 0.86,
    clearcoat: 0.12,
    clearcoatRoughness: 0.28,
    envMapIntensity: 0.70,
  });

  const gunCopper = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xae5b31),
    roughness: 0.36,
    metalness: 0.84,
    clearcoat: 0.14,
    clearcoatRoughness: 0.28,
    envMapIntensity: 0.68,
  });

  // 5. Rain-Wet French M1 Steel Helmet (Zero-HUD Historical IFF Contrast!)
  const frenchHelmetWet = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x4b5646),
    roughness: 0.28,
    metalness: 0.32,
    clearcoat: 0.52,
    clearcoatRoughness: 0.18,
    envMapIntensity: 1.08,
  });

  // 6. Rain-Wet French M8 Greyhound Light Armor Steel
  const armorSteelMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x4d5646),
    normalMap: pbrMud02.normalMap,
    normalScale: new THREE.Vector2(0.14, 0.14),
    roughness: 0.40,
    metalness: 0.62,
    clearcoat: 0.38,
    clearcoatRoughness: 0.22,
    envMapIntensity: 1.02,
  });

  // 7. Shallow Rain-Rippled Puddle Overlay (fast MeshStandardMaterial — eliminates white mirror egg-blobs!)
  const puddleMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x1f252a),
    normalMap: pbrMud02.normalMap,
    normalScale: new THREE.Vector2(0.14, 0.14),
    roughness: 0.18,
    metalness: 0.04,
    transparent: true,
    opacity: 0.48,
    envMapIntensity: 0.62,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
  });

  // --------------------------------------------------------------------------
  // MATTE PBR SURFACES (MeshStandardMaterial with Real Poly Haven 1K Scans!)
  // --------------------------------------------------------------------------

  // 8. Vertical Dug Northwest Red-Laterite Clay Trench Wall (matte damp laterite #7d533f — tactile mud under moonlight!)
  const clayWallMat = new THREE.MeshStandardMaterial({
    map: pbrMud03.map,
    normalMap: pbrMud03.normalMap,
    normalScale: new THREE.Vector2(0.46, 0.46),
    color: new THREE.Color('#8d604a'),
    roughness: 0.93,
    metalness: 0.0,
    envMapIntensity: 0.30,
  });

  // 9. Tactile Weathered Burlap Sandbag (warm earthy khaki-clay burlap — eliminates dark charcoal blocks in Act 4 dawn!)
  const sandbagMat = new THREE.MeshStandardMaterial({
    map: pbrHessian.map,
    normalMap: pbrHessian.normalMap,
    normalScale: new THREE.Vector2(0.95, 0.95),
    roughnessMap: pbrHessian.roughnessMap,
    color: new THREE.Color(0xb69c7c),
    roughness: 0.95,
    metalness: 0.0,
    envMapIntensity: 0.26,
  });

  // 9b. Battlefield Clutter PBR Materials: Wet Scrub Grass Tufts, Chipped Brick Rubble, Baseboard Grime & Soldier Grounding Shadow
  const grassTuftMat = new THREE.MeshStandardMaterial({
    map: createGrassTuftTexture(maxAniso),
    alphaTest: 0.35,
    side: THREE.DoubleSide,
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.20,
  });

  const rubbleBrickMat = new THREE.MeshStandardMaterial({
    map: pbrBrick.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.66, 0.66),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0x8b6554),
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.22,
  });

  const grimeDecalMat = new THREE.MeshStandardMaterial({
    map: createGrimeDecalTexture(maxAniso),
    transparent: true,
    opacity: 0.80,
    roughness: 0.95,
    metalness: 0.0,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -3,
  });

  const contactShadowMat = new THREE.MeshBasicMaterial({
    map: createContactShadowTexture(),
    transparent: true,
    opacity: 0.84,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -3,
  });

  // 10. Weathered Indochina Brick Masonry, Dark Damp Bunker Brick & 1946 Colonial Ochre Plaster-Brick
  const brickMasonryMat = new THREE.MeshStandardMaterial({
    map: pbrBrick.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.46, 0.46),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0x947e6b),
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.22,
  });

  // Dark damp underground bunker brick for Act 4 Ham Ngam interior (preserves Bodycam dark-doorway -> bright-dawn contrast!)
  const bunkerBrickMat = new THREE.MeshStandardMaterial({
    map: pbrBrick.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.54, 0.54),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0x38302a),
    roughness: 0.96,
    metalness: 0.0,
    envMapIntensity: 0.05,
  });

  const colonialPlasterBrickMat = new THREE.MeshStandardMaterial({
    map: pbrBrick.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.44, 0.44),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0xcab286),
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.24,
  });

  const colFacadeTex = createColonialFacadeTextures(maxAniso);
  const colonialFacadeMat = new THREE.MeshStandardMaterial({
    map: colFacadeTex.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.16, 0.16),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0xf4ede0),
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.24,
  });

  const charcoalEmberTex = createCharcoalEmberTextures(maxAniso);
  const emberCoalMat = new THREE.MeshStandardMaterial({
    map: charcoalEmberTex.map,
    emissiveMap: charcoalEmberTex.emissiveMap,
    normalMap: pbrBark.normalMap,
    normalScale: new THREE.Vector2(0.58, 0.58),
    color: new THREE.Color(0xffffff),
    emissive: new THREE.Color(0xff5814),
    emissiveIntensity: 1.5,
    roughness: 0.96,
    metalness: 0.0,
    envMapIntensity: 0.18,
  });

  // 11. Damp Structural Timber, Furniture Barricades & Colonial Green Louvered Shutters (brown_planks_04)
  const woodTimberMat = new THREE.MeshStandardMaterial({
    map: pbrPlanks.map,
    normalMap: pbrPlanks.normalMap,
    normalScale: new THREE.Vector2(0.58, 0.58),
    roughnessMap: pbrPlanks.roughnessMap,
    color: new THREE.Color(0xa68d76),
    roughness: 0.86,
    metalness: 0.0,
    envMapIntensity: 0.36,
  });

  const barricadeWoodMat = new THREE.MeshStandardMaterial({
    map: pbrPlanks.map,
    normalMap: pbrPlanks.normalMap,
    normalScale: new THREE.Vector2(0.58, 0.58),
    roughnessMap: pbrPlanks.roughnessMap,
    color: new THREE.Color(0xa88462),
    roughness: 0.85,
    metalness: 0.0,
    envMapIntensity: 0.38,
  });

  const shutterGreenMat = new THREE.MeshStandardMaterial({
    map: pbrPlanks.map,
    normalMap: pbrPlanks.normalMap,
    normalScale: new THREE.Vector2(0.48, 0.48),
    roughnessMap: pbrPlanks.roughnessMap,
    color: new THREE.Color(0x55755c),
    roughness: 0.84,
    metalness: 0.0,
    envMapIntensity: 0.38,
  });

  // 12. Rugged Trench Shoring Logs & Banyan Bark (bark_brown_02)
  const woodThickMat = new THREE.MeshStandardMaterial({
    map: pbrBark.map,
    normalMap: pbrBark.normalMap,
    normalScale: new THREE.Vector2(0.68, 0.68),
    roughnessMap: pbrBark.roughnessMap,
    color: new THREE.Color(0x9a8878),
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: 0.32,
  });

  const charredBarkMat = new THREE.MeshStandardMaterial({
    map: pbrBark.map,
    normalMap: pbrBark.normalMap,
    normalScale: new THREE.Vector2(0.68, 0.68),
    roughnessMap: pbrBark.roughnessMap,
    color: new THREE.Color(0x463930),
    roughness: 0.96,
    metalness: 0.0,
    envMapIntensity: 0.24,
  });

  // 13. Colonial Sidewalk Stone, Shophouse Floor Tile, Bunker Concrete & Corrugated Iron
  const colonialStoneMat = new THREE.MeshStandardMaterial({
    map: pbrCobble.map,
    normalMap: pbrCobble.normalMap,
    normalScale: new THREE.Vector2(0.48, 0.48),
    roughnessMap: pbrCobble.roughnessMap,
    color: new THREE.Color(0xb8b1a6),
    roughness: 0.82,
    metalness: 0.0,
    envMapIntensity: 0.42,
  });

  const colonialTileMat = new THREE.MeshStandardMaterial({
    map: createColonialTileTexture(maxAniso),
    roughnessMap: pbrCobble.roughnessMap,
    roughness: 0.74,
    metalness: 0.02,
    envMapIntensity: 0.45,
  });

  const bunkerConcreteMat = new THREE.MeshStandardMaterial({
    map: pbrBrick.map,
    normalMap: pbrBrick.normalMap,
    normalScale: new THREE.Vector2(0.52, 0.52),
    roughnessMap: pbrBrick.roughnessMap,
    color: new THREE.Color(0x82837e),
    roughness: 0.90,
    metalness: 0.0,
    envMapIntensity: 0.30,
  });

  const corrTex = createCorrugatedIronTextures(maxAniso);
  const corrugatedIronMat = new THREE.MeshStandardMaterial({
    map: corrTex.map,
    bumpMap: corrTex.bumpMap,
    bumpScale: 0.07,
    color: new THREE.Color(0x788086),
    roughness: 0.54,
    metalness: 0.65,
    envMapIntensity: 0.82,
  });

  // 14. Historical Uniform & Soldier Character Materials (Woven Mud-Splattered Olive Cloth + 1946 Ao Tran Thu + Matte Boots!)
  const vietClothTex = createUniformClothTextures(maxAniso, '#4f583a', 195401);
  const vietMinhCloth = new THREE.MeshStandardMaterial({
    map: vietClothTex.map,
    normalMap: hessianClothNormal,
    normalScale: new THREE.Vector2(0.46, 0.46),
    roughnessMap: vietClothTex.roughnessMap,
    color: new THREE.Color(0xa29884),
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.16,
  });

  const vietCuffTex = createUniformClothTextures(maxAniso, '#444d32', 195402);
  const vietMinhCuffMat = new THREE.MeshStandardMaterial({
    map: vietCuffTex.map,
    normalMap: hessianClothNormal,
    normalScale: new THREE.Vector2(0.46, 0.46),
    roughnessMap: vietCuffTex.roughnessMap,
    color: new THREE.Color(0x988e7b),
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.14,
  });

  // Authentic 1946 Hanoi Tu Ve Thanh dark indigo-brown quilted cotton (Ao Tran Thu) for 1946 1P weapons
  const tuVeClothTex = createUniformClothTextures(maxAniso, '#41352d', 194601);
  const tuVeCloth1946 = new THREE.MeshStandardMaterial({
    map: tuVeClothTex.map,
    normalMap: hessianClothNormal,
    normalScale: new THREE.Vector2(0.48, 0.48),
    roughnessMap: tuVeClothTex.roughnessMap,
    color: new THREE.Color(0x9e9183),
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.15,
  });

  const tuVeCuffTex = createUniformClothTextures(maxAniso, '#362c25', 194602);
  const tuVeCuff1946 = new THREE.MeshStandardMaterial({
    map: tuVeCuffTex.map,
    normalMap: hessianClothNormal,
    normalScale: new THREE.Vector2(0.48, 0.48),
    roughnessMap: tuVeCuffTex.roughnessMap,
    color: new THREE.Color(0x92867a),
    roughness: 0.94,
    metalness: 0.0,
    envMapIntensity: 0.14,
  });

  const vietMinhPith = new THREE.MeshStandardMaterial({
    map: pbrHessian.map,
    normalMap: pbrHessian.normalMap,
    normalScale: new THREE.Vector2(0.36, 0.36),
    roughnessMap: pbrHessian.roughnessMap,
    color: new THREE.Color(0x4c5438),
    roughness: 0.95,
    metalness: 0.0,
    envMapIntensity: 0.20,
  });

  const whiteNightBand = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0xbdb49f),
    emissive: new THREE.Color(0x060605),
    roughness: 0.95,
    metalness: 0.0,
    envMapIntensity: 0.18,
  });

  const frenchClothTex = createUniformClothTextures(maxAniso, '#8c7c60', 195403);
  const frenchUniform = new THREE.MeshStandardMaterial({
    map: frenchClothTex.map,
    normalMap: hessianClothNormal,
    normalScale: new THREE.Vector2(0.35, 0.35),
    roughnessMap: frenchClothTex.roughnessMap,
    color: new THREE.Color(0xeae4d8),
    roughness: 0.88,
    metalness: 0.0,
    envMapIntensity: 0.30,
  });

  const skinMat = new THREE.MeshStandardMaterial({
    map: createWeatheredSkinTexture(maxAniso),
    color: new THREE.Color(0xd6c0aa),
    roughness: 0.82,
    metalness: 0.0,
    envMapIntensity: 0.22,
  });

  const bootLeatherMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x2a2018),
    roughness: 0.82,
    metalness: 0.03,
    envMapIntensity: 0.24,
  });

  const breachCueMat = new THREE.MeshStandardMaterial({
    map: createBreachCueTexture(maxAniso),
    transparent: true,
    roughness: 0.92,
    metalness: 0.0,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -3,
  });

  const lanternGlassMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0xffc978),
    emissive: new THREE.Color(0xff9b38),
    emissiveIntensity: 3.2,
    roughness: 0.22,
    metalness: 0.0,
  });

  // --------------------------------------------------------------------------
  // PROCEDURAL CANVAS FX, FLAG, LENS MASK & BULLET DECAL TEXTURES
  // --------------------------------------------------------------------------

  // A. 1954 Weathered Crimson & Gold Star Victory Flag
  const [flC, flCtx] = makeCanvas(512, 320);
  const rndFlag = seededRand(19540507);
  flCtx.fillStyle = '#a61c1c';
  flCtx.fillRect(0, 0, 512, 320);

  // Subtle woven fabric horizontal/vertical grain
  for (let y = 0; y < 320; y += 3) {
    flCtx.fillStyle = y % 6 === 0 ? 'rgba(255,220,200,0.04)' : 'rgba(25,6,6,0.06)';
    flCtx.fillRect(0, y, 512, 2);
  }
  // Golden 5-point star centered
  flCtx.fillStyle = '#ebbf38';
  flCtx.beginPath();
  const cx = 256, cy = 156, outerR = 78, innerR = 31;
  for (let i = 0; i < 10; i++) {
    const r = i % 2 === 0 ? outerR : innerR;
    const a = (i * Math.PI) / 5 - Math.PI / 2;
    const px = cx + Math.cos(a) * r;
    const py = cy + Math.sin(a) * r;
    if (i === 0) flCtx.moveTo(px, py);
    else flCtx.lineTo(px, py);
  }
  flCtx.closePath();
  flCtx.fill();

  // Authentic gunpowder soot & red-clay mud weathering along lower hem
  const hemGrad = flCtx.createLinearGradient(0, 215, 0, 320);
  hemGrad.addColorStop(0.0, 'rgba(54, 26, 15, 0.0)');
  hemGrad.addColorStop(1.0, 'rgba(48, 22, 12, 0.55)');
  flCtx.fillStyle = hemGrad;
  flCtx.fillRect(0, 215, 512, 105);
  for (let i = 0; i < 45; i++) {
    flCtx.fillStyle = `rgba(38, 18, 12, ${0.12 + rndFlag() * 0.22})`;
    flCtx.beginPath();
    flCtx.arc(rndFlag() * 512, 210 + rndFlag() * 110, 4 + rndFlag() * 18, 0, Math.PI * 2);
    flCtx.fill();
  }
  const flagMat = new THREE.MeshStandardMaterial({
    map: finalizeCanvasTex(flC, 1, 1, true, maxAniso),
    roughness: 0.86,
    metalness: 0.02,
    side: THREE.DoubleSide,
  });

  // B. Optical Lens Edge Mask (R = Northwest red-clay mud flecks, G = rain droplets & streaks)
  // Center (r < 0.44) kept 100% clean so iron-sight aiming stays razor sharp!
  const [lmC, lmCtx] = makeCanvas(512, 512);
  const rndLm = seededRand(195499);
  lmCtx.fillStyle = '#000000';
  lmCtx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 210; i++) {
    const ang = rndLm() * Math.PI * 2;
    const dist = 0.50 + rndLm() * 0.48;
    const x = 256 + Math.cos(ang) * dist * 256;
    const y = 256 + Math.sin(ang) * dist * 256;
    const rad = 2.5 + rndLm() * 13.5;
    const isMud = rndLm() > 0.62;
    const g = lmCtx.createRadialGradient(x, y, 0.5, x, y, rad);
    if (isMud) {
      g.addColorStop(0.0, 'rgba(240, 35, 0, 0.92)');
      g.addColorStop(0.65, 'rgba(180, 20, 0, 0.48)');
      g.addColorStop(1.0, 'rgba(0, 0, 0, 0)');
    } else {
      g.addColorStop(0.0, 'rgba(0, 235, 0, 0.85)');
      g.addColorStop(0.60, 'rgba(0, 140, 0, 0.35)');
      g.addColorStop(1.0, 'rgba(0, 0, 0, 0)');
    }
    lmCtx.fillStyle = g;
    lmCtx.beginPath();
    lmCtx.arc(x, y, rad, 0, Math.PI * 2);
    lmCtx.fill();
  }
  const lensMaskTex = new THREE.CanvasTexture(lmC);
  lensMaskTex.wrapS = THREE.ClampToEdgeWrapping;
  lensMaskTex.wrapT = THREE.ClampToEdgeWrapping;
  lensMaskTex.colorSpace = THREE.NoColorSpace;
  lensMaskTex.needsUpdate = true;

  // C. Parachute Flare Volumetric Halo Texture (2600K warm sodium-amber)
  const [fhC, fhCtx] = makeCanvas(256, 256);
  const fhGrad = fhCtx.createRadialGradient(128, 128, 3, 128, 128, 126);
  fhGrad.addColorStop(0.00, 'rgba(255, 252, 230, 1.0)');
  fhGrad.addColorStop(0.18, 'rgba(255, 220, 142, 0.82)');
  fhGrad.addColorStop(0.48, 'rgba(255, 168, 76, 0.28)');
  fhGrad.addColorStop(0.78, 'rgba(230, 118, 38, 0.08)');
  fhGrad.addColorStop(1.00, 'rgba(200, 90, 20, 0.0)');
  fhCtx.fillStyle = fhGrad;
  fhCtx.fillRect(0, 0, 256, 256);
  const flareGlowTex = new THREE.CanvasTexture(fhC);
  flareGlowTex.colorSpace = THREE.SRGBColorSpace;
  flareGlowTex.needsUpdate = true;

  // D. Burning Barricade Ember / Firelight Glow & Organic Fire Flame Sprite Textures (2200K)
  const [emC, emCtx] = makeCanvas(256, 256);
  const emGrad = emCtx.createRadialGradient(128, 128, 2, 128, 128, 124);
  emGrad.addColorStop(0.00, 'rgba(255, 245, 196, 1.0)');
  emGrad.addColorStop(0.22, 'rgba(255, 152, 46, 0.85)');
  emGrad.addColorStop(0.55, 'rgba(218, 66, 16, 0.34)');
  emGrad.addColorStop(1.00, 'rgba(120, 20, 4, 0.0)');
  emCtx.fillStyle = emGrad;
  emCtx.fillRect(0, 0, 256, 256);
  const emberGlowTex = new THREE.CanvasTexture(emC);
  emberGlowTex.colorSpace = THREE.SRGBColorSpace;
  emberGlowTex.needsUpdate = true;

  const fireSpriteTex = createFireFlameSpriteTexture();

  // E. Billowing Cordite / Artillery Smoke Texture
  const [smC, smCtx] = makeCanvas(256, 256);
  const rndSm = seededRand(195405);
  smCtx.clearRect(0, 0, 256, 256);
  for (let i = 0; i < 24; i++) {
    const a = rndSm() * Math.PI * 2;
    const d = rndSm() * 44;
    const sx = 128 + Math.cos(a) * d;
    const sy = 128 + Math.sin(a) * d;
    const sr = 36 + rndSm() * 48;
    const sg = smCtx.createRadialGradient(sx, sy, 4, sx, sy, sr);
    sg.addColorStop(0.0, 'rgba(220, 214, 204, 0.24)');
    sg.addColorStop(0.55, 'rgba(175, 170, 162, 0.10)');
    sg.addColorStop(1.0, 'rgba(130, 125, 120, 0.0)');
    smCtx.fillStyle = sg;
    smCtx.beginPath();
    smCtx.arc(sx, sy, sr, 0, Math.PI * 2);
    smCtx.fill();
  }
  const smokeTex = new THREE.CanvasTexture(smC);
  smokeTex.colorSpace = THREE.SRGBColorSpace;
  smokeTex.needsUpdate = true;

  // F. Pooled Bullet Impact Scorch & Chipped Crater Decal Material
  const [dbC, dbCtx] = makeCanvas(128, 128);
  const rndDb = seededRand(194654);
  dbCtx.clearRect(0, 0, 128, 128);
  // Outer dust/spall ring
  const spall = dbCtx.createRadialGradient(64, 64, 8, 64, 64, 58);
  spall.addColorStop(0.0, 'rgba(10, 8, 6, 0.96)');
  spall.addColorStop(0.28, 'rgba(34, 26, 20, 0.85)');
  spall.addColorStop(0.55, 'rgba(128, 114, 96, 0.36)');
  spall.addColorStop(1.0, 'rgba(90, 82, 70, 0.0)');
  dbCtx.fillStyle = spall;
  dbCtx.beginPath();
  dbCtx.arc(64, 64, 58, 0, Math.PI * 2);
  dbCtx.fill();
  // Radiating chip fractures
  dbCtx.strokeStyle = 'rgba(18, 14, 10, 0.72)';
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2 + rndDb() * 0.4;
    const len = 24 + rndDb() * 26;
    dbCtx.lineWidth = 1.4 + rndDb() * 1.6;
    dbCtx.beginPath();
    dbCtx.moveTo(64, 64);
    dbCtx.lineTo(64 + Math.cos(a) * len, 64 + Math.sin(a) * len);
    dbCtx.stroke();
  }
  const decalTex = new THREE.CanvasTexture(dbC);
  decalTex.colorSpace = THREE.SRGBColorSpace;
  decalTex.needsUpdate = true;

  const decalBulletMat = new THREE.MeshBasicMaterial({
    map: decalTex,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -4,
  });

  return {
    byTag: {
      Clay_Mud: clayWallMat,
      WetMudSandbag: clayWallMat,
      Sandbag_Wet: sandbagMat,
      Wood_Timber: woodTimberMat,
      Wood_Thick: woodThickMat,
      Wood_Medium: barricadeWoodMat,
      Wood_Thin: shutterGreenMat,
      Wood: woodTimberMat,
      Brick_Masonry: brickMasonryMat,
      ColonialBrick: colonialPlasterBrickMat,
      Colonial_Plaster_Brick_1946: colonialPlasterBrickMat,
      Barricade_Timber_Furniture: barricadeWoodMat,
      Cobble_Wet: cobbleFloorMat,
      Colonial_Stone: colonialStoneMat,
      Colonial_Tile: colonialTileMat,
      BunkerConcrete: bunkerConcreteMat,
      CorrugatedIron: corrugatedIronMat,
      Light_Tank_Armor_M24: armorSteelMat,
      Armor_Steel: armorSteelMat,
    },
    mudFloorMat,
    clayWallMat,
    cobbleFloorMat,
    sandbagMat,
    grassTuftMat,
    rubbleBrickMat,
    grimeDecalMat,
    contactShadowMat,
    bunkerBrickMat,
    colonialFacadeMat,
    emberCoalMat,
    shutterGreenMat,
    breachCueMat,
    puddleMat,
    lanternGlassMat,
    charredBarkMat,
    gunWalnut,
    gunWood: gunWalnut,
    gunSteel,
    gunBrass,
    gunCopper,
    vietMinhCloth,
    vietMinhCuffMat,
    tuVeCloth1946,
    tuVeCuff1946,
    vietMinhPith,
    whiteNightBand,
    frenchUniform,
    frenchHelmetWet,
    skinMat,
    bootLeatherMat,
    flagMat,
    lensMaskTex,
    flareGlowTex,
    emberGlowTex,
    fireSpriteTex,
    smokeTex,
    decalBulletMat,
    envNight,
    envDawn,
    skyNightTex,
    skyDawnTex,
    skyDomeNightMat,
    skyDomeDawnMat,
  };
}

// Backwards-compatible alias
export const createHillA1Materials = createPhotorealMaterials;
