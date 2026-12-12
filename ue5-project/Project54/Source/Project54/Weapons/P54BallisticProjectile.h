// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"

#include "Core/BallisticsSolver.h"
#include "Core/P54CombatEventBus.h"
#include "Core/TrueFirstPersonIK.h"
#include "Weapons/P54WeaponDataAsset.h"

#include "P54BallisticProjectile.generated.h"

class APawn;
class UNiagaraComponent;
class USceneComponent;

/**
 * Pooled UE5.5 Physical Ballistic Projectile wrapping pure-C++20 p54::BallisticsSolver.
 * - Strictly launches along 3D MuzzleSocket forward vector (NEVER hitscan from camera center!).
 * - Substepped aerodynamic drag + -980 cm/s^2 gravity + swept Prev -> Next line trace.
 * - Backward exit-trace measures physical wall thickness against penetration-matrix.json.
 * - Supports 1946-1954 small arms AND 37x252mmSR M1939 armor-piercing/HE-T autocannon shells.
 * - Integrates with UP54DestructionAndVFXManager (Chaos ApplyExternalStrain, single MaxActiveDecals=96 ring,
 *   pooled Niagara VFX, 4.5 m mud-splash) & Chaos Ragdoll momentum handoff.
 */
UCLASS()
class PROJECT54_API AP54BallisticProjectile : public AActor
{
	GENERATED_BODY()

public:
	AP54BallisticProjectile();

	virtual void Tick(float DeltaTime) override;

	/** Activates this pooled projectile strictly from the 3D weapon MuzzleSocket transform. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
	void ActivateFromMuzzle(
		const FVector& MuzzleWorldPos,
		const FVector& MuzzleWorldForward,
		const UP54WeaponDataAsset* WeaponData,
		const UP54PenetrationMatrixDataAsset* PenetrationData,
		APawn* InInstigatorPawn,
		bool bIsTracerRound = false,
		int32 DeterministicSeed = 0);

	/** Returns projectile cleanly to weapon pool with zero GC churn. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
	void DeactivateToPool();

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	bool IsPoolActive() const { return CoreState.active; }

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	float GetCurrentSpeedMPS() const { return CoreState.GetSpeedMPS(); }

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	float GetRetainedEnergyRatio() const { return CoreState.retainedEnergyRatio; }

	UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
	bool IsTracerActive() const { return bTracerRoundActive; }

	// Per-actor delegate hooks (also mirrored to UP54CombatEventBus)
	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletWhizNearSignature OnBulletWhizNear;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletPenetratedSignature OnBulletPenetrated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ExplosiveDetonatedSignature OnExplosiveDetonated;

protected:
	static p54::Vec3 ToCoreVec(const FVector& V)
	{
		return {static_cast<float>(V.X), static_cast<float>(V.Y), static_cast<float>(V.Z)};
	}

	static FVector FromCoreVec(const p54::Vec3& V)
	{
		return FVector(V.x, V.y, V.z);
	}

	static p54::HitZone ResolveBoneToHitZone(FName BoneName, p54::RagdollHitBone& OutRagdollBone);

	void CheckListenerPassbyWhiz();
	void HandleCharacterHit(const FHitResult& HitResult);
	void HandleEnvironmentHit(const FHitResult& EntryHit);
	void TriggerHEBurstDetonation(const FVector& DetonationPosCm, bool bIsIndoor);
	void SpawnSurfaceImpactFeedback(
		EP54SurfaceType Surface,
		const FVector& LocationCm,
		const FVector& Normal,
		const FVector& ShotDirection,
		USceneComponent* HitComp,
		FName BoneName,
		int32 HitItemIndex,
		FName PropMaterialTag,
		bool bIsExit,
		bool bIsRifleCaliber);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> ProjectileRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UNiagaraComponent> TracerNiagaraComponent;

	UPROPERTY(EditDefaultsOnly, Category = "Ballistics")
	TEnumAsByte<ECollisionChannel> ProjectileTraceChannel = ECC_GameTraceChannel1;

	UPROPERTY(EditDefaultsOnly, Category = "Ballistics|Decals")
	FVector EntryDecalSizeCm = FVector(6.0, 6.0, 6.0);

	UPROPERTY(EditDefaultsOnly, Category = "Ballistics|Decals")
	FVector ExitDecalSizeCm = FVector(9.0, 9.0, 9.0);

	UPROPERTY(Transient)
	TObjectPtr<const UP54WeaponDataAsset> SourceWeaponData = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<const UP54PenetrationMatrixDataAsset> PenetrationMatrixData = nullptr;

	UPROPERTY(Transient)
	TWeakObjectPtr<APawn> InstigatorPawn;

	p54::ProjectileState CoreState;
	p54::WeaponSpec CachedWeaponSpec;

	bool bTracerRoundActive = false;
	bool bLocalPlayerWhizTriggered = false;
};
