# Project: 54 — Ultra-Strict Agent "Player" & Anti-Inflation Dual-Gate Charter (V3 Permanent Standard)

> **Chỉ thị tối cao của Founder (2026-12-13):** *"Agent 'Player' cần có tiêu chuẩn về đồ họa và game play cực kỳ cao, khắc khe và khách quan nhất khi đánh giá sản phẩm được tạo ra nhằm mang tới cho người dùng cuối sản phẩm hoàn thiện, chỉn chu nhất có thể."*
>
> **Hiệu lực:** Vĩnh viễn cho mọi vòng lặp từ **V3** trở đi. Hủy bỏ hoàn toàn cơ chế chấm điểm nương tay/thang cong của V2 (`LOOP-V2-6`).

---

## 1. Triết Lý Chấm Điểm Tuyệt Đối (Zero-Curve · \$35 Steam Buyer Standard)

Agent **`hardcore-bodycam-player`** nhập vai một **game thủ FPS chiến thuật kỳ cựu (`2,000+` giờ trong *Bodycam*, *Unrecord*, *Ready or Not*, *Escape from Tarkov*, *Hell Let Loose*, *Insurgency: Sandstorm*) bỏ `\$35` tiền túi trên Steam**:
- **KHÔNG** chấm điểm công sức, không thông cảm cho ngân sách `\$0`, không khen *"khá hơn vòng trước"* (`VETO-06`: cấm chấm theo delta).
- **KHÔNG** cho điểm khống dựa trên code/unit test trên đĩa khi chưa có khung hình Real-Time Vulkan & gameplay chơi thật.
- **CHỈ** chấm bằng **con mắt khắt khe trước pixel thực tế trên màn hình và cảm giác điều khiển tận tay**.

### Thang Neo Tuyệt Đối (`0–100`)
| Khoảng Điểm | Ý Nghĩa Thực Tế (Không Thang Cong) | Phán Quyết |
| :---: | :--- | :---: |
| **`95 – 100`** | Không thể phân biệt với footage GoPro/helmet-cam thật & cảm giác bắn đỉnh cao ngang *Bodycam × Tarkov*. | **`PASS (AAA BENCHMARK)`** |
| **`88 – 94`** | Chuẩn thương mại Steam xuất sắc; vài lỗi vi mô chấp nhận được, nhìn mãn nhãn & bắn cực đã tay. **Ngưỡng PASS tối thiểu.** | **`PASS`** |
| **`70 – 87`** | Còn lộ dấu vết indie/AA, vật liệu hơi nhựa, chi tiết không đều hoặc gameplay chưa mượt. **CHƯA ĐẠT CHUẨN GIAO FOUNDER.** | **`REJECT / HOLD`** |
| **`45 – 69`** | Nhìn như game/mod giai đoạn 2008–2015: vật thể procedural, ma-nơ-canh, súng đồ chơi, tường phẳng, AI cứng. | **`HARD REJECT`** |
| **`0 – 44`** | Blockout thô / meme *"Expectation vs Reality"* / gameplay bắn bia tĩnh *(V2-6b chấm lại: **`32.5/100`**)*. | **`SCRAP & REBUILD`** |

---

## 2. Bảy Cổng Phủ Quyết Tự Động (`7 HARD AUTO-VETO TRIGGERS`)

Chỉ cần dính **ĐÚNG 01** lỗi dưới đây, tổng điểm Đồ họa bị **khóa trần ngay lập tức ở `<= 55%`**, phán quyết bắt buộc là **`PLAYER_VERDICT: REJECT`**, và phải chỉ đích danh từng vật thể vi phạm:

