#pragma once

// Dual-mode UE5.5 / Standalone C++20 API export & platform macro wrapper
#if defined(PROJECT54_API)
    #define P54_CORE_API PROJECT54_API
#elif defined(__UNREAL__) || defined(UE_GAME) || defined(UE_EDITOR) || defined(WITH_ENGINE)
    #include "HAL/Platform.h"
    #if defined(PROJECT54_API)
        #define P54_CORE_API PROJECT54_API
    #else
        #define P54_CORE_API
    #endif
#else
    #define P54_CORE_API
#endif

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

namespace p54 {

constexpr float kPi = 3.14159265358979323846f;
constexpr float kDegToRad = kPi / 180.0f;
constexpr float kRadToDeg = 180.0f / kPi;

// Locked Global Simulation Invariants (match design/gunplay/data/*.json & spatial-metrics.md)
constexpr float kDefaultGravityCmPerSecSq = -980.0f;
constexpr float kSpeedOfSoundMPS = 343.0f;
constexpr float kMaxSubstepDtSec = 0.008333f;  // 120 Hz fixed substep ceiling
constexpr float kMaxFrameDtSec = 0.25f;        // Shared frame delta clamp (UE5 Unity-build safe)
constexpr float kMinDampingRatioZeta = 0.55f;
constexpr float kMaxDampingRatioZeta = 1.15f;
constexpr float kMinCameraStabilityMode = 0.15f;
constexpr float kMaxCameraStabilityMode = 1.00f;
constexpr float kMaxLeanAngleDeg = 22.0f;
constexpr float kMaxLeanCameraRollDeg = 8.5f;

inline float SanitizeFinite(float v, float fallback = 0.0f) {
    return std::isfinite(v) ? v : fallback;
}

struct Vec2 {
    float x = 0.0f;
    float y = 0.0f;

    constexpr Vec2() = default;
    constexpr Vec2(float inX, float inY) : x(inX), y(inY) {}

    constexpr Vec2 operator+(const Vec2& o) const { return {x + o.x, y + o.y}; }
    constexpr Vec2 operator-(const Vec2& o) const { return {x - o.x, y - o.y}; }
    constexpr Vec2 operator*(float s) const { return {x * s, y * s}; }
    Vec2& operator+=(const Vec2& o) { x += o.x; y += o.y; return *this; }
    Vec2& operator-=(const Vec2& o) { x -= o.x; y -= o.y; return *this; }
    Vec2& operator*=(float s) { x *= s; y *= s; return *this; }

    float LengthSq() const { return x * x + y * y; }
    float Length() const { return std::sqrt(LengthSq()); }
    bool IsFinite() const { return std::isfinite(x) && std::isfinite(y); }
};

struct Vec3 {
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;

    constexpr Vec3() = default;
    constexpr Vec3(float inX, float inY, float inZ) : x(inX), y(inY), z(inZ) {}

    constexpr Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    constexpr Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    constexpr Vec3 operator-() const { return {-x, -y, -z}; }
    constexpr Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    constexpr Vec3 operator/(float s) const { return {x / s, y / s, z / s}; }
    Vec3& operator+=(const Vec3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    Vec3& operator-=(const Vec3& o) { x -= o.x; y -= o.y; z -= o.z; return *this; }
    Vec3& operator*=(float s) { x *= s; y *= s; z *= s; return *this; }

    float LengthSq() const { return x * x + y * y + z * z; }
    float Length() const { return std::sqrt(LengthSq()); }
    bool IsFinite() const { return std::isfinite(x) && std::isfinite(y) && std::isfinite(z); }

    Vec3 Normalized(const Vec3& fallback = {1.0f, 0.0f, 0.0f}) const {
        const float lenSq = LengthSq();
        if (!std::isfinite(lenSq) || lenSq <= 1e-12f) {
            return fallback;
        }
        const float invLen = 1.0f / std::sqrt(lenSq);
        return {x * invLen, y * invLen, z * invLen};
    }

    static constexpr float Dot(const Vec3& a, const Vec3& b) {
        return a.x * b.x + a.y * b.y + a.z * b.z;
    }

    static constexpr Vec3 Cross(const Vec3& a, const Vec3& b) {
        return {
            a.y * b.z - a.z * b.y,
            a.z * b.x - a.x * b.z,
            a.x * b.y - a.y * b.x
        };
    }
};

inline constexpr Vec3 operator*(float s, const Vec3& v) { return v * s; }

struct RotatorDeg {
    float pitch = 0.0f;  // +Up / -Down
    float yaw = 0.0f;    // +Right / -Left
    float roll = 0.0f;   // +Clockwise / -Counter-Clockwise

