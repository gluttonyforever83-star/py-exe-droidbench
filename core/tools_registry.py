import shutil, importlib.util
TOOLS = ["adb", "fastboot", "scrcpy", "heimdall", "mtk", "edl"]
MODULES = {"pywin32": "win32gui", "pyautogui": "pyautogui", "keyring": "keyring"}
def resolve(name, overrides=None):
    return (overrides or {}).get(name) or shutil.which(name)
def check(overrides=None):
    r = {t: resolve(t, overrides) for t in TOOLS}
    r.update({k: "ok" if importlib.util.find_spec(v) else None for k, v in MODULES.items()})
    return r
