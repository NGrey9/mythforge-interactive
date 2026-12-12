// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"

#include "Core/FreeAimController.h"
#include "Core/HealthSuppression.h"
#include "Core/P54CombatEventBus.h"
#include "Core/SpringRecoilSolver.h"
#include "Core/TrueFirstPersonIK.h"
#include "Core/WeaponStateMachine.h"
#include "Physics/P54PhysicsControlBridge.h"
#include "Weapons/P54WeaponDataAsset.h"

#include "P54BodycamCharacter.generated.h"

class AP54WeaponActor;
class AController;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UMaterialParameterCollection;
class UPhysicsControlComponent;
class USceneComponent;
class USkeletalMeshComponent;
class USpringArmComponent;

// -----------------------------------------------------------------------------
// P0 Motion-Sickness & Ear-Safety Accessibility Settings
// Synchronized 1:1 with design/audio-ui/diegetic-ux-and-accessibility.md Sec 4.1
// -----------------------------------------------------------------------------

UENUM(BlueprintType)
enum class EP54CameraOverlayMode : uint8
{
	Raw1954       = 0 UMETA(DisplayName = "1954 Raw Lens (Default - Zero Digital Stamp)"),
	Archival16mm  = 1 UMETA(DisplayName = "Archival 16mm Viewfinder Frame"),
	ModernBodycam = 2 UMETA(DisplayName = "Modern Bodycam Stamp (CAM-54 // REC)")
};

UENUM(BlueprintType)
enum class EP54SubtitleMode : uint8
{
	Off   = 0 UMETA(DisplayName = "Off"),
	VI    = 1 UMETA(DisplayName = "Vietnamese"),
	EN    = 2 UMETA(DisplayName = "English"),
	VI_EN = 3 UMETA(DisplayName = "Bilingual VI+EN")
};

UENUM(BlueprintType)
enum class EP54CharacterStance : uint8
{
	Standing = 0 UMETA(DisplayName = "Standing (142 cm Harness)"),
	Crouch   = 1 UMETA(DisplayName = "Crouch (105 cm Harness)"),
	Prone    = 2 UMETA(DisplayName = "Prone 360 Crawl (38 cm Harness)")
};

USTRUCT(BlueprintType)
struct PROJECT54_API FP54ComfortSettings
{
	GENERATED_BODY()

	// P0 #1: Clamped [0.15, 1.0] — scales SpringArm lag, head-bob, camera recoil punch & lean roll (keeps 3D gun recoil 100%)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.15", ClampMax = "1.0"))
	float CameraStabilityMode = 1.0f;

	// P0 #2: Brown-Conrady barrel distortion strength [0.0 = Flat Comfort, 0.65 = Authentic Raw Lens, 1.0 = Wide]
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FisheyeDistortionStrength = 0.65f;

	// P0 #3: Horizontal Field of View [75..110 deg], default 95 deg
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "75.0", ClampMax = "110.0"))
	float FieldOfViewDeg = 95.0f;

	// P0 #4: Ear-Safety — replaces 4.2 kHz ringing with 180-480 Hz muffled bass recovery
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
	bool bTinnitusSafeFilter = false;

	// P0 #5: Optional Directional Subtitles (Off / VI / EN / VI+EN)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
	EP54SubtitleMode DirectionalSubtitles = EP54SubtitleMode::VI;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
	EP54CameraOverlayMode CameraOverlayMode = EP54CameraOverlayMode::Raw1954;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
	bool bChromaticAberrationEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.0", ClampMax = "0.22"))
	float FilmGrainIntensity = 0.16f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.2", ClampMax = "3.0"))
	float FreeAimHipfireSensitivity = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.2", ClampMax = "1.5"))
	float FreeAimADSSensitivityMultiplier = 0.65f;
};

// -----------------------------------------------------------------------------
// Thread-Safe AnimBP / ControlRig Bridge Snapshot
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct PROJECT54_API FP54BodycamAnimSnapshot
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "FreeAim")
	FVector2D SmoothedWeaponAimDeg = FVector2D::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Recoil")
	FVector WeaponRecoilLocationCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Recoil")
	FRotator WeaponRecoilRotationDeg = FRotator::ZeroRotator;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	float ADSAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	float LeanAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	float BlindFireAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	float WallCompressionAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	uint8 WallReadyPose = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	uint8 WeaponState = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Posture")
	EP54CharacterStance Stance = EP54CharacterStance::Standing;

	UPROPERTY(BlueprintReadOnly, Category = "Posture")
	FVector2D LocalPlanarVelocityCmPerSec = FVector2D::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Handling")
	float CorditeSmokeDensity = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	float DiegeticDesaturation = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	float DiegeticVignetteAlpha = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vitals")
	float HeartRateBPM = 72.0f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
	FOnP54ComfortSettingsChanged,
	const FP54ComfortSettings&, UpdatedSettings);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FOnP54DiegeticAmmoChecked,
	FName, WeaponId,
	bool, bIsExactCount,
	int32, CountOrTier);

