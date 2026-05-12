import pandas as pd
from typing import Dict, List
from src.models.bill import BillRecord
from src.services.data_cleaner import DataCleaner
from datetime import datetime


class ReportGenerator:
    def daily_brief(self, records: List[BillRecord], date: datetime = None) -> str:
        if not records:
            return "无交易数据"

        df = DataCleaner.to_dataframe(records)
        df["日期"] = pd.to_datetime(df["交易时间"]).dt.date
        target = (date or datetime.now()).date()
        daily = df[df["日期"] == target]

        if daily.empty:
            return f"{target} 无交易数据"

        total = len(daily)
        revenue = daily["实付金额"].sum()
        discount = daily["优惠金额"].sum()
        refund = daily["退款金额"].sum()
        commission = daily["手续费"].sum()
        net = daily["实际到账"].sum()
        refund_count = len(daily[daily["退款金额"] > 0])

        pct = daily.groupby("平台")["实付金额"].sum() / revenue * 100

        lines = [f"【{target} 经营简报】"]
        lines.append(f"总订单：{total}单 | 总营收：{revenue:.0f}元 | 净收入：{net:.0f}元")
        lines.append(f"优惠：{discount:.0f}元 | 退款：{refund:.0f}元({refund_count}笔) | 手续费：{commission:.0f}元")
        lines.append("各平台占比：" + " | ".join(f"{p}{v:.0f}%" for p, v in pct.items()))
        return "\n".join(lines)

    def monthly_report(self, records: List[BillRecord], year: int, month: int) -> str:
        if not records:
            return "无交易数据"

        df = DataCleaner.to_dataframe(records)
        df["年月"] = pd.to_datetime(df["交易时间"]).dt.to_period("M")
        monthly = df[df["年月"] == f"{year}-{month:02d}"]

        if monthly.empty:
            return f"{year}年{month}月无交易数据"

        total = len(monthly)
        revenue = monthly["实付金额"].sum()
        refund = monthly["退款金额"].sum()
        commission = monthly["手续费"].sum()
        net = monthly["实际到账"].sum()

        detail = monthly.groupby("平台").agg({
            "订单号": "count", "实付金额": "sum", "退款金额": "sum",
            "手续费": "sum", "实际到账": "sum"
        }).rename(columns={"订单号": "订单数"})

        lines = [f"【{year}年{month}月 财务报表】"]
        lines.append(f"总订单：{total} | 总营收：{revenue:.2f}元 | 净收入：{net:.2f}元")
        lines.append(f"手续费：{commission:.2f}元 | 退款：{refund:.2f}元 | 客单价：{revenue/total:.2f}元")
        lines.append("")
        for p, r in detail.iterrows():
            rate = r["手续费"] / r["实付金额"] * 100 if r["实付金额"] > 0 else 0
            lines.append(f"【{p}】订单{r['订单数']}单 营收{r['实付金额']:.0f}元 手续费{rate:.1f}% 退款{r['退款金额']:.0f}元 净收{r['实际到账']:.0f}元")
        return "\n".join(lines)

    def reconciliation_report(self, reconciliation: Dict) -> str:
        lines = ["=" * 40, "跨平台对账差异报告", "=" * 40]
        lines.append(f"总订单：{reconciliation['总订单数']} | 总营收：{reconciliation['总实付金额']}元")
        lines.append(f"退款：{reconciliation['总退款金额']}元 | 手续费：{reconciliation['总手续费']}元 | 净收：{reconciliation['总实际到账']}元")
        lines.append("")

        summary = reconciliation["平台汇总"]
        if not summary.empty:
            for p, r in summary.iterrows():
                lines.append(f"【{p}】订单{r['订单数']}单 营收{r['实付金额']:.0f}元 退款{r['退款金额']:.0f}元 手续费{r['手续费']:.0f}元 净收{r['实际到账']:.0f}元")

        if reconciliation["差异项"]:
            lines.append("\n【对账差异】")
            for d in reconciliation["差异项"]:
                lines.append(f"  {d['平台']}：应到{d['应到账']}元 实到{d['实际到账']}元 差{d['差异金额']}元")

        if reconciliation["异常项"]:
            lines.append(f"\n【异常订单】{len(reconciliation['异常项'])}笔")
            for a in reconciliation["异常项"][:5]:
                lines.append(f"  {a['订单号']}({a['平台']})：{a['类型']} - {a['说明']}")
        else:
            lines.append("\n【异常订单】无")

        return "\n".join(lines)

    def anomaly_report(self, alerts: List[Dict]) -> str:
        if not alerts:
            return "【异常风险预警】\n\n当前无异常预警"
        lines = [f"【异常风险预警】共{len(alerts)}项"]
        for i, a in enumerate(alerts, 1):
            lines.append(f"\n{i}. {a['类型']} [{a['严重程度']}]")
            if "平台" in a:
                lines.append(f"   平台：{a['平台']}")
            if "订单号" in a:
                lines.append(f"   订单：{a['订单号']}")
            lines.append(f"   说明：{a['说明']}")
            lines.append(f"   建议：{a['建议']}")
        return "\n".join(lines)
