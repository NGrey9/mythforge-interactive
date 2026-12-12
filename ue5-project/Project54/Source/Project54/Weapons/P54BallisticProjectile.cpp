// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Weapons/P54BallisticProjectile.h"

#include "AI/P54TacticalAICharacter.h"
#include "Audio/P54AudioSubsystem.h"
#include "Character/P54BodycamCharacter.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/EngineTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/Controller.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Physics/P54DestructionAndVFXManager.h"
#include "Project54.h"

namespace
{
EP54DestructibleMaterialProfile ResolveDestructibleProfile(
	EP54SurfaceType Surface,
	FName PropMaterialTag)
{
	if (!PropMaterialTag.IsNone())
	{
		const FString TagStr = PropMaterialTag.ToString();
		if (TagStr.Equals(TEXT("Clay_Mud"), ESearchCase::IgnoreCase) ||
			TagStr.Equals(TEXT("Sandbag_Wet"), ESearchCase::IgnoreCase) ||
			TagStr.Equals(TEXT("Colonial_Plaster_Brick_1946"), ESearchCase::IgnoreCase) ||
			TagStr.Equals(TEXT("Wood_Timber"), ESearchCase::IgnoreCase) ||
			TagStr.Equals(TEXT("Brick_Masonry"), ESearchCase::IgnoreCase) ||
			TagStr.Equals(TEXT("Corrugated_Steel"), ESearchCase::IgnoreCase))
		{
			return UP54DestructionAndVFXManager::ResolveMaterialProfileFromTag(PropMaterialTag);
		}
	}

	switch (Surface)
	{
	case EP54SurfaceType::Wood:
	case EP54SurfaceType::BarricadeTimberFurniture:
		return EP54DestructibleMaterialProfile::Wood_Timber;
	case EP54SurfaceType::ColonialBrick:
		return EP54DestructibleMaterialProfile::Brick_Masonry;
	case EP54SurfaceType::WetMudSandbag:
		return EP54DestructibleMaterialProfile::Sandbag_Wet;
	case EP54SurfaceType::BunkerConcrete:
	case EP54SurfaceType::LightTankArmor_M24:
		return EP54DestructibleMaterialProfile::Bunker_Concrete;
	case EP54SurfaceType::CorrugatedIron:
		return EP54DestructibleMaterialProfile::Corrugated_Iron;
	case EP54SurfaceType::ColonialPlasterBrick_1946:
		return EP54DestructibleMaterialProfile::Colonial_Plaster_Brick_1946;
	default:
		return EP54DestructibleMaterialProfile::Brick_Masonry;
	}
}

float ComputeCaliberEnergyScale(p54::CaliberType Caliber, float RetainedEnergyRatio)
{
	float BaseScale = 1.0f;
	switch (Caliber)
	{
	case p54::CaliberType::Caliber_37x252mmSR:
		BaseScale = 3.5f;
		break;
	case p54::CaliberType::Caliber_762x54mmR:
	case p54::CaliberType::Caliber_75x54mm:
		BaseScale = 1.4f;
		break;
	case p54::CaliberType::Caliber_762x33mm:
		BaseScale = 0.95f;
		break;
	case p54::CaliberType::Caliber_762x25mm:
	case p54::CaliberType::Caliber_9x19mm:
		BaseScale = 0.60f;
		break;
	case p54::CaliberType::Caliber_765x17mm:
		BaseScale = 0.45f;
		break;
	default:
		BaseScale = 1.0f;
		break;
	}

	return FMath::Clamp(BaseScale * FMath::Clamp(RetainedEnergyRatio, 0.25f, 1.0f), 0.25f, 4.0f);
}
} // namespace

AP54BallisticProjectile::AP54BallisticProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	ProjectileRoot = CreateDefaultSubobject<USceneComponent>(TEXT("ProjectileRoot"));
	SetRootComponent(ProjectileRoot);

	TracerNiagaraComponent = CreateDefaultSubobject<UNiagaraComponent>(TEXT("TracerNiagaraComponent"));
	TracerNiagaraComponent->SetupAttachment(ProjectileRoot);
	TracerNiagaraComponent->bAutoActivate = false;

	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
}

