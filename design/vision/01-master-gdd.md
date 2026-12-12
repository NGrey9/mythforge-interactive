# Project: 54 — Master Game Design Document (Year-1 Vertical Slice)

| Trường thông tin | Chi tiết khóa (LOCKED — Wave 1A) |
| :--- | :--- |
| **Tên dự án** | **Project: 54** (100% IP gốc — MythForge Interactive) |
| **Tên bản chơi thử (Vertical Slice)** | **Đồi A1 (*Eliane 2*): Đêm 6/5 — Rạng Sáng 7/5/1954** |
| **Thời lượng mục tiêu** | **10 – 15 phút** (1 chiến trường liền mạch, mật độ chi tiết siêu thực cao) |
| **Dấu chân bản đồ (Playable Footprint)** | **`~135 m × 85 m`** (`13,500 cm × 8,500 cm`, chênh cao `~1,800 cm` từ hào xuất phát lên đỉnh Đồi A1) |
| **Hệ góc nhìn & UX** | **1954 Combat-Correspondent Raw Lens** + **Zero-HUD Diegetic UX** + **Full Motion-Sickness Comfort Menu** |
| **Kho vũ khí khóa Năm 1** | **04 vũ khí lịch sử:** `Mosin-Nagant M44 / Type 53`, `MAT-49`, `PPSh-41`, `OF-37 / Thủ pháo` |
| **Ngân sách & Hiệu năng** | **`$0.00` Cloud-First** \| `60 FPS (<= 16.6 ms)` \| `1% low >= 45 FPS` \| `<= 6.0 GB VRAM` \| `<= 1,500 Draw Calls` |
| **Tài liệu nền tảng** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md) |

---

## 1. Tổng Quan Trải Nghiệm & Vòng Lặp Chiến Thuật Cốt Lõi

**Project: 54** đưa người chơi hóa thân thành một chiến sĩ mũi nhọn của tiểu đội xung kích (mang góc máy phóng viên chiến trường đeo ngực/vai năm 1954) trong đợt tiến công quyết định chiếm giữ **cứ điểm Đồi A1 (*Eliane 2*)** — "cổ họng" của tập đoàn cứ điểm Điện Biên Phủ.

### Vòng lặp chiến thuật 30 giây (Core 30-Second Tactical Loop)
1. **Định vị bằng Tai & Hình khối (`Listen & Silhouette IFF`):** Không có minimap. Người chơi lắng nghe tiếng gọi khẩu lệnh tiếng Pháp bị tường đất chặn âm (*Acoustic Occlusion*), tiếng khóa nòng lách cách, và phân biệt mũ sắt tròn M1/M51 địch giữa màn khói pháo sáng.
2. **Áp chế & Bọc sườn (`Suppress & Flank`):** Phối hợp hỏa lực cùng 3 đồng đội AI ghìm đầu ổ súng máy trong lô cốt, chọn 1 trong 2 hướng tiếp cận (xông theo hố pháo dưới hỏa lực áp chế hoặc luồn theo hào nhánh đất đỏ).
3. **Đột phá Quang học & CQB (`Auto-Exposure Breach & Free-Aim`):** Bứt từ chiến hào tối vào lô cốt (hoặc từ hầm ngầm ra đỉnh đồi lóa sương sớm), vượt qua `0.4–0.7s` sốc phơi sáng, kiểm soát **Free-Aim Deadzone** và giật lò xo để hạ mục tiêu trong 1–3 viên đạn chuẩn xác.
4. **Củng cố & Kiểm tra sinh tồn (`Diegetic Regroup`):** Thu mình sau bờ bao cát `110 cm`, giữ `R` để nghiêng súng kiểm tra băng/kẹp đạn bằng mắt, băng bó vết thương nếu trúng đạn, và tiến lên tuyến hào kế tiếp.

---

## 2. Nhịp Độ 4 Hồi Của Bản Vertical Slice 10–15 Phút (Đồi A1 Pacing Arc)

Toàn bộ trải nghiệm diễn ra liền mạch **không cắt cảnh điện ảnh tách rời góc nhìn người chơi** (*100% First-Person Continuous Perspective*).

