# Project: 54 — Báo Cáo Thẩm Định Độc Lập Pixel-by-Pixel (Playable Dual-Theater WebGL2 — Loop 2)

| Thông Tin Kiểm Định | Chi Tiết Xác Minh Trực Tiếp (Live Chrome Evidence — Loop 2 vs Loop 1) |
| :--- | :--- |
| **Chuyên gia Thẩm định Độc lập** | `bodycam-realism-evaluator` *(Independent Realism & 1946–1954 Historical VETO Gatekeeper)* |
| **Đối tượng Thẩm định** | Bản dựng chơi trực tiếp WebGL2 Dual-Theater (`docs/demo/`: **Hà Nội 19/12/1946** & **Đồi A1 06–07/05/1954**) — **Loop 2** |
| **3 Ảnh Chụp Trực Tiếp Loop 2 Đã Soi Từng Pixel** | • **Shot 1 (Đồi A1 Hồi 1 — Hào Đêm Ướt):** [final_step_56.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_56.png) (`FPS: 30 \| Draws: 847 \| Prims: 155 \| EV100: -1.4`)<br>• **Shot 2 (Hà Nội 1946 — Phố Cổ CQB):** [final_step_62.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-45cd-98c4-99a410753431/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_62.png) (`FPS: 24 \| Draws: 719 \| Prims: 136 \| EV100: 3.1`)<br>• **Shot 3 (Đồi A1 Hồi 4 — Hầm Ngầm → Bình Minh Đỉnh A1):** [final_step_71.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_71.png) (`FPS: 30 \| Draws: 216 \| Prims: 155 \| EV100: -1.9`) |
| **Mã Nguồn Đã Đối Chiếu Tận Gốc** | [shaders.js](file:///d:/projects/game/docs/demo/shaders.js), [textures.js](file:///d:/projects/game/docs/demo/textures.js), [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js), [main.js](file:///d:/projects/game/docs/demo/main.js), [styles.css](file:///d:/projects/game/docs/demo/styles.css), [blockout-coordinates.json](file:///d:/projects/game/docs/demo/data/blockout-coordinates.json) |
| **Tiến Độ So Với Loop 1** | **Loop 1:** `55 / 100` (`REJECT`) → **Loop 2:** **`69 / 100`** (**`+14 điểm`** — bước nhảy thật sự rõ rệt về gamma sRGB, Bình Minh 07/05, đống lửa, pháo sáng có dây dù, tay áo 1P & thanh Top Bar 1 dòng) |
| **Ngày Thực hiện** | `2026-12-12` |
| **Ngưỡng Đạt Cổng VETO** | Tổng **`>= 90 / 100`** VÀ **cả 5 trục đều `>= 80%`** |
| **KẾT LUẬN THẨM ĐỊNH LOOP 2** | **`REALISM_VERDICT: REJECT`** *(Tổng **`69 / 100`** — còn **`4/5` trục dưới `80%`**, vẫn tồn tại **8 lỗi P0** & **4 lỗi P1** cản trở trực tiếp chất ảnh tư liệu Bodycam `>= 90/100`!)* |

---

## 1. Bảng Điểm Định Lượng 5 Trục — Playable Loop 2 vs Loop 1 (0–100)

| Trục Đánh Giá (Evaluation Axis) | Loop 1 | Loop 2 | Chênh Lệch | Điểm Tối Đa | Tỷ Lệ Loop 2 | Ngưỡng (`>= 80%`) | Trạng Thái |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Axis 1 — Bodycam Optical & Tech Realism** *(Linear→sRGB, ACES, Dark-to-Bright Doorway Contrast, Auto-Exposure, Rain Occlusion, HalfFloat HDR, 50–60 FPS)* | 14 | **17** | `+3` | 25 | **`68.0%`** | `>= 20.0` | **REJECT** |
| **Axis 2 — Photogrammetry & Visual Fidelity** *(SkyDome fBm Clouds, Organic Mountains, Non-Repeating Colonial Plaster, Wrinkled Burlap Sandbags, Matte Laterite Clay, Silhouette Realism)* | 9 | **15** | `+6` | 25 | **`60.0%`** | `>= 20.0` | **REJECT** |
| **Axis 3 — 1946–1954 Historical Authenticity & Emotional Soul** *(Không khí Hà Nội 1946 / Đồi A1 1954, quân phục & IFF chuẩn sử, sạch mã debug `[LOC_*]` khỏi phụ đề, 100% IP gốc)* | 13 | **15** | `+2` | 20 | **`75.0%`** | `>= 16.0` | **REJECT** |
| **Axis 4 — Gameplay Depth & Diegetic UX / Comfort** *(Top Bar 1 dòng gọn gàng, Dual-Theater, 5 vũ khí lịch sử, Comfort/FPS chống say chuyển động, PointerLock an toàn)* | 10 | **12** | `+2` | 15 | **`80.0%`** | `>= 12.0` | **PASS** |
| **Axis 5 — Engineering Completeness & `$0.00` Cloud Discipline** *(Draw Calls `<= 220`, Merged Soldiers & Static Batches, Dynamic 3-Light Pool, Safe PointerLock Promise, `$0.00` CC0)* | 9 | **10** | `+1` | 15 | **`66.7%`** | `>= 12.0` | **REJECT** |
| **TỔNG ĐIỂM (TOTAL)** | **55** | **69** | **`+14`** | **100** | **`69.0%`** | **`>= 90%` & All Axes `>= 80%`** | **`REJECT`** |

---

## 2. Ghi Nhận Các Bước Tiến Thực Chất Đạt Được Ở Loop 2 (Verified Pixel Wins)

Trước khi mổ xẻ các lỗi còn lại, cần ghi nhận khách quan **9 cải thiện thật sự** nhìn thấy rõ trên 3 ảnh chụp Chrome Loop 2 so với Loop 1 (`55/100`):
1. **Chuẩn hóa Linear → sRGB (`linearToSRGB` IEC 61966-2-1 trong [shaders.js](file:///d:/projects/game/docs/demo/shaders.js#L73-L78)):** Xóa sổ tình trạng nghiền toàn bộ midtone/bóng tối thành đen tuyền `#000000`; đường đá cuội Hà Nội, chiến lũy gỗ bánh xe xích lô bên phải (Shot 2), tường gạch cửa hầm (Shot 3) và ván lót hào (Shot 1) đều đã hiện rõ chi tiết vật liệu.
2. **Bình Minh 07/05/1954 Hồi 4 ([final_step_71.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_71.png)):** Không còn lỗi bị ép về bầu trời đêm đen kịt; khung cửa đã mở ra bầu trời sương sớm 6500K sáng dịu trên đỉnh Đồi A1 và cột cờ đỏ sao vàng.
3. **Thanh Top Showcase Bar 1 dòng ([styles.css](file:///d:/projects/game/docs/demo/styles.css#L232-L278)):** Co từ 4 tầng (~135 px) xuống thanh mỏng 1 dòng gọn gàng, trả lại không gian bầu trời chiến trường thoáng đãng.
4. **Dù Pháo Sáng có 8 dây dù & vị trí đúng cho cả 2 chiến trường ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2353-L2453)):** Chiếc "đĩa bay UFO trắng" đã biến mất, thay bằng tán dù khaki có gân múi, 8 sợi dây treo nối xuống ống pháo kim loại và đặt cân giữa đại lộ Hà Nội 1946 lẫn hào Đồi A1.
5. **Đống lửa chiến lũy Hà Nội 1946 ([final_step_62.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_62.png)):** Xóa sạch khối nón "phô mai vàng N64", thay bằng gò tro đen có khe than hồng phát sáng, củi cháy xếp chéo và lưỡi lửa uốn cong bốc lên tự nhiên.
6. **Tay áo & bàn tay góc nhìn thứ nhất ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L681-L740)):** Xóa sạch ống nhựa xanh bạc hà & ngón tay đất nặn; thay bằng vải ô-liu tối có nếp gấp tự nhiên và da tay sạm bụi chiến trường.
7. **Bao cát không còn bị đen đáy kiểu "bánh Oreo" & xóa khối nấm khổng lồ sát ống kính Shot 1.**
8. **Xóa vệt phản chiếu gương hình trứng trắng trên đường phố Hà Nội** nhờ bỏ `clearcoat` khỏi `cobbleFloorMat`/`puddleMat`.
9. **Sửa lỗi Telemetry `Draws: 1` ([main.js](file:///d:/projects/game/docs/demo/main.js#L3008-L3018)):** Báo cáo số Draw Calls thật (`847 / 719 / 216`), phơi bày chính xác nút thắt cổ chai hiệu năng.

---

## 3. Mổ Xẻ Thẳng Thắn Từng Lỗi Thị Giác & Kỹ Thuật Còn Tồn Đọng (Why Loop 2 Is STILL `69/100 REJECT`)

Dù đã tiến bộ `+14 điểm`, chỉ cần nhìn lướt 3 ảnh chụp Chrome Loop 2 cũng thấy ngay **những khuyết tật đồ họa giả/low-poly và nút thắt hiệu năng quá rõ ràng**, chưa thể chạm ngưỡng tư liệu *Bodycam* `>= 90/100`:

### 1. [P0] Đỉnh Núi Tam Giác Low-Poly Kiểu "Kim Tự Tháp Ai Cập" Ở Chân Trời Bình Minh Hồi 4 (Shot 3)
- **Bằng chứng pixel ([final_step_71.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_71.png)):** Ngay phía sau bờ bao cát và cột cờ đỉnh Đồi A1, **hai hình chóp tam giác xám nhọn hoắt như Kim tự tháp Giza** đâm thẳng lên nền trời bình minh mờ sương! Đây là chi tiết phá vỡ ảo giác ảnh thực ngay lập tức trên khung hình cao trào cảm xúc nhất của game!
- **Nguyên nhân gốc trong mã nguồn:** [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1608-L1615) dựng 18 ngọn núi lòng chảo Mường Thanh bằng **`new THREE.ConeGeometry(28 + (i % 4) * 10, 24 + (i % 5) * 9, 7)`** — hình nón 7 cạnh đỉnh nhọn trơn phẳng (lại còn tốn **18 draw calls** riêng lẻ!).
- **Biện pháp sửa chính xác (`photoreal-tech-artist`):**
  - Xóa hoàn toàn vòng lặp 18 `ConeGeometry` tại [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1608-L1615).
  - Thay bằng **2 dải núi vành đai liên tục dạng ống trụ mở (`CylinderGeometry(118, 126, 26, 96, 6, true)` và lớp xa hơn `radius = 138m`)** biến dạng đường sống núi bằng đa tần sóng fBm mềm mại (dãy núi đá vôi/đất Tây Bắc uốn lượn thoai thoải, tuyệt đối không có chóp nhọn!), gắn `vertexColors: true` chuyển mượt từ màu sương thung lũng (`#a8bcc8`) ở chân núi lên xám lam mờ (`#536b7a`) ở đỉnh và bật `fog: true`. Vừa đạt độ chân thực phong cảnh Mường Thanh, vừa giảm từ **18 → 2 draw calls**!

### 2. [P0] Mây Trên SkyDome Là Các Vệt Hình Bầu Dục Phẳng Viền Cứng (Cả 3 Ảnh!)
- **Bằng chứng pixel (`final_step_56.png`, `final_step_62.png`, `final_step_71.png`):** Nhìn lên bầu trời đêm ở Shot 1 & Shot 2 và bầu trời bình minh ở Shot 3: toàn bộ mây hiện ra như **hàng chục hình bầu dục (`ellipse`) xanh-xám bán trong suốt viền cắt sắc lẹm chồng lên nhau như sơ đồ Venn vẽ bằng PowerPoint**!
- **Nguyên nhân gốc trong mã nguồn:** [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L80-L91) (đêm) và [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L113-L125) (bình minh) vẽ mây bằng vòng lặp `ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); ctx.fill();` với màu phẳng `rgba(...)`, hoàn toàn không có làm mềm biên hay nhiễu khí quyển fBm!
- **Biện pháp sửa chính xác (`photoreal-tech-artist`):**
  - Viết hàm nhiễu giá trị tuần hoàn theo trục ngang (`tileable 2D value-noise fBm` 4–5 quãng tám, khớp mượt `x=0` với `x=width` để không lộ vết cắt trên hình cầu SkyDome!) trong `synthesizeEnvironmentMap()` tại [textures.js](file:///d:/projects/game/docs/demo/textures.js#L38-L137).
  - Ghi trực tiếp trường mật độ mây `ImageData` mềm mại với chuyển sắc `smoothstep`, co dãn phối cảnh dần theo chân trời (`y -> 256`), ánh viền bạc/vàng hắt nhẹ dưới đáy mây (đêm) và dải sương mù tầng cao tản sáng mềm (bình minh 07/05) — xóa vĩnh viễn mọi hình bầu dục hoạt hình!

### 3. [P0] Vết Bóc Vữa Nâu Dạng "Hạt Đậu / Dấu Chân" Lặp Máy Móc Dọc Hai Dãy Phố Cổ Hà Nội 1946 (Shot 2)
- **Bằng chứng pixel ([final_step_62.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_62.png)):** Dọc toàn bộ mặt tiền vàng đất hai bên phố cổ, **cùng một cụm 2 đốm bầu dục nâu sẫm dính nhau (nhìn như dấu chân / củ lạc)** lặp đi lặp lại đều tăm tắp **8–10 lần** như giấy dán tường công nghiệp! Phía cuối phố bên trên mái nhà còn nhô lên **2 khối hộp đen trơn phẳng (`skylineSpecs`)** vô hồn!
- **Nguyên nhân gốc trong mã nguồn:**
  - [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L506-L531) đóng cứng 5 mảng bóc vữa bầu dục đậm màu (`rgba(116, 86, 62, 0.65)`) vào duy nhất 1 tấm texture `512×512`, rồi [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1938) lặp nó mỗi `3.2 m` suốt chiều dài `54 m` mặt phố!
  - [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1562-L1578) dựng đường chân trời Hà Nội bằng 8 `BoxGeometry` đen phẳng không mái ngói, không cửa sổ!
- **Biện pháp sửa chính xác (`photoreal-tech-artist`):**
  - Trong [textures.js](file:///d:/projects/game/docs/demo/textures.js#L453-L553): **XÓA SẠCH khối vòng lặp 5 đốm bầu dục bóc vữa (`L506-L531`)** khỏi texture tường lặp; thay bằng bề mặt vữa vôi vàng đất Pháp thuộc mịn nhiễu đa tần không lặp dấu nhận diện, vệt nước mưa rêu ẩm mảnh mềm (`alpha 0.04–0.11`), chỉ gờ chân tường nhẹ và kết hợp `normalMap: pbrBrick.normalMap` (`normalScale: 0.16`) để có hạt vữa thật.
  - Trong [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2171-L2228): Phá vỡ chiều dài đơn điệu của tường nhà phố bằng **1 `InstancedMesh` cột bổ trụ / mạch phân lô *nhà ống* phố cổ cách nhau mỗi `4.5–5.5 m`** + khung cửa vòm gỗ xanh & diềm mái ngói, và thay 8 khối hộp `skylineSpecs` (`L1562-L1578`) thành các dãy nhà bóng mờ có **mái dốc ngói âm dương + vệt khe đèn dầu mờ hắt qua cửa chớp**!

### 4. [P0] Bao Cát Đều Tăm Tắp Nhẵn Bóng Như "Ổ Bánh Mì / Bánh Hotdog" Thiếu Nếp Vải Bố & Biến Thiên Màu Bùn (Shot 2 & Shot 3)
- **Bằng chứng pixel ([final_step_71.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_71.png) chính giữa, [final_step_62.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_62.png) bên trái):** Hàng bao cát ngay giữa khung cửa Hồi 4 và chiến lũy trái Hà Nội trông giống **hàng chục ổ bánh mì sữa / bánh mì hotdog nhẵn mịn màu nâu kem giống hệt nhau**, mỗi bao có vệt bóng mịn chạy ngang đỉnh lưng mà gần như không thấy thớ vải bố sần hay vết bùn lấm!
- **Nguyên nhân gốc trong mã nguồn:**
  - [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L94-L137): `createPillowedSandbagGeometry()` tạo hình siêu elipsoid toán học **trơn nhẵn 100% không có độ nhăn nếp vải, không lõm bụng, không có tai túm đầu bao**, UV kéo giãn (`* 1.9` với `pbrHessian` repeat `1×1`) khiến vân sợi đay `hessian_230` bị mờ mất ở tầm mắt `3–5 m`!
  - [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L337-L368): Bảng màu `tints` quá đồng đều (`0xd4c3a7`–`0xffffff`, chênh lệch rất ít) và góc xoay lệch quá nhỏ (`±0.05 rad`), trong khi [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L787-L796) để `normalScale: 0.52`, `roughness: 0.93`, `color: 0x9e8b6d` còn quá sáng/mịn dưới ánh bình minh.
- **Biện pháp sửa chính xác (`photoreal-tech-artist`):**
  - Nâng cấp `createPillowedSandbagGeometry()` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L94-L137)): tăng lên `14×9` phân đoạn, điêu khắc thêm **nhiễu lồi lõm túi đất, đường gờ may biên, độ xẹp mặt tiếp xúc trên/dưới (ép chặt chồng lên nhau thay vì khe tròn bánh mì) và 2 đầu tai túm dây buộc**; tăng hệ số UV lên `* 3.2`!
  - Mở rộng `tints` trong `packSandbagsIntoBox()` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L337-L368)) sang dải rộng **vải bố khô ngả xám – kaki ẩm – bùn đất đỏ Tây Bắc – sạm khói pháo** (`[0xcab99b, 0xb59f7e, 0x9b8668, 0x866d54, 0x745d48, 0xa8967a, 0xd4c5aa]`), tăng độ lệch hữu cơ (`rx/rz: ±0.10`, `ry: ±0.18`, `sx/sy/sz: 0.86..1.16`, xen vài bao quay đầu ngang).
  - Trong [textures.js](file:///d:/projects/game/docs/demo/textures.js#L622, L787-L796): tăng `pbrHessian` repeat `(2, 2)`, đẩy `sandbagMat.normalScale` lên `(0.95, 0.95)`, `roughness: 0.98`, `envMapIntensity: 0.16`, `color: 0x847258`.

### 5. [P0] Nội Thất Hầm Ngầm Hồi 4 Quá Sáng, Làm Mất Tương Phản Tối-Đen → Lóa Sáng Bình Minh Của Bodycam (Shot 3)
- **Bằng chứng pixel ([final_step_71.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_71.png)):** Dù đang đứng bên trong *Hầm Ngầm tối đen* (`EV100: -1.9`), hai vách tường gạch hai bên khung cửa lại **sáng trưng đều tăm tắp như đứng ngoài trời**, hoàn toàn triệt tiêu hiệu ứng khung hầm tối om tương phản gắt với ánh bình minh 6500K bên ngoài — linh hồn quang học của *Bodycam* / *Unrecord*!
- **Nguyên nhân gốc trong mã nguồn (3 lỗi cộng hưởng):**
  1. [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L227): Đèn gắn camera `weaponFillLight` **VẪN GIỮ NGUYÊN `new THREE.PointLight(0xadc7dc, 1.9, 3.0, 1.4)`** (chưa hề giảm theo yêu cầu Loop 1!), chiếu thẳng vào 2 bờ tường gạch cách mặt chỉ `0.85 m`!
  2. [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2508-L2509): `dawnExitFlood` (`intensity: 66`, `distance: 44`, **không đổ bóng!**) đặt ngay sát cửa `x = 116.2` nên ánh sáng xuyên thẳng qua mái & vách gạch rọi sáng bừng bên trong hầm!
  3. [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L1651-L1665): `applyHillA1DawnLighting(1.0)` đẩy `hemiLight.intensity = 1.85` (ánh sáng môi trường toàn cục không bị mái hầm chắn!) phủ sáng đều vào toàn bộ nội thất hầm ngầm.
- **Biện pháp sửa chính xác (`fps-gameplay-programmer` & `photoreal-tech-artist`):**
  - Hạ `weaponFillLight` tại [main.js](file:///d:/projects/game/docs/demo/main.js#L227) từ `(0xadc7dc, 1.9, 3.0, 1.4)` xuống `(0xc6b8a4, 0.34, 1.15, 2.0)`.
  - Tạo vật liệu gạch hầm ẩm sẫm riêng (`bunkerBrickMat`: `color: 0x38302a`, `roughness: 0.96`, `envMapIntensity: 0.05`) trong [textures.js](file:///d:/projects/game/docs/demo/textures.js#L799-L808) và áp cho mọi khối `id.startsWith('A4_Bunker_')` trong [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1940-L1953).
  - Hạ `dawnExitFlood` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2508-L2509)) xuống `intensity: 26, distance: 22` và dịch ra ngoài tới `x = 119.5` (chỉ hắt lên bao cát & sườn đỉnh, không lọt vào hầm).
  - Trong [main.js](file:///d:/projects/game/docs/demo/main.js#L1651-L1669, L2754-L2761): Khi `zoneType === 'dark_interior'`, kéo mượt `hemiLight.intensity` xuống `0.48` trong khi giữ `skyDome` & ngoại cảnh ngoài cửa sáng rực `mainDirLight: 2.8`, để khung cửa hầm thật sự tạo đường viền tối sâu kịch tính mở ra biển mây bình minh!

### 6. [P0] Điểm Cháy Sáng Vàng Chói Trên Hai Vách Đất Sét Hào Hồi 1 (Shot 1) & Bóng Lưng Dân Công Bị Cứng Đen
- **Bằng chứng pixel ([final_step_56.png](file:///C:/Users/nguye/.gemini/antigravity/brain/84bbf6e0-9176-49a5-a21f-891f244c6eb7/browser_evidence/d5b9c62a-5bb8-45cd-98c4-99a410753431/final_step_56.png)):** Ngay hai bên vách chiến hào sát mặt camera có **hai mảng loang phản xạ vàng chói như đồng mạ/giấy bạc** cháy mất chất đất sét đỏ Tây Bắc; trong khi chiến sĩ Dân Công phía trước có thân sau đen bệt gần như mất khối, chân đứng thẳng đơ song song với 2 chấm mũi giày lóe trắng bất tự nhiên!
- **Nguyên nhân gốc trong mã nguồn:**
  - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L227): `weaponFillLight` (`intensity: 1.9, distance: 3.0`) rọi cận cảnh trực diện vào 2 vách đất cách `0.75 m`!
  - [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2493): Đèn dầu Hồi 1 (`[14.6, 2.45, -40.85, 14, 15]`) đặt quá gần điểm spawn (`x=10.5`) trong hành lang hẹp `1.5 m`, kết hợp `pbrMud03.roughnessMap` ([textures.js](file:///d:/projects/game/docs/demo/textures.js#L775-L784)) có các vệt roughness thấp (`~0.25–0.40`) tạo loang bóng vàng nhựa trên vách đất thẳng đứng!
  - [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L947-L957): `vietMinhCloth` dùng màu nền quá tối `#353823` nhân tiếp với `color: 0xa89e88` → thành gần đen kịt khi ngược sáng đèn dầu!
- **Biện pháp sửa chính xác (`photoreal-tech-artist` & `fps-gameplay-programmer`):**
  - Giảm `weaponFillLight` xuống `intensity: 0.34, distance: 1.15` ([main.js](file:///d:/projects/game/docs/demo/main.js#L227)).
  - Trong [textures.js](file:///d:/projects/game/docs/demo/textures.js#L775-L784): Với vách đất đào thẳng đứng `clayWallMat`, **không gắn trực tiếp `pbrMud03.roughnessMap` có vùng bóng ướt quá thấp** — đặt `roughness: 0.94` (hoặc remap roughnessMap vào dải `0.80–0.96`), `normalScale: (0.36, 0.36)`, `color: '#6b4433'`, `envMapIntensity: 0.12` để vách đất đỏ ẩm lì tự nhiên không bao giờ lóe vàng chói!
  - Giảm cường độ đèn dầu Hồi 1 ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2493)) từ `14` → `6.5` (`distance: 11, decay: 2.0`), dời ra `x = 16.5`; giảm `flareLight` Hồi 1 ([main.js](file:///d:/projects/game/docs/demo/main.js#L2801)) xuống `52`.
  - Nâng sắc độ `vietMinhCloth` ([textures.js](file:///d:/projects/game/docs/demo/textures.js#L947)) lên `#4f583a` (vải kaki-ô-liu thực tế, không bị thành đen đặc!), hạ độ bóng `bootLeatherMat` (`roughness: 0.82, envMapIntensity: 0.25`, [textures.js](file:///d:/projects/game/docs/demo/textures.js#L1010-L1015)) để mũi giày không lóe sáng trắng, và tạo dáng đứng chùng gối nhẹ hữu cơ cho Dân Công.

### 7. [P0] Draw Calls Quá Cao (`847` Shot 1, `719` Shot 2) & Tốc Độ Khung Hình Vẫn Kẹt `24–30 FPS`!
- **Bằng chứng pixel:** Shot 1: **`FPS: 30 | Draws: 847`**, Shot 2: **`FPS: 24 | Draws: 719`**, Shot 3: **`FPS: 30 | Draws: 216`** — chưa đạt mục tiêu **`50–60 FPS`** & **`Draws <= 220`**!
- **Nguyên nhân gốc đã kiểm đếm chính xác trong mã nguồn:**
  1. [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L380-L675): Hàm `buildArticulatedSoldierMesh()` tạo tới **`41 THREE.Mesh` riêng lẻ cho MỖI người lính**! Với 16–18 lính/đồng đội sinh ra từ `aiCombat.js`, chỉ riêng lính đã ngốn **~600–740 draw calls** khi lọt vào khung nhìn!
  2. [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1916-L1970): Toàn bộ `~136–155` khối hình học tĩnh (tường đất, sàn hào, tường gạch, mặt tiền phố cổ, phào chỉ) đều tạo `new THREE.Mesh()` rời rạc thay vì gộp nhóm theo vật liệu (`mergeGeometriesSimple`).
  3. **Các mục tối ưu Loop 1 chưa được áp dụng hết trong `main.js` & `styles.css`:**
     - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L160, L2265): `pixelRatio` vẫn là **`1.25`** (`1.56×` số pixel) thay vì khóa `1.0`.
     - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L164): vẫn dùng `THREE.PCFSoftShadowMap` nặng thay vì `THREE.PCFShadowMap`.
     - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L178): `rt` vẫn thiếu `HalfFloatType` (WebGL2 HDR).
     - [docs/demo/styles.css](file:///d:/projects/game/docs/demo/styles.css#L241-L242): vẫn giữ **`backdrop-filter: blur(5px)`** trên `.showcase-bar`.
     - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L2807-L2817): `pooledLights` đã khởi tạo trong `worldBuilder.js` nhưng **chưa hề có logic chọn động 3 `lightAnchors` gần camera nhất mỗi khung hình** trong `main.js`!
     - [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L2879-L2891): `rainLines` vẫn cập nhật CPU mỗi khung hình và **chưa ẩn khi `zoneType === 'dark_interior'` hoặc Hồi 4 Bình Minh**!
- **Biện pháp sửa chính xác (`photoreal-tech-artist` & `fps-gameplay-programmer`):**
  - **Gộp mesh từng bộ phận trong `buildArticulatedSoldierMesh()` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L380-L675)):** Dùng `mergeGeometriesSimple()` gộp các khối cùng vật liệu bên trong từng khớp động (`leg` từ 5 → 2 mesh, `torso` từ 11 → 3 mesh, `head` từ 8 → 2 mesh, `arm` từ 5 → 2 mesh, `gun` từ 7 → 2 mesh) — giảm mỗi lính từ **41 → ~11 draw calls** (tiết kiệm tức thì **~500 draw calls**!).
  - **Gộp tĩnh theo vật liệu trong `buildTheaterWorld()` ([worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1916-L1970)):** Gom toàn bộ primitive tĩnh không vỡ (`clayWallMat`, `mudFloorMat`, `brickMasonryMat`, `bunkerBrickMat`, `colonialFacadeMat`, `cobbleFloorMat`, `colonialStoneMat`, `skylineMat`) thành **1 `THREE.Mesh` duy nhất mỗi vật liệu** (giữ nguyên toàn bộ `wallColliders`/`floorBoxes`) — kéo tổng draw calls cả 3 cảnh xuống **`<= 180–220`**!
  - Trong [main.js](file:///d:/projects/game/docs/demo/main.js#L160-L180, L2265, L2879-L2891): Khóa `pixelRatio = 1.0`, dùng `THREE.PCFShadowMap`, thêm `type: renderer.capabilities.isWebGL2 ? THREE.HalfFloatType : THREE.UnsignedByteType` cho `rt`, cập nhật động `pooledLights` theo 3 anchor gần camera nhất, tắt `rainLines.visible` trong `dark_interior` và Hồi 4 Bình Minh, và xóa `backdrop-filter: blur(5px)` khỏi [styles.css](file:///d:/projects/game/docs/demo/styles.css#L241-L242).

### 8. [P0] Lỗi Chưa Bắt Ngoại Lệ `WrongDocumentError` Khi Gọi `canvas.requestPointerLock()` Trong Webview Nhúng (`main.js:2030`)
- **Bằng chứng mã nguồn ([docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L2024-L2031)):**
  ```js
  function enterFPSPlay() {
    ...
    canvas.requestPointerLock?.();
  }
  ```
  Từ Chrome 105+, `Element.requestPointerLock()` trả về một **`Promise`**. Khi người dùng bấm chơi trong webview nhúng, iframe sandbox hoặc trình duyệt tự động kiểm thử, lệnh này reject bất đồng bộ với **`DOMException: WrongDocumentError`** (hoặc `SecurityError`/`NotAllowedError`) không được bắt lỗi, bắn đỏ console!
- **Biện pháp sửa chính xác (`fps-gameplay-programmer`):**
  - Bọc `canvas.requestPointerLock()` tại [main.js](file:///d:/projects/game/docs/demo/main.js#L2024-L2031) bằng kiểm tra `canvas?.isConnected && document.visibilityState === 'visible'` + `try { const p = canvas.requestPointerLock(); if (p?.catch) p.catch(() => { /* fallback sang drag-look an toàn */ }); } catch (_) {}`, đảm bảo **0 lỗi console / 0 unhandled rejection** trong mọi webview nhúng!

### 9. [P1] Rò Rỉ Mã Debug `[LOC_VI_*]` & `(CIV-01)` Trên Phụ Đề Cả 3 Ảnh + Dấu `+` Trắng Sau Lưng Lính Vẫn Giống Biểu Tượng Y Tế
- **Bằng chứng pixel (cả 3 ảnh):**
  - Shot 1: `DAN CONG 1 (CIV-01) · [LOC_VI_P0_01]`
  - Shot 2: `BARRICADE LOOKOUT (HN46-ALLY) · [LOC_VI_HN46_02]`
  - Shot 3: `TUNG (ALLY-01) · [LOC_VI_B3_03]`
  - Shot 1 & Shot 2 (lính bên phải Shot 2): Dấu `+` trắng cân đối (`crossV`/`crossH`, [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L472-L478)) trên ba-lô lính Việt Minh vẫn nhìn như dấu Chữ Thập Trắng / cờ Thụy Sĩ!
  - Shot 2: Tay áo 1P cầm Sten Mk II ở Hà Nội 1946 vẫn dùng vải xanh ô-liu 1954 thay vì nâu chàm/xám sẫm *áo trấn thủ* Tự Vệ Thành 1946.
- **Biện pháp sửa chính xác (`fps-gameplay-programmer` & `photoreal-tech-artist`):**
  - Tại [main.js](file:///d:/projects/game/docs/demo/main.js#L638): Xóa hẳn `· [${locId}]`, lọc sạch hậu tố `(CIV-01)`/`(HN46-ALLY)`/`(ALLY-01)` và hiển thị tên tiếng Việt tư liệu chuẩn (*Dân Công Hỏa Tuyến*, *Tự Vệ Phố Hàng Đào*, *Tiểu Đội Trưởng Tùng*).
  - Tại [worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L472-L479): Thay chữ thập `+` bằng **1 dải vải mộc màu ngà bụi (`0xbdb49f`) buộc ngang hoặc chéo trên nắp ba-lô** (chuẩn dấu hiệu đánh đêm lịch sử 1946–1954, không bao giờ gây nhầm dấu y tế!).
  - Bổ sung đổi màu tay áo 1P theo chiến trường: nâu chàm *áo trấn thủ* ở Hà Nội 1946, kaki-ô-liu bùn ở Đồi A1 1954.

---

## 4. Ma Trận Phân Công Sửa Chữa Bắt Buộc Cho Loop 3 (File-Pinned Remediation Checklist)

| # | Mức Độ | Tệp Mục Tiêu | Chuyên Gia Phụ Trách | Hạng Mục Sửa Bắt Buộc Để Đạt `>= 90/100` |
| :-: | :-: | :--- | :--- | :--- |
| 1 | **P0** | [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1608-L1615) | `photoreal-tech-artist` | Thay 18 `ConeGeometry(..., 7)` kim tự tháp bằng 2 dải núi lòng chảo Mường Thanh fBm uốn lượn mềm + gradient sương mù (`vertexColors`, `fog: true`). |
| 2 | **P0** | [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L38-L137) | `photoreal-tech-artist` | Thay vòng lặp `ctx.ellipse` viền cứng bằng trường mây fBm tuần hoàn 2D (`ImageData`, 4–5 octaves) tự nhiên cho cả bầu trời đêm & bình minh 07/05. |
| 3 | **P0** | [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L453-L553), [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1562-L1578, L2171-L2228) | `photoreal-tech-artist` | Xóa 5 đốm bầu dục bóc vữa lặp trên `colonialFacadeMat`; thêm `InstancedMesh` bổ trụ chia lô *nhà ống* Hà Nội 1946 mỗi `4.5–5.5 m` & thay 8 hộp đen `skylineSpecs` bằng dãy nhà mái ngói có khe đèn dầu mờ. |
| 4 | **P0** | [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L94-L137, L322-L370), [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L622, L787-L796) | `photoreal-tech-artist` | Điêu khắc nếp nhăn vải bố, tai túm, mặt ép phẳng cho bao cát (`UV * 3.2`); tăng `pbrHessian` repeat `(2,2)`, `normalScale (0.95, 0.95)`, `roughness 0.98`, mở rộng dải màu bùn-bố đa dạng (hết "bánh mì hotdog" đều tăm tắp!). |
| 5 | **P0** | [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L227, L1651-L1669, L2754-L2761), [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L1940-L1953, L2508-L2510), [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L799-L808) | `fps-gameplay-programmer` & `photoreal-tech-artist` | Hạ `weaponFillLight` xuống `(0xc6b8a4, 0.34, 1.15, 2.0)`; tạo `bunkerBrickMat` sẫm ẩm riêng cho `A4_Bunker_*`; dời & hạ `dawnExitFlood` ra `x=119.5` (`intensity: 26`); hạ `hemiLight` xuống `0.48` khi ở `dark_interior` để phục hồi tương phản tối-đậm → bình minh chói lòa! |
| 6 | **P0** | [docs/demo/textures.js](file:///d:/projects/game/docs/demo/textures.js#L775-L784, L947-L980, L1010-L1015), [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L2492-L2497), [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L2800-L2802) | `photoreal-tech-artist` & `fps-gameplay-programmer` | Chuyển `clayWallMat` sang đất sét đỏ ẩm lì (`roughness 0.94`, không gắn `roughnessMap` bóng nhựa, `normalScale 0.36`, `#6b4433`), hạ đèn dầu Hồi 1 xuống `6.5` ở `x=16.5`, nâng nhẹ `vietMinhCloth` lên `#4f583a` & hạ bóng giày. |
| 7 | **P0** | [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L380-L675, L1916-L1970), [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L160-L180, L2265, L2807-L2817, L2879-L2891), [docs/demo/styles.css](file:///d:/projects/game/docs/demo/styles.css#L241-L242) | `photoreal-tech-artist` & `fps-gameplay-programmer` | Gộp sub-mesh người lính từ `41 → ~11` draw calls + gộp static world mesh theo vật liệu để đưa **Draws `<= 220`**; khóa `pixelRatio = 1.0`, dùng `PCFShadowMap`, bật `HalfFloatType` cho `rt`, bỏ `backdrop-filter: blur(5px)`, kích hoạt động 3-light `pooledLights`, ẩn `rainLines` trong `dark_interior` & Act 4 Dawn → đạt **`50–60 FPS`**! |
| 8 | **P0** | [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L2024-L2031) | `fps-gameplay-programmer` | Bọc an toàn `canvas.requestPointerLock()` bằng `isConnected` + `try/catch` + `.catch()` chống `WrongDocumentError` unhandled rejection trong webview nhúng. |
| 9 | **P1** | [docs/demo/main.js](file:///d:/projects/game/docs/demo/main.js#L634-L645), [docs/demo/worldBuilder.js](file:///d:/projects/game/docs/demo/worldBuilder.js#L472-L479) | `fps-gameplay-programmer` & `photoreal-tech-artist` | Xóa sạch `[LOC_*]` & `(CIV-01)`/`(HN46-ALLY)`/`(ALLY-01)` khỏi phụ đề tiếng Việt; thay dấu `+` trắng trên ba-lô bằng dải vải đánh đêm buộc ngang/chéo màu ngà bụi `0xbdb49f`. |

---

## 5. Kết Luận Thẩm Định Cuối Cùng (Loop 2 VETO Gate)

- **Axis 1 (Bodycam Optical & Tech Realism):** `17 / 25` (`68.0%`) — **FAIL**
- **Axis 2 (Photogrammetry & Visual Fidelity):** `15 / 25` (`60.0%`) — **FAIL**
- **Axis 3 (1946–1954 Historical Authenticity & Soul):** `15 / 20` (`75.0%`) — **FAIL**
- **Axis 4 (Gameplay Depth & Diegetic UX / Comfort):** `12 / 15` (`80.0%`) — **PASS**
- **Axis 5 (Engineering Completeness & `$0.00` Cloud Discipline):** `10 / 15` (`66.7%`) — **FAIL**
- **TOTAL: `69 / 100`** *(Loop 1: `55/100` → Loop 2: `69/100`, `+14` điểm — còn dưới ngưỡng `>= 90` và `4/5` trục `< 80%`)*

**`REALISM_VERDICT: REJECT`**

*Khóa cổng Playable Loop 2. Đã ghi nhận bước nhảy thực chất `+14 điểm` so với Loop 1, nhưng yêu cầu giải quyết dứt điểm toàn bộ 8 hạng mục P0 và 1 hạng mục P1 gắn chính xác tệp/dòng phía trên để xóa sạch núi kim tự tháp, mây hình bầu dục, đốm vữa lặp, bao cát bánh mì, cửa hầm thừa sáng, điểm lóe vàng vách đất, draw calls 719–847 và lỗi `WrongDocumentError` trước khi nộp 3 ảnh Chrome Loop 3 thẩm định cổng `>= 90/100`.*
