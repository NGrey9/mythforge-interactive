// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "AI/P54TacticalAICharacter.h"

#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Project54.h"

AP54TacticalAICharacter::AP54TacticalAICharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;

	// Locked Spatial Metrics: R=34cm, H=180cm standing / 118cm crouch, 46cm max step
	if (UCapsuleComponent* Capsule = GetCapsuleComponent())
	{
		Capsule->InitCapsuleSize(kCapsuleRadiusCm, kStandingHalfHeightCm);
	}

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->MaxWalkSpeed = BaseMoveSpeedCmPerSec;
		MoveComp->MaxWalkSpeedCrouched = 210.0f;
		MoveComp->MaxStepHeight = kMaxNavStepHeightCm;
		MoveComp->SetWalkableFloorAngle(kMaxWalkableSlopeDeg);
		MoveComp->NavAgentProps.bCanCrouch = true;
		MoveComp->NavAgentProps.AgentRadius = kCapsuleRadiusCm;
		MoveComp->NavAgentProps.AgentHeight = kStandingHalfHeightCm * 2.0f;
		MoveComp->SetCrouchedHalfHeight(kCrouchedHalfHeightCm);
		MoveComp->bUseRVOAvoidance = true;
		MoveComp->AvoidanceConsiderationRadius = 110.0f;
		MoveComp->bOrientRotationToMovement = false;
	}

	SpreadRng.Initialize(1954);
}

void AP54TacticalAICharacter::BeginPlay()
{
	Super::BeginPlay();

	CurrentHealth = MaxHealth;
	bIsAlive = true;
	bIsRagdollActive = false;
	SuppressionLevel = 0.0f;
	FlinchRemainingSec = 0.0f;
	FlinchAlpha = 0.0f;
	ContinuousPlayerConeSec = 0.0f;
	bCurrentlyInPlayerMuzzleCone = false;
	LastKnownThreatLocationCm = GetActorLocation() + GetActorForwardVector() * 1200.0f;

	TeamId = (Faction == EP54AIFaction::VietMinh_PAVN) ? FGenericTeamId(1) : FGenericTeamId(2);
	SpreadRng.Initialize(static_cast<int32>(GetTypeHash(AgentId) ^ 0x541946U));

	if (bAutoRegisterWithCoordinator)
	{
		if (UWorld* World = GetWorld())
		{
			if (UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
			{
				Coordinator->RegisterCombatant(this);
			}
		}
	}
}

void AP54TacticalAICharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		if (UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
		{
			Coordinator->UnregisterCombatant(AgentId);
		}
	}

	Super::EndPlay(EndPlayReason);
}

void AP54TacticalAICharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!IsAliveCombatant() || DeltaTime <= 0.0f)
	{
		return;
	}

	// 1. Decay procedural suppression flinch smoothly for AnimBP / Control Rig
	if (FlinchRemainingSec > 0.0f)
	{
		FlinchRemainingSec = FMath::Max(0.0f, FlinchRemainingSec - DeltaTime);
		FlinchAlpha = (FlinchDurationSec > KINDA_SMALL_NUMBER)
			? FMath::Clamp(FlinchRemainingSec / FlinchDurationSec, 0.0f, 1.0f)
			: 0.0f;
	}
	else
	{
		FlinchAlpha = 0.0f;
	}

	// 2. Suppression decay (15/sec) & crouch recovery hysteresis (recovers <= 35)
	const bool bWasPinned = IsPinnedBySuppression();
	SuppressionLevel = FMath::Max(0.0f, SuppressionLevel - SuppressionDecayPerSec * DeltaTime);
	if (bWasPinned && SuppressionLevel <= SuppressionRecoverThreshold)
	{
		if (CurrentAgentState == EP54AIAgentState::PinnedDucking)
		{
			CurrentAgentState = EP54AIAgentState::InCoverPeeking;
			ApplyStanceToMovementComponent(EP54AIStance::Standing, false);
		}
		OnSuppressionStateChanged.Broadcast(AgentId, SuppressionLevel, false);
	}

	// 3. Allied Viet Minh real-time friendly line-of-fire & doorway yield awareness
	if (Faction == EP54AIFaction::VietMinh_PAVN)
	{
		CheckFriendlyLineOfFireYield(DeltaTime);
	}
}

