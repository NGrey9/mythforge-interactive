# Project: 54 — Gunplay, Physical Ballistics & Bodycam Feel Bible

| Trường thông tin | Đặc tả khóa (LOCKED — Wave 1B) |
| :--- | :--- |
| **Dự án** | **Project: 54** (MythForge Interactive — 100% IP gốc thương mại sạch) |
| **Bối cảnh Vertical Slice** | **Đồi A1 (*Eliane 2*) — Chiến dịch Điện Biên Phủ (Đêm 6/5 – Rạng sáng 7/5/1954)** |
| **Chủ sở hữu tài liệu** | `gunplay-ballistics-designer` (`design/gunplay/`) |
| **Tài liệu nguồn (Upstream)** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md), [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md), [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md) |
| **Hợp đồng dữ liệu JSON** | [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json), [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json) |
| **Đội tiếp nhận (Downstream)** | `fps-gameplay-programmer` (`src/gameplay/`), `tactical-ai-programmer` (`src/ai/`), `spatial-audio-ux-director` (`design/audio-ui/`), `fps-qa-performance-auditor` (`qa/`) |

---

## 1. Triết Lý Hỏa Lực 1954 & Quy Tắc Bất Khả Xâm Phạm

Hỏa lực trong **Project: 54** kết hợp sự tàn khốc cận thực của dòng game *Bodycam / Insurgency: Sandstorm / Red Orchestra* với **tính chân thực cơ khí năm 1954**: khóa nòng sắt đập nặng tay của `Mosin-Nagant M44`, cơ chế **khóa nòng mở (*open-bolt*)** của `MAT-49` và `PPSh-41`, làn khói thuốc súng đặc quánh trong hầm lô cốt tối, và viên đạn thật bay ra từ nòng thép 3D.

### 5 Quy tắc kỹ thuật bất biến (P0 Engineering Invariants)
1. **100% Đạn Vật Lý Từ Đầu Nòng 3D (`MuzzleSocket`):** Mọi viên đạn đều khởi phát từ vị trí và hướng trục của socket `MuzzleSocket` trên mô hình súng 3D (`SpawnFromCameraCenter = false`). **Tuyệt đối không bắn Hitscan từ tâm camera.**
2. **Không Gắn Chặt Súng Vào Tâm Màn Hình (Decoupled Free-Aim):** Súng xoay tự do trong vùng đệm elip **Free-Aim Deadzone** (`±11.0° × ±8.0°` Hipfire → `<= ±2.5° × ±2.0°` ADS) trước khi kéo thân người xoay theo.
3. **Ổn Định Toán Học Lò Xo Giật (`Spring-Damper`):** Mọi trục tịnh tiến và xoay của vũ khí đều dùng bộ dao động điều hòa tắt dần bậc 2 với hệ số tắt dần nghiêm ngặt $\zeta = \frac{c}{2\sqrt{k}} \in [0.55, 1.15]$ và tích phân chia bước cố định (`MaxSubstepDt = 0.008333s` / `120 Hz`) để không bao giờ nổ toán học ở `20 FPS` (`dt = 0.05s`) hay `120 FPS` (`dt = 0.008s`).
4. **Tính Sát Thương Cao & Bảo Toàn Vật Che Chắn:** Không có kẻ địch "hút đạn" (*bullet sponge*) — súng trường `7.62×54mmR` / `7.5×54mm` hạ mục tiêu 1 phát vào thân trên/ngực ở mọi cự ly trên Đồi A1. Đồng thời, bao cát ướt dày `>= 30 cm` và bê tông hầm ngầm **chặn đứng 100% đạn bộ binh**.
5. **Zero-HUD & An Toàn Tiền Đình:** Không có tâm ngắm chữ thập, không hitmarker, không số đạn nổi. Mọi hiệu ứng rung camera/nhịp tim/áp chế đều nhân trực tiếp với thanh trượt **`CameraStabilityMode`** (`100% Authentic` / `50% Balanced` / `15% Comfort`).

---

## 2. Hệ Tọa Độ Gắn Camera Bodycam, Nội Suy ADS & Chống Head-Glitch

Để giải quyết triệt để mâu thuẫn giữa góc nhìn máy quay đeo ngực (*Bodycam*) và thước ngắm cơ khí (*iron sights*), đồng thời đảm bảo người chơi không bao giờ tự bắn vào bờ bao cát trước mặt:

| Tư thế / Trạng thái | Camera Offset (`Z` / `Right`) | Cao độ Nòng (`MuzzleSocket Z`) | Thời gian nội suy | Tương tác với địa hình Đồi A1 (`design/levels/`) |
| :--- | :--- | :--- | :--- | :--- |
| **Standing — Hipfire** | `Z = 142 cm`, `Right = +8 cm` | `~132 cm` | Mặc định | Cao hơn an toàn so với mọi vật cản thấp (`105–115 cm`) → **0% lỗi tự bắn đập đất**. |
| **Standing — ADS (Iron Sights)** | `Z = 165 cm`, `Right = 0 cm` | `~162 cm` (thẳng trục thước ngắm) | `0.18–0.24s` (Cubic Ease-Out) | Đưa mắt thẳng trục khe thước ngắm cơ khí; Deadzone co mượt về `<= ±2.5° × ±2.0°`. |
| **Crouch (Ngồi sau bao cát)** | `Z = 105 cm`, `Right = +6 cm` | `~92 cm` | `0.22s` | Che kín đầu (`118 cm`) sau bờ bao cát `110 cm`; phải nghiêng người (`Lean Q/E`) hoặc bước lên **Bậc đứng bắn (`Firing Step +45 cm`)** để xạ kích qua mép hào `195 cm`. |
| **Prone (Nằm bò hố pháo)** | `Z = 32 cm`, `Right = +4 cm` | `~26 cm` | `0.38s` | Né mảnh cối & sống sót qua sóng xung kích khối bộc phá **960 kg** ở Hồi 3. |

