# Kiến Trúc Cloud 100% Không Mất Tiền (Zero Card Risk Playbook)

Tài liệu này khóa chặt chiến lược ưu tiên **tránh 100% khả năng bị trừ tiền thẻ thanh toán**, đồng thời bảo vệ tối đa máy tính cá nhân của bạn (không cài đặt nặng lên máy local).

## Quy tắc cốt lõi: Tuyệt đối KHÔNG mở cổng trả sau (Pay-As-You-Go)
* **AWS (`213573875173`):** **GIỮ NGUYÊN ở AWS Free Plan** *(không bấm Upgrade lên Paid Plan)*. Ở Free Plan, chính hệ thống AWS khóa cứng việc trừ tiền thẻ (`Your free plan account does not get charged`), vẫn giữ **\$100.00 Free Tier Credits** (hạn `10/12/2027`) + có thể làm thêm nhiệm vụ Free Tier để nhận thêm **\$100 Credits** (tổng **\$200** miễn phí tuyệt đối), cộng với stack **5 Lớp Khóa Chi Phí (`ue5-zero-overage-guardrails`)** và **Root MFA** đã bật.
* **KHÔNG đăng ký Microsoft for Startups / Azure Pay-As-You-Go** nếu bạn muốn 0% rủi ro thẻ *(vì Azure yêu cầu thẻ, tự trừ thẻ cho Marketplace và tự chuyển Pay-As-You-Go khi hết hạn credits)*.

---

## Toàn bộ hệ sinh thái Cloud 0% rủi ro mất tiền của bạn

| Công việc | Nền tảng Cloud | Định mức miễn phí | Cơ chế khóa 0% mất tiền |
| :--- | :--- | :--- | :--- |
| **Viết code C++ / Python / Tooling** | **GitHub Codespaces** (`NGrey9/mythforge-interactive`) | **60 giờ/tháng** (2-core) | **Không gắn thẻ thanh toán**, Spending Limit khóa cứng **\$0.00 (Usage blocked)** |
| **Website Studio & Pitch Grant** | **GitHub Pages** (`https://ngrey9.github.io/mythforge-interactive/`) | **Miễn phí vĩnh viễn** (HTTPS) | **Không gắn thẻ** |
| **Lưu trữ Project & Asset 3D UE5** | **Diversion** (`Project-Iron-Staff`) | **100 GB Cloud miễn phí** | **Không gắn thẻ** *(nộp đơn Indie Free trước 31/12/2026 để miễn phí vĩnh viễn)* |
| **Cloud GPU (Render Blender, AI 3D Mesh, Texture PBR, Train AI)** | **Kaggle Notebooks** + **Google Colab Free** | **30 giờ GPU/tuần** trên Kaggle (T4 ×2 / P100 = ~1,560 giờ/năm) + Colab Free | **KHÔNG YÊU CẦU THẺ TÍN DỤNG** — hết quota tự dừng |
| **Học Cloud, CI nhẹ, Backend Game Server, Lưu trữ phụ** | **AWS Free Plan** (`213573875173`) | **\$100 – \$200 Free Plan Credits** + Always Free (Lambda, DynamoDB, CloudFormation) | **AWS Free Plan tự khóa trừ thẻ** + Stack 5 Lớp `ue5-zero-overage-guardrails` |
| **Thiết kế GDD / UI / Âm thanh** | Notion / Figma Free / Photopea / BandLab Web | Miễn phí trên trình duyệt | **Không gắn thẻ**, không cài gì lên máy |

---

## Lưu ý thực tế về Unreal Engine 5 Editor UI khi giữ 100% Không Gắn Thẻ Trả Sau
* **Không có dịch vụ Cloud Windows GPU nào cho chạy Unreal Engine 5 Editor giao diện 3D tương tác miễn phí hoàn toàn mà không cần thẻ trả sau.**
* Vì vậy, khi chọn **0% rủi ro mất tiền thẻ**, lộ trình thực tế tối ưu nhất trong 1 năm là:
  1. **Toàn bộ khâu nặng GPU render / tạo 3D Mesh AI / Texture 4K / Bake Blender / Code C++ / Lưu trữ 100 GB:** Chạy **100% trên Cloud miễn phí** (Kaggle 30h GPU/tuần + GitHub Codespaces + Diversion 100 GB + AWS Free Plan) → máy laptop không phải gánh việc nặng.
  2. **Khâu lắp ráp Gameplay & Demo chơi được:**
     * **Lựa chọn nhẹ nhất (không hại máy, 100% miễn phí):** Dùng **Godot 4 (chỉ ~100 MB, siêu nhẹ, không làm nóng máy, chạy cực mát trên Ryzen 7 8845H)** hoặc **PlayCanvas (100% chạy ngay trên trình duyệt Chrome — 0 MB cài lên máy!)** để dựng bản Combat Action RPG Stylized/Dark-Fantasy hoàn chỉnh trong 1 năm.
     * **Lựa chọn Unreal Engine 5 để xin Epic MegaGrants (\$5,000 – \$75,000):** Dùng bản **UE5 cài tối giản (tắt Lumen/Nanite, giới hạn 30 FPS trong Editor, giới hạn TDP/quạt mát)** kết hợp toàn bộ asset/render làm sẵn trên Kaggle Cloud GPU + lưu trữ trên Diversion 100 GB Cloud (không lưu rác đầy ổ SSD laptop). Khi có bản chơi thử → nộp **Epic MegaGrants** để nhận tiền tài trợ mua máy trạm thật hoặc thuê Cloud GPU trả tiền bằng tiền tài trợ (vẫn \$0 tiền túi!).