// =============================================================================
// Humanized Non-Aimbot Perception (55/120 deg Cone, 280-450 ms Reaction Delay)
// =============================================================================

FVector AP54TacticalAICharacter::GetEyeWorldLocation() const
{
	float EyeOffsetCm = 165.0f;
	if (CurrentStance == EP54AIStance::Crouching || bIsCrouched)
	{
		EyeOffsetCm = 105.0f;
	}
	else if (CurrentStance == EP54AIStance::Prone)
	{
		EyeOffsetCm = 32.0f;
	}

	const float CapsuleHalf = GetCapsuleComponent() ? GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : kStandingHalfHeightCm;
	const FVector FeetPos = GetActorLocation() - FVector(0.0, 0.0, CapsuleHalf);
	return FeetPos + FVector(0.0, 0.0, EyeOffsetCm);
}

float AP54TacticalAICharacter::ComputeFocusReactionDelaySec(
	float DistanceCm,
	float TargetEV100,
	bool bIsDarkInterior,
	EP54AIStance TargetStance) const
{
	const float DistRatio = FMath::Clamp(DistanceCm / FMath::Max(MaxVisualRangeCm, 100.0f), 0.0f, 1.0f);
	const float MinDelay = FMath::Clamp(ReactionDelayMinSec, 0.28f, 0.45f);
	const float MaxDelay = FMath::Clamp(ReactionDelayMaxSec, MinDelay, 0.60f);
	const float BaseFocusDelay = FMath::Lerp(MinDelay, MaxDelay, DistRatio);

	const float DetectMult = Project54::AI::HumanizedPerception::ComputeDetectionTimeMultiplier(
		TargetEV100,
		bIsDarkInterior,
		UP54SquadCoordinatorSubsystem::ToKernelStance(TargetStance),
		false,
		1.0f);

	return FMath::Max(0.28f, BaseFocusDelay * DetectMult);
}

