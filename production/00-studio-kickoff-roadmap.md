# Project: Iron Staff — Milestone 0 Studio Kickoff & Zero-Cost Production Roadmap

> **Studio:** MythForge Interactive  
> **Dự án:** Project: Iron Staff (Eastern Dark-Fantasy Action RPG — 12-Month Playable Vertical Slice)  
> **Owner:** `cloud-devops-producer` (Executive Technical Producer & Zero-Cost Cloud DevOps Engineer)  
> **Trạng thái:** `MILESTONE 0 ACTIVE` | **Chi phí thực tế:** `$0.00` | **Ngày khóa baseline:** `2026-12-12`  
> **Mục tiêu tối thượng (12 tháng):** 01 bản **Playable Vertical Slice** chuẩn AAA dài **10–15 phút** (1 Shrine Approach + 1 Core Martial Combat Loop + 1 Guardian Boss Fight 2-Phase) đạt chuẩn nộp **Epic MegaGrants ($5,000 – $75,000)** & **Steam Demo**, giữ cứng **$0.00 tiền túi** và bảo vệ tuyệt đối laptop cá nhân (`Ryzen 7 8845H / 16 GB soldered RAM / iGPU 780M`).

---

## 1. Verified $0 Cloud Infrastructure Ledger & Zero-Risk Governance

Mọi hạ tầng phát triển đã được kiểm toán theo nguyên tắc **Zero Card Risk** (tham chiếu `cloud-zero-risk/ZERO_RISK_CLOUD_PLAYBOOK.md` và `aws-guardrails/README.md`).

### 1.1 Sổ Cái Hạ Tầng Cloud Đã Xác Minh (Verified Cloud Ledger)

| Nền tảng / Tài khoản | Vai trò sản xuất | Định mức miễn phí đã xác minh | Cơ chế khóa chi phí `$0.00` & Trạng thái | Chi phí thực tế |
| :--- | :--- | :--- | :--- | :---: |
| **GitHub** (`NGrey9/mythforge-interactive`) — **Codespaces** | IDE Cloud cho C++ / Python 3.12 / AWS CLI / Git LFS / Automated QA Tests (`.devcontainer/devcontainer.json`) | **60 giờ/tháng** (2-core) + 15 GB storage | Spending Limit khóa cứng **`$0.00` (Usage Blocked)**, **không gắn thẻ thanh toán**. Hết quota tự dừng. | `$0.00` |
| **GitHub Pages** (`https://ngrey9.github.io/mythforge-interactive/`) | Website studio công khai, Devlog, hồ sơ Pitch **Epic MegaGrants** & **AWS Activate** (`docs/`) | **Miễn phí vĩnh viễn** (HTTPS Live) | Không gắn thẻ thanh toán. Đã cấu hình sẵn `docs/index.html` & `docs/styles.css`. | `$0.00` |
| **Diversion** (`Project-Iron-Staff`) | Cloud VCS chuyên dụng cho Unreal Engine 5 project & binary 3D/Audio assets | **100 GB Cloud Free Indie** | **Không gắn thẻ thanh toán**. *(Lưu ý deadline: xác nhận đăng ký gói Indie Free vĩnh viễn trước `2026-12-31`)* | `$0.00` |
| **Kaggle Notebooks** (`nhannt910`) | Cloud GPU 3D Pipeline: Headless Blender `4.2.3` Cycles CUDA baking, LOD decimation, UV unwrap, AI mesh/PBR texture, 4K Trailer render (`cloud-zero-risk/kaggle_blender_gpu_render.ipynb`) | **30 giờ/tuần** NVIDIA **`GPU T4 x2`** (~1,560 giờ GPU/năm) + **`Internet On`** | **Không yêu cầu thẻ tín dụng** — hết quota tuần tự ngắt. **SOP bắt buộc:** Tắt session (*Stop Session*) ngay lập tức sau mỗi lần chạy batch. | `$0.00` |
| **AWS** (`Account ID: 213573875173`) | Học Cloud, CI nhẹ, Backend nhẹ (Lambda/DynamoDB Always Free), dự phòng Cloud Workstation sau khi có tài trợ | **AWS Free Plan** với **`$100.00` Credits** (hạn `2027-12-10`, có thể mở rộng thêm `+$100` Free Tier tasks = `$200` không cần thẻ trả sau) | **Khóa cứng ở AWS Free Plan** (*tuyệt đối KHÔNG nâng cấp Paid Plan nếu không có phê duyệt bằng văn bản của Founder*). **Root MFA: BẬT**. CloudFormation Stack **`ue5-zero-overage-guardrails`: `CREATE_COMPLETE`** tại `ap-southeast-1` (Singapore). | `$0.00` |

### 1.2 Kiểm Toán 5 Lớp Khóa Chi Phí AWS (`ue5-zero-overage-guardrails` — `ap-southeast-1`)

Tham chiếu cấu hình triển khai từ `aws-guardrails/cloudformation-zero-overage.yaml` và `aws-guardrails/windows-idle-shutdown.ps1`:

| Lớp bảo vệ | Thành phần AWS triển khai | Ngưỡng kích hoạt / Quy tắc | Trạng thái |
| :--- | :--- | :--- | :--- |
| **Lớp 0 — Account Plan Lock** | AWS Free Plan + Root MFA | Tài khoản ở chế độ Free Plan (AWS chặn trừ thẻ), Root MFA đã bật | `ACTIVE` |
| **Lớp 1 — AWS Budgets & Auto-Freeze** | `Annual-Gross-Cap` (`$80` default / `$100` credits, `IncludeCredit: false`), `Monthly-Gross-Pacing` (`$15/tháng`), `Emergency-Net-1USD` (`$1`, `IncludeCredit: true`) | Tự động gắn `UE5EmergencyFreezePolicy` chặn toàn bộ `ec2:RunInstances`, `ec2:StartInstances`, `ec2:CreateVolume` khi chạm ngưỡng | `CREATE_COMPLETE` |
| **Lớp 2 — Realtime Lambda Watchdog** | `UE5AutoShutdownWatchdog` (`python3.12`) + EventBridge `SessionCheck30Min` (`rate(30 minutes)`) + `NightlyCurfew` (`16:30 UTC` = `23:30 GMT+7`) | Dừng cưỡng bức EC2 nếu uptime `>= 3h`, sai whitelist instance (`g5.2xlarge`, `g4dn.2xlarge`, `g4dn.xlarge`, `t3.micro`), hoặc chạm `23:30 GMT+7` hàng đêm + báo SNS | `CREATE_COMPLETE` |
| **Lớp 3 — Guest OS Idle Shutdown** | `aws-guardrails/windows-idle-shutdown.ps1` (Task Scheduler mỗi 10 phút) | Tự tắt Windows EC2 nếu không thao tác `>= 25 phút` và CPU `< 15%` *(áp dụng ngay nếu kích hoạt Cloud Workstation sau Grant)* | `READY` |
| **Lớp 4 — Storage Hygiene** | Chính sách EBS & Diversion Offload | Giới hạn cứng EBS `<= 300 GB`; đẩy toàn bộ binary lên Diversion `100 GB` Free thay vì giữ EBS đắt tiền | `ENFORCED` |
| **Lớp 5 — IAM Least-Privilege** | IAM User `ue5-cloud-dev` + `UE5DeveloperGuardrailPolicy` | Khóa cứng duy nhất region `ap-southeast-1`; **Explicit Deny** toàn bộ bẫy chi phí 24/7 (`NAT Gateway`, `Elastic IP`, `RDS`, `ELB`, `EKS`, `SageMaker`, `Redshift`, `OpenSearch`, GPU `p4/p5`) | `CREATE_COMPLETE` |

### 1.3 Stack Công Cụ & Asset Miễn Phí Được Phê Duyệt vs. Danh Sách Cấm Tuyệt Đối (Veto List)

| Danh mục | Công cụ / Nguồn được phê duyệt (`$0` & Sạch bản quyền thương mại) | Danh sách CẤM / VETO tuyệt đối |
| :--- | :--- | :--- |
| **Game Engine** | **Unreal Engine 5** (chế độ tối giản bảo vệ laptop + Profile A/B) & **Godot 4** (~100 MB, siêu nhẹ cho Greybox Combat Prototype song song) | Engine trả phí bản quyền trước khi có doanh thu; plugin Marketplace trả phí |
| **3D / Environment / Character** | **Blender 4.2+** (chạy trên Kaggle GPU), **Fab / Quixel Megascans / Epic Paragon Free**, **MetaHuman Creator**, **Material Maker (Free)** | Mua asset pack trả phí; tải model lậu/rip từ game thương mại (loại ngay khỏi Epic MegaGrants & Steam!) |
| **Animation** | **UE5 Game Animation Sample (Motion Matching)**, **Mixamo**, **Cascadeur Free** | Bộ mocap trả phí, dịch vụ thuê phòng mocap |
| **Audio & UI** | **FMOD Studio (Indie Free `< $200K`)**, **UE5 MetaSounds**, **Sonniss GDC Free Audio**, **Freesound CC0**, **Audacity / Vital Free**, **Figma Free / Photopea** | Nhạc/SFX có bản quyền chưa cấp phép thương mại; Wwise/FMOD bản trả phí |
| **Cloud & Hardware Policy** | **Kaggle GPU T4 x2** (render/bake/AI), **GitHub Codespaces** (C++/Python/QA), **Diversion 100GB** (VCS) | **Azure Pay-As-You-Go / Microsoft for Startups** (rủi ro tự trừ thẻ); **Nâng cấp AWS Paid Plan** chưa có ký duyệt Founder; **Render Cycles / Bake nặng trực tiếp trên laptop local** |

### 1.4 Chính Sách Bảo Vệ Laptop Cá Nhân (Hardware Protection Split)

Cấu hình máy Founder: `AMD Ryzen 7 8845H` · `16 GB RAM hàn chết (không nâng cấp được)` · `iGPU Radeon 780M`.

- **100% Đẩy lên Cloud (KHÔNG chạy nặng trên local):** Blender Cycles baking & turntable renders (Kaggle `T4 x2`), AI 3D mesh/texture generation (Kaggle `T4 x2`), biên dịch & chạy unit/simulation test C++/Python hàng loạt (GitHub Codespaces), lưu trữ phiên bản binary hàng chục GB (Diversion `100 GB` Cloud).
- **Chạy nhẹ trên Local (kiểm soát nhiệt & RAM):** Soạn tài liệu Markdown/JSON, xem preview HTML HUD, chạy thử nghiệm **Godot 4 Greybox Prototype** (~100 MB, mát máy), hoặc chạy **UE5 Editor chế độ tối giản** (tắt Lumen/Nanite trong lúc dựng gameplay, khóa `t.MaxFPS 30` trong Editor, sử dụng Profile B Baked Lighting + TSR/FSR, giữ RAM `< 12 GB`).

---

## 2. 12-Month 4-Milestone Production Roadmap (M1 – M4)

