// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AI/TacticalAIKernel.h"

#include "P54SquadCoordinatorSubsystem.generated.h"

class AP54TacticalAICharacter;

// =============================================================================
// Blueprint-Exposed Tactical AI Domain Enums & Data Contracts
// =============================================================================

UENUM(BlueprintType)
enum class EP54TheaterId : uint8
{
	HillA1_1954 = 0 UMETA(DisplayName = "Hill A1 (Eliane 2, May 1954)"),
	Hanoi_1946  = 1 UMETA(DisplayName = "Hanoi Colonial Street & Wall-Breach CQB (Dec 1946)")
};

UENUM(BlueprintType)
enum class EP54AIFaction : uint8
{
	VietMinh_PAVN     = 0 UMETA(DisplayName = "Viet Minh / PAVN Allied Squad"),
	FrenchUnion_CEFEO = 1 UMETA(DisplayName = "French Union / CEFEO Defenders")
};

UENUM(BlueprintType)
enum class EP54AIArchetype : uint8
{
	SQ_Leader             = 0 UMETA(DisplayName = "Allied Squad Leader (PPSh-41 / Sten)"),
	SQ_Sapper             = 1 UMETA(DisplayName = "Allied Sapper (MAT-49 / Bom ba cang)"),
	SQ_Support            = 2 UMETA(DisplayName = "Allied Support Rifleman (Mosin M44)"),
	FR_01_TrenchRifleman  = 3 UMETA(DisplayName = "CEFEO Rifleman (MAS-36)"),
	FR_02_TrenchSweeper   = 4 UMETA(DisplayName = "CEFEO CQB Sweeper (MAT-49 / OF-37)"),
	FR_03_BunkerSuppressor = 5 UMETA(DisplayName = "CEFEO Suppressor (MAT-49 / FM 24-29)"),
	FR_04_GarrisonNCO     = 6 UMETA(DisplayName = "CEFEO Garrison NCO (MAT-49 / Flare)")
};

UENUM(BlueprintType)
enum class EP54AISquadRole : uint8
{
	Unassigned     = 0,
	Suppressor     = 1,
	Flanker        = 2,
	PointEscort    = 3,
	Overwatch      = 4,
	EvadingGrenade = 5
};

UENUM(BlueprintType)
enum class EP54AIAgentState : uint8
{
	IdleHold             = 0,
	MovingToCover        = 1,
	InCoverPeeking       = 2,
	SuppressingLKP       = 3,
	FlankingBound        = 4,
	PinnedDucking        = 5,
	EvadingGrenade       = 6,
	Reloading            = 7,
	YieldingPlayerBarrel = 8,
	YieldingDoorway      = 9
};

UENUM(BlueprintType)
enum class EP54AIStance : uint8
{
	Standing  = 0,
	Crouching = 1,
	Prone     = 2
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54CoverScoreResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString CoverId;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FVector CoverLocation = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float FacingDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float BlocksThreatLOS = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float OptimalWeaponRange = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float FlankAngleGain = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float DistancePenalty = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float ExposedToFlank = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float SuppressionSafetyBonus = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float BreachFlankBonus = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float FlankAngleDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float TotalScore = -10000.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	bool bValid = false;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54WallBreachRecord
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|HanoiBreach")
	FName BreachWallId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|HanoiBreach")
	FVector WorldCenterCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|HanoiBreach")
	float BreachWidthCm = 125.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|HanoiBreach")
	float BreachedAtWorldSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|HanoiBreach")
	bool bNavMeshDirtyIssued = false;
};

// =============================================================================
// Multicast Delegates (Spatial Audio / FMOD + Steam Audio + Mission Scripting)
// =============================================================================

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
	FP54OnSquadCalloutTriggered,
	const FString&, SpeakerId,
	const FString&, TelegraphId,
	const FString&, AudioLocId,
	FVector, WorldPos,
	bool, bIsCriticalTelegraph);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FP54OnWallBreachNavOpened,
	FName, BreachWallId,
	FVector, BreachCenterCm,
	float, BreachWidthCm);

