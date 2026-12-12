// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Project54.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY(LogProject54);
DEFINE_LOG_CATEGORY(LogProject54Ballistics);
DEFINE_LOG_CATEGORY(LogProject54AI);
DEFINE_LOG_CATEGORY(LogProject54Optics);
DEFINE_LOG_CATEGORY(LogProject54Audio);

void FProject54Module::StartupModule()
{
	UE_LOG(
		LogProject54,
		Log,
		TEXT("Project: 54 Runtime Module initialized — Hill A1 (Eliane 2, 1954) Bodycam Tactical FPS Kernel Ready."));
}

void FProject54Module::ShutdownModule()
{
	UE_LOG(
		LogProject54,
		Log,
		TEXT("Project: 54 Runtime Module shut down cleanly."));
}

IMPLEMENT_PRIMARY_GAME_MODULE(FProject54Module, Project54, "Project54");
