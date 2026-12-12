#include "BallisticsSolver.h"
#include "FreeAimController.h"
#include "HealthSuppression.h"
#include "JsonDataLoader.h"
#include "SpringRecoilSolver.h"
#include "WeaponStateMachine.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

namespace {

int gTestsRun = 0;
int gTestsFailed = 0;

void ExpectImpl(bool condition, const char* expr, const char* file, int line, const std::string& detail = "") {
    ++gTestsRun;
    if (!condition) {
        ++gTestsFailed;
        std::cerr << "[FAIL] " << file << ":" << line << " -> (" << expr << ")";
        if (!detail.empty()) {
            std::cerr << " | " << detail;
        }
        std::cerr << "\n";
    }
}

#define EXPECT_TRUE(cond) ExpectImpl((cond), #cond, __FILE__, __LINE__)
#define EXPECT_NEAR(a, b, eps) \
    ExpectImpl(std::fabs((a) - (b)) <= (eps), #a " ~= " #b, __FILE__, __LINE__, \
               "actual=" + std::to_string(a) + " expected=" + std::to_string(b))

std::string DataPath(const std::string& filename) {
    return std::string(PROJECT54_DESIGN_DATA_DIR) + "/" + filename;
}

// Pure-C++ mock single vertical wall perpendicular to X axis for swept trace tests
class SingleSlabWallQuery final : public p54::IBallisticWorldQuery {
public:
    SingleSlabWallQuery(float frontXCm, float thicknessCm, p54::SurfaceType surface, std::string propTag = "")
        : frontX_(frontXCm), backX_(frontXCm + thicknessCm), surface_(surface), propTag_(std::move(propTag)) {}

