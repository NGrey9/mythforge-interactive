# MythForge Interactive — Project: 54 (UE5 Tactical Historical FPS • `$0` Cloud-Native Workspace)

> **Live Studio Showcase (GitHub Pages):** [https://ngrey9.github.io/mythforge-interactive/](https://ngrey9.github.io/mythforge-interactive/)  
> **Project:** **Project: 54** — Photorealistic 1954 Historical Tactical First-Person Shooter (**Hill A1 / Eliane 2, Điện Biên Phủ — May 1954 Vertical Slice**)  
> **Legal Status:** 100% Original IP by **MythForge Interactive**, grounded in public 1954 military-historical heritage.  
> **Financial Policy:** **`$0.00` Actual Out-of-Pocket Spend** (Zero-Card-Risk Cloud-Native Pipeline).

---

## Tổng Quan Dự Án — Project: 54

**Project: 54** là bản Vertical Slice dài `10–15 phút` thuộc thể loại **Tactical Historical FPS** siêu chân thực phát triển trên **Unreal Engine 5**, đặt bối cảnh tại cụm cứ điểm **Đồi A1 (Eliane 2), Điện Biên Phủ — Tháng 5/1954**:

- **1954 Raw Combat Lens:** Hệ thống quang học HLSL gắn ngực/mũ sắt (Barrel Distortion, Chromatic Aberration, Sluggish Auto-Exposure cho chuyển cảnh hầm tối-ra-sáng, `<= 1.2 ms`) đi kèm bộ thanh trượt chống say sóng (**Motion Sickness Accessibility**: `Fisheye`, `Head-Bob`, `Tinnitus Safe Filter`).
- **Free-Aim & Physical Ballistics:** Hệ thống Free-Aim Deadzone tách rời tâm ngắm, độ giật lò xo bậc 2 (`2nd-Order Spring-Damper Recoil`), đạn đạo vật lý 1954 và xuyên phá vật liệu theo độ dày (gỗ chống hào, bao cát, đất bùn, bê tông lô cốt).
- **Tactical Squad AI & Spatial Audio:** UE5 `StateTree` + `EQS Cover Scoring` (Fire-and-Maneuver, suppression, né lựu đạn) kết hợp **FMOD Studio Indie Free + Steam Audio** (âm súng 5 lớp lịch sử, Acoustic Occlusion trong hào/lô cốt, Zero-HUD Diegetic UX).
- **Ngân Sách Hiệu Năng Khóa Cứng:** **`60 FPS` (`<= 16.6 ms`)** tại 1080p TSR/FSR (`1% Low >= 45 FPS`), **`<= 6.0 GB VRAM`**, **`<= 1,500 Draw Calls`**.

---

## Hạ Tầng Cloud `$0.00` Zero-Card-Risk

| Công Việc | Nền Tảng Cloud | Định Mức Miễn Phí | Cơ Chế Khóa `$0.00` |
| :--- | :--- | :--- | :--- |
| **Code C++ / Python & CI Tests** | **GitHub Codespaces** (`NGrey9/mythforge-interactive`) | `60 giờ/tháng` (2-core) | Spending Limit khóa cứng **`$0.00` (`Usage blocked`)**, không gắn thẻ |
| **Website Studio & Pitch Grant** | **GitHub Pages** | Miễn phí vĩnh viễn (HTTPS) | Không gắn thẻ thanh toán |
| **UE5 Binary & Asset VCS** | **Diversion** (Indie Free) | `100 GB` Cloud VCS | Không gắn thẻ thanh toán |
| **Cloud GPU 3D & Blender Bake** | **Kaggle Notebooks** (`nhannt910`) | `30 giờ GPU/tuần` (`NVIDIA T4 x2`) + Internet On | Không yêu cầu thẻ tín dụng, tự dừng khi hết quota |
| **Cloud Guardrails & CI Nhẹ** | **AWS Free Plan** (`213573875173`) | `$100` Free Plan Credits + Always Free | **Khóa cứng AWS Free Plan** + Root MFA + Stack 5 lớp `ue5-zero-overage-guardrails` (**KHÔNG nâng cấp Paid Plan**) |

---

## Cấu Trúc Kho Lưu Trữ

- `production/` — Lộ trình 12 tháng M1–M4 (`00-project54-roadmap-12m.md`), sổ cái Cloud `$0.00`, Sprint backlog & hồ sơ **Epic MegaGrants (`$5K–$75K`)**.
- `design/` — Tài liệu thiết kế chuẩn Contract-First: `vision/`, `narrative/`, `gunplay/`, `levels/`, `audio-ui/`.
- `src/` — Mã nguồn C++ thuần kiểm thử độc lập trên Codespaces cho `gameplay/` (Ballistics, Free-Aim, Recoil) và `ai/` (EQS Cover, Squad Coordinator).
- `art-pipeline/` — HLSL Raw Combat Lens shaders, script Blender 4.2+ `bpy` chạy headless trên Kaggle `GPU T4 x2`, và danh mục Fab/Megascans miễn phí.
- `qa/` — Bộ kiểm toán tự động Python (`validate_contracts.py`) và báo cáo cổng chất lượng `Gate G1–G4` (Motion Sickness, 60 FPS/VRAM, IP & `$0` Cloud).
- `docs/` — Website giới thiệu studio & dự án (**MythForge Interactive — Project: 54**), xuất bản trực tiếp trên **GitHub Pages**.
- `cloud-zero-risk/` — Cẩm nang vận hành Cloud 0% rủi ro thẻ và Kaggle GPU notebook mẫu.
- `aws-guardrails/` — Bộ CloudFormation khóa chi phí 5 lớp (`ue5-zero-overage-guardrails`) cho tài khoản AWS Free Plan.
- `.devcontainer/` — Cấu hình môi trường **GitHub Codespaces** (khóa cứng `$0.00`) cho phát triển C++/Python trên trình duyệt.
