// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"

#include "Core/P54CombatEventBus.h"
#include "Core/WeaponStateMachine.h"
#include "Weapons/P54WeaponDataAsset.h"

#include "P54WeaponActor.generated.h"

class AP54BallisticProjectile;
class APawn;
class UPointLightComponent;
class USkeletalMeshComponent;

/**
 * Runtime mechanical carriage & barrel thermal state for emplaced WPN_AA37mm_M1939 (61-K).
 * Zero HUD lead pips: manual traverse/elevation handwheels carry 0.38s mechanical inertia,
 * sustained fire builds barrel heat past 45 rounds, and soaked-rag cooling emits lens steam.
 */
USTRUCT(BlueprintType)
struct PROJECT54_API FP54EmplacedAutocannonState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float CurrentTraverseYawDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float CurrentElevationPitchDeg = 12.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float SmoothedTraverseRateDegPerSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float SmoothedElevationRateDegPerSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float BarrelHeat = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	float BarrelHeatNormalized01 = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	bool bBarrelOverheated = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AA37mm")
	bool bWetRagCoolingActive = false;
};

/**
 * Physical 3D Weapon Actor for Project: 54 (UE5.5 True First-Person).
 * - Exposes authoritative 3D sockets: MuzzleSocket, ShellEjectSocket, GripSocket_L, GripSocket_R, RearSightSocket.
 * - Pre-allocates pooled AP54BallisticProjectile instances (zero runtime SpawnActor stutter).
 * - Drives Niagara cordite muzzle smoke, physical brass casings, bolt-cycle ejection & transient muzzle light.
 * - Implements full campaign heavy ordnance:
 *     * WPN_BomBaCang (1946 3-prong contact shaped-charge anti-armor lunge mine, 15 cm RHA)
 *     * WPN_BangaloreTorpedo (1950-1954 150 cm linear demolition breach charge, 6.0s pull-cord fuse)
 *     * WPN_AA37mm_M1939 (1954 37mm 61-K emplaced autocannon carriage inertia, 1:1 tracers, barrel heat/wet-rag cooling)
 *     * WPN_OF37_ThuPhao (cooked thrown concussion/satchel explosive)
 */
UCLASS()
class PROJECT54_API AP54WeaponActor : public AActor
{
	GENERATED_BODY()

public:
	AP54WeaponActor();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** Initializes mesh, data-driven specs, and pre-warmed projectile pool (zero hardcoded stats). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons")
	void InitializeWeapon(
		UP54WeaponDataAsset* InWeaponData,
		UP54PenetrationMatrixDataAsset* InPenetrationMatrix);

	// -------------------------------------------------------------------------
	// 3D Socket Transforms (Authoritative Muzzle Ballistics & True-FP Arm IK)
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|Sockets")
	FTransform GetMuzzleTransform() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|Sockets")
	FTransform GetShellEjectTransform() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|Sockets")
	FTransform GetRearSightTransform() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|Sockets")
	FTransform GetLeftHandGripTransform() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|Sockets")
	FTransform GetRightHandGripTransform() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons")
	USkeletalMeshComponent* GetWeaponMesh() const { return WeaponMesh; }

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons")
	UP54WeaponDataAsset* GetWeaponData() const { return WeaponData; }

	// -------------------------------------------------------------------------
	// Firearm Firing, Bolt-Cycle, Shell Eject & Diegetic Mechanics Hooks
	// -------------------------------------------------------------------------

