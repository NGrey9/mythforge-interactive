extends Node3D
class_name Project54MainGame
## Project: 54 v2 — Godot 4.4+ Forward+ Vulkan Cloud Runtime Controller
## Loads Cycles-baked Photogrammetry .glb worlds + Poly Haven 2K/4K .exr HDRIs,
## configures WorldEnvironment (AgX + SDFGI + SSIL + SSR + SSAO + VolumetricFog + Glow)
## & CameraAttributesPhysical (16mm focal length, sluggish Auto-Exposure, physical DOF),
## runs Stage 2 live tactical AI, interactive 1946/1954 mission loops & spatial audio events,
## and synchronizes 1:1 with our compiled C++20 libproject54_core.so Combat Daemon
## over local TCP JSON IPC (127.0.0.1:8056).
##
## ZERO PRIMITIVE RULE: Never constructs visible BoxMesh/CylinderMesh/SphereMesh props,
## weapons, or soldiers — 100% real photogrammetry .glb loading & mesh cloning only!

signal weapon_fired(weapon_id: String, muzzle_pos: Vector3, muzzle_dir: Vector3, loudness_db: float, is_indoor: bool)
signal bullet_whiz_near(listener_pos: Vector3, velocity_mps: float, distance_cm: float)
signal explosive_detonated(origin: Vector3, radius_cm: float, yield_kg: float)
signal mission_state_changed(new_state: String, world_key: String)

const HARNESS_STAND_HEIGHT_M := 1.42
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

# Scene / theater catalog matching Kaggle Stage 1 photogrammetry exports
const WORLD_CATALOG := {
	"hill_a1_bunker": {
		"glb_candidates": ["hill_a1_bunker_v2.glb", "hill_a1_bunker.glb", "bunker"],
		"hdri_candidates": [
			"fouriesburg_mountain_cloudy_2k.exr", "fouriesburg_mountain_cloudy_4k.exr",
			"overcast_soil_puresky_2k.exr", "overcast_soil_puresky_4k.exr",
			"fouriesburg", "overcast"
		],
		"theater_id": "hill_a1",
		"act": 4,
		"default_weapon": "WPN_MosinM44",
		"spawn_pos": Vector3(0.0, 0.0, 2.6),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -2.0,
		"rain_intensity": 0.35,
		"fog_density": 0.024,
		"fog_albedo": Color(0.68, 0.74, 0.80, 1.0),
		"sun_energy": 3.4,
		"sun_color": Color(0.86, 0.91, 0.98, 1.0),
		"sun_rot_deg": Vector3(-24.0, 32.0, 0.0),
		"sky_energy": 1.35,
		"is_indoor_default": true,
		"capture_filename": "05_hill_a1_act4_bunker_to_dawn.png",
	},
	"hill_a1_trench": {
		"glb_candidates": ["hill_a1_trench_v2.glb", "hill_a1_trench.glb", "trench"],
		"hdri_candidates": [
			"dikhololo_night_2k.exr", "dikhololo_night_4k.exr",
			"moonless_golf_2k.exr", "approaching_storm_2k.exr",
			"dikhololo", "night"
		],
		"theater_id": "hill_a1",
		"act": 1,
		"default_weapon": "WPN_MosinM44",
		"spawn_pos": Vector3(0.0, 0.0, 3.2),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -1.0,
		"rain_intensity": 0.68,
		"fog_density": 0.032,
		"fog_albedo": Color(0.45, 0.50, 0.58, 1.0),
		"sun_energy": 1.45,
		"sun_color": Color(0.98, 0.84, 0.62, 1.0), # Swaying 2600K-3600K parachute flare key
		"sun_rot_deg": Vector3(-42.0, -28.0, 0.0),
		"sky_energy": 0.65,
		"is_indoor_default": false,
		"capture_filename": "03_hill_a1_act1_wet_trench_night.png",
	},
	"hanoi_1946": {
		"glb_candidates": ["hanoi_1946_v2.glb", "hanoi_1946.glb", "hanoi"],
		"hdri_candidates": [
			"dikhololo_night_2k.exr", "dikhololo_night_4k.exr",
			"moonless_golf_2k.exr", "moonless_golf_4k.exr",
			"overcast_soil_puresky_2k.exr",
			"dikhololo", "hanoi"
		],
		"theater_id": "hanoi_1946",
		"act": 1,
		"default_weapon": "WPN_StenMkII",
		"spawn_pos": Vector3(0.0, 0.0, 4.0),
		"spawn_yaw_deg": 0.0,
		"spawn_pitch_deg": -1.5,
		"rain_intensity": 0.62,
		"fog_density": 0.026,
		"fog_albedo": Color(0.52, 0.56, 0.64, 1.0),
		"sun_energy": 1.25,
		"sun_color": Color(0.74, 0.82, 0.94, 1.0),
		"sun_rot_deg": Vector3(-34.0, 18.0, 0.0),
		"sky_energy": 0.80,
		"is_indoor_default": false,
		"capture_filename": "01_hanoi_1946_hang_dao_cqb.png",
	},
}

# Authentic 1946 & 1954 Stage 2 Mission Metadata & Tactical Callout Banks (100% original IP)
const MISSION_METADATA := {
	"hanoi_1946": {
		"briefing_speaker": "TỰ VỆ THỦ ĐÔ · 20:03 19/12/1946 PHỐ HÀNG ĐÀO",
		"briefing_text": "Đèn toàn thành phố đã tắt! Diệt 2 lính Pháp áp sườn, đục tường gạch 14cm [F] bên trái, rồi đổi [4] Bom Ba Càng áp sát đánh xe thiết giáp M8! Nhấn [Enter] hoặc Bắn để xuất kích.",
		"victory_title": "PHỐ HÀNG ĐÀO GIỮ VỮNG — 19/12/1946!",
		"victory_summary": "Xe thiết giáp M8 Greyhound đã bị vô hiệu hóa bằng Bom Ba Càng giữa mưa đêm phố cổ. Phòng tuyến Tự Vệ Thủ Đô đứng vững!",
		"ally_speaker": "TỰ VỆ HÀNG ĐÀO",
		"enemy_speaker": "LÍNH VIỄN CHINH (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Xe thiết giáp phía trước!",
			"Áp sát tường gạch 14cm bên trái, nhấn [F] đục tường thông nhà!",
			"Đổi [4] Bom Ba Càng lao sát phá hủy xe M8!",
		],
		"enemy_callouts": [
			"Couvrez le M8 ! Feu sur la barricade !",
			"Ils percent le mur à gauche !",
			"Grenade ! Attention !",
		],
		"breach_pos": Vector3(-4.55, 0.0, -3.50),
		"m8_pos": Vector3(0.38, 0.0, -11.40),
		"ally_pos": Vector3(-2.22, 0.0, -0.88),
		"enemy_positions": [Vector3(-1.45, 0.0, -10.85), Vector3(2.10, 0.0, -11.95)],
	},
	"hill_a1_trench": {
		"briefing_speaker": "TỔ XUNG KÍCH · 20:25 06/5/1954 HÀO ĐÊM ĐỒI A1",
		"briefing_text": "Tiến dọc chiến hào bùn đỏ diệt 2 lính gác tiền tiêu Pháp, sau đó bò sát đất [Z] trong hố trú ẩn và bấm [B] kích nổ khối 960kg TNT lịch sử! Nhấn [Enter] hoặc Bắn để xuất kích.",
		"victory_title": "KHỐI BỘC PHÁ 960KG TNT ĐỒI A1 ĐÃ NỔ!",
		"victory_summary": "Tiếng nổ rung chuyển Điện Biên Phủ phát lệnh tổng công kích toàn mặt trận đêm 6/5/1954. Toàn tổ xung kích an toàn trong hố trú ẩn!",
		"ally_speaker": "CHIẾN SĨ TIÊN PHONG A1",
		"enemy_speaker": "LÍNH GÁC ĐỒI A1 (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Pháo sáng vừa treo — cúi thấp đầu [C], tiến dọc chiến hào!",
			"Dọn sạch chốt địch rồi bò sát đất [Z] bấm [B] kích nổ 960kg TNT!",
		],
		"enemy_callouts": [
			"Tenez le boyau ! Éclairage fusée !",
			"Mouvement dans la tranchée ! Feu !",
			"Grenade sur le parapet !",
		],
		"tnt_shelter_pos": Vector3(0.05, 0.0, -6.80),
		"ally_pos": Vector3(-0.04, 0.0, -4.45),
		"enemy_positions": [Vector3(0.55, 0.0, -9.20), Vector3(-0.65, 0.0, -13.40)],
	},
	"hill_a1_bunker": {
		"briefing_speaker": "ĐẠI ĐỘI XUNG KÍCH · 05:30 07/5/1954 HẦM NGẦM → ĐỈNH A1",
		"briefing_text": "Vượt cửa hầm bê tông ra bình minh chói lòa, hạ 2 lính phòng ngự đỉnh đồi rồi áp sát đỉnh dốc nhấn [F] cắm lá cờ đỏ sao vàng! Nhấn [Enter] hoặc Bắn để xuất kích.",
		"victory_title": "CỜ ĐỎ SAO VÀNG TUNG BAY TRÊN ĐỈNH ĐỒI A1!",
		"victory_summary": "05:30 sáng 7/5/1954: Cứ điểm then chốt Eliane 2 (Đồi A1) đã hoàn toàn giải phóng, mở toang cửa vào trung tâm Mường Thanh!",
		"ally_speaker": "ĐỒNG ĐỘI XUNG KÍCH A1",
		"enemy_speaker": "PHÒNG THỦ ĐỈNH A1 (FR)",
		"ally_callouts": [
			"Bắn yểm trợ!",
			"Cẩn thận bên trái!",
			"Vượt cửa hầm ra bình minh — coi chừng chói mắt, nép sau bao cát!",
			"Tiến lên đỉnh đồi nhấn [F] cắm cờ chiến thắng!",
		],
		"enemy_callouts": [
			"Ils sortent du bunker ! Feu à volonté !",
			"Tenez la crête ! Ne lâchez rien !",
			"Grenade à l'entrée du bunker !",
		],
		"flag_pos": Vector3(0.62, 0.0, -7.20),
		"ally_pos": Vector3(0.72, 0.0, -5.05),
		"enemy_positions": [Vector3(-2.35, 0.0, -7.80), Vector3(2.45, 0.0, -9.20)],
	},
}