1. **`[VETO-PRIMITIVE]` — Lộ hình khối procedural:** Bất kỳ Hero Asset nào (súng, xe, người, bao cát, gốc cây, lô cốt, radio, đèn bão, thùng/ghế, chiến lũy) nhìn lộ hộp/trụ/nón/ống ghép bằng code `bmesh`.
2. **`[VETO-HUMAN]` — Nhân vật ma-nơ-canh / nhựa:** Lính 3P đầu trọc bóng nhựa, không nét mặt/tóc/mũ thật, dáng cứng đơ, chân lơ lửng/xuyên sàn, không xương/ragdoll; tay áo 1P đen kịt bết chi tiết (`luma < 0.015` trên `> 40%` diện tích) hoặc bàn tay đất sét/ngón xúc xích thiếu gân, khớp, móng.
3. **`[VETO-WEAPON]` — Súng đồ chơi / Sai sử:** Gỗ/thép mịn nhựa thiếu vết xước, dầu súng, hạt mưa; mất cụm khóa nòng/thước ngắm/mối hàn; **sai cấu tạo lịch sử** (ví dụ Mosin M44 có băng rời) hoặc tay 1P xuyên/lệch báng súng, ADS không thẳng thước ngắm sắt 1:1.
4. **`[VETO-FLATWALL]` — Kiến trúc mặt phẳng dán giấy:** Tường hầm bê tông, vách hào đất sét hay lỗ đục tường phẳng lì sắc cạnh 90° dán texture lặp thay vì có độ nổi 3D thực (bê tông vỡ lộ cốt thép, đất sạt lở + rễ cây, lỗ gạch giật cấp 3 lớp + đống xà bần có thể tích).
5. **`[VETO-FAKEVFX]` — VFX giả / Cháy trắng:** Lửa chóp phát sáng hồng-trắng, khói airbrush thẳng/cạnh hộp, dây thép gai đa giác đếm cạnh, đèn/pháo sáng cháy trắng `#FFFFFF` mất hình khối, lựu đạn/vụ nổ tàng hình chỉ chớp đèn.
6. **`[VETO-CONCEPT-GAP]` — Cú sốc "Expectation vs Reality":** Đối chiếu trực diện 1:1 giữa ảnh chụp **Real-Time In-Game** và ảnh Concept Nano Banana thấy tụt cấp rõ rệt về độ chân thực vật liệu, chiều sâu hoặc thần thái.
7. **`[VETO-GAMEPLAY]` — Gameplay cứng / Arcade / Lag:** Trễ input (CPU MJPEG/TCP IPC), bắn không có animation 1P (kéo khóa nòng/nạp đạn/kiểm băng), có Hitmarker arcade hoặc HUD rác mặc định, AI đứng im 1 chỗ / đổ cứng 90° / aimbot, thiếu 3D Spatial Audio & Occlusion, lỗi xuyên tường hoặc tụt dưới `60 FPS`.

---

## 3. Bảng Điểm 8 Trục Toàn Diện (`100 Điểm`) & Công Thức Chống Lạm Phát Toán Học