bool AP54TacticalAICharacter::EvaluateHumanizedPerception(
	AActor* TargetActor,
	EP54AIStance TargetStance,
	bool bTargetFiringMuzzleFlash,
	float DeltaTime,
	float CurrentWorldTimeSec)
{
	if (!IsAliveCombatant() || !IsValid(TargetActor))
	{
		return false;
	}

	const UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return false;
	}

	const FVector ObserverEye = GetEyeWorldLocation();
	const float TargetEyeOffset = (TargetStance == EP54AIStance::Standing) ? 160.0f
		: (TargetStance == EP54AIStance::Crouching) ? 105.0f
		: 32.0f;
	const FVector TargetLoc = TargetActor->GetActorLocation();
	const FVector TargetVisPoint = FVector(TargetLoc.X, TargetLoc.Y, TargetLoc.Z + TargetEyeOffset - kStandingHalfHeightCm);

	// 1. Evaluate 55 deg Focus / 120 deg Peripheral Visual Cone
	const Project54::AI::PerceptionConeResult Cone = Project54::AI::HumanizedPerception::EvaluateVisualCone(
		UP54SquadCoordinatorSubsystem::ToKernelVec(ObserverEye),
		static_cast<float>(GetActorRotation().Yaw),
		UP54SquadCoordinatorSubsystem::ToKernelVec(TargetVisPoint));

	bool bHasPhysicalLOS = false;
	if (Cone.Zone != Project54::AI::EPerceptionZone::OutsideCone && Cone.DistanceCm <= MaxVisualRangeCm)
	{
		FHitResult Hit;
		FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(P54AIPerceptionLOS), true, this);
		QueryParams.AddIgnoredActor(TargetActor);
		const bool bBlocked = World->LineTraceSingleByChannel(Hit, ObserverEye, TargetVisPoint, ECC_Visibility, QueryParams);
		bHasPhysicalLOS = !bBlocked;
	}

	if (!bHasPhysicalLOS)
	{
		// ZERO PSYCHIC WALLHACK: Never update LastKnownPos when brick/trench/smoke blocks LOS!
		LocalPerceptionMemory.HasDirectLOS = false;
		LocalPerceptionMemory.Awareness = FMath::Max(0.0f, LocalPerceptionMemory.Awareness - 0.22f * DeltaTime);
		if (LocalPerceptionMemory.HasValidLKP &&
		    (CurrentWorldTimeSec - LocalPerceptionMemory.LastSeenTimeSec) > Project54::AI::TacticalAIConstants::MemoryExpirationSec)
		{
			LocalPerceptionMemory.TargetLocked = false;
			LocalPerceptionMemory.HasValidLKP = false;
			LocalPerceptionMemory.AcquisitionShotsFired = 0;
		}
		return false;
	}

	// 2. Sample Lighting EV100 & Compute Human Reaction Delay (280-450 ms focus, scaled by EV100 & Stance)
	float TargetEV100 = 0.0f;
	bool bIsDarkInterior = false;
	if (const UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
	{
		TargetEV100 = Coordinator->SampleLightingEV100At(TargetLoc, bIsDarkInterior);
	}

	const float DistRatio = FMath::Clamp(Cone.DistanceCm / FMath::Max(MaxVisualRangeCm, 100.0f), 0.0f, 1.0f);
	const float BaseReactionSec = (Cone.Zone == Project54::AI::EPerceptionZone::Focus55Deg)
		? FMath::Lerp(FMath::Clamp(ReactionDelayMinSec, 0.28f, 0.45f), FMath::Max(ReactionDelayMaxSec, 0.45f), DistRatio)
		: FMath::Lerp(PeripheralReactionMinSec, PeripheralReactionMaxSec, DistRatio);

	const float DetectMult = Project54::AI::HumanizedPerception::ComputeDetectionTimeMultiplier(
		TargetEV100,
		bIsDarkInterior,
		UP54SquadCoordinatorSubsystem::ToKernelStance(TargetStance),
		bTargetFiringMuzzleFlash,
		2.0f);

	const float EffectiveReactionSec = bTargetFiringMuzzleFlash
		? FMath::Max(0.12f, BaseReactionSec * DetectMult)
		: FMath::Max(ReactionDelayMinSec, BaseReactionSec * DetectMult);
	LastComputedReactionDelaySec = EffectiveReactionSec;

	if (bTargetFiringMuzzleFlash)
	{
		// Visible muzzle flash cuts reaction time dramatically (instant flash awareness lock)
		LocalPerceptionMemory.Awareness = 1.0f;
	}
	else
	{
		LocalPerceptionMemory.Awareness = FMath::Clamp(
			LocalPerceptionMemory.Awareness + (DeltaTime / EffectiveReactionSec),
			0.0f,
			1.0f);
	}

	LocalPerceptionMemory.HasDirectLOS = true;
	if (LocalPerceptionMemory.Awareness >= 1.0f)
	{
		if (!LocalPerceptionMemory.TargetLocked)
		{
			LocalPerceptionMemory.TargetLocked = true;
			LocalPerceptionMemory.FirstLockTimeSec = CurrentWorldTimeSec;
			LocalPerceptionMemory.AcquisitionShotsFired = 0;
		}
		LocalPerceptionMemory.LastKnownPos = UP54SquadCoordinatorSubsystem::ToKernelVec(TargetLoc);
		LocalPerceptionMemory.LastKnownVelocity = UP54SquadCoordinatorSubsystem::ToKernelVec(TargetActor->GetVelocity());
		LocalPerceptionMemory.LastSeenTimeSec = CurrentWorldTimeSec;
		LocalPerceptionMemory.HasValidLKP = true;
		LocalPerceptionMemory.IsAudioOnlyLKP = false;
		LastKnownThreatLocationCm = TargetLoc;
		return true;
	}

	return false;
}

