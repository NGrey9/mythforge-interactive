# MythForge Interactive — 100% Cloud Zero-Overage UE5 Workspace

Kho lưu trữ hạ tầng, trang web giới thiệu dự án và cấu hình khóa chi phí tự động cho lộ trình phát triển game **Unreal Engine 5 Vertical Slice** hoàn toàn trên Cloud với chi phí thực tế **\$0**.

## Cấu trúc thư mục
- `aws-guardrails/` — Bộ CloudFormation khóa chi phí 5 lớp trên AWS (Budgets Gross Cap \$800, Net \$1 Kill-Switch, IAM Least-Privilege, EventBridge + Lambda Auto-Shutdown & Curfew, Windows Idle Shutdown Script).
- `docs/` — Website giới thiệu studio & dự án (**MythForge Interactive — Project: Iron Staff**), sẵn sàng publish trực tiếp lên **GitHub Pages** để đủ điều kiện nộp **AWS Activate Founders (\$1,000)**.
- `.devcontainer/` — Môi trường **GitHub Codespaces** (khóa cứng Spending Limit = \$0) cho phát triển C++/Python/AWS CLI hoàn toàn trên trình duyệt.
