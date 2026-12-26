"""Opens the built app on a clean machine: it shows our name, and asks nothing of Thunderbolt's own servers.

  check.py <the .deb> <name>      (needs sudo, xvfb, tcpdump, qemu-user, webkit2gtk-driver, tauri-driver and selenium)
"""
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.options import ArgOptions

deb, name = Path(sys.argv[1]).resolve(), sys.argv[2]
app = "/usr/bin/currentai-desktop"
subprocess.run(["sudo", "apt-get", "install", "-y", "-q", str(deb)], check=True, stdout=subprocess.DEVNULL)
entry = Path("/usr/share/applications/currentai-desktop.desktop").read_text()
# On the oldest processor of its kind, with no screen: it may stop for want of a screen, not on an instruction it lacks.
old = subprocess.run(["qemu-x86_64", "-cpu", "qemu64", app], env={"HOME": "/nowhere"}, timeout=120,
                     capture_output=True, text=True)
print("on an old processor:", old.returncode, old.stderr[-300:])
if old.returncode == -signal.SIGILL:
    sys.exit("::error::the app needs a newer processor than some computers have (RUSTFLAGS in build.sh)")
dns = subprocess.Popen(["sudo", "tcpdump", "-lni", "any", "port", "53"], stdout=open("dns.txt", "w"))
time.sleep(2)

signal.alarm(180)  # an app that dies at its start leaves the driver waiting for ever
driver = subprocess.Popen(["dbus-run-session", "--", "xvfb-run", "-a", "-s", "-screen 0 1400x1000x24",
                           str(Path.home() / ".cargo/bin/tauri-driver")],
                          env={**os.environ, "WEBKIT_DISABLE_COMPOSITING_MODE": "1"})
while True:  # the alarm above ends it
    try:
        socket.create_connection(("127.0.0.1", 4444), 1).close()
        break
    except OSError:
        time.sleep(0.5)
options = ArgOptions()
options.set_capability("browserName", "wry")
options.set_capability("tauri:options", {"application": app})
d = webdriver.Remote("http://127.0.0.1:4444", options=options)
time.sleep(45)
text, title = d.execute_script("return [document.body.innerText, document.title]")
d.save_screenshot("first-screen.png")
subprocess.run(["sudo", "pkill", "-x", "tcpdump"])
asked = Path("dns.txt").read_text()

maintainer = subprocess.run(["dpkg-deb", "-f", str(deb), "Maintainer"], check=True, capture_output=True, text=True).stdout.strip()

wrong = []
if maintainer != "Current AI":
    wrong.append(f"the package names {maintainer} as its maintainer")
if f"Name={name}\n" not in entry:
    wrong.append("the menu entry doesn't show the name")
if title != name:
    wrong.append(f"the window's page is called {title!r}")
if name not in text:
    wrong.append("the first screen doesn't show the name")
if "Thunderbolt" in text:
    wrong.append("the first screen says Thunderbolt")
if " A? github.com. " not in asked:  # exactly: a machine at GitHub asks for other names under github.com by itself
    wrong.append("the capture shows no question for the update address, so it proves nothing")
if "thunderbolt.io" in asked or "thunderbird.net" in asked:
    wrong.append("the app asked for one of Thunderbolt's own servers")
print(text[:1500])
print("\n".join(f"::error::{w}" for w in wrong) or "PASS")
sys.stdout.flush()
os._exit(1 if wrong else 0)
