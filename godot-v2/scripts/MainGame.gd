extends Node3D
class_name Project54MainGame
## Project: 54 v2 — Godot 4.4+ Forward+ Vulkan Cloud Runtime Controller
## Loads Cycles-baked Photogrammetry .glb worlds + Poly Haven 2K/4K .exr HDRIs,
## configures WorldEnvironment (AgX + SDFGI + SSIL + SSR + SSAO + VolumetricFog + Glow)
## & CameraAttributesPhysical (16mm focal length, sluggish Auto-Exposure, physical DOF),
## and synchronizes 1:1 with our compiled C++20 libproject54_core.so Combat Daemon
## over local TCP JSON IPC (127.0.0.1:8056).
##
## ZERO PRIMITIVE RULE: Never constructs visible BoxMesh/CylinderMesh/SphereMesh props,
## weapons, or soldiers — 100% real photogrammetry .glb loading only!

signal weapon_fired(weapon_id: String, muzzle_pos: Vector3, muzzle_dir: Vector3, loudness_db: float, is_indoor: bool)
signal bullet_whiz_near(listener_pos: Vector3, velocity_mps: float, distance_cm: float)
signal explosive_detonated(origin: Vector3, radius_cm: float, yield_kg: float)

const HARNESS_STAND_HEIGHT_M := 1.42
const HARNESS_STAND_RIGHT_M := 0.08
const ADS_EYE_HEIGHT_M := 1.65
const STAND_CAPSULE_HEIGHT_M := 1.80
const CROUCH_CAPSULE_HEIGHT_M := 1.18
const PRONE_CAPSULE_HEIGHT_M := 0.45
const GRAVITY_M_S2 := 9.80
const AUTO_EXPOSURE_SPEED_UP := 1.80   # Dark -> Bright white-out adaptation
const AUTO_EXPOSURE_SPEED_DOWN := 0.90 # Bright -> Dark interior blindness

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

