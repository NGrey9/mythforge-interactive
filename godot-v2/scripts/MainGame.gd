extends Node3D
class_name Project54MainGame
## Project: 54 V3 — Godot 4.4.1 Forward+ Vulkan Tactical Bodycam Runtime Controller
## ================================================================================
## - Loads V3 decoupled prefabs (hill_a1_shot1_static_v3.glb, 1p_hands_arms_v3.glb,
##   1p_mosin_m44_rigged_v3.glb, 3p_pavn_1954_v3.glb, hill_a1_shot1_lightmap_4k.exr)
##   with clean V2 photogrammetry .glb fallback!
## - Configures WorldEnvironment (AgX + Baked LightmapGI + Interior Box-Projected
##   ReflectionProbe + Full-Res SSAO + SSIL + SSR + VolumetricFog + Glow; SDFGI OFF)
##   & 14mm Bodycam CameraAttributesPhysical (sharp 1P near-field, asymmetric EV -2..+5.5).
## - Synchronizes 1:1 with compiled C++20 libproject54_core.so (GameplayCore +
##   TacticalAIKernel + TrueFirstPersonIK) over TCP_NODELAY IPC / GDExtension.
## - True Default Zero-HUD (zero_hud_clean = true, 0 arcade hitmarker), rigged 1P weapon
##   actions + 8 sockets + 1:1 ADS iron-sight alignment, ShapeCast3D wall pullback & lean
##   sweep, TacticalAIKernel 4-6 enemies + 2 allies with PhysicalBoneSimulator3D ragdolls,
##   real RigidBody3D grenades, GPUParticles3D VFX, Decal pool & full 3D HRTF acoustics.

signal weapon_fired(weapon_id: String, muzzle_pos: Vector3, muzzle_dir: Vector3, loudness_db: float, is_indoor: bool)
signal bullet_whiz_near(listener_pos: Vector3, velocity_mps: float, distance_cm: float)
signal explosive_detonated(origin: Vector3, radius_cm: float, yield_kg: float)
signal mission_state_changed(new_state: String, world_key: String)

const HARNESS_STAND_HEIGHT_M := 1.42
const SHOT1_HARNESS_HEIGHT_M := 1.38
const HARNESS_STAND_RIGHT_M := 0.08
const ADS_EYE_HEIGHT_M := 1.65
const STAND_CAPSULE_HEIGHT_M := 1.80
const CROUCH_CAPSULE_HEIGHT_M := 1.18
const PRONE_CAPSULE_HEIGHT_M := 0.45
const GRAVITY_M_S2 := 9.80
const AUTO_EXPOSURE_SPEED_UP := 1.80   # Dark -> Bright white-out adaptation
const AUTO_EXPOSURE_SPEED_DOWN := 0.90 # Bright -> Dark interior blindness
const ENEMY_SUPPRESS_RADIUS_M := 1.80
const ENEMY_SUPPRESS_DURATION_S := 2.50
const SPAWN_GRACE_SEC := 1.60
const MAX_DECALS := 96
const RAGDOLL_FREEZE_SEC := 2.50
const V3_LIGHTMAP_PBR_SHADER_PATH := "res://shaders/v3_cycles_lightmap_pbr.gdshader"

# Scene / theater catalog prioritizing V3 decoupled prefabs with seamless V2 fallback
const WORLD_CATALOG := {
	"hill_a1_bunker": {
		"glb_candidates": [
			"hill_a1_shot1_static_v3.glb",
			"hill_a1_bunker_v3.glb",
			"hill_a1_bunker_v2.glb",
			"hill_a1_bunker.glb",
			"bunker",
		],
		"lightmap_candidates": ["hill_a1_shot1_lightmap_4k.exr", "hill_a1_bunker_lightmap_4k.exr"],
		"hdri_candidates": [
			"fouriesburg_mountain_cloudy_2k.exr", "fouriesburg_mountain_cloudy_4k.exr",
			"overcast_soil_puresky_2k.exr", "overcast_soil_puresky_4k.exr",
			"fouriesburg", "overcast",
		],
		"theater_id": "hill_a1",
		"act": 4,
		"default_weapon": "WPN_MosinM44",
		"spawn_pos": Vector3(0.0, 0.0, 2.05),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -2.5,
		"harness_height_m": 1.38,
		"capture_hfov_deg": 104.0,
		"ally_pos": Vector3(1.32, 0.88, -5.65),
		"rain_intensity": 0.35,
		"fog_density": 0.022,
		"fog_albedo": Color(0.68, 0.74, 0.80, 1.0),
		"sun_energy": 2.15,
		"sun_color": Color(0.86, 0.91, 1.0, 1.0),
		"sun_rot_deg": Vector3(-36.0, 142.0, 0.0),
		"sky_energy": 1.25,
		"is_indoor_default": true,
		"capture_filename": "05_hill_a1_act4_bunker_to_dawn.png",
		"ee8_pos": Vector3(-1.12, 0.50, 0.70),
	},
	"hill_a1_trench": {
		"glb_candidates": ["hill_a1_trench_v3.glb", "hill_a1_trench_v2.glb", "hill_a1_trench.glb", "trench"],
		"lightmap_candidates": ["hill_a1_trench_lightmap_4k.exr"],
		"hdri_candidates": [
			"dikhololo_night_2k.exr", "dikhololo_night_4k.exr",
			"moonless_golf_2k.exr", "approaching_storm_2k.exr",
			"dikhololo", "night",
		],
		"theater_id": "hill_a1",
		"act": 1,
		"default_weapon": "WPN_MosinM44",
		"spawn_pos": Vector3(0.0, 0.0, 3.2),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -1.0,
		"rain_intensity": 0.68,
		"fog_density": 0.030,
		"fog_albedo": Color(0.45, 0.50, 0.58, 1.0),
		"sun_energy": 1.45,
		"sun_color": Color(0.98, 0.84, 0.62, 1.0),
		"sun_rot_deg": Vector3(-42.0, -28.0, 0.0),
		"sky_energy": 0.65,
		"is_indoor_default": false,
		"capture_filename": "03_hill_a1_act1_wet_trench_night.png",
		"ee8_pos": Vector3(-0.75, 0.95, 1.20),
	},
	"hanoi_1946": {
		"glb_candidates": ["hanoi_1946_v3.glb", "hanoi_1946_v2.glb", "hanoi_1946.glb", "hanoi"],
		"lightmap_candidates": ["hanoi_1946_lightmap_4k.exr"],
		"hdri_candidates": [
			"dikhololo_night_2k.exr", "dikhololo_night_4k.exr",
			"moonless_golf_2k.exr", "moonless_golf_4k.exr",
			"overcast_soil_puresky_2k.exr",
			"dikhololo", "hanoi",
		],
		"theater_id": "hanoi_1946",
		"act": 1,
		"default_weapon": "WPN_StenMkII",
		"spawn_pos": Vector3(0.0, 0.0, 4.0),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -1.5,
		"rain_intensity": 0.62,
		"fog_density": 0.025,
		"fog_albedo": Color(0.52, 0.56, 0.64, 1.0),
		"sun_energy": 1.25,
		"sun_color": Color(0.74, 0.82, 0.94, 1.0),
		"sun_rot_deg": Vector3(-34.0, 18.0, 0.0),
		"sky_energy": 0.80,
		"is_indoor_default": false,
		"capture_filename": "01_hanoi_1946_hang_dao_cqb.png",
		"ee8_pos": Vector3(-3.20, 1.10, -1.80),
	},
}

const WEAPON_GLB_CANDIDATES := {
	"WPN_MosinM44": ["1p_mosin_m44_rigged_v3.glb", "wpn_mosin_m44.glb", "mosin_m44.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_MAS36": ["1p_mas36_rigged_v3.glb", "wpn_mas36.glb", "mas36.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_StenMkII": ["1p_sten_mk2_rigged_v3.glb", "wpn_sten_mk2.glb", "sten_mk2.glb"],
	"WPN_MAT49": ["1p_mat49_rigged_v3.glb", "wpn_mat49.glb", "mat49.glb"],
	"WPN_PPSh41": ["1p_ppsh41_rigged_v3.glb", "wpn_ppsh41.glb", "ppsh41.glb"],
	"WPN_BomBaCang": ["1p_bom_ba_cang_v3.glb", "wpn_bom_ba_cang.glb", "bom_ba_cang.glb"],
}

const V3_1P_HANDS_CANDIDATES := ["1p_hands_arms_v3.glb", "1p_arms_v3.glb"]
const V3_3P_ALLY_CANDIDATES := ["3p_pavn_1954_v3.glb", "3p_vietminh_1954_v3.glb"]
const V3_3P_ENEMY_CANDIDATES := ["3p_cefeo_1954_v3.glb", "3p_french_1954_v3.glb", "3p_pavn_1954_v3.glb"]
const V3_GRENADE_PROP_CANDIDATES := ["prop_grenade_of37_v3.glb", "prop_stick_grenade_v3.glb", "grenade_of37.glb"]

# Authentic 1946 & 1954 Mission Metadata & Tactical Callout Banks (100% original IP)
const MISSION_METADATA := {
	"hanoi_1946": {
		"briefing_speaker": "TỰ VỆ THỦ ĐÔ · 20:03 19/12/1946 PHỐ HÀNG ĐÀO",
		"briefing_text": "Đèn toàn thành phố đã tắt! Diệt bộ binh Pháp áp sườn, đục tường gạch 14cm [F] bên trái, rồi đổi [4] Bom Ba Càng áp sát đánh xe thiết giáp M8!",
		"victory_title": "PHỐ HÀNG ĐÀO GIỮ VỮNG — 19/12/1946!",
		"victory_summary": "Xe thiết giáp M8 Greyhound đã bị vô hiệu hóa bằng Bom Ba Càng giữa mưa đêm phố cổ. Phòng tuyến Tự Vệ Thủ Đô đứng vững!",
		"ally_speaker": "TỰ VỆ HÀNG ĐÀO",
		"enemy_speaker": "LÍNH VIỄN CHINH (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Xe thiết giáp phía trước!",
			"Áp sát tường gạch 14cm bên trái, nhấn [F] đục tường thông nhà!",
		],
		"breach_pos": Vector3(-4.55, 0.0, -3.50),
		"m8_pos": Vector3(0.38, 0.0, -11.40),
		"ally_pos": Vector3(-2.22, 0.0, -0.88),
		"enemy_positions": [
			Vector3(-1.45, 0.0, -10.85),
			Vector3(2.10, 0.0, -11.95),
			Vector3(2.80, 0.0, -13.60),
			Vector3(-2.10, 0.0, -9.80),
		],
	},
	"hill_a1_trench": {
		"briefing_speaker": "TỔ XUNG KÍCH · 20:25 06/5/1954 HÀO ĐÊM ĐỒI A1",
		"briefing_text": "Tiến dọc chiến hào bùn đỏ diệt chốt phòng ngự Pháp, sau đó bò sát đất [Z] trong hố trú ẩn và bấm [B] kích nổ khối 960kg TNT lịch sử!",
		"victory_title": "KHỐI BỘC PHÁ 960KG TNT ĐỒI A1 ĐÃ NỔ!",
		"victory_summary": "Tiếng nổ rung chuyển Điện Biên Phủ phát lệnh tổng công kích toàn mặt trận đêm 6/5/1954. Toàn tổ xung kích an toàn trong hố trú ẩn!",
		"ally_speaker": "CHIẾN SĨ TIÊN PHONG A1",
		"enemy_speaker": "LÍNH GÁC ĐỒI A1 (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Pháo sáng vừa treo — cúi thấp đầu [C], tiến dọc chiến hào!",
		],
		"tnt_shelter_pos": Vector3(0.05, 0.0, -6.80),
		"ally_pos": Vector3(-0.04, 0.0, -4.45),
		"enemy_positions": [
			Vector3(0.55, 0.0, -9.20),
			Vector3(-0.95, 0.0, -11.80),
			Vector3(0.65, 0.0, -13.40),
			Vector3(-1.20, 0.0, -15.80),
		],
	},
	"hill_a1_bunker": {
		"briefing_speaker": "ĐẠI ĐỘI XUNG KÍCH · 05:30 07/5/1954 HẦM NGẦM → ĐỈNH A1",
		"briefing_text": "Vượt cửa hầm bê tông ra bình minh chói lòa, hạ toán phòng ngự đỉnh đồi rồi áp sát đỉnh dốc nhấn [F] cắm lá cờ đỏ sao vàng!",
		"victory_title": "CỜ ĐỎ SAO VÀNG TUNG BAY TRÊN ĐỈNH ĐỒI A1!",
		"victory_summary": "05:30 sáng 7/5/1954: Cứ điểm then chốt Eliane 2 (Đồi A1) đã hoàn toàn giải phóng, mở toang cửa vào trung tâm Mường Thanh!",
		"ally_speaker": "ĐỒNG ĐỘI XUNG KÍCH A1",
		"enemy_speaker": "PHÒNG THỦ ĐỈNH A1 (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Vượt cửa hầm ra bình minh — coi chừng chói mắt, nép sau bao cát!",
		],
		"flag_pos": Vector3(0.45, 1.20, -7.20),
		"ally_pos": Vector3(1.32, 0.88, -5.65),
		"enemy_positions": [
			Vector3(-2.40, 0.0, -7.80),
			Vector3(2.45, 0.0, -9.20),
			Vector3(-0.85, 0.0, -10.80),
			Vector3(-5.20, 0.0, -8.60),
		],
	},
}

# Exact P54AICalloutCode (TacticalAIKernelCAPI.h) -> Authentic Bilingual Tactical Callouts
const AI_CALLOUT_TABLE := {
	1: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_01", "vi": "Grenade !", "en": "Grenade!"},
	2: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_03", "vi": "Je recharge ! Couvrez !", "en": "Reloading! Cover me!"},
	3: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_06", "vi": "Par la gauche ! Contournez !", "en": "Left flank! Move around!"},
	4: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_07", "vi": "À droite, dans le boyau !", "en": "Right side, in the trench!"},
	5: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_10", "vi": "Clouez-les ! Feu soutenu !", "en": "Pin them down! Sustained fire!"},
	6: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_11", "vi": "Baissez la tête ! Trop de feu !", "en": "Keep your heads down! Heavy fire!"},
	7: {"type": "callout_fr", "loc_id": "LOC_FR_TAC_17", "vi": "Je vois rien ! Tirez dans la fumée !", "en": "Can't see! Fire into the smoke!"},
	8: {"type": "callout_fr", "loc_id": "LOC_FR_HN46_01", "vi": "Mine antichar ! Feu sur le coureur !", "en": "Anti-tank lunge mine! Shoot the runner!"},
	9: {"type": "callout_vi", "loc_id": "LOC_VI_TAC_01", "vi": "Lựu đạn! Nằm xuống!", "en": "Grenade! Get down!"},
	10: {"type": "callout_vi", "loc_id": "LOC_VI_TAC_04", "vi": "Thay đạn! Yểm trợ!", "en": "Reloading! Cover me!"},
	11: {"type": "callout_vi", "loc_id": "LOC_VI_TAC_06", "vi": "Tôi bắn áp chế! Tiến đi!", "en": "Suppressing fire! Move up!"},
	12: {"type": "callout_vi", "loc_id": "LOC_VI_TAC_16", "vi": "Bắn rát quá — không ngẩng được!", "en": "Pinned down by heavy fire!"},
	13: {"type": "callout_vi", "loc_id": "LOC_VI_TAC_17", "vi": "Cẩn thận! Quân ta!", "en": "Watch your fire! Friendly!"},
}

const SURFACE_TAG_NAMES := {
	0: "wood",
	1: "brick",
	2: "mud",
	3: "mud",
	4: "concrete",
	5: "metal",
	6: "flesh",
}

const WEAPON_SOCKET_NAMES := [
	"GripSocket_L",
	"GripSocket_R",
	"RearSightSocket",
	"FrontSightSocket",
	"MuzzleSocket",
	"EjectSocket",
	"BoltHandleSocket",
	"MagWellSocket",
]

@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var sun_light: DirectionalLight3D = $SunOrFlareLight
@onready var lightmap_gi: LightmapGI = get_node_or_null("LightmapGI") as LightmapGI
@onready var interior_probe: ReflectionProbe = get_node_or_null("BunkerInteriorReflectionProbe") as ReflectionProbe
@onready var nav_region: NavigationRegion3D = get_node_or_null("NavigationRegion3D") as NavigationRegion3D
@onready var world_root: Node3D = $WorldRoot
@onready var dynamic_props_root: Node3D = $DynamicPropsRoot
@onready var vfx_root: Node3D = get_node_or_null("VFXRoot") as Node3D
@onready var rain_particles: GPUParticles3D = get_node_or_null("VFXRoot/RainCurtainParticles") as GPUParticles3D
@onready var impact_spall_template: GPUParticles3D = get_node_or_null("VFXRoot/ImpactSpallParticles") as GPUParticles3D
@onready var decal_pool_root: Node3D = get_node_or_null("DecalPool") as Node3D
@onready var player_rig: CharacterBody3D = $PlayerRig
@onready var player_collision: CollisionShape3D = $PlayerRig/PlayerCollision
@onready var harness_pivot: Node3D = $PlayerRig/HarnessPivot
@onready var wall_obstruction_cast: ShapeCast3D = get_node_or_null("PlayerRig/HarnessPivot/WallObstructionCast") as ShapeCast3D
@onready var lean_sweep_cast: ShapeCast3D = get_node_or_null("PlayerRig/HarnessPivot/LeanSweepCast") as ShapeCast3D
@onready var bodycam_camera: Camera3D = $PlayerRig/HarnessPivot/BodycamCamera
@onready var weapon_mount: Node3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount
@onready var muzzle_socket: Marker3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/MuzzleSocket
@onready var muzzle_flash_light: OmniLight3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/MuzzleSocket/MuzzleFlashLight
@onready var muzzle_cordite_smoke: GPUParticles3D = get_node_or_null("PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/MuzzleSocket/MuzzleCorditeSmoke") as GPUParticles3D
@onready var brass_casing_ejector: GPUParticles3D = get_node_or_null("PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/BrassCasingEjector") as GPUParticles3D
@onready var post_rect: ColorRect = $BodycamOpticsLayer/BodycamPostRect

# CLI & Runtime Config (V3 Doctrine: True Default Zero-HUD & Zero Arcade Hitmarker!)
var assets_dir: String = ""
var initial_scene_key: String = "hill_a1_bunker"
var scene_explicitly_set: bool = false
var override_hdri_path: String = ""
var capture_shots_dir: String = ""
var ipc_host: String = "127.0.0.1"
var ipc_port: int = 8056
var ipc_enabled: bool = true
var allow_software_debug: bool = false
var zero_hud_clean: bool = true
var arcade_hitmarker_enabled: bool = false
var v3_lightmap_shader: Shader = null

# Loaded Data-Driven Weapon Specs (from design/gunplay/data JSON — ZERO hardcoded stats!)
var weapon_specs: Dictionary = {}
var enemy_base_max_hp: float = 100.0
var active_world_key: String = "hill_a1_bunker"
var active_weapon_id: String = "WPN_MosinM44"
var active_glb_path: String = ""
var active_hdri_path: String = ""
var active_lightmap_path: String = ""

# 1P Rigged Hands, 8 Weapon Sockets, Mechanical Bones & Animated Action Timers
var wpn_model_root: Node3D = null
var arms_model_root: Node3D = null
var wpn_skeleton: Skeleton3D = null
var wpn_anim_player: AnimationPlayer = null
var arms_skeleton: Skeleton3D = null
var arms_anim_player: AnimationPlayer = null
var wpn_sockets: Dictionary = {}
var wpn_bolt_bone_idx: int = -1
var wpn_mag_bone_idx: int = -1
var wpn_trigger_bone_idx: int = -1
var wpn_ads_aligned_pos: Vector3 = Vector3(0.0, -0.075, -0.28)
var wpn_ads_aligned_rot: Vector3 = Vector3.ZERO
var bolt_cycle_anim_t: float = 0.0
var bolt_cycle_dur: float = 0.85
var bolt_brass_ejected: bool = false
var reload_anim_t: float = 0.0
var reload_anim_dur: float = 2.25
var mag_check_anim_t: float = 0.0
var mag_check_dur: float = 1.15
var dry_fire_anim_t: float = 0.0
var bandage_anim_t: float = 0.0

# Player Kinematics, Vitals, Stride Acoustics & Optical State
var player_yaw_rad: float = 0.0
var player_pitch_rad: float = 0.0
var spawn_world_pos: Vector3 = Vector3(0.0, 0.0, 2.05)
var spawn_world_yaw_rad: float = 0.0
var spawn_world_pitch_rad: float = 0.0
var stance: int = 0 # 0=Standing, 1=Crouch, 2=Prone
var prev_stance: int = 0
var mouse_delta_accum: Vector2 = Vector2.ZERO
var fire_edge_queued: bool = false
var grenade_edge_queued: bool = false
var interact_edge_queued: bool = false
var tnt_edge_queued: bool = false
var obstruction_alpha: float = 0.0
var muzzle_flash_timer: float = 0.0
var sim_time: float = 0.0
var current_indoor_flag: bool = true
var prev_indoor_flag: bool = true
var indoor_factor: float = 0.85
var current_ev100_est: float = -1.8
var player_stride_accum_m: float = 0.0
var ee8_radio_cooldown: float = 11.5
var ee8_world_pos: Vector3 = Vector3(-1.85, 1.05, 1.45)

# Rolling Frame-Time Ring Buffer for Real CHECK_13 Telemetry (avg_fps & fps_1pct_low)
var frame_dt_ring: PackedFloat32Array = PackedFloat32Array()
var frame_dt_idx: int = 0
var peak_vram_mb: float = 0.0

# Mission State Machine & Diegetic Combat Tracking
var mission_state: String = "briefing" # "briefing" | "active" | "victory" | "defeat"
var spawn_grace_timer: float = 0.0
var mission_elapsed: float = 0.0
var player_hp: float = 100.0
var player_is_bleeding: bool = false
var player_bandages: int = 3
var player_stamina: float = 100.0
var player_bpm: float = 72.0
var local_bandage_progress: float = 0.0
var grenades_left: int = 3
var kills: int = 0
var shots_fired: int = 0
var shots_hit: int = 0
var wall_breached: bool = false
var m8_disabled: bool = false
var tnt_detonated: bool = false
var flag_planted: bool = false
var flag_raise_alpha: float = 0.0
var damage_flash: float = 0.0
var objective_text: String = ""
var obj_dist: float = 0.0
var interact_prompt: String = ""
var active_speaker: String = ""
var active_callout_text: String = ""
var active_callout_en: String = ""
var active_callout_pos: Variant = null
var callout_timer: float = 0.0
var callout_idx: int = 0
var victory_title: String = ""
var victory_summary: String = ""
var grenade_danger: bool = false
var grenade_danger_dist: float = 0.0
var queued_audio_events: Array[Dictionary] = []

# Live Tactical Combatants (C++20 TacticalAIKernel Driven), Ragdolls, RigidBody3D Grenades & Decals
var combatants: Array[Dictionary] = []
var ai_combatant_map: Dictionary = {} # int agent_id -> Dictionary combatant
var ai_kernel_driven: bool = false
var v3_3p_ally_glb_path: String = ""
var v3_3p_enemy_glb_path: String = ""
var v3_grenade_glb_path: String = ""
var active_tracers: Array[Dictionary] = []
var active_grenades: Array[Dictionary] = []
var active_blast_lights: Array[Dictionary] = []
var active_spall_bursts: Array[Dictionary] = []
var decal_ring: Array[Decal] = []
var decal_write_idx: int = 0
var decal_textures: Dictionary = {}
var tracer_mesh_instance: MeshInstance3D = null
var tracer_immediate_mesh: ImmediateMesh = null
var discovered_m8_node: Node3D = null
var discovered_m8_pos: Vector3 = Vector3(0.38, 0.0, -11.40)
var discovered_m8_surface_radius: float = 2.0
var discovered_flag_nodes: Array[Node3D] = []
var discovered_flag_base_ys: Array[float] = []
var discovered_flag_pos: Vector3 = Vector3(0.62, 0.0, -7.20)
var discovered_breach_pos: Vector3 = Vector3(-4.55, 0.0, -3.50)
var discovered_tnt_shelter_pos: Vector3 = Vector3(0.05, 0.0, -6.80)
var rng: RandomNumberGenerator = RandomNumberGenerator.new()

# Comfort & Bodycam Shader State (All 5 P0 Motion-Sickness & Ear-Safety Controls + FOV 75-110)
var comfort := {
	"distortion_strength": 0.55,
	"ca_scale": 0.60,
	"grain_amount": 0.020,
	"vignette_strength": 0.42,
	"camera_stability": 1.0,
	"rain_intensity": 0.35,
	"mud_splash": 0.0,
	"wound_desat": 0.0,
	"impact_pulse": 0.0,
	"heartbeat_pulse": 0.0,
	"sprint_velocity": 0.0,
	"tinnitus_safe": false,
	"subtitles_enabled": false,
	"subtitle_mode": "Off",
	"camera_overlay_mode": "Raw1954",
	"fov_deg": 100.0,
}

# Non-Blocking TCP_NODELAY JSON IPC Client -> Native C++20 Combat + TacticalAIKernel Daemon
var ipc_peer: StreamPeerTCP = StreamPeerTCP.new()
var ipc_connected: bool = false
var ipc_rx_buffer: String = ""
var ipc_reconnect_cooldown: float = 0.0
var last_sim_state: Dictionary = {}
var latest_ai_agents: Array = []
var remote_keys: Dictionary = {}
var remote_mouse_left: bool = false
var remote_mouse_right: bool = false

# Weapon mount base transform (hipfire vs Shot 1 ready pose vs ADS vs wall pullback)
const WEAPON_HIP_POS := Vector3(0.185, -0.205, -0.44)
const WEAPON_HIP_ROT_DEG := Vector3(8.5, 16.0, 5.5)
const SHOT1_CAPTURE_WPN_POS := Vector3(0.185, -0.205, -0.44)
const SHOT1_CAPTURE_WPN_ROT_DEG := Vector3(13.5, 29.5, 6.5)
const WEAPON_ADS_POS := Vector3(0.0, -0.075, -0.28)
const WEAPON_PULLBACK_POS := Vector3(0.06, -0.26, -0.14)
const WEAPON_PULLBACK_ROT_DEG := Vector3(38.0, 22.0, -14.0)


