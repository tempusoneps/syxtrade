<!-- This file is generated from docs/*.md by scripts/generate_readme.sh. Do not edit it directly. -->

# syxtrade (TempusOnePs)

**Modular, Connectable, and Scalable Quant & Algo Trading Platform** cho thị trường phái sinh VN30F1M, cổ phiếu VN, Crypto, Forex và Vàng.

![System Design](TempusOnePs.png)

## Tổng quan (Overview)

`syxtrade` (**TempusOnePs**) là nền tảng giao dịch thuật toán mở theo kiến trúc **Modular Plugin Pipeline**. Người dùng và đội ngũ phát triển chỉ cần viết các plugin chiến lược (hoặc tái sử dụng plugin có sẵn) và khai báo trong `config/config.json` để vận hành cả **Live Trading**, **One-shot Cron**, và **Backtest** mà không cần sửa mã nguồn core.

Mọi chiến lược chạy qua luồng 4 giai đoạn tiêu chuẩn:

```text
Data ──► Signals (In-Process / Multiprocessing) ──► Execution ──► Log (Console / File / MySQL / Telegram)
```

### Nguyên tắc thiết kế cốt lõi
- **Plug-and-Play qua Config:** Bật/tắt hoặc thay thế từng thành phần (nguồn dữ liệu, tín hiệu, thực thi lệnh, kênh log) ngay trong `config.json` qua dynamic `importlib`.
- **An toàn vận hành (Production-Oriented):** Bọc lỗi theo từng tick, luôn flush log và gửi cảnh báo khi có exception, hỗ trợ graceful shutdown (`SIGINT`/`SIGTERM`), và chuẩn hóa múi giờ `Asia/Ho_Chi_Minh`.
- **Tách biệt Platform và Private Strategy:** Nền tảng cung cấp sẵn chiến lược mẫu công khai (`strategies/base/`, `strategies/vnps/`), đồng thời `.gitignore` tự động bảo vệ các chiến lược nội bộ đặt trong `strategies/<private_strategy>/`.

---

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

---

## Cấu hình (Configuration)

### 1. Vị trí file cấu hình
- Khi truyền `-s <strategy_name>`: hệ thống đọc `strategies/<strategy_name>/config/config.json`.
- Khi không truyền `-s`: hệ thống đọc `config/config.json` tại thư mục gốc.

### 2. Cấu trúc `config.json`

```json
{
  "cron": "*/5 9,10,11,13,14 * * 1-5",
  "interval": 5,
  "timezone": "Asia/Ho_Chi_Minh",
  "pipeline": {
    "data": [
      {
        "name": "vn30f1m_dnse",
        "path": "strategies.vnps.data.vn30f1m_dnse",
        "class": "DataServiceDNSE",
        "enabled": true
      }
    ],
    "signals": [
      {
        "name": "ema_cross.signal",
        "path": "strategies.vnps.signals.ema_cross",
        "class": "EMACrossSignalPlugin",
        "enabled": true
      }
    ],
    "execution": [
      {
        "name": "base.simple_worker",
        "path": "strategies.base.execution.simple_worker",
        "class": "SimpleWorkerExecutionService",
        "enabled": true
      }
    ],
    "log": [
      {
        "name": "vnps.print_msg",
        "path": "strategies.vnps.log.print_msg",
        "class": "LogPrintService",
        "enabled": true
      },
      {
        "name": "vnps.storage_file",
        "path": "strategies.vnps.log.to_file",
        "class": "LogFileService",
        "enabled": true,
        "backup_count": 14
      }
    ]
  }
}
```

### 3. Bảng tham số cấu hình chính

| Trường | Bắt buộc | Mặc định | Mô tả |
| :--- | :---: | :--- | :--- |
| `cron` | Tùy chọn | `null` | Biểu thức cron (ưu tiên hơn `interval` nếu cả hai cùng khai báo). |
| `interval` | Tùy chọn | `null` | Chu kỳ lặp theo giây. Ở chế độ replay, loop dừng khi Data plugin trả về `None` hoặc DataFrame rỗng. |
| `timezone` | Tùy chọn | `"Asia/Ho_Chi_Minh"` | Múi giờ chuẩn cho `Scheduler` và timestamp log lỗi. |
| `pipeline.<stage>[].name` | Có | — | Tên định danh plugin trong log và `meta_data`. |
| `pipeline.<stage>[].path` | Có | — | Python module path (dùng dấu `.`, ví dụ `strategies.base.signals.ema_cross`). |
| `pipeline.<stage>[].class` | Có | — | Tên class kế thừa `BaseServicePlugin` trong module trên. |
| `pipeline.<stage>[].enabled` | Tùy chọn | `true` | Đặt `false` để tạm tắt plugin mà không cần xóa cấu hình. |

### 4. Biến môi trường (`.env`)

Tạo file `.env` tại thư mục gốc (được bỏ qua bởi `.gitignore`) khi dùng MySQL hoặc Telegram:

```env
# MySQL Log Service
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=tempusone

