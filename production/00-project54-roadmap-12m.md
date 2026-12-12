# Project: 54 — Lộ Trình Sản Xuất 12 Tháng & Sổ Cái Hạ Tầng Cloud `$0.00`

> **Studio:** MythForge Interactive (Independent — Vietnam)  
> **Dự án:** **Project: 54** — Photorealistic Historical Tactical First-Person Shooter (**Hill A1 / Eliane 2, Điện Biên Phủ — Tháng 5/1954**)  
> **Chủ sở hữu tài liệu:** `project54-cloud-producer` (Executive Technical Producer & Zero-Cost Cloud DevOps Engineer)  
> **Trạng thái:** **Milestone 1 / Gate G1 `VERDICT: PASS`** → **Milestone 2 Active (In Progress)** | **Quy tắc tài chính:** **`$0.00`** Actual Out-of-Pocket Spend (**Financial Veto**)  
> **Website Showcase (Live HTTPS):** `https://ngrey9.github.io/mythforge-interactive/`

---

## 0. Tuyên Ngôn Phạm Vi, Pháp Lý IP & Quyền Phủ Quyết Tài Chính

1. **Khóa Phạm Vi Vertical Slice 12 Tháng (Zero Scope Creep):**
   - Năm 1 tập trung sản xuất **DUY NHẤT 01 bản chơi thử chất lượng cao dài `10–15 phút`** tái hiện cuộc tấn công vào cụm cứ điểm **Đồi A1 (*Eliane 2*), Điện Biên Phủ — Tháng 5/1954** trong góc nhìn **1954 Raw Combat Lens** (`Harness Bodycam = 142 cm`, `Standing ADS Eye = 165 cm`, `Standing Hipfire Muzzle = 132 cm`).
   - Quy mô khóa cứng: **01 chiến trường mật độ cao** (hệ thống giao thông hào ngập bùn chữ chi → ụ bao cát hỏa điểm → hố bộc phá 960 kg & gốc cây đa cụt → hầm ngầm & đỉnh bình minh) + **4 vũ khí người chơi lịch sử 1954 xác thực** (`WPN_MosinM44`, `WPN_MAT49`, `WPN_PPSh41`, `WPN_OF37_ThuPhao`, cùng `WPN_MAS36` cho địch) + **hệ thống Free-Aim Deadzone & 2nd-Order Spring Recoil** + **Tactical Squad AI (Fire-and-Maneuver)** + **FMOD/Steam Audio không gian** + **Zero-HUD Diegetic UX**.
   - **Cấm tuyệt đối trong Năm 1:** Mở rộng thành chiến dịch nhiều màn, chế độ Multiplayer PvP, hệ thống matchmaking/server trả phí, hoặc cơ chế chế tạo/RPG không phục vụ combat chiến thuật.

2. **An Toàn Bản Quyền & Thương Hiệu 100% (Commercial IP Cleanliness):**
   - **Project: 54** là tài sản trí tuệ nguyên bản (**100% Original IP**) của **MythForge Interactive**, khai thác di sản lịch sử công cộng của Chiến dịch Điện Biên Phủ (1954) và 9 năm Toàn Dân Kháng Chiến (1946–1954).
   - **Cấm tuyệt đối:** Không sử dụng nhãn hiệu, tên nhân vật, kịch bản thoại, bố cục màn chơi hay tài sản đồ họa/âm thanh của bất kỳ tựa game thương mại nào trước đây. Toàn bộ nhân vật, lời thoại chiến trường Việt–Pháp, thiết kế chiến hào và công nghệ đều xây dựng mới 100% — bảo đảm điều kiện pháp lý sạch cho **Epic MegaGrants (`$5K–$75K`)** và **Steam**.

3. **Quyền Phủ Quyết Tài Chính Tuyệt Đối (`$0.00` Financial Veto):**
   - Mọi đề xuất mua phần mềm, asset Fab/Marketplace trả phí, thuê server trả sau, hoặc bấm **Upgrade to Paid Plan** trên AWS đều bị **`project54-cloud-producer` phủ quyết tự động (Instant Veto)**.
   - Mọi tác vụ nặng (bake Cycles 3D, xử lý photogrammetry, render look-dev, chạy unit-test C++20/AI & CI) phải đẩy lên **Kaggle Cloud GPU (`T4 x2`)**, **GitHub Actions CI** và **GitHub Codespaces** nhằm bảo vệ tuổi thọ và nhiệt độ laptop cá nhân (**Ryzen 7 8845H**).

---

## 1. Sổ Cái Hạ Tầng Cloud `$0.00` Zero-Card-Risk (Verified Ledger)

Toàn bộ hạ tầng phát triển, lưu trữ, biên dịch kiểm thử tự động và kết xuất đồ họa GPU được xác thực ở trạng thái **0% rủi ro trừ thẻ**:

| Hạng Mục Công Việc | Nền Tảng & Tài Khoản Đã Xác Thực | Định Mức Miễn Phí (Quota) | Cơ Chế Khóa Rủi Ro Thẻ (`$0.00`) | Chi Phí Thực Tế | Trạng Thái |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **Code C++20 / Python & Dev Container** | **GitHub Codespaces** (`NGrey9/mythforge-interactive`) | **60 giờ/tháng** (2-core Linux container) | Không gắn thẻ thanh toán; Spending Limit khóa cứng **`$0.00` (`Usage blocked`)** | **`$0.00`** | **LOCKED & ACTIVE** |
| **CI/CD Tự Động (`C++20 -Werror`, AI Sim, QA Gate)** | **GitHub Actions CI** (`.github/workflows/ci-project54.yml`) | **Ubuntu Free Tier (`ubuntu-latest`)** — build `src/gameplay` CMake/`ctest`, compile `TacticalAIKernel.cpp`, chạy AI 1,000-tick, `validate_project54_contracts.py` & xác thực `.uproject`/VRAM locks | Không gắn thẻ thanh toán; `timeout-minutes: 15` & `cancel-in-progress: true` chống lãng phí quota | **`$0.00`** | **LIVE (M2)** |
| **Website Studio & Hồ Sơ Grant** | **GitHub Pages** (`https://ngrey9.github.io/mythforge-interactive/`) | Miễn phí vĩnh viễn + **HTTPS** tự động | Không gắn thẻ thanh toán | **`$0.00`** | **LIVE** |
| **Lưu Trữ UE5 Project & Binary Assets** | **Diversion** (`Project-54` — `100 GB` Free Indie UE5 VCS) | **100 GB** Cloud VCS chuyên dụng cho Unreal Engine 5 | Không gắn thẻ thanh toán *(nộp xác nhận Indie Free trước `31/12/2026` để khóa miễn phí lâu dài)* | **`$0.00`** | **ACTIVE (INDIE FREE)** |
| **Cloud GPU 3D, Photoreal Look-Dev & Bake** | **Kaggle Notebooks** (`nhannt910`) *(dự phòng Google Colab Free)* | **`30 giờ GPU/tuần`** NVIDIA **`GPU T4 x2`** (`~1,560 giờ/năm`) + **Internet On** (Phone & Persona verified) | **KHÔNG YÊU CẦU THẺ TÍN DỤNG** — tự động dừng khi chạm giới hạn tuần *(luôn bấm **Stop Session** sau khi chạy Blender)* | **`$0.00`** | **VERIFIED** |
| **Cloud Guardrails, CI Nhẹ & Lưu Trữ Phụ** | **AWS Free Plan** (Account **`213573875173`**, region `ap-southeast-1`) | **`$100.00` Free Plan Credits** (hạn `10/12/2027`, tối đa `$200` qua Free Tier tasks) + Always Free (Lambda, DynamoDB, CloudFormation) | **KHÓA CỨNG AWS FREE PLAN** (`Your free plan account does not get charged`) + **Root MFA** + Stack 5 lớp **`ue5-zero-overage-guardrails` (`CREATE_COMPLETE`)**. **TUYỆT ĐỐI KHÔNG NÂNG CẤP PAID PLAN** | **`$0.00`** | **LOCKED FREE PLAN** |
| **Game Engine, 3D, Animation & Audio** | **Unreal Engine 5.4 / 5.5**, **Blender 4.2+ LTS**, **Fab / Quixel Megascans (Free)**, **Mixamo / Cascadeur Free**, **FMOD Indie Free + Steam Audio (100% Free)**, **Sonniss GDC / Freesound CC0** | 100% Free / Indie Royalty-Free (doanh thu dưới ngưỡng miễn phí) | Không phí bản quyền định kỳ; toàn bộ thư viện âm thanh/asset gắn cờ license CC0 hoặc Free Standard | **`$0.00`** | **VERIFIED** |
| **TỔNG CHI PHÍ THỰC TẾ NĂM 1** | **Full-Stack Production Cloud** | **12 Tháng Vertical Slice** | **5-Layer Guardrails + Hard `$0` Caps** | **`$0.00`** | **COMPLIANT** |

### 1.1. Danh Sách Cấm Tuyệt Đối (Zero-Spend & Hardware Protection Rules)
- **KHÔNG BAO GIỜ** bấm nút *Upgrade to Paid Plan* trên AWS Account `213573875173`.
- **KHÔNG** đăng ký Azure Pay-As-You-Go / Microsoft for Startups hoặc bất kỳ dịch vụ cloud yêu cầu thẻ tự gia hạn trả sau.
- **KHÔNG** đưa asset trả phí vào `art-pipeline/free-megascans-manifest.md` hoặc `design/audio-ui/sfx-manifest.json`.
- **Giao Thức Bảo Vệ Laptop Local (`Ryzen 7 8845H`):**
  1. Toàn bộ Blender Cycles bake, Photoreal Look-Dev 16mm (`generate_hill_a1_photoreal.py`), tạo LOD/UV, xử lý PBR 2K ORM và xuất `hill_a1_greybox.fbx/.glb` chạy 100% trên **Kaggle `GPU T4 x2`** (`/kaggle/working/`).
  2. Toàn bộ biên dịch & chạy bộ kiểm thử C++20 combat/AI kernel (`ctest`) và Python QA chạy tự động trên **GitHub Actions CI** (`.github/workflows/ci-project54.yml`) & **GitHub Codespaces**.
  3. Laptop local chỉ cài **UE5.4 / 5.5 tối giản** để chạy `art-pipeline/ue5-scripts/setup_bodycam_scene.py`, lắp ráp map/blueprint cuối cùng: giữ cứng `r.Streaming.PoolSize=2200`, mặc định Profile B (`11.64 ms / 4.69 GB VRAM`), giới hạn `30 FPS` trong Editor viewport, bật giới hạn TDP mát máy, đồng bộ qua **Diversion 100 GB** để không phình rác trên ổ SSD.

