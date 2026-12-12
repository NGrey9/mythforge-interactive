// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "Sound/SoundBase.h"

#include "P54AudioSubsystem.generated.h"

class AActor;
class UAudioComponent;
class USoundAttenuation;
class USoundClass;
class USoundMix;
class UWorld;

// -----------------------------------------------------------------------------
// Acoustic Surface & Environment Contracts
// Synchronized 1:1 with design/audio-ui/metasounds-chestmic-spec.md,
// design/audio-ui/sfx-manifest.json, and Config/DefaultEngine.ini.
// -----------------------------------------------------------------------------

UENUM(BlueprintType)
enum class EP54AcousticSurfaceType : uint8
{
	Wood                     = 0 UMETA(DisplayName = "Wood / Timber"),
	ColonialBrick            = 1 UMETA(DisplayName = "Colonial Brick (30-40 cm)"),
	WetMudSandbag            = 2 UMETA(DisplayName = "Wet Red-Clay Mud / Sandbag"),
	BunkerConcrete           = 3 UMETA(DisplayName = "Reinforced Bunker Concrete"),
	CorrugatedIron           = 4 UMETA(DisplayName = "Corrugated Iron / Sheet Metal"),
	ColonialPlasterBrick1946 = 5 UMETA(DisplayName = "1946 Hanoi 14 cm Plaster Brick"),
	BarricadeTimberFurniture = 6 UMETA(DisplayName = "Barricade Timber / Furniture"),
	LightTankArmor           = 7 UMETA(DisplayName = "Light Armor Steel (RHA)"),
	None                     = 255 UMETA(DisplayName = "None")
};

UENUM(BlueprintType)
enum class EP54AcousticEnvironmentProfile : uint8
{
	HillA1_WetRedClayTrench         = 0 UMETA(DisplayName = "Hill A1 1954 Wet Red-Clay Trench (RT60 0.28s)"),
	Hanoi1946_ColonialBrickShophouse = 1 UMETA(DisplayName = "Hanoi 1946 Colonial Brick Shophouse (RT60 0.65s)"),
	HamNgam_ResonantMasonryBunker   = 2 UMETA(DisplayName = "Ham Ngam Subterranean Bunker (RT60 1.15s)"),
	HillA1_TimberPillbox            = 3 UMETA(DisplayName = "Hill A1 Timber Outpost Pillbox (RT60 0.48s)"),
	Hanoi1946_WetBoulevard          = 4 UMETA(DisplayName = "Hanoi 1946 Rain-Slicked Boulevard (RT60 0.44s)"),
	AA37_OpenClayPit                = 5 UMETA(DisplayName = "Ch8 37mm AA Open Clay Pit (RT60 0.34s)")
};

UENUM(BlueprintType)
enum class EP54SubtitleDisplayMode : uint8
{
	Off   = 0 UMETA(DisplayName = "Off (Pure 1954 Zero-HUD)"),
	VI    = 1 UMETA(DisplayName = "Vietnamese (VI)"),
	EN    = 2 UMETA(DisplayName = "English (EN)"),
	VI_EN = 3 UMETA(DisplayName = "Bilingual (VI + EN)")
};

UENUM(BlueprintType)
enum class EP54SubtitleDirection : uint8
{
	Front = 0 UMETA(DisplayName = "[FRONT]"),
	Right = 1 UMETA(DisplayName = "[R]"),
	Left  = 2 UMETA(DisplayName = "[L]"),
	Rear  = 3 UMETA(DisplayName = "[REAR]")
};

UENUM(BlueprintType)
enum class EP54CalloutPriority : uint8
{
	Normal   = 0 UMETA(DisplayName = "Normal"),
	High     = 1 UMETA(DisplayName = "High"),
	Critical = 2 UMETA(DisplayName = "Critical Threat Telegraph")
};

UENUM(BlueprintType)
enum class EP54CalloutFaction : uint8
{
	PAVN        = 0 UMETA(DisplayName = "[VI] PAVN / Tu Ve"),
	CEFEO       = 1 UMETA(DisplayName = "[FR] French Union"),
	PlayerFoley = 2 UMETA(DisplayName = "[SFX] Player Foley")
};

