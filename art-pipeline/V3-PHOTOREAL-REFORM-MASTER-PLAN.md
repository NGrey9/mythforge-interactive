# Project: 54 — V3 Photorealism, Gameplay & Legal Reform Master Plan (War-Room Consensus)

| Trường Thông Tin | Quyết Định Khóa Cứng (Binding V3 Studio Doctrine — 2026-12-13) |
| :--- | :--- |
| **Chủ đầu tư / Phê duyệt tối hậu** | Founder (MythForge Interactive) |
| **Hội đồng tranh luận (2 vòng)** | **13 Chuyên gia** (12 bộ phận đầy đủ + Agent `hardcore-bodycam-player` mới) |
| **Thực trạng V2-6b (Chấm lại Zero-Curve)** | **`PLAYER_VERDICT: REJECT (32.5/100 · 7/7 Auto-Veto)`** \| **`REALISM_VERDICT: REJECT (37.5% · 47/100)`** *(Hủy bỏ kết quả lạm phát `91/100` của V2-6)* |
| **Chiến trường Proof-of-Realism #1 (Phase 3A)** | **Đồi A1 (1954) — `Hầm Ngầm → Cửa Lô Cốt Bình Minh` (`Shot 1`, Diorama & Combat PoC `15m × 15m`)** |
| **Mở rộng Phase 3B / Chapter 2** | **Phase 3B:** Tuyến hào Đồi A1 `35m+` + Bộc phá `960kg TNT` → Đỉnh A1 \| **Chapter 2 (Hậu Vertical Slice):** Hà Nội 1946 Hàng Đào + Đục tường 14cm + M8 Greyhound |
| **Engine Sản Xuất Năm 1** | **Godot 4.4.1 `Forward+` Vulkan** (`GDExtension C++20` + Baked Cycles 4K `LightmapGI` + `h264_nvenc` WebCodecs) — **100% Asset & C++20 Độc Lập Engine** (mở đường port UE5.5 ở Năm 2+) |
| **Định hướng Thương mại Năm 1** | **Steam Demo / Steam Next Fest / Indie Publisher** *(tạm hoãn Epic MegaGrants Năm 1 để tuân thủ tuyệt đối Epic EULA — 0% vi phạm)* |
| **Ngân sách & Hạ tầng** | **`\$0.00` Out-of-Pocket (Zero Card Risk)** · **`0%` tải GPU laptop cá nhân** · Dự toán Phase 3A: **`3.0 – 5.0h`** trong quỹ **`28:08h/tuần`** Kaggle `T4 x2` |

---

## 1. Chẩn Đoán Gốc Rễ: Tại Sao Loop V2-6b Chỉ Đạt `~28%–37.5%` Photorealism Thực Tế?

Cuộc kiểm toán thẳng thắn 2 vòng của 13 bộ phận đã bóc trần **8 nguyên nhân gốc chí mạng** khiến V2-6b không thể qua mắt người chơi thật dù đã chạy Cycles `96 spp`:

1. **Bệnh "Nặn Hero Asset bằng code `bmesh`" (`bake_v2_theaters_optix.py` — `9,918` dòng):** Toàn bộ vật thể trung tâm (súng 1P Sten Mk II, khóa nòng Mosin, xe M8 Greyhound 6 mặt cắt lục giác, quần áo 3P phồng vertex `26mm + sin()`, tay áo 1P hình trụ, bao cát `cement_bag`, gốc cây đa chóp nón 4 gai, lỗ đục tường boolean, ngọn lửa 6 hình nón, dây thép gai 10 đoạn) đều là hình học procedural thô — tạo cảm giác game mod giai đoạn 2008–2011.
2. **Lỗi Cảm Biến Camera DSLR (`sensor_width = 36.0 mm`, `use_dof = True`, `f/7.1`, `focus = 5.5 m`):** Khiến **đôi tay và súng 1P ở khoảng cách `0.38 m` bị xóa phông mờ nhòe thành nhựa** (trong khi Bodycam thật dùng cảm biến `1/1.9"` ≈ `6.4 mm`, sắc nét tận mép tay và khóa nòng).
3. **Súng 1P Sai Sử & Mất Chi Tiết Cơ Khí:** Mosin-Nagant M44 bị dùng khung súng săn hiện đại lòi băng đạn hộp rời dưới thân, thiếu khóa nòng thẳng bi tròn và lưỡi lê gập 4 cạnh; Sten Mk II thành 2 ống PVC đen bóng với băng đạn quá khổ.
4. **Đứt Gãy Shader Khi Xuất `.glb` Sang Godot (`Cycles → glTF Loss`):** Các node procedural Cycles (`Wet Puddles`, `AmbientOcclusion`, `Pointiness`, `Displacement`, `Cloth Sheen`) bị glTF 2.0 âm thầm vứt bỏ khi xuất `.glb`, làm hình real-time phẳng và tệ hơn cả ảnh Cycles.
5. **Lỗi Render Độ Phân Giải Thấp & CPU MJPEG Trong Runtime:**
   - `godot-v2/project.godot:144` đặt `scaling_3d/scale = 0.75` trên viewport `1280×720` → render thực tế chỉ **`960×540`**, xóa sạch mọi micro-normal!
   - `cloud-server/v2/launch_godot_cloud.py:672–679` đẩy **CPU JPEG** qua `/ws` thay vì `h264_nvenc` → vỡ hạt vùng tối và trễ `120–250 ms`.