    p54::BallisticTraceHit LineTrace(const p54::Vec3& startCm, const p54::Vec3& endCm) const override {
        p54::BallisticTraceHit hit;
        const float dx = endCm.x - startCm.x;
        if (std::fabs(dx) < 1e-6f) {
            return hit;
        }

        // Forward trace hits front face at frontX_; backward exit trace hits back face at backX_
        const float targetPlane = (dx > 0.0f) ? frontX_ : backX_;
        const float t = (targetPlane - startCm.x) / dx;
        if (t >= 0.0f && t <= 1.0f) {
            hit.hit = true;
            hit.hitPointCm = startCm + (endCm - startCm) * t;
            hit.hitNormal = (dx > 0.0f) ? p54::Vec3{-1.0f, 0.0f, 0.0f} : p54::Vec3{1.0f, 0.0f, 0.0f};
            hit.distanceCm = (hit.hitPointCm - startCm).Length();
            hit.surfaceType = surface_;
            hit.propMaterialTag = propTag_;
        }
        return hit;
    }

private:
    float frontX_;
    float backX_;
    p54::SurfaceType surface_;
    std::string propTag_;
};

// -----------------------------------------------------------------------------
// 1. Upstream JSON Contract & Zero-Hardcoded-Stats Verification
// -----------------------------------------------------------------------------
void TestJsonDataContracts(p54::WeaponDatabase& outDb, p54::PenetrationMatrix& outMatrix) {
    const auto wRes = p54::JsonDataLoader::LoadWeaponDatabaseFromFile(DataPath("weapons-1954-hill-a1.json"), outDb);
    EXPECT_TRUE(wRes.success);
    EXPECT_TRUE(outDb.invariants.spawnFromCameraCenter == false);
    EXPECT_NEAR(outDb.invariants.gravityCmPerSecSq, -980.0f, 1e-3f);
    EXPECT_NEAR(outDb.invariants.maxSubstepDtSec, 0.008333f, 1e-5f);

    int playerUsableCount = 0;
    int enemyOnlyCount = 0;
    for (const auto& w : outDb.weapons) {
        if (w.playerUsable) ++playerUsableCount;
        else ++enemyOnlyCount;

        if (w.isFirearm) {
            EXPECT_TRUE(w.muzzleVelocityMPS >= 350.0f && w.muzzleVelocityMPS <= 850.0f);
            EXPECT_TRUE(w.magCapacity > 0);
        }
        // Verify damping ratio zeta strictly in [0.55, 1.15] for BOTH trans & rot springs
        const float zTrans = p54::SpringRecoilSolver::ComputeDampingRatio(
            w.recoil.transSpringStiffness, w.recoil.transSpringDamping);
        const float zRot = p54::SpringRecoilSolver::ComputeDampingRatio(
            w.recoil.rotSpringStiffness, w.recoil.rotSpringDamping);
        EXPECT_TRUE(p54::SpringRecoilSolver::IsDampingRatioValid(zTrans));
        EXPECT_TRUE(p54::SpringRecoilSolver::IsDampingRatioValid(zRot));

        // Verify Schur-Cohn stability at MaxSubstepDt AND unsubstepped 20 FPS spike
        EXPECT_TRUE(p54::SpringRecoilSolver::IsSchurCohnStable(
            w.recoil.transSpringStiffness, w.recoil.transSpringDamping, p54::kMaxSubstepDtSec));
        EXPECT_TRUE(p54::SpringRecoilSolver::IsSchurCohnStable(
            w.recoil.transSpringStiffness, w.recoil.transSpringDamping, 0.05f));

        // Verify ADS deadzone strictly tighter than Hipfire deadzone
        EXPECT_TRUE(w.deadzoneADS.yawDeg < w.deadzoneHipfire.yawDeg);
        EXPECT_TRUE(w.deadzoneADS.pitchDeg < w.deadzoneHipfire.pitchDeg);
        EXPECT_TRUE(w.deadzoneADS.yawDeg <= 3.0f);
    }
    EXPECT_TRUE(playerUsableCount == 4);
    EXPECT_TRUE(enemyOnlyCount == 1);
    EXPECT_TRUE(outDb.FindById("WPN_MosinM44") != nullptr);
    EXPECT_TRUE(outDb.FindById("WPN_MAT49") != nullptr);
    EXPECT_TRUE(outDb.FindById("WPN_PPSh41") != nullptr);
    EXPECT_TRUE(outDb.FindById("WPN_OF37_ThuPhao") != nullptr);
    EXPECT_TRUE(outDb.FindById("WPN_MAS36") != nullptr && !outDb.FindById("WPN_MAS36")->playerUsable);

    const auto pRes = p54::JsonDataLoader::LoadPenetrationMatrixFromFile(DataPath("penetration-matrix.json"), outMatrix);
    EXPECT_TRUE(pRes.success);
    EXPECT_NEAR(outMatrix.wetSandbagMinStopThicknessCm, 30.0f, 1e-3f);
    EXPECT_TRUE(outMatrix.concreteStopsAllSmallArms);
    EXPECT_TRUE(outMatrix.lightTankArmorStopsAllSmallArms);
    EXPECT_TRUE(outMatrix.surfaces.size() == 8);
    EXPECT_TRUE(outMatrix.FindSurface(p54::SurfaceType::ColonialPlasterBrick_1946) != nullptr);
    EXPECT_TRUE(outMatrix.FindSurface(p54::SurfaceType::BarricadeTimberFurniture) != nullptr);
    EXPECT_TRUE(outMatrix.FindSurface(p54::SurfaceType::LightTankArmor_M24) != nullptr);

    // Full-campaign 12-weapon contract verification (weapons-full-campaign-1946-1954.json)
    p54::WeaponDatabase fullDb;
    const auto fullRes = p54::JsonDataLoader::LoadWeaponDatabaseFromFile(
        DataPath("weapons-full-campaign-1946-1954.json"), fullDb);
    EXPECT_TRUE(fullRes.success);
    EXPECT_TRUE(fullDb.weapons.size() == 12);

    const auto* bomBaCang = fullDb.FindById("WPN_BomBaCang");
    const auto* bangalore = fullDb.FindById("WPN_BangaloreTorpedo");
    const auto* aa37 = fullDb.FindById("WPN_AA37mm_M1939");
    EXPECT_TRUE(bomBaCang != nullptr && bomBaCang->category == p54::WeaponCategory::AntiArmorLungeMine);
    EXPECT_TRUE(bangalore != nullptr && bangalore->category == p54::WeaponCategory::BreachingCharge);
    EXPECT_TRUE(aa37 != nullptr && aa37->category == p54::WeaponCategory::EmplacedAutocannon);
    EXPECT_NEAR(aa37->muzzleVelocityMPS, 880.0f, 1e-2f);
    EXPECT_NEAR(bomBaCang->armorPenetrationRhaCm, 15.0f, 1e-2f);
    EXPECT_NEAR(bangalore->explosive.yieldKgTNT, 4.80f, 1e-2f);

    // Verify LightTankArmor_M24 blocks ALL infantry small arms while 37mm AA penetrates <= 4.6 cm RHA!
    const auto* mosinFull = fullDb.FindById("WPN_MosinM44");
    EXPECT_TRUE(mosinFull != nullptr);
    auto m44Tank = p54::BallisticsSolver::SpawnFromMuzzle(*mosinFull, {0.0f, 0.0f, 132.0f}, {1.0f, 0.0f, 0.0f}, 901u);
    const auto m44TankHit = p54::BallisticsSolver::ResolveSurfaceHit(
        m44Tank, outMatrix, p54::SurfaceType::LightTankArmor_M24, {2000.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 2.5f);
    EXPECT_TRUE(m44TankHit.outcome == p54::ImpactOutcome::Stopped);

    auto aa37Tank = p54::BallisticsSolver::SpawnFromMuzzle(*aa37, {0.0f, 0.0f, 150.0f}, {1.0f, 0.0f, 0.0f}, 902u);
    const auto aa37TankHit = p54::BallisticsSolver::ResolveSurfaceHit(
        aa37Tank, outMatrix, p54::SurfaceType::LightTankArmor_M24, {2000.0f, 0.0f, 150.0f}, {-1.0f, 0.0f, 0.0f}, 2.5f);
    EXPECT_TRUE(aa37TankHit.outcome == p54::ImpactOutcome::Penetrated);
    EXPECT_TRUE(aa37Tank.active);

    // Verify Bom Ba Cang & Bangalore Torpedo FSM direct ordnance deployment without soft-locks
    p54::WeaponStateMachine ordFsm;
    ordFsm.EquipWeapon(*bomBaCang, 1, 0);
    p54::WeaponInputState ordIn;
    ordIn.firePressed = true;
    const auto bomEv = ordFsm.Tick(ordIn, 0.016f);
    EXPECT_TRUE(bomEv.ordnanceDeployed && ordFsm.GetAmmoInMag() == 0);

    ordFsm.EquipWeapon(*bangalore, 1, 1);
    const auto bangEv = ordFsm.Tick(ordIn, 0.016f);
    EXPECT_TRUE(bangEv.ordnanceDeployed && ordFsm.GetAmmoInMag() == 0);
}

// -----------------------------------------------------------------------------
// 2. FreeAimController Tests at 120 FPS (dt=0.008s) and 20 FPS (dt=0.05s)
// -----------------------------------------------------------------------------
void TestFreeAimControllerForDt(const p54::WeaponSpec& mosin, const p54::WeaponSpec& mat49, float dt) {
    p54::FreeAimController ctrl;
    ctrl.ConfigureFromWeapon(mosin);

    // 2A. Exact angular input conservation across interior, 35% soft-rim & hard overflow
    const std::vector<p54::Vec2> sweeps = {
        {2.0f, 1.0f},    // interior (r < 0.65)
        {6.5f, 3.0f},    // enters outer 35% soft-rim (r > 0.65)
        {8.0f, 6.0f},    // exceeds ellipse -> hard overflow + soft-rim
        {-18.0f, -12.0f},// violent reverse whip across full ellipse
        {4.5f, -3.5f}
    };

    p54::Vec2 totalRawOverflow{0.0f, 0.0f};
    p54::Vec2 totalAppliedTorso{0.0f, 0.0f};
    bool observedSoftRim = false;

    for (const auto& delta : sweeps) {
        const p54::Vec2 before = ctrl.GetWeaponAimOffsetDeg();
        const auto out = ctrl.Tick({delta.x, delta.y, 0.0f}, dt);
        const p54::Vec2 after = out.weaponAimOffsetDeg;

        // Exact conservation: (after - before) + rawOverflow == delta
        EXPECT_NEAR((after.x - before.x) + out.rawOverflowDeg.x, delta.x, 1e-4f);
        EXPECT_NEAR((after.y - before.y) + out.rawOverflowDeg.y, delta.y, 1e-4f);

        // Strict elliptical clamp invariant: (yaw/MaxYaw)^2 + (pitch/MaxPitch)^2 <= 1.0001
        const float u = after.x / out.currentMaxYawDeg;
        const float v = after.y / out.currentMaxPitchDeg;
        EXPECT_TRUE((u * u + v * v) <= 1.0001f);
        EXPECT_TRUE(after.IsFinite() && out.appliedTorsoTurnDeg.IsFinite());

        if (out.softRimActive) observedSoftRim = true;
        totalRawOverflow += out.rawOverflowDeg;
        totalAppliedTorso += out.appliedTorsoTurnDeg;
    }
    EXPECT_TRUE(observedSoftRim);

    // 2B. Drain torso lag inertia & verify elastic auto-centering when mouse is stationary
    float prevMag = ctrl.GetWeaponAimOffsetDeg().Length();
    bool autoCenterTriggered = false;
    const int settleSteps = static_cast<int>(std::ceil(2.5f / dt));
    for (int i = 0; i < settleSteps; ++i) {
        const auto out = ctrl.Tick({0.0f, 0.0f, 0.0f}, dt);
        totalRawOverflow += out.rawOverflowDeg;
        totalAppliedTorso += out.appliedTorsoTurnDeg;
        if (out.autoCenterActive) autoCenterTriggered = true;
    }
    EXPECT_TRUE(autoCenterTriggered);
    EXPECT_TRUE(ctrl.GetWeaponAimOffsetDeg().Length() < prevMag * 0.25f);

    // Total smoothed torso turn + residual pending == total raw overflow (0 lost mouse samples!)
    const p54::Vec2 drained = totalAppliedTorso + ctrl.GetPendingTorsoTurnDeg();
    EXPECT_NEAR(drained.x, totalRawOverflow.x, 1e-3f);
    EXPECT_NEAR(drained.y, totalRawOverflow.y, 1e-3f);

    // 2C. ADS transition shrinks ellipse from +/-11x8 to +/-2.2x1.8 and pours excess into torso turn
    ctrl.Reset();
    ctrl.Tick({9.5f, 4.5f, 0.0f}, dt);
    p54::Vec2 adsOverflowAccum{0.0f, 0.0f};
    const int adsSteps = std::max(4, static_cast<int>(std::ceil(mosin.adsTransitionSec / dt)));
    for (int i = 1; i <= adsSteps; ++i) {
        const float alpha = static_cast<float>(i) / static_cast<float>(adsSteps);
        const auto out = ctrl.Tick({0.0f, 0.0f, alpha}, dt);
        adsOverflowAccum += out.rawOverflowDeg;
        const float u = out.weaponAimOffsetDeg.x / out.currentMaxYawDeg;
        const float v = out.weaponAimOffsetDeg.y / out.currentMaxPitchDeg;
        EXPECT_TRUE((u * u + v * v) <= 1.0001f);
    }
    EXPECT_TRUE(adsOverflowAccum.x > 6.5f);  // Excess from 9.5 -> <=2.2 poured into camera rotation!
    EXPECT_TRUE(std::fabs(ctrl.GetWeaponAimOffsetDeg().x) <= mosin.deadzoneADS.yawDeg + 1e-3f);

    // 2D. SMG ADS deadzone (+/-2.5 x +/-2.0) & NaN immunity
    ctrl.ConfigureFromWeapon(mat49);
    ctrl.Reset();
    const float nanVal = std::numeric_limits<float>::quiet_NaN();
    const auto nanOut = ctrl.Tick({nanVal, nanVal, 1.0f}, dt);
    EXPECT_TRUE(nanOut.weaponAimOffsetDeg.IsFinite());
    EXPECT_NEAR(nanOut.currentMaxYawDeg, 2.5f, 1e-3f);
    EXPECT_NEAR(nanOut.currentMaxPitchDeg, 2.0f, 1e-3f);
}

// -----------------------------------------------------------------------------
// 3. SpringRecoilSolver Tests at 120 FPS (dt=0.008s) and 20 FPS (dt=0.05s)
// -----------------------------------------------------------------------------
void TestSpringRecoilSolver(const p54::WeaponDatabase& db) {
    const auto* mosin = db.FindById("WPN_MosinM44");
    const auto* ppsh = db.FindById("WPN_PPSh41");
    EXPECT_TRUE(mosin != nullptr && ppsh != nullptr);

    auto runBurstAndMeasure = [](const p54::WeaponSpec& w, int shots, float dt, float comfortScale,
                                 float& outPeakKickBackCm, float& outPeakCamPitchDeg, float& outFinalResidual) {
        p54::SpringRecoilSolver solver(0x541954u);
        solver.ConfigureFromWeapon(w);

        p54::LocomotionCameraInput loco;
        loco.speedCmPerSec = 320.0f;
        loco.heartRateBPM = 128.0f;
        loco.suppression01 = 0.5f;
        loco.leanAlpha = 1.0f;
        loco.cameraStabilityMode = comfortScale;

        p54::RecoilFireContext fireCtx;
        fireCtx.stance = p54::Stance::Standing;
        fireCtx.adsAlpha = 0.0f;

        outPeakKickBackCm = 0.0f;
        outPeakCamPitchDeg = 0.0f;

        float fireTimer = 0.0f;
        int shotsFired = 0;
        const float fireInterval = std::max(0.0667f, w.minTimeBetweenShotsSec);
        const float totalDuration = static_cast<float>(shots) * fireInterval + 2.5f;
        const int steps = static_cast<int>(std::ceil(totalDuration / dt));

        for (int i = 0; i < steps; ++i) {
            if (shotsFired < shots && fireTimer <= 0.0f) {
                solver.ApplyFireImpulse(fireCtx);
                ++shotsFired;
                fireTimer = fireInterval;
            }
            fireTimer -= dt;

            const auto out = solver.Tick(dt, loco);
            EXPECT_TRUE(out.IsFinite());
            outPeakKickBackCm = std::max(outPeakKickBackCm, -out.weaponLocationOffsetCm.x);
            outPeakCamPitchDeg = std::max(outPeakCamPitchDeg, std::fabs(out.cameraRotationOffsetDeg.pitch));
            outFinalResidual = out.weaponLocationOffsetCm.Length();
        }
    };

    // 3A. Mosin M44 single-shot kickback peak & convergence parity between 120 FPS and 20 FPS
    float peakKick120 = 0.0f, peakCam120 = 0.0f, resid120 = 0.0f;
    float peakKick20 = 0.0f, peakCam20 = 0.0f, resid20 = 0.0f;
    runBurstAndMeasure(*mosin, 1, 0.008f, 1.0f, peakKick120, peakCam120, resid120);
    runBurstAndMeasure(*mosin, 1, 0.050f, 1.0f, peakKick20, peakCam20, resid20);

    // Peak kickback approximates M44's 6.2 cm spec and settles cleanly to ~0 within 2.5s
    EXPECT_TRUE(peakKick120 > 5.0f && peakKick120 < 7.2f);
    EXPECT_TRUE(peakKick20 > 4.2f && peakKick20 < 7.2f);
    EXPECT_TRUE(resid120 < 0.02f);
    EXPECT_TRUE(resid20 < 0.02f);

    // 3B. P0 CameraStabilityMode (0.15 Comfort vs 1.00 Authentic):
    // Camera shake drops drastically (~85% reduction), while 3D WEAPON RECOIL stays 100% IDENTICAL!
    float peakKickComfort = 0.0f, peakCamComfort = 0.0f, residComfort = 0.0f;
    runBurstAndMeasure(*mosin, 1, 0.008f, 0.15f, peakKickComfort, peakCamComfort, residComfort);
    EXPECT_NEAR(peakKickComfort, peakKick120, 1e-4f);  // 3D gun kickback unaffected!
    EXPECT_NEAR(peakCamComfort / peakCam120, 0.15f, 0.01f);  // Camera punch/bob scaled by 0.15!

    // 3C. PPSh-41 900 RPM 20-round sustained burst stress test at 120 FPS & 20 FPS (zero blowup!)
    float ppshKick120 = 0.0f, ppshCam120 = 0.0f, ppshResid120 = 0.0f;
    float ppshKick20 = 0.0f, ppshCam20 = 0.0f, ppshResid20 = 0.0f;
    runBurstAndMeasure(*ppsh, 20, 0.008f, 1.0f, ppshKick120, ppshCam120, ppshResid120);
    runBurstAndMeasure(*ppsh, 20, 0.050f, 1.0f, ppshKick20, ppshCam20, ppshResid20);
    EXPECT_TRUE(ppshKick120 > 2.0f && ppshKick120 < 12.0f);
    EXPECT_TRUE(ppshKick20 > 2.0f && ppshKick20 < 12.0f);
    EXPECT_TRUE(ppshResid120 < 0.02f);
    EXPECT_TRUE(ppshResid20 < 0.02f);
}

// -----------------------------------------------------------------------------
// 4. BallisticsSolver Tests (Gravity Drop, Swept Trace, Penetration Matrix 1:1)
// -----------------------------------------------------------------------------
void TestBallisticsSolver(const p54::WeaponDatabase& db, const p54::PenetrationMatrix& matrix) {
    const auto* mosin = db.FindById("WPN_MosinM44");
    const auto* mat49 = db.FindById("WPN_MAT49");
    const auto* ppsh = db.FindById("WPN_PPSh41");
    const auto* mas36 = db.FindById("WPN_MAS36");
    const auto* of37 = db.FindById("WPN_OF37_ThuPhao");
    EXPECT_TRUE(mosin && mat49 && ppsh && mas36 && of37);

    // 4A. Gravity (-980 cm/s^2) & air drag trajectory parity at 120 FPS vs 20 FPS
    const p54::Vec3 muzzle{0.0f, 0.0f, 132.0f};
    const p54::Vec3 forward{1.0f, 0.0f, 0.0f};
    auto p120 = p54::BallisticsSolver::SpawnFromMuzzle(*mosin, muzzle, forward, 101u);
    auto p20 = p54::BallisticsSolver::SpawnFromMuzzle(*mosin, muzzle, forward, 101u);
    EXPECT_TRUE(p120.active && p120.spawnedFromMuzzle);
    EXPECT_NEAR(p120.GetSpeedMPS(), 820.0f, 1e-2f);

    // Simulate 0.40s total flight (50 steps @ 0.008s vs 8 steps @ 0.05s)
    for (int i = 0; i < 50; ++i) p54::BallisticsSolver::StepFlight(p120, 0.008f);
    for (int i = 0; i < 8; ++i) p54::BallisticsSolver::StepFlight(p20, 0.050f);

    EXPECT_TRUE(p120.positionCm.IsFinite() && p20.positionCm.IsFinite());
    // Drop after 0.4s: 0.5 * 980 * 0.16 = ~78.4 cm -> Z ~= 132 - 78.4 = 53.6 cm
    EXPECT_NEAR(p120.positionCm.z, 53.6f, 3.0f);
    // Parity between 120 FPS & 20 FPS thanks to fixed substepping!
    EXPECT_NEAR(p120.positionCm.x, p20.positionCm.x, 15.0f);
    EXPECT_NEAR(p120.positionCm.z, p20.positionCm.z, 1.5f);
    EXPECT_TRUE(p120.GetSpeedMPS() < 820.0f && p120.GetSpeedMPS() > 700.0f);

    // 4B. P0 COVER INTEGRITY INVARIANT: >= 30 cm WetMudSandbag stops ALL small arms!
    const std::vector<const p54::WeaponSpec*> firearms = {mosin, mat49, ppsh, mas36};
    for (const auto* w : firearms) {
        auto projSandbag30 = p54::BallisticsSolver::SpawnFromMuzzle(*w, muzzle, forward, 202u);
        const auto res30 = p54::BallisticsSolver::ResolveSurfaceHit(
            projSandbag30, matrix, p54::SurfaceType::WetMudSandbag,
            {1000.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 30.0f);
        EXPECT_TRUE(res30.outcome == p54::ImpactOutcome::Stopped);
        EXPECT_TRUE(!projSandbag30.active);

        // BunkerConcrete stops ALL small arms at ANY perpendicular thickness (even 1 cm!)
        auto projConcrete = p54::BallisticsSolver::SpawnFromMuzzle(*w, muzzle, forward, 203u);
        const auto resConcrete = p54::BallisticsSolver::ResolveSurfaceHit(
            projConcrete, matrix, p54::SurfaceType::BunkerConcrete,
            {1000.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 1.0f);
        EXPECT_TRUE(resConcrete.outcome == p54::ImpactOutcome::Stopped);
        EXPECT_TRUE(!projConcrete.active);

        // CorrugatedIron 0.15 cm is pierced cleanly by ALL 4 calibers (-12% min per-pass loss -> 88% energy)
        auto projIron = p54::BallisticsSolver::SpawnFromMuzzle(*w, muzzle, forward, 204u);
        const auto resIron = p54::BallisticsSolver::ResolveSurfaceHit(
            projIron, matrix, p54::SurfaceType::CorrugatedIron,
            {1000.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 0.15f);
        EXPECT_TRUE(resIron.outcome == p54::ImpactOutcome::Penetrated);
        EXPECT_NEAR(resIron.retainedEnergyRatio, 0.88f, 1e-3f);
        EXPECT_TRUE(projIron.active);
    }

    // 4C. Pillbox 20 cm Wood Door: Mosin M44 penetrates (50% energy), MAT-49 & PPSh-41 STOP!
    {
        auto m44Door = p54::BallisticsSolver::SpawnFromMuzzle(*mosin, muzzle, forward, 301u);
        const auto resM44 = p54::BallisticsSolver::ResolveSurfaceHit(
            m44Door, matrix, p54::SurfaceType::Wood,
            {1500.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 20.0f);
        EXPECT_TRUE(resM44.outcome == p54::ImpactOutcome::Penetrated);
        EXPECT_NEAR(resM44.retainedEnergyRatio, 0.50f, 1e-3f);
        EXPECT_TRUE(resM44.deflectionAngleDeg <= 1.21f);
        EXPECT_TRUE(m44Door.active);

        auto matDoor = p54::BallisticsSolver::SpawnFromMuzzle(*mat49, muzzle, forward, 302u);
        const auto resMat = p54::BallisticsSolver::ResolveSurfaceHit(
            matDoor, matrix, p54::SurfaceType::Wood,
            {1500.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 20.0f);
        EXPECT_TRUE(resMat.outcome == p54::ImpactOutcome::Stopped);

        auto ppshDoor = p54::BallisticsSolver::SpawnFromMuzzle(*ppsh, muzzle, forward, 303u);
        const auto resPpsh = p54::BallisticsSolver::ResolveSurfaceHit(
            ppshDoor, matrix, p54::SurfaceType::Wood,
            {1500.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 20.0f);
        EXPECT_TRUE(resPpsh.outcome == p54::ImpactOutcome::Stopped);
    }

    // 4D. MaxPenetrationsPerProjectile == 2 enforced & Shallow Concrete Ricochet (< 20 deg)
    {
        auto multi = p54::BallisticsSolver::SpawnFromMuzzle(*mosin, muzzle, forward, 304u);
        const auto r1 = p54::BallisticsSolver::ResolveSurfaceHit(
            multi, matrix, p54::SurfaceType::Wood, {500.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 8.0f);
        const auto r2 = p54::BallisticsSolver::ResolveSurfaceHit(
            multi, matrix, p54::SurfaceType::Wood, {900.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 8.0f);
        const auto r3 = p54::BallisticsSolver::ResolveSurfaceHit(
            multi, matrix, p54::SurfaceType::Wood, {1300.0f, 0.0f, 132.0f}, {-1.0f, 0.0f, 0.0f}, 8.0f);
        EXPECT_TRUE(r1.outcome == p54::ImpactOutcome::Penetrated);
        EXPECT_TRUE(r2.outcome == p54::ImpactOutcome::Penetrated);
        EXPECT_TRUE(r3.outcome == p54::ImpactOutcome::Stopped);  // Blocked on 3rd surface!

        // 10-degree grazing shot on BunkerConcrete ricochets
        const float deg10 = 10.0f * p54::kDegToRad;
        auto graze = p54::BallisticsSolver::SpawnFromMuzzle(
            *mosin, {0.0f, 0.0f, 132.0f}, {std::cos(deg10), 0.0f, -std::sin(deg10)}, 305u);
        const auto rGraze = p54::BallisticsSolver::ResolveSurfaceHit(
            graze, matrix, p54::SurfaceType::BunkerConcrete,
            {500.0f, 0.0f, 40.0f}, {0.0f, 0.0f, 1.0f}, 40.0f);
        EXPECT_TRUE(rGraze.outcome == p54::ImpactOutcome::Ricocheted);
        EXPECT_TRUE(graze.active && graze.velocityCmPerSec.z > 0.0f);
    }

    // 4E. Swept StepAndTrace catches 20 cm wall with ZERO tunneling even at 20 FPS (dt = 0.05s)
    {
        SingleSlabWallQuery woodDoorWall(1500.0f, 20.0f, p54::SurfaceType::Wood, "Wood_Timber");
        auto sweptProj = p54::BallisticsSolver::SpawnFromMuzzle(*mosin, muzzle, forward, 306u);
        const auto hitRes = p54::BallisticsSolver::StepAndTrace(sweptProj, 0.05f, matrix, woodDoorWall);
        EXPECT_TRUE(hitRes.has_value());
        EXPECT_TRUE(hitRes->outcome == p54::ImpactOutcome::Penetrated);
        EXPECT_NEAR(hitRes->wallThicknessCm, 20.0f, 0.5f);
        EXPECT_NEAR(hitRes->retainedEnergyRatio, 0.50f, 0.02f);
    }

    // 4F. Supersonic Bullet Whiz CPA (<= 250 cm) & Damage Falloff / Explosion
    {
        auto sniper = p54::BallisticsSolver::SpawnFromMuzzle(*mas36, {0.0f, 0.0f, 160.0f}, {1.0f, 0.0f, 0.0f}, 401u);
        p54::BallisticsSolver::StepFlight(sniper, 0.05f);  // Travels ~0 -> ~4100 cm
        const auto passby = p54::BallisticsSolver::EvaluatePassby(sniper, {2000.0f, 110.0f, 160.0f}, 250.0f);
        EXPECT_TRUE(passby.triggered);
        EXPECT_TRUE(passby.isSupersonic && passby.isRifleCaliber);
        EXPECT_NEAR(passby.distanceCm, 110.0f, 2.0f);
        EXPECT_TRUE(passby.crackBeforeBoomDelaySec > 0.02f);

        // Mosin M44 kills 1-shot UpperTorso across full 85m Hill A1 sightline
        EXPECT_TRUE(p54::BallisticsSolver::ComputeDamage(*mosin, p54::HitZone::UpperTorso, 85.0f) >= 100.0f);
        // MAS-36 vs Player Standard (0.72x) -> ~82.8 HP (wounds + triggers bleeding); Hardcore (1.0x) -> 115 HP lethal
        EXPECT_NEAR(p54::BallisticsSolver::ComputeDamage(*mas36, p54::HitZone::UpperTorso, 30.0f, 1.0f, 0.72f), 82.8f, 0.2f);
        EXPECT_NEAR(p54::BallisticsSolver::ComputeDamage(*mas36, p54::HitZone::UpperTorso, 30.0f, 1.0f, 1.00f), 115.0f, 0.2f);

        // OF-37 Grenade Indoor Overpressure & Tinnitus radius
        const auto blastOut = p54::BallisticsSolver::EvaluateExplosion(*of37, {0, 0, 0}, {350.0f, 0, 0}, false);
        const auto blastIn = p54::BallisticsSolver::EvaluateExplosion(*of37, {0, 0, 0}, {350.0f, 0, 0}, true);
        EXPECT_TRUE(blastOut.isLethal && blastOut.triggerTinnitus && blastOut.triggerAIScatter);
        EXPECT_NEAR(blastIn.damage, blastOut.damage * 1.45f, 0.5f);
    }
}

// -----------------------------------------------------------------------------
// 5. WeaponStateMachine 12-State Zero-Soft-Lock Tests (120 FPS & 20 FPS)
// -----------------------------------------------------------------------------
void TestWeaponStateMachineForDt(const p54::WeaponDatabase& db, float dt) {
    const auto* mosin = db.FindById("WPN_MosinM44");
    const auto* mat49 = db.FindById("WPN_MAT49");
    const auto* ppsh = db.FindById("WPN_PPSh41");
    const auto* of37 = db.FindById("WPN_OF37_ThuPhao");
    EXPECT_TRUE(mosin && mat49 && ppsh && of37);

    p54::WeaponStateMachine fsm;

    // 5A. Mosin M44 Bolt-Cycling + <75% Sprint Interrupt + Partial Single Reload Fire-Interrupt
    fsm.EquipWeapon(*mosin, 5, 45);
    p54::WeaponInputState in;
    in.firePressed = true;
    auto ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.weaponFired);
    EXPECT_TRUE(fsm.GetAmmoInMag() == 4);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::Firing);

    // Advance into BoltCycling
    in.firePressed = false;
    bool enteredBolt = false;
    for (int i = 0; i < 4; ++i) {
        ev = fsm.Tick(in, dt);
        if (fsm.GetState() == p54::WeaponState::BoltCycling) {
            enteredBolt = true;
            break;
        }
    }
    EXPECT_TRUE(enteredBolt);

    // Interrupt BoltCycling BEFORE 75% via Sprint -> must set boltCyclePending = true!
    in.sprintHeld = true;
    in.movingForward = true;
    fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::SprintingLowReady);
    EXPECT_TRUE(fsm.IsBoltCyclePending());

    // Stop sprint, wait raise delay, try firing -> forces finishing BoltCycling (no exploit!)
    in.sprintHeld = false;
    in.movingForward = false;
    for (int i = 0; i < static_cast<int>(std::ceil(0.25f / dt)); ++i) fsm.Tick(in, dt);
    in.firePressed = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(!ev.weaponFired);
    EXPECT_TRUE(ev.boltCycleStarted && fsm.GetState() == p54::WeaponState::BoltCycling);

    // Complete bolt cycle (1.25s)
    in.firePressed = false;
    for (int i = 0; i < static_cast<int>(std::ceil(1.40f / dt)); ++i) fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::Ready && !fsm.IsBoltCyclePending());

    // Partial Single-Round Reload (Tap R < 0.35s) + Fire Interrupt closes bolt cleanly
    fsm.EquipWeapon(*mosin, 2, 45);
    in.reloadHeld = true;
    fsm.Tick(in, dt);
    in.reloadHeld = false;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.reloadStarted && fsm.GetState() == p54::WeaponState::ReloadingSingle);

    // Wait for bolt open + 1 round inserted (~1.2s), then interrupt with Fire!
    for (int i = 0; i < static_cast<int>(std::ceil(1.25f / dt)); ++i) fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetAmmoInMag() >= 3);
    in.firePressed = true;
    fsm.Tick(in, dt);
    in.firePressed = false;
    for (int i = 0; i < static_cast<int>(std::ceil(0.75f / dt)); ++i) fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::Ready);  // Closed bolt early to fight!

    // 5B. Diegetic Hold R >= 0.35s Mag Check & Instant Fire Interrupt
    fsm.EquipWeapon(*mosin, 3, 40);
    in = {};
    in.reloadHeld = true;
    bool magChecked = false;
    p54::DiegeticAmmoReadout readout{};
    for (int i = 0; i < static_cast<int>(std::ceil(0.45f / dt)); ++i) {
        ev = fsm.Tick(in, dt);
        if (ev.magCheckStarted) {
            magChecked = true;
            readout = ev.magCheckReadout;
            break;
        }
    }
    EXPECT_TRUE(magChecked);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::CheckingMag);
    EXPECT_TRUE(readout.isExactCount && readout.exactRounds == 3);

    // Instant Fire cancel out of CheckingMag!
    in.reloadHeld = false;
    in.firePressed = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.weaponFired && fsm.GetAmmoInMag() == 2);

    // 5C. Open-Bolt WPN_MAT49 & WPN_PPSh41 (NO +1 chamber round, empty loud bolt cock vs tactical silent)
    fsm.EquipWeapon(*mat49, 40, 128);  // Attempt overfill -> strictly clamped to 32!
    EXPECT_TRUE(fsm.GetAmmoInMag() == 32);
    // Tactical reload (ammo > 0) uses 2.15s and does NOT emit loud bolt cock
    fsm.EquipWeapon(*mat49, 10, 128);
    in = {};
    in.reloadHeld = true;
    fsm.Tick(in, dt);
    in.reloadHeld = false;
    fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::ReloadingMag && !fsm.IsEmptyReloadActive());
    bool loudCockTac = false;
    bool completedTac = false;
    for (int i = 0; i < static_cast<int>(std::ceil(2.35f / dt)); ++i) {
        ev = fsm.Tick(in, dt);
        if (ev.openBoltCockedLoud) loudCockTac = true;
        if (ev.reloadCompleted) completedTac = true;
    }
    EXPECT_TRUE(completedTac && !loudCockTac && fsm.GetAmmoInMag() == 32);