```mermaid
flowchart LR
    A1["Hồi 1 (0:00-2:30)<br/>Hào Xuất Phát & Khai Hỏa<br/>EV -1.5 -> Pháo sáng +2.5"] --> A2["Hồi 2 (2:30-6:30)<br/>Đột Phá Lô Cốt Tiền Tiêu<br/>CQB Hào Nhánh / Xuyên Gỗ"]
    A2 --> A3["Hồi 3 (6:30-9:00)<br/>Khối Bộc Phá 960 kg<br/>Sóng Xung Kích & Tinnitus"]
    A3 --> A4["Hồi 4 (9:00-13:30)<br/>Xung Phong Bình Minh<br/>Hố Bộc Phá EV +5.0 & Đỉnh A1"]
```

### Hồi 1: Hào Xuất Phát & Lệnh Khai Hỏa (`0:00 – 2:30` | Staging Trench & Briefing)
- **Không gian & Ánh sáng:** Giao thông hào đất đỏ ngoằn ngoèo (`rộng 135 cm × sâu 195 cm`) lầy lội nước mưa dưới bầu trời đêm 6/5 nhiều mây (`EV -1.5`). Thỉnh thoảng một quả pháo sáng dù (*parachute flare*) của Pháp cháy lơ lửng phía trên đỉnh đồi, đổ bóng dài sắc lẹm và đẩy `EV` lên `+2.5`, rồi lịm tắt.
- **Nhập vai không hướng dẫn chữ (Organic Zero-HUD Onboarding):**
  - Đứng giữa 3 đồng đội tiểu đội mũi nhọn trong tiếng pháo 105mm dội xa ở thung lũng Mường Thanh. Tiểu đội trưởng truyền lệnh ngắn gọn, trầm, chân thực (do `historical-narrative-director` biên soạn 100% nguyên bản).
  - Người chơi cầm khẩu **Mosin-Nagant M44 / Type 53**, thao tác tự nhiên ngay trong hào: nghiêng súng kiểm tra kẹp 5 viên đạn (`Hold R`), bước lên bậc đứng bắn (`Firing Step +45 cm`), nghiêng người (`Lean Q/E`) quan sát ánh chớp đầu nòng từ **Lô cốt tiền tiêu** cách `28 m` phía trên dốc.
- **Nhịp chuyển cảnh:** Hiệu lệnh còi/pháo hiệu đỏ từ tuyến sau -> tiểu đội đồng loạt tiến vào hào giao thông tiếp cận (*sap trench*), bắt đầu va chạm hỏa lực với tiền tiêu địch.

### Hồi 2: Đột Phá Lô Cốt Tiền Tiêu (`2:30 – 6:30` | Outpost Pillbox Breach)
- **Không gian & Chiến thuật:** Sườn dốc bùn đất đỏ đan xen hàng rào dây thép gai bị pháo xé toạc, dẫn tới **Lô cốt tiền tiêu** bằng gỗ thông chôn sâu phủ bao cát dày có lỗ châu mai hẹp (`90 cm × 35 cm` ở cao độ `130 cm`) khống chế toàn bộ chính diện.
- **Thiết kế 2 giải pháp chiến thuật bắt buộc (`>= 2 Tactical Solutions`):**
  - *Hướng A — Áp chế chính diện & Ném thủ pháo:* Phối hợp đồng đội bắn ghìm lỗ châu mai, lách qua chuỗi hố pháo nông (bò `45 cm`) và ụ bao cát thấp (`110 cm`), áp sát góc mù để ném **OF-37 / Thủ pháo** thẳng vào khe bắn hoặc ống thông hơi lô cốt.
  - *Hướng B — Bọc sườn qua Hào Nhánh ngập nước:* Tách sang nhánh giao thông hào phụ bên sườn trái (`rộng 135 cm`), đọ súng tầm gần (`4–12 m`) với 2 lính Pháp phản kích (nghe rõ khẩu lệnh *"À gauche, dans la tranchée!"*), dùng sức xuyên của `Mosin M44` bắn xuyên cửa ván gỗ (`<= 25 cm`) để áp sát cửa hậu lô cốt.
- **Khoảnh khắc "Bodycam Magic" #1 (Dark Adaptation & Indoor Slapback):**
  - Lao từ hào sáng pháo sáng (`EV +2.5`) vào trong khoang lô cốt gỗ tối đen mù khói (`EV -2.0`) -> `Speed Down = 0.9` làm mắt người chơi tối sầm `0.6s`, tiếng nổ đầu nòng trong không gian hẹp dội thẳng vào micro gây nén âm cơ học cực kỳ chân thực!
  - Tại lô cốt vừa chiếm, người chơi có thể giữ `Mosin M44` hoặc nhặt **MAT-49** (chiến lợi phẩm Pháp) / đổi sang **PPSh-41** từ hòm tiếp đạn tiểu đội chuẩn bị cho đợt đánh giáp lá cà.