FVector AP54TacticalAICharacter::ComputeHumanizedShotDirection(
	const FVector& MuzzleLocationCm,
	const FVector& DesiredTargetCm,
	float CurrentWorldTimeSec)
{
	// Never aim directly at live target through opaque brick: fall back to bounded LKP when LOS is lost
	const FVector AimTarget = LocalPerceptionMemory.HasDirectLOS
		? DesiredTargetCm
		: UP54SquadCoordinatorSubsystem::ToUnrealVec(LocalPerceptionMemory.GetBoundedSuppressTarget(CurrentWorldTimeSec));

	const FVector BaseDir = (AimTarget - MuzzleLocationCm).GetSafeNormal();
	if (BaseDir.IsNearlyZero())
	{
		return GetActorForwardVector();
	}

	// Build temporary kernel view to evaluate exact humanized aim spread formula
	Project54::AI::TacticalAgent TempView;
	TempView.Suppression = SuppressionLevel;
	TempView.Memory = LocalPerceptionMemory;
	CurrentAimSpreadDeg = Project54::AI::HumanizedPerception::ComputeAimSpreadDeg(TempView, CurrentWorldTimeSec);

	const float SpreadHalfAngleRad = FMath::DegreesToRadians(CurrentAimSpreadDeg);
	return SpreadRng.VRandCone(BaseDir, SpreadHalfAngleRad).GetSafeNormal();
}

void AP54TacticalAICharacter::RecordWeaponShotFired(float CurrentWorldTimeSec)
{
	if (LocalPerceptionMemory.HasDirectLOS)
	{
		++LocalPerceptionMemory.AcquisitionShotsFired;
	}

	Project54::AI::TacticalAgent TempView;
	TempView.Suppression = SuppressionLevel;
	TempView.Memory = LocalPerceptionMemory;
	CurrentAimSpreadDeg = Project54::AI::HumanizedPerception::ComputeAimSpreadDeg(TempView, CurrentWorldTimeSec);
}

// =============================================================================
// Suppression Crouch / Flinch & Friendly Line-of-Fire Awareness
// =============================================================================

void AP54TacticalAICharacter::ApplySuppressionImpulse(float SuppressionDelta, const FVector& ShotPassLocationCm)
{
	if (!IsAliveCombatant() || SuppressionDelta <= 0.0f)
	{
		return;
	}

	(void)ShotPassLocationCm;

	const bool bWasPinned = IsPinnedBySuppression();
	SuppressionLevel = FMath::Clamp(SuppressionLevel + SuppressionDelta, 0.0f, 100.0f);

	// Procedural flinch reaction on every close bullet whiz
	FlinchRemainingSec = FlinchDurationSec;
	FlinchAlpha = 1.0f;

	const bool bNowPinned = IsPinnedBySuppression();
	if (bNowPinned)
	{
		if (CurrentAgentState != EP54AIAgentState::EvadingGrenade)
		{
			CurrentAgentState = EP54AIAgentState::PinnedDucking;
		}
		ApplyStanceToMovementComponent(EP54AIStance::Crouching, false);
	}

	if (bNowPinned != bWasPinned || SuppressionDelta >= 15.0f)
	{
		OnSuppressionStateChanged.Broadcast(AgentId, SuppressionLevel, bNowPinned);
	}
}

