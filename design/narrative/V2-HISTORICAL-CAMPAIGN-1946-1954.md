# Project: 54 (v2) — Biên Niên Sử Chiến Dịch & Kinh Thánh Tự Sự Lịch Sử (1946–1954)

> **Tài liệu gốc (Master Bible):** `design/narrative/V2-HISTORICAL-CAMPAIGN-1946-1954.md`
> **Chủ sở hữu:** `historical-narrative-director` (MythForge Interactive)
> **Bộ phận tiếp nhận trực tiếp:** `fps-game-director`, `battlefield-level-designer`, `photoreal-tech-artist`, `gunplay-ballistics-designer`, `spatial-audio-ux-director`, `tactical-ai-programmer`, `ue5-animation-physics-architect`, `fps-qa-performance-auditor`, `bodycam-realism-evaluator`, `project54-cloud-producer`
> **Hệ thẩm mỹ & Góc nhìn:** **100% Continuous First-Person — 1946–1954 Combat-Correspondent Raw Lens** (Vật lý quang học *Bodycam* siêu thực, Zero-HUD Diegetic UX, **không cắt cảnh tách góc máy**, không thoại kịch hóa tuyên truyền).
> **Chứng nhận Pháp lý & Thương mại (100% IP Safe):** Toàn bộ tư liệu dựa trên **Di sản Lịch sử Quân sự Công cộng Việt Nam & Quốc tế (Chiến tranh Đông Dương lần thứ nhất, 1946–1954)**. **100% tên nhân vật tiểu đội, lời thoại chiến trường, sơ đồ không gian và tài sản là sáng tạo nguyên bản của MythForge Interactive.** Tuyệt đối **ZERO** tên nhân vật, thương hiệu, kịch bản hay bố cục sao chép từ bất kỳ trò chơi thương mại nào trước đây (đủ chuẩn sạch pháp lý cho **Steam** & **Epic MegaGrants**).
> **Đồng bộ Hợp đồng Hiện hữu:** Kế thừa nguyên vẹn hệ thống định danh `ALLY-00..03` trong [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md), mã thoại `LOC_VI_*` / `LOC_FR_*` trong [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md), kịch bản Đồi A1 trong [mission-script-hill-a1.md](file:///d:/projects/game/design/narrative/mission-script-hill-a1.md), và trục nhân văn toàn dân trong [peoples-resistance-authenticity-arc.md](file:///d:/projects/game/design/narrative/peoples-resistance-authenticity-arc.md).

---

## 0. Tầm Nhìn Tự Sự v2: Chín Năm Từ Đêm Tắt Đèn Hà Nội Đến Lá Cờ Mường Thanh

**Project: 54 v2** tái hiện trọn vẹn hành trình lịch sử **9 năm Kháng chiến chống thực dân Pháp (19/12/1946 – 07/05/1954)** dưới góc nhìn cận thực rợn người của **ống kính phóng viên chiến trường (Bodycam Optical Realism)**.

Thay vì kể lịch sử bằng phim cắt cảnh dàn dựng hay khẩu hiệu sân khấu, **Project: 54 v2** đặt người chơi sống thật qua sự trưởng thành của **một thế hệ người Việt Nam bình dị** — từ những thanh niên công nhân, thiếu niên *Vệ út* mặc áo trấn thủ ôm bom ba càng giữ từng căn nhà ống phố cổ Hà Nội đêm đông 1946, rèn luyện thành bộ đội chính quy công kiên pháo đài đá Đông Khê 1950, tới người chiến sĩ Đại đoàn chủ lực đi dép lốp, đội mũ cối bọc lưới vượt mưa bùn Tây Bắc đánh sập Him Lam – Độc Lập, kích nổ khối bộc phá 960 kg dưới lòng Đồi A1 và tiến vào Hầm De Castries chiều 07/05/1954.

```mermaid
flowchart LR
    CH1["CHƯƠNG 1 — 19/12/1946<br/>HÀ NỘI: ĐÊM TOÀN QUỐC KHÁNG CHIẾN<br/>20:03 Yên Phụ → Hàng Đào – Đồng Xuân<br/>Đục tường thông nhà & Bom Ba Càng<br/>[PRIORITY #2 — V2 FLAGSHIP]"]
    CH2["CHƯƠNG 2 — 16–18/9/1950<br/>BIÊN GIỚI: CỨ ĐIỂM ĐÔNG KHÊ<br/>Cao Bằng (Đường 4 — RC4)<br/>Ống bộc phá cắt rào & Pháo đài đá<br/>[PHASE 2 EXPANSION]"]
    CH3["CHƯƠNG 3 — 13–15/3/1954<br/>MỞ MÀN ĐIỆN BIÊN PHỦ<br/>17:00 Him Lam (Béatrice) & Độc Lập<br/>Bão pháo kéo tay & Đột phá lô cốt<br/>[PHASE 2 EXPANSION]"]
    CH4["CHƯƠNG 4 — 06–07/5/1954<br/>56 NGÀY ĐÊM: ĐỒI A1 & MƯỜNG THANH<br/>20:30 960 kg TNT → Hầm Ngầm → Bình minh<br/>17:30 Cắm cờ A1 & Hầm De Castries<br/>[PRIORITY #1 — V2 FLAGSHIP]"]

    CH1 --> CH2 --> CH3 --> CH4
```

---

## 1. Biên Niên Sử Kiểm Chứng & 4 Chương Chiến Dịch Cốt Lõi (1946–1954)

Mọi mốc ngày giờ, địa danh chiến thuật, phiên hiệu đơn vị Việt Nam – Liên hiệp Pháp và ý nghĩa sử học dưới đây đều được kiểm chứng từ sử liệu quân sự công khai (*Public Historical Record*).

### 1.1. Bảng Tổng Hợp Chiến Lược 4 Chương

| Chương | Mốc Thời Gian Chính Xác | Địa Bàn Chiến Thuật Thực Tế | Lực Lượng Việt Nam (Sử liệu) | Lực Lượng Liên Hiệp Pháp (Sử liệu) | Dấu Ấn Gameplay & Quang Học Bodycam |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Chương 1**<br/>*Đêm Toàn Quốc Kháng Chiến* | **20:03, 19/12/1946** → 60 ngày đêm Liên Khu I (đỉnh điểm 20/12 Bắc Bộ Phủ & 14/02/1947 Chợ Đồng Xuân) | Hà Nội: **Nhà máy điện Yên Phụ** (mật lệnh cắt điện) → **Phố Hàng Đào – Hàng Ngang – Chợ Đồng Xuân – Bắc Bộ Phủ** | Tự vệ Thành Hà Nội, Vệ Quốc Đoàn (E101, E102, E103) → hợp nhất thành **Trung đoàn Thủ Đô** | **CEFEO:** Sư đoàn Thiết giáp số 2 (`2e DB`), `6e RIC`, `1er RCP`, Hải quân đánh bộ (`RBCEO`), thiết giáp `M8 Greyhound` & `M3 Half-track` | Đèn đường phụt tắt 20:03 (`EV -2.5`), CQB `3–18 m` xuyên lỗ **đục tường thông nhà**, đèn dầu `2000K` ↔ đèn pha thiết giáp (`EV +3.5`), chiến lũy tàu điện & **Bom Ba Càng**. |
| **Chương 2**<br/>*Chiến Dịch Biên Giới* | **06:00, 16/9/1950** → đêm 16–17/9 → **10:00, 18/9/1950** làm chủ Đông Khê | **Cứ điểm Đông Khê** (Thạch An, Cao Bằng, trục Đường số 4 — *RC4*): Phìa Khóa, Yên Ngựa → **Pháo đài đá cổ (*Citadelle*)** | **Trung đoàn 174** (Cao–Bắc–Lạng), **Trung đoàn 209** (Sông Lô), E36/Đại đoàn 308, Dân công Cao–Bắc–Lạng | **2 Đại đội thuộc Tiểu đoàn 2, Trung đoàn Bộ binh Lê dương số 3 (`2/3e REI`)** (~260–300 quân cố thủ pháo đài đá) | Đêm sương mù núi đá vôi Đông Bắc (`EV -1.8`), công kiên **ống bộc phá** phá rào thép gai nhiều lớp, bắn xuyên khe đá pháo đài, áp sát bằng bộc phá đánh sập tường đá. |
| **Chương 3**<br/>*Mở Màn Điện Biên Phủ* | **17:00, 13/3/1954** (Him Lam thất thủ `23:30`) → đêm **14–15/3/1954** (Đồi Độc Lập) | **Đồi Him Lam (*Béatrice*, 3 mỏm đồi)** ven Quốc lộ 41 & **Đồi Độc Lập (*Gabrielle*)** phía Bắc sân bay Mường Thanh | **Đại đoàn 312** (E141, E209, E165), **Đại đoàn 308** (E88), **Đại đoàn Công pháo 351** (lựu pháo 105mm kéo tay) | Him Lam: **`3/13e DBLE`** (Lê dương). Độc Lập: **`5/7e RTA`** (Bộ binh Algeria) + phản kích sáng 15/3 của `1er BEP` & xe tăng **`M24 Chaffee` (`1er RCC`)** | Trận địa pháo kéo tay 105mm giội bão lửa rung ống kính, vượt 6 lớp dây thép gai trong bùn mưa đầu mùa Tây Bắc, `PPSh-41`/`MAT-49` + bộc phá đánh sập lô cốt bê tông–gỗ. |
| **Chương 4**<br/>*56 Ngày Đêm: Đồi A1 & Mường Thanh* | **20:30, 06/5/1954** (nổ 960 kg TNT) → **~04:30, 07/5** (chiếm đỉnh A1) → **17:30, 07/5/1954** (Hầm De Castries đầu hàng) | **Đồi A1 (*Eliane 2*):** Hào xuất phát & cửa hầm đào ngầm 49m → Hố bộc phá & Gốc Cây Đa Cụt → **Hầm Ngầm** → Đỉnh A1 → Cầu Mường Thanh & **Hầm De Castries (PC GONO)** | **Đại đoàn 316** (E174, E98), **Công binh E151 (Đại đội M83)** đào hầm 49m, **Đại đoàn 312 (E209)** vào Hầm De Castries, 261.000 lượt dân công hỏa tuyến | Đồi A1: **`1er BPC`** (Dù Thuộc địa, thay `6e BPC`) + tàn quân `1er BEP`. Thung lũng: Bộ chỉ huy **GONO** của Chuẩn tướng **Christian de Castries** | Đỉnh cao quang học Bodycam: mưa bùn sét đỏ, sóng địa chấn ngầm **960 kg TNT** + `Tinnitus`, CQB **Hầm Ngầm** (`EV -2.0`) → **lóa trắng bình minh `0.5s` (`EV +5.0`)**, cắm cờ A1 & tiến vào vòm thép Hầm De Castries. |

---

### 1.2. Chi Tiết Từng Chương Chiến Dịch (Tư Liệu, Địa Lý & Nhịp Chơi Bodycam)

#### CHƯƠNG 1 — ĐÊM TOÀN QUỐC KHÁNG CHIẾN (`20:03, 19/12/1946` — Hà Nội: Yên Phụ → Hàng Đào – Đồng Xuân – Bắc Bộ Phủ)

- **Bối cảnh & Ý nghĩa Lịch sử:**
  - Sau hàng loạt hành động khiêu khích vũ trang của quân Pháp tại Hải Phòng, Lạng Sơn và vụ thảm sát phố Hàng Bún – Yên Ninh (17/12/1946), ngày 18/12/1946 Pháp gửi tối hậu thư đòi giải giáp Tự vệ Hà Nội và kiểm soát an ninh Thủ đô.
  - Đúng **20 giờ 03 phút ngày 19/12/1946**, công nhân **Nhà máy điện Yên Phụ** phá máy, ngắt toàn bộ nguồn điện thành phố — toàn Hà Nội chìm vào bóng tối đúng mật lệnh lịch sử. Khoảng `20:05`, pháo đài **Láng** bắn những phát đại bác mở đầu cuộc kháng chiến toàn quốc; sáng 20/12, *Lời kêu gọi Toàn quốc kháng chiến* vang lên trên sóng phát thanh.
  - Để bảo vệ Trung ương rút ra chiến khu Việt Bắc và tiêu hao sinh lực địch, **Trung đoàn Thủ Đô** (hợp nhất từ các lực lượng Tự vệ Thành & Vệ Quốc Đoàn Liên Khu I) đã chiến đấu ngoan cường suốt **60 ngày đêm (19/12/1946 – 17/02/1947)** giữa vòng vây dày đặc, với lời thề *"Quyết tử cho Tổ quốc quyết sinh"*, trước khi rút lui thần kỳ qua gầm cầu Long Biên vượt sông Hồng đêm 17/02/1947.
- **Địa lý Chiến thuật Thực tế (Urban CQB — Phố Cổ Hà Nội 1946):**
  - **Không gian Nhà Ống (*Tube Houses*) & Chiến thuật Đục Tường Thông Nhà:** Các dãy nhà phố cổ Hàng Đào – Hàng Ngang – Hàng Đường – Đồng Xuân có mặt tiền hẹp (`3–5 m`), chiều sâu dài (`20–40 m`), tường gạch trát vôi vàng thuộc địa, cầu thang gỗ hẹp lên gác xép mái ngói ta và cửa chớp gỗ xanh (*cửa chớp lá sách*). Khi thiết giáp Pháp khóa chặt mặt đường bằng súng máy `.30/.50 cal`, bộ đội và người dân dùng xà beng, búa tạ **đục thủng tường gạch nối thông cả dãy phố** (lỗ chui cao `~110–130 cm × rộng ~95 cm`), biến cả khu phố cổ thành mê cung chiến đấu kín.
  - **Chiến lũy Phố Cổ & Bắc Bộ Phủ – Chợ Đồng Xuân:** Mặt phố ẩm lạnh sương đông bị chặn ngang bởi **toa tàu điện bánh sắt lật nghiêng**, thân cây xà cừ đốn hạ, tủ gỗ, giường phản, sập gụ do chính người dân Hà Nội mang ra góp, đắp cùng bao cát. Khu **Bắc Bộ Phủ** (kiến trúc thuộc địa Pháp hàng rào sắt uốn & cổng trụ đá) và khu **Chợ Đồng Xuân** (5 vòm mái tôn thép cổ điển) là nơi diễn ra những trận đánh giáp lá cà ác liệt bậc nhất.
- **Nhịp Chơi Bodycam (4 Phân Đoạn Liên Mạch — POV: `ALLY-01` Phạm Đình Tùng, 19 tuổi):**
  1. **Beat 1A — `20:03`, Phố Cổ Chìm Trong Bóng Tối:** Đứng gác trên gác hai căn nhà ống nhìn ra mặt đường Hàng Đào (ánh đèn đường vàng yếu ớt hắt trên đường ray tàu điện ướt sương). Đúng `20:03`, một tiếng nổ rầm từ phía **Nhà máy điện Yên Phụ** — toàn bộ đèn phố phụt tắt tức thì (`EV +1.0` → `EV -2.5`!) trong tiếng rùng mình của thành phố. 12 giây sau, tiếng đại bác **Pháo đài Láng** rền vang chân trời; cậu *Vệ út* **Trần Minh Khải (15 tuổi)** chạy qua lỗ đục tường báo tin địch từ Thành Hà Nội và khu nhượng địa đang tiến ra Bắc Bộ Phủ & Hàng Đào.
  2. **Beat 1B — Đục Tường Thông Nhà (Zero-HUD Acoustic Survival):** Một chiếc **xe thiết giáp M8 Greyhound** Pháp rọi đèn pha sáng lòa (`EV +3.5`) quét ngang cửa chớp gỗ xanh, xả súng máy đồng trục xuyên tan tấm lá sách (mảnh gỗ & vôi vữa rơi mù mịt!). Tổ của Tùng không thể ra mặt phố — phải khom người luồn qua **3 căn nhà ống đục tường nối tiếp**, lắng nghe tiếng giày đinh lính thuộc địa `6e RIC` phá cửa tầng dưới qua lớp sàn gỗ (*Steam Audio Occlusion*), bắn áp chế từ cầu thang gác xép bằng **Sten Mk II** & **MAS-36** thu được.
  3. **Beat 1C — Giáp Lá Cà Khu Phố Cổ / Sân Chợ Đồng Xuân:** Đột kích từ ngõ ngách gạch rêu qua khung cửa sổ tầng hai để cắt đứt toán lính bộ binh Pháp đang yểm trợ xe thiết giáp tiến vào tuyến chiến lũy tàu điện. Đọ súng tầm siêu gần (`3–12 m`) trong ánh lửa cháy hắt từ chiến lũy gỗ và ngọn đèn dầu hỏa vỡ tan.
  4. **Beat 1D — Cảm Tử Quân & Quả Bom Ba Càng (Cao Trào Bi Tráng):** Chiến lũy toa tàu điện rung bần bật dưới mũi xe thiết giáp **M8 Greyhound** sắp ủi sập tuyến phòng thủ cuối cùng bảo vệ đường rút của thường dân & thương binh. **Đặng Văn Kiên (`ALLY-46`, 23 tuổi — công nhân Nhà máy điện Yên Phụ)** ôm quả **Bom Ba Càng** cán gỗ dài `1.7 m`. Tùng và Tiến phải xả toàn lực áp chế toán bộ binh hộ tống M8 và bắn vỡ đèn pha xe thiết giáp để mở đúng `6 giây` khoảng trống — chứng kiến qua ống kính đẫm khói khoảnh khắc người công nhân Hà Nội lao thẳng ra khỏi chiến lũy trong tiếng nổ xé màng nhĩ chặn đứng cỗ xe thép. *(Không nhạc bi lụy Hollywood — chỉ tiếng lửa cháy lách tách trên thân thép M8, tiếng sương đêm Hà Nội và câu nói nghẹn lại của Tùng dẫn cậu Vệ út Khải rút sâu qua lỗ tường).*

---

#### CHƯƠNG 2 — CHIẾN DỊCH BIÊN GIỚI (`16–18/9/1950` — Cứ Điểm Đông Khê, Cao Bằng)

- **Bối cảnh & Ý nghĩa Lịch sử:**
  - Suốt 1947–1949, thực dân Pháp thiết lập hệ thống cứ điểm dày đặc dọc **Quốc lộ 4 (RC4)** từ Cao Bằng qua Đông Khê, Thất Khê đến Lạng Sơn nhằm khóa chặt biên giới Việt–Trung, cô lập hoàn toàn chiến khu Việt Bắc.
  - Tháng 9/1950, Bộ Chỉ huy Việt Nam quyết định không đánh thị xã Cao Bằng kiên cố mà chọn đánh điểm **Đông Khê** — mắt xích hiểm yếu nhất cắt đôi đường số 4 để vừa giải phóng bàn đạp vừa kéo các binh đoàn cơ động Pháp ra tiêu diệt ngoài công sự.
  - **06:00 sáng 16/9/1950**, bộ đội Việt Nam nổ súng công kiên Đông Khê; suốt 54 giờ chiến đấu liên tục ngày đêm chống trả sự cố thủ điên cuồng của 2 đại đội Lê dương `2/3e REI` và bom napalm/đạn pháo chi viện từ không quân Pháp, đến **10:00 sáng 18/9/1950** ta làm chủ hoàn toàn cứ điểm. Chiến thắng Biên Giới 1950 đánh dấu bước ngoặt lịch sử: quân đội Việt Nam trưởng thành thành các Đại đoàn chủ lực, đập tan vòng vây, mở thông đường biên giới quốc tế và giành quyền chủ động chiến lược trên chiến trường Bắc Bộ.
- **Địa lý Chiến thuật Thực tế (Núi Đá Vôi Đông Bắc & Pháo Đài Cổ Đông Khê):**
  - Địa hình dốc dựng đứng của núi đá vôi Cao Bằng, cỏ gianh, rừng nứa dày, thung lũng mờ sương lạnh đêm thu.
  - Trung tâm là **Pháo đài đá Đông Khê (*Citadelle*)** xây cao trên mỏm đồi đá với tường đá hộc dày `60–90 cm`, các tháp canh góc có lỗ châu mai hẹp, hào sâu, lô cốt gỗ-đá ngoại vi (Yên Ngựa, Phìa Khóa, Pò Đình) và **nhiều tầng hàng rào dây thép gai xoắn 4 ngạnh** nối kín bãi mìn.
- **Nhịp Chơi Bodycam (POV chuyển sang `ALLY-00` Trần Minh Khải, 19 tuổi — trận đánh chính quy đầu đời):**
  1. **Beat 2A — Tiềm Nhập Đêm Sương Núi Đá (16/9/1950):** Lần đầu Khải mang quân phục vải xanh/kaki chủ lực Trung đoàn 174 cùng **Anh Tùng (23 tuổi)**, **Tiến (21 tuổi)** và tân binh công binh Thanh Hóa **Bùi Xuân Lợi (17 tuổi)**. Bò sát sườn cỏ gianh ướt đẫm sương đêm dưới ánh pháo sáng Pháp quét qua thung lũng RC4.
  2. **Beat 2B — Công Kiên Ống Bộc Phá Phá Rào Thép Gai:** Pháo sơn pháo 75mm & cối 81mm dội lên tháp canh pháo đài. Dưới làn đạn trung liên **FM 24/29** của lính Lê dương `2/3e REI` bắn chéo sườn đá, người chơi phối hợp hỏa lực áp chế để **Lợi** (hoặc chính người chơi) luồn **bộc phá ống** (*Bangalore*) phá từng lớp rào dây thép gai, mở cửa đột phá hẹp giữa ánh chớp nổ và đá vôi vỡ rào rào.
  3. **Beat 2C — Đột Kích Tường Đá & Tháp Canh Pháo Đài:** Đọ súng cự ly `5–20 m` giữa những vách đá hộc lởm chởm, hầm đất và hành lang nội thành pháo đài; lần đầu chạm trán hỏa lực sát thương cận chiến của khẩu **MAT-49** mới trang bị cho Lê dương Pháp (cùng **MAS-36** & lựu đạn **OF-37**).
  4. **Beat 2D — Bình Minh Trên Mỏm Đá Đông Khê (`10:00, 18/9/1950`):** Quét sạch ổ đề kháng cuối trong hầm đá trung tâm giữa khói thuốc súng và sương núi tan dần; từ tường thành pháo đài nhìn xuống dãy núi đá Cao Bằng trập trùng và con đường số 4 đã bị cắt đứt — đánh dấu sự lột xác từ chiến sĩ tự vệ phố cổ thành quân chủ lực công kiên.

---

#### CHƯƠNG 3 — MỞ MÀN ĐIỆN BIÊN PHỦ (`17:00, 13/3/1954` — Đồi Him Lam / *Béatrice* & Đồi Độc Lập / *Gabrielle*)

- **Bối cảnh & Ý nghĩa Lịch sử:**
  - Tập đoàn cứ điểm Điện Biên Phủ được Pháp – Mỹ mệnh danh là *"pháo đài bất khả xâm phạm"* với 49 cứ điểm chia 3 phân khu, bảo vệ sân bay Mường Thanh giữa lòng chảo rộng 18 km × 6–8 km.
  - Sau quyết định lịch sử ngày 26/01/1954 của Đại tướng Võ Nguyên Giáp chuyển từ *"Đánh nhanh thắng nhanh"* sang *"Đánh chắc tiến chắc"*, hàng vạn bộ đội đã thực hiện kỳ tích **kéo những khẩu lựu pháo 105mm nặng hơn 2 tấn bằng tay vượt dốc núi dựng đứng vào hầm pháo kiên cố khoét sâu trong vách núi** xung quanh lòng chảo.
  - Đúng **17 giờ 00 ngày 13/3/1954**, pháo binh Việt Nam (Đại đoàn 351) bất ngờ nã cơn bão lửa kinh hoàng xuống **Him Lam (*Béatrice*)** — cánh cửa thép Đông Bắc do `3/13e DBLE` (Lê dương) chốt giữ. Đêm đó, các mũi xung kích Đại đoàn 312 vượt sông Nậm Rốm đánh sập toàn bộ 3 mỏm đồi Him Lam lúc `23:30`. Đêm **14/3 → rạng sáng 15/3/1954**, giữa cơn mưa tầm tã đầu mùa Tây Bắc biến chiến hào thành bùn đỏ, bộ đội tiếp tục hạ gục **Đồi Độc Lập (*Gabrielle*, `5/7e RTA`)** và đẩy lùi đợt phản kích của Dù Lê dương + xe tăng **M24 Chaffee**, đập tan toàn bộ lá chắn phía Bắc của tập đoàn cứ điểm!
- **Địa lý Chiến thuật Thực tế (Mưa Bùn Tây Bắc & Cụm Lô Cốt Cứng):**
  - Trận địa pháo khoét hàm ếch trên sườn rừng nhìn xuống thung lũng Mường Thanh mịt mù khói nổ.
  - Sườn đồi đất đỏ trơn trượt dưới mưa đêm, 6–8 lớp hàng rào dây thép gai bùng nhùng, hào giao thông chữ chi mới đào ngập nước bùn, và các **lô cốt nửa chìm nửa nổi** ghép gỗ rừng cứng, bao cát, tấm thép ray và bê tông đổ tại chỗ (*lô cốt bê tông–gỗ*).
- **Nhịp Chơi Bodycam (POV: `ALLY-00` Trần Minh Khải, 22 tuổi — đủ bộ tứ Tổ Xung Kích Số 3):**
  1. **Beat 3A — `16:55 – 17:05, 13/3/1954`, Trận Địa Pháo Kéo Tay & Loạt Đạn Mở Màn:** Đứng trong hầm pháo khoét sườn núi cùng dây chão kéo pháo còn bện đầy bùn và thân cây chèn bánh. Đúng `17:00`, hàng chục khẩu **lựu pháo 105mm** đồng loạt gầm lên (chấn động ống kính + bụi đất rơi rào rào từ trần hầm + ánh chớp hoàng hôn nhuộm đỏ lòng chảo Điện Biên Phủ!). Tổ Xung Kích Số 3 nhận lệnh xuất phát vượt hào tiếp cận xuống sườn Him Lam.
  2. **Beat 3B — Xung Phong Trong Bão Pháo & Hàng Rào Him Lam:** Vượt qua bãi đất đỏ đang bốc khói giữa làn đạn pháo bắn chuyển làn; phối hợp `PPSh-41` / `MAT-49` và **bộc phá ống** phá xuyên hàng rào dây thép gai dưới hỏa lực đan chéo từ 3 mỏm đồi *Béatrice* (`3/13e DBLE`).
  3. **Beat 3C — Đánh Sập Lô Cốt Bê Tông–Gỗ Trong Mưa Bùn Đồi Độc Lập (Đêm 14–15/3):** Trời đổ mưa lớn Tây Bắc biến sườn dốc thành biển bùn nhão; tầm nhìn co về `8–20 m` giữa pháo sáng dù và màn mưa xiên. Người chơi cùng Lợi bọc sườn đánh sập ổ hỏa điểm **lô cốt bê tông–gỗ** bằng bộc phá khối / thủ pháo, dọn hào cận chiến với lính Bắc Phi thiện chiến `5/7e RTA`.
  4. **Beat 3D — Chặn Phản Kích M24 Chaffee Trong Sương Sớm 15/3:** Tảng sáng 15/3, tiếng xích sắt **xe tăng M24 Chaffee** gầm rít tiến lên từ hướng sân bay Mường Thanh cùng toán dù `1er BEP`. Người chơi phối hợp bắn tách bộ binh hộ tống khỏi xe tăng trong khi tổ **DKZ / Bazooka** đồng đội hạ cháy một chiếc M24 — bóng khói đen bốc cao trên cánh đồng Mường Thanh mở màn cho 56 ngày đêm vây lấn nghẹt thở.

---

#### CHƯƠNG 4 — 56 NGÀY ĐÊM & TRẬN QUYẾT CHIẾN ĐỒI A1 (*Eliane 2*, `20:30 ngày 6/5 → 17:30 ngày 7/5/1954` — Hầm Ngầm, 960 kg Bộc Phá & Cắm Cờ Mường Thanh)

- **Bối cảnh & Ý nghĩa Lịch sử:**
  - Sau 38 ngày đêm giằng co tàn khốc (30/3 – 06/5/1954), **Đồi A1 (*Eliane 2*)** — "cuống họng" cao 32 m án ngữ ngay phía Đông cầu Mường Thanh và Hầm De Castries — bị chia đôi giữa hai tuyến hào cách nhau chỉ `15–30 m`. Mọi đợt xung phong chính diện trước đó đều chịu thương vong nặng vì hỏa lực chéo từ lô cốt đỉnh đồi và hệ thống **Hầm Ngầm** xây trên nền móng dinh thự thuộc địa cũ.
  - Từ cuối tháng 4 đến 06/5/1954, công binh Việt Nam (Đại đội M83, Trung đoàn 151) bí mật **đào thủ công đường hầm ngầm dài ~47–49 m** xuyên lòng đất sét đỏ ngay dưới chân lô cốt tuyến trên của Pháp, nhồi vào đó **~960 kg thuốc nổ TNT** (gần 1 tấn).
  - Đúng **20 giờ 30 phút ngày 06/5/1954**, khối bộc phá **960 kg TNT** phát nổ — tiếng nổ trầm đục rung chuyển cả thung lũng (*"Ục!"*), tạo hố sâu `~30–40 m`, đánh sập lô cốt Pháp và phát hiệu lệnh **Tổng công kích** toàn mặt trận!
  - Xuyên đêm 06/5 đến **~04:30 rạng sáng 07/5/1954**, bộ đội Đại đoàn 316 (Trung đoàn 174) vượt hố bộc phá, **Gốc Cây Đa Cụt**, đánh giáp lá cà đột phá **Hầm Ngầm Đồi A1**, đẩy lùi phản kích trong sương mù bình minh và cắm cờ trên đỉnh A1.
  - Mất Đồi A1, tập đoàn cứ điểm hoàn toàn tê liệt. Chiều ngày **07/5/1954**, các cánh quân Việt Nam đồng loạt tổng công kích từ mọi hướng; Đại đội 360 (E209, Đại đoàn 312) vượt **Cầu sắt Mường Thanh** đánh thẳng vào **Hầm chỉ huy De Castries (PC GONO)**. Đúng **17 giờ 30 phút ngày 07/5/1954**, Chuẩn tướng **Christian de Castries** cùng toàn bộ Bộ tham mưu đầu hàng, lá cờ *"Quyết chiến Quyết thắng"* tung bay trên nóc vòm thép Hầm De Castries — kết thúc thắng lợi 56 ngày đêm Điện Biên Phủ và 9 năm Kháng chiến!
- **Địa lý Chiến thuật Thực tế:**
  - Toàn bộ cấu trúc Đồi A1 đã khóa tọa độ 1:1 trong [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) và [mission-script-hill-a1.md](file:///d:/projects/game/design/narrative/mission-script-hill-a1.md): Hào xuất phát ngập bùn sét đỏ + Cửa hầm đào ngầm 49m (`A1_SapTunnel_Frame`) → Lô cốt tiền tiêu & Hào nhánh ngập nước → Hầm ẩn nấp sâu `195 cm` → Tâm nổ **960 kg TNT** & **Gốc Cây Đa Cụt** → **Hầm Ngầm Đồi A1** (gạch vôi vàng thuộc địa chống gỗ rừng, đèn bão lắc lư, điện thoại đứt dây) → Đỉnh Tây A1 nhìn xuống Mường Thanh → **Đoạn Kết Sử Thi (Epilogue Walk):** Vượt **Cầu Mường Thanh** tiến vào sân đất bùn lầy trước vòm tôn bán nguyệt phủ bao cát của **Hầm chỉ huy De Castries** lúc `17:30`.
- **Nhịp Chơi Bodycam (POV: `ALLY-00` Trần Minh Khải, 22 tuổi — Khép Lại Vòng Tròn 9 Năm):**
  - **Beat 4A — Hồi 1 (`20:25, 06/5`):** Phút mở màn nhân văn trong hào bùn sét đỏ — nhận nắm cơm vắt muối vừng & 2 kẹp đạn từ **Dân công hỏa tuyến (`CIV-01/02`)**, gặp **Công binh hầm 49m (`SAP-01`)**, buộc dải vải trắng đánh đêm lên bắp tay **Tiến**, kiểm tra `WPN_MosinM44` (`Hold R`) đúng lúc pháo sáng dù đầu tiên bùng sáng.
  - **Beat 4B — Hồi 2 (`20:27 – 20:29`):** Đột phá Lô cốt tiền tiêu bằng 2 giải pháp chiến thuật (Sườn hố pháo + *Thủ pháo* vs. Hào nhánh ngập nước + bắn xuyên cửa gỗ `20 cm`), trải nghiệm **Bodycam Magic #1 (Sốc tối `0.6s`)** và **thu giữ `WPN_MAT49`** khi đạn Mosin cạn.
  - **Beat 4C — Hồi 3 (`20:29 – 20:35`):** Giữ hào dưới mưa cối, nhận tin công binh 16 đêm, **5 giây tự nấp sinh tử** (`Crouch/Prone`), hứng chịu **sóng địa chấn ngầm 960 kg TNT** (`40–120 Hz`, mưa đất `4.5s`, `Tinnitus`), xung phong qua hố nổ & **Gốc Cây Đa Cụt**, tiếp nhận **`WPN_PPSh41`** từ mũi đi trước trước cửa Hầm Ngầm.
  - **Beat 4D — Hồi 4 (`Đêm 06/5 → ~04:30, 07/5`):** Đột phá **Hầm Ngầm** bằng ánh đèn bão lắc lư & chớp đầu nòng `900 RPM` → bước ra cửa Tây đón **Bodycam Magic #2 (Lóa trắng bình minh `0.5s`, `EV -1.8 → +5.0`)** → đẩy lùi phản kích tuyệt vọng cuối cùng của `1er BPC` trong sương sớm → **Anh Tùng cắm lá cờ đỏ sờn bùn trên đỉnh Đồi A1** trong sự tĩnh lặng rợn người (*Earned Quietude*), nhìn xuống thung lũng Mường Thanh và bóng đội tải thương/dân công trèo dốc phía Đông.
  - **Beat 4E — Epilogue (`17:20 – 17:30, 07/5/1954` — Hầm De Castries, Mường Thanh):** *(Tích hợp đầy đủ trong bản Full Campaign; trong Year-1 Vertical Slice Đồi A1, kết thúc lặng lẽ trên đỉnh A1 nhìn xuống Mường Thanh để bảo vệ `<= 1,500 Draw Calls` & tiến độ 12 tháng, kèm khung kết tư liệu nhắc mốc `17:30`!)*. Chiều 07/5 nắng nhạt xuyên mây khói: Tổ Xung Kích Số 3 cùng dòng bộ đội tràn qua **Cầu sắt Mường Thanh** rải rác dù tiếp tế rách nát, đứng trước vòm thép bán nguyệt phủ đất của **Hầm chỉ huy De Castries** khi cờ trắng nhô ra khỏi cửa hầm và lá cờ *"Quyết chiến Quyết thắng"* phất lên trên nóc hầm — khép trọn vòng tròn 9 năm kể từ đêm Hà Nội tắt đèn lúc `20:03, 19/12/1946`.

---

## 2. Tiểu Đội Nguyên Bản 100% Xuyên Suốt 1946–1954 (Squad Roster & Uniform Evolution)

> **CHỨNG NHẬN AN TOÀN IP TUYỆT ĐỐI:** Toàn bộ 4 chiến sĩ chính dưới đây (`ALLY-00` đến `ALLY-03`) cộng 1 chiến sĩ Cảm tử năm 1946 (`ALLY-46`) là **100% sáng tác nguyên bản của MythForge Interactive**, khớp 1:1 với [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md). **TUYỆT ĐỐI KHÔNG** sử dụng bất kỳ tên nhân vật, biệt danh hay thương hiệu nào thuộc bản quyền các tựa game thương mại năm 2011.

### 2.1. Hồ Sơ 4 Chiến Sĩ Xuyên Suốt 9 Năm (Kèm Nhân Vật Tiền Bối 1946)

| Mã Hợp Đồng | Họ Tên Nguyên Bản | Hô Gọi / Quê Quán | Năm Sinh & Hành Trình 1946 → 1950 → 1954 | Vai Trò Chiến Đấu & Góc Nhìn (POV) | Đường Dây Cảm Xúc Cốt Lõi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`ALLY-00`** | **Trần Minh Khải** | *"Khải"* — **Nam Định** (con nhà thợ phụ nhà máy dệt) | **Sinh 1931/1932:**<br/>• **1946 (`15 tuổi`):** **Vệ út / Liên lạc viên** Tự vệ Thành Hà Nội, chui lỗ đục tường truyền tin & tiếp đạn cho tổ anh Tùng.<br/>• **1950 (`19 tuổi`):** Chiến sĩ xung kích chủ lực E174 đánh trận công kiên Đông Khê.<br/>• **1954 (`22 tuổi`):** **Mũi nhọn (*Pointman / Breacher*)** Tổ Xung Kích Số 3 tại Him Lam – Độc Lập & Đồi A1. | **PLAYABLE POV (Chương 2, 3, 4):** Ít nói, tập trung cao độ dưới làn đạn; biểu đạt qua hơi thở gần micro cổ áo, động tác kiểm tra đạn (`Hold R`) và những câu xác nhận 2–3 từ. | Đại diện cho thế hệ thanh niên lớn lên *trong* khói lửa kháng chiến: từ cậu bé chạy tin phố cổ run tay năm 1946 trở thành mũi nhọn vững vàng nhất trên đỉnh Đồi A1 năm 1954. |
| **`ALLY-01`** | **Phạm Đình Tùng** | *"Anh Tùng"* / *"Tổ trưởng"* — **Thái Bình** (thợ cơ khí học việc tại Hà Nội 1945) | **Sinh 1927:**<br/>• **1946 (`19 tuổi`):** Chiến sĩ **Tự Vệ Thủ Đô / Trung đoàn Thủ Đô** tại Hàng Đào – Đồng Xuân – Bắc Bộ Phủ.<br/>• **1950 (`23 tuổi`):** Tiểu đội phó/trưởng công kiên **E174** tại Đông Khê.<br/>• **1954 (`27 tuổi`):** **Tổ trưởng Tổ Xung Kích Số 3** (Đại đoàn 316) tại Điện Biên Phủ. | **PLAYABLE POV (Chương 1 — Hà Nội 1946)** → **Squad Leader (Chương 2, 3, 4):** Giọng Bắc bộ trầm khàn, cực kỳ bình tĩnh; không bao giờ hô khẩu hiệu rỗng — chỉ ra lệnh 3–5 từ sắc lạnh. | Trục ký ức sống suốt 9 năm: mang theo vết thương lòng từ sự hy sinh của người đồng đội cảm tử năm 1946 cho tới khoảnh khắc tự tay cắm lá cờ ướt mưa trên đỉnh Đồi A1 sáng 07/05/1954. |
| **`ALLY-02`** | **Bùi Xuân Lợi** | *"Lợi"* — **Thanh Hóa** (con trai thợ mộc nông thôn) | **Sinh 1933/1934:**<br/>• **1946 (`13 tuổi`):** Hậu phương Thanh Hóa — lớn lên trong phong trào nông dân giã gạo nuôi quân & dân công Khu 4.<br/>• **1950 (`17 tuổi`):** Tình nguyện đi dân công rồi gia nhập tổ **công binh đánh bộc phá ống** phá rào Đông Khê.<br/>• **1954 (`20 tuổi`):** **Chiến sĩ Bộc phá / Đột phá lô cốt (*Sapper / Breacher*)** Tổ Xung Kích Số 3 tại Him Lam & Đồi A1. | **Demolition / Breacher (Chương 2, 3, 4):** Nhỏ con, nhanh nhẹn, giọng Bắc Trung Bộ dứt khoát; chuyên bò sát vách hào cắt dây thép gai, đánh bộc phá ống & ném *thủ pháo* vào lỗ châu mai. | Biểu tượng của sức trẻ hậu phương nông thôn: bàn tay con nhà thợ mộc quen cầm đục bào giờ chuyên tháo kíp thuốc nổ đánh mở cửa cho đồng đội xung phong. |
| **`ALLY-03`** | **Đoàn Ngọc Tiến** | *"Tiến"* — **Nghệ An** (con người lái đò, học việc cơ khí ở Hà Nội 1946) | **Sinh 1929:**<br/>• **1946 (`17 tuổi`):** Tự vệ Thành Hà Nội sát cánh cùng Tùng, chuyên bắn giữ cầu thang & mái ngói phố cổ.<br/>• **1950 (`21 tuổi`):** Xạ thủ yểm trợ sườn núi đá Đông Khê.<br/>• **1954 (`24–25 tuổi`):** **Xạ thủ Yểm trợ cánh (*Cover Rifleman*)** Tổ Xung Kích Số 3 tại Điện Biên Phủ. | **Flank Security / Marksman Cover (Chương 1, 2, 3, 4):** Giọng Nghệ An trầm chắc, nhịp thở đều; quan sát vành hố pháo, báo cáo chớp nòng địch và che lưng khi đồng đội thay đạn. | Điểm tựa điềm tĩnh nhất đội — người nhắc Khải buộc chặt dải vải trắng đánh đêm và nhắc lấy khẩu `MAT-49` của địch khi đạn súng trường cạn kiệt. |
| **`ALLY-46`** *(Chỉ Chương 1)* | **Đặng Văn Kiên** | *"Anh Kiên"* — **Hà Nội** (công nhân Nhà máy điện Yên Phụ) | **Sinh 1923 (`23 tuổi` năm 1946):** Thợ máy Nhà máy điện Yên Phụ, tổ trưởng cảm tử phố Hàng Đào – Bắc Bộ Phủ. **Hy sinh** khi ôm **Bom Ba Càng** lao chặn xe thiết giáp M8 Greyhound tại chiến lũy tàu điện để bảo vệ đường rút của thường dân & tổ anh Tùng. | **1946 Quyết Tử Quân (NPC Đồng hành Chương 1):** Trầm lặng, điềm đạm, đôi tay dính dầu máy nhà máy điện. | Gieo hạt giống cảm xúc cho cả 9 năm: sự hy sinh không kịch tính hóa của một người công nhân Hà Nội bình thường vì lời thề *"Quyết tử cho Tổ quốc quyết sinh"*. |

---

### 2.2. Bảng Tiến Hóa Quân Phục, Trang Bị & Nhận Diện Zero-HUD (1946 → 1950 → 1954)

> **CHỈ ĐẠO BẮT BUỘC CHO `photoreal-tech-artist`:** Project: 54 **KHÔNG CÓ** tên nổi (nametag) hay viền xanh/đỏ trên màn hình. Mọi thời kỳ phải tuân thủ tuyệt đối tương phản hình khối (*Silhouette IFF*) & độ nhám vật liệu (*PBR Specular Contrast*) để người chơi nhận diện **Địch – Ta trong `< 250 ms`**!

| Thời Kỳ & Đơn Vị | Mũ / Đội Đầu (Hình Khối Quan Trọng Nhất) | Quân Phục & Trang Bị Thân Trên | Giày Dép & Chân | Vũ Khí Chính Xác Niên Đại | Tương Phản Zero-HUD Với Quân Pháp Cùng Thời Kỳ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1946 — Hà Nội**<br/>*Tự Vệ Thủ Đô / Trung đoàn Thủ Đô* | **Mũ ca-lô vải mềm đính sao vàng nền đỏ** *(hoặc đầu trần buộc khăn vải / mũ phớt dân sự cũ)*. **Bề mặt vải thô siêu nhám (`Roughness 0.88–0.96`).** | **Áo trấn thủ chần bông** (vải chàm tối `#2A313D` hoặc nâu đất `#4A3829`, đường chỉ chần quả trám/sọc dọc không tay mặc ngoài áo sơ mi vải thô), hoặc áo kaki dân sự sờn vai. Khăn quàng cổ len/vải tối màu chống rét mùa đông Bắc Bộ; bao đạn vải khâu tay, dây thắt lưng vải/da cũ. | **Giày vải bata cũ**, dép cao su sơ khai, hoặc đi chân đất quấn xà cạp vải. | `MAS-36` (thu được), `Arisaka Type 38/99` / `Berthier`, tiểu liên `Sten Mk II`, lựu đạn gang/chày quân giới & `OF-37`, dao găm, **Bom Ba Càng** (chống thiết giáp). | **Pháp 1946:** **Mũ sắt tròn `M1` Mỹ hoặc mũ sắt có mào `Adrian M26`** sơn bóng ướt (`Roughness 0.25–0.40`), áo khoác quân phục kaki/ô-liu thuộc địa đồng bộ kèm dây đai da/bạt nặng nề. Hình khối *mũ ca-lô nhọn/phẳng nhám* đối lập hoàn toàn *mũ sắt tròn bóng đèn pha*! |
| **1950 — Đông Khê**<br/>*Chủ Lực Biên Giới (E174 / E209 / E36)* | **Mũ cối ép trơn** bọc vải xanh/kaki hoặc **mũ nan tre đan** phủ vải bạt cài vài nhánh lá rừng Đông Bắc (`Roughness 0.86–0.95`). | **Quân phục vải xanh/kaki nhuộm lá rừng** (xanh úa `#3E4833` đến nâu vàng đất `#5C523B`, hai túi ngực may nổi, phai màu mạnh ở vai do đeo ba lô & bộc phá), bao xe đạn vải bạt đeo chéo ngực, **ống bộc phá tre/tôn** buộc lưng hoặc ôm tay, bi-đông/ống bương. | **Dép cao su (dép lốp cắt từ lốp xe cũ)** quai bắt chéo, ống quần xắn buộc dây rừng/xà cạp vải chống vắt & gai đá vôi. | `MAS-36`, `M1903/K98k`, `Mosin M91/30` (bắt đầu xuất hiện), `Sten Mk II`, `Thompson`, `FM 24/29` (thu được), **Bộc phá ống (*Bangalore*)**, **Thủ pháo**, lựu đạn `OF-37`. | **Lê dương Pháp 1950 (`2/3e REI`):** Mũ sắt tròn **M1** bóng nước sương (hoặc mũ kê-pi trắng chỉ khi trong đồn, đánh nhau đội mũ sắt M1 / mũ vải mềm rộng vành *chapeau de brousse*), quân phục kaki cát sáng hơn `#82765B`, dây đeo đạn hộp vuông & ủng da *brodequins* cổ cao. |
| **1954 — Điện Biên Phủ**<br/>*Đại đoàn 316 / 312 (Him Lam → Đồi A1 → Mường Thanh)* | **Mũ cối vành rộng (`3.5–4.5 cm`) bọc lưới tre đan cài lá ngụy trang khô/ướt (*mũ cối bọc lưới*)** tạo viền hữu cơ phá vỡ hình khối, **siêu nhám (`Roughness 0.85–0.96`, `Metallic 0.0`)**. | **Áo bông / áo kaki vải xanh ô-liu** (`#3D422E`–`#4E4735` khi ướt bùn sét đỏ), bao xe đạn vải ngực (`bao đạn 5 ngăn` Mosin hoặc túi băng PPSh/MAT-49), tấm tăng vải dầu cuộn chéo lưng. **BẮT BUỘC DẢI VẢI TRẮNG ĐÁNH ĐÊM (`6 cm` buộc bắp tay trái + miếng vải dù trắng `10×14 cm` lấm bùn sau gáy mũ/lưng áo — `#C9C3B4`, KHÔNG phát sáng emissive!).** | **Dép cao su râu (*dép lốp*)** đặc trưng (lộ cổ chân thon bết bùn đỏ Tây Bắc), ống quần xắn cao hoặc quấn xà cạp. | **`Mosin-Nagant M44 / Type 53`**, **`PPSh-41`** (băng trống 71v / băng cong 35v), **`MAT-49`** (chiến lợi phẩm chủ lực), **`Thủ pháo / Bộc phá ống`**, `DKZ/Bazooka` (cấp đại đội). | **Quân Liên hiệp Pháp 1954 (`3/13e DBLE`, `5/7e RTA`, `1er BPC`, `6e BPC`, `1er BEP`):** **Mũ sắt tròn `M1 / Modèle 51`** trơn láng ướt mưa bắt tia pháo sáng rực (`Roughness 0.25–0.42`, `Metallic 0.15–0.30` mép tróc sơn) + **áo rằn ri dù *TAP 47/53 tenue léopard*** (sọc ngang xanh rêu–nâu gỉ–kaki) hoặc *Mle 47* kaki sáng + ủng da nặng *brodequins/pataugas* + **KHÔNG CÓ dải vải trắng**. |

---

## 3. Bảng Kiểm Chuẩn Sử Học Cấp Bảo Tàng (Historical Accuracy Checklist)

> Tài liệu này là **cổng kiểm duyệt bắt buộc** cho `photoreal-tech-artist`, `battlefield-level-designer`, `gunplay-ballistics-designer`, `spatial-audio-ux-director` và `fps-qa-performance-auditor` trước khi khóa bất kỳ tài sản 3D, màn chơi hay câu thoại nào.

### 3.1. Cổng Niên Đại Vũ Khí & Khí Tài (Strict Era-Lock Weapon Matrix)

| Vũ Khí / Khí Tài | Cỡ Đạn / Đặc Tính | 1946 (Hà Nội) | 1950 (Đông Khê) | 1954 (ĐBP / A1) | Ghi Chú Kỹ Thuật & Nghệ Thuật Bắt Buộc |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Bom Ba Càng (*Lunge Mine*)** | Đầu nổ lõm 3 chân chạm nổ, cán gỗ `1.5–1.8 m` | **CÓ (Biểu tượng!)** | Không dùng chính | Không | Chỉ dùng ở Chương 1 chống thiết giáp M8/M3; bắt buộc có chốt an toàn kéo tay & 3 chân sắt hàn rõ ràng. |
| **Sten Mk II** | `9×19mm`, băng lắp ngang bên trái (`32v`, `500 RPM`) | **CÓ (Chủ lực 1946)** | Có | Rất hiếm (không dùng làm súng chính 1954) | Thân ống thép hàn thô, báng khung chữ T; tay trái cầm thân ống bọc cách nhiệt (KHÔNG nắm ổ băng gây kẹt đạn!). |
| **MAS-36** | `7.5×54mm French`, khóa nòng trượt, kẹp `5v`, `820 m/s` | **CÓ (Pháp & thu được)** | **CÓ (Pháp & thu được)** | **CÓ (Pháp & thu được)** | Không có khóa an toàn thủ công (*no manual safety* — chi tiết lịch sử thật!), tay kéo khóa nòng cong ngược về trước, lưỡi lê hình kim giấu trong ốp dưới nòng. |
| **Arisaka Type 38/99 / Berthier** | `6.5mm / 7.7mm / 8mm Lebel` | **CÓ (Việt Minh 1946)** | Còn rải rác | Không | Tăng chất đa dạng thô sơ *"có gì đánh nấy"* của Tự vệ Hà Nội 1946. |
| **Bộc Phá Ống (*Bangalore*)** | Ống tre/tôn nhồi TNT nối dài `2–3 m` | Rất hiếm | **CÓ (Biểu tượng!)** | **CÓ (Him Lam / A1)** | Dây cháy chậm + kíp giật; tạo khe hở vật lý xuyên qua hàng rào dây thép gai. |
| **MAT-49** | `9×19mm`, băng `32v` gập ngang được, báng dây thép (`600 RPM`) | **CẤM TUYỆT ĐỐI!** *(Ra đời năm 1949!)* | **CÓ (Lính Pháp mới nhận)** | **CÓ (Chủ lực 2 bên)** | Đặc trưng bậc nhất chiến tranh Đông Dương 1950–1954; không có bộ chọn chế độ bắn ở bản chuẩn Pháp (chỉ Full-Auto, kiểm soát điểm xạ bằng ngón trỏ!). |
| **Mosin-Nagant M44 / Type 53** | `7.62×54mmR`, kẹp `5v`, lưỡi lê gập hông phải, `820 m/s` | **CẤM TUYỆT ĐỐI!** | Bắt đầu rất ít (chủ yếu M91/30) | **CÓ (Chủ lực PAVN 1954)** | Nòng ngắn tạo chớp lửa đầu nòng khổng lồ trong hầm tối & tiếng dội gầm rung micro Bodycam. |
| **PPSh-41 (K-50)** | `7.62×25mm`, băng trống `71v` / băng cong `35v`, `900 RPM` | **CẤM TUYỆT ĐỐI!** | Cấm dùng đại trà | **CÓ (Xung kích 1954)** | Vỏ bọc nòng đục lỗ giải nhiệt đặc trưng, báng gỗ liền, khói thuốc súng cực dày khi bắn liên thanh trong Hầm Ngầm. |
| **FM 24/29** *(Trung liên Pháp)* | `7.5×54mm`, băng lắp đỉnh trên (`25v`) | **CÓ (Pháp)** | **CÓ (Pháp & thu được)** | **CÓ (Pháp)** | Hình khối băng đạn cắm thẳng đứng trên thân súng rất dễ nhận diện qua lỗ châu mai. |
| **OF-37 / Mk 2 & Thủ Pháo** | Lựu đạn nổ hơi mỏng (Pháp) / Khối TNT bọc giấy dầu-vải (Việt Nam) | **CÓ** (+ lựu đạn gang) | **CÓ** | **CÓ** | *OF-37* màu xanh/vàng nhạt thân nhôm mỏng; *Thủ pháo* hình trụ bọc giấy dầu chống ẩm buộc dây gai, kíp giật ma sát. |
| **Khí tài Cơ giới Pháp** | `M8 Greyhound` (6×6), `M3 Half-track`, `M24 Chaffee` (tăng hạng nhẹ) | `M8 Greyhound`, `M3 Half-track`, `Spitfire` | Không quân `B-26 / Hellcat`, xe vận tải RC4 | `M24 Chaffee` (`1er RCC`), `C-47` thả dù, `B-26 / Bearcat`, pháo `105mm` | **Chỉ dùng làm mối đe dọa môi trường/AI/xác cháy lịch sử — KHÔNG làm gameplay lái tăng (tuân thủ Scope Firewall!).** |

### 3.2. Cổng Kiến Trúc, Địa Hình & Đạo Cụ Theo Từng Mặt Trận (`$0` Megascans + Blender)

1. **Mặt Trận Hà Nội 1946 (Chương 1 — Urban Colonial CQB):**
   - **Kiến trúc chuẩn:** Nhà ống phố cổ mặt tiền `3.5–5 m`, tường gạch trần dày `22–33 cm` trát vôi vàng thuộc địa (`#B89C68` ngả ố rêu ẩm), **cửa chớp gỗ lá sách màu xanh lục đậm (`#2C4A3B`)**, mái ngói mũi hài / ngói ta phủ rêu, ban công con tiện bê tông/sắt rèn hoa văn Đông Dương thập niên 1930–1940, nền gạch bông họa tiết cổ hoặc gạch tàu đỏ mòn vẹt.
   - **Biển hiệu phố cổ 1946 (Museum-Grade Signage):** Biển gỗ sơn tay vẽ chữ quốc ngữ kiểu xưa (phông chữ chân phương thời 1940: *"TIỆM MAY HÀNG ĐÀO"*, *"HIỆU THUỐC BẮC"*, *"HÀNG TƠ LỤA"*, biển tên phố xanh nền trắng chữ kiểu Pháp–Việt *"RUE DE LA SOIE — PHỐ HÀNG ĐÀO"*). **TUYỆT ĐỐI CẤM** biển nhựa mica, đèn neon hiện đại, hay phông Arial/Roboto!
   - **Chiến lũy & Đạo cụ kể chuyện:** Lỗ **đục tường gạch vỡ** lộ gạch nung đỏ thô vương vãi vữa trắng; **toa tàu điện bánh sắt Hà Nội** (thân gỗ sơn đỏ/vàng sẫm cũ, ray sắt âm trên mặt đường nhựa/đá dăm ướt mưa phùn); tủ thờ/bàn ghế gỗ kê chắn ngõ; đèn dầu hỏa hoa kỳ & đèn bão; nồi nước chè, mâm đồng bị bỏ lại vội vã trong căn nhà vừa sơ tán.
2. **Mặt Trận Đông Khê 1950 (Chương 2 — Limestone Fortress Night Assault):**
   - **Kiến trúc chuẩn:** **Pháo đài đá cổ (*Citadelle*)** xây bằng đá vôi xanh-xám đẽo thô ghép vữa vôi cát, rêu ẩm bám chân tường, lỗ châu mai khoét hình phễu; tường bao có ụ bao cát bố ướt và dây thép gai xoắn 4 ngạnh mắc trên cọc gỗ rừng.
   - **Địa hình:** Núi đá vôi tai mèo sắc cạnh, dốc cỏ gianh ướt đẫm sương mù đêm thu Cao Bằng, rừng tre nứa ven đường đất đỏ RC4.
3. **Mặt Trận Him Lam & Độc Lập 1954 (Chương 3 — Opening Artillery Storm):**
   - **Kiến trúc chuẩn:** Hầm pháo 105mm đào sâu vào vách núi rừng chằng chống thân gỗ lớn, còn vương dây chão kéo pháo và nêm gỗ chèn bánh; lô cốt nửa chìm nửa nổi ghép gỗ lim, dầm sắt, lớp bê tông thô và 2–3 lớp bao cát bố dày; xác xe tăng **M24 Chaffee** nghiêng mình bốc khói trên sườn bùn Độc Lập.
4. **Mặt Trận Đồi A1 & Hầm De Castries 1954 (Chương 4 — Siege Climax):**
   - **Kiến trúc Đồi A1:** Đỉnh đồi bị hàng vạn quả pháo cày trọc **không còn tán rừng xanh nguyên vẹn** — chỉ còn **đất sét đỏ Tây Bắc (*laterite mud*, `#4A281A` ướt / `#6E3F2B` ẩm)**, giao thông hào chữ chi (`rộng >= 135 cm × sâu 195 cm`) hằn vết cuốc xẻng, vỉ tre lót bùn, **Gốc Cây Đa Cụt (`HERO_BANYAN_STUMP`)**, cửa đường hầm 49m + sọt tre + đèn dầu che ống bơ, và **Hầm Ngầm Đồi A1** (nền gạch vôi vàng dinh thự thuộc địa cũ chống gỗ rừng, đèn bão dầu hỏa treo lắc lư, điện thoại hữu tuyến EE-8/TM-32 đứt dây, vỏ hộp *Ration de Combat* mở bằng khóa xoay).
   - **Kiến trúc Hầm De Castries (Epilogue Mường Thanh):** Cầu sắt ghép Bailey bắc qua sông Nậm Rốm; hầm chỉ huy bán ngầm đặc trưng với **vòm tôn thép gợn sóng bán nguyệt (*tôles métro / Quonset-arch corrugated steel*)** gia cố gỗ nặng, phủ kín bao cát và đất dày phía trên, dài ~20 m × rộng ~8 m, cửa xuống lót bao cát giữa bãi dù tiếp tế trắng/đỏ/xanh tả tơi mắc đầy cọc thép gai.

### 3.3. Chi Tiết Quân Đồn Trú Liên Hiệp Pháp (Disciplined Non-Caricature Accuracy)

Để tránh hoàn toàn lỗi "phản diện hoạt hình", mỗi chương khắc họa đúng đặc trưng quân binh chủng thực tế của Quân đội Liên hiệp Pháp:
- **Chương 1 (Hà Nội 1946):** Lính bộ binh thuộc địa **`6e RIC`** & lực lượng thiết giáp **`2e DB`** — quân phục chỉnh tề hơn so với 1954, trang bị Mỹ viện trợ (`M1 Helmet`, `M1 Carbine` / `MAS-36`, thiết giáp `M8 Greyhound`, `M3 Half-track`). Tác chiến bài bản dựa vào ưu thế cơ giới, gặp lúng túng khi bị đánh du kích từ bên trong các dãy nhà đục tường.
- **Chương 2 (Đông Khê 1950):** Lính Lê dương **`2/3e REI`** — kỷ luật thép, chiến đấu ngoan cường bảo vệ từng góc tường đá pháo đài, gọi pháo và không quân chi viện dồn dập khi hàng rào bị chọc thủng.
- **Chương 3 (Him Lam & Độc Lập 1954):** Lê dương tinh nhuệ **`3/13e DBLE`** (Him Lam — bị choáng váng nặng khi hầm chỉ huy bị pháo 105mm đánh sập đầu trận) và lính Bắc Phi **`5/7e RTA`** (Độc Lập — gan lì trong mưa bùn, chờ viện binh xe tăng `M24 Chaffee` từ Mường Thanh).
- **Chương 4 (Đồi A1 1954):** Lính Dù Thuộc địa **`1er BPC`** (vừa được tung lên thay `6e BPC` đêm 4/5) cùng tàn quân `1er BEP` — kiệt sức, lấm lem bùn đỏ, mặc áo rằn ri dù **`TAP 47/53 tenue léopard`**, mũ sắt `M1 / Modèle 51` bóng nước mưa, thiếu ngủ, hết liên lạc hữu tuyến nhưng vẫn cố thủ từng mét hành lang Hầm Ngầm bằng kỷ luật lính dù.

### 3.4. Bảng Khẩu Lệnh & Liên Lạc Radio Chiến Trường Việt – Pháp (1946–1954)

> **Quy tắc tuyệt đối:** Ngắn gọn (`2–6 từ` dưới làn đạn), thở gấp, khàn đặc khói thuốc súng, đúng từ vựng 1946–1954 (**ZERO** tiếng lóng hiện đại!). Mọi khẩu lệnh tiếng Pháp đều là **tín hiệu chiến thuật Zero-HUD (Audio Telegraph)** qua FMOD + Steam Audio 3D Occlusion.
> *(Lưu ý: Toàn bộ mã `LOC_VI_P0_*`, `LOC_VI_B0..B3_*`, `LOC_VI_TAC_01..20`, `LOC_FR_B1..B3_*`, `LOC_FR_TAC_01..18` của Chương 4 Đồi A1 đã khóa nguyên vẹn trong [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md); dưới đây là bảng mở rộng v2 đồng bộ cho Chương 1, 2, 3 và đoạn kết Mường Thanh!)*

#### A. Chương 1 — Hà Nội (`19/12/1946`, `LOC_V2_CH1_*`)

| `LOC_ID` | Nhân Vật / Nguồn | Bản Gốc (VI / FR) | Phụ Đề EN | Phụ Đề VI | Kênh Âm Thanh / Telegraph |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_V2_CH1_VI_01` | **Đặng Văn Kiên** (`ALLY-46`) | *"Tắt điện rồi! Yên Phụ cắt máy rồi!"* | Power's out! Yên Phụ cut the grid! | Tắt điện rồi! Yên Phụ cắt máy rồi! | Hét khẽ từ cầu thang tối (`20:03`), ngay sau tiếng cầu dao & phố phụt đèn. |
| `LOC_V2_CH1_VI_02` | **Trần Minh Khải** (`Vệ út`, 15t) | *"Anh Tùng! Pháo đài Láng bắn rồi! Xe thiết giáp ra Hàng Đào!"* | Tùng! Láng Fortress fired! Armored car on Hàng Đào! | Anh Tùng! Pháo đài Láng bắn rồi! Xe thiết giáp ra Hàng Đào! | Thở dốc, chui qua lỗ đục tường, tiếng gạch vụn lạo xạo. |
| `LOC_V2_CH1_VI_03` | **Phạm Đình Tùng** (`ALLY-01`) | *"Tránh cửa chớp! Chui lỗ tường sang nhà bên!"* | Off the shutters! Through the wall breach! | Tránh cửa chớp! Chui lỗ tường sang nhà bên! | Quát át tiếng súng máy M8 bắn toác lá sách gỗ. |
| `LOC_V2_CH1_VI_04` | **Đoàn Ngọc Tiến** (`ALLY-03`) | *"Địch phá cửa tầng dưới! Bắn chặn cầu thang!"* | Breaching downstairs! Hold the stairwell! | Địch phá cửa tầng dưới! Bắn chặn cầu thang! | Vang dội cầu thang gỗ nhà ống, âm tắc qua ván sàn. |
| `LOC_V2_CH1_VI_05` | **Đặng Văn Kiên** (`ALLY-46`) | *"Bắn vỡ đèn pha nó đi, Tùng! Để xe đấy cho tôi!"* | Shoot out its headlight, Tùng! That armor's mine! | Bắn vỡ đèn pha nó đi, Tùng! Để xe đấy cho tôi! | Bình tĩnh rợn người bên chiến lũy tàu điện, tiếng chốt Bom Ba Càng. |
| `LOC_V2_CH1_FR_01` | **Thiết Giáp Pháp (`2e DB`)** | *"Projecteur sur les volets! Feu à volonté!"* | Searchlight on the shutters! Fire at will! | Rọi đèn pha vào cửa chớp! Bắn tự do! | **TELEGRAPH:** Báo trước `1.5s` đèn pha lóa trắng & loạt đạn xuyên cửa gỗ! |
| `LOC_V2_CH1_FR_02` | **Lính Pháp (`6e RIC`)** | *"Ils passent par les murs! Fouillez l'étage!"* | They're moving through the walls! Clear upstairs! | Chúng đi xuyên tường! Lục soát tầng trên! | Âm bị chặn qua sàn gỗ — báo địch sắp leo cầu thang hẹp! |
| `LOC_V2_CH1_FR_03` | **Chỉ Huy Xe M8 (Radio/Loa)** | *"Attention! Homme avec charge devant — reculez!"* | Watch out! Man with a charge ahead — reverse! | Coi chừng! Có người ôm bộc phá phía trước — lùi lại! | Hoảng loạn trước khi Bom Ba Càng chạm giáp xe. |

#### B. Chương 2 — Đông Khê (`16–18/9/1950`, `LOC_V2_CH2_*`)

| `LOC_ID` | Nhân Vật / Nguồn | Bản Gốc (VI / FR) | Phụ Đề EN | Phụ Đề VI | Kênh Âm Thanh / Telegraph |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_V2_CH2_VI_01` | **Phạm Đình Tùng** (`ALLY-01`) | *"Sương dày rồi. Lợi, đẩy ống bộc phá sát hàng rào!"* | Fog's thick. Lợi, push the bangalore under the wire! | Sương dày rồi. Lợi, đẩy ống bộc phá sát hàng rào! | Thì thầm sát vách đá vôi ướt sương đêm. |
| `LOC_V2_CH2_VI_02` | **Bùi Xuân Lợi** (`ALLY-02`) | *"Giật kíp rồi! Nằm sát vách đá!"* | Fuse pulled! Flat against the rock! | Giật kíp rồi! Nằm sát vách đá! | Gào gấp, lùi nhanh trước khi ống bộc phá thổi tung dây thép gai. |
| `LOC_V2_CH2_VI_03` | **Đoàn Ngọc Tiến** (`ALLY-03`) | *"Trung liên trên tháp đá! Khải, áp chế góc trên!"* | MG in the stone tower! Khải, suppress high! | Trung liên trên tháp đá! Khải, áp chế góc trên! | Vọng giòn trên sườn núi đá vôi Cao Bằng. |
| `LOC_V2_CH2_FR_01` | **Lê Dương (`2/3e REI` — Radio)** | *"Ici Đông Khê! Brèche dans les barbelés — demandons appui!"* | This is Đông Khê! Breach in the wire — request support! | Đây là Đông Khê! Hàng rào bị chọc thủng — xin chi viện! | Hiệu ứng **radio dã chiến SCR-300** rè nhiễu từ trong pháo đài đá. |
| `LOC_V2_CH2_FR_02` | **Xạ Thủ FM 24/29 (`2/3e REI`)** | *"Chargeur vide! Passez-moi des boîtes!"* | Mag empty! Hand me more mags! | Hết băng rồi! Đưa thêm hộp đạn! | **TELEGRAPH:** Cửa sổ `3.0s` trung liên ngừng bắn để băng qua cửa mở! |

#### C. Chương 3 — Him Lam & Độc Lập (`13–15/3/1954`, `LOC_V2_CH3_*`)

| `LOC_ID` | Nhân Vật / Nguồn | Bản Gốc (VI / FR) | Phụ Đề EN | Phụ Đề VI | Kênh Âm Thanh / Telegraph |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_V2_CH3_VI_01` | **Khẩu Đội Pháo 105mm (E351)** | *"Góc bắn chuẩn! Toàn trận địa — BẮN!"* | Elevation set! All batteries — FIRE! | Góc bắn chuẩn! Toàn trận địa — BẮN! | `17:00, 13/3` — gào át tiếng kim loại khóa nòng pháo 105mm. |
| `LOC_V2_CH3_VI_02` | **Phạm Đình Tùng** (`ALLY-01`) | *"Pháo chuyển làn rồi! Xông qua hàng rào Him Lam!"* | Artillery's lifting! Push through Him Lam wire! | Pháo chuyển làn rồi! Xông qua hàng rào Him Lam! | Hét xuyên màn khói bụi đất đỏ mịt mù. |
| `LOC_V2_CH3_VI_03` | **Bùi Xuân Lợi** (`ALLY-02`) | *"Lô cốt bê tông bên trái! Yểm trợ tôi áp sát cửa hậu!"* | Concrete bunker left! Cover me to the rear door! | Lô cốt bê tông bên trái! Yểm trợ tôi áp sát cửa hậu! | Tiếng mưa lớn Tây Bắc quất vào áo bông & bùn nhão. |
| `LOC_V2_CH3_VI_04` | **Đoàn Ngọc Tiến** (`ALLY-03`) | *"Xe tăng từ Mường Thanh lên! Bắn rụng bộ binh đi kèm!"* | Tanks coming up from Mường Thanh! Strip their infantry! | Xe tăng từ Mường Thanh lên! Bắn rụng bộ binh đi kèm! | Tiếng xích thép `M24 Chaffee` rền rĩ trong sương sáng 15/3. |
| `LOC_V2_CH3_FR_01` | **Hầm Chỉ Huy Béatrice (Radio)** | *"Béatrice sous barrage massif! Le PC est touché!"* | Béatrice under massive barrage! Command bunker hit! | Béatrice trúng bão pháo! Hầm chỉ huy bị đánh trúng! | **Radio rè rít** — phản ánh sự kiện lịch sử hầm chỉ huy `3/13e DBLE` bị trúng pháo 105mm! |
| `LOC_V2_CH3_FR_02` | **Lính Bắc Phi (`5/7e RTA`)** | *"Blindés en appui! Tenez la tranchée!"* | Armor supporting! Hold the trench! | Xe tăng đang lên chi viện! Giữ chặt chiến hào! | Tiếng hô khản đặc trong mưa bùn Đồi Độc Lập. |

#### D. Chương 4 — Mở Rộng Chiều `07/05/1954` Hầm De Castries (`LOC_V2_CH4_*`)
*(Toàn bộ 50+ câu thoại đêm 6/5 – bình minh 7/5 trên Đồi A1 giữ nguyên 1:1 theo [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md)!)*

| `LOC_ID` | Nhân Vật / Nguồn | Bản Gốc (VI / FR) | Phụ Đề EN | Phụ Đề VI | Kênh Âm Thanh / Telegraph |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_V2_CH4_FR_01` | **Radio Mường Thanh (GONO)** | *"Eliane 2 est tombée... Cessez-le-feu général..."* | Eliane 2 has fallen... General ceasefire... | Đồi A1 thất thủ rồi... Ngừng bắn toàn tuyến... | Giọng radio đứt quãng từ chiếc máy vô tuyến hỏng trên bàn Hầm De Castries. |
| `LOC_V2_CH4_VI_01` | **Đoàn Ngọc Tiến** (`ALLY-03`) | *"Cờ trắng trước cửa hầm rồi... Khải, xong thật rồi."* | White flag at the bunker door... Khải, it's really over. | Cờ trắng trước cửa hầm rồi... Khải, xong thật rồi. | `17:30, 07/5` — giọng nhẹ tênh, hết sạch hơi sức, nền gió thổi qua bãi dù Mường Thanh. |
| `LOC_V2_CH4_VI_02` | **Phạm Đình Tùng** (`ALLY-01`) | *"Từ đêm tắt đèn Hà Nội tới giờ... chín năm rồi, anh Kiên ơi..."* | Since the night the lights went out in Hanoi... nine years, Kiên... | Từ đêm tắt đèn Hà Nội tới giờ... chín năm rồi, anh Kiên ơi... | Thì thầm rất khẽ khi nhìn lá cờ tung bay trên nóc hầm Mường Thanh — **khép kín vòng cung cảm xúc 1946–1954 không một câu sáo rỗng!** |

### 3.5. Danh Sách Đen Phản Lịch Sử & Vi Phạm IP (Zero-Tolerance QA Blocker)

Bất kỳ tài sản 3D, khung hình render Cloud GPU hay dòng kịch bản nào chứa mục sau **PHẢI BỊ CHẶN `HOLD (P0)`** ngay lập tức:
1. **Cấm Sai Lệch Niên Đại Vũ Khí:** Tuyệt đối không đặt `MAT-49`, `PPSh-41`, `Mosin M44` vào Chương 1 (1946 Hà Nội); tuyệt đối không xuất hiện `AK-47`, `M16`, ống ngắm `Red-Dot/ACOG`, hay đèn pin chiến thuật gắn ray Picatinny ở bất kỳ chương nào (1946–1954).
2. **Cấm Vật Liệu Hiện Đại:** Không bạt nhựa xanh dương, không can nhựa, không bao tải dứa ni-lông (bắt buộc **bao bố đay thô**), không dây thép gai lưỡi dao kiểu NATO hiện đại (bắt buộc **dây thép gai xoắn 4 ngạnh 1950**), không lon nước ngọt nắp bật, không biển hiệu nhựa/đèn LED ở Hà Nội 1946.
3. **Cấm Rừng Rậm Xanh Mướt Trên Đỉnh Đồi A1 (06/5/1954):** Đỉnh Đồi A1 sau 38 ngày pháo kích phải là đất sét đỏ bị xới nát, gốc cây gãy cháy (`Gốc Cây Đa Cụt`) và tre nứa tơi tả — rừng xanh chỉ nằm trên dãy núi viễn cảnh (*vista*) quanh lòng chảo.
4. **Cấm Giao Diện Kỹ Thuật Số Lạc Quẻ:** Mặc định tắt hoàn toàn chữ `REC / BATTERY / TIMECODE 2024`, cấm crosshair, minimap, hitmarker hay nametag nổi trên đầu đồng đội/địch.
5. **Cấm Xâm Phạm Bản Quyền Thương Mại:** Cấm tuyệt đối mọi chuỗi ký tự, tên nhân vật chính, kịch bản thoại, bố cục màn chơi hoặc tên thương hiệu thuộc bản quyền các sản phẩm giải trí thương mại năm 2011.

---

## 4. Ưu Tiên Tái Dựng Vertical Slice v2 (`78–83%+` Bodycam Photorealism Trên Cloud GPU)

Để bảo vệ **kỷ luật chất lượng "Nhỏ mà Chí mạng"**, ngân sách **`$0.00` Cloud-First (`Kaggle GPU T4 x2` / `UE5.5`)** và mục tiêu đưa điểm đánh giá `bodycam-realism-evaluator` bật vọt ngay lên mốc **`78–83%+`** (trước khi chốt cổng cuối `>= 90%`), **KHÔNG dàn trải xây 4 chương cùng lúc!**

**Project: 54 v2 KHÓA CHẶT ĐÚNG 02 TRÌNH TỰ LỊCH SỬ MŨI NHỌN (2 FLAGSHIP SEQUENCES)** để tái dựng siêu thực **TRƯỚC TIÊN**, trước khi mở rộng sang Chương 2 (Đông Khê 1950) và Chương 3 (Him Lam & Độc Lập 1954):

### 4.1. Hai Trình Tự Mũi Nhọn Tái Dựng Trước Tiên (Wave v2 Priority)

| Thứ Tự Ưu Tiên | Trình Tự Mũi Nhọn (Flagship Sequence) | Tại Sao Phải Dựng Trước Tiên Để Đạt `78–83%+` Bodycam Photorealism? | Thông Số Quang Học & Kể Chuyện Trực Quan Trọng Tâm |
| :--- | :--- | :--- | :--- |
| **ƯU TIÊN #1**<br/>*(Chủ Lực Chương 4 — 1954)* | **Đồi A1 (*Eliane 2*, 20:30 6/5 → Bình Minh 7/5/1954):**<br/>*Hào Đất Đỏ → Hầm Ngầm Gạch Vôi → Khối Bộc Phá 960 kg & Lóa Trắng Bình Minh Mù Sương* | 1. **Đã có trọn bộ hợp đồng 1:1** (`blockout-coordinates.json`, `weapons-1954.json`, `mission-script-hill-a1.md`) — nâng cấp trực tiếp lên chuẩn siêu thực UE5.5 + Kaggle GPU nhanh nhất!<br/>2. **Chứng minh đỉnh cao Ngoại Cảnh Bùn Mưa + Hầm Kín:** Gộp trọn các kỹ thuật khó nhất của *Bodycam* (bùn sét đỏ ướt phản chiếu pháo sáng, tương phản mũ sắt ướt `Roughness 0.25` vs mũ cối bọc lưới `0.90`, đèn bão lắc lư trong Hầm Ngầm `EV -2.0` → bước ra lóa trắng sương bình minh `EV +5.0`, và khoảnh khắc chấn động 960 kg TNT).<br/>3. **Mang tên và linh hồn cốt lõi của `Project: 54`** — đòn bẩy số 1 cho **Steam Demo** & **Epic MegaGrants**. | • **Chuyển pha ánh sáng:** `EV -1.5` (Hào đèn dầu che ống bơ) → `EV +2.5` (Pháo sáng dù) → `EV -2.0` (Hầm Ngầm) → **`EV +5.0` (Lóa trắng rạng sáng 07/05 trong `0.5s`)**.<br/>• **Vật liệu đinh:** Đất sét đỏ Tây Bắc ướt (`#4A281A`), bao cát bố rách, gỗ thông gãy, gạch vôi thuộc địa ẩm mốc, khói thuốc nổ & mưa giọt rìa thấu kính. |
| **ƯU TIÊN #2**<br/>*(Chủ Lực Chương 1 — 1946)* | **Hà Nội — Đêm Toàn Quốc Kháng Chiến (20:03, 19/12/1946):**<br/>*Tắt Đèn Yên Phụ → Nhà Ống Đục Tường Thông Nhà Hàng Đào → Chiến Lũy Tàu Điện & Bom Ba Càng Chặn M8* | 1. **Cực đối lập kiến trúc hoàn hảo với Đồi A1 (Urban Colonial Interior CQB vs. Trench Mud):** Kiến trúc nhà ống tường vôi vàng, cửa chớp gỗ xanh, cầu thang hẹp và lỗ gạch đục tường là **địa hình "ăn ảnh" bậc nhất cho quang học *Unrecord / Bodycam*** — tạo hiệu ứng viral tức thì cho trailer!<br/>2. **Tái sử dụng 65%+ tài sản `$0` từ Đồi A1:** Tường gạch vôi vàng thuộc địa (`PROP_BUNKER_MASONRY` dùng chung cho cả *Hầm Ngầm A1* lẫn *Nhà ống Hàng Đào*!), đèn bão dầu hỏa (`HERO_STORM_LANTERN`), bao cát bố, gỗ vỡ, `MAS-36`, `OF-37` -> đạt chuẩn photoreal `78–83%+` trên Kaggle `GPU T4 x2` mà không phình VRAM (`< 6 GB`) hay Draw Calls (`<= 1,500`)!<br/>3. **Khép vòng cảm xúc 1946 ↔ 1954 ngay trong bản Pitch Demo:** Chỉ cần 2 phân đoạn mũi nhọn này đặt cạnh nhau, người xem cảm nhận lập tức tầm vóc **9 năm lịch sử Việt Nam** (*từ đêm tắt đèn 20:03 Hà Nội 1946 đến bình minh cắm cờ Đồi A1 1954*). | • **Chuyển pha ánh sáng:** `EV +1.0` (Đèn phố cổ 20:02) → **`EV -2.5` (Phụt tắt toàn thành phố 20:03!)** → `EV +3.5` (Đèn pha xe thiết giáp `M8` quét qua khe cửa chớp xanh + lửa cháy chiến lũy tàu điện).<br/>• **Âm học đinh:** Tiếng súng `Sten Mk II / MAS-36` dội đặc quánh trong phòng gạch vôi hẹp + tiếng đạn `.30 cal` xé vỡ cửa chớp gỗ + tiếng xích/lốp thiết giáp ngoài mặt phố qua tường gạch (*Steam Audio Occlusion*). |

### 4.2. Lộ Trình Mở Rộng Có Kỷ Luật (Sau Khi 2 Trình Tự Mũi Nhọn Đạt `>= 78–83%` Realism)

```mermaid
flowchart TD
    G1["GIAI ĐOẠN 1 (NGAY BÂY GIỜ — VERTICAL SLICE V2)<br/>Re-build 2 Flagship Sequences trên Kaggle GPU T4 x2 + UE5.5:<br/>1) Đồi A1 1954 (Hầm Ngầm + 960 kg TNT + Bình Minh)<br/>2) Hà Nội 1946 (20:03 Tắt Đèn + Đục Tường + Bom Ba Càng)"]
    GATE{"DUAL GATE CHECK:<br/>• QA Auditor: VERDICT PASS (0 P0 | 60 FPS | <6GB VRAM)<br/>• Realism Evaluator: >= 78–83% (lên >= 90% bản chốt)"}
    G2["GIAI ĐOẠN 2 (POST-GRANT EXPANSION — STEAM FULL CAMPAIGN)<br/>Mở rộng hoàn chỉnh 2 Chương cầu nối + Epilogue:<br/>3) Chương 2: Đông Khê 1950 (Pháo đài đá & Ống bộc phá)<br/>4) Chương 3: Him Lam & Độc Lập 1954 (Pháo 105mm & M24)<br/>5) Chương 4 Epilogue: Cầu Mường Thanh & Hầm De Castries (17:30, 7/5)"]

    G1 --> GATE
    GATE -- "PASS" --> G2
    GATE -- "HOLD" --> G1
```

---

## 5. Bảng Bàn Giao Hợp Đồng Liên Bộ Phận (V2 Actionable Handoffs)

| Bộ Phận Nhận Lệnh | Đầu Việc Bắt Buộc Để Khớp Kinh Thánh Lịch Sử v2 | Tài Liệu / Ràng Buộc Khóa |
| :--- | :--- | :--- |
| **`photoreal-tech-artist`** | Tái dựng vật liệu & ánh sáng chuẩn bảo tàng cho **Priority #1 (Đồi A1 1954)** và **Priority #2 (Hà Nội 1946)** trên Kaggle `T4 x2` (`<= 2K ORM`, `< 6 GB VRAM`, `<= 1,500 Draw Calls`); dùng chung bộ gạch vôi vàng thuộc địa + đèn bão + bao cát; bảo đảm tương phản PBR mũ cối bọc lưới / mũ ca-lô (`Roughness 0.85–0.96`) vs mũ sắt ướt Pháp (`0.25–0.42`). | Mục 2.2, 3.2 & 3.5 tài liệu này + [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md). |
| **`battlefield-level-designer`** | Giữ nguyên tọa độ chuẩn Đồi A1 (Priority #1); bổ sung blockout chuẩn `cm` cho **Priority #2 — Phố Cổ Hà Nội 1946** (nhà ống mặt tiền `420 cm`, lỗ đục tường thông nhà rộng `100 cm × cao 125 cm`, cửa chớp gỗ xuyên đạn, chiến lũy toa tàu điện `low_cover = 110 cm` chuẩn chống tự bắn tường `Muzzle Z = 132 cm`). | Mục 1.2 (Chương 1 & 4) + [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json). |
| **`gunplay-ballistics-designer`** | Giữ 4 vũ khí khóa 1954 cho Đồi A1 (`Mosin M44`, `MAT-49`, `PPSh-41`, `OF-37/Thủ pháo`); khi mở Priority #2 (Hà Nội 1946) khóa chặt niên đại 1946: **`Sten Mk II` (`365 m/s`, `500 RPM`), `MAS-36` (`820 m/s`), `OF-37` & `Bom Ba Càng` (kịch bản chống M8)** — tuyệt đối không để lọt `MAT-49`/`PPSh-41` vào năm 1946! | Mục 3.1 (Strict Era-Lock Weapon Matrix). |
| **`spatial-audio-ux-director`** | Nạp đồng bộ các `LOC_V2_CH1_*` (đặc biệt sự kiện tắt điện `20:03`, tiếng Pháo đài Láng vọng xa, tiếng súng dội tường gạch nhà ống, và khẩu lệnh xe thiết giáp Pháp) song song bộ `LOC_VI_*`/`LOC_FR_*` Đồi A1 trên FMOD + Steam Audio (`$0`). | Mục 3.4 + [battlefield-callouts-vi-fr.md](file:///d:/projects/game/design/narrative/battlefield-callouts-vi-fr.md). |
| **`fps-qa-performance-auditor` & `bodycam-realism-evaluator`** | Đưa **Mục 3.5 (Danh sách đen phản lịch sử & IP)** thành bài test tự động bắt buộc song song thước đo quang học **`78–83%+` → `>= 90%`** trên cả 2 Flagship Sequences trước khi cho phép mở rộng sang Chương 2 & Chương 3. | Mục 3.5 & Mục 4.2. |