### 2.1 Sơ Đồ Lộ Trình 12 Tháng & Cổng Kiểm Duyệt (Milestone & Quality Gate Flow)

```mermaid
flowchart LR
    M0["M0: Kickoff (Week 0) - Cloud $0 Locked & Studio Setup"]
    M1["M1: Pre-Production Lock (Months 1-2 / Sprints 1-4)"]
    G1{"Gate G1: QA + Director"}
    M2["M2: Playable Greybox Combat (Months 3-5 / Sprints 5-10)"]
    G2{"Gate G2: QA + Director"}
    M3["M3: Vertical Slice Art, VFX & Audio (Months 6-9 / Sprints 11-18)"]
    G3{"Gate G3: 60 FPS & $0 Audit"}
    M4["M4: Polish, 4K Trailer & MegaGrants (Months 10-12 / Sprints 19-24)"]
    G4{"Gate G4: Gold VS Sign-Off"}
    GRANT["Epic MegaGrants ($5K-$75K) + Steam Demo Launch"]

    M0 --> M1 --> G1
    G1 -- "PASS" --> M2 --> G2
    G1 -. "HOLD (Fix P0)" .-> M1
    G2 -- "PASS" --> M3 --> G3
    G2 -. "HOLD (Fix P0)" .-> M2
    G3 -- "PASS" --> M4 --> G4
    G3 -. "HOLD (Fix P0)" .-> M3
    G4 -- "PASS" --> GRANT
```

### 2.2 Chi Tiết 4 Cột Mốc Sản Xuất (M1 – M4)

| Milestone | Thời gian & Sprints | Mục tiêu cốt lõi | Chủ chốt thực hiện (Lead Subagents) | Deliverable Bắt Buộc | Exit Criteria & QA Quality Gate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M1: Pre-Production Lock & Contract Freeze** | **Tháng 1–2** *(Sprints 1–4)* | Khóa cứng Vision Pillars, Master GDD, Combat Frame Data 60 FPS, World Bible 100% IP gốc, Shrine Layout (cm), Audio/HUD Spec, và Art/Perf Budgets trước khi code/art sâu. | `game-director`, `combat-systems-designer`, `narrative-world-designer`, `level-designer`, `audio-ui-director`, `technical-artist`, `qa-performance-engineer` | - `design/vision/00-vision-pillars.md` & `01-master-gdd.md`<br>- `design/combat/combat-bible.md` + `data/*.json` (60 FPS Frame Data)<br>- `design/narrative/world-bible.md`, `characters-and-bosses.md`, `cutscene-scripts.md`<br>- `design/levels/01-shrine-vertical-slice-layout.md` & `blockout-coordinates.json`<br>- `design/audio-ui/hud-and-ui-spec.md`, `sfx-manifest.json`, `hud-prototype.html`<br>- `art-pipeline/art-bible.md`, `performance-budgets.md`, `free-asset-manifest.md` | **Gate G1 (`PASS` từ `qa-performance-engineer` & `game-director`):**<br>1. `0` lỗi P0 về xung đột metric (Arena diameter >= Boss lunge + 3× Player dodge).<br>2. Frame Data JSON pass 100% script kiểm tra tự động (`qa/automated-checks/`): không infinite stunlock, không stamina deadlock, telegraph `>= 300 ms`.<br>3. Cutscene thoại `< 8` dòng, 100% IP gốc, 100% công cụ/asset `$0`. |
| **M2: Playable Greybox Combat & 2-Phase Boss AI** | **Tháng 3–5** *(Sprints 5–10)* | Dựng xong vòng lặp chiến đấu chơi được trên Greybox 3D (sinh tự động trên Kaggle Blender) + Boss AI 2 Phase hoàn chỉnh. **Fun first, art later.** | `gameplay-programmer`, `ai-boss-programmer`, `technical-artist`, `combat-systems-designer`, `qa-performance-engineer` | - `src/gameplay/`: Pure Combat Math + GAS C++ / Godot 4 Greybox Combat Loop (Light/Heavy, Stances, Perfect Dodge, Input Buffer `150–200ms`, Sub-stepped Hitbox Sweeps, Per-actor Hitstop)<br>- `src/ai/`: Boss StateTree/Utility AI (Phase 1 → Phase 2 transition, Anti-repeat, Pillar/Wall EQS) + Combat Token Manager (`MaxActiveAttackTokens = 1-2`)<br>- `art-pipeline/blender-scripts/generate_greybox.py` + `.glb/.fbx` xuất từ Kaggle `T4 x2`<br>- `qa/automated-checks/`: Unit tests + 1,000-turn headless AI sim chạy trên Codespaces | **Gate G2 (`PASS` từ `qa-performance-engineer` & `game-director`):**<br>1. Trải nghiệm Greybox đánh Boss từ đầu đến hết Phase 2 đạt 100% hoàn tất không crash, không soft-lock, không kẹt trụ.<br>2. Headless simulation 1,000 lượt đánh Boss đạt `0` deadlock và tỉ lệ đa dạng chiêu đạt chuẩn.<br>3. Mọi hằng số code đọc 1:1 từ JSON/DataTable (0 magic numbers).<br>4. Chi phí Cloud lũy kế vẫn **`$0.00`**. |
| **M3: Vertical Slice Art, VFX, Audio & 60 FPS Optimization** | **Tháng 6–9** *(Sprints 11–18)* | Thay thế toàn bộ Greybox bằng môi trường Shrine AAA miễn phí (Megascans/Blender/Kaggle GPU), nhân vật & Boss hoàn chỉnh, Niagara VFX rõ telegraph, FMOD/MetaSounds audio & HUD Ink-and-Gold. | `technical-artist`, `audio-ui-director`, `gameplay-programmer`, `ai-boss-programmer`, `level-designer`, `qa-performance-engineer` | - Môi trường Shrine hoàn chỉnh (Zones A–D) dùng Fab/Megascans + Blender Trim Sheets bake trên Kaggle GPU<br>- Hero (`<= 65K–85K tris` LOD0) & Guardian Boss (`<= 90K–120K tris` LOD0) kèm ORM-packed 2K PBR textures + Motion Matching/Mixamo/Cascadeur animations<br>- Dual Lighting Profiles: **Profile A (Showcase/MegaGrants)** & **Profile B (60 FPS Baked + Volumetric Fog + TSR/FSR)**<br>- FMOD/MetaSounds interactive combat audio + Dynamic 2-Phase Music + Minimalist HUD (`< 8%` screen coverage, Gamepad & KBM parity) | **Gate G3 (`PASS` từ `qa-performance-engineer` & `game-director`):**<br>1. Khung hình ổn định **60 FPS (`< 16.6 ms`)** ở Profile B, Draw calls `<= 1,500`, VRAM `< 6 GB`.<br>2. Telegraph VFX + Audio cue rõ ràng trên nền tối, đạt chuẩn colorblind-safe.<br>3. Toàn bộ asset 3D/Audio có chứng từ giấy phép thương mại `$0` (CC0 / Fab / Paragon / FMOD Indie Free).<br>4. Repo Diversion `< 85 GB / 100 GB` quota. |
| **M4: Polish, 4K Cloud Trailer & Epic MegaGrants Submission** | **Tháng 10–12** *(Sprints 19–24)* | Đánh bóng cảm giác đánh (Game Feel), Intro Cutscene 15–25s, xuất bản Vertical Slice chơi được 10–15 phút, render Trailer 4K trên Kaggle Cloud GPU, nộp **Epic MegaGrants ($5K–$75K)** & chốt gói Steam Demo. | `cloud-devops-producer`, `game-director`, `qa-performance-engineer`, `technical-artist`, `audio-ui-director`, `narrative-world-designer` | - Bản Build **Playable Vertical Slice Gold** (10–15 phút, Windows packaged build lưu trữ chia sẻ an toàn)<br>- **Gameplay & Cinematic Trailer (2–3 phút, 4K/60 FPS)** kết hợp engine capture + Kaggle GPU Cycles shots<br>- `production/epic-megagrants-pitch-kit.md` (Pitch Deck, Technical Architecture, Itemized Budget `$5K–$75K`, License Compliance Pack)<br>- Cập nhật live `docs/` (GitHub Pages) + Steam Store Coming Soon / Demo Assets | **Gate G4 (`GOLD SIGN-OFF`):**<br>1. Playtest liên tục 5 vòng toàn bộ 10–15 phút với **`0` P0 / `0` P1 bugs**.<br>2. Hồ sơ **Epic MegaGrants** nộp thành công trong **Tháng 11**.<br>3. Tổng chi phí thực tế cả 12 tháng = **`$0.00`**. |

