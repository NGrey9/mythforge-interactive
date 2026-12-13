#pragma once

/* ============================================================================
 * Project: 54 — Flat Zero-Allocation C-ABI for TacticalAIKernel (C++20)
 * ============================================================================
 * Designed for direct in-process integration into:
 *   - Godot 4.4.1 Forward+ Vulkan GDExtension (libproject54_core.so / .dll)
 *   - Unreal Engine 5.5 C++ plugins or headless simulation runners
 *   - Python ctypes / automated QA verification harnesses
 *
 * Coordinate System (AI Kernel Canonical Space):
 *   - Units : Centimeters (cm), Z-Up (matches UE5 & blockout-coordinates.json)
 *   - Axes  : +X = Forward (West / Hill A1 uphill), +Y = Right (North), +Z = Up
 *   - Yaw   : 0 deg = +X, +90 deg = +Y, 180 deg = -X, -90/270 deg = -Y
 *
 * Godot 4 Coordinate Mapping (Y-Up Meters, Right-Handed, Forward = -Z):
 *   - AI (+X fwd, +Y right, +Z up) [cm] <-> Godot (-Z fwd, +X right, +Y up) [m]
 *   - ai_x_cm = -godot_z_m * 100.0f      |  godot_x_m =  ai_y_cm * 0.01f
 *   - ai_y_cm =  godot_x_m * 100.0f      |  godot_y_m =  ai_z_cm * 0.01f
 *   - ai_z_cm =  godot_y_m * 100.0f      |  godot_z_m = -ai_x_cm * 0.01f
 *   - ai_yaw_deg = -godot_yaw_deg        |  godot_yaw_deg = -ai_yaw_deg
 *
 * Thread Safety:
 *   - Each world handle (void*) is self-contained; calls on a given world
 *     handle must be externally synchronized (e.g. Godot main physics thread).
 *   - Hot-path p54_ai_tick() performs zero C-ABI heap allocations and writes
 *     directly into caller-supplied flat POD buffers.
 * ============================================================================ */

#include <stdint.h>

#if defined(_WIN32) || defined(_WIN64)
  #if defined(P54_AI_STATIC)
    #define P54_AI_API
  #elif defined(P54_AI_IMPORT)
    #define P54_AI_API __declspec(dllimport)
  #else
    #define P54_AI_API __declspec(dllexport)
  #endif
#else
  #define P54_AI_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* ----------------------------------------------------------------------------
 * Enumerations (Flat int32_t ABI-Safe Constants)
 * ---------------------------------------------------------------------------- */

typedef enum P54AIFaction {
    P54_AI_FACTION_VIET_MINH    = 0, /* Allied PAVN / Viet Minh */
    P54_AI_FACTION_FRENCH_UNION = 1  /* Enemy French Union garrison */
} P54AIFaction;

typedef enum P54AIArchetype {
    /* Allied Viet Minh Squad */
    P54_AI_ARCH_SQ_LEADER           = 0, /* PPSh-41 */
    P54_AI_ARCH_SQ_SAPPER           = 1, /* MAT-49 + OF-37 / Thu Phao */
    P54_AI_ARCH_SQ_SUPPORT          = 2, /* Mosin-Nagant M44 */

    /* Enemy French Union Garrison */
    P54_AI_ARCH_FR_TRENCH_RIFLEMAN  = 3, /* MAS-36 */
    P54_AI_ARCH_FR_TRENCH_SWEEPER   = 4, /* MAT-49 + OF-37 */
    P54_AI_ARCH_FR_BUNKER_SUPPRESSOR = 5, /* MAT-49 sustained burst */
    P54_AI_ARCH_FR_GARRISON_NCO     = 6  /* MAT-49 + OF-37 */
} P54AIArchetype;

typedef enum P54AIRole {
    P54_AI_ROLE_UNASSIGNED      = 0,
    P54_AI_ROLE_SUPPRESSOR      = 1,
    P54_AI_ROLE_FLANKER         = 2,
    P54_AI_ROLE_POINT_ESCORT    = 3,
    P54_AI_ROLE_OVERWATCH       = 4,
    P54_AI_ROLE_EVADING_GRENADE = 5
} P54AIRole;

typedef enum P54AIState {
    P54_AI_STATE_IDLE_HOLD             = 0,
    P54_AI_STATE_MOVING_TO_COVER       = 1,
    P54_AI_STATE_IN_COVER_PEEKING      = 2,
    P54_AI_STATE_SUPPRESSING_LKP       = 3,
    P54_AI_STATE_FLANKING_BOUND        = 4,
    P54_AI_STATE_PINNED_DUCKING        = 5,
    P54_AI_STATE_EVADING_GRENADE       = 6,
    P54_AI_STATE_RELOADING             = 7,
    P54_AI_STATE_YIELDING_PLAYER_BARREL = 8,
    P54_AI_STATE_YIELDING_DOORWAY      = 9
} P54AIState;

