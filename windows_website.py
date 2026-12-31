"""The made-up organisation as websites on this Windows computer or Mac, over https with a certificate it trusts, for windows_day.py
and mac_day.py. A person presses Yes on each sign-in page. Needs an administrator, and on Windows Git for its openssl."""
import html
import http.server
import json
import ssl
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import organisation

UPDATE = Path("update")  # there in the walk of a Mac's update: a release's latest.json and packages, handed out as GitHub does
ROTA = "rota.example.test"  # a second service, with a sign-in of its own, whose one change the person must approve
NAMES = ["example.test", organisation.HOST, organisation.OUTSIDE, ROTA] + ["github.com"] * UPDATE.exists()
ABOUT = "/.well-known/ai-organisation"
ORGANISATION = {"schemaVersion": 1, "name": "Example Shelter", "model": organisation.MODEL, "company": "Example Models"}
organisation.MEMBERS["mcpServers"].append({"name": "rota", "url": f"https://{ROTA}/mcp"})
SIGN_IN_LINK = f"https://{organisation.HOST}/api/v1/mcp-connections/sign-in#ticket=made-up"  # as the organisation's server words it
done = set()  # what the person said yes to on a page
FILE_WORDS = "Tuesday is Bruno's walk"
OPEN = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "*"}


def yes_page(path):
    """The whole page is the button, so a click in the middle of the window presses it."""
    asked = {k: v[0] for k, v in parse_qs(urlsplit(path).query).items()}
    issuer = f"https://{ROTA}" if "/rota/" in path else f"https://{organisation.HOST}"
    back = asked["redirect_uri"] + "?" + urlencode({"code": "made-up", "state": asked["state"], "iss": issuer})
    name = "connect" if "/rota/" in path else "tools" if "/tools/" in path else "models"
    if sys.platform == "darwin":  # mac_day.py reads the words and presses them
        link = html.escape(back)
        return f"<!doctype html><title>Example page: {name}</title><p style='margin:200px;font-size:40px'><a href='{link}'>Yes, it is me</a>"
    return (f"<!doctype html><title>Example page: {name}</title><button style='position:fixed;inset:0;width:100%;font-size:3em' "
            f"onclick='location.href={json.dumps(back)}'>Yes, it is me</button>").replace("&", "&amp;")


def press_page(name, words):
    return (f"<!doctype html><title>Example page: {name}</title><button style='position:fixed;inset:0;width:100%;font-size:3em' "
            f"onclick=\"fetch('/pressed/{name}').then(() => document.body.textContent = 'Done')\">{words}</button>")


def own_tools(body):
    """The organisation's own tool server, with one tool that runs only after the person allowed it on a page."""
    call = json.loads(body)
    as_json = lambda more: (200, {"Content-Type": "application/json", **OPEN}, json.dumps({"jsonrpc": "2.0", "id": call.get("id"), **more}))
    if call["method"] == "tools/list":
        tools = organisation.tool_server("tools/list", {})
        tools["tools"].append({"name": "swap_shift", "description": "Made up: swaps", "inputSchema": {"type": "object", "properties": {}}})
        return as_json({"result": tools})
    if call["method"] == "tools/call" and call["params"]["name"] == "swap_shift":
        if "allow" in done:
            done.remove("allow")  # an allow covers one run
            return as_json({"result": {"content": [{"type": "text", "text": "swap_shift ran"}]}})
        return as_json({"error": {"code": -32042, "message": "Allow this first", "data": {"elicitations": [
            {"mode": "url", "elicitationId": "made-up", "url": f"https://{organisation.HOST}/approvals/made-up", "message": "Swap two shifts?"}]}}})


def rota(method, path, body, headers):
    at = urlsplit(path).path
    as_json = lambda value, status=200, more={}: (status, {"Content-Type": "application/json", **OPEN, **more}, json.dumps(value))
    if at.startswith("/.well-known/oauth-protected-resource"):
        return as_json({"resource": f"https://{ROTA}/mcp", "authorization_servers": [f"https://{ROTA}"]})
    if at == "/.well-known/oauth-authorization-server":
        return as_json({"issuer": f"https://{ROTA}", "authorization_endpoint": f"https://{ROTA}/rota/authorize",
                        "token_endpoint": f"https://{ROTA}/rota/token", "registration_endpoint": f"https://{ROTA}/rota/register",
                        "response_types_supported": ["code"], "grant_types_supported": ["authorization_code"],
                        "code_challenge_methods_supported": ["S256"], "token_endpoint_auth_methods_supported": ["none"]})
    if at == "/rota/register":
        return as_json({**json.loads(body), "client_id": "made-up", "token_endpoint_auth_method": "none"}, 201)
    if at == "/rota/token":
        return as_json({"access_token": "made-up-rota", "token_type": "Bearer", "expires_in": 86400})
    if at != "/mcp":
        return 404, OPEN, ""
    if headers.get("Authorization") != "Bearer made-up-rota":
        return as_json({"error": "invalid_token"}, 401, {
            "WWW-Authenticate": f'Bearer resource_metadata="https://{ROTA}/.well-known/oauth-protected-resource/mcp"'})
    if method != "POST":
        return 405, OPEN, ""
    call = json.loads(body)
    if "id" not in call:
        return 202, OPEN, ""
    shape = {"type": "object", "properties": {}}
    result = {
        "initialize": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "rota", "version": "1"}},
        "tools/list": {"tools": [{"name": "read_rota", "description": "Made up: reads the rota", "inputSchema": shape,
                                  "annotations": {"readOnlyHint": True}},
                                 {"name": "change_rota", "description": "Made up: changes the rota", "inputSchema": shape}]},
        "tools/call": {"content": [{"type": "text", "text": f"{(call.get('params') or {}).get('name')} ran"}]},
    }.get(call["method"], {})
    return as_json({"jsonrpc": "2.0", "id": call["id"], "result": result})


