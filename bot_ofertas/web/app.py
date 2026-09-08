from html import escape
import hmac
import json
import secrets
from urllib.parse import parse_qs

from bot_ofertas.identity import AuthStore


class WebApp:
    def __init__(self, auth: AuthStore, offer_service=None, secure_cookies: bool = False):
        self.auth = auth
        self.offer_service = offer_service
        self.secure_cookies = secure_cookies

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO", "/")
        method = environ.get("REQUEST_METHOD", "GET")
        cookies = self._cookies(environ.get("HTTP_COOKIE", ""))
        user_id = self.auth.get_session_user(cookies.get("session", "")) if cookies.get("session") else None
        if path == "/api/auth/csrf" and method == "GET":
            csrf = secrets.token_urlsafe(24)
            return self._json_response(
                start_response,
                {"csrf": csrf},
                extra_headers=[("Set-Cookie", self._cookie("login_csrf", csrf, httponly=False))],
            )
        if path == "/api/login" and method == "POST":
            return self._api_login(environ, start_response)
        if path == "/api/session" and method == "GET":
            if not user_id:
                return self._json_response(start_response, {"authenticated": False}, "401 Unauthorized")
            csrf = self.auth.rotate_csrf(cookies["session"])
            return self._json_response(
                start_response,
                {"authenticated": True, "user_id": user_id, "csrf": csrf},
                extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))],
            )
            if path == "/api/logout" and method == "POST":
                if cookies.get("session"):
                    self.auth.revoke_session(cookies["session"])
                return self._json_response(start_response, {"authenticated": False})
        if path == "/api/offer" and method == "POST":
            return self._api_offer(environ, start_response, user_id, cookies)
        if path == "/login" and method == "GET":
            csrf = secrets.token_urlsafe(24)
            start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store"), ("Set-Cookie", self._cookie("login_csrf", csrf, httponly=False))])
            return [self._login_page(csrf).encode()]
        if path == "/login" and method == "POST":
            return self._login(environ, start_response)
        if path == "/logout" and method == "POST":
            if user_id and self.auth.get_session_user(cookies.get("session"), self._form(environ).get("csrf")):
                self.auth.revoke_session(cookies["session"])
            return self._redirect(start_response, "/login")
        if not user_id:
            return self._redirect(start_response, "/login")
        if path == "/" and method == "GET":
            csrf = self.auth.rotate_csrf(cookies["session"])
            return self._response(start_response, self._dashboard(csrf), extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))])
        csrf = cookies.get("csrf", "")
        if path == "/affiliate" and method == "POST":
            form = self._form(environ)
            if not self.auth.get_session_user(cookies["session"], form.get("csrf")):
                return self._response(start_response, "CSRF inválido", "403 Forbidden")
            self.auth.set_affiliate_code(user_id, form.get("affiliate_code", ""))
            return self._redirect(start_response, "/")
        if path == "/offer" and method == "POST":
            form = self._form(environ)
            if not self.auth.get_session_user(cookies["session"], form.get("csrf")):
                return self._response(start_response, "CSRF inválido", "403 Forbidden")
            if not self.offer_service:
                return self._response(start_response, "Serviço de ofertas não configurado", "503 Service Unavailable")
            try:
                result = self.offer_service.process(form.get("url", ""), str(user_id))
            except Exception as error:
                return self._response(start_response, f"<p>{escape(str(error))}</p><a href='/'>Voltar</a>", "422 Unprocessable Entity")
            return self._response(start_response, self._preview(result))
        return self._response(start_response, "Não encontrado", "404 Not Found")

    def _api_login(self, environ, start_response):
        form = self._form(environ)
        cookies = self._cookies(environ.get("HTTP_COOKIE", ""))
        if not form.get("csrf") or not hmac.compare_digest(form.get("csrf", ""), cookies.get("login_csrf", "")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")
        user_id = self.auth.authenticate(form.get("email", ""), form.get("password", ""))
        if not user_id:
            return self._json_response(start_response, {"error": "Credenciais inválidas."}, "401 Unauthorized")
        token, csrf = self.auth.create_session(user_id)
        return self._json_response(
            start_response,
            {"authenticated": True, "user_id": user_id, "csrf": csrf},
            extra_headers=[
                ("Set-Cookie", self._cookie("session", token)),
                ("Set-Cookie", self._cookie("csrf", csrf, httponly=False)),
            ],
        )

    def _api_offer(self, environ, start_response, user_id, cookies):
        if not user_id:
            return self._json_response(start_response, {"error": "Não autenticado."}, "401 Unauthorized")
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")
        if not self.offer_service:
            return self._json_response(start_response, {"error": "Serviço de ofertas não configurado."}, "503 Service Unavailable")
        try:
            result = self.offer_service.process(form.get("url", ""), str(user_id))
        except Exception as error:
            return self._json_response(start_response, {"error": str(error)}, "422 Unprocessable Entity")
        return self._json_response(start_response, {
            "product": {
                "title": result.product.title,
                "image_url": result.product.image_url,
                "current_price": result.product.current_price,
                "original_price": result.product.original_price,
                "available": result.product.available,
                "source_url": result.product.source_url,
                "affiliate_url": result.product.affiliate_url,
            },
            "comparison": {
                "previous_price": result.price_comparison.previous_price,
                "reduction_percent": result.price_comparison.reduction_percent,
            },
            "publication": {"text": result.publication.text, "image_url": result.publication.image_url},
        })

    def _login(self, environ, start_response):
        form = self._form(environ)
        cookies = self._cookies(environ.get("HTTP_COOKIE", ""))
        if not form.get("csrf") or not hmac.compare_digest(form.get("csrf", ""), cookies.get("login_csrf", "")):
            return self._response(start_response, "CSRF inválido", "403 Forbidden")
        user_id = self.auth.authenticate(form.get("email", ""), form.get("password", ""))
        if not user_id:
            return self._response(start_response, self._login_page(error="Credenciais inválidas"), "401 Unauthorized")
        token, _csrf = self.auth.create_session(user_id)
        headers = [("Content-Type", "text/html; charset=utf-8"), ("Location", "/")]
        headers.append(("Set-Cookie", self._cookie("session", token)))
        headers.append(("Set-Cookie", self._cookie("csrf", _csrf, httponly=False)))
        start_response("302 Found", headers)
        return [b""]

    def _login_page(self, csrf="", error=""):
        message = f"<p>{escape(error)}</p>" if error else ""
        return f"<!doctype html><html lang='pt-BR'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Entrar</title><main><h1>Bot de ofertas</h1>{message}<form method='post' action='/login'><input type='hidden' name='csrf' value='{escape(csrf)}'><label>E-mail<input name='email' type='email' required></label><label>Senha<input name='password' type='password' required></label><button>Entrar</button></form></main>"

    def _dashboard(self, csrf):
        return f"<!doctype html><html lang='pt-BR'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Oferta</title><main><h1>Nova oferta</h1><form method='post' action='/offer'><input type='hidden' name='csrf' value='{escape(csrf)}'><label>Link do Mercado Livre<input name='url' type='url' required></label><button>Gerar prévia</button></form><form method='post' action='/affiliate'><input type='hidden' name='csrf' value='{escape(csrf)}'><label>Código de afiliado<input name='affiliate_code' type='password' autocomplete='off'></label><button>Salvar código</button></form></main>"

    @staticmethod
    def _preview(result):
        return (
            "<!doctype html><html lang='pt-BR'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Prévia da oferta</title><main><h1>Prévia</h1>"
            f"<img src='{escape(result.publication.image_url)}' alt='' style='max-width:100%'>"
            f"<pre>{escape(result.publication.text)}</pre>"
            f"<button type='button' onclick=\"navigator.clipboard.writeText(document.querySelector('pre').innerText)\">Copiar texto</button>"
            "<p><a href='/'>Nova oferta</a></p></main></html>"
        )

    @staticmethod
    def _form(environ):
        length = min(int(environ.get("CONTENT_LENGTH") or 0), 16_384)
        raw = environ["wsgi.input"].read(length).decode("utf-8", errors="replace")
        return {key: values[0] for key, values in parse_qs(raw).items()}

    @staticmethod
    def _cookies(raw):
        return {part.strip().split("=", 1)[0]: part.strip().split("=", 1)[1] for part in raw.split(";") if "=" in part}

    def _cookie(self, name, value, httponly=True):
        secure = "; Secure" if self.secure_cookies else ""
        http_only = "; HttpOnly" if httponly else ""
        return f"{name}={value}{http_only}; SameSite=Lax; Path=/{secure}"

    @staticmethod
    def _response(start_response, body, status="200 OK", extra_headers=None):
        headers = [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store"), ("Content-Security-Policy", "default-src 'self'"), ("X-Frame-Options", "DENY")]
        headers.extend(extra_headers or [])
        start_response(status, headers)
        return [body.encode()]

    @staticmethod
    def _json_response(start_response, payload, status="200 OK", extra_headers=None):
        headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")]
        headers.extend(extra_headers or [])
        start_response(status, headers)
        return [json.dumps(payload, ensure_ascii=False).encode()]

    @staticmethod
    def _redirect(start_response, location):
        start_response("302 Found", [("Location", location)])
        return [b""]
