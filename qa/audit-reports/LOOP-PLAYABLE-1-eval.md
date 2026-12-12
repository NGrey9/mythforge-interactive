# Project: 54 — Báo Cáo Thẩm Định Độc Lập Pixel-by-Pixel (Playable Dual-Theater WebGL2 — Loop 1)

| Thông Tin Kiểm Định | Chi Tiết Xác Minh Trực Tiếp (Live Chrome Evidence) |
| :--- | :--- |
| **Chuyên gia Thẩm định Độc lập** | `bodycam-realism-evaluator` *(Independent Realism & 1946–1954 Historical VETO Gatekeeper)* |
| **Đối tượng Thẩm định** | Bản dựng chơi trực tiếp trên Chrome (`docs/demo/` — WebGL2 PBR Dual-Theater: **Hà Nội 19/12/1946** & **Đồi A1 06–07/05/1954**) — **Loop 1** |
| **3 Ảnh Chụp Trực Tiếp Đã Soi Từng Pixel** | • **Shot 1 (Đồi A1 Hồi 1 — Hào Đêm Ướt):** [final_step_34.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_34.png)<br>• **Shot 2 (Hà Nội 1946 — Phố Cổ CQB):** [final_step_40.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_40.png)<br>• **Shot 3 (Đồi A1 Hồi 4 — Hầm Ngầm → Bình Minh Đỉnh A1):** [final_step_48.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_48.png) |
| **Mã Nguồn Đã Đối Chiếu Tận Gốc** | [shaders.js](file:///d:/projects/game/docs/demo/shaders.js), [textures.js](file:///d:/projects/game/docs/demo/textures.js), [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js), [main.js](file:///d:/projects/game/docs/demo/main.js), [styles.css](file:///d:/projects/game/docs/demo/styles.css), [index.html](file:///d:/projects/game/docs/demo/index.html) |
| **Ngày Thực hiện** | `2026-12-12` |
| **Ngưỡng Đạt Cổng VETO** | Tổng **`>= 90 / 100`** VÀ **cả 5 trục đều `>= 80%`** |
| **KẾT LUẬN THẨM ĐỊNH LOOP 1** | **`REALISM_VERDICT: REJECT`** *(Tổng **`55 / 100`** — `5/5` trục dưới `80%`, phát hiện **8 lỗi P0 nghiêm trọng** & **5 lỗi P1/P2** phá vỡ trực tiếp cảm giác tư liệu Bodycam 1946–1954!)* |

---

## 1. Bảng Điểm Định Lượng 5 Trục — Playable Loop 1 (0–100)

| Trục Đánh Giá (Evaluation Axis) | Điểm Đạt | Điểm Tối Đa | Tỷ Lệ (%) | Ngưỡng Đạt (`>= 80%`) | Trạng Thái |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Axis 1 — Bodycam Optical & Tech Realism** *(Linear→sRGB Pipeline, ACES Tone-Mapping, Auto-Exposure, Barrel/CA, Rain Occlusion, 50–60 FPS & Telemetry)* | **14** | 25 | **`56.0%`** | `>= 20.0` | **REJECT** |
| **Axis 2 — Photogrammetry & Visual Fidelity** *(PBR Normal/Roughness Calibration, Dawn Sky, Sandbags, Campfire, Flare Canopy, 1P Sleeve/Hands, Colonial Plaster)* | **9** | 25 | **`36.0%`** | `>= 20.0` | **REJECT** |
| **Axis 3 — 1946–1954 Historical Authenticity & Emotional Soul** *(Không khí Bình Minh 07/05/1954, Phố Cổ 1946 vữa vàng, quân phục/IFF thật, không rò mã debug)* | **13** | 20 | **`65.0%`** | `>= 16.0` | **REJECT** |
| **Axis 4 — Gameplay Depth & Diegetic UX / Comfort** *(Chiều cao thanh Top Bar không che viewport, độ mượt 60 FPS chống say chuyển động, cơ chế Dual-Theater)* | **10** | 15 | **`66.7%`** | `>= 12.0` | **REJECT** |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** *(Sửa bug `Draws: 1`, bug ép `dawnBlend=0`, bug tọa độ pháo sáng, ngân sách đèn PointLight, `$0.00` CC0)* | **9** | 15 | **`60.0%`** | `>= 12.0` | **REJECT** |
| **TỔNG ĐIỂM (TOTAL)** | **55** | **100** | **`55.0%`** | **`>= 90%` & All Axes `>= 80%`** | **`REJECT`** |

---

## 2. Mổ Xẻ Thẳng Thắn Từng Pixel Trên 3 Ảnh Chụp Trực Tiếp (Brutally Honest Visual Forensics)

Mặc dù bản dựng WebGL2 đã tải được **21 tệp scan Poly Haven 1K CC0 cục bộ**, dựng đúng bố cục song chiến trường **Hà Nội 1946 / Đồi A1 1954**, có mô hình súng Mosin M44 / Sten Mk II băng ngang và bóng xe thiết giáp M8 ở cuối phố — **chất lượng thị giác thực tế trên màn hình ở Loop 1 CHƯA ĐẠT CHUẨN TƯ LIỆU BODYCAM** và mang hàng loạt lỗi đồ họa thô/hoạt hình không thể chấp nhận:

### A. Lỗi Gốc Tàn Phá Toàn Bộ 3 Ảnh: Thiếu Chuyển Đổi Gamma Linear → sRGB Trong `shaders.js` (**P0**)
- **Bằng chứng pixel (cả 3 ảnh):** Toàn bộ bóng tối và trung gian sắc độ (*midtones*) bị nghiền nát thành **đen tuyền `#000000`** (thân lính Dân công ở Shot 1, mặt dưới bao cát ở Shot 2 & Shot 3, chiến lũy gỗ bên phải Shot 2, bầu trời đêm cả 3 ảnh), trong khi vùng sáng gắt chói rực bất tự nhiên.
- **Nguyên nhân chính xác trong mã nguồn:**
  - [main.js](file:///d:/projects/game/docs/demo/main.js#L164-L184) dựng cảnh 3D vào `WebGLRenderTarget` (`rt`, định dạng 8-bit `UnsignedByteType`). Trong Three.js r152+, `renderer.outputColorSpace = THREE.SRGBColorSpace` **CHỈ áp dụng khi render ra màn hình (`null`)**, KHÔNG áp dụng khi render vào `rt` — vì vậy `rt.texture` chứa giá trị màu **Linear**.
  - Sau đó, [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L145-L188) chạy `acesFilm(color * 1.32)` rồi chỉ dùng `pow(color, vec3(0.87))` và xuất thẳng `gl_FragColor` ra framebuffer sRGB mà **HOÀN TOÀN THIẾU bước mã hóa Linear → sRGB (`pow(color, vec3(1.0 / 2.2))`)**! Hệ quả là sai lệch gamma `~2.2×` trên toàn khung hình, biến mọi màu tối thành đen chết và biến normal-map bùn/gạch thành kim loại nhăn chói!

### B. Shot 3 (`final_step_48.png` — Hồi 4 Hầm Ngầm → Bình Minh A1): Bầu Trời Bình Minh 07/05/1954 Đen Kịt Như Nửa Đêm (**P0**)
- **Bằng chứng pixel:** Tiêu đề ghi rõ *"HỒI 4 · HẦM NGẦM TỐI ĐEN → BÌNH MINH ĐỈNH ĐỒI A1 (07/05/1954)"*, góc nhìn hướng thẳng qua khung cửa gạch ra sườn đỉnh A1 và cột cờ — nhưng **bầu trời ngoài kia đen thui (`#04070c`)** với những vạch mưa trắng tinh y hệt ban đêm! Ngoài ra còn thấy **vạch mưa trắng rơi xuyên qua mép tường gạch ngay trong Hầm Ngầm có mái che** (mép phải khung hình)!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. [main.js](file:///d:/projects/game/docs/demo/main.js#L124) đặt vị trí xuất phát Hồi 4 là `uePos: [11350, 4300, 1115]` (`player.pos.x === 113.5`).
  2. `jumpToAct(4)` ([main.js](file:///d:/projects/game/docs/demo/main.js#L1657-L1660)) vừa set nền trời bình minh `0x8ea4b0` và `applyHillA1DawnLighting(1.0)` xong thì **ngay khung hình tiếp theo (16 ms sau!)**, vòng lặp `animate()` tại [main.js](file:///d:/projects/game/docs/demo/main.js#L2654-L2657) chạy:
     ```js
     const dawnBlend = THREE.MathUtils.clamp((player.pos.x - 113.5) / 5.5, 0, 1);
     applyHillA1DawnLighting(dawnBlend);
     ```
     Vì `113.5 - 113.5 = 0.0`, nó **lập tức ghi đè `dawnBlend = 0.0`**, kéo bầu trời, sương mù, `scene.environment` và `mainDirLight` về lại **đêm tối `0x182230`**!
  3. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1447-L1454) chỉ dùng màu nền phẳng `scene.background` (không có **SkyDome gradient** có mây mù chân trời 6500K).
  4. [main.js](file:///d:/projects/game/docs/demo/main.js#L2722-L2734) luôn vẽ `rainLines` bám theo `player.pos` kể cả khi đang đứng trong khu vực `dark_interior` có mái hầm bê tông/gạch che phía trên!

### C. Shot 1 & Shot 3: Bùn Đất & Tường Gạch Bị "Giấy Bạc Nhăn / Xỉ Nham Thạch" Gắt Giả Dưới PointLight (**P0**)
- **Bằng chứng pixel:**
  - **Shot 1:** Hai vách chiến hào đất sét đỏ hai bên trông như **tấm giấy bạc mạ vàng bị vò nát hoặc đá dung nham phát sáng**, tương phản rãnh đen kịt – gờ cam chói, hoàn toàn mất chất đất sét đỏ ướt mềm của Tây Bắc.
  - **Shot 3:** Hai bờ tường gạch hai bên cửa *Hầm Ngầm* lóe ánh trắng-xanh kim loại như **tôn dập nổi mạ crôm** thay vì gạch vữa cũ ẩm tối.
  - **Shot 2:** Trên mặt đường đá cuội ngay dưới bao cát bên trái và dưới đống lửa xuất hiện **2 vệt sáng hình quả trứng trắng-vàng chói lòa** như đèn pha chôn dưới đất!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. [textures.js](file:///d:/projects/game/docs/demo/textures.js#L301-L326) & [textures.js](file:///d:/projects/game/docs/demo/textures.js#L412-L445): Đẩy `normalScale` quá cao (`1.25` cho `clayWallMat`, `1.18` cho `brickMasonryMat`, `1.22` cho `cobbleFloorMat`, `1.15` cho `mudFloorMat`), dùng màu phủ cam sáng quá gắt (`#c88a6a`) cho bùn, và gắn `MeshPhysicalMaterial` với `clearcoat: 0.85 / 0.72 / 1.0` + `clearcoatRoughness: 0.03–0.14` trên `mudFloorMat`, `cobbleFloorMat` và `puddleMat` (tạo gương phản chiếu bóng loáng như nhựa epoxy!).
  2. [main.js](file:///d:/projects/game/docs/demo/main.js#L226-L228) (`weaponFillLight`: màu xanh lạnh `0xadc7dc`, `intensity: 1.9`, `distance: 3.0`) cộng thêm [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L724-L726) (`rimLight`: `0xd4e2f0`, `intensity: 0.85`, `distance: 1.9`) gắn ngay trên camera — khi đứng trong chiến hào rộng `1.5 m` hoặc cửa hầm hẹp, hai đèn điểm này **chiếu thẳng ở góc quét sát tường cách chưa tới `0.7 m`**, biến mọi khe gạch/bùn thành gương kim loại chói gắt!

### D. Shot 1, 2 & 3: Bao Cát Mặt Dưới Đen Kịt Kiểu "Bánh Oreo / Vỏ Sò" & Hai Khối U Khổng Lồ Đặt Sai Chỗ Trên Bờ Hào Đồi A1 (**P0**)
- **Bằng chứng pixel:**
  - **Shot 1 (góc trên trái & góc trên phải):** Hai **khối cầu nâu bóng khổng lồ như mũ nấm / tảng đá lơ lửng** nhô lên khỏi mép bờ chiến hào hai bên ống kính!
  - **Shot 2 (chiến lũy trái) & Shot 3 (tường bao cát giữa cửa hầm):** Từng bao cát có viền trên trắng sáng gắt còn **toàn bộ thân và mặt dưới đen kịt `#000000`**, trông như hàng chồng **bánh Oreo / vỏ sò đen kẹp kem** thay vì bao bố ướt mềm có độ chuyển sáng tự nhiên!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L94-L124) (`createPillowedSandbagGeometry`): Dựng từ `BoxGeometry(0.60, 0.22, 0.32, 4, 2, 3)` có **đỉnh tách rời giữa 6 mặt hộp** nên `computeVertexNormals()` không làm mượt pháp tuyến qua cạnh; kết hợp bóp đáy khiến pháp tuyến phần thân dưới chúi mạnh xuống `-Y` → tạo vách đổ bóng đen cứng cắt đôi thân bao cát!
  2. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1954-L1971): Rải ngẫu nhiên các bao cát đơn lẻ (`rnd() > 0.65`) cao trên mép tường hào dày chỉ `40 cm`, nằm sát camera `1.1 m` ở rìa méo mắt cá 92° nên phóng đại thành các khối u nâu trơn láng khổng lồ!
  3. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2243-L2245): Ở Hồi 4, đèn `dawnExitFlood` đặt ở `x = 123` phía sau `A4_Crest_ExitSandbag` (`x = 117.5`) ngược sáng hoàn toàn, không có ánh sáng phản xạ sương sớm phía trước cộng thêm lỗi thiếu gamma sRGB khiến toàn bộ mặt bao cát quay về người chơi biến thành mảng đen đặc!

### E. Shot 2 (`final_step_40.png`): Đống Lửa Phố Cổ Hà Nội Trông Như Khối Nón/Miếng Phô Mai Vàng Đục Hoạt Hình (**P0**)
- **Bằng chứng pixel:** Giữa mặt đường ngay chân cột cờ đỏ sao vàng là một **khối chóp cụt đa giác màu vàng-cam đục bẹt hoàn toàn phẳng lì (như miếng phô mai nhựa hoặc khối dung nham N64)** có vài que gỗ thẳng cắm lên trên!
- **Nguyên nhân chính xác trong mã nguồn:** [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1582-L1592) gán cho `coalMat` thuộc tính `emissive: 0xff4d12`, `emissiveIntensity: 2.6` đồng nhất trên **100% bề mặt mesh và KHÔNG có `emissiveMap` tách tro than/khe hồng**. Khi đi qua `acesFilm()`, toàn bộ khối hộp bóp đỉnh bị bão hòa phẳng thành một mảng vàng đục không hề có cấu trúc tro đen, than vỡ hay lửa bập bùng!

### F. Shot 1 & Shot 2: Dù Pháo Sáng Trông Như Chiếc Đĩa Bay / Chụp Đèn Trắng Đục Không Có Dây Treo — Và Bị Dịch Chuyển Nhầm Tọa Độ Ở Hà Nội (**P0**)
- **Bằng chứng pixel:**
  - Ở cả Shot 1 (giữa trời) và Shot 2 (góc trên trái), trên quả cầu sáng cam có một **nửa hình cầu trắng tinh phẳng lỳ như đĩa bay UFO hoặc chụp đèn quán ăn** lơ lửng tự do trên không, **KHÔNG CÓ 1 sợi dây dù treo nào** nối xuống ống pháo sáng, không có vỏ ống kim loại, không có vệt khói phốt-pho!
  - Đặc biệt ở **Shot 2 (Hà Nội 1946)**, quả pháo sáng nằm lệch kỳ cục sát nóc dãy nhà bên trái thay vì ở cao cuối đại lộ!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2195-L2200): Dùng nửa cầu trắng sáng `color: 0xe6dfd0` (`DoubleSide`) đặt ngay trên `flareLight` (`intensity: 92`) chỉ `1.65 m` → bị chiếu cháy trắng bệt 100%, thiếu hoàn toàn `LineSegments` dây dù, thiếu ống pháo sáng và khói trôi; lại treo quá thấp (`y = 8.8 m` chỉ cao hơn mặt hào ~6 m).
  2. [main.js](file:///d:/projects/game/docs/demo/main.js#L2691-L2695): **Ghi cứng (hardcode) tọa độ Đồi A1 `(34.0, 8.8, -41.0)` cho mọi chiến trường**, ghi đè thẳng lên `flareOrigin` của Hà Nội (`(54.0, 14.2, -29.0)`) khiến pháo sáng Hà Nội bị kéo tụt xuống ngay mái nhà phố bên trái!

### G. Cả 3 Ảnh: Tay Áo & Bàn Tay Góc Nhìn Thứ Nhất Trông Như Ống Nhựa Xanh Bạc Hà Phẳng Lì & Ngón Tay Đất Nặn (**P0**)
- **Bằng chứng pixel:** Ở đáy khung hình cả 3 ảnh (cầm Mosin M44 và Sten Mk II) là một **ống trụ tròn nhẵn bóng màu xanh bạc hà nhạt (pastel mint-green)** nối với một cổ tay xanh đậm rời rạc và **ngón cái màu be trơn như đất nặn Play-Doh** — phá vỡ ngay lập tức chất ảnh chiến trường 1946–1954!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. [textures.js](file:///d:/projects/game/docs/demo/textures.js#L558-L565): `vietMinhCloth` **HOÀN TOÀN KHÔNG CÓ `map` (texture sợi vải/nếp gấp/bùn đất) và KHÔNG CÓ `roughnessMap`**, chỉ có màu trơn `0x5e6b48`. Khi bị đèn `weaponFillLight` xanh lạnh (`0xadc7dc`, `intensity: 1.9` cách `25 cm`!) chiếu trực diện, màu ô-liu bị pha thành **xanh bạc hà nhựa**!
  2. [textures.js](file:///d:/projects/game/docs/demo/textures.js#L592-L597): `skinMat` cũng là màu trơn `0xad7e5e` không hề có texture da, đốt ngón tay hay vết bùn/khói súng!
  3. [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L668-L696): `lSleeve` là `CylinderGeometry` trơn cứng, `lCuff` tách khớp lộ rãnh cứng, đồng thời ở Hà Nội 1946 Tự Vệ Thành cần màu áo nâu chàm / kaki sẫm (*áo trấn thủ*) thay vì xanh bạc hà!

### H. Thanh Top Bar Chiếm ~16% Chiều Cao Màn Hình + Tốc Độ Khung Hình `29–30 FPS` + Lỗi Telemetry `Draws: 1` (**P0**)
- **Bằng chứng pixel:**
  - **Shot 1 & Shot 3:** Thanh điều khiển phía trên vỡ thành **4 HÀNG CHỒNG LÊN NHAU (`~135 px` ≈ `16%` màn hình)**, che mất phần đỉnh trời/pháo sáng và làm khung ngắm bị bóp dẹt!
  - **Cả 3 ảnh:** Chỉ số đo thực tế đứng ở **`FPS: 30` / `FPS: 29`** (không đạt mục tiêu **`50–60 FPS`**) và báo sai hoàn toàn **`Draws: 1`**!
- **Nguyên nhân chính xác trong mã nguồn:**
  1. **Bug `Draws: 1`:** [main.js](file:///d:/projects/game/docs/demo/main.js#L2846-L2849) gọi `renderer.render(postScene, postCam)` (1 quad) sau `renderer.render(scene, camera)` khiến `renderer.info.render.calls` bị tự động reset về `1`; rồi [main.js](file:///d:/projects/game/docs/demo/main.js#L2388) và [main.js](file:///d:/projects/game/docs/demo/main.js#L2871) đọc giá trị `1` đó!
  2. **Nghẽn cổ chai `29–30 FPS`:**
     - [main.js](file:///d:/projects/game/docs/demo/main.js#L160): `pixelRatio` tới `1.5` (`2.25×` số pixel phải tô).
     - [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2161) + [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2175-L2245): `2048×2048` `PCFSoftShadowMap` + tới **11–14 `PointLight` hoạt động cùng lúc** trong forward shader cho mọi pixel `MeshPhysicalMaterial` (`clearcoat`)!
     - [styles.css](file:///d:/projects/game/docs/demo/styles.css#L238): `backdrop-filter: blur(10px)` trên `.showcase-bar` ép Chrome re-blur toàn bộ dải trên mỗi khung hình!
     - [main.js](file:///d:/projects/game/docs/demo/main.js#L2722-L2734): Cập nhật CPU và upload lại buffer 960 tia mưa mỗi frame.
  3. **Thanh Top Bar 4 hàng:** [styles.css](file:///d:/projects/game/docs/demo/styles.css#L249-L273) dùng `flex-wrap: wrap` kèm 2 tầng `.bar-row` + padding rộng và nhãn nút dài nên vỡ thành 4 hàng ở độ rộng ~1024 px!

### I. Các Lỗi Thị Giác & Lịch Sử Bổ Sung Phát Hiện Qua Soi Pixel (**P1 / P2**)
1. **Mặt tiền nhà phố cổ Hà Nội 1946 (Shot 2 — P1):** Toàn bộ 2 dãy nhà phố cổ đang dùng gạch đỏ thô hiện đại (`brick_wall_04`) thay vì **tường vữa vôi vàng đất Pháp thuộc cũ rêu phong (*ochre plaster*)** đặc trưng Hà Nội 1946; chiến lũy đồ gỗ bên phải (`BAR_W1_FurnitureSouth`) bị đen kịt thành cục hộp đen chỉ còn viền nan bánh xe sáng đỏ!
2. **Quang sai viền $R^3$ quá gắt (Shot 1 & Shot 3 — P1):** [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L119) đặt `baseCA = 0.0045` khiến hai bên mép gạch/bùn tách đôi đỏ-xanh lơ dày ~8–10 px như xem kính 3D cũ.
3. **Chiến sĩ & Dân Công trong Shot 1 (P1):** Dân công phía trước bị ngược sáng đèn dầu + lỗi gamma thành khối thân đen tuyền có gánh hàng viền vàng kỳ dị; đồng đội phía sau mang dấu cộng trắng to bản (`crossV`/`crossH`, [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L461-L465)) trông giống biểu tượng **y tế Chữ Thập Trắng / cờ Thụy Sĩ** thay vì dải vải trắng đánh đêm mảnh, ngả màu vải mộc.
4. **Rò mã nội bộ kỹ thuật lên phụ đề người chơi (cả 3 ảnh — P2):** [main.js](file:///d:/projects/game/docs/demo/main.js#L635) in thẳng `DAN CONG 1 (CIV-01) · [LOC_VI_P0_01]`, `BARRICADE LOOKOUT (HN46-ALLY) · [LOC_VI_HN46_02]`, `TUNG (ALLY-01) · [LOC_VI_B3_03]` ra màn hình gameplay thay vì tên gọi chiến trường tiếng Việt thuần túy!

---

## 3. Danh Sách Nhiệm Vụ Sửa Chữa Gắn Chính Xác Từng Tệp (Mandatory Loop 2 Remediation Plan)

Mọi mục **P0** và **P1** dưới đây là **BẮT BUỘC** trước khi chụp lại 3 ảnh Chrome mới ở Loop 2:

### 1. [docs/demo/shaders.js](file:///d:/projects/game/docs/demo/shaders.js) — `photoreal-tech-artist`
- **[P0] Bổ sung mã hóa Linear → sRGB chuẩn sau ACES Tone-Mapping (`L145-L188`):**
  - Thay `color = acesFilm(max(color, vec3(0.0)) * 1.32); color = pow(max(color, vec3(0.0)), vec3(0.87));` bằng `color = acesFilm(max(color, vec3(0.0)) * 1.05);` và **áp chuyển đổi sRGB cuối shader** (`color = pow(clamp(color, 0.0, 1.0), vec3(1.0 / 2.2));` trước bước grain & vignette nhẹ, hoặc dùng hàm chuẩn IEC sRGB). Kiểm chứng bóng tối giữ được chi tiết bao cát/áo lính/đồ gỗ mà không bị đen chết `#000000`!
- **[P1] Hạ quang sai viền $R^3$ chống nhòe 2 hình đỏ-xanh (`L119-L121`):**
  - Giảm `baseCA` từ `0.0045` → `0.0020` và `impactCA` từ `0.0046` → `0.0026`; giảm nhẹ `uGrainIntensity` mặc định từ `0.030` → `0.022`.

### 2. [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js) — `photoreal-tech-artist`
- **[P0] Triệt tiêu hiện tượng "giấy bạc nhăn" & vệt gương trắng trên bùn/gạch/đá cuội (`L301-L326`, `L393-L456`):**
  - Chuyển `mudFloorMat`, `cobbleFloorMat` và `puddleMat` từ `MeshPhysicalMaterial` (`clearcoat`) sang **`MeshStandardMaterial`** hiệu chỉnh kỹ `roughnessMap` + `envMapIntensity` (vừa tăng mạnh FPS, vừa xóa sạch vệt phản chiếu trứng trắng trên đường phố!).
  - Hạ `normalScale` về mức chân thực: `clayWallMat` `(0.52, 0.52)`, `mudFloorMat` `(0.55, 0.55)`, `brickMasonryMat` `(0.55, 0.55)`, `colonialPlasterBrickMat` `(0.42, 0.42)`, `cobbleFloorMat` `(0.58, 0.58)`, `sandbagMat` `(0.55, 0.55)`.
  - Chỉnh màu `clayWallMat` từ `#c88a6a` (cam chói) sang **`#8a5c46`** (đất sét đỏ Tây Bắc ẩm thật), `roughness: 0.92`, `metalness: 0.0`.
  - Bổ sung `normalMap: pbrMud02.normalMap`, `normalScale: (0.14, 0.14)`, `roughness: 0.18`, `opacity: 0.48` cho `puddleMat` để mặt vũng nước có gợn mưa tự nhiên thay vì bóng gương phẳng.
- **[P0] Tạo Texture Vải Quân Phục & Da Tay Dính Bùn cho 1P Viewmodel (`L558-L597`):**
  - Tạo hàm `createUniformClothTextures(maxAniso, baseHex)` (`512×512` dệt vải chéo + đường may + vệt ẩm/bùn đỏ ở gấu tay) và gắn `map` + `normalMap` (`0.48`) + `roughnessMap` (`roughness: 0.94`) cho `vietMinhCloth` (xanh ô-liu trầm bùn `#4a5338`) và `vietMinhCuffMat` (đồng bộ không lệch tông xanh bạc hà!).
  - Tạo `createWeatheredSkinTexture(maxAniso)` (`256×256` sắc da sạm + nếp khớp đốt ngón tay + vết bùn/khói thuốc súng) gắn vào `skinMat` (`roughness: 0.78`).
- **[P0] Tạo `emberCoalMat` Có `emissiveMap` Khe Than Hồng & `colonialFacadeMat` Vữa Vàng Hà Nội 1946:**
  - Tạo `createCharcoalEmberTextures(maxAniso)`: diffuse tro than đen nhám (`#1a1512`, `roughness: 0.96`) + `emissiveMap` chỉ phát sáng cam-đỏ (`#ff4a12`, `emissiveIntensity: 1.5`) tại ~18% các khe nứt sâu giữa cục than (diệt tận gốc khối phô mai vàng phẳng!).
  - Tạo `colonialFacadeMat`: vữa vôi vàng đất Pháp thuộc (`#c4a46b`) có vệt ẩm rêu chân tường + lộ mảng gạch cũ cho mặt tiền phố cổ Hà Nội 1946.
- **[P0] Xuất trực tiếp `skyNightTex` & `skyDawnTex` từ `synthesizeEnvironmentMap` (`L38-L134`, `L844-L846`):**
  - Không `dispose()` `equirectTex` trước khi trả về — xuất cả `skyNightTex` (trời đêm bão mưa có mây xám xanh & chân trời rực ánh lửa xa) và `skyDawnTex` (bình minh 07/05/1954 mù sương 6500K sáng dịu `#c8dde8` → `#6f8fa4`) cho SkyDome trong `worldBuilder.js`.

### 3. [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js) — `photoreal-tech-artist`
- **[P0] Lắp SkyDome Khí Quyển Thật (`buildTheaterWorld`, ~L1446):**
  - Thêm cầu trời `SphereGeometry(175, 24, 14)` (`THREE.BackSide`, `fog: false`, `depthWrite: false`, `MeshBasicMaterial({ map: mats.skyNightTex })`), trả về trong `lights.skyDome` để chuyển mượt sang `mats.skyDawnTex` ở Hồi 4 Bình Minh A1!
- **[P0] Dựng Lại Pháo Sáng Dù Có 8 Dây Dù, Tán Vải Khaki Đậm & Ống Pháo (`L2174-L2203`):**
  - Nâng độ cao `flareOrigin` lên `y = 17.5 m` (Đồi A1: `(36, 17.5, -41)`) và `y = 19.5 m` (Hà Nội: `(48, 19.5, -29)`), lưu `flareBulb.userData.baseOrigin = flareOrigin.clone()`.
  - Thay tán dù trắng cháy bằng vải dù sẫm có gân múi (`color: 0x6f6758`, `emissive: 0x5a3610`, `emissiveIntensity: 0.32`, `roughness: 0.96`, đặt ở `y = 2.6 m`), gắn **8 sợi dây treo dù (`THREE.LineSegments`, màu xám tối `0x36322c`)** nối từ vành dù xuống **ống pháo sáng kim loại tối** phía trên nhân lửa, kèm 2 sprite khói phốt-pho bay lên.
- **[P0] Làm Mượt Bao Cát Không Đen Đáy & Xóa Khối U Khổng Lồ Trên Bờ Hào (`L94-L124`, `L1954-L1971`):**
  - Thay `BoxGeometry` tách đỉnh trong `createPillowedSandbagGeometry()` bằng **`SphereGeometry(0.32, 10, 7)` hàn đỉnh liên tục** ép dẹt/bo thành hình bao cát chữ nhật phồng tự nhiên (`x*1.0, y*0.36, z*0.56` + bóp nhẹ 2 đầu tai bao) để pháp tuyến mượt liên tục không bao giờ tạo vách đen Oreo!
  - Tại `L1954-L1971`, thay bao cát đơn lẻ to nhô cao bằng các cụm thấp ép chặt sâu vào gờ đất (`y = topY + 0.01`, scale `0.78×0.70×0.78`) và chừa vùng đệm `>= 3.0 m` quanh điểm spawn Hồi 1 để không có cục nâu khổng lồ sát mép ống kính fisheye.
- **[P0] Dựng Lại Đống Lửa Chiến Lũy Hà Nội 1946 (`L1577-L1625`):**
  - Dùng `mats.emberCoalMat` (tro đen + khe hồng `emissiveMap`), hạ chiều cao gò than xuống thấp (`sy * 0.42`), đặt thanh gỗ cháy dở nằm thấp tự nhiên hơn, thêm cụm sprite ngọn lửa kéo dọc (`scale: 0.85 × 1.45`) và 1 sprite khói đen mờ bốc lên!
- **[P0] Cải Tạo Tay Áo/Bàn Tay 1P & Xóa `rimLight` Chói Tường (`L668-L727`):**
  - **Xóa bỏ `rimLight`** trong `weaponRig` (`L724-L726`).
  - Nâng cấp `buildFirstPersonHands`: thêm biến dạng nếp gấp vải dọc thân ống tay áo, làm liền khớp cổ tay xắn gấu, hạ nhẹ vị trí ống tay trái (`y - 0.025`) để khung súng tự nhiên và bớt chiếm đáy màn hình.
- **[P1] Áp Vữa Vàng Pháp Thuộc Hà Nội 1946 (`L1780-L1788`), Sửa Dải Vải Trắng Đánh Đêm (`L459-L465`) & Gom Đèn PointLight Pool (`L2158-L2246`):**
  - Gán `mats.colonialFacadeMat` cho tường mặt tiền phố cổ Hà Nội (`isHanoi && role === 'high_cover_colonial_wall' && tag === 'Brick_Masonry'`).
  - Thu mảnh dải vải trắng đánh đêm sau lưng (`0.028 m`, màu vải ngà `0xc9c2b2`) để không giống dấu `+` y tế.
  - Hạ `mainDirLight.shadow.mapSize` xuống `1024×1024`; gom toàn bộ đèn dầu/đống lửa thành `lightAnchors[]` và chỉ gắn **3 `PointLight` dùng chung (pool)** trong `worldGroup` (giảm từ `14` → `<= 5` PointLight!).

### 4. [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js) — `fps-gameplay-programmer`
- **[P0] Sửa Lỗi Bầu Trời Bình Minh Hồi 4 Bị Ghi Đè Về Đêm Đen (`L1590-L1615`, `L2653-L2657`):**
  - Sửa `L2654-L2657`: Khi `player.currentAct === 4 || player.pos.x >= 95.0`, tính `const dawnBlend = player.currentAct === 4 ? 1.0 : THREE.MathUtils.clamp((player.pos.x - 95.0) / 14.0, 0, 1);` để ngay khi đứng trong khung cửa *Hầm Ngầm* (`x = 113.5`) nhìn ra ngoài, **bầu trời ngoài kia ĐÃ LÀ BÌNH MINH 07/05/1954 MÙ SƯƠNG 6500K** (đổi `lights.skyDome.material.map = mats.skyDawnTex`, tăng `scene.fog.color` lên `0xb2c6d1`, tắt `flareBulb.visible = false`, tăng `hemiLight` sky/ground để mặt bao cát trước cửa có ánh sáng phản xạ sương sớm!).
- **[P0] Sửa Bug Telemetry `Draws: 1` (`L2388`, `L2846-L2850`, `L2871-L2872`):**
  - Lưu `lastWorldDrawCalls = renderer.info.render.calls; lastWorldTriangles = renderer.info.render.triangles;` **NGAY SAU `renderer.render(scene, camera)`** và **TRƯỚC `renderer.render(postScene, postCam)`**, hiển thị `lastWorldDrawCalls` lên `dom.perfReadout` và `window.__P54_DEBUG.getState()`.
- **[P0] Sửa Bug Hardcode Tọa Độ Pháo Sáng Đồi A1 Đè Lên Hà Nội (`L2691-L2699`):**
  - Đọc gốc tọa độ từ `const base = lights.flareBulb.userData.baseOrigin` thay vì ghi cứng `(34.0, 8.8, -41.0)`, đồng thời ẩn pháo sáng khi `dawnBlend > 0.6`.
- **[P0] Tối Ưu Lên `50–60 FPS`, Dùng `HalfFloatType` Cho RenderTarget & Giảm `weaponFillLight` (`L155-L178`, `L226-L228`, `L2722-L2734`):**
  - Khóa `renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.0));` và `renderer.shadowMap.type = THREE.PCFShadowMap;`.
  - Dùng `type: renderer.capabilities.isWebGL2 ? THREE.HalfFloatType : THREE.UnsignedByteType` cho `rt` để giữ nguyên dải sáng HDR trước khi vào `acesFilm()`.
  - Hạ `weaponFillLight` (`L226`) từ `0xadc7dc` / `1.9` / `3.0` xuống ánh sáng đệm ấm nhẹ **`0xc6baa8`, `intensity: 0.42`, `distance: 1.25`** (hết xanh bạc hà tay áo & hết chói tường gạch/bùn sát mặt!).
  - Cập nhật **3 PointLight dùng chung** theo 3 `lightAnchors` gần camera nhất mỗi khung hình.
  - Ẩn `worldInfo.rainLines.visible = (zoneType !== 'dark_interior')` để **tuyệt đối không còn mưa rơi bên trong Hầm Ngầm hay nhà phố có mái che**, giảm số tia mưa xuống `480` với `opacity: 0.14` mảnh dịu hơn.
- **[P2] Dọn Sạch Mã Debug `[LOC_*]` Khỏi Phụ Đề Chiến Trường (`L635`):**
  - Loại bỏ `· [${locId}]` và mã `(CIV-01)` / `(HN46-ALLY)` / `(ALLY-01)` khỏi `dom.subSpeaker.textContent`, thay bằng tên đơn vị/nhân vật tiếng Việt tư liệu gọn sạch.

### 5. [docs/demo/styles.css](file:///d:/projects/game/docs/demo/styles.css) — `spatial-audio-ux-director` / `fps-gameplay-programmer`
- **[P0] Ép Thanh Top Bar Từ 4 Hàng (`~135 px`) Xuống Thanh Mỏng 1–2 Dòng Gọn (`<= 56 px`) & Bỏ `backdrop-filter: blur(10px)` (`L229-L427`):**
  - Xóa `backdrop-filter: blur(10px)` khỏi `.showcase-bar` để giải phóng `8–15 FPS` cho Chrome!
  - Đặt `.bar-primary` thành `flex-wrap: nowrap; padding: 4px 10px; gap: 6px; overflow-x: auto;` với nút gọn (`padding: 3px 8px; font-size: 11px; white-space: nowrap;`), `.bar-telemetry` thành dải mỏng 1 dòng không vỡ (`padding: 2px 10px; font-size: 10.5px; flex-wrap: nowrap; white-space: nowrap;`), thu gọn chiều cao tổng từ `~135 px` xuống **`<= 56 px`**, trả lại gần **`+80 px`** không gian bầu trời chiến trường!

---

## 4. Kết Luận Thẩm Định Cuối Cùng (Loop 1 VETO Gate)

- **Axis 1 (Bodycam Optical & Tech Realism):** `14 / 25` (`56.0%`) — **FAIL**
- **Axis 2 (Photogrammetry & Visual Fidelity):** `9 / 25` (`36.0%`) — **FAIL**
- **Axis 3 (1946–1954 Historical Authenticity & Soul):** `13 / 20` (`65.0%`) — **FAIL**
- **Axis 4 (Gameplay Depth & Diegetic UX / Comfort):** `10 / 15` (`66.7%`) — **FAIL**
- **Axis 5 (Engineering Completeness & `$0.00` Cloud Discipline):** `9 / 15` (`60.0%`) — **FAIL**
- **TOTAL: `55 / 100`** (`< 90`, `5/5` trục `< 80%`)

**`REALISM_VERDICT: REJECT`**

*Khóa cổng Loop 1. Yêu cầu hoàn tất toàn bộ danh sách sửa chữa gắn tệp trên (`shaders.js`, `textures.js`, `worldBuilder.js`, `main.js`, `styles.css`), chạy lại bản dựng Chrome trực tiếp và nộp 3 ảnh chụp Loop 2 mới kèm số đo `FPS >= 50` và `Draws` thật để thẩm định lại từng pixel.*
