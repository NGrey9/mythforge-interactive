#include "FreeAimController.h"

#include <algorithm>
#include <cmath>

namespace p54 {

namespace {

constexpr float kMinDeadzoneAxisDeg = 0.05f;
constexpr float kMaxFrameDtSec = 0.25f;
constexpr float kIdleInputEpsilonDeg = 1e-4f;

float SanitizeFinite(float v, float fallback = 0.0f) {
    return std::isfinite(v) ? v : fallback;
}

}  // namespace

FreeAimController::FreeAimController(const FreeAimConfig& config) {
    SetConfig(config);
}

void FreeAimController::SetConfig(const FreeAimConfig& config) {
    config_ = config;
    config_.hipfireMaxYawDeg = std::max(kMinDeadzoneAxisDeg, SanitizeFinite(config_.hipfireMaxYawDeg, 11.0f));
    config_.hipfireMaxPitchDeg = std::max(kMinDeadzoneAxisDeg, SanitizeFinite(config_.hipfireMaxPitchDeg, 8.0f));
    config_.adsMaxYawDeg = std::max(kMinDeadzoneAxisDeg, SanitizeFinite(config_.adsMaxYawDeg, 2.5f));
    config_.adsMaxPitchDeg = std::max(kMinDeadzoneAxisDeg, SanitizeFinite(config_.adsMaxPitchDeg, 2.0f));
    config_.cameraTurnLagSpeed = std::max(0.1f, SanitizeFinite(config_.cameraTurnLagSpeed, 7.5f));
    config_.weaponInterpSpeed = std::max(0.1f, SanitizeFinite(config_.weaponInterpSpeed, 18.0f));
    config_.autoCenterRateHipfire = std::max(0.0f, SanitizeFinite(config_.autoCenterRateHipfire, 1.8f));
    config_.autoCenterRateADS = std::max(0.0f, SanitizeFinite(config_.autoCenterRateADS, 0.4f));
    config_.autoCenterIdleDelaySec = std::max(0.0f, SanitizeFinite(config_.autoCenterIdleDelaySec, 0.15f));
    config_.softRimStartRatio = std::clamp(SanitizeFinite(config_.softRimStartRatio, 0.65f), 0.1f, 0.99f);
    config_.softRimPullStrength = std::max(0.0f, SanitizeFinite(config_.softRimPullStrength, 0.18f));
}

void FreeAimController::ConfigureFromWeapon(const WeaponSpec& spec) {
    SetConfig(FreeAimConfig::FromWeaponSpec(spec));
}

void FreeAimController::Reset() {
    weaponAimOffset_ = {0.0f, 0.0f};
    smoothedWeaponAim_ = {0.0f, 0.0f};
    pendingTorsoTurn_ = {0.0f, 0.0f};
    inputIdleSec_ = 0.0f;
}

Vec2 FreeAimController::ClampToEllipse(Vec2 offset, float maxYaw, float maxPitch) {
    const float u = offset.x / maxYaw;
    const float v = offset.y / maxPitch;
    const float r = std::hypot(u, v);
    if (r > 1.0f && std::isfinite(r)) {
        return {(u / r) * maxYaw, (v / r) * maxPitch};
    }
    return offset;
}

FreeAimOutput FreeAimController::Tick(const FreeAimInput& input, float deltaTimeSec) {
    FreeAimOutput out;

    const float adsAlpha = Clamp01(SanitizeFinite(input.adsAlpha, 0.0f));
    const float maxYaw = std::max(kMinDeadzoneAxisDeg, Lerp(config_.hipfireMaxYawDeg, config_.adsMaxYawDeg, adsAlpha));
    const float maxPitch = std::max(kMinDeadzoneAxisDeg, Lerp(config_.hipfireMaxPitchDeg, config_.adsMaxPitchDeg, adsAlpha));
    out.currentMaxYawDeg = maxYaw;
    out.currentMaxPitchDeg = maxPitch;

    if (!std::isfinite(deltaTimeSec) || deltaTimeSec <= 0.0f) {
        out.weaponAimOffsetDeg = weaponAimOffset_;
        out.smoothedWeaponAimDeg = smoothedWeaponAim_;
        out.pendingTorsoTurnDeg = pendingTorsoTurn_;
        out.normalizedEllipseRadius = std::hypot(weaponAimOffset_.x / maxYaw, weaponAimOffset_.y / maxPitch);
        return out;
    }

    const float dt = std::min(deltaTimeSec, kMaxFrameDtSec);
    const float dYaw = SanitizeFinite(input.lookDeltaYawDeg, 0.0f);
    const float dPitch = SanitizeFinite(input.lookDeltaPitchDeg, 0.0f);

    // 1. Add raw mouse/stick delta into wrist aim offset
    const Vec2 targetAim{weaponAimOffset_.x + dYaw, weaponAimOffset_.y + dPitch};

    // 2. Elliptical boundary projection: u^2 + v^2 <= 1
    // Any overflow outside (maxYaw, maxPitch) transfers 100% into torso/camera rotation (exact conservation)
    const float u = targetAim.x / maxYaw;
    const float v = targetAim.y / maxPitch;
    const float r = std::hypot(u, v);

    Vec2 overflow{0.0f, 0.0f};
    if (r > 1.0f) {
        const Vec2 clamped{(u / r) * maxYaw, (v / r) * maxPitch};
        overflow = targetAim - clamped;
        weaponAimOffset_ = clamped;
    } else {
        weaponAimOffset_ = targetAim;
    }

    // 3. Outer 35% soft-rim proportional pull (r > 0.65) prevents a "brick-wall" feel at deadzone edge.
    // Because softTurn is simultaneously subtracted from weaponAimOffset_ and added to overflow,
    // exact angular conservation Delta(weaponAimOffset) + overflow == LookDelta holds identically!
    if (r > config_.softRimStartRatio) {
        const float rimSpan = std::max(1e-4f, 1.0f - config_.softRimStartRatio);
        const float rimFactor = Clamp01((r - config_.softRimStartRatio) / rimSpan);
        const float pullFrac = std::min(config_.softRimPullStrength * rimFactor * dt, 1.0f);
        const Vec2 softTurn{weaponAimOffset_.x * pullFrac, weaponAimOffset_.y * pullFrac};
        overflow += softTurn;
        weaponAimOffset_ -= softTurn;
        out.softRimActive = true;
    }

    out.rawOverflowDeg = overflow;

    // 4. Queue overflow into inertia-lagged torso/camera turn (zero lost mouse samples across FPS)
    pendingTorsoTurn_ += overflow;
    const float turnAlpha = 1.0f - std::exp(-config_.cameraTurnLagSpeed * dt);
    const Vec2 appliedTurn{pendingTorsoTurn_.x * turnAlpha, pendingTorsoTurn_.y * turnAlpha};
    pendingTorsoTurn_ -= appliedTurn;
    out.appliedTorsoTurnDeg = appliedTurn;
    out.pendingTorsoTurnDeg = pendingTorsoTurn_;

    // 5. Gentle elastic auto-centering when player look input is stationary > AutoCenterIdleDelaySec
    const float inputMag = std::fabs(dYaw) + std::fabs(dPitch);
    if (inputMag < kIdleInputEpsilonDeg) {
        inputIdleSec_ += dt;
        // Avoid fighting an active ADS-shrink overflow transfer on the same tick
        if (inputIdleSec_ > config_.autoCenterIdleDelaySec && r <= 1.0f) {
            const float centerRate = Lerp(config_.autoCenterRateHipfire, config_.autoCenterRateADS, adsAlpha);
            const float decay = std::exp(-centerRate * dt);
            weaponAimOffset_ *= decay;
            out.autoCenterActive = true;
        }
    } else {
        inputIdleSec_ = 0.0f;
    }

    // 6. Snappy visual wrist interpolation strictly bounded inside active ellipse
    const float wpnAlpha = 1.0f - std::exp(-config_.weaponInterpSpeed * dt);
    smoothedWeaponAim_.x += (weaponAimOffset_.x - smoothedWeaponAim_.x) * wpnAlpha;
    smoothedWeaponAim_.y += (weaponAimOffset_.y - smoothedWeaponAim_.y) * wpnAlpha;
    smoothedWeaponAim_ = ClampToEllipse(smoothedWeaponAim_, maxYaw, maxPitch);

    out.weaponAimOffsetDeg = weaponAimOffset_;
    out.smoothedWeaponAimDeg = smoothedWeaponAim_;
    out.normalizedEllipseRadius = std::hypot(weaponAimOffset_.x / maxYaw, weaponAimOffset_.y / maxPitch);
    return out;
}

}  // namespace p54