### Quy tắc Nghiêng Người (`Lean Q/E`)
- Góc nghiêng thân trên tối đa: **`±22.0°`**, dịch chuyển ngang đầu/camera `±26 cm`, dịch chuyển ngang nòng súng `±30 cm` (luôn kiểm tra va chạm bằng *sphere sweep* bán kính `12 cm` để không xuyên vào vách đất hào).
- Khi nghiêng (`LeanAlpha > 0`), trục Roll của vũ khí xoay đồng bộ theo thân trên nhưng **không tạo độ nghiêng giả gây chóng mặt** (Camera Roll khi Lean bị giới hạn ở `±8.5°`, nhân với `CameraStabilityMode`).

---

## 3. Thuật Toán Decoupled Free-Aim Deadzone (`FreeAimController`)

Khác với game FPS truyền thống gắn cứng súng giữa màn hình, súng của người chơi xoay tự do bằng cổ tay trong một **hình elip deadzone** trước ngực trước khi kéo thân và góc nhìn xoay theo.

### 3.1. Hằng số thuật toán chuẩn (Khớp `weapons-1954-hill-a1.json`)
- **Hipfire Deadzone (Tất cả vũ khí):** `DeadzoneMaxYawDeg = ±11.0°`, `DeadzoneMaxPitchDeg = ±8.0°`
- **ADS / Iron Sights Deadzone:**
  - Súng trường (`WPN_MosinM44`, `WPN_MAS36`): `±2.2°` Yaw × `±1.8°` Pitch (siết chặt hơn cho phát bắn chính xác tầm trung)
  - Tiểu liên & Ném lựu đạn (`WPN_MAT49`, `WPN_PPSh41`, `WPN_OF37_ThuPhao`): `±2.5°` Yaw × `±2.0°` Pitch
- **Động lực học theo thân (Torso Follow Dynamics):**
  - `WeaponInterpSpeed = 18.0` (độ nhạy cổ tay sắc bén bên trong vùng elip)
  - `CameraTurnLagSpeed = 7.5` (quán tính thân trên xoay theo hướng súng)
  - `AutoCenterRate = 1.8` (lực đàn hồi nhẹ kéo súng về tâm ngực khi chuột đứng yên `> 0.15s`, giảm xuống `0.4` khi đang ADS để không cướp tay ngắm)
  - `SoftRimStartRatio = 0.65` (từ `65%` biên ngoài elip trở ra, kích hoạt lực kéo mềm `0.18 * WeaponAimOffset * DeltaTime` xoay dần thân người để không tạo cảm giác "đụng tường gạch" khi chạm biên).

### 3.2. Logic cập nhật độc lập tốc độ khung hình (Per-Tick Math Contract)
```text
// 1. Nội suy bán kính Elip theo tiến trình ADSAlpha in [0, 1]
MaxYaw   = Lerp(DeadzoneHipfire.Yaw,   DeadzoneADS.Yaw,   ADSAlpha)
MaxPitch = Lerp(DeadzoneHipfire.Pitch, DeadzoneADS.Pitch, ADSAlpha)

// 2. Cộng Input chuột đã chuẩn hóa (dYaw, dPitch) vào góc lệch cổ tay
TargetAim.Yaw   = WeaponAimOffset.Yaw   + dYaw
TargetAim.Pitch = WeaponAimOffset.Pitch + dPitch

// 3. Kiểm tra phương trình Elip: u^2 + v^2 <= 1
u = TargetAim.Yaw   / MaxYaw
v = TargetAim.Pitch / MaxPitch
r = sqrt(u*u + v*v)

if (r > 1.0):
    // Chiếu điểm về đúng biên elip, phần dư chuyển 100% sang xoay thân/Camera (Bảo toàn đầu vào!)
    ClampedYaw   = (u / r) * MaxYaw
    ClampedPitch = (v / r) * MaxPitch
    OverflowYaw   = TargetAim.Yaw   - ClampedYaw
    OverflowPitch = TargetAim.Pitch - ClampedPitch
    WeaponAimOffset = (ClampedYaw, ClampedPitch)
else:
    OverflowYaw   = 0.0
    OverflowPitch = 0.0
    WeaponAimOffset = TargetAim

// 4. Lực kéo mềm vùng rìa 35% ngoài (r in [0.65, 1.0]) cho chuyển động hữu cơ
if (r > 0.65):
    RimFactor = Clamp((r - 0.65) / 0.35, 0.0, 1.0)
    SoftTurnYaw   = 0.18 * WeaponAimOffset.Yaw   * RimFactor * DeltaTime
    SoftTurnPitch = 0.18 * WeaponAimOffset.Pitch * RimFactor * DeltaTime
    OverflowYaw   += SoftTurnYaw
    OverflowPitch += SoftTurnPitch
    WeaponAimOffset -= (SoftTurnYaw, SoftTurnPitch)

// 5. Đẩy góc dư vào Controller xoay thân người (có độ trễ quán tính mượt)
ApplyControllerTurn(OverflowYaw, OverflowPitch, CameraTurnLagSpeed, DeltaTime)

// 6. Auto-Center đàn hồi khi không có Input (|dYaw| + |dPitch| < 1e-4)
if (InputIdleSec > 0.15):
    Decay = exp(-Lerp(AutoCenterRate, 0.4, ADSAlpha) * DeltaTime)
    WeaponAimOffset *= Decay
```