### Hồi 3: Khối Bộc Phá 960 kg Dưới Lòng Đồi A1 (`6:30 – 9:00` | 960 kg TNT Detonation Shockwave)
- **Không gian & Áp lực:** Tiểu đội giữ chặt mép hào lô cốt tiền tiêu, hướng lên hệ thống hầm ngầm kiên cố trên sườn cao Đồi A1. Địch bắn cối và phản kích dữ dội khiến màn hình rung bần bật, mảnh đất đá văng vào thấu kính. Đồng đội công binh báo hiệu khối bộc phá đào ngầm gần một tấn TNT dưới lòng đồi đã điểm hỏa.
- **Trình tự cao trào tương tác (Interactive Survival — KHÔNG khóa camera kiểu cutscene):**
  - Tiểu đội trưởng hét lạc giọng: *"Nằm xuống! Bộc phá nổ!"* — Người chơi phải tự cúi/nằm (`Crouch / Prone`) nép sát thành hào sâu `195 cm` trong khoảng đếm ngược `5 giây` căng thẳng (nếu đứng ló đầu khỏi mép hào sẽ bị sóng xung kích hất ngã/choáng nặng).
  - **Khoảnh khắc Lịch sử — Khối Bộc Phá 960 kg (Đồi A1, 6/5/1954):** Mặt đất dưới chân rung chuyển nặng nề bằng tiếng gầm siêu trầm (`40–120 Hz`), tiếp nối là một cú nổ trầm đục xé lòng đất — cột bùn đất đỏ, mảnh gỗ và tia lửa khổng lồ phun vọt lên nền trời phía trên đỉnh đồi!
  - **Hiệu ứng đa giác quan đồng bộ:** Auto-Exposure lóa trắng tức thì, bùn đất đỏ bắn vệt lên rìa ống kính, âm thanh lập tức kích hoạt `snapshot:/Audio/Tinnitus` (lọc trầm `600 Hz` + tiếng ù tai hồi phục trong `4.5s`, tuân thủ tùy chọn *Tinnitus Safe Filter*).
- **Chuyển pha:** Tuyến phòng ngự Pháp phía trên vỡ vụn trong hỗn loạn; khoảng lặng chói tai dần tan thành tiếng hô xung phong từ khắp các mũi hào khi ánh sáng xám lạnh đầu tiên của **rạng sáng 7/5/1954** bắt đầu rạch ngang lớp sương mù trên sườn đồi.

### Hồi 4: Xung Phong Bình Minh & Chiếm Đỉnh A1 (`9:00 – 13:30` | Dawn Crest Assault & Flag/Victory)
- **Không gian & Ánh sáng:** Từ miệng hầm đất sập tối tăm (`EV -1.8`), tiểu đội tràn qua **Hố Bộc Phá khổng lồ** còn nghi ngút khói thuốc nổ, bước vào mạng lưới chiến hào đỉnh Đồi A1 ngập trong **sương mù bình minh rạng sáng 7/5 (`EV +5.0` ánh nắng gió mùa xuyên mây)**.
- **Khoảnh khắc "Bodycam Magic" #2 (Dawn White-Out Blowout):**
  - Bước qua cửa hầm sập lên vành hố bộc phá rộng mở -> `Speed Up = 1.8` tạo đúng **`0.5s` lóa sáng trắng rực**, ngay lúc đạn địch rít qua mang tai (*Supersonic Bullet Snap* `<= 250 cm`), buộc người chơi lăn ngay xuống mép hố pháo tìm vật che chắn!
- **Cao trào chiến đấu cuối cùng:**
  - Giao tranh CQB tốc độ cao giữa sương mù và khói thuốc súng với toán lính Dù / Lê dương Pháp cố thủ cuối cùng (nhận diện tức thì qua mũ sắt tròn & rằn ri *tenue léopard*).
  - Phát huy tối đa sức mạnh dọn hào của **PPSh-41** (tốc độ `900 RPM` mịt mù khói nòng), **MAT-49** cơ động và quả **OF-37 / Thủ pháo** cuối cùng để dập tắt ổ đề kháng tại **Hầm Chỉ Huy Đỉnh A1**.
