#pragma once

#include "GameplayTypes.h"

#include <optional>
#include <string>
#include <vector>

namespace p54 {

struct ProjectileState {
    std::string weaponId;
    CaliberType caliber = CaliberType::Unknown;
    Vec3 originCm{0.0f, 0.0f, 0.0f};
    Vec3 prevPositionCm{0.0f, 0.0f, 0.0f};
    Vec3 positionCm{0.0f, 0.0f, 0.0f};
    Vec3 velocityCmPerSec{0.0f, 0.0f, 0.0f};

    float airDragCoeff = 0.00028f;
    float gravityCmPerSecSq = kDefaultGravityCmPerSecSq;
    float distanceTraveledCm = 0.0f;
    float ageSec = 0.0f;
    float retainedEnergyRatio = 1.0f;
    int penetrationCount = 0;

    bool active = false;
    bool spawnedFromMuzzle = true;
    uint32_t rngState = 0x19540507u;

    float GetSpeedMPS() const { return velocityCmPerSec.Length() * 0.01f; }
    Vec3 GetDirection() const { return velocityCmPerSec.Normalized({1.0f, 0.0f, 0.0f}); }
};

enum class ImpactOutcome : uint8_t {
    Stopped = 0,
    Penetrated = 1,
    Ricocheted = 2,
    PassThroughZeroLoss = 3
};

struct SurfaceHitResolution {
    ImpactOutcome outcome = ImpactOutcome::Stopped;
    SurfaceType surfaceType = SurfaceType::None;
    Vec3 entryPointCm{0.0f, 0.0f, 0.0f};
    Vec3 exitPointCm{0.0f, 0.0f, 0.0f};
    Vec3 newVelocityCmPerSec{0.0f, 0.0f, 0.0f};
    float wallThicknessCm = 0.0f;
    float energyLostRatio = 1.0f;
    float retainedEnergyRatio = 0.0f;
    float deflectionAngleDeg = 0.0f;
    float grazingAngleDeg = 90.0f;
    std::string impactVFXTag;
    std::string exitVFXTag;
    std::string chaosDestructionTag;
    std::string impactAudioTag;
    std::string fmodSurfaceType;
};

struct BulletPassbyEvent {
    bool triggered = false;
    Vec3 closestPointCm{0.0f, 0.0f, 0.0f};
    float distanceCm = 0.0f;
    float bulletSpeedMPS = 0.0f;
    bool isSupersonic = false;
    bool isRifleCaliber = false;
    // Physical time gap between supersonic Mach crack and delayed muzzle boom
    float crackBeforeBoomDelaySec = 0.0f;
};

struct ExplosionEvaluation {
    float distanceCm = 0.0f;
    float damage = 0.0f;
    bool isLethal = false;
    bool triggerTinnitus = false;
    bool triggerAIScatter = false;
    bool triggerLensMudSplash = false;
    float tinnitusIntensity01 = 0.0f;
    float shockwavePunchDeg = 0.0f;
};

// Pure-C++ trace abstraction (implemented by unit-test mock walls or UE5 UWorld traces)
struct BallisticTraceHit {
    bool hit = false;
    Vec3 hitPointCm{0.0f, 0.0f, 0.0f};
    Vec3 hitNormal{0.0f, 0.0f, 1.0f};
    float distanceCm = 0.0f;
    SurfaceType surfaceType = SurfaceType::None;
    std::string propMaterialTag;
};

class P54_CORE_API IBallisticWorldQuery {
public:
    virtual ~IBallisticWorldQuery() = default;
    virtual BallisticTraceHit LineTrace(const Vec3& startCm, const Vec3& endCm) const = 0;
};

class P54_CORE_API BallisticsSolver {
public:
    static constexpr float kMaxProjectileLifetimeSec = 6.0f;
    static constexpr float kMinActiveSpeedMPS = 30.0f;

    // Creates a physical projectile strictly from 3D MuzzleSocket position & barrel forward vector
    static ProjectileState SpawnFromMuzzle(
        const WeaponSpec& weapon,
        const Vec3& muzzlePosCm,
        const Vec3& muzzleForwardDir,
        uint32_t rngSeed = 0x19540507u,
        float gravityCmPerSecSq = kDefaultGravityCmPerSecSq);

    // Advances trajectory with fixed substep cap (<= 0.008333s) and sets [prevPositionCm -> positionCm]
    static void StepFlight(ProjectileState& proj, float deltaTimeSec);

    // Evaluates wall-thickness penetration, energy loss, deflection cone & shallow ricochet
    // strictly matching design/gunplay/data/penetration-matrix.json
    static SurfaceHitResolution ResolveSurfaceHit(
        ProjectileState& proj,
        const PenetrationMatrix& matrix,
        SurfaceType surfaceType,
        const Vec3& hitPointCm,
        const Vec3& hitNormal,
        float wallThicknessCm,
        const std::string& propMaterialTag = "");

    // Swept trace [prevPositionCm -> positionCm] + backward exit trace to measure real wall thickness
    static std::optional<SurfaceHitResolution> StepAndTrace(
        ProjectileState& proj,
        float deltaTimeSec,
        const PenetrationMatrix& matrix,
        const IBallisticWorldQuery& worldQuery);

    // Closest Point of Approach (CPA) check for Supersonic Bullet Snap (<= 250 cm Player / <= 180 cm AI)
    static BulletPassbyEvent EvaluatePassby(
        const ProjectileState& proj,
        const Vec3& listenerPosCm,
        float whizRadiusCm,
        float speedOfSoundMPS = kSpeedOfSoundMPS);

    // Piecewise linear damage falloff * zone multiplier * retained energy * incoming difficulty scale
    static float ComputeDamage(
        const WeaponSpec& weapon,
        HitZone zone,
        float distanceM,
        float retainedEnergyRatio = 1.0f,
        float incomingDamageScale = 1.0f);

    static float EvaluateDamageFalloffMultiplier(
        const std::vector<DamageFalloffPoint>& falloffCurve,
        float distanceM);

    // Evaluates OF-37 / Thu Phao, Bom Ba Cang, Bangalore Torpedo, or 37mm HE burst at TargetPosCm
    static ExplosionEvaluation EvaluateExplosion(
        const WeaponSpec& explosiveWeapon,
        const Vec3& originCm,
        const Vec3& targetPosCm,
        bool isIndoor);

private:
    static Vec3 ApplyConeDeflection(const Vec3& unitDir, float maxJitterDeg, uint32_t& rngState, float& outAngleDeg);
};

}  // namespace p54
