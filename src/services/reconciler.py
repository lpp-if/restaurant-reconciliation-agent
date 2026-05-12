import pandas as pd
from typing import Dict, List
from src.models.bill import BillRecord
from src.services.data_cleaner import DataCleaner


class Reconciler:
    def reconcile(self, records: List[BillRecord]) -> Dict:
        df = DataCleaner.to_dataframe(records)
        if df.empty:
            return self._empty_result()

        platform_summary = df.groupby("平台").agg({
            "订单号": "count",
            "实付金额": "sum",
            "退款金额": "sum",
            "手续费": "sum",
            "实际到账": "sum",
        }).rename(columns={"订单号": "订单数"})

        differences = self._find_differences(df)
        anomalies = self._find_anomalies(df)

        return {
            "平台汇总": platform_summary,
            "差异项": differences,
            "异常项": anomalies,
            "总订单数": len(df),
            "总实付金额": round(df["实付金额"].sum(), 2),
            "总退款金额": round(df["退款金额"].sum(), 2),
            "总手续费": round(df["手续费"].sum(), 2),
            "总实际到账": round(df["实际到账"].sum(), 2),
        }

    def _empty_result(self):
        return {
            "平台汇总": pd.DataFrame(),
            "差异项": [],
            "异常项": [],
            "总订单数": 0,
            "总实付金额": 0,
            "总退款金额": 0,
            "总手续费": 0,
            "总实际到账": 0,
        }

    def _find_differences(self, df: pd.DataFrame) -> List[Dict]:
        diffs = []
        for platform in df["平台"].unique():
            p_df = df[df["平台"] == platform]
            expected = p_df["实付金额"].sum() - p_df["手续费"].sum()
            actual = p_df["实际到账"].sum()
            diff = abs(expected - actual)
            if diff > 0.01:
                diffs.append({
                    "平台": platform,
                    "应到账": round(expected, 2),
                    "实际到账": round(actual, 2),
                    "差异金额": round(diff, 2),
                })
        return diffs

    def _find_anomalies(self, df: pd.DataFrame) -> List[Dict]:
        anomalies = []
        for _, row in df.iterrows():
            if row["退款金额"] > row["实付金额"]:
                anomalies.append({
                    "订单号": row["订单号"],
                    "平台": row["平台"],
                    "类型": "退款超额",
                    "说明": f"退款{row['退款金额']}元超过实付{row['实付金额']}元",
                })
            if row["手续费"] > row["实付金额"] * 0.3:
                anomalies.append({
                    "订单号": row["订单号"],
                    "平台": row["平台"],
                    "类型": "手续费异常",
                    "说明": f"手续费{row['手续费']}元超过实付30%",
                })
        return anomalies
