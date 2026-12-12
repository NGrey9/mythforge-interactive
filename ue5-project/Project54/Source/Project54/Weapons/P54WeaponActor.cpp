// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Weapons/P54WeaponActor.h"

#include "AI/P54SquadCoordinatorSubsystem.h"
#include "Audio/P54AudioSubsystem.h"
#include "Character/P54BodycamCharacter.h"
#include "Components/PointLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/BallisticsSolver.h"
#include "Engine/GameInstance.h"
#include "Engine/OverlapResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Perception/AISense_Hearing.h"
#include "Physics/P54DestructionAndVFXManager.h"
#include "Project54.h"
#include "Weapons/P54BallisticProjectile.h"

AP54WeaponActor::AP54WeaponActor()
{
	PrimaryActorTick.bCanEverTick = true;

	WeaponMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("WeaponMesh"));
	SetRootComponent(WeaponMesh);
	WeaponMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	WeaponMesh->bCastDynamicShadow = true;

	// Short transient non-shadow muzzle flash light (preserves 60 FPS shadow draw-call budget)
	MuzzleFlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("MuzzleFlashLight"));
	MuzzleFlashLight->SetupAttachment(WeaponMesh);
	MuzzleFlashLight->SetIntensity(0.0f);
	MuzzleFlashLight->SetAttenuationRadius(520.0f);
	MuzzleFlashLight->SetLightColor(FLinearColor(1.0f, 0.72f, 0.32f));
	MuzzleFlashLight->SetCastShadows(false);
	MuzzleFlashLight->SetVisibility(false);

	ProjectileClass = AP54BallisticProjectile::StaticClass();
}

void AP54WeaponActor::BeginPlay()
{
	Super::BeginPlay();
	if (WeaponData)
	{
		EnsureProjectilePoolAllocated();
	}
}

void AP54WeaponActor::InitializeWeapon(
	UP54WeaponDataAsset* InWeaponData,
	UP54PenetrationMatrixDataAsset* InPenetrationMatrix)
{
	WeaponData = InWeaponData;
	PenetrationMatrixData = InPenetrationMatrix;
	ShotsFiredCounter = 0;
	PendingBoltEjectTimerSec = -1.0f;
	AutocannonState = FP54EmplacedAutocannonState{};

	if (WeaponData)
	{
		if (USkeletalMesh* LoadedMesh = WeaponData->WeaponSkeletalMesh.LoadSynchronous())
		{
			WeaponMesh->SetSkeletalMeshAsset(LoadedMesh);
		}
		if (WeaponMesh->DoesSocketExist(WeaponData->MuzzleSocketName))
		{
			MuzzleFlashLight->AttachToComponent(
				WeaponMesh,
				FAttachmentTransformRules::SnapToTargetNotIncludingScale,
				WeaponData->MuzzleSocketName);
		}
		EnsureProjectilePoolAllocated();
	}
}

void AP54WeaponActor::EnsureProjectilePoolAllocated()
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData || !WeaponData->bIsFirearm)
	{
		return;
	}

	const int32 DesiredCount = FMath::Clamp(ProjectilePoolSize, 8, 64);
	if (ProjectilePool.Num() >= DesiredCount)
	{
		return;
	}

	UClass* SpawnClass = ProjectileClass ? ProjectileClass.Get() : AP54BallisticProjectile::StaticClass();
	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = this;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	while (ProjectilePool.Num() < DesiredCount)
	{
		if (AP54BallisticProjectile* Proj = World->SpawnActor<AP54BallisticProjectile>(SpawnClass, FTransform::Identity, SpawnParams))
		{
			Proj->DeactivateToPool();
			ProjectilePool.Add(Proj);
		}
		else
		{
			break;
		}
	}
}

AP54BallisticProjectile* AP54WeaponActor::AcquirePooledProjectile()
{
	EnsureProjectilePoolAllocated();
	for (AP54BallisticProjectile* Proj : ProjectilePool)
	{
		if (Proj && !Proj->IsPoolActive())
		{
			return Proj;
		}
	}
	// Recycle slot 0 deterministically if burst rate temporarily exhausts pool
	return ProjectilePool.Num() > 0 ? ProjectilePool[0] : nullptr;
}

FTransform AP54WeaponActor::GetMuzzleTransform() const
{
	const FName SocketName = WeaponData ? WeaponData->MuzzleSocketName : FName(TEXT("MuzzleSocket"));
	if (WeaponMesh && WeaponMesh->DoesSocketExist(SocketName))
	{
		return WeaponMesh->GetSocketTransform(SocketName, RTS_World);
	}
	// Safe geometric barrel-tip fallback strictly along weapon forward vector (NEVER camera center!)
	const FTransform RootXf = GetActorTransform();
	return FTransform(
		RootXf.GetRotation(),
		RootXf.GetLocation() + RootXf.GetUnitAxis(EAxis::X) * 62.0f,
		FVector::OneVector);
}

