"""Installs the built Windows app on a clean machine and opens it: it shows our name, and Thunderbolt's nowhere.

  check-windows.py <the setup .exe> <name>      (needs an administrator and playwright)
"""
import os
import subprocess
import sys
import threading
import time
import winreg
from pathlib import Path

from playwright.sync_api import sync_playwright

from member import no_cloud_for_a_member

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
    print("::error::nothing reached the app's window in four minutes; what Windows says of the app is above", flush=True)
    os._exit(1)


running = subprocess.Popen([str(app)], stdout=open("app.log", "w"), stderr=subprocess.STDOUT)
time.sleep(45)
said = state()  # before any driver, so a crash isn't taken for a driver's trouble
if running.poll() is not None:
    sys.exit(f"::error::the app stopped by itself with {running.returncode}")
late = threading.Timer(240, too_late)
late.daemon = True  # an error below ends the run at once
late.start()
# Playwright takes any version of the app's browser part; Microsoft's Edge driver refuses every version but its own.
page = sync_playwright().start().chromium.connect_over_cdp("http://127.0.0.1:9222").contexts[0].pages[0]
text, title = page.inner_text("body"), page.title()
page.screenshot(path="first-screen.png")

wrong = []
if not list(menu.rglob(f"{name}.lnk")):
    wrong.append("the Start menu doesn't show the name")
if f"window of currentai-desktop: {name}" not in said:
    wrong.append("Windows shows no window with the name")
if title != name:
    wrong.append(f"the window's page is called {title!r}")
if name not in text:
    wrong.append("the first screen doesn't show the name")
if "organisation's address" not in text:
    wrong.append("the first screen doesn't ask for the organisation's address")
if "Thunderbolt" in text:
    wrong.append("the first screen says Thunderbolt")
wrong += no_cloud_for_a_member(lambda script: page.evaluate("() => {" + script + "}"))
# TRIAL, not to merge: does the app come in front of a window the person is using, as after a sign-in in the browser?
import ctypes

late.cancel()
user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = ctypes.c_void_p
COVER = """
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object System.Windows.Forms.Form
$f.Text = 'cover'; $f.WindowState = 'Maximized'
$f.Add_Shown({ $f.Activate() }); [System.Windows.Forms.Application]::Run($f)
"""


def front():
    """The title and the program of the window in front."""
    window, title, process = user32.GetForegroundWindow(), ctypes.create_unicode_buffer(200), ctypes.c_ulong()
    user32.GetWindowTextW(ctypes.c_void_p(window), title, 200)
    user32.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(process))
    return f"{title.value!r}, process {process.value}, the app's is {running.pid}"


def click():
    """A real click in the middle of the screen, so the window there had the person's last input."""
    user32.SetCursorPos(user32.GetSystemMetrics(0) // 2, user32.GetSystemMetrics(1) // 2)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)


cover = subprocess.Popen(["powershell", "-NoProfile", "-Sta", "-Command", COVER])
time.sleep(10)
for turn in range(1, 6):
    click()
    time.sleep(3)
    print(f"TRIAL {turn}, before: {front()}", flush=True)
    if turn == 1:
        state()
        Path("screen.png").replace("trial-before.png")
    page.evaluate("() => void window.__TAURI_INTERNALS__.invoke('show_main_window')")
    time.sleep(3)
    print(f"TRIAL {turn}, after: {front()}", flush=True)
    if turn == 1:
        state()
        Path("screen.png").replace("trial-after.png")
    user32.ShowWindow(ctypes.c_void_p(user32.FindWindowW(None, name)), 6)  # minimised, so the next click is on the cover
    time.sleep(2)
cover.kill()
print(text[:1500])
print("\n".join(f"::error::{w}" for w in wrong) or "PASS")
sys.stdout.flush()
os._exit(1 if wrong else 0)
