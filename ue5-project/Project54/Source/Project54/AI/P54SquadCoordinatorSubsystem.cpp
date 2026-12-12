// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "AI/P54SquadCoordinatorSubsystem.h"

#include "AI/Navigation/NavigationTypes.h"
#include "AI/P54TacticalAICharacter.h"
#include "Audio/P54AudioSubsystem.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NavigationSystem.h"
#include "Project54.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#include <algorithm>
#include <cmath>

namespace
{
	std::string ToStdString(const FString& InStr)
	{
		return std::string(TCHAR_TO_UTF8(*InStr));
	}

	FString ToUnrealString(const std::string& InStr)
	{
		return FString(UTF8_TO_TCHAR(InStr.c_str()));
	}

	bool ReadVec3ArrayField(const TSharedPtr<FJsonObject>& Obj, const TCHAR* FieldName, Project54::AI::Vec3& OutVec)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj.IsValid() || !Obj->TryGetArrayField(FieldName, Arr) || Arr == nullptr || Arr->Num() < 3)
		{
			return false;
		}
		OutVec.X = static_cast<float>((*Arr)[0]->AsNumber());
		OutVec.Y = static_cast<float>((*Arr)[1]->AsNumber());
		OutVec.Z = static_cast<float>((*Arr)[2]->AsNumber());
		return true;
	}

	Project54::AI::ECoverHeightType ParseCoverHeightType(const FString& HeightTypeStr)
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

	bool IsNonVisionFloorRole(const FString& RoleStr)
	{
		return RoleStr.Equals(TEXT("trench_floor"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("firing_step"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("trench_berm_base"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("prop_crate_80cm"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("street_floor"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("interior_floor"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("stair_step"), ESearchCase::IgnoreCase) ||
		       RoleStr.Equals(TEXT("burning_ember_prop"), ESearchCase::IgnoreCase);
	}
} // namespace

// =============================================================================
// UTickableWorldSubsystem Lifecycle
// =============================================================================

void UP54SquadCoordinatorSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	ElapsedSimSec = 0.0f;
	FixedStepAccumulatorSec = 0.0f;
	ActiveActIndex = 1;
	ActiveTheater = EP54TheaterId::HillA1_1954;

	TacticalWorld = {};
	EnemyBlackboard = {};
	AlliedBlackboard = {};
	PlayerState = {};
	EnemyAgents.clear();
	AlliedAgents.clear();
	PendingCallouts.clear();
	RegisteredPawns.Empty();
	ActiveBreaches.Empty();

	SeedDefaultWeaponProfiles();

	// Attempt default Hill A1 contract load if present on disk (fails gracefully in empty test maps)
	if (const UWorld* World = GetWorld())
	{
		const FString MapName = World->GetMapName();
		if (MapName.Contains(TEXT("Hanoi"), ESearchCase::IgnoreCase))
		{
			LoadHanoi1946TheaterDefault();
		}
		else
		{
			LoadHillA1TheaterDefault();
		}
	}

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("UP54SquadCoordinatorSubsystem initialized (Theater=%d, CoverNodes=%d, Doorways=%d)."),
		static_cast<int32>(ActiveTheater),
		static_cast<int32>(TacticalWorld.CoverNodes.size()),
		static_cast<int32>(TacticalWorld.Doorways.size()));
}

void UP54SquadCoordinatorSubsystem::Deinitialize()
{
	EnemyAgents.clear();
	AlliedAgents.clear();
	PendingCallouts.clear();
	RegisteredPawns.Empty();
	ActiveBreaches.Empty();
	TacticalWorld = {};
	EnemyBlackboard = {};
	AlliedBlackboard = {};

	Super::Deinitialize();
}

TStatId UP54SquadCoordinatorSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UP54SquadCoordinatorSubsystem, STATGROUP_Tickables);
}

void UP54SquadCoordinatorSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (DeltaTime <= 0.0f)
	{
		return;
	}

	// Cap per-frame delta to prevent simulation tunnel jumps on hitches
	const float ClampedDelta = FMath::Min(DeltaTime, 0.15f);
	FixedStepAccumulatorSec += ClampedDelta;

	if (EnemyAgents.empty() && AlliedAgents.empty())
	{
		ElapsedSimSec += ClampedDelta;
		FixedStepAccumulatorSec = 0.0f;
		return;
	}

	SyncActorsIntoKernel();

	// Execute deterministic 20 Hz tactical coordination kernel (matches headless 1,000/2,000-tick verifier)
	while (FixedStepAccumulatorSec >= kFixedStepSec)
	{
		ElapsedSimSec += kFixedStepSec;
		FixedStepAccumulatorSec -= kFixedStepSec;

		const int32 EffectiveActFilter = (ActiveTheater == EP54TheaterId::HillA1_1954) ? ActiveActIndex : 0;

		if (!EnemyAgents.empty())
		{
			Project54::AI::SquadTacticsCoordinator::TickEnemySquad(
				EnemyAgents,
				PlayerState,
				EffectiveActFilter,
				TacticalWorld,
				EnemyBlackboard,
				kFixedStepSec,
				ElapsedSimSec,
				PendingCallouts);
		}

		if (!AlliedAgents.empty())
		{
			const Project54::AI::Vec3 PrimaryEnemyThreat = ToKernelVec(GetPrimaryThreatLocation(EP54AIFaction::VietMinh_PAVN));
			Project54::AI::SquadTacticsCoordinator::TickAlliedSquad(
				AlliedAgents,
				PlayerState,
				PrimaryEnemyThreat,
				EffectiveActFilter,
				TacticalWorld,
				AlliedBlackboard,
				kFixedStepSec,
				ElapsedSimSec,
				PendingCallouts);
		}
	}

	PushKernelDecisionsToActors();
	FlushPendingCallouts();

	// Clear one-tick player muzzle flash latch after processing
	PlayerState.IsFiringThisTick = false;
}

// =============================================================================
// Theater JSON Contract Loading (Hill A1 1954 & Hanoi 1946 CQB)
// =============================================================================

FString UP54SquadCoordinatorSubsystem::ResolveContractFilePath(const FString& RelativeOrAbsolutePath) const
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

void UP54SquadCoordinatorSubsystem::SeedDefaultWeaponProfiles()
{
	WeaponProfiles.clear();
	const Project54::AI::WeaponAIProfile Defaults[] = {
		Project54::AI::WeaponAIProfile::MakeMosinM44(),
		Project54::AI::WeaponAIProfile::MakeMAS36(),
		Project54::AI::WeaponAIProfile::MakeMAT49(),
		Project54::AI::WeaponAIProfile::MakePPSh41(),
		Project54::AI::WeaponAIProfile::MakeOF37(),
		Project54::AI::WeaponAIProfile::MakeStenMkII(),
		Project54::AI::WeaponAIProfile::MakeFM2429LMG(),
		Project54::AI::WeaponAIProfile::MakeRubyPistol(),
		Project54::AI::WeaponAIProfile::MakeBomBaCang()
	};

	for (const Project54::AI::WeaponAIProfile& Profile : Defaults)
	{
		WeaponProfiles[Profile.WeaponId] = Profile;
	}
}

bool UP54SquadCoordinatorSubsystem::LoadHillA1TheaterDefault()
{
	return LoadTheaterFromJson(
		EP54TheaterId::HillA1_1954,
		TEXT("design/levels/blockout-coordinates.json"),
		TEXT("design/gunplay/data/weapons-1954-hill-a1.json"));
}

bool UP54SquadCoordinatorSubsystem::LoadHanoi1946TheaterDefault()
{
	return LoadTheaterFromJson(
		EP54TheaterId::Hanoi_1946,
		TEXT("design/levels/hanoi-1946-blockout.json"),
		TEXT("design/gunplay/data/weapons-full-campaign-1946-1954.json"));
}

