// Copyright (c) 2026 MythForge Interactive. Project: 54 — 100% Original IP.

#include "Weapons/P54WeaponDataAsset.h"

#include "Core/JsonDataLoader.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NiagaraSystem.h"
#include "Project54.h"
#include "UObject/Package.h"

namespace P54WeaponDataDetail
{
	EP54WeaponCategory FromCoreCategory(p54::WeaponCategory Cat)
	{
		return static_cast<EP54WeaponCategory>(static_cast<uint8>(Cat));
	}

	p54::WeaponCategory ToCoreCategory(EP54WeaponCategory Cat)
	{
		return static_cast<p54::WeaponCategory>(static_cast<uint8>(Cat));
	}

	EP54FireMode FromCoreFireMode(p54::FireMode Mode)
	{
		return static_cast<EP54FireMode>(static_cast<uint8>(Mode));
	}

	p54::FireMode ToCoreFireMode(EP54FireMode Mode)
	{
		return static_cast<p54::FireMode>(static_cast<uint8>(Mode));
	}
}

FString UP54WeaponDataAsset::ResolveDataFilePath(const FString& RelativeOrAbsPath)
{
	if (RelativeOrAbsPath.IsEmpty())
	{
		return FString();
	}
	if (!FPaths::IsRelative(RelativeOrAbsPath) && FPaths::FileExists(RelativeOrAbsPath))
	{
		return RelativeOrAbsPath;
	}

	// Candidate 1: <RepoRoot>/<RelativePath> from <RepoRoot>/ue5-project/Project54/
	const FString RepoCandidate = FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT(".."), RelativeOrAbsPath));
	if (FPaths::FileExists(RepoCandidate))
	{
		return RepoCandidate;
	}

	// Candidate 2: <ProjectDir>/<RelativePath>
	const FString ProjectCandidate = FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectDir(), RelativeOrAbsPath));
	if (FPaths::FileExists(ProjectCandidate))
	{
		return ProjectCandidate;
	}

	// Candidate 3: Packaged build fallback <ProjectContentDir>/Data/<FileName>
	const FString ContentDataCandidate = FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), FPaths::GetCleanFilename(RelativeOrAbsPath)));
	if (FPaths::FileExists(ContentDataCandidate))
	{
		return ContentDataCandidate;
	}

	return RepoCandidate;
}

