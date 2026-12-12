// ============================================================================
// Project: 54 v2 — VK_LAYER_P54_headless_swapchain (Vulkan 1.3 Implicit Layer)
// Enables Godot 4.4+ Forward+ Vulkan to run 100% natively on headless cloud
// NVIDIA Tesla T4 GPUs (Google Colab / Kaggle + Xvfb) with ZERO /dev/dri or
// Xorg NVIDIA module dependency, streaming frames via atomic /dev/shm ring!
//
// Build on Linux Cloud (< 2s):
//   g++ -O2 -std=c++17 -shared -fPIC vk_headless_layer.cpp \
//       -o libVkLayer_p54_headless.so -ldl -lpthread
// ============================================================================
#if __has_include(<X11/Xlib.h>)
  #include <X11/Xlib.h>
  #define VK_USE_PLATFORM_XLIB_KHR
#else
  typedef struct _XDisplay Display;
  typedef unsigned long Window;
  typedef unsigned long VisualID;
  #define VK_USE_PLATFORM_XLIB_KHR
#endif

#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <mutex>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <unordered_map>
#include <vector>

#define P54_LAYER_EXPORT extern "C" __attribute__((visibility("default")))
static constexpr const char* P54_LAYER_NAME = "VK_LAYER_P54_headless_swapchain";
static constexpr uint32_t P54_SHM_MAGIC = 0x50353446u; // "P54F"

namespace {

inline void* dispatch_key(const void* obj) { return *reinterpret_cast<void* const*>(obj); }

uint32_t env_u32(const char* name, uint32_t def_val) {
    const char* v = std::getenv(name);
    if (!v || !*v) return def_val;
    int parsed = std::atoi(v);
    return (parsed >= 64 && parsed <= 4096) ? static_cast<uint32_t>(parsed) : def_val;
}

struct P54ShmHeader {
    uint32_t magic;
    uint32_t width;
    uint32_t height;
    uint32_t vk_format;
    uint32_t stride;
    std::atomic<uint32_t> active_slot;
    std::atomic<uint64_t> frame_seq;
    uint8_t reserved[32];
};
static_assert(sizeof(P54ShmHeader) == 64, "P54ShmHeader must be 64 bytes");

struct InstanceData {
    VkInstance instance = VK_NULL_HANDLE;
    PFN_vkGetInstanceProcAddr next_gipa = nullptr;
    PFN_vkDestroyInstance DestroyInstance = nullptr;
    PFN_vkGetPhysicalDeviceMemoryProperties GetPhysicalDeviceMemoryProperties = nullptr;
    PFN_vkEnumerateDeviceExtensionProperties EnumerateDeviceExtensionProperties = nullptr;
};

struct DeviceData {
    VkDevice device = VK_NULL_HANDLE;
    VkPhysicalDevice phys = VK_NULL_HANDLE;
    void* inst_key = nullptr;
    PFN_vkGetDeviceProcAddr next_gdpa = nullptr;
    VkQueue gfx_queue = VK_NULL_HANDLE;
    uint32_t gfx_family = 0;

    PFN_vkDestroyDevice DestroyDevice = nullptr;
    PFN_vkDeviceWaitIdle DeviceWaitIdle = nullptr;
    PFN_vkGetDeviceQueue GetDeviceQueue = nullptr;
    PFN_vkGetDeviceQueue2 GetDeviceQueue2 = nullptr;
    PFN_vkCreateImage CreateImage = nullptr;
    PFN_vkDestroyImage DestroyImage = nullptr;
    PFN_vkGetImageMemoryRequirements GetImageMemoryRequirements = nullptr;
    PFN_vkAllocateMemory AllocateMemory = nullptr;
    PFN_vkFreeMemory FreeMemory = nullptr;
    PFN_vkBindImageMemory BindImageMemory = nullptr;
    PFN_vkCreateBuffer CreateBuffer = nullptr;
    PFN_vkDestroyBuffer DestroyBuffer = nullptr;
    PFN_vkGetBufferMemoryRequirements GetBufferMemoryRequirements = nullptr;
    PFN_vkBindBufferMemory BindBufferMemory = nullptr;
    PFN_vkMapMemory MapMemory = nullptr;
    PFN_vkUnmapMemory UnmapMemory = nullptr;
    PFN_vkCreateCommandPool CreateCommandPool = nullptr;
    PFN_vkDestroyCommandPool DestroyCommandPool = nullptr;
    PFN_vkAllocateCommandBuffers AllocateCommandBuffers = nullptr;
    PFN_vkBeginCommandBuffer BeginCommandBuffer = nullptr;
    PFN_vkEndCommandBuffer EndCommandBuffer = nullptr;
    PFN_vkCmdPipelineBarrier CmdPipelineBarrier = nullptr;
    PFN_vkCmdCopyImageToBuffer CmdCopyImageToBuffer = nullptr;
    PFN_vkQueueSubmit QueueSubmit = nullptr;
    PFN_vkCreateFence CreateFence = nullptr;
    PFN_vkDestroyFence DestroyFence = nullptr;
    PFN_vkWaitForFences WaitForFences = nullptr;
    PFN_vkResetFences ResetFences = nullptr;
};

struct HeadlessSurface {
    uint32_t width = 1280;
    uint32_t height = 720;
};

struct HeadlessSwapchain {
    VkDevice dev = VK_NULL_HANDLE;
    VkFormat format = VK_FORMAT_B8G8R8A8_UNORM;
    uint32_t width = 1280;
    uint32_t height = 720;
    uint32_t count = 3;
    uint32_t next_idx = 0;
    int32_t last_submitted = -1;
    uint64_t frame_counter = 0;

