# Project: 54 — Zero-HUD Diegetic UX & Motion-Sickness Accessibility Specification

| Trường hợp đồng | Giá trị khóa (LOCKED — Wave 1B) |
| :--- | :--- |
| **Chủ sở hữu tài liệu** | `spatial-audio-ux-director` (`design/audio-ui/`) |
| **Bản sắc hiển thị mặc định** | **`1954 Combat-Correspondent Raw Lens`** (Zero-HUD 100%, **TẮT** mọi chữ `REC`/Timecode kỹ thuật số) |
| **Cổng kiểm duyệt P0** | Đầy đủ **5 tùy chọn Chống say chuyển động & An toàn thính giác** ngay từ bản dựng đầu tiên |
| **Prototype tương tác** | [overlay-and-menu-prototype.html](file:///d:/projects/game/design/audio-ui/overlay-and-menu-prototype.html) (Mở trực tiếp trên trình duyệt, 0 phụ thuộc ngoài) |
| **Hợp đồng liên kết** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md) · [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md) · [audio-architecture-fmod-steamaudio.md](file:///d:/projects/game/design/audio-ui/audio-architecture-fmod-steamaudio.md) · [callout-localization-vi-fr.json](file:///d:/projects/game/design/audio-ui/callout-localization-vi-fr.json) |

---

## 1. Hiến Chương Zero-HUD (Active Combat Purity Rules)

Mọi pixel giả tạo trên màn hình đều phá vỡ ảo giác *"đây là phim tư liệu chiến trường năm 1954"*. Trong suốt quá trình chiến đấu mặc định trên Đồi A1, **100% các thành phần HUD Arcade dưới đây bị CẤM VĨNH VIỄN**:

| Thành phần bị CẤM (Zero-HUD Firewall) | Lý do thiết kế | Cơ chế Diegetic thay thế trong Project: 54 |
| :--- | :--- | :--- |
| **Tâm ngắm chữ thập (`Crosshair`)** | Triệt tiêu cảm giác vật lý của **Free-Aim Deadzone** và thước ngắm sắt 1954. | Nhắm bằng thước ngắm cơ khí (*Iron Sights* khi ADS) và trục nòng 3D thật khi bắn hông (*Hipfire* cự ly `3–10 m`). |
| **Bản đồ nhỏ / Radar (`Minimap`)** | Biến chiến hào mù khói thành trò nhìn chấm đỏ. | **Steam Audio 3D Occlusion + Pathing** (nghe tiếng giày đinh, tiếng hô Pháp) + quan sát địa hình thực. |
| **Số đạn nổi (`32 / 128`)** | Lạc quẻ hoàn toàn với năm 1954 và làm mất căng thẳng chiến thuật. | Thao tác nghiêng súng / rút nhẹ băng kiểm tra bằng mắt (**`Hold R`** / `Gamepad Hold X`). |
| **Dấu báo trúng đạn (`Hitmarker`) & Killfeed** | Biến trận đánh thành game arcade. | Phản ứng ragdoll vật lý, bụi áo/bùn văng, và tiếng hô địch (`LOC_FR_TAC_14` *"Un homme à terre!"*, `LOC_FR_TAC_15` *"Touché!"*). |
| **Mũi tên báo hướng đạn / Lựu đạn** | Phá vỡ giá trị của âm thanh không gian. | **Supersonic Bullet Snap 3D**, tiếng nổ đầu nòng trễ pha, tiếng kíp cháy *fuze hiss*, và tiếng hét *"Grenade!"* (`LOC_FR_TAC_01`). |
| **Tên nổi trên đầu đồng đội (`Nametags`)** | Gây rối khung hình, phá vỡ nhận diện quân phục lịch sử. | **Silhouette & Cloth IFF**: Mũ cối bọc lưới lá + **dải băng vải trắng buộc tay (`băng trắng`)** vs mũ sắt tròn M1/M51 & rằn ri dù Pháp + tiếng Việt vs Pháp. |
| **Màn hình phủ đỏ kiểu "mứt dâu"** | Mất thẩm mỹ photorealistic và gây khó nhìn trong hầm tối. | Giảm bão hòa màu có kiểm soát (`WoundDesaturation <= 0.35`, tức tối đa `-35%`), viền tối mềm ngoại vi (`DiegeticVignetteAlpha <= 0.42`, rìa `12%`), tiếng thở dốc và nhịp tim đập dồn. |

---

## 2. Các Hệ Thống Phản Hồi Chiến Đấu Diegetic (Không Dùng Chữ Số)

### 2.1. Kiểm Tra Đạn Bằng Mắt & Xúc Giác (`Hold R` / `Gamepad Hold X`)
Nhấn nhanh **`Tap R`** thực hiện nạp đạn đầy đủ; nhấn giữ **`Hold R` (`>= 0.35s`)** kích hoạt hoạt ảnh kiểm tra đạn tại chỗ (vẫn cho phép di chuyển chậm hoặc hủy tức thì bằng cách bấm bắn `LMB`):

| Vũ khí khóa | Hoạt ảnh Diegetic 1st-Person (`1.1 – 1.5s`) | Tín hiệu thị giác & thính giác (KHÔNG hiện số!) | Sự kiện FMOD |
| :--- | :--- | :--- | :--- |
| **`WPN_MosinM44`** *(5 viên kẹp trong)* | Nghiêng thân súng `~35°`, tay phải gạt nhẹ tay khóa nòng mở hé `~3 cm` (hoặc liếc qua khe buồng đạn mở) rồi đóng êm. | Mắt người chơi **nhìn trực tiếp số đầu đít đồng `7.62×54mmR`** còn nằm trong hộp tiếp đạn (`5 / 4 / 3 / 2 / 1 / Trống`) kèm tiếng trượt thép khẽ (`LOC_PLY_FOLEY_04`). | `event:/Weapons/WPN_MosinM44/AmmoCheck` |
| **`WPN_MAT49`** *(Băng thẳng 32 viên)* | Nghiêng tiểu liên sang trái, tay trái tháo chốt kéo trượt băng đạn xuống `~3 cm` rồi đẩy kịch vào khớp. | Quan sát **lỗ báo đạn (*witness holes*)** ở sống lưng băng thép (`Đầy` / `Nửa` / `Ít` / `Cạn`) + tiếng khóa thép tách nhẹ. | `event:/Weapons/WPN_MAT49/AmmoCheck` |
| **`WPN_PPSh41`** *(Băng trống 71 viên)* | Tay trái đỡ đáy băng trống nặng, nhấc nhẹ cảm nhận trọng lượng và độ rơ lò xo (đặc trưng lịch sử 1954: băng trống kín không thể đếm từng viên!). | Độ nặng trong nhịp nhấc tay + tiếng lò xo rỗng/đặc khác nhau (`Nặng ~75%+` / `Trung bình ~40%` / `Nhẹ < 20%` / `Rỗng`) kèm tiếng thở thầm cực ngắn. | `event:/Weapons/WPN_PPSh41/AmmoCheckWeight` (`AmmoCheck`) |
| **`WPN_OF37_ThuPhao`** *(1–2 quả)* | Nhấn giữ `Hold R` khi đang cầm thủ pháo (hoặc liếc nhanh xuống đai hông trái). | Thấy trực tiếp **2 quả / 1 quả / túi vải rỗng** dắt bên hông áo. | `event:/Weapons/WPN_OF37_ThuPhao/AmmoCheck` |

> **Lưu ý khả năng tiếp cận (Optional Diegetic Whisper Text):** Chỉ khi người chơi BẬT `DirectionalSubtitles` trong Settings, thao tác `Hold R` có thể kèm thêm 1 dòng trạng thái cực gọn biến mất sau `1.5s` theo đúng kiểu cảm giác thật (*"Đầy băng"*, *"Còn nửa"*, *"Gần hết"* — **TUYỆT ĐỐI KHÔNG bao giờ in con số `17/32`**).

### 2.2. Sinh Lực, Chấn Thương, Thể Lực & Băng Cá Nhân (`Hold H`)
Thay vì thanh máu số, trạng thái cơ thể chiến sĩ **Trần Minh Khải** truyền tải qua 4 kênh sinh học đồng bộ:

| Trạng thái cơ thể | Kênh thị giác (Post-Process / Lens) | Kênh âm thanh (FMOD) | Khắc phục chiến thuật |
| :--- | :--- | :--- | :--- |
| **Thể lực thấp (`Stamina < 40%`)** | Biên độ nhấp nhô nhịp thở tăng nhẹ (`x1.35`, nhân theo `CameraStabilityMode`), không rung giật đột ngột. | `LOC_PLY_FOLEY_01`: Tiếng thở dốc mũi ẩm sát micro cổ áo, bước dép cao su trong bùn chậm lại. | Dừng chạy nước rút / ngồi nấp `3–4s` hồi phục tự nhiên. |
| **Đang bị áp chế (`Suppression > 0.4`)** | Mờ viền cực nhẹ vùng ngoại vi (`<= 8%` bán kính rìa — **CẤM làm nhòe toàn màn hình gây say!**), nháy tối siêu ngắn `60 ms` lúc đạn sượt `<= 150 cm`. | `LOC_PLY_FOLEY_02` + nhịp tim trầm tăng nhẹ + `Supersonic_Snap`. | Cúi sát bờ bao cát `110 cm`, chờ đồng đội bắn ghìm lỗ châu mai. |
| **Bị thương nhẹ–vừa (`Health 35–70%`)** | Giảm bão hòa màu nhẹ (`WoundDesaturation 0.08 -> 0.24`), viền tối mềm ngoại vi (`DiegeticVignetteAlpha 0.10 -> 0.28`), 1–2 giọt bùn/mồ hôi mờ ở mép thấu kính. | Tiếng thở rít nén đau, nhịp tim `95–115 BPM`. | Nấp chỗ kín, giữ **`Hold H` (`3.0s`)** dùng 1 trong 2 cuộn **băng cá nhân (`băng cá nhân`)**. |
| **Bị thương nặng (`Health < 35%`)** | Giảm bão hòa màu khóa trần chuẩn **`WoundDesaturation = 0.35`** (`-35%` tối đa, đồng nhất 1:1 với `HealthSuppression.cpp`, `BodycamCharacter.h` & HLSL Post-Process — giữ rõ màu đất đỏ & chớp lửa nòng), viền tối ngoại vi (`DiegeticVignetteAlpha <= 0.42`, màu đen-nâu tối, **KHÔNG đỏ rực**). | `snapshot:/Audio/LowHealth_Focus` (LPF `3.2 kHz`, nhịp tim `125–165 BPM`, tiếng thở dốc gấp). | Bắt buộc băng bó ngay (`Hold H`, `3.0s`, phát `LOC_PLY_FOLEY_03` + `Bandage_Apply_3s`) để cầm máu và hồi ổn định tầm nhìn về ngưỡng an toàn (`65 HP` sau `8s`). |

### 2.3. Điều Hướng Mục Tiêu Không Cần Mũi Tên (`Organic Wayfinding`)
- **Định hướng bằng Tiểu đội:** `ALLY-01` (**Tùng**) chỉ tay thật bằng hoạt ảnh 3D về hướng lô cốt tiền tiêu, miệng hầm ngầm hoặc vành hố bộc phá kết hợp khẩu lệnh định hướng (`LOC_VI_B1_02`, `LOC_VI_B2_01`, `LOC_VI_B2_03`).
- **Định hướng bằng Ánh sáng & Hỏa lực:** Pháo sáng dù (*parachute flare*), vệt đạn lửa (*tracer*) phát ra từ lỗ châu mai lô cốt, ánh sáng bình minh trắng rực chiếu xuyên cửa tây hầm ngầm (`EV +5.0`) đóng vai trò nam châm thị giác tự nhiên.
- **Điểm lưu tự động kín đáo (`Checkpoint`):** Khi chuyển Hồi (`Act 1 -> Act 2 -> Act 3 -> Act 4`), chỉ xuất hiện một chấm tròn siêu nhỏ `6 px` màu vàng ngà nhấp nháy nhẹ ở góc dưới phải trong `1.2s` (không kèm văn bản to, không tiếng bíp).

---

## 3. Chế Độ Hiển Thị Thấu Kính (`CameraOverlayMode` — Tùy Chọn Trong Settings)

Tuân thủ **Trụ cột 1**, người chơi được trao quyền chọn giữa **tính thuần khiết lịch sử 1954 (Mặc định)** và **tem góc footage hiện đại (Tùy chọn cho streamer/fan Bodycam)**:

| Chế độ (`CameraOverlayMode`) | Mặc định? | Mô tả hiển thị trên khung hình | Thành phần kỹ thuật số |
| :--- | :---: | :--- | :--- |
| **`Raw1954` (`1954 Raw Lens`)** | **MẶC ĐỊNH (`DEFAULT`)** | Khung hình sạch **100% không một ký tự hay biểu tượng nào** — chỉ có quang học Brown-Conrady Fisheye, Radial Chromatic Aberration, Sluggish Auto-Exposure, Film Grain, vệt bùn/mưa rìa kính. | **0** (Hoàn toàn không có `REC`, không Timecode, không Pin) |
| **`Archival16mm` (`Khung Phim Tư Liệu 16mm`)** | Tùy chọn | Hai góc ngắm mờ siêu mảnh (opacity `18%`) mô phỏng kính ngắm máy quay phóng viên cơ học 16mm + dòng khắc cực mờ `06-05-1954 // A1` ở sát mép trên trái (không nhấp nháy). | Không có chỉ số điện tử hiện đại |
| **`ModernBodycam` (`Tem Góc Bodycam CAM-54`)** | Tùy chọn (Tắt mặc định) | Tem góc trên phải tối giản phong cách *Bodycam*: `CAM-54 // REC ●` (chấm đỏ nhỏ nhịp chậm) + bộ đếm thời gian `06/05/1954 20:28:14`. | Chỉ phục vụ thẩm mỹ footage hiện đại; không hiển thị máu/đạn |

---

## 4. Cổng P0 Bắt Buộc: Màn Hình Thiết Lập Lần Đầu & Menu Chống Say Chuyển Động / An Toàn Thính Giác

Để **ngăn chặn tối đa hoàn tiền (*refund*) trên Steam** do hội chứng say chuyển động (*Motion Sickness*) hoặc nhạy cảm âm thanh ù tai (*Chronic Tinnitus*), **Project: 54** bắt buộc hiển thị màn hình **First-Launch Calibration (15 giây)** trước lần chơi đầu tiên, và cho phép chỉnh thời gian thực mọi lúc trong **Pause -> Settings -> Comfort & Accessibility**.

### 4.1. Đặc Tả 5 Tùy Chọn P0 Bắt Buộc (Binding QA Contract)

| # | Khóa JSON (`SettingKey`) | Tên hiển thị (VI / EN) | Dải giá trị & Bước nhảy | Giá trị Mặc định | Tác động kỹ thuật thực tế trong UE5 & FMOD |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `CameraStabilityMode` | **Độ rung thân & Đầu** / *Camera Shake & Head-Bob* | **`15%` – `100%`** (bước `5%`) + 3 nút chọn nhanh: `15% Comfort` · `50% Balanced` · `100% Authentic` | `100%` *(gợi ý chọn nhanh tại First-Launch)* | Nhân hệ số trực tiếp vào Perlin Noise chạy/thở/bước chân và độ lắc roll khi nghiêng (`Lean`). Giữ nguyên độ giật cơ học của khẩu súng để không ảnh hưởng cân bằng bắn. |
| **2** | `FisheyeDistortionStrength` *(alias: `FisheyeDistortion`)* | **Độ cong thấu kính Fisheye** / *Fisheye Lens Distortion* | **`0%` (Tắt) – `100%` (Góc rộng)** (bước `5%`) | **`65%`** *(Authentic Raw Lens)* | Điều chỉnh tuyến tính `DistortionStrength` trong HLSL Post-Process (`k1 = 0.18 * s`, `k2 = 0.04 * s`). Ở `0%`, khung hình phẳng chuẩn FPS cổ điển, tự động tắt cả viền sắc sai biên nếu chọn. |
| **3** | `FieldOfViewDeg` *(alias: `FOV`)* | **Góc nhìn (FOV)** / *Field of View* | **`75°` – `110°`** (bước `1°`) | **`95°`** | Điều chỉnh Horizontal FOV của camera chính; tỷ lệ `Free-Aim Deadzone` được giữ nhất quán theo độ góc thực để không sai cảm giác chuột. |
| **4** | `TinnitusSafeFilter` | **Lọc bảo vệ tai (Thay tiếng rít ù tai)** / *Tinnitus Safe Filter* | **`Off`** *(4.2 kHz Authentic)* / **`On`** *(Muffled Low-Pass Bass)* | **`Off`** *(cảnh báo rõ & có nút Nghe Thử ở First-Launch)* | Chuyển FMOD Global Parameter `TinnitusSafeMode = 1`: **tắt tuyệt đối `-inf dB` tiếng rít `4.2 kHz`**, thay bằng bộ lọc trầm ấm dưới nước `480 Hz` + rung trầm `55–95 Hz` trong đúng `4.5s`. |
| **5** | `DirectionalSubtitles` | **Phụ đề định hướng VI/EN** / *Directional Subtitles* | **`Off`** · **`VI`** · **`EN`** · **`VI+EN`** | **`VI`** *(hoặc `Off` khi chọn gói Pure 1954 Raw tại First-Launch)* | Hiển thị tối đa `2` dòng gọn sát đáy màn hình (vùng an toàn `bottom: 6%`, không bao giờ che tâm ngắm), kèm thẻ phe `[VI]`/`[FR]` và mũi tên hướng âm thanh 3D `[L]` / `[R]` / `[FRONT]` / `[REAR]`. |

### 4.2. Tùy Chọn Hỗ Trợ Bổ Sung (Comfort Plus — Không Phá Vỡ Cân Bằng)
- `ChromaticAberrationEnabled`: `On` (mặc định) / `Off` — cho phép giữ Fisheye nhưng tắt tách sắc RGB nếu mắt người chơi dễ mỏi.
- `AutoExposurePeakClamp`: `Authentic (100%)` / `Softened (70%)` — giảm nhẹ độ gắt chói trắng đỉnh pháo sáng/bình minh cho người nhạy cảm ánh sáng (vẫn giữ nguyên nhịp trễ `0.4–0.6s`).
- `ADSInputMode` & `LeanInputMode`: `Hold` / `Toggle` độc lập.
- `SubtitleTextScale`: `Small (100%)` / `Medium (120%)` / `Large (140%)` + `SubtitleBackdropOpacity` (`0% – 75%`).

### 4.3. Hợp Đồng JSON Lưu Cấu Hình Người Chơi (`UserComfortSettings.json`)
```json
{
  "schema_version": "1.0.0",
  "first_launch_completed": true,
  "camera_overlay_mode": "Raw1954",
  "CameraStabilityMode": 100,
  "FisheyeDistortionStrength": 65,
  "FieldOfViewDeg": 95,
  "TinnitusSafeFilter": false,
  "DirectionalSubtitles": "VI",
  "chromatic_aberration_enabled": true,
  "auto_exposure_softened": false,
  "subtitle_scale_pct": 100,
  "ads_input_mode": "Hold",
  "lean_input_mode": "Hold",
  "freeaim_hipfire_sensitivity": 1.0,
  "freeaim_ads_sensitivity_multiplier": 0.65
}
```

---

## 5. Hệ Thống Điều Khiển Đầy Đủ (Mouse/Keyboard & Gamepad)

Thiết kế phím bấm tối ưu cho chiến đấu chiến hào cự ly gần, thao tác nghiêng người (`Lean`), kiểm tra đạn (`Hold R`) và cảm giác xoay cổ tay **Free-Aim Deadzone**:

| Hành động chiến thuật | Chuột & Bàn phím (`PC KBM`) | Tay cầm (`Xbox / DualSense`) | Ghi chú UX & Cảm giác Bodycam |
| :--- | :--- | :--- | :--- |
| **Di chuyển (`Move`)** | `W / A / S / D` | `Left Stick` | Tốc độ giảm dần mượt khi lội bùn sâu chiến hào. |
| **Xoay súng & Góc nhìn (`Free-Aim`)** | `Mouse Movement` | `Right Stick` | Xoay nòng súng trong elip `±11° / ±8°` (Hipfire) hoặc `±2.5° / ±2.0°` (ADS) trước khi kéo xoay thân (`CameraTurnLagSpeed = 7.5`). Có thanh trượt riêng **Hipfire Free-Aim Sens** & **ADS Sens Multiplier**. |
| **Bắn (`Fire`)** | `Left Mouse Button (LMB)` | `RT / R2` | Đạn bắn 100% từ `MuzzleSocket` 3D; giữ để bắn liên thanh (`MAT-49`, `PPSh-41`). |
| **Ngắm thước ngắm sắt (`ADS / Iron Sights`)** | `Right Mouse Button (RMB)` *(Hold/Toggle)* | `LT / L2` | Nội suy camera mượt `0.18–0.24s` từ ngực `142 cm` lên trục mắt `165 cm`. |
| **Nghiêng trái / phải (`Lean Left / Right`)** | **`Q` / `E`** *(Hold hoặc Toggle)* | **`LB` / `RB`** *(hoặc `L3` / `R3` khi đang ADS — tùy chọn layout)* | Cực kỳ thiết yếu để bắn vòng qua góc hào chữ Z và mép bao cát `110 cm` mà không phơi thân. |
| **Nạp đạn (`Reload`)** | **`Tap R`** | **`Tap X / Square`** | Bấm nhanh thay kẹp 5 viên / băng 32 viên / băng trống 71 viên. |
| **Kiểm tra đạn Diegetic (`Mag / Clip Check`)** | **`Hold R` (`>= 0.35s`)** | **`Hold X / Square`** | Nghiêng súng xem trực tiếp lượng đạn bằng mắt — Zero-HUD! |
| **Băng bó vết thương (`Apply Bandage`)** | **`Hold H` (`3.0s`)** | **`Hold D-Pad Down`** | Dùng 1 cuộn `băng cá nhân` (mang sẵn 2 cuộn); hủy ngay nếu bấm bắn. |
| **Ném OF-37 / Thủ pháo (`Throw Explosive`)** | **`G`** *(giữ nhẹ để nhắm quỹ đạo tự nhiên)* | **`RB` / `D-Pad Right`** *(theo layout)* | Giật chốt/nụ xòe (`3.5–4.5s`), ném vào lỗ châu mai lô cốt hoặc góc hào. |
| **Ngồi / Nấp (`Crouch`)** | **`C`** *(Toggle)* / **`Left Ctrl`** *(Hold)* | **`B / Circle`** *(Tap)* | Hạ camera về `105 cm`, che kín đầu sau bờ bao cát `110 cm`. |
| **Nằm rạp (`Prone`)** | **`Z`** *(hoặc giữ `Left Ctrl`)* | **`Hold B / Circle`** | Hạ camera về `32 cm` để né pháo cối và sống sót qua sóng xung kích **khối bộc phá 960 kg**! |
| **Chạy nước rút (`Sprint`)** | **`Left Shift`** | **`Click Left Stick (L3)`** | Tiêu hao thể lực, hạ thấp nòng súng tránh đập bờ hào. |
| **Nhảy / Trèo bậc bắn (`Step / Vault`)** | **`Space`** | **`A / Cross`** | Bước gọn lên bậc đứng bắn (`Firing Step +45 cm`) hoặc vượt miệng hố pháo. |
| **Đổi vũ khí (`Switch Weapon`)** | **`1 / 2 / 3`** hoặc `Mouse Wheel` | **`Y / Triangle`** | Chuyển nhanh giữa súng trường (`Mosin M44`) / tiểu liên (`MAT-49`, `PPSh-41`) / thủ pháo. |
| **Đổi chế độ bắn (`Fire Mode — PPSh-41`)** | **`B`** | **`D-Pad Left`** | Chuyển Semi / Full-Auto `900 RPM` cho `WPN_PPSh41` kèm tiếng lẫy thép thật. |
| **Tương tác / Nhặt súng (`Interact / Pickup`)** | **`F`** | **`Hold X` khi nhìn súng rơi** *(ưu tiên Interact khi tâm nhìn đúng vật phẩm)* | Nhặt chiến lợi phẩm `MAT-49` tại Lô cốt Hồi 2 hoặc đổi `PPSh-41` ở hòm tiếp đạn tiểu đội. |
| **Hạ nòng CQB (`Low-Ready Tuck` — Tùy chọn)** | **`V`** | **`D-Pad Up`** | Tự động ép nòng sát ngực khi áp sát vách hào < 45 cm (cũng tự động kích hoạt vật lý khi chạm tường). |
| **Tạm dừng & Cài đặt (`Pause / Comfort Menu`)** | **`ESC`** | **`Menu / Options`** | Kích hoạt `snapshot:/Audio/Pause_Menu` và mở bảng chỉnh quang học/âm thanh trực tiếp. |

---

## 6. Kiến Trúc Giao Diện Menu Tối Giản (Archival Minimalism)

- **Thẩm mỹ đồ họa (1954 Field-Manual Aesthetic):** Tông màu đen than mờ (`#0E100E` opacity `84%`), giấy vải bạt cũ (`#E2DCCB`), xanh ô-liu trầm (`#4A543E`), nhấn đỏ gạch đất đồi (`#B84A39`). Sử dụng kiểu chữ **Monospace máy đánh chữ / kỹ thuật** kết hợp **Sans-serif sạch rõ nét** để đọc dễ dàng ở độ phân giải 1080p lẫn Steam Deck `1280×800`.
- **Xem trước trực tiếp (*Live Viewport Preview*):** Khi người chơi mở Pause Menu để kéo thanh **`FisheyeDistortionStrength`**, **`FieldOfViewDeg`**, **`CameraStabilityMode`** hoặc đổi **`CameraOverlayMode`**, bảng cài đặt chỉ chiếm **42% bên phải màn hình** để nửa bên trái vẫn hiển thị **trực tiếp khung cảnh Đồi A1 cập nhật theo thời gian thực** — giúp người chơi chọn ngay điểm thoải mái nhất cho mắt mình mà không phải thoát ra vào lại nhiều lần!
- **4 Thẻ Cài Đặt Gọn Gàng:**
  1. **`Quang Học & Chống Say (Comfort & Optics)`** — 3 thanh P0 (`CameraStabilityMode`, `Fisheye`, `FOV`) + `CameraOverlayMode` + `Chromatic Aberration`.
  2. **`Âm Thanh Không Gian (Spatial Audio)`** — P0 `TinnitusSafeFilter` + nút **Nghe thử Tinnitus an toàn** + Master/VO/SFX Volume + HRTF Headphone Check.
  3. **`Phụ Đề & Ngôn Ngữ (Subtitles)`** — P0 `DirectionalSubtitles (Off/VI/EN/VI+EN)` + kích cỡ chữ + ngôn ngữ giao diện (`Tiếng Việt / English`).
  4. **`Điều Khiển & Free-Aim (Controls)`** — Độ nhạy Free-Aim Hipfire/ADS + Hold/Toggle cho ADS & Lean + sơ đồ phím KBM/Gamepad.

---

## 7. Bảng Tự Kiểm Tra DoD (Diegetic UX & Accessibility Sign-Off)

- [x] **Zero-HUD 100% trong chiến đấu mặc định:** Không crosshair, không minimap, không số đạn nổi, không hitmarker, không mũi tên sát thương, không nametag.
- [x] **Đủ cơ chế Diegetic thay thế:** `Hold R` kiểm tra đạn từng loại vũ khí, `Hold H` băng bó `3.0s`, thở/nhịp tim/viền tối mềm thay vì màn hình đỏ arcade, `băng trắng` + âm thanh bước chân IFF.
- [x] **Mặc định `1954 Raw Lens` (tắt `REC`)** kèm công tắc tùy chọn `Archival 16mm` và `Modern Bodycam (CAM-54 // REC)` trong Settings.
- [x] **Đủ 5 cài đặt P0 Chống say chuyển động & An toàn thính giác:** `CameraStabilityMode (15%–100%)`, `FisheyeDistortionStrength (0%–100%)`, `FieldOfViewDeg (75°–110°)`, `TinnitusSafeFilter (On/Off)`, `DirectionalSubtitles (Off/VI/EN/VI+EN)`.
- [x] **Đủ bảng điều khiển PC Mouse/Keyboard + Xbox/DualSense Gamepad** (gồm `Lean Q/E`, `Hold R`, `Hold H`, `Free-Aim` sensitivity).