---

## 2. Lộ Trình 12 Tháng — 4 Cột Mốc (M1–M4) & Cổng Chất Lượng (`G1–G4`)

Mục tiêu kỹ thuật bất biến xuyên suốt 12 tháng trên cấu hình mục tiêu (**1080p Quality TSR/FSR**):
- **Frame Time / FPS:** **`<= 16.6 ms` (`60 FPS`)**, `1% Low >= 45 FPS` (không micro-stutter kèm fisheye; Profile B dự kiến `11.64 ms`, Profile A Lumen Showcase `16.04 ms`).
- **VRAM Footprint:** **`<= 6.0 GB VRAM`** (Profile B `4.69 GB`, Profile A `5.46 GB`, khóa cứng `r.Streaming.PoolSize=2200` trong `DefaultEngine.ini`).
- **Scene Draw Calls:** **`<= 1,500 Draw Calls`** (Steady `1,020`, Peak `1,340`).
- **HLSL Bodycam Post-Process Cost:** **`<= 1.2 ms`** (hiện tại `0.84 ms` — Barrel Distortion + independent Chromatic Aberration + Film Grain + Sluggish Auto-Exposure).

```mermaid
flowchart LR
    M1["M1: Tháng 1-3<br/>Pre-Production & Contracts (DONE)"] --> G1{"Gate G1<br/>VERDICT: PASS"}
    G1 -->|PASS| M2["M2: Tháng 4-6<br/>Playable Hill A1 Greybox (ACTIVE)"]
    M2 --> G2{"Gate G2<br/>Anti-Wall-Shoot + Comfort + 60FPS"}
    G2 -->|PASS| M3["M3: Tháng 7-9<br/>Photoreal Art, Optics & Audio"]
    M3 --> G3{"Gate G3<br/>60FPS / <6GB VRAM / <1500 DC"}
    G3 -->|PASS| M4["M4: Tháng 10-12<br/>Vertical Slice Gold & Launch"]
    M4 --> G4{"Gate G4<br/>Gold Audit + $0 Sign-off"}
    G4 -->|PASS| LAUNCH["Epic MegaGrants ($5K-$75K)<br/>& Public / Steam Demo"]
```

### Bảng Chi Tiết 4 Cột Mốc (`M1–M4`) & Cổng Kiểm Định QA (`G1–G4`)

