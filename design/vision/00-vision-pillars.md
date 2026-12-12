# Project: 54 — Vision Pillars & Creative Charter

| Trường thông tin | Giá trị khóa (LOCKED — Wave 1A) |
| :--- | :--- |
| **Tên thương mại (100% IP gốc)** | **Project: 54** |
| **Studio phát triển** | **MythForge Interactive** |
| **Thể loại** | Photorealistic First-Person Historical Tactical Shooter (*Bodycam Realism Style*) |
| **Bối cảnh Year-1 Vertical Slice** | **Đồi A1 (*Eliane 2*) — Chiến dịch Điện Biên Phủ (Đêm 6/5 – Rạng sáng 7/5/1954)** |
| **Bản sắc thị giác & Camera** | **1954 Combat-Correspondent Raw Lens** (Vật lý quang học Bodycam thuần túy, mặc định **KHÔNG** có chữ `REC` kỹ thuật số hiện đại) |
| **Phạm vi & Tiến độ** | **12 tháng** — 01 bản chơi thử **Vertical Slice dài 10–15 phút** đạt chuẩn **Steam Demo** & **Epic MegaGrants ($5,000–$75,000)** |
| **Ngân sách & Hạ tầng** | **`$0.00` Out-of-Pocket (Zero Card Risk)** — 100% Cloud-First (`GitHub Codespaces`, `Diversion 100GB`, `Kaggle GPU T4 x2`, `AWS Free Plan $100`) |
| **Chủ sở hữu tài liệu** | `fps-game-director` (`design/vision/`) |

---

## 1. High Concept & Giá Trị Độc Bản (USP)

### Logline
> **Project: 54** đặt người chơi vào góc nhìn thô ráp, cận thực đến nghẹt thở của một chiến sĩ xung kích kiêm góc máy phóng viên chiến trường trong **đêm tổng công kích lịch sử trên Đồi A1 — Điện Biên Phủ (6–7/5/1954)**: nơi ánh sáng chói lòa của pháo sáng và bình minh vùng cao, độ giật cơ học không gắn chặt tâm màn hình, và âm thanh chiến hào dội thẳng vào màng nhĩ biến từng mét đất đỏ thành cuộc chiến sinh tồn thật sự.

### Tại sao Project: 54 tạo đột phá trên thị trường toàn cầu?
1. **Khoảng trống thị trường chưa ai khai phá:** Dòng game *Bodycam / Unrecord* chứng minh sức hút bùng nổ của chủ nghĩa siêu thực quang học (Optical Photorealism) trong Unreal Engine 5, nhưng 100% sản phẩm hiện tại xoay quanh bối cảnh SWAT/đô thị hiện đại. Chưa từng có tựa game nào mang công nghệ quang học Bodycam vào **cuộc chiến tranh Đông Dương 1946–1954** với địa hình chiến hào đất đỏ, hầm lô cốt gỗ-bao cát và khoảnh khắc khối bộc phá 960 kg chấn động lịch sử.
2. **Tôn vinh di sản lịch sử Việt Nam với 100% IP thương mại sạch:** Kế thừa tinh thần hào hùng, bi tráng của dòng game lịch sử kháng chiến Việt Nam nhưng xây dựng **100% thương hiệu, nhân vật, kịch bản, bản đồ và tài sản nguyên bản** dựa trên sử liệu công khai (Public Historical Heritage), đủ chuẩn pháp lý phát hành thương mại toàn cầu trên Steam và gọi vốn Epic MegaGrants.
3. **Kỷ luật chất lượng "Nhỏ mà Chí mạng":** Thay vì trải mỏng nguồn lực vào chiến dịch 12 màn khô cứng, toàn bộ 12 tháng dồn vào **15 phút Đồi A1 dày đặc chi tiết nhất có thể** — nơi từng cú giật khóa nòng Mosin-Nagant M44, từng vệt bùn bắn lên thấu kính, và 0.5 giây lóa trắng khi bước từ lô cốt tối ra sương sớm bình minh khiến người xem lập tức thốt lên: *"Đây là game hay phim tư liệu thật?"*

---

## 2. Bốn Trụ Cột Thiết Kế Bất Khả Xâm Phạm (4 Unbreakable Design Pillars)

Mọi quyết định từ Gunplay, Level Design, AI, Tech Art đến Audio đều phải đi qua bộ lọc của 4 trụ cột sau. Bất kỳ tính năng nào vi phạm đều bị cắt bỏ ngay lập tức.

