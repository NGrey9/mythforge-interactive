// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Animation/P54BodycamAnimInstance.h"

#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/SpringArmComponent.h"
#include "Project54.h"

UP54BodycamAnimInstance::UP54BodycamAnimInstance()
{
	WorkSnapshot = FThreadSafeWorkSnapshot{};
}

p54::Stance UP54BodycamAnimInstance::ToCoreStance(EP54AnimStance InStance)
{
	switch (InStance)
	{
	case EP54AnimStance::Standing:
		return p54::Stance::Standing;
	case EP54AnimStance::Crouch:
		return p54::Stance::Crouch;
	case EP54AnimStance::Prone:
		return p54::Stance::Prone;
	default:
		return p54::Stance::Standing;
	}
}

p54::Vec3 UP54BodycamAnimInstance::ToCoreVec(const FVector& V)
{
	return p54::Vec3{
		static_cast<float>(V.X),
		static_cast<float>(V.Y),
		static_cast<float>(V.Z)
	};
}

FVector UP54BodycamAnimInstance::FromCoreVec(const p54::Vec3& V)
{
	return FVector(static_cast<double>(V.x), static_cast<double>(V.y), static_cast<double>(V.z));
}

FRotator UP54BodycamAnimInstance::FromCoreRot(const p54::RotatorDeg& R)
{
	return FRotator(static_cast<double>(R.pitch), static_cast<double>(R.yaw), static_cast<double>(R.roll));
}

void UP54BodycamAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	CoreIKSolver.Reset();
	bWasGroundedLastFrame = true;
	PrevVerticalSpeedCmPerSec = 0.0f;
	PendingLandingImpactSpeedCmPerSec = 0.0f;
	CameraStabilityScale = p54::ClampCameraStabilityScale(ExternalPostureInput.CameraStabilityScale);

	if (USkeletalMeshComponent* OwningMesh = GetSkelMeshComponent())
	{
		ApplyTrueFPOwnerHeadVisibility(OwningMesh, nullptr);
	}
}

void UP54BodycamAnimInstance::SetBodycamPostureInput(const FP54BodycamAnimInput& InInput)
{
	ExternalPostureInput = InInput;
	ExternalPostureInput.CameraStabilityScale = p54::ClampCameraStabilityScale(InInput.CameraStabilityScale);
	ExternalPostureInput.LeanAlpha = FMath::Clamp(InInput.LeanAlpha, -1.0f, 1.0f);
	ExternalPostureInput.ADSAlpha = FMath::Clamp(InInput.ADSAlpha, 0.0f, 1.0f);
	ExternalPostureInput.MagCheckAlpha = FMath::Clamp(InInput.MagCheckAlpha, 0.0f, 1.0f);
	ExternalPostureInput.WallCompressionAlpha = FMath::Clamp(InInput.WallCompressionAlpha, 0.0f, 1.0f);
	ExternalPostureInput.HighReadyAlpha = FMath::Clamp(InInput.HighReadyAlpha, 0.0f, 1.0f);
	bHasExternalPostureInput = true;
}

void UP54BodycamAnimInstance::NotifyLandingImpact(float DownwardImpactSpeedCmPerSec)
{
	if (FMath::IsFinite(DownwardImpactSpeedCmPerSec) && DownwardImpactSpeedCmPerSec > 0.0f)
	{
		PendingLandingImpactSpeedCmPerSec = FMath::Max(PendingLandingImpactSpeedCmPerSec, DownwardImpactSpeedCmPerSec);
	}
}

void UP54BodycamAnimInstance::SetCameraStabilityScale(float NewStabilityScale)
{
	const float Clamped = p54::ClampCameraStabilityScale(NewStabilityScale);
	ExternalPostureInput.CameraStabilityScale = Clamped;
	CameraStabilityScale = Clamped;
}

