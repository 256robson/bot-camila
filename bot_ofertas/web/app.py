from html import escape
import hmac
import json
import os
import secrets
from urllib.parse import parse_qs

from bot_ofertas.identity import AuthStore


class WebApp:
    def __init__(self, auth: AuthStore, offer_service=None, secure_cookies: bool = False, telegram_publisher=None):
        self.auth = auth
        self.offer_service = offer_service
        self.secure_cookies = secure_cookies
        self.telegram_publisher = telegram_publisher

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
        if path == "/termos" and method == "GET":
            return self._serve_markdown_file(start_response, "Termos_de_Uso_e_Politica_de_Privacidade_KOPI.md", "Termos de Uso · KOPI")
        if path == "/privacidade" and method == "GET":
            return self._serve_markdown_file(start_response, "privacy.md", "Política de Privacidade · KOPI")
        if path == "/favicon.ico":
            return self._response(start_response, "Não encontrado", "404 Not Found")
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
            if self.telegram_publisher:
                approved = self._bool_value(form.get("approved"))
                chat_id = form.get("chat_id", "")
                if approved:
                    self.telegram_publisher.send(result.publication, str(user_id), chat_id, True)
            return self._response(start_response, self._preview(result))
        return self._response(start_response, "Não encontrado", "404 Not Found")

    def _api_login(self, environ, start_response):
        form = self._form(environ)
        cookies = self._cookies(environ.get("HTTP_COOKIE", ""))
        if not form.get("csrf") or not hmac.compare_digest(form.get("csrf", ""), cookies.get("login_csrf", "")):
            refresh = secrets.token_urlsafe(24)
            return self._json_response(
                start_response,
                {"error": "CSRF inválido."},
                "403 Forbidden",
                extra_headers=[("Set-Cookie", self._cookie("login_csrf", refresh, httponly=False))],
            )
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

        telegram_status = "not_requested"
        if self.telegram_publisher:
            approved = self._bool_value(form.get("approved"))
            chat_id = form.get("chat_id", "")
            if approved:
                telegram_result = self.telegram_publisher.send(result.publication, str(user_id), chat_id, True)
                telegram_status = getattr(telegram_result, "status", "sent")
            else:
                telegram_status = "pending_approval"

        payload = {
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
        }
        if self.telegram_publisher:
            payload["telegram"] = {"status": telegram_status, "chat_id": form.get("chat_id", "")}
        return self._json_response(start_response, payload)

    def _login(self, environ, start_response):
        form = self._form(environ)
        cookies = self._cookies(environ.get("HTTP_COOKIE", ""))
        if not form.get("csrf") or not hmac.compare_digest(form.get("csrf", ""), cookies.get("login_csrf", "")):
            refresh = secrets.token_urlsafe(24)
            return self._response(
                start_response,
                self._login_page(csrf=refresh, error="CSRF inválido"),
                "403 Forbidden",
                extra_headers=[("Set-Cookie", self._cookie("login_csrf", refresh, httponly=False))],
            )
        user_id = self.auth.authenticate(form.get("email", ""), form.get("password", ""))
        if not user_id:
            refresh = secrets.token_urlsafe(24)
            return self._response(
                start_response,
                self._login_page(csrf=refresh, error="Credenciais inválidas"),
                "401 Unauthorized",
                extra_headers=[("Set-Cookie", self._cookie("login_csrf", refresh, httponly=False))],
            )
        token, _csrf = self.auth.create_session(user_id)
        headers = [("Content-Type", "text/html; charset=utf-8"), ("Location", "/")]
        headers.append(("Set-Cookie", self._cookie("session", token)))
        headers.append(("Set-Cookie", self._cookie("csrf", _csrf, httponly=False)))
        start_response("302 Found", headers)
        return [b""]

    def _login_page(self, csrf="", error=""):
        error_block = (
            f"<div class='p-3 bg-red-900/40 border border-red-800 text-red-200 text-xs rounded-xl mb-4'>{escape(error)}</div>"
            if error else ""
        )
        return (
            "<!DOCTYPE html>"
            "<html lang='pt-BR'>"
            "<head>"
            "<meta charset='UTF-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
            "<title>KOPI · Sua oferta em um só lugar</title>"
            "<script src='https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4'></script>"
            "<link rel='preconnect' href='https://fonts.googleapis.com'>"
            "<link rel='preconnect' href='https://fonts.gstatic.com' crossorigin>"
            "<link href='https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap' rel='stylesheet'>"
            "<style>body { font-family: 'Inter', sans-serif; }</style>"
            "</head>"
            "<body class='bg-neutral-950 text-neutral-100 min-h-screen flex flex-col lg:flex-row antialiased'>"
            "<!-- LADO ESQUERDO: Posicionamento Limpo e Direto -->"
            "<div class='lg:w-1/2 bg-neutral-950 border-r border-neutral-800/80 p-8 lg:p-16 flex flex-col justify-between relative overflow-hidden'>"
            "<div class='absolute -top-32 -left-32 w-96 h-96 bg-amber-400/5 rounded-full blur-3xl pointer-events-none'></div>"
            "<div>"
            "<div class='flex items-center gap-3 mb-12'>"
            "<span class='bg-amber-400 text-neutral-950 font-extrabold px-3 py-1.5 rounded-lg text-sm tracking-wider shadow-lg shadow-amber-400/10'>K</span>"
            "<span class='text-white font-semibold tracking-tight text-lg'>KOPI</span>"
            "</div>"
            "<div class='max-w-md'>"
            "<span class='text-amber-400 text-xs font-semibold tracking-widest uppercase block mb-3'>Plataforma Oficial</span>"
            "<h1 class='text-4xl lg:text-5xl font-bold text-white tracking-tight leading-tight mb-4'>Sua oferta em um só lugar.</h1>"
            "<p class='text-neutral-400 text-sm lg:text-base leading-relaxed'>Centralize sua operação, gerencie links e otimize seus resultados com alta performance.</p>"
            "</div>"
            "</div>"
            "<div class='text-xs text-neutral-500 font-medium pt-12'>✓ Ambiente seguro e integrado para sua rotina profissional.</div>"
            "</div>"
            "<!-- LADO DIREITO: Login Universal e Limpo -->"
            "<div class='lg:w-1/2 bg-neutral-900/30 flex flex-col justify-between p-8 lg:p-16'>"
            "<div class='flex justify-end gap-6 text-xs text-neutral-400 font-medium'>"
            "<a href='#' class='hover:text-white transition-colors'>Ajuda e suporte</a>"
            "</div>"
            "<div class='max-w-md w-full mx-auto my-auto py-12'>"
            "<div class='mb-8'>"
            "<h2 class='text-2xl lg:text-3xl font-bold text-white tracking-tight mb-2'>Acesse sua conta</h2>"
            "<p class='text-neutral-400 text-sm'>Entre com suas credenciais para gerenciar suas operações.</p>"
            "</div>"
            f"{error_block}"
            "<form method='post' action='/login' class='space-y-4'>"
            f"<input type='hidden' name='csrf' value='{escape(csrf)}'>"
            "<div>"
            "<label class='block text-xs font-medium text-neutral-300 mb-1.5'>E-mail</label>"
            "<input type='email' name='email' required placeholder='seu@email.com' class='w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-sm text-neutral-100 placeholder-neutral-600 focus:outline-none focus:border-amber-400 transition-colors'>"
            "</div>"
            "<div>"
            "<label class='block text-xs font-medium text-neutral-300 mb-1.5'>Senha</label>"
            "<div class='relative'>"
            "<input type='password' name='password' required placeholder='••••••••••••' class='w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-sm text-neutral-100 placeholder-neutral-600 focus:outline-none focus:border-amber-400 transition-colors'>"
            "</div>"
            "</div>"
            "<div class='flex items-center justify-between text-xs pt-1'>"
            "<label class='flex items-center gap-2 text-neutral-400 cursor-pointer'>"
            "<input type='checkbox' name='remember' class='rounded bg-neutral-950 border-neutral-800 text-amber-400 focus:ring-0'>"
            "Lembrar de mim"
            "</label>"
            "<a href='#' class='text-amber-400 hover:underline font-medium'>Esqueci minha senha</a>"
            "</div>"
            "<div class='pt-2'>"
            "<label class='flex items-start gap-2.5 text-xs text-neutral-400 cursor-pointer'>"
            "<input type='checkbox' name='terms_accepted' required class='mt-0.5 rounded bg-neutral-950 border-neutral-800 text-amber-400 focus:ring-0'>"
            "<span>Estou de acordo e aceito os <a href='/termos' target='_blank' class='text-amber-400 underline hover:text-amber-300 font-medium'>Termos de Uso</a> e a <a href='/privacidade' target='_blank' class='text-amber-400 underline hover:text-amber-300 font-medium'>Política de Privacidade</a> <span class='text-amber-400'>*</span></span>"
            "</label>"
            "</div>"
            "<button type='submit' class='w-full mt-4 bg-amber-400 hover:bg-amber-300 text-neutral-950 font-semibold py-3.5 rounded-xl text-sm transition-colors cursor-pointer shadow-lg shadow-amber-400/10 text-center'>"
            "Entrar →"
            "</button>"
            "</form>"
            "<div class='mt-8 text-center text-xs text-neutral-500'>"
            "Sua conta está sujeita aos <a href='/termos' target='_blank' class='underline hover:text-neutral-400'>Termos de uso</a> e à <a href='/privacidade' target='_blank' class='underline hover:text-neutral-400'>Política de privacidade</a> do KOPI."
            "</div>"
            "</div>"
            "<div class='text-center text-xs text-neutral-600'>© 2026 Kopi</div>"
            "</div>"
            "</body>"
            "</html>"
        )

    def _serve_markdown_file(self, start_response, filename, page_title):
        file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), filename)
        content = ""
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        else:
            content = "# Arquivo não encontrado"

        html_body = (
            "<!DOCTYPE html>"
            "<html lang='pt-BR'>"
            "<head>"
            "<meta charset='UTF-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
            f"<title>{escape(page_title)}</title>"
            "<script src='https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4'></script>"
            "<link rel='preconnect' href='https://fonts.googleapis.com'>"
            "<link rel='preconnect' href='https://fonts.gstatic.com' crossorigin>"
            "<link href='https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap' rel='stylesheet'>"
            "<style>body { font-family: 'Inter', sans-serif; }</style>"
            "</head>"
            "<body class='bg-neutral-950 text-neutral-100 min-h-screen p-6 md:p-12 antialiased flex flex-col justify-between'>"
            "<div class='max-w-3xl mx-auto w-full bg-neutral-900/60 border border-neutral-800 rounded-2xl p-6 md:p-10 shadow-2xl'>"
            "<div class='flex items-center justify-between mb-8 pb-4 border-b border-neutral-800'>"
            "<div class='flex items-center gap-3'>"
            "<span class='bg-amber-400 text-neutral-950 font-extrabold px-3 py-1.5 rounded-lg text-sm tracking-wider shadow-lg shadow-amber-400/10'>K</span>"
            "<span class='text-white font-semibold tracking-tight text-lg'>KOPI</span>"
            "</div>"
            "<a href='/login' class='text-xs font-medium text-amber-400 hover:underline'>← Voltar para o Login</a>"
            "</div>"
            f"<article class='prose prose-invert max-w-none text-neutral-300 text-sm leading-relaxed whitespace-pre-wrap font-sans'>{escape(content)}</article>"
            "</div>"
            "<div class='text-center text-xs text-neutral-600 mt-8'>© 2026 Kopi · Todos os direitos reservados</div>"
            "</body>"
            "</html>"
        )
        return self._response(start_response, html_body)

    def _dashboard(self, csrf):
        file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "index_user.html")
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return content.replace("{{CSRF_TOKEN}}", escape(csrf))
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
        headers = [
            ("Content-Type", "text/html; charset=utf-8"),
            ("Cache-Control", "no-store"),
            ("Content-Security-Policy", "default-src 'self' 'unsafe-inline' https:; font-src 'self' https: data:; style-src 'self' 'unsafe-inline' https:; script-src 'self' 'unsafe-inline' https:;"),
            ("X-Frame-Options", "DENY"),
        ]
        headers.extend(extra_headers or [])
        start_response(status, headers)
        return [body.encode()]

    @staticmethod
    def _bool_value(value):
        if value is None:
            return False
        return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}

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
