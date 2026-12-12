# Project: 54 — Báo Cáo Đối Chiếu Tàn Khốc Từng Pixel Với *Bodycam* Thật (Reissad Studio UE5.5 vs Loop 3 Live Chrome — Loop Playable 4 Benchmark Gap)

| Thông Tin Kiểm Định | Chi Tiết Xác Minh Trực Tiếp (Zero-Curve Brutal Benchmark Audit) |
| :--- | :--- |
| **Chuyên gia Thẩm định Độc lập** | `bodycam-realism-evaluator` *(Independent Realism & 1946–1954 Historical VETO Gatekeeper)* |
| **Chuẩn Đối Chiếu Tuyệt Đối (Zero Curve)** | **REAL BODYCAM BENCHMARK (`reissad.com/bodycam`, UE5.5):** [final_step_20.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/cc84fd62-9233-40cc-865a-6c81c3cfeeed/final_step_20.png) *(Hero Shot A "See Combat Through The Lens" + Hero Shot B "The True First-Person Feel" + 3 ảnh thu nhỏ dưới trang)* |
| **3 Ảnh Chụp Trực Tiếp Loop 3 Đem Soi Thẳng Mặt** | • **OUR SHOT 1 (Đồi A1 Hồi 1 — Hào Đêm Ướt):** [final_step_99.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_99.png) (`FPS: 30 \| Draws: 256 \| Prims: 155 \| EV100: -1.4`)<br>• **OUR SHOT 2 (Hà Nội 1946 — Phố Cổ Hàng Đào CQB):** [final_step_85.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_85.png) (`FPS: 30 \| Draws: 222 \| Prims: 136 \| EV100: 3.5`)<br>• **OUR SHOT 3 (Đồi A1 Hồi 4 — Hầm Ngầm → Bình Minh):** [final_step_91.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_91.png) (`FPS: 30 \| Draws: 83 \| Prims: 155 \| EV100: -1.9`) |
| **Mã Nguồn WebGL2 Đã Truy Vết Nguyên Nhân Gốc** | [main.js](file:///d:/projects/game/docs/demo/main.js), [shaders.js](file:///d:/projects/game/docs/demo/shaders.js), [textures.js](file:///d:/projects/game/docs/demo/textures.js), [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js), [aiCombat.js](file:///d:/projects/game/docs/demo/aiCombat.js), [styles.css](file:///d:/projects/game/docs/demo/styles.css) *(Three.js r170 WebGL2)* |
| **Điểm Chấm Thẳng Mặt Reissad *Bodycam* (`strict_bodycam_score`)** | **`42 / 100`** *(KHÔNG NƯƠNG TAY — KHÔNG CHẤM THEO THANG CONG!)* |
| **Điểm So Với Trần Lý Thuyết WebGL2 Three.js (`webgl2_ceiling_score`)** | **`54 / 100`** *(Còn bỏ ngỏ **`~46%` năng lực quang học & hình khối** mà Three.js r170 WebGL2 hoàn toàn chạy nổi ở 50–60 FPS!)* |
| **Ngày Thực Hiện** | `2026-12-12` |
| **KẾT LUẬN THẨM ĐỊNH BENCHMARK GAP** | **`REALISM_VERDICT: REJECT`** *(Chấm thẳng mặt chuẩn `reissad.com/bodycam` — tuyệt đối KHÔNG cho phép ảo tưởng rằng bản WebGL2 Loop 3 đã đạt tầm mắt nhìn "như phim thật" của Bodycam!)* |

---

## 1. Sự Thật Trần Trụi (No-Curve Executive Reality Check)

Đặt [final_step_20.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/cc84fd62-9233-40cc-865a-6c81c3cfeeed/final_step_20.png) cạnh ba ảnh Chrome trực tiếp của Loop 3 ([final_step_99.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_99.png), [final_step_85.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_85.png), [final_step_91.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_91.png)), bất kỳ cặp mắt trung thực nào cũng thấy ngay một khoảng cách thị giác **rất lớn và không thể chối cãi**:

- **Reissad *Bodycam* (`final_step_20.png`):** Não bộ người xem bị đánh lừa ngay tích tắc đầu tiên — *“đây là phim quay thực từ camera gắn ngực GoPro!”* Nhờ 7 trụ cột kết hợp đồng thời: **(1) SSAO + bóng tiếp xúc sâu đen ở mọi góc kẹt tường/sàn/đồ vật**, **(2) Optical Bloom & Halation Light-Wrap làm ánh sáng cửa sổ/cửa ra vào tràn quầng mềm đè lên mép gạch tối**, **(3) Foreground Depth-of-Field (Bokeh) làm mờ quang học phần cổ tay/báng súng ở cận cảnh `< 0.5 m`**, **(4) Tương phản silhouette tối đen trên tay & súng 1P (0 đèn fill giả tạo)**, **(5) Sàn nhà hỗn loạn đầy gạch vỡ, giấy vụn, vữa lở, đồ đạc nghiêng ngả**, **(6) Độ cong thấu kính GoPro 12–14 mm rõ rệt kèm viền tối ngàm ống kính dày ở 4 góc**, và **(7) Bảng màu tài liệu khử bão hòa lạnh lì, đen sâu không đục xám**.
- **Bản WebGL2 Loop 3 của chúng ta (`final_step_99/85/91.png`):** Dù đã hết lỗi nhựa bóng của Loop 1–2 và đã nạp texture PBR Poly Haven 1K, nhìn thẳng mặt vẫn mang cảm giác **“game indie WebGL/Unity PBR đầu những năm 2010”** chứ **CHƯA tạo được ảo giác phim tài liệu Bodycam**:
  - **Không có SSAO**, mọi vật thể (thùng đạn, bao cát, tường nhà phố cổ, cột gạch cửa hầm) trông như đặt phẳng lên sàn mà thiếu độ “lún” tiếp xúc.
  - **Không có HDR RenderTarget (`HalfFloatType`) & không có Multi-Pass Optical Bloom / Halation** — cửa hầm bình minh ở Shot 3 bị cắt sắc lẻm đúng 1 pixel như ghép cắt dán, pháo sáng ở Shot 1 chỉ là một hình tròn cam phẳng, đạn vạch đường ở Shot 3 trông như một thanh nhựa cam đặc.
  - **Không có DepthTexture**, dẫn tới **0 Foreground Bokeh (DOF)** trên tay/súng 1P và **0 sương mù bám mặt đất theo độ cao (height mist)** — mọi thứ nét căng vô cực kiểu camera lỗ kim CG.
  - **Lỗi IBL Hầm Ngầm cực nặng ở Shot 3 (`final_step_91.png`):** Đứng bên trong hầm gạch tối nhìn ra bình minh, nhưng **khẩu Mosin-Nagant M44 lại sáng lóa trắng sữa (`RGB ~210`)**, ngược hoàn toàn với silhouette đen kịt của súng 1P trước cửa sổ sáng trong `final_step_20.png`!
  - **Đường đỉnh vách chiến hào (Shot 1) và dãy nhà phố cổ Hàng Đào (Shot 2) thẳng tắp như kẻ thước**, mặt đường đá cuội & nền hầm sạch bóng như vừa quét chổi, không có gạch vỡ, rác chiến trận, cỏ dại hay dây điện võng.
  - **Lính góc nhìn thứ 3 ở cự ly gần (Shot 1 & hai bên mép Shot 2) lộ rõ hình khối ghép trụ/cầu/hộp** (`SphereGeometry` đầu tròn bóng, `CapsuleGeometry` chân tay ống trụ, dáng đứng đơ như hình nhân gỗ).
  - **Độ cong thấu kính (`k1 = 0.117`) quá nhát tay** gần như phẳng, còn viền tối thấu kính (`0.28`) quá mờ nhạt so với ống kính góc siêu rộng GoPro trong `final_step_20.png`.

> **Điểm mấu chốt:** Dù WebGL2 không có Nanite hay Hardware Lumen GI như UE5.5, **ít nhất 75–80% khoảng cách thị giác nói trên KHÔNG PHẢI do giới hạn WebGL2 — mà do bản Loop 3 mới dùng đúng 1 pass `RGBA8` không DepthTexture và chưa khai thác trần thực sự của Three.js r170 WebGL2!**
> - **`strict_bodycam_score` (vs UE5.5 Reissad *Bodycam* — 0 thang cong): `42 / 100`**
> - **`webgl2_ceiling_score` (vs trần lý thuyết Three.js r170 WebGL2 ở 50–60 FPS): `54 / 100`**
> - **Mục tiêu thực tế của Loop Playable 4 (WebGL2):** Đẩy `webgl2_ceiling_score` từ **`54 → >= 90 / 100`** và nâng `strict_bodycam_score` từ **`42 → 72–78 / 100`** *(trần quang học tối đa mà trình duyệt WebGL2 có thể tiệm cận UE5.5 trước khi chuyển hẳn sang bản build UE5.5 RTX/Lumen thật)*.

---

## 2. Bảng Điểm Định Lượng 5 Trục — So Thẳng Chuẩn Reissad *Bodycam* (Zero Curve — `42 / 100`)

| Trục Đánh Giá (5-Axis VETO Rubric — Strict Reissad *Bodycam* Benchmark) | Điểm Thực Tế | Điểm Tối Đa | Tỷ Lệ (%) | Ngưỡng Đạt (`>= 80%`) | Trạng Thái | Nguyên Nhân Khấu Trừ Thẳng Thắn |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Axis 1 — Bodycam Optics, Lighting & UE5.5 Parity** | **7** | 25 | `28.0%` | `>= 20.0` | **FAIL** | Thiếu hoàn toàn `HalfFloatType` HDR + `DepthTexture`, **0 SSAO**, **0 Multi-Pass Bloom/Doorway Halation Light-Wrap**, **0 Foreground Bokeh DOF**, **0 Volumetric Ground Mist**; lỗi IBL khiến súng 1P trong hầm tối (Shot 3) trắng xóa thay vì silhouette tối; độ cong fisheye (`k1=0.117`) & vignette (`0.28`) quá nhẹ; thiếu Lumen GI & Chaos/Niagara thật trên khung hình web. |
| **Axis 2 — Photogrammetry, Silhouette & Visual Fidelity** | **7** | 25 | `28.0%` | `>= 20.0` | **FAIL** | Có PBR Poly Haven 1K nhưng hình khối thô sơ: mép trên hào đất (Shot 1) và mái/ban công phố cổ (Shot 2) thẳng tắp như kẻ thước; sàn phố cổ & sàn hầm sạch trơn không gạch vụn/rác/cỏ dại; lính gần ống kính (Shot 1 & Shot 2) lộ rõ trụ/cầu (`SphereGeometry` + `CapsuleGeometry`); súng Sten Mk II ống trụ trơn không vết hàn/góc vát. |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | **14** | 20 | `70.0%` | `>= 16.0` | **FAIL** | Ý tưởng lịch sử xuất sắc (Dân Công, Mosin M44, Sten Mk II, Hàng Đào 1946, Đồi A1 1954, 100% original IP), nhưng độ tin cậy phim tài liệu bị phá vỡ bởi hình nhân lính đồ chơi, phố cổ quá sạch bóng, cột cờ cắm giữa tâm ảnh Shot 2, và **Shot 2 (`final_step_85.png`) + Shot 3 (`final_step_91.png`) vẫn còn dính mã `[LOC_VI_HN46_02]` & `[LOC_VI_TAC_15]`** trên khung hình! |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | **9** | 15 | `60.0%` | `>= 12.0` | **FAIL** | Hệ gameplay lõi web tốt (Prone 360°, Lean Q/E, Free-Aim, Spring Recoil, đục tường, Bom Ba Càng, Zero-HUD diegetic khi khóa chuột), nhưng trên 3 ảnh chụp vẫn lộ nhiều UI chrome web-app (Top Bar bóng, box vũ khí, telemetry góc trái), chưa có Chaos fracture từng mảng gạch thật hay True-FP full-body IK nhìn thấy chân/ngực. |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | **5** | 15 | `33.3%` | `>= 12.0` | **FAIL** | Tuân thủ tốt `$0.00` CC0 cục bộ và 0 lỗi console, nhưng cả 3 ảnh chụp đều kẹt **`FPS: 30`**, Draw Calls Shot 1 còn **`256`**, render pipeline mới dừng ở `WebGLRenderTarget` 8-bit đơn lẻ (chưa có kiến trúc multi-pass depth + half-res SSAO + mip-chain Bloom tối ưu 60 FPS). |
| **TỔNG ĐIỂM CHUẨN REISSAD BODYCAM (`strict_bodycam_score`)** | **42** | **100** | **`42.0%`** | **`>= 90%` & All Axes `>= 80%`** | **`REJECT`** | **Chưa đạt chuẩn phim thật Reissad *Bodycam*; cần nâng cấp toàn diện render pipeline WebGL2 ở Loop Playable 4.** |

### Bảng Định Vị So Với Trần Lý Thuyết WebGL2 Three.js r170 (`webgl2_ceiling_score: 54 / 100`)

| Trụ Cột Trần WebGL2 Three.js r170 (@ 50–60 FPS) | Điểm Loop 3 | Tối Đa | Tỷ Lệ (%) | Khoảng Trống WebGL2 Chưa Khai Thác & Đòn Bẩy Loop 4 |
| :--- | :---: | :---: | :---: | :--- |
| **1. HDR + Depth Screen-Space Optics** *(HalfFloat RT + DepthTexture → SSAO + 4-Mip Bloom/Halation + Near DOF + Height Mist)* | **4** | 28 | `14.3%` | **`-24 pts`:** Hiện mới dùng 1 pass LDR 8-bit (`RGBAFormat`, 0 `DepthTexture`). Bật đủ 4 pass này tạo bước nhảy lớn nhất toàn dự án! |
| **2. Interior/Exterior Contrast, Documentary Color & 14mm GoPro Lens** *(Dark 1P Silhouette, Crushed Blacks, Strong Barrel, Hood Vignette)* | **11** | 18 | `61.1%` | **`-7 pts`:** Súng 1P trong hầm tối bị trắng lóa do IBL rò; barrel `k1=0.117` & vignette `0.28` quá yếu; dark lift `+0.005` gây đục. |
| **3. Broken Organic Silhouettes & Battle Clutter** *(Jagged Trench Lip, Varied Shophouse Roofs, Overhead Wires, 300+ Rubble/Grass)* | **10** | 18 | `55.6%` | **`-8 pts`:** Đỉnh hào & nhà phố thẳng tắp như kẻ thước; mặt đường Hàng Đào & sàn hầm trống trơn thiếu gạch vỡ, rác chiến sự, cỏ dại. |
| **4. Organic Hunched Soldiers & Weathered 1P Weapon Craft** *(Sculpted Cloth Folds, Combat Posture, Grounding Shadow Discs, Worn Steel)* | **9** | 14 | `64.3%` | **`-5 pts`:** Lính gần mép ảnh lộ rõ hình trụ/cầu/hộp; Sten Mk II ống trụ quá trơn, thiếu vết xước dầu thép & bóng tiếp xúc dưới giày. |
| **5. Real PBR Scans, Dual-Theater Gameplay & 60 FPS Optimization** *(21 Poly Haven CC0 scans, 5 weapons, AI, static batching, `$0.00`)* | **20** | 22 | `90.9%` | **`-2 pts`:** Nền tảng PBR/gameplay/batching mạnh, chỉ trừ 2 điểm do capture đứng `FPS: 30`, Shot 1 `256` draws & còn UI/mã `[LOC_*]`. |
| **TỔNG SO VỚI TRẦN WEBGL2 (`webgl2_ceiling_score`)** | **54** | **100** | **`54.0%`** | **Còn dư `~46 pts` trần WebGL2 hoàn toàn chạm tới `>= 90/100` (và `~72–78/100` chuẩn Bodycam thật) trong Loop Playable 4!** |

---

## 3. Khám Nghiệm Từng Khác Biệt Thị Giác Cụ Thể (`final_step_20.png` vs 3 Ảnh Loop 3)

### Khác Biệt #1 — Thiếu Hoàn Toàn Screen-Space Ambient Occlusion (SSAO) & Khe Tối Tiếp Xúc
- **Trên *Bodycam* thật (`final_step_20.png`):** Hãy soi chân tường gặp sàn nhà trong Hero Shot A, góc trần nhà phía trên bên trái, gầm các dãy bàn học trong Hero Shot B, và khe giữa đống đồ vật đổ nát ở góc phòng: mọi giao tuyến 90° và điểm tiếp xúc mặt đất đều có **dải tối mềm mại, sâu thẳm (contact AO crevices)** neo chặt vật thể vào mặt sàn.
- **Trên 3 ảnh của ta (`final_step_99/85/91.png`):**
  - **Shot 1 (`final_step_99.png`):** Hộp đạn gỗ nằm bên trái ván cầu gỗ và đường chân vách đất sét tiếp xúc với sàn hào **không có bất kỳ vệt tối tiếp xúc nào** — cảm giác hộp gỗ đang “nằm hờ” lên bề mặt phẳng.
  - **Shot 2 (`final_step_85.png`):** Toàn bộ chân dãy nhà phố cổ gặp vỉa hè/đá cuội, gầm ban công tầng 2, chân chiến lũy bao cát bên trái và bánh xe gỗ bên phải **trắng sáng đồng đều tới tận mép tiếp xúc**, làm khối kiến trúc thiếu trọng lượng.
  - **Shot 3 (`final_step_91.png`):** Chân hai trụ gạch cửa Hầm Ngầm cắm xuống nền bê tông xám **không hề có bóng kẹt AO**, biến kiến trúc hầm dày đặc thành 2 khối hộp đặt lên mặt phẳng 3D sơ khai.
- **Nguyên nhân gốc trong mã nguồn:** [main.js](file:///d:/projects/game/docs/demo/main.js#L175-L179) tạo `THREE.WebGLRenderTarget` **không gắn `depthTexture`** (`new THREE.DepthTexture(w, h, THREE.UnsignedIntType)`), nên [shaders.js](file:///d:/projects/game/docs/demo/shaders.js) mù hoàn toàn về độ sâu hình học và không thể tính SSAO/HBAO.

### Khác Biệt #2 — Thiếu Optical Bloom & Doorway Halation Light-Wrap Tràn Qua Mép Gạch & Pháo Sáng
- **Trên *Bodycam* thật (`final_step_20.png`):** Soi kỹ khung cửa sổ bên trái Hero Shot A và hàng cửa sổ lớn Hero Shot B: luồng sáng ban ngày vượt ngưỡng HDR (`> 1.5` linear) **tràn quầng mềm 15–40 px phủ nhẹ (light-wrap / halation)** đè qua các song sắt và mép tường gạch tối, tạo ra cảm giác chói gắt của cảm biến CMOS thật.
- **Trên 3 ảnh của ta:**
  - **Shot 3 (`final_step_91.png` — Cú đối chiếu trực diện đau nhất!):** Cửa Hầm Ngầm nhìn thẳng ra bầu trời bình minh sáng trắng là khung hình *signature* y hệt Hero Shot B của Bodycam — nhưng đường ranh giữa hai trụ gạch cửa hầm và bầu trời sáng lại **cắt sắc lẻm đúng 1 pixel cứng đơ**, **0% bloom**, **0% light-wrap tràn mép gạch**, **0% sương chói quấn quanh khe cửa**! Tia đạn vạch đường màu cam trên bầu trời cũng chỉ là một **thanh trụ cam đặc cứng (`CylinderGeometry` + `MeshBasicMaterial`)** không có quầng sáng phát xạ.
  - **Shot 1 (`final_step_99.png`):** Pháo sáng dù trên bầu trời chỉ dùng 1 `Sprite` tròn cam vẽ sẵn (`flareHalo` tại [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2725-L2735)) nằm phía sau dây dù — ánh sáng không hề tràn bloom che mềm lên dây dù hay xà gỗ ngang đỉnh hào.
  - **Shot 2 (`final_step_85.png`):** Đống lửa giữa phố Hàng Đào và quả pháo sáng treo cạnh cột cờ không tạo quầng bloom thực trên nền trời hay làm lóa mép cột cờ tối đứng ngay phía trước.
- **Nguyên nhân gốc trong mã nguồn:** `rt` tại [main.js](file:///d:/projects/game/docs/demo/main.js#L175-L179) dùng định dạng **8-bit LDR (`RGBAFormat`, mặc định `UnsignedByteType`)** nên mọi giá trị ánh sáng lớn hơn `1.0` đều bị cắt cụt (clamped) ngay khi render xong scene 3D — không thể có mip-chain HDR Bloom hay Halation nếu không đổi sang `THREE.HalfFloatType`!

### Khác Biệt #3 — Thiếu Depth-Based Foreground Bokeh (DOF) & Sương Mù Bám Đất (Atmospheric Ground Mist)
- **Trên *Bodycam* thật (`final_step_20.png`):**
  - Nhìn vào bàn tay đeo găng và cổ tay áo ở góc dưới phải Hero Shot A và góc dưới trái/báng súng Hero Shot B: phần vật thể sát ống kính (`0.15 – 0.50 m`) **nhòe mềm tự nhiên theo quang học ống kính tiêu cự cố định f/2.2**, tách lớp tiền cảnh 1P ra khỏi không gian chiến đấu phía trước!
  - Không khí trong phòng có lớp bụi mịn và sương nắng lơ lửng tạo chiều sâu không gian.
- **Trên 3 ảnh của ta (`final_step_99/85/91.png`):**
  - Tay áo, ngón tay, tay kéo khóa nòng Mosin M44 (Shot 1 & Shot 3) và thân ống súng Sten Mk II (Shot 2) **sắc nét tuyệt đối y như phần hậu cảnh cách 40 mét** — đặc trưng “camera lỗ kim CG” phá hủy cảm giác ống kính thật.
  - Sương mù hiện tại chỉ dùng `THREE.FogExp2` đồng nhất theo khoảng cách ([main.js](file:///d:/projects/game/docs/demo/main.js#L170)) — **không có sương mù bám tầng thấp (world-space height fog)** cuộn là là trên ván hào ướt (Shot 1), mặt đường đá cuội lạnh mùa đông 1946 (Shot 2), hay tràn qua miệng hố pháo bình minh Đồi A1 (Shot 3).
  - Các vệt mưa ở Shot 1 & Shot 2 là các đoạn thẳng mảnh `THREE.LineSegments` đồng đều ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2932-L2962)) trông như vết xước màn hình nhẹ thay vì màn mưa ẩm hòa quyện sương mù.

### Khác Biệt #4 — Mép Tường/Hào/Nhà Phố Thẳng Như Kẻ Thước + Sàn Trống Trơn Thiếu Gạch Vỡ, Rác Chiến Trận & Cỏ Dại
- **Trên *Bodycam* thật (`final_step_20.png`):** Không có một mặt sàn hay bờ tường nào phẳng sạch! Sàn nhà trong Hero Shot A & B phủ kín **gạch vữa rơi, giấy tờ vương vãi, mảnh gỗ gãy, đồ đạc nghiêng đổ, mảng sơn bong không đều và đường chân tường loang lổ ẩm mốc**.
- **Trên 3 ảnh của ta:**
  - **Shot 1 (`final_step_99.png`):** Hai đỉnh vách chiến hào cắt chéo lên bầu trời đêm thành **hai đường thẳng tắp như cắt bằng dao laser**! Lý do trực tiếp: `createOrganicTrenchWallGeometry` tại [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L442-L445) chỉ nhấp nhô đỉnh tường `±0.058 m` (`5.8 cm`) — quá nhỏ để thấy bằng mắt ở FOV 92°! Thiếu hoàn toàn cục đất sạt, búi cỏ ướt/dương xỉ rủ xuống mép hào, rễ cây lòi ra khỏi thành đất, bao cát rách xệ xuống bờ hào và đất đá vương trên ván gỗ.
  - **Shot 2 (`final_step_85.png` — Phơi bày rõ nhất sự “thẳng tắp & trống trơn”):** Hai dãy nhà phố cổ Hàng Đào chạy dọc hai bên phố là **hai khối chữ nhật thẳng đuột đồng cao đúng `5.48 m`** ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2514-L2521)), với dải ban công phẳng lì chạy suốt chiều dài phố như hành lang game năm 2004! Không có chênh lệch cao độ giữa các căn *nhà ống*, không có mái ngói sứt mẻ, không có cửa chớp gãy bản lề treo lệch, không có dây điện/điện tín võng ngang phố, và **toàn bộ mặt đường đá cuội giữa hai chiến lũy sạch bóng như vừa quét dọn** — 0 viên gạch vỡ, 0 mảnh gỗ bàn ghế đập ra làm chướng ngại vật, 0 vỏ đạn, 0 giấy truyền đơn/rác phố cổ!
  - **Shot 3 (`final_step_91.png`):** Hai trụ gạch cửa Hầm Ngầm là hai hình hộp vuông góc 90° sắc cạnh hoàn hảo (0 viên gạch mẻ góc, 0 thanh đà gỗ gãy, 0 đống gạch vụn sau vụ nổ 960 kg TNT đổ tràn dưới chân cửa hầm); nền bê tông hầm & lối ra ngoài phẳng trơ không một mảnh vỡ hay bụi cỏ cháy; bức tường bao cát phía trước xếp ngay ngắn thành hàng màu xám than lộ khe hở ánh sáng lọt giữa các lớp bao.

### Khác Biệt #5 — Hình Khối Lính Kiểu Ống Trụ/Hình Cầu Thay Vì Dáng Lính Khom Người Nếp Vải Hữu Cơ
- **Trên *Bodycam* thật (`final_step_20.png`):** Mọi hình thể người đều nặng trĩu trọng lực, vai xuôi, vải áo nhăn gấp bất đối xứng, dáng chiến đấu khom thấp tự nhiên.
- **Trên 3 ảnh của ta (`final_step_99.png` & `final_step_85.png`):**
  - **Shot 2 (`final_step_85.png` — Cận cảnh ở mép phải & mép trái):** Chiến sĩ Tự Vệ bên phải đứng ngay rìa khung hình lộ nguyên hình cấu trúc **đầu hình cầu bóng nhẵn (`SphereGeometry(0.108)`) đặt trên cổ ống trụ, cánh tay ống trụ gập góc hình học cứng, ba-lô hình viên thuốc và dải vải trắng gấp chữ L cứng nhắc (`BoxGeometry`)**! Nhìn ở cự ly 2–3 m lập tức lộ là mô hình ghép primitive từ code ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L546-L730)).
  - **Shot 1 (`final_step_99.png`):** Dân Công Hỏa Tuyến đứng ngay trước mặt có **hai ống chân trụ cứng thẳng**, thân trên đứng thẳng thiếu độ khom gồng gánh nặng, thúng gánh nổi ngang hông thiếu dây quang mềm; chiến sĩ phía trước trông như hình nhân gỗ sáng đều không có bóng tiếp xúc dưới bàn chân.

