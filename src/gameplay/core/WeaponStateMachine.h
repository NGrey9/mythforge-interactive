#pragma once

#include "GameplayTypes.h"

#include <cstdint>
#include <string>

namespace p54 {

// Exact 12-state Zero-Soft-Lock FSM from design/gunplay/gunplay-bible.md Section 6.3
enum class WeaponState : uint8_t {
    Ready = 0,
    Firing = 1,
    BoltCycling = 2,
    CheckingMag = 3,
    ReloadingClip = 4,
    ReloadingSingle = 5,
    ReloadingMag = 6,
    ThrowingGrenade = 7,
    SprintingLowReady = 8,
    WallCompressed = 9,
    Bandaging = 10,
    Stunned = 11
};

enum class WallReadyPose : uint8_t {
    Normal = 0,          // CompressionAlpha <= 0.05
    ShoulderTuck = 1,    // 0.05 < CompressionAlpha <= 0.25 (still fires normally)
    HighReady = 2,       // 0.25 < CompressionAlpha <= 0.65 (indoor/doorframe, fires along barrel)
    LowReady = 3,        // 0.25 < CompressionAlpha <= 0.65 (outdoor/sandbag, fires along barrel)
    WallCompressed = 4   // CompressionAlpha > 0.65 (trigger safely locked)
};

enum class DiegeticAmmoTier : uint8_t {
    Empty = 0,
    NearlyEmpty = 1,   // < 20% or 1..6 rounds
    BelowHalf = 2,     // 20..49%
    AboveHalf = 3,     // 50..80%
    Full = 4           // > 80%
};

struct DiegeticAmmoReadout {
    bool isExactCount = false;  // True for Mosin M44 (0-5 visible brass), 37mm 5-rd hopper & ordnance pouch
    int exactRounds = 0;        // Only valid when isExactCount == true
    DiegeticAmmoTier tier = DiegeticAmmoTier::Empty;
};

struct WeaponInputState {
    bool firePressed = false;          // Rising edge trigger pull
    bool fireHeld = false;             // Trigger held down
    bool adsHeld = false;
    bool reloadHeld = false;           // Tap < 0.35s = Reload; Hold >= 0.35s = Diegetic Mag Check
    bool sprintHeld = false;
    bool movingForward = false;
    bool bandageHeld = false;          // Hold H 3.0s
    bool canBandage = false;           // True when player has bandages & is injured/bleeding
    bool throwGrenadePressed = false;
    bool throwGrenadeHeld = false;
    bool swapWeaponRequested = false;
    bool toggleFireModePressed = false;
    bool isIndoor = false;

    // Wall-obstruction sphere sweep result from chest along muzzle axis (< 0 means unobstructed)
    float wallObstructionDistanceCm = -1.0f;
    // True when center ray clears a bunker firing slit >= 120 cm (Embrasure Assist)
    bool embrasureClear = false;

    // External stun trigger (e.g., standing during 960 kg TNT blast or close grenade concussion)
    bool triggerStun = false;
    float stunDurationSec = 1.8f;
};

struct WeaponTickEvents {
    bool weaponFired = false;
    bool dryFired = false;
    bool boltCycleStarted = false;
    bool boltCycleCompleted = false;
    bool magCheckStarted = false;
    bool reloadStarted = false;
    bool reloadCompleted = false;
    bool openBoltCockedLoud = false;     // MAT-49 / PPSh-41 / Sten / FM2429 empty reload -> 12m AI hearing event
    bool grenadePrimed = false;
    bool grenadeReleased = false;
    bool grenadeDroppedAtFeet = false;   // Stunned while holding primed grenade
    bool ordnanceDeployed = false;       // Bom Ba Cang contact thrust / Bangalore Torpedo slide placement
    bool bandageStarted = false;
    bool bandageCompleted = false;
    bool bandageCancelled = false;
    bool fireModeChanged = false;
    bool swapWeaponAccepted = false;
    bool safetyTimeoutRecovered = false;
    float grenadeCookedSec = 0.0f;
    DiegeticAmmoReadout magCheckReadout{};
};

class P54_CORE_API WeaponStateMachine {
public:
    static constexpr float kHoldRMagCheckThresholdSec = 0.35f;
    static constexpr float kBandageDurationSec = 3.0f;
    static constexpr float kSprintToFireDelaySec = 0.18f;
    static constexpr float kWallCompressEnterThreshold = 0.65f;
    static constexpr float kWallCompressExitThreshold = 0.60f;
    static constexpr float kWallUnfoldDurationSec = 0.14f;
    static constexpr float kBoltCycleCommitProgress = 0.75f;
    static constexpr float kGrenadePrimeSec = 0.55f;
    static constexpr float kGrenadeMaxHoldSec = 3.50f;
    static constexpr float kGrenadeReleaseSec = 0.60f;

