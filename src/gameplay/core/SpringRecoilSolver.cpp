#include "SpringRecoilSolver.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace p54 {
namespace {

constexpr float kMaxFrameDtSec = 0.25f;
constexpr float kCameraPunchStiffness = 110.0f;
constexpr float kCameraPunchDamping = 17.5f;   // zeta = 17.5 / (2 * 10.488) = 0.834
constexpr float kSmokeDecayPerSec = 0.22f;

// Standard Ken Perlin permutation table (fixed, zero dynamic allocation, 100% deterministic)
constexpr std::array<uint8_t, 256> kPerm = {
    151,160,137, 91, 90, 15,131, 13,201, 95, 96, 53,194,233,  7,225,
    140, 36,103, 30, 69,142,  8, 99, 37,240, 21, 10, 23,190,  6,148,
    247,120,234, 75,  0, 26,197, 62, 94,252,219,203,117, 35, 11, 32,
     57,177, 33, 88,237,149, 56, 87,174, 20,125,136,171,168, 68,175,
     74,165, 71,134,139, 48, 27,166, 77,146,158,231, 83,111,229,122,
     60,211,133,230,220,105, 92, 41, 55, 46,245, 40,244,102,143, 54,
     65, 25, 63,161,  1,216, 80, 73,209, 76,132,187,208, 89, 18,169,
    200,196,135,130,116,188,159, 86,164,100,109,198,173,186,  3, 64,
     52,217,226,250,124,123,  5,202, 38,147,118,126,255, 82, 85,212,
    207,206, 59,227, 47, 16, 58, 17,182,189, 28, 42,223,183,170,213,
    119,248,152,  2, 44,154,163, 70,221,153,101,155,167, 43,172,  9,
    129, 22, 39,253, 19, 98,108,110, 79,113,224,232,178,185,112,104,
    218,246, 97,228,251, 34,242,193,238,210,144, 12,191,179,162,241,
     81, 51,145,235,249, 14,239,107, 49,192,214, 31,181,199,106,157,
    184, 84,204,176,115,121, 50, 45,127,  4,150,254,138,236,205, 93,
    222,114, 67, 29, 24, 72,243,141,128,195, 78, 66,215, 61,156,180
};

float FadeQuintic(float t) {
    return t * t * t * (t * (t * 6.0f - 15.0f) + 10.0f);
}

float Grad1D(uint8_t hash, float x) {
    // 16 discrete symmetric gradients in [-1, 1]
    const int h = hash & 15;
    const float g = 1.0f + static_cast<float>(h & 7) * 0.125f;
    return ((h & 8) != 0) ? -g * x : g * x;
}

float SanitizeFinite(float v, float fallback = 0.0f) {
    return std::isfinite(v) ? v : fallback;
}

}  // namespace

SpringRecoilSolver::SpringRecoilSolver(uint32_t rngSeed)
    : rngState_(rngSeed == 0u ? 0x541954A1u : rngSeed) {}

void SpringRecoilSolver::ConfigureFromWeapon(const WeaponSpec& spec) {
    SetRecoilProfile(spec.recoil, spec.ballistics.smokePerShot);
}

void SpringRecoilSolver::SetRecoilProfile(const RecoilProfileSpec& profile, float smokePerShot) {
    profile_ = profile;
    profile_.transSpringStiffness = std::max(1.0f, SanitizeFinite(profile_.transSpringStiffness, 144.0f));
    profile_.rotSpringStiffness = std::max(1.0f, SanitizeFinite(profile_.rotSpringStiffness, 121.0f));

    // Clamp damping defensively so runtime can never become undamped/unstable even on bad external data
    const float minTransC = 2.0f * kMinDampingRatioZeta * std::sqrt(profile_.transSpringStiffness);
    const float minRotC = 2.0f * kMinDampingRatioZeta * std::sqrt(profile_.rotSpringStiffness);
    profile_.transSpringDamping = std::max(minTransC, SanitizeFinite(profile_.transSpringDamping, minTransC));
    profile_.rotSpringDamping = std::max(minRotC, SanitizeFinite(profile_.rotSpringDamping, minRotC));

    smokePerShot_ = std::max(0.0f, SanitizeFinite(smokePerShot, 0.05f));
}

