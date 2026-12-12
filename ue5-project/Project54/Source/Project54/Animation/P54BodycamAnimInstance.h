// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"

#include "Core/TrueFirstPersonIK.h"

#include "P54BodycamAnimInstance.generated.h"

class USkeletalMeshComponent;
class USpringArmComponent;

UENUM(BlueprintType)
enum class EP54AnimStance : uint8
{
	Standing = 0 UMETA(DisplayName = "Standing (142 cm Harness)"),
	Crouch   = 1 UMETA(DisplayName = "Crouch (105 cm Harness)"),
	Prone    = 2 UMETA(DisplayName = "Prone 360 Crawl (38 cm Harness)")
};

/**
 * Game-thread posture snapshot fed from ABodycamCharacter (or Blueprint) into
 * UP54BodycamAnimInstance before worker-thread IK evaluation.
 */
USTRUCT(BlueprintType)
struct PROJECT54_API FP54BodycamAnimInput
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Aim")
	FVector2D FreeAimOffsetDeg = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Aim")
	float ControlPitchDeg = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Posture", meta = (ClampMin = "-1.0", ClampMax = "1.0"))
	float LeanAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Handling", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float ADSAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Handling", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float MagCheckAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Handling", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float WallCompressionAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Handling", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float HighReadyAlpha = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Vitals", meta = (ClampMin = "55.0", ClampMax = "185.0"))
	float HeartRateBPM = 76.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Vitals", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Stamina01 = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Comfort", meta = (ClampMin = "0.15", ClampMax = "1.0"))
	float CameraStabilityScale = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Posture")
	EP54AnimStance Stance = EP54AnimStance::Standing;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Handling")
	bool bIsHoldingBreath = false;
};

/**
 * True First-Person Full-Body AnimInstance bridging pure-C++20 TrueFirstPersonIK
 * to UE5.5 Control Rig (FBIK + AimConstraint) with thread-safe worker evaluation.
 *
 * Enforces full-body spine_03 harness camera (no floating arms), GripSocket_L /
 * GripSocket_R analytical 2-bone arm IK, 20%/35%/45% 3-bone spine twist,
 * Q/E +-20 deg leaning, 38 cm 360-degree prone crawl, -12 cm landing dip,
 * and Motion-Sickness CameraStabilityScale [0.15..1.0] attenuation.
 */
