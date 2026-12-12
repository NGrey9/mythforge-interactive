#include "JsonDataLoader.h"
#include "SpringRecoilSolver.h"
#include "TrueFirstPersonIK.h"

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

namespace {

int gAssertionsRun = 0;
int gAssertionsFailed = 0;

void ExpectImpl(bool condition, const char* expr, const char* file, int line, const std::string& detail = "") {
    ++gAssertionsRun;
    if (!condition) {
        ++gAssertionsFailed;
        if (gAssertionsFailed <= 25) {
            std::cerr << "[FAIL] " << file << ":" << line << " -> (" << expr << ")";
            if (!detail.empty()) {
                std::cerr << " | " << detail;
            }
            std::cerr << "\n";
        }
    }
}

#define EXPECT_TRUE(cond) ExpectImpl((cond), #cond, __FILE__, __LINE__)
#define EXPECT_NEAR(a, b, eps) \
    ExpectImpl(std::fabs((a) - (b)) <= (eps), #a " ~= " #b, __FILE__, __LINE__, \
               "actual=" + std::to_string(a) + " expected=" + std::to_string(b))

std::string DataPath(const std::string& filename) {
    return std::string(PROJECT54_DESIGN_DATA_DIR) + "/" + filename;
}

// -----------------------------------------------------------------------------
// Suite 1: Analytical 2-Bone Arm IK Accuracy (< 1e-3 cm) Across 3D Workspace
// -----------------------------------------------------------------------------
void TestTwoBoneIKWorkspaceAccuracy() {
    struct ArmSpec {
        p54::Vec3 shoulder;
        p54::Vec3 pole;
        float upperLen;
        float lowerLen;
    };

    const ArmSpec arms[] = {
        {{0.0f, -18.0f, 146.0f}, {12.0f, -44.0f, 118.0f}, 30.0f, 28.0f},  // Left arm
        {{0.0f,  18.0f, 146.0f}, {10.0f,  42.0f, 118.0f}, 30.0f, 28.0f},  // Right arm
        {{5.0f, -16.0f, 105.0f}, {15.0f, -38.0f,  80.0f}, 32.0f, 26.0f},  // Crouch asymmetric arm
    };

    const float dxValues[] = {16.0f, 26.0f, 36.0f, 44.0f};
    const float dyValues[] = {-14.0f, -4.0f, 6.0f, 14.0f};
    const float dzValues[] = {-20.0f, -8.0f, 4.0f, 14.0f};

    for (const auto& arm : arms) {
        for (float dx : dxValues) {
            for (float dy : dyValues) {
                for (float dz : dzValues) {
                    const p54::Vec3 target = arm.shoulder + p54::Vec3{dx, dy, dz};
                    const float dist = (target - arm.shoulder).Length();
                    const float minReach = std::fabs(arm.upperLen - arm.lowerLen) + 0.002f * (arm.upperLen + arm.lowerLen);
                    const float maxReach = (arm.upperLen + arm.lowerLen) * 0.995f;
                    if (dist < minReach || dist > maxReach) {
                        continue;
                    }

                    p54::TwoBoneIKInput in;
                    in.rootPosCm = arm.shoulder;
                    in.targetPosCm = target;
                    in.poleVectorCm = arm.pole;
                    in.upperBoneLenCm = arm.upperLen;
                    in.lowerBoneLenCm = arm.lowerLen;

                    const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(in);

                    EXPECT_TRUE(out.valid && out.IsFinite());
                    EXPECT_TRUE(!out.clampedMaxReach && !out.clampedMinReach);
                    EXPECT_NEAR((out.handPosCm - target).Length(), 0.0f, 1e-3f);
                    EXPECT_NEAR((out.elbowPosCm - arm.shoulder).Length(), arm.upperLen, 1e-3f);
                    EXPECT_NEAR((out.handPosCm - out.elbowPosCm).Length(), arm.lowerLen, 1e-3f);
                    EXPECT_TRUE(out.elbowInteriorDeg > 0.0f && out.elbowInteriorDeg < 180.0f);

                    // Verify elbow strictly respects pole half-plane
                    const p54::Vec3 axis = (target - arm.shoulder).Normalized();
                    const p54::Vec3 poleRel = arm.pole - arm.shoulder;
                    const p54::Vec3 poleOrtho = poleRel - axis * p54::Vec3::Dot(poleRel, axis);
                    if (poleOrtho.LengthSq() > 1e-4f) {
                        const float poleSide = p54::Vec3::Dot(out.elbowPosCm - arm.shoulder, poleOrtho.Normalized());
                        EXPECT_TRUE(poleSide >= -1e-3f);
                    }
                }
            }
        }
    }
}

// -----------------------------------------------------------------------------
// Suite 2: Edge / Singularity Reach Clamping, Collinear Poles & NaN Resilience
// -----------------------------------------------------------------------------
void TestTwoBoneIKSingularitiesAndClamping() {
    const p54::Vec3 root{0.0f, 18.0f, 146.0f};
    const float L1 = 30.0f;
    const float L2 = 28.0f;
    const float totalLen = L1 + L2;

    // 2A. Over-reach targets along 8 3D directions -> clamped cleanly, zero hyperextension
    const p54::Vec3 dirs[] = {
        {1.0f, 0.0f, 0.0f}, {-1.0f, 0.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, -1.0f, 0.0f},
        {0.0f, 0.0f, 1.0f}, {0.0f, 0.0f, -1.0f}, {1.0f, 1.0f, 1.0f}, {1.0f, -2.0f, 0.5f}
    };
    const float overMultipliers[] = {1.01f, 1.50f, 5.0f, 250.0f};

    for (const auto& rawDir : dirs) {
        const p54::Vec3 dir = rawDir.Normalized();
        for (float mult : overMultipliers) {
            p54::TwoBoneIKInput in;
            in.rootPosCm = root;
            in.targetPosCm = root + dir * (totalLen * mult);
            in.poleVectorCm = root + p54::Vec3{10.0f, 35.0f, -25.0f};
            in.upperBoneLenCm = L1;
            in.lowerBoneLenCm = L2;

            const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(in);
            EXPECT_TRUE(out.valid && out.IsFinite());
            EXPECT_TRUE(out.clampedMaxReach && !out.clampedMinReach);
            EXPECT_NEAR((out.elbowPosCm - root).Length(), L1, 1e-3f);
            EXPECT_NEAR((out.handPosCm - out.elbowPosCm).Length(), L2, 1e-3f);
            EXPECT_NEAR((out.handPosCm - root).Length(), totalLen * in.maxStretchRatio, 1e-2f);
            EXPECT_TRUE(out.elbowInteriorDeg > 160.0f && out.elbowInteriorDeg < 180.0f);
        }
    }

    // 2B. Under-reach & exact zero-distance singularity (both asymmetric and equal bones)
    const float bonePairs[][2] = {{30.0f, 28.0f}, {30.0f, 30.0f}, {34.0f, 22.0f}};
    const float smallDists[] = {0.0f, 1e-6f, 0.01f, 1.0f};
    for (const auto& pair : bonePairs) {
        for (float d : smallDists) {
            p54::TwoBoneIKInput in;
            in.rootPosCm = root;
            in.targetPosCm = root + p54::Vec3{d, 0.0f, 0.0f};
            in.poleVectorCm = root + p54::Vec3{0.0f, 20.0f, -20.0f};
            in.upperBoneLenCm = pair[0];
            in.lowerBoneLenCm = pair[1];

            const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(in);
            const float expectedMinReach = std::fabs(pair[0] - pair[1]) + 0.001f * (pair[0] + pair[1]);
            const bool shouldClampMin = (d <= 1e-5f) || (d < expectedMinReach);
            EXPECT_TRUE(out.valid && out.IsFinite());
            EXPECT_TRUE(out.clampedMinReach == shouldClampMin);
            if (!shouldClampMin) {
                EXPECT_NEAR((out.handPosCm - in.targetPosCm).Length(), 0.0f, 1e-3f);
            }
            EXPECT_NEAR((out.elbowPosCm - root).Length(), pair[0], 1e-3f);
            EXPECT_NEAR((out.handPosCm - out.elbowPosCm).Length(), pair[1], 1e-3f);
            EXPECT_TRUE(out.elbowInteriorDeg > 0.0f && out.elbowInteriorDeg < 180.0f);
        }
    }

    // 2C. Collinear / degenerate pole vectors
    const p54::Vec3 degeneratePoles[] = {
        root,
        root + p54::Vec3{40.0f, 0.0f, 0.0f},
        root + p54::Vec3{-40.0f, 0.0f, 0.0f},
        root + p54::Vec3{0.0f, 0.0f, 40.0f}
    };
    for (const auto& badPole : degeneratePoles) {
        p54::TwoBoneIKInput in;
        in.rootPosCm = root;
        in.targetPosCm = root + p54::Vec3{40.0f, 0.0f, 0.0f};
        in.poleVectorCm = badPole;
        in.upperBoneLenCm = L1;
        in.lowerBoneLenCm = L2;

        const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(in);
        EXPECT_TRUE(out.valid && out.IsFinite());
        EXPECT_NEAR((out.handPosCm - in.targetPosCm).Length(), 0.0f, 1e-3f);
        EXPECT_NEAR((out.elbowPosCm - root).Length(), L1, 1e-3f);
        EXPECT_NEAR((out.handPosCm - out.elbowPosCm).Length(), L2, 1e-3f);
    }

    // Also vertical target + vertical collinear pole
    {
        p54::TwoBoneIKInput in;
        in.rootPosCm = root;
        in.targetPosCm = root + p54::Vec3{0.0f, 0.0f, 40.0f};
        in.poleVectorCm = root + p54::Vec3{0.0f, 0.0f, 80.0f};
        const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(in);
        EXPECT_TRUE(out.valid && out.IsFinite());
        EXPECT_NEAR((out.handPosCm - in.targetPosCm).Length(), 0.0f, 1e-3f);
        EXPECT_NEAR((out.elbowPosCm - root).Length(), in.upperBoneLenCm, 1e-3f);
        EXPECT_NEAR((out.handPosCm - out.elbowPosCm).Length(), in.lowerBoneLenCm, 1e-3f);
    }

    // 2D. NaN / Inf / negative bone resilience
    {
        const float qnan = std::numeric_limits<float>::quiet_NaN();
        const float inf = std::numeric_limits<float>::infinity();
        p54::TwoBoneIKInput toxic;
        toxic.rootPosCm = {qnan, inf, -inf};
        toxic.targetPosCm = {inf, qnan, 10.0f};
        toxic.poleVectorCm = {-inf, qnan, qnan};
        toxic.upperBoneLenCm = -10.0f;
        toxic.lowerBoneLenCm = qnan;
        toxic.maxStretchRatio = 1.5f;

        const p54::TwoBoneIKOutput out = p54::SolveTwoBoneIK(toxic);
        EXPECT_TRUE(out.valid && out.IsFinite());
        EXPECT_TRUE(out.elbowInteriorDeg > 0.0f && out.elbowInteriorDeg < 180.0f);
    }
}

// -----------------------------------------------------------------------------
// Suite 3: Dual-Arm Grip Lock (GripSocket_L & GripSocket_R) + Mag-Check Blend
// -----------------------------------------------------------------------------
void TestDualArmWeaponGripAndMagCheck() {
    struct WeaponPoseCase {
        p54::Vec3 gripL;
        p54::Vec3 gripR;
        p54::Vec3 magCheckL;
    };

    const WeaponPoseCase poses[] = {
        {{40.0f, -3.0f, 132.0f}, {22.0f, 7.0f, 130.0f}, {26.0f, -12.0f, 124.0f}},  // Standing Hipfire
        {{36.0f,  0.0f, 158.0f}, {20.0f, 2.0f, 156.0f}, {24.0f,  -9.0f, 144.0f}},  // Iron-Sight ADS
        {{38.0f, 10.0f, 134.0f}, {22.0f, 19.0f, 131.0f}, {25.0f,   2.0f, 126.0f}}, // Lean Right
        {{34.0f, -14.0f, 134.0f}, {19.0f, -4.0f, 131.0f}, {22.0f, -20.0f, 125.0f}} // Lean Left
    };

    for (const auto& pose : poses) {
        for (int step = 0; step <= 10; ++step) {
            const float alpha = static_cast<float>(step) * 0.1f;

            p54::DualArmWeaponIKInput in;
            in.gripSocketLPosCm = pose.gripL;
            in.gripSocketRPosCm = pose.gripR;
            in.magCheckLeftHandPosCm = pose.magCheckL;
            in.magCheckBlendAlpha = alpha;

            const p54::DualArmWeaponIKOutput out = p54::SolveDualArmWeaponIK(in);
            const p54::Vec3 expectedLeft = pose.gripL * (1.0f - alpha) + pose.magCheckL * alpha;

            EXPECT_TRUE(out.IsFinite());
            EXPECT_NEAR((out.leftArm.handPosCm - expectedLeft).Length(), 0.0f, 1e-3f);
            EXPECT_NEAR((out.rightArm.handPosCm - pose.gripR).Length(), 0.0f, 1e-3f);
            EXPECT_NEAR(out.leftHandGripLockAlpha, 1.0f - alpha, 1e-5f);
            EXPECT_NEAR(out.rightHandGripLockAlpha, 1.0f, 1e-5f);
        }
    }
}

// -----------------------------------------------------------------------------
// Suite 4: 3-Bone Spine Twist Conservation (20%/35%/45%), Lean & Stance Heights
// -----------------------------------------------------------------------------
void TestSpineTwistConservationAndLean() {
    const float yaws[] = {-85.0f, -35.0f, -11.0f, 0.0f, 11.0f, 42.0f, 85.0f};
    const float pitches[] = {-60.0f, -25.0f, 0.0f, 18.0f, 55.0f};
    const float leans[] = {-1.25f, -1.0f, -0.5f, 0.0f, 0.5f, 1.0f, 1.25f};

    for (float yaw : yaws) {
        for (float pitch : pitches) {
            for (float lean : leans) {
                p54::SpinePostureInput in;
                in.aimYawDeg = yaw;
                in.aimPitchDeg = pitch;
                in.leanAlpha = lean;
                in.stance = p54::Stance::Standing;
                in.proneAlpha = 0.0f;
                in.cameraStabilityScale = 1.0f;

                const p54::SpineTwistOutput out = p54::ComputeSpineTwist(in);
                const p54::RotatorDeg sum = out.spine01Deg + out.spine02Deg + out.spine03Deg;

                EXPECT_TRUE(out.IsFinite());
                EXPECT_NEAR(sum.pitch, out.totalSpineTwistDeg.pitch, 1e-4f);
                EXPECT_NEAR(sum.yaw, out.totalSpineTwistDeg.yaw, 1e-4f);
                EXPECT_NEAR(sum.roll, out.totalSpineTwistDeg.roll, 1e-4f);

                // Exact 20% / 35% / 45% distribution verification
                EXPECT_NEAR(out.spine01Deg.yaw, out.totalSpineTwistDeg.yaw * 0.20f, 1e-4f);
                EXPECT_NEAR(out.spine02Deg.yaw, out.totalSpineTwistDeg.yaw * 0.35f, 1e-4f);
                EXPECT_NEAR(out.spine03Deg.yaw, out.totalSpineTwistDeg.yaw * 0.45f, 1e-4f);

                // Lean strictly bounded to Q/E +-20 deg and +-28 cm lateral shoulder shift
                EXPECT_TRUE(std::fabs(out.leanRollDeg) <= p54::kTrueFPMaxLeanRollDeg + 1e-4f);
                EXPECT_TRUE(std::fabs(out.leanLateralOffsetCm) <= p54::kTrueFPMaxLeanLateralOffsetCm + 1e-4f);
            }
        }
    }

    // Verify exact harness heights across all 3 stances (142 / 105 / 38 cm)
    {
        p54::SpinePostureInput standIn;
        standIn.stance = p54::Stance::Standing;
        standIn.leanAlpha = 1.0f;
        const auto standOut = p54::ComputeSpineTwist(standIn);
        EXPECT_NEAR(standOut.spine03HarnessOffsetCm.z, 142.0f, 1e-4f);
        EXPECT_NEAR(standOut.leanRollDeg, 20.0f, 1e-4f);
        EXPECT_NEAR(standOut.leanLateralOffsetCm, 28.0f, 1e-4f);
        EXPECT_NEAR(standOut.cameraRollDeg, 8.5f, 1e-4f);

        p54::SpinePostureInput crouchIn;
        crouchIn.stance = p54::Stance::Crouch;
        crouchIn.leanAlpha = -1.0f;
        const auto crouchOut = p54::ComputeSpineTwist(crouchIn);
        EXPECT_NEAR(crouchOut.spine03HarnessOffsetCm.z, 105.0f, 1e-4f);
        EXPECT_NEAR(crouchOut.leanRollDeg, -20.0f, 1e-4f);
        EXPECT_NEAR(crouchOut.leanLateralOffsetCm, -28.0f, 1e-4f);

        p54::SpinePostureInput proneIn;
        proneIn.stance = p54::Stance::Prone;
        proneIn.proneAlpha = 1.0f;
        const auto proneOut = p54::ComputeSpineTwist(proneIn);
        EXPECT_NEAR(proneOut.spine03HarnessOffsetCm.z, 38.0f, 1e-4f);
    }
}

// -----------------------------------------------------------------------------
// Suite 5: Prone Crawl (38 cm Height, Full 360-Degree Crawl Pitch/Roll)
// -----------------------------------------------------------------------------
void TestProne360Crawl() {
    float minHeadingSeen = 999.0f;
    float maxHeadingSeen = -999.0f;
    int nonZeroRollHeadings = 0;

    for (int deg = 0; deg < 360; deg += 10) {
        const float rad = static_cast<float>(deg) * p54::kDegToRad;
        p54::SpinePostureInput in;
        in.stance = p54::Stance::Prone;
        in.proneAlpha = 1.0f;
        in.aimYawDeg = 18.0f;
        in.aimPitchDeg = 12.0f;
        in.leanAlpha = 0.25f;
        in.crawlMoveLocal = {std::cos(rad), std::sin(rad)};
        in.crawlSpeedCmPerSec = 95.0f;
        in.crawlPhaseRad = 0.85f;
        in.terrainSlopePitchDeg = 8.0f;
        in.terrainSlopeRollDeg = -5.0f;
        in.cameraStabilityScale = 1.0f;

        const p54::SpineTwistOutput out = p54::ComputeSpineTwist(in);
        const p54::RotatorDeg sum = out.spine01Deg + out.spine02Deg + out.spine03Deg;

        EXPECT_TRUE(out.IsFinite());
        EXPECT_TRUE(out.spine03HarnessOffsetCm.z >= 38.0f && out.spine03HarnessOffsetCm.z <= 39.5f);
        EXPECT_TRUE(out.crawlStrideAlpha > 0.75f && out.crawlStrideAlpha <= 1.0f);
        EXPECT_TRUE(out.crawlHeadingDeg >= -180.01f && out.crawlHeadingDeg <= 180.01f);
        EXPECT_NEAR(sum.pitch, out.totalSpineTwistDeg.pitch, 1e-4f);
        EXPECT_NEAR(sum.yaw, out.totalSpineTwistDeg.yaw, 1e-4f);
        EXPECT_NEAR(sum.roll, out.totalSpineTwistDeg.roll, 1e-4f);

        minHeadingSeen = std::min(minHeadingSeen, out.crawlHeadingDeg);
        maxHeadingSeen = std::max(maxHeadingSeen, out.crawlHeadingDeg);
        if (std::fabs(out.proneBodyRollDeg) > 0.1f) {
            ++nonZeroRollHeadings;
        }
    }

    // Confirm full 360-degree sweep spans negative and positive half-circles
    EXPECT_TRUE(minHeadingSeen <= -169.0f);
    EXPECT_TRUE(maxHeadingSeen >= 169.0f);
    EXPECT_TRUE(nonZeroRollHeadings >= 32);

    // Stationary prone produces exact 38 cm height and zero crawl stride
    {
        p54::TrueFirstPersonIKSolver solver;
        solver.SnapToStance(p54::Stance::Prone);
        p54::TrueFPLocomotionInput loco;
        loco.stance = p54::Stance::Prone;
        loco.groundSpeedCmPerSec = 0.0f;
        loco.localMoveDir = {0.0f, 0.0f};
        loco.cameraStabilityScale = 1.0f;
        const auto out = solver.Tick(1.0f / 60.0f, loco);
        EXPECT_NEAR(out.spine.spine03HarnessOffsetCm.z, 38.0f, 1e-3f);
        EXPECT_NEAR(out.spine.crawlStrideAlpha, 0.0f, 1e-5f);
        EXPECT_NEAR(out.smoothedProneAlpha, 1.0f, 1e-4f);
    }
}

// -----------------------------------------------------------------------------
// Suite 6: Landing Compression Dip (-12 cm) Convergence at 120 FPS & 20 FPS
// -----------------------------------------------------------------------------
void TestLandingDipConvergence120Vs20FPS() {
    // Verify damping ratio zeta in [0.55, 1.15] & Schur-Cohn stability at both framerates
    const float zeta = p54::SpringRecoilSolver::ComputeDampingRatio(
        p54::TrueFirstPersonIKSolver::kLandingSpringStiffness,
        p54::TrueFirstPersonIKSolver::kLandingSpringDamping);
    EXPECT_TRUE(p54::SpringRecoilSolver::IsDampingRatioValid(zeta));
    EXPECT_TRUE(p54::SpringRecoilSolver::IsSchurCohnStable(
        p54::TrueFirstPersonIKSolver::kLandingSpringStiffness,
        p54::TrueFirstPersonIKSolver::kLandingSpringDamping,
        1.0f / 120.0f));
    EXPECT_TRUE(p54::SpringRecoilSolver::IsSchurCohnStable(
        p54::TrueFirstPersonIKSolver::kLandingSpringStiffness,
        p54::TrueFirstPersonIKSolver::kLandingSpringDamping,
        0.05f));

    p54::TrueFirstPersonIKSolver solver120;
    p54::TrueFirstPersonIKSolver solver20;
    solver120.TriggerLandingImpact(600.0f);  // Full parapet landing -> -12 cm peak dip
    solver20.TriggerLandingImpact(600.0f);

    p54::TrueFPLocomotionInput loco;
    loco.stance = p54::Stance::Standing;
    loco.groundSpeedCmPerSec = 0.0f;
    loco.cameraStabilityScale = 1.0f;

    float minDip120 = 0.0f;
    float minDip20 = 0.0f;

    // Simulate 1.5 seconds: 30 frames @ 20 FPS (dt=0.05s) vs 180 frames @ 120 FPS (dt=1/120s)
    for (int f20 = 0; f20 < 30; ++f20) {
        p54::TrueFPProceduralOutput out120{};
        for (int sub = 0; sub < 6; ++sub) {
            out120 = solver120.Tick(1.0f / 120.0f, loco);
            minDip120 = std::min(minDip120, out120.rawLandingDipCm);
            EXPECT_TRUE(out120.IsFinite());
            EXPECT_TRUE(out120.rawLandingDipCm >= -12.001f && out120.rawLandingDipCm <= 1.501f);
        }
        const p54::TrueFPProceduralOutput out20 = solver20.Tick(0.05f, loco);
        minDip20 = std::min(minDip20, out20.rawLandingDipCm);
        EXPECT_TRUE(out20.IsFinite());
        EXPECT_TRUE(out20.rawLandingDipCm >= -12.001f && out20.rawLandingDipCm <= 1.501f);

        // Exact frame-rate parity between 120 FPS and 20 FPS checkpoints
        EXPECT_NEAR(out120.rawLandingDipCm, out20.rawLandingDipCm, 1e-3f);
        EXPECT_NEAR(out120.cameraHarnessOffsetCm.z, out20.cameraHarnessOffsetCm.z, 1e-3f);
    }

    // Verify peak hits -12 cm compression target and settles cleanly back to 0 cm
    EXPECT_TRUE(minDip120 <= -11.4f && minDip120 >= -12.001f);
    EXPECT_TRUE(minDip20 <= -10.5f && minDip20 >= -12.001f);
    EXPECT_NEAR(solver120.GetCurrentLandingDipCm(), 0.0f, 0.05f);
    EXPECT_NEAR(solver20.GetCurrentLandingDipCm(), 0.0f, 0.05f);

    // Sub-threshold impact produces zero dip; repeated extreme impacts stay bounded >= -12 cm
    {
        p54::TrueFirstPersonIKSolver gentle;
        gentle.TriggerLandingImpact(85.0f);
        const auto outGentle = gentle.Tick(0.05f, loco);
        EXPECT_NEAR(outGentle.rawLandingDipCm, 0.0f, 1e-5f);

        p54::TrueFirstPersonIKSolver extreme;
        extreme.TriggerLandingImpact(1800.0f);
        extreme.TriggerLandingImpact(1800.0f);
        for (int i = 0; i < 60; ++i) {
            const auto outEx = extreme.Tick(1.0f / 60.0f, loco);
            EXPECT_TRUE(outEx.IsFinite());
            EXPECT_TRUE(outEx.rawLandingDipCm >= -12.001f);
        }
    }
}

// -----------------------------------------------------------------------------
// Suite 7: Dual-Harmonic Gait, Breathing & CameraStabilityScale [0.15..1.0]
// -----------------------------------------------------------------------------
void TestLocomotionGaitBreathingAndComfortScaling() {
    const float rawScales[] = {-0.5f, 0.0f, 0.15f, 0.35f, 0.50f, 0.75f, 1.0f, 1.5f};

    float prevLagDist = -1.0f;
    float prevDipMag = -1.0f;
    float prevClamped = -1.0f;

    for (float rawScale : rawScales) {
        p54::TrueFirstPersonIKSolver solver;
        solver.TriggerLandingImpact(520.0f);

        p54::TrueFPLocomotionInput loco;
        loco.stance = p54::Stance::Standing;
        loco.groundSpeedCmPerSec = 420.0f;
        loco.localMoveDir = {1.0f, 0.0f};
        loco.leanAlpha = 0.85f;
        loco.heartRateBPM = 138.0f;
        loco.stamina01 = 0.25f;
        loco.cameraStabilityScale = rawScale;

        const float expectedStability = std::clamp(rawScale, 0.15f, 1.0f);
        p54::TrueFPProceduralOutput snapshot{};
        for (int frame = 0; frame < 14; ++frame) {
            snapshot = solver.Tick(1.0f / 120.0f, loco);
            EXPECT_TRUE(snapshot.IsFinite());
        }

        EXPECT_NEAR(snapshot.appliedCameraStabilityScale, expectedStability, 1e-5f);
        EXPECT_NEAR(snapshot.cameraLandingDipCm, snapshot.rawLandingDipCm * expectedStability, 1e-4f);
        EXPECT_NEAR(snapshot.cameraAdditiveBobCm.x,
                    (snapshot.rawGaitOffsetCm.x + snapshot.rawBreathingOffsetCm.x) * expectedStability, 1e-4f);
        EXPECT_NEAR(snapshot.cameraAdditiveBobCm.y,
                    (snapshot.rawGaitOffsetCm.y + snapshot.rawBreathingOffsetCm.y) * expectedStability, 1e-4f);
        EXPECT_NEAR(snapshot.cameraAdditiveBobCm.z,
                    (snapshot.rawGaitOffsetCm.z + snapshot.rawBreathingOffsetCm.z) * expectedStability, 1e-4f);
        EXPECT_NEAR(snapshot.springArmLag.cameraLagMaxDistanceCm,
                    p54::kBaseCameraLagMaxDistanceCm * expectedStability, 1e-4f);
        EXPECT_NEAR(snapshot.springArmLag.targetArmLengthCm, 0.0f, 1e-5f);

        // Monotonic comfort progression as clamped stability increases
        if (prevClamped >= 0.0f && expectedStability > prevClamped + 1e-4f) {
            EXPECT_TRUE(snapshot.springArmLag.cameraLagMaxDistanceCm > prevLagDist);
            EXPECT_TRUE(std::fabs(snapshot.cameraLandingDipCm) > prevDipMag);
        }
        prevClamped = expectedStability;
        prevLagDist = snapshot.springArmLag.cameraLagMaxDistanceCm;
        prevDipMag = std::fabs(snapshot.cameraLandingDipCm);
    }

    // Verify holding breath significantly dampens breathing sway amplitude
    {
        p54::TrueFirstPersonIKSolver normalSolver;
        p54::TrueFirstPersonIKSolver holdSolver;
        p54::TrueFPLocomotionInput normalIn;
        normalIn.groundSpeedCmPerSec = 0.0f;
        normalIn.adsAlpha = 1.0f;
        normalIn.stamina01 = 0.25f;
        normalIn.heartRateBPM = 130.0f;
        normalIn.isHoldingBreath = false;

        p54::TrueFPLocomotionInput holdIn = normalIn;
        holdIn.isHoldingBreath = true;

        float maxNormalBreathPitch = 0.0f;
        float maxHoldBreathPitch = 0.0f;
        for (int i = 0; i < 120; ++i) {
            const auto outN = normalSolver.Tick(1.0f / 60.0f, normalIn);
            const auto outH = holdSolver.Tick(1.0f / 60.0f, holdIn);
            maxNormalBreathPitch = std::max(maxNormalBreathPitch, std::fabs(outN.rawBreathingRotationDeg.pitch));
            maxHoldBreathPitch = std::max(maxHoldBreathPitch, std::fabs(outH.rawBreathingRotationDeg.pitch));
        }
        EXPECT_TRUE(maxNormalBreathPitch > 0.1f);
        EXPECT_TRUE(maxHoldBreathPitch < maxNormalBreathPitch * 0.25f);
    }
}

// -----------------------------------------------------------------------------
// Suite 8: Physics Control Recoil Torque & Ragdoll Ballistic Momentum Bounds
// -----------------------------------------------------------------------------
void TestPhysicsControlRecoilAndRagdollMomentum() {
    // 8A. Load actual 1954 Hill A1 weapon specs from JSON
    p54::WeaponDatabase db;
    const auto loadRes = p54::JsonDataLoader::LoadWeaponDatabaseFromFile(
        DataPath("weapons-1954-hill-a1.json"), db);
    EXPECT_TRUE(loadRes.success);

    const p54::WeaponSpec* mosin = db.FindById("WPN_MosinM44");
    const p54::WeaponSpec* mat49 = db.FindById("WPN_MAT49");
    const p54::WeaponSpec* ppsh = db.FindById("WPN_PPSh41");
    const p54::WeaponSpec* mas36 = db.FindById("WPN_MAS36");
    EXPECT_TRUE(mosin != nullptr && mat49 != nullptr && ppsh != nullptr && mas36 != nullptr);

    const p54::WeaponSpec* firearms[] = {mosin, mat49, ppsh, mas36};
    for (const p54::WeaponSpec* w : firearms) {
        if (!w) continue;
        p54::SpineRecoilImpulseInput standIn;
        standIn.kickBackCm = w->recoil.kickBackCm;
        standIn.pitchKickDeg = w->recoil.pitchKickDeg;
        standIn.yawKickDeg = w->recoil.yawKickMaxDeg;
        standIn.rollSnapDeg = w->recoil.rollSnapMaxDeg;
        standIn.weaponWeightKg = w->weaponWeightKg;
        standIn.stance = p54::Stance::Standing;
        standIn.adsAlpha = 0.0f;

        p54::SpineRecoilImpulseInput crouchIn = standIn;
        crouchIn.stance = p54::Stance::Crouch;

        p54::SpineRecoilImpulseInput proneIn = standIn;
        proneIn.stance = p54::Stance::Prone;

        p54::SpineRecoilImpulseInput adsIn = standIn;
        adsIn.adsAlpha = 1.0f;

        const auto standOut = p54::ComputeSpineRecoilImpulse(standIn);
        const auto crouchOut = p54::ComputeSpineRecoilImpulse(crouchIn);
        const auto proneOut = p54::ComputeSpineRecoilImpulse(proneIn);
        const auto adsOut = p54::ComputeSpineRecoilImpulse(adsIn);

        EXPECT_TRUE(standOut.IsFinite() && crouchOut.IsFinite() && proneOut.IsFinite() && adsOut.IsFinite());
        EXPECT_TRUE(proneOut.spine03AngularImpulseDegPerSec.x < crouchOut.spine03AngularImpulseDegPerSec.x);
        EXPECT_TRUE(crouchOut.spine03AngularImpulseDegPerSec.x < standOut.spine03AngularImpulseDegPerSec.x);
        EXPECT_TRUE(adsOut.spine03AngularImpulseDegPerSec.x < standOut.spine03AngularImpulseDegPerSec.x);
        EXPECT_TRUE(adsOut.spine03AngularStrength > standOut.spine03AngularStrength);
        EXPECT_TRUE(standOut.spine03AngularStrength >= 8.0f && standOut.spine03AngularStrength <= 45.0f);
        EXPECT_TRUE(standOut.clavicleRAngularStrength >= 10.0f && standOut.clavicleRAngularStrength <= 55.0f);
        EXPECT_TRUE(standOut.spine03AngularDampingRatio >= 0.65f && standOut.spine03AngularDampingRatio <= 1.15f);
        EXPECT_TRUE(standOut.clavicleRAngularDampingRatio >= 0.65f && standOut.clavicleRAngularDampingRatio <= 1.15f);
    }

    // Mosin-Nagant M44 full-power 7.62x54mmR hits shoulder harder than 9x19mm MAT-49
    if (mosin && mat49) {
        p54::SpineRecoilImpulseInput mIn;
        mIn.kickBackCm = mosin->recoil.kickBackCm;
        mIn.pitchKickDeg = mosin->recoil.pitchKickDeg;
        mIn.weaponWeightKg = mosin->weaponWeightKg;

        p54::SpineRecoilImpulseInput sIn;
        sIn.kickBackCm = mat49->recoil.kickBackCm;
        sIn.pitchKickDeg = mat49->recoil.pitchKickDeg;
        sIn.weaponWeightKg = mat49->weaponWeightKg;

        const auto mOut = p54::ComputeSpineRecoilImpulse(mIn);
        const auto sOut = p54::ComputeSpineRecoilImpulse(sIn);
        EXPECT_TRUE(mOut.spine03AngularImpulseDegPerSec.x > sOut.spine03AngularImpulseDegPerSec.x * 1.5f);
        EXPECT_TRUE(mOut.clavicleRAngularImpulseDegPerSec.x > sOut.clavicleRAngularImpulseDegPerSec.x * 1.5f);
    }

    // 8B. Lethal ballistic momentum transfer (Impulse = MassKg * VelocityMPS * 0.42) across all 7 hit bones
    const p54::RagdollHitBone allBones[] = {
        p54::RagdollHitBone::Head,
        p54::RagdollHitBone::Spine03,
        p54::RagdollHitBone::Pelvis,
        p54::RagdollHitBone::ThighL,
        p54::RagdollHitBone::ThighR,
        p54::RagdollHitBone::UpperArmL,
        p54::RagdollHitBone::UpperArmR
    };
    const char* expectedBoneNames[] = {
        "head", "spine_03", "pelvis", "thigh_l", "thigh_r", "upperarm_l", "upperarm_r"
    };

    struct CaliberSample {
        float massKg;
        float velocityMPS;
    };
    const CaliberSample calibers[] = {
        {0.0080f, 390.0f},   // 9x19mm MAT-49
        {0.0055f, 488.0f},   // 7.62x25mm PPSh-41
        {0.0096f, 820.0f},   // 7.62x54mmR Mosin M44
        {0.0090f, 820.0f}    // 7.5x54mm MAS-36
    };

    for (size_t bIdx = 0; bIdx < 7; ++bIdx) {
        EXPECT_TRUE(std::strcmp(p54::GetCanonicalRagdollBoneName(allBones[bIdx]), expectedBoneNames[bIdx]) == 0);

        for (const auto& cal : calibers) {
            p54::RagdollImpactInput impIn;
            impIn.projectileMassKg = cal.massKg;
            impIn.velocityMPS = cal.velocityMPS;
            impIn.retainedEnergyRatio = 1.0f;
            impIn.impactDirection = {0.8f, 0.6f, 0.0f};
            impIn.hitBone = allBones[bIdx];

            const auto impOut = p54::ComputeRagdollImpactImpulse(impIn);
            const float expectedBase = cal.massKg * cal.velocityMPS * 0.42f;

            EXPECT_TRUE(impOut.IsFinite());
            EXPECT_NEAR(impOut.baseMomentumNs, expectedBase, 1e-5f);
            EXPECT_TRUE(!impOut.wasClampedToSafetyCeiling);
            EXPECT_NEAR(impOut.impulseVectorNs.Length(), impOut.linearImpulseMagnitudeNs, 1e-4f);
            EXPECT_NEAR(impOut.ue5ImpulseKgCmPerSec.Length(), impOut.linearImpulseMagnitudeNs * 100.0f, 1e-2f);
            EXPECT_TRUE(impOut.linearImpulseMagnitudeNs > 0.0f &&
                        impOut.linearImpulseMagnitudeNs <= p54::kMaxSafeRagdollImpulseNs);
        }
    }

    // Wall-penetrated round transfers strictly lower momentum than un-penetrated round
    {
        p54::RagdollImpactInput fullHit;
        fullHit.projectileMassKg = 0.0096f;
        fullHit.velocityMPS = 820.0f;
        fullHit.retainedEnergyRatio = 1.0f;
        fullHit.hitBone = p54::RagdollHitBone::Spine03;

        p54::RagdollImpactInput wallBangHit = fullHit;
        wallBangHit.retainedEnergyRatio = 0.25f;

        const auto outFull = p54::ComputeRagdollImpactImpulse(fullHit);
        const auto outWall = p54::ComputeRagdollImpactImpulse(wallBangHit);
        EXPECT_NEAR(outWall.linearImpulseMagnitudeNs, outFull.linearImpulseMagnitudeNs * 0.5f, 1e-4f);
    }

    // Extreme 960 kg TNT blast clamps cleanly to safety ceiling (no ragdoll orbit glitch)
    {
        p54::RagdollImpactInput blastIn;
        blastIn.projectileMassKg = 960.0f;
        blastIn.velocityMPS = 1200.0f;
        blastIn.hitBone = p54::RagdollHitBone::Pelvis;
        blastIn.isExplosiveBlast = true;

        const auto blastOut = p54::ComputeRagdollImpactImpulse(blastIn);
        EXPECT_TRUE(blastOut.IsFinite());
        EXPECT_TRUE(blastOut.wasClampedToSafetyCeiling);
        EXPECT_NEAR(blastOut.linearImpulseMagnitudeNs, p54::kMaxSafeRagdollImpulseNs, 1e-3f);
        EXPECT_NEAR(blastOut.ue5ImpulseKgCmPerSec.Length(), p54::kMaxSafeRagdollImpulseNs * 100.0f, 1e-1f);
    }

    // NaN / negative inputs to recoil and ragdoll solvers never produce NaN
    {
        const float qnan = std::numeric_limits<float>::quiet_NaN();
        p54::SpineRecoilImpulseInput badRecoil;
        badRecoil.kickBackCm = qnan;
        badRecoil.pitchKickDeg = qnan;
        badRecoil.weaponWeightKg = -5.0f;
        EXPECT_TRUE(p54::ComputeSpineRecoilImpulse(badRecoil).IsFinite());

        p54::RagdollImpactInput badRagdoll;
        badRagdoll.projectileMassKg = qnan;
        badRagdoll.velocityMPS = -100.0f;
        badRagdoll.impactDirection = {qnan, 0.0f, 0.0f};
        const auto badOut = p54::ComputeRagdollImpactImpulse(badRagdoll);
        EXPECT_TRUE(badOut.IsFinite());
        EXPECT_NEAR(badOut.linearImpulseMagnitudeNs, 0.0f, 1e-5f);
    }
}

}  // namespace

int main() {
    TestTwoBoneIKWorkspaceAccuracy();
    TestTwoBoneIKSingularitiesAndClamping();
    TestDualArmWeaponGripAndMagCheck();
    TestSpineTwistConservationAndLean();
    TestProne360Crawl();
    TestLandingDipConvergence120Vs20FPS();
    TestLocomotionGaitBreathingAndComfortScaling();
    TestPhysicsControlRecoilAndRagdollMomentum();

    std::cout << "====================================================================\n";
    std::cout << "Project: 54 True-FP IK & Physics Control Core Unit Test Suite\n";
    std::cout << "  Assertions Executed : " << gAssertionsRun << "\n";
    std::cout << "  Assertions Failed   : " << gAssertionsFailed << "\n";
    std::cout << "  Status              : " << (gAssertionsFailed == 0 ? "PASS" : "FAIL") << "\n";
    std::cout << "====================================================================\n";

    return (gAssertionsFailed == 0) ? EXIT_SUCCESS : EXIT_FAILURE;
}
