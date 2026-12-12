// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Character/P54BodycamCharacter.h"

#include "AI/P54SquadCoordinatorSubsystem.h"
#include "Animation/P54BodycamAnimInstance.h"
#include "Audio/P54AudioSubsystem.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Physics/P54DestructionAndVFXManager.h"
#include "Physics/P54PhysicsControlBridge.h"
#include "PhysicsControlComponent.h"
#include "Project54.h"
#include "Weapons/P54WeaponActor.h"

AP54BodycamCharacter::AP54BodycamCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// Locked spatial metrics capsule: Radius 34 cm, Half-Height 90 cm (180 cm standing)
	UCapsuleComponent* Cap = GetCapsuleComponent();
	Cap->InitCapsuleSize(kCapsuleRadiusCm, kStandingCapsuleHalfHeightCm);

	bUseControllerRotationYaw = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->bOrientRotationToMovement = false;
		MoveComp->MaxWalkSpeed = kStandingWalkSpeedCmPS;
		MoveComp->MaxWalkSpeedCrouched = kCrouchWalkSpeedCmPS;
		MoveComp->MaxStepHeight = 46.0f;  // Smooth seamless mounting of 45 cm trench firing steps
		MoveComp->SetWalkableFloorAngle(32.0f);
		MoveComp->NavAgentProps.bCanCrouch = true;
		MoveComp->SetCrouchedHalfHeight(kCrouchCapsuleHalfHeightCm);
	}

	// True First-Person Full-Body Mesh (NEVER floating FPS arms!)
	USkeletalMeshComponent* FullBodyMesh = GetMesh();
	FullBodyMesh->SetOwnerNoSee(false);
	FullBodyMesh->SetOnlyOwnerSee(false);
	FullBodyMesh->bCastDynamicShadow = true;
	FullBodyMesh->bCastHiddenShadow = false;
	FullBodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -kStandingCapsuleHalfHeightCm));
	FullBodyMesh->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));

	// Separate Head-Only Shadow Mesh: hidden from 1P camera, casts realistic helmet/head shadows
	ShadowOnlyHeadMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("ShadowOnlyHeadMesh"));
	ShadowOnlyHeadMesh->SetupAttachment(FullBodyMesh);
	ShadowOnlyHeadMesh->SetOwnerNoSee(true);
	ShadowOnlyHeadMesh->bCastHiddenShadow = true;
	ShadowOnlyHeadMesh->bCastDynamicShadow = true;
	ShadowOnlyHeadMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	// Spine_03 Chest-Harness SpringArm (BodycamHarnessSocket, 142cm stand / 105cm crouch / 38cm prone)
	BodycamSpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("BodycamSpringArm"));
	BodycamSpringArm->SetupAttachment(FullBodyMesh, HarnessSocketName);
	BodycamSpringArm->TargetArmLength = 0.0f;
	BodycamSpringArm->bDoCollisionTest = false;
	BodycamSpringArm->bUsePawnControlRotation = false;
	BodycamSpringArm->bEnableCameraLag = true;
	BodycamSpringArm->CameraLagSpeed = p54::kBaseCameraLagSpeed;          // 16.0f
	BodycamSpringArm->CameraLagMaxDistance = p54::kBaseCameraLagMaxDistanceCm;  // 8.0f cm
	BodycamSpringArm->bEnableCameraRotationLag = true;
	BodycamSpringArm->CameraRotationLagSpeed = p54::kBaseCameraRotationLagSpeed;  // 14.0f

	// 1954 Combat-Correspondent Raw Lens Camera attached to harness SpringArm
	BodycamCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("BodycamCamera"));
	BodycamCamera->SetupAttachment(BodycamSpringArm, USpringArmComponent::SocketName);
	BodycamCamera->bUsePawnControlRotation = false;
	BodycamCamera->SetFieldOfView(ComfortSettings.FieldOfViewDeg);

	// Weapon Pivot driven by Free-Aim Deadzone + 6-DOF Spring Recoil + Wall Pullback + Blind-Fire
	WeaponPivot = CreateDefaultSubobject<USceneComponent>(TEXT("WeaponPivot"));
	WeaponPivot->SetupAttachment(BodycamSpringArm);

	// UE5.5 PhysicsControl Component & Bridge for physical spine_03 / clavicle_r recoil & Chaos Ragdoll
	UpperBodyPhysicsControl = CreateDefaultSubobject<UPhysicsControlComponent>(TEXT("UpperBodyPhysicsControl"));
	UpperBodyPhysicsControl->SetupAttachment(FullBodyMesh);

	PhysicsControlBridge = CreateDefaultSubobject<UP54PhysicsControlBridge>(TEXT("PhysicsControlBridge"));

	// Canonical Material Parameter Collection path matching setup_bodycam_scene.py & bodycam-1954-raw-lens.hlsl
	BodycamOpticsMPC = TSoftObjectPtr<UMaterialParameterCollection>(
		FSoftObjectPath(TEXT("/Game/Project54/Materials/MPC_BodycamOptics.MPC_BodycamOptics")));

	WeaponActorClass = AP54WeaponActor::StaticClass();
}

void AP54BodycamCharacter::BeginPlay()
{
	Super::BeginPlay();

	HealthCore.Reset(100.0f, 2);
	ConfigureTrueFirstPersonRig();
	ConfigureBodycamUpperBodyControls();

	// Resolve and cache BodycamOpticsMPC once in BeginPlay (zero LoadSynchronous() inside Tick!)
	if (!BodycamOpticsMPC.IsNull())
	{
		CachedOpticsMPC = BodycamOpticsMPC.LoadSynchronous();
	}

	// Bind 4.5 m Clay_Mud / Sandbag_Wet lens splatter delegate from UP54DestructionAndVFXManager
	if (UWorld* World = GetWorld())
	{
		if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
		{
			DestructionMgr->OnLensMudSplashTriggered.AddUniqueDynamic(
				this, &AP54BodycamCharacter::HandleLensMudSplashTriggered);
		}
	}

	// Register Enhanced Input Mapping Context on local player controller
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* InputSys =
				ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (DefaultMappingContext)
			{
				InputSys->AddMappingContext(DefaultMappingContext, 0);
			}
		}
	}

	// Load data-driven penetration-matrix.json if asset not yet initialized
	if (!PenetrationMatrixData)
	{
		PenetrationMatrixData = NewObject<UP54PenetrationMatrixDataAsset>(this);
	}
	if (PenetrationMatrixData && !PenetrationMatrixData->IsMatrixLoaded())
	{
		FString MatrixErr;
		PenetrationMatrixData->ReloadFromJsonFile(PenetrationMatrixData->SourceJsonRelativePath, MatrixErr);
	}

	// Equip assigned weapon asset or dynamically load starting weapon from JSON (zero hardcoded stats!)
	if (ActiveWeaponData)
	{
		EquipWeaponDataAsset(ActiveWeaponData, ActiveWeaponData->MagCapacity, ActiveWeaponData->CarryReserveRounds);
	}
	else if (!DefaultStartingWeaponId.IsNone())
	{
		LoadAndEquipWeaponFromJson(DefaultWeaponsJsonPath, DefaultStartingWeaponId);
	}

	// Immediately push P0 Motion-Sickness & Ear-Safety comfort defaults to MPC_BodycamOptics + Audio + SpringArm
	ApplyComfortSettings(ComfortSettings);
}

void AP54BodycamCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
		{
			DestructionMgr->OnLensMudSplashTriggered.RemoveDynamic(
				this, &AP54BodycamCharacter::HandleLensMudSplashTriggered);
		}
	}

	Super::EndPlay(EndPlayReason);
}

void AP54BodycamCharacter::ConfigureBodycamUpperBodyControls()
{
	if (!PhysicsControlBridge)
	{
		PhysicsControlBridge = FindComponentByClass<UP54PhysicsControlBridge>();
	}
	if (PhysicsControlBridge && GetMesh())
	{
		PhysicsControlBridge->InitializePhysicsControls(GetMesh(), UpperBodyPhysicsControl);
	}
}

void AP54BodycamCharacter::HandleLensMudSplashTriggered(
	float MudSplashIntensity01,
	FVector SourceWorldLocation)
{
	const float ClampedSplash = FMath::Clamp(MudSplashIntensity01, 0.0f, 1.0f);
	if (ClampedSplash <= 0.0f)
	{
		return;
	}

	CurrentMudSplashAmount = FMath::Clamp(FMath::Max(CurrentMudSplashAmount, ClampedSplash), 0.0f, 1.0f);

	// Subtle directional camera flinch when nearby clay/sandbag impacts spray mud onto the lens
	const float DistCm = static_cast<float>(FVector::Dist(GetActorLocation(), SourceWorldLocation));
	if (DistCm <= UP54DestructionAndVFXManager::kLensMudTriggerRadiusCm && ClampedSplash >= 0.35f)
	{
		const FVector ToSource = (SourceWorldLocation - GetActorLocation()).GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
		const float SideSign = (FVector::DotProduct(ToSource, GetActorRightVector()) >= 0.0f) ? -1.0f : 1.0f;
		RecoilCore.ApplyExplosionShockwave(0.65f * ClampedSplash, SideSign * 0.45f * ClampedSplash);
	}
}

