"""A first day in the app on Windows, for check-windows.py: with mouse and keyboard, as a person has them, and in the browser
that Windows opens. The app must have been started with a driver port, 9222."""
import ctypes
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

from windows_website import FILE_WORDS

user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
user32.SetProcessDPIAware()
user32.GetForegroundWindow.restype = wintypes.HWND
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
APP, BROWSER = "currentai-desktop.exe", "msedge.exe"
shots = Path("shots")
shots.mkdir(exist_ok=True)
app = pw = page = None


def program(window):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    process = kernel32.OpenProcess(0x1000, False, pid.value)
    path, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size))
    kernel32.CloseHandle(process)
    return path.value.rsplit("\\", 1)[-1].lower()


def title(window):
    words = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(window, words, 512)
    return words.value


def in_front():
    window = user32.GetForegroundWindow()
    return (program(window), title(window), window) if window else ("nothing", "", None)


def picture(name):
    ImageGrab.grab().save(shots / f"{name}.png")


def until(what, ready, wait=120):
    """A computer without a graphics card draws slowly: the wait is long, so that only what never comes is a fault."""
    end = time.time() + wait
    while time.time() < end:
        if got := ready():
            return got
        time.sleep(0.3)
    raise RuntimeError(f"{what}: never in {wait} s. In front: {in_front()[:2]}. The app reads: {body()[-500:]!r}")


def body():
    try:
        return page.inner_text("body", timeout=5000)
    except Exception as e:
        return f"unreadable: {str(e)[:200]}"


def mouse(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.2)
    for press in (2, 4):
        user32.mouse_event(press, 0, 0, 0, 0)
        time.sleep(0.05)


def click(element):
    """A real click in the app's window, which must be in front as it is for a person."""
    if in_front()[0] != APP:
        raise RuntimeError(f"the app isn't in front to be clicked: {in_front()[:2]}")
    element.wait_for(state="visible", timeout=30000)
    element.scroll_into_view_if_needed()
    box, scale = element.bounding_box(), page.evaluate("devicePixelRatio")
    corner = wintypes.POINT(0, 0)
    user32.ClientToScreen(in_front()[2], ctypes.byref(corner))
    mouse(corner.x + (box["x"] + box["width"] / 2) * scale, corner.y + (box["y"] + box["height"] / 2) * scale)


def keys(text):
    """Typed on the keyboard, letter by letter."""
    for letter in text:
        code = user32.VkKeyScanW(ord(letter))
        shift = code >> 8 & 1
        if shift:
            user32.keybd_event(0x10, 0, 0, 0)
        user32.keybd_event(code & 0xFF, 0, 0, 0)
        user32.keybd_event(code & 0xFF, 0, 2, 0)
        if shift:
            user32.keybd_event(0x10, 0, 2, 0)
        time.sleep(0.02)


def button(name, inside=None):
    return (inside or page).get_by_role("button", name=name, exact=True).last


def start():
    global page
    subprocess.Popen([str(app)], stdout=open("app.log", "a"), stderr=subprocess.STDOUT)
    end = time.time() + 120
    while time.time() < end:
        try:
            page = pw.chromium.connect_over_cdp("http://127.0.0.1:9222", timeout=15000).contexts[0].pages[0]
            # Playwright tells a page that it always has the focus; the app must notice for itself that the person came back.
            page.context.new_cdp_session(page).send("Emulation.setFocusEmulationEnabled", {"enabled": False})
            until("the app in front after it was opened", lambda: in_front()[0] == APP, 60)
            user32.ShowWindow(in_front()[2], 3)  # as large as the screen, which may be smaller than the window
            return time.sleep(1)
        except IndexError:
            time.sleep(1)
        except Exception as e:
            if "never in" in str(e):
                raise
            time.sleep(1)
    raise RuntimeError("the app gives no page")


def say_yes(name, back=True):
    """The browser comes to the front with the sign-in; a click says yes; then the app comes back by itself."""
    until("the sign-in page in the browser, in front", lambda: in_front()[0] == BROWSER and f"Example page: {name}" in in_front()[1])
    time.sleep(2)
    picture(f"{name}-browser")
    area = wintypes.RECT()
    user32.GetWindowRect(in_front()[2], ctypes.byref(area))
    clicked = time.time()
    mouse((area.left + area.right) / 2, (area.top + area.bottom) * 0.6)
    if not back:
        return
    try:
        until("the app in front again after the sign-in", lambda: in_front()[0] == APP)
    finally:
        picture(f"{name}-after")
    return f"the app came to the front {time.time() - clicked:.1f} s after the click"


def ask(question):
    """In a new chat, typed on the keyboard."""
    page.evaluate("history.pushState({}, '', '/'); dispatchEvent(new PopStateEvent('popstate'))")
    time.sleep(3)
    click(page.locator("textarea").first)
    keys(question)
    time.sleep(0.5)


def send():
    if (later := button("Later")).count():  # the notice of a newer version lies over the button that sends
        click(later)
        time.sleep(1)
    click(button("Send message"))


def reads(words, wait=120):
    until(f"{words!r} in the app", lambda: words in body(), wait)


