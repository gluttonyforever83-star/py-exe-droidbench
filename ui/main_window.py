import sys, threading
from PySide6.QtCore import Qt, QTimer, Signal, QByteArray
from PySide6.QtGui import QWindow, QShortcut, QKeySequence, QFont
from PySide6.QtWidgets import *
from core import ai_assistant as ai, flash_engine as fe, pc_agent, screen_mirror as sm, tools_registry
from core.config_manager import Config
from core.device_monitor import Monitor
from core.process_runner import Runner, build
from .themes import THEMES, qss

def box(*items, cls=QVBoxLayout):
    w = QWidget(); l = cls(w)
    for i in items: l.addWidget(i)
    return w
def row(*items): return box(*items, cls=QHBoxLayout)
def btn(text, fn):
    b = QPushButton(text); b.clicked.connect(lambda _=False: fn()); return b
def combo(items):
    c = QComboBox(); c.addItems(items); return c
def spin(lo, hi, val):
    s = QSpinBox(); s.setRange(lo, hi); s.setValue(val); return s

class MainWindow(QMainWindow):
    logged = Signal(str); found = Signal(dict); answered = Signal(str)
    def __init__(self, config=None, monitor=True):
        super().__init__()
        self.setWindowTitle("DroidBench"); self.resize(1280, 800)
        self.cfg = config or Config(); d = self.cfg.data
        self.devices, self.lines, self.mirror, self.serial_mirror, self.container = {}, [], None, "", None
        self.runner = Runner(self.logged.emit, d["tools"])
        self.logged.connect(self.log); self.found.connect(self.on_devices); self.answered.connect(self.on_answer)
        self.setDockNestingEnabled(True); self.setCentralWidget(QWidget()); self.centralWidget().setMaximumWidth(0)
        for name, title, widget, area in (
            ("dev", "Устройства", self.p_devices(), Qt.LeftDockWidgetArea),
            ("flash", "Прошивка", self.p_flash(), Qt.LeftDockWidgetArea),
            ("screen", "Экран", self.p_screen(), Qt.RightDockWidgetArea),
            ("macro", "Макросы", self.p_macros(), Qt.RightDockWidgetArea),
            ("log", "Логи", self.p_logs(), Qt.BottomDockWidgetArea),
            ("ai", "ИИ", self.p_ai(), Qt.BottomDockWidgetArea)):
            dock = QDockWidget(title); dock.setObjectName(name); dock.setWidget(widget); self.addDockWidget(area, dock)
        if d["geometry"]: self.restoreGeometry(QByteArray.fromBase64(d["geometry"].encode()))
        if d["layout"]: self.restoreState(QByteArray.fromBase64(d["layout"].encode()))
        QShortcut(QKeySequence("Ctrl+Shift+F12"), self, self.stop, context=Qt.ApplicationShortcut)
        self.apply_theme()
        self.watch = QTimer(self); self.watch.timeout.connect(self.check_mirror); self.watch.start(500)
        self.monitor = Monitor(self.found.emit, d["tools"]) if monitor else None

    # панели
    def p_devices(self):
        self.devlist = QListWidget(); self.devlist.currentTextChanged.connect(lambda _: self.placeholder())
        return box(self.devlist, btn("Проверка окружения", self.env), btn("СТОП (Ctrl+Shift+F12)", self.stop))
    def p_screen(self):
        self.br, self.size, self.fps = spin(1, 64, 8), spin(320, 4096, 1280), spin(10, 144, 60)
        self.br.setSuffix(" Мбит"); self.size.setSuffix(" px"); self.fps.setSuffix(" fps")
        self.stub = QLabel("Нет ADB-устройства"); self.stub.setAlignment(Qt.AlignCenter)
        self.reboots = row(*[btn(t, lambda a=a: self.reboot(a)) for t, a in
            (("В систему", ""), ("Recovery", "recovery"), ("Bootloader", "bootloader"))])
        self.host = box(self.stub, self.reboots); self.host.setMinimumSize(320, 320)
        return box(row(self.br, self.size, self.fps), row(btn("Старт", self.start_mirror),
            btn("Открепить в окно", lambda: self.start_mirror(False)), btn("Стоп", self.stop_mirror)), self.host)
    def p_flash(self):
        self.backend = combo(fe.BACKENDS); self.part = QLineEdit("boot"); self.file = QLineEdit()
        self.slot = combo(["", "a", "b"]); self.com = QLineEdit(); self.com.setPlaceholderText("COM-порт")
        def pick():
            p = QFileDialog.getOpenFileName(self)[0]
            if p: self.file.setText(p)
        return box(self.backend, QLabel("Раздел / файл / слот / порт"), self.part, row(self.file, btn("…", pick)),
                   self.slot, self.com, btn("Прошить", self.flash))
    def p_macros(self):
        self.profile = combo(["Все", "Qualcomm", "MTK", "Samsung", "Pixel"]); self.macros = QListWidget()
        self.profile.currentTextChanged.connect(lambda _: self.fill_macros())
        self.macros.itemDoubleClicked.connect(lambda _: self.run_macro()); self.fill_macros()
        return box(self.profile, self.macros, row(btn("Запуск", self.run_macro), btn("Добавить", self.add_macro),
                   btn("Удалить", self.del_macro)))
    def p_logs(self):
        self.logview = QPlainTextEdit(readOnly=True); self.filter = QLineEdit(); self.filter.setPlaceholderText("Фильтр")
        self.filter.textChanged.connect(lambda _: self.logview.setPlainText("\n".join(filter(self.match, self.lines))))
        theme = combo(list(THEMES)); theme.setCurrentText(self.cfg.data["theme"])
        theme.currentTextChanged.connect(lambda t: (self.cfg.data.update(theme=t), self.apply_theme()))
        font = QFontComboBox(); font.setCurrentFont(QFont(self.cfg.data["font"]))
        font.currentFontChanged.connect(lambda f: (self.cfg.data.update(font=f.family()), self.apply_theme()))
        return box(row(self.filter, btn("Экспорт", self.export), theme, font, btn("QSS", self.edit_qss)), self.logview)
    def p_ai(self):
        c = self.cfg.data["ai"]
        self.provider = combo(["openai", "gemini"]); self.provider.setCurrentText(c["provider"])
        self.url, self.model = QLineEdit(c["url"]), QLineEdit(c["model"]); self.model.setPlaceholderText("модель")
        self.mode = combo(["OFF", "ASK", "AUTO"]); self.gui_on = QCheckBox("pyautogui")
        self.ctx_dev, self.ctx_log = QCheckBox("Устройства"), QCheckBox("Логи (100 строк)")
        self.prompt = QLineEdit(); self.chat = QPlainTextEdit(readOnly=True)
        self.prompt.returnPressed.connect(self.send)
        return box(row(self.provider, self.url, self.model, btn("Ключ", self.key)),
            row(QLabel("Агент"), self.mode, self.gui_on, self.ctx_dev, self.ctx_log), self.chat,
            row(self.prompt, btn("Отправить", self.send)))

    # логика
    def serial(self):
        i = self.devlist.currentItem(); return i.text().split()[0] if i else ""
    def match(self, s): return self.filter.text().lower() in s.lower()
    def log(self, s):
        self.lines = (self.lines + [s])[-5000:]
        if self.match(s): self.logview.appendPlainText(s)
    def env(self):
        QMessageBox.information(self, "Окружение", "\n".join(f"{k}: {v or 'НЕТ'}" for k, v in
            tools_registry.check(self.cfg.data["tools"]).items()))
    def on_devices(self, devs):
        if devs == self.devices: return
        cur, self.devices = self.serial(), devs
        self.devlist.clear(); self.devlist.addItems([f"{s}  [{m}]" for s, m in devs.items()])
        keys = list(devs)
        if keys: self.devlist.setCurrentRow(keys.index(cur) if cur in keys else 0)
        if self.serial_mirror and devs.get(self.serial_mirror) != "device": self.stop_mirror()
        self.placeholder()
    def placeholder(self):
        s = self.serial(); mode = self.devices.get(s)
        running = self.mirror is not None
        self.stub.setText("Готово к запуску" if mode == "device" else f"Экран недоступен: {mode or 'нет устройства'}")
        self.stub.setVisible(not self.container); self.reboots.setVisible(not running and bool(mode))
    def reboot(self, target):
        s = self.serial()
        if not s: return
        tool = "fastboot" if self.devices[s] == "fastboot" else "adb"
        self.runner.run([tool, "-s", s, "reboot", *([target] if target else [])])
    def start_mirror(self, embed=True):
        s = self.serial()
        if self.devices.get(s) != "device": return self.log("[ERR] нужен ADB-режим")
        self.stop_mirror()
        self.mirror = self.runner.run(sm.args(s, self.br.value(), self.size.value(), self.fps.value()))
        if not self.mirror: return
        self.serial_mirror = s; self.placeholder()
        if embed and sys.platform == "win32": self.embed(s, self.mirror, 100)
    def embed(self, serial, proc, tries):
        if proc is not self.mirror or proc.poll() is not None: return
        hwnd = sm.find_hwnd(serial)
        if hwnd:
            self.container = QWidget.createWindowContainer(QWindow.fromWinId(hwnd), self.host)
            self.host.layout().addWidget(self.container, 1); self.placeholder()
        elif tries: QTimer.singleShot(100, lambda: self.embed(serial, proc, tries - 1))
        else: self.log("[WARN] окно не найдено за 10 с, scrcpy остаётся отдельным")
    def stop_mirror(self):
        if self.mirror and self.mirror.poll() is None: self.mirror.kill()
        if self.container: self.container.setParent(None); self.container.deleteLater()
        self.mirror, self.container, self.serial_mirror = None, None, ""; self.placeholder()
    def check_mirror(self):
        if self.mirror and self.mirror.poll() is not None: self.stop_mirror()
    def confirm(self, argv, twice=False):
        text = "Выполнить?\n\n" + " ".join(argv)
        if QMessageBox.question(self, "Подтверждение", text) != QMessageBox.Yes: return False
        if not twice: return True
        word, ok = QInputDialog.getText(self, "Возможна потеря данных", text + "\n\nВведите YES")
        return ok and word == "YES"
    def flash(self):
        try: argv = fe.command(self.backend.currentText(), self.part.text(), self.file.text(),
                               self.serial(), self.slot.currentText(), self.com.text())
        except ValueError as e: return self.log(f"[ERR] {e}")
        if self.confirm(argv, True): self.runner.run(argv)
    def fill_macros(self):
        p = self.profile.currentText(); self.macros.clear()
        for i, m in enumerate(self.cfg.data["macros"]):
            if p == "Все" or m["profile"] in (p, "Все"):
                it = QListWidgetItem(f"{m['name']}: {m['cmd']}"); it.setData(Qt.UserRole, i); self.macros.addItem(it)
    def run_macro(self):
        it = self.macros.currentItem()
        if not it: return
        try: argv = build(self.cfg.data["macros"][it.data(Qt.UserRole)]["cmd"], {"serial": self.serial(),
            "file": self.file.text(), "partition": self.part.text(), "slot": self.slot.currentText(), "com_port": self.com.text()})
        except ValueError as e: return self.log(f"[ERR] {e}")
        if argv and (not fe.destructive(argv) or self.confirm(argv, True)): self.runner.run(argv)
    def add_macro(self):
        name, ok = QInputDialog.getText(self, "Макрос", "Название")
        if not ok or not name: return
        cmd, ok = QInputDialog.getText(self, "Макрос", "Команда ({serial} {file} {partition} {slot} {com_port})")
        if ok and cmd:
            self.cfg.data["macros"].append({"name": name, "cmd": cmd, "profile": self.profile.currentText()}); self.fill_macros()
    def del_macro(self):
        it = self.macros.currentItem()
        if it: del self.cfg.data["macros"][it.data(Qt.UserRole)]; self.fill_macros()
    def export(self):
        p = QFileDialog.getSaveFileName(self, "Экспорт", "droidbench.log")[0]
        if p:
            try:
                with open(p, "w", encoding="utf-8") as f: f.write(self.logview.toPlainText())
            except OSError as e: self.log(f"[ERR] {e}")
    def apply_theme(self):
        d = self.cfg.data; self.setStyleSheet(qss(d["theme"], d["qss"]))
        self.logview.setFont(QFont(d["font"], 10))
    def edit_qss(self):
        dlg = QDialog(self); lay = QVBoxLayout(dlg); ed = QPlainTextEdit(self.cfg.data["qss"]); lay.addWidget(ed)
        ed.textChanged.connect(lambda: (self.cfg.data.update(qss=ed.toPlainText()), self.apply_theme()))
        dlg.resize(500, 400); dlg.exec()
    def key(self):
        k, ok = QInputDialog.getText(self, "API-ключ", "Ключ", QLineEdit.Password)
        if ok and k:
            try: ai.set_key(self.provider.currentText(), k)
            except Exception as e: self.log(f"[ERR] keyring: {type(e).__name__}")
    def ai_cfg(self):
        return {"provider": self.provider.currentText(), "url": self.url.text(), "model": self.model.text()}
    def send(self):
        q = self.prompt.text().strip()
        if not q: return
        full = q
        if self.ctx_dev.isChecked(): full += f"\n\nУстройства: {self.devices}"
        if self.ctx_log.isChecked(): full += "\n\nЛоги:\n" + "\n".join(self.lines[-100:])
        self.chat.appendPlainText("> " + q); self.prompt.clear()
        cfg = self.ai_cfg(); self.gen = getattr(self, "gen", 0) + 1; gen = self.gen
        def work():
            try: ans = ai.ask(cfg, full)
            except Exception as e: ans = f"Ошибка ИИ: {type(e).__name__}: {getattr(e, 'code', '')}"
            if gen == self.gen: self.answered.emit(ans)
        threading.Thread(target=work, daemon=True).start()
    def on_answer(self, text):
        self.chat.appendPlainText(text)
        gen = self.gen
        for kind, argv in pc_agent.actions(text):
            if gen != self.gen: break
            verdict = pc_agent.decide(self.mode.currentText(), kind, argv)
            if verdict == "deny" or (kind == "GUI" and not self.gui_on.isChecked()): continue
            if verdict != "auto" and not self.confirm(argv, verdict == "double"): continue
            if gen != self.gen: break
            if kind == "RUN": self.runner.run(argv)
            else:
                try: pc_agent.gui(argv)
                except Exception as e: self.log(f"[ERR] GUI: {e}")
    def stop(self):
        self.gen = getattr(self, "gen", 0) + 1; self.mode.setCurrentText("OFF")
        self.stop_mirror(); self.runner.stop_all(); self.log("[STOP] всё остановлено")
    def closeEvent(self, e):
        if self.monitor: self.monitor.halt.set()
        self.stop_mirror(); self.runner.stop_all()
        d = self.cfg.data; d["ai"] = self.ai_cfg()
        d["layout"] = bytes(self.saveState().toBase64()).decode()
        d["geometry"] = bytes(self.saveGeometry().toBase64()).decode()
        try: self.cfg.save()
        except OSError as err: print(err, file=sys.stderr)
        e.accept()
