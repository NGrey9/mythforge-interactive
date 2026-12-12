// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Core/P54GraphicsSettings.h"

#include "HAL/IConsoleManager.h"
#include "Project54.h"
#include "RHI.h"

void UP54GraphicsSettings::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	RuntimeState.bFSR3PluginAvailable = IsFSR3Available();
	RuntimeState.bDLSSPluginAvailable = IsDLSSAvailable();
	RuntimeState.LockedTextureStreamingPoolMB = kLockedStreamingPoolMB;

	ApplyAllGraphicsSettings(
		SavedProfile,
		bSavedHardwareLumen,
		SavedUpscaler,
		SavedUpscalerQuality);

	UE_LOG(
		LogProject54Optics,
		Log,
		TEXT("UP54GraphicsSettings initialized: Profile=%d, HWLumen=%s, Upscaler=%d (FSR3=%s, DLSS=%s), PoolSize=%d MB"),
		static_cast<int32>(RuntimeState.ActiveProfile),
		RuntimeState.bHardwareLumenActive ? TEXT("ON") : TEXT("OFF"),
		static_cast<int32>(RuntimeState.EffectiveUpscaler),
		RuntimeState.bFSR3PluginAvailable ? TEXT("Available") : TEXT("NotInstalled"),
		RuntimeState.bDLSSPluginAvailable ? TEXT("Available") : TEXT("NotInstalled"),
		kLockedStreamingPoolMB);
}

void UP54GraphicsSettings::Deinitialize()
{
	Super::Deinitialize();
}

bool UP54GraphicsSettings::HasConsoleVar(const TCHAR* CVarName)
{
	return IConsoleManager::Get().FindConsoleVariable(CVarName) != nullptr;
}

bool UP54GraphicsSettings::SetConsoleVarInt(const TCHAR* CVarName, int32 Value)
{
	if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(CVarName))
	{
		CVar->Set(Value, ECVF_SetByGameSetting);
		return true;
	}
	return false;
}

bool UP54GraphicsSettings::SetConsoleVarFloat(const TCHAR* CVarName, float Value)
{
	if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(CVarName))
	{
		CVar->Set(Value, ECVF_SetByGameSetting);
		return true;
	}
	return false;
}

float UP54GraphicsSettings::ResolveTSRScreenPercentage(EP54UpscalerQuality Quality)
{
	switch (Quality)
	{
		case EP54UpscalerQuality::Native:      return 100.0f;
		case EP54UpscalerQuality::Quality:     return 75.0f;
		case EP54UpscalerQuality::Balanced:    return 67.0f;
		case EP54UpscalerQuality::Performance: return 58.0f;
	}
	return 75.0f;
}

int32 UP54GraphicsSettings::ResolveFSR3QualityMode(EP54UpscalerQuality Quality)
{
	// GPUOpen FSR 3 UE5 plugin convention: 0=NativeAA, 1=Quality, 2=Balanced, 3=Performance
	switch (Quality)
	{
		case EP54UpscalerQuality::Native:      return 0;
		case EP54UpscalerQuality::Quality:     return 1;
		case EP54UpscalerQuality::Balanced:    return 2;
		case EP54UpscalerQuality::Performance: return 3;
	}
	return 1;
}

int32 UP54GraphicsSettings::ResolveDLSSQualityMode(EP54UpscalerQuality Quality)
{
	// NVIDIA NGX DLSS UE5 plugin convention: 0=DLAA/Native, 1=Quality, 2=Balanced, 3=Performance
	switch (Quality)
	{
		case EP54UpscalerQuality::Native:      return 0;
		case EP54UpscalerQuality::Quality:     return 1;
		case EP54UpscalerQuality::Balanced:    return 2;
		case EP54UpscalerQuality::Performance: return 3;
	}
	return 1;
}

bool UP54GraphicsSettings::IsFSR3Available() const
{
	return HasConsoleVar(TEXT("r.FidelityFX.FSR3.Enabled"));
}

bool UP54GraphicsSettings::IsDLSSAvailable() const
{
	return HasConsoleVar(TEXT("r.NGX.DLSS.Enable"));
}

