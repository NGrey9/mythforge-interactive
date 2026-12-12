#pragma once

// =============================================================================
// Project: 54 — Thin Unreal Engine 5 StateTree, EQS & AIController Adapters
// =============================================================================
// Bridges pure C++20 `src/ai/core/TacticalAIKernel.h` to UE5 AIController,
// Recast NavMesh, StateTree, EQS, src/gameplay/ combat event delegates, and
// FMOD Studio + Steam Audio 3D tactical voice telegraphs.
//
// ZERO heavy simulation math lives in this file — all tactical perception,
// EQS cover scoring, Fire-and-Maneuver, suppression, grenade evasion, and
// friendly barrel/doorway etiquette execute inside Project54::AI::TacticalAIKernel.
// =============================================================================

#include "../core/TacticalAIKernel.h"

#include "CoreMinimal.h"
#include "AIController.h"
#include "Components/StateTreeAIComponent.h"
#include "EnvironmentQuery/EnvQueryTest.h"
#include "Perception/AIPerceptionComponent.h"
#include "Perception/AISenseConfig_Hearing.h"
#include "Perception/AISenseConfig_Sight.h"
#include "StateTreeEvaluatorBase.h"
#include "StateTreeTaskBase.h"
#include "Subsystems/WorldSubsystem.h"
#include "HillA1StateTreeAdapters.generated.h"

namespace Project54::AI::UE5Bridge
{
    // Both UE5 and TacticalAIKernel operate in centimeters (cm), Z-Up, 0 deg = +X.
    inline Vec3 ToKernelVec(const FVector& InVec) noexcept
    {
        return Vec3{
            static_cast<float>(InVec.X),
            static_cast<float>(InVec.Y),
            static_cast<float>(InVec.Z)
        };
    }

    inline FVector ToUnrealVec(const Vec3& InVec) noexcept
    {
        return FVector(InVec.X, InVec.Y, InVec.Z);
    }

    inline std::string ToStdString(const FString& InStr)
    {
        return std::string(TCHAR_TO_UTF8(*InStr));
    }

    inline FString ToFString(const std::string& InStr)
    {
        return FString(UTF8_TO_TCHAR(InStr.c_str()));
    }
} // namespace Project54::AI::UE5Bridge

// Broadcast to Spatial Audio (FMOD + Steam Audio) & Accessibility Subtitles
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
    FP54OnAICalloutTriggered,
    const FString&, SpeakerId,
    const FString&, TelegraphId,
    const FString&, AudioLocId,
    FVector, WorldPos,
    bool, bIsCriticalTelegraph);

// =============================================================================
// 1. World Subsystem: Owns Hill A1 Cover Graph, Blackboards & Gameplay Hooks
// =============================================================================
UCLASS()
class PROJECT54_API UP54TacticalSquadSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override
    {
        RETURN_QUICK_DECLARE_CYCLE_STAT(UP54TacticalSquadSubsystem, STATGROUP_Tickables);
    }

    // Loads design/levels/blockout-coordinates.json (COV_01..COV_36 + Doorways + EV100 Zones)
    // and design/gunplay/data/weapons-1954-hill-a1.json at map startup.
    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
    bool LoadHillA1ContractsFromJson(const FString& BlockoutJsonPath, const FString& WeaponsJsonPath);

    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Setup")
    void SetActiveEncounterAct(int32 InActIndex) { ActiveActIndex = FMath::Clamp(InActIndex, 1, 4); }

    // -------------------------------------------------------------------------
    // Upstream Gameplay Delegates (Bound to src/gameplay/ Combat Events)
    // -------------------------------------------------------------------------
    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
    void HandleWeaponFired(
        FName WeaponId,
        FVector MuzzleLoc,
        FVector MuzzleDir,
        float LoudnessDb,
        bool bIsIndoor);

    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
    void HandleBulletWhizNear(
        const FString& TargetAgentId,
        FName WeaponId,
        float PassDistanceCm);

    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
    void HandleGrenadeLanded(
        int32 GrenadeId,
        FVector Origin,
        bool bThrownByVietMinh,
        float FuseRemainingSec = 3.5f);

    UFUNCTION(BlueprintCallable, Category = "Project54|AI|Events")
    void UpdatePlayerMuzzleState(
        FVector PlayerLoc,
        FVector AimForward,
        FVector Velocity,
        uint8 StanceIndex,
        bool bIsFiringThisTick,
        FName ActiveWeaponId);

    // -------------------------------------------------------------------------
    // Agent Registration & State Queries for StateTree / AIController
    // -------------------------------------------------------------------------
    void RegisterAgent(const Project54::AI::TacticalAgent& InitialAgent);
    void UnregisterAgent(const FString& AgentId);
    const Project54::AI::TacticalAgent* FindAgentState(const FString& AgentId) const;
    void SyncAgentTransformFromPawn(const FString& AgentId, FVector WorldLoc, float YawDeg, bool bIsAlive);

    const Project54::AI::TacticalWorld& GetWorldData() const noexcept { return TacticalWorld; }
    const Project54::AI::SquadBlackboard& GetEnemyBlackboard() const noexcept { return EnemyBlackboard; }
    const Project54::AI::SquadBlackboard& GetAlliedBlackboard() const noexcept { return AlliedBlackboard; }
    const Project54::AI::PlayerMuzzleState& GetPlayerMuzzleState() const noexcept { return PlayerState; }

    UPROPERTY(BlueprintAssignable, Category = "Project54|AI|AudioTelegraphs")
    FP54OnAICalloutTriggered OnAICalloutTriggered;