### Trụ cột 1: Ống Kính Phóng Viên Chiến Trường 1954 (`1954 Combat-Correspondent Raw Lens`)
- **Triết lý cốt lõi:** Sử dụng toàn bộ tinh hoa kỹ thuật của *Bodycam Realism* (biến dạng thấu kính góc rộng, sắc sai vùng rìa, phơi sáng tự động trễ nhịp, rung lắc theo quán tính thân người) nhưng tiết chế hoàn toàn sự lạc quẻ của công nghệ số thế kỷ 21. Người chơi nhìn chiến trường qua một **thấu kính phóng viên chiến trường thô ráp năm 1954** — bẩn bùn, bám mưa, lóa pháo sáng, không một dòng chữ kỹ thuật số giả tạo.
- **DO (Bắt buộc làm):**
  - Áp dụng **Brown-Conrady Fisheye Barrel Distortion** (`k1 = 0.18 * DistortionStrength`, `k2 = 0.04 * DistortionStrength`, mặc định `DistortionStrength = 0.65`) có bù zoom biên để không bao giờ lộ viền đen.
  - Áp dụng **Radial RGB Chromatic Aberration** tỷ lệ theo $r^3$ giúp tâm ngắm thước ngắm cơ khí (*iron sights*) luôn sắc nét tuyệt đối trong khi rìa thấu kính tách sắc nhẹ.
  - Cấu hình **Sluggish Auto-Exposure** (`Min EV100 = -2.0` đến `Max EV100 = +5.5`, `Speed Up = 1.8`, `Speed Down = 0.9`) để tạo hiệu ứng lóa trắng `0.4–0.7s` khi từ lô cốt tối bước ra ánh sáng pháo sáng/bình minh và mù tối tức thời khi lao vào hầm ngầm.
  - Tích hợp Film/Lens Grain tinh tế (mạnh hơn trong vùng tối), bụi khói thuốc súng và vệt nước mưa/bùn đất đỏ bám rìa thấu kính sau các vụ nổ.
  - Mặc định **TẮT hoàn toàn** mọi chữ kỹ thuật số `REC / TIMECODE / BATTERY` (chỉ cung cấp công tắc tùy chọn *Archival / Bodycam Stamp* trong Settings cho người chơi muốn trải nghiệm phong cách footage hiện đại).
- **DON'T (Cấm tuyệt đối):**
  - CẤM dùng bộ lọc đen-trắng toàn màn hình hoặc sepia giả cổ làm mất chiều sâu màu đất đỏ, lửa đạn và sương bình minh Điện Biên Phủ.
  - CẤM ép mặc định chữ `BODYCAM // REC 2024` hay hiệu ứng nhiễu VHS/Glitch kỹ thuật số làm phá vỡ không khí lịch sử 1954.
  - CẤM để chi phí Post-Process shader vượt quá `1.2 ms` ở 1080p.

### Trụ cột 2: Hỏa Lực Vật Lý & Chết Chóc Chân Thực (`Visceral Free-Aim & Physical Ballistics`)
- **Triết lý cốt lõi:** Khẩu súng không bao giờ bị "hàn chết" vào tâm màn hình. Vũ khí có khối lượng, quán tính cổ tay, độ giật lò xo thực tế và đạn bay ra từ **nòng súng 3D thật sự**. Giao tranh ở cự ly 5–35 m trong chiến hào phải căng thẳng, ngắn ngủi và đầy tính chiến thuật — bắn ẩu là trả giá bằng mạng sống.
- **DO (Bắt buộc làm):**
  - Triển khai **Decoupled Free-Aim Deadzone** hình elip (`±11.0°` Yaw / `±8.0°` Pitch khi Hipfire; thu hẹp nghiêm ngặt về `±2.5°` Yaw / `±2.0°` Pitch khi ADS / Iron Sights) trước khi xoay thân người (`CameraTurnLagSpeed = 7.5`).
  - Sinh đạn vật lý (Physical Projectile) xuất phát **100% từ socket đầu nòng 3D (`MuzzleSocket`)**, tuyệt đối không bắn tia từ tâm camera.
  - Điều khiển giật súng bằng **2nd-Order Spring-Damper Procedural Recoil** ($\vec{a} = k(\vec{x}_{\text{target}} - \vec{x}) - c\vec{v}$) với hệ số tắt dần hợp chuẩn $\zeta = c / (2\sqrt{k}) \in [0.55, 1.15]$ để tạo cảm giác giật nảy nặng tay (Mosin M44) và rung liên thanh dữ dội (PPSh-41) mà không bao giờ dao động vô hạn.
  - Mô phỏng xuyên phá bề mặt chân thực năm 1954: đạn súng trường `7.62×54mmR` xuyên sạch cửa gỗ lô cốt (`<= 25 cm`) nhưng bị chặn đứng bởi bao cát dày `>= 30 cm` và bê tông cốt thép.
  - Khóa cứng **4 vũ khí biểu tượng của Đồi A1 (1954)** để đạt chất lượng hoạt ảnh, âm thanh và cảm giác bắn ở mức tối đa.
