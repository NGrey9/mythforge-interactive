shader_type canvas_item;
// ============================================================================
// Project: 54 v2 — 1954 Combat-Correspondent Raw Lens Post-Process Shader
// Exact 1:1 Godot 4.4+ Forward+ Vulkan canvas_item port of:
//   art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl
//
// Invariants (QA & Realism Gate G7):
//   - Corner-normalized Brown-Conrady 16mm barrel distortion (ZERO black corners!)
//   - Radial R^3 RGB Chromatic Aberration (razor-sharp ADS sightline center!)
//   - Edge-only raindrop normal refraction + red-clay mud splash strictly r > 0.42
//   - Anti-aliased post-CA slanted rain streaks (no 1px jagged white scratches!)
//   - Shadow-weighted 23.976 Hz subtle film grain strictly clamped <= 0.03
//   - Diegetic low-HP wound desaturation strictly clamped <= 0.35 (NO red blood!)
//   - Physical lens-hood vignette + full motion-sickness comfort uniforms
// ============================================================================

uniform sampler2D screen_texture : hint_screen_texture, repeat_disable, filter_linear_mipmap;

// --- Core Bodycam Comfort & Optical Uniforms ---
uniform float distortion_strength : hint_range(0.0, 1.0) = 0.56;
uniform float ca_scale : hint_range(0.0, 1.0) = 0.65;
uniform float grain_amount : hint_range(0.0, 0.03) = 0.022;
uniform float vignette_strength : hint_range(0.0, 0.75) = 0.42;
uniform float rain_intensity : hint_range(0.0, 1.0) = 0.50;
uniform float mud_splash : hint_range(0.0, 1.0) = 0.0;
uniform float wound_desat : hint_range(0.0, 0.35) = 0.0;
uniform float impact_pulse : hint_range(0.0, 1.0) = 0.0;

// --- Extended HLSL-Parity Comfort & Documentary Uniforms ---
uniform float camera_stability : hint_range(0.15, 1.0) = 1.0;
uniform float sprint_velocity : hint_range(0.0, 1.0) = 0.0;
uniform float heartbeat_pulse : hint_range(0.0, 1.0) = 0.0;
uniform float documentary_lut_blend : hint_range(0.0, 1.0) = 0.45;
uniform float condensation_amount : hint_range(0.0, 1.0) = 0.24;
uniform float overlay_mode : hint_range(0.0, 2.0) = 0.0; // 0=Raw1954 Clean, 1=Archival16mm, 2=Modern
uniform float time_sec = -1.0; // >= 0 overrides TIME for deterministic capture

// Fast, artifact-free 2D -> 1D and 2D -> 2D hashes (zero texture overhead)
float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

vec2 hash22(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.xx + p3.yz) * p3.zy);
}

