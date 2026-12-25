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
