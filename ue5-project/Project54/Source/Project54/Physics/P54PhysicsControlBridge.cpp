// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Physics/P54PhysicsControlBridge.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PhysicsControlComponent.h"
#include "Project54.h"

const FName UP54PhysicsControlBridge::UpperBodyRecoilSetName(TEXT("UpperBodyRecoil"));
const FName UP54PhysicsControlBridge::ControlSpine03Name(TEXT("Ctrl_Spine03_Recoil"));
const FName UP54PhysicsControlBridge::ControlClavicleRName(TEXT("Ctrl_ClavicleR_Recoil"));
const FName UP54PhysicsControlBridge::ControlUpperArmRName(TEXT("Ctrl_UpperArmR_Recoil"));
const FName UP54PhysicsControlBridge::ModifierSpine03Name(TEXT("Mod_Spine03"));
const FName UP54PhysicsControlBridge::ModifierClavicleRName(TEXT("Mod_ClavicleR"));
const FName UP54PhysicsControlBridge::ModifierUpperArmRName(TEXT("Mod_UpperArmR"));

UP54PhysicsControlBridge::UP54PhysicsControlBridge()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
}

void UP54PhysicsControlBridge::BeginPlay()
{
	Super::BeginPlay();

	CurrentSpineAngularStrength = BaselineSpineAngularStrength;
	CurrentClavicleAngularStrength = BaselineClavicleAngularStrength;
	CurrentUpperArmAngularStrength = BaselineUpperArmAngularStrength;
	CurrentAngularDampingRatio = BaselineAngularDampingRatio;

	if (AActor* Owner = GetOwner())
	{
		USkeletalMeshComponent* DiscoveredMesh = nullptr;
		if (ACharacter* OwnerChar = Cast<ACharacter>(Owner))
		{
			DiscoveredMesh = OwnerChar->GetMesh();
		}
		if (!DiscoveredMesh)
		{
			DiscoveredMesh = Owner->FindComponentByClass<USkeletalMeshComponent>();
		}

		UPhysicsControlComponent* DiscoveredPhysCtrl = Owner->FindComponentByClass<UPhysicsControlComponent>();
		if (DiscoveredMesh)
		{
			InitializePhysicsControls(DiscoveredMesh, DiscoveredPhysCtrl);
		}
	}
}

FPhysicsControlData UP54PhysicsControlBridge::BuildAngularControlData(
	float AngularStrength,
	float AngularDampingRatio,
	float ExtraDamping)
{
	FPhysicsControlData Data;
	Data.LinearStrength = 0.0f;
	Data.LinearDampingRatio = 1.0f;
	Data.LinearExtraDamping = 0.0f;
	Data.MaxForce = 0.0f;
	Data.AngularStrength = FMath::Max(1.0f, AngularStrength);
	Data.AngularDampingRatio = FMath::Clamp(AngularDampingRatio, 0.55f, 1.15f);
	Data.AngularExtraDamping = FMath::Max(0.0f, ExtraDamping);
	Data.MaxTorque = 0.0f;  // Unclamped by solver ceiling; torque rates are already clamped in pure C++20 kernel
	Data.bEnabled = true;
	return Data;
}