**Bất biến Unit Test cho `fps-gameplay-programmer`:**
- Tổng góc xoay thực tế `Delta(WeaponAimOffset) + Overflow` phải **bảo toàn chính xác 100%** `LookDelta` (không mất mẫu chuột ở bất kỳ FPS nào).
- Tại mọi tick, $\left(\frac{\text{Yaw}}{Y_{\max}}\right)^2 + \left(\frac{\text{Pitch}}{P_{\max}}\right)^2 \le 1.0001$.
- Khi chuyển `ADSAlpha: 0 -> 1`, nếu góc lệch hiện tại vượt `±2.5° × ±2.0°`, phần dư được đổ mượt vào thân camera trong suốt `ADSTransitionSec` (`0.18–0.24s`) để điểm ngắm cơ khí luôn khớp hướng người chơi đang nhìn!

---

## 4. Hệ Giật Lò Xo Bậc 2 (`2nd-Order Spring-Damper Procedural Recoil`)

Độ giật 6 bậc tự do (`Translation X, Y, Z` + `Rotation Pitch, Yaw, Roll`) không dùng chuỗi animation chết cứng mà được mô phỏng thời gian thực theo hệ phương trình lò xo giảm chấn bậc 2:

$$\vec{a} = k \cdot (\vec{x}_{\text{target}} - \vec{x}) - c \cdot \vec{v}, \qquad \zeta = \frac{c}{2\sqrt{k}} \in [0.55,\ 1.15]$$

### 4.1. Bảng Thông Số Lò Xo Đã Kiểm Chứng Toán Học (Khớp 1:1 `weapons-1954-hill-a1.json`)

| Vũ khí | Loại | Tịnh tiến $k$ / $c$ | $\zeta_{\text{trans}}$ | Xoay $k_r$ / $c_r$ | $\zeta_{\text{rot}}$ | Giật lùi (`KickBackCm`) | Hất nòng (`PitchKickDeg`) | Cảm giác cơ khí năm 1954 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`WPN_MosinM44`** | Súng trường kỵ binh (Player) | `144.0` / `16.2` | **`0.675`** | `121.0` / `16.5` | **`0.750`** | `6.2 cm` | `+4.8°` | Giật dội vai dữ dội của nòng ngắn M44, tia lửa đầu nòng cực lớn, hồi tâm nặng tay. |
| **`WPN_MAT49`** | Tiểu liên CQB (Player) | `225.0` / `21.6` | **`0.720`** | `196.0` / `22.4` | **`0.800`** | `1.9 cm` | `+1.35°` | Giật đanh, nhịp 600 RPM dễ ghìm tâm khi quét chiến hào hẹp `135 cm`. |
| **`WPN_PPSh41`** | Tiểu liên băng trống (Player) | `256.0` / `24.0` | **`0.750`** | `225.0` / `22.5` | **`0.750`** | `2.3 cm` | `+1.65°` | Rung liên thanh 900 RPM hung hãn, lắc ngang `±1.25°`, khói nòng đặc dần sau 12 viên. |
| **`WPN_OF37_ThuPhao`** | Lựu đạn / Thủ pháo (Player) | `100.0` / `17.0` | **`0.850`** | `100.0` / `17.0` | **`0.850`** | `1.2 cm` | `+2.5°` | Đàn hồi cánh tay sau cú vung ném, tắt dần gọn không rung thừa. |
| **`WPN_MAS36`** | Súng trường Pháp (`FR-01`, **Enemy-Only**) | `144.0` / `17.4` | **`0.725`** | `121.0` / `17.6` | **`0.800`** | `5.4 cm` | `+4.3°` | Nòng dài hơn M44 nên lực giật tuyến tính dịu hơn nhẹ, tiếng kéo khóa nòng Pháp đặc trưng. |

> **Kiểm chứng ổn định số (Numerical Stability Proof):**
> Với $\max(k) = 256.0$ ($\omega_n = 16\ \text{rad/s}$) và $\max(c) = 24.0$, khi chạy **Semi-Implicit Euler chia bước cố định (`MaxSubstepDt = 0.008333s`)**, tích $c \cdot \Delta t_{\text{sub}} \le 0.20 \ll 1.0$ và $\omega_n \Delta t_{\text{sub}} \le 0.133 \ll 2.0$. Ngay cả khi bỏ qua chia bước ở xung nhịp sụt khung hình `20 FPS` (`dt = 0.05s`), tiêu chuẩn Schur-Cohn vẫn thỏa mãn tuyệt đối ($|D| = |1 - c\Delta t| \le 0.20 < 1$, $|T| = |2 - c\Delta t - k\Delta t^2| \le 0.77 < 1 + D$). **Đảm bảo 0% NaN, 0% dao động vô hạn.**

### 4.2. Hệ Số Nhân Tư Thế, Bắn Liên Thanh & Rung Quán Tính Thân Người
- **Hệ số nhân xung giật (*Impulse Multiplier*):**
  - Đứng Hipfire: `1.00×` | Đứng ADS: `0.78–0.80×` (tựa báng chắc vào hõm vai)
  - Ngồi (`Crouch`): `0.82–0.84×` | Nằm (`Prone`): `0.62–0.68×`
  - Vừa đi vừa bắn: `1.20×` | Đang bị áp chế nặng (`Suppression >= 60`): `1.35×`
- **Tích tụ khói đầu nòng (*Cordite Smoke Obscuration*):**
  - `WPN_MosinM44`: `0.14/phát` — chớp lửa đầu nòng (`MuzzleFlashIntensity = 1.0`) làm kích hoạt nhẹ Auto-Exposure bên trong lô cốt tối `EV -2.0`!
  - `WPN_PPSh41`: `0.085/phát` — xả 15–20 viên liên tiếp tạo màn khói thuốc súng mỏng che bán phần khe thước ngắm cơ khí, buộc người chơi bắn từng loạt ngắn 4–6 viên hoặc hạ thấp góc nhìn quan sát.