void AP54BodycamCharacter::ConfigureTrueFirstPersonRig()
{
	USkeletalMeshComponent* FullBodyMesh = GetMesh();
	if (!FullBodyMesh)
	{
		return;
	}

	FullBodyMesh->SetOwnerNoSee(false);
	FullBodyMesh->SetOnlyOwnerSee(false);

	if (ShadowOnlyHeadMesh)
	{
		ShadowOnlyHeadMesh->SetOwnerNoSee(true);
		ShadowOnlyHeadMesh->bCastHiddenShadow = true;
		if (FullBodyMesh->GetSkeletalMeshAsset() && !ShadowOnlyHeadMesh->GetSkeletalMeshAsset())
		{
			ShadowOnlyHeadMesh->SetSkeletalMeshAsset(FullBodyMesh->GetSkeletalMeshAsset());
		}
		ShadowOnlyHeadMesh->SetLeaderPoseComponent(FullBodyMesh);
	}

	// Hide head bone on owner's visible body mesh so bodycam never clips into teeth/eyeballs
	if (FullBodyMesh->GetBoneIndex(HeadBoneName) != INDEX_NONE)
	{
		FullBodyMesh->HideBoneByName(HeadBoneName, PBO_None);
	}

	// Attach SpringArm strictly to BodycamHarnessSocket (or spine_03 fallback)
	if (BodycamSpringArm)
	{
		const FName AttachName = FullBodyMesh->DoesSocketExist(HarnessSocketName)
			? HarnessSocketName
			: (FullBodyMesh->GetBoneIndex(HarnessFallbackBoneName) != INDEX_NONE ? HarnessFallbackBoneName : NAME_None);
		if (!AttachName.IsNone())
		{
			BodycamSpringArm->AttachToComponent(
				FullBodyMesh,
				FAttachmentTransformRules::SnapToTargetNotIncludingScale,
				AttachName);
		}
	}

	if (UP54BodycamAnimInstance* BodycamAnim = Cast<UP54BodycamAnimInstance>(FullBodyMesh->GetAnimInstance()))
	{
		BodycamAnim->ApplyTrueFPOwnerHeadVisibility(FullBodyMesh, ShadowOnlyHeadMesh);
		BodycamAnim->ConfigureTrueFPSpringArm(BodycamSpringArm);
	}
}

void AP54BodycamCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EIC)
	{
		return;
	}

	if (IA_Move)
	{
		EIC->BindAction(IA_Move, ETriggerEvent::Triggered, this, &AP54BodycamCharacter::OnMoveInput);
		EIC->BindAction(IA_Move, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnMoveInput);
	}
	if (IA_Look)
	{
		EIC->BindAction(IA_Look, ETriggerEvent::Triggered, this, &AP54BodycamCharacter::OnLookInput);
	}
	if (IA_Fire)
	{
		EIC->BindAction(IA_Fire, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnFirePressed);
		EIC->BindAction(IA_Fire, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnFireReleased);
	}
	if (IA_ADS)
	{
		EIC->BindAction(IA_ADS, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnADSPressed);
		EIC->BindAction(IA_ADS, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnADSReleased);
	}
	if (IA_LeanLeft)
	{
		EIC->BindAction(IA_LeanLeft, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnLeanLeftStarted);
		EIC->BindAction(IA_LeanLeft, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnLeanLeftCompleted);
	}
	if (IA_LeanRight)
	{
		EIC->BindAction(IA_LeanRight, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnLeanRightStarted);
		EIC->BindAction(IA_LeanRight, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnLeanRightCompleted);
	}
	if (IA_BlindFire)
	{
		EIC->BindAction(IA_BlindFire, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnBlindFireStarted);
		EIC->BindAction(IA_BlindFire, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnBlindFireCompleted);
	}
	if (IA_ReloadOrMagCheck)
	{
		EIC->BindAction(IA_ReloadOrMagCheck, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnReloadStarted);
		EIC->BindAction(IA_ReloadOrMagCheck, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnReloadCompleted);
	}
	if (IA_Bandage)
	{
		EIC->BindAction(IA_Bandage, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnBandageStarted);
		EIC->BindAction(IA_Bandage, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnBandageCompleted);
	}
	if (IA_ThrowGrenade)
	{
		EIC->BindAction(IA_ThrowGrenade, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnThrowGrenadeStarted);
		EIC->BindAction(IA_ThrowGrenade, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnThrowGrenadeCompleted);
	}
	if (IA_ToggleFireMode)
	{
		EIC->BindAction(IA_ToggleFireMode, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnToggleFireMode);
	}
	if (IA_Sprint)
	{
		EIC->BindAction(IA_Sprint, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnSprintStarted);
		EIC->BindAction(IA_Sprint, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnSprintCompleted);
	}
	if (IA_Crouch)
	{
		EIC->BindAction(IA_Crouch, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnCrouchToggle);
	}
	if (IA_Prone)
	{
		EIC->BindAction(IA_Prone, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnProneToggle);
	}
	if (IA_HoldBreath)
	{
		EIC->BindAction(IA_HoldBreath, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnHoldBreathStarted);
		EIC->BindAction(IA_HoldBreath, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnHoldBreathCompleted);
	}
	if (IA_WetRagCool)
	{
		EIC->BindAction(IA_WetRagCool, ETriggerEvent::Started, this, &AP54BodycamCharacter::OnWetRagCoolStarted);
		EIC->BindAction(IA_WetRagCool, ETriggerEvent::Completed, this, &AP54BodycamCharacter::OnWetRagCoolCompleted);
	}
}

void AP54BodycamCharacter::ApplyComfortSettings(const FP54ComfortSettings& NewSettings)
{
	ComfortSettings = NewSettings;
	ComfortSettings.CameraStabilityMode = FMath::Clamp(
		ComfortSettings.CameraStabilityMode,
		p54::kMinCameraStabilityMode,
		p54::kMaxCameraStabilityMode);
	ComfortSettings.FisheyeDistortionStrength = FMath::Clamp(ComfortSettings.FisheyeDistortionStrength, 0.0f, 1.0f);
	ComfortSettings.FieldOfViewDeg = FMath::Clamp(ComfortSettings.FieldOfViewDeg, 75.0f, 110.0f);
	ComfortSettings.FilmGrainIntensity = FMath::Clamp(ComfortSettings.FilmGrainIntensity, 0.0f, 0.22f);

	// 1. Apply Horizontal FOV immediately to BodycamCamera
	if (BodycamCamera)
	{
		BodycamCamera->SetFieldOfView(ComfortSettings.FieldOfViewDeg);
	}

	// 2. Scale BodycamSpringArm lag cleanly by CameraStabilityScale (16 / 14 base -> tighter on Comfort)
	if (BodycamSpringArm)
	{
		const p54::SpringArmLagProfile LagProfile =
			p54::ComputeSpringArmLagProfile(ComfortSettings.CameraStabilityMode);
		BodycamSpringArm->TargetArmLength = LagProfile.targetArmLengthCm;
		BodycamSpringArm->CameraLagSpeed = LagProfile.cameraLagSpeed;
		BodycamSpringArm->CameraLagMaxDistance = LagProfile.cameraLagMaxDistanceCm;
		BodycamSpringArm->CameraRotationLagSpeed = LagProfile.cameraRotationLagSpeed;
	}

	// 3. Push CameraStabilityScale into True-FP AnimInstance
	if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
	{
		if (UP54BodycamAnimInstance* BodycamAnim = Cast<UP54BodycamAnimInstance>(FullBodyMesh->GetAnimInstance()))
		{
			BodycamAnim->SetCameraStabilityScale(ComfortSettings.CameraStabilityMode);
		}
	}

	// 4. Wire P0 #4 TinnitusSafeFilter & P0 #5 DirectionalSubtitles immediately to Audio Subsystem
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->SetTinnitusSafeFilter(ComfortSettings.bTinnitusSafeFilter);
				AudioSys->SetSubtitleDisplayMode(
					static_cast<EP54SubtitleDisplayMode>(static_cast<uint8>(ComfortSettings.DirectionalSubtitles)));
			}
		}
	}

	// 5. Wire P0 #2 FisheyeDistortionStrength + ChromaticAberration + Overlay + Grain to MPC_BodycamOptics
	const p54::DiegeticVitalsOutput CurrentVitals = HealthCore.GetVitals();
	PushOpticsParametersToMPC(CurrentVitals.desaturation, CurrentVitals.vignetteAlpha);

	OnComfortSettingsChanged.Broadcast(ComfortSettings);
}