- **Kết thúc (Earned Quietude — Không sáo rỗng):**
  - Tiếng súng cuối cùng tắt lịm, chỉ còn tiếng gió lùa trên sườn đồi cháy xém, tiếng thở dốc nặng nề, tiếng củi gỗ cháy lép bép. Đồng đội cắm lá cờ đỏ trên gò đất đỉnh A1 giữa biển sương bình minh trải dài xuống thung lũng Mường Thanh. Góc kính phóng viên lấm lem bùn đất giữ nguyên 4 giây bình lặng -> cắt gọn sang thẻ tiêu đề **`PROJECT: 54`**.

---

## 3. Kho Vũ Khí Khóa Năm 1 (Locked 4-Weapon Hill A1 Arsenal)

Tuân thủ kỷ luật **Chất lượng tuyệt đối hơn số lượng**, Vertical Slice khóa cứng đúng **04 vũ khí biểu tượng của trận Đồi A1 (1954)** với vai trò chiến thuật hoàn toàn tách biệt:

| ID Hợp đồng | Tên vũ khí (1954) | Cỡ đạn & Sơ tốc | Tốc độ bắn / Băng đạn | Vai trò chiến thuật & Cảm giác Bodycam |
| :--- | :--- | :--- | :--- | :--- |
| `WPN_MosinM44` | **Mosin-Nagant M44 / Type 53** *(Súng trường kỵ binh có lưỡi lê gập)* | `7.62×54mmR` / `820 m/s` | Bolt-action (`~20 RPM`) / 5 viên (kẹp đạn trong) | **Hỏa lực chính xác & Xuyên phá:** Hạ gục 1 phát vào thân ở tầm gần/trung; tia lửa đầu nòng cực lớn, tiếng nổ trong lô cốt rung micro, xuyên cửa gỗ lô cốt (`<= 25 cm`), cảm giác kéo khóa nòng cơ khí nặng tay. |
| `WPN_MAT49` | **MAT-49** *(Tiểu liên Pháp & chiến lợi phẩm chủ lực của Việt Minh 1954)* | `9×19mm Parabellum` / `390 m/s` | Full-auto (`600 RPM`) / 32 viên (băng thẳng) | **Vũ khí dọn hào linh hoạt:** Báng dây thép gọn gàng cực dễ xoay xở khi nghiêng góc hào hẹp `135 cm`; độ giật kiểm soát tốt, nhịp bắn đanh gọn, chuyên trị đánh lén và phản ứng nhanh cự ly `3–20 m`. |
| `WPN_PPSh41` | **PPSh-41** *(Tiểu liên băng trống Liên Xô/Trung Quốc viện trợ 1954)* | `7.62×25mm Tokarev` / `488 m/s` | Full-auto & Semi (`900 RPM`) / **71 viên (băng trống)** | **Áp chế & Bão đạn đánh hầm:** Hỏa lực chế áp kinh hoàng trong Hồi 4; tốc độ bắn cực cao, khói thuốc súng dày che mờ tầm nhìn, giật mạnh và nặng tay hơn MAT-49, thời gian nạp băng trống dài buộc người chơi biết chọn thời điểm ẩn nấp. |
| `WPN_OF37_ThuPhao` | **Lựu đạn OF-37 / Thủ pháo** *(Vũ khí nổ cận chiến)* | Thuốc nổ mạnh (HE) / Ném `18–25 m` | Kíp cháy `3.5 – 4.5s` / Mang `1–2 quả` | **Phá lô cốt & Đẩy địch khỏi góc khuất:** Giải pháp sạch sẽ cho lỗ châu mai và góc hào chữ Z; kích hoạt sóng áp suất, mảnh văng vật lý, bùn đất văng ống kính và hiệu ứng ù tai `Tinnitus`. |

*(Ghi chú cho kẻ địch: Lính gác Pháp có thể sử dụng âm thanh/ngoại hình `MAT-49` hoặc `MAS-36` làm mối đe dọa bắn tỉa lỗ châu mai, nhưng kho vũ khí người chơi điều khiển hoàn thiện đầy đủ hoạt ảnh 1st-person/reload/diegetic check trong Năm 1 khóa cứng ở 4 món trên để bảo vệ tiến độ 12 tháng).*

---

## 4. Cấu Trúc Tiểu Đội, Kẻ Địch & Cơ Chế Sinh Tồn Zero-HUD

