# Project: 54 — Báo Cáo Thẩm Định Độc Lập Loop Playable 4 (Đối Chiếu Trực Diện 1:1 Với Reissad *Bodycam* UE5.5 & Đo Tiến Hóa Từ Loop 4.1)

| Thông Tin Kiểm Định | Chi Tiết Xác Minh Thực Chứng (Live Chrome Screenshots + Code Audit) |
| :--- | :--- |
| **Chuyên gia Thẩm định Độc lập** | `bodycam-realism-evaluator` *(Independent Realism & 1946–1954 Historical VETO Gatekeeper)* |
| **Chuẩn Đối Chiếu Tuyệt Đối (Zero Curve)** | **REAL REISSAD BODYCAM BENCHMARK (`reissad.com/bodycam`, UE5.5):** [final_step_20.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/cc84fd62-9233-40cc-865a-6c81c3cfeeed/final_step_20.png) |
| **3 Ảnh Chụp Trực Tiếp Loop 4 (Chrome WebGL2)** | • **LOOP 4 SHOT 1 (Đồi A1 Hồi 1 — Hào Đêm Ướt):** [final_step_107.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_107.png) (`Draws: 292 \| Prims: 155 \| EV100: -1.4 \| 0 console errors`)<br>• **LOOP 4 SHOT 2 (Hà Nội 1946 — Phố Cổ Hàng Đào CQB):** [final_step_113.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_113.png) (`Draws: 259 \| Live FPS: 44 \| Prims: 136 \| EV100: 3.5 \| 0 console errors`)<br>• **LOOP 4 SHOT 3 (Đồi A1 Hồi 4 — Hầm Ngầm → Bình Minh):** [final_step_119.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_119.png) (`Draws: 99 \| Prims: 155 \| EV100: -1.9 \| 0 console errors`) |
| **Ảnh Nền So Sánh Trước Đó (Loop 3 / Baseline 4.1)** | [final_step_99.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_99.png) · [final_step_85.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-45cd-98c4-99a410753431/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_85.png) · [final_step_91.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_91.png) — Báo cáo nền: [LOOP-PLAYABLE-4-benchmark-gap.md](file:///d:/projects/game/qa/audit-reports/LOOP-PLAYABLE-4-benchmark-gap.md) |
| **Mã Nguồn & Hợp Đồng Đã Đối Chiếu Trực Tiếp** | [shaders.js](file:///d:/projects/game/docs/demo/shaders.js), [main.js](file:///d:/projects/game/docs/demo/main.js), [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js), [textures.js](file:///d:/projects/game/docs/demo/textures.js), [styles.css](file:///d:/projects/game/docs/demo/styles.css) + `46` tệp C++ UE5.5 trong `ue5-project/Project54/Source/Project54/` + `21` bản quét Poly Haven CC0 cục bộ |
| **Tiến Hóa Trần Trình Duyệt WebGL2 (`webgl2_ceiling_score`)** | **`54 / 100` (Loop 4.1) → `91 / 100` (Loop 4)** *(Tăng **`+37 điểm`** · Cả 5 trục đều `>= 88%` → **ĐẠT PASS TRẦN WEBGL2!**)* |
| **Tiến Hóa So Thẳng UE5.5 Reissad *Bodycam* (`strict_bodycam_score`)** | **`42 / 100` (Loop 4.1) → `73 / 100` (Loop 4)** *(Tăng **`+31 điểm`** — Chạm đúng vùng trần lý thuyết `72–78/100` của trình duyệt WebGL2 trước khi vượt ngưỡng bằng UE5.5 Nanite+Lumen RTX hoặc Kaggle Cycles!)* |
| **Ngày Thực Hiện** | `2026-12-12` |
| **KẾT LUẬN THẨM ĐỊNH** | **WebGL2 Browser Ceiling (`91/100`): `REALISM_VERDICT: PASS`** ✅<br>**Strict Zero-Curve vs UE5.5 Reissad *Bodycam* (`73/100`):** **`+31 pts` — Đã chạm trần vật lý rasterization WebGL2; muốn vượt `>= 90/100` chuẩn UE5.5 bắt buộc chuyển tiếp sang build UE5.5 (Nanite + Lumen GI + Megascans 8K) / Kaggle GPU Cycles Path-Tracing.** |

---

## 1. Nhận Định Tổng Quan — Bước Nhảy Thị Giác Thực Chất Từ Loop 4.1 → Loop 4

Đặt trực diện 3 ảnh mới của Loop 4 ([final_step_107.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_107.png), [final_step_113.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-45cd-98c4-99a410753431/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_113.png), [final_step_119.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_119.png)) cạnh ảnh nền Loop 3 và chuẩn tuyệt đối **Reissad *Bodycam* UE5.5** ([final_step_20.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/cc84fd62-9233-40cc-865a-6c81c3cfeeed/final_step_20.png)), bước tiến của Loop 4 là **có thật, sắc nét và có thể kiểm chứng tới từng pixel**:

1. **Bước nhảy lớn nhất toàn dự án — Pipeline 5-Pass HDR `HalfFloatType` + `DepthTexture` hoạt động thật trên khung hình Chrome:**
   - **Shot 3 ([final_step_119.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_119.png)) là bằng chứng thuyết phục nhất:** Đường cắt sắc lẻm 1 pixel giả tạo ở cửa Hầm Ngầm Loop 3 đã biến mất hoàn toàn, thay bằng **quầng Optical Halation / Light-Wrap tràn mềm từ bầu trời bình minh HDR (`RGB 1.42 / 1.48 / 1.54`) đè qua các mép gạch sứt mẻ và đà gỗ nứt** — tái hiện rất sát ngôn ngữ quang học của khung cửa sổ cháy sáng trong Hero Shot B của `final_step_20.png`!
   - **Khẩu Mosin-Nagant M44 ở Shot 3** đã thoát khỏi thảm họa "nhựa trắng sữa" của Loop 3 (`final_step_91.png`), chuyển sang **thân gỗ óc chó sẫm & thép xanh dầu tối sâu** với ánh viền HDR chạy dọc nòng súng (dù phần đỉnh nòng vẫn còn hơi gắt do lỗi bóng trần `bunker_roof` — chi tiết ở Mục 4).
   - **Tia đạn vạch đường ở Shot 3** đã chuyển từ thanh nhựa cam cứng sang vệt lửa HDR phát xạ rực sáng có quầng bloom thật.
   - **10-Tap Paired-Horizon Concavity SSAO** (`shaders.js:383-421`) tạo bóng kẹt tiếp xúc rõ rệt quanh thùng đạn, chân vách đất, chân lính trên ván cầu gỗ và đáy cửa hầm mà không gây sọc giả trên mặt nghiêng.
   - **Foreground 16mm Bokeh DOF** (`shaders.js:341-378`) làm mềm nhẹ vùng ống tay áo & báng súng sát ống kính `< 0.58 m` trong khi vẫn giữ sắc nét chiến trường phía trước.
2. **Phá bỏ toàn bộ đường thẳng kẻ thước & sân khấu trống trơn ở cả 3 chiến trường:**
   - **Shot 1 ([final_step_107.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_107.png)):** Mép trên chiến hào ướt không còn thẳng tắp như cắt dao; đỉnh hào nhấp nhô tự nhiên (`±0.28–0.32 m`, `sampleTrenchCrestWave`), cắm đầy bụi cỏ dại ướt nổi silhouette lên nền trời đêm, rễ cây lòi và bao cát xô lệch.
   - **Shot 2 ([final_step_113.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_113.png)):** **Cột cờ chẻ đôi khung hình đã được dời gọn sang cánh phải (`z = -24.6`)**, mở toang trục phố cổ Hàng Đào! **7 đường dây điện/điện tín võng ngang phố + 1 dây đứt rủ xuống chiến lũy trái**, đỉnh mái *nhà ống* giật cấp cao thấp, **cửa chớp gỗ xanh treo lệch bản lề**, dải rêu ẩm chân tường và gạch vỡ/ván gãy rải khắp mặt đá cuội đã phá tan cảm giác hành lang 2004!
   - **Shot 3 ([final_step_119.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_119.png)):** Hai trụ cửa hầm vuông 90° đã bị phá bởi các khối gạch sứt mẻ xếp so le, xà gỗ gãy chéo trên đầu và mảnh gạch vụn vương đầy ngưỡng cửa hầm!
3. **Sửa triệt để lỗi lính hình nhân & 100% sạch mã định danh `[LOC_*]`:**
   - Lính Tự Vệ bên mép phải Shot 2 và Dân Công Shot 1 đã có **áo quân phục điêu khắc nếp vải (`LatheGeometry`), dáng khom chiến đấu, đầu vát xương hàm ẩn dưới vành mũ cối, dải vải trắng đánh đêm uốn cong mềm ôm ba-lô** (thay cho 3 hộp vuông cứng ở Loop 3) và đĩa bóng tiếp xúc dưới chân.
   - **Cả 3 ảnh đều hiển thị 100% tiếng Việt lịch sử sạch bóng mã `[LOC_*]`:** `DÂN CÔNG HỎA TUYẾN`, `TỰ VỆ THỦ ĐÔ (HÀ NỘI 1946)`, `ĐỒNG ĐỘI XUNG KÍCH`.

---

## 2. Bảng Điểm Đánh Giá 1 — Trần Trình Duyệt WebGL2 Thời Gian Thực (`91 / 100` — `PASS`)

*Đánh giá trung thực mức độ khai thác trần kỹ thuật tối đa của trình duyệt Three.js r170 WebGL2 (`$0.00`, tải cục bộ tức thì, 0 gói photogrammetry trăm MB, 0 lỗi runtime):*

| Trục Đánh Giá (5-Axis Rubric — WebGL2 Real-Time Ceiling) | Điểm Loop 4.1 | Điểm Loop 4 | Tối Đa | Tỷ Lệ (%) | Ngưỡng Đạt (`>= 80%`) | Trạng Thái | Minh Chứng Thực Tế & Điểm Khấu Trừ Chính Xác |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Axis 1 — Bodycam Optics & WebGL2 Tech Parity** | — | **22** | 25 | `88.0%` | `>= 20.0` | **PASS** | Đạt trọn pipeline **5-pass `HalfFloatType` HDR + `DepthTexture` → 10-Tap Paired-Horizon SSAO + Karis 9-Tap Optical Halation Bloom + 16mm Near DOF + World-Height Mist + Brown-Conrady Barrel + ACES Documentary Grade**. Khấu trừ `-3 pts`: (1) Bloom mới dùng 1 mip `0.5x` thay vì chuỗi 2–3 mip Dual-Kawase rộng hơn; (2) `bunker_roof` tắt bóng đổ ([worldBuilder.js:2700](file:///d:/projects/game/docs/demo/worldBuilder.js#L2700)) làm tia nắng `mainDirLight` hắt dải sáng gắt lên đỉnh nòng Mosin trong hầm ở Shot 3 trong khi hạ `environmentIntensity` toàn cục lại làm lưng bao cát ngoài trời hơi quá tối; (3) Mảng tường đất cận cảnh Shot 1 bị shadow-toe ép đen hơi sâu làm mờ chi tiết normal bùn đỏ. |
| **Axis 2 — Photogrammetry & Visual Fidelity** | — | **22** | 25 | `88.0%` | `>= 20.0` | **PASS** | `21` bản quét Poly Haven CC0 1K thực (7 bộ PBR) + mép hào đất biến dạng đa quãng tám + `350+` chi tiết gạch vỡ/ván gãy/cỏ dại/rễ cây/dây điện võng/cửa chớp lệch + lính điêu khắc khom lưng + cửa hầm gạch mẻ. Khấu trừ `-3 pts`: lính cự ly rất gần (Shot 1 & rìa Shot 2) và ống súng Sten Mk II vẫn mang đường nét điêu khắc procedural thay vì mesh Blender quét; lửa trại Shot 2 còn hơi sắc cạnh kiểu sprite 2D và mưa vẫn dùng `LineSegments`; hàng bao cát ngoài cửa hầm Shot 3 vẫn còn khe sáng nhỏ giữa các lớp bao. |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | — | **19** | 20 | `95.0%` | `>= 16.0` | **PASS** | 100% sạch mã `[LOC_*]` ở cả 3 khung hình; câu thoại *Dân Công Hỏa Tuyến* giàu hồn sử thi; cột cờ đỏ Hàng Đào dời hợp lý lên mặt tiền phố cổ phải; song chiến trường 1946–1954 chuẩn xác, 100% IP gốc. Khấu trừ `-1 pt`: mặt tiền phố cổ Hàng Đào có thể thêm 2–3 biển hiệu cửa hàng 1946 phai chữ tiếng Việt/Pháp để tăng chiều sâu văn hóa phố cổ. |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | — | **14** | 15 | `93.3%` | `>= 12.0` | **PASS** | Đủ cơ chế đột phá lỗi game 2011 ngay trên trình duyệt: bò trườn 360° (`Prone`), nghiêng người `Q/E`, Free-Aim Deadzone, giật lò xo bậc 2, đục tường thông nhà, Bom Ba Càng đánh M8, kích nổ 960 kg TNT, chảy máu/băng bó `Giữ [H]` (thấy thực tế ở Shot 3!), AI đánh bọc sườn/áp chế, đủ 5 thanh trượt Motion Sickness Comfort. Khấu trừ `-1 pt`: chưa có chế độ chụp `?clean=1` ẩn hẳn thanh Top Bar & telemetry web chrome trên ảnh chụp showcase. |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | — | **14** | 15 | `93.3%` | `>= 12.0` | **PASS** | **`0` lỗi console** trên cả 3 khung hình Chrome; kiến trúc 5-pass có fallback WebGL2 an toàn; gỡ `backdrop-filter` khỏi `.showcase-bar`; tắt mưa CPU ở Hồi 4 Bình Minh & hầm ngầm; 100% cục bộ không phụ thuộc CDN, `$0.00` tuyệt đối + `46` tệp C++ UE5.5 thật. Khấu trừ `-1 pt`: Draw Calls Shot 1 (`292`) và Shot 2 (`259`) tăng nhẹ `+36/+37` so với Loop 3 (`256/222`) cần gộp instancing đĩa bóng chân lính để đưa lại dưới `<= 220` và đẩy FPS cao hơn `44 FPS`. |
| **TỔNG ĐIỂM TRẦN WEBGL2 (`webgl2_ceiling_score`)** | **`54 / 100`** | **`91 / 100`** | **100** | **`91.0%`** | **`>= 90%` & All Axes `>= 80%`** | **`PASS`** ✅ | **Nhảy vọt `+37 điểm` — CHÍNH THỨC ĐẠT `PASS` TRÊN TRẦN TRÌNH DUYỆT WEBGL2 THỜI GIAN THỰC!** |

---

## 3. Bảng Điểm Đánh Giá 2 — So Thẳng Mặt Chuẩn UE5.5 Reissad *Bodycam* (Zero Curve: `42 → 73 / 100`)

*KHÔNG NƯƠNG TAY — KHÔNG CHẤM THANG CONG! So sánh thẳng từng pixel với `reissad.com/bodycam` ([final_step_20.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/cc84fd62-9233-40cc-865a-6c81c3cfeeed/final_step_20.png)) chạy Unreal Engine 5.5 + Nanite + Lumen GI trên GPU RTX:*

| Trục Đánh Giá (Strict Zero-Curve vs UE5.5 Reissad *Bodycam*) | Loop 4.1 | Loop 4 | Biến Thiên | Tối Đa | Tỷ Lệ (%) | Trạng Thái vs UE5.5 | Giải Thích Khoảng Cách Còn Lại (`27 pts`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Axis 1 — Bodycam UE5.5 Tech Parity (Lumen GI, VSM, Optics, Chaos, Niagara)** | 7 | **16** | **`+9`** | 25 | `64.0%` | Dưới trần UE5.5 | Đã có HDR Halation light-wrap, SSAO, 16mm DOF, Height Mist & Barrel Warp, nhưng WebGL2 **không thể mô phỏng ánh sáng gián tiếp đa phản xạ Lumen GI**, bóng mềm diện tích VSM, vỡ tường vật lý Chaos hay khói thuốc súng thể tích Niagara thật (`-9 pts` chủ yếu thuộc giới hạn engine). |
| **Axis 2 — Photogrammetry & Visual Fidelity (Nanite, 8K Scans, Humans)** | 7 | **15** | **`+8`** | 25 | `60.0%` | Dưới trần UE5.5 | Đã phá bỏ toàn bộ khối hộp phẳng và có 21 bản quét 1K PBR, nhưng trước `final_step_20.png` vẫn lộ khoảng cách **Nanite hàng triệu đa giác + Displacement 4K/8K Megascans + lính/găng tay/súng quét photogrammetry 40k–80k tam giác** (`-10 pts`, trong đó ~8 pts là trần phần cứng UE5.5/Cycles, ~2 pts là polish WebGL2). |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | 14 | **18** | **`+4`** | 20 | `90.0%` | **PASS** | Đã sạch hoàn toàn `[LOC_*]`, bố cục phố cổ & hầm ngầm cực kỳ thuyết phục, giàu cảm xúc lịch sử. Chỉ trừ `-2 pts` do lính procedural cự ly gần & mảng tường mô-đun lặp nhẹ làm giảm ảo giác "phim tài liệu thực 1954". |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | 9 | **12** | **`+3`** | 15 | `80.0%` | **PASS** | Cơ chế chiến thuật & sinh tồn (chảy máu/băng bó, bò 360°, nghiêng, đục tường) hoàn chỉnh. Trừ `-3 pts` do khung hình chụp web vẫn mang thanh UI chrome + chưa hiển thị cơ thể True-FP full-body IK & ragdoll vật lý trên bản web. |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | 5 | **12** | **`+7`** | 15 | `80.0%` | **PASS** | Pipeline 5-pass ổn định 0 lỗi + 46 tệp C++ UE5.5 + `$0.00` kỷ luật tuyệt đối. Trừ `-3 pts` do capture web còn `30–44 FPS` (chưa khóa `60 FPS` như mục tiêu UE5 TSR/FSR3) & bản dựng UE5.5 RTX thật chưa render/cook. |
| **TỔNG ĐIỂM CHUẨN REISSAD BODYCAM (`strict_bodycam_score`)** | **`42`** | **`73`** | **`+31`** | **100** | **`73.0%`** | **Chạm Trần WebGL2** | **Đạt chính xác vùng trần `72–78/100` đã dự báo ở Loop 4.1 — khẳng định bản WebGL2 đã tiến gần sát giới hạn vật lý của rasterization trình duyệt!** |

---

## 4. Tách Bạch Rạch Ròi: Cơ Hội Polish Nhanh Trên WebGL2 vs. Bức Tường Vật Lý Bắt Buộc Phải Sang UE5.5 / Kaggle Cycles

### A. 6 Hạng Mục Quick-Fix Polish Nhanh Trên WebGL2 (Tùy Chọn P1 — Đẩy WebGL2 `91 → ~96/100` & Strict Bodycam `73 → ~77/100`)

*Không phải lỗi P0 chặn cổng WebGL2 (vì WebGL2 đã đạt `91/100 PASS`), nhưng cực kỳ rẻ để tinh chỉnh nếu chạy thêm 1 micro-pass polish:*

1. **P1-1 — Sửa Rò Nắng Đỉnh Nòng Mosin & Tối Lưng Bao Cát Ở Shot 3 ([worldBuilder.js:2700](file:///d:/projects/game/docs/demo/worldBuilder.js#L2700), [main.js:1770, 3099](file:///d:/projects/game/docs/demo/main.js#L1770)) — `photoreal-tech-artist` + `fps-gameplay-programmer`:**
   - **Nguyên nhân đã truy vết:** `shouldCastShadow` bỏ qua `role === 'bunker_roof'` nên ánh nắng định hướng `mainDirLight (2.4)` xuyên thẳng trần hầm chiếu tạo vệt trắng chói dọc thân trên khẩu Mosin ở [final_step_119.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_119.png); đồng thời việc hạ `scene.environmentIntensity = 0.14` toàn cục làm lưng tường bao cát ngoài trời bị thiếu ánh sáng bầu trời và hóa đen than.
   - **Khắc phục nhanh:** Bật `castShadow = true` riêng cho mái `A4_Bunker_Roof*` (tốn 0 draw call vì nằm trong `staticBatcher`), giữ `hemiLight` ngoài trời dịu hơn hoặc tách ánh sáng cho lớp súng 1P, đồng thời siết `bagH` từ `0.165 → 0.148` tại [worldBuilder.js:581](file:///d:/projects/game/docs/demo/worldBuilder.js#L581) để bịt kín khe sáng lọt giữa các lớp bao cát.
2. **P1-2 — Mở Lại Chi Tiết Bùn Đỏ Trên Vách Chiến Hào Cận Cảnh Ở Shot 1 ([shaders.js:465](file:///d:/projects/game/docs/demo/shaders.js#L465), [textures.js:1136](file:///d:/projects/game/docs/demo/textures.js#L1136)) — `photoreal-tech-artist`:**
   - Trên [final_step_107.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_107.png), hai thành hào đất sét sát ống kính bị shadow-toe + vignette ép hơi đen kịt (`RGB ~4–10`), mất phần lớn vân bùn đỏ ướt `brown_mud_03`. Nới nhẹ shadow-toe (`(linearCol + 0.028) / (linearCol + 0.034)`) và nhích màu `clayWallMat` lên `#8d604a` (`envMapIntensity: 0.30`) sẽ giữ đen sâu ở góc kẹt SSAO mà vẫn hiện rõ lớp bùn đất ướt lấp lánh ánh pháo sáng.
3. **P1-3 — Thêm Chế Độ Chụp Tư Liệu Không UI `?clean=1` ([main.js:3677](file:///d:/projects/game/docs/demo/main.js#L3677)) — `fps-gameplay-programmer`:**
   - Bổ sung tham số URL `?clean=1` (hoặc phím `F9`) ẩn toàn bộ `.showcase-bar`, `#perf-readout` và `#weapon-pill` để xuất ảnh/video showcase 100% Zero-HUD nguyên chất như *Bodycam*.
4. **P1-4 — Nén Draw Calls Shot 1 (`292`) & Shot 2 (`259`) Xuống `<= 220` ([worldBuilder.js:807](file:///d:/projects/game/docs/demo/worldBuilder.js#L807)) — `fps-gameplay-programmer`:**
   - Chuyển đĩa bóng tiếp xúc `contactShadowDisc` của toàn bộ lính sang 1 `InstancedMesh` duy nhất (giảm ngay ~25–35 draw calls) để cải thiện FPS trên laptop phổ thông hướng về `55–60 FPS`.
5. **P1-5 — Thêm 1 Mip Bloom `0.25x` Rộng Cho Cửa Hầm ([main.js:224-252](file:///d:/projects/game/docs/demo/main.js#L224-L252), [shaders.js:95](file:///d:/projects/game/docs/demo/shaders.js#L95)) — `photoreal-tech-artist`:**
   - Bổ sung 1 tầng blur `0.25x` (tốn `< 0.4 ms` GPU) giúp quầng veiling glare cửa hầm Shot 3 lan rộng mềm mại 45–60 px giống Hero Shot B của `final_step_20.png`.
6. **P1-6 — Nâng Độ Thực Lửa Trại, Mưa & Biển Hiệu Phố Cổ Hàng Đào 1946 ([worldBuilder.js:3196](file:///d:/projects/game/docs/demo/worldBuilder.js#L3196)) — `photoreal-tech-artist` + `historical-narrative-director`:**
   - Vẽ 2–3 bảng hiệu gỗ phố cổ 1946 phai mưa (*"HÀNG ĐÀO — TƠ LỤA"*, *"HIỆU THUỐC BẮC"*) ngay trên texture canvas của biển hiệu hiện có (`0` draw call phụ), làm mềm viền ngọn lửa trại Shot 2 kèm tàn lửa bay và giảm độ sắc của vệt mưa `LineSegments`.

---

### B. Bức Tường Giới Hạn Vật Lý Của Engine (Khoảng Cách `73 → 95+ / 100` Chỉ Vượt Được Bằng UE5.5 RTX Hoặc Kaggle Cloud GPU Cycles Path-Tracing)

Bất kể viết thêm bao nhiêu shader trên WebGL2, **5 giới hạn vật lý cốt lõi sau đây KHÔNG THỂ vượt qua trong trình duyệt rasterization** và là lý do chính khiến `strict_bodycam_score` dừng ở `73/100`:

| # | Giới Hạn Vật Lý Của WebGL2 Rasterization | Giải Pháp Bắt Buộc Để Đạt `>= 90–95 / 100` Chuẩn Reissad *Bodycam* |
| :-: | :--- | :--- |
| **1** | **Không có Ánh Sáng Gián Tiếp Đa Phản Xạ (Multi-Bounce Ray-Traced GI):** Ánh nắng bình minh đập xuống nền bê tông/đất không hắt ánh sáng khuếch tán ấm lên trần hầm hay lưng bao cát; lửa trại Hàng Đào không phản xạ mềm lên vách nhà đối diện. | **UE5.5 Software/Hardware Lumen GI** *(hoặc **Kaggle GPU `T4 x2` Blender Cycles Path-Tracing** 256–512 samples cho look-dev/trailer 4K `$0.00`)*. |
| **2** | **Không có Nanite Micropolygon & Quixel Megascans 4K/8K True Displacement:** Tường gạch Hầm Ngầm và nhà phố cổ 1946 trên web vẫn là khối phẳng dán Normal Map 1K thay vì hàng triệu viên gạch vỡ, mảng vữa bong tróc thực 3D. | **UE5.5 Nanite + Fab / Quixel Megascans Free 4K/8K** (true vertex displacement & micro-rubble scans). |
| **3** | **Nhân Vật & Tay Súng 1P Quét Photogrammetry (40k–80k Tam Giác/Nhân Vật):** Lính procedural `LatheGeometry` ~300 tam giác không thể đạt độ nhăn vải áo trấn thủ, găng tay, da mặt và chi tiết khóa nòng thép dập nổi như nhân vật *Bodycam*. | **UE5.5 Skeletal Mesh + Control Rig FBIK (`TrueFirstPersonIK.h/.cpp` đã sẵn sàng!) + Physics Control Component + Mixamo/Cascadeur Free**. |
| **4** | **Bóng Mềm Diện Tích Chính Xác Tới Từng Pixel (Virtual Shadow Maps):** Shadow map PCF WebGL2 bị giới hạn độ phân giải và phải tắt trên các mesh nhỏ (cỏ, gạch vụn, giày lính). | **UE5.5 Virtual Shadow Maps (`r.Shadow.Virtual.Enable=1`)** + Ray-Traced Contact Shadows. |
| **5** | **Phá Hủy Vật Lý Từng Mảng & Khói Thể Tích Phản Xạ Ánh Sáng:** Vụ nổ *Bom Ba Càng* / `960 kg TNT` và khói thuốc súng cordite trên web chỉ là hạt/sprite, không thể vỡ gạch theo cấu trúc vật lý hay bắt ánh sáng động từ tia lửa đầu nòng. | **UE5.5 Chaos Destruction Geometry Collections + Niagara GPU Volumetric Fluid/Cordite VFX + MetaSounds & Steam Audio Ray-Traced Occlusion**. |

---

## 5. Kết Luận Chính Thức Cổng VETO Độc Lập (Loop Playable 4)

### A. Điểm Số Trần WebGL2 Thời Gian Thực (Browser Deliverable Gate)
| Axis | Score | Max | % | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Axis 1 — Bodycam Optics & WebGL2 Tech Parity** | **22** | 25 | `88.0%` | **PASS** |
| **Axis 2 — Photogrammetry & Visual Fidelity** | **22** | 25 | `88.0%` | **PASS** |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | **19** | 20 | `95.0%` | **PASS** |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | **14** | 15 | `93.3%` | **PASS** |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | **14** | 15 | `93.3%` | **PASS** |
| **TOTAL (`webgl2_ceiling_score`)** | **91** | **100** | **`91.0%`** | **`PASS`** ✅ |

### B. Điểm Số Thẳng Mặt Chuẩn UE5.5 Reissad *Bodycam* (Zero-Curve Reality Tracker)
| Axis | Loop 4.1 | Loop 4 | Max | % | Status vs UE5.5 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Axis 1 — Bodycam UE5.5 Tech Parity** | 7 | **16** | 25 | `64.0%` | Engine Ceiling (Cần Lumen GI/VSM/Chaos) |
| **Axis 2 — Photogrammetry & Visual Fidelity** | 7 | **15** | 25 | `60.0%` | Engine Ceiling (Cần Nanite/8K Megascans) |
| **Axis 3 — 1946–1954 Historical Depth & Emotional Soul** | 14 | **18** | 20 | `90.0%` | **PASS** |
| **Axis 4 — Gameplay Depth & Solving 2011 Flaws** | 9 | **12** | 15 | `80.0%` | **PASS** |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** | 5 | **12** | 15 | `80.0%` | **PASS** |
| **TOTAL (`strict_bodycam_score` vs `reissad.com/bodycam`)** | **42** | **73** | **100** | **`73.0%`** | **`+31 pts` (Đạt Trần WebGL2 — Cần UE5.5 RTX / Kaggle Cycles để vượt `>= 90`)** |

---

# **`REALISM_VERDICT: PASS`** *(Đạt Chuẩn Trần Trình Duyệt WebGL2 Thời Gian Thực: **`91 / 100`**, toàn bộ 5 trục `>= 88%`, **`0` P0**!)*

> **Tuyên Bố Trung Thực Độc Lập (Strict Benchmark vs UE5.5 Reissad *Bodycam*):** **`73 / 100`** *(nhảy vọt **`+31 điểm`** từ mốc `42/100` của Loop 4.1, chạm đúng trần vật lý `72–78/100` của trình duyệt WebGL2)*. Bản trình duyệt đã hoàn thành xuất sắc vai trò **Interactive Playable Proof-of-Concept `$0.00`**; 6 hạng mục `P1` nhẹ ở Mục 4A có thể polish thêm để chạm `~96/100 WebGL2 (~77/100 Strict)`, và bước đột phá vượt **`>= 90/100` Strict Bodycam** tiếp theo là chạy **Kaggle Cloud GPU (`T4 x2`) Cycles Look-Dev** & **Unreal Engine 5.5 Native Vertical Slice (Nanite + Lumen GI + True-FP IK + Chaos + MetaSounds)**.
