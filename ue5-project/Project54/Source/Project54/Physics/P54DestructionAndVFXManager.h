// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"

#include "P54DestructionAndVFXManager.generated.h"

class AActor;
class UDecalComponent;
class UGeometryCollectionComponent;
class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;

UENUM(BlueprintType)
enum class EP54DestructibleMaterialProfile : uint8
{
	Wood_Timber                 = 0 UMETA(DisplayName = "Wood_Timber (Directional Splinter)"),
	Sandbag_Wet                 = 1 UMETA(DisplayName = "Sandbag_Wet (Burlap Tear + Clay Slump)"),
	Colonial_Plaster_Brick_1946 = 2 UMETA(DisplayName = "Colonial_Plaster_Brick_1946 (14cm Wall-Breach)"),
	Brick_Masonry               = 3 UMETA(DisplayName = "Brick_Masonry (Chunk Spall + Lime Dust)"),
	Clay_Mud                    = 4 UMETA(DisplayName = "Clay_Mud (Wet Splash + 4.5m Lens Trigger)"),
	Bunker_Concrete             = 5 UMETA(DisplayName = "Bunker_Concrete (Surface Spall Only)"),
	Corrugated_Iron             = 6 UMETA(DisplayName = "Corrugated_Iron (Sheet Buckle + Sparks)")
};

UENUM(BlueprintType)
enum class EP54NiagaraEffectType : uint8
{
	MuzzleCordite     = 0 UMETA(DisplayName = "NS_P54_MuzzleCordite"),
	BrassCasing       = 1 UMETA(DisplayName = "NS_P54_BrassCasing"),
	MonsoonRain       = 2 UMETA(DisplayName = "NS_P54_MonsoonRain"),
	MudSplash         = 3 UMETA(DisplayName = "NS_P54_MudSplash"),
	BrickSpall        = 4 UMETA(DisplayName = "NS_P54_BrickSpall"),
	TNT960Detonation  = 5 UMETA(DisplayName = "NS_P54_960kgDetonation")
};

UENUM(BlueprintType)
enum class EP54CasingEjectionProfile : uint8
{
	BoltCycle_MosinM44 = 0 UMETA(DisplayName = "Bolt-Cycle Rear-Right (7.62x54mmR / 7.5x54mm)"),
	SideEject_MAT49    = 1 UMETA(DisplayName = "Rapid Side-Eject (9x19mm MAT-49)"),
	TopRight_PPSh41    = 2 UMETA(DisplayName = "High-RPM Top-Right (7.62x25mm PPSh-41)")
};

