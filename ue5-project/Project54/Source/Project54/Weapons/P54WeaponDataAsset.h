// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Chaos/ChaosEngineInterface.h"
#include "Engine/DataAsset.h"

#include "Core/GameplayTypes.h"
#include "Core/P54CombatEventBus.h"
#include "Core/SpringRecoilSolver.h"

#include "P54WeaponDataAsset.generated.h"

class UMaterialInterface;
class UNiagaraSystem;
class USkeletalMesh;
class USoundBase;

UENUM(BlueprintType)
enum class EP54WeaponCategory : uint8
{
	BoltActionRifle    = 0,
	SubmachineGun      = 1,
	ThrownExplosive    = 2,
	LightMachineGun    = 3,
	SemiAutoCarbine    = 4,
	PistolSidearm      = 5,
	AntiArmorLungeMine = 6,
	BreachingCharge    = 7,
	EmplacedAutocannon = 8
};

UENUM(BlueprintType)
enum class EP54FireMode : uint8
{
	BoltAction            = 0,
	SemiAuto              = 1,
	FullAuto              = 2,
	ThrownOverhand        = 3,
	ThrownUnderhand       = 4,
	ContactThrustDetonate = 5,
	SlidePlaceAndPullFuse = 6
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54DamageFalloffPoint
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float DistanceM = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float Multiplier = 1.0f;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54DamageZones
{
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
struct PROJECT54_API FP54DeadzoneProfile
{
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
struct PROJECT54_API FP54RecoilSpringProfile
{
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

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
	float BipodDeployedMultiplier = 0.50f;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54ExplosiveProfile
{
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
	float ShapedChargeJetVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float LethalBlastRadiusCm = 380.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float InjuryBlastRadiusCm = 750.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float TinnitusTriggerRadiusCm = 800.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float AIScatterDetectRadiusCm = 600.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float BarbedWireClearRadiusCm = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float BarricadeBreachRadiusCm = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float CameraShockwavePunchDeg = 7.5f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float LensMudSplashRadiusCm = 650.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float IndoorOverpressureMultiplier = 1.45f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float AntiArmorDirectDamage = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	float AntiAircraftDamage = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	bool bSelfBlastSurvivalRequiresBraceOrRelease = false;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54EmplacedTurretProfile
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float TraverseSpeedDegPerSec = 28.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float ElevationSpeedDegPerSec = 20.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float ElevationMinDeg = -5.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float ElevationMaxDeg = 85.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float TraverseArcDeg = 360.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float HandwheelInertiaSec = 0.38f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	int32 BarrelOverheatThresholdRounds = 45;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float BarrelHeatPerRound = 2.25f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float PassiveCoolRatePerSec = 3.2f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	float WetRagCoolRatePerSec = 14.5f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	bool bCrewLoaderSeatAssisted = false;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54WeaponAudioEvents
{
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

/**
 * Data-Driven Weapon PrimaryDataAsset populated directly from:
 *   - design/gunplay/data/weapons-full-campaign-1946-1954.json (12 weapons & heavy ordnance)
 *   - design/gunplay/data/weapons-1954-hill-a1.json (5 Year-1 Vertical Slice weapons)
 * ZERO weapon stats are ever hardcoded in C++.
 */
UCLASS(BlueprintType)
class PROJECT54_API UP54WeaponDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FName WeaponId = NAME_None;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FText DisplayName;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FString DisplayNameVI;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	EP54WeaponCategory WeaponCategory = EP54WeaponCategory::BoltActionRifle;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bIsFirearm = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bIsExplosiveOrdnance = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bIsEmplaced = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bBipodSupported = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bPlayerUsable = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bVerticalSlicePlayerUsable = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	bool bAIUsable = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FName Caliber = NAME_None;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	TArray<EP54FireMode> FireModes;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	bool bOpenBolt = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	bool bChamberRoundSupported = false;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	FName MuzzleSocketName = FName(TEXT("MuzzleSocket"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	FName ShellEjectSocketName = FName(TEXT("ShellEjectSocket"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	FString DiegeticCheckAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Mechanics")
	FString ChaosDestructionTag;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float MuzzleVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float ThrowVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float UnderhandThrowVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float ChargeThrustVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float PlacementSlideVelocityMPS = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float AirDragCoeff = 0.0003f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float ZeroRangeM = 50.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	bool bSupersonic = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float MuzzleFlashIntensity = 0.5f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float SmokePerShot = 0.05f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	int32 TracerEveryNRounds = 0;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float RPM = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float MinTimeBetweenShotsSec = 0.1f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	int32 MagCapacity = 0;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	int32 CarryReserveRounds = 0;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float PenetrationPowerCm = 0.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	float ArmorPenetrationRhaCm = 0.0f;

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
	float WeaponWeightKg = 3.5f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Handling")
	float ObstructionPullbackCm = 60.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	FP54DamageZones DamageZones;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	TArray<FP54DamageFalloffPoint> DamageFalloff;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "FreeAim")
	FP54DeadzoneProfile Deadzone;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Recoil")
	FP54RecoilSpringProfile RecoilProfile;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Explosive")
	FP54ExplosiveProfile ExplosiveProfile;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "EmplacedTurret")
	FP54EmplacedTurretProfile EmplacedTurretProfile;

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
	FP54WeaponAudioEvents AudioEvents;

	// Visual, Niagara VFX & MetaSounds Asset Hooks (Data-Driven)
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets")
	TSoftObjectPtr<USkeletalMesh> WeaponSkeletalMesh;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|VFX")
	TSoftObjectPtr<UNiagaraSystem> MuzzleCorditeVFX;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|VFX")
	TSoftObjectPtr<UNiagaraSystem> BrassCasingVFX;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|VFX")
	TSoftObjectPtr<UNiagaraSystem> DetonationVFX;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Audio")
	TSoftObjectPtr<USoundBase> FireMetaSound;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Audio")
	TSoftObjectPtr<USoundBase> BoltCycleSound;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Audio")
	TSoftObjectPtr<USoundBase> ReloadSound;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Audio")
	TSoftObjectPtr<USoundBase> DryFireSound;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Audio")
	TSoftObjectPtr<USoundBase> AmmoCheckSound;

	/** Populates this asset from pure-C++20 p54::WeaponSpec (loaded from JSON). */
	void PopulateFromCoreSpec(const p54::WeaponSpec& CoreSpec);

	/** Converts back to pure-C++20 simulation struct consumed by Core/ kernels. */
	p54::WeaponSpec ToCoreWeaponSpec() const;

	/** Loads a single weapon by WeaponId directly from weapons-full-campaign-1946-1954.json or weapons-1954-hill-a1.json. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|JSON")
	bool LoadWeaponFromJsonFile(const FString& RelativeOrAbsJsonPath, FName TargetWeaponId, FString& OutError);

	/** Bulk-loads all weapons from the specified JSON contract file into transient UP54WeaponDataAsset instances. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|JSON")
	static bool LoadAllWeaponsFromJsonFile(
		UObject* Outer,
		const FString& RelativeOrAbsJsonPath,
		TMap<FName, UP54WeaponDataAsset*>& OutWeapons,
		FString& OutError);

	/** Resolves relative design/gunplay/data/... paths from repo root or packaged Content/Data/. */
	static FString ResolveDataFilePath(const FString& RelativeOrAbsPath);

	/** Validates damping ratio zeta, Schur-Cohn stability (120 FPS & 20 FPS), deadzones & muzzle velocity bounds. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Validation")
	bool ValidateBallisticInvariants(FString& OutErrorMessage) const;

	/** Returns nominal projectile mass in kg by caliber for physical Chaos Ragdoll impulse transfer. */
	float GetNominalProjectileMassKg() const;

	virtual FPrimaryAssetId GetPrimaryAssetId() const override
	{
		return FPrimaryAssetId(FName(TEXT("P54WeaponData")), WeaponId);
	}
};

/**
 * Data-Driven Penetration Matrix PrimaryDataAsset matching design/gunplay/data/penetration-matrix.json.
 * Maps UE5 Physical Surfaces (SurfaceType1..SurfaceType8) to 8 ballistic surfaces + pooled decals/VFX.
 */
UCLASS(BlueprintType)
class PROJECT54_API UP54PenetrationMatrixDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UP54PenetrationMatrixDataAsset();

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	FString SourceJsonRelativePath = TEXT("design/gunplay/data/penetration-matrix.json");

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ballistics")
	TMap<TEnumAsByte<EPhysicalSurface>, EP54SurfaceType> PhysicalSurfaceMap;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Decals")
	TMap<EP54SurfaceType, TSoftObjectPtr<UMaterialInterface>> ImpactDecalMaterials;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|Decals")
	TMap<EP54SurfaceType, TSoftObjectPtr<UMaterialInterface>> ExitDecalMaterials;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|VFX")
	TMap<EP54SurfaceType, TSoftObjectPtr<UNiagaraSystem>> ImpactNiagaraVFX;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Assets|VFX")
	TMap<EP54SurfaceType, TSoftObjectPtr<UNiagaraSystem>> ExitNiagaraVFX;

	UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
	bool ReloadFromJsonFile(const FString& RelativeOrAbsJsonPath, FString& OutError);

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	EP54SurfaceType ResolveSurfaceType(EPhysicalSurface PhysSurface) const;

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	EP54SurfaceType ResolveSurfaceTypeFromPropTag(FName PropMaterialTag) const;

	UMaterialInterface* ResolveImpactDecalMaterial(EP54SurfaceType Surface, bool bIsExit) const;
	UNiagaraSystem* ResolveImpactVFX(EP54SurfaceType Surface, bool bIsExit) const;

	bool IsMatrixLoaded() const { return bMatrixLoaded; }
	const p54::PenetrationMatrix& GetCoreMatrix() const { return CachedCoreMatrix; }

private:
	p54::PenetrationMatrix CachedCoreMatrix;
	bool bMatrixLoaded = false;
};