void AP54BallisticProjectile::ActivateFromMuzzle(
	const FVector& MuzzleWorldPos,
	const FVector& MuzzleWorldForward,
	const UP54WeaponDataAsset* WeaponData,
	const UP54PenetrationMatrixDataAsset* PenetrationData,
	APawn* InInstigatorPawn,
	bool bIsTracerRound,
	int32 DeterministicSeed)
{
	if (!WeaponData)
	{
		DeactivateToPool();
		return;
	}

	SourceWeaponData = WeaponData;
	PenetrationMatrixData = PenetrationData;
	InstigatorPawn = InInstigatorPawn;
	SetInstigator(InInstigatorPawn);

	CachedWeaponSpec = WeaponData->ToCoreWeaponSpec();
	const uint32 Seed = (DeterministicSeed != 0)
		? static_cast<uint32>(DeterministicSeed)
		: static_cast<uint32>(FMath::RandHelper(INT32_MAX));

	CoreState = p54::BallisticsSolver::SpawnFromMuzzle(
		CachedWeaponSpec,
		ToCoreVec(MuzzleWorldPos),
		ToCoreVec(MuzzleWorldForward.GetSafeNormal()),
		Seed,
		p54::kDefaultGravityCmPerSecSq);

	if (!CoreState.active)
	{
		DeactivateToPool();
		return;
	}

	bTracerRoundActive = bIsTracerRound;
	bLocalPlayerWhizTriggered = false;

	SetActorLocationAndRotation(MuzzleWorldPos, MuzzleWorldForward.GetSafeNormal().Rotation());
	SetActorHiddenInGame(!bTracerRoundActive);
	SetActorTickEnabled(true);

	if (TracerNiagaraComponent)
	{
		if (bTracerRoundActive)
		{
			TracerNiagaraComponent->Activate(true);
		}
		else
		{
			TracerNiagaraComponent->DeactivateImmediate();
		}
	}
}

void AP54BallisticProjectile::DeactivateToPool()
{
	CoreState.active = false;
	bTracerRoundActive = false;
	bLocalPlayerWhizTriggered = false;
	SourceWeaponData = nullptr;
	PenetrationMatrixData = nullptr;
	InstigatorPawn.Reset();

	if (TracerNiagaraComponent)
	{
		TracerNiagaraComponent->DeactivateImmediate();
	}

	SetActorHiddenInGame(true);
	SetActorTickEnabled(false);
}

void AP54BallisticProjectile::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!CoreState.active)
	{
		DeactivateToPool();
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		DeactivateToPool();
		return;
	}

	// 1. Substepped physical flight integration (fixed <= 0.008333s cap -> 20..120+ FPS parity)
	p54::BallisticsSolver::StepFlight(CoreState, DeltaTime);

	const FVector PrevPos = FromCoreVec(CoreState.prevPositionCm);
	const FVector NextPos = FromCoreVec(CoreState.positionCm);

	// 2. Swept collision trace [PrevPos -> NextPos] with zero tunneling
	FCollisionQueryParams TraceParams(SCENE_QUERY_STAT(P54BallisticSweep), true, this);
	TraceParams.bReturnPhysicalMaterial = true;
	TraceParams.bTraceComplex = true;
	if (APawn* InstigatorPtr = InstigatorPawn.Get())
	{
		TraceParams.AddIgnoredActor(InstigatorPtr);
	}

	FHitResult HitResult;
	const bool bHit = World->LineTraceSingleByChannel(
		HitResult,
		PrevPos,
		NextPos,
		ProjectileTraceChannel,
		TraceParams);

	if (bHit)
	{
		// Evaluate near-miss whiz up to impact point before terminating or penetrating
		CoreState.positionCm = ToCoreVec(HitResult.ImpactPoint);
		CheckListenerPassbyWhiz();

		if (Cast<ACharacter>(HitResult.GetActor()) != nullptr)
		{
			HandleCharacterHit(HitResult);
		}
		else
		{
			HandleEnvironmentHit(HitResult);
		}
	}
	else
	{
		CheckListenerPassbyWhiz();
	}

	if (!CoreState.active)
	{
		DeactivateToPool();
		return;
	}

	SetActorLocationAndRotation(
		FromCoreVec(CoreState.positionCm),
		FromCoreVec(CoreState.GetDirection()).Rotation());
}