- **Rung lắc thân người & Bảo vệ chống say chuyển động (`CameraStabilityMode`):**
  - Trộn 2 tầng **Perlin Noise** tỷ lệ theo `Speed / MaxSprintSpeed` và nhịp tim (`HeartRateBPM ∈ [72, 165]`).
  - Toàn bộ biên độ **Head-Bob**, **Camera Punch khi bắn**, và **Suppression Shake** BẮT BUỘC nhân với hệ số `ComfortScale`:
    - `100% Authentic`: `1.00`
    - `50% Balanced`: `0.45`
    - `15% Comfort`: `0.15` (vẫn giữ nguyên 100% chuyển động giật 3D của *khẩu súng* để giữ cảm giác đã tay nhưng ổn định khung hình camera, triệt tiêu buồn nôn).

---

## 5. Đạn Đạo Vật Lý, Vùng Sát Thương Chí Mạng (TTK) & Xuyên Phá Bề Mặt

### 5.1. Mô Phỏng Đường Đạn Chia Bước (`BallisticsSolver`)
- Mọi viên đạn đều mô phỏng vận tốc thực (`390–820 m/s`), trọng lực `g = -980 cm/s²` và lực cản không khí bậc 2 (`v_next = v - AirDragCoeff * |v| * v * dt`).
- Thực hiện **Swept Line Trace** từ `PosPrev -> PosNext` trên mỗi tick (đảm bảo không bao giờ xuyên tường lỗi *tunneling* kể cả ở `30 FPS`).
- Khi viên đạn bay ngang người chơi trong phạm vi `<= 250 cm` với vận tốc `> 343 m/s`, phát tức thời sự kiện **`OnBulletWhizNear`** kích hoạt tiếng roi rít siêu thanh (*Supersonic Bullet Snap*) và tăng chỉ số áp chế.

### 5.2. Ma Trận Sát Thương Chí Mạng & TTK (`MaxHealth = 100 HP`)

| Vũ khí & Cỡ đạn | Đầu (`Head`) | Thân (`Torso`) | Chi (`Limb`) | Giảm sát thương theo cự ly (`DamageFalloff`) | Số viên hạ địch (Thân, `0–30 m`) | TTK Thực chiến (`0–30 m`) |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| **`WPN_MosinM44`** (`7.62×54mmR`) | `250` | **`115`** *(Ngực `115` / Bụng `100`)* | `52` | `0–50m: 1.00` · `75m: 0.90` (`103.5`) · `120m: 0.80` | **1 viên** (xuyên cả chiều dài Đồi A1 `85 m`!) | **Tức thời (`0.00s`)** |
| **`WPN_MAT49`** (`9×19mm`, `600 RPM`) | `140` | **`42`** *(Ngực `42` / Bụng `36`)* | `24` | `0–20m: 1.00` · `35m: 0.85` (`35.7`) · `60m: 0.65` | **3 viên** (`0–35 m`) | **`0.20s`** (sau viên đầu) |
| **`WPN_PPSh41`** (`7.62×25mm`, `900 RPM`) | `130` | **`36`** *(Ngực `36` / Bụng `32`)* | `20` | `0–25m: 1.00` · `45m: 0.85` (`30.6`) · `75m: 0.65` | **3 viên** (`0–25 m`) / **4 viên** (`26–55 m`) | **`0.133s`** (cỗ máy dọn hào!) |
| **`WPN_MAS36`** (`7.5×54mm`, **Enemy**) | `240` | **`115`** *(Ngực `115` / Bụng `100`)* | `50` | `0–50m: 1.00` · `75m: 0.92` (`105.8`) · `120m: 0.82` | **1 viên** (vs AI) | Xem mục 5.3 (Cân bằng sinh tồn người chơi) |
| **`WPN_OF37_ThuPhao`** (HE Blast) | `220` | `220` | `150` | `<= 3.8m`: Chết ngay (`>= 121`) · `3.8–7.5m`: Trọng thương & choáng · `<= 8.0m`: **Tinnitus** | **1 quả** (dọn sạch khoang lô cốt với hệ số tăng áp trong nhà `1.45×`) | Kíp cháy `3.5–4.5s` |

### 5.3. Cân Bằng Sinh Tồn Người Chơi, Chảy Máu & Băng Cá Nhân (`Zero-HUD Survival`)
Để chiến trường vừa căng thẳng tột độ vừa không gây ức chế chết oan từ 1 phát đạn xa không báo trước:
- **Quy tắc cảnh báo phát đầu của AI:** Phối hợp cùng `tactical-ai-programmer`, 1–2 phát đầu của địch khi mới phát hiện người chơi ở tầm trung mang độ tản xạ nhân tính (`±3.5°`) tạo tiếng đạn rít sượt tai buộc người chơi lập tức cúi xuống hào.
- **Hệ số sát thương nhận vào (`PlayerIncomingDamageScale`):**
  - Chế độ **Authentic Standard (Mặc định):** `0.72×` — một phát `MAS-36` trúng ngực gây `~82.8` sát thương (đẩy người chơi vào trạng thái trọng thương, chảy máu và tối nhẹ viền mắt, buộc phải nấp sau bao cát tự băng bó; phát thứ 2 hoặc phát bắn thẳng đầu sẽ tử trận tức thì).
  - Chế độ **Hardcore 1954 (Tùy chọn):** `1.00×` — tử trận ngay sau 1 phát súng trường trúng ngực.
