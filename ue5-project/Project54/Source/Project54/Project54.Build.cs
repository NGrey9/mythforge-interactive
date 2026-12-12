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
			"PhysicsCore",
			"Chaos",
			"GeometryCollectionEngine",
			"Niagara",
			"ControlRig",
			"PhysicsControl",
			"AIModule",
			"NavigationSystem",
			"GameplayTasks",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"GameplayTags",
			"AudioMixer",
			"MetasoundEngine",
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

		// Include module root and domain subdirectories (Core hosts synced pure-C++20 simulation kernels)
		PublicIncludePaths.Add(ModuleDirectory);
		string[] SubDirs = new string[]
		{
			"Core",
			"Character",
			"Weapons",
			"Animation",
			"Physics",
			"AI",
			"Audio"
		};
		foreach (string SubDir in SubDirs)
		{
			string FullSubDir = Path.Combine(ModuleDirectory, SubDir);
			if (Directory.Exists(FullSubDir))
			{
				PublicIncludePaths.Add(FullSubDir);
			}
		}
	}
}
