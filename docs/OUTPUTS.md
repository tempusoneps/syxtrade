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
