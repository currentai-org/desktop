"""The first minutes in the app on a Mac, after check-macos.sh opened it: the sign-in in the browser that macOS opens, the way
back, a first answer, and a tool allowed once on a page. In the app it reads the screen and uses mouse and keyboard, as a person
does. GitHub's Macs give Safari nothing to draw with: every page is white there, example.com too. So in Safari it reads and presses
the way a screen reader does. That shows that Safari takes the certificate, loads each page, follows the way back and hands over to
the app. It leaves out how a page looks."""
import subprocess
import sys
import time
from pathlib import Path

APP = "org.currentai.desktop"
SITE = "https://ai.example.test/.well-known/ai-organisation"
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


def press_in_safari(name, words, back=False):
    """Waits for the page of that name, presses the words on it and, with `back`, waits for the app to come to the front by itself."""
    told, clicked, end = "", None, time.time() + 120
    while time.time() < end:
        if clicked and front() == APP:
            lines(f"{name}-after")
            return f"the app was in front again {time.time() - clicked:.0f} s after the last press in Safari. Not tried: how the pages look"
        if not clicked:
            if (page := safari("page")) != told:
                told = page
                print("Safari's page now:", page or "nothing yet", sep="\n", flush=True)
            if f"Example page: {name}" in told and words in told and front() != APP:
                lines(f"browser-{name}")
                print("the press:", said := safari("press", words), flush=True)
                if said.strip().endswith(": pressed"):  # else nothing was
                    clicked = time.time()
                    if not back:
                        return
                    continue
        time.sleep(1)
    raise RuntimeError(f"{name}: {'pressed, and the app did not come back' if clicked else 'never pressed'}. In front: {front()}. "
                       f"Safari's page: {told!r}. The screen reads: {[at[2] for at in lines()]}")


def sign_in():
    x, y = find("organisation's address")
    screen("click", x, y + 33)  # the field is under its label
    screen("type", "ana.silva@example.test")
    find("Example Shelter")
    lines("address")
    screen("click", *find("Sign in", whole=True))
    press_in_safari("models", "Yes, it is me")
    return press_in_safari("tools", "Yes, it is me", back=True)


def ask(question):
    screen("click", *find("Ask me anything"))
    screen("type", question)
    screen("enter")


def first_answer():
    ask("CALL search")
    find("shelter opens at nine")
    lines("answer")


def allow_on_a_page():
    """The organisation's own server asks on a page of its own: Allow once."""
    ask("CALL swap_shift")
    find("Swap two shifts?")
    find("Asked by cards on ai.example.test")
    lines("allow-offer")
    screen("click", *find("Open", whole=True))
    said = press_in_safari("allow", "Allow once", back=True)
    find("shift ran")  # without the underscore, which is easily misread
    lines("allowed")
    return said + "; the answer went on by itself"


if sys.argv[1:] == ["website"]:  # as root
    import windows_website
    windows_website.serve()
    print("ready", flush=True)
    time.sleep(900)
else:
    website = subprocess.Popen(["sudo", sys.executable, __file__, "website"], stdout=subprocess.PIPE, text=True)
    assert website.stdout.readline() == "ready\n", "the made-up organisation didn't start"
    for name, step in (("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer),
                       ("allowed once on the organisation's page", allow_on_a_page)):
        began = time.time()
        try:
            said = step()
            print(f"pass  {name} ({time.time() - began:.0f} s){': ' + said if said else ''}", flush=True)
        except Exception as e:
            lines("fail")
            asked = Path("asked.log")
            print("the website, all of it:", asked.read_text() if asked.exists() else "no asked.log", sep="\n", flush=True)
            sys.exit(f"::error::{name}: {e}")