### 2.3 Lịch Trình Nộp Hồ Sơ Epic MegaGrants ($5,000 – $75,000)

Để đạt xác suất trúng duyệt cao nhất (Epic ưu tiên dự án UE5 có **playable build thật + hình ảnh ấn tượng + kế hoạch kỹ thuật rõ ràng**), quy trình chuẩn bị chạy song song suốt năm:

| Mốc thời gian | Giai đoạn MegaGrants | Hạng mục hoàn thành | Owner |
| :--- | :--- | :--- | :--- |
| **Tháng 2 (Cuối M1)** | **Grant Skeleton & Website Sync** | Cập nhật `docs/index.html` trên GitHub Pages với Vision, Pillar, Boss Concept & Roadmap thật; khóa `production/epic-megagrants-pitch-kit.md` (v0.1) | `cloud-devops-producer` + `game-director` |
| **Tháng 5 (Cuối M2)** | **Combat Prototype Proof Reel** | Quay video 60–90 giây Greybox Combat & 2-Phase Boss AI proof-of-concept; kiểm toán 100% giấy phép công cụ/asset miễn phí | `cloud-devops-producer` + `gameplay-programmer` |
| **Tháng 9 (Cuối M3)** | **90% Pitch Kit Freeze** | Chốt ảnh chụp màn hình 4K Profile A, biểu đồ hiệu năng 60 FPS Profile B, bảng phân bổ ngân sách đề nghị (`$25,000 – $50,000` sweet spot: Workstation/Cloud GPU, Mocap/Anim Polish, Audio/VO, Steam Release) | `cloud-devops-producer` + `technical-artist` + `qa-performance-engineer` |
| **Tháng 10 (Sprint 19–20)** | **Internal Mock Review** | `game-director` & `qa-performance-engineer` chấm phản biện toàn bộ hồ sơ + build test trên máy sạch | `game-director` + `qa-performance-engineer` |
| **Tháng 11 (Sprint 21–22)** | **FORMAL SUBMISSION** | **Nộp chính thức hồ sơ Epic MegaGrants** (kèm link tải Playable Vertical Slice build + 4K Trailer unlisted + GitHub Pages URL) | `cloud-devops-producer` (Founder nhấn Submit) |
| **Tháng 12 (Sprint 23–24)** | **Steam Demo & Post-Grant Scale Plan** | Chuẩn bị Steam Demo / Steam Next Fest build; sẵn sàng kích hoạt AWS GPU Workstation hoặc phần cứng thực bằng tiền tài trợ (giữ `$0` tiền túi) | `cloud-devops-producer` + All Leads |