p54::HitZone AP54BallisticProjectile::ResolveBoneToHitZone(FName BoneName, p54::RagdollHitBone& OutRagdollBone)
{
	const FString BoneStr = BoneName.ToString().ToLower();
	if (BoneStr.Contains(TEXT("head")) || BoneStr.Contains(TEXT("neck")))
	{
		OutRagdollBone = p54::RagdollHitBone::Head;
		return p54::HitZone::Head;
	}
	if (BoneStr.Contains(TEXT("spine_03")) || BoneStr.Contains(TEXT("spine_02")) ||
		BoneStr.Contains(TEXT("clavicle")) || BoneStr.Contains(TEXT("chest")))
	{
		OutRagdollBone = p54::RagdollHitBone::Spine03;
		return p54::HitZone::UpperTorso;
	}
	if (BoneStr.Contains(TEXT("pelvis")) || BoneStr.Contains(TEXT("spine_01")))
	{
		OutRagdollBone = p54::RagdollHitBone::Pelvis;
		return p54::HitZone::LowerTorso;
	}
	if (BoneStr.Contains(TEXT("thigh_l")) || BoneStr.Contains(TEXT("calf_l")))
	{
		OutRagdollBone = p54::RagdollHitBone::ThighL;
		return p54::HitZone::Limb;
	}
	if (BoneStr.Contains(TEXT("thigh_r")) || BoneStr.Contains(TEXT("calf_r")))
	{
		OutRagdollBone = p54::RagdollHitBone::ThighR;
		return p54::HitZone::Limb;
	}
	if (BoneStr.Contains(TEXT("_l")))
	{
		OutRagdollBone = p54::RagdollHitBone::UpperArmL;
		return p54::HitZone::Limb;
	}
	OutRagdollBone = p54::RagdollHitBone::UpperArmR;
	return p54::HitZone::Limb;
}

void AP54BallisticProjectile::CheckListenerPassbyWhiz()
{
	if (bLocalPlayerWhizTriggered || !CoreState.active)
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	APlayerController* PC = World->GetFirstPlayerController();
	if (!PC)
	{
		return;
	}

	APawn* PlayerPawn = PC->GetPawn();
	if (PlayerPawn && PlayerPawn == InstigatorPawn.Get())
	{
		return;
	}

	FVector CamLoc = FVector::ZeroVector;
	FRotator CamRot = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(CamLoc, CamRot);

	const float WhizRadiusCm = (SourceWeaponData && SourceWeaponData->WhizRadiusPlayerCm > 0.0f)
		? SourceWeaponData->WhizRadiusPlayerCm
		: 250.0f;

	const p54::BulletPassbyEvent Passby = p54::BallisticsSolver::EvaluatePassby(
		CoreState,
		ToCoreVec(CamLoc),
		WhizRadiusCm,
		p54::kSpeedOfSoundMPS);

	if (!Passby.triggered)
	{
		return;
	}

	bLocalPlayerWhizTriggered = true;
	const FVector ClosestPoint = FromCoreVec(Passby.closestPointCm);
	const float SuppressionImpulse = SourceWeaponData ? SourceWeaponData->NearMissImpulsePlayer : 20.0f;

	if (AP54BodycamCharacter* BodycamPlayer = Cast<AP54BodycamCharacter>(PlayerPawn))
	{
		BodycamPlayer->NotifyBulletWhizNear(
			ClosestPoint,
			Passby.bulletSpeedMPS,
			Passby.distanceCm,
			SuppressionImpulse);
	}

	OnBulletWhizNear.Broadcast(ClosestPoint, Passby.bulletSpeedMPS, Passby.distanceCm, SuppressionImpulse);

	if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
	{
		Bus->BroadcastBulletWhizNear(
			ClosestPoint,
			FromCoreVec(CoreState.originCm),
			Passby.bulletSpeedMPS,
			Passby.distanceCm,
			SuppressionImpulse,
			Passby.isRifleCaliber);
	}
}