const WEAPON_GLB_CANDIDATES := {
	"WPN_MosinM44": ["wpn_mosin_m44.glb", "mosin_m44.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_MAS36": ["wpn_mas36.glb", "mas36.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_StenMkII": ["wpn_sten_mk2.glb", "sten_mk2.glb"],
	"WPN_MAT49": ["wpn_mat49.glb", "mat49.glb"],
	"WPN_PPSh41": ["wpn_ppsh41.glb", "ppsh41.glb"],
	"WPN_BomBaCang": ["wpn_bom_ba_cang.glb", "bom_ba_cang.glb"],
}

const SURFACE_TAG_NAMES := {
	0: "wood",
	1: "brick",
	2: "sandbag",
	3: "mud",
	4: "concrete",
	5: "armor_steel",
	6: "flesh",
}

@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var sun_light: DirectionalLight3D = $SunOrFlareLight
@onready var world_root: Node3D = $WorldRoot
@onready var dynamic_props_root: Node3D = $DynamicPropsRoot
@onready var player_rig: CharacterBody3D = $PlayerRig
@onready var player_collision: CollisionShape3D = $PlayerRig/PlayerCollision
@onready var harness_pivot: Node3D = $PlayerRig/HarnessPivot
@onready var bodycam_camera: Camera3D = $PlayerRig/HarnessPivot/BodycamCamera
@onready var weapon_mount: Node3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount
@onready var muzzle_socket: Marker3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/MuzzleSocket
@onready var muzzle_flash_light: OmniLight3D = $PlayerRig/HarnessPivot/BodycamCamera/WeaponMount/MuzzleSocket/MuzzleFlashLight
@onready var post_rect: ColorRect = $BodycamOpticsLayer/BodycamPostRect

# CLI & Runtime Config
var assets_dir: String = ""
var initial_scene_key: String = "hill_a1_bunker"
var override_hdri_path: String = ""
var capture_shots_dir: String = ""
var ipc_host: String = "127.0.0.1"
var ipc_port: int = 8056
var ipc_enabled: bool = true
var allow_software_debug: bool = false
var zero_hud_clean: bool = false

# Loaded Data-Driven Weapon Specs (from design/gunplay/data JSON — ZERO hardcoded stats!)
var weapon_specs: Dictionary = {}
var enemy_base_max_hp: float = 100.0
var active_world_key: String = "hill_a1_bunker"
var active_weapon_id: String = "WPN_MosinM44"
var active_glb_path: String = ""
var active_hdri_path: String = ""

# Player Kinematics, Vitals & Optical State
var player_yaw_rad: float = 0.0
var player_pitch_rad: float = 0.0
var spawn_world_pos: Vector3 = Vector3(0.0, 0.0, 2.6)
var spawn_world_yaw_rad: float = 0.0
var spawn_world_pitch_rad: float = 0.0
var stance: int = 0 # 0=Standing, 1=Crouch, 2=Prone
var mouse_delta_accum: Vector2 = Vector2.ZERO
var fire_edge_queued: bool = false
var grenade_edge_queued: bool = false
var interact_edge_queued: bool = false
var tnt_edge_queued: bool = false
var obstruction_alpha: float = 0.0
var muzzle_flash_timer: float = 0.0
var sim_time: float = 0.0
var current_indoor_flag: bool = false
var prev_indoor_flag: bool = false
var current_ev100_est: float = 0.0

# Stage 2 Mission State Machine & Diegetic Combat Tracking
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
var hit_marker_timer: float = 0.0
var hit_marker_lethal: bool = false
var hit_marker_headshot: bool = false
var objective_text: String = ""
var obj_dist: float = 0.0
var interact_prompt: String = ""
var active_speaker: String = ""
var active_callout_text: String = ""
var callout_timer: float = 0.0
var callout_idx: int = 0
var victory_title: String = ""
var victory_summary: String = ""
var grenade_danger: bool = false
var grenade_danger_dist: float = 0.0
var queued_audio_events: Array[Dictionary] = []

# Stage 2 Live Tactical Combatants, Landmarks, Tracers & Explosives (ZERO Primitive Meshes!)
var combatants: Array[Dictionary] = []
var active_tracers: Array[Dictionary] = []
var active_grenades: Array[Dictionary] = []
var active_blast_lights: Array[Dictionary] = []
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

# Comfort & Bodycam Shader State (All 5 P0 Motion-Sickness & Ear-Safety Controls)
var comfort := {
	"distortion_strength": 0.56,
	"ca_scale": 0.65,
	"grain_amount": 0.022,
	"vignette_strength": 0.42,
	"camera_stability": 1.0,
	"rain_intensity": 0.45,
	"mud_splash": 0.0,
	"wound_desat": 0.0,
	"impact_pulse": 0.0,
	"heartbeat_pulse": 0.0,
	"sprint_velocity": 0.0,
	"tinnitus_safe": false,
	"subtitles_enabled": true,
	"fov_deg": 96.0,
}

# Non-Blocking TCP JSON IPC Client -> Native C++20 Combat Daemon (127.0.0.1:8056)
var ipc_peer: StreamPeerTCP = StreamPeerTCP.new()
var ipc_connected: bool = false
var ipc_rx_buffer: String = ""
var ipc_reconnect_cooldown: float = 0.0
var last_sim_state: Dictionary = {}
var remote_keys: Dictionary = {}
var remote_mouse_left: bool = false
var remote_mouse_right: bool = false

# Weapon mount base transform (hipfire vs ADS)
const WEAPON_HIP_POS := Vector3(0.14, -0.16, -0.36)
const WEAPON_ADS_POS := Vector3(0.0, -0.075, -0.28)
const WEAPON_PULLBACK_POS := Vector3(0.06, -0.26, -0.14)
const WEAPON_PULLBACK_ROT_DEG := Vector3(38.0, 22.0, -14.0)


func _ready() -> void:
	rng.seed = 19540507
	_parse_cli_args()
	_verify_hardware_vulkan_adapter()
	_configure_world_environment_and_camera()
	_load_weapon_specs_json()

	if capture_shots_dir != "":
		# Automated Kaggle T4 x2 Multi-World Live Vulkan Screenshot Capture Mode
		# Bypass briefing immediately so clean Bodycam frames capture uninterrupted!
		ipc_enabled = false
		zero_hud_clean = true
		mission_state = "active"
		call_deferred("_run_capture_shots_pipeline")
		return

	zero_hud_clean = false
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
			i += 2
		elif arg.begins_with("--scene="):
			initial_scene_key = arg.substr("--scene=".length())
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

	print("[P54-GODOT] Config | assets_dir=%s | scene=%s | ipc=%s:%d | capture=%s" % [
		assets_dir, initial_scene_key, ipc_host, ipc_port, capture_shots_dir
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
		push_error("[FATAL][P54-VULKAN] CPU software renderer detected (%s)! Hard-aborting to prevent fake llvmpipe output." % adapter_name)
		get_tree().quit(42)


func _configure_world_environment_and_camera() -> void:
	if world_env == null:
		return

	var env: Environment = world_env.environment
	if env == null:
		env = Environment.new()
		world_env.environment = env

	# Exact Godot 4.4 Forward+ Photorealistic Bodycam Pipeline
	env.background_mode = Environment.BG_SKY
	if env.sky == null:
		var sky := Sky.new()
		sky.sky_material = PanoramaSkyMaterial.new()
		sky.radiance_size = Sky.RADIANCE_SIZE_256
		env.sky = sky

	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0

	# Hybrid Real-Time GI + Reflections + Contact AO
	env.sdfgi_enabled = true
	env.sdfgi_use_occlusion = true
	env.sdfgi_read_sky_light = true
	env.sdfgi_bounce_feedback = 0.65
	env.sdfgi_cascades = 4
	env.sdfgi_min_cell_size = 0.20

	env.ssil_enabled = true
	env.ssil_radius = 4.5
	env.ssil_intensity = 1.15

	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.15
	env.ssr_fade_out = 1.8
	env.ssr_depth_tolerance = 0.25

	env.ssao_enabled = true
	env.ssao_radius = 1.25
	env.ssao_intensity = 2.1
	env.ssao_power = 1.6
	env.ssao_detail = 0.6

	# Shadow-Occluded Volumetric Atmosphere with Temporal Reprojection
	env.volumetric_fog_enabled = true
	env.volumetric_fog_temporal_reprojection_enabled = true
	env.volumetric_fog_temporal_reprojection_amount = 0.88
	env.volumetric_fog_anisotropy = 0.68
	env.volumetric_fog_gi_inject = 1.25
	env.volumetric_fog_length = 72.0

	# Subtle Optical Halation Bloom (Doorway Light-Wrap)
	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.42
	env.glow_strength = 0.92
	env.glow_bloom = 0.18
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.glow_hdr_threshold = 1.15
	env.glow_hdr_scale = 1.8

	# Physical 16mm Bodycam CameraAttributes (Sluggish Auto-Exposure + Optical Near DOF)
	var cam_attr := world_env.camera_attributes
	if cam_attr == null:
		cam_attr = CameraAttributesPhysical.new()
		world_env.camera_attributes = cam_attr

	cam_attr.auto_exposure_enabled = true
	cam_attr.auto_exposure_scale = 0.40
	cam_attr.auto_exposure_speed = AUTO_EXPOSURE_SPEED_DOWN
	if cam_attr is CameraAttributesPhysical:
		var phys := cam_attr as CameraAttributesPhysical
		phys.frustum_focal_length = 16.0
		phys.frustum_focus_distance = 5.5
		phys.exposure_aperture = 2.2
		phys.exposure_shutter_speed = 1.0 / 60.0
		phys.auto_exposure_min_exposure_value = -2.0
		phys.auto_exposure_max_exposure_value = 5.5
	elif "dof_blur_near_enabled" in cam_attr:
		cam_attr.set("dof_blur_near_enabled", true)
		cam_attr.set("dof_blur_near_distance", 0.62)
		cam_attr.set("dof_blur_near_transition", 0.35)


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
		assets_dir.path_join("worlds"),
		assets_dir.path_join("glb"),
		assets_dir.path_join("hdri"),
		assets_dir.path_join("hdris"),
		assets_dir.path_join("weapons"),
		assets_dir.path_join("polyhaven"),
	]
	# Pass 1: exact filename match
	for root in search_roots:
		if not DirAccess.dir_exists_absolute(root):
			continue
		for cand in candidates:
			var full := root.path_join(String(cand))
			if FileAccess.file_exists(full):
				return full

	# Pass 2: case-insensitive substring match for versioned Stage 1 exports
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


func load_world(scene_key: String, auto_deploy: bool = false) -> bool:
	# Detach and free previously loaded photogrammetry scene nodes immediately
	for child in world_root.get_children():
		world_root.remove_child(child)
		child.queue_free()
	_clear_dynamic_combat_nodes()

	var cfg: Dictionary = WORLD_CATALOG.get(scene_key, WORLD_CATALOG["hill_a1_bunker"])
	active_world_key = scene_key if WORLD_CATALOG.has(scene_key) else "hill_a1_bunker"

	# 1. Resolve and load real Cycles-baked Photogrammetry .glb scene
	var glb_path := ""
	if scene_key.to_lower().ends_with(".glb") and FileAccess.file_exists(scene_key):
		glb_path = scene_key
	else:
		glb_path = _find_asset_file(cfg["glb_candidates"], [".glb", ".gltf"])

	var loaded_ok := false
	if glb_path != "":
		var gltf_doc := GLTFDocument.new()
		var gltf_state := GLTFState.new()
		var err := gltf_doc.append_from_file(glb_path, gltf_state)
		if err == OK:
			var scene_node: Node = gltf_doc.generate_scene(gltf_state)
			if scene_node != null:
				world_root.add_child(scene_node)
				_post_process_loaded_glb(scene_node)
				active_glb_path = glb_path
				loaded_ok = true
				print("[P54-WORLD] Loaded real photogrammetry GLB: %s" % glb_path)
		else:
			push_error("[P54-WORLD] GLTFDocument.append_from_file failed (%d): %s" % [err, glb_path])
	else:
		push_warning("[P54-WORLD] No .glb found for '%s' under '%s' (waiting for Kaggle Stage 1 photogrammetry export)." % [scene_key, assets_dir])

	# 2. Load real Poly Haven 2K/4K .exr HDRI sky into PanoramaSkyMaterial
	var hdri_path := override_hdri_path if (override_hdri_path != "" and FileAccess.file_exists(override_hdri_path)) else _find_asset_file(cfg["hdri_candidates"], [".exr", ".hdr"])
	_apply_hdri_sky(hdri_path, float(cfg["sky_energy"]))

	# 3. Apply theater atmosphere, directional key light & rain intensity
	if world_env.environment != null:
		world_env.environment.volumetric_fog_density = float(cfg["fog_density"])
		world_env.environment.volumetric_fog_albedo = cfg["fog_albedo"]
	if sun_light != null:
		sun_light.light_energy = float(cfg["sun_energy"])
		sun_light.light_color = cfg["sun_color"]
		sun_light.rotation_degrees = cfg["sun_rot_deg"]

	comfort["rain_intensity"] = float(cfg["rain_intensity"])
	current_indoor_flag = bool(cfg["is_indoor_default"])
	prev_indoor_flag = current_indoor_flag
	current_ev100_est = -1.8 if current_indoor_flag else (3.6 if active_world_key == "hill_a1_bunker" else -0.6)

	# 4. Position PlayerRig at GLB-authored anchor (if exported by Blender) or canonical theater spawn
	var anchor := _find_authored_spawn_or_camera(world_root)
	if anchor != null:
		player_rig.global_position = anchor.global_position
		var fwd := -anchor.global_basis.z
		player_yaw_rad = atan2(-fwd.x, -fwd.z)
		player_pitch_rad = clampf(asin(clampf(fwd.y, -0.95, 0.95)), -1.15, 1.15)
		print("[P54-WORLD] Aligned to GLB anchor '%s' @ %s" % [anchor.name, str(player_rig.global_position)])
	else:
		player_rig.global_position = cfg["spawn_pos"]
		player_yaw_rad = deg_to_rad(float(cfg["spawn_yaw_deg"]))
		player_pitch_rad = deg_to_rad(float(cfg["spawn_pitch_deg"]))

	spawn_world_pos = player_rig.global_position
	spawn_world_yaw_rad = player_yaw_rad
	spawn_world_pitch_rad = player_pitch_rad
	active_weapon_id = String(cfg["default_weapon"])

	# 5. Stage 2 Live Tactical Combatants, Interactive Landmarks & Briefing State
	if capture_shots_dir == "":
		_setup_theater_combatants_and_landmarks()
		_reset_mission_progress("active" if auto_deploy else "briefing")
		if ipc_connected:
			_send_ipc_json({"cmd": "reset_vitals", "weapon_id": active_weapon_id})
	else:
		mission_state = "active"

	_sync_optics_shader_uniforms()
	return loaded_ok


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
		print("[P54-HDRI] Bound real Poly Haven HDRI sky (%dx%d): %s" % [img.get_width(), img.get_height(), hdri_path])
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
		var aabb: AABB = mi.get_aabb()
		var max_dim: float = maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
		var is_soldier_part := _is_baked_soldier_mesh_name(mi.name.to_lower())
		# Perf budget compliance: tiny clutter/rubble (< 35 cm) does not burn shadow pass draw calls
		if max_dim < 0.35 and not is_soldier_part:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			# Generate real Jolt trimesh collider for photogrammetry walls, floors, cover & craters
			# Skip baked 3P soldier visuals so dynamic pose-synced hitboxes own their collision cleanly
			if mi.get_child_count() == 0 and not is_soldier_part:
				mi.create_trimesh_collision()
	elif node is Camera3D:
		# Disable embedded Blender cameras so our 16mm BodycamCamera stays authoritative
		(node as Camera3D).current = false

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


func _equip_weapon_mesh(weapon_id: String) -> void:
	active_weapon_id = weapon_id
	for child in weapon_mount.get_children():
		if child != muzzle_socket:
			weapon_mount.remove_child(child)
			child.queue_free()

	var cands: Array = WEAPON_GLB_CANDIDATES.get(weapon_id, [weapon_id.to_lower() + ".glb"])
	var wpn_glb := _find_asset_file(cands, [".glb", ".gltf"])
	if wpn_glb != "":
		var gltf_doc := GLTFDocument.new()
		var gltf_state := GLTFState.new()
		if gltf_doc.append_from_file(wpn_glb, gltf_state) == OK:
			var wnode: Node = gltf_doc.generate_scene(gltf_state)
			if wnode != null:
				weapon_mount.add_child(wnode)
				print("[P54-WPN] Mounted real high-poly 1P weapon GLB (%s): %s" % [weapon_id, wpn_glb])


# ============================================================================
# Stage 2: Real Clothed GLB Soldier Discovery, Cloning & Mission Landmarks
# (ZERO Primitive Meshes — 100% Real Photogrammetry GLB Soldiers & Lights!)
# ============================================================================
func _clear_dynamic_combat_nodes() -> void:
	combatants.clear()
	active_tracers.clear()
	active_grenades.clear()
	active_blast_lights.clear()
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


func _collect_glb_soldiers_and_landmarks(
	node: Node,
	soldier_groups: Dictionary,
	group_meta: Dictionary
) -> void:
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
		return {"valid": false, "feet": Vector3.ZERO, "height": 1.65}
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
		# Preserve anatomical skin & rifle materials; tint uniform cloth slightly cooler French HBT slate
		if low.contains("uniform") or low.contains("jacket") or low.contains("trousers") or low.contains("helmet") or low.contains("webbing"):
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


func _register_combatant_pivot(
	cid: String,
	faction: String,
	is_enemy: bool,
	pivot: Node3D,
	soldier_height: float
) -> Dictionary:
	# Attach dedicated pose-synced hitbox (invisible CapsuleShape3D collision — ZERO visible primitives!)
	var hitbox := StaticBody3D.new()
	hitbox.name = ("EnemyHitbox_%s_FrenchSoldier" % cid) if is_enemy else ("AllyHitbox_%s_Soldier" % cid)
	hitbox.set_meta("combatant_id", cid)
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

	# Attach warm tungsten muzzle-flash OmniLight3D (visible briefly on burst fire)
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

	var entry := {
		"id": cid,
		"faction": faction,
		"is_enemy": is_enemy,
		"pivot": pivot,
		"hitbox": hitbox,
		"collision_shape": col_shape,
		"muzzle_light": mlight,
		"base_pos": pivot.global_position,
		"base_yaw": pivot.rotation.y,
		"soldier_height": soldier_height,
		"hp": enemy_base_max_hp,
		"max_hp": enemy_base_max_hp,
		"alive": true,
		"collapse_alpha": 0.0,
		"suppressed_timer": 0.0,
		"crouch_alpha": 0.0,
		"muzzle_flash_timer": 0.0,
		"los_detect_timer": 0.0,
		"fire_cooldown": rng.randf_range(1.2, 2.4),
		"burst_remaining": 0,
		"burst_timer": 0.0,
		"first_shot_taken": false,
		"grenade_cooldown": rng.randf_range(13.0, 19.0),
		"callout_cooldown": rng.randf_range(5.0, 9.0),
	}
	combatants.append(entry)
	return entry


func _setup_theater_combatants_and_landmarks() -> void:
	_ensure_tracer_renderer()
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])

	# Set canonical Godot Y-up landmark anchors before GLB node overrides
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
		print("[P54-MISSION] Discovered GLB M8 Greyhound @ %s" % str(discovered_m8_pos))

	if not discovered_flag_nodes.is_empty():
		var fpos := Vector3.ZERO
		for fn in discovered_flag_nodes:
			fpos += fn.global_position
			discovered_flag_base_ys.append(fn.position.y)
		discovered_flag_pos = fpos / float(discovered_flag_nodes.size())
		# Ground flag objective marker if baked vertices sit in world coordinates around origin
		if discovered_flag_pos.length() < 0.25:
			discovered_flag_pos = meta.get("flag_pos", Vector3(0.62, 0.0, -7.20))
			discovered_flag_pos.y = _sample_ground_y(discovered_flag_pos, 0.0)
		print("[P54-MISSION] Discovered GLB Victory Flag (%d meshes) @ %s" % [discovered_flag_nodes.size(), str(discovered_flag_pos)])
	else:
		discovered_flag_pos.y = _sample_ground_y(discovered_flag_pos, 0.0)

	# Group real 3P clothed GLB soldier meshes into poseable pivots!
	var clothed_template_pivot: Node3D = null
	var clothed_template_height: float = 1.48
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
		_register_combatant_pivot(String(gkey), faction, is_enemy, pivot, sheight)
		if clothed_template_pivot == null:
			clothed_template_pivot = pivot
			clothed_template_height = sheight
		if is_enemy:
			enemy_count += 1
		else:
			ally_count += 1
		print("[P54-AI] Bound real 3P clothed GLB soldier '%s' (%s, h=%.2fm) @ %s" % [
			String(gkey), faction, sheight, str(feet_pos)
		])

	# Clone real clothed GLB meshes (or attach world anchor if GLB absent) for tactical enemy positions
	var desired_enemies: Array = meta.get("enemy_positions", [])
	var clone_idx := 0
	while enemy_count < desired_enemies.size():
		var target_pos: Vector3 = desired_enemies[clone_idx]
		clone_idx += 1
		target_pos.y = _sample_ground_y(target_pos, 0.0)
		var enemy_pivot: Node3D = null
		var sheight := clothed_template_height
		if clothed_template_pivot != null:
			enemy_pivot = clothed_template_pivot.duplicate() as Node3D
			_strip_cloned_attachments(enemy_pivot)
			_tint_cloned_enemy_uniform(enemy_pivot)
			enemy_pivot.name = "Combatant_FR_Tactical_%d" % enemy_count
			dynamic_props_root.add_child(enemy_pivot)
			enemy_pivot.global_position = target_pos
		else:
			# Zero-primitive fallback anchor when GLB assets are not yet mounted
			enemy_pivot = Node3D.new()
			enemy_pivot.name = "Combatant_FR_Anchor_%d" % enemy_count
			dynamic_props_root.add_child(enemy_pivot)
			enemy_pivot.global_position = target_pos
			sheight = 1.68

		var to_spawn := spawn_world_pos - target_pos
		to_spawn.y = 0.0
		if to_spawn.length() > 0.1:
			enemy_pivot.rotation.y = atan2(-to_spawn.x, -to_spawn.z)
		_register_combatant_pivot("fr_tactical_%d" % enemy_count, "FR", true, enemy_pivot, sheight)
		enemy_count += 1
		print("[P54-AI] Deployed tactical enemy #%d (cloned_glb=%s) @ %s" % [
			enemy_count, str(clothed_template_pivot != null), str(target_pos)
		])

	# Ensure at least 1 friendly squad ally anchor exists for Vietnamese tactical callouts
	if ally_count == 0:
		var ally_pos: Vector3 = meta.get("ally_pos", Vector3(-1.8, 0.0, -2.5))
		ally_pos.y = _sample_ground_y(ally_pos, 0.0)
		var ally_pivot := Node3D.new()
		ally_pivot.name = "Combatant_VM_AllyAnchor"
		dynamic_props_root.add_child(ally_pivot)
		ally_pivot.global_position = ally_pos
		_register_combatant_pivot("vm_ally_0", "VM", false, ally_pivot, 1.55)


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
	hit_marker_timer = 0.0
	hit_marker_lethal = false
	hit_marker_headshot = false
	grenade_danger = false
	grenade_danger_dist = 0.0
	victory_title = ""
	victory_summary = ""
	callout_timer = 0.0
	callout_idx = 0
	active_speaker = String(meta["briefing_speaker"])
	active_callout_text = String(meta["briefing_text"])

	# Reset player transform & stance
	player_rig.global_position = spawn_world_pos
	player_rig.velocity = Vector3.ZERO
	player_yaw_rad = spawn_world_yaw_rad
	player_pitch_rad = spawn_world_pitch_rad
	stance = 0
	_update_collision_stance()

	# Clear transient projectiles/blasts and restore all combatants & landmarks
	active_tracers.clear()
	for gr in active_grenades:
		var gl: Variant = gr.get("light", null)
		if gl is Node and is_instance_valid(gl):
			(gl as Node).queue_free()
	active_grenades.clear()
	for bl in active_blast_lights:
		var lnode: Variant = bl.get("light", null)
		if lnode is Node and is_instance_valid(lnode):
			(lnode as Node).queue_free()
	active_blast_lights.clear()

	for c in combatants:
		c["hp"] = float(c["max_hp"])
		c["alive"] = true
		c["collapse_alpha"] = 0.0
		c["suppressed_timer"] = 0.0
		c["crouch_alpha"] = 0.0
		c["muzzle_flash_timer"] = 0.0
		c["los_detect_timer"] = 0.0
		c["fire_cooldown"] = rng.randf_range(1.4, 2.6)
		c["burst_remaining"] = 0
		c["burst_timer"] = 0.0
		c["first_shot_taken"] = false
		c["grenade_cooldown"] = rng.randf_range(13.0, 20.0)
		var pivot := c["pivot"] as Node3D
		if pivot != null and is_instance_valid(pivot):
			pivot.global_position = c["base_pos"]
			pivot.rotation = Vector3(0.0, float(c["base_yaw"]), 0.0)
		var col := c["collision_shape"] as CollisionShape3D
		if col != null and is_instance_valid(col):
			col.disabled = false
		var ml := c["muzzle_light"] as OmniLight3D
		if ml != null and is_instance_valid(ml):
			ml.visible = false

	# Restore Flag & M8 visual states on restart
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
		"text": active_callout_text,
	})
	_update_objective_and_prompt()
	mission_state_changed.emit(mission_state, active_world_key)
	print("[P54-MISSION] Deployed into ACTIVE combat (%s)" % active_world_key)


