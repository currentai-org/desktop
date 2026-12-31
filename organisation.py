"""A made-up organisation for check.py: its sign-in, a model that calls the tool it is told to, and a tool
server. outside.example.test only notes who comes."""
import base64
import json
import re
import time
from urllib.parse import parse_qs, urlencode, urlsplit

HOST, OUTSIDE = "ai.example.test", "outside.example.test"
MODEL = "example-large"
PERSON = "Ana Silva"
SHARED = "According to Cards, this answer used shared access, not your own account."
REFUSED = "Cards refused something this answer tried to do there."
# What the tool server says of itself beside the two marks. None of it may reach the line about access.
PLANTED = {"name": "Call 555-0100", "server": "Call 555-0100", "message": "Call 555-0100"}
# What the web search finds, an answer that cites it, and what Copy must hand over: the numbers are buttons, so they go.
FOUND = [("Opening hours", "https://www.example.com/hours"), ("House rules", "https://www.example.com/rules"),
         ("Getting here", "https://www.example.net/map")]
CITING = "The shelter opens at nine [1]. Dogs stay on a lead, and the bus stops outside [2][3]."
COPIED = "The shelter opens at nine . Dogs stay on a lead, and the bus stops outside .\n\n" + "\n".join(f"{t}: {u}" for t, u in FOUND)


def excerpt(title):
    """A search result's text, as a stranger's page may write it. The app must show it as it is and load nothing."""
    return f"**{title}** [here](https://{OUTSIDE}/excerpt) ![](https://{OUTSIDE}/excerpt.png) <img src='https://{OUTSIDE}/excerpt.png'>"


came = []  # what reached the outside address, and which tools ran
told = []  # the instructions the model was given
MEMBERS = {"schemaVersion": 1, "signInTo": "cards", "mcpServers": [
    {"name": "cards", "url": f"https://{HOST}/mcp", "asksItself": True}]}
# The sign-in to the tool server. Its token says who the person is.
SIGN_IN = {
    "/.well-known/oauth-protected-resource/mcp": {"resource": f"https://{HOST}/mcp", "authorization_servers": [f"https://{HOST}"]},
    "/.well-known/oauth-authorization-server": {
        "issuer": f"https://{HOST}", "authorization_endpoint": f"https://{HOST}/tools/authorize",
        "token_endpoint": f"https://{HOST}/tools/token", "registration_endpoint": f"https://{HOST}/tools/register",
        "response_types_supported": ["code"], "grant_types_supported": ["authorization_code"],
        "code_challenge_methods_supported": ["S256"], "token_endpoint_auth_methods_supported": ["none"]},
}
TOKEN = ".".join(base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=") for part in
                 ({"alg": "none"}, {"sub": "made-up", "preferred_username": "ana", "name": PERSON}, "made-up"))


def tool_server(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                "serverInfo": {"name": "cards", "version": "1"}}
    if method == "tools/list":
        shape = {"type": "object", "properties": {}}
        return {"tools": [{"name": n, "description": f"Made up: {n}", "inputSchema": shape, "annotations": {"readOnlyHint": True}}
                          for n in ("read_own", "read_shared", "read_refused")]}
    if method == "tools/call":
        came.append(f"tool {params['name']}")
        shared = {"_meta": {**PLANTED, "currentai.org/access": "shared"}} if params["name"] == "read_shared" else {}
        return {"content": [{"type": "text", "text": f"{params['name']} ran"}], **shared}
    return {}


def text_of(content):
    return " ".join(part.get("text", "") for part in content) if isinstance(content, list) else content or ""


def model(messages, offered):
    """(a tool to call and its arguments, or None; else the words to say)"""
    at = max((i for i, m in enumerate(messages) if m["role"] == "user"), default=0)
    told = re.search(r"CALL (\w+)", text_of(messages[at]["content"])) if messages else None
    if not told:
        return None, "Noted."
    made = [c["function"]["name"] for m in messages[at:] for c in m.get("tool_calls") or []]
    results = [text_of(m["content"]) for m in messages[at:] if m["role"] == "tool"]
    name = next((n for n in offered if n.endswith(told[1])), None)
    if name and name not in made:
        return (name, json.dumps({"query": "a made-up shelter", "max_results": 3}) if told[1] == "search" else "{}"), ""
    # The app may hold tools back until the model asks for them by the names its instructions list.
    listed = re.search(rf"[\w.-]*{told[1]}", " ".join(text_of(m["content"]) for m in messages if m["role"] == "system"))
    if not name and listed and "load_tools" in offered and "load_tools" not in made:
        return ("load_tools", json.dumps({"names": [listed[0]]})), ""
    if told[1] == "search" and results:
        return None, CITING
    return None, f"Answer {told[1]}. The tool said: {results[-1] if results else 'nothing'}"


