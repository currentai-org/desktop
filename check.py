"""Opens the built app on a clean machine: it shows our name, asks nothing of Thunderbolt's own servers, and finds an
organisation from a work email. A member is offered nothing of Thunderbolt's own cloud, is known by name, and reads whose
access an answer used and what can't be reached. A tool's widget is held in.

  check.py <the .deb> <name>      (needs sudo, xvfb, tcpdump, qemu-user, webkit2gtk-driver, tauri-driver and selenium)
"""
import http.server
import json
import os
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.options import ArgOptions

import organisation
from member import no_cloud_for_a_member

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

signal.alarm(720)  # an app that dies at its start leaves the driver waiting for ever
# The browser the app opens: it notes the address and follows it, as somebody who is already signed in would.
Path("browser").mkdir()
Path("browser/xdg-open").write_text(f"""#!/bin/sh
printf '%s\\n' "$1" >> {Path("opened.txt").resolve()}
exec curl -sSL -o /dev/null "$1"
""")
Path("browser/xdg-open").chmod(0o755)
Path("opened.txt").touch()
driver = subprocess.Popen(["dbus-run-session", "--", "xvfb-run", "-n", "99", "-f", str(Path("xauth").resolve()), "-s", "-screen 0 1400x1000x24",
                           str(Path.home() / ".cargo/bin/tauri-driver")],
                          env={**os.environ, "WEBKIT_DISABLE_COMPOSITING_MODE": "1",
                               "PATH": f"{Path('browser').resolve()}:{os.environ['PATH']}"})
while True:  # the alarm above ends it
    try:
        socket.create_connection(("127.0.0.1", 4444), 1).close()
        break
    except OSError:
        time.sleep(0.5)
options = ArgOptions()
options.set_capability("browserName", "wry")
options.set_capability("tauri:options", {"application": app})

# Made-up websites on this machine. Each answers for its own name, over https with a certificate this machine trusts.
ABOUT = "/.well-known/ai-organisation"
ORGANISATION = {"schemaVersion": 1, "name": "Example Shelter", "model": organisation.MODEL, "company": "Example Models"}
ONWARD = {"example.org": f"https://ai.example.org{ABOUT}",
          "plain.example.org": f"http://ai.example.org{ABOUT}",
          "loop.example.org": f"https://loop.example.org{ABOUT}"}
websites = ["ai.example.org", "none.example.org", *ONWARD]
received = []


class Website(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # a browser sent on from an older one speaks that too, and the app doesn't take its answer

    def do_GET(self):
        host = self.headers["Host"]
        if self.path != ABOUT and host in (organisation.HOST, organisation.OUTSIDE):
            return self.do_POST()
        received.append((host, self.path, str(self.headers)))
        body = json.dumps(ORGANISATION).encode() if host == "ai.example.org" else b""
        self.send_response(301 if host in ONWARD else 200 if body else 404)
        if host in ONWARD:
            self.send_header("Location", ONWARD[host])
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        received.append((self.headers["Host"], self.path.split("?")[0], ""))
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        status, headers, words = organisation.answer(self.headers["Host"], self.command, self.path, body)
        if status is None:
            self.close_connection = True
            return
        self.send_response(status)
        for header in {**headers, "Content-Length": str(len(words.encode()))}.items():
            self.send_header(*header)
        self.end_headers()
        self.wfile.write(words.encode())

    do_OPTIONS = do_DELETE = do_POST

    def log_message(self, *_):
        pass


subprocess.run(["bash", "-euc", """
  mkdir -p tls && cd tls
  openssl req -x509 -newkey rsa:2048 -nodes -days 2 -keyout ca.key -out ca.crt -subj "/CN=The app's check"
  openssl req -newkey rsa:2048 -nodes -keyout site.key -out site.csr -subj /CN=example.org
  openssl x509 -req -in site.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 2 -out site.crt \\
    -extfile <(printf 'subjectAltName=DNS:example.org,DNS:*.example.org\\nextendedKeyUsage=serverAuth')
  sudo cp ca.crt /usr/local/share/ca-certificates/the-check.crt
  sudo update-ca-certificates
  echo "127.0.0.1 $1" | sudo tee -a /etc/hosts
  sudo sysctl net.ipv4.ip_unprivileged_port_start=443
""", "-", " ".join([*websites, organisation.OUTSIDE])], check=True, capture_output=True)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 443), Website)
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain("tls/site.crt", "tls/site.key")
server.socket = tls.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
threading.Thread(target=server.serve_forever, daemon=True).start()