bool UP54SquadCoordinatorSubsystem::LoadTheaterFromJson(
	EP54TheaterId TheaterId,
	const FString& BlockoutJsonPath,
	const FString& WeaponsJsonPath)
{
	ActiveTheater = TheaterId;
	ActiveBreaches.Empty();
	SeedDefaultWeaponProfiles();

	const FString ResolvedBlockout = ResolveContractFilePath(BlockoutJsonPath);
	if (ResolvedBlockout.IsEmpty())
	{
		UE_LOG(LogProject54AI, Warning, TEXT("Could not locate blockout contract JSON: %s"), *BlockoutJsonPath);
		return false;
	}

	FString BlockoutText;
	if (!FFileHelper::LoadFileToString(BlockoutText, *ResolvedBlockout))
	{
		UE_LOG(LogProject54AI, Error, TEXT("Failed to read blockout contract JSON: %s"), *ResolvedBlockout);
		return false;
	}

	if (!ParseBlockoutJson(BlockoutText, TheaterId))
	{
		UE_LOG(LogProject54AI, Error, TEXT("Failed to parse blockout contract JSON: %s"), *ResolvedBlockout);
		return false;
	}

	const FString ResolvedWeapons = ResolveContractFilePath(WeaponsJsonPath);
	if (!ResolvedWeapons.IsEmpty())
	{
		FString WeaponsText;
		if (FFileHelper::LoadFileToString(WeaponsText, *ResolvedWeapons))
		{
			ParseWeaponsJson(WeaponsText);
		}
	}

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("Loaded Theater=%d from %s: %d cover nodes, %d occluders, %d lighting zones, %d doorways."),
		static_cast<int32>(TheaterId),
		*ResolvedBlockout,
		static_cast<int32>(TacticalWorld.CoverNodes.size()),
		static_cast<int32>(TacticalWorld.Occluders.size()),
		static_cast<int32>(TacticalWorld.LightingZones.size()),
		static_cast<int32>(TacticalWorld.Doorways.size()));

	return true;
}

bool UP54SquadCoordinatorSubsystem::ParseBlockoutJson(const FString& JsonText, EP54TheaterId TheaterId)
{
	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		return false;
	}

	TacticalWorld = {};

	// 1. Parse grounded cover_nodes (36 for Hill A1, 24 for Hanoi 1946)
	const TArray<TSharedPtr<FJsonValue>>* CoverArray = nullptr;
	if (RootObj->TryGetArrayField(TEXT("cover_nodes"), CoverArray) && CoverArray != nullptr)
	{
		TacticalWorld.CoverNodes.reserve(static_cast<std::size_t>(CoverArray->Num()));
		for (const TSharedPtr<FJsonValue>& Val : *CoverArray)
		{
			const TSharedPtr<FJsonObject> NodeObj = Val.IsValid() ? Val->AsObject() : nullptr;
			if (!NodeObj.IsValid())
			{
				continue;
			}

			Project54::AI::CoverNode Node;
			FString IdStr;
			if (!NodeObj->TryGetStringField(TEXT("id"), IdStr))
			{
				continue;
			}
			Node.Id = ToStdString(IdStr);
			if (!ReadVec3ArrayField(NodeObj, TEXT("pos"), Node.Pos))
			{
				continue;
			}

			double FacingVal = 0.0;
			if (NodeObj->TryGetNumberField(TEXT("facing_deg"), FacingVal))
			{
				Node.FacingDeg = static_cast<float>(FacingVal);
			}

			FString HeightTypeStr;
			if (NodeObj->TryGetStringField(TEXT("height_type"), HeightTypeStr))
			{
				Node.HeightType = ParseCoverHeightType(HeightTypeStr);
			}

			bool LeanL = true;
			bool LeanR = true;
			NodeObj->TryGetBoolField(TEXT("can_lean_left"), LeanL);
			NodeObj->TryGetBoolField(TEXT("can_lean_right"), LeanR);
			Node.CanLeanLeft = LeanL;
			Node.CanLeanRight = LeanR;

			double ActVal = 1.0;
			if (NodeObj->TryGetNumberField(TEXT("act"), ActVal))
			{
				Node.Act = static_cast<int>(ActVal);
			}
			else
			{
				Node.Act = 1;
			}

			FString ZoneStr;
			if (NodeObj->TryGetStringField(TEXT("zone_id"), ZoneStr))
			{
				Node.ZoneId = ToStdString(ZoneStr);
			}

			FString SectorStr;
			if (NodeObj->TryGetStringField(TEXT("sector"), SectorStr))
			{
				Node.Sector = ToStdString(SectorStr);
			}

			TacticalWorld.CoverNodes.push_back(std::move(Node));
		}
	}

	// 2. Parse primitives into occluders (with OBB-to-AABB inflation for rot_z & ChaosBreachable flag)
	const TArray<TSharedPtr<FJsonValue>>* PrimArray = nullptr;
	if (RootObj->TryGetArrayField(TEXT("primitives"), PrimArray) && PrimArray != nullptr)
	{
		TacticalWorld.Occluders.reserve(static_cast<std::size_t>(PrimArray->Num()));
		for (const TSharedPtr<FJsonValue>& Val : *PrimArray)
		{
			const TSharedPtr<FJsonObject> PrimObj = Val.IsValid() ? Val->AsObject() : nullptr;
			if (!PrimObj.IsValid())
			{
				continue;
			}

			FString IdStr;
			FString RoleStr;
			FString MatStr;
			PrimObj->TryGetStringField(TEXT("id"), IdStr);
			PrimObj->TryGetStringField(TEXT("role"), RoleStr);
			PrimObj->TryGetStringField(TEXT("material_tag"), MatStr);

			Project54::AI::Vec3 Pos;
			Project54::AI::Vec3 Size;
			if (!ReadVec3ArrayField(PrimObj, TEXT("pos"), Pos) || !ReadVec3ArrayField(PrimObj, TEXT("size"), Size))
			{
				continue;
			}

			double RotZDeg = 0.0;
			PrimObj->TryGetNumberField(TEXT("rot_z"), RotZDeg);

			float HalfX = Size.X * 0.5f;
			float HalfY = Size.Y * 0.5f;
			if (std::fabs(RotZDeg) > 1e-4)
			{
				const float Rad = static_cast<float>(RotZDeg) * Project54::AI::kDegToRad;
				const float CosA = std::fabs(std::cos(Rad));
				const float SinA = std::fabs(std::sin(Rad));
				HalfX = 0.5f * (Size.X * CosA + Size.Y * SinA);
				HalfY = 0.5f * (Size.X * SinA + Size.Y * CosA);
			}
			const float HalfZ = Size.Z * 0.5f;

			Project54::AI::OccluderBox Box;
			Box.Id = ToStdString(IdStr);
			Box.Min = {Pos.X - HalfX, Pos.Y - HalfY, Pos.Z - HalfZ};
			Box.Max = {Pos.X + HalfX, Pos.Y + HalfY, Pos.Z + HalfZ};
			Box.Role = ToStdString(RoleStr);
			Box.MaterialTag = ToStdString(MatStr);

			double ActVal = 1.0;
			if (PrimObj->TryGetNumberField(TEXT("act"), ActVal))
			{
				Box.Act = static_cast<int>(ActVal);
			}
			else
			{
				Box.Act = 1;
			}

			bool bChaosBreachable = false;
			PrimObj->TryGetBoolField(TEXT("ChaosBreachable"), bChaosBreachable);
			Box.IsBreachable = bChaosBreachable || RoleStr.Equals(TEXT("breachable_brick_wall"), ESearchCase::IgnoreCase);
			Box.IsBreached = false;
			Box.BlocksVision = !IsNonVisionFloorRole(RoleStr);
			Box.BlocksBullets = Box.BlocksVision;
			Box.IsPenetrableWood = MatStr.Contains(TEXT("Wood"), ESearchCase::IgnoreCase) ||
			                       MatStr.Equals(TEXT("Barricade_Timber_Furniture"), ESearchCase::IgnoreCase);

			TacticalWorld.Occluders.push_back(std::move(Box));
		}
	}

	// 3. Parse lighting_zones (EV100 dark interior vs bright glare)
	const TArray<TSharedPtr<FJsonValue>>* ZoneArray = nullptr;
	if (RootObj->TryGetArrayField(TEXT("lighting_zones"), ZoneArray) && ZoneArray != nullptr)
	{
		TacticalWorld.LightingZones.reserve(static_cast<std::size_t>(ZoneArray->Num()));
		for (const TSharedPtr<FJsonValue>& Val : *ZoneArray)
		{
			const TSharedPtr<FJsonObject> ZoneObj = Val.IsValid() ? Val->AsObject() : nullptr;
			if (!ZoneObj.IsValid())
			{
				continue;
			}

			Project54::AI::LightingZone LZ;
			FString IdStr;
			FString TypeStr;
			ZoneObj->TryGetStringField(TEXT("id"), IdStr);
			ZoneObj->TryGetStringField(TEXT("type"), TypeStr);
			LZ.Id = ToStdString(IdStr);

			if (!ReadVec3ArrayField(ZoneObj, TEXT("bounds_min"), LZ.BoundsMin) ||
			    !ReadVec3ArrayField(ZoneObj, TEXT("bounds_max"), LZ.BoundsMax))
			{
				continue;
			}

			double EvVal = 0.0;
			if (ZoneObj->TryGetNumberField(TEXT("target_ev100"), EvVal))
			{
				LZ.TargetEV100 = static_cast<float>(EvVal);
			}

			LZ.IsDarkInterior = TypeStr.Equals(TEXT("dark_interior"), ESearchCase::IgnoreCase);
			double ActVal = 1.0;
			if (ZoneObj->TryGetNumberField(TEXT("act"), ActVal))
			{
				LZ.Act = static_cast<int>(ActVal);
			}
			else
			{
				LZ.Act = 1;
			}

			TacticalWorld.LightingZones.push_back(std::move(LZ));
		}
	}

	// Map Hanoi 1946 dynamic wall-breach gates before doorway detection
	if (TheaterId == EP54TheaterId::Hanoi_1946)
	{
		AssignHanoiBreachGatesToCovers();
	}

	TacticalWorld.AutoDetectDoorwaysFromOccluders();
	return !TacticalWorld.CoverNodes.empty();
}

