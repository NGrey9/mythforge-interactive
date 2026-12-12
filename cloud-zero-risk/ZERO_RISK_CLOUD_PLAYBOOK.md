# Project: 54 — Kiến Trúc Cloud 100% Không Mất Tiền (Zero Card Risk Playbook)

> **Dự án:** **Project: 54** — Photorealistic Historical Tactical FPS (**Đồi A1 / *Eliane 2*, Điện Biên Phủ 1954** — 100% Original IP)  
> **Studio:** MythForge Interactive (Independent — Vietnam)  
> **Engine & Pipeline:** **Unreal Engine 5.4 / 5.5** + **Kaggle Cloud `GPU T4 x2`** (Blender 4.2+ Photoreal Pipeline) + **GitHub Codespaces & GitHub Actions CI (`$0`)** + **Diversion `100 GB` Free** + **AWS Free Plan (`$100` Credits & 5-Layer Guardrails)**  
> **Chủ sở hữu:** `project54-cloud-producer` | **Quy tắc tài chính:** **`$0.00` Out-of-Pocket Spend (Absolute Financial Veto)**

Tài liệu này khóa chặt chiến lược vận hành hạ tầng Cloud cho **Project: 54** nhằm bảo đảm **0% rủi ro trừ tiền thẻ thanh toán**, đồng thời giảm tải tối đa cho laptop cá nhân (**Ryzen 7 8845H**) bằng cách đẩy toàn bộ tác vụ nặng (bake Cycles 3D, render Photoreal Look-Dev, biên dịch C++20 & kiểm thử tự động) lên các nền tảng miễn phí không yêu cầu thẻ trả sau.

---

## 1. Quy Tắc Cốt Lõi: Tuyệt Đối KHÔNG Mở Cổng Trả Sau (Pay-As-You-Go)

* **AWS (`213573875173`, region `ap-southeast-1`):** **GIỮ NGUYÊN ở AWS Free Plan** *(tuyệt đối KHÔNG bấm Upgrade to Paid Plan khi chưa có phê duyệt văn bản riêng từ Founder)*. Ở Free Plan, hệ thống AWS tự động khóa cứng việc trừ thẻ (`Your free plan account does not get charged`), bảo toàn **`$100.00` Free Plan Credits** (hạn `10/12/2027`, có thể nâng lên tối đa `$200` qua nhiệm vụ Free Tier) cùng **Root MFA** và stack **5 Lớp Khóa Chi Phí (`ue5-zero-overage-guardrails` — `CREATE_COMPLETE`)**.
* **KHÔNG đăng ký Microsoft for Startups / Azure Pay-As-You-Go** hoặc bất kỳ nền tảng Cloud GPU trả sau nào yêu cầu gắn thẻ thanh toán tự động gia hạn.
* **KHÔNG sử dụng phần mềm, thư viện âm thanh hay gói asset trả phí** trong toàn bộ vòng đời Vertical Slice Năm 1.

---

## 2. Hệ Sinh Thái Cloud `$0.00` Zero-Card-Risk Cho Project: 54

