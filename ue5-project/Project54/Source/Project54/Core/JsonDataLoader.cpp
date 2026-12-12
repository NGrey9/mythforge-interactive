#include "JsonDataLoader.h"

#include <cctype>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>
#include <variant>

namespace p54 {
namespace json_detail {

struct JsonValue;
using JsonObject = std::map<std::string, JsonValue>;
using JsonArray = std::vector<JsonValue>;

struct JsonValue {
    std::variant<std::nullptr_t, bool, double, std::string, JsonArray, JsonObject> data{nullptr};

    bool IsNull() const { return std::holds_alternative<std::nullptr_t>(data); }
    bool IsBool() const { return std::holds_alternative<bool>(data); }
    bool IsNumber() const { return std::holds_alternative<double>(data); }
    bool IsString() const { return std::holds_alternative<std::string>(data); }
    bool IsArray() const { return std::holds_alternative<JsonArray>(data); }
    bool IsObject() const { return std::holds_alternative<JsonObject>(data); }

    bool AsBool(bool fallback = false) const {
        const auto* val = std::get_if<bool>(&data);
        return (val != nullptr) ? *val : fallback;
    }
    float AsFloat(float fallback = 0.0f) const {
        const auto* val = std::get_if<double>(&data);
        return (val != nullptr) ? static_cast<float>(*val) : fallback;
    }
    int AsInt(int fallback = 0) const {
        const auto* val = std::get_if<double>(&data);
        return (val != nullptr) ? static_cast<int>(std::lround(*val)) : fallback;
    }
    const std::string& AsString() const {
        static const std::string kEmpty;
        const auto* val = std::get_if<std::string>(&data);
        return (val != nullptr) ? *val : kEmpty;
    }
    const JsonArray& AsArray() const {
        static const JsonArray kEmpty;
        const auto* val = std::get_if<JsonArray>(&data);
        return (val != nullptr) ? *val : kEmpty;
    }
    const JsonObject& AsObject() const {
        static const JsonObject kEmpty;
        const auto* val = std::get_if<JsonObject>(&data);
        return (val != nullptr) ? *val : kEmpty;
    }

    const JsonValue* Find(const std::string& key) const {
        const auto* obj = std::get_if<JsonObject>(&data);
        if (obj == nullptr) {
            return nullptr;
        }
        const auto it = obj->find(key);
        return (it != obj->end()) ? &it->second : nullptr;
    }
};

class MiniJsonParser {
public:
    explicit MiniJsonParser(const std::string& src) : src_(src) {}

    bool Parse(JsonValue& outValue, std::string& outError) {
        SkipWhitespace();
        if (!ParseValue(outValue, outError)) {
            return false;
        }
        SkipWhitespace();
        if (pos_ != src_.size()) {
            outError = "Trailing unexpected characters after JSON root";
            return false;
        }
        return true;
    }

private:
    void SkipWhitespace() {
        while (pos_ < src_.size() && std::isspace(static_cast<unsigned char>(src_[pos_]))) {
            ++pos_;
        }
    }

    bool ParseValue(JsonValue& outVal, std::string& outErr) {
        SkipWhitespace();
        if (pos_ >= src_.size()) {
            outErr = "Unexpected end of JSON input";
            return false;
        }
        const char ch = src_[pos_];
        if (ch == '{') return ParseObject(outVal, outErr);
        if (ch == '[') return ParseArray(outVal, outErr);
        if (ch == '"') {
            std::string s;
            if (!ParseString(s, outErr)) return false;
            outVal.data = std::move(s);
            return true;
        }
        if (ch == 't') return ParseLiteral("true", true, outVal, outErr);
        if (ch == 'f') return ParseLiteral("false", false, outVal, outErr);
        if (ch == 'n') return ParseNull(outVal, outErr);
        if (ch == '-' || std::isdigit(static_cast<unsigned char>(ch))) {
            return ParseNumber(outVal, outErr);
        }
        outErr = std::string("Unexpected JSON token '") + ch + "'";
        return false;
    }

    bool ParseLiteral(const char* lit, bool val, JsonValue& outVal, std::string& outErr) {
        const size_t len = std::char_traits<char>::length(lit);
        if (src_.compare(pos_, len, lit) != 0) {
            outErr = std::string("Expected literal ") + lit;
            return false;
        }
        pos_ += len;
        outVal.data = val;
        return true;
    }

