#pragma once

#include "GameplayTypes.h"

#include <cstdint>
#include <string>

namespace p54 {

// -----------------------------------------------------------------------------
// Project: 54 — True First-Person Full-Body IK, Spine Twist, Prone 360° Crawl,
// Procedural Gait/Breathing/Landing Dip & Physics Control Recoil/Ragdoll Kernel
// Pure C++20 (ZERO UE headers -> deterministic CI testing + UE5.5 Control Rig)
// -----------------------------------------------------------------------------

// Locked Reissad-Bodycam True-FP & Spatial Metrics Constants
constexpr float kSpine01TwistWeight = 0.20f;
constexpr float kSpine02TwistWeight = 0.35f;
constexpr float kSpine03TwistWeight = 0.45f;

constexpr float kStandingHarnessHeightCm = 142.0f;
constexpr float kCrouchHarnessHeightCm = 105.0f;
constexpr float kProneHarnessHeightCm = 38.0f;

constexpr float kTrueFPMaxLeanRollDeg = 20.0f;
constexpr float kTrueFPMaxLeanLateralOffsetCm = 28.0f;
constexpr float kTrueFPMaxLandingDipCm = 12.0f;

constexpr float kDefaultUpperArmLengthCm = 30.0f;
constexpr float kDefaultLowerArmLengthCm = 28.0f;
constexpr float kDefaultMaxIKStretchRatio = 0.9995f;

constexpr float kBaseCameraLagSpeed = 16.0f;
constexpr float kBaseCameraLagMaxDistanceCm = 8.0f;
constexpr float kBaseCameraRotationLagSpeed = 14.0f;

constexpr float kBallisticMomentumTransferFactor = 0.42f;
constexpr float kMaxSafeRagdollImpulseNs = 450.0f;
constexpr float kMaxSafeSpineRecoilTorqueDegPerSec = 420.0f;

// -----------------------------------------------------------------------------
// 1. Analytical 2-Bone Arm IK (Locks hand_l -> GripSocket_L, hand_r -> GripSocket_R)
// -----------------------------------------------------------------------------

struct TwoBoneIKInput {
    Vec3 rootPosCm{0.0f, 0.0f, 0.0f};        // Shoulder joint (upperarm_l / upperarm_r)
    Vec3 targetPosCm{35.0f, 0.0f, 0.0f};     // Desired hand grip socket position
    Vec3 poleVectorCm{15.0f, 0.0f, -30.0f};  // Elbow pole target constraint
    float upperBoneLenCm = kDefaultUpperArmLengthCm;
    float lowerBoneLenCm = kDefaultLowerArmLengthCm;
    float maxStretchRatio = kDefaultMaxIKStretchRatio;  // Strictly < 1.0 (zero hyperextension)
};

struct TwoBoneIKOutput {
    Vec3 shoulderPosCm{0.0f, 0.0f, 0.0f};
    Vec3 elbowPosCm{0.0f, 0.0f, 0.0f};
    Vec3 handPosCm{0.0f, 0.0f, 0.0f};
    Vec3 upperDir{1.0f, 0.0f, 0.0f};
    Vec3 lowerDir{1.0f, 0.0f, 0.0f};
    float shoulderBendDeg = 0.0f;
    float elbowInteriorDeg = 90.0f;  // Strictly in (0, 180)
    float reachRatio = 0.0f;
    bool clampedMaxReach = false;
    bool clampedMinReach = false;
    bool valid = false;

