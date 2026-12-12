import * as THREE from './vendor/three.module.min.js';

// ============================================================================
// PROJECT 54 — 1954 COMBAT-CORRESPONDENT RAW BODYCAM OPTICS GLSL PIPELINE v3
// Multi-Pass Optical Bloom/Halation + Linear-Depth 10-Tap Concavity SSAO +
// Foreground 16mm Bokeh DOF + Height Ground Mist + Brown-Conrady Barrel + ACES
// ============================================================================

function createFallbackTexture(r, g, b, a) {
  const tex = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

const FALLBACK_DEPTH_TEX = createFallbackTexture(255, 255, 255, 255);
const FALLBACK_BLOOM_TEX = createFallbackTexture(0, 0, 0, 255);

const FULLSCREEN_QUAD_VS = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

// ----------------------------------------------------------------------------
// 1. HALF-RESOLUTION OPTICAL HALATION / BLOOM EXTRACT PASS (0.5x RT)
// Soft-knee highlight extraction (luma > 0.68) with 4-tap anti-firefly box filter
// ----------------------------------------------------------------------------
export function createBloomExtractMaterial(sceneTexture) {
  const w = Math.max(1, window.innerWidth || 1280);
  const h = Math.max(1, window.innerHeight || 720);
  return new THREE.ShaderMaterial({
    uniforms: {
      tScene: { value: sceneTexture },
      uThreshold: { value: 0.68 },
      uKnee: { value: 0.30 },
      uExposureGain: { value: 1.0 },
      uTexelSize: { value: new THREE.Vector2(1.0 / w, 1.0 / h) },
    },
    vertexShader: FULLSCREEN_QUAD_VS,
    fragmentShader: /* glsl */ `
      precision highp float;
      varying vec2 vUv;

      uniform sampler2D tScene;
      uniform float uThreshold;
      uniform float uKnee;
      uniform float uExposureGain;
      uniform vec2 uTexelSize;

      vec3 sampleSafe(vec2 uv) {
        return max(texture2D(tScene, clamp(uv, vec2(0.0005), vec2(0.9995))).rgb, vec3(0.0));
      }

      void main() {
        // 4-tap anti-firefly box downsample from full-res scene buffer to 0.5x bloom buffer
        vec2 halfPx = uTexelSize * 0.5;
        vec3 c0 = sampleSafe(vUv + vec2(-halfPx.x, -halfPx.y));
        vec3 c1 = sampleSafe(vUv + vec2( halfPx.x, -halfPx.y));
        vec3 c2 = sampleSafe(vUv + vec2(-halfPx.x,  halfPx.y));
        vec3 c3 = sampleSafe(vUv + vec2( halfPx.x,  halfPx.y));

        // Karis-weighted average suppresses harsh 1-pixel specular fireflies while keeping doorways & flares rich
        float w0 = 1.0 / (1.0 + max(c0.r, max(c0.g, c0.b)));
        float w1 = 1.0 / (1.0 + max(c1.r, max(c1.g, c1.b)));
        float w2 = 1.0 / (1.0 + max(c2.r, max(c2.g, c2.b)));
        float w3 = 1.0 / (1.0 + max(c3.r, max(c3.g, c3.b)));
        vec3 col = (c0 * w0 + c1 * w1 + c2 * w2 + c3 * w3) / max(w0 + w1 + w2 + w3, 1e-4);
        col *= max(uExposureGain, 0.25);

        float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
        float knee = max(uKnee, 0.01);
        float soft = clamp(luma - uThreshold + knee, 0.0, 2.0 * knee);
        soft = (soft * soft) / (4.0 * knee);
        float contrib = max(soft, luma - uThreshold) / max(luma, 1e-4);

        // Subtle warm optical lens-coating halation bias (blends dawn doorways, flares & fire naturally)
        vec3 bloom = min(col * max(contrib, 0.0), vec3(4.5)) * vec3(1.03, 1.00, 0.97);
        gl_FragColor = vec4(bloom, 1.0);
      }
    `,
    depthTest: false,
    depthWrite: false,
  });
}

// ----------------------------------------------------------------------------
// 2. SEPARABLE 9-TAP GAUSSIAN OPTICAL HALATION BLUR PASS (0.5x RT)
// Set uDirection = (1, 0) for Horizontal pass, then (0, 1) for Vertical pass
// ----------------------------------------------------------------------------
export function createBloomBlurMaterial(inputTexture, direction = null) {
  const halfW = Math.max(1, Math.floor((window.innerWidth || 1280) * 0.5));
  const halfH = Math.max(1, Math.floor((window.innerHeight || 720) * 0.5));
  const dirVec = direction
    ? (direction.isVector2 ? direction.clone() : new THREE.Vector2(direction[0] ?? 1.0, direction[1] ?? 0.0))
    : new THREE.Vector2(1.0, 0.0);

  return new THREE.ShaderMaterial({
    uniforms: {
      tInput: { value: inputTexture || FALLBACK_BLOOM_TEX },
      uTexelSize: { value: new THREE.Vector2(1.0 / halfW, 1.0 / halfH) },
      uDirection: { value: dirVec },
      uSpread: { value: 1.65 },
    },
    vertexShader: FULLSCREEN_QUAD_VS,
    fragmentShader: /* glsl */ `
      precision highp float;
      varying vec2 vUv;

      uniform sampler2D tInput;
      uniform vec2 uTexelSize;
      uniform vec2 uDirection;
      uniform float uSpread;

      vec3 tap(vec2 uv) {
        return texture2D(tInput, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
      }

      void main() {
        vec2 stepUv = uDirection * uTexelSize * max(uSpread, 0.5);

        // Exact normalized 9-tap Gaussian kernel (sigma = 2.3) for silky 24-34px doorway light-wrap
        vec3 sum = tap(vUv) * 0.182315;
        sum += (tap(vUv + stepUv * 1.0) + tap(vUv - stepUv * 1.0)) * 0.165871;
        sum += (tap(vUv + stepUv * 2.0) + tap(vUv - stepUv * 2.0)) * 0.124923;
        sum += (tap(vUv + stepUv * 3.0) + tap(vUv - stepUv * 3.0)) * 0.077867;
        sum += (tap(vUv + stepUv * 4.0) + tap(vUv - stepUv * 4.0)) * 0.040182;

        gl_FragColor = vec4(max(sum, vec3(0.0)), 1.0);
      }
    `,
    depthTest: false,
    depthWrite: false,
  });
}

// ----------------------------------------------------------------------------
// 3. MASTER BODYCAM COMPOSITE PASS (100% Backward-Compatible + Depth/Bloom FX)
// ----------------------------------------------------------------------------
export function createBodycamPostMaterial(
  sceneTexture,
  lensMaskTexture,
  depthTexture = null,
  bloomTexture = null
) {
  const w = Math.max(1, window.innerWidth || 1280);
  const h = Math.max(1, window.innerHeight || 720);

  return new THREE.ShaderMaterial({
    uniforms: {
      // --- Locked 16 Base Uniforms (100% Backward-Compatible) ---
      tScene: { value: sceneTexture },
      tLensMask: { value: lensMaskTexture },
      uAspect: { value: w / h },
      uTime: { value: 0.0 },
      uDistortionStrength: { value: 0.68 },
      uChromaticScale: { value: 1.0 },
      uGrainIntensity: { value: 0.022 },
      uVignetteStrength: { value: 0.46 },
      uVelocityVignette: { value: 0.0 },
      uImpactPulse: { value: 0.0 },
      uMudRainAmount: { value: 0.36 },
      uMudSplashBoost: { value: 0.0 },
      uExposureGain: { value: 1.0 },
      uFlashWhiteout: { value: 0.0 },
      uWoundDesat: { value: 0.0 },
      uSuppressionBlur: { value: 0.0 },

      // --- New Depth, SSAO, Foreground Bokeh DOF, Optical Halation & Mist Uniforms ---
      tDepth: { value: depthTexture || FALLBACK_DEPTH_TEX },
      tBloom: { value: bloomTexture || FALLBACK_BLOOM_TEX },
      uCameraNear: { value: 0.04 },
      uCameraFar: { value: 450.0 },
      uResolution: { value: new THREE.Vector2(w, h) },
      uUseDepthFX: { value: depthTexture ? 1.0 : 0.0 },
      uBloomStrength: { value: 0.58 },
      uSSAOStrength: { value: 0.72 },
      uAdsAlpha: { value: 0.0 },
      uMistColor: { value: new THREE.Color(0x283642) },
      uMistDensity: { value: 0.015 },
      uInvProjection: { value: new THREE.Matrix4() },
      uCameraMatrixWorld: { value: new THREE.Matrix4() },
      uUseWorldMist: { value: 0.0 },
    },
    vertexShader: FULLSCREEN_QUAD_VS,
    fragmentShader: /* glsl */ `
      precision highp float;
      varying vec2 vUv;

      uniform sampler2D tScene;
      uniform sampler2D tLensMask;
      uniform sampler2D tDepth;
      uniform sampler2D tBloom;

      uniform float uAspect;
      uniform float uTime;
      uniform float uDistortionStrength;
      uniform float uChromaticScale;
      uniform float uGrainIntensity;
      uniform float uVignetteStrength;
      uniform float uVelocityVignette;
      uniform float uImpactPulse;
      uniform float uMudRainAmount;
      uniform float uMudSplashBoost;
      uniform float uExposureGain;
      uniform float uFlashWhiteout;
      uniform float uWoundDesat;
      uniform float uSuppressionBlur;

      uniform float uCameraNear;
      uniform float uCameraFar;
      uniform vec2 uResolution;
      uniform float uUseDepthFX;
      uniform float uBloomStrength;
      uniform float uSSAOStrength;
      uniform float uAdsAlpha;
      uniform vec3 uMistColor;
      uniform float uMistDensity;
      uniform mat4 uInvProjection;
      uniform mat4 uCameraMatrixWorld;
      uniform float uUseWorldMist;

      float hash12(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
        p3 += dot(p3, p3.yzx + 33.33);
        return fract((p3.x + p3.y) * p3.z);
      }

      // Interleaved Gradient Noise (Jimenez) for banding-free per-pixel SSAO & Bokeh rotation
      float interleavedGradientNoise(vec2 pixelCoord) {
        return fract(52.9829189 * fract(dot(pixelCoord, vec2(0.06711056, 0.00583715))));
      }

      float readRawDepth(vec2 uv) {
        return texture2D(tDepth, clamp(uv, vec2(0.0005), vec2(0.9995))).r;
      }

      float linearizeDepth(float rawD) {
        float zNdc = rawD * 2.0 - 1.0;
        float denom = max(uCameraFar + uCameraNear - zNdc * (uCameraFar - uCameraNear), 1e-4);
        return (2.0 * uCameraNear * uCameraFar) / denom;
      }

      float readLinearDepth(vec2 uv) {
        return linearizeDepth(readRawDepth(uv));
      }

      vec3 acesFilm(vec3 x) {
        const float a = 2.51;
        const float b = 0.03;
        const float c = 2.43;
        const float d = 0.59;
        const float e = 0.14;
        return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
      }

      // Exact IEC 61966-2-1 Linear -> sRGB transfer function
      vec3 linearToSRGB(vec3 c) {
        vec3 clamped = clamp(c, 0.0, 1.0);
        vec3 lo = clamped * 12.92;
        vec3 hi = 1.055 * pow(max(clamped, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055;
        return mix(lo, hi, step(vec3(0.0031308), clamped));
      }

      void main() {
        float S         = clamp(uDistortionStrength, 0.0, 1.0);
        float caScale   = clamp(uChromaticScale, 0.0, 1.0);
        float impactAmt = clamp(uImpactPulse, 0.0, 1.0);
        float woundAmt  = clamp(uWoundDesat, 0.0, 0.38);
        float velVig    = clamp(uVelocityVignette, 0.0, 1.0);
        float rainAmt   = clamp(uMudRainAmount, 0.0, 1.0);
        float aspect    = max(uAspect, 0.5);
        vec2 invRes     = 1.0 / max(uResolution, vec2(1.0));

        // 1. Authentic Bodycam 14-16mm Brown-Conrady Barrel Distortion + Zero-Black-Corner Zoom
        vec2 aspectNorm = vec2(1.0, 1.0 / aspect);
        vec2 centered   = (vUv - 0.5) * aspectNorm * 2.0;

        float r2 = dot(centered, centered);
        float r4 = r2 * r2;
        float r  = sqrt(r2);

        float impactBreath = impactAmt * 0.028 * S;
        float k1           = 0.27 * S + impactBreath;
        float k2           = 0.060 * S;
        float barrelScale  = 1.0 + k1 * r2 + k2 * r4;

        float cornerR2 = 1.0 + (1.0 / (aspect * aspect));
        float refR2    = max(1.15, cornerR2);
        float refR4    = max(1.32, refR2 * refR2);
        float zoomComp = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);

        vec2 warpedCentered = centered * barrelScale * zoomComp;
        vec2 warpedUV       = clamp((warpedCentered / (aspectNorm * 2.0)) + 0.5, vec2(0.0005), vec2(0.9995));

        // 2. Edge Raindrop & Condensation Refraction (center r < 0.42 stays razor sharp)
        float edgeMask    = smoothstep(0.42, 1.05, r);
        vec2 radialDir    = centered / max(r, 1e-4);
        vec2 lensMask     = texture2D(tLensMask, warpedUV).rg;

        float rainStrength = lensMask.g * edgeMask * rainAmt;
        vec2 rainRipple    = vec2(
          sin(warpedUV.y * 48.0 + uTime * 1.85 + lensMask.g * 6.2831),
          cos(warpedUV.x * 40.0 - uTime * 1.15 + lensMask.r * 4.50)
        ) * (0.0068 * rainStrength);
        vec2 refractUV = clamp(
          warpedUV + rainRipple + radialDir * (0.0018 * rainStrength * S),
          vec2(0.0005),
          vec2(0.9995)
        );

        // 3. Radial R^3 Chromatic Aberration (rugged wide-angle lens edge dispersion)
        float baseCA   = 0.0022 * S * (r2 * r);
        float impactCA = 0.0028 * impactAmt * (r2 + 0.12);
        float caOffset = (baseCA + impactCA) * caScale;
        vec2 caDelta   = (radialDir / aspectNorm) * caOffset;

        float colR = texture2D(tScene, clamp(refractUV + caDelta, vec2(0.0005), vec2(0.9995))).r;
        float colG = texture2D(tScene, refractUV).g;
        float colB = texture2D(tScene, clamp(refractUV - caDelta, vec2(0.0005), vec2(0.9995))).b;
        vec3 color = vec3(colR, colG, colB);

        // 4. Depth-Buffer Optical Stack: Foreground 16mm Bokeh DOF + 10-Tap SSAO + Ground Mist
        if (uUseDepthFX > 0.5) {
          float rawDepth    = readRawDepth(refractUV);
          float centerDepth = linearizeDepth(rawDepth);
          float skyCutoff   = min(140.0, uCameraFar * 0.88);
          bool isSky        = (rawDepth >= 0.9995) || (centerDepth >= skyCutoff);

          // Per-pixel rotation angle from Interleaved Gradient Noise (zero pattern banding)
          float rotAng = interleavedGradientNoise(gl_FragCoord.xy) * 6.2831853;
          float cRot = cos(rotAng);
          float sRot = sin(rotAng);
          mat2 rotM  = mat2(cRot, -sRot, sRot, cRot);

          // 4A. Near-Field 16mm Foreground Bokeh DOF (softens close 1P sleeves/receiver < 0.58m; iron sights & world razor sharp!)
          float adsAtten = 1.0 - clamp(uAdsAlpha, 0.0, 1.0) * 0.85;
          float dofMix   = smoothstep(0.58, 0.22, centerDepth) * 0.60 * adsAtten;
          if (dofMix > 0.015) {
            vec2 bokehRad = invRes * (3.8 * dofMix + 0.9);
            vec3 bokehAcc = color;
            float wAcc    = 1.0;

            vec2 p0 = rotM * vec2( 0.92,  0.34) * bokehRad;
            vec2 p1 = rotM * vec2(-0.76,  0.64) * bokehRad;
            vec2 p2 = rotM * vec2(-0.34, -0.92) * bokehRad;
            vec2 p3 = rotM * vec2( 0.64, -0.76) * bokehRad;
            vec2 p4 = rotM * vec2( 0.12,  0.62) * bokehRad;
            vec2 p5 = rotM * vec2(-0.56, -0.18) * bokehRad;

            vec2 uv0 = clamp(refractUV + p0, vec2(0.0005), vec2(0.9995));
            vec2 uv1 = clamp(refractUV + p1, vec2(0.0005), vec2(0.9995));
            vec2 uv2 = clamp(refractUV + p2, vec2(0.0005), vec2(0.9995));
            vec2 uv3 = clamp(refractUV + p3, vec2(0.0005), vec2(0.9995));
            vec2 uv4 = clamp(refractUV + p4, vec2(0.0005), vec2(0.9995));
            vec2 uv5 = clamp(refractUV + p5, vec2(0.0005), vec2(0.9995));

            float bw0 = (readLinearDepth(uv0) < centerDepth + 0.35) ? 1.0 : 0.22;
            float bw1 = (readLinearDepth(uv1) < centerDepth + 0.35) ? 1.0 : 0.22;
            float bw2 = (readLinearDepth(uv2) < centerDepth + 0.35) ? 1.0 : 0.22;
            float bw3 = (readLinearDepth(uv3) < centerDepth + 0.35) ? 1.0 : 0.22;
            float bw4 = (readLinearDepth(uv4) < centerDepth + 0.35) ? 1.0 : 0.22;
            float bw5 = (readLinearDepth(uv5) < centerDepth + 0.35) ? 1.0 : 0.22;

            bokehAcc += texture2D(tScene, uv0).rgb * bw0;
            bokehAcc += texture2D(tScene, uv1).rgb * bw1;
            bokehAcc += texture2D(tScene, uv2).rgb * bw2;
            bokehAcc += texture2D(tScene, uv3).rgb * bw3;
            bokehAcc += texture2D(tScene, uv4).rgb * bw4;
            bokehAcc += texture2D(tScene, uv5).rgb * bw5;
            wAcc += bw0 + bw1 + bw2 + bw3 + bw4 + bw5;

            color = mix(color, bokehAcc / max(wAcc, 1.0), dofMix);
          }

          // 4B. 10-Tap Paired-Horizon Concavity SSAO in Linear Depth Space
          // Mathematically cancels linear slope on angled floors/walls (zero false striping!)
          // Strictly skips sky (> 140m) and 1P foreground weapon (< 0.72m)!
          if (!isSky && centerDepth > 0.72 && uSSAOStrength > 0.01) {
            float ssRad = clamp(0.46 / max(centerDepth, 0.85), 0.0045, 0.036);
            vec2 radScale = vec2(ssRad / aspect, ssRad);
            float rangeLimit = clamp(0.28 + centerDepth * 0.085, 0.35, 1.15);
            float bias = 0.026 + centerDepth * 0.0035;

            float occAccum = 0.0;

            // 5 Opposite Poisson Pairs = 10 Linear-Depth Samples
            vec2 dirs[5];
            dirs[0] = vec2( 0.38,  0.14);
            dirs[1] = vec2(-0.18,  0.54);
            dirs[2] = vec2( 0.66, -0.34);
            dirs[3] = vec2(-0.74, -0.44);
            dirs[4] = vec2( 0.22,  0.96);

            for (int i = 0; i < 5; i++) {
              vec2 off = (rotM * dirs[i]) * radScale;
              float dPlus  = readLinearDepth(refractUV + off);
              float dMinus = readLinearDepth(refractUV - off);

              float diffP = centerDepth - dPlus;
              float diffM = centerDepth - dMinus;

              float wRangeP = smoothstep(rangeLimit, 0.06, abs(diffP));
              float wRangeM = smoothstep(rangeLimit, 0.06, abs(diffM));

              // Symmetric concavity cancels flat tilted planes cleanly while catching 90-deg corners & crevices
              float avgConcave = (diffP + diffM) * 0.5;
              float pairOcc = smoothstep(bias, bias + 0.26, avgConcave) * wRangeP * wRangeM;
              occAccum += pairOcc;
            }

            float distFade = smoothstep(46.0, 14.0, centerDepth);
            float occNorm  = clamp((occAccum / 5.0) * 1.18, 0.0, 0.86);
            float aoFactor = pow(clamp(1.0 - occNorm, 0.22, 1.0), 1.45);
            float ao       = mix(1.0, aoFactor, clamp(uSSAOStrength, 0.0, 1.0) * distFade);
            color *= ao;
          }

          // 4C. Low-Lying Atmospheric Ground Mist (World-Height when matrices attached, else lower-plane depth veil)
          if (!isSky && centerDepth > 1.2 && uMistDensity > 0.0005) {
            float heightFactor = smoothstep(0.70, 0.14, refractUV.y) * 0.68 + 0.32;
            if (uUseWorldMist > 0.5) {
              vec4 clipPos = vec4(refractUV * 2.0 - 1.0, rawDepth * 2.0 - 1.0, 1.0);
              vec4 viewPos = uInvProjection * clipPos;
              viewPos.xyz /= max(viewPos.w, 1e-4);
              vec3 worldPos = (uCameraMatrixWorld * vec4(viewPos.xyz, 1.0)).xyz;
              float approxGroundY = uCameraMatrixWorld[3].y - 1.42;
              float hAbove = max(worldPos.y - approxGroundY, 0.0);
              heightFactor = exp(-hAbove * 0.68);
            }
            float mistAmt = (1.0 - exp(-max(centerDepth - 1.2, 0.0) * uMistDensity * heightFactor)) * 0.36;
            color = mix(color, uMistColor, clamp(mistAmt, 0.0, 0.38));
          }
        }

        // 5. Optional Suppression Peripheral Edge Blur
        if (uSuppressionBlur > 0.01) {
          float sb = clamp(uSuppressionBlur, 0.0, 1.0) * edgeMask * 0.0058;
          vec3 blurCol = (
            texture2D(tScene, clamp(refractUV + vec2(sb, 0.0), vec2(0.0005), vec2(0.9995))).rgb +
            texture2D(tScene, clamp(refractUV - vec2(sb, 0.0), vec2(0.0005), vec2(0.9995))).rgb +
            texture2D(tScene, clamp(refractUV + vec2(0.0, sb), vec2(0.0005), vec2(0.9995))).rgb +
            texture2D(tScene, clamp(refractUV - vec2(0.0, sb), vec2(0.0005), vec2(0.9995))).rgb
          ) * 0.25;
          color = mix(color, blurCol, clamp(uSuppressionBlur * edgeMask * 0.82, 0.0, 0.72));
        }

        // 6. Sluggish Auto-Exposure Gain + Optical Halation Light-Wrap + Flash Whiteout
        float expGain = max(uExposureGain, 0.15);
        color *= expGain;

        vec3 bloomCol = max(texture2D(tBloom, refractUV).rgb, vec3(0.0));
        float halationWeight = clamp(uBloomStrength, 0.0, 1.8) * (1.0 + clamp(uFlashWhiteout, 0.0, 1.5) * 0.9);
        color += bloomCol * halationWeight;

        color += vec3(0.96, 0.98, 1.0) * clamp(uFlashWhiteout, 0.0, 1.5);

        // 7. Raw Bodycam Shadow-Toe Contrast + ACES Filmic Tone-Mapping + Linear -> sRGB
        // Zero milky linear dark-floor lift — deep crisp documentary blacks while preserving wet trench clay detail!
        vec3 linearCol = max(color, vec3(0.0));
        linearCol = linearCol * (linearCol + 0.028) / (linearCol + 0.034);
        linearCol = acesFilm(linearCol * 1.12);

        color = linearToSRGB(linearCol);

        // Raw Documentary Desaturated Color Science (totalDesat = 0.24 baseline => 0.76 sat, cool-neutral shadows)
        float docLuma   = dot(color, vec3(0.2126, 0.7152, 0.0722));
        vec3 mutedWet   = mix(vec3(docLuma), color, 0.76);
        float shadowAmt = pow(max(1.0 - clamp(docLuma, 0.0, 1.0), 1e-5), 1.85);
        color = mutedWet * mix(vec3(1.012, 1.004, 0.990), vec3(0.946, 0.978, 1.028), shadowAmt);
        // Subtle crisp CMOS dynamic contrast S-curve
        color = clamp((color - 0.5) * 1.06 + 0.5, 0.0, 1.0);

        // 8. Diegetic Wound Desaturation (Zero-HUD survival cue — NO arcade red overlay)
        float postLuma = dot(max(color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
        color = mix(color, vec3(postLuma) * vec3(0.95, 0.97, 1.00), woundAmt);

        // 9. Red-Clay Mud Splatter on Outer Lens Rim (sRGB perceptual space)
        float mudAlpha = clamp(
          lensMask.r * edgeMask * (rainAmt * 0.34 + clamp(uMudSplashBoost, 0.0, 1.0) * 0.88),
          0.0,
          0.72
        );
        vec3 wetMudTint = vec3(0.15, 0.072, 0.038);
        color = mix(color, wetMudTint + color * 0.13, mudAlpha);

        // 10. Shadow-Weighted 16mm / CMOS Sensor Grain (23.976 Hz cadence)
        vec2 grainCoord = floor(gl_FragCoord.xy) + fract(uTime * 23.976) * 517.13;
        float h1 = hash12(grainCoord);
        float h2 = fract(sin(dot(grainCoord, vec2(12.9898, 78.233))) * 43758.5453);
        float grain = ((h1 + h2) * 0.5 - 0.5) * 2.0;
        float shadowWeight = pow(max(1.0 - clamp(postLuma, 0.0, 1.0), 1e-5), 1.45) * 0.68 + 0.32;
        float grainAmt = clamp(uGrainIntensity * 0.74, 0.0, 0.12) + impactAmt * 0.012;
        color += grain * grainAmt * shadowWeight;

        // 11. Physical Elliptical Lens-Hood Corner Vignette + Velocity-Driven Dynamic Vignette
        float vigStrength = clamp(
          uVignetteStrength + velVig * 0.22 + woundAmt * 0.26 + impactAmt * 0.10,
          0.0,
          0.88
        );
        float ovalR     = length(centered * vec2(0.88, 1.06));
        float vigFactor = smoothstep(0.48, 1.22, ovalR);
        color *= 1.0 - vigFactor * vigStrength;

        gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
      }
    `,
    depthTest: false,
    depthWrite: false,
  });
}
