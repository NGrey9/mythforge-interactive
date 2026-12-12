// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

using UnrealBuildTool;
using System.Collections.Generic;

public class Project54Target : TargetRules
{
	public Project54Target(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V5;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_4;
		CppStandard = CppStandardVersion.Cpp20;

		ExtraModuleNames.AddRange(new string[] { "Project54" });
	}
}