### Khác Biệt #6 — Khoa Học Màu Sắc, Mất Tương Phản Silhouette 1P & Độ Cong Thấu Kính Quá Yếu
- **Tương phản Silhouette tay & súng 1P bị phá vỡ hoàn toàn ở Shot 3 (`final_step_91.png`):**
  - Trong `final_step_20.png` (Hero Shot A & B), tay và súng của người chơi là **mảng tối silhouette cực sâu (`L ~ 0.04–0.14`)**, chỉ bắt ánh viền sắc lạnh từ cửa sổ sáng — đây là chi tiết tâm lý thị giác quan trọng nhất tạo cảm giác camera gắn trên áo giáp chiến đấu!
  - Ngược lại, trong **Shot 3 (`final_step_91.png`)**, khẩu **Mosin-Nagant M44 lại sáng trắng bạc lóa mắt (`RGB ~205–220`)** dù người chơi đang đứng trong Hầm Ngầm tối đen!
  - **Nguyên nhân gốc đã truy vết tận dòng code:** Tại [main.js](file:///d:/projects/game/docs/demo/main.js#L2950-L2955), khi vào Hồi 4, hàm `applyHillA1DawnLighting(1.0)` ([main.js](file:///d:/projects/game/docs/demo/main.js#L1646-L1698)) vẫn giữ `hemiLight.intensity = 1.35`, `mainDirLight.intensity = 2.4`, và gắn toàn cục `scene.environment = mats.envDawn` (`environmentIntensity = 1.0`) bất kể `zoneType === 'dark_interior'`! Cộng thêm `weaponFillLight` ([main.js](file:///d:/projects/game/docs/demo/main.js#L227)) chiếu thẳng vào súng 1P! Kết quả là khẩu súng nhận 100% ánh sáng bầu trời bình minh xuyên qua trần bê tông dày 2 mét!
- **Độ cong thấu kính GoPro & Viền tối 4 góc quá nhát tay:**
  - Trong `final_step_20.png`, các cột dọc khung cửa và cạnh tường gần rìa ảnh **uốn cong rõ rệt theo thấu kính góc siêu rộng 12–14 mm**, và cả 4 góc bị bao bởi **vành tối tròn-oval sâu đậm của ngàm ống kính Bodycam**.
  - Trong [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L99-L100) & [main.js](file:///d:/projects/game/docs/demo/main.js#L30), `k1 = 0.18 * 0.65 = 0.117`, `k2 = 0.04 * 0.65 = 0.026` — gần như **phẳng hoàn toàn** (nhìn 2 trụ gạch cửa hầm thẳng đứng ở Shot 3 và cột cờ thẳng tắp ở Shot 2 là thấy rõ!). Đồng thời `uVignetteStrength = 0.28` ([shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L19)) quá mờ nhạt so với viền tối dày đậm của Bodycam.
- **Khoa học màu sắc chưa đủ lì & bị nâng đáy đen đục:**
  - Dòng [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L155) cộng cố định `+ vec3(0.004, 0.005, 0.0065)` trước khi chuyển `linearToSRGB` → biến toàn bộ vùng đen tuyệt đối thành **xám xanh đục (`~18/255`)**, làm mất chiều sâu đen tuyền đặc trưng của *Bodycam*.
  - Dòng [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L163) giữ bão hòa màu tới **`0.91`** thay vì tông phim tư liệu khử bão hòa gai góc (`0.72–0.78`) với vùng tối trung tính-lạnh sâu và highlight hơi ngà ấm.

### Các Lỗi Hiện Trường Phụ Bị Phơi Bày Thêm Trên 3 Ảnh Chụp
1. **Cột cờ cắm chắn ngay chính giữa tầm mắt ở Shot 2 (`final_step_85.png`):** Cột cờ tại `x = 13.9, z = -28.8` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2600)) chẻ đôi khung hình theo chiều dọc ngay sát mặt người chơi, còn quả pháo sáng treo ngay cạnh đỉnh cột khiến thoạt nhìn tưởng cột đèn đường! Cần dịch cột cờ sang bên chiến lũy phải (`z = -24.8` hoặc `z = -32.8`) để mở thoáng trung tâm phố Hàng Đào.
2. **Thẻ nội bộ `[LOC_*]` vẫn còn trên ảnh Shot 2 & Shot 3:** Ảnh [final_step_99.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_99.png) (Shot 1) đã hiển thị sạch `DÂN CÔNG HỎA TUYẾN`, nhưng [final_step_85.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_85.png) vẫn in `BARRICADE LOOKOUT (HN46-ALLY) · [LOC_VI_HN46_02]` và [final_step_91.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_91.png) vẫn in `SQUAD ALLY · [LOC_VI_TAC_15]` — phải chụp lại đồng bộ sau khi hoàn tất Loop 4 ở chế độ Clean Showcase / Zero-HUD!
3. **Hiệu năng capture `FPS: 30` & UI web-app chrome:** Thanh Top Bar bóng loáng và các khung HUD góc màn hình vẫn xuất hiện trong ảnh chụp showcase, phá vỡ ảo giác footage Bodycam nguyên bản.

