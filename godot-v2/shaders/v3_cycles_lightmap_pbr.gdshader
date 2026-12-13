shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// ============================================================================
// Project: 54 V3 — Cycles 4K UV2 Lightmap + Vertex Color RGBA Weathering PBR
// ============================================================================
// Matches v3_assemble_shot1_diorama.py Cycles Principled BSDF & glTF 2.0 PBR:
//   - BaseColor (albedo_tex * albedo_color) with glTF KHR_texture_transform UV1
//   - Tangent-Space Normal Map (normal_tex, normal_scale)
//   - Packed ORM (R=AO, G=Roughness, B=Metallic) OR separate channel-mapped PBR
//   - glTF COLOR_0 Vertex Color RGBA Weathering:
//       R = Wetness / Mud Wick (darkens albedo up to 35% & lowers roughness)
//       G = Plaster Peel / Exposed Spalled Masonry around doorway jambs
//       B = Soot / Damp Crevice Seepage AO
//       A = Rainwater Puddle Mask (drives ROUGHNESS -> 0.03 & SPECULAR -> 0.65)
//   - 4K Cycles EXR UV2 Baked Indirect/Ambient Irradiance Lightmap injected
//     cleanly into EMISSION with soft outdoor knee so live DirectionalLight3D,
//     shadows, SSAO, and SSR never double-blow out!
// ============================================================================

uniform vec4 albedo_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_albedo_tex = false;

uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_normal_tex = false;
uniform float normal_scale : hint_range(-4.0, 4.0) = 1.0;

// Supports EITHER packed ORM (R=AO, G=Roughness, B=Metallic) OR separate glTF PBR maps
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool use_orm_tex = false;

uniform sampler2D roughness_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool use_roughness_tex = false;
uniform vec4 roughness_channel_mask = vec4(0.0, 1.0, 0.0, 0.0);
uniform float roughness_factor : hint_range(0.0, 1.0) = 0.85;

uniform sampler2D metallic_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool use_metallic_tex = false;
uniform vec4 metallic_channel_mask = vec4(0.0, 0.0, 1.0, 0.0);
uniform float metallic_factor : hint_range(0.0, 1.0) = 0.0;

uniform sampler2D ao_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool use_ao_tex = false;
uniform vec4 ao_channel_mask = vec4(1.0, 0.0, 0.0, 0.0);
uniform float ao_light_affect : hint_range(0.0, 1.0) = 0.35;

uniform float specular_factor : hint_range(0.0, 1.0) = 0.5;
uniform vec2 uv1_scale = vec2(1.0, 1.0);
uniform vec2 uv1_offset = vec2(0.0, 0.0);

// Vertex Color RGBA Weathering (enabled strictly on COLOR_0 weathered bunker/terrain surfaces)
uniform bool use_vertex_color_weathering = false;
uniform bool vertex_color_as_albedo = false;
uniform float puddle_roughness : hint_range(0.01, 0.25) = 0.03;
uniform float puddle_specular : hint_range(0.0, 1.0) = 0.65;

// 4K Cycles EXR UV2 Baked Irradiance Lightmap (linear HDR)
uniform sampler2D baked_lightmap_tex : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform bool use_baked_lightmap = false;
uniform float lightmap_emission_scale : hint_range(0.0, 2.0) = 0.48;
uniform float lightmap_max_irradiance : hint_range(0.1, 4.0) = 1.45;