---

## 3. 10-Department RACI & Handoff Dependency Matrix

### 3.1 Ma Trận Sở Hữu Thư Mục Tuyệt Đối (Zero-Overlap Ownership)

Mỗi subagent chịu trách nhiệm duy nhất đối với thư mục nguồn của mình và **không bao giờ ghi đè** file của phòng ban khác (`AGENTS.md` §2):

| # | Subagent ID | Phòng ban | Thư mục sở hữu độc quyền | File nguồn sự thật (Source-of-Truth Artifacts) |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `game-director` | Creative Direction | `design/vision/` | `00-vision-pillars.md`, `01-master-gdd.md`, `decision-log.md` |
| 2 | `combat-systems-designer` | Combat & Boss Design | `design/combat/` | `combat-bible.md`, `boss-moveset-matrix.md`, `data/*.json` (60 FPS Frame Data) |
| 3 | `narrative-world-designer` | Narrative & World | `design/narrative/` | `world-bible.md`, `characters-and-bosses.md`, `bestiary-entries.md`, `environmental-storytelling.md`, `cutscene-scripts.md` |
| 4 | `level-designer` | Level & Encounter | `design/levels/` | `01-shrine-vertical-slice-layout.md`, `spatial-metrics.md`, `encounter-pacing.md`, `boss-arena-spec.md`, `blockout-coordinates.json` |
| 5 | `audio-ui-director` | Audio & UI/UX | `design/audio-ui/` | `audio-architecture.md`, `sfx-manifest.json`, `music-state-machine.md`, `hud-and-ui-spec.md`, `controls-and-accessibility.md`, `hud-prototype.html` |
| 6 | `gameplay-programmer` | Gameplay & GAS Code | `src/gameplay/` | GAS C++ / Godot combat modules, DataTable JSON schemas, Input Buffer, Hitbox Sweeps, unit tests |
| 7 | `ai-boss-programmer` | AI & Boss Behavior | `src/ai/` | Boss StateTree/Utility AI, Combat Token Manager, EQS clearance, 1,000-turn headless sim tests |
| 8 | `technical-artist` | Tech Art & Cloud 3D | `art-pipeline/` | `art-bible.md`, `performance-budgets.md`, `free-asset-manifest.md`, `blender-scripts/*.py`, `kaggle-notebooks/*.ipynb`, `shaders-and-vfx/` |
| 9 | `qa-performance-engineer` | QA & Performance | `qa/` | `test-plan.md`, `audit-reports/*.md`, `automated-checks/*.py`, `milestone-signoffs.md` |
| 10 | `cloud-devops-producer` | Production & Cloud `$0` | `production/` (+ `aws-guardrails/`, `cloud-zero-risk/`) | `00-studio-kickoff-roadmap.md`, `roadmap-12-months.md`, `sprint-board.md`, `cloud-cost-audit.md`, `dependency-matrix.md`, `epic-megagrants-pitch-kit.md` |

### 3.2 Bảng Ma Trận RACI 10 Phòng Ban

> **Quy ước:** **R** = Responsible (Trực tiếp thực thi) · **A** = Accountable (Chịu trách nhiệm phê duyệt cuối) · **C** = Consulted (Tham vấn hợp đồng đầu vào/ra) · **I** = Informed (Nhận bàn giao/cập nhật).

| Luồng công việc (Workstream) | `game-director` | `combat-systems` | `narrative-world` | `level-designer` | `audio-ui` | `gameplay-prog` | `ai-boss-prog` | `technical-artist` | `qa-perf` | `cloud-producer` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Vision Pillars, Scope & GDD** | **A / R** | C | C | C | C | I | I | C | C | C |
| **2. Combat & Boss Frame Data (60 FPS)** | A | **R** | C | C | C | C | C | I | C | I |
| **3. World Bible, Bestiary & Cutscene** | A | C | **R** | C | C | I | I | C | C | I |
| **4. Shrine Layout & Blockout (cm)** | A | C | C | **R** | I | C | C | C | C | I |
| **5. Audio Architecture, SFX & HUD/UX** | A | C | C | I | **R** | C | C | C | C | I |
| **6. Core Combat Code / GAS / Tests** | I | C | I | C | C | **A / R** | C | I | C | I |
| **7. Boss StateTree, Utility AI & Tokens** | I | C | I | C | C | C | **A / R** | I | C | I |
| **8. Art Bible, Perf Budgets & Kaggle 3D** | A | C | C | C | C | I | I | **R** | C | C |
| **9. QA Audit, Auto-Checks & Gate Sign-Off** | A *(Creative)* | I | I | I | I | I | I | I | **A / R** *(Tech)* | C |
| **10. `$0` Cloud Governance, Sprints & MegaGrants** | C | I | I | I | I | I | I | C | C | **A / R** |

### 3.3 Biểu Đồ Phụ Thuộc & Điều Phối 4 Sóng (4-Stage Fan-Out Pipeline)

Tuân thủ nguyên tắc điều phối từ `aaa-production-pipeline`: **không gọi đồng loạt 10 agent trên yêu cầu mơ hồ** — chia thành 4 sóng tuần tự theo hợp đồng dữ liệu:

```mermaid
flowchart TD
    W0["Wave 0: Production Kickoff - cloud-devops-producer ($0 Cloud & Sprint 1)"]
    W1A["Wave 1A: Vision Lock - game-director (00-vision-pillars.md)"]
    W1B1["combat-systems-designer (60 FPS Frame Data JSON)"]
    W1B2["narrative-world-designer (World Bible & Boss Lore)"]
    W1B3["level-designer (Shrine Metrics cm & Blockout JSON)"]
    W1B4["audio-ui-director (HUD Spec & SFX Manifest)"]
    W2A["gameplay-programmer (GAS/Combat Core + Schema)"]
    W2B["ai-boss-programmer (Boss StateTree + Token Mgr)"]
    W2C["technical-artist (Art/Perf Budgets + Kaggle bpy)"]
    W3["Wave 3: Adversarial QA Gate - qa-performance-engineer (Automated Audit)"]
    W4["Wave 4: Producer Synthesis - cloud-devops-producer (Cost Audit & Next Sprint)"]

    W0 --> W1A
    W1A --> W1B1 & W1B2 & W1B3 & W1B4
    W1B1 --> W1B3 & W1B4
    W1B2 --> W1B3 & W1B4
    W1B1 & W1B3 & W1B4 --> W2A
    W1B1 & W1B3 & W2A --> W2B
    W1A & W1B2 & W1B3 & W1B1 --> W2C
    W2A & W2B & W2C --> W3
    W3 --> W4
```

### 3.4 Ma Trận Hợp Đồng Bàn Giao Liên Phòng Ban (Contract-First Handoff Matrix)

| Upstream Owner | Downstream Consumer(s) | Hợp đồng bàn giao bắt buộc (File & Định dạng) | Tiêu chí nghiệm thu hợp đồng |
| :--- | :--- | :--- | :--- |
| `game-director` | Toàn bộ 9 subagent | `design/vision/00-vision-pillars.md`, `01-master-gdd.md` | 3–4 Pillars bất biến + danh sách **"What We Explicitly Cut"** + 30s & 10m Core Loops |
| `combat-systems-designer` | `gameplay-programmer`, `ai-boss-programmer`, `level-designer`, `audio-ui-director`, `technical-artist` | `design/combat/data/*.json` + `combat-bible.md` | Đủ 60 FPS Frame Data (`Startup`, `Active`, `Recovery`, `IFrames`, `CancelWindow`, `HitstopMs`, `StaminaCost`, `FocusGain`, `PoiseDamage`), khoảng cách tầm đánh (`cm`), và cue VFX/SFX |
| `narrative-world-designer` | `level-designer`, `technical-artist`, `audio-ui-director` | `design/narrative/world-bible.md`, `characters-and-bosses.md`, `environmental-storytelling.md` | 100% IP gốc, danh sách prop kể chuyện theo Zone A–D, thoại cutscene `< 8` dòng + khóa địa phương hóa `EN/VI` |
| `level-designer` | `technical-artist`, `ai-boss-programmer`, `gameplay-programmer` | `design/levels/spatial-metrics.md`, `blockout-coordinates.json` | Hệ đơn vị UE5 `cm` (Player `180 cm`, Walk `300 cm/s`, Sprint `600 cm/s`, Dodge `350 cm`, Boss Arena `3400–4200 cm`), danh sách primitive `pos/size/role` cho Kaggle Blender |
| `audio-ui-director` | `gameplay-programmer`, `ai-boss-programmer`, `qa-performance-engineer` | `design/audio-ui/sfx-manifest.json`, `hud-and-ui-spec.md`, `hud-prototype.html` | Map 1:1 sự kiện combat sang FMOD/MetaSound Event ID + parameter (`BossPhase`, `CombatIntensity`, `SurfaceType`), HUD `< 8%` màn hình, 100% CC0/Free |
| `gameplay-programmer` | `ai-boss-programmer`, `audio-ui-director`, `qa-performance-engineer` | `src/gameplay/` interfaces (`OnAttackTelegraph`, `OnHitConfirmed`, `OnPerfectDodge`, `OnStaggered`, `OnPhaseChanged`) + unit tests | Không hardcode số combat; biên dịch & pass test độc lập trong GitHub Codespaces (`$0`) |
| `technical-artist` | `gameplay-programmer`, `qa-performance-engineer`, `cloud-devops-producer` | `art-pipeline/performance-budgets.md`, `free-asset-manifest.md`, `blender-scripts/*.py` | Hero `<= 85K tris`, Boss `<= 120K tris`, Draw calls `<= 1,500`, VRAM `< 6 GB`, `< 16.6 ms`; script chạy sạch headless CUDA trên Kaggle `/kaggle/working/` |
| `qa-performance-engineer` | `game-director`, `cloud-devops-producer`, Owner bị gắn cờ | `qa/audit-reports/*.md`, `qa/automated-checks/*.py`, `qa/milestone-signoffs.md` | Phân loại rõ `P0 Blocker` / `P1 Major` / `P2 Minor` / `Pass`, trích dẫn đúng dòng file & lệnh tái hiện |

### 3.5 Quy Tắc Giải Quyết Xung Đột (Escalation Protocol)

1. **Xung đột sáng tạo / phạm vi / cảm giác chơi** (ví dụ: `combat-systems-designer` muốn Boss lunge `1,200 cm` nhưng `level-designer` giữ Arena `3,200 cm`): Leo thang lên **`game-director`** → chốt quyết định ràng buộc trong `design/vision/decision-log.md`.
2. **Xung đột kỹ thuật / toán học / hiệu năng / soft-lock**: **`qa-performance-engineer`** có quyền dựng cờ **`HOLD (P0 Blocker)`** chặn qua cổng Milestone cho đến khi pass automated check.
3. **Bất kỳ đề xuất nào phát sinh chi phí `> $0.00`, rủi ro thẻ tín dụng, hoặc đẩy tải nặng về laptop local**: **`cloud-devops-producer`** thực thi **quyền phủ quyết tuyệt đối (Financial & Hardware Veto)**.