    VkCommandPool cmd_pool = VK_NULL_HANDLE;
    std::vector<VkImage> images;
    std::vector<VkDeviceMemory> image_mem;
    std::vector<VkBuffer> staging_buf;
    std::vector<VkDeviceMemory> staging_mem;
    std::vector<void*> staging_ptr;
    std::vector<VkCommandBuffer> cmds;
    std::vector<VkFence> fences;
    std::vector<bool> pending;

    int shm_fd = -1;
    size_t shm_bytes = 0;
    uint8_t* shm_base = nullptr;
};

std::mutex g_mtx;
std::unordered_map<void*, InstanceData> g_instances;
std::unordered_map<void*, DeviceData> g_devices;
std::unordered_map<VkSurfaceKHR, HeadlessSurface*> g_surfaces;
std::unordered_map<VkSwapchainKHR, HeadlessSwapchain*> g_swapchains;

uint32_t find_mem_type(const InstanceData& id, VkPhysicalDevice phys, uint32_t type_bits, VkMemoryPropertyFlags req) {
    VkPhysicalDeviceMemoryProperties mp{};
    id.GetPhysicalDeviceMemoryProperties(phys, &mp);
    for (uint32_t i = 0; i < mp.memoryTypeCount; ++i) {
        if ((type_bits & (1u << i)) && ((mp.memoryTypes[i].propertyFlags & req) == req)) return i;
    }
    return 0;
}

void init_shm_ring(HeadlessSwapchain* sc) {
    const char* path = std::getenv("P54_SHM_PATH");
    if (!path || !*path) path = "/dev/shm/p54_frame.raw";
    const size_t frame_bytes = static_cast<size_t>(sc->width) * sc->height * 4u;
    sc->shm_bytes = sizeof(P54ShmHeader) + frame_bytes * 2u;
    sc->shm_fd = ::open(path, O_CREAT | O_RDWR, 0666);
    if (sc->shm_fd < 0) return;
    if (::ftruncate(sc->shm_fd, static_cast<off_t>(sc->shm_bytes)) != 0) {
        ::close(sc->shm_fd);
        sc->shm_fd = -1;
        return;
    }
    void* mapped = ::mmap(nullptr, sc->shm_bytes, PROT_READ | PROT_WRITE, MAP_SHARED, sc->shm_fd, 0);
    if (mapped == MAP_FAILED) {
        ::close(sc->shm_fd);
        sc->shm_fd = -1;
        return;
    }
    sc->shm_base = static_cast<uint8_t*>(mapped);
    auto* hdr = reinterpret_cast<P54ShmHeader*>(sc->shm_base);
    hdr->magic = P54_SHM_MAGIC;
    hdr->width = sc->width;
    hdr->height = sc->height;
    hdr->vk_format = static_cast<uint32_t>(sc->format);
    hdr->stride = sc->width * 4u;
    hdr->active_slot.store(0, std::memory_order_relaxed);
    hdr->frame_seq.store(0, std::memory_order_release);
}

void flush_slot_to_shm(DeviceData& dd, HeadlessSwapchain* sc, uint32_t idx) {
    if (!sc->pending[idx]) return;
    dd.WaitForFences(dd.device, 1, &sc->fences[idx], VK_TRUE, UINT64_MAX);
    dd.ResetFences(dd.device, 1, &sc->fences[idx]);
    sc->pending[idx] = false;
    if (sc->shm_base && sc->staging_ptr[idx]) {
        auto* hdr = reinterpret_cast<P54ShmHeader*>(sc->shm_base);
        const size_t frame_bytes = static_cast<size_t>(sc->width) * sc->height * 4u;
        const uint32_t write_slot = (hdr->active_slot.load(std::memory_order_relaxed) ^ 1u) & 1u;
        std::memcpy(sc->shm_base + sizeof(P54ShmHeader) + write_slot * frame_bytes, sc->staging_ptr[idx], frame_bytes);
        hdr->active_slot.store(write_slot, std::memory_order_release);
        hdr->frame_seq.store(++sc->frame_counter, std::memory_order_release);
    }
}

// --- Instance / WSI Intercepts ---
VKAPI_ATTR VkResult VKAPI_CALL p54_CreateInstance(const VkInstanceCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkInstance* pInstance) {
    auto* link = const_cast<VkLayerInstanceCreateInfo*>(reinterpret_cast<const VkLayerInstanceCreateInfo*>(pCreateInfo->pNext));
    while (link && (link->sType != VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO || link->function != VK_LAYER_LINK_INFO)) {
        link = const_cast<VkLayerInstanceCreateInfo*>(reinterpret_cast<const VkLayerInstanceCreateInfo*>(link->pNext));
    }
    if (!link || !link->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    PFN_vkGetInstanceProcAddr next_gipa = link->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    link->u.pLayerInfo = link->u.pLayerInfo->pNext;
    auto next_create = reinterpret_cast<PFN_vkCreateInstance>(next_gipa(VK_NULL_HANDLE, "vkCreateInstance"));
    if (!next_create) return VK_ERROR_INITIALIZATION_FAILED;

    VkResult res = next_create(pCreateInfo, pAllocator, pInstance);
    if (res != VK_SUCCESS) return res;

    InstanceData id{};
    id.instance = *pInstance;
    id.next_gipa = next_gipa;
    id.DestroyInstance = reinterpret_cast<PFN_vkDestroyInstance>(next_gipa(*pInstance, "vkDestroyInstance"));
    id.GetPhysicalDeviceMemoryProperties = reinterpret_cast<PFN_vkGetPhysicalDeviceMemoryProperties>(next_gipa(*pInstance, "vkGetPhysicalDeviceMemoryProperties"));
    id.EnumerateDeviceExtensionProperties = reinterpret_cast<PFN_vkEnumerateDeviceExtensionProperties>(next_gipa(*pInstance, "vkEnumerateDeviceExtensionProperties"));
    std::lock_guard<std::mutex> lk(g_mtx);
    g_instances[dispatch_key(*pInstance)] = id;
    return VK_SUCCESS;
}

VKAPI_ATTR void VKAPI_CALL p54_DestroyInstance(VkInstance instance, const VkAllocationCallbacks* pAllocator) {
    PFN_vkDestroyInstance fn = nullptr;
    {
        std::lock_guard<std::mutex> lk(g_mtx);
        auto it = g_instances.find(dispatch_key(instance));
        if (it != g_instances.end()) { fn = it->second.DestroyInstance; g_instances.erase(it); }
    }
    if (fn) fn(instance, pAllocator);
}

VKAPI_ATTR VkResult VKAPI_CALL p54_CreateXlibSurfaceKHR(VkInstance, const VkXlibSurfaceCreateInfoKHR*, const VkAllocationCallbacks*, VkSurfaceKHR* pSurface) {
    auto* surf = new HeadlessSurface();
    surf->width = env_u32("P54_HEADLESS_WIDTH", 1280);
    surf->height = env_u32("P54_HEADLESS_HEIGHT", 720);
    *pSurface = reinterpret_cast<VkSurfaceKHR>(surf);
    std::lock_guard<std::mutex> lk(g_mtx);
    g_surfaces[*pSurface] = surf;
    return VK_SUCCESS;
}

VKAPI_ATTR void VKAPI_CALL p54_DestroySurfaceKHR(VkInstance, VkSurfaceKHR surface, const VkAllocationCallbacks*) {
    std::lock_guard<std::mutex> lk(g_mtx);
    auto it = g_surfaces.find(surface);
    if (it != g_surfaces.end()) { delete it->second; g_surfaces.erase(it); }
}

VKAPI_ATTR VkBool32 VKAPI_CALL p54_GetPhysicalDeviceXlibPresentationSupportKHR(VkPhysicalDevice, uint32_t, Display*, VisualID) { return VK_TRUE; }

VKAPI_ATTR VkResult VKAPI_CALL p54_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice, uint32_t, VkSurfaceKHR, VkBool32* pSupported) {
    if (pSupported) *pSupported = VK_TRUE;
    return VK_SUCCESS;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice, VkSurfaceKHR surface, VkSurfaceCapabilitiesKHR* pCaps) {
    uint32_t w = env_u32("P54_HEADLESS_WIDTH", 1280), h = env_u32("P54_HEADLESS_HEIGHT", 720);
    {
        std::lock_guard<std::mutex> lk(g_mtx);
        auto it = g_surfaces.find(surface);
        if (it != g_surfaces.end()) { w = it->second->width; h = it->second->height; }
    }
    pCaps->minImageCount = 2;
    pCaps->maxImageCount = 4;
    pCaps->currentExtent = {w, h};
    pCaps->minImageExtent = {16, 16};
    pCaps->maxImageExtent = {4096, 4096};
    pCaps->maxImageArrayLayers = 1;
    pCaps->supportedTransforms = VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR;
    pCaps->currentTransform = VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR;
    pCaps->supportedCompositeAlpha = VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR;
    pCaps->supportedUsageFlags = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_SAMPLED_BIT;
    return VK_SUCCESS;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_GetPhysicalDeviceSurfaceFormatsKHR(VkPhysicalDevice, VkSurfaceKHR, uint32_t* pCount, VkSurfaceFormatKHR* pFormats) {
    static const VkSurfaceFormatKHR kFormats[] = {
        {VK_FORMAT_B8G8R8A8_UNORM, VK_COLOR_SPACE_SRGB_NONLINEAR_KHR},
        {VK_FORMAT_R8G8B8A8_UNORM, VK_COLOR_SPACE_SRGB_NONLINEAR_KHR},
        {VK_FORMAT_B8G8R8A8_SRGB,  VK_COLOR_SPACE_SRGB_NONLINEAR_KHR},
        {VK_FORMAT_R8G8B8A8_SRGB,  VK_COLOR_SPACE_SRGB_NONLINEAR_KHR},
    };
    const uint32_t total = static_cast<uint32_t>(sizeof(kFormats) / sizeof(kFormats[0]));
    if (!pFormats) { *pCount = total; return VK_SUCCESS; }
    const uint32_t n = (*pCount < total) ? *pCount : total;
    std::memcpy(pFormats, kFormats, n * sizeof(VkSurfaceFormatKHR));
    *pCount = n;
    return (n < total) ? VK_INCOMPLETE : VK_SUCCESS;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice, VkSurfaceKHR, uint32_t* pCount, VkPresentModeKHR* pModes) {
    static const VkPresentModeKHR kModes[] = {VK_PRESENT_MODE_FIFO_KHR, VK_PRESENT_MODE_IMMEDIATE_KHR, VK_PRESENT_MODE_MAILBOX_KHR};
    const uint32_t total = 3;
    if (!pModes) { *pCount = total; return VK_SUCCESS; }
    const uint32_t n = (*pCount < total) ? *pCount : total;
    std::memcpy(pModes, kModes, n * sizeof(VkPresentModeKHR));
    *pCount = n;
    return (n < total) ? VK_INCOMPLETE : VK_SUCCESS;
}

// --- Device & Swapchain Intercepts ---
VKAPI_ATTR VkResult VKAPI_CALL p54_CreateDevice(VkPhysicalDevice phys, const VkDeviceCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkDevice* pDevice) {
    auto* link = const_cast<VkLayerDeviceCreateInfo*>(reinterpret_cast<const VkLayerDeviceCreateInfo*>(pCreateInfo->pNext));
    while (link && (link->sType != VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO || link->function != VK_LAYER_LINK_INFO)) {
        link = const_cast<VkLayerDeviceCreateInfo*>(reinterpret_cast<const VkLayerDeviceCreateInfo*>(link->pNext));
    }
    if (!link || !link->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    PFN_vkGetInstanceProcAddr next_gipa = link->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    PFN_vkGetDeviceProcAddr next_gdpa = link->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    link->u.pLayerInfo = link->u.pLayerInfo->pNext;
    auto next_create = reinterpret_cast<PFN_vkCreateDevice>(next_gipa(VK_NULL_HANDLE, "vkCreateDevice"));
    if (!next_create) return VK_ERROR_INITIALIZATION_FAILED;

    VkResult res = next_create(phys, pCreateInfo, pAllocator, pDevice);
    if (res != VK_SUCCESS) return res;

    DeviceData dd{};
    dd.device = *pDevice;
    dd.phys = phys;
    dd.inst_key = dispatch_key(phys);
    dd.next_gdpa = next_gdpa;
    if (pCreateInfo->queueCreateInfoCount > 0) dd.gfx_family = pCreateInfo->pQueueCreateInfos[0].queueFamilyIndex;

    #define LOAD_DEV(fn) dd.fn = reinterpret_cast<PFN_vk##fn>(next_gdpa(*pDevice, "vk" #fn))
    LOAD_DEV(DestroyDevice); LOAD_DEV(DeviceWaitIdle); LOAD_DEV(GetDeviceQueue); LOAD_DEV(GetDeviceQueue2);
    LOAD_DEV(CreateImage); LOAD_DEV(DestroyImage); LOAD_DEV(GetImageMemoryRequirements);
    LOAD_DEV(AllocateMemory); LOAD_DEV(FreeMemory); LOAD_DEV(BindImageMemory);
    LOAD_DEV(CreateBuffer); LOAD_DEV(DestroyBuffer); LOAD_DEV(GetBufferMemoryRequirements);
    LOAD_DEV(BindBufferMemory); LOAD_DEV(MapMemory); LOAD_DEV(UnmapMemory);
    LOAD_DEV(CreateCommandPool); LOAD_DEV(DestroyCommandPool); LOAD_DEV(AllocateCommandBuffers);
    LOAD_DEV(BeginCommandBuffer); LOAD_DEV(EndCommandBuffer); LOAD_DEV(CmdPipelineBarrier);
    LOAD_DEV(CmdCopyImageToBuffer); LOAD_DEV(QueueSubmit);
    LOAD_DEV(CreateFence); LOAD_DEV(DestroyFence); LOAD_DEV(WaitForFences); LOAD_DEV(ResetFences);
    #undef LOAD_DEV

    std::lock_guard<std::mutex> lk(g_mtx);
    g_devices[dispatch_key(*pDevice)] = dd;
    return VK_SUCCESS;
}

VKAPI_ATTR void VKAPI_CALL p54_DestroyDevice(VkDevice device, const VkAllocationCallbacks* pAllocator) {
    PFN_vkDestroyDevice fn = nullptr;
    {
        std::lock_guard<std::mutex> lk(g_mtx);
        auto it = g_devices.find(dispatch_key(device));
        if (it != g_devices.end()) { fn = it->second.DestroyDevice; g_devices.erase(it); }
    }
    if (fn) fn(device, pAllocator);
}

VKAPI_ATTR void VKAPI_CALL p54_GetDeviceQueue(VkDevice device, uint32_t family, uint32_t idx, VkQueue* pQueue) {
    PFN_vkGetDeviceQueue fn = nullptr;
    {
        std::lock_guard<std::mutex> lk(g_mtx);
        auto& dd = g_devices[dispatch_key(device)];
        fn = dd.GetDeviceQueue;
    }
    fn(device, family, idx, pQueue);
    std::lock_guard<std::mutex> lk(g_mtx);
    auto& dd = g_devices[dispatch_key(device)];
    if (dd.gfx_queue == VK_NULL_HANDLE && pQueue && *pQueue) { dd.gfx_queue = *pQueue; dd.gfx_family = family; }
}

VKAPI_ATTR void VKAPI_CALL p54_GetDeviceQueue2(VkDevice device, const VkDeviceQueueInfo2* pInfo, VkQueue* pQueue) {
    PFN_vkGetDeviceQueue2 fn = nullptr;
    {
        std::lock_guard<std::mutex> lk(g_mtx);
        fn = g_devices[dispatch_key(device)].GetDeviceQueue2;
    }
    if (!fn) return;
    fn(device, pInfo, pQueue);
    std::lock_guard<std::mutex> lk(g_mtx);
    auto& dd = g_devices[dispatch_key(device)];
    if (dd.gfx_queue == VK_NULL_HANDLE && pQueue && *pQueue) { dd.gfx_queue = *pQueue; dd.gfx_family = pInfo->queueFamilyIndex; }
}

VKAPI_ATTR VkResult VKAPI_CALL p54_CreateSwapchainKHR(VkDevice device, const VkSwapchainCreateInfoKHR* pCI, const VkAllocationCallbacks*, VkSwapchainKHR* pSwapchain) {
    std::lock_guard<std::mutex> lk(g_mtx);
    auto& dd = g_devices[dispatch_key(device)];
    auto& id = g_instances[dd.inst_key];

    auto* sc = new HeadlessSwapchain();
    sc->dev = device;
    sc->format = pCI->imageFormat;
    sc->width = pCI->imageExtent.width ? pCI->imageExtent.width : env_u32("P54_HEADLESS_WIDTH", 1280);
    sc->height = pCI->imageExtent.height ? pCI->imageExtent.height : env_u32("P54_HEADLESS_HEIGHT", 720);
    sc->count = (pCI->minImageCount >= 2 && pCI->minImageCount <= 4) ? pCI->minImageCount : 3;

    VkCommandPoolCreateInfo cpci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, nullptr, VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, dd.gfx_family};
    if (dd.CreateCommandPool(device, &cpci, nullptr, &sc->cmd_pool) != VK_SUCCESS) { delete sc; return VK_ERROR_OUT_OF_HOST_MEMORY; }

    sc->images.resize(sc->count); sc->image_mem.resize(sc->count);
    sc->staging_buf.resize(sc->count); sc->staging_mem.resize(sc->count); sc->staging_ptr.resize(sc->count, nullptr);
    sc->cmds.resize(sc->count); sc->fences.resize(sc->count); sc->pending.resize(sc->count, false);

    VkCommandBufferAllocateInfo cbai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, nullptr, sc->cmd_pool, VK_COMMAND_BUFFER_LEVEL_PRIMARY, sc->count};
    dd.AllocateCommandBuffers(device, &cbai, sc->cmds.data());

    const VkDeviceSize buf_bytes = static_cast<VkDeviceSize>(sc->width) * sc->height * 4u;
    for (uint32_t i = 0; i < sc->count; ++i) {
        VkImageCreateInfo ici{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO, nullptr, 0, VK_IMAGE_TYPE_2D, sc->format, {sc->width, sc->height, 1}, 1, 1, VK_SAMPLE_COUNT_1_BIT, VK_IMAGE_TILING_OPTIMAL, pCI->imageUsage | VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT, VK_SHARING_MODE_EXCLUSIVE, 0, nullptr, VK_IMAGE_LAYOUT_UNDEFINED};
        dd.CreateImage(device, &ici, nullptr, &sc->images[i]);
        VkMemoryRequirements ireq{}; dd.GetImageMemoryRequirements(device, sc->images[i], &ireq);
        VkMemoryAllocateInfo iai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, nullptr, ireq.size, find_mem_type(id, dd.phys, ireq.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)};
        dd.AllocateMemory(device, &iai, nullptr, &sc->image_mem[i]);
        dd.BindImageMemory(device, sc->images[i], sc->image_mem[i], 0);

        VkBufferCreateInfo bci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, nullptr, 0, buf_bytes, VK_BUFFER_USAGE_TRANSFER_DST_BIT, VK_SHARING_MODE_EXCLUSIVE, 0, nullptr};
        dd.CreateBuffer(device, &bci, nullptr, &sc->staging_buf[i]);
        VkMemoryRequirements breq{}; dd.GetBufferMemoryRequirements(device, sc->staging_buf[i], &breq);
        VkMemoryAllocateInfo bai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, nullptr, breq.size, find_mem_type(id, dd.phys, breq.memoryTypeBits, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)};
        dd.AllocateMemory(device, &bai, nullptr, &sc->staging_mem[i]);
        dd.BindBufferMemory(device, sc->staging_buf[i], sc->staging_mem[i], 0);
        dd.MapMemory(device, sc->staging_mem[i], 0, buf_bytes, 0, &sc->staging_ptr[i]);

        VkFenceCreateInfo fci{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO, nullptr, 0};
        dd.CreateFence(device, &fci, nullptr, &sc->fences[i]);
    }
    init_shm_ring(sc);
    *pSwapchain = reinterpret_cast<VkSwapchainKHR>(sc);
    g_swapchains[*pSwapchain] = sc;
    return VK_SUCCESS;
}

