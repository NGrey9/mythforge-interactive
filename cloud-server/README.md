# Project: 54 — Native Cloud GPU Game Server & Thin Browser Streamer (`\$0.00`)

> **Kiến trúc:** 100% logic game (**Native C++20 `libproject54_core.so/.dll`**) và 100% đồ họa (**Server-Side OpenGL Deferred PBR + Multi-Bounce SSGI + 24-Step Shadowed Volumetric God-Rays + 12-Step POM + 4-Mip Dual-Kawase Optical Halation + Bodycam 1954 Optics**) chạy trực tiếp trên **GPU Máy Chủ (Cloud GPU)**. Trình duyệt Chrome của bạn chỉ là **Thin Video Player (`WebGL: 0%`)** nhận luồng khung hình thời gian thực và gửi chuột/bàn phím ngược lên server!

---

## 3 Chế Độ Hosting / Serving Chính Thức (`\$0.00`, 0% Vi Phạm ToS, 0% Rủi Ro Thẻ)

### 1. Kaggle Cloud GPU (`NVIDIA Tesla T4 x2 · 32 GB VRAM · 30 giờ/tuần · \$0.00`)
* **Notebook đã đồng bộ trực tiếp lên tài khoản Kaggle `nhannt910`:**
  * File cục bộ: `cloud-server/kaggle/project54_cloud_gpu_playable.ipynb`
  * URL Kaggle: `https://www.kaggle.com/code/nhannt910/project54-cloud-gpu-playable`
* **Cơ chế hợp chuẩn 100% Kaggle AUP (KHÔNG dùng tunnel bị chặn như `ngrok`/`cloudflared`):**
  * Tự động biên dịch `libproject54_core.so` (`g++ -O3 -std=c++20`) trên Linux Cloud.
  * Khởi chạy **NVIDIA Tesla T4 EGL (`4096×4096` PCSS Shadows + `2K` Poly Haven CC0 Scans)** — không cần Xorg.
  * Stream tương tác trực tiếp ngay trong tab trình duyệt Kaggle thông qua giao thức chính thức **Jupyter `ipywidgets.Image` + `ipyevents`** (và tự động xuất 3 ảnh chuẩn `1920×1080` vào `/kaggle/working/project54_t4_renders/`).

### 2. Google Colab Free (`NVIDIA Tesla T4 · 16 GB VRAM · \$0.00` — Pointer Lock 1:1 FPS!)
* **1-Click Mở Trực Tiếp Từ GitHub:**
  * `https://colab.research.google.com/github/NGrey9/mythforge-interactive/blob/main/cloud-server/colab/Project54_Colab_T4_Cloud_Playable.ipynb`
* **Cơ chế hợp chuẩn 100% Google Colab:**
  * Chạy `cloud-server/server.py --cloud-2k` trên NVIDIA Tesla T4 EGL và phục vụ thẳng ra trình duyệt bằng **`google.colab.output.serve_kernel_port_as_iframe(8055)`** (hỗ trợ **Pointer Lock chuột 1:1 FPS**, WebSocket nhị phân `30–45 FPS`, và âm thanh chiến trường WebAudio, không cần tunnel ngoài).

### 3. Self-Hosted / AWS GPU Server (`g4dn.xlarge` / `g5.2xlarge` / Docker NVIDIA EGL / Local Native Server)
* **Chạy trực tiếp trên máy chủ Windows/Linux bất kỳ:**
  ```bash
  python cloud-server/native/build_native.py
  python cloud-server/server.py --host 127.0.0.1 --port 8055 --width 1280 --height 720 --fps 35
  ```
  Sau đó mở trình duyệt tại **`http://localhost:8055/`** (`WebGL: 0%`).
* **Docker GPU (AWS EC2 / Cloud Linux NVIDIA):**
  ```bash
  docker build -f cloud-server/Dockerfile.gpu -t project54-cloud-server .
  docker run --rm --gpus all -p 8055:8055 project54-cloud-server
  ```

---

## Điều Khiển Trong Trình Duyệt (Thin Client — `WebGL: 0%`)
* **Click vào màn hình game:** Khóa chuột FPS (`Pointer Lock`) kết nối trực tiếp vào **`FreeAimController` C++20** trên server.
* **`WASD`** Di chuyển · **`Shift`** Chạy nước rút · **`Q / E`** Nghiêng người khỏi góc tường · **`C`** Ngồi (`105 cm`) · **`Z`** Bò trườn 360° (`38 cm`).
* **`Chuột Trái`** Bắn (giật lò xo bậc 2 C++20 + đạn xuyên vật liệu) · **`Chuột Phải`** Ngắm đầu ruồi ADS.
* **`1 / 2 / 3 / 4`** Đổi vũ khí (`Mosin-Nagant M44 5/5`, `PPSh-41 71/71`, `Sten Mk II 32/32`, `MAT-49 32/32` / `Bom Ba Càng`).
* **`R`** Thay đạn (`Giữ R` kiểm tra đạn Diegetic) · **`Giữ H`** Quấn băng cầm máu · **`B`** Kích nổ khối thuốc nổ `960 kg TNT` Đồi A1 · **`F9`** Bật/tắt chế độ **Zero-HUD Bodycam** thuần túy.