void UP54WeaponDataAsset::PopulateFromCoreSpec(const p54::WeaponSpec& CoreSpec)
{
	WeaponId = FName(UTF8_TO_TCHAR(CoreSpec.weaponId.c_str()));
	DisplayName = FText::FromString(UTF8_TO_TCHAR(CoreSpec.displayName.c_str()));
	DisplayNameVI = UTF8_TO_TCHAR(CoreSpec.displayNameVI.c_str());
	WeaponCategory = P54WeaponDataDetail::FromCoreCategory(CoreSpec.category);
	bIsFirearm = CoreSpec.isFirearm;
	bIsExplosiveOrdnance = CoreSpec.isExplosiveOrdnance;
	bIsEmplaced = CoreSpec.isEmplaced;
	bBipodSupported = CoreSpec.bipodSupported;
	bPlayerUsable = CoreSpec.playerUsable;
	bVerticalSlicePlayerUsable = CoreSpec.verticalSlicePlayerUsable;
	bAIUsable = CoreSpec.aiUsable;
	Caliber = FName(UTF8_TO_TCHAR(CoreSpec.caliberId.c_str()));

	FireModes.Reset();
	for (const p54::FireMode Mode : CoreSpec.fireModes)
	{
		FireModes.Add(P54WeaponDataDetail::FromCoreFireMode(Mode));
	}

	bOpenBolt = CoreSpec.openBolt;
	bChamberRoundSupported = CoreSpec.chamberRoundSupported;
	DiegeticCheckAction = UTF8_TO_TCHAR(CoreSpec.diegeticCheckAction.c_str());
	ChaosDestructionTag = UTF8_TO_TCHAR(CoreSpec.chaosDestructionTag.c_str());

	MuzzleVelocityMPS = CoreSpec.muzzleVelocityMPS;
	ThrowVelocityMPS = CoreSpec.throwVelocityMPS;
	UnderhandThrowVelocityMPS = CoreSpec.underhandThrowVelocityMPS;
	ChargeThrustVelocityMPS = CoreSpec.chargeThrustVelocityMPS;
	PlacementSlideVelocityMPS = CoreSpec.placementSlideVelocityMPS;
	AirDragCoeff = CoreSpec.ballistics.airDragCoeff;
	ZeroRangeM = CoreSpec.ballistics.zeroRangeM;
	bSupersonic = CoreSpec.ballistics.supersonic;
	MuzzleFlashIntensity = CoreSpec.ballistics.muzzleFlashIntensity;
	SmokePerShot = CoreSpec.ballistics.smokePerShot;
	TracerEveryNRounds = CoreSpec.ballistics.tracerEveryNRounds;

	RPM = CoreSpec.rpm;
	MinTimeBetweenShotsSec = CoreSpec.minTimeBetweenShotsSec;
	MagCapacity = CoreSpec.magCapacity;
	CarryReserveRounds = CoreSpec.carryReserveRounds;
	PenetrationPowerCm = CoreSpec.penetrationPowerCm;
	ArmorPenetrationRhaCm = CoreSpec.armorPenetrationRhaCm;

	BoltCycleSec = CoreSpec.boltCycleSec;
	ReloadEmptySec = CoreSpec.reloadEmptySec;
	ReloadTacticalSec = CoreSpec.reloadTacticalSec;
	ReloadPerRoundSec = CoreSpec.reloadPerRoundSec;
	ReloadOpenCloseOverheadSec = CoreSpec.reloadOpenCloseOverheadSec;
	DiegeticAmmoCheckSec = CoreSpec.diegeticAmmoCheckSec;
	ADSTransitionSec = CoreSpec.adsTransitionSec;
	WeaponWeightKg = CoreSpec.weaponWeightKg;
	ObstructionPullbackCm = CoreSpec.obstructionPullbackCm;

	DamageZones.Head = CoreSpec.damageZones.head;
	DamageZones.UpperTorso = CoreSpec.damageZones.upperTorso;
	DamageZones.LowerTorso = CoreSpec.damageZones.lowerTorso;
	DamageZones.Limb = CoreSpec.damageZones.limb;

	DamageFalloff.Reset();
	for (const p54::DamageFalloffPoint& Pt : CoreSpec.damageFalloff)
	{
		FP54DamageFalloffPoint OutPt;
		OutPt.DistanceM = Pt.distanceM;
		OutPt.Multiplier = Pt.multiplier;
		DamageFalloff.Add(OutPt);
	}

	Deadzone.HipfireMaxYawDeg = CoreSpec.deadzoneHipfire.yawDeg;
	Deadzone.HipfireMaxPitchDeg = CoreSpec.deadzoneHipfire.pitchDeg;
	Deadzone.ADSMaxYawDeg = CoreSpec.deadzoneADS.yawDeg;
	Deadzone.ADSMaxPitchDeg = CoreSpec.deadzoneADS.pitchDeg;

	RecoilProfile.TransSpringStiffness = CoreSpec.recoil.transSpringStiffness;
	RecoilProfile.TransSpringDamping = CoreSpec.recoil.transSpringDamping;
	RecoilProfile.RotSpringStiffness = CoreSpec.recoil.rotSpringStiffness;
	RecoilProfile.RotSpringDamping = CoreSpec.recoil.rotSpringDamping;
	RecoilProfile.KickBackCm = CoreSpec.recoil.kickBackCm;
	RecoilProfile.PitchKickDeg = CoreSpec.recoil.pitchKickDeg;
	RecoilProfile.YawKickMinDeg = CoreSpec.recoil.yawKickMinDeg;
	RecoilProfile.YawKickMaxDeg = CoreSpec.recoil.yawKickMaxDeg;
	RecoilProfile.RollSnapMinDeg = CoreSpec.recoil.rollSnapMinDeg;
	RecoilProfile.RollSnapMaxDeg = CoreSpec.recoil.rollSnapMaxDeg;
	RecoilProfile.CameraPunchPitchDeg = CoreSpec.recoil.cameraPunchPitchDeg;
	RecoilProfile.CameraPunchRollDeg = CoreSpec.recoil.cameraPunchRollDeg;
	RecoilProfile.ADSMultiplier = CoreSpec.recoil.adsMultiplier;
	RecoilProfile.CrouchMultiplier = CoreSpec.recoil.crouchMultiplier;
	RecoilProfile.ProneMultiplier = CoreSpec.recoil.proneMultiplier;
	RecoilProfile.BipodDeployedMultiplier = CoreSpec.recoil.bipodDeployedMultiplier;

	ExplosiveProfile.FuseDelayMinSec = CoreSpec.explosive.fuseDelayMinSec;
	ExplosiveProfile.FuseDelayMaxSec = CoreSpec.explosive.fuseDelayMaxSec;
	ExplosiveProfile.FuseDefaultSec = CoreSpec.explosive.fuseDefaultSec;
	ExplosiveProfile.YieldKgTNT = CoreSpec.explosive.yieldKgTNT;
	ExplosiveProfile.ShapedChargeJetVelocityMPS = CoreSpec.explosive.shapedChargeJetVelocityMPS;
	ExplosiveProfile.LethalBlastRadiusCm = CoreSpec.explosive.lethalBlastRadiusCm;
	ExplosiveProfile.InjuryBlastRadiusCm = CoreSpec.explosive.injuryBlastRadiusCm;
	ExplosiveProfile.TinnitusTriggerRadiusCm = CoreSpec.explosive.tinnitusTriggerRadiusCm;
	ExplosiveProfile.AIScatterDetectRadiusCm = CoreSpec.explosive.aiScatterDetectRadiusCm;
	ExplosiveProfile.BarbedWireClearRadiusCm = CoreSpec.explosive.barbedWireClearRadiusCm;
	ExplosiveProfile.BarricadeBreachRadiusCm = CoreSpec.explosive.barricadeBreachRadiusCm;
	ExplosiveProfile.CameraShockwavePunchDeg = CoreSpec.explosive.cameraShockwavePunchDeg;
	ExplosiveProfile.LensMudSplashRadiusCm = CoreSpec.explosive.lensMudSplashRadiusCm;
	ExplosiveProfile.IndoorOverpressureMultiplier = CoreSpec.explosive.indoorOverpressureMultiplier;
	ExplosiveProfile.AntiArmorDirectDamage = CoreSpec.explosive.antiArmorDirectDamage;
	ExplosiveProfile.AntiAircraftDamage = CoreSpec.explosive.antiAircraftDamage;
	ExplosiveProfile.bSelfBlastSurvivalRequiresBraceOrRelease = CoreSpec.explosive.selfBlastSurvivalRequiresBraceOrRelease;

	EmplacedTurretProfile.TraverseSpeedDegPerSec = CoreSpec.emplacedTurret.traverseSpeedDegPerSec;
	EmplacedTurretProfile.ElevationSpeedDegPerSec = CoreSpec.emplacedTurret.elevationSpeedDegPerSec;
	EmplacedTurretProfile.ElevationMinDeg = CoreSpec.emplacedTurret.elevationMinDeg;
	EmplacedTurretProfile.ElevationMaxDeg = CoreSpec.emplacedTurret.elevationMaxDeg;
	EmplacedTurretProfile.TraverseArcDeg = CoreSpec.emplacedTurret.traverseArcDeg;
	EmplacedTurretProfile.HandwheelInertiaSec = CoreSpec.emplacedTurret.handwheelInertiaSec;
	EmplacedTurretProfile.BarrelOverheatThresholdRounds = CoreSpec.emplacedTurret.barrelOverheatThresholdRounds;
	EmplacedTurretProfile.BarrelHeatPerRound = CoreSpec.emplacedTurret.barrelHeatPerRound;
	EmplacedTurretProfile.PassiveCoolRatePerSec = CoreSpec.emplacedTurret.passiveCoolRatePerSec;
	EmplacedTurretProfile.WetRagCoolRatePerSec = CoreSpec.emplacedTurret.wetRagCoolRatePerSec;
	EmplacedTurretProfile.bCrewLoaderSeatAssisted = CoreSpec.emplacedTurret.crewLoaderSeatAssisted;

	NearMissImpulsePlayer = CoreSpec.suppression.nearMissImpulsePlayer;
	NearMissImpulseAI = CoreSpec.suppression.nearMissImpulseAI;
	WhizRadiusPlayerCm = CoreSpec.suppression.whizRadiusPlayerCm;
	WhizRadiusAICm = CoreSpec.suppression.whizRadiusAICm;

	LoudnessDb = CoreSpec.acoustics.loudnessDb;
	AIHearingRadiusM = CoreSpec.acoustics.aiHearingRadiusM;
	AudioEvents.Fire = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodFireEvent.c_str());
	AudioEvents.BoltCycle = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodBoltCycleEvent.c_str());
	AudioEvents.ReloadEmpty = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodReloadEmptyEvent.c_str());
	AudioEvents.ReloadTactical = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodReloadTacticalEvent.c_str());
	AudioEvents.AmmoCheck = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodAmmoCheckEvent.c_str());
	AudioEvents.DryFire = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodDryFireEvent.c_str());
	AudioEvents.ShellDrop = UTF8_TO_TCHAR(CoreSpec.acoustics.fmodShellDropEvent.c_str());
}

