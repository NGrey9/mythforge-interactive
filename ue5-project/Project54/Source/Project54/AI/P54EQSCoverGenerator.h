// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "EnvironmentQuery/EnvQueryGenerator.h"
#include "EnvironmentQuery/EnvQueryTest.h"
#include "AI/P54SquadCoordinatorSubsystem.h"

#include "P54EQSCoverGenerator.generated.h"

class AP54TacticalAICharacter;
class UEnvQueryContext;

UENUM(BlueprintType)
enum class EP54EQSTheaterFilter : uint8
{
	ActiveCoordinatorTheater = 0 UMETA(DisplayName = "Match Active Coordinator Theater"),
	HillA1_1954              = 1 UMETA(DisplayName = "Hill A1 1954 (blockout-coordinates.json - 36 Nodes)"),
	Hanoi_1946               = 2 UMETA(DisplayName = "Hanoi 1946 CQB (hanoi-1946-blockout.json - 24 Nodes)"),
	DualTheaterCombined      = 3 UMETA(DisplayName = "Dual Theater Combined (60 Nodes)")
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54EQSCoverNodeRecord
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString CoverId;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	EP54TheaterId TheaterId = EP54TheaterId::HillA1_1954;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FVector LocationCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	float FacingDeg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString HeightType = TEXT("low_110cm");

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	bool bCanLeanLeft = true;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	bool bCanLeanRight = true;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	int32 ActIndex = 1;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString Sector;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString ZoneId;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|AI|EQS")
	FString RequiredBreachWallId;
};

// =============================================================================
// UE5.5 EQS Generator: Grounded Tactical Cover Nodes (Hill A1 + Hanoi 1946)
// Loads grounded cover_nodes from blockout-coordinates.json & hanoi-1946-blockout.json,
// gates Hanoi 1946 nodes behind dynamic NH_Breach_* unlocks, and projects cleanly
// onto Recast NavMesh (AgentRadius=34cm, MaxStepHeight=46cm).
// =============================================================================

UCLASS(meta = (DisplayName = "P54 Grounded Tactical Cover Nodes (Hill A1 + Hanoi 1946)"))
class PROJECT54_API UP54EQSCoverGenerator : public UEnvQueryGenerator
{
	GENERATED_BODY()

public:
	UP54EQSCoverGenerator();

	// UEnvQueryGenerator overrides
	virtual void GenerateItems(FEnvQueryInstance& QueryInstance) const override;
	virtual FText GetDescriptionTitle() const override;
	virtual FText GetDescriptionDetails() const override;

	// Direct JSON loading helpers for both Hill A1 1954 & Hanoi 1946 CQB contracts
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|EQS")
	static bool LoadCoverNodesFromBlockoutJson(
		const FString& BlockoutJsonPath,
		EP54TheaterId TheaterId,
		TArray<FP54EQSCoverNodeRecord>& OutNodes);

	UFUNCTION(BlueprintCallable, Category = "Project54|AI|EQS")
	bool LoadDualTheaterCoverNodes(TArray<FP54EQSCoverNodeRecord>& OutNodes) const;

	// Scores a candidate cover node for flank angle, exposure, distance & suppression safety
	UFUNCTION(BlueprintCallable, Category = "Project54|AI|EQS")
	FP54CoverScoreResult ScoreCandidateCoverNode(
		const FP54EQSCoverNodeRecord& Candidate,
		const AP54TacticalAICharacter* Querier,
		const FVector& ThreatLocationCm,
		const UP54SquadCoordinatorSubsystem* Coordinator) const;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	TSubclassOf<UEnvQueryContext> SearchCenter;

	UPROPERTY(EditDefaultsOnly, Category = "Generator", meta = (ClampMin = "300.0", ClampMax = "12000.0"))
	float SearchRadiusCm = 3200.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	EP54EQSTheaterFilter TheaterFilter = EP54EQSTheaterFilter::ActiveCoordinatorTheater;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	FString HillA1BlockoutJsonPath = TEXT("design/levels/blockout-coordinates.json");

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	FString Hanoi1946BlockoutJsonPath = TEXT("design/levels/hanoi-1946-blockout.json");

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	int32 ActFilterOverride = 0;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	bool bProjectToRecastNavMesh = true;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	FVector NavProjectionExtentCm = FVector(60.0, 60.0, 48.0);

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	bool bRespectHanoiBreachLocks = true;

	UPROPERTY(EditDefaultsOnly, Category = "Generator")
	bool bExcludeReservedBySquadmates = true;

private:
	static FString ResolveJsonPath(const FString& RelativeOrAbsolutePath);
	static FString InferRequiredHanoiBreachWall(const FString& CoverId);
	void GatherCandidateNodes(
		const UP54SquadCoordinatorSubsystem* Coordinator,
		TArray<FP54EQSCoverNodeRecord>& OutNodes) const;

	mutable TArray<FP54EQSCoverNodeRecord> CachedHillA1Nodes;
	mutable TArray<FP54EQSCoverNodeRecord> CachedHanoiNodes;
	mutable bool bDiskCacheInitialized = false;
};

// =============================================================================
// UE5.5 EQS Test: Exact Project: 54 Tactical Cover Scoring Formula
// Evaluates Flank Angle, Threat Exposure, Distance, Suppression Safety,
// Dynamic Breach Flank Bonus, Exclusive Reservations & Friendly Barrel Etiquette.
// =============================================================================

UCLASS(meta = (DisplayName = "P54 EQS: Flank, Exposure, Distance & Suppression Safety"))
class PROJECT54_API UP54EQSTest_TacticalCoverScore : public UEnvQueryTest
{
	GENERATED_BODY()

public:
	UP54EQSTest_TacticalCoverScore();

	virtual void RunTest(FEnvQueryInstance& QueryInstance) const override;
	virtual FText GetDescriptionTitle() const override;
	virtual FText GetDescriptionDetails() const override;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightBlocksThreatLOS = Project54::AI::TacticalAIConstants::WeightBlocksThreatLOS;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightOptimalWeaponRange = Project54::AI::TacticalAIConstants::WeightOptimalWeaponRange;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightFlankAngleGain = Project54::AI::TacticalAIConstants::WeightFlankAngleGain;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightDistancePenalty = Project54::AI::TacticalAIConstants::WeightDistancePenalty;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightExposedToFlank = Project54::AI::TacticalAIConstants::WeightExposedToFlank;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightSuppressionSafety = Project54::AI::TacticalAIConstants::WeightSuppressionSafetyBonus;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Weights")
	float WeightBreachFlankBonus = Project54::AI::TacticalAIConstants::WeightBreachFlankBonus;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|EQS|Scoring")
	bool bUseLiveWorldVisibilityTrace = true;
};