void UP54SquadCoordinatorSubsystem::AssignHanoiBreachGatesToCovers()
{
	// Locks Hanoi 1946 interior/balcony flanking cover nodes behind their 14cm Colonial_Plaster_Brick_1946 breach panels
	// until NotifyWallBreached(...) dynamically opens the Recast NavMesh lane!
	for (Project54::AI::CoverNode& Node : TacticalWorld.CoverNodes)
	{
		if (Node.Id == "COV_H13")
		{
			Node.RequiredBreachWallId = "NH_Breach_1F_01";
		}
		else if (Node.Id == "COV_H14")
		{
			Node.RequiredBreachWallId = "NH_Breach_1F_02";
		}
		else if (Node.Id == "COV_H15")
		{
			Node.RequiredBreachWallId = "NH_Breach_1F_03";
		}
		else if (Node.Id == "COV_H17")
		{
			// Partitioned outdoors by NH_Balcony2F_Divider23 -> unlocked strictly via NH_Breach_2F_01
			Node.RequiredBreachWallId = "NH_Breach_2F_01";
		}
		else if (Node.Id == "COV_H18")
		{
			// Partitioned outdoors by NH_Balcony2F_Divider34 -> unlocked strictly via NH_Breach_2F_02
			Node.RequiredBreachWallId = "NH_Breach_2F_02";
		}
		else if (Node.Id == "COV_H21")
		{
			Node.RequiredBreachWallId = "SH_Breach_1F_01";
		}
		else if (Node.Id == "COV_H23")
		{
			Node.RequiredBreachWallId = "SH2_Breach_Alley_01";
		}
	}
}

bool UP54SquadCoordinatorSubsystem::ParseWeaponsJson(const FString& JsonText)
{
	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		return false;
	}

	const TArray<TSharedPtr<FJsonValue>>* WeaponsArray = nullptr;
	if (!RootObj->TryGetArrayField(TEXT("weapons"), WeaponsArray) || WeaponsArray == nullptr)
	{
		return false;
	}

	for (const TSharedPtr<FJsonValue>& Val : *WeaponsArray)
	{
		const TSharedPtr<FJsonObject> WObj = Val.IsValid() ? Val->AsObject() : nullptr;
		if (!WObj.IsValid())
		{
			continue;
		}

		FString WeaponIdStr;
		if (!WObj->TryGetStringField(TEXT("WeaponId"), WeaponIdStr))
		{
			continue;
		}

		const std::string WeaponIdStd = ToStdString(WeaponIdStr);
		Project54::AI::WeaponAIProfile Profile = WeaponProfiles.count(WeaponIdStd)
			? WeaponProfiles[WeaponIdStd]
			: Project54::AI::WeaponAIProfile::MakeMAT49();
		Profile.WeaponId = WeaponIdStd;

		FString CategoryStr;
		WObj->TryGetStringField(TEXT("WeaponCategory"), CategoryStr);
		if (CategoryStr.Equals(TEXT("BoltActionRifle"), ESearchCase::IgnoreCase))
		{
			Profile.OptimalRangeMinCm = 1400.0f;
			Profile.OptimalRangeMaxCm = 3500.0f;
			Profile.MaxEffectiveRangeCm = 4500.0f;
			Profile.IsBoltAction = true;
		}
		else if (CategoryStr.Equals(TEXT("SubmachineGun"), ESearchCase::IgnoreCase))
		{
			Profile.OptimalRangeMinCm = 400.0f;
			Profile.OptimalRangeMaxCm = 1900.0f;
			Profile.MaxEffectiveRangeCm = 2900.0f;
			Profile.IsBoltAction = false;
		}
		else if (CategoryStr.Equals(TEXT("LightMachineGun"), ESearchCase::IgnoreCase))
		{
			Profile.OptimalRangeMinCm = 1000.0f;
			Profile.OptimalRangeMaxCm = 3200.0f;
			Profile.MaxEffectiveRangeCm = 4500.0f;
			Profile.IsBoltAction = false;
		}
		else if (CategoryStr.Equals(TEXT("AntiArmorLungeMine"), ESearchCase::IgnoreCase))
		{
			Profile.OptimalRangeMinCm = 120.0f;
			Profile.OptimalRangeMaxCm = 300.0f;
			Profile.MaxEffectiveRangeCm = 450.0f;
			Profile.IsBoltAction = false;
		}

		double NumVal = 0.0;
		if (WObj->TryGetNumberField(TEXT("ReloadEmptySec"), NumVal))
		{
			Profile.ReloadEmptySec = static_cast<float>(NumVal);
		}
		if (WObj->TryGetNumberField(TEXT("MinTimeBetweenShotsSec"), NumVal))
		{
			Profile.MinTimeBetweenShotsSec = static_cast<float>(NumVal);
		}
		if (WObj->TryGetNumberField(TEXT("MagCapacity"), NumVal))
		{
			Profile.MagCapacity = static_cast<int>(NumVal);
		}

		const TSharedPtr<FJsonObject>* AcousticsObj = nullptr;
		if (WObj->TryGetObjectField(TEXT("Acoustics"), AcousticsObj) && AcousticsObj != nullptr && AcousticsObj->IsValid())
		{
			if ((*AcousticsObj)->TryGetNumberField(TEXT("AIHearingRadiusM"), NumVal))
			{
				Profile.AIHearingRadiusCm = static_cast<float>(NumVal) * 100.0f;
			}
			if ((*AcousticsObj)->TryGetNumberField(TEXT("LoudnessDb"), NumVal))
			{
				Profile.LoudnessDb = static_cast<float>(NumVal);
			}
			if ((*AcousticsObj)->TryGetNumberField(TEXT("MuzzleFlashDetectMultiplier"), NumVal))
			{
				Profile.MuzzleFlashDetectMultiplier = static_cast<float>(NumVal);
			}
		}

		const TSharedPtr<FJsonObject>* SuppressionObj = nullptr;
		if (WObj->TryGetObjectField(TEXT("Suppression"), SuppressionObj) && SuppressionObj != nullptr && SuppressionObj->IsValid())
		{
			if ((*SuppressionObj)->TryGetNumberField(TEXT("NearMissImpulseAI"), NumVal))
			{
				Profile.NearMissSuppressionImpulse = static_cast<float>(NumVal);
			}
			if ((*SuppressionObj)->TryGetNumberField(TEXT("WhizRadiusAICm"), NumVal))
			{
				Profile.WhizRadiusAICm = static_cast<float>(NumVal);
			}
		}

		WeaponProfiles[WeaponIdStd] = std::move(Profile);
	}

	return true;
}