bool UP54PhysicsControlBridge::InitializePhysicsControls(
	USkeletalMeshComponent* InTargetMesh,
	UPhysicsControlComponent* InPhysicsControlComp)
{
	if (!InTargetMesh)
	{
		return false;
	}

	TargetMesh = InTargetMesh;
	SavedMeshRelativeTransform = InTargetMesh->GetRelativeTransform();
	SavedMeshCollisionProfile = InTargetMesh->GetCollisionProfileName();

	AActor* Owner = GetOwner();
	if (InPhysicsControlComp)
	{
		PhysicsControlComp = InPhysicsControlComp;
	}
	else if (Owner)
	{
		PhysicsControlComp = Owner->FindComponentByClass<UPhysicsControlComponent>();
		if (!PhysicsControlComp)
		{
			PhysicsControlComp = NewObject<UPhysicsControlComponent>(
				Owner,
				UPhysicsControlComponent::StaticClass(),
				TEXT("P54_PhysicsControlComponent"));
			if (PhysicsControlComp)
			{
				PhysicsControlComp->RegisterComponent();
				PhysicsControlComp->AttachToComponent(
					InTargetMesh,
					FAttachmentTransformRules::KeepRelativeTransform);
			}
		}
	}

	if (!PhysicsControlComp)
	{
		UE_LOG(LogProject54, Warning, TEXT("UP54PhysicsControlBridge failed to acquire UPhysicsControlComponent."));
		return false;
	}

	FPhysicsControlModifierData ModifierData;
	ModifierData.MovementType = EPhysicsMovementType::Simulated;
	ModifierData.CollisionType = ECollisionEnabled::QueryAndPhysics;
	ModifierData.GravityMultiplier = 1.0f;
	ModifierData.PhysicsBlendWeight = 0.0f;
	ModifierData.bUseSkeletalAnimation = true;
	ModifierData.bUpdateKinematicFromSimulation = false;

	FPhysicsControlTarget NeutralTarget;
	NeutralTarget.TargetPosition = FVector::ZeroVector;
	NeutralTarget.TargetVelocity = FVector::ZeroVector;
	NeutralTarget.TargetOrientation = FRotator::ZeroRotator;
	NeutralTarget.TargetAngularVelocity = FVector::ZeroVector;
	NeutralTarget.bApplyControlPointToTarget = false;

	// Create named UE5.5 Physics Controls & Modifiers for spine_03, clavicle_r, upperarm_r
	if (InTargetMesh->GetBoneIndex(Spine03BoneName) != INDEX_NONE)
	{
		PhysicsControlComp->CreateNamedBodyModifier(
			ModifierSpine03Name,
			InTargetMesh,
			Spine03BoneName,
			UpperBodyRecoilSetName,
			ModifierData);

		PhysicsControlComp->CreateNamedControl(
			ControlSpine03Name,
			InTargetMesh,
			PelvisBoneName,
			InTargetMesh,
			Spine03BoneName,
			BuildAngularControlData(BaselineSpineAngularStrength, BaselineAngularDampingRatio, 1.5f),
			NeutralTarget,
			UpperBodyRecoilSetName);
	}

	if (InTargetMesh->GetBoneIndex(ClavicleRBoneName) != INDEX_NONE)
	{
		PhysicsControlComp->CreateNamedBodyModifier(
			ModifierClavicleRName,
			InTargetMesh,
			ClavicleRBoneName,
			UpperBodyRecoilSetName,
			ModifierData);

		PhysicsControlComp->CreateNamedControl(
			ControlClavicleRName,
			InTargetMesh,
			Spine03BoneName,
			InTargetMesh,
			ClavicleRBoneName,
			BuildAngularControlData(BaselineClavicleAngularStrength, BaselineAngularDampingRatio, 1.5f),
			NeutralTarget,
			UpperBodyRecoilSetName);
	}

	if (InTargetMesh->GetBoneIndex(UpperArmRBoneName) != INDEX_NONE)
	{
		PhysicsControlComp->CreateNamedBodyModifier(
			ModifierUpperArmRName,
			InTargetMesh,
			UpperArmRBoneName,
			UpperBodyRecoilSetName,
			ModifierData);

		PhysicsControlComp->CreateNamedControl(
			ControlUpperArmRName,
			InTargetMesh,
			ClavicleRBoneName,
			InTargetMesh,
			UpperArmRBoneName,
			BuildAngularControlData(BaselineUpperArmAngularStrength, BaselineAngularDampingRatio, 1.5f),
			NeutralTarget,
			UpperBodyRecoilSetName);
	}

	bControlsInitialized = true;
	bIsRagdollActive = false;
	return true;
}