p54::WeaponSpec UP54WeaponDataAsset::ToCoreWeaponSpec() const
{
	p54::WeaponSpec Spec;
	Spec.weaponId = TCHAR_TO_UTF8(*WeaponId.ToString());
	Spec.displayName = TCHAR_TO_UTF8(*DisplayName.ToString());
	Spec.displayNameVI = TCHAR_TO_UTF8(*DisplayNameVI);
	Spec.category = P54WeaponDataDetail::ToCoreCategory(WeaponCategory);
	Spec.isFirearm = bIsFirearm;
	Spec.isExplosiveOrdnance = bIsExplosiveOrdnance;
	Spec.isEmplaced = bIsEmplaced;
	Spec.bipodSupported = bBipodSupported;
	Spec.playerUsable = bPlayerUsable;
	Spec.verticalSlicePlayerUsable = bVerticalSlicePlayerUsable;
	Spec.aiUsable = bAIUsable;
	Spec.caliberId = TCHAR_TO_UTF8(*Caliber.ToString());
	Spec.caliber = p54::ParseCaliberType(Spec.caliberId);

	for (const EP54FireMode Mode : FireModes)
	{
		Spec.fireModes.push_back(P54WeaponDataDetail::ToCoreFireMode(Mode));
	}

	Spec.openBolt = bOpenBolt;
	Spec.chamberRoundSupported = bChamberRoundSupported;
	Spec.diegeticCheckAction = TCHAR_TO_UTF8(*DiegeticCheckAction);
	Spec.chaosDestructionTag = TCHAR_TO_UTF8(*ChaosDestructionTag);

	Spec.muzzleVelocityMPS = MuzzleVelocityMPS;
	Spec.throwVelocityMPS = ThrowVelocityMPS;
	Spec.underhandThrowVelocityMPS = UnderhandThrowVelocityMPS;
	Spec.chargeThrustVelocityMPS = ChargeThrustVelocityMPS;
	Spec.placementSlideVelocityMPS = PlacementSlideVelocityMPS;
	Spec.ballistics.airDragCoeff = AirDragCoeff;
	Spec.ballistics.zeroRangeM = ZeroRangeM;
	Spec.ballistics.supersonic = bSupersonic;
	Spec.ballistics.muzzleFlashIntensity = MuzzleFlashIntensity;
	Spec.ballistics.smokePerShot = SmokePerShot;
	Spec.ballistics.tracerEveryNRounds = TracerEveryNRounds;

	Spec.rpm = RPM;
	Spec.minTimeBetweenShotsSec = MinTimeBetweenShotsSec;
	Spec.magCapacity = MagCapacity;
	Spec.carryReserveRounds = CarryReserveRounds;
	Spec.penetrationPowerCm = PenetrationPowerCm;
	Spec.armorPenetrationRhaCm = ArmorPenetrationRhaCm;

	Spec.boltCycleSec = BoltCycleSec;
	Spec.reloadEmptySec = ReloadEmptySec;
	Spec.reloadTacticalSec = ReloadTacticalSec;
	Spec.reloadPerRoundSec = ReloadPerRoundSec;
	Spec.reloadOpenCloseOverheadSec = ReloadOpenCloseOverheadSec;
	Spec.diegeticAmmoCheckSec = DiegeticAmmoCheckSec;
	Spec.adsTransitionSec = ADSTransitionSec;
	Spec.weaponWeightKg = WeaponWeightKg;
	Spec.obstructionPullbackCm = ObstructionPullbackCm;

	Spec.damageZones.head = DamageZones.Head;
	Spec.damageZones.torso = DamageZones.UpperTorso;
	Spec.damageZones.upperTorso = DamageZones.UpperTorso;
	Spec.damageZones.lowerTorso = DamageZones.LowerTorso;
	Spec.damageZones.limb = DamageZones.Limb;

	for (const FP54DamageFalloffPoint& Pt : DamageFalloff)
	{
		Spec.damageFalloff.push_back({Pt.DistanceM, Pt.Multiplier});
	}

	Spec.deadzoneHipfire.yawDeg = Deadzone.HipfireMaxYawDeg;
	Spec.deadzoneHipfire.pitchDeg = Deadzone.HipfireMaxPitchDeg;
	Spec.deadzoneADS.yawDeg = Deadzone.ADSMaxYawDeg;
	Spec.deadzoneADS.pitchDeg = Deadzone.ADSMaxPitchDeg;

	Spec.recoil.transSpringStiffness = RecoilProfile.TransSpringStiffness;
	Spec.recoil.transSpringDamping = RecoilProfile.TransSpringDamping;
	Spec.recoil.rotSpringStiffness = RecoilProfile.RotSpringStiffness;
	Spec.recoil.rotSpringDamping = RecoilProfile.RotSpringDamping;
	Spec.recoil.kickBackCm = RecoilProfile.KickBackCm;
	Spec.recoil.pitchKickDeg = RecoilProfile.PitchKickDeg;
	Spec.recoil.yawKickMinDeg = RecoilProfile.YawKickMinDeg;
	Spec.recoil.yawKickMaxDeg = RecoilProfile.YawKickMaxDeg;
	Spec.recoil.rollSnapMinDeg = RecoilProfile.RollSnapMinDeg;
	Spec.recoil.rollSnapMaxDeg = RecoilProfile.RollSnapMaxDeg;
	Spec.recoil.cameraPunchPitchDeg = RecoilProfile.CameraPunchPitchDeg;
	Spec.recoil.cameraPunchRollDeg = RecoilProfile.CameraPunchRollDeg;
	Spec.recoil.adsMultiplier = RecoilProfile.ADSMultiplier;
	Spec.recoil.crouchMultiplier = RecoilProfile.CrouchMultiplier;
	Spec.recoil.proneMultiplier = RecoilProfile.ProneMultiplier;
	Spec.recoil.bipodDeployedMultiplier = RecoilProfile.BipodDeployedMultiplier;

	Spec.explosive.fuseDelayMinSec = ExplosiveProfile.FuseDelayMinSec;
	Spec.explosive.fuseDelayMaxSec = ExplosiveProfile.FuseDelayMaxSec;
	Spec.explosive.fuseDefaultSec = ExplosiveProfile.FuseDefaultSec;
	Spec.explosive.yieldKgTNT = ExplosiveProfile.YieldKgTNT;
	Spec.explosive.shapedChargeJetVelocityMPS = ExplosiveProfile.ShapedChargeJetVelocityMPS;
	Spec.explosive.lethalBlastRadiusCm = ExplosiveProfile.LethalBlastRadiusCm;
	Spec.explosive.injuryBlastRadiusCm = ExplosiveProfile.InjuryBlastRadiusCm;
	Spec.explosive.tinnitusTriggerRadiusCm = ExplosiveProfile.TinnitusTriggerRadiusCm;
	Spec.explosive.aiScatterDetectRadiusCm = ExplosiveProfile.AIScatterDetectRadiusCm;
	Spec.explosive.barbedWireClearRadiusCm = ExplosiveProfile.BarbedWireClearRadiusCm;
	Spec.explosive.barricadeBreachRadiusCm = ExplosiveProfile.BarricadeBreachRadiusCm;
	Spec.explosive.cameraShockwavePunchDeg = ExplosiveProfile.CameraShockwavePunchDeg;
	Spec.explosive.lensMudSplashRadiusCm = ExplosiveProfile.LensMudSplashRadiusCm;
	Spec.explosive.indoorOverpressureMultiplier = ExplosiveProfile.IndoorOverpressureMultiplier;
	Spec.explosive.antiArmorDirectDamage = ExplosiveProfile.AntiArmorDirectDamage;
	Spec.explosive.antiAircraftDamage = ExplosiveProfile.AntiAircraftDamage;
	Spec.explosive.selfBlastSurvivalRequiresBraceOrRelease = ExplosiveProfile.bSelfBlastSurvivalRequiresBraceOrRelease;

	Spec.emplacedTurret.traverseSpeedDegPerSec = EmplacedTurretProfile.TraverseSpeedDegPerSec;
	Spec.emplacedTurret.elevationSpeedDegPerSec = EmplacedTurretProfile.ElevationSpeedDegPerSec;
	Spec.emplacedTurret.elevationMinDeg = EmplacedTurretProfile.ElevationMinDeg;
	Spec.emplacedTurret.elevationMaxDeg = EmplacedTurretProfile.ElevationMaxDeg;
	Spec.emplacedTurret.traverseArcDeg = EmplacedTurretProfile.TraverseArcDeg;
	Spec.emplacedTurret.handwheelInertiaSec = EmplacedTurretProfile.HandwheelInertiaSec;
	Spec.emplacedTurret.barrelOverheatThresholdRounds = EmplacedTurretProfile.BarrelOverheatThresholdRounds;
	Spec.emplacedTurret.barrelHeatPerRound = EmplacedTurretProfile.BarrelHeatPerRound;
	Spec.emplacedTurret.passiveCoolRatePerSec = EmplacedTurretProfile.PassiveCoolRatePerSec;
	Spec.emplacedTurret.wetRagCoolRatePerSec = EmplacedTurretProfile.WetRagCoolRatePerSec;
	Spec.emplacedTurret.crewLoaderSeatAssisted = EmplacedTurretProfile.bCrewLoaderSeatAssisted;

	Spec.suppression.nearMissImpulsePlayer = NearMissImpulsePlayer;
	Spec.suppression.nearMissImpulseAI = NearMissImpulseAI;
	Spec.suppression.whizRadiusPlayerCm = WhizRadiusPlayerCm;
	Spec.suppression.whizRadiusAICm = WhizRadiusAICm;

	Spec.acoustics.loudnessDb = LoudnessDb;
	Spec.acoustics.aiHearingRadiusM = AIHearingRadiusM;
	Spec.acoustics.fmodFireEvent = TCHAR_TO_UTF8(*AudioEvents.Fire);
	Spec.acoustics.fmodBoltCycleEvent = TCHAR_TO_UTF8(*AudioEvents.BoltCycle);
	Spec.acoustics.fmodReloadEmptyEvent = TCHAR_TO_UTF8(*AudioEvents.ReloadEmpty);
	Spec.acoustics.fmodReloadTacticalEvent = TCHAR_TO_UTF8(*AudioEvents.ReloadTactical);
	Spec.acoustics.fmodAmmoCheckEvent = TCHAR_TO_UTF8(*AudioEvents.AmmoCheck);
	Spec.acoustics.fmodDryFireEvent = TCHAR_TO_UTF8(*AudioEvents.DryFire);
	Spec.acoustics.fmodShellDropEvent = TCHAR_TO_UTF8(*AudioEvents.ShellDrop);

	return Spec;
}