void AP54BodycamCharacter::PushOpticsParametersToMPC(float WoundDesaturation, float DiegeticVignetteAlpha)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Strictly use cached MPC resolved once in BeginPlay() (zero per-frame synchronous disk loads!)
	UMaterialParameterCollection* MPC = CachedOpticsMPC.Get();
	if (!MPC)
	{
		MPC = BodycamOpticsMPC.Get();
		CachedOpticsMPC = MPC;
	}
	if (!MPC)
	{
		return;
	}

	const float ClampedWound = FMath::Clamp(WoundDesaturation, 0.0f, 0.35f);
	const float BaseVignette = FMath::Lerp(0.24f, 0.42f, ComfortSettings.FisheyeDistortionStrength);
	const float CombinedVignette = FMath::Clamp(BaseVignette + DiegeticVignetteAlpha * 0.35f, 0.20f, 0.55f);

	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("DistortionStrength")), ComfortSettings.FisheyeDistortionStrength);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("ChromaticAberrationScale")), ComfortSettings.bChromaticAberrationEnabled ? 1.0f : 0.0f);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("GrainIntensity")), ComfortSettings.FilmGrainIntensity);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("VignetteStrength")), CombinedVignette);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("MudSplashAmount")), FMath::Clamp(CurrentMudSplashAmount, 0.0f, 1.0f));
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("WoundDesaturation")), ClampedWound);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("CameraStabilityScale")), ComfortSettings.CameraStabilityMode);
	UKismetMaterialLibrary::SetScalarParameterValue(
		World, MPC, FName(TEXT("OverlayMode")),
		static_cast<float>(static_cast<uint8>(ComfortSettings.CameraOverlayMode)));
}

void AP54BodycamCharacter::EquipWeaponDataAsset(
	UP54WeaponDataAsset* WeaponAsset,
	int32 InitialMagAmmo,
	int32 InitialReserveAmmo)
{
	if (!WeaponAsset)
	{
		return;
	}

	ActiveWeaponData = WeaponAsset;
	const p54::WeaponSpec CoreSpec = WeaponAsset->ToCoreWeaponSpec();

	FreeAimCore.ConfigureFromWeapon(CoreSpec);
	RecoilCore.ConfigureFromWeapon(CoreSpec);
	WeaponFSMCore.EquipWeapon(CoreSpec, InitialMagAmmo, InitialReserveAmmo);

	UWorld* World = GetWorld();
	if (World)
	{
		if (!ActiveWeaponActor)
		{
			UClass* SpawnClass = WeaponActorClass ? WeaponActorClass.Get() : AP54WeaponActor::StaticClass();
			FActorSpawnParameters SpawnParams;
			SpawnParams.Owner = this;
			SpawnParams.Instigator = this;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ActiveWeaponActor = World->SpawnActor<AP54WeaponActor>(SpawnClass, GetActorTransform(), SpawnParams);
		}

		if (ActiveWeaponActor)
		{
			ActiveWeaponActor->InitializeWeapon(ActiveWeaponData, PenetrationMatrixData);

			// Emplaced 37mm M1939 remains world-anchored; infantry firearms attach to WeaponPivot
			if (!ActiveWeaponData->bIsEmplaced && WeaponPivot)
			{
				ActiveWeaponActor->AttachToComponent(
					WeaponPivot,
					FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			}

			// Bind GripSocket_L / GripSocket_R / RearSightSocket into True-FP ControlRig AnimInstance
			if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
			{
				if (UP54BodycamAnimInstance* BodycamAnim = Cast<UP54BodycamAnimInstance>(FullBodyMesh->GetAnimInstance()))
				{
					BodycamAnim->BindWeaponMeshForIK(ActiveWeaponActor->GetWeaponMesh());
				}
			}
		}
	}
}

bool AP54BodycamCharacter::LoadAndEquipWeaponFromJson(
	const FString& RelativeOrAbsJsonPath,
	FName TargetWeaponId)
{
	UP54WeaponDataAsset* LoadedAsset = NewObject<UP54WeaponDataAsset>(this);
	FString Err;
	if (!LoadedAsset->LoadWeaponFromJsonFile(RelativeOrAbsJsonPath, TargetWeaponId, Err))
	{
		UE_LOG(LogProject54, Error, TEXT("LoadAndEquipWeaponFromJson failed (%s): %s"), *TargetWeaponId.ToString(), *Err);
		return false;
	}

	EquipWeaponDataAsset(LoadedAsset, LoadedAsset->MagCapacity, LoadedAsset->CarryReserveRounds);
	return true;
}

void AP54BodycamCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	const float DownwardImpactSpeed = FMath::Max(0.0f, static_cast<float>(-GetVelocity().Z));
	if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
	{
		if (UP54BodycamAnimInstance* BodycamAnim = Cast<UP54BodycamAnimInstance>(FullBodyMesh->GetAnimInstance()))
		{
			BodycamAnim->NotifyLandingImpact(DownwardImpactSpeed);
		}
	}
}

void AP54BodycamCharacter::SetCharacterStance(EP54CharacterStance NewStance)
{
	if (bRagdollActive || CurrentStance == NewStance)
	{
		return;
	}

	// Emplaced 37mm autocannon operates standing/braced at carriage
	if (ActiveWeaponData && ActiveWeaponData->bIsEmplaced && NewStance == EP54CharacterStance::Prone)
	{
		return;
	}

	CurrentStance = NewStance;
	if (CurrentStance == EP54CharacterStance::Prone)
	{
		PendingWeaponInput.sprintHeld = false;
		bBlindFireHeld = false;
	}
}

void AP54BodycamCharacter::UpdateMovementSpeedAndCapsule(float DeltaTime)
{
	float TargetCapsuleHalfHeight = kStandingCapsuleHalfHeightCm;
	float TargetCameraHeight = kStandingHarnessZCm;
	float BaseMoveSpeed = kStandingWalkSpeedCmPS;

	if (CurrentStance == EP54CharacterStance::Prone)
	{
		// 38 cm Prone Crawl with FULL 360-degree omnidirectional crawl velocity!
		TargetCapsuleHalfHeight = kProneCapsuleHalfHeightCm;
		TargetCameraHeight = kProneHarnessZCm;
		BaseMoveSpeed = kProne360CrawlSpeedCmPS;
	}
	else if (CurrentStance == EP54CharacterStance::Crouch)
	{
		TargetCapsuleHalfHeight = kCrouchCapsuleHalfHeightCm;
		TargetCameraHeight = kCrouchHarnessZCm;
		BaseMoveSpeed = kCrouchWalkSpeedCmPS;
	}
	else
	{
		TargetCapsuleHalfHeight = kStandingCapsuleHalfHeightCm;
		TargetCameraHeight = FMath::Lerp(kStandingHarnessZCm, kStandingADSEyeZCm, WeaponFSMCore.GetADSAlpha());
		const bool bCanSprint =
			PendingWeaponInput.sprintHeld &&
			!HealthCore.GetVitals().isExhausted &&
			(WeaponFSMCore.GetADSAlpha() < 0.1f) &&
			(LastMoveForwardInput > 0.25f);
		BaseMoveSpeed = bCanSprint ? kSprintSpeedCmPS : kStandingWalkSpeedCmPS;
	}

	// Emplaced 37mm gunner stays anchored to gun carriage until dismounted
	if (ActiveWeaponData && ActiveWeaponData->bIsEmplaced)
	{
		BaseMoveSpeed = 0.0f;
	}

	if (WeaponFSMCore.GetADSAlpha() > 0.35f)
	{
		BaseMoveSpeed *= 0.70f;
	}
	if (bIsInMudZone)
	{
		BaseMoveSpeed *= 0.78f;
	}

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->MaxWalkSpeed = BaseMoveSpeed;
	}

	const float StanceInterpAlpha = 1.0f - FMath::Exp(-10.0f * DeltaTime);
	SmoothedCapsuleHalfHeightCm = FMath::Lerp(SmoothedCapsuleHalfHeightCm, TargetCapsuleHalfHeight, StanceInterpAlpha);
	SmoothedCameraHeightCm = FMath::Lerp(SmoothedCameraHeightCm, TargetCameraHeight, StanceInterpAlpha);

	if (UCapsuleComponent* Cap = GetCapsuleComponent())
	{
		Cap->SetCapsuleHalfHeight(SmoothedCapsuleHalfHeightCm, false);
	}
	if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
	{
		FullBodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -SmoothedCapsuleHalfHeightCm));
	}
}