private:
    void FlushPendingCallouts();

    int32 ActiveActIndex = 1;
    float ElapsedSimSec = 0.0f;

    Project54::AI::TacticalWorld TacticalWorld;
    Project54::AI::SquadBlackboard EnemyBlackboard;
    Project54::AI::SquadBlackboard AlliedBlackboard;
    Project54::AI::PlayerMuzzleState PlayerState;

    std::vector<Project54::AI::TacticalAgent> EnemyAgents;
    std::vector<Project54::AI::TacticalAgent> AlliedAgents;
    std::unordered_map<std::string, Project54::AI::WeaponAIProfile> WeaponProfiles;
    std::vector<Project54::AI::CalloutEvent> PendingCallouts;
};

// =============================================================================
// 2. Thin UE5 AIController (Recast NavMesh 34cm Radius + StateTree + Perception)
// =============================================================================
UCLASS()
class PROJECT54_API AP54TacticalAIController : public AAIController
{
    GENERATED_BODY()

public:
    AP54TacticalAIController();

    // Locked to design/levels/spatial-metrics.md Recast NavMesh metrics
    static constexpr float kNavAgentRadiusCm = 34.0f;
    static constexpr float kNavAgentHeightCm = 180.0f;
    static constexpr float kNavMaxStepHeightCm = 46.0f; // Seamless 45cm firing step mount
    static constexpr float kNavMaxSlopeDeg = 28.0f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Identity")
    FString AgentId = TEXT("FR-01");

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|AI|Identity")
    bool bIsAlliedVietMinh = false;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Project54|AI|Components")
    TObjectPtr<UStateTreeAIComponent> StateTreeComponent = nullptr;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Project54|AI|Components")
    TObjectPtr<UAIPerceptionComponent> TacticalPerception = nullptr;

    UPROPERTY(Transient)
    TObjectPtr<UAISenseConfig_Sight> SightConfig = nullptr;

    UPROPERTY(Transient)
    TObjectPtr<UAISenseConfig_Hearing> HearingConfig = nullptr;

    UFUNCTION(BlueprintPure, Category = "Project54|AI|Combat")
    float GetCurrentAimSpreadDeg() const;

    UFUNCTION(BlueprintPure, Category = "Project54|AI|Combat")
    bool IsSuppressedPinned() const;

    UFUNCTION(BlueprintPure, Category = "Project54|AI|Combat")
    FVector GetCurrentMoveGoal() const;

protected:
    virtual void OnPossess(APawn* InPawn) override;
    virtual void OnUnPossess() override;
    virtual void Tick(float DeltaSeconds) override;
};

// =============================================================================
// 3. UE5 StateTree Evaluator & Task Adapters (Data-Driven Execution)
// =============================================================================
USTRUCT()
struct PROJECT54_API FP54StateTreeSquadEvalInstanceData
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, Category = "Output")
    FVector MoveGoalLocation = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, Category = "Output")
    FVector SuppressTargetLKP = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, Category = "Output")
    float SuppressionLevel = 0.0f;

    UPROPERTY(EditAnywhere, Category = "Output")
    float CurrentAimSpreadDeg = 3.5f;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bHasDirectLOS = false;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bIsSuppressorRole = false;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bIsFlankerRole = false;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bMustEvadeGrenade = false;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bMustYieldPlayerBarrelOrDoorway = false;
};