6. **Gameplay Thực Tế Mới Là "Bắn Bia Tĩnh" (`MainGame.gd`):**
   - `TacticalAIKernel` (đã test pass 2,000 ticks trong `src/ai/core/`) **chưa từng được nối vào runtime**; mỗi màn chỉ có 2 lính tĩnh không xương/không ragdoll, tụt xuống sàn `-34 cm` khi bị áp chế và đổ cứng `90°` như ki gỗ khi chết; lựu đạn là `OmniLight3D` tàng hình xuyên tường; 0 animation nạp đạn/kéo khóa nòng 1P; 0 `GPUParticles3D`, 0 `LightmapGI`, 0 `Decal`.
7. **Âm Thanh WebAudio Kiểu "Flash Game 2005" & Phá Vỡ Zero-HUD:** Tiếng súng tổng hợp `sawtooth` + `Math.random()`, callout phát tiếng bíp `680 Hz`, thắng màn phát 2 nốt nhạc triangle, 0 3D HRTF, 0 bước chân; mặc định bật đầy Hitmarker chữ X, thanh máu/đạn và toolbar dev.
8. **Lạm Phát Điểm Hệ Thống Trong Kiểm Định V2:** Chấm tương đối theo V1, chấm checklist kiểu "có vật thể = pass", tin vào cờ tự khai `"zero_primitive_rule_enforced": true`, cộng khống điểm code trên đĩa vào điểm game dù chưa có khung hình Vulkan thực chiến.

---

## 2. Bốn Phán Quyết Khóa Cứng Của Học Thuyết Studio V3 (Binding V3 Doctrine)

### Phán Quyết 1 — Tập Trung Hỏa Lực Vào 01 Đấu Trường Proof-of-Realism Trước (`Phase 3A: Đồi A1 — Hầm Ngầm → Bình Minh`)
- **Phase 3A (`15m × 15m` Diorama & Combat PoC):** Chỉ tập trung vào **Đồi A1 1954 (`Shot 1`: Hầm Ngầm bê tông-gạch vỡ → Cửa gỗ xé toạc → Sườn bùn đỏ laterite → Bao cát thật → Gốc Cây Đa Cụt → Cờ 1954 sao vàng cánh bầu → Chiến sĩ PAVN 1954 + 1P Tay/Áo/Mosin M44)**.
  - *Vì sao chọn Đồi A1 Shot 1 trước:* (1) Ánh sáng ban ngày khắc nghiệt (`EV -2.0 → +5.5`) không thể giấu lỗi sau bóng tối/sương đêm — vượt qua được cửa này thì mọi cảnh khác đều đáng tin; (2) Tận dụng được ngay bộ scan bê tông/gạch/gỗ vỡ + hiệu ứng lóa *Auto-Exposure* mà **không bị kẹt nút cổ chai xe bọc thép M8 Greyhound**; (3) Đồng bộ 100% GDD, Narrative, Vũ khí 1954 và an toàn IP tuyệt đối; (4) Chỉ tốn **`3.0 – 5.0 giờ GPU`** trên quỹ `28:08h/tuần` của Kaggle `T4 x2`.
- **Phase 3B (Sau khi Gate 3A đạt `>= 88/100`):** Mở rộng ra toàn tuyến **Chiến hào Đồi A1 (`35m+`) + Hốc trú ẩn + Pháo sáng dù + Bộc phá `960kg TNT` + 4–6 AI bọc sườn → Đỉnh Đồi A1**.
- **Chapter 2 (Hậu Vertical Slice Năm 1):** **Hà Nội 1946 (Phố Hàng Đào + Đục tường 14cm + M8 Greyhound + Sten Mk II + Quy luật cúp điện `20:03` 0 đèn đường)** — không tiêu tốn GPU trong Phase 3A/3B.