    bool ParseNull(JsonValue& outVal, std::string& outErr) {
        if (src_.compare(pos_, 4, "null") != 0) {
            outErr = "Expected literal null";
            return false;
        }
        pos_ += 4;
        outVal.data = nullptr;
        return true;
    }

    bool ParseString(std::string& outStr, std::string& outErr) {
        if (pos_ >= src_.size() || src_[pos_] != '"') {
            outErr = "Expected opening quote for string";
            return false;
        }
        ++pos_;
        outStr.clear();
        while (pos_ < src_.size()) {
            const char c = src_[pos_++];
            if (c == '"') {
                return true;
            }
            if (c == '\\') {
                if (pos_ >= src_.size()) {
                    outErr = "Unterminated escape sequence";
                    return false;
                }
                const char esc = src_[pos_++];
                switch (esc) {
                    case '"': outStr.push_back('"'); break;
                    case '\\': outStr.push_back('\\'); break;
                    case '/': outStr.push_back('/'); break;
                    case 'b': outStr.push_back('\b'); break;
                    case 'f': outStr.push_back('\f'); break;
                    case 'n': outStr.push_back('\n'); break;
                    case 'r': outStr.push_back('\r'); break;
                    case 't': outStr.push_back('\t'); break;
                    case 'u': {
                        if (pos_ + 4 > src_.size()) {
                            outErr = "Invalid unicode escape";
                            return false;
                        }
                        pos_ += 4;
                        outStr.push_back('?');
                        break;
                    }
                    default:
                        outErr = "Unknown string escape character";
                        return false;
                }
            } else {
                outStr.push_back(c);
            }
        }
        outErr = "Unterminated JSON string";
        return false;
    }

    bool ParseNumber(JsonValue& outVal, std::string& outErr) {
        const size_t start = pos_;
        if (src_[pos_] == '-') ++pos_;
        while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
        if (pos_ < src_.size() && src_[pos_] == '.') {
            ++pos_;
            while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
        }
        if (pos_ < src_.size() && (src_[pos_] == 'e' || src_[pos_] == 'E')) {
            ++pos_;
            if (pos_ < src_.size() && (src_[pos_] == '+' || src_[pos_] == '-')) ++pos_;
            while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) ++pos_;
        }
        const std::string numStr = src_.substr(start, pos_ - start);
        char* endPtr = nullptr;
        const double parsed = std::strtod(numStr.c_str(), &endPtr);
        if (endPtr != numStr.c_str() + numStr.size() || !std::isfinite(parsed)) {
            outErr = "Failed to parse JSON number: " + numStr;
            return false;
        }
        outVal.data = parsed;
        return true;
    }

    bool ParseArray(JsonValue& outVal, std::string& outErr) {
        ++pos_;  // skip '['
        JsonArray arr;
        SkipWhitespace();
        if (pos_ < src_.size() && src_[pos_] == ']') {
            ++pos_;
            outVal.data = std::move(arr);
            return true;
        }
        while (pos_ < src_.size()) {
            JsonValue elem;
            if (!ParseValue(elem, outErr)) return false;
            arr.push_back(std::move(elem));
            SkipWhitespace();
            if (pos_ >= src_.size()) {
                outErr = "Unterminated JSON array";
                return false;
            }
            if (src_[pos_] == ']') {
                ++pos_;
                outVal.data = std::move(arr);
                return true;
            }
            if (src_[pos_] != ',') {
                outErr = "Expected ',' or ']' in JSON array";
                return false;
            }
            ++pos_;
        }
        outErr = "Unterminated JSON array";
        return false;
    }

    bool ParseObject(JsonValue& outVal, std::string& outErr) {
        ++pos_;  // skip '{'
        JsonObject obj;
        SkipWhitespace();
        if (pos_ < src_.size() && src_[pos_] == '}') {
            ++pos_;
            outVal.data = std::move(obj);
            return true;
        }
        while (pos_ < src_.size()) {
            SkipWhitespace();
            std::string key;
            if (!ParseString(key, outErr)) return false;
            SkipWhitespace();
            if (pos_ >= src_.size() || src_[pos_] != ':') {
                outErr = "Expected ':' after JSON object key '" + key + "'";
                return false;
            }
            ++pos_;
            JsonValue val;
            if (!ParseValue(val, outErr)) return false;
            obj.emplace(std::move(key), std::move(val));
            SkipWhitespace();
            if (pos_ >= src_.size()) {
                outErr = "Unterminated JSON object";
                return false;
            }
            if (src_[pos_] == '}') {
                ++pos_;
                outVal.data = std::move(obj);
                return true;
            }
            if (src_[pos_] != ',') {
                outErr = "Expected ',' or '}' in JSON object";
                return false;
            }
            ++pos_;
        }
        outErr = "Unterminated JSON object";
        return false;
    }