void UP54SquadCoordinatorSubsystem::SetActiveEncounterAct(int32 InActIndex)
{
	ActiveActIndex = FMath::Clamp(InActIndex, 1, 4);
}

// =============================================================================
// Combatant Registration & Exclusive Cover Slot Reservation Locking
// =============================================================================

void UP54SquadCoordinatorSubsystem::RegisterCombatant(AP54TacticalAICharacter* Combatant)
{
	if (!IsValid(Combatant))
	{
		return;
	}

	const FString Id = Combatant->GetAgentId();
	if (Id.IsEmpty())
	{
		return;
	}

	UnregisterCombatant(Id);

	Project54::AI::TacticalAgent Agent;
	Agent.AgentId = ToStdString(Id);
	Agent.Faction = ToKernelFaction(Combatant->GetFaction());
	Agent.Archetype = ToKernelArchetype(Combatant->GetArchetype());
	Agent.Weapon = ResolveWeaponProfile(Combatant->GetAssignedWeaponId());
	Agent.Pos = ToKernelVec(Combatant->GetActorLocation());
	Agent.Velocity = ToKernelVec(Combatant->GetVelocity());
	Agent.FacingDeg = static_cast<float>(Combatant->GetActorRotation().Yaw);
	Agent.MoveSpeedCmPerSec = Combatant->BaseMoveSpeedCmPerSec;
	Agent.SprintSpeedCmPerSec = Combatant->SprintMoveSpeedCmPerSec;
	Agent.Stance = Project54::AI::EStance::Standing;
	Agent.IsAlive = Combatant->IsAliveCombatant();
	Agent.AmmoInMag = Agent.Weapon.MagCapacity;

	if (Combatant->GetFaction() == EP54AIFaction::FrenchUnion_CEFEO)
	{
		EnemyAgents.push_back(std::move(Agent));
	}
	else
	{
		AlliedAgents.push_back(std::move(Agent));
	}

	RegisteredPawns.Add(Id, Combatant);

	UE_LOG(
		LogProject54AI,
		Verbose,
		TEXT("Registered combatant %s (Faction=%d, Weapon=%s)."),
		*Id,
		static_cast<int32>(Combatant->GetFaction()),
		*Combatant->GetAssignedWeaponId().ToString());
}

void UP54SquadCoordinatorSubsystem::UnregisterCombatant(const FString& AgentId)
{
	if (AgentId.IsEmpty())
	{
		return;
	}

	const std::string IdStd = ToStdString(AgentId);
	EnemyBlackboard.ReleaseCoverForAgent(IdStd);
	AlliedBlackboard.ReleaseCoverForAgent(IdStd);

	auto EraseMatching = [&IdStd](std::vector<Project54::AI::TacticalAgent>& List)
	{
		List.erase(
			std::remove_if(List.begin(), List.end(), [&IdStd](const Project54::AI::TacticalAgent& A)
			{
				return A.AgentId == IdStd;
			}),
			List.end());
	};

	EraseMatching(EnemyAgents);
	EraseMatching(AlliedAgents);
	RegisteredPawns.Remove(AgentId);
}

bool UP54SquadCoordinatorSubsystem::RequestCoverSlotReservation(
	const FString& AgentId,
	EP54AIFaction Faction,
	const FString& CoverId,
	bool bIsLifeSafetyEmergency)
{
	if (AgentId.IsEmpty() || CoverId.IsEmpty())
	{
		return false;
	}

	const std::string AgentIdStd = ToStdString(AgentId);
	const std::string CoverIdStd = ToStdString(CoverId);

	// Respect Hanoi 1946 dynamic breach locks before allowing reservation
	if (const Project54::AI::CoverNode* Node = TacticalWorld.FindCoverById(CoverIdStd))
	{
		if (!TacticalWorld.IsCoverUnlockedByBreach(*Node))
		{
			return false;
		}
	}

	Project54::AI::SquadBlackboard& BB = GetMutableBlackboard(Faction);
	const bool bReserved = BB.TryReserveCover(AgentIdStd, CoverIdStd, ElapsedSimSec, bIsLifeSafetyEmergency);
	if (bReserved)
	{
		if (Project54::AI::TacticalAgent* Agent = FindMutableKernelAgent(AgentId))
		{
			Agent->ReservedCoverId = CoverIdStd;
		}
	}
	return bReserved;
}

void UP54SquadCoordinatorSubsystem::ReleaseCoverSlotForAgent(const FString& AgentId, EP54AIFaction Faction)
{
	const std::string AgentIdStd = ToStdString(AgentId);
	GetMutableBlackboard(Faction).ReleaseCoverForAgent(AgentIdStd);
	if (Project54::AI::TacticalAgent* Agent = FindMutableKernelAgent(AgentId))
	{
		Agent->ReservedCoverId.clear();
	}
}

bool UP54SquadCoordinatorSubsystem::IsCoverSlotAvailable(
	const FString& CoverId,
	const FString& RequestingAgentId,
	EP54AIFaction Faction) const
{
	const std::string CoverIdStd = ToStdString(CoverId);
	if (const Project54::AI::CoverNode* Node = TacticalWorld.FindCoverById(CoverIdStd))
	{
		if (!TacticalWorld.IsCoverUnlockedByBreach(*Node))
		{
			return false;
		}
	}
	return !GetKernelBlackboard(Faction).IsCoverReservedByOther(CoverIdStd, ToStdString(RequestingAgentId));
}

int32 UP54SquadCoordinatorSubsystem::GetDuplicateCoverReservationCount() const
{
	return static_cast<int32>(
		EnemyBlackboard.CountDuplicateReservations() +
		AlliedBlackboard.CountDuplicateReservations());
}

// =============================================================================
// Combat Event Hooks (Gunfire, Bullet Whiz, Grenades, Bom Ba Cang, Player)
// =============================================================================

void UP54SquadCoordinatorSubsystem::NotifyWeaponFired(
	FName WeaponId,
	FVector MuzzleLocationCm,
	FVector MuzzleDirection,
	float LoudnessDb,
	bool bIsIndoor)
{
	(void)MuzzleDirection;

	Project54::AI::WeaponAIProfile Profile = ResolveWeaponProfile(WeaponId);
	if (LoudnessDb > 0.0f)
	{
		Profile.LoudnessDb = LoudnessDb;
	}
	if (bIsIndoor)
	{
		// Dampened interior gunfire travel through 30cm colonial masonry
		Profile.AIHearingRadiusCm *= 0.85f;
	}

	const Project54::AI::Vec3 MuzzleKernel = ToKernelVec(MuzzleLocationCm);
	for (Project54::AI::TacticalAgent& Enemy : EnemyAgents)
	{
		if (Enemy.IsAlive)
		{
			Project54::AI::HumanizedPerception::ProcessWeaponFiredStimulus(
				Enemy,
				Profile,
				MuzzleKernel,
				TacticalWorld,
				ElapsedSimSec);
		}
	}
}

void UP54SquadCoordinatorSubsystem::NotifyBulletWhizNear(
	const FString& TargetAgentId,
	FName IncomingWeaponId,
	float PassDistanceCm)
{
	Project54::AI::TacticalAgent* Agent = FindMutableKernelAgent(TargetAgentId);
	if (Agent == nullptr || !Agent->IsAlive)
	{
		return;
	}

	const Project54::AI::WeaponAIProfile IncomingWeapon = ResolveWeaponProfile(IncomingWeaponId);
	Project54::AI::SquadBlackboard& BB =
		(Agent->Faction == Project54::AI::EFaction::FrenchUnion_CEFEO) ? EnemyBlackboard : AlliedBlackboard;

	Project54::AI::SquadTacticsCoordinator::ApplyBulletNearMissSuppression(
		*Agent,
		IncomingWeapon,
		PassDistanceCm,
		ElapsedSimSec,
		BB,
		PendingCallouts);

	// Mirror procedural flinch/crouch immediately on the owning pawn
	if (const TWeakObjectPtr<AP54TacticalAICharacter>* PawnPtr = RegisteredPawns.Find(TargetAgentId))
	{
		if (AP54TacticalAICharacter* Pawn = PawnPtr->Get())
		{
			if (PassDistanceCm <= IncomingWeapon.WhizRadiusAICm)
			{
				Pawn->ApplySuppressionImpulse(IncomingWeapon.NearMissSuppressionImpulse, Pawn->GetActorLocation());
			}
		}
	}

	FlushPendingCallouts();
}