void fragment() {
	vec2 uv1 = UV * uv1_scale + uv1_offset;

	// 1. Base Albedo
	vec3 final_albedo = albedo_color.rgb;
	if (use_albedo_tex) {
		final_albedo *= texture(albedo_tex, uv1).rgb;
	}

	// 2. ORM / Roughness / Metallic / AO
	float ao_val = 1.0;
	float rough_val = roughness_factor;
	float metal_val = metallic_factor;
	float spec_val = specular_factor;

	if (use_orm_tex) {
		vec3 orm = texture(orm_tex, uv1).rgb;
		ao_val = orm.r;
		rough_val = roughness_factor * orm.g;
		metal_val = metallic_factor * orm.b;
	} else {
		if (use_roughness_tex) {
			rough_val = roughness_factor * dot(texture(roughness_tex, uv1), roughness_channel_mask);
		}
		if (use_metallic_tex) {
			metal_val = metallic_factor * dot(texture(metallic_tex, uv1), metallic_channel_mask);
		}
		if (use_ao_tex) {
			ao_val = dot(texture(ao_tex, uv1), ao_channel_mask);
		}
	}

	// 3. glTF COLOR_0 Vertex Color RGBA Weathering (R=Wet, G=Peel, B=Soot, A=Puddle)
	if (use_vertex_color_weathering) {
		float wetness = clamp(COLOR.r, 0.0, 1.0);
		float peel = clamp(COLOR.g, 0.0, 1.0);
		float soot = clamp(COLOR.b, 0.0, 1.0);
		float puddle = clamp(COLOR.a, 0.0, 1.0);

		// R = Wetness darkens albedo by up to 35% & drops roughness for damp concrete/mud sheen
		final_albedo *= mix(vec3(1.0), vec3(0.65, 0.63, 0.60), wetness);
		rough_val = mix(rough_val, max(0.16, rough_val * 0.56), wetness * 0.78);

		// G = Spalled doorway masonry undertone
		final_albedo *= mix(vec3(1.0), vec3(0.92, 0.78, 0.68), peel * 0.32);
		rough_val = mix(rough_val, min(0.96, rough_val + 0.08), peel * 0.35);

		// B = Soot / Damp crevice darkening (clamped so dark walls never crush to #000000)
		final_albedo *= mix(vec3(1.0), vec3(0.58, 0.56, 0.54), soot * 0.82);

		// A = Rainwater Puddle drives ROUGHNESS smoothly down to 0.03 & SPECULAR = 0.65
		// for crisp dawn-sky & lantern reflections across the wet bunker floor!
		final_albedo *= mix(vec3(1.0), vec3(0.76, 0.75, 0.73), puddle * 0.68);
		rough_val = mix(rough_val, puddle_roughness, puddle);
		spec_val = mix(spec_val, puddle_specular, puddle);
	} else if (vertex_color_as_albedo) {
		final_albedo *= COLOR.rgb;
	}

	final_albedo = clamp(final_albedo, vec3(0.0), vec3(1.0));
	rough_val = clamp(rough_val, 0.02, 1.0);
	metal_val = clamp(metal_val, 0.0, 1.0);
	ao_val = clamp(ao_val, 0.08, 1.0);
	spec_val = clamp(spec_val, 0.0, 1.0);

	ALBEDO = final_albedo;
	ROUGHNESS = rough_val;
	METALLIC = metal_val;
	SPECULAR = spec_val;
	AO = ao_val;
	AO_LIGHT_AFFECT = ao_light_affect;

	// 4. Tangent-Space Normal Map (flattens gently inside standing rainwater puddles!)
	if (use_normal_tex) {
		NORMAL_MAP = texture(normal_tex, uv1).rgb;
		float puddle_flat = use_vertex_color_weathering ? mix(1.0, 0.12, clamp(COLOR.a, 0.0, 1.0)) : 1.0;
		NORMAL_MAP_DEPTH = normal_scale * puddle_flat;
	}

	// 5. 4K Cycles UV2 Baked Indirect/Ambient Bounce Irradiance
	if (use_baked_lightmap) {
		vec3 lm_raw = texture(baked_lightmap_tex, UV2).rgb;
		if (any(isnan(lm_raw)) || any(isinf(lm_raw))) {
			lm_raw = vec3(0.0);
		}
		lm_raw = max(lm_raw, vec3(0.0));
		// Soft outdoor Reinhard knee prevents bright sky areas from double-blowing out when
		// combined with Godot's live DirectionalLight3D, shadows, SSAO, SSIL, and SSR.
		vec3 lm_clamped = lm_raw / (vec3(1.0) + lm_raw * 0.45);
		lm_clamped = min(lm_clamped, vec3(lightmap_max_irradiance));
		EMISSION += final_albedo * lm_clamped * lightmap_emission_scale * ao_val;
	}
}