    constexpr RotatorDeg() = default;
    constexpr RotatorDeg(float p, float y, float r) : pitch(p), yaw(y), roll(r) {}

    constexpr RotatorDeg operator+(const RotatorDeg& o) const {
        return {pitch + o.pitch, yaw + o.yaw, roll + o.roll};
    }
    constexpr RotatorDeg operator-(const RotatorDeg& o) const {
        return {pitch - o.pitch, yaw - o.yaw, roll - o.roll};
    }
    constexpr RotatorDeg operator*(float s) const {
        return {pitch * s, yaw * s, roll * s};
    }
    RotatorDeg& operator+=(const RotatorDeg& o) {
        pitch += o.pitch; yaw += o.yaw; roll += o.roll;
        return *this;
    }
    bool IsFinite() const {
        return std::isfinite(pitch) && std::isfinite(yaw) && std::isfinite(roll);
    }
};

enum class Stance : uint8_t {
    Standing = 0,
    Crouch = 1,
    Prone = 2
};

enum class WeaponCategory : uint8_t {
    BoltActionRifle = 0,
    SubmachineGun = 1,
    ThrownExplosive = 2,
    LightMachineGun = 3,
    SemiAutoCarbine = 4,
    PistolSidearm = 5,
    AntiArmorLungeMine = 6,
    BreachingCharge = 7,
    EmplacedAutocannon = 8
};

enum class FireMode : uint8_t {
    BoltAction = 0,
    SemiAuto = 1,
    FullAuto = 2,
    ThrownOverhand = 3,
    ThrownUnderhand = 4,
    ContactThrustDetonate = 5,
    SlidePlaceAndPullFuse = 6
};

enum class CaliberType : uint8_t {
    Caliber_9x19mm = 0,
    Caliber_762x25mm = 1,
    Caliber_762x54mmR = 2,
    Caliber_75x54mm = 3,
    Caliber_HE_TNT = 4,
    Caliber_762x33mm = 5,
    Caliber_765x17mm = 6,
    Caliber_37x252mmSR = 7,
    Caliber_HEAT_ShapedCharge = 8,
    Caliber_HE_Bangalore_Breach = 9,
    Unknown = 255
};

inline bool IsHeavyOrdnanceCaliber(CaliberType c) {
    return c == CaliberType::Caliber_37x252mmSR ||
           c == CaliberType::Caliber_HEAT_ShapedCharge ||
           c == CaliberType::Caliber_HE_Bangalore_Breach;
}

inline bool IsSmallArmsCaliber(CaliberType c) {
    return c == CaliberType::Caliber_9x19mm ||
           c == CaliberType::Caliber_762x25mm ||
           c == CaliberType::Caliber_762x33mm ||
           c == CaliberType::Caliber_765x17mm ||
           c == CaliberType::Caliber_762x54mmR ||
           c == CaliberType::Caliber_75x54mm;
}

// Matches EProject54SurfaceType & design/gunplay/data/penetration-matrix.json (v1.1.0, 8 surfaces)
enum class SurfaceType : uint8_t {
    Wood = 0,
    ColonialBrick = 1,
    WetMudSandbag = 2,
    BunkerConcrete = 3,
    CorrugatedIron = 4,
    ColonialPlasterBrick_1946 = 5,
    BarricadeTimberFurniture = 6,
    LightTankArmor_M24 = 7,
    None = 255
};

enum class HitZone : uint8_t {
    Head = 0,
    UpperTorso = 1,
    LowerTorso = 2,
    Limb = 3
};

struct DamageFalloffPoint {
    float distanceM = 0.0f;
    float multiplier = 1.0f;
};

struct DamageZonesSpec {
    float head = 0.0f;
    float torso = 0.0f;
    float upperTorso = 0.0f;
    float lowerTorso = 0.0f;
    float limb = 0.0f;
};

struct DeadzoneAxesSpec {
    float yawDeg = 11.0f;
    float pitchDeg = 8.0f;
};

struct RecoilProfileSpec {
    float transSpringStiffness = 144.0f;
    float transSpringDamping = 16.2f;
    float rotSpringStiffness = 121.0f;
    float rotSpringDamping = 16.5f;
    float kickBackCm = 0.0f;
    float pitchKickDeg = 0.0f;
    float yawKickMinDeg = 0.0f;
    float yawKickMaxDeg = 0.0f;
    float rollSnapMinDeg = 0.0f;
    float rollSnapMaxDeg = 0.0f;
    float cameraPunchPitchDeg = 0.0f;
    float cameraPunchRollDeg = 0.0f;
    float adsMultiplier = 0.80f;
    float crouchMultiplier = 0.82f;
    float proneMultiplier = 0.65f;
    float bipodDeployedMultiplier = 0.50f;
};

struct BallisticsProfileSpec {
    float airDragCoeff = 0.0003f;
    float zeroRangeM = 50.0f;
    bool supersonic = true;
    float muzzleFlashIntensity = 0.5f;
    float smokePerShot = 0.05f;
    int tracerEveryNRounds = 0;
};

struct ExplosiveProfileSpec {
    float fuseDelayMinSec = 3.5f;
    float fuseDelayMaxSec = 4.5f;
    float fuseDefaultSec = 4.0f;
    float yieldKgTNT = 0.14f;
    float shapedChargeJetVelocityMPS = 0.0f;
    float lethalBlastRadiusCm = 380.0f;
    float injuryBlastRadiusCm = 750.0f;
    float tinnitusTriggerRadiusCm = 800.0f;
    float aiScatterDetectRadiusCm = 600.0f;
    float barbedWireClearRadiusCm = 0.0f;
    float barricadeBreachRadiusCm = 0.0f;
    float cameraShockwavePunchDeg = 7.5f;
    float lensMudSplashRadiusCm = 650.0f;
    float indoorOverpressureMultiplier = 1.45f;
    float antiArmorDirectDamage = 0.0f;
    float antiAircraftDamage = 0.0f;
    bool selfBlastSurvivalRequiresBraceOrRelease = false;
};

struct EmplacedTurretSpec {
    float traverseSpeedDegPerSec = 28.0f;
    float elevationSpeedDegPerSec = 20.0f;
    float elevationMinDeg = -5.0f;
    float elevationMaxDeg = 85.0f;
    float traverseArcDeg = 360.0f;
    float handwheelInertiaSec = 0.38f;
    int barrelOverheatThresholdRounds = 45;
    float barrelHeatPerRound = 2.25f;
    float passiveCoolRatePerSec = 3.2f;
    float wetRagCoolRatePerSec = 14.5f;
    bool crewLoaderSeatAssisted = false;
};

struct SuppressionProfileSpec {
    float nearMissImpulsePlayer = 20.0f;
    float nearMissImpulseAI = 24.0f;
    float whizRadiusPlayerCm = 250.0f;
    float whizRadiusAICm = 180.0f;
};

struct AcousticsProfileSpec {
    float loudnessDb = 155.0f;
    float aiHearingRadiusM = 90.0f;
    float muzzleFlashDetectMultiplier = 1.8f;
    std::string fmodFireEvent;
    std::string fmodBoltCycleEvent;
    std::string fmodReloadEmptyEvent;
    std::string fmodReloadTacticalEvent;
    std::string fmodAmmoCheckEvent;
    std::string fmodDryFireEvent;
    std::string fmodShellDropEvent;
};

// Populated 100% from design/gunplay/data/weapons-*.json (ZERO hardcoded weapon stats!)
struct WeaponSpec {
    std::string weaponId;
    std::string displayName;
    std::string displayNameVI;
    WeaponCategory category = WeaponCategory::BoltActionRifle;
    bool isFirearm = true;
    bool isExplosiveOrdnance = false;
    bool isEmplaced = false;
    bool bipodSupported = false;
    bool playerUsable = true;
    bool verticalSlicePlayerUsable = false;
    bool aiUsable = true;

