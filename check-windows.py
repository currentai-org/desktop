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

STATE = r"""
Get-CimInstance Win32_Process | ? { $_.Name -in 'currentai-desktop.exe', 'msedgewebview2.exe' } |
  % { "process $($_.ProcessId), started by $($_.ParentProcessId): $($_.Name)" }
Get-Process | ? MainWindowTitle | % { "window of $($_.ProcessName): $($_.MainWindowTitle)" }
Get-WinEvent -FilterHashtable @{LogName='Application'; Level=1,2; StartTime=(Get-Date).AddMinutes(-10)} -ErrorAction Ignore |
  ? Message -match 'currentai-desktop|msedgewebview2' | % { "event: $($_.Message)" }
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$p = New-Object System.Drawing.Bitmap $b.Width, $b.Height
[System.Drawing.Graphics]::FromImage($p).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$p.Save("$PWD\screen.png")
"""


def state():
    """What Windows itself says of the app: its processes, its window and any crash, with a picture of the whole screen."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", STATE], capture_output=True, text=True, timeout=60)
    print((r.stdout + r.stderr)[:6000], Path("app.log").read_text(errors="replace")[-3000:], sep="\n", flush=True)
    return r.stdout


def too_late():
    print("::error::no driver reached the app's window in four minutes; what Windows says of the app is above", flush=True)
    os._exit(1)


running = subprocess.Popen([str(app)], stdout=open("app.log", "w"), stderr=subprocess.STDOUT)
time.sleep(45)
said = state()  # before any driver, so a crash isn't taken for a driver's trouble
if running.poll() is not None:
    sys.exit(f"::error::the app stopped by itself with {running.returncode}")
threading.Timer(240, too_late).start()
while True:  # the timer above ends it
    try:
        socket.create_connection(("127.0.0.1", 9222), 1).close()
        break
    except OSError:
        time.sleep(0.5)
options = webdriver.EdgeOptions()
options.debugger_address = "127.0.0.1:9222"
d = webdriver.Edge(options=options, service=Service(str(Path(os.environ["EDGEWEBDRIVER"], "msedgedriver.exe"))))
text, title = d.execute_script("return [document.body.innerText, document.title]")
d.save_screenshot("first-screen.png")

wrong = []
if not list(menu.rglob(f"{name}.lnk")):
    wrong.append("the Start menu doesn't show the name")
if f"window of currentai-desktop: {name}" not in said:
    wrong.append("Windows shows no window with the name")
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
