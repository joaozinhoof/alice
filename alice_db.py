"""Banco SQLite da Alice: usuários, login com hash PBKDF2, sessões, conversas e rotinas."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time

import sys
PASTA = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PASTA, "alice.db")
SESSION_TTL = 60 * 60 * 24 * 30  # 30 dias


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def init_db():
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                avatar_emoji TEXT DEFAULT '🌸',
                goals_json TEXT DEFAULT '[]',
                preferences_json TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                topic TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                meta TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS routines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                done_date TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )


def _hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return dk.hex(), salt


def _user_dict(row):
    if not row:
        return None
    try:
        goals = json.loads(row["goals_json"] or "[]")
    except Exception:
        goals = []
    try:
        prefs = json.loads(row["preferences_json"] or "{}")
    except Exception:
        prefs = {}
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "display_name": row["display_name"],
        "avatar_emoji": row["avatar_emoji"] or "🌸",
        "goals": goals,
        "preferences": prefs,
        "created_at": row["created_at"],
    }


def create_user(username, email, display_name, password):
    username = (username or "").strip().lower()
    email = (email or "").strip().lower()
    display_name = (display_name or username).strip()
    if len(username) < 3:
        raise ValueError("Usuário deve ter pelo menos 3 caracteres.")
    if "@" not in email or "." not in email:
        raise ValueError("Informe um e-mail válido.")
    if len(password or "") < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    pw_hash, salt = _hash_password(password)
    agora = int(time.time())
    try:
        with _conn() as c:
            cur = c.execute(
                "INSERT INTO users (username, email, display_name, password_hash, salt, avatar_emoji, goals_json, preferences_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, '🌸', ?, '{}', ?)",
                (username, email, display_name, pw_hash, salt, json.dumps(["Maquiagem", "Yoga", "Autocuidado"]), agora),
            )
            uid = cur.lastrowid
            # Rotinas iniciais acolhedoras para quem acaba de criar conta
            iniciais = [
                ("skincare", "Lavar o rosto e passar protetor solar"),
                ("yoga", "5 min de alongamento ao acordar"),
                ("autocuidado", "Beber pelo menos 2L de água hoje"),
                ("danca", "Colocar uma música boa e se movimentar"),
            ]
            for cat, titulo in iniciais:
                c.execute(
                    "INSERT INTO routines (user_id, category, title, done_date, created_at) VALUES (?, ?, ?, '', ?)",
                    (uid, cat, titulo, agora),
                )
            row = c.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            return _user_dict(row)
    except sqlite3.IntegrityError:
        raise ValueError("Usuário ou e-mail já está cadastrado.")


def verify_login(identifier, password):
    ident = (identifier or "").strip().lower()
    if not ident or not password:
        return None
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM users WHERE lower(username) = ? OR lower(email) = ?",
            (ident, ident),
        ).fetchone()
        if not row:
            return None
        esperado, _ = _hash_password(password, row["salt"])
        if not hmac.compare_digest(esperado, row["password_hash"]):
            return None
        return _user_dict(row)


def create_session(user_id):
    token = secrets.token_urlsafe(32)
    agora = int(time.time())
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (agora,))
        c.execute(
            "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token, user_id, agora + SESSION_TTL, agora),
        )
    return token


def get_user_by_token(token):
    if not token:
        return None
    agora = int(time.time())
    with _conn() as c:
        row = c.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token = ? AND s.expires_at >= ?",
            (token, agora),
        ).fetchone()
        return _user_dict(row)


def delete_session(token):
    if not token:
        return
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE token = ?", (token,))


def update_profile(user_id, display_name=None, avatar_emoji=None, goals=None, preferences=None):
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        novo_nome = (display_name or row["display_name"]).strip()[:60]
        novo_avatar = (avatar_emoji or row["avatar_emoji"] or "🌸").strip()[:8]
        novos_goals = goals if isinstance(goals, list) else json.loads(row["goals_json"] or "[]")
        novas_prefs = preferences if isinstance(preferences, dict) else json.loads(row["preferences_json"] or "{}")
        c.execute(
            "UPDATE users SET display_name = ?, avatar_emoji = ?, goals_json = ?, preferences_json = ? WHERE id = ?",
            (novo_nome, novo_avatar, json.dumps(novos_goals, ensure_ascii=False), json.dumps(novas_prefs, ensure_ascii=False), user_id),
        )
        atualizado = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _user_dict(atualizado)


def create_conversation(user_id, title="Nova conversa", topic=""):
    agora = int(time.time())
    titulo = (title or "Nova conversa").strip()[:80]
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO conversations (user_id, title, topic, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, titulo, (topic or "")[:40], agora, agora),
        )
        cid = cur.lastrowid
        return {"id": cid, "title": titulo, "topic": topic or "", "created_at": agora, "updated_at": agora}


def list_conversations(user_id):
    with _conn() as c:
        rows = c.execute(
            "SELECT id, title, topic, created_at, updated_at FROM conversations "
            "WHERE user_id = ? ORDER BY updated_at DESC LIMIT 50",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_conversation(user_id, conv_id):
    with _conn() as c:
        c.execute("DELETE FROM conversations WHERE id = ? AND user_id = ?", (conv_id, user_id))


def get_messages(user_id, conv_id):
    with _conn() as c:
        conv = c.execute("SELECT id FROM conversations WHERE id = ? AND user_id = ?", (conv_id, user_id)).fetchone()
        if not conv:
            return None
        rows = c.execute(
            "SELECT id, role, content, meta, created_at FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conv_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def add_message(user_id, conv_id, role, content, meta="", update_title=None):
    agora = int(time.time())
    with _conn() as c:
        c.execute(
            "INSERT INTO messages (conversation_id, user_id, role, content, meta, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (conv_id, user_id, role, content, meta or "", agora),
        )
        if update_title:
            c.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                (update_title[:60], agora, conv_id, user_id),
            )
        else:
            c.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ? AND user_id = ?",
                (agora, conv_id, user_id),
            )


def list_routines(user_id):
    with _conn() as c:
        rows = c.execute(
            "SELECT id, category, title, done_date, created_at FROM routines WHERE user_id = ? ORDER BY id ASC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def add_routine(user_id, category, title):
    agora = int(time.time())
    cat = (category or "autocuidado").strip()[:30]
    tit = (title or "").strip()[:120]
    if not tit:
        raise ValueError("Digite uma descrição para a rotina.")
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO routines (user_id, category, title, done_date, created_at) VALUES (?, ?, ?, '', ?)",
            (user_id, cat, tit, agora),
        )
        return {"id": cur.lastrowid, "category": cat, "title": tit, "done_date": "", "created_at": agora}


def toggle_routine(user_id, routine_id, today_str):
    with _conn() as c:
        row = c.execute("SELECT done_date FROM routines WHERE id = ? AND user_id = ?", (routine_id, user_id)).fetchone()
        if not row:
            return None
        novo = "" if row["done_date"] == today_str else today_str
        c.execute("UPDATE routines SET done_date = ? WHERE id = ? AND user_id = ?", (novo, routine_id, user_id))
        return {"id": routine_id, "done_date": novo}


def delete_routine(user_id, routine_id):
    with _conn() as c:
        c.execute("DELETE FROM routines WHERE id = ? AND user_id = ?", (routine_id, user_id))