| Cột Mốc & Trạng Thái | Thời Gian | Trọng Tâm Sản Xuất (Hill A1 / Eliane 2 — 1954) | Ngưỡng Kỹ Thuật Bắt Buộc | Cổng Chất Lượng QA (`Gate G1–G4`) |
| :--- | :--- | :--- | :--- | :--- |
| **M1: Pre-Production, Historical & Contract Lock** *(COMPLETED — Gate G1 PASS)* | **Tháng 1 – 3** | • Chốt Creative Vision (*Hill A1, 5/1954*, *1954 Raw Combat Lens*) & Historical Bible (nhân vật & lời thoại Việt–Pháp 100% nguyên bản).<br>• Xuất trọn bộ **Contract-First JSON/cm**: `weapons-1954-hill-a1.json`, `penetration-matrix.json`, `blockout-coordinates.json` (155 primitives, 36 cover nodes), `sfx-manifest.json`, `callout-localization-vi-fr.json` (69 `LOC_ID` đã mở rộng đồng bộ M2).<br>• Hoàn thiện C++20 Combat/Recoil/Ballistics Kernel (`src/gameplay/`) & AI Squad 1,000-tick Simulation (`src/ai/`).<br>• Dựng pipeline Blender 4.2+ `bpy` trên Kaggle `GPU T4 x2` & pivot website Studio. | • **`Harness Bodycam = 142 cm`** (`Standing ADS Eye = 165 cm`, `Standing Hipfire Muzzle = 132 cm`), `LowCover = 105–115 cm`, `TrenchDepth = 195 cm` (`+45 cm` firing step), `Door >= 110 cm` (built `120–140 cm`), `Trench >= 135 cm` (built `150–200 cm`).<br>• Spring damping $\zeta \in [0.55, 1.15]$; ADS deadzone $\le 3.0^\circ <$ Hipfire `8°–14°`. | **`G1` — `VERDICT: PASS` (Wave 3C Final):**<br>• `validate_project54_contracts.py`: `Exit 0` (`7/7 CHECK PASS`, `0 P0`, `0 P1`, `0 P2`).<br>• IP Grep Audit (55 tệp): `0` vi phạm bản quyền/nhãn hiệu.<br>• AI 1,000-tick Sim & Blender `py_compile`: `100% PASS`.<br>• Cloud Ledger: `$0.00` thực chi, AWS Free Plan khóa cứng.<br>• Ký duyệt: `fps-qa-performance-auditor` + `fps-game-director`. |
| **M2: Playable Tactical Greybox & Combat Feel** *(ACTIVE — IN PROGRESS)* | **Tháng 4 – 6** | • Khởi tạo khung UE5.4+ (`ue5-project/Project54/`), GitHub Actions CI C++20 `$0` (`.github/workflows/ci-project54.yml`), script 1-click UE5 scene (`setup_bodycam_scene.py`), pipeline Kaggle Photoreal Look-Dev (`generate_hill_a1_photoreal.py`), và kịch bản nhiệm vụ 1st-Person (`mission-script-hill-a1.md`, `peoples-resistance-authenticity-arc.md`) *(ĐÃ HOÀN THÀNH)*.<br>• Lắp ráp Greybox hoàn chỉnh Đồi A1 trong UE5 (đồng bộ qua Diversion 100 GB): đường hào tiếp cận → hỏa điểm bao cát → hố bộc phá 960 kg → hầm ngầm & đỉnh bình minh.<br>• Tích hợp C++ `Free-Aim Deadzone`, `2nd-Order Spring Recoil`, đạn vật lý xuyên vật cản, Diegetic Mag-Check, `StateTree` + `EQS Cover Scoring` + `Fire-and-Maneuver`, FMOD/Steam Audio prototype & menu **Motion Sickness Accessibility**. | • Playable greybox loop `10–15 phút`.<br>• Greybox perf: `>= 60 FPS (<= 16.6 ms)`, `<= 4.0 GB VRAM`.<br>• Đủ 5 cài đặt P0 chống say sóng/bảo vệ tai: `CameraStabilityMode`, `FisheyeDistortion`, `FOV`, `TinnitusSafeFilter`, `DirectionalSubtitles` + pin độc lập `ChromaticAberrationScale`. | **`G2` — Playable Feel & Comfort Gate:**<br>• Anti-Wall-Shoot Audit trên 100% vị trí cover/bắn đứng & ngồi (`0 P0`, `Harness Bodycam = 142 cm` / `Muzzle = 132 cm`).<br>• GitHub Actions CI C++20 `ctest` xanh `100%`.<br>• NavMesh & AI Stress Test: 68/68 sàn hào liên thông, không kẹt hào, không aimbot xuyên khói/tường, đạn không xuyên `>= 30 cm` bao cát/bê tông.<br>• Playtest nội bộ xác nhận cảm giác súng nặng tay & độ thoải mái camera. |
| **M3: Photoreal Art, Raw Optics & Spatial Audio** *(PLANNED)* | **Tháng 7 – 9** | • Sản xuất & bake toàn bộ modular asset Đồi A1 (bùn ướt, gỗ chống hào, bao cát, dây kẽm gai, bê tông lô cốt vỡ) và 4 vũ khí 1954 trên **Kaggle `GPU T4 x2`** (LOD0–LOD2, texture `<= 2K` ORM-packed) + **Fab/Quixel Megascans Free**.<br>• Tích hợp **HLSL Post-Process 1954 Raw Combat Lens** (`bodycam-1954-raw-lens.hlsl`, `0.84 ms <= 1.2 ms`) với Sluggish Auto-Exposure cho 2 điểm chuyển tối-ra-sáng (`EV +2.5 → -2.0` và `EV -1.8 → +5.0`).<br>• Hoàn thiện **FMOD Indie Free + Steam Audio**: âm súng 5 lớp lịch sử, Acoustic Occlusion tường gạch/hào bùn, Tinnitus & 69 callout Việt–Pháp thô mộc.<br>• Tích hợp Animation (Mixamo/Cascadeur Free). | • **Frame Time:** `<= 16.6 ms` (`60 FPS`), `1% Low >= 45 FPS`.<br>• **VRAM:** `<= 6.0 GB` (`r.Streaming.PoolSize=2200`).<br>• **Draw Calls:** `<= 1,500`.<br>• **Shader Cost:** `<= 1.2 ms`. | **`G3` — Photoreal Perf & Accessibility Gate:**<br>• Telemetry capture 15 phút trên toàn map Đồi A1 đạt 100% 4 ngưỡng hiệu năng (`0 P0`).<br>• Blind Motion Sickness Playtest: `>= 90%` phiên chơi thoải mái với Comfort preset, không stutter.<br>• Zero-HUD Playability Test: đọc được đạn, hướng bắn và mục tiêu hoàn toàn diegetic. |
| **M4: Vertical Slice Gold, MegaGrants & Demo Launch** *(PLANNED)* | **Tháng 10 – 12** | • Feature Freeze (đầu Tháng 10), biên dịch PSO cache loại bỏ shader compilation stutter, cân bằng độ khó trận đánh `10–15 phút`.<br>• Quay **4K Raw Uncut Gameplay Showcase (2–3 phút)** + **Technical Breakdown Reel (90 giây)**.<br>• Nộp hồ sơ **Epic MegaGrants (`$5,000–$75,000`)** kèm lộ trình 5 chương Toàn Dân Kháng Chiến (`peoples-resistance-authenticity-arc.md`).<br>• Phát hành bản **Playable Vertical Slice Demo** & khởi động chiến dịch **Steam Demo / Coming Soon**. | • `0 P0 Blocker`, `0` Crash trong 10 lượt chơi liên tiếp.<br>• Giữ cứng `<= 16.6 ms`, `<= 6.0 GB VRAM`, `<= 1,500 Draw Calls`.<br>• Tổng chi thực tế Năm 1: **`$0.00`**. | **`G4` — Vertical Slice Gold & Grant Gate:**<br>• Final Commercial IP & License Clearance Audit (`PASS`).<br>• Final `$0.00` Cloud Ledger Audit (`PASS`).<br>• Đủ bộ hồ sơ Epic MegaGrants & Public Demo Build được QA ký phát hành (`VERDICT: PASS`). |