- **Chảy máu & Băng cá nhân (`2× Field Bandage`):**
  - Mọi vết trúng đạn gây sát thương `>= 35 HP` kích hoạt trạng thái **Chảy máu (`Bleeding`)** trừ `2.2 HP/giây` (biểu hiện hoàn toàn Diegetic: hơi thở gấp, nhịp tim thình thịch dồn dập, giảm nhẹ độ bão hòa màu `Desaturation 0.0 -> 0.35`, viền tối mềm rìa kính — **TUYỆT ĐỐI không phủ vết máu đỏ toàn màn hình**).
  - Người chơi nấp an toàn và giữ **`H` trong `3.0s`** để quấn băng cá nhân (cầm máu ngay lập tức, hồi phục dần thể lực lên ngưỡng ổn định `65 HP` sau `8s` để tiếp tục chiến đấu mà không mất nhịp qua các Hồi).

### 5.4. Thuật Toán Xuyên Phá Bề Mặt Đồi A1 (Khớp `penetration-matrix.json`)
1. Khi tia đạn chạm vật liệu có thẻ `SurfaceId` (ánh xạ từ `prop_material_tag_mapping` của `environmental-props-authenticity.md`), kiểm tra `MaxPenetrationCm[Caliber]`. Nếu `== 0`, dừng đạn ngay lập tức (kích hoạt *spall* hoặc *ricochet* nếu góc chạm `< RicochetMaxGrazingAngleDeg`).
2. Bắn tia ngược (*Exit Trace*) từ `HitPoint + Dir * MaxPenetrationCm` hướng về `HitPoint` để đo độ dày thực tế `WallThicknessCm`.
3. Nếu `WallThicknessCm <= RemainingPenetrationCm`:
   - Tính tổn hao năng lượng: `Loss = max(MinPerPassEnergyLossPercent, EnergyLossPercentPer10Cm * (WallThicknessCm / 10.0)) / 100.0`.
   - Cập nhật `RetainedEnergy *= (1.0 - Loss)` và `Velocity *= sqrt(1.0 - Loss)`.
   - Nếu `RetainedEnergy >= 0.15` và số lần xuyên `< 2`: cộng độ lệch ngẫu nhiên đồng đều trong nón `±DeflectionJitterDeg`, sinh VFX/âm thanh thoát đạn (`ExitVFXTag`) và cho viên đạn bay tiếp!
4. **Cam kết P0 Bảo Toàn Công Sự:**
   - **Bao cát ướt & Đất sét đỏ chiến hào (`WetMudSandbag` — ánh xạ từ cả `Sandbag_Wet` `38 cm` lẫn `Clay_Mud` `60 cm` trong `blockout-coordinates.json`):** `9×19mm = 0 cm`, `7.62×25mm = 2 cm`, `7.62×54mmR & 7.5×54mm = 18 cm` (`-75%/10cm`) → Bờ bao cát tiêu chuẩn Đồi A1 dày **`>= 30 cm`** và vách/đáy hào đất đỏ `Clay_Mud` chặn đứng **100% mọi loại đạn bộ binh**.
   - **Bê tông hầm ngầm (`BunkerConcrete`):** `0 cm` với tất cả cỡ đạn → Chặn **100%** ở mọi độ dày.
   - **Gốc cây đa cụt (`HERO_BANYAN_STUMP` / `Wood_Thick`):** Dày `~95 cm >> 25 cm` → Tự động là vật che chắn tuyệt đối.
   - **Cửa ván / kèo gỗ lô cốt (`Wood_Timber` `12–18 cm`) & Tôn lượn sóng (`CorrugatedIron` `0.15 cm`):** Xuyên sạch bằng `Mosin M44` / `MAS-36`, tạo lối đánh xuyên gỗ đặc trưng tại Hồi 2!

---

## 6. Cơ Chế Thao Tác Cơ Khí Diegetic, Kiểm Tra Đạn (`Hold R`) & Gập Súng Sát Tường

### 6.1. Kiểm Tra Đạn Bằng Mắt (`Diegetic Ammo Check — Hold R >= 0.35s`)
Không hiển thị bất kỳ con số đạn nào trên màn hình (`Zero-HUD`). Khi người chơi giữ phím **`R`** (`>= 0.35s`, phân biệt với nhấn nhanh `Tap R` để nạp đạn):

| Vũ khí | Thao tác vật lý 1st-Person (Diegetic Visual) | Mức độ chính xác thông tin | Phản hồi âm thanh tinh tế |
| :--- | :--- | :--- | :--- |
| **`WPN_MosinM44`** | Nghiêng thân súng `35°`, kéo nhẹ khóa nòng lùi `~2.5 cm` (ngón cái giữ không để viên đạn trên nòng bật ra) để nhìn trực tiếp số đầu đạn đồng nằm trong hộp tiếp đạn 5 viên. | **Chính xác tuyệt đối (`0–5 viên`)** nhìn thấy bằng mắt thật! | Tiếng sắt trượt khẽ (`AmmoCheck`) + hơi thở trầm. |
| **`WPN_MAT49`** | Nghiêng súng sang phải, bấm lẫy tháo nhẹ băng đạn thẳng 32 viên xuống `~3 cm` hoặc xoay nhìn lỗ báo đạn bên hông băng rồi đóng cạch lại. | **Ước lượng trực quan 4 nấc:** *Đầy* (`>80%`), *Hơn nửa* (`50–80%`), *Dưới nửa* (`20–49%`), *Gần cạn* (`1–6 viên`). | Tiếng lẫy thép tách nhẹ + tiếng vỗ băng vào hốc. |
| **`WPN_PPSh41`** | Tay trái đỡ nâng nhẹ băng trống 71 viên nặng trịch để cảm nhận độ nặng/lệch tâm của cuộn lò xo thép (không tháo rời băng trống vì thao tác rườm rà giữa trận). | **Ước lượng trọng lượng 4 nấc:** *Nặng tay* (`>70%`), *Vừa* (`40–70%`), *Nhẹ* (`15–39%`), *Rỗng/Cạn* (`<15%`). | Tiếng lò xo băng trống lách cách nhẹ khi lắc. |
| **`WPN_OF37_ThuPhao`** | Cúi ánh nhìn nhanh xuống bao vải ngang hông trái (`0.90s`) thấy trực tiếp 1 hoặc 2 quả lựu đạn/thủ pháo còn lại. | **Chính xác (`0 / 1 / 2 quả`)**. | Tiếng vải bạt sột soạt + vỏ nhôm va nhẹ. |

