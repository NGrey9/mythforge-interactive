#pragma once

#include "GameplayTypes.h"

#include <string>

namespace p54 {

struct JsonLoadResult {
    bool success = false;
    std::string errorMessage;
};

class P54_CORE_API JsonDataLoader {
public:
    static JsonLoadResult LoadWeaponDatabaseFromFile(const std::string& filePath, WeaponDatabase& outDb);
    static JsonLoadResult LoadWeaponDatabaseFromString(const std::string& jsonText, WeaponDatabase& outDb);

    static JsonLoadResult LoadPenetrationMatrixFromFile(const std::string& filePath, PenetrationMatrix& outMatrix);
    static JsonLoadResult LoadPenetrationMatrixFromString(const std::string& jsonText, PenetrationMatrix& outMatrix);
};

}  // namespace p54
