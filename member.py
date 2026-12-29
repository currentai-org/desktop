"""What the built app shows someone who joined an organisation, for check.py and check-windows.py."""
import time

CLOUD = ("Sync This Device With Cloud", "Use Cloud Proxy")
# The setup screen lies outside #root, with a Sign in of its own.
BUTTONS = "[...document.getElementById('root').querySelectorAll('button, a')].map(b => (b.getAttribute('aria-label') || b.textContent).trim())"
PAGE = f"""if (window.beforeTheVisit || !document.getElementById('root')) return null
  return [{BUTTONS}, document.getElementById('root').textContent + ' ' +
    [...document.querySelectorAll('#root [role=switch]')].map(s => s.getAttribute('aria-label')).join(' ')]"""


def no_cloud_for_a_member(run):
    """run(script) runs a script in the page. Returns what is wrong; the app is left as it was, without an organisation."""

    def visit(path, ready, wait=40):
        """The page's buttons and text once ready(buttons, text), or as they are after the wait; and the seconds it took."""
        run(f"window.beforeTheVisit = true; setTimeout(() => location.assign('{path}'))")
        start, seen = time.time(), ([], "")
        while time.time() < start + wait:
            time.sleep(0.5)
            try:
                seen = run(PAGE) or seen
            except Exception:  # the page is being left
                continue
            if ready(*seen):
                break
        return *seen, time.time() - start

    def shown(joined):
        signs_in = lambda buttons, _: "Sign in" in buttons
        buttons, _, took = visit("/", (lambda b, _: len(b) > 3) if joined else signs_in)
        if joined:  # as long again as the button needs when it does come
            time.sleep(slowest[0] + 5)
            buttons = run(PAGE)[0]
        slowest.append(took)
        _, text, _ = visit("/settings/preferences", lambda _, t: "Export My Data" in t)
        if len(buttons) <= 3 or "Export My Data" not in text:
            return None
        return [words for words in CLOUD if words in text] + ["Sign in"] * ("Sign in" in buttons)

    slowest = []
    without = shown(False)
    run("localStorage.setItem('org-setup', JSON.stringify({ origin: 'https://ai.example.invalid' }))")
    member = shown(True)
    run("localStorage.removeItem('org-setup')")
    print("Thunderbolt's own cloud, without an organisation:", without, "and for a member:", member)
    if without != [*CLOUD, "Sign in"]:
        return ["the app without an organisation doesn't show Thunderbolt's own cloud, so this proves nothing"]
    return [] if member == [] else [f"someone in an organisation is offered {member}" if member else "a member's pages didn't open"]
