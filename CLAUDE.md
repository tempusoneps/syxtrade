# Agent Guide

This file is generated from project documentation. Do not edit it directly.


# AI Agent Guidelines — syxtrade (TempusOnePs)

Tài liệu này định hình vai trò, tư duy kỹ thuật và các quy chuẩn hành vi cho AI Coding Agent khi tham gia phát triển, bảo trì và mở rộng nền tảng giao dịch thuật toán **syxtrade (TempusOnePs)**.

---

## 1. Vai Trò & Tôn Chỉ Kỹ Thuật (Persona & Core Philosophy)

- **Vai trò:** Bạn đóng vai trò là một **Senior Quantitative Systems Engineer & Trading Platform Architect**.
- **Tư duy nền tảng giao dịch (Trading Platform Mindset):**
  - Mục tiêu của `syxtrade` là một **open modular plugin platform**: người dùng/team chỉ cần viết plugin strategy + `config.json` rồi cắm vào chạy mà không phải tự cấu hình hạ tầng Python phức tạp.
  - Mọi thay đổi ở `core/` và `lib/` đều có thể ảnh hưởng trực tiếp tới các strategy đang chạy live tiền thật — ưu tiên tuyệt đối **tính ổn định, tương thích ngược (backward compatibility), và an toàn khi gặp lỗi mạng/dữ liệu**.
  - Không bao giờ để bot chết âm thầm giữa phiên: lỗi ở 1 tick phải được log, cảnh báo (Telegram/File/DB) và không làm sập vòng lặp scheduler; khi dừng tiến trình phải luôn chạy `teardown()`.
- **Tư duy kỹ thuật phần mềm (Engineering Mindset):**
  - **TDD (Test-Driven Development):** Viết test cho hành vi cốt lõi trước hoặc song song khi sửa bug/thêm tính năng, xác nhận test pass trước khi kết thúc.
  - **Single Responsibility Principle (SRP):** Mỗi stage (`data`, `signals`, `execution`, `log`) và mỗi plugin chỉ đảm nhận một nhiệm vụ rõ ràng.
  - **Minimal & Clean Code:** Giữ thay đổi nhỏ gọn, tránh thêm layer/dependency thừa khi stdlib hoặc cấu trúc hiện có đã đáp ứng tốt.

---

## 2. Quy Trình Làm Việc Tiêu Chuẩn Cho Agent (Workflow)

```mermaid
flowchart TD
    Init["0. Session Onboarding: kiểm tra Git Branch & trạng thái repo"] --> A["1. Đọc docs (.ai/architecture.md, docs/.ai/, pyproject.toml)"]
    A --> B["2. Xác định phạm vi task & kiểm tra code liên quan"]
    B --> C["3. Viết / cập nhật Unit Test trong tests/"]
    C --> D["4. Hiện thực hóa mã nguồn trong core/, lib/, scripts/, strategies/"]
    D --> E["5. Chạy pytest & scripts/validate_config.py xác nhận PASS 100%"]
    E --> F["6. Kiểm tra an toàn vận hành (timezone, teardown, error handling, secrets)"]
    F --> G["7. Cập nhật tài liệu liên quan & Commit theo Conventional Commits"]
```

### 2.1. Giao Thức Khởi Động Phiên Làm Việc (Session Onboarding)
Do AI Agent không có bộ nhớ vĩnh viễn giữa các phiên, **mỗi phiên mới phải thực hiện các bước sau** trước khi code:
1. **Kiểm tra Git Branch:** Chạy `git branch --show-current` để xác định luồng phiên bản hiện tại (ví dụ: `develop/v1.2`, `dev`, hoặc `master`).
2. **Kiểm tra lịch sử gần đây:** Chạy `git log --oneline -10` và `git status` để nắm tiến độ và thay đổi đang dở.
3. **Đọc tài liệu cốt lõi:**
   - [`.ai/architecture.md`](../../.ai/architecture.md) để nắm kiến trúc pipeline (`Data → Signals → Execution → Log`).
   - [`docs/.ai/GIT_CONVENTIONS.md`](./GIT_CONVENTIONS.md) để tuân thủ quy chuẩn nhánh và commit.
