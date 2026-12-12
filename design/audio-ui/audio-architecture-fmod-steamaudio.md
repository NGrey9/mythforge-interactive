# Project: 54 — Spatial Acoustic Audio Architecture (FMOD Indie Free + Steam Audio)

| Trường hợp đồng | Giá trị khóa (LOCKED — Wave 1B) |
| :--- | :--- |
| **Chủ sở hữu tài liệu** | `spatial-audio-ux-director` (`design/audio-ui/`) |
| **Ngăn xếp công nghệ (`$0.00`)** | **FMOD Studio (Indie Free `< $200K`)** + **Steam Audio SDK v4.5+ (Apache 2.0)** + **UE5 Native Integration** |
| **Nguồn âm thương mại hợp pháp** | **Sonniss GDC Free Bundles** · **Freesound CC0** · **Audacity / Vital Free** · **MythForge Original Dry VO (`$0`)** |
| **Ngân sách hiệu năng âm thanh** | `<= 1.2 ms` Audio Thread CPU · `<= 180 MB` Bank RAM · `48` Real Voices (`128` Virtual) · `48 kHz / 24-bit` |
| **Bối cảnh mục tiêu** | **Đồi A1 (*Eliane 2*), Đêm 6/5 – Rạng sáng 7/5/1954** (Vertical Slice 10–15 phút) |
| **Hợp đồng liên kết** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md) · [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md) · [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md) · [sfx-manifest.json](file:///d:/projects/game/design/audio-ui/sfx-manifest.json) |

---

## 1. Triết Lý Âm Thanh Zero-HUD & Ngăn Xếp `$0.00` Thương Mại Sạch

Trong một tựa game **Bodycam Tactical FPS không có minimap, không có mũi tên báo hướng sát thương và không có dấu chỉ lựu đạn**, **âm thanh không gian 3D đảm nhiệm 50% độ chân thực quang-thính học và 100% năng lực nhận thức chiến trường (*Situational Awareness*)**. Người chơi phải nghe ra tiếng đế giày đinh lính dù Pháp cạo lên gạch vữa vỡ ở phòng bên cạnh, phân biệt tiếng kéo khóa nòng MAS-36 địch sau lỗ châu mai, cảm nhận sự bóp nghẹt cơ học của micro đeo ngực khi khẩu Mosin-Nagant M44 khai hỏa trong hầm gỗ hẹp, và phản xạ nằm rạp khi nghe tiếng hô *"Grenade!"* xuyên qua tường đất đỏ.

### 1.1. Ngăn Xếp Công Nghệ Âm Thanh 100% Miễn Phí & Sạch Pháp Lý (`$0.00`)

| Lớp kỹ thuật | Công cụ / Thư viện khóa | Giấy phép & Điều kiện thương mại | Vai trò cụ thể trong Project: 54 |
| :--- | :--- | :--- | :--- |
| **Audio Middleware** | **FMOD Studio 2.02+** | **Indie Free License (`$0`)** — miễn phí 100% thương mại cho dự án có tổng ngân sách phát triển `< $200,000 USD` (chỉ cần hiện logo FMOD ở màn hình Credits/Splash). *(Fallback tương thích: **UE5 MetaSounds** miễn phí đi kèm UE5).* | Quản lý sự kiện 5 lớp tiếng súng, trộn bus động (*Sidechain Ducking*), mô phỏng nén micro đeo ngực (*Chest-Mic Limiter*), snapshot ù tai `Tinnitus`, và nạp bank không đồng bộ. |
| **3D Spatializer & Occlusion** | **Steam Audio SDK v4.5+** (`phonon_fmod.dll` + UE5 Steam Audio Plugin) | **Apache 2.0 (100% Miễn phí thương mại, mã nguồn mở, 0% royalty)** | Định vị **HRTF 3D**, **Real-Time Geometry Occlusion** xuyên chiến hào đất đỏ & tường gỗ/gạch, **Frequency-Dependent Transmission**, và **Hybrid Convolution Reverb**. |
| **Nguồn SFX gốc** | **Sonniss GDC Free Audio Bundles (2015–2024)** + **Freesound.org (chỉ lọc CC0 Public Domain)** | **Royalty-Free thương mại / CC0** — tuyệt đối KHÔNG dùng file CC-BY-NC, Sampling+, hay trích xuất (*rip*) từ game khác. | Lớp nổ đầu nòng, cơ khí khóa nòng/vỏ đạn, bùn đất, vụ nổ thuốc nổ mạnh, mưa gió mùa, mảnh vỡ gỗ/gạch. |
| **Tổng hợp & Hậu kỳ DSP** | **Audacity (GPL)** · **Vital Synth (Free)** · **TDR Nova / TDR Kotelnikov (Free Edition)** | **100% Miễn phí thương mại** | Tổng hợp lớp siêu trầm `20–120 Hz` (khối bộc phá 960 kg), thiết kế tín hiệu ù tai `4.2 kHz` chuẩn hóa âm lượng, EQ màu micro dã chiến 1954. |
| **Lồng tiếng VI / FR** | **MythForge Original Dry Mono VO (`48 kHz / 24-bit WAV`)** | **100% IP gốc MythForge Interactive** (tình nguyện viên / nội bộ bản ngữ Việt & Pháp, thu khô trong phòng kín) | 69 dòng thoại & tiếng thở chiến hào nguyên bản trong [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md). |

> **Cổng kiểm duyệt pháp lý (`P0 Blocker`):** Cấm tuyệt đối mọi gói SFX trả phí (*Boom Library, Pro Sound Effects, Soundly Pro*) và cấm trích xuất bất kỳ tệp âm thanh nào từ tựa game năm 2011 của Emobi Games hay các game FPS thương mại khác.

### 1.2. Ngân Sách Hiệu Năng Audio (Bảo Vệ Mục Tiêu `60 FPS / <= 16.6 ms`)
- **Audio Thread CPU Budget:** `<= 1.2 ms` trung bình (`<= 1.8 ms` đỉnh khi kích nổ khối bộc phá 960 kg + 8 AI đồng thời khai hỏa).
- **Steam Audio Raycast Budget:** Giới hạn `128` Real-Time Direct Occlusion rays/frame + **Pre-Baked Static Pathing & Reverb Probes** (cách nhau `400 cm` dọc chiến hào & trong hầm ngầm, nướng sẵn 1 lần trong UE5 Editor) -> giảm >70% tải CPU so với full dynamic raytracing.
- **Voice Polyphony:** Tối đa **`48` Real Voices** (`128` Virtual Voices) với cơ chế **Priority Stealing** (ưu tiên: `Tactical Threat Callouts` > `Supersonic Bullet Snap` > `Player Weapon` > `Explosions` > `Enemy Footsteps` > `Distant Gunfire` > `Shell Casings`).
- **RAM Footprint:** `<= 180 MB` tổng các SoundBank nạp cùng lúc (Vũ khí + Foley + VO nạp vào RAM dưới dạng Vorbis Q7/ADPCM; Ambience mưa/pháo xa dùng **Streaming** để tiết kiệm RAM).

---

## 2. Kiến Trúc Mixer FMOD, Sidechain Ducking & Hiệu Ứng Nén Micro Đeo Ngực

Để đạt được **"Chất Bodycam"** không thể nhầm lẫn mà vẫn bảo toàn độ rõ của các khẩu lệnh chiến thuật tiếng Pháp/Việt, cây Bus FMOD được thiết kế theo mô hình **Acoustic Survival Mixing**:

```mermaid
flowchart TD
    M["bus:/Master<br/>Brickwall Limiter -0.3 dBFS<br/>ChestMic Saturation (MicClipDrive)"]
    TP["bus:/Master/Tactical_Priority<br/>(KHÔNG bị duck bởi tiếng súng)"]
    W["bus:/Master/Weapons"]
    E["bus:/Master/Explosions"]
    V["bus:/Master/Voices"]
    F["bus:/Master/Foley_And_Impacts"]
    A["bus:/Master/Ambience"]
    U["bus:/Master/UI_Minimal<br/>(Chỉ Menu/Settings — TẮT trong chiến đấu)"]

    M --> TP
    M --> W
    M --> E
    M --> V
    M --> F
    M --> A
    M --> U

    TP --> TP1["Threat_Telegraphs<br/>(FR Grenade/Reload, VI Cảnh báo)<br/>Occlusion Floor: -12 dB"]
    TP --> TP2["Supersonic_Snaps<br/>(<= 250 cm Crack/Whiz)"]

    W --> W1["Player_Weapons<br/>(Kích hoạt Chest-Mic Limiter khi IsIndoor > 0.7)"]
    W --> W2["AI_Weapons<br/>(Steam Audio HRTF + Occlusion)"]

    E --> E1["Concussive_Blasts<br/>(OF-37, Mortar, 960 kg TNT -> Tinnitus)"]
    E --> E2["Debris_And_Impacts"]

    V --> V1["Squad_VI (Cooldown >= 4.0s)"]
    V --> V2["Defenders_FR (Steam Audio Spatial)"]
    V --> V3["Player_Breath_Foley (Near-Field 2D)"]

    F --> F1["Footsteps_Enemy (+2.5 dB @ 1.8-4 kHz)"]
    F --> F2["Footsteps_Player_Ally"]
    F --> F3["Bullet_Impacts & Shell_Casings"]
    F --> F4["Weapon_Handling (Hold R MagCheck, Bandage)"]

    A --> A1["Weather_Rain_Wind (Ducked by IsIndoor)"]
    A --> A2["Distant_Valley_War (Mường Thanh 105mm)"]
```

### 2.1. Ma Trận Sidechain Ducking Thông Minh (Chống Nghẹt Âm Zero-HUD)
| Nguồn kích hoạt (Trigger Bus) | Bus bị nén giảm (Target Bus) | Mức nén (`dB`) | Attack / Release | Mục đích chiến thuật & Quang-thính học |
| :--- | :--- | :--- | :--- | :--- |
| `Threat_Telegraphs` (`"Grenade!"`, `"Lựu đạn!"`) | `Ambience`, `AI_Weapons` (`> 25 m`) | `-6.0 dB` / `-3.5 dB` | `15 ms` / `350 ms` | Đảm bảo tiếng hô lựu đạn không bao giờ bị tiếng mưa hoặc tiếng súng xa nuốt chửng. |
| `Player_Weapons` (khi `IsIndoor >= 0.7`) | `Ambience`, `Distant_Valley_War`, `Footsteps_Player_Ally` | `-9.0 dB` | `3 ms` / `280 ms` | Tái tạo đúng hiện tượng **AGC/Limiter của micro gắn ngực bị sập** ngay sau phát súng nổ chói trong lô cốt hẹp rồi hồi dần tiếng mưa! |
| `Concussive_Blasts` (trong `<= 800 cm`) | Toàn bộ `Weapons`, `Voices`, `Ambience` (qua Snapshot `Tinnitus`) | `-14 dB` (kèm LPF `600 Hz`) | `10 ms` / `4,500 ms` | Mô phỏng phản xạ co cơ màng nhĩ (*acoustic stapedius reflex*) sau nổ lựu đạn/bộc phá 960 kg. |
| `Supersonic_Snaps` (đạn sượt `<= 250 cm`) | `Ambience` | `-5.0 dB` | `2 ms` / `180 ms` | Tạo cú giật mình sắc lẹm khi đạn trường 7.5mm Pháp xé gió ngay sát tai. |
| `Player_Breath_Foley` (khi `HealthPct < 35%`) | `Distant_Valley_War` | `-4.0 dB` | `120 ms` / `600 ms` | Tăng cảm giác tập trung đường hầm (*tunnel hearing*) lúc bị thương nặng và băng bó. |

### 2.2. Chuỗi Xử Lý Micro Đeo Ngực 1954 (`ChestMic_ClipDrive` trên `bus:/Master`)
Khác với game FPS điện ảnh sạch sẽ kiểu Hollywood, âm thanh *Bodycam* thật có đặc trưng vật lý của **màng micro chịu áp suất âm > 130 dB SPL**:
1. **High-Pass Safety Filter:** `28 Hz` (`12 dB/oct`) loại bỏ DC offset nhưng giữ nguyên dải rung chấn `35–90 Hz` của bộc phá 960 kg.
2. **Dynamic Soft-Clipper / Saturator:** Kích hoạt tuyến tính theo tham số `MicClipDrive` (`0.0` ngoài trời yên tĩnh -> `0.85` khi bắn `WPN_MosinM44` trong lô cốt gỗ hoặc lúc kích nổ bộc phá). Tạo méo hài bậc lẻ nhẹ ở dải `1.5–5 kHz` trong `25–55 ms` đầu của xung áp suất — **tạo cảm giác footage thực tế ngay lập tức mà không gây chói rách loa người chơi**.
3. **Final True-Peak Limiter:** Trần `-0.3 dBFS`, Lookahead `1.5 ms`, Release `60 ms` đảm bảo chuẩn phát hành Steam (`-14 LUFS` integrated loudness trong giao tranh trung bình).

---

## 3. Công Thức 5 Lớp Tiếng Súng Lịch Sử 1954 (5-Layer Gunshot Architecture)

**Quy tắc tuyệt đối:** Không một vũ khí nào được dùng 1 tệp `.wav` phẳng. Mọi sự kiện `event:/Weapons/<WeaponId>/Fire` (và `Detonate` cho `WPN_OF37_ThuPhao`) đều gồm **5 lớp âm thanh tách biệt** điều khiển thời gian thực bằng tham số FMOD:

### 3.1. Bảng Tham Số FMOD Toàn Cục & Cục Bộ (Parameters Contract)
| Tên tham số FMOD | Phạm vi / Kiểu | Phạm vi (Scope) | Nguồn cập nhật từ UE5 C++ |
| :--- | :--- | :--- | :--- |
| `DistanceM` | `0.0 – 250.0` (`Float`, meters) | Local (Built-in Distance) | Tự động từ vị trí Emitter -> Listener |
| `IsIndoor` | `0.0` (Hào mở) – `1.0` (Lô cốt/Hầm kín) | Local + Global | `UProject54AudioSubsystem` bắn 6 tia lên/ngang (tỷ lệ trần che phủ, nội suy mượt `0.15s`) |
| `WallOcclusion` | `0.0` (Thông thoáng) – `1.0` (Che kín) | Local | Trả về từ **Steam Audio Direct Occlusion / Transmission** |
| `SurfaceType` | Labeled (`0:Wood`, `1:ColonialBrick`, `2:WetMudSandbag`, `3:BunkerConcrete`, `4:CorrugatedIron`) | Local | `EPhysicalSurface` từ LineTrace mặt đất / điểm chạm đạn |
| `BlastProximityM` | `0.0 – 50.0` (`Float`, meters) | Local | Khoảng cách từ tâm nổ (`OF-37` / `960 kg TNT`) tới người chơi |
| `HealthPct` | `0.0 – 100.0` (`Float`) | Global | `UHealthComponent` của `SQ_PLAYER` |
| `StaminaPct` | `0.0 – 100.0` (`Float`) | Global | `UMovementComponent` (điều khiển nhịp thở `LOC_PLY_FOLEY_01`) |
| `SuppressionLevel` | `0.0 – 1.0` (`Float`) | Global | Bộ đếm đạn sượt `<= 250 cm` (suy giảm sau `2.5s`) |
| `TinnitusSafeMode` | `0` (`Off` — Authentic) / `1` (`On` — Safe Muffled) | Global | Lưu trong `UserComfortSettings.json` (P0 Accessibility) |
| `MicClipDrive` | `0.0 – 1.0` (`Float`) | Global | Tính tự động từ SPL tại vị trí người chơi (`IsIndoor × WeaponSPL`) |

### 3.2. Đặc Tả 5 Lớp Chi Tiết Cho Toàn Bộ 5 Vũ Khí Đồi A1 (1954)

#### 1) `WPN_MosinM44` — Mosin-Nagant M44 / Type 53 (`7.62×54mmR`, `820 m/s`, Bolt-Action)
*Chữ ký thính học: Khẩu carbine nòng ngắn sinh ra **cú nổ áp suất đầu nòng hung bạo nhất** trong trận địa — chát chúa, nén sập micro khi bắn trong lô cốt gỗ, kết thúc bằng tiếng kéo khóa nòng sắt nặng tay đầy uy lực.*
- **FMOD Events:** `event:/Weapons/WPN_MosinM44/Fire`, `event:/Weapons/WPN_MosinM44/BoltCycle`, `event:/Weapons/WPN_MosinM44/ReloadClip` (`Reload_StripperClip`), `event:/Weapons/WPN_MosinM44/ReloadSingle` (`Reload_SingleRound`), `event:/Weapons/WPN_MosinM44/AmmoCheck`, `event:/Weapons/WPN_MosinM44/DryFire`, `event:/Weapons/Shared/ShellDrop_Rifle`.
- **Layer 1 — Mechanical Core (`0–5 m`):** Tiếng kim hỏa đập chốt sắc lạnh + tiếng rung gỗ báng súng (`15 ms` trước/cùng đỉnh nổ); tiếp nối bởi sự kiện `BoltCycle` (gạt chốt lên -> kéo lùi -> vỏ đồng văng rơi theo `SurfaceType`: đanh trên `BunkerConcrete`/`CorrugatedIron`, ục nhẹ trên `WetMudSandbag`).
- **Layer 2 — Muzzle Transient Crack (`0–45 m`):** Xung nổ siêu thanh cực gắt đặc trưng nòng ngắn M44 (`1.2–6 kHz` peak, độ dài `35 ms`), đẩy `MicClipDrive = 0.65` (ngoài trời) -> `0.90` (trong hầm).
- **Layer 3 — Indoor Slapback Reverb (`IsIndoor = 1.0`):** Phản xạ sớm gắt `0.40–0.85s` dội vào ván thông & tường gạch lô cốt; tăng nhẹ dải `800 Hz – 2.5 kHz` để tạo cảm giác choáng tai chân thực.
- **Layer 4 — Exterior Valley Tail (`IsIndoor = 0.0`):** Đuôi vang trầm dội dài **`2.2 – 3.2s`** lăn từ đỉnh Đồi A1 xuống thung lũng Mường Thanh; tự động chuyển sang tiếng nổ trầm đục ở `DistanceM > 60 m` (LPF trượt xuống `2.4 kHz`).
- **Layer 5 — Sub-Bass Body Thump (`45–115 Hz`):** Cú giật nặng vào lồng ngực gắn micro (`80 ms` punch) đồng bộ hóa với cú giật vai `KickBackCm`.

#### 2) `WPN_MAT49` — Tiểu Liên Pháp MAT-49 (`9×19mm Parabellum`, `390 m/s`, `600 RPM`)
*Chữ ký thính học: Khóa nòng mở (*open-bolt*) dập lạch cạch nhịp đều `10 phát/giây`, đanh gọn, ít chói hơn súng trường nhưng cực kỳ sắc nét trong giao chiến hào hẹp `3–20 m`.*
- **FMOD Events:** `event:/Weapons/WPN_MAT49/Fire` (Multi-shot tail + loopable transient), `event:/Weapons/WPN_MAT49/BoltCock`, `event:/Weapons/WPN_MAT49/ReloadEmpty`, `event:/Weapons/WPN_MAT49/ReloadTactical`, `event:/Weapons/WPN_MAT49/AmmoCheck`, `event:/Weapons/WPN_MAT49/DryFire`, `event:/Weapons/Shared/ShellDrop_SMG`.
- **Layer 1 — Mechanical Core (`0–5 m`):** Tiếng bệ khóa nòng sắt nặng trượt dập (*open-bolt clack*) rất đặc trưng + tiếng băng đạn thẳng hơi rung nhẹ + chuỗi vỏ đạn `9mm` rơi lanh canh/lộp bộp theo `SurfaceType`.
- **Layer 2 — Muzzle Transient Crack (`0–30 m`):** Tiếng nổ đanh, ngắn (`18 ms`), tập trung dải `900 Hz – 4.5 kHz`, ít đuôi lửa đầu nòng hơn M44 (`MicClipDrive = 0.35` ngoài trời / `0.60` trong hầm).
- **Layer 3 — Indoor Slapback Reverb (`IsIndoor = 1.0`):** Phản xạ vách hào/lô cốt ngắn `0.35–0.65s`, tạo nhịp "tạch-tạch-tạch" sắc bén báo hiệu lính dù Pháp đang áp sát trong hành lang hầm ngầm.
- **Layer 4 — Exterior Valley Tail (`IsIndoor = 0.0`):** Đuôi vang trung bình `1.2 – 1.8s`, suy hao nhanh hơn súng trường sau `80 m`.
- **Layer 5 — Sub-Bass Body Thump (`65–130 Hz`):** Đập gọn, nhẹ và nhanh, theo kịp nhịp `600 RPM` mà không gây đục (*muddy*) dải trầm.

#### 3) `WPN_PPSh41` — Tiểu Liên Băng Trống PPSh-41 (`7.62×25mm Tokarev`, `488 m/s`, `900 RPM`)
*Chữ ký thính học: Cơn "bão thép" `15 phát/giây` xé vải đặc trưng chiến hào Hồi 4 — âm sắc cao, dồn dập dữ dội, vỏ thép bay dày đặc và tiếng lò xo băng trống nặng nề.*
- **FMOD Events:** `event:/Weapons/WPN_PPSh41/Fire` (hỗ trợ cả Semi & Auto nhịp `900 RPM`), `event:/Weapons/WPN_PPSh41/BoltCock`, `event:/Weapons/WPN_PPSh41/ReloadDrumEmpty`, `event:/Weapons/WPN_PPSh41/ReloadDrumTactical`, `event:/Weapons/WPN_PPSh41/AmmoCheckWeight` (`AmmoCheck`), `event:/Weapons/WPN_PPSh41/FireModeSwitch`, `event:/Weapons/WPN_PPSh41/DryFire`, `event:/Weapons/Shared/ShellDrop_SMG`.
- **Layer 1 — Mechanical Core (`0–5 m`):** Tiếng cơ cấu khóa nòng dập siêu nhanh (`66 ms/viên`) + tiếng trống đạn 71 viên cộng hưởng kim loại rỗng nhẹ + mưa vỏ đạn `7.62×25` văng liên tục.
- **Layer 2 — Muzzle Transient Crack (`0–38 m`):** Đạn `7.62×25mm Tokarev` có sơ tốc cao (`488 m/s`) nên tiếng nổ sắc và chói hơn `9mm` MAT-49 rõ rệt (đỉnh `1.8–6.5 kHz`), có tiếng "xé gió" của bộ bù giật đầu nòng vát xéo.
- **Layer 3 — Indoor Slapback Reverb (`IsIndoor = 1.0`):** Chuỗi phản xạ chồng chéo dày đặc `0.45–0.90s` khiến cả khoang hầm ngầm rung lên dồn dập (`MicClipDrive = 0.78`).
- **Layer 4 — Exterior Valley Tail (`IsIndoor = 0.0`):** Đuôi vang `1.6 – 2.4s`, âm thanh nhận diện từ xa như tiếng xé bạt dày (*"rèèèè"* đặc trưng của PPSh-41 trong lịch sử).
- **Layer 5 — Sub-Bass Body Thump (`55–120 Hz`):** Chuỗi rung áp suất nối đuôi nhau tạo cảm giác uy hiếp tâm lý mạnh mẽ trong đợt xung phong bình minh Hồi 4.

#### 4) `WPN_MAS36` — Súng Trường Pháp MAS-36 (`7.5×54mm French`, `820 m/s`, Bolt-Action — Vũ khí Địch)
*Chữ ký thính học: Mối đe dọa bắn tỉa chết người từ lỗ châu mai & chiến hào Pháp. Âm sắc khác biệt hoàn toàn với Mosin M44 để người chơi nhận diện hướng súng trường địch chỉ qua tai!*
- **FMOD Events:** `event:/Weapons/WPN_MAS36/Fire`, `event:/Weapons/WPN_MAS36/BoltCycle`, `event:/Weapons/WPN_MAS36/ReloadClip`, `event:/Weapons/WPN_MAS36/ReloadSingle`, `event:/Weapons/WPN_MAS36/DryFire`, `event:/Weapons/Shared/ShellDrop_Rifle`.
- **Layer 1 — Mechanical Core (`0–6 m`):** Tiếng khóa nòng tay cầm cong phía sau (*rear-locking dog-leg bolt*) của MAS-36 có nhịp gạt **nhanh và cao tần hơn** Mosin M44 (`2.2–5 kHz` sắc lạnh) — tín hiệu sống còn khi địch ở sau tường gạch/gỗ!
- **Layer 2 — Muzzle Transient Crack (`0–45 m`):** Nòng dài hơn M44 nên tiếng nổ ít phình tạp âm trầm hơn nhưng sắc bén như roi quất (`1.5–7 kHz`), kèm tiếng rít siêu thanh cực gắt khi bắn về phía người chơi.
- **Layer 3 — Indoor Slapback Reverb (`IsIndoor = 1.0`):** Vang dội kiểu ống hộp khi bắn qua **lỗ châu mai lô cốt `90 × 35 cm`** (lọc cộng hưởng nhẹ quanh `450–900 Hz` — báo hiệu ngay đó là hỏa lực từ trong lỗ châu mai chứ không phải ngoài hào!).
- **Layer 4 — Exterior Valley Tail (`IsIndoor = 0.0`):** Đuôi vang `2.4 – 3.4s` kéo dài thanh mảnh hơn Mosin M44.
- **Layer 5 — Sub-Bass Body Thump (`40–105 Hz`):** Đầm sâu nhưng gọn, ưu tiên độ truyền xa để định vị ổ bắn tỉa địch trên sườn đồi.

#### 5) `WPN_OF37_ThuPhao` — Lựu Đạn OF-37 / Thủ Pháo Bọc Vải (Vũ Khí Nổ Cận Chiến)
*Chữ ký thính học: Âm thanh kíp cháy `3.5–4.5s` là đồng hồ đếm ngược sinh tử; khi nổ phải gây áp suất đập ngực và mưa đất đá rơi lộp độp lên mũ/thấu kính.*
- **FMOD Events:** `event:/Weapons/WPN_OF37_ThuPhao/PinPull`, `event:/Weapons/WPN_OF37_ThuPhao/FuseBurn` (`PinPull_FuzeLoop`), `event:/Weapons/WPN_OF37_ThuPhao/Throw`, `event:/Weapons/WPN_OF37_ThuPhao/Bounce` (`Bounce_Impact`), `event:/Weapons/WPN_OF37_ThuPhao/Detonate` (sự kiện nổ chuẩn khóa), `snapshot:/Audio/Tinnitus` (router tới `Tinnitus_Authentic` / `Tinnitus_SafeMuffled`).
- **Layer 1 — Mechanical / Pre-Detonation (`0–8 m`):** Tiếng giật chốt/dây nụ xòe + tiếng xì lửa kíp cháy (`fuze hiss`, `3–8 kHz`) liên tục + tiếng va đập nảy vật lý theo `SurfaceType` (`WetMudSandbag` rơi bịch im lìm vs `BunkerConcrete`/`CorrugatedIron` lăn lạch cạch cực kỳ đáng sợ!).
- **Layer 2 — Concussive Pressure Crack (`0–35 m`):** Cú xé áp suất cực nhanh (`< 5 ms` attack) không có hiệu ứng "nổ xăng cháy phừng" kiểu phim Hollywood — thuốc nổ mạnh HE nổ **đanh, khô và chát**!
- **Layer 3 — Indoor / Trench Slapback (`IsIndoor = 1.0`):** Khi nổ bên trong lô cốt/hầm ngầm, tiếng nổ bị nén chặt, cộng hưởng mạnh dải `150–600 Hz` và đẩy `MicClipDrive = 0.95`.
- **Layer 4 — Exterior Valley Tail (`IsIndoor = 0.0`):** Sóng nổ dội đồi `2.8 – 4.5s` kèm tiếng đất đá, mảnh gỗ và mảnh tôn rơi rào rào (`Debris_Rain_MudTimber`) trong `1.5 – 3.5s` sau nổ.
- **Layer 5 — Sub-Bass Shockwave (`25–95 Hz`):** Xung chấn siêu trầm truyền qua mặt đất, tự động gọi `snapshot:/Audio/Tinnitus_*` nếu `BlastProximityM <= 8.0 m`.

---

## 4. Bản Đồ Vật Liệu Âm Học & Steam Audio Geometry Occlusion (Đồi A1)

Toàn bộ địa hình chiến hào, lô cốt gỗ-bao cát, hầm ngầm gạch-bê tông và mái tôn sập trên Đồi A1 được gắn thẻ `IPLMaterial` trong **Steam Audio** để mô phỏng chính xác sự **chặn âm (*Occlusion*)**, **truyền âm phụ thuộc tần số (*Frequency-Dependent Transmission*)** và **phản xạ (*Reflection*)**:

### 4.1. Bảng Hệ Số Âm Học Steam Audio Cho 5 Vật Liệu Chuẩn Hợp Đồng
*(Khớp chính xác 5 nhãn `SurfaceType` trong `sfx-manifest.json` và ma trận xuyên phá vật liệu Đồi A1)*

| `SurfaceType` Tag | `ID` | Mô tả địa hình Đồi A1 | Absorption `(Low / Mid / High)` | Scattering | Transmission `(Low / Mid / High)` | Đặc trưng thính giác khi địch ở bên kia vật cản |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **`Wood`** | `0` | Vách gỗ thông lô cốt (`<= 25 cm`), bậc đứng bắn, cửa hầm | `0.15 / 0.11 / 0.10` | `0.25` | `0.22 / 0.10 / 0.04` | Tiếng hô tiếng Pháp và tiếng bước chân xuyên qua vách gỗ nghe trầm ấm, vẫn rõ nhịp đi & tiếng kéo khóa nòng. |
| **`ColonialBrick`** | `1` | Tường gạch Pháp xây *Hầm Ngầm*, vữa trát vỡ vụn | `0.03 / 0.04 / 0.07` | `0.15` | `0.06 / 0.02 / 0.008` | Phản xạ cực gắt trong hành lang hầm; xuyên tường gạch chỉ còn dải trầm `<= 500 Hz` trừ khi âm thanh luồn qua khe cửa (`Pathing`). |
| **`WetMudSandbag`** | `2` | Chiến hào đất sét đỏ ướt (`đất đỏ`), bao cát đắp dày `>= 30 cm` | `0.45 / 0.62 / 0.78` | `0.75` | `0.04 / 0.015 / 0.004` | Hút âm cao tần mạnh (ít vang trong hào đất ướt); chặn gần như hoàn toàn sóng trực tiếp, buộc âm thanh vòng qua góc hào chữ Z (*Steam Audio Pathing*). |
| **`BunkerConcrete`** | `3` | Trần & tường bê tông cốt thép hầm chỉ huy Đỉnh A1 | `0.02 / 0.03 / 0.05` | `0.10` | `0.02 / 0.008 / 0.002` | Phản xạ cứng và lạnh nhất toàn bản đồ; vỏ đạn rơi và tiếng đạn nảy (*ricochet*) cực kỳ sắc bén. |
| **`CorrugatedIron`** | `4` | Tấm tôn lượn sóng lợp hào, mảnh mái nhà sập | `0.18 / 0.09 / 0.06` | `0.30` | `0.30 / 0.18 / 0.12` | Rung lạch cạch khi trúng mưa, mảnh nổ hoặc bước chân dẫm lên; truyền âm rất cao — dễ lộ vị trí nếu đi trên tôn! |

### 4.2. Cấu Hình Steam Audio Trong UE5 + FMOD
- **Direct Occlusion Type:** `Volumetric` (`Source Radius = 35 cm`, `4–8` samples tùy mức độ ưu tiên) — tránh hiện tượng tiếng địch "nhảy bật tắt" đột ngột khi vừa ló vai qua góc hào chữ Z!
- **Transmission Type:** `Frequency Dependent` (tự động áp bộ lọc 3-band EQ theo bảng trên thay vì chỉ giảm âm lượng đều).
- **Acoustic Pathing (Đi vòng qua góc hào & lỗ châu mai):** Nướng sẵn lưới `Audio Probe Batch` (mật độ `400 cm` ngoài chiến hào, `250 cm` trong lô cốt/hầm ngầm) -> âm thanh khẩu lệnh Pháp và tiếng bước chân ở nhánh hào kề bên sẽ **chạy vòng đúng theo lối đi chữ Z và hốc cửa**, giúp người chơi xác định chính xác địch sắp thò ra từ góc trái hay góc phải!
- **Nhận diện Địch-Ta bằng Tiếng Bước Chân (Acoustic Footstep IFF):**
  - **Bộ đội Việt Nam (`SQ_PLAYER`, `ALLY-01..03`):** **Dép cao su (`dép cao su`)** — âm thanh dẻo, tiếng hút bùn đặc trưng (`squelch`) trên `WetMudSandbag`, bước nhẹ trên `Wood`/`ColonialBrick`.
  - **Quân Liên Hiệp Pháp (`FR-01..04`):** **Giày da đế đinh (*hobnailed combat boots*)** — tiếng gót cứng nặng nề trên `Wood`, tiếng đinh sắt cạo lạo xạo trên vữa vỡ `ColonialBrick`/`BunkerConcrete` và kêu rền trên `CorrugatedIron`. Bus `Footsteps_Enemy` được ưu ái EQ `+2.5 dB` ở dải `1.8–4.0 kHz` để phần thưởng lắng nghe luôn xứng đáng.

---

## 5. Supersonic Bullet Snap + Whiz (Âm Thanh Đạn Sượt Qua Tai)

Khi bất kỳ viên đạn vật lý nào (`Physical Projectile` bay từ `MuzzleSocket`) đi qua hình cầu cảm biến bán kính **`250 cm`** quanh đầu người chơi:

1. **Điều kiện siêu thanh (`BulletSpeedMPS > 343.0 m/s`):**
   - Áp dụng cho `WPN_MosinM44` (`820 m/s`), `WPN_MAS36` (`820 m/s`), `WPN_PPSh41` (`488 m/s`), và `WPN_MAT49` ở cự ly gần (`<= 30 m`, còn trên `343 m/s`).
   - Kích hoạt `event:/Threats/Supersonic_Snap_Rifle` (cho `7.62×54R` / `7.5×54`) hoặc `event:/Threats/Supersonic_Snap_SMG` (cho `7.62×25` / `9mm` gần) tại **điểm gần nhất trên quỹ đạo đạn (*Closest Point of Approach — CPA*)** trong không gian 3D (Steam Audio HRTF).
   - **Tách pha vật lý (Crack-Before-Boom):** Vì đạn trường bay nhanh hơn âm thanh gấp ~2.4 lần, người chơi sẽ nghe **tiếng roi quất siêu thanh (*SNAP!*) NGAY TỨC THÌ**, sau đó khoảng $\Delta t = \frac{d}{343} - \frac{d}{v}$ (ví dụ: ở `60 m` với đạn `820 m/s`, trễ $\approx 102\text{ ms}$) mới nghe **tiếng nổ đầu nòng từ xa dội lại** — cực kỳ trực quan để ước lượng cự ly bắn tỉa địch!
2. **Điều kiện cận âm (`BulletSpeedMPS <= 343.0 m/s`):**
   - Áp dụng cho đạn `WPN_MAT49` (`9mm`) đã suy giảm tốc độ ngoài `~35 m` hoặc mảnh văng/đạn nảy (*ricochet*).
   - Kích hoạt `event:/Threats/Subsonic_Whiz` (tiếng rít gió xoay *ziiiiu* mềm hơn, không có cú crack siêu thanh).
3. **Liên kết Suppression & Phản xạ:**
   - Nếu `CPA <= 150 cm`, tăng `SuppressionLevel += 0.35` và kích hoạt `LOC_PLY_FOLEY_02` (tiếng hít thở giật mình nhẹ + nhịp tim trầm, có cooldown `2.5s`).

---

## 6. Chuỗi Âm Thanh Khối Bộc Phá 960 kg TNT & Snapshot Ù Tai 4.5s (Kèm Tinnitus Safe Filter P0)

Đây là đỉnh điểm cảm xúc và kỹ thuật âm thanh của bản Vertical Slice Đồi A1 (đồng bộ cho cả sự kiện kích nổ kịch bản `OnTNT960Detonated` bất kể kích hoạt ở mốc Beat 0 hay cuối Hồi 3).

### 6.1. Biên Đạo 5 Pha Của Sự Kiện `event:/Explosions/TNT_960kg_Detonation`

| Mốc thời gian | Pha âm thanh | Sự kiện / Snapshot FMOD | Thiết kế tần số & Cảm giác vật lý |
| :--- | :--- | :--- | :--- |
| **`T - 8.0s` → `T - 0.1s`** | **Tĩnh lặng ngạt thở trước bão** | `snapshot:/Audio/PreBlast_Stillness` + `LOC_VI_B0_04` (*"Sắp điểm hỏa! Bịt tai — há miệng ra!"*) | Ép nhỏ dần tiếng súng xa `-6 dB`, giữ tiếng mưa rơi nặng hạt và nhịp tim người chơi tăng từ `85 -> 125 BPM`. |
| **`T + 0.00s` → `T + 0.38s`** | **Chấn động địa chấn ngầm** | `TNT_960kg_Detonation` (Stem 1: `SubSeismic_Heave`) | Vì 960 kg TNT nằm **dưới lòng đất sâu hầm ngầm**, âm thanh đầu tiên truyền qua mặt đất nhanh hơn không khí: tiếng gầm trầm đặc **`22 – 85 Hz`** làm rung lồng ngực trước khi cột đất kịp vỡ! |
| **`T + 0.38s` → `T + 1.10s`** | **Vụ nổ xé lòng đất & Sập micro** | `TNT_960kg_Detonation` (Stem 2: `EarthEruption_Concussion`) + `MicClipDrive = 1.0` | Không phải tiếng nổ kim loại mà là tiếng **triệu tấn đất ẩm & gỗ bị xé toạc trầm đục**, đẩy bộ nén micro đeo ngực tới mức bảo hòa (`-0.3 dBFS`), đồng bộ trắng màn hình Auto-Exposure và vệt bùn bắn lên thấu kính. |
| **`T + 0.50s` → `T + 5.00s`** | **Ù tai & Hồi phục (`4.5s`)** | Gọi **`snapshot:/Audio/Tinnitus_Authentic`** HOẶC **`snapshot:/Audio/Tinnitus_SafeMuffled`** (tùy `TinnitusSafeMode`) | Toàn bộ chiến trường chìm vào khoảng không nghẹt thở (xem bảng đối chiếu P0 bên dưới); tiếng thở nghẹn `LOC_VI_B0_05` vang ngay sát tai. |
| **`T + 1.20s` → `T + 6.50s`** | **Mưa bùn đất & Khởi động xung phong** | `event:/Explosions/Debris_Rain_MudTimber` + `LOC_VI_B0_06` (*"Bộc phá nổ rồi! Tổ Ba — lên hào!"*) | Hàng trăm cục đất sét đỏ và mảnh gỗ rơi lộp bộp xuống vách hào/mũ cối (`3D Scatterer`) dần rõ nét trở lại khi bộ lọc `600 Hz` mở về `20,000 Hz` ở mốc `T + 5.0s`. |

### 6.2. Bắt Buộc An Toàn Thính Giác (`P0 Blocker` — Tinnitus Safe Filter Parity)
Áp dụng thống nhất cho **Khối Bộc Phá 960 kg TNT**, **Lựu đạn `WPN_OF37_ThuPhao` (`<= 800 cm`)**, và **Pháo cối rơi gần (`<= 1,000 cm`)**:

| Thuộc tính DSP | Chế độ Mặc định (`TinnitusSafeMode = 0`)<br/>`snapshot:/Audio/Tinnitus_Authentic` | Chế độ Bảo vệ Tai (`TinnitusSafeMode = 1`)<br/>`snapshot:/Audio/Tinnitus_SafeMuffled` |
| :--- | :--- | :--- |
| **Master Low-Pass Cutoff** | Nhảy tức thì về **`600 Hz`** (`Q = 0.7`), hồi phục đường cong mũ về `20,000 Hz` trong đúng **`4.5s`** | Nhảy tức thì về **`480 Hz`** (`Q = 0.65` ấm hơn), hồi phục về `20,000 Hz` trong đúng **`4.5s`** (giữ nguyên 100% cân bằng gameplay) |
| **Tiếng rít cao tần `4.2 kHz`** | Bật (tần số `4,200 Hz` pha nhẹ biến thiên `±15 Hz`, **trần cứng `-18 dBFS` RMS** — không bao giờ vượt ngưỡng chói hại tai), fade-out mượt trong `4.5s` | **TẮT TUYỆT ĐỐI (`-inf dB`, KHÔNG kích hoạt oscillator cao tần)** |
| **Tín hiệu thay thế cảm giác choáng** | Tiếng thở nghẹn `LOC_PLY_FOLEY_05` + giảm âm lượng chung `-10 dB` | **Âm trầm dưới nước ấm (`55–95 Hz` sub-rumble pulse)** + tiếng tim đập trầm ấm + tiếng thở nghẹn `LOC_PLY_FOLEY_05` |
| **Lưu ý trải nghiệm người dùng** | Nhắc chọn rõ ngay **First-Launch Comfort Setup** trước khi vào Hồi 1 | Có thể bật/tắt tức thì ngay trong Pause Menu, cập nhật FMOD Global Parameter trong `< 16 ms` |

---

## 7. Trộn Âm Khẩu Lệnh Chiến Thuật VI / FR & Hợp Đồng C++ (Wave 2 Handoff)

### 7.1. Quy Tắc Tín Hiệu Chiến Thuật Không Cần HUD
Mọi dòng thoại từ [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md) được nạp qua [callout-localization-vi-fr.json](file:///d:/projects/game/design/audio-ui/callout-localization-vi-fr.json) với 4 quy tắc cứng:
1. **Chống spam hội thoại:** Mỗi nhân vật AI (`ALLY-01..03`, `FR-01..04`) giữ **Cooldown `>= 4.0s`** cho lời thoại thường, nhưng các cảnh báo sinh tử (`Priority = CRITICAL`: `LOC_FR_TAC_01/02` *"Grenade!"*, `LOC_VI_TAC_01/02` *"Lựu đạn!"*, `LOC_VI_TAC_17/18` cảnh báo bắn nhầm đồng đội) được **miễn cooldown** và được ngắt lời thoại cũ của chính loa đó.
2. **Sàn che chắn cho tín hiệu lựu đạn (`Occlusion Floor = -12 dB`):** Ngay cả khi lính Pháp đứng sau tường gạch `ColonialBrick` dày, tiếng hét *"Grenade!"* (`LOC_FR_TAC_01/02`) bị giới hạn suy hao tối đa ở `-12 dB` (chỉ áp Low-Pass để báo hiệu "ở bên kia tường") nhằm đảm bảo người chơi luôn có cửa sổ **`~3.5s`** phản xạ nhảy góc hào.
3. **Cửa sổ chiến thuật thực thụ:** Tiếng hô *"Je recharge! Couvrez!"* (`LOC_FR_TAC_03`) và *"À sec! Chargeur vide!"* (`LOC_FR_TAC_04`) phát đồng bộ với StateTree `Reloading` của AI Pháp, mở ra cửa sổ xung phong `2.8 – 3.5s` không cần thanh báo nạp đạn trên đầu địch.
4. **Màu âm Micro dã chiến:** Lồng tiếng thu khô (`48 kHz mono`) đi qua bộ lọc nhẹ `High-Pass 110 Hz`, `Presence +2 dB @ 2.8 kHz`, và không gian hóa 100% qua Steam Audio HRTF — giúp tiếng hét giữa mưa gió nghe **như thật sự phát ra từ cổ họng người lính trong chiến hào** chứ không phải giọng phòng thu lồng chồng lên màn hình.

### 7.2. Hợp Đồng Giao Diện C++ Cho `fps-gameplay-programmer` & `tactical-ai-programmer`
```cpp
// File đề xuất Wave 2: src/gameplay/Audio/Project54AudioSubsystem.h
// Kết nối trực tiếp FMOD Studio + Steam Audio + UserComfortSettings

enum class EProject54SurfaceType : uint8 {
    Wood = 0,
    ColonialBrick = 1,
    WetMudSandbag = 2,
    BunkerConcrete = 3,
    CorrugatedIron = 4
};

class IProject54AudioRouter {
public:
    // Phát 5-layer gunshot tại MuzzleSocket 3D với IsIndoor & MicClipDrive tự động
    virtual void PlayWeaponFire(FName WeaponId, FVector MuzzleWorldPos, bool bIsPlayer) = 0;

    // Gọi khi viên đạn vật lý cắt vùng <= 250 cm quanh Listener
    virtual void PlayBulletPassby(FVector ClosestPointWorld, float BulletSpeedMPS, bool bIsRifleCaliber) = 0;

    // Kích nổ OF-37 / Thủ pháo hoặc Khối bộc phá 960 kg TNT
    virtual void TriggerExplosion(FName ExplosionEventId, FVector OriginWorld, float BlastRadiusCm) = 0;

    // Tự động chọn snapshot:/Audio/Tinnitus_Authentic hoặc Tinnitus_SafeMuffled theo P0 setting
    virtual void TriggerTinnitusRecovery(float Intensity01, float DurationSec = 4.5f) = 0;

    // Phát thoại chiến thuật VI/FR (đồng thời bắn event tới Directional Subtitle HUD nếu bật)
    virtual void PlayTacticalCallout(FName LocId, AActor* SpeakerActor, bool bIsCriticalTelegraph) = 0;

    // Cập nhật tức thì P0 Tinnitus Safe Filter từ Accessibility Menu
    virtual void SetTinnitusSafeFilter(bool bEnabled) = 0;
};
```

---

## 8. Bảng Tự Kiểm Tra DoD (Audio Architecture Sign-Off)

- [x] **100% Free Commercial Audio Pipeline (`$0.00`):** FMOD Studio Indie Free + Steam Audio (Apache 2.0) + Sonniss GDC Free / Freesound CC0 / Audacity & Vital Free — không có plugin hay thư viện trả phí.
- [x] **Đủ 5 lớp tiếng súng cho cả 5 vũ khí khóa:** `WPN_MosinM44`, `WPN_MAT49`, `WPN_PPSh41`, `WPN_MAS36`, `WPN_OF37_ThuPhao` với đầy đủ `DistanceM`, `IsIndoor`, `WallOcclusion`, `SurfaceType`.
- [x] **Đủ 5 thẻ vật liệu Steam Audio Occlusion:** `Wood`, `ColonialBrick`, `WetMudSandbag`, `BunkerConcrete`, `CorrugatedIron`.
- [x] **Đủ Supersonic Bullet Snap (`<= 250 cm`) + Chuỗi Khối Bộc Phá 960 kg TNT + Snapshot Tinnitus `4.5s` kèm `TinnitusSafeFilter` P0.**
- [x] **Đủ cơ chế Dynamic Ducking & Occlusion Floor `-12 dB`** cho hệ thống khẩu lệnh Zero-HUD VI/FR.