// Smooth value noise for organic red-clay mud splatter & lens condensation
float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash12(i);
	float b = hash12(i + vec2(1.0, 0.0));
	float c = hash12(i + vec2(0.0, 1.0));
	float d = hash12(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// Analytic spherical glass raindrop normal field (gravity-dripping micro beads on outer rim)
vec2 eval_raindrop_normal(vec2 uv, float aspect, float t) {
	vec2 grid_uv = uv * vec2(aspect * 13.0, 13.0);
	// Slow downward gravity creep staggered per column
	float col_id = floor(grid_uv.x);
	float col_speed = 0.22 + 0.35 * hash12(vec2(col_id, 19.54));
	grid_uv.y -= t * col_speed;

	vec2 cell = floor(grid_uv);
	vec2 local = fract(grid_uv) - 0.5;
	vec2 rnd = hash22(cell + vec2(7.3, 13.1));

	// Only ~42% of outer glass cells carry an active bead so glass stays documentary-clear
	float present = step(0.58, rnd.x);
	vec2 bead_center = (rnd - 0.5) * 0.42;
	vec2 delta = local - bead_center;
	delta.y *= 0.72; // Gravity-elongated teardrop lens profile
	float dist2 = dot(delta, delta);
	float radius2 = mix(0.025, 0.075, rnd.y);
	float inside = smoothstep(radius2, radius2 * 0.15, dist2) * present;
	return delta * (inside * 4.5);
}

// Organic cellular red-clay mud splatter mask (outer rim only)
vec2 eval_mud_and_streak_mask(vec2 uv, float aspect) {
	vec2 p = uv * vec2(aspect * 5.2, 5.2);
	float n1 = value_noise(p);
	float n2 = value_noise(p * 2.35 + vec2(4.7, -2.1));
	float n3 = value_noise(p * 5.10 + vec2(-3.2, 8.4));
	float clump = n1 * 0.52 + n2 * 0.33 + n3 * 0.15;
	float mud_alpha = smoothstep(0.56, 0.74, clump);

	// Vertical wet condensation runoff streaks along glass rim
	float streak_noise = value_noise(vec2(uv.x * aspect * 22.0, uv.y * 3.8));
	float wet_streak = smoothstep(0.45, 0.82, streak_noise);
	return vec2(mud_alpha, wet_streak);
}

// Anti-aliased post-CA slanted monsoon rain streaks (soft, edge-weighted, luminance-coupled)
float eval_slanted_rain_streaks(vec2 uv, float aspect, float t, vec2 pixel_size) {
	// Slight wind slant (~11 deg)
	vec2 p = vec2((uv.x - 0.5) * aspect + (uv.y - 0.5) * 0.19, uv.y);
	float accum = 0.0;

	// Layer 1: Mid-near soft rain streaks
	vec2 g1 = p * vec2(46.0, 7.5);
	g1.y -= t * 4.8;
	vec2 id1 = floor(g1);
	vec2 f1 = fract(g1);
	float r1 = hash12(id1 + vec2(3.1, 17.7));
	float x_off1 = 0.18 + 0.64 * fract(r1 * 13.7);
	float aa_w1 = max(0.065, pixel_size.x * aspect * 90.0);
	float line1 = 1.0 - smoothstep(0.0, aa_w1, abs(f1.x - x_off1));
	float len1 = smoothstep(0.05, 0.35, f1.y) * (1.0 - smoothstep(0.55, 0.95, f1.y));
	accum += line1 * len1 * step(0.76, r1) * 0.65;

	// Layer 2: Distant finer drizzle streaks
	vec2 g2 = p * vec2(84.0, 12.0) + vec2(11.3, 5.1);
	g2.y -= t * 6.4;
	vec2 id2 = floor(g2);
	vec2 f2 = fract(g2);
	float r2 = hash12(id2 + vec2(29.4, 2.3));
	float x_off2 = 0.15 + 0.70 * fract(r2 * 19.3);
	float aa_w2 = max(0.095, pixel_size.x * aspect * 155.0);
	float line2 = 1.0 - smoothstep(0.0, aa_w2, abs(f2.x - x_off2));
	float len2 = smoothstep(0.08, 0.40, f2.y) * (1.0 - smoothstep(0.58, 0.94, f2.y));
	accum += line2 * len2 * step(0.80, r2) * 0.45;

	return clamp(accum, 0.0, 1.0);
}

void fragment() {
	float t = (time_sec >= 0.0) ? time_sec : TIME;

	// --- 0. Sanitize Inputs & Mandatory Comfort Clamps ---
	float S = clamp(distortion_strength, 0.0, 1.0);
	float ca_s = clamp(ca_scale, 0.0, 1.0);
	float stab = clamp(camera_stability, 0.15, 1.0);
	float wound = clamp(wound_desat, 0.0, 0.35);
	float clamped_grain = clamp(grain_amount, 0.0, 0.03);
	float rain = clamp(rain_intensity, 0.0, 1.0);
	float mud = clamp(mud_splash, 0.0, 1.0);
	float impact = clamp(impact_pulse, 0.0, 1.0);
	float sprint_vel = clamp(sprint_velocity, 0.0, 1.0);
	float lut_blend = clamp(documentary_lut_blend, 0.0, 1.0);
	float cond_amt = clamp(condensation_amount, 0.0, 1.0);

	vec2 viewport_size = 1.0 / max(SCREEN_PIXEL_SIZE, vec2(1e-5));
	float aspect = max(viewport_size.x / viewport_size.y, 0.5);

	// Cardiac lub-dub envelope (auto-activates subtly when wounded/suppressed)
	float effective_hb = clamp(max(heartbeat_pulse, (wound / 0.35) * 0.65), 0.0, 1.0);
	float hb_rate_hz = mix(1.18, 2.35, effective_hb);
	float hb_phase = fract(t * hb_rate_hz) * 6.2831853;
	float hb_lub = pow(clamp(sin(hb_phase), 0.0, 1.0), 8.0);
	float hb_dub = 0.52 * pow(clamp(sin(hb_phase - 0.88), 0.0, 1.0), 12.0);
	float hb_wave = clamp(hb_lub + hb_dub, 0.0, 1.0) * effective_hb * stab;

	// --- 1. Corner-Normalized Brown-Conrady 16mm Barrel Distortion (ZERO Black Corners!) ---
	vec2 aspect_norm = vec2(1.0, 1.0 / aspect);
	vec2 centered = (SCREEN_UV - 0.5) * aspect_norm * 2.0;

	float r2 = dot(centered, centered);
	float r4 = r2 * r2;
	float r = sqrt(r2);

	float impact_breath = impact * 0.025 * stab * S;
	float k1 = 0.18 * S + impact_breath;
	float k2 = 0.04 * S;
	float distortion_scale = 1.0 + k1 * r2 + k2 * r4;

	// Exact corner-normalized zoom compensation across 16:9, 16:10, and 21:9
	float corner_r2 = 1.0 + (1.0 / (aspect * aspect));
	float ref_r2 = max(1.15, corner_r2);
	float ref_r4 = max(1.32, ref_r2 * ref_r2);
	float zoom_comp = 1.0 / (1.0 + k1 * ref_r2 + k2 * ref_r4);

	vec2 warped_centered = centered * distortion_scale * zoom_comp;
	vec2 warped_uv = (warped_centered / (aspect_norm * 2.0)) + 0.5;

	// --- 2. Edge-Only Raindrop Refraction & Red-Clay Mud Splash (Strictly r > 0.42!) ---
	// Center iron-sight aiming region (r <= 0.42) stays 100% razor sharp!
	float edge_ring_mask = smoothstep(0.42, 1.05, r);
	float mud_rim_mask = smoothstep(0.42, 0.94, r);
	float cond_rim_mask = smoothstep(0.56, 1.12, r);
	vec2 radial_dir = centered / max(r, 1e-4);

	vec2 rain_normal_xy = (rain > 0.005 && edge_ring_mask > 0.001)
		? eval_raindrop_normal(warped_uv, aspect, t)
		: vec2(0.0);
	vec2 mud_mask_rg = (mud > 0.005 || rain > 0.005 || cond_amt > 0.005)
		? eval_mud_and_streak_mask(warped_uv, aspect)
		: vec2(0.0);

	float active_mud = clamp(mud_mask_rg.x * mud * mud_rim_mask, 0.0, 1.0);
	float active_rain = clamp(rain * edge_ring_mask * (0.55 + 0.45 * mud_mask_rg.y), 0.0, 1.0);
	float active_cond = clamp((cond_amt * 0.70 + rain * 0.30) * cond_rim_mask * (0.45 + 0.55 * mud_mask_rg.y), 0.0, 1.0);

	vec2 cond_ripple = vec2(
		sin(warped_uv.y * 54.0 + t * 0.65 + mud_mask_rg.y * 6.2831),
		cos(warped_uv.x * 46.0 - t * 0.42 + mud_mask_rg.x * 4.50)
	) * 0.0020 * active_cond;

	vec2 refraction_offset = rain_normal_xy * (0.0085 * active_rain + 0.0040 * active_mud)
		+ cond_ripple
		+ radial_dir * (0.0024 * active_cond * S);
	vec2 final_uv = clamp(warped_uv + refraction_offset, vec2(0.0005), vec2(0.9995));

	// --- 3. Radial R^3 RGB Chromatic Aberration + Impact / Heartbeat Pulse ---
	float base_ca = 0.0045 * S * (r2 * r);
	float impact_ca = 0.0038 * impact * stab * r2;
	float hb_ca = 0.0018 * hb_wave * (r2 * r);
	float cond_ca = 0.0012 * active_cond * r2;
	float ca_offset = (base_ca + impact_ca + hb_ca + cond_ca) * ca_s;

	vec2 ca_delta_uv = (radial_dir / aspect_norm) * ca_offset;
	vec2 uv_r = clamp(final_uv + ca_delta_uv, vec2(0.0005), vec2(0.9995));
	vec2 uv_g = clamp(final_uv,               vec2(0.0005), vec2(0.9995));
	vec2 uv_b = clamp(final_uv - ca_delta_uv, vec2(0.0005), vec2(0.9995));

	vec3 scene_color;
	scene_color.r = texture(screen_texture, uv_r).r;
	scene_color.g = texture(screen_texture, uv_g).g;
	scene_color.b = texture(screen_texture, uv_b).b;

	// --- 4. Anti-Aliased Post-CA Slanted Monsoon Rain Streaks (Subtle, Luminance-Coupled) ---
	if (rain > 0.02) {
		float streak = eval_slanted_rain_streaks(warped_uv, aspect, t, SCREEN_PIXEL_SIZE);
		float scene_luma_pre = dot(max(scene_color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
		// Rain streaks catch ambient light softly; softer near center so ADS sightline stays clean
		float streak_vis = streak * rain * mix(0.18, 0.85, edge_ring_mask) * (0.045 + 0.14 * clamp(scene_luma_pre, 0.0, 1.0));
		scene_color += vec3(0.76, 0.82, 0.88) * streak_vis;
	}

	// --- 5. Red-Clay Mud Smear & Edge Condensation Glass Scatter (r > 0.42 only) ---
	vec3 wet_clay_tint = vec3(0.045, 0.015, 0.008);
	scene_color = mix(scene_color, wet_clay_tint + scene_color * 0.18, active_mud * 0.72);

	float pre_cond_luma = dot(max(scene_color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
	vec3 cond_scatter = mix(
		scene_color,
		vec3(pre_cond_luma) * vec3(0.92, 0.96, 1.02) + vec3(0.010, 0.013, 0.016),
		0.40
	);
	scene_color = mix(scene_color, cond_scatter, active_cond * 0.48);

	// --- 6. 1954 Documentary Raw Wet Grade (Zero Sepia / Zero B&W) ---
	vec3 safe_col = max(scene_color, vec3(0.0));
	float grade_luma = dot(safe_col, vec3(0.2126, 0.7152, 0.0722));
	vec3 muted_wet = mix(vec3(grade_luma), safe_col, 0.90);
	vec3 doc_matrix = vec3(
		dot(muted_wet, vec3(1.015, -0.010, -0.005)),
		dot(muted_wet, vec3(-0.008, 1.005,  0.003)),
		dot(muted_wet, vec3(-0.010,  0.014, 0.996))
	);
	float shadow_mask = pow(clamp(1.0 - grade_luma, 0.0, 1.0), 2.0);
	vec3 doc_split = doc_matrix * mix(vec3(1.006, 1.001, 0.994), vec3(0.952, 0.978, 1.022), shadow_mask);
	vec3 doc_curve = (doc_split * (1.0 + 0.12 * doc_split)) / (1.0 + 0.21 * doc_split);
	doc_curve = pow(max(doc_curve, vec3(0.0)), vec3(1.025, 1.020, 1.012));
	scene_color = mix(scene_color, doc_curve, lut_blend);

	// --- 7. Shadow-Weighted 23.976 Hz Subtle Film / Sensor Grain (STRICTLY <= 0.03!) ---
	float luma = dot(max(scene_color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
	float film_frame = floor(t * 23.976);
	vec2 grain_seed = floor(SCREEN_UV * viewport_size) + fract(film_frame * 0.1618033) * 517.13;
	float h1 = hash12(grain_seed);
	float h2 = hash12(grain_seed + vec2(37.1, 19.7));
	float grain_noise = ((h1 + h2) * 0.5) - 0.5;

	float shadow_weight = pow(clamp(1.0 - luma, 0.0, 1.0), 1.6) * 0.85 + 0.15;
	float eff_grain = clamp(clamped_grain + impact * 0.008 * stab, 0.0, 0.03);
	scene_color += vec3(grain_noise * eff_grain * shadow_weight);

	// --- 8. Diegetic Low-Health Desaturation (STRICTLY <= 0.35 — NO Red Blood Overlay!) ---
	float post_luma = dot(max(scene_color, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
	scene_color = mix(scene_color, vec3(post_luma) * vec3(0.94, 0.96, 1.00), wound);

	// --- 9. Physical Optical Barrel / Lens-Hood Vignette + Dynamic Velocity & Heartbeat ---
	float velocity_vig = sprint_vel * 0.14 * stab;
	float pulse_vig = (hb_wave * 0.07 + impact * 0.10) * stab;
	float vig_strength = clamp(vignette_strength, 0.0, 0.75) + (wound * 0.35) + velocity_vig + pulse_vig;
	float vig_radius = r2 * (0.45 + 0.25 * S + sprint_vel * 0.08 * stab);
	float vignette = smoothstep(0.0, 1.0, clamp(1.0 - vig_radius * vig_strength, 0.0, 1.0));
	scene_color *= mix(1.0, vignette, 0.92);

	// --- 10. Optional Camera Overlay Framing (0 = 100% Clean Raw Glass Default) ---
	if (overlay_mode > 0.5 && overlay_mode < 1.5) {
		vec2 edge_dist = abs(SCREEN_UV - 0.5) * 2.0;
		float corner_box = length(max(edge_dist - vec2(0.88, 0.84), vec2(0.0)));
		float gate_mask = 1.0 - smoothstep(0.06, 0.14, corner_box);
		scene_color *= mix(0.18, 1.0, gate_mask);
	} else if (overlay_mode >= 1.5) {
		float scan_line = 0.988 + 0.012 * sin(SCREEN_UV.y * viewport_size.y * 3.14159);
		scene_color *= mix(1.0, scan_line, edge_ring_mask * 0.55);
	}

	COLOR = vec4(max(scene_color, vec3(0.0)), 1.0);
}