func _ready() -> void:
	rng.seed = 19540507
	frame_dt_ring.resize(120)
	frame_dt_ring.fill(1.0 / 60.0)
	_parse_cli_args()
	_verify_hardware_vulkan_adapter()
	_configure_world_environment_and_camera()
	_load_weapon_specs_json()
	_init_decal_textures()
	_configure_shapecasts()

	v3_3p_ally_glb_path = _find_asset_file(V3_3P_ALLY_CANDIDATES, [".glb", ".gltf"])
	v3_3p_enemy_glb_path = _find_asset_file(V3_3P_ENEMY_CANDIDATES, [".glb", ".gltf"])
	v3_grenade_glb_path = _find_asset_file(V3_GRENADE_PROP_CANDIDATES, [".glb", ".gltf"])

	if capture_shots_dir != "":
		ipc_enabled = false
		zero_hud_clean = true
		mission_state = "active"
		call_deferred("_run_capture_shots_pipeline")
		return

	# V3 Doctrine: True Default Zero-HUD!
	zero_hud_clean = true
	arcade_hitmarker_enabled = false
	load_world(initial_scene_key, false)
	_equip_weapon_mesh(active_weapon_id)
	if ipc_enabled:
		_connect_ipc()


func _parse_cli_args() -> void:
	assets_dir = OS.get_environment("P54_ASSETS_DIR")
	if assets_dir == "":
		assets_dir = ProjectSettings.globalize_path("res://../cloud-assets")

	var all_args: PackedStringArray = PackedStringArray()
	all_args.append_array(OS.get_cmdline_args())
	all_args.append_array(OS.get_cmdline_user_args())

	var i := 0
	while i < all_args.size():
		var arg: String = all_args[i]
		if arg == "--assets-dir" and i + 1 < all_args.size():
			assets_dir = all_args[i + 1]
			i += 2
		elif arg.begins_with("--assets-dir="):
			assets_dir = arg.substr("--assets-dir=".length())
			i += 1
		elif arg == "--scene" and i + 1 < all_args.size():
			initial_scene_key = all_args[i + 1]
			scene_explicitly_set = true
			i += 2
		elif arg.begins_with("--scene="):
			initial_scene_key = arg.substr("--scene=".length())
			scene_explicitly_set = true
			i += 1
		elif arg == "--hdri" and i + 1 < all_args.size():
			override_hdri_path = all_args[i + 1]
			i += 2
		elif arg.begins_with("--hdri="):
			override_hdri_path = arg.substr("--hdri=".length())
			i += 1
		elif arg == "--capture-shots" and i + 1 < all_args.size():
			capture_shots_dir = all_args[i + 1]
			i += 2
		elif arg.begins_with("--capture-shots="):
			capture_shots_dir = arg.substr("--capture-shots=".length())
			i += 1
		elif arg == "--ipc-host" and i + 1 < all_args.size():
			ipc_host = all_args[i + 1]
			i += 2
		elif arg == "--ipc-port" and i + 1 < all_args.size():
			ipc_port = int(all_args[i + 1])
			i += 2
		elif arg == "--no-ipc":
			ipc_enabled = false
			i += 1
		elif arg == "--allow-software-debug":
			allow_software_debug = true
			i += 1
		else:
			i += 1

	print("[P54-GODOT V3] Config | assets_dir=%s | scene=%s | ipc=%s:%d | zero_hud=%s" % [
		assets_dir, initial_scene_key, ipc_host, ipc_port, str(zero_hud_clean)
	])


func _verify_hardware_vulkan_adapter() -> void:
	var adapter_name: String = RenderingServer.get_video_adapter_name()
	var adapter_vendor: String = RenderingServer.get_video_adapter_vendor()
	var lower_name: String = adapter_name.to_lower()
	print("[P54-VULKAN] Adapter: %s | Vendor: %s" % [adapter_name, adapter_vendor])

	var is_software: bool = (
		lower_name.find("llvmpipe") != -1
		or lower_name.find("lavapipe") != -1
		or lower_name.find("swiftshader") != -1
		or lower_name.find("softpipe") != -1
	)
	if is_software and not allow_software_debug:
		push_error("[FATAL][P54-VULKAN] CPU software renderer detected (%s)! Hard-aborting." % adapter_name)
		get_tree().quit(42)


func _configure_world_environment_and_camera() -> void:
	if world_env == null:
		return

	var env: Environment = world_env.environment
	if env == null:
		env = Environment.new()
		world_env.environment = env

	env.background_mode = Environment.BG_SKY
	if env.sky == null:
		var sky := Sky.new()
		sky.sky_material = PanoramaSkyMaterial.new()
		sky.radiance_size = Sky.RADIANCE_SIZE_256
		env.sky = sky

	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0

	# V3 Doctrine: Disable leaky SDFGI -> rely on Baked LightmapGI + Interior ReflectionProbe + Full-Res SSAO!
	env.sdfgi_enabled = false

	env.ssil_enabled = true
	env.ssil_radius = 4.0
	env.ssil_intensity = 1.05

	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.15
	env.ssr_fade_out = 1.8
	env.ssr_depth_tolerance = 0.25

	env.ssao_enabled = true
	env.ssao_radius = 1.15
	env.ssao_intensity = 2.35
	env.ssao_power = 1.65
	env.ssao_detail = 0.75

	env.volumetric_fog_enabled = true
	env.volumetric_fog_temporal_reprojection_enabled = true
	env.volumetric_fog_temporal_reprojection_amount = 0.88
	env.volumetric_fog_anisotropy = 0.68
	env.volumetric_fog_gi_inject = 1.10
	env.volumetric_fog_length = 64.0

	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.42
	env.glow_strength = 0.92
	env.glow_bloom = 0.18
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.glow_hdr_threshold = 1.15
	env.glow_hdr_scale = 1.8

	if sun_light != null:
		sun_light.directional_shadow_max_distance = 50.0
		sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
		sun_light.directional_shadow_split_1 = 0.08
		sun_light.directional_shadow_split_2 = 0.22
		sun_light.directional_shadow_split_3 = 0.50
		sun_light.light_angular_distance = 8.0

	# V3 Physical 14mm Bodycam CameraAttributes (Deep Hyperfocal f/8.0 -> sharp 1P hands & bolt!)
	var cam_attr := world_env.camera_attributes
	if cam_attr == null:
		cam_attr = CameraAttributesPhysical.new()
		world_env.camera_attributes = cam_attr

	cam_attr.auto_exposure_enabled = true
	cam_attr.auto_exposure_scale = 0.40
	cam_attr.auto_exposure_speed = AUTO_EXPOSURE_SPEED_DOWN
	if cam_attr is CameraAttributesPhysical:
		var phys := cam_attr as CameraAttributesPhysical
		phys.frustum_focal_length = 14.0
		phys.frustum_focus_distance = 5.5
		phys.exposure_aperture = 8.0
		phys.exposure_shutter_speed = 1.0 / 60.0
		phys.auto_exposure_min_exposure_value = -2.0
		phys.auto_exposure_max_exposure_value = 5.5
	elif cam_attr is CameraAttributesPractical:
		var prac := cam_attr as CameraAttributesPractical
		prac.dof_blur_far_enabled = false
		prac.dof_blur_near_enabled = false

	_apply_camera_hfov(float(comfort["fov_deg"]))


func _apply_camera_hfov(hfov_deg: float) -> void:
	if bodycam_camera == null:
		return
	var clamped_hfov := clampf(hfov_deg, 75.0, 110.0)
	# KEEP_WIDTH makes Camera3D.fov exact Horizontal FOV (104.0 deg HFOV == ~71.5 deg VFOV @ 16:9!)
	bodycam_camera.keep_aspect = Camera3D.KEEP_WIDTH
	bodycam_camera.fov = clamped_hfov


func _configure_shapecasts() -> void:
	if wall_obstruction_cast != null:
		wall_obstruction_cast.add_exception(player_rig)
		wall_obstruction_cast.enabled = true
	if lean_sweep_cast != null:
		lean_sweep_cast.add_exception(player_rig)
		lean_sweep_cast.enabled = true


func _load_weapon_specs_json() -> void:
	var candidates: Array[String] = [
		ProjectSettings.globalize_path("res://../design/gunplay/data/weapons-full-campaign-1946-1954.json"),
		ProjectSettings.globalize_path("res://../design/gunplay/data/weapons-1954-hill-a1.json"),
	]
	for p in candidates:
		if FileAccess.file_exists(p):
			var text := FileAccess.get_file_as_string(p)
			var parsed: Variant = JSON.parse_string(text)
			if parsed is Dictionary:
				var pdict := parsed as Dictionary
				if pdict.has("global_invariants") and pdict["global_invariants"] is Dictionary:
					var inv := pdict["global_invariants"] as Dictionary
					enemy_base_max_hp = float(inv.get("EnemyBaseMaxHealth", 100.0))
				if pdict.has("weapons"):
					for w in pdict["weapons"]:
						if w is Dictionary and w.has("WeaponId"):
							weapon_specs[String(w["WeaponId"])] = w
					print("[P54-DATA] Loaded %d weapon specs (EnemyMaxHP=%.0f) from %s" % [weapon_specs.size(), enemy_base_max_hp, p])
					return


func _find_asset_file(candidates: Array, extensions: Array[String]) -> String:
	var search_roots: Array[String] = [
		assets_dir,
		assets_dir.path_join("v3"),
		assets_dir.path_join("prefabs"),
		assets_dir.path_join("worlds"),
		assets_dir.path_join("glb"),
		assets_dir.path_join("characters"),
		assets_dir.path_join("weapons"),
		assets_dir.path_join("props"),
		assets_dir.path_join("lightmaps"),
		assets_dir.path_join("hdri"),
		assets_dir.path_join("hdris"),
		assets_dir.path_join("polyhaven"),
	]
	for root in search_roots:
		if not DirAccess.dir_exists_absolute(root):
			continue
		for cand in candidates:
			var full := root.path_join(String(cand))
			if FileAccess.file_exists(full):
				return full

	var discovered: Array[String] = []
	for root in search_roots:
		if not DirAccess.dir_exists_absolute(root):
			continue
		var dir := DirAccess.open(root)
		if dir == null:
			continue
		dir.list_dir_begin()
		var fname := dir.get_next()
		while fname != "":
			if not dir.current_is_dir():
				var low := fname.to_lower()
				for ext in extensions:
					if low.ends_with(ext):
						discovered.append(root.path_join(fname))
						break
			fname = dir.get_next()
		dir.list_dir_end()

	for cand in candidates:
		var needle := String(cand).to_lower().get_basename()
		for full in discovered:
			if full.get_file().to_lower().find(needle) != -1:
				return full

	return ""


func _load_glb_scene(glb_path: String) -> Node:
	if glb_path == "" or not FileAccess.file_exists(glb_path):
		return null
	var gltf_doc := GLTFDocument.new()
	var gltf_state := GLTFState.new()
	var err := gltf_doc.append_from_file(glb_path, gltf_state)
	if err != OK:
		push_error("[P54-GLB] Failed (%d): %s" % [err, glb_path])
		return null
	return gltf_doc.generate_scene(gltf_state)


func load_world(scene_key: String, auto_deploy: bool = false) -> bool:
	for child in world_root.get_children():
		world_root.remove_child(child)
		child.queue_free()
	_clear_dynamic_combat_nodes()
	_clear_decal_pool()

	var cfg: Dictionary = WORLD_CATALOG.get(scene_key, WORLD_CATALOG["hill_a1_bunker"])
	active_world_key = scene_key if WORLD_CATALOG.has(scene_key) else "hill_a1_bunker"
	ee8_world_pos = cfg.get("ee8_pos", Vector3(-1.85, 1.05, 1.45))

	# 1. Resolve and load V3 decoupled static world (or V2 fallback .glb)
	var glb_path := ""
	if scene_key.to_lower().ends_with(".glb") and FileAccess.file_exists(scene_key):
		glb_path = scene_key
	else:
		glb_path = _find_asset_file(cfg["glb_candidates"], [".glb", ".gltf"])

	var loaded_ok := false
	if glb_path != "":
		var scene_node := _load_glb_scene(glb_path)
		if scene_node != null:
			world_root.add_child(scene_node)
			_post_process_loaded_glb(scene_node)
			active_glb_path = glb_path
			loaded_ok = true
			print("[P54-WORLD] Loaded world GLB: %s" % glb_path)
	else:
		push_warning("[P54-WORLD] No .glb found for '%s' under '%s'." % [scene_key, assets_dir])

	# 2. Detect & bind V3 4K Cycles Baked Lightmap (.exr) when present
	var lm_cands: Array = cfg.get("lightmap_candidates", [])
	active_lightmap_path = _find_asset_file(lm_cands, [".exr", ".hdr"]) if not lm_cands.is_empty() else ""
	_apply_baked_lightmap_if_present(active_lightmap_path)

	# 3. Load real Poly Haven 2K/4K .exr HDRI sky into PanoramaSkyMaterial
	var hdri_path := override_hdri_path if (override_hdri_path != "" and FileAccess.file_exists(override_hdri_path)) else _find_asset_file(cfg["hdri_candidates"], [".exr", ".hdr"])
	_apply_hdri_sky(hdri_path, float(cfg["sky_energy"]))

	# 4. Configure theater atmosphere, directional key light, ReflectionProbe, practical lights & 3D rain
	if world_env.environment != null:
		world_env.environment.sdfgi_enabled = false
		world_env.environment.volumetric_fog_density = float(cfg["fog_density"])
		world_env.environment.volumetric_fog_albedo = cfg["fog_albedo"]
	if sun_light != null:
		sun_light.light_energy = float(cfg["sun_energy"])
		sun_light.light_color = cfg["sun_color"]
		sun_light.rotation_degrees = cfg["sun_rot_deg"]
		sun_light.directional_shadow_max_distance = 50.0
		sun_light.light_angular_distance = 8.0
	if interior_probe != null:
		interior_probe.visible = (active_world_key == "hill_a1_bunker")
		if active_world_key == "hill_a1_bunker":
			interior_probe.position = Vector3(0.0, 1.25, 1.85)
			interior_probe.size = Vector3(5.6, 2.8, 3.8)
			interior_probe.blend_distance = 0.65
			interior_probe.interior = false
	if active_world_key == "hill_a1_bunker":
		_spawn_bunker_interior_practical_lights()

	comfort["rain_intensity"] = float(cfg["rain_intensity"])
	if rain_particles != null:
		rain_particles.emitting = float(comfort["rain_intensity"]) > 0.08
	current_indoor_flag = bool(cfg["is_indoor_default"])
	prev_indoor_flag = current_indoor_flag
	indoor_factor = 0.85 if current_indoor_flag else 0.0
	current_ev100_est = -1.8 if current_indoor_flag else (3.6 if active_world_key == "hill_a1_bunker" else -0.6)

	# 5. Position PlayerRig at GLB-authored anchor or canonical theater spawn (never double-add harness height!)
	var anchor := _find_authored_spawn_or_camera(world_root)
	if anchor != null:
		var ap := anchor.global_position
		if anchor is Camera3D or ap.y > 0.6:
			player_rig.global_position = Vector3(ap.x, 0.0, ap.z)
		else:
			player_rig.global_position = ap
		var fwd := -anchor.global_basis.z
		player_yaw_rad = atan2(-fwd.x, -fwd.z)
		player_pitch_rad = clampf(asin(clampf(fwd.y, -0.95, 0.95)), -1.15, 1.15)
		print("[P54-WORLD] Aligned to GLB anchor '%s' @ %s (raw_y=%.2f)" % [anchor.name, str(player_rig.global_position), ap.y])
	else:
		player_rig.global_position = cfg["spawn_pos"]
		player_yaw_rad = deg_to_rad(float(cfg["spawn_yaw_deg"]))
		player_pitch_rad = deg_to_rad(float(cfg["spawn_pitch_deg"]))

	spawn_world_pos = player_rig.global_position
	spawn_world_yaw_rad = player_yaw_rad
	spawn_world_pitch_rad = player_pitch_rad
	active_weapon_id = String(cfg["default_weapon"])

	# 6. Tactical Combatants, Landmarks & Mission Reset
	if capture_shots_dir == "":
		_setup_theater_combatants_and_landmarks()
		_reset_mission_progress("active" if auto_deploy else "briefing")
		if ipc_connected:
			_send_ipc_json({"cmd": "reset_vitals", "weapon_id": active_weapon_id, "world_key": active_world_key})
	else:
		mission_state = "active"

	_sync_optics_shader_uniforms()
	return loaded_ok


func _spawn_bunker_interior_practical_lights() -> void:
	var existing := world_root.get_node_or_null("BunkerPracticalLights")
	if existing != null:
		existing.queue_free()
	var container := Node3D.new()
	container.name = "BunkerPracticalLights"
	world_root.add_child(container)

	# 1. Warm 2000K Hurricane Lantern casting authentic amber glow on left ammo crate, pier & puddles
	var lantern := OmniLight3D.new()
	lantern.name = "BunkerHurricaneLantern_2000K"
	lantern.position = Vector3(-1.42, 0.56, 0.82)
	lantern.light_color = Color(1.0, 0.56, 0.22, 1.0)
	lantern.light_energy = 1.85
	lantern.omni_range = 4.6
	lantern.omni_attenuation = 1.4
	lantern.shadow_enabled = true
	lantern.shadow_bias = 0.04
	container.add_child(lantern)

	# 2. Soft damp interior sky-bounce fill so 1P khaki sleeves (Linear 0.14-0.18) & Mosin receiver never crush black
	var bounce := OmniLight3D.new()
	bounce.name = "BunkerInteriorSkyBounce"
	bounce.position = Vector3(0.15, 1.55, 1.45)
	bounce.light_color = Color(0.72, 0.80, 0.88, 1.0)
	bounce.light_energy = 0.55
	bounce.omni_range = 5.5
	bounce.omni_attenuation = 1.2
	bounce.shadow_enabled = false
	container.add_child(bounce)
	print("[P54-LIGHTS] Spawned Hill A1 Bunker 2000K Hurricane Lantern + Soft Sky Bounce")


func _channel_to_mask(ch: int) -> Vector4:
	match ch:
		BaseMaterial3D.TEXTURE_CHANNEL_RED:
			return Vector4(1.0, 0.0, 0.0, 0.0)
		BaseMaterial3D.TEXTURE_CHANNEL_GREEN:
			return Vector4(0.0, 1.0, 0.0, 0.0)
		BaseMaterial3D.TEXTURE_CHANNEL_BLUE:
			return Vector4(0.0, 0.0, 1.0, 0.0)
		BaseMaterial3D.TEXTURE_CHANNEL_ALPHA:
			return Vector4(0.0, 0.0, 0.0, 1.0)
		_:
			return Vector4(0.333333, 0.333333, 0.333333, 0.0)


func _apply_v3_lightmap_shader_recursive(node: Node, lm_tex: Texture2D, stats: Dictionary) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var nlow := mi.name.to_lower()
		var skip_mesh := (
			not mi.visible
			or nlow.contains("colonly")
			or nlow.begins_with("collider_")
			or nlow.begins_with("vista_")
		)
		if not skip_mesh and mi.mesh != null and v3_lightmap_shader != null:
			var scount := mi.mesh.get_surface_count()
			for s in range(scount):
				var fmt: int = mi.mesh.surface_get_format(s)
				var has_uv2: bool = (fmt & Mesh.ARRAY_FORMAT_TEX_UV2) != 0
				var has_vcol: bool = (fmt & Mesh.ARRAY_FORMAT_COLOR) != 0
				if not has_uv2:
					continue
				var base_mat := mi.get_active_material(s)
				if not (base_mat is StandardMaterial3D):
					continue
				var std := base_mat as StandardMaterial3D
				# Leave transparent/alpha-cutout (glass, flag fray, ferns, mist) & emissive surfaces untouched!
				if std.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
					stats["skipped_transparent"] = int(stats["skipped_transparent"]) + 1
					continue
				if std.emission_enabled and std.emission_energy_multiplier > 0.01 and (std.emission.r + std.emission.g + std.emission.b) > 0.01:
					stats["skipped_emissive"] = int(stats["skipped_emissive"]) + 1
					continue
				var mlow := std.resource_name.to_lower()
				if mlow.contains("glass") or mlow.contains("flame") or mlow.contains("wick") or mlow.contains("mist"):
					stats["skipped_emissive"] = int(stats["skipped_emissive"]) + 1
					continue

				var smat := ShaderMaterial.new()
				smat.shader = v3_lightmap_shader
				smat.set_shader_parameter("albedo_color", std.albedo_color)
				if std.albedo_texture != null:
					smat.set_shader_parameter("albedo_tex", std.albedo_texture)
					smat.set_shader_parameter("use_albedo_tex", true)
				else:
					smat.set_shader_parameter("use_albedo_tex", false)

				if std.normal_enabled and std.normal_texture != null:
					smat.set_shader_parameter("normal_tex", std.normal_texture)
					smat.set_shader_parameter("use_normal_tex", true)
					smat.set_shader_parameter("normal_scale", std.normal_scale)
				else:
					smat.set_shader_parameter("use_normal_tex", false)

				smat.set_shader_parameter("roughness_factor", std.roughness)
				smat.set_shader_parameter("metallic_factor", std.metallic)
				smat.set_shader_parameter("specular_factor", std.metallic_specular)
				smat.set_shader_parameter("ao_light_affect", std.ao_light_affect)
				smat.set_shader_parameter("uv1_scale", Vector2(std.uv1_scale.x, std.uv1_scale.y))
				smat.set_shader_parameter("uv1_offset", Vector2(std.uv1_offset.x, std.uv1_offset.y))

				# Packed ORM fast-path only when R=AO, G=Roughness, B=Metallic all share the exact same Texture2D
				var is_packed_orm := (
					std.ao_enabled
					and std.ao_texture != null
					and std.roughness_texture != null
					and std.metallic_texture != null
					and std.ao_texture == std.roughness_texture
					and std.roughness_texture == std.metallic_texture
					and std.ao_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_RED
					and std.roughness_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_GREEN
					and std.metallic_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_BLUE
				)
				if is_packed_orm:
					smat.set_shader_parameter("orm_tex", std.roughness_texture)
					smat.set_shader_parameter("use_orm_tex", true)
				else:
					smat.set_shader_parameter("use_orm_tex", false)
					if std.roughness_texture != null:
						smat.set_shader_parameter("roughness_tex", std.roughness_texture)
						smat.set_shader_parameter("use_roughness_tex", true)
						smat.set_shader_parameter("roughness_channel_mask", _channel_to_mask(std.roughness_texture_channel))
					if std.metallic_texture != null:
						smat.set_shader_parameter("metallic_tex", std.metallic_texture)
						smat.set_shader_parameter("use_metallic_tex", true)
						smat.set_shader_parameter("metallic_channel_mask", _channel_to_mask(std.metallic_texture_channel))
					if std.ao_enabled and std.ao_texture != null:
						smat.set_shader_parameter("ao_tex", std.ao_texture)
						smat.set_shader_parameter("use_ao_tex", true)
						smat.set_shader_parameter("ao_channel_mask", _channel_to_mask(std.ao_texture_channel))

				# glTF COLOR_0 Vertex Color RGBA Weathering (strictly on weathered bunker/terrain surfaces)
				var is_weathering_mesh := (
					has_vcol
					and (
						nlow.contains("bunker_")
						or nlow.contains("terrain")
						or mlow.contains("bunkerconcrete")
						or mlow.contains("redlateritemud")
						or not std.vertex_color_use_as_albedo
					)
				)
				smat.set_shader_parameter("use_vertex_color_weathering", is_weathering_mesh)
				smat.set_shader_parameter("vertex_color_as_albedo", has_vcol and (not is_weathering_mesh) and std.vertex_color_use_as_albedo)
				if is_weathering_mesh:
					var puddle_r := 0.025 if (nlow.contains("floor") or mlow.contains("floor")) else 0.03
					smat.set_shader_parameter("puddle_roughness", puddle_r)
					smat.set_shader_parameter("puddle_specular", 0.65)
					stats["weathered_surfaces"] = int(stats["weathered_surfaces"]) + 1

				if lm_tex != null:
					smat.set_shader_parameter("baked_lightmap_tex", lm_tex)
					smat.set_shader_parameter("use_baked_lightmap", true)
					smat.set_shader_parameter("lightmap_emission_scale", 0.48)
					smat.set_shader_parameter("lightmap_max_irradiance", 1.45)
				else:
					smat.set_shader_parameter("use_baked_lightmap", false)

				mi.set_surface_override_material(s, smat)
				stats["upgraded_surfaces"] = int(stats["upgraded_surfaces"]) + 1

	for child in node.get_children():
		_apply_v3_lightmap_shader_recursive(child, lm_tex, stats)


func _apply_baked_lightmap_if_present(lm_path: String) -> void:
	var lm_tex: Texture2D = null
	var lm_w := 0
	var lm_h := 0
	if lm_path != "" and FileAccess.file_exists(lm_path):
		var img := Image.load_from_file(lm_path)
		if img == null or img.is_empty():
			push_warning("[P54-LIGHTMAP] Failed to decode 4K EXR lightmap: %s" % lm_path)
		else:
			lm_w = img.get_width()
			lm_h = img.get_height()
			lm_tex = ImageTexture.create_from_image(img)
			if lightmap_gi != null:
				lightmap_gi.set_meta("baked_cycles_lightmap_path", lm_path)
				lightmap_gi.set_meta("baked_cycles_lightmap_tex", lm_tex)

	if v3_lightmap_shader == null and ResourceLoader.exists(V3_LIGHTMAP_PBR_SHADER_PATH):
		v3_lightmap_shader = ResourceLoader.load(V3_LIGHTMAP_PBR_SHADER_PATH) as Shader

	if v3_lightmap_shader == null:
		push_warning("[P54-LIGHTMAP] Missing shader: %s" % V3_LIGHTMAP_PBR_SHADER_PATH)
		return

	var stats := {
		"upgraded_surfaces": 0,
		"weathered_surfaces": 0,
		"skipped_transparent": 0,
		"skipped_emissive": 0,
	}
	_apply_v3_lightmap_shader_recursive(world_root, lm_tex, stats)
	print("[P54-LIGHTMAP] V3 UV2 Lightmap (%dx%d, active=%s) bound to %d static surface(s) (%d RGBA-weathered, %d transparent & %d emissive preserved): %s" % [
		lm_w, lm_h, str(lm_tex != null),
		int(stats["upgraded_surfaces"]), int(stats["weathered_surfaces"]),
		int(stats["skipped_transparent"]), int(stats["skipped_emissive"]),
		lm_path
	])


func _apply_hdri_sky(hdri_path: String, sky_energy: float) -> void:
	if world_env == null or world_env.environment == null or world_env.environment.sky == null:
		return
	var sky_mat := world_env.environment.sky.sky_material as PanoramaSkyMaterial
	if sky_mat == null:
		sky_mat = PanoramaSkyMaterial.new()
		world_env.environment.sky.sky_material = sky_mat
	sky_mat.energy_multiplier = sky_energy
	sky_mat.filter = true

	if hdri_path == "" or not FileAccess.file_exists(hdri_path):
		push_warning("[P54-HDRI] No .exr/.hdr HDRI found under '%s'." % assets_dir)
		return

	var img := Image.load_from_file(hdri_path)
	if img != null and not img.is_empty():
		var tex := ImageTexture.create_from_image(img)
		sky_mat.panorama = tex
		active_hdri_path = hdri_path
		print("[P54-HDRI] Bound Poly Haven HDRI sky (%dx%d): %s" % [img.get_width(), img.get_height(), hdri_path])
	else:
		push_error("[P54-HDRI] Failed to decode HDRI image: %s" % hdri_path)