USTRUCT(meta = (DisplayName = "P54 Squad Kernel Evaluator"))
struct PROJECT54_API FP54StateTreeSquadEvaluator : public FStateTreeEvaluatorCommonBase
{
    GENERATED_BODY()

    using FInstanceDataType = FP54StateTreeSquadEvalInstanceData;

    virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
    virtual void Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

USTRUCT()
struct PROJECT54_API FP54StateTreeMoveToCoverInstanceData
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, Category = "Input")
    FVector TargetCoverLocation = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, Category = "Parameter")
    float AcceptanceRadiusCm = 24.0f;

    UPROPERTY(EditAnywhere, Category = "Parameter")
    bool bSprintFlankBound = false;
};

USTRUCT(meta = (DisplayName = "P54 Fire-and-Maneuver Cover Bound"))
struct PROJECT54_API FP54StateTreeFireAndManeuverTask : public FStateTreeTaskCommonBase
{
    GENERATED_BODY()

    using FInstanceDataType = FP54StateTreeMoveToCoverInstanceData;

    virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
    virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
    virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

USTRUCT()
struct PROJECT54_API FP54StateTreeGrenadeEvadeInstanceData
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, Category = "Input")
    FVector EscapeLocation = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, Category = "Output")
    bool bDiveProneForBlast = false;
};

USTRUCT(meta = (DisplayName = "P54 OF-37 Grenade Evasion (0.35s Delay)"))
struct PROJECT54_API FP54StateTreeGrenadeEvadeTask : public FStateTreeTaskCommonBase
{
    GENERATED_BODY()

    using FInstanceDataType = FP54StateTreeGrenadeEvadeInstanceData;

    virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
    virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
    virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

// =============================================================================
// 4. UE5 EQS Custom Tests (Exact Formula + Friendly Barrel/Doorway Avoidance)
// =============================================================================
UCLASS(meta = (DisplayName = "P54 EQS: Tactical Cover Score"))
class PROJECT54_API UEnvQueryTest_P54TacticalCover : public UEnvQueryTest
{
    GENERATED_BODY()

public:
    UEnvQueryTest_P54TacticalCover()
    {
        Cost = EEnvTestCost::Medium;
        ValidItemType = UEnvQueryItemType_VectorBase::StaticClass();
        SetWorkOnFloatValues(true);
    }

    // Delegates directly to Project54::AI::EQSCoverScorer::ScoreCoverNode
    // Formula: 0.40*LOSBlock + 0.25*OptRange + 0.20*FlankGain - 0.15*Dist - 0.50*Exposed
    virtual void RunTest(FEnvQueryInstance& QueryInstance) const override;
};

UCLASS(meta = (DisplayName = "P54 EQS: Avoid Player Barrel & Doorways (-1000)"))
class PROJECT54_API UEnvQueryTest_P54AvoidPlayerBarrel : public UEnvQueryTest
{
    GENERATED_BODY()

public:
    UEnvQueryTest_P54AvoidPlayerBarrel()
    {
        Cost = EEnvTestCost::Low;
        ValidItemType = UEnvQueryItemType_VectorBase::StaticClass();
        SetWorkOnFloatValues(true);
    }

    UPROPERTY(EditDefaultsOnly, Category = "Project54|FriendlyEtiquette")
    float PlayerConeHalfAngleDeg = Project54::AI::TacticalAIConstants::PlayerMuzzleConeHalfAngleDeg; // 18 deg

    UPROPERTY(EditDefaultsOnly, Category = "Project54|FriendlyEtiquette")
    float PlayerConeRangeCm = Project54::AI::TacticalAIConstants::PlayerMuzzleConeRangeCm; // 400 cm

    UPROPERTY(EditDefaultsOnly, Category = "Project54|FriendlyEtiquette")
    float DoorwayExclusionCm = Project54::AI::TacticalAIConstants::DoorwayHoldExclusionCm; // 180 cm

    UPROPERTY(EditDefaultsOnly, Category = "Project54|FriendlyEtiquette")
    float ViolationPenalty = Project54::AI::TacticalAIConstants::PenaltyAvoidPlayerBarrel; // -1000.0

    // Evaluates FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone & IsPointNearDoorwayHoldZone
    virtual void RunTest(FEnvQueryInstance& QueryInstance) const override;
};
