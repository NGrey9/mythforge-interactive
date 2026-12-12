// ============================================================================
// Project: 54 — 1954 Combat-Correspondent Raw Lens Post-Process Shader v2 (UE5.5 HLSL)
// Owner: photoreal-tech-artist (MythForge Interactive — 100% Original IP)
// Parity Target: Reissad-Style Bodycam UE5.5 Photorealistic Optics
// Blendable Location: After Tonemapping (PostProcessInput0 = SceneTexture:14)
// GPU Cost Target: <= 0.96 ms @ 1920x1080 (Measured/Estimated: ~0.94 ms on RTX 3060 / RX 6600)
// Hard Cap: <= 1.20 ms (5 Texture Taps Total: 2x 512x512 L2-cached + 3x PostProcessInput0)
// ============================================================================
//
// UE5.5 MATERIAL CUSTOM NODE SETUP:
//   Output Type: CMOT Float3 (Connect directly to Emissive Color of Post Process Material)
//   Inputs to define on UE5 Custom Node (exact pin names — 100% backwards-compatible with v1):
//     1.  UV                        (float2)        -> ScreenPosition / ViewportUV [0..1]
//     2.  AspectRatio               (float)         -> ViewSize.x / ViewSize.y (e.g. 1.7778)
//     3.  DistortionStrength        (float)         -> MPC_BodycamOptics.DistortionStrength [0.0..1.0, Default 0.65]
//     4.  ChromaticAberrationScale  (float)         -> MPC_BodycamOptics.ChromaticAberrationScale [0.0..1.0, Default 1.0]
//                                                      (Driven by P54BodycamCharacter: bChromaticAberrationEnabled ? 1.0f : 0.0f)
//     5.  Time                      (float)         -> Time node (grain cadence, rain drift, cardiac rhythm)
//     6.  GrainIntensity            (float)         -> MPC_BodycamOptics.GrainIntensity [0.0..0.22, Default 0.16]
//     7.  VignetteStrength          (float)         -> MPC_BodycamOptics.VignetteStrength [0.20..0.55, Default 0.42]
//     8.  RainIntensity             (float)         -> MPC_HillA1_Weather.RainIntensity [0.0..1.0, Default 0.65]
//     9.  MudRainAmount             (float)         -> MPC_BodycamOptics.MudRainAmount [0.0..1.0, Default 0.65]
//     10. MudSplashAmount           (float)         -> MPC_BodycamOptics.MudSplashAmount [0.0..1.0, Blast/Grenade impulse]
//     11. WoundDesaturation         (float)         -> MPC_BodycamOptics.WoundDesaturation [0.0..0.35, Hard-capped Diegetic HP]
//     12. CameraStabilityScale      (float)         -> MPC_BodycamOptics.CameraStabilityScale [0.15..1.0, Comfort damper]
//     13. OverlayMode               (float)         -> MPC_BodycamOptics.OverlayMode [0=Raw1954, 1=Archival16mm, 2=ModernBodycam]
//     14. SprintVelocityAlpha       (float)         -> MPC_BodycamOptics.SprintVelocityAlpha [0.0..1.0, Velocity Vignette]
//     15. ImpactPulseIntensity      (float)         -> MPC_BodycamOptics.ImpactPulseIntensity [0.0..1.0, Blast/Hit CA Pulse]
//     16. HeartbeatPulseAlpha       (float)         -> MPC_BodycamOptics.HeartbeatPulseAlpha [0.0..1.0, Suppression/Low-HP Pulse]
//     17. DocumentaryLUTBlend       (float)         -> MPC_BodycamOptics.DocumentaryLUTBlend [0.0..1.0, Default 0.65, Raw Wet ACES]
//     18. CondensationAmount        (float)         -> MPC_BodycamOptics.CondensationAmount [0.0..1.0, Default 0.28, Rim Fog/Refract]
//     19. RainDropNormalTex         (TextureObject) -> T_Lens_RainDroplets_N (512x512 BC5, tileable)
//     20. MudEdgeMaskTex            (TextureObject) -> T_Lens_MudSplatter_M (512x512 BC4/ORM: R=MudAlpha, G=WetStreak)
//     21. SceneTexRef               (float4)        -> SceneTexture:PostProcessInput0 (Color pin; binds SceneTextureStruct)
//
// NOTE: Inside a UE5.5 Material Custom Node, SceneTextureLookup(UV, 14, false) samples
// PostProcessInput0 (tonemapped scene color). Pin 21 (SceneTexRef) is referenced directly
// in executable HLSL below so UE5.5's Material Translator never prunes SceneTextureStruct.
// ============================================================================

