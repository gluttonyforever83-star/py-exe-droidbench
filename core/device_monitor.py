import subprocess, threading
from .tools_registry import resolve
from .process_runner import FLAGS
def parse(text, mode):
    out = {}
    for line in text.splitlines():
        p = line.split()
        if len(p) >= 2 and p[1] in ("device", "recovery", "sideload", "unauthorized", "offline", "fastboot", "fastbootd"):
            out[p[0]] = p[1] if mode == "adb" else "fastboot"
    return out
class Monitor:
    def __init__(self, callback, overrides):
        self.cb, self.overrides, self.halt = callback, overrides, threading.Event()
        threading.Thread(target=self.loop, daemon=True).start()
    def loop(self):
        while not self.halt.is_set():
            found = {}
            for tool in ("adb", "fastboot"):
                exe = resolve(tool, self.overrides)
                if not exe: continue
                try:
                    r = subprocess.run([exe, "devices"], capture_output=True, text=True, timeout=8, creationflags=FLAGS)
                    found.update(parse(r.stdout, tool))
                except (OSError, subprocess.TimeoutExpired): pass
            if not self.halt.is_set(): self.cb(found)
            self.halt.wait(2)
