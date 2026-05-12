import pandas as pd
from typing import Dict, List
from src.models.bill import BillRecord
from src.services.data_cleaner import DataCleaner


class AnomalyDetector:
    def detect(self, records: List[BillRecord]) -> List[Dict]:
        if not records:
            return []

        df = DataCleaner.to_dataframe(records)
        alerts = []
        alerts.extend(self._check_refund_rate(df))
        alerts.extend(self._check_commission_rate(df))
        alerts.extend(self._check_duplicate_orders(df))
        alerts.extend(self._check_large_refunds(df))
        alerts.extend(self._check_refund_spike(df))
        return alerts

    def _check_refund_rate(self, df: pd.DataFrame) -> List[Dict]:
        alerts = []
        for platform in df["平台"].unique():
            p_df = df[df["平台"] == platform]
            total = p_df["实付金额"].sum()
            refund = p_df["退款金额"].sum()
            if total > 0 and refund / total > 0.1:
                alerts.append({
                    "类型": "退款率异常",
                    "平台": platform,
                    "严重程度": "高",
                    "说明": f"退款率{refund/total:.1%}，超过10%警戒线",
                    "建议": "核查退款订单，排查是否存在恶意退款",
                })
        return alerts

    def _check_commission_rate(self, df: pd.DataFrame) -> List[Dict]:
        alerts = []
        for platform in df["平台"].unique():
            p_df = df[df["平台"] == platform]
            total = p_df["实付金额"].sum()
            commission = p_df["手续费"].sum()
            if total > 0 and commission / total > 0.2:
                alerts.append({
                    "类型": "手续费异常",
                    "平台": platform,
                    "严重程度": "中",
                    "说明": f"手续费率{commission/total:.1%}，超过20%",
                    "建议": "核查平台费率是否与合同一致",
                })
        return alerts

    def _check_duplicate_orders(self, df: pd.DataFrame) -> List[Dict]:
        alerts = []
        dups = df[df.duplicated(subset=["订单号"], keep=False)]
        if not dups.empty:
            for oid in dups["订单号"].unique():
                count = len(dups[dups["订单号"] == oid])
                alerts.append({
                    "类型": "重复订单",
                    "订单号": oid,
                    "严重程度": "高",
                    "说明": f"订单号重复{count}次",
                    "建议": "核查是否为重复录入或系统错误",
                })
        return alerts

    def _check_large_refunds(self, df: pd.DataFrame) -> List[Dict]:
        alerts = []
        large = df[df["退款金额"] > 500]
        for _, row in large.iterrows():
            alerts.append({
                "类型": "大额退款",
                "订单号": row["订单号"],
                "平台": row["平台"],
                "严重程度": "中",
                "说明": f"退款金额{row['退款金额']}元",
                "建议": "核查退款原因",
            })
        return alerts

    def _check_refund_spike(self, df: pd.DataFrame) -> List[Dict]:
        alerts = []
        df_copy = df.copy()
        df_copy["日期"] = pd.to_datetime(df_copy["交易时间"]).dt.date
        daily_refund = df_copy.groupby("日期")["退款金额"].sum()
        if len(daily_refund) >= 7:
            recent_7 = daily_refund.tail(7).mean()
            today = daily_refund.iloc[-1]
            if recent_7 > 0 and today > recent_7 * 1.5:
                alerts.append({
                    "类型": "退款率飙升",
                    "严重程度": "高",
                    "说明": f"今日退款{today:.0f}元，近7日均值{recent_7:.0f}元，高出{(today/recent_7-1)*100:.0f}%",
                    "建议": "立即核查今日退款订单",
                })
        return alerts