/** Exact Chaos Geometry Collection fracture & decal profile matching penetration-matrix.json. */
USTRUCT(BlueprintType)
struct PROJECT54_API FP54ChaosFractureProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	EP54DestructibleMaterialProfile MaterialProfile = EP54DestructibleMaterialProfile::Brick_Masonry;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	FName ChaosDestructionTag = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float NominalThicknessCm = 14.0f;

	/** Chaos external cluster strain threshold to fracture chunks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float ExternalStrainThreshold = 50000.0f;

	/** Localized ballistic fracture sphere radius (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float BallisticStrainRadiusCm = 24.0f;

	/** Cluster propagation depth in Chaos hierarchy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	int32 PropagationDepth = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float PropagationFactor = 0.65f;

	/** Chunk ejection velocity pushed along impact direction (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float ChunkLinearVelocityCmPerSec = 320.0f;

	/** Minimum explosive yield (kg TNT) required to crumble a full breach aperture (e.g., 14 cm Hanoi wall). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	float WallBreachYieldKgTNT = 3.0f;

	/** True for 14 cm Hanoi interior colonial partitions breachable to 125x240 cm standing passages. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	bool bSupportsFullWallBreach = false;

	/** True when impacts within 450 cm (4.5 m) trigger camera lens mud-droplet overlay. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Chaos")
	bool bTriggersLensMudSplashWithin450Cm = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Decals")
	FVector ImpactDecalHalfExtentCm = FVector(6.0, 9.0, 9.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|VFX")
	EP54NiagaraEffectType PrimaryNiagaraEffect = EP54NiagaraEffectType::BrickSpall;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54SurfaceImpactRequest
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	FVector ImpactWorldLocation = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	FVector ImpactNormal = FVector::UpVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	FVector ShotDirection = FVector::ForwardVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	EP54DestructibleMaterialProfile MaterialProfile = EP54DestructibleMaterialProfile::Brick_Masonry;

	/** Projectile kinetic energy scalar [0.25..4.0] (e.g., 0.6 for 9mm SMG, 1.4 for 7.62x54mmR, 3.5 for 37mm AA). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	float CaliberEnergyScale = 1.0f;

	/** Optional Geometry Collection component hit directly by the ballistic sweep. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	TObjectPtr<UGeometryCollectionComponent> HitGeometryCollection = nullptr;

	/** Optional fractured bone/cluster index from FHitResult::Item. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	int32 HitItemIndex = INDEX_NONE;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Impact")
	bool bIsExitPenetration = false;
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54ExplosiveDestructionRequest
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Explosive")
	FVector EpicenterWorld = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Explosive")
	float YieldKgTNT = 0.14f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Explosive")
	float FractureRadiusCm = 450.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Explosive")
	bool bIsSubterranean960kgMine = false;
};

/** Optional asset manifest binding UE5 Niagara systems & impact decal materials at runtime. */
USTRUCT(BlueprintType)
struct PROJECT54_API FP54VFXAssetRegistry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_MuzzleCordite = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_BrassCasing = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_MonsoonRain = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_MudSplash = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_BrickSpall = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Niagara")
	TObjectPtr<UNiagaraSystem> NS_P54_960kgDetonation = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Decals")
	TMap<EP54DestructibleMaterialProfile, TObjectPtr<UMaterialInterface>> ImpactDecalMaterials;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
	FOnP54LensMudSplashTriggered,
	float, MudSplashIntensity01,
	FVector, SourceWorldLocation);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FOnP54WallBreachCompleted,
	FVector, BreachCenterWorld,
	EP54DestructibleMaterialProfile, MaterialProfile,
	float, AppliedYieldKgTNT);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
	FOnP54DetonationStageTriggered,
	int32, StageIndex,
	FVector, EpicenterWorld);

/**
 * World Subsystem orchestrating Chaos Geometry Collection localized destruction,
 * MaxActiveDecals=96 ring-buffered impact decal pooling, and pooled Niagara VFX
 * strictly bounded under the 1.1 ms VFX GPU frame budget (within 16.6 ms / 60 FPS).
 */