    bool IsFinite() const {
        return shoulderPosCm.IsFinite() &&
               elbowPosCm.IsFinite() &&
               handPosCm.IsFinite() &&
               upperDir.IsFinite() &&
               lowerDir.IsFinite() &&
               std::isfinite(shoulderBendDeg) &&
               std::isfinite(elbowInteriorDeg) &&
               std::isfinite(reachRatio);
    }
};

struct DualArmWeaponIKInput {
    Vec3 leftShoulderPosCm{0.0f, -18.0f, 146.0f};
    Vec3 rightShoulderPosCm{0.0f, 18.0f, 146.0f};
    Vec3 gripSocketLPosCm{42.0f, -4.0f, 132.0f};
    Vec3 gripSocketRPosCm{24.0f, 6.0f, 130.0f};
    Vec3 magCheckLeftHandPosCm{28.0f, -12.0f, 124.0f};
    Vec3 leftElbowPoleCm{14.0f, -38.0f, 118.0f};
    Vec3 rightElbowPoleCm{10.0f, 36.0f, 118.0f};
    float upperArmLenCm = kDefaultUpperArmLengthCm;
    float lowerArmLenCm = kDefaultLowerArmLengthCm;
    float magCheckBlendAlpha = 0.0f;  // [0, 1] blends hand_l from GripSocket_L toward mag-check inspect pose
    float maxStretchRatio = kDefaultMaxIKStretchRatio;
};

struct DualArmWeaponIKOutput {
    TwoBoneIKOutput leftArm{};
    TwoBoneIKOutput rightArm{};
    float leftHandGripLockAlpha = 1.0f;
    float rightHandGripLockAlpha = 1.0f;

    bool IsFinite() const {
        return leftArm.IsFinite() &&
               rightArm.IsFinite() &&
               std::isfinite(leftHandGripLockAlpha) &&
               std::isfinite(rightHandGripLockAlpha);
    }
};

// -----------------------------------------------------------------------------
// 2. 3-Bone Spine Twist Distribution, Tactical Lean (Q/E +-20 deg) & 360 deg Prone Crawl
// -----------------------------------------------------------------------------

struct SpinePostureInput {
    float aimYawDeg = 0.0f;                 // Free-Aim + upper-body yaw offset
    float aimPitchDeg = 0.0f;               // Aim elevation pitch
    float leanAlpha = 0.0f;                 // [-1, +1] (-1 = Q Left, +1 = E Right)
    Stance stance = Stance::Standing;
    float proneAlpha = 0.0f;                // [0, 1] smooth transition blend into prone (38 cm)
    Vec2 crawlMoveLocal{0.0f, 0.0f};        // Local-space 2D move dir (x=fwd/back, y=right/left -> full 360 deg)
    float crawlSpeedCmPerSec = 0.0f;        // Actual planar speed while crawling [0..115 cm/s]
    float maxProneCrawlSpeedCmPerSec = 115.0f;
    float crawlPhaseRad = 0.0f;             // Continuous crawl limb-cycle phase
    float terrainSlopePitchDeg = 0.0f;      // [-35, +35] deg slope pitch under soldier
    float terrainSlopeRollDeg = 0.0f;       // [-30, +30] deg slope roll under soldier
    float maxLeanRollDeg = kTrueFPMaxLeanRollDeg;
    float maxLeanLateralOffsetCm = kTrueFPMaxLeanLateralOffsetCm;
    float cameraStabilityScale = 1.0f;      // Strictly clamped to [0.15, 1.0]
};

struct SpineTwistOutput {
    // Exact 20% / 35% / 45% twist distribution conserving totalSpineTwistDeg
    RotatorDeg spine01Deg{};
    RotatorDeg spine02Deg{};
    RotatorDeg spine03Deg{};
    RotatorDeg totalSpineTwistDeg{};

    // Full-body chest harness socket anchor (spine_03)
    Vec3 spine03HarnessOffsetCm{0.0f, 0.0f, kStandingHarnessHeightCm};
    float leanRollDeg = 0.0f;
    float leanLateralOffsetCm = 0.0f;

    // 360-degree Prone Crawl pose telemetry (38 cm AGL, zero immobile-prone lock)
    float proneBodyPitchDeg = 0.0f;
    float proneBodyRollDeg = 0.0f;
    float crawlHeadingDeg = 0.0f;           // [-180, +180] deg
    float crawlStrideAlpha = 0.0f;          // [0, 1]

    // Comfort-attenuated camera roll (scaled by CameraStabilityScale [0.15..1.0])
    float cameraRollDeg = 0.0f;

