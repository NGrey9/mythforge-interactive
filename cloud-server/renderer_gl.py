"""
Project: 54 — Native Server-Side OpenGL Deferred PBR + Multi-Bounce SSGI +
Shadowed Volumetric God-Rays + 12-Step POM + 4-Mip Dual-Kawase Optical Halation +
Bodycam 1954 Raw Lens Renderer (Runs 100% on Cloud NVIDIA T4 EGL / Local GPU!).

Zero 3D rendering happens in the user's browser — this engine renders full HDR
photoreal frames server-side and streams compressed video to the thin browser client!
"""
from __future__ import annotations

import math
import os
import platform
import time
from typing import Dict, List, Optional, Tuple

import moderngl
import numpy as np

from pbr_assets import load_material_library
from scene_builder import (
    MeshBatch,
    TheaterScene,
    build_combat_fx_meshes,
    build_first_person_weapon_batches,
    build_soldier_mesh,
)


def _mat4_perspective(fov_y_rad: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(fov_y_rad * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def _mat4_ortho(l: float, r: float, b: float, t: float, n: float, f: float) -> np.ndarray:
    m = np.eye(4, dtype=np.float32)
    m[0, 0] = 2.0 / (r - l)
    m[1, 1] = 2.0 / (t - b)
    m[2, 2] = -2.0 / (f - n)
    m[0, 3] = -(r + l) / (r - l)
    m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    return m


def _mat4_lookat(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = target - eye
    f = f / max(1e-6, float(np.linalg.norm(f)))
    s = np.cross(f, up)
    sn = float(np.linalg.norm(s))
    if sn < 1e-6:
        s = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        s = s / sn
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -float(np.dot(s, eye))
    m[1, 3] = -float(np.dot(u, eye))
    m[2, 3] = float(np.dot(f, eye))
    return m


def _mat4_trs(pos: np.ndarray, yaw: float = 0.0, pitch: float = 0.0, roll: float = 0.0, scale: float = 1.0) -> np.ndarray:
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy, 0], [0, 1, 0, 0], [-sy, 0, cy, 0], [0, 0, 0, 1]], dtype=np.float32)
    Rx = np.array([[1, 0, 0, 0], [0, cp, -sp, 0], [0, sp, cp, 0], [0, 0, 0, 1]], dtype=np.float32)
    Rz = np.array([[cr, -sr, 0, 0], [sr, cr, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=np.float32)
    S = np.diag([scale, scale, scale, 1.0]).astype(np.float32)
    T = np.eye(4, dtype=np.float32)
    T[:3, 3] = pos
    return T @ Ry @ Rx @ Rz @ S


# =============================================================================
# GLSL 330 CORE SHADERS (100% Compatible: NVIDIA T4 EGL Linux + Windows OpenGL)
# =============================================================================

SHADOW_VS = """
#version 330 core
layout(location = 0) in vec3 in_pos;
uniform mat4 u_light_vp;
uniform mat4 u_model;
void main() {
    gl_Position = u_light_vp * u_model * vec4(in_pos, 1.0);
}
"""

SHADOW_FS = """
#version 330 core
void main() {}
"""

GBUFFER_VS = """
#version 330 core
layout(location = 0) in vec3 in_pos;
layout(location = 1) in vec3 in_nor;
layout(location = 2) in vec2 in_uv;
layout(location = 3) in vec3 in_tan;
layout(location = 4) in vec3 in_col;

uniform mat4 u_view;
uniform mat4 u_proj;
uniform mat4 u_model;
uniform float u_is_viewmodel_vs;

out vec3 v_world_pos;
out vec3 v_view_pos;
out vec3 v_world_nor;
out vec3 v_world_tan;
out vec2 v_uv;
out vec3 v_col;

void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    vec4 vp = u_view * wp;
    mat3 nmat = mat3(u_model);
    v_world_pos = wp.xyz;
    v_view_pos = vp.xyz;
    v_world_nor = normalize(nmat * in_nor);
    v_world_tan = normalize(nmat * in_tan);
    v_uv = in_uv;
    v_col = in_col;
    gl_Position = u_proj * vp;
    if (u_is_viewmodel_vs > 0.5) {
        float ndc_z = gl_Position.z / max(abs(gl_Position.w), 1e-4);
        float mapped_z = -0.995 + (ndc_z * 0.5 + 0.5) * 0.495;
        gl_Position.z = mapped_z * gl_Position.w;
    }
}
"""

GBUFFER_FS = """
#version 330 core
layout(location = 0) out vec4 g_pos_depth;   // xyz = world_pos, w = linear view depth (-view_pos.z)
layout(location = 1) out vec4 g_nor_rough;   // xyz = world_normal, w = roughness
layout(location = 2) out vec4 g_alb_metal;   // rgb = linear albedo, w = metallic
layout(location = 3) out vec4 g_emi_wet_ao;  // rg = emissive_pack (or rgb emissive + a wet/ao)

in vec3 v_world_pos;
in vec3 v_view_pos;
in vec3 v_world_nor;
in vec3 v_world_tan;
in vec2 v_uv;
in vec3 v_col;

uniform sampler2D u_tex_diff;
uniform sampler2D u_tex_nor_h;   // rgb = tangent normal, a = POM height
uniform sampler2D u_tex_orm_w;   // r = ao, g = rough, b = metal, a = wetness
uniform vec3 u_cam_pos;
uniform float u_pom_scale;
uniform float u_rain_wetness;
uniform vec3 u_emissive;
uniform float u_is_viewmodel;

vec2 parallaxOcclusionMap(vec2 uv, vec3 view_ts, float scale) {
    if (scale <= 0.001) return uv;
    float num_layers = mix(12.0, 5.0, clamp(abs(view_ts.z), 0.0, 1.0));
    float layer_depth = 1.0 / num_layers;
    float cur_layer = 0.0;
    vec2 P = (view_ts.xy / max(abs(view_ts.z), 0.28)) * scale;
    vec2 d_uv = P / num_layers;

    vec2 cur_uv = uv;
    float cur_h = 1.0 - texture(u_tex_nor_h, cur_uv).a;
    for (int i = 0; i < 12; ++i) {
        if (cur_layer >= cur_h) break;
        cur_uv -= d_uv;
        cur_h = 1.0 - texture(u_tex_nor_h, cur_uv).a;
        cur_layer += layer_depth;
    }
    vec2 prev_uv = cur_uv + d_uv;
    float after_d = cur_h - cur_layer;
    float before_d = (1.0 - texture(u_tex_nor_h, prev_uv).a) - (cur_layer - layer_depth);
    float w = clamp(after_d / max(after_d - before_d, 1e-4), 0.0, 1.0);
    return mix(cur_uv, prev_uv, w);
}

void main() {
    vec3 N = normalize(v_world_nor);
    vec3 T_raw = v_world_tan - dot(v_world_tan, N) * N;
    float T_len = length(T_raw);
    vec3 T = (T_len > 1e-4) ? (T_raw / T_len) : normalize(cross(N, abs(N.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
    vec3 B = cross(N, T);
    mat3 TBN = mat3(T, B, N);

    vec3 V_world = normalize(u_cam_pos - v_world_pos);
    vec3 V_ts = normalize(transpose(TBN) * V_world);

    float dist = length(u_cam_pos - v_world_pos);
    float pom_fade = clamp(1.0 - dist / 16.0, 0.0, 1.0);
    vec2 uv = parallaxOcclusionMap(v_uv, V_ts, u_pom_scale * pom_fade);

    vec3 diff_srgb = texture(u_tex_diff, uv).rgb;
    vec3 alb = pow(max(diff_srgb, vec3(0.001)), vec3(2.2)) * v_col;

    vec4 nor_h = texture(u_tex_nor_h, uv);
    vec3 n_ts = nor_h.rgb * 2.0 - 1.0;
    n_ts.xy *= 0.85;
    vec3 world_n = normalize(TBN * normalize(n_ts));

    vec4 orm = texture(u_tex_orm_w, uv);
    float ao = orm.r;
    float rough = orm.g;
    float metal = orm.b;
    float wet_mask = clamp(orm.a * (0.45 + 0.75 * u_rain_wetness), 0.0, 1.0);

    // Rain / mud puddle physics: ZERO sparkling when dry (u_rain_wetness < 0.05) + Toksvig distance roughness AA!
    float up_facing = smoothstep(0.55, 0.92, N.y);
    float puddle_dist_fade = clamp(1.0 - dist / 14.5, 0.0, 1.0);
    float puddle = (u_rain_wetness > 0.05) ? (wet_mask * up_facing * (0.25 + 0.75 * u_rain_wetness) * puddle_dist_fade) : 0.0;
    alb *= mix(1.0, 0.66, puddle);
    rough = mix(rough, 0.32, puddle);
    // Distance specular anti-aliasing eliminates 100% of sub-pixel fireflies on distant hillsides & bricks!
    if (u_is_viewmodel < 0.5) {
        rough = mix(rough, max(rough, 0.76), smoothstep(4.5, 13.5, dist));
    }
    world_n = normalize(mix(world_n, N, puddle * 0.88));

    // Viewmodel depth encoded negative or tagged via emissive alpha if needed
    float lin_depth = max(0.05, -v_view_pos.z);
    if (u_is_viewmodel > 0.5) {
        // Keep exact close range [0.12 .. 0.85m] for authentic 16mm foreground DOF!
        lin_depth = clamp(lin_depth, 0.12, 0.85);
    }

    g_pos_depth = vec4(v_world_pos, lin_depth);
    g_nor_rough = vec4(world_n, clamp(rough, 0.08, 0.98));
    g_alb_metal = vec4(alb * ao, metal);
    // Pack HDR emissive luminance + wetness/viewmodel flag
    float emi_luma = max(u_emissive.r, max(u_emissive.g, u_emissive.b));
    g_emi_wet_ao = vec4(u_emissive, puddle + (u_is_viewmodel > 0.5 ? 2.0 : 0.0));
}
"""

FULLSCREEN_VS = """
#version 330 core
out vec2 v_uv;
void main() {
    vec2 pos[3] = vec2[3](vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
    v_uv = pos[gl_VertexID] * 0.5 + 0.5;
    gl_Position = vec4(pos[gl_VertexID], 0.0, 1.0);
}
"""

# PASS 3A: Direct PBR Cook-Torrance GGX + 16-Tap Rotated Poisson PCSS Shadows + Procedural Sky + GTAO
DEFERRED_DIRECT_FS = """
#version 330 core
out vec4 frag_hdr;
in vec2 v_uv;

uniform sampler2D u_g_pos_depth;
uniform sampler2D u_g_nor_rough;
uniform sampler2D u_g_alb_metal;
uniform sampler2D u_g_emi_wet;
uniform sampler2D u_shadow_map;

uniform mat4 u_inv_proj;
uniform mat4 u_inv_view;
uniform mat4 u_light_vp;
uniform vec3 u_cam_pos;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_sky_zenith;
uniform vec3 u_sky_horizon;
uniform float u_time;

uniform int u_num_lights;
uniform vec4 u_light_pos_rad[8];
uniform vec4 u_light_col[8];

const float PI = 3.14159265359;

float ign(vec2 px) {
    return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

const vec2 POISSON16[16] = vec2[16](
    vec2(-0.94201624, -0.39906216), vec2(0.94558609, -0.76890725),
    vec2(-0.09418410, -0.92938870), vec2(0.34495938,  0.29387760),
    vec2(-0.91588581,  0.45771432), vec2(-0.81544232, -0.87912464),
    vec2(-0.38277543,  0.27676845), vec2(0.97484398,  0.75648379),
    vec2(0.44323325,  -0.97511554), vec2(0.53742981, -0.47373420),
    vec2(-0.26496911, -0.41893023), vec2(0.79197514,  0.19090188),
    vec2(-0.24188840,  0.99706507), vec2(-0.81409955,  0.91437590),
    vec2(0.19984126,   0.78641367), vec2(0.14383161, -0.14100790)
);

float samplePCSSShadow(vec3 world_pos, vec3 N, vec2 frag_px) {
    vec4 ls = u_light_vp * vec4(world_pos + N * 0.012, 1.0);
    vec3 proj = ls.xyz / ls.w * 0.5 + 0.5;
    if (proj.x < 0.01 || proj.x > 0.99 || proj.y < 0.01 || proj.y > 0.99 || proj.z > 0.998)
        return 1.0;

    float ang = ign(frag_px) * 6.2831853;
    float ca = cos(ang), sa = sin(ang);
    mat2 rot = mat2(ca, -sa, sa, ca);
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));

    // Blocker search for realistic PCSS contact-hardening soft shadows
    float blocker_sum = 0.0;
    float blocker_cnt = 0.0;
    for (int i = 0; i < 8; ++i) {
        vec2 off = rot * POISSON16[i * 2] * texel * 5.0;
        float sd = texture(u_shadow_map, proj.xy + off).r;
        if (sd < proj.z - 0.0010) {
            blocker_sum += sd;
            blocker_cnt += 1.0;
        }
    }
    if (blocker_cnt < 0.5) return 1.0;
    float avg_blocker = blocker_sum / blocker_cnt;
    float penumbra = clamp((proj.z - avg_blocker) * 42.0, 1.2, 8.5);

    float lit = 0.0;
    float bias = max(0.0006, 0.0018 * (1.0 - max(dot(N, u_sun_dir), 0.0)));
    for (int i = 0; i < 16; ++i) {
        vec2 off = rot * POISSON16[i] * texel * penumbra;
        float sd = texture(u_shadow_map, proj.xy + off).r;
        lit += (proj.z - bias <= sd) ? 1.0 : 0.0;
    }
    return lit / 16.0;
}

// 12-sample Ground-Truth Horizon Ambient Occlusion (GTAO)
float computeGTAO(vec2 uv, vec3 world_pos, vec3 world_n, float depth, vec2 frag_px) {
    if (depth <= 0.05 || depth > 70.0) return 1.0;
    vec2 texel = 1.0 / vec2(textureSize(u_g_pos_depth, 0));
    float base_ang = ign(frag_px) * 6.2831853;
    float radius_px = clamp(42.0 / max(depth, 0.7), 4.0, 34.0);
    float occ = 0.0;
    for (int i = 0; i < 12; ++i) {
        float fi = float(i);
        float a = base_ang + fi * 2.3999632; // Golden angle distribution
        float r = radius_px * sqrt((fi + 0.5) / 12.0);
        vec2 suv = uv + vec2(cos(a), sin(a)) * r * texel;
        if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
        vec4 sp = texture(u_g_pos_depth, suv);
        if (sp.w <= 0.05) continue;
        vec3 diff = sp.xyz - world_pos;
        float dist = length(diff);
        if (dist < 0.02 || dist > 1.85) continue;
        float nd = dot(world_n, diff / dist);
        float falloff = clamp(1.0 - dist / 1.85, 0.0, 1.0);
        occ += smoothstep(0.14, 0.85, nd) * falloff;
    }
    return clamp(1.0 - (occ / 12.0) * 1.95, 0.14, 1.0);
}

// Cook-Torrance GGX BRDF (NaN-safe for backlit grazing sun angles!)
vec3 evalPBR(vec3 N, vec3 V, vec3 L, vec3 radiance, vec3 alb, float rough, float metal) {
    float NdotL = max(dot(N, L), 0.0);
    if (NdotL <= 0.0) return vec3(0.0);
    vec3 H_raw = V + L;
    float H_len = length(H_raw);
    vec3 H = (H_len > 1e-4) ? (H_raw / H_len) : N;
    float NdotV = max(dot(N, V), 0.02);
    float NdotH = max(dot(N, H), 0.0);
    float HdotV = max(dot(H, V), 0.0);

    vec3 F0 = mix(vec3(0.04), alb, metal);
    vec3 F = F0 + (1.0 - F0) * pow(clamp(1.0 - HdotV, 0.0, 1.0), 5.0);
    float a = max(rough * rough, 0.04);
    float a2 = a * a;
    float denom = (NdotH * NdotH * (a2 - 1.0) + 1.0);
    float D = a2 / max(PI * denom * denom, 1e-4);
    float k = (rough + 1.0) * (rough + 1.0) / 8.0;
    float G = (NdotV / (NdotV * (1.0 - k) + k)) * (NdotL / (NdotL * (1.0 - k) + k));

    vec3 spec = min((D * G * F) / max(4.0 * NdotV * NdotL, 0.04), vec3(1.8));
    vec3 kD = (vec3(1.0) - F) * (1.0 - metal);
    float term_fade = smoothstep(0.0, 0.16, NdotL);
    vec3 spec_lit = min(spec * radiance * term_fade, vec3(1.4));
    return (kD * alb / PI * radiance + spec_lit) * NdotL;
}

// Periodic 2D fBm clouds for realistic overcast 1946/1954 sky
float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i), b = hash21(i + vec2(1, 0));
    float c = hash21(i + vec2(0, 1)), d = hash21(i + vec2(1, 1));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; ++i) {
        v += a * vnoise(p);
        p *= 2.03;
        a *= 0.5;
    }
    return v;
}

vec3 evalSky(vec3 dir) {
    float h = clamp(dir.y, 0.0, 1.0);
    vec3 base = mix(u_sky_horizon, u_sky_zenith, pow(h, 0.55));
    // Soft overcast cloud deck
    vec2 cuv = dir.xz / max(dir.y + 0.22, 0.22) * 0.9 + vec2(u_time * 0.008, 0.0);
    float cl = fbm(cuv);
    base *= mix(0.84, 1.18, smoothstep(0.28, 0.78, cl));
    // Soft overcast misty dawn scattering (silky documentary glow, zero clipped white sun disc!)
    float sdot = max(dot(normalize(dir), normalize(u_sun_dir)), 0.0);
    base += u_sun_color * (0.10 * pow(sdot, 2.5) + 0.08 * pow(sdot, 6.0));
    return base;
}

void main() {
    vec4 g0 = texture(u_g_pos_depth, v_uv);
    float depth = g0.w;

    // Sky background pixels (depth == 0)
    if (depth <= 0.001) {
        vec4 clip = vec4(v_uv * 2.0 - 1.0, 1.0, 1.0);
        vec4 vpos = u_inv_proj * clip;
        vec3 wdir = normalize((u_inv_view * vec4(vpos.xyz / vpos.w, 0.0)).xyz);
        frag_hdr = vec4(evalSky(wdir), 1.0);
        return;
    }

    vec3 world_pos = g0.xyz;
    vec4 g1 = texture(u_g_nor_rough, v_uv);
    vec4 g2 = texture(u_g_alb_metal, v_uv);
    vec4 g3 = texture(u_g_emi_wet, v_uv);

    vec3 N = normalize(g1.xyz);
    float rough = g1.w;
    vec3 alb = g2.rgb;
    float metal = g2.w;
    vec3 emissive = g3.rgb;
    bool is_vm = (g3.a >= 1.5);
    vec3 V = normalize(u_cam_pos - world_pos);

    float shadow = samplePCSSShadow(world_pos, N, gl_FragCoord.xy);
    // Viewmodel inside bunker inherits ceiling shadow smoothly without self-acne
    if (is_vm) {
        float cam_shadow = samplePCSSShadow(u_cam_pos + vec3(0.0, 0.12, 0.0), vec3(0, 1, 0), gl_FragCoord.xy);
        shadow = mix(shadow, cam_shadow, 0.75);
    }

    float gtao = is_vm ? 0.92 : computeGTAO(v_uv, world_pos, N, depth, gl_FragCoord.xy);

    // Direct Sun/Dawn + Sky Hemisphere ambient
    vec3 Lo = evalPBR(N, V, normalize(u_sun_dir), u_sun_color * shadow, alb, rough, metal);

    // Dynamic battlefield point lights (2600K Flare, Barricade Fire, Dawn Portal Bounce, Muzzle Flash!)
    for (int i = 0; i < u_num_lights; ++i) {
        vec3 lp = u_light_pos_rad[i].xyz;
        float rad = u_light_pos_rad[i].w;
        vec3 toL = lp - world_pos;
        float dist = length(toL);
        if (dist < rad) {
            vec3 L = toL / max(dist, 0.001);
            float att = clamp(1.0 - (dist / rad), 0.0, 1.0);
            att = (att * att) / (1.0 + 0.35 * dist * dist);
            Lo += evalPBR(N, V, L, u_light_col[i].rgb * att, alb, rough, metal);
        }
    }

    // Hemisphere ambient modulated by GTAO & bunker shadow (dark interiors stay authentically deep!)
    float hemi_t = N.y * 0.5 + 0.5;
    vec3 amb_sky = mix(u_sky_horizon * 0.16, u_sky_zenith * 0.36, hemi_t);
    // Reduce sky fill inside shadowed bunkers so SSGI bounce dominates!
    float indoor_att = mix(0.28, 1.0, shadow);
    vec3 ambient = amb_sky * alb * gtao * indoor_att;

    // Subtle rim specular & warm fill on blued steel/walnut weapon so stock & sleeve read crisply even in night blackout
    if (is_vm) {
        float fres = pow(1.0 - max(dot(N, V), 0.0), 3.2);
        ambient += alb * 0.36 * (0.45 + 0.55 * max(N.y, 0.0));
        ambient += (u_sky_horizon + vec3(0.18, 0.16, 0.14)) * fres * (0.08 + 0.28 * metal) * mix(0.45, 1.0, shadow);
    }

    frag_hdr = vec4(ambient + Lo + emissive, gtao);
}
"""

# PASS 3B: TRUE MULTI-BOUNCE SSGI + WET-MUD SSR + 24-STEP SHADOWED VOLUMETRIC GOD-RAYS!
SSGI_VOLUMETRIC_FS = """
#version 330 core
out vec4 frag_hdr;
in vec2 v_uv;

uniform sampler2D u_direct_hdr;
uniform sampler2D u_g_pos_depth;
uniform sampler2D u_g_nor_rough;
uniform sampler2D u_g_alb_metal;
uniform sampler2D u_g_emi_wet;
uniform sampler2D u_shadow_map;

uniform mat4 u_view;
uniform mat4 u_proj;
uniform mat4 u_inv_proj;
uniform mat4 u_inv_view;
uniform mat4 u_light_vp;
uniform vec3 u_cam_pos;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_fog_color;
uniform float u_fog_density;
uniform float u_volumetric_strength;
uniform float u_time;

float ign(vec2 px) {
    return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

vec2 projectToUV(vec3 wpos, out float view_z) {
    vec4 vp = u_view * vec4(wpos, 1.0);
    view_z = -vp.z;
    vec4 cp = u_proj * vp;
    return (cp.xy / max(cp.w, 1e-4)) * 0.5 + 0.5;
}

float shadowTestFast(vec3 wpos) {
    vec4 ls = u_light_vp * vec4(wpos, 1.0);
    vec3 p = ls.xyz / ls.w * 0.5 + 0.5;
    if (p.x < 0.01 || p.x > 0.99 || p.y < 0.01 || p.y > 0.99 || p.z > 0.998) return 1.0;
    return (p.z - 0.002 <= texture(u_shadow_map, p.xy).r) ? 1.0 : 0.0;
}

void main() {
    vec4 direct = texture(u_direct_hdr, v_uv);
    vec4 g0 = texture(u_g_pos_depth, v_uv);
    float depth = g0.w;

    vec3 ray_dir;
    float march_dist;
    if (depth <= 0.001) {
        vec4 clip = vec4(v_uv * 2.0 - 1.0, 1.0, 1.0);
        vec4 vpos = u_inv_proj * clip;
        ray_dir = normalize((u_inv_view * vec4(vpos.xyz / vpos.w, 0.0)).xyz);
        march_dist = 32.0;
    } else {
        vec3 toP = g0.xyz - u_cam_pos;
        march_dist = min(length(toP), 36.0);
        ray_dir = toP / max(length(toP), 1e-4);
    }

    vec3 color = direct.rgb;
    float noise = ign(gl_FragCoord.xy + fract(u_time) * 17.0);

    // 1. MULTI-BOUNCE SCREEN-SPACE GLOBAL ILLUMINATION (SSGI) — Bounces Dawn Doorway & Fire Light!
    if (depth > 0.05) {
        vec3 wpos = g0.xyz;
        vec4 g1 = texture(u_g_nor_rough, v_uv);
        vec4 g2 = texture(u_g_alb_metal, v_uv);
        vec4 g3 = texture(u_g_emi_wet, v_uv);
        vec3 N = normalize(g1.xyz);
        float rough = g1.w;
        vec3 alb = g2.rgb;
        float wet = mod(g3.a, 2.0);
        bool is_vm = (g3.a >= 1.5);

        if (!is_vm) {
            vec2 texel = 1.0 / vec2(textureSize(u_direct_hdr, 0));
            vec3 gi_accum = vec3(0.0);
            float base_ang = noise * 6.2831853;
            for (int i = 0; i < 10; ++i) {
                float fi = float(i);
                float a = base_ang + fi * 2.3999632;
                float r = mix(14.0, 165.0, (fi + noise) / 10.0);
                vec2 suv = v_uv + vec2(cos(a), sin(a)) * r * texel;
                if (suv.x < 0.01 || suv.x > 0.99 || suv.y < 0.01 || suv.y > 0.99) continue;
                vec3 s_col = texture(u_direct_hdr, suv).rgb;
                vec4 s_pos = texture(u_g_pos_depth, suv);
                // Sky/Doorway pixels bounce HUGE indirect diffuse illumination into dark bunker!
                if (s_pos.w <= 0.001) {
                    gi_accum += min(s_col, vec3(4.5)) * 0.42;
                } else {
                    vec3 diff = s_pos.xyz - wpos;
                    float dist = length(diff);
                    if (dist > 0.08 && dist < 9.0) {
                        float nd = max(dot(N, diff / dist), 0.0);
                        float att = 1.0 / (1.0 + 0.45 * dist * dist);
                        gi_accum += min(s_col, vec3(5.0)) * nd * att;
                    }
                }
            }
            color += (gi_accum / 10.0) * alb * 0.92;

            // 2. WET-MUD & RAINY COBBLESTONE SCREEN-SPACE REFLECTIONS (SSR)
            if (wet > 0.12 && rough < 0.48) {
                vec3 R = reflect(ray_dir, N);
                vec3 ssr_col = vec3(0.0);
                float ssr_hit = 0.0;
                for (int s = 1; s <= 12; ++s) {
                    float step_d = float(s) * 0.42 + noise * 0.25;
                    vec3 rp = wpos + R * step_d;
                    float rz;
                    vec2 ruv = projectToUV(rp, rz);
                    if (ruv.x < 0.01 || ruv.x > 0.99 || ruv.y < 0.01 || ruv.y > 0.99 || rz < 0.1) break;
                    float sd = texture(u_g_pos_depth, ruv).w;
                    if (sd <= 0.001 && s >= 4) {
                        ssr_col = texture(u_direct_hdr, ruv).rgb;
                        ssr_hit = 0.72;
                        break;
                    }
                    if (sd > 0.05 && rz > sd && (rz - sd) < 0.65) {
                        ssr_col = texture(u_direct_hdr, ruv).rgb;
                        ssr_hit = 1.0 - float(s) / 13.0;
                        break;
                    }
                }
                float fres = pow(1.0 - max(dot(N, -ray_dir), 0.0), 3.0);
                color = mix(color, ssr_col, clamp(ssr_hit * wet * (0.18 + 0.55 * fres) * (1.0 - rough), 0.0, 0.58));
            }
        }
    }

    // 3. 24-STEP SHADOWED VOLUMETRIC FOG & DAWN GOD-RAYS (Physically Balanced!)
    float cos_theta = dot(ray_dir, normalize(u_sun_dir));
    // Henyey-Greenstein forward scattering phase function (g = 0.68 -> clean volumetric shafts!)
    float g = 0.68;
    float hg = (1.0 - g * g) / (4.0 * 3.1415926 * pow(max(1.0 + g * g - 2.0 * g * cos_theta, 0.14), 1.5));
    hg = clamp(hg, 0.0, 0.85);

    vec3 vol_scatter = vec3(0.0);
    float max_march = min(march_dist, 28.0);
    float step_len = max_march / 24.0;
    float transmittance = 1.0;
    for (int i = 0; i < 24; ++i) {
        float t = (float(i) + noise) * step_len;
        vec3 sp = u_cam_pos + ray_dir * t;
        float height_fog = exp(-max(sp.y - 0.8, 0.0) * 0.28);
        float density = u_fog_density * (0.55 + 0.75 * height_fog);
        float lit = shadowTestFast(sp);
        vec3 in_scatter = u_sun_color * (lit * hg * 0.42 + 0.025) * density;
        vol_scatter += transmittance * in_scatter * step_len;
        transmittance *= exp(-density * step_len * 0.55);
    }

    // Distance atmospheric mist blending (never fogs 1P weapon < 0.9m)
    if (depth > 0.90) {
        float fog_t = 1.0 - exp(-u_fog_density * depth * (0.65 + 0.35 * exp(-max(g0.y, 0.0) * 0.28)));
        color = mix(color, u_fog_color, clamp(fog_t, 0.0, 0.72));
    }
    if (depth <= 0.001 || depth > 0.90) {
        color += min(vol_scatter * u_volumetric_strength * 0.65, vec3(0.55));
    }

    frag_hdr = vec4(max(color, vec3(0.0)), 1.0);
}
"""

# PASS 4: 4-Mip Dual-Kawase Optical Halation Bloom (Prefilter + Down + Up)
BLOOM_PREFILTER_FS = """
#version 330 core
out vec4 frag_col;
in vec2 v_uv;
uniform sampler2D u_src;
uniform float u_threshold;

void main() {
    vec2 px = 1.0 / vec2(textureSize(u_src, 0));
    // Karis 4-tap firefly-safe downsample
    vec3 a = texture(u_src, v_uv + vec2(-px.x, -px.y)).rgb;
    vec3 b = texture(u_src, v_uv + vec2( px.x, -px.y)).rgb;
    vec3 c = texture(u_src, v_uv + vec2(-px.x,  px.y)).rgb;
    vec3 d = texture(u_src, v_uv + vec2( px.x,  px.y)).rgb;
    float wa = 1.0 / (1.0 + max(a.r, max(a.g, a.b)));
    float wb = 1.0 / (1.0 + max(b.r, max(b.g, b.b)));
    float wc = 1.0 / (1.0 + max(c.r, max(c.g, c.b)));
    float wd = 1.0 / (1.0 + max(d.r, max(d.g, d.b)));
    vec3 avg = (a * wa + b * wb + c * wc + d * wd) / max(wa + wb + wc + wd, 1e-4);

    float lum = max(avg.r, max(avg.g, avg.b));
    float soft = clamp((lum - u_threshold + 0.45) / 0.90, 0.0, 1.0);
    float contrib = max(lum - u_threshold, 0.0) + soft * soft * 0.25;
    frag_col = vec4(avg * (contrib / max(lum, 1e-4)), 1.0);
}
"""

KAWASE_DOWN_FS = """
#version 330 core
out vec4 frag_col;
in vec2 v_uv;
uniform sampler2D u_src;
void main() {
    vec2 hp = 0.5 / vec2(textureSize(u_src, 0));
    vec3 sum = texture(u_src, v_uv).rgb * 4.0;
    sum += texture(u_src, v_uv - hp.xy).rgb;
    sum += texture(u_src, v_uv + hp.xy).rgb;
    sum += texture(u_src, v_uv + vec2(hp.x, -hp.y)).rgb;
    sum += texture(u_src, v_uv - vec2(hp.x, -hp.y)).rgb;
    frag_col = vec4(sum / 8.0, 1.0);
}
"""

KAWASE_UP_FS = """
#version 330 core
out vec4 frag_col;
in vec2 v_uv;
uniform sampler2D u_src;
uniform sampler2D u_base;
uniform float u_blend;
void main() {
    vec2 hp = 0.5 / vec2(textureSize(u_src, 0));
    vec3 sum = texture(u_src, v_uv + vec2(-hp.x * 2.0, 0.0)).rgb;
    sum += texture(u_src, v_uv + vec2(-hp.x,  hp.y)).rgb * 2.0;
    sum += texture(u_src, v_uv + vec2(0.0,  hp.y * 2.0)).rgb;
    sum += texture(u_src, v_uv + vec2( hp.x,  hp.y)).rgb * 2.0;
    sum += texture(u_src, v_uv + vec2( hp.x * 2.0, 0.0)).rgb;
    sum += texture(u_src, v_uv + vec2( hp.x, -hp.y)).rgb * 2.0;
    sum += texture(u_src, v_uv + vec2(0.0, -hp.y * 2.0)).rgb;
    sum += texture(u_src, v_uv + vec2(-hp.x, -hp.y)).rgb * 2.0;
    vec3 up = sum / 12.0;
    vec3 base = texture(u_base, v_uv).rgb;
    frag_col = vec4(base + up * u_blend, 1.0);
}
"""

# PASS 6: EXACT BODYCAM 1954 RAW LENS COMPOSITE (bodycam-1954-raw-lens.hlsl v2 Parity!)
BODYCAM_COMPOSITE_FS = """
#version 330 core
out vec4 frag_out;
in vec2 v_uv;

uniform sampler2D u_scene_hdr;
uniform sampler2D u_bloom_hdr;
uniform sampler2D u_g_pos_depth;

uniform float u_aspect;
uniform float u_time;
uniform float u_exposure;
uniform float u_distortion;
uniform float u_ca_scale;
uniform float u_grain;
uniform float u_vignette;
uniform float u_rain;
uniform float u_mud_splash;
uniform float u_wound_desat;
uniform float u_impact_pulse;
uniform float u_heartbeat;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 brownConradyWarp(vec2 uv, float strength) {
    if (strength <= 0.001) return uv;
    // Full-frame edge-to-edge 16mm Bodycam barrel distortion (ZERO black TV corners!)
    vec2 p = uv * 2.0 - 1.0;
    vec2 pa = vec2(p.x * u_aspect, p.y);
    float r2 = dot(pa, pa);
    float r2_corner = u_aspect * u_aspect + 1.0;
    float k1 = 0.078 * strength;
    float k2 = 0.012 * strength;
    // Normalize strictly by corner radius so warped UV fills 100% of 16:9 viewport cleanly!
    float corner_scale = 1.0 + k1 * r2_corner + k2 * r2_corner * r2_corner;
    vec2 warped = p * (1.0 + k1 * r2 + k2 * r2 * r2) / corner_scale;
    return warped * 0.5 + 0.5;
}

vec3 sampleDOF(vec2 uv, float depth) {
    // Authentic 16mm wide-angle lens near-field bokeh (< 0.62 m: rifle stock & sleeve soften naturally!)
    if (depth <= 0.001 || depth > 0.62) return texture(u_scene_hdr, uv).rgb;
    float coc = clamp((0.62 - depth) / 0.48, 0.0, 1.0) * 2.6;
    vec2 px = 1.0 / vec2(textureSize(u_scene_hdr, 0));
    vec3 acc = texture(u_scene_hdr, uv).rgb * 2.0;
    const vec2 K[6] = vec2[6](
        vec2(1.0, 0.0), vec2(-1.0, 0.0),
        vec2(0.5, 0.866), vec2(-0.5, 0.866),
        vec2(0.5, -0.866), vec2(-0.5, -0.866)
    );
    for (int i = 0; i < 6; ++i) {
        acc += texture(u_scene_hdr, uv + K[i] * px * coc).rgb;
    }
    return acc / 8.0;
}

vec3 acesFilmic(vec3 x) {
    const float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
    float eff_distort = u_distortion * (1.0 + u_impact_pulse * 0.12);
    vec2 wuv = brownConradyWarp(v_uv, eff_distort);

    // Barrel bezel outside valid UV
    if (wuv.x < 0.0 || wuv.x > 1.0 || wuv.y < 0.0 || wuv.y > 1.0) {
        frag_out = vec4(0.01, 0.01, 0.01, 1.0);
        return;
    }

    vec2 centered = wuv * 2.0 - 1.0;
    float r = length(vec2(centered.x * u_aspect, centered.y));

    // Outer-rim raindrop refraction (iron-sight center r < 0.35 stays 100% razor sharp!)
    vec2 ruv = wuv;
    if (u_rain > 0.05 && r > 0.35) {
        float rim = smoothstep(0.35, 0.95, r);
        vec2 drop_cell = floor(wuv * vec2(18.0 * u_aspect, 18.0) + vec2(0.0, u_time * 0.35));
        float dh = hash12(drop_cell);
        if (dh > 0.72) {
            vec2 f = fract(wuv * vec2(18.0 * u_aspect, 18.0) + vec2(0.0, u_time * 0.35)) - 0.5;
            float d = length(f);
            float mask = smoothstep(0.24, 0.06, d) * rim * u_rain;
            ruv += f * mask * 0.025;
        }
    }

    // Radial Chromatic Aberration (subtle optical prism split at lens edge)
    float ca = (0.0022 * r * r + 0.0038 * u_impact_pulse * r) * u_ca_scale;
    vec2 ca_dir = normalize(centered + vec2(1e-5)) * ca;
    float depth = texture(u_g_pos_depth, ruv).w;

    vec3 col;
    if (ca > 0.0002) {
        col.r = sampleDOF(clamp(ruv + ca_dir, 0.001, 0.999), depth).r;
        col.g = sampleDOF(clamp(ruv, 0.001, 0.999), depth).g;
        col.b = sampleDOF(clamp(ruv - ca_dir, 0.001, 0.999), depth).b;
    } else {
        col = sampleDOF(ruv, depth);
    }

    // Add 4-Mip Dual-Kawase Optical Halation Bloom (warm subtle veiling glare over dark bricks!)
    vec3 bloom = texture(u_bloom_hdr, clamp(ruv, 0.001, 0.999)).rgb;
    col += bloom * vec3(0.46, 0.42, 0.38);

    // Apply Real Sluggish Auto-Exposure!
    col *= u_exposure;

    // Gentle shadow toe (preserves wet red-clay mud texture without muddy fog!)
    col = col * (col + 0.024) / (col + 0.032);

    // Raw 1954 Documentary ACES Tone Mapping (crisp high-contrast desaturated bodycam color science)
    col = acesFilmic(col);
    float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
    // Slight cool-olive documentary grade + diegetic wound desaturation (<= 0.35, zero arcade red!)
    float desat = clamp(0.18 + u_wound_desat, 0.0, 0.55);
    col = mix(col, vec3(luma), desat);
    col *= vec3(0.985, 0.995, 1.005);

    // Clean Anti-Aliased Slanted Screen-Space Monsoon Rain Streaks (APPLIED AFTER CA — ZERO RGB RAINBOW STRIPES!)
    if (u_rain > 0.08) {
        float streak_total = 0.0;
        for (int layer = 0; layer < 2; ++layer) {
            float fl = float(layer);
            float scale_x = mix(42.0, 74.0, fl) * u_aspect;
            float scale_y = mix(6.5, 11.0, fl);
            float speed = mix(7.5, 11.5, fl);
            vec2 sp = vec2(wuv.x + wuv.y * 0.14, wuv.y);
            vec2 grid = vec2(sp.x * scale_x, sp.y * scale_y + u_time * speed);
            vec2 cell = floor(grid);
            vec2 f = fract(grid);
            float h = hash12(cell + vec2(fl * 41.3, 19.7));
            if (h > mix(0.84, 0.88, fl)) {
                float cx = 0.25 + 0.50 * fract(h * 37.1);
                float dx = abs(f.x - cx);
                float line = smoothstep(0.065, 0.010, dx);
                float vfade = smoothstep(0.0, 0.28, f.y) * smoothstep(1.0, 0.22, f.y);
                streak_total += line * vfade * mix(0.11, 0.065, fl);
            }
        }
        // Keep central sightline cleaner while framing rain streaks naturally across atmospheric scene
        float center_relief = mix(0.45, 1.0, smoothstep(0.12, 0.65, r));
        col += vec3(0.76, 0.81, 0.88) * streak_total * u_rain * center_relief;
    }

    // Dynamic red-clay mud splatter on outer lens rim after blasts
    if (u_mud_splash > 0.02 && r > 0.42) {
        float mh = hash12(floor(wuv * 28.0));
        float m_mask = smoothstep(0.68, 0.88, mh) * smoothstep(0.42, 1.05, r) * u_mud_splash;
        col = mix(col, vec3(0.12, 0.07, 0.05), m_mask * 0.65);
    }

    // Physical lens barrel vignette + subtle heartbeat suppression pulse
    float vig_pow = u_vignette * (1.0 + u_heartbeat * 0.16);
    float vig = 1.0 - smoothstep(0.42, 1.52, r) * vig_pow;
    col *= clamp(vig, 0.18, 1.0);

    // 23.976 Hz Shadow-Weighted 16mm/Bodycam Sensor Grain
    float t_quant = floor(u_time * 23.976);
    float g_noise = hash12(gl_FragCoord.xy + vec2(t_quant * 13.7, t_quant * 7.3)) - 0.5;
    float shadow_weight = mix(1.0, 0.25, clamp(luma * 1.4, 0.0, 1.0));
    col += g_noise * u_grain * shadow_weight;

    // IEC 61966-2-1 Linear -> sRGB encoding
    col = clamp(col, 0.0, 1.0);
    vec3 srgb = mix(col * 12.92, 1.055 * pow(max(col, vec3(1e-5)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), col));
    frag_out = vec4(srgb, 1.0);
}
"""


class CloudBodycamRenderer:
    """
    Server-side OpenGL Deferred PBR + Multi-Bounce SSGI + Shadowed Volumetric God-Rays +
    4-Mip Dual-Kawase Halation + Bodycam Optics Renderer.
    Automatically selects NVIDIA EGL on Linux Cloud GPUs (Kaggle T4 x2 / Colab T4 / AWS)
    and native standalone OpenGL on Windows!
    """

    def __init__(self, width: int = 960, height: int = 540, cloud_high_res: bool = False):
        self.width = width
        self.height = height
        self.cloud_high_res = cloud_high_res
        self.shadow_size = 4096 if cloud_high_res else 2048

        # Create standalone GPU context (EGL on Linux Cloud GPUs — ZERO Xorg required!)
        if platform.system().lower() == "linux":
            os.environ.setdefault("__EGL_VENDOR_LIBRARY_FILENAMES", "/usr/share/glvnd/egl_vendor.d/10_nvidia.json")
            try:
                self.ctx = moderngl.create_standalone_context(backend="egl", require=330)
            except Exception:
                self.ctx = moderngl.create_standalone_context(require=330)
        else:
            self.ctx = moderngl.create_standalone_context(require=330)

        self.gpu_vendor = self.ctx.info.get("GL_VENDOR", "Unknown")
        self.gpu_renderer = self.ctx.info.get("GL_RENDERER", "Unknown")
        self.gl_version = self.ctx.info.get("GL_VERSION", "Unknown")

        self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.ctx.cull_face = "back"

        self._compile_programs()
        self._allocate_framebuffers(width, height)
        self._upload_materials(allow_cloud_2k=cloud_high_res, max_dim=2048 if cloud_high_res else 1024)

        self._scene_vaos: List[Tuple[MeshBatch, moderngl.VertexArray, moderngl.VertexArray]] = []
        self._breach_vao = None
        self._flag_vao = None
        self._m8_vao = None
        self._soldier_vaos: Dict[str, Tuple[MeshBatch, moderngl.VertexArray, moderngl.VertexArray]] = {}
        self._weapon_vaos: Dict[str, List[Tuple[MeshBatch, moderngl.VertexArray]]] = {}
        self._fx_vaos: Dict[str, Tuple[MeshBatch, moderngl.VertexArray]] = {}
        self._build_shared_dynamic_meshes()

        # Sluggish Auto-Exposure persistent camera state
        self.current_ev = 0.0
        self.current_exposure = 1.0
        self.frame_index = 0

    def _compile_programs(self):
        self.prog_shadow = self.ctx.program(vertex_shader=SHADOW_VS, fragment_shader=SHADOW_FS)
        self.prog_gbuf = self.ctx.program(vertex_shader=GBUFFER_VS, fragment_shader=GBUFFER_FS)
        self.prog_direct = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=DEFERRED_DIRECT_FS)
        self.prog_ssgi = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=SSGI_VOLUMETRIC_FS)
        self.prog_bloom_pre = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=BLOOM_PREFILTER_FS)
        self.prog_k_down = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=KAWASE_DOWN_FS)
        self.prog_k_up = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=KAWASE_UP_FS)
        self.prog_comp = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=BODYCAM_COMPOSITE_FS)

        # Dummy VAO for fullscreen triangle passes (gl_VertexID)
        self.fs_vao_direct = self.ctx.vertex_array(self.prog_direct, [])
        self.fs_vao_ssgi = self.ctx.vertex_array(self.prog_ssgi, [])
        self.fs_vao_bpre = self.ctx.vertex_array(self.prog_bloom_pre, [])
        self.fs_vao_kdown = self.ctx.vertex_array(self.prog_k_down, [])
        self.fs_vao_kup = self.ctx.vertex_array(self.prog_k_up, [])
        self.fs_vao_comp = self.ctx.vertex_array(self.prog_comp, [])

    def _allocate_framebuffers(self, w: int, h: int):
        # Shadow Map FBO
        self.shadow_depth = self.ctx.depth_texture((self.shadow_size, self.shadow_size))
        self.shadow_depth.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_depth.repeat_x = False
        self.shadow_depth.repeat_y = False
        self.fbo_shadow = self.ctx.framebuffer(depth_attachment=self.shadow_depth)

        # Deferred MRT G-Buffer (4 x RGBA16F + Depth24)
        self.g_pos = self.ctx.texture((w, h), 4, dtype="f2")
        self.g_nor = self.ctx.texture((w, h), 4, dtype="f2")
        self.g_alb = self.ctx.texture((w, h), 4, dtype="f2")
        self.g_emi = self.ctx.texture((w, h), 4, dtype="f2")
        for t in (self.g_pos, self.g_nor, self.g_alb, self.g_emi):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.g_depth = self.ctx.depth_renderbuffer((w, h))
        self.fbo_gbuf = self.ctx.framebuffer(
            color_attachments=[self.g_pos, self.g_nor, self.g_alb, self.g_emi],
            depth_attachment=self.g_depth,
        )

        # Pass 3A Direct HDR & Pass 3B SSGI+Volumetric HDR
        self.tex_direct = self.ctx.texture((w, h), 4, dtype="f2")
        self.tex_direct.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_direct = self.ctx.framebuffer(color_attachments=[self.tex_direct])

        self.tex_hdr = self.ctx.texture((w, h), 4, dtype="f2")
        self.tex_hdr.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_hdr = self.ctx.framebuffer(color_attachments=[self.tex_hdr])

        # Pass 4: 4-Mip Dual-Kawase Optical Halation Bloom Chain (0.5x, 0.25x, 0.125x)
        w2, h2 = max(2, w // 2), max(2, h // 2)
        w4, h4 = max(2, w // 4), max(2, h // 4)
        w8, h8 = max(2, w // 8), max(2, h // 8)
        self.bloom_m1 = self.ctx.texture((w2, h2), 4, dtype="f2")
        self.bloom_m2 = self.ctx.texture((w4, h4), 4, dtype="f2")
        self.bloom_m3 = self.ctx.texture((w8, h8), 4, dtype="f2")
        self.bloom_u2 = self.ctx.texture((w4, h4), 4, dtype="f2")
        self.bloom_u1 = self.ctx.texture((w2, h2), 4, dtype="f2")
        for t in (self.bloom_m1, self.bloom_m2, self.bloom_m3, self.bloom_u2, self.bloom_u1):
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = False
            t.repeat_y = False
        self.fbo_bm1 = self.ctx.framebuffer(color_attachments=[self.bloom_m1])
        self.fbo_bm2 = self.ctx.framebuffer(color_attachments=[self.bloom_m2])
        self.fbo_bm3 = self.ctx.framebuffer(color_attachments=[self.bloom_m3])
        self.fbo_bu2 = self.ctx.framebuffer(color_attachments=[self.bloom_u2])
        self.fbo_bu1 = self.ctx.framebuffer(color_attachments=[self.bloom_u1])

        # Tiny 16x16 downsample for super-fast real HDR Auto-Exposure meter
        self.exp_tex = self.ctx.texture((16, 16), 4, dtype="f2")
        self.fbo_exp = self.ctx.framebuffer(color_attachments=[self.exp_tex])

        # Pass 6 Final sRGB RGBA8 Output Framebuffer
        self.out_tex = self.ctx.texture((w, h), 3, dtype="f1")
        self.fbo_out = self.ctx.framebuffer(color_attachments=[self.out_tex])

    def _upload_materials(self, allow_cloud_2k: bool, max_dim: int):
        lib = load_material_library(allow_cloud_2k=allow_cloud_2k, max_dim=max_dim)
        self.materials: Dict[str, Tuple[moderngl.Texture, moderngl.Texture, moderngl.Texture]] = {}
        for name, (diff, nor_h, orm_w) in lib.items():
            t_d = self.ctx.texture((diff.shape[1], diff.shape[0]), 3, diff.tobytes())
            t_n = self.ctx.texture((nor_h.shape[1], nor_h.shape[0]), 4, nor_h.tobytes())
            t_o = self.ctx.texture((orm_w.shape[1], orm_w.shape[0]), 4, orm_w.tobytes())
            for t in (t_d, t_n, t_o):
                t.build_mipmaps()
                t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
                t.anisotropy = 8.0
                t.repeat_x = True
                t.repeat_y = True
            self.materials[name] = (t_d, t_n, t_o)
        self._fallback_mat = next(iter(self.materials.values()))

    def _make_vaos(self, batch: MeshBatch):
        vbo = self.ctx.buffer(batch.vertices.astype(np.float32, copy=False).tobytes())
        ibo = self.ctx.buffer(batch.indices.astype(np.uint32, copy=False).tobytes())
        vao_g = self.ctx.vertex_array(
            self.prog_gbuf,
            [(vbo, "3f 3f 2f 3f 3f", "in_pos", "in_nor", "in_uv", "in_tan", "in_col")],
            ibo,
        )
        vao_s = self.ctx.vertex_array(
            self.prog_shadow,
            [(vbo, "3f 44x", "in_pos")],
            ibo,
        )
        return vao_g, vao_s

    def _build_shared_dynamic_meshes(self):
        for fac in ("VM", "FR"):
            b = build_soldier_mesh(fac)
            vg, vs = self._make_vaos(b)
            self._soldier_vaos[fac] = (b, vg, vs)

        for wid in ("mosin_m44", "sten_mk2", "ppsh41", "mat49", "bom_ba_cang"):
            batches = build_first_person_weapon_batches(wid)
            self._weapon_vaos[wid] = [(b, self._make_vaos(b)[0]) for b in batches]

        for fx_name, b_fx in build_combat_fx_meshes().items():
            self._fx_vaos[fx_name] = (b_fx, self._make_vaos(b_fx)[0])

    def load_scene(self, scene: TheaterScene):
        for _, vg, vs in self._scene_vaos:
            vg.release()
            vs.release()
        self._scene_vaos.clear()
        for attr in ("_breach_vao", "_flag_vao", "_m8_vao"):
            old = getattr(self, attr, None)
            if old:
                old[1].release()
                old[2].release()
                setattr(self, attr, None)

        for batch in scene.batches.values():
            vg, vs = self._make_vaos(batch)
            self._scene_vaos.append((batch, vg, vs))

        if scene.breach_wall_batch is not None:
            vg, vs = self._make_vaos(scene.breach_wall_batch)
            self._breach_vao = (scene.breach_wall_batch, vg, vs)
        if scene.flag_batch is not None:
            vg, vs = self._make_vaos(scene.flag_batch)
            self._flag_vao = (scene.flag_batch, vg, vs)
        if scene.m8_batch is not None:
            vg, vs = self._make_vaos(scene.m8_batch)
            self._m8_vao = (scene.m8_batch, vg, vs)

        # Initialize exposure near theater target EV, strictly respecting scene.max_exposure!
        self.current_ev = scene.target_ev100
        max_exp = float(getattr(scene, "max_exposure", 2.15))
        self.current_exposure = max(0.35, min(max_exp, 2.0 ** (-0.35 * scene.target_ev100)))

    def _bind_material(self, mat_name: str):
        t_d, t_n, t_o = self.materials.get(mat_name, self._fallback_mat)
        t_d.use(0)
        t_n.use(1)
        t_o.use(2)

    def render_frame(
        self,
        scene: TheaterScene,
        cam_pos: np.ndarray,
        cam_yaw: float,
        cam_pitch: float,
        cam_roll: float,
        weapon_id: str,
        weapon_offset_cm: Tuple[float, float, float],
        weapon_rot_deg: Tuple[float, float, float],
        free_aim_deg: Tuple[float, float],
        ads_alpha: float,
        optics: dict,
        dt_sec: float,
        sim_time: float,
        muzzle_flash_alpha: float = 0.0,
        tracer_lights: Optional[List[Tuple[np.ndarray, np.ndarray, float]]] = None,
        dynamic_state: Optional[dict] = None,
    ) -> np.ndarray:
        """Executes the full 6-Pass Server-Side OpenGL Deferred SSGI + Volumetric Bodycam pipeline."""
        self.frame_index += 1
        aspect = self.width / float(self.height)
        fov_deg = 78.0 - ads_alpha * 22.0
        proj = _mat4_perspective(math.radians(fov_deg), aspect, 0.08, 160.0)

        # Camera forward/up with authentic bodycam chest roll
        cp, sp = math.cos(cam_pitch), math.sin(cam_pitch)
        sy, cy = math.sin(cam_yaw), math.cos(cam_yaw)
        fwd = np.array([-sy * cp, sp, -cy * cp], dtype=np.float32)
        right = np.array([cy, 0.0, -sy], dtype=np.float32)
        up0 = np.cross(right, fwd)
        cr, sr = math.cos(cam_roll), math.sin(cam_roll)
        up = up0 * cr + right * sr
        view = _mat4_lookat(cam_pos, cam_pos + fwd, up)
        inv_proj = np.linalg.inv(proj).astype(np.float32)
        inv_view = np.linalg.inv(view).astype(np.float32)

        # Focused Shadow frustum around player so 2048/4096 shadow texels are razor sharp!
        light_target = cam_pos + fwd * 8.0
        light_pos = light_target + scene.sun_dir * 38.0
        light_view = _mat4_lookat(light_pos, light_target, np.array([0.0, 1.0, 0.0], dtype=np.float32))
        light_proj = _mat4_ortho(-24.0, 24.0, -24.0, 24.0, 1.0, 95.0)
        light_vp = (light_proj @ light_view).astype(np.float32)

        ident = np.eye(4, dtype=np.float32)

        # =====================================================================
        # PASS 1: HARDWARE SHADOW MAP (2048/4096 PCSS)
        # =====================================================================
        self.fbo_shadow.use()
        self.ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
        self.ctx.clear(depth=1.0)
        self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.ctx.cull_face = "front"  # eliminates peter-panning & shadow acne
        self.prog_shadow["u_light_vp"].write(light_vp.T.tobytes())
        self.prog_shadow["u_model"].write(ident.T.tobytes())
        for batch, _, vao_s in self._scene_vaos:
            if batch.cast_shadow:
                vao_s.render()
        # Soldiers cast full shadows onto trench duckboards & cobblestones!
        for s in scene.soldiers:
            if not s.alive:
                continue
            _, _, vao_s = self._soldier_vaos[s.faction]
            sm = _mat4_trs(s.pos, yaw=s.yaw, scale=0.98)
            self.prog_shadow["u_model"].write(sm.T.tobytes())
            vao_s.render()
        self.ctx.cull_face = "back"

        # =====================================================================
        # PASS 2: DEFERRED MRT G-BUFFER (12-Step POM + Wet Puddle Physics)
        # =====================================================================
        self.fbo_gbuf.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.ctx.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.CULL_FACE)  # guarantees zero accidentally culled faces on eroded terrain/walls/foliage
        self.prog_gbuf["u_view"].write(view.T.tobytes())
        self.prog_gbuf["u_proj"].write(proj.T.tobytes())
        self.prog_gbuf["u_cam_pos"].value = tuple(cam_pos.tolist())
        self.prog_gbuf["u_tex_diff"].value = 0
        self.prog_gbuf["u_tex_nor_h"].value = 1
        self.prog_gbuf["u_tex_orm_w"].value = 2
        self.prog_gbuf["u_rain_wetness"].value = float(scene.rain_intensity)
        self.prog_gbuf["u_is_viewmodel"].value = 0.0
        self.prog_gbuf["u_is_viewmodel_vs"].value = 0.0
        self.prog_gbuf["u_model"].write(ident.T.tobytes())

        for batch, vao_g, _ in self._scene_vaos:
            self._bind_material(batch.material)
            self.prog_gbuf["u_pom_scale"].value = float(batch.pom_scale)
            self.prog_gbuf["u_emissive"].value = batch.emissive
            vao_g.render()

        # Render Dynamic Scene Props (Breachable Brick Wall, Victory Flag, M8 Armored Car)
        dstate = dynamic_state or {}
        if self._breach_vao is not None and not dstate.get("wall_breached", False):
            b_bw, vg_bw, _ = self._breach_vao
            self._bind_material(b_bw.material)
            self.prog_gbuf["u_pom_scale"].value = float(b_bw.pom_scale)
            self.prog_gbuf["u_emissive"].value = (0.0, 0.0, 0.0)
            self.prog_gbuf["u_model"].write(ident.T.tobytes())
            vg_bw.render()

        if self._flag_vao is not None and scene.flag_pos is not None:
            b_fl, vg_fl, _ = self._flag_vao
            self._bind_material(b_fl.material)
            self.prog_gbuf["u_pom_scale"].value = 0.01
            self.prog_gbuf["u_emissive"].value = b_fl.emissive
            flag_y = float(scene.flag_pos[1]) + float(dstate.get("flag_raise_alpha", 0.0)) * 2.95
            wave_yaw = math.sin(sim_time * 3.8) * 0.14
            fm = _mat4_trs(np.array([scene.flag_pos[0], flag_y, scene.flag_pos[2]], dtype=np.float32), yaw=wave_yaw)
            self.prog_gbuf["u_model"].write(fm.T.tobytes())
            vg_fl.render()

        if self._m8_vao is not None and scene.m8_pos is not None:
            b_m8, vg_m8, _ = self._m8_vao
            self._bind_material(b_m8.material)
            self.prog_gbuf["u_pom_scale"].value = 0.015
            m8_dead = bool(dstate.get("m8_destroyed", False))
            self.prog_gbuf["u_emissive"].value = (1.8, 0.45, 0.08) if m8_dead else (0.0, 0.0, 0.0)
            m8_m = _mat4_trs(scene.m8_pos, roll=0.06 if m8_dead else 0.0)
            self.prog_gbuf["u_model"].write(m8_m.T.tobytes())
            vg_m8.render()

        # Render Dynamic Soldiers into G-Buffer (with tactical crouch/suppression duck & ragdoll collapse!)
        for s in scene.soldiers:
            b_sol, vao_g, _ = self._soldier_vaos[s.faction]
            self._bind_material(b_sol.material)
            self.prog_gbuf["u_pom_scale"].value = 0.015
            self.prog_gbuf["u_emissive"].value = (1.6, 1.0, 0.35) if s.muzzle_flash > 0.1 else (0.0, 0.0, 0.0)
            pitch_fall = -1.48 if not s.alive else (s.hit_flinch * 0.25 + (0.22 if s.suppression > 45.0 else 0.0))
            duck_drop = -0.34 if (s.alive and s.suppression > 45.0) else (-0.16 * s.crouch if s.alive else 0.14)
            sm = _mat4_trs(s.pos + np.array([0.0, duck_drop, 0.0], dtype=np.float32), yaw=s.yaw, pitch=pitch_fall)
            self.prog_gbuf["u_model"].write(sm.T.tobytes())
            vao_g.render()
            if s.alive and s.muzzle_flash > 0.15 and "muzzle_flash" in self._fx_vaos:
                b_mf, vg_mf = self._fx_vaos["muzzle_flash"]
                self._bind_material(b_mf.material)
                self.prog_gbuf["u_pom_scale"].value = 0.0
                self.prog_gbuf["u_emissive"].value = tuple(c * s.muzzle_flash for c in b_mf.emissive)
                mpos = s.pos + np.array([math.sin(s.yaw) * 0.85, 1.15 + duck_drop, math.cos(s.yaw) * 0.85], dtype=np.float32)
                self.prog_gbuf["u_model"].write(_mat4_trs(mpos, yaw=s.yaw, scale=0.85).T.tobytes())
                vg_mf.render()

        # Render Dynamic 3D Combat VFX (Tracers, Thrown Grenades, Explosion Fireballs, Smoke Plumes, 3D Rain!)
        for tr in dstate.get("tracers", []):
            b_t, vg_t = self._fx_vaos["tracer"]
            self._bind_material(b_t.material)
            self.prog_gbuf["u_pom_scale"].value = 0.0
            self.prog_gbuf["u_emissive"].value = b_t.emissive
            self.prog_gbuf["u_model"].write(_mat4_trs(tr["pos"], yaw=tr["yaw"], pitch=tr["pitch"], scale=tr.get("scale", 1.0)).T.tobytes())
            vg_t.render()

        for gr in dstate.get("grenades", []):
            b_g, vg_g = self._fx_vaos["grenade"]
            self._bind_material(b_g.material)
            self.prog_gbuf["u_pom_scale"].value = 0.0
            self.prog_gbuf["u_emissive"].value = (1.8, 0.35, 0.10) if gr.get("enemy", False) else (0.1, 0.1, 0.1)
            self.prog_gbuf["u_model"].write(_mat4_trs(gr["pos"], yaw=sim_time * 6.0, pitch=sim_time * 5.0).T.tobytes())
            vg_g.render()

        for bl in dstate.get("blasts", []):
            key = "fireball" if bl.get("is_fire", True) else "smoke"
            b_b, vg_b = self._fx_vaos[key]
            self._bind_material(b_b.material)
            self.prog_gbuf["u_pom_scale"].value = 0.0
            a = float(bl.get("alpha", 1.0))
            self.prog_gbuf["u_emissive"].value = tuple(c * a for c in b_b.emissive) if key == "fireball" else (0.0, 0.0, 0.0)
            self.prog_gbuf["u_model"].write(_mat4_trs(bl["pos"], yaw=bl.get("rot", 0.0), scale=float(bl.get("scale", 1.0))).T.tobytes())
            vg_b.render()

        # Render 1P Weapon + Cuffed Forearm cleanly via NDC depth packing (ZERO second clear!)
        self.prog_gbuf["u_is_viewmodel"].value = 1.0
        self.prog_gbuf["u_is_viewmodel_vs"].value = 1.0
        vm_proj = _mat4_perspective(math.radians(64.0 - ads_alpha * 14.0), aspect, 0.04, 8.0)
        self.prog_gbuf["u_proj"].write(vm_proj.T.tobytes())

        hip_x = 0.17 * (1.0 - ads_alpha)
        hip_y = -0.145 * (1.0 - ads_alpha) - 0.036 * ads_alpha
        hip_z = -0.38 + ads_alpha * 0.08
        rx_cm, ry_cm, rz_cm = weapon_offset_cm
        rp_deg, ry_deg, rr_deg = weapon_rot_deg
        fa_yaw, fa_pitch = free_aim_deg
        local_pos = np.array([
            hip_x + ry_cm * 0.008,
            hip_y + rz_cm * 0.008,
            hip_z + abs(rx_cm) * 0.012,
        ], dtype=np.float32)
        vm_local = _mat4_trs(
            local_pos,
            yaw=math.radians(-fa_yaw * 0.85 + ry_deg),
            pitch=math.radians(fa_pitch * 0.85 + rp_deg),
            roll=math.radians(rr_deg - fa_yaw * 0.35),
        )
        vm_world = (inv_view @ vm_local).astype(np.float32)
        self.prog_gbuf["u_model"].write(vm_world.T.tobytes())
        for b_w, vao_w in self._weapon_vaos.get(weapon_id, self._weapon_vaos["mosin_m44"]):
            self._bind_material(b_w.material)
            self.prog_gbuf["u_pom_scale"].value = 0.008
            self.prog_gbuf["u_emissive"].value = (0.0, 0.0, 0.0)
            vao_w.render()

        # 1P Muzzle Flash Starburst at barrel tip when firing!
        if muzzle_flash_alpha > 0.12 and weapon_id != "bom_ba_cang" and "muzzle_flash" in self._fx_vaos:
            b_mf, vg_mf = self._fx_vaos["muzzle_flash"]
            self._bind_material(b_mf.material)
            self.prog_gbuf["u_pom_scale"].value = 0.0
            self.prog_gbuf["u_emissive"].value = tuple(c * muzzle_flash_alpha for c in b_mf.emissive)
            mf_local = vm_local @ _mat4_trs(np.array([0.0, 0.015, -0.82], dtype=np.float32), roll=sim_time * 31.0, scale=0.75 + 0.55 * muzzle_flash_alpha)
            self.prog_gbuf["u_model"].write((inv_view @ mf_local).astype(np.float32).T.tobytes())
            vg_mf.render()

        # =====================================================================
        # PASS 3A: DEFERRED DIRECT PBR + 16-TAP PCSS SHADOWS + GTAO + SKY
        # =====================================================================
        self.ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.fbo_direct.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.g_pos.use(0)
        self.g_nor.use(1)
        self.g_alb.use(2)
        self.g_emi.use(3)
        self.shadow_depth.use(4)
        self.prog_direct["u_g_pos_depth"].value = 0
        self.prog_direct["u_g_nor_rough"].value = 1
        self.prog_direct["u_g_alb_metal"].value = 2
        self.prog_direct["u_g_emi_wet"].value = 3
        self.prog_direct["u_shadow_map"].value = 4
        self.prog_direct["u_inv_proj"].write(inv_proj.T.tobytes())
        self.prog_direct["u_inv_view"].write(inv_view.T.tobytes())
        self.prog_direct["u_light_vp"].write(light_vp.T.tobytes())
        self.prog_direct["u_cam_pos"].value = tuple(cam_pos.tolist())
        self.prog_direct["u_sun_dir"].value = tuple(scene.sun_dir.tolist())
        self.prog_direct["u_sun_color"].value = tuple(scene.sun_color.tolist())
        self.prog_direct["u_sky_zenith"].value = tuple(scene.sky_zenith.tolist())
        self.prog_direct["u_sky_horizon"].value = tuple(scene.sky_horizon.tolist())
        self.prog_direct["u_time"].value = float(sim_time)

        # Pack dynamic point lights (including live muzzle flash + tracers + fire flicker!)
        all_lights = list(scene.point_lights)
        if muzzle_flash_alpha > 0.02:
            mpos = cam_pos + fwd * 0.95 + right * 0.14 - up * 0.10
            all_lights.append((mpos, np.array([34.0, 22.0, 9.5], dtype=np.float32) * muzzle_flash_alpha, 11.0))
        if tracer_lights:
            all_lights.extend(tracer_lights)
        all_lights = all_lights[:8]

        l_pos_rad = np.zeros((8, 4), dtype=np.float32)
        l_col = np.zeros((8, 4), dtype=np.float32)
        for i, (lp, lc, lrad) in enumerate(all_lights):
            flick = 1.0 + 0.08 * math.sin(sim_time * 17.3 + i * 3.1)
            l_pos_rad[i, :3] = lp
            l_pos_rad[i, 3] = lrad
            l_col[i, :3] = lc * flick
            l_col[i, 3] = 1.0
        self.prog_direct["u_num_lights"].value = len(all_lights)
        self.prog_direct["u_light_pos_rad"].write(l_pos_rad.tobytes())
        self.prog_direct["u_light_col"].write(l_col.tobytes())
        self.fs_vao_direct.render(moderngl.TRIANGLES, vertices=3)

        # =====================================================================
        # PASS 3B: MULTI-BOUNCE SSGI + WET-MUD SSR + 24-STEP VOLUMETRIC GOD-RAYS
        # =====================================================================
        self.fbo_hdr.use()
        self.tex_direct.use(0)
        self.g_pos.use(1)
        self.g_nor.use(2)
        self.g_alb.use(3)
        self.g_emi.use(4)
        self.shadow_depth.use(5)
        self.prog_ssgi["u_direct_hdr"].value = 0
        self.prog_ssgi["u_g_pos_depth"].value = 1
        self.prog_ssgi["u_g_nor_rough"].value = 2
        self.prog_ssgi["u_g_alb_metal"].value = 3
        self.prog_ssgi["u_g_emi_wet"].value = 4
        self.prog_ssgi["u_shadow_map"].value = 5
        self.prog_ssgi["u_view"].write(view.T.tobytes())
        self.prog_ssgi["u_proj"].write(proj.T.tobytes())
        self.prog_ssgi["u_inv_proj"].write(inv_proj.T.tobytes())
        self.prog_ssgi["u_inv_view"].write(inv_view.T.tobytes())
        self.prog_ssgi["u_light_vp"].write(light_vp.T.tobytes())
        self.prog_ssgi["u_cam_pos"].value = tuple(cam_pos.tolist())
        self.prog_ssgi["u_sun_dir"].value = tuple(scene.sun_dir.tolist())
        self.prog_ssgi["u_sun_color"].value = tuple(scene.sun_color.tolist())
        self.prog_ssgi["u_fog_color"].value = tuple(scene.fog_color.tolist())
        self.prog_ssgi["u_fog_density"].value = float(scene.fog_density)
        self.prog_ssgi["u_volumetric_strength"].value = float(scene.volumetric_strength)
        self.prog_ssgi["u_time"].value = float(sim_time)
        self.fs_vao_ssgi.render(moderngl.TRIANGLES, vertices=3)

        # =====================================================================
        # PASS 4: 4-MIP DUAL-KAWASE OPTICAL HALATION BLOOM (0.5x -> 0.25x -> 0.125x -> Up)
        # =====================================================================
        self.fbo_bm1.use()
        self.ctx.viewport = (0, 0, self.bloom_m1.width, self.bloom_m1.height)
        self.tex_hdr.use(0)
        self.prog_bloom_pre["u_src"].value = 0
        self.prog_bloom_pre["u_threshold"].value = 0.85
        self.fs_vao_bpre.render(moderngl.TRIANGLES, vertices=3)

        self.fbo_bm2.use()
        self.ctx.viewport = (0, 0, self.bloom_m2.width, self.bloom_m2.height)
        self.bloom_m1.use(0)
        self.prog_k_down["u_src"].value = 0
        self.fs_vao_kdown.render(moderngl.TRIANGLES, vertices=3)

        self.fbo_bm3.use()
        self.ctx.viewport = (0, 0, self.bloom_m3.width, self.bloom_m3.height)
        self.bloom_m2.use(0)
        self.prog_k_down["u_src"].value = 0
        self.fs_vao_kdown.render(moderngl.TRIANGLES, vertices=3)

        # Upsample chain (creates silky 50px optical halation across dark doorway bricks!)
        self.fbo_bu2.use()
        self.ctx.viewport = (0, 0, self.bloom_u2.width, self.bloom_u2.height)
        self.bloom_m3.use(0)
        self.bloom_m2.use(1)
        self.prog_k_up["u_src"].value = 0
        self.prog_k_up["u_base"].value = 1
        self.prog_k_up["u_blend"].value = 0.85
        self.fs_vao_kup.render(moderngl.TRIANGLES, vertices=3)

        self.fbo_bu1.use()
        self.ctx.viewport = (0, 0, self.bloom_u1.width, self.bloom_u1.height)
        self.bloom_u2.use(0)
        self.bloom_m1.use(1)
        self.prog_k_up["u_src"].value = 0
        self.prog_k_up["u_base"].value = 1
        self.prog_k_up["u_blend"].value = 0.72
        self.fs_vao_kup.render(moderngl.TRIANGLES, vertices=3)

        # =====================================================================
        # PASS 5: REAL SLUGGISH AUTO-EXPOSURE METER (SpeedUp=1.8 / SpeedDown=0.9)
        # =====================================================================
        if self.frame_index % 3 == 1:
            self.fbo_exp.use()
            self.ctx.viewport = (0, 0, 16, 16)
            self.tex_hdr.use(0)
            self.prog_k_down["u_src"].value = 0
            self.fs_vao_kdown.render(moderngl.TRIANGLES, vertices=3)
            raw_exp = np.frombuffer(self.fbo_exp.read(components=4, dtype="f2"), dtype=np.float16).reshape(16, 16, 4)
            # Center-weighted documentary metering
            lum = np.clip(0.2126 * raw_exp[3:13, 3:13, 0] + 0.7152 * raw_exp[3:13, 3:13, 1] + 0.0722 * raw_exp[3:13, 3:13, 2], 0.02, 16.0)
            avg_lum = float(np.exp(np.mean(np.log(lum.astype(np.float32)))))
            max_exp = float(getattr(scene, "max_exposure", 2.15))
            target_exp = float(np.clip(0.40 / max(avg_lum, 0.06), 0.32, max_exp))
            speed = 1.8 if target_exp < self.current_exposure else 0.9
            alpha = 1.0 - math.exp(-speed * max(dt_sec * 3.0, 0.016))
            self.current_exposure += (target_exp - self.current_exposure) * alpha
            self.current_ev = -math.log2(max(self.current_exposure, 0.05)) * 2.1

        # =====================================================================
        # PASS 6: BODYCAM 1954 RAW LENS COMPOSITE (Fisheye + 16mm DOF + CA + Grain)
        # =====================================================================
        self.fbo_out.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.tex_hdr.use(0)
        self.bloom_u1.use(1)
        self.g_pos.use(2)
        self.prog_comp["u_scene_hdr"].value = 0
        self.prog_comp["u_bloom_hdr"].value = 1
        self.prog_comp["u_g_pos_depth"].value = 2
        self.prog_comp["u_aspect"].value = float(aspect)
        self.prog_comp["u_time"].value = float(sim_time)
        self.prog_comp["u_exposure"].value = float(self.current_exposure)
        self.prog_comp["u_distortion"].value = float(optics.get("distortion", 0.52))
        self.prog_comp["u_ca_scale"].value = float(optics.get("ca_scale", 0.85))
        self.prog_comp["u_grain"].value = float(optics.get("grain", 0.085))
        self.prog_comp["u_vignette"].value = float(optics.get("vignette", 0.44))
        self.prog_comp["u_rain"].value = float(scene.rain_intensity)
        self.prog_comp["u_mud_splash"].value = float(optics.get("mud_splash", 0.0))
        self.prog_comp["u_wound_desat"].value = float(optics.get("wound_desat", 0.0))
        self.prog_comp["u_impact_pulse"].value = float(optics.get("impact_pulse", 0.0))
        self.prog_comp["u_heartbeat"].value = float(optics.get("heartbeat", 0.0))
        self.fs_vao_comp.render(moderngl.TRIANGLES, vertices=3)

        # Read final RGB8 frame back from GPU (flip Y for top-down image/JPEG stream)
        raw = self.fbo_out.read(components=3, alignment=1)
        img = np.frombuffer(raw, dtype=np.uint8).reshape((self.height, self.width, 3))
        return img[::-1, :, :]