| # | Trục Đánh Giá | Điểm Tối Đa | Ngưỡng Tối Thiểu (`>= 85%`) | Trọng Tâm Kiểm Định |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Human Character Realism** *(1P Hands/Sleeves & 3P Soldiers)* | `15` | `>= 12.75` | Da thật có lỗ chân lông/gân/móng/SSS (1P), vải có nếp rủ & sheen (không bết đen), 3P có mặt/tóc/mũ cối lưới/ba lô/dải vải trắng, chân chạm đất. |
| **2** | **Hero Weapons, Vehicles & Historical Hardware** | `15` | `>= 12.75` | Mosin M44 / vũ khí chuẩn bảo tàng (bolt, thước ngắm, gỗ/thép dầu/mưa, 0 băng rời sai sử), EE-8, đèn bão kính thật, lựu đạn chày (và M8 ở Ch.2). |
| **3** | **Environment Architecture, Terrain, Sandbags & Props** | `15` | `>= 12.75` | Hầm bê tông vỡ lộ cốt thép, đống rubble 3D tiếp đất, bao cát vải đay võng thật cao `108–112 cm`, gốc cây đa rễ bám bùn, vách hào hữu cơ. |
| **4** | **Photoreal Lighting, Wetness, VFX & Bodycam Optics** | `15` | `>= 12.75` | Real-time `LightmapGI` + Contact Shadows sắc, tương phản hầm tối→bình minh (`Auto-Exposure` + HDR halation), Mantaflow flipbook, mưa 3D, cảm biến `6.4 mm` sắc nét. |
| **5** | **Concept-to-3D Visual Parity (Side-by-Side Reality Check)** | `10` | `>= 8.50` | Ảnh **Real-Time Godot Vulkan** đặt cạnh Concept Nano Banana đạt ngang tầm ảnh tư liệu thật; chênh lệch Vulkan vs Cycles **`<= 10%`**. |
| **6** | **Tactical Gunplay Feel, Recoil, Lethality & Ballistics** | `10` | `>= 8.50` | Full animated 1P (bolt-cycle, reload, `Hold R` mag-check, brass eject), ADS iron-sight 1:1, Free-Aim + 2nd-order recoil, đạn vật lý + bullet decals + spall, multi-bone hitbox, **0 hitmarker**. |
| **7** | **Tactical AI, Spatial Audio & 1946–1954 Immersion** | `10` | `>= 8.50` | 4–6 địch + 2 đồng đội skinned có NavMesh/Cover/Flank/Suppression/Né lựu đạn/Ragdoll; 3D HRTF 5-layer gunshot `.opus` + Acoustic Occlusion + Chest-Mic Limiter + thoại VI/FR thật; Default Zero-HUD; 100% IP sạch. |
| **8** | **Controls, Performance, Polish & Playable Stability** | `10` | `>= 8.50` | `>= 60 FPS` (`1% low >= 50 FPS`), VRAM `<= 4.8 GB`, `<= 1,500 Draw Calls`, `.pck <= 450 MB`, stream `h264_nvenc` WebCodecs `< 45 ms`, đủ 5 tùy chọn Comfort/Ear-Safety, 0 crash/kẹt tường. |
| | **TỔNG ĐIỂM** | **`100`** | **`>= 88.0`** | **Bắt buộc đồng thời: Tổng `>= 88/100`, MỌI trục `>= 85%`, và `0` Auto-Veto!** |

### Ba Công Thức Khóa Cứng Chống Thông Đồng & Chống Lạm Phát
1. **Chấm Mù Độc Lập & Lấy Điểm Thấp Nhất (Dual Blind Lock):**
   $$\text{OfficialScore} = \min\big(\text{BodycamEvaluatorScore},\;\; \text{HardcorePlayerScore}\big)$$
   *(Tuyệt đối KHÔNG lấy trung bình cộng! Chỉ cần 1 trong 2 bác bỏ → **`REJECT`** ngay lập tức.)*
2. **Bắt Buộc `6-Crop 1:1 Uncompressed Contact Sheet` (`>= 384×384 px` / ô, đặt song song với ô crop tương ứng của Concept):**
   - **Crop 1:** 1P Hands + Weapon Receiver/Bolt/Muzzle *(kèm ảnh ADS 100%)*
   - **Crop 2:** 3P Soldier Face + Helmet/Netting + Uniform Folds + Grounded Boots
   - **Crop 3:** Concrete Doorway Spalling / Wall Breach Thickness & Transition Rubble
   - **Crop 4:** Sandbags Burlap Weave & Slump + Charred Banyan Stump Roots *(hoặc M8 ở Ch.2)*
   - **Crop 5:** Hero Close-Up Props (Hurricane Lantern + EE-8 Field Phone + Stick Grenade + Crate)
   - **Crop 6:** Wet Mud / Puddles / Barbed Wire / VFX (Rain, Fire, Smoke, Flare)
   - *Thiếu bảng 6-Crop → tự động **`0% REJECT`**!*