FTransform AP54WeaponActor::GetShellEjectTransform() const
{
	const FName SocketName = WeaponData ? WeaponData->ShellEjectSocketName : FName(TEXT("ShellEjectSocket"));
	if (WeaponMesh && WeaponMesh->DoesSocketExist(SocketName))
	{
		return WeaponMesh->GetSocketTransform(SocketName, RTS_World);
	}
	const FTransform RootXf = GetActorTransform();
	return FTransform(
		RootXf.GetRotation(),
		RootXf.GetLocation() + RootXf.GetUnitAxis(EAxis::X) * 14.0f + RootXf.GetUnitAxis(EAxis::Y) * 3.5f + RootXf.GetUnitAxis(EAxis::Z) * 4.0f,
		FVector::OneVector);
}

FTransform AP54WeaponActor::GetRearSightTransform() const
{
	if (WeaponMesh && WeaponMesh->DoesSocketExist(RearSightSocketName))
	{
		return WeaponMesh->GetSocketTransform(RearSightSocketName, RTS_World);
	}
	const FTransform RootXf = GetActorTransform();
	return FTransform(
		RootXf.GetRotation(),
		RootXf.GetLocation() + RootXf.GetUnitAxis(EAxis::X) * 8.0f + RootXf.GetUnitAxis(EAxis::Z) * 7.5f,
		FVector::OneVector);
}

FTransform AP54WeaponActor::GetLeftHandGripTransform() const
{
	if (WeaponMesh && WeaponMesh->DoesSocketExist(LeftGripSocketName))
	{
		return WeaponMesh->GetSocketTransform(LeftGripSocketName, RTS_World);
	}
	const FTransform RootXf = GetActorTransform();
	return FTransform(
		RootXf.GetRotation(),
		RootXf.GetLocation() + RootXf.GetUnitAxis(EAxis::X) * 28.0f,
		FVector::OneVector);
}

FTransform AP54WeaponActor::GetRightHandGripTransform() const
{
	if (WeaponMesh && WeaponMesh->DoesSocketExist(RightGripSocketName))
	{
		return WeaponMesh->GetSocketTransform(RightGripSocketName, RTS_World);
	}
	return GetActorTransform();
}

void AP54WeaponActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// 1. Decay transient muzzle flash light (~40 ms pulse)
	if (MuzzleFlashRemainingSec > 0.0f)
	{
		MuzzleFlashRemainingSec -= DeltaTime;
		if (MuzzleFlashRemainingSec <= 0.0f && MuzzleFlashLight)
		{
			MuzzleFlashLight->SetIntensity(0.0f);
			MuzzleFlashLight->SetVisibility(false);
		}
	}

	// 2. Bolt-cycle shell ejection timing (~42% through bolt draw-back)
	if (PendingBoltEjectTimerSec > 0.0f)
	{
		PendingBoltEjectTimerSec -= DeltaTime;
		if (PendingBoltEjectTimerSec <= 0.0f)
		{
			PendingBoltEjectTimerSec = -1.0f;
			TriggerShellEject(true);
		}
	}

	// 3. Advance active thrown grenades (OF-37) and placed Bangalore Torpedoes
	UWorld* World = GetWorld();
	for (int32 Idx = ActivePendingDetonations.Num() - 1; Idx >= 0; --Idx)
	{
		FPendingDetonation& Pending = ActivePendingDetonations[Idx];
		Pending.RemainingFuseSec -= DeltaTime;

		if (Pending.bSimulateBallisticArc && World)
		{
			const FVector PrevPos = Pending.OriginCm;
			Pending.VelocityCmPerSec.Z += p54::kDefaultGravityCmPerSecSq * DeltaTime;
			FVector NextPos = PrevPos + Pending.VelocityCmPerSec * DeltaTime;

			FCollisionQueryParams Params(SCENE_QUERY_STAT(P54GrenadeArc), false, this);
			if (Pending.Instigator.IsValid())
			{
				Params.AddIgnoredActor(Pending.Instigator.Get());
			}

			FHitResult BounceHit;
			if (World->LineTraceSingleByChannel(BounceHit, PrevPos, NextPos, ECC_Visibility, Params))
			{
				NextPos = BounceHit.ImpactPoint + BounceHit.ImpactNormal * 4.5f;
				Pending.VelocityCmPerSec =
					FMath::GetReflectionVector(Pending.VelocityCmPerSec, BounceHit.ImpactNormal) * 0.38f;
				if (Pending.VelocityCmPerSec.SizeSquared() < 625.0f)
				{
					Pending.VelocityCmPerSec = FVector::ZeroVector;
					Pending.bSimulateBallisticArc = false;
				}
			}
			Pending.OriginCm = NextPos;
		}

		if (Pending.RemainingFuseSec <= 0.0f)
		{
			const FPendingDetonation Detonating = Pending;
			ActivePendingDetonations.RemoveAtSwap(Idx);

			ExecuteExplosiveDetonation(
				Detonating.OriginCm,
				Detonating.AxisForward,
				Detonating.bIsLinearBangalore,
				false,
				true,
				Detonating.bIsIndoor,
				Detonating.Instigator.Get(),
				nullptr);
		}
	}
}