func _is_baked_soldier_mesh_name(nlow: String) -> bool:
	return (
		nlow.contains("shot1_vietminh")
		or nlow.contains("shot2_vietminh")
		or nlow.contains("tuve_barricadedefender")
		or nlow.contains("hanoi_tuve_defender")
		or nlow.contains("frenchinfantry")
	)


func _post_process_loaded_glb(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var nlow := mi.name.to_lower()
		var aabb: AABB = mi.get_aabb()
		var max_dim: float = maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
		var is_soldier_part := _is_baked_soldier_mesh_name(nlow)
		if nlow.contains("-colonly") or nlow.contains("colonly") or nlow.begins_with("collider_"):
			# Runtime GLTFDocument keeps -colonly boxes visible unless hidden explicitly!
			mi.visible = false
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if mi.get_child_count() == 0:
				mi.create_trimesh_collision()
		elif nlow.begins_with("vista_"):
			# Distant misty mountain silhouette & dawn mist ribbons never cast shadows or block sun!
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif max_dim < 0.35 and not is_soldier_part:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			if mi.get_child_count() == 0 and not is_soldier_part:
				mi.create_trimesh_collision()
	elif node is Light3D:
		if active_world_key == "hill_a1_bunker":
			# Prevent duplicate uncalibrated KHR_lights_punctual suns/lanterns from double-lighting Shot 1!
			(node as Light3D).visible = false
	elif node is Camera3D:
		(node as Camera3D).current = false
	elif node is Node3D:
		var low := node.name.to_lower()
		if low.contains("ee8") or low.contains("fieldphone") or low.contains("radio"):
			ee8_world_pos = (node as Node3D).global_position

	for child in node.get_children():
		_post_process_loaded_glb(child)


func _find_authored_spawn_or_camera(node: Node) -> Node3D:
	var nlow := node.name.to_lower()
	if node is Node3D and (
		nlow.find("spawn_player") != -1
		or nlow.find("p54_hero_cam") != -1
		or nlow.find("camera_bodycam") != -1
		or (node is Camera3D and node != bodycam_camera)
	):
		return node as Node3D
	for child in node.get_children():
		var found := _find_authored_spawn_or_camera(child)
		if found != null:
			return found
	return null


# ============================================================================
# V3 Rigged 1P Hands + 8 Weapon Sockets + 1:1 ADS Iron-Sight Alignment
# ============================================================================
func _find_node_fuzzy(root: Node, needle_lower: String) -> Node3D:
	if root == null:
		return null
	if root is Node3D:
		var low := root.name.to_lower()
		if low == needle_lower or low.contains(needle_lower):
			return root as Node3D
	for child in root.get_children():
		var found := _find_node_fuzzy(child, needle_lower)
		if found != null:
			return found
	return null


func _discover_rig_components(node: Node, out: Dictionary) -> void:
	if node is Skeleton3D and out.get("skeleton", null) == null:
		out["skeleton"] = node
	elif node is AnimationPlayer and out.get("anim_player", null) == null:
		out["anim_player"] = node
	elif node is Node3D:
		var nlow := node.name.to_lower()
		var socks := out["sockets"] as Dictionary
		for sname in WEAPON_SOCKET_NAMES:
			var slow := String(sname).to_lower()
			if nlow == slow or (not socks.has(sname) and nlow.contains(slow)):
				socks[sname] = node
	for child in node.get_children():
		_discover_rig_components(child, out)


func _align_1p_arms_to_weapon_sockets(arms_sockets: Dictionary) -> void:
	if arms_model_root == null:
		return

	# 1. Activate baked Idle_Mosin pose first so forearms & fingers wrap the rifle cleanly
	var played_clip := ""
	if arms_anim_player != null:
		var anims := arms_anim_player.get_animation_list()
		for cand in ["idle_mosin", "idle"]:
			for a in anims:
				var aname := String(a)
				if aname.to_lower() == cand or aname.to_lower().contains(cand):
					var ares := arms_anim_player.get_animation(aname)
					if ares != null:
						ares.loop_mode = Animation.LOOP_LINEAR
					arms_anim_player.play(aname)
					arms_anim_player.advance(0.016)
					played_clip = aname
					break
			if played_clip != "":
				break

	arms_model_root.transform = Transform3D.IDENTITY
	if arms_skeleton != null:
		arms_skeleton.force_update_all_bone_transforms()

	var inv_mount := weapon_mount.global_transform.affine_inverse()

	# 2. Target weapon grip sockets (GripSocket_L on forend, GripSocket_R on stock wrist)
	var m_l := Vector3(-0.006, 0.0, -0.245)
	var m_r := Vector3(0.006, -0.016, 0.115)
	if wpn_sockets.has("GripSocket_L") and wpn_sockets["GripSocket_L"] is Node3D:
		m_l = inv_mount * (wpn_sockets["GripSocket_L"] as Node3D).global_position
	if wpn_sockets.has("GripSocket_R") and wpn_sockets["GripSocket_R"] is Node3D:
		m_r = inv_mount * (wpn_sockets["GripSocket_R"] as Node3D).global_position

	# 3. Evaluate 1P hands grip points (eliminates MPFB2 1.33-1.38m standing-origin Y offset!)
	var has_hands := false
	var h_l := Vector3.ZERO
	var h_r := Vector3.ZERO

	if arms_sockets.has("GripSocket_L") and arms_sockets.has("GripSocket_R"):
		var hs_l := arms_sockets["GripSocket_L"] as Node3D
		var hs_r := arms_sockets["GripSocket_R"] as Node3D
		if hs_l != null and hs_r != null:
			h_l = inv_mount * hs_l.global_position
			h_r = inv_mount * hs_r.global_position
			if h_l.distance_to(h_r) > 0.08:
				has_hands = true

	if not has_hands and arms_skeleton != null:
		var b_hl := _find_bone_idx_fuzzy(arms_skeleton, ["hand_l", "lefthand"])
		var b_hr := _find_bone_idx_fuzzy(arms_skeleton, ["hand_r", "righthand"])
		if b_hl >= 0 and b_hr >= 0:
			var skel_to_mount := inv_mount * arms_skeleton.global_transform
			var pl := arms_skeleton.get_bone_global_pose(b_hl)
			var pr := arms_skeleton.get_bone_global_pose(b_hr)
			h_l = skel_to_mount * (pl * Vector3(0.0, 0.045, 0.0))
			h_r = skel_to_mount * (pr * Vector3(0.0, 0.042, 0.0))
			if h_l.distance_to(h_r) > 0.08:
				has_hands = true

	if not has_hands:
		# Explicit MPFB2 standing chest-origin fallback compensation
		arms_model_root.position = Vector3(0.0, -1.36, 0.28)
		print("[P54-1P] Applied fallback MPFB2 origin compensation (-1.36m Y) | clip=%s" % played_clip)
		return

	# 4. Exact 6-DOF upright orthonormal frame alignment mapping (h_r -> h_l) onto (m_r -> m_l)
	var u_h := (h_l - h_r).normalized()
	var u_m := (m_l - m_r).normalized()
	var w_h := u_h.cross(Vector3.UP)
	if w_h.length_squared() < 1e-5:
		w_h = Vector3.RIGHT
	w_h = w_h.normalized()
	var v_h := w_h.cross(u_h).normalized()

	var w_m := u_m.cross(Vector3.UP)
	if w_m.length_squared() < 1e-5:
		w_m = Vector3.RIGHT
	w_m = w_m.normalized()
	var v_m := w_m.cross(u_m).normalized()

	var basis_h := Basis(u_h, v_h, w_h)
	var basis_m := Basis(u_m, v_m, w_m)
	var rot_delta := basis_m * basis_h.transposed()

	var h_mid := 0.5 * (h_l + h_r)
	var m_mid := 0.5 * (m_l + m_r)
	arms_model_root.basis = rot_delta
	arms_model_root.position = m_mid - (rot_delta * h_mid)
	print("[P54-1P] Aligned 1P arms to GripSocket_L/R | clip=%s | offset=%s" % [played_clip, str(arms_model_root.position)])


func _equip_weapon_mesh(weapon_id: String) -> void:
	active_weapon_id = weapon_id
	wpn_model_root = null
	arms_model_root = null
	wpn_skeleton = null
	wpn_anim_player = null
	arms_skeleton = null
	arms_anim_player = null
	wpn_sockets.clear()
	wpn_bolt_bone_idx = -1
	wpn_mag_bone_idx = -1
	wpn_trigger_bone_idx = -1
	wpn_ads_aligned_pos = WEAPON_ADS_POS
	wpn_ads_aligned_rot = Vector3.ZERO

	for child in weapon_mount.get_children():
		if child != muzzle_socket and child != brass_casing_ejector:
			weapon_mount.remove_child(child)
			child.queue_free()

	# Start in canonical hip-ready mount transform
	weapon_mount.position = WEAPON_HIP_POS
	weapon_mount.rotation = Vector3(
		deg_to_rad(WEAPON_HIP_ROT_DEG.x),
		deg_to_rad(WEAPON_HIP_ROT_DEG.y),
		deg_to_rad(WEAPON_HIP_ROT_DEG.z)
	)

	# 1. Mount V3 Rigged 1P Weapon (with V2 fallback)
	var cands: Array = WEAPON_GLB_CANDIDATES.get(weapon_id, [weapon_id.to_lower() + ".glb"])
	var wpn_glb := _find_asset_file(cands, [".glb", ".gltf"])
	if wpn_glb != "":
		var wnode := _load_glb_scene(wpn_glb)
		if wnode is Node3D:
			wpn_model_root = wnode as Node3D
			weapon_mount.add_child(wpn_model_root)
			var winfo := {"skeleton": null, "anim_player": null, "sockets": {}}
			_discover_rig_components(wpn_model_root, winfo)
			wpn_skeleton = winfo["skeleton"] as Skeleton3D
			wpn_anim_player = winfo["anim_player"] as AnimationPlayer
			wpn_sockets = winfo["sockets"] as Dictionary
			if wpn_skeleton != null:
				wpn_skeleton.force_update_all_bone_transforms()
				wpn_bolt_bone_idx = _find_bone_idx_fuzzy(wpn_skeleton, ["boltbone", "bolt_handle", "bolt"])
				wpn_mag_bone_idx = _find_bone_idx_fuzzy(wpn_skeleton, ["magbone", "mag", "clip"])
				wpn_trigger_bone_idx = _find_bone_idx_fuzzy(wpn_skeleton, ["triggerbone", "trigger"])
			_bind_weapon_sockets_and_ads()
			print("[P54-WPN] Mounted 1P weapon (%s): %s | sockets=%d | skel=%s" % [
				weapon_id, wpn_glb, wpn_sockets.size(), str(wpn_skeleton != null)
			])

	# 2. Mount V3 Decoupled 1P Skinned Hands & Sleeves (1p_hands_arms_v3.glb) + Align to GripSocket_L/R
	var arms_glb := _find_asset_file(V3_1P_HANDS_CANDIDATES, [".glb", ".gltf"])
	if arms_glb != "":
		var anode := _load_glb_scene(arms_glb)
		if anode is Node3D:
			arms_model_root = anode as Node3D
			weapon_mount.add_child(arms_model_root)
			var ainfo := {"skeleton": null, "anim_player": null, "sockets": {}}
			_discover_rig_components(arms_model_root, ainfo)
			arms_skeleton = ainfo["skeleton"] as Skeleton3D
			arms_anim_player = ainfo["anim_player"] as AnimationPlayer
			_align_1p_arms_to_weapon_sockets(ainfo["sockets"] as Dictionary)
			print("[P54-1P] Mounted V3 1P Skinned Hands/Arms: %s | skel=%s" % [arms_glb, str(arms_skeleton != null)])


func _find_bone_idx_fuzzy(skel: Skeleton3D, needles: Array[String]) -> int:
	if skel == null:
		return -1
	for b_idx in range(skel.get_bone_count()):
		var bname := skel.get_bone_name(b_idx).to_lower()
		for n in needles:
			if bname == n or bname.contains(n):
				return b_idx
	return -1


func _bind_weapon_sockets_and_ads() -> void:
	# Re-anchor MuzzleSocket & BrassCasingEjector to true weapon socket positions when present
	if wpn_sockets.has("MuzzleSocket") and wpn_sockets["MuzzleSocket"] is Node3D:
		var ms := wpn_sockets["MuzzleSocket"] as Node3D
		var rel_tf := weapon_mount.global_transform.affine_inverse() * ms.global_transform
		muzzle_socket.transform = rel_tf
	if wpn_sockets.has("EjectSocket") and wpn_sockets["EjectSocket"] is Node3D and brass_casing_ejector != null:
		var es := wpn_sockets["EjectSocket"] as Node3D
		var rel_ej := weapon_mount.global_transform.affine_inverse() * es.global_transform
		brass_casing_ejector.position = rel_ej.origin

	# True 1:1 ADS Iron-Sight Alignment from RearSightSocket -> FrontSightSocket!
	if wpn_sockets.has("RearSightSocket") and wpn_sockets.has("FrontSightSocket"):
		var rear_n := wpn_sockets["RearSightSocket"] as Node3D
		var front_n := wpn_sockets["FrontSightSocket"] as Node3D
		var inv_m := weapon_mount.global_transform.affine_inverse()
		var rear_local := inv_m * rear_n.global_position
		var front_local := inv_m * front_n.global_position
		var sight_dir := (front_local - rear_local).normalized()
		if sight_dir.length_squared() > 0.5:
			# Align sight axis strictly along camera -Z with 18cm eye relief behind rear sight
			var pitch_err := asin(clampf(-sight_dir.y, -0.5, 0.5))
			var yaw_err := atan2(sight_dir.x, -sight_dir.z)
			wpn_ads_aligned_rot = Vector3(-pitch_err, -yaw_err, 0.0)
			var rot_basis := Basis.from_euler(wpn_ads_aligned_rot)
			var rotated_rear := rot_basis * rear_local
			wpn_ads_aligned_pos = Vector3(0.0, 0.0, -0.18) - rotated_rear
			print("[P54-ADS] Computed 1:1 Iron-Sight alignment from RearSightSocket->FrontSightSocket: pos=%s" % str(wpn_ads_aligned_pos))


func _play_1p_anim(clip_candidates: Array[String]) -> void:
	for ap in [wpn_anim_player, arms_anim_player]:
		if ap == null:
			continue
		var anims := ap.get_animation_list()
		for cand in clip_candidates:
			var low_c := cand.to_lower()
			for a in anims:
				var low_a := String(a).to_lower()
				if low_a == low_c or low_a.contains(low_c):
					ap.play(a)
					break


func _tick_1p_mechanical_animations(dt: float) -> void:
	# 1. 4-Phase Bolt-Action Cycling (Mosin M44 / MAS-36): Unlock -> Pull (+Eject Brass!) -> Push -> Lock
	if bolt_cycle_anim_t > 0.0:
		bolt_cycle_anim_t = maxf(0.0, bolt_cycle_anim_t - dt)
		var p := 1.0 - (bolt_cycle_anim_t / maxf(0.05, bolt_cycle_dur))
		var pull_frac := 0.0
		var rot_rad := 0.0
		if p < 0.22:
			rot_rad = (p / 0.22) * deg_to_rad(68.0)
		elif p < 0.52:
			rot_rad = deg_to_rad(68.0)
			pull_frac = (p - 0.22) / 0.30
			if not bolt_brass_ejected and p >= 0.40:
				bolt_brass_ejected = true
				_emit_brass_casing_eject()
		elif p < 0.80:
			rot_rad = deg_to_rad(68.0)
			pull_frac = 1.0 - (p - 0.52) / 0.28
		else:
			rot_rad = (1.0 - (p - 0.80) / 0.20) * deg_to_rad(68.0)

		if wpn_skeleton != null and wpn_bolt_bone_idx >= 0:
			var rest := wpn_skeleton.get_bone_rest(wpn_bolt_bone_idx)
			var offset := Vector3(0.0, 0.0, pull_frac * 0.095)
			wpn_skeleton.set_bone_pose_position(wpn_bolt_bone_idx, rest.origin + offset)
			wpn_skeleton.set_bone_pose_rotation(wpn_bolt_bone_idx, rest.basis.get_rotation_quaternion() * Quaternion(Vector3.FORWARD, rot_rad))
	elif wpn_skeleton != null and wpn_bolt_bone_idx >= 0:
		wpn_skeleton.reset_bone_pose(wpn_bolt_bone_idx)

	if reload_anim_t > 0.0:
		reload_anim_t = maxf(0.0, reload_anim_t - dt)
	if mag_check_anim_t > 0.0:
		mag_check_anim_t = maxf(0.0, mag_check_anim_t - dt)
	if dry_fire_anim_t > 0.0:
		dry_fire_anim_t = maxf(0.0, dry_fire_anim_t - dt)
	if bandage_anim_t > 0.0:
		bandage_anim_t = maxf(0.0, bandage_anim_t - dt)


func _compute_1p_action_pose_offsets() -> Dictionary:
	var pos_off := Vector3.ZERO
	var rot_off := Vector3.ZERO
	if bolt_cycle_anim_t > 0.0:
		var p := 1.0 - (bolt_cycle_anim_t / maxf(0.05, bolt_cycle_dur))
		var env := sin(p * PI)
		pos_off += Vector3(-0.015 * env, 0.008 * env, 0.032 * env)
		rot_off += Vector3(deg_to_rad(4.5 * env), deg_to_rad(-6.0 * env), deg_to_rad(-18.0 * env))
	if reload_anim_t > 0.0:
		var p := 1.0 - (reload_anim_t / maxf(0.05, reload_anim_dur))
		var env := sin(p * PI)
		pos_off += Vector3(-0.035 * env, -0.055 * env, 0.04 * env)
		rot_off += Vector3(deg_to_rad(14.0 * env), deg_to_rad(18.0 * env), deg_to_rad(-32.0 * env))
	if mag_check_anim_t > 0.0:
		var p := 1.0 - (mag_check_anim_t / maxf(0.05, mag_check_dur))
		var env := sin(p * PI)
		pos_off += Vector3(-0.04 * env, 0.025 * env, 0.05 * env)
		rot_off += Vector3(deg_to_rad(8.0 * env), deg_to_rad(28.0 * env), deg_to_rad(42.0 * env))
	if dry_fire_anim_t > 0.0:
		var env := dry_fire_anim_t / 0.14
		rot_off += Vector3(deg_to_rad(-1.6 * env), 0.0, deg_to_rad(1.8 * env))
	if bandage_anim_t > 0.0:
		var env := clampf(bandage_anim_t / 0.45, 0.0, 1.0)
		pos_off += Vector3(0.04 * env, -0.18 * env, 0.08 * env)
		rot_off += Vector3(deg_to_rad(-28.0 * env), deg_to_rad(15.0 * env), deg_to_rad(-20.0 * env))
	return {"pos": pos_off, "rot": rot_off}


func _emit_brass_casing_eject() -> void:
	if brass_casing_ejector != null:
		brass_casing_ejector.restart()
		brass_casing_ejector.emitting = true
	var ej_pos := brass_casing_ejector.global_position if brass_casing_ejector != null else weapon_mount.global_position
	var floor_surf := _sample_floor_surface_tag(player_rig.global_position)
	_push_audio_event({
		"type": "shell_drop",
		"surface": floor_surf,
		"pos": _vec3_arr(ej_pos),
		"occ": 0.0,
		"indoor_factor": indoor_factor,
	})


# ============================================================================
# Decal Pool (Bullet Holes & Scorch Marks) + Material GPUParticles3D Spall
# ============================================================================
func _init_decal_textures() -> void:
	var configs := {
		"wood": Color(0.10, 0.07, 0.04, 0.92),
		"brick": Color(0.24, 0.11, 0.08, 0.92),
		"mud": Color(0.13, 0.08, 0.05, 0.85),
		"concrete": Color(0.14, 0.14, 0.13, 0.92),
		"metal": Color(0.05, 0.05, 0.06, 0.95),
		"scorch": Color(0.04, 0.035, 0.03, 0.88),
	}
	for k in configs.keys():
		var col: Color = configs[k]
		var img := Image.create(32, 32, false, Image.FORMAT_RGBA8)
		for y in range(32):
			for x in range(32):
				var dx := (float(x) - 15.5) / 15.5
				var dy := (float(y) - 15.5) / 15.5
				var r := sqrt(dx * dx + dy * dy)
				var alpha := clampf(1.0 - smoothstep(0.18, 0.96, r), 0.0, 1.0) * col.a
				var core := clampf(1.0 - r * 1.4, 0.0, 1.0)
				img.set_pixel(x, y, Color(col.r * (1.0 - 0.65 * core), col.g * (1.0 - 0.65 * core), col.b * (1.0 - 0.65 * core), alpha))
		decal_textures[k] = ImageTexture.create_from_image(img)


func _clear_decal_pool() -> void:
	for d in decal_ring:
		if d != null and is_instance_valid(d):
			d.queue_free()
	decal_ring.clear()
	decal_write_idx = 0


func _spawn_impact_decal(hit_pos: Vector3, hit_normal: Vector3, surface_tag: String, size_m: float = 0.14) -> void:
	if decal_pool_root == null or surface_tag == "flesh":
		return
	var decal: Decal = null
	if decal_ring.size() < MAX_DECALS:
		decal = Decal.new()
		decal_pool_root.add_child(decal)
		decal_ring.append(decal)
	else:
		decal = decal_ring[decal_write_idx % MAX_DECALS]
		decal_write_idx = (decal_write_idx + 1) % MAX_DECALS
	if decal == null or not is_instance_valid(decal):
		return
	var tex: Texture2D = decal_textures.get(surface_tag, decal_textures.get("concrete", null))
	decal.texture_albedo = tex
	decal.size = Vector3(size_m, 0.22, size_m)
	decal.global_position = hit_pos + hit_normal * 0.01
	var up_axis := hit_normal.normalized()
	if up_axis.length_squared() < 0.2:
		up_axis = Vector3.UP
	var ref_vec := Vector3.FORWARD if absf(up_axis.dot(Vector3.FORWARD)) < 0.9 else Vector3.RIGHT
	var x_axis := ref_vec.cross(up_axis).normalized()
	var z_axis := x_axis.cross(up_axis).normalized()
	decal.global_basis = Basis(x_axis, up_axis, z_axis)


func _spawn_impact_spall(hit_pos: Vector3, hit_normal: Vector3, surface_tag: String, burst_scale: float = 1.0) -> void:
	if vfx_root == null or impact_spall_template == null:
		return
	var sp := impact_spall_template.duplicate() as GPUParticles3D
	if sp == null:
		return
	var sp_col := Color(0.46, 0.36, 0.28, 0.85)
	if surface_tag == "wood":
		sp_col = Color(0.55, 0.38, 0.20, 0.90)
	elif surface_tag == "brick":
		sp_col = Color(0.62, 0.28, 0.20, 0.88)
	elif surface_tag == "mud":
		sp_col = Color(0.36, 0.20, 0.12, 0.88)
	elif surface_tag == "concrete":
		sp_col = Color(0.68, 0.66, 0.62, 0.82)
	elif surface_tag == "metal":
		sp_col = Color(1.0, 0.78, 0.32, 0.95)
	elif surface_tag == "flesh":
		sp_col = Color(0.32, 0.04, 0.04, 0.72)
	elif surface_tag == "blast":
		sp_col = Color(0.24, 0.18, 0.14, 0.86)

	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = sp_col
	mat.roughness = 0.88
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	if surface_tag == "metal" or surface_tag == "blast":
		mat.emission_enabled = true
		mat.emission = Color(1.0, 0.58, 0.18, 1.0)
		mat.emission_energy_multiplier = 2.8 if surface_tag == "metal" else 1.8
	var qm := QuadMesh.new()
	qm.size = Vector2(0.11, 0.11) * burst_scale
	qm.material = mat
	sp.draw_pass_1 = qm
	sp.amount = clampi(int(round(18.0 * burst_scale)), 10, 64)
	sp.one_shot = true
	vfx_root.add_child(sp)
	sp.global_position = hit_pos + hit_normal * 0.03
	var nrm := hit_normal.normalized()
	if nrm.length_squared() > 0.2 and absf(nrm.dot(Vector3.UP)) < 0.98:
		sp.look_at(hit_pos + nrm, Vector3.UP)
	sp.restart()
	sp.emitting = true
	active_spall_bursts.append({"node": sp, "ttl": 0.95})


# ============================================================================
# 3D Spatial Acoustics: Continuous 6-Ray indoor_factor, 1-Ray occ & Footsteps
# ============================================================================
func _vec3_arr(v: Vector3) -> Array:
	return [snappedf(v.x, 0.001), snappedf(v.y, 0.001), snappedf(v.z, 0.001)]


func _get_listener_pose() -> Dictionary:
	var cam_tf := bodycam_camera.global_transform
	var fwd := (-cam_tf.basis.z).normalized()
	var up := cam_tf.basis.y.normalized()
	return {
		"pos": _vec3_arr(cam_tf.origin),
		"fwd": _vec3_arr(fwd),
		"up": _vec3_arr(up),
	}


func _compute_audio_occlusion(src_pos: Vector3) -> float:
	var space := get_world_3d().direct_space_state
	if space == null or bodycam_camera == null:
		return 0.0
	var cam_pos := bodycam_camera.global_position
	if cam_pos.distance_to(src_pos) < 0.45:
		return 0.0
	var q := PhysicsRayQueryParameters3D.create(cam_pos, src_pos)
	q.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty():
		return 0.0
	var obj: Object = hit.get("collider", null)
	if obj is Node and (obj as Node).has_meta("combatant_id"):
		return 0.0
	var cname := (obj.name.to_lower() if obj is Node else "")
	if cname.contains("concrete") or cname.contains("bunker") or cname.contains("brick") or cname.contains("wall"):
		return 0.78
	if cname.contains("sandbag") or cname.contains("mud") or cname.contains("clay") or cname.contains("trench"):
		return 0.62
	if cname.contains("wood") or cname.contains("door") or cname.contains("crate"):
		return 0.38
	return 0.55


func _sample_floor_surface_tag(world_pos: Vector3) -> String:
	var space := get_world_3d().direct_space_state
	if space == null:
		return "concrete" if indoor_factor >= 0.5 else "mud"
	var q := PhysicsRayQueryParameters3D.create(world_pos + Vector3(0.0, 0.4, 0.0), world_pos - Vector3(0.0, 1.2, 0.0))
	q.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty():
		return "concrete" if indoor_factor >= 0.5 else "mud"
	var obj: Object = hit.get("collider", null)
	var cname := (obj.name.to_lower() if obj is Node else "")
	if cname.contains("wood") or cname.contains("plank") or cname.contains("duckboard") or cname.contains("floor_wood"):
		return "wood"
	if cname.contains("brick") or cname.contains("cobble") or cname.contains("pave"):
		return "brick"
	if cname.contains("metal") or cname.contains("iron") or cname.contains("steel"):
		return "metal"
	if cname.contains("concrete") or cname.contains("bunker") or cname.contains("stone"):
		return "concrete"
	if cname.contains("mud") or cname.contains("clay") or cname.contains("trench") or cname.contains("terrain") or cname.contains("sandbag"):
		return "mud"
	return "concrete" if indoor_factor >= 0.5 else "mud"


func _update_acoustic_environment_and_exposure(dt: float) -> void:
	var space := get_world_3d().direct_space_state
	if space == null:
		return
	var origin := harness_pivot.global_position
	var fwd := -bodycam_camera.global_basis.z.normalized()
	var dirs: Array[Vector3] = [
		Vector3.UP,
		Vector3.RIGHT,
		Vector3.LEFT,
		Vector3.FORWARD,
		Vector3.BACK,
		(Vector3.UP + fwd).normalized(),
	]
	var weights: Array[float] = [0.40, 0.12, 0.12, 0.12, 0.12, 0.12]
	var raw_indoor := 0.0
	var ceiling_hit := false
	for idx in range(dirs.size()):
		var q := PhysicsRayQueryParameters3D.create(origin, origin + dirs[idx] * 6.0)
		q.exclude = [player_rig.get_rid()]
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			var d := origin.distance_to(hit["position"])
			var closeness := clampf(1.0 - (d / 6.0) * 0.45, 0.45, 1.0)
			raw_indoor += weights[idx] * closeness
			if idx == 0:
				ceiling_hit = true

	indoor_factor = lerpf(indoor_factor, clampf(raw_indoor, 0.0, 1.0), clampf(dt * 6.0, 0.0, 1.0))
	current_indoor_flag = ceiling_hit or (indoor_factor >= 0.50)

	var target_ev := lerpf(4.6 if active_world_key == "hill_a1_bunker" else -0.4, -1.8, indoor_factor)
	var adapt_rate := AUTO_EXPOSURE_SPEED_DOWN if current_indoor_flag else AUTO_EXPOSURE_SPEED_UP
	current_ev100_est = lerpf(current_ev100_est, target_ev, clampf(dt * adapt_rate, 0.0, 1.0))

	if world_env != null and world_env.camera_attributes != null and current_indoor_flag != prev_indoor_flag:
		world_env.camera_attributes.auto_exposure_speed = (
			AUTO_EXPOSURE_SPEED_DOWN if current_indoor_flag else AUTO_EXPOSURE_SPEED_UP
		)
		prev_indoor_flag = current_indoor_flag

	# Keep 3D Rain Curtain centered above player outside cover
	if rain_particles != null:
		rain_particles.global_position = Vector3(player_rig.global_position.x, player_rig.global_position.y + 6.5, player_rig.global_position.z)

	# Ambient periodic French EE-8 field telephone crackle inside Hill A1 bunker!
	if mission_state == "active" and active_world_key == "hill_a1_bunker":
		ee8_radio_cooldown -= dt
		if ee8_radio_cooldown <= 0.0:
			ee8_radio_cooldown = rng.randf_range(16.0, 26.0)
			var d_ee8 := player_rig.global_position.distance_to(ee8_world_pos)
			if d_ee8 <= 18.0:
				_push_audio_event({
					"type": "ee8_radio_french",
					"pos": _vec3_arr(ee8_world_pos),
					"occ": snappedf(_compute_audio_occlusion(ee8_world_pos), 0.02),
					"indoor_factor": snappedf(indoor_factor, 0.02),
				})


# ============================================================================
# Skinned 3P Soldiers + C++20 TacticalAIKernel + PhysicalBoneSimulator3D Ragdoll
# ============================================================================
func _clear_dynamic_combat_nodes() -> void:
	combatants.clear()
	ai_combatant_map.clear()
	ai_kernel_driven = false
	active_tracers.clear()
	for gr in active_grenades:
		var rb: Variant = gr.get("body", null)
		if rb is Node and is_instance_valid(rb):
			(rb as Node).queue_free()
	active_grenades.clear()
	for bl in active_blast_lights:
		var lnode: Variant = bl.get("light", null)
		if lnode is Node and is_instance_valid(lnode):
			(lnode as Node).queue_free()
	active_blast_lights.clear()
	for sb in active_spall_bursts:
		var sn: Variant = sb.get("node", null)
		if sn is Node and is_instance_valid(sn):
			(sn as Node).queue_free()
	active_spall_bursts.clear()
	discovered_m8_node = null
	discovered_flag_nodes.clear()
	discovered_flag_base_ys.clear()
	tracer_mesh_instance = null
	tracer_immediate_mesh = null
	if dynamic_props_root != null:
		for child in dynamic_props_root.get_children():
			dynamic_props_root.remove_child(child)
			child.queue_free()


func _ensure_tracer_renderer() -> void:
	if tracer_mesh_instance != null and is_instance_valid(tracer_mesh_instance):
		return
	tracer_immediate_mesh = ImmediateMesh.new()
	tracer_mesh_instance = MeshInstance3D.new()
	tracer_mesh_instance.name = "BallisticTracerStreaks"
	tracer_mesh_instance.mesh = tracer_immediate_mesh
	tracer_mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var tmat := StandardMaterial3D.new()
	tmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tmat.albedo_color = Color(1.0, 0.80, 0.36, 1.0)
	tmat.emission_enabled = true
	tmat.emission = Color(1.0, 0.68, 0.22, 1.0)
	tmat.emission_energy_multiplier = 4.5
	tracer_mesh_instance.material_override = tmat
	dynamic_props_root.add_child(tracer_mesh_instance)


func _classify_baked_soldier_group(node_name: String) -> Dictionary:
	var low := node_name.to_lower()
	if low.contains("shot1_vietminh_summitally") or low.contains("shot1_vietminh"):
		return {"group": "shot1_vm_ally", "faction": "VM", "is_enemy": false}
	if low.contains("shot2_vietminh_trenchpointman") or low.contains("shot2_vietminh_pointman") or low.contains("shot2_vietminh"):
		return {"group": "shot2_vm_ally", "faction": "VM", "is_enemy": false}
	if low.contains("tuve_barricadedefender") or low.contains("hanoi_tuve_defender"):
		return {"group": "hanoi_vm_ally", "faction": "VM", "is_enemy": false}
	if low.contains("frenchinfantry_l"):
		return {"group": "hanoi_fr_enemy_l", "faction": "FR", "is_enemy": true}
	if low.contains("frenchinfantry_r"):
		return {"group": "hanoi_fr_enemy_r", "faction": "FR", "is_enemy": true}
	return {}


func _collect_glb_soldiers_and_landmarks(node: Node, soldier_groups: Dictionary, group_meta: Dictionary) -> void:
	var low := node.name.to_lower()
	if node is Node3D:
		var n3 := node as Node3D
		if discovered_m8_node == null and low.contains("m8_greyhound"):
			discovered_m8_node = n3
		elif low.contains("hilla1_vn_flag") or low.contains("hilla1_flagpole"):
			discovered_flag_nodes.append(n3)
		elif low.contains("blasted14cmbrickwall"):
			discovered_breach_pos = n3.global_position

	if node is MeshInstance3D:
		var cls := _classify_baked_soldier_group(node.name)
		if not cls.is_empty():
			var gkey := String(cls["group"])
			if not soldier_groups.has(gkey):
				soldier_groups[gkey] = []
				group_meta[gkey] = cls
			(soldier_groups[gkey] as Array).append(node)

	for child in node.get_children():
		_collect_glb_soldiers_and_landmarks(child, soldier_groups, group_meta)


func _compute_meshes_world_bounds(meshes: Array) -> Dictionary:
	var has_any := false
	var min_pt := Vector3(1e9, 1e9, 1e9)
	var max_pt := Vector3(-1e9, -1e9, -1e9)
	for item in meshes:
		if item is MeshInstance3D:
			var mi := item as MeshInstance3D
			var aabb := mi.get_aabb()
			for c_idx in range(8):
				var corner := mi.global_transform * aabb.get_endpoint(c_idx)
				min_pt.x = minf(min_pt.x, corner.x)
				min_pt.y = minf(min_pt.y, corner.y)
				min_pt.z = minf(min_pt.z, corner.z)
				max_pt.x = maxf(max_pt.x, corner.x)
				max_pt.y = maxf(max_pt.y, corner.y)
				max_pt.z = maxf(max_pt.z, corner.z)
				has_any = true
	if not has_any:
		return {"valid": false, "feet": Vector3.ZERO, "height": 1.68}
	var feet := Vector3((min_pt.x + max_pt.x) * 0.5, min_pt.y, (min_pt.z + max_pt.z) * 0.5)
	var h := clampf(max_pt.y - min_pt.y, 1.15, 1.90)
	return {"valid": true, "feet": feet, "height": h}


func _sample_ground_y(pos: Vector3, fallback_y: float) -> float:
	var space := get_world_3d().direct_space_state
	if space == null:
		return fallback_y
	var q := PhysicsRayQueryParameters3D.create(
		Vector3(pos.x, pos.y + 4.5, pos.z),
		Vector3(pos.x, pos.y - 4.5, pos.z)
	)
	q.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(q)
	if not hit.is_empty():
		var hp: Vector3 = hit["position"]
		return hp.y
	return fallback_y


func _tint_cloned_enemy_uniform(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var low := mi.name.to_lower()
		if low.contains("uniform") or low.contains("jacket") or low.contains("trousers") or low.contains("helmet") or low.contains("webbing") or low.contains("cloth"):
			var scount := mi.get_surface_override_material_count()
			for s_idx in range(scount):
				var base_mat := mi.get_active_material(s_idx)
				if base_mat is StandardMaterial3D:
					var dup := (base_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
					dup.albedo_color = dup.albedo_color * Color(0.76, 0.80, 0.88, 1.0)
					mi.set_surface_override_material(s_idx, dup)
	for child in node.get_children():
		_tint_cloned_enemy_uniform(child)


func _strip_cloned_attachments(node: Node) -> void:
	for child in node.get_children():
		if child is StaticBody3D or child is OmniLight3D:
			node.remove_child(child)
			child.queue_free()


func _find_soldier_rig_nodes(node: Node, out: Dictionary) -> void:
	if node is Skeleton3D and out.get("skeleton", null) == null:
		out["skeleton"] = node
	elif node is AnimationPlayer and out.get("anim_player", null) == null:
		out["anim_player"] = node
	elif node is PhysicalBoneSimulator3D and out.get("phys_sim", null) == null:
		out["phys_sim"] = node
	for child in node.get_children():
		_find_soldier_rig_nodes(child, out)


func _register_combatant_pivot(
	cid: String,
	agent_id: int,
	faction: String,
	is_enemy: bool,
	pivot: Node3D,
	soldier_height: float
) -> Dictionary:
	var hitbox := StaticBody3D.new()
	hitbox.name = ("EnemyHitbox_%s_FrenchSoldier" % cid) if is_enemy else ("AllyHitbox_%s_Soldier" % cid)
	hitbox.set_meta("combatant_id", cid)
	hitbox.set_meta("agent_id", agent_id)
	hitbox.set_meta("is_enemy", is_enemy)
	hitbox.set_meta("soldier_height", soldier_height)
	var col_shape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = clampf(soldier_height, 1.15, 1.85)
	col_shape.shape = cap
	col_shape.position = Vector3(0.0, cap.height * 0.5, 0.0)
	hitbox.add_child(col_shape)
	pivot.add_child(hitbox)

	var mlight := OmniLight3D.new()
	mlight.name = "MuzzleFlash_%s" % cid
	mlight.visible = false
	mlight.light_color = Color(1.0, 0.68, 0.28, 1.0)
	mlight.light_energy = 7.5
	mlight.omni_range = 8.0
	mlight.omni_attenuation = 1.6
	mlight.shadow_enabled = false
	mlight.position = Vector3(0.0, soldier_height * 0.68, -0.45)
	pivot.add_child(mlight)

	var rig_info := {"skeleton": null, "anim_player": null, "phys_sim": null}
	_find_soldier_rig_nodes(pivot, rig_info)
	var skel := rig_info["skeleton"] as Skeleton3D

	var entry := {
		"id": cid,
		"agent_id": agent_id,
		"faction": faction,
		"is_enemy": is_enemy,
		"pivot": pivot,
		"hitbox": hitbox,
		"collision_shape": col_shape,
		"muzzle_light": mlight,
		"skeleton": skel,
		"anim_player": rig_info["anim_player"] as AnimationPlayer,
		"phys_sim": rig_info["phys_sim"] as PhysicalBoneSimulator3D,
		"spine_bone_idx": _find_bone_idx_fuzzy(skel, ["spine2", "spine1", "spine", "chest"]),
		"hips_bone_idx": _find_bone_idx_fuzzy(skel, ["hips", "pelvis", "root"]),
		"base_pos": pivot.global_position,
		"base_yaw": pivot.rotation.y,
		"soldier_height": soldier_height,
		"hp": enemy_base_max_hp,
		"max_hp": enemy_base_max_hp,
		"alive": true,
		"ragdoll_started": false,
		"ragdoll_timer": 0.0,
		"ragdoll_frozen": false,
		"ragdoll_body": null,
		"suppressed_timer": 0.0,
		"crouch_alpha": 0.0,
		"peek_alpha": 0.0,
		"stagger_sec": 0.0,
		"muzzle_flash_timer": 0.0,
		"los_detect_timer": 0.0,
		"fire_cooldown": rng.randf_range(1.2, 2.4),
		"burst_remaining": 0,
		"burst_timer": 0.0,
		"first_shot_taken": false,
		"grenade_cooldown": rng.randf_range(13.0, 19.0),
		"stride_accum": 0.0,
		"prev_pos": pivot.global_position,
		"active_anim": "",
	}
	combatants.append(entry)
	if agent_id > 0:
		ai_combatant_map[agent_id] = entry
	return entry


func _instantiate_skinned_3p_soldier(is_enemy: bool, node_name: String, world_pos: Vector3, fallback_template: Node3D) -> Dictionary:
	var prefab_path := v3_3p_enemy_glb_path if is_enemy else v3_3p_ally_glb_path
	var pivot := Node3D.new()
	pivot.name = node_name
	dynamic_props_root.add_child(pivot)
	pivot.global_position = world_pos
	var sheight := 1.72 if is_enemy else 1.66

	if prefab_path != "":
		var inst := _load_glb_scene(prefab_path)
		if inst is Node3D:
			pivot.add_child(inst)
			if is_enemy and prefab_path == v3_3p_ally_glb_path:
				_tint_cloned_enemy_uniform(inst)
			return {"pivot": pivot, "height": sheight, "skinned": true}

	if fallback_template != null and is_instance_valid(fallback_template):
		var dup := fallback_template.duplicate() as Node3D
		_strip_cloned_attachments(dup)
		if is_enemy:
			_tint_cloned_enemy_uniform(dup)
		dup.name = node_name
		pivot.queue_free()
		dynamic_props_root.add_child(dup)
		dup.global_position = world_pos
		return {"pivot": dup, "height": 1.62, "skinned": false}

	return {"pivot": pivot, "height": sheight, "skinned": false}


var _cached_fallback_soldier_template: Node3D = null

func _setup_theater_combatants_and_landmarks() -> void:
	_ensure_tracer_renderer()
	_cached_fallback_soldier_template = null
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])

	discovered_m8_pos = meta.get("m8_pos", Vector3(0.38, 0.0, -11.40))
	discovered_flag_pos = meta.get("flag_pos", Vector3(0.62, 0.0, -7.20))
	discovered_breach_pos = meta.get("breach_pos", Vector3(-4.55, 0.0, -3.50))
	discovered_tnt_shelter_pos = meta.get("tnt_shelter_pos", Vector3(0.05, 0.0, -6.80))

	var soldier_groups: Dictionary = {}
	var group_meta: Dictionary = {}
	_collect_glb_soldiers_and_landmarks(world_root, soldier_groups, group_meta)

	if discovered_m8_node != null:
		discovered_m8_pos = discovered_m8_node.global_position
		discovered_m8_surface_radius = 2.0

	if not discovered_flag_nodes.is_empty():
		var fpos := Vector3.ZERO
		for fn in discovered_flag_nodes:
			fpos += fn.global_position
			discovered_flag_base_ys.append(fn.position.y)
		discovered_flag_pos = fpos / float(discovered_flag_nodes.size())
		if discovered_flag_pos.length() < 0.25:
			discovered_flag_pos = meta.get("flag_pos", Vector3(0.62, 0.0, -7.20))
			discovered_flag_pos.y = _sample_ground_y(discovered_flag_pos, 0.0)
	else:
		discovered_flag_pos.y = _sample_ground_y(discovered_flag_pos, 0.0)

	# Collect V2 baked soldiers if present (for clean fallback cloning when V3 prefabs aren't staged yet)
	var enemy_agent_id := 101
	var ally_agent_id := 201
	var enemy_count := 0
	var ally_count := 0

	for gkey in soldier_groups.keys():
		var meshes: Array = soldier_groups[gkey]
		var ginfo: Dictionary = group_meta[gkey]
		var bounds := _compute_meshes_world_bounds(meshes)
		if not bool(bounds["valid"]):
			continue
		var feet_pos: Vector3 = bounds["feet"]
		var sheight: float = float(bounds["height"])
		var pivot := Node3D.new()
		pivot.name = "Combatant_%s" % String(gkey)
		dynamic_props_root.add_child(pivot)
		pivot.global_position = feet_pos
		for mi in meshes:
			if mi is Node3D:
				(mi as Node3D).reparent(pivot, true)
		var is_enemy := bool(ginfo["is_enemy"])
		var faction := String(ginfo["faction"])
		var aid := enemy_agent_id if is_enemy else ally_agent_id
		if is_enemy:
			enemy_agent_id += 1
			enemy_count += 1
		else:
			ally_agent_id += 1
			ally_count += 1
		_register_combatant_pivot(String(gkey), aid, faction, is_enemy, pivot, sheight)
		if _cached_fallback_soldier_template == null:
			_cached_fallback_soldier_template = pivot

	# Deploy full V3 tactical roster: 4 Enemies + 2 Allies (mapped 1:1 to TacticalAIKernel IDs 101..104, 201..202!)
	var desired_enemies: Array = meta.get("enemy_positions", [])
	for idx in range(enemy_count, desired_enemies.size()):
		var tpos: Vector3 = desired_enemies[idx]
		tpos.y = _sample_ground_y(tpos, 0.0)
		var built := _instantiate_skinned_3p_soldier(true, "Combatant_FR_%d" % enemy_agent_id, tpos, _cached_fallback_soldier_template)
		var epiv := built["pivot"] as Node3D
		var to_spawn := spawn_world_pos - tpos
		to_spawn.y = 0.0
		if to_spawn.length() > 0.1:
			epiv.rotation.y = atan2(-to_spawn.x, -to_spawn.z)
		_register_combatant_pivot("fr_agent_%d" % enemy_agent_id, enemy_agent_id, "FR", true, epiv, float(built["height"]))
		enemy_agent_id += 1
		enemy_count += 1

	var ally_base: Vector3 = meta.get("ally_pos", Vector3(1.32, 0.88, -5.65))
	var extra_allies: Array[Vector3] = [ally_base, Vector3(-2.80, 0.0, -2.20)]
	for a_idx in range(ally_count, 2):
		var apos: Vector3 = extra_allies[mini(a_idx, extra_allies.size() - 1)]
		apos.y = _sample_ground_y(apos, apos.y)
		var built_a := _instantiate_skinned_3p_soldier(false, "Combatant_VM_%d" % ally_agent_id, apos, _cached_fallback_soldier_template)
		var apiv := built_a["pivot"] as Node3D
		if active_world_key == "hill_a1_bunker" and a_idx == 0:
			apiv.rotation.y = deg_to_rad(14.0)
		var reg_a := _register_combatant_pivot("vm_agent_%d" % ally_agent_id, ally_agent_id, "VM", false, apiv, float(built_a["height"]))
		if active_world_key == "hill_a1_bunker" and a_idx == 0:
			_play_3p_anim(reg_a, ["Kneel_Cover_Aim", "Kneel", "Crouch_Aim"])
			_mount_3p_rifle_on_soldier(apiv, reg_a.get("skeleton", null) as Skeleton3D)
		ally_agent_id += 1
		ally_count += 1


func _play_3p_anim(c: Dictionary, clip_candidates: Array[String]) -> void:
	var ap := c.get("anim_player", null) as AnimationPlayer
	if ap == null:
		return
	var anims := ap.get_animation_list()
	for cand in clip_candidates:
		var low_c := cand.to_lower()
		for a in anims:
			var aname := String(a)
			var low_a := aname.to_lower()
			if low_a == low_c or low_a.contains(low_c):
				if String(c["active_anim"]) != aname:
					c["active_anim"] = aname
					ap.play(aname, 0.18)
				return


func _activate_soldier_ragdoll(c: Dictionary, impulse_m_s: Vector3) -> void:
	if bool(c["ragdoll_started"]):
		return
	c["ragdoll_started"] = true
	c["ragdoll_timer"] = 0.0
	c["ragdoll_frozen"] = false
	var pivot := c["pivot"] as Node3D
	var col := c["collision_shape"] as CollisionShape3D
	if col != null and is_instance_valid(col):
		col.disabled = true
	var ml := c["muzzle_light"] as OmniLight3D
	if ml != null and is_instance_valid(ml):
		ml.visible = false
	var ap := c.get("anim_player", null) as AnimationPlayer
	if ap != null:
		ap.stop()

	var skel := c.get("skeleton", null) as Skeleton3D
	if skel != null and is_instance_valid(skel):
		var sim := c.get("phys_sim", null) as PhysicalBoneSimulator3D
		if sim == null or not is_instance_valid(sim):
			sim = PhysicalBoneSimulator3D.new()
			sim.name = "RagdollSimulator_%s" % String(c["id"])
			skel.add_child(sim)
			# Auto-create lightweight capsule PhysicalBone3D chain for major skeletal bones
			var bone_count := mini(skel.get_bone_count(), 16)
			for b_idx in range(bone_count):
				var bname := skel.get_bone_name(b_idx)
				var low_b := bname.to_lower()
				if low_b.contains("hips") or low_b.contains("spine") or low_b.contains("head") or low_b.contains("arm") or low_b.contains("leg") or low_b.contains("thigh"):
					var pb := PhysicalBone3D.new()
					pb.bone_name = bname
					pb.mass = 6.5 if (low_b.contains("hips") or low_b.contains("spine")) else 2.2
					var pcs := CollisionShape3D.new()
					var pcap := CapsuleShape3D.new()
					pcap.radius = 0.09
					pcap.height = 0.28
					pcs.shape = pcap
					pb.add_child(pcs)
					sim.add_child(pb)
			c["phys_sim"] = sim
		sim.physical_bones_start_simulation()
		for child in sim.get_children():
			if child is PhysicalBone3D:
				(child as PhysicalBone3D).apply_central_impulse(impulse_m_s * 1.4)
		return

	# True RigidBody3D physics ragdoll fallback for unskinned V2 GLB meshes (ZERO 90-deg bowling-pin lerp!)
	if pivot != null and is_instance_valid(pivot):
		var rb := RigidBody3D.new()
		rb.name = "RagdollBody_%s" % String(c["id"])
		rb.mass = 72.0
		rb.linear_damp = 1.6
		rb.angular_damp = 2.4
		var rcs := CollisionShape3D.new()
		var rcap := CapsuleShape3D.new()
		rcap.radius = 0.28
		rcap.height = clampf(float(c["soldier_height"]) * 0.85, 1.0, 1.65)
		rcs.shape = rcap
		rcs.position = Vector3(0.0, rcap.height * 0.5, 0.0)
		rb.add_child(rcs)
		dynamic_props_root.add_child(rb)
		rb.global_transform = pivot.global_transform
		pivot.reparent(rb, true)
		var imp := impulse_m_s
		if imp.length() < 0.8:
			imp = Vector3(rng.randf_range(-1.5, 1.5), 0.6, rng.randf_range(-2.5, -1.0))
		rb.apply_impulse(imp * 24.0, Vector3(0.0, float(c["soldier_height"]) * 0.65, 0.0))
		c["ragdoll_body"] = rb


func _tick_ragdoll_auto_freeze(c: Dictionary, dt: float) -> void:
	if not bool(c["ragdoll_started"]) or bool(c["ragdoll_frozen"]):
		return
	var rt := float(c["ragdoll_timer"]) + dt
	c["ragdoll_timer"] = rt
	if rt >= RAGDOLL_FREEZE_SEC:
		c["ragdoll_frozen"] = true
		var sim := c.get("phys_sim", null) as PhysicalBoneSimulator3D
		if sim != null and is_instance_valid(sim):
			sim.physical_bones_stop_simulation()
		var rb := c.get("ragdoll_body", null) as RigidBody3D
		if rb != null and is_instance_valid(rb):
			rb.freeze = true


func _sync_tactical_ai_agents(agents: Array, dt: float) -> void:
	if agents.is_empty():
		return
	ai_kernel_driven = true
	var player_eye := harness_pivot.global_position

	for ag_var in agents:
		if not (ag_var is Dictionary):
			continue
		var ag: Dictionary = ag_var as Dictionary
		var aid := int(ag.get("agent_id", 0))
		var faction_id := int(ag.get("faction", 1))
		var is_enemy := (faction_id == 1)
		var pos_arr: Array = ag.get("pos_m", [0.0, 0.0, -8.0])
		var target_pos := Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2]))
		target_pos.y = _sample_ground_y(target_pos, target_pos.y)

		if not ai_combatant_map.has(aid):
			var built := _instantiate_skinned_3p_soldier(
				is_enemy,
				"Combatant_%s_%d" % ["FR" if is_enemy else "VM", aid],
				target_pos,
				_cached_fallback_soldier_template
			)
			_register_combatant_pivot(
				"%s_agent_%d" % ["fr" if is_enemy else "vm", aid],
				aid,
				"FR" if is_enemy else "VM",
				is_enemy,
				built["pivot"] as Node3D,
				float(built["height"])
			)

		var c: Dictionary = ai_combatant_map[aid]
		var pivot := c["pivot"] as Node3D
		if pivot == null or not is_instance_valid(pivot):
			continue

		var alive_ai := int(ag.get("alive", 1)) != 0
		c["hp"] = float(ag.get("health", c["hp"]))

		# Lethal death -> PhysicalBoneSimulator3D ragdoll (auto-freezes after 2.5s!)
		if not alive_ai or int(ag.get("ragdoll_active", 0)) != 0:
			if bool(c["alive"]):
				c["alive"] = false
				kills += (1 if is_enemy else 0)
				_check_all_enemies_cleared_callout()
			var imp_arr: Array = ag.get("ragdoll_impulse_m_s", [0.0, 0.5, -2.5])
			var imp_vec := Vector3(float(imp_arr[0]), float(imp_arr[1]), float(imp_arr[2]))
			_activate_soldier_ragdoll(c, imp_vec)
			_tick_ragdoll_auto_freeze(c, dt)
			continue

		# Decay muzzle flash light
		var mft := float(c["muzzle_flash_timer"])
		if mft > 0.0:
			mft -= dt
			c["muzzle_flash_timer"] = mft
			if mft <= 0.0:
				var ml := c["muzzle_light"] as OmniLight3D
				if ml != null and is_instance_valid(ml):
					ml.visible = false

		# Smooth grounded movement & stride-driven 3D footsteps (ZERO -0.34m floor-sink hack!)
		var prev_p: Vector3 = pivot.global_position
		var next_p := prev_p.lerp(target_pos, clampf(dt * 8.5, 0.0, 1.0))
		next_p.y = _sample_ground_y(next_p, target_pos.y)
		pivot.global_position = next_p

		var horiz_move := Vector2(next_p.x - prev_p.x, next_p.z - prev_p.z).length()
		var move_speed := horiz_move / maxf(dt, 0.004)
		c["stride_accum"] = float(c["stride_accum"]) + horiz_move
		if float(c["stride_accum"]) >= 1.35:
			c["stride_accum"] = 0.0
			var f_surf := _sample_floor_surface_tag(next_p)
			_push_audio_event({
				"type": "footstep",
				"surface": f_surf,
				"is_enemy": is_enemy,
				"faction": "CEFEO" if is_enemy else "PAVN",
				"pos": _vec3_arr(next_p),
				"occ": snappedf(_compute_audio_occlusion(next_p + Vector3.UP * 0.35), 0.02),
				"indoor_factor": snappedf(indoor_factor, 0.02),
			})

		# Facing yaw, crouch, peek & hit-stagger pose blending
		var desired_yaw := deg_to_rad(float(ag.get("godot_yaw_deg", 0.0)))
		pivot.rotation.y = lerp_angle(pivot.rotation.y, desired_yaw, clampf(dt * 8.0, 0.0, 1.0))

		var crouch_a := clampf(float(ag.get("crouch_alpha", 0.0)), 0.0, 1.0)
		var peek_side := int(ag.get("peek_side", 0))
		var stagger := float(ag.get("hit_stagger_sec", 0.0))
		c["crouch_alpha"] = crouch_a
		c["peek_alpha"] = lerpf(float(c["peek_alpha"]), float(peek_side), clampf(dt * 9.0, 0.0, 1.0))
		c["stagger_sec"] = stagger

		var skel := c.get("skeleton", null) as Skeleton3D
		var spine_idx := int(c.get("spine_bone_idx", -1))
		var hips_idx := int(c.get("hips_bone_idx", -1))
		if skel != null and spine_idx >= 0:
			var spine_rest := skel.get_bone_rest(spine_idx)
			var lean_roll := float(c["peek_alpha"]) * deg_to_rad(18.0)
			var flinch_pitch := deg_to_rad(-22.0) * clampf(stagger * 3.5, 0.0, 1.0)
			var crouch_pitch := deg_to_rad(16.0) * crouch_a
			skel.set_bone_pose_rotation(
				spine_idx,
				spine_rest.basis.get_rotation_quaternion() * Quaternion.from_euler(Vector3(crouch_pitch + flinch_pitch, 0.0, lean_roll))
			)
		if skel != null and hips_idx >= 0:
			var hips_rest := skel.get_bone_rest(hips_idx)
			skel.set_bone_pose_position(hips_idx, hips_rest.origin + Vector3(0.0, -0.32 * crouch_a, 0.0))

		# AnimationPlayer state blending (skinned 3P clips)
		if stagger > 0.01:
			_play_3p_anim(c, ["Hit_Stagger", "Stagger", "Flinch", "Hit"])
		elif int(ag.get("wants_reload", 0)) != 0:
			_play_3p_anim(c, ["Reload", "Rifle_Reload"])
		elif int(ag.get("wants_grenade", 0)) != 0:
			_play_3p_anim(c, ["Grenade_Throw", "Throw"])
		elif move_speed > 2.8:
			_play_3p_anim(c, ["Sprint", "Run"])
		elif move_speed > 0.35:
			_play_3p_anim(c, ["Walk_Crouch", "Crouch_Walk"] if crouch_a > 0.5 else ["Walk", "Jog"])
		elif crouch_a > 0.5:
			_play_3p_anim(c, ["Crouch_Idle", "Crouch_Aim", "Crouch"])
		else:
			_play_3p_anim(c, ["Idle_Aim", "Rifle_Idle", "Idle"])

		# Tactical Reload Audio
		if int(ag.get("wants_reload", 0)) != 0 and int(c.get("was_reloading", 0)) == 0:
			_push_audio_event({
				"type": "reload",
				"pos": _vec3_arr(next_p + Vector3.UP * 1.25),
				"occ": snappedf(_compute_audio_occlusion(next_p + Vector3.UP * 1.25), 0.02),
				"indoor_factor": snappedf(indoor_factor, 0.02),
			})
		c["was_reloading"] = int(ag.get("wants_reload", 0))

		# TacticalAIKernel Callout Codes (1..13) -> 3D Spatial Voice & Optional Directional Subtitles
		var call_code := int(ag.get("callout_code", 0))
		if call_code > 0 and AI_CALLOUT_TABLE.has(call_code):
			var cl: Dictionary = AI_CALLOUT_TABLE[call_code]
			var voice_pos := next_p + Vector3.UP * 1.55
			var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
			active_speaker = String(meta.get("enemy_speaker", "FR")) if is_enemy else String(meta.get("ally_speaker", "PAVN"))
			active_callout_text = String(cl["vi"])
			active_callout_en = String(cl["en"])
			active_callout_pos = _vec3_arr(voice_pos)
			_push_audio_event({
				"type": String(cl["type"]),
				"loc_id": String(cl["loc_id"]),
				"speaker": active_speaker,
				"vi": active_callout_text,
				"en": active_callout_en,
				"text": active_callout_text,
				"pos": active_callout_pos,
				"occ": snappedf(_compute_audio_occlusion(voice_pos), 0.02),
				"indoor_factor": snappedf(indoor_factor, 0.02),
			})

		# TacticalAIKernel Fire Intent with Humanized Spread (ZERO aimbot!)
		var aim_arr: Array = ag.get("aim_target_m", [player_eye.x, player_eye.y, player_eye.z])
		var aim_pt := Vector3(float(aim_arr[0]), float(aim_arr[1]), float(aim_arr[2]))
		var muzzle_h := float(c["soldier_height"]) * (0.52 if crouch_a > 0.5 else 0.72)
		var agent_muzzle := next_p + Vector3(0.0, muzzle_h, 0.0)

		if mission_state == "active" and spawn_grace_timer <= 0.0 and int(ag.get("wants_fire", 0)) != 0:
			var spread_deg := maxf(1.0, float(ag.get("fire_spread_deg", 3.5)))
			if is_enemy:
				_fire_enemy_round(c, agent_muzzle, aim_pt, agent_muzzle.distance_to(player_eye), spread_deg)
			else:
				_fire_ally_round(c, agent_muzzle, aim_pt, spread_deg)

		# TacticalAIKernel Grenade Intent -> Real Physics-Bouncing RigidBody3D Grenade!
		if mission_state == "active" and spawn_grace_timer <= 0.0 and int(ag.get("wants_grenade", 0)) != 0:
			if is_enemy:
				_throw_enemy_grenade(agent_muzzle, aim_pt)
			else:
				var to_t := aim_pt - agent_muzzle
				var vel := Vector3(to_t.x, 0.0, to_t.z).normalized() * clampf(Vector2(to_t.x, to_t.z).length() * 0.72, 5.5, 13.0)
				vel.y = 5.2
				_spawn_live_grenade(agent_muzzle, vel, 3.2, false)