void UP54SquadCoordinatorSubsystem::NotifyGrenadeLanded(
	int32 GrenadeId,
	FVector OriginCm,
	bool bThrownByVietMinh,
	float FuseRemainingSec)
{
	Project54::AI::ActiveGrenadeThreat Threat;
	Threat.GrenadeId = static_cast<std::uint32_t>(FMath::Max(1, GrenadeId));
	Threat.Origin = ToKernelVec(OriginCm);
	Threat.ThrowerFaction = bThrownByVietMinh
		? Project54::AI::EFaction::VietMinh_PAVN
		: Project54::AI::EFaction::FrenchUnion_CEFEO;
	Threat.LandedTimeSec = ElapsedSimSec;
	Threat.FuseRemainingSec = FMath::Clamp(FuseRemainingSec, 0.25f, 8.0f);
	Threat.LethalRadiusCm = Project54::AI::TacticalAIConstants::GrenadeLethalRadiusCm;
	Threat.ScatterRadiusCm = Project54::AI::TacticalAIConstants::GrenadeDetectRadiusCm;
	Threat.IsBomBaCang = false;
	Threat.Detonated = false;

	// Both squads react realistically to live explosives in their blast radius
	EnemyBlackboard.RegisterGrenade(Threat);
	AlliedBlackboard.RegisterGrenade(Threat);

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("Registered OF-37 / Thu Phao Grenade #%d at (%.0f, %.0f, %.0f), Fuse=%.2fs."),
		GrenadeId,
		OriginCm.X,
		OriginCm.Y,
		OriginCm.Z,
		Threat.FuseRemainingSec);
}

void UP54SquadCoordinatorSubsystem::NotifyBomBaCangCharge(
	int32 ChargeId,
	FVector SapperOriginCm,
	FVector ChargeDirection,
	FVector ArmoredCarTargetCm,
	float ApproachImpactSec)
{
	(void)ChargeDirection;

	// Emit authentic Hanoi 1946 sapper charge callout ("Yem tro! Toi om ba cang len!")
	Project54::AI::CalloutEvent SapperCallout;
	SapperCallout.SpeakerId = "TV_SAPPER";
	SapperCallout.Faction = Project54::AI::EFaction::VietMinh_PAVN;
	SapperCallout.TelegraphId = Project54::AI::CalloutIds::VI_HN46_BomBaCang;
	SapperCallout.AudioLocId = Project54::AI::CalloutIds::VI_HN46_BomBaCang;
	SapperCallout.LineText = "Yem tro! Toi om ba cang len!";
	SapperCallout.WorldPos = ToKernelVec(SapperOriginCm);
	SapperCallout.TimestampSec = ElapsedSimSec;
	SapperCallout.IsCriticalTelegraph = true;
	AlliedBlackboard.TryEmitCallout(SapperCallout, 0.0f, PendingCallouts);

	// Register 3.0 kg HEAT shaped-charge scatter threat (700cm AI scatter, 420cm lethal per weapons-full-campaign-1946-1954.json)
	Project54::AI::ActiveGrenadeThreat ChargeThreat;
	ChargeThreat.GrenadeId = static_cast<std::uint32_t>(FMath::Max(1000, ChargeId));
	ChargeThreat.Origin = ToKernelVec(ArmoredCarTargetCm);
	ChargeThreat.ThrowerFaction = Project54::AI::EFaction::VietMinh_PAVN;
	ChargeThreat.LandedTimeSec = ElapsedSimSec;
	ChargeThreat.FuseRemainingSec = FMath::Clamp(ApproachImpactSec, 0.6f, 4.0f);
	ChargeThreat.LethalRadiusCm = Project54::AI::TacticalAIConstants::BomBaCangLethalRadiusCm;
	ChargeThreat.ScatterRadiusCm = Project54::AI::TacticalAIConstants::BomBaCangDetectRadiusCm;
	ChargeThreat.IsBomBaCang = true;
	ChargeThreat.Detonated = false;

	EnemyBlackboard.RegisterGrenade(ChargeThreat);
	FlushPendingCallouts();

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("Hanoi 1946 Bom ba cang charge #%d triggered toward Armored Car (%.0f, %.0f, %.0f), ScatterRadius=%.0fcm."),
		ChargeId,
		ArmoredCarTargetCm.X,
		ArmoredCarTargetCm.Y,
		ArmoredCarTargetCm.Z,
		ChargeThreat.ScatterRadiusCm);
}

void UP54SquadCoordinatorSubsystem::UpdatePlayerMuzzleState(
	FVector PlayerLocationCm,
	FVector AimForward,
	FVector PlayerVelocityCmPerSec,
	EP54AIStance PlayerStance,
	bool bIsFiringThisTick,
	FName ActiveWeaponId)
{
	PlayerState.Position = ToKernelVec(PlayerLocationCm);
	PlayerState.AimForward2D = ToKernelVec(AimForward).Normalized2D();
	PlayerState.Velocity = ToKernelVec(PlayerVelocityCmPerSec);
	PlayerState.Stance = ToKernelStance(PlayerStance);
	PlayerState.IsFiringThisTick = bIsFiringThisTick;
	PlayerState.ActiveWeapon = ResolveWeaponProfile(ActiveWeaponId);
}

// =============================================================================
// Dynamic Hanoi 1946 Wall-Breach (NH_Breach_* / SH_Breach_*) NavMesh Flanking
// =============================================================================

bool UP54SquadCoordinatorSubsystem::NotifyWallBreached(
	FName BreachWallId,
	FVector BreachWorldPosCm,
	float BreachWidthCm)
{
	if (BreachWallId.IsNone())
	{
		return false;
	}

	const std::string WallIdStd = ToStdString(BreachWallId.ToString());
	Project54::AI::Vec3 KernelCenter = ToKernelVec(BreachWorldPosCm);
	float ActualWidthCm = BreachWidthCm;

	bool bKernelBreached = TacticalWorld.BreachWall(WallIdStd, &KernelCenter, &ActualWidthCm);
	if (!bKernelBreached)
	{
		// Support runtime-spawned Chaos walls even if not pre-indexed in JSON occluders
		if (!TacticalWorld.IsWallBreached(WallIdStd))
		{
			TacticalWorld.BreachedWallIds.push_back(WallIdStd);
			Project54::AI::DoorwayPortal DynamicPortal;
			DynamicPortal.Id = WallIdStd;
			DynamicPortal.Center = KernelCenter;
			DynamicPortal.Normal2D = {1.0f, 0.0f, 0.0f};
			DynamicPortal.WidthCm = FMath::Max(110.0f, BreachWidthCm);
			DynamicPortal.HeightCm = 240.0f;
			DynamicPortal.Act = 1;
			DynamicPortal.IsBreachOpening = true;
			TacticalWorld.Doorways.push_back(DynamicPortal);
		}
		bKernelBreached = true;
	}

	const FVector ResolvedCenterCm = ToUnrealVec(KernelCenter);

	// 1. Trigger UE5 Recast NavMesh DynamicModifiersOnly rebuild around the 125x240cm wall breach (<= 0.15s)
	bool bNavDirtyIssued = false;
	if (UWorld* World = GetWorld())
	{
		if (UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World))
		{
			const FVector HalfExtent(FMath::Max(200.0f, ActualWidthCm * 1.5f), FMath::Max(200.0f, ActualWidthCm * 1.5f), 160.0f);
			const FBox BreachBounds(ResolvedCenterCm - HalfExtent, ResolvedCenterCm + HalfExtent);
			NavSys->AddDirtyArea(BreachBounds, ENavigationDirtyFlag::All);
			bNavDirtyIssued = true;
		}
	}

	// 2. Record breach history (avoid duplicates)
	const bool bAlreadyRecorded = ActiveBreaches.ContainsByPredicate([BreachWallId](const FP54WallBreachRecord& Rec)
	{
		return Rec.BreachWallId == BreachWallId;
	});
	if (!bAlreadyRecorded)
	{
		FP54WallBreachRecord Record;
		Record.BreachWallId = BreachWallId;
		Record.WorldCenterCm = ResolvedCenterCm;
		Record.BreachWidthCm = ActualWidthCm;
		Record.BreachedAtWorldSec = ElapsedSimSec;
		Record.bNavMeshDirtyIssued = bNavDirtyIssued;
		ActiveBreaches.Add(Record);
	}

	// 3. Emit authentic Hanoi 1946 breach callouts & immediately re-evaluate flanking routes
	TriggerBreachFlankReevaluation(BreachWallId, ResolvedCenterCm);
	OnWallBreachNavOpened.Broadcast(BreachWallId, ResolvedCenterCm, ActualWidthCm);

	UE_LOG(
		LogProject54AI,
		Log,
		TEXT("Hanoi 1946 Wall Breach '%s' opened at (%.0f, %.0f, %.0f) Width=%.0fcm (NavDirty=%d)."),
		*BreachWallId.ToString(),
		ResolvedCenterCm.X,
		ResolvedCenterCm.Y,
		ResolvedCenterCm.Z,
		ActualWidthCm,
		bNavDirtyIssued ? 1 : 0);

	return bKernelBreached;
}