/**
 * Production UE5.5 True First-Person Bodycam Tactical Soldier Character.
 *
 * Architecture Highlights:
 *  - Full-Body True First-Person rendering (SetOwnerNoSee(false)) with separate ShadowOnlyHeadMesh
 *    so the bodycam never clips teeth/eyeballs while casting complete head/helmet shadows.
 *  - USpringArmComponent anchored directly to spine_03 (BodycamHarnessSocket):
 *      * Standing: 142 cm AGL (ADS iron-sight eye blend 165 cm)
 *      * Crouch:   105 cm AGL (safely concealed behind 110 cm sandbag cover)
 *      * Prone:     38 cm AGL with FULL 360-degree omnidirectional crawl movement speed!
 *    CameraLagSpeed=16, CameraRotationLagSpeed=14 scaled cleanly by CameraStabilityScale.
 *  - Decoupled pure-C++20 simulation kernels (FreeAimController, SpringRecoilSolver,
 *    WeaponStateMachine, HealthSuppression) driving real 3D muzzle ballistics via AP54WeaponActor.
 *  - Leaning Q/E (+/-22 deg, +/-28 cm wall-swept), Parapet Blind-Fire, Hold-R Diegetic Mag-Check,
 *    Hold-H 3.0s Tourniquet Bandage, and all 5 P0 Comfort Settings wired live to MPC_BodycamOptics + Audio.
 */
UCLASS()
class PROJECT54_API AP54BodycamCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AP54BodycamCharacter();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaTime) override;
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;
	virtual void Landed(const FHitResult& Hit) override;

	// -------------------------------------------------------------------------
	// P0 Comfort & Accessibility Settings (Wired to MPC_BodycamOptics + Audio)
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Comfort")
	void ApplyComfortSettings(const FP54ComfortSettings& NewSettings);

	UFUNCTION(BlueprintPure, Category = "Project54|Comfort")
	const FP54ComfortSettings& GetComfortSettings() const { return ComfortSettings; }

	// -------------------------------------------------------------------------
	// Data-Driven Weapon Equipping & Special Ordnance Controls
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons")
	void EquipWeaponDataAsset(
		UP54WeaponDataAsset* WeaponAsset,
		int32 InitialMagAmmo,
		int32 InitialReserveAmmo);

	/** Loads weapon directly from weapons-full-campaign-1946-1954.json or weapons-1954-hill-a1.json and equips it. */
	UFUNCTION(BlueprintCallable, Category = "Project54|Weapons")
	bool LoadAndEquipWeaponFromJson(
		const FString& RelativeOrAbsJsonPath,
		FName TargetWeaponId);

	UFUNCTION(BlueprintPure, Category = "Project54|Weapons")
	AP54WeaponActor* GetActiveWeaponActor() const { return ActiveWeaponActor; }

	// -------------------------------------------------------------------------
	// Combat Damage, Suppression, TNT 960kg Blast & Chaos Ragdoll Hooks
	// -------------------------------------------------------------------------

	UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
	void ApplyBallisticHit(
		float RawDamage,
		const FVector& HitLocationWorld,
		const FVector& BulletImpulseKgCmPerSec,
		FName HitBoneName,
		AController* EventInstigator,
		AActor* DamageCauser);

	UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
	void HandleNearbyExplosiveShockwave(
		const FVector& EpicenterWorld,
		float BlastDamage,
		float ShockwavePunchDeg,
		float TinnitusIntensity01,
		bool bTriggerMudSplash);

	UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
	void HandleTNT960Detonation(const FVector& EpicenterWorld);

	UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
	void NotifyBulletWhizNear(
		const FVector& ClosestPointWorld,
		float VelocityMPS,
		float DistanceCm,
		float SuppressionImpulse);

	UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
	void SetInMudZone(bool bInMud) { bIsInMudZone = bInMud; }

	UFUNCTION(BlueprintCallable, Category = "Project54|Posture")
	void SetCharacterStance(EP54CharacterStance NewStance);

	UFUNCTION(BlueprintPure, Category = "Project54|Posture")
	EP54CharacterStance GetCharacterStance() const { return CurrentStance; }

	UFUNCTION(BlueprintPure, Category = "Project54|Anim")
	const FP54BodycamAnimSnapshot& GetAnimSnapshot() const { return AnimSnapshot; }

	UFUNCTION(BlueprintPure, Category = "Project54|Physics")
	UP54PhysicsControlBridge* GetPhysicsControlBridge() const { return PhysicsControlBridge; }

	// Blueprint / PhysicsControl hook invoked on every live shot for spine_03 / clavicle_r recoil reaction
	UFUNCTION(BlueprintNativeEvent, Category = "Project54|Physics")
	void OnApplyUpperBodyRecoilImpulse(
		const FVector& Spine03AngularDegPerSec,
		const FVector& ClavicleRAngularDegPerSec,
		const FVector& UpperArmRAngularDegPerSec);

	// 4 Mandatory Gameplay Event Delegates (also mirrored to UP54CombatEventBus)
	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54WeaponFiredSignature OnWeaponFired;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletWhizNearSignature OnBulletWhizNear;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54BulletPenetratedSignature OnBulletPenetrated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
	FOnP54ExplosiveDetonatedSignature OnExplosiveDetonated;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Comfort")
	FOnP54ComfortSettingsChanged OnComfortSettingsChanged;

	UPROPERTY(BlueprintAssignable, Category = "Project54|Weapons")
	FOnP54DiegeticAmmoChecked OnDiegeticAmmoChecked;

