// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Audio/P54AudioSubsystem.h"

#include "Project54.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/EngineTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "UObject/SoftObjectPath.h"

#include <cmath>

namespace
{
	// Matches Config/DefaultEngine.ini: +DefaultChannelResponses=(Channel=ECC_GameTraceChannel3, ..., Name="AcousticOcclusion")
	constexpr ECollisionChannel kAcousticOcclusionChannel = ECC_GameTraceChannel3;

	// Volumetric Steam Audio source radius (cm) matching audio-architecture-fmod-steamaudio.md Sec 4.2
	constexpr float kVolumetricSourceRadiusCm = 35.0f;

	// Player chest harness to muzzle nominal distance (m)
	constexpr float kPlayerChestToMuzzleMeters = 0.55f;

	// Acoustic enclosure probe length (cm) and smoothing time constant (sec)
	constexpr float kEnclosureProbeLengthCm = 1200.0f;
	constexpr float kEnclosureInterpSpeed   = 6.67f; // ~0.15s smoothing

	FP54SteamAudioOcclusionSample MakeClearOcclusionSample(float DistanceMeters)
	{
		FP54SteamAudioOcclusionSample ClearSample;
		ClearSample.DistanceMeters = DistanceMeters;
		ClearSample.WallOcclusion01 = 0.0f;
		ClearSample.TransmissionLow01 = 1.0f;
		ClearSample.TransmissionMid01 = 1.0f;
		ClearSample.TransmissionHigh01 = 1.0f;
		ClearSample.EffectiveLowPassHz = UP54AudioSubsystem::kAudioMaxFrequencyHz;
		ClearSample.OcclusionAttenuationDb = 0.0f;
		ClearSample.OccludingSurface = EP54AcousticSurfaceType::None;
		ClearSample.RaysBlocked = 0;
		ClearSample.RaysCast = 0;
		return ClearSample;
	}

	float ComputeLogarithmicCutoffHz(float MinCutoffHz, float MaxCutoffHz, float RemainingIntensity01)
	{
		const float SafeMin = FMath::Clamp(MinCutoffHz, 60.0f, MaxCutoffHz);
		const float ClampedRem = FMath::Clamp(RemainingIntensity01, 0.0f, 1.0f);
		const float RecoveryProgress = 1.0f - ClampedRem;
		const float Ratio = MaxCutoffHz / SafeMin;
		return SafeMin * FMath::Pow(Ratio, RecoveryProgress);
	}
}

void UP54AudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	ChestMicState = FP54ChestMicDSPState();
	ChestMicState.CeilingDbfs = kChestMicCeilingDbfs;
	ChestMicState.CeilingLinear = kChestMicCeilingLinear;
	ChestMicState.SaturationThresholdSplDb = kChestMicThresholdSplDb;
	ChestMicState.NearFieldRadiusMeters = kChestMicNearFieldRadiusM;

	TinnitusState = FP54TinnitusState();
	TinnitusState.bSafeFilterEnabled = bTinnitusSafeFilter;
	TinnitusState.DurationSec = kTinnitusDefaultDurationSec;
	TinnitusState.CurrentLowPassCutoffHz = kAudioMaxFrequencyHz;

	RegisterDefaultSteamAudioMaterials();
	RegisterDefaultRoomAcousticProfiles();
	RegisterDefaultWeaponAcousticSpecs();
	RegisterDefaultImpactAndExplosionMetaSounds();

	const bool bLoadedLoc = LoadCalloutLocalizationTable(FString());
	bIsSubsystemInitialized = true;

	UE_LOG(
		LogProject54Audio,
		Log,
		TEXT("UP54AudioSubsystem initialized | Weapons=%d | RoomProfiles=%d | Materials=%d | Callouts=%d (Loaded=%s) | TinnitusSafeFilter=%s"),
		WeaponAcousticSpecs.Num(),
		RoomAcousticProfiles.Num(),
		SteamAudioMaterials.Num(),
		CalloutRegistry.Num(),
		bLoadedLoc ? TEXT("true") : TEXT("false"),
		bTinnitusSafeFilter ? TEXT("ON (180Hz Underwater Safe)") : TEXT("OFF (4.2kHz Authentic)"));
}

void UP54AudioSubsystem::Deinitialize()
{
	bIsSubsystemInitialized = false;

	if (IsValid(PersistentTinnitusComponent))
	{
		PersistentTinnitusComponent->Stop();
		PersistentTinnitusComponent = nullptr;
	}

	ActiveSpatialComponents.Reset();
	ActiveSubtitles.Reset();
	SpeakerLastCalloutTimeSec.Reset();
	CalloutRegistry.Reset();
	ExplosionMetaSounds.Reset();
	SurfaceImpactMetaSounds.Reset();
	WeaponAcousticSpecs.Reset();
	RoomAcousticProfiles.Reset();
	SteamAudioMaterials.Reset();

	Super::Deinitialize();
}

TStatId UP54AudioSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UP54AudioSubsystem, STATGROUP_Tickables);
}

bool UP54AudioSubsystem::IsTickable() const
{
	return bIsSubsystemInitialized && !IsTemplate() && (GetTickableGameObjectWorld() != nullptr);
}

UWorld* UP54AudioSubsystem::GetTickableGameObjectWorld() const
{
	const UGameInstance* GameInst = GetGameInstance();
	return GameInst ? GameInst->GetWorld() : nullptr;
}

void UP54AudioSubsystem::Tick(float DeltaTime)
{
	if (DeltaTime <= 0.0f || !bIsSubsystemInitialized)
	{
		return;
	}

	const float ClampedDt = FMath::Min(DeltaTime, 0.1f);
	SubsystemElapsedSec += static_cast<double>(ClampedDt);
	FrameSteamAudioRaysUsed = 0;

	FVector ListenerPos = FVector::ZeroVector;
	FVector ListenerFwd = FVector::ForwardVector;
	FVector ListenerRight = FVector::RightVector;
	if (GetListenerTransform(ListenerPos, ListenerFwd, ListenerRight))
	{
		SampleListenerEnclosure(ListenerPos, ClampedDt);
	}

	UpdateChestMicEnvelope(ClampedDt);
	UpdateTinnitusRecovery(ClampedDt);
	UpdateActiveSubtitles(ClampedDt);
	PruneAndSyncActiveAudioComponents();
}

// -----------------------------------------------------------------------------
// Default Registrations (100% Free Pipeline — Steam Audio + MetaSounds + FMOD)
// -----------------------------------------------------------------------------

void UP54AudioSubsystem::RegisterDefaultSteamAudioMaterials()
{
	SteamAudioMaterials.Reset();

	auto AddMat = [this](
		EP54AcousticSurfaceType Type,
		float AbsL, float AbsM, float AbsH,
		float Scat,
		float TransL, float TransM, float TransH,
		float BaseAttenDb)
	{
		FP54SteamAudioMaterialProfile Mat;
		Mat.SurfaceType = Type;
		Mat.AbsorptionLow = AbsL;
		Mat.AbsorptionMid = AbsM;
		Mat.AbsorptionHigh = AbsH;
		Mat.Scattering = Scat;
		Mat.TransmissionLow = TransL;
		Mat.TransmissionMid = TransM;
		Mat.TransmissionHigh = TransH;
		Mat.BaseOcclusionAttenuationDb = BaseAttenDb;
		SteamAudioMaterials.Add(Type, Mat);
	};

	// Matched 1:1 with design/audio-ui/sfx-manifest.json & penetration-matrix.json
	AddMat(EP54AcousticSurfaceType::Wood,                     0.15f, 0.11f, 0.10f, 0.25f, 0.22f, 0.10f, 0.040f, -10.5f);
	AddMat(EP54AcousticSurfaceType::ColonialBrick,            0.03f, 0.04f, 0.07f, 0.15f, 0.06f, 0.02f, 0.008f, -16.5f);
	AddMat(EP54AcousticSurfaceType::WetMudSandbag,            0.45f, 0.62f, 0.78f, 0.75f, 0.04f, 0.015f, 0.004f, -18.5f);
	AddMat(EP54AcousticSurfaceType::BunkerConcrete,           0.02f, 0.03f, 0.05f, 0.10f, 0.02f, 0.008f, 0.002f, -21.0f);
	AddMat(EP54AcousticSurfaceType::CorrugatedIron,           0.18f, 0.09f, 0.06f, 0.30f, 0.30f, 0.18f, 0.120f,  -8.0f);
	AddMat(EP54AcousticSurfaceType::ColonialPlasterBrick1946, 0.04f, 0.05f, 0.08f, 0.18f, 0.10f, 0.04f, 0.015f, -13.5f);
	AddMat(EP54AcousticSurfaceType::BarricadeTimberFurniture, 0.16f, 0.13f, 0.12f, 0.28f, 0.28f, 0.14f, 0.060f,  -9.0f);
	AddMat(EP54AcousticSurfaceType::LightTankArmor,           0.01f, 0.01f, 0.02f, 0.08f, 0.01f, 0.004f, 0.001f, -24.0f);
}

void UP54AudioSubsystem::RegisterDefaultRoomAcousticProfiles()
{
	RoomAcousticProfiles.Reset();

	auto AddProfile = [this](
		EP54AcousticEnvironmentProfile Type,
		const TCHAR* Id,
		float RT60, float RT60L, float RT60M, float RT60H,
		float Flutter, float PreDelayMs, float WetSend, float OverpressureDb,
		EP54AcousticSurfaceType DominantSurf)
	{
		FP54RoomAcousticProfile P;
		P.ProfileType = Type;
		P.ProfileId = FName(Id);
		P.RT60Sec = RT60;
		P.RT60LowSec = RT60L;
		P.RT60MidSec = RT60M;
		P.RT60HighSec = RT60H;
		P.FlutterEchoIntensity = Flutter;
		P.EarlyReflectionPreDelayMs = PreDelayMs;
		P.WetReverbSendGain = WetSend;
		P.IndoorOverpressureBoostDb = OverpressureDb;
		P.DominantSurface = DominantSurf;
		RoomAcousticProfiles.Add(Type, P);
	};

	// Core 3 comparative profiles locked in metasounds-chestmic-spec.md Sec 4.1
	AddProfile(
		EP54AcousticEnvironmentProfile::Hanoi1946_ColonialBrickShophouse,
		TEXT("Hanoi1946_ColonialBrickShophouse"),
		0.65f, 0.72f, 0.65f, 0.54f,
		0.82f, 9.0f, 0.72f, 5.5f,
		EP54AcousticSurfaceType::ColonialPlasterBrick1946);

	AddProfile(
		EP54AcousticEnvironmentProfile::HillA1_WetRedClayTrench,
		TEXT("HillA1_WetRedClayTrench"),
		0.28f, 0.36f, 0.28f, 0.16f,
		0.12f, 14.0f, 0.22f, 0.8f,
		EP54AcousticSurfaceType::WetMudSandbag);

	AddProfile(
		EP54AcousticEnvironmentProfile::HamNgam_ResonantMasonryBunker,
		TEXT("HamNgam_ResonantMasonryBunker"),
		1.15f, 1.42f, 1.15f, 0.88f,
		0.68f, 11.0f, 0.90f, 6.0f,
		EP54AcousticSurfaceType::BunkerConcrete);

	// Supplementary theater profiles
	AddProfile(
		EP54AcousticEnvironmentProfile::HillA1_TimberPillbox,
		TEXT("HillA1_TimberPillbox"),
		0.48f, 0.54f, 0.48f, 0.39f,
		0.55f, 7.5f, 0.64f, 4.8f,
		EP54AcousticSurfaceType::Wood);

	AddProfile(
		EP54AcousticEnvironmentProfile::Hanoi1946_WetBoulevard,
		TEXT("Hanoi1946_WetBoulevard"),
		0.44f, 0.50f, 0.44f, 0.34f,
		0.48f, 18.0f, 0.36f, 1.2f,
		EP54AcousticSurfaceType::ColonialBrick);

	AddProfile(
		EP54AcousticEnvironmentProfile::AA37_OpenClayPit,
		TEXT("AA37_OpenClayPit"),
		0.34f, 0.42f, 0.34f, 0.20f,
		0.15f, 16.0f, 0.25f, 1.0f,
		EP54AcousticSurfaceType::WetMudSandbag);
}