| Hạng Mục Công Việc | Nền Tảng Cloud Đã Xác Thực | Định Mức Miễn Phí (Quota) | Cơ Chế Khóa `0%` Rủi Ro Thẻ | Chi Phí Thực Tế |
| :--- | :--- | :--- | :--- | :---: |
| **Code C++20 / Python & Unit Tests** | **GitHub Codespaces** (`NGrey9/mythforge-interactive`) | **60 giờ/tháng** (2-core Linux container) | **Không gắn thẻ thanh toán**; Spending Limit khóa cứng **`$0.00` (`Usage blocked`)** | **`$0.00`** |
| **CI/CD Tự Động (C++20 `-Werror`, AI Sim, QA Gate)** | **GitHub Actions CI** (`.github/workflows/ci-project54.yml`) | **Miễn phí trên Ubuntu Free Tier** (`ubuntu-latest` — biên dịch `src/gameplay` CMake/`ctest`, `TacticalAIKernel.cpp`, chạy AI 1,000-tick, `validate_project54_contracts.py`, kiểm tra `.uproject`/VRAM locks) | **Không gắn thẻ thanh toán**; giới hạn `timeout-minutes: 15` & `cancel-in-progress: true` chống lãng phí quota | **`$0.00`** |
| **Website Showcase & Hồ Sơ Grant** | **GitHub Pages** (`https://ngrey9.github.io/mythforge-interactive/`) | **Miễn phí vĩnh viễn** (HTTPS tự động) | **Không gắn thẻ thanh toán** | **`$0.00`** |
| **Lưu Trữ UE5 Project & Binary Assets** | **Diversion** (`Project-54` UE5 Cloud VCS) | **100 GB Cloud VCS miễn phí** chuyên dụng cho Unreal Engine 5 | **Không gắn thẻ thanh toán** *(đã nộp đơn Indie Free trước `31/12/2026` để duy trì gói miễn phí lâu dài)* | **`$0.00`** |
| **Cloud GPU 3D (Blender 4.2+ Photoreal Look-Dev, Bake, FBX/GLB)** | **Kaggle Notebooks** (`nhannt910`) *(dự phòng Google Colab Free)* | **`30 giờ GPU/tuần`** NVIDIA **`GPU T4 x2`** (`~1,560 giờ GPU/năm`) + **Internet On** (Phone & Persona verified) | **KHÔNG YÊU CẦU THẺ TÍN DỤNG** — tự động dừng khi chạm hạn mức tuần *(luôn bấm **Stop Session** ngay sau khi xuất xong kết quả tại `/kaggle/working/`)* | **`$0.00`** |
| **Cloud Guardrails, CI Nhẹ & Lưu Trữ Phụ** | **AWS Free Plan** (`213573875173`, `ap-southeast-1`) | **`$100.00` Free Plan Credits** (hạn `10/12/2027`) + Always Free (Lambda, DynamoDB, CloudFormation) | **AWS Free Plan tự khóa trừ thẻ** + **Root MFA** + Stack 5 Lớp **`ue5-zero-overage-guardrails`** | **`$0.00`** |
| **Engine, 3D Art, Animation & Spatial Audio** | **Unreal Engine 5.4 / 5.5**, **Blender 4.2+ LTS**, **Fab / Quixel Megascans (Free)**, **Mixamo / Cascadeur Free**, **FMOD Indie Free + Steam Audio (100% Free)**, **Sonniss GDC / Freesound CC0** | 100% Miễn phí thương mại / Indie Royalty-Free / CC0 | Không phí thuê bao định kỳ; kiểm toán bản quyền sạch qua `validate_project54_contracts.py` | **`$0.00`** |

---

## 3. Chiến Lược Vận Hành Unreal Engine 5.4 / 5.5 (`$0` & Bảo Vệ Laptop Local)

Hiện chưa có dịch vụ Cloud Windows GPU nào cho phép chạy giao diện 3D tương tác của **Unreal Engine 5 Editor** hoàn toàn miễn phí mà không yêu cầu thẻ trả sau. Do đó, **Project: 54** áp dụng mô hình **Cloud-First / Thin-Local-UE5** tối ưu trong suốt 12 tháng Vertical Slice:

1. **Offload 100% Khâu Nặng GPU & Build Tự Động Lên Cloud Miễn Phí (`0 MB` Tải Nặng Lên Laptop):**
   * **Kaggle `GPU T4 x2` (`30 giờ/tuần`):** Chạy headless **Blender 4.2.3+ LTS Cycles CUDA** qua [generate_hill_a1_greybox.py](file:///d:/projects/game/art-pipeline/blender-scripts/generate_hill_a1_greybox.py), [generate_hill_a1_photoreal.py](file:///d:/projects/game/art-pipeline/blender-scripts/generate_hill_a1_photoreal.py) và notebook [project54_kaggle_hill_a1_gpu.ipynb](file:///d:/projects/game/art-pipeline/kaggle-notebooks/project54_kaggle_hill_a1_gpu.ipynb) để tạo `hill_a1_greybox.fbx/.glb` (155 primitives chuẩn `cm`), bake PBR 2K ORM và render ảnh Look-Dev 16mm Bodycam ở chuẩn `142 cm AGL`.
   * **GitHub Actions CI & GitHub Codespaces (`$0`):** Biên dịch kiểm tra toàn bộ C++20 Combat/Ballistics/AI kernel (`-Wall -Wextra -Werror -Wpedantic`), chạy bộ `ctest`, mô phỏng AI 1,000-tick và kiểm toán hợp đồng QA trên mọi lần push/PR qua [ci-project54.yml](file:///d:/projects/game/.github/workflows/ci-project54.yml).
   * **Diversion `100 GB` Free:** Đồng bộ toàn bộ dự án `ue5-project/Project54/` và tài sản nhị phân lên Cloud VCS để không phình dung lượng SSD cục bộ.

2. **UE5.4 / 5.5 Local Tối Giản Cho Lắp Ráp Cảnh & Đóng Gói Vertical Slice:**
   * Laptop cá nhân (**Ryzen 7 8845H**) chỉ cài **Unreal Engine 5.4 / 5.5** cấu hình tối giản (không tải dư template/platform ngoài Windows) để lắp ráp màn chơi **Đồi A1 (*Eliane 2*)**, tích hợp C++ gameplay/AI và đóng gói bản chơi thử Windows Shipping.
   * Kích hoạt tự động hóa một bước bằng [setup_bodycam_scene.py](file:///d:/projects/game/art-pipeline/ue5-scripts/setup_bodycam_scene.py) để dựng sẵn `MPC_BodycamOptics`, shader HLSL 1954 Raw Lens (`<= 1.2 ms`), `PostProcessVolume` Auto-Exposure và tự động nhập `hill_a1_greybox.fbx` từ Kaggle.
   * Áp dụng cứng cấu hình tiết kiệm VRAM & tản nhiệt đã khóa trong `ue5-project/Project54/Config/DefaultEngine.ini` và `DefaultScalability.ini`:
     * `r.Streaming.PoolSize=2200` & `r.Streaming.LimitPoolSizeToVRAM=1` (giữ Peak VRAM `<= 6.0 GB`: Profile B `4.69 GB` / Profile A `5.46 GB`).
     * `r.Shadow.Virtual.MaxPhysicalPages=1536` & `r.ShaderPipelineCache.Enabled=1`.
     * Mặc định dùng **Profile B (Baked Hybrid — `11.64 ms / 60 FPS`)** và giới hạn **30 FPS trong Editor viewport** kết hợp kiểm soát TDP để giữ máy mát bền bỉ.

3. **Đòn Bẩy Tài Trợ Epic MegaGrants (`$5,000 – $75,000`):**
   * Khi hoàn thành bản chơi thử **Project: 54 — Đồi A1 (10–15 phút)** đạt chuẩn photoreal `60 FPS / <= 6.0 GB VRAM / <= 1,500 Draw Calls` ở mức chi thực tế **`$0.00`**, nộp hồ sơ **Epic MegaGrants** để nhận tài trợ nâng cấp máy trạm GPU chuyên dụng, thu âm/lồng tiếng bản địa và mở rộng sản xuất chiến dịch chính bằng **100% tiền tài trợ (vẫn `$0.00` tiền túi)**.

---

## 4. Quy Trình Kiểm Toán An Toàn `$0.00` Hàng Tuần

Mỗi Thứ Sáu, `project54-cloud-producer` xác nhận 5 điểm kiểm soát (< 10 phút):
1. **Kaggle (`nhannt910`):** Đã bấm **Stop Session** trên mọi notebook GPU; mức dùng tuần dưới `30 giờ GPU/tuần`.
2. **GitHub (`NGrey9/mythforge-interactive`):** Codespaces `< 50 / 60 giờ/tháng`, Spending Limit khóa cứng **`$0.00` (`Usage blocked`)**, GitHub Actions CI xanh 100%.
3. **Diversion (`Project-54`):** Dung lượng `< 80 / 100 GB`, dọn sạch bản bake tạm thừa; theo dõi xác nhận gói **Indie Free** trước `31/12/2026`.
4. **AWS (`213573875173`):** Trạng thái Billing = **`$0.00`**, Plan = **AWS Free Plan**, `ue5-zero-overage-guardrails` hoạt động bình thường, `0` EC2/tài nguyên chạy ngầm.
5. **Automated QA Check:** Chạy `python qa/automated-checks/validate_project54_contracts.py` bảo đảm `0` vi phạm IP và `0` trôi chi phí.