### Phán Quyết 2 — Luật `Zero-Procedural-Hero` & Clean-Room Pháp Lý Thương Mại (`\$0.00`)

#### Danh Sách CẤM TUYỆT ĐỐI (`P0 HARD BAN` — Chặn Tự Động Bởi QA `CHECK_11` & `CHECK_12`)
| Hạng Mục Bị Cấm | Lý Do Cấm Vĩnh Viễn |
| :--- | :--- |
| **Hero Asset tạo bằng code `bmesh` / primitive** | Tạo silhouette đồ chơi/nhựa, phá vỡ photorealism từ gốc. Python/Blender V3 chỉ được phép dùng cho: Assembly, Retopo/Bake, Lighting, Collision & Export. |
| **Tencent `Hunyuan3D-2.0 / 2.1`** | Giấy phép Tencent Community **cấm sử dụng/phân phối tại EU, UK và Hàn Quốc** — tự sát thương mại trên Steam toàn cầu! |
| **`nvdiffrast` (bên trong TRELLIS `to_glb()` & HF Spaces) & `RMBG-1.4/2.0`** | Giấy phép nghiên cứu phi thương mại (`NVIDIA Source Code License` / `CC-BY-NC`). |
| **AI Image-to-3D cho Súng 1P & Mặt/Tay Người** | Sinh lưới non-manifold chảy dính thước ngắm/khóa nòng/ngón tay, không thể rig và animate cơ khí. |
| **`MetaHuman` & Legacy `Quixel Megascans (UE-Only)` trong Godot 4** | Vi phạm trực tiếp Epic EULA! Trong Godot 4 **chỉ được dùng** `CC0`, `CC-BY 4.0`, `MIT/Apache-2.0`, `Mixamo` (đóng gói trong `.pck`) và `Fab Standard License Free`. |
| **Đẩy file `.fbx` Mixamo thô lên Public GitHub** | Điều khoản Mixamo chỉ cho phân phối đã đóng gói/biên dịch trong game (`.pck`/`.pak`). Lưu raw `.fbx` riêng tại Private Kaggle Dataset / Diversion. |