bool UP54WeaponDataAsset::LoadWeaponFromJsonFile(
	const FString& RelativeOrAbsJsonPath,
	FName TargetWeaponId,
	FString& OutError)
{
	const FString ResolvedPath = ResolveDataFilePath(RelativeOrAbsJsonPath);
	FString JsonContent;
	if (!FFileHelper::LoadFileToString(JsonContent, *ResolvedPath))
	{
		OutError = FString::Printf(TEXT("Failed to read weapon JSON file: %s"), *ResolvedPath);
		UE_LOG(LogProject54Ballistics, Error, TEXT("%s"), *OutError);
		return false;
	}

	p54::WeaponDatabase Db;
	const p54::JsonLoadResult LoadRes =
		p54::JsonDataLoader::LoadWeaponDatabaseFromString(TCHAR_TO_UTF8(*JsonContent), Db);
	if (!LoadRes.success)
	{
		OutError = UTF8_TO_TCHAR(LoadRes.errorMessage.c_str());
		UE_LOG(LogProject54Ballistics, Error, TEXT("Weapon JSON parse error (%s): %s"), *ResolvedPath, *OutError);
		return false;
	}

	const std::string TargetKey = TCHAR_TO_UTF8(*TargetWeaponId.ToString());
	const p54::WeaponSpec* Found = Db.FindById(TargetKey);
	if (!Found)
	{
		OutError = FString::Printf(TEXT("WeaponId '%s' not found in %s"), *TargetWeaponId.ToString(), *ResolvedPath);
		UE_LOG(LogProject54Ballistics, Warning, TEXT("%s"), *OutError);
		return false;
	}

	PopulateFromCoreSpec(*Found);
	return ValidateBallisticInvariants(OutError);
}

