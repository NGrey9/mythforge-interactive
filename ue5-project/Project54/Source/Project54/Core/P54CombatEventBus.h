// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"

#include "Audio/P54AudioSubsystem.h"
#include "Core/GameplayTypes.h"

#include "P54CombatEventBus.generated.h"

class AActor;
class UDecalComponent;
class UMaterialInterface;
class USceneComponent;

// Matches design/gunplay/data/penetration-matrix.json (v1.1.0, 8 physical surfaces)
UENUM(BlueprintType)
enum class EP54SurfaceType : uint8
{
	Wood                      = 0 UMETA(DisplayName = "Wood"),
	ColonialBrick             = 1 UMETA(DisplayName = "Colonial Brick"),
	WetMudSandbag             = 2 UMETA(DisplayName = "Wet Mud / Sandbag"),
	BunkerConcrete            = 3 UMETA(DisplayName = "Bunker Concrete"),
	CorrugatedIron            = 4 UMETA(DisplayName = "Corrugated Iron"),
	ColonialPlasterBrick_1946 = 5 UMETA(DisplayName = "Colonial Plaster Brick (1946)"),
	BarricadeTimberFurniture  = 6 UMETA(DisplayName = "Barricade Timber / Furniture"),
	LightTankArmor_M24        = 7 UMETA(DisplayName = "Light Tank Armor (RHA)"),
	None                      = 255 UMETA(DisplayName = "None")
};

inline p54::SurfaceType ToCoreSurfaceType(EP54SurfaceType Surface)
{
	return static_cast<p54::SurfaceType>(static_cast<uint8>(Surface));
}

inline EP54SurfaceType FromCoreSurfaceType(p54::SurfaceType Surface)
{
	return static_cast<EP54SurfaceType>(static_cast<uint8>(Surface));
}

inline EP54AcousticSurfaceType ToAcousticSurfaceType(EP54SurfaceType Surface)
{
	return static_cast<EP54AcousticSurfaceType>(static_cast<uint8>(Surface));
}

// -----------------------------------------------------------------------------
// Mandatory Gameplay -> Tactical AI & Spatial Audio Delegates
// -----------------------------------------------------------------------------

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
	FOnP54WeaponFiredSignature,
	FName, WeaponId,
	FVector, MuzzleLocationCm,
	FVector, MuzzleDirection,
	float, LoudnessDb,
	bool, bIsIndoor);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
	FOnP54BulletWhizNearSignature,
	FVector, ListenerLocationCm,
	float, VelocityMPS,
	float, DistanceCm,
	float, SuppressionImpulse);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
	FOnP54BulletPenetratedSignature,
	EP54SurfaceType, SurfaceType,
	FVector, EntryLocationCm,
	FVector, ExitLocationCm,
	float, WallThicknessCm,
	float, RetainedEnergyRatio);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
	FOnP54ExplosiveDetonatedSignature,
	FVector, OriginCm,
	float, LethalRadiusCm,
	float, TinnitusRadiusCm,
	float, YieldKgTNT);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
	FOnP54ShellEjectedSignature,
	FName, WeaponId,
	FVector, EjectLocationCm,
	FVector, EjectVelocityCmPerSec,
	bool, bFromBoltCycle);

/**
 * World-level Gameplay Event Bus & Pooled Decal Manager (MaxActiveDecals = 96).
 * Broadcasts OnWeaponFired, OnBulletWhizNear, OnBulletPenetrated, and OnExplosiveDetonated
 * to Tactical AI (UP54SquadCoordinatorSubsystem + UAISense_Hearing) and Spatial Audio
 * (UP54AudioSubsystem) while recycling impact decals cleanly within the 60 FPS draw-call budget.
 */
UCLASS()
class PROJECT54_API UP54CombatEventBus : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 kMaxActivePooledDecals = 96;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "Project54|CombatBus")
	void BroadcastWeaponFired(
		FName WeaponId,
		const FVector& MuzzleLocationCm,
		const FVector& MuzzleDirection,
		float LoudnessDb,
		float AIHearingRadiusM,
		bool bIsIndoor,
		bool bIsPlayerWeapon,
		AActor* InstigatorActor);

	UFUNCTION(BlueprintCallable, Category = "Project54|CombatBus")
	void BroadcastBulletWhizNear(
		const FVector& ListenerLocationCm,
		const FVector& ShooterOriginCm,
		float VelocityMPS,
		float DistanceCm,
		float SuppressionImpulse,
		bool bIsRifleCaliber);

	UFUNCTION(BlueprintCallable, Category = "Project54|CombatBus")
	void BroadcastBulletPenetrated(
		EP54SurfaceType SurfaceType,
		const FVector& EntryLocationCm,
		const FVector& ExitLocationCm,
		float WallThicknessCm,
		float RetainedEnergyRatio,
		bool bIsRifleCaliber);

	UFUNCTION(BlueprintCallable, Category = "Project54|CombatBus")
	void BroadcastExplosiveDetonated(
		FName ExplosionId,
		const FVector& OriginCm,
		float LethalRadiusCm,
		float TinnitusRadiusCm,
		float YieldKgTNT,
		float LoudnessDb,
		AActor* InstigatorActor);

	/** Ring-buffered impact/exit decal spawner strictly capped at kMaxActivePooledDecals (96).
	 *  Delegates to UP54DestructionAndVFXManager's single zero-alloc 96-decal ring whenever present
	 *  so total concurrent impact decals never exceed 96 across the world. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Decals")
	UDecalComponent* SpawnPooledImpactDecal(
		UMaterialInterface* DecalMaterial,
		const FVector& DecalSizeCm,
		const FVector& WorldLocationCm,
		const FVector& SurfaceNormal,
		USceneComponent* AttachComponent = nullptr,
		FName AttachBoneName = NAME_None,
		float LifeSpanSec = 45.0f);

	UFUNCTION(BlueprintPure, Category = "Project54|Decals")
	int32 GetActivePooledDecalCount() const;

	/** Evaluates 6-ray enclosure ratio [0..1] (delegates to UP54AudioSubsystem when available). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Acoustics")
	float SampleIsIndoorFactor(const FVector& ListenerWorldPos, float DeltaTimeSec);

	// World-wide multicast event delegates consumed by AI, Audio & VFX systems
	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54WeaponFiredSignature OnWeaponFired;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletWhizNearSignature OnBulletWhizNear;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletPenetratedSignature OnBulletPenetrated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ExplosiveDetonatedSignature OnExplosiveDetonated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ShellEjectedSignature OnShellEjected;

protected:
	UP54AudioSubsystem* ResolveAudioSubsystem() const;

	UPROPERTY(Transient)
	TArray<TWeakObjectPtr<UDecalComponent>> PooledDecalRing;

	int32 NextDecalRingSlot = 0;
	float CachedSmoothedIsIndoor = 0.0f;
};