    bool IsFinite() const {
        return spine01Deg.IsFinite() &&
               spine02Deg.IsFinite() &&
               spine03Deg.IsFinite() &&
               totalSpineTwistDeg.IsFinite() &&
               spine03HarnessOffsetCm.IsFinite() &&
               std::isfinite(leanRollDeg) &&
               std::isfinite(leanLateralOffsetCm) &&
               std::isfinite(proneBodyPitchDeg) &&
               std::isfinite(proneBodyRollDeg) &&
               std::isfinite(crawlHeadingDeg) &&
               std::isfinite(crawlStrideAlpha) &&
               std::isfinite(cameraRollDeg);
    }
};

// -----------------------------------------------------------------------------
// 3. Procedural Locomotion Gait, Breathing Sway, Landing Dip (-12 cm) & Lag Tuning
// -----------------------------------------------------------------------------

struct TrueFPLocomotionInput {
    float groundSpeedCmPerSec = 0.0f;        // [0..480 cm/s]
    float maxGroundSpeedCmPerSec = 480.0f;
    Vec2 localMoveDir{0.0f, 0.0f};           // Normalized 2D move vector (supports 360 deg crawl & strafe)
    Stance stance = Stance::Standing;
    float aimYawDeg = 0.0f;
    float aimPitchDeg = 0.0f;
    float leanAlpha = 0.0f;                  // [-1, +1]
    float adsAlpha = 0.0f;                   // [0, 1]
    float magCheckAlpha = 0.0f;              // [0, 1] Hold R >= 0.35s
    float heartRateBPM = 76.0f;              // [60..175]
    float stamina01 = 1.0f;                  // [0, 1]
    float terrainSlopePitchDeg = 0.0f;
    float terrainSlopeRollDeg = 0.0f;
    float cameraStabilityScale = 1.0f;       // Comfort gate strictly clamped to [0.15, 1.0]
    bool isGrounded = true;
    bool isHoldingBreath = false;
};

struct SpringArmLagProfile {
    float targetArmLengthCm = 0.0f;
    float cameraLagSpeed = kBaseCameraLagSpeed;
    float cameraLagMaxDistanceCm = kBaseCameraLagMaxDistanceCm;
    float cameraRotationLagSpeed = kBaseCameraRotationLagSpeed;
};

struct TrueFPProceduralOutput {
    SpineTwistOutput spine{};

    // Unscaled physical body motion (for 3P shadow & weapon inertia)
    Vec3 rawGaitOffsetCm{0.0f, 0.0f, 0.0f};
    RotatorDeg rawGaitRotationDeg{};
    Vec3 rawBreathingOffsetCm{0.0f, 0.0f, 0.0f};
    RotatorDeg rawBreathingRotationDeg{};
    float rawLandingDipCm = 0.0f;            // [-12.0..0.0] cm

    // Comfort-attenuated bodycam harness offsets (STRICTLY scaled by CameraStabilityScale [0.15..1.0])
    Vec3 cameraHarnessOffsetCm{0.0f, 0.0f, kStandingHarnessHeightCm};
    Vec3 cameraAdditiveBobCm{0.0f, 0.0f, 0.0f};
    RotatorDeg cameraAdditiveRotationDeg{};
    float cameraLandingDipCm = 0.0f;

    // Smoothed blend alphas for UE5.5 Control Rig / AnimGraph
    float smoothedProneAlpha = 0.0f;
    float smoothedLeanAlpha = 0.0f;
    float smoothedMagCheckAlpha = 0.0f;
    float appliedCameraStabilityScale = 1.0f;
    SpringArmLagProfile springArmLag{};

