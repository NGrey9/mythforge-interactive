# Hướng Dẫn Triển Khai Hệ Thống Khóa Chi Phí 5 Lớp Trên AWS (Zero-Overage)

Thư mục này chứa bộ cấu hình **1-click** để đảm bảo khi phát triển game Unreal Engine 5 hoàn toàn trên AWS bằng quỹ **AWS Activate Founders (\$1,000)**, tài khoản của bạn **không bao giờ vượt ngưỡng miễn phí và không bị trừ tiền thật**.

## Danh sách file
1. `cloudformation-zero-overage.yaml` — Template CloudFormation tạo tự động:
   * **Lớp 1 (AWS Budgets + Budget Actions):**
     * **Annual Gross Cap (\$800 / \$1,000 credits):** Đặt `IncludeCredit: false` để đo tổng tiêu thụ gốc, chừa **\$200 vùng đệm** chống độ trễ Billing Lag 8–24h. Khi chạm \$800 → tự động gắn `EmergencyFreezePolicy` chặn bật EC2 mới.
     * **Monthly Gross Pacing (\$70/tháng):** Cảnh báo sớm nếu tiêu nhanh hơn lộ trình 12 tháng.
     * **Emergency Net Spend (\$1):** Đặt `IncludeCredit: true` — kích hoạt khóa khẩn cấp ngay lập tức nếu phát sinh dù chỉ \$1 tiền thật ngoài credits.
   * **Lớp 2 (EventBridge + Lambda Watchdog — Realtime):**
     * Kiểm tra mỗi **30 phút**: tự động dừng bất kỳ máy EC2 nào chạy liên tục quá `MaxSessionHours` (mặc định **3 giờ/phiên**) hoặc không thuộc danh sách loại máy cho phép (`g5.2xlarge`, `g4dn.2xlarge`, `g4dn.xlarge`, `t3.micro`).
     * **Giờ giới nghiêm hằng đêm (`23:30 GMT+7`):** Tự động dừng toàn bộ EC2 đang chạy để không bao giờ bị quên tắt máy qua đêm.
   * **Lớp 5 (IAM Guardrail Policy):**
     * Tạo IAM User `ue5-cloud-dev` chỉ được phép thao tác trong duy nhất region **`ap-southeast-1` (Singapore)**, chỉ chạy các loại máy đã duyệt, dung lượng EBS tối đa **300 GB**, và **chặn cứng (`Explicit Deny`)** mọi bẫy chi phí ngầm 24/7 (NAT Gateway, Elastic IP, RDS, Load Balancer, máy GPU siêu đắt `p4/p5`).
2. `windows-idle-shutdown.ps1` — **Lớp 3 (Idle Auto-Shutdown):** Cài bên trong máy ảo Windows EC2 bằng Task Scheduler (chạy mỗi 10 phút) để tự tắt Windows khi không có thao tác ≥ 25 phút và CPU < 15%.

---

## Thứ tự triển khai chuẩn (tuyệt đối không đảo bước)

1. **Bước 1:** Đăng ký tài khoản AWS mới, **bật MFA cho tài khoản Root** ngay lập tức.
2. **Bước 2:** Nộp hồ sơ **AWS Activate Founders (\$1,000)** bằng website dự án đã publish lên GitHub Pages. **Chờ Credits được cộng vào mục Billing → Credits** rồi mới chuyển sang bước tiếp theo.
3. **Bước 3:** Mở **AWS CloudFormation** tại region **`ap-southeast-1` (Asia Pacific - Singapore)** → **Create stack → Upload a template file** → chọn `cloudformation-zero-overage.yaml`.
   * Nhập `AlertEmail` của bạn.
   * Tick ô **"I acknowledge that AWS CloudFormation might create IAM resources with custom names"** → **Submit**.
   * **Bắt buộc:** Mở hộp thư email của bạn và bấm **Confirm subscription** từ email `AWS Notification` để nhận cảnh báo realtime.
4. **Bước 4:** Tạo mật khẩu đăng nhập Console + bật MFA cho IAM User `ue5-cloud-dev`. Từ đây về sau **chỉ đăng nhập bằng `ue5-cloud-dev`** (không dùng Root).
5. **Bước 5:** Gửi yêu cầu tăng quota (**Service Quotas → Amazon EC2 → Running On-Demand G and VT instances**) lên **8 vCPUs** tại Singapore để đủ chạy 1 máy `g5.2xlarge`.
6. **Bước 6:** Khởi tạo máy `g5.2xlarge` (Windows Server + NVIDIA Gaming/vWS Driver + Amazon DCV / Parsec), ổ EBS `gp3` 220 GB, đặt UE5 Derived Data Cache vào ổ **450 GB NVMe Instance Store miễn phí**, và cài Task Scheduler cho `windows-idle-shutdown.ps1`:
   ```powershell
   $action = New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File C:\Scripts\windows-idle-shutdown.ps1"
   $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10)
   Register-ScheduledTask -TaskName "UE5-Idle-AutoShutdown" -Action $action -Trigger $trigger -RunLevel Highest -User "SYSTEM"
   ```
7. **Mẹo Ngủ Đông (tiết kiệm tiền EBS khi nghỉ > 7 ngày):** Đẩy toàn bộ code/asset lên **Azure DevOps (Free Git LFS)** → tạo EBS Snapshot (`\$0.05/GB/tháng`) → xóa EBS Volume tạm cho đến khi làm việc lại.