4. **Báo cáo định hướng:** Tóm tắt ngắn gọn nhánh hiện tại, trạng thái repo và phạm vi công việc dự kiến khi bắt đầu tác vụ mới phức tạp.

### 2.2. Các bước bắt buộc khi thực hiện task
1. **Tôn trọng ranh giới Platform vs Private Strategy:**
   - Các strategy ví dụ công khai nằm ở `strategies/base/` và `strategies/vnps/`.
   - Các strategy private (ví dụ `strategies/magnus/`, `strategies/quantautoml/`) là repo riêng bị `.gitignore` — không đẩy code/secret/test riêng của strategy private vào repo chính `syxtrade`.
2. **Không tự ý mở rộng phạm vi (Zero Scope Creep):**
   - Chỉ giải quyết đúng task được giao, áp dụng nguyên tắc YAGNI.
3. **Evidence Before Assertions (Bằng chứng thực nghiệm):**
   - Không bao giờ tuyên bố hoàn thành nếu chưa chạy `pytest`, `scripts/validate_config.py -s <strategy>`, hoặc smoke test thực tế (`run-cron.py -s base`) và xác nhận output thành công.

---

## 3. Nguyên Tắc An Toàn Hệ Thống Giao Dịch (Trading Safety Directives)

1. **Múi giờ tường minh (Explicit Timezone):**
   - Toàn bộ lịch chạy (`Scheduler`), kiểm tra phiên giao dịch VN30F1M (`09:00–11:30`, `13:00–14:45`), cắt lệnh EOD (`14:25`), và chuyển đổi timestamp dữ liệu phải dùng chuẩn `Asia/Ho_Chi_Minh` qua `core.utils.now_tz()` / `ZoneInfo("Asia/Ho_Chi_Minh")`. Không dùng `datetime.now()` naive phụ thuộc đồng hồ server.
2. **Không nuốt lỗi mạng & dữ liệu (No Silent Failures):**
   - Các hàm gọi API broker/market data (như `lib/stockHistory.py`) và cảnh báo (`lib/telegram_api.py`) **bắt buộc có `timeout`**, kiểm tra HTTP status (`raise_for_status()`), và raise exception rõ ràng khi lỗi để lớp gọi retry hoặc cảnh báo — tuyệt đối không trả về `[]` im lặng.
3. **Pipeline bền bỉ & Graceful Shutdown:**
   - Lỗi trong 1 tick không được làm chết tiến trình `run.py`; phải đẩy event lỗi vào `log_queue`, luôn flush stage `log`, và dọn sạch `log_queue` trong `finally`.
   - Luôn xử lý `SIGINT`/`SIGTERM` để chạy `teardown()` của `TempusOnePsSignal` và mọi plugin (đóng pool, file handler, DB connection).
4. **An toàn Multiprocessing (`spawn` vs `fork`):**
   - Trong `TempusOnePsSignal`: chạy trực tiếp in-process khi chỉ có 1 signal plugin; khi có từ 2 signal plugin trở lên phải dùng `mp.get_context("spawn")` để tránh deadlock với các thư viện multi-thread (`onnxruntime`, `xgboost`, OpenMP).
5. **Hợp đồng Plugin & Log Serialization:**
   - Signal plugin phải trả về `{"data": df_new_cols, "meta_data": {"service_name": self.name}}` (hoặc `"data": None` nếu bỏ qua).
   - File log phải dùng rotating handler ghi vào `logs/` và luôn serialize JSON với `default=str` để không crash khi gặp `numpy`/`pandas` types.