### 4.1. Tiểu đội mũi nhọn (4 Người — Bàn giao đặt tên nguyên bản cho `historical-narrative-director`)
Tuyệt đối không dùng tên nhân vật từ bất kỳ sản phẩm có bản quyền nào. Cấu trúc 4 vai trò cố định để AI và Narrative phối hợp:
1. **`SQ_PLAYER` (Chiến sĩ xung kích / Góc máy Phóng viên):** Người chơi điều khiển; khởi đầu với `WPN_MosinM44` + `2× WPN_OF37_ThuPhao`, có thể nhặt `WPN_MAT49` (Hồi 2) và `WPN_PPSh41` (đầu Hồi 4).
2. **`SQ_LEADER` (Tiểu đội trưởng mũi nhọn):** Điều phối chiến thuật *Fire-and-Maneuver*, ra hiệu lệnh áp chế, cảnh báo pháo cối và hô đếm ngược khối bộc phá 960 kg.
3. **`SQ_SUPPORT` (Xạ thủ hỏa lực áp chế):** Đảm nhiệm ghìm đầu ổ súng máy địch tại lô cốt để người chơi có khoảng trống bọc sườn; **AI bắt buộc giữ kỷ luật không đi cắt ngang đường đạn (`Line-of-Fire Avoidance`) của người chơi**.
4. **`SQ_SAPPER` (Chiến sĩ công binh / liên lạc):** Giữ cánh hào nhánh, truyền tin điểm hỏa đường hầm bộc phá 960 kg và hỗ trợ cắm cờ đỉnh đồi cuối Hồi 4.

### 4.2. Lực lượng phòng ngự Đồi A1 (Quân Liên Hiệp Pháp — 12–16 AI phân bổ theo 4 Hồi)
Giới hạn tối đa **6–8 AI hoạt động đồng thời** trên cùng một phân đoạn để đảm bảo ngân sách CPU/Draw Calls (`60 FPS`):
- **Lính gác chiến hào (Sentinel):** Mũ sắt tròn M1/M51, quân phục kaki, bắn điểm xạ áp chế, rút lui theo nắp hào khi bị ghìm đầu.
- **Lính Dù / Lê dương phản kích (CQB Shock Paratrooper):** Mũ sắt M1/M51 hoặc quân phục rằn ri *tenue léopard*, dùng `MAT-49`, chủ động bọc sườn, hô tiếng Pháp cảnh báo đồng đội và ném lựu đạn đẩy người chơi ra khỏi chỗ nấp.
- **Xạ thủ lô cốt (Pillbox Gunner):** Cố thủ sau lỗ châu mai `90 × 35 cm`, bắn từng tràng áp chế theo vệt đạn (*tracer*) buộc người chơi không thể chạy thẳng bừa bãi.

### 4.3. Hệ thống Sức khỏe, Băng bó & Kiểm tra Đạn Diegetic (Zero-HUD)
- **Kiểm tra đạn (`Hold R`):** Nhân vật nghiêng thân súng mở khóa nòng/kéo nhẹ băng đạn để mắt người chơi nhìn trực tiếp lượng đạn thật trong băng (hoặc ước lượng trọng lượng băng trống PPSh-41 kèm tiếng thì thầm ngắn gọn).
- **Chấn thương & Băng cá nhân:**
  - Trúng đạn gây giật mạnh camera, mờ viền tối nhẹ, giảm bão hòa màu, thở dốc gấp và tiếng tim đập dồn (tuyệt đối không có viền mứt dâu đỏ toàn màn hình).
  - Người chơi mang sẵn `2 cuộn băng cá nhân` (`Hold H` trong `3.0s` khi đã nấp an toàn) để cầm máu và hồi phục dần khả năng tập trung, giữ nhịp sinh tồn căng thẳng mà không gây ức chế chết oan vì 1 vết xước từ Hồi 1.
- **Tái sinh nhanh tại điểm lưu tự động (Checkpoint Flow):** Đặt 4 điểm lưu kín đáo (không popup UI lớn) tại đầu mỗi Hồi (`Act 1 -> Act 2 -> Act 3 -> Act 4`) giúp người chơi dễ dàng thử lại các chiến thuật bọc sườn khác nhau.

---

## 5. Ngân Sách Kỹ Thuật, Hiệu Năng & Lộ Trình 12 Tháng

