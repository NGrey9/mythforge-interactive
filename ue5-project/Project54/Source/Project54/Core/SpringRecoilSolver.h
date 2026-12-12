#pragma once

#include "GameplayTypes.h"

namespace p54 {

struct SpringAxisState {
    float position = 0.0f;
    float velocity = 0.0f;
    float target = 0.0f;
};

struct RecoilFireContext {
    Stance stance = Stance::Standing;
    float adsAlpha = 0.0f;         // [0, 1]
    bool isMoving = false;
    bool isBipodDeployed = false;
    float suppression01 = 0.0f;    // [0, 1] (maps Suppression 0..100 -> 0..1)
};

struct LocomotionCameraInput {
    float speedCmPerSec = 0.0f;
    float maxSprintSpeedCmPerSec = 520.0f;
    float heartRateBPM = 72.0f;        // [72, 165]
    float suppression01 = 0.0f;        // [0, 1]
    float stamina01 = 1.0f;            // [0, 1] (<0.30 amplifies ADS breathing sway 1.6x)
    float adsAlpha = 0.0f;             // [0, 1]
    float leanAlpha = 0.0f;            // [-1, +1] (-1 Left, +1 Right)
    float cameraStabilityMode = 1.0f;  // P0 Comfort slider strictly clamped to [0.15, 1.0]
    bool isHoldingBreath = false;
};

struct SpringRecoilOutput {
    // 100% physical 3D weapon recoil + sway (NEVER nerfed by CameraStabilityMode for combat parity)
    Vec3 weaponLocationOffsetCm{0.0f, 0.0f, 0.0f};
    RotatorDeg weaponRotationOffsetDeg{0.0f, 0.0f, 0.0f};

    // Camera-side punch, Perlin locomotion bob, heartbeat tremor & lean roll
    // STRICTLY scaled by CameraStabilityMode in [0.15, 1.0]
    Vec3 cameraBobOffsetCm{0.0f, 0.0f, 0.0f};
    RotatorDeg cameraRotationOffsetDeg{0.0f, 0.0f, 0.0f};

    // Barrel cordite smoke obscuration [0, 1] (thickens during sustained PPSh-41 / M44 fire)
    float corditeSmokeDensity = 0.0f;

    bool IsFinite() const {
        return weaponLocationOffsetCm.IsFinite() &&
               weaponRotationOffsetDeg.IsFinite() &&
               cameraBobOffsetCm.IsFinite() &&
               cameraRotationOffsetDeg.IsFinite() &&
               std::isfinite(corditeSmokeDensity);
    }
};

class P54_CORE_API SpringRecoilSolver {
public:
    SpringRecoilSolver() = default;
    explicit SpringRecoilSolver(uint32_t rngSeed);

    void ConfigureFromWeapon(const WeaponSpec& spec);
    void SetRecoilProfile(const RecoilProfileSpec& profile, float smokePerShot = 0.05f);
    void SetSeed(uint32_t rngSeed);
    void Reset();

    // Injects 6-DOF physical kick + camera punch velocity impulses
    void ApplyFireImpulse(const RecoilFireContext& ctx);

    // Injects blast shockwave into camera punch spring (e.g., OF-37 grenade or 960 kg TNT)
    void ApplyExplosionShockwave(float pitchPunchDeg, float rollPunchDeg);

    // Advances 6-DOF weapon spring + 2-DOF camera punch + 2-octave Perlin locomotion bob
    // Fixed substep cap MaxSubstepDt <= 0.008333s guarantees NaN-free stability at 20..120+ FPS
    SpringRecoilOutput Tick(float deltaTimeSec, const LocomotionCameraInput& locoInput);

    // Mathematical verification helpers for unit tests & QA gates
    static float ComputeDampingRatio(float stiffnessK, float dampingC);
    static bool IsDampingRatioValid(float zeta);
    static bool IsSchurCohnStable(float stiffnessK, float dampingC, float dtSec);
    static float Perlin1D(float x);
    static float TwoOctavePerlin(float x);

    const RecoilProfileSpec& GetProfile() const { return profile_; }
    float GetCorditeSmokeDensity() const { return corditeSmokeDensity_; }

private:
    static float ComputeVelocityForPeakAmplitude(float peakAmplitude, float stiffnessK, float dampingC);
    static void StepSpringAxis(SpringAxisState& axis, float stiffnessK, float dampingC, float dtSec);

    RecoilProfileSpec profile_{};
    float smokePerShot_ = 0.05f;
    float corditeSmokeDensity_ = 0.0f;

    // 6-DOF weapon spring states: [X, Y, Z] in cm and [Pitch, Yaw, Roll] in deg
    SpringAxisState transX_{};
    SpringAxisState transY_{};
    SpringAxisState transZ_{};
    SpringAxisState rotPitch_{};
    SpringAxisState rotYaw_{};
    SpringAxisState rotRoll_{};

    // 2-DOF camera punch spring states (scaled by CameraStabilityMode on output)
    SpringAxisState camPunchPitch_{};
    SpringAxisState camPunchRoll_{};

    // Deterministic Perlin locomotion / breathing phase accumulators
    float locoPhase_ = 0.0f;
    float breathPhase_ = 0.0f;
    float heartPhase_ = 0.0f;
    uint32_t rngState_ = 0x541954A1u;
};

}  // namespace p54