---

## 4. Sprint 1 Kickoff Backlog (Weeks 1–2 — Milestone 1 Foundation)

**Mục tiêu Sprint 1:** Hoàn tất **Wave 1A (Vision Lock)** và **Wave 1B (Design & Architecture Contracts)**, đồng thời dựng xong bộ **QA Automated Contract Validators** và kiểm toán `$0` Cloud Readiness để sẵn sàng bước vào **Sprint 2 (Technical Blueprint & Greybox Blockout)**.

| Task ID | Wave | Tên hạng mục công việc | Owner Subagent | Upstream Dependency | Target File Path | Môi trường | Definition of Done (DoD) |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **S1-001** | `W0` | Khóa Studio Kickoff Roadmap, Sổ cái `$0` Cloud & Sprint 1 Backlog | `cloud-devops-producer` | `AGENTS.md`, `ZERO_RISK_CLOUD_PLAYBOOK.md`, `aws-guardrails/README.md` | `production/00-studio-kickoff-roadmap.md` | Local Zero-Load | Tài liệu đủ 4 phần bắt buộc, xác nhận `$0.00` thực tế, RACI 10 phòng ban không chồng chéo *(DONE trong M0)*. |
| **S1-002** | `W1A` | Khóa Design Pillars, Scope Guardrails & Danh sách "Out of Scope" | `game-director` | `S1-001` | `design/vision/00-vision-pillars.md` | Local Zero-Load | Định nghĩa 3–4 Pillars bất biến, Core Loop 30s & 10m, mục **"What We Explicitly Cut"**, chỉ dẫn bàn giao cho 4 Lead Design. |
| **S1-003** | `W1A` | Soạn Master GDD v1.0 & khởi tạo Decision Log | `game-director` | `S1-002` | `design/vision/01-master-gdd.md`<br>`design/vision/decision-log.md` | Local Zero-Load | Khớp 100% Pillars, chốt phạm vi 1 Shrine + 1 Combat Loop + 1 Guardian Boss 2-Phase; ghi rõ Engine Dual-Track (Godot 4 Greybox / UE5 MegaGrants). |
| **S1-004** | `W1B` | Thiết kế Core Combat Bible & 60 FPS Frame Data JSON (Player + Boss 2-Phase) | `combat-systems-designer` | `S1-002` | `design/combat/combat-bible.md`<br>`design/combat/data/player-frame-data.json`<br>`design/combat/data/boss-frame-data.json` | Local Zero-Load | Đầy đủ `Startup/Active/Recovery/IFrames/CancelWindow/HitstopMs/StaminaCost/FocusGain/PoiseDamage`, khoảng cách `cm`, telegraph `>= 300 ms`, không stunlock/deadlock. |
| **S1-005** | `W1B` | Dựng World Bible 100% IP gốc, Profile Protagonist & Guardian Boss | `narrative-world-designer` | `S1-002`, `S1-004` *(tham vấn Boss style)* | `design/narrative/world-bible.md`<br>`design/narrative/characters-and-bosses.md`<br>`design/narrative/environmental-storytelling.md` | Local Zero-Load | 100% IP nguyên bản sạch bản quyền thương mại; gắn trực tiếp lore Boss với chuyển Phase 2; liệt kê prop kể chuyện theo Zone A–D. |
| **S1-006** | `W1B` | Thiết kế Shrine Layout, Spatial Metrics (cm), Encounter Pacing & Blockout JSON | `level-designer` | `S1-002`, `S1-004`, `S1-005` | `design/levels/01-shrine-vertical-slice-layout.md`<br>`design/levels/spatial-metrics.md`<br>`design/levels/blockout-coordinates.json` | Local Zero-Load | Khóa mọi kích thước theo `cm` (Player `180 cm`, Arena `3400–4200 cm`), chống kẹt camera/trụ, JSON primitive sẵn sàng cho Kaggle Blender. |
| **S1-007** | `W1B` | Kiến trúc FMOD/MetaSounds Audio, SFX Manifest CC0 & HUD Ink-and-Gold Wireframe | `audio-ui-director` | `S1-002`, `S1-004`, `S1-005` | `design/audio-ui/audio-architecture.md`<br>`design/audio-ui/sfx-manifest.json`<br>`design/audio-ui/hud-and-ui-spec.md`<br>`design/audio-ui/hud-prototype.html` | Local / Browser | Map 1:1 sự kiện từ `design/combat/`, 100% nguồn CC0/Sonniss/FMOD Indie Free, HUD `< 8%` màn hình, Gamepad + KBM parity + HTML preview chạy trên trình duyệt. |
| **S1-008** | `W1C` | Khóa Art Bible, Real-Time Perf Budgets (60 FPS) & Free Asset Manifest | `technical-artist` | `S1-002`, `S1-005`, `S1-006` | `art-pipeline/art-bible.md`<br>`art-pipeline/performance-budgets.md`<br>`art-pipeline/free-asset-manifest.md` | Local Zero-Load | Khóa Dual Lighting Profile A/B, ngân sách Hero `<= 85K tris`, Boss `<= 120K tris`, `<= 1,500` draw calls, `< 6 GB VRAM`, 100% Fab/Megascans/Paragon/Blender. |
| **S1-009** | `W1C` | Chuẩn hóa DataTable JSON Schema & Interface Hợp Đồng Combat/AI | `gameplay-programmer` | `S1-004`, `S1-006`, `S1-007` | `src/gameplay/schemas/combat-contract.schema.json`<br>`src/gameplay/include/CombatInterfaces.h` | GitHub Codespaces (`$0`) | Định nghĩa struct & interface `OnAttackTelegraph`, `OnHitConfirmed`, `OnPerfectDodge`, `OnStaggered`, `OnPhaseChanged` khớp 1:1 `design/combat/data/*.json`. |
| **S1-010** | `W1C` | Đặc tả Boss StateTree / Utility AI Scoring & Combat Token Manager | `ai-boss-programmer` | `S1-004`, `S1-006`, `S1-009` | `src/ai/docs/boss-ai-architecture.md`<br>`src/ai/data/boss-utility-weights.json` | GitHub Codespaces (`$0`) | Map toàn bộ chiêu Boss sang `DistanceBand`, `PlayerAngle`, `Cooldown`, `AntiRepeat`, xử lý edge case chuyển Phase 1→2 khi đang bị stagger. |
| **S1-011** | `W1D` | Viết bộ QA Automated Contract Validators & Thực thi Sprint 1 Audit | `qa-performance-engineer` | `S1-004`, `S1-006`, `S1-007`, `S1-008` | `qa/test-plan.md`<br>`qa/automated-checks/validate_contracts.py`<br>`qa/audit-reports/sprint-01-audit.md` | GitHub Codespaces (`$0`) | Script Python tự kiểm tra Frame Data bounds, Arena vs Lunge math, SFX ID tồn tại, `$0` policy compliance; xuất báo cáo phân loại `P0/P1/P2/Pass`. |
| **S1-012** | `W1D` | Kiểm toán Cloud Cost Audit #1 & Cập nhật Sprint Board sang Sprint 2 | `cloud-devops-producer` | `S1-011` | `production/cloud-cost-audit.md`<br>`production/sprint-board.md` | Local / Codespaces | Xác nhận `$0.00` spend, kiểm tra quota Codespaces (`< 60h`), Kaggle (`< 30h/wk`), Diversion (`< 100GB` + Indie Free status), AWS Free Plan giữ nguyên. |