bool AP54TacticalAICharacter::CheckFriendlyLineOfFireYield(float DeltaTime)
{
	if (Faction != EP54AIFaction::VietMinh_PAVN)
	{
		return false;
	}

	const UWorld* World = GetWorld();
	const UP54SquadCoordinatorSubsystem* Coordinator = World ? World->GetSubsystem<UP54SquadCoordinatorSubsystem>() : nullptr;
	if (Coordinator == nullptr)
	{
		return false;
	}

	const Project54::AI::PlayerMuzzleState& PlayerMuzzle = Coordinator->GetKernelPlayerState();
	const Project54::AI::Vec3 MyPos = UP54SquadCoordinatorSubsystem::ToKernelVec(GetActorLocation());

	const bool bInCone = Project54::AI::FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(
		MyPos,
		PlayerMuzzle,
		PlayerMuzzleConeHalfAngleDeg,
		PlayerMuzzleConeRangeCm);

	bCurrentlyInPlayerMuzzleCone = bInCone;

	if (bInCone)
	{
		ContinuousPlayerConeSec += DeltaTime;
		CurrentAgentState = EP54AIAgentState::YieldingPlayerBarrel;
		ApplyStanceToMovementComponent(EP54AIStance::Crouching, true);

		const Project54::AI::Vec3 EscapeDir =
			Project54::AI::FriendlySafetyAvoidance::ComputeBarrelAvoidanceSteering(MyPos, PlayerMuzzle);
		const FVector EscapeGoal = GetActorLocation() + UP54SquadCoordinatorSubsystem::ToUnrealVec(EscapeDir) * 180.0f;
		IssueNavMoveIfNeeded(EscapeGoal, 20.0f);
		return true;
	}

	ContinuousPlayerConeSec = 0.0f;

	// Never jam narrow 110-145cm colonial or bunker doorways
	std::string BlockingDoorId;
	if (Project54::AI::FriendlySafetyAvoidance::IsPointInsideDoorwayCorridor(MyPos, Coordinator->GetKernelWorld(), &BlockingDoorId))
	{
		for (const Project54::AI::DoorwayPortal& Door : Coordinator->GetKernelWorld().Doorways)
		{
			if (Door.Id == BlockingDoorId)
			{
				const float SideSign = ((GetTypeHash(AgentId) & 1U) == 0U) ? 1.0f : -1.0f;
				const Project54::AI::Vec3 YieldPos = Project54::AI::FriendlySafetyAvoidance::ComputeDoorwayYieldPosition(
					MyPos,
					Door,
					PlayerMuzzle,
					SideSign);
				CurrentAgentState = EP54AIAgentState::YieldingDoorway;
				ApplyStanceToMovementComponent(EP54AIStance::Standing, true);
				IssueNavMoveIfNeeded(UP54SquadCoordinatorSubsystem::ToUnrealVec(YieldPos), 24.0f);
				return true;
			}
		}
	}

	return false;
}

// =============================================================================
// Damage Handling & Chaos Ragdoll Handoff on Lethal Hit
// =============================================================================

float AP54TacticalAICharacter::TakeDamage(
	float DamageAmount,
	FDamageEvent const& DamageEvent,
	AController* EventInstigator,
	AActor* DamageCauser)
{
	const float ActualDamage = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (!IsAliveCombatant() || ActualDamage <= 0.0f)
	{
		return 0.0f;
	}

	FVector HitLoc = GetActorLocation();
	FVector ShotDir = -GetActorForwardVector();
	FName HitBone = DefaultRagdollImpulseBone;
	bool bIsExplosive = false;
	float ImpulseMag = BallisticRagdollImpulseScale;

	if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
	{
		const FPointDamageEvent& PointEvent = static_cast<const FPointDamageEvent&>(DamageEvent);
		HitLoc = PointEvent.HitInfo.ImpactPoint.IsNearlyZero() ? GetActorLocation() : FVector(PointEvent.HitInfo.ImpactPoint);
		ShotDir = PointEvent.ShotDirection.GetSafeNormal();
		if (!PointEvent.HitInfo.BoneName.IsNone())
		{
			HitBone = PointEvent.HitInfo.BoneName;
		}
		ImpulseMag = FMath::Clamp(BallisticRagdollImpulseScale * (ActualDamage / 55.0f), 1800.0f, MaxRagdollImpulseMagnitude);
	}
	else if (DamageEvent.IsOfType(FRadialDamageEvent::ClassID))
	{
		const FRadialDamageEvent& RadialEvent = static_cast<const FRadialDamageEvent&>(DamageEvent);
		HitLoc = RadialEvent.Origin;
		ShotDir = (GetActorLocation() - RadialEvent.Origin).GetSafeNormal();
		bIsExplosive = true;
		ImpulseMag = ExplosiveRagdollImpulseScale;
	}

	ApplyBallisticHit(ActualDamage, HitLoc, ShotDir, HitBone, ImpulseMag, bIsExplosive);
	return ActualDamage;
}

