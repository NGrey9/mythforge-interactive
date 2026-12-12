// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

using System.IO;
using UnrealBuildTool;

public class Project54 : ModuleRules
{
	public Project54(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"NavigationSystem",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"GameplayTags",
			"Niagara",
			"PhysicsCore",
			"Json",
			"JsonUtilities"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"Slate",
			"SlateCore",
			"RenderCore",
			"RHI"
		});

		// Include module root
		PublicIncludePaths.Add(ModuleDirectory);

		// Resolve decoupled pure-C++20 simulation kernels (zero UE headers, CI-verified in Codespaces $0)
		// Layout: <RepoRoot>/ue5-project/Project54/Source/Project54 -> 4 levels up to <RepoRoot>
		// Fallback: <RepoRoot>/Project54/Source/Project54 -> 3 levels up (../../../src/...)
		string RepoRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "..", ".."));
		if (!Directory.Exists(Path.Combine(RepoRoot, "src", "gameplay", "core")))
		{
			RepoRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", ".."));
		}

		string GameplayCorePath = Path.Combine(RepoRoot, "src", "gameplay", "core");
		string AICorePath = Path.Combine(RepoRoot, "src", "ai", "core");

		if (Directory.Exists(GameplayCorePath))
		{
			PublicIncludePaths.Add(GameplayCorePath);
		}

		if (Directory.Exists(AICorePath))
		{
			PublicIncludePaths.Add(AICorePath);
		}
	}
}