#### Bảng Nguồn Tài Sản Hợp Pháp Bắt Buộc V3 (`art-pipeline/ASSET_PROVENANCE.json` + `THIRD_PARTY_LICENSES.md`)
| Nhóm Tài Sản V3 | Nguồn Hợp Pháp (`\$0.00`, Commercial Cleared) | Ngân Sách Hình Học, Xương & Vật Liệu (Khóa Cứng) |
| :--- | :--- | :--- |
| **Vũ khí 1P (`Mosin-Nagant M44`, sau đó `MAT-49`, `PPSh-41`, `MAS-36`)** | **Sketchfab API (`CC0` & `CC-BY 4.0` xác thực tác giả, CẤM rip game)** hoặc dựng hard-surface CAD chính xác mm trong Blender | `18K–35K tris` LOD0 · `2K KTX2/BC7/BC5` ORM · tách rời **`BoltBone`, `MagBone`, `TriggerBone`** + đủ **8 sockets** (`GripSocket_L/R`, `RearSightSocket`, `FrontSightSocket`, `MuzzleSocket`, `EjectSocket`, `BoltHandleSocket`, `MagWellSocket`) · Đạt **100% ADS Iron-Sight Close-Up Gate** |
| **Tay & Cánh Tay 1P (`Hero 1P Arms`)** | **MPFB2 (`CC0` base)** hoặc FPS hands `CC0/CC-BY 4.0` có bản đồ da thật (lỗ chân lông, gân, móng, bụi bùn) + tay áo **Blender Cloth Sim** | `<= 16K tris` · `<= 46 bones` (có `lowerarm_twist_01_l/r`) · `2K Skin` + `2K Cloth` (`Linear 0.08–0.18`, `Sheen/Fuzz`, `Coat=0`) · **Screen-Space SSS CHỈ bật cho 1P Hands (`<= 0.35 ms`)** |
| **Nhân Vật 3P (`Bộ đội PAVN 1954` & `Lính Pháp 1954`)** | **MPFB2 (`CC0` hình thể Đông Nam Á `164–168 cm` / Âu `175–180 cm` + Hair Cards + Mắt/Mày)** + **Blender Cloth Sim** (quân phục kaki, mũ cối bọc lưới tre + lá, dải vải trắng đánh đêm, ba lô con cóc, dép cao su) + **Mixamo / Cascadeur Free** | Tách rời prefab `.glb` động (KHÔNG bake tĩnh vào world!) · `<= 65 bones` · `LOD0 <= 18K / LOD1 <= 8K / LOD2 <= 3.5K tris` · `<= 24 MB` ORM/phe · **Fast Wrap Skin (`<= 0.15 ms`)** · Đủ `AnimationTree` + `PhysicalBoneSimulator3D` ragdoll (auto-freeze `2.5s`) |
| **Prop Hữu Cơ Tĩnh Đặc Thù 1954 *(Tối đa `8–12` prop toàn game; chỉ `4` prop cho Phase 3A!)*** | **Nano Banana Studio Ortho** (nền xám trung tính, ánh sáng phẳng không bóng đổ) → **`TripoSG` (`MIT`, 0 `nvdiffrast`, chạy `8–12 GB` trên 1× T4) + `u2net` (`Apache-2.0`)** → **BỎ HẲN ALBEDO AI** → Blender Retopo + High-to-Low Bake Normal/AO/Curvature → **Phủ PBR 4K CC0** | Chỉ dùng cho: `Gốc Cây Đa Cụt` (rễ ăn bùn + gỗ tước cháy), `2` cụm bao cát vải đay sụt lún cao `108–112 cm`, `1` bộ mảng bê tông vỡ cửa hầm lộ cốt thép. Mọi prop khác (đèn bão, điện thoại EE-8, hòm đạn, lựu đạn chày) lấy từ **Poly Haven / Smithsonian / Sketchfab `CC0/CC-BY`** |
| **Kiến Trúc, Địa Hình & Vật Liệu Nền** | **Poly Haven `CC0` + ambientCG `CC0` + Smithsonian 3D `CC0` + `Fab Standard Free`** | Bắt buộc có **Transition Skirt Mesh** (0 giao điểm 90° trơ trụi) · Encode **Vertex Color `RGBA`** (`R=Wet/Mud, G=PlasterPeel, B=Soot/AO, A=Puddle`) + **UV2 4K Cycles Lightmaps** + **`MultiMeshInstance3D`** cho bao cát/gạch vỡ/rác |
| **VFX & Quang Học** | **Blender Mantaflow trên Kaggle GPU** (hard-abort nếu mất CUDA/OptiX) + `GPUParticles3D` | `8×8 2K BC7` flipbook lửa/khói + motion vectors `BC5` · Mưa 3D + tàn lửa + khói cordite + vỏ đạn đồng + mảnh gạch/bùn theo vật liệu · **Bodycam Sensor `6.4 mm`** (xóa vĩnh viễn lỗi blur `36 mm`!) |

### Phán Quyết 3 — Hợp Nhất Kiến Trúc Real-Time Godot 4.4.1 `Forward+` Vulkan (Khóa `60 FPS` Trên Tesla T4)
Toàn bộ 5 phòng ban kỹ thuật đã ký hợp đồng thống nhất:
1. **Single In-Process GDExtension (`libproject54_gdext.so`):** Gộp `GameplayCore` + `TrueFirstPersonIK` + **`TacticalAIKernel`** (C++20, đã pass `7,219` + `2,000` test) chạy trực tiếp trong tiến trình Godot — **xóa vĩnh viễn TCP JSON IPC `:8056`** (giảm độ trễ từ `16–33 ms` về `< 0.05 ms`), kèm 1 `CoordinateAdapter` duy nhất (`C++ +X/+Y/+Z ↔ Godot -Z/+X/+Y`) và `SkeletonModifier3D` 2-bone IK (0 drift tay 1P).
2. **Đồ Họa Real-Time Ngang Cycles (`<= 10.5 ms` GPU @ `720p` Native hoặc `1080p FSR2 0.77`):**
   - Sửa ngay `scaling_3d/scale = 1.0` ở `720p` (chấm dứt lỗi `960×540`!).
   - **TẮT `SDFGI` rò sáng** → Thay bằng **Baked Directional `LightmapGI` (4K Cycles/Godot) + Box-Projected Interior `ReflectionProbe`** (giải phóng `3–4 ms` GPU, khử bóng bệt trong hầm).
   - Siết PSSM `directional_shadow_max_distance = 50m`, bật **Full-Res `SSAO` (`half_size = false`)** tạo contact shadow sắc ở chân bao cát/giày lính.
   - Bổ sung **Decal Pool (`96–128` cái)** cho vũng nước, muội khói, bùn, lỗ đạn theo 7 vật liệu + **`GPUParticles3D`** + **`CompositorEffect` HDR Pre-Tonemap Halation & Histogram Auto-Exposure bất đối xứng** (`SpeedUp = 1.8`, `SpeedDown = 0.9`).