    std::string caliberId;
    CaliberType caliber = CaliberType::Unknown;
    std::vector<FireMode> fireModes;
    bool openBolt = false;
    bool chamberRoundSupported = false;

    float muzzleVelocityMPS = 0.0f;
    float throwVelocityMPS = 0.0f;
    float underhandThrowVelocityMPS = 0.0f;
    float chargeThrustVelocityMPS = 0.0f;
    float placementSlideVelocityMPS = 0.0f;
    float rpm = 0.0f;
    float minTimeBetweenShotsSec = 0.1f;

    int magCapacity = 0;
    int carryReserveRounds = 0;
    std::string feedMechanism;
    std::string diegeticCheckAction;
    std::string chaosDestructionTag;

    float boltCycleSec = 0.0f;
    float reloadEmptySec = 0.0f;
    float reloadTacticalSec = 0.0f;
    float reloadPerRoundSec = 0.0f;
    float reloadOpenCloseOverheadSec = 0.0f;
    float diegeticAmmoCheckSec = 0.0f;
    float adsTransitionSec = 0.20f;
    float weaponWeightKg = 3.5f;
    float obstructionPullbackCm = 60.0f;
    float penetrationPowerCm = 0.0f;
    float armorPenetrationRhaCm = 0.0f;

    BallisticsProfileSpec ballistics;
    ExplosiveProfileSpec explosive;
    EmplacedTurretSpec emplacedTurret;
    DamageZonesSpec damageZones;
    std::vector<DamageFalloffPoint> damageFalloff;
    DeadzoneAxesSpec deadzoneHipfire;
    DeadzoneAxesSpec deadzoneADS;
    RecoilProfileSpec recoil;
    SuppressionProfileSpec suppression;
    AcousticsProfileSpec acoustics;
};

struct CameraMountOffsetCm {
    float z = 142.0f;
    float right = 8.0f;
    float muzzleZ = 132.0f;
};

struct GlobalWeaponInvariants {
    bool spawnFromCameraCenter = false;
    std::string spawnSocketName = "MuzzleSocket";
    float gravityCmPerSecSq = kDefaultGravityCmPerSecSq;
    float speedOfSoundMPS = kSpeedOfSoundMPS;
    float playerBaseMaxHealth = 100.0f;
    float enemyBaseMaxHealth = 100.0f;
    float dampingRatioMin = kMinDampingRatioZeta;
    float dampingRatioMax = kMaxDampingRatioZeta;
    float maxSubstepDtSec = kMaxSubstepDtSec;
    int playerLockedWeaponCount = 4;