# Telegram Alert Service (ưu tiên hơn lib/telegram_api.json)
TELEGRAM_BOT_ID=123456789
TELEGRAM_BOT_KEY=your_bot_secret_key
TELEGRAM_CHAT_ID=your_chat_id

# Entrade Broker (vnbrokers)
ENTRADE_INVESTOR_ID=your_investor_id
ENTRADE_INVESTOR_ACCOUNT_ID=your_investor_account_id
ENTRADE_BEARER_TOKEN=your_jwt_token
# Hoặc trỏ tới file token sinh bởi `uv run vnbrokers token --broker entrade -o ./entrade_token.txt`
# ENTRADE_TOKEN_FILE=./entrade_token.txt
# ENTRADE_BANK_MARGIN_PORTFOLIO_ID=123
```

> Nếu không đặt biến môi trường Telegram, [`lib/telegram_api.py`](lib/telegram_api.py) sẽ tự động fallback sang file `lib/telegram_api.json` (tham khảo mẫu `lib/telegram_api.json.sample`).
> Với Entrade live execution (`strategies.vnps.execution.live_worker`), bạn có thể sinh JWT token bằng CLI `uv run vnbrokers token --broker entrade --username ... --password ... -o ./entrade_token.txt` rồi truyền qua `ENTRADE_BEARER_TOKEN` hoặc `ENTRADE_TOKEN_FILE`.

---

## Đầu ra & Quan sát hệ thống (Outputs & Observability)

Mọi sự kiện trong một tick (`trigger_before`, `trigger_after`, `trigger_result`, `trigger_around`, `trigger_error`) được đẩy vào `TempusOnePsLogQueue`, sau đó stage **LOG** đọc và xuất đồng thời ra các kênh đã bật trước khi dọn hàng đợi (`clear_all()`).

| Kênh đầu ra | Plugin mẫu | Vị trí / Đích đến | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Console (stdout)** | `ExampleLogPrintService` / `LogPrintService` | Terminal stdout | In banner khởi động và từng bản ghi sự kiện trong tick. |
| **Rotating File Log** | `ExampleLogFileService` / `LogFileService` | `logs/example.log`, `logs/vnps_strategy.log` | Dùng `TimedRotatingFileHandler` xoay vòng mỗi nửa đêm (`backup_count=14`), JSON lines với `default=str`. Có thể ghi đè đường dẫn qua `log_path` trong config. |
| **MySQL Database** | `LogMySQLService` | Bảng `syxtrade_logs` / `syxtrade_signals` | Tự động tạo bảng khi `setup()`, lưu lịch sử tín hiệu và timestamp UTC/VN. |
| **Telegram Bot** | `SendTelegrameService` | Chat ID qua Telegram Bot API (`POST` JSON, `timeout=5s`) | Lọc và gửi ngay các sự kiện có `around` (vào/đóng lệnh) hoặc `error` (lỗi pipeline/broker). |
| **Backtest Artifacts** | `strategies/<name>/backtest/<name>.py` | `returns_curve.png`, `stats.json` | In báo cáo thống kê ra console, xuất biểu đồ đường cong lợi nhuận và file JSON khi truyền `--stats-json`. |

### Xử lý lỗi trong tick
Nếu bất kỳ plugin nào ở stage `data`, `signals`, hoặc `execution` ném exception:
1. Traceback được ghi ra `stderr`.
2. Hệ thống đẩy sự kiện `pipeline.trigger_error` (kèm `timestamp` theo múi giờ cấu hình, `strategy_name`, và nội dung lỗi) vào `log_queue`.
3. Stage `log` vẫn chạy trong khối `finally` để đảm bảo file log và cảnh báo Telegram nhận được thông báo lỗi trước khi dọn hàng đợi.

---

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

---

## Kiến trúc hệ thống (Architecture)

```mermaid
flowchart TD
    Entry["Entry Points\nrun.py | run-cron.py | backtest.py"] --> Loader["ServiceLoader & Config\ncore/utils.py | core/service_loader.py"]
    Loader --> Sched["Scheduler (Asia/Ho_Chi_Minh)\ncore/scheduler.py"]
    Sched --> Data["1. DATA Stage\n(Sequential -> OHLCV DataFrame)"]
    Data --> Signals["2. SIGNALS Stage\nTempusOnePsSignal (In-Process / spawn Pool)"]
    Signals --> Exec["3. EXECUTION Stage\n(Sequential -> Broker / Simulator)"]
    Exec --> Log["4. LOG Stage\n(Console / Rotating File / MySQL / Telegram)"]
    Data -.-> Bus["TempusOnePsLogQueue\n(In-Memory Event Bus)"]
    Signals -.-> Bus
    Exec -.-> Bus
    Bus --> Log
