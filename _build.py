import PyInstaller.__main__
PyInstaller.__main__.run(["--noconfirm","--onefile","--noconsole","--name","droidbench","--runtime-hook","_rt_hook.py","main.py"])