void UP54PhysicsControlBridge::PushControlSpringState(
	float SpineStrength,
	float SpineDamping,
	float ClavicleStrength,
	float ClavicleDamping,
	float UpperArmStrength,
	float UpperArmDamping,
	float ExtraDamping,
	float BlendWeight)
{
	if (!PhysicsControlComp || !bControlsInitialized || bIsRagdollActive)
	{
		return;
	}

	PhysicsControlComp->SetControlData(
		ControlSpine03Name,
		BuildAngularControlData(SpineStrength, SpineDamping, ExtraDamping),
		true);

	PhysicsControlComp->SetControlData(
		ControlClavicleRName,
		BuildAngularControlData(ClavicleStrength, ClavicleDamping, ExtraDamping),
		true);

	PhysicsControlComp->SetControlData(
		ControlUpperArmRName,
		BuildAngularControlData(UpperArmStrength, UpperArmDamping, ExtraDamping),
		true);

	const float ClampedBlend = FMath::Clamp(BlendWeight, 0.0f, 1.0f);
	PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierSpine03Name, ClampedBlend);
	PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierClavicleRName, ClampedBlend);
	PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierUpperArmRName, ClampedBlend * 0.85f);
}

void UP54PhysicsControlBridge::ApplyWeaponRecoilImpulse(const FP54RecoilPhysicsEvent& Event)
{
	if (bIsRagdollActive || !bControlsInitialized || !PhysicsControlComp)
	{
		return;
	}

	SustainedFireHeat01 = FMath::Clamp(SustainedFireHeat01 + 0.14f, 0.0f, 1.0f);

	p54::SpineRecoilImpulseInput CoreIn;
	CoreIn.kickBackCm = Event.KickBackCm;
	CoreIn.pitchKickDeg = Event.PitchKickDeg;
	CoreIn.yawKickDeg = Event.YawKickDeg;
	CoreIn.rollSnapDeg = Event.RollSnapDeg;
	CoreIn.weaponWeightKg = Event.WeaponWeightKg;
	CoreIn.stance = static_cast<p54::Stance>(FMath::Clamp<uint8>(Event.StanceIndex, 0, 2));
	CoreIn.adsAlpha = Event.ADSAlpha;
	CoreIn.fatigue01 = Event.Fatigue01;
	CoreIn.sustainedHeat01 = SustainedFireHeat01;

	const p54::SpineRecoilImpulseOutput Solved = p54::ComputeSpineRecoilImpulse(CoreIn);

	CurrentSpineAngularStrength = Solved.spine03AngularStrength;
	CurrentClavicleAngularStrength = Solved.clavicleRAngularStrength;
	CurrentUpperArmAngularStrength = Solved.upperArmRAngularStrength;
	CurrentAngularDampingRatio = Solved.spine03AngularDampingRatio;
	CurrentExtraDamping = Solved.extraDamping;
	ActiveRecoilBlendWeight = MaxRecoilPhysicsBlendWeight;
	RecoilRecoveryTotalSec = FMath::Max(0.10f, Solved.recoveryDurationSec);
	RecoilRecoveryRemainingSec = RecoilRecoveryTotalSec;

	PushControlSpringState(
		Solved.spine03AngularStrength,
		Solved.spine03AngularDampingRatio,
		Solved.clavicleRAngularStrength,
		Solved.clavicleRAngularDampingRatio,
		Solved.upperArmRAngularStrength,
		Solved.upperArmRAngularDampingRatio,
		Solved.extraDamping,
		ActiveRecoilBlendWeight);

	// Convert pure-C++20 angular impulses (deg/s) into UE5 PhysicsControl revolutions/sec targets
	auto MakeAngularImpulseTarget = [](const p54::Vec3& DegPerSec) -> FPhysicsControlTarget
	{
		FPhysicsControlTarget Target;
		Target.TargetPosition = FVector::ZeroVector;
		Target.TargetVelocity = FVector::ZeroVector;
		Target.TargetOrientation = FRotator::ZeroRotator;
		Target.TargetAngularVelocity = FVector(
			static_cast<double>(DegPerSec.z) / 360.0,
			static_cast<double>(DegPerSec.x) / 360.0,
			static_cast<double>(DegPerSec.y) / 360.0);
		Target.bApplyControlPointToTarget = false;
		return Target;
	};

	PhysicsControlComp->SetControlTarget(
		ControlSpine03Name,
		MakeAngularImpulseTarget(Solved.spine03AngularImpulseDegPerSec),
		true);
	PhysicsControlComp->SetControlTarget(
		ControlClavicleRName,
		MakeAngularImpulseTarget(Solved.clavicleRAngularImpulseDegPerSec),
		true);
	PhysicsControlComp->SetControlTarget(
		ControlUpperArmRName,
		MakeAngularImpulseTarget(Solved.upperArmRAngularImpulseDegPerSec),
		true);
}