### 5.1. Bảng Ngưỡng Kiểm Duyệt Kỹ Thuật (Binding QA Gate)
| Hạng mục | Ngưỡng ĐẠT (`PASS`) | Cảnh báo (`P1`) | Chặn bản dựng (`P0 Blocker`) |
| :--- | :--- | :--- | :--- |
| **Frame Time (1080p Quality TSR/FSR)** | `<= 16.6 ms` (`>= 60 FPS`) | `16.7 – 22.0 ms` | `> 22.0 ms` (`< 45 FPS`) hoặc `1% low < 45 FPS` |
| **Tổng VRAM sử dụng** | `<= 6.0 GB` | `6.1 – 7.5 GB` | `> 7.5 GB` (tràn GPU 8 GB) |
| **Scene Draw Calls** | `<= 1,500` | `1,501 – 2,200` | `> 2,200` |
| **Post-Process Shader Cost** | `<= 1.2 ms` (Fisheye + CA + Grain) | `1.3 – 2.5 ms` | `> 2.5 ms` |
| **Độ phân giải Texture** | `2K ORM-Packed` (Hero props `<= 2K`, môi trường tiling `1K–2K`) | 4K lẻ tẻ không cần thiết | Lạm dụng 4K làm vượt ngưỡng 6 GB VRAM |
| **Chi phí hạ tầng Cloud & Phần mềm** | **`$0.00`** | N/A | Bất kỳ chi phí > `$0.00` hoặc nâng cấp AWS Paid Plan |

### 5.2. Lộ Trình 12 Tháng (4 Quý — Vertical Slice Delivery)
- **Tháng 1–3 (Pre-Production & Contract Lock — Waves 1A–2):** Khóa Vision/Narrative, hoàn tất hợp đồng JSON vũ khí & tọa độ Đồi A1, xây C++ Free-Aim/Recoil/Ballistics kernel (unit-test trên GitHub Codespaces `$0`), dựng Greybox Đồi A1 tự động bằng Blender trên Kaggle `GPU T4 x2`, hoàn tất HLSL Bodycam shader.
- **Tháng 4–6 (Playable Core Combat & Tactical AI):** Tích hợp 4 vũ khí hoàn chỉnh vào UE5 (Diversion `100 GB`), triển khai StateTree/EQS Cover & Fire-and-Maneuver AI cho tiểu đội 4 người + địch Đồi A1, khóa chuẩn Muzzle Clearance & Motion-Sickness sliders qua cổng QA Wave 3.
- **Tháng 7–9 (Photoreal Art Pass, 960 kg Climax & Spatial Audio):** Thay Greybox bằng vật liệu đất đỏ, gỗ thông, bao cát Megascans Free (bake ORM trên Kaggle `T4 x2`), dựng chuỗi sự kiện bộc phá 960 kg + chuyển ánh sáng bình minh Hồi 4, hoàn thiện FMOD Indie Free + Steam Audio 5 lớp tiếng súng & Occlusion.
- **Tháng 10–12 (Adversarial QA, Optimization & Funding Launch):** Tối ưu LOD/Draw Calls xuống `<= 1,500` và `60 FPS / < 6 GB VRAM`, thử nghiệm mù chống say chuyển động (*blind playtest*), quay trailer raw gameplay 100% in-engine, hoàn thiện **Steam Store Demo** và nộp hồ sơ **Epic MegaGrants ($5,000–$75,000)**.

---

## 6. Lệnh Bàn Giao Bắt Buộc Cho Wave 1B (Binding Handoff Briefs)

Tất cả các trưởng bộ phận nhận lệnh song song ngay sau khi tài liệu này được khóa. Mọi chỉ số dưới đây là **hợp đồng ràng buộc** sẽ được `fps-qa-performance-auditor` kiểm tra tự động bằng Python ở Wave 3.

### 6.1. Handoff Brief -> `gunplay-ballistics-designer` (Thư mục: `design/gunplay/`)
- **Sản phẩm bắt buộc bàn giao:**
  1. `design/gunplay/weapons-1954.json` — Bảng thông số đạn đạo chuẩn cho **đúng 4 vũ khí khóa**: `WPN_MosinM44`, `WPN_MAT49`, `WPN_PPSh41`, `WPN_OF37_ThuPhao`.
  2. `design/gunplay/freeaim-recoil-spec.md` — Đặc tả thuật toán Free-Aim Deadzone, 2nd-Order Spring-Damper Recoil và nội suy camera `142 cm -> 165 cm` khi ADS.
  3. `design/gunplay/penetration-matrix.json` — Ma trận xuyên phá vật liệu đặc trưng Đồi A1 (gỗ lô cốt, bao cát ướt, đất sét đỏ, tôn/kim loại mỏng, bê tông hầm ngầm).
