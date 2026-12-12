// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GenericTeamAgentInterface.h"
#include "AI/P54SquadCoordinatorSubsystem.h"

#include "P54TacticalAICharacter.generated.h"

// =============================================================================
// Thread-Safe AnimBP & Control Rig Snapshot (Zero UObject logic in AnimGraph)
// =============================================================================

USTRUCT(BlueprintType)
struct PROJECT54_API FP54TacticalAIAnimState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	float SuppressionLevel01 = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	float FlinchAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	float CurrentAimSpreadDeg = 3.5f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	float AwarenessAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bHasDirectLOS = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bIsPinnedDucking = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bIsEvadingExplosive = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bIsYieldingPlayerBarrel = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bIsYieldingDoorway = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	bool bIsRagdollDead = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	EP54AIStance Stance = EP54AIStance::Standing;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	EP54AISquadRole SquadRole = EP54AISquadRole::Unassigned;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	EP54AIAgentState AgentState = EP54AIAgentState::IdleHold;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|Anim")
	FString ReservedCoverId;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
	FP54OnTacticalAIDeath,
	const FString&, AgentId,
	FName, HitBoneName,
	FVector, DeathLocationCm,
	FVector, DeathImpulse);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FP54OnSuppressionStateChanged,
	const FString&, AgentId,
	float, SuppressionLevel,
	bool, bIsPinnedDucking);

// =============================================================================
// UE5.5 Tactical Squad & Enemy AI Character
// - Humanized Non-Aimbot Perception Cone (55 deg Focus / 120 deg Peripheral)
// - Calibrated Human Reaction Delay (280-450 ms focus, scaled by EV100/Stance)
// - Suppression Crouch & Procedural Flinch (>= 60 Pinned Ducking)
// - Friendly Line-of-Fire Awareness (+/-18 deg / 400 cm Barrel & 110cm Doors)
// - Physics-Driven Chaos Ragdoll Handoff on Lethal Ballistic/Explosive Hit
// =============================================================================