void AP54BallisticProjectile::HandleCharacterHit(const FHitResult& HitResult)
{
	AActor* HitActor = HitResult.GetActor();
	if (!HitActor)
	{
		CoreState.active = false;
		return;
	}

	p54::RagdollHitBone RagdollBone = p54::RagdollHitBone::Spine03;
	const p54::HitZone Zone = ResolveBoneToHitZone(HitResult.BoneName, RagdollBone);
	const float DistanceM = CoreState.distanceTraveledCm * 0.01f;

	const float Damage = p54::BallisticsSolver::ComputeDamage(
		CachedWeaponSpec,
		Zone,
		DistanceM,
		CoreState.retainedEnergyRatio,
		1.0f);

	const FVector ShotDir = FromCoreVec(CoreState.GetDirection());
	AController* InstigatorController = InstigatorPawn.IsValid() ? InstigatorPawn->GetController() : nullptr;

	// Compute deterministic physical bullet momentum impulse (MassKg * VelocityMPS * 0.42)
	p54::RagdollImpactInput ImpulseIn;
	ImpulseIn.projectileMassKg = SourceWeaponData ? SourceWeaponData->GetNominalProjectileMassKg() : 0.009f;
	ImpulseIn.velocityMPS = CoreState.GetSpeedMPS();
	ImpulseIn.retainedEnergyRatio = CoreState.retainedEnergyRatio;
	ImpulseIn.impactDirection = CoreState.GetDirection();
	ImpulseIn.hitBone = RagdollBone;
	ImpulseIn.isExplosiveBlast = (CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR);
	const p54::RagdollImpactOutput ImpulseOut = p54::ComputeRagdollImpactImpulse(ImpulseIn);

	if (AP54BodycamCharacter* BodycamChar = Cast<AP54BodycamCharacter>(HitActor))
	{
		BodycamChar->ApplyBallisticHit(
			Damage,
			HitResult.ImpactPoint,
			FromCoreVec(ImpulseOut.ue5ImpulseKgCmPerSec),
			HitResult.BoneName,
			InstigatorController,
			this);
	}
	else if (AP54TacticalAICharacter* TacticalAI = Cast<AP54TacticalAICharacter>(HitActor))
	{
		if (TacticalAI->IsAliveCombatant())
		{
			// Route directly into AP54TacticalAICharacter::ApplyBallisticHit so Chaos Ragdoll impulse is applied ONCE
			TacticalAI->ApplyBallisticHit(
				Damage,
				HitResult.ImpactPoint,
				ShotDir,
				HitResult.BoneName,
				ImpulseOut.ue5ImpulseKgCmPerSec.Length(),
				CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR);
		}
		else if (USkeletalMeshComponent* HitSkel = Cast<USkeletalMeshComponent>(HitResult.GetComponent()))
		{
			if (HitSkel->IsSimulatingPhysics(HitResult.BoneName))
			{
				HitSkel->AddImpulseAtLocation(
					FromCoreVec(ImpulseOut.ue5ImpulseKgCmPerSec) * 0.5f,
					HitResult.ImpactPoint,
					HitResult.BoneName);
			}
		}
	}
	else
	{
		UGameplayStatics::ApplyPointDamage(
			HitActor,
			Damage,
			ShotDir,
			HitResult,
			InstigatorController,
			this,
			UDamageType::StaticClass());

		if (USkeletalMeshComponent* HitSkel = Cast<USkeletalMeshComponent>(HitResult.GetComponent()))
		{
			if (HitSkel->IsSimulatingPhysics(HitResult.BoneName))
			{
				HitSkel->AddImpulseAtLocation(
					FromCoreVec(ImpulseOut.ue5ImpulseKgCmPerSec),
					HitResult.ImpactPoint,
					HitResult.BoneName);
			}
		}
	}

	// 37mm M1939 HE-T rounds also detonate on direct hit
	if (CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR)
	{
		TriggerHEBurstDetonation(HitResult.ImpactPoint, false);
	}

	CoreState.active = false;
}