// -----------------------------------------------------------------------------
// Steam Audio Physical Material & Room-Volume Acoustic Profiles
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54SteamAudioMaterialProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	EP54AcousticSurfaceType SurfaceType = EP54AcousticSurfaceType::WetMudSandbag;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float AbsorptionLow = 0.45f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float AbsorptionMid = 0.62f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float AbsorptionHigh = 0.78f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float Scattering = 0.75f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float TransmissionLow = 0.04f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float TransmissionMid = 0.015f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float TransmissionHigh = 0.004f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SteamAudio")
	float BaseOcclusionAttenuationDb = -16.0f;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54RoomAcousticProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	EP54AcousticEnvironmentProfile ProfileType = EP54AcousticEnvironmentProfile::HillA1_WetRedClayTrench;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	FName ProfileId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float RT60Sec = 0.28f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float RT60LowSec = 0.36f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float RT60MidSec = 0.28f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float RT60HighSec = 0.16f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float FlutterEchoIntensity = 0.12f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float EarlyReflectionPreDelayMs = 12.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float WetReverbSendGain = 0.22f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	float IndoorOverpressureBoostDb = 0.8f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Acoustics")
	EP54AcousticSurfaceType DominantSurface = EP54AcousticSurfaceType::WetMudSandbag;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54SteamAudioOcclusionSample
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float DistanceMeters = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float WallOcclusion01 = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float TransmissionLow01 = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float TransmissionMid01 = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float TransmissionHigh01 = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float EffectiveLowPassHz = 20000.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	float OcclusionAttenuationDb = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	EP54AcousticSurfaceType OccludingSurface = EP54AcousticSurfaceType::None;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	int32 RaysBlocked = 0;

	UPROPERTY(BlueprintReadOnly, Category = "SteamAudio")
	int32 RaysCast = 0;
};

// -----------------------------------------------------------------------------
// Chest-Mic Dynamic Saturation / Soft-Clipper DSP State
// Ceiling = -3.0 dBFS (0.707946 linear), tanh triggered > 135 dB SPL within 2.5 m
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54ChestMicDSPState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float PeakSPLAtChestDb = 60.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float MicClipDrive01 = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float CeilingDbfs = -3.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float CeilingLinear = 0.707946f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float SaturationThresholdSplDb = 135.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float NearFieldRadiusMeters = 2.5f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float PreGainMultiplier = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	float AGCDuckGainDb = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "ChestMicDSP")
	bool bSaturationActive = false;
};

// -----------------------------------------------------------------------------
// Blast Concussion & P0 Tinnitus-Safe Accessibility Filter State
// Authentic: 600 Hz LPF + 4.2 kHz ring (<= -18 dBFS RMS) over 4.5s
// Safe Filter: 180 Hz underwater LPF + 0 Hz ring (-144 dBFS) + 55-95 Hz sub-rumble
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54TinnitusState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	bool bIsActive = false;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	bool bSafeFilterEnabled = false;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float Intensity01 = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float ElapsedSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float DurationSec = 4.5f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float CurrentLowPassCutoffHz = 20000.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float RingToneHz = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float RingToneGainDb = -144.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Tinnitus")
	float SafeUnderwaterRumbleGainDb = -144.0f;
};

// -----------------------------------------------------------------------------
// Weapon 5-Layer Acoustic Specification (All 12 Weapons + PU Sniper Variant)
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54WeaponAcousticSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	FName WeaponId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	float MuzzleVelocityMPS = 820.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	float LoudnessDbAt1M = 164.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	bool bSupersonic = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	float ChestMicDriveOutdoor = 0.65f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	float ChestMicDriveIndoor = 0.90f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	float TinnitusTriggerRadiusCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	FString PrimaryFMODEvent;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	FString MetaSoundAssetPath;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	TSoftObjectPtr<USoundBase> MetaSoundOverride;
};

