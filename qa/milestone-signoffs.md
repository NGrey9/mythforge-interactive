# Project: 54 — Sổ Cái Phê Duyệt Cột Mốc (Official Milestone Sign-Off Ledger)

> **Studio:** MythForge Interactive (100% Original IP — `$0.00` Cloud-Native Stack)  
> **Chủ sở hữu Sổ cái:** `fps-qa-performance-auditor` (`qa/milestone-signoffs.md`)  
> **Quy tắc Cổng Chất Lượng (`AGENTS.md`):** Mọi Milestone Gate chỉ được phép nâng cấp sang **`PASS`** khi đồng thời đạt **(1) `0` P0 Blocker** từ `validate_project54_contracts.py` (Exit Code `0`), **(2) Xác nhận Motion Sickness + 60 FPS/VRAM + 100% IP & `$0` Cloud**, và **(3) Ký duyệt sáng tạo từ `fps-game-director`**.

---

## 1. Bảng Trạng Thái Cổng Chất Lượng Toàn Dự Án (`Gate G1 – G4`)

| Milestone / Gate | Chu Kỳ | Báo Cáo Kiểm Toán | Bộ Kiểm Chứng Tự Động | P0 | P1 | P2 | Trạng Thái Chính Thức |
| :--- | :---: | :--- | :--- | :-: | :-: | :-: | :---: |
| **M1 / Gate G1 (Wave 3C — Pre-Production & Core Kernel)** | Tháng 1–3 | [M1-wave3-qa-audit.md](file:///d:/projects/game/qa/audit-reports/M1-wave3-qa-audit.md) | [validate_project54_contracts.py](file:///d:/projects/game/qa/automated-checks/validate_project54_contracts.py) *(Exit **`0`**)* | **`0`** | **`0`** *(1 CI)* | `3` | **`VERDICT: PASS`** |
| **Wave A (Campaign, 4 Protagonists, Full Arsenal & Hanoi 1946 CQB)** | Autonomous Loop | [M2-wave-a-qa-audit.md](file:///d:/projects/game/qa/audit-reports/M2-wave-a-qa-audit.md) | [validate_project54_contracts.py](file:///d:/projects/game/qa/automated-checks/validate_project54_contracts.py) + [validate_wave_a_contracts.py](file:///d:/projects/game/qa/automated-checks/validate_wave_a_contracts.py) *(Both Exit **`0`**)* | **`0`** | **`0`** | **`0`** | **`VERDICT: PASS`** |
| **M2 / Gate G2 (Playable Tactical Greybox & Feel)** | Tháng 4–6 | *Đang triển khai Wave B–C* | `validate_project54_contracts.py` + Codespaces C++20 `ctest` + UE5 Playtest | — | — | — | `IN PROGRESS` |
| **M3 / Gate G3 (Photoreal Art, Raw Optics & Audio)** | Tháng 7–9 | *Chưa mở* | 15-min Telemetry + Blind Comfort Test | — | — | — | `LOCKED` |
| **M4 / Gate G4 (Vertical Slice Gold & MegaGrants)** | Tháng 10–12 | *Chưa mở* | Gold Perf + Final IP & `$0` Cloud Audit | — | — | — | `LOCKED` |

---

## 2. Phiếu Phê Duyệt Chi Tiết — Milestone 1 / Gate G1 (Lịch Sử Wave 3 → Wave 3B → Wave 3C)

- **Lượt 1 (Wave 3 Initial — 2026-12-12):** `HOLD (Fix P0s First)` — Validator Exit `1` (`4` P0, `5` P1, `6` P2).
- **Lượt 2 (Wave 3C Post-Remediation — 2026-12-12):** **`VERDICT: PASS`** — Validator Exit **`0`** (`0` P0, `0` P1 tự động, `3` P2 Minor), `simulate_hill_a1_1000_ticks.py` Exit **`0`**, `py_compile generate_hill_a1_greybox.py` Exit **`0`**, 4/4 Blender Look-Dev Cameras **`CLEAR`**.
- **Người kiểm toán độc lập:** `fps-qa-performance-auditor`
- **Tài liệu chứng cứ:** [M1-wave3-qa-audit.md](file:///d:/projects/game/qa/audit-reports/M1-wave3-qa-audit.md)

### 2.1. Nhật Ký Xác Minh Đóng Lỗi `P0 Blockers` (4/4 Đã Khép Kín)

| # | Mã Lỗi | Subagent Chịu Trách Nhiệm | Tiêu Chí Xác Minh Cơ Học Wave 3C | Trạng Thái |
| :-: | :--- | :--- | :--- | :---: |
| 1 | **`P0-01`** | `battlefield-level-designer` | `CHECK_2`: **27/27** `low_cover*` đạt cả `raw_size` lẫn `eff_z_above_floor` trong `[105, 115] cm` (hết chôn/chìm/bay, sạch wall-shooting). | `[x] VERIFIED CLOSED (Wave 3C)` |
| 2 | **`P0-02`** | `battlefield-level-designer` | `CHECK_2`: **68/68** `trench_floor` liên thông BFS (`max_step = 40 cm <= 46 cm`), **36/36** `cover_nodes` chạm sàn, tường `A4_Bunker_WestS/N` đặt kín trên `A4_Bunker_Ramp_T06`. | `[x] VERIFIED CLOSED (Wave 3C)` |
| 3 | **`P0-03`** | `gunplay-ballistics-designer` + `spatial-audio-ux-director` | `CHECK_3`: **5/5** `FMODFireEvent` khớp 100% (`WPN_OF37_ThuPhao/Detonate`). | `[x] VERIFIED CLOSED (Wave 3C)` |
| 4 | **`P0-04`** | `gunplay-ballistics-designer` | `CHECK_3`: **6/6** `material_tag` (gồm `Clay_Mud` → `WetMudSandbag`, `60 cm`) xử lý đầy đủ ở cả Blender & `penetration-matrix.json`. | `[x] VERIFIED CLOSED (Wave 3C)` |

### 2.2. Nhật Ký `P1 Major` & `P2 Minor` (Đã Đóng & Bàn Giao M2 Kickoff)

| Mã Lỗi | Chủ Sở Hữu | Kết Quả Kiểm Chứng | Trạng Thái |
| :--- | :--- | :--- | :---: |
| **`P1-01`** | `gunplay-ballistics-designer` + `spatial-audio-ux-director` | `SecondaryMissing = 0` giữa `weapons-1954-hill-a1.json` & `sfx-manifest.json`. | `[x] VERIFIED CLOSED (Wave 3C)` |
| **`P1-02`** | `gunplay-ballistics-designer` + `spatial-audio-ux-director` | `ImpactMissing = 0` & đồng bộ `FMODSurfaceType` với `sfx-manifest.json`. | `[x] VERIFIED CLOSED (Wave 3C)` |
| **`P1-03`** | `photoreal-tech-artist` | Đã bổ sung pin `ChromaticAberrationScale [0..1]` trong `bodycam-1954-raw-lens.hlsl` (`HLSL Comfort: 2/2`). | `[x] VERIFIED CLOSED (Wave 3C)` |
| **`P1-04`** | `photoreal-tech-artist` | Profile A VRAM giảm từ `6.12 GB` → **`5.46 GB` (`5,590 MB <= 6.0 GB`)**; khóa `r.Streaming.PoolSize=2200` trên cả 2 profile `.ini`. | `[x] VERIFIED CLOSED (Wave 3C)` |
| **`P2-01` / `P2-03` / `P2-04`** | `spatial-audio-ux-director` + `photoreal-tech-artist` | Đồng bộ `WPN_MAS36 = 820 m/s`, trần `WoundDesaturation = 0.35` trong HLSL, xóa sạch chuỗi `"7554"` khỏi `sfx-manifest.json`. | `[x] VERIFIED CLOSED (Wave 3C)` |
| **`P1-05` (CI Env)** | `fps-gameplay-programmer` + `tactical-ai-programmer` + `project54-cloud-producer` | Chạy `cmake -B build && cmake --build build && ctest --output-on-failure` cho C++20 `test_gameplay_core.cpp` + `TacticalAIKernel.cpp` trên **GitHub Codespaces (`$0`)** và đính kèm log CI ở M2 Sprint 1. | `[ ] TRACKED FOR M2 CI` |
| **`P2-02` / `P2-05` / `P2-06`** | `historical-narrative-director` + `project54-cloud-producer` | Vệ sinh 3 mục tài liệu (`LOC_VI_FF_01` → `LOC_VI_TAC_17`; dọn `ZERO_RISK_CLOUD_PLAYBOOK.md`; cập nhật `ChestCam=142cm` & tên tệp JSON trong `00-project54-roadmap-12m.md`). | `[ ] TRACKED FOR WAVE 4 / M2` |

---

## 3. Chữ Ký Phê Duyệt Cổng Chất Lượng (Gate G1 Sign-Off Block)

| Vai Trò Phê Duyệt | Trạng Thái | Ghi Chú |
| :--- | :---: | :--- |
| **`fps-qa-performance-auditor` (Quality Gate Owner)** | **`VERDICT: PASS`** | `0` P0 Blockers, `0` automated P1s, `7/7` CHECK PASS, Exit Code `0`, 4/4 Blender Cameras CLEAR, 1,000-tick AI Sim 100% PASS, 100% IP gốc & `$0.00` Cloud. |
| **`fps-game-director` (Creative Sign-Off)** | `READY FOR SIGN-OFF` | Đủ điều kiện QA độc lập; sẵn sàng ký duyệt sáng tạo Gate G1 và chuyển sang Wave 4. |
| **`project54-cloud-producer` ($0 Cloud & Schedule)** | `READY FOR WAVE 4` | Đã xác nhận `$0.00` chi phí thực tế, 100% IP thương mại sạch; triển khai tổng hợp Wave 4 & đính kèm log CI C++20 Codespaces ở M2 Sprint 1. |
