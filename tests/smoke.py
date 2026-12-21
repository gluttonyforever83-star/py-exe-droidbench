import os, sys, tempfile, importlib.util
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import flash_engine as fe, pc_agent as pa, process_runner as pr, device_monitor as dm, config_manager as cm, tools_registry as tr
assert pr.build("adb -s {serial} install {file}", {"serial": "A", "file": "my app.apk"})[-1] == "my app.apk"
assert fe.command("fastboot", "boot", "b.img", "A", "a")[3] == "--slot=a"
assert dm.parse("List of devices attached\nA\tdevice\n", "adb") == {"A": "device"}
assert pa.decide("AUTO", "RUN", ["adb", "devices"]) == "auto"
assert pa.decide("AUTO", "RUN", ["adb", "shell", "getprop;reboot"]) == "ask"
assert pa.decide("AUTO", "RUN", ["fastboot", "erase", "userdata"]) == "double"
assert pa.decide("ASK", "RUN", ["cmd", "/c", "del"]) == "deny"
print("core OK; env:", tr.check())
if importlib.util.find_spec("PySide6"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from ui.main_window import MainWindow
    app = QApplication([])
    w = MainWindow(cm.Config(os.path.join(tempfile.mkdtemp(), "c.json")), monitor=False)
    w.on_devices({"A": "fastboot"}); w.close(); print("GUI OK")
else: print("GUI SKIPPED: нет PySide6")
