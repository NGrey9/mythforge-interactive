#define P54_C_API_EXPORTS
#include "project54_c_api.h"

#include "BallisticsSolver.h"
#include "FreeAimController.h"
#include "GameplayTypes.h"
#include "HealthSuppression.h"
#include "JsonDataLoader.h"
#include "SpringRecoilSolver.h"
#include "TrueFirstPersonIK.h"
#include "WeaponStateMachine.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <memory>
#include <string>

struct P54EngineHandle {
    p54::WeaponDatabase weapon_db;
    p54::PenetrationMatrix pen_matrix;
    p54::FreeAimController free_aim;
    p54::SpringRecoilSolver recoil{0x541954A1u};
    p54::WeaponStateMachine fsm;
    p54::HealthSuppression health;
    p54::TrueFirstPersonIKSolver ik;

    std::string active_weapon_id;
    p54::WeaponSpec active_spec;
    uint32_t rng_state = 0x19540507u;
};

static p54::Stance ParseStance(int32_t s) {
    if (s == 1) return p54::Stance::Crouch;
    if (s == 2) return p54::Stance::Prone;
    return p54::Stance::Standing;
}

static p54::SurfaceType ParseSurface(int32_t s) {
    if (s >= 0 && s <= 7) {
        return static_cast<p54::SurfaceType>(s);
    }
    return p54::SurfaceType::ColonialBrick;
}

static p54::HitZone ParseZone(int32_t z) {
    if (z == 0) return p54::HitZone::Head;
    if (z == 1) return p54::HitZone::UpperTorso;
    if (z == 2) return p54::HitZone::LowerTorso;
    return p54::HitZone::Limb;
}

