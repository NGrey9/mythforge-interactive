// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Physics/P54DestructionAndVFXManager.h"

#include "AI/P54SquadCoordinatorSubsystem.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/DecalComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Project54.h"

bool UP54DestructionAndVFXManager::ShouldCreateSubsystem(UObject* Outer) const
{
	if (!Super::ShouldCreateSubsystem(Outer))
	{
		return false;
	}
	const UWorld* World = Cast<UWorld>(Outer);
	return World && (World->IsGameWorld() || World->WorldType == EWorldType::PIE);
}

void UP54DestructionAndVFXManager::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	BuildDefaultFractureProfiles();
	DecalRingCursor = 0;
	ActiveDecalCount = 0;
	EstimatedVFXFrameTimeMs = 0.0f;
	PendingDetonationStages.Reset();

	EnsurePoolAnchorActor();
	InitializeDecalRingPool();

	// Pre-allocate ring-buffered Niagara pools matching art-pipeline/vfx/niagara-chaos-specs.json
	InitializeNiagaraPool(EP54NiagaraEffectType::MuzzleCordite, 12, 0.045f);
	InitializeNiagaraPool(EP54NiagaraEffectType::BrassCasing, 16, 0.015f);
	InitializeNiagaraPool(EP54NiagaraEffectType::MudSplash, 16, 0.032f);
	InitializeNiagaraPool(EP54NiagaraEffectType::BrickSpall, 20, 0.036f);
	InitializeNiagaraPool(EP54NiagaraEffectType::TNT960Detonation, 2, 0.420f);

	bInitialized = true;
}

void UP54DestructionAndVFXManager::Deinitialize()
{
	bInitialized = false;
	PendingDetonationStages.Reset();
	DecalRingPool.Reset();
	NiagaraPools.Reset();
	MonsoonRainComponent = nullptr;

	if (PoolAnchorActor && IsValid(PoolAnchorActor))
	{
		PoolAnchorActor->Destroy();
	}
	PoolAnchorActor = nullptr;

	Super::Deinitialize();
}

TStatId UP54DestructionAndVFXManager::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UP54DestructionAndVFXManager, STATGROUP_Tickables);
}