bool AP54WeaponActor::FireLiveRound(APawn* InstigatorPawn, bool bIsIndoor, int32 DeterministicSeed)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData || !WeaponData->bIsFirearm)
	{
		return false;
	}

	// Respect WPN_AA37mm_M1939 barrel overheat jam gate
	if (WeaponData->bIsEmplaced && AutocannonState.bBarrelOverheated)
	{
		TriggerDryFire();
		return false;
	}

	const FTransform MuzzleXf = GetMuzzleTransform();
	const FVector MuzzlePos = MuzzleXf.GetLocation();
	const FVector MuzzleForward = MuzzleXf.GetUnitAxis(EAxis::X).GetSafeNormal();

	++ShotsFiredCounter;
	const bool bSpawnTracer =
		(WeaponData->TracerEveryNRounds > 0) && ((ShotsFiredCounter % WeaponData->TracerEveryNRounds) == 0);

	AP54BallisticProjectile* Projectile = AcquirePooledProjectile();
	if (!Projectile)
	{
		return false;
	}

	Projectile->ActivateFromMuzzle(
		MuzzlePos,
		MuzzleForward,
		WeaponData,
		PenetrationMatrixData,
		InstigatorPawn,
		bSpawnTracer,
		DeterministicSeed);

	// 1. Trigger pooled NS_P54_MuzzleCordite Niagara VFX via UP54DestructionAndVFXManager (1.10 ms VFX budget lock)
	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		DestructionMgr->TriggerMuzzleCorditeVFX(
			MuzzlePos,
			MuzzleForward.Rotation(),
			WeaponData->MuzzleFlashIntensity,
			FMath::Clamp(WeaponData->SmokePerShot * 2.5f, 0.04f, 1.0f));
	}
	else if (UNiagaraSystem* CorditeVFX = WeaponData->MuzzleCorditeVFX.LoadSynchronous())
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(
			World,
			CorditeVFX,
			MuzzlePos,
			MuzzleForward.Rotation());
	}

	// 2. Transient non-shadow muzzle flash illumination
	if (MuzzleFlashLight && WeaponData->MuzzleFlashIntensity > 0.05f)
	{
		MuzzleFlashLight->SetIntensity(14000.0f * WeaponData->MuzzleFlashIntensity);
		MuzzleFlashLight->SetVisibility(true);
		MuzzleFlashRemainingSec = 0.042f;
	}

	// 3. Immediate brass shell eject for automatic/semi-auto firearms (bolt rifles defer to TriggerBoltCycleStart)
	if (WeaponData->BoltCycleSec <= 0.0f)
	{
		TriggerShellEject(false);
	}

	// 4. Accumulate barrel heat on emplaced 37mm M1939 autocannon
	if (WeaponData->bIsEmplaced)
	{
		const float MaxHeat = FMath::Max(
			10.0f,
			static_cast<float>(WeaponData->EmplacedTurretProfile.BarrelOverheatThresholdRounds) *
				WeaponData->EmplacedTurretProfile.BarrelHeatPerRound);
		AutocannonState.BarrelHeat += WeaponData->EmplacedTurretProfile.BarrelHeatPerRound;
		AutocannonState.BarrelHeatNormalized01 = FMath::Clamp(AutocannonState.BarrelHeat / MaxHeat, 0.0f, 1.0f);
		if (AutocannonState.BarrelHeat >= MaxHeat)
		{
			AutocannonState.bBarrelOverheated = true;
		}
	}

	// 5. Broadcast OnWeaponFired to local listeners, Tactical AI & Spatial Audio
	const bool bIsPlayerWeapon = InstigatorPawn && InstigatorPawn->IsPlayerControlled();
	OnWeaponFired.Broadcast(WeaponData->WeaponId, MuzzlePos, MuzzleForward, WeaponData->LoudnessDb, bIsIndoor);

	if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
	{
		Bus->BroadcastWeaponFired(
			WeaponData->WeaponId,
			MuzzlePos,
			MuzzleForward,
			WeaponData->LoudnessDb,
			WeaponData->AIHearingRadiusM,
			bIsIndoor,
			bIsPlayerWeapon,
			InstigatorPawn);
	}

	return true;
}

