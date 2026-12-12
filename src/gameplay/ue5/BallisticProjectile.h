#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"

#include "../core/BallisticsSolver.h"
#include "Project54AudioRouter.h"
#include "WeaponDataAsset.h"

#include "BallisticProjectile.generated.h"

// -----------------------------------------------------------------------------
// Thin UE5 Pooled Physical Projectile Actor wrapping pure-C++ p54::BallisticsSolver
// - 100% physical trajectory from 3D MuzzleSocket (NEVER hitscan from camera center!)
// - Swept Prev -> Next LineTrace per tick (zero tunneling at 20..120+ FPS)
// - Backward Exit-Trace measures actual wall thickness against penetration-matrix.json
// - Triggers OnBulletWhizNear (<= 250 cm), OnBulletPenetrated, and FMOD/Steam Audio
// -----------------------------------------------------------------------------

UCLASS()
class PROJECT54_API ABallisticProjectile : public AActor {
    GENERATED_BODY()

public:
    ABallisticProjectile();

    virtual void Tick(float DeltaTime) override;

    // Acquires projectile from pool and launches strictly from 3D MuzzleSocket transform
    UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
    void ActivateFromMuzzle(
        const FVector& MuzzleWorldPos,
        const FVector& MuzzleWorldForward,
        const UWeaponDataAsset* WeaponData,
        const UPenetrationMatrixDataAsset* PenetrationData,
        APawn* InInstigatorPawn,
        int32 DeterministicSeed = 0);

    // Returns projectile cleanly to object pool without GC churn
    UFUNCTION(BlueprintCallable, Category = "Project54|Ballistics")
    void DeactivateToPool();

    UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
    bool IsPoolActive() const { return CoreState.active; }

    UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
    float GetCurrentSpeedMPS() const { return CoreState.GetSpeedMPS(); }

    UFUNCTION(BlueprintPure, Category = "Project54|Ballistics")
    float GetRetainedEnergyRatio() const { return CoreState.retainedEnergyRatio; }

    // Per-actor delegate hooks (also forwarded to UProject54AudioSubsystem global bus)
    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletWhizNearSignature OnBulletWhizNear;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletPenetratedSignature OnBulletPenetrated;

protected:
    static p54::Vec3 ToCoreVec(const FVector& V) {
        return {static_cast<float>(V.X), static_cast<float>(V.Y), static_cast<float>(V.Z)};
    }

    static FVector FromCoreVec(const p54::Vec3& V) {
        return FVector(V.x, V.y, V.z);
    }

    void CheckListenerPassbyWhiz();
    void HandleCharacterHit(const FHitResult& HitResult);
    void HandleEnvironmentHit(const FHitResult& EntryHit);

    UPROPERTY(EditDefaultsOnly, Category = "Ballistics")
    TEnumAsByte<ECollisionChannel> ProjectileTraceChannel = ECC_GameTraceChannel1;

    UPROPERTY(Transient)
    TObjectPtr<const UWeaponDataAsset> SourceWeaponData = nullptr;

    UPROPERTY(Transient)
    TObjectPtr<const UPenetrationMatrixDataAsset> PenetrationMatrixData = nullptr;

    UPROPERTY(Transient)
    TWeakObjectPtr<APawn> InstigatorPawn;

    // Pure C++20 ballistic kernel state (unit-tested in GitHub Codespaces $0)
    p54::ProjectileState CoreState;
    p54::WeaponSpec CachedWeaponSpec;

    // Prevents duplicate whiz crack on the same local player listener
    bool bLocalPlayerWhizTriggered = false;
};
