"""The first minutes in the app on a Mac, after check-macos.sh opened it: the sign-in in the browser that macOS opens, the way
back, and a first answer. In the app it reads the screen and uses mouse and keyboard, as a person does. GitHub's Macs give Safari
nothing to draw with: every page is white there, example.com too. So in Safari it reads and presses the way a screen reader does.
That shows that Safari takes the certificate, loads each page, follows the way back and hands over to the app. It leaves out how
a page looks."""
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


def safari(*what):
    """The page as a screen reader has it, or what a press did. A refusal comes back in words too: Safari may be busy, so ask again."""
    done = subprocess.run(["./mac_screen", what[0], "com.apple.Safari", *what[1:]], capture_output=True, text=True)
    return (done.stdout + done.stderr).strip()


def sign_in():
    x, y = find("organisation's address")
    screen("click", x, y + 33)  # the field is under its label
    screen("type", "ana.silva@example.org")
    find("Example Shelter")
    lines("address")
    screen("click", *find("Sign in", whole=True))
    pressed, told, end = [], "", time.time() + 120
    while time.time() < end:  # one page for the models, then one for the tools
        if front() == APP:
            if len(pressed) == 2:
                lines("back")
                return (f"pages pressed in Safari: {', '.join(pressed)}; the app was in front again {time.time() - clicked:.0f} s after the "
                        "last press. Not tried: how the pages look")
        elif (page := safari("page")) != told:
            told = page
            print("Safari's page now:", page or "nothing yet", sep="\n", flush=True)
        if (name := re.search(r"Example page: (\w+)", told)) and name[1] not in pressed and "Yes, it is me" in told and front() != APP:
            lines(f"browser-{name[1]}")
            print("the press:", said := safari("press", "Yes, it is me"), flush=True)
            if said.strip().endswith(": pressed"):  # else nothing was
                pressed.append(name[1])
                clicked = time.time()
        time.sleep(2)
    raise RuntimeError(f"not back in the app after {pressed}. In front: {front()}. Safari's page: {told!r}. The screen reads: {[at[2] for at in lines()]}")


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
    for name, step in (("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer)):
        try:
            print(f"pass  {name}: {step() or ''}", flush=True)
        except Exception as e:
            lines("fail")
            asked = Path("asked.log")
            print("the website, all of it:", asked.read_text() if asked.exists() else "no asked.log", sep="\n", flush=True)
            sys.exit(f"::error::{name}: {e}")