void AP54WeaponActor::TriggerBoltCycleStart()
{
	if (!WeaponData)
	{
		return;
	}

	// Schedule physical brass casing ejection at 42% of bolt draw-back stroke
	PendingBoltEjectTimerSec = FMath::Max(0.15f, WeaponData->BoltCycleSec * 0.42f);

	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->PlayWeaponMechanicalEvent(
					WeaponData->AudioEvents.BoltCycle,
					GetActorLocation(),
					88.0f,
					WeaponData->BoltCycleSound.LoadSynchronous());
			}
		}
	}
}

void AP54WeaponActor::TriggerShellEject(bool bFromBoltCycle)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return;
	}

	const FTransform EjectXf = GetShellEjectTransform();
	const FVector EjectLoc = EjectXf.GetLocation();
	const FVector EjectDir =
		(EjectXf.GetUnitAxis(EAxis::Y) * 0.85f +
		 EjectXf.GetUnitAxis(EAxis::Z) * 0.45f -
		 EjectXf.GetUnitAxis(EAxis::X) * 0.22f).GetSafeNormal();
	const float EjectSpeedCmPS = bFromBoltCycle ? 165.0f : 280.0f;
	const FVector EjectVel = EjectDir * EjectSpeedCmPS;

	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		EP54CasingEjectionProfile EjectProfile = EP54CasingEjectionProfile::SideEject_MAT49;
		if (bFromBoltCycle || WeaponData->BoltCycleSec > 0.0f)
		{
			EjectProfile = EP54CasingEjectionProfile::BoltCycle_MosinM44;
		}
		else if (WeaponData->WeaponId == FName(TEXT("WPN_PPSh41")) || WeaponData->RPM >= 800.0f)
		{
			EjectProfile = EP54CasingEjectionProfile::TopRight_PPSh41;
		}

		DestructionMgr->TriggerBrassCasingVFX(
			EjectLoc,
			EjectXf.Rotator(),
			EjectProfile);
	}
	else if (UNiagaraSystem* CasingVFX = WeaponData->BrassCasingVFX.LoadSynchronous())
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, CasingVFX, EjectLoc, EjectDir.Rotation());
	}

	OnShellEjected.Broadcast(WeaponData->WeaponId, EjectLoc, EjectVel, bFromBoltCycle);

	if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
	{
		Bus->OnShellEjected.Broadcast(WeaponData->WeaponId, EjectLoc, EjectVel, bFromBoltCycle);
	}
}

void AP54WeaponActor::TriggerBoltCycleComplete()
{
	PendingBoltEjectTimerSec = -1.0f;
}

void AP54WeaponActor::TriggerDryFire()
{
	if (!WeaponData)
	{
		return;
	}
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->PlayWeaponMechanicalEvent(
					WeaponData->AudioEvents.DryFire,
					GetActorLocation(),
					78.0f,
					WeaponData->DryFireSound.LoadSynchronous());
			}
		}
	}
}

void AP54WeaponActor::TriggerReloadStart(bool bIsEmptyReload)
{
	if (!WeaponData)
	{
		return;
	}
	const FString& EventPath = bIsEmptyReload ? WeaponData->AudioEvents.ReloadEmpty : WeaponData->AudioEvents.ReloadTactical;
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->PlayWeaponMechanicalEvent(
					EventPath,
					GetActorLocation(),
					84.0f,
					WeaponData->ReloadSound.LoadSynchronous());
			}
		}
	}
}

void AP54WeaponActor::TriggerOpenBoltCockLoud(APawn* InstigatorPawn)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return;
	}

	// Open-bolt empty rack emits a crisp 12m AI hearing alert (gunplay-bible.md)
	UAISense_Hearing::ReportNoiseEvent(
		World,
		GetActorLocation(),
		0.45f,
		InstigatorPawn,
		1200.0f,
		FName(TEXT("OpenBoltCock")));

	if (UGameInstance* GI = World->GetGameInstance())
	{
		if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
		{
			AudioSys->PlayWeaponMechanicalEvent(
				WeaponData->AudioEvents.ReloadEmpty,
				GetActorLocation(),
				104.0f,
				WeaponData->ReloadSound.LoadSynchronous());
		}
	}
}