void UP54BodycamAnimInstance::BindWeaponMeshForIK(
	USkeletalMeshComponent* InWeaponMesh,
	FName InLeftGripSocket,
	FName InRightGripSocket,
	FName InRearSightSocket)
{
	BoundWeaponMesh = InWeaponMesh;
	if (!InLeftGripSocket.IsNone())
	{
		LeftGripSocketName = InLeftGripSocket;
	}
	if (!InRightGripSocket.IsNone())
	{
		RightGripSocketName = InRightGripSocket;
	}
	if (!InRearSightSocket.IsNone())
	{
		RearSightSocketName = InRearSightSocket;
	}
}

void UP54BodycamAnimInstance::ConfigureTrueFPSpringArm(
	USpringArmComponent* HarnessSpringArm,
	bool bUseControlRotation) const
{
	if (!HarnessSpringArm)
	{
		return;
	}

	const p54::SpringArmLagProfile LagProfile = p54::ComputeSpringArmLagProfile(CameraStabilityScale);

	HarnessSpringArm->TargetArmLength = LagProfile.targetArmLengthCm;
	HarnessSpringArm->bUsePawnControlRotation = bUseControlRotation;
	HarnessSpringArm->bDoCollisionTest = false;
	HarnessSpringArm->bEnableCameraLag = true;
	HarnessSpringArm->CameraLagSpeed = LagProfile.cameraLagSpeed;
	HarnessSpringArm->CameraLagMaxDistance = LagProfile.cameraLagMaxDistanceCm;
	HarnessSpringArm->bEnableCameraRotationLag = true;
	HarnessSpringArm->CameraRotationLagSpeed = LagProfile.cameraRotationLagSpeed;

	if (USkeletalMeshComponent* OwningMesh = GetSkelMeshComponent())
	{
		const FName AttachSocket = OwningMesh->DoesSocketExist(HarnessSocketName)
			? HarnessSocketName
			: HarnessParentBoneName;
		if (HarnessSpringArm->GetAttachParent() != OwningMesh ||
			HarnessSpringArm->GetAttachSocketName() != AttachSocket)
		{
			HarnessSpringArm->AttachToComponent(
				OwningMesh,
				FAttachmentTransformRules::SnapToTargetNotIncludingScale,
				AttachSocket);
		}
	}
}

void UP54BodycamAnimInstance::ApplyTrueFPOwnerHeadVisibility(
	USkeletalMeshComponent* FullBodyMesh,
	USkeletalMeshComponent* ShadowOnlyHeadMesh) const
{
	if (FullBodyMesh)
	{
		// True First-Person law: ALWAYS render full body (zero floating FPS arms)
		FullBodyMesh->SetOwnerNoSee(false);
		FullBodyMesh->SetOnlyOwnerSee(false);
		FullBodyMesh->bCastHiddenShadow = true;

		if (ShadowOnlyHeadMesh == nullptr && FullBodyMesh->GetBoneIndex(HeadBoneName) != INDEX_NONE)
		{
			// Hide owner's head bone visually so bodycam never clips teeth/eyeballs
			FullBodyMesh->HideBoneByName(HeadBoneName, PBO_None);
		}
	}

	if (ShadowOnlyHeadMesh)
	{
		// Separate shadow-only head mesh casts an unbroken silhouette shadow while invisible to owner camera
		ShadowOnlyHeadMesh->SetOwnerNoSee(true);
		ShadowOnlyHeadMesh->bCastHiddenShadow = true;
		ShadowOnlyHeadMesh->SetCastShadow(true);
	}
}