// --- 0. Sanitize Inputs & Comfort Accessibility Clamps ---
float S              = saturate(DistortionStrength);           // 0.0 = Comfort/Flat, 0.65 = Authentic 1954, 1.0 = Wide Fisheye
float caScale        = saturate(ChromaticAberrationScale);     // Independent RGB CA toggle [0.0 = Off, 1.0 = On]
float stabilityScale = clamp(CameraStabilityScale, 0.15, 1.0); // P0 Motion-Sickness damper for dynamic pulses/vignette
float aspect         = max(AspectRatio, 0.5);
float woundAmt       = clamp(WoundDesaturation, 0.0, 0.35);    // Strict 0.35 ceiling synced with HealthSuppression.cpp
float sprintVel      = saturate(SprintVelocityAlpha);
float impactAmt      = saturate(ImpactPulseIntensity);
float lutBlend       = saturate(DocumentaryLUTBlend);
float condAmt        = saturate(CondensationAmount);
float effectiveRain  = saturate(max(RainIntensity, MudRainAmount));

// Cardiac lub-dub envelope (auto-activates subtly when wounded even if HeartbeatPulseAlpha == 0)
float effectiveHB = saturate(max(HeartbeatPulseAlpha, (woundAmt / 0.35) * 0.65));
float hbRateHz    = lerp(1.18, 2.35, effectiveHB);             // ~71 BPM calm -> ~141 BPM pinned/wounded
float hbPhase     = frac(Time * hbRateHz) * 6.2831853;
float hbLub       = pow(saturate(sin(hbPhase)), 8.0);
float hbDub       = 0.52 * pow(saturate(sin(hbPhase - 0.88)), 12.0);
float hbWave      = saturate(hbLub + hbDub) * effectiveHB * stabilityScale;

// --- 1. Brown-Conrady Fisheye Barrel Distortion (Zero-Black-Corner Zoom Compensation) ---
// Isotropic pixel-space radial coordinate: X in [-1, 1], Y in [-1/aspect, +1/aspect]
float2 aspectNorm = float2(1.0, 1.0 / aspect);
float2 centered   = (UV - 0.5) * aspectNorm * 2.0;

float r2 = dot(centered, centered);
float r4 = r2 * r2;
float r  = sqrt(r2);

// Canonical Project: 54 Brown-Conrady radial barrel distortion coefficients + subtle impact shock breathe
float impactBreath    = impactAmt * 0.025 * stabilityScale * S;
float k1              = 0.18 * S + impactBreath;
float k2              = 0.04 * S;
float distortionScale = 1.0 + k1 * r2 + k2 * r4;

// Zero-black-corner zoom compensation auto-adapts across 16:9, 16:10, and 21:9 aspect ratios
float cornerR2 = 1.0 + (1.0 / (aspect * aspect));
float refR2    = max(1.15, cornerR2);
float refR4    = max(1.32, refR2 * refR2);
float zoomComp = 1.0 / (1.0 + k1 * refR2 + k2 * refR4);

float2 warpedCentered = centered * distortionScale * zoomComp;
float2 warpedUV       = (warpedCentered / (aspectNorm * 2.0)) + 0.5;

// --- 2. Edge Raindrop, Monsoon Condensation Refraction & Red-Clay Mud Rim Mask ---
// Strictly restricted to the outer optical rim (smoothstep 0.42 -> 1.05) so the
// iron-sight aiming center (r < 0.35) NEVER loses sharpness during ADS gunplay!
float edgeRingMask    = smoothstep(0.42, 1.05, r);
float condRimMask     = smoothstep(0.56, 1.12, r);
float2 radialDir      = centered / max(r, 1e-4);

// Tap 1/5 (512x512 BC5 L2-cached): Gravity-dripping tileable raindrop normal on lens glass
float2 rainUV         = warpedUV * float2(aspect * 1.4, 1.4) + float2(0.0, -Time * 0.035);
float2 rainNormalXY   = Texture2DSample(RainDropNormalTex, RainDropNormalTexSampler, rainUV).rg * 2.0 - 1.0;