const WEAPON_GLB_CANDIDATES := {
	"WPN_MosinM44": ["wpn_mosin_m44.glb", "mosin_m44.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_MAS36": ["wpn_mas36.glb", "mas36.glb", "bolt_action_rifle_7_62.glb"],
	"WPN_StenMkII": ["wpn_sten_mk2.glb", "sten_mk2.glb"],
	"WPN_MAT49": ["wpn_mat49.glb", "mat49.glb"],
	"WPN_PPSh41": ["wpn_ppsh41.glb", "ppsh41.glb"],
	"WPN_BomBaCang": ["wpn_bom_ba_cang.glb", "bom_ba_cang.glb"],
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
var zero_hud_clean: bool = true

# Loaded Data-Driven Weapon Specs (from design/gunplay/data JSON — ZERO hardcoded stats!)
var weapon_specs: Dictionary = {}
var active_world_key: String = "hill_a1_bunker"
var active_weapon_id: String = "WPN_MosinM44"
var active_glb_path: String = ""
var active_hdri_path: String = ""

# Player Kinematics & Optical State
var player_yaw_rad: float = 0.0
var player_pitch_rad: float = 0.0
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

# Comfort & Bodycam Shader State (All 5 P0 Motion-Sickness Controls)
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
	_parse_cli_args()
	_verify_hardware_vulkan_adapter()
	_configure_world_environment_and_camera()
	_load_weapon_specs_json()

	if capture_shots_dir != "":
		# Automated Kaggle T4 x2 Multi-World Live Vulkan Screenshot Capture Mode
		ipc_enabled = false
		call_deferred("_run_capture_shots_pipeline")
		return

	load_world(initial_scene_key)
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
			if parsed is Dictionary and parsed.has("weapons"):
				for w in parsed["weapons"]:
					if w is Dictionary and w.has("WeaponId"):
						weapon_specs[String(w["WeaponId"])] = w
				print("[P54-DATA] Loaded %d weapon specs from %s" % [weapon_specs.size(), p])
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


func load_world(scene_key: String) -> bool:
	# Detach and free previously loaded photogrammetry scene nodes immediately
	for child in world_root.get_children():
		world_root.remove_child(child)
		child.queue_free()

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

	# 4. Position PlayerRig at GLB-authored anchor (if exported by Blender) or canonical theater spawn
	var anchor := _find_authored_spawn_or_camera(world_root)
	if anchor != null:
		player_rig.global_position = anchor.global_position
		var fwd := -anchor.global_basis.z
		player_yaw_rad = atan2(-fwd.x, -fwd.z)
		player_pitch_rad = clamp(asin(clamp(fwd.y, -0.95, 0.95)), -1.15, 1.15)
		print("[P54-WORLD] Aligned to GLB anchor '%s' @ %s" % [anchor.name, str(player_rig.global_position)])
	else:
		player_rig.global_position = cfg["spawn_pos"]
		player_yaw_rad = deg_to_rad(float(cfg["spawn_yaw_deg"]))
		player_pitch_rad = deg_to_rad(float(cfg["spawn_pitch_deg"]))

	active_weapon_id = String(cfg["default_weapon"])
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


func _post_process_loaded_glb(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var aabb: AABB = mi.get_aabb()
		var max_dim: float = max(aabb.size.x, max(aabb.size.y, aabb.size.z))
		# Perf budget compliance: tiny clutter/rubble (< 35 cm) does not burn shadow pass draw calls
		if max_dim < 0.35:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			# Generate real Jolt trimesh collider for photogrammetry walls, floors, cover & craters
			if mi.get_child_count() == 0:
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
			_send_ipc_json({"cmd": "hello", "engine": "godot_4_4_forward_plus", "world": active_world_key, "weapon": active_weapon_id})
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
			if theater == "hanoi_1946":
				load_world("hanoi_1946")
			elif act == 4:
				load_world("hill_a1_bunker")
			else:
				load_world("hill_a1_trench")
			_equip_weapon_mesh(active_weapon_id)
		"weapon":
			var wid := String(cmd.get("weapon_id", "WPN_MosinM44"))
			_equip_weapon_mesh(wid)
		"comfort":
			for k in ["distortion_strength", "ca_scale", "grain_amount", "vignette_strength", "camera_stability", "rain_intensity"]:
				if cmd.has(k):
					comfort[k] = float(cmd[k])
		"tnt":
			_trigger_tnt960_feedback()


# ============================================================================
# Input, Physics, Wall-Obstruction Pullback & True Muzzle Ballistics
# ============================================================================
func _unhandled_input(event: InputEvent) -> void:
	if capture_shots_dir != "":
		return
	if event is InputEventMouseMotion:
		mouse_delta_accum += (event as InputEventMouseMotion).relative
	elif event.is_action_pressed("stance_crouch"):
		stance = 0 if stance == 1 else 1
		_update_collision_stance()
	elif event.is_action_pressed("stance_prone"):
		stance = 0 if stance == 2 else 2
		_update_collision_stance()
	elif event.is_action_pressed("fire"):
		fire_edge_queued = true
	elif event.is_action_pressed("throw_grenade"):
		grenade_edge_queued = true
	elif event.is_action_pressed("interact"):
		interact_edge_queued = true
	elif event.is_action_pressed("detonate_tnt"):
		tnt_edge_queued = true
		_trigger_tnt960_feedback()
	elif event.is_action_pressed("weapon_1"):
		_request_weapon_equip("WPN_MosinM44")
	elif event.is_action_pressed("weapon_2"):
		_request_weapon_equip("WPN_PPSh41")
	elif event.is_action_pressed("weapon_3"):
		_request_weapon_equip("WPN_StenMkII")
	elif event.is_action_pressed("weapon_4"):
		_request_weapon_equip("WPN_BomBaCang" if active_world_key == "hanoi_1946" else "WPN_MAT49")
	elif event.is_action_pressed("toggle_zero_hud"):
		zero_hud_clean = not zero_hud_clean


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

	# 1. Measure real 3D Wall-Obstruction distance along barrel forward vector (cm)
	var wall_dist_cm := _measure_wall_obstruction_cm()

	# 2. Gather local + remote browser input packet
	var move_fwd := Input.get_axis("move_back", "move_forward")
	var move_right := Input.get_axis("move_left", "move_right")
	var lean_target := Input.get_axis("lean_left", "lean_right")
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

	var ads_held := Input.is_action_pressed("ads") or remote_mouse_right
	var fire_held := Input.is_action_pressed("fire") or remote_mouse_left
	var sprint_held := Input.is_action_pressed("sprint") or bool(remote_keys.get("shiftleft", false))
	var reload_held := Input.is_action_pressed("reload_or_magcheck") or bool(remote_keys.get("keyr", false))
	var bandage_held := Input.is_action_pressed("bandage") or bool(remote_keys.get("keyh", false))

	var sens := 0.16 if not ads_held else 0.09
	var look_yaw_deg := mouse_delta_accum.x * sens
	var look_pitch_deg := -mouse_delta_accum.y * sens
	mouse_delta_accum = Vector2.ZERO

	# 3. Stream tick + telemetry to Native C++20 Combat Daemon (libproject54_core.so)
	var muzzle_pos := muzzle_socket.global_position
	var muzzle_dir := -muzzle_socket.global_basis.z.normalized()
	if ipc_connected:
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
				"fire_pressed": 1 if fire_edge_queued else 0,
				"fire_held": 1 if fire_held else 0,
				"ads_held": 1 if ads_held else 0,
				"reload_held": 1 if reload_held else 0,
				"sprint_held": 1 if sprint_held else 0,
				"bandage_held": 1 if bandage_held else 0,
				"grenade_pressed": 1 if grenade_edge_queued else 0,
				"grenade_held": 1 if Input.is_action_pressed("throw_grenade") else 0,
				"hold_breath": 1 if (sprint_held and ads_held) else 0,
				"is_indoor": 1 if current_indoor_flag else 0,
				"wall_dist_cm": wall_dist_cm,
				"camera_stability": float(comfort["camera_stability"]),
			},
			"player_pos": [player_rig.global_position.x, player_rig.global_position.y, player_rig.global_position.z],
			"muzzle_pos": [muzzle_pos.x, muzzle_pos.y, muzzle_pos.z],
			"muzzle_dir": [muzzle_dir.x, muzzle_dir.y, muzzle_dir.z],
			"gpu_metrics": _collect_vulkan_metrics(),
		})
	else:
		# Local offline fallback kinematics when daemon is not attached
		player_yaw_rad -= deg_to_rad(look_yaw_deg)
		player_pitch_rad = clampf(player_pitch_rad + deg_to_rad(look_pitch_deg), -1.18, 1.18)

	fire_edge_queued = false
	grenade_edge_queued = false
	interact_edge_queued = false
	tnt_edge_queued = false

	# 4. Apply C++20 Free-Aim torso overflow, True-FP IK harness, Spring Recoil & Pullback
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
	var harness_h_m := float(last_sim_state.get("harness_height_cm", HARNESS_STAND_HEIGHT_M * 100.0)) * 0.01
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
		target_obs = clampf(1.0 - (wall_dist_cm / max(pullback_cm, 1.0)), 0.0, 1.0)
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
	comfort["wound_desat"] = clampf(float(st.get("wound_desat", 0.0)), 0.0, 0.35)
	var sup := float(st.get("suppression", 0.0)) * 0.01
	comfort["heartbeat_pulse"] = clampf(sup, 0.0, 1.0)

	if int(st.get("fired_shot", 0)) != 0 and obstruction_alpha < 0.72:
		_execute_muzzle_ballistic_shot()