UCLASS()
class PROJECT54_API UP54DestructionAndVFXManager : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 kMaxActiveDecals = 96;
	static constexpr float kLensMudTriggerRadiusCm = 450.0f;  // 4.5 m
	static constexpr float kVFXFrameBudgetCeilingMs = 1.10f;

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickable() const override { return !IsTemplate() && bInitialized; }

	/** Registers Niagara system assets and decal material instances for runtime pooling. */
	UFUNCTION(BlueprintCallable, Category = "Project54|VFX")
	void ConfigureVFXAssets(const FP54VFXAssetRegistry& InAssets);

	/** Resolves a penetration-matrix.json prop/surface tag into its canonical Chaos profile. */
	UFUNCTION(BlueprintPure, Category = "Project54|Chaos")
	static EP54DestructibleMaterialProfile ResolveMaterialProfileFromTag(FName MaterialTag);

	/** Returns the locked Chaos fracture strain & decal specification for a material profile. */
	UFUNCTION(BlueprintPure, Category = "Project54|Chaos")
	FP54ChaosFractureProfile GetFractureProfile(EP54DestructibleMaterialProfile MaterialProfile) const;

	/** Triggers localized Chaos fracture strain, ring-buffered impact decal, and pooled Niagara burst. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Chaos")
	void TriggerBallisticSurfaceImpact(const FP54SurfaceImpactRequest& Request);

	/** Triggers Chaos explosive breach (14 cm Hanoi brick walls, Hill A1 timbers/sandbags, or 960 kg TNT). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Chaos")
	int32 TriggerExplosiveDestruction(const FP54ExplosiveDestructionRequest& Request);

	/** Spawns/recycles a ring-buffered impact decal (strictly capped at MaxActiveDecals = 96). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Decals")
	UDecalComponent* SpawnPooledImpactDecal(
		const FVector& WorldLocation,
		const FVector& SurfaceNormal,
		EP54DestructibleMaterialProfile MaterialProfile,
		float ScaleMultiplier = 1.0f);

	/** Triggers pooled NS_P54_MuzzleCordite (3-layer gas blast + lingering 1954 cordite smoke). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Niagara")
	void TriggerMuzzleCorditeVFX(
		const FVector& MuzzleWorldPos,
		const FRotator& MuzzleWorldRot,
		float MuzzleFlashIntensity = 1.0f,
		float CorditeSmokeDensity = 0.14f);

	/** Triggers pooled NS_P54_BrassCasing (physically colliding ejected brass shells). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Niagara")
	void TriggerBrassCasingVFX(
		const FVector& EjectionPortWorldPos,
		const FRotator& EjectionPortWorldRot,
		EP54CasingEjectionProfile EjectionProfile);

	/** Anchors & updates GPU sprite NS_P54_MonsoonRain around the active player bodycam frustum. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Niagara")
	void SetMonsoonRainEnabled(bool bEnabled, float RainIntensity01 = 0.85f);

	/** Triggers 3-stage subterranean NS_P54_960kgDetonation sequence (0.0s heave, 0.18s 45m dome, 0.85s ash haze). */
	UFUNCTION(BlueprintCallable, Category = "Project54|Niagara")
	void Trigger960kgDetonationSequence(const FVector& EpicenterWorld);

	UFUNCTION(BlueprintPure, Category = "Project54|Telemetry")
	int32 GetActiveDecalCount() const { return ActiveDecalCount; }

	UFUNCTION(BlueprintPure, Category = "Project54|Telemetry")
	int32 GetMaxActiveDecals() const { return kMaxActiveDecals; }

	UFUNCTION(BlueprintPure, Category = "Project54|Telemetry")
	float GetEstimatedVFXFrameTimeMs() const { return EstimatedVFXFrameTimeMs; }

	UFUNCTION(BlueprintPure, Category = "Project54|Telemetry")
	bool IsWithinVFXFrameBudget() const { return EstimatedVFXFrameTimeMs <= kVFXFrameBudgetCeilingMs; }

	UPROPERTY(BlueprintAssignable, Category = "Project54|VFX")
	FOnP54LensMudSplashTriggered OnLensMudSplashTriggered;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Chaos")
	FOnP54WallBreachCompleted OnWallBreachCompleted;

	UPROPERTY(BlueprintAssignable, Category = "Project54|VFX")
	FOnP54DetonationStageTriggered OnDetonationStageTriggered;

protected:
	struct FNiagaraRingPool
	{
		TArray<TObjectPtr<UNiagaraComponent>> Components;
		int32 Cursor = 0;
		int32 Capacity = 0;
		float EstimatedMsPerActiveEmitter = 0.04f;
	};

	struct FPendingDetonationStage
	{
		FVector EpicenterWorld = FVector::ZeroVector;
		int32 StageIndex = 1;
		float TimeRemainingSec = 0.0f;
	};

	void BuildDefaultFractureProfiles();
	void EnsurePoolAnchorActor();
	void InitializeDecalRingPool();
	void InitializeNiagaraPool(EP54NiagaraEffectType EffectType, int32 PoolCapacity, float CostMsPerEmitter);
	UNiagaraSystem* ResolveNiagaraAsset(EP54NiagaraEffectType EffectType) const;
	UNiagaraComponent* AcquirePooledNiagaraComponent(
		EP54NiagaraEffectType EffectType,
		const FVector& WorldLocation,
		const FRotator& WorldRotation);
	void EvaluateLensMudSplashProximity(const FVector& ImpactLocation, float BaseIntensity01) const;
	void UpdateEstimatedVFXFrameBudget();

	UPROPERTY(Transient)
	TObjectPtr<AActor> PoolAnchorActor = nullptr;

	UPROPERTY(Transient)
	FP54VFXAssetRegistry AssetRegistry;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UDecalComponent>> DecalRingPool;

	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> MonsoonRainComponent = nullptr;

	TMap<EP54DestructibleMaterialProfile, FP54ChaosFractureProfile> FractureProfiles;
	TMap<EP54NiagaraEffectType, FNiagaraRingPool> NiagaraPools;
	TArray<FPendingDetonationStage> PendingDetonationStages;

	int32 DecalRingCursor = 0;
	int32 ActiveDecalCount = 0;
	float MonsoonRainIntensity01 = 0.0f;
	bool bMonsoonRainActive = false;
	float EstimatedVFXFrameTimeMs = 0.0f;
	bool bInitialized = false;
};