---

## 3. Kế Hoạch Đóng Gói Epic MegaGrants (`$5K–$75K`) & Steam Demo (Tháng 10–12)

### 3.1. Lộ Trình 3 Tháng Nước Rút (M4)
- **Tháng 10 — Gold Polish & Capture:**
  - Khóa toàn bộ tính năng; hoàn tất PSO precaching (`r.ShaderPipelineCache.Enabled=1`, đảm bảo `1% Low >= 45 FPS` ngay lần chạy đầu tiên).
  - Đóng gói bản build Windows Shipping độc lập (dung lượng gọn, kiểm tra sạch trên máy 8 GB VRAM).
  - Ghi hình **01 video Gameplay 4K/60FPS uncut (2–3 phút)** thể hiện trọn vẹn chuỗi cảm xúc: phút mở màn dân công tiếp cơm/đạn trong hào bùn → đấu súng Free-Aim qua ụ bao cát → bộc phá 960 kg TNT → đột nhập *Hầm Ngầm* & lóa sáng bình minh *Eliane 2*.
  - Ghi hình **01 Tech Breakdown (90 giây)** chứng minh năng lực kỹ thuật UE5: HLSL Raw Combat Lens shader (`0.84 ms <= 1.2 ms`), C++20 physical ballistics/penetration, Steam Audio occlusion, và quy trình Cloud-Native `$0` trên Kaggle T4 x2 + GitHub Actions/Codespaces + Diversion.
- **Tháng 11 — Nộp Hồ Sơ Epic MegaGrants (`$5,000 – $75,000`):**
  - Bộ hồ sơ nộp cổng Epic MegaGrants gồm 5 tài liệu chuẩn:
    1. **Playable Windows Vertical Slice Build** (link tải trực tiếp không cần login phức tạp).
    2. **Live Studio Showcase Website:** `https://ngrey9.github.io/mythforge-interactive/` (HTTPS, minh bạch roadmap & công nghệ UE5).
    3. **Pitch Deck & Executive Budget (10–12 trang):** Đề xuất mức tài trợ trọng tâm **`$25,000 – $50,000`** (trong khung `$5K–$75K`), phân bổ minh bạch sau khi nhận tài trợ: *(a)* Workstation GPU chuyên dụng để đẩy nhanh sản xuất 5 chương chiến dịch chính, *(b)* Thu âm súng/foley & diễn viên lồng tiếng Việt–Pháp bản địa, *(c)* Freelance Character Artist/Animator, *(d)* Phí phát hành & kiểm thử Steam/Localization.
    4. **IP & Historical Cleanliness Statement:** Xác nhận 100% nguyên bản, dựa trên lịch sử công cộng 1946–1954, không vi phạm nhãn hiệu bên thứ ba.
    5. **Proof of Execution:** Báo cáo chứng minh đội ngũ đã hoàn thành bản Vertical Slice chuẩn photoreal 60 FPS với chi phí thực tế Năm 1 = **`$0.00`** — tối đa hóa chỉ số tin cậy (Execution-to-Capital Ratio) với hội đồng thẩm định Epic.
- **Tháng 12 — Phát Hành Demo Công Khai & Lộ Trình Steam Demo:**
  - **Phát hành ngay ở mức `$0.00`:** Tung bản **Playable Vertical Slice Demo** miễn phí trên **itch.io** & **GitHub Releases** kèm biểu mẫu thu thập telemetry hiệu năng và mức độ thoải mái Motion Sickness từ cộng đồng FPS chiến thuật.
  - **Triển khai Steam Coming Soon & Steam Demo:** Hoàn tất toàn bộ Steam Store Assets (Capsule Art render từ Kaggle Blender GPU, Trailer, Screenshots, Mô tả song ngữ Việt–Anh).
  - **Kỷ luật tài chính đối với phí Steam Direct (`$100`):** Nhằm bảo toàn tuyệt đối quy tắc **`$0.00` out-of-pocket** trong Năm 1, khoản phí đăng ký Steam Direct (`$100`) được đánh dấu là **Post-Grant Activation Trigger** (ưu tiên chi từ quỹ Epic MegaGrants hoặc đối tác phát hành sau Gate G4; chỉ thực hiện sớm nếu Founder phê duyệt ngoại lệ riêng bằng văn bản ngoài ngân sách Cloud).