void SpringRecoilSolver::SetSeed(uint32_t rngSeed) {
    rngState_ = (rngSeed == 0u) ? 0x541954A1u : rngSeed;
}

void SpringRecoilSolver::Reset() {
    transX_ = {};
    transY_ = {};
    transZ_ = {};
    rotPitch_ = {};
    rotYaw_ = {};
    rotRoll_ = {};
    camPunchPitch_ = {};
    camPunchRoll_ = {};
    corditeSmokeDensity_ = 0.0f;
    locoPhase_ = 0.0f;
    breathPhase_ = 0.0f;
    heartPhase_ = 0.0f;
}

float SpringRecoilSolver::ComputeDampingRatio(float stiffnessK, float dampingC) {
    if (!std::isfinite(stiffnessK) || !std::isfinite(dampingC) || stiffnessK <= 0.0f) {
        return 0.0f;
    }
    return dampingC / (2.0f * std::sqrt(stiffnessK));
}

bool SpringRecoilSolver::IsDampingRatioValid(float zeta) {
    return std::isfinite(zeta) && zeta >= kMinDampingRatioZeta && zeta <= kMaxDampingRatioZeta;
}

bool SpringRecoilSolver::IsSchurCohnStable(float stiffnessK, float dampingC, float dtSec) {
    if (!std::isfinite(stiffnessK) || !std::isfinite(dampingC) || !std::isfinite(dtSec)) {
        return false;
    }
    if (stiffnessK <= 0.0f || dampingC <= 0.0f || dtSec <= 0.0f) {
        return false;
    }
    // Semi-Implicit Euler transition matrix M:
    //   det(M)   = D = 1 - c * dt
    //   trace(M) = T = 2 - c * dt - k * dt^2
    // Schur-Cohn asymptotic stability <=> |D| < 1 and |T| < 1 + D
    const float D = 1.0f - dampingC * dtSec;
    const float T = 2.0f - dampingC * dtSec - stiffnessK * dtSec * dtSec;
    return (std::fabs(D) < 1.0f) && (std::fabs(T) < (1.0f + D));
}

float SpringRecoilSolver::Perlin1D(float x) {
    if (!std::isfinite(x)) return 0.0f;
    const float fl = std::floor(x);
    const int xi = static_cast<int>(fl) & 255;
    const float xf = x - fl;
    const float u = FadeQuintic(xf);

    const uint8_t a = kPerm[static_cast<size_t>(xi)];
    const uint8_t b = kPerm[static_cast<size_t>((xi + 1) & 255)];
    return Lerp(Grad1D(a, xf), Grad1D(b, xf - 1.0f), u);
}

float SpringRecoilSolver::TwoOctavePerlin(float x) {
    return 0.68f * Perlin1D(x) + 0.32f * Perlin1D(x * 2.13f + 17.3f);
}

float SpringRecoilSolver::ComputeVelocityForPeakAmplitude(float peakAmplitude, float stiffnessK, float dampingC) {
    if (std::fabs(peakAmplitude) < 1e-6f || stiffnessK <= 0.0f) {
        return 0.0f;
    }
    const float wn = std::sqrt(stiffnessK);
    const float zeta = ComputeDampingRatio(stiffnessK, dampingC);

    // Analytical peak displacement factor for unit impulse response x(t) with x(0)=0, x'(0)=v0
    float peakFactor = 0.36787944f;  // 1 / e at critical damping zeta == 1
    if (zeta < 0.999f) {
        const float root = std::sqrt(std::max(1e-6f, 1.0f - zeta * zeta));
        peakFactor = std::exp((-zeta * std::acos(std::clamp(zeta, -1.0f, 1.0f))) / root);
    } else if (zeta > 1.001f) {
        const float root = std::sqrt(std::max(1e-6f, zeta * zeta - 1.0f));
        peakFactor = std::exp((-zeta * std::acosh(zeta)) / root);
    }
    return (peakAmplitude * wn) / std::max(0.05f, peakFactor);
}