- **DON'T (Cấm tuyệt đối):**
  - CẤM tâm ngắm chữ thập (*crosshair*), dấu báo trúng đạn (*hitmarker*), hay đạn Hitscan bắn ra từ giữa mắt nhân vật (gây lỗi *head-glitching*).
  - CẤM thiết kế vật cản thấp cao `125–140 cm` khiến người chơi đứng bắn bị dội đạn vào ngay bờ tường trước nòng súng (`132 cm`).
  - CẤM biến kẻ địch thành "bọt biển hút đạn" (*bullet sponge*) — súng trường `7.62×54mmR` bắn trúng ngực ở cự ly gần/trung phải hạ gục trong 1 phát.

### Trụ cột 3: Tôn Trọng Lịch Sử 1954 & IP Độc Lập 100% (`Authentic Historical Heritage, 100% Original IP`)
- **Triết lý cốt lõi:** Tái hiện trận Đồi A1 (*Eliane 2*) bằng thái độ nghiêm trang, chân thực của sử học quân sự — tôn vinh sự quả cảm, gian khổ và hy sinh có thật của người lính năm 1954 mà không kịch hóa kiểu hành động Hollywood, đồng thời giữ sự trong sạch tuyệt đối về pháp lý thương mại.
- **DO (Bắt buộc làm):**
  - Sử dụng hình khối quân phục lịch sử làm hệ thống nhận diện địch-ta (**Zero-HUD Silhouette IFF**): bộ đội Việt Nam đội **mũ cối bọc lưới ngụy trang lá cây**, quân phục vải bông/chần bông xanh ô-liu, dép cao su; quân Liên hiệp Pháp đội **mũ sắt tròn M1 / Modèle 51**, áo rằn ri dù (*tenue léopard*) hoặc kaki thuộc địa.
  - Giữ lời thoại ngắn gọn (`2–5 từ` dưới làn đạn), thở dốc, mang chức năng chiến thuật trực tiếp bằng cả tiếng Việt (đồng đội) và tiếng Pháp (địch báo động ném lựu đạn, thay đạn, bọc sườn).
  - Tái hiện chính xác các đặc trưng địa hình Đồi A1: giao thông hào đất đỏ ngoằn ngoèo (`giao thông hào`), bậc đứng bắn (`firing step`), lô cốt gỗ-bao cát lỗ châu mai hẹp, và **sự kiện khối bộc phá 960 kg đánh sập hầm ngầm Đồi A1**.
  - Đảm bảo **100% tên nhân vật, tiểu đội, kịch bản thoại và bố cục màn chơi là sáng tác hoàn toàn mới** của MythForge Interactive.
- **DON'T (Cấm tuyệt đối):**
  - CẤM tuyệt đối sao chép tên thương hiệu, tên nhân vật chính, kịch bản thoại, bố cục màn chơi hay tài sản đồ họa từ tựa game lịch sử năm 2011 của Emobi Games / Hiker Games.
  - CẤM lời thoại hô hào dài dòng, giáo điều hoặc giọng điệu hoạt hình hóa chiến tranh.
  - CẤM sai lệch niên đại vũ khí/trang bị (không đưa vũ khí sau 1954 hay phụ kiện ống ngắm laser/red-dot hiện đại vào trận địa).

