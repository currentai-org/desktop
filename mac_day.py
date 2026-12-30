"""The first minutes in the app on a Mac, after check-macos.sh opened it: the sign-in in the browser that macOS opens, the way
back, and a first answer. It reads the screen and uses mouse and keyboard, as a person does."""
import re
import subprocess
import sys
import time
from pathlib import Path

APP = "org.currentai.desktop"
SITE = "https://ai.example.org/.well-known/ai-organisation"
shots = Path("shots")
shots.mkdir(exist_ok=True)


def screen(*what):
    return subprocess.run(["./mac_screen", *map(str, what)], check=True, capture_output=True, text=True).stdout


def front():
    return screen("front").strip()


def lines(name="now"):
    """What the screen reads now: (across, down, words) for each line."""
    picture = shots / f"{name}.png"
    subprocess.run(["screencapture", "-x", str(picture)], check=True)
    return [(int(x), int(y), words) for x, y, words in (line.split("\t", 2) for line in screen("read", picture).splitlines())]


def find(words, whole=False, wait=90):
    end = time.time() + wait
    while time.time() < end:
        seen = lines()
        for x, y, line in seen:
            if (line.strip() == words) if whole else (words.lower() in line.lower()):
                return x, y
        time.sleep(1)
    raise RuntimeError(f"{words!r}: never in {wait} s. In front: {front()}. The screen reads: {[line for *_, line in seen]}")


def looks():
    """Safari on one page after another, from the plainest to the made-up organisation's. Where the first white one comes says whose
    fault it is: Safari's on this machine, the website's, its certificate's, or the page's. Each is reported and the next one still runs."""
    curl = subprocess.run(["curl", "-sS", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}", SITE], capture_output=True, text=True)
    print("look  curl, the organisation's file:", curl.stdout, curl.stderr.strip(), flush=True)
    trust = subprocess.run(["security", "verify-cert", "-c", "site.crt", "-p", "ssl", "-s", "ai.example.org"], capture_output=True, text=True)
    print("look  macOS on the website's certificate:", (trust.stdout + trust.stderr).strip(), flush=True)
    folder = Path("plain")
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text("<!doctype html><title>Plain</title><h1>Plain words</h1>")
    plain = subprocess.Popen([sys.executable, "-m", "http.server", "8123", "--bind", "127.0.0.1", "--directory", "plain"], stderr=subprocess.DEVNULL)
    white = False
    for name, address, words in (("a plain page on this machine", "http://127.0.0.1:8123/", "Plain words"),
                                 ("a page on the internet", "https://example.com/", "documentation"),
                                 ("the organisation's file", SITE, "Example Shelter"),
                                 ("the page that is all button", "https://ai.example.org/button/authorize?redirect_uri=none&state=none", "Yes, it is me")):
        subprocess.run(["open", "-a", "Safari", address], check=True)
        try:
            find(words, wait=25)
            said = "shows"
        except RuntimeError as e:
            said, white = f"doesn't show. {e}", True
        lines("look-" + name.replace(" ", "-").replace("'", ""))
        print(f"look  Safari, {name}: {said}", flush=True)
    plain.kill()
    if white:
        log = subprocess.run(["sudo", "log", "show", "--last", "2m", "--style", "compact", "--predicate",
                              'process == "Safari" OR process BEGINSWITH "com.apple.WebKit"'], capture_output=True, text=True).stdout
        (shots / "safari.log").write_text(log)
        told = [line[:300] for line in log.splitlines() if re.search(r"error|fail|trust|certificate|crash|denied|terminat", line, re.I)]
        print(f"Safari's own log, {len(told)} lines about a fault, the last 40:", *told[-40:], sep="\n", flush=True)
    subprocess.run(["open", "-b", APP], check=True)


def sign_in():
    x, y = find("organisation's address")
    screen("click", x, y + 33)  # the field is under its label
    screen("type", "ana.silva@example.org")
    find("Example Shelter")
    lines("address")
    screen("click", *find("Sign in", whole=True))
    pressed, end = 0, time.time() + 120
    while time.time() < end:  # one page for the models, then one for the tools
        if front() != APP and (page := next((at for at in lines() if "Yes, it is me" in at[2]), None)):
            lines(f"browser-{pressed + 1}")
            screen("click", *page[:2])
            pressed, clicked = pressed + 1, time.time()
        elif pressed > 1 and front() == APP:
            lines("back")
            return f"{pressed} pages; the app was in front again {time.time() - clicked:.0f} s after the last click"
        time.sleep(2)
    raise RuntimeError(f"not back in the app after {pressed} pages. In front: {front()}. The screen reads: {[at[2] for at in lines()]}")


def first_answer():
    screen("click", *find("Ask me anything"))
    screen("type", "CALL search")
    screen("enter")
    find("shelter opens at nine")
    lines("answer")


if sys.argv[1:] == ["website"]:  # as root
    import windows_website
    windows_website.serve()
    print("ready", flush=True)
    time.sleep(900)
else:
    website = subprocess.Popen(["sudo", sys.executable, __file__, "website"], stdout=subprocess.PIPE, text=True)
    assert website.stdout.readline() == "ready\n", "the made-up organisation didn't start"
    looks()
    print("the website so far:", Path("asked.log").read_text(), sep="\n", flush=True)
    for name, step in (("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer)):
        try:
            print(f"pass  {name}: {step() or ''}", flush=True)
        except Exception as e:
            lines("fail")
            print("the website, all of it:", Path("asked.log").read_text(), sep="\n", flush=True)
            sys.exit(f"::error::{name}: {e}")
