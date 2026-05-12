import os
import time
import shutil
from typing import Callable, Set


class FileWatcher:
    def __init__(self, watch_dir: str, archive_dir: str, callback: Callable):
        self.watch_dir = watch_dir
        self.archive_dir = archive_dir
        self.callback = callback
        self.seen: Set[str] = set()

    def scan_once(self):
        if not os.path.exists(self.watch_dir):
            return
        for f in os.listdir(self.watch_dir):
            if f.endswith((".xlsx", ".xls")) and f not in self.seen:
                path = os.path.join(self.watch_dir, f)
                self.seen.add(f)
                try:
                    self.callback(path)
                    self._archive(path, f)
                except Exception as e:
                    print(f"处理 {f} 失败：{e}")

    def watch(self, interval: int = 5):
        print(f"监控目录：{self.watch_dir}")
        print("按 Ctrl+C 停止")
        while True:
            self.scan_once()
            time.sleep(interval)

    def _archive(self, path: str, filename: str):
        os.makedirs(self.archive_dir, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(filename)
        dest = os.path.join(self.archive_dir, f"{name}_{ts}{ext}")
        shutil.move(path, dest)
        print(f"已归档：{filename} -> {os.path.basename(dest)}")