VKAPI_ATTR void VKAPI_CALL p54_DestroySwapchainKHR(VkDevice device, VkSwapchainKHR swapchain, const VkAllocationCallbacks*) {
    std::lock_guard<std::mutex> lk(g_mtx);
    auto it = g_swapchains.find(swapchain);
    if (it == g_swapchains.end()) return;
    HeadlessSwapchain* sc = it->second;
    g_swapchains.erase(it);
    auto& dd = g_devices[dispatch_key(device)];
    dd.DeviceWaitIdle(device);
    for (uint32_t i = 0; i < sc->count; ++i) {
        if (sc->staging_ptr[i]) dd.UnmapMemory(device, sc->staging_mem[i]);
        dd.DestroyFence(device, sc->fences[i], nullptr);
        dd.DestroyBuffer(device, sc->staging_buf[i], nullptr);
        dd.FreeMemory(device, sc->staging_mem[i], nullptr);
        dd.DestroyImage(device, sc->images[i], nullptr);
        dd.FreeMemory(device, sc->image_mem[i], nullptr);
    }
    dd.DestroyCommandPool(device, sc->cmd_pool, nullptr);
    if (sc->shm_base) ::munmap(sc->shm_base, sc->shm_bytes);
    if (sc->shm_fd >= 0) ::close(sc->shm_fd);
    delete sc;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_GetSwapchainImagesKHR(VkDevice, VkSwapchainKHR swapchain, uint32_t* pCount, VkImage* pImages) {
    std::lock_guard<std::mutex> lk(g_mtx);
    auto* sc = g_swapchains[swapchain];
    if (!pImages) { *pCount = sc->count; return VK_SUCCESS; }
    const uint32_t n = (*pCount < sc->count) ? *pCount : sc->count;
    std::memcpy(pImages, sc->images.data(), n * sizeof(VkImage));
    *pCount = n;
    return (n < sc->count) ? VK_INCOMPLETE : VK_SUCCESS;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_AcquireNextImageKHR(VkDevice device, VkSwapchainKHR swapchain, uint64_t, VkSemaphore semaphore, VkFence fence, uint32_t* pImageIndex) {
    std::lock_guard<std::mutex> lk(g_mtx);
    auto& dd = g_devices[dispatch_key(device)];
    auto* sc = g_swapchains[swapchain];
    const uint32_t idx = sc->next_idx;
    sc->next_idx = (sc->next_idx + 1u) % sc->count;
    flush_slot_to_shm(dd, sc, idx);
    *pImageIndex = idx;
    if ((semaphore != VK_NULL_HANDLE || fence != VK_NULL_HANDLE) && dd.gfx_queue != VK_NULL_HANDLE) {
        VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO, nullptr, 0, nullptr, nullptr, 0, nullptr, semaphore ? 1u : 0u, semaphore ? &semaphore : nullptr};
        dd.QueueSubmit(dd.gfx_queue, 1, &si, fence);
    }
    return VK_SUCCESS;
}

VKAPI_ATTR VkResult VKAPI_CALL p54_AcquireNextImage2KHR(VkDevice device, const VkAcquireNextImageInfoKHR* pInfo, uint32_t* pImageIndex) {
    return p54_AcquireNextImageKHR(device, pInfo->swapchain, pInfo->timeout, pInfo->semaphore, pInfo->fence, pImageIndex);
}

VKAPI_ATTR VkResult VKAPI_CALL p54_QueuePresentKHR(VkQueue queue, const VkPresentInfoKHR* pPresent) {
    std::lock_guard<std::mutex> lk(g_mtx);
    for (uint32_t s = 0; s < pPresent->swapchainCount; ++s) {
        auto it = g_swapchains.find(pPresent->pSwapchains[s]);
        if (it == g_swapchains.end()) continue;
        HeadlessSwapchain* sc = it->second;
        auto& dd = g_devices[dispatch_key(sc->dev)];
        const uint32_t idx = pPresent->pImageIndices[s];

        // Pipelined 1-frame async readback: copy previous finished slot to /dev/shm without stalling current GPU frame!
        if (sc->last_submitted >= 0 && static_cast<uint32_t>(sc->last_submitted) != idx) {
            flush_slot_to_shm(dd, sc, static_cast<uint32_t>(sc->last_submitted));
        }
        flush_slot_to_shm(dd, sc, idx);

        VkCommandBuffer cmd = sc->cmds[idx];
        VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO, nullptr, VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT, nullptr};
        dd.BeginCommandBuffer(cmd, &bi);

        VkImageMemoryBarrier to_src{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, nullptr, VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT, VK_ACCESS_TRANSFER_READ_BIT, VK_IMAGE_LAYOUT_PRESENT_SRC_KHR, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, VK_QUEUE_FAMILY_IGNORED, VK_QUEUE_FAMILY_IGNORED, sc->images[idx], {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1}};
        dd.CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr, 1, &to_src);

        VkBufferImageCopy region{0, 0, 0, {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1}, {0, 0, 0}, {sc->width, sc->height, 1}};
        dd.CmdCopyImageToBuffer(cmd, sc->images[idx], VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, sc->staging_buf[idx], 1, &region);

        VkImageMemoryBarrier back_pres{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, nullptr, VK_ACCESS_TRANSFER_READ_BIT, VK_ACCESS_MEMORY_READ_BIT, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, VK_IMAGE_LAYOUT_PRESENT_SRC_KHR, VK_QUEUE_FAMILY_IGNORED, VK_QUEUE_FAMILY_IGNORED, sc->images[idx], {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1}};
        dd.CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, nullptr, 0, nullptr, 1, &back_pres);
        dd.EndCommandBuffer(cmd);

        const uint32_t wait_cnt = (s == 0) ? pPresent->waitSemaphoreCount : 0u;
        std::vector<VkPipelineStageFlags> wait_stages(wait_cnt, VK_PIPELINE_STAGE_TRANSFER_BIT);
        VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO, nullptr, wait_cnt, wait_cnt ? pPresent->pWaitSemaphores : nullptr, wait_cnt ? wait_stages.data() : nullptr, 1, &cmd, 0, nullptr};
        dd.QueueSubmit(queue, 1, &si, sc->fences[idx]);
        sc->pending[idx] = true;
        sc->last_submitted = static_cast<int32_t>(idx);
        if (pPresent->pResults) pPresent->pResults[s] = VK_SUCCESS;
    }
    return VK_SUCCESS;
}

} // namespace

