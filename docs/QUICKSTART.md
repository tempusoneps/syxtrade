## Khởi chạy nhanh (Quickstart)

### 1. Yêu cầu môi trường
- **Python:** `>= 3.12` (khai báo tại `.python-version`)
- **Trình quản lý gói khuyến nghị:** [`uv`](https://docs.astral.sh/uv/)

### 2. Cài đặt dependencies

```bash
# Đồng bộ môi trường từ pyproject.toml & uv.lock
uv sync

# Hoặc cài đặt kèm công cụ dev (JupyterLab, ipykernel)
uv sync --extra dev
```

### 3. Kiểm tra cấu hình strategy trước khi chạy

Sử dụng `scripts/validate_config.py` để xác nhận toàn bộ module path và class trong `config.json` đều import được:

```bash
uv run python scripts/validate_config.py -s base -v
uv run python scripts/validate_config.py -s vnps -v
```

### 4. Chạy các chế độ

#### Chạy theo lịch (Scheduler Loop — Live / Replay)
```bash
# Chạy với config mặc định (config/config.json)
./start-syxtrade.sh

# Hoặc chạy một strategy cụ thể
uv run python run.py -s base
uv run python run.py -s vnps
```

#### Chạy một lần duy nhất (One-shot — phù hợp OS Cron)
```bash
uv run python run-cron.py -s base
uv run python run-cron.py -s vnps
```

#### Chạy Backtest
```bash
# Chạy backtest mặc định
uv run python backtest.py -s vnps

# Xuất thêm báo cáo thống kê JSON (nếu strategy hỗ trợ)
uv run python backtest.py -s <strategy_name> --stats-json
```

### 5. Chạy bằng Docker (không cần setup Python cục bộ)
```bash
cp .env.example .env
STRATEGY=base docker compose up --build
```

### 6. Chạy bộ kiểm thử (Tests)
```bash
uv sync --extra dev
uv run pytest
```
