import re
BACKENDS = ["fastboot", "heimdall", "mtk", "edl"]
def command(backend, part, file, serial="", slot="", com=""):
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", part): raise ValueError("Неверное имя раздела")
    if not file: raise ValueError("Не выбран файл")
    if backend == "fastboot":
        if not serial: raise ValueError("Нет устройства")
        return ["fastboot", "-s", serial, *([f"--slot={slot}"] if slot else []), "flash", part, file]
    if backend == "heimdall": return ["heimdall", "flash", f"--{part.upper()}", file]
    if backend == "mtk": return ["mtk", "w", part, file]
    if backend == "edl": return ["edl", "w", part, file, *([f"--portname={com}"] if com else [])]
    raise ValueError(backend)
def destructive(argv):
    words = {a.lower() for a in argv[1:]}
    bad = {"erase", "format", "-w", "flash", "flashall", "update", "flashing", "oem", "w", "e", "wf", "wl",
           "es", "ws", "rm", "wipe", "uninstall", "clear", "--repartition", "--wipe_data", "reset"}
    return bool(words & bad) or any(re.search(r"\b(rm|wipe|format|dd|pm clear)\b", w) for w in words)