```

### 1. Vòng đời & Hợp đồng plugin (`BaseServicePlugin`)
Mọi plugin trong `data`, `signals`, `execution`, và `log` đều kế thừa `core.service.base_service.BaseServicePlugin` (hoặc các abstract contract có type hints: `BaseDataPlugin`, `BaseSignalPlugin`, `BaseExecutionPlugin`, `BaseLogPlugin`):

```text
setup()    ──► gọi 1 lần lúc khởi động (mở kết nối DB/file, nạp model)
run(data)  ──► gọi mỗi tick theo lịch Scheduler
teardown() ──► luôn gọi trong khối finally khi thoát / nhận SIGINT / SIGTERM
```

### 2. Hợp đồng dữ liệu (DataFrame & Signal Contract)
- **Data plugin:** `run()` trả về `pd.DataFrame` có `DatetimeIndex` (`Date`, giờ VN) và các cột `Open`, `High`, `Low`, `Close`, `Volume`; trả về `None` (hoặc DataFrame rỗng) khi hết dữ liệu replay hoặc ngoài khung giờ giao dịch.
- **Signal plugin:** Nhận `df.copy()` độc lập, trả về dict:
  ```python
  {
      "data": df[["my_indicator", "my_signal"]],  # hoặc None để bỏ qua
      "meta_data": {"service_name": self.name},
  }
  ```
  Các giá trị tín hiệu chuẩn được định nghĩa tại `core.service.base_signal.SignalConfig` (`buy`, `sell`, `close`, `close.buy`, `close.sell`, `switch.to.buy`, `switch.to.sell`, `""`).
- **Execution plugin:** Đọc thanh nến mới nhất (`data.iloc[-1]`) từ DataFrame đã merge toàn bộ cột signal để quyết định mở/đóng lệnh.
- **Log plugin:** Đọc danh sách sự kiện từ `self.log_queue.get_all()` và ghi ra đích tương ứng.

### 3. Viết nhanh một Signal Plugin mới

```python
from core.service.base_service import BaseServicePlugin
from core.service.base_signal import SignalConfig


class MySignalPlugin(BaseServicePlugin):
    def run(self, data):
        data["my_signal"] = SignalConfig.NO_SIGNAL
        # Tính toán chỉ báo và gán SignalConfig.BUY_SIGNAL / SELL_SIGNAL...
        return {
            "data": data[["my_signal"]],
            "meta_data": {"service_name": self.name},
        }
