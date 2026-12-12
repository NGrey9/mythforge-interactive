// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"

#include "P54GraphicsSettings.generated.h"

// -----------------------------------------------------------------------------
// UE5.5 Runtime Graphics & Upscaling Profiles (art-pipeline/performance-budgets.md)
//   - Profile A: 60 FPS Software Lumen + VSM (5.46 GB Peak VRAM, Hardware RT optional)
//   - Profile B: 60 FPS TSR/FSR3 Baked Lightmass Hybrid (4.69 GB Peak VRAM)
//   - Hard VRAM Lock: r.Streaming.PoolSize=2200 strictly enforced across ALL profiles
// -----------------------------------------------------------------------------

UENUM(BlueprintType)
enum class EP54GraphicsProfile : uint8
{
	ProfileA_LumenVSM    = 0 UMETA(DisplayName = "Profile A: 60 FPS Lumen + VSM (5.46 GB VRAM)"),
	ProfileB_Hybrid60FPS = 1 UMETA(DisplayName = "Profile B: 60 FPS TSR/FSR3 Hybrid (4.69 GB VRAM)")
};

UENUM(BlueprintType)
enum class EP54UpscalerMode : uint8
{
	TSR  = 0 UMETA(DisplayName = "UE5.5 TSR (Default)"),
	FSR3 = 1 UMETA(DisplayName = "AMD FidelityFX FSR 3 (Optional Plugin)"),
	DLSS = 2 UMETA(DisplayName = "NVIDIA DLSS (Optional Plugin)")
};

UENUM(BlueprintType)
enum class EP54UpscalerQuality : uint8
{
	Native      = 0 UMETA(DisplayName = "Native (100%)"),
	Quality     = 1 UMETA(DisplayName = "Quality (75% TSR / 1.5x)"),
	Balanced    = 2 UMETA(DisplayName = "Balanced (67% TSR / 1.7x)"),
	Performance = 3 UMETA(DisplayName = "Performance (58% TSR / 2.0x)")
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54GraphicsRuntimeState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	EP54GraphicsProfile ActiveProfile = EP54GraphicsProfile::ProfileA_LumenVSM;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	EP54UpscalerMode RequestedUpscaler = EP54UpscalerMode::TSR;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	EP54UpscalerMode EffectiveUpscaler = EP54UpscalerMode::TSR;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	EP54UpscalerQuality UpscalerQuality = EP54UpscalerQuality::Quality;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	bool bHardwareLumenRequested = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	bool bHardwareLumenActive = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	bool bFSR3PluginAvailable = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	bool bDLSSPluginAvailable = false;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	int32 LockedTextureStreamingPoolMB = 2200;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	float ProjectedPeakVRAM_GB = 5.46f;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Graphics")
	float ScreenPercentage = 75.0f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
	FOnP54GraphicsProfileChanged,
	const FP54GraphicsRuntimeState&, NewState);

/**
 * Runtime UE5.5 Console Variable Manager for Project: 54.
 * Switches cleanly between Profile A (Lumen+VSM, 5.46 GB VRAM) and Profile B
 * (60 FPS TSR/FSR3 Hybrid, 4.69 GB VRAM), manages Software vs Hardware Lumen RT,
 * and selects TSR / AMD FSR 3 / NVIDIA DLSS with graceful fallback when optional
 * third-party upscaler plugins are absent.
 */
UCLASS(Config = Game, DefaultConfig)
class PROJECT54_API UP54GraphicsSettings : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 kLockedStreamingPoolMB = 2200;
	static constexpr int32 kProfileA_VSMMaxPages = 1536;
	static constexpr float kProfileA_PeakVRAM_GB = 5.46f;
	static constexpr float kProfileB_PeakVRAM_GB = 4.69f;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Switches between Profile A (Lumen+VSM) and Profile B (60 FPS Baked Hybrid). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Graphics")
	void ApplyGraphicsProfile(EP54GraphicsProfile Profile);

	/** Toggles Hardware Ray-Traced Lumen (RTX) vs Software Lumen SDF (Default). Returns true if Hardware RT became active. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Graphics")
	bool SetHardwareLumenEnabled(bool bEnableHardwareRT);

	/** Selects TSR (default), AMD FSR 3, or NVIDIA DLSS. Falls back cleanly to TSR if plugin CVar is absent. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Graphics")
	EP54UpscalerMode SetUpscalerMode(
		EP54UpscalerMode RequestedMode,
		EP54UpscalerQuality Quality = EP54UpscalerQuality::Quality);

	/** Applies Profile, Lumen RT mode, and Upscaler atomically while enforcing the 2200 MB texture pool ceiling. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Graphics")
	void ApplyAllGraphicsSettings(
		EP54GraphicsProfile Profile,
		bool bEnableHardwareLumen,
		EP54UpscalerMode UpscalerMode,
		EP54UpscalerQuality Quality);

	/** Re-asserts r.Streaming.PoolSize=2200 and ACES/Histogram Auto-Exposure invariants. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Graphics")
	void EnforceLockedVRAMPoolGuardrail();

	UFUNCTION(BlueprintPure, Category = "Project54|Graphics")
	bool IsFSR3Available() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Graphics")
	bool IsDLSSAvailable() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Graphics")
	bool IsHardwareRayTracingSupported() const;

	UFUNCTION(BlueprintPure, Category = "Project54|Graphics")
	const FP54GraphicsRuntimeState& GetRuntimeState() const { return RuntimeState; }

	UPROPERTY(BlueprintAssignable, Category = "Project54|Graphics|Events")
	FOnP54GraphicsProfileChanged OnGraphicsProfileChanged;

protected:
	static bool SetConsoleVarInt(const TCHAR* CVarName, int32 Value);
	static bool SetConsoleVarFloat(const TCHAR* CVarName, float Value);
	static bool HasConsoleVar(const TCHAR* CVarName);
	static float ResolveTSRScreenPercentage(EP54UpscalerQuality Quality);
	static int32 ResolveFSR3QualityMode(EP54UpscalerQuality Quality);
	static int32 ResolveDLSSQualityMode(EP54UpscalerQuality Quality);

	UPROPERTY(Config)
	EP54GraphicsProfile SavedProfile = EP54GraphicsProfile::ProfileA_LumenVSM;

	UPROPERTY(Config)
	bool bSavedHardwareLumen = false;

	UPROPERTY(Config)
	EP54UpscalerMode SavedUpscaler = EP54UpscalerMode::TSR;

	UPROPERTY(Config)
	EP54UpscalerQuality SavedUpscalerQuality = EP54UpscalerQuality::Quality;

	UPROPERTY(Transient)
	FP54GraphicsRuntimeState RuntimeState;
};
