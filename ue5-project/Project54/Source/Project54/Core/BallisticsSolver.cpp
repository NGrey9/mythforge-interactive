#include "BallisticsSolver.h"

#include <algorithm>
#include <cmath>

namespace p54 {
namespace ballistics_detail {

bool IsRifleOrHeavyCaliber(CaliberType c) {
    return (c == CaliberType::Caliber_762x54mmR ||
            c == CaliberType::Caliber_75x54mm ||
            c == CaliberType::Caliber_37x252mmSR);
}

}  // namespace ballistics_detail

ProjectileState BallisticsSolver::SpawnFromMuzzle(
    const WeaponSpec& weapon,
    const Vec3& muzzlePosCm,
    const Vec3& muzzleForwardDir,
    uint32_t rngSeed,
    float gravityCmPerSecSq) {
    ProjectileState proj;
    proj.weaponId = weapon.weaponId;
    proj.caliber = weapon.caliber;
    proj.originCm = muzzlePosCm;
    proj.prevPositionCm = muzzlePosCm;
    proj.positionCm = muzzlePosCm;
    proj.airDragCoeff = std::max(0.0f, weapon.ballistics.airDragCoeff);
    proj.gravityCmPerSecSq = std::isfinite(gravityCmPerSecSq) ? gravityCmPerSecSq : kDefaultGravityCmPerSecSq;
    proj.rngState = (rngSeed == 0u) ? 0x19540507u : rngSeed;
    proj.spawnedFromMuzzle = true;

    if (!weapon.isFirearm || weapon.muzzleVelocityMPS <= 0.0f ||
        !muzzlePosCm.IsFinite() || !muzzleForwardDir.IsFinite()) {
        proj.active = false;
        return proj;
    }

    const Vec3 dir = muzzleForwardDir.Normalized({1.0f, 0.0f, 0.0f});
    proj.velocityCmPerSec = dir * (weapon.muzzleVelocityMPS * 100.0f);
    proj.retainedEnergyRatio = 1.0f;
    proj.penetrationCount = 0;
    proj.active = true;
    return proj;
}

void BallisticsSolver::StepFlight(ProjectileState& proj, float deltaTimeSec) {
    if (!proj.active) {
        return;
    }
    if (!std::isfinite(deltaTimeSec) || deltaTimeSec <= 0.0f) {
        return;
    }

    const float dt = std::min(deltaTimeSec, kMaxFrameDtSec);
    proj.prevPositionCm = proj.positionCm;

    const int numSubsteps = std::max(1, static_cast<int>(std::ceil(dt / kMaxSubstepDtSec)));
    const float subDt = dt / static_cast<float>(numSubsteps);

    const Vec3 gravityAccel{0.0f, 0.0f, proj.gravityCmPerSecSq};

    for (int i = 0; i < numSubsteps; ++i) {
        const Vec3 vMps = proj.velocityCmPerSec * 0.01f;
        const float speedMps = vMps.Length();
        if (!std::isfinite(speedMps) || speedMps < kMinActiveSpeedMPS) {
            proj.active = false;
            return;
        }

        const float dragFactor = std::min(proj.airDragCoeff * speedMps * subDt, 0.5f);
        const Vec3 velAfterDrag = proj.velocityCmPerSec * (1.0f - dragFactor);

        proj.velocityCmPerSec = velAfterDrag + gravityAccel * subDt;
        const Vec3 stepDisp = proj.velocityCmPerSec * subDt;
        proj.positionCm += stepDisp;
        proj.distanceTraveledCm += stepDisp.Length();
        proj.ageSec += subDt;

        if (!proj.positionCm.IsFinite() || !proj.velocityCmPerSec.IsFinite() ||
            proj.ageSec >= kMaxProjectileLifetimeSec) {
            proj.active = false;
            return;
        }
    }
}

Vec3 BallisticsSolver::ApplyConeDeflection(
    const Vec3& unitDir,
    float maxJitterDeg,
    uint32_t& rngState,
    float& outAngleDeg) {
    outAngleDeg = 0.0f;
    if (maxJitterDeg <= 1e-4f) {
        return unitDir;
    }

    const Vec3 upRef = (std::fabs(unitDir.z) < 0.9f) ? Vec3{0.0f, 0.0f, 1.0f} : Vec3{1.0f, 0.0f, 0.0f};
    const Vec3 tangentU = Vec3::Cross(upRef, unitDir).Normalized({0.0f, 1.0f, 0.0f});
    const Vec3 tangentV = Vec3::Cross(unitDir, tangentU).Normalized({0.0f, 0.0f, 1.0f});

    const float u = NextRandomFloat01(rngState);
    const float phi = NextRandomRange(rngState, 0.0f, 2.0f * kPi);
    const float thetaDeg = maxJitterDeg * std::sqrt(u);
    const float thetaRad = thetaDeg * kDegToRad;
    outAngleDeg = thetaDeg;

    const float sinT = std::sin(thetaRad);
    const float cosT = std::cos(thetaRad);
    const Vec3 deflected =
        unitDir * cosT +
        (tangentU * std::cos(phi) + tangentV * std::sin(phi)) * sinT;
    return deflected.Normalized(unitDir);
}

SurfaceHitResolution BallisticsSolver::ResolveSurfaceHit(
    ProjectileState& proj,
    const PenetrationMatrix& matrix,
    SurfaceType surfaceType,
    const Vec3& hitPointCm,
    const Vec3& hitNormal,
    float wallThicknessCm,
    const std::string& propMaterialTag) {
    SurfaceHitResolution res;
    res.surfaceType = surfaceType;
    res.entryPointCm = hitPointCm;
    res.exitPointCm = hitPointCm;
    res.wallThicknessCm = std::max(0.0f, std::isfinite(wallThicknessCm) ? wallThicknessCm : 0.0f);

    const Vec3 inDir = proj.GetDirection();
    const Vec3 normal = hitNormal.Normalized({0.0f, 0.0f, 1.0f});
    const float absDot = std::clamp(std::fabs(Vec3::Dot(inDir, normal)), 0.0f, 1.0f);
    res.grazingAngleDeg = std::asin(absDot) * kRadToDeg;

    // 1. Check zero-block / shatter clutter tags from penetration-matrix.json prop_material_tag_mapping
    if (!propMaterialTag.empty()) {
        const auto propIt = matrix.propMappings.find(propMaterialTag);
        if (propIt != matrix.propMappings.end()) {
            const auto& pm = propIt->second;
            if (pm.behavior == "ShatterPassThrough" ||
                pm.behavior == "ZeroBlockPassThrough" ||
                pm.behavior == "IgnoreCollision") {
                res.outcome = ImpactOutcome::PassThroughZeroLoss;
                res.newVelocityCmPerSec = proj.velocityCmPerSec;
                res.energyLostRatio = 0.0f;
                res.retainedEnergyRatio = proj.retainedEnergyRatio;
                res.impactVFXTag = pm.impactVFXTag;
                res.impactAudioTag = pm.impactAudioTag;
                return res;
            }
            if (surfaceType == SurfaceType::None) {
                surfaceType = pm.surfaceType;
                res.surfaceType = surfaceType;
            }
        }
    }

    const SurfacePenetrationSpec* surf = matrix.FindSurface(surfaceType);
    if (surf == nullptr) {
        proj.active = false;
        res.outcome = ImpactOutcome::Stopped;
        res.retainedEnergyRatio = 0.0f;
        res.energyLostRatio = 1.0f;
        return res;
    }

    res.impactVFXTag = surf->impactVFXTag;
    res.exitVFXTag = surf->exitVFXTag;
    res.chaosDestructionTag = surf->chaosDestructionTag;
    res.impactAudioTag = surf->impactAudioTag;
    res.fmodSurfaceType = surf->fmodSurfaceType;

    // 2. Enforce P0 Cover Integrity Invariants for infantry small arms while permitting
    // heavy ordnance (37x252mmSR / HEAT_ShapedCharge / HE_Bangalore_Breach) per HeavyOrdnancePenetrationCm.
    const bool isHeavyOrdnance = IsHeavyOrdnanceCaliber(proj.caliber);
    const float baseMaxPenCm = surf->GetMaxPenetrationCm(proj.caliber);

    const bool blockedByConcreteInvariant =
        !isHeavyOrdnance && matrix.concreteStopsAllSmallArms && (surfaceType == SurfaceType::BunkerConcrete);
    const bool blockedByTankArmorInvariant =
        !isHeavyOrdnance && matrix.lightTankArmorStopsAllSmallArms && (surfaceType == SurfaceType::LightTankArmor_M24);
    const bool blockedByWetSandbagInvariant =
        !isHeavyOrdnance &&
        (surfaceType == SurfaceType::WetMudSandbag) &&
        (res.wallThicknessCm >= matrix.wetSandbagMinStopThicknessCm);
    const bool blockedByGuaranteedStop =
        !isHeavyOrdnance &&
        (surf->guaranteedStopThicknessCm >= 0.0f) &&
        (res.wallThicknessCm >= surf->guaranteedStopThicknessCm);
    const bool blockedBySmallArmsFlag = (!isHeavyOrdnance && surf->blocksAllSmallArms);

    const float remainingPenCm = baseMaxPenCm * proj.retainedEnergyRatio;
    const bool cannotPenetrate =
        blockedBySmallArmsFlag ||
        blockedByConcreteInvariant ||
        blockedByTankArmorInvariant ||
        blockedByWetSandbagInvariant ||
        blockedByGuaranteedStop ||
        (baseMaxPenCm <= 0.0f) ||
        (proj.penetrationCount >= matrix.maxPenetrationsPerProjectile) ||
        (res.wallThicknessCm > remainingPenCm);

    if (cannotPenetrate) {
        if (surf->ricochetMaxGrazingAngleDeg > 0.0f &&
            res.grazingAngleDeg > 0.0f &&
            res.grazingAngleDeg < surf->ricochetMaxGrazingAngleDeg &&
            proj.penetrationCount < matrix.maxPenetrationsPerProjectile) {
            const Vec3 reflected = (inDir - normal * (2.0f * Vec3::Dot(inDir, normal))).Normalized(inDir);
            float deflectDeg = 0.0f;
            const Vec3 jitteredDir = ApplyConeDeflection(reflected, 3.0f, proj.rngState, deflectDeg);

            const float retainedAfterRicochet = proj.retainedEnergyRatio * 0.35f;
            if (retainedAfterRicochet >= matrix.minRetainedEnergyRatioToContinue) {
                const float speedScale = std::sqrt(0.35f);
                proj.retainedEnergyRatio = retainedAfterRicochet;
                proj.velocityCmPerSec = jitteredDir * (proj.velocityCmPerSec.Length() * speedScale);
                proj.positionCm = hitPointCm + normal * matrix.penetrationExitTraceStepBackCm;
                proj.prevPositionCm = hitPointCm;
                proj.penetrationCount += 1;

                res.outcome = ImpactOutcome::Ricocheted;
                res.exitPointCm = proj.positionCm;
                res.newVelocityCmPerSec = proj.velocityCmPerSec;
                res.retainedEnergyRatio = proj.retainedEnergyRatio;
                res.energyLostRatio = 0.65f;
                res.deflectionAngleDeg = deflectDeg;
                return res;
            }
        }

        proj.active = false;
        proj.retainedEnergyRatio = 0.0f;
        proj.positionCm = hitPointCm;
        res.outcome = ImpactOutcome::Stopped;
        res.retainedEnergyRatio = 0.0f;
        res.energyLostRatio = 1.0f;
        return res;
    }

    // 3. Penetrable surface: compute kinetic energy bleed
    // For heavy ordnance penetrating armor/concrete (where small-arms energyLoss=100%), scale proportionally
    // by wallThickness / remainingPenCm so 37mm AP/HEAT punches through 2.5cm RHA cleanly!
    float lossFrac = 0.0f;
    if (isHeavyOrdnance && surf->blocksAllSmallArms) {
        lossFrac = Clamp01((res.wallThicknessCm / std::max(0.1f, remainingPenCm)) * 0.72f);
    } else {
        const float thicknessLossPct = surf->energyLossPercentPer10Cm * (res.wallThicknessCm * 0.1f);
        const float lossPct = std::max(surf->minPerPassEnergyLossPercent, thicknessLossPct);
        lossFrac = Clamp01(lossPct * 0.01f);
    }

    const float newEnergy = proj.retainedEnergyRatio * (1.0f - lossFrac);

    if (newEnergy < matrix.minRetainedEnergyRatioToContinue) {
        proj.active = false;
        proj.retainedEnergyRatio = 0.0f;
        proj.positionCm = hitPointCm;
        res.outcome = ImpactOutcome::Stopped;
        res.energyLostRatio = 1.0f;
        res.retainedEnergyRatio = 0.0f;
        return res;
    }

    float deflectDeg = 0.0f;
    const Vec3 outDir = ApplyConeDeflection(inDir, surf->deflectionJitterDeg, proj.rngState, deflectDeg);
    const float newSpeedCmPS = proj.velocityCmPerSec.Length() * std::sqrt(std::max(0.0f, 1.0f - lossFrac));

    const Vec3 exitPoint = hitPointCm + inDir * res.wallThicknessCm;
    proj.retainedEnergyRatio = newEnergy;
    proj.velocityCmPerSec = outDir * newSpeedCmPS;
    proj.positionCm = exitPoint + outDir * matrix.penetrationExitTraceStepBackCm;
    proj.prevPositionCm = exitPoint;
    proj.penetrationCount += 1;

    if (proj.GetSpeedMPS() < kMinActiveSpeedMPS) {
        proj.active = false;
    }

    res.outcome = ImpactOutcome::Penetrated;
    res.exitPointCm = exitPoint;
    res.newVelocityCmPerSec = proj.velocityCmPerSec;
    res.energyLostRatio = lossFrac;
    res.retainedEnergyRatio = newEnergy;
    res.deflectionAngleDeg = deflectDeg;
    return res;
}

std::optional<SurfaceHitResolution> BallisticsSolver::StepAndTrace(
    ProjectileState& proj,
    float deltaTimeSec,
    const PenetrationMatrix& matrix,
    const IBallisticWorldQuery& worldQuery) {
    if (!proj.active) {
        return std::nullopt;
    }

    StepFlight(proj, deltaTimeSec);

    const BallisticTraceHit entryHit = worldQuery.LineTrace(proj.prevPositionCm, proj.positionCm);
    if (!entryHit.hit) {
        return std::nullopt;
    }

    const Vec3 inDir = proj.GetDirection();
    const SurfacePenetrationSpec* surf = matrix.FindSurface(entryHit.surfaceType);
    const float maxProbeCm = (surf != nullptr) ? std::max(surf->GetMaxPenetrationCm(proj.caliber), 35.0f) : 35.0f;

    const Vec3 probeEnd = entryHit.hitPointCm + inDir * (maxProbeCm + matrix.penetrationExitTraceStepBackCm);
    const BallisticTraceHit exitHit = worldQuery.LineTrace(probeEnd, entryHit.hitPointCm);

    float measuredThicknessCm = maxProbeCm + matrix.penetrationExitTraceStepBackCm;
    if (exitHit.hit) {
        measuredThicknessCm = (exitHit.hitPointCm - entryHit.hitPointCm).Length();
    } else if (!entryHit.propMaterialTag.empty()) {
        const auto it = matrix.propMappings.find(entryHit.propMaterialTag);
        if (it != matrix.propMappings.end()) {
            measuredThicknessCm = it->second.nominalThicknessCm;
        }
    }

    return ResolveSurfaceHit(
        proj,
        matrix,
        entryHit.surfaceType,
        entryHit.hitPointCm,
        entryHit.hitNormal,
        measuredThicknessCm,
        entryHit.propMaterialTag);
}

BulletPassbyEvent BallisticsSolver::EvaluatePassby(
    const ProjectileState& proj,
    const Vec3& listenerPosCm,
    float whizRadiusCm,
    float speedOfSoundMPS) {
    BulletPassbyEvent ev;
    if (!proj.active || whizRadiusCm <= 0.0f) {
        return ev;
    }

    const Vec3 seg = proj.positionCm - proj.prevPositionCm;
    const float segLenSq = seg.LengthSq();
    if (segLenSq <= 1e-6f) {
        return ev;
    }

    const float t = Clamp01(Vec3::Dot(listenerPosCm - proj.prevPositionCm, seg) / segLenSq);
    const Vec3 cpa = proj.prevPositionCm + seg * t;
    const float distCm = (listenerPosCm - cpa).Length();

    ev.closestPointCm = cpa;
    ev.distanceCm = distCm;
    ev.bulletSpeedMPS = proj.GetSpeedMPS();
    ev.isSupersonic = (ev.bulletSpeedMPS > speedOfSoundMPS);
    ev.isRifleCaliber = ballistics_detail::IsRifleOrHeavyCaliber(proj.caliber);

    if (distCm <= whizRadiusCm) {
        ev.triggered = true;
        if (ev.isSupersonic && speedOfSoundMPS > 1.0f) {
            const float distFromShooterM = (cpa - proj.originCm).Length() * 0.01f;
            const float soundArrivalSec = distFromShooterM / speedOfSoundMPS;
            const float bulletArrivalSec = distFromShooterM / std::max(ev.bulletSpeedMPS, 1.0f);
            ev.crackBeforeBoomDelaySec = std::max(0.0f, soundArrivalSec - bulletArrivalSec);
        }
    }

    return ev;
}

float BallisticsSolver::EvaluateDamageFalloffMultiplier(
    const std::vector<DamageFalloffPoint>& falloffCurve,
    float distanceM) {
    if (falloffCurve.empty()) {
        return 1.0f;
    }
    const float d = std::max(0.0f, std::isfinite(distanceM) ? distanceM : 0.0f);
    if (d <= falloffCurve.front().distanceM) {
        return falloffCurve.front().multiplier;
    }
    if (d >= falloffCurve.back().distanceM) {
        return falloffCurve.back().multiplier;
    }

    for (size_t i = 0; i + 1 < falloffCurve.size(); ++i) {
        const auto& a = falloffCurve[i];
        const auto& b = falloffCurve[i + 1];
        if (d >= a.distanceM && d <= b.distanceM) {
            const float span = std::max(1e-5f, b.distanceM - a.distanceM);
            const float alpha = (d - a.distanceM) / span;
            return Lerp(a.multiplier, b.multiplier, alpha);
        }
    }
    return falloffCurve.back().multiplier;
}

float BallisticsSolver::ComputeDamage(
    const WeaponSpec& weapon,
    HitZone zone,
    float distanceM,
    float retainedEnergyRatio,
    float incomingDamageScale) {
    float base = weapon.damageZones.torso;
    switch (zone) {
        case HitZone::Head:       base = weapon.damageZones.head; break;
        case HitZone::UpperTorso: base = weapon.damageZones.upperTorso; break;
        case HitZone::LowerTorso: base = weapon.damageZones.lowerTorso; break;
        case HitZone::Limb:       base = weapon.damageZones.limb; break;
    }
    const float falloff = EvaluateDamageFalloffMultiplier(weapon.damageFalloff, distanceM);
    const float energy = Clamp01(std::isfinite(retainedEnergyRatio) ? retainedEnergyRatio : 1.0f);
    const float scale = std::max(0.0f, std::isfinite(incomingDamageScale) ? incomingDamageScale : 1.0f);
    return base * falloff * energy * scale;
}

ExplosionEvaluation BallisticsSolver::EvaluateExplosion(
    const WeaponSpec& explosiveWeapon,
    const Vec3& originCm,
    const Vec3& targetPosCm,
    bool isIndoor) {
    ExplosionEvaluation eval;
    const auto& ep = explosiveWeapon.explosive;
    eval.distanceCm = (targetPosCm - originCm).Length();
    const float distanceM = eval.distanceCm * 0.01f;

    const float mult = EvaluateDamageFalloffMultiplier(explosiveWeapon.damageFalloff, distanceM);
    const float indoorBoost = isIndoor ? ep.indoorOverpressureMultiplier : 1.0f;
    eval.damage = explosiveWeapon.damageZones.torso * mult * indoorBoost;
    eval.isLethal = (eval.distanceCm <= ep.lethalBlastRadiusCm) || (eval.damage >= 100.0f);

    eval.triggerTinnitus = (eval.distanceCm <= ep.tinnitusTriggerRadiusCm);
    eval.triggerAIScatter = (eval.distanceCm <= ep.aiScatterDetectRadiusCm);
    eval.triggerLensMudSplash = (eval.distanceCm <= ep.lensMudSplashRadiusCm);

    if (eval.triggerTinnitus && ep.tinnitusTriggerRadiusCm > 1.0f) {
        eval.tinnitusIntensity01 = Clamp01(1.0f - (eval.distanceCm / ep.tinnitusTriggerRadiusCm) * 0.7f);
        eval.shockwavePunchDeg = ep.cameraShockwavePunchDeg * eval.tinnitusIntensity01;
    }

    return eval;
}

}  // namespace p54
