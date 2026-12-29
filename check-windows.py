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
playwright = sync_playwright().start()
page = playwright.chromium.connect_over_cdp("http://127.0.0.1:9222").contexts[0].pages[0]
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
# TRIAL, not to merge: does a timer in the app keep its pace while another window covers the whole screen?
late.cancel()
COVER = """
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object System.Windows.Forms.Form
$f.FormBorderStyle = 'None'; $f.WindowState = 'Maximized'; $f.TopMost = $true
$f.Add_Shown({ $f.Activate() }); [System.Windows.Forms.Application]::Run($f)
"""
def at(script):
    """Runs one script in the app. The driver makes a page act as if in front, so it is connected only this long."""
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        try:
            return browser.contexts[0].pages[0].evaluate(script)
        finally:
            browser.close()


playwright.stop()
at("() => { window.ticks = []; setInterval(() => window.ticks.push([Date.now(), document.visibilityState, document.hasFocus()]), 3000) }")
time.sleep(30)
covered = time.time()
cover = subprocess.Popen(["powershell", "-NoProfile", "-Sta", "-Command", COVER])
time.sleep(10)
state()  # the picture shows whether the screen is covered
time.sleep(8 * 60)
shown = time.time()
at("() => void window.__TAURI_INTERNALS__.invoke('show_main_window')")
time.sleep(5)
for minute in range(-1, 9):
    of = [t for t in at("() => window.ticks") if minute <= (t[0] / 1000 - covered) / 60 < minute + 1 and t[0] / 1000 < shown]
    print(f"TRIAL minute {minute} from the covering: {len(of)} ticks of 20 {of[-1:]}", flush=True)
state()
cover.kill()
print(text[:1500])
print("\n".join(f"::error::{w}" for w in wrong) or "PASS")
sys.stdout.flush()
os._exit(1 if wrong else 0)
