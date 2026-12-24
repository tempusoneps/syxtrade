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