bool UP54WeaponDataAsset::LoadAllWeaponsFromJsonFile(
	UObject* Outer,
	const FString& RelativeOrAbsJsonPath,
	TMap<FName, UP54WeaponDataAsset*>& OutWeapons,
	FString& OutError)
{
	OutWeapons.Reset();
	const FString ResolvedPath = ResolveDataFilePath(RelativeOrAbsJsonPath);
	FString JsonContent;
	if (!FFileHelper::LoadFileToString(JsonContent, *ResolvedPath))
	{
		OutError = FString::Printf(TEXT("Failed to read campaign weapon JSON: %s"), *ResolvedPath);
		UE_LOG(LogProject54Ballistics, Error, TEXT("%s"), *OutError);
		return false;
	}

	p54::WeaponDatabase Db;
	const p54::JsonLoadResult LoadRes =
		p54::JsonDataLoader::LoadWeaponDatabaseFromString(TCHAR_TO_UTF8(*JsonContent), Db);
	if (!LoadRes.success)
	{
		OutError = UTF8_TO_TCHAR(LoadRes.errorMessage.c_str());
		UE_LOG(LogProject54Ballistics, Error, TEXT("Campaign weapon JSON parse error: %s"), *OutError);
		return false;
	}

	UObject* AssetOuter = Outer ? Outer : GetTransientPackage();
	for (const p54::WeaponSpec& Spec : Db.weapons)
	{
		UP54WeaponDataAsset* Asset = NewObject<UP54WeaponDataAsset>(AssetOuter);
		Asset->PopulateFromCoreSpec(Spec);

		FString ValidationError;
		if (!Asset->ValidateBallisticInvariants(ValidationError))
		{
			OutError = ValidationError;
			UE_LOG(LogProject54Ballistics, Error, TEXT("Weapon invariant failure: %s"), *OutError);
			return false;
		}
		OutWeapons.Add(Asset->WeaponId, Asset);
	}

	UE_LOG(
		LogProject54Ballistics,
		Log,
		TEXT("Loaded %d data-driven weapon specs cleanly from %s."),
		OutWeapons.Num(),
		*ResolvedPath);
	return OutWeapons.Num() > 0;
}