void AP54WeaponActor::TriggerDiegeticAmmoCheck(const p54::DiegeticAmmoReadout& Readout)
{
	if (!WeaponData)
	{
		return;
	}
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->PlayWeaponMechanicalEvent(
					WeaponData->AudioEvents.AmmoCheck,
					GetActorLocation(),
					72.0f,
					WeaponData->AmmoCheckSound.LoadSynchronous());
			}
		}
	}

	UE_LOG(
		LogProject54,
		Verbose,
		TEXT("DiegeticAmmoCheck (%s): Action=%s, Exact=%s (%d), Tier=%d"),
		*WeaponData->WeaponId.ToString(),
		*WeaponData->DiegeticCheckAction,
		Readout.isExactCount ? TEXT("true") : TEXT("false"),
		Readout.exactRounds,
		static_cast<int32>(Readout.tier));
}

bool AP54WeaponActor::ExecuteBomBaCangThrust(
	APawn* InstigatorPawn,
	const FVector& ThrustOriginCm,
	const FVector& ThrustDirection,
	bool bOperatorBracedOrReleased,
	bool bIsIndoor)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return false;
	}

	const FVector Dir = ThrustDirection.GetSafeNormal();
	const float PoleReachCm = FMath::Max(120.0f, WeaponData->ObstructionPullbackCm);
	const FVector TraceEnd = ThrustOriginCm + Dir * PoleReachCm;

	// Notify AI coordinator so CEFEO armored car crews / defenders react to the lunge mine charge
	if (UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
	{
		SquadCoord->NotifyBomBaCangCharge(
			NextOrdnanceEventId++,
			ThrustOriginCm,
			Dir,
			TraceEnd,
			0.25f);
	}

	FCollisionQueryParams Params(SCENE_QUERY_STAT(P54BomBaCangThrust), true, this);
	if (InstigatorPawn)
	{
		Params.AddIgnoredActor(InstigatorPawn);
	}

	// 3-prong contact fuze sweep (radius 10 cm across 150 cm hardwood pole)
	FHitResult ContactHit;
	const bool bProngContact = World->SweepSingleByChannel(
		ContactHit,
		ThrustOriginCm,
		TraceEnd,
		FQuat::Identity,
		ECC_GameTraceChannel1,
		FCollisionShape::MakeSphere(10.0f),
		Params);

	if (!bProngContact)
	{
		return false;
	}

	// Apply direct 6800 m/s Munroe shaped-charge armor-piercing jet damage (15 cm RHA) to contacted vehicle/wall
	if (AActor* ContactActor = ContactHit.GetActor())
	{
		const float AntiArmorDmg = FMath::Max(
			WeaponData->ExplosiveProfile.AntiArmorDirectDamage,
			WeaponData->DamageZones.UpperTorso);
		AController* InstigatorCtrl = InstigatorPawn ? InstigatorPawn->GetController() : nullptr;
		UGameplayStatics::ApplyPointDamage(
			ContactActor,
			AntiArmorDmg,
			Dir,
			ContactHit,
			InstigatorCtrl,
			this,
			UDamageType::StaticClass());
	}

	ExecuteExplosiveDetonation(
		ContactHit.ImpactPoint,
		Dir,
		false,
		true,
		bOperatorBracedOrReleased,
		bIsIndoor,
		InstigatorPawn,
		ContactHit.GetActor());

	return true;
}

bool AP54WeaponActor::DeployBangaloreTorpedo(
	APawn* InstigatorPawn,
	const FVector& PlacementPosCm,
	const FVector& PlacementForward,
	bool bIsIndoor)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return false;
	}

	const FVector Dir = PlacementForward.GetSafeNormal();
	const float FuseSec = FMath::Clamp(
		WeaponData->ExplosiveProfile.FuseDefaultSec,
		WeaponData->ExplosiveProfile.FuseDelayMinSec,
		WeaponData->ExplosiveProfile.FuseDelayMaxSec);

	FPendingDetonation Pending;
	Pending.OriginCm = PlacementPosCm + Dir * 75.0f;  // Center of 150 cm linear demolition tube
	Pending.AxisForward = Dir;
	Pending.RemainingFuseSec = FuseSec;
	Pending.bSimulateBallisticArc = false;
	Pending.bIsLinearBangalore = true;
	Pending.bIsIndoor = bIsIndoor;
	Pending.Instigator = InstigatorPawn;
	Pending.EventId = NextOrdnanceEventId++;
	ActivePendingDetonations.Add(Pending);

	if (UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
	{
		SquadCoord->NotifyGrenadeLanded(Pending.EventId, Pending.OriginCm, true, FuseSec);
	}

	if (UGameInstance* GI = World->GetGameInstance())
	{
		if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
		{
			AudioSys->PlayWeaponMechanicalEvent(
				TEXT("event:/Weapons/WPN_BangaloreTorpedo/PullCordFuzeLoop"),
				Pending.OriginCm,
				102.0f);
		}
	}

	return true;
}

