## Cấu trúc dự án (Project Structure)

```text
syxtrade/
├── run.py                          # Entry point chạy pipeline theo Scheduler (cron / interval)
├── run-cron.py                     # Entry point chạy one-shot (dùng với OS cron)
├── backtest.py                     # Dispatcher chạy backtest: strategies.<name>.backtest.<name>::run
├── pyproject.toml                  # Cấu hình dự án, dependencies (Python >= 3.12, uv, pytest)
├── uv.lock                         # Lockfile dependencies
├── README.md                       # Tài liệu tổng hợp (sinh tự động bởi scripts/generate_readme.sh)
│
├── core/                           # Lõi nền tảng (Platform Core)
│   ├── scheduler.py                # Scheduler hỗ trợ cron/interval, timezone VN & graceful stop
│   ├── service_loader.py           # Dynamic plugin loader qua importlib
│   ├── log_queue.py                # In-memory event bus giữa các stage
│   ├── utils.py                    # load_config(), DEFAULT_TIMEZONE, now_tz()
│   ├── forfun.py                   # ASCII banner
│   └── service/
│       ├── base_service.py         # BaseServicePlugin (setup, run, teardown, trigger_*)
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
    └── test_core_must_fix.py       # Unit tests cho core, CLI, timezone, stockHistory, Telegram, log, pool
```