bool UP54WeaponDataAsset::ValidateBallisticInvariants(FString& OutErrorMessage) const
{
	if (WeaponId.IsNone())
	{
		OutErrorMessage = TEXT("WeaponId cannot be None.");
		return false;
	}
	if (MagCapacity <= 0)
	{
		OutErrorMessage = FString::Printf(TEXT("%s: MagCapacity (%d) must be > 0."), *WeaponId.ToString(), MagCapacity);
		return false;
	}

	if (bIsFirearm)
	{
		if (WeaponCategory == EP54WeaponCategory::PistolSidearm)
		{
			if (MuzzleVelocityMPS < 250.0f || MuzzleVelocityMPS > 400.0f)
			{
				OutErrorMessage = FString::Printf(
					TEXT("%s: Pistol MuzzleVelocityMPS (%.1f) outside [250, 400]."),
					*WeaponId.ToString(), MuzzleVelocityMPS);
				return false;
			}
		}
		else if (WeaponCategory == EP54WeaponCategory::EmplacedAutocannon)
		{
			if (MuzzleVelocityMPS < 750.0f || MuzzleVelocityMPS > 950.0f)
			{
				OutErrorMessage = FString::Printf(
					TEXT("%s: Autocannon MuzzleVelocityMPS (%.1f) outside [750, 950]."),
					*WeaponId.ToString(), MuzzleVelocityMPS);
				return false;
			}
		}
		else if (MuzzleVelocityMPS < 350.0f || MuzzleVelocityMPS > 850.0f)
		{
			OutErrorMessage = FString::Printf(
				TEXT("%s: Small-arms MuzzleVelocityMPS (%.1f) outside [350, 850]."),
				*WeaponId.ToString(), MuzzleVelocityMPS);
			return false;
		}
	}

	const float ZetaTrans = p54::SpringRecoilSolver::ComputeDampingRatio(
		RecoilProfile.TransSpringStiffness, RecoilProfile.TransSpringDamping);
	const float ZetaRot = p54::SpringRecoilSolver::ComputeDampingRatio(
		RecoilProfile.RotSpringStiffness, RecoilProfile.RotSpringDamping);

	if (!p54::SpringRecoilSolver::IsDampingRatioValid(ZetaTrans) ||
		!p54::SpringRecoilSolver::IsDampingRatioValid(ZetaRot))
	{
		OutErrorMessage = FString::Printf(
			TEXT("%s: Spring damping ratio out of [0.55, 1.15] (zetaT=%.3f, zetaR=%.3f)."),
			*WeaponId.ToString(), ZetaTrans, ZetaRot);
		return false;
	}

	if (!p54::SpringRecoilSolver::IsSchurCohnStable(RecoilProfile.TransSpringStiffness, RecoilProfile.TransSpringDamping, 0.05f) ||
		!p54::SpringRecoilSolver::IsSchurCohnStable(RecoilProfile.RotSpringStiffness, RecoilProfile.RotSpringDamping, 0.05f))
	{
		OutErrorMessage = FString::Printf(
			TEXT("%s: Spring solver fails Schur-Cohn stability at 20 FPS (dt=0.05s)."),
			*WeaponId.ToString());
		return false;
	}

	if (Deadzone.ADSMaxYawDeg >= Deadzone.HipfireMaxYawDeg ||
		Deadzone.ADSMaxPitchDeg >= Deadzone.HipfireMaxPitchDeg ||
		Deadzone.ADSMaxYawDeg > 3.0f)
	{
		OutErrorMessage = FString::Printf(
			TEXT("%s: Invalid Free-Aim Deadzone bounds (ADS %.2fx%.2f vs Hip %.2fx%.2f)."),
			*WeaponId.ToString(),
			Deadzone.ADSMaxYawDeg, Deadzone.ADSMaxPitchDeg,
			Deadzone.HipfireMaxYawDeg, Deadzone.HipfireMaxPitchDeg);
		return false;
	}

	return true;
}