func _reset_mission_progress(initial_state: String) -> void:
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	mission_state = initial_state
	spawn_grace_timer = SPAWN_GRACE_SEC
	mission_elapsed = 0.0
	player_hp = 100.0
	player_is_bleeding = false
	player_bandages = 3
	player_stamina = 100.0
	player_bpm = 72.0
	local_bandage_progress = 0.0
	grenades_left = 3
	kills = 0
	shots_fired = 0
	shots_hit = 0
	wall_breached = false
	m8_disabled = false
	tnt_detonated = false
	flag_planted = false
	flag_raise_alpha = 0.0
	damage_flash = 0.0
	grenade_danger = false
	grenade_danger_dist = 0.0
	victory_title = ""
	victory_summary = ""
	callout_timer = 0.0
	callout_idx = 0
	active_speaker = String(meta["briefing_speaker"])
	active_callout_text = String(meta["briefing_text"])
	active_callout_en = ""
	active_callout_pos = null

	player_rig.global_position = spawn_world_pos
	player_rig.velocity = Vector3.ZERO
	player_yaw_rad = spawn_world_yaw_rad
	player_pitch_rad = spawn_world_pitch_rad
	stance = 0
	prev_stance = 0
	player_stride_accum_m = 0.0
	_update_collision_stance()

	active_tracers.clear()
	for gr in active_grenades:
		var rb: Variant = gr.get("body", null)
		if rb is Node and is_instance_valid(rb):
			(rb as Node).queue_free()
	active_grenades.clear()
	for bl in active_blast_lights:
		var lnode: Variant = bl.get("light", null)
		if lnode is Node and is_instance_valid(lnode):
			(lnode as Node).queue_free()
	active_blast_lights.clear()

	for c in combatants:
		c["hp"] = float(c["max_hp"])
		c["alive"] = true
		c["ragdoll_started"] = false
		c["ragdoll_timer"] = 0.0
		c["ragdoll_frozen"] = false
		c["suppressed_timer"] = 0.0
		c["crouch_alpha"] = 0.0
		c["peek_alpha"] = 0.0
		c["stagger_sec"] = 0.0
		c["muzzle_flash_timer"] = 0.0
		c["los_detect_timer"] = 0.0
		c["fire_cooldown"] = rng.randf_range(1.4, 2.6)
		c["burst_remaining"] = 0
		c["burst_timer"] = 0.0
		c["first_shot_taken"] = false
		c["grenade_cooldown"] = rng.randf_range(13.0, 20.0)
		var sim := c.get("phys_sim", null) as PhysicalBoneSimulator3D
		if sim != null and is_instance_valid(sim):
			sim.physical_bones_stop_simulation()
		var pivot := c["pivot"] as Node3D
		var rb := c.get("ragdoll_body", null) as RigidBody3D
		if rb != null and is_instance_valid(rb):
			if pivot != null and is_instance_valid(pivot):
				pivot.reparent(dynamic_props_root, true)
			rb.queue_free()
			c["ragdoll_body"] = null
		if pivot != null and is_instance_valid(pivot):
			pivot.global_position = c["base_pos"]
			pivot.rotation = Vector3(0.0, float(c["base_yaw"]), 0.0)
		var col := c["collision_shape"] as CollisionShape3D
		if col != null and is_instance_valid(col):
			col.disabled = false
		var ml := c["muzzle_light"] as OmniLight3D
		if ml != null and is_instance_valid(ml):
			ml.visible = false

	for idx in range(discovered_flag_nodes.size()):
		var fn := discovered_flag_nodes[idx]
		if fn != null and is_instance_valid(fn) and idx < discovered_flag_base_ys.size():
			fn.position.y = discovered_flag_base_ys[idx]
	if discovered_m8_node != null and is_instance_valid(discovered_m8_node):
		discovered_m8_node.rotation.z = 0.0
		_set_node_lights_enabled(discovered_m8_node, true)

	_update_objective_and_prompt()
	mission_state_changed.emit(mission_state, active_world_key)