    const std::string& src_;
    size_t pos_ = 0;
};

bool ReadWholeFile(const std::string& path, std::string& outText, std::string& outErr) {
    std::ifstream ifs(path, std::ios::in | std::ios::binary);
    if (!ifs.is_open()) {
        outErr = "Unable to open file: " + path;
        return false;
    }
    std::ostringstream oss;
    oss << ifs.rdbuf();
    outText = oss.str();
    return true;
}

float GetFloatField(const JsonValue& obj, const std::string& key, float fallback = 0.0f) {
    const JsonValue* v = obj.Find(key);
    return (v != nullptr) ? v->AsFloat(fallback) : fallback;
}

int GetIntField(const JsonValue& obj, const std::string& key, int fallback = 0) {
    const JsonValue* v = obj.Find(key);
    return (v != nullptr) ? v->AsInt(fallback) : fallback;
}

bool GetBoolField(const JsonValue& obj, const std::string& key, bool fallback = false) {
    const JsonValue* v = obj.Find(key);
    return (v != nullptr) ? v->AsBool(fallback) : fallback;
}

std::string GetStringField(const JsonValue& obj, const std::string& key, const std::string& fallback = "") {
    const JsonValue* v = obj.Find(key);
    return (v != nullptr && v->IsString()) ? v->AsString() : fallback;
}

CameraMountOffsetCm ParseCameraMount(const JsonValue& obj, const std::string& key, CameraMountOffsetCm def) {
    const JsonValue* m = obj.Find(key);
    if (m == nullptr || !m->IsObject()) return def;
    def.z = GetFloatField(*m, "Z", def.z);
    def.right = GetFloatField(*m, "Right", def.right);
    def.muzzleZ = GetFloatField(*m, "MuzzleZ", def.muzzleZ);
    return def;
}

}  // namespace json_detail

JsonLoadResult JsonDataLoader::LoadWeaponDatabaseFromFile(const std::string& filePath, WeaponDatabase& outDb) {
    std::string content;
    std::string err;
    if (!json_detail::ReadWholeFile(filePath, content, err)) {
        return {false, err};
    }
    return LoadWeaponDatabaseFromString(content, outDb);
}

