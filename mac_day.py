"""The first minutes in the app on a Mac, after check-macos.sh opened it: the sign-in in the browser that macOS opens, the way
back, a first answer, and a tool allowed once on a page. In the app it reads the screen and uses mouse and keyboard, as a person
does. GitHub's Macs give Safari nothing to draw with: every page is white there, example.com too. So in Safari it reads and presses
the way a screen reader does. That shows that Safari takes the certificate, loads each page, follows the way back and hands over to
the app. It leaves out how a page looks.

With a folder update/, which holds a newer release's latest.json and packages, the app then updates itself: it has to refuse a
changed package, take the real one, and come back with the person still signed in and the chat there."""
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

APP = "org.currentai.desktop"
SITE = "https://ai.example.test/.well-known/ai-organisation"
INSTALLED = Path("/Applications") / (Path("brand/name").read_text().strip() + ".app")
PACKAGE = Path("update/currentai-desktop.app.tar.gz")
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


def alike(words):
    """macOS reads "failed" as "falled" now and then: letters that look alike count as one."""
    return words.strip().lower().translate(str.maketrans("i1|0", "lllo"))


def find(words, whole=False, wait=90):
    wanted, end = alike(words), time.time() + wait
    while time.time() < end:
        seen = lines()
        for x, y, line in seen:
            if (alike(line) == wanted) if whole else (wanted in alike(line)):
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


def seal(app):
    """The hash macOS knows this very copy of the app by. It also fails if a file in the app isn't what was sealed."""
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    told = subprocess.run(["codesign", "-dvvv", str(app)], check=True, capture_output=True, text=True).stderr
    return next(line for line in told.splitlines() if line.startswith("CDHash="))


def processes():
    return subprocess.run(["pgrep", "-x", "currentai-desktop"], capture_output=True, text=True).stdout.split()


def refuse_a_changed_update():
    real, before = PACKAGE.read_bytes(), seal(INSTALLED)
    middle = len(real) // 2
    PACKAGE.write_bytes(real[:middle] + bytes([real[middle] ^ 1]) + real[middle + 1:])
    try:
        subprocess.run(["pkill", "-x", "currentai-desktop"], check=True)
        while processes():
            time.sleep(1)
        subprocess.run(["open", str(INSTALLED)], check=True)  # it looks for a new version as it starts
        find("A new version is available")
        lines("update-offered")
        screen("click", *find("Download", whole=True))
        find("Update failed")
        lines("update-refused")
        find("signature verification failed", wait=5)  # not over the kind of signature, or another key: the real one would fail too
        assert seal(INSTALLED) == before, "the installed app is not the one from before"
    finally:
        PACKAGE.write_bytes(real)


def update_itself():
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(PACKAGE) as package:
            package.extractall(folder, filter="tar")
        new = seal(Path(folder) / INSTALLED.name)
    old, before = processes(), seal(INSTALLED)
    assert new != before, "the update is the very app that is installed"
    screen("click", *find("Retry", whole=True))
    find("Restart to apply")
    lines("update-ready")
    assert seal(INSTALLED) == new, "it says ready, and the installed app is not the new one"
    screen("click", *find("Restart Now", whole=True))
    end = time.time() + 60
    while not (now := processes()) or set(now) & set(old):
        assert time.time() < end, f"it did not start again: {old} before, {now} now"
        time.sleep(1)
    time.sleep(10)
    lines("updated")  # what macOS says about the new app, if anything, is on this picture
    ahead = front()
    if ahead != APP:  # the rest can still be tried
        subprocess.run(["open", str(INSTALLED)], check=True)
    find("CALL search")  # the chat from before, in the list
    screen("click", *find("New Chat"))
    first_answer()  # only somebody signed in gets one
    lines("updated-answer")
    assert ahead == APP, f"signed in and with the chat, but after the restart {ahead} was in front, not the app"
    return f"macOS knows it as {new}, before as {before}"


if sys.argv[1:] == ["website"]:  # as root
    import windows_website
    windows_website.serve()
    print("ready", flush=True)
    time.sleep(900)
else:
    website = subprocess.Popen(["sudo", sys.executable, __file__, "website"], stdout=subprocess.PIPE, text=True)
    assert website.stdout.readline() == "ready\n", "the made-up organisation didn't start"
    steps = [("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer),
             ("allowed once on the organisation's page", allow_on_a_page)]
    if PACKAGE.exists():
        steps += [("a changed update is refused", refuse_a_changed_update), ("the app updates itself", update_itself)]
    failed = False
    for name, step in steps:
        began = time.time()
        try:
            said = step()
            print(f"pass  {name} ({time.time() - began:.0f} s){': ' + said if said else ''}", flush=True)
        except Exception as e:
            lines("fail")
            asked = Path("asked.log")
            print("the website, all of it:", asked.read_text() if asked.exists() else "no asked.log", sep="\n", flush=True)
            print(f"::error::{name}: {e}", flush=True)
            if step is not refuse_a_changed_update:  # the real update can still be tried, and says more
                sys.exit(1)
            failed = True
    sys.exit(1 if failed else 0)