    bool IsFinite() const {
        return spine.IsFinite() &&
               rawGaitOffsetCm.IsFinite() &&
               rawGaitRotationDeg.IsFinite() &&
               rawBreathingOffsetCm.IsFinite() &&
               rawBreathingRotationDeg.IsFinite() &&
               std::isfinite(rawLandingDipCm) &&
               cameraHarnessOffsetCm.IsFinite() &&
               cameraAdditiveBobCm.IsFinite() &&
               cameraAdditiveRotationDeg.IsFinite() &&
               std::isfinite(cameraLandingDipCm) &&
               std::isfinite(smoothedProneAlpha) &&
               std::isfinite(smoothedLeanAlpha) &&
               std::isfinite(smoothedMagCheckAlpha) &&
               std::isfinite(appliedCameraStabilityScale);
    }
};

// -----------------------------------------------------------------------------
// 4. Physics Control Angular Recoil Torque & Lethal Ragdoll Ballistic Impulse
// -----------------------------------------------------------------------------

struct SpineRecoilImpulseInput {
    float kickBackCm = 4.0f;                 // WeaponSpec::recoil.kickBackCm
    float pitchKickDeg = 3.5f;               // WeaponSpec::recoil.pitchKickDeg
    float yawKickDeg = 0.0f;                 // Signed per-shot yaw kick
    float rollSnapDeg = 0.0f;                // Signed per-shot roll snap
    float weaponWeightKg = 3.6f;             // Heavier rifles damp peak angular velocity slightly
    Stance stance = Stance::Standing;
    float adsAlpha = 0.0f;                   // [0, 1] braced shoulder pocket
    float fatigue01 = 0.0f;                  // [0, 1] stamina depletion loosens angular strength
    float sustainedHeat01 = 0.0f;            // [0, 1] rapid full-auto shoulder fatigue accumulation
};

struct SpineRecoilImpulseOutput {
    // Angular velocity impulses (deg/s) for UE5.5 UPhysicsControlComponent targets
    Vec3 spine03AngularImpulseDegPerSec{0.0f, 0.0f, 0.0f};
    Vec3 clavicleRAngularImpulseDegPerSec{0.0f, 0.0f, 0.0f};
    Vec3 upperArmRAngularImpulseDegPerSec{0.0f, 0.0f, 0.0f};

    // UE5.5 UPhysicsControlComponent angular spring parameters
    float spine03AngularStrength = 26.0f;
    float spine03AngularDampingRatio = 0.85f;
    float clavicleRAngularStrength = 34.0f;
    float clavicleRAngularDampingRatio = 0.88f;
    float upperArmRAngularStrength = 28.0f;
    float upperArmRAngularDampingRatio = 0.82f;
    float extraDamping = 2.5f;
    float recoveryDurationSec = 0.28f;

    bool IsFinite() const {
        return spine03AngularImpulseDegPerSec.IsFinite() &&
               clavicleRAngularImpulseDegPerSec.IsFinite() &&
               upperArmRAngularImpulseDegPerSec.IsFinite() &&
               std::isfinite(spine03AngularStrength) &&
               std::isfinite(spine03AngularDampingRatio) &&
               std::isfinite(clavicleRAngularStrength) &&
               std::isfinite(clavicleRAngularDampingRatio) &&
               std::isfinite(upperArmRAngularStrength) &&
               std::isfinite(upperArmRAngularDampingRatio) &&
               std::isfinite(extraDamping) &&
               std::isfinite(recoveryDurationSec);
    }
};

enum class RagdollHitBone : uint8_t {
    Head = 0,
    Spine03 = 1,
    Pelvis = 2,
    ThighL = 3,
    ThighR = 4,
    UpperArmL = 5,
    UpperArmR = 6
};

struct RagdollImpactInput {
    float projectileMassKg = 0.0096f;        // e.g. 7.62x54mmR = 0.0096 kg, 9x19mm = 0.008 kg
    float velocityMPS = 820.0f;              // Impact velocity in m/s
    float retainedEnergyRatio = 1.0f;        // [0..1] after wall penetration energy bleed
    Vec3 impactDirection{1.0f, 0.0f, 0.0f};  // Shot travel unit vector
    RagdollHitBone hitBone = RagdollHitBone::Spine03;
    bool isExplosiveBlast = false;           // True for OF-37 / Bangalore / 960 kg TNT shockwave
};

struct RagdollImpactOutput {
    RagdollHitBone resolvedBone = RagdollHitBone::Spine03;
    Vec3 impulseVectorNs{0.0f, 0.0f, 0.0f};           // SI Newton-seconds (kg*m/s)
    Vec3 ue5ImpulseKgCmPerSec{0.0f, 0.0f, 0.0f};      // UE5 AddImpulseAtLocation units (kg*cm/s)
    float baseMomentumNs = 0.0f;                      // Exact MassKg * VelocityMPS * 0.42
    float linearImpulseMagnitudeNs = 0.0f;
    float angularTorqueKickDegPerSec = 0.0f;
    bool wasClampedToSafetyCeiling = false;