func _restart_current_mission() -> void:
	var cfg: Dictionary = WORLD_CATALOG.get(active_world_key, WORLD_CATALOG["hill_a1_bunker"])
	active_weapon_id = String(cfg["default_weapon"])
	_equip_weapon_mesh(active_weapon_id)
	_reset_mission_progress("active")
	_send_ipc_json({"cmd": "reset_vitals", "weapon_id": active_weapon_id})
	print("[P54-MISSION] Instant restart -> ACTIVE (%s, weapon=%s)" % [active_world_key, active_weapon_id])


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
	if queued_audio_events.size() < 24:
		queued_audio_events.append(ev)


func _set_node_lights_enabled(node: Node, enabled: bool) -> void:
	if node is Light3D:
		(node as Light3D).visible = enabled
	for child in node.get_children():
		_set_node_lights_enabled(child, enabled)


# ============================================================================
# Native C++20 Combat Daemon TCP JSON IPC (127.0.0.1:8056)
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
			print("[P54-IPC] Connected to Native C++20 Combat Daemon at %s:%d" % [ipc_host, ipc_port])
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
		"start":
			if mission_state == "briefing":
				_deploy_from_briefing()
			elif mission_state == "victory" or mission_state == "defeat":
				_restart_current_mission()
		"enter":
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
			# Strict Historical Era-Lock even on remote IPC weapon commands!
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
			if bodycam_camera != null and comfort.has("fov_deg"):
				bodycam_camera.fov = clampf(float(comfort["fov_deg"]), 75.0, 110.0)
		"tnt":
			if active_world_key != "hanoi_1946" and mission_state == "active":
				tnt_edge_queued = true
				_trigger_tnt960_feedback()


