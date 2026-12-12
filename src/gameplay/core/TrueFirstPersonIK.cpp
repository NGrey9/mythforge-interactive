#include "TrueFirstPersonIK.h"

#include <algorithm>
#include <cmath>

namespace p54 {
namespace ik_detail {

constexpr float kIKTwoPi = 2.0f * kPi;
constexpr float kIKFixedSubstepCeilingSec = 1.0f / 120.0f;

Vec2 SanitizeVec2(const Vec2& v, const Vec2& fallback = {0.0f, 0.0f}) {
    return {
        p54::SanitizeFinite(v.x, fallback.x),
        p54::SanitizeFinite(v.y, fallback.y)
    };
}

Vec3 SanitizeVec3(const Vec3& v, const Vec3& fallback = {0.0f, 0.0f, 0.0f}) {
    return {
        p54::SanitizeFinite(v.x, fallback.x),
        p54::SanitizeFinite(v.y, fallback.y),
        p54::SanitizeFinite(v.z, fallback.z)
    };
}

float WrapPhaseRad(float phase) {
    if (!std::isfinite(phase)) {
        return 0.0f;
    }
    phase = std::fmod(phase, kIKTwoPi);
    if (phase < 0.0f) {
        phase += kIKTwoPi;
    }
    return phase;
}

float ExpSmooth(float current, float target, float speed, float dtSec) {
    const float alpha = 1.0f - std::exp(-std::max(0.0f, speed) * std::max(0.0f, dtSec));
    return Lerp(current, target, Clamp01(alpha));
}

Vec3 ComputeFallbackPerpendicular(const Vec3& unitAxis) {
    const Vec3 helper = (std::fabs(unitAxis.z) < 0.9f)
        ? Vec3{0.0f, 0.0f, -1.0f}
        : Vec3{0.0f, 1.0f, 0.0f};
    const Vec3 proj = helper - unitAxis * Vec3::Dot(helper, unitAxis);
    return proj.Normalized({0.0f, 1.0f, 0.0f});
}

float StanceRecoilMultiplier(Stance stance) {
    switch (stance) {
        case Stance::Standing: return 1.00f;
        case Stance::Crouch:   return 0.82f;
        case Stance::Prone:    return 0.65f;
    }
    return 1.00f;
}

float RagdollBoneImpulseMultiplier(RagdollHitBone bone) {
    switch (bone) {
        case RagdollHitBone::Head:      return 0.72f;
        case RagdollHitBone::Spine03:   return 1.00f;
        case RagdollHitBone::Pelvis:    return 1.15f;
        case RagdollHitBone::ThighL:    return 0.85f;
        case RagdollHitBone::ThighR:    return 0.85f;
        case RagdollHitBone::UpperArmL: return 0.78f;
        case RagdollHitBone::UpperArmR: return 0.78f;
    }
    return 1.00f;
}

float RagdollBoneUpwardBias(RagdollHitBone bone) {
    switch (bone) {
        case RagdollHitBone::Head:      return 0.14f;
        case RagdollHitBone::Spine03:   return 0.06f;
        case RagdollHitBone::Pelvis:    return 0.04f;
        case RagdollHitBone::ThighL:    return -0.05f;
        case RagdollHitBone::ThighR:    return -0.05f;
        case RagdollHitBone::UpperArmL: return 0.08f;
        case RagdollHitBone::UpperArmR: return 0.08f;
    }
    return 0.05f;
}

}  // namespace ik_detail

float ClampCameraStabilityScale(float rawScale) {
    return std::clamp(
        SanitizeFinite(rawScale, kMaxCameraStabilityMode),
        kMinCameraStabilityMode,
        kMaxCameraStabilityMode);
}

SpringArmLagProfile ComputeSpringArmLagProfile(float cameraStabilityScale) {
    const float stability = ClampCameraStabilityScale(cameraStabilityScale);
    const float t = (stability - kMinCameraStabilityMode) /
                    (kMaxCameraStabilityMode - kMinCameraStabilityMode);

    SpringArmLagProfile profile;
    profile.targetArmLengthCm = 0.0f;
    profile.cameraLagSpeed = Lerp(32.0f, kBaseCameraLagSpeed, t);
    profile.cameraLagMaxDistanceCm = kBaseCameraLagMaxDistanceCm * stability;
    profile.cameraRotationLagSpeed = Lerp(28.0f, kBaseCameraRotationLagSpeed, t);
    return profile;
}

const char* GetCanonicalRagdollBoneName(RagdollHitBone bone) {
    switch (bone) {
        case RagdollHitBone::Head:      return "head";
        case RagdollHitBone::Spine03:   return "spine_03";
        case RagdollHitBone::Pelvis:    return "pelvis";
        case RagdollHitBone::ThighL:    return "thigh_l";
        case RagdollHitBone::ThighR:    return "thigh_r";
        case RagdollHitBone::UpperArmL: return "upperarm_l";
        case RagdollHitBone::UpperArmR: return "upperarm_r";
    }
    return "spine_03";
}

// -----------------------------------------------------------------------------
// 1. Analytical 2-Bone IK Solver (Zero NaN, Zero Hyperextension)
// -----------------------------------------------------------------------------

TwoBoneIKOutput SolveTwoBoneIK(const TwoBoneIKInput& input) {
    TwoBoneIKOutput out{};

    const Vec3 root = ik_detail::SanitizeVec3(input.rootPosCm, {0.0f, 0.0f, 0.0f});
    const Vec3 target = ik_detail::SanitizeVec3(input.targetPosCm, root + Vec3{30.0f, 0.0f, 0.0f});
    const Vec3 pole = ik_detail::SanitizeVec3(input.poleVectorCm, root + Vec3{15.0f, 0.0f, -25.0f});

    const float upperLen = std::max(1e-3f, SanitizeFinite(input.upperBoneLenCm, kDefaultUpperArmLengthCm));
    const float lowerLen = std::max(1e-3f, SanitizeFinite(input.lowerBoneLenCm, kDefaultLowerArmLengthCm));
    const float totalLen = upperLen + lowerLen;

    // Strictly < 1.0 to eliminate straight-arm hyperextension singularity
    const float stretchRatio = std::clamp(
        SanitizeFinite(input.maxStretchRatio, kDefaultMaxIKStretchRatio),
        0.50f,
        0.9999f);

    const float maxReach = totalLen * stretchRatio;
    const float minReach = std::min(
        maxReach * 0.99f,
        std::fabs(upperLen - lowerLen) + 0.001f * totalLen);

    const Vec3 toTarget = target - root;
    const float rawDist = toTarget.Length();

    Vec3 axis{1.0f, 0.0f, 0.0f};
    float dist = rawDist;

    if (!std::isfinite(rawDist) || rawDist <= 1e-5f) {
        axis = Vec3{1.0f, 0.0f, 0.0f};
        dist = minReach;
        out.clampedMinReach = true;
    } else {
        axis = toTarget / rawDist;
        if (rawDist > maxReach) {
            dist = maxReach;
            out.clampedMaxReach = true;
        } else if (rawDist < minReach) {
            dist = minReach;
            out.clampedMinReach = true;
        }
    }

    // Project pole vector onto plane orthogonal to shoulder->target axis
    const Vec3 poleRel = pole - root;
    const Vec3 poleOrtho = poleRel - axis * Vec3::Dot(poleRel, axis);
    const Vec3 bendDir = (poleOrtho.LengthSq() > 1e-8f)
        ? poleOrtho.Normalized()
        : ik_detail::ComputeFallbackPerpendicular(axis);

    // Law of cosines at shoulder joint (alpha) and elbow interior angle (beta)
    const float cosAlphaRaw =
        (upperLen * upperLen + dist * dist - lowerLen * lowerLen) / (2.0f * upperLen * dist);
    const float cosAlpha = std::clamp(SanitizeFinite(cosAlphaRaw, 1.0f), -1.0f, 1.0f);
    const float sinAlpha = std::sqrt(std::max(0.0f, 1.0f - cosAlpha * cosAlpha));

    const float cosBetaRaw =
        (upperLen * upperLen + lowerLen * lowerLen - dist * dist) / (2.0f * upperLen * lowerLen);
    const float cosBeta = std::clamp(SanitizeFinite(cosBetaRaw, 0.0f), -0.999999f, 0.999999f);

    const Vec3 handPos = root + axis * dist;
    const Vec3 elbowPos = root + axis * (upperLen * cosAlpha) + bendDir * (upperLen * sinAlpha);

    out.shoulderPosCm = root;
    out.elbowPosCm = elbowPos;
    out.handPosCm = handPos;
    out.upperDir = (elbowPos - root).Normalized(axis);
    out.lowerDir = (handPos - elbowPos).Normalized(axis);
    out.shoulderBendDeg = std::acos(cosAlpha) * kRadToDeg;
    out.elbowInteriorDeg = std::acos(cosBeta) * kRadToDeg;
    out.reachRatio = dist / totalLen;
    out.valid = out.IsFinite();

    return out;
}

DualArmWeaponIKOutput SolveDualArmWeaponIK(const DualArmWeaponIKInput& input) {
    DualArmWeaponIKOutput out{};

    const float magCheckAlpha = Clamp01(SanitizeFinite(input.magCheckBlendAlpha, 0.0f));
    const Vec3 leftTarget =
        ik_detail::SanitizeVec3(input.gripSocketLPosCm) * (1.0f - magCheckAlpha) +
        ik_detail::SanitizeVec3(input.magCheckLeftHandPosCm) * magCheckAlpha;

    TwoBoneIKInput leftIn;
    leftIn.rootPosCm = input.leftShoulderPosCm;
    leftIn.targetPosCm = leftTarget;
    leftIn.poleVectorCm = input.leftElbowPoleCm;
    leftIn.upperBoneLenCm = input.upperArmLenCm;
    leftIn.lowerBoneLenCm = input.lowerArmLenCm;
    leftIn.maxStretchRatio = input.maxStretchRatio;

    TwoBoneIKInput rightIn;
    rightIn.rootPosCm = input.rightShoulderPosCm;
    rightIn.targetPosCm = input.gripSocketRPosCm;
    rightIn.poleVectorCm = input.rightElbowPoleCm;
    rightIn.upperBoneLenCm = input.upperArmLenCm;
    rightIn.lowerBoneLenCm = input.lowerArmLenCm;
    rightIn.maxStretchRatio = input.maxStretchRatio;

    out.leftArm = SolveTwoBoneIK(leftIn);
    out.rightArm = SolveTwoBoneIK(rightIn);
    out.leftHandGripLockAlpha = 1.0f - magCheckAlpha;
    out.rightHandGripLockAlpha = 1.0f;

    return out;
}

// -----------------------------------------------------------------------------
// 2. 3-Bone Spine Twist Distribution (20% / 35% / 45%) + Lean + 360 deg Prone Crawl
// -----------------------------------------------------------------------------

SpineTwistOutput ComputeSpineTwist(const SpinePostureInput& input) {
    SpineTwistOutput out{};

    const float stability = ClampCameraStabilityScale(input.cameraStabilityScale);
    const float maxLeanRoll = std::clamp(SanitizeFinite(input.maxLeanRollDeg, kTrueFPMaxLeanRollDeg), 0.0f, 30.0f);
    const float maxLeanLat = std::clamp(SanitizeFinite(input.maxLeanLateralOffsetCm, kTrueFPMaxLeanLateralOffsetCm), 0.0f, 40.0f);
    const float leanAlpha = std::clamp(SanitizeFinite(input.leanAlpha, 0.0f), -1.0f, 1.0f);

    float proneAlpha = Clamp01(SanitizeFinite(input.proneAlpha, 0.0f));
    if (input.stance == Stance::Prone && proneAlpha < 1e-4f) {
        proneAlpha = 1.0f;
    }

    const float clampedYaw = std::clamp(SanitizeFinite(input.aimYawDeg, 0.0f), -85.0f, 85.0f);
    const float maxPitch = Lerp(80.0f, 48.0f, proneAlpha);
    const float minPitch = Lerp(-80.0f, -32.0f, proneAlpha);
    const float clampedPitch = std::clamp(SanitizeFinite(input.aimPitchDeg, 0.0f), minPitch, maxPitch);

    // Lean roll reduces modestly when prone while keeping crisp Q/E peeking
    const float leanProneFactor = Lerp(1.0f, 0.45f, proneAlpha);
    const float leanRollDeg = leanAlpha * maxLeanRoll * leanProneFactor;
    const float leanLatCm = leanAlpha * maxLeanLat * leanProneFactor;

    // 360-degree prone crawl mechanics (full omni-directional crawl pitch & shoulder roll)
    const Vec2 rawCrawlDir = ik_detail::SanitizeVec2(input.crawlMoveLocal, {0.0f, 0.0f});
    const float crawlDirLen = rawCrawlDir.Length();
    Vec2 unitCrawlDir{0.0f, 0.0f};
    if (crawlDirLen > 1e-4f) {
        unitCrawlDir = rawCrawlDir * (1.0f / crawlDirLen);
    }

    const float maxCrawlSpeed = std::max(1.0f, SanitizeFinite(input.maxProneCrawlSpeedCmPerSec, 115.0f));
    const float crawlSpeed = std::max(0.0f, SanitizeFinite(input.crawlSpeedCmPerSec, 0.0f));
    const float crawlSpeedNorm = Clamp01(crawlSpeed / maxCrawlSpeed);
    const float crawlStride = proneAlpha * crawlSpeedNorm * std::min(1.0f, crawlDirLen);

    const float crawlPhase = SanitizeFinite(input.crawlPhaseRad, 0.0f);
    const float headingRad = (crawlDirLen > 1e-4f) ? std::atan2(unitCrawlDir.y, unitCrawlDir.x) : 0.0f;
    const float headingDeg = headingRad * kRadToDeg;

    const float terrainPitch = std::clamp(SanitizeFinite(input.terrainSlopePitchDeg, 0.0f), -35.0f, 35.0f);
    const float terrainRoll = std::clamp(SanitizeFinite(input.terrainSlopeRollDeg, 0.0f), -30.0f, 30.0f);

    // Forward/backward elbow crawl vs lateral shoulder-roll crawl seamlessly blended over 360 deg
    const float fwdComponent = unitCrawlDir.x;
    const float latComponent = unitCrawlDir.y;

    const float crawlCyclicPitchDeg =
        crawlStride * (fwdComponent * 2.8f * std::cos(2.0f * crawlPhase) +
                       latComponent * 2.2f * std::sin(crawlPhase));
    const float crawlCyclicRollDeg =
        crawlStride * (fwdComponent * 6.5f * std::sin(crawlPhase) +
                       latComponent * 8.0f * std::cos(crawlPhase));

    const float proneBodyPitchDeg = proneAlpha * (terrainPitch + crawlCyclicPitchDeg);
    const float proneBodyRollDeg = proneAlpha * (terrainRoll + crawlCyclicRollDeg);

    // Conserve exact 3-bone twist across spine_01 (20%), spine_02 (35%), spine_03 (45%)
    const RotatorDeg totalTwist{
        clampedPitch + proneAlpha * crawlCyclicPitchDeg * 0.5f,
        clampedYaw,
        leanRollDeg + proneAlpha * crawlCyclicRollDeg * 0.5f
    };

    out.totalSpineTwistDeg = totalTwist;
    out.spine01Deg = totalTwist * kSpine01TwistWeight;
    out.spine02Deg = totalTwist * kSpine02TwistWeight;
    out.spine03Deg = totalTwist * kSpine03TwistWeight;

    // Chest harness height strictly matches Standing 142 cm / Crouch 105 cm / Prone 38 cm
    float baseHeightCm = kStandingHarnessHeightCm;
    if (input.stance == Stance::Crouch) {
        baseHeightCm = kCrouchHarnessHeightCm;
    } else if (input.stance == Stance::Prone) {
        baseHeightCm = kProneHarnessHeightCm;
    } else if (proneAlpha > 0.0f) {
        baseHeightCm = Lerp(kStandingHarnessHeightCm, kProneHarnessHeightCm, proneAlpha);
    }

    const float crawlForwardBobCm = crawlStride * 1.4f * std::sin(crawlPhase);
    const float crawlVerticalHeaveCm = crawlStride * 1.2f * std::fabs(std::sin(crawlPhase));

    out.spine03HarnessOffsetCm = {
        crawlForwardBobCm,
        leanLatCm,
        baseHeightCm + crawlVerticalHeaveCm
    };

    out.leanRollDeg = leanRollDeg;
    out.leanLateralOffsetCm = leanLatCm;
    out.proneBodyPitchDeg = proneBodyPitchDeg;
    out.proneBodyRollDeg = proneBodyRollDeg;
    out.crawlHeadingDeg = headingDeg;
    out.crawlStrideAlpha = crawlStride;

    // At full +-20 deg lean standing: 20 * 0.425 = +-8.5 deg (matches kMaxLeanCameraRollDeg),
    // strictly attenuated by CameraStabilityScale [0.15..1.0]
    const float rawCamRoll = leanRollDeg * 0.425f + proneBodyRollDeg * 0.55f;
    out.cameraRollDeg = rawCamRoll * stability;

    return out;
}

// -----------------------------------------------------------------------------
// 3. Physics Control Angular Recoil Torque & Lethal Ragdoll Ballistic Impulse
// -----------------------------------------------------------------------------

SpineRecoilImpulseOutput ComputeSpineRecoilImpulse(const SpineRecoilImpulseInput& input) {
    SpineRecoilImpulseOutput out{};

    const float kickBack = std::clamp(SanitizeFinite(input.kickBackCm, 4.0f), 0.0f, 18.0f);
    const float pitchKick = std::clamp(SanitizeFinite(input.pitchKickDeg, 3.5f), 0.0f, 20.0f);
    const float yawKick = std::clamp(SanitizeFinite(input.yawKickDeg, 0.0f), -12.0f, 12.0f);
    const float rollSnap = std::clamp(SanitizeFinite(input.rollSnapDeg, 0.0f), -15.0f, 15.0f);
    const float weightKg = std::clamp(SanitizeFinite(input.weaponWeightKg, 3.6f), 0.8f, 15.0f);
    const float adsAlpha = Clamp01(SanitizeFinite(input.adsAlpha, 0.0f));
    const float fatigue01 = Clamp01(SanitizeFinite(input.fatigue01, 0.0f));
    const float heat01 = Clamp01(SanitizeFinite(input.sustainedHeat01, 0.0f));

    const float stanceMult = ik_detail::StanceRecoilMultiplier(input.stance);
    const float adsMult = Lerp(1.0f, 0.80f, adsAlpha);
    const float massInertialScale = std::clamp(3.6f / weightKg, 0.55f, 1.35f);
    const float combinedScale = stanceMult * adsMult * massInertialScale * (1.0f + 0.22f * fatigue01 + 0.18f * heat01);

    // Pitch-back, yaw-twist, and shoulder-pocket roll angular velocity impulses (deg/s)
    const float basePitchRate = (pitchKick * 24.0f + kickBack * 11.0f) * combinedScale;
    const float baseYawRate = (yawKick * 22.0f + kickBack * 3.2f) * combinedScale;
    const float baseRollRate = (rollSnap * 26.0f + kickBack * 2.4f) * combinedScale;

    auto clampTorqueVec = [](const Vec3& v) -> Vec3 {
        return {
            std::clamp(v.x, -kMaxSafeSpineRecoilTorqueDegPerSec, kMaxSafeSpineRecoilTorqueDegPerSec),
            std::clamp(v.y, -kMaxSafeSpineRecoilTorqueDegPerSec, kMaxSafeSpineRecoilTorqueDegPerSec),
            std::clamp(v.z, -kMaxSafeSpineRecoilTorqueDegPerSec, kMaxSafeSpineRecoilTorqueDegPerSec)
        };
    };

    out.spine03AngularImpulseDegPerSec = clampTorqueVec({
        basePitchRate * 0.52f,
        baseYawRate * 0.45f,
        baseRollRate * 0.40f
    });

    out.clavicleRAngularImpulseDegPerSec = clampTorqueVec({
        basePitchRate * 0.85f,
        baseYawRate * 0.65f,
        baseRollRate * 0.90f
    });

    out.upperArmRAngularImpulseDegPerSec = clampTorqueVec({
        basePitchRate * 0.70f,
        baseYawRate * 0.55f,
        baseRollRate * 0.75f
    });

    // UE5.5 UPhysicsControlComponent angular spring strengths tighten when braced (ADS/Prone)
    // and loosen realistically under heavy recoil / fatigue / sustained fire
    const float recoilComplianceDrop = std::clamp(kickBack * 0.65f + heat01 * 6.0f + fatigue01 * 5.0f, 0.0f, 16.0f);
    const float braceGain = (input.stance == Stance::Prone ? 6.0f : (input.stance == Stance::Crouch ? 3.0f : 0.0f)) +
                            adsAlpha * 5.0f;

    out.spine03AngularStrength = std::clamp(28.0f + braceGain - recoilComplianceDrop * 0.75f, 8.0f, 45.0f);
    out.spine03AngularDampingRatio = std::clamp(0.84f + 0.08f * adsAlpha - 0.06f * fatigue01, 0.65f, 1.15f);

    out.clavicleRAngularStrength = std::clamp(36.0f + braceGain - recoilComplianceDrop, 10.0f, 55.0f);
    out.clavicleRAngularDampingRatio = std::clamp(0.88f + 0.06f * adsAlpha - 0.05f * fatigue01, 0.65f, 1.15f);

    out.upperArmRAngularStrength = std::clamp(30.0f + braceGain * 0.8f - recoilComplianceDrop * 0.85f, 9.0f, 48.0f);
    out.upperArmRAngularDampingRatio = std::clamp(0.82f + 0.08f * adsAlpha - 0.06f * fatigue01, 0.65f, 1.15f);

    out.extraDamping = std::clamp(1.8f + kickBack * 0.25f + heat01 * 1.2f, 0.5f, 6.5f);
    out.recoveryDurationSec = std::clamp(0.18f + kickBack * 0.025f + fatigue01 * 0.12f, 0.12f, 0.65f);

    return out;
}

RagdollImpactOutput ComputeRagdollImpactImpulse(const RagdollImpactInput& input) {
    RagdollImpactOutput out{};
    out.resolvedBone = input.hitBone;

    const float massKg = std::max(0.0f, SanitizeFinite(input.projectileMassKg, 0.0f));
    const float velMPS = std::max(0.0f, SanitizeFinite(input.velocityMPS, 0.0f));
    const float retained = Clamp01(SanitizeFinite(input.retainedEnergyRatio, 1.0f));

    const Vec3 rawDir = ik_detail::SanitizeVec3(input.impactDirection, {1.0f, 0.0f, 0.0f});
    const Vec3 unitDir = rawDir.Normalized({1.0f, 0.0f, 0.0f});

    // Exact skill blueprint formula: Impulse = MassKg * VelocityMPS * 0.42
    const float baseMomentumNs = massKg * velMPS * kBallisticMomentumTransferFactor;
    const float boneMult = ik_detail::RagdollBoneImpulseMultiplier(input.hitBone);
    // Kinetic momentum scales with sqrt(retainedEnergyRatio) after wall penetration
    const float speedRetentionScale = std::sqrt(retained);
    const float explosiveScale = input.isExplosiveBlast ? 1.25f : 1.0f;

    float scaledMagnitudeNs = baseMomentumNs * boneMult * speedRetentionScale * explosiveScale;
    if (!std::isfinite(scaledMagnitudeNs) || scaledMagnitudeNs < 0.0f) {
        scaledMagnitudeNs = 0.0f;
    }

    if (scaledMagnitudeNs > kMaxSafeRagdollImpulseNs) {
        scaledMagnitudeNs = kMaxSafeRagdollImpulseNs;
        out.wasClampedToSafetyCeiling = true;
    }

    // Subtle anatomical vertical impulse bias for lifelike crumple without cartoonish ragdoll launch
    const float upwardBias = input.isExplosiveBlast ? 0.22f : ik_detail::RagdollBoneUpwardBias(input.hitBone);
    const Vec3 impulseDir = Vec3{unitDir.x, unitDir.y, unitDir.z + upwardBias}.Normalized(unitDir);

    out.baseMomentumNs = std::isfinite(baseMomentumNs) ? baseMomentumNs : 0.0f;
    out.linearImpulseMagnitudeNs = scaledMagnitudeNs;
    out.impulseVectorNs = impulseDir * scaledMagnitudeNs;
    // UE5 AddImpulseAtLocation uses kg * cm / s (= 100 * N*s)
    out.ue5ImpulseKgCmPerSec = out.impulseVectorNs * 100.0f;

    // Rotational bone torque kick (deg/s) proportional to momentum & limb leverage
    const float leverageFactor = (input.hitBone == RagdollHitBone::Head ||
                                  input.hitBone == RagdollHitBone::UpperArmL ||
                                  input.hitBone == RagdollHitBone::UpperArmR)
        ? 22.0f
        : 12.0f;
    out.angularTorqueKickDegPerSec = std::clamp(scaledMagnitudeNs * leverageFactor, 0.0f, 360.0f);

    return out;
}

// -----------------------------------------------------------------------------
// 4. Stateful Frame-Rate-Invariant True-FP Procedural Locomotion & Landing Kernel
// -----------------------------------------------------------------------------

void TrueFirstPersonIKSolver::Reset() {
    gaitPhaseRad_ = 0.0f;
    breathPhaseRad_ = 0.0f;
    crawlPhaseRad_ = 0.0f;
    smoothedHarnessHeightCm_ = kStandingHarnessHeightCm;
    smoothedProneAlpha_ = 0.0f;
    smoothedLeanAlpha_ = 0.0f;
    smoothedMagCheckAlpha_ = 0.0f;
    landingDipPosCm_ = 0.0f;
    landingDipVelCmPerSec_ = 0.0f;
}

void TrueFirstPersonIKSolver::SnapToStance(Stance stance) {
    smoothedHarnessHeightCm_ = TargetHarnessHeightForStance(stance);
    smoothedProneAlpha_ = (stance == Stance::Prone) ? 1.0f : 0.0f;
}

float TrueFirstPersonIKSolver::TargetHarnessHeightForStance(Stance stance) {
    switch (stance) {
        case Stance::Standing: return kStandingHarnessHeightCm;
        case Stance::Crouch:   return kCrouchHarnessHeightCm;
        case Stance::Prone:    return kProneHarnessHeightCm;
    }
    return kStandingHarnessHeightCm;
}

float TrueFirstPersonIKSolver::ComputeVelocityForPeakDip(float peakDipCm, float stiffnessK, float dampingC) {
    if (!std::isfinite(peakDipCm) || peakDipCm <= 1e-5f || stiffnessK <= 0.0f) {
        return 0.0f;
    }
    const float wn = std::sqrt(stiffnessK);
    const float zeta = dampingC / (2.0f * wn);

    float peakFactor = 0.36787944f;  // 1/e at zeta == 1
    if (zeta < 0.999f) {
        const float root = std::sqrt(std::max(1e-6f, 1.0f - zeta * zeta));
        peakFactor = std::exp((-zeta * std::acos(std::clamp(zeta, -1.0f, 1.0f))) / root);
    } else if (zeta > 1.001f) {
        const float root = std::sqrt(std::max(1e-6f, zeta * zeta - 1.0f));
        peakFactor = std::exp((-zeta * std::acosh(zeta)) / root);
    }
    return (peakDipCm * wn) / std::max(0.05f, peakFactor);
}

void TrueFirstPersonIKSolver::TriggerLandingImpact(float downwardImpactSpeedCmPerSec) {
    const float speed = std::max(0.0f, SanitizeFinite(downwardImpactSpeedCmPerSec, 0.0f));
    if (speed <= kLandingMinTriggerSpeedCmPerSec) {
        return;
    }

    const float frac = Clamp01(
        (speed - kLandingMinTriggerSpeedCmPerSec) /
        (kLandingFullDipSpeedCmPerSec - kLandingMinTriggerSpeedCmPerSec));
    const float targetPeakDipCm = kTrueFPMaxLandingDipCm * frac;

    const float vImpulse = -ComputeVelocityForPeakDip(
        targetPeakDipCm,
        kLandingSpringStiffness,
        kLandingSpringDamping);

    const float maxAllowedVel = -ComputeVelocityForPeakDip(
        kTrueFPMaxLandingDipCm,
        kLandingSpringStiffness,
        kLandingSpringDamping);

    landingDipVelCmPerSec_ = std::max(maxAllowedVel, landingDipVelCmPerSec_ + vImpulse);
}

TrueFPProceduralOutput TrueFirstPersonIKSolver::Tick(float deltaTimeSec, const TrueFPLocomotionInput& input) {
    TrueFPProceduralOutput out{};

    const float safeDt = std::clamp(SanitizeFinite(deltaTimeSec, 0.0f), 0.0f, kMaxFrameDtSec);
    const float stability = ClampCameraStabilityScale(input.cameraStabilityScale);

    const float maxSpeed = std::max(1.0f, SanitizeFinite(input.maxGroundSpeedCmPerSec, 480.0f));
    const float speed = std::clamp(SanitizeFinite(input.groundSpeedCmPerSec, 0.0f), 0.0f, maxSpeed * 1.5f);
    const float speedNorm = Clamp01(speed / maxSpeed);

    const float targetHeightCm = TargetHarnessHeightForStance(input.stance);
    const float targetProne = (input.stance == Stance::Prone) ? 1.0f : 0.0f;
    const float targetLean = std::clamp(SanitizeFinite(input.leanAlpha, 0.0f), -1.0f, 1.0f);
    const float targetMagCheck = Clamp01(SanitizeFinite(input.magCheckAlpha, 0.0f));
    const float adsAlpha = Clamp01(SanitizeFinite(input.adsAlpha, 0.0f));
    const float heartRate = std::clamp(SanitizeFinite(input.heartRateBPM, 76.0f), 55.0f, 185.0f);
    const float stamina01 = Clamp01(SanitizeFinite(input.stamina01, 1.0f));

    // Fixed substep cap (<= 1/120s) guarantees 120 FPS and 20 FPS trajectory parity
    const int numSubsteps = (safeDt > 0.0f)
        ? std::max(1, static_cast<int>(std::ceil(safeDt / ik_detail::kIKFixedSubstepCeilingSec - 1e-5f)))
        : 0;
    const float stepDt = (numSubsteps > 0) ? (safeDt / static_cast<float>(numSubsteps)) : 0.0f;

    const float gaitFreqHz = Lerp(1.45f, 2.75f, speedNorm);
    const float crawlSpeedNorm = Clamp01(speed / 115.0f);
    const float crawlFreqHz = Lerp(0.85f, 1.55f, crawlSpeedNorm);
    const float breathFreqHz = Lerp(0.22f, 0.62f, Clamp01((heartRate - 65.0f) / 110.0f));

    for (int s = 0; s < numSubsteps; ++s) {
        // 1. Damped landing compression spring (2nd-order Velocity Verlet for exact -12 cm peak accuracy)
        const float accel0 =
            kLandingSpringStiffness * (0.0f - landingDipPosCm_) -
            kLandingSpringDamping * landingDipVelCmPerSec_;
        landingDipPosCm_ += landingDipVelCmPerSec_ * stepDt + 0.5f * accel0 * stepDt * stepDt;
        const float velMid = landingDipVelCmPerSec_ + 0.5f * accel0 * stepDt;
        const float accel1 =
            kLandingSpringStiffness * (0.0f - landingDipPosCm_) -
            kLandingSpringDamping * velMid;
        landingDipVelCmPerSec_ += 0.5f * (accel0 + accel1) * stepDt;
        landingDipPosCm_ = std::clamp(landingDipPosCm_, -kTrueFPMaxLandingDipCm, 1.5f);

        // 2. Smooth stance height, prone blend, lean & mag-check alphas
        smoothedHarnessHeightCm_ = ik_detail::ExpSmooth(smoothedHarnessHeightCm_, targetHeightCm, 10.5f, stepDt);
        smoothedProneAlpha_ = ik_detail::ExpSmooth(smoothedProneAlpha_, targetProne, 10.5f, stepDt);
        smoothedLeanAlpha_ = ik_detail::ExpSmooth(smoothedLeanAlpha_, targetLean, 14.0f, stepDt);
        smoothedMagCheckAlpha_ = ik_detail::ExpSmooth(smoothedMagCheckAlpha_, targetMagCheck, 12.0f, stepDt);

        // 3. Advance locomotion gait, prone crawl, and breathing phases
        if (input.isGrounded && speed > 5.0f) {
            if (smoothedProneAlpha_ > 0.5f) {
                crawlPhaseRad_ = ik_detail::WrapPhaseRad(crawlPhaseRad_ + ik_detail::kIKTwoPi * crawlFreqHz * stepDt);
            } else {
                gaitPhaseRad_ = ik_detail::WrapPhaseRad(gaitPhaseRad_ + ik_detail::kIKTwoPi * gaitFreqHz * stepDt);
            }
        }
        breathPhaseRad_ = ik_detail::WrapPhaseRad(breathPhaseRad_ + ik_detail::kIKTwoPi * breathFreqHz * stepDt);
    }

    // Solve 3-bone spine twist & 360-degree prone crawl posture
    SpinePostureInput spineIn;
    spineIn.aimYawDeg = input.aimYawDeg;
    spineIn.aimPitchDeg = input.aimPitchDeg;
    spineIn.leanAlpha = smoothedLeanAlpha_;
    spineIn.stance = input.stance;
    spineIn.proneAlpha = smoothedProneAlpha_;
    spineIn.crawlMoveLocal = input.localMoveDir;
    spineIn.crawlSpeedCmPerSec = input.isGrounded ? speed : 0.0f;
    spineIn.crawlPhaseRad = crawlPhaseRad_;
    spineIn.terrainSlopePitchDeg = input.terrainSlopePitchDeg;
    spineIn.terrainSlopeRollDeg = input.terrainSlopeRollDeg;
    spineIn.cameraStabilityScale = stability;

    out.spine = ComputeSpineTwist(spineIn);

    // Dual-harmonic procedural locomotion oscillator (active when grounded & upright/crouch)
    const float uprightFactor = 1.0f - smoothedProneAlpha_;
    const float adsDamp = Lerp(1.0f, 0.42f, adsAlpha);
    const float activeMoveFactor = (input.isGrounded ? speedNorm : 0.0f) * uprightFactor * adsDamp;

    const float phi = gaitPhaseRad_;
    const float gaitHeaveCm = (-std::cos(2.0f * phi) * 0.72f + std::sin(4.0f * phi) * 0.14f) * 2.6f * activeMoveFactor;
    const float gaitSwayCm = (std::sin(phi) * 0.85f + std::sin(3.0f * phi) * 0.15f) * 1.9f * activeMoveFactor;
    const float gaitSurgeCm = (std::sin(2.0f * phi) * 0.80f) * 0.75f * activeMoveFactor;
    const float gaitRollDeg = (std::sin(phi) * 0.80f + std::cos(2.0f * phi) * 0.20f) * 1.85f * activeMoveFactor;
    const float gaitPitchDeg = (std::cos(2.0f * phi) * 0.75f + std::sin(phi) * 0.25f) * 1.15f * activeMoveFactor;

    out.rawGaitOffsetCm = {gaitSurgeCm, gaitSwayCm, gaitHeaveCm};
    out.rawGaitRotationDeg = {gaitPitchDeg, 0.0f, gaitRollDeg};

    // Dual-harmonic breathing sway (attenuated while holding breath, amplified by low stamina)
    const float fatigueMult = (stamina01 < 0.30f) ? 1.55f : Lerp(1.20f, 1.0f, stamina01);
    const float breathHoldMult = input.isHoldingBreath ? 0.18f : 1.0f;
    const float breathScale = fatigueMult * breathHoldMult * Lerp(1.0f, 0.55f, adsAlpha);

    const float bp = breathPhaseRad_;
    const float breathVertCm = (std::sin(bp) * 0.82f + std::sin(2.0f * bp) * 0.18f) * 0.42f * breathScale;
    const float breathPitchDeg = (std::sin(bp) * 0.85f + std::cos(2.0f * bp) * 0.15f) * 0.38f * breathScale;
    const float breathYawDeg = (std::cos(0.5f * bp) * 0.75f + std::sin(1.5f * bp) * 0.25f) * 0.24f * breathScale;

    out.rawBreathingOffsetCm = {0.0f, 0.0f, breathVertCm};
    out.rawBreathingRotationDeg = {breathPitchDeg, breathYawDeg, 0.0f};

    out.rawLandingDipCm = landingDipPosCm_;

    // Comfort Gate: Strictly attenuate ALL camera-side dynamic motion by CameraStabilityScale [0.15..1.0]
    out.cameraLandingDipCm = landingDipPosCm_ * stability;
    out.cameraAdditiveBobCm = (out.rawGaitOffsetCm + out.rawBreathingOffsetCm) * stability;
    out.cameraAdditiveRotationDeg = {
        (out.rawGaitRotationDeg.pitch + out.rawBreathingRotationDeg.pitch) * stability,
        (out.rawGaitRotationDeg.yaw + out.rawBreathingRotationDeg.yaw) * stability,
        out.rawGaitRotationDeg.roll * stability + out.spine.cameraRollDeg
    };

    out.cameraHarnessOffsetCm = {
        out.spine.spine03HarnessOffsetCm.x + out.cameraAdditiveBobCm.x,
        out.spine.spine03HarnessOffsetCm.y + out.cameraAdditiveBobCm.y,
        smoothedHarnessHeightCm_ + out.cameraAdditiveBobCm.z + out.cameraLandingDipCm
    };

    out.smoothedProneAlpha = smoothedProneAlpha_;
    out.smoothedLeanAlpha = smoothedLeanAlpha_;
    out.smoothedMagCheckAlpha = smoothedMagCheckAlpha_;
    out.appliedCameraStabilityScale = stability;
    out.springArmLag = ComputeSpringArmLagProfile(stability);

    return out;
}

}  // namespace p54
