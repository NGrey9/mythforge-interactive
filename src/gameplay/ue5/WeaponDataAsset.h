#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Chaos/ChaosEngineInterface.h"

#include "../core/GameplayTypes.h"
#include "../core/SpringRecoilSolver.h"
#include "Project54AudioRouter.h"

#include "WeaponDataAsset.generated.h"

UENUM(BlueprintType)
enum class EProject54WeaponCategory : uint8 {
    BoltActionRifle = 0,
    SubmachineGun = 1,
    ThrownExplosive = 2
};

UENUM(BlueprintType)
enum class EProject54FireMode : uint8 {
    BoltAction = 0,
    SemiAuto = 1,
    FullAuto = 2,
    ThrownOverhand = 3,
    ThrownUnderhand = 4
};

USTRUCT(BlueprintType)
struct FProject54DamageFalloffPoint {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float DistanceM = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float Multiplier = 1.0f;
};

USTRUCT(BlueprintType)
struct FProject54DamageZones {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float Head = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float UpperTorso = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float LowerTorso = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float Limb = 0.0f;
};

USTRUCT(BlueprintType)
struct FProject54DeadzoneProfile {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
    float HipfireMaxYawDeg = 11.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
    float HipfireMaxPitchDeg = 8.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
    float ADSMaxYawDeg = 2.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
    float ADSMaxPitchDeg = 2.0f;
};

USTRUCT(BlueprintType)
struct FProject54RecoilSpringProfile {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float TransSpringStiffness = 144.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float TransSpringDamping = 16.2f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float RotSpringStiffness = 121.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float RotSpringDamping = 16.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float KickBackCm = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float PitchKickDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float YawKickMinDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float YawKickMaxDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float RollSnapMinDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float RollSnapMaxDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float CameraPunchPitchDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float CameraPunchRollDeg = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float ADSMultiplier = 0.80f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float CrouchMultiplier = 0.82f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    float ProneMultiplier = 0.65f;
};

USTRUCT(BlueprintType)
struct FProject54ExplosiveProfile {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float FuseDelayMinSec = 3.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float FuseDelayMaxSec = 4.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float FuseDefaultSec = 4.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float YieldKgTNT = 0.14f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float LethalBlastRadiusCm = 380.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float InjuryBlastRadiusCm = 750.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float TinnitusTriggerRadiusCm = 800.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float AIScatterDetectRadiusCm = 600.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float CameraShockwavePunchDeg = 7.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float LensMudSplashRadiusCm = 650.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    float IndoorOverpressureMultiplier = 1.45f;
};

USTRUCT(BlueprintType)
struct FProject54WeaponFMODEvents {
    GENERATED_BODY()

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString Fire;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString BoltCycle;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString ReloadEmpty;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString ReloadTactical;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString AmmoCheck;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString DryFire;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FString ShellDrop;
};

// -----------------------------------------------------------------------------
// Data-Driven UWeaponDataAsset populated from design/gunplay/data/weapons-1954-hill-a1.json
// NEVER hardcodes weapon stats in C++!
// -----------------------------------------------------------------------------

UCLASS(BlueprintType)
class PROJECT54_API UWeaponDataAsset : public UPrimaryDataAsset {
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    FName WeaponId = NAME_None;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    FText DisplayName;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    EProject54WeaponCategory WeaponCategory = EProject54WeaponCategory::BoltActionRifle;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    bool bIsFirearm = true;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    bool bPlayerUsable = true;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    bool bAIUsable = true;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
    FName Caliber = NAME_None;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
    TArray<EProject54FireMode> FireModes;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
    bool bOpenBolt = false;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
    bool bChamberRoundSupported = false;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
    FName MuzzleSocketName = FName(TEXT("MuzzleSocket"));

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float MuzzleVelocityMPS = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float AirDragCoeff = 0.0003f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float RPM = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float MinTimeBetweenShotsSec = 0.1f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    int32 MagCapacity = 0;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    int32 CarryReserveRounds = 0;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float BoltCycleSec = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ReloadEmptySec = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ReloadTacticalSec = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ReloadPerRoundSec = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ReloadOpenCloseOverheadSec = 0.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float DiegeticAmmoCheckSec = 1.2f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ADSTransitionSec = 0.20f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
    float ObstructionPullbackCm = 60.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    float SmokePerShot = 0.05f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    FProject54DamageZones DamageZones;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    TArray<FProject54DamageFalloffPoint> DamageFalloff;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
    FProject54DeadzoneProfile Deadzone;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
    FProject54RecoilSpringProfile RecoilProfile;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
    FProject54ExplosiveProfile ExplosiveProfile;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Suppression")
    float NearMissImpulsePlayer = 20.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Suppression")
    float NearMissImpulseAI = 24.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Suppression")
    float WhizRadiusPlayerCm = 250.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Suppression")
    float WhizRadiusAICm = 180.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    float LoudnessDb = 155.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    float AIHearingRadiusM = 90.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
    FProject54WeaponFMODEvents FMODEvents;

    // Populates this asset directly from pure-C++ WeaponSpec (loaded from weapons-1954-hill-a1.json)
    void PopulateFromCoreSpec(const p54::WeaponSpec& CoreSpec);

    // Converts UE5 DataAsset back into pure-C++20 simulation struct for core/ kernels
    p54::WeaponSpec ToCoreWeaponSpec() const;

    // Verifies damping ratio zeta in [0.55, 1.15], ADS < Hipfire deadzone, and firearm velocity bounds
    UFUNCTION(BlueprintCallable, Category = "Project54|Validation")
    bool ValidateBallisticInvariants(FString& OutErrorMessage) const;

    virtual FPrimaryAssetId GetPrimaryAssetId() const override {
        return FPrimaryAssetId(FName(TEXT("WeaponData")), WeaponId);
    }
};

// -----------------------------------------------------------------------------
// Data-Driven Penetration Matrix Asset matching design/gunplay/data/penetration-matrix.json
// -----------------------------------------------------------------------------

UCLASS(BlueprintType)
class PROJECT54_API UPenetrationMatrixDataAsset : public UPrimaryDataAsset {
    GENERATED_BODY()

public:
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    FString SourceJsonRelativePath = TEXT("design/gunplay/data/penetration-matrix.json");

    // Maps UE5 Physical Material surfaces to locked 5-surface Project: 54 contract
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
    TMap<TEnumAsByte<EPhysicalSurface>, EProject54SurfaceType> PhysicalSurfaceMap;

    UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
    bool ReloadFromJsonFile(const FString& AbsoluteJsonPath, FString& OutError);

    EProject54SurfaceType ResolveSurfaceType(EPhysicalSurface PhysSurface) const {
        if (const EProject54SurfaceType* Found = PhysicalSurfaceMap.Find(PhysSurface)) {
            return *Found;
        }
        return EProject54SurfaceType::None;
    }

    const p54::PenetrationMatrix& GetCoreMatrix() const { return CachedCoreMatrix; }

private:
    p54::PenetrationMatrix CachedCoreMatrix;
};
