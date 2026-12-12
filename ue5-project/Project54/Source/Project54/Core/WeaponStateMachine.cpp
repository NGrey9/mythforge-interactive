#include "WeaponStateMachine.h"

#include <algorithm>
#include <cmath>

namespace p54 {
namespace fsm_detail {

bool IsTimedState(WeaponState s) {
    return s != WeaponState::Ready &&
           s != WeaponState::SprintingLowReady &&
           s != WeaponState::WallCompressed;
}

bool IsDirectOrdnanceCategory(WeaponCategory c) {
    return c == WeaponCategory::AntiArmorLungeMine ||
           c == WeaponCategory::BreachingCharge;
}

}  // namespace fsm_detail

float WeaponStateMachine::GetSafetyTimeoutSec(WeaponState state) {
    switch (state) {
        case WeaponState::Ready:             return 0.0f;  // Unbounded
        case WeaponState::Firing:            return 0.5f;
        case WeaponState::BoltCycling:       return 2.0f;
        case WeaponState::CheckingMag:       return 2.2f;
        case WeaponState::ReloadingClip:     return 5.0f;
        case WeaponState::ReloadingSingle:   return 5.5f;
        case WeaponState::ReloadingMag:      return 5.5f;
        case WeaponState::ThrowingGrenade:   return 5.5f;
        case WeaponState::SprintingLowReady: return 0.0f;  // Unbounded
        case WeaponState::WallCompressed:    return 0.0f;  // Unbounded
        case WeaponState::Bandaging:         return 4.0f;
        case WeaponState::Stunned:           return 3.0f;
    }
    return 5.0f;
}

const char* WeaponStateMachine::StateToString(WeaponState state) {
    switch (state) {
        case WeaponState::Ready:             return "Ready";
        case WeaponState::Firing:            return "Firing";
        case WeaponState::BoltCycling:       return "BoltCycling";
        case WeaponState::CheckingMag:       return "CheckingMag";
        case WeaponState::ReloadingClip:     return "ReloadingClip";
        case WeaponState::ReloadingSingle:   return "ReloadingSingle";
        case WeaponState::ReloadingMag:      return "ReloadingMag";
        case WeaponState::ThrowingGrenade:   return "ThrowingGrenade";
        case WeaponState::SprintingLowReady: return "SprintingLowReady";
        case WeaponState::WallCompressed:    return "WallCompressed";
        case WeaponState::Bandaging:         return "Bandaging";
        case WeaponState::Stunned:           return "Stunned";
    }
    return "Unknown";
}

void WeaponStateMachine::EquipWeapon(const WeaponSpec& spec, int initialMagAmmo, int initialReserveAmmo) {
    spec_ = spec;
    hasWeapon_ = true;

    // Enforce Open-Bolt invariant (WPN_MAT49, WPN_PPSh41, WPN_StenMkII, WPN_FM2429_LMG): NEVER MagCapacity + 1
    const int maxAllowedMag = (!spec_.openBolt && spec_.chamberRoundSupported)
        ? std::max(0, spec_.magCapacity + 1)
        : std::max(0, spec_.magCapacity);

    ammoInMag_ = std::clamp(initialMagAmmo, 0, maxAllowedMag);
    reserveAmmo_ = std::max(0, initialReserveAmmo);

    fireModeIndex_ = 0;
    if (!spec_.fireModes.empty()) {
        activeFireMode_ = spec_.fireModes[0];
    } else {
        activeFireMode_ = spec_.isFirearm ? FireMode::SemiAuto : FireMode::ThrownOverhand;
    }

    boltCyclePending_ = false;
    isEmptyReload_ = false;
    shotCooldownRemainingSec_ = 0.0f;
    sprintRaiseRemainingSec_ = 0.0f;
    reloadPressActive_ = false;
    reloadHoldAccumSec_ = 0.0f;
    compressionAlpha_ = 0.0f;
    wallReadyPose_ = WallReadyPose::Normal;
    adsAlpha_ = 0.0f;
    EnterState(WeaponState::Ready);
}

void WeaponStateMachine::Reset() {
    if (hasWeapon_) {
        EquipWeapon(spec_, spec_.magCapacity, spec_.carryReserveRounds);
    } else {
        state_ = WeaponState::Ready;
        stateElapsedSec_ = 0.0f;
        compressionAlpha_ = 0.0f;
        wallReadyPose_ = WallReadyPose::Normal;
        adsAlpha_ = 0.0f;
    }
}

void WeaponStateMachine::EnterState(WeaponState newState) {
    state_ = newState;
    stateElapsedSec_ = 0.0f;
}

DiegeticAmmoReadout WeaponStateMachine::ComputeDiegeticAmmoReadout() const {
    DiegeticAmmoReadout r;
    if (spec_.category == WeaponCategory::BoltActionRifle ||
        spec_.category == WeaponCategory::ThrownExplosive ||
        spec_.category == WeaponCategory::AntiArmorLungeMine ||
        spec_.category == WeaponCategory::BreachingCharge ||
        spec_.category == WeaponCategory::EmplacedAutocannon) {
        r.isExactCount = true;
        r.exactRounds = ammoInMag_;
    } else {
        r.isExactCount = false;
        r.exactRounds = 0;
    }

    if (ammoInMag_ <= 0 || spec_.magCapacity <= 0) {
        r.tier = DiegeticAmmoTier::Empty;
        return r;
    }

    const float frac = static_cast<float>(ammoInMag_) / static_cast<float>(spec_.magCapacity);
    if (frac > 0.80f) {
        r.tier = DiegeticAmmoTier::Full;
    } else if (frac >= 0.50f) {
        r.tier = DiegeticAmmoTier::AboveHalf;
    } else if (frac >= 0.20f) {
        r.tier = DiegeticAmmoTier::BelowHalf;
    } else {
        r.tier = DiegeticAmmoTier::NearlyEmpty;
    }
    return r;
}

void WeaponStateMachine::UpdateWallObstruction(const WeaponInputState& input, float dt) {
    // Emplaced cannons (WPN_AA37mm_M1939, ObstructionPullbackCm == 0) never wall-compress
    if (spec_.isEmplaced || spec_.obstructionPullbackCm <= 1.0f) {
        compressionAlpha_ = 0.0f;
        wallReadyPose_ = WallReadyPose::Normal;
        return;
    }

    float targetCompression = 0.0f;
    const float maxPullbackCm = std::max(10.0f, spec_.obstructionPullbackCm);

    if (input.wallObstructionDistanceCm >= 0.0f &&
        input.wallObstructionDistanceCm < maxPullbackCm) {
        targetCompression = Clamp01(1.0f - (input.wallObstructionDistanceCm / maxPullbackCm));
        if (input.embrasureClear) {
            targetCompression *= 0.35f;
        }
    }

    const float rate = 1.0f / kWallUnfoldDurationSec;
    const float delta = targetCompression - compressionAlpha_;
    const float maxStep = rate * dt;
    if (std::fabs(delta) <= maxStep) {
        compressionAlpha_ = targetCompression;
    } else {
        compressionAlpha_ += (delta > 0.0f ? maxStep : -maxStep);
    }
    compressionAlpha_ = Clamp01(compressionAlpha_);

    if (compressionAlpha_ > kWallCompressEnterThreshold) {
        wallReadyPose_ = WallReadyPose::WallCompressed;
    } else if (compressionAlpha_ > 0.25f) {
        wallReadyPose_ = input.isIndoor ? WallReadyPose::HighReady : WallReadyPose::LowReady;
    } else if (compressionAlpha_ > 0.05f) {
        wallReadyPose_ = WallReadyPose::ShoulderTuck;
    } else {
        wallReadyPose_ = WallReadyPose::Normal;
    }
}

void WeaponStateMachine::UpdateADSAlpha(const WeaponInputState& input, float dt) {
    const bool adsAllowed =
        (state_ == WeaponState::Ready || state_ == WeaponState::Firing) &&
        (compressionAlpha_ <= 0.25f) &&
        input.adsHeld &&
        spec_.isFirearm;

    const float target = adsAllowed ? 1.0f : 0.0f;
    const float transSec = std::max(0.05f, spec_.adsTransitionSec);
    const float step = dt / transSec;
    if (adsAlpha_ < target) {
        adsAlpha_ = std::min(target, adsAlpha_ + step);
    } else if (adsAlpha_ > target) {
        adsAlpha_ = std::max(target, adsAlpha_ - step);
    }
}

bool WeaponStateMachine::TryStartReload(WeaponTickEvents& outEvents) {
    if (reserveAmmo_ <= 0 || ammoInMag_ >= spec_.magCapacity) {
        return false;
    }

    // Bangalore Torpedo backup tube reload (CarryReserveRounds = 1)
    if (!spec_.isFirearm) {
        if (spec_.category == WeaponCategory::BreachingCharge && ammoInMag_ == 0) {
            isEmptyReload_ = true;
            activeStateDurationSec_ = std::max(0.5f, spec_.reloadEmptySec);
            EnterState(WeaponState::ReloadingMag);
            outEvents.reloadStarted = true;
            return true;
        }
        return false;
    }

    if (spec_.category == WeaponCategory::BoltActionRifle) {
        if (ammoInMag_ == 0) {
            isEmptyReload_ = true;
            boltCyclePending_ = false;
            activeStateDurationSec_ = spec_.reloadEmptySec;
            EnterState(WeaponState::ReloadingClip);
            outEvents.reloadStarted = true;
            return true;
        }
        isEmptyReload_ = false;
        boltCyclePending_ = false;
        singleReloadSubphase_ = SingleReloadSubphase::OpeningBolt;
        singleReloadSubtimerSec_ = 0.0f;
        singleReloadFireInterrupt_ = false;
        EnterState(WeaponState::ReloadingSingle);
        outEvents.reloadStarted = true;
        return true;
    }

    if (spec_.category == WeaponCategory::EmplacedAutocannon) {
        isEmptyReload_ = (ammoInMag_ == 0);
        activeStateDurationSec_ = isEmptyReload_ ? spec_.reloadEmptySec : spec_.reloadTacticalSec;
        EnterState(WeaponState::ReloadingClip);
        outEvents.reloadStarted = true;
        return true;
    }

    isEmptyReload_ = (ammoInMag_ == 0);
    activeStateDurationSec_ = isEmptyReload_ ? spec_.reloadEmptySec : spec_.reloadTacticalSec;
    EnterState(WeaponState::ReloadingMag);
    outEvents.reloadStarted = true;
    return true;
}

bool WeaponStateMachine::TryFireShot(const WeaponInputState& input, WeaponTickEvents& outEvents) {
    if (compressionAlpha_ > kWallCompressEnterThreshold || sprintRaiseRemainingSec_ > 0.0f) {
        return false;
    }

    // Direct contact/placement heavy ordnance (WPN_BomBaCang / WPN_BangaloreTorpedo)
    if (!spec_.isFirearm && fsm_detail::IsDirectOrdnanceCategory(spec_.category)) {
        if (input.firePressed && ammoInMag_ > 0 && shotCooldownRemainingSec_ <= 0.0f) {
            ammoInMag_ -= 1;
            shotCooldownRemainingSec_ = std::max(0.25f, spec_.minTimeBetweenShotsSec);
            activeStateDurationSec_ = 0.35f;
            EnterState(WeaponState::Firing);
            outEvents.ordnanceDeployed = true;
            return true;
        }
        return false;
    }

    // Thrown explosive weapon category (OF-37 / Thu Phao)
    if (!spec_.isFirearm) {
        if (input.firePressed && ammoInMag_ > 0) {
            grenadeSubphase_ = GrenadeSubphase::Priming;
            grenadeSubtimerSec_ = 0.0f;
            grenadeCookedSec_ = 0.0f;
            EnterState(WeaponState::ThrowingGrenade);
            outEvents.grenadePrimed = true;
            return true;
        }
        return false;
    }

    if (boltCyclePending_) {
        if (input.firePressed || input.fireHeld) {
            activeStateDurationSec_ = std::max(0.1f, spec_.boltCycleSec);
            EnterState(WeaponState::BoltCycling);
            outEvents.boltCycleStarted = true;
        }
        return false;
    }

    const bool triggerRequested =
        (activeFireMode_ == FireMode::FullAuto) ? (input.firePressed || input.fireHeld) : input.firePressed;
    if (!triggerRequested || shotCooldownRemainingSec_ > 0.0f) {
        return false;
    }

    if (ammoInMag_ <= 0) {
        if (input.firePressed) {
            outEvents.dryFired = true;
        }
        return false;
    }

    ammoInMag_ -= 1;
    shotCooldownRemainingSec_ = std::max(0.01f, spec_.minTimeBetweenShotsSec);
    outEvents.weaponFired = true;

    if (spec_.boltCycleSec > 0.0f) {
        activeStateDurationSec_ = 0.01f;
        EnterState(WeaponState::Firing);
    } else {
        activeStateDurationSec_ = std::min(spec_.minTimeBetweenShotsSec, 0.45f);
        EnterState(WeaponState::Firing);
    }
    return true;
}

void WeaponStateMachine::FinishMagReload(WeaponTickEvents& outEvents) {
    const int needed = std::max(0, spec_.magCapacity - ammoInMag_);
    const int transfer = std::min(needed, reserveAmmo_);
    ammoInMag_ += transfer;
    reserveAmmo_ -= transfer;

    if (spec_.openBolt && ammoInMag_ > spec_.magCapacity) {
        ammoInMag_ = spec_.magCapacity;
    }

    outEvents.reloadCompleted = true;
    if (spec_.openBolt && isEmptyReload_ && ammoInMag_ > 0) {
        outEvents.openBoltCockedLoud = true;
    }
    isEmptyReload_ = false;
    EnterState(WeaponState::Ready);
}

void WeaponStateMachine::FinishClipReload(WeaponTickEvents& outEvents) {
    const int needed = std::max(0, spec_.magCapacity - ammoInMag_);
    const int transfer = std::min(needed, reserveAmmo_);
    ammoInMag_ += transfer;
    reserveAmmo_ -= transfer;
    boltCyclePending_ = false;
    isEmptyReload_ = false;
    outEvents.reloadCompleted = true;
    EnterState(WeaponState::Ready);
}

WeaponTickEvents WeaponStateMachine::Tick(const WeaponInputState& input, float deltaTimeSec) {
    WeaponTickEvents events;
    if (!hasWeapon_ || !std::isfinite(deltaTimeSec) || deltaTimeSec <= 0.0f) {
        return events;
    }

    const float dt = std::min(deltaTimeSec, kMaxFrameDtSec);
    stateElapsedSec_ += dt;
    shotCooldownRemainingSec_ = std::max(0.0f, shotCooldownRemainingSec_ - dt);
    sprintRaiseRemainingSec_ = std::max(0.0f, sprintRaiseRemainingSec_ - dt);

    UpdateWallObstruction(input, dt);

    // 1. Highest-priority external interrupt: Stunned
    if (input.triggerStun && state_ != WeaponState::Stunned) {
        if (state_ == WeaponState::ThrowingGrenade &&
            (grenadeSubphase_ == GrenadeSubphase::Priming || grenadeSubphase_ == GrenadeSubphase::Holding)) {
            if (ammoInMag_ > 0 && !spec_.isFirearm) {
                ammoInMag_ -= 1;
            }
            events.grenadeDroppedAtFeet = true;
            events.grenadeCookedSec = grenadeCookedSec_;
        } else if (state_ == WeaponState::BoltCycling) {
            const float progress = stateElapsedSec_ / std::max(0.05f, activeStateDurationSec_);
            if (progress < kBoltCycleCommitProgress) {
                boltCyclePending_ = true;
            }
        } else if (state_ == WeaponState::Bandaging) {
            events.bandageCancelled = true;
        }
        reloadPressActive_ = false;
        reloadHoldAccumSec_ = 0.0f;
        activeStateDurationSec_ = std::clamp(input.stunDurationSec, 0.2f, 2.8f);
        EnterState(WeaponState::Stunned);
        UpdateADSAlpha(input, dt);
        return events;
    }

    // 2. Universal Safety Timeout Guardrail (ZERO SOFT-LOCK GUARANTEE!)
    if (fsm_detail::IsTimedState(state_)) {
        const float safetyTimeout = GetSafetyTimeoutSec(state_);
        if (safetyTimeout > 0.0f && stateElapsedSec_ >= safetyTimeout) {
            reloadPressActive_ = false;
            reloadHoldAccumSec_ = 0.0f;
            events.safetyTimeoutRecovered = true;
            EnterState(WeaponState::Ready);
            UpdateADSAlpha(input, dt);
            return events;
        }
    }

    // 3. State-specific deterministic transition rules
    switch (state_) {
        case WeaponState::Ready: {
            if (compressionAlpha_ > kWallCompressEnterThreshold) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                EnterState(WeaponState::WallCompressed);
                break;
            }

            if (input.toggleFireModePressed && spec_.fireModes.size() > 1) {
                fireModeIndex_ = (fireModeIndex_ + 1) % spec_.fireModes.size();
                activeFireMode_ = spec_.fireModes[fireModeIndex_];
                events.fireModeChanged = true;
            }

            if (input.swapWeaponRequested) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                events.swapWeaponAccepted = true;
                break;
            }

            if (input.bandageHeld && input.canBandage) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                activeStateDurationSec_ = kBandageDurationSec;
                EnterState(WeaponState::Bandaging);
                events.bandageStarted = true;
                break;
            }