void UP54DestructionAndVFXManager::BuildDefaultFractureProfiles()
{
	FractureProfiles.Reset();

	{
		FP54ChaosFractureProfile Wood;
		Wood.MaterialProfile = EP54DestructibleMaterialProfile::Wood_Timber;
		Wood.ChaosDestructionTag = FName(TEXT("Chaos.Surface.Wood.DirectionalSplinter"));
		Wood.NominalThicknessCm = 15.0f;
		Wood.ExternalStrainThreshold = 32000.0f;
		Wood.BallisticStrainRadiusCm = 22.0f;
		Wood.PropagationDepth = 1;
		Wood.PropagationFactor = 0.70f;
		Wood.ChunkLinearVelocityCmPerSec = 380.0f;
		Wood.WallBreachYieldKgTNT = 1.5f;
		Wood.bSupportsFullWallBreach = true;
		Wood.bTriggersLensMudSplashWithin450Cm = false;
		Wood.ImpactDecalHalfExtentCm = FVector(5.0, 8.0, 8.0);
		Wood.PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
		FractureProfiles.Add(Wood.MaterialProfile, Wood);
	}

	{
		FP54ChaosFractureProfile Sandbag;
		Sandbag.MaterialProfile = EP54DestructibleMaterialProfile::Sandbag_Wet;
		Sandbag.ChaosDestructionTag = FName(TEXT("Chaos.Surface.WetMudSandbag.BurlapTear_ClaySlump"));
		Sandbag.NominalThicknessCm = 38.0f;
		Sandbag.ExternalStrainThreshold = 48000.0f;
		Sandbag.BallisticStrainRadiusCm = 26.0f;
		Sandbag.PropagationDepth = 1;
		Sandbag.PropagationFactor = 0.55f;
		Sandbag.ChunkLinearVelocityCmPerSec = 240.0f;
		Sandbag.WallBreachYieldKgTNT = 3.0f;
		Sandbag.bSupportsFullWallBreach = false;
		Sandbag.bTriggersLensMudSplashWithin450Cm = true;
		Sandbag.ImpactDecalHalfExtentCm = FVector(6.0, 10.0, 10.0);
		Sandbag.PrimaryNiagaraEffect = EP54NiagaraEffectType::MudSplash;
		FractureProfiles.Add(Sandbag.MaterialProfile, Sandbag);
	}

	{
		// 1946 Hanoi Old Quarter 14 cm interior lime-mortar colonial brick wall-breach profile
		FP54ChaosFractureProfile HanoiBrick;
		HanoiBrick.MaterialProfile = EP54DestructibleMaterialProfile::Colonial_Plaster_Brick_1946;
		HanoiBrick.ChaosDestructionTag = FName(TEXT("Chaos.Surface.ColonialPlasterBrick1946.ChunkSpall_WallBreach"));
		HanoiBrick.NominalThicknessCm = 14.0f;
		HanoiBrick.ExternalStrainThreshold = 42000.0f;
		HanoiBrick.BallisticStrainRadiusCm = 28.0f;
		HanoiBrick.PropagationDepth = 2;
		HanoiBrick.PropagationFactor = 0.72f;
		HanoiBrick.ChunkLinearVelocityCmPerSec = 350.0f;
		HanoiBrick.WallBreachYieldKgTNT = 3.0f;  // Breaches cleanly to 125x240 cm standing passage
		HanoiBrick.bSupportsFullWallBreach = true;
		HanoiBrick.bTriggersLensMudSplashWithin450Cm = false;
		HanoiBrick.ImpactDecalHalfExtentCm = FVector(6.0, 11.0, 11.0);
		HanoiBrick.PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
		FractureProfiles.Add(HanoiBrick.MaterialProfile, HanoiBrick);
	}

	{
		FP54ChaosFractureProfile Masonry;
		Masonry.MaterialProfile = EP54DestructibleMaterialProfile::Brick_Masonry;
		Masonry.ChaosDestructionTag = FName(TEXT("Chaos.Surface.ColonialBrick.ChunkSpall"));
		Masonry.NominalThicknessCm = 28.0f;
		Masonry.ExternalStrainThreshold = 68000.0f;
		Masonry.BallisticStrainRadiusCm = 24.0f;
		Masonry.PropagationDepth = 1;
		Masonry.PropagationFactor = 0.55f;
		Masonry.ChunkLinearVelocityCmPerSec = 290.0f;
		Masonry.WallBreachYieldKgTNT = 4.8f;
		Masonry.bSupportsFullWallBreach = true;
		Masonry.bTriggersLensMudSplashWithin450Cm = false;
		Masonry.ImpactDecalHalfExtentCm = FVector(6.0, 10.0, 10.0);
		Masonry.PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
		FractureProfiles.Add(Masonry.MaterialProfile, Masonry);
	}

	{
		FP54ChaosFractureProfile ClayMud;
		ClayMud.MaterialProfile = EP54DestructibleMaterialProfile::Clay_Mud;
		ClayMud.ChaosDestructionTag = FName(TEXT("Chaos.Surface.WetMudSandbag.BurlapTear_ClaySlump"));
		ClayMud.NominalThicknessCm = 60.0f;
		ClayMud.ExternalStrainThreshold = 35000.0f;
		ClayMud.BallisticStrainRadiusCm = 28.0f;
		ClayMud.PropagationDepth = 1;
		ClayMud.PropagationFactor = 0.45f;
		ClayMud.ChunkLinearVelocityCmPerSec = 410.0f;
		ClayMud.WallBreachYieldKgTNT = 10.0f;
		ClayMud.bSupportsFullWallBreach = false;
		ClayMud.bTriggersLensMudSplashWithin450Cm = true;
		ClayMud.ImpactDecalHalfExtentCm = FVector(7.0, 12.0, 12.0);
		ClayMud.PrimaryNiagaraEffect = EP54NiagaraEffectType::MudSplash;
		FractureProfiles.Add(ClayMud.MaterialProfile, ClayMud);
	}

	{
		FP54ChaosFractureProfile Concrete;
		Concrete.MaterialProfile = EP54DestructibleMaterialProfile::Bunker_Concrete;
		Concrete.ChaosDestructionTag = FName(TEXT("Chaos.Surface.BunkerConcrete.HeavySpall"));
		Concrete.NominalThicknessCm = 35.0f;
		Concrete.ExternalStrainThreshold = 145000.0f;
		Concrete.BallisticStrainRadiusCm = 18.0f;
		Concrete.PropagationDepth = 0;
		Concrete.PropagationFactor = 0.35f;
		Concrete.ChunkLinearVelocityCmPerSec = 260.0f;
		Concrete.WallBreachYieldKgTNT = 25.0f;
		Concrete.bSupportsFullWallBreach = false;
		Concrete.bTriggersLensMudSplashWithin450Cm = false;
		Concrete.ImpactDecalHalfExtentCm = FVector(5.0, 8.0, 8.0);
		Concrete.PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
		FractureProfiles.Add(Concrete.MaterialProfile, Concrete);
	}

	{
		FP54ChaosFractureProfile Iron;
		Iron.MaterialProfile = EP54DestructibleMaterialProfile::Corrugated_Iron;
		Iron.ChaosDestructionTag = FName(TEXT("Chaos.Surface.CorrugatedIron.SheetBuckle_Punch"));
		Iron.NominalThicknessCm = 0.15f;
		Iron.ExternalStrainThreshold = 28000.0f;
		Iron.BallisticStrainRadiusCm = 18.0f;
		Iron.PropagationDepth = 1;
		Iron.PropagationFactor = 0.50f;
		Iron.ChunkLinearVelocityCmPerSec = 310.0f;
		Iron.WallBreachYieldKgTNT = 0.5f;
		Iron.bSupportsFullWallBreach = true;
		Iron.bTriggersLensMudSplashWithin450Cm = false;
		Iron.ImpactDecalHalfExtentCm = FVector(4.0, 6.0, 6.0);
		Iron.PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
		FractureProfiles.Add(Iron.MaterialProfile, Iron);
	}
}