func _deploy_from_briefing() -> void:
	if mission_state != "briefing":
		return
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	mission_state = "active"
	spawn_grace_timer = SPAWN_GRACE_SEC
	var ally_lines: Array = meta.get("ally_callouts", [])
	active_speaker = String(meta.get("ally_speaker", "ĐỒNG ĐỘI"))
	active_callout_text = String(ally_lines[0]) if not ally_lines.is_empty() else "Xuất kích!"
	_push_audio_event({
		"type": "callout_vi",
		"speaker": active_speaker,
		"vi": active_callout_text,
		"text": active_callout_text,
		"pos": _vec3_arr(player_rig.global_position + Vector3(-1.5, 1.5, -1.5)),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})
	_update_objective_and_prompt()
	mission_state_changed.emit(mission_state, active_world_key)
	print("[P54-MISSION] Deployed into ACTIVE combat (%s)" % active_world_key)


func _restart_current_mission() -> void:
	var cfg: Dictionary = WORLD_CATALOG.get(active_world_key, WORLD_CATALOG["hill_a1_bunker"])
	active_weapon_id = String(cfg["default_weapon"])
	_equip_weapon_mesh(active_weapon_id)
	_reset_mission_progress("active")
	_send_ipc_json({"cmd": "reset_vitals", "weapon_id": active_weapon_id, "world_key": active_world_key})


func _count_enemies() -> Dictionary:
	var alive_n := 0
	var total_n := 0
	for c in combatants:
		if bool(c["is_enemy"]):
			total_n += 1
			if bool(c["alive"]):
				alive_n += 1
	return {"alive": alive_n, "total": total_n}


func _push_audio_event(ev: Dictionary) -> void:
	if queued_audio_events.size() < 36:
		queued_audio_events.append(ev)


func _set_node_lights_enabled(node: Node, enabled: bool) -> void:
	if node is Light3D:
		(node as Light3D).visible = enabled
	for child in node.get_children():
		_set_node_lights_enabled(child, enabled)


# ============================================================================
# Native C++20 Combat + TacticalAIKernel Daemon TCP_NODELAY IPC (127.0.0.1:8056)
# ============================================================================
func _connect_ipc() -> void:
	ipc_connected = false
	ipc_rx_buffer = ""
	ipc_peer = StreamPeerTCP.new()
	var err := ipc_peer.connect_to_host(ipc_host, ipc_port)
	if err != OK:
		ipc_reconnect_cooldown = 1.0


func _poll_ipc(dt: float) -> void:
	if not ipc_enabled:
		return

	ipc_peer.poll()
	var status := ipc_peer.get_status()
	if status == StreamPeerTCP.STATUS_CONNECTED:
		if not ipc_connected:
			ipc_connected = true
			ipc_peer.set_no_delay(true)
			print("[P54-IPC] Connected to Native C++20 Combat + TacticalAIKernel Daemon at %s:%d (TCP_NODELAY)" % [ipc_host, ipc_port])
			_send_ipc_json({
				"cmd": "hello",
				"engine": "godot_4_4_forward_plus",
				"world": active_world_key,
				"weapon": active_weapon_id,
				"mission_state": mission_state,
			})
		var avail := ipc_peer.get_available_bytes()
		if avail > 0:
			ipc_rx_buffer += ipc_peer.get_utf8_string(avail)
			var lines := ipc_rx_buffer.split("\n")
			ipc_rx_buffer = lines[lines.size() - 1]
			for idx in range(lines.size() - 1):
				var line := lines[idx].strip_edges()
				if line != "":
					_handle_ipc_message(line)
	elif status == StreamPeerTCP.STATUS_NONE or status == StreamPeerTCP.STATUS_ERROR:
		ipc_connected = false
		ipc_reconnect_cooldown -= dt
		if ipc_reconnect_cooldown <= 0.0:
			ipc_reconnect_cooldown = 1.0
			_connect_ipc()


func _send_ipc_json(payload: Dictionary) -> void:
	if not ipc_connected:
		return
	var msg := JSON.stringify(payload) + "\n"
	ipc_peer.put_data(msg.to_utf8_buffer())


func _handle_ipc_message(line: String) -> void:
	var parsed: Variant = JSON.parse_string(line)
	if not (parsed is Dictionary):
		return
	var msg: Dictionary = parsed as Dictionary

	if msg.has("sim_state") and msg["sim_state"] is Dictionary:
		last_sim_state = msg["sim_state"]
		_apply_cpp_sim_events(last_sim_state)

	if msg.has("ai_agents") and msg["ai_agents"] is Array:
		latest_ai_agents = msg["ai_agents"] as Array

	if msg.has("ballistic_result") and msg["ballistic_result"] is Dictionary:
		_apply_cpp_ballistic_result(msg["ballistic_result"] as Dictionary)

	if msg.has("remote_keys") and msg["remote_keys"] is Dictionary:
		remote_keys = msg["remote_keys"]
	if msg.has("remote_mouse_left"):
		remote_mouse_left = bool(msg["remote_mouse_left"])
	if msg.has("remote_mouse_right"):
		remote_mouse_right = bool(msg["remote_mouse_right"])

	if msg.has("commands") and msg["commands"] is Array:
		for cmd_item in msg["commands"]:
			if cmd_item is Dictionary:
				_execute_remote_command(cmd_item)


func _execute_remote_command(cmd: Dictionary) -> void:
	var ctype := String(cmd.get("type", ""))
	match ctype:
		"switch":
			var theater := String(cmd.get("theater", "hill_a1"))
			var act := int(cmd.get("act", 4))
			var auto_start := bool(cmd.get("auto_start", false))
			if theater == "hanoi_1946":
				load_world("hanoi_1946", auto_start)
			elif act == 4:
				load_world("hill_a1_bunker", auto_start)
			else:
				load_world("hill_a1_trench", auto_start)
			_equip_weapon_mesh(active_weapon_id)
		"start", "enter":
			if mission_state == "briefing":
				_deploy_from_briefing()
			elif mission_state == "victory" or mission_state == "defeat":
				_restart_current_mission()
		"restart":
			_restart_current_mission()
		"interact":
			if mission_state == "briefing":
				_deploy_from_briefing()
			elif mission_state == "active":
				interact_edge_queued = true
		"grenade":
			if mission_state == "active":
				grenade_edge_queued = true
		"stance":
			stance = clampi(int(cmd.get("stance", 0)), 0, 2)
			_update_collision_stance()
		"weapon":
			var wid := String(cmd.get("weapon_id", "WPN_MosinM44"))
			if active_world_key == "hanoi_1946" and wid in ["WPN_MosinM44", "WPN_PPSh41", "WPN_MAT49"]:
				wid = "WPN_StenMkII"
			_equip_weapon_mesh(wid)
		"zero_hud":
			if cmd.has("enabled"):
				zero_hud_clean = bool(cmd["enabled"])
			else:
				zero_hud_clean = not zero_hud_clean
		"comfort":
			for k in ["distortion_strength", "ca_scale", "grain_amount", "vignette_strength", "camera_stability", "rain_intensity", "fov_deg"]:
				if cmd.has(k):
					comfort[k] = float(cmd[k])
			if cmd.has("tinnitus_safe"):
				comfort["tinnitus_safe"] = bool(cmd["tinnitus_safe"])
			if cmd.has("subtitles_enabled"):
				comfort["subtitles_enabled"] = bool(cmd["subtitles_enabled"])
			if cmd.has("subtitle_mode"):
				comfort["subtitle_mode"] = String(cmd["subtitle_mode"])
			if cmd.has("camera_overlay_mode"):
				comfort["camera_overlay_mode"] = String(cmd["camera_overlay_mode"])
			if comfort.has("fov_deg"):
				_apply_camera_hfov(float(comfort["fov_deg"]))
		"tnt":
			if active_world_key != "hanoi_1946" and mission_state == "active":
				tnt_edge_queued = true
				_trigger_tnt960_feedback()


# ============================================================================
# Input, Physics, ShapeCast3D Pullback / Lean Sweep & True Muzzle Ballistics
# ============================================================================
func _unhandled_input(event: InputEvent) -> void:
	if capture_shots_dir != "":
		return

	if event is InputEventKey:
		var kev := event as InputEventKey
		if kev.pressed and not kev.echo and (kev.keycode == KEY_ENTER or kev.keycode == KEY_KP_ENTER):
			if mission_state == "briefing":
				_deploy_from_briefing()
				return
			elif mission_state == "victory" or mission_state == "defeat":
				_restart_current_mission()
				return

	if event is InputEventMouseMotion:
		mouse_delta_accum += (event as InputEventMouseMotion).relative
	elif event.is_action_pressed("toggle_zero_hud"):
		zero_hud_clean = not zero_hud_clean
	elif event.is_action_pressed("fire"):
		if mission_state == "briefing":
			_deploy_from_briefing()
		elif mission_state == "active":
			fire_edge_queued = true
	elif event.is_action_pressed("interact"):
		if mission_state == "briefing":
			_deploy_from_briefing()
		elif mission_state == "active":
			interact_edge_queued = true
	elif event.is_action_pressed("stance_crouch"):
		if mission_state == "active":
			stance = 0 if stance == 1 else 1
			_update_collision_stance()
	elif event.is_action_pressed("stance_prone"):
		if mission_state == "active":
			stance = 0 if stance == 2 else 2
			_update_collision_stance()
	elif event.is_action_pressed("throw_grenade"):
		if mission_state == "active":
			grenade_edge_queued = true
	elif event.is_action_pressed("detonate_tnt"):
		if active_world_key != "hanoi_1946" and mission_state == "active":
			tnt_edge_queued = true
			_trigger_tnt960_feedback()
	elif event.is_action_pressed("weapon_1"):
		_request_weapon_equip("WPN_MAS36" if active_world_key == "hanoi_1946" else "WPN_MosinM44")
	elif event.is_action_pressed("weapon_2"):
		_request_weapon_equip("WPN_StenMkII" if active_world_key == "hanoi_1946" else "WPN_PPSh41")
	elif event.is_action_pressed("weapon_3"):
		_request_weapon_equip("WPN_StenMkII" if active_world_key == "hanoi_1946" else "WPN_MAT49")
	elif event.is_action_pressed("weapon_4"):
		_request_weapon_equip("WPN_BomBaCang" if active_world_key == "hanoi_1946" else "WPN_MAS36")


func _request_weapon_equip(weapon_id: String) -> void:
	_equip_weapon_mesh(weapon_id)
	_push_audio_event({
		"type": "gear_rustle",
		"pos": _vec3_arr(harness_pivot.global_position),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})
	_send_ipc_json({"cmd": "equip", "weapon_id": weapon_id})


func _update_collision_stance() -> void:
	var cap := player_collision.shape as CapsuleShape3D
	if cap == null:
		return
	var target_h := STAND_CAPSULE_HEIGHT_M
	if stance == 1:
		target_h = CROUCH_CAPSULE_HEIGHT_M
	elif stance == 2:
		target_h = PRONE_CAPSULE_HEIGHT_M
	cap.height = target_h
	player_collision.position.y = target_h * 0.5
	if stance != prev_stance:
		prev_stance = stance
		_push_audio_event({
			"type": "gear_rustle",
			"pos": _vec3_arr(harness_pivot.global_position),
			"occ": 0.0,
			"indoor_factor": snappedf(indoor_factor, 0.02),
		})


func _physics_process(delta: float) -> void:
	if capture_shots_dir != "":
		return

	frame_dt_ring[frame_dt_idx % frame_dt_ring.size()] = maxf(0.001, delta)
	frame_dt_idx = (frame_dt_idx + 1) % frame_dt_ring.size()

	var dt := clampf(delta, 0.004, 0.05)
	sim_time += dt
	_poll_ipc(dt)

	var is_active := (mission_state == "active")
	if is_active:
		mission_elapsed += dt
		if spawn_grace_timer > 0.0:
			spawn_grace_timer = maxf(0.0, spawn_grace_timer - dt)

	# 1. Measure real 3D Wall-Obstruction distance via ShapeCast3D sphere sweep (cm)
	var wall_dist_cm := _measure_wall_obstruction_cm()

	# 2. Gather local + remote browser input packet
	var move_fwd := 0.0
	var move_right := 0.0
	var lean_target := 0.0
	var ads_held := false
	var fire_held := false
	var sprint_held := false
	var reload_held := false
	var bandage_held := false

	if is_active:
		move_fwd = Input.get_axis("move_back", "move_forward")
		move_right = Input.get_axis("move_left", "move_right")
		lean_target = Input.get_axis("lean_left", "lean_right")
		if bool(remote_keys.get("keyw", false)):
			move_fwd += 1.0
		if bool(remote_keys.get("keys", false)):
			move_fwd -= 1.0
		if bool(remote_keys.get("keyd", false)):
			move_right += 1.0
		if bool(remote_keys.get("keya", false)):
			move_right -= 1.0
		if bool(remote_keys.get("keye", false)):
			lean_target += 1.0
		if bool(remote_keys.get("keyq", false)):
			lean_target -= 1.0
		move_fwd = clampf(move_fwd, -1.0, 1.0)
		move_right = clampf(move_right, -1.0, 1.0)
		lean_target = clampf(lean_target, -1.0, 1.0)

		ads_held = Input.is_action_pressed("ads") or remote_mouse_right
		fire_held = Input.is_action_pressed("fire") or remote_mouse_left
		sprint_held = Input.is_action_pressed("sprint") or bool(remote_keys.get("shiftleft", false))
		reload_held = Input.is_action_pressed("reload_or_magcheck") or bool(remote_keys.get("keyr", false))
		bandage_held = Input.is_action_pressed("bandage") or bool(remote_keys.get("keyh", false))

	var sens := 0.16 if not ads_held else 0.09
	var look_yaw_deg := mouse_delta_accum.x * sens
	var look_pitch_deg := -mouse_delta_accum.y * sens
	mouse_delta_accum = Vector2.ZERO

	if is_active and active_weapon_id == "WPN_BomBaCang" and (fire_edge_queued or remote_mouse_left):
		if _try_hanoi_bom_ba_cang_assault():
			fire_edge_queued = false
			remote_mouse_left = false

	if is_active and interact_edge_queued:
		_handle_mission_interact()
	if is_active and not ipc_connected:
		if fire_edge_queued and obstruction_alpha < 0.72 and active_weapon_id != "WPN_BomBaCang":
			_execute_muzzle_ballistic_shot()
		if grenade_edge_queued:
			_throw_player_grenade()
		_tick_offline_vitals(dt, bandage_held)

	# 3. Tick TacticalAIKernel (authoritative C++20 agents) or offline fallback, RigidBody3D grenades & VFX
	if not latest_ai_agents.is_empty():
		_sync_tactical_ai_agents(latest_ai_agents, dt)
	elif is_active:
		_tick_combatants_ai_offline(dt)

	if is_active:
		_tick_active_grenades(dt)
		if not ai_kernel_driven:
			_tick_ally_callouts(dt)
	_tick_1p_mechanical_animations(dt)
	_tick_visual_tracers_and_blasts(dt)
	_tick_flag_raise_animation(dt)
	_update_objective_and_prompt()
	_update_acoustic_environment_and_exposure(dt)

	# 4. Stream tick + 3D listener + indoor_factor + mission telemetry + audio events to C++20 Daemon
	var muzzle_pos := muzzle_socket.global_position
	var muzzle_dir := -muzzle_socket.global_basis.z.normalized()
	if ipc_connected:
		var ec := _count_enemies()
		var cfg: Dictionary = WORLD_CATALOG.get(active_world_key, WORLD_CATALOG["hill_a1_bunker"])
		var events_batch: Array[Dictionary] = queued_audio_events.duplicate()
		queued_audio_events.clear()
		_send_ipc_json({
			"cmd": "tick",
			"dt": dt,
			"input": {
				"look_delta_yaw_deg": look_yaw_deg,
				"look_delta_pitch_deg": look_pitch_deg,
				"move_forward": move_fwd,
				"move_right": move_right,
				"lean_target": lean_target,
				"stance": stance,
				"fire_pressed": 1 if (is_active and fire_edge_queued) else 0,
				"fire_held": 1 if (is_active and fire_held) else 0,
				"ads_held": 1 if (is_active and ads_held) else 0,
				"reload_held": 1 if (is_active and reload_held) else 0,
				"sprint_held": 1 if (is_active and sprint_held) else 0,
				"bandage_held": 1 if (is_active and bandage_held) else 0,
				"grenade_pressed": 1 if (is_active and grenade_edge_queued) else 0,
				"grenade_held": 1 if (is_active and Input.is_action_pressed("throw_grenade")) else 0,
				"hold_breath": 1 if (is_active and sprint_held and ads_held) else 0,
				"is_indoor": 1 if current_indoor_flag else 0,
				"wall_dist_cm": wall_dist_cm,
				"camera_stability": float(comfort["camera_stability"]),
			},
			"player_pos": _vec3_arr(player_rig.global_position),
			"player_vel": _vec3_arr(player_rig.velocity),
			"muzzle_pos": _vec3_arr(muzzle_pos),
			"muzzle_dir": _vec3_arr(muzzle_dir),
			"listener": _get_listener_pose(),
			"indoor_factor": snappedf(indoor_factor, 0.005),
			"gpu_metrics": _collect_vulkan_metrics(),
			"mission": {
				"world_key": active_world_key,
				"theater": String(cfg["theater_id"]),
				"act": int(cfg["act"]),
				"mission_state": mission_state,
				"objective_text": objective_text,
				"obj_dist": snappedf(obj_dist, 0.1),
				"interact_prompt": interact_prompt,
				"enemies_remaining": int(ec["alive"]),
				"enemies_total": int(ec["total"]),
				"kills": kills,
				"shots_fired": shots_fired,
				"shots_hit": shots_hit,
				"elapsed": int(mission_elapsed),
				"active_weapon_id": active_weapon_id,
				"zero_hud_clean": zero_hud_clean,
				"speaker": active_speaker,
				"callout": active_callout_text,
				"callout_en": active_callout_en,
				"callout_pos": active_callout_pos,
				"grenade_danger": grenade_danger,
				"grenade_dist": snappedf(grenade_danger_dist, 0.1),
				"damage_flash": snappedf(damage_flash, 0.01),
				"hit_marker": false,
				"hit_lethal": false,
				"hit_headshot": false,
				"victory_title": victory_title,
				"victory_summary": victory_summary,
				"is_indoor": current_indoor_flag,
				"stance": stance,
				"grenades_left": grenades_left,
				"ev100": snappedf(current_ev100_est, 0.1),
				"rain": float(comfort["rain_intensity"]),
				"comfort": comfort.duplicate(),
			},
			"audio_events": events_batch,
		})
	else:
		player_yaw_rad -= deg_to_rad(look_yaw_deg)
		player_pitch_rad = clampf(player_pitch_rad + deg_to_rad(look_pitch_deg), -1.18, 1.18)

	fire_edge_queued = false
	grenade_edge_queued = false
	interact_edge_queued = false
	tnt_edge_queued = false

	# 5. Apply C++20 Free-Aim torso overflow, True-FP IK harness, ShapeCast3D Lean Sweep, Spring Recoil & Pullback
	_apply_movement_and_bodycam_kinematics(dt, move_fwd, move_right, sprint_held, wall_dist_cm)
	_decay_transient_fx(dt)
	_sync_optics_shader_uniforms()