bool UP54SquadCoordinatorSubsystem::IsWallBreached(FName BreachWallId) const
{
	if (BreachWallId.IsNone())
	{
		return false;
	}
	return TacticalWorld.IsWallBreached(ToStdString(BreachWallId.ToString()));
}

void UP54SquadCoordinatorSubsystem::TriggerBreachFlankReevaluation(const FName BreachWallId, const FVector& BreachCenterCm)
{
	const Project54::AI::Vec3 BreachPos = ToKernelVec(BreachCenterCm);

	// Allied breach exploit callout ("Duc tuong xong roi! Luon sang!")
	Project54::AI::CalloutEvent AllyBreachEv;
	AllyBreachEv.SpeakerId = "TV_LEADER";
	AllyBreachEv.Faction = Project54::AI::EFaction::VietMinh_PAVN;
	AllyBreachEv.TelegraphId = Project54::AI::CalloutIds::VI_HN46_WallBreach;
	AllyBreachEv.AudioLocId = Project54::AI::CalloutIds::VI_HN46_WallBreach;
	AllyBreachEv.LineText = "Duc tuong xong roi! Luon sang!";
	AllyBreachEv.WorldPos = BreachPos;
	AllyBreachEv.TimestampSec = ElapsedSimSec;
	AllyBreachEv.IsCriticalTelegraph = false;
	AlliedBlackboard.TryEmitCallout(AllyBreachEv, 1.5f, PendingCallouts);

	// Alert French defenders within hearing range of the wall collapse -> acoustic LKP + dynamic flank counterplay
	bool bFrenchAlertEmitted = false;
	const Project54::AI::Vec3 EnemyAnchor = ToKernelVec(GetSquadCentroid(EP54AIFaction::FrenchUnion_CEFEO));
	const int32 EffectiveAct = (ActiveTheater == EP54TheaterId::HillA1_1954) ? ActiveActIndex : 0;

	for (Project54::AI::TacticalAgent& Enemy : EnemyAgents)
	{
		if (!Enemy.IsAlive)
		{
			continue;
		}
		const float DistToBreach = Project54::AI::Vec3::Dist(Enemy.Pos, BreachPos);
		if (DistToBreach <= 3200.0f)
		{
			// Acoustic stimulus ONLY (zero wallhack LOS unless clear visual sightline exists!)
			Enemy.Memory.LastKnownPos = BreachPos;
			Enemy.Memory.LastKnownVelocity = {0.0f, 0.0f, 0.0f};
			Enemy.Memory.LastSeenTimeSec = ElapsedSimSec;
			Enemy.Memory.HasValidLKP = true;
			Enemy.Memory.IsAudioOnlyLKP = !TacticalWorld.HasVisualLOS(Enemy.GetEyePos(), BreachPos);
			Enemy.Memory.HasDirectLOS = !Enemy.Memory.IsAudioOnlyLKP;
			Enemy.FacingDeg = Project54::AI::YawDegFromDir2D(BreachPos - Enemy.Pos);

			if (!bFrenchAlertEmitted)
			{
				Project54::AI::CalloutEvent FrAlert;
				FrAlert.SpeakerId = Enemy.AgentId;
				FrAlert.Faction = Project54::AI::EFaction::FrenchUnion_CEFEO;
				FrAlert.TelegraphId = Project54::AI::CalloutIds::FR_HN46_WallBreach;
				FrAlert.AudioLocId = Project54::AI::CalloutIds::FR_HN46_WallBreach;
				FrAlert.LineText = "Ils passent par les murs! Repli!";
				FrAlert.WorldPos = Enemy.Pos;
				FrAlert.TimestampSec = ElapsedSimSec;
				FrAlert.IsCriticalTelegraph = true;
				bFrenchAlertEmitted = EnemyBlackboard.TryEmitCallout(FrAlert, 0.0f, PendingCallouts);
			}

			// Re-evaluate Flanker cover immediately if off cooldown (never violating >= 2.5s CoverSwitchCooldown!)
			if (Enemy.Role == Project54::AI::ESquadRole::Flanker &&
			    EnemyBlackboard.CanSwitchCover(Enemy.AgentId, ElapsedSimSec, false))
			{
				const auto BestBreachCover = Project54::AI::EQSCoverScorer::SelectBestCover(
					Enemy,
					BreachPos,
					EnemyAnchor,
					EffectiveAct,
					TacticalWorld,
					EnemyBlackboard,
					nullptr,
					ElapsedSimSec,
					true);

				if (BestBreachCover.has_value() && BestBreachCover->CoverId != Enemy.ReservedCoverId)
				{
					if (EnemyBlackboard.TryReserveCover(Enemy.AgentId, BestBreachCover->CoverId, ElapsedSimSec, false))
					{
						Enemy.ReservedCoverId = BestBreachCover->CoverId;
						if (const Project54::AI::CoverNode* Node = TacticalWorld.FindCoverById(BestBreachCover->CoverId))
						{
							Enemy.MoveGoalPos = Node->Pos;
							Enemy.HasMoveGoal = true;
							Enemy.State = Project54::AI::EAgentState::FlankingBound;
						}
					}
				}
			}
		}
	}

	// Re-evaluate Allied flankers to push through the newly opened breach lane
	const Project54::AI::Vec3 PrimaryEnemyThreat = ToKernelVec(GetPrimaryThreatLocation(EP54AIFaction::VietMinh_PAVN));
	for (Project54::AI::TacticalAgent& Ally : AlliedAgents)
	{
		if (!Ally.IsAlive)
		{
			continue;
		}
		if (AlliedBlackboard.CanSwitchCover(Ally.AgentId, ElapsedSimSec, false))
		{
			const auto BestCover = Project54::AI::EQSCoverScorer::SelectBestCover(
				Ally,
				PrimaryEnemyThreat,
				PlayerState.Position,
				EffectiveAct,
				TacticalWorld,
				AlliedBlackboard,
				&PlayerState,
				ElapsedSimSec,
				true);

			if (BestCover.has_value() && BestCover->CoverId != Ally.ReservedCoverId)
			{
				if (AlliedBlackboard.TryReserveCover(Ally.AgentId, BestCover->CoverId, ElapsedSimSec, false))
				{
					Ally.ReservedCoverId = BestCover->CoverId;
					if (const Project54::AI::CoverNode* Node = TacticalWorld.FindCoverById(BestCover->CoverId))
					{
						Ally.MoveGoalPos = Node->Pos;
						Ally.HasMoveGoal = true;
						Ally.State = Project54::AI::EAgentState::FlankingBound;
					}
				}
			}
		}
	}

	(void)BreachWallId;
	FlushPendingCallouts();
}

// =============================================================================
// Queries & Kernel Synchronization Helpers
// =============================================================================

float UP54SquadCoordinatorSubsystem::SampleLightingEV100At(FVector WorldLocationCm, bool& bOutIsDarkInterior) const
{
	bool bDark = false;
	const float EV = TacticalWorld.GetTargetEV100At(ToKernelVec(WorldLocationCm), &bDark);
	bOutIsDarkInterior = bDark;
	return EV;
}

