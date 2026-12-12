# Project: 54 — Kịch Bản Nhiệm Vụ Tương Tác Tư Liệu: Đồi A1 (*Eliane 2*, 06–07/05/1954)

> **Chủ sở hữu tài liệu:** `historical-narrative-director` (`design/narrative/mission-script-hill-a1.md`)
> **Bộ phận tiêu thụ trực tiếp:** `battlefield-level-designer`, `tactical-ai-programmer`, `fps-gameplay-programmer`, `spatial-audio-ux-director`, `photoreal-tech-artist`, `fps-qa-performance-auditor`
> **Chuẩn góc nhìn:** **100% First-Person Continuous Perspective** qua **1954 Combat-Correspondent Raw Lens** (`Z = 142 cm` Standing / `105 cm` Crouch / `32 cm` Prone — **TUYỆT ĐỐI KHÔNG CẮT CẢNH CINEMATIC TÁCH GÓC MÁY!**).
> **Thời lượng chuẩn:** **`00:00 – 14:30`** (kèm Khung Dẫn Nhập Tư Liệu `-00:30 – 00:00`, tổng nhịp chơi thực tế 10–15 phút).
> **Đồng bộ Hợp đồng 1:1:** Mọi `LOC_ID` khớp nguyên văn [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md); mọi tọa độ & `LZ_*` khớp 1:1 [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json); mọi vũ khí khớp 4 ID khóa trong [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md).
> **Chứng nhận Pháp lý & IP:** **100% IP NGUYÊN BẢN (MythForge Interactive).** Zero tài sản, tên nhân vật hay lời thoại sao chép từ bất kỳ trò chơi thương mại nào trước đây.

---

## 0. Bản Đồ Nhịp Điệu Tổng Thể (`-00:30` → `14:30`)

| Phân đoạn | Thời gian thực chơi | Giờ lịch sử (06–07/05/1954) | Vùng ánh sáng (`LZ_*` / `EV100`) | Trọng tâm Cảm xúc & Gameplay Zero-HUD |
| :--- | :--- | :--- | :--- | :--- |
| **Pre-Roll** | `-00:30 – 00:00` | 1946 → 20:25, 06/05/1954 | Màn hình đen → Fade vào `EV -1.5` | Khung chữ tư liệu 9 năm Toàn Dân Kháng Chiến + âm thanh xe đạp thồ & cuốc hầm (`$0.00`). |
| **HỒI 1 (Opening Minute + Staging)** | `00:00 – 02:45` | `20:25 – 20:27`, 06/05/1954 | `LZ_Act1_StagingTrench (-1.5)` → `LZ_Act1_FlareZone (+2.5)` | **Phút Mở Màn nhân văn:** Nhận nắm cơm vắt + 2 kẹp đạn từ *Dân công hỏa tuyến*, gặp *Công binh hầm 49m*, buộc dải vải trắng IFF, `Hold R` kiểm tra `WPN_MosinM44` đúng lúc pháo sáng đầu tiên bùng lên! |
| **HỒI 2 (Outpost Pillbox)** | `02:45 – 06:45` | `20:27 – 20:29`, 06/05/1954 | `LZ_Act2_CraterSlope (+2.5)` → `LZ_Act2_PillboxInterior (-2.0)` | 2 đường chiến thuật (Sườn hố pháo + *Thủ pháo* vs. Hào nhánh + xuyên gỗ `7.62×54mmR`). **Bodycam Magic #1 (Dark Adaptation `0.6s`)** & **thu giữ `WPN_MAT49`** khi đạn Mosin cạn! |
| **HỒI 3 (960 kg Blast & Crater)** | `06:45 – 10:15` | `20:29 – 20:35`, 06/05/1954 | `LZ_Act3_BlastHoldTrench (-1.5)` → `Flash (+4.5)` → `CraterZone (+2.8)` | Pháo cối địch, tín hiệu công binh 16 đêm, **5 giây tự nấp sinh tử**, **Khối Bộc Phá 960 kg TNT** (rung địa chấn + mưa đất + `Tinnitus`), xung phong qua **Gốc Cây Đa Cụt** & tiếp nhận **`WPN_PPSh41`** từ tổ đi trước. |
| **HỒI 4 (Hầm Ngầm & Dawn Hold)** | `10:15 – 14:30` | Đêm 06/05 → `~04:30`, 07/05/1954 | `LZ_Act4_UndergroundBunker (-2.0)` → `Threshold (-1.8)` → `DawnCrest (+5.0)` | Đột phá **Hầm Ngầm** bằng ánh đèn bão lắc lư & chớp đầu nòng → **Bodycam Magic #2 (Lóa trắng bình minh `0.5s`)** → đẩy lùi phản kích cuối trong sương sớm → **Kết thúc lặng lẽ nhân văn nhìn xuống Mường Thanh**. |

---

## PRE-ROLL (`-00:30 – 00:00`) — Khung Dẫn Nhập Tư Liệu 9 Năm

