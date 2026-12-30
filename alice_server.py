"""Servidor web mobile-first da Alice com login, sessões e SQLite."""
import datetime
import http.cookies
import http.server
import json
import mimetypes
import os
import re
import socket
import urllib.parse

import alice_brain
import alice_db

import sys, threading, webbrowser
PASTA = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
RECURSOS = getattr(sys, "_MEIPASS", PASTA)
PUBLIC = os.path.join(RECURSOS, "public")
PORTA = int(os.environ.get("PORT") or os.environ.get("ALICE_PORT", "8088"))
COOKIE_NAME = "alice_session"


def _ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class AliceHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        print(f"[Alice] {self.address_string()} - {fmt % args}", flush=True)

    def _json(self, code, data, extra_headers=None):
        corpo = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def _body(self):
        tam = int(self.headers.get("Content-Length", "0") or "0")
        if tam <= 0:
            return {}
        bruto = self.rfile.read(tam)
        try:
            return json.loads(bruto.decode("utf-8"))
        except Exception:
            return {}

    def _token(self):
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        raw = self.headers.get("Cookie", "")
        if raw:
            c = http.cookies.SimpleCookie()
            try:
                c.load(raw)
                if COOKIE_NAME in c:
                    return c[COOKIE_NAME].value
            except Exception:
                pass
        return None

    def _require_user(self):
        user = alice_db.get_user_by_token(self._token())
        if not user:
            self._json(401, {"ok": False, "erro": "Faça login para continuar."})
            return None
        return user

    def _serve_static(self, rel_path):
        alvo = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
        caminho = os.path.normpath(os.path.join(PUBLIC, alvo))
        if not caminho.startswith(PUBLIC) or not os.path.isfile(caminho):
            # SPA fallback
            caminho = os.path.join(PUBLIC, "index.html")
            if not os.path.isfile(caminho):
                self._json(404, {"ok": False, "erro": "Arquivo não encontrado."})
                return
        ctype, _ = mimetypes.guess_type(caminho)
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        with open(caminho, "rb") as f:
            dados = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        rota = parsed.path

        if rota == "/api/categories":
            return self._json(200, {"ok": True, "categories": alice_brain.CATEGORIAS})

        if rota == "/api/auth/me":
            user = alice_db.get_user_by_token(self._token())
            if not user:
                return self._json(200, {"ok": True, "user": None})
            return self._json(200, {"ok": True, "user": user})

        if rota == "/api/conversations":
            user = self._require_user()
            if not user:
                return
            return self._json(200, {"ok": True, "conversations": alice_db.list_conversations(user["id"])})

        m = re.fullmatch(r"/api/conversations/(\d+)/messages", rota)
        if m:
            user = self._require_user()
            if not user:
                return
            msgs = alice_db.get_messages(user["id"], int(m.group(1)))
            if msgs is None:
                return self._json(404, {"ok": False, "erro": "Conversa não encontrada."})
            return self._json(200, {"ok": True, "messages": msgs})

        if rota == "/api/routines":
            user = self._require_user()
            if not user:
                return
            hoje = datetime.date.today().isoformat()
            return self._json(200, {"ok": True, "today": hoje, "routines": alice_db.list_routines(user["id"])})

        if rota == "/api/config/status":
            user = self._require_user()
            if not user:
                return
            cfg = alice_brain.carregar_cfg()
            return self._json(
                200,
                {
                    "ok": True,
                    "provedor": cfg.get("provedor", ""),
                    "base_url": cfg.get("base_url", ""),
                    "modelo": cfg.get("modelo", ""),
                    "tem_chave": bool(cfg.get("chave")),
                    "fallback_ativo": bool(cfg.get("fallback_ativo")),
                    "fallback_provedor": cfg.get("fallback_provedor", ""),
                    "fallback_base_url": cfg.get("fallback_base_url", ""),
                    "fallback_modelo": cfg.get("fallback_modelo", ""),
                    "tem_fallback_chave": bool(cfg.get("fallback_chave")),
                },
            )

        return self._serve_static(rota)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        rota = parsed.path
        body = self._body()

        if rota == "/api/auth/register":
            try:
                user = alice_db.create_user(
                    body.get("username", ""),
                    body.get("email", ""),
                    body.get("display_name", ""),
                    body.get("password", ""),
                )
            except ValueError as e:
                return self._json(400, {"ok": False, "erro": str(e)})
            token = alice_db.create_session(user["id"])
            cookie = f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={alice_db.SESSION_TTL}"
            return self._json(201, {"ok": True, "user": user, "token": token}, {"Set-Cookie": cookie})

        if rota == "/api/auth/login":
            user = alice_db.verify_login(body.get("identifier", ""), body.get("password", ""))
            if not user:
                return self._json(401, {"ok": False, "erro": "Usuário/e-mail ou senha incorretos."})
            token = alice_db.create_session(user["id"])
            cookie = f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={alice_db.SESSION_TTL}"
            return self._json(200, {"ok": True, "user": user, "token": token}, {"Set-Cookie": cookie})

        if rota == "/api/auth/logout":
            alice_db.delete_session(self._token())
            cookie = f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
            return self._json(200, {"ok": True}, {"Set-Cookie": cookie})

        if rota == "/api/conversations":
            user = self._require_user()
            if not user:
                return
            conv = alice_db.create_conversation(user["id"], body.get("title", "Nova conversa"), body.get("topic", ""))
            return self._json(201, {"ok": True, "conversation": conv})

        if rota == "/api/chat":
            user = self._require_user()
            if not user:
                return
            texto = (body.get("message") or "").strip()
            if not texto:
                return self._json(400, {"ok": False, "erro": "Digite uma mensagem."})
            conv_id = body.get("conversation_id")
            topic = (body.get("topic") or "").strip()
            nova_conv = False
            if not conv_id:
                conv = alice_db.create_conversation(user["id"], texto[:45], topic)
                conv_id = conv["id"]
                nova_conv = True
            else:
                conv_id = int(conv_id)
                existentes = alice_db.get_messages(user["id"], conv_id)
                if existentes is None:
                    return self._json(404, {"ok": False, "erro": "Conversa não encontrada."})
                nova_conv = len(existentes) == 0

            alice_db.add_message(
                user["id"],
                conv_id,
                "user",
                texto,
                update_title=(texto[:45] if nova_conv else None),
            )
            historico = alice_db.get_messages(user["id"], conv_id) or []
            cfg = alice_brain.carregar_cfg()
            resposta, meta = alice_brain.responder(cfg, historico, usuario=user, topico=topic)
            alice_db.add_message(user["id"], conv_id, "assistant", resposta, meta=meta)
            return self._json(
                200,
                {
                    "ok": True,
                    "conversation_id": conv_id,
                    "reply": resposta,
                    "meta": meta,
                },
            )

        if rota == "/api/routines":
            user = self._require_user()
            if not user:
                return
            try:
                r = alice_db.add_routine(user["id"], body.get("category", "autocuidado"), body.get("title", ""))
            except ValueError as e:
                return self._json(400, {"ok": False, "erro": str(e)})
            return self._json(201, {"ok": True, "routine": r})

        m = re.fullmatch(r"/api/routines/(\d+)/toggle", rota)
        if m:
            user = self._require_user()
            if not user:
                return
            hoje = datetime.date.today().isoformat()
            res = alice_db.toggle_routine(user["id"], int(m.group(1)), hoje)
            if not res:
                return self._json(404, {"ok": False, "erro": "Rotina não encontrada."})
            return self._json(200, {"ok": True, "routine": res, "today": hoje})

        if rota == "/api/config":
            user = self._require_user()
            if not user:
                return
            alice_brain.salvar_cfg(body)
            return self._json(200, {"ok": True})

        return self._json(404, {"ok": False, "erro": "Rota não encontrada."})

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        rota = parsed.path
        body = self._body()

        if rota == "/api/profile":
            user = self._require_user()
            if not user:
                return
            atualizado = alice_db.update_profile(
                user["id"],
                display_name=body.get("display_name"),
                avatar_emoji=body.get("avatar_emoji"),
                goals=body.get("goals"),
                preferences=body.get("preferences"),
            )
            return self._json(200, {"ok": True, "user": atualizado})

        return self._json(404, {"ok": False, "erro": "Rota não encontrada."})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        rota = parsed.path

        m = re.fullmatch(r"/api/conversations/(\d+)", rota)
        if m:
            user = self._require_user()
            if not user:
                return
            alice_db.delete_conversation(user["id"], int(m.group(1)))
            return self._json(200, {"ok": True})

        m = re.fullmatch(r"/api/routines/(\d+)", rota)
        if m:
            user = self._require_user()
            if not user:
                return
            alice_db.delete_routine(user["id"], int(m.group(1)))
            return self._json(200, {"ok": True})

        return self._json(404, {"ok": False, "erro": "Rota não encontrada."})


def main():
    alice_db.init_db()
    ip = _ip_local()
    servidor = http.server.ThreadingHTTPServer(("0.0.0.0", PORTA), AliceHandler)
    print("==============================================")
    print("  Alice — Sua conselheira do dia a dia 🌸")
    print(f"  No PC:      http://localhost:{PORTA}")
    print(f"  No celular: http://{ip}:{PORTA}")
    print("==============================================", flush=True)
    if not os.environ.get("PORT"):
        threading.Timer(1.2, lambda: webbrowser.open(f"http://localhost:{PORTA}")).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
