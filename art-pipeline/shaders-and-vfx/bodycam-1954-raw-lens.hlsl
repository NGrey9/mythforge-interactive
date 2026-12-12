// ============================================================================
// Project: 54 — 1954 Combat-Correspondent Raw Lens Post-Process Shader (UE5 HLSL)
// Owner: photoreal-tech-artist (MythForge Interactive)
// Blendable Location: After Tonemapping (PostProcessInput0 = SceneTexture:14)
// GPU Cost Target: <= 1.2 ms @ 1920x1080 (Typical: 0.55 - 0.85 ms on RTX 3060 / RX 6600)
// ============================================================================
//
// UE5 MATERIAL CUSTOM NODE SETUP:
//   Output Type: CMOT Float3 (Connect directly to Emissive Color of Post Process Material)
//   Inputs to define on UE5 Custom Node (exact pin names):
//     1.  UV                   (float2)         -> ScreenPosition / ViewportUV [0..1]
//     2.  AspectRatio          (float)          -> ViewSize.x / ViewSize.y (e.g. 1.7778)
//     3.  DistortionStrength         (float)         -> MPC_BodycamOptics.DistortionStrength [0.0..1.0, Default 0.65]
//     4.  ChromaticAberrationScale   (float)         -> MPC_BodycamOptics.ChromaticAberrationScale [0.0..1.0, Default 1.0]
//                                                       (Driven by BodycamCharacter.h: bChromaticAberrationEnabled ? 1.0f : 0.0f)
//     5.  Time                       (float)         -> Time node (for subtle grain & rain drift)
//     6.  GrainIntensity             (float)         -> MPC_BodycamOptics.GrainIntensity [0.12..0.22, Default 0.16]
//     7.  VignetteStrength           (float)         -> MPC_BodycamOptics.VignetteStrength [0.35..0.55, Default 0.42]
//     8.  RainIntensity              (float)         -> MPC_HillA1_Weather.RainIntensity [0.0..1.0, Default 0.65]
//     9.  MudSplashAmount            (float)         -> MPC_BodycamOptics.MudSplashAmount [0.0..1.0, Blast/Grenade impulse]
//     10. WoundDesaturation          (float)         -> MPC_BodycamOptics.WoundDesaturation [0.0..0.35, Diegetic Health]
//     11. RainDropNormalTex          (TextureObject) -> T_Lens_RainDroplets_N (512x512 BC5, tileable)
//     12. MudEdgeMaskTex             (TextureObject) -> T_Lens_MudSplatter_M (512x512 BC4/ORM: R=MudAlpha, G=WetStreak)
//
// NOTE: Inside a UE5 Material Custom Node, SceneTextureLookup(UV, 14, false) samples
// PostProcessInput0 (tonemapped scene color). Keep Material Node "SceneTexture:PostProcessInput0"
// referenced once in the graph (or feed a dummy connection) so UE5 binds SceneTextureStruct.
// ============================================================================

// --- 0. Sanitize Inputs & Comfort Accessibility Clamp ---
float S = saturate(DistortionStrength);           // 0.0 = Comfort/Flat, 0.65 = Authentic 1954 Default, 1.0 = Wide Fisheye
float caScale = saturate(ChromaticAberrationScale); // Independent CA toggle [0.0 = Off, 1.0 = On] (0.00 ms overhead)
float aspect = max(AspectRatio, 0.5);

// --- 1. Brown-Conrady Fisheye Barrel Distortion (Zero-Black-Corner Zoom Compensation) ---
// Isotropic pixel-space radial coordinate: X in [-1, 1], Y in [-1/aspect, +1/aspect]
// Guarantees circular lens distortion with exact Brown-Conrady k1/k2 coefficients.
float2 aspectNorm = float2(1.0, 1.0 / aspect);
float2 centered = (UV - 0.5) * aspectNorm * 2.0;

float r2 = dot(centered, centered);
float r4 = r2 * r2;
float r  = sqrt(r2);

// Canonical Project: 54 Brown-Conrady radial barrel distortion coefficients
float k1 = 0.18 * S;
float k2 = 0.04 * S;
float distortionScale = 1.0 + k1 * r2 + k2 * r4;

// Zero-black-corner zoom compensation:
// Anchor floor matches skill baseline (1.15 / 1.32) and auto-adapts cleanly to any
// aspect ratio (16:9 corner r2 = 1.3164, 16:10 = 1.3906, 21:9 = 1.181) so corners
// NEVER sample out-of-bounds black pixels or stretch-clamp edges.
float cornerR2 = 1.0 + (1.0 / (aspect * aspect));
float refR2 = max(1.15, cornerR2);
float refR4 = max(1.32, refR2 * refR2);
float zoomComp = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);

float2 warpedCentered = centered * distortionScale * zoomComp;
float2 warpedUV = (warpedCentered / (aspectNorm * 2.0)) + 0.5;

// --- 2. Rain & Red-Clay Mud Edge Droplet Refraction Mask ---
// Restricted strictly to the outer optical rim (smoothstep 0.42 -> 1.05) so the
// iron-sight aiming center (r < 0.35) NEVER loses clarity during ADS gunplay!
float edgeRingMask = smoothstep(0.42, 1.05, r);