### Trụ cột 4: Không Gian Ngột Ngạt, Âm Thanh Sinh Tồn & Khả Năng Tiếp Cận (`Zero-HUD Acoustic Survival & Motion-Safe Craft`)
- **Triết lý cốt lõi:** Khi màn hình không có minimap hay mũi tên chỉ hướng, **âm thanh 3D chính là đôi mắt thứ hai của người chơi**. Tuy nhiên, chủ nghĩa siêu thực không bao giờ được phép đánh đổi bằng cơn buồn nôn hay giật khung hình — mọi hiệu ứng rung lắc, biến dạng thấu kính và ù tai phải có thanh điều chỉnh an toàn ngay từ bản build đầu tiên.
- **DO (Bắt buộc làm):**
  - Vận hành **Zero-HUD Diegetic UX** trong chiến đấu: kiểm tra đạn bằng thao tác nghiêng súng/rút kẹp đạn (`Hold R`), trạng thái sinh lực thể hiện qua nhịp thở, tiếng tim đập, giảm bão hòa màu nhẹ và viền tối tinh tế.
  - Xây dựng kiến trúc âm thanh **FMOD Studio (Indie Free) + Steam Audio (Apache 2.0)** với công thức **5 lớp tiếng súng**, **Acoustic Occlusion** xuyên tường đất/gỗ, **Supersonic Bullet Snap** (`<= 250 cm`), và hiệu ứng **Tinnitus** (ù tai sau pháo kích/bộc phá).
  - Tích hợp đầy đủ **Motion-Sickness & Ear-Safety Accessibility Menu** (xem Mục 4) — là cổng kiểm duyệt **P0 Blocker** bắt buộc trước mọi Milestone.
  - Giữ vững mục tiêu hiệu năng `60 FPS (<= 16.6 ms)`, `1% low >= 45 FPS`, `< 6.0 GB VRAM`, `<= 1,500 Draw Calls` để người dùng GPU phổ thông (`8 GB VRAM`) không bao giờ bị micro-stutter gây chóng mặt.
- **DON'T (Cấm tuyệt đối):**
  - CẤM đặt minimap, radar địch, số đạn nổi góc màn hình, tên nổi trên đầu đồng đội/địch, hay màn hình phủ đỏ loang lổ kiểu game arcade khi trúng đạn.
  - CẤM khóa cứng góc méo Fisheye hoặc âm thanh ù tai chói `4.2 kHz` mà không cho người chơi tắt/thay thế.

---

## 3. Bản Sắc Camera & Quang Học (Locked Camera Charter)

Để giải quyết triệt để mâu thuẫn kinh điển của game Bodycam (vị trí gắn ngực quá thấp dễ bắn trúng bờ đất khi đứng sau vật cản, trong khi góc ngắm sắt cần trục mắt chuẩn), **Project: 54** khóa chuẩn hệ tọa độ Camera như sau:

| Trạng thái | Vị trí Camera (`Z` / `Right`) | Cao độ Nòng súng (`Muzzle Z`) | Mục đích thiết kế & Kỹ thuật |
| :--- | :--- | :--- | :--- |
| **Standing — Hipfire (Mặc định)** | **Upper-Chest / Clavicle Harness:** `Z = 142 cm`, `Right = +8 cm` | `~132 cm` | Tạo đúng góc máy phóng viên đeo ngực/vai (*Bodycam perspective*), nhìn rõ đôi tay & thân súng, đồng thời **cao hơn vật cản thấp `105–115 cm`** để không bao giờ bắn đập đất! |
| **Standing — ADS (Iron Sights)** | **True Eye Alignment:** nội suy mượt lên `Z = 165 cm`, `Right = 0 cm` | `~162 cm` (trục thước ngắm) | Chuyển tiếp mượt (`0.18–0.24s`) đưa mắt thẳng hàng thước ngắm cơ khí; Free-Aim Deadzone co về `±2.5° / ±2.0°` để ngắm chuẩn xác. |
| **Crouch (Ngồi trong hào/sau bao cát)** | `Z = 105 cm`, `Right = +6 cm` | `~92 cm` | Che kín đầu (`118 cm`) sau bờ bao cát `110 cm`; phải nghiêng người (`Lean Q/E`) hoặc đứng lên bậc bắn (`+45 cm`) mới xả đạn qua mép hào. |
| **Prone (Nằm bò hố pháo/né bộc phá)** | `Z = 32 cm`, `Right = +4 cm` | `~26 cm` | Sống sót qua pháo cối và sóng xung kích khối bộc phá 960 kg. |