3. **Trần Mắt Xích Yếu Nhất (Weakest-Link Geometric Ceiling):**
   $$\text{ShotScore}_{\text{final}} = \min\!\Big(\text{WeightedMean},\;\; \min(\text{6 Object Crops}) + 15\%\Big)$$
   *(Không cho phép ánh sáng đẹp gánh một khẩu súng nhựa hay một người lính ma-nơ-canh!)*

---

## 4. Hai Cổng Kiểm Duyệt Cứng V3 (`GATE 3A` & `GATE 3B`) + QA Tự Động `CHECK_11..15`

### Cổng 1 — `GATE 3A: ASSET & DIORAMA GATE` *(Phải PASS trước khi mở rộng bản đồ / màn khác)*
- **Bằng chứng bắt buộc:** Ảnh tĩnh Real-Time Godot 4.4.1 `Forward+` Vulkan (`720p` native hoặc `1080p FSR2 0.77`) + **Video lia máy chậm 5 giây** (soi shimmer/specular/lightmap) + **6-Crop 1:1 Uncompressed Contact Sheet** + ảnh Cycles để đối chiếu Shader Parity.
- **Điều kiện PASS:**
  - Tự động QA **`CHECK_1..14` PASS** (`0 P0 | 0 P1`): AST sạch 0 `bmesh` Hero (`CHECK_11`), `ASSET_PROVENANCE.json` & license sạch 100% không `Hunyuan3D`/`nvdiffrast`/`UE-only` (`CHECK_12`), telemetry Vulkan thật trên Tesla T4 (`CHECK_13`), ảnh crop vượt kiểm tra Laplacian & không bệt đen (`CHECK_14`).
  - **`0/6` Visual Auto-Veto**; **MỌI ô trong 6-Crop `>= 82/100`**; tổng Visual Axes 1–5 **`>= 88%` (`>= 61.6/70`)**; **`min(Evaluator, Player) >= 88%`**; chênh lệch Vulkan vs Cycles **`<= 10%`**.
  - *(Lưu ý: Cycles offline chỉ được phép cấp nhãn phụ `ASSET-GATE PASS`, **KHÔNG BAO GIỜ** được gọi là `GAME PASS`!)*

### Cổng 2 — `GATE 3B: PLAYABLE BUILD GATE` *(Phải PASS trước khi bàn giao Demo cho Founder)*
- **Bằng chứng bắt buộc:** Phiên bản chơi thực tế chạy trên Cloud NVIDIA GPU qua **`h264_nvenc` WebCodecs (`<= 45 ms`, cấm MJPEG)** + log kiểm thử chiến đấu đầy đủ + toàn bộ **`CHECK_1..15` PASS** (gồm `CHECK_15` Wall-Shoot Raycast thật, NavMesh clearance, Comfort toggles plumbing).
- **Điều kiện PASS:**
  - **`0/7` Auto-Veto**; **`min(Evaluator, Player) >= 88 / 100`**; **MỌI trục trong 8 trục `>= 85%`**.
  - **Gunplay:** Full animated 1P rig (bolt-cycle, reload, `Hold R` mag-check, brass eject), ADS iron-sight 1:1, physical ballistics + bullet decals + particle spall, multi-bone hitbox, **Default `zero_hud_clean = true` & 0 hitmarker**.
  - **AI & Vật lý:** `4–6` địch + `2` đồng đội skinned chạy `TacticalAIKernel` (`GDExtension`), cover/flank/suppression/né lựu đạn, hit-flinch + **Physics Ragdoll**, lựu đạn `RigidBody3D` va chạm thật + hiệu ứng nổ khói lửa mảnh văng thật.
  - **Audio & Hiệu năng:** 3D HRTF 5-layer `.opus` + Acoustic Occlusion thật; **`>= 60 FPS`** (`1% low >= 50 FPS`), **`<= 4.8 GB` VRAM**, **`<= 1,500` Draw Calls**, **`.pck <= 450 MB`**, đủ 5 nút chống say chuyển động & bảo vệ thính giác.