- **Ràng buộc hợp đồng bắt buộc (P0 QA Contracts):**
  - Mỗi vũ khí trong JSON phải có đầy đủ trường: `WeaponId`, `Caliber`, `MuzzleVelocityMPS`, `RPM`, `MagCapacity`, `DamageFalloff`, `PenetrationPower`, `DeadzoneMaxYawDeg` (Hipfire & ADS), `DeadzoneMaxPitchDeg` (Hipfire & ADS), `SpringStiffness`, `SpringDamping`, `KickBackCm`, `ReloadSec`.
  - Sơ tốc đạn nằm trong dải lịch sử (`350 – 850 m/s`); riêng `WPN_MosinM44 = 820 m/s`, `WPN_MAT49 = 390 m/s`, `WPN_PPSh41 = 488 m/s`.
  - Hệ số tắt dần lò xo giật **bắt buộc thỏa mãn** $\zeta = \frac{c}{2\sqrt{k}} \in [0.55, 1.15]$ để tuyệt đối không nổ toán học hoặc lắc vô hạn.
  - `DeadzoneMaxYawDeg` ở trạng thái ADS (`<= 3.0°`, mục tiêu `±2.5°`) phải nhỏ hơn nghiêm ngặt so với Hipfire (`8°–14°`, mục tiêu `±11.0°`).
  - Đạn bắn ra **100% từ socket đầu nòng 3D (`MuzzleSocket`)**, tuyệt đối không sinh tia từ tâm camera.
  - Vật liệu xuyên phá phải khớp thực tế Đồi A1: `7.62×54mmR` xuyên tối đa `25 cm` gỗ lô cốt, `9mm` xuyên tối đa `8 cm` gỗ; **KHÔNG loại súng bộ binh nào được xuyên qua bao cát dày `>= 30 cm` hoặc bê tông hầm ngầm**.

### 6.2. Handoff Brief -> `battlefield-level-designer` (Thư mục: `design/levels/`)
- **Sản phẩm bắt buộc bàn giao:**
  1. `design/levels/hill-a1-layout-spec.md` — Bản thiết kế mặt bằng chiến thuật 4 Hồi Đồi A1, sơ đồ tuyến tiến công và phân tích tầm nhìn (*Sightlines & Cover Flow*).
  2. `design/levels/blockout-coordinates.json` — Tệp tọa độ khối 3D chuẩn schema UE5 (`unit: "cm"`) gồm `lighting_zones`, `primitives`, `cover_nodes`, `spawn_and_objectives` để `photoreal-tech-artist` tự động dựng Greybox bằng Blender trên Kaggle `GPU T4 x2`.
  3. `design/levels/lighting-contrast-choreography.md` — Kịch bản biên đạo chuyển vùng tối-sáng (`Auto-Exposure EV100`) và vị trí các nút điểm hỏa sự kiện bộc phá 960 kg.
- **Ràng buộc hợp đồng bắt buộc (P0 QA Contracts):**
  - Tổng diện tích chơi gọn trong khung **`<= 14,000 cm × 9,000 cm`** (mục tiêu `13,500 × 8,500 cm`), phân tách rành mạch 4 khu vực tương ứng 4 Hồi: (1) Hào xuất phát -> (2) Lô cốt tiền tiêu & Hào nhánh -> (3) Sườn dốc & Hố bộc phá 960 kg -> (4) Mạng hào & Hầm chỉ huy Đỉnh A1.
  - **Kỷ luật chống tự bắn vào tường (Wall-Shoot Prevention):** Toàn bộ vật cản thấp (`low_cover` như bờ bao cát, thành hố pháo, bệ gỗ) PHẢI nằm chặt trong dải **`105 – 115 cm`** (bảo vệ người ngồi `105 cm`, thông thoáng cho nòng súng đứng `132 cm`). **TUYỆT ĐỐI CẤM** tạo vật cản cao `125 – 140 cm` mà không có bậc đứng bắn hoặc góc nghiêng Lean!
  - **Kích thước giao thông hào Đồi A1:** Rộng `>= 135 cm` (`> 3× AgentRadius 34 cm` để AI không kẹt NavMesh), sâu `195 cm`, bố trí **Bậc đứng bắn (`Firing Step`: cao `45 cm` × sâu `50 cm`)** tại các vị trí chiến đấu để nâng người chơi lên tổng `225 cm` bắn sạch qua mép hào.
  - **Kích thước công sự:** Cửa ra vào lô cốt/hầm `>= 110 cm rộng × 230 cm cao`; lỗ châu mai lô cốt `90 cm rộng × 35 cm cao` đặt ở cao độ `130 cm`.
  - **Kỷ luật 2 lối đánh & Quang học:** Mọi vùng hỏa lực (*Killzone*) phải có `>= 2` đường chiến thuật (Áp chế chính diện vs. Hào nhánh bọc sườn); bắt buộc có tối thiểu **2 điểm chuyển pha Auto-Exposure kịch tính** (`EV -2.0` khoang lô cốt/hầm sập ↔ `EV +2.5` pháo sáng đêm và `EV +5.0` sương sớm bình minh).