bool AP54WeaponActor::LaunchThrownExplosive(
	APawn* InstigatorPawn,
	const FVector& ThrowOriginCm,
	const FVector& ThrowDirection,
	float CookedSec,
	bool bUnderhand,
	bool bIsIndoor)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return false;
	}

	const float ThrowSpeedMPS = bUnderhand
		? FMath::Max(6.0f, WeaponData->UnderhandThrowVelocityMPS)
		: FMath::Max(10.0f, WeaponData->ThrowVelocityMPS);
	const float RemainingFuse = FMath::Max(0.15f, WeaponData->ExplosiveProfile.FuseDefaultSec - FMath::Max(0.0f, CookedSec));

	FPendingDetonation Pending;
	Pending.OriginCm = ThrowOriginCm;
	Pending.VelocityCmPerSec = ThrowDirection.GetSafeNormal() * (ThrowSpeedMPS * 100.0f);
	Pending.AxisForward = ThrowDirection.GetSafeNormal();
	Pending.RemainingFuseSec = RemainingFuse;
	Pending.bSimulateBallisticArc = true;
	Pending.bIsLinearBangalore = false;
	Pending.bIsIndoor = bIsIndoor;
	Pending.Instigator = InstigatorPawn;
	Pending.EventId = NextOrdnanceEventId++;
	ActivePendingDetonations.Add(Pending);

	if (UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
	{
		const bool bThrownByPlayer = InstigatorPawn && InstigatorPawn->IsPlayerControlled();
		SquadCoord->NotifyGrenadeLanded(Pending.EventId, ThrowOriginCm, bThrownByPlayer, RemainingFuse);
	}

	return true;
}

void AP54WeaponActor::StepEmplacedAutocannon(
	float TraverseAxisInput,
	float ElevationAxisInput,
	bool bApplyWetRagCooling,
	float DeltaTime)
{
	if (!WeaponData || !WeaponData->bIsEmplaced || DeltaTime <= 0.0f)
	{
		return;
	}

	const FP54EmplacedTurretProfile& Turret = WeaponData->EmplacedTurretProfile;
	const float InertiaSec = FMath::Max(0.05f, Turret.HandwheelInertiaSec);
	const float SmoothAlpha = 1.0f - FMath::Exp(-DeltaTime / InertiaSec);

	const float DesiredTraverseRate = FMath::Clamp(TraverseAxisInput, -1.0f, 1.0f) * Turret.TraverseSpeedDegPerSec;
	const float DesiredElevationRate = FMath::Clamp(ElevationAxisInput, -1.0f, 1.0f) * Turret.ElevationSpeedDegPerSec;

	AutocannonState.SmoothedTraverseRateDegPerSec = FMath::Lerp(
		AutocannonState.SmoothedTraverseRateDegPerSec, DesiredTraverseRate, SmoothAlpha);
	AutocannonState.SmoothedElevationRateDegPerSec = FMath::Lerp(
		AutocannonState.SmoothedElevationRateDegPerSec, DesiredElevationRate, SmoothAlpha);

	AutocannonState.CurrentTraverseYawDeg = FMath::UnwindDegrees(
		AutocannonState.CurrentTraverseYawDeg + AutocannonState.SmoothedTraverseRateDegPerSec * DeltaTime);
	AutocannonState.CurrentElevationPitchDeg = FMath::Clamp(
		AutocannonState.CurrentElevationPitchDeg + AutocannonState.SmoothedElevationRateDegPerSec * DeltaTime,
		Turret.ElevationMinDeg,
		Turret.ElevationMaxDeg);

	// Apply carriage rotation to the physical 37mm barrel actor
	SetActorRelativeRotation(FRotator(
		AutocannonState.CurrentElevationPitchDeg,
		AutocannonState.CurrentTraverseYawDeg,
		0.0f));

	// Barrel thermal cooling (passive 3.2/s vs soaked-rag diegetic cooling 14.5/s)
	AutocannonState.bWetRagCoolingActive = bApplyWetRagCooling && (AutocannonState.BarrelHeat > 0.5f);
	const float CoolRate = AutocannonState.bWetRagCoolingActive
		? Turret.WetRagCoolRatePerSec
		: Turret.PassiveCoolRatePerSec;
	const float MaxHeat = FMath::Max(
		10.0f,
		static_cast<float>(Turret.BarrelOverheatThresholdRounds) * Turret.BarrelHeatPerRound);

	AutocannonState.BarrelHeat = FMath::Max(0.0f, AutocannonState.BarrelHeat - CoolRate * DeltaTime);
	AutocannonState.BarrelHeatNormalized01 = FMath::Clamp(AutocannonState.BarrelHeat / MaxHeat, 0.0f, 1.0f);

	// Clear overheat jam once barrel cools safely below 55% heat threshold
	if (AutocannonState.bBarrelOverheated && AutocannonState.BarrelHeatNormalized01 < 0.55f)
	{
		AutocannonState.bBarrelOverheated = false;
	}
}

