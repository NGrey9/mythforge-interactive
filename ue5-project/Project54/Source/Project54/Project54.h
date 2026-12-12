// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Modules/ModuleInterface.h"

DECLARE_LOG_CATEGORY_EXTERN(LogProject54, Log, All);
DECLARE_LOG_CATEGORY_EXTERN(LogProject54Ballistics, Log, All);
DECLARE_LOG_CATEGORY_EXTERN(LogProject54AI, Log, All);
DECLARE_LOG_CATEGORY_EXTERN(LogProject54Optics, Log, All);
DECLARE_LOG_CATEGORY_EXTERN(LogProject54Audio, Log, All);

class FProject54Module : public IModuleInterface
{
public:
	virtual void StartupModule() override;
	virtual void ShutdownModule() override;
};
