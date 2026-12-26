"""Installs the built Windows app on a clean machine and opens it: it shows our name, and Thunderbolt's nowhere.

  check-windows.py <the setup .exe> <name>      (needs tauri-driver, selenium and Microsoft's Edge driver)
"""
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.options import ArgOptions

setup, name = Path(sys.argv[1]).resolve(), sys.argv[2]
subprocess.run([str(setup), "/S"], check=True, timeout=300)
app = Path(os.environ["LOCALAPPDATA"], name, "currentai-desktop.exe")
if not app.exists():
    sys.exit(f"::error::nothing was installed at {app}")
menu = Path(os.environ["APPDATA"], "Microsoft/Windows/Start Menu/Programs")

late = threading.Timer(240, lambda: (print("::error::the app didn't open in four minutes", flush=True), os._exit(1)))
late.start()  # an app that dies at its start leaves the driver waiting for ever
subprocess.Popen([str(Path.home() / ".cargo/bin/tauri-driver.exe"),
                  "--native-driver", str(Path(os.environ["EDGEWEBDRIVER"], "msedgedriver.exe"))])
while True:  # the timer above ends it
    try:
        socket.create_connection(("127.0.0.1", 4444), 1).close()
        break
    except OSError:
        time.sleep(0.5)
options = ArgOptions()
options.set_capability("browserName", "wry")
options.set_capability("tauri:options", {"application": str(app)})
d = webdriver.Remote("http://127.0.0.1:4444", options=options)
time.sleep(45)
text, title = d.execute_script("return [document.body.innerText, document.title]")
d.save_screenshot("first-screen.png")

wrong = []
if not list(menu.rglob(f"{name}.lnk")):
    wrong.append("the Start menu doesn't show the name")
if title != name:
    wrong.append(f"the window's page is called {title!r}")
if name not in text:
    wrong.append("the first screen doesn't show the name")
if "Your organisation's address" not in text:
    wrong.append("the first screen doesn't ask for the organisation's address")
if "Thunderbolt" in text:
    wrong.append("the first screen says Thunderbolt")
print(text[:1500])
print("\n".join(f"::error::{w}" for w in wrong) or "PASS")
sys.stdout.flush()
os._exit(1 if wrong else 0)