void AP54BodycamCharacter::UpdateWallObstructionProbe(float& OutDistanceCm, bool& OutEmbrasureClear) const
{
	OutDistanceCm = -1.0f;
	OutEmbrasureClear = false;

	UWorld* World = GetWorld();
	if (!World || !ActiveWeaponData || ActiveWeaponData->bIsEmplaced || ActiveWeaponData->ObstructionPullbackCm <= 1.0f)
	{
		return;
	}

	const FVector ChestStart = BodycamCamera ? BodycamCamera->GetComponentLocation() : GetActorLocation() + FVector(0.0f, 0.0f, 52.0f);
	const FVector Forward = BodycamCamera ? BodycamCamera->GetForwardVector() : GetActorForwardVector();
	const float MaxPullback = ActiveWeaponData->ObstructionPullbackCm;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(P54WallObstructionProbe), false, this);
	if (ActiveWeaponActor)
	{
		Params.AddIgnoredActor(ActiveWeaponActor);
	}

	// Embrasure Assist: if thin center ray clears bunker firing slit >= 120 cm, shrink sweep radius to 2.0 cm
	FHitResult CenterRayHit;
	const bool bCenterBlocked = World->LineTraceSingleByChannel(
		CenterRayHit,
		ChestStart,
		ChestStart + Forward * kEmbrasureMinClearanceCm,
		ECC_GameTraceChannel2,
		Params);
	OutEmbrasureClear = !bCenterBlocked;

	const float SweepRadius = OutEmbrasureClear ? kEmbrasureSweepRadiusCm : kWallSweepRadiusCm;
	FHitResult SweepHit;
	if (World->SweepSingleByChannel(
		SweepHit,
		ChestStart,
		ChestStart + Forward * MaxPullback,
		FQuat::Identity,
		ECC_GameTraceChannel2,
		FCollisionShape::MakeSphere(SweepRadius),
		Params))
	{
		OutDistanceCm = SweepHit.Distance;
	}
}

float AP54BodycamCharacter::ComputeSafeLeanAlpha(float DesiredAlpha) const
{
	if (FMath::IsNearlyZero(DesiredAlpha) || CurrentStance == EP54CharacterStance::Prone)
	{
		return 0.0f;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return DesiredAlpha;
	}

	const FVector Origin = GetActorLocation() + FVector(0.0f, 0.0f, SmoothedCameraHeightCm - SmoothedCapsuleHalfHeightCm);
	const FVector RightDir = GetActorRightVector();
	const float Sign = FMath::Sign(DesiredAlpha);
	const float DesiredDistCm = FMath::Abs(DesiredAlpha) * kLeanMaxLateralOffsetCm;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(P54LeanWallSweep), false, this);
	if (ActiveWeaponActor)
	{
		Params.AddIgnoredActor(ActiveWeaponActor);
	}

	FHitResult Hit;
	if (World->SweepSingleByChannel(
		Hit,
		Origin,
		Origin + RightDir * (Sign * DesiredDistCm),
		FQuat::Identity,
		ECC_GameTraceChannel2,
		FCollisionShape::MakeSphere(kLeanSweepRadiusCm),
		Params))
	{
		const float SafeDist = FMath::Max(0.0f, Hit.Distance - 3.0f);
		return Sign * FMath::Clamp(SafeDist / kLeanMaxLateralOffsetCm, 0.0f, 1.0f);
	}

	return DesiredAlpha;
}

