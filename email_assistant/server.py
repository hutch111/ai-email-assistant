"""Local-only HTTP server. No Gmail, SMTP or external email access."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
import logging
import secrets
import threading
import time

from email_assistant.agent import MailSession, MODEL

WEB = Path(__file__).parent / "web"
SESSIONS = {}
LOCK = threading.Lock()
MAX_SESSIONS = 100
TTL = 3600

def create_session():
    now = time.monotonic()
    with LOCK:
        expired = [k for k,v in SESSIONS.items() if now - v[2] > TTL]
        for key in expired:
            SESSIONS.pop(key, None)
        if len(SESSIONS) >= MAX_SESSIONS:
            raise ValueError("Too many demo sessions. Wait for an old session to expire.")
        token = secrets.token_urlsafe(32)
        session = MailSession()
        SESSIONS[token] = (session, threading.Lock(), now)
        return token, session.view()

def find_session(token):
    with LOCK:
        entry = SESSIONS.get(token)
        if not entry or time.monotonic() - entry[2] > TTL:
            SESSIONS.pop(token, None)
            raise PermissionError("Session expired. Refresh to start a new demo.")
        session, lock, _ = entry
        SESSIONS[token] = (session, lock, time.monotonic())
        return session, lock

class Handler(BaseHTTPRequestHandler):
    def send_headers(self, status, content_type, length):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()

    def answer(self, status, data):
        blob = json.dumps(data, ensure_ascii=False).encode()
        self.send_headers(status, "application/json; charset=utf-8", len(blob))
        self.wfile.write(blob)

    def do_GET(self):
        routes = {"/": ("index.html", "text/html"), "/styles.css": ("styles.css", "text/css"),
                  "/app.js": ("app.js", "application/javascript")}
        if self.path == "/api/status":
            return self.answer(200, {"model": MODEL, "mode": "simulated email"})
        if self.path not in routes:
            return self.answer(404, {"error": "Not found"})
        path, mime = routes[self.path]
        data = (WEB / path).read_bytes()
        self.send_headers(200, mime + "; charset=utf-8", len(data))
        self.wfile.write(data)

    def do_POST(self):
        try:
            if self.headers.get("Origin") not in (None, "http://" + self.headers.get("Host", "")):
                return self.answer(403, {"error": "Cross-origin requests are not allowed."})
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.answer(415, {"error": "JSON required."})
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16000:
                return self.answer(400, {"error": "Invalid request size."})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            if self.path == "/api/session":
                token, state = create_session()
                return self.answer(200, {"token": token, **state})
            if self.path not in {"/api/login", "/api/chat", "/api/decision", "/api/state"}:
                return self.answer(404, {"error": "Not found"})
            session, lock = find_session(self.headers.get("X-Session-Token", ""))
            with lock:
                if self.path == "/api/login":
                    email, password = data.get("email"), data.get("password")
                    if not isinstance(email, str) or not isinstance(password, str) or max(len(email),len(password)) > 256:
                        raise ValueError("Enter the fictional demo credentials.")
                    result = session.login(email, password)
                elif self.path == "/api/chat":
                    message = data.get("message")
                    if not isinstance(message, str) or not 1 <= len(message.strip()) <= 3000:
                        raise ValueError("Enter a message of 1–3000 characters.")
                    result = session.chat(message.strip())
                elif self.path == "/api/decision":
                    result = session.decide(data.get("decision"))
                else:
                    result = session.view()
            self.answer(200, result)
        except PermissionError as exc:
            self.answer(403, {"error": str(exc)})
        except (ValueError, json.JSONDecodeError) as exc:
            self.answer(400, {"error": str(exc)})
        except Exception as exc:
            # Provider failures may include private diagnostics; do not expose them.
            logging.error("Request failed: %s", type(exc).__name__)
            self.answer(503, {"error": "The agent could not complete this request. Check your model configuration or start a fresh demo session."})

    def log_message(self, *args):
        pass

def main():
    parser = argparse.ArgumentParser(description="Run Mailroom on localhost")
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    print(f"Mailroom: http://127.0.0.1:{args.port} — fictional inbox, live model: {MODEL}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()

if __name__ == "__main__":
    main()