void UP54BodycamAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	FThreadSafeWorkSnapshot Snapshot{};
	Snapshot.QueuedLandingImpactSpeed = PendingLandingImpactSpeedCmPerSec;
	PendingLandingImpactSpeedCmPerSec = 0.0f;

	const APawn* OwningPawn = TryGetPawnOwner();
	const ACharacter* OwningCharacter = Cast<ACharacter>(OwningPawn);
	const UCharacterMovementComponent* MoveComp = OwningCharacter
		? OwningCharacter->GetCharacterMovement()
		: nullptr;
	const USkeletalMeshComponent* BodyMesh = GetSkelMeshComponent();

	p54::TrueFPLocomotionInput& Loco = Snapshot.LocoInput;
	Loco.maxGroundSpeedCmPerSec = 480.0f;
	Loco.cameraStabilityScale = p54::ClampCameraStabilityScale(ExternalPostureInput.CameraStabilityScale);
	Loco.heartRateBPM = ExternalPostureInput.HeartRateBPM;
	Loco.stamina01 = ExternalPostureInput.Stamina01;
	Loco.adsAlpha = ExternalPostureInput.ADSAlpha;
	Loco.magCheckAlpha = ExternalPostureInput.MagCheckAlpha;
	Loco.leanAlpha = ExternalPostureInput.LeanAlpha;
	Loco.isHoldingBreath = ExternalPostureInput.bIsHoldingBreath;
	Loco.stance = ToCoreStance(ExternalPostureInput.Stance);

	Snapshot.WallCompression = ExternalPostureInput.WallCompressionAlpha;
	Snapshot.HighReady = ExternalPostureInput.HighReadyAlpha;

	if (OwningPawn)
	{
		const FVector WorldVelocity = OwningPawn->GetVelocity();
		const FVector PlanarVelocity(WorldVelocity.X, WorldVelocity.Y, 0.0);
		Loco.groundSpeedCmPerSec = static_cast<float>(PlanarVelocity.Size());

		const FTransform ActorXform = OwningPawn->GetActorTransform();
		const FVector LocalVel = ActorXform.InverseTransformVectorNoScale(PlanarVelocity);
		const double LocalLen = FVector2D(LocalVel.X, LocalVel.Y).Size();
		if (LocalLen > 1.0)
		{
			Loco.localMoveDir = p54::Vec2{
				static_cast<float>(LocalVel.X / LocalLen),
				static_cast<float>(LocalVel.Y / LocalLen)
			};
		}

		if (MoveComp)
		{
			Loco.isGrounded = MoveComp->IsMovingOnGround();
			Loco.maxGroundSpeedCmPerSec = FMath::Max(120.0f, MoveComp->MaxWalkSpeed);

			if (!bHasExternalPostureInput && MoveComp->IsCrouching())
			{
				Loco.stance = p54::Stance::Crouch;
			}

			// Automatic landing detection when transitioning from airborne -> grounded
			if (Loco.isGrounded && !bWasGroundedLastFrame && PrevVerticalSpeedCmPerSec < -120.0f)
			{
				const float LandingSpeed = -PrevVerticalSpeedCmPerSec;
				Snapshot.QueuedLandingImpactSpeed = FMath::Max(Snapshot.QueuedLandingImpactSpeed, LandingSpeed);
			}

			// Extract local terrain slope pitch/roll for 360-degree prone crawl surface conformity
			if (MoveComp->CurrentFloor.bBlockingHit)
			{
				const FVector LocalNormal = ActorXform.InverseTransformVectorNoScale(
					MoveComp->CurrentFloor.HitResult.ImpactNormal).GetSafeNormal();
				Loco.terrainSlopePitchDeg = static_cast<float>(
					FMath::RadiansToDegrees(FMath::Atan2(-LocalNormal.X, FMath::Max(0.1, LocalNormal.Z))));
				Loco.terrainSlopeRollDeg = static_cast<float>(
					FMath::RadiansToDegrees(FMath::Atan2(LocalNormal.Y, FMath::Max(0.1, LocalNormal.Z))));
			}
		}

		// Aim yaw/pitch from external Free-Aim controller or fallback control rotation delta
		if (bHasExternalPostureInput)
		{
			Loco.aimYawDeg = static_cast<float>(ExternalPostureInput.FreeAimOffsetDeg.X);
			Loco.aimPitchDeg = ExternalPostureInput.ControlPitchDeg +
				static_cast<float>(ExternalPostureInput.FreeAimOffsetDeg.Y);
		}
		else
		{
			const FRotator DeltaAim = (OwningPawn->GetBaseAimRotation() - OwningPawn->GetActorRotation()).GetNormalized();
			Loco.aimYawDeg = static_cast<float>(DeltaAim.Yaw);
			Loco.aimPitchDeg = static_cast<float>(DeltaAim.Pitch);
		}

		bWasGroundedLastFrame = Loco.isGrounded;
		PrevVerticalSpeedCmPerSec = static_cast<float>(WorldVelocity.Z);
	}

	// Build component-space 2-bone arm IK targets from live skeletal mesh + weapon sockets
	p54::DualArmWeaponIKInput& ArmIn = Snapshot.ArmInput;
	ArmIn.upperArmLenCm = UpperArmLengthCm;
	ArmIn.lowerArmLenCm = LowerArmLengthCm;
	ArmIn.magCheckBlendAlpha = Loco.magCheckAlpha;
	ArmIn.magCheckLeftHandPosCm = ToCoreVec(MagCheckLeftHandOffsetCS);

	if (BodyMesh)
	{
		const FTransform BodyWorldXform = BodyMesh->GetComponentTransform();

		if (BodyMesh->GetBoneIndex(LeftShoulderBoneName) != INDEX_NONE)
		{
			const FVector LeftShoulderWorld = BodyMesh->GetBoneLocation(LeftShoulderBoneName, EBoneSpaces::WorldSpace);
			ArmIn.leftShoulderPosCm = ToCoreVec(BodyWorldXform.InverseTransformPosition(LeftShoulderWorld));
		}
		if (BodyMesh->GetBoneIndex(RightShoulderBoneName) != INDEX_NONE)
		{
			const FVector RightShoulderWorld = BodyMesh->GetBoneLocation(RightShoulderBoneName, EBoneSpaces::WorldSpace);
			ArmIn.rightShoulderPosCm = ToCoreVec(BodyWorldXform.InverseTransformPosition(RightShoulderWorld));
		}

		// Dynamic elbow poles react cleanly to ADS tuck, lean roll, and prone elbow-planting
		const float PronePoleBiasZ = (Loco.stance == p54::Stance::Prone) ? -6.0f : -28.0f;
		const float ADSPoleInward = FMath::Lerp(0.0f, 8.0f, Loco.adsAlpha);
		ArmIn.leftElbowPoleCm = ArmIn.leftShoulderPosCm + p54::Vec3{14.0f, -24.0f + ADSPoleInward, PronePoleBiasZ};
		ArmIn.rightElbowPoleCm = ArmIn.rightShoulderPosCm + p54::Vec3{10.0f, 24.0f - ADSPoleInward, PronePoleBiasZ};

		if (USkeletalMeshComponent* WeaponMesh = BoundWeaponMesh.Get())
		{
			if (WeaponMesh->DoesSocketExist(LeftGripSocketName) &&
				WeaponMesh->DoesSocketExist(RightGripSocketName))
			{
				const FTransform LeftGripWorld = WeaponMesh->GetSocketTransform(LeftGripSocketName, RTS_World);
				const FTransform RightGripWorld = WeaponMesh->GetSocketTransform(RightGripSocketName, RTS_World);
				const FTransform LeftGripCS = LeftGripWorld.GetRelativeTransform(BodyWorldXform);
				const FTransform RightGripCS = RightGripWorld.GetRelativeTransform(BodyWorldXform);

				ArmIn.gripSocketLPosCm = ToCoreVec(LeftGripCS.GetLocation());
				ArmIn.gripSocketRPosCm = ToCoreVec(RightGripCS.GetLocation());
				Snapshot.LeftGripRotCS = LeftGripCS.GetRotation();
				Snapshot.RightGripRotCS = RightGripCS.GetRotation();
				Snapshot.bHasWeaponSockets = true;
			}

			if (WeaponMesh->DoesSocketExist(RearSightSocketName))
			{
				const FTransform SightWorld = WeaponMesh->GetSocketTransform(RearSightSocketName, RTS_World);
				Snapshot.RearSightCS = BodyWorldXform.InverseTransformPosition(SightWorld.GetLocation());
			}
		}
	}

	WorkSnapshot = Snapshot;
}