bool UP54GraphicsSettings::IsHardwareRayTracingSupported() const
{
	if (!GRHISupportsRayTracing)
	{
		return false;
	}
	if (const IConsoleVariable* RTEnabled = IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing")))
	{
		return RTEnabled->GetInt() != 0;
	}
	return false;
}

void UP54GraphicsSettings::EnforceLockedVRAMPoolGuardrail()
{
	SetConsoleVarInt(TEXT("r.Streaming.PoolSize"), kLockedStreamingPoolMB);
	SetConsoleVarInt(TEXT("r.Streaming.LimitPoolSizeToVRAM"), 1);
	SetConsoleVarInt(TEXT("r.TonemapperFilm"), 1);
	SetConsoleVarFloat(TEXT("r.EyeAdaptation.LensAttenuation"), 0.78f);
	SetConsoleVarInt(TEXT("r.MotionBlurQuality"), 0);
	SetConsoleVarInt(TEXT("r.DepthOfFieldQuality"), 0);

	RuntimeState.LockedTextureStreamingPoolMB = kLockedStreamingPoolMB;
}

void UP54GraphicsSettings::ApplyGraphicsProfile(EP54GraphicsProfile Profile)
{
	RuntimeState.ActiveProfile = Profile;
	SavedProfile = Profile;

	if (Profile == EP54GraphicsProfile::ProfileA_LumenVSM)
	{
		// Profile A: 60 FPS Software Lumen + Virtual Shadow Maps (5.46 GB Peak VRAM)
		SetConsoleVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
		SetConsoleVarInt(TEXT("r.ReflectionMethod"), 1);
		SetConsoleVarInt(TEXT("r.Lumen.TraceMeshSDFs"), 1);
		SetConsoleVarInt(TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"), 1);
		SetConsoleVarInt(TEXT("r.Lumen.Reflections.Allow"), 1);
		SetConsoleVarInt(TEXT("r.Lumen.Reflections.ScreenTraces"), 1);
		SetConsoleVarInt(TEXT("r.LumenScene.SurfaceCache.AtlasSize"), 2048);

		SetConsoleVarInt(TEXT("r.Shadow.Virtual.Enable"), 1);
		SetConsoleVarInt(TEXT("r.Shadow.Virtual.MaxPhysicalPages"), kProfileA_VSMMaxPages);
		SetConsoleVarInt(TEXT("r.ContactShadows"), 1);

		SetConsoleVarInt(TEXT("r.VolumetricFog"), 1);
		SetConsoleVarInt(TEXT("r.VolumetricFog.GridPixelSize"), 8);
		SetConsoleVarInt(TEXT("r.VolumetricFog.GridSizeZ"), 64);
		SetConsoleVarInt(TEXT("r.BloomQuality"), 4);

		RuntimeState.ProjectedPeakVRAM_GB = kProfileA_PeakVRAM_GB;

		// Re-apply requested Software vs Hardware Lumen toggle under Profile A
		SetHardwareLumenEnabled(RuntimeState.bHardwareLumenRequested);
	}
	else
	{
		// Profile B: 60 FPS TSR/FSR3 Baked Lightmass Hybrid (4.69 GB Peak VRAM)
		SetConsoleVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 0);
		SetConsoleVarInt(TEXT("r.ReflectionMethod"), 2);
		SetConsoleVarInt(TEXT("r.Lumen.HardwareRayTracing"), 0);
		SetConsoleVarInt(TEXT("r.DistanceFieldAO"), 1);
		SetConsoleVarInt(TEXT("r.SSR.Quality"), 3);
		SetConsoleVarInt(TEXT("r.SSR.HalfResSceneColor"), 1);

		SetConsoleVarInt(TEXT("r.Shadow.Virtual.Enable"), 0);
		SetConsoleVarInt(TEXT("r.Shadow.MaxResolution"), 2048);
		SetConsoleVarInt(TEXT("r.Shadow.CSM.MaxCascades"), 3);
		SetConsoleVarInt(TEXT("r.DistanceFieldShadowing"), 1);
		SetConsoleVarInt(TEXT("r.ContactShadows"), 1);

		SetConsoleVarInt(TEXT("r.VolumetricFog"), 1);
		SetConsoleVarInt(TEXT("r.VolumetricFog.GridPixelSize"), 16);
		SetConsoleVarInt(TEXT("r.VolumetricFog.GridSizeZ"), 48);
		SetConsoleVarInt(TEXT("r.BloomQuality"), 3);

		RuntimeState.bHardwareLumenActive = false;
		RuntimeState.ProjectedPeakVRAM_GB = kProfileB_PeakVRAM_GB;
	}

	EnforceLockedVRAMPoolGuardrail();
	OnGraphicsProfileChanged.Broadcast(RuntimeState);
}

bool UP54GraphicsSettings::SetHardwareLumenEnabled(bool bEnableHardwareRT)
{
	RuntimeState.bHardwareLumenRequested = bEnableHardwareRT;
	bSavedHardwareLumen = bEnableHardwareRT;

	const bool bCanEnableHW =
		bEnableHardwareRT &&
		(RuntimeState.ActiveProfile == EP54GraphicsProfile::ProfileA_LumenVSM) &&
		IsHardwareRayTracingSupported();

	SetConsoleVarInt(TEXT("r.Lumen.HardwareRayTracing"), bCanEnableHW ? 1 : 0);
	SetConsoleVarInt(TEXT("r.Lumen.HardwareRayTracing.LightingMode"), bCanEnableHW ? 1 : 0);
	RuntimeState.bHardwareLumenActive = bCanEnableHW;

	if (bEnableHardwareRT && !bCanEnableHW)
	{
		UE_LOG(
			LogProject54Optics,
			Log,
			TEXT("Hardware Lumen RT requested but unavailable (Profile=%d, RHISupportsRT=%s). Keeping Software Lumen SDF (r.Lumen.HardwareRayTracing=0)."),
			static_cast<int32>(RuntimeState.ActiveProfile),
			GRHISupportsRayTracing ? TEXT("true") : TEXT("false"));
	}

	EnforceLockedVRAMPoolGuardrail();
	OnGraphicsProfileChanged.Broadcast(RuntimeState);
	return RuntimeState.bHardwareLumenActive;
}

EP54UpscalerMode UP54GraphicsSettings::SetUpscalerMode(
	EP54UpscalerMode RequestedMode,
	EP54UpscalerQuality Quality)
{
	RuntimeState.RequestedUpscaler = RequestedMode;
	RuntimeState.UpscalerQuality = Quality;
	RuntimeState.bFSR3PluginAvailable = IsFSR3Available();
	RuntimeState.bDLSSPluginAvailable = IsDLSSAvailable();

	SavedUpscaler = RequestedMode;
	SavedUpscalerQuality = Quality;

	// Disable third-party plugins cleanly before enabling the selected scaler
	SetConsoleVarInt(TEXT("r.FidelityFX.FSR3.Enabled"), 0);
	SetConsoleVarInt(TEXT("r.FidelityFX.FI.Enabled"), 0);
	SetConsoleVarInt(TEXT("r.NGX.DLSS.Enable"), 0);

	// Always keep UE5.5 TSR configured as base temporal AA pipeline
	SetConsoleVarInt(TEXT("r.AntiAliasingMethod"), 4);
	SetConsoleVarInt(TEXT("r.TemporalAA.Upsampling"), 1);
	SetConsoleVarInt(TEXT("r.TSR.History.ScreenPercentage"), 100);
	SetConsoleVarInt(TEXT("r.TSR.ShadingRejection.Flickering"), 1);

	const float TargetScreenPct = ResolveTSRScreenPercentage(Quality);
	EP54UpscalerMode Effective = EP54UpscalerMode::TSR;

	if (RequestedMode == EP54UpscalerMode::FSR3 && RuntimeState.bFSR3PluginAvailable)
	{
		SetConsoleVarInt(TEXT("r.FidelityFX.FSR3.Enabled"), 1);
		SetConsoleVarInt(TEXT("r.FidelityFX.FSR3.QualityMode"), ResolveFSR3QualityMode(Quality));
		SetConsoleVarInt(TEXT("r.FidelityFX.FI.Enabled"), 0);
		Effective = EP54UpscalerMode::FSR3;
	}
	else if (RequestedMode == EP54UpscalerMode::DLSS && RuntimeState.bDLSSPluginAvailable)
	{
		SetConsoleVarInt(TEXT("r.NGX.DLSS.Enable"), 1);
		SetConsoleVarInt(TEXT("r.NGX.DLSS.Quality"), ResolveDLSSQualityMode(Quality));
		Effective = EP54UpscalerMode::DLSS;
	}
	else
	{
		if (RequestedMode != EP54UpscalerMode::TSR)
		{
			UE_LOG(
				LogProject54Optics,
				Log,
				TEXT("Requested upscaler %d plugin is not installed; falling back cleanly to UE5.5 TSR (ScreenPercentage=%.0f)."),
				static_cast<int32>(RequestedMode),
				TargetScreenPct);
		}
		SetConsoleVarFloat(TEXT("r.ScreenPercentage"), TargetScreenPct);
		Effective = EP54UpscalerMode::TSR;
	}

	RuntimeState.EffectiveUpscaler = Effective;
	RuntimeState.ScreenPercentage = TargetScreenPct;

	EnforceLockedVRAMPoolGuardrail();
	OnGraphicsProfileChanged.Broadcast(RuntimeState);
	return Effective;
}

void UP54GraphicsSettings::ApplyAllGraphicsSettings(
	EP54GraphicsProfile Profile,
	bool bEnableHardwareLumen,
	EP54UpscalerMode UpscalerMode,
	EP54UpscalerQuality Quality)
{
	RuntimeState.bHardwareLumenRequested = bEnableHardwareLumen;
	bSavedHardwareLumen = bEnableHardwareLumen;

	ApplyGraphicsProfile(Profile);
	SetUpscalerMode(UpscalerMode, Quality);
}