void UP54DestructionAndVFXManager::EnsurePoolAnchorActor()
{
	UWorld* World = GetWorld();
	if (!World || (PoolAnchorActor && IsValid(PoolAnchorActor)))
	{
		return;
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.ObjectFlags |= RF_Transient;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.Name = MakeUniqueObjectName(World, AActor::StaticClass(), TEXT("P54_DestructionVFXPoolAnchor"));

	PoolAnchorActor = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, SpawnParams);
	if (PoolAnchorActor)
	{
		USceneComponent* Root = NewObject<USceneComponent>(PoolAnchorActor, TEXT("PoolRoot"));
		if (Root)
		{
			PoolAnchorActor->SetRootComponent(Root);
			Root->RegisterComponent();
		}
		PoolAnchorActor->SetActorHiddenInGame(false);
		PoolAnchorActor->SetActorEnableCollision(false);
	}
}

void UP54DestructionAndVFXManager::InitializeDecalRingPool()
{
	EnsurePoolAnchorActor();
	if (!PoolAnchorActor || !PoolAnchorActor->GetRootComponent())
	{
		return;
	}

	DecalRingPool.Reset(kMaxActiveDecals);
	for (int32 i = 0; i < kMaxActiveDecals; ++i)
	{
		const FName CompName(*FString::Printf(TEXT("P54_ImpactDecal_%02d"), i));
		UDecalComponent* Decal = NewObject<UDecalComponent>(PoolAnchorActor, CompName);
		if (Decal)
		{
			Decal->SetupAttachment(PoolAnchorActor->GetRootComponent());
			Decal->SetVisibility(false);
			Decal->SetFadeScreenSize(0.008f);
			Decal->SortOrder = i;
			Decal->RegisterComponent();
			DecalRingPool.Add(Decal);
		}
	}
}

void UP54DestructionAndVFXManager::InitializeNiagaraPool(
	EP54NiagaraEffectType EffectType,
	int32 PoolCapacity,
	float CostMsPerEmitter)
{
	EnsurePoolAnchorActor();
	if (!PoolAnchorActor || !PoolAnchorActor->GetRootComponent())
	{
		return;
	}

	FNiagaraRingPool& Pool = NiagaraPools.FindOrAdd(EffectType);
	Pool.Components.Reset(PoolCapacity);
	Pool.Cursor = 0;
	Pool.Capacity = PoolCapacity;
	Pool.EstimatedMsPerActiveEmitter = CostMsPerEmitter;

	UNiagaraSystem* Asset = ResolveNiagaraAsset(EffectType);

	for (int32 i = 0; i < PoolCapacity; ++i)
	{
		const FName CompName(*FString::Printf(TEXT("P54_Niagara_%d_%02d"), static_cast<int32>(EffectType), i));
		UNiagaraComponent* Comp = NewObject<UNiagaraComponent>(PoolAnchorActor, CompName);
		if (Comp)
		{
			Comp->SetupAttachment(PoolAnchorActor->GetRootComponent());
			Comp->SetAutoActivate(false);
			Comp->SetAutoDestroy(false);
			if (Asset)
			{
				Comp->SetAsset(Asset);
			}
			Comp->RegisterComponent();
			Comp->DeactivateImmediate();
			Pool.Components.Add(Comp);
		}
	}
}

void UP54DestructionAndVFXManager::ConfigureVFXAssets(const FP54VFXAssetRegistry& InAssets)
{
	AssetRegistry = InAssets;

	// Bind configured Niagara assets into all pre-allocated pool components
	for (TPair<EP54NiagaraEffectType, FNiagaraRingPool>& Pair : NiagaraPools)
	{
		UNiagaraSystem* Asset = ResolveNiagaraAsset(Pair.Key);
		if (!Asset)
		{
			continue;
		}
		for (UNiagaraComponent* Comp : Pair.Value.Components)
		{
			if (Comp && IsValid(Comp))
			{
				Comp->SetAsset(Asset);
			}
		}
	}

	if (MonsoonRainComponent && IsValid(MonsoonRainComponent) && AssetRegistry.NS_P54_MonsoonRain)
	{
		MonsoonRainComponent->SetAsset(AssetRegistry.NS_P54_MonsoonRain);
	}
}

UNiagaraSystem* UP54DestructionAndVFXManager::ResolveNiagaraAsset(EP54NiagaraEffectType EffectType) const
{
	switch (EffectType)
	{
	case EP54NiagaraEffectType::MuzzleCordite:
		return AssetRegistry.NS_P54_MuzzleCordite;
	case EP54NiagaraEffectType::BrassCasing:
		return AssetRegistry.NS_P54_BrassCasing;
	case EP54NiagaraEffectType::MonsoonRain:
		return AssetRegistry.NS_P54_MonsoonRain;
	case EP54NiagaraEffectType::MudSplash:
		return AssetRegistry.NS_P54_MudSplash;
	case EP54NiagaraEffectType::BrickSpall:
		return AssetRegistry.NS_P54_BrickSpall;
	case EP54NiagaraEffectType::TNT960Detonation:
		return AssetRegistry.NS_P54_960kgDetonation;
	default:
		return nullptr;
	}
}

