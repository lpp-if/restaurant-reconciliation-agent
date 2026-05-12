import pandas as pd
from typing import List
from src.models.bill import BillRecord


class DataCleaner:
    @staticmethod
    def clean(records: List[BillRecord]) -> List[BillRecord]:
        cleaned = []
        seen = set()
        for r in records:
            if r.transaction_time is pd.NaT:
                continue
            if r.actual_amount <= 0 and r.refund_amount <= 0:
                continue
            if r.order_id in seen:
                r.status = "重复"
            seen.add(r.order_id)
            cleaned.append(r)
        return cleaned

    @staticmethod
    def to_dataframe(records: List[BillRecord]) -> pd.DataFrame:
        data = []
        for r in records:
            data.append({
                "订单号": r.order_id,
                "平台": r.platform.value,
                "交易时间": r.transaction_time,
                "实付金额": r.actual_amount,
                "优惠金额": r.discount_amount,
                "退款金额": r.refund_amount,
                "手续费": r.commission,
                "实际到账": r.actual_payout,
                "状态": r.status,
            })
        return pd.DataFrame(data)
