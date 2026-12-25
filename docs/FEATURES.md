## Tính năng nổi bật (Features)

- **Kiến trúc Pipeline 4 giai đoạn tách biệt:** `Data → Signals → Execution → Log`, dễ dàng thay đổi nguồn dữ liệu (CSV replay ↔ DNSE live) hoặc bộ thực thi (Simulator ↔ Broker live) chỉ bằng sửa `config.json`.
- **Dynamic Service Loader (`core/service_loader.py`):** Nạp plugin động qua `importlib`, truyền `name`, `config`, `log_queue`, và `mode` thống nhất cho mọi service.
- **Tối ưu thực thi Signal (`core/service/base_signal.py`):**
  - Chạy trực tiếp **in-process** khi chỉ có 1 signal plugin (loại bỏ overhead pickle DataFrame).
  - Tự động dùng **persistent `mp.Pool` với `spawn` context** khi chạy song song nhiều signal plugin (tránh deadlock `fork()` với ONNXRuntime/XGBoost/OpenMP).
- **Scheduler bền bỉ & chuẩn múi giờ (`core/scheduler.py`):** Hỗ trợ cả **Cron expression** (`croniter`) và **Interval loop**, chuẩn hóa múi giờ `Asia/Ho_Chi_Minh`, tự hồi phục khi một tick gặp lỗi và hỗ trợ dừng sạch qua `SIGINT`/`SIGTERM`.
- **Tích hợp thị trường Việt Nam (`lib/stockHistory.py`, `vnbrokers`):** Lấy dữ liệu OHLCV lịch sử từ DNSE, SSI, VPS, VNDirect; tự động quy đổi timestamp sang giờ Việt Nam, tính mã hợp đồng phái sinh VN30F1M theo ngày đáo hạn (thứ Năm tuần thứ 3 của tháng), và kết nối đặt lệnh phái sinh (DNSE, Entrade, Simulator) qua package [`vnbrokers`](https://github.com/tempusoneps/vnbrokers).
- **Bộ cảnh báo & nhật ký đa kênh:** Console, Rotating File Log (`TimedRotatingFileHandler`), MySQL, và Telegram Bot API (`POST` JSON có timeout).
- **Built-in Plugins dùng sẵn (`core/plugins/`):** Cung cấp sẵn `DnseDataPlugin`, `CsvReplayDataPlugin`, `SimulatorExecutionPlugin`, `ConsoleLogPlugin`, `RotatingFileLogPlugin`, `MySqlLogPlugin`, `TelegramLogPlugin` — người viết strategy mới chỉ cần viết Signal + `config.json`.
- **Validate Schema & CI tự động:** `core.utils.validate_pipeline_config()` kiểm tra schema cấu hình và timezone ngay lúc khởi động; `scripts/validate_config.py` + GitHub Actions CI (`.github/workflows/ci.yml`) kiểm thử tự động mỗi PR/push.
- **Sẵn sàng đóng gói Docker:** Kèm `Dockerfile`, `docker-compose.yml`, `.dockerignore`, và `.env.example` để triển khai nhanh với múi giờ `Asia/Ho_Chi_Minh`.
- **Công cụ kiểm tra & Backtest tích hợp:** `scripts/validate_config.py` kiểm tra toàn bộ plugin trước khi chạy; `backtest.py -s <name>` tự động dispatch tới runner backtest riêng của từng chiến lược (hỗ trợ `backtesting.py` và `tempusonebt`).
