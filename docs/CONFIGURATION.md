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
