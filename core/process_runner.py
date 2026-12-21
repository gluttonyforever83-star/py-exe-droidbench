import os, shlex, subprocess, threading
from .tools_registry import resolve
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
def build(template, values):
    """Подстановка после разбиения: пробелы в путях не ломают аргументы."""
    out = []
    for tok in shlex.split(template, posix=os.name != "nt"):
        tok = tok.strip('"')
        for k, v in values.items():
            if "{%s}" % k in tok:
                if not v: raise ValueError(f"Не заполнено: {k}")
                tok = tok.replace("{%s}" % k, v)
        out.append(tok)
    return out
class Runner:
    def __init__(self, log, overrides):
        self.log, self.overrides, self.procs = log, overrides, set()
    def run(self, argv, done=None):
        exe = resolve(argv[0], self.overrides)
        if not exe: return self.log(f"[ERR] не найден {argv[0]}")
        self.log("$ " + " ".join(argv))
        try:
            p = subprocess.Popen([exe, *argv[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace", creationflags=FLAGS)
        except OSError as e: return self.log(f"[ERR] {e}")
        self.procs.add(p)
        def pump():
            for line in p.stdout: self.log(line.rstrip())
            code = p.wait(); self.procs.discard(p); self.log(f"[exit {code}] {argv[0]}")
            if done: done(code)
        threading.Thread(target=pump, daemon=True).start()
        return p
    def stop_all(self):
        for p in list(self.procs): p.kill()