EP54DestructibleMaterialProfile UP54DestructionAndVFXManager::ResolveMaterialProfileFromTag(FName MaterialTag)
{
	const FString TagStr = MaterialTag.ToString();
	if (TagStr.Equals(TEXT("Colonial_Plaster_Brick_1946"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("ColonialPlasterBrick_1946"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Colonial_Plaster_Brick_1946;
	}
	if (TagStr.Equals(TEXT("Wood_Timber"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Wood_Medium"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Wood_Thin"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Barricade_Timber_Furniture"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Wood"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Wood_Timber;
	}
	if (TagStr.Equals(TEXT("Sandbag_Wet"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("WetMudSandbag"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Sandbag_Wet;
	}
	if (TagStr.Equals(TEXT("Clay_Mud"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Clay_Mud;
	}
	if (TagStr.Equals(TEXT("Brick_Masonry"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("ColonialBrick"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Colonial_Tile"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Brick_Masonry;
	}
	if (TagStr.Equals(TEXT("Corrugated_Steel"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("CorrugatedIron"), ESearchCase::IgnoreCase) ||
		TagStr.Equals(TEXT("Metal_Thin"), ESearchCase::IgnoreCase))
	{
		return EP54DestructibleMaterialProfile::Corrugated_Iron;
	}
	return EP54DestructibleMaterialProfile::Bunker_Concrete;
}

FP54ChaosFractureProfile UP54DestructionAndVFXManager::GetFractureProfile(
	EP54DestructibleMaterialProfile MaterialProfile) const
{
	if (const FP54ChaosFractureProfile* Found = FractureProfiles.Find(MaterialProfile))
	{
		return *Found;
	}
	return FP54ChaosFractureProfile{};
}

UNiagaraComponent* UP54DestructionAndVFXManager::AcquirePooledNiagaraComponent(
	EP54NiagaraEffectType EffectType,
	const FVector& WorldLocation,
	const FRotator& WorldRotation)
{
	FNiagaraRingPool* Pool = NiagaraPools.Find(EffectType);
	if (!Pool || Pool->Components.IsEmpty())
	{
		return nullptr;
	}

	// Enforce 1.1 ms VFX GPU ceiling: shed non-critical spall/casing bursts if budget is saturated
	const bool bIsCriticalEffect =
		EffectType == EP54NiagaraEffectType::MuzzleCordite ||
		EffectType == EP54NiagaraEffectType::TNT960Detonation;
	if (!bIsCriticalEffect && (EstimatedVFXFrameTimeMs + Pool->EstimatedMsPerActiveEmitter) > kVFXFrameBudgetCeilingMs)
	{
		return nullptr;
	}

	UNiagaraComponent* Comp = Pool->Components[Pool->Cursor];
	Pool->Cursor = (Pool->Cursor + 1) % Pool->Components.Num();

	if (!Comp || !IsValid(Comp))
	{
		return nullptr;
	}

	if (UNiagaraSystem* Asset = ResolveNiagaraAsset(EffectType))
	{
		if (Comp->GetAsset() != Asset)
		{
			Comp->SetAsset(Asset);
		}
	}

	Comp->SetWorldLocationAndRotation(WorldLocation, WorldRotation);
	if (Comp->GetAsset() != nullptr)
	{
		Comp->ReinitializeSystem();
		Comp->Activate(true);
	}

	return Comp;
}

UDecalComponent* UP54DestructionAndVFXManager::SpawnPooledImpactDecal(
	const FVector& WorldLocation,
	const FVector& SurfaceNormal,
	EP54DestructibleMaterialProfile MaterialProfile,
	float ScaleMultiplier)
{
	if (DecalRingPool.IsEmpty())
	{
		InitializeDecalRingPool();
	}
	if (DecalRingPool.IsEmpty())
	{
		return nullptr;
	}

	UDecalComponent* Slot = DecalRingPool[DecalRingCursor];
	DecalRingCursor = (DecalRingCursor + 1) % DecalRingPool.Num();
	ActiveDecalCount = FMath::Min(ActiveDecalCount + 1, kMaxActiveDecals);

	if (!Slot || !IsValid(Slot))
	{
		return nullptr;
	}

	const FP54ChaosFractureProfile Profile = GetFractureProfile(MaterialProfile);
	const FVector SafeNormal = SurfaceNormal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	FRotator DecalRot = (-SafeNormal).Rotation();
	DecalRot.Roll = FMath::FRandRange(-180.0f, 180.0f);

	const float ClampedScale = FMath::Clamp(ScaleMultiplier, 0.35f, 3.0f);
	Slot->DecalSize = Profile.ImpactDecalHalfExtentCm * static_cast<double>(ClampedScale);
	Slot->SetWorldLocationAndRotation(WorldLocation + SafeNormal * 0.5, DecalRot);

	if (const TObjectPtr<UMaterialInterface>* MatPtr = AssetRegistry.ImpactDecalMaterials.Find(MaterialProfile))
	{
		if (MatPtr->Get() != nullptr)
		{
			Slot->SetDecalMaterial(MatPtr->Get());
		}
	}

	Slot->SetVisibility(true);
	return Slot;
}

void UP54DestructionAndVFXManager::TriggerBallisticSurfaceImpact(const FP54SurfaceImpactRequest& Request)
{
	const FP54ChaosFractureProfile Profile = GetFractureProfile(Request.MaterialProfile);
	const FVector SafeNormal = Request.ImpactNormal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector SafeShotDir = Request.ShotDirection.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const float EnergyScale = FMath::Clamp(Request.CaliberEnergyScale, 0.25f, 4.0f);

	// 1. Localized Chaos Geometry Collection fracture (strain + directional chunk velocity)
	if (UGeometryCollectionComponent* GeoComp = Request.HitGeometryCollection)
	{
		if (IsValid(GeoComp))
		{
			const float AppliedStrain = Profile.ExternalStrainThreshold * EnergyScale;
			const float AppliedRadius = Profile.BallisticStrainRadiusCm * FMath::Sqrt(EnergyScale);

			GeoComp->ApplyExternalStrain(
				Request.HitItemIndex,
				Request.ImpactWorldLocation,
				AppliedRadius,
				Profile.PropagationDepth,
				Profile.PropagationFactor,
				AppliedStrain);

			const FVector PushDir = Request.bIsExitPenetration ? SafeShotDir : (SafeNormal * 0.65 + SafeShotDir * 0.35).GetSafeNormal();
			GeoComp->ApplyLinearVelocity(
				Request.HitItemIndex,
				PushDir * static_cast<double>(Profile.ChunkLinearVelocityCmPerSec * EnergyScale));
		}
	}

	// 2. Ring-buffered impact decal (strictly capped at MaxActiveDecals = 96)
	const float DecalScale = Request.bIsExitPenetration ? (1.25f * EnergyScale) : EnergyScale;
	SpawnPooledImpactDecal(Request.ImpactWorldLocation, SafeNormal, Request.MaterialProfile, DecalScale);

	// 3. Pooled surface impact Niagara burst (NS_P54_MudSplash or NS_P54_BrickSpall)
	const FRotator BurstRot = SafeNormal.Rotation();
	if (UNiagaraComponent* Burst = AcquirePooledNiagaraComponent(
		Profile.PrimaryNiagaraEffect,
		Request.ImpactWorldLocation,
		BurstRot))
	{
		Burst->SetVariableFloat(FName(TEXT("User.EnergyScale")), EnergyScale);
		Burst->SetVariableInt(FName(TEXT("User.MaterialProfileIndex")), static_cast<int32>(Request.MaterialProfile));
		Burst->SetVariableBool(FName(TEXT("User.IsExitSpall")), Request.bIsExitPenetration);
	}

	// 4. Clay_Mud / Sandbag_Wet impacts within 4.5 m trigger bodycam lens mud droplets
	if (Profile.bTriggersLensMudSplashWithin450Cm)
	{
		EvaluateLensMudSplashProximity(Request.ImpactWorldLocation, FMath::Clamp(0.45f * EnergyScale, 0.20f, 0.85f));
	}

	UpdateEstimatedVFXFrameBudget();
}

int32 UP54DestructionAndVFXManager::TriggerExplosiveDestruction(const FP54ExplosiveDestructionRequest& Request)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return 0;
	}

	const float YieldKg = FMath::Max(0.05f, Request.YieldKgTNT);
	const float RadiusCm = FMath::Max(100.0f, Request.FractureRadiusCm);

	TArray<FOverlapResult> Overlaps;
	FCollisionObjectQueryParams ObjectQueryParams;
	ObjectQueryParams.AddObjectTypesToQuery(ECC_Destructible);
	ObjectQueryParams.AddObjectTypesToQuery(ECC_WorldDynamic);
	ObjectQueryParams.AddObjectTypesToQuery(ECC_PhysicsBody);

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(P54ExplosiveChaosOverlap), false);
	const bool bHasOverlaps = World->OverlapMultiByObjectType(
		Overlaps,
		Request.EpicenterWorld,
		FQuat::Identity,
		ObjectQueryParams,
		FCollisionShape::MakeSphere(RadiusCm),
		QueryParams);

	int32 FracturedCollections = 0;
	TSet<UGeometryCollectionComponent*> ProcessedComponents;
	UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>();

	if (bHasOverlaps)
	{
		for (const FOverlapResult& Hit : Overlaps)
		{
			UGeometryCollectionComponent* GeoComp = Cast<UGeometryCollectionComponent>(Hit.GetComponent());
			if (!GeoComp && Hit.GetActor())
			{
				GeoComp = Hit.GetActor()->FindComponentByClass<UGeometryCollectionComponent>();
			}
			if (!GeoComp || !IsValid(GeoComp) || ProcessedComponents.Contains(GeoComp))
			{
				continue;
			}
			ProcessedComponents.Add(GeoComp);

			// Identify material profile & canonical wall-breach ID from component/actor tags
			EP54DestructibleMaterialProfile ProfileType = EP54DestructibleMaterialProfile::Brick_Masonry;
			bool bFoundExplicitMaterialTag = false;
			bool bHasBreachTag = false;
			FName BreachWallId = NAME_None;

			auto InspectTag = [&](const FName& Tag)
			{
				const FString TagStr = Tag.ToString();
				if (TagStr.StartsWith(TEXT("NH_Breach_"), ESearchCase::IgnoreCase) ||
					TagStr.StartsWith(TEXT("SH_Breach_"), ESearchCase::IgnoreCase) ||
					TagStr.StartsWith(TEXT("SH2_Breach_"), ESearchCase::IgnoreCase))
				{
					bHasBreachTag = true;
					if (BreachWallId.IsNone())
					{
						BreachWallId = Tag;
					}
					return;
				}
				if (TagStr.Equals(TEXT("ChaosBreachable"), ESearchCase::IgnoreCase))
				{
					bHasBreachTag = true;
					return;
				}
				if (!bFoundExplicitMaterialTag)
				{
					if (TagStr.Equals(TEXT("Bunker_Concrete"), ESearchCase::IgnoreCase) ||
						TagStr.Equals(TEXT("BunkerConcrete"), ESearchCase::IgnoreCase))
					{
						ProfileType = EP54DestructibleMaterialProfile::Bunker_Concrete;
						bFoundExplicitMaterialTag = true;
					}
					else
					{
						const EP54DestructibleMaterialProfile Candidate = ResolveMaterialProfileFromTag(Tag);
						if (Candidate != EP54DestructibleMaterialProfile::Bunker_Concrete)
						{
							ProfileType = Candidate;
							bFoundExplicitMaterialTag = true;
						}
					}
				}
			};

			for (const FName& Tag : GeoComp->ComponentTags)
			{
				InspectTag(Tag);
			}
			if (const AActor* OwnerActor = GeoComp->GetOwner())
			{
				for (const FName& ActorTag : OwnerActor->Tags)
				{
					InspectTag(ActorTag);
				}
				if (BreachWallId.IsNone())
				{
					BreachWallId = OwnerActor->GetFName();
				}
			}
			if (BreachWallId.IsNone())
			{
				BreachWallId = GeoComp->GetFName();
			}
			if (!bFoundExplicitMaterialTag && bHasBreachTag)
			{
				ProfileType = EP54DestructibleMaterialProfile::Colonial_Plaster_Brick_1946;
			}

			const FP54ChaosFractureProfile Profile = GetFractureProfile(ProfileType);
			const float BlastStrain = Profile.ExternalStrainThreshold * (1.8f + YieldKg * 1.4f);

			GeoComp->ApplyExternalStrain(
				INDEX_NONE,
				Request.EpicenterWorld,
				RadiusCm,
				FMath::Max(2, Profile.PropagationDepth),
				0.85f,
				BlastStrain);

			const float RadialPush = FMath::Clamp(650.0f + YieldKg * 420.0f, 650.0f, 4200.0f);
			GeoComp->AddRadialImpulse(Request.EpicenterWorld, RadiusCm, RadialPush, RIF_Linear, false);

			// Full standing wall-breach crumble for 14 cm Hanoi colonial walls or timber barricades
			if (Profile.bSupportsFullWallBreach && YieldKg >= Profile.WallBreachYieldKgTNT)
			{
				GeoComp->CrumbleCluster(INDEX_NONE);

				// Clear Steam Audio AcousticOcclusion channel (ECC_GameTraceChannel3) per metasounds-chestmic-spec.md Sec 4.3
				GeoComp->SetCollisionResponseToChannel(ECC_GameTraceChannel3, ECR_Ignore);

				const FVector BreachLocation = GeoComp->GetComponentLocation();
				if (SquadCoord && !BreachWallId.IsNone() && !SquadCoord->IsWallBreached(BreachWallId))
				{
					SquadCoord->NotifyWallBreached(BreachWallId, BreachLocation, 125.0f);
				}

				OnWallBreachCompleted.Broadcast(BreachLocation, ProfileType, YieldKg);
			}

			++FracturedCollections;
		}
	}

	// Trigger appropriate Niagara detonation or debris plume
	if (Request.bIsSubterranean960kgMine || YieldKg >= 100.0f)
	{
		Trigger960kgDetonationSequence(Request.EpicenterWorld);
	}
	else
	{
		if (UNiagaraComponent* MudBurst = AcquirePooledNiagaraComponent(
			EP54NiagaraEffectType::MudSplash,
			Request.EpicenterWorld,
			FRotator::ZeroRotator))
		{
			MudBurst->SetVariableFloat(FName(TEXT("User.BlastYieldKg")), YieldKg);
		}
		if (UNiagaraComponent* SpallBurst = AcquirePooledNiagaraComponent(
			EP54NiagaraEffectType::BrickSpall,
			Request.EpicenterWorld,
			FRotator::ZeroRotator))
		{
			SpallBurst->SetVariableFloat(FName(TEXT("User.BlastYieldKg")), YieldKg);
		}
		EvaluateLensMudSplashProximity(Request.EpicenterWorld, FMath::Clamp(0.65f + YieldKg * 0.08f, 0.55f, 1.0f));
	}

	UpdateEstimatedVFXFrameBudget();
	return FracturedCollections;
}

void UP54DestructionAndVFXManager::TriggerMuzzleCorditeVFX(
	const FVector& MuzzleWorldPos,
	const FRotator& MuzzleWorldRot,
	float MuzzleFlashIntensity,
	float CorditeSmokeDensity)
{
	if (UNiagaraComponent* Comp = AcquirePooledNiagaraComponent(
		EP54NiagaraEffectType::MuzzleCordite,
		MuzzleWorldPos,
		MuzzleWorldRot))
	{
		Comp->SetVariableFloat(FName(TEXT("User.FlashIntensity")), FMath::Clamp(MuzzleFlashIntensity, 0.1f, 2.0f));
		Comp->SetVariableFloat(FName(TEXT("User.CorditeSmokeDensity")), FMath::Clamp(CorditeSmokeDensity, 0.02f, 1.0f));
	}
	UpdateEstimatedVFXFrameBudget();
}

void UP54DestructionAndVFXManager::TriggerBrassCasingVFX(
	const FVector& EjectionPortWorldPos,
	const FRotator& EjectionPortWorldRot,
	EP54CasingEjectionProfile EjectionProfile)
{
	if (UNiagaraComponent* Comp = AcquirePooledNiagaraComponent(
		EP54NiagaraEffectType::BrassCasing,
		EjectionPortWorldPos,
		EjectionPortWorldRot))
	{
		FVector LocalEjectVel(0.0, 145.0, 85.0);
		float CasingScale = 1.0f;
		switch (EjectionProfile)
		{
		case EP54CasingEjectionProfile::BoltCycle_MosinM44:
			LocalEjectVel = FVector(-45.0, 125.0, 110.0);
			CasingScale = 1.15f;
			break;
		case EP54CasingEjectionProfile::SideEject_MAT49:
			LocalEjectVel = FVector(15.0, 185.0, 65.0);
			CasingScale = 0.78f;
			break;
		case EP54CasingEjectionProfile::TopRight_PPSh41:
			LocalEjectVel = FVector(-20.0, 165.0, 160.0);
			CasingScale = 0.85f;
			break;
		}

		const FVector WorldEjectVel = EjectionPortWorldRot.RotateVector(LocalEjectVel);
		Comp->SetVariableVec3(FName(TEXT("User.EjectVelocityCmPerSec")), WorldEjectVel);
		Comp->SetVariableFloat(FName(TEXT("User.CasingScale")), CasingScale);
	}
	UpdateEstimatedVFXFrameBudget();
}

void UP54DestructionAndVFXManager::SetMonsoonRainEnabled(bool bEnabled, float RainIntensity01)
{
	bMonsoonRainActive = bEnabled;
	MonsoonRainIntensity01 = FMath::Clamp(RainIntensity01, 0.0f, 1.0f);

	EnsurePoolAnchorActor();
	if (!MonsoonRainComponent && PoolAnchorActor && PoolAnchorActor->GetRootComponent())
	{
		MonsoonRainComponent = NewObject<UNiagaraComponent>(PoolAnchorActor, TEXT("P54_Niagara_MonsoonRain"));
		if (MonsoonRainComponent)
		{
			MonsoonRainComponent->SetupAttachment(PoolAnchorActor->GetRootComponent());
			MonsoonRainComponent->SetAutoActivate(false);
			MonsoonRainComponent->SetAutoDestroy(false);
			if (AssetRegistry.NS_P54_MonsoonRain)
			{
				MonsoonRainComponent->SetAsset(AssetRegistry.NS_P54_MonsoonRain);
			}
			MonsoonRainComponent->RegisterComponent();
		}
	}

	if (MonsoonRainComponent && IsValid(MonsoonRainComponent))
	{
		if (bMonsoonRainActive && MonsoonRainComponent->GetAsset() != nullptr)
		{
			MonsoonRainComponent->SetVariableFloat(FName(TEXT("User.RainIntensity01")), MonsoonRainIntensity01);
			if (!MonsoonRainComponent->IsActive())
			{
				MonsoonRainComponent->Activate(true);
			}
		}
		else
		{
			MonsoonRainComponent->Deactivate();
		}
	}

	UpdateEstimatedVFXFrameBudget();
}

void UP54DestructionAndVFXManager::Trigger960kgDetonationSequence(const FVector& EpicenterWorld)
{
	// Stage 1 (0.00s): Subterranean ground heave shockwave
	if (UNiagaraComponent* Stage1Comp = AcquirePooledNiagaraComponent(
		EP54NiagaraEffectType::TNT960Detonation,
		EpicenterWorld,
		FRotator::ZeroRotator))
	{
		Stage1Comp->SetVariableInt(FName(TEXT("User.DetonationStage")), 1);
		Stage1Comp->SetVariableFloat(FName(TEXT("User.DebrisDomeRadiusM")), 45.0f);
	}
	OnDetonationStageTriggered.Broadcast(1, EpicenterWorld);
	OnLensMudSplashTriggered.Broadcast(1.0f, EpicenterWorld);

	// Stage 2 (0.18s): 45 m red-clay & timber debris dome eruption
	FPendingDetonationStage Stage2;
	Stage2.EpicenterWorld = EpicenterWorld;
	Stage2.StageIndex = 2;
	Stage2.TimeRemainingSec = 0.18f;
	PendingDetonationStages.Add(Stage2);

	// Stage 3 (0.85s): Lingering hanging ash/ember haze across Hill A1 crater
	FPendingDetonationStage Stage3;
	Stage3.EpicenterWorld = EpicenterWorld;
	Stage3.StageIndex = 3;
	Stage3.TimeRemainingSec = 0.85f;
	PendingDetonationStages.Add(Stage3);

	// Temporarily throttle ambient rain spawn rate so 960 kg peak stays <= 1.1 ms VFX budget
	if (MonsoonRainComponent && IsValid(MonsoonRainComponent) && bMonsoonRainActive)
	{
		MonsoonRainComponent->SetVariableFloat(FName(TEXT("User.RainIntensity01")), MonsoonRainIntensity01 * 0.45f);
	}

	UpdateEstimatedVFXFrameBudget();
}

void UP54DestructionAndVFXManager::EvaluateLensMudSplashProximity(
	const FVector& ImpactLocation,
	float BaseIntensity01) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	if (const APlayerController* PC = World->GetFirstPlayerController())
	{
		FVector CamLoc = FVector::ZeroVector;
		FRotator CamRot = FRotator::ZeroRotator;
		PC->GetPlayerViewPoint(CamLoc, CamRot);

		const float DistCm = static_cast<float>(FVector::Dist(CamLoc, ImpactLocation));
		if (DistCm <= kLensMudTriggerRadiusCm)
		{
			const float Falloff = 1.0f - FMath::Clamp(DistCm / kLensMudTriggerRadiusCm, 0.0f, 1.0f);
			const float Intensity = FMath::Clamp(BaseIntensity01 * (0.35f + 0.65f * Falloff), 0.10f, 1.0f);
			OnLensMudSplashTriggered.Broadcast(Intensity, ImpactLocation);
		}
	}
}

void UP54DestructionAndVFXManager::UpdateEstimatedVFXFrameBudget()
{
	float TotalMs = 0.0f;

	if (bMonsoonRainActive && MonsoonRainComponent && IsValid(MonsoonRainComponent) && MonsoonRainComponent->IsActive())
	{
		TotalMs += 0.24f * FMath::Lerp(0.45f, 1.0f, MonsoonRainIntensity01);
	}

	// DBuffer impact decal pass cost scales gently with active ring-buffered decals (max 96 -> ~0.11 ms)
	TotalMs += 0.11f * (static_cast<float>(ActiveDecalCount) / static_cast<float>(kMaxActiveDecals));

	for (const TPair<EP54NiagaraEffectType, FNiagaraRingPool>& Pair : NiagaraPools)
	{
		int32 ActiveInPool = 0;
		for (const UNiagaraComponent* Comp : Pair.Value.Components)
		{
			if (Comp && IsValid(Comp) && Comp->IsActive())
			{
				++ActiveInPool;
			}
		}
		TotalMs += static_cast<float>(ActiveInPool) * Pair.Value.EstimatedMsPerActiveEmitter;
	}

	EstimatedVFXFrameTimeMs = TotalMs;
}

void UP54DestructionAndVFXManager::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const float SafeDt = FMath::Clamp(DeltaTime, 0.0f, 0.1f);

	// 1. Keep NS_P54_MonsoonRain GPU sprite emitter anchored strictly to active camera frustum
	if (bMonsoonRainActive && MonsoonRainComponent && IsValid(MonsoonRainComponent))
	{
		if (const UWorld* World = GetWorld())
		{
			if (const APlayerController* PC = World->GetFirstPlayerController())
			{
				FVector CamLoc = FVector::ZeroVector;
				FRotator CamRot = FRotator::ZeroRotator;
				PC->GetPlayerViewPoint(CamLoc, CamRot);
				const FVector ForwardOffset = CamRot.Vector() * 260.0;
				MonsoonRainComponent->SetWorldLocation(CamLoc + ForwardOffset + FVector(0.0, 0.0, 220.0));
			}
		}
	}

	// 2. Advance 3-stage 960 kg TNT subterranean detonation queue
	for (int32 i = PendingDetonationStages.Num() - 1; i >= 0; --i)
	{
		FPendingDetonationStage& Stage = PendingDetonationStages[i];
		Stage.TimeRemainingSec -= SafeDt;
		if (Stage.TimeRemainingSec <= 0.0f)
		{
			if (UNiagaraComponent* StageComp = AcquirePooledNiagaraComponent(
				EP54NiagaraEffectType::TNT960Detonation,
				Stage.EpicenterWorld,
				FRotator::ZeroRotator))
			{
				StageComp->SetVariableInt(FName(TEXT("User.DetonationStage")), Stage.StageIndex);
				StageComp->SetVariableFloat(FName(TEXT("User.DebrisDomeRadiusM")), 45.0f);
			}
			OnDetonationStageTriggered.Broadcast(Stage.StageIndex, Stage.EpicenterWorld);

			if (Stage.StageIndex == 3 && MonsoonRainComponent && IsValid(MonsoonRainComponent) && bMonsoonRainActive)
			{
				MonsoonRainComponent->SetVariableFloat(FName(TEXT("User.RainIntensity01")), MonsoonRainIntensity01);
			}

			PendingDetonationStages.RemoveAtSwap(i);
		}
	}

	UpdateEstimatedVFXFrameBudget();
}