---

## 4. Lộ Trình Nâng Cấp Bắt Buộc Cho Loop Playable 4 (File-Pinned Remediation Tasks — Đạt Trần WebGL2 `>= 90/100`)

Mọi hạng mục dưới đây **100% khả thi trong Three.js r170 WebGL2 ở 50–60 FPS, `<= 220 Draw Calls`, `$0.00` chi phí**:

### Task 1 — `fps-gameplay-programmer` + `photoreal-tech-artist`: Nâng Cấp Pipeline Lên `HalfFloatType` HDR + `DepthTexture` + Half-Res SSAO + 4-Mip Dual-Kawase Bloom/Halation
- **Tệp mục tiêu:** [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L175-L186, L3265-L3277) và [docs/demo/shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L9-L204)
- **Thực thi chính xác:**
  1. Đổi `rt` chính sang `THREE.HalfFloatType` kèm `rt.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType)` (`minFilter = magFilter = THREE.NearestFilter`).
  2. Thêm **Pass 2 (Half-Res SSAO + Bilateral Blur)** dùng 2 `WebGLRenderTarget(w/2, h/2)`: tái tạo `viewPos` từ `tDepth` & `uInvProjection`, ước lượng `viewNormal = normalize(cross(dFdx(viewPos), dFdy(viewPos)))`, lấy mẫu 8 điểm xoay theo nhiễu xanh (interleaved gradient noise) trong bán kính `0.55 m` (`bias = 0.025 m`, `power = 2.1`) + 1 pass lọc song phương (depth-aware bilateral blur 5-tap) → nhấn sâu mọi khe tiếp xúc tường/sàn/hộp đạn/bao cát/chân lính!
  3. Thêm **Pass 3 (4-Mip Dual-Kawase HDR Bloom + Doorway Halation Light-Wrap)**: tách ngưỡng sáng mềm (`knee = 0.35`, `threshold = 1.05`) trên `rt.texture` HDR (nâng độ sáng `skyDomeDawnMat` lên HDR `1.85` trên vùng trời bình minh, lõi pháo sáng `3.2`, lửa cháy `2.4`, đạn vạch đường `2.8` bằng `toneMapped: false` + màu vượt 1.0!), lọc xuống 4 mip (`1/2 → 1/4 → 1/8 → 1/16`) và lọc ngược Dual-Kawase lên → cộng vào ảnh cuối với cường độ halation ấm-lạnh tràn mềm **20–36 px** đè lên mép gạch cửa Hầm Ngầm Shot 3, dây dù pháo sáng Shot 1 và cột cờ/đống lửa Shot 2!