FP54CoverScoreResult UP54SquadCoordinatorSubsystem::EvaluateCoverNodeForAgent(
	const FString& AgentId,
	const FString& CoverId,
	FVector ThreatLocationCm) const
{
	FP54CoverScoreResult Result;
	Result.CoverId = CoverId;

	const Project54::AI::TacticalAgent* Agent = FindKernelAgent(AgentId);
	const Project54::AI::CoverNode* Node = TacticalWorld.FindCoverById(ToStdString(CoverId));
	if (Agent == nullptr || Node == nullptr)
	{
		return Result;
	}

	const EP54AIFaction Faction = (Agent->Faction == Project54::AI::EFaction::FrenchUnion_CEFEO)
		? EP54AIFaction::FrenchUnion_CEFEO
		: EP54AIFaction::VietMinh_PAVN;
	const Project54::AI::SquadBlackboard& BB = GetKernelBlackboard(Faction);
	const Project54::AI::Vec3 Anchor = (Faction == EP54AIFaction::VietMinh_PAVN)
		? PlayerState.Position
		: ToKernelVec(GetSquadCentroid(Faction));
	const Project54::AI::PlayerMuzzleState* OptPlayer = (Faction == EP54AIFaction::VietMinh_PAVN) ? &PlayerState : nullptr;

	const Project54::AI::CoverScoreBreakdown Score = Project54::AI::EQSCoverScorer::ScoreCoverNode(
		*Agent,
		*Node,
		ToKernelVec(ThreatLocationCm),
		Anchor,
		TacticalWorld,
		BB,
		OptPlayer);

	Result.CoverLocation = ToUnrealVec(Node->Pos);
	Result.FacingDeg = Node->FacingDeg;
	Result.BlocksThreatLOS = Score.BlocksThreatLOS;
	Result.OptimalWeaponRange = Score.OptimalWeaponRange;
	Result.FlankAngleGain = Score.FlankAngleGain;
	Result.DistancePenalty = Score.DistancePenalty;
	Result.ExposedToFlank = Score.ExposedToFlank;
	Result.SuppressionSafetyBonus = Score.SuppressionSafetyBonus;
	Result.BreachFlankBonus = Score.BreachFlankBonus;
	Result.FlankAngleDeg = Score.FlankAngleDeg;
	Result.TotalScore = Score.TotalScore;
	Result.bValid = Score.Valid;
	return Result;
}

FVector UP54SquadCoordinatorSubsystem::GetSquadCentroid(EP54AIFaction Faction) const
{
	const std::vector<Project54::AI::TacticalAgent>& List =
		(Faction == EP54AIFaction::FrenchUnion_CEFEO) ? EnemyAgents : AlliedAgents;

	FVector Sum = FVector::ZeroVector;
	int32 Count = 0;
	for (const Project54::AI::TacticalAgent& Agent : List)
	{
		if (Agent.IsAlive)
		{
			Sum += ToUnrealVec(Agent.Pos);
			++Count;
		}
	}
	return (Count > 0) ? (Sum / static_cast<double>(Count)) : FVector::ZeroVector;
}

FVector UP54SquadCoordinatorSubsystem::GetPrimaryThreatLocation(EP54AIFaction QueryingFaction) const
{
	if (QueryingFaction == EP54AIFaction::FrenchUnion_CEFEO)
	{
		return ToUnrealVec(PlayerState.Position);
	}

	for (const Project54::AI::TacticalAgent& Enemy : EnemyAgents)
	{
		if (Enemy.IsAlive)
		{
			return ToUnrealVec(Enemy.Pos);
		}
	}

	// Fallback ahead of player aim vector when no enemy pawn is currently registered
	const Project54::AI::Vec3 ForwardPoint = PlayerState.Position + PlayerState.AimForward2D.Normalized2D() * 1800.0f;
	return ToUnrealVec(ForwardPoint);
}

const Project54::AI::SquadBlackboard& UP54SquadCoordinatorSubsystem::GetKernelBlackboard(EP54AIFaction Faction) const noexcept
{
	return (Faction == EP54AIFaction::FrenchUnion_CEFEO) ? EnemyBlackboard : AlliedBlackboard;
}

Project54::AI::SquadBlackboard& UP54SquadCoordinatorSubsystem::GetMutableBlackboard(EP54AIFaction Faction) noexcept
{
	return (Faction == EP54AIFaction::FrenchUnion_CEFEO) ? EnemyBlackboard : AlliedBlackboard;
}

const Project54::AI::TacticalAgent* UP54SquadCoordinatorSubsystem::FindKernelAgent(const FString& AgentId) const
{
	const std::string IdStd = ToStdString(AgentId);
	for (const Project54::AI::TacticalAgent& Agent : EnemyAgents)
	{
		if (Agent.AgentId == IdStd)
		{
			return &Agent;
		}
	}
	for (const Project54::AI::TacticalAgent& Agent : AlliedAgents)
	{
		if (Agent.AgentId == IdStd)
		{
			return &Agent;
		}
	}
	return nullptr;
}

Project54::AI::TacticalAgent* UP54SquadCoordinatorSubsystem::FindMutableKernelAgent(const FString& AgentId)
{
	const std::string IdStd = ToStdString(AgentId);
	for (Project54::AI::TacticalAgent& Agent : EnemyAgents)
	{
		if (Agent.AgentId == IdStd)
		{
			return &Agent;
		}
	}
	for (Project54::AI::TacticalAgent& Agent : AlliedAgents)
	{
		if (Agent.AgentId == IdStd)
		{
			return &Agent;
		}
	}
	return nullptr;
}

Project54::AI::WeaponAIProfile UP54SquadCoordinatorSubsystem::ResolveWeaponProfile(FName WeaponId) const
{
	if (!WeaponId.IsNone())
	{
		const std::string Key = ToStdString(WeaponId.ToString());
		const auto It = WeaponProfiles.find(Key);
		if (It != WeaponProfiles.end())
		{
			return It->second;
		}
	}
	return Project54::AI::WeaponAIProfile::MakeMAS36();
}

void UP54SquadCoordinatorSubsystem::SyncActorsIntoKernel()
{
	auto SyncList = [this](std::vector<Project54::AI::TacticalAgent>& Agents, Project54::AI::SquadBlackboard& BB)
	{
		for (Project54::AI::TacticalAgent& Agent : Agents)
		{
			const FString IdStr = ToUnrealString(Agent.AgentId);
			const TWeakObjectPtr<AP54TacticalAICharacter>* PawnPtr = RegisteredPawns.Find(IdStr);
			AP54TacticalAICharacter* Pawn = (PawnPtr != nullptr) ? PawnPtr->Get() : nullptr;

			if (!IsValid(Pawn) || !Pawn->IsAliveCombatant())
			{
				if (Agent.IsAlive)
				{
					Agent.IsAlive = false;
					BB.ReleaseCoverForAgent(Agent.AgentId);
					Agent.ReservedCoverId.clear();
				}
				continue;
			}

			Agent.Pos = ToKernelVec(Pawn->GetActorLocation());
			Agent.Velocity = ToKernelVec(Pawn->GetVelocity());
			Agent.FacingDeg = static_cast<float>(Pawn->GetActorRotation().Yaw);
			Agent.Suppression = FMath::Max(Agent.Suppression, Pawn->GetSuppressionLevel());
		}
	};

	SyncList(EnemyAgents, EnemyBlackboard);
	SyncList(AlliedAgents, AlliedBlackboard);
}