void AP54TacticalAICharacter::ApplyBallisticHit(
	float DamageAmount,
	const FVector& HitLocationWorld,
	const FVector& ShotDirection,
	FName HitBoneName,
	float ImpulseMagnitude,
	bool bIsExplosiveBlast)
{
	if (!IsAliveCombatant() || DamageAmount <= 0.0f)
	{
		return;
	}

	CurrentHealth = FMath::Max(0.0f, CurrentHealth - DamageAmount);

	if (CurrentHealth > 0.0f)
	{
		// Non-lethal hit triggers acute flinch and suppression spike
		ApplySuppressionImpulse(FMath::Clamp(DamageAmount * 0.9f, 20.0f, 65.0f), HitLocationWorld);
		return;
	}

	// Lethal hit -> immediate cover release & Chaos Ragdoll handoff
	const FVector ClampedDir = ShotDirection.IsNearlyZero() ? -GetActorForwardVector() : ShotDirection.GetSafeNormal();
	const float ClampedMag = FMath::Clamp(ImpulseMagnitude, 1200.0f, MaxRagdollImpulseMagnitude);
	const FVector ImpulseVec = ClampedDir * ClampedMag + FVector(0.0, 0.0, bIsExplosiveBlast ? 950.0 : 220.0);

	TriggerChaosRagdollHandoff(HitLocationWorld, ImpulseVec, HitBoneName, bIsExplosiveBlast);
}

void AP54TacticalAICharacter::TriggerChaosRagdollHandoff(
	const FVector& HitLocationWorld,
	const FVector& ImpulseVector,
	FName HitBoneName,
	bool bIsRadialExplosiveBlast)
{
	if (bIsRagdollActive)
	{
		return;
	}

	bIsAlive = false;
	bIsRagdollActive = true;
	CurrentHealth = 0.0f;

	// 1. Release cover slot immediately in Squad Coordinator so zero ghost cover locks occur
	if (UWorld* World = GetWorld())
	{
		if (UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
		{
			Coordinator->ReleaseCoverSlotForAgent(AgentId, Faction);
			Coordinator->UnregisterCombatant(AgentId);
		}
	}
	ReservedCoverId.Empty();
	bHasActiveMoveGoal = false;

	// 2. Detach AIController & stop NavMesh movement
	if (AController* Ctrl = GetController())
	{
		Ctrl->StopMovement();
		Ctrl->UnPossess();
	}

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->StopMovementImmediately();
		MoveComp->DisableMovement();
		MoveComp->SetComponentTickEnabled(false);
	}

	// 3. Disable capsule collision so allies/player never snag on corpses inside 110cm doorways or trenches
	if (UCapsuleComponent* Capsule = GetCapsuleComponent())
	{
		Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
	}

	// 4. Hand skeletal mesh over to UE5.5 Chaos Physics ragdoll simulation with calibrated ballistic impulse
	if (USkeletalMeshComponent* SkelMesh = GetMesh())
	{
		SkelMesh->SetCollisionProfileName(RagdollCollisionProfile);
		SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		SkelMesh->SetAllBodiesSimulatePhysics(true);
		SkelMesh->SetSimulatePhysics(true);
		SkelMesh->WakeAllRigidBodies();
		SkelMesh->bBlendPhysics = true;

		const FName ResolvedBone = (!HitBoneName.IsNone() && SkelMesh->GetBoneIndex(HitBoneName) != INDEX_NONE)
			? HitBoneName
			: DefaultRagdollImpulseBone;

		const FVector BoundedImpulse = ImpulseVector.GetClampedToMaxSize(MaxRagdollImpulseMagnitude);
		if (bIsRadialExplosiveBlast)
		{
			SkelMesh->AddRadialImpulse(HitLocationWorld, 450.0f, BoundedImpulse.Size(), RIF_Linear, true);
		}
		else
		{
			SkelMesh->AddImpulseAtLocation(BoundedImpulse, HitLocationWorld, ResolvedBone);
		}
	}

	SetActorTickEnabled(false);
	OnTacticalAIDeath.Broadcast(AgentId, HitBoneName, GetActorLocation(), ImpulseVector);

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("Combatant %s handed off to Chaos Ragdoll (Bone=%s, Explosive=%d)."),
		*AgentId,
		*HitBoneName.ToString(),
		bIsRadialExplosiveBlast ? 1 : 0);
}

// =============================================================================
// Coordinator Directive Synchronization & Movement Helpers
// =============================================================================