float UP54WeaponDataAsset::GetNominalProjectileMassKg() const
{
	const p54::CaliberType CoreCal = p54::ParseCaliberType(TCHAR_TO_UTF8(*Caliber.ToString()));
	switch (CoreCal)
	{
		case p54::CaliberType::Caliber_9x19mm:              return 0.0080f;
		case p54::CaliberType::Caliber_762x25mm:            return 0.0055f;
		case p54::CaliberType::Caliber_762x33mm:            return 0.0071f;
		case p54::CaliberType::Caliber_765x17mm:            return 0.0046f;
		case p54::CaliberType::Caliber_762x54mmR:           return 0.0096f;
		case p54::CaliberType::Caliber_75x54mm:             return 0.0090f;
		case p54::CaliberType::Caliber_37x252mmSR:          return 0.7320f;
		case p54::CaliberType::Caliber_HEAT_ShapedCharge:   return 3.0000f;
		case p54::CaliberType::Caliber_HE_Bangalore_Breach: return 4.8000f;
		case p54::CaliberType::Caliber_HE_TNT:              return 0.2600f;
		default:                                            return 0.0085f;
	}
}

// =============================================================================
// UP54PenetrationMatrixDataAsset
// =============================================================================

UP54PenetrationMatrixDataAsset::UP54PenetrationMatrixDataAsset()
{
	// Default 1:1 physical surface mapping synchronized with Config/DefaultEngine.ini
	PhysicalSurfaceMap.Add(SurfaceType1, EP54SurfaceType::Wood);
	PhysicalSurfaceMap.Add(SurfaceType2, EP54SurfaceType::ColonialBrick);
	PhysicalSurfaceMap.Add(SurfaceType3, EP54SurfaceType::WetMudSandbag);
	PhysicalSurfaceMap.Add(SurfaceType4, EP54SurfaceType::BunkerConcrete);
	PhysicalSurfaceMap.Add(SurfaceType5, EP54SurfaceType::CorrugatedIron);
	PhysicalSurfaceMap.Add(SurfaceType6, EP54SurfaceType::ColonialPlasterBrick_1946);
	PhysicalSurfaceMap.Add(SurfaceType7, EP54SurfaceType::BarricadeTimberFurniture);
	PhysicalSurfaceMap.Add(SurfaceType8, EP54SurfaceType::LightTankArmor_M24);
}

