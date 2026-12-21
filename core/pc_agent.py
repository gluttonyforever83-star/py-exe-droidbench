import re, shlex
from .flash_engine import destructive
ALLOWED = {"adb", "fastboot", "heimdall", "mtk", "edl"}
def actions(text):
    out = []
    for kind, rest in re.findall(r"^\s*(RUN|GUI):\s*(.+?)\s*$", text, re.M):
        try: argv = shlex.split(rest)
        except ValueError: continue
        if argv: out.append((kind, argv))
    return out
def whitelisted(argv):
    if any(c in a for a in argv for c in ";&|<>$`\n"): return False
    tool, rest = argv[0], argv[1:]
    if rest[:1] == ["-s"]: rest = rest[2:]
    if tool == "adb":
        return rest in (["devices"], ["get-state"], ["logcat", "-d"], ["shell", "dumpsys", "battery"]) or rest[:2] == ["shell", "getprop"]
    return tool == "fastboot" and (rest == ["devices"] or (len(rest) == 2 and rest[0] == "getvar"))
def decide(mode, kind, argv):
    """deny | auto | ask | double"""
    if mode == "OFF" or (kind == "RUN" and argv[0] not in ALLOWED): return "deny"
    if kind == "RUN" and destructive(argv): return "double"
    if kind == "RUN" and mode == "AUTO" and whitelisted(argv): return "auto"
    return "ask"
def gui(argv):
    import pyautogui
    if argv[0] == "click" and len(argv) == 3: pyautogui.click(int(argv[1]), int(argv[2]))
    elif argv[0] == "type": pyautogui.write(" ".join(argv[1:]), interval=0.02)
    else: raise ValueError("Неизвестное GUI-действие")