- **Trình diễn:** Chạy nguyên văn 3 thẻ chữ tư liệu song ngữ VI/EN từ [peoples-resistance-authenticity-arc.md](file:///d:/projects/game/design/narrative/peoples-resistance-authenticity-arc.md) Mục 4.1 trên nền đen tuyền.
- **Cầu nối âm thanh (Audio Bridge):** Tiếng cọt kẹt chậm của bánh xe đạp thồ trong bùn → tiếng cuốc đất rì rầm dưới hầm sâu → tiếng mưa gió mùa rơi lộp bộp trên vải bạt ướt → mở thẳng hình ảnh vào `OBJ_ACT1_PLAYER_SPAWN`. **Không có nút "Skip Cutscene" giật cục — khung mở đầu ngắn gọn đúng 28 giây và tan mượt vào quyền điều khiển tay người chơi.**

---

## HỒI 1 (`00:00 – 02:45`) — HÀO XUẤT PHÁT: HƠI ẤM NHÂN DÂN & PHÁO SÁNG ĐẦU TIÊN

> **Thời điểm lịch sử:** `20:25, Đêm 06/05/1954` | **Địa điểm:** Hào xuất phát phía Đông Đồi A1 (`A1_Floor_JumpOff` → `A1_Floor_Leg2` → `A1_Floor_FireBay1` → `A1_Floor_Leg3` → `CHK_ACT2_FORK`).
> **Vũ khí khởi đầu (`ALLY-00` Trần Minh Khải):** `WPN_MosinM44` (đã nạp 5 viên trong hộp tiếp đạn + chỉ **1 kẹp 5 viên dự phòng** — cố ý tạo cảm giác khan hiếm thật sự trước khi nhận thêm từ dân công!) + `2× WPN_OF37_ThuPhao` + `2× Băng cá nhân`.
> **Môi trường & Quang học:** `LZ_Act1_StagingTrench (EV100 = -1.5)`. Bùn sét đỏ ngập mắt cá chân (`5–10 cm` nước đọng trên vỉ tre `PROP_TRENCH_DUCKBOARD`), mưa gió mùa rả rích, vài giọt nước mưa lăn mảnh ngoài rìa ống kính 1954.

### `00:00 – 00:40` | PHÚT MỞ MÀN (PHẦN A): DÂN CÔNG HỎA TUYẾN TRONG HÀO BÙN
- **Tọa độ & Không gian:** Người chơi (`ALLY-00`) nắm toàn quyền di chuyển ngay từ giây `00:00` tại `OBJ_ACT1_PLAYER_SPAWN [600, 4200, 100]`. Hai bên là vách hào đất sét đỏ cao `195 cm` (`A1_Wall_JumpOff_East` / `West`) còn hằn rõ hàng trăm vết cuốc xẻng đào tay nhem nhuốc của biết bao bàn tay bộ đội và nhân dân.
- **Định hướng thị giác Zero-HUD:** Cách `5 m` phía bắc trong lòng hào hẹp (`135 cm`) tỏa ra một quầng sáng vàng ấm rất nhỏ (`2000K`, tầm chiếu `2.5 m`) từ chiếc **đèn dầu che ống bơ (`PROP_SHADED_TIN_LAMP`)** đặt sát vách hào (che kín mặt trên để máy bay trinh sát Pháp không thấy).
- **Tương tác nhân văn không cắt cảnh:**
  - Người chơi lội nước bùn bước tới gần. Hai người **dân công hỏa tuyến** (`CIV-01` — người phụ nữ Bắc Trung Bộ ngoài 30 tuổi mặc áo vải nâu ướt sũng, quần xắn quá gối bết bùn đỏ, đi *dép cao su*; `CIV-02` — cậu thanh niên gầy đeo khăn rằn tối màu) đang hạ đôi **sọt tre (`PROP_SHOULDER_POLE_BASKET`)** và **đòn gánh tre** tựa sát vách hào.
  - Khi Khải bước vào bán kính `1.8 m`, `CIV-01` ngẩng lên trong ánh đèn dầu mờ, hai bàn tay lấm bùn chìa ra một **nắm cơm vắt bọc lá chuối ướt** và **2 kẹp đạn `7.62×54mmR` bọc vải dầu chống ẩm (`PROP_RICE_BALL_CLIP`)** — KHÔNG có mũi tên lấp lánh trên đầu, chỉ một chấm tương tác tinh tế (hoặc bấm `[E]` khi nhìn thẳng vào tay chị).
  - **`00:22` — `LOC_VI_P0_01` (`CIV-01` — Dân Công 1):** *"Cơm còn ấm muối vừng... cầm thêm hai kẹp đạn đi em."* *(Tiếng thì thầm khàn nhẹ, ấm áp và run lạnh trong mưa)*.
  - Khải đưa tay trái đỡ lấy (hoạt ảnh 1st-person ngắn `1.4s`, người chơi vẫn xoay nhẹ góc nhìn được — tuân thủ `CameraStabilityMode`), nhét nắm cơm vào túi vải hông và cất 2 kẹp đạn vào bao xe ngực (+10 viên `7.62×54mmR`, nâng tổng dự phòng lên 3 kẹp!).
  - **`00:34` — `LOC_VI_P0_02` (`CIV-02` — Dân Công 2):** Khi cậu né mình ép sát vách đất nhường lối hào hẹp `135 cm` cho Khải đi qua, gánh đòn tre cọ khẽ vào thành đất: *"Đường Pha Đin lầy lắm, nhưng gạo tới kịp rồi..."*

### `00:40 – 00:55` | PHÚT MỞ MÀN (PHẦN B): CỬA ĐƯỜNG HẦM ĐÀO NGẦM 49 MÉT
- **Tọa độ & Dẫn chuyện môi trường:** Tiến thêm `4 m` về phía bắc sát `A1_SapTunnel_Frame [750, 5020, 210]` (`SQ_SAPPER_SPAWN [640, 4760, 100]`).
- **Hình ảnh tư liệu:** Trước mặt là khung gỗ rừng chống hầm tối om dẫn sâu vào lòng Đồi A1. Xung quanh chất đầy **sọt đất đan tre (`PROP_AMMO_CRATE_VM`)** tràn đất sét đỏ ướt, **xẻng bộ binh & cuốc chim (`PROP_SAPPER_TOOLS`)** mòn vẹt, cùng một cuộn dây điện điểm hỏa màu đen chạy tuột xuống lòng hầm.
- Ngồi tựa vào cột gỗ là **Công binh hầm ngầm (`SAP-01`)** — mặt mũi, tay áo phủ kín một lớp bùn đỏ đặc quánh, ngực phập phồng thở mệt. **Bùi Xuân Lợi (`ALLY-02`)** đang quỳ cạnh kiểm tra lại mối nối và hai quả *thủ pháo* đeo trước ngực.
- **`00:46` — `LOC_VI_P0_03` (`SAP-01` — Công Binh):** *"Chín trăm sáu mươi cân... mười sáu đêm rồi. Đợi lệnh là châm."* *(Giọng khàn đặc vì thiếu dưỡng khí, ho khẽ một tiếng)*.
- **Giá trị cảm xúc:** Người chơi vừa tận mắt chứng kiến công sức 16 đêm đào tay bằng máu và bùn trước khi chính khối bộc phá ấy làm rung chuyển mặt đất ở Hồi 3.

### `00:55 – 01:25` | PHÚT MỞ MÀN (PHẦN C): BUỘC DẢI VẢI TRẮNG & KIỂM TRA KẸP ĐẠN (`Hold R`)
- **Tọa độ:** Quay lại gặp **Phạm Đình Tùng (`ALLY-01` — `SQ_LEADER_SPAWN [620, 4420, 100]`)** và **Đoàn Ngọc Tiến (`ALLY-03` — `SQ_SUPPORT_SPAWN [590, 3960, 100]`)** đứng sát cửa rẽ vào `A1_Floor_Leg2`.
- **`00:56` — `LOC_VI_B0_01` (`ALLY-01` — Tùng):** *"Kiểm tra súng. Cố giữ khô đạn."*
- **`01:00` — `LOC_VI_B0_02` (`ALLY-02` — Lợi):** *(Bước tới nhập đội, vỗ nhẹ vào bọc thủ pháo trước ngực)* *"Thủ pháo đủ hai quả rồi, anh Tùng."*
- **`01:04` — `LOC_VI_B0_03` (`ALLY-03` — Tiến):** Tiến xoay vai trái về phía Khải — dải vải trắng đánh đêm (`6 cm`, lấm bùn) buộc trên bắp tay anh bị tuột một đầu: *"Khải, buộc chặt băng trắng vào tay."*
  - **Tương tác Zero-HUD IFF Tutorial (`[E]`):** Khải thắt gọn dải vải trắng lên vai trái Tiến (1.2s hoạt ảnh đôi tay cận cảnh — người chơi ghi nhớ vĩnh viễn **dấu hiệu nhận diện đồng đội ban đêm mà KHÔNG cần nametag!**).
  - **`01:08` — `LOC_VI_P0_04` (`ALLY-03` — Tiến):** *"Được rồi. Sát nhau mà đi, đừng lạc trong khói."*
- **Kiểm tra súng Diegetic (`01:12 – 01:22`):** Nhắc tối giản nhất ở lần chơi đầu (nếu người chơi chưa ấn, Tùng khẽ hất cằm nhìn khẩu súng của Khải): người chơi giữ **`Hold R`** -> kích hoạt `LOC_PLY_FOLEY_04` (tiếng kim loại chạm nhẹ, Khải hơi nghiêng khẩu **`WPN_MosinM44`**, mở hé khóa nòng nhìn thấy 5 đít vỏ đồng `7.62×54mmR` nằm gọn trong hộp tiếp đạn rồi đóng lại êm ru).

### `01:25 – 02:45` | PHÁO SÁNG ĐẦU TIÊN & TIẾP CẬN TIỀN TIÊU
- **`01:25` — Pháo sáng dù Pháp bung nổ (`LZ_Act1_FlareZone`):**
  - *BỤP — XÈO!* Một quả pháo sáng ma-giê của Pháp phát sáng trên đỉnh sườn tây — bầu trời đêm lập tức bừng sáng trắng xanh lạnh lẽo (`EV100` vọt từ `-1.5` lên `+2.5`, `Speed Up = 1.8`). Mưa rơi biến thành hàng ngàn vệt bạc, bóng các vách đất xoay lắc lư dữ dội theo dù pháo sáng!
  - **`01:27` — `LOC_VI_B1_01` (`ALLY-03` — Tiến):** *"Pháo sáng! Áp sát vách hào!"* (Đồng đội đồng loạt khom thấp xuống dưới `118 cm` áp sát thành đất).
- **`01:35 – 02:15` — Bậc đứng bắn & Quan sát mục tiêu (`A1_Floor_Leg2` → `A1_Floor_FireBay1`):**
  - Tiểu đội tiến dọc `A1_Floor_Leg2` vào `A1_Floor_FireBay1` (`COV_01 [2275, 4050, 205]` / `COV_02 [2275, 4320, 205]`).
  - Người chơi tự nhiên bước lên **Bậc đứng bắn (`A1_FireBay1_Step`, `+45 cm`)**, nấp sau bờ bao cát `110 cm` (`A1_FireBay1_Sandbag`) và nghiêng người (`Lean Q/E`) quan sát sườn dốc: cách `28 m` phía trên là **Lô cốt tiền tiêu** của Pháp đang khạc từng tràng vệt đạn *tracer* từ khe châu mai hẹp `90×35 cm` qua hàng rào dây thép gai bị pháo xé nát.
- **`02:15 – 02:45` — Hiệu lệnh Khai Hỏa:**
  - Từ tuyến sau vọng lên tiếng còi gỗ dài ngắt quãng hòa cùng tiếng pháo bắn chuyển làn trên thung lũng Mường Thanh. Tùng vẫy tay (cử chỉ tay chiến thuật không lời), dẫn tiểu đội luồn nhanh qua đoạn hào cuối `A1_Floor_Leg3` tới điểm rẽ chiến thuật **`CHK_ACT2_FORK [3260, 4525, 200]`** *(Lưu checkpoint kín đáo — không popup UI)*. *(Tại thời điểm này `CIV-01`, `CIV-02`, `SAP-01` được cull hoàn toàn để giải phóng 100% ngân sách AI & Draw Calls cho giao tranh!)*

---

## HỒI 2 (`02:45 – 06:45`) — ĐỘT PHÁ LÔ CỐT TIỀN TIÊU & *"LẤY SÚNG ĐỊCH ĐÁNH ĐỊCH"*

> **Địa điểm:** Ngã ba `CHK_ACT2_FORK` → Sườn hố pháo (`LZ_Act2_CraterSlope`, `EV +2.5`) HOẶC Hào nhánh ngập nước (`A2_Floor_B1..B3`) → Khoang **Lô cốt tiền tiêu** (`LZ_Act2_PillboxInterior`, `EV -2.0`).
> **Quân địch hoạt động đồng thời:** `3 AI` (`1× FR-03` Xạ thủ lỗ châu mai `ENEMY_ACT2_PILLBOX_GUNNER` + `2× FR-02` Lính Dù bọc sườn `ENEMY_ACT2_BRANCH_SQUAD`).

### `02:45 – 03:30` | CHẠM TRÁN HỎA LỰC LỖ CHÂU MAI & NGÃ RẼ CHIẾN THUẬT
- Vừa chạm góc hào `COV_03 [3280, 4525, 200]`, xạ thủ Pháp trong lô cốt (`FR-03` tại `COV_12 [5300, 4300, 500]`) khai hỏa áp chế xối xả làm văng bùn đất từ mép hào xuống vai người chơi (`LOC_PLY_FOLEY_02` — tiếng giật mình hít gấp, đạn rít siêu âm `<= 250 cm`).
- **`02:50` — `LOC_FR_TAC_10` (`FR-03` — âm vọng xa qua khe gỗ):** *"Clouez-les! Feu soutenu!"*
- **`02:52` — `LOC_VI_B1_02` (`ALLY-01` — Tùng):** *"Lô cốt trước mặt! Đừng ngẩng đầu!"*
- **Tự do chọn 1 trong 2 Giải pháp Chiến thuật (Zero-HUD Choice):**
  - Nhìn thẳng phía trước là sườn dốc loang lổ hố pháo với các ụ đất/bao cát `110 cm` (`COV_04`–`COV_08`).
  - Rẽ tay phải (hướng Nam) ngay tại `CHK_ACT2_FORK` là **Hào Nhánh ngập nước (`A2_Floor_B1_T01`)** cắt chéo vòng sau lưng lô cốt.

### `03:30 – 05:30` | HAI ĐƯỜNG ĐỘT PHÁ (HOÀN TOÀN DO NGƯỜI CHƠI QUYẾT ĐỊNH)

#### Tuyến A — Áp Chế Sườn Hố Pháo & Đánh Thủ Pháo (`A2_Floor_Slope_T01..T11`)
- Tùng và Tiến chiếm `COV_04` / `COV_05` bắn kiềm chế lỗ châu mai (`LOC_VI_TAC_06`: *"Tôi bắn áp chế! Tiến đi!"*). Nếu người chơi bắn trúng mép gỗ lỗ châu mai bằng `WPN_MosinM44`, xạ thủ địch thụt vào trong và hô `LOC_FR_TAC_11` (*"Baissez la tête! Trop de feu!"*) — báo hiệu khoảng trống an toàn để chạy cúi!
- **`04:05` — `LOC_VI_B1_03` (`ALLY-02` — Lợi):** *"Khải, bắn áp chế! Tôi vòng trái đánh thủ pháo!"*
- Người chơi có thể yểm trợ cho Lợi áp sát góc mù (`COV_08`) ném thủ pháo (`LOC_VI_B1_04`: *"Thủ pháo! Nằm xuống!"*) HOẶC tự mình luồn qua các ụ bao cát `108–112 cm` (`COV_06` → `COV_07`), rút chốt giật kíp quả **`WPN_OF37_ThuPhao`** (`LOC_VI_TAC_03`) tống thẳng vào lỗ châu mai `90×35 cm`!
- Nếu quả thủ pháo lọt sát hoặc vào khe lô cốt -> địch hét hoảng loạn `LOC_FR_TAC_12` (*"Explosif! À couvert!"*) ngay trước tiếng nổ trầm đục thổi tung khói đen qua mái tôn gỉ!

#### Tuyến B — Đọ Súng Cận Chiến Hào Nhánh & Xuyên Cửa Gỗ (`A2_Floor_B1..B3`)
- Người chơi nhảy xuống hào nhánh ngập bùn sâu tới bắp chân (`A2_Floor_B1..B2`). Qua lớp tường đất dày, **Steam Audio Occlusion** truyền tiếng ủng da *brodequins* giẫm nước và khẩu lệnh tiếng Pháp bị nghẹt âm phía sau khúc cua `A2_Branch_Baffle_01`:
  - `LOC_FR_TAC_07`: *"À droite, dans le boyau!"*
- Hai lính Dù Pháp (`FR-02`, áo rằn ri *tenue léopard*, mũ sắt M51 bóng nước mưa cực kỳ dễ phân biệt trong ánh pháo sáng) đánh gần cự ly `4–12 m` với `MAT-49` và lựu đạn `OF-37`:
  - Khi địch hô **`LOC_FR_TAC_01` (*"Grenade!"*)** -> người chơi có đúng `3.5s` lùi qua góc chữ Z!
  - Khi địch hô **`LOC_FR_TAC_03` (*"Je recharge! Couvrez!"*)** hoặc **`LOC_FR_TAC_04` (*"À sec! Chargeur vide!"*)** -> cơ hội vàng áp sát hạ gục trong 1 phát `7.62×54mmR` xuyên ngực!
  - *(Nếu người chơi lỡ lia nòng qua đồng đội lao tới hỗ trợ -> `LOC_VI_TAC_17`: `"Cẩn thận! Quân ta!"` hoặc `LOC_VI_TAC_18`: `"Băng trắng đây! Đừng bắn!"`.)*
- Vòng tới `A2_Floor_RearVestibule [5675, 3675, 470]` ngay sau lưng lô cốt là cánh **cửa gỗ thông dày `20 cm` (`A2_Pillbox_WoodDoor [5600, 3825, 615]`)** khép hờ. Người chơi nghe rõ tiếng thở & tiếng xạ thủ bên trong nạp đạn qua gỗ -> dùng sức xuyên vật lý `<= 25 cm Wood_Timber` của **`WPN_MosinM44`** bắn thẳng xuyên cánh cửa gỗ làm văng dăm bào, nghe tiếng rên `LOC_FR_TAC_15` / `LOC_FR_TAC_14` xác nhận hạ mục tiêu không cần hitmarker!

### `05:30 – 06:45` | BODYCAM MAGIC #1 (SỐC TỐI `0.6s`) & THU GIỮ `WPN_MAT49`
- **Điểm chuyển quang học (`EV +2.5` → `EV -2.0`):** Bước qua ngưỡng cửa vào `LZ_Act2_PillboxInterior` (`OBJ_ACT2_CAPTURE_PILLBOX [5600, 4420, 500]`).
  - `Speed Down = 0.9` làm tầm nhìn tối sầm trong **`~0.6s`** giữa làn khói thuốc súng đặc quánh! Nếu còn 1 tên địch ẩn sau bờ bao cát trong nhà (`COV_13`/`COV_14`), tiếng nổ `Mosin M44` trong khoang gỗ đất hẹp gây **Indoor Slapback Reverb + Mic Limiter** dội ù màng nhĩ và tia lửa đầu nòng soi sáng tức thời cả căn hầm gỗ!
- **Khoảnh khắc Khan Hiếm & Chiến Lợi Phẩm (`06:10 – 06:45` — `WPN_PICKUP_MAT49 [5620, 4560, 500]`):**
  - Khoang lô cốt im ắng trở lại: xung quanh ngổn ngang vỏ hộp khẩu phần Pháp (`PROP_RATION_TIN`), bao cát rách, chiếc mũ sắt M51 móp méo đọng nước (`PROP_HELMET_DISCARDED`).
  - Khải giữ `Hold R` (`LOC_PLY_FOLEY_04`): hộp đạn `WPN_MosinM44` chỉ còn lác đác `2–4` viên cuối cùng!
  - Tiến bước vào từ cửa hào, đá nhẹ vào thùng đạn gỗ Pháp (`PROP_AMMO_CRATE_FR`, chữ khuôn `9 MM PM`) nơi đặt khẩu tiểu liên **`WPN_MAT49`** (báng dây thép, 2 băng đạn 32 viên dính bùn):
  - **`06:12` — `LOC_VI_P0_06` (`ALLY-03` — Tiến):** *"Đạn mình sắp cạn... lấy khẩu tiểu liên Pháp đi, Khải!"*
  - Người chơi bấm `[E]` nhặt **`WPN_MAT49`** (hoạt ảnh kéo báng dây thép *CẠCH!* giòn đanh, rút nhẹ băng 32 viên kiểm tra trọng lượng). Tiểu đội tập hợp băng bó nhanh nếu cần (`Hold H`, `LOC_PLY_FOLEY_03`), rồi bước qua cửa Tây lô cốt tiến vào hào ẩn nấp Hồi 3.

---

## HỒI 3 (`06:45 – 10:15`) — KHỐI BỘC PHÁ 960 KG TNT & HỐ BỘC PHÁ CÂY ĐA CỤT

> **Thời điểm lịch sử:** `20:29 – 20:35, 06/05/1954` | **Địa điểm:** Hào ẩn nấp sâu `195 cm` (`CHK_ACT3_HOLD` → `OBJ_ACT3_DETONATION_HOLD`) → Tâm nổ `FX_960KG_TNT_EPICENTER` → Hố bộc phá & **Gốc Cây Đa Cụt (`A3_Hero_BanyanStump`)** → Thềm cửa Hầm Ngầm (`WPN_PICKUP_PPSH41`).

### `06:45 – 07:10` | HÀO ẨN NẤP SÂU `195 cm` & MƯA PHÁO CỐI
- Tiểu đội bước vào **`CHK_ACT3_HOLD [6350, 4300, 600]`** (`LZ_Act3_BlastHoldTrench`, `EV -1.5`). Checkpoint lưu tự động kín đáo.
- Phát hiện tiền tiêu bị mất, pháo cối 81mm từ đỉnh A1 và Mường Thanh giội thẳng xuống sườn đông! Tiếng rít đạn cối xé gió dồn dập (`LOC_VI_TAC_14`: *"Pháo tới! Sát đất!"*), từng tảng bùn sét đỏ rụng lả tả từ mép hào xuống mũ cối.
- Qua khe hở mép hào `COV_15`, xa phía trước `20 m` trên đỉnh đồi tối om vẫn lấp lánh ánh chớp đầu nòng từ khối lô cốt lớn của Pháp che chắn cửa vào Hầm Ngầm.

### `07:10 – 07:25` | TÍN HIỆU CÔNG BINH & 5 GIÂY SINH TỬ TƯƠNG TÁC (`OBJ_ACT3_DETONATION_HOLD`)
- Tại `OBJ_ACT3_DETONATION_HOLD [6550, 4300, 600]`, giữa tiếng cối nổ rầm trời, một tràng tín hiệu giật dây / ánh đèn chớp đỏ ngắn từ cửa đường hầm công binh truyền lên tuyến hào! 16 đêm đào tay 49 mét trong lòng đất sét đã tới giây phút quyết định.
- **`07:10` — `LOC_VI_P0_05` (`ALLY-02` — Lợi):** *(Hét lạc giọng giữa tiếng nổ)* *"Anh Tùng! Công binh báo thông dây rồi — năm giây nữa!"*
- **`07:14` — `LOC_VI_B0_04` (`ALLY-01` — Tùng):** *(Quay hẳn về phía Khải và cả tổ, gào khàn cả cổ — khẩu lệnh chống chấn áp phổi có thật trong lịch sử!)* *"Sắp điểm hỏa! Bịt tai — há miệng ra!"*
- **Cơ chế sinh tồn tương tác (`T-00:05` → `T-00:00` — KHÔNG KHÓA CAMERA!):**
  - Tùng, Lợi, Tiến lập tức ngồi thụp xuống ép lưng vào thành hào sâu `195 cm`, áp hai lòng bàn tay lên tai.
  - Người chơi **giữ 100% quyền điều khiển**: phải tự ấn **`Crouch (C)` hoặc `Prone (Z)`** thu mình dưới mép đất trong 5 giây căng thẳng nghe rõ từng nhịp tim dồn dập! *(Nếu người chơi cố tình đứng thẳng ló đầu lên mép hào khi nổ -> bị sóng áp suất quật mạnh ngã sấp, giảm sức tập trung và văng đầy bùn đỏ lên rìa ống kính).*

### `07:25 – 07:45` | KHOẢNH KHẮC LỊCH SỬ — KHỐI BỘC PHÁ 960 KG TNT (`20:30, 06/05/1954`)
- **Tâm nổ:** `FX_960KG_TNT_EPICENTER [8100, 4400, 750]` (cách hầm ẩn nấp `~15 m` về phía tây bắc).
- **Trình diễn đa giác quan chính xác sử học (KHÔNG phải quả cầu lửa Hollywood!):**
  1. **`T+00:00.0`:** Cả lòng đất dưới đôi dép cao su rung chuyển bần bật bằng một tiếng gầm **siêu trầm `40–120 Hz` (*"ỤC!!"* )** dội thẳng từ lòng đất lên lồng ngực — mặt sườn đồi trước mắt bị nhấc bổng lên như sóng biển vỡ tung!
  2. **`T+00:00.2`:** Chớp sáng `LZ_Act3_DetonationFlash (EV +4.5)` lóe lên ngắn ngủi giữa cột khói đen khổng lồ và mảnh gỗ lô cốt Pháp vỡ tan tành bắn vọt lên nền trời mưa.
  3. **`T+00:00.5` → `T+00:04.5`:** **`LOC_VI_B0_05` (`PLAYER`)** + **`LOC_PLY_FOLEY_05`** — Khải hụt hơi ho sặc bụi thuốc nổ; bầu không khí lập tức bị hút chân không rồi kích hoạt **`snapshot:/Audio/Tinnitus`** (tiếng rít ù tai giảm dần trong `4.5s`, hoặc bộ lọc trầm ấm `Low-Pass 600 Hz` nếu `TinnitusSafeFilter = On`!).
  4. Suốt `4.5 giây`, những tảng **bùn đất sét đỏ ướt nặng trịch**, mảnh tôn rách và dăm gỗ rơi rào rào xuống thành hào và vẩy vài vệt bùn thực tế lên góc rìa thấu kính 1954 *(nhẹ nhàng, không che tầm ngắm trung tâm, tôn trọng `CameraStabilityMode`)*.

### `07:45 – 09:40` | XUNG PHONG HỐ BỘC PHÁ & GỐC CÂY ĐA CỤT (`LZ_Act3_CraterZone`, `EV +2.8`)
- Tiếng ù tai vừa tan, từ trên vành hố nổ khói mù mịt, liên tiếp 2 quả pháo sáng Pháp phụt lên trong hoảng loạn. Vọng xuyên làn khói khét lẹt là tiếng gào khản đặc của viên hạ sĩ quan Pháp:
  - **`07:50` — `LOC_FR_B1_01` (`FR-04` — French NCO):** *"Le blockhaus a sauté! Aux créneaux!"*
- **`07:53` — `LOC_VI_B0_06` (`ALLY-01` — Tùng):** *(Vụt đứng dậy vẫy khẩu PPSh-41 lên trời, gào xé mưa)* *"Bộc phá nổ rồi! Tổ Ba — lên hào!"*
- **Cảnh quan Hố Bộc Phá (`A3_Floor_Crater_T01..T07`):** Cả mảng sườn đồi biến thành một lòng chảo khổng lồ nghi ngút khói thuốc nổ, đầy gỗ gãy, tôn lượn sóng xé rách (`PROP_TRENCH_CORRUGATED`), và những dải **dù pháo sáng cháy dở (`HERO_FLARE_SHROUD`)** vướng phấp phới trên cọc thép gai. Sừng sững ở rìa bắc lòng chảo là cột mốc lịch sử không thể nhầm lẫn: **`A3_Hero_BanyanStump` (*Gốc Cây Đa Cụt*, `[8600, 5650, 1020]`)**.
- **Giao tranh CQB giữa màn khói (`ENEMY_ACT3_CRATER_WAVE` — `3 AI` lính Pháp choáng váng tái lập phòng tuyến quanh Cây Đa Cụt):**
  - *Hai hướng tiến công tự do:* (1) Xông qua các ụ đất nổ `110 cm` (`COV_16` → `COV_17` → `COV_19` tại Gốc Cây Đa Cụt), HOẶC (2) Luồn vòng theo **Hào Nam (`A3_Floor_SouthTr_T01..T06`)** móc sườn thẳng vào thềm Hầm Ngầm (`A3_Floor_BunkerApron`).
  - Khói thuốc nổ che khuất tầm nhìn thật sự (AI không aimbot!): nghe rõ tiếng lính Pháp hoảng loạn bắn hú họa vào làn khói **`LOC_FR_TAC_17` (*"Je vois rien! Tirez dans la fumée!"*)**, tiếng báo vị trí **`LOC_FR_TAC_08` (*"Dans le cratère! Feu!"*)**, và khi tuyến đầu vỡ -> địch vừa lùi vừa gọi nhau rút vào hầm: **`LOC_FR_TAC_13` (*"Repli sur l'abri!"*)**!
  - Người chơi phát huy tối đa khẩu **`WPN_MAT49`** vừa thu giữ — từng loạt `9×19mm` đanh gọn dọn sạch các ụ bùn quanh Gốc Cây Đa Cụt trong lúc Tùng & Tiến yểm trợ hai cánh (`LOC_VI_TAC_07`, `LOC_VI_TAC_10`, `LOC_VI_TAC_11`).

### `09:40 – 10:15` | TIẾP LỬA TRƯỚC CỬA HẦM NGẦM — THU NHẬN `WPN_PPSh41`
- Tiểu đội hội quân tại thềm đất **`A3_Floor_BunkerApron`** (`COV_23`/`COV_24`) ngay sát cửa gạch vỡ đen ngòm dẫn xuống **Hầm Ngầm Đồi A1**.
- Bên cạnh một bờ đất sạt là di vật lặng lẽ của mũi xung kích đợt trước: một chiến sĩ trinh sát đã hy sinh nằm tựa vào bao cát, chiếc **mũ cối bọc lưới rách (`PROP_HELMET_DISCARDED`)** và cuộn băng cá nhân thấm máu nằm cạnh; trong tay anh vẫn ghì chặt khẩu **`WPN_PPSh41` băng trống 71 viên (`WPN_PICKUP_PPSH41 [9060, 4350, 950]`)**.
- Tùng quỳ gối xuống im lặng đúng `1.5 giây`, đưa bàn tay lấm bùn nhẹ nhàng vuốt mắt cho người đồng đội không quen tên, rồi ngẩng lên nhìn Khải:
  - **`09:50` — `LOC_VI_P0_07` (`ALLY-01` — Tùng):** *"Đại đội bạn mở đường tới đây... cầm lấy băng trống, vào hầm thôi."*
  - **`10:02` — `LOC_VI_TAC_20` (`ALLY-01` — Tùng):** *(Giọng trầm, hít sâu trước cửa tối)* *"Tạm êm. Kiểm tra đạn đi."*
- Người chơi cầm lấy **`WPN_PPSh41`** (`7.62×25mm`, `900 RPM`, nặng tay và đầy uy lực cho cận chiến hầm tối), có thể kiểm tra trọng lượng băng trống (`Hold R`) và quấn băng cá nhân (`Hold H`, `LOC_PLY_FOLEY_03`) trước khi bước qua khung gạch đổ.

---

## HỒI 4 (`10:15 – 14:30`) — ĐỘT PHÁ HẦM NGẦM & RẠNG SÁNG 07/05/1954 TRÊN ĐỈNH A1

> **Thời điểm lịch sử:** Từ đêm khuya 06/05 nén nhịp liền mạch qua lòng hầm tối tới **`~04:30 Rạng sáng 07/05/1954`**.
> **Địa điểm:** **Hầm Ngầm Đồi A1** (`CHK_ACT4_BUNKER`, `LZ_Act4_UndergroundBunker EV -2.0`) → Ngưỡng cửa Tây (`LZ_Act4_DawnThreshold EV -1.8`) → Sườn Tây Đỉnh A1 (`LZ_Act4_DawnCrest EV +5.0`) → Đỉnh Cờ (`OBJ_ACT4_SUMMIT_FLAG`).

### `10:15 – 12:10` | PHẦN 4A: ĐỘT PHÁ HẦM NGẦM THUỘC ĐỊA (`LZ_Act4_UndergroundBunker`)
- **Bước vào địa ngục kín (`CHK_ACT4_BUNKER [9720, 3400, 950]`):** Lưu checkpoint kín đáo.
  - **`10:18` — `LOC_VI_B2_01` (`ALLY-01` — Tùng):** *"Cửa hầm ngầm đây! Đi sát lưng nhau!"*
  - Ngay giây đầu đặt chân qua bức tường gạch vôi vàng nứt toác (`PROP_BUNKER_MASONRY` — nền móng dinh thự thuộc địa cũ trên Đồi A1), **Steam Audio** chuyển đột ngột sang không gian gạch-gỗ dội âm ghẹt thở; tiếng mưa ngoài trời lập tức bị bóp nghẹt lại thành tiếng ầm ĩ xa xăm sau tường dày `40 cm`.
- **Ánh sáng & Kể chuyện môi trường trong bóng tối (`EV -2.0`):**
  - Hành lang chia 3 khoang có các tường ngăn gạch (`A4_Bunker_Part1`, `Part2`) và ụ bao cát chặn góc (`COV_25`–`COV_29`).
  - Nguồn sáng duy nhất ở khoang giữa là chiếc **đèn bão dầu hỏa thuộc địa (`HERO_STORM_LANTERN`, `2000K`)** treo trên xà gỗ — mỗi tiếng súng hoặc lựu đạn làm nó lắc lư dữ dội, quét những dải bóng đen điên cuồng khắp tường vôi lở! *(Đèn có thể bị bắn vỡ — đẩy cả phòng vào bóng tối tuyệt đối chỉ còn ánh chớp đầu nòng!)*
  - Trên chiếc bàn gỗ ở khoang chỉ huy (`A4_Bunker_PhoneTable [11050, 3850, 1040]`) đặt chiếc **máy điện thoại hữu tuyến Pháp (`HERO_FIELD_PHONE`)** ống nghe buông thõng với sợi dây đen bị mảnh pháo cắt đứt — biểu tượng câm lặng của cứ điểm đã bị cô lập hoàn toàn khỏi Mường Thanh.
- **Giao tranh CQB cự ly `4–12 m` (`ENEMY_ACT4_BUNKER_CQB` — `3 AI` lính giữ hầm + Sĩ quan chỉ huy):**
  - **`10:30` — `LOC_FR_B2_01` (`FR-01` — vang dội sau lớp bao cát `COV_26`):** *"Ils sont dans l'abri! Tenez le couloir!"*
  - **`10:38` — `LOC_FR_TAC_09` (`FR-02` — canh cửa thông phòng):** *"À l'entrée! Ne passez pas!"*
  - **`10:48` — `LOC_VI_B2_02` (`ALLY-03` — Tiến):** *(Bóng tối mù mịt, chỉ thấy chớp đạn `MAT-49` của địch)* *"Tối lắm — bắn theo chớp lửa!"*
  - Tại đây khẩu **`WPN_PPSh41`** phát huy sức tàn phá nghẹt thở: tốc độ `900 RPM` phun bão lửa `7.62×25mm` soi rực từng mảng gạch đỏ vỡ vụn, khói thuốc súng đặc kịt không gian hẹp, giật lò xo đòi hỏi người chơi kìm nhịp điểm xạ hoặc tung quả **`WPN_OF37_ThuPhao`** cuối cùng qua góc khuất (`LOC_VI_TAC_03` / `LOC_FR_TAC_01` né lựu đạn `OF-37` địch ném ngược lại!).
- **Chuyển nhịp sang Rạng Đông (`11:55 – 12:10`):**
  - Khoang chỉ huy cuối cùng (`COV_29`) im bặt trong màn khói đắng. Tiến lên con dốc gạch (`A4_Bunker_Ramp_T01..T06`), qua khe cửa Tây sập nửa mái hắt vào một luồng ánh sáng **xám xanh lạnh giá của rạng sáng 07/05/1954** — đêm dài 38 ngày trên Đồi A1 sắp chấm dứt!
  - **`12:04` — `LOC_VI_B2_03` (`ALLY-01` — Tùng):** *(Thở hồng hộc, giọng khàn đục khói súng)* *"Phòng này sạch! Lên cửa tây — trời hửng rồi!"*

### `12:10 – 13:35` | PHẦN 4B: BODYCAM MAGIC #2 (LÓA TRẮNG RẠNG ĐÔNG `0.5s`) & ĐỢT PHẢN KÍCH CUỐI CÙNG
- **Khoảnh khắc Quang học Đỉnh cao (`LZ_Act4_DawnThreshold EV -1.8` → `LZ_Act4_DawnCrest EV +5.0`):**
  - Người chơi bước ra khỏi cửa hầm tối `A4_Bunker_West` sang đỉnh sườn Tây đón thẳng luồng ánh sáng mây mù trắng lạnh của **rạng sáng 07/05/1954 (`~04:30`)**.
  - `Speed Up = 1.8` tạo đúng **`0.5 giây` lóa trắng rực (*Dawn White-Out Blowout*)**!
  - Đúng ngay giữa `0.5 giây` mắt còn lóa, 3 phát đạn `7.5mm` & `9mm` rít ngang tai (*Supersonic Bullet Snap* `<= 250 cm`), xé toạc mép bao cát bên cạnh — phản xạ sinh tồn buộc người chơi nhào ngay xuống sau bờ **`A4_Crest_ExitSandbag [11750, 4300, 1235]` (`COV_30`)**!
- **Đợt Phản Kích Tuyệt Vọng Trong Sương Sớm (`ENEMY_ACT4_DAWN_COUNTER` — `4 AI` Lính Dù Pháp do `FR-04` NCO dẫn đầu):**
  - Khi phơi sáng dịu lại trong nền sương sớm lạnh lẽo, từ làn sương mù trắng đục phía Tây Đồi A1 hiện dần ra những bóng **mũ sắt tròn M51 & áo rằn ri *tenue léopard*** lao ngược lên dốc hòng đoạt lại mỏm đồi!
  - **`12:18` — `LOC_FR_B3_01` (`FR-04` — French NCO, tiếng hét vỡ giọng trong sương):** *"En avant! Reprenez la crête!"*
  - **`12:22` — `LOC_VI_B3_01` (`ALLY-03` — Tiến):** *"Phản kích hướng tây! Ba tên trong sương!"*
  - Giao tranh đỉnh điểm cuối cùng dọc tuyến bao cát đỉnh đồi (`COV_31` bậc bắn sườn Bắc và chuỗi bao cát `COV_32`–`COV_36`): địch hô **`LOC_FR_TAC_16` (*"Contre-attaque! En avant!"*)** và **`LOC_FR_TAC_18` (*"Tenez bon! Jusqu'au bout!"*)** — không hề ngớ ngẩn, chiến đấu bằng sự tuyệt vọng chân thực của người lính bị dồn tới chân tường.
  - **`12:55` — `LOC_VI_B3_02` (`ALLY-02` — Lợi):** *(Băng đạn gần cạn, ghì chặt mép hào)* *"Gần hết đạn rồi! Giữ chặt hào!"*
  - Người chơi cùng Tùng, Lợi, Tiến ghìm chặt sườn dốc trong màn sương xám, tận dụng từng viên `PPSh-41` / `MAT-49` / `Mosin M44` cuối cùng đến khi phát súng chống trả cuối cùng từ mỏm đá phía Tây im bặt hoàn toàn.

### `13:35 – 14:30` | PHẦN 4C: KẾT THÚC LẶNG LẼ & ĐẦY NHÂN TÍNH (RẠNG SÁNG 07/05/1954)

> **Chỉ đạo Nghệ thuật Tối thượng (Earned Quietude):**
> **TUYỆT ĐỐI KHÔNG** có nhạc giao hưởng kèn đồng oai hùng! **TUYỆT ĐỐI KHÔNG** có màn hô khẩu hiệu hay vung súng ăn mừng kiểu điện ảnh Hollywood! Sự vĩ đại của chiến thắng Đồi A1 nằm ở **sự tĩnh lặng rợn người sau 38 ngày đêm máu lửa**.

- **`13:35 – 13:55` — Sự Im Lặng Trở Về:**
  - Phát súng cuối cùng tắt lịm. Tiếng vọng tan dần xuống lòng chảo Điện Biên Phủ.
  - Chỉ còn 4 lớp âm thanh tự nhiên: *(1)* tiếng gió núi Tây Bắc lạnh buốt thổi qua những bao cát rách và mảnh tôn uốn cong; *(2)* tiếng củi gỗ cháy lép bép từ mái hầm sập; *(3)* tiếng đại bác rời rạc rất xa dưới đáy thung lũng Mường Thanh; và *(4)* tiếng thở dốc chậm dần của chính Khải (`LOC_PLY_FOLEY_01` hạ nhịp).
  - Người chơi giữ **100% quyền tự do đi lại** (hạ nhẹ nòng súng xuống tư thế nghỉ *Low-Ready*) bước 12 mét cuối lên mép đỉnh Tây **`A4_Summit_WestRim_Sandbag [13360, 4300, 1455]`**.
  - Hai bên đường: **Tiến (`ALLY-03`)** lặng lẽ ngồi tựa lưng vào thùng đạn vỡ, tự quấn mảnh băng cá nhân lên vết xước bắp tay; **Lợi (`ALLY-02`)** ngồi xổm bên bờ đất, mặt đen kịt khói bộc phá, cúi nhìn hai bàn tay run nhẹ sau cơn căng thẳng tột độ.
- **`13:55 – 14:15` — Cắm Cờ Trên Đỉnh Đồi A1 (`OBJ_ACT4_SUMMIT_FLAG [13100, 4300, 1400]`):**
  - **Phạm Đình Tùng (`ALLY-01`)** bước chậm tới sát bên Khải. Anh rút từ trong áo bông ra một **lá cờ đỏ đã sờn mép và lấm chấm bùn đất**, buộc chặt hai nút dây lên một đoạn gậy tre vát nhọn nhặt từ rào chắn, rồi dùng cả hai tay cắm sâu xuống nền đất đỏ mềm của đỉnh Đồi A1. Lá cờ ướt nước mưa nặng trĩu, chỉ khẽ bay phần phật trong gió sớm.
  - Tùng đứng lặng hai giây, thở ra một hơi dài tưởng như trút hết sức nặng của suốt 9 năm từ thời biên giới 1950 tới hôm nay, rồi nói thật khẽ:
  - **`14:04` — `LOC_VI_B3_03` (`ALLY-01` — Tùng):** *"Hết rồi... Đồi A1 của ta rồi. Nhìn xuống Mường Thanh kìa..."*
- **`14:10 – 14:22` — Khép Lại Vòng Tròn Với Nhân Dân:**
  - Nhìn về phía Tây: qua màn sương bình minh đang tan dần là toàn cảnh **thung lũng Mường Thanh** khói trắng lờ mờ bên dòng sông Nậm Rốm — trái tim tập đoàn cứ điểm Pháp giờ đã phơi trần ngay dưới chân Đồi A1 *(chiều hôm ấy, 17:30 ngày 07/05/1954, tướng De Castries ra hàng)*.
  - Nếu người chơi khẽ quay đầu nhìn ngược về sườn đất đỏ phía Đông vừa bò lên: từ dưới các nhánh giao thông hào ngập bùn xa tít bên dưới, trong ánh sáng trắng đục của rạng sáng 07/05, những bóng người nhỏ bé của **đội tải thương khiêng cáng tre (`PROP_BAMBOO_STRETCHER`) và dân công hỏa tuyến** đang lầm lũi trèo dốc đi lên đón thương binh và mang nước uống — **lặng lẽ khép lại vòng tròn nhân văn đã mở ra ở Phút `00:22` với nắm cơm vắt muối vừng.**
- **`14:22 – 14:30` — Khung Hình Kết & Lời Tưởng Niệm:**
  - Giữ nguyên 5 giây góc kính phóng viên 1954 lấm lem bùn đất đỏ nhìn lá cờ ướt khẽ lay trên nền trời xám bình minh.
  - Cắt gọn sang màn hình đen (tiếng gió núi giảm dần trong `2.0s`).
  - Hiện một dòng chữ trắng nhỏ, trang nghiêm giữa màn hình:
    - **VI:** *Tưởng nhớ các chiến sĩ, công binh, thanh niên xung phong và hàng trăm nghìn người dân Việt Nam đã mang cuộc kháng chiến 1946–1954 trên đôi vai mình.*
    - **EN:** *In remembrance of the soldiers, combat engineers, youth volunteers, and hundreds of thousands of ordinary Vietnamese civilians who carried the 1946–1954 resistance on their shoulders.*
  - Tắt chữ -> Hiện thẻ tiêu đề tối giản: **`PROJECT: 54`**.

---

## PHỤ LỤC: MA TRẬN ĐỒNG BỘ 1:1 (CONTRACT VERIFICATION MATRIX)

> Bảng kiểm tra bắt buộc cho `tactical-ai-programmer`, `spatial-audio-ux-director`, `fps-gameplay-programmer` & `fps-qa-performance-auditor` bảo đảm **0 `LOC_ID` mồ côi**, **0 sai lệch tọa độ**, và **100% an toàn Motion-Sickness**.

| Hồi | Anchor tọa độ (`blockout-coordinates.json`) | Vùng ánh sáng (`EV100`) | Vũ khí / Tương tác Diegetic | `LOC_ID` Đã Đồng Bộ 1:1 (`battlefield-callouts-vi-fr.md`) | Kiểm soát An toàn Motion-Sickness & Accessibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hồi 1** | `OBJ_ACT1_PLAYER_SPAWN`, `A1_SapTunnel_Frame`, `A1_FireBay1_Step`, `CHK_ACT2_FORK` | `LZ_Act1_StagingTrench (-1.5)` → `LZ_Act1_FlareZone (+2.5)` | `[E]` Nhận cơm vắt + 2 kẹp đạn; `[E]` Buộc vải trắng; `Hold R` kiểm tra `WPN_MosinM44`; `Lean Q/E` | `LOC_VI_P0_01`, `LOC_VI_P0_02`, `LOC_VI_P0_03`, `LOC_VI_B0_01`, `LOC_VI_B0_02`, `LOC_VI_B0_03`, `LOC_VI_P0_04`, `LOC_PLY_FOLEY_04`, `LOC_VI_B1_01` | Hoạt ảnh trao tay & buộc vải **không khóa xoay đầu đột ngột**; `DirectionalSubtitles` hiển thị rõ thoại thì thầm; cull `CIV-01/02` & `SAP-01` tại `CHK_ACT2_FORK`. |
| **Hồi 2** | `CHK_ACT2_FORK`, `COV_04`–`COV_14`, `A2_Pillbox_WoodDoor`, `OBJ_ACT2_CAPTURE_PILLBOX`, `WPN_PICKUP_MAT49` | `LZ_Act2_CraterSlope (+2.5)` → `LZ_Act2_PillboxInterior (-2.0)` | `WPN_MosinM44` xuyên gỗ `<= 25 cm`; `WPN_OF37_ThuPhao`; nhặt **`WPN_MAT49`**; `Hold H` băng bó | `LOC_FR_TAC_10`, `LOC_VI_B1_02`, `LOC_VI_B1_03`, `LOC_VI_B1_04`, `LOC_VI_P0_06`, `LOC_PLY_FOLEY_02`, `LOC_PLY_FOLEY_03` + Dynamic `LOC_VI_TAC_01..20` (gồm `LOC_VI_TAC_17/18`) & `LOC_FR_TAC_01..15` | `Speed Down = 0.9` không giật frame (`<= 16.6 ms`); phụ đề `[FR]` có hướng `[L]`/`[R]` cho cảnh báo lựu đạn `LOC_FR_TAC_01` & thay đạn `LOC_FR_TAC_03`. |
| **Hồi 3** | `CHK_ACT3_HOLD`, `OBJ_ACT3_DETONATION_HOLD`, `FX_960KG_TNT_EPICENTER`, `A3_Hero_BanyanStump`, `COV_15`–`COV_24`, `WPN_PICKUP_PPSH41` | `LZ_Act3_BlastHoldTrench (-1.5)` → `DetonationFlash (+4.5)` → `CraterZone (+2.8)` | `Crouch/Prone` 5s đếm ngược tự chủ; `WPN_MAT49` dọn hố nổ; nhặt **`WPN_PPSh41`** | `LOC_VI_TAC_14`, `LOC_VI_P0_05`, `LOC_VI_B0_04`, `LOC_VI_B0_05`, `LOC_PLY_FOLEY_05`, `LOC_FR_B1_01`, `LOC_VI_B0_06`, `LOC_FR_TAC_08`, `LOC_FR_TAC_13`, `LOC_FR_TAC_17`, `LOC_VI_P0_07`, `LOC_VI_TAC_20` | Sóng nổ 960 kg tuân thủ **`CameraStabilityMode (15%–100%)`** & **`TinnitusSafeFilter`** (thay 4.2 kHz bằng `Low-Pass 600 Hz`); vệt bùn chỉ ở rìa thấu kính. |
| **Hồi 4** | `CHK_ACT4_BUNKER`, `A4_Bunker_PhoneTable`, `COV_25`–`COV_36`, `A4_Crest_ExitSandbag`, `A4_Summit_WestRim_Sandbag`, `OBJ_ACT4_SUMMIT_FLAG` | `LZ_Act4_UndergroundBunker (-2.0)` → `Threshold (-1.8)` → `DawnCrest (+5.0)` | `WPN_PPSh41` (`900 RPM`) CQB hầm tối; đèn bão bắn vỡ được; `Hold R` / `Hold H`; đi bộ tự do kết màn | `LOC_VI_B2_01`, `LOC_FR_B2_01`, `LOC_FR_TAC_09`, `LOC_VI_B2_02`, `LOC_VI_B2_03`, `LOC_FR_B3_01`, `LOC_FR_TAC_16`, `LOC_FR_TAC_18`, `LOC_VI_B3_01`, `LOC_VI_B3_02`, `LOC_PLY_FOLEY_01`, `LOC_VI_B3_03` | Lóa trắng `0.5s` ở `LZ_Act4_DawnThreshold` dùng đường cong mượt `Speed Up = 1.8` (không chớp strobe hại mắt); kết thúc bình yên không rung lắc camera. |