func _measure_wall_obstruction_cm() -> float:
	var pullback_cm := 65.0
	if weapon_specs.has(active_weapon_id):
		pullback_cm = float(weapon_specs[active_weapon_id].get("ObstructionPullbackCm", 65.0))
	var sweep_len_m := clampf(pullback_cm * 0.01, 0.35, 0.85)

	# V3 Upgrade: Sphere ShapeCast3D prevents muzzle/barrel clipping against doorways & sandbags!
	if wall_obstruction_cast != null and is_instance_valid(wall_obstruction_cast):
		var cam_fwd_local := harness_pivot.global_basis.inverse() * (-bodycam_camera.global_basis.z.normalized())
		wall_obstruction_cast.target_position = cam_fwd_local * sweep_len_m
		wall_obstruction_cast.force_shapecast_update()
		if wall_obstruction_cast.is_colliding():
			var frac := wall_obstruction_cast.get_closest_collision_safe_fraction()
			return maxf(0.0, frac * sweep_len_m * 100.0)
		return -1.0

	var origin := harness_pivot.global_position
	var fwd := -bodycam_camera.global_basis.z.normalized()
	var query := PhysicsRayQueryParameters3D.create(origin, origin + fwd * sweep_len_m)
	query.exclude = [player_rig.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return -1.0
	return origin.distance_to(hit["position"]) * 100.0


func _clamp_lean_offset_with_sweep(desired_lat_m: float) -> float:
	if absf(desired_lat_m) < 0.005 or lean_sweep_cast == null or not is_instance_valid(lean_sweep_cast):
		return desired_lat_m
	# Sweep sphere (r=0.18m) laterally in HarnessPivot local space so BodycamCamera NEVER clips walls on Q/E lean!
	lean_sweep_cast.target_position = Vector3(desired_lat_m, 0.0, 0.0)
	lean_sweep_cast.force_shapecast_update()
	if lean_sweep_cast.is_colliding():
		var safe_frac := clampf(lean_sweep_cast.get_closest_collision_safe_fraction() - 0.05, 0.0, 1.0)
		return desired_lat_m * safe_frac
	return desired_lat_m


func _apply_movement_and_bodycam_kinematics(dt: float, move_fwd: float, move_right: float, sprint_held: bool, wall_dist_cm: float) -> void:
	if last_sim_state.has("torso_turn_yaw_deg"):
		player_yaw_rad -= deg_to_rad(float(last_sim_state["torso_turn_yaw_deg"]))
	if last_sim_state.has("torso_turn_pitch_deg"):
		player_pitch_rad = clampf(player_pitch_rad + deg_to_rad(float(last_sim_state["torso_turn_pitch_deg"])), -1.18, 1.18)

	var prev_pos := player_rig.global_position
	var speed_m_s := 1.35 if stance == 2 else (2.45 if stance == 1 else (4.9 if sprint_held else 3.4))
	var yaw_basis := Basis(Vector3.UP, player_yaw_rad)
	var move_vec := (yaw_basis * Vector3(move_right, 0.0, -move_fwd))
	if move_vec.length() > 1.0:
		move_vec = move_vec.normalized()
	player_rig.velocity.x = move_vec.x * speed_m_s
	player_rig.velocity.z = move_vec.z * speed_m_s
	if not player_rig.is_on_floor():
		player_rig.velocity.y -= GRAVITY_M_S2 * dt
	else:
		player_rig.velocity.y = 0.0
	player_rig.move_and_slide()

	# Stride-driven 3D player footsteps (with surface material detection!)
	if mission_state == "active":
		var moved_h := Vector2(player_rig.global_position.x - prev_pos.x, player_rig.global_position.z - prev_pos.z).length()
		if moved_h > 0.001:
			player_stride_accum_m += moved_h
			var stride_len := 1.15 if stance == 2 else (1.28 if stance == 1 else (2.05 if sprint_held else 1.55))
			if player_stride_accum_m >= stride_len:
				player_stride_accum_m = 0.0
				var surf := _sample_floor_surface_tag(player_rig.global_position)
				_push_audio_event({
					"type": "footstep",
					"surface": surf,
					"is_enemy": false,
					"pos": _vec3_arr(player_rig.global_position),
					"occ": 0.0,
					"indoor_factor": snappedf(indoor_factor, 0.02),
				})

	var sprint_ratio := clampf(Vector2(player_rig.velocity.x, player_rig.velocity.z).length() / 4.9, 0.0, 1.0)
	comfort["sprint_velocity"] = sprint_ratio if sprint_held else sprint_ratio * 0.25

	var cfg_stand_h := float(WORLD_CATALOG.get(active_world_key, {}).get("harness_height_m", HARNESS_STAND_HEIGHT_M))
	var default_h := cfg_stand_h if stance == 0 else (1.05 if stance == 1 else 0.36)
	var harness_h_m := float(last_sim_state.get("harness_height_cm", default_h * 100.0)) * 0.01
	var landing_dip_m := float(last_sim_state.get("landing_dip_cm", 0.0)) * 0.01
	var raw_lean_lat_m := float(last_sim_state.get("lean_lateral_cm", 0.0)) * 0.01

	var cam_bob := Vector3(
		float(last_sim_state.get("cam_bob_y_cm", 0.0)) * 0.01,
		float(last_sim_state.get("cam_bob_z_cm", 0.0)) * 0.01,
		-float(last_sim_state.get("cam_bob_x_cm", 0.0)) * 0.01
	)
	var ads_alpha := clampf(float(last_sim_state.get("ads_alpha", 0.0)), 0.0, 1.0)

	var target_h := lerpf(harness_h_m, ADS_EYE_HEIGHT_M if stance == 0 else harness_h_m + 0.10, ads_alpha)
	var stand_right_m := 0.0 if active_world_key == "hill_a1_bunker" else HARNESS_STAND_RIGHT_M
	var target_right := lerpf(stand_right_m, 0.0, ads_alpha)
	# Anchor HarnessPivot at chest center BEFORE LeanSweepCast so sweep starts strictly from torso center!
	harness_pivot.rotation = Vector3(0.0, player_yaw_rad, 0.0)
	harness_pivot.position = Vector3(target_right, target_h + landing_dip_m, 0.0)
	var safe_lean_lat_m := _clamp_lean_offset_with_sweep(raw_lean_lat_m)
	var lean_scale := (safe_lean_lat_m / raw_lean_lat_m) if absf(raw_lean_lat_m) > 0.01 else 1.0
	var lean_roll_deg := float(last_sim_state.get("lean_roll_deg", 0.0)) * clampf(lean_scale, 0.0, 1.0)
	harness_pivot.position = Vector3(target_right + safe_lean_lat_m, target_h + landing_dip_m, 0.0) + cam_bob

	var cam_punch_pitch := deg_to_rad(float(last_sim_state.get("cam_rot_pitch_deg", 0.0)) * 0.45)
	var cam_punch_yaw := deg_to_rad(float(last_sim_state.get("cam_rot_yaw_deg", 0.0)) * 0.45)
	var cam_punch_roll := deg_to_rad(float(last_sim_state.get("cam_rot_roll_deg", 0.0)) * 0.65 - lean_roll_deg)
	bodycam_camera.rotation = Vector3(player_pitch_rad + cam_punch_pitch, -cam_punch_yaw, cam_punch_roll)

	# Smooth Wall-Obstruction Pullback (High-Ready / Low-Ready Compression)
	var pullback_cm := 65.0
	if weapon_specs.has(active_weapon_id):
		pullback_cm = float(weapon_specs[active_weapon_id].get("ObstructionPullbackCm", 65.0))
	var target_obs := 0.0
	if wall_dist_cm >= 0.0 and wall_dist_cm < pullback_cm:
		target_obs = clampf(1.0 - (wall_dist_cm / maxf(pullback_cm, 1.0)), 0.0, 1.0)
	obstruction_alpha = lerpf(obstruction_alpha, target_obs, clampf(dt * 14.0, 0.0, 1.0))

	# 6-DOF Weapon Pose: Free-Aim + 2nd-Order Spring Recoil + 1:1 ADS Iron-Sights + 1P Actions + Pullback
	var recoil_pos := Vector3(
		float(last_sim_state.get("weapon_loc_y_cm", 0.0)) * 0.01,
		float(last_sim_state.get("weapon_loc_z_cm", 0.0)) * 0.01,
		-float(last_sim_state.get("weapon_loc_x_cm", 0.0)) * 0.01
	)
	var action_off := _compute_1p_action_pose_offsets()
	var base_wpn_pos := WEAPON_HIP_POS.lerp(wpn_ads_aligned_pos, ads_alpha)
	weapon_mount.position = base_wpn_pos.lerp(WEAPON_PULLBACK_POS, obstruction_alpha) + recoil_pos + (action_off["pos"] as Vector3)

	var free_yaw := deg_to_rad(float(last_sim_state.get("free_aim_yaw_deg", 0.0)))
	var free_pitch := deg_to_rad(float(last_sim_state.get("free_aim_pitch_deg", 0.0)))
	var hip_rot := Vector3(
		deg_to_rad(WEAPON_HIP_ROT_DEG.x),
		deg_to_rad(WEAPON_HIP_ROT_DEG.y),
		deg_to_rad(WEAPON_HIP_ROT_DEG.z)
	) * (1.0 - ads_alpha)
	var wpn_rot := Vector3(
		free_pitch + deg_to_rad(float(last_sim_state.get("weapon_rot_pitch_deg", 0.0))),
		-free_yaw - deg_to_rad(float(last_sim_state.get("weapon_rot_yaw_deg", 0.0))),
		deg_to_rad(float(last_sim_state.get("weapon_rot_roll_deg", 0.0)))
	) + hip_rot + wpn_ads_aligned_rot * ads_alpha + (action_off["rot"] as Vector3)
	var pullback_rot := Vector3(
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.x),
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.y),
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.z)
	)
	weapon_mount.rotation = wpn_rot.lerp(pullback_rot, obstruction_alpha)


func _apply_cpp_sim_events(st: Dictionary) -> void:
	player_hp = float(st.get("health", player_hp))
	player_is_bleeding = int(st.get("is_bleeding", 0)) != 0
	player_bandages = int(st.get("bandage_count", player_bandages))
	player_stamina = float(st.get("stamina", player_stamina))
	player_bpm = float(st.get("heart_rate_bpm", player_bpm))
	comfort["wound_desat"] = clampf(float(st.get("wound_desat", 0.0)), 0.0, 0.35)
	var sup := float(st.get("suppression", 0.0)) * 0.01
	comfort["heartbeat_pulse"] = clampf(sup, 0.0, 1.0)

	if mission_state == "active":
		if player_hp <= 0.0 or int(st.get("is_alive", 1)) == 0:
			_trigger_defeat()
			return
		# Consume ALL C++20 WeaponStateMachine events for rigged 1P animation & 3D audio!
		if int(st.get("fired_shot", 0)) != 0 and obstruction_alpha < 0.72:
			_play_1p_anim(["Fire_Recoil", "Fire", "Shoot"])
			if active_weapon_id == "WPN_BomBaCang":
				_try_hanoi_bom_ba_cang_assault()
			else:
				_execute_muzzle_ballistic_shot()
		if int(st.get("bolt_cycle_started", 0)) != 0:
			bolt_cycle_anim_t = bolt_cycle_dur
			bolt_brass_ejected = false
			_play_1p_anim(["Bolt_Cycle_4Phase", "Bolt_Cycle", "Bolt"])
		if int(st.get("reload_started", 0)) != 0:
			reload_anim_t = reload_anim_dur
			_play_1p_anim(["Reload_StripperClip", "Reload_Mag", "Reload"])
		if int(st.get("reload_completed", 0)) != 0:
			reload_anim_t = 0.0
		if int(st.get("mag_check_started", 0)) != 0:
			mag_check_anim_t = mag_check_dur
			_play_1p_anim(["Mag_Check_HoldR", "Mag_Check", "Inspect"])
		if int(st.get("dry_fired", 0)) != 0:
			dry_fire_anim_t = 0.14
			_play_1p_anim(["Dry_Fire", "DryFire"])
		if int(st.get("bandage_completed", 0)) != 0:
			bandage_anim_t = 0.45
			_push_audio_event({
				"type": "gear_rustle",
				"pos": _vec3_arr(harness_pivot.global_position),
				"occ": 0.0,
				"indoor_factor": snappedf(indoor_factor, 0.02),
			})
		if int(st.get("grenade_released", 0)) != 0:
			_throw_player_grenade()


func _tick_offline_vitals(dt: float, bandage_held: bool) -> void:
	if player_is_bleeding:
		if bandage_held and player_bandages > 0:
			local_bandage_progress += dt
			if local_bandage_progress >= 2.2:
				local_bandage_progress = 0.0
				player_is_bleeding = false
				player_bandages -= 1
				player_hp = minf(100.0, player_hp + 18.0)
				bandage_anim_t = 0.45
				_push_audio_event({"type": "gear_rustle", "pos": _vec3_arr(harness_pivot.global_position), "occ": 0.0, "indoor_factor": snappedf(indoor_factor, 0.02)})
		else:
			local_bandage_progress = 0.0
			player_hp = maxf(0.0, player_hp - dt * 2.4)
			comfort["wound_desat"] = clampf((100.0 - player_hp) * 0.0035, 0.0, 0.35)
			if player_hp <= 0.0:
				_trigger_defeat()
	else:
		local_bandage_progress = 0.0


func _apply_player_damage(dmg: float, source_tag: String) -> void:
	if mission_state != "active" or spawn_grace_timer > 0.0:
		return
	damage_flash = 0.88
	comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), 0.55)
	_push_audio_event({"type": "player_hit", "damage": snappedf(dmg, 0.1), "source": source_tag})
	if ipc_connected:
		_send_ipc_json({"cmd": "apply_damage", "damage": dmg, "source": source_tag})
	else:
		player_hp = maxf(0.0, player_hp - dmg)
		if dmg >= 15.0:
			player_is_bleeding = true
		comfort["wound_desat"] = clampf((100.0 - player_hp) * 0.0035, 0.0, 0.35)
		if player_hp <= 0.0:
			_trigger_defeat()


func _trigger_defeat() -> void:
	if mission_state == "defeat":
		return
	mission_state = "defeat"
	active_speaker = "BÁO CÁO CHIẾN TRƯỜNG"
	active_callout_text = "Bạn đã hy sinh! Nhấn [Enter] để tái triển khai ngay lập tức."
	_push_audio_event({"type": "defeat"})
	_update_objective_and_prompt()
	mission_state_changed.emit(mission_state, active_world_key)


func _trigger_victory() -> void:
	if mission_state == "victory":
		return
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	mission_state = "victory"
	victory_title = String(meta["victory_title"])
	victory_summary = String(meta["victory_summary"])
	active_speaker = "CHIẾN THẮNG LỊCH SỬ"
	active_callout_text = victory_title + " — Nhấn [Enter] để chơi lại."
	_push_audio_event({"type": "victory", "world_key": active_world_key})
	_update_objective_and_prompt()
	mission_state_changed.emit(mission_state, active_world_key)


# ============================================================================
# True Muzzle Ballistics, Decal + Spall Impacts, Wall-Bangs & TacticalAI Stimuli
# ============================================================================
func _point_to_segment_dist(pt: Vector3, seg_a: Vector3, seg_b: Vector3) -> float:
	var ab := seg_b - seg_a
	var len_sq := ab.length_squared()
	if len_sq < 1e-6:
		return pt.distance_to(seg_a)
	var t := clampf((pt - seg_a).dot(ab) / len_sq, 0.0, 1.0)
	return pt.distance_to(seg_a + ab * t)


func _execute_muzzle_ballistic_shot() -> void:
	var muzzle_pos := muzzle_socket.global_position
	var muzzle_dir := -muzzle_socket.global_basis.z.normalized()
	muzzle_flash_timer = 0.045
	muzzle_flash_light.visible = true
	if muzzle_cordite_smoke != null:
		muzzle_cordite_smoke.restart()
		muzzle_cordite_smoke.emitting = true
	# Automatic SMGs eject brass immediately on shot; bolt-actions eject during Bolt_Cycle_4Phase!
	if active_weapon_id in ["WPN_PPSh41", "WPN_MAT49", "WPN_StenMkII"]:
		_emit_brass_casing_eject()

	comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), 0.28)
	shots_fired += 1

	var loudness_db := 160.0
	if weapon_specs.has(active_weapon_id):
		var ac: Dictionary = weapon_specs[active_weapon_id].get("Acoustics", {})
		loudness_db = float(ac.get("LoudnessDb", 160.0))

	weapon_fired.emit(active_weapon_id, muzzle_pos, muzzle_dir, loudness_db, current_indoor_flag)
	_push_audio_event({
		"type": "gunshot",
		"weapon_id": active_weapon_id,
		"weapon": active_weapon_id.to_lower(),
		"is_player": true,
		"indoor": current_indoor_flag,
		"indoor_factor": snappedf(indoor_factor, 0.02),
		"pos": _vec3_arr(muzzle_pos),
		"occ": 0.0,
		"loudness_db": loudness_db,
	})

	# Physical forward ray + backward exit-trace thickness measurement for C++20 BallisticsSolver
	var max_range_m := 180.0
	var ray_end := muzzle_pos + muzzle_dir * max_range_m
	var space := get_world_3d().direct_space_state
	var fwd_query := PhysicsRayQueryParameters3D.create(muzzle_pos, ray_end)
	fwd_query.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(fwd_query)

	var tracer_end := ray_end
	if not hit.is_empty():
		var hit_pos: Vector3 = hit["position"]
		var hit_normal: Vector3 = hit.get("normal", -muzzle_dir)
		tracer_end = hit_pos
		var dist_m := muzzle_pos.distance_to(hit_pos)
		var back_start := hit_pos + muzzle_dir * 0.30
		var back_query := PhysicsRayQueryParameters3D.create(back_start, hit_pos + muzzle_dir * 0.01)
		back_query.exclude = [player_rig.get_rid()]
		var exit_hit := space.intersect_ray(back_query)
		var thickness_cm := 30.0
		if not exit_hit.is_empty():
			thickness_cm = hit_pos.distance_to(exit_hit["position"]) * 100.0
		var collider_obj: Object = hit.get("collider", null)
		var cname := (collider_obj.name.to_lower() if collider_obj is Node else "")
		var target_enemy_id := ""
		var target_agent_id := 0
		var hit_soldier_height := 1.68
		if collider_obj is Node and (collider_obj as Node).has_meta("combatant_id"):
			if bool((collider_obj as Node).get_meta("is_enemy", false)):
				target_enemy_id = String((collider_obj as Node).get_meta("combatant_id", ""))
				target_agent_id = int((collider_obj as Node).get_meta("agent_id", 0))
			hit_soldier_height = float((collider_obj as Node).get_meta("soldier_height", 1.68))

		var surface_type := 1
		if target_enemy_id != "" or cname.contains("soldier") or cname.contains("enemy") or cname.contains("french") or cname.contains("body"):
			surface_type = 6
		elif cname.contains("wood") or cname.contains("plank") or cname.contains("crate") or cname.contains("door") or cname.contains("shutter") or cname.contains("duckboard"):
			surface_type = 0
		elif cname.contains("sandbag") or cname.contains("bag"):
			surface_type = 2
		elif cname.contains("mud") or cname.contains("clay") or cname.contains("trench") or cname.contains("terrain"):
			surface_type = 3
		elif cname.contains("concrete") or cname.contains("bunker") or cname.contains("stone"):
			surface_type = 4
		elif cname.contains("m8") or cname.contains("barrel") or cname.contains("metal") or cname.contains("iron"):
			surface_type = 5

		var hit_zone := 1
		if surface_type == 6 and collider_obj is Node3D:
			var rel_y := hit_pos.y - (collider_obj as Node3D).global_position.y
			var head_threshold := 1.38 if hit_soldier_height >= 1.65 else hit_soldier_height * 0.76
			var limb_threshold := 0.72 if hit_soldier_height >= 1.65 else hit_soldier_height * 0.38
			if rel_y >= head_threshold:
				hit_zone = 2
			elif rel_y < limb_threshold:
				hit_zone = 0

		var surf_tag := String(SURFACE_TAG_NAMES.get(surface_type, "brick"))
		# Real physical Decal bullet hole + Material-specific GPUParticles3D spall (or blood mist on flesh!)
		_spawn_impact_decal(hit_pos, hit_normal, surf_tag, 0.14)
		_spawn_impact_spall(hit_pos, hit_normal, surf_tag, 1.0)
		_push_audio_event({
			"type": "impact_surface",
			"surface_type": surface_type,
			"surface": surf_tag,
			"pos": _vec3_arr(hit_pos),
			"occ": snappedf(_compute_audio_occlusion(hit_pos), 0.02),
			"indoor_factor": snappedf(indoor_factor, 0.02),
			"dist": snappedf(dist_m, 0.1),
		})

		if ipc_connected:
			_send_ipc_json({
				"cmd": "eval_ballistic_hit",
				"surface_type": surface_type,
				"wall_thickness_cm": thickness_cm,
				"distance_m": dist_m,
				"hit_zone": hit_zone,
				"hit_pos": _vec3_arr(hit_pos),
				"muzzle_dir": _vec3_arr(muzzle_dir),
				"target_enemy_id": target_enemy_id,
				"target_agent_id": target_agent_id,
			})
		elif target_enemy_id != "":
			var dmg := _compute_fallback_weapon_damage(hit_zone, dist_m)
			_apply_enemy_damage(target_enemy_id, target_agent_id, dmg, hit_zone, muzzle_dir * 4.5, hit_pos)

	_spawn_tracer_streak(muzzle_pos + muzzle_dir * 0.25, tracer_end, false)

	# Forward near-miss bullet whiz suppression into C++20 TacticalAIKernel!
	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			var pivot := c["pivot"] as Node3D
			var chest_pos := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.60, 0.0)
			var miss_m := _point_to_segment_dist(chest_pos, muzzle_pos, tracer_end)
			if miss_m <= ENEMY_SUPPRESS_RADIUS_M:
				c["suppressed_timer"] = ENEMY_SUPPRESS_DURATION_S
				var aid := int(c.get("agent_id", 0))
				if ipc_connected and aid > 0:
					_send_ipc_json({
						"cmd": "ai_notify_bullet_whiz",
						"agent_id": aid,
						"closest_dist_cm": miss_m * 100.0,
					})


func _compute_fallback_weapon_damage(hit_zone: int, dist_m: float) -> float:
	if not weapon_specs.has(active_weapon_id):
		return 250.0 if hit_zone == 2 else (60.0 if hit_zone == 1 else 30.0)
	var spec: Dictionary = weapon_specs[active_weapon_id]
	var dz: Dictionary = spec.get("DamageZones", {})
	var base := float(dz.get("Torso", 55.0))
	if hit_zone == 2:
		base = float(dz.get("Head", 200.0))
	elif hit_zone == 0:
		base = float(dz.get("Limb", 28.0))
	var falloff_mult := 1.0
	var falloffs: Array = spec.get("DamageFalloff", [])
	for pt in falloffs:
		if pt is Dictionary and dist_m >= float(pt.get("DistanceM", 0.0)):
			falloff_mult = float(pt.get("Multiplier", 1.0))
	return base * falloff_mult


