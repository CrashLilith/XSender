#!/usr/bin/env python3
"""Small LAN-only XCoder prototype server. Uses only Python's standard library."""
import hashlib
import json
import os
import re
import secrets
import smtplib
import ssl
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("XCODER_DB", ROOT / "xcoder.sqlite3"))
HOST = os.environ.get("XCODER_HOST", "0.0.0.0")
PORT = int(os.environ.get("XCODER_PORT", "8765"))
DEV_CODES = os.environ.get("XCODER_DEV_CODES", "0") == "1"
ADMIN_TOKEN = os.environ.get("XCODER_ADMIN_TOKEN") or secrets.token_urlsafe(24)
LOCK = threading.Lock()


@contextmanager
def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    with connect() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, username TEXT UNIQUE NOT NULL,
          virtual_number TEXT UNIQUE NOT NULL,
          email TEXT UNIQUE,
          display_name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL,
          access_token TEXT, verified INTEGER NOT NULL DEFAULT 0, is_bot INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS challenges (
          phone TEXT PRIMARY KEY, code TEXT NOT NULL, expires INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
          id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL, recipient_id INTEGER NOT NULL,
          body TEXT NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(sender_id) REFERENCES users(id), FOREIGN KEY(recipient_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS messages_pair ON messages(sender_id, recipient_id, id);
        """)
        # Keep the prototype usable if its database was created by an earlier build.
        cols = {r[1] for r in db.execute("PRAGMA table_info(users)")}
        if "virtual_number" not in cols:
            db.execute("ALTER TABLE users ADD COLUMN virtual_number TEXT")
            for row in db.execute("SELECT id FROM users WHERE virtual_number IS NULL").fetchall():
                db.execute("UPDATE users SET virtual_number=? WHERE id=?", (new_virtual_number(db), row[0]))
        if "email" not in cols:
            db.execute("ALTER TABLE users ADD COLUMN email TEXT")


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 180_000).hex()


def safe_user(row):
    return {"id": row["id"], "username": row["username"], "display_name": row["display_name"],
            "number": row["virtual_number"] or "+999", "verified": bool(row["verified"]), "bot": bool(row["is_bot"])}


def new_virtual_number(db):
    while True:
        number = "+999" + str(secrets.randbelow(900_000_000) + 100_000_000)
        if not db.execute("SELECT 1 FROM users WHERE virtual_number=?", (number,)).fetchone():
            return number


def smtp_configured():
    return all(os.environ.get(k) for k in ("XCODER_SMTP_HOST", "XCODER_SMTP_USER", "XCODER_SMTP_PASSWORD", "XCODER_SMTP_FROM"))


def send_email_code(address, code):
    host = os.environ["XCODER_SMTP_HOST"]
    port = int(os.environ.get("XCODER_SMTP_PORT", "587"))
    msg = EmailMessage()
    msg["Subject"] = "Код регистрации XCoder"
    msg["From"] = os.environ["XCODER_SMTP_FROM"]
    msg["To"] = address
    msg.set_content(f"Код подтверждения XCoder: {code}\nОн действует 10 минут. Никому не сообщай этот код.")
    context = ssl.create_default_context()
    if os.environ.get("XCODER_SMTP_SSL", "0") == "1":
        with smtplib.SMTP_SSL(host, port, context=context, timeout=15) as server:
            server.login(os.environ["XCODER_SMTP_USER"], os.environ["XCODER_SMTP_PASSWORD"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls(context=context)
            server.login(os.environ["XCODER_SMTP_USER"], os.environ["XCODER_SMTP_PASSWORD"])
            server.send_message(msg)


class Handler(BaseHTTPRequestHandler):
    server_version = "XCoderLocal/0.1"

    def send_json(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def body(self):
        n = int(self.headers.get("Content-Length", "0"))
        if n > 16_384:
            raise ValueError("Запрос слишком большой")
        return json.loads(self.rfile.read(n) or b"{}")

    def user(self):
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if not token:
            return None
        with connect() as db:
            return db.execute("SELECT * FROM users WHERE access_token=?", (token,)).fetchone()

    def admin(self):
        return secrets.compare_digest(self.headers.get("X-Admin-Token", ""), ADMIN_TOKEN)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/" or path == "/index.html":
            raw = (ROOT / "index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw); return
        if path == "/api/health":
            self.send_json(200, {"service": "XCoder", "status": "ok", "phone_auth": "demo-code"}); return
        if path == "/api/me":
            user = self.user()
            if not user: self.send_json(401, {"error": "Нужно войти"}); return
            self.send_json(200, safe_user(user)); return
        if path == "/api/users":
            user = self.user()
            if not user: self.send_json(401, {"error": "Нужно войти"}); return
            with connect() as db:
                rows = db.execute("SELECT * FROM users WHERE id<>? AND verified=1 ORDER BY username", (user["id"],)).fetchall()
            self.send_json(200, {"users": [safe_user(r) for r in rows]}); return
        if path == "/api/messages":
            user = self.user()
            if not user: self.send_json(401, {"error": "Нужно войти"}); return
            q = parse_qs(urlparse(self.path).query)
            peer = q.get("with", [""])[0].lstrip("@").lower()
            try: after = max(0, int(q.get("after", ["0"])[0]))
            except ValueError: after = 0
            with connect() as db:
                other = db.execute("SELECT id FROM users WHERE username=? AND verified=1", (peer,)).fetchone()
                if not other: self.send_json(404, {"error": "Аккаунт не найден"}); return
                rows = db.execute("""SELECT m.*,u.username AS sender FROM messages m JOIN users u ON u.id=m.sender_id
                    WHERE m.id>? AND ((m.sender_id=? AND m.recipient_id=?) OR (m.sender_id=? AND m.recipient_id=?)) ORDER BY m.id LIMIT 200""",
                    (after, user["id"], other["id"], other["id"], user["id"])).fetchall()
            self.send_json(200, {"messages": [{"id": r["id"], "from": r["sender"], "body": r["body"], "created_at": r["created_at"]} for r in rows]}); return
        if path == "/api/admin/users":
            if not self.admin(): self.send_json(403, {"error": "Нужен токен администратора"}); return
            with connect() as db: rows = db.execute("SELECT * FROM users ORDER BY id").fetchall()
            self.send_json(200, {"users": [safe_user(r) for r in rows]}); return
        self.send_json(404, {"error": "Маршрут не найден"})

    def do_POST(self):
        path = urlparse(self.path).path
        try: data = self.body()
        except (ValueError, json.JSONDecodeError) as e: self.send_json(400, {"error": str(e)}); return
        try:
            if path == "/api/register":
                phone = re.sub(r"[\s()-]", "", str(data.get("phone", "")))
                email = str(data.get("email", "")).strip().lower()
                username = str(data.get("username", "")).strip().lstrip("@").lower()
                password = str(data.get("password", ""))
                if not re.fullmatch(r"\+[1-9]\d{7,14}", phone): raise ValueError("Введи номер в международном формате, например +40712345678")
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email): raise ValueError("Введи корректный email")
                if not re.fullmatch(r"[a-z0-9_]{3,24}", username): raise ValueError("Username: 3–24 символа, латиница, цифры и _")
                if len(password) < 8: raise ValueError("Пароль должен содержать минимум 8 символов")
                if not smtp_configured() and not DEV_CODES:
                    self.send_json(503, {"error": "Почта не настроена. Задай XCODER_SMTP_* или включи XCODER_DEV_CODES=1 только для разработки."}); return
                code = f"{secrets.randbelow(1_000_000):06d}"
                if smtp_configured():
                    try: send_email_code(email, code)
                    except (OSError, smtplib.SMTPException, ValueError) as e:
                        self.send_json(502, {"error": "Не удалось отправить письмо. Проверь SMTP-настройки."}); return
                with connect() as db:
                    salt = secrets.token_bytes(16).hex()
                    alias = new_virtual_number(db)
                    db.execute("INSERT INTO users(phone,username,virtual_number,email,display_name,salt,password_hash,created_at) VALUES(?,?,?,?,?,?,?,?)",
                               (phone, username, alias, email, username, salt, password_hash(password, salt), datetime.now(timezone.utc).isoformat()))
                    db.execute("INSERT OR REPLACE INTO challenges(phone,code,expires) VALUES(?,?,strftime('%s','now')+600)", ("email:" + email, code))
                response = {"message": "Код подтверждения отправлен на email" if smtp_configured() else "Демо-код (SMTP не настроен)", "number": alias, "phone": phone, "email": email}
                if DEV_CODES and not smtp_configured(): response["demo_code"] = code
                self.send_json(201, response); return
            if path == "/api/verify-phone":
                email, code = str(data.get("email", "")).strip().lower(), str(data.get("code", ""))
                if not email: raise ValueError("Нужен email, на который отправлен код")
                with connect() as db:
                    ch = db.execute("SELECT * FROM challenges WHERE phone=? AND expires>strftime('%s','now')", ("email:" + email,)).fetchone()
                    if not ch or not secrets.compare_digest(ch["code"], code): self.send_json(400, {"error": "Код неверный или устарел"}); return
                    db.execute("UPDATE users SET verified=1 WHERE email=?", (email,)); db.execute("DELETE FROM challenges WHERE phone=?", ("email:" + email,))
                self.send_json(200, {"verified": True}); return
            if path == "/api/login":
                login = str(data.get("login", "")).strip().lower().lstrip("@")
                password = str(data.get("password", ""))
                with connect() as db: row = db.execute("SELECT * FROM users WHERE username=? OR phone=?", (login, login)).fetchone()
                if not row or not secrets.compare_digest(password_hash(password, row["salt"]), row["password_hash"]): self.send_json(401, {"error": "Неверный логин или пароль"}); return
                if not row["verified"]: self.send_json(403, {"error": "Сначала подтверди номер"}); return
                token = secrets.token_urlsafe(32)
                with connect() as db: db.execute("UPDATE users SET access_token=? WHERE id=?", (token, row["id"]))
                self.send_json(200, {"token": token, "user": safe_user(row)}); return
            if path == "/api/messages":
                user = self.user()
                if not user: self.send_json(401, {"error": "Нужно войти"}); return
                peer = str(data.get("to", "")).strip().lower().lstrip("@")
                body = str(data.get("body", "")).strip()
                if not body or len(body) > 4000: raise ValueError("Сообщение должно содержать от 1 до 4000 символов")
                with connect() as db:
                    other = db.execute("SELECT id FROM users WHERE username=? AND verified=1", (peer,)).fetchone()
                    if not other: self.send_json(404, {"error": "Аккаунт не найден"}); return
                    cur = db.execute("INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",
                                     (user["id"], other["id"], body, datetime.now(timezone.utc).isoformat()))
                self.send_json(201, {"id": cur.lastrowid}); return
            if path == "/api/admin/verify":
                if not self.admin(): self.send_json(403, {"error": "Нужен токен администратора"}); return
                username = str(data.get("username", "")).strip().lower().lstrip("@")
                with connect() as db: cur = db.execute("UPDATE users SET verified=1 WHERE username=?", (username,))
                self.send_json(200 if cur.rowcount else 404, {"verified": bool(cur.rowcount)}); return
            if path == "/api/admin/bots":
                if not self.admin(): self.send_json(403, {"error": "Нужен токен администратора"}); return
                username = str(data.get("username", "")).strip().lstrip("@").lower()
                if not re.fullmatch(r"[a-z0-9_]{3,24}", username): raise ValueError("Некорректный username бота")
                salt = secrets.token_bytes(16).hex()
                with connect() as db:
                    alias = new_virtual_number(db)
                    cur = db.execute("INSERT INTO users(phone,username,virtual_number,display_name,salt,password_hash,verified,is_bot,created_at) VALUES(?,?,?,?,?,?,1,1,?)",
                        ("internal:" + alias, username, alias, str(data.get("display_name", username))[:48], salt, password_hash(secrets.token_urlsafe(), salt), datetime.now(timezone.utc).isoformat()))
                    row = db.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
                self.send_json(201, safe_user(row)); return
            self.send_json(404, {"error": "Маршрут не найден"})
        except sqlite3.IntegrityError:
            self.send_json(409, {"error": "Номер или username уже зарегистрирован"})
        except ValueError as e:
            self.send_json(400, {"error": str(e)})

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} {fmt % args}")


if __name__ == "__main__":
    init_db()
    print(f"XCoder local server: http://127.0.0.1:{PORT}")
    print(f"Admin token (save this): {ADMIN_TOKEN}")
    print("LAN access: open http://<PC-LAN-IP>:" + str(PORT) + " on the other device")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