func _execute_muzzle_ballistic_shot() -> void:
	# STRICT MUZZLE BALLISTICS: bullets fire ONLY from 3D MuzzleSocket forward vector!
	var muzzle_pos := muzzle_socket.global_position
	var muzzle_dir := -muzzle_socket.global_basis.z.normalized()
	muzzle_flash_timer = 0.045
	muzzle_flash_light.visible = true
	comfort["impact_pulse"] = maxf(float(comfort["impact_pulse"]), 0.28)

	var loudness_db := 160.0
	if weapon_specs.has(active_weapon_id):
		var ac: Dictionary = weapon_specs[active_weapon_id].get("Acoustics", {})
		loudness_db = float(ac.get("LoudnessDb", 160.0))

	weapon_fired.emit(active_weapon_id, muzzle_pos, muzzle_dir, loudness_db, current_indoor_flag)

	# Swept physical forward ray + reverse exit-trace thickness measurement for C++20 BallisticsSolver
	var max_range_m := 180.0
	var space := get_world_3d().direct_space_state
	var fwd_query := PhysicsRayQueryParameters3D.create(muzzle_pos, muzzle_pos + muzzle_dir * max_range_m)
	fwd_query.exclude = [player_rig.get_rid()]
	var hit := space.intersect_ray(fwd_query)
	if not hit.is_empty():
		var hit_pos: Vector3 = hit["position"]
		var dist_m := muzzle_pos.distance_to(hit_pos)
		# Probe real wall thickness via backward exit-trace (30 cm max small-arms cover probe)
		var back_start := hit_pos + muzzle_dir * 0.30
		var back_query := PhysicsRayQueryParameters3D.create(back_start, hit_pos + muzzle_dir * 0.01)
		back_query.exclude = [player_rig.get_rid()]
		var exit_hit := space.intersect_ray(back_query)
		var thickness_cm := 30.0
		if not exit_hit.is_empty():
			thickness_cm = hit_pos.distance_to(exit_hit["position"]) * 100.0
		_send_ipc_json({
			"cmd": "eval_ballistic_hit",
			"surface_type": 1,
			"wall_thickness_cm": thickness_cm,
			"distance_m": dist_m,
			"hit_zone": 1,
			"hit_pos": [hit_pos.x, hit_pos.y, hit_pos.z],
		})


func _trigger_tnt960_feedback() -> void:
	comfort["impact_pulse"] = 1.0
	comfort["mud_splash"] = 0.92
	var blast_origin := player_rig.global_position + (-bodycam_camera.global_basis.z * 8.5)
	explosive_detonated.emit(blast_origin, 1800.0, 960.0)
	_send_ipc_json({"cmd": "tnt960", "stance": stance})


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
		var loaded := load_world(key)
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