            if (input.throwGrenadePressed) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                grenadeSubphase_ = GrenadeSubphase::Priming;
                grenadeSubtimerSec_ = 0.0f;
                grenadeCookedSec_ = 0.0f;
                EnterState(WeaponState::ThrowingGrenade);
                events.grenadePrimed = true;
                break;
            }

            if (input.sprintHeld && input.movingForward && !input.adsHeld && !input.firePressed && !spec_.isEmplaced) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                EnterState(WeaponState::SprintingLowReady);
                break;
            }

            if (TryFireShot(input, events)) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                break;
            }

            if (input.reloadHeld) {
                if (!reloadPressActive_) {
                    reloadPressActive_ = true;
                    reloadHoldAccumSec_ = dt;
                } else {
                    reloadHoldAccumSec_ += dt;
                }
                if (reloadHoldAccumSec_ >= kHoldRMagCheckThresholdSec) {
                    reloadPressActive_ = false;
                    reloadHoldAccumSec_ = 0.0f;
                    activeStateDurationSec_ = std::max(0.5f, spec_.diegeticAmmoCheckSec);
                    EnterState(WeaponState::CheckingMag);
                    events.magCheckStarted = true;
                    events.magCheckReadout = ComputeDiegeticAmmoReadout();
                }
            } else if (reloadPressActive_) {
                reloadPressActive_ = false;
                reloadHoldAccumSec_ = 0.0f;
                TryStartReload(events);
            }
            break;
        }

        case WeaponState::Firing: {
            if (compressionAlpha_ > kWallCompressEnterThreshold) {
                if (spec_.boltCycleSec > 0.0f && ammoInMag_ > 0) {
                    boltCyclePending_ = true;
                }
                EnterState(WeaponState::WallCompressed);
                break;
            }
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                if (spec_.boltCycleSec > 0.0f && ammoInMag_ > 0) {
                    activeStateDurationSec_ = spec_.boltCycleSec;
                    EnterState(WeaponState::BoltCycling);
                    events.boltCycleStarted = true;
                } else {
                    EnterState(WeaponState::Ready);
                    if (activeFireMode_ == FireMode::FullAuto && input.fireHeld && shotCooldownRemainingSec_ <= 0.0f) {
                        TryFireShot(input, events);
                    }
                }
            }
            break;
        }

        case WeaponState::BoltCycling: {
            const float progress = stateElapsedSec_ / std::max(0.05f, activeStateDurationSec_);
            if (input.swapWeaponRequested) {
                if (progress < kBoltCycleCommitProgress) {
                    boltCyclePending_ = true;
                }
                events.swapWeaponAccepted = true;
                EnterState(WeaponState::Ready);
                break;
            }
            if (input.sprintHeld && input.movingForward) {
                if (progress < kBoltCycleCommitProgress) {
                    boltCyclePending_ = true;
                }
                EnterState(WeaponState::SprintingLowReady);
                break;
            }
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                boltCyclePending_ = false;
                events.boltCycleCompleted = true;
                EnterState(WeaponState::Ready);
            }
            break;
        }

        case WeaponState::CheckingMag: {
            if (input.firePressed || input.fireHeld) {
                EnterState(WeaponState::Ready);
                TryFireShot(input, events);
                break;
            }
            if (input.throwGrenadePressed) {
                grenadeSubphase_ = GrenadeSubphase::Priming;
                grenadeSubtimerSec_ = 0.0f;
                grenadeCookedSec_ = 0.0f;
                EnterState(WeaponState::ThrowingGrenade);
                events.grenadePrimed = true;
                break;
            }
            if (input.sprintHeld && input.movingForward && !spec_.isEmplaced) {
                EnterState(WeaponState::SprintingLowReady);
                break;
            }
            if (input.adsHeld || stateElapsedSec_ >= activeStateDurationSec_) {
                EnterState(WeaponState::Ready);
            }
            break;
        }

        case WeaponState::ReloadingClip: {
            if (input.swapWeaponRequested) {
                events.swapWeaponAccepted = true;
                EnterState(WeaponState::Ready);
                break;
            }
            if (input.sprintHeld && input.movingForward && !spec_.isEmplaced) {
                EnterState(WeaponState::SprintingLowReady);
                break;
            }
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                FinishClipReload(events);
            }
            break;
        }

        case WeaponState::ReloadingSingle: {
            if (input.swapWeaponRequested) {
                events.swapWeaponAccepted = true;
                EnterState(WeaponState::Ready);
                break;
            }
            if (input.sprintHeld && input.movingForward) {
                EnterState(WeaponState::SprintingLowReady);
                break;
            }
            if (input.firePressed && ammoInMag_ > 0) {
                singleReloadFireInterrupt_ = true;
                if (singleReloadSubphase_ != SingleReloadSubphase::ClosingBolt) {
                    singleReloadSubphase_ = SingleReloadSubphase::ClosingBolt;
                    singleReloadSubtimerSec_ = 0.0f;
                }
            }

            singleReloadSubtimerSec_ += dt;
            const float halfOverhead = std::max(0.20f, spec_.reloadOpenCloseOverheadSec * 0.5f);
            const float perRoundSec = std::max(0.15f, spec_.reloadPerRoundSec);

            if (singleReloadSubphase_ == SingleReloadSubphase::OpeningBolt) {
                if (singleReloadSubtimerSec_ >= halfOverhead) {
                    singleReloadSubtimerSec_ -= halfOverhead;
                    singleReloadSubphase_ = singleReloadFireInterrupt_
                        ? SingleReloadSubphase::ClosingBolt
                        : SingleReloadSubphase::InsertingRound;
                }
            } else if (singleReloadSubphase_ == SingleReloadSubphase::InsertingRound) {
                if (singleReloadSubtimerSec_ >= perRoundSec) {
                    singleReloadSubtimerSec_ -= perRoundSec;
                    if (ammoInMag_ < spec_.magCapacity && reserveAmmo_ > 0) {
                        ammoInMag_ += 1;
                        reserveAmmo_ -= 1;
                    }
                    if (ammoInMag_ >= spec_.magCapacity || reserveAmmo_ <= 0 || singleReloadFireInterrupt_) {
                        singleReloadSubphase_ = SingleReloadSubphase::ClosingBolt;
                        singleReloadSubtimerSec_ = 0.0f;
                    }
                }
            } else {
                if (singleReloadSubtimerSec_ >= halfOverhead) {
                    events.reloadCompleted = true;
                    EnterState(WeaponState::Ready);
                }
            }
            break;
        }

        case WeaponState::ReloadingMag: {
            if (input.swapWeaponRequested) {
                events.swapWeaponAccepted = true;
                EnterState(WeaponState::Ready);
                break;
            }
            if (input.sprintHeld && input.movingForward && !spec_.isEmplaced) {
                EnterState(WeaponState::SprintingLowReady);
                break;
            }
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                FinishMagReload(events);
            }
            break;
        }

        case WeaponState::ThrowingGrenade: {
            grenadeSubtimerSec_ += dt;
            if (grenadeSubphase_ == GrenadeSubphase::Priming) {
                if (grenadeSubtimerSec_ >= kGrenadePrimeSec) {
                    grenadeSubtimerSec_ -= kGrenadePrimeSec;
                    grenadeSubphase_ = GrenadeSubphase::Holding;
                }
            } else if (grenadeSubphase_ == GrenadeSubphase::Holding) {
                grenadeCookedSec_ += dt;
                const bool stillHolding = input.throwGrenadeHeld || (!spec_.isFirearm && input.fireHeld);
                if (!stillHolding || grenadeCookedSec_ >= kGrenadeMaxHoldSec) {
                    grenadeSubphase_ = GrenadeSubphase::Releasing;
                    grenadeSubtimerSec_ = 0.0f;
                    if (!spec_.isFirearm && ammoInMag_ > 0) {
                        ammoInMag_ -= 1;
                    }
                    events.grenadeReleased = true;
                    events.grenadeCookedSec = grenadeCookedSec_;
                }
            } else {
                if (grenadeSubtimerSec_ >= kGrenadeReleaseSec) {
                    EnterState(WeaponState::Ready);
                }
            }
            break;
        }

        case WeaponState::SprintingLowReady: {
            if (compressionAlpha_ > kWallCompressEnterThreshold) {
                EnterState(WeaponState::WallCompressed);
                break;
            }
            if (input.firePressed || input.adsHeld || !input.sprintHeld || !input.movingForward) {
                sprintRaiseRemainingSec_ = kSprintToFireDelaySec;
                EnterState(WeaponState::Ready);
            }
            break;
        }

        case WeaponState::WallCompressed: {
            if (compressionAlpha_ < kWallCompressExitThreshold) {
                EnterState(WeaponState::Ready);
            }
            break;
        }

        case WeaponState::Bandaging: {
            if (!input.bandageHeld || input.firePressed || (input.sprintHeld && input.movingForward)) {
                events.bandageCancelled = true;
                EnterState(WeaponState::Ready);
                break;
            }
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                events.bandageCompleted = true;
                EnterState(WeaponState::Ready);
            }
            break;
        }

        case WeaponState::Stunned: {
            if (stateElapsedSec_ >= activeStateDurationSec_) {
                EnterState(WeaponState::Ready);
            }
            break;
        }
    }

    UpdateADSAlpha(input, dt);
    return events;
}

}  // namespace p54