    // Empty reload (ammo == 0) uses 2.65s AND emits openBoltCockedLoud!
    fsm.EquipWeapon(*mat49, 0, 128);
    in = {};
    in.reloadHeld = true;
    fsm.Tick(in, dt);
    in.reloadHeld = false;
    fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::ReloadingMag && fsm.IsEmptyReloadActive());
    bool loudCockEmpty = false;
    for (int i = 0; i < static_cast<int>(std::ceil(2.85f / dt)); ++i) {
        ev = fsm.Tick(in, dt);
        if (ev.openBoltCockedLoud) loudCockEmpty = true;
    }
    EXPECT_TRUE(loudCockEmpty && fsm.GetAmmoInMag() == 32);

    // PPSh-41 71-rd drum fire-mode toggle (FullAuto <-> SemiAuto) & 4-tier weight Diegetic check
    fsm.EquipWeapon(*ppsh, 50, 142);
    EXPECT_TRUE(fsm.GetActiveFireMode() == p54::FireMode::FullAuto);
    in = {};
    in.toggleFireModePressed = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.fireModeChanged && fsm.GetActiveFireMode() == p54::FireMode::SemiAuto);
    const auto ppshCheck = fsm.ComputeDiegeticAmmoReadout();
    EXPECT_TRUE(!ppshCheck.isExactCount && ppshCheck.tier == p54::DiegeticAmmoTier::AboveHalf);

    // 5D. Wall-Obstruction Pullback (High/Low-Ready vs WallCompressed + EmbrasureAssist)
    fsm.EquipWeapon(*mosin, 5, 45);
    in = {};
    in.isIndoor = true;
    in.wallObstructionDistanceCm = 12.0f;  // 1 - 12/74 = 0.838 > 0.65 -> WallCompressed!
    for (int i = 0; i < static_cast<int>(std::ceil(0.25f / dt)); ++i) fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::WallCompressed);
    EXPECT_TRUE(fsm.GetWallReadyPose() == p54::WallReadyPose::WallCompressed);
    in.firePressed = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(!ev.weaponFired);  // Trigger safely locked when barrel smashed against wall!

    // Step back to 40 cm (compression ~0.46 -> HighReady indoor, firing ALLOWED!)
    in.firePressed = false;
    in.wallObstructionDistanceCm = 40.0f;
    for (int i = 0; i < static_cast<int>(std::ceil(0.25f / dt)); ++i) fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::Ready);
    EXPECT_TRUE(fsm.GetWallReadyPose() == p54::WallReadyPose::HighReady);
    in.firePressed = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.weaponFired);  // Allowed to fire along tilted High-Ready 3D muzzle!

    // 5E. Bandage (Hold H 3.0s) & Grenade Stun-Drop
    fsm.EquipWeapon(*mat49, 32, 96);
    in = {};
    in.bandageHeld = true;
    in.canBandage = true;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.bandageStarted && fsm.GetState() == p54::WeaponState::Bandaging);
    bool bandageDone = false;
    for (int i = 0; i < static_cast<int>(std::ceil(3.20f / dt)); ++i) {
        ev = fsm.Tick(in, dt);
        if (ev.bandageCompleted) {
            bandageDone = true;
            break;
        }
    }
    EXPECT_TRUE(bandageDone && fsm.GetState() == p54::WeaponState::Ready);

    // Grenade primed + Stunned -> drops live grenade at feet!
    fsm.EquipWeapon(*of37, 2, 0);
    in = {};
    in.firePressed = true;
    in.fireHeld = true;
    fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::ThrowingGrenade);
    in.firePressed = false;
    for (int i = 0; i < static_cast<int>(std::ceil(0.75f / dt)); ++i) fsm.Tick(in, dt);
    in.triggerStun = true;
    in.stunDurationSec = 1.5f;
    ev = fsm.Tick(in, dt);
    EXPECT_TRUE(ev.grenadeDroppedAtFeet && fsm.GetState() == p54::WeaponState::Stunned);

    // 5F. Zero-Soft-Lock Safety Timeout Proof (corrupted duration 999s still recovers <= 5.5s!)
    p54::WeaponSpec brokenMat = *mat49;
    brokenMat.reloadEmptySec = 999.0f;
    fsm.EquipWeapon(brokenMat, 0, 64);
    in = {};
    in.reloadHeld = true;
    fsm.Tick(in, dt);
    in.reloadHeld = false;
    fsm.Tick(in, dt);
    EXPECT_TRUE(fsm.GetState() == p54::WeaponState::ReloadingMag);
    bool recovered = false;
    for (int i = 0; i < static_cast<int>(std::ceil(6.0f / dt)); ++i) {
        ev = fsm.Tick(in, dt);
        if (ev.safetyTimeoutRecovered) {
            recovered = true;
            break;
        }
    }
    EXPECT_TRUE(recovered && fsm.GetState() == p54::WeaponState::Ready);
}

