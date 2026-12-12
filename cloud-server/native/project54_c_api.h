#pragma once

#include <stdint.h>

#if defined(_WIN32) || defined(_WIN64)
  #if defined(P54_C_API_EXPORTS)
    #define P54_EXPORT __declspec(dllexport)
  #else
    #define P54_EXPORT __declspec(dllimport)
  #endif
#else
  #define P54_EXPORT __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct P54EngineHandle P54EngineHandle;

typedef struct P54InputPacket {
    float look_delta_yaw_deg;
    float look_delta_pitch_deg;
    float move_forward;       // [-1, 1]
    float move_right;         // [-1, 1]
    float lean_target;        // [-1, 1] Q=-1, E=+1
    int32_t stance;           // 0=Standing, 1=Crouch, 2=Prone
    int32_t fire_pressed;
    int32_t fire_held;
    int32_t ads_held;
    int32_t reload_held;
    int32_t sprint_held;
    int32_t bandage_held;
    int32_t grenade_pressed;
    int32_t grenade_held;
    int32_t hold_breath;
    int32_t is_indoor;
    float wall_dist_cm;       // < 0 unobstructed
    float camera_stability;   // [0.15, 1.0]
} P54InputPacket;

typedef struct P54SimState {
    // Player camera & Free-Aim outputs (UE5 cm & degrees)
    float free_aim_yaw_deg;
    float free_aim_pitch_deg;
    float torso_turn_yaw_deg;
    float torso_turn_pitch_deg;
    float ads_alpha;

    // 6-DOF weapon spring recoil + camera punch
    float weapon_loc_x_cm;
    float weapon_loc_y_cm;
    float weapon_loc_z_cm;
    float weapon_rot_pitch_deg;
    float weapon_rot_yaw_deg;
    float weapon_rot_roll_deg;
    float cam_bob_x_cm;
    float cam_bob_y_cm;
    float cam_bob_z_cm;
    float cam_rot_pitch_deg;
    float cam_rot_yaw_deg;
    float cam_rot_roll_deg;
    float cordite_smoke;

    // True-FP Full-Body IK harness
    float harness_height_cm;
    float lean_lateral_cm;
    float lean_roll_deg;
    float prone_alpha;
    float landing_dip_cm;

    // Weapon state & diegetic vitals
    int32_t weapon_state;
    int32_t ammo_in_mag;
    int32_t reserve_ammo;
    int32_t mag_capacity;
    int32_t diegetic_tier;
    int32_t is_exact_ammo;
    float health;
    float stamina;
    float suppression;
    float heart_rate_bpm;
    float wound_desat;
    float vignette_alpha;
    int32_t is_bleeding;
    int32_t is_alive;
    int32_t bandage_count;

    // Per-tick event flags
    int32_t fired_shot;
    int32_t dry_fired;
    int32_t reload_started;
    int32_t reload_completed;
    int32_t mag_check_started;
    int32_t bolt_cycle_started;
    int32_t grenade_released;
    int32_t bandage_completed;
    float muzzle_velocity_mps;
} P54SimState;

typedef struct P54PenetrationResult {
    int32_t outcome; // 0=Stopped, 1=Penetrated, 2=Ricocheted, 3=PassThrough
    float retained_energy;
    float damage_at_range;
    float deflection_deg;
} P54PenetrationResult;

P54_EXPORT P54EngineHandle* p54_create(const char* weapons_json_path, const char* penetration_json_path);
P54_EXPORT void p54_destroy(P54EngineHandle* handle);
P54_EXPORT int32_t p54_equip_weapon(P54EngineHandle* handle, const char* weapon_id);
P54_EXPORT void p54_tick(P54EngineHandle* handle, const P54InputPacket* input, float dt_sec, P54SimState* out_state);
P54_EXPORT void p54_apply_damage(P54EngineHandle* handle, float raw_damage);
P54_EXPORT void p54_add_suppression(P54EngineHandle* handle, float impulse_pts);
P54_EXPORT void p54_trigger_tnt960(P54EngineHandle* handle, int32_t stance);
P54_EXPORT void p54_trigger_landing(P54EngineHandle* handle, float down_speed_cm_s);
P54_EXPORT void p54_reset_vitals(P54EngineHandle* handle);
P54_EXPORT P54PenetrationResult p54_eval_ballistic_hit(
    P54EngineHandle* handle,
    int32_t surface_type,
    float wall_thickness_cm,
    float distance_m,
    int32_t hit_zone);

#ifdef __cplusplus
}
#endif
