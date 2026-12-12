#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"

#include "../core/FreeAimController.h"
#include "../core/HealthSuppression.h"
#include "../core/SpringRecoilSolver.h"
#include "../core/WeaponStateMachine.h"
#include "Project54AudioRouter.h"
#include "WeaponDataAsset.h"

#include "BodycamCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class USkeletalMeshComponent;
class ABallisticProjectile;

// -----------------------------------------------------------------------------
// P0 Motion-Sickness & Ear-Safety Accessibility Settings
// Matches design/audio-ui/diegetic-ux-and-accessibility.md Sec 4.1 (Binding QA Gate)
// -----------------------------------------------------------------------------

UENUM(BlueprintType)
enum class EProject54CameraOverlayMode : uint8 {
    Raw1954        = 0 UMETA(DisplayName = "1954 Raw Lens (Default - Zero Digital Stamp)"),
    Archival16mm   = 1 UMETA(DisplayName = "Archival 16mm Viewfinder Frame"),
    ModernBodycam  = 2 UMETA(DisplayName = "Modern Bodycam Stamp (CAM-54 // REC)")
};

UENUM(BlueprintType)
enum class EProject54SubtitleMode : uint8 {
    Off   = 0,
    VI    = 1,
    EN    = 2,
    VI_EN = 3
};

USTRUCT(BlueprintType)
struct FProject54ComfortSettings {
    GENERATED_BODY()

    // Clamped [0.15, 1.0]: scales camera head-bob, recoil punch & lean roll (keeps 3D gun recoil 100%)
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.15", ClampMax = "1.0"))
    float CameraStabilityMode = 1.0f;

    // Brown-Conrady barrel distortion strength [0.0 = Off, 0.65 = Authentic Raw Lens, 1.0 = Wide]
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "0.0", ClampMax = "1.0"))
    float FisheyeDistortionStrength = 0.65f;

    // Horizontal Field of View [75..110 deg], default 95 deg
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort", meta = (ClampMin = "75.0", ClampMax = "110.0"))
    float FieldOfViewDeg = 95.0f;

    // P0 Ear-Safety: replaces 4.2 kHz ringing with 480 Hz muffled bass recovery
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    bool bTinnitusSafeFilter = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    EProject54SubtitleMode DirectionalSubtitles = EProject54SubtitleMode::VI;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    EProject54CameraOverlayMode CameraOverlayMode = EProject54CameraOverlayMode::Raw1954;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    bool bChromaticAberrationEnabled = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    float FreeAimHipfireSensitivity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    float FreeAimADSSensitivityMultiplier = 0.65f;
};

// -----------------------------------------------------------------------------
// Thread-Safe AnimBP Bridge Snapshot (Zero UObject logic inside AnimGraph)
// -----------------------------------------------------------------------------

USTRUCT(BlueprintType)
struct FBodycamAnimInstanceData {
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
    float LeanAlpha = 0.0f;  // [-1..+1] -> +/-22 deg torso lean, +/-28 cm lateral shift

    UPROPERTY(BlueprintReadOnly, Category = "Handling")
    float WallCompressionAlpha = 0.0f;  // [0..1] High/Low-Ready -> WallCompressed

    UPROPERTY(BlueprintReadOnly, Category = "Handling")
    uint8 WallReadyPose = 0;  // Maps to p54::WallReadyPose

    UPROPERTY(BlueprintReadOnly, Category = "Handling")
    uint8 WeaponState = 0;  // Maps to p54::WeaponState (12-state Zero-Soft-Lock FSM)

    UPROPERTY(BlueprintReadOnly, Category = "Handling")
    float CorditeSmokeDensity = 0.0f;

    UPROPERTY(BlueprintReadOnly, Category = "Vitals")
    float DiegeticDesaturation = 0.0f;

    UPROPERTY(BlueprintReadOnly, Category = "Vitals")
    float DiegeticVignetteAlpha = 0.0f;
};

// -----------------------------------------------------------------------------
// Thin UE5 Bodycam Character Adapter wrapping pure-C++20 core/ kernels
// Spatial Metrics Locked to design/levels/spatial-metrics.md:
//   Capsule: Radius 34 cm, Half-Height 90 cm (Standing 180 cm)
//   Harness Bodycam: Z = 142 cm, Right = +8 cm (Muzzle 132 cm clears 105-115 cm cover!)
//   Standing ADS:    Z = 165 cm, Right =  0 cm (Muzzle 162 cm aligned to iron sights)
//   Crouch:          Z = 105 cm, Right = +6 cm (Muzzle  92 cm protected behind 110 cm sandbags)
//   Prone:           Z =  32 cm, Right = +4 cm (Muzzle  26 cm survives 960 kg TNT blast)
// -----------------------------------------------------------------------------