void AP54BallisticProjectile::HandleEnvironmentHit(const FHitResult& EntryHit)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		CoreState.active = false;
		return;
	}

	EP54SurfaceType ResolvedSurface = EP54SurfaceType::None;
	std::string PropMaterialTag;

	if (PenetrationMatrixData)
	{
		if (EntryHit.PhysMaterial.IsValid())
		{
			ResolvedSurface = PenetrationMatrixData->ResolveSurfaceType(EntryHit.PhysMaterial->SurfaceType);
		}
		if (EntryHit.GetComponent())
		{
			for (const FName& CompTag : EntryHit.GetComponent()->ComponentTags)
			{
				const EP54SurfaceType TagSurface = PenetrationMatrixData->ResolveSurfaceTypeFromPropTag(CompTag);
				if (TagSurface != EP54SurfaceType::None)
				{
					if (ResolvedSurface == EP54SurfaceType::None)
					{
						ResolvedSurface = TagSurface;
					}
					if (PropMaterialTag.empty())
					{
						PropMaterialTag = TCHAR_TO_UTF8(*CompTag.ToString());
					}
					break;
				}
				// Capture zero-block clutter tags (Glass_Thin / Fabric_Foliage / No_Block_Bullet)
				const std::string RawTag = TCHAR_TO_UTF8(*CompTag.ToString());
				if (PenetrationMatrixData->GetCoreMatrix().propMappings.count(RawTag) > 0)
				{
					PropMaterialTag = RawTag;
					break;
				}
			}
		}
	}

	const bool bIsRifleCaliber =
		CachedWeaponSpec.caliber == p54::CaliberType::Caliber_762x54mmR ||
		CachedWeaponSpec.caliber == p54::CaliberType::Caliber_75x54mm ||
		CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR;

	const FVector InDir = FromCoreVec(CoreState.GetDirection());
	const FName PropTagName = PropMaterialTag.empty() ? NAME_None : FName(ANSI_TO_TCHAR(PropMaterialTag.c_str()));

	// Route entry Chaos strain, single 96-decal pool, pooled Niagara VFX, 4.5 m mud splash & impact sound
	SpawnSurfaceImpactFeedback(
		ResolvedSurface,
		EntryHit.ImpactPoint,
		EntryHit.ImpactNormal,
		InDir,
		EntryHit.GetComponent(),
		EntryHit.BoneName,
		EntryHit.Item,
		PropTagName,
		false,
		bIsRifleCaliber);

	if (!PenetrationMatrixData || !PenetrationMatrixData->IsMatrixLoaded())
	{
		if (CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR)
		{
			TriggerHEBurstDetonation(EntryHit.ImpactPoint, false);
		}
		CoreState.active = false;
		return;
	}

	const p54::PenetrationMatrix& CoreMatrix = PenetrationMatrixData->GetCoreMatrix();
	const p54::SurfaceType CoreSurface = ToCoreSurfaceType(ResolvedSurface);
	const p54::SurfacePenetrationSpec* SurfSpec = CoreMatrix.FindSurface(CoreSurface);

	// Backward exit-trace from (EntryPoint + Dir * MaxProbeCm) back toward EntryPoint to measure real wall thickness
	const float MaxProbeCm = SurfSpec
		? FMath::Max(SurfSpec->GetMaxPenetrationCm(CoreState.caliber), 35.0f)
		: 35.0f;

	const FVector ProbeEnd = EntryHit.ImpactPoint + InDir * (MaxProbeCm + CoreMatrix.penetrationExitTraceStepBackCm);
	FCollisionQueryParams ExitTraceParams(SCENE_QUERY_STAT(P54BallisticExitTrace), true, this);
	ExitTraceParams.bTraceComplex = true;

	FHitResult ExitHit;
	float MeasuredThicknessCm = MaxProbeCm + CoreMatrix.penetrationExitTraceStepBackCm;
	if (EntryHit.GetComponent() &&
		EntryHit.GetComponent()->LineTraceComponent(ExitHit, ProbeEnd, EntryHit.ImpactPoint, ExitTraceParams))
	{
		MeasuredThicknessCm = FVector::Dist(ExitHit.ImpactPoint, EntryHit.ImpactPoint);
	}
	else if (World->LineTraceSingleByChannel(ExitHit, ProbeEnd, EntryHit.ImpactPoint, ProjectileTraceChannel, ExitTraceParams))
	{
		MeasuredThicknessCm = FVector::Dist(ExitHit.ImpactPoint, EntryHit.ImpactPoint);
	}

	const p54::SurfaceHitResolution Resolution = p54::BallisticsSolver::ResolveSurfaceHit(
		CoreState,
		CoreMatrix,
		CoreSurface,
		ToCoreVec(EntryHit.ImpactPoint),
		ToCoreVec(EntryHit.ImpactNormal),
		MeasuredThicknessCm,
		PropMaterialTag);

	// Apply physics impulse to standard non-Chaos simulating rigid props (Chaos GeometryCollections handled via TriggerBallisticSurfaceImpact)
	if (UPrimitiveComponent* HitPrim = EntryHit.GetComponent())
	{
		if (HitPrim->IsSimulatingPhysics() && !HitPrim->IsA<UGeometryCollectionComponent>())
		{
			const float MassKg = SourceWeaponData ? SourceWeaponData->GetNominalProjectileMassKg() : 0.009f;
			const float ImpulseMag = MassKg * CoreState.GetSpeedMPS() * 42.0f;
			HitPrim->AddImpulseAtLocation(InDir * ImpulseMag, EntryHit.ImpactPoint, EntryHit.BoneName);
		}
	}

	if (Resolution.outcome == p54::ImpactOutcome::Penetrated)
	{
		const FVector ExitPoint = FromCoreVec(Resolution.exitPointCm);
		const FVector ExitNormal = ExitHit.bBlockingHit ? ExitHit.ImpactNormal : InDir;

		SpawnSurfaceImpactFeedback(
			ResolvedSurface,
			ExitPoint,
			ExitNormal,
			InDir,
			EntryHit.GetComponent(),
			EntryHit.BoneName,
			EntryHit.Item,
			PropTagName,
			true,
			bIsRifleCaliber);

		OnBulletPenetrated.Broadcast(
			ResolvedSurface,
			EntryHit.ImpactPoint,
			ExitPoint,
			Resolution.wallThicknessCm,
			Resolution.retainedEnergyRatio);

		if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
		{
			Bus->BroadcastBulletPenetrated(
				ResolvedSurface,
				EntryHit.ImpactPoint,
				ExitPoint,
				Resolution.wallThicknessCm,
				Resolution.retainedEnergyRatio,
				bIsRifleCaliber);
		}
	}
	else if (Resolution.outcome == p54::ImpactOutcome::Stopped)
	{
		// 37mm M1939 HE-T shell detonates on terminal stop
		if (CachedWeaponSpec.caliber == p54::CaliberType::Caliber_37x252mmSR)
		{
			bool bIsIndoor = false;
			if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
			{
				bIsIndoor = Bus->SampleIsIndoorFactor(EntryHit.ImpactPoint, 0.05f) > 0.5f;
			}
			TriggerHEBurstDetonation(EntryHit.ImpactPoint, bIsIndoor);
		}
		CoreState.active = false;
	}
}

