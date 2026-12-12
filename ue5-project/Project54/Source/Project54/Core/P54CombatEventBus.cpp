// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Core/P54CombatEventBus.h"

#include "AI/P54SquadCoordinatorSubsystem.h"
#include "Components/DecalComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Perception/AISense_Hearing.h"
#include "Physics/P54DestructionAndVFXManager.h"
#include "Project54.h"

void UP54CombatEventBus::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	PooledDecalRing.SetNum(kMaxActivePooledDecals);
	NextDecalRingSlot = 0;
	CachedSmoothedIsIndoor = 0.0f;
}

void UP54CombatEventBus::Deinitialize()
{
	for (TWeakObjectPtr<UDecalComponent>& DecalPtr : PooledDecalRing)
	{
		if (UDecalComponent* Decal = DecalPtr.Get())
		{
			Decal->DestroyComponent();
		}
	}
	PooledDecalRing.Reset();
	Super::Deinitialize();
}

UP54AudioSubsystem* UP54CombatEventBus::ResolveAudioSubsystem() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}
	if (UGameInstance* GI = World->GetGameInstance())
	{
		return GI->GetSubsystem<UP54AudioSubsystem>();
	}
	return nullptr;
}

void UP54CombatEventBus::BroadcastWeaponFired(
	FName WeaponId,
	const FVector& MuzzleLocationCm,
	const FVector& MuzzleDirection,
	float LoudnessDb,
	float AIHearingRadiusM,
	bool bIsIndoor,
	bool bIsPlayerWeapon,
	AActor* InstigatorActor)
{
	OnWeaponFired.Broadcast(WeaponId, MuzzleLocationCm, MuzzleDirection, LoudnessDb, bIsIndoor);

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Report acoustic stimulus into UE5 AI Perception Hearing sense
	const float MaxHearingRangeCm = FMath::Max(1000.0f, AIHearingRadiusM * 100.0f);
	const float NormalizedLoudness = FMath::Clamp((LoudnessDb - 100.0f) / 80.0f, 0.25f, 2.0f);
	UAISense_Hearing::ReportNoiseEvent(
		World,
		MuzzleLocationCm,
		NormalizedLoudness,
		InstigatorActor,
		MaxHearingRangeCm,
		FName(TEXT("Gunshot")));

	// Notify Project: 54 Tactical Squad Coordinator Subsystem
	if (UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
	{
		SquadCoord->NotifyWeaponFired(WeaponId, MuzzleLocationCm, MuzzleDirection, LoudnessDb, bIsIndoor);
	}

	// Route 5-layer gunshot synthesis + Chest-Mic Soft-Clipper DSP via Spatial Audio Subsystem
	if (UP54AudioSubsystem* AudioSys = ResolveAudioSubsystem())
	{
		AudioSys->PlayWeaponFire5Layer(
			WeaponId,
			MuzzleLocationCm,
			bIsPlayerWeapon,
			EP54AcousticSurfaceType::WetMudSandbag);
	}
}

void UP54CombatEventBus::BroadcastBulletWhizNear(
	const FVector& ListenerLocationCm,
	const FVector& ShooterOriginCm,
	float VelocityMPS,
	float DistanceCm,
	float SuppressionImpulse,
	bool bIsRifleCaliber)
{
	OnBulletWhizNear.Broadcast(ListenerLocationCm, VelocityMPS, DistanceCm, SuppressionImpulse);

	if (UP54AudioSubsystem* AudioSys = ResolveAudioSubsystem())
	{
		AudioSys->PlayBulletPassby(ListenerLocationCm, ShooterOriginCm, VelocityMPS, bIsRifleCaliber);
	}
}

void UP54CombatEventBus::BroadcastBulletPenetrated(
	EP54SurfaceType SurfaceType,
	const FVector& EntryLocationCm,
	const FVector& ExitLocationCm,
	float WallThicknessCm,
	float RetainedEnergyRatio,
	bool bIsRifleCaliber)
{
	OnBulletPenetrated.Broadcast(SurfaceType, EntryLocationCm, ExitLocationCm, WallThicknessCm, RetainedEnergyRatio);

	if (UP54AudioSubsystem* AudioSys = ResolveAudioSubsystem())
	{
		AudioSys->PlayBulletImpact(ToAcousticSurfaceType(SurfaceType), ExitLocationCm, true, bIsRifleCaliber);
	}
}

void UP54CombatEventBus::BroadcastExplosiveDetonated(
	FName ExplosionId,
	const FVector& OriginCm,
	float LethalRadiusCm,
	float TinnitusRadiusCm,
	float YieldKgTNT,
	float LoudnessDb,
	AActor* InstigatorActor)
{
	OnExplosiveDetonated.Broadcast(OriginCm, LethalRadiusCm, TinnitusRadiusCm, YieldKgTNT);

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	UAISense_Hearing::ReportNoiseEvent(
		World,
		OriginCm,
		2.0f,
		InstigatorActor,
		FMath::Max(16000.0f, TinnitusRadiusCm * 20.0f),
		FName(TEXT("Explosion")));

	if (UP54AudioSubsystem* AudioSys = ResolveAudioSubsystem())
	{
		AudioSys->TriggerExplosion(ExplosionId, OriginCm, TinnitusRadiusCm, LoudnessDb);
	}
}

UDecalComponent* UP54CombatEventBus::SpawnPooledImpactDecal(
	UMaterialInterface* DecalMaterial,
	const FVector& DecalSizeCm,
	const FVector& WorldLocationCm,
	const FVector& SurfaceNormal,
	USceneComponent* AttachComponent,
	FName AttachBoneName,
	float LifeSpanSec)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}

	// Single authoritative zero-alloc 96-decal ring: delegate directly to UP54DestructionAndVFXManager
	// whenever present so total concurrent impact decals NEVER exceed MaxActiveDecals = 96.
	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		UDecalComponent* RecycledDecal = DestructionMgr->SpawnPooledImpactDecal(
			WorldLocationCm,
			SurfaceNormal,
			EP54DestructibleMaterialProfile::Brick_Masonry,
			1.0f);
		if (RecycledDecal)
		{
			if (DecalMaterial)
			{
				RecycledDecal->SetDecalMaterial(DecalMaterial);
			}
			if (!DecalSizeCm.IsNearlyZero())
			{
				RecycledDecal->DecalSize = DecalSizeCm;
			}
		}
		return RecycledDecal;
	}

	if (!DecalMaterial)
	{
		return nullptr;
	}

	if (PooledDecalRing.Num() != kMaxActivePooledDecals)
	{
		PooledDecalRing.SetNum(kMaxActivePooledDecals);
		NextDecalRingSlot = 0;
	}

	// Fallback-only slot recycling when UP54DestructionAndVFXManager is unavailable (e.g., non-PIE editor world)
	if (UDecalComponent* Existing = PooledDecalRing[NextDecalRingSlot].Get())
	{
		Existing->DestroyComponent();
		PooledDecalRing[NextDecalRingSlot].Reset();
	}

	// Orient decal projection -X into surface normal with randomized spin to avoid repetition
	FRotator DecalRot = (-SurfaceNormal.GetSafeNormal()).Rotation();
	DecalRot.Roll = FMath::FRandRange(0.0f, 360.0f);

	UDecalComponent* Spawned = nullptr;
	if (AttachComponent)
	{
		Spawned = UGameplayStatics::SpawnDecalAttached(
			DecalMaterial,
			DecalSizeCm,
			AttachComponent,
			AttachBoneName,
			WorldLocationCm,
			DecalRot,
			EAttachLocation::KeepWorldPosition,
			LifeSpanSec);
	}
	else
	{
		Spawned = UGameplayStatics::SpawnDecalAtLocation(
			World,
			DecalMaterial,
			DecalSizeCm,
			WorldLocationCm,
			DecalRot,
			LifeSpanSec);
	}

	if (Spawned)
	{
		Spawned->SetFadeScreenSize(0.002f);
		PooledDecalRing[NextDecalRingSlot] = Spawned;
		NextDecalRingSlot = (NextDecalRingSlot + 1) % kMaxActivePooledDecals;
	}

	return Spawned;
}