void AP54WeaponActor::ExecuteExplosiveDetonation(
	const FVector& EpicenterCm,
	const FVector& LinearAxis,
	bool bIsLinearBangalore,
	bool bIsShapedCharge,
	bool bOperatorBracedOrReleased,
	bool bIsIndoor,
	APawn* InstigatorPawn,
	AActor* DirectContactActor)
{
	UWorld* World = GetWorld();
	if (!World || !WeaponData)
	{
		return;
	}

	const p54::WeaponSpec CoreSpec = WeaponData->ToCoreWeaponSpec();
	const float EvalRadiusCm = FMath::Max(
		CoreSpec.explosive.tinnitusTriggerRadiusCm,
		FMath::Max(CoreSpec.explosive.injuryBlastRadiusCm, CoreSpec.explosive.barbedWireClearRadiusCm));

	// Route explosive Chaos GeometryCollection fracture, wall crumbling & pooled debris VFX via UP54DestructionAndVFXManager
	const float ChaosFractureRadiusCm = FMath::Max(
		FMath::Max(CoreSpec.explosive.barricadeBreachRadiusCm, CoreSpec.explosive.barbedWireClearRadiusCm),
		FMath::Max(CoreSpec.explosive.lethalBlastRadiusCm, bIsShapedCharge ? 280.0f : 320.0f));

	if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
	{
		FP54ExplosiveDestructionRequest DestructionReq;
		DestructionReq.EpicenterWorld = EpicenterCm;
		DestructionReq.YieldKgTNT = CoreSpec.explosive.yieldKgTNT;
		DestructionReq.FractureRadiusCm = bIsLinearBangalore
			? FMath::Max(ChaosFractureRadiusCm, 280.0f)
			: ChaosFractureRadiusCm;
		DestructionReq.bIsSubterranean960kgMine = (CoreSpec.explosive.yieldKgTNT >= 100.0f);
		DestructionMgr->TriggerExplosiveDestruction(DestructionReq);
	}
	else if (UNiagaraSystem* BlastVFX = WeaponData->DetonationVFX.LoadSynchronous())
	{
		// Fallback VFX when UP54DestructionAndVFXManager is absent (e.g., non-PIE preview world)
		if (bIsLinearBangalore)
		{
			const FVector Axis = LinearAxis.GetSafeNormal();
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, BlastVFX, EpicenterCm - Axis * 65.0f);
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, BlastVFX, EpicenterCm);
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, BlastVFX, EpicenterCm + Axis * 65.0f);
		}
		else
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, BlastVFX, EpicenterCm);
		}
	}

	// Evaluate radial damage, Chaos destruction impulses, lens mud splash & shockwave punch
	TArray<FOverlapResult> Overlaps;
	FCollisionObjectQueryParams BlastObjParams;
	BlastObjParams.AddObjectTypesToQuery(ECC_Pawn);
	BlastObjParams.AddObjectTypesToQuery(ECC_PhysicsBody);
	BlastObjParams.AddObjectTypesToQuery(ECC_WorldDynamic);
	BlastObjParams.AddObjectTypesToQuery(ECC_Destructible);

	if (World->OverlapMultiByObjectType(
		Overlaps,
		EpicenterCm,
		FQuat::Identity,
		BlastObjParams,
		FCollisionShape::MakeSphere(EvalRadiusCm)))
	{
		TSet<AActor*> ProcessedActors;
		AController* InstigatorCtrl = InstigatorPawn ? InstigatorPawn->GetController() : nullptr;

		for (const FOverlapResult& Ov : Overlaps)
		{
			AActor* Target = Ov.GetActor();
			if (!Target || ProcessedActors.Contains(Target))
			{
				continue;
			}
			ProcessedActors.Add(Target);

			if (UPrimitiveComponent* Prim = Ov.GetComponent())
			{
				if (Prim->IsSimulatingPhysics())
				{
					Prim->AddRadialImpulse(
						EpicenterCm,
						CoreSpec.explosive.injuryBlastRadiusCm,
						CoreSpec.explosive.yieldKgTNT * 1800.0f,
						ERadialImpulseFalloff::RIF_Linear,
						true);
				}
			}

			if (Target == DirectContactActor)
			{
				continue;
			}

			const p54::ExplosionEvaluation Eval = p54::BallisticsSolver::EvaluateExplosion(
				CoreSpec,
				{static_cast<float>(EpicenterCm.X), static_cast<float>(EpicenterCm.Y), static_cast<float>(EpicenterCm.Z)},
				{static_cast<float>(Target->GetActorLocation().X), static_cast<float>(Target->GetActorLocation().Y), static_cast<float>(Target->GetActorLocation().Z)},
				bIsIndoor);

			float FinalDamage = Eval.damage;
			// Bom Ba Cang SelfBlastSurvivalRequiresBraceOrRelease rule:
			// Bracing/releasing the 150 cm pole attenuates directional backblast so skilled players survive!
			if (bIsShapedCharge && Target == InstigatorPawn && bOperatorBracedOrReleased &&
				CoreSpec.explosive.selfBlastSurvivalRequiresBraceOrRelease)
			{
				FinalDamage = FMath::Min(FinalDamage * 0.25f, 45.0f);
			}

			if (AP54BodycamCharacter* BodycamChar = Cast<AP54BodycamCharacter>(Target))
			{
				BodycamChar->HandleNearbyExplosiveShockwave(
					EpicenterCm,
					FinalDamage,
					Eval.shockwavePunchDeg,
					Eval.triggerTinnitus ? Eval.tinnitusIntensity01 : 0.0f,
					Eval.triggerLensMudSplash);
			}
			else if (FinalDamage > 0.0f)
			{
				UGameplayStatics::ApplyDamage(
					Target,
					FinalDamage,
					InstigatorCtrl,
					this,
					UDamageType::StaticClass());
			}
		}
	}

	// Notify Hanoi 1946 / Hill A1 breachable walls & barbed wire entanglements
	const float BreachRadiusCm = FMath::Max(
		CoreSpec.explosive.barricadeBreachRadiusCm,
		bIsShapedCharge ? 240.0f : 180.0f);
	if (bIsLinearBangalore || bIsShapedCharge)
	{
		NotifyNearbyBreachableWalls(EpicenterCm, BreachRadiusCm);
	}

	OnExplosiveDetonated.Broadcast(
		EpicenterCm,
		CoreSpec.explosive.lethalBlastRadiusCm,
		CoreSpec.explosive.tinnitusTriggerRadiusCm,
		CoreSpec.explosive.yieldKgTNT);

	if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
	{
		Bus->BroadcastExplosiveDetonated(
			WeaponData->WeaponId,
			EpicenterCm,
			CoreSpec.explosive.lethalBlastRadiusCm,
			CoreSpec.explosive.tinnitusTriggerRadiusCm,
			CoreSpec.explosive.yieldKgTNT,
			WeaponData->LoudnessDb,
			InstigatorPawn);
	}
}

