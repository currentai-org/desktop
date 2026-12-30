"""The first minutes in the app on a Mac, after check-macos.sh opened it: the sign-in in the browser that macOS opens, the way
back, and a first answer. It reads the screen and uses mouse and keyboard, as a person does."""
import subprocess
import sys
import time
from pathlib import Path

APP = "org.currentai.desktop"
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


def browser():
    """Safari opened once before, as on a computer in use. It draws a page of plain words, and then the page that is all button,
    which it once left white: that one is only reported."""
    subprocess.run(["open", "-a", "Safari", "https://ai.example.org/.well-known/ai-organisation"], check=True)
    find("Example Shelter")
    lines("browser-first")
    subprocess.run(["open", "-a", "Safari", "https://ai.example.org/button/authorize?redirect_uri=none&state=none"], check=True)
    try:
        find("Yes, it is me", wait=20)
        said = "the page that is all button shows too"
    except RuntimeError:
        said = "the page that is all button stays white"
    lines("browser-button")
    subprocess.run(["open", "-b", APP], check=True)
    return said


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
    for name, step in (("the browser draws a page", browser), ("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer)):
        try:
            print(f"pass  {name}: {step() or ''}", flush=True)
        except Exception as e:
            lines("fail")
            print("the website was asked for:", Path("asked.log").read_text() if Path("asked.log").exists() else "nothing", sep="\n", flush=True)
            sys.exit(f"::error::{name}: {e}")