typedef enum P54AIStance {
    P54_AI_STANCE_STANDING  = 0,
    P54_AI_STANCE_CROUCHING = 1,
    P54_AI_STANCE_PRONE     = 2
} P54AIStance;

typedef enum P54AICoverHeightType {
    P54_AI_COVER_LOW_110CM            = 0,
    P54_AI_COVER_FIRING_STEP_110CM    = 1,
    P54_AI_COVER_HIGH_CORNER          = 2,
    P54_AI_COVER_BUNKER_SLIT_130CM    = 3,
    P54_AI_COVER_HIGH_LANDMARK_BANYAN = 4,
    P54_AI_COVER_WINDOW_SILL_110CM    = 5,
    P54_AI_COVER_BALCONY_110CM        = 6,
    P54_AI_COVER_BREACH_CORNER        = 7
} P54AICoverHeightType;

typedef enum P54AIHitZone {
    P54_AI_HITZONE_LIMB  = 0,
    P54_AI_HITZONE_TORSO = 1,
    P54_AI_HITZONE_HEAD  = 2
} P54AIHitZone;

typedef enum P54AIWeaponCode {
    P54_AI_WEAPON_MOSIN_M44   = 0,
    P54_AI_WEAPON_MAS36       = 1,
    P54_AI_WEAPON_MAT49       = 2,
    P54_AI_WEAPON_PPSH41      = 3,
    P54_AI_WEAPON_STEN_MK2    = 4,
    P54_AI_WEAPON_FM2429_LMG  = 5,
    P54_AI_WEAPON_RUBY_PISTOL = 6,
    P54_AI_WEAPON_OF37        = 7,
    P54_AI_WEAPON_BOM_BA_CANG = 8
} P54AIWeaponCode;

typedef enum P54AICalloutCode {
    P54_AI_CALLOUT_NONE            = 0,
    P54_AI_CALLOUT_FR_GRENADE      = 1,  /* LOC_FR_TAC_01: "Grenade!" */
    P54_AI_CALLOUT_FR_RELOAD       = 2,  /* LOC_FR_TAC_03: "Je recharge! Couvrez!" */
    P54_AI_CALLOUT_FR_FLANK_LEFT   = 3,  /* LOC_FR_TAC_06: "Par la gauche! Contournez!" */
    P54_AI_CALLOUT_FR_FLANK_RIGHT  = 4,  /* LOC_FR_TAC_07: "A droite, dans le boyau!" */
    P54_AI_CALLOUT_FR_SUPPRESSING  = 5,  /* LOC_FR_TAC_10: "Clouez-les! Feu soutenu!" */
    P54_AI_CALLOUT_FR_SUPPRESSED   = 6,  /* LOC_FR_TAC_11: "Baissez la tete! Trop de feu!" */
    P54_AI_CALLOUT_FR_BLIND_FIRE   = 7,  /* LOC_FR_TAC_17: "Je vois rien! Tirez dans la fumee!" */
    P54_AI_CALLOUT_FR_ANTITANK     = 8,  /* LOC_FR_HN46_01: "Mine antichar! Feu sur le coureur!" */
    P54_AI_CALLOUT_VI_GRENADE      = 9,  /* LOC_VI_TAC_01: "Luu dan! Nam xuong!" */
    P54_AI_CALLOUT_VI_RELOAD       = 10, /* LOC_VI_TAC_04: "Thay dan! Yem tro!" */
    P54_AI_CALLOUT_VI_SUPPRESSING  = 11, /* LOC_VI_TAC_06: "Toi ban ap che! Tien di!" */
    P54_AI_CALLOUT_VI_SUPPRESSED   = 12, /* LOC_VI_TAC_16: "Ban rat qua - khong ngang duoc!" */
    P54_AI_CALLOUT_VI_FRIENDLYFIRE = 13  /* LOC_VI_TAC_17: "Can than! Quan ta!" */
} P54AICalloutCode;

/* ----------------------------------------------------------------------------
 * Flat POD Data Contracts (Zero Pointers, Zero Heap Allocations)
 * ---------------------------------------------------------------------------- */

