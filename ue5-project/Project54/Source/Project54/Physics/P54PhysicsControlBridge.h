// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PhysicsControlData.h"

#include "Core/TrueFirstPersonIK.h"

#include "P54PhysicsControlBridge.generated.h"

class UPhysicsControlComponent;
class USkeletalMeshComponent;

UENUM(BlueprintType)
enum class EP54RagdollHitBone : uint8
{
	Head      = 0 UMETA(DisplayName = "head"),
	Spine03   = 1 UMETA(DisplayName = "spine_03"),
	Pelvis    = 2 UMETA(DisplayName = "pelvis"),
	ThighL    = 3 UMETA(DisplayName = "thigh_l"),
	ThighR    = 4 UMETA(DisplayName = "thigh_r"),
	UpperArmL = 5 UMETA(DisplayName = "upperarm_l"),
	UpperArmR = 6 UMETA(DisplayName = "upperarm_r")
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54RecoilPhysicsEvent
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil")
	float KickBackCm = 6.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil")
	float PitchKickDeg = 4.8f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil")
	float YawKickDeg = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil")
	float RollSnapDeg = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil")
	float WeaponWeightKg = 3.9f;

	// 0 = Standing, 1 = Crouch, 2 = Prone
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil", meta = (ClampMin = "0", ClampMax = "2"))
	uint8 StanceIndex = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float ADSAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Recoil", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Fatigue01 = 0.0f;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54BallisticRagdollHit
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	float ProjectileMassKg = 0.0096f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	float VelocityMPS = 820.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float RetainedEnergyRatio = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	FVector ImpactWorldLocation = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	FVector ImpactDirection = FVector::ForwardVector;

	/** Raw bone name from FHitResult::BoneName (mapped cleanly onto canonical ragdoll bones). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	FName HitBoneName = FName(TEXT("spine_03"));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	EP54RagdollHitBone FallbackBone = EP54RagdollHitBone::Spine03;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Ballistics")
	bool bIsExplosiveBlast = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FOnP54LethalRagdollTriggered,
	FName, ResolvedHitBone,
	FVector, AppliedUE5ImpulseKgCmPerSec,
	float, LinearMomentumNs);

/**
 * Bridges pure-C++20 recoil torque & ballistic momentum kernels directly to
 * UE5.5 UPhysicsControlComponent (spine_03, clavicle_r, upperarm_r) and instant
 * Chaos Ragdoll transitions on lethal impact.
 */
UCLASS(ClassGroup = (Project54), Blueprintable, meta = (BlueprintSpawnableComponent))
class PROJECT54_API UP54PhysicsControlBridge : public UActorComponent
{
	GENERATED_BODY()

public:
	UP54PhysicsControlBridge();

	virtual void BeginPlay() override;
	virtual void TickComponent(
		float DeltaTime,
		ELevelTick TickType,
		FActorComponentTickFunction* ThisTickFunction) override;

	/** Explicitly binds skeletal mesh and PhysicsControlComponent (auto-discovered in BeginPlay if omitted). */
	UFUNCTION(BlueprintCallable, Category = "Project54|PhysicsControl")
	bool InitializePhysicsControls(
		USkeletalMeshComponent* InTargetMesh,
		UPhysicsControlComponent* InPhysicsControlComp = nullptr);

	/** Applies physical weapon recoil torque & angular spring compliance into spine_03, clavicle_r, upperarm_r. */
	UFUNCTION(BlueprintCallable, Category = "Project54|PhysicsControl")
	void ApplyWeaponRecoilImpulse(const FP54RecoilPhysicsEvent& Event);

	/** Immediately transitions from powered skeletal pose into Chaos Ragdoll preserving exact ballistic momentum. */
	UFUNCTION(BlueprintCallable, Category = "Project54|PhysicsControl")
	void TriggerLethalBallisticRagdoll(const FP54BallisticRagdollHit& HitInfo);

	/** Restores character from Chaos Ragdoll back to powered kinematic/PhysicsControl pose (for pooled reuse). */
	UFUNCTION(BlueprintCallable, Category = "Project54|PhysicsControl")
	void ResetFromRagdoll();