> **Quy tắc Cơ chế Khóa Nòng Mở (*Open-Bolt*) & Kẹp Đạn (*Stripper Clip*):**
> - `WPN_MAT49` và `WPN_PPSh41` là súng **khóa nòng mở** (`OpenBolt = true`, `ChamberRoundSupported = false`): Không bao giờ có "+1 viên trong nòng". Nếu nạp chiến thuật khi còn đạn (`ReloadTacticalSec`), khóa nòng đã mở sẵn nên chỉ cần thay băng (`2.15s` / `3.75s`). Nếu bắn cạn băng (`ReloadEmptySec`), khóa nòng sập về trước nên bắt buộc kéo lại tay kéo khóa nòng (`2.65s` / `4.40s`), phát tiếng *CLACK* lớn mà AI địch trong bán kính `12 m` có thể nghe thấy!
> - `WPN_MosinM44`: Bắn hết 5 viên sẽ nạp cả kẹp 5 viên (`3.60s`). Nếu còn `1–4` viên, người chơi mở khóa nòng giữ viên đạn trên bằng ngón cái rồi ấn từng viên lẻ (`1.10s` mở/đóng + `0.55s` mỗi viên; có thể nhấn `Fire` để ngắt ngang nạp lẻ và đóng khóa nòng bắn ngay!).

### 6.2. Gập Súng Khi Sát Tường (`Wall-Obstruction Pullback — High/Low-Ready`)
Tránh hoàn toàn lỗi nòng súng đâm xuyên qua tường gạch hoặc bao cát khi đánh CQB trong hầm ngầm *Hầm Ngầm* và giao thông hào `135 cm`:
- **Truy vết va chạm mỗi tick:** Bắn *Sphere Trace* (bán kính `4.5 cm`) từ tâm vai/ngực dọc theo trục nòng tới chiều dài `ObstructionPullbackCm` (`74 cm` cho M44 có lê gập, `56 cm` cho MAT-49, `64 cm` cho PPSh-41, `35 cm` cho Thủ pháo).
- **Hệ số nén mượt (`CompressionAlpha ∈ [0.0, 1.0]`):**
  - `0.00 – 0.25`: Giật lùi nhẹ báng súng áp sát vai, vẫn bắn bình thường.
  - `0.25 – 0.65`: Xoay mượt súng lên tư thế **High-Ready** (trong cửa hầm/lô cốt hẹp) hoặc hạ xuống **Low-Ready** (khi áp sát bờ bao cát thấp). Người chơi vẫn có thể bóp cò nhưng **đạn bay theo đúng hướng nòng súng đang chúc/ngẩng thực tế**.
  - `> 0.65` (tường cách ngực `< 25 cm`): Gập sát hoàn toàn vào ngực (`State = WallCompressed`), tạm khóa bóp cò tránh tự nổ mảnh vào mặt; lập tức bung súng ra trong `0.14s` ngay khi lùi `15 cm` hoặc nghiêng người `Lean Q/E` qua mép tường.
- **Ngoại lệ Lỗ Châu Mai (`Embrasure Assist`):** Khi tia trung tâm từ nòng súng thông thoáng xuyên qua lỗ châu mai lô cốt (`90 × 35 cm`) `>= 120 cm`, hệ thống tự động thu hẹp bán kính quét xuống `2.0 cm` để súng thò gọn qua khe bắn mà không bị mép gỗ gây gập súng giả.

### 6.3. Máy Trạng Thái Vũ Khí Xác Định (`WeaponStateMachine` — Zero Soft-Lock)

| Trạng thái (`EWeaponState`) | Thời lượng / Điều kiện thoát | Được phép ngắt bởi (`InterruptibleBy`) | Timeout an toàn (`SafetyTimeoutSec`) |
| :--- | :--- | :--- | :---: |
| `Ready` | Chờ lệnh người chơi | Mọi hành động hợp lệ | `∞` |
| `Firing` | `MinTimeBetweenShotsSec` (SMG) hoặc 1 frame xung bắn (Bolt) | `Stunned`, `WallCompressed` (>0.65) | `0.5s` |
| `BoltCycling` | `BoltCycleSec` (`1.25s` M44 / `1.15s` MAS-36) | `SwapWeapon`, `Sprint`, `Stunned` *(nếu bị ngắt trước 75%, cần hoàn tất kéo khóa khi quay lại `Ready`)* | `2.0s` |
| `CheckingMag` | `DiegeticAmmoCheckSec` (`0.90–1.50s`) | **`Fire` (ngắt tức thì!)**, `ADS`, `Sprint`, `ThrowGrenade`, `Stunned` | `2.2s` |
| `ReloadingClip` | `ReloadEmptySec` (`3.60s` M44) | `SwapWeapon`, `Sprint`, `Stunned` | `5.0s` |
| `ReloadingSingle` | `1.10s + 0.55s × N` (M44 nạp lẻ) | **`Fire` (đóng khóa nòng bắn ngay!)**, `SwapWeapon`, `Sprint`, `Stunned` | `5.5s` |
| `ReloadingMag` | `ReloadEmptySec` / `ReloadTacticalSec` (MAT-49 / PPSh-41) | `SwapWeapon`, `Sprint`, `Stunned` | `5.5s` |
| `ThrowingGrenade` | Prime (`0.55s`) + Hold (`<= 3.5s`) + Release (`0.60s`) | `Stunned` *(rơi lựu đạn đã rút chốt ngay dưới chân!)* | `5.5s` |
| `SprintingLowReady` | Giữ `Shift` khi di chuyển tiến | Thả `Shift`, `Fire` (delay bung súng `0.18s`), `ADS`, `Stunned` | `∞` |
| `WallCompressed` | `CompressionAlpha > 0.65` | Rời xa vật cản (`< 0.60`), `Lean Q/E`, `Stunned` | `∞` |
| `Bandaging` | Giữ `H` đủ `3.0s` | Thả `H`, `Fire`, `Sprint`, `Stunned` | `4.0s` |
| `Stunned` | Sóng xung kích bộc phá 960 kg / nổ gần (`1.2–2.2s`) | Hết thời gian choáng | `3.0s` |