	/** Fires a physical pooled projectile strictly along 3D MuzzleSocket forward vector. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	bool FireLiveRound(APawn* InstigatorPawn, bool bIsIndoor, int32 DeterministicSeed = 0);

	/** Invoked when bolt-action rifle enters BoltCycling (Mosin M44 / MAS-36). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerBoltCycleStart();

	/** Ejects spent brass casing from ShellEjectSocket during bolt draw-back or automatic cycling. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerShellEject(bool bFromBoltCycle);

	/** Invoked when bolt-action cycle finishes chambering the next round. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerBoltCycleComplete();

	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerDryFire();

	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerReloadStart(bool bIsEmptyReload);

	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Combat")
	void TriggerOpenBoltCockLoud(APawn* InstigatorPawn);

	void TriggerDiegeticAmmoCheck(const p54::DiegeticAmmoReadout& Readout);

	// -------------------------------------------------------------------------
	// Full-Campaign Heavy Ordnance & Emplaced Autocannon Support
	// -------------------------------------------------------------------------

	/** WPN_BomBaCang: 150 cm 3-prong contact shaped-charge thrust against armor (15 cm RHA) or masonry walls. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Ordnance")
	bool ExecuteBomBaCangThrust(
		APawn* InstigatorPawn,
		const FVector& ThrustOriginCm,
		const FVector& ThrustDirection,
		bool bOperatorBracedOrReleased,
		bool bIsIndoor);

	/** WPN_BangaloreTorpedo: Slides 150 cm demolition tube into wire/barricade and pulls 6.0s igniter fuse. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Ordnance")
	bool DeployBangaloreTorpedo(
		APawn* InstigatorPawn,
		const FVector& PlacementPosCm,
		const FVector& PlacementForward,
		bool bIsIndoor);

	/** WPN_OF37_ThuPhao: Launches cooked hand grenade / satchel charge with deterministic fuse countdown. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|Ordnance")
	bool LaunchThrownExplosive(
		APawn* InstigatorPawn,
		const FVector& ThrowOriginCm,
		const FVector& ThrowDirection,
		float CookedSec,
		bool bUnderhand,
		bool bIsIndoor);

	/** WPN_AA37mm_M1939: Steps manual traverse/elevation handwheels (0.38s inertia) & barrel thermal dissipation. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons|AA37mm")
	void StepEmplacedAutocannon(
		float TraverseAxisInput,
		float ElevationAxisInput,
		bool bApplyWetRagCooling,
		float DeltaTime);

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|AA37mm")
	const FP54EmplacedAutocannonState& GetAutocannonState() const { return AutocannonState; }

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons|AA37mm")
	bool IsAutocannonOverheated() const { return AutocannonState.bBarrelOverheated; }

	// Weapon-local delegates (mirrored to UP54CombatEventBus)
	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54WeaponFiredSignature OnWeaponFired;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ShellEjectedSignature OnShellEjected;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ExplosiveDetonatedSignature OnExplosiveDetonated;

protected:
	struct FPendingDetonation
	{
		FVector OriginCm = FVector::ZeroVector;
		FVector VelocityCmPerSec = FVector::ZeroVector;
		FVector AxisForward = FVector::ForwardVector;
		float RemainingFuseSec = 4.0f;
		bool bSimulateBallisticArc = false;
		bool bIsLinearBangalore = false;
		bool bIsIndoor = false;
		TWeakObjectPtr<APawn> Instigator;
		int32 EventId = 0;
	};

	void EnsureProjectilePoolAllocated();
	AP54BallisticProjectile* AcquirePooledProjectile();
	void ExecuteExplosiveDetonation(
		const FVector& EpicenterCm,
		const FVector& LinearAxis,
		bool bIsLinearBangalore,
		bool bIsShapedCharge,
		bool bOperatorBracedOrReleased,
		bool bIsIndoor,
		APawn* InstigatorPawn,
		AActor* DirectContactActor = nullptr);
	void NotifyNearbyBreachableWalls(const FVector& EpicenterCm, float BreachRadiusCm);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USkeletalMeshComponent> WeaponMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> MuzzleFlashLight;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons")
	TSubclassOf<AP54BallisticProjectile> ProjectileClass;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons", meta = (ClampMin = "8", ClampMax = "64"))
	int32 ProjectilePoolSize = 24;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons|Sockets")
	FName LeftGripSocketName = FName(TEXT("GripSocket_L"));

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons|Sockets")
	FName RightGripSocketName = FName(TEXT("GripSocket_R"));

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons|Sockets")
	FName RearSightSocketName = FName(TEXT("RearSightSocket"));

	UPROPERTY(Transient)
	TObjectPtr<UP54WeaponDataAsset> WeaponData = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UP54PenetrationMatrixDataAsset> PenetrationMatrixData = nullptr;

	UPROPERTY(Transient)
	TArray<TObjectPtr<AP54BallisticProjectile>> ProjectilePool;

	UPROPERTY(Transient)
	FP54EmplacedAutocannonState AutocannonState;

	TArray<FPendingDetonation> ActivePendingDetonations;
	float MuzzleFlashRemainingSec = 0.0f;
	float PendingBoltEjectTimerSec = -1.0f;
	int32 ShotsFiredCounter = 0;
	int32 NextOrdnanceEventId = 1;
};