typedef struct P54AIPlayerStateC {
    float pos_cm[3];            /* Player world position (feet) in AI Z-up cm */
    float aim_forward_cm[3];    /* Player muzzle/look forward unit direction (AI Z-up) */
    float velocity_cm_s[3];     /* Player velocity in AI Z-up cm/s */
    int32_t stance;             /* P54AIStance: 0=Standing, 1=Crouching, 2=Prone */
    int32_t is_firing;          /* 1 if player fired weapon this tick, 0 otherwise */
    int32_t is_indoor;          /* 1 if player is inside dark interior, 0 otherwise */
    int32_t active_weapon_code; /* P54AIWeaponCode (0 = Mosin-Nagant M44) */
    int32_t active_act;         /* 0 = all acts eligible, 1..4 = filter cover by act */
} P54AIPlayerStateC;

typedef struct P54AIAgentOutC {
    int32_t agent_id;
    int32_t faction;               /* P54AIFaction */
    int32_t archetype;             /* P54AIArchetype */
    int32_t role_enum;             /* P54AIRole (Fire-and-Maneuver split) */
    int32_t state_enum;            /* P54AIState */
    int32_t stance_enum;           /* P54AIStance */
    float pos_cm[3];               /* Agent position in AI Z-up cm */
    float move_target_cm[3];       /* Active navigation / cover goal in AI Z-up cm */
    float aim_target_cm[3];        /* Humanized LKP / visual aim target in AI Z-up cm */
    float yaw_deg;                 /* Facing yaw in AI Z-up deg (0=+X, +90=+Y) */
    float crouch_alpha;            /* Smooth [0.0..1.0] crouch blend for AnimationTree */
    int32_t peek_side;             /* -1=LeanLeft, 0=Center/Ducked, +1=LeanRight */
    float suppression_0_100;       /* [0.0..100.0] (>= 60 -> pinned behind cover) */
    float health;                  /* [0.0..100.0] */
    int32_t alive;                 /* 1=alive, 0=dead */
    int32_t has_direct_los;        /* 1=clear visual LOS to threat, 0=LKP/unseen */
    int32_t wants_fire;            /* 1=trigger shot this tick, 0=hold */
    float fire_spread_deg;         /* Humanized spread deg (>=3.5 initial warning -> 1.0 settled) */
    int32_t wants_reload;          /* 1=reloading, 0=ready */
    int32_t wants_grenade;         /* 1=throw grenade this tick toward aim_target_cm */
    float hit_stagger_sec;         /* Remaining non-lethal hit-flinch stagger timer (sec) */
    int32_t ragdoll_active;        /* 1=lethal ragdoll active, 0=animated */
    float ragdoll_impulse_cm_s[3]; /* Applied damage/ragdoll impulse vector (AI Z-up cm/s) */
    int32_t callout_code;          /* P54AICalloutCode emitted this tick (0=none) */
    int32_t reserved_cover_id;     /* Exclusive reserved cover node ID (>=0), or -1 if none */
} P54AIAgentOutC;

/* ----------------------------------------------------------------------------
 * Exported C-ABI Functions (P54_AI_API)
 * ---------------------------------------------------------------------------- */

P54_AI_API void*   p54_ai_create_world(void);
P54_AI_API void    p54_ai_destroy_world(void* world);

/* Preloads the authentic Phase 3A Hill A1 Shot 1 diorama (15m x 15m Bunker ->
 * 120 cm doorway -> Dawn Red-Clay Slope -> 110 cm sandbags -> Banyan stump ->
 * Crest redoubt) in AI Z-up cm, clearing previous agents & reservations. */
P54_AI_API void    p54_ai_reset_hill_a1_shot1(void* world);

/* Registers a custom cover node in AI Z-up cm.
 * If cover_id <= 0, assigns the next positive ID automatically.
 * Returns assigned cover_id (>= 1) on success, or -1 on error. */
P54_AI_API int32_t p54_ai_register_cover_node(
    void* world,
    int32_t cover_id,
    float x_cm,
    float y_cm,
    float z_cm,
    float facing_deg,
    int32_t height_type,
    int32_t can_lean_left,
    int32_t can_lean_right,
    int32_t act);

/* Registers an axis-aligned LOS/ballistic occluder box in AI Z-up cm.
 * Returns 1 on success, 0 on error. */
P54_AI_API int32_t p54_ai_register_occluder_box(
    void* world,
    float min_x_cm,
    float min_y_cm,
    float min_z_cm,
    float max_x_cm,
    float max_y_cm,
    float max_z_cm,
    int32_t blocks_vision,
    int32_t blocks_bullets,
    int32_t is_high_wall,
    int32_t act);

/* Registers a narrow doorway portal (e.g. 110-140 cm) for allied anti-jam etiquette.
 * Returns 1 on success, 0 on error. */