### Task 2 — `photoreal-tech-artist`: Thêm Depth-Based Foreground Bokeh (Near DOF), World-Height Ground Mist, Khoa Học Màu Tài Liệu & Thấu Kính GoPro Đích Thực
- **Tệp mục tiêu:** [docs/demo/shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L80-L199) và [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L28-L36, L3255-L3264)
- **Thực thi chính xác:**
  1. **Foreground Optical Bokeh (Near-Field DOF):** Từ `linearDepth` của `tDepth`, tính `nearCoc = smoothstep(0.68, 0.16, linearDepth) * (1.0 - uAdsAlpha * 0.85)`; thực hiện 8-tap Poisson disc bokeh bán kính tối đa `4.5 px` trên riêng phần tiền cảnh sát ống kính (tay áo, cổ tay, sau khóa nòng 1P) trong khi giữ vùng chiến đấu `1.0 – 50 m` và thước ngắm sắt nét căng!
  2. **World-Space Height Ground Mist:** Từ `viewPos` và `uCameraMatrixWorld`, tái tạo `worldPos.y`; cộng sương mù bám đất hàm mũ `mist = (1.0 - exp(-dist * uMistDensity)) * exp(-max(worldPos.y - uMistBaseY, 0.0) * uMistFalloff)` (cuộn thấp `0.0 – 1.8 m` trong chiến hào ướt Shot 1, mặt đường đá cuội 1946 Shot 2, và thung lũng bình minh Hồi 4 Shot 3).
  3. **Khắc phục Khoa Học Màu & Thấu Kính GoPro 14mm:**
     - Xóa bỏ hằng số nâng đáy đục `+ vec3(0.004, 0.005, 0.0065)` ở dòng 155; áp dụng S-curve toe nhẹ cho vùng tối giữ đen sâu như `final_step_20.png`.
     - Hạ độ bão hòa phim tư liệu từ `0.91` xuống **`0.76`** (`mutedWet = mix(vec3(docLuma), color, 0.76)`) với tông shadow lạnh trầm trung tính và highlight halated.
     - Tăng độ cong Brown-Conrady mặc định (`fisheyeStrength = 0.78`, `k1 = 0.32 * S`, `k2 = 0.075 * S`) và **Physical Lens-Hood Oval Vignette** (`uVignetteStrength = 0.62`, góc bo mềm `smoothstep(0.52, 1.18, length(centered * vec2(0.86, 1.06)))`) — vẫn giữ nguyên slider Comfort `0.0 .. 1.0` cho người nhạy cảm!