    CameraMountOffsetCm standingHipfire{142.0f, 8.0f, 132.0f};
    CameraMountOffsetCm standingADS{165.0f, 0.0f, 162.0f};
    CameraMountOffsetCm crouchHipfire{105.0f, 6.0f, 92.0f};
    CameraMountOffsetCm prone{38.0f, 4.0f, 26.0f};
};

struct WeaponDatabase {
    GlobalWeaponInvariants invariants;
    std::vector<WeaponSpec> weapons;

    const WeaponSpec* FindById(const std::string& id) const {
        for (const auto& w : weapons) {
            if (w.weaponId == id) {
                return &w;
            }
        }
        return nullptr;
    }
};

struct SurfacePenetrationSpec {
    std::string surfaceId;
    SurfaceType surfaceType = SurfaceType::None;
    std::unordered_map<CaliberType, float> maxPenetrationCm;
    std::unordered_map<CaliberType, float> heavyOrdnancePenetrationCm;
    float energyLossPercentPer10Cm = 100.0f;
    float minPerPassEnergyLossPercent = 100.0f;
    float deflectionJitterDeg = 0.0f;
    float ricochetMaxGrazingAngleDeg = 0.0f;
    float guaranteedStopThicknessCm = -1.0f;  // >= 0 enforces hard stop for small arms at or above this thickness
    bool blocksAllSmallArms = false;
    bool blocksAllSmallArmsAt30Cm = true;
    std::string impactVFXTag;
    std::string exitVFXTag;
    std::string chaosDestructionTag;
    std::string impactAudioTag;
    std::string impactAudioTagSMG;
    std::string exitAudioTag;
    std::string casingBounceAudioTag;
    std::string fmodSurfaceType;
    float steamAudioTransmission = 0.05f;

    float GetMaxPenetrationCm(CaliberType caliber) const {
        const auto it = maxPenetrationCm.find(caliber);
        if (it != maxPenetrationCm.end()) {
            return it->second;
        }
        const auto hit = heavyOrdnancePenetrationCm.find(caliber);
        return (hit != heavyOrdnancePenetrationCm.end()) ? hit->second : 0.0f;
    }
};

struct PropMaterialMapping {
    std::string propTag;
    SurfaceType surfaceType = SurfaceType::None;
    float nominalThicknessCm = 0.0f;
    std::string behavior;  // StandardBallistic, ShatterPassThrough, ZeroBlockPassThrough, IgnoreCollision
    std::string impactVFXTag;
    std::string impactAudioTag;
};

struct PenetrationMatrix {
    float wetSandbagMinStopThicknessCm = 30.0f;
    bool concreteStopsAllSmallArms = true;
    bool lightTankArmorStopsAllSmallArms = true;
    int maxPenetrationsPerProjectile = 2;
    float minRetainedEnergyRatioToContinue = 0.15f;
    float penetrationExitTraceStepBackCm = 1.0f;

    std::unordered_map<SurfaceType, SurfacePenetrationSpec> surfaces;
    std::unordered_map<std::string, PropMaterialMapping> propMappings;

