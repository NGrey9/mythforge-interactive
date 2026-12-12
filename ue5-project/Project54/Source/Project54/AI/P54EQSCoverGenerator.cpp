// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "AI/P54EQSCoverGenerator.h"

#include "AI/P54TacticalAICharacter.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "EnvironmentQuery/Contexts/EnvQueryContext_Querier.h"
#include "EnvironmentQuery/Items/EnvQueryItemType_Point.h"
#include "EnvironmentQuery/Items/EnvQueryItemType_VectorBase.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NavigationSystem.h"
#include "Project54.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#include <cmath>

namespace
{
	Project54::AI::ECoverHeightType ParseHeightTypeEnum(const FString& HeightTypeStr)
	{
		if (HeightTypeStr.Equals(TEXT("firing_step_110cm"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::FiringStep110cm;
		}
		if (HeightTypeStr.Equals(TEXT("high_corner"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::HighCorner;
		}
		if (HeightTypeStr.Equals(TEXT("bunker_slit_130cm"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::BunkerSlit130cm;
		}
		if (HeightTypeStr.Equals(TEXT("high_landmark_banyan"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::HighLandmarkBanyan;
		}
		if (HeightTypeStr.Equals(TEXT("window_sill_110cm"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::WindowSill110cm;
		}
		if (HeightTypeStr.Equals(TEXT("balcony_110cm"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::Balcony110cm;
		}
		if (HeightTypeStr.Equals(TEXT("breach_corner"), ESearchCase::IgnoreCase))
		{
			return Project54::AI::ECoverHeightType::BreachCorner;
		}
		return Project54::AI::ECoverHeightType::Low110cm;
	}

	FString HeightTypeToString(Project54::AI::ECoverHeightType Type)
	{
		switch (Type)
		{
		case Project54::AI::ECoverHeightType::FiringStep110cm:    return TEXT("firing_step_110cm");
		case Project54::AI::ECoverHeightType::HighCorner:         return TEXT("high_corner");
		case Project54::AI::ECoverHeightType::BunkerSlit130cm:    return TEXT("bunker_slit_130cm");
		case Project54::AI::ECoverHeightType::HighLandmarkBanyan: return TEXT("high_landmark_banyan");
		case Project54::AI::ECoverHeightType::WindowSill110cm:    return TEXT("window_sill_110cm");
		case Project54::AI::ECoverHeightType::Balcony110cm:       return TEXT("balcony_110cm");
		case Project54::AI::ECoverHeightType::BreachCorner:       return TEXT("breach_corner");
		case Project54::AI::ECoverHeightType::Low110cm:
		default:                                                  return TEXT("low_110cm");
		}
	}

	const Project54::AI::CoverNode* FindClosestKernelCoverNode(
		const Project54::AI::TacticalWorld& World,
		const FVector& QueryLocationCm,
		float MaxSnapDistCm = 85.0f)
	{
		const Project54::AI::CoverNode* BestNode = nullptr;
		float BestDistSq = MaxSnapDistCm * MaxSnapDistCm;
		const Project54::AI::Vec3 QueryVec = UP54SquadCoordinatorSubsystem::ToKernelVec(QueryLocationCm);

		for (const Project54::AI::CoverNode& Node : World.CoverNodes)
		{
			const float DistSq = (Node.Pos - QueryVec).LengthSq();
			if (DistSq <= BestDistSq)
			{
				BestDistSq = DistSq;
				BestNode = &Node;
			}
		}
		return BestNode;
	}
} // namespace

// =============================================================================
// UP54EQSCoverGenerator Implementation
// =============================================================================

UP54EQSCoverGenerator::UP54EQSCoverGenerator()
{
	ItemType = UEnvQueryItemType_Point::StaticClass();
	SearchCenter = UEnvQueryContext_Querier::StaticClass();
}

FText UP54EQSCoverGenerator::GetDescriptionTitle() const
{
	return NSLOCTEXT("Project54AI", "P54EQSCoverGenTitle", "P54 Grounded Tactical Cover Nodes (Hill A1 + Hanoi 1946)");
}

FText UP54EQSCoverGenerator::GetDescriptionDetails() const
{
	return FText::Format(
		NSLOCTEXT("Project54AI", "P54EQSCoverGenDesc", "Radius: {0} cm | NavProject: {1} | BreachGated: {2}"),
		FText::AsNumber(FMath::RoundToInt(SearchRadiusCm)),
		bProjectToRecastNavMesh ? NSLOCTEXT("Project54AI", "Yes", "Yes") : NSLOCTEXT("Project54AI", "No", "No"),
		bRespectHanoiBreachLocks ? NSLOCTEXT("Project54AI", "Yes", "Yes") : NSLOCTEXT("Project54AI", "No", "No"));
}

FString UP54EQSCoverGenerator::ResolveJsonPath(const FString& RelativeOrAbsolutePath)
{
	if (RelativeOrAbsolutePath.IsEmpty())
	{
		return FString();
	}

	if (FPaths::FileExists(RelativeOrAbsolutePath))
	{
		return FPaths::ConvertRelativePathToFull(RelativeOrAbsolutePath);
	}

	const TArray<FString> CandidateRoots = {
		FPaths::ProjectContentDir(),
		FPaths::ProjectDir(),
		FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT("..")),
		FPaths::Combine(FPaths::ProjectDir(), TEXT(".."))
	};

	for (const FString& Root : CandidateRoots)
	{
		const FString Candidate = FPaths::ConvertRelativePathToFull(FPaths::Combine(Root, RelativeOrAbsolutePath));
		if (FPaths::FileExists(Candidate))
		{
			return Candidate;
		}
	}

	return FString();
}

FString UP54EQSCoverGenerator::InferRequiredHanoiBreachWall(const FString& CoverId)
{
	if (CoverId.Equals(TEXT("COV_H13"), ESearchCase::IgnoreCase)) return TEXT("NH_Breach_1F_01");
	if (CoverId.Equals(TEXT("COV_H14"), ESearchCase::IgnoreCase)) return TEXT("NH_Breach_1F_02");
	if (CoverId.Equals(TEXT("COV_H15"), ESearchCase::IgnoreCase)) return TEXT("NH_Breach_1F_03");
	if (CoverId.Equals(TEXT("COV_H17"), ESearchCase::IgnoreCase)) return TEXT("NH_Breach_2F_01");
	if (CoverId.Equals(TEXT("COV_H18"), ESearchCase::IgnoreCase)) return TEXT("NH_Breach_2F_02");
	if (CoverId.Equals(TEXT("COV_H21"), ESearchCase::IgnoreCase)) return TEXT("SH_Breach_1F_01");
	if (CoverId.Equals(TEXT("COV_H23"), ESearchCase::IgnoreCase)) return TEXT("SH2_Breach_Alley_01");
	return FString();
}

bool UP54EQSCoverGenerator::LoadCoverNodesFromBlockoutJson(
	const FString& BlockoutJsonPath,
	EP54TheaterId TheaterId,
	TArray<FP54EQSCoverNodeRecord>& OutNodes)
{
	const FString ResolvedPath = ResolveJsonPath(BlockoutJsonPath);
	if (ResolvedPath.IsEmpty())
	{
		UE_LOG(LogProject54AI, Warning, TEXT("UP54EQSCoverGenerator could not find JSON contract: %s"), *BlockoutJsonPath);
		return false;
	}

	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *ResolvedPath))
	{
		UE_LOG(LogProject54AI, Error, TEXT("UP54EQSCoverGenerator failed to read JSON contract: %s"), *ResolvedPath);
		return false;
	}

	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		UE_LOG(LogProject54AI, Error, TEXT("UP54EQSCoverGenerator invalid JSON syntax in: %s"), *ResolvedPath);
		return false;
	}

	const TArray<TSharedPtr<FJsonValue>>* CoverArray = nullptr;
	if (!RootObj->TryGetArrayField(TEXT("cover_nodes"), CoverArray) || CoverArray == nullptr)
	{
		return false;
	}

	int32 LoadedCount = 0;
	for (const TSharedPtr<FJsonValue>& Val : *CoverArray)
	{
		const TSharedPtr<FJsonObject> NodeObj = Val.IsValid() ? Val->AsObject() : nullptr;
		if (!NodeObj.IsValid())
		{
			continue;
		}

		FString IdStr;
		if (!NodeObj->TryGetStringField(TEXT("id"), IdStr))
		{
			continue;
		}

		const TArray<TSharedPtr<FJsonValue>>* PosArr = nullptr;
		if (!NodeObj->TryGetArrayField(TEXT("pos"), PosArr) || PosArr == nullptr || PosArr->Num() < 3)
		{
			continue;
		}

		FP54EQSCoverNodeRecord Record;
		Record.CoverId = IdStr;
		Record.TheaterId = TheaterId;
		Record.LocationCm = FVector(
			(*PosArr)[0]->AsNumber(),
			(*PosArr)[1]->AsNumber(),
			(*PosArr)[2]->AsNumber());

		double FacingVal = 0.0;
		if (NodeObj->TryGetNumberField(TEXT("facing_deg"), FacingVal))
		{
			Record.FacingDeg = static_cast<float>(FacingVal);
		}

		NodeObj->TryGetStringField(TEXT("height_type"), Record.HeightType);
		NodeObj->TryGetBoolField(TEXT("can_lean_left"), Record.bCanLeanLeft);
		NodeObj->TryGetBoolField(TEXT("can_lean_right"), Record.bCanLeanRight);

		double ActVal = 1.0;
		if (NodeObj->TryGetNumberField(TEXT("act"), ActVal))
		{
			Record.ActIndex = static_cast<int32>(ActVal);
		}
		else
		{
			Record.ActIndex = 1;
		}

		NodeObj->TryGetStringField(TEXT("sector"), Record.Sector);
		NodeObj->TryGetStringField(TEXT("zone_id"), Record.ZoneId);

		if (TheaterId == EP54TheaterId::Hanoi_1946)
		{
			Record.RequiredBreachWallId = InferRequiredHanoiBreachWall(Record.CoverId);
		}

		OutNodes.Add(MoveTemp(Record));
		++LoadedCount;
	}

	return LoadedCount > 0;
}

bool UP54EQSCoverGenerator::LoadDualTheaterCoverNodes(TArray<FP54EQSCoverNodeRecord>& OutNodes) const
{
	OutNodes.Reset();
	const bool bLoadedHillA1 = LoadCoverNodesFromBlockoutJson(HillA1BlockoutJsonPath, EP54TheaterId::HillA1_1954, OutNodes);
	const bool bLoadedHanoi = LoadCoverNodesFromBlockoutJson(Hanoi1946BlockoutJsonPath, EP54TheaterId::Hanoi_1946, OutNodes);
	return bLoadedHillA1 || bLoadedHanoi;
}

void UP54EQSCoverGenerator::GatherCandidateNodes(
	const UP54SquadCoordinatorSubsystem* Coordinator,
	TArray<FP54EQSCoverNodeRecord>& OutNodes) const
{
	OutNodes.Reset();

	// Fast zero-I/O path: consume grounded cover nodes directly from active UP54SquadCoordinatorSubsystem
	if (Coordinator != nullptr &&
	    TheaterFilter == EP54EQSTheaterFilter::ActiveCoordinatorTheater &&
	    Coordinator->GetLoadedCoverNodeCount() > 0)
	{
		const Project54::AI::TacticalWorld& KernelWorld = Coordinator->GetKernelWorld();
		const EP54TheaterId ActiveTheaterId = Coordinator->GetActiveTheater();
		OutNodes.Reserve(static_cast<int32>(KernelWorld.CoverNodes.size()));

		for (const Project54::AI::CoverNode& Node : KernelWorld.CoverNodes)
		{
			FP54EQSCoverNodeRecord Rec;
			Rec.CoverId = FString(UTF8_TO_TCHAR(Node.Id.c_str()));
			Rec.TheaterId = ActiveTheaterId;
			Rec.LocationCm = UP54SquadCoordinatorSubsystem::ToUnrealVec(Node.Pos);
			Rec.FacingDeg = Node.FacingDeg;
			Rec.HeightType = HeightTypeToString(Node.HeightType);
			Rec.bCanLeanLeft = Node.CanLeanLeft;
			Rec.bCanLeanRight = Node.CanLeanRight;
			Rec.ActIndex = Node.Act;
			Rec.Sector = FString(UTF8_TO_TCHAR(Node.Sector.c_str()));
			Rec.ZoneId = FString(UTF8_TO_TCHAR(Node.ZoneId.c_str()));
			Rec.RequiredBreachWallId = FString(UTF8_TO_TCHAR(Node.RequiredBreachWallId.c_str()));
			OutNodes.Add(MoveTemp(Rec));
		}
		return;
	}

	// Disk-cached fallback supporting BOTH blockout-coordinates.json (36 nodes) and hanoi-1946-blockout.json (24 nodes)
	if (!bDiskCacheInitialized)
	{
		CachedHillA1Nodes.Reset();
		CachedHanoiNodes.Reset();
		LoadCoverNodesFromBlockoutJson(HillA1BlockoutJsonPath, EP54TheaterId::HillA1_1954, CachedHillA1Nodes);
		LoadCoverNodesFromBlockoutJson(Hanoi1946BlockoutJsonPath, EP54TheaterId::Hanoi_1946, CachedHanoiNodes);
		bDiskCacheInitialized = true;
	}

	if (TheaterFilter == EP54EQSTheaterFilter::HillA1_1954)
	{
		OutNodes = CachedHillA1Nodes;
	}
	else if (TheaterFilter == EP54EQSTheaterFilter::Hanoi_1946)
	{
		OutNodes = CachedHanoiNodes;
	}
	else
	{
		OutNodes.Reserve(CachedHillA1Nodes.Num() + CachedHanoiNodes.Num());
		OutNodes.Append(CachedHillA1Nodes);
		OutNodes.Append(CachedHanoiNodes);
	}
}

void UP54EQSCoverGenerator::GenerateItems(FEnvQueryInstance& QueryInstance) const
{
	UObject* QueryOwner = QueryInstance.Owner.Get();
	UWorld* World = QueryInstance.World;
	if (World == nullptr && QueryOwner != nullptr)
	{
		World = QueryOwner->GetWorld();
	}
	if (World == nullptr)
	{
		return;
	}

	TArray<FVector> ContextLocations;
	QueryInstance.PrepareContext(SearchCenter, ContextLocations);
	if (ContextLocations.Num() == 0)
	{
		if (const AActor* OwnerActor = Cast<AActor>(QueryOwner))
		{
			ContextLocations.Add(OwnerActor->GetActorLocation());
		}
		else
		{
			return;
		}
	}

	const UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>();
	const AP54TacticalAICharacter* QuerierChar = Cast<AP54TacticalAICharacter>(QueryOwner);
	const UNavigationSystemV1* NavSys = bProjectToRecastNavMesh
		? FNavigationSystem::GetCurrent<UNavigationSystemV1>(World)
		: nullptr;

	TArray<FP54EQSCoverNodeRecord> Candidates;
	GatherCandidateNodes(Coordinator, Candidates);

	const float SearchRadiusSq = SearchRadiusCm * SearchRadiusCm;
	const FString QuerierId = QuerierChar ? QuerierChar->GetAgentId() : FString();
	const EP54AIFaction QuerierFaction = QuerierChar ? QuerierChar->GetFaction() : EP54AIFaction::FrenchUnion_CEFEO;

	for (const FP54EQSCoverNodeRecord& Node : Candidates)
	{
		if (ActFilterOverride > 0 && Node.ActIndex != ActFilterOverride)
		{
			continue;
		}

		// Gate Hanoi 1946 breach-locked covers behind dynamic NH_Breach_* / SH_Breach_* wall breaches
		if (bRespectHanoiBreachLocks && !Node.RequiredBreachWallId.IsEmpty() && Coordinator != nullptr)
		{
			if (!Coordinator->IsWallBreached(FName(*Node.RequiredBreachWallId)))
			{
				continue;
			}
		}

		// Filter cover nodes exclusively locked by another squadmate in SquadBlackboard
		if (bExcludeReservedBySquadmates && Coordinator != nullptr && !QuerierId.IsEmpty())
		{
			if (!Coordinator->IsCoverSlotAvailable(Node.CoverId, QuerierId, QuerierFaction))
			{
				continue;
			}
		}

		// Radial proximity check against EQS search context(s)
		bool bWithinRadius = false;
		for (const FVector& Center : ContextLocations)
		{
			if (FVector::DistSquared(Center, Node.LocationCm) <= SearchRadiusSq)
			{
				bWithinRadius = true;
				break;
			}
		}
		if (!bWithinRadius)
		{
			continue;
		}

		// Project grounded cover coordinate onto UE5 Recast NavMesh (AgentRadius=34cm, MaxStepHeight=46cm)
		FNavLocation ProjectedLoc(Node.LocationCm);
		if (NavSys != nullptr)
		{
			FNavLocation NavResult;
			if (NavSys->ProjectPointToNavigation(Node.LocationCm, NavResult, NavProjectionExtentCm))
			{
				ProjectedLoc = NavResult;
			}
		}

		QueryInstance.AddItemData<UEnvQueryItemType_Point>(ProjectedLoc);
	}
}

FP54CoverScoreResult UP54EQSCoverGenerator::ScoreCandidateCoverNode(
	const FP54EQSCoverNodeRecord& Candidate,
	const AP54TacticalAICharacter* Querier,
	const FVector& ThreatLocationCm,
	const UP54SquadCoordinatorSubsystem* Coordinator) const
{
	FP54CoverScoreResult Out;
	Out.CoverId = Candidate.CoverId;
	Out.CoverLocation = Candidate.LocationCm;
	Out.FacingDeg = Candidate.FacingDeg;

	if (Coordinator != nullptr && Querier != nullptr)
	{
		// Prefer exact coordinator scoring when node is present in active TacticalWorld
		const FP54CoverScoreResult CoordScore = Coordinator->EvaluateCoverNodeForAgent(
			Querier->GetAgentId(),
			Candidate.CoverId,
			ThreatLocationCm);
		if (CoordScore.bValid || CoordScore.TotalScore > -9999.0f)
		{
			return CoordScore;
		}
	}

	// Standalone fallback scoring using exact pure-C++20 kernel EQSCoverScorer formula
	Project54::AI::TacticalAgent TempAgent;
	if (Querier != nullptr)
	{
		TempAgent.AgentId = std::string(TCHAR_TO_UTF8(*Querier->GetAgentId()));
		TempAgent.Faction = UP54SquadCoordinatorSubsystem::ToKernelFaction(Querier->GetFaction());
		TempAgent.Pos = UP54SquadCoordinatorSubsystem::ToKernelVec(Querier->GetActorLocation());
		TempAgent.Suppression = Querier->GetSuppressionLevel();
		TempAgent.Weapon = Coordinator
			? Coordinator->ResolveWeaponProfile(Querier->GetAssignedWeaponId())
			: Project54::AI::WeaponAIProfile::MakeMAS36();
	}

	Project54::AI::CoverNode KernelNode;
	KernelNode.Id = std::string(TCHAR_TO_UTF8(*Candidate.CoverId));
	KernelNode.Pos = UP54SquadCoordinatorSubsystem::ToKernelVec(Candidate.LocationCm);
	KernelNode.FacingDeg = Candidate.FacingDeg;
	KernelNode.HeightType = ParseHeightTypeEnum(Candidate.HeightType);
	KernelNode.CanLeanLeft = Candidate.bCanLeanLeft;
	KernelNode.CanLeanRight = Candidate.bCanLeanRight;
	KernelNode.Act = Candidate.ActIndex;
	KernelNode.RequiredBreachWallId = std::string(TCHAR_TO_UTF8(*Candidate.RequiredBreachWallId));

	const Project54::AI::TacticalWorld EmptyWorld;
	const Project54::AI::SquadBlackboard EmptyBB;
	const Project54::AI::TacticalWorld& WorldRef = Coordinator ? Coordinator->GetKernelWorld() : EmptyWorld;
	const Project54::AI::SquadBlackboard& BBRef = (Coordinator && Querier)
		? Coordinator->GetKernelBlackboard(Querier->GetFaction())
		: EmptyBB;
	const Project54::AI::Vec3 Anchor = (Coordinator && Querier)
		? UP54SquadCoordinatorSubsystem::ToKernelVec(Coordinator->GetSquadCentroid(Querier->GetFaction()))
		: TempAgent.Pos;
	const Project54::AI::PlayerMuzzleState* OptPlayer =
		(Coordinator && Querier && Querier->GetFaction() == EP54AIFaction::VietMinh_PAVN)
			? &Coordinator->GetKernelPlayerState()
			: nullptr;

	const Project54::AI::CoverScoreBreakdown Score = Project54::AI::EQSCoverScorer::ScoreCoverNode(
		TempAgent,
		KernelNode,
		UP54SquadCoordinatorSubsystem::ToKernelVec(ThreatLocationCm),
		Anchor,
		WorldRef,
		BBRef,
		OptPlayer);

	Out.BlocksThreatLOS = Score.BlocksThreatLOS;
	Out.OptimalWeaponRange = Score.OptimalWeaponRange;
	Out.FlankAngleGain = Score.FlankAngleGain;
	Out.DistancePenalty = Score.DistancePenalty;
	Out.ExposedToFlank = Score.ExposedToFlank;
	Out.SuppressionSafetyBonus = Score.SuppressionSafetyBonus;
	Out.BreachFlankBonus = Score.BreachFlankBonus;
	Out.FlankAngleDeg = Score.FlankAngleDeg;
	Out.TotalScore = Score.TotalScore;
	Out.bValid = Score.Valid;
	return Out;
}

// =============================================================================
// UP54EQSTest_TacticalCoverScore Implementation
// =============================================================================

UP54EQSTest_TacticalCoverScore::UP54EQSTest_TacticalCoverScore()
{
	Cost = EEnvTestCost::Medium;
	ValidItemType = UEnvQueryItemType_VectorBase::StaticClass();
	SetWorkOnFloatValues(true);
}

FText UP54EQSTest_TacticalCoverScore::GetDescriptionTitle() const
{
	return NSLOCTEXT("Project54AI", "P54EQSCoverScoreTitle", "P54 Cover Score: Flank + Exposure + Distance + Suppression Safety");
}

FText UP54EQSTest_TacticalCoverScore::GetDescriptionDetails() const
{
	return FText::Format(
		NSLOCTEXT("Project54AI", "P54EQSCoverScoreDetails", "LOS={0}, Range={1}, Flank={2}, Dist=-{3}, Exposed=-{4}, SuppSafe=+{5}"),
		FText::AsNumber(WeightBlocksThreatLOS),
		FText::AsNumber(WeightOptimalWeaponRange),
		FText::AsNumber(WeightFlankAngleGain),
		FText::AsNumber(WeightDistancePenalty),
		FText::AsNumber(WeightExposedToFlank),
		FText::AsNumber(WeightSuppressionSafety));
}

void UP54EQSTest_TacticalCoverScore::RunTest(FEnvQueryInstance& QueryInstance) const
{
	UObject* QueryOwner = QueryInstance.Owner.Get();
	if (QueryOwner == nullptr)
	{
		return;
	}

	UWorld* World = QueryInstance.World;
	if (World == nullptr)
	{
		World = QueryOwner->GetWorld();
	}
	if (World == nullptr)
	{
		return;
	}

	FloatValueMin.BindData(QueryOwner, QueryInstance.QueryID);
	FloatValueMax.BindData(QueryOwner, QueryInstance.QueryID);
	const float MinThresholdValue = FloatValueMin.GetValue();
	const float MaxThresholdValue = FloatValueMax.GetValue();

	const UP54SquadCoordinatorSubsystem* Coordinator = World->GetSubsystem<UP54SquadCoordinatorSubsystem>();
	const AP54TacticalAICharacter* QuerierChar = Cast<AP54TacticalAICharacter>(QueryOwner);
	if (Coordinator == nullptr || QuerierChar == nullptr)
	{
		return;
	}

	const EP54AIFaction Faction = QuerierChar->GetFaction();
	const Project54::AI::TacticalWorld& KernelWorld = Coordinator->GetKernelWorld();
	const Project54::AI::SquadBlackboard& Blackboard = Coordinator->GetKernelBlackboard(Faction);
	const Project54::AI::PlayerMuzzleState& PlayerState = Coordinator->GetKernelPlayerState();

	// Resolve live kernel agent or synthesize from pawn properties
	Project54::AI::TacticalAgent AgentSnapshot;
	if (const Project54::AI::TacticalAgent* Existing = Coordinator->FindKernelAgent(QuerierChar->GetAgentId()))
	{
		AgentSnapshot = *Existing;
	}
	else
	{
		AgentSnapshot.AgentId = std::string(TCHAR_TO_UTF8(*QuerierChar->GetAgentId()));
		AgentSnapshot.Faction = UP54SquadCoordinatorSubsystem::ToKernelFaction(Faction);
		AgentSnapshot.Pos = UP54SquadCoordinatorSubsystem::ToKernelVec(QuerierChar->GetActorLocation());
		AgentSnapshot.Suppression = QuerierChar->GetSuppressionLevel();
		AgentSnapshot.Weapon = Coordinator->ResolveWeaponProfile(QuerierChar->GetAssignedWeaponId());
	}

	const FVector ThreatLocationCm = Coordinator->GetPrimaryThreatLocation(Faction);
	const Project54::AI::Vec3 ThreatKernel = UP54SquadCoordinatorSubsystem::ToKernelVec(ThreatLocationCm);
	const Project54::AI::Vec3 SquadAnchor = (Faction == EP54AIFaction::VietMinh_PAVN)
		? PlayerState.Position
		: UP54SquadCoordinatorSubsystem::ToKernelVec(Coordinator->GetSquadCentroid(Faction));
	const Project54::AI::PlayerMuzzleState* OptPlayerMuzzle =
		(Faction == EP54AIFaction::VietMinh_PAVN) ? &PlayerState : nullptr;

	for (FEnvQueryInstance::ItemIterator It(this, QueryInstance); It; ++It)
	{
		const FVector ItemLocation = GetItemLocation(QueryInstance, It.GetIndex());

		Project54::AI::CoverNode NodeToScore;
		if (const Project54::AI::CoverNode* Matched = FindClosestKernelCoverNode(KernelWorld, ItemLocation))
		{
			NodeToScore = *Matched;
		}
		else
		{
			NodeToScore.Id = "DYNAMIC_EQS_POINT";
			NodeToScore.Pos = UP54SquadCoordinatorSubsystem::ToKernelVec(ItemLocation);
			NodeToScore.FacingDeg = Project54::AI::YawDegFromDir2D(ThreatKernel - NodeToScore.Pos);
			NodeToScore.HeightType = Project54::AI::ECoverHeightType::Low110cm;
		}

		Project54::AI::CoverScoreBreakdown Breakdown = Project54::AI::EQSCoverScorer::ScoreCoverNode(
			AgentSnapshot,
			NodeToScore,
			ThreatKernel,
			SquadAnchor,
			KernelWorld,
			Blackboard,
			OptPlayerMuzzle);

		// Augment kernel occlusion check with live UE5 physical visibility trace at crouch eye height (100 cm)
		if (bUseLiveWorldVisibilityTrace && Breakdown.Valid)
		{
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(P54EQSCoverTrace), true, QuerierChar);
			const FVector ThreatEye = ThreatLocationCm + FVector(0.0, 0.0, 160.0);
			const FVector CoverCrouchEye = ItemLocation + FVector(0.0, 0.0, 100.0);
			const bool bBlockedInUE5 = World->LineTraceSingleByChannel(Hit, ThreatEye, CoverCrouchEye, ECC_Visibility, Params);
			if (bBlockedInUE5)
			{
				Breakdown.BlocksThreatLOS = FMath::Max(Breakdown.BlocksThreatLOS, 1.0f);
				Breakdown.ExposedToFlank = 0.0f;
			}
		}

		// Recompute final score with designer-tunable EQS weights
		const float FinalScore =
			WeightBlocksThreatLOS * Breakdown.BlocksThreatLOS +
			WeightOptimalWeaponRange * Breakdown.OptimalWeaponRange +
			WeightFlankAngleGain * Breakdown.FlankAngleGain -
			WeightDistancePenalty * Breakdown.DistancePenalty -
			WeightExposedToFlank * Breakdown.ExposedToFlank +
			(WeightSuppressionSafety / FMath::Max(Project54::AI::TacticalAIConstants::WeightSuppressionSafetyBonus, 0.01f)) * Breakdown.SuppressionSafetyBonus +
			(WeightBreachFlankBonus / FMath::Max(Project54::AI::TacticalAIConstants::WeightBreachFlankBonus, 0.01f)) * Breakdown.BreachFlankBonus +
			Breakdown.HardPenalties;

		It.SetScore(TestPurpose, FilterType, FinalScore, MinThresholdValue, MaxThresholdValue);
	}
}
