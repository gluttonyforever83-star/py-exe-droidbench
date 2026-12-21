import json, os
from pathlib import Path
BASE = Path(os.getenv("APPDATA") or Path.home()/".config")/"DroidBench"
M = lambda n, c, p="Все": {"name": n, "cmd": c, "profile": p}
DEFAULT = {"theme": "Dark", "qss": "", "font": "Consolas", "tools": {}, "layout": "", "geometry": "",
 "ai": {"provider": "openai", "url": "https://api.openai.com/v1", "model": ""},
 "macros": [M("Инфо", "adb -s {serial} shell getprop"), M("Установить APK", "adb -s {serial} install -r {file}"),
  M("Переменные", "fastboot -s {serial} getvar all", "Pixel"), M("Слот", "fastboot -s {serial} --set-active={slot}", "Pixel"),
  M("PIT", "heimdall print-pit", "Samsung"), M("GPT MTK", "mtk printgpt", "MTK"),
  M("GPT EDL", "edl printgpt --portname={com_port}", "Qualcomm")]}
class Config:
    def __init__(self, path=BASE/"config.json"):
        self.path = Path(path); self.data = json.loads(json.dumps(DEFAULT))
        try: self.data.update(json.loads(self.path.read_text("utf-8")))
        except (OSError, ValueError): pass
    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), "utf-8")