---

## 7. Hệ Thống Áp Chế (`Suppression`), Thể Lực (`Stamina`) & Sóng Xung Kích 960 kg

### 7.1. Áp Chế Chiến Trường (`Suppression`: `0 – 100`)
- **Tích lũy:**
  - Đạn siêu thanh rít qua đầu (`<= 250 cm` với Player, `<= 180 cm` với AI): cộng `18–32` điểm tùy cỡ đạn (xem trường `Suppression` trong `weapons-1954-hill-a1.json`).
  - Đạn bắn vỡ gỗ/bắn bùn ngay bên cạnh (`<= 200 cm`): cộng `+18` điểm + văng bụi/bùn rìa thấu kính.
  - Lựu đạn nổ trong `<= 800 cm` hoặc **Khối Bộc Phá 960 kg Hồi 3**: lập tức đẩy lên **`100` điểm** + kích hoạt `snapshot:/Audio/Tinnitus_Authentic` (hoặc `snapshot:/Audio/Tinnitus_SafeMuffled` khi bật `TinnitusSafeMode = 1`, hồi phục trong `4.5s`).
- **Suy giảm:** `-12 điểm/giây` (Player) sau `1.2s` không bị bắn áp chế; `-15 điểm/giây` (AI, khớp `tactical-squad-ai-and-cover`).
- **Tác động lên Gunplay (Tuyệt đối KHÔNG bẻ lệch ngẫu nhiên hướng đạn khỏi nòng 3D!):**
  - Biên độ dao động thở (*Sway*) tăng mượt từ `1.0×` lên `1.85×` tại `Suppression = 100`.
  - Xung giật Pitch khi bắn tăng tối đa lên `1.35×` (cánh tay căng cứng dưới làn đạn).
  - Rung nhịp tim Perlin tăng theo `HeartRateBPM` (`72 -> 165 BPM`), **luôn nhân với `CameraStabilityMode`**.
  - Ở ngưỡng `>= 75`, áp dụng làm tối nhẹ góc biên (`Vignette +0.15`) giúp cảm nhận cơn co hẹp tầm nhìn (*tunnel vision*) tự nhiên mà không gây chóng mặt.

### 7.2. Thể Lực Chiến Hào (`Stamina`: `0 – 100`)
- **Tiêu hao:** Chạy nước rút (`Sprint`): `-16/giây` trên nền đất khô, **`-20/giây` (`1.25×`)** khi lội bùn/nước sâu đáy hào Đồi A1; Nhín thở ngắm sắt (`Hold Breath` khi ADS): `-18/giây` (tối đa `~4.5s` giữ tĩnh).
- **Hồi phục:** Đứng/ngồi yên sau `0.8s`: `+24/giây`; Đi bộ thường: `+14/giây`.
- **Hiệu ứng cạn thể lực (`Stamina < 30`):** Không thể chạy nhanh, không thể nhín thở, tiếng thở dốc to dần trong micro đeo ngực, biên độ lắc đầu nòng khi ADS tăng `1.6×` — buộc người chơi di chuyển từng chặng ngắn từ hố pháo này sang hố pháo khác đúng chiến thuật thực tế.

### 7.3. Quy Tắc Tương Tác Khối Bộc Phá 960 kg (Hồi 3 Climax)
- Khi tiểu đội trưởng đếm ngược `5s` trước lúc điểm hỏa khối bộc phá 960 kg dưới lòng Đồi A1:
  - Nếu người chơi đã **`Crouch` hoặc `Prone`** nép sát thành hào `195 cm`: nhận rung địa chấn + `Suppression = 100` + lóa sáng + `Tinnitus` (`4.5s`) + vệt bùn đỏ trên kính, giữ nguyên quyền điều khiển (`0` sát thương).
  - Nếu người chơi **đứng thẳng ló đầu khỏi mép hào**: sóng xung kích hất ngã về trạng thái `Prone`, gây `35 HP` sát thương chấn động và kích hoạt `Stunned` trong `2.2s` trước khi tiểu đội hô xung phong sang Hồi 4.

---

## 8. Hợp Đồng Tích Hợp Liên Phòng Ban (Handoff Contracts)