UCLASS()
class PROJECT54_API AP54TacticalAICharacter
	: public ACharacter
	, public IGenericTeamAgentInterface
{
	GENERATED_BODY()

public:
	AP54TacticalAICharacter();

	// Locked Spatial Metrics (design/levels/spatial-metrics.md & hanoi-1946-blockout.json)
	static constexpr float kCapsuleRadiusCm = 34.0f;
	static constexpr float kStandingHalfHeightCm = 90.0f;   // 180 cm total
	static constexpr float kCrouchedHalfHeightCm = 59.0f;   // 118 cm total
	static constexpr float kMaxNavStepHeightCm = 46.0f;     // Seamless 45 cm firing step & 35 cm stairs
	static constexpr float kMaxWalkableSlopeDeg = 28.0f;

	// AActor / ACharacter overrides
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaTime) override;
	virtual float TakeDamage(
		float DamageAmount,
		struct FDamageEvent const& DamageEvent,
		class AController* EventInstigator,
		AActor* DamageCauser) override;

	// IGenericTeamAgentInterface overrides
	virtual FGenericTeamId GetGenericTeamId() const override { return TeamId; }
	virtual void SetGenericTeamId(const FGenericTeamId& InTeamId) override { TeamId = InTeamId; }

	// -------------------------------------------------------------------------
	// Humanized Non-Aimbot Perception (280-450 ms Delay, Zero Wallhack)
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Perception")
	bool EvaluateHumanizedPerception(
		AActor* TargetActor,
		EP54AIStance TargetStance,
		bool bTargetFiringMuzzleFlash,
		float DeltaTime,
		float CurrentWorldTimeSec);

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Perception")
	float ComputeFocusReactionDelaySec(float DistanceCm, float TargetEV100, bool bIsDarkInterior, EP54AIStance TargetStance) const;

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Combat")
	FVector ComputeHumanizedShotDirection(
		const FVector& MuzzleLocationCm,
		const FVector& DesiredTargetCm,
		float CurrentWorldTimeSec);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Combat")
	void RecordWeaponShotFired(float CurrentWorldTimeSec);

	// -------------------------------------------------------------------------
	// Suppression Crouch / Procedural Flinch & Friendly Line-of-Fire Etiquette
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Suppression")
	void ApplySuppressionImpulse(float SuppressionDelta, const FVector& ShotPassLocationCm);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|FriendlyEtiquette")
	bool CheckFriendlyLineOfFireYield(float DeltaTime);

	// -------------------------------------------------------------------------
	// Lethal Hit & Chaos Ragdoll Physics Handoff
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Combat")
	void ApplyBallisticHit(
		float DamageAmount,
		const FVector& HitLocationWorld,
		const FVector& ShotDirection,
		FName HitBoneName,
		float ImpulseMagnitude,
		bool bIsExplosiveBlast = false);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Ragdoll")
	void TriggerChaosRagdollHandoff(
		const FVector& HitLocationWorld,
		const FVector& ImpulseVector,
		FName HitBoneName,
		bool bIsRadialExplosiveBlast = false);

	// -------------------------------------------------------------------------
	// Coordinator Directive Synchronization (Called by UP54SquadCoordinatorSubsystem)
	// -------------------------------------------------------------------------
	void ApplyCoordinatorDirective(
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
		const FVector& KernelLKP);

	// -------------------------------------------------------------------------
	// Blueprint Pure Getters
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintPure, Category = "Project54|AI|Identity")
	FString GetAgentId() const { return AgentId; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Identity")
	EP54AIFaction GetFaction() const { return Faction; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Identity")
	EP54AIArchetype GetArchetype() const { return Archetype; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Identity")
	FName GetAssignedWeaponId() const { return AssignedWeaponId; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Vitals")
	bool IsAliveCombatant() const { return bIsAlive && !bIsRagdollActive; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Vitals")
	float GetHealthPercent() const { return (MaxHealth > 0.0f) ? FMath::Clamp(CurrentHealth / MaxHealth, 0.0f, 1.0f) : 0.0f; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Suppression")
	bool IsPinnedBySuppression() const { return SuppressionLevel >= SuppressionDuckThreshold; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Suppression")
	float GetSuppressionLevel() const { return SuppressionLevel; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|FriendlyEtiquette")
	bool IsInPlayerLineOfFire() const { return bCurrentlyInPlayerMuzzleCone; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|FriendlyEtiquette")
	bool IsYieldingFriendlyEtiquette() const
	{
		return CurrentAgentState == EP54AIAgentState::YieldingPlayerBarrel ||
		       CurrentAgentState == EP54AIAgentState::YieldingDoorway;
	}

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Perception")
	float GetLastComputedReactionDelaySec() const { return LastComputedReactionDelaySec; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Combat")
	float GetCurrentAimSpreadDeg() const { return CurrentAimSpreadDeg; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Combat")
	FVector GetLastKnownThreatLocation() const { return LastKnownThreatLocationCm; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Cover")
	FString GetReservedCoverId() const { return ReservedCoverId; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Cover")
	FVector GetCurrentMoveGoal() const { return CurrentMoveGoalCm; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Anim")
	FP54TacticalAIAnimState GetAnimStateSnapshot() const;

	// -------------------------------------------------------------------------
	// Configuration Properties
	// -------------------------------------------------------------------------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|AI|Identity")
	FString AgentId = TEXT("FR-01");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|AI|Identity")
	EP54AIFaction Faction = EP54AIFaction::FrenchUnion_CEFEO;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|AI|Identity")
	EP54AIArchetype Archetype = EP54AIArchetype::FR_01_TrenchRifleman;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|AI|Identity")
	FName AssignedWeaponId = FName(TEXT("WPN_MAS36"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Identity")
	bool bAutoRegisterWithCoordinator = true;

	// Humanized Non-Aimbot Perception Parameters (280-450 ms reaction delay)
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception", meta = (ClampMin = "10.0", ClampMax = "60.0"))
	float FocusConeHalfAngleDeg = 27.5f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception", meta = (ClampMin = "30.0", ClampMax = "90.0"))
	float PeripheralConeHalfAngleDeg = 60.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception", meta = (ClampMin = "0.28", ClampMax = "0.45"))
	float ReactionDelayMinSec = 0.28f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception", meta = (ClampMin = "0.28", ClampMax = "0.60"))
	float ReactionDelayMaxSec = 0.45f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception")
	float PeripheralReactionMinSec = 0.70f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception")
	float PeripheralReactionMaxSec = 1.20f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Perception")
	float MaxVisualRangeCm = 4500.0f;

	// Suppression & Flinch Parameters
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float SuppressionDuckThreshold = 60.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float SuppressionRecoverThreshold = 35.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float SuppressionDecayPerSec = 15.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float FlinchDurationSec = 0.35f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float BaseMoveSpeedCmPerSec = 360.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Suppression")
	float SprintMoveSpeedCmPerSec = 520.0f;

	// Friendly Line-of-Fire Etiquette Parameters (+/-18 deg, 400 cm)
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|FriendlyEtiquette")
	float PlayerMuzzleConeHalfAngleDeg = 18.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|FriendlyEtiquette")
	float PlayerMuzzleConeRangeCm = 400.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|FriendlyEtiquette")
	float MaxAllowedConeExposureSec = 0.50f;

	// Vitals & Chaos Ragdoll Parameters
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	float MaxHealth = 100.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	float BallisticRagdollImpulseScale = 3800.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	float ExplosiveRagdollImpulseScale = 8500.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	float MaxRagdollImpulseMagnitude = 12000.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	FName RagdollCollisionProfile = FName(TEXT("Ragdoll"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Ragdoll")
	FName DefaultRagdollImpulseBone = FName(TEXT("pelvis"));

	// Delegates
	UPROPERTY(BlueprintAssignable, Category = "Project54|AI|Events")
	FP54OnTacticalAIDeath OnTacticalAIDeath;

	UPROPERTY(BlueprintAssignable, Category = "Project54|AI|Events")
	FP54OnSuppressionStateChanged OnSuppressionStateChanged;

private:
	void ApplyStanceToMovementComponent(EP54AIStance DesiredStance, bool bShouldSprint);
	void IssueNavMoveIfNeeded(const FVector& GoalCm, float AcceptanceRadiusCm);
	FVector GetEyeWorldLocation() const;

	FGenericTeamId TeamId = FGenericTeamId(2);
	float CurrentHealth = 100.0f;
	bool bIsAlive = true;
	bool bIsRagdollActive = false;

	// Live Perception & Aim State (backed by pure C++20 kernel memory struct)
	Project54::AI::TargetMemory LocalPerceptionMemory;
	float LastComputedReactionDelaySec = 0.34f;
	float CurrentAimSpreadDeg = Project54::AI::TacticalAIConstants::InitialAcquisitionSpreadDeg;
	FVector LastKnownThreatLocationCm = FVector::ZeroVector;
	FRandomStream SpreadRng;

	// Suppression & Flinch Runtime State
	float SuppressionLevel = 0.0f;
	float FlinchRemainingSec = 0.0f;
	float FlinchAlpha = 0.0f;

	// Squad Coordination & Friendly Etiquette Runtime State
	EP54AISquadRole CurrentRole = EP54AISquadRole::Unassigned;
	EP54AIAgentState CurrentAgentState = EP54AIAgentState::IdleHold;
	EP54AIStance CurrentStance = EP54AIStance::Standing;
	FString ReservedCoverId;
	FVector CurrentMoveGoalCm = FVector::ZeroVector;
	FVector LastIssuedNavGoalCm = FVector::ZeroVector;
	bool bHasActiveMoveGoal = false;
	bool bCurrentlyInPlayerMuzzleCone = false;
	float ContinuousPlayerConeSec = 0.0f;
};