int32 UP54CombatEventBus::GetActivePooledDecalCount() const
{
	if (const UWorld* World = GetWorld())
	{
		if (const UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
		{
			return DestructionMgr->GetActiveDecalCount();
		}
	}

	int32 Count = 0;
	for (const TWeakObjectPtr<UDecalComponent>& Entry : PooledDecalRing)
	{
		if (Entry.IsValid())
		{
			++Count;
		}
	}
	return Count;
}

float UP54CombatEventBus::SampleIsIndoorFactor(const FVector& ListenerWorldPos, float DeltaTimeSec)
{
	if (UP54AudioSubsystem* AudioSys = ResolveAudioSubsystem())
	{
		CachedSmoothedIsIndoor = AudioSys->SampleListenerEnclosure(ListenerWorldPos, DeltaTimeSec);
		return CachedSmoothedIsIndoor;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return CachedSmoothedIsIndoor;
	}

	static const FVector ProbeDirs[6] = {
		FVector(0.0f, 0.0f, 1.0f),
		FVector(1.0f, 0.0f, 0.35f).GetSafeNormal(),
		FVector(-1.0f, 0.0f, 0.35f).GetSafeNormal(),
		FVector(0.0f, 1.0f, 0.35f).GetSafeNormal(),
		FVector(0.0f, -1.0f, 0.35f).GetSafeNormal(),
		FVector(0.0f, 0.0f, 1.0f)
	};

	FCollisionQueryParams Params(SCENE_QUERY_STAT(P54EnclosureProbe), false);
	int32 Hits = 0;
	for (int32 Idx = 0; Idx < 5; ++Idx)
	{
		const float RangeCm = (Idx == 0) ? 450.0f : 350.0f;
		FHitResult Hit;
		if (World->LineTraceSingleByChannel(Hit, ListenerWorldPos, ListenerWorldPos + ProbeDirs[Idx] * RangeCm, ECC_GameTraceChannel3, Params))
		{
			++Hits;
		}
	}

	const float RawRatio = static_cast<float>(Hits) / 5.0f;
	const float Alpha = 1.0f - FMath::Exp(-FMath::Max(0.0f, DeltaTimeSec) / 0.15f);
	CachedSmoothedIsIndoor = FMath::Lerp(CachedSmoothedIsIndoor, RawRatio, Alpha);
	return CachedSmoothedIsIndoor;
}
