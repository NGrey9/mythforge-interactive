#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "UObject/Interface.h"

#include "../core/GameplayTypes.h"

#include "Project54AudioRouter.generated.h"

// Matches SurfaceType IDs in design/audio-ui/audio-architecture-fmod-steamaudio.md
// and design/gunplay/data/penetration-matrix.json
UENUM(BlueprintType)
enum class EProject54SurfaceType : uint8 {
    Wood           = 0 UMETA(DisplayName = "Wood"),
    ColonialBrick  = 1 UMETA(DisplayName = "Colonial Brick"),
    WetMudSandbag  = 2 UMETA(DisplayName = "Wet Mud / Sandbag"),
    BunkerConcrete = 3 UMETA(DisplayName = "Bunker Concrete"),
    CorrugatedIron = 4 UMETA(DisplayName = "Corrugated Iron"),
    None           = 255 UMETA(DisplayName = "None")
};

inline p54::SurfaceType ToCoreSurfaceType(EProject54SurfaceType Surface) {
    return static_cast<p54::SurfaceType>(static_cast<uint8>(Surface));
}

inline EProject54SurfaceType FromCoreSurfaceType(p54::SurfaceType Surface) {
    return static_cast<EProject54SurfaceType>(static_cast<uint8>(Surface));
}

// -----------------------------------------------------------------------------
// Mandatory Gameplay -> AI & Spatial Audio Delegates (gunplay-bible.md Sec 8.1)
// -----------------------------------------------------------------------------

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
    FOnWeaponFiredSignature,
    FName, WeaponId,
    FVector, MuzzleLocationCm,
    FVector, MuzzleDirection,
    float, LoudnessDb,
    bool, bIsIndoor);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
    FOnBulletWhizNearSignature,
    FVector, ListenerLocationCm,
    float, VelocityMPS,
    float, DistanceCm,
    float, SuppressionImpulse);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(
    FOnBulletPenetratedSignature,
    EProject54SurfaceType, SurfaceType,
    FVector, EntryLocationCm,
    FVector, ExitLocationCm,
    float, WallThicknessCm,
    float, RetainedEnergyRatio);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
    FOnExplosiveDetonatedSignature,
    FVector, OriginCm,
    float, LethalRadiusCm,
    float, TinnitusRadiusCm,
    float, YieldKgTNT);

// -----------------------------------------------------------------------------
// IProject54AudioRouter Contract (audio-architecture-fmod-steamaudio.md Sec 7.2)
// Connects UE5 Gameplay / AI cleanly to FMOD Studio Indie Free + Steam Audio
// -----------------------------------------------------------------------------

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UProject54AudioRouter : public UInterface {
    GENERATED_BODY()
};

class PROJECT54_API IProject54AudioRouter {
    GENERATED_BODY()

public:
    // Plays 5-layer historical gunshot at 3D MuzzleSocket with automatic IsIndoor & MicClipDrive
    virtual void PlayWeaponFire(FName WeaponId, FVector MuzzleWorldPos, bool bIsPlayer) = 0;

    // Plays mechanical weapon events (BoltCycle, AmmoCheck, Open-Bolt Cock, DryFire, Bandage)
    virtual void PlayWeaponMechanicalEvent(const FString& FmodEventPath, FVector WorldPos, float LoudnessDb) = 0;

    // Triggered when a physical projectile passes <= 250 cm around Listener (Supersonic Snap vs Subsonic Whiz)
    virtual void PlayBulletPassby(FVector ClosestPointWorld, float BulletSpeedMPS, bool bIsRifleCaliber) = 0;

    // Triggered on bullet impact / exit penetration with SurfaceType & Steam Audio occlusion
    virtual void PlayBulletImpact(
        EProject54SurfaceType SurfaceType,
        FVector WorldPos,
        bool bIsExitPenetration,
        bool bIsRifleCaliber) = 0;

    // Triggers OF-37 / Thu Phao or Act 3 960 kg TNT blast + debris scatterer
    virtual void TriggerExplosion(FName ExplosionEventId, FVector OriginWorld, float BlastRadiusCm) = 0;

    // Automatically selects snapshot:/Audio/Tinnitus_Authentic or Tinnitus_SafeMuffled per P0 setting
    virtual void TriggerTinnitusRecovery(float Intensity01, float DurationSec = 4.5f) = 0;

    // Spatialized VI / FR tactical callout (respects >= 4.0s cooldown & -12 dB Grenade occlusion floor)
    virtual void PlayTacticalCallout(FName LocId, AActor* SpeakerActor, bool bIsCriticalTelegraph) = 0;

    // Immediately switches FMOD global parameter TinnitusSafeMode (0 = Authentic 4.2 kHz, 1 = Safe Muffled)
    virtual void SetTinnitusSafeFilter(bool bEnabled) = 0;

    // Pushes global Diegetic vitals parameters (HealthPct, StaminaPct, SuppressionLevel, IsIndoor)
    virtual void UpdatePlayerAudioParameters(
        float HealthPct,
        float StaminaPct,
        float Suppression01,
        float IsIndoor01) = 0;
};

// -----------------------------------------------------------------------------
// Thin UE5 World Subsystem implementing IProject54AudioRouter + Delegate Bus
// -----------------------------------------------------------------------------

UCLASS()
class PROJECT54_API UProject54AudioSubsystem
    : public UWorldSubsystem
    , public IProject54AudioRouter {
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    // Evaluates smoothed 6-ray overhead/lateral enclosure ratio [0..1] (0.15s interp)
    UFUNCTION(BlueprintCallable, Category = "Project54|Audio")
    float SampleIsIndoorFactor(const FVector& ListenerWorldPos, float DeltaTimeSec);

    // IProject54AudioRouter overrides
    virtual void PlayWeaponFire(FName WeaponId, FVector MuzzleWorldPos, bool bIsPlayer) override;
    virtual void PlayWeaponMechanicalEvent(const FString& FmodEventPath, FVector WorldPos, float LoudnessDb) override;
    virtual void PlayBulletPassby(FVector ClosestPointWorld, float BulletSpeedMPS, bool bIsRifleCaliber) override;
    virtual void PlayBulletImpact(
        EProject54SurfaceType SurfaceType,
        FVector WorldPos,
        bool bIsExitPenetration,
        bool bIsRifleCaliber) override;
    virtual void TriggerExplosion(FName ExplosionEventId, FVector OriginWorld, float BlastRadiusCm) override;
    virtual void TriggerTinnitusRecovery(float Intensity01, float DurationSec = 4.5f) override;
    virtual void PlayTacticalCallout(FName LocId, AActor* SpeakerActor, bool bIsCriticalTelegraph) override;
    virtual void SetTinnitusSafeFilter(bool bEnabled) override;
    virtual void UpdatePlayerAudioParameters(
        float HealthPct,
        float StaminaPct,
        float Suppression01,
        float IsIndoor01) override;

    // World-wide combat event bus consumed by Tactical AI Perception & Audio Directors
    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnWeaponFiredSignature OnWeaponFired;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletWhizNearSignature OnBulletWhizNear;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnBulletPenetratedSignature OnBulletPenetrated;

    UPROPERTY(BlueprintAssignable, Category = "Project54|Events")
    FOnExplosiveDetonatedSignature OnExplosiveDetonated;

protected:
    UPROPERTY(Transient)
    bool bTinnitusSafeFilterEnabled = false;

    UPROPERTY(Transient)
    float SmoothedIsIndoor = 0.0f;
};