void AP54BodycamCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (bRagdollActive || DeltaTime <= 0.0f)
	{
		return;
	}

	UWorld* World = GetWorld();

	// 1. Sample 6-ray enclosure factor for indoor slapback & wall High-Ready vs Low-Ready
	float IsIndoor01 = 0.0f;
	if (World)
	{
		if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
		{
			const FVector ListenerPos = BodycamCamera ? BodycamCamera->GetComponentLocation() : GetActorLocation();
			IsIndoor01 = Bus->SampleIsIndoorFactor(ListenerPos, DeltaTime);
		}
	}
	const bool bIsIndoor = (IsIndoor01 >= 0.5f);

	// 2. Smooth capsule & 360-degree stance speed (including 38 cm Prone Crawl)
	UpdateMovementSpeedAndCapsule(DeltaTime);

	// 3. Smooth wall-swept Q/E Leaning and Parapet Blind-Fire
	DesiredLeanDirection = (bLeanRightHeld ? 1.0f : 0.0f) - (bLeanLeftHeld ? 1.0f : 0.0f);
	const float SafeLeanTarget = ComputeSafeLeanAlpha(DesiredLeanDirection);
	CurrentLeanAlpha = FMath::FInterpTo(CurrentLeanAlpha, SafeLeanTarget, DeltaTime, 9.5f);

	const bool bAllowBlindFire =
		bBlindFireHeld &&
		(CurrentStance != EP54CharacterStance::Prone) &&
		(!ActiveWeaponData || !ActiveWeaponData->bIsEmplaced);
	BlindFireAlpha = FMath::FInterpTo(BlindFireAlpha, bAllowBlindFire ? 1.0f : 0.0f, DeltaTime, 8.5f);

	// 4. Advance HealthSuppression vitals (Bleeding, Bandage regen, Stamina, Suppression)
	p54::HealthTickInput HealthIn;
	HealthIn.isSprinting = (WeaponFSMCore.GetState() == p54::WeaponState::SprintingLowReady);
	HealthIn.isInMud = bIsInMudZone;
	HealthIn.isHoldingBreath = bHoldingBreath && (WeaponFSMCore.GetADSAlpha() > 0.5f);
	HealthIn.isMoving = GetVelocity().Size2D() > 15.0f;
	HealthIn.isAI = !IsPlayerControlled();

	const p54::DiegeticVitalsOutput Vitals = HealthCore.Tick(DeltaTime, HealthIn);
	if (!Vitals.isAlive)
	{
		EnterChaosRagdoll(GetActorLocation(), FVector::ZeroVector, FName(TEXT("spine_03")));
		return;
	}

	// 5. Probe wall obstruction & advance 12-state Zero-Soft-Lock WeaponStateMachine
	float WallDistCm = -1.0f;
	bool bEmbrasureClear = false;
	UpdateWallObstructionProbe(WallDistCm, bEmbrasureClear);

	PendingWeaponInput.isIndoor = bIsIndoor;
	PendingWeaponInput.wallObstructionDistanceCm = WallDistCm;
	PendingWeaponInput.embrasureClear = bEmbrasureClear;
	PendingWeaponInput.canBandage = Vitals.canBandage;
	PendingWeaponInput.movingForward = (LastMoveForwardInput > 0.25f);
	if (BlindFireAlpha > 0.15f)
	{
		PendingWeaponInput.adsHeld = false;  // Blind-Fire disables iron-sight ADS
	}

	const p54::WeaponTickEvents WeaponEv = WeaponFSMCore.Tick(PendingWeaponInput, DeltaTime);

	// Reset one-shot rising-edge triggers
	PendingWeaponInput.firePressed = false;
	PendingWeaponInput.throwGrenadePressed = false;
	PendingWeaponInput.toggleFireModePressed = false;
	PendingWeaponInput.swapWeaponRequested = false;
	PendingWeaponInput.triggerStun = false;

	// 6. Step Emplaced 37mm M1939 carriage handwheels & barrel cooling if operating AA gun
	if (ActiveWeaponActor && ActiveWeaponData && ActiveWeaponData->bIsEmplaced)
	{
		ActiveWeaponActor->StepEmplacedAutocannon(
			PendingTurretTraverseInput,
			PendingTurretElevationInput,
			bWetRagCoolingHeld,
			DeltaTime);
		PendingTurretTraverseInput = 0.0f;
		PendingTurretElevationInput = 0.0f;

		// Soaked-rag barrel cooling mists steam droplets gently across lens edge
		if (ActiveWeaponActor->GetAutocannonState().bWetRagCoolingActive)
		{
			CurrentMudSplashAmount = FMath::Clamp(CurrentMudSplashAmount + 0.25f * DeltaTime, 0.0f, 0.55f);
		}
	}

	// 7. Process deterministic WeaponStateMachine events -> 3D Muzzle Ballistics, Recoil, PhysicsControl & Audio
	bool bFiredLiveRoundThisTick = false;
	if (WeaponEv.weaponFired && ActiveWeaponActor)
	{
		if (ActiveWeaponActor->FireLiveRound(this, bIsIndoor, 0))
		{
			bFiredLiveRoundThisTick = true;

			p54::RecoilFireContext FireCtx;
			FireCtx.stance = ToCoreStance(CurrentStance);
			FireCtx.adsAlpha = WeaponFSMCore.GetADSAlpha();
			FireCtx.isMoving = HealthIn.isMoving;
			FireCtx.isBipodDeployed = (ActiveWeaponData && ActiveWeaponData->bBipodSupported && CurrentStance == EP54CharacterStance::Prone);
			FireCtx.suppression01 = Vitals.suppression01;
			RecoilCore.ApplyFireImpulse(FireCtx);

			// Compute PhysicsControl angular recoil impulse for spine_03, clavicle_r, upperarm_r
			if (ActiveWeaponData)
			{
				const float YawKickDeg = FMath::FRandRange(
					ActiveWeaponData->RecoilProfile.YawKickMinDeg,
					ActiveWeaponData->RecoilProfile.YawKickMaxDeg);
				const float RollSnapDeg = FMath::FRandRange(
					ActiveWeaponData->RecoilProfile.RollSnapMinDeg,
					ActiveWeaponData->RecoilProfile.RollSnapMaxDeg);
				const float Fatigue01 = FMath::Clamp(1.0f - (Vitals.stamina * 0.01f), 0.0f, 1.0f);

				p54::SpineRecoilImpulseInput PhysIn;
				PhysIn.kickBackCm = ActiveWeaponData->RecoilProfile.KickBackCm;
				PhysIn.pitchKickDeg = ActiveWeaponData->RecoilProfile.PitchKickDeg;
				PhysIn.yawKickDeg = YawKickDeg;
				PhysIn.rollSnapDeg = RollSnapDeg;
				PhysIn.weaponWeightKg = ActiveWeaponData->WeaponWeightKg;
				PhysIn.stance = FireCtx.stance;
				PhysIn.adsAlpha = FireCtx.adsAlpha;
				PhysIn.fatigue01 = Fatigue01;
				const p54::SpineRecoilImpulseOutput PhysOut = p54::ComputeSpineRecoilImpulse(PhysIn);

				LastRecoilPhysicsEvent = FP54RecoilPhysicsEvent{};
				LastRecoilPhysicsEvent.KickBackCm = ActiveWeaponData->RecoilProfile.KickBackCm;
				LastRecoilPhysicsEvent.PitchKickDeg = ActiveWeaponData->RecoilProfile.PitchKickDeg;
				LastRecoilPhysicsEvent.YawKickDeg = YawKickDeg;
				LastRecoilPhysicsEvent.RollSnapDeg = RollSnapDeg;
				LastRecoilPhysicsEvent.WeaponWeightKg = ActiveWeaponData->WeaponWeightKg;
				LastRecoilPhysicsEvent.StanceIndex = static_cast<uint8>(CurrentStance);
				LastRecoilPhysicsEvent.ADSAlpha = FireCtx.adsAlpha;
				LastRecoilPhysicsEvent.Fatigue01 = Fatigue01;
				bHasPendingRecoilPhysicsEvent = true;

				OnApplyUpperBodyRecoilImpulse(
					FVector(PhysOut.spine03AngularImpulseDegPerSec.x, PhysOut.spine03AngularImpulseDegPerSec.y, PhysOut.spine03AngularImpulseDegPerSec.z),
					FVector(PhysOut.clavicleRAngularImpulseDegPerSec.x, PhysOut.clavicleRAngularImpulseDegPerSec.y, PhysOut.clavicleRAngularImpulseDegPerSec.z),
					FVector(PhysOut.upperArmRAngularImpulseDegPerSec.x, PhysOut.upperArmRAngularImpulseDegPerSec.y, PhysOut.upperArmRAngularImpulseDegPerSec.z));

				const FTransform MuzzleXf = ActiveWeaponActor->GetMuzzleTransform();
				OnWeaponFired.Broadcast(
					ActiveWeaponData->WeaponId,
					MuzzleXf.GetLocation(),
					MuzzleXf.GetUnitAxis(EAxis::X),
					ActiveWeaponData->LoudnessDb,
					bIsIndoor);
			}
		}
	}

	if (WeaponEv.ordnanceDeployed && ActiveWeaponActor && ActiveWeaponData)
	{
		const FVector Origin = BodycamCamera ? BodycamCamera->GetComponentLocation() : GetActorLocation();
		const FVector Dir = BodycamCamera ? BodycamCamera->GetForwardVector() : GetActorForwardVector();
		if (ActiveWeaponData->WeaponCategory == EP54WeaponCategory::AntiArmorLungeMine)
		{
			// Holding crouch/brace or releasing on contact protects the sapper from fatal backblast
			const bool bBraced = (CurrentStance != EP54CharacterStance::Standing) || !PendingWeaponInput.sprintHeld;
			ActiveWeaponActor->ExecuteBomBaCangThrust(this, Origin, Dir, bBraced, bIsIndoor);
		}
		else if (ActiveWeaponData->WeaponCategory == EP54WeaponCategory::BreachingCharge)
		{
			ActiveWeaponActor->DeployBangaloreTorpedo(this, GetActorLocation() + Dir * 60.0f, Dir, bIsIndoor);
		}
	}

	if (WeaponEv.dryFired && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerDryFire();
	}
	if (WeaponEv.boltCycleStarted && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerBoltCycleStart();
	}
	if (WeaponEv.boltCycleCompleted && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerBoltCycleComplete();
	}
	if (WeaponEv.reloadStarted && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerReloadStart(WeaponFSMCore.IsEmptyReloadActive());
	}
	if (WeaponEv.openBoltCockedLoud && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerOpenBoltCockLoud(this);
	}
	if (WeaponEv.magCheckStarted && ActiveWeaponActor)
	{
		ActiveWeaponActor->TriggerDiegeticAmmoCheck(WeaponEv.magCheckReadout);
		OnDiegeticAmmoChecked.Broadcast(
			ActiveWeaponData ? ActiveWeaponData->WeaponId : NAME_None,
			WeaponEv.magCheckReadout.isExactCount,
			WeaponEv.magCheckReadout.isExactCount
				? WeaponEv.magCheckReadout.exactRounds
				: static_cast<int32>(WeaponEv.magCheckReadout.tier));
	}
	if (WeaponEv.bandageCompleted)
	{
		HealthCore.CompleteBandage();
	}
	if ((WeaponEv.grenadeReleased || WeaponEv.grenadeDroppedAtFeet) && ActiveWeaponActor)
	{
		const FVector Origin = BodycamCamera ? BodycamCamera->GetComponentLocation() : GetActorLocation();
		const FVector Dir = BodycamCamera ? BodycamCamera->GetForwardVector() : GetActorForwardVector();
		const bool bUnderhand = WeaponEv.grenadeDroppedAtFeet ||
			(WeaponFSMCore.GetActiveFireMode() == p54::FireMode::ThrownUnderhand);
		ActiveWeaponActor->LaunchThrownExplosive(
			this,
			Origin + Dir * 25.0f,
			WeaponEv.grenadeDroppedAtFeet ? FVector(0.0f, 0.0f, -1.0f) : Dir,
			WeaponEv.grenadeCookedSec,
			bUnderhand,
			bIsIndoor);
	}

	// 8. Advance Free-Aim Deadzone Controller & forward torso overflow to Controller Yaw/Pitch
	PendingFreeAimInput.adsAlpha = WeaponFSMCore.GetADSAlpha();
	const p54::FreeAimOutput FreeAimOut = FreeAimCore.Tick(PendingFreeAimInput, DeltaTime);
	PendingFreeAimInput.lookDeltaYawDeg = 0.0f;
	PendingFreeAimInput.lookDeltaPitchDeg = 0.0f;

	if (!FMath::IsNearlyZero(FreeAimOut.appliedTorsoTurnDeg.x))
	{
		AddControllerYawInput(FreeAimOut.appliedTorsoTurnDeg.x);
	}
	if (!FMath::IsNearlyZero(FreeAimOut.appliedTorsoTurnDeg.y))
	{
		AddControllerPitchInput(-FreeAimOut.appliedTorsoTurnDeg.y);
	}

	// 9. Advance 2nd-Order 6-DOF Spring Recoil & Comfort-Scaled Perlin Camera Bob
	p54::LocomotionCameraInput LocoIn;
	LocoIn.speedCmPerSec = static_cast<float>(GetVelocity().Size2D());
	LocoIn.maxSprintSpeedCmPerSec = kSprintSpeedCmPS;
	LocoIn.heartRateBPM = Vitals.heartRateBPM;
	LocoIn.suppression01 = Vitals.suppression01;
	LocoIn.stamina01 = Vitals.stamina * 0.01f;
	LocoIn.adsAlpha = WeaponFSMCore.GetADSAlpha();
	LocoIn.leanAlpha = CurrentLeanAlpha;
	LocoIn.cameraStabilityMode = ComfortSettings.CameraStabilityMode;
	LocoIn.isHoldingBreath = HealthIn.isHoldingBreath;

	const p54::SpringRecoilOutput RecoilOut = RecoilCore.Tick(DeltaTime, LocoIn);

	// 10. Apply True-FP Bodycam camera, weapon recoil/deadzone/wall-fold/blind-fire pose & MPC optics
	UpdateBodycamCameraAndWeaponPose(DeltaTime, FreeAimOut, RecoilOut);

	// Monsoon rain washes lens mud splatter back to subtle 0.0 over ~12 seconds
	if (CurrentMudSplashAmount > 0.001f)
	{
		CurrentMudSplashAmount = FMath::Max(0.0f, CurrentMudSplashAmount * FMath::Exp(-DeltaTime / 5.5f));
	}
	PushOpticsParametersToMPC(Vitals.desaturation, Vitals.vignetteAlpha);

	// 11. Update Spatial Audio diegetic vitals (breath / heartbeat / low-health snapshot)
	if (World)
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->UpdateDiegeticVitals(Vitals.healthPct, Vitals.stamina, Vitals.suppression01);
			}
		}
	}

	// 12. Populate thread-safe AnimSnapshot and push to UP54BodycamAnimInstance + AI Squad Coordinator
	AnimSnapshot.SmoothedWeaponAimDeg = FVector2D(FreeAimOut.smoothedWeaponAimDeg.x, FreeAimOut.smoothedWeaponAimDeg.y);
	AnimSnapshot.WeaponRecoilLocationCm = FVector(
		RecoilOut.weaponLocationOffsetCm.x,
		RecoilOut.weaponLocationOffsetCm.y,
		RecoilOut.weaponLocationOffsetCm.z);
	AnimSnapshot.WeaponRecoilRotationDeg = FRotator(
		RecoilOut.weaponRotationOffsetDeg.pitch,
		RecoilOut.weaponRotationOffsetDeg.yaw,
		RecoilOut.weaponRotationOffsetDeg.roll);
	AnimSnapshot.ADSAlpha = WeaponFSMCore.GetADSAlpha();
	AnimSnapshot.LeanAlpha = CurrentLeanAlpha;
	AnimSnapshot.BlindFireAlpha = BlindFireAlpha;
	AnimSnapshot.WallCompressionAlpha = WeaponFSMCore.GetCompressionAlpha();
	AnimSnapshot.WallReadyPose = static_cast<uint8>(WeaponFSMCore.GetWallReadyPose());
	AnimSnapshot.WeaponState = static_cast<uint8>(WeaponFSMCore.GetState());
	AnimSnapshot.Stance = CurrentStance;
	AnimSnapshot.CorditeSmokeDensity = RecoilOut.corditeSmokeDensity;
	AnimSnapshot.DiegeticDesaturation = Vitals.desaturation;
	AnimSnapshot.DiegeticVignetteAlpha = Vitals.vignetteAlpha;
	AnimSnapshot.HeartRateBPM = Vitals.heartRateBPM;

	const FVector Vel = GetVelocity();
	AnimSnapshot.LocalPlanarVelocityCmPerSec = FVector2D(
		FVector::DotProduct(Vel, GetActorForwardVector()),
		FVector::DotProduct(Vel, GetActorRightVector()));

	SyncToAnimInstanceAndSquadAI(FreeAimOut, Vitals, bFiredLiveRoundThisTick);
}