d = webdriver.Remote("http://127.0.0.1:4444", options=options)
time.sleep(45)
text, title = d.execute_script("return [document.body.innerText, document.title]")
d.save_screenshot("first-screen.png")
subprocess.run(["sudo", "pkill", "-x", "tcpdump"])
asked = Path("dns.txt").read_text()


def reads(words, wait=20):
    """Whether the first screen comes to say this."""
    end = time.time() + wait
    while time.time() < end:
        if words in d.execute_script("return document.body.innerText"):
            return True
        time.sleep(0.5)
    return False


def types(words):
    d.execute_script("""const el = document.getElementById("org-address")
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(el, arguments[0])
      el.dispatchEvent(new Event("input", { bubbles: true }))""", words)


def can_sign_in():
    return d.execute_script("return [...document.querySelectorAll('button')].some(b => b.innerText === 'Sign in' && !b.disabled)")


wrong = []
FOUND = "Example Shelter, at ai.example.org. What you type in a chat goes to Example Models"
types("ana.silva@example.org")
if not reads(FOUND) or not can_sign_in():
    wrong.append("a work email doesn't find the organisation")
d.save_screenshot("work-email.png")
for host in ("none.example.org", "plain.example.org", "loop.example.org"):
    types(f"ana.silva@{host}")
    if not reads(f"{host} doesn't say where its assistant is") or can_sign_in():
        wrong.append(f"an email at {host} is not refused in plain words")
types("ana.silva@gmail.com")
if not reads("That is a personal email") or can_sign_in():
    wrong.append("a personal email is not refused in plain words")
if {host for host, *_ in received} != set(websites) or {path for _, path, _ in received} != {ABOUT}:
    wrong.append(f"the app asked for something else: {[r[:2] for r in received]}")
if any("silva" in "".join(r) for r in received):
    wrong.append("the app sent the part of the email before the @")
wrong += no_cloud_for_a_member(d.execute_script)
d.save_screenshot("settings.png")
d.quit()

subprocess.run(["sudo", "bash", "-c", "mkdir -p /etc/currentai-desktop && echo ai.example.org > /etc/currentai-desktop/organisation"], check=True)
d = webdriver.Remote("http://127.0.0.1:4444", options=options)
if not reads(FOUND, 60) or not can_sign_in():
    wrong.append("the administrator's file doesn't name the organisation")
d.save_screenshot("administrators-file.png")
try:
    wrong += organisation.member(d, lambda: Path("opened.txt").read_text().split(), lambda name: d.save_screenshot(f"{name}.png"))
except Exception as e:
    wrong.append(f"a member: {' '.join(str(e).split())}; asked of the organisation: {[r[:2] for r in received][-20:]}")

# TRIAL, not to merge: does a timer in the app keep its pace while another window covers it, and while it is minimised?
signal.alarm(0)
screen = {**os.environ, "DISPLAY": ":99", "XAUTHORITY": str(Path("xauth").resolve())}


def x(*words, **more):
    return subprocess.run(words, env=screen, capture_output=True, text=True, **more).stdout.strip()


subprocess.Popen(["openbox"], env=screen)
time.sleep(5)
window = x("xdotool", "search", "--onlyvisible", "--name", name).split()
print("TRIAL windows of the app:", window, flush=True)
d.execute_script("window.ticks = []; setInterval(() => window.ticks.push([Date.now(), document.visibilityState, document.hasFocus()]), 3000)")
time.sleep(65)


def during(what, minutes):
    began = time.time()
    time.sleep(10)
    x("import", "-window", "root", f"trial-{what}.png")
    time.sleep(minutes * 60 - 10)
    ended = time.time()
    ticks = d.execute_script("return window.ticks")
    for minute in range(minutes):
        of = [t for t in ticks if minute <= (t[0] / 1000 - began) / 60 < minute + 1 and t[0] / 1000 < ended]
        print(f"TRIAL {what}, minute {minute}: {len(of)} ticks of 20 {of[-1:]}", flush=True)


during("in-front", 1)
cover = subprocess.Popen(["xterm", "-fullscreen"], env=screen)
during("covered", 8)
cover.kill()
for w in window:
    x("xdotool", "windowminimize", w)
during("minimised", 8)

maintainer = subprocess.run(["dpkg-deb", "-f", str(deb), "Maintainer"], check=True, capture_output=True, text=True).stdout.strip()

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