---

## 5. Critical-Path Bottlenecks & Risk Register (Sprint 1 – M1)

| Rủi ro / Điểm nghẽn Critical Path | Mức độ | Biện pháp kiểm soát chủ động | Owner |
| :--- | :---: | :--- | :--- |
| **1. `S1-002` (Vision Pillars) trễ sẽ chặn toàn bộ Wave 1B** | `HIGH` | Ưu tiên chạy `game-director` đầu tiên ngay sau M0; không mở Wave 1B trước khi `00-vision-pillars.md` được khóa. | `game-director` |
| **2. Lệch hệ quy chiếu Combat ↔ Level (Boss Lunge vs. Arena cm)** | `HIGH` | Bắt buộc `combat-systems-designer` xuất tầm đánh (`cm`) sớm để `level-designer` chốt đường kính Arena; `qa-performance-engineer` chạy script kiểm toán chéo (`S1-011`). | `qa-performance-engineer` |
| **3. Deadline Diversion Indie Free (`2026-12-31`)** | `CRITICAL` | Founder cần xác nhận/nộp form Diversion Indie Free trước ngày `31/12/2026` để khóa vĩnh viễn 100 GB miễn phí không gắn thẻ. | `cloud-devops-producer` (nhắc Founder) |
| **4. Quên tắt Kaggle Session làm cạn quota 30h/tuần** | `MEDIUM` | Mọi notebook trong `art-pipeline/kaggle-notebooks/` phải chạy chế độ **Save & Run All (Commit)** rồi tự tắt, hoặc tuân thủ checklist tắt session ngay khi kết thúc. | `technical-artist` + `cloud-devops-producer` |
| **5. Quên Confirm Email AWS SNS Subscription** | `MEDIUM` | Xác minh hộp thư đã nhấn **Confirm subscription** cho `ue5-zero-overage-guardrails-cost-alerts` để đảm bảo cảnh báo realtime hoạt động 100%. | `cloud-devops-producer` (nhắc Founder) |

---

## 6. Next Concrete 3 Actions for Founder (Hành Động Ngay Bây Giờ)

1. **Xác nhận vệ sinh hạ tầng `$0` (5 phút):**
   - Kiểm tra hộp thư email đã bấm **Confirm subscription** cho SNS topic `ue5-zero-overage-guardrails-cost-alerts` trên AWS (`213573875173`).
   - Đảm bảo đơn **Diversion Indie Free (100 GB)** cho `Project-Iron-Staff` đã được xác nhận trước hạn **`2026-12-31`**.
   - Xác nhận giữ nguyên **AWS Free Plan** (tuyệt đối không bấm *Upgrade to Paid Plan*).
2. **Kích hoạt Wave 1A (`S1-002`, `S1-003`):** Giao `game-director` khởi tạo `design/vision/00-vision-pillars.md` và `01-master-gdd.md` để khóa cứng 3–4 trụ cột thiết kế và ranh giới phạm vi 12 tháng.
3. **Kích hoạt Wave 1B song song (`S1-004` → `S1-007`):** Ngay sau khi `00-vision-pillars.md` hoàn tất, mở song song `combat-systems-designer`, `narrative-world-designer`, `level-designer`, và `audio-ui-director` để khóa toàn bộ hợp đồng dữ liệu Pre-Production trước khi chạy `qa-performance-engineer` kiểm toán Gate Sprint 1.
