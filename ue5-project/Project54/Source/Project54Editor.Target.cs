// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

using UnrealBuildTool;
using System.Collections.Generic;

public class Project54EditorTarget : TargetRules
{
	public Project54EditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V5;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_4;
		CppStandard = CppStandardVersion.Cpp20;

		ExtraModuleNames.AddRange(new string[] { "Project54" });
	}
}