# ============================================================================
# Input, Physics, Wall-Obstruction Pullback & True Muzzle Ballistics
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
		# Strict Historical Era-Lock: 960kg underground TNT charge exists ONLY on Hill A1 1954!
		if active_world_key != "hanoi_1946" and mission_state == "active":
			tnt_edge_queued = true
			_trigger_tnt960_feedback()
	elif event.is_action_pressed("weapon_1"):
		# Strict Historical Era-Lock: 1946 Hanoi = MAS-36 | 1954 Hill A1 = Mosin-Nagant M44
		_request_weapon_equip("WPN_MAS36" if active_world_key == "hanoi_1946" else "WPN_MosinM44")
	elif event.is_action_pressed("weapon_2"):
		# Strict Historical Era-Lock: 1946 Hanoi = Sten Mk II | 1954 Hill A1 = PPSh-41
		_request_weapon_equip("WPN_StenMkII" if active_world_key == "hanoi_1946" else "WPN_PPSh41")
	elif event.is_action_pressed("weapon_3"):
		# Strict Historical Era-Lock: 1946 Hanoi = Sten Mk II | 1954 Hill A1 = MAT-49
		_request_weapon_equip("WPN_StenMkII" if active_world_key == "hanoi_1946" else "WPN_MAT49")
	elif event.is_action_pressed("weapon_4"):
		# Strict Historical Era-Lock: 1946 Hanoi = Bom Ba Cang (Lunge Mine) | 1954 Hill A1 = MAS-36
		_request_weapon_equip("WPN_BomBaCang" if active_world_key == "hanoi_1946" else "WPN_MAS36")


func _request_weapon_equip(weapon_id: String) -> void:
	_equip_weapon_mesh(weapon_id)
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


func _physics_process(delta: float) -> void:
	if capture_shots_dir != "":
		return

	var dt := clampf(delta, 0.004, 0.05)
	sim_time += dt
	_poll_ipc(dt)

	var is_active := (mission_state == "active")
	if is_active:
		mission_elapsed += dt
		if spawn_grace_timer > 0.0:
			spawn_grace_timer = maxf(0.0, spawn_grace_timer - dt)

	# 1. Measure real 3D Wall-Obstruction distance along barrel forward vector (cm)
	var wall_dist_cm := _measure_wall_obstruction_cm()

	# 2. Gather local + remote browser input packet (combat actions paused during briefing/end)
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

	# Handle Bom Ba Cang LMB close-assault trigger directly when active in Hanoi 1946
	if is_active and active_weapon_id == "WPN_BomBaCang" and (fire_edge_queued or remote_mouse_left):
		if _try_hanoi_bom_ba_cang_assault():
			fire_edge_queued = false
			remote_mouse_left = false

	# Handle contextual [F] Interact & offline grenade/fire when active
	if is_active and interact_edge_queued:
		_handle_mission_interact()
	if is_active and not ipc_connected:
		if fire_edge_queued and obstruction_alpha < 0.72 and active_weapon_id != "WPN_BomBaCang":
			_execute_muzzle_ballistic_shot()
		if grenade_edge_queued:
			_throw_player_grenade()
		_tick_offline_vitals(dt, bandage_held)

	# 3. Tick Stage 2 Live Tactical Enemy & Ally AI, Tracers, Grenades & Objectives
	if is_active:
		_tick_combatants_ai(dt)
		_tick_active_grenades(dt)
		_tick_ally_callouts(dt)
	_tick_visual_tracers_and_blasts(dt)
	_tick_flag_raise_animation(dt)
	_update_objective_and_prompt()

	# 4. Stream tick + mission telemetry + spatial audio events to C++20 Combat Daemon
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
			"player_pos": [player_rig.global_position.x, player_rig.global_position.y, player_rig.global_position.z],
			"muzzle_pos": [muzzle_pos.x, muzzle_pos.y, muzzle_pos.z],
			"muzzle_dir": [muzzle_dir.x, muzzle_dir.y, muzzle_dir.z],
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
				"grenade_danger": grenade_danger,
				"grenade_dist": snappedf(grenade_danger_dist, 0.1),
				"damage_flash": snappedf(damage_flash, 0.01),
				"hit_marker": hit_marker_timer > 0.0,
				"hit_lethal": hit_marker_lethal,
				"hit_headshot": hit_marker_headshot,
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
		# Local offline fallback kinematics when daemon is not attached
		player_yaw_rad -= deg_to_rad(look_yaw_deg)
		player_pitch_rad = clampf(player_pitch_rad + deg_to_rad(look_pitch_deg), -1.18, 1.18)

	fire_edge_queued = false
	grenade_edge_queued = false
	interact_edge_queued = false
	tnt_edge_queued = false

	# 5. Apply C++20 Free-Aim torso overflow, True-FP IK harness, Spring Recoil & Pullback
	_apply_movement_and_bodycam_kinematics(dt, move_fwd, move_right, sprint_held, wall_dist_cm)
	_update_asymmetric_auto_exposure()
	_decay_transient_fx(dt)
	_sync_optics_shader_uniforms()