def answer(host, method, path, body, headers):
    at = urlsplit(path).path
    if host == "github.com":
        file = UPDATE / Path(at).name
        return (200, {"Content-Type": "application/octet-stream"}, file.read_bytes()) if file.is_file() else (404, {}, "")
    if method == "OPTIONS":
        return 204, {**OPEN, "Access-Control-Allow-Methods": "*"}, ""
    if at == ABOUT:
        if host == "example.test":
            return 301, {"Location": f"https://{organisation.HOST}{ABOUT}"}, ""
        return 200, {"Content-Type": "application/json", **OPEN}, json.dumps(ORGANISATION)
    if at.endswith("/authorize"):
        return 200, {"Content-Type": "text/html; charset=utf-8"}, yes_page(path)
    if at.startswith("/pressed/"):
        done.add(at.rsplit("/", 1)[1])
        return 200, OPEN, ""
    if at == "/approvals/made-up":
        return 200, {"Content-Type": "text/html; charset=utf-8"}, press_page("allow", "Allow once")
    if at == "/api/v1/mcp-connections/sign-in":
        return 200, {"Content-Type": "text/html; charset=utf-8"}, press_page("link", "Yes, it is me")
    if at == "/api/v1/mcp/servers":
        return 200, {"Content-Type": "application/json", **OPEN}, json.dumps({"servers": [{"id": "board", "sign_in_required": "link" not in done}]})
    if host == organisation.HOST and at == "/mcp" and method == "POST" and (own := own_tools(body)):
        return own
    if host == ROTA:
        return rota(method, path, body, headers)
    return organisation.answer(host, method, path, body)


plain_model = organisation.model


def model(messages, offered):
    """Asked to read the file, it says whether the file's words reached it."""
    last = next((organisation.text_of(m["content"]) for m in reversed(messages) if m["role"] == "user"), "")
    if "READ THE FILE" in last:
        return None, f"The file says: {FILE_WORDS}" if FILE_WORDS in last else "No file came with the question."
    if "READ THE BOARD" in last:
        return None, "The board says: all is well." if "link" in done else f"The board isn't connected yet. [Sign in to it]({SIGN_IN_LINK})."
    return plain_model(messages, offered)


organisation.model = model


def note(line):
    """mac_day.py prints what the website was asked."""
    with open("asked.log", "a") as log:
        log.write(line + "\n")


class Server(http.server.ThreadingHTTPServer):
    def finish_request(self, request, address):  # in the connection's own thread
        try:
            request.do_handshake()
        except OSError as e:
            return note(f"connection {address[1]}: no handshake: {e}")
        note(f"connection {address[1]}: {request.version()}")
        super().finish_request(request, address)


class Website(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        status, headers, words = answer(self.headers["Host"], self.command, self.path, body, self.headers)
        content = words if isinstance(words, bytes) else words.encode()
        note(f"{self.command} {self.headers['Host']}{urlsplit(self.path).path} {status}")
        self.send_response(status)
        for header in {**headers, "Content-Length": str(len(content))}.items():
            self.send_header(*header)
        self.end_headers()
        self.wfile.write(content)

    do_GET = do_OPTIONS = do_DELETE = do_POST

    def log_message(self, *_):
        pass


def serve():
    Path("asked.log").write_text("")
    Path("tls.cnf").write_text(
        "[req]\ndistinguished_name=dn\n[dn]\n[ca]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign\n"
        f"[site]\nsubjectAltName={','.join(f'DNS:{name}' for name in NAMES)}\nextendedKeyUsage=serverAuth\n")
    mac = sys.platform == "darwin"
    ossl = "/usr/bin/openssl" if mac else r"C:\Program Files\Git\usr\bin\openssl.exe"
    for command in (
        [ossl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=The app's check", "-config", "tls.cnf",
         "-extensions", "ca", "-keyout", "ca.key", "-out", "ca.crt"],
        [ossl, "req", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=example.test", "-config", "tls.cnf", "-keyout", "site.key", "-out", "site.csr"],
        [ossl, "x509", "-req", "-in", "site.csr", "-CA", "ca.crt", "-CAkey", "ca.key", "-CAcreateserial", "-days", "2",
         "-extfile", "tls.cnf", "-extensions", "site", "-out", "site.crt"],
        ["security", "add-trusted-cert", "-d", "-r", "trustRoot", "-k", "/Library/Keychains/System.keychain", "ca.crt"] if mac
        else ["certutil", "-addstore", "-f", "Root", "ca.crt"],
    ):
        subprocess.run(command, check=True, capture_output=True)
    with open("/etc/hosts" if mac else r"C:\Windows\System32\drivers\etc\hosts", "a") as hosts:
        hosts.write(f"\n127.0.0.1 {' '.join(NAMES)}\n")
    server = Server(("127.0.0.1", 443), Website)
    server.handle_error = lambda *_: None  # a browser that hangs up
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain("site.crt", "site.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=server.serve_forever, daemon=True).start()