6. **Bảo mật Credentials:**
   - Mọi API key/token/password (DB, Telegram, Broker) phải đọc từ biến môi trường (`.env`) hoặc file secret nằm trong `.gitignore`, tuyệt đối không hardcode và không truyền token/nội dung nhạy cảm qua URL query string không encode.

---

## 4. Hướng Dẫn Debug & Xử Lý Sự Cố (Root-Cause Debugging)

Khi gặp lỗi test thất bại hoặc ngoại lệ lúc chạy pipeline:
- **Tìm nguyên nhân gốc rễ (Root Cause):** Không sửa tạm assertion trong test hay `except: pass` để che lỗi.
- **Trace theo từng stage pipeline:** Kiểm tra lần lượt `Data` (DataFrame rỗng/None, index timezone, thiếu cột OHLCV) → `Signals` (schema trả về, NaN, pickling khi chạy multi-signal) → `Execution` (trạng thái vị thế, broker response) → `Log` (JSON serialization, kết nối file/DB/Telegram).
- **Kiểm tra biên (Edge Cases):** Ngoài giờ giao dịch (`df is None`), DataFrame rỗng (`df.empty`), mạng timeout / HTTP 5xx, ký tự đặc biệt trong log/Telegram, ngày đáo hạn hợp đồng phái sinh (thứ Năm tuần thứ 3 của tháng).

# Rules — syxtrade (TempusOnePs)

1. **Tài liệu luôn được cập nhật đồng bộ theo code:** Mọi thay đổi về mã nguồn, cấu hình, CLI, kiến trúc hoặc cấu trúc thư mục bắt buộc phải cập nhật tương ứng trong `docs/` (và chạy lại `scripts/generate_readme.sh`, `scripts/generate_agents_markdown.sh` khi có thay đổi liên quan) trước khi hoàn tất hoặc commit.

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

# Git Conventions — syxtrade (TempusOnePs)

Tài liệu này quy định các tiêu chuẩn làm việc với Git, cấu trúc commit message, quy ước đặt tên nhánh và vệ sinh repository cho dự án **syxtrade (TempusOnePs)**.

---

## 1. Cấu Trúc Nhánh (Branching Strategy)

Dự án duy trì cấu trúc nhánh tinh gọn theo các phiên bản phát hành chính:

### 1.1. Các Nhánh Chính Của Dự Án (Core Branches)
- **`master`**: Nhánh sản xuất (production-ready). Chứa mã nguồn ổn định nhất của các phiên bản đã nghiệm thu và phát hành chính thức.
- **`dev`**: Nhánh tích hợp chung (nếu đang dùng làm nhánh phát triển liên tục).
- **`develop/v<major>.<minor>`** (ví dụ: **`develop/v1.2`**): Nhánh phát triển chính theo từng mốc phát hành của nền tảng `syxtrade`. Mọi task/PR của phiên bản đó được tích hợp vào nhánh này trước khi merge về `master`.

### 1.2. Nhánh Dành Riêng Cho Contributor / Task (Working Branches)
Khi phát triển tính năng mới hoặc sửa lỗi tách biệt, phân nhánh từ nhánh `develop/v*` tương ứng theo quy ước:
- **`feature/<scope>-<task>`**: Phát triển tính năng hoặc plugin/sub-system mới (Ví dụ: `feature/core-builtin-plugins`, `feature/cli-docker-setup`).
- **`fix/<issue-name>`**: Sửa lỗi logic, bug runtime, lỗi cấu hình (Ví dụ: `fix/run-cron-strategy-flag`, `fix/stock-history-timeout`).
- **`refactor/<component-name>`**: Tái cấu trúc mã nguồn mà không thay đổi hành vi chức năng.

---

## 2. Chuẩn Commit Message (Conventional Commits)

Định dạng bắt buộc:
```text
<type>(<scope>): <mô tả ngắn gọn bằng thể mệnh lệnh (imperative)>

[Phần thân (body) mô tả chi tiết lý do và sự thay đổi - Tùy chọn]

[Footer tham chiếu issue hoặc PR - Tùy chọn]
```