```

---

## Cấu trúc dự án (Project Structure)

```text
syxtrade/
├── run.py                          # Entry point chạy pipeline theo Scheduler (cron / interval)
├── run-cron.py                     # Entry point chạy one-shot (dùng với OS cron)
├── start-syxtrade.sh               # Script khởi chạy nhanh run.py với config mặc định (config/config.json)
├── backtest.py                     # Dispatcher chạy backtest: strategies.<name>.backtest.<name>::run
├── pyproject.toml                  # Cấu hình dự án, dependencies (Python >= 3.12, uv, pytest)
├── uv.lock                         # Lockfile dependencies
├── Dockerfile                      # Đóng gói container production (Python 3.12 + uv + TZ VN)
├── docker-compose.yml              # Khởi chạy nhanh bằng Docker Compose
├── .env.example                    # Mẫu biến môi trường (DB, Telegram, vnbrokers Entrade)
├── README.md                       # Tài liệu tổng hợp (sinh tự động bởi scripts/generate_readme.sh)
│
├── .github/workflows/
│   └── ci.yml                      # GitHub Actions CI (pytest, validate_config, smoke test)
│
├── core/                           # Lõi nền tảng (Platform Core)
│   ├── scheduler.py                # Scheduler hỗ trợ cron/interval, timezone VN & graceful stop
│   ├── service_loader.py           # Dynamic plugin loader qua importlib + schema validation
│   ├── log_queue.py                # In-memory event bus giữa các stage
│   ├── utils.py                    # load_config(), validate_pipeline_config(), DEFAULT_TIMEZONE, now_tz()
│   ├── forfun.py                   # ASCII banner
│   ├── plugins/                    # Built-in plugins dùng chung (Data, Execution Simulator, Log)
│   │   ├── data.py                 # DnseDataPlugin, CsvReplayDataPlugin
│   │   ├── execution.py            # BrokerSimulator, SimulatorExecutionPlugin
│   │   └── log.py                  # ConsoleLogPlugin, RotatingFileLogPlugin, MySqlLogPlugin, TelegramLogPlugin
│   └── service/
│       ├── base_service.py         # BaseServicePlugin, BaseDataPlugin, BaseExecutionPlugin, BaseLogPlugin
│       ├── base_signal.py          # SignalConfig, BaseSignalPlugin, TempusOnePsSignal
│       └── base_execution.py       # DEFAULT_EXECUTION_PAYLOAD
│
├── lib/                            # Tích hợp & tiện ích dùng chung
│   ├── stockHistory.py             # Lấy dữ liệu OHLCV (DNSE, SSI, VPS, VNDirect) & mã đáo hạn VN30F1M
│   ├── telegram_api.py             # Gửi cảnh báo Telegram (POST JSON, timeout, .env / fallback JSON)
│   └── telegram_api.json.sample    # Mẫu file cấu hình Telegram
│
├── strategies/                     # Các chiến lược (Plugin Packages)
│   ├── base/                       # Chiến lược mẫu cơ bản (CSV/DNSE data, EMA cross, simulator, log)
│   └── vnps/                       # Chiến lược mẫu VN30F1M (EMA, MACD, XGBoost, live/log/backtest)
│                                   # (Các chiến lược private đặt tại strategies/<name>/ được .gitignore)
│
├── scripts/                        # Script tiện ích & kiểm tra
│   ├── validate_config.py          # Validate module path & class trong config.json
│   ├── generate_readme.sh          # Sinh README.md từ docs/*.md
│   ├── generate_agents_markdown.sh # Sinh AGENTS.md / GEMINI.md / CLAUDE.md từ docs/.ai/
│   ├── print_project_tree.py       # In cây thư mục dự án
│   ├── move_libs_to_venv.sh        # Symlink thư viện local vào venv
│   └── pull_updated_code.sh        # Cập nhật mã nguồn
│
├── docs/                           # Tài liệu dự án
│   ├── OVERVIEW.md                 # Tổng quan nền tảng
│   ├── QUICKSTART.md               # Hướng dẫn cài đặt & chạy nhanh
│   ├── CONFIGURATION.md            # Cấu hình config.json & .env
│   ├── OUTPUTS.md                  # Kênh log, cảnh báo & kết quả backtest
│   ├── FEATURES.md                 # Danh sách tính năng chính
│   ├── ARCHITECTURE.md             # Kiến trúc pipeline & hợp đồng plugin
│   ├── STRUCTURE.md                # Cấu trúc thư mục dự án
│   └── .ai/                        # Quy chuẩn dành cho AI Coding Agent & Git Conventions
│
└── tests/                          # Bộ kiểm thử (pytest)
    ├── test_core_must_fix.py       # Unit tests cho core, CLI, timezone, stockHistory, Telegram, log, pool
    └── test_core_platform.py       # Unit tests cho schema validation, built-in plugins, rollover ticker, base fixes
```