### Task 3 — `fps-gameplay-programmer` + `photoreal-tech-artist`: Khôi Phục Tương Phản Silhouette 1P Tối Sâu Trong Hầm Ngầm & Nội Thất (Sửa Triệt Để Lỗi Súng Trắng Xóa Ở Shot 3!)
- **Tệp mục tiêu:** [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L227, L1646-L1698, L2949-L2961) và [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L845-L886, L940-L974)
- **Thực thi chính xác:**
  1. Theo dõi hệ số làm mượt `player.interiorFactor` (`0.0` ngoài trời → `1.0` khi `zoneType === 'dark_interior'` hoặc `bunker`/`interior`).
  2. Khi đứng trong `dark_interior` (như cửa Hầm Ngầm Shot 3): **hạ `hemiLight.intensity` từ `1.35 → 0.18`**, **hạ `scene.environmentIntensity` từ `1.0 → 0.10`** (Three.js r170 hỗ trợ trực tiếp `scene.environmentIntensity`!), **tắt hẳn `weaponFillLight.intensity` về `0.04`** (ngoài trời tối đa `0.14` để không bao giờ đánh đèn giả vào súng 1P!), và giữ một đèn rim ngược hướng mảnh từ phía cửa sáng `dawnExitFlood` để viền kim loại nòng súng Mosin bắt ánh sáng cửa hầm trong khi thân súng & tay áo chìm vào **silhouette tối sâu đúng chuẩn `final_step_20.png`!**
  3. Tinh chỉnh `gunWalnut` (`color: 0x6b3b22`, `clearcoat: 0.08`, `envMapIntensity: 0.25`) và `gunSteel` (`color: 0x262c32`, `roughness: 0.42`, `envMapIntensity: 0.55`, bổ sung micro-wear bump/roughness map từ canvas) để Mosin M44 và Sten Mk II mang chất thép dầu cũ mòn chiến trận thay vì nhựa/bạc bóng.
  4. Nâng màu `sandbagMat` lên tông vải bố bùn đỏ ấm (`0xa48968`) và đẩy nhẹ mật độ xếp chồng giảm khe hở ánh sáng giữa các hàng bao cát ngoài cửa hầm Shot 3.

