import sys
def title(serial): return f"DroidBenchMirror_{serial}"
def args(serial, bitrate, size, fps):
    return ["scrcpy", "-s", serial, f"--video-bit-rate={bitrate}M", f"--max-size={size}",
            f"--max-fps={fps}", "--no-audio", "--stay-awake", f"--window-title={title(serial)}"]
def find_hwnd(serial):
    if sys.platform != "win32": return 0
    try: import win32gui
    except ImportError: return 0
    return win32gui.FindWindow(None, title(serial))