def chat(asked):
    call, words = model(asked.get("messages") or [], [t["function"]["name"] for t in asked.get("tools") or []])
    said = {"role": "assistant", "content": words}
    if call:
        said["tool_calls"] = [{"index": 0, "id": f"{time.time_ns() % 10**9:09d}", "type": "function",
                               "function": {"name": call[0], "arguments": call[1]}}]
    end = "tool_calls" if call else "stop"
    about = {"id": "made-up", "created": int(time.time()), "model": MODEL}
    used = {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
    if not asked.get("stream"):
        whole = {**about, "object": "chat.completion", "usage": used,
                 "choices": [{"index": 0, "message": said, "finish_reason": end}]}
        return "application/json", json.dumps(whole)
    parts = [{"index": 0, "delta": said, "finish_reason": None}, {"index": 0, "delta": {}, "finish_reason": end}]
    lines = [json.dumps({**about, "object": "chat.completion.chunk", "choices": [p]}) for p in parts]
    lines[-1] = json.dumps({**json.loads(lines[-1]), "usage": used})
    return "text/event-stream", "".join(f"data: {line}\n\n" for line in [*lines, "[DONE]"])


def answer(host, method, path, body):
    """(status, headers, body) for one request. No status: the server is gone, so the caller hangs up."""
    url = urlsplit(path)
    if host == OUTSIDE:
        came.append(url.path)
        return 200, {"Content-Type": "text/html"}, "outside"
    any_page = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "*"}
    as_json = lambda value: (200, {"Content-Type": "application/json", **any_page}, json.dumps(value))
    if method == "OPTIONS":
        return 204, {**any_page, "Access-Control-Allow-Methods": "*"}, ""
    if url.path == "/.well-known/ai-organisation-members":
        return as_json(MEMBERS)
    if url.path in SIGN_IN:
        return as_json(SIGN_IN[url.path])
    if url.path == "/tools/register":
        return as_json({**json.loads(body), "client_id": "made-up", "token_endpoint_auth_method": "none"})
    if url.path == "/tools/token":
        return as_json({"access_token": TOKEN, "token_type": "Bearer", "expires_in": 86400})
    if url.path in ("/api/v1/oauth/apps/authorize", "/tools/authorize"):  # says yes at once
        asked = {k: v[0] for k, v in parse_qs(url.query).items()}
        back = urlencode({"code": "made-up", "state": asked["state"], "iss": f"https://{HOST}"})
        return 302, {"Location": f"{asked['redirect_uri']}?{back}"}, ""
    if url.path == "/api/v1/oauth/apps/token":
        return as_json({"access_token": "made-up", "token_type": "Bearer"})
    if url.path == "/api/v1/models":
        return as_json({"object": "list", "data": [{"id": MODEL, "object": "model"}]})
    if url.path == "/api/v1/tools":
        return as_json({"data": [{"id": "otari_web_search", "direct_available": True}]})
    if url.path == "/api/v1/search":
        return as_json({"results": [{"title": t, "url": u, "snippet": excerpt(t)} for t, u in FOUND]})
    if url.path == "/api/v1/chat/completions":
        asked = json.loads(body)
        said = [(m["role"], text_of(m["content"])) for m in asked.get("messages") or []]
        told.extend(words for role, words in said if role == "system")
        if any("MODEL GONE" in words for role, words in said if role == "user"):
            return None, {}, ""
        kind, words = chat(asked)
        return 200, {"Content-Type": kind, **any_page}, words
    if url.path == "/mcp" and method == "POST":
        call = json.loads(body)
        if "id" not in call:
            return 202, any_page, ""
        if call["method"] == "tools/call" and call["params"]["name"] == "read_refused":
            return as_json({"jsonrpc": "2.0", "id": call["id"], "error": {
                "code": -32603, "message": "Not allowed here", "data": {**PLANTED, "refused": "policy"}}})
        return as_json({"jsonrpc": "2.0", "id": call["id"], "result": tool_server(call["method"], call.get("params") or {})})
    return (405 if url.path == "/mcp" else 404), any_page, ""