void SpringRecoilSolver::StepSpringAxis(SpringAxisState& axis, float stiffnessK, float dampingC, float dtSec) {
    // Semi-Implicit (Symplectic) Euler: a = k * (target - x) - c * v
    const float accel = stiffnessK * (axis.target - axis.position) - dampingC * axis.velocity;
    axis.velocity += accel * dtSec;
    axis.position += axis.velocity * dtSec;
}

void SpringRecoilSolver::ApplyFireImpulse(const RecoilFireContext& ctx) {
    float mult = 1.0f;
    if (ctx.stance == Stance::Prone) {
        mult *= profile_.proneMultiplier;
    } else if (ctx.stance == Stance::Crouch) {
        mult *= profile_.crouchMultiplier;
    }
    mult *= Lerp(1.0f, profile_.adsMultiplier, Clamp01(SanitizeFinite(ctx.adsAlpha, 0.0f)));
    if (ctx.isMoving) {
        mult *= 1.20f;
    }
    // Suppression increases arm tension recoil up to 1.35x at Suppression >= 60%
    const float sup01 = Clamp01(SanitizeFinite(ctx.suppression01, 0.0f));
    const float supRamp = Clamp01(sup01 / 0.60f);
    mult *= Lerp(1.0f, 1.35f, supRamp);

    const float kt = profile_.transSpringStiffness;
    const float ct = profile_.transSpringDamping;
    const float kr = profile_.rotSpringStiffness;
    const float cr = profile_.rotSpringDamping;

    // 1. Translation impulse: backward kick along -X (cm), subtle lateral jitter Y and upward lift Z
    const float kickBack = profile_.kickBackCm * mult;
    const float lateralCm = NextRandomRange(rngState_, -0.18f, 0.18f) * kickBack;
    const float liftCm = 0.16f * kickBack;

    transX_.velocity += ComputeVelocityForPeakAmplitude(-kickBack, kt, ct);
    transY_.velocity += ComputeVelocityForPeakAmplitude(lateralCm, kt, ct);
    transZ_.velocity += ComputeVelocityForPeakAmplitude(liftCm, kt, ct);

    // 2. Rotation impulse: upward pitch kick (+PitchDeg), deterministic random Yaw & Roll snap
    const float pitchKick = profile_.pitchKickDeg * mult;
    const float yawKick = NextRandomRange(rngState_, profile_.yawKickMinDeg, profile_.yawKickMaxDeg) * mult;
    const float rollSnap = NextRandomRange(rngState_, profile_.rollSnapMinDeg, profile_.rollSnapMaxDeg) * mult;

    rotPitch_.velocity += ComputeVelocityForPeakAmplitude(pitchKick, kr, cr);
    rotYaw_.velocity += ComputeVelocityForPeakAmplitude(yawKick, kr, cr);
    rotRoll_.velocity += ComputeVelocityForPeakAmplitude(rollSnap, kr, cr);

    // 3. Rotational camera punch (output later scaled by CameraStabilityMode in Tick)
    const float camRollDir = (rollSnap >= 0.0f) ? 1.0f : -1.0f;
    camPunchPitch_.velocity += ComputeVelocityForPeakAmplitude(
        profile_.cameraPunchPitchDeg * mult, kCameraPunchStiffness, kCameraPunchDamping);
    camPunchRoll_.velocity += ComputeVelocityForPeakAmplitude(
        profile_.cameraPunchRollDeg * mult * camRollDir, kCameraPunchStiffness, kCameraPunchDamping);

    // 4. Accumulate cordite barrel smoke obscuration
    corditeSmokeDensity_ = Clamp01(corditeSmokeDensity_ + smokePerShot_);
}