void AP54WeaponActor::NotifyNearbyBreachableWalls(const FVector& EpicenterCm, float BreachRadiusCm)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>();
	if (!SquadCoord)
	{
		return;
	}

	TArray<FOverlapResult> Overlaps;
	if (!World->OverlapMultiByChannel(
		Overlaps,
		EpicenterCm,
		FQuat::Identity,
		ECC_WorldStatic,
		FCollisionShape::MakeSphere(BreachRadiusCm)))
	{
		return;
	}

	TSet<FName> BreachedIds;
	for (const FOverlapResult& Ov : Overlaps)
	{
		AActor* Actor = Ov.GetActor();
		if (!Actor)
		{
			continue;
		}
		for (const FName& Tag : Actor->Tags)
		{
			const FString TagStr = Tag.ToString();
			if (TagStr.StartsWith(TEXT("NH_Breach_")) ||
				TagStr.StartsWith(TEXT("SH_Breach_")) ||
				TagStr.StartsWith(TEXT("SH2_Breach_")) ||
				TagStr.Equals(TEXT("ChaosBreachable")))
			{
				const FName WallId = TagStr.Equals(TEXT("ChaosBreachable")) ? Actor->GetFName() : Tag;
				if (!BreachedIds.Contains(WallId))
				{
					BreachedIds.Add(WallId);
					SquadCoord->NotifyWallBreached(WallId, Actor->GetActorLocation(), 125.0f);
				}
			}
		}
	}
}
