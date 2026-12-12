import * as THREE from './vendor/three.module.min.js';

// Exact 1:1 GLSL port of art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl
export function createBodycamPostMaterial(sceneTexture, lensMaskTexture) {
  return new THREE.ShaderMaterial({
    uniforms: {
      tScene: { value: sceneTexture },
      tLensMask: { value: lensMaskTexture },
      uAspect: { value: window.innerWidth / window.innerHeight },
      uTime: { value: 0.0 },
      uDistortionStrength: { value: 0.65 },
      uChromaticScale: { value: 1.0 },
      uGrainIntensity: { value: 0.036 },
      uVignetteStrength: { value: 0.30 },
      uMudRainAmount: { value: 0.38 },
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
      uniform float uMudRainAmount;
      uniform float uMudSplashBoost;
      uniform float uExposureGain;
      uniform float uFlashWhiteout;
      uniform float uWoundDesat;
      uniform float uSuppressionBlur;

      float hash12(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * 0.1031);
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

      void main() {
        float S = clamp(uDistortionStrength, 0.0, 1.0);
        vec2 aspectScale = vec2(uAspect, 1.0);
        vec2 centered = (vUv - 0.5) * aspectScale * 2.0;

        float r2 = dot(centered, centered);
        float r4 = r2 * r2;
        float r = sqrt(r2);

        // 1. Brown-Conrady Fisheye Barrel Distortion + Zero-Black-Corner Zoom
        float k1 = 0.18 * S;
        float k2 = 0.04 * S;
        float cornerR2 = uAspect * uAspect + 1.0;
        float cornerScale = 1.0 + k1 * cornerR2 + k2 * cornerR2 * cornerR2;
        float zoom = 1.0 / max(1.0, cornerScale * 0.88 + 0.12);
        float barrel = 1.0 + k1 * r2 + k2 * r4;
        vec2 warpedCentered = centered * barrel * zoom;
        vec2 warpedUV = (warpedCentered / (aspectScale * 2.0)) + 0.5;
        warpedUV = clamp(warpedUV, vec2(0.001), vec2(0.999));

        // 2. Rain droplet subtle edge refraction
        vec2 lensMask = texture2D(tLensMask, vUv).rg;
        float edgeMask = smoothstep(0.42, 1.08, r);
        float dropStrength = lensMask.g * edgeMask * uMudRainAmount * 0.008;
        vec2 refractUV = clamp(warpedUV + vec2(sin(vUv.y * 40.0 + uTime * 2.0), cos(vUv.x * 35.0)) * dropStrength, vec2(0.001), vec2(0.999));

        // 3. Radial R^3 Chromatic Aberration (center razor-sharp for iron sights)
        float caOffset = 0.0042 * S * clamp(uChromaticScale, 0.0, 1.0) * (r2 * r);
        vec2 radialDir = normalize(centered + vec2(1e-5));
        float colR = texture2D(tScene, clamp(refractUV + radialDir * caOffset, 0.001, 0.999)).r;
        float colG = texture2D(tScene, refractUV).g;
        float colB = texture2D(tScene, clamp(refractUV - radialDir * caOffset, 0.001, 0.999)).b;
        vec3 color = vec3(colR, colG, colB);

        // Optional suppression edge blur
        if (uSuppressionBlur > 0.01) {
          float sb = uSuppressionBlur * edgeMask * 0.006;
          vec3 blurCol = (
            texture2D(tScene, clamp(refractUV + vec2(sb, 0.0), 0.001, 0.999)).rgb +
            texture2D(tScene, clamp(refractUV - vec2(sb, 0.0), 0.001, 0.999)).rgb +
            texture2D(tScene, clamp(refractUV + vec2(0.0, sb), 0.001, 0.999)).rgb +
            texture2D(tScene, clamp(refractUV - vec2(0.0, sb), 0.001, 0.999)).rgb
          ) * 0.25;
          color = mix(color, blurCol, clamp(uSuppressionBlur * edgeMask, 0.0, 0.75));
        }

        // 4. Sluggish Auto-Exposure & Blowout Glare (Dark Bunker -> Blinding Dawn!)
        color *= uExposureGain;
        color += vec3(0.96, 0.98, 1.0) * uFlashWhiteout;

        // Gritty 1954 Documentary ACES Filmic Contrast (lifted shadow readability)
        color = acesFilm(color * 1.38);
        // Subtle documentary desaturation (raw, never glossy)
        float luma = dot(color, vec3(0.2126, 0.7152, 0.0722));
        float totalDesat = clamp(0.12 + min(uWoundDesat, 0.35), 0.0, 0.48);
        color = mix(color, vec3(luma), totalDesat);

        // 5. Red-Clay Mud Splatter on Outer Lens Rim
        float mudAlpha = clamp(lensMask.r * edgeMask * (uMudRainAmount * 0.38 + uMudSplashBoost * 0.92), 0.0, 0.74);
        vec3 mudTint = vec3(0.18, 0.09, 0.05);
        color = mix(color, mudTint, mudAlpha);

        // 6. Shadow-Weighted 1954 High-ISO Film / Sensor Grain (subtle & sharp!)
        float shadowWeight = pow(1.0 - clamp(luma, 0.0, 1.0), 1.45);
        float grain = (hash12(floor(gl_FragCoord.xy) + fract(uTime * 23.7) * 173.0) - 0.5) * 2.0;
        color += grain * uGrainIntensity * (0.30 + 0.55 * shadowWeight);

        // 7. Physical Wide-Angle Optical Vignette
        float vig = smoothstep(0.55, 1.55, r);
        color *= 1.0 - vig * clamp(uVignetteStrength, 0.0, 0.75);

        gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
      }
    `,
    depthTest: false,
    depthWrite: false,
  });
}