### 8.1. Cho `fps-gameplay-programmer` (`src/gameplay/core/` & `ue5/`)
- Đọc trực tiếp [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json) và [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json) vào `UWeaponDataAsset` và lõi pure-C++20 (biên dịch & unit-test độc lập trong GitHub Codespaces `$0`).
- **4 C++ Delegates bắt buộc phát sóng:**
  1. `OnWeaponFired(WeaponId, MuzzleLoc, MuzzleDir, LoudnessDb, IsIndoor)`
  2. `OnBulletWhizNear(ListenerLoc, VelocityMPS, DistanceCm, SuppressionImpulse)`
  3. `OnBulletPenetrated(SurfaceId, EntryLoc, ExitLoc, WallThicknessCm, RetainedEnergyRatio)`
  4. `OnExplosiveDetonated(Origin, LethalRadiusCm, TinnitusRadiusCm, YieldKgTNT)`

### 8.2. Cho `tactical-ai-programmer` (`src/ai/`)
- Kho vũ khí địch Đồi A1 dùng **`WPN_MAT49`** (Lính Dù/Lê dương CQB), **`WPN_MAS36`** (`FR-01` / Lính gác & Xạ thủ lô cốt — `player_usable: false`), và **`WPN_OF37_ThuPhao`**.
- **Kích hoạt cảm nhận thính giác & thị giác từ JSON:** Đọc `Acoustics.AIHearingRadiusM` (`85–160 m`) và `MuzzleFlashDetectMultiplier` (`1.6–2.4×` đặc biệt hiệu lực vào ban đêm `EV -1.5` Hồi 1–2!).
- **Tản xạ phát đầu nhân tính:** 1–2 viên đầu khi mới khóa mục tiêu cộng `±3.5°` trước khi co về `±1.0°` (`WPN_MAS36`) hoặc `±1.8°` loạt 4–6 viên (`WPN_MAT49`).
- **Phản ứng lựu đạn:** Khi `WPN_OF37_ThuPhao` chạm đất trong `AIScatterDetectRadiusCm = 600 cm`, trễ phản xạ người `0.35s` → hô *"Grenade!"* → tản khỏi véc-tơ nổ hoặc nằm sấp sau bao cát `>= 30 cm`.

### 8.3. Cho `spatial-audio-ux-director` (`design/audio-ui/`)
- Mọi sự kiện súng khớp 1:1 với khóa `FMODFireEvent` và bảng `FMODEvents` trong [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json):
  - `event:/Weapons/WPN_MosinM44/Fire` (nhấn mạnh âm thanh chói nén micro trong lô cốt `IsIndoor = 1.0` và độ vang thung lũng dài `2.8s`)
  - `event:/Weapons/WPN_MAT49/Fire`
  - `event:/Weapons/WPN_PPSh41/Fire` (vòng lặp tốc độ 900 RPM + tail rời từng viên cuối)
  - `event:/Weapons/WPN_OF37_ThuPhao/Detonate` + `snapshot:/Audio/Tinnitus_Authentic` / `snapshot:/Audio/Tinnitus_SafeMuffled` (tuân thủ nút bật/tắt **Tinnitus Safe Filter**)
  - `event:/Weapons/WPN_MAS36/Fire` (âm thanh đặc trưng phía địch cho phép người chơi phân biệt súng ta – súng địch bằng tai!)
- Mọi sự kiện va chạm vật liệu khớp 1:1 `ImpactAudioTag` (`event:/Impacts/Bullets/Rifle_<Surface>`) & `FMODSurfaceType` (`Wood`, `ColonialBrick`, `WetMudSandbag`, `BunkerConcrete`, `CorrugatedIron`) và hệ số truyền âm `SteamAudioTransmission` trong [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json) lẫn [sfx-manifest.json](file:///d:/projects/game/design/audio-ui/sfx-manifest.json).

### 8.4. Cổng Tự Động Kiểm Chứng QA (`fps-qa-performance-auditor` — Wave 3)
Toàn bộ các ràng buộc sau đã được xác thực toán học và sẵn sàng cho `qa/automated-checks/validate_project54_contracts.py`:
- [x] Đúng 4 vũ khí `player_usable: true` (`WPN_MosinM44`, `WPN_MAT49`, `WPN_PPSh41`, `WPN_OF37_ThuPhao`) + 1 vũ khí địch gắn cờ rõ `player_usable: false` (`WPN_MAS36`).
- [x] Mọi vũ khí bắn đạn (`IsFirearm: true`) có `350 <= MuzzleVelocityMPS <= 850` (`820`, `390`, `488`, `820`), `MagCapacity > 0`, `SpawnFromCameraCenter == false`.
- [x] Mọi vũ khí đều thỏa mãn `0.55 <= SpringDamping / (2 * sqrt(SpringStiffness)) <= 1.15` (cả tịnh tiến `0.675–0.850` lẫn xoay `0.750–0.850`).
- [x] `DeadzoneMaxYawDeg.ADS` (`2.2°–2.5° <= 3.0°`) nhỏ hơn nghiêm ngặt `DeadzoneMaxYawDeg.Hipfire` (`11.0° ∈ [8°, 14°]`).
- [x] Trong `penetration-matrix.json`, mọi cỡ đạn có `MaxPenetrationCm < 30.0` trên `WetMudSandbag` (`<= 18.0 cm`) và `== 0.0` trên `BunkerConcrete`; toàn bộ **6/6 thẻ `material_tag`** của `blockout-coordinates.json` (`Brick_Masonry`, `Clay_Mud`, `Sandbag_Wet`, `Wood_Medium`, `Wood_Thick`, `Wood_Timber`) đều được ánh xạ đầy đủ.
- [x] 100% sự kiện chính (`FMODFireEvent`), phụ (`FMODEvents`) và va chạm (`ImpactAudioTag`) khớp hoàn toàn 1:1 với `design/audio-ui/sfx-manifest.json`.
- [x] 100% IP gốc thương mại sạch (không sử dụng tên nhân vật/tài sản có bản quyền từ sản phẩm 2011) và 100% chuỗi công cụ `$0`.
