#pragma once

#include "GameplayTypes.h"

namespace p54 {

struct FreeAimConfig {
    float hipfireMaxYawDeg = 11.0f;
    float hipfireMaxPitchDeg = 8.0f;
    float adsMaxYawDeg = 2.5f;
    float adsMaxPitchDeg = 2.0f;

    float cameraTurnLagSpeed = 7.5f;
    float weaponInterpSpeed = 18.0f;
    float autoCenterRateHipfire = 1.8f;
    float autoCenterRateADS = 0.4f;
    float autoCenterIdleDelaySec = 0.15f;

    // Outer 35% rim (r in [0.65, 1.0]) triggers proportional torso pull
    float softRimStartRatio = 0.65f;
    float softRimPullStrength = 0.18f;

    static FreeAimConfig FromWeaponSpec(const WeaponSpec& spec) {
        FreeAimConfig cfg;
        cfg.hipfireMaxYawDeg = spec.deadzoneHipfire.yawDeg;
        cfg.hipfireMaxPitchDeg = spec.deadzoneHipfire.pitchDeg;
        cfg.adsMaxYawDeg = spec.deadzoneADS.yawDeg;
        cfg.adsMaxPitchDeg = spec.deadzoneADS.pitchDeg;
        return cfg;
    }
};

struct FreeAimInput {
    float lookDeltaYawDeg = 0.0f;
    float lookDeltaPitchDeg = 0.0f;
    float adsAlpha = 0.0f;  // [0, 1] smooth ADS transition progress
};

struct FreeAimOutput {
    // Authoritative wrist aim offset strictly inside current deadzone ellipse
    Vec2 weaponAimOffsetDeg{0.0f, 0.0f};
    // Smoothed visual wrist offset (WeaponInterpSpeed = 18.0), also clamped inside ellipse
    Vec2 smoothedWeaponAimDeg{0.0f, 0.0f};

    // Exact per-tick overflow transferred out of wrist deadzone (strict input conservation)
    Vec2 rawOverflowDeg{0.0f, 0.0f};
    // Lag-smoothed per-tick controller turn delta for UE5 AddControllerYaw/PitchInput
    Vec2 appliedTorsoTurnDeg{0.0f, 0.0f};
    // Remaining queued torso turn inertia waiting to drain
    Vec2 pendingTorsoTurnDeg{0.0f, 0.0f};

    float currentMaxYawDeg = 11.0f;
    float currentMaxPitchDeg = 8.0f;
    float normalizedEllipseRadius = 0.0f;
    bool softRimActive = false;
    bool autoCenterActive = false;
};

class P54_CORE_API FreeAimController {
public:
    FreeAimController() = default;
    explicit FreeAimController(const FreeAimConfig& config);

    void SetConfig(const FreeAimConfig& config);
    void ConfigureFromWeapon(const WeaponSpec& spec);
    void Reset();

    // Frame-rate independent per-tick update (safe from 120 FPS down to 20 FPS spikes)
    FreeAimOutput Tick(const FreeAimInput& input, float deltaTimeSec);

    const FreeAimConfig& GetConfig() const { return config_; }
    Vec2 GetWeaponAimOffsetDeg() const { return weaponAimOffset_; }
    Vec2 GetSmoothedWeaponAimDeg() const { return smoothedWeaponAim_; }
    Vec2 GetPendingTorsoTurnDeg() const { return pendingTorsoTurn_; }
    float GetInputIdleSec() const { return inputIdleSec_; }

private:
    static Vec2 ClampToEllipse(Vec2 offset, float maxYaw, float maxPitch);

    FreeAimConfig config_{};
    Vec2 weaponAimOffset_{0.0f, 0.0f};
    Vec2 smoothedWeaponAim_{0.0f, 0.0f};
    Vec2 pendingTorsoTurn_{0.0f, 0.0f};
    float inputIdleSec_ = 0.0f;
};

}  // namespace p54