// -----------------------------------------------------------------------------
// Zero-HUD Directional Callout & Subtitle Registry (69 Hill A1 + 24 Campaign = 93)
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54CalloutLocalizationEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FName LocId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString Category;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString ChapterScope;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString BankName;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString FMODEventPath;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString MetaSoundAssetPath;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString BusPath;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	EP54CalloutFaction Faction = EP54CalloutFaction::PAVN;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString Speaker;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	EP54CalloutPriority Priority = EP54CalloutPriority::Normal;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	float CooldownSec = 4.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	float OcclusionFloorDb = -18.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	float TelegraphWindowSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString TextOriginal;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString TextVI;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString TextEN;

	UPROPERTY(BlueprintReadOnly, Category = "Callouts")
	FString TextFR;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54ActiveSubtitleEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	FName LocId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	FString FactionTag;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	FString DirectionTag;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	EP54SubtitleDirection Direction = EP54SubtitleDirection::Front;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	FString Speaker;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	FString FormattedText;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	EP54CalloutPriority Priority = EP54CalloutPriority::Normal;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	float RemainingSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	float TotalDurationSec = 2.5f;

	UPROPERTY(BlueprintReadOnly, Category = "Subtitles")
	float AzimuthDeg = 0.0f;
};

// -----------------------------------------------------------------------------
// Dynamic Multicast Delegates for Blueprint UI, MetaSounds, AI & FMOD Bridges
// -----------------------------------------------------------------------------

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
	FOnP54SubtitlesUpdated,
	const TArray<FP54ActiveSubtitleEntry>&, ActiveSubtitles);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
	FOnP54ChestMicDSPUpdated,
	const FP54ChestMicDSPState&, ChestMicState);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
	FOnP54TinnitusStateUpdated,
	const FP54TinnitusState&, TinnitusState);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_SixParams(
	FOnP54SpatialAudioDispatched,
	FName, EventKey,
	const FString&, FMODEventPath,
	FVector, WorldLocation,
	float, WallOcclusion01,
	float, IsIndoor01,
	float, MicClipDrive01);

// -----------------------------------------------------------------------------
// UP54AudioSubsystem — Production UE5.5 MetaSounds / FMOD + Steam Audio Router
// -----------------------------------------------------------------------------

