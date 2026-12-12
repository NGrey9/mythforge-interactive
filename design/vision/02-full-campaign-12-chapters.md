# Project: 54 — Kiến Trúc Chiến Dịch Toàn Diện 4 Mặt Trận · 12 Chương (1946–1954)

| Trường thông tin | Đặc tả khóa (LOCKED — Vision Expansion Charter · Wave A Synchronized) |
| :--- | :--- |
| **Tên thương mại (100% IP gốc)** | **Project: 54** (MythForge Interactive — 100% sử liệu công khai cuộc Kháng chiến chống Pháp 1946–1954) |
| **Chủ sở hữu tài liệu** | `fps-game-director` (`design/vision/02-full-campaign-12-chapters.md`) |
| **Cấu trúc Toàn Chiến Dịch** | **04 Mặt trận lịch sử (Theaters I–IV) · 12 Chương liền mạch góc nhìn thứ nhất (`19/12/1946 – 07/05/1954`)** |
| **Hệ 04 Nhân Vật Chính Gốc** | **Trần Minh Khải (`PROTAG-01`)** · **Lê Quốc Bảo (`PROTAG-02`)** · **Nguyễn Văn Hòa (`PROTAG-03` / `SAP-01`)** · **Võ Thành Sơn (`PROTAG-04`)** — đồng bộ 1:1 với [four-protagonists-1946-1954.md](file:///d:/projects/game/design/narrative/four-protagonists-1946-1954.md) và [loop-state.json](file:///d:/projects/game/production/loop-state.json) |
| **Nền tảng Kỹ thuật Siêu thực** | **Unreal Engine 5.5** (`True-FP Full-Body IK`, `Control Rig`, `Physics Control`, `Chaos Destruction`, `Niagara VFX`, `Lumen/Nanite/VSM`, `MetaSounds + FMOD Indie Free + Steam Audio`) |
| **Ranh giới Phạm vi Năm 1** | **Hero Vertical Slice (85%):** `Ch11 — Đồi A1 (Eliane 2)` (`135 m × 85 m`, 100% hoàn thiện) + **CQB Proof-of-Concept Micro-Theater (15%, mô-đun không chặn Ch11):** `Ch1 — Hà Nội 1946` (`76 m × 56 m` / `7,600 × 5,600 cm`, trong trần `<= 140 m × 90 m`, không thêm vũ khí vào hợp đồng Đồi A1) |
| **Bảo toàn Hợp đồng Năm 1 & Wave A** | Giữ nguyên 100% `CHECK_1..CHECK_7` từ [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md), [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json), [callout-localization-vi-fr.json](file:///d:/projects/game/design/audio-ui/callout-localization-vi-fr.json); đồng bộ 1:1 với [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json), [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json), [02-hanoi-1946-cqb-layout.md](file:///d:/projects/game/design/levels/02-hanoi-1946-cqb-layout.md), [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) |
| **Ngân sách & Hiệu năng Khóa** | **`$0.00` Cloud-First** \| `60 FPS (<= 16.6 ms)` \| `1% low >= 45 FPS` \| `<= 6.0 GB VRAM` \| `<= 1,500 Draw Calls` |

---

## 1. Tầm Nhìn Biên Niên Sử Toàn Quốc Kháng Chiến (1946–1954) Qua Thấu Kính Bodycam UE5.5

**Project: 54** tái hiện trọn vẹn hành trình lịch sử **Toàn quốc kháng chiến (19/12/1946 – 07/05/1954)** khép lại **9 năm trường kỳ kháng chiến** không phải dưới dạng một chuỗi hành lang bắn súng arcade tuyến tính, mà như **một bộ biên niên sử cận thực 100% góc nhìn thứ nhất liên tục** (*Continuous First-Person Combat-Correspondent Raw Lens*). Mỗi chương là một mảnh ghép lịch sử độc lập về địa hình, khí hậu, độ tương phản quang học (`Auto-Exposure EV100`), âm học không gian (*Steam Audio Occlusion*) và chiến thuật sinh tồn thực chiến của bốn người lính Việt Nam thuộc bốn binh chủng tiêu biểu — cùng hội tụ trong đêm `06–07/05/1954` tại lòng chảo Điện Biên Phủ.

### 1.1. Sơ Đồ Tiến Trình 4 Mặt Trận · 12 Chương & Phân Bổ 4 Góc Nhìn (Multi-POV)

```mermaid
flowchart TD
    subgraph T1["Mặt Trận I: Hà Nội - Toàn Quốc Kháng Chiến (12/1946 - 02/1947)"]
        CH1["Ch1: Chiến Lũy Thủ Đô & Bắc Bộ Phủ | Khải (CQB) -> Hòa (Bom ba càng) · Year-1 PoC 76x56m"]
        CH2["Ch2: 60 Ngày Đêm - Đục Tường Thông Nhà | Khải · Chaos 14cm Wall-Breach Phố Cổ"]
        CH1 --> CH2
    end

    subgraph T2["Mặt Trận II: Vùng Cao Biên Giới (1949 - 10/1950)"]
        CH3["Ch3: Phục Kích Sương Mù Đường Số 4 | Bảo (Trinh sát/Bắn tỉa) + Tùng 23t"]
        CH4["Ch4: Tập Kích Đêm Cứ Điểm Đông Khê | Hòa (Bộc phá ống 6.0s) + Tùng 23t"]
        CH3 --> CH4
    end

    subgraph T3["Mặt Trận III: Mở Màn Điện Biên Phủ (11/1953 - 03/1954)"]
        CH5["Ch5: Chặn Dù Mường Thanh (11/1953) | Bảo (Trinh sát · Prone Crawl cỏ tranh)"]
        CH6["Ch6: Kéo Pháo Bằng Tay & Đồi Him Lam | Sơn (Hồi A 105mm) -> Khải (Hồi B Béatrice)"]
        CH7["Ch7: Đột Phá Sườn Đồi Độc Lập | Khải · Mưa gió mùa & chặn tăng M24 Chaffee"]
        CH8["Ch8: Bầu Trời Rực Lửa - Pháo Cao Xạ 37mm | Sơn (Khẩu đội M1939 61-K)"]
        CH5 --> CH6 --> CH7 --> CH8
    end

    subgraph T4["Mặt Trận IV: Vây Lấn & Toàn Thắng (04 - 05/1954)"]
        CH9["Ch9: Vây Lấn Đào Hào & Bắn Tỉa Nậm Rốm | Bảo (Mosin PU 3.5x · Tranh dù đêm)"]
        CH10["Ch10: Yểm Trợ Hỏa Lực Đồi C1 & E1 | Khải · Giằng co 15m · Lô cốt vỡ Chaos"]
        CH11["Ch11: Đồi A1 (Eliane 2) - 960 kg TNT | Hòa (Hầm 49m Prelude) + Khải (YEAR-1 HERO SLICE)"]
        CH12["Ch12: Bình Minh Hầm Chỉ Huy Mường Thanh | Khải · Toàn thắng 07/05/1954"]
        CH9 --> CH10 --> CH11 --> CH12
    end

    CH2 --> CH3
    CH4 --> CH5
    CH8 --> CH9
```

### 1.2. Hệ 04 Nhân Vật Chính Gốc & Tiểu Đội Xuyên Suốt 1946–1954 (100% Canonical Continuity)

Để loại bỏ hoàn toàn mô-típ phi thực tế "một siêu nhân đánh mọi binh chủng suốt 8 năm", bảo đảm sự đa dạng lối chơi chiến thuật (CQB đô thị/hào · Trinh sát/Bắn tỉa · Công binh/Bộc phá · Pháo binh/Cao xạ 37mm) và tuân thủ **100% IP gốc của MythForge Interactive**, toàn bộ 12 Chương xoay quanh đúng **04 nhân vật chính điều khiển được (`PROTAG-01` – `PROTAG-04`)** kết nối chặt chẽ với **Tổ Xung Kích Số 3** (đã khóa trong [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md) và [four-protagonists-1946-1954.md](file:///d:/projects/game/design/narrative/four-protagonists-1946-1954.md)):

#### A. Bốn Nhân Vật Chính Điều Khiển Được (4 Playable Perspectives)

| Mã Nhân Vật | Họ tên nguyên bản | Tuổi (`1946 → 1950 → 1954`) & Quê quán | Binh chủng & Bản sắc Lối chơi Bodycam | Các chương đảm nhiệm POV (1:1 Lock) |
| :--- | :--- | :--- | :--- | :--- |
| **`PROTAG-01`** / **`ALLY-00`** | **Trần Minh Khải** | `14–15` → `18` → **`22`** *(Nam Định · thợ phụ nhà máy sợi lên Hà Nội học nghề)* | **Chiến sĩ Xung kích (Assault Infantry / CQB & Trench Pointman):** Đục tường nhà ống Hà Nội 1946, đánh chiếm lô cốt & chiến hào cự ly gần Điện Biên Phủ 1954 cùng *Tổ Xung Kích Số 3*. | **`Ch1` (Hồi 1–2 Hà Nội CQB)**, **`Ch2` (Phố Cổ)**, **`Ch6` (Hồi B — Đồi Him Lam)**, **`Ch7` (Đồi Độc Lập)**, **`Ch10` (Đồi C1 & E1)**, **`Ch11` (Year-1 Hero Vertical Slice — Đồi A1)**, **`Ch12` (Hầm Chỉ Huy Mường Thanh)**. |
| **`PROTAG-02`** | **Lê Quốc Bảo** | `19` → `23` → **`27`** *(Cao Bằng – Lạng Sơn · con thợ rừng & trắc đạc đường mòn)* | **Trinh sát – Bắn tỉa (Recon & Sniper Scout):** Ẩn mình trong sương núi & cỏ tranh (`360° Prone Crawl`), đọc gió/độ rơi đạn Zero-HUD qua khói/mưa, đấu bắn tỉa `120–260 m` (`WPN_MosinM9130_PU 3.5×`), vẽ bản đồ lỗ châu mai. | **`Ch3` (Đường Số 4 — Phục kích đá vôi)**, **`Ch5` (Chặn Dù Mường Thanh 11/1953)**, **`Ch9` (Vây Lấn Đào Hào & Đấu Bắn Tỉa Sông Nậm Rốm 04–05/1954)**. |
| **`PROTAG-03`** / **`SAP-01`** | **Nguyễn Văn Hòa** | `21` → `25` → **`29`** *(Hải Phòng / Quảng Ninh · thợ mìn mỏ đá & thợ rèn xe lửa Gia Lâm)* | **Chiến sĩ Công binh – Cảm tử (Combat Sapper / Pioneer):** Cận chiến chống thiết giáp bằng **`WPN_BomBaCang`** (1946), đánh **`WPN_BangaloreTorpedo`** phá rào thép gai (1950), và đào đường hầm ngầm `49 m` đặt **`960 kg TNT`** dưới lòng Đồi A1 (1954). | **`Ch1` (Hồi 3 — Cao trào Bom ba càng Hà Nội 1946)**, **`Ch4` (Đông Khê 09/1950 — Bộc phá ống cùng Phạm Đình Tùng 23t)**, **`Ch11` (Post-Grant Prelude — Đường hầm ngầm 49 m / 960 kg TNT, hội ngộ Khải lúc `20:25` tại `A1_SapTunnel_Frame`)**. |
| **`PROTAG-04`** | **Võ Thành Sơn** | `18` → `22` → **`26`** *(Thanh Hóa · thợ chèo đò sông Mã & kéo xe bò thồ)* | **Chiến sĩ Pháo binh – Cao xạ 37mm (Artillery Haul & 37mm AA Crew):** Kéo lựu pháo `105mm` bằng sức người qua dốc bùn `45°` & chèn bánh pháo (`True-FP IK`), vận hành khẩu đội **`WPN_AA37mm_M1939`** (61-K, Đoàn Cao xạ 367) ngắm vòng sắt cơ khí Zero-HUD. | **`Ch6` (Hồi A — Kéo Pháo Vào, Kéo Pháo Ra 01–02/1954)**, **`Ch8` (Bầu Trời Rực Lửa — Pháo Cao Xạ 37mm M1939)**. |

#### B. Đồng Đội Chủ Chốt Trong Tổ Xung Kích Số 3 (AI Squad Continuity — Khớp Tuyệt Đối Niên Đại)

| Mã Nhân Vật | Họ tên nguyên bản | Tuổi (`1946 → 1950 → 1954`) & Quê quán | Vai trò & Tuyến xuất hiện chuẩn lịch sử (Zero Anachronism) |
| :--- | :--- | :--- | :--- |
| **`ALLY-01`** | **Phạm Đình Tùng** | `19` → `23` → **`27`** *(Thái Bình)* | **Tiểu đội trưởng mũi nhọn:** Cựu binh Chiến dịch Biên Giới 1950 — phối hợp đánh phục kích với **Lê Quốc Bảo** tại Đường Số 4 (`Ch3`), sát cánh đột phá cứ điểm Đông Khê cùng **Nguyễn Văn Hòa** (`Ch4`, khi Tùng `23 tuổi`), sau đó chỉ huy *Tổ Xung Kích Số 3* (`Khải`, `Lợi`, `Tiến`) xuyên suốt `Ch6 (Hồi B)`, `Ch7`, `Ch10`, `Ch11`, `Ch12`. |
| **`ALLY-02`** | **Bùi Xuân Lợi** | `12` → `16` → **`20`** *(Thanh Hóa)* | **Công binh *thủ pháo* của Tổ Xung Kích Số 3:** Được các cựu binh công binh trung đoàn của **Nguyễn Văn Hòa** huấn luyện đánh bộc phá/lô cốt trước chiến dịch Điện Biên Phủ; **KHÔNG xuất hiện ở Đông Khê 1950** *(do năm 1950 Lợi mới 16 tuổi)*; đồng hành chính thức trong `Ch6 (Hồi B)`, `Ch7`, `Ch10`, `Ch11`, `Ch12`. |
| **`ALLY-03`** | **Đoàn Ngọc Tiến** | `16` → `20` → **`24`** *(Nghệ An)* | **Xạ thủ hỏa lực yểm trợ:** Đại diện nguồn nhân lực Khu 4 cùng `CIV-01` (*Dân công hỏa tuyến*) và **Võ Thành Sơn**; đồng hành giữ cánh và kỷ luật đường đạn trong `Ch6 (Hồi B)`, `Ch7`, `Ch10`, `Ch11`, `Ch12`. |

### 1.3. Bảng Tổng Hợp Nhanh 12 Chương Toàn Chiến Dịch

| Chương | Mặt trận & Mốc thời gian | Tên Chương (VI / EN) | POV Chính | Thời lượng | Điểm nhấn Quang học Bodycam (`EV100`) | Cơ chế & Khí tài Đặc trưng UE5.5 | Phân tầng Lộ trình |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ch1** | I · `19–20/12/1946` | **Chiến Lũy Thủ Đô & Bắc Bộ Phủ** *(Capital Barricades & Colonial HQ Defense)* | **Khải** *(Hồi 1–2)* → **Hòa** *(Hồi 3)* | `12–15 phút` *(PoC: `4–5 phút`)* | Đêm 19/12 tắt điện (`20:03`) → Rạng sáng mù ẩm 20/12: Nội thất đóng chớp **`EV -2.0`** ↔ Đại lộ ướt **`EV +4.0`** + than chiến lũy **`2200K`** | Đục tường **`14 cm`** (`ColonialPlasterBrick_1946`) · **`WPN_BomBaCang`** diệt thiết giáp **M8 Greyhound / M3 Half-Track / M5A1 Stuart** | **Year-1 CQB PoC (`76 m × 56 m`)** → Phase 2 Full |
| **Ch2** | I · `01–02/1947` | **60 Ngày Đêm — Đục Tường Thông Nhà** *(60 Days House-to-House Wall-Breaching)* | **Trần Minh Khải** (`PROTAG-01`) | `15–18 phút` | Nhà ống phố cổ tối mù bụi vôi (`EV -2.0`) ↔ Giếng trời & khe cửa chớp nắng đông (`EV +3.5`) | **Chaos Physics Wall-Breaching** (*đục tường thông nhà* `14 cm`, thông thủy `125 cm`) · Dội âm gạch hẹp · Rút qua sông Hồng | Phase 2 (Early Access) |
| **Ch3** | II · `1949 – 10/1950` | **Phục Kích Sương Mù Đường Số 4** *(Highway 4 Misty Ambush — Bông Lau / Cốc Xá)* | **Lê Quốc Bảo** (`PROTAG-02`) | `14–16 phút` | Sương mù núi đá vôi lạnh (`EV +2.0`) → Chớp lửa đoàn xe tải cháy xuyên sương (`EV +4.2`) | Bắn góc chúc cao (`> 30°`) bằng `WPN_MAS36` · Đọc gió/sương Zero-HUD · Phối hợp mũi xung kích **Phạm Đình Tùng (`23t`)** | Phase 3 |
| **Ch4** | II · `16–18/09/1950` | **Tập Kích Đêm Cứ Điểm Đông Khê** *(Dong Khe Frontier Outpost Night Assault)* | **Nguyễn Văn Hòa** (`PROTAG-03`) | `15–18 phút` | Đêm mưa rừng biên giới (`EV -2.0`) ↔ Đèn pha & pháo sáng quét tường đá (`EV +3.2`) | **`WPN_BangaloreTorpedo`** (*bộc phá ống*, kíp **`6.0s`**) phá 3 lớp kẽm gai cùng **Phạm Đình Tùng (`23t`)** · Công đồn đá thuộc địa | Phase 3 |
| **Ch5** | III · `20/11/1953` | **Chặn Dù Mường Thanh** *(Muong Thanh Paratroop Drop Counter-Recon)* | **Lê Quốc Bảo** (`PROTAG-02`) | `12–15 phút` | Nắng trưa thung lũng rực sáng (`EV +5.2`) → Bóng dù C-47 rợp trời che sáng (`EV +1.8`) | **360° Prone Crawl** ẩn mình trong cỏ tranh cao · Trinh sát cắt đội hình thu gom hòm dù, vẽ bản đồ bố phòng | Phase 3 |
| **Ch6** | III · `01 – 13/03/1954` | **Kéo Pháo Bằng Tay & Đồi Him Lam** *(Hauling Artillery by Hand & Him Lam Assault)* | **Sơn** *(Hồi A)* → **Khải** *(Hồi B)* | `18–20 phút` | Dốc rừng đêm bùn lầy (`EV -1.8`) → Bão pháo 105mm mở màn Him Lam (`EV +3.8`) | **Hồi A (`Sơn`):** Kéo dây chão & chèn bánh pháo `105mm` `2.4 tấn` (`True-FP IK`) · **Hồi B (`Khải`):** Xung phong Him Lam (*Béatrice*) | Phase 3 |
| **Ch7** | III · `14–15/03/1954` | **Đột Phá Sườn Đồi Độc Lập** *(Doc Lap Ridge Breach — Gabrielle)* | **Trần Minh Khải** (`PROTAG-01`) | `15–18 phút` | Đêm mưa dông gió mùa (`EV -1.6`) → Sương sớm xe tăng **M24 Chaffee** phản kích (`EV +3.6`) | Né pháo tăng `75mm` phá bao cát (**Chaos Sandbag Slump**) · Bóc bộ binh hộ tống tăng M24 (chuẩn lịch sử 1954) | Phase 3 |
| **Ch8** | III · `03–04/1954` | **Bầu Trời Rực Lửa — Pháo Cao Xạ 37mm** *(Scorched Sky — 37mm Anti-Aircraft Battery)* | **Võ Thành Sơn** (`PROTAG-04`) | `12–15 phút` | Công sự đất tối (`EV -1.0`) → Chói bầu trời nắng gắt khi nâng nòng (`EV +5.5`) | **`WPN_AA37mm_M1939`** Chest-Cam AA (tay quay quán tính, vòng sắt cơ khí, kẹp 5 viên, giẻ ướt làm mát nòng, xuống hố tránh phản pháo) | Phase 3 |
| **Ch9** | IV · `04 – 05/05/1954` | **Vây Lấn Đào Hào & Bắn Tỉa Sông Nậm Rốm** *(Nam Rom River Encirclement & Sniper Duel)* | **Lê Quốc Bảo** (`PROTAG-02`) | `14–16 phút` | Đêm bãi phẳng sân bay (`EV -1.8`) ↔ Pháo sáng lơ lửng tầm thấp (`EV +2.8`) & sương sớm (`EV +3.5`) | Vây lấn đào hào đêm + tranh dù vùng trắng · **Đấu bắn tỉa `120–260 m`** bằng **`WPN_MosinM9130_PU` (`3.5×`)** · Vẽ lỗ châu mai tây Đồi A1 | Phase 4 (1.0 Gold) |
| **Ch10** | IV · `04/1954` | **Yểm Trợ Hỏa Lực Đồi C1 & E1** *(Eastern Hills C1 / E1 Fire Support)* | **Trần Minh Khải** (`PROTAG-01`) | `14–16 phút` | Đỉnh đồi cháy xém khói đặc (`EV +1.5`) ↔ Hầm kèo gỗ sâu (`EV -2.0`) | Giằng co cự ly `15 m` · Công sự bao cát/gỗ bào mòn & sụt chiều cao theo **Chaos Destruction** | Phase 4 (1.0 Gold) |
| **Ch11** | IV · `06–07/05/1954` | **Đồi A1 (*Eliane 2*) — Khối Bộc Phá 960 kg TNT** *(Hill A1 960 kg Detonation)* | **Hòa** *(Hầm 49m Prelude)* + **Khải** *(Hero Slice)* | **`10–15 phút`** *(Year-1 Slice)* | Hào đêm (`-1.5`) → Lô cốt (`-2.0`) → Bộc phá (`+4.5`) → **Bình minh (`+5.0`)** | **Year-1 Locked UE5.5 Bodycam** · 4 vũ khí khóa (`weapons-1954-hill-a1.json`) · Hầm ngầm `49 m` & Bộc phá `960 kg TNT` + `Tinnitus` | **YEAR-1 HERO VERTICAL SLICE (LOCKED)** |
| **Ch12** | IV · `07/05/1954` | **Bình Minh Hầm Chỉ Huy Mường Thanh** *(Muong Thanh Command Bunker Dawn Victory)* | **Trần Minh Khải** (`PROTAG-01`) | `12–15 phút` | Hầm tối cuối tuyến (`EV -1.8`) → Lòng chảo nắng sáng mây tan (`EV +5.2`) | Đánh vượt **Cầu Mường Thanh** & ghi sắt sân bay · Kỷ luật ngừng bắn trước cờ trắng · Cắm cờ nóc **Hầm Đờ Cát** (Zero cutscene) | Phase 2 (Early Access Finale) |

---

## 2. Đặc Tả Chi Tiết 4 Mặt Trận & 12 Chương Lịch Sử

> **Kỷ luật thiết kế xuyên suốt 12 Chương:**
> 1. **100% Continuous First-Person (`TFPP`):** Tuyệt đối không cắt cảnh tách khỏi góc máy người chơi; mọi tương tác đặc thù (*Bom ba càng*, *đục tường 14 cm*, *kéo pháo & chèn bánh 105mm*, *quay tay pháo 37mm*, *đào hầm 49 m*, *nằm né bộc phá 960 kg*, *cắm cờ Mường Thanh*) đều vận hành bằng đôi tay `True-FP Full-Body IK` thật của nhân vật.
> 2. **Tối thiểu `>= 2` giải pháp chiến thuật cho mỗi vùng hỏa lực (*Killzone*):** Áp chế + bọc sườn, xuyên tường/đục tường (`14 cm` gạch vôi Hà Nội / `<= 25 cm` gỗ lô cốt), hoặc đánh mù quang học bằng khói/thủ pháo.
> 3. **Hiệu chuẩn khoảng hở nòng súng (`Muzzle Clearance`):** Mọi vật cản thấp (`low_cover`) ở cả 12 chương giữ chặt biên độ **`105–115 cm`** (Hà Nội 1946 PoC khóa chuẩn **`108–112 cm`**, `gap = 0.0 cm`) so với `Bodycam Harness 142 cm` và `Standing Muzzle 132 cm`; cửa/lỗ đục rộng **`>= 115 cm`** (xây dựng `120–125 cm`), giao thông hào rộng **`>= 135 cm`**, cầu thang bậc cao **`<= 40 cm`** (xây dựng `35 cm`).
> 4. **Mạch Nhân Văn *Toàn Dân Kháng Chiến* (People's Resistance Thread):** Đan cài xuyên suốt 4 nhân vật là hình ảnh dân Hà Nội góp tủ chè/phản gỗ dựng chiến lũy 1946, 261.000 *dân công hỏa tuyến* & 21.000 *xe đạp thồ* chở `200–350 kg`, *nắm cơm vắt muối vừng* truyền tay trong đêm, *dải vải trắng đánh đêm* Zero-HUD IFF, và cái kết *Earned Quietude* tĩnh lặng, không kịch hóa.

---

### MẶT TRẬN I: HÀ NỘI — TOÀN QUỐC KHÁNG CHIẾN (`12/1946 – 02/1947`)

**Bản sắc thị giác & Âm học:** Mùa đông Bắc Bộ lạnh ẩm, mưa bụi làm mặt đá lát đại lộ phản chiếu ánh bầu trời xám bạc; tường vôi vàng kiến trúc Pháp thuộc bong tróc ẩm mốc (`#B5945B`), cửa chớp gỗ xanh lá gãy đổ, toa tàu điện lật ngang xen lẫn tủ gỗ gia dụng bốc khói than hồng `2200K`. Độ dội âm tường gạch và trần cao (*brick & plaster slapback reverb*) cùng độ tương phản ánh sáng `6.0-stop` giữa nhà ống đóng cửa chớp (`EV -2.0`) và đại lộ rạng sáng mù ẩm (`EV +4.0`) khiến Mặt trận I trở thành sân khấu hoàn hảo cho quang học Bodycam CQB.

#### Chương 1: Chiến Lũy Thủ Đô & Bảo Vệ Bắc Bộ Phủ (*Capital Barricades & Colonial HQ Defense*) `[YEAR-1 CQB PROOF-OF-CONCEPT THEATER]`
- **POV & Mốc lịch sử:** Chuyển giao liền mạch giữa **Trần Minh Khải (`PROTAG-01`, 14–15 tuổi — Tự vệ học sinh – công nhân Liên khu I)** ở Hồi 1–2 và **Nguyễn Văn Hòa (`PROTAG-03`, 21 tuổi — Đội Cảm tử Liên khu I)** ở Hồi 3 Cao trào chống thiết giáp. Bối cảnh khởi phát từ khoảnh khắc **`20:03` đêm `19/12/1946`** (Nhà máy điện Yên Phụ tắt đèn toàn thành phố, pháo đài Láng nổ phát súng mở màn) chuyển pha xuyên đêm sang **rạng sáng mù ẩm `20/12/1946`** quanh khu vực đại lộ thuộc địa rộng `14 m`, toa tàu điện lật ngang, dãy nhà ống 2 tầng Phố Cổ và mặt tiền công sở thuộc địa (cảm hứng lịch sử Bắc Bộ Phủ / Hàng Đào).
- **Đồng bộ Quang học Chuyển pha (Đêm 19/12 → Rạng sáng 20/12):**
  - Khoảnh khắc mở màn `20:03` đêm 19/12: thành phố chìm vào bóng tối mất điện, ánh đèn dầu leo lét (`2200K–2400K`) và lửa chiến lũy cháy hắt bóng dài trên tường vôi vàng.
  - Pha giao chiến chính rạng sáng mù ẩm `20/12/1946` (khớp 1:1 [02-hanoi-1946-cqb-layout.md](file:///d:/projects/game/design/levels/02-hanoi-1946-cqb-layout.md) & [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json)): Nội thất nhà ống tầng 1 đóng kín cửa chớp & cầu thang gỗ tối đen (**`EV -2.0`**, `2200K–2400K`), ban công tầng 2 hé cửa chớp (**`EV -1.5`**, `3200K`), Ngõ Phục Kích hẹp `2.4 m` (**`EV -0.8`**, `4800K`) đối lập trực diện với **Đại lộ thuộc địa `14 m` ướt mưa rạng sáng (`EV +4.0`, `5600K`)** rực ánh than hồng **`2200K`** từ chiến lũy gỗ/tàu điện đang âm ỉ cháy.
- **Nhịp độ 3 Hồi liền mạch (Micro-Sandbox 3 Làn Phi Tuyến):**
  1. *Hồi 1 (`Khải`) — Tắt đèn `20:03` & Giữ chiến lũy tàu điện:* Khải (mặc *áo trấn thủ* chần bông chàm sẫm, đội *mũ ca-lô*) cùng bà con dựng chiến lũy bằng tủ chè, phản gỗ gia dụng (`BarricadeTimberFurniture`, cao chuẩn `108–112 cm`), toa tàu điện lật và bao cát ướt. Đèn thành phố phụt tắt, pháo đài Láng dội rung cửa kính; đến rạng sáng mù ẩm 20/12, mũi thám báo Pháp CEFEO cùng xạ thủ `WPN_MAS36` trên ban công tầng 2 dãy Nam (`SH2`) tràn tới.
  2. *Hồi 2 (`Khải`) — Đục tường nhà ống & CQB đa tầng:* Đại lộ `14 m` bị hỏa lực đại liên khóa chặt. Khải cùng tổ Tự vệ tiến vào dãy nhà ống 2 tầng (`NH1 → NH4` hoặc `SH1 → SH2`), dùng lượng nổ/thủ pháo phá các **bức tường ngăn gạch vôi dày `14 cm` (`ColonialPlasterBrick_1946`, `ChaosBreachable = true`, thông thủy `125 cm`)** — vừa cho phép đạn súng trường `7.5×54mm` bắn xuyên (`<= 16 cm`) vừa mở đường bọc sườn trên cả tầng 1 lẫn tầng 2 (nơi ban công từng nhà đều có tường xây ngăn cách độc lập, buộc phải đục tường thông sang nhau thay vì đi lậu ngoài ban công), đồng thời đón ánh chói `EV -2.0 ↔ +4.0` qua các nan cửa chớp gỗ xanh lá.
  3. *Hồi 3 (`Hòa`) — Cao trào `WPN_BomBaCang` chống thiết giáp Pháp 1946:* Một **xe thiết giáp trinh sát M8 Greyhound / xe bán xích M3 Half-Track (hoặc xe tăng hạng nhẹ M5A1 Stuart)** của CEFEO *(chuẩn sử liệu tháng 12/1946 — tuyệt đối KHÔNG dùng M24 Chaffee ở năm 1946!)* tiến dọc đại lộ `14 m`, ghìm chặt chiến lũy bằng súng máy đồng trục (`±40°`). Không có QTE kiểu arcade: sau khi Khải và tổ Tự vệ áp chế từ ban công `NH4` để kéo tháp pháo quay lệch, góc nhìn chuyển liền sang **Nguyễn Văn Hòa (`PROTAG-03`)** ôm cây **`WPN_BomBaCang`** (*Lunge Mine* cán gỗ `150 cm`, đầu nổ lõm xuyên `15.0 cm RHA`) trong **Ngõ Phục Kích rộng `2.4 m` (`EV -0.8`)**, hô `LOC_VI_HN46_03` (*"Yểm trợ! Tôi ôm ba càng lên!"*), lao vọt qua bờ chắn miệng ngõ `110 cm` vào luồng lóa `EV +4.0` và **tự tay húc thẳng khối nổ lõm vào hông xe thiết giáp** bằng `True-FP IK` — sóng xung kích hất ngã camera, kích hoạt `Tinnitus` và bụi gạch vôi phủ trắng thấu kính!
- **Vũ khí & Nhận diện Zero-HUD:** Khởi đầu **`WPN_StenMkII`** (băng ngang đặc trưng 1946), **`WPN_MAS36`** thu được, súng lục **`WPN_RubyPistol`**, **`WPN_OF37_ThuPhao`**, và **`WPN_BomBaCang`** cao trào. Nhận diện địch-ta `< 250 ms` qua *áo trấn thủ tối màu + mũ ca-lô* vs. *mũ sắt tròn M1 / Modèle 26 bóng ẩm + quân phục kaki thuộc địa Pháp*.
- **Vai trò trong Năm 1:** Toàn bộ khối phố thuộc địa gọn mật độ cao **`76 m × 56 m` (`7,600 cm × 5,600 cm`, nằm gọn dưới trần `140 m × 90 m`)** trong [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) đóng vai trò **Year-1 CQB Proof-of-Concept Micro-Theater** (xem Mục 5) chứng minh năng lực xử lý nội thất đô thị, `ChaosBreachable 14 cm` và tương phản `EV -2.0 ↔ +4.0` trên cùng lõi UE5.5 mà không phá vỡ lịch 12 tháng của Đồi A1.

#### Chương 2: 60 Ngày Đêm — Đục Tường Thông Nhà (*60 Days House-to-House Wall-Breaching*)
- **POV & Mốc lịch sử:** **Trần Minh Khải (`PROTAG-01`)**, tháng `01–02/1947`, sâu trong các dãy nhà ống Liên khu I (Phố Cổ Hà Nội) khi quân Pháp phong tỏa toàn bộ mặt đường chính bằng hỏa lực trung liên **`WPN_FM2429_LMG`** và xe cơ giới (`M8 Greyhound / M3 Half-Track`).
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Cơ chế chủ đạo — Chaos Physics Wall-Breaching (*Đục tường thông nhà* `14 cm`):** Mặt phố là vùng chết không thể băng qua. Khải cùng tổ Tự vệ sử dụng búa tạ, xà beng hoặc lượng nổ nhỏ phá thủng các bức tường gạch vôi mềm dày **`14 cm`** (`ColonialPlasterBrick_1946`, thông thủy `125 cm`) — `Chaos Geometry Collection` vỡ từng mảng gạch thật, tung đám mây bụi vôi Niagara cản tầm nhìn và cập nhật tức thì đồ thị âm học **Steam Audio** lẫn **Recast NavMesh AI** trong `0.15s`.
  - **CQB đa cao độ & Âm thanh cảnh giới:** Nhà ống liên thông 2 tầng mái ngói, sân giếng trời tạo hốc sáng `EV +3.5` giữa gian phòng tối `EV -2.0`, cầu thang gỗ cọt kẹt kích hoạt **AI Hearing Perception** nếu bước chạy vội vàng; kết hợp tương tác dân sự đưa cụ già xuống hầm gạch (`LOC_VI_HN46_05`) và nhận *nắm cơm vắt* chuyền qua lỗ tường đục.
  - **Cao trào rút quân bí mật (`02/1947`):** Đánh chặn mũi truy quét Lê dương trong đêm sương dày để giữ hành lang thoát cho đồng bào và Trung đoàn Thủ đô vượt bãi cát sông Hồng — khép lại Mặt trận I bằng khoảnh khắc Khải ngoái nhìn bóng mái ngói Phố Cổ mờ dần trong sương mùa đông.

---

### MẶT TRẬN II: VÙNG CAO BIÊN GIỚI — ĐƯỜNG SỐ 4 & ĐÔNG KHÊ (`1949 – 10/1950`)

**Bản sắc thị giác & Âm học:** Rừng núi đá vôi Đông Bắc hùng vĩ, độ ẩm cao, sương mù dày đặc trôi sát mặt đất, đèo dốc quanh co và tường đá thuộc địa phủ rêu xanh. Âm thanh súng trường `7.5×54mm` / `7.62×54mmR` không còn dội gắt như trong phố cổ mà **vang dội nhiều nhịp qua hẻm núi đá vôi** (*canyon slapback & long exterior valley tail*).

#### Chương 3: Phục Kích Sương Mù Đường Số 4 (*Highway 4 Misty Ambush — Bông Lau / Cốc Xá*)
- **POV & Mốc lịch sử:** **Lê Quốc Bảo (`PROTAG-02`, 22–23 tuổi — Trinh sát bắn tỉa vùng núi Cao Bằng – Lạng Sơn)** phối hợp trực tiếp với mũi xung kích của **Phạm Đình Tùng (`ALLY-01`, 23 tuổi)**. Giai đoạn `1949 – 10/1950` dọc tuyến đường độc đạo đèo Bông Lau / hẻm đá vôi Cốc Xá trên Đường số 4 (*Route Coloniale 4*).
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Khai hỏa góc chúc sâu (`Vertical Plunging Fire`) & Đọc gió Zero-HUD:** Bảo cùng đồng đội trinh sát (`LOC_VI_HN46_09`: *"Gió tạt trái. Đợi sương loãng hẵng bóp."*) ẩn mình trong mỏm đá vôi và bụi trúc ướt cao hơn mặt đường `8–12 m`, dùng khẩu **`WPN_MAS36`** thu được tỉa hạ sĩ quan chỉ huy và trinh sát pháo binh Pháp ở cự ly `80–220 m` bằng thước ngắm sắt cơ khí, đọc hướng gió hoàn toàn qua làn sương và ngọn lau lay động.
  - **Xuyên phá vật liệu đoàn xe & Phối hợp với Tùng:** Sau hiệu lệnh của **Phạm Đình Tùng** (`LOC_VI_HN46_10`: *"Đoàn xe vào khe rồi! Khai hỏa!"*), đạn `7.5×54mm` xuyên thủng bạt xe và thành gỗ thùng tải GMC (`BarricadeTimberFurniture`), kích nổ thùng nhiên liệu làm bùng quầng lửa cam xé toạc lớp sương mù (`EV +2.0` → `+4.2`).
  - **Kỷ luật tái định vị (*Shoot-Crawl-Relocate*):** Cối địch và hỏa lực **`WPN_FM2429_LMG`** phản áp ngay khi thấy chớp đầu nòng (`LOC_FR_HN46_05`); Bảo bò luồn vách đá yểm trợ mũi Tùng thu chiến lợi phẩm **`WPN_M1Carbine`** rồi dẫn đường rút an toàn vào sương mù.

#### Chương 4: Tập Kích Đêm Cứ Điểm Đông Khê (*Dong Khe Frontier Outpost Night Assault*)
- **POV & Mốc lịch sử:** **Nguyễn Văn Hòa (`PROTAG-03`, 25 tuổi — Công binh đánh bộc phá)** sát cánh chiến đấu cùng **Phạm Đình Tùng (`ALLY-01`, 23 tuổi)** *(tuân thủ tuyệt đối niên đại lịch sử — không đưa `Bùi Xuân Lợi` mới 16 tuổi vào trận năm 1950!)*. Đêm `16 – 18/09/1950`, trận đánh mở màn Chiến dịch Biên Giới Thu-Đông 1950 công phá cứ điểm tường đá Đông Khê kiên cố.
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Bộc phá ống `WPN_BangaloreTorpedo` (*Bangalore Torpedo Breaching*, kíp `6.0s`):** Dưới làn đạn chéo **`WPN_FM2429_LMG`** từ tháp canh và đèn pha quét mù mắt (`EV -2.0` ↔ `+3.2`), Hòa đeo dải vải trắng đánh đêm (`LOC_VI_HN46_12`), dùng **360° Prone Crawl** trườn qua sườn đá bùn áp sát 3 lớp hàng rào kẽm gai dày đặc, đẩy ống bộc phá dài `150 cm` luồn dưới chân cọc, giật nụ xòe hô `LOC_VI_HN46_11` (*"Châm bộc phá ống rồi! Lùi mau!"*) rồi lăn nhanh vào hố đất trong đúng **`6.0 giây`** kíp cháy *(khớp 1:1 `FuseDefaultSec = 6.0` trong `weapons-full-campaign-1946-1954.json`, bảo đảm người chơi bò thoát sạch khỏi bán kính sát thương `5.5 m`)*. Vụ nổ `4.8 kg TNT` xé toang lối mở vật lý thực sự qua **Chaos Wire/Stake Fracture**.
  - **Bước ngoặt chính quy hóa trang bị:** Hòa mở cửa đột phá cho mũi xung kích của **Phạm Đình Tùng** tràn vào đánh chiếm nhà chỉ huy đá trung tâm — đánh dấu lần đầu tiên xuất hiện súng trường **`WPN_MosinM44`** bên cạnh **`WPN_MAT49`** và **`WPN_M1Carbine`** chiến lợi phẩm.

---

### MẶT TRẬN III: MỞ MÀN ĐIỆN BIÊN PHỦ (`11/1953 – 03/1954`)

**Bản sắc thị giác & Âm học:** Thung lũng lòng chảo Mường Thanh rộng lớn bao quanh bởi núi rừng Tây Bắc chập chùng. Từ ánh nắng hanh khô tháng 11/1953 chuyển dần sang những đêm kéo pháo lạnh buốt tháng 01–02/1954, rồi bão mưa phùn đất sét đỏ đặc trưng tháng 3/1954. Âm thanh lựu pháo 105mm, cao xạ 37mm và động cơ máy bay B-26 / F8F / C-47 gầm rú tạo nên trường âm đa tầng chưa từng có.

#### Chương 5: Chặn Dù Mường Thanh (*Muong Thanh Paratroop Drop Counter-Recon*)
- **POV & Mốc lịch sử:** **Lê Quốc Bảo (`PROTAG-02`, 26 tuổi — Tổ Trinh sát chủ lực Tây Bắc)** đang trinh sát địa hình quanh thung lũng Mường Thanh vào trưa ngày `20/11/1953`, đúng thời điểm quân Pháp mở màn Chiến dịch *Castor* nhảy dù chiếm đóng lòng chảo.
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Ánh sáng gắt giữa trưa & Bầu trời ngập dù:** Ngược hoàn toàn các màn đêm, Ch5 mở ra dưới ánh nắng chói vùng cao (`EV +5.2`) giữa đồng cỏ tranh cao ngang ngực và ruộng gặt dở. Hàng chục chiếc vận tải C-47 gầm rền trời thả kín tán dù trắng và rằn ri đổ bóng di động xuống mặt đất (`EV +5.2` ↔ `+1.8`) — không một HUD đánh dấu nào, Bảo quan sát hướng gió và điểm đáp thật của toán lính Dù Pháp (`tenue léopard`).
  - **Chiến thuật Trinh sát & 360° Prone Crawl:** Đối mặt lực lượng địch áp đảo, Bảo dùng **Prone Crawl (`32/38 cm`)** bò xuyên lùm cỏ tranh lay động vật lý, dùng **`WPN_MosinM44`** / **`WPN_MAS36`** tỉa cắt đội hình thu gom hòm đạn/vô tuyến, đánh nghi binh rồi rút lên triền núi mang bản phác thảo bố phòng đầu tiên của địch tại Mường Thanh về sở chỉ huy.

#### Chương 6: Kéo Pháo Bằng Tay & Đột Phá Đồi Him Lam (*Hauling Artillery by Hand & Him Lam Assault*)
- **POV 2 Hồi (Dual POV — Sự tương phản cảm xúc bậc nhất chiến dịch):** **Võ Thành Sơn (`PROTAG-04`, 26 tuổi)** ở Hồi A → chuyển tiếp sang **Trần Minh Khải (`PROTAG-01`, 22 tuổi)** cùng *Tổ Xung Kích Số 3* (`Phạm Đình Tùng`, `Bùi Xuân Lợi`, `Đoàn Ngọc Tiến`) ở Hồi B.
- **Nhịp độ 2 Hồi liền mạch:**
  - **Hồi A (`Sơn` · `01–02/1954` — *"Kéo Pháo Vào, Kéo Pháo Ra"* tại Dốc Chuối / Suối Ngựa):** Không có thanh QTE nhấp nháy! Giữa đêm mưa rừng lạnh buốt (`EV -1.8`), Sơn bám chặt sợi dây chão bện song cùng hàng chục đồng đội kéo khẩu lựu pháo `105mm M2A1` nặng `2.4 tấn` lên con dốc đất sét `35–45°` trơn trượt bên cạnh đoàn *dân công xe đạp thồ* lầm lũi vượt đèo. Khi pháo sáng địch bùng lên, toàn đội đứng bất động trong tán lá ngụy trang; khi đạn pháo cầm canh bắn đứt dây tời phụ (`LOC_VI_AA54_01`: *"Đứt dây phụ! Chèn gỗ — giữ pháo!"*), Sơn phải tự lao tới đập **chèn gỗ (`chèn bánh pháo`)** ghìm bánh thép bằng đôi tay `True-FP IK` giữa bùn văng đầy ống kính — và nếm trải sự bền bỉ phi thường của lệnh kéo pháo *ra* khi Bộ Chỉ huy chuyển phương châm sang *"Đánh chắc, tiến chắc"*.
  - **Hồi B (`Khải` · `13/03/1954` — Đêm Mở Màn Đồi Him Lam / *Béatrice*):** Chính những khẩu pháo 105mm ấy khai hỏa từ hầm pháo khoét sâu trong sườn núi, dội bão lửa (`EV +3.8`) mở màn chiến dịch. *Tổ Xung Kích Số 3* của **Trần Minh Khải**, **Phạm Đình Tùng**, **Bùi Xuân Lợi** và **Đoàn Ngọc Tiến** xuất kích từ hào tiếp cận, tận dụng khói pháo và **`WPN_OF37_ThuPhao`** dập tắt 3 mỏm lô cốt liên hoàn của tiểu đoàn Lê dương phòng ngự Him Lam.

#### Chương 7: Đột Phá Sườn Đồi Độc Lập (*Doc Lap Ridge Breach — Gabrielle*)
- **POV & Mốc lịch sử:** **Trần Minh Khải (`PROTAG-01`)** cùng *Tổ Xung Kích Số 3* (`Tùng`, `Lợi`, `Tiến`), đêm `14/03` đến sáng `15/03/1954`, tiến công cứ điểm án ngữ cửa ngõ phía Bắc — **Đồi Độc Lập (*Gabrielle*)**.
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Bão mưa gió mùa & Hào ngập bùn:** Mưa lớn trút xuống biến giao thông hào thành suối bùn đỏ (`NS_P54_MonsoonRain` tương tác giọt nước trượt trên Raw Lens). Lửa đạn sáng lòa trong mưa khiến `Auto-Exposure` dao động liên tục giữa đêm mưa (`EV -1.6`) và chớp đạn pháo.
  - **Chặn đợt phản kích có xe tăng hạng nhẹ M24 Chaffee *(chuẩn lịch sử 1954)*:** Rạng sáng `15/03` (`EV +3.6`), quân Pháp tung lực lượng cơ động kèm xe tăng hạng nhẹ **M24 Chaffee** (`LightTankArmor_M24`, giáp `19–38 mm RHA` chặn 100% đạn bộ binh nhỏ) tiến lên từ thung lũng mù sương. Khải cùng tiểu đội luồn hào né đạn pháo `75mm` phá vỡ bờ bao cát (**Chaos Sandbag Slump**), bắn hạ bộ binh hộ tống bám theo hông tăng để tổ hỏa lực DKZ/bazooka đồng đội bắn cháy xe dẫn đầu và bẻ gãy hoàn toàn cuộc phản kích.

#### Chương 8: Bầu Trời Rực Lửa — Pháo Cao Xạ 37mm (*Scorched Sky — 37mm Anti-Aircraft Battery*)
- **POV & Mốc lịch sử:** **Võ Thành Sơn (`PROTAG-04`, 26 tuổi — Pháo thủ Khẩu đội 2, Đoàn Cao xạ 367)**, tháng `03–04/1954` tại trận địa công sự đắp đất ven sườn đồi khống chế cầu hàng không tiếp tế Mường Thanh.
- **Thiết kế Bodycam Chest-Cam AA Gunnery trên `WPN_AA37mm_M1939` (Triệt tiêu hoàn toàn kiểu bắn máy bay Arcade):**
  - **Ngồi thật trên giá pháo (`TFPP Full-Body IK` + `EmplacedTurretMechanics`):** Không có tâm ngắm điện tử di chuyển tự do! Hai bàn tay Sơn nắm thật hai tay quay tầm (`-5°..+85°`) và hướng bằng thép có **quán tính cơ học thật (`HandwheelInertiaSec`)**; thấu kính gắn ngực rung bần bật sau mỗi phát `37×252mmSR` (`880 m/s`, `160 RPM` kỹ thuật) nảy về sau.
  - **Ngắm bằng vòng sắt cơ khí & Chói nắng bầu trời (`EV -1.0` → `EV +5.5`):** Không đánh dấu mục tiêu HUD! Sơn định vị máy bay cường kích **B-26 Invader**, **F8F Bearcat** và vận tải thả dù **C-47 / C-119** bằng **Steam Audio 3D Doppler** xuyên mây mù (`LOC_VI_AA54_02`, `LOC_VI_AA54_03`), đối mặt độ chói trắng `EV +5.5` khi nâng nòng đón mặt trời, và căn đón đầu mũi bằng **vòng ngắm sắt đồng tâm cơ khí** cùng vệt đạn vạch đường (*tracer*).
  - **Nạp kẹp 5 viên Diegetic, Làm mát nòng bằng giẻ ướt & Tránh phản pháo:** Mỗi loạt `37mm` (`182 dB`) kích hoạt **MetaSounds Chest-Mic Soft-Clipper (`-3 dBFS` tanh)** kèm vỏ đạn đồng nóng rơi lạch cạch xuống sàn hố pháo; đồng đội bên vai phải đập kẹp 5 viên (`LOC_VI_AA54_04`); bắn kéo dài làm nòng bốc hơi nóng buộc dùng **giẻ ướt hạ nhiệt (`LOC_VI_AA54_05`)**; và khi pháo 105mm Pháp bắn phản pháo (`LOC_VI_AA54_06`), Sơn phải rời ghế nhảy xuống hầm tránh (`195 cm`) rồi cầm **`WPN_MosinM44` / `WPN_PPSh41`** đẩy lùi mũi thám báo địch trước khi quay lại bắn hạ chiếc C-47 bay thấp!

---

### MẶT TRẬN IV: VÂY LẤN & TOÀN THẮNG ĐIỆN BIÊN PHỦ (`04 – 05/1954`)

**Bản sắc thị giác & Âm học:** Thung lũng Mường Thanh biến thành mạng nhện giao thông hào đất đỏ chằng chịt hàng trăm km trong mùa mưa đầu hạ. Đất đồi bị cày nát không còn một ngọn cỏ nguyên vẹn, dây thép gai bện lẫn mảnh dù trắng rách và xác gỗ cháy đen. Sự kiệt quệ thể xác, khan hiếm từng viên đạn và ý chí bền bỉ của cả hai phía đẩy nhịp độ căng thẳng lên đỉnh điểm lịch sử.

#### Chương 9: Vây Lấn Đào Hào & Đấu Bắn Tỉa Sông Nậm Rốm (*Nam Rom River Encirclement & Sniper Duel*)
- **POV & Mốc lịch sử:** **Lê Quốc Bảo (`PROTAG-02`, 27 tuổi — Trinh sát – Bắn tỉa)**, tháng `04` đến đêm `05/05/1954` trên chiến tuyến *"vây, lấn, tấn, phá, triệt, diệt"* cắt đôi sân bay Mường Thanh ven bờ sông Nậm Rốm.
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Vây lấn đào hào đêm & Tranh kiện dù vùng trắng:** Bảo yểm trợ mũi công binh đẩy bó rơm chống đạn (*con cúi*) lấn sát hàng rào sân bay dưới pháo sáng tầm thấp (`EV -1.8` ↔ `+2.8`), rồi dùng **360° Prone Crawl** bò xuyên hố bom ngập nước thu hồi kiện dù thuốc men & đạn dược rơi lạc giữa vùng trắng trước khi toán Lê dương áp sát.
  - **Đấu bắn tỉa thực chiến `120–260 m` với biến thể `WPN_MosinM9130_PU` (`3.5×`):** Sử dụng biến thể súng trường bắn tỉa **`WPN_MosinM9130_PU`** (`865 m/s`, kính ngắm quang học `3.5×` có hiệu ứng *Eye-Relief Vignette* & *Scope Shadow Parallax* theo Free-Aim — hoàn toàn không có thước đo gió/khoảng cách HUD!). Bảo đối đầu xạ thủ bắn tỉa Lê dương giữa làn sương sớm sông Nậm Rốm (`EV +3.5`), buộc phải di chuyển ngay trong `~1.8s` khi nghe cảnh báo phản bắn tỉa (`LOC_FR_HN46_06`: *"Je l'ai repéré dans la brume!"*).
  - **Cầu nối trực tiếp tới Đồi A1 (Đêm `05/05/1954`):** Kết thúc chương bằng cảnh Bảo nằm áp sát mép hố bom phía tây Đồi A1 dùng mẩu than chì vẽ chính xác sơ đồ các lỗ châu mai lô cốt cho Đại đoàn 316 và tiểu đội **Trần Minh Khải** chuẩn bị tổng công kích đêm `06/05`.

#### Chương 10: Yểm Trợ Hỏa Lực Đồi C1 & E1 (*Eastern Hills C1 / E1 Fire Support*)
- **POV & Mốc lịch sử:** **Trần Minh Khải (`PROTAG-01`)** cùng *Tổ Xung Kích Số 3* (`Tùng`, `Lợi`, `Tiến`), giữa đến cuối tháng `04/1954` trong cuộc giằng co khốc liệt trên dãy đồi phía Đông — **Đồi C1 (*Eliane 1*)** và **Đồi E1 (*Dominique 2*)**, nơi hai chiến tuyến có lúc chỉ cách nhau **`15 mét`** qua cột cờ đổ gãy trên đỉnh đồi.
- **Nhịp độ & Cơ chế Đột phá UE5.5:**
  - **Công sự bào mòn thời gian thực (*Chaos Destruction*):** Bờ bao cát và kèo gỗ chắn đạn trên mỏm C1 liên tục bị xé rách, chảy đất sét đỏ và sụt chiều cao sau mỗi loạt cối và tràng **`WPN_FM2429_LMG`** — chỗ nấp an toàn 30 giây trước có thể mất khả năng che đầu, buộc tiểu đội xoay chuyển vị trí liên tục.
  - **Đấu lựu đạn cự ly `10–15 m` & Chỉ điểm hỏa lực:** Nghe tiếng chốt lựu đạn và tiếng hô `"Grenade!"` xuyên vách đất (**Steam Audio Occlusion**), đẩy lùi đợt phản kích của lính Dù Pháp và giữ vững vị trí yểm trợ sườn cho kế hoạch đánh dứt điểm Đồi A1.

#### Chương 11: Đồi A1 (*Eliane 2*) — Khối Bộc Phá 960 kg TNT `[YEAR-1 HERO VERTICAL SLICE — LOCKED]`
- **POV & Mốc lịch sử:** `20:25` đêm `06/05` đến `~04:30` rạng sáng `07/05/1954` tại cứ điểm kiên cố nhất phía Đông — **Đồi A1 (*Eliane 2*)**.
  - **Bản Year-1 Hero Vertical Slice (KHÓA CỨNG 100% — `Trần Minh Khải` / `PROTAG-01`):** Trọn vẹn 4 Hồi `10–15 phút` của Khải cùng *Tổ Xung Kích Số 3* (`Phạm Đình Tùng`, `Bùi Xuân Lợi`, `Đoàn Ngọc Tiến`), bảo toàn tuyệt đối 100% hợp đồng đã vượt kiểm duyệt `CHECK_1..CHECK_7`!
  - **Bản Mở Rộng Toàn Chiến Dịch (Post-Grant Ch11 Prelude — `Nguyễn Văn Hòa` / `PROTAG-03` = Hill A1 `SAP-01`):** Chương tiền đề công binh tái hiện 16 đêm đào đường hầm ngầm dài **`49 m`** (`~90 × 110 cm`) dưới lòng đất sét đỏ Đồi A1 chỉ dưới ánh đèn dầu che chắn (`PROP_SHADED_TIN_LAMP`), lắng nghe tiếng giày đinh lính Dù Pháp dậm ngay trên đỉnh đầu qua lớp đất sét, đóng gói & đấu dây kíp **`960 kg TNT`**, rồi hội ngộ trực tiếp **Trần Minh Khải** tại cửa hầm `A1_SapTunnel_Frame` lúc `20:25` (`LOC_VI_P0_03`: *"Chín trăm sáu mươi cân... mười sáu đêm rồi. Đợi lệnh là châm."*) trước khi điểm hỏa địa chấn lúc `20:30`! *(Tách riêng cho bản Full Campaign sau Năm 1 — không sửa bất kỳ tệp JSON/Level nào của Year-1 Vertical Slice).*
- **Đồng bộ 100% Hợp Đồng Năm 1 Đã Kiểm Duyệt (`CHECK_1..CHECK_7` — Không thay đổi một thông số nào):**
  - **Dấu chân bản đồ khóa:** `13,500 cm × 8,500 cm` (`135 m × 85 m`), chênh cao `1,850 cm` theo [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json).
  - **Kho vũ khí khóa 4 món người chơi:** `WPN_MosinM44` (`7.62×54mmR`, `820 m/s`), `WPN_MAT49` (`9×19mm`, `390 m/s`), `WPN_PPSh41` (`7.62×25mm`, `488 m/s`, băng trống 71 viên), `WPN_OF37_ThuPhao` (kíp `3.5–4.5s`) + `WPN_MAS36` địch (`7.5×54mm`) theo [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json).
  - **Nhịp độ 4 Hồi tư liệu liên tục của Khải (`10–15 phút`):**
    1. *Hồi 1 — Hào Xuất Phát:* Mở màn nhân văn gặp *Dân công hỏa tuyến* (`CIV-01/02`) nhận *nắm cơm vắt muối vừng* & kẹp đạn Mosin, gặp **Nguyễn Văn Hòa (`SAP-01`)** tại cửa hầm 49 m (`00:46`), buộc dải vải trắng IFF lên tay Tiến, `Hold R` kiểm tra kẹp đạn Mosin đúng lúc pháo sáng đẩy `EV -1.5` → `+2.5`.
    2. *Hồi 2 — Lô Cốt Tiền Tiêu:* 2 hướng đánh chiến thuật (hố pháo + *thủ pháo* vs. hào nhánh + bắn xuyên gỗ `<= 25 cm`), **Bodycam Magic #1 (Dark Adaptation `0.6s`, `EV -2.0`)**, thu giữ chiến lợi phẩm `WPN_MAT49`.
    3. *Hồi 3 — Khối Bộc Phá 960 kg TNT:* Pháo cối địch dồn dập, 5 giây tự nấp sinh tử xuống hào `195 cm`, địa chấn ngầm từ khối 960 kg Hòa vừa điểm hỏa + cột đất đỏ `45 m` (`NS_P54_960kgDetonation`) + `snapshot:/Audio/Tinnitus` (`4.5s`), xung phong qua Gốc Cây Đa Cụt và nhận `WPN_PPSh41`.
    4. *Hồi 4 — Hầm Ngầm & Bình Minh 07/05:* Giao tranh tầm gần bằng ánh đèn bão và chớp đầu nòng trong Hầm Ngầm (`EV -2.0`) → **Bodycam Magic #2 (Lóa trắng bình minh `0.5s`, `EV +5.0`)** → đẩy lùi phản kích cuối trong sương sớm, lặng lẽ đứng cạnh Tùng, Lợi, Tiến nhìn đoàn *dân công* cáng thương leo lên sườn đông trong bình minh lạnh.

#### Chương 12: Bình Minh Hầm Chỉ Huy Mường Thanh (`07/05/1954`) (*Muong Thanh Command Bunker Dawn Victory*)
- **POV & Mốc lịch sử:** **Trần Minh Khải (`PROTAG-01`)** cùng *Tổ Xung Kích Số 3* (`Phạm Đình Tùng`, `Bùi Xuân Lợi`, `Đoàn Ngọc Tiến`), từ sáng đến `17:30` chiều `07/05/1954` — đợt tổng tiến công cuối cùng vượt sông Nậm Rốm tiến vào trung tâm tập đoàn cứ điểm Mường Thanh.
- **Nhịp độ 3 Hồi Kết Thúc Trọn Vẹn (*Earned Quietude*):**
  1. *Vượt Cầu Mường Thanh:* Từ dốc tây Đồi A1 tiến xuống bờ sông trong ánh nắng xuyên mây (`EV +5.2`), phối hợp cùng nhiều mũi bộ đội đánh vượt **Cầu sắt Mường Thanh** (khung giàn thép rách nát vì mảnh pháo tạo tiếng kim loại vang rền đặc trưng qua **Steam Audio** khi đạn lạc đập vào dầm sắt).
  2. *Băng qua Sân bay & Kỷ luật Ngừng Bắn (Trigger Discipline):* Bước trên những tấm ghi sắt sân bay cong vênh (*PSP planking*), xác xe tăng M24 cháy và những lá cờ trắng bằng vải dù bắt đầu nhô lên từ các công sự vỡ nát — nhấn mạnh **kỷ luật nhận diện & ngừng bắn** khi chỉ còn vài ổ đề kháng nhỏ quanh vành đai hầm chỉ huy, tuyệt đối không biến hồi kết thành màn xả súng vô cảm.
  3. *Nóc Hầm Chỉ Huy Đờ Cát (`17:30, 07/05/1954`):* Tiểu đội tiến vào cửa hầm thép uốn lượn phủ bao cát, tiếp nhận sự đầu hàng trong im lặng đầy sức nặng lịch sử, rồi bước lên nóc hầm. Đôi tay Khải lấm bùn đỡ cán cờ cùng Phạm Đình Tùng phất cao lá cờ **Quyết Chiến Quyết Thắng** giữa bầu trời Điện Biên xanh ngắt sau cơn mưa. Không nhạc giao hưởng phô trương — chỉ còn tiếng gió lộng qua thung lũng, tiếng vải cờ phần phật vào micro đeo ngực, và nhịp thở nhẹ nhõm sau 9 năm dài.

---

## 3. Ma Trận Giải Pháp Kỹ Thuật: Khắc Phục Triệt Để Nhược Điểm Bắn Súng Tuyến Tính 2011 Bằng UE5.5 Bodycam

Bảng đối chiếu dưới đây quy định **tiêu chuẩn kỹ thuật bắt buộc** đảm bảo **Project: 54** vượt xa mọi hạn chế cố hữu của dòng game bắn súng lịch sử tuyến tính thế hệ 2011, đồng thời đạt chuẩn siêu thực tương đương *Bodycam* (Reissad Studio, Unreal Engine 5.5) với chi phí `$0.00`.

| # | Nhược điểm kinh điển của game bắn súng tuyến tính 2011 | Giải pháp Kỹ thuật UE5.5 Bodycam trong **Project: 54** | Hợp đồng / Chỉ số Kiểm duyệt Bắt buộc |
| :--- | :--- | :--- | :--- |
| **1** | **Tường vô hình & Hành lang tuyến tính cứng nhắc** *(Không phá được tường, ép đi duy nhất 1 đường ray)* | **Chaos Physics Wall-Breaching & Multi-Route Killzones:** Mọi ranh giới bản đồ dùng địa hình/đổ nát vật lý thật; tường ngăn nhà ống Hà Nội dày **`14 cm`** (`ColonialPlasterBrick_1946`, `ChaosBreachable = true`, thông thủy `125 cm`) vừa cho đạn súng trường `7.5×54mm`/`7.62×54mmR` bắn xuyên (`<= 16 cm`) vừa phá sập bằng `Chaos Geometry Collection` cập nhật **NavMesh** trong `0.15s`; ban công tầng 2 có tường ngăn độc lập từng nhà; mỗi vùng giao tranh có `>= 2` đường chiến thuật. | `>= 2 Tactical Solutions / Killzone`; `PenetrationPower` khớp 1:1 `penetration-matrix.json` (`Wood <= 25 cm`, `ColonialPlasterBrick_1946 <= 16 cm`, `BarricadeTimberFurniture <= 28 cm`, `WetMudSandbag >= 30 cm` chặn 100%). |
| **2** | **Nằm bắn cứng đơ không bò được (Immobile Prone)** *(Nằm xuống là bị khóa chết tại chỗ, không lách được hố pháo/cỏ tranh)* | **True-FP Full-Body IK + 360° Prone Crawl:** Loại bỏ hoàn toàn tay giả bay lơ lửng (`OwnerNoSee = false`); giải thuật 2-bone IK + phân bổ xoắn cột sống (`spine_01: 20%`, `spine_02: 35%`, `spine_03: 45%`) trong `TrueFirstPersonIK.h/.cpp` cho phép **bò tự do 360°** (`Prone Height 38–45 cm`, `Cam Z = 32 cm`) kèm giảm giật thực tế (`ProneMultiplier = 0.62–0.68`). | `TrueFirstPersonIK` 100% unit-tested trên GitHub Codespaces; `Prone Crawl` mượt không xuyên địa hình. |
| **3** | **AI Aimbot nhìn xuyên tường & "Bọt biển hút đạn" (Bullet Sponge)** *(AI bắn chuẩn như máy qua khói/bụi cỏ, đứng trơ trúng 5–6 viên mới chết)* | **UE5 StateTree + EQS Cover Scoring + Realistic Perception:** AI dùng hình nón thị giác & bán kính thính giác thực (`AIHearingRadiusM 65–135 m`, giảm mạnh khi bị tường đất/khói che), phối hợp **Fire-and-Maneuver** (áp chế & bọc sườn), biết **né lựu đạn (`AIScatterDetectRadiusCm = 600–900 cm`)**, bị ghìm đầu bởi **Suppression**, đồng đội giữ kỷ luật **Line-of-Fire Avoidance**; sát thương thực (`WPN_MosinM44` & `WPN_MAS36` 1 phát hạ gục thân trên `115 dmg`). | Tối đa `6–8 AI` hoạt động đồng thời / phân đoạn; `1,000-tick` headless AI simulation đạt `PASS`; zero wallhack. |
| **4** | **Hồi máu tự động (Arcade Health Regen) & HUD chằng chịt** *(Núp 5 giây tự đầy máu; tràn ngập crosshair, minimap, mũi tên lựu đạn, hitmarker, nametag)* | **Zero-HUD Diegetic Survival:** Xóa sổ 100% crosshair, minimap, nametag, hitmarker, thanh máu số. Kiểm tra đạn thật bằng mắt (`Hold R` nghiêng khóa nòng/băng đạn), cầm máu bằng **2 cuộn băng cá nhân (`Hold H 3.0s`)**, chấn thương thể hiện qua nhịp tim/nhịp thở/giảm bão hòa nhẹ; nhận diện địch-ta `< 250 ms` qua **mũ ca-lô / mũ cối bọc lưới + dải vải trắng đánh đêm vs. mũ sắt tròn M1/M51 bóng ẩm** và **khẩu lệnh tiếng Pháp 3D**. | `Zero-HUD` mặc định 100%; `Archival Stamp` mặc định **TẮT**; khẩu lệnh tiếng Pháp (`"Grenade!"`, `"Chargeur vide!"`, `"Je l'ai repéré dans la brume!"`) là telegraph chính. |
| **5** | **Ánh sáng phẳng nướng sẵn (Flat Pre-Baked Lighting) & Súng dán cứng tâm màn hình** *(Không gian giả nhựa, bắn từ giữa mắt gây lỗi head-glitching)* | **UE5.5 Lumen + Nanite + VSM & Optical Free-Aim Ballistics:** Chiếu sáng toàn cục động theo pháo sáng, than chiến lũy `2200K` & bình minh; **1954 Raw Lens** (`Brown-Conrady Fisheye`, `r^3 Radial CA`, `Sluggish Auto-Exposure EV -2.0..+5.5`, `Speed Up 1.8 / Down 0.9`); **Decoupled Free-Aim Deadzone** (`±11°×±8°` Hipfire → `±2.2–2.5°×±1.8–2.0°` ADS); **2nd-Order Spring-Damper Recoil** + `UPhysicsControlComponent` + **Chaos Ragdoll**; kính ngắm **`WPN_MosinM9130_PU` (`3.5×`)** mô phỏng *Eye-Relief Vignette & Scope Shadow Parallax*; đạn vật lý 100% sinh từ **`MuzzleSocket`**. | `SpawnFromCameraCenter = false`; $\zeta = c/(2\sqrt{k}) \in [0.60, 1.05]$; Post-Process `<= 1.2 ms` @ 1080p. |
| **6** | **Môi trường bất hoại & Khói/vỏ đạn giả 2D** *(Bắn vào bao cát hay gỗ chỉ hiện vết đen phẳng, không mảnh vỡ)* | **Chaos Destruction + Niagara GPU VFX + Pooled Decals:** Vật liệu vỡ theo vật lý thật (gỗ tách dăm, tủ gỗ chiến lũy vỡ nát, bao cát rách chảy đất sét đỏ và sụt chiều cao, tường gạch vôi `14 cm` bong mảng, bùn bắn lên thấu kính trong `<= 4.5 m`); khói thuốc súng cordite trôi thực bắt sáng Lumen (`NS_P54_MuzzleCordite`), vỏ đạn đồng nảy va chạm (`NS_P54_BrassCasing`). | `MaxActiveDecals = 96` (ring-buffered); `2K ORM-Packed` textures; `r.Streaming.PoolSize = 2200`. |
| **7** | **Âm thanh phẳng, tiếng súng mỏng & thiếu định hướng không gian** *(Tiếng nổ trong nhà ngoài trời như nhau, không nghe đoán được địch sau tường)* | **MetaSounds + FMOD Indie Free + Steam Audio Ray-Traced Acoustics:** Công thức **5 lớp tiếng súng** + **Steam Audio Occlusion/Reflection** xuyên tường đất/gạch + **Chest-Mic Soft-Clipper (`-3 dBFS` tanh)** khi áp suất `> 135 dB` + **Supersonic Bullet Snap (`<= 250 cm`)** + **Tinnitus** sau pháo kích/Bom ba càng/bộc phá 960 kg. | 100% công cụ `$0` (FMOD Indie Free + Steam Audio Apache 2.0 + UE5.5 MetaSounds + Sonniss GDC / Freesound CC0). |
| **8** | **Màn bắn Pháo Cao Xạ dạng Rail-Shooter Arcade** *(Tâm ngắm điện tử di tự do, bắn máy bay nổ như trò chơi điện tử)* | **Bodycam Chest-Cam `WPN_AA37mm_M1939` Gunnery (Ch8):** Ngồi thật trên giá pháo 61-K (`TFPP IK`), vận hành thông số **`EmplacedTurretMechanics`** (tay quay tầm `-5°..+85°` & hướng có quán tính thật, ngắm qua **vòng sắt đồng tâm cơ khí** trước bầu trời chói `EV +5.5`, nạp kẹp 5 viên cạnh vai, làm mát nòng bằng giẻ ướt, nhảy hầm tránh phản pháo và đánh bộ binh giữa hai đợt không kích). | Không crosshair điện tử; đồng bộ `CameraStabilityScale` chống rung say trên ghế pháo. |
| **9** | **Lỗi tự bắn vào tường chắn (Wall-Shoot / Head-Glitch)** *(Đứng sau bao cát góc nhìn bị lừa, đạn đập thẳng mặt đất)* | **Hiệu chuẩn Hình học Bodycam (`cm` Contract):** Camera gắn ngực trên (`Z = 142 cm`), nòng đứng (`132 cm`) cao hơn tuyệt đối mọi vật cản thấp (`108–112 cm` Hà Nội PoC / `105–115 cm` toàn chiến dịch); ADS nội suy lên trục mắt (`165 cm`); giao thông hào sâu `195 cm` luôn đi kèm **Bậc đứng bắn (`+45 cm`)**; súng tự thụt lại (`ObstructionPullbackCm`) khi dí sát tường; thông thủy cửa & lỗ đục `>= 115 cm`. | Kiểm duyệt tự động `CHECK_1` Muzzle-vs-Cover: **CẤM** vật cản `120–145 cm` không có bậc bắn; `gap = 0.0 cm`. |
| **10** | **Say chuyển động (Motion Sickness), ù tai chói & giật khung hình** *(Góc nhìn rung mạnh làm người chơi buồn nôn, tụt FPS gây chóng mặt)* | **5 Cài Đặt Bảo Vệ Người Chơi (P0 Mandatory Comfort Menu) + Frame-Pacing Lock:** Mở khóa ngay lần chạy đầu đủ 5 thanh trượt bảo vệ tiền đình & thính giác kết hợp **TSR mặc định + AMD FSR 3 / NVIDIA DLSS** giữ vững khung hình ổn định. | (1) `CameraStabilityMode (15%–100%)`, (2) `FisheyeDistortionStrength (0%–100%)`, (3) `FieldOfViewDeg (75°–110°)`, (4) `TinnitusSafeFilter (On/Off)`, (5) `DirectionalSubtitles (Off/VI/EN/VI+EN)` + **`60 FPS (<= 16.6 ms)` / `<= 6.0 GB VRAM` / `<= 1,500 Draw Calls`**. |

---

## 4. Lộ Trình Mở Rộng Kho Vũ Khí 12 Khí Tài Theo 4 Mặt Trận (Đồng Bộ 1:1 Với `weapons-full-campaign-1946-1954.json`)

Để bảo vệ tuyệt đối hợp đồng Năm 1 (`PlayerLockedWeaponCount = 4` trong [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json)), toàn bộ **12 `WeaponId` chính thức** trong [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json) (cùng biến thể kính ngắm bắn tỉa `WPN_MosinM9130_PU` trong khối `WPN_MosinM44`) được phân tầng khóa chặt — **tuyệt đối không chèn thêm vũ khí Mở rộng vào tệp JSON của Đồi A1 trong Năm 1**:

| Giai đoạn | Kho Vũ Khí Người Chơi (`WeaponId` Khớp 1:1 JSON) | Khí Tài Địch / Hỗ Trợ & Thiết Giáp Chuẩn Lịch Sử Theo Mặt Trận |
| :--- | :--- | :--- |
| **NĂM 1 — Khóa Cứng (`Ch11` Hero Slice · `T4_HILLA1_1954`)** | **Đúng 04 vũ khí khóa (`weapons-1954-hill-a1.json`):** `WPN_MosinM44` (`7.62×54mmR`), `WPN_MAT49` (`9×19mm`), `WPN_PPSh41` (`7.62×25mm`, 71 viên), `WPN_OF37_ThuPhao` (kíp `3.5–4.5s`) | `WPN_MAS36` *(AI địch — `vertical_slice_player_usable: false`)* + Khối bộc phá ngầm `960 kg TNT` *(sự kiện lịch sử)* |
| **NĂM 1 — `Ch1` Hà Nội 1946 PoC (`T1_HANOI_1946` · `76 m × 56 m`)** | Tái sử dụng lõi bắn/reload từ Năm 1 (khung súng trường + `WPN_OF37_ThuPhao`) + **Prototype tương tác `WPN_BomBaCang`** *(1 lần cao trào, không sửa tệp JSON Đồi A1)* | Thiết giáp Pháp **1946 chính xác lịch sử:** **M8 Greyhound / M3 Half-Track / M5A1 Stuart** (`13–38 mm RHA`, KHÔNG dùng M24 Chaffee) |
| **Phase 2 — Early Access (`Ch1` Full, `Ch2`, `Ch12`)** | Mở khóa đầy đủ 1st-person cho `WPN_MAS36` (`7.5×54mm`), `WPN_StenMkII` (`9×19mm`, băng ngang 1946), `WPN_RubyPistol` (`7.65×17mm`, súng lục phụ Tự vệ/Sĩ quan), `WPN_BomBaCang` (`HEAT_ShapedCharge`, xuyên `15.0 cm RHA`) + công cụ đục tường `14 cm` (`Ch2`) | Trung liên Pháp **`WPN_FM2429_LMG`** (`7.5×54mm`, băng trên 25 viên), xe thiết giáp **M8 Greyhound / M3 Half-Track / M5A1 Stuart** (`Ch1–Ch2`), xác tăng **M24 Chaffee** (`Ch12`) |
| **Phase 3 — Mid-War Updates (`Ch3`, `Ch4`, `Ch5`, `Ch6`, `Ch7`, `Ch8`)** | Mở khóa **`WPN_BangaloreTorpedo`** (`HE_Bangalore_Breach`, kíp **`6.0s`**, `Ch4` Hòa), **`WPN_M1Carbine`** (`7.62×33mm` chiến lợi phẩm `Ch3–Ch4`), trung liên **`WPN_FM2429_LMG`** (thu giữ sử dụng được), và pháo đặt cố định **`WPN_AA37mm_M1939`** (`37×252mmSR`, `880 m/s`, `EmplacedTurretMechanics`, `Ch8` Sơn) | Xe tải GMC & thiết giáp hộ tống (`Ch3`), lựu pháo `105mm M2A1` kéo tay (`Ch6` Hồi A), xe tăng hạng nhẹ **M24 Chaffee** (`Ch7` — chuẩn lịch sử 1954), máy bay **B-26 Invader / F8F Bearcat / C-47 / C-119** (`Ch5`, `Ch8`) |
| **Phase 4 — 1.0 Gold (`Ch9`, `Ch10`)** | Hoàn thiện đủ **12/12 `WeaponId`** của `weapons-full-campaign-1946-1954.json` + biến thể bắn tỉa quang học **`WPN_MosinM9130_PU`** (`3.5×`, `865 m/s`, `EyeReliefVignette` & `ScopeShadowParallax`, mở khóa cho **Lê Quốc Bảo** ở `Ch9`) | Cối `81mm` / `120mm`, xạ thủ phản bắn tỉa Lê dương (`Ch9`), tổ trung liên `WPN_FM2429_LMG` liên hoàn trên đồi phía Đông (`Ch10`) |

> **Xác nhận khớp 12/12 `WeaponId` với `design/gunplay/data/weapons-full-campaign-1946-1954.json`:** `WPN_MosinM44` *(kèm `CampaignSniperVariant: WPN_MosinM9130_PU`)* · `WPN_MAT49` · `WPN_PPSh41` · `WPN_OF37_ThuPhao` · `WPN_MAS36` · `WPN_StenMkII` · `WPN_FM2429_LMG` · `WPN_M1Carbine` · `WPN_RubyPistol` · `WPN_BomBaCang` · `WPN_BangaloreTorpedo` · `WPN_AA37mm_M1939`.

---

## 5. Ranh Giới Phạm Vi Năm 1 (Year-1 Scope Firewall) vs. Lộ Trình Mở Rộng Toàn Chiến Dịch

> **CHỈ THỊ BẮT BUỘC CỦA GIÁM ĐỐC SÁNG TẠO (ZERO SCOPE CREEP FIREWALL):**
> Tài liệu 12 Chương này là **Ngôi Sao Bắc Đẩu (North Star Architecture)** chứng minh chiều sâu thương mại dài hạn của thương hiệu **Project: 54** khi trình bày với **Epic MegaGrants ($5,000–$75,000)**, nhà phát hành và cộng đồng Steam. Tuy nhiên, **Kỷ luật 12 Tháng & `$0.00` của Năm 1 là BẤT KHẢ XÂM PHẠM** — đội ngũ TUYỆT ĐỐI KHÔNG dựng toàn bộ `Ch2–Ch10` hay `Ch12` trước khi `Ch11` đạt `VERDICT: PASS` và `REALISM_VERDICT: PASS`.

### 5.1. Ranh Giới Cứng Trong Năm 1 (Tháng 1–12 · Ngân Sách `$0.00`)

| Phân tầng Năm 1 | Phạm vi Đóng gói Chính xác (Đồng bộ 1:1 Vision · Narrative · Level) | Vai trò Chiến lược | Cổng Kiểm Duyệt Bắt Buộc |
| :--- | :--- | :--- | :--- |
| **Tầng 1 — Hero Vertical Slice (85% Nguồn lực Năm 1 · Ưu tiên tuyệt đối)** | **Chương 11: Đồi A1 (*Eliane 2*) — Khối Bộc Phá 960 kg TNT (`Trần Minh Khải`)** — `10–15 phút`, `135 m × 85 m` (`13,500 × 8,500 cm`), 4 Hồi hoàn chỉnh, đúng 4 vũ khí khóa (`weapons-1954-hill-a1.json`), 69 dòng thoại VI/FR (`callout-localization-vi-fr.json`), âm thanh FMOD + Steam Audio + MetaSounds, VFX 960 kg + mưa gió mùa. | Sản phẩm lõi phát hành **Steam Demo / Steam Next Fest** và nộp **Epic MegaGrants** — phải đạt chất lượng photorealistic khiến người xem tin là tư liệu thật. | Bắt buộc vượt qua **100% `CHECK_1..CHECK_7`** + Dual Sign-Off (`VERDICT: PASS` + `REALISM_VERDICT: PASS >= 90/100`). |
| **Tầng 2 — CQB Proof-of-Concept Micro-Theater (15% Nguồn lực Năm 1 · Mô-đun không chặn Ch11)** | **Chương 1: Hà Nội 1946 CQB Proof-of-Concept Micro-Sandbox (`Khải` → `Hòa`)** — Đóng khung trong **01 khối phố cổ thuộc địa gọn mật độ cao `76 m × 56 m` (`7,600 cm × 5,600 cm`, nghiêm ngặt `<= 140 m × 90 m`)** theo [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json): Đại lộ `14 m` ướt mưa rạng sáng 20/12 (`EV +4.0` + than chiến lũy `2200K`) nối tiếp đêm tắt điện 19/12, 2 dãy nhà ống 2 tầng đóng chớp (`EV -2.0`), **7 bức tường gạch vôi đục xuyên `14 cm` (`ColonialPlasterBrick_1946`, rộng `125 cm`, `ChaosBreachable=true`)**, tường ngăn ban công tầng 2 độc lập, Ngõ Phục Kích `2.4 m` (`EV -0.8`) và bối cảnh thiết giáp 1946 (**M8 Greyhound / M3 Half-Track / M5A1 Stuart**) cho nguyên mẫu **`WPN_BomBaCang`**. | Chứng minh với Epic MegaGrants & cộng đồng rằng **cùng một lõi công nghệ UE5.5** chuyển đổi mượt từ *chiến hào đất đỏ ngoài trời (Ch11)* sang *CQB đô thị kiến trúc Pháp cổ (Ch1/Ch2)* — khóa chặt tính khả thi của toàn chiến dịch 12 chương mà **KHÔNG thêm súng bộ binh mới vào hợp đồng Đồi A1 hay phá vỡ lịch 12 tháng**. | Tái sử dụng 100% mã nguồn C++, shader Raw Lens, True-FP IK, Steam Audio & vật liệu Megascans Free (bake trên Kaggle `T4 x2`); **tuyệt đối không chặn tiến độ bàn giao Ch11**. |

### 5.2. Lộ Trình Mở Rộng Toàn Chiến Dịch Sau Năm 1 (Months 13–42 · Vốn Tài Trợ & Doanh Thu Early Access)

```mermaid
flowchart LR
    Y1["NĂM 1 (Tháng 1-12 · $0.00) | Ch11 Đồi A1 Hero Slice + Ch1 Hà Nội PoC (76x56m) | Steam Demo & Epic MegaGrants"]
    P2["PHASE 2 (Tháng 13-24 · Early Access) | Mặt Trận I (Ch1 Full + Ch2) + Mặt Trận IV Finale (Ch11 + Ch12 Mường Thanh)"]
    P3["PHASE 3 (Tháng 25-34 · Major Updates) | Mặt Trận II (Ch3, Ch4) + Mặt Trận III (Ch5-Ch8 Pháo 37mm)"]
    P4["PHASE 4 (Tháng 35-42 · 1.0 Gold) | Mặt Trận IV (Ch9, Ch10) | Trọn bộ 12 Chương · 4 POV · 12 Vũ Khí"]

    Y1 --> P2 --> P3 --> P4
```

- **Lý do chiến lược chọn cấu trúc "Mở đầu + Kết thúc" ở Phase 2 (Early Access):** Đưa người chơi trải nghiệm ngay 4 chương biểu tượng cảm xúc mạnh nhất (`Ch1 + Ch2` Hà Nội 1946–1947 và `Ch11 + Ch12` Đồi A1 – Hầm Đờ Cát 1954) giúp phiên bản Early Access có một **vòng cung tự sự khép kín trọn vẹn** ngay ngày đầu ra mắt, trước khi lấp đầy 8 chương giữa (`Ch3–Ch10`) bằng các bản cập nhật lớn miễn phí hướng tới bản **1.0 Gold Master**.

---

## 6. Bảo Toàn Hợp Đồng, Pháp Lý IP 100% & Kỷ Luật Hạ Tầng `$0.00`

1. **Bảo toàn nguyên vẹn Hợp đồng Đồi A1 (`CHECK_1..CHECK_7`):**
   - Tài liệu chiến dịch 12 chương này **KHÔNG sửa đổi bất kỳ trường dữ liệu hay ngưỡng kiểm duyệt nào** trong [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md), [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json), và [callout-localization-vi-fr.json](file:///d:/projects/game/design/audio-ui/callout-localization-vi-fr.json).
   - Mọi công cụ kiểm định tự động trong `qa/automated-checks/validate_project54_contracts.py` tiếp tục đạt xanh 100% trên toàn bộ hợp đồng Năm 1.
2. **Chứng nhận 100% Commercial IP Safety:**
   - Toàn bộ 4 Mặt trận và 12 Chương dựa hoàn toàn trên **di sản lịch sử công khai của cuộc Kháng chiến chống Pháp (1946–1954)**.
   - 100% tên thương hiệu (**Project: 54**), 4 nhân vật chính (`Trần Minh Khải`, `Lê Quốc Bảo`, `Nguyễn Văn Hòa`, `Võ Thành Sơn`), đồng đội tiểu đội (`Phạm Đình Tùng`, `Bùi Xuân Lợi`, `Đoàn Ngọc Tiến`), kịch bản hội thoại, bố cục màn chơi và tài sản 3D/âm thanh là sáng tác độc quyền của **MythForge Interactive** — hoàn toàn sạch pháp lý cho **Steam** và **Epic MegaGrants**.
3. **Kỷ luật Hạ tầng `$0.00` Zero-Card-Risk (Tuyệt đối không công cụ trả phí):**
   - Duy trì 100% hệ sinh thái miễn phí đã xác minh: **Unreal Engine 5.5**, **Blender 4.2+**, **Fab / Quixel Megascans Free**, **Poly Haven CC0**, **Mixamo / Cascadeur Free**, **UE5.5 MetaSounds + FMOD Studio Indie Free + Steam Audio (Apache 2.0)**, **Sonniss GDC Free / Freesound CC0**, **GitHub Codespaces (`$0.00` cap, 60h/tháng)**, **GitHub Pages**, **Diversion (`100 GB` Free Indie UE5 VCS)**, **Kaggle Notebooks (`30h/tuần` NVIDIA `GPU T4 x2`)**, và **AWS Free Plan (`$100` credits kèm `ue5-zero-overage-guardrails` — TUYỆT ĐỐI KHÔNG nâng cấp lên gói trả phí)**.
   - Mọi tác vụ dựng hình nặng, bake ORM `2K` và look-dev cho cả **Ch11 (Đồi A1)** lẫn **Ch1 (Hà Nội 1946 PoC `76 m × 56 m`)** đều bắt buộc chạy trên **Kaggle GPU `T4 x2`**, bảo vệ tuyệt đối tuổi thọ laptop cá nhân của Founder.

### Chỉ Thị Điều Phối Liên Bộ Phận (Downstream Alignment — Wave A Synchronized)
- **`historical-narrative-director` (`design/narrative/`):** Bảo toàn 100% kịch bản `Ch11` đã khóa; ánh xạ 1:1 toàn bộ hồ sơ 04 nhân vật chính gốc (**Trần Minh Khải**, **Lê Quốc Bảo**, **Nguyễn Văn Hòa**, **Võ Thành Sơn**) trên đủ `Ch1–Ch12` trong [four-protagonists-1946-1954.md](file:///d:/projects/game/design/narrative/four-protagonists-1946-1954.md), đồng bộ mã vũ khí khớp `weapons-full-campaign-1946-1954.json`, đồng bộ kíp nổ `WPN_BangaloreTorpedo` tại `LOC_VI_HN46_11` về **`6.0s`**, và thống nhất chuyển pha ánh sáng Ch1 (`20:03` đêm 19/12 tắt điện → rạng sáng mù ẩm 20/12 `EV -2.0 ↔ +4.0` + `2200K`).
- **`battlefield-level-designer` (`design/levels/`):** Giữ nguyên toàn vẹn `blockout-coordinates.json` (Đồi A1); đồng bộ 1:1 [02-hanoi-1946-cqb-layout.md](file:///d:/projects/game/design/levels/02-hanoi-1946-cqb-layout.md) và [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) ở dấu chân khóa **`76 m × 56 m` (`7,600 × 5,600 cm`, `<= 140 m × 90 m`)**, `low_cover = 108–112 cm` (`gap = 0.0 cm`), thông thủy cửa & ban công tầng 2 `>= 115 cm`, 7 tường đục `14 cm` (`ColonialPlasterBrick_1946`, rộng `125 cm`), tường ngăn ban công tầng 2 giữa `NH2|NH3` và `NH3|NH4`, thiết giáp Pháp 1946 (**M8 Greyhound / M3 Half-Track / M5A1 Stuart**), và gắn rõ spawn/vai trò của **Trần Minh Khải (`PROTAG-01`)** & **Nguyễn Văn Hòa (`PROTAG-03`)**.
- **`gunplay-ballistics-designer` (`design/gunplay/`):** Bảo toàn tuyệt đối `weapons-1954-hill-a1.json` (4 vũ khí khóa Năm 1); khóa đủ **12 `WeaponId`** trong [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json) kèm `EmplacedTurretMechanics` cho `WPN_AA37mm_M1939` và `CampaignSniperVariant` (`WPN_MosinM9130_PU`, `3.5×`) trong `WPN_MosinM44`; đồng bộ [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json) tách bạch giáp 1946 (`M8 Greyhound / M3 Half-Track / M5A1 Stuart`) với giáp 1954 (`M24 Chaffee`) và ánh xạ đầy đủ mọi thẻ vật liệu Hà Nội.
- **`photoreal-tech-artist` (`art-pipeline/`) & `ue5-animation-physics-architect` (`src/gameplay/core/`):** Đảm bảo mọi hệ thống cốt lõi (`TrueFirstPersonIK`, `Chaos Geometry Collection`, `HLSL Raw Lens`, `Niagara Cordite/Rain/PlasterSpall`) được kiến trúc hóa theo dạng **Data-Driven Modularity** để chuyển mượt giữa đất sét đỏ Điện Biên Phủ (`Ch11`) và tường gạch vôi vàng `14 cm` Hà Nội (`Ch1` `76 m × 56 m`).
- **`fps-qa-performance-auditor` (`qa/`), `bodycam-realism-evaluator` (`qa/realism-eval/`) & `project54-cloud-producer` (`production/`):** Sử dụng Mục 5 làm tường lửa chống phình phạm vi trong mọi Sprint Review, đảm bảo không có tính năng Phase 2–4 nào làm chậm tiến độ bàn giao **Ch11 Hero Vertical Slice**, duy trì ngân sách `$0.00`, và kiểm định Dual Gate (`VERDICT: PASS` + `REALISM_VERDICT: PASS >= 90/100`).