func _apply_cpp_ballistic_result(res: Dictionary) -> void:
	var target_enemy_id := String(res.get("target_enemy_id", ""))
	var target_agent_id := int(res.get("target_agent_id", 0))
	var surface_type := int(res.get("surface_type", 1))
	var hit_zone := int(res.get("hit_zone", 1))
	var outcome := int(res.get("outcome", 0))
	var retained_energy := float(res.get("retained_energy", 0.0))
	var dmg := float(res.get("damage_at_range", 0.0))
	var md_arr: Variant = res.get("muzzle_dir", [0.0, 0.0, -1.0])
	var hp_arr: Variant = res.get("hit_pos", [0.0, 1.0, 0.0])
	var dir := Vector3(float(md_arr[0]), float(md_arr[1]), float(md_arr[2])).normalized() if (md_arr is Array and (md_arr as Array).size() >= 3) else Vector3.FORWARD
	var hpos := Vector3(float(hp_arr[0]), float(hp_arr[1]), float(hp_arr[2])) if (hp_arr is Array and (hp_arr as Array).size() >= 3) else Vector3.ZERO

	if target_enemy_id != "" or target_agent_id > 0:
		if hit_zone == 2:
			dmg = maxf(dmg, enemy_base_max_hp * 1.5)
		elif hit_zone == 1 and dmg > 0.0 and dmg < 52.0:
			dmg = maxf(dmg * 1.38, 52.0)
		_apply_enemy_damage(target_enemy_id, target_agent_id, dmg, hit_zone, dir * 5.2, hpos)
		return

	# Wall-Bang Penetration through thin cover (Wood/14cm Brick)
	if surface_type != 6 and outcome == 1 and retained_energy >= 0.15:
		var thick_cm := float(res.get("wall_thickness_cm", 14.0))
		var exit_start := hpos + dir * (thick_cm * 0.01 + 0.04)
		_spawn_impact_spall(exit_start, dir, String(SURFACE_TAG_NAMES.get(surface_type, "brick")), 0.85)
		var space := get_world_3d().direct_space_state
		var q2 := PhysicsRayQueryParameters3D.create(exit_start, exit_start + dir * 45.0)
		q2.exclude = [player_rig.get_rid()]
		var h2 := space.intersect_ray(q2)
		if not h2.is_empty():
			var c2: Object = h2.get("collider", null)
			if c2 is Node and (c2 as Node).has_meta("combatant_id") and bool((c2 as Node).get_meta("is_enemy", false)):
				var eid2 := String((c2 as Node).get_meta("combatant_id", ""))
				var aid2 := int((c2 as Node).get_meta("agent_id", 0))
				var wallbang_dmg := maxf(dmg, _compute_fallback_weapon_damage(1, 15.0) * retained_energy)
				_apply_enemy_damage(eid2, aid2, wallbang_dmg, 1, dir * 3.8, h2["position"])


func _apply_enemy_damage(enemy_id: String, agent_id: int, dmg: float, hit_zone: int, impulse_m_s: Vector3, hit_pos: Vector3) -> void:
	# V3 ZERO-ARCADE POLICY: No hitmarker flash or hit_confirm beep!
	# Pure diegetic feedback: blood-mist spall + C++20 TacticalAIKernel hit-stagger or ragdoll!
	shots_hit += 1
	if hit_pos.length_squared() > 0.001:
		_spawn_impact_spall(hit_pos, -impulse_m_s.normalized(), "flesh", 0.9)

	if ipc_connected and agent_id > 0:
		_send_ipc_json({
			"cmd": "ai_apply_damage",
			"agent_id": agent_id,
			"damage": dmg,
			"hit_zone": hit_zone,
			"impulse_m_s": _vec3_arr(impulse_m_s),
		})
		return

	for c in combatants:
		if (String(c["id"]) != enemy_id and int(c.get("agent_id", -1)) != agent_id) or not bool(c["alive"]):
			continue
		var final_dmg := maxf(dmg, float(c["max_hp"]) * 1.5) if hit_zone == 2 else dmg
		c["hp"] = maxf(0.0, float(c["hp"]) - final_dmg)
		c["suppressed_timer"] = ENEMY_SUPPRESS_DURATION_S
		c["stagger_sec"] = 0.45
		if float(c["hp"]) <= 0.0:
			c["alive"] = false
			kills += 1
			_activate_soldier_ragdoll(c, impulse_m_s)
			_check_all_enemies_cleared_callout()
		return


func _check_all_enemies_cleared_callout() -> void:
	var ec := _count_enemies()
	if int(ec["alive"]) == 0:
		var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
		active_speaker = String(meta.get("ally_speaker", "ĐỒNG ĐỘI"))
		if active_world_key == "hanoi_1946":
			active_callout_text = "Hạ sạch bộ binh Pháp rồi! Đổi [4] Bom Ba Càng áp sát xe thiết giáp M8!"
		elif active_world_key == "hill_a1_trench":
			active_callout_text = "Tiền tiêu địch đã sạch! Tiến tới hố trú ẩn, bò sát đất [Z] rồi bấm [B] kích nổ 960kg TNT!"
		else:
			active_callout_text = "Đỉnh Đồi A1 đã sạch bóng địch! Tiến lên đỉnh dốc nhấn [F] cắm cờ đỏ sao vàng!"
		_push_audio_event({
			"type": "callout_vi",
			"speaker": active_speaker,
			"vi": active_callout_text,
			"text": active_callout_text,
			"pos": _vec3_arr(player_rig.global_position + Vector3(-1.5, 1.5, -2.0)),
			"occ": 0.0,
			"indoor_factor": snappedf(indoor_factor, 0.02),
		})


# ============================================================================
# Offline Tactical Fallback (when combat_daemon IPC is not connected) & Firing
# ============================================================================
func _tick_combatants_ai_offline(dt: float) -> void:
	var player_eye := harness_pivot.global_position
	var space := get_world_3d().direct_space_state

	for c in combatants:
		var pivot := c["pivot"] as Node3D
		if pivot == null or not is_instance_valid(pivot):
			continue
		if not bool(c["alive"]):
			_tick_ragdoll_auto_freeze(c, dt)
			continue

		var mft := float(c["muzzle_flash_timer"])
		if mft > 0.0:
			mft -= dt
			c["muzzle_flash_timer"] = mft
			if mft <= 0.0:
				var ml := c["muzzle_light"] as OmniLight3D
				if ml != null and is_instance_valid(ml):
					ml.visible = false

		if not bool(c["is_enemy"]):
			var fc_ally := float(c["fire_cooldown"]) - dt
			c["fire_cooldown"] = fc_ally
			if fc_ally <= 0.0:
				c["fire_cooldown"] = rng.randf_range(3.2, 5.4)
				var live_enemy := _find_nearest_live_enemy(pivot.global_position)
				if not live_enemy.is_empty():
					var epiv := live_enemy["pivot"] as Node3D
					var muzzle_a := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.68, 0.0)
					_fire_ally_round(c, muzzle_a, epiv.global_position + Vector3(0.0, 1.1, 0.0), 3.0)
			continue

		var sup_t := maxf(0.0, float(c["suppressed_timer"]) - dt)
		c["suppressed_timer"] = sup_t
		var is_suppressed := sup_t > 0.0
		c["crouch_alpha"] = lerpf(float(c["crouch_alpha"]), 1.0 if is_suppressed else 0.0, clampf(dt * 8.0, 0.0, 1.0))

		var to_player := player_eye - pivot.global_position
		var horiz := Vector3(to_player.x, 0.0, to_player.z)
		var dist_m := to_player.length()
		if horiz.length() > 0.2:
			pivot.rotation.y = lerp_angle(pivot.rotation.y, atan2(-horiz.x, -horiz.z), clampf(dt * 4.5, 0.0, 1.0))

		var enemy_eye := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.78, 0.0)
		var has_los := false
		if dist_m <= 42.0 and space != null:
			var los_q := PhysicsRayQueryParameters3D.create(enemy_eye, player_eye)
			var hitbox_node := c["hitbox"] as StaticBody3D
			var excludes: Array[RID] = [player_rig.get_rid()]
			if hitbox_node != null:
				excludes.append(hitbox_node.get_rid())
			los_q.exclude = excludes
			has_los = space.intersect_ray(los_q).is_empty()

		if has_los and not is_suppressed:
			c["los_detect_timer"] = minf(2.0, float(c["los_detect_timer"]) + dt)
		else:
			c["los_detect_timer"] = maxf(0.0, float(c["los_detect_timer"]) - dt * 0.8)

		if is_suppressed or spawn_grace_timer > 0.0:
			c["burst_remaining"] = 0
			continue

		var f_cd := float(c["fire_cooldown"]) - dt
		c["fire_cooldown"] = f_cd
		if f_cd <= 0.0 and has_los and float(c["los_detect_timer"]) >= 0.55:
			var spread := 3.8 if not bool(c["first_shot_taken"]) else 2.2
			c["first_shot_taken"] = true
			_fire_enemy_round(c, enemy_eye, player_eye, dist_m, spread)
			c["fire_cooldown"] = rng.randf_range(1.6, 3.0)


func _find_nearest_live_enemy(from_pos: Vector3) -> Dictionary:
	var best: Dictionary = {}
	var best_d := 1e9
	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			var p := (c["pivot"] as Node3D).global_position
			var d := from_pos.distance_to(p)
			if d < best_d:
				best_d = d
				best = c
	return best


func _fire_ally_round(c: Dictionary, origin: Vector3, target_pt: Vector3, spread_deg: float) -> void:
	c["muzzle_flash_timer"] = 0.05
	var ml := c["muzzle_light"] as OmniLight3D
	if ml != null and is_instance_valid(ml):
		ml.visible = true
	var dir := (target_pt - origin).normalized()
	var yaw_j := deg_to_rad(rng.randf_range(-spread_deg, spread_deg))
	var pitch_j := deg_to_rad(rng.randf_range(-spread_deg, spread_deg))
	var shot_dir := (Basis(Vector3.UP, yaw_j) * Basis(Vector3.RIGHT, pitch_j) * dir).normalized()
	_spawn_tracer_streak(origin, origin + shot_dir * 26.0, false)
	_push_audio_event({
		"type": "enemy_shot",
		"weapon_id": "WPN_PPSh41",
		"pos": _vec3_arr(origin),
		"occ": snappedf(_compute_audio_occlusion(origin), 0.02),
		"indoor_factor": snappedf(indoor_factor, 0.02),
		"dist": snappedf(origin.distance_to(harness_pivot.global_position), 0.1),
	})


func _fire_enemy_round(c: Dictionary, origin: Vector3, aim_target: Vector3, dist_m: float, spread_deg: float) -> void:
	c["muzzle_flash_timer"] = 0.06
	var ml := c["muzzle_light"] as OmniLight3D
	if ml != null and is_instance_valid(ml):
		ml.visible = true

	var player_eye := harness_pivot.global_position
	var base_dir := (aim_target - origin).normalized()
	var eff_spread := spread_deg + (0.9 if stance == 1 else (1.9 if stance == 2 else 0.0))
	var yaw_j := deg_to_rad(rng.randf_range(-eff_spread, eff_spread))
	var pitch_j := deg_to_rad(rng.randf_range(-eff_spread, eff_spread))
	var shot_dir := (Basis(Vector3.UP, yaw_j) * Basis(Vector3.RIGHT, pitch_j) * base_dir).normalized()
	var end_pt := origin + shot_dir * (dist_m + 8.0)

	# Physical wall check so enemy bullets spall against cover instead of passing through concrete!
	var space := get_world_3d().direct_space_state
	if space != null:
		var bq := PhysicsRayQueryParameters3D.create(origin, end_pt)
		var hitbox_node := c["hitbox"] as StaticBody3D
		var excl: Array[RID] = [player_rig.get_rid()]
		if hitbox_node != null:
			excl.append(hitbox_node.get_rid())
		bq.exclude = excl
		var bhit := space.intersect_ray(bq)
		if not bhit.is_empty():
			end_pt = bhit["position"]
			_spawn_impact_decal(end_pt, bhit.get("normal", -shot_dir), "concrete", 0.12)
			_spawn_impact_spall(end_pt, bhit.get("normal", -shot_dir), "concrete", 0.8)

	_spawn_tracer_streak(origin, end_pt, true)
	_push_audio_event({
		"type": "enemy_shot",
		"weapon_id": "WPN_MAS36",
		"pos": _vec3_arr(origin),
		"occ": snappedf(_compute_audio_occlusion(origin), 0.02),
		"indoor_factor": snappedf(indoor_factor, 0.02),
		"dist": snappedf(dist_m, 0.1),
	})

	var miss_dist_m := _point_to_segment_dist(player_eye, origin, end_pt)
	var hit_radius_m := 0.34 if stance == 0 else (0.24 if stance == 1 else 0.15)
	if miss_dist_m <= hit_radius_m:
		_apply_player_damage(rng.randf_range(16.0, 22.0), "enemy_fire")
	elif miss_dist_m <= 2.6:
		var miss_cm := miss_dist_m * 100.0
		var ab := end_pt - origin
		var t_near := clampf((player_eye - origin).dot(ab) / maxf(ab.length_squared(), 1e-5), 0.0, 1.0)
		var crack_pos := origin + ab * t_near
		bullet_whiz_near.emit(player_eye, 780.0, miss_cm)
		_push_audio_event({
			"type": "bullet_crack",
			"velocity_mps": 780.0,
			"distance_cm": snappedf(miss_cm, 1.0),
			"pos": _vec3_arr(crack_pos),
			"occ": 0.0,
			"indoor_factor": snappedf(indoor_factor, 0.02),
		})
		if ipc_connected:
			_send_ipc_json({
				"cmd": "bullet_whiz",
				"distance_cm": miss_cm,
				"velocity_mps": 780.0,
				"listener_pos": _vec3_arr(player_eye),
			})


# ============================================================================
# Real Physics-Bouncing RigidBody3D Grenades + GPUParticles3D Blast/Smoke/Debris
# ============================================================================
func _throw_player_grenade() -> void:
	if grenades_left <= 0:
		return
	grenades_left -= 1
	var origin := harness_pivot.global_position + (-bodycam_camera.global_basis.z * 0.45)
	var throw_dir := (-bodycam_camera.global_basis.z + Vector3(0.0, 0.28, 0.0)).normalized()
	_spawn_live_grenade(origin, throw_dir * 13.5, 3.2, false)
	_push_audio_event({
		"type": "grenade_throw",
		"pos": _vec3_arr(origin),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})
	if ipc_connected:
		# Notify C++20 TacticalAIKernel so enemies trigger 0.35s reaction callout + cover scatter!
		var est_land := origin + throw_dir * 8.5
		_send_ipc_json({"cmd": "ai_notify_grenade", "pos_m": _vec3_arr(est_land), "fuse_sec": 3.2})


func _throw_enemy_grenade(origin: Vector3, target_pos: Vector3) -> void:
	var to_t := target_pos - origin
	var horiz_d := Vector2(to_t.x, to_t.z).length()
	var vel := Vector3(to_t.x, 0.0, to_t.z).normalized() * clampf(horiz_d * 0.72, 5.5, 13.0)
	vel.y = 5.4
	_spawn_live_grenade(origin, vel, 3.6, true)
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	active_speaker = String(meta.get("enemy_speaker", "FR"))
	active_callout_text = "Grenade ! Attention !"
	active_callout_en = "Grenade! Watch out!"
	active_callout_pos = _vec3_arr(origin)
	_push_audio_event({
		"type": "callout_fr",
		"loc_id": "LOC_FR_TAC_01",
		"speaker": active_speaker,
		"vi": active_callout_text,
		"en": active_callout_en,
		"text": active_callout_text,
		"pos": active_callout_pos,
		"occ": snappedf(_compute_audio_occlusion(origin), 0.02),
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})


func _spawn_live_grenade(origin: Vector3, vel: Vector3, fuse_s: float, is_enemy: bool) -> void:
	var rb := RigidBody3D.new()
	rb.name = "LiveGrenade_%d" % rng.randi()
	rb.mass = 0.52
	rb.continuous_cd = true
	rb.contact_monitor = true
	rb.max_contacts_reported = 4
	var pmat := PhysicsMaterial.new()
	pmat.bounce = 0.38
	pmat.friction = 0.65
	rb.physics_material_override = pmat

	var cs := CollisionShape3D.new()
	var sp := SphereShape3D.new()
	sp.radius = 0.045
	cs.shape = sp
	rb.add_child(cs)

	# Mount authentic grenade .glb prop if staged
	if v3_grenade_glb_path != "":
		var gvis := _load_glb_scene(v3_grenade_glb_path)
		if gvis is Node3D:
			rb.add_child(gvis)

	var glight := OmniLight3D.new()
	glight.light_color = Color(1.0, 0.42, 0.14, 1.0) if is_enemy else Color(1.0, 0.78, 0.35, 1.0)
	glight.light_energy = 1.8
	glight.omni_range = 2.6
	glight.shadow_enabled = false
	rb.add_child(glight)

	dynamic_props_root.add_child(rb)
	rb.global_position = origin
	rb.linear_velocity = vel
	rb.angular_velocity = Vector3(rng.randf_range(-8.0, 8.0), rng.randf_range(-6.0, 6.0), rng.randf_range(-8.0, 8.0))

	var gr_entry := {
		"body": rb,
		"fuse": fuse_s,
		"is_enemy": is_enemy,
		"last_bounce_ts": -1.0,
		"ai_land_notified": false,
	}
	rb.body_entered.connect(func(_other: Node) -> void:
		if not is_instance_valid(rb):
			return
		if sim_time - float(gr_entry["last_bounce_ts"]) < 0.12:
			return
		gr_entry["last_bounce_ts"] = sim_time
		var bpos := rb.global_position
		_push_audio_event({
			"type": "grenade_bounce",
			"pos": _vec3_arr(bpos),
			"occ": snappedf(_compute_audio_occlusion(bpos), 0.02),
			"indoor_factor": snappedf(indoor_factor, 0.02),
		})
		if not is_enemy and not bool(gr_entry["ai_land_notified"]) and ipc_connected:
			gr_entry["ai_land_notified"] = true
			_send_ipc_json({"cmd": "ai_notify_grenade", "pos_m": _vec3_arr(bpos), "fuse_sec": maxf(0.25, float(gr_entry["fuse"]))})
	)
	active_grenades.append(gr_entry)


func _tick_active_grenades(dt: float) -> void:
	var kept: Array[Dictionary] = []
	var nearest_enemy_gr := 99.0
	for gr in active_grenades:
		var rb := gr["body"] as RigidBody3D
		if rb == null or not is_instance_valid(rb):
			continue
		var fuse := float(gr["fuse"]) - dt
		gr["fuse"] = fuse
		var pos := rb.global_position
		if fuse <= 0.0:
			rb.queue_free()
			_detonate_grenade(pos, bool(gr["is_enemy"]))
		else:
			if bool(gr["is_enemy"]):
				var gd := pos.distance_to(player_rig.global_position)
				if gd < nearest_enemy_gr:
					nearest_enemy_gr = gd
			kept.append(gr)
	active_grenades = kept
	grenade_danger = (nearest_enemy_gr < 7.5)
	grenade_danger_dist = nearest_enemy_gr if grenade_danger else 0.0


func _detonate_grenade(origin: Vector3, from_enemy: bool) -> void:
	_spawn_blast_flash(origin + Vector3(0.0, 0.55, 0.0), Color(1.0, 0.58, 0.16, 1.0), 22.0, 14.0, 0.45)
	_spawn_impact_spall(origin + Vector3(0.0, 0.25, 0.0), Vector3.UP, "blast", 2.8)
	_spawn_impact_decal(origin, Vector3.UP, "scorch", 1.35)
	explosive_detonated.emit(origin, 750.0, 0.14)

	var pdist := origin.distance_to(player_rig.global_position)
	_push_audio_event({
		"type": "explosion_grenade",
		"intensity": clampf(1.2 - pdist / 18.0, 0.2, 1.0),
		"dist": snappedf(pdist, 0.1),
		"pos": _vec3_arr(origin),
		"occ": snappedf(_compute_audio_occlusion(origin), 0.02),
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})
	if ipc_connected:
		_send_ipc_json({"cmd": "ai_notify_sound", "pos_m": _vec3_arr(origin), "loudness_db": 182.0, "source_faction": -1})

	if pdist < 11.0:
		var shake := clampf(1.0 - pdist / 11.0, 0.2, 1.0)
		comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), shake)
		if pdist < 7.0:
			comfort["mud_splash"] = maxf(float(comfort["mud_splash"]), shake * 0.78)
		if from_enemy and pdist < 6.5:
			var prone_mult := 0.42 if stance == 2 else 1.0
			var dmg := (1.0 - pdist / 6.5) * 62.0 * prone_mult
			if dmg > 6.0:
				_apply_player_damage(dmg, "grenade")

	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			var epos := (c["pivot"] as Node3D).global_position
			var edist := epos.distance_to(origin)
			if edist < 6.5:
				var blast_dir := (epos - origin + Vector3.UP * 0.8).normalized()
				_apply_enemy_damage(String(c["id"]), int(c.get("agent_id", 0)), 220.0, 1, blast_dir * 8.5, epos + Vector3.UP)


func _spawn_tracer_streak(start_pos: Vector3, end_pos: Vector3, is_enemy: bool) -> void:
	var dir := (end_pos - start_pos)
	var dist := maxf(0.1, dir.length())
	active_tracers.append({
		"pos": start_pos,
		"dir": dir / dist,
		"traveled": 0.0,
		"max_dist": minf(dist, 65.0),
		"speed": 92.0 if not is_enemy else 74.0,
		"len": 1.35 if is_enemy else 1.10,
	})


func _spawn_blast_flash(pos: Vector3, col: Color, energy: float, radius: float, life_s: float) -> void:
	var fl := OmniLight3D.new()
	fl.light_color = col
	fl.light_energy = energy
	fl.omni_range = radius
	fl.omni_attenuation = 1.4
	fl.shadow_enabled = false
	dynamic_props_root.add_child(fl)
	fl.global_position = pos
	active_blast_lights.append({
		"light": fl,
		"age": 0.0,
		"life": life_s,
		"max_energy": energy,
	})


func _tick_visual_tracers_and_blasts(dt: float) -> void:
	var kept_t: Array[Dictionary] = []
	if tracer_immediate_mesh != null:
		tracer_immediate_mesh.clear_surfaces()
		var has_lines := false
		for tr in active_tracers:
			var step := float(tr["speed"]) * dt
			var pos: Vector3 = tr["pos"]
			var dir: Vector3 = tr["dir"]
			var tail := pos
			pos += dir * step
			tr["pos"] = pos
			tr["traveled"] = float(tr["traveled"]) + step
			if float(tr["traveled"]) < float(tr["max_dist"]):
				if not has_lines:
					tracer_immediate_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
					has_lines = true
				var streak_start := pos - dir * minf(float(tr["len"]), float(tr["traveled"]))
				tracer_immediate_mesh.surface_add_vertex(streak_start if streak_start.distance_to(pos) > 0.05 else tail)
				tracer_immediate_mesh.surface_add_vertex(pos)
				kept_t.append(tr)
		if has_lines:
			tracer_immediate_mesh.surface_end()
	active_tracers = kept_t

	var kept_b: Array[Dictionary] = []
	for bl in active_blast_lights:
		var age := float(bl["age"]) + dt
		var life := float(bl["life"])
		bl["age"] = age
		var lnode := bl["light"] as OmniLight3D
		if age >= life:
			if lnode != null and is_instance_valid(lnode):
				lnode.queue_free()
		else:
			if lnode != null and is_instance_valid(lnode):
				lnode.light_energy = float(bl["max_energy"]) * (1.0 - age / life)
			kept_b.append(bl)
	active_blast_lights = kept_b

	var kept_s: Array[Dictionary] = []
	for sb in active_spall_bursts:
		var ttl := float(sb["ttl"]) - dt
		sb["ttl"] = ttl
		var sn := sb["node"] as Node
		if ttl <= 0.0:
			if sn != null and is_instance_valid(sn):
				sn.queue_free()
		else:
			kept_s.append(sb)
	active_spall_bursts = kept_s


func _tick_ally_callouts(dt: float) -> void:
	callout_timer += dt
	if callout_timer < 11.5:
		return
	callout_timer = 0.0
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	var lines: Array = meta.get("ally_callouts", [])
	if lines.is_empty():
		return
	callout_idx = (callout_idx + 1) % lines.size()
	active_speaker = String(meta.get("ally_speaker", "ĐỒNG ĐỘI"))
	active_callout_text = String(lines[callout_idx])
	_push_audio_event({
		"type": "callout_vi",
		"speaker": active_speaker,
		"vi": active_callout_text,
		"text": active_callout_text,
		"pos": _vec3_arr(player_rig.global_position + Vector3(-2.0, 1.5, -2.5)),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
	})


# ============================================================================
# Authentic 1946 & 1954 Interactive Mission Objectives ([F], [B], [4])
# ============================================================================
func _horiz_dist(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func _handle_mission_interact() -> void:
	if mission_state != "active":
		return
	var ppos := player_rig.global_position
	var ec := _count_enemies()
	var enemies_left := int(ec["alive"])

	if active_world_key == "hanoi_1946":
		if not wall_breached and _horiz_dist(ppos, discovered_breach_pos) <= 4.2:
			wall_breached = true
			comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), 0.72)
			comfort["mud_splash"] = maxf(float(comfort["mud_splash"]), 0.35)
			_spawn_blast_flash(discovered_breach_pos + Vector3(0.0, 1.3, 0.0), Color(1.0, 0.72, 0.35, 1.0), 14.0, 10.0, 0.35)
			_spawn_impact_spall(discovered_breach_pos + Vector3(0.0, 1.2, 0.0), Vector3.RIGHT, "brick", 2.4)
			active_speaker = "TỰ VỆ HÀNG ĐÀO"
			active_callout_text = "Đục thông tường gạch 14cm rồi! Áp sát xe thiết giáp M8 bằng Bom Ba Càng [4]!"
			_push_audio_event({"type": "wall_breach", "surface": "brick", "pos": _vec3_arr(discovered_breach_pos), "occ": 0.0, "indoor_factor": snappedf(indoor_factor, 0.02)})
			return
		if _try_hanoi_bom_ba_cang_assault():
			return

	elif active_world_key == "hill_a1_bunker":
		if not flag_planted and enemies_left == 0 and _horiz_dist(ppos, discovered_flag_pos) <= 4.2:
			flag_planted = true
			active_speaker = "ĐỒNG ĐỘI XUNG KÍCH A1"
			active_callout_text = "Cờ đỏ sao vàng tung bay trên đỉnh Đồi A1! Toàn thắng!"
			_spawn_blast_flash(discovered_flag_pos + Vector3(0.0, 2.2, 0.0), Color(1.0, 0.85, 0.45, 1.0), 8.0, 12.0, 1.2)
			_push_audio_event({"type": "flag_plant", "pos": _vec3_arr(discovered_flag_pos), "occ": 0.0, "indoor_factor": snappedf(indoor_factor, 0.02)})
			_trigger_victory()
			return


