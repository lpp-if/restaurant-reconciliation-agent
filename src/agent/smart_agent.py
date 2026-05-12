import re
from typing import List, Optional, Dict
from src.models.bill import BillRecord, Platform
from src.services.data_cleaner import DataCleaner
from src.services.reconciler import Reconciler
from src.services.anomaly_detector import AnomalyDetector
from src.services.report_generator import ReportGenerator
import pandas as pd


class SmartAgent:
    def __init__(self):
        self.records: List[BillRecord] = []
        self.df: pd.DataFrame = pd.DataFrame()
        self.context: List[Dict] = []
        self.reconciler = Reconciler()
        self.anomaly_detector = AnomalyDetector()
        self.report_gen = ReportGenerator()

    def load(self, records: List[BillRecord]):
        self.records = records
        self.df = DataCleaner.to_dataframe(records)

    def chat(self, message: str) -> str:
        self.context.append({"role": "user", "content": message})
        response = self._process(message)
        self.context.append({"role": "assistant", "content": response})
        if len(self.context) > 20:
            self.context = self.context[-20:]
        return response

    def _process(self, msg: str) -> str:
        if not self.records:
            return "还没有加载账单数据，请先导入账单文件到 data/sample/ 目录"

        msg = msg.strip()

        if self._match(msg, ["帮我看看", "分析一下", "总结", "概况"]):
            return self._full_analysis()
        if self._match(msg, ["手续费", "扣了多少", "佣金", "扣点"]):
            return self._answer_commission(msg)
        if self._match(msg, ["赚了多少", "收入", "营收", "净收入", "进账"]):
            return self._answer_revenue(msg)
        if self._match(msg, ["退款", "退了多少", "退单"]):
            return self._answer_refund(msg)
        if self._match(msg, ["哪个平台", "最赚钱", "最不赚钱", "对比", "比较"]):
            return self._answer_compare()
        if self._match(msg, ["订单数", "多少单", "多少笔", "几单"]):
            return self._answer_count(msg)
        if self._match(msg, ["异常", "问题", "风险", "预警"]):
            return self._answer_anomaly()
        if self._match(msg, ["日报", "简报", "今日", "昨天"]):
            return self._answer_daily(msg)
        if self._match(msg, ["月报", "月度", "这个月", "上个月"]):
            return self._answer_monthly(msg)
        if self._match(msg, ["对账", "差异", "核对"]):
            return self._answer_reconciliation()

        return self._answer_general(msg)

    def _match(self, text: str, patterns: List[str]) -> bool:
        return any(p in text for p in patterns)

    def _full_analysis(self) -> str:
        recon = self.reconciler.reconcile(self.records)
        alerts = self.anomaly_detector.detect(self.records)
        lines = [self.report_gen.reconciliation_report(recon)]
        if alerts:
            lines.append("\n" + self.report_gen.anomaly_report(alerts))
        return "\n".join(lines)

    def _answer_commission(self, msg: str) -> str:
        p = self._extract_platform(msg)
        if p:
            p_df = self.df[self.df["平台"] == p]
            total = p_df["手续费"].sum()
            rate = total / p_df["实付金额"].sum() * 100 if p_df["实付金额"].sum() > 0 else 0
            return f"{p}手续费共{total:.0f}元，占营收{rate:.1f}%"
        lines = ["各平台手续费："]
        for platform in self.df["平台"].unique():
            p_df = self.df[self.df["平台"] == platform]
            total = p_df["手续费"].sum()
            rate = total / p_df["实付金额"].sum() * 100 if p_df["实付金额"].sum() > 0 else 0
            lines.append(f"  {platform}：{total:.0f}元（{rate:.1f}%）")
        lines.append(f"合计：{self.df['手续费'].sum():.0f}元")
        return "\n".join(lines)

    def _answer_revenue(self, msg: str) -> str:
        p = self._extract_platform(msg)
        if p:
            p_df = self.df[self.df["平台"] == p]
            return f"{p}营收{p_df['实付金额'].sum():.0f}元，净收{p_df['实际到账'].sum():.0f}元"
        return f"总营收{self.df['实付金额'].sum():.0f}元，净收{self.df['实际到账'].sum():.0f}元"

    def _answer_refund(self, msg: str) -> str:
        p = self._extract_platform(msg)
        if p:
            p_df = self.df[self.df["平台"] == p]
            refund = p_df["退款金额"].sum()
            count = len(p_df[p_df["退款金额"] > 0])
            return f"{p}退款{count}笔，共{refund:.0f}元"
        refund = self.df["退款金额"].sum()
        count = len(self.df[self.df["退款金额"] > 0])
        return f"总退款{count}笔，共{refund:.0f}元"

    def _answer_compare(self) -> str:
        summary = self.df.groupby("平台").agg({
            "实付金额": "sum", "实际到账": "sum", "手续费": "sum"
        })
        summary["利润率"] = summary["实际到账"] / summary["实付金额"] * 100
        best = summary["利润率"].idxmax()
        worst = summary["利润率"].idxmin()
        lines = ["各平台利润率："]
        for p, r in summary.iterrows():
            lines.append(f"  {p}：{r['利润率']:.1f}%（净收{r['实际到账']:.0f}元）")
        lines.append(f"最赚钱：{best} | 最不赚钱：{worst}")
        return "\n".join(lines)

    def _answer_count(self, msg: str) -> str:
        p = self._extract_platform(msg)
        if p:
            return f"{p}共{len(self.df[self.df['平台']==p])}单"
        counts = self.df.groupby("平台").size()
        lines = [f"总订单：{len(self.df)}"]
        for p, c in counts.items():
            lines.append(f"  {p}：{c}单")
        return "\n".join(lines)

    def _answer_anomaly(self) -> str:
        alerts = self.anomaly_detector.detect(self.records)
        return self.report_gen.anomaly_report(alerts)

    def _answer_daily(self, msg: str) -> str:
        return self.report_gen.daily_brief(self.records)

    def _answer_monthly(self, msg: str) -> str:
        now = pd.Timestamp.now()
        return self.report_gen.monthly_report(self.records, now.year, now.month)

    def _answer_reconciliation(self) -> str:
        recon = self.reconciler.reconcile(self.records)
        return self.report_gen.reconciliation_report(recon)

    def _answer_general(self, msg: str) -> str:
        recon = self.reconciler.reconcile(self.records)
        return (
            f"共{recon['总订单数']}笔订单，总营收{recon['总实付金额']:.0f}元，"
            f"净收{recon['总实际到账']:.0f}元。你可以问我具体问题，比如：\n"
            f"- 美团扣了多少手续费？\n"
            f"- 哪个平台最赚钱？\n"
            f"- 有没有异常？\n"
            f"- 今天赚了多少？"
        )

    def get_proactive_alerts(self) -> List[str]:
        alerts = self.anomaly_detector.detect(self.records)
        if not alerts:
            return []
        messages = []
        for a in alerts:
            msg = f"⚠️ {a['类型']}"
            if "平台" in a:
                msg += f"（{a['平台']}）"
            msg += f"：{a['说明']}。建议：{a['建议']}"
            messages.append(msg)
        return messages

    def _extract_platform(self, text: str) -> Optional[str]:
        mapping = {
            "美团": "美团", "饿了么": "饿了么",
            "微信": "微信小程序", "小程序": "微信小程序",
            "线下": "线下收银", "收银": "线下收银",
        }
        for kw, p in mapping.items():
            if kw in text:
                return p
        return None