JsonLoadResult JsonDataLoader::LoadWeaponDatabaseFromString(const std::string& jsonText, WeaponDatabase& outDb) {
    using namespace json_detail;

    JsonValue root;
    std::string err;
    MiniJsonParser parser(jsonText);
    if (!parser.Parse(root, err) || !root.IsObject()) {
        return {false, err.empty() ? "JSON root must be an object" : err};
    }

    outDb = WeaponDatabase{};

    if (const JsonValue* inv = root.Find("global_invariants"); inv != nullptr && inv->IsObject()) {
        outDb.invariants.spawnFromCameraCenter = GetBoolField(*inv, "SpawnFromCameraCenter", false);
        outDb.invariants.spawnSocketName = GetStringField(*inv, "SpawnSocketName", "MuzzleSocket");
        outDb.invariants.gravityCmPerSecSq = GetFloatField(*inv, "GravityCmPerSecSq", kDefaultGravityCmPerSecSq);
        outDb.invariants.speedOfSoundMPS = GetFloatField(*inv, "SpeedOfSoundMPS", kSpeedOfSoundMPS);
        outDb.invariants.playerBaseMaxHealth = GetFloatField(*inv, "PlayerBaseMaxHealth", 100.0f);
        outDb.invariants.enemyBaseMaxHealth = GetFloatField(*inv, "EnemyBaseMaxHealth", 100.0f);
        outDb.invariants.maxSubstepDtSec = GetFloatField(*inv, "MaxSubstepDtSec", kMaxSubstepDtSec);
        outDb.invariants.playerLockedWeaponCount = GetIntField(
            *inv,
            "PlayerLockedWeaponCount",
            GetIntField(*inv, "Year1VerticalSlicePlayerLockedWeaponCount", 4));

        if (const JsonValue* db = inv->Find("DampingRatioBounds"); db != nullptr && db->IsObject()) {
            outDb.invariants.dampingRatioMin = GetFloatField(*db, "min", kMinDampingRatioZeta);
            outDb.invariants.dampingRatioMax = GetFloatField(*db, "max", kMaxDampingRatioZeta);
        }
        if (const JsonValue* mounts = inv->Find("CameraMountsCm"); mounts != nullptr && mounts->IsObject()) {
            outDb.invariants.standingHipfire = ParseCameraMount(*mounts, "StandingHipfire", outDb.invariants.standingHipfire);
            outDb.invariants.standingADS = ParseCameraMount(*mounts, "StandingADS", outDb.invariants.standingADS);
            outDb.invariants.crouchHipfire = ParseCameraMount(*mounts, "CrouchHipfire", outDb.invariants.crouchHipfire);
            outDb.invariants.prone = ParseCameraMount(*mounts, "Prone", outDb.invariants.prone);
        }
    }

    const JsonValue* weaponsArr = root.Find("weapons");
    if (weaponsArr == nullptr || !weaponsArr->IsArray()) {
        return {false, "Missing 'weapons' array in weapons JSON"};
    }

    for (const JsonValue& wj : weaponsArr->AsArray()) {
        if (!wj.IsObject()) continue;
        WeaponSpec w;
        w.weaponId = GetStringField(wj, "WeaponId");
        w.displayName = GetStringField(wj, "DisplayName");
        w.displayNameVI = GetStringField(wj, "DisplayNameVI");
        w.category = ParseWeaponCategory(GetStringField(wj, "WeaponCategory"));
        w.isFirearm = GetBoolField(wj, "IsFirearm", true);
        w.isExplosiveOrdnance = GetBoolField(wj, "IsExplosiveOrdnance", !w.isFirearm);
        w.isEmplaced = GetBoolField(wj, "IsEmplaced", w.category == WeaponCategory::EmplacedAutocannon);
        w.bipodSupported = GetBoolField(wj, "BipodSupported", false);
        w.playerUsable = GetBoolField(wj, "player_usable", true);
        w.verticalSlicePlayerUsable = GetBoolField(wj, "vertical_slice_player_usable", w.playerUsable);
        w.aiUsable = GetBoolField(wj, "ai_usable", true);
        w.caliberId = GetStringField(wj, "Caliber");
        w.caliber = ParseCaliberType(w.caliberId);
        w.openBolt = GetBoolField(wj, "OpenBolt", false);
        w.chamberRoundSupported = GetBoolField(wj, "ChamberRoundSupported", false);

        if (const JsonValue* modes = wj.Find("FireModes"); modes != nullptr && modes->IsArray()) {
            for (const JsonValue& mj : modes->AsArray()) {
                if (mj.IsString()) {
                    w.fireModes.push_back(ParseFireMode(mj.AsString()));
                }
            }
        }

        w.muzzleVelocityMPS = GetFloatField(wj, "MuzzleVelocityMPS", 0.0f);
        w.throwVelocityMPS = GetFloatField(wj, "ThrowVelocityMPS", 0.0f);
        w.underhandThrowVelocityMPS = GetFloatField(wj, "UnderhandThrowVelocityMPS", 0.0f);
        w.chargeThrustVelocityMPS = GetFloatField(wj, "ChargeThrustVelocityMPS", 0.0f);
        w.placementSlideVelocityMPS = GetFloatField(wj, "PlacementSlideVelocityMPS", 0.0f);
        w.rpm = GetFloatField(wj, "RPM", 0.0f);
        w.minTimeBetweenShotsSec = GetFloatField(wj, "MinTimeBetweenShotsSec", 0.1f);
        w.magCapacity = GetIntField(wj, "MagCapacity", 0);
        w.carryReserveRounds = GetIntField(wj, "CarryReserveRounds", 0);
        w.feedMechanism = GetStringField(wj, "FeedMechanism");
        w.diegeticCheckAction = GetStringField(wj, "DiegeticCheckAction");
        w.chaosDestructionTag = GetStringField(wj, "ChaosDestructionTag");
        w.boltCycleSec = GetFloatField(wj, "BoltCycleSec", 0.0f);
        w.reloadEmptySec = GetFloatField(wj, "ReloadEmptySec", GetFloatField(wj, "ReloadSec", 2.5f));
        w.reloadTacticalSec = GetFloatField(wj, "ReloadTacticalSec", w.reloadEmptySec);
        w.reloadPerRoundSec = GetFloatField(wj, "ReloadPerRoundSec", 0.0f);
        w.reloadOpenCloseOverheadSec = GetFloatField(wj, "ReloadOpenCloseOverheadSec", 0.0f);
        w.diegeticAmmoCheckSec = GetFloatField(wj, "DiegeticAmmoCheckSec", 1.2f);
        w.adsTransitionSec = GetFloatField(wj, "ADSTransitionSec", 0.20f);
        w.weaponWeightKg = GetFloatField(wj, "WeaponWeightKg", 3.5f);
        w.obstructionPullbackCm = GetFloatField(wj, "ObstructionPullbackCm", 60.0f);
        w.penetrationPowerCm = GetFloatField(wj, "PenetrationPower", 0.0f);
        w.armorPenetrationRhaCm = GetFloatField(wj, "ArmorPenetrationRHA_Cm", 0.0f);

        if (const JsonValue* b = wj.Find("Ballistics"); b != nullptr && b->IsObject()) {
            w.ballistics.airDragCoeff = GetFloatField(*b, "AirDragCoeff", 0.0003f);
            w.ballistics.zeroRangeM = GetFloatField(*b, "ZeroRangeM", 50.0f);
            w.ballistics.supersonic = GetBoolField(*b, "Supersonic", true);
            w.ballistics.muzzleFlashIntensity = GetFloatField(*b, "MuzzleFlashIntensity", 0.5f);
            w.ballistics.smokePerShot = GetFloatField(*b, "SmokePerShot", 0.05f);
            w.ballistics.tracerEveryNRounds = GetIntField(*b, "TracerEveryNRounds", 0);
        }

        if (const JsonValue* e = wj.Find("ExplosiveProfile"); e != nullptr && e->IsObject()) {
            w.explosive.fuseDelayMinSec = GetFloatField(*e, "FuseDelayMinSec", 3.5f);
            w.explosive.fuseDelayMaxSec = GetFloatField(*e, "FuseDelayMaxSec", 4.5f);
            w.explosive.fuseDefaultSec = GetFloatField(*e, "FuseDefaultSec", 4.0f);
            w.explosive.yieldKgTNT = GetFloatField(*e, "YieldKgTNT", 0.14f);
            w.explosive.shapedChargeJetVelocityMPS = GetFloatField(*e, "ShapedChargeJetVelocityMPS", 0.0f);
            w.explosive.lethalBlastRadiusCm = GetFloatField(*e, "LethalBlastRadiusCm", 380.0f);
            w.explosive.injuryBlastRadiusCm = GetFloatField(*e, "InjuryBlastRadiusCm", 750.0f);
            w.explosive.tinnitusTriggerRadiusCm = GetFloatField(*e, "TinnitusTriggerRadiusCm", 800.0f);
            w.explosive.aiScatterDetectRadiusCm = GetFloatField(*e, "AIScatterDetectRadiusCm", 600.0f);
            w.explosive.barbedWireClearRadiusCm = GetFloatField(*e, "BarbedWireClearRadiusCm", 0.0f);
            w.explosive.barricadeBreachRadiusCm = GetFloatField(*e, "BarricadeBreachRadiusCm", 0.0f);
            w.explosive.cameraShockwavePunchDeg = GetFloatField(*e, "CameraShockwavePunchDeg", 7.5f);
            w.explosive.lensMudSplashRadiusCm = GetFloatField(*e, "LensMudSplashRadiusCm", 650.0f);
            w.explosive.indoorOverpressureMultiplier = GetFloatField(*e, "IndoorOverpressureMultiplier", 1.45f);
            w.explosive.antiArmorDirectDamage = GetFloatField(*e, "AntiArmorDirectDamage", 0.0f);
            w.explosive.antiAircraftDamage = GetFloatField(*e, "AntiAircraftDamage", 0.0f);
            w.explosive.selfBlastSurvivalRequiresBraceOrRelease =
                GetBoolField(*e, "SelfBlastSurvivalRequiresBraceOrRelease", false);
        }

        if (const JsonValue* turret = wj.Find("EmplacedTurretMechanics"); turret != nullptr && turret->IsObject()) {
            w.emplacedTurret.traverseSpeedDegPerSec = GetFloatField(*turret, "TraverseSpeedDegPerSec", 28.0f);
            w.emplacedTurret.elevationSpeedDegPerSec = GetFloatField(*turret, "ElevationSpeedDegPerSec", 20.0f);
            w.emplacedTurret.elevationMinDeg = GetFloatField(*turret, "ElevationMinDeg", -5.0f);
            w.emplacedTurret.elevationMaxDeg = GetFloatField(*turret, "ElevationMaxDeg", 85.0f);
            w.emplacedTurret.traverseArcDeg = GetFloatField(*turret, "TraverseArcDeg", 360.0f);
            w.emplacedTurret.handwheelInertiaSec = GetFloatField(*turret, "HandwheelInertiaSec", 0.38f);
            w.emplacedTurret.barrelOverheatThresholdRounds = GetIntField(*turret, "BarrelOverheatThresholdRounds", 45);
            w.emplacedTurret.barrelHeatPerRound = GetFloatField(*turret, "BarrelHeatPerRound", 2.25f);
            w.emplacedTurret.passiveCoolRatePerSec = GetFloatField(*turret, "PassiveCoolRatePerSec", 3.2f);
            w.emplacedTurret.wetRagCoolRatePerSec = GetFloatField(*turret, "WetRagCoolRatePerSec", 14.5f);
            w.emplacedTurret.crewLoaderSeatAssisted = GetBoolField(*turret, "CrewLoaderSeatAssisted", false);
        }

        if (const JsonValue* dz = wj.Find("DamageZones"); dz != nullptr && dz->IsObject()) {
            w.damageZones.head = GetFloatField(*dz, "Head", 0.0f);
            w.damageZones.torso = GetFloatField(*dz, "Torso", 0.0f);
            w.damageZones.upperTorso = GetFloatField(*dz, "UpperTorso", w.damageZones.torso);
            w.damageZones.lowerTorso = GetFloatField(*dz, "LowerTorso", w.damageZones.torso);
            w.damageZones.limb = GetFloatField(*dz, "Limb", 0.0f);
        }

        if (const JsonValue* df = wj.Find("DamageFalloff"); df != nullptr && df->IsArray()) {
            for (const JsonValue& pt : df->AsArray()) {
                if (pt.IsObject()) {
                    w.damageFalloff.push_back({
                        GetFloatField(pt, "DistanceM", 0.0f),
                        GetFloatField(pt, "Multiplier", 1.0f)
                    });
                }
            }
            std::sort(w.damageFalloff.begin(), w.damageFalloff.end(),
                      [](const DamageFalloffPoint& a, const DamageFalloffPoint& b) {
                          return a.distanceM < b.distanceM;
                      });
        }

        const JsonValue* dHip = wj.Find("DeadzoneHipfireDeg");
        if (dHip == nullptr || !dHip->IsObject()) {
            dHip = wj.Find("DeadzoneHipDeg");
        }
        if (dHip != nullptr && dHip->IsObject()) {
            w.deadzoneHipfire.yawDeg = GetFloatField(*dHip, "Yaw", 11.0f);
            w.deadzoneHipfire.pitchDeg = GetFloatField(*dHip, "Pitch", 8.0f);
        }

        const JsonValue* dAds = wj.Find("DeadzoneADSDeg");
        if (dAds == nullptr || !dAds->IsObject()) {
            dAds = wj.Find("DeadzoneAdsDeg");
        }
        if (dAds != nullptr && dAds->IsObject()) {
            w.deadzoneADS.yawDeg = GetFloatField(*dAds, "Yaw", 2.5f);
            w.deadzoneADS.pitchDeg = GetFloatField(*dAds, "Pitch", 2.0f);
        }

        w.recoil.transSpringStiffness = GetFloatField(wj, "SpringStiffness", 144.0f);
        w.recoil.transSpringDamping = GetFloatField(wj, "SpringDamping", 16.2f);
        w.recoil.kickBackCm = GetFloatField(wj, "KickBackCm", 2.0f);
        if (const JsonValue* rp = wj.Find("RecoilProfile"); rp != nullptr && rp->IsObject()) {
            w.recoil.rotSpringStiffness = GetFloatField(*rp, "RotSpringStiffness", w.recoil.transSpringStiffness);
            w.recoil.rotSpringDamping = GetFloatField(*rp, "RotSpringDamping", w.recoil.transSpringDamping);
            w.recoil.pitchKickDeg = GetFloatField(*rp, "PitchKickDeg", 1.5f);
            w.recoil.yawKickMinDeg = GetFloatField(*rp, "YawKickMinDeg", -0.8f);
            w.recoil.yawKickMaxDeg = GetFloatField(*rp, "YawKickMaxDeg", 0.8f);
            w.recoil.rollSnapMinDeg = GetFloatField(*rp, "RollSnapMinDeg", -0.8f);
            w.recoil.rollSnapMaxDeg = GetFloatField(*rp, "RollSnapMaxDeg", 0.8f);
            w.recoil.cameraPunchPitchDeg = GetFloatField(*rp, "CameraPunchPitchDeg", 0.8f);
            w.recoil.cameraPunchRollDeg = GetFloatField(*rp, "CameraPunchRollDeg", 0.4f);
            w.recoil.adsMultiplier = GetFloatField(*rp, "ADSMultiplier", 0.80f);
            w.recoil.crouchMultiplier = GetFloatField(*rp, "CrouchMultiplier", 0.82f);
            w.recoil.proneMultiplier = GetFloatField(*rp, "ProneMultiplier", 0.65f);
            w.recoil.bipodDeployedMultiplier = GetFloatField(*rp, "BipodDeployedMultiplier", 0.50f);
        }

        if (const JsonValue* sp = wj.Find("Suppression"); sp != nullptr && sp->IsObject()) {
            w.suppression.nearMissImpulsePlayer = GetFloatField(*sp, "NearMissImpulsePlayer", 20.0f);
            w.suppression.nearMissImpulseAI = GetFloatField(*sp, "NearMissImpulseAI", 22.0f);
            w.suppression.whizRadiusPlayerCm = GetFloatField(*sp, "WhizRadiusPlayerCm", 250.0f);
            w.suppression.whizRadiusAICm = GetFloatField(*sp, "WhizRadiusAICm", 180.0f);
        }

        if (const JsonValue* ac = wj.Find("Acoustics"); ac != nullptr && ac->IsObject()) {
            w.acoustics.loudnessDb = GetFloatField(*ac, "LoudnessDb", 155.0f);
            w.acoustics.aiHearingRadiusM = GetFloatField(*ac, "AIHearingRadiusM", 90.0f);
            w.acoustics.muzzleFlashDetectMultiplier = GetFloatField(*ac, "MuzzleFlashDetectMultiplier", 1.8f);
        }
        w.acoustics.fmodFireEvent = GetStringField(wj, "FMODFireEvent");
        if (const JsonValue* fe = wj.Find("FMODEvents"); fe != nullptr && fe->IsObject()) {
            if (w.acoustics.fmodFireEvent.empty()) {
                w.acoustics.fmodFireEvent = GetStringField(*fe, "Fire");
            }
            w.acoustics.fmodBoltCycleEvent = GetStringField(*fe, "BoltCycle");
            w.acoustics.fmodReloadEmptyEvent = GetStringField(*fe, "ReloadEmpty");
            w.acoustics.fmodReloadTacticalEvent = GetStringField(*fe, "ReloadTactical");
            w.acoustics.fmodAmmoCheckEvent = GetStringField(*fe, "AmmoCheck");
            w.acoustics.fmodDryFireEvent = GetStringField(*fe, "DryFire");
            w.acoustics.fmodShellDropEvent = GetStringField(*fe, "ShellDrop");
        }

        outDb.weapons.push_back(std::move(w));
    }

    if (outDb.weapons.empty()) {
        return {false, "No weapons loaded from JSON"};
    }
    return {true, ""};
}