P54_AI_API int32_t p54_ai_register_doorway(
    void* world,
    float center_x_cm,
    float center_y_cm,
    float center_z_cm,
    float normal_x,
    float normal_y,
    float width_cm,
    float height_cm,
    int32_t act);

/* Spawns an enemy (French Union) or allied (Viet Minh) tactical soldier.
 * Returns 1 on success, 0 if world is null or agent_id already exists. */
P54_AI_API int32_t p54_ai_spawn_agent(
    void* world,
    int32_t agent_id,
    int32_t faction,
    int32_t archetype,
    float x_cm,
    float y_cm,
    float z_cm);

/* Acoustic combat stimulus (gunshot, reload click, explosion).
 * source_faction: 0=VietMinh/Player, 1=FrenchUnion, -1=Neutral (alerts all). */
P54_AI_API void    p54_ai_notify_sound(
    void* world,
    float x_cm,
    float y_cm,
    float z_cm,
    float loudness_db,
    int32_t source_faction);

/* Near-miss bullet whiz stimulus (adds +25 suppression within 180 cm; >=60 pins agent). */
P54_AI_API void    p54_ai_notify_bullet_whiz(
    void* world,
    int32_t agent_id,
    float closest_dist_cm);

/* Live explosive/grenade landed stimulus (0.35s human reaction -> callout + scatter). */
P54_AI_API void    p54_ai_notify_grenade(
    void* world,
    float x_cm,
    float y_cm,
    float z_cm,
    float fuse_sec);

/* Applies post-ballistics damage & impulse to an agent.
 * hit_zone: 0=Limb, 1=Torso, 2=Head (drives hit-stagger duration & flinch suppression).
 * Returns: 1 = non-lethal hit applied, 2 = lethal kill (ragdoll triggered), 0 = ignored. */
P54_AI_API int32_t p54_ai_apply_damage(
    void* world,
    int32_t agent_id,
    float damage,
    int32_t hit_zone,
    float impulse_x,
    float impulse_y,
    float impulse_z);

/* Advances tactical simulation by dt_sec and writes flat agent states into out_agents.
 * Returns number of agent records written (or total agents if out_agents is NULL). */
P54_AI_API int32_t p54_ai_tick(
    void* world,
    float dt_sec,
    const P54AIPlayerStateC* player_state,
    P54AIAgentOutC* out_agents,
    int32_t max_agents);

/* ----------------------------------------------------------------------------
 * Lightweight Inline Coordinate Helpers: Godot 4 (Y-Up m) <-> AI Kernel (Z-Up cm)
 * ----------------------------------------------------------------------------
 * Matches V3 unified CoordinateAdapter:
 *   Godot (X=Right, Y=Up, -Z=Forward) [m] <-> AI (X=Forward, Y=Right, Z=Up) [cm]
 * ---------------------------------------------------------------------------- */

static inline void p54_ai_godot_pos_to_cm(
    float godot_x_m,
    float godot_y_m,
    float godot_z_m,
    float out_ai_cm[3])
{
    out_ai_cm[0] = -godot_z_m * 100.0f;
    out_ai_cm[1] =  godot_x_m * 100.0f;
    out_ai_cm[2] =  godot_y_m * 100.0f;
}

static inline void p54_ai_cm_to_godot_pos(
    float ai_x_cm,
    float ai_y_cm,
    float ai_z_cm,
    float out_godot_m[3])
{
    out_godot_m[0] =  ai_y_cm * 0.01f;
    out_godot_m[1] =  ai_z_cm * 0.01f;
    out_godot_m[2] = -ai_x_cm * 0.01f;
}

static inline void p54_ai_godot_dir_to_ai(
    float godot_dx,
    float godot_dy,
    float godot_dz,
    float out_ai_dir[3])
{
    out_ai_dir[0] = -godot_dz;
    out_ai_dir[1] =  godot_dx;
    out_ai_dir[2] =  godot_dy;
}

static inline void p54_ai_ai_dir_to_godot(
    float ai_dx,
    float ai_dy,
    float ai_dz,
    float out_godot_dir[3])
{
    out_godot_dir[0] =  ai_dy;
    out_godot_dir[1] =  ai_dz;
    out_godot_dir[2] = -ai_dx;
}

static inline float p54_ai_yaw_to_godot_deg(float ai_yaw_deg)
{
    return -ai_yaw_deg;
}

static inline float p54_ai_godot_yaw_to_ai_deg(float godot_yaw_deg)
{
    return -godot_yaw_deg;
}

#ifdef __cplusplus
} /* extern "C" */
#endif