    const SurfacePenetrationSpec* FindSurface(SurfaceType type) const {
        const auto it = surfaces.find(type);
        return (it != surfaces.end()) ? &it->second : nullptr;
    }
};

// Deterministic lightweight PRNG (xorshift32) for reproducible tests & zero global state
inline uint32_t NextRandomU32(uint32_t& state) {
    uint32_t x = (state == 0u) ? 0x6D2B79F5u : state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    state = x;
    return x;
}

inline float NextRandomFloat01(uint32_t& state) {
    return static_cast<float>(NextRandomU32(state) >> 8) * (1.0f / 16777216.0f);
}

inline float NextRandomRange(uint32_t& state, float minVal, float maxVal) {
    return minVal + (maxVal - minVal) * NextRandomFloat01(state);
}

inline float Lerp(float a, float b, float t) {
    return a + (b - a) * t;
}

inline float Clamp01(float v) {
    return std::clamp(v, 0.0f, 1.0f);
}

inline CaliberType ParseCaliberType(const std::string& caliberStr) {
    if (caliberStr == "9x19mm") return CaliberType::Caliber_9x19mm;
    if (caliberStr == "7.62x25mm") return CaliberType::Caliber_762x25mm;
    if (caliberStr == "7.62x33mm") return CaliberType::Caliber_762x33mm;
    if (caliberStr == "7.65x17mm") return CaliberType::Caliber_765x17mm;
    if (caliberStr == "7.62x54mmR") return CaliberType::Caliber_762x54mmR;
    if (caliberStr == "7.5x54mm") return CaliberType::Caliber_75x54mm;
    if (caliberStr == "37x252mmSR") return CaliberType::Caliber_37x252mmSR;
    if (caliberStr == "HEAT_ShapedCharge") return CaliberType::Caliber_HEAT_ShapedCharge;
    if (caliberStr == "HE_Bangalore_Breach") return CaliberType::Caliber_HE_Bangalore_Breach;
    if (caliberStr == "HE_TNT_Blast") return CaliberType::Caliber_HE_TNT;
    return CaliberType::Unknown;
}

inline SurfaceType ParseSurfaceType(const std::string& surfaceStr) {
    if (surfaceStr == "Wood") return SurfaceType::Wood;
    if (surfaceStr == "ColonialBrick") return SurfaceType::ColonialBrick;
    if (surfaceStr == "WetMudSandbag") return SurfaceType::WetMudSandbag;
    if (surfaceStr == "BunkerConcrete") return SurfaceType::BunkerConcrete;
    if (surfaceStr == "CorrugatedIron") return SurfaceType::CorrugatedIron;
    if (surfaceStr == "ColonialPlasterBrick_1946") return SurfaceType::ColonialPlasterBrick_1946;
    if (surfaceStr == "BarricadeTimberFurniture") return SurfaceType::BarricadeTimberFurniture;
    if (surfaceStr == "LightTankArmor_M24") return SurfaceType::LightTankArmor_M24;
    return SurfaceType::None;
}

inline WeaponCategory ParseWeaponCategory(const std::string& catStr) {
    if (catStr == "BoltActionRifle") return WeaponCategory::BoltActionRifle;
    if (catStr == "SubmachineGun") return WeaponCategory::SubmachineGun;
    if (catStr == "ThrownExplosive") return WeaponCategory::ThrownExplosive;
    if (catStr == "LightMachineGun") return WeaponCategory::LightMachineGun;
    if (catStr == "SemiAutoCarbine") return WeaponCategory::SemiAutoCarbine;
    if (catStr == "PistolSidearm") return WeaponCategory::PistolSidearm;
    if (catStr == "AntiArmorLungeMine") return WeaponCategory::AntiArmorLungeMine;
    if (catStr == "BreachingCharge") return WeaponCategory::BreachingCharge;
    if (catStr == "EmplacedAutocannon") return WeaponCategory::EmplacedAutocannon;
    return WeaponCategory::ThrownExplosive;
}

inline FireMode ParseFireMode(const std::string& modeStr) {
    if (modeStr == "BoltAction") return FireMode::BoltAction;
    if (modeStr == "SemiAuto") return FireMode::SemiAuto;
    if (modeStr == "FullAuto") return FireMode::FullAuto;
    if (modeStr == "ThrownOverhand") return FireMode::ThrownOverhand;
    if (modeStr == "ThrownUnderhand") return FireMode::ThrownUnderhand;
    if (modeStr == "ContactThrustDetonate") return FireMode::ContactThrustDetonate;
    if (modeStr == "SlidePlaceAndPullFuse") return FireMode::SlidePlaceAndPullFuse;
    return FireMode::SemiAuto;
}

}  // namespace p54