bool UP54PenetrationMatrixDataAsset::ReloadFromJsonFile(const FString& RelativeOrAbsJsonPath, FString& OutError)
{
	const FString TargetPath = RelativeOrAbsJsonPath.IsEmpty() ? SourceJsonRelativePath : RelativeOrAbsJsonPath;
	const FString ResolvedPath = UP54WeaponDataAsset::ResolveDataFilePath(TargetPath);

	FString JsonContent;
	if (!FFileHelper::LoadFileToString(JsonContent, *ResolvedPath))
	{
		OutError = FString::Printf(TEXT("Failed to read penetration-matrix JSON: %s"), *ResolvedPath);
		UE_LOG(LogProject54Ballistics, Error, TEXT("%s"), *OutError);
		return false;
	}

	const p54::JsonLoadResult Res =
		p54::JsonDataLoader::LoadPenetrationMatrixFromString(TCHAR_TO_UTF8(*JsonContent), CachedCoreMatrix);
	if (!Res.success)
	{
		OutError = UTF8_TO_TCHAR(Res.errorMessage.c_str());
		UE_LOG(LogProject54Ballistics, Error, TEXT("Penetration-matrix parse failure: %s"), *OutError);
		bMatrixLoaded = false;
		return false;
	}

	bMatrixLoaded = true;
	UE_LOG(
		LogProject54Ballistics,
		Log,
		TEXT("Loaded penetration-matrix.json (%d surfaces, %d prop mappings) from %s."),
		static_cast<int32>(CachedCoreMatrix.surfaces.size()),
		static_cast<int32>(CachedCoreMatrix.propMappings.size()),
		*ResolvedPath);
	return true;
}

EP54SurfaceType UP54PenetrationMatrixDataAsset::ResolveSurfaceType(EPhysicalSurface PhysSurface) const
{
	if (const EP54SurfaceType* Found = PhysicalSurfaceMap.Find(PhysSurface))
	{
		return *Found;
	}
	return EP54SurfaceType::None;
}

EP54SurfaceType UP54PenetrationMatrixDataAsset::ResolveSurfaceTypeFromPropTag(FName PropMaterialTag) const
{
	if (PropMaterialTag.IsNone())
	{
		return EP54SurfaceType::None;
	}

	const std::string TagStr = TCHAR_TO_UTF8(*PropMaterialTag.ToString());
	const auto It = CachedCoreMatrix.propMappings.find(TagStr);
	if (It != CachedCoreMatrix.propMappings.end())
	{
		return FromCoreSurfaceType(It->second.surfaceType);
	}

	return FromCoreSurfaceType(p54::ParseSurfaceType(TagStr));
}

UMaterialInterface* UP54PenetrationMatrixDataAsset::ResolveImpactDecalMaterial(
	EP54SurfaceType Surface,
	bool bIsExit) const
{
	const auto& Map = bIsExit ? ExitDecalMaterials : ImpactDecalMaterials;
	if (const TSoftObjectPtr<UMaterialInterface>* Found = Map.Find(Surface))
	{
		return Found->LoadSynchronous();
	}
	if (bIsExit)
	{
		if (const TSoftObjectPtr<UMaterialInterface>* Fallback = ImpactDecalMaterials.Find(Surface))
		{
			return Fallback->LoadSynchronous();
		}
	}
	return nullptr;
}

UNiagaraSystem* UP54PenetrationMatrixDataAsset::ResolveImpactVFX(
	EP54SurfaceType Surface,
	bool bIsExit) const
{
	const auto& Map = bIsExit ? ExitNiagaraVFX : ImpactNiagaraVFX;
	if (const TSoftObjectPtr<UNiagaraSystem>* Found = Map.Find(Surface))
	{
		return Found->LoadSynchronous();
	}
	return nullptr;
}