void AP54BodycamCharacter::UpdateBodycamCameraAndWeaponPose(
	float DeltaTime,
	const p54::FreeAimOutput& FreeAimOut,
	const p54::SpringRecoilOutput& RecoilOut)
{
	(void)DeltaTime;

	// Camera offset relative to spine_03 harness anchor (includes Lean lateral shift & Comfort-scaled Perlin bob)
	const float BaseRightCm = FMath::Lerp(8.0f, 0.0f, WeaponFSMCore.GetADSAlpha());
	const float LeanRightCm = CurrentLeanAlpha * kLeanMaxLateralOffsetCm;

	if (BodycamCamera)
	{
		const FVector CamRelLoc(
			RecoilOut.cameraBobOffsetCm.x,
			BaseRightCm + LeanRightCm + RecoilOut.cameraBobOffsetCm.y,
			RecoilOut.cameraBobOffsetCm.z);

		const float ControlPitch = FRotator::NormalizeAxis(GetControlRotation().Pitch);
		const FRotator CamRelRot(
			ControlPitch + RecoilOut.cameraRotationOffsetDeg.pitch,
			RecoilOut.cameraRotationOffsetDeg.yaw,
			RecoilOut.cameraRotationOffsetDeg.roll);

		BodycamCamera->SetRelativeLocationAndRotation(CamRelLoc, CamRelRot);
	}

	// 3D Weapon Pivot: 100% physical recoil (never reduced by ComfortScale), Free-Aim Deadzone,
	// Wall-Obstruction High/Low-Ready folding, and Parapet Blind-Fire elevation!
	if (WeaponPivot && (!ActiveWeaponData || !ActiveWeaponData->bIsEmplaced))
	{
		const float WallAlpha = WeaponFSMCore.GetCompressionAlpha();
		const p54::WallReadyPose ReadyPose = WeaponFSMCore.GetWallReadyPose();

		float WallPitchDeg = 0.0f;
		float WallBackCm = WallAlpha * 24.0f;
		if (ReadyPose == p54::WallReadyPose::HighReady || ReadyPose == p54::WallReadyPose::WallCompressed)
		{
			WallPitchDeg = WallAlpha * 48.0f;
		}
		else if (ReadyPose == p54::WallReadyPose::LowReady)
		{
			WallPitchDeg = -WallAlpha * 42.0f;
		}

		// Parapet Blind-Fire: raise barrel +32 cm over 110 cm sandbags or extend around corner while head stays protected
		const FVector BlindFireOffset(
			BlindFireAlpha * 16.0f,
			BlindFireAlpha * CurrentLeanAlpha * kBlindFireLateralExtendCm,
			BlindFireAlpha * (FMath::IsNearlyZero(CurrentLeanAlpha) ? kBlindFireVerticalRaiseCm : 8.0f));

		const FVector HipBaseOffset(30.0f, 11.0f, -10.0f);
		const FVector ADSBaseOffset(22.0f, 0.0f, -3.0f);
		const FVector StanceBase = FMath::Lerp(HipBaseOffset, ADSBaseOffset, WeaponFSMCore.GetADSAlpha());

		const FVector WeaponLoc =
			StanceBase +
			BlindFireOffset +
			FVector(
				RecoilOut.weaponLocationOffsetCm.x - WallBackCm,
				RecoilOut.weaponLocationOffsetCm.y + LeanRightCm,
				RecoilOut.weaponLocationOffsetCm.z);

		const float ControlPitch = FRotator::NormalizeAxis(GetControlRotation().Pitch);
		const FRotator WeaponRot(
			ControlPitch + FreeAimOut.smoothedWeaponAimDeg.y + RecoilOut.weaponRotationOffsetDeg.pitch + WallPitchDeg,
			FreeAimOut.smoothedWeaponAimDeg.x + RecoilOut.weaponRotationOffsetDeg.yaw,
			RecoilOut.weaponRotationOffsetDeg.roll + CurrentLeanAlpha * p54::kMaxLeanAngleDeg);

		WeaponPivot->SetRelativeLocationAndRotation(WeaponLoc, WeaponRot);
	}
}

void AP54BodycamCharacter::SyncToAnimInstanceAndSquadAI(
	const p54::FreeAimOutput& FreeAimOut,
	const p54::DiegeticVitalsOutput& Vitals,
	bool bFiredThisTick)
{
	if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
	{
		if (UP54BodycamAnimInstance* BodycamAnim = Cast<UP54BodycamAnimInstance>(FullBodyMesh->GetAnimInstance()))
		{
			FP54BodycamAnimInput AnimIn;
			AnimIn.FreeAimOffsetDeg = FVector2D(FreeAimOut.smoothedWeaponAimDeg.x, FreeAimOut.smoothedWeaponAimDeg.y);
			AnimIn.ControlPitchDeg = FRotator::NormalizeAxis(GetControlRotation().Pitch);
			AnimIn.LeanAlpha = CurrentLeanAlpha;
			AnimIn.ADSAlpha = WeaponFSMCore.GetADSAlpha();
			AnimIn.MagCheckAlpha = (WeaponFSMCore.GetState() == p54::WeaponState::CheckingMag) ? 1.0f : 0.0f;
			AnimIn.WallCompressionAlpha = WeaponFSMCore.GetCompressionAlpha();
			AnimIn.HighReadyAlpha =
				(WeaponFSMCore.GetWallReadyPose() == p54::WallReadyPose::HighReady || BlindFireAlpha > 0.25f)
					? FMath::Max(WeaponFSMCore.GetCompressionAlpha(), BlindFireAlpha)
					: 0.0f;
			AnimIn.HeartRateBPM = Vitals.heartRateBPM;
			AnimIn.Stamina01 = Vitals.stamina * 0.01f;
			AnimIn.CameraStabilityScale = ComfortSettings.CameraStabilityMode;
			AnimIn.Stance = static_cast<EP54AnimStance>(static_cast<uint8>(CurrentStance));
			AnimIn.bIsHoldingBreath = bHoldingBreath;

			BodycamAnim->SetBodycamPostureInput(AnimIn);
		}
	}

	if (UWorld* World = GetWorld())
	{
		if (UP54SquadCoordinatorSubsystem* SquadCoord = World->GetSubsystem<UP54SquadCoordinatorSubsystem>())
		{
			const FVector MuzzleLoc = ActiveWeaponActor
				? ActiveWeaponActor->GetMuzzleTransform().GetLocation()
				: GetActorLocation();
			const FVector MuzzleFwd = ActiveWeaponActor
				? ActiveWeaponActor->GetMuzzleTransform().GetUnitAxis(EAxis::X)
				: GetActorForwardVector();
			const EP54AIStance AIStance =
				(CurrentStance == EP54CharacterStance::Prone)
					? EP54AIStance::Prone
					: ((CurrentStance == EP54CharacterStance::Crouch) ? EP54AIStance::Crouching : EP54AIStance::Standing);

			SquadCoord->UpdatePlayerMuzzleState(
				MuzzleLoc,
				MuzzleFwd,
				GetVelocity(),
				AIStance,
				bFiredThisTick,
				ActiveWeaponData ? ActiveWeaponData->WeaponId : NAME_None);
		}
	}
}