3. **Gunplay, Tactical AI & Vật Lý Thật (`<= 5.5 ms` CPU):**
   - Full animated 1P Mosin M44 (kéo quy-lát 4 pha, nạp kẹp 5 viên / nạp lẻ ngắt được, `Hold R` nghiêng súng đếm đạn thật, căn thước ngắm sắt 1:1 theo `RearSightSocket → FrontSightSocket`), `ShapeCast3D` pullback & sweep-check `Lean Q/E`, đạn substepped vật lý xuyên vật cản, **XÓA SẠCH Hitmarker Arcade**.
   - **4–6 lính địch + 2 đồng đội** có `NavigationRegion3D`, EQS Cover Reservation, Fire-and-Maneuver (Suppressor + Flanker), Perception Hình nón + LKP (0 aimbot), phản xạ né lựu đạn `0.35s`, `RigidBody3D` lựu đạn nảy tường thật, hit-stagger & `PhysicalBoneSimulator3D` ragdoll.
4. **3D Spatial Audio & True Default Zero-HUD:**
   - Khóa mặc định **`zero_hud_clean = true`** (xóa Hitmarker, thanh số HP/đạn, cảnh báo lựu đạn, toolbar dev khỏi màn chiến đấu; dồn cài đặt + thêm `FOV 75–110°` & `CameraOverlayMode` vào `[ESC]`).
   - Xóa sạch tiếng súng `sawtooth` & tiếng bíp; nâng cấp **Client WebAudio 3D HRTF (`PannerNode`) + Ngân hàng mẫu âm CC0/Sonniss `.opus` 5 lớp (`<= 18 MB`) + `ConvolverNode` Reverb (Indoor/Outdoor) + Wall Occlusion Filter + Chest-Mic Limiter/AGC + Tinnitus Low-Pass `550 Hz`** nhận telemetry 3D (`listener`, `pos`, `occ`, `indoor_factor`, `footstep`, `bolt_cycle`, `reload`) trực tiếp từ Godot (`< 8 ms` độ trễ âm thanh).
5. **Streaming `h264_nvenc` WebCodecs & Trần Dung Lượng Cloud:**
   - **Xóa CPU MJPEG trên `/ws`** → đẩy **`h264_nvenc` ULL Annex-B** (`~1.8 ms` async) qua Binary WebSocket tới **Browser `WebCodecs VideoDecoder`** (chạy xuyên proxy HTTPS của Google Colab Free, độ trễ `< 45 ms`, ảnh nét gấp `4×`!).
   - Trần cứng: **`project54_v3_runtime.pck <= 450 MB`** (`< 40s` khởi động trên Colab), **Resident VRAM `<= 4.8 GB`**, **`<= 1,500 Draw Calls`**, **`>= 60 FPS`** (`1% low >= 50 FPS`).