UCLASS(Config = Game, DefaultConfig)
class PROJECT54_API UP54AudioSubsystem
	: public UGameInstanceSubsystem
	, public FTickableGameObject
{
	GENERATED_BODY()

public:
	// Locked acoustic & performance constants (design/audio-ui/metasounds-chestmic-spec.md)
	static constexpr float kSpeedOfSoundMPS              = 343.0f;
	static constexpr float kSupersonicWhizRadiusCm       = 250.0f;
	static constexpr float kChestMicCeilingDbfs          = -3.0f;
	static constexpr float kChestMicCeilingLinear        = 0.707946f;
	static constexpr float kChestMicThresholdSplDb       = 135.0f;
	static constexpr float kChestMicNearFieldRadiusM     = 2.5f;
	static constexpr float kChestMicAttackSec            = 0.0015f;
	static constexpr float kChestMicReleaseSec           = 0.220f;
	static constexpr float kTinnitusDefaultDurationSec   = 4.5f;
	static constexpr float kTinnitusAuthenticMinLpfHz    = 600.0f;
	static constexpr float kTinnitusSafeMinLpfHz         = 180.0f;
	static constexpr float kTinnitusAuthenticRingHz      = 4200.0f;
	static constexpr float kTinnitusAuthenticRingCapDbfs = -18.0f;
	static constexpr float kAudioMaxFrequencyHz          = 20000.0f;
	static constexpr float kDefaultSubtitleMinSec        = 2.2f;
	static constexpr float kDefaultSubtitleMaxSec        = 4.5f;
	static constexpr int32 kMaxSimultaneousSubtitles     = 2;
	static constexpr int32 kMaxRealVoicesBudget          = 48;
	static constexpr int32 kMaxSteamAudioRaysPerFrame    = 128;

	// USubsystem lifecycle
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// FTickableGameObject interface
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickable() const override;
	virtual bool IsTickableInEditor() const override { return false; }
	virtual UWorld* GetTickableGameObjectWorld() const override;

	// -------------------------------------------------------------------------
	// Localization Loader (69 Hill A1 entries + 24 Campaign Extension = 93)
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Localization", meta = (AutoCreateRefTerm = "OptionalAbsoluteJsonPath"))
	bool LoadCalloutLocalizationTable(const FString& OptionalAbsoluteJsonPath);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Localization")
	int32 GetLoadedCalloutCount() const { return CalloutRegistry.Num(); }

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Localization")
	bool FindCalloutEntry(FName LocId, FP54CalloutLocalizationEntry& OutEntry) const;

	// -------------------------------------------------------------------------
	// 5-Layer Gunshot, Bullet Passby, Impacts & Explosions
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Weapons")
	UAudioComponent* PlayWeaponFire5Layer(
		FName WeaponId,
		const FVector& MuzzleWorldPos,
		bool bIsPlayerWeapon,
		EP54AcousticSurfaceType GroundSurfaceForCasings = EP54AcousticSurfaceType::WetMudSandbag);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Weapons")
	UAudioComponent* PlayWeaponMechanicalEvent(
		const FString& EventPath,
		const FVector& WorldPos,
		float LoudnessDbAt1M = 95.0f,
		USoundBase* OptionalMetaSoundAsset = nullptr);

	// Returns computed crack-before-boom arrival delay in seconds (0 if subsonic or invalid)
	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Threats")
	float PlayBulletPassby(
		const FVector& ClosestPointWorld,
		const FVector& ShooterOriginWorld,
		float BulletSpeedMPS,
		bool bIsRifleCaliber);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Impacts")
	void PlayBulletImpact(
		EP54AcousticSurfaceType SurfaceType,
		const FVector& ImpactWorldPos,
		bool bIsExitPenetration,
		bool bIsRifleCaliber);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Explosions")
	void TriggerExplosion(
		FName ExplosionId,
		const FVector& EpicenterWorld,
		float TinnitusTriggerRadiusCm,
		float SourceLoudnessDbAt1M = 188.0f);

	// -------------------------------------------------------------------------
	// Chest-Mic Dynamic Saturation / Soft-Clipper DSP (-3.0 dBFS tanh)
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|ChestMicDSP")
	static float ComputeSPLAtChestDb(
		float SourceLoudnessDbAt1M,
		float DistanceMeters,
		float IsIndoor01,
		float WallOcclusion01);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|ChestMicDSP")
	static float ApplyChestMicSoftClipper(float LinearInputSample, float MicClipDrive01);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|ChestMicDSP")
	void InjectChestMicSPLImpulse(
		float SourceLoudnessDbAt1M,
		float DistanceMeters,
		float WallOcclusion01);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|ChestMicDSP")
	const FP54ChestMicDSPState& GetChestMicDSPState() const { return ChestMicState; }

	// -------------------------------------------------------------------------
	// Steam Audio Volumetric Occlusion & Room-Volume Acoustic Profiles
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|SteamAudio")
	FP54SteamAudioOcclusionSample EvaluateSteamAudioOcclusion(
		const FVector& SourceWorldPos,
		float OcclusionFloorDb = -24.0f,
		bool bUseVolumetricBundle = true);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|SteamAudio")
	float SampleListenerEnclosure(const FVector& ListenerWorldPos, float DeltaTimeSec);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|RoomAcoustics")
	void SetActiveAcousticEnvironment(EP54AcousticEnvironmentProfile ProfileType, bool bLockOverride = true);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|RoomAcoustics")
	void ClearAcousticEnvironmentOverride();

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|RoomAcoustics")
	FP54RoomAcousticProfile GetActiveAcousticEnvironment() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|RoomAcoustics")
	bool GetRoomAcousticProfile(EP54AcousticEnvironmentProfile ProfileType, FP54RoomAcousticProfile& OutProfile) const;

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|SteamAudio")
	float GetSmoothedIsIndoor() const { return SmoothedIsIndoor01; }

	// -------------------------------------------------------------------------
	// Blast Tinnitus & Mandatory P0 Tinnitus-Safe Accessibility Filter
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Accessibility")
	void TriggerBlastTinnitus(float Intensity01, float DurationSec = 4.5f);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Accessibility")
	void SetTinnitusSafeFilter(bool bEnabled);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Accessibility")
	bool IsTinnitusSafeFilterEnabled() const { return bTinnitusSafeFilter; }

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Accessibility")
	const FP54TinnitusState& GetTinnitusState() const { return TinnitusState; }

	// -------------------------------------------------------------------------
	// Zero-HUD Diegetic Vitals & Directional VI/FR Subtitle Dispatch
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Vitals")
	void UpdateDiegeticVitals(float HealthPct, float StaminaPct, float SuppressionLevel01);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Subtitles")
	void SetSubtitleDisplayMode(EP54SubtitleDisplayMode NewMode);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Subtitles")
	EP54SubtitleDisplayMode GetSubtitleDisplayMode() const { return SubtitleDisplayMode; }

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Callouts", meta = (AutoCreateRefTerm = "FallbackWorldPos"))
	bool PlayTacticalCallout(
		FName LocId,
		AActor* SpeakerActor,
		const FVector& FallbackWorldPos,
		bool bForceCriticalOverride = false);

	UFUNCTION(BlueprintPure, Category = "Project54|Audio|Subtitles")
	const TArray<FP54ActiveSubtitleEntry>& GetActiveSubtitles() const { return ActiveSubtitles; }

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Subtitles")
	void ClearActiveSubtitles();

	// -------------------------------------------------------------------------
	// Asset Registration (Optional MetaSound / Mix Overrides from DataAssets/BP)
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Config")
	void RegisterWeaponMetaSound(FName WeaponId, USoundBase* MetaSoundAsset);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Config")
	void RegisterSurfaceImpactMetaSound(EP54AcousticSurfaceType SurfaceType, USoundBase* MetaSoundAsset);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Config")
	void RegisterExplosionMetaSound(FName ExplosionId, USoundBase* MetaSoundAsset);

	UFUNCTION(BlueprintCallable, Category = "Project54|Audio|Config")
	void ConfigureAudioRoutingAssets(
		USoundAttenuation* InSteamAudioAttenuation,
		USoundMix* InMasterMix,
		USoundClass* InCombatSoundClass,
		USoundBase* InTinnitusLoopMetaSound,
		USoundBase* InBulletSnapMetaSound,
		USoundBase* InSubsonicWhizMetaSound);

	// -------------------------------------------------------------------------
	// Public Event Delegates
	// -------------------------------------------------------------------------

	UPROPERTY(BlueprintAssignable, Category = "Project54|Audio|Events")
	FOnP54SubtitlesUpdated OnSubtitlesUpdated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Audio|Events")
	FOnP54ChestMicDSPUpdated OnChestMicDSPUpdated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Audio|Events")
	FOnP54TinnitusStateUpdated OnTinnitusStateUpdated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Audio|Events")
	FOnP54SpatialAudioDispatched OnSpatialAudioDispatched;

protected:
	void RegisterDefaultSteamAudioMaterials();
	void RegisterDefaultRoomAcousticProfiles();
	void RegisterDefaultWeaponAcousticSpecs();
	void RegisterDefaultImpactAndExplosionMetaSounds();
	bool ParseCalloutEntriesArray(
		const TArray<TSharedPtr<class FJsonValue>>& JsonArray,
		const FString& DefaultBankName,
		int32& InOutLoadedCount);

	bool GetListenerTransform(FVector& OutLocation, FVector& OutForward, FVector& OutRight) const;
	EP54AcousticSurfaceType ResolveSurfaceFromPhysicalMaterial(const class UPhysicalMaterial* PhysMat) const;
	FP54SteamAudioMaterialProfile GetMaterialProfile(EP54AcousticSurfaceType SurfaceType) const;

	void UpdateChestMicEnvelope(float DeltaTime);
	void UpdateTinnitusRecovery(float DeltaTime);
	void UpdateActiveSubtitles(float DeltaTime);
	void PruneAndSyncActiveAudioComponents();
	void PushGlobalParametersToComponent(UAudioComponent* AudioComp, const FP54SteamAudioOcclusionSample* OptionalOcclusion = nullptr) const;
	void EnsureTinnitusAudioComponent();
	void DispatchSubtitleForCallout(
		const FP54CalloutLocalizationEntry& Entry,
		const FVector& SpeakerWorldPos);

	static EP54SubtitleDirection ComputeSubtitleDirection(
		const FVector& ListenerPos,
		const FVector& ListenerForward,
		const FVector& ListenerRight,
		const FVector& SpeakerPos,
		float& OutAzimuthDeg);

	static FString GetDirectionBracketTag(EP54SubtitleDirection Direction);
	static FString GetFactionBracketTag(EP54CalloutFaction Faction);
	static EP54CalloutPriority ParsePriorityString(const FString& PriorityStr);
	static EP54CalloutFaction ParseFactionString(const FString& FactionStr);

	// P0 Mandatory Accessibility & Zero-HUD Settings
	UPROPERTY(Config, BlueprintReadOnly, Category = "Project54|Audio|Accessibility")
	bool bTinnitusSafeFilter = false;

	UPROPERTY(Config, BlueprintReadOnly, Category = "Project54|Audio|Subtitles")
	EP54SubtitleDisplayMode SubtitleDisplayMode = EP54SubtitleDisplayMode::Off;

	// Live DSP & Acoustic State
	UPROPERTY(Transient)
	FP54ChestMicDSPState ChestMicState;

	UPROPERTY(Transient)
	FP54TinnitusState TinnitusState;

	UPROPERTY(Transient)
	EP54AcousticEnvironmentProfile ActiveEnvironmentProfile = EP54AcousticEnvironmentProfile::HillA1_WetRedClayTrench;

	UPROPERTY(Transient)
	bool bEnvironmentOverrideLocked = false;

	UPROPERTY(Transient)
	float SmoothedIsIndoor01 = 0.0f;

	UPROPERTY(Transient)
	float CurrentHealthPct = 100.0f;

	UPROPERTY(Transient)
	float CurrentStaminaPct = 100.0f;

	UPROPERTY(Transient)
	float CurrentSuppression01 = 0.0f;

	// Lookup Tables
	UPROPERTY(Transient)
	TMap<EP54AcousticSurfaceType, FP54SteamAudioMaterialProfile> SteamAudioMaterials;

	UPROPERTY(Transient)
	TMap<EP54AcousticEnvironmentProfile, FP54RoomAcousticProfile> RoomAcousticProfiles;

	UPROPERTY(Transient)
	TMap<FName, FP54WeaponAcousticSpec> WeaponAcousticSpecs;

	UPROPERTY(Transient)
	TMap<EP54AcousticSurfaceType, TSoftObjectPtr<USoundBase>> SurfaceImpactMetaSounds;

	UPROPERTY(Transient)
	TMap<FName, TSoftObjectPtr<USoundBase>> ExplosionMetaSounds;

	UPROPERTY(Transient)
	TMap<FName, FP54CalloutLocalizationEntry> CalloutRegistry;

	UPROPERTY(Transient)
	TArray<FP54ActiveSubtitleEntry> ActiveSubtitles;

	// Per-speaker cooldown tracking (key = Actor unique ID or Speaker name hash -> world time sec)
	TMap<FName, double> SpeakerLastCalloutTimeSec;

	// Optional UE5.5 MetaSound / Attenuation / Mix assets configured in Blueprint or DataAsset
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> SteamAudioAttenuationAsset = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USoundMix> MasterCombatSoundMix = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USoundClass> CombatSoundClass = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> TinnitusLoopMetaSoundAsset = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> BulletSnapMetaSoundAsset = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> SubsonicWhizMetaSoundAsset = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> PersistentTinnitusComponent = nullptr;

	TArray<TWeakObjectPtr<UAudioComponent>> ActiveSpatialComponents;

	// Per-frame performance guardrails
	int32 FrameSteamAudioRaysUsed = 0;
	double SubsystemElapsedSec = 0.0;
	bool bIsSubsystemInitialized = false;
};