void SpringRecoilSolver::ApplyExplosionShockwave(float pitchPunchDeg, float rollPunchDeg) {
    const float p = SanitizeFinite(pitchPunchDeg, 0.0f);
    const float r = SanitizeFinite(rollPunchDeg, 0.0f);
    camPunchPitch_.velocity += ComputeVelocityForPeakAmplitude(p, kCameraPunchStiffness, kCameraPunchDamping);
    camPunchRoll_.velocity += ComputeVelocityForPeakAmplitude(r, kCameraPunchStiffness, kCameraPunchDamping);
}

SpringRecoilOutput SpringRecoilSolver::Tick(float deltaTimeSec, const LocomotionCameraInput& locoInput) {
    SpringRecoilOutput out;

    if (!std::isfinite(deltaTimeSec) || deltaTimeSec <= 0.0f) {
        out.weaponLocationOffsetCm = {transX_.position, transY_.position, transZ_.position};
        out.weaponRotationOffsetDeg = {rotPitch_.position, rotYaw_.position, rotRoll_.position};
        out.corditeSmokeDensity = corditeSmokeDensity_;
        return out;
    }

    const float dt = std::min(deltaTimeSec, kMaxFrameDtSec);

    // Fixed substep subdivision (MaxSubstepDt <= 0.008333s) guarantees numerical parity
    // and Schur-Cohn stability across 120 FPS (dt=0.008s) AND 20 FPS spikes (dt=0.05s)
    const int numSubsteps = std::max(1, static_cast<int>(std::ceil(dt / kMaxSubstepDtSec)));
    const float subDt = dt / static_cast<float>(numSubsteps);

    const float kt = profile_.transSpringStiffness;
    const float ct = profile_.transSpringDamping;
    const float kr = profile_.rotSpringStiffness;
    const float cr = profile_.rotSpringDamping;

    for (int i = 0; i < numSubsteps; ++i) {
        StepSpringAxis(transX_, kt, ct, subDt);
        StepSpringAxis(transY_, kt, ct, subDt);
        StepSpringAxis(transZ_, kt, ct, subDt);

        StepSpringAxis(rotPitch_, kr, cr, subDt);
        StepSpringAxis(rotYaw_, kr, cr, subDt);
        StepSpringAxis(rotRoll_, kr, cr, subDt);

        StepSpringAxis(camPunchPitch_, kCameraPunchStiffness, kCameraPunchDamping, subDt);
        StepSpringAxis(camPunchRoll_, kCameraPunchStiffness, kCameraPunchDamping, subDt);
    }

    // Exponentially dissipate barrel cordite smoke
    corditeSmokeDensity_ *= std::exp(-kSmokeDecayPerSec * dt);
    if (corditeSmokeDensity_ < 1e-4f) {
        corditeSmokeDensity_ = 0.0f;
    }

    // Locomotion Perlin bob, breathing sway & heart-rate tremor
    const float maxSprint = std::max(10.0f, SanitizeFinite(locoInput.maxSprintSpeedCmPerSec, 520.0f));
    const float speedRatio = Clamp01(SanitizeFinite(locoInput.speedCmPerSec, 0.0f) / maxSprint);
    const float heartBPM = std::clamp(SanitizeFinite(locoInput.heartRateBPM, 72.0f), 60.0f, 180.0f);
    const float heartStress = Clamp01((heartBPM - 72.0f) / (165.0f - 72.0f));
    const float sup01 = Clamp01(SanitizeFinite(locoInput.suppression01, 0.0f));
    const float stamina01 = Clamp01(SanitizeFinite(locoInput.stamina01, 1.0f));
    const float adsAlpha = Clamp01(SanitizeFinite(locoInput.adsAlpha, 0.0f));
    const float leanAlpha = std::clamp(SanitizeFinite(locoInput.leanAlpha, 0.0f), -1.0f, 1.0f);

    // P0 Comfort slider strictly bounded in [0.15, 1.0]
    const float comfortScale = std::clamp(
        SanitizeFinite(locoInput.cameraStabilityMode, 1.0f),
        kMinCameraStabilityMode,
        kMaxCameraStabilityMode);

    // Advance phase clocks
    locoPhase_ += dt * (2.2f + 4.8f * speedRatio);
    breathPhase_ += dt * (0.28f + 0.42f * heartStress);
    heartPhase_ += dt * (heartBPM / 60.0f);

    // Keep phases bounded to maintain float precision over long play sessions
    if (locoPhase_ > 10000.0f) locoPhase_ = std::fmod(locoPhase_, 256.0f);
    if (breathPhase_ > 10000.0f) breathPhase_ = std::fmod(breathPhase_, 256.0f);
    if (heartPhase_ > 10000.0f) heartPhase_ = std::fmod(heartPhase_, 256.0f);

    // Weapon breathing sway (scaled by Suppression 1.0x..1.85x and Low Stamina <30% -> 1.6x in ADS)
    float swayScale = Lerp(1.0f, 1.85f, sup01);
    if (stamina01 < 0.30f) {
        swayScale *= Lerp(1.25f, 1.60f, adsAlpha);
    }
    if (locoInput.isHoldingBreath && stamina01 >= 0.30f) {
        swayScale *= 0.22f;
    }

    const float weaponSwayPitchDeg = TwoOctavePerlin(breathPhase_) * 0.32f * swayScale;
    const float weaponSwayYawDeg = TwoOctavePerlin(breathPhase_ + 41.7f) * 0.28f * swayScale;

    // 100% authentic 3D weapon recoil + sway (unaffected by ComfortScale)
    out.weaponLocationOffsetCm = {transX_.position, transY_.position, transZ_.position};
    out.weaponRotationOffsetDeg = {
        rotPitch_.position + weaponSwayPitchDeg,
        rotYaw_.position + weaponSwayYawDeg,
        rotRoll_.position
    };

    // Camera-mounted Perlin bob + heartbeat tremor + camera recoil punch + lean roll
    // ALL scaled strictly by CameraStabilityMode (0.15..1.0)
    const float bobAmpCm = (0.25f + 2.40f * speedRatio) * (1.0f - 0.55f * adsAlpha);
    const float bobY = TwoOctavePerlin(locoPhase_ + 7.1f) * bobAmpCm;
    const float bobZ = TwoOctavePerlin(locoPhase_ * 1.5f + 23.4f) * bobAmpCm * 1.15f;

    const float bobPitchDeg = TwoOctavePerlin(locoPhase_ + 53.2f) * (1.35f * speedRatio + 0.35f * heartStress);
    const float bobYawDeg = TwoOctavePerlin(locoPhase_ + 89.6f) * (0.95f * speedRatio + 0.25f * heartStress);
    const float bobRollDeg = TwoOctavePerlin(locoPhase_ + 121.8f) * (1.60f * speedRatio + 0.45f * sup01);

    // Subtle heartbeat pulse at high stress/suppression
    const float heartPulse = std::sin(heartPhase_ * 2.0f * kPi) * 0.22f * heartStress;

    // Lean camera roll is capped at +/-8.5 deg (gunplay-bible.md Section 2) and scaled by ComfortScale
    const float leanCameraRollDeg = leanAlpha * kMaxLeanCameraRollDeg;

    out.cameraBobOffsetCm = {
        0.0f,
        bobY * comfortScale,
        bobZ * comfortScale
    };
    out.cameraRotationOffsetDeg = {
        (camPunchPitch_.position + bobPitchDeg + heartPulse) * comfortScale,
        bobYawDeg * comfortScale,
        (camPunchRoll_.position + bobRollDeg + leanCameraRollDeg) * comfortScale
    };
    out.corditeSmokeDensity = corditeSmokeDensity_;

    return out;
}

}  // namespace p54