### Phán Quyết 4 — Hệ Thống Kiểm Định Chống Lạm Phát Điểm Vĩnh Viễn
Chi tiết khóa cứng tại [ULTRA-STRICT-PLAYER-RUBRIC.md](file:///d:/projects/game/qa/realism-eval/ULTRA-STRICT-PLAYER-RUBRIC.md):
- **Điểm chính thức = `min(Evaluator, HardcorePlayer)`** (chấm mù độc lập — không lấy trung bình!).
- **Bắt buộc `6-Crop 1:1 Uncompressed Contact Sheet`** + **Weakest-Link Ceiling `min(6_Crops) + 15%`**.
- **Cycles offline = `ASSET-GATE` ONLY** (không bao giờ được tính là điểm game); chỉ **khung hình/video Real-Time Godot 4.4.1 Vulkan** + **bản chơi thử thật** mới được xét **`GAME PASS`** (chênh lệch Vulkan vs Cycles `<= 10%`).
- Mở rộng QA tự động lên **`15` Gates (`CHECK_1 .. CHECK_15`)** gồm kiểm tra AST chống `bmesh` Hero, kiểm tra license/provenance, đo telemetry Vulkan thật trên Tesla T4, tự động cắt 6-Crop & bắt lỗi đen bệt/nhựa trơn, và kiểm tra va chạm bắn thực tế.

---

## 3. Lộ Trình Triển Khai V3 (`\$0.00` · Kaggle `T4 x2` + Colab Free)

| Giai Đoạn | Đầu Việc Cốt Lõi | Dự Toán Cloud GPU (`\$0.00`) | Cổng Kiểm Duyệt Bắt Buộc |
| :--- | :--- | :--- | :--- |
| **Sprint V3.0 — Khóa Hạ Tầng & QA Chống Gian Lận** | 1. Xây `run_v3_qa_gates.py` (`CHECK_11..15`) + `ASSET_PROVENANCE.json` + `THIRD_PARTY_LICENSES.md`.<br>2. Biên dịch `libproject54_gdext.so` (gộp `GameplayCore` + `TacticalAIKernel` + `TrueFirstPersonIK`) trên GitHub Actions / Codespaces (`0h` GPU).<br>3. Sửa `project.godot` (`720p` native), nâng `/ws` sang **`h264_nvenc` WebCodecs**, cài khung **3D HRTF WebAudio `.opus`** & mặc định `zero_hud_clean = true`. | `0.0h` GPU *(GitHub Actions + Kaggle CPU)* | `CHECK_1..12` PASS · C++20 `GDExtension` load sạch · `h264_nvenc` WebCodecs decode `< 45 ms` |
| **Phase 3A — `Hill A1 Shot 1` Proof-of-Realism (`15m × 15m` Diorama + Combat PoC)** | 1. **Asset Foundry (Kaggle `T4 x2`):** Lấy Mosin M44 chuẩn sử (`Sketchfab CC0/CC-BY`), tạo 1P Hands + 3P PAVN 1954 (`MPFB2 CC0` + Blender Cloth Sim + Mixamo/Cascadeur), sinh đúng **4 prop `TripoSG (MIT)`** (`Gốc Cây Đa Cụt`, 2 cụm bao cát sụt, 1 mảng bê tông cửa hầm) → bỏ albedo AI → retopo + phủ PBR 4K CC0 + đèn bão/EE-8/lựu đạn chày/cờ 1954 sao bầu.<br>2. **Assembly & Parity:** Ráp Diorama `15m × 15m`, sửa camera **`6.4 mm`**, bake **4K Cycles Directional Lightmap** → đưa vào **Godot 4.4.1 `Forward+` Vulkan** (`LightmapGI + ReflectionProbe + Full-Res SSAO + Decal + GPUParticles3D + CompositorEffect`).<br>3. Xuất **6-Crop 1:1 Contact Sheet** + video lia máy 5s từ Vulkan thật. | **`3.0 – 5.0h`** Kaggle `T4 x2` *(trong quỹ `28:08h`)* | **`GATE 3A (ASSET & DIORAMA GATE):`** `0/6` Visual Auto-Veto · Mọi Crop `>= 82/100` · `min(Evaluator, Player) >= 88%` · Vulkan vs Cycles `<= 10%` · `>= 55–60 FPS`, `.pck <= 180 MB` |
| **Phase 3B — Full Playable Hill A1 Vertical Slice (`10–15 phút`)** | 1. Mở rộng sang **Chiến hào Đồi A1 `35m+` + Hốc hầm + Pháo sáng dù + `960kg TNT` + Đỉnh A1**.<br>2. Nạp đủ 4 vũ khí 1954 (`Mosin M44`, `PPSh-41`, `MAT-49`, `MAS-36`) + lựu đạn `RigidBody3D` + **4–6 địch & 2 đồng đội `TacticalAIKernel`** (Cover/Flank/Ragdoll) + ngân hàng âm thanh 5 lớp `.opus` + điện thoại EE-8 + thoại VI/FR thật. | **`8.0 – 12.0h`** Kaggle `T4 x2` | **`GATE 3B (PLAYABLE BUILD GATE):`** `0/7` Auto-Veto · `min(Evaluator, Player) >= 88/100` (MỌI trục `>= 85%`) · `>= 60 FPS` (`1% low >= 50`) · VRAM `<= 4.8 GB` · `.pck <= 450 MB` |
| **Chapter 2 (Hậu Vertical Slice)** | Mở rộng **Hà Nội 1946 (`Hàng Đào + Đục tường 14cm + M8 Greyhound 6×6 + Sten Mk II + 0 đèn đường 20:03`)** sau khi Đồi A1 được Founder duyệt phát hành Demo. | Quỹ tuần kế tiếp (`\$0.00`) | Áp dụng nguyên vẹn **Gate 3A + Gate 3B** |
