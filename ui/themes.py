THEMES = {"Dark": ("#1e1f22", "#2b2d31", "#e6e6e6", "#4c8dff"), "Light": ("#f4f5f7", "#ffffff", "#202124", "#1a73e8"),
          "Matrix": ("#000000", "#08140b", "#5cff7a", "#1f8f3a"), "Ocean": ("#0d1b2a", "#1b263b", "#e0e1dd", "#2a9d8f")}
def qss(name, extra=""):
    bg, panel, fg, acc = THEMES.get(name, THEMES["Dark"])
    return (f"QWidget{{background:{bg};color:{fg}}}QLineEdit,QPlainTextEdit,QListWidget,QComboBox,QSpinBox"
            f"{{background:{panel};border:1px solid {acc};padding:3px}}QPushButton{{background:{panel};border:1px solid {acc};"
            f"padding:5px}}QPushButton:hover{{background:{acc}}}QDockWidget::title{{background:{panel};padding:4px}}\n{extra}")