---

## 4. Nhật Ký Thực Thi Sprint 1–2 (Milestone 1 — `GATE G1 PASS`) & Tiến Độ Milestone 2

### 4.1. Sprint 1 (Milestone 1 — Wave 1A & 1B): **100% COMPLETED**

| Ticket | Wave | Subagent Owner | Primary Skill(s) | Upstream Dep | Target File Path(s) (Canonical Locked) | Exit Criteria / Trạng Thái |
| :--- | :---: | :--- | :--- | :---: | :--- | :--- |
| **P54-101** | **1A** | `fps-game-director` | `bodycam-fps-production-pipeline`, `indochina-1946-1954-historical-accuracy` | — | `design/vision/00-vision-pillars.md`, `design/vision/01-master-gdd.md` | **DONE** — Khóa phạm vi 10–15 phút, 0 scope creep, 0 nhãn hiệu bên thứ ba. |
| **P54-102** | **1A** | `historical-narrative-director` | `indochina-1946-1954-historical-accuracy` | `P54-101` | `design/narrative/historical-brief.md`, `design/narrative/squad-roster-original.md`, `design/narrative/battlefield-callouts-vi-fr.md`, `design/narrative/environmental-props-authenticity.md` | **DONE** — 100% nhân vật & 69 câu thoại Việt–Pháp nguyên bản khớp sử liệu 1954 (62 bản M1 + 7 bản mở rộng M2). |
| **P54-103** | **1A** | `project54-cloud-producer` | `bodycam-fps-production-pipeline` | `P54-101` | `production/00-project54-roadmap-12m.md`, `cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md`, `docs/index.html`, `README.md` | **DONE** — Website & tài liệu sạch 100% IP; AWS `213573875173` giữ Free Plan; `$0.00` ledger hoàn chỉnh. |
| **P54-104** | **1B** | `gunplay-ballistics-designer` | `bodycam-optics-and-freeaim-feel`, `indochina-1946-1954-historical-accuracy` | `P54-101`, `P54-102` | `design/gunplay/gunplay-bible.md`, `design/gunplay/data/weapons-1954-hill-a1.json`, `design/gunplay/data/penetration-matrix.json` | **DONE** — 5/5 vũ khí đạt $\zeta \in [0.675, 0.850]$ & ổn định Schur-Cohn; bao cát ướt `>= 30 cm` & bê tông chặn 100% đạn bộ binh. |
| **P54-105** | **1B** | `battlefield-level-designer` | `tactical-cqb-trench-level-design` | `P54-101`, `P54-102` | `design/levels/01-hill-a1-trench-layout.md`, `design/levels/spatial-metrics.md`, `design/levels/blockout-coordinates.json` | **DONE** — `Harness Bodycam = 142 cm`, `Standing Muzzle = 132 cm`, `LowCover = 105–115 cm` (27/27 PASS), `TrenchDepth = 195 cm` (`+45 cm` step), `Door = 120–140 cm >= 110 cm`, `Trench = 150–220 cm >= 135 cm`, 68/68 sàn BFS liên thông (`max_step = 40 cm <= 46 cm`). |
| **P54-106** | **1B** | `spatial-audio-ux-director` | `bodycam-spatial-audio-and-diegetic-ux` | `P54-102`, `P54-104` | `design/audio-ui/audio-architecture-fmod-steamaudio.md`, `design/audio-ui/diegetic-ux-and-accessibility.md`, `design/audio-ui/sfx-manifest.json`, `design/audio-ui/callout-localization-vi-fr.json`, `design/audio-ui/overlay-and-menu-prototype.html` | **DONE** — 100% nguồn SFX CC0/Free; 5/5 fire events & 69/69 `LOC_ID` khớp 100%; đủ 5/5 cài đặt P0 Comfort. |

### 4.2. Sprint 2 (Milestone 1 — Wave 2, Wave 3 & Gate G1 Sign-Off): **100% COMPLETED (`VERDICT: PASS`)**