func _measure_wall_obstruction_cm() -> float:
	var pullback_cm := 65.0
	if weapon_specs.has(active_weapon_id):
		pullback_cm = float(weapon_specs[active_weapon_id].get("ObstructionPullbackCm", 65.0))
	var ray_len_m := clampf(pullback_cm * 0.01, 0.35, 0.85)
	var origin := harness_pivot.global_position
	var fwd := -bodycam_camera.global_basis.z.normalized()
	var query := PhysicsRayQueryParameters3D.create(origin, origin + fwd * ray_len_m)
	query.exclude = [player_rig.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return -1.0
	var hit_pos: Vector3 = hit["position"]
	return origin.distance_to(hit_pos) * 100.0


func _apply_movement_and_bodycam_kinematics(dt: float, move_fwd: float, move_right: float, sprint_held: bool, wall_dist_cm: float) -> void:
	# Apply C++20 Free-Aim overflow torso turn
	if last_sim_state.has("torso_turn_yaw_deg"):
		player_yaw_rad -= deg_to_rad(float(last_sim_state["torso_turn_yaw_deg"]))
	if last_sim_state.has("torso_turn_pitch_deg"):
		player_pitch_rad = clampf(player_pitch_rad + deg_to_rad(float(last_sim_state["torso_turn_pitch_deg"])), -1.18, 1.18)

	# Grounded Jolt Physics 3D locomotion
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

	var sprint_ratio := clampf(Vector2(player_rig.velocity.x, player_rig.velocity.z).length() / 4.9, 0.0, 1.0)
	comfort["sprint_velocity"] = sprint_ratio if sprint_held else sprint_ratio * 0.25

	# Authoritative True-FP Bodycam Harness & Camera Punch from C++20 IK + SpringRecoil
	var default_h := HARNESS_STAND_HEIGHT_M if stance == 0 else (1.05 if stance == 1 else 0.36)
	var harness_h_m := float(last_sim_state.get("harness_height_cm", default_h * 100.0)) * 0.01
	var landing_dip_m := float(last_sim_state.get("landing_dip_cm", 0.0)) * 0.01
	var lean_lat_m := float(last_sim_state.get("lean_lateral_cm", 0.0)) * 0.01
	var lean_roll_deg := float(last_sim_state.get("lean_roll_deg", 0.0))
	var cam_bob := Vector3(
		float(last_sim_state.get("cam_bob_y_cm", 0.0)) * 0.01,
		float(last_sim_state.get("cam_bob_z_cm", 0.0)) * 0.01,
		-float(last_sim_state.get("cam_bob_x_cm", 0.0)) * 0.01
	)
	var ads_alpha := clampf(float(last_sim_state.get("ads_alpha", 0.0)), 0.0, 1.0)

	# Smoothly blend chest-harness mount (142cm, +8cm right) -> ADS iron-sight eye (165cm, 0cm)
	var target_h := lerpf(harness_h_m, ADS_EYE_HEIGHT_M if stance == 0 else harness_h_m + 0.10, ads_alpha)
	var target_right := lerpf(HARNESS_STAND_RIGHT_M, 0.0, ads_alpha)
	harness_pivot.position = Vector3(target_right + lean_lat_m, target_h + landing_dip_m, 0.0) + cam_bob
	harness_pivot.rotation = Vector3(0.0, player_yaw_rad, 0.0)

	var cam_punch_pitch := deg_to_rad(float(last_sim_state.get("cam_rot_pitch_deg", 0.0)) * 0.45)
	var cam_punch_yaw := deg_to_rad(float(last_sim_state.get("cam_rot_yaw_deg", 0.0)) * 0.45)
	var cam_punch_roll := deg_to_rad(float(last_sim_state.get("cam_rot_roll_deg", 0.0)) * 0.65 - lean_roll_deg)
	bodycam_camera.rotation = Vector3(player_pitch_rad + cam_punch_pitch, -cam_punch_yaw, cam_punch_roll)

	# Smooth Wall-Obstruction Pullback (High-Ready / Low-Ready compression against brick walls!)
	var pullback_cm := 65.0
	if weapon_specs.has(active_weapon_id):
		pullback_cm = float(weapon_specs[active_weapon_id].get("ObstructionPullbackCm", 65.0))
	var target_obs := 0.0
	if wall_dist_cm >= 0.0 and wall_dist_cm < pullback_cm:
		target_obs = clampf(1.0 - (wall_dist_cm / maxf(pullback_cm, 1.0)), 0.0, 1.0)
	obstruction_alpha = lerpf(obstruction_alpha, target_obs, clampf(dt * 14.0, 0.0, 1.0))

	# 6-DOF Weapon Pose: Free-Aim Deadzone + 2nd-Order Spring Recoil + ADS + Wall Pullback
	var recoil_pos := Vector3(
		float(last_sim_state.get("weapon_loc_y_cm", 0.0)) * 0.01,
		float(last_sim_state.get("weapon_loc_z_cm", 0.0)) * 0.01,
		-float(last_sim_state.get("weapon_loc_x_cm", 0.0)) * 0.01
	)
	var base_wpn_pos := WEAPON_HIP_POS.lerp(WEAPON_ADS_POS, ads_alpha)
	weapon_mount.position = base_wpn_pos.lerp(WEAPON_PULLBACK_POS, obstruction_alpha) + recoil_pos

	var free_yaw := deg_to_rad(float(last_sim_state.get("free_aim_yaw_deg", 0.0)))
	var free_pitch := deg_to_rad(float(last_sim_state.get("free_aim_pitch_deg", 0.0)))
	var wpn_rot := Vector3(
		free_pitch + deg_to_rad(float(last_sim_state.get("weapon_rot_pitch_deg", 0.0))),
		-free_yaw - deg_to_rad(float(last_sim_state.get("weapon_rot_yaw_deg", 0.0))),
		deg_to_rad(float(last_sim_state.get("weapon_rot_roll_deg", 0.0)))
	)
	var pullback_rot := Vector3(
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.x),
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.y),
		deg_to_rad(WEAPON_PULLBACK_ROT_DEG.z)
	)
	weapon_mount.rotation = wpn_rot.lerp(pullback_rot, obstruction_alpha)


func _apply_cpp_sim_events(st: Dictionary) -> void:
	# Sync real player HP, bleed, bandages & suppression from C++20 HealthSuppression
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
		if int(st.get("fired_shot", 0)) != 0 and obstruction_alpha < 0.72:
			if active_weapon_id == "WPN_BomBaCang":
				_try_hanoi_bom_ba_cang_assault()
			else:
				_execute_muzzle_ballistic_shot()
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
	print("[P54-MISSION] Player DEFEATED on %s — press [Enter] to restart." % active_world_key)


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
	print("[P54-MISSION] VICTORY on %s (%s)!" % [active_world_key, victory_title])


# ============================================================================
# Stage 2: True Muzzle Ballistics, Enemy Suppression, Wall-Bangs & Hit Eval
# ============================================================================
func _point_to_segment_dist(pt: Vector3, seg_a: Vector3, seg_b: Vector3) -> float:
	var ab := seg_b - seg_a
	var len_sq := ab.length_squared()
	if len_sq < 1e-6:
		return pt.distance_to(seg_a)
	var t := clampf((pt - seg_a).dot(ab) / len_sq, 0.0, 1.0)
	return pt.distance_to(seg_a + ab * t)