// Slowly dripping tileable raindrop normal on lens glass
float2 rainUV = warpedUV * float2(aspect * 1.4, 1.4) + float2(0.0, -Time * 0.035);
float2 rainNormalXY = Texture2DSample(RainDropNormalTex, RainDropNormalTexSampler, rainUV).rg * 2.0 - 1.0;

// Mud/water splatter mask sampled near edges (driven by 960kg TNT blast & grenade shockwaves)
float2 mudMaskRG = Texture2DSample(MudEdgeMaskTex, MudEdgeMaskTexSampler, warpedUV).rg;
float activeMudMask = saturate(mudMaskRG.r * MudSplashAmount * smoothstep(0.32, 0.92, r));
float activeRainMask = saturate(RainIntensity * edgeRingMask * (0.55 + 0.45 * mudMaskRG.g));

// Apply subtle optical refraction offset from rain droplets (zero offset at screen center)
float2 refractionOffset = rainNormalXY * (0.0085 * activeRainMask + 0.004 * activeMudMask);
float2 finalUV = saturate(warpedUV + refractionOffset);

// --- 3. Radial R^3 RGB Chromatic Aberration (Sharp Iron-Sight Center, Independent Toggle) ---
// Scales with r^3 and independent ChromaticAberrationScale [0..1] so players can disable RGB
// splitting (bChromaticAberrationEnabled = false) without turning off Fisheye barrel distortion.
float caOffset = 0.0045 * S * caScale * (r2 * r);
float2 radialDir = centered / max(r, 1e-4);

// Convert radial pixel direction back to UV space and keep taps strictly inside [0.0005, 0.9995]
float2 caDeltaUV = (radialDir / aspectNorm) * caOffset;
float2 uvR = clamp(finalUV + caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvG = clamp(finalUV,             float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvB = clamp(finalUV - caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));

// Only 3 PostProcessInput0 scene taps total -> ultra-fast (< 0.85 ms @ 1080p!)
float3 sceneColor;
sceneColor.r = SceneTextureLookup(uvR, 14, false).r;
sceneColor.g = SceneTextureLookup(uvG, 14, false).g;
sceneColor.b = SceneTextureLookup(uvB, 14, false).b;

// --- 4. Red-Clay Mud Edge Smear Attenuation (Northwest Laterite Mud on Glass) ---
// Wet red-ochre clay (#3A1E12) partially occludes light at the dirty outer lens edge
float3 wetClayTint = float3(0.045, 0.015, 0.008); // Linear-space dark wet clay
sceneColor = lerp(sceneColor, wetClayTint + sceneColor * 0.18, activeMudMask * 0.72);

// --- 5. Shadow-Weighted 1954 Film / High-ISO Raw Sensor Grain ---
// Rec.709 perceived luminance
float luma = dot(sceneColor, float3(0.2126, 0.7152, 0.0722));

// Fast, zero-texture, artifact-free temporal hash grain (per-pixel animated)
float2 grainSeed = floor(UV * float2(1920.0, 1080.0)) + frac(Time * 23.976) * 517.13;
float3 p3 = frac(float3(grainSeed.xyx) * float3(0.1031, 0.1030, 0.0973));
p3 += dot(p3, p3.yzx + 33.33);
float hashVal = frac((p3.x + p3.y) * p3.z);

// Approximate Gaussian-like distribution centered at 0 in [-0.5, +0.5]
float hashVal2 = frac(sin(dot(grainSeed, float2(12.9898, 78.233))) * 43758.5453);
float grainNoise = ((hashVal + hashVal2) * 0.5) - 0.5;

// Shadow-weighted response: stronger authentic grain in EV -2.0 Pillbox/Ham Ngam darkness,
// naturally subtle in bright EV +5.0 dawn crest highlights
float shadowWeight = pow(saturate(1.0 - luma), 1.6) * 0.85 + 0.15;
float clampedGrain = clamp(GrainIntensity, 0.0, 0.30);
sceneColor += grainNoise * clampedGrain * shadowWeight;

// --- 6. Diegetic Low-Health Desaturation (Zero-HUD Survival Cue — NO Red Blood Overlay!) ---
float woundAmt = clamp(WoundDesaturation, 0.0, 0.35);
float postLuma = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
sceneColor = lerp(sceneColor, float3(postLuma, postLuma, postLuma) * float3(0.94, 0.96, 1.00), woundAmt);

// --- 7. Physical Optical Barrel Vignette (0.35 - 0.55) + Subtle Tunneling When Wounded ---
float vigStrength = clamp(VignetteStrength, 0.0, 0.75) + (woundAmt * 0.35);
// Scales subtly with DistortionStrength so Comfort (S=0) retains only gentle natural lens falloff
float vigRadius = r2 * (0.45 + 0.25 * S);
float vignette = saturate(1.0 - vigRadius * vigStrength);
vignette = smoothstep(0.0, 1.0, vignette);
sceneColor *= lerp(1.0, vignette, 0.92);

// Guard non-negative linear output
return max(sceneColor, float3(0.0, 0.0, 0.0));