	UFUNCTION(BlueprintPure, Category = "Project54|PhysicsControl")
	bool IsRagdollActive() const { return bIsRagdollActive; }

	UFUNCTION(BlueprintPure, Category = "Project54|PhysicsControl")
	float GetCurrentSpineAngularStrength() const { return CurrentSpineAngularStrength; }

	UFUNCTION(BlueprintPure, Category = "Project54|PhysicsControl")
	float GetCurrentClavicleAngularStrength() const { return CurrentClavicleAngularStrength; }

	UFUNCTION(BlueprintPure, Category = "Project54|PhysicsControl")
	float GetSustainedFireHeat01() const { return SustainedFireHeat01; }

	UPROPERTY(BlueprintAssignable, Category = "Project54|PhysicsControl")
	FOnP54LethalRagdollTriggered OnLethalRagdollTriggered;

	// Configurable Skeletal Bone Names
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName PelvisBoneName = FName(TEXT("pelvis"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName Spine03BoneName = FName(TEXT("spine_03"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName ClavicleRBoneName = FName(TEXT("clavicle_r"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName UpperArmRBoneName = FName(TEXT("upperarm_r"));

	// Baseline Braced Angular Spring Parameters (Restored after Recoil Recovery)
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|PhysicsControl", meta = (ClampMin = "8.0", ClampMax = "60.0"))
	float BaselineSpineAngularStrength = 30.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|PhysicsControl", meta = (ClampMin = "10.0", ClampMax = "65.0"))
	float BaselineClavicleAngularStrength = 38.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|PhysicsControl", meta = (ClampMin = "9.0", ClampMax = "55.0"))
	float BaselineUpperArmAngularStrength = 32.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|PhysicsControl", meta = (ClampMin = "0.65", ClampMax = "1.15"))
	float BaselineAngularDampingRatio = 0.86f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|PhysicsControl", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float MaxRecoilPhysicsBlendWeight = 0.65f;

protected:
	static p54::RagdollHitBone ResolveCoreHitBone(FName RawBoneName, EP54RagdollHitBone Fallback);
	static FPhysicsControlData BuildAngularControlData(
		float AngularStrength,
		float AngularDampingRatio,
		float ExtraDamping);

	void PushControlSpringState(
		float SpineStrength,
		float SpineDamping,
		float ClavicleStrength,
		float ClavicleDamping,
		float UpperArmStrength,
		float UpperArmDamping,
		float ExtraDamping,
		float BlendWeight);

	static const FName UpperBodyRecoilSetName;
	static const FName ControlSpine03Name;
	static const FName ControlClavicleRName;
	static const FName ControlUpperArmRName;
	static const FName ModifierSpine03Name;
	static const FName ModifierClavicleRName;
	static const FName ModifierUpperArmRName;

	UPROPERTY(Transient)
	TWeakObjectPtr<USkeletalMeshComponent> TargetMesh;

	UPROPERTY(Transient)
	TObjectPtr<UPhysicsControlComponent> PhysicsControlComp = nullptr;

	UPROPERTY(Transient)
	bool bControlsInitialized = false;

	UPROPERTY(Transient)
	bool bIsRagdollActive = false;

	UPROPERTY(Transient)
	float CurrentSpineAngularStrength = 30.0f;

	UPROPERTY(Transient)
	float CurrentClavicleAngularStrength = 38.0f;

	UPROPERTY(Transient)
	float CurrentUpperArmAngularStrength = 32.0f;

	UPROPERTY(Transient)
	float CurrentAngularDampingRatio = 0.86f;

	UPROPERTY(Transient)
	float CurrentExtraDamping = 1.5f;

	UPROPERTY(Transient)
	float ActiveRecoilBlendWeight = 0.0f;

	UPROPERTY(Transient)
	float RecoilRecoveryRemainingSec = 0.0f;

	UPROPERTY(Transient)
	float RecoilRecoveryTotalSec = 0.25f;

	UPROPERTY(Transient)
	float SustainedFireHeat01 = 0.0f;

	UPROPERTY(Transient)
	FTransform SavedMeshRelativeTransform = FTransform::Identity;

	UPROPERTY(Transient)
	FName SavedMeshCollisionProfile = FName(TEXT("CharacterMesh"));
};