protected:
	// Enhanced Input Callbacks
	void OnMoveInput(const FInputActionValue& Value);
	void OnLookInput(const FInputActionValue& Value);
	void OnFirePressed();
	void OnFireReleased();
	void OnADSPressed();
	void OnADSReleased();
	void OnLeanLeftStarted();
	void OnLeanLeftCompleted();
	void OnLeanRightStarted();
	void OnLeanRightCompleted();
	void OnBlindFireStarted();
	void OnBlindFireCompleted();
	void OnReloadStarted();
	void OnReloadCompleted();
	void OnBandageStarted();
	void OnBandageCompleted();
	void OnThrowGrenadeStarted();
	void OnThrowGrenadeCompleted();
	void OnToggleFireMode();
	void OnSprintStarted();
	void OnSprintCompleted();
	void OnCrouchToggle();
	void OnProneToggle();
	void OnHoldBreathStarted();
	void OnHoldBreathCompleted();
	void OnWetRagCoolStarted();
	void OnWetRagCoolCompleted();

	// Internal simulation & UE5 synchronization helpers
	void ConfigureTrueFirstPersonRig();
	void ConfigureBodycamUpperBodyControls();
	void UpdateMovementSpeedAndCapsule(float DeltaTime);
	void UpdateWallObstructionProbe(float& OutDistanceCm, bool& OutEmbrasureClear) const;
	float ComputeSafeLeanAlpha(float DesiredAlpha) const;
	void UpdateBodycamCameraAndWeaponPose(
		float DeltaTime,
		const p54::FreeAimOutput& FreeAimOut,
		const p54::SpringRecoilOutput& RecoilOut);
	void PushOpticsParametersToMPC(float WoundDesaturation, float DiegeticVignetteAlpha);
	void SyncToAnimInstanceAndSquadAI(
		const p54::FreeAimOutput& FreeAimOut,
		const p54::DiegeticVitalsOutput& Vitals,
		bool bFiredThisTick);
	void EnterChaosRagdoll(
		const FVector& HitLocationWorld,
		const FVector& BulletImpulseKgCmPerSec,
		FName HitBoneName,
		bool bIsExplosiveBlast = false);

	UFUNCTION()
	void HandleLensMudSplashTriggered(float MudSplashIntensity01, FVector SourceWorldLocation);

	static p54::Stance ToCoreStance(EP54CharacterStance Stance);

	// Locked Spatial Metrics & Locomotion Constants (cm)
	static constexpr float kCapsuleRadiusCm = 34.0f;
	static constexpr float kStandingCapsuleHalfHeightCm = 90.0f;
	static constexpr float kCrouchCapsuleHalfHeightCm = 59.0f;
	static constexpr float kProneCapsuleHalfHeightCm = 34.0f;

	static constexpr float kStandingHarnessZCm = 142.0f;
	static constexpr float kStandingADSEyeZCm = 165.0f;
	static constexpr float kCrouchHarnessZCm = 105.0f;
	static constexpr float kProneHarnessZCm = 38.0f;

	static constexpr float kStandingWalkSpeedCmPS = 260.0f;
	static constexpr float kSprintSpeedCmPS = 480.0f;
	static constexpr float kCrouchWalkSpeedCmPS = 165.0f;
	static constexpr float kProne360CrawlSpeedCmPS = 135.0f;  // Full 360-degree omnidirectional crawl

	static constexpr float kWallSweepRadiusCm = 4.5f;
	static constexpr float kEmbrasureSweepRadiusCm = 2.0f;
	static constexpr float kEmbrasureMinClearanceCm = 120.0f;
	static constexpr float kLeanSweepRadiusCm = 12.0f;
	static constexpr float kLeanMaxLateralOffsetCm = 28.0f;
	static constexpr float kBlindFireVerticalRaiseCm = 32.0f;
	static constexpr float kBlindFireLateralExtendCm = 24.0f;

	// True First-Person Rig Components
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|TrueFP")
	TObjectPtr<USkeletalMeshComponent> ShadowOnlyHeadMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|TrueFP")
	TObjectPtr<USpringArmComponent> BodycamSpringArm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|TrueFP")
	TObjectPtr<UCameraComponent> BodycamCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|TrueFP")
	TObjectPtr<USceneComponent> WeaponPivot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|Physics")
	TObjectPtr<UPhysicsControlComponent> UpperBodyPhysicsControl;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components|Physics")
	TObjectPtr<UP54PhysicsControlBridge> PhysicsControlBridge;

	// Socket & Bone Configuration
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HarnessSocketName = FName(TEXT("BodycamHarnessSocket"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HarnessFallbackBoneName = FName(TEXT("spine_03"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName HeadBoneName = FName(TEXT("head"));

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Skeleton")
	FName WeaponAttachSocketName = FName(TEXT("WeaponMountSocket"));

	// Material Parameter Collection (MPC_BodycamOptics) for live optics & P0 comfort sliders
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Project54|Optics")
	TSoftObjectPtr<UMaterialParameterCollection> BodycamOpticsMPC;

	// Resolved once in BeginPlay() to avoid per-frame LoadSynchronous() hitching inside Tick()
	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> CachedOpticsMPC = nullptr;

	// Enhanced Input Mapping Context & Actions
	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Move;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Look;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Fire;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_ADS;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_LeanLeft;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_LeanRight;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_BlindFire;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_ReloadOrMagCheck;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Bandage;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_ThrowGrenade;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_ToggleFireMode;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Sprint;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Crouch;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_Prone;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_HoldBreath;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Input")
	TObjectPtr<UInputAction> IA_WetRagCool;

	// Data-Driven Upstream Contracts (Loaded from JSON — zero hardcoded weapon stats!)
	UPROPERTY(EditDefaultsOnly, Category = "Project54|Data")
	FString DefaultWeaponsJsonPath = TEXT("design/gunplay/data/weapons-full-campaign-1946-1954.json");

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Data")
	FName DefaultStartingWeaponId = FName(TEXT("WPN_MosinM44"));

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Data")
	TObjectPtr<UP54WeaponDataAsset> ActiveWeaponData;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Data")
	TObjectPtr<UP54PenetrationMatrixDataAsset> PenetrationMatrixData;

	UPROPERTY(EditDefaultsOnly, Category = "Project54|Weapons")
	TSubclassOf<AP54WeaponActor> WeaponActorClass;

	UPROPERTY(Transient, BlueprintReadOnly, Category = "Project54|Weapons")
	TObjectPtr<AP54WeaponActor> ActiveWeaponActor;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Project54|Comfort")
	FP54ComfortSettings ComfortSettings;

	UPROPERTY(BlueprintReadOnly, Category = "Project54|Anim")
	FP54BodycamAnimSnapshot AnimSnapshot;

	// Pure C++20 Simulation Kernels (Synced identically with src/gameplay/core/)
	p54::FreeAimController FreeAimCore;
	p54::SpringRecoilSolver RecoilCore;
	p54::WeaponStateMachine WeaponFSMCore;
	p54::HealthSuppression HealthCore;

	// Per-frame buffered input & smooth posture state
	p54::FreeAimInput PendingFreeAimInput;
	p54::WeaponInputState PendingWeaponInput;
	EP54CharacterStance CurrentStance = EP54CharacterStance::Standing;
	float SmoothedCapsuleHalfHeightCm = kStandingCapsuleHalfHeightCm;
	float SmoothedCameraHeightCm = kStandingHarnessZCm;
	float DesiredLeanDirection = 0.0f;
	float CurrentLeanAlpha = 0.0f;
	bool bLeanLeftHeld = false;
	bool bLeanRightHeld = false;
	bool bBlindFireHeld = false;
	float BlindFireAlpha = 0.0f;
	bool bHoldingBreath = false;
	bool bWetRagCoolingHeld = false;
	bool bIsInMudZone = false;
	bool bRagdollActive = false;
	float CurrentMudSplashAmount = 0.0f;
	float LastMoveForwardInput = 0.0f;
	float LastMoveRightInput = 0.0f;
	float PendingTurretTraverseInput = 0.0f;
	float PendingTurretElevationInput = 0.0f;
	FP54RecoilPhysicsEvent LastRecoilPhysicsEvent;
	bool bHasPendingRecoilPhysicsEvent = false;
};