// --- Official Khronos Vulkan Layer Entrypoints ---
P54_LAYER_EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetDeviceProcAddr(VkDevice device, const char* pName) {
    if (!pName) return nullptr;
    #define RET_DEV(name) if (std::strcmp(pName, "vk" #name) == 0) return reinterpret_cast<PFN_vkVoidFunction>(p54_##name)
    if (std::strcmp(pName, "vkGetDeviceProcAddr") == 0) return reinterpret_cast<PFN_vkVoidFunction>(vkGetDeviceProcAddr);
    RET_DEV(DestroyDevice); RET_DEV(GetDeviceQueue); RET_DEV(GetDeviceQueue2);
    RET_DEV(CreateSwapchainKHR); RET_DEV(DestroySwapchainKHR); RET_DEV(GetSwapchainImagesKHR);
    RET_DEV(AcquireNextImageKHR); RET_DEV(AcquireNextImage2KHR); RET_DEV(QueuePresentKHR);
    #undef RET_DEV
    std::lock_guard<std::mutex> lk(g_mtx);
    auto it = g_devices.find(dispatch_key(device));
    return (it != g_devices.end() && it->second.next_gdpa) ? it->second.next_gdpa(device, pName) : nullptr;
}

P54_LAYER_EXPORT VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance instance, const char* pName) {
    if (!pName) return nullptr;
    #define RET_INST(name) if (std::strcmp(pName, "vk" #name) == 0) return reinterpret_cast<PFN_vkVoidFunction>(p54_##name)
    if (std::strcmp(pName, "vkGetInstanceProcAddr") == 0) return reinterpret_cast<PFN_vkVoidFunction>(vkGetInstanceProcAddr);
    if (std::strcmp(pName, "vkGetDeviceProcAddr") == 0) return reinterpret_cast<PFN_vkVoidFunction>(vkGetDeviceProcAddr);
    RET_INST(CreateInstance); RET_INST(DestroyInstance); RET_INST(CreateDevice);
    RET_INST(CreateXlibSurfaceKHR); RET_INST(DestroySurfaceKHR);
    RET_INST(GetPhysicalDeviceXlibPresentationSupportKHR); RET_INST(GetPhysicalDeviceSurfaceSupportKHR);
    RET_INST(GetPhysicalDeviceSurfaceCapabilitiesKHR); RET_INST(GetPhysicalDeviceSurfaceFormatsKHR);
    RET_INST(GetPhysicalDeviceSurfacePresentModesKHR);
    #undef RET_INST
    if (instance == VK_NULL_HANDLE) return nullptr;
    std::lock_guard<std::mutex> lk(g_mtx);
    auto it = g_instances.find(dispatch_key(instance));
    return (it != g_instances.end() && it->second.next_gipa) ? it->second.next_gipa(instance, pName) : nullptr;
}