### Task 4 — `battlefield-level-designer` + `photoreal-tech-artist`: Phá Bỏ Toàn Bộ Đường Thẳng Kẻ Thước & Rải 300+ Micro-Clutter Chiến Trận (`<= 4` Instanced Draw Calls!)
- **Tệp mục tiêu:** [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L425-L456, L2400-L2670)
- **Thực thi chính xác:**
  1. **Phá mép trên chiến hào (Shot 1):** Nâng biên độ nhấp nhô đỉnh hào trong `createOrganicTrenchWallGeometry` từ `±0.058 m` lên **`±0.24 – 0.36 m`** đa quãng tám kèm độ loe đất sạt ngẫu nhiên; rải **120+ cụm cỏ dại/dương xỉ ướt & rễ cây** (`InstancedMesh` crossed alpha cards) + **80+ cục đất sét sạt & bao cát rách xô lệch** dọc toàn bộ mép trên hào (bỏ vùng cấm gần spawn để phá đường thẳng cắt trời ngay trước mắt!).
  2. **Phá kiến trúc hộp thẳng phố cổ Hàng Đào (Shot 2):** Biến thiên chiều cao tường mặt tiền & đỉnh mái ngói từng gian *nhà ống* rộng `4.5 – 5.5 m` lệch nhau `±0.35 – 0.65 m`; nghiêng lệch/bẻ gãy 30% cánh cửa chớp gỗ; treo **6–8 đường dây điện/điện tín võng ngang phố** (`CatmullRomCurve3` → `TubeGeometry` gộp 1 mesh); thêm mái hiên tôn/bạt rách & biển hiệu gỗ phố cổ 1946 phai màu; **dịch cột cờ đỏ khỏi tâm đường (`z: -28.8 → -24.6`)** để không chẻ đôi khung hình Shot 2.
  3. **Rải Rác Chiến Trận & Gạch Vỡ Lên Mọi Mặt Sàn (Cả 3 Shot — chỉ tốn 3 `InstancedMesh` Draw Calls!):**
     - `rubbleChunkInst`: 180 mảnh gạch vỡ, mảng vữa đổ, cục đất nổ vây chân tường phố cổ, chân chiến lũy, sàn Hầm Ngầm Shot 3 và chân tường bao cát ngoài trời.
     - `splinterPlankInst`: 90 mảnh gỗ ván gãy, đồ gỗ vỡ, lá khô/giấy vụn rải dọc mặt đường đá cuội Hàng Đào & sàn hầm.
     - **Bổ sung vòm gạch sứt mẻ + thanh đà gỗ gãy + đống gạch sập hai bên chân cửa Hầm Ngầm Shot 3** để phá đường thẳng 90° của 2 trụ gạch!