// -----------------------------------------------------------------------------
// 6. HealthSuppression & Act 3 960 kg TNT Survival Rule Tests
// -----------------------------------------------------------------------------
void TestHealthSuppression() {
    p54::HealthSuppression hs;
    hs.Reset(100.0f, 2);
    hs.SetDifficultyMode(p54::DifficultyDamageMode::AuthenticStandard);

    // MAS-36 chest hit (115 * 0.72 = 82.8 -> leaves 17.2 HP + Bleeding!)
    const float dmg = hs.ApplyDamage(115.0f);
    EXPECT_NEAR(dmg, 82.8f, 0.1f);
    auto vitals = hs.GetVitals();
    EXPECT_TRUE(vitals.isAlive && vitals.isBleeding && vitals.canBandage && vitals.lowHealthAudioSnapshot);
    EXPECT_TRUE(vitals.desaturation <= 0.35f && vitals.vignetteAlpha <= 0.42f);

    // Bleeding drains 2.2 HP/s for 2.0s
    for (int i = 0; i < 40; ++i) vitals = hs.Tick(0.05f, {});
    EXPECT_NEAR(vitals.health, 17.2f - 4.4f, 0.2f);

    // Complete Bandage stops bleeding and heals gradually to 65 HP over 8.0s
    EXPECT_TRUE(hs.CompleteBandage());
    for (int i = 0; i < 170; ++i) vitals = hs.Tick(0.05f, {});
    EXPECT_TRUE(!vitals.isBleeding);
    EXPECT_NEAR(vitals.health, 65.0f, 0.5f);
    EXPECT_TRUE(vitals.bandageCount == 1);

    // Act 3 960 kg TNT: Crouch survives with 0 damage & full control; Standing takes 35 dmg + Prone + 2.2s Stun
    hs.Reset(100.0f, 2);
    const auto crouchBlast = hs.ApplyTNT960Blast(p54::Stance::Crouch);
    EXPECT_NEAR(crouchBlast.damageTaken, 0.0f, 1e-3f);
    EXPECT_TRUE(!crouchBlast.triggerStun && !crouchBlast.forcedProne);
    EXPECT_NEAR(hs.GetVitals().suppression, 100.0f, 1e-3f);

    const auto standBlast = hs.ApplyTNT960Blast(p54::Stance::Standing);
    EXPECT_NEAR(standBlast.damageTaken, 35.0f, 1e-3f);
    EXPECT_TRUE(standBlast.triggerStun && standBlast.forcedProne);
    EXPECT_NEAR(standBlast.stunDurationSec, 2.2f, 1e-3f);
}

}  // namespace