    bool IsFinite() const {
        return impulseVectorNs.IsFinite() &&
               ue5ImpulseKgCmPerSec.IsFinite() &&
               std::isfinite(baseMomentumNs) &&
               std::isfinite(linearImpulseMagnitudeNs) &&
               std::isfinite(angularTorqueKickDegPerSec);
    }
};

// -----------------------------------------------------------------------------
// Pure-C++20 Stateless Solvers & Stateful Frame-Rate-Invariant True-FP Kernel
// -----------------------------------------------------------------------------

P54_CORE_API TwoBoneIKOutput SolveTwoBoneIK(const TwoBoneIKInput& input);

P54_CORE_API DualArmWeaponIKOutput SolveDualArmWeaponIK(const DualArmWeaponIKInput& input);

P54_CORE_API SpineTwistOutput ComputeSpineTwist(const SpinePostureInput& input);

P54_CORE_API SpineRecoilImpulseOutput ComputeSpineRecoilImpulse(const SpineRecoilImpulseInput& input);

P54_CORE_API RagdollImpactOutput ComputeRagdollImpactImpulse(const RagdollImpactInput& input);

P54_CORE_API const char* GetCanonicalRagdollBoneName(RagdollHitBone bone);

P54_CORE_API float ClampCameraStabilityScale(float rawScale);

P54_CORE_API SpringArmLagProfile ComputeSpringArmLagProfile(float cameraStabilityScale);

class P54_CORE_API TrueFirstPersonIKSolver {
public:
    // Landing compression damped spring parameters (zeta = 0.882 in [0.55, 1.15], Schur-Cohn stable)
    static constexpr float kLandingSpringStiffness = 135.0f;
    static constexpr float kLandingSpringDamping = 20.5f;
    static constexpr float kLandingMinTriggerSpeedCmPerSec = 120.0f;
    static constexpr float kLandingFullDipSpeedCmPerSec = 600.0f;

    TrueFirstPersonIKSolver() = default;

    void Reset();

    // Immediately snaps stance height & prone blend on spawn/respawn without lerp lag
    void SnapToStance(Stance stance);

    // Triggers a damped knee-absorption dip (up to -12.0 cm at full parapet drop speed)
    void TriggerLandingImpact(float downwardImpactSpeedCmPerSec);

    // Advances gait, breathing, prone crawl, stance height, and landing dip with fixed substep <= 0.008333s
    TrueFPProceduralOutput Tick(float deltaTimeSec, const TrueFPLocomotionInput& input);

    float GetCurrentLandingDipCm() const { return landingDipPosCm_; }
    float GetCurrentLandingVelocityCmPerSec() const { return landingDipVelCmPerSec_; }
    float GetCurrentHarnessHeightCm() const { return smoothedHarnessHeightCm_; }
    float GetGaitPhaseRad() const { return gaitPhaseRad_; }
    float GetCrawlPhaseRad() const { return crawlPhaseRad_; }

private:
    static float ComputeVelocityForPeakDip(float peakDipCm, float stiffnessK, float dampingC);
    static float TargetHarnessHeightForStance(Stance stance);

    float gaitPhaseRad_ = 0.0f;
    float breathPhaseRad_ = 0.0f;
    float crawlPhaseRad_ = 0.0f;
    float smoothedHarnessHeightCm_ = kStandingHarnessHeightCm;
    float smoothedProneAlpha_ = 0.0f;
    float smoothedLeanAlpha_ = 0.0f;
    float smoothedMagCheckAlpha_ = 0.0f;
    float landingDipPosCm_ = 0.0f;
    float landingDipVelCmPerSec_ = 0.0f;
};

}  // namespace p54
