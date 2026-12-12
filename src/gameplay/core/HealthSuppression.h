#pragma once

#include "GameplayTypes.h"

namespace p54 {

enum class DifficultyDamageMode : uint8_t {
    AuthenticStandard = 0,  // 0.72x incoming player damage (MAS-36 chest = ~82.8 -> bleeding survival)
    Hardcore1954 = 1        // 1.00x incoming player damage (1-shot rifle lethality)
};

struct HealthTickInput {
    bool isSprinting = false;
    bool isInMud = false;
    bool isHoldingBreath = false;
    bool isMoving = false;
    bool isAI = false;
};

struct TNT960BlastResult {
    float damageTaken = 0.0f;
    bool forcedProne = false;
    bool triggerStun = false;
    float stunDurationSec = 0.0f;
    float tinnitusDurationSec = 4.5f;
};

struct DiegeticVitalsOutput {
    float health = 100.0f;
    float healthPct = 100.0f;
    float stamina = 100.0f;
    float suppression = 0.0f;        // [0, 100]
    float suppression01 = 0.0f;      // [0, 1]
    float heartRateBPM = 72.0f;      // [72, 165]
    float desaturation = 0.0f;       // [0.0, 0.35] (ZERO arcade red blood overlay!)
    float vignetteAlpha = 0.0f;      // [0.0, 0.42]
    bool isBleeding = false;
    bool isAlive = true;
    bool isExhausted = false;        // Stamina < 30 -> blocks sprint & hold-breath
    bool canBandage = false;
    bool lowHealthAudioSnapshot = false;  // HealthPct < 35%
    int bandageCount = 2;
};

class P54_CORE_API HealthSuppression {
public:
    static constexpr float kMaxHealth = 100.0f;
    static constexpr float kMaxStamina = 100.0f;
    static constexpr float kMaxSuppression = 100.0f;
    static constexpr float kBleedDamageThreshold = 35.0f;
    static constexpr float kBleedDrainPerSec = 2.2f;
    static constexpr float kBandageHealTargetHP = 65.0f;
    static constexpr float kBandageHealDurationSec = 8.0f;
    static constexpr float kStandardIncomingScale = 0.72f;
    static constexpr float kHardcoreIncomingScale = 1.00f;
    static constexpr float kPlayerSuppressionDecayPerSec = 12.0f;
    static constexpr float kAISuppressionDecayPerSec = 15.0f;
    static constexpr float kSuppressionDecayDelaySec = 1.2f;
    static constexpr float kSprintDrainDryPerSec = 16.0f;
    static constexpr float kSprintDrainMudPerSec = 20.0f;
    static constexpr float kHoldBreathDrainPerSec = 18.0f;
    static constexpr float kStaminaRegenIdlePerSec = 24.0f;
    static constexpr float kStaminaRegenWalkPerSec = 14.0f;
    static constexpr float kStaminaRegenDelaySec = 0.8f;
    static constexpr float kExhaustionThreshold = 30.0f;

    HealthSuppression() = default;

    void Reset(float maxHealth = kMaxHealth, int initialBandages = 2);
    void SetDifficultyMode(DifficultyDamageMode mode) { difficultyMode_ = mode; }
    DifficultyDamageMode GetDifficultyMode() const { return difficultyMode_; }
    float GetIncomingDamageScale() const;

    // Applies bullet/blast damage with difficulty scaling and bleeding activation (>= 35 HP)
    float ApplyDamage(float rawDamage, bool bypassDifficultyScale = false);

    // Adds battlefield suppression from bullet whiz (<= 250 cm) or near impacts
    void AddSuppression(float impulsePoints);

    // Act 3 Climax 960 kg TNT Underground Mine rule (gunplay-bible.md Section 7.3)
    TNT960BlastResult ApplyTNT960Blast(Stance playerStance);

    // Called when WeaponStateMachine completes Hold H (3.0s) bandage
    bool CompleteBandage();

    DiegeticVitalsOutput Tick(float deltaTimeSec, const HealthTickInput& input);
    DiegeticVitalsOutput GetVitals() const;

private:
    DifficultyDamageMode difficultyMode_ = DifficultyDamageMode::AuthenticStandard;
    float maxHealth_ = kMaxHealth;
    float health_ = kMaxHealth;
    float stamina_ = kMaxStamina;
    float suppression_ = 0.0f;
    int bandageCount_ = 2;

    bool isBleeding_ = false;
    float timeSinceSuppressionSec_ = 99.0f;
    float timeSinceStaminaSpendSec_ = 99.0f;

    // Gradual post-bandage recovery toward 65 HP over 8.0s
    bool bandageRegenActive_ = false;
    float bandageRegenRatePerSec_ = 0.0f;
    float bandageRegenRemainingSec_ = 0.0f;
};

}  // namespace p54