void UP54PhysicsControlBridge::TickComponent(
	float DeltaTime,
	ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (bIsRagdollActive || !bControlsInitialized || !PhysicsControlComp)
	{
		return;
	}

	const float SafeDt = FMath::Clamp(DeltaTime, 0.0f, 0.1f);
	SustainedFireHeat01 = FMath::Max(0.0f, SustainedFireHeat01 - SafeDt * 0.55f);

	if (RecoilRecoveryRemainingSec > 0.0f)
	{
		RecoilRecoveryRemainingSec = FMath::Max(0.0f, RecoilRecoveryRemainingSec - SafeDt);
		const float RecoveryAlpha = 1.0f - (RecoilRecoveryRemainingSec / FMath::Max(0.05f, RecoilRecoveryTotalSec));
		const float SmoothFactor = FMath::InterpEaseOut(0.0f, 1.0f, RecoveryAlpha, 2.0f);

		const float InterpSpine = FMath::Lerp(CurrentSpineAngularStrength, BaselineSpineAngularStrength, SmoothFactor);
		const float InterpClavicle = FMath::Lerp(CurrentClavicleAngularStrength, BaselineClavicleAngularStrength, SmoothFactor);
		const float InterpUpperArm = FMath::Lerp(CurrentUpperArmAngularStrength, BaselineUpperArmAngularStrength, SmoothFactor);
		const float InterpDamping = FMath::Lerp(CurrentAngularDampingRatio, BaselineAngularDampingRatio, SmoothFactor);
		const float InterpExtra = FMath::Lerp(CurrentExtraDamping, 1.5f, SmoothFactor);
		ActiveRecoilBlendWeight = FMath::Lerp(MaxRecoilPhysicsBlendWeight, 0.0f, SmoothFactor);

		PushControlSpringState(
			InterpSpine,
			InterpDamping,
			InterpClavicle,
			InterpDamping,
			InterpUpperArm,
			InterpDamping,
			InterpExtra,
			ActiveRecoilBlendWeight);

		if (RecoilRecoveryRemainingSec <= KINDA_SMALL_NUMBER)
		{
			CurrentSpineAngularStrength = BaselineSpineAngularStrength;
			CurrentClavicleAngularStrength = BaselineClavicleAngularStrength;
			CurrentUpperArmAngularStrength = BaselineUpperArmAngularStrength;
			CurrentAngularDampingRatio = BaselineAngularDampingRatio;
			CurrentExtraDamping = 1.5f;
			ActiveRecoilBlendWeight = 0.0f;

			FPhysicsControlTarget ZeroTarget;
			ZeroTarget.TargetPosition = FVector::ZeroVector;
			ZeroTarget.TargetVelocity = FVector::ZeroVector;
			ZeroTarget.TargetOrientation = FRotator::ZeroRotator;
			ZeroTarget.TargetAngularVelocity = FVector::ZeroVector;
			ZeroTarget.bApplyControlPointToTarget = false;

			PhysicsControlComp->SetControlTarget(ControlSpine03Name, ZeroTarget, true);
			PhysicsControlComp->SetControlTarget(ControlClavicleRName, ZeroTarget, true);
			PhysicsControlComp->SetControlTarget(ControlUpperArmRName, ZeroTarget, true);
		}
	}
}