### Task 5 — `photoreal-tech-artist` + `fps-gameplay-programmer`: Thay Thế Hình Nhân Trụ/Cầu Bằng Dáng Lính Khom Người Nếp Vải Hữu Cơ & Bóng Tiếp Xúc Dưới Chân
- **Tệp mục tiêu:** [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L546-L730) và [docs/demo/aiCombat.js](file:///d:/projects/game/docs/demo/aiCombat.js)
- **Thực thi chính xác:**
  1. **Tái điêu khắc `createArticulatedSoldier`:**
     - Thay thân `CapsuleGeometry` + `CylinderGeometry` bằng **hình khối áo quân phục điêu khắc (`LatheGeometry` biến dạng bất đối xứng theo nếp vải nhăn, cầu vai rộng xuôi tự nhiên, vạt áo xòe có đai thắt lưng ép nếp, cổ áo bẻ & khăn quàng cổ che trụ cổ)**!
     - Thay chân tay ống trụ trơn bằng quần rộng gấp nếp đùi/đầu gối và xà cạp bó ống chân (puttees) vát thuôn thật.
     - **Tư thế chiến đấu khom trọng tâm mặc định (`torso.rotation.x = 0.18–0.28`, đầu hơi rụt vai, đầu gối chùng lệch trọng tâm, súng kẹp sát ngực/vai)** cho toàn bộ lính đứng/bắn/gánh đạn (xóa tư thế hình nhân thẳng đơ!).
     - Che giảm độ bóng tròn của đầu bằng **vành mũ sụp sâu che mắt + bóng tối hốc mắt/dưới vành mũ + đường xương hàm vát** thay cho khối cầu tròn đều; làm mềm dải vải trắng đánh đêm bám uốn theo mặt ba-lô (bỏ 3 khối hộp cứng `BoxGeometry`!).
     - Thêm **1 đĩa bóng tiếp xúc mềm (`contactShadowDisc`)** bám sát mặt đất dưới giày mỗi chiến sĩ để triệt tiêu cảm giác lơ lửng ngay cả khi tắt bóng đổ chi tiết.

### Task 6 — `project54-cloud-producer` + `fps-gameplay-programmer`: Khóa 50–60 FPS, Tắt Rain Trong Dawn/Hầm, Thêm Chế Độ Clean Documentary Capture & Chụp Lại Đồng Bộ
- **Tệp mục tiêu:** [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L3142-L3154, L3265-L3282) và [docs/demo/styles.css](file:///d:/projects/game/docs/demo/styles.css#L241-L242)
- **Thực thi chính xác:**
  1. Tắt `rainLines.visible = false` và bỏ vòng lặp CPU cập nhật mưa khi `zoneType === 'dark_interior'` hoặc Hồi 4 Bình Minh.
  2. Gỡ `backdrop-filter: blur(5px)` trên `.showcase-bar` và hỗ trợ phím/URL `?clean=1` ẩn toàn bộ thanh Top Bar, hộp vũ khí và telemetry góc màn hình khi chụp ảnh đối chiếu 1:1 với *Bodycam* (giữ phụ đề tiếng Việt sạch `0` mã `[LOC_*]` nếu bật).
  3. Đổi `tracerMatEnemy`/`tracerMatPlayer` sang màu HDR phát xạ (`color.setRGB(3.5, 1.35, 0.35)`) kèm đầu nhọn thuôn dài để đi qua HDR Bloom tạo vệt đạn rực sáng như thật thay vì thanh nhựa cam đặc ở Shot 3.

---

## 5. Kết Luận Cổng VETO Độc Lập (Loop Playable 4 Benchmark Gap)

| Trục Đánh Giá (Strict Reissad *Bodycam* Zero-Curve Scale) | Điểm Đạt | Điểm Tối Đa | Tỷ Lệ (%) | Trạng Thái |
| :--- | :---: | :---: | :---: | :---: |
| **Axis 1 — Bodycam UE5.5 Tech Parity (Optics, SSAO, Bloom, DOF, Mist)** | **7** | 25 | `28.0%` | **REJECT** (`< 80%`) |
| **Axis 2 — Photogrammetry & Visual Fidelity (Silhouettes, Clutter, Soldiers)** | **7** | 25 | `28.0%` | **REJECT** (`< 80%`) |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | **14** | 20 | `70.0%` | **REJECT** (`< 80%`) |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | **9** | 15 | `60.0%` | **REJECT** (`< 80%`) |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | **5** | 15 | `33.3%` | **REJECT** (`< 80%`) |
| **TOTAL (`strict_bodycam_score` vs `reissad.com/bodycam`)** | **42** | **100** | **`42.0%`** | **`REJECT`** |

- **`strict_bodycam_score`: `42 / 100`** *(so trực diện 1:1 với Reissad Studio UE5.5 *Bodycam* `final_step_20.png`, không cong thang điểm)*
- **`webgl2_ceiling_score`: `54 / 100`** *(so với trần lý thuyết tối đa của Three.js r170 WebGL2 ở 50–60 FPS)*

# **`REALISM_VERDICT: REJECT`**

*Loop Playable 3 chỉ đạt chuẩn tương đối cho giai đoạn sơ khai, **KHÔNG ĐẠT** khi đối chiếu trực diện với *Bodycam* thật (`42/100`) và mới chỉ khai thác **`54/100`** năng lực thực sự của WebGL2 Three.js r170. Yêu cầu triển khai ngay **6 nhóm nâng cấp cốt lõi** (HDR `HalfFloatType` + `DepthTexture` → SSAO + 4-Mip Bloom/Halation Light-Wrap + Near-Field Bokeh DOF + Height Ground Mist + Dark-Interior 1P Silhouette IBL Fix + Jagged Silhouettes & 300+ Instanced Rubble/Grass/Wires + Hunched Cloth-Creased Soldiers + Strong GoPro Lens/Hood Vignette) trong **Loop Playable 4**, sau đó chụp lại đồng bộ 3 ảnh Chrome sạch `[LOC_*]` để thẩm định lại.*