void UP54SquadCoordinatorSubsystem::PushKernelDecisionsToActors()
{
	auto PushList = [this](const std::vector<Project54::AI::TacticalAgent>& Agents)
	{
		for (const Project54::AI::TacticalAgent& Agent : Agents)
		{
			if (!Agent.IsAlive)
			{
				continue;
			}

			const FString IdStr = ToUnrealString(Agent.AgentId);
			const TWeakObjectPtr<AP54TacticalAICharacter>* PawnPtr = RegisteredPawns.Find(IdStr);
			AP54TacticalAICharacter* Pawn = (PawnPtr != nullptr) ? PawnPtr->Get() : nullptr;
			if (!IsValid(Pawn))
			{
				continue;
			}

			const bool bShouldSprint =
				Agent.State == Project54::AI::EAgentState::EvadingGrenade ||
				Agent.State == Project54::AI::EAgentState::FlankingBound ||
				Agent.State == Project54::AI::EAgentState::YieldingPlayerBarrel ||
				Agent.State == Project54::AI::EAgentState::YieldingDoorway;

			Pawn->ApplyCoordinatorDirective(
				FromKernelRole(Agent.Role),
				FromKernelState(Agent.State),
				FromKernelStance(Agent.Stance),
				ToUnrealString(Agent.ReservedCoverId),
				ToUnrealVec(Agent.MoveGoalPos),
				Agent.HasMoveGoal,
				bShouldSprint,
				Agent.Suppression,
				Project54::AI::HumanizedPerception::ComputeAimSpreadDeg(Agent, ElapsedSimSec),
				Agent.Memory.HasDirectLOS,
				Agent.Memory.Awareness,
				ToUnrealVec(Agent.Memory.GetBoundedSuppressTarget(ElapsedSimSec)));
		}
	};

	PushList(EnemyAgents);
	PushList(AlliedAgents);
}

void UP54SquadCoordinatorSubsystem::FlushPendingCallouts()
{
	if (PendingCallouts.empty())
	{
		return;
	}

	std::vector<Project54::AI::CalloutEvent> CalloutsToDispatch;
	CalloutsToDispatch.swap(PendingCallouts);

	UP54AudioSubsystem* AudioSubsystem = nullptr;
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GameInstance = World->GetGameInstance())
		{
			AudioSubsystem = GameInstance->GetSubsystem<UP54AudioSubsystem>();
		}
	}

	for (const Project54::AI::CalloutEvent& Ev : CalloutsToDispatch)
	{
		const FString SpeakerId = ToUnrealString(Ev.SpeakerId);
		const FString TelegraphId = ToUnrealString(Ev.TelegraphId);
		const FString AudioLocId = ToUnrealString(Ev.AudioLocId);
		const FString& LocId = !AudioLocId.IsEmpty() ? AudioLocId : TelegraphId;
		const FVector WorldPos = ToUnrealVec(Ev.WorldPos);

		if (AudioSubsystem != nullptr && !LocId.IsEmpty())
		{
			const TWeakObjectPtr<AP54TacticalAICharacter>* PawnPtr = RegisteredPawns.Find(SpeakerId);
			AP54TacticalAICharacter* CandidatePawn = (PawnPtr != nullptr) ? PawnPtr->Get() : nullptr;
			AP54TacticalAICharacter* SpeakerPawn = IsValid(CandidatePawn) ? CandidatePawn : nullptr;

			AudioSubsystem->PlayTacticalCallout(
				FName(*LocId),
				SpeakerPawn,
				WorldPos,
				Ev.IsCriticalTelegraph);
		}

		OnSquadCalloutTriggered.Broadcast(
			SpeakerId,
			TelegraphId,
			AudioLocId,
			WorldPos,
			Ev.IsCriticalTelegraph);
	}
}

// =============================================================================
// Static Type Conversion Utilities
// =============================================================================

Project54::AI::Vec3 UP54SquadCoordinatorSubsystem::ToKernelVec(const FVector& InVec) noexcept
{
	return Project54::AI::Vec3{
		static_cast<float>(InVec.X),
		static_cast<float>(InVec.Y),
		static_cast<float>(InVec.Z)
	};
}

FVector UP54SquadCoordinatorSubsystem::ToUnrealVec(const Project54::AI::Vec3& InVec) noexcept
{
	return FVector(InVec.X, InVec.Y, InVec.Z);
}

Project54::AI::EFaction UP54SquadCoordinatorSubsystem::ToKernelFaction(EP54AIFaction InFaction) noexcept
{
	return (InFaction == EP54AIFaction::VietMinh_PAVN)
		? Project54::AI::EFaction::VietMinh_PAVN
		: Project54::AI::EFaction::FrenchUnion_CEFEO;
}

Project54::AI::EArchetype UP54SquadCoordinatorSubsystem::ToKernelArchetype(EP54AIArchetype InArchetype) noexcept
{
	switch (InArchetype)
	{
	case EP54AIArchetype::SQ_Leader:              return Project54::AI::EArchetype::SQ_LEADER;
	case EP54AIArchetype::SQ_Sapper:              return Project54::AI::EArchetype::SQ_SAPPER;
	case EP54AIArchetype::SQ_Support:             return Project54::AI::EArchetype::SQ_SUPPORT;
	case EP54AIArchetype::FR_01_TrenchRifleman:   return Project54::AI::EArchetype::FR_01_TrenchRifleman;
	case EP54AIArchetype::FR_02_TrenchSweeper:    return Project54::AI::EArchetype::FR_02_TrenchSweeper;
	case EP54AIArchetype::FR_03_BunkerSuppressor: return Project54::AI::EArchetype::FR_03_BunkerSuppressor;
	case EP54AIArchetype::FR_04_GarrisonNCO:      return Project54::AI::EArchetype::FR_04_GarrisonNCO;
	}
	return Project54::AI::EArchetype::FR_01_TrenchRifleman;
}

Project54::AI::EStance UP54SquadCoordinatorSubsystem::ToKernelStance(EP54AIStance InStance) noexcept
{
	switch (InStance)
	{
	case EP54AIStance::Standing:  return Project54::AI::EStance::Standing;
	case EP54AIStance::Crouching: return Project54::AI::EStance::Crouching;
	case EP54AIStance::Prone:     return Project54::AI::EStance::Prone;
	}
	return Project54::AI::EStance::Standing;
}

EP54AISquadRole UP54SquadCoordinatorSubsystem::FromKernelRole(Project54::AI::ESquadRole InRole) noexcept
{
	switch (InRole)
	{
	case Project54::AI::ESquadRole::Unassigned:     return EP54AISquadRole::Unassigned;
	case Project54::AI::ESquadRole::Suppressor:     return EP54AISquadRole::Suppressor;
	case Project54::AI::ESquadRole::Flanker:        return EP54AISquadRole::Flanker;
	case Project54::AI::ESquadRole::PointEscort:    return EP54AISquadRole::PointEscort;
	case Project54::AI::ESquadRole::Overwatch:      return EP54AISquadRole::Overwatch;
	case Project54::AI::ESquadRole::EvadingGrenade: return EP54AISquadRole::EvadingGrenade;
	}
	return EP54AISquadRole::Unassigned;
}

EP54AIAgentState UP54SquadCoordinatorSubsystem::FromKernelState(Project54::AI::EAgentState InState) noexcept
{
	switch (InState)
	{
	case Project54::AI::EAgentState::IdleHold:             return EP54AIAgentState::IdleHold;
	case Project54::AI::EAgentState::MovingToCover:        return EP54AIAgentState::MovingToCover;
	case Project54::AI::EAgentState::InCoverPeeking:       return EP54AIAgentState::InCoverPeeking;
	case Project54::AI::EAgentState::SuppressingLKP:       return EP54AIAgentState::SuppressingLKP;
	case Project54::AI::EAgentState::FlankingBound:        return EP54AIAgentState::FlankingBound;
	case Project54::AI::EAgentState::PinnedDucking:        return EP54AIAgentState::PinnedDucking;
	case Project54::AI::EAgentState::EvadingGrenade:       return EP54AIAgentState::EvadingGrenade;
	case Project54::AI::EAgentState::Reloading:            return EP54AIAgentState::Reloading;
	case Project54::AI::EAgentState::YieldingPlayerBarrel: return EP54AIAgentState::YieldingPlayerBarrel;
	case Project54::AI::EAgentState::YieldingDoorway:      return EP54AIAgentState::YieldingDoorway;
	}
	return EP54AIAgentState::IdleHold;
}

EP54AIStance UP54SquadCoordinatorSubsystem::FromKernelStance(Project54::AI::EStance InStance) noexcept
{
	switch (InStance)
	{
	case Project54::AI::EStance::Standing:  return EP54AIStance::Standing;
	case Project54::AI::EStance::Crouching: return EP54AIStance::Crouching;
	case Project54::AI::EStance::Prone:     return EP54AIStance::Prone;
	}
	return EP54AIStance::Standing;
}