P54_LAYER_EXPORT VKAPI_ATTR VkResult VKAPI_CALL vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface* pVersionStruct) {
    if (!pVersionStruct || pVersionStruct->sType != LAYER_NEGOTIATE_INTERFACE_STRUCT) return VK_ERROR_INITIALIZATION_FAILED;
    if (pVersionStruct->loaderLayerInterfaceVersion > 2) pVersionStruct->loaderLayerInterfaceVersion = 2;
    pVersionStruct->pfnGetInstanceProcAddr = vkGetInstanceProcAddr;
    pVersionStruct->pfnGetDeviceProcAddr = vkGetDeviceProcAddr;
    pVersionStruct->pfnGetPhysicalDeviceProcAddr = nullptr;
    return VK_SUCCESS;
}

P54_LAYER_EXPORT VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateInstanceLayerProperties(uint32_t* pCount, VkLayerProperties* pProps) {
    if (!pProps) { *pCount = 1; return VK_SUCCESS; }
    if (*pCount == 0) return VK_INCOMPLETE;
    std::memset(pProps, 0, sizeof(VkLayerProperties));
    std::strncpy(pProps->layerName, P54_LAYER_NAME, VK_MAX_EXTENSION_NAME_SIZE - 1);
    pProps->specVersion = VK_API_VERSION_1_3;
    pProps->implementationVersion = 1;
    std::strncpy(pProps->description, "Project: 54 v2 Headless NVIDIA Swapchain & /dev/shm Stream Layer", VK_MAX_DESCRIPTION_SIZE - 1);
    *pCount = 1;
    return VK_SUCCESS;
}

P54_LAYER_EXPORT VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateInstanceExtensionProperties(const char* pLayerName, uint32_t* pCount, VkExtensionProperties*) {
    if (pLayerName && std::strcmp(pLayerName, P54_LAYER_NAME) == 0) {
        if (pCount) *pCount = 0;
        return VK_SUCCESS;
    }
    return VK_ERROR_LAYER_NOT_PRESENT;
}