void AP54BallisticProjectile::TriggerHEBurstDetonation(const FVector& DetonationPosCm, bool bIsIndoor)
{
	UWorld* World = GetWorld();
	if (!World || !SourceWeaponData)
	{
		return;
	}

	const float BlastRadiusCm = FMath::Max(
		CachedWeaponSpec.explosive.injuryBlastRadiusCm,
		CachedWeaponSpec.explosive.lethalBlastRadiusCm);

	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		FP54ExplosiveDestructionRequest DestructionReq;
		DestructionReq.EpicenterWorld = DetonationPosCm;
		DestructionReq.YieldKgTNT = FMath::Max(0.05f, CachedWeaponSpec.explosive.yieldKgTNT);
		DestructionReq.FractureRadiusCm = FMath::Max(200.0f, BlastRadiusCm);
		DestructionReq.bIsSubterranean960kgMine = false;
		DestructionMgr->TriggerExplosiveDestruction(DestructionReq);
	}
	else if (UNiagaraSystem* BlastVFX = SourceWeaponData->DetonationVFX.LoadSynchronous())
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, BlastVFX, DetonationPosCm);
	}

	TArray<FOverlapResult> Overlaps;
	FCollisionShape Sphere = FCollisionShape::MakeSphere(BlastRadiusCm);
	if (World->OverlapMultiByChannel(Overlaps, DetonationPosCm, FQuat::Identity, ECC_Pawn, Sphere))
	{
		TSet<AActor*> ProcessedActors;
		AController* InstigatorController = InstigatorPawn.IsValid() ? InstigatorPawn->GetController() : nullptr;

		for (const FOverlapResult& Res : Overlaps)
		{
			AActor* Target = Res.GetActor();
			if (!Target || ProcessedActors.Contains(Target))
			{
				continue;
			}
			ProcessedActors.Add(Target);

			const p54::ExplosionEvaluation Eval = p54::BallisticsSolver::EvaluateExplosion(
				CachedWeaponSpec,
				ToCoreVec(DetonationPosCm),
				ToCoreVec(Target->GetActorLocation()),
				bIsIndoor);

			if (Eval.damage > 0.0f)
			{
				UGameplayStatics::ApplyDamage(
					Target,
					Eval.damage,
					InstigatorController,
					this,
					UDamageType::StaticClass());
			}
		}
	}

	OnExplosiveDetonated.Broadcast(
		DetonationPosCm,
		CachedWeaponSpec.explosive.lethalBlastRadiusCm,
		CachedWeaponSpec.explosive.tinnitusTriggerRadiusCm,
		CachedWeaponSpec.explosive.yieldKgTNT);

	if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
	{
		Bus->BroadcastExplosiveDetonated(
			SourceWeaponData->WeaponId,
			DetonationPosCm,
			CachedWeaponSpec.explosive.lethalBlastRadiusCm,
			CachedWeaponSpec.explosive.tinnitusTriggerRadiusCm,
			CachedWeaponSpec.explosive.yieldKgTNT,
			SourceWeaponData->LoudnessDb,
			InstigatorPawn.Get());
	}
}