int main() {
    p54::WeaponDatabase db;
    p54::PenetrationMatrix matrix;

    std::cout << "=== Project: 54 — Gameplay Core C++20 Automated Test Suite ===\n";

    TestJsonDataContracts(db, matrix);
    if (gTestsFailed > 0) {
        std::cerr << "Aborting further tests due to JSON data contract load failure.\n";
        return EXIT_FAILURE;
    }

    const auto* mosin = db.FindById("WPN_MosinM44");
    const auto* mat49 = db.FindById("WPN_MAT49");

    // Verify all frame-rate-sensitive simulation kernels at BOTH 120 FPS (dt=0.008s) and 20 FPS (dt=0.05s)
    TestFreeAimControllerForDt(*mosin, *mat49, 0.008f);
    TestFreeAimControllerForDt(*mosin, *mat49, 0.050f);

    TestSpringRecoilSolver(db);
    TestBallisticsSolver(db, matrix);

    TestWeaponStateMachineForDt(db, 0.008f);
    TestWeaponStateMachineForDt(db, 0.050f);

    TestHealthSuppression();

    std::cout << "Total Assertions Executed: " << gTestsRun
              << " | Failed: " << gTestsFailed << "\n";

    if (gTestsFailed == 0) {
        std::cout << "[PASS] ALL PROJECT: 54 GAMEPLAY CORE TESTS PASSED (120 FPS & 20 FPS)!\n";
        return EXIT_SUCCESS;
    }
    std::cerr << "[FAIL] " << gTestsFailed << " assertion(s) failed.\n";
    return EXIT_FAILURE;
}