void UP54BodycamAnimInstance::NativeThreadSafeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);

	// Worker-thread pure C++20 deterministic evaluation (ZERO UObject dereferences!)
	if (WorkSnapshot.QueuedLandingImpactSpeed > 0.0f)
	{
		CoreIKSolver.TriggerLandingImpact(WorkSnapshot.QueuedLandingImpactSpeed);
	}

	const p54::TrueFPProceduralOutput ProcOut = CoreIKSolver.Tick(DeltaSeconds, WorkSnapshot.LocoInput);
	const p54::DualArmWeaponIKOutput ArmOut = p54::SolveDualArmWeaponIK(WorkSnapshot.ArmInput);

	// Publish 3-bone spine twist rotators (20% / 35% / 45%) for Control Rig AimConstraint
	Spine01TwistRot = FromCoreRot(ProcOut.spine.spine01Deg);
	Spine02TwistRot = FromCoreRot(ProcOut.spine.spine02Deg);
	Spine03TwistRot = FromCoreRot(ProcOut.spine.spine03Deg);

	// Publish comfort-attenuated chest harness & landing dip telemetry
	ChestHarnessOffsetCm = FromCoreVec(ProcOut.cameraHarnessOffsetCm);
	ChestHarnessAdditiveRot = FromCoreRot(ProcOut.cameraAdditiveRotationDeg);
	LandingDipOffsetCm = ProcOut.cameraLandingDipCm;

	LeanAlpha = ProcOut.smoothedLeanAlpha;
	LeanRollDeg = ProcOut.spine.leanRollDeg;
	LeanLateralOffsetCm = ProcOut.spine.leanLateralOffsetCm;

	// Publish full 360-degree prone crawl blend outputs
	ProneAlpha = ProcOut.smoothedProneAlpha;
	ProneCrawlSpeedAlpha = ProcOut.spine.crawlStrideAlpha;
	ProneCrawlHeadingDeg = ProcOut.spine.crawlHeadingDeg;
	ProneBodyPitchDeg = ProcOut.spine.proneBodyPitchDeg;
	ProneBodyRollDeg = ProcOut.spine.proneBodyRollDeg;

	// Publish analytical 2-bone arm IK targets & elbow pole vectors for Control Rig FBIK
	LeftHandIKTargetCS = FTransform(WorkSnapshot.LeftGripRotCS, FromCoreVec(ArmOut.leftArm.handPosCm));
	RightHandIKTargetCS = FTransform(WorkSnapshot.RightGripRotCS, FromCoreVec(ArmOut.rightArm.handPosCm));
	LeftElbowPoleCS = FromCoreVec(ArmOut.leftArm.elbowPosCm);
	RightElbowPoleCS = FromCoreVec(ArmOut.rightArm.elbowPosCm);
	RearSightTargetCS = WorkSnapshot.RearSightCS;

	LeftHandIKAlpha = WorkSnapshot.bHasWeaponSockets ? ArmOut.leftHandGripLockAlpha : 0.0f;
	RightHandIKAlpha = WorkSnapshot.bHasWeaponSockets ? ArmOut.rightHandGripLockAlpha : 0.0f;
	LeftElbowInteriorAngleDeg = ArmOut.leftArm.elbowInteriorDeg;
	RightElbowInteriorAngleDeg = ArmOut.rightArm.elbowInteriorDeg;

	ADSAlpha = WorkSnapshot.LocoInput.adsAlpha;
	MagCheckPoseAlpha = ProcOut.smoothedMagCheckAlpha;
	WallCompressionAlpha = WorkSnapshot.WallCompression;
	HighReadyAlpha = WorkSnapshot.HighReady;
	GroundSpeedCmPerSec = WorkSnapshot.LocoInput.groundSpeedCmPerSec;
	bIsGrounded = WorkSnapshot.LocoInput.isGrounded;
	CameraStabilityScale = ProcOut.appliedCameraStabilityScale;
}