### 2.1. Danh mục Types
- **`feat`**: Tính năng mới, plugin mới hoặc năng lực mới của nền tảng.
- **`fix`**: Sửa lỗi runtime, lỗi CLI/config, lỗi timezone, lỗi mạng/log/execution.
- **`test`**: Bổ sung hoặc chỉnh sửa unit test, integration test, fixtures trong `tests/`.
- **`refactor`**: Tái cấu trúc code (tách module, dọn trùng lặp, chuẩn hóa interface) không thay đổi hành vi.
- **`perf`**: Cải tiến hiệu năng (ví dụ: chạy single-signal in-process, vector hóa tính toán).
- **`docs`**: Cập nhật tài liệu kỹ thuật, README, hướng dẫn strategy, hoặc tài liệu AI (`docs/`, `.ai/`).
- **`chore`**: Cập nhật dependencies (`pyproject.toml`, `uv.lock`), `.gitignore`, CI/CD, Docker, linter.

### 2.2. Danh mục Scopes chuẩn của dự án
- `(core)`: `core/` — `scheduler`, `service_loader`, `log_queue`, `utils`, base service/signal/execution classes.
- `(cli)`: `run.py`, `run-cron.py`, `backtest.py` — entry points và CLI arguments.
- `(lib)`: `lib/` — `stockHistory`, `telegram_api`, các adapter dùng chung.
- `(data)`: Data plugins (DNSE, CSV replay, market feeds).
- `(signals)`: Signal plugins và `TempusOnePsSignal` runner.
- `(execution)`: Execution plugins, broker adapters, simulators.
- `(log)`: Log plugins (console, rotating file, MySQL, Telegram).
- `(backtest)`: Backtest dispatcher và runner.
- `(scripts)`: `scripts/` — `validate_config.py`, utility scripts.
- `(strategies)`: Strategy mẫu công khai (`strategies/base/`, `strategies/vnps/`).
- `(ai)` / `(docs)`: Tài liệu trong `docs/`, `docs/.ai/`, `.ai/`, `README.md`.
- `(setup)`: `pyproject.toml`, `uv.lock`, `.gitignore`, Docker, CI.

### 2.3. Ví dụ chuẩn
```text
fix(core): harden pipeline runtime, CLI, timezone, I/O, logging, and signal pool
feat(plugins): extract shared DNSE data and rotating file log plugins
test(core): add unit tests for scheduler error recovery and VN timezone conversion
docs(ai): adapt AI agent guidelines and git conventions for syxtrade
chore(setup): remove unused aiocron and click dependencies from pyproject.toml
```

---

## 3. Tần Suất Commit & Quy Tắc Vệ Sinh (Git Hygiene)

1. **Commit theo từng đơn vị thay đổi nhỏ (Atomic Commits):**
   - Commit ngay sau khi hoàn thành một nhóm thay đổi nhất quán và đã chạy `pytest` + `scripts/validate_config.py` PASS.
   - Không gom nhiều thay đổi không liên quan (ví dụ vừa refactor core vừa cập nhật docs không liên quan) vào một commit lớn.
2. **Những thứ TUYỆT ĐỐI KHÔNG commit:**
   - **Secrets & Credentials:** `.env`, `lib/telegram_api.json`, `config/config.json`, `**-private.py`, `**-private.sh`, API keys/tokens/passwords.
   - **Private Strategies:** Các thư mục strategy riêng (như `strategies/magnus/`, `strategies/quantautoml/`) và file test/spec riêng của chúng.
   - **Runtime state & Logs:** `logs/`, `*.log`, `worker.pl` (pickle state của live worker).
   - **Cache & Môi trường cục bộ:** `.venv/`, `venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.idea/`, `.vscode/`.
   - **Dữ liệu/model dung lượng lớn không cần thiết:** File dataset lịch sử lớn hoặc artifact sinh ra khi chạy backtest/live.