extern "C" {

P54_EXPORT P54EngineHandle* p54_create(const char* weapons_json_path, const char* penetration_json_path) {
    auto handle = std::make_unique<P54EngineHandle>();
    if (weapons_json_path && std::strlen(weapons_json_path) > 0) {
        auto res = p54::JsonDataLoader::LoadWeaponDatabaseFromFile(weapons_json_path, handle->weapon_db);
        if (!res.success) {
            return nullptr;
        }
    }
    if (penetration_json_path && std::strlen(penetration_json_path) > 0) {
        auto res = p54::JsonDataLoader::LoadPenetrationMatrixFromFile(penetration_json_path, handle->pen_matrix);
        if (!res.success) {
            return nullptr;
        }
    }

    handle->health.Reset(100.0f, 3);
    handle->ik.Reset();
    handle->ik.SnapToStance(p54::Stance::Standing);

    if (!handle->weapon_db.weapons.empty()) {
        const p54::WeaponSpec* def = handle->weapon_db.FindById("mosin_m44");
        if (!def) def = &handle->weapon_db.weapons[0];
        handle->active_spec = *def;
        handle->active_weapon_id = def->weaponId;
        handle->free_aim.ConfigureFromWeapon(*def);
        handle->recoil.ConfigureFromWeapon(*def);
        handle->fsm.EquipWeapon(*def, def->magCapacity, std::max(def->carryReserveRounds, def->magCapacity * 4));
    }

    return handle.release();
}

P54_EXPORT void p54_destroy(P54EngineHandle* handle) {
    delete handle;
}

P54_EXPORT int32_t p54_equip_weapon(P54EngineHandle* handle, const char* weapon_id) {
    if (!handle || !weapon_id) return 0;
    const p54::WeaponSpec* spec = handle->weapon_db.FindById(weapon_id);
    if (!spec) return 0;
    handle->active_spec = *spec;
    handle->active_weapon_id = spec->weaponId;
    handle->free_aim.ConfigureFromWeapon(*spec);
    handle->recoil.ConfigureFromWeapon(*spec);
    int reserve = std::max(spec->carryReserveRounds, spec->magCapacity * 4);
    handle->fsm.EquipWeapon(*spec, spec->magCapacity, reserve);
    return 1;
}

P54_EXPORT void p54_tick(P54EngineHandle* handle, const P54InputPacket* input, float dt_sec, P54SimState* out_state) {
    if (!handle || !input || !out_state) return;
    std::memset(out_state, 0, sizeof(P54SimState));

    const float dt = std::clamp(dt_sec, 0.001f, 0.10f);
    const p54::Stance stance = ParseStance(input->stance);
    const float stability = p54::ClampCameraStabilityScale(input->camera_stability);

    // 1. Vitals & Suppression tick
    const float move_mag = std::sqrt(input->move_forward * input->move_forward + input->move_right * input->move_right);
    const bool is_moving = move_mag > 0.05f;
    p54::HealthTickInput h_in{};
    h_in.isSprinting = (input->sprint_held != 0) && is_moving && stance == p54::Stance::Standing;
    h_in.isInMud = (input->is_indoor == 0);
    h_in.isHoldingBreath = (input->hold_breath != 0) && (input->ads_held != 0);
    h_in.isMoving = is_moving;
    p54::DiegeticVitalsOutput vitals = handle->health.Tick(dt, h_in);

    // 2. Weapon State Machine tick (zero soft-lock 12-state FSM)
    p54::WeaponInputState w_in{};
    w_in.firePressed = (input->fire_pressed != 0);
    w_in.fireHeld = (input->fire_held != 0);
    w_in.adsHeld = (input->ads_held != 0);
    w_in.reloadHeld = (input->reload_held != 0);
    w_in.sprintHeld = h_in.isSprinting && !vitals.isExhausted;
    w_in.movingForward = input->move_forward > 0.1f;
    w_in.bandageHeld = (input->bandage_held != 0);
    w_in.canBandage = vitals.canBandage;
    w_in.throwGrenadePressed = (input->grenade_pressed != 0);
    w_in.throwGrenadeHeld = (input->grenade_held != 0);
    w_in.isIndoor = (input->is_indoor != 0);
    w_in.wallObstructionDistanceCm = input->wall_dist_cm;

    p54::WeaponTickEvents w_ev = handle->fsm.Tick(w_in, dt);
    if (w_ev.bandageCompleted) {
        handle->health.CompleteBandage();
        vitals = handle->health.GetVitals();
    }

    // 3. Free-Aim Deadzone controller
    p54::FreeAimInput fa_in{};
    fa_in.lookDeltaYawDeg = input->look_delta_yaw_deg;
    fa_in.lookDeltaPitchDeg = input->look_delta_pitch_deg;
    fa_in.adsAlpha = handle->fsm.GetADSAlpha();
    p54::FreeAimOutput fa_out = handle->free_aim.Tick(fa_in, dt);

    // 4. 2nd-Order Spring Recoil solver
    if (w_ev.weaponFired) {
        p54::RecoilFireContext r_ctx{};
        r_ctx.stance = stance;
        r_ctx.adsAlpha = handle->fsm.GetADSAlpha();
        r_ctx.isMoving = is_moving;
        r_ctx.suppression01 = vitals.suppression01;
        handle->recoil.ApplyFireImpulse(r_ctx);
    }

    float max_speed = (stance == p54::Stance::Prone) ? 115.0f : (stance == p54::Stance::Crouch ? 230.0f : (w_in.sprintHeld ? 480.0f : 310.0f));
    float speed_cm_s = std::min(1.0f, move_mag) * max_speed;

    p54::LocomotionCameraInput loco_in{};
    loco_in.speedCmPerSec = speed_cm_s;
    loco_in.maxSprintSpeedCmPerSec = 480.0f;
    loco_in.heartRateBPM = vitals.heartRateBPM;
    loco_in.suppression01 = vitals.suppression01;
    loco_in.stamina01 = vitals.stamina * 0.01f;
    loco_in.adsAlpha = handle->fsm.GetADSAlpha();
    loco_in.leanAlpha = std::clamp(input->lean_target, -1.0f, 1.0f);
    loco_in.cameraStabilityMode = stability;
    loco_in.isHoldingBreath = h_in.isHoldingBreath;
    p54::SpringRecoilOutput rec_out = handle->recoil.Tick(dt, loco_in);

    // 5. True-FP Full-Body IK solver (142cm chest-cam, 360 prone crawl, lean, landing dip)
    p54::TrueFPLocomotionInput ik_in{};
    ik_in.groundSpeedCmPerSec = speed_cm_s;
    ik_in.maxGroundSpeedCmPerSec = 480.0f;
    ik_in.localMoveDir = {input->move_forward, input->move_right};
    ik_in.stance = stance;
    ik_in.aimYawDeg = fa_out.smoothedWeaponAimDeg.x;
    ik_in.aimPitchDeg = fa_out.smoothedWeaponAimDeg.y;
    ik_in.leanAlpha = loco_in.leanAlpha;
    ik_in.adsAlpha = handle->fsm.GetADSAlpha();
    ik_in.magCheckAlpha = (handle->fsm.GetState() == p54::WeaponState::CheckingMag) ? 1.0f : 0.0f;
    ik_in.heartRateBPM = vitals.heartRateBPM;
    ik_in.stamina01 = vitals.stamina * 0.01f;
    ik_in.cameraStabilityScale = stability;
    ik_in.isGrounded = true;
    ik_in.isHoldingBreath = h_in.isHoldingBreath;
    p54::TrueFPProceduralOutput ik_out = handle->ik.Tick(dt, ik_in);

    // Pack deterministic C output struct
    out_state->free_aim_yaw_deg = fa_out.smoothedWeaponAimDeg.x;
    out_state->free_aim_pitch_deg = fa_out.smoothedWeaponAimDeg.y;
    out_state->torso_turn_yaw_deg = fa_out.appliedTorsoTurnDeg.x;
    out_state->torso_turn_pitch_deg = fa_out.appliedTorsoTurnDeg.y;
    out_state->ads_alpha = handle->fsm.GetADSAlpha();

    out_state->weapon_loc_x_cm = rec_out.weaponLocationOffsetCm.x;
    out_state->weapon_loc_y_cm = rec_out.weaponLocationOffsetCm.y;
    out_state->weapon_loc_z_cm = rec_out.weaponLocationOffsetCm.z;
    out_state->weapon_rot_pitch_deg = rec_out.weaponRotationOffsetDeg.pitch;
    out_state->weapon_rot_yaw_deg = rec_out.weaponRotationOffsetDeg.yaw;
    out_state->weapon_rot_roll_deg = rec_out.weaponRotationOffsetDeg.roll;

    out_state->cam_bob_x_cm = rec_out.cameraBobOffsetCm.x + ik_out.cameraAdditiveBobCm.x;
    out_state->cam_bob_y_cm = rec_out.cameraBobOffsetCm.y + ik_out.cameraAdditiveBobCm.y;
    out_state->cam_bob_z_cm = rec_out.cameraBobOffsetCm.z + ik_out.cameraAdditiveBobCm.z;
    out_state->cam_rot_pitch_deg = rec_out.cameraRotationOffsetDeg.pitch + ik_out.cameraAdditiveRotationDeg.pitch;
    out_state->cam_rot_yaw_deg = rec_out.cameraRotationOffsetDeg.yaw + ik_out.cameraAdditiveRotationDeg.yaw;
    out_state->cam_rot_roll_deg = rec_out.cameraRotationOffsetDeg.roll + ik_out.spine.cameraRollDeg;
    out_state->cordite_smoke = rec_out.corditeSmokeDensity;

    out_state->harness_height_cm = ik_out.cameraHarnessOffsetCm.z;
    out_state->lean_lateral_cm = ik_out.spine.leanLateralOffsetCm;
    out_state->lean_roll_deg = ik_out.spine.leanRollDeg;
    out_state->prone_alpha = ik_out.smoothedProneAlpha;
    out_state->landing_dip_cm = ik_out.cameraLandingDipCm;

    auto readout = handle->fsm.ComputeDiegeticAmmoReadout();
    out_state->weapon_state = static_cast<int32_t>(handle->fsm.GetState());
    out_state->ammo_in_mag = handle->fsm.GetAmmoInMag();
    out_state->reserve_ammo = handle->fsm.GetReserveAmmo();
    out_state->mag_capacity = handle->active_spec.magCapacity;
    out_state->diegetic_tier = static_cast<int32_t>(readout.tier);
    out_state->is_exact_ammo = readout.isExactCount ? 1 : 0;

    out_state->health = vitals.health;
    out_state->stamina = vitals.stamina;
    out_state->suppression = vitals.suppression;
    out_state->heart_rate_bpm = vitals.heartRateBPM;
    out_state->wound_desat = vitals.desaturation;
    out_state->vignette_alpha = vitals.vignetteAlpha;
    out_state->is_bleeding = vitals.isBleeding ? 1 : 0;
    out_state->is_alive = vitals.isAlive ? 1 : 0;
    out_state->bandage_count = vitals.bandageCount;

    out_state->fired_shot = w_ev.weaponFired ? 1 : 0;
    out_state->dry_fired = w_ev.dryFired ? 1 : 0;
    out_state->reload_started = w_ev.reloadStarted ? 1 : 0;
    out_state->reload_completed = w_ev.reloadCompleted ? 1 : 0;
    out_state->mag_check_started = w_ev.magCheckStarted ? 1 : 0;
    out_state->bolt_cycle_started = w_ev.boltCycleStarted ? 1 : 0;
    out_state->grenade_released = w_ev.grenadeReleased ? 1 : 0;
    out_state->bandage_completed = w_ev.bandageCompleted ? 1 : 0;
    out_state->muzzle_velocity_mps = handle->active_spec.muzzleVelocityMPS;
}

P54_EXPORT void p54_apply_damage(P54EngineHandle* handle, float raw_damage) {
    if (!handle) return;
    handle->health.ApplyDamage(raw_damage, false);
    handle->recoil.ApplyExplosionShockwave(2.8f, 3.2f);
}

P54_EXPORT void p54_add_suppression(P54EngineHandle* handle, float impulse_pts) {
    if (!handle) return;
    handle->health.AddSuppression(impulse_pts);
}

P54_EXPORT void p54_trigger_tnt960(P54EngineHandle* handle, int32_t stance) {
    if (!handle) return;
    handle->health.ApplyTNT960Blast(ParseStance(stance));
    handle->recoil.ApplyExplosionShockwave(11.5f, 8.2f);
}

P54_EXPORT void p54_trigger_landing(P54EngineHandle* handle, float down_speed_cm_s) {
    if (!handle) return;
    handle->ik.TriggerLandingImpact(down_speed_cm_s);
}

P54_EXPORT void p54_reset_vitals(P54EngineHandle* handle) {
    if (!handle) return;
    handle->health.Reset(100.0f, 3);
    handle->recoil.Reset();
}

P54_EXPORT P54PenetrationResult p54_eval_ballistic_hit(
    P54EngineHandle* handle,
    int32_t surface_type,
    float wall_thickness_cm,
    float distance_m,
    int32_t hit_zone)
{
    P54PenetrationResult out{0, 0.0f, 0.0f, 0.0f};
    if (!handle) return out;
    p54::ProjectileState proj = p54::BallisticsSolver::SpawnFromMuzzle(
        handle->active_spec,
        {0.0f, 0.0f, 142.0f},
        {1.0f, 0.0f, 0.0f},
        ++handle->rng_state);
    auto res = p54::BallisticsSolver::ResolveSurfaceHit(
        proj,
        handle->pen_matrix,
        ParseSurface(surface_type),
        {distance_m * 100.0f, 0.0f, 142.0f},
        {-1.0f, 0.0f, 0.0f},
        wall_thickness_cm);
    out.outcome = static_cast<int32_t>(res.outcome);
    out.retained_energy = res.retainedEnergyRatio;
    out.deflection_deg = res.deflectionAngleDeg;
    out.damage_at_range = p54::BallisticsSolver::ComputeDamage(
        handle->active_spec, ParseZone(hit_zone), distance_m, res.retainedEnergyRatio, 1.0f);
    return out;
}

} // extern "C"