p54::RagdollHitBone UP54PhysicsControlBridge::ResolveCoreHitBone(FName RawBoneName, EP54RagdollHitBone Fallback)
{
	if (!RawBoneName.IsNone())
	{
		const FString Lower = RawBoneName.ToString().ToLower();
		if (Lower.Contains(TEXT("head")) || Lower.Contains(TEXT("neck")))
		{
			return p54::RagdollHitBone::Head;
		}
		if (Lower.Contains(TEXT("spine")) || Lower.Contains(TEXT("chest")) || Lower.Contains(TEXT("clavicle")))
		{
			return p54::RagdollHitBone::Spine03;
		}
		if (Lower.Contains(TEXT("pelvis")) || Lower.Contains(TEXT("hip")))
		{
			return p54::RagdollHitBone::Pelvis;
		}
		if (Lower.Contains(TEXT("thigh_l")) || Lower.Contains(TEXT("calf_l")) || Lower.Contains(TEXT("leg_l")))
		{
			return p54::RagdollHitBone::ThighL;
		}
		if (Lower.Contains(TEXT("thigh_r")) || Lower.Contains(TEXT("calf_r")) || Lower.Contains(TEXT("leg_r")))
		{
			return p54::RagdollHitBone::ThighR;
		}
		if (Lower.Contains(TEXT("arm_l")) || Lower.Contains(TEXT("hand_l")))
		{
			return p54::RagdollHitBone::UpperArmL;
		}
		if (Lower.Contains(TEXT("arm_r")) || Lower.Contains(TEXT("hand_r")))
		{
			return p54::RagdollHitBone::UpperArmR;
		}
	}

	return static_cast<p54::RagdollHitBone>(static_cast<uint8>(Fallback));
}

void UP54PhysicsControlBridge::TriggerLethalBallisticRagdoll(const FP54BallisticRagdollHit& HitInfo)
{
	USkeletalMeshComponent* Mesh = TargetMesh.Get();
	if (!Mesh)
	{
		if (ACharacter* OwnerChar = Cast<ACharacter>(GetOwner()))
		{
			Mesh = OwnerChar->GetMesh();
			TargetMesh = Mesh;
		}
	}

	if (!Mesh)
	{
		return;
	}

	const p54::RagdollHitBone CoreBone = ResolveCoreHitBone(HitInfo.HitBoneName, HitInfo.FallbackBone);
	const FName CanonicalBoneName(ANSI_TO_TCHAR(p54::GetCanonicalRagdollBoneName(CoreBone)));
	const FName AppliedBoneName = (Mesh->GetBoneIndex(HitInfo.HitBoneName) != INDEX_NONE)
		? HitInfo.HitBoneName
		: ((Mesh->GetBoneIndex(CanonicalBoneName) != INDEX_NONE) ? CanonicalBoneName : NAME_None);

	const FVector SafeDir = HitInfo.ImpactDirection.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);

	p54::RagdollImpactInput CoreImpIn;
	CoreImpIn.projectileMassKg = HitInfo.ProjectileMassKg;
	CoreImpIn.velocityMPS = HitInfo.VelocityMPS;
	CoreImpIn.retainedEnergyRatio = HitInfo.RetainedEnergyRatio;
	CoreImpIn.impactDirection = p54::Vec3{
		static_cast<float>(SafeDir.X),
		static_cast<float>(SafeDir.Y),
		static_cast<float>(SafeDir.Z)
	};
	CoreImpIn.hitBone = CoreBone;
	CoreImpIn.isExplosiveBlast = HitInfo.bIsExplosiveBlast;

	const p54::RagdollImpactOutput ImpOut = p54::ComputeRagdollImpactImpulse(CoreImpIn);

	// 1. Cut all powered upper-body Physics Controls instantaneously
	if (PhysicsControlComp && bControlsInitialized)
	{
		PhysicsControlComp->SetControlsInSetEnabled(UpperBodyRecoilSetName, false);
		PhysicsControlComp->SetBodyModifierMovementType(ModifierSpine03Name, EPhysicsMovementType::Simulated);
		PhysicsControlComp->SetBodyModifierMovementType(ModifierClavicleRName, EPhysicsMovementType::Simulated);
		PhysicsControlComp->SetBodyModifierMovementType(ModifierUpperArmRName, EPhysicsMovementType::Simulated);
		PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierSpine03Name, 1.0f);
		PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierClavicleRName, 1.0f);
		PhysicsControlComp->SetBodyModifierPhysicsBlendWeight(ModifierUpperArmRName, 1.0f);
	}

	// 2. Disable capsule & movement so Chaos Ragdoll inherits full physical freedom
	if (ACharacter* OwnerChar = Cast<ACharacter>(GetOwner()))
	{
		if (UCharacterMovementComponent* MoveComp = OwnerChar->GetCharacterMovement())
		{
			MoveComp->StopMovementImmediately();
			MoveComp->DisableMovement();
			MoveComp->SetComponentTickEnabled(false);
		}
		if (UCapsuleComponent* Capsule = OwnerChar->GetCapsuleComponent())
		{
			Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}

	// 3. Activate Chaos Ragdoll & inject exact ballistic momentum impulse at hit bone
	Mesh->SetCollisionProfileName(TEXT("Ragdoll"));
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetAllBodiesSimulatePhysics(true);
	Mesh->SetSimulatePhysics(true);
	Mesh->bBlendPhysics = true;
	Mesh->WakeAllRigidBodies();

	const FVector UE5Impulse(
		static_cast<double>(ImpOut.ue5ImpulseKgCmPerSec.x),
		static_cast<double>(ImpOut.ue5ImpulseKgCmPerSec.y),
		static_cast<double>(ImpOut.ue5ImpulseKgCmPerSec.z));

	const FVector HitLocation = HitInfo.ImpactWorldLocation.IsNearlyZero()
		? Mesh->GetBoneLocation(AppliedBoneName != NAME_None ? AppliedBoneName : Spine03BoneName, EBoneSpaces::WorldSpace)
		: HitInfo.ImpactWorldLocation;

	Mesh->AddImpulseAtLocation(UE5Impulse, HitLocation, AppliedBoneName);

	// Apply subtle anatomical torque spin perpendicular to shot direction
	const FVector SpinAxis = FVector::CrossProduct(FVector::UpVector, SafeDir).GetSafeNormal();
	if (!SpinAxis.IsNearlyZero() && ImpOut.angularTorqueKickDegPerSec > 0.1f)
	{
		Mesh->AddAngularImpulseInDegrees(
			SpinAxis * static_cast<double>(ImpOut.angularTorqueKickDegPerSec),
			AppliedBoneName,
			true);
	}

	bIsRagdollActive = true;
	ActiveRecoilBlendWeight = 0.0f;
	RecoilRecoveryRemainingSec = 0.0f;

	UE_LOG(
		LogProject54,
		Verbose,
		TEXT("Chaos Ragdoll triggered on bone '%s' | Momentum=%.3f N*s | UE5Impulse=(%.1f, %.1f, %.1f)"),
		*AppliedBoneName.ToString(),
		ImpOut.linearImpulseMagnitudeNs,
		UE5Impulse.X,
		UE5Impulse.Y,
		UE5Impulse.Z);

	OnLethalRagdollTriggered.Broadcast(
		AppliedBoneName != NAME_None ? AppliedBoneName : CanonicalBoneName,
		UE5Impulse,
		ImpOut.linearImpulseMagnitudeNs);
}