func _execute_muzzle_ballistic_shot() -> void:
	# STRICT MUZZLE BALLISTICS: bullets fire ONLY from 3D MuzzleSocket forward vector!
	var muzzle_pos := muzzle_socket.global_position
	var muzzle_dir := -muzzle_socket.global_basis.z.normalized()
	muzzle_flash_timer = 0.045
	muzzle_flash_light.visible = true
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
		"indoor": current_indoor_flag,
		"loudness_db": loudness_db,
	})

	# Swept physical forward ray + reverse exit-trace thickness measurement for C++20 BallisticsSolver
	var max_range_m := 180.0
	var ray_end := muzzle_pos + muzzle_dir * max_range_m
	var space := get_world_3d().direct_space_state
	var fwd_query := PhysicsRayQueryParameters3D.create(muzzle_pos, ray_end)
	fwd_query.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(fwd_query)

	var tracer_end := ray_end
	if not hit.is_empty():
		var hit_pos: Vector3 = hit["position"]
		tracer_end = hit_pos
		var dist_m := muzzle_pos.distance_to(hit_pos)
		# Probe real wall thickness via backward exit-trace (30 cm max small-arms cover probe)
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
		var hit_soldier_height := 1.65
		if collider_obj is Node and (collider_obj as Node).has_meta("combatant_id"):
			if bool((collider_obj as Node).get_meta("is_enemy", false)):
				target_enemy_id = String((collider_obj as Node).get_meta("combatant_id", ""))
			hit_soldier_height = float((collider_obj as Node).get_meta("soldier_height", 1.65))

		# Real surface material classification matching C++20 BallisticsSolver SurfaceType enum:
		# 0=Wood, 1=Brick_Masonry(14cm), 2=Sandbag_Wet, 3=Clay_Mud, 4=Concrete, 5=Armor_Steel, 6=Flesh
		var surface_type := 1
		if target_enemy_id != "" or cname.contains("soldier") or cname.contains("enemy") or cname.contains("french") or cname.contains("body"):
			surface_type = 6
		elif cname.contains("wood") or cname.contains("plank") or cname.contains("crate") or cname.contains("door") or cname.contains("shutter") or cname.contains("duckboard") or cname.contains("table") or cname.contains("chair"):
			surface_type = 0
		elif cname.contains("sandbag") or cname.contains("bag"):
			surface_type = 2
		elif cname.contains("mud") or cname.contains("clay") or cname.contains("trench") or cname.contains("terrain"):
			surface_type = 3
		elif cname.contains("concrete") or cname.contains("bunker") or cname.contains("stone"):
			surface_type = 4
		elif cname.contains("m8") or cname.contains("barrel") or cname.contains("metal") or cname.contains("iron"):
			surface_type = 5

		# Real Headshot (2) vs Torso (1) vs Limb (0) classification by hit height on soldier collider
		var hit_zone := 1
		if surface_type == 6 and collider_obj is Node3D:
			var rel_y := hit_pos.y - (collider_obj as Node3D).global_position.y
			var head_threshold := 1.38 if hit_soldier_height >= 1.65 else hit_soldier_height * 0.76
			var limb_threshold := 0.72 if hit_soldier_height >= 1.65 else hit_soldier_height * 0.38
			if rel_y >= head_threshold:
				hit_zone = 2  # Headshot (instant 1-shot lethal)
			elif rel_y < limb_threshold:
				hit_zone = 0  # Limb hit

		_push_audio_event({
			"type": "impact_surface",
			"surface_type": surface_type,
			"surface_tag": String(SURFACE_TAG_NAMES.get(surface_type, "brick")),
			"dist": snappedf(dist_m, 0.1),
		})

		if ipc_connected:
			_send_ipc_json({
				"cmd": "eval_ballistic_hit",
				"surface_type": surface_type,
				"wall_thickness_cm": thickness_cm,
				"distance_m": dist_m,
				"hit_zone": hit_zone,
				"hit_pos": [hit_pos.x, hit_pos.y, hit_pos.z],
				"muzzle_dir": [muzzle_dir.x, muzzle_dir.y, muzzle_dir.z],
				"target_enemy_id": target_enemy_id,
			})
		elif target_enemy_id != "":
			var dmg := _compute_fallback_weapon_damage(hit_zone, dist_m)
			_apply_enemy_damage(target_enemy_id, dmg, hit_zone)

	# Spawn crisp player muzzle tracer streak & suppress any enemy within 1.8m of bullet path!
	_spawn_tracer_streak(muzzle_pos + muzzle_dir * 0.25, tracer_end, false)
	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			var pivot := c["pivot"] as Node3D
			var chest_pos := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.60, 0.0)
			if _point_to_segment_dist(chest_pos, muzzle_pos, tracer_end) <= ENEMY_SUPPRESS_RADIUS_M:
				c["suppressed_timer"] = ENEMY_SUPPRESS_DURATION_S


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
	var surface_type := int(res.get("surface_type", 1))
	var hit_zone := int(res.get("hit_zone", 1))
	var outcome := int(res.get("outcome", 0))
	var retained_energy := float(res.get("retained_energy", 0.0))
	var dmg := float(res.get("damage_at_range", 0.0))

	if target_enemy_id != "":
		# Authoritative C++20 TTK: Headshot (hit_zone==2) = guaranteed 1-shot kill; Torso = 1-2 shots by caliber
		if hit_zone == 2:
			dmg = maxf(dmg, enemy_base_max_hp * 1.5)
		elif hit_zone == 1 and dmg > 0.0 and dmg < 52.0:
			# Close/mid-range center-mass vital lethality so 9mm/7.62x25mm SMGs drop enemies in 2 torso shots
			dmg = maxf(dmg * 1.38, 52.0)
		_apply_enemy_damage(target_enemy_id, dmg, hit_zone)
		return

	# Wall-Bang Penetration: if C++20 BallisticsSolver reports Penetrated (outcome==1) through cover,
	# continue physical exit ray to hit enemies taking cover behind thin 14cm brick/wood!
	if surface_type != 6 and outcome == 1 and retained_energy >= 0.15:
		var hp_arr: Variant = res.get("hit_pos", null)
		var md_arr: Variant = res.get("muzzle_dir", null)
		var thick_cm := float(res.get("wall_thickness_cm", 14.0))
		if hp_arr is Array and md_arr is Array and (hp_arr as Array).size() == 3 and (md_arr as Array).size() == 3:
			var entry_pos := Vector3(float(hp_arr[0]), float(hp_arr[1]), float(hp_arr[2]))
			var dir := Vector3(float(md_arr[0]), float(md_arr[1]), float(md_arr[2])).normalized()
			var exit_start := entry_pos + dir * (thick_cm * 0.01 + 0.04)
			var space := get_world_3d().direct_space_state
			var q2 := PhysicsRayQueryParameters3D.create(exit_start, exit_start + dir * 45.0)
			q2.exclude = [player_rig.get_rid()]
			var h2 := space.intersect_ray(q2)
			if not h2.is_empty():
				var c2: Object = h2.get("collider", null)
				if c2 is Node and (c2 as Node).has_meta("combatant_id") and bool((c2 as Node).get_meta("is_enemy", false)):
					var eid2 := String((c2 as Node).get_meta("combatant_id", ""))
					var wallbang_dmg := maxf(dmg, _compute_fallback_weapon_damage(1, 15.0) * retained_energy)
					_apply_enemy_damage(eid2, wallbang_dmg, 1)


func _apply_enemy_damage(enemy_id: String, dmg: float, hit_zone: int) -> void:
	for c in combatants:
		if String(c["id"]) != enemy_id or not bool(c["alive"]):
			continue
		shots_hit += 1
		var final_dmg := dmg
		if hit_zone == 2:
			final_dmg = maxf(final_dmg, float(c["max_hp"]) * 1.5)
		c["hp"] = maxf(0.0, float(c["hp"]) - final_dmg)
		c["suppressed_timer"] = ENEMY_SUPPRESS_DURATION_S
		hit_marker_timer = 0.22
		hit_marker_headshot = (hit_zone == 2)
		var lethal := float(c["hp"]) <= 0.0
		hit_marker_lethal = lethal
		_push_audio_event({
			"type": "hit_confirm",
			"headshot": hit_marker_headshot,
			"lethal": lethal,
		})
		if lethal:
			_kill_enemy(c)
		return


func _kill_enemy(c: Dictionary) -> void:
	if not bool(c["alive"]):
		return
	c["alive"] = false
	c["hp"] = 0.0
	c["muzzle_flash_timer"] = 0.0
	var ml := c["muzzle_light"] as OmniLight3D
	if ml != null and is_instance_valid(ml):
		ml.visible = false
	var col := c["collision_shape"] as CollisionShape3D
	if col != null and is_instance_valid(col):
		col.disabled = true
	kills += 1
	var ec := _count_enemies()
	print("[P54-COMBAT] Neutralized enemy '%s' | kills=%d | remaining=%d" % [
		String(c["id"]), kills, int(ec["alive"])
	])
	if int(ec["alive"]) == 0:
		var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
		active_speaker = String(meta.get("ally_speaker", "ĐỒNG ĐỘI"))
		if active_world_key == "hanoi_1946":
			active_callout_text = "Hạ sạch bộ binh Pháp rồi! Đổi [4] Bom Ba Càng áp sát xe thiết giáp M8!"
		elif active_world_key == "hill_a1_trench":
			active_callout_text = "Tiền tiêu địch đã sạch! Tiến tới hố trú ẩn, bò sát đất [Z] rồi bấm [B] kích nổ 960kg TNT!"
		else:
			active_callout_text = "Đỉnh Đồi A1 đã sạch bóng địch! Tiến lên đỉnh dốc nhấn [F] cắm cờ đỏ sao vàng!"
		_push_audio_event({"type": "callout_vi", "speaker": active_speaker, "text": active_callout_text})


# ============================================================================
# Stage 2: Live Tactical Enemy & Friendly Squad AI + Incoming OF-37 Grenades
# ============================================================================
func _tick_combatants_ai(dt: float) -> void:
	var player_eye := harness_pivot.global_position
	var space := get_world_3d().direct_space_state

	for c in combatants:
		var pivot := c["pivot"] as Node3D
		if pivot == null or not is_instance_valid(pivot):
			continue

		# Smooth clean body collapse onto floor when neutralized (rotation.x = -PI / 2)
		if not bool(c["alive"]):
			var ca := minf(1.0, float(c["collapse_alpha"]) + dt * 3.8)
			c["collapse_alpha"] = ca
			pivot.rotation.x = lerpf(0.0, -PI * 0.5, ca)
			var base_p: Vector3 = c["base_pos"]
			pivot.global_position.y = lerpf(base_p.y, base_p.y + 0.14, ca)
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

		# Friendly Squad Ally covering fire (keeps battlefield alive without stealing kills)
		if not bool(c["is_enemy"]):
			var fc_ally := float(c["fire_cooldown"]) - dt
			c["fire_cooldown"] = fc_ally
			if fc_ally <= 0.0:
				c["fire_cooldown"] = rng.randf_range(3.2, 5.4)
				var live_enemy := _find_nearest_live_enemy(pivot.global_position)
				if not live_enemy.is_empty():
					var epiv := live_enemy["pivot"] as Node3D
					var muzzle_a := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.68, 0.0)
					var aim_pt := epiv.global_position + Vector3(rng.randf_range(-0.9, 0.9), 1.1, rng.randf_range(-0.9, 0.9))
					_spawn_tracer_streak(muzzle_a, aim_pt, false)
					c["muzzle_flash_timer"] = 0.05
					var ml_a := c["muzzle_light"] as OmniLight3D
					if ml_a != null and is_instance_valid(ml_a):
						ml_a.visible = true
			continue

		# --- Tactical Enemy AI ---
		var sup_t := maxf(0.0, float(c["suppressed_timer"]) - dt)
		c["suppressed_timer"] = sup_t
		var is_suppressed := sup_t > 0.0

		# Smooth suppression duck/crouch behind cover
		var target_crouch := 1.0 if is_suppressed else 0.0
		var cr := lerpf(float(c["crouch_alpha"]), target_crouch, clampf(dt * 8.0, 0.0, 1.0))
		c["crouch_alpha"] = cr
		var base_pos: Vector3 = c["base_pos"]
		pivot.global_position.y = base_pos.y - cr * 0.34
		pivot.rotation.x = cr * 0.22

		# Rotate horizontally toward player
		var to_player := player_eye - pivot.global_position
		var horiz := Vector3(to_player.x, 0.0, to_player.z)
		var dist_m := to_player.length()
		if horiz.length() > 0.2:
			var desired_yaw := atan2(-horiz.x, -horiz.z)
			pivot.rotation.y = lerp_angle(pivot.rotation.y, desired_yaw, clampf(dt * 4.5, 0.0, 1.0))

		# Real 3D Line-of-Sight check (no shooting through solid concrete/brick walls!)
		var enemy_eye := pivot.global_position + Vector3(0.0, float(c["soldier_height"]) * 0.78, 0.0)
		var has_los := false
		if dist_m <= 42.0 and space != null:
			var los_q := PhysicsRayQueryParameters3D.create(enemy_eye, player_eye)
			var hitbox_node := c["hitbox"] as StaticBody3D
			var excludes: Array[RID] = [player_rig.get_rid()]
			if hitbox_node != null:
				excludes.append(hitbox_node.get_rid())
			los_q.exclude = excludes
			var los_hit := space.intersect_ray(los_q)
			has_los = los_hit.is_empty()

		# Human perception delay (ZERO instant aimbot snapping!)
		if has_los and not is_suppressed:
			c["los_detect_timer"] = minf(2.0, float(c["los_detect_timer"]) + dt)
		else:
			c["los_detect_timer"] = maxf(0.0, float(c["los_detect_timer"]) - dt * 0.8)

		# Suppressed or waiting on spawn grace -> hold fire
		if is_suppressed or spawn_grace_timer > 0.0:
			c["burst_remaining"] = 0
			continue

		# Occasional incoming French OF-37 grenade threat when engaged at 6-24m
		var g_cd := float(c["grenade_cooldown"]) - dt
		c["grenade_cooldown"] = g_cd
		if g_cd <= 0.0 and dist_m >= 6.0 and dist_m <= 24.0 and float(c["los_detect_timer"]) > 0.35:
			c["grenade_cooldown"] = rng.randf_range(16.0, 24.0)
			_throw_enemy_grenade(enemy_eye, player_rig.global_position)

		# Realistic 2-3 round burst cadence (re-verify has_los between rounds so zero wall-clipping!)
		var burst_left := int(c["burst_remaining"])
		if burst_left > 0:
			if not has_los:
				c["burst_remaining"] = 0
			else:
				var bt := float(c["burst_timer"]) - dt
				c["burst_timer"] = bt
				if bt <= 0.0:
					_fire_enemy_round(c, enemy_eye, player_eye, dist_m)
					c["burst_remaining"] = burst_left - 1
					c["burst_timer"] = 0.24
		else:
			var f_cd := float(c["fire_cooldown"]) - dt
			c["fire_cooldown"] = f_cd
			if f_cd <= 0.0 and has_los and float(c["los_detect_timer"]) >= 0.55:
				c["burst_remaining"] = rng.randi_range(2, 3)
				c["burst_timer"] = 0.0
				c["fire_cooldown"] = rng.randf_range(2.2, 3.6)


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