| Ticket | Wave | Subagent Owner | Primary Skill(s) | Upstream Dep | Target File Path(s) (Canonical Locked) | Exit Criteria / Trạng Thái |
| :--- | :---: | :--- | :--- | :---: | :--- | :--- |
| **P54-201** | **2** | `fps-gameplay-programmer` | `bodycam-optics-and-freeaim-feel`, `ue5-fps-cpp-architecture` | `P54-104`, `P54-105`, `P54-106` | `src/gameplay/CMakeLists.txt`, `src/gameplay/core/*` (`BallisticsSolver`, `FreeAimController`, `SpringRecoilSolver`, `HealthSuppression`, `WeaponStateMachine`, `JsonDataLoader`), `src/gameplay/ue5/*` (`BodycamCharacter.h`, `WeaponDataAsset.h`, `BallisticProjectile.h`, `Project54AudioRouter.h`), `src/gameplay/tests/test_gameplay_core.cpp` | **DONE** — Thuần C++20 decoupled, khớp chuẩn `Harness Bodycam = 142 cm` & 5/5 cài đặt P0 Comfort; tích hợp build/ctest tự động vào CI M2. |
| **P54-202** | **2** | `tactical-ai-programmer` | `tactical-squad-ai-and-cover` | `P54-105`, `P54-106` | `src/ai/core/TacticalAIKernel.h`, `src/ai/core/TacticalAIKernel.cpp`, `src/ai/ue5/HillA1StateTreeAdapters.h`, `src/ai/tests/simulate_hill_a1_1000_ticks.py` | **DONE** — 1,000-tick headless sim **100% PASS** (`0` cover oscillation, `0` friendly-fire cone violation, `7/7` grenade evasion, `0` wallhack). |
| **P54-203** | **2** | `photoreal-tech-artist` | `bodycam-optics-and-freeaim-feel`, `kaggle-cloud-photogrammetry-pipeline` | `P54-105`, `P54-106` | `art-pipeline/art-bible-hill-a1.md`, `art-pipeline/performance-budgets.md`, `art-pipeline/free-megascans-manifest.md`, `art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl`, `art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md`, `art-pipeline/blender-scripts/generate_hill_a1_greybox.py`, `art-pipeline/kaggle-notebooks/project54_kaggle_hill_a1_gpu.ipynb` | **DONE** — Post-Process `0.84 ms <= 1.2 ms` (đủ pin `DistortionStrength` & `ChromaticAberrationScale`); Profile B `4.69 GB` / Profile A `5.46 GB <= 6.0 GB VRAM`; `1,340 <= 1,500 Draw Calls`; 4/4 camera Look-Dev `CLEAR`. |
| **P54-301** | **3** | `fps-qa-performance-auditor` | `fps-qa-motion-sickness-and-perf-audit` | `P54-101`..`P54-203` | `qa/automated-checks/validate_project54_contracts.py`, `qa/audit-reports/M1-wave3-qa-audit.md`, `qa/milestone-signoffs.md` | **DONE (`VERDICT: PASS`)** — Exit Code `0`, **7/7 CHECK PASS**, `0 P0`, `0 P1` tự động sau Wave 3C post-remediation. |
| **P54-401** | **4** | `project54-cloud-producer` | `bodycam-fps-production-pipeline` | `P54-301` | `production/00-project54-roadmap-12m.md`, `cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md` | **DONE** — Tổng hợp Gate G1 `PASS`, xác nhận `$0.00` Cloud Ledger, mở khóa Milestone 2. |

---

### 4.3. Nhật Ký Tiến Độ Milestone 2 (Playable Tactical Greybox & Photoreal Pipeline — Active Log)

Các hạng mục nền tảng trọng yếu của **Milestone 2** đã được bàn giao sạch vào kho mã nguồn ở mức chi phí **`$0.00`**:

| Ticket M2 | Subagent Owner | Required Skill(s) | Upstream Dep | Delivered File Path(s) | Exit Criteria Đã Xác Minh | Trạng Thái |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| **P54-M2-01** | `fps-gameplay-programmer` | `ue5-fps-cpp-architecture`, `bodycam-optics-and-freeaim-feel` | `Gate G1 PASS`, `P54-201` | `ue5-project/Project54/` (`Project54.uproject`, `Config/DefaultEngine.ini`, `DefaultGame.ini`, `DefaultInput.ini`, `DefaultScalability.ini`, `Source/Project54.Target.cs`, `Project54Editor.Target.cs`, `Source/Project54/Project54.Build.cs`, `Project54.h`, `Project54.cpp`) | Khung dự án **UE5.4+** hợp lệ JSON (`FileVersion: 3`), bật đủ 6 plugin miễn phí (`EnhancedInput`, `StateTree`, `GameplayStateTree`, `Niagara`, `SteamAudio`, `PythonScriptPlugin`), khóa cứng `r.Streaming.PoolSize=2200`, `r.Streaming.LimitPoolSizeToVRAM=1`, `r.Shadow.Virtual.MaxPhysicalPages=1536`, `r.ShaderPipelineCache.Enabled=1`, và `AutoExposure.ExtendDefaultLuminanceRange=True`. | **`DONE`** |
| **P54-M2-02** | `project54-cloud-producer` + `fps-gameplay-programmer` + `tactical-ai-programmer` | `bodycam-fps-production-pipeline`, `ue5-fps-cpp-architecture` | `P54-201`, `P54-202`, `P54-M2-01` | `.github/workflows/ci-project54.yml` | Pipeline **GitHub Actions CI `$0` Free Tier (`ubuntu-latest`)** biên dịch `src/gameplay` với `g++ -Wall -Wextra -Werror -Wpedantic` + chạy `ctest`, biên dịch `src/ai/core/TacticalAIKernel.cpp`, chạy `simulate_hill_a1_1000_ticks.py`, chạy `validate_project54_contracts.py`, kiểm tra `py_compile` Blender & xác thực `.uproject`/VRAM locks (khắc phục dứt điểm `P1-05`). | **`DONE`** |
| **P54-M2-03** | `photoreal-tech-artist` | `bodycam-optics-and-freeaim-feel`, `kaggle-cloud-photogrammetry-pipeline` | `P54-203`, `P54-M2-01` | `art-pipeline/ue5-scripts/setup_bodycam_scene.py` | Script tự động hóa **1-Click UE5.4+ Editor** (100% idempotent): tạo `MPC_BodycamOptics` & `MPC_HillA1_Weather`, sinh texture mask mưa/bùn `512×512`, dựng `M_PP_Bodycam1954RawLens` tiêm HLSL thực từ `bodycam-1954-raw-lens.hlsl`, cấu hình `PPV_HillA1_GlobalOptics` (`MinEV -2.0 / MaxEV +5.5 / SpeedUp 1.8 / SpeedDown 0.9`), hệ thống ánh sáng gió mùa/pháo sáng `2600K`/đèn bão `2000K` và auto-import `hill_a1_greybox.fbx` (155 primitives). | **`DONE`** |
| **P54-M2-04** | `photoreal-tech-artist` | `kaggle-cloud-photogrammetry-pipeline`, `bodycam-optics-and-freeaim-feel` | `P54-105`, `P54-203` | `art-pipeline/blender-scripts/generate_hill_a1_photoreal.py` | Pipeline **Blender 4.2.3+ LTS Headless Cycles CUDA** chạy trên **Kaggle `GPU T4 x2`**: xuất `hill_a1_greybox.glb/.fbx` sạch từ 155 primitives rồi nâng cấp Photoreal Look-Dev (bùn sét đỏ ướt, bao cát, gốc cây đa cụt, gạch thực dân vỡ, sương mù gió mùa, Compositor 16mm Raw Lens) và render 4 camera Look-Dev chuẩn **`142 cm AGL`** không cản tia. | **`DONE`** |
| **P54-M2-05** | `historical-narrative-director` | `indochina-1946-1954-historical-accuracy` | `P54-102`, `P54-105`, `P54-106` | `design/narrative/mission-script-hill-a1.md` | Kịch bản nhiệm vụ **100% 1st-Person Continuous (`00:00–14:30` + Pre-Roll `-00:30–00:00`, zero cắt cảnh tách góc máy)** ở chuẩn `Harness Bodycam = 142 cm`, đồng bộ 1:1 `LOC_ID`, tọa độ/vùng `LZ_*` với `blockout-coordinates.json` và 4 vũ khí khóa; 100% IP gốc sạch. | **`DONE`** |
| **P54-M2-06** | `historical-narrative-director` | `indochina-1946-1954-historical-accuracy` | `P54-102`, `P54-M2-05` | `design/narrative/peoples-resistance-authenticity-arc.md` | Trục xương sống lịch sử 9 năm Toàn Dân Kháng Chiến (1946–1954: Dân công hỏa tuyến, Xe đạp thồ, TNXP, Công binh đào hầm 49m), bảo toàn tuyệt đối **Vertical Slice Firewall Năm 1 (`$0.00`)** đồng thời định hình khung 5 chương chiến dịch cho hồ sơ **Epic MegaGrants**. | **`DONE`** |
| **P54-M2-07** | `project54-cloud-producer` | `bodycam-fps-production-pipeline` | `P54-301` (`M1-wave3-qa-audit.md`) | `cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md`, `production/00-project54-roadmap-12m.md` | Đóng triệt để `P2-05` (dọn sạch tham chiếu tiền-pivot, khóa 100% sang **Project: 54** UE5.4/5.5 + Kaggle + Codespaces + GitHub Actions CI + Diversion + AWS Free Plan) và `P2-06` (đồng bộ `Harness Bodycam = 142 cm` & 5 tên tệp JSON hợp đồng chuẩn). | **`DONE`** |

---

## 5. Nhịp Điều Hành & Kiểm Toán Cloud Hằng Tuần

Mỗi cuối tuần (Thứ Sáu), `project54-cloud-producer` rà soát nhanh 5 chỉ số sống còn (< 10 phút):
1. **GitHub Codespaces & Actions (`NGrey9/mythforge-interactive`):** Xác nhận Codespaces `< 50 / 60 giờ/tháng`, Spending Limit = **`$0.00` (`Usage blocked`)**, và workflow `.github/workflows/ci-project54.yml` xanh 100%.
2. **Kaggle (`nhannt910`):** Ghi nhận số giờ đã dùng trong hạn mức **`30 giờ GPU/tuần`**; gom batch render Blender (`generate_hill_a1_photoreal.py`) vào các phiên tập trung, luôn lưu output ra `/kaggle/working/` và bấm **Stop Session** ngay sau khi hoàn tất.
3. **Diversion (`Project-54` — `100 GB`):** Kiểm tra dung lượng lưu trữ `< 80 GB`, dọn bản bake trung gian thừa, theo dõi hạn xác nhận **Indie Free trước `31/12/2026`**.
4. **AWS (`213573875173`):** Kiểm tra trạng thái Billing = **`$0.00`**, Plan = **AWS Free Plan**, kiểm tra SNS alert từ `ue5-zero-overage-guardrails` (không có EC2 chạy ngầm).
5. **Automated QA Contract Gate:** Chạy `python qa/automated-checks/validate_project54_contracts.py` xác nhận `VERDICT: PASS`, `0` vi phạm IP và `$0.00` drift.