void AP54BodycamCharacter::ApplyBallisticHit(
	float RawDamage,
	const FVector& HitLocationWorld,
	const FVector& BulletImpulseKgCmPerSec,
	FName HitBoneName,
	AController* EventInstigator,
	AActor* DamageCauser)
{
	(void)EventInstigator;
	(void)DamageCauser;

	const float Applied = HealthCore.ApplyDamage(RawDamage, false);
	if (Applied > 0.0f)
	{
		HealthCore.AddSuppression(FMath::Min(45.0f, Applied * 0.6f));
		RecoilCore.ApplyExplosionShockwave(
			FMath::Clamp(Applied * 0.06f, 0.8f, 4.5f),
			FMath::FRandRange(-2.5f, 2.5f));
	}

	if (!HealthCore.GetVitals().isAlive)
	{
		EnterChaosRagdoll(HitLocationWorld, BulletImpulseKgCmPerSec, HitBoneName);
	}
}

void AP54BodycamCharacter::HandleNearbyExplosiveShockwave(
	const FVector& EpicenterWorld,
	float BlastDamage,
	float ShockwavePunchDeg,
	float TinnitusIntensity01,
	bool bTriggerMudSplash)
{
	if (BlastDamage > 0.0f)
	{
		HealthCore.ApplyDamage(BlastDamage, false);
	}

	HealthCore.AddSuppression(65.0f * FMath::Max(0.35f, TinnitusIntensity01));

	if (ShockwavePunchDeg > 0.0f)
	{
		const FVector ToBlast = (EpicenterWorld - GetActorLocation()).GetSafeNormal();
		const float SideSign = (FVector::DotProduct(ToBlast, GetActorRightVector()) >= 0.0f) ? -1.0f : 1.0f;
		RecoilCore.ApplyExplosionShockwave(ShockwavePunchDeg, SideSign * ShockwavePunchDeg * 0.55f);
	}

	if (bTriggerMudSplash)
	{
		CurrentMudSplashAmount = FMath::Clamp(CurrentMudSplashAmount + 0.65f, 0.0f, 1.0f);
	}

	if (TinnitusIntensity01 > 0.05f)
	{
		if (UWorld* World = GetWorld())
		{
			if (UGameInstance* GI = World->GetGameInstance())
			{
				if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
				{
					AudioSys->TriggerBlastTinnitus(TinnitusIntensity01, 4.5f);
				}
			}
		}
	}

	if (!HealthCore.GetVitals().isAlive)
	{
		const FVector Away = (GetActorLocation() - EpicenterWorld).GetSafeNormal(UE_SMALL_NUMBER, -GetActorForwardVector());
		EnterChaosRagdoll(GetActorLocation(), Away * 18000.0f, FName(TEXT("pelvis")), true);
	}
}

void AP54BodycamCharacter::HandleTNT960Detonation(const FVector& EpicenterWorld)
{
	const p54::TNT960BlastResult Blast = HealthCore.ApplyTNT960Blast(ToCoreStance(CurrentStance));

	CurrentMudSplashAmount = 1.0f;
	RecoilCore.ApplyExplosionShockwave(11.0f, FMath::FRandRange(-5.5f, 5.5f));

	if (Blast.forcedProne)
	{
		SetCharacterStance(EP54CharacterStance::Prone);
	}
	if (Blast.triggerStun)
	{
		PendingWeaponInput.triggerStun = true;
		PendingWeaponInput.stunDurationSec = Blast.stunDurationSec;
	}

	if (UWorld* World = GetWorld())
	{
		// 1. Trigger 3-stage subterranean 960 kg TNT Niagara + Chaos fracture sequence
		if (UP54DestructionAndVFXManager* DestructionMgr = World->GetSubsystem<UP54DestructionAndVFXManager>())
		{
			DestructionMgr->Trigger960kgDetonationSequence(EpicenterWorld);
		}

		// 2. Broadcast world-wide explosion to Tactical AI Hearing & Spatial Audio
		if (UP54CombatEventBus* Bus = World->GetSubsystem<UP54CombatEventBus>())
		{
			Bus->BroadcastExplosiveDetonated(
				FName(TEXT("TNT_960kg_Detonation")),
				EpicenterWorld,
				2400.0f,
				4500.0f,
				960.0f,
				185.0f,
				this);
		}

		// 3. Enforce prolonged ear-safe/authentic blast tinnitus duration for the 960 kg subterranean blast
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (UP54AudioSubsystem* AudioSys = GI->GetSubsystem<UP54AudioSubsystem>())
			{
				AudioSys->TriggerBlastTinnitus(1.0f, Blast.tinnitusDurationSec);
			}
		}
	}

	OnExplosiveDetonated.Broadcast(EpicenterWorld, 2400.0f, 4500.0f, 960.0f);
}

void AP54BodycamCharacter::NotifyBulletWhizNear(
	const FVector& ClosestPointWorld,
	float VelocityMPS,
	float DistanceCm,
	float SuppressionImpulse)
{
	HealthCore.AddSuppression(SuppressionImpulse);

	// Brief tactile flinch impulse on close supersonic passby (scaled by ComfortSettings in RecoilCore)
	if (DistanceCm <= 150.0f)
	{
		RecoilCore.ApplyExplosionShockwave(0.85f, FMath::FRandRange(-0.9f, 0.9f));
	}

	OnBulletWhizNear.Broadcast(ClosestPointWorld, VelocityMPS, DistanceCm, SuppressionImpulse);
}

void AP54BodycamCharacter::OnApplyUpperBodyRecoilImpulse_Implementation(
	const FVector& Spine03AngularDegPerSec,
	const FVector& ClavicleRAngularDegPerSec,
	const FVector& UpperArmRAngularDegPerSec)
{
	if (!PhysicsControlBridge)
	{
		PhysicsControlBridge = FindComponentByClass<UP54PhysicsControlBridge>();
	}
	if (!PhysicsControlBridge)
	{
		return;
	}

	if (bHasPendingRecoilPhysicsEvent)
	{
		bHasPendingRecoilPhysicsEvent = false;
		PhysicsControlBridge->ApplyWeaponRecoilImpulse(LastRecoilPhysicsEvent);
		return;
	}

	FP54RecoilPhysicsEvent Event;
	if (ActiveWeaponData)
	{
		Event.KickBackCm = ActiveWeaponData->RecoilProfile.KickBackCm;
		Event.PitchKickDeg = ActiveWeaponData->RecoilProfile.PitchKickDeg;
		Event.WeaponWeightKg = ActiveWeaponData->WeaponWeightKg;
	}
	else
	{
		Event.KickBackCm = FMath::Clamp(static_cast<float>(ClavicleRAngularDegPerSec.Size()) * 0.04f, 0.8f, 8.0f);
		Event.PitchKickDeg = FMath::Clamp(static_cast<float>(FMath::Abs(Spine03AngularDegPerSec.X)) * 0.05f, 0.5f, 10.0f);
	}
	Event.YawKickDeg = FMath::Clamp(static_cast<float>(Spine03AngularDegPerSec.Y) * 0.02f, -6.0f, 6.0f);
	Event.RollSnapDeg = FMath::Clamp(static_cast<float>(UpperArmRAngularDegPerSec.Z) * 0.02f, -6.0f, 6.0f);
	Event.StanceIndex = static_cast<uint8>(CurrentStance);
	Event.ADSAlpha = WeaponFSMCore.GetADSAlpha();
	Event.Fatigue01 = FMath::Clamp(1.0f - (HealthCore.GetVitals().stamina * 0.01f), 0.0f, 1.0f);

	PhysicsControlBridge->ApplyWeaponRecoilImpulse(Event);
}