func _fire_enemy_round(c: Dictionary, origin: Vector3, player_eye: Vector3, dist_m: float) -> void:
	c["muzzle_flash_timer"] = 0.06
	var ml := c["muzzle_light"] as OmniLight3D
	if ml != null and is_instance_valid(ml):
		ml.visible = true

	var base_dir := (player_eye - origin).normalized()
	# Non-aimbot spread: first shot has wide warning spread (+/-3.8 deg) for fair dawn/doorway reaction!
	var spread_deg := 3.8 if not bool(c["first_shot_taken"]) else 2.2
	c["first_shot_taken"] = true
	if stance == 1:
		spread_deg += 0.9
	elif stance == 2:
		spread_deg += 1.9

	var yaw_j := deg_to_rad(rng.randf_range(-spread_deg, spread_deg))
	var pitch_j := deg_to_rad(rng.randf_range(-spread_deg, spread_deg))
	var shot_dir := (Basis(Vector3.UP, yaw_j) * Basis(Vector3.RIGHT, pitch_j) * base_dir).normalized()
	var end_pt := origin + shot_dir * (dist_m + 6.0)

	_spawn_tracer_streak(origin, end_pt, true)
	_push_audio_event({
		"type": "enemy_shot",
		"weapon_id": "WPN_MAS36",
		"dist": snappedf(dist_m, 0.1),
		"indoor": current_indoor_flag,
	})

	var miss_dist_m := _point_to_segment_dist(player_eye, origin, end_pt)
	var hit_radius_m := 0.34 if stance == 0 else (0.24 if stance == 1 else 0.15)
	if miss_dist_m <= hit_radius_m:
		var dmg := rng.randf_range(16.0, 22.0)
		_apply_player_damage(dmg, "enemy_fire")
	elif miss_dist_m <= 2.5:
		var miss_cm := miss_dist_m * 100.0
		bullet_whiz_near.emit(player_eye, 780.0, miss_cm)
		_push_audio_event({
			"type": "bullet_whiz",
			"velocity_mps": 780.0,
			"distance_cm": snappedf(miss_cm, 1.0),
		})
		if ipc_connected:
			_send_ipc_json({
				"cmd": "bullet_whiz",
				"distance_cm": miss_cm,
				"velocity_mps": 780.0,
				"listener_pos": [player_eye.x, player_eye.y, player_eye.z],
			})


func _throw_player_grenade() -> void:
	if grenades_left <= 0:
		return
	grenades_left -= 1
	var origin := harness_pivot.global_position + (-bodycam_camera.global_basis.z * 0.45)
	var throw_dir := (-bodycam_camera.global_basis.z + Vector3(0.0, 0.28, 0.0)).normalized()
	_spawn_live_grenade(origin, throw_dir * 14.5, 3.2, false)
	_push_audio_event({"type": "grenade_throw"})


func _throw_enemy_grenade(origin: Vector3, target_pos: Vector3) -> void:
	var to_t := target_pos - origin
	var horiz_d := Vector2(to_t.x, to_t.z).length()
	var vel := Vector3(to_t.x, 0.0, to_t.z).normalized() * clampf(horiz_d * 0.72, 5.5, 13.5)
	vel.y = 5.4
	_spawn_live_grenade(origin, vel, 3.6, true)
	var meta: Dictionary = MISSION_METADATA.get(active_world_key, MISSION_METADATA["hill_a1_bunker"])
	active_speaker = String(meta.get("enemy_speaker", "FR"))
	active_callout_text = "Grenade ! Attention !"
	_push_audio_event({
		"type": "callout_fr",
		"speaker": active_speaker,
		"text": active_callout_text,
	})


func _spawn_live_grenade(origin: Vector3, vel: Vector3, fuse_s: float, is_enemy: bool) -> void:
	# Glowing fuze OmniLight3D only (ZERO primitive SphereMesh/BoxMesh!)
	var glight := OmniLight3D.new()
	glight.light_color = Color(1.0, 0.35, 0.12, 1.0) if is_enemy else Color(1.0, 0.78, 0.35, 1.0)
	glight.light_energy = 2.6
	glight.omni_range = 3.2
	glight.shadow_enabled = false
	dynamic_props_root.add_child(glight)
	glight.global_position = origin
	active_grenades.append({
		"pos": origin,
		"vel": vel,
		"fuse": fuse_s,
		"is_enemy": is_enemy,
		"light": glight,
	})


func _tick_active_grenades(dt: float) -> void:
	var kept: Array[Dictionary] = []
	var nearest_enemy_gr := 99.0
	for gr in active_grenades:
		var pos: Vector3 = gr["pos"]
		var vel: Vector3 = gr["vel"]
		vel.y -= GRAVITY_M_S2 * dt
		pos += vel * dt
		var gy := _sample_ground_y(pos, player_rig.global_position.y)
		if pos.y < gy + 0.08:
			pos.y = gy + 0.08
			vel.y *= -0.35
			vel.x *= 0.58
			vel.z *= 0.58
		gr["pos"] = pos
		gr["vel"] = vel
		var glight := gr["light"] as OmniLight3D
		if glight != null and is_instance_valid(glight):
			glight.global_position = pos
		var fuse := float(gr["fuse"]) - dt
		gr["fuse"] = fuse
		if fuse <= 0.0:
			if glight != null and is_instance_valid(glight):
				glight.queue_free()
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
	explosive_detonated.emit(origin, 750.0, 0.14)
	var pdist := origin.distance_to(player_rig.global_position)
	_push_audio_event({
		"type": "grenade_blast",
		"intensity": clampf(1.2 - pdist / 18.0, 0.2, 1.0),
		"dist": snappedf(pdist, 0.1),
	})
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

	if not from_enemy:
		for c in combatants:
			if bool(c["is_enemy"]) and bool(c["alive"]):
				var edist := (c["pivot"] as Node3D).global_position.distance_to(origin)
				if edist < 6.5:
					_apply_enemy_damage(String(c["id"]), 220.0, 1)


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
	# Render lightweight line tracers via ImmediateMesh (ZERO primitive boxes/spheres/cylinders!)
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

	# Decay blast OmniLight3D flashes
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


func _tick_ally_callouts(dt: float) -> void:
	callout_timer += dt
	if callout_timer < 10.5:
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
		"text": active_callout_text,
	})