func _try_hanoi_bom_ba_cang_assault() -> bool:
	if active_world_key != "hanoi_1946" or m8_disabled or mission_state != "active":
		return false
	var ppos := player_rig.global_position
	var surface_dist := maxf(0.0, _horiz_dist(ppos, discovered_m8_pos) - discovered_m8_surface_radius)
	if surface_dist > 3.5:
		return false
	if active_weapon_id != "WPN_BomBaCang":
		active_speaker = "TỰ VỆ HÀNG ĐÀO"
		active_callout_text = "Bấm phím [4] trang bị Bom Ba Càng trước khi áp sát đánh xe thiết giáp M8!"
		return false

	m8_disabled = true
	comfort["impact_pulse"] = 1.0
	comfort["mud_splash"] = 0.72
	_spawn_blast_flash(discovered_m8_pos + Vector3(0.0, 1.4, 0.0), Color(1.0, 0.48, 0.10, 1.0), 42.0, 24.0, 0.95)
	_spawn_impact_spall(discovered_m8_pos + Vector3(0.0, 1.0, 0.0), Vector3.UP, "blast", 3.4)
	explosive_detonated.emit(discovered_m8_pos, 1200.0, 3.0)
	_push_audio_event({
		"type": "explosion_960kg_tnt",
		"intensity": 0.95,
		"pos": _vec3_arr(discovered_m8_pos),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
		"tinnitus_safe": bool(comfort["tinnitus_safe"]),
	})
	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			if _horiz_dist((c["pivot"] as Node3D).global_position, discovered_m8_pos) <= 5.5:
				_apply_enemy_damage(String(c["id"]), int(c.get("agent_id", 0)), 300.0, 1, Vector3(0.0, 2.5, -5.0), discovered_m8_pos)
	if discovered_m8_node != null and is_instance_valid(discovered_m8_node):
		discovered_m8_node.rotation.z = deg_to_rad(5.5)
		_set_node_lights_enabled(discovered_m8_node, false)
	_trigger_victory()
	return true


func _tick_flag_raise_animation(dt: float) -> void:
	if not flag_planted:
		return
	flag_raise_alpha = minf(1.0, flag_raise_alpha + dt * 1.4)
	for idx in range(discovered_flag_nodes.size()):
		var fn := discovered_flag_nodes[idx]
		if fn != null and is_instance_valid(fn) and idx < discovered_flag_base_ys.size():
			fn.position.y = discovered_flag_base_ys[idx] + flag_raise_alpha * 0.65


func _update_objective_and_prompt() -> void:
	var ppos := player_rig.global_position
	var ec := _count_enemies()
	var alive_n := int(ec["alive"])
	var total_n := maxi(1, int(ec["total"]))
	var cleared_n := total_n - alive_n

	if mission_state == "briefing":
		objective_text = "SẴN SÀNG XUẤT KÍCH — Nhấn [Enter] hoặc Bắn để bắt đầu nhiệm vụ"
		obj_dist = 0.0
		interact_prompt = ""
		return
	if mission_state == "victory":
		objective_text = "HOÀN THÀNH: " + victory_title
		obj_dist = 0.0
		interact_prompt = ""
		return
	if mission_state == "defeat":
		objective_text = "TRẬN ĐỊA THẤT THỦ — Nhấn [Enter] để tái triển khai"
		obj_dist = 0.0
		interact_prompt = ""
		return

	interact_prompt = ""
	if active_world_key == "hanoi_1946":
		var breach_d := _horiz_dist(ppos, discovered_breach_pos)
		var m8_surf_d := maxf(0.0, _horiz_dist(ppos, discovered_m8_pos) - discovered_m8_surface_radius)
		if alive_n > 0 or not wall_breached:
			var breach_tag := "Đã đục" if wall_breached else "Chưa đục [F]"
			objective_text = "Mục tiêu 1: Diệt bộ binh Pháp (%d/%d) & đục tường 14cm (%s)" % [cleared_n, total_n, breach_tag]
			obj_dist = breach_d if not wall_breached else m8_surf_d
			if not wall_breached and breach_d <= 4.2:
				interact_prompt = "[F] Đục Tường Gạch 14cm Phố Cổ"
		else:
			objective_text = "Mục tiêu 2: Đổi [4] Bom Ba Càng & áp sát đánh xe thiết giáp M8 (<=3.5m)"
			obj_dist = m8_surf_d
			if m8_surf_d <= 3.5:
				interact_prompt = "[F] Ôm Bom Ba Càng Đánh Xe M8!" if active_weapon_id == "WPN_BomBaCang" else "Bấm [4] Trang Bị Bom Ba Càng!"
	elif active_world_key == "hill_a1_trench":
		var shelter_d := _horiz_dist(ppos, discovered_tnt_shelter_pos)
		if alive_n > 0:
			objective_text = "Mục tiêu 1: Tiến dọc chiến hào diệt chốt Pháp (%d/%d)" % [cleared_n, total_n]
			var ne := _find_nearest_live_enemy(ppos)
			obj_dist = _horiz_dist(ppos, (ne["pivot"] as Node3D).global_position) if not ne.is_empty() else shelter_d
		else:
			objective_text = "Mục tiêu 2: Bò thấp [Z] trong hố trú ẩn & bấm [B] kích nổ 960kg TNT!"
			obj_dist = shelter_d
			interact_prompt = "[B] Kích nổ 960kg TNT!" if stance == 2 else "[Z] Bò sát đất trước khi bấm [B]!"
	else:
		var flag_d := _horiz_dist(ppos, discovered_flag_pos)
		if alive_n > 0:
			objective_text = "Mục tiêu 1: Vượt cửa hầm ra bình minh & hạ địch chốt đỉnh (%d/%d)" % [cleared_n, total_n]
			var ne2 := _find_nearest_live_enemy(ppos)
			obj_dist = _horiz_dist(ppos, (ne2["pivot"] as Node3D).global_position) if not ne2.is_empty() else flag_d
		else:
			objective_text = "Mục tiêu 2: Tiến lên đỉnh Đồi A1 & nhấn [F] cắm Cờ Chiến Thắng!"
			obj_dist = flag_d
			if flag_d <= 4.2:
				interact_prompt = "[F] Cắm Cờ Đỏ Sao Vàng Trên Đỉnh Đồi A1!"


func _trigger_tnt960_feedback() -> void:
	if active_world_key == "hanoi_1946":
		return
	tnt_detonated = true
	comfort["impact_pulse"] = 1.0
	comfort["mud_splash"] = 0.92
	var blast_origin := player_rig.global_position + (-bodycam_camera.global_basis.z * 8.5)
	_spawn_blast_flash(blast_origin + Vector3(0.0, 2.2, 0.0), Color(1.0, 0.56, 0.14, 1.0), 60.0, 38.0, 1.45)
	_spawn_impact_spall(blast_origin + Vector3(0.0, 1.2, 0.0), Vector3.UP, "blast", 4.0)
	explosive_detonated.emit(blast_origin, 1800.0, 960.0)
	_push_audio_event({
		"type": "explosion_960kg_tnt",
		"intensity": 1.0,
		"pos": _vec3_arr(blast_origin),
		"occ": 0.0,
		"indoor_factor": snappedf(indoor_factor, 0.02),
		"tinnitus_safe": bool(comfort["tinnitus_safe"]),
	})
	_send_ipc_json({"cmd": "tnt960", "stance": stance, "pos_m": _vec3_arr(blast_origin)})

	if active_world_key == "hill_a1_trench" and mission_state == "active":
		var ec := _count_enemies()
		if int(ec["alive"]) == 0:
			if stance == 2:
				_trigger_victory()
			else:
				active_speaker = "CHIẾN SĨ TIÊN PHONG A1"
				active_callout_text = "Sóng xung kích quá mạnh! Bò sát đất [Z] trong hố trú ẩn rồi bấm [B]!"
				if not ipc_connected:
					_apply_player_damage(28.0, "tnt960_standing")


func _decay_transient_fx(dt: float) -> void:
	if muzzle_flash_timer > 0.0:
		muzzle_flash_timer -= dt
		if muzzle_flash_timer <= 0.0:
			muzzle_flash_light.visible = false
	comfort["impact_pulse"] = maxf(0.0, float(comfort["impact_pulse"]) - dt * 3.2)
	comfort["mud_splash"] = maxf(0.0, float(comfort["mud_splash"]) - dt * 0.08)
	damage_flash = maxf(0.0, damage_flash - dt * 2.2)


func _sync_optics_shader_uniforms() -> void:
	if post_rect == null:
		return
	var mat := post_rect.material as ShaderMaterial
	if mat == null:
		return
	var omode := 0.0
	var om_str := String(comfort.get("camera_overlay_mode", "Raw1954"))
	if om_str == "Archival16mm":
		omode = 1.0
	elif om_str == "ModernBodycam":
		omode = 2.0
	mat.set_shader_parameter("distortion_strength", float(comfort["distortion_strength"]))
	mat.set_shader_parameter("ca_scale", float(comfort["ca_scale"]))
	mat.set_shader_parameter("grain_amount", minf(float(comfort["grain_amount"]), 0.03))
	mat.set_shader_parameter("vignette_strength", float(comfort["vignette_strength"]))
	mat.set_shader_parameter("rain_intensity", float(comfort["rain_intensity"]))
	mat.set_shader_parameter("mud_splash", float(comfort["mud_splash"]))
	mat.set_shader_parameter("wound_desat", minf(float(comfort["wound_desat"]), 0.35))
	mat.set_shader_parameter("impact_pulse", float(comfort["impact_pulse"]))
	mat.set_shader_parameter("camera_stability", float(comfort["camera_stability"]))
	mat.set_shader_parameter("sprint_velocity", float(comfort["sprint_velocity"]))
	mat.set_shader_parameter("heartbeat_pulse", float(comfort["heartbeat_pulse"]))
	mat.set_shader_parameter("overlay_mode", omode)


func _collect_vulkan_metrics() -> Dictionary:
	var vp_size := get_viewport().get_visible_rect().size
	var scale_3d := float(get_viewport().scaling_3d_scale)
	var render_w := int(round(vp_size.x * scale_3d))
	var render_h := int(round(vp_size.y * scale_3d))
	var fps_now := float(Performance.get_monitor(Performance.TIME_FPS))

	# Compute real 1% low FPS from rolling frame_dt_ring (99th percentile frame time)
	var sorted_dt := Array(frame_dt_ring)
	sorted_dt.sort()
	var p99_dt := float(sorted_dt[clampi(int(floor(sorted_dt.size() * 0.99)), 0, sorted_dt.size() - 1)])
	var fps_1pct_low := clampf(1.0 / maxf(p99_dt, 0.001), 1.0, 240.0)

	var vram_mb := float(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)) / (1024.0 * 1024.0)
	peak_vram_mb = maxf(peak_vram_mb, vram_mb)

	var vendor_name := RenderingServer.get_video_adapter_vendor()
	return {
		"adapter_name": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": vendor_name,
		"gpu_vendor": vendor_name,
		"backend": "godot44_forward_plus_vulkan",
		"avg_fps": snappedf(fps_now, 0.1),
		"fps": snappedf(fps_now, 0.1),
		"fps_1pct_low": snappedf(fps_1pct_low, 0.1),
		"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"primitives": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"vram_used_mb": snappedf(vram_mb, 1.0),
		"peak_vram_gb": snappedf(peak_vram_mb / 1024.0, 0.001),
		"render_width": render_w,
		"render_height": render_h,
		"resolution": "%dx%d" % [render_w, render_h],
		"world_key": active_world_key,
		"glb_path": active_glb_path,
		"hdri_path": active_hdri_path,
		"lightmap_path": active_lightmap_path,
	}


func _mount_3p_rifle_on_soldier(soldier_pivot: Node3D, skel: Skeleton3D = null) -> bool:
	if soldier_pivot == null or not is_instance_valid(soldier_pivot):
		return false
	var rifle_glb := _find_asset_file(WEAPON_GLB_CANDIDATES["WPN_MosinM44"], [".glb", ".gltf"])
	if rifle_glb == "":
		return false

	if skel != null:
		skel.force_update_all_bone_transforms()

	var sock_r := _find_node_fuzzy(soldier_pivot, "weaponhandsocket_r")
	var sock_l := _find_node_fuzzy(soldier_pivot, "weaponsupportsocket_l")
	var mount_parent: Node3D = sock_r

	if mount_parent == null and skel != null:
		var hr_idx := _find_bone_idx_fuzzy(skel, ["hand_r", "righthand"])
		if hr_idx >= 0:
			var ba := BoneAttachment3D.new()
			ba.name = "AutoWeaponHandAttachment_R"
			ba.bone_name = skel.get_bone_name(hr_idx)
			skel.add_child(ba)
			mount_parent = ba

	if mount_parent == null:
		return false

	var r_scene := _load_glb_scene(rifle_glb)
	if not (r_scene is Node3D):
		return false
	var r_node := r_scene as Node3D
	r_node.name = "Mounted_3P_MosinM44"
	mount_parent.add_child(r_node)

	# Compute local GripSocket_R inside the Mosin prefab so stock wrist sits right in the right hand!
	var r_grip_r_local := Vector3(0.006, -0.016, 0.115)
	var r_grip_node := _find_node_fuzzy(r_node, "gripsocket_r")
	if r_grip_node != null:
		r_grip_r_local = r_node.global_transform.affine_inverse() * r_grip_node.global_position

	var p_r := mount_parent.global_position
	var aim_dir := (-soldier_pivot.global_basis.z + Vector3(0.0, 0.08, 0.0)).normalized()
	if sock_l != null and sock_l.global_position.distance_to(p_r) > 0.08:
		aim_dir = (sock_l.global_position - p_r).normalized()
	elif skel != null:
		var hl_idx := _find_bone_idx_fuzzy(skel, ["hand_l", "lefthand"])
		if hl_idx >= 0:
			var p_l := skel.global_transform * skel.get_bone_global_pose(hl_idx).origin
			if p_l.distance_to(p_r) > 0.08:
				aim_dir = (p_l - p_r).normalized()

	if absf(aim_dir.dot(Vector3.UP)) < 0.98:
		var aim_basis := Basis.looking_at(aim_dir, Vector3.UP)
		r_node.global_basis = aim_basis
		r_node.global_position = p_r - (aim_basis * r_grip_r_local)
	else:
		r_node.position = -r_grip_r_local

	print("[P54-3P] Mounted 3P Mosin (%s) onto %s" % [rifle_glb.get_file(), mount_parent.name])
	return true


func _spawn_shot1_kneeling_pavn_ally() -> void:
	if v3_3p_ally_glb_path == "":
		v3_3p_ally_glb_path = _find_asset_file(V3_3P_ALLY_CANDIDATES, [".glb", ".gltf"])
	if v3_3p_ally_glb_path == "":
		push_warning("[P54-CAPTURE] 3p_pavn_1954_v3.glb not found under '%s'!" % assets_dir)
		return

	var cfg: Dictionary = WORLD_CATALOG.get("hill_a1_bunker", {})
	var meta: Dictionary = MISSION_METADATA.get("hill_a1_bunker", {})
	var ally_pos: Vector3 = cfg.get("ally_pos", meta.get("ally_pos", Vector3(1.32, 0.88, -5.65)))

	# Wait 1 physics frame so freshly created Jolt trimesh terrain collision is queryable!
	await get_tree().physics_frame
	var sampled_y := _sample_ground_y(ally_pos, ally_pos.y)
	if sampled_y > ally_pos.y + 0.45 or sampled_y < ally_pos.y - 0.55:
		sampled_y = ally_pos.y
	var grounded_pos := Vector3(ally_pos.x, sampled_y - 0.02, ally_pos.z)

	var built := _instantiate_skinned_3p_soldier(false, "Shot1_KneelingPAVN_Ally", grounded_pos, null)
	var pivot := built["pivot"] as Node3D
	if pivot == null:
		return
	pivot.global_position = grounded_pos
	pivot.rotation = Vector3(0.0, deg_to_rad(14.0), 0.0)

	var rig_info := {"skeleton": null, "anim_player": null, "phys_sim": null}
	_find_soldier_rig_nodes(pivot, rig_info)
	var skel := rig_info["skeleton"] as Skeleton3D
	var ap := rig_info["anim_player"] as AnimationPlayer
	var played_anim := ""
	if ap != null:
		var anims := ap.get_animation_list()
		for cand in ["kneel_cover_aim", "kneel", "crouch_aim", "crouch", "idle_alert", "idle"]:
			for a in anims:
				var aname := String(a)
				if aname.to_lower() == cand or aname.to_lower().contains(cand):
					var ares := ap.get_animation(aname)
					if ares != null:
						ares.loop_mode = Animation.LOOP_LINEAR
					ap.play(aname)
					ap.advance(0.25)
					played_anim = aname
					break
			if played_anim != "":
				break

	if skel != null:
		skel.force_update_all_bone_transforms()
	# Allow 1 frame for BoneAttachment3D (WeaponHandSocket_R / WeaponSupportSocket_L) to snap to Kneel_Cover_Aim
	await get_tree().process_frame
	var rifle_ok := _mount_3p_rifle_on_soldier(pivot, skel)
	print("[P54-CAPTURE] Spawned Shot 1 3P Kneeling PAVN Ally @ %s | yaw=14deg | anim=%s | 3p_mosin=%s" % [
		str(grounded_pos), played_anim, str(rifle_ok)
	])


# ============================================================================
# Automated Kaggle T4 x2 Live Vulkan Capture + Native 5-Frame Pan (--capture-shots)
# ============================================================================
func _run_capture_shots_pipeline() -> void:
	DirAccess.make_dir_recursive_absolute(capture_shots_dir)
	var all_keys: Array[String] = ["hill_a1_bunker", "hill_a1_trench", "hanoi_1946"]
	var shots_order: Array[String] = all_keys

	# Smart Phase-3A single-scene capture: if --scene was explicitly passed and other worlds'
	# GLBs are absent, capture ONLY initial_scene_key instead of wasting frames on empty worlds!
	if scene_explicitly_set and WORLD_CATALOG.has(initial_scene_key):
		var other_glbs_exist := false
		for ok_key in all_keys:
			if ok_key == initial_scene_key:
				continue
			var ocfg: Dictionary = WORLD_CATALOG[ok_key]
			if _find_asset_file(ocfg["glb_candidates"], [".glb", ".gltf"]) != "":
				other_glbs_exist = true
				break
		if not other_glbs_exist:
			shots_order = [initial_scene_key]

	var captured_entries: Array[Dictionary] = []
	var all_frame_dts: Array[float] = []
	var all_pan_files: Array[String] = []
	var peak_draw_calls := 0

	for key in shots_order:
		var cfg: Dictionary = WORLD_CATALOG[key]
		var loaded := load_world(key, true)
		_equip_weapon_mesh(String(cfg["default_weapon"]))

		var cap_h := float(cfg.get("harness_height_m", HARNESS_STAND_HEIGHT_M))
		var cap_r := 0.0 if key == "hill_a1_bunker" else HARNESS_STAND_RIGHT_M
		harness_pivot.position = Vector3(cap_r, cap_h, 0.0)
		harness_pivot.rotation = Vector3(0.0, player_yaw_rad, 0.0)
		bodycam_camera.rotation = Vector3(player_pitch_rad, 0.0, 0.0)
		_apply_camera_hfov(float(cfg.get("capture_hfov_deg", comfort["fov_deg"])))

		if key == "hill_a1_bunker":
			# Exact Shot 1 concept_01 / Cycles foreground rifle & khaki sleeve framing
			weapon_mount.position = SHOT1_CAPTURE_WPN_POS
			weapon_mount.rotation = Vector3(
				deg_to_rad(SHOT1_CAPTURE_WPN_ROT_DEG.x),
				deg_to_rad(SHOT1_CAPTURE_WPN_ROT_DEG.y),
				deg_to_rad(SHOT1_CAPTURE_WPN_ROT_DEG.z)
			)
			await _spawn_shot1_kneeling_pavn_ally()

		_sync_optics_shader_uniforms()

		# Warm up 8 frames (shader/PSO compilation) before measuring steady-state GPU frame times
		for _warm in range(8):
			await get_tree().process_frame

		# Settle 24 real Forward+ Vulkan frames so TAA, SSAO, VolumetricFog & Auto-Exposure converge
		var scene_dts: Array[float] = []
		var t_prev := Time.get_ticks_usec()
		for _frame in range(24):
			await get_tree().process_frame
			var t_now := Time.get_ticks_usec()
			var dt_s := clampf(float(t_now - t_prev) * 1e-6, 0.001, 0.25)
			t_prev = t_now
			scene_dts.append(dt_s)
			all_frame_dts.append(dt_s)
			frame_dt_ring[frame_dt_idx % frame_dt_ring.size()] = dt_s
			frame_dt_idx = (frame_dt_idx + 1) % frame_dt_ring.size()
			var dc_now := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
			peak_draw_calls = maxi(peak_draw_calls, dc_now)
			var vm_now := float(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)) / (1024.0 * 1024.0)
			peak_vram_mb = maxf(peak_vram_mb, vm_now)

		await RenderingServer.frame_post_draw
		var out_file := capture_shots_dir.path_join(String(cfg["capture_filename"]))
		var vp_img := get_viewport().get_texture().get_image()
		var save_err := vp_img.save_png(out_file)

		# Phase 3A Shot 1: also write canonical shot1_v3_vulkan_720p.png + 5 native slow-pan frames!
		if key == "hill_a1_bunker":
			var canonical_vk_png := capture_shots_dir.path_join("shot1_v3_vulkan_720p.png")
			vp_img.save_png(canonical_vk_png)

			var pan_angles: Array[float] = [-16.0, -8.0, 0.0, 8.0, 16.0]
			for p_idx in range(pan_angles.size()):
				var pan_deg := pan_angles[p_idx]
				harness_pivot.rotation = Vector3(0.0, player_yaw_rad + deg_to_rad(pan_deg), 0.0)
				# Wait 6 real Vulkan frames so TAA/SSAO/Exposure settle cleanly; skip frame 0 delta after save_png I/O
				var pt_prev := Time.get_ticks_usec()
				for pf in range(6):
					await get_tree().process_frame
					var pt_now := Time.get_ticks_usec()
					if pf >= 1:
						var pdt_s := clampf(float(pt_now - pt_prev) * 1e-6, 0.001, 0.25)
						scene_dts.append(pdt_s)
						all_frame_dts.append(pdt_s)
						frame_dt_ring[frame_dt_idx % frame_dt_ring.size()] = pdt_s
						frame_dt_idx = (frame_dt_idx + 1) % frame_dt_ring.size()
						peak_draw_calls = maxi(peak_draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
						peak_vram_mb = maxf(peak_vram_mb, float(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)) / (1024.0 * 1024.0))
					pt_prev = pt_now

				await RenderingServer.frame_post_draw
				var pan_name := "shot1_v3_vulkan_pan_%02d.png" % (p_idx + 1)
				var pan_path := capture_shots_dir.path_join(pan_name)
				var pan_img := get_viewport().get_texture().get_image()
				if pan_img.save_png(pan_path) == OK:
					all_pan_files.append(pan_name)
			harness_pivot.rotation = Vector3(0.0, player_yaw_rad, 0.0)

		var metrics := _collect_vulkan_metrics()
		if not scene_dts.is_empty():
			var dt_sum := 0.0
			for d in scene_dts:
				dt_sum += d
			var mean_dt := dt_sum / float(scene_dts.size())
			var sorted_s: Array = scene_dts.duplicate()
			sorted_s.sort()
			var p99_idx := clampi(int(floor(sorted_s.size() * 0.99)), 0, sorted_s.size() - 1)
			var p99_s: float = float(sorted_s[p99_idx])
			var scene_avg_fps := clampf(1.0 / maxf(mean_dt, 0.001), 1.0, 240.0)
			var scene_low_1pct := clampf(1.0 / maxf(p99_s, 0.001), 1.0, 240.0)
			metrics["fps"] = snappedf(scene_avg_fps, 0.1)
			metrics["avg_fps"] = snappedf(scene_avg_fps, 0.1)
			metrics["fps_1pct_low"] = snappedf(scene_low_1pct, 0.1)
		if peak_draw_calls > int(metrics["draw_calls"]):
			metrics["draw_calls"] = peak_draw_calls
		metrics["scene_key"] = key
		metrics["glb_loaded"] = loaded
		metrics["output_png"] = out_file
		metrics["save_ok"] = (save_err == OK)
		captured_entries.append(metrics)
		print("[P54-CAPTURE] Saved %s | %dx%d | fps=%.1f (1%%low=%.1f) | dc=%d | vram=%.1fMB | gpu=%s" % [
			out_file, int(metrics["render_width"]), int(metrics["render_height"]),
			float(metrics.get("avg_fps", metrics.get("fps", 0.0))), float(metrics["fps_1pct_low"]),
			int(metrics["draw_calls"]), float(metrics["vram_used_mb"]), String(metrics["adapter_name"])
		])

	var agg_avg_fps := 60.0
	var agg_low_1pct := 60.0
	if not all_frame_dts.is_empty():
		var total_dt := 0.0
		for d in all_frame_dts:
			total_dt += d
		var mean_all := total_dt / float(all_frame_dts.size())
		var sorted_all: Array = all_frame_dts.duplicate()
		sorted_all.sort()
		var p99_all: float = float(sorted_all[clampi(int(floor(sorted_all.size() * 0.99)), 0, sorted_all.size() - 1)])
		agg_avg_fps = clampf(1.0 / maxf(mean_all, 0.001), 1.0, 240.0)
		agg_low_1pct = clampf(1.0 / maxf(p99_all, 0.001), 1.0, 240.0)

	var vp_size := get_viewport().get_visible_rect().size
	var scale_3d := float(get_viewport().scaling_3d_scale)
	var final_w := int(round(vp_size.x * scale_3d))
	var final_h := int(round(vp_size.y * scale_3d))
	var vendor_str := RenderingServer.get_video_adapter_vendor()

	var telemetry := {
		"render_backend": "godot44_forward_plus_vulkan",
		"backend": "godot44_forward_plus_vulkan",
		"adapter_name": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": vendor_str,
		"gpu_vendor": vendor_str,
		"avg_fps": snappedf(agg_avg_fps, 0.1),
		"fps": snappedf(agg_avg_fps, 0.1),
		"fps_1pct_low": snappedf(agg_low_1pct, 0.1),
		"draw_calls": peak_draw_calls,
		"vram_used_mb": snappedf(peak_vram_mb, 1.0),
		"peak_vram_gb": snappedf(peak_vram_mb / 1024.0, 0.001),
		"render_width": final_w,
		"render_height": final_h,
		"resolution": "%dx%d" % [final_w, final_h],
		"pan_frames": all_pan_files,
		"assets_dir": assets_dir,
		"shots": captured_entries,
	}
	var tel_path := capture_shots_dir.path_join("godot_vulkan_telemetry.json")
	var f := FileAccess.open(tel_path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(telemetry, "\t"))
		f.close()
	print("[P54-CAPTURE] Completed %d live Vulkan shot(s) + %d pan frame(s) -> %s" % [
		captured_entries.size(), all_pan_files.size(), tel_path
	])
	get_tree().quit(0)