void AP54BodycamCharacter::EnterChaosRagdoll(
	const FVector& HitLocationWorld,
	const FVector& BulletImpulseKgCmPerSec,
	FName HitBoneName,
	bool bIsExplosiveBlast)
{
	if (bRagdollActive)
	{
		return;
	}
	bRagdollActive = true;

	if (!PhysicsControlBridge)
	{
		PhysicsControlBridge = FindComponentByClass<UP54PhysicsControlBridge>();
	}

	if (PhysicsControlBridge)
	{
		FP54BallisticRagdollHit HitInfo;
		HitInfo.ImpactWorldLocation = HitLocationWorld;
		HitInfo.HitBoneName = HitBoneName.IsNone() ? FName(TEXT("spine_03")) : HitBoneName;
		HitInfo.FallbackBone = bIsExplosiveBlast ? EP54RagdollHitBone::Pelvis : EP54RagdollHitBone::Spine03;
		HitInfo.bIsExplosiveBlast = bIsExplosiveBlast;
		HitInfo.RetainedEnergyRatio = 1.0f;

		const float ImpulseMagKgCmPerSec = static_cast<float>(BulletImpulseKgCmPerSec.Size());
		if (ImpulseMagKgCmPerSec > KINDA_SMALL_NUMBER)
		{
			// Convert UE5 kg*cm/s impulse back to N*s momentum so PhysicsControlBridge applies exact ballistic impulse
			const float MomentumNs = ImpulseMagKgCmPerSec * 0.01f;
			HitInfo.ProjectileMassKg = bIsExplosiveBlast ? 0.25f : 0.0096f;
			const float Denom = FMath::Max(1e-5f, HitInfo.ProjectileMassKg * p54::kBallisticMomentumTransferFactor);
			HitInfo.VelocityMPS = MomentumNs / Denom;
			HitInfo.ImpactDirection = BulletImpulseKgCmPerSec.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		}
		else
		{
			HitInfo.ProjectileMassKg = 0.0f;
			HitInfo.VelocityMPS = 0.0f;
			HitInfo.ImpactDirection = FVector::ForwardVector;
		}

		PhysicsControlBridge->TriggerLethalBallisticRagdoll(HitInfo);
		return;
	}

	if (UCapsuleComponent* Cap = GetCapsuleComponent())
	{
		Cap->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->DisableMovement();
	}

	if (USkeletalMeshComponent* FullBodyMesh = GetMesh())
	{
		FullBodyMesh->SetCollisionProfileName(TEXT("Ragdoll"));
		FullBodyMesh->SetSimulatePhysics(true);
		FullBodyMesh->WakeAllRigidBodies();

		if (!BulletImpulseKgCmPerSec.IsNearlyZero())
		{
			const FName ResolvedBone =
				(FullBodyMesh->GetBoneIndex(HitBoneName) != INDEX_NONE) ? HitBoneName : FName(TEXT("spine_03"));
			FullBodyMesh->AddImpulseAtLocation(BulletImpulseKgCmPerSec, HitLocationWorld, ResolvedBone);
		}
	}
}

p54::Stance AP54BodycamCharacter::ToCoreStance(EP54CharacterStance Stance)
{
	switch (Stance)
	{
		case EP54CharacterStance::Standing: return p54::Stance::Standing;
		case EP54CharacterStance::Crouch:   return p54::Stance::Crouch;
		case EP54CharacterStance::Prone:    return p54::Stance::Prone;
	}
	return p54::Stance::Standing;
}

// =============================================================================
// Enhanced Input Handlers (Full 360-Degree Locomotion Including Prone Crawl)
// =============================================================================

void AP54BodycamCharacter::OnMoveInput(const FInputActionValue& Value)
{
	const FVector2D MoveAxis = Value.Get<FVector2D>();
	LastMoveForwardInput = static_cast<float>(MoveAxis.Y);
	LastMoveRightInput = static_cast<float>(MoveAxis.X);

	if (bRagdollActive || !Controller)
	{
		return;
	}

	// Emplaced 37mm M1939 maps A/D & W/S to manual traverse/elevation handwheels
	if (ActiveWeaponData && ActiveWeaponData->bIsEmplaced)
	{
		PendingTurretTraverseInput = LastMoveRightInput;
		PendingTurretElevationInput = LastMoveForwardInput;
		return;
	}

	// Full 360-degree planar movement in Standing, Crouch, AND Prone Crawl!
	const FRotator YawRot(0.0f, Controller->GetControlRotation().Yaw, 0.0f);
	const FVector ForwardDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
	const FVector RightDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);

	if (!FMath::IsNearlyZero(LastMoveForwardInput))
	{
		AddMovementInput(ForwardDir, LastMoveForwardInput);
	}
	if (!FMath::IsNearlyZero(LastMoveRightInput))
	{
		AddMovementInput(RightDir, LastMoveRightInput);
	}
}

void AP54BodycamCharacter::OnLookInput(const FInputActionValue& Value)
{
	if (bRagdollActive)
	{
		return;
	}

	const FVector2D LookDelta = Value.Get<FVector2D>();
	const float ADSScale = FMath::Lerp(
		1.0f,
		ComfortSettings.FreeAimADSSensitivityMultiplier,
		WeaponFSMCore.GetADSAlpha());
	const float EffectiveSens = ComfortSettings.FreeAimHipfireSensitivity * ADSScale;

	if (ActiveWeaponData && ActiveWeaponData->bIsEmplaced)
	{
		PendingTurretTraverseInput = FMath::Clamp(PendingTurretTraverseInput + static_cast<float>(LookDelta.X) * 0.35f, -1.0f, 1.0f);
		PendingTurretElevationInput = FMath::Clamp(PendingTurretElevationInput + static_cast<float>(LookDelta.Y) * 0.35f, -1.0f, 1.0f);
	}

	PendingFreeAimInput.lookDeltaYawDeg += static_cast<float>(LookDelta.X) * EffectiveSens;
	PendingFreeAimInput.lookDeltaPitchDeg += static_cast<float>(LookDelta.Y) * EffectiveSens;
}

void AP54BodycamCharacter::OnFirePressed()
{
	PendingWeaponInput.firePressed = true;
	PendingWeaponInput.fireHeld = true;
}

void AP54BodycamCharacter::OnFireReleased()
{
	PendingWeaponInput.fireHeld = false;
}

void AP54BodycamCharacter::OnADSPressed()
{
	PendingWeaponInput.adsHeld = true;
}

void AP54BodycamCharacter::OnADSReleased()
{
	PendingWeaponInput.adsHeld = false;
}

void AP54BodycamCharacter::OnLeanLeftStarted()
{
	bLeanLeftHeld = true;
}

void AP54BodycamCharacter::OnLeanLeftCompleted()
{
	bLeanLeftHeld = false;
}

void AP54BodycamCharacter::OnLeanRightStarted()
{
	bLeanRightHeld = true;
}

void AP54BodycamCharacter::OnLeanRightCompleted()
{
	bLeanRightHeld = false;
}

void AP54BodycamCharacter::OnBlindFireStarted()
{
	bBlindFireHeld = true;
}

void AP54BodycamCharacter::OnBlindFireCompleted()
{
	bBlindFireHeld = false;
}

void AP54BodycamCharacter::OnReloadStarted()
{
	PendingWeaponInput.reloadHeld = true;
}

void AP54BodycamCharacter::OnReloadCompleted()
{
	PendingWeaponInput.reloadHeld = false;
}

void AP54BodycamCharacter::OnBandageStarted()
{
	PendingWeaponInput.bandageHeld = true;
}

void AP54BodycamCharacter::OnBandageCompleted()
{
	PendingWeaponInput.bandageHeld = false;
}

void AP54BodycamCharacter::OnThrowGrenadeStarted()
{
	PendingWeaponInput.throwGrenadePressed = true;
	PendingWeaponInput.throwGrenadeHeld = true;
}

void AP54BodycamCharacter::OnThrowGrenadeCompleted()
{
	PendingWeaponInput.throwGrenadeHeld = false;
}

void AP54BodycamCharacter::OnToggleFireMode()
{
	PendingWeaponInput.toggleFireModePressed = true;
}

void AP54BodycamCharacter::OnSprintStarted()
{
	if (CurrentStance == EP54CharacterStance::Prone)
	{
		SetCharacterStance(EP54CharacterStance::Standing);
	}
	PendingWeaponInput.sprintHeld = true;
}

void AP54BodycamCharacter::OnSprintCompleted()
{
	PendingWeaponInput.sprintHeld = false;
}

void AP54BodycamCharacter::OnCrouchToggle()
{
	SetCharacterStance(
		CurrentStance == EP54CharacterStance::Crouch
			? EP54CharacterStance::Standing
			: EP54CharacterStance::Crouch);
}

void AP54BodycamCharacter::OnProneToggle()
{
	SetCharacterStance(
		CurrentStance == EP54CharacterStance::Prone
			? EP54CharacterStance::Standing
			: EP54CharacterStance::Prone);
}

void AP54BodycamCharacter::OnHoldBreathStarted()
{
	bHoldingBreath = true;
}

void AP54BodycamCharacter::OnHoldBreathCompleted()
{
	bHoldingBreath = false;
}

void AP54BodycamCharacter::OnWetRagCoolStarted()
{
	bWetRagCoolingHeld = true;
}

void AP54BodycamCharacter::OnWetRagCoolCompleted()
{
	bWetRagCoolingHeld = false;
}