void UP54PhysicsControlBridge::ResetFromRagdoll()
{
	USkeletalMeshComponent* Mesh = TargetMesh.Get();
	if (Mesh)
	{
		Mesh->SetSimulatePhysics(false);
		Mesh->SetAllBodiesSimulatePhysics(false);
		Mesh->bBlendPhysics = false;
		Mesh->SetCollisionProfileName(SavedMeshCollisionProfile);
		Mesh->SetRelativeTransform(SavedMeshRelativeTransform);
	}

	if (ACharacter* OwnerChar = Cast<ACharacter>(GetOwner()))
	{
		if (UCapsuleComponent* Capsule = OwnerChar->GetCapsuleComponent())
		{
			Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		}
		if (UCharacterMovementComponent* MoveComp = OwnerChar->GetCharacterMovement())
		{
			MoveComp->SetComponentTickEnabled(true);
			MoveComp->SetMovementMode(MOVE_Walking);
		}
	}

	bIsRagdollActive = false;
	SustainedFireHeat01 = 0.0f;
	RecoilRecoveryRemainingSec = 0.0f;
	ActiveRecoilBlendWeight = 0.0f;

	if (PhysicsControlComp && bControlsInitialized)
	{
		PhysicsControlComp->SetControlsInSetEnabled(UpperBodyRecoilSetName, true);
		PushControlSpringState(
			BaselineSpineAngularStrength,
			BaselineAngularDampingRatio,
			BaselineClavicleAngularStrength,
			BaselineAngularDampingRatio,
			BaselineUpperArmAngularStrength,
			BaselineAngularDampingRatio,
			1.5f,
			0.0f);
	}
}