    WeaponStateMachine() = default;

    // Configures FSM from data-driven WeaponSpec (loaded from design/gunplay/data/weapons-*.json)
    void EquipWeapon(const WeaponSpec& spec, int initialMagAmmo, int initialReserveAmmo);
    void Reset();

    // Advances FSM deterministically; guarantees zero soft-locks across 20..120+ FPS
    WeaponTickEvents Tick(const WeaponInputState& input, float deltaTimeSec);

    // Evaluates Diegetic Zero-HUD ammo feedback (exact for Mosin/MAS36/37mm/ordnance, 4-tier for SMGs/LMG)
    DiegeticAmmoReadout ComputeDiegeticAmmoReadout() const;

    static float GetSafetyTimeoutSec(WeaponState state);
    static const char* StateToString(WeaponState state);

    WeaponState GetState() const { return state_; }
    WallReadyPose GetWallReadyPose() const { return wallReadyPose_; }
    float GetCompressionAlpha() const { return compressionAlpha_; }
    float GetADSAlpha() const { return adsAlpha_; }
    float GetStateElapsedSec() const { return stateElapsedSec_; }
    int GetAmmoInMag() const { return ammoInMag_; }
    int GetReserveAmmo() const { return reserveAmmo_; }
    bool IsBoltCyclePending() const { return boltCyclePending_; }
    bool IsEmptyReloadActive() const { return isEmptyReload_; }
    FireMode GetActiveFireMode() const { return activeFireMode_; }
    const WeaponSpec& GetWeaponSpec() const { return spec_; }

private:
    enum class SingleReloadSubphase : uint8_t {
        OpeningBolt = 0,
        InsertingRound = 1,
        ClosingBolt = 2
    };

    enum class GrenadeSubphase : uint8_t {
        Priming = 0,
        Holding = 1,
        Releasing = 2
    };

    void EnterState(WeaponState newState);
    void UpdateWallObstruction(const WeaponInputState& input, float dt);
    void UpdateADSAlpha(const WeaponInputState& input, float dt);
    bool TryStartReload(WeaponTickEvents& outEvents);
    bool TryFireShot(const WeaponInputState& input, WeaponTickEvents& outEvents);
    void FinishMagReload(WeaponTickEvents& outEvents);
    void FinishClipReload(WeaponTickEvents& outEvents);

    WeaponSpec spec_{};
    bool hasWeapon_ = false;

    WeaponState state_ = WeaponState::Ready;
    float stateElapsedSec_ = 0.0f;
    float activeStateDurationSec_ = 0.0f;

    int ammoInMag_ = 0;
    int reserveAmmo_ = 0;
    FireMode activeFireMode_ = FireMode::SemiAuto;
    size_t fireModeIndex_ = 0;

    bool boltCyclePending_ = false;
    bool isEmptyReload_ = false;
    float shotCooldownRemainingSec_ = 0.0f;
    float sprintRaiseRemainingSec_ = 0.0f;

    // Hold-R >= 0.35s vs Tap-R < 0.35s discriminator
    bool reloadPressActive_ = false;
    float reloadHoldAccumSec_ = 0.0f;

    // Single-round reload (Mosin M44 / MAS-36 partial tactical reload)
    SingleReloadSubphase singleReloadSubphase_ = SingleReloadSubphase::OpeningBolt;
    float singleReloadSubtimerSec_ = 0.0f;
    bool singleReloadFireInterrupt_ = false;

    // Grenade throw subphases
    GrenadeSubphase grenadeSubphase_ = GrenadeSubphase::Priming;
    float grenadeSubtimerSec_ = 0.0f;
    float grenadeCookedSec_ = 0.0f;

    // Wall-obstruction pullback & ADS blend
    float compressionAlpha_ = 0.0f;
    WallReadyPose wallReadyPose_ = WallReadyPose::Normal;
    float adsAlpha_ = 0.0f;
};

}  // namespace p54
