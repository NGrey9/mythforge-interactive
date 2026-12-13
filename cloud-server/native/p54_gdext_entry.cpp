/* ============================================================================
 * Project: 54 V3 — Zero-Dependency Godot 4.4 GDExtension C++20 Entry Shim
 * ============================================================================
 * Unifies GameplayCore (project54_c_api.h: FreeAim, SpringRecoil, Ballistics,
 * WeaponFSM, HealthSuppression, TrueFirstPersonIK) AND TacticalAIKernel
 * (TacticalAIKernelCAPI.h) inside a single shared library:
 *   - Linux Cloud (Kaggle/Colab): libproject54_core.so
 *   - Windows:                    project54_core.dll
 *
 * When Godot 4.4's `gdextension_interface.h` is staged (via -DP54_HAS_GDEXTENSION_HEADER),
 * it includes the official header directly; otherwise it provides exact ABI-identical
 * Godot 4.4 C entry declarations so the shared library builds cleanly with zero
 * third-party dependencies while keeping 100% ctypes + GDExtension compatibility.
 * ============================================================================ */

#include "project54_c_api.h"
#include "TacticalAIKernelCAPI.h"

#include <atomic>
#include <cstdint>

#if defined(P54_HAS_GDEXTENSION_HEADER)
  #include <gdextension_interface.h>
#else
  typedef uint8_t GDExtensionBool;
  typedef void* GDExtensionClassLibraryPtr;
  typedef void (*GDExtensionInterfaceFunctionPtr)(void);
  typedef GDExtensionInterfaceFunctionPtr (*GDExtensionInterfaceGetProcAddress)(const char* p_function_name);

  typedef enum {
      GDEXTENSION_INITIALIZATION_CORE = 0,
      GDEXTENSION_INITIALIZATION_SERVERS = 1,
      GDEXTENSION_INITIALIZATION_SCENE = 2,
      GDEXTENSION_INITIALIZATION_EDITOR = 3,
      GDEXTENSION_MAX_INITIALIZATION_LEVEL
  } GDExtensionInitializationLevel;

  typedef struct {
      GDExtensionInitializationLevel minimum_initialization_level;
      void* userdata;
      void (*initialize)(void* userdata, GDExtensionInitializationLevel p_level);
      void (*deinitialize)(void* userdata, GDExtensionInitializationLevel p_level);
  } GDExtensionInitialization;
#endif

namespace {

struct P54GDExtRuntime {
    GDExtensionInterfaceGetProcAddress get_proc_address = nullptr;
    GDExtensionClassLibraryPtr library = nullptr;
    std::atomic<int32_t> initialized_level{-1};
    void* default_ai_world = nullptr;
};

P54GDExtRuntime g_p54_gdext{};

void p54_gdext_initialize_callback(void* userdata, GDExtensionInitializationLevel p_level) {
    auto* rt = static_cast<P54GDExtRuntime*>(userdata);
    if (!rt) {
        return;
    }
    if (p_level == GDEXTENSION_INITIALIZATION_SCENE) {
        if (!rt->default_ai_world) {
            rt->default_ai_world = p54_ai_create_world();
            if (rt->default_ai_world) {
                p54_ai_reset_hill_a1_shot1(rt->default_ai_world);
            }
        }
        rt->initialized_level.store(static_cast<int32_t>(p_level), std::memory_order_release);
    }
}

void p54_gdext_deinitialize_callback(void* userdata, GDExtensionInitializationLevel p_level) {
    auto* rt = static_cast<P54GDExtRuntime*>(userdata);
    if (!rt) {
        return;
    }
    if (p_level == GDEXTENSION_INITIALIZATION_SCENE) {
        if (rt->default_ai_world) {
            p54_ai_destroy_world(rt->default_ai_world);
            rt->default_ai_world = nullptr;
        }
        rt->initialized_level.store(-1, std::memory_order_release);
    }
}

} // namespace

extern "C" {

P54_EXPORT GDExtensionBool p54_gdextension_init(
    GDExtensionInterfaceGetProcAddress p_get_proc_address,
    GDExtensionClassLibraryPtr p_library,
    GDExtensionInitialization* r_initialization)
{
    if (!r_initialization) {
        return 0;
    }
    g_p54_gdext.get_proc_address = p_get_proc_address;
    g_p54_gdext.library = p_library;

    r_initialization->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    r_initialization->userdata = &g_p54_gdext;
    r_initialization->initialize = &p54_gdext_initialize_callback;
    r_initialization->deinitialize = &p54_gdext_deinitialize_callback;
    return 1;
}

P54_EXPORT int32_t p54_gdext_get_api_version(void) {
    // V3.0.0 unified GameplayCore + TacticalAIKernel C++20 ABI
    return 300;
}

P54_EXPORT int32_t p54_gdext_is_initialized(void) {
    return (g_p54_gdext.initialized_level.load(std::memory_order_acquire) >= 0) ? 1 : 0;
}

} // extern "C"