### 6.3. Handoff Brief -> `spatial-audio-ux-director` (Thư mục: `design/audio-ui/`)
- **Sản phẩm bắt buộc bàn giao:**
  1. `design/audio-ui/fmod-steam-audio-architecture.md` — Kiến trúc âm thanh `$0` dùng **FMOD Studio (Indie Free) + Steam Audio (Apache 2.0)** tích hợp UE5.
  2. `design/audio-ui/sfx-manifest-hill-a1.json` — Danh mục đầy đủ sự kiện FMOD, nguồn âm miễn phí hợp pháp (`Sonniss GDC`, `Freesound CC0`, tổng hợp thủ công) và tham số `DistanceM`, `IsIndoor`, `WallOcclusion`, `SurfaceType`.
  3. `design/audio-ui/diegetic-ux-accessibility-spec.md` — Đặc tả UX Zero-HUD, chế độ mặc định **1954 Raw Lens** (tắt `REC`), hoạt ảnh kiểm tra đạn `Hold R`, trạng thái chấn thương/băng bó, và toàn bộ **Comfort & Accessibility Menu**.
- **Ràng buộc hợp đồng bắt buộc (P0 QA Contracts):**
  - Thiết kế **Công thức 5 lớp tiếng súng** (`Mechanical Core`, `Muzzle Transient Crack`, `Indoor Slapback Reverb + Mic Limiter`, `Exterior Valley Tail`, `Sub-Bass Body Thump`) cho từng loại trong 4 vũ khí khóa (`event:/Weapons/<WeaponId>/Fire`), nhấn mạnh độ dội ghê rợn của `Mosin M44` trong lô cốt gỗ đất so với tiếng vang trải dài xuống thung lũng Điện Biên Phủ.
  - Triển khai **Steam Audio Geometry Occlusion** cho vách hào đất đỏ và tường gỗ-bao cát để người chơi nghe đoán vị trí địch di chuyển ở hào bên cạnh.
  - Thiết kế **Supersonic Bullet Snap** (`<= 250 cm`), **Chuỗi âm thanh Khối Bộc Phá 960 kg** (rung địa chấn ngầm -> tiếng nổ trầm đục xé đất -> mưa bùn đá rơi -> `snapshot:/Audio/Tinnitus` hồi phục `4.5s`).
  - Triển khai bắt buộc đủ 5 cài đặt bảo vệ người chơi trong Settings: `CameraStabilityMode (15%–100%)`, `FisheyeDistortionStrength (0%–100%)`, `FieldOfViewDeg (75°–110°)`, **`TinnitusSafeFilter (On/Off — thay 4.2 kHz bằng low-pass trầm)`**, và `DirectionalSubtitles (VI/EN)` + công tắc tùy chọn bật/tắt tem `Archival/Bodycam Stamp` (mặc định **TẮT**).

### 6.4. Giao Điểm Phối Hợp Đồng Thời (Narrative & QA Alignment)
- **`historical-narrative-director` (`design/narrative/`):** Hoàn thiện danh tính 100% nguyên bản cho 4 chiến sĩ tiểu đội (`SQ_PLAYER`, `SQ_LEADER`, `SQ_SUPPORT`, `SQ_SAPPER`) và bảng khẩu lệnh ngắn `2–5 từ` tiếng Việt/tiếng Pháp khớp từng Hồi 1–4; bảo đảm sạch hoàn toàn tên nhân vật/kịch bản cũ của Emobi Games 2011.
- **`fps-qa-performance-auditor` (`qa/`):** Sử dụng các thông số hợp đồng trong Mục 5 và Mục 6 làm bộ tiêu chuẩn xác thực tự động (`validate_contracts.py`) ở Wave 3 trước khi cấp dấu `VERDICT: PASS`.