UCLASS()
class PROJECT54_API ABodycamCharacter : public ACharacter {
    GENERATED_BODY()

public:
    ABodycamCharacter();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;
    virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

    // Applies live Comfort & Accessibility settings immediately (< 16 ms)
    UFUNCTION(BlueprintCallable, Category = "Project54|Comfort")
    void ApplyComfortSettings(const FProject54ComfortSettings& NewSettings);

    UFUNCTION(BlueprintCallable, Category = "Project54|Weapons")
    void EquipWeaponDataAsset(UWeaponDataAsset* WeaponAsset, int32 InitialMagAmmo, int32 InitialReserveAmmo);

    // Invoked when Act 3 960 kg TNT mine detonates beneath Hill A1
    UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
    void HandleTNT960Detonation(const FVector& EpicenterWorld);

    // Invoked by pooled enemy projectiles when passing <= 250 cm of player head
    UFUNCTION(BlueprintCallable, Category = "Project54|Combat")
    void NotifyBulletWhizNear(const FVector& ClosestPointWorld, float VelocityMPS, float DistanceCm, float SuppressionImpulse);

    UFUNCTION(BlueprintPure, Category = "Project54|Anim")
    const FBodycamAnimInstanceData& GetAnimInstanceData() const { return AnimData; }

    // 4 Mandatory Gameplay Event Delegates (broadcasts also mirrored to UProject54AudioSubsystem)
    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnWeaponFiredSignature OnWeaponFired;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletWhizNearSignature OnBulletWhizNear;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletPenetratedSignature OnBulletPenetrated;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnExplosiveDetonatedSignature OnExplosiveDetonated;

protected:
    // Enhanced Input callbacks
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

    // Spatial metric probes (sphere sweep radius 4.5 cm, shrinks to 2.0 cm on Embrasure Assist)
    void UpdateWallObstructionProbe(float& OutDistanceCm, bool& OutEmbrasureClear) const;
    // Lean Q/E lateral wall collision sweep (radius 12 cm, max +/-28 cm lateral, +/-22 deg torso roll)
    float ComputeSafeLeanAlpha(float DesiredLeanAlpha) const;
    // Spawns physical bullet strictly from 3D MuzzleSocket forward vector (NEVER camera center!)
    void SpawnMuzzleProjectile();

    // Locked Spatial Metrics Constants (cm) matching design/levels/spatial-metrics.md
    static constexpr float kCapsuleRadiusCm = 34.0f;
    static constexpr float kCapsuleHalfHeightCm = 90.0f;
    static constexpr float kWallSweepRadiusCm = 4.5f;
    static constexpr float kEmbrasureSweepRadiusCm = 2.0f;
    static constexpr float kEmbrasureMinClearanceCm = 120.0f;
    static constexpr float kLeanSweepRadiusCm = 12.0f;
    static constexpr float kLeanMaxLateralOffsetCm = 28.0f;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<UCameraComponent> BodycamCamera;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
    TObjectPtr<USkeletalMeshComponent> FirstPersonWeaponMesh;

    // Enhanced Input Assets (wired in Blueprint / DataConfig)
    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputMappingContext> DefaultMappingContext;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Move;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Look;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Fire;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_ADS;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_LeanLeft;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_LeanRight;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_ReloadOrMagCheck;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Bandage;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_ThrowGrenade;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_ToggleFireMode;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Sprint;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Crouch;

    UPROPERTY(EditDefaultsOnly, Category = "Input")
    TObjectPtr<UInputAction> IA_Prone;

    UPROPERTY(EditDefaultsOnly, Category = "Data")
    TObjectPtr<UWeaponDataAsset> ActiveWeaponData;

    UPROPERTY(EditDefaultsOnly, Category = "Data")
    TObjectPtr<UPenetrationMatrixDataAsset> PenetrationMatrixData;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comfort")
    FProject54ComfortSettings ComfortSettings;

    UPROPERTY(BlueprintReadOnly, Category = "Anim")
    FBodycamAnimInstanceData AnimData;

    // Pure C++20 Decoupled Simulation Kernels (0 UE headers, 100% unit-tested in Codespaces $0)
    p54::FreeAimController FreeAimCore;
    p54::SpringRecoilSolver RecoilCore;
    p54::WeaponStateMachine WeaponFSMCore;
    p54::HealthSuppression HealthCore;

    // Per-frame buffered input state fed into pure C++20 kernels
    p54::FreeAimInput PendingFreeAimInput;
    p54::WeaponInputState PendingWeaponInput;
    p54::Stance CurrentStance = p54::Stance::Standing;
    float DesiredLeanDirection = 0.0f;
    float CurrentLeanAlpha = 0.0f;
    bool bIsInMudZone = false;
};