void AP54TacticalAICharacter::ApplyCoordinatorDirective(
	EP54AISquadRole NewRole,
	EP54AIAgentState NewState,
	EP54AIStance DesiredStance,
	const FString& NewReservedCoverId,
	const FVector& NewMoveGoalCm,
	bool bHasMoveGoal,
	bool bShouldSprint,
	float KernelSuppression,
	float KernelAimSpreadDeg,
	bool bKernelDirectLOS,
	float KernelAwareness,
	const FVector& KernelLKP)
{
	if (!IsAliveCombatant())
	{
		return;
	}

	CurrentRole = NewRole;
	CurrentAgentState = NewState;
	ReservedCoverId = NewReservedCoverId;
	CurrentMoveGoalCm = NewMoveGoalCm;
	bHasActiveMoveGoal = bHasMoveGoal;
	SuppressionLevel = FMath::Max(SuppressionLevel, KernelSuppression);
	CurrentAimSpreadDeg = KernelAimSpreadDeg;
	LocalPerceptionMemory.HasDirectLOS = bKernelDirectLOS;
	LocalPerceptionMemory.Awareness = KernelAwareness;
	LastKnownThreatLocationCm = KernelLKP;

	ApplyStanceToMovementComponent(DesiredStance, bShouldSprint);

	if (bHasMoveGoal)
	{
		const float AcceptRadius = (NewState == EP54AIAgentState::EvadingGrenade) ? 36.0f : 24.0f;
		IssueNavMoveIfNeeded(NewMoveGoalCm, AcceptRadius);
	}
}

void AP54TacticalAICharacter::ApplyStanceToMovementComponent(EP54AIStance DesiredStance, bool bShouldSprint)
{
	CurrentStance = DesiredStance;

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		if (DesiredStance == EP54AIStance::Crouching || DesiredStance == EP54AIStance::Prone)
		{
			if (!bIsCrouched)
			{
				Crouch();
			}
			MoveComp->MaxWalkSpeedCrouched = bShouldSprint ? 275.0f : 210.0f;
		}
		else
		{
			if (bIsCrouched)
			{
				UnCrouch();
			}
			MoveComp->MaxWalkSpeed = bShouldSprint ? SprintMoveSpeedCmPerSec : BaseMoveSpeedCmPerSec;
		}
	}
}

void AP54TacticalAICharacter::IssueNavMoveIfNeeded(const FVector& GoalCm, float AcceptanceRadiusCm)
{
	if (FVector::Dist2D(GoalCm, LastIssuedNavGoalCm) < 16.0f)
	{
		return;
	}

	if (AAIController* AICtrl = Cast<AAIController>(GetController()))
	{
		AICtrl->MoveToLocation(GoalCm, AcceptanceRadiusCm, true, true, false, true, nullptr, true);
		LastIssuedNavGoalCm = GoalCm;
	}
}

FP54TacticalAIAnimState AP54TacticalAICharacter::GetAnimStateSnapshot() const
{
	FP54TacticalAIAnimState Snap;
	Snap.SuppressionLevel01 = FMath::Clamp(SuppressionLevel / 100.0f, 0.0f, 1.0f);
	Snap.FlinchAlpha = FlinchAlpha;
	Snap.CurrentAimSpreadDeg = CurrentAimSpreadDeg;
	Snap.AwarenessAlpha = LocalPerceptionMemory.Awareness;
	Snap.bHasDirectLOS = LocalPerceptionMemory.HasDirectLOS;
	Snap.bIsPinnedDucking = IsPinnedBySuppression() || (CurrentAgentState == EP54AIAgentState::PinnedDucking);
	Snap.bIsEvadingExplosive = (CurrentAgentState == EP54AIAgentState::EvadingGrenade);
	Snap.bIsYieldingPlayerBarrel = (CurrentAgentState == EP54AIAgentState::YieldingPlayerBarrel);
	Snap.bIsYieldingDoorway = (CurrentAgentState == EP54AIAgentState::YieldingDoorway);
	Snap.bIsRagdollDead = bIsRagdollActive;
	Snap.Stance = CurrentStance;
	Snap.SquadRole = CurrentRole;
	Snap.AgentState = CurrentAgentState;
	Snap.ReservedCoverId = ReservedCoverId;
	return Snap;
}