JsonLoadResult JsonDataLoader::LoadPenetrationMatrixFromFile(const std::string& filePath, PenetrationMatrix& outMatrix) {
    std::string content;
    std::string err;
    if (!json_detail::ReadWholeFile(filePath, content, err)) {
        return {false, err};
    }
    return LoadPenetrationMatrixFromString(content, outMatrix);
}

JsonLoadResult JsonDataLoader::LoadPenetrationMatrixFromString(const std::string& jsonText, PenetrationMatrix& outMatrix) {
    using namespace json_detail;

    JsonValue root;
    std::string err;
    MiniJsonParser parser(jsonText);
    if (!parser.Parse(root, err) || !root.IsObject()) {
        return {false, err.empty() ? "Penetration JSON root must be an object" : err};
    }

    outMatrix = PenetrationMatrix{};

    if (const JsonValue* inv = root.Find("cover_integrity_invariants"); inv != nullptr && inv->IsObject()) {
        outMatrix.wetSandbagMinStopThicknessCm = GetFloatField(*inv, "WetSandbagMinStopThicknessCm", 30.0f);
        outMatrix.concreteStopsAllSmallArms = GetBoolField(*inv, "ConcreteStopsAllSmallArms", true);
        outMatrix.lightTankArmorStopsAllSmallArms = GetBoolField(*inv, "LightTankArmorStopsAllSmallArms", true);
        outMatrix.maxPenetrationsPerProjectile = GetIntField(*inv, "MaxPenetrationsPerProjectile", 2);
        outMatrix.minRetainedEnergyRatioToContinue = GetFloatField(*inv, "MinRetainedEnergyRatioToContinue", 0.15f);
        outMatrix.penetrationExitTraceStepBackCm = GetFloatField(*inv, "PenetrationExitTraceStepBackCm", 1.0f);
    }

    const JsonValue* surfacesObj = root.Find("surfaces");
    if (surfacesObj == nullptr || !surfacesObj->IsObject()) {
        return {false, "Missing 'surfaces' object in penetration-matrix JSON"};
    }

    for (const auto& [key, sj] : surfacesObj->AsObject()) {
        if (!sj.IsObject()) continue;
        SurfacePenetrationSpec s;
        s.surfaceId = GetStringField(sj, "SurfaceId", key);
        s.surfaceType = ParseSurfaceType(s.surfaceId);
        s.energyLossPercentPer10Cm = GetFloatField(sj, "EnergyLossPercentPer10Cm", 100.0f);
        s.minPerPassEnergyLossPercent = GetFloatField(sj, "MinPerPassEnergyLossPercent", 100.0f);
        s.deflectionJitterDeg = GetFloatField(sj, "DeflectionJitterDeg", 0.0f);
        s.ricochetMaxGrazingAngleDeg = GetFloatField(sj, "RicochetMaxGrazingAngleDeg", 0.0f);
        if (const JsonValue* gs = sj.Find("GuaranteedStopThicknessCm"); gs != nullptr && gs->IsNumber()) {
            s.guaranteedStopThicknessCm = gs->AsFloat(-1.0f);
        }
        s.blocksAllSmallArms = GetBoolField(sj, "BlocksAllSmallArms", false);
        s.blocksAllSmallArmsAt30Cm = GetBoolField(sj, "BlocksAllSmallArmsAt30Cm", true);
        s.impactVFXTag = GetStringField(sj, "ImpactVFXTag");
        s.exitVFXTag = GetStringField(sj, "ExitVFXTag");
        s.chaosDestructionTag = GetStringField(sj, "ChaosDestructionTag");
        s.impactAudioTag = GetStringField(sj, "ImpactAudioTag");
        s.impactAudioTagSMG = GetStringField(sj, "ImpactAudioTagSMG");
        s.exitAudioTag = GetStringField(sj, "ExitAudioTag");
        s.casingBounceAudioTag = GetStringField(sj, "CasingBounceAudioTag");
        s.fmodSurfaceType = GetStringField(sj, "FMODSurfaceType");
        s.steamAudioTransmission = GetFloatField(sj, "SteamAudioTransmission", 0.05f);

        if (const JsonValue* maxPen = sj.Find("MaxPenetrationCm"); maxPen != nullptr && maxPen->IsObject()) {
            for (const auto& [calKey, calVal] : maxPen->AsObject()) {
                const CaliberType ct = ParseCaliberType(calKey);
                if (ct != CaliberType::Unknown) {
                    s.maxPenetrationCm[ct] = calVal.AsFloat(0.0f);
                }
            }
        }

        if (const JsonValue* heavyPen = sj.Find("HeavyOrdnancePenetrationCm"); heavyPen != nullptr && heavyPen->IsObject()) {
            for (const auto& [calKey, calVal] : heavyPen->AsObject()) {
                const CaliberType ct = ParseCaliberType(calKey);
                if (ct != CaliberType::Unknown) {
                    s.heavyOrdnancePenetrationCm[ct] = calVal.AsFloat(0.0f);
                }
            }
        }

        if (s.surfaceType != SurfaceType::None) {
            outMatrix.surfaces[s.surfaceType] = std::move(s);
        }
    }

    if (const JsonValue* props = root.Find("prop_material_tag_mapping"); props != nullptr && props->IsObject()) {
        for (const auto& [propKey, pj] : props->AsObject()) {
            if (!pj.IsObject()) continue;
            PropMaterialMapping m;
            m.propTag = propKey;
            m.surfaceType = ParseSurfaceType(GetStringField(pj, "SurfaceId", "None"));
            m.nominalThicknessCm = GetFloatField(pj, "NominalThicknessCm", 0.0f);
            m.behavior = GetStringField(pj, "Behavior", "StandardBallistic");
            m.impactVFXTag = GetStringField(pj, "ImpactVFXTag");
            m.impactAudioTag = GetStringField(pj, "ImpactAudioTag");
            outMatrix.propMappings[propKey] = std::move(m);
        }
    }

    if (outMatrix.surfaces.empty()) {
        return {false, "No ballistic surfaces loaded from penetration-matrix JSON"};
    }
    return {true, ""};
}

}  // namespace p54