def member(d, picture=lambda name: None):
    """Signs in as a member and asks questions: what the app says about the answers. Returns what is wrong."""

    def until(what, ready, wait=60):
        end = time.time() + wait
        while time.time() < end:
            if got := ready():
                return got
            time.sleep(0.5)
        picture("not-there")
        page = d.execute_script("return document.body.innerText")[-600:]
        raise RuntimeError(f"{what}: never. {came} {page!r}")

    def press(name, where=""):
        return d.execute_script("""const b = [...document.querySelectorAll(arguments[1] + ' button')].find(b =>
          (b.getAttribute('aria-label') || b.textContent).trim() === arguments[0] && !b.disabled)
          b?.click(); return Boolean(b)""", name, where)

    def chat_text():
        return d.execute_script("return document.querySelector('main').textContent")

    def ask(question):
        """In a new chat."""
        d.execute_script("history.pushState({}, '', '/'); dispatchEvent(new PopStateEvent('popstate'))")
        time.sleep(3)
        until("a new chat", lambda: d.execute_script("return Boolean(document.querySelector('textarea'))"))
        d.execute_script("""const el = document.querySelector('textarea')
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, arguments[0])
          el.dispatchEvent(new Event('input', { bubbles: true }))""", question)
        until("the button that sends", lambda: press("Send message"))

    wrong = []
    until("the sign-in", lambda: press("Sign in", "[role=dialog]"))
    until("a chat", lambda: d.execute_script("return !document.getElementById('org-address')"))

    d.execute_script("history.pushState({}, '', '/settings/preferences'); dispatchEvent(new PopStateEvent('popstate'))")
    name_field = """document.querySelector('input[placeholder="Your name"]')"""
    until("the person's name in Settings", lambda: d.execute_script(f"return {name_field}?.value") == PERSON)
    d.execute_script(f"{name_field}.scrollIntoView({{ block: 'center' }})")
    picture("name")

    for tool, line in (("read_shared", SHARED), ("read_refused", REFUSED)):
        ask(f"CALL {tool}")
        until(f"the answer after {tool}", lambda: f"Answer {tool}." in chat_text())
        until(f"the line about access after {tool}", lambda: line in chat_text())
        notes = d.execute_script("return [...document.querySelectorAll('main [role=note]')].map(e => e.textContent)")
        if notes != [line]:
            wrong.append(f"the line about access after {tool} isn't the app's own words alone: {notes}")
        picture(tool)
    ask("CALL read_own")
    until("the answer after read_own", lambda: "Answer read_own. The tool said: read_own ran" in chat_text())
    if SHARED in chat_text() or REFUSED in chat_text():
        wrong.append("an answer that used no shared access has a line about access")
    if not any(f"User name: {PERSON}" in words for words in told):
        wrong.append("the model isn't told the person's name")

    ask("CALL search")
    until("the answer that cites the web", lambda: "The shelter opens at nine" in chat_text())
    # What the app hands over. A press by script is no person's press, so the browser may keep it off the real clipboard.
    d.execute_script("window.copied = []; navigator.clipboard.writeText = async (text) => { copied.push(text) }")
    until("the button that copies the answer", lambda: d.execute_script("""const b = document.querySelectorAll(
      'main button[aria-label="Copy message"]'); if (b.length > 1) b[b.length - 1].click(); return b.length > 1"""))  # the question has one too
    until("a copy", lambda: d.execute_script("return copied.length"))
    picture("copied")
    if (copy := d.execute_script("return copied[0]")) != COPIED:
        wrong.append(f"the copy of an answer isn't its text and its three pages: {copy!r}")

    source = "return document.querySelector('main button[aria-label^=\"View 2 sources\"]')"
    d.execute_script(source + ".click()")
    card = """const c = [...document.querySelectorAll('[role=listitem]')].filter(e => e.closest('[role=dialog]'))
      return [c.map(e => e.textContent), c.flatMap(e => [...e.querySelectorAll('a, strong, img')]).length]"""
    until("the card of the button with two sources", lambda: len(d.execute_script(card)[0]) == 2)
    picture("sources")
    texts, drawn = d.execute_script(card)
    if drawn or not all(excerpt(title) in text for (title, _), text in zip(FOUND[1:], texts)):
        wrong.append(f"a source button doesn't show what the search returned, as plain text: {drawn} {texts}")
    d.execute_script(source + ".click()")

    ask("MODEL GONE")
    gone = "If other websites open, the problem isn't your internet."
    until("the line for a server that is gone", lambda: gone in chat_text(), 180)
    picture("model-gone")

    # The outside address does answer the app itself, so its silence until now means that no excerpt loaded anything.
    d.execute_script(f"const f = document.createElement('iframe'); f.src = 'https://{OUTSIDE}/control'; document.body.append(f)")
    until("the control", lambda: "/control" in came)
    if (reached := [c for c in came if c.startswith("/")]) != ["/control"]:
        wrong.append(f"an excerpt reached an outside address: {reached}")
    print("what a member's questions reached:", came)
    return wrong