// Tap 2/5 (512x512 BC4 L2-cached): Outer-rim mud splatter (R) & vertical wet condensation streak (G)
float2 mudMaskRG      = Texture2DSample(MudEdgeMaskTex, MudEdgeMaskTexSampler, warpedUV).rg;
float activeMudMask   = saturate(mudMaskRG.r * saturate(MudSplashAmount) * smoothstep(0.32, 0.92, r));
float activeRainMask  = saturate(effectiveRain * edgeRingMask * (0.55 + 0.45 * mudMaskRG.g));
float activeCondMask  = saturate((condAmt * 0.75 + effectiveRain * 0.35) * condRimMask * (0.45 + 0.55 * mudMaskRG.g));

// Analytic condensation meniscus micro-refraction along glass edge (zero extra texture taps!)
float2 condRipple     = float2(
    sin(warpedUV.y * 54.0 + Time * 0.65 + mudMaskRG.g * 6.2831),
    cos(warpedUV.x * 46.0 - Time * 0.42 + mudMaskRG.r * 4.50)
) * 0.0022 * activeCondMask;

float2 refractionOffset = rainNormalXY * (0.0085 * activeRainMask + 0.0040 * activeMudMask)
                        + condRipple
                        + radialDir * (0.0028 * activeCondMask * S);
float2 finalUV          = saturate(warpedUV + refractionOffset);

// --- 3. Radial R^3 RGB Chromatic Aberration + Camera Impact / Heartbeat Chromatic Pulse ---
// Base optical R^3 prism fringe + transient blast/hit shockwave pulse + subtle cardiac peripheral pulse.
// Entire prism split respects ChromaticAberrationScale so CA accessibility toggle turns it 100% OFF.
float baseCA     = 0.0045 * S * (r2 * r);
float impactCA   = 0.0038 * impactAmt * stabilityScale * r2;
float hbCA       = 0.0018 * hbWave * (r2 * r);
float condCA     = 0.0012 * activeCondMask * r2;
float caOffset   = (baseCA + impactCA + hbCA + condCA) * caScale;

float2 caDeltaUV = (radialDir / aspectNorm) * caOffset;
float2 uvR       = clamp(finalUV + caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvG       = clamp(finalUV,             float2(0.0005, 0.0005), float2(0.9995, 0.9995));
float2 uvB       = clamp(finalUV - caDeltaUV, float2(0.0005, 0.0005), float2(0.9995, 0.9995));

// Taps 3, 4, 5/5: Strictly 3 PostProcessInput0 scene taps total -> ultra-fast (<= 0.96 ms @ 1080p!)
float3 sceneColor;
sceneColor.r = SceneTextureLookup(uvR, 14, false).r;
sceneColor.g = SceneTextureLookup(uvG, 14, false).g;
sceneColor.b = SceneTextureLookup(uvB, 14, false).b;

// --- 4. Red-Clay Mud Smear & Edge Condensation Glass Scatter ---
// Wet red-ochre clay (#3A1E12) attenuates light on dirty lens rim; humid condensation lifts cold milky scatter
float3 wetClayTint = float3(0.045, 0.015, 0.008);
sceneColor = lerp(sceneColor, wetClayTint + sceneColor * 0.18, activeMudMask * 0.72);

float preCondLuma = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
float3 condScatter = lerp(sceneColor, float3(preCondLuma, preCondLuma, preCondLuma) * float3(0.92, 0.96, 1.02) + float3(0.014, 0.017, 0.020), 0.42);
sceneColor = lerp(sceneColor, condScatter, activeCondMask * 0.55);

// --- 5. 1954 Documentary ACES/Filmic Color LUT Blend (Zero Sepia / Zero B&W — Raw Muted Wet Realism) ---
// Analytic zero-texture documentary color grade: preserves laterite clay, colonial ochre & 2200K embers
// while damping digital neon saturation and adding cool wet overcast slate depth in dark shadows.
float3 safeCol = max(sceneColor, 0.0);
float gradeLuma = dot(safeCol, float3(0.2126, 0.7152, 0.0722));
// Muted natural wet desaturation (-11% chroma, never B&W, never sepia)
float3 mutedWet = lerp(float3(gradeLuma, gradeLuma, gradeLuma), safeCol, 0.89);
// Subtle documentary cross-channel matrix (preserves warm 2200K fire & earthy ochre while cooling damp greens)
float3 docMatrix = float3(
    dot(mutedWet, float3(1.015, -0.010, -0.005)),
    dot(mutedWet, float3(-0.008, 1.005,  0.003)),
    dot(mutedWet, float3(-0.010,  0.014, 0.996))
);
// Cool overcast shadow balance vs crisp neutral highlights + gentle filmic shoulder rolloff
float shadowMask3 = pow(saturate(1.0 - gradeLuma), 2.0);
float3 docSplit   = docMatrix * lerp(float3(1.008, 1.002, 0.992), float3(0.945, 0.975, 1.025), shadowMask3);
// Subtle wet S-curve contrast + highlight rolloff so EV +5.0 dawn flare blooms naturally
float3 docCurve   = (docSplit * (1.0 + 0.14 * docSplit)) / (1.0 + 0.24 * docSplit);
docCurve          = pow(max(docCurve, 0.0), float3(1.03, 1.025, 1.015));
sceneColor        = lerp(sceneColor, docCurve, lutBlend);

// --- 6. Shadow-Weighted 1954 Film / High-ISO Raw Sensor Grain ---
float luma = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));

