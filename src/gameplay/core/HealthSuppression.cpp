#include "HealthSuppression.h"

#include <algorithm>
#include <cmath>

namespace p54 {
namespace {

constexpr float kMaxFrameDtSec = 0.25f;

}  // namespace

void HealthSuppression::Reset(float maxHealth, int initialBandages) {
    maxHealth_ = std::max(1.0f, std::isfinite(maxHealth) ? maxHealth : kMaxHealth);
    health_ = maxHealth_;
    stamina_ = kMaxStamina;
    suppression_ = 0.0f;
    bandageCount_ = std::max(0, initialBandages);
    isBleeding_ = false;
    timeSinceSuppressionSec_ = 99.0f;
    timeSinceStaminaSpendSec_ = 99.0f;
    bandageRegenActive_ = false;
    bandageRegenRatePerSec_ = 0.0f;
    bandageRegenRemainingSec_ = 0.0f;
}

float HealthSuppression::GetIncomingDamageScale() const {
    return (difficultyMode_ == DifficultyDamageMode::Hardcore1954)
        ? kHardcoreIncomingScale
        : kStandardIncomingScale;
}

float HealthSuppression::ApplyDamage(float rawDamage, bool bypassDifficultyScale) {
    if (!std::isfinite(rawDamage) || rawDamage <= 0.0f || health_ <= 0.0f) {
        return 0.0f;
    }
    const float scale = bypassDifficultyScale ? 1.0f : GetIncomingDamageScale();
    const float applied = rawDamage * scale;
    health_ = std::max(0.0f, health_ - applied);

    if (health_ > 0.0f && applied >= kBleedDamageThreshold) {
        isBleeding_ = true;
        bandageRegenActive_ = false;
    }
    if (health_ <= 0.0f) {
        isBleeding_ = false;
        bandageRegenActive_ = false;
    }
    return applied;
}

void HealthSuppression::AddSuppression(float impulsePoints) {
    if (!std::isfinite(impulsePoints) || impulsePoints <= 0.0f) {
        return;
    }
    suppression_ = std::clamp(suppression_ + impulsePoints, 0.0f, kMaxSuppression);
    timeSinceSuppressionSec_ = 0.0f;
}

TNT960BlastResult HealthSuppression::ApplyTNT960Blast(Stance playerStance) {
    TNT960BlastResult res;
    res.tinnitusDurationSec = 4.5f;
    suppression_ = kMaxSuppression;
    timeSinceSuppressionSec_ = 0.0f;

    // Gunplay Bible Section 7.3:
    // Crouch or Prone inside 195 cm trench -> 0 HP damage, full control kept!
    // Standing exposed above trench rim -> 35 HP concussive damage, knocked Prone, Stunned 2.2s.
    if (playerStance == Stance::Standing) {
        res.damageTaken = ApplyDamage(35.0f, /*bypassDifficultyScale=*/true);
        res.forcedProne = true;
        res.triggerStun = true;
        res.stunDurationSec = 2.2f;
    } else {
        res.damageTaken = 0.0f;
        res.forcedProne = false;
        res.triggerStun = false;
        res.stunDurationSec = 0.0f;
    }
    return res;
}

bool HealthSuppression::CompleteBandage() {
    if (health_ <= 0.0f || bandageCount_ <= 0) {
        return false;
    }
    if (!isBleeding_ && health_ >= kBandageHealTargetHP) {
        return false;
    }
    bandageCount_ -= 1;
    isBleeding_ = false;

    if (health_ < kBandageHealTargetHP) {
        const float missingToTarget = kBandageHealTargetHP - health_;
        bandageRegenActive_ = true;
        bandageRegenRemainingSec_ = kBandageHealDurationSec;
        bandageRegenRatePerSec_ = missingToTarget / kBandageHealDurationSec;
    }
    return true;
}

DiegeticVitalsOutput HealthSuppression::Tick(float deltaTimeSec, const HealthTickInput& input) {
    if (!std::isfinite(deltaTimeSec) || deltaTimeSec <= 0.0f || health_ <= 0.0f) {
        return GetVitals();
    }

    const float dt = std::min(deltaTimeSec, kMaxFrameDtSec);

    // 1. Bleeding drain (-2.2 HP/s) or post-bandage recovery toward 65 HP over 8s
    if (isBleeding_) {
        health_ = std::max(0.0f, health_ - kBleedDrainPerSec * dt);
        if (health_ <= 0.0f) {
            isBleeding_ = false;
        }
    } else if (bandageRegenActive_) {
        const float stepSec = std::min(dt, bandageRegenRemainingSec_);
        health_ = std::min(kBandageHealTargetHP, health_ + bandageRegenRatePerSec_ * stepSec);
        bandageRegenRemainingSec_ -= stepSec;
        if (bandageRegenRemainingSec_ <= 1e-4f || health_ >= kBandageHealTargetHP) {
            bandageRegenActive_ = false;
        }
    }

    // 2. Suppression decay (-12/s Player, -15/s AI after 1.2s quiet delay)
    timeSinceSuppressionSec_ += dt;
    if (timeSinceSuppressionSec_ >= kSuppressionDecayDelaySec && suppression_ > 0.0f) {
        const float decayRate = input.isAI ? kAISuppressionDecayPerSec : kPlayerSuppressionDecayPerSec;
        suppression_ = std::max(0.0f, suppression_ - decayRate * dt);
    }

    // 3. Stamina drain & recovery
    float drainPerSec = 0.0f;
    if (input.isSprinting && stamina_ >= kExhaustionThreshold) {
        drainPerSec += input.isInMud ? kSprintDrainMudPerSec : kSprintDrainDryPerSec;
    }
    if (input.isHoldingBreath && stamina_ >= kExhaustionThreshold) {
        drainPerSec += kHoldBreathDrainPerSec;
    }

    if (drainPerSec > 0.0f) {
        stamina_ = std::max(0.0f, stamina_ - drainPerSec * dt);
        timeSinceStaminaSpendSec_ = 0.0f;
    } else {
        timeSinceStaminaSpendSec_ += dt;
        if (timeSinceStaminaSpendSec_ >= kStaminaRegenDelaySec && stamina_ < kMaxStamina) {
            const float regen = input.isMoving ? kStaminaRegenWalkPerSec : kStaminaRegenIdlePerSec;
            stamina_ = std::min(kMaxStamina, stamina_ + regen * dt);
        }
    }

    return GetVitals();
}

DiegeticVitalsOutput HealthSuppression::GetVitals() const {
    DiegeticVitalsOutput out;
    out.health = health_;
    out.healthPct = (maxHealth_ > 0.0f) ? (health_ / maxHealth_) * 100.0f : 0.0f;
    out.stamina = stamina_;
    out.suppression = suppression_;
    out.suppression01 = suppression_ * 0.01f;
    out.isBleeding = isBleeding_;
    out.isAlive = (health_ > 0.0f);
    out.isExhausted = (stamina_ < kExhaustionThreshold);
    out.bandageCount = bandageCount_;
    out.canBandage = out.isAlive && (bandageCount_ > 0) && (isBleeding_ || health_ < kBandageHealTargetHP);
    out.lowHealthAudioSnapshot = (out.healthPct < 35.0f);

    // Heart rate rises from 72 BPM up to 165 BPM under injury, bleeding, exhaustion & suppression
    const float injuryStress = Clamp01(1.0f - (out.healthPct / 100.0f));
    const float staminaStress = Clamp01(1.0f - (stamina_ / kMaxStamina));
    const float bleedBonus = isBleeding_ ? 0.25f : 0.0f;
    const float combinedStress = Clamp01(
        0.45f * out.suppression01 + 0.35f * injuryStress + 0.20f * staminaStress + bleedBonus);
    out.heartRateBPM = Lerp(72.0f, 165.0f, combinedStress);

    // Diegetic Zero-HUD visual cues (diegetic-ux-and-accessibility.md Section 2.2)
    // Desaturation strictly capped <= 0.35 (35%), soft dark vignette <= 0.42 (ZERO red jelly overlay)
    if (out.healthPct < 35.0f) {
        out.desaturation = 0.35f;
        out.vignetteAlpha = 0.42f;
    } else if (out.healthPct < 70.0f) {
        const float t = Clamp01((70.0f - out.healthPct) / 35.0f);
        out.desaturation = Lerp(0.08f, 0.24f, t);
        out.vignetteAlpha = Lerp(0.10f, 0.28f, t);
    } else {
        out.desaturation = isBleeding_ ? 0.12f : 0.0f;
        out.vignetteAlpha = 0.0f;
    }

    // Tunnel-vision soft vignette boost at Suppression >= 75 (+0.15, capped at 0.42)
    if (suppression_ >= 75.0f) {
        const float supT = Clamp01((suppression_ - 75.0f) / 25.0f);
        out.vignetteAlpha = std::min(0.42f, out.vignetteAlpha + 0.15f * supT);
    }

    return out;
}

}  // namespace p54