def sign_in():
    until("the first screen", lambda: page.locator("#org-address").count(), 90)
    picture("first-screen")
    click(page.locator("#org-address"))
    keys("ana.silva@example.org")
    reads("Example Shelter, at ai.example.org")
    click(button("Sign in", page.get_by_role("dialog")))
    say_yes("models", back=False)
    said = say_yes("tools")
    until("a chat", lambda: not page.locator("#org-address").count())
    return said


def first_answer():
    ask("CALL search")
    send()
    reads("The shelter opens at nine")


def connect():
    ask("CALL read_rota")
    send()
    reads("You haven't signed in to rota yet")
    picture("connect-offer")
    click(button("Sign in", page.get_by_role("status")))
    said = say_yes("connect")
    reads("Answer read_rota. The tool said: read_rota ran")
    return said + "; the question was asked again by itself"


def allow_once():
    for press, words in (("Deny", None), ("Approve", "Answer change_rota. The tool said: change_rota ran")):
        ask("CALL change_rota")
        send()
        prompt = page.get_by_role("dialog").filter(has=button("Approve"))
        until("the question before a change", lambda: prompt.count())
        picture(f"approve-{press}")
        click(button(press, prompt))
        if words:
            reads(words)
        else:
            time.sleep(8)
            if "change_rota ran" in body():
                raise RuntimeError("the change ran after Deny")


def come_back():
    """The browser put away, as with its own button; the window behind it is the app. (Alt+Tab goes to the browser's other tabs.)"""
    if in_front()[0] == BROWSER:
        user32.ShowWindow(in_front()[2], 6)
        time.sleep(1)


def allow_on_a_page():
    """The organisation's own server asks on a page of its own: Allow once."""
    ask("CALL swap_shift")
    send()
    reads("cards needs you on ai.example.org first")
    picture("allow-offer")
    click(button("Open", page.get_by_role("dialog")))
    say_yes("allow", back=False)
    time.sleep(2)
    if "swap_shift ran" in body():
        raise RuntimeError("the tool ran before the person came back")
    came_forward = in_front()[0] == APP
    if not came_forward:
        come_back()
    until("the app in front", lambda: in_front()[0] == APP, 10)
    reads("Answer swap_shift. The tool said: swap_shift ran")
    return "the app came forward by itself" if came_forward else "with the browser put away, the answer went on by itself"


def link_in_an_answer():
    ask("READ THE BOARD")
    send()
    until("the sign-in link", lambda: page.get_by_role("link", name="Sign in to it").count())
    time.sleep(1)
    picture("link-offer")
    click(page.get_by_role("link", name="Sign in to it").last)
    said = say_yes("link")
    reads("The board says: all is well.")
    return said + "; the question was asked again by itself"


def attach():
    file = Path.home() / "Documents" / "rota for March.csv"
    file.parent.mkdir(exist_ok=True)
    file.write_text(f"day,what\n1,{FILE_WORDS}\n")
    ask("READ THE FILE")
    click(page.get_by_role("button", name=ADD).last)
    time.sleep(1)
    click(page.get_by_text("Upload file", exact=True).last)
    until("Windows' own window to choose a file", lambda: in_front()[1] in ("Open", "File Upload"))
    time.sleep(1)
    picture("choose-file")
    keys(str(file))
    user32.keybd_event(0x0D, 0, 0, 0)
    user32.keybd_event(0x0D, 0, 2, 0)
    until("the app in front after the file", lambda: in_front()[0] == APP and "rota for March" in body())
    picture("attached")
    send()
    reads(f"The file says: {FILE_WORDS}")


def still_there():
    until("a chat, without the first screen", lambda: page.locator("textarea").count() and not page.locator("#org-address").count(), 90)
    ask("CALL read_rota")
    send()
    reads("Answer read_rota. The tool said: read_rota ran")


def close_and_open():
    """The X hides the window; opening the app again shows it."""
    user32.PostMessageW(in_front()[2], 0x10, 0, 0)
    until("no window of the app in front after the X", lambda: in_front()[0] != APP)
    picture("closed")
    start()
    still_there()


def quit_and_open():
    subprocess.run(["taskkill", "/F", "/T", "/IM", APP], capture_output=True)
    time.sleep(4)
    start()
    still_there()


ADD = "Add to chat"
STEPS = [("sign-in, and back to the app", sign_in), ("a first answer, with a web search", first_answer), ("connecting a service", connect),
         ("connecting a service from a link in an answer", link_in_an_answer), ("allowed once on the organisation's page", allow_on_a_page),
         ("a change is asked about first", allow_once), ("a file attached", attach), ("closed with the X and opened again", close_and_open),
         ("ended and opened again, still signed in", quit_and_open)]


def day(playwright, installed):
    """Walks each step. Returns what is wrong."""
    global app, pw
    app, pw = installed, playwright
    start()
    wrong = []
    for name, step in STEPS:
        began = time.time()
        try:
            said = step()
            print(f"pass  {name} ({time.time() - began:.0f} s){': ' + said if said else ''}", flush=True)
        except Exception as e:
            wrong.append(f"{name}: {' '.join(str(e).split())[:1500]}")
            picture("FAIL-" + "-".join(name.split()[:3]).strip(","))
            print(f"FAIL  {wrong[-1]}", flush=True)
            come_back()
            if step is sign_in:
                break  # nothing after it can work
    return wrong