UCLASS(Blueprintable, BlueprintType)
class PROJECT54_API UP54BodycamAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UP54BodycamAnimInstance();

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual void NativeThreadSafeUpdateAnimation(float DeltaSeconds) override;

	/** Pushes authoritative gameplay posture/weapon alphas from the owning character. */
	UFUNCTION(BlueprintCallable, Category = "Project54|TrueFP")
	void SetBodycamPostureInput(const FP54BodycamAnimInput& InInput);

	/** Queues a damped knee-absorption landing dip (up to -12 cm) for the next worker update. */
	UFUNCTION(BlueprintCallable, Category = "Project54|TrueFP")
	void NotifyLandingImpact(float DownwardImpactSpeedCmPerSec);

	/** Updates Motion-Sickness comfort scale strictly clamped to [0.15, 1.0]. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Comfort")
	void SetCameraStabilityScale(float NewStabilityScale);

	/** Binds active 3D weapon mesh sockets (GripSocket_L, GripSocket_R, RearSightSocket). */
	UFUNCTION(BlueprintCallable, Category = "Project54|TrueFP")
	void BindWeaponMeshForIK(
		USkeletalMeshComponent* InWeaponMesh,
		FName InLeftGripSocket = FName(TEXT("GripSocket_L")),
		FName InRightGripSocket = FName(TEXT("GripSocket_R")),
		FName InRearSightSocket = FName(TEXT("RearSightSocket")));

	/** Configures spine_03 chest-harness SpringArm lag parameters scaled by CameraStabilityScale.
	 *  Defaults bUseControlRotation=false because AP54BodycamCharacter applies ControlPitch directly. */
	UFUNCTION(BlueprintCallable, Category = "Project54|TrueFP")
	void ConfigureTrueFPSpringArm(USpringArmComponent* HarnessSpringArm, bool bUseControlRotation = false) const;

	/** Enforces full-body rendering (OwnerNoSee=false) while hiding head bone / casting shadow-only head. */
	UFUNCTION(BlueprintCallable, Category = "Project54|TrueFP")
	void ApplyTrueFPOwnerHeadVisibility(
		USkeletalMeshComponent* FullBodyMesh,
		USkeletalMeshComponent* ShadowOnlyHeadMesh = nullptr) const;

	// -------------------------------------------------------------------------
	// Control Rig (FBIK + AimConstraint) Exposed Read-Only Outputs
	// -------------------------------------------------------------------------

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	FTransform LeftHandIKTargetCS = FTransform::Identity;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	FTransform RightHandIKTargetCS = FTransform::Identity;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	FVector LeftElbowPoleCS = FVector(14.0, -38.0, 118.0);

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	FVector RightElbowPoleCS = FVector(10.0, 36.0, 118.0);

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	FVector RearSightTargetCS = FVector(28.0, 0.0, 162.0);

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	float LeftHandIKAlpha = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	float RightHandIKAlpha = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	float LeftElbowInteriorAngleDeg = 90.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|IK")
	float RightElbowInteriorAngleDeg = 90.0f;

	// 3-Bone Spine Twist Distribution (spine_01=20%, spine_02=35%, spine_03=45%)
	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Spine")
	FRotator Spine01TwistRot = FRotator::ZeroRotator;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Spine")
	FRotator Spine02TwistRot = FRotator::ZeroRotator;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Spine")
	FRotator Spine03TwistRot = FRotator::ZeroRotator;

	// Chest Harness Camera Socket (spine_03) & Comfort-Scaled Procedural Offsets
	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Harness")
	FVector ChestHarnessOffsetCm = FVector(0.0, 0.0, 142.0);

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Harness")
	FRotator ChestHarnessAdditiveRot = FRotator::ZeroRotator;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Harness")
	float LandingDipOffsetCm = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Posture")
	float LeanAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Posture")
	float LeanRollDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Posture")
	float LeanLateralOffsetCm = 0.0f;

	// Prone 360-Degree Crawl Blend Parameters (38 cm AGL)
	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Prone")
	float ProneAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Prone")
	float ProneCrawlSpeedAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Prone")
	float ProneCrawlHeadingDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Prone")
	float ProneBodyPitchDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Prone")
	float ProneBodyRollDeg = 0.0f;

	// Handling & Diegetic Pose Alphas
	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Handling")
	float ADSAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Handling")
	float MagCheckPoseAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Handling")
	float WallCompressionAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Handling")
	float HighReadyAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Locomotion")
	float GroundSpeedCmPerSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|ControlRig|Locomotion")
	bool bIsGrounded = true;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Comfort")
	float CameraStabilityScale = 1.0f;

	// Configurable Skeleton Bone / Socket Names
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HarnessSocketName = FName(TEXT("BodycamHarnessSocket"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HarnessParentBoneName = FName(TEXT("spine_03"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HeadBoneName = FName(TEXT("head"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName LeftShoulderBoneName = FName(TEXT("upperarm_l"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName RightShoulderBoneName = FName(TEXT("upperarm_r"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName LeftGripSocketName = FName(TEXT("GripSocket_L"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName RightGripSocketName = FName(TEXT("GripSocket_R"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName RearSightSocketName = FName(TEXT("RearSightSocket"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton", meta = (ClampMin = "15.0", ClampMax = "45.0"))
	float UpperArmLengthCm = p54::kDefaultUpperArmLengthCm;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton", meta = (ClampMin = "15.0", ClampMax = "45.0"))
	float LowerArmLengthCm = p54::kDefaultLowerArmLengthCm;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FVector MagCheckLeftHandOffsetCS = FVector(28.0, -12.0, 124.0);

protected:
	/** Thread-safe POD snapshot transferred from NativeUpdateAnimation -> NativeThreadSafeUpdateAnimation. */
	struct FThreadSafeWorkSnapshot
	{
		p54::TrueFPLocomotionInput LocoInput{};
		p54::DualArmWeaponIKInput ArmInput{};
		FQuat LeftGripRotCS = FQuat::Identity;
		FQuat RightGripRotCS = FQuat::Identity;
		FVector RearSightCS = FVector(28.0, 0.0, 162.0);
		float WallCompression = 0.0f;
		float HighReady = 0.0f;
		float QueuedLandingImpactSpeed = 0.0f;
		bool bHasWeaponSockets = false;
	};

	static p54::Stance ToCoreStance(EP54AnimStance InStance);
	static p54::Vec3 ToCoreVec(const FVector& V);
	static FVector FromCoreVec(const p54::Vec3& V);
	static FRotator FromCoreRot(const p54::RotatorDeg& R);

	UPROPERTY(Transient)
	TWeakObjectPtr<USkeletalMeshComponent> BoundWeaponMesh;

	UPROPERTY(Transient)
	FP54BodycamAnimInput ExternalPostureInput;

	UPROPERTY(Transient)
	bool bHasExternalPostureInput = false;

	UPROPERTY(Transient)
	bool bWasGroundedLastFrame = true;

	UPROPERTY(Transient)
	float PrevVerticalSpeedCmPerSec = 0.0f;

	UPROPERTY(Transient)
	float PendingLandingImpactSpeedCmPerSec = 0.0f;

	FThreadSafeWorkSnapshot WorkSnapshot;
	p54::TrueFirstPersonIKSolver CoreIKSolver;
};
