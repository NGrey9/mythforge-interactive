import * as THREE from './vendor/three.module.min.js';

// ============================================================================
// PROJECT 54 — 1954 COMBAT-CORRESPONDENT RAW LENS GLSL POST-PROCESS v2
// Exact WebGL2 GLSL port of art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl
// Brown-Conrady 16mm Barrel + R^3 CA + Impact Pulse + Velocity Vignette + ACES
// ============================================================================

export function createBodycamPostMaterial(sceneTexture, lensMaskTexture) {
  return new THREE.ShaderMaterial({
    uniforms: {
      tScene: { value: sceneTexture },
      tLensMask: { value: lensMaskTexture },
      uAspect: { value: window.innerWidth / window.innerHeight },
      uTime: { value: 0.0 },
      uDistortionStrength: { value: 0.65 },
      uChromaticScale: { value: 1.0 },
      uGrainIntensity: { value: 0.022 },
      uVignetteStrength: { value: 0.28 },
      uVelocityVignette: { value: 0.0 },
      uImpactPulse: { value: 0.0 },
      uMudRainAmount: { value: 0.36 },
      uMudSplashBoost: { value: 0.0 },
      uExposureGain: { value: 1.0 },
      uFlashWhiteout: { value: 0.0 },
      uWoundDesat: { value: 0.0 },
      uSuppressionBlur: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position.xy, 0.0, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      precision highp float;
      varying vec2 vUv;

      uniform sampler2D tScene;
      uniform sampler2D tLensMask;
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

      float hash12(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
        p3 += dot(p3, p3.yzx + 33.33);
        return fract((p3.x + p3.y) * p3.z);
      }

      vec3 acesFilm(vec3 x) {
        const float a = 2.51;
        const float b = 0.03;
        const float c = 2.43;
        const float d = 0.59;
        const float e = 0.14;
        return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
      }

      // Exact IEC 61966-2-1 Linear -> sRGB transfer function (prevents shadow black-crush on WebGLRenderTarget)
      vec3 linearToSRGB(vec3 c) {
        vec3 clamped = clamp(c, 0.0, 1.0);
        vec3 lo = clamped * 12.92;
        vec3 hi = 1.055 * pow(max(clamped, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055;
        return mix(lo, hi, step(vec3(0.0031308), clamped));
      }

      void main() {
        float S          = clamp(uDistortionStrength, 0.0, 1.0);
        float caScale    = clamp(uChromaticScale, 0.0, 1.0);
        float impactAmt  = clamp(uImpactPulse, 0.0, 1.0);
        float woundAmt   = clamp(uWoundDesat, 0.0, 0.38);
        float velVig     = clamp(uVelocityVignette, 0.0, 1.0);
        float rainAmt    = clamp(uMudRainAmount, 0.0, 1.0);
        float aspect     = max(uAspect, 0.5);

        // 1. Brown-Conrady 16mm Barrel Distortion + Zero-Black-Corner Zoom
        // Isotropic radial coordinates: X in [-1, 1], Y in [-1/aspect, 1/aspect]
        vec2 aspectNorm = vec2(1.0, 1.0 / aspect);
        vec2 centered   = (vUv - 0.5) * aspectNorm * 2.0;

        float r2 = dot(centered, centered);
        float r4 = r2 * r2;
        float r  = sqrt(r2);

        float impactBreath = impactAmt * 0.025 * S;
        float k1           = 0.18 * S + impactBreath;
        float k2           = 0.04 * S;
        float barrelScale  = 1.0 + k1 * r2 + k2 * r4;

        // Auto-adapting zero-black-corner zoom across 16:9, 16:10, and 21:9
        float cornerR2 = 1.0 + (1.0 / (aspect * aspect));
        float refR2    = max(1.15, cornerR2);
        float refR4    = max(1.32, refR2 * refR2);
        float zoomComp = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);

        vec2 warpedCentered = centered * barrelScale * zoomComp;
        vec2 warpedUV       = (warpedCentered / (aspectNorm * 2.0)) + 0.5;
        warpedUV            = clamp(warpedUV, vec2(0.0005), vec2(0.9995));

        // 2. Edge Raindrop & Condensation Refraction (center r < 0.42 stays razor sharp!)
        float edgeMask    = smoothstep(0.42, 1.05, r);
        vec2 radialDir    = centered / max(r, 1e-4);
        vec2 lensMask     = texture2D(tLensMask, warpedUV).rg;

        // Subtle gravity-drifting raindrop refraction along outer lens ring
        float rainStrength = lensMask.g * edgeMask * rainAmt;
        vec2 rainRipple    = vec2(
          sin(warpedUV.y * 48.0 + uTime * 1.85 + lensMask.g * 6.2831),
          cos(warpedUV.x * 40.0 - uTime * 1.15 + lensMask.r * 4.50)
        ) * (0.0068 * rainStrength);
        vec2 refractUV = clamp(warpedUV + rainRipple + radialDir * (0.0018 * rainStrength * S), vec2(0.0005), vec2(0.9995));

        // 3. Refined Radial R^3 Chromatic Aberration (crisp 16mm documentary edge dispersion, zero anaglyph double-vision)
        float baseCA   = 0.0020 * S * (r2 * r);
        float impactCA = 0.0026 * impactAmt * (r2 + 0.12);
        float caOffset = (baseCA + impactCA) * caScale;
        vec2 caDelta   = (radialDir / aspectNorm) * caOffset;

        float colR = texture2D(tScene, clamp(refractUV + caDelta, vec2(0.0005), vec2(0.9995))).r;
        float colG = texture2D(tScene, refractUV).g;
        float colB = texture2D(tScene, clamp(refractUV - caDelta, vec2(0.0005), vec2(0.9995))).b;
        vec3 color = vec3(colR, colG, colB);

        // 4. Optional Suppression Peripheral Edge Blur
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

        // 5. Sluggish Auto-Exposure Gain & Flash Whiteout Glare
        color *= max(uExposureGain, 0.15);
        color += vec3(0.96, 0.98, 1.0) * clamp(uFlashWhiteout, 0.0, 1.5);

        // 6. ACES Filmic Documentary Tone-Mapping + True Linear -> sRGB Output Encoding
        // Subtle linear atmospheric dark-floor lift preserves gritty trench & sandbag shadow detail without milky haze
        vec3 linearCol = max(color, vec3(0.0)) + vec3(0.004, 0.005, 0.0065);
        linearCol = acesFilm(linearCol * 1.05);

        // True Linear -> sRGB IEC transfer function before perceptual grade, mud overlay, 16mm grain & vignette
        color = linearToSRGB(linearCol);

        // Raw 1954 Documentary Color Grade (cool damp overcast shadows, warm 2200K embers, zero sepia)
        float docLuma   = dot(color, vec3(0.2126, 0.7152, 0.0722));
        vec3 mutedWet   = mix(vec3(docLuma), color, 0.91);
        float shadowAmt = pow(max(1.0 - clamp(docLuma, 0.0, 1.0), 1e-5), 1.90);
        color = mutedWet * mix(vec3(1.008, 1.002, 0.992), vec3(0.962, 0.985, 1.022), shadowAmt);

        // 7. Diegetic Wound Desaturation (Zero-HUD survival cue — NO arcade red overlay)
        float postLuma = dot(max(color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
        color = mix(color, vec3(postLuma) * vec3(0.95, 0.97, 1.00), woundAmt);

        // 8. Red-Clay Mud Splatter on Outer Lens Rim (sRGB perceptual space)
        float mudAlpha = clamp(
          lensMask.r * edgeMask * (rainAmt * 0.34 + clamp(uMudSplashBoost, 0.0, 1.0) * 0.88),
          0.0,
          0.72
        );
        vec3 wetMudTint = vec3(0.16, 0.078, 0.042);
        color = mix(color, wetMudTint + color * 0.14, mudAlpha);

        // 9. Ultra-Clean Shadow-Weighted 16mm Film Grain (23.976 Hz film gate cadence)
        vec2 grainCoord = floor(gl_FragCoord.xy) + fract(uTime * 23.976) * 517.13;
        float h1 = hash12(grainCoord);
        float h2 = fract(sin(dot(grainCoord, vec2(12.9898, 78.233))) * 43758.5453);
        float grain = ((h1 + h2) * 0.5 - 0.5) * 2.0;
        float shadowWeight = pow(max(1.0 - clamp(postLuma, 0.0, 1.0), 1e-5), 1.45) * 0.68 + 0.32;
        float grainAmt = clamp(uGrainIntensity * 0.74, 0.0, 0.12) + impactAmt * 0.012;
        color += grain * grainAmt * shadowWeight;

        // 10. Physical Wide-Angle Optical Vignette + Velocity-Driven Dynamic Vignette
        float vigStrength = clamp(
          uVignetteStrength + velVig * 0.22 + woundAmt * 0.26 + impactAmt * 0.10,
          0.0,
          0.84
        );
        float vigFactor = smoothstep(0.45, 1.34, r);
        color *= 1.0 - vigFactor * vigStrength;

        gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
      }
    `,
    depthTest: false,
    depthWrite: false,
  });
}