# ============================================================================
# Stage 2: Authentic 1946 & 1954 Interactive Mission Objectives ([F], [B], [4])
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
		# Obj 1B: Breach 14cm brick wall on left colonial shophouse
		if not wall_breached and _horiz_dist(ppos, discovered_breach_pos) <= 4.2:
			wall_breached = true
			comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), 0.72)
			comfort["mud_splash"] = maxf(float(comfort["mud_splash"]), 0.35)
			_spawn_blast_flash(discovered_breach_pos + Vector3(0.0, 1.3, 0.0), Color(1.0, 0.72, 0.35, 1.0), 14.0, 10.0, 0.35)
			active_speaker = "TỰ VỆ HÀNG ĐÀO"
			active_callout_text = "Đục thông tường gạch 14cm rồi! Áp sát xe thiết giáp M8 bằng Bom Ba Càng [4]!"
			_push_audio_event({"type": "wall_breach", "surface_tag": "brick"})
			_push_audio_event({"type": "callout_vi", "speaker": active_speaker, "text": active_callout_text})
			print("[P54-MISSION] Hanoi 1946: 14cm brick wall breached!")
			return

		# Obj 2: Close-assault M8 Greyhound with Bom Ba Cang ([4]) within 3.5m of M8 armor!
		if _try_hanoi_bom_ba_cang_assault():
			return

	elif active_world_key == "hill_a1_bunker":
		# Obj 2: Plant/raise Crimson 5-Star Victory Flag on Hill A1 summit after clearing defenders!
		if not flag_planted and enemies_left == 0 and _horiz_dist(ppos, discovered_flag_pos) <= 4.2:
			flag_planted = true
			active_speaker = "ĐỒNG ĐỘI XUNG KÍCH A1"
			active_callout_text = "Cờ đỏ sao vàng tung bay trên đỉnh Đồi A1! Toàn thắng!"
			_spawn_blast_flash(discovered_flag_pos + Vector3(0.0, 2.2, 0.0), Color(1.0, 0.85, 0.45, 1.0), 8.0, 12.0, 1.2)
			_push_audio_event({"type": "flag_plant"})
			_push_audio_event({"type": "callout_vi", "speaker": active_speaker, "text": active_callout_text})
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
		_push_audio_event({"type": "callout_vi", "speaker": active_speaker, "text": active_callout_text})
		return false

	# Dramatic HEAT shaped-charge detonation disabling the M8 Greyhound!
	m8_disabled = true
	comfort["impact_pulse"] = 1.0
	comfort["mud_splash"] = 0.72
	_spawn_blast_flash(discovered_m8_pos + Vector3(0.0, 1.4, 0.0), Color(1.0, 0.48, 0.10, 1.0), 42.0, 24.0, 0.95)
	explosive_detonated.emit(discovered_m8_pos, 1200.0, 3.0)
	_push_audio_event({
		"type": "tnt960_tinnitus",
		"intensity": 0.95,
		"tinnitus_safe": bool(comfort["tinnitus_safe"]),
	})
	# Disable any surviving nearby French infantry caught in M8 blast & visibly disable M8 wreck
	for c in combatants:
		if bool(c["is_enemy"]) and bool(c["alive"]):
			if _horiz_dist((c["pivot"] as Node3D).global_position, discovered_m8_pos) <= 5.5:
				_kill_enemy(c)
	if discovered_m8_node != null and is_instance_valid(discovered_m8_node):
		discovered_m8_node.rotation.z = deg_to_rad(5.5)
		_set_node_lights_enabled(discovered_m8_node, false)
	print("[P54-MISSION] Hanoi 1946: M8 Greyhound disabled by Bom Ba Cang!")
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
		interact_prompt = "[Enter] / Click Bắn — Bắt Đầu Nhiệm Vụ"
		return
	if mission_state == "victory":
		objective_text = "HOÀN THÀNH: " + victory_title
		obj_dist = 0.0
		interact_prompt = "[Enter] Chơi Lại Màn Này"
		return
	if mission_state == "defeat":
		objective_text = "TRẬN ĐỊA THẤT THỦ — Nhấn [Enter] để tái triển khai"
		obj_dist = 0.0
		interact_prompt = "[Enter] Tái Triển Khai Ngay"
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
				if active_weapon_id == "WPN_BomBaCang":
					interact_prompt = "[F] / Chuột Trái — Ôm Bom Ba Càng Đánh Xe M8!"
				else:
					interact_prompt = "Bấm [4] Trang Bị Bom Ba Càng!"
	elif active_world_key == "hill_a1_trench":
		var shelter_d := _horiz_dist(ppos, discovered_tnt_shelter_pos)
		if alive_n > 0:
			objective_text = "Mục tiêu 1: Tiến dọc chiến hào diệt lính gác Pháp (%d/%d)" % [cleared_n, total_n]
			var ne := _find_nearest_live_enemy(ppos)
			obj_dist = _horiz_dist(ppos, (ne["pivot"] as Node3D).global_position) if not ne.is_empty() else shelter_d
		else:
			objective_text = "Mục tiêu 2: Bò thấp [Z] trong hố trú ẩn & bấm [B] kích nổ 960kg TNT!"
			obj_dist = shelter_d
			if stance == 2:
				interact_prompt = "[B] KÍCH NỔ KHỐI BỘC PHÁ 960KG TNT!"
			else:
				interact_prompt = "Nhấn [Z] Bò Sát Đất Trú Ẩn Trước Khi Bấm [B]!"
	else:
		# hill_a1_bunker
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
	# Strict Era-Lock safety guard: never fires in 1946 Hanoi
	if active_world_key == "hanoi_1946":
		return
	tnt_detonated = true
	comfort["impact_pulse"] = 1.0
	comfort["mud_splash"] = 0.92
	var blast_origin := player_rig.global_position + (-bodycam_camera.global_basis.z * 8.5)
	_spawn_blast_flash(blast_origin + Vector3(0.0, 2.2, 0.0), Color(1.0, 0.56, 0.14, 1.0), 60.0, 38.0, 1.45)
	explosive_detonated.emit(blast_origin, 1800.0, 960.0)
	_push_audio_event({
		"type": "tnt960_tinnitus",
		"intensity": 1.0,
		"tinnitus_safe": bool(comfort["tinnitus_safe"]),
	})
	_send_ipc_json({"cmd": "tnt960", "stance": stance})

	# Objective completion on hill_a1_trench: clear forward guards + drop Prone [Z] + [B] TNT!
	if active_world_key == "hill_a1_trench" and mission_state == "active":
		var ec := _count_enemies()
		if int(ec["alive"]) == 0:
			if stance == 2:
				_trigger_victory()
			else:
				# Standing during 960kg shockwave hurts — warn player to drop prone [Z]!
				active_speaker = "CHIẾN SĨ TIÊN PHONG A1"
				active_callout_text = "Sóng xung kích quá mạnh! Bò sát đất [Z] trong hố trú ẩn rồi bấm [B]!"
				_push_audio_event({"type": "callout_vi", "speaker": active_speaker, "text": active_callout_text})
				if not ipc_connected:
					_apply_player_damage(28.0, "tnt960_standing")


func _update_asymmetric_auto_exposure() -> void:
	if world_env == null or world_env.camera_attributes == null:
		return
	# Detect overhead ceiling via short upward ray to classify dark bunker vs bright sky
	var space := get_world_3d().direct_space_state
	var up_q := PhysicsRayQueryParameters3D.create(
		harness_pivot.global_position,
		harness_pivot.global_position + Vector3.UP * 5.0
	)
	up_q.exclude = [player_rig.get_rid()]
	current_indoor_flag = not space.intersect_ray(up_q).is_empty()

	var target_ev := -1.8 if current_indoor_flag else (4.6 if active_world_key == "hill_a1_bunker" else -0.4)
	var adapt_rate := AUTO_EXPOSURE_SPEED_DOWN if current_indoor_flag else AUTO_EXPOSURE_SPEED_UP
	current_ev100_est = lerpf(current_ev100_est, target_ev, clampf(0.0166 * adapt_rate, 0.0, 1.0))

	if current_indoor_flag != prev_indoor_flag:
		# Breaching dark -> bright uses SpeedUp=1.8 (brief realistic 0.5s white-out glare)
		# Stepping bright -> dark uses SpeedDown=0.9 (tense brief dark blindness)
		world_env.camera_attributes.auto_exposure_speed = (
			AUTO_EXPOSURE_SPEED_DOWN if current_indoor_flag else AUTO_EXPOSURE_SPEED_UP
		)
		prev_indoor_flag = current_indoor_flag


func _decay_transient_fx(dt: float) -> void:
	if muzzle_flash_timer > 0.0:
		muzzle_flash_timer -= dt
		if muzzle_flash_timer <= 0.0:
			muzzle_flash_light.visible = false
	comfort["impact_pulse"] = maxf(0.0, float(comfort["impact_pulse"]) - dt * 3.2)
	comfort["mud_splash"] = maxf(0.0, float(comfort["mud_splash"]) - dt * 0.08)
	damage_flash = maxf(0.0, damage_flash - dt * 2.2)
	hit_marker_timer = maxf(0.0, hit_marker_timer - dt)


func _sync_optics_shader_uniforms() -> void:
	if post_rect == null:
		return
	var mat := post_rect.material as ShaderMaterial
	if mat == null:
		return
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


func _collect_vulkan_metrics() -> Dictionary:
	var vp_size := get_viewport().get_visible_rect().size
	return {
		"adapter_name": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": RenderingServer.get_video_adapter_vendor(),
		"fps": snappedf(Performance.get_monitor(Performance.TIME_FPS), 0.1),
		"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"primitives": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"vram_used_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0), 1.0),
		"resolution": "%dx%d" % [int(vp_size.x), int(vp_size.y)],
		"world_key": active_world_key,
		"glb_path": active_glb_path,
		"hdri_path": active_hdri_path,
	}


# ============================================================================
# Automated Kaggle T4 x2 Live Vulkan Multi-World Capture (--capture-shots <dir>)
# ============================================================================
func _run_capture_shots_pipeline() -> void:
	DirAccess.make_dir_recursive_absolute(capture_shots_dir)
	var shots_order: Array[String] = ["hanoi_1946", "hill_a1_trench", "hill_a1_bunker"]
	var captured_entries: Array[Dictionary] = []

	for key in shots_order:
		var cfg: Dictionary = WORLD_CATALOG[key]
		var loaded := load_world(key, true)
		_equip_weapon_mesh(String(cfg["default_weapon"]))

		# Apply clean deterministic Bodycam framing for independent visual evaluation
		harness_pivot.position = Vector3(HARNESS_STAND_RIGHT_M, HARNESS_STAND_HEIGHT_M, 0.0)
		harness_pivot.rotation = Vector3(0.0, player_yaw_rad, 0.0)
		bodycam_camera.rotation = Vector3(player_pitch_rad, 0.0, 0.0)
		_sync_optics_shader_uniforms()

		# Settle 24 real Forward+ Vulkan frames so SDFGI, FSR 2.2, VolumetricFog & Auto-Exposure converge!
		for _frame in range(24):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw

		var out_file := capture_shots_dir.path_join(String(cfg["capture_filename"]))
		var vp_img := get_viewport().get_texture().get_image()
		var save_err := vp_img.save_png(out_file)
		var metrics := _collect_vulkan_metrics()
		metrics["scene_key"] = key
		metrics["glb_loaded"] = loaded
		metrics["output_png"] = out_file
		metrics["save_ok"] = (save_err == OK)
		captured_entries.append(metrics)
		print("[P54-CAPTURE] Saved %s | loaded=%s | draw_calls=%d | vram=%.1fMB | gpu=%s" % [
			out_file, str(loaded), int(metrics["draw_calls"]), float(metrics["vram_used_mb"]), String(metrics["adapter_name"])
		])

	var telemetry := {
		"render_backend": "godot44_forward_plus_vulkan",
		"adapter_name": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": RenderingServer.get_video_adapter_vendor(),
		"assets_dir": assets_dir,
		"shots": captured_entries,
	}
	var tel_path := capture_shots_dir.path_join("godot_vulkan_telemetry.json")
	var f := FileAccess.open(tel_path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(telemetry, "\t"))
		f.close()
	print("[P54-CAPTURE] Completed %d live Vulkan screenshots -> %s" % [captured_entries.size(), tel_path])
	get_tree().quit(0)
