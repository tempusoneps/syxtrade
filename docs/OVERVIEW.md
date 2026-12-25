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
