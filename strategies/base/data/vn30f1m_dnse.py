import time
from datetime import timedelta
from core.service.base_service import BaseServicePlugin
from core.utils import now_tz
from lib.stockHistory import get_vn30f1m_ohcl_history_data


class DataServiceDNSE(BaseServicePlugin):
    def run(self):
        df = self.get_stock_data()
        self.trigger_after(df, "mix")
        return df

    def get_stock_data(self):
        # 1 year ago (approx 365 days)
        one_year_ago_ts = int((now_tz() - timedelta(days=365)).timestamp())
        for _ in range(15):
            try:
                data = get_vn30f1m_ohcl_history_data(
                    ticker="VN30F1M",
                    resolution=5,
                    from_=one_year_ago_ts,
                    broker="DNSE",
                )
                if data is not None and not data.empty:
                    return data
            except Exception:
                pass
            time.sleep(2)
        return None