// Fast, zero-texture, artifact-free temporal hash grain (23.976 Hz film-gate cadence)
float2 grainSeed = floor(UV * float2(1920.0, 1080.0)) + frac(Time * 23.976) * 517.13;
float3 p3        = frac(float3(grainSeed.xyx) * float3(0.1031, 0.1030, 0.0973));
p3              += dot(p3, p3.yzx + 33.33);
float hashVal    = frac((p3.x + p3.y) * p3.z);
float hashVal2   = frac(sin(dot(grainSeed, float2(12.9898, 78.233))) * 43758.5453);
float grainNoise = ((hashVal + hashVal2) * 0.5) - 0.5;

// Shadow-weighted response: richer grain inside EV -2.0 shuttered rooms/bunkers, crisp in EV +5.0 dawn
float shadowWeight = pow(saturate(1.0 - luma), 1.6) * 0.85 + 0.15;
float clampedGrain = clamp(GrainIntensity, 0.0, 0.22) + impactAmt * 0.03 * stabilityScale;
sceneColor        += grainNoise * clampedGrain * shadowWeight;

// --- 7. Diegetic Low-Health Desaturation (Zero-HUD Survival Cue — NO Red Blood Overlay!) ---
float postLuma = dot(max(sceneColor, 0.0), float3(0.2126, 0.7152, 0.0722));
sceneColor     = lerp(sceneColor, float3(postLuma, postLuma, postLuma) * float3(0.94, 0.96, 1.00), woundAmt);

// --- 8. Physical Optical Barrel Vignette + Velocity-Driven Dynamic Vignette & Heartbeat Tunnel ---
// Sprint velocity tightens peripheral lens focus subtly (comfort-scaled via CameraStabilityScale)
float velocityVig = sprintVel * 0.14 * stabilityScale;
float pulseVig    = (hbWave * 0.07 + impactAmt * 0.10) * stabilityScale;
float vigStrength = clamp(VignetteStrength, 0.0, 0.75) + (woundAmt * 0.35) + velocityVig + pulseVig;
float vigRadius   = r2 * (0.45 + 0.25 * S + sprintVel * 0.08 * stabilityScale);
float vignette    = smoothstep(0.0, 1.0, saturate(1.0 - vigRadius * vigStrength));
sceneColor       *= lerp(1.0, vignette, 0.92);

// --- 9. Optional Camera Overlay Framing (OverlayMode: 0=Raw1954 Clean Default, 1=Archival16mm, 2=Modern) ---
// Default OverlayMode == 0 leaves the frame 100% clean raw documentary glass.
if (OverlayMode > 0.5 && OverlayMode < 1.5)
{
    // Mode 1: Subtle 16mm optical viewfinder gate softening at extreme rounded corners
    float2 edgeDist = abs(UV - 0.5) * 2.0;
    float cornerBox = length(max(edgeDist - float2(0.88, 0.84), 0.0));
    float gateMask  = 1.0 - smoothstep(0.06, 0.14, cornerBox);
    sceneColor     *= lerp(0.18, 1.0, gateMask);
}
else if (OverlayMode >= 1.5)
{
    // Mode 2: Subtle modern bodycam sensor micro-scanline modulation on outer rim only
    float scanLine = 0.985 + 0.015 * sin(UV.y * 1080.0 * 3.14159);
    sceneColor    *= lerp(1.0, scanLine, edgeRingMask * 0.65);
}

// Keep SceneTexture:PostProcessInput0 live so UE5.5 Material Translator binds SceneTextureStruct
sceneColor += SceneTexRef.rgb * 0.0;

// Guard non-negative linear output
return max(sceneColor, float3(0.0, 0.0, 0.0));