void UP54AudioSubsystem::RegisterDefaultWeaponAcousticSpecs()
{
	WeaponAcousticSpecs.Reset();

	auto AddWpn = [this](
		const TCHAR* Id,
		float VelocityMPS,
		float LoudnessDb,
		bool bSupersonic,
		float DriveOut,
		float DriveIn,
		float TinnitusRadCm,
		const TCHAR* FMODEv,
		const TCHAR* MetaSoundPath)
	{
		FP54WeaponAcousticSpec Spec;
		Spec.WeaponId = FName(Id);
		Spec.MuzzleVelocityMPS = VelocityMPS;
		Spec.LoudnessDbAt1M = LoudnessDb;
		Spec.bSupersonic = bSupersonic;
		Spec.ChestMicDriveOutdoor = DriveOut;
		Spec.ChestMicDriveIndoor = DriveIn;
		Spec.TinnitusTriggerRadiusCm = TinnitusRadCm;
		Spec.PrimaryFMODEvent = FMODEv;
		Spec.MetaSoundAssetPath = MetaSoundPath;
		Spec.MetaSoundOverride = TSoftObjectPtr<USoundBase>(FSoftObjectPath(MetaSoundPath));
		WeaponAcousticSpecs.Add(Spec.WeaponId, Spec);
	};

	// Locked 5 Hill A1 weapons + 7 full-campaign weapons + PU sniper variant (13 total)
	AddWpn(TEXT("WPN_MosinM44"),         820.0f, 164.0f, true,  0.65f, 0.90f,    0.0f, TEXT("event:/Weapons/WPN_MosinM44/Fire"),           TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_MosinM44_Fire.MSS_WPN_MosinM44_Fire"));
	AddWpn(TEXT("WPN_MosinM9130_PU"),    865.0f, 162.5f, true,  0.60f, 0.86f,    0.0f, TEXT("event:/Weapons/WPN_MosinM9130_PU/Fire"),      TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_MosinM9130_PU_Fire.MSS_WPN_MosinM9130_PU_Fire"));
	AddWpn(TEXT("WPN_MAT49"),            390.0f, 154.0f, true,  0.35f, 0.60f,    0.0f, TEXT("event:/Weapons/WPN_MAT49/Fire"),              TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_MAT49_Fire.MSS_WPN_MAT49_Fire"));
	AddWpn(TEXT("WPN_PPSh41"),           488.0f, 158.0f, true,  0.50f, 0.78f,    0.0f, TEXT("event:/Weapons/WPN_PPSh41/Fire"),             TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_PPSh41_Fire.MSS_WPN_PPSh41_Fire"));
	AddWpn(TEXT("WPN_MAS36"),            820.0f, 162.0f, true,  0.45f, 0.72f,    0.0f, TEXT("event:/Weapons/WPN_MAS36/Fire"),              TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_MAS36_Fire.MSS_WPN_MAS36_Fire"));
	AddWpn(TEXT("WPN_OF37_ThuPhao"),       0.0f, 178.0f, false, 0.80f, 0.95f,  800.0f, TEXT("event:/Weapons/WPN_OF37_ThuPhao/Detonate"),   TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_OF37_ThuPhao_Detonate.MSS_WPN_OF37_ThuPhao_Detonate"));
	AddWpn(TEXT("WPN_StenMkII"),         365.0f, 153.0f, true,  0.32f, 0.58f,    0.0f, TEXT("event:/Weapons/WPN_StenMkII/Fire"),           TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_StenMkII_Fire.MSS_WPN_StenMkII_Fire"));
	AddWpn(TEXT("WPN_FM2429_LMG"),       820.0f, 165.0f, true,  0.68f, 0.92f,    0.0f, TEXT("event:/Weapons/WPN_FM2429_LMG/Fire"),         TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_FM2429_LMG_Fire.MSS_WPN_FM2429_LMG_Fire"));
	AddWpn(TEXT("WPN_M1Carbine"),        607.0f, 156.0f, true,  0.42f, 0.68f,    0.0f, TEXT("event:/Weapons/WPN_M1Carbine/Fire"),          TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_M1Carbine_Fire.MSS_WPN_M1Carbine_Fire"));
	AddWpn(TEXT("WPN_RubyPistol"),       305.0f, 148.0f, false, 0.22f, 0.45f,    0.0f, TEXT("event:/Weapons/WPN_RubyPistol/Fire"),         TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_RubyPistol_Fire.MSS_WPN_RubyPistol_Fire"));
	AddWpn(TEXT("WPN_BomBaCang"),          0.0f, 188.0f, false, 0.92f, 1.00f, 1200.0f, TEXT("event:/Weapons/WPN_BomBaCang/Detonate"),      TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_BomBaCang_Detonate.MSS_WPN_BomBaCang_Detonate"));
	AddWpn(TEXT("WPN_BangaloreTorpedo"),   0.0f, 190.0f, false, 0.94f, 1.00f, 1400.0f, TEXT("event:/Weapons/WPN_BangaloreTorpedo/Detonate"), TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_BangaloreTorpedo_Detonate.MSS_WPN_BangaloreTorpedo_Detonate"));
	AddWpn(TEXT("WPN_AA37mm_M1939"),     880.0f, 182.0f, true,  0.88f, 1.00f,  550.0f, TEXT("event:/Weapons/WPN_AA37mm_M1939/Fire"),       TEXT("/Game/Audio/MetaSounds/Weapons/MSS_WPN_AA37mm_M1939_Fire.MSS_WPN_AA37mm_M1939_Fire"));
}

void UP54AudioSubsystem::RegisterDefaultImpactAndExplosionMetaSounds()
{
	SurfaceImpactMetaSounds.Reset();
	ExplosionMetaSounds.Reset();

	auto AddSurfaceImpact = [this](EP54AcousticSurfaceType SurfaceType, const TCHAR* MetaSoundPath)
	{
		SurfaceImpactMetaSounds.Add(SurfaceType, TSoftObjectPtr<USoundBase>(FSoftObjectPath(MetaSoundPath)));
	};

	// Synchronized 1:1 with Config/DefaultEngine.ini SurfaceType1..SurfaceType8 & SteamAudioMaterials
	AddSurfaceImpact(EP54AcousticSurfaceType::Wood,                     TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_Wood.MSS_IMP_Wood"));
	AddSurfaceImpact(EP54AcousticSurfaceType::ColonialBrick,            TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_ColonialBrick.MSS_IMP_ColonialBrick"));
	AddSurfaceImpact(EP54AcousticSurfaceType::WetMudSandbag,            TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_WetMudSandbag.MSS_IMP_WetMudSandbag"));
	AddSurfaceImpact(EP54AcousticSurfaceType::BunkerConcrete,           TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_BunkerConcrete.MSS_IMP_BunkerConcrete"));
	AddSurfaceImpact(EP54AcousticSurfaceType::CorrugatedIron,           TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_CorrugatedIron.MSS_IMP_CorrugatedIron"));
	AddSurfaceImpact(EP54AcousticSurfaceType::ColonialPlasterBrick1946, TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_ColonialPlasterBrick1946.MSS_IMP_ColonialPlasterBrick1946"));
	AddSurfaceImpact(EP54AcousticSurfaceType::BarricadeTimberFurniture, TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_BarricadeTimberFurniture.MSS_IMP_BarricadeTimberFurniture"));
	AddSurfaceImpact(EP54AcousticSurfaceType::LightTankArmor,           TEXT("/Game/Audio/MetaSounds/Impacts/MSS_IMP_LightTankArmor.MSS_IMP_LightTankArmor"));

	// Standalone non-weapon explosions (weapon ordnance detonations resolve via WeaponAcousticSpecs.MetaSoundOverride)
	ExplosionMetaSounds.Add(
		FName(TEXT("TNT_960kg_Detonation")),
		TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/MetaSounds/Explosions/MSS_EXP_TNT_960kg_Detonation.MSS_EXP_TNT_960kg_Detonation"))));
	ExplosionMetaSounds.Add(
		FName(TEXT("Mortar_81mm_Incoming")),
		TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/MetaSounds/Explosions/MSS_EXP_Mortar_81mm_Incoming.MSS_EXP_Mortar_81mm_Incoming"))));
}

// -----------------------------------------------------------------------------
// Callout Localization JSON Loader (69 Hill A1 + 24 Campaign Extension = 93)
// -----------------------------------------------------------------------------

bool UP54AudioSubsystem::LoadCalloutLocalizationTable(const FString& OptionalAbsoluteJsonPath)
{
	TArray<FString> CandidatePaths;
	if (!OptionalAbsoluteJsonPath.IsEmpty())
	{
		CandidatePaths.Add(OptionalAbsoluteJsonPath);
	}
	CandidatePaths.Add(FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT("../../design/audio-ui/callout-localization-vi-fr.json"))));
	CandidatePaths.Add(FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/Audio/callout-localization-vi-fr.json"))));
	CandidatePaths.Add(FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT("design/audio-ui/callout-localization-vi-fr.json"))));

	FString ResolvedPath;
	for (const FString& Candidate : CandidatePaths)
	{
		if (FPaths::FileExists(Candidate))
		{
			ResolvedPath = Candidate;
			break;
		}
	}

	if (ResolvedPath.IsEmpty())
	{
		UE_LOG(LogProject54Audio, Warning, TEXT("callout-localization-vi-fr.json not found across %d search paths."), CandidatePaths.Num());
		return false;
	}

	FString RawJson;
	if (!FFileHelper::LoadFileToString(RawJson, *ResolvedPath))
	{
		UE_LOG(LogProject54Audio, Error, TEXT("Failed to read callout localization file: %s"), *ResolvedPath);
		return false;
	}

	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(RawJson);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		UE_LOG(LogProject54Audio, Error, TEXT("Failed to parse JSON in %s"), *ResolvedPath);
		return false;
	}

	CalloutRegistry.Reset();
	int32 LoadedCount = 0;

	const TArray<TSharedPtr<FJsonValue>>* BaseEntries = nullptr;
	if (RootObj->TryGetArrayField(TEXT("entries"), BaseEntries) && BaseEntries)
	{
		ParseCalloutEntriesArray(*BaseEntries, TEXT("VO_HillA1_VS.bank"), LoadedCount);
	}

	FString ExtensionBank = TEXT("VO_Campaign_Expansion.bank");
	RootObj->TryGetStringField(TEXT("campaign_extension_bank"), ExtensionBank);

	const TArray<TSharedPtr<FJsonValue>>* CampaignEntries = nullptr;
	if (RootObj->TryGetArrayField(TEXT("campaign_extension_entries"), CampaignEntries) && CampaignEntries)
	{
		ParseCalloutEntriesArray(*CampaignEntries, ExtensionBank, LoadedCount);
	}

	UE_LOG(
		LogProject54Audio,
		Log,
		TEXT("Loaded %d tactical callout localization entries from %s"),
		LoadedCount,
		*ResolvedPath);

	return LoadedCount > 0;
}

bool UP54AudioSubsystem::ParseCalloutEntriesArray(
	const TArray<TSharedPtr<FJsonValue>>& JsonArray,
	const FString& DefaultBankName,
	int32& InOutLoadedCount)
{
	for (const TSharedPtr<FJsonValue>& Val : JsonArray)
	{
		const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
		if (!Obj.IsValid())
		{
			continue;
		}

		FString LocIdStr;
		if (!Obj->TryGetStringField(TEXT("loc_id"), LocIdStr) || LocIdStr.IsEmpty())
		{
			continue;
		}

		FP54CalloutLocalizationEntry Entry;
		Entry.LocId = FName(*LocIdStr);
		Obj->TryGetStringField(TEXT("category"), Entry.Category);
		Obj->TryGetStringField(TEXT("chapter_scope"), Entry.ChapterScope);
		if (!Obj->TryGetStringField(TEXT("bank"), Entry.BankName))
		{
			Entry.BankName = DefaultBankName;
		}
		Obj->TryGetStringField(TEXT("fmod_event"), Entry.FMODEventPath);
		Obj->TryGetStringField(TEXT("metasound_asset"), Entry.MetaSoundAssetPath);
		Obj->TryGetStringField(TEXT("bus"), Entry.BusPath);
		Obj->TryGetStringField(TEXT("speaker"), Entry.Speaker);

		FString FactionStr;
		if (Obj->TryGetStringField(TEXT("faction"), FactionStr))
		{
			Entry.Faction = ParseFactionString(FactionStr);
		}

		FString PriorityStr;
		if (Obj->TryGetStringField(TEXT("priority"), PriorityStr))
		{
			Entry.Priority = ParsePriorityString(PriorityStr);
		}

		double CooldownVal = 4.0;
		if (Obj->TryGetNumberField(TEXT("cooldown_sec"), CooldownVal))
		{
			Entry.CooldownSec = static_cast<float>(CooldownVal);
		}

		double OcclFloorVal = -18.0;
		if (Obj->TryGetNumberField(TEXT("occlusion_floor_db"), OcclFloorVal))
		{
			Entry.OcclusionFloorDb = static_cast<float>(OcclFloorVal);
		}

		double TelegraphVal = 0.0;
		if (Obj->TryGetNumberField(TEXT("telegraph_window_sec"), TelegraphVal))
		{
			Entry.TelegraphWindowSec = static_cast<float>(TelegraphVal);
		}

		Obj->TryGetStringField(TEXT("orig"), Entry.TextOriginal);
		Obj->TryGetStringField(TEXT("vi"), Entry.TextVI);
		Obj->TryGetStringField(TEXT("en"), Entry.TextEN);
		if (!Obj->TryGetStringField(TEXT("fr"), Entry.TextFR))
		{
			Entry.TextFR = (Entry.Faction == EP54CalloutFaction::CEFEO) ? Entry.TextOriginal : FString();
		}

		if (Entry.MetaSoundAssetPath.IsEmpty())
		{
			Entry.MetaSoundAssetPath = FString::Printf(TEXT("/Game/Audio/MetaSounds/VO/MSS_VO_%s.MSS_VO_%s"), *LocIdStr, *LocIdStr);
		}

		CalloutRegistry.Add(Entry.LocId, MoveTemp(Entry));
		++InOutLoadedCount;
	}

	return true;
}

bool UP54AudioSubsystem::FindCalloutEntry(FName LocId, FP54CalloutLocalizationEntry& OutEntry) const
{
	if (const FP54CalloutLocalizationEntry* Found = CalloutRegistry.Find(LocId))
	{
		OutEntry = *Found;
		return true;
	}
	return false;
}

// -----------------------------------------------------------------------------
// 5-Layer Gunshot, Mechanical Foley, Bullet Passby, Impacts & Explosions
// -----------------------------------------------------------------------------

UAudioComponent* UP54AudioSubsystem::PlayWeaponFire5Layer(
	FName WeaponId,
	const FVector& MuzzleWorldPos,
	bool bIsPlayerWeapon,
	EP54AcousticSurfaceType GroundSurfaceForCasings)
{
	const FP54WeaponAcousticSpec* SpecPtr = WeaponAcousticSpecs.Find(WeaponId);
	FP54WeaponAcousticSpec FallbackSpec;
	if (!SpecPtr)
	{
		FallbackSpec.WeaponId = WeaponId;
		FallbackSpec.PrimaryFMODEvent = FString::Printf(TEXT("event:/Weapons/%s/Fire"), *WeaponId.ToString());
		SpecPtr = &FallbackSpec;
	}

	const FP54SteamAudioOcclusionSample Occl = bIsPlayerWeapon
		? MakeClearOcclusionSample(kPlayerChestToMuzzleMeters)
		: EvaluateSteamAudioOcclusion(MuzzleWorldPos, -24.0f, true);

	const float EffectiveDistM = bIsPlayerWeapon ? kPlayerChestToMuzzleMeters : Occl.DistanceMeters;
	InjectChestMicSPLImpulse(SpecPtr->LoudnessDbAt1M, EffectiveDistM, Occl.WallOcclusion01);

	const float TargetWeaponDrive = FMath::Lerp(SpecPtr->ChestMicDriveOutdoor, SpecPtr->ChestMicDriveIndoor, SmoothedIsIndoor01);
	if (bIsPlayerWeapon && TargetWeaponDrive > ChestMicState.MicClipDrive01)
	{
		ChestMicState.MicClipDrive01 = FMath::Clamp(TargetWeaponDrive, 0.0f, 1.0f);
		ChestMicState.PreGainMultiplier = 1.0f + 4.5f * FMath::Pow(ChestMicState.MicClipDrive01, 1.35f);
		ChestMicState.AGCDuckGainDb = -9.0f * ChestMicState.MicClipDrive01;
		ChestMicState.bSaturationActive = ChestMicState.MicClipDrive01 > 0.01f;
		OnChestMicDSPUpdated.Broadcast(ChestMicState);
	}

	UAudioComponent* SpawnedComp = nullptr;
	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (ActiveSpatialComponents.Num() < kMaxRealVoicesBudget)
		{
			USoundBase* SoundAsset = SpecPtr->MetaSoundOverride.Get();
			if (!SoundAsset && !SpecPtr->MetaSoundOverride.IsNull())
			{
				SoundAsset = SpecPtr->MetaSoundOverride.LoadSynchronous();
			}

			if (SoundAsset)
			{
				const float LinearAtten = FMath::Pow(10.0f, Occl.OcclusionAttenuationDb / 20.0f);
				SpawnedComp = UGameplayStatics::SpawnSoundAtLocation(
					World,
					SoundAsset,
					MuzzleWorldPos,
					FRotator::ZeroRotator,
					FMath::Clamp(LinearAtten, 0.02f, 1.0f),
					1.0f,
					0.0f,
					SteamAudioAttenuationAsset,
					nullptr,
					true);

				if (SpawnedComp)
				{
					PushGlobalParametersToComponent(SpawnedComp, &Occl);
					SpawnedComp->SetIntParameter(TEXT("SurfaceType"), static_cast<int32>(GroundSurfaceForCasings));
					SpawnedComp->SetBoolParameter(TEXT("bIsPlayerWeapon"), bIsPlayerWeapon);
					SpawnedComp->SetFloatParameter(TEXT("MuzzleVelocityMPS"), SpecPtr->MuzzleVelocityMPS);
					SpawnedComp->SetFloatParameter(TEXT("LoudnessDb"), SpecPtr->LoudnessDbAt1M);
					SpawnedComp->SetTriggerParameter(TEXT("OnFire5Layer"));
					ActiveSpatialComponents.Add(SpawnedComp);
				}
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		WeaponId,
		SpecPtr->PrimaryFMODEvent,
		MuzzleWorldPos,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);

	if (SpecPtr->TinnitusTriggerRadiusCm > 0.0f)
	{
		const float DistCm = EffectiveDistM * 100.0f;
		if (DistCm <= SpecPtr->TinnitusTriggerRadiusCm)
		{
			const float Severity = FMath::Clamp(1.0f - (DistCm / SpecPtr->TinnitusTriggerRadiusCm), 0.25f, 1.0f);
			TriggerBlastTinnitus(Severity, kTinnitusDefaultDurationSec);
		}
	}

	return SpawnedComp;
}

UAudioComponent* UP54AudioSubsystem::PlayWeaponMechanicalEvent(
	const FString& EventPath,
	const FVector& WorldPos,
	float LoudnessDbAt1M,
	USoundBase* OptionalMetaSoundAsset)
{
	const FP54SteamAudioOcclusionSample Occl = EvaluateSteamAudioOcclusion(WorldPos, -20.0f, false);
	if (LoudnessDbAt1M > kChestMicThresholdSplDb)
	{
		InjectChestMicSPLImpulse(LoudnessDbAt1M, Occl.DistanceMeters, Occl.WallOcclusion01);
	}

	UAudioComponent* SpawnedComp = nullptr;
	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (OptionalMetaSoundAsset && ActiveSpatialComponents.Num() < kMaxRealVoicesBudget)
		{
			const float LinearAtten = FMath::Pow(10.0f, Occl.OcclusionAttenuationDb / 20.0f);
			SpawnedComp = UGameplayStatics::SpawnSoundAtLocation(
				World,
				OptionalMetaSoundAsset,
				WorldPos,
				FRotator::ZeroRotator,
				FMath::Clamp(LinearAtten, 0.05f, 1.0f),
				1.0f,
				0.0f,
				SteamAudioAttenuationAsset,
				nullptr,
				true);

			if (SpawnedComp)
			{
				PushGlobalParametersToComponent(SpawnedComp, &Occl);
				ActiveSpatialComponents.Add(SpawnedComp);
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		FName(*EventPath),
		EventPath,
		WorldPos,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);

	return SpawnedComp;
}

float UP54AudioSubsystem::PlayBulletPassby(
	const FVector& ClosestPointWorld,
	const FVector& ShooterOriginWorld,
	float BulletSpeedMPS,
	bool bIsRifleCaliber)
{
	FVector ListenerPos = FVector::ZeroVector;
	FVector ListenerFwd = FVector::ForwardVector;
	FVector ListenerRight = FVector::RightVector;
	GetListenerTransform(ListenerPos, ListenerFwd, ListenerRight);

	const float DistanceToCPACm = static_cast<float>(FVector::Dist(ListenerPos, ClosestPointWorld));
	const float MaxWhizCm = (BulletSpeedMPS > 870.0f) ? 450.0f : kSupersonicWhizRadiusCm;
	if (DistanceToCPACm > MaxWhizCm)
	{
		return 0.0f;
	}

	const bool bIsSupersonic = BulletSpeedMPS > kSpeedOfSoundMPS;
	const float ShooterDistM = static_cast<float>(FVector::Dist(ListenerPos, ShooterOriginWorld) / 100.0);
	float CrackBeforeBoomDelaySec = 0.0f;
	if (bIsSupersonic && BulletSpeedMPS > 1.0f && ShooterDistM > 0.1f)
	{
		CrackBeforeBoomDelaySec = FMath::Max(0.0f, (ShooterDistM / kSpeedOfSoundMPS) - (ShooterDistM / BulletSpeedMPS));
	}

	const FString EventPath = bIsSupersonic
		? (bIsRifleCaliber ? TEXT("event:/Threats/Supersonic_Snap_Rifle") : TEXT("event:/Threats/Supersonic_Snap_SMG"))
		: TEXT("event:/Threats/Subsonic_Whiz");

	const FP54SteamAudioOcclusionSample Occl = EvaluateSteamAudioOcclusion(ClosestPointWorld, -12.0f, false);

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		USoundBase* PassbyAsset = bIsSupersonic ? BulletSnapMetaSoundAsset.Get() : SubsonicWhizMetaSoundAsset.Get();
		if (PassbyAsset && ActiveSpatialComponents.Num() < kMaxRealVoicesBudget)
		{
			if (UAudioComponent* Comp = UGameplayStatics::SpawnSoundAtLocation(
				World,
				PassbyAsset,
				ClosestPointWorld,
				FRotator::ZeroRotator,
				1.0f,
				1.0f,
				0.0f,
				SteamAudioAttenuationAsset,
				nullptr,
				true))
			{
				PushGlobalParametersToComponent(Comp, &Occl);
				Comp->SetFloatParameter(TEXT("MuzzleVelocityMPS"), BulletSpeedMPS);
				Comp->SetBoolParameter(TEXT("bIsSupersonic"), bIsSupersonic);
				Comp->SetFloatParameter(TEXT("CrackBeforeBoomDelaySec"), CrackBeforeBoomDelaySec);
				ActiveSpatialComponents.Add(Comp);
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		bIsSupersonic ? FName(TEXT("Supersonic_Snap")) : FName(TEXT("Subsonic_Whiz")),
		EventPath,
		ClosestPointWorld,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);

	return CrackBeforeBoomDelaySec;
}

void UP54AudioSubsystem::PlayBulletImpact(
	EP54AcousticSurfaceType SurfaceType,
	const FVector& ImpactWorldPos,
	bool bIsExitPenetration,
	bool bIsRifleCaliber)
{
	FString EventPath;
	switch (SurfaceType)
	{
	case EP54AcousticSurfaceType::Wood:
	case EP54AcousticSurfaceType::BarricadeTimberFurniture:
		EventPath = bIsExitPenetration
			? TEXT("event:/Impacts/Bullets/Penetrate_Wood_Exit")
			: (bIsRifleCaliber ? TEXT("event:/Impacts/Bullets/Rifle_Wood") : TEXT("event:/Impacts/Bullets/SMG_Wood"));
		break;
	case EP54AcousticSurfaceType::ColonialBrick:
	case EP54AcousticSurfaceType::ColonialPlasterBrick1946:
		EventPath = bIsExitPenetration
			? TEXT("event:/Impacts/Bullets/Chip_PlasterDebris")
			: (bIsRifleCaliber ? TEXT("event:/Impacts/Bullets/Rifle_ColonialBrick") : TEXT("event:/Impacts/Bullets/SMG_ColonialBrick"));
		break;
	case EP54AcousticSurfaceType::BunkerConcrete:
		EventPath = bIsExitPenetration
			? TEXT("event:/Impacts/Bullets/Concrete_RicochetWhine")
			: (bIsRifleCaliber ? TEXT("event:/Impacts/Bullets/Rifle_BunkerConcrete") : TEXT("event:/Impacts/Bullets/SMG_BunkerConcrete"));
		break;
	case EP54AcousticSurfaceType::CorrugatedIron:
		EventPath = bIsExitPenetration
			? TEXT("event:/Impacts/Bullets/Metal_SheetPunch")
			: (bIsRifleCaliber ? TEXT("event:/Impacts/Bullets/Rifle_CorrugatedIron") : TEXT("event:/Impacts/Bullets/SMG_CorrugatedIron"));
		break;
	case EP54AcousticSurfaceType::LightTankArmor:
		EventPath = bIsRifleCaliber
			? TEXT("event:/Impacts/Metal/Ricochet")
			: TEXT("event:/Impacts/Metal/BulletHit");
		break;
	case EP54AcousticSurfaceType::WetMudSandbag:
	default:
		EventPath = bIsExitPenetration
			? TEXT("event:/Impacts/Bullets/Sandbag_ClothThud")
			: (bIsRifleCaliber ? TEXT("event:/Impacts/Bullets/Rifle_WetMudSandbag") : TEXT("event:/Impacts/Bullets/SMG_WetMudSandbag"));
		break;
	}

	const FP54SteamAudioOcclusionSample Occl = EvaluateSteamAudioOcclusion(ImpactWorldPos, -20.0f, false);

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (ActiveSpatialComponents.Num() < kMaxRealVoicesBudget)
		{
			auto ResolveRegisteredImpactSound = [this](EP54AcousticSurfaceType TargetSurface) -> USoundBase*
			{
				const TSoftObjectPtr<USoundBase>* SoftImpactPtr = SurfaceImpactMetaSounds.Find(TargetSurface);
				if (!SoftImpactPtr || SoftImpactPtr->IsNull())
				{
					return nullptr;
				}
				USoundBase* LoadedSound = SoftImpactPtr->Get();
				if (!LoadedSound && SoftImpactPtr->ToSoftObjectPath().IsValid())
				{
					LoadedSound = SoftImpactPtr->LoadSynchronous();
				}
				return LoadedSound;
			};

			USoundBase* ImpactSound = ResolveRegisteredImpactSound(SurfaceType);
			if (!ImpactSound)
			{
				EP54AcousticSurfaceType FallbackSurface = EP54AcousticSurfaceType::WetMudSandbag;
				switch (SurfaceType)
				{
				case EP54AcousticSurfaceType::BarricadeTimberFurniture:
					FallbackSurface = EP54AcousticSurfaceType::Wood;
					break;
				case EP54AcousticSurfaceType::ColonialPlasterBrick1946:
					FallbackSurface = EP54AcousticSurfaceType::ColonialBrick;
					break;
				case EP54AcousticSurfaceType::LightTankArmor:
					FallbackSurface = EP54AcousticSurfaceType::CorrugatedIron;
					break;
				default:
					FallbackSurface = EP54AcousticSurfaceType::WetMudSandbag;
					break;
				}

				if (FallbackSurface != SurfaceType)
				{
					ImpactSound = ResolveRegisteredImpactSound(FallbackSurface);
				}
				if (!ImpactSound && FallbackSurface != EP54AcousticSurfaceType::WetMudSandbag && SurfaceType != EP54AcousticSurfaceType::WetMudSandbag)
				{
					ImpactSound = ResolveRegisteredImpactSound(EP54AcousticSurfaceType::WetMudSandbag);
				}
			}

			if (ImpactSound)
			{
				const float LinearAtten = FMath::Pow(10.0f, Occl.OcclusionAttenuationDb / 20.0f);
				if (UAudioComponent* ImpactComp = UGameplayStatics::SpawnSoundAtLocation(
					World,
					ImpactSound,
					ImpactWorldPos,
					FRotator::ZeroRotator,
					FMath::Clamp(LinearAtten, 0.05f, 1.0f),
					1.0f,
					0.0f,
					SteamAudioAttenuationAsset,
					nullptr,
					true))
				{
					PushGlobalParametersToComponent(ImpactComp, &Occl);
					ImpactComp->SetIntParameter(TEXT("SurfaceType"), static_cast<int32>(SurfaceType));
					ImpactComp->SetBoolParameter(TEXT("bIsExitPenetration"), bIsExitPenetration);
					ImpactComp->SetBoolParameter(TEXT("bIsRifleCaliber"), bIsRifleCaliber);
					ImpactComp->SetTriggerParameter(TEXT("OnImpact"));
					ActiveSpatialComponents.Add(ImpactComp);
				}
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		FName(*EventPath),
		EventPath,
		ImpactWorldPos,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);
}

void UP54AudioSubsystem::TriggerExplosion(
	FName ExplosionId,
	const FVector& EpicenterWorld,
	float TinnitusTriggerRadiusCm,
	float SourceLoudnessDbAt1M)
{
	const FP54SteamAudioOcclusionSample Occl = EvaluateSteamAudioOcclusion(EpicenterWorld, -12.0f, true);
	InjectChestMicSPLImpulse(SourceLoudnessDbAt1M, Occl.DistanceMeters, Occl.WallOcclusion01);

	const float DistCm = Occl.DistanceMeters * 100.0f;
	if (TinnitusTriggerRadiusCm > 0.0f && DistCm <= TinnitusTriggerRadiusCm)
	{
		const float ProximityRatio = 1.0f - FMath::Clamp(DistCm / TinnitusTriggerRadiusCm, 0.0f, 1.0f);
		const float IndoorScale = 1.0f + 0.35f * SmoothedIsIndoor01;
		const float Severity01 = FMath::Clamp((0.30f + 0.70f * ProximityRatio) * IndoorScale, 0.25f, 1.0f);
		TriggerBlastTinnitus(Severity01, kTinnitusDefaultDurationSec);
	}

	const FP54WeaponAcousticSpec* SpecPtr = WeaponAcousticSpecs.Find(ExplosionId);
	FString EventPath;
	if (SpecPtr)
	{
		EventPath = SpecPtr->PrimaryFMODEvent;
	}
	else if (ExplosionId == FName(TEXT("TNT_960kg_Detonation")))
	{
		EventPath = TEXT("event:/Explosions/TNT_960kg_Detonation");
	}
	else if (ExplosionId == FName(TEXT("Mortar_81mm_Incoming")))
	{
		EventPath = TEXT("event:/Explosions/Mortar_81mm_Incoming");
	}
	else
	{
		EventPath = FString::Printf(TEXT("event:/Explosions/%s"), *ExplosionId.ToString());
	}

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (ActiveSpatialComponents.Num() < kMaxRealVoicesBudget)
		{
			auto ResolveSoftSound = [](const TSoftObjectPtr<USoundBase>& SoftSound) -> USoundBase*
			{
				if (SoftSound.IsNull())
				{
					return nullptr;
				}
				USoundBase* LoadedSound = SoftSound.Get();
				if (!LoadedSound && SoftSound.ToSoftObjectPath().IsValid())
				{
					LoadedSound = SoftSound.LoadSynchronous();
				}
				return LoadedSound;
			};

			USoundBase* ExplosionSound = nullptr;
			const TSoftObjectPtr<USoundBase>* RegisteredExplosion = ExplosionMetaSounds.Find(ExplosionId);
			if (RegisteredExplosion)
			{
				ExplosionSound = ResolveSoftSound(*RegisteredExplosion);
			}
			if (!ExplosionSound && SpecPtr && !SpecPtr->MetaSoundOverride.IsNull())
			{
				ExplosionSound = ResolveSoftSound(SpecPtr->MetaSoundOverride);
			}
			if (!ExplosionSound && !RegisteredExplosion && !ExplosionId.IsNone())
			{
				const FSoftObjectPath FallbackExplosionPath(
					FString::Printf(TEXT("/Game/Audio/MetaSounds/Explosions/MSS_EXP_%s.MSS_EXP_%s"), *ExplosionId.ToString(), *ExplosionId.ToString()));
				const TSoftObjectPtr<USoundBase> SoftFallbackExplosion(FallbackExplosionPath);
				ExplosionSound = ResolveSoftSound(SoftFallbackExplosion);
			}

			if (ExplosionSound)
			{
				const float LinearAtten = FMath::Pow(10.0f, Occl.OcclusionAttenuationDb / 20.0f);
				if (UAudioComponent* ExplosionComp = UGameplayStatics::SpawnSoundAtLocation(
					World,
					ExplosionSound,
					EpicenterWorld,
					FRotator::ZeroRotator,
					FMath::Clamp(LinearAtten, 0.15f, 1.0f),
					1.0f,
					0.0f,
					SteamAudioAttenuationAsset,
					nullptr,
					true))
				{
					PushGlobalParametersToComponent(ExplosionComp, &Occl);
					ExplosionComp->SetFloatParameter(TEXT("BlastProximityM"), Occl.DistanceMeters);
					ExplosionComp->SetFloatParameter(TEXT("LoudnessDb"), SourceLoudnessDbAt1M);
					ExplosionComp->SetFloatParameter(TEXT("TinnitusRadiusCm"), TinnitusTriggerRadiusCm);
					ExplosionComp->SetTriggerParameter(TEXT("OnDetonate"));
					ActiveSpatialComponents.Add(ExplosionComp);
				}
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		ExplosionId,
		EventPath,
		EpicenterWorld,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);
}

// -----------------------------------------------------------------------------
// Chest-Mic Dynamic Saturation / Soft-Clipper DSP (-3.0 dBFS tanh)
// -----------------------------------------------------------------------------

float UP54AudioSubsystem::ComputeSPLAtChestDb(
	float SourceLoudnessDbAt1M,
	float DistanceMeters,
	float IsIndoor01,
	float WallOcclusion01)
{
	const float SafeDistM = FMath::Max(DistanceMeters, 0.35f);
	const float InverseSquareLossDb = 20.0f * FMath::LogX(10.0f, SafeDistM);
	const float IndoorBuildUpDb = 6.0f * FMath::Clamp(IsIndoor01, 0.0f, 1.0f);
	const float OcclusionLossDb = 14.0f * FMath::Clamp(WallOcclusion01, 0.0f, 1.0f);
	return SourceLoudnessDbAt1M - InverseSquareLossDb + IndoorBuildUpDb - OcclusionLossDb;
}

float UP54AudioSubsystem::ApplyChestMicSoftClipper(float LinearInputSample, float MicClipDrive01)
{
	const float ClampedDrive = FMath::Clamp(MicClipDrive01, 0.0f, 1.0f);
	const float PreGain = 1.0f + 4.5f * FMath::Pow(ClampedDrive, 1.35f);
	const float ScaledArg = (PreGain * LinearInputSample) / kChestMicCeilingLinear;
	return kChestMicCeilingLinear * std::tanh(ScaledArg);
}

void UP54AudioSubsystem::InjectChestMicSPLImpulse(
	float SourceLoudnessDbAt1M,
	float DistanceMeters,
	float WallOcclusion01)
{
	const float IncidentSplDb = ComputeSPLAtChestDb(
		SourceLoudnessDbAt1M,
		DistanceMeters,
		SmoothedIsIndoor01,
		WallOcclusion01);

	ChestMicState.PeakSPLAtChestDb = FMath::Max(ChestMicState.PeakSPLAtChestDb, IncidentSplDb);

	if (IncidentSplDb <= kChestMicThresholdSplDb)
	{
		return;
	}

	float ProximityWeight = 1.0f;
	if (DistanceMeters > kChestMicNearFieldRadiusM)
	{
		ProximityWeight = FMath::Clamp((8.0f - DistanceMeters) / 5.5f, 0.25f, 1.0f);
	}

	const float NormalizedOverpressure = FMath::Clamp((IncidentSplDb - kChestMicThresholdSplDb) / 35.0f, 0.0f, 1.0f);
	const float TargetDrive = FMath::Clamp(NormalizedOverpressure * ProximityWeight, 0.0f, 1.0f);

	if (TargetDrive > ChestMicState.MicClipDrive01)
	{
		// Fast 1.5ms attack immediately snaps chest mic into tanh saturation on transient crack
		ChestMicState.MicClipDrive01 = TargetDrive;
		ChestMicState.PreGainMultiplier = 1.0f + 4.5f * FMath::Pow(ChestMicState.MicClipDrive01, 1.35f);
		ChestMicState.AGCDuckGainDb = -9.0f * ChestMicState.MicClipDrive01;
		ChestMicState.bSaturationActive = ChestMicState.MicClipDrive01 > 0.01f;
		OnChestMicDSPUpdated.Broadcast(ChestMicState);
	}
}

void UP54AudioSubsystem::UpdateChestMicEnvelope(float DeltaTime)
{
	if (ChestMicState.MicClipDrive01 <= 0.0005f && ChestMicState.PeakSPLAtChestDb <= 60.5f)
	{
		if (ChestMicState.bSaturationActive)
		{
			ChestMicState.MicClipDrive01 = 0.0f;
			ChestMicState.PreGainMultiplier = 1.0f;
			ChestMicState.AGCDuckGainDb = 0.0f;
			ChestMicState.PeakSPLAtChestDb = 60.0f;
			ChestMicState.bSaturationActive = false;
			OnChestMicDSPUpdated.Broadcast(ChestMicState);
		}
		return;
	}

	const float ReleaseDecay = FMath::Exp(-DeltaTime / kChestMicReleaseSec);
	ChestMicState.MicClipDrive01 *= ReleaseDecay;
	ChestMicState.PeakSPLAtChestDb = FMath::Lerp(60.0f, ChestMicState.PeakSPLAtChestDb, ReleaseDecay);
	ChestMicState.PreGainMultiplier = 1.0f + 4.5f * FMath::Pow(ChestMicState.MicClipDrive01, 1.35f);
	ChestMicState.AGCDuckGainDb = -9.0f * ChestMicState.MicClipDrive01;
	ChestMicState.bSaturationActive = ChestMicState.MicClipDrive01 > 0.01f;

	OnChestMicDSPUpdated.Broadcast(ChestMicState);
}

// -----------------------------------------------------------------------------
// Steam Audio Volumetric Occlusion & Room-Volume Acoustic Profiles
// -----------------------------------------------------------------------------

FP54SteamAudioOcclusionSample UP54AudioSubsystem::EvaluateSteamAudioOcclusion(
	const FVector& SourceWorldPos,
	float OcclusionFloorDb,
	bool bUseVolumetricBundle)
{
	FP54SteamAudioOcclusionSample Sample;

	FVector ListenerPos = FVector::ZeroVector;
	FVector ListenerFwd = FVector::ForwardVector;
	FVector ListenerRight = FVector::RightVector;
	if (!GetListenerTransform(ListenerPos, ListenerFwd, ListenerRight))
	{
		return Sample;
	}

	Sample.DistanceMeters = static_cast<float>(FVector::Dist(ListenerPos, SourceWorldPos) / 100.0);
	if (Sample.DistanceMeters < 0.25f)
	{
		return Sample;
	}

	UWorld* World = GetTickableGameObjectWorld();
	if (!World || FrameSteamAudioRaysUsed >= kMaxSteamAudioRaysPerFrame)
	{
		return Sample;
	}

	TArray<FVector, TInlineAllocator<5>> SampleOffsets;
	SampleOffsets.Add(FVector::ZeroVector);
	if (bUseVolumetricBundle && (FrameSteamAudioRaysUsed + 5 <= kMaxSteamAudioRaysPerFrame))
	{
		const FVector DirToSource = (SourceWorldPos - ListenerPos).GetSafeNormal();
		FVector SideAxis = FVector::CrossProduct(DirToSource, FVector::UpVector).GetSafeNormal();
		if (SideAxis.IsNearlyZero())
		{
			SideAxis = FVector::RightVector;
		}
		const FVector UpAxis = FVector::CrossProduct(SideAxis, DirToSource).GetSafeNormal();
		SampleOffsets.Add(SideAxis * kVolumetricSourceRadiusCm);
		SampleOffsets.Add(-SideAxis * kVolumetricSourceRadiusCm);
		SampleOffsets.Add(UpAxis * kVolumetricSourceRadiusCm);
		SampleOffsets.Add(-UpAxis * kVolumetricSourceRadiusCm);
	}

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(P54SteamAudioOcclusion), false);
	QueryParams.bReturnPhysicalMaterial = true;
	if (const APlayerController* PC = World->GetFirstPlayerController())
	{
		if (const APawn* PlayerPawn = PC->GetPawn())
		{
			QueryParams.AddIgnoredActor(PlayerPawn);
		}
	}

	float AccumTransLow = 0.0f;
	float AccumTransMid = 0.0f;
	float AccumTransHigh = 0.0f;
	float AccumAttenDb = 0.0f;
	EP54AcousticSurfaceType PrimaryHitSurface = EP54AcousticSurfaceType::None;

	for (const FVector& Offset : SampleOffsets)
	{
		if (FrameSteamAudioRaysUsed >= kMaxSteamAudioRaysPerFrame)
		{
			break;
		}

		FHitResult Hit;
		const FVector TargetPos = SourceWorldPos + Offset;
		const bool bHit = World->LineTraceSingleByChannel(Hit, ListenerPos, TargetPos, kAcousticOcclusionChannel, QueryParams);
		++FrameSteamAudioRaysUsed;
		++Sample.RaysCast;

		if (bHit)
		{
			++Sample.RaysBlocked;
			const EP54AcousticSurfaceType SurfType = ResolveSurfaceFromPhysicalMaterial(Hit.PhysMaterial.Get());
			if (PrimaryHitSurface == EP54AcousticSurfaceType::None)
			{
				PrimaryHitSurface = SurfType;
			}
			const FP54SteamAudioMaterialProfile Mat = GetMaterialProfile(SurfType);
			AccumTransLow += Mat.TransmissionLow;
			AccumTransMid += Mat.TransmissionMid;
			AccumTransHigh += Mat.TransmissionHigh;
			AccumAttenDb += Mat.BaseOcclusionAttenuationDb;
		}
		else
		{
			AccumTransLow += 1.0f;
			AccumTransMid += 1.0f;
			AccumTransHigh += 1.0f;
		}
	}

	if (Sample.RaysCast > 0)
	{
		const float InvCount = 1.0f / static_cast<float>(Sample.RaysCast);
		Sample.WallOcclusion01 = static_cast<float>(Sample.RaysBlocked) * InvCount;
		Sample.TransmissionLow01 = FMath::Clamp(AccumTransLow * InvCount, 0.01f, 1.0f);
		Sample.TransmissionMid01 = FMath::Clamp(AccumTransMid * InvCount, 0.005f, 1.0f);
		Sample.TransmissionHigh01 = FMath::Clamp(AccumTransHigh * InvCount, 0.002f, 1.0f);
		Sample.OccludingSurface = PrimaryHitSurface;

		// Enforce critical telegraph occlusion floor (e.g., -12 dB minimum for "Grenade!" warnings)
		const float RawAttenDb = AccumAttenDb * InvCount;
		Sample.OcclusionAttenuationDb = FMath::Max(RawAttenDb, OcclusionFloorDb);

		// Map high-band transmission into frequency-dependent low-pass filter
		Sample.EffectiveLowPassHz = ComputeLogarithmicCutoffHz(
			420.0f,
			kAudioMaxFrequencyHz,
			1.0f - Sample.TransmissionHigh01);
	}

	return Sample;
}

float UP54AudioSubsystem::SampleListenerEnclosure(const FVector& ListenerWorldPos, float DeltaTimeSec)
{
	UWorld* World = GetTickableGameObjectWorld();
	if (!World || (FrameSteamAudioRaysUsed + 6 > kMaxSteamAudioRaysPerFrame))
	{
		return SmoothedIsIndoor01;
	}

	static const FVector ProbeDirs[6] = {
		FVector(0.0f, 0.0f, 1.0f),
		FVector(0.577f, 0.0f, 0.816f),
		FVector(-0.577f, 0.0f, 0.816f),
		FVector(1.0f, 0.0f, 0.0f),
		FVector(-1.0f, 0.0f, 0.0f),
		FVector(0.0f, 1.0f, 0.0f)
	};
	static constexpr float ProbeWeights[6] = { 0.34f, 0.16f, 0.16f, 0.12f, 0.11f, 0.11f };

	FCollisionQueryParams Params(SCENE_QUERY_STAT(P54EnclosureProbe), false);
	Params.bReturnPhysicalMaterial = true;
	if (const APlayerController* PC = World->GetFirstPlayerController())
	{
		if (const APawn* PlayerPawn = PC->GetPawn())
		{
			Params.AddIgnoredActor(PlayerPawn);
		}
	}

	float WeightedEnclosure = 0.0f;
	int32 BrickOrConcreteHits = 0;
	int32 HanoiPlasterBrickHits = 0;
	int32 WoodHits = 0;
	int32 MudHits = 0;

	for (int32 i = 0; i < 6; ++i)
	{
		FHitResult Hit;
		const FVector EndPos = ListenerWorldPos + (ProbeDirs[i] * kEnclosureProbeLengthCm);
		const bool bBlocked = World->LineTraceSingleByChannel(Hit, ListenerWorldPos, EndPos, kAcousticOcclusionChannel, Params);
		++FrameSteamAudioRaysUsed;

		if (bBlocked)
		{
			const float DistFactor = FMath::Clamp(1.0f - (Hit.Distance / kEnclosureProbeLengthCm), 0.2f, 1.0f);
			WeightedEnclosure += ProbeWeights[i] * DistFactor;

			const EP54AcousticSurfaceType Surf = ResolveSurfaceFromPhysicalMaterial(Hit.PhysMaterial.Get());
			if (Surf == EP54AcousticSurfaceType::ColonialPlasterBrick1946)
			{
				++HanoiPlasterBrickHits;
				++BrickOrConcreteHits;
			}
			else if (Surf == EP54AcousticSurfaceType::BunkerConcrete || Surf == EP54AcousticSurfaceType::ColonialBrick)
			{
				++BrickOrConcreteHits;
			}
			else if (Surf == EP54AcousticSurfaceType::Wood || Surf == EP54AcousticSurfaceType::BarricadeTimberFurniture)
			{
				++WoodHits;
			}
			else if (Surf == EP54AcousticSurfaceType::WetMudSandbag)
			{
				++MudHits;
			}
		}
	}

	SmoothedIsIndoor01 = FMath::FInterpTo(SmoothedIsIndoor01, FMath::Clamp(WeightedEnclosure, 0.0f, 1.0f), DeltaTimeSec, kEnclosureInterpSpeed);

	// Auto-select room-volume acoustic profile when no explicit AcousticZoneVolume override is locked
	if (!bEnvironmentOverrideLocked)
	{
		if (SmoothedIsIndoor01 >= 0.50f && HanoiPlasterBrickHits >= 2)
		{
			ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::Hanoi1946_ColonialBrickShophouse;
		}
		else if (SmoothedIsIndoor01 >= 0.70f && BrickOrConcreteHits >= 3)
		{
			ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::HamNgam_ResonantMasonryBunker;
		}
		else if (SmoothedIsIndoor01 >= 0.50f && BrickOrConcreteHits >= 2)
		{
			ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::Hanoi1946_ColonialBrickShophouse;
		}
		else if (SmoothedIsIndoor01 >= 0.55f && WoodHits >= 2)
		{
			ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::HillA1_TimberPillbox;
		}
		else if (MudHits >= 2)
		{
			ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::HillA1_WetRedClayTrench;
		}
	}

	return SmoothedIsIndoor01;
}

void UP54AudioSubsystem::SetActiveAcousticEnvironment(EP54AcousticEnvironmentProfile ProfileType, bool bLockOverride)
{
	ActiveEnvironmentProfile = ProfileType;
	bEnvironmentOverrideLocked = bLockOverride;
}

void UP54AudioSubsystem::ClearAcousticEnvironmentOverride()
{
	bEnvironmentOverrideLocked = false;
}

FP54RoomAcousticProfile UP54AudioSubsystem::GetActiveAcousticEnvironment() const
{
	if (const FP54RoomAcousticProfile* Found = RoomAcousticProfiles.Find(ActiveEnvironmentProfile))
	{
		return *Found;
	}
	return FP54RoomAcousticProfile();
}

bool UP54AudioSubsystem::GetRoomAcousticProfile(EP54AcousticEnvironmentProfile ProfileType, FP54RoomAcousticProfile& OutProfile) const
{
	if (const FP54RoomAcousticProfile* Found = RoomAcousticProfiles.Find(ProfileType))
	{
		OutProfile = *Found;
		return true;
	}
	return false;
}

// -----------------------------------------------------------------------------
// Blast Tinnitus & Mandatory P0 Tinnitus-Safe Accessibility Filter
// -----------------------------------------------------------------------------

void UP54AudioSubsystem::TriggerBlastTinnitus(float Intensity01, float DurationSec)
{
	const float ClampedIntensity = FMath::Clamp(Intensity01, 0.1f, 1.0f);
	const float ClampedDuration = FMath::Clamp(DurationSec, 1.0f, 8.0f);

	TinnitusState.bIsActive = true;
	TinnitusState.bSafeFilterEnabled = bTinnitusSafeFilter;
	TinnitusState.Intensity01 = FMath::Max(TinnitusState.Intensity01, ClampedIntensity);
	TinnitusState.ElapsedSec = 0.0f;
	TinnitusState.DurationSec = ClampedDuration;

	if (bTinnitusSafeFilter)
	{
		// P0 Safe Filter: ZERO 4.2 kHz ring; immediate 180 Hz muffled underwater low-pass
		TinnitusState.CurrentLowPassCutoffHz = kTinnitusSafeMinLpfHz;
		TinnitusState.RingToneHz = 0.0f;
		TinnitusState.RingToneGainDb = -144.0f;
		TinnitusState.SafeUnderwaterRumbleGainDb = -22.0f + 4.0f * TinnitusState.Intensity01;
	}
	else
	{
		// Authentic mode: 600 Hz LPF + safety-capped 4.2 kHz ring (<= -18.0 dBFS RMS)
		TinnitusState.CurrentLowPassCutoffHz = kTinnitusAuthenticMinLpfHz;
		TinnitusState.RingToneHz = kTinnitusAuthenticRingHz;
		TinnitusState.RingToneGainDb = kTinnitusAuthenticRingCapDbfs - 8.0f * (1.0f - TinnitusState.Intensity01);
		TinnitusState.SafeUnderwaterRumbleGainDb = -144.0f;
	}

	EnsureTinnitusAudioComponent();
	if (IsValid(PersistentTinnitusComponent))
	{
		PersistentTinnitusComponent->SetBoolParameter(TEXT("TinnitusSafeMode"), bTinnitusSafeFilter);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("TinnitusIntensity"), TinnitusState.Intensity01);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("TinnitusLowPassHz"), TinnitusState.CurrentLowPassCutoffHz);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneHz"), TinnitusState.RingToneHz);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneGainDb"), TinnitusState.RingToneGainDb);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("SafeRumbleGainDb"), TinnitusState.SafeUnderwaterRumbleGainDb);
		if (!PersistentTinnitusComponent->IsPlaying())
		{
			PersistentTinnitusComponent->Play();
		}
	}

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (MasterCombatSoundMix)
		{
			UGameplayStatics::PushSoundMixModifier(World, MasterCombatSoundMix);
			if (CombatSoundClass)
			{
				const float DuckScale = FMath::Lerp(1.0f, 0.32f, TinnitusState.Intensity01);
				UGameplayStatics::SetSoundMixClassOverride(World, MasterCombatSoundMix, CombatSoundClass, DuckScale, 1.0f, 0.06f, true);
			}
		}
	}

	OnTinnitusStateUpdated.Broadcast(TinnitusState);
}

void UP54AudioSubsystem::SetTinnitusSafeFilter(bool bEnabled)
{
	bTinnitusSafeFilter = bEnabled;
	TinnitusState.bSafeFilterEnabled = bEnabled;

	if (TinnitusState.bIsActive)
	{
		const float Progress = FMath::Clamp(TinnitusState.ElapsedSec / FMath::Max(TinnitusState.DurationSec, 0.1f), 0.0f, 1.0f);
		const float Remaining = TinnitusState.Intensity01 * FMath::Pow(1.0f - Progress, 1.65f);

		if (bTinnitusSafeFilter)
		{
			TinnitusState.RingToneHz = 0.0f;
			TinnitusState.RingToneGainDb = -144.0f;
			TinnitusState.CurrentLowPassCutoffHz = ComputeLogarithmicCutoffHz(kTinnitusSafeMinLpfHz, kAudioMaxFrequencyHz, Remaining);
			TinnitusState.SafeUnderwaterRumbleGainDb = FMath::Lerp(-144.0f, -18.0f, Remaining);
		}
		else
		{
			TinnitusState.RingToneHz = kTinnitusAuthenticRingHz;
			TinnitusState.RingToneGainDb = FMath::Min(kTinnitusAuthenticRingCapDbfs, -36.0f + 18.0f * Remaining);
			TinnitusState.CurrentLowPassCutoffHz = ComputeLogarithmicCutoffHz(kTinnitusAuthenticMinLpfHz, kAudioMaxFrequencyHz, Remaining);
			TinnitusState.SafeUnderwaterRumbleGainDb = -144.0f;
		}

		if (IsValid(PersistentTinnitusComponent))
		{
			PersistentTinnitusComponent->SetBoolParameter(TEXT("TinnitusSafeMode"), bTinnitusSafeFilter);
			PersistentTinnitusComponent->SetFloatParameter(TEXT("TinnitusLowPassHz"), TinnitusState.CurrentLowPassCutoffHz);
			PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneHz"), TinnitusState.RingToneHz);
			PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneGainDb"), TinnitusState.RingToneGainDb);
			PersistentTinnitusComponent->SetFloatParameter(TEXT("SafeRumbleGainDb"), TinnitusState.SafeUnderwaterRumbleGainDb);
		}
	}

	OnTinnitusStateUpdated.Broadcast(TinnitusState);
	UE_LOG(
		LogProject54Audio,
		Log,
		TEXT("P0 TinnitusSafeFilter updated live (<16ms): %s"),
		bTinnitusSafeFilter ? TEXT("ON (180Hz Safe Underwater Pressure, 0Hz Ring)") : TEXT("OFF (600Hz + 4.2kHz Authentic)"));
}

void UP54AudioSubsystem::UpdateTinnitusRecovery(float DeltaTime)
{
	if (!TinnitusState.bIsActive)
	{
		return;
	}

	TinnitusState.ElapsedSec += DeltaTime;
	const float Progress = FMath::Clamp(TinnitusState.ElapsedSec / FMath::Max(TinnitusState.DurationSec, 0.1f), 0.0f, 1.0f);

	if (Progress >= 1.0f)
	{
		TinnitusState.bIsActive = false;
		TinnitusState.Intensity01 = 0.0f;
		TinnitusState.ElapsedSec = TinnitusState.DurationSec;
		TinnitusState.CurrentLowPassCutoffHz = kAudioMaxFrequencyHz;
		TinnitusState.RingToneHz = 0.0f;
		TinnitusState.RingToneGainDb = -144.0f;
		TinnitusState.SafeUnderwaterRumbleGainDb = -144.0f;

		if (IsValid(PersistentTinnitusComponent) && PersistentTinnitusComponent->IsPlaying())
		{
			PersistentTinnitusComponent->Stop();
		}

		if (UWorld* World = GetTickableGameObjectWorld())
		{
			if (MasterCombatSoundMix)
			{
				if (CombatSoundClass)
				{
					UGameplayStatics::ClearSoundMixClassOverride(World, MasterCombatSoundMix, CombatSoundClass, 0.25f);
				}
				UGameplayStatics::PopSoundMixModifier(World, MasterCombatSoundMix);
			}
		}

		OnTinnitusStateUpdated.Broadcast(TinnitusState);
		return;
	}

	const float Remaining = TinnitusState.Intensity01 * FMath::Pow(1.0f - Progress, 1.65f);
	if (bTinnitusSafeFilter)
	{
		TinnitusState.CurrentLowPassCutoffHz = ComputeLogarithmicCutoffHz(kTinnitusSafeMinLpfHz, kAudioMaxFrequencyHz, Remaining);
		TinnitusState.RingToneHz = 0.0f;
		TinnitusState.RingToneGainDb = -144.0f;
		TinnitusState.SafeUnderwaterRumbleGainDb = -48.0f + 26.0f * Remaining;
	}
	else
	{
		TinnitusState.CurrentLowPassCutoffHz = ComputeLogarithmicCutoffHz(kTinnitusAuthenticMinLpfHz, kAudioMaxFrequencyHz, Remaining);
		TinnitusState.RingToneHz = kTinnitusAuthenticRingHz + 15.0f * FMath::Sin(static_cast<float>(SubsystemElapsedSec) * 3.1f);
		TinnitusState.RingToneGainDb = FMath::Min(kTinnitusAuthenticRingCapDbfs, -46.0f + 28.0f * Remaining);
		TinnitusState.SafeUnderwaterRumbleGainDb = -144.0f;
	}

	if (IsValid(PersistentTinnitusComponent))
	{
		PersistentTinnitusComponent->SetBoolParameter(TEXT("TinnitusSafeMode"), bTinnitusSafeFilter);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("TinnitusLowPassHz"), TinnitusState.CurrentLowPassCutoffHz);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneHz"), TinnitusState.RingToneHz);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("RingToneGainDb"), TinnitusState.RingToneGainDb);
		PersistentTinnitusComponent->SetFloatParameter(TEXT("SafeRumbleGainDb"), TinnitusState.SafeUnderwaterRumbleGainDb);
	}

	OnTinnitusStateUpdated.Broadcast(TinnitusState);
}

// -----------------------------------------------------------------------------
// Zero-HUD Vitals & Directional VI/FR Subtitle Dispatch
// -----------------------------------------------------------------------------

void UP54AudioSubsystem::UpdateDiegeticVitals(float HealthPct, float StaminaPct, float SuppressionLevel01)
{
	CurrentHealthPct = FMath::Clamp(HealthPct, 0.0f, 100.0f);
	CurrentStaminaPct = FMath::Clamp(StaminaPct, 0.0f, 100.0f);
	CurrentSuppression01 = FMath::Clamp(SuppressionLevel01, 0.0f, 1.0f);
}

void UP54AudioSubsystem::SetSubtitleDisplayMode(EP54SubtitleDisplayMode NewMode)
{
	SubtitleDisplayMode = NewMode;
	if (SubtitleDisplayMode == EP54SubtitleDisplayMode::Off && ActiveSubtitles.Num() > 0)
	{
		ClearActiveSubtitles();
	}
}

bool UP54AudioSubsystem::PlayTacticalCallout(
	FName LocId,
	AActor* SpeakerActor,
	const FVector& FallbackWorldPos,
	bool bForceCriticalOverride)
{
	const FP54CalloutLocalizationEntry* EntryPtr = CalloutRegistry.Find(LocId);
	if (!EntryPtr)
	{
		UE_LOG(LogProject54Audio, Warning, TEXT("PlayTacticalCallout: unknown LOC_ID '%s' (Registry size=%d)"), *LocId.ToString(), CalloutRegistry.Num());
		return false;
	}

	const bool bIsCritical = bForceCriticalOverride || (EntryPtr->Priority == EP54CalloutPriority::Critical);
	const FName SpeakerKey = IsValid(SpeakerActor) ? SpeakerActor->GetFName() : FName(*EntryPtr->Speaker);

	// Enforce per-speaker cooldown (>= 4.0s standard; bypassed for CRITICAL telegraphs)
	if (!bIsCritical && EntryPtr->CooldownSec > 0.0f)
	{
		if (const double* LastTime = SpeakerLastCalloutTimeSec.Find(SpeakerKey))
		{
			if ((SubsystemElapsedSec - *LastTime) < static_cast<double>(EntryPtr->CooldownSec))
			{
				return false;
			}
		}
	}
	SpeakerLastCalloutTimeSec.Add(SpeakerKey, SubsystemElapsedSec);

	const FVector SpeakerWorldPos = IsValid(SpeakerActor) ? SpeakerActor->GetActorLocation() : FallbackWorldPos;
	const float EffectiveOcclusionFloorDb = bIsCritical ? FMath::Max(EntryPtr->OcclusionFloorDb, -12.0f) : EntryPtr->OcclusionFloorDb;
	const FP54SteamAudioOcclusionSample Occl = (EntryPtr->Faction == EP54CalloutFaction::PlayerFoley)
		? MakeClearOcclusionSample(0.35f)
		: EvaluateSteamAudioOcclusion(SpeakerWorldPos, EffectiveOcclusionFloorDb, true);

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		if (ActiveSpatialComponents.Num() < kMaxRealVoicesBudget && !EntryPtr->MetaSoundAssetPath.IsEmpty())
		{
			const FSoftObjectPath VOAssetPath(EntryPtr->MetaSoundAssetPath);
			const TSoftObjectPtr<USoundBase> SoftVO(VOAssetPath);
			USoundBase* VOAsset = SoftVO.Get();
			if (!VOAsset && !SoftVO.IsNull() && VOAssetPath.IsValid())
			{
				VOAsset = SoftVO.LoadSynchronous();
			}

			if (VOAsset)
			{
				UAudioComponent* VOComp = (EntryPtr->Faction == EP54CalloutFaction::PlayerFoley)
					? UGameplayStatics::SpawnSound2D(World, VOAsset, 1.0f, 1.0f, 0.0f, nullptr, false, true)
					: UGameplayStatics::SpawnSoundAtLocation(
						World,
						VOAsset,
						SpeakerWorldPos,
						FRotator::ZeroRotator,
						FMath::Clamp(FMath::Pow(10.0f, Occl.OcclusionAttenuationDb / 20.0f), 0.1f, 1.0f),
						1.0f,
						0.0f,
						SteamAudioAttenuationAsset,
						nullptr,
						true);

				if (VOComp)
				{
					PushGlobalParametersToComponent(VOComp, &Occl);
					VOComp->SetBoolParameter(TEXT("bIsCriticalTelegraph"), bIsCritical);
					ActiveSpatialComponents.Add(VOComp);
				}
			}
		}
	}

	OnSpatialAudioDispatched.Broadcast(
		EntryPtr->LocId,
		EntryPtr->FMODEventPath,
		SpeakerWorldPos,
		Occl.WallOcclusion01,
		SmoothedIsIndoor01,
		ChestMicState.MicClipDrive01);

	DispatchSubtitleForCallout(*EntryPtr, SpeakerWorldPos);
	return true;
}

void UP54AudioSubsystem::DispatchSubtitleForCallout(
	const FP54CalloutLocalizationEntry& Entry,
	const FVector& SpeakerWorldPos)
{
	if (SubtitleDisplayMode == EP54SubtitleDisplayMode::Off)
	{
		return;
	}

	FVector ListenerPos = FVector::ZeroVector;
	FVector ListenerFwd = FVector::ForwardVector;
	FVector ListenerRight = FVector::RightVector;
	GetListenerTransform(ListenerPos, ListenerFwd, ListenerRight);

	float AzimuthDeg = 0.0f;
	const EP54SubtitleDirection Dir = (Entry.Faction == EP54CalloutFaction::PlayerFoley)
		? EP54SubtitleDirection::Front
		: ComputeSubtitleDirection(ListenerPos, ListenerFwd, ListenerRight, SpeakerWorldPos, AzimuthDeg);

	FString BodyText;
	switch (SubtitleDisplayMode)
	{
	case EP54SubtitleDisplayMode::VI:
		BodyText = !Entry.TextVI.IsEmpty() ? Entry.TextVI : Entry.TextOriginal;
		break;
	case EP54SubtitleDisplayMode::EN:
		BodyText = !Entry.TextEN.IsEmpty() ? Entry.TextEN : Entry.TextOriginal;
		break;
	case EP54SubtitleDisplayMode::VI_EN:
		if (Entry.Faction == EP54CalloutFaction::CEFEO)
		{
			BodyText = FString::Printf(TEXT("%s — %s / %s"), *Entry.TextOriginal, *Entry.TextVI, *Entry.TextEN);
		}
		else
		{
			BodyText = FString::Printf(TEXT("%s / %s"), *Entry.TextVI, *Entry.TextEN);
		}
		break;
	case EP54SubtitleDisplayMode::Off:
	default:
		return;
	}

	FP54ActiveSubtitleEntry Sub;
	Sub.LocId = Entry.LocId;
	Sub.FactionTag = GetFactionBracketTag(Entry.Faction);
	Sub.Direction = Dir;
	Sub.DirectionTag = (Entry.Faction == EP54CalloutFaction::PlayerFoley) ? TEXT("") : GetDirectionBracketTag(Dir);
	Sub.Speaker = Entry.Speaker;
	Sub.Priority = Entry.Priority;
	Sub.AzimuthDeg = AzimuthDeg;
	Sub.FormattedText = Sub.DirectionTag.IsEmpty()
		? FString::Printf(TEXT("%s %s"), *Sub.FactionTag, *BodyText)
		: FString::Printf(TEXT("%s %s %s"), *Sub.FactionTag, *Sub.DirectionTag, *BodyText);

	const float CharBasedDuration = 1.6f + 0.045f * static_cast<float>(BodyText.Len());
	Sub.TotalDurationSec = FMath::Clamp(CharBasedDuration, kDefaultSubtitleMinSec, kDefaultSubtitleMaxSec);
	Sub.RemainingSec = Sub.TotalDurationSec;

	// Replace existing duplicate LOC_ID if re-triggered
	ActiveSubtitles.RemoveAll([&Entry](const FP54ActiveSubtitleEntry& Existing)
	{
		return Existing.LocId == Entry.LocId;
	});

	// Enforce strict MaxSimultaneousSubtitles = 2 with priority preemption
	while (ActiveSubtitles.Num() >= kMaxSimultaneousSubtitles)
	{
		int32 EvictIndex = 0;
		for (int32 i = 0; i < ActiveSubtitles.Num(); ++i)
		{
			if (static_cast<uint8>(ActiveSubtitles[i].Priority) < static_cast<uint8>(ActiveSubtitles[EvictIndex].Priority))
			{
				EvictIndex = i;
			}
		}

		// Do not evict a Critical warning for a Normal chatter line
		if (static_cast<uint8>(ActiveSubtitles[EvictIndex].Priority) > static_cast<uint8>(Sub.Priority))
		{
			return;
		}
		ActiveSubtitles.RemoveAt(EvictIndex);
	}

	ActiveSubtitles.Add(MoveTemp(Sub));
	OnSubtitlesUpdated.Broadcast(ActiveSubtitles);
}

void UP54AudioSubsystem::UpdateActiveSubtitles(float DeltaTime)
{
	if (ActiveSubtitles.Num() == 0)
	{
		return;
	}

	bool bChanged = false;
	for (int32 i = ActiveSubtitles.Num() - 1; i >= 0; --i)
	{
		ActiveSubtitles[i].RemainingSec -= DeltaTime;
		if (ActiveSubtitles[i].RemainingSec <= 0.0f)
		{
			ActiveSubtitles.RemoveAt(i);
			bChanged = true;
		}
	}

	if (bChanged)
	{
		OnSubtitlesUpdated.Broadcast(ActiveSubtitles);
	}
}

void UP54AudioSubsystem::ClearActiveSubtitles()
{
	if (ActiveSubtitles.Num() > 0)
	{
		ActiveSubtitles.Reset();
		OnSubtitlesUpdated.Broadcast(ActiveSubtitles);
	}
}

// -----------------------------------------------------------------------------
// Asset Registration & Live Parameter Sync
// -----------------------------------------------------------------------------

void UP54AudioSubsystem::RegisterWeaponMetaSound(FName WeaponId, USoundBase* MetaSoundAsset)
{
	FP54WeaponAcousticSpec& Spec = WeaponAcousticSpecs.FindOrAdd(WeaponId);
	Spec.WeaponId = WeaponId;
	Spec.MetaSoundOverride = MetaSoundAsset;
}

void UP54AudioSubsystem::RegisterSurfaceImpactMetaSound(EP54AcousticSurfaceType SurfaceType, USoundBase* MetaSoundAsset)
{
	if (SurfaceType == EP54AcousticSurfaceType::None)
	{
		return;
	}
	SurfaceImpactMetaSounds.Add(SurfaceType, TSoftObjectPtr<USoundBase>(MetaSoundAsset));
}

void UP54AudioSubsystem::RegisterExplosionMetaSound(FName ExplosionId, USoundBase* MetaSoundAsset)
{
	if (ExplosionId.IsNone())
	{
		return;
	}
	ExplosionMetaSounds.Add(ExplosionId, TSoftObjectPtr<USoundBase>(MetaSoundAsset));
}

void UP54AudioSubsystem::ConfigureAudioRoutingAssets(
	USoundAttenuation* InSteamAudioAttenuation,
	USoundMix* InMasterMix,
	USoundClass* InCombatSoundClass,
	USoundBase* InTinnitusLoopMetaSound,
	USoundBase* InBulletSnapMetaSound,
	USoundBase* InSubsonicWhizMetaSound)
{
	SteamAudioAttenuationAsset = InSteamAudioAttenuation;
	MasterCombatSoundMix = InMasterMix;
	CombatSoundClass = InCombatSoundClass;
	TinnitusLoopMetaSoundAsset = InTinnitusLoopMetaSound;
	BulletSnapMetaSoundAsset = InBulletSnapMetaSound;
	SubsonicWhizMetaSoundAsset = InSubsonicWhizMetaSound;
}

void UP54AudioSubsystem::PruneAndSyncActiveAudioComponents()
{
	for (int32 i = ActiveSpatialComponents.Num() - 1; i >= 0; --i)
	{
		UAudioComponent* Comp = ActiveSpatialComponents[i].Get();
		if (!IsValid(Comp) || !Comp->IsPlaying())
		{
			ActiveSpatialComponents.RemoveAtSwap(i);
			continue;
		}

		PushGlobalParametersToComponent(Comp, nullptr);
	}
}

void UP54AudioSubsystem::PushGlobalParametersToComponent(
	UAudioComponent* AudioComp,
	const FP54SteamAudioOcclusionSample* OptionalOcclusion) const
{
	if (!IsValid(AudioComp))
	{
		return;
	}

	const FP54RoomAcousticProfile ActiveRoom = GetActiveAcousticEnvironment();

	AudioComp->SetFloatParameter(TEXT("IsIndoor"), SmoothedIsIndoor01);
	AudioComp->SetFloatParameter(TEXT("MicClipDrive"), ChestMicState.MicClipDrive01);
	AudioComp->SetFloatParameter(TEXT("ChestMicCeilingDb"), ChestMicState.CeilingDbfs);
	AudioComp->SetFloatParameter(TEXT("ChestMicPreGain"), ChestMicState.PreGainMultiplier);
	AudioComp->SetFloatParameter(TEXT("AGCDuckDb"), ChestMicState.AGCDuckGainDb);
	AudioComp->SetFloatParameter(TEXT("RoomRT60"), ActiveRoom.RT60Sec);
	AudioComp->SetFloatParameter(TEXT("FlutterEcho"), ActiveRoom.FlutterEchoIntensity);
	AudioComp->SetFloatParameter(TEXT("HealthPct"), CurrentHealthPct);
	AudioComp->SetFloatParameter(TEXT("StaminaPct"), CurrentStaminaPct);
	AudioComp->SetFloatParameter(TEXT("SuppressionLevel"), CurrentSuppression01);
	AudioComp->SetBoolParameter(TEXT("TinnitusSafeMode"), bTinnitusSafeFilter);

	float FinalLowPassHz = TinnitusState.bIsActive ? TinnitusState.CurrentLowPassCutoffHz : kAudioMaxFrequencyHz;

	if (OptionalOcclusion)
	{
		AudioComp->SetFloatParameter(TEXT("DistanceM"), OptionalOcclusion->DistanceMeters);
		AudioComp->SetFloatParameter(TEXT("WallOcclusion"), OptionalOcclusion->WallOcclusion01);
		AudioComp->SetFloatParameter(TEXT("TransmissionLow"), OptionalOcclusion->TransmissionLow01);
		AudioComp->SetFloatParameter(TEXT("TransmissionMid"), OptionalOcclusion->TransmissionMid01);
		AudioComp->SetFloatParameter(TEXT("TransmissionHigh"), OptionalOcclusion->TransmissionHigh01);
		FinalLowPassHz = FMath::Min(FinalLowPassHz, OptionalOcclusion->EffectiveLowPassHz);
	}

	const bool bEnableLpf = FinalLowPassHz < (kAudioMaxFrequencyHz - 250.0f);
	AudioComp->SetLowPassFilterEnabled(bEnableLpf);
	if (bEnableLpf)
	{
		AudioComp->SetLowPassFilterFrequency(FMath::Clamp(FinalLowPassHz, 120.0f, kAudioMaxFrequencyHz));
	}
}

void UP54AudioSubsystem::EnsureTinnitusAudioComponent()
{
	if (IsValid(PersistentTinnitusComponent) || !TinnitusLoopMetaSoundAsset)
	{
		return;
	}

	if (UWorld* World = GetTickableGameObjectWorld())
	{
		PersistentTinnitusComponent = UGameplayStatics::SpawnSound2D(
			World,
			TinnitusLoopMetaSoundAsset,
			1.0f,
			1.0f,
			0.0f,
			nullptr,
			false,
			false);
	}
}

// -----------------------------------------------------------------------------
// Internal Geometry & Formatting Helpers
// -----------------------------------------------------------------------------

bool UP54AudioSubsystem::GetListenerTransform(
	FVector& OutLocation,
	FVector& OutForward,
	FVector& OutRight) const
{
	const UWorld* World = GetTickableGameObjectWorld();
	if (!World)
	{
		return false;
	}

	if (const APlayerController* PC = World->GetFirstPlayerController())
	{
		PC->GetAudioListenerPosition(OutLocation, OutForward, OutRight);
		if (!OutForward.IsNearlyZero())
		{
			OutForward.Normalize();
			OutRight = OutRight.IsNearlyZero()
				? FVector::CrossProduct(FVector::UpVector, OutForward).GetSafeNormal()
				: OutRight.GetSafeNormal();
			return true;
		}

		FRotator ViewRot = FRotator::ZeroRotator;
		PC->GetPlayerViewPoint(OutLocation, ViewRot);
		OutForward = ViewRot.Vector().GetSafeNormal();
		OutRight = FRotationMatrix(ViewRot).GetUnitAxis(EAxis::Y).GetSafeNormal();
		return true;
	}

	return false;
}

EP54AcousticSurfaceType UP54AudioSubsystem::ResolveSurfaceFromPhysicalMaterial(const UPhysicalMaterial* PhysMat) const
{
	if (!PhysMat)
	{
		return GetActiveAcousticEnvironment().DominantSurface;
	}

	// Mapped 1:1 to Config/DefaultEngine.ini [/Script/Engine.PhysicsSettings] PhysicalSurfaces (SurfaceType1..SurfaceType8)
	switch (PhysMat->SurfaceType)
	{
	case SurfaceType1:
		return EP54AcousticSurfaceType::Wood;
	case SurfaceType2:
		return EP54AcousticSurfaceType::ColonialBrick;
	case SurfaceType3:
		return EP54AcousticSurfaceType::WetMudSandbag;
	case SurfaceType4:
		return EP54AcousticSurfaceType::BunkerConcrete;
	case SurfaceType5:
		return EP54AcousticSurfaceType::CorrugatedIron;
	case SurfaceType6:
		return EP54AcousticSurfaceType::ColonialPlasterBrick1946;
	case SurfaceType7:
		return EP54AcousticSurfaceType::BarricadeTimberFurniture;
	case SurfaceType8:
		return EP54AcousticSurfaceType::LightTankArmor;
	default:
		return GetActiveAcousticEnvironment().DominantSurface;
	}
}

FP54SteamAudioMaterialProfile UP54AudioSubsystem::GetMaterialProfile(EP54AcousticSurfaceType SurfaceType) const
{
	if (const FP54SteamAudioMaterialProfile* Found = SteamAudioMaterials.Find(SurfaceType))
	{
		return *Found;
	}
	if (const FP54SteamAudioMaterialProfile* DefaultMat = SteamAudioMaterials.Find(EP54AcousticSurfaceType::WetMudSandbag))
	{
		return *DefaultMat;
	}
	return FP54SteamAudioMaterialProfile();
}

EP54SubtitleDirection UP54AudioSubsystem::ComputeSubtitleDirection(
	const FVector& ListenerPos,
	const FVector& ListenerForward,
	const FVector& ListenerRight,
	const FVector& SpeakerPos,
	float& OutAzimuthDeg)
{
	FVector ToSpeaker = SpeakerPos - ListenerPos;
	ToSpeaker.Z = 0.0f;
	if (ToSpeaker.IsNearlyZero())
	{
		OutAzimuthDeg = 0.0f;
		return EP54SubtitleDirection::Front;
	}
	ToSpeaker.Normalize();

	FVector FlatFwd = ListenerForward;
	FlatFwd.Z = 0.0f;
	FlatFwd = FlatFwd.IsNearlyZero() ? FVector::ForwardVector : FlatFwd.GetSafeNormal();

	FVector FlatRight = ListenerRight;
	FlatRight.Z = 0.0f;
	FlatRight = FlatRight.IsNearlyZero() ? FVector::RightVector : FlatRight.GetSafeNormal();

	const double FwdDot = FVector::DotProduct(ToSpeaker, FlatFwd);
	const double RightDot = FVector::DotProduct(ToSpeaker, FlatRight);
	OutAzimuthDeg = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(RightDot, FwdDot)));

	if (FMath::Abs(OutAzimuthDeg) <= 45.0f)
	{
		return EP54SubtitleDirection::Front;
	}
	if (OutAzimuthDeg > 45.0f && OutAzimuthDeg < 135.0f)
	{
		return EP54SubtitleDirection::Right;
	}
	if (OutAzimuthDeg < -45.0f && OutAzimuthDeg > -135.0f)
	{
		return EP54SubtitleDirection::Left;
	}
	return EP54SubtitleDirection::Rear;
}

FString UP54AudioSubsystem::GetDirectionBracketTag(EP54SubtitleDirection Direction)
{
	switch (Direction)
	{
	case EP54SubtitleDirection::Left:
		return TEXT("[L]");
	case EP54SubtitleDirection::Right:
		return TEXT("[R]");
	case EP54SubtitleDirection::Rear:
		return TEXT("[REAR]");
	case EP54SubtitleDirection::Front:
	default:
		return TEXT("[FRONT]");
	}
}

FString UP54AudioSubsystem::GetFactionBracketTag(EP54CalloutFaction Faction)
{
	switch (Faction)
	{
	case EP54CalloutFaction::CEFEO:
		return TEXT("[FR]");
	case EP54CalloutFaction::PlayerFoley:
		return TEXT("[SFX]");
	case EP54CalloutFaction::PAVN:
	default:
		return TEXT("[VI]");
	}
}

EP54CalloutPriority UP54AudioSubsystem::ParsePriorityString(const FString& PriorityStr)
{
	if (PriorityStr.Equals(TEXT("CRITICAL"), ESearchCase::IgnoreCase))
	{
		return EP54CalloutPriority::Critical;
	}
	if (PriorityStr.Equals(TEXT("HIGH"), ESearchCase::IgnoreCase))
	{
		return EP54CalloutPriority::High;
	}
	return EP54CalloutPriority::Normal;
}

EP54CalloutFaction UP54AudioSubsystem::ParseFactionString(const FString& FactionStr)
{
	if (FactionStr.Equals(TEXT("CEFEO"), ESearchCase::IgnoreCase))
	{
		return EP54CalloutFaction::CEFEO;
	}
	if (FactionStr.Equals(TEXT("PLAYER_FOLEY"), ESearchCase::IgnoreCase))
	{
		return EP54CalloutFaction::PlayerFoley;
	}
	return EP54CalloutFaction::PAVN;
}