void AP54BallisticProjectile::SpawnSurfaceImpactFeedback(
	EP54SurfaceType Surface,
	const FVector& LocationCm,
	const FVector& Normal,
	const FVector& ShotDirection,
	USceneComponent* HitComp,
	FName BoneName,
	int32 HitItemIndex,
	FName PropMaterialTag,
	bool bIsExit,
	bool bIsRifleCaliber)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Authoritative Chaos fracture + single 96-decal ring + pooled Niagara VFX + 4.5 m mud-splash trigger
	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		FP54SurfaceImpactRequest ImpactReq;
		ImpactReq.ImpactWorldLocation = LocationCm;
		ImpactReq.ImpactNormal = Normal;
		ImpactReq.ShotDirection = ShotDirection;
		ImpactReq.MaterialProfile = ResolveDestructibleProfile(Surface, PropMaterialTag);
		ImpactReq.CaliberEnergyScale = ComputeCaliberEnergyScale(CachedWeaponSpec.caliber, CoreState.retainedEnergyRatio);
		ImpactReq.HitGeometryCollection = Cast<UGeometryCollectionComponent>(HitComp);
		ImpactReq.HitItemIndex = HitItemIndex;
		ImpactReq.bIsExitPenetration = bIsExit;

		DestructionMgr->TriggerBallisticSurfaceImpact(ImpactReq);
	}
	else if (PenetrationMatrixData)
	{
		// Fallback only when UP54DestructionAndVFXManager is absent (avoids duplicate decals when manager is active)
		if (UMaterialInterface* DecalMat = PenetrationMatrixData->ResolveImpactDecalMaterial(Surface, bIsExit))
		{
			if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
			{
				Bus->SpawnPooledImpactDecal(
					DecalMat,
					bIsExit ? ExitDecalSizeCm : EntryDecalSizeCm,
					LocationCm,
					Normal,
					HitComp,
					BoneName,
					45.0f);
			}
		}

		if (UNiagaraSystem* VFX = PenetrationMatrixData->ResolveImpactVFX(Surface, bIsExit))
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, VFX, LocationCm, Normal.Rotation());
		}
	}

	if (!bIsExit)
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->PlayBulletImpact(ToAcousticSurfaceType(Surface), LocationCm, false, bIsRifleCaliber);
			}
		}
	}
}