### Chế độ hiển thị ống kính (Lens Overlay Modes)
- **Mặc định (`1954 Raw Lens` — Recommended):** Màn hình sạch **100% không chữ số**, chỉ có vật lý quang học (Fisheye, CA, Auto-Exposure, Grain, bùn/mưa rìa kính).
- **Tùy chọn trong Settings (`Archival Footage / Modern Bodycam Stamp`):** Bật/tắt tem góc tối giản cho người sáng tạo nội dung hoặc người chơi yêu thích phong cách footage hiện đại (không ảnh hưởng gameplay).

---

## 4. Chính Sách Chống Say Chuyển Động & Bảo Vệ Thính Giác (P0 Mandatory Gate)

Game góc nhìn Bodycam chịu tỷ lệ hoàn tiền (*refund*) cao nhất trên Steam nếu bỏ qua yếu tố say chuyển động (*Motion Sickness*). Mọi bản build của **Project: 54** BẮT BUỘC mở sẵn các thanh trượt sau trong **Settings -> Comfort & Accessibility**:

| Tùy chọn (Setting Key) | Dải giá trị | Giá trị Mặc định | Mục tiêu bảo vệ người chơi |
| :--- | :--- | :--- | :--- |
| `CameraStabilityMode` (Head-Bob & Shake) | `15% Comfort` – `50% Balanced` – `100% Authentic` | `100% Authentic` (chọn nhanh ngay màn hình khởi động đầu tiên) | Giảm rung Perlin Noise khi chạy/nhịp tim xuống mức an toàn cho người nhạy cảm tiền đình. |
| `FisheyeDistortionStrength` | `0% (Off)` – `100% (Wide)` | `65% (Authentic Raw Lens)` | Cho phép giảm hoặc tắt biến dạng biên Brown-Conrady & Chromatic Aberration. |
| `FieldOfViewDeg` | `75°` – `110°` | `95°` | Phù hợp từ màn hình laptop nhỏ đến màn hình siêu rộng (Ultrawide). |
| `TinnitusSafeFilter` | `Off` / `On (Muffled Bass)` | `Off` (nhắc rõ trong First-Launch Setup) | Thay tiếng rít cao tần `4.2 kHz` sau nổ lựu đạn/bộc phá 960 kg bằng bộ lọc trầm ấm dưới nước (`Low-Pass 600 Hz`), tránh kích ứng người bị ù tai mãn tính. |
| `DirectionalSubtitles` | `Off` / `VI` / `EN` / `VI+EN` | `VI` (gọn, không che tâm) | Hỗ trợ người khiếm thính hoặc giúp người chơi hiểu các khẩu lệnh chiến thuật tiếng Pháp của địch (`[FR] "Grenade!"`). |
| **Cam kết Frame Pacing** | `60 FPS (<= 16.6 ms)`, `1% low >= 45 FPS` | Bắt buộc (`P0 Blocker`) | Loại bỏ *shader stutter* và *micro-stutter* — nguyên nhân số 1 gây buồn nôn khi kết hợp với ống kính Fisheye. |

---

## 5. Danh Sách Cắt Bỏ Không Khoan Nhượng (Ruthless Cut List — Year-1 Firewall)

Để hoàn thành bản Vertical Slice Đồi A1 trong đúng **12 tháng** với ngân sách **`$0.00`**, các hạng mục dưới đây bị **CẮT BỎ TUYỆT ĐỐI** khỏi phạm vi Năm 1:

| Hạng mục bị CẮT (CUT) | Lý do kỷ luật phạm vi | Lộ trình xem xét lại |
| :--- | :--- | :--- |
| **Multiplayer PvP / Co-op / Server / Anti-Cheat** | Ngốn gấp 3–4 lần thời gian lập trình mạng, cân bằng bản đồ và chi phí server Cloud (vi phạm cứng `$0` budget). | Chỉ xem xét ở Năm 2+ sau khi có nguồn vốn tài trợ / doanh thu Early Access. |
| **Chiến dịch dài 12 màn & nhiều mặt trận** (Hà Nội 1946, Đông Khê 1950, Mường Thanh...) | Trải mỏng nghệ thuật 3D khiến toàn bộ game rơi vào cảnh "rộng nhưng thô", mất sức hút photorealistic. | Đóng gói thành DLC / Full Campaign sau khi Vertical Slice Đồi A1 thắng Epic MegaGrants & Steam Next Fest. |
| **Lái xe tăng (M24 Chaffee), máy bay, pháo cao xạ tự hành** | Đòi hỏi hệ thống vật lý phương tiện, buồng lái và AI chống tăng riêng biệt. *(Lưu ý: Xác xe tăng cháy hỏng CHỈ được dùng làm vật cản/cột mốc lịch sử tĩnh nếu cần, không thể lái).* | Cắt khỏi Vertical Slice Năm 1. |
| **HUD Arcade** (Crosshair, Minimap, Killfeed, Hitmarker, Thanh máu số, Nametag địch/ta) | Phá hủy trực tiếp Trụ cột 1 & Trụ cột 4 — làm mất chất *Bodycam* ngay lập tức. | Cấm vĩnh viễn ở chế độ tiêu chuẩn. |
| **Hệ thống tùy biến súng, gắn phụ kiện, cây kỹ năng RPG, cửa hàng** | Phi lịch sử năm 1954 và kéo dài chu trình UI/Balancing không cần thiết. | Cắt vĩnh viễn khỏi cốt lõi tactical realism. |
| **Mọi yếu tố trùng lặp IP với tựa game lịch sử năm 2011 của Emobi Games** | Rủi ro pháp lý chí mạng (DMCA / từ chối Steam / loại hồ sơ Epic MegaGrants). | Cấm vĩnh viễn (`P0 Blocker`). |
| **Mọi phần mềm, gói asset, plugin, hoặc gói Cloud trả phí** (kể cả nâng cấp AWS Paid Plan) | Vi phạm nguyên tắc `$0.00 Zero Card Risk` của studio. | Cấm vĩnh viễn trong Năm 1. |
| **Render nặng / Bake Lightmap-Cycles trực tiếp trên laptop cá nhân** | Gây quá nhiệt, chai phần cứng laptop của Founder; bắt buộc đẩy toàn bộ lên **Kaggle Cloud GPU (`T4 x2`, 30h/tuần)** & **GitHub Codespaces (`$0`)**. | Duy trì kỷ luật Cloud-First xuyên suốt 12 tháng. |

---

## 6. Hiến Chương Pháp Lý IP & Kỷ Luật Cloud `$0.00`

1. **Nguyên tắc 100% Commercial IP Safety:**
   - Lịch sử chiến tranh Đông Dương (1946–1954) và trận Đồi A1 — Điện Biên Phủ (6–7/5/1954) là **di sản lịch sử công cộng**.
   - Tuyệt đối **KHÔNG** tái sử dụng nhãn hiệu, tên nhân vật, kịch bản hội thoại, sơ đồ màn chơi hay bất kỳ tệp tài nguyên nào từ tựa game năm 2011 của Emobi Games / Hiker Games.
   - Mọi tên nhân vật tiểu đội, thư từ/hội thoại chiến hào, và cấu trúc chiến thuật đều được `historical-narrative-director` và `battlefield-level-designer` sáng tạo nguyên bản 100%.
2. **Nguyên tắc `$0.00` Verified Cloud Stack:**
   - **Code & CI/Unit Tests:** GitHub Codespaces (giới hạn cứng `$0.00`, 60 giờ/tháng) + GitHub Pages.
   - **UE5 Version Control:** Diversion (`100 GB` Free Indie Tier).
   - **3D Photogrammetry / Blender 4.2+ Bake / Look-Dev:** Kaggle Notebooks (`30 giờ/tuần` miễn phí NVIDIA `GPU T4 x2`).
   - **Cloud Guardrails:** AWS Free Plan (`$100` credits kèm `aws-guardrails/cloudformation-zero-overage.yaml` — **TUYỆT ĐỐI KHÔNG nâng cấp lên Paid Plan**).
   - **Engine, Art & Audio Tools:** Unreal Engine 5, Blender 4.2+, Fab / Quixel Megascans Free, Mixamo / Cascadeur Free, FMOD Indie Free (`< $200K` dev budget), Steam Audio (Apache 2.0), Sonniss GDC Free Bundles & Freesound CC0.
3. **Cổng Kiểm Duyệt Bắt Buộc (Milestone Gate Sign-Off):**
   - Không một Milestone nào được phép chốt nếu thiếu đồng thời: **(1) Báo cáo `VERDICT: PASS`** độc lập từ `fps-qa-performance-auditor` (kiểm tra Muzzle-vs-Cover, Ballistic math, Motion Sickness, 60 FPS/`<6GB VRAM`, IP & `$0` Cloud) và **(2) Phê duyệt sáng tạo** từ `fps-game-director`.