// =============================================================================
// UE5.5 World Subsystem: Fire-and-Maneuver, Exclusive Cover Locking,
// Grenade / Bom Ba Cang Scatter & Hanoi 1946 Wall-Breach NavMesh Flanking
// =============================================================================

UCLASS()
class PROJECT54_API UP54SquadCoordinatorSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	// UTickableWorldSubsystem overrides
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	// -------------------------------------------------------------------------
	// Theater JSON Contract Loading (Hill A1 1954 & Hanoi 1946 CQB)
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
	bool LoadTheaterFromJson(
		EP54TheaterId TheaterId,
		const FString& BlockoutJsonPath,
		const FString& WeaponsJsonPath);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
	bool LoadHillA1TheaterDefault();

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
	bool LoadHanoi1946TheaterDefault();

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
	void SetActiveEncounterAct(int32 InActIndex);

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Setup")
	EP54TheaterId GetActiveTheater() const { return ActiveTheater; }

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Setup")
	int32 GetLoadedCoverNodeCount() const { return static_cast<int32>(TacticalWorld.CoverNodes.size()); }

	// -------------------------------------------------------------------------
	// Combatant Registration & Exclusive Cover Slot Reservation Locking
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Squad")
	void RegisterCombatant(AP54TacticalAICharacter* Combatant);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Squad")
	void UnregisterCombatant(const FString& AgentId);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Cover")
	bool RequestCoverSlotReservation(
		const FString& AgentId,
		EP54AIFaction Faction,
		const FString& CoverId,
		bool bIsLifeSafetyEmergency = false);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Cover")
	void ReleaseCoverSlotForAgent(const FString& AgentId, EP54AIFaction Faction);

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Cover")
	bool IsCoverSlotAvailable(const FString& CoverId, const FString& RequestingAgentId, EP54AIFaction Faction) const;

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Cover")
	int32 GetDuplicateCoverReservationCount() const;

	// -------------------------------------------------------------------------
	// Combat Event Hooks (Gunfire, Bullet Whiz, Grenades, Bom Ba Cang, Player)
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
	void NotifyWeaponFired(
		FName WeaponId,
		FVector MuzzleLocationCm,
		FVector MuzzleDirection,
		float LoudnessDb,
		bool bIsIndoor);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
	void NotifyBulletWhizNear(
		const FString& TargetAgentId,
		FName IncomingWeaponId,
		float PassDistanceCm);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
	void NotifyGrenadeLanded(
		int32 GrenadeId,
		FVector OriginCm,
		bool bThrownByVietMinh,
		float FuseRemainingSec = 3.5f);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
	void NotifyBomBaCangCharge(
		int32 ChargeId,
		FVector SapperOriginCm,
		FVector ChargeDirection,
		FVector ArmoredCarTargetCm,
		float ApproachImpactSec = 1.8f);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
	void UpdatePlayerMuzzleState(
		FVector PlayerLocationCm,
		FVector AimForward,
		FVector PlayerVelocityCmPerSec,
		EP54AIStance PlayerStance,
		bool bIsFiringThisTick,
		FName ActiveWeaponId);

	// -------------------------------------------------------------------------
	// Dynamic Hanoi 1946 Wall-Breach (NH_Breach_* / SH_Breach_*) NavMesh Flank
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|HanoiBreach")
	bool NotifyWallBreached(
		FName BreachWallId,
		FVector BreachWorldPosCm,
		float BreachWidthCm = 125.0f);

	UFUNCTION(BlueprintPure, Category = "Project54|AI|HanoiBreach")
	bool IsWallBreached(FName BreachWallId) const;

	UFUNCTION(BlueprintPure, Category = "Project54|AI|HanoiBreach")
	TArray<FP54WallBreachRecord> GetActiveWallBreaches() const { return ActiveBreaches; }

	// -------------------------------------------------------------------------
	// Queries for P54TacticalAICharacter & P54EQSCoverGenerator
	// -------------------------------------------------------------------------
	UFUNCTION(BlueprintPure, Category = "Project54|AI|Perception")
	float SampleLightingEV100At(FVector WorldLocationCm, bool& bOutIsDarkInterior) const;

	UFUNCTION(BlueprintPure, Category = "Project54|AI|EQS")
	FP54CoverScoreResult EvaluateCoverNodeForAgent(
		const FString& AgentId,
		const FString& CoverId,
		FVector ThreatLocationCm) const;

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Squad")
	FVector GetSquadCentroid(EP54AIFaction Faction) const;

	UFUNCTION(BlueprintPure, Category = "Project54|AI|Squad")
	FVector GetPrimaryThreatLocation(EP54AIFaction QueryingFaction) const;

	// Native C++ kernel accessors (zero-copy for EQS / StateTree / Character)
	const Project54::AI::TacticalWorld& GetKernelWorld() const noexcept { return TacticalWorld; }
	const Project54::AI::SquadBlackboard& GetKernelBlackboard(EP54AIFaction Faction) const noexcept;
	const Project54::AI::PlayerMuzzleState& GetKernelPlayerState() const noexcept { return PlayerState; }
	const Project54::AI::TacticalAgent* FindKernelAgent(const FString& AgentId) const;
	Project54::AI::WeaponAIProfile ResolveWeaponProfile(FName WeaponId) const;

	// Conversion utilities (UE5 cm Z-Up <-> Kernel Vec3)
	static Project54::AI::Vec3 ToKernelVec(const FVector& InVec) noexcept;
	static FVector ToUnrealVec(const Project54::AI::Vec3& InVec) noexcept;
	static Project54::AI::EFaction ToKernelFaction(EP54AIFaction InFaction) noexcept;
	static Project54::AI::EArchetype ToKernelArchetype(EP54AIArchetype InArchetype) noexcept;
	static Project54::AI::EStance ToKernelStance(EP54AIStance InStance) noexcept;
	static EP54AISquadRole FromKernelRole(Project54::AI::ESquadRole InRole) noexcept;
	static EP54AIAgentState FromKernelState(Project54::AI::EAgentState InState) noexcept;
	static EP54AIStance FromKernelStance(Project54::AI::EStance InStance) noexcept;

	// Multicast Events
	UPROPERTY(BlueprintAssignable, Category = "Project54|AI|Events")
	FP54OnSquadCalloutTriggered OnSquadCalloutTriggered;

	UPROPERTY(BlueprintAssignable, Category = "Project54|AI|HanoiBreach")
	FP54OnWallBreachNavOpened OnWallBreachNavOpened;

