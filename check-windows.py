"""Installs the built Windows app on a clean machine and opens it: it shows our name, and Thunderbolt's nowhere.

  check-windows.py <the setup .exe> <name>      (needs an administrator, selenium and Microsoft's Edge driver)
"""
import os
import socket
import subprocess
import sys
import threading
import time
import winreg
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.edge.service import Service

setup, name = Path(sys.argv[1]).resolve(), sys.argv[2]
subprocess.run([str(setup), "/S"], check=True, timeout=300)
app = Path(os.environ["LOCALAPPDATA"], name, "currentai-desktop.exe")
if not app.exists():
    sys.exit(f"::error::nothing was installed at {app}")
menu = Path(os.environ["APPDATA"], "Microsoft/Windows/Start Menu/Programs")

# A program started by an administrator, as here, opens its window to a driver only by this machine-wide setting:
# https://github.com/tauri-apps/wry/issues/1782
with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments") as key:
    winreg.SetValueEx(key, app.name, 0, winreg.REG_SZ, "--remote-debugging-port=9222")

late = threading.Timer(240, lambda: (print("::error::the app didn't open in four minutes", flush=True), os._exit(1)))
late.start()
running = subprocess.Popen([str(app)])
while True:  # the timer above ends it
    if running.poll() is not None:
        print(f"::error::the app stopped by itself with {running.returncode}", flush=True)
        os._exit(1)
    try:
        socket.create_connection(("127.0.0.1", 9222), 1).close()
        break
    except OSError:
        time.sleep(0.5)
time.sleep(45)
options = webdriver.EdgeOptions()
options.debugger_address = "127.0.0.1:9222"
d = webdriver.Edge(options=options, service=Service(str(Path(os.environ["EDGEWEBDRIVER"], "msedgedriver.exe"))))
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
