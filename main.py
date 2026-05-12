import os
import sys
import glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.parsers.smart_parser import SmartParser
from src.services.data_cleaner import DataCleaner
from src.services.reconciler import Reconciler
from src.services.anomaly_detector import AnomalyDetector
from src.services.report_generator import ReportGenerator
from src.agent.smart_agent import SmartAgent
from src.scheduler.file_watcher import FileWatcher


class RestaurantAgent:
    def __init__(self, data_dir: str = None):
        self.data_dir = data_dir or os.path.join(os.path.dirname(__file__), "data")
        self.sample_dir = os.path.join(self.data_dir, "sample")
        self.output_dir = os.path.join(self.data_dir, "output")
        self.archive_dir = os.path.join(self.data_dir, "archive")

        self.parser = SmartParser()
        self.reconciler = Reconciler()
        self.anomaly_detector = AnomalyDetector()
        self.report_gen = ReportGenerator()
        self.agent = SmartAgent()
        self.all_records = []

        os.makedirs(self.sample_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.archive_dir, exist_ok=True)

    def load_all(self):
        files = glob.glob(os.path.join(self.sample_dir, "*.xlsx"))
        files += glob.glob(os.path.join(self.sample_dir, "*.xls"))
        for f in files:
            records = self.parser.parse(f)
            self.all_records.extend(records)
            print(f"已加载：{os.path.basename(f)} -> {len(records)}条")

        self.all_records = DataCleaner.clean(self.all_records)
        self.agent.load(self.all_records)
        print(f"共加载 {len(self.all_records)} 条有效记录")

    def load_file(self, path: str):
        records = self.parser.parse(path)
        self.all_records.extend(records)
        self.all_records = DataCleaner.clean(self.all_records)
        self.agent.load(self.all_records)
        print(f"已加载：{os.path.basename(path)} -> {len(records)}条")

    def chat(self, message: str) -> str:
        return self.agent.chat(message)

    def get_alerts(self) -> list:
        return self.agent.get_proactive_alerts()

    def export_all(self):
        recon = self.reconciler.reconcile(self.all_records)
        alerts = self.anomaly_detector.detect(self.all_records)

        df = DataCleaner.to_dataframe(self.all_records)
        df.to_excel(os.path.join(self.output_dir, "多平台账单统一汇总表.xlsx"), index=False)

        with open(os.path.join(self.output_dir, "跨平台对账差异报告.txt"), "w", encoding="utf-8") as f:
            f.write(self.report_gen.reconciliation_report(recon))

        with open(os.path.join(self.output_dir, "每日经营简报.txt"), "w", encoding="utf-8") as f:
            f.write(self.report_gen.daily_brief(self.all_records))

        with open(os.path.join(self.output_dir, "异常风险预警报告.txt"), "w", encoding="utf-8") as f:
            f.write(self.report_gen.anomaly_report(alerts))

        print(f"报表已导出到：{self.output_dir}")

    def watch(self):
        def on_new_file(path):
            self.load_file(path)
            alerts = self.get_alerts()
            for a in alerts:
                print(f"\n⚠️ 预警：{a}")

        watcher = FileWatcher(self.sample_dir, self.archive_dir, on_new_file)
        watcher.watch()


if __name__ == "__main__":
    agent = RestaurantAgent()
    agent.load_all()

    alerts = agent.get_alerts()
    if alerts:
        print("\n" + "=" * 40)
        print("⚠️ 主动预警提醒：")
        for a in alerts:
            print(a)

    print("\n" + "=" * 40)
    print("智能对账Agent已就绪，输入问题开始对话（输入q退出）")
    print("=" * 40)

    while True:
        try:
            question = input("\n你：").strip()
            if question.lower() in ("q", "quit", "exit"):
                break
            if question == "":
                continue
            if question == "导出":
                agent.export_all()
                continue
            if question == "监控":
                agent.watch()
                continue
            response = agent.chat(question)
            print(f"\n{response}")
        except (KeyboardInterrupt, EOFError):
            break

    print("\n再见！")