private:
	FString ResolveContractFilePath(const FString& RelativeOrAbsolutePath) const;
	bool ParseBlockoutJson(const FString& JsonText, EP54TheaterId TheaterId);
	bool ParseWeaponsJson(const FString& JsonText);
	void SeedDefaultWeaponProfiles();
	void AssignHanoiBreachGatesToCovers();
	void SyncActorsIntoKernel();
	void PushKernelDecisionsToActors();
	void TriggerBreachFlankReevaluation(const FName BreachWallId, const FVector& BreachCenterCm);
	void FlushPendingCallouts();
	Project54::AI::TacticalAgent* FindMutableKernelAgent(const FString& AgentId);
	Project54::AI::SquadBlackboard& GetMutableBlackboard(EP54AIFaction Faction) noexcept;

	EP54TheaterId ActiveTheater = EP54TheaterId::HillA1_1954;
	int32 ActiveActIndex = 1;
	float ElapsedSimSec = 0.0f;
	float FixedStepAccumulatorSec = 0.0f;
	static constexpr float kFixedStepSec = 0.05f;

	Project54::AI::TacticalWorld TacticalWorld;
	Project54::AI::SquadBlackboard EnemyBlackboard;
	Project54::AI::SquadBlackboard AlliedBlackboard;
	Project54::AI::PlayerMuzzleState PlayerState;

	std::vector<Project54::AI::TacticalAgent> EnemyAgents;
	std::vector<Project54::AI::TacticalAgent> AlliedAgents;
	std::unordered_map<std::string, Project54::AI::WeaponAIProfile> WeaponProfiles;
	std::vector<Project54::AI::CalloutEvent> PendingCallouts;

	TMap<FString, TWeakObjectPtr<AP54TacticalAICharacter>> RegisteredPawns;
	TArray<FP54WallBreachRecord> ActiveBreaches;
};
