import pandas as pd
from typing import List
from src.models.bill import BillRecord, Platform
from src.parsers.smart_detector import detect_file


class SmartParser:
    def parse(self, file_path: str) -> List[BillRecord]:
        platform, df, col_map = detect_file(file_path)
        records = []
        for _, row in df.iterrows():
            try:
                record = BillRecord(
                    order_id=str(self._get(row, col_map, "order_id", "")),
                    platform=platform,
                    transaction_time=pd.to_datetime(
                        self._get(row, col_map, "transaction_time", None),
                        errors="coerce"
                    ),
                    actual_amount=self._to_float(
                        self._get(row, col_map, "actual_amount", 0)
                    ),
                    discount_amount=self._to_float(
                        self._get(row, col_map, "discount_amount", 0)
                    ),
                    refund_amount=self._to_float(
                        self._get(row, col_map, "refund_amount", 0)
                    ),
                    commission=self._to_float(
                        self._get(row, col_map, "commission", 0)
                    ),
                )
                if record.transaction_time is not pd.NaT:
                    records.append(record)
            except Exception:
                continue
        return records

    def _get(self, row, col_map, field, default):
        if field in col_map:
            return row.get(col_map[field], default)
        return default

    def _to_float(self, value) -> float:
        if pd.isna(value):
            return 0.0
        if isinstance(value, str):
            value = value.replace("¥", "").replace(",", "").replace("￥", "").strip()
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0
