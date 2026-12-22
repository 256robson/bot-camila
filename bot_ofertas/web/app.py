from html import escape
import hmac
import json
import os
import secrets
from datetime import datetime, timezone
from urllib.parse import parse_qs

from bot_ofertas.identity import AdminRegistrationService, AuthStore, CpfProtector
from bot_ofertas.whatsapp import EvolutionApiError


class WebApp:
    def __init__(self, auth: AuthStore, offer_service=None, secure_cookies: bool = False, telegram_publisher=None, whatsapp_service=None):
        self.auth = auth
        self.offer_service = offer_service
        self.secure_cookies = secure_cookies
        self.telegram_publisher = telegram_publisher
        self.whatsapp_service = whatsapp_service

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
        if path == "/api/admin/clients" and method == "GET":
            return self._api_admin_get_clients(environ, start_response, user_id, cookies)
        if path == "/api/admin/platform-health" and method == "GET":
            return self._api_admin_platform_health(start_response, user_id)
        if path == "/api/admin/technical-events" and method == "GET":
            return self._api_admin_technical_events(start_response, user_id)
        if path == "/api/admin/create-client" and method == "POST":
            return self._api_admin_create_client(environ, start_response, user_id, cookies)
        if path == "/api/admin/update-client" and method == "POST":
            return self._api_admin_update_client(environ, start_response, user_id, cookies)
        if path == "/api/admin/operational-cost" and method == "POST":
            return self._api_admin_add_cost(environ, start_response, user_id, cookies)
        if path == "/api/admin/manual-payment" and method == "POST":
            return self._api_admin_add_payment(environ, start_response, user_id, cookies)
        if path == "/api/offer" and method == "POST":
            return self._api_offer(environ, start_response, user_id, cookies)
        if path == "/api/whatsapp/instance/create" and method == "POST":
            return self._api_whatsapp_instance(environ, start_response, user_id, cookies)
        if path == "/api/whatsapp/instance/qr" and method == "GET":
            return self._api_whatsapp_qr(start_response, user_id)
        if path == "/api/whatsapp/groups" and method == "GET":
            return self._api_whatsapp_groups(start_response, user_id)
        if path == "/api/whatsapp/broadcast" and method == "POST":
            return self._api_whatsapp_broadcast(environ, start_response, user_id, cookies)
        if path == "/api/whatsapp/broadcast/status" and method == "GET":
            return self._api_whatsapp_broadcast_status(start_response, user_id)
        if path == "/login" and method == "GET":
            csrf = secrets.token_urlsafe(24)
            start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store"), ("Set-Cookie", self._cookie("login_csrf", csrf, httponly=False))])
            return [self._login_page(csrf).encode()]
        if path == "/login" and method == "POST":
            return self._login(environ, start_response)
        if path == "/termos" and method == "GET":
            return self._serve_html_file(start_response, "kopi-termos-politica.html", "Termos de Uso · KOPI")
        if path == "/privacidade" and method == "GET":
            return self._serve_html_file(start_response, "kopi-politica-privacidade-v2.html", "Política de Privacidade · KOPI")
        if path == "/favicon.ico":
            return self._response(start_response, "Não encontrado", "404 Not Found")
        if path == "/logout" and method == "POST":
            if user_id and self.auth.get_session_user(cookies.get("session"), self._form(environ).get("csrf")):
                self.auth.revoke_session(cookies["session"])
            return self._redirect(start_response, "/login")
        if not user_id:
            return self._redirect(start_response, "/login")
        if path == "/change-password" and method == "GET":
            csrf = self.auth.rotate_csrf(cookies["session"])
            return self._response(start_response, self._change_password_page(csrf), extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))])
        if path == "/change-password" and method == "POST":
            return self._change_password(environ, start_response, user_id, cookies)
        if self._must_change_password(user_id) and path != "/change-password":
            return self._redirect(start_response, "/change-password")
        if path == "/" and method == "GET":
            csrf = self.auth.rotate_csrf(cookies["session"])
            return self._response(start_response, self._dashboard(csrf, user_id=user_id), extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))])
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
        if self._must_change_password(user_id):
            return self._json_response(start_response, {"error": "Troque sua senha antes de continuar."}, "403 Forbidden")
        if not self.offer_service:
            return self._json_response(start_response, {"error": "Serviço de ofertas não configurado."}, "503 Service Unavailable")
        try:
            result = self.offer_service.process(form.get("url", ""), str(user_id))
        except Exception as error:
            self._record_platform_health("mercado_livre", "OFFLINE", str(error))
            return self._json_response(start_response, {"error": str(error)}, "422 Unprocessable Entity")
        self._record_platform_health("mercado_livre", "ONLINE")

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
            "promotion": {
                "discount_percentage": result.promotion_metrics.discount_percentage,
                "savings_amount": result.promotion_metrics.savings_amount,
            },
            "publication": {"text": result.publication.text, "image_url": result.publication.image_url},
        }
        if self.telegram_publisher:
            payload["telegram"] = {"status": telegram_status, "chat_id": form.get("chat_id", "")}
        return self._json_response(start_response, payload)

    def _api_whatsapp_instance(self, environ, start_response, user_id, cookies):
        if not self._whatsapp_authorized(environ, user_id, cookies):
            return self._json_response(start_response, {"error": "Não autenticado ou CSRF inválido."}, "403 Forbidden")
        try:
            return self._json_response(start_response, self._require_whatsapp().create_or_get_instance(user_id))
        except EvolutionApiError as error:
            return self._json_response(start_response, {"error": str(error)}, "503 Service Unavailable")

    def _api_whatsapp_qr(self, start_response, user_id):
        if not user_id:
            return self._json_response(start_response, {"error": "Não autenticado."}, "401 Unauthorized")
        try:
            return self._json_response(start_response, self._require_whatsapp().qr_status(user_id))
        except EvolutionApiError as error:
            return self._json_response(start_response, {"error": str(error)}, "503 Service Unavailable")

    def _api_whatsapp_groups(self, start_response, user_id):
        if not user_id:
            return self._json_response(start_response, {"error": "Não autenticado."}, "401 Unauthorized")
        try:
            return self._json_response(start_response, {"groups": self._require_whatsapp().groups(user_id)})
        except ConnectionError as error:
            return self._json_response(start_response, {"error": str(error)}, "409 Conflict")
        except EvolutionApiError as error:
            return self._json_response(start_response, {"error": str(error)}, "503 Service Unavailable")

    def _api_whatsapp_broadcast(self, environ, start_response, user_id, cookies):
        form = self._form(environ)
        if not user_id or not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "Não autenticado ou CSRF inválido."}, "403 Forbidden")
        try:
            group_ids = json.loads(form.get("group_ids", "[]"))
            if not isinstance(group_ids, list) or not all(isinstance(group_id, str) for group_id in group_ids):
                raise ValueError("Lista de grupos inválida.")
            return self._json_response(start_response, self._require_whatsapp().enqueue_broadcast(user_id, group_ids, form.get("text", "")), "202 Accepted")
        except EvolutionApiError as error:
            return self._json_response(start_response, {"error": str(error)}, "503 Service Unavailable")
        except (ValueError, ConnectionError) as error:
            return self._json_response(start_response, {"error": str(error)}, "409 Conflict")

    def _api_whatsapp_broadcast_status(self, start_response, user_id):
        if not user_id:
            return self._json_response(start_response, {"error": "Não autenticado."}, "401 Unauthorized")
        rows = self.auth.connection.execute(
            "SELECT group_jid, status, sent_at, last_error FROM whatsapp_send_jobs WHERE user_id = ? ORDER BY id DESC LIMIT 100", (user_id,)
        ).fetchall()
        return self._json_response(start_response, {"jobs": [
            {"group_id": row[0], "status": row[1], "sent_at": row[2], "error": row[3]} for row in rows
        ]})

    def _whatsapp_authorized(self, environ, user_id, cookies):
        if not user_id:
            return False
        return bool(self.auth.get_session_user(cookies.get("session", ""), self._form(environ).get("csrf")))

    def _require_whatsapp(self):
        if not self.whatsapp_service:
            raise EvolutionApiError("Integração do WhatsApp não foi configurada neste servidor.")
        return self.whatsapp_service

    def _record_platform_health(self, platform, status, error=None):
        previous = self.auth.connection.execute(
            "SELECT status FROM platform_health WHERE platform = ?",
            (platform,),
        ).fetchone()
        now = datetime.now(timezone.utc).isoformat()
        self.auth.connection.execute(
            "INSERT INTO platform_health(platform, status, last_checked_at, last_error) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(platform) DO UPDATE SET status = excluded.status, "
            "last_checked_at = excluded.last_checked_at, last_error = excluded.last_error",
            (platform, status, now, error),
        )
        if status == "OFFLINE":
            self.auth.connection.execute(
                "INSERT INTO technical_events(platform, event_type, message, occurred_at) VALUES (?, 'FAILURE', ?, ?)",
                (platform, error or "Falha não especificada.", now),
            )
        elif previous and previous[0] == "OFFLINE":
            self.auth.connection.execute(
                "INSERT INTO technical_events(platform, event_type, message, occurred_at) VALUES (?, 'RECOVERY', ?, ?)",
                (platform, "Serviço voltou a responder normalmente.", now),
            )
        self.auth.connection.commit()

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
        destination = "/change-password" if self._must_change_password(user_id) else "/"
        headers = [("Content-Type", "text/html; charset=utf-8"), ("Location", destination)]
        headers.append(("Set-Cookie", self._cookie("session", token)))
        headers.append(("Set-Cookie", self._cookie("csrf", _csrf, httponly=False)))
        start_response("302 Found", headers)
        return [b""]

    def _must_change_password(self, user_id) -> bool:
        row = self.auth.connection.execute(
            "SELECT must_change_password FROM user_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return bool(row and row[0])

    def _change_password(self, environ, start_response, user_id, cookies):
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            csrf = self.auth.rotate_csrf(cookies["session"])
            return self._response(
                start_response,
                self._change_password_page(csrf, error="CSRF inválido"),
                "403 Forbidden",
                extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))],
            )
        new_password = form.get("new_password", "")
        confirm_password = form.get("confirm_password", "")
        csrf = self.auth.rotate_csrf(cookies["session"])
        if new_password != confirm_password:
            return self._response(
                start_response,
                self._change_password_page(csrf, error="As senhas não conferem."),
                extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))],
            )
        if len(new_password) < 8 or len(new_password) > 256:
            return self._response(
                start_response,
                self._change_password_page(csrf, error="A senha deve ter entre 8 e 256 caracteres."),
                extra_headers=[("Set-Cookie", self._cookie("csrf", csrf, httponly=False))],
            )
        self.auth.update_password(user_id, new_password)
        self.auth.connection.execute(
            "UPDATE user_profiles SET must_change_password = 0, updated_at = ? WHERE user_id = ?",
            (datetime.now(timezone.utc).isoformat(), user_id),
        )
        self.auth.connection.commit()
        return self._redirect(start_response, "/")

    def _change_password_page(self, csrf="", error=""):
        error_block = (
            f"<div class='p-3 bg-red-900/40 border border-red-800 text-red-200 text-xs rounded-xl mb-4'>{escape(error)}</div>"
            if error else ""
        )
        return (
            "<!DOCTYPE html><html lang='pt-BR'><head><meta charset='UTF-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
            "<title>KOPI · Troque sua senha</title>"
            "<script src='https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4'></script>"
            "</head><body class='bg-neutral-950 text-neutral-100 min-h-screen flex items-center justify-center p-6'>"
            "<div class='w-full max-w-md bg-neutral-900 border border-neutral-800 rounded-2xl p-8'>"
            "<h1 class='text-xl font-bold text-white mb-1'>Troque sua senha</h1>"
            "<p class='text-sm text-neutral-400 mb-6'>Por segurança, defina uma nova senha antes de continuar.</p>"
            f"{error_block}"
            "<form method='post' action='/change-password' class='space-y-4'>"
            f"<input type='hidden' name='csrf' value='{escape(csrf)}'>"
            "<div><label class='block text-xs font-medium text-neutral-300 mb-1.5'>Nova senha</label>"
            "<input type='password' name='new_password' required minlength='8' maxlength='256' class='w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-sm text-neutral-100 focus:outline-none focus:border-amber-400'></div>"
            "<div><label class='block text-xs font-medium text-neutral-300 mb-1.5'>Confirme a nova senha</label>"
            "<input type='password' name='confirm_password' required minlength='8' maxlength='256' class='w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-sm text-neutral-100 focus:outline-none focus:border-amber-400'></div>"
            "<button type='submit' class='w-full mt-2 bg-amber-400 hover:bg-amber-300 text-neutral-950 font-semibold py-3 rounded-xl text-sm cursor-pointer'>Salvar nova senha</button>"
            "</form></div></body></html>"
        )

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

    def _serve_html_file(self, start_response, filename, page_title):
        file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), filename)
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return self._response(start_response, content)
        return self._response(start_response, "<h1>Arquivo de documento não encontrado</h1>", status="404 Not Found")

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

    def _is_admin(self, user_id):
        if not user_id:
            return False
        row = self.auth.connection.execute(
            "SELECT account_type FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return bool(row and row[0] == "ADMINISTRATOR")

    def _api_admin_platform_health(self, start_response, user_id):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        rows = self.auth.connection.execute(
            "SELECT platform, status, last_checked_at, last_error FROM platform_health"
        ).fetchall()
        health = {
            row[0]: {
                "status": row[1],
                "last_checked_at": row[2],
                "last_error": row[3],
            }
            for row in rows
        }
        return self._json_response(start_response, {"platforms": health})

    def _api_admin_technical_events(self, start_response, user_id):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        
        query = """
            SELECT 
                'Plataforma: ' || platform AS platform,
                event_type,
                message,
                occurred_at
            FROM technical_events
            
            UNION ALL
            
            SELECT 
                'Sistema/Auditoria' AS platform,
                action AS event_type,
                result || ' | ' || metadata_json AS message,
                occurred_at
            FROM audit_events
            
            UNION ALL
            
            SELECT 
                'Automação WhatsApp (User ' || user_id || ')' AS platform,
                event_type,
                payload_json AS message,
                created_at AS occurred_at
            FROM whatsapp_audit_logs
            
            ORDER BY occurred_at DESC
            LIMIT 300
        """
        
        rows = self.auth.connection.execute(query).fetchall()
        events = [
            {"platform": row[0], "event_type": row[1], "message": row[2], "occurred_at": row[3]}
            for row in rows
        ]
        return self._json_response(start_response, {"events": events})

    def _api_admin_get_clients(self, environ, start_response, user_id, cookies):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        rows = self.auth.connection.execute(
            """SELECT u.id, p.full_name, u.email, p.account_type, p.payment_status,
                      p.access_valid_from, p.access_valid_until, p.must_change_password, p.status
               FROM users u
               JOIN user_profiles p ON u.id = p.user_id
               ORDER BY u.id DESC"""
        ).fetchall()
        clients = [
            {
                "id": r[0],
                "full_name": r[1],
                "email": r[2],
                "account_type": r[3],
                "payment_status": r[4],
                "access_valid_from": r[5],
                "access_valid_until": r[6],
                "must_change_password": bool(r[7]),
                "status": r[8],
            }
            for r in rows
        ]
        
        # Calcular Receita e Custos
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        rev_row = self.auth.connection.execute(
            "SELECT COALESCE(SUM(amount_brl), 0) FROM client_payments WHERE period_reference = ?", (current_month,)
        ).fetchone()
        cost_row = self.auth.connection.execute(
            "SELECT COALESCE(SUM(amount_brl), 0) FROM operational_costs WHERE reference_month = ?", (current_month,)
        ).fetchone()
        
        costs_rows = self.auth.connection.execute(
            "SELECT category, description, amount_brl, created_at FROM operational_costs WHERE reference_month = ? ORDER BY id DESC",
            (current_month,)
        ).fetchall()
        
        costs_list = [
            {"category": c[0], "description": c[1], "amount_brl": c[2], "created_at": c[3]}
            for c in costs_rows
        ]

        gross_revenue = rev_row[0]
        total_costs = cost_row[0]
        net_profit = gross_revenue - total_costs

        return self._json_response(start_response, {
            "clients": clients,
            "financials": {
                "current_month": current_month,
                "gross_revenue": gross_revenue,
                "total_costs": total_costs,
                "net_profit": net_profit,
                "costs_list": costs_list,
            }
        })

    def _api_admin_create_client(self, environ, start_response, user_id, cookies):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")

        try:
            enc_key = bytes.fromhex(os.getenv("BOT_CPF_ENCRYPTION_KEY", "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"))
            hash_key = bytes.fromhex(os.getenv("BOT_CPF_HASH_KEY", "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789"))
            protector = CpfProtector(enc_key, hash_key)
            service = AdminRegistrationService(self.auth, protector)

            new_client_id = service.register(
                actor_user_id=user_id,
                full_name=form.get("full_name", ""),
                cpf=form.get("cpf", ""),
                email=form.get("email", ""),
                password="KOPI2026@",
                account_type="CLIENT",
                access_valid_from=form.get("access_valid_from", ""),
                access_valid_until=form.get("access_valid_until", ""),
                birth_date=form.get("birth_date") or None,
                payment_status=form.get("payment_status", "inativo"),
            )
            return self._json_response(start_response, {"success": True, "user_id": new_client_id})
        except Exception as err:
            return self._json_response(start_response, {"error": str(err)}, "422 Unprocessable Entity")

    def _api_admin_update_client(self, environ, start_response, user_id, cookies):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")

        target_id = form.get("user_id", "")
        access_valid_until = form.get("access_valid_until", "").strip()
        status = form.get("status", "").strip().upper()
        if not target_id.isdigit():
            return self._json_response(start_response, {"error": "Cliente inválido."}, "422 Unprocessable Entity")
        if status not in {"ACTIVE", "SUSPENDED"}:
            return self._json_response(start_response, {"error": "Status de cadastro inválido."}, "422 Unprocessable Entity")
        if not access_valid_until:
            return self._json_response(start_response, {"error": "Informe a nova data de vencimento."}, "422 Unprocessable Entity")

        now = datetime.now(timezone.utc).isoformat()
        cursor = self.auth.connection.execute(
            "UPDATE user_profiles SET access_valid_until = ?, status = ?, updated_at = ? WHERE user_id = ?",
            (access_valid_until, status, now, int(target_id)),
        )
        if cursor.rowcount == 0:
            return self._json_response(start_response, {"error": "Cliente não encontrado."}, "404 Not Found")
        self.auth.connection.execute(
            "INSERT INTO audit_events(actor_user_id, subject_user_id, action, result, occurred_at, metadata_json) "
            "VALUES (?, ?, 'CLIENT_UPDATED', 'SUCCESS', ?, ?)",
            (user_id, int(target_id), now, json.dumps({"access_valid_until": access_valid_until, "status": status})),
        )
        self.auth.connection.commit()
        return self._json_response(start_response, {"success": True})

    def _api_admin_add_cost(self, environ, start_response, user_id, cookies):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")

        try:
            category = form.get("category", "")
            description = form.get("description", "")
            amount = float(form.get("amount_brl", 0))
            ref_month = form.get("reference_month") or datetime.now(timezone.utc).strftime("%Y-%m")
            now = datetime.now(timezone.utc).isoformat()

            self.auth.connection.execute(
                "INSERT INTO operational_costs(category, description, amount_brl, reference_month, created_at) VALUES (?, ?, ?, ?, ?)",
                (category, description, amount, ref_month, now)
            )
            self.auth.connection.commit()
            return self._json_response(start_response, {"success": True})
        except Exception as err:
            return self._json_response(start_response, {"error": str(err)}, "422 Unprocessable Entity")

    def _api_admin_add_payment(self, environ, start_response, user_id, cookies):
        if not self._is_admin(user_id):
            return self._json_response(start_response, {"error": "Acesso não autorizado."}, "403 Forbidden")
        form = self._form(environ)
        if not self.auth.get_session_user(cookies.get("session", ""), form.get("csrf")):
            return self._json_response(start_response, {"error": "CSRF inválido."}, "403 Forbidden")

        try:
            target_user_id = int(form.get("user_id"))
            amount = float(form.get("amount_brl", 0))
            ref_month = form.get("period_reference") or datetime.now(timezone.utc).strftime("%Y-%m")
            now = datetime.now(timezone.utc).isoformat()

            self.auth.connection.execute(
                "INSERT INTO client_payments(user_id, amount_brl, payment_date, period_reference, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (target_user_id, amount, now, ref_month, "Pagamento Manual / Renovação", now)
            )
            # Atualizar status de pagamento para ACTIVE
            self.auth.connection.execute(
                "UPDATE user_profiles SET payment_status = 'ACTIVE', updated_at = ? WHERE user_id = ?",
                (now, target_user_id)
            )
            self.auth.connection.commit()
            return self._json_response(start_response, {"success": True})
        except Exception as err:
            return self._json_response(start_response, {"error": str(err)}, "422 Unprocessable Entity")

    def _dashboard(self, csrf, user_id=None):
        if self._is_admin(user_id):
            file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "tela Administrativo.html")
        else:
            file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "index_user.html")

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            full_name = "Usuário"
            email = ""
            payment_status = "Inativo"
            access_valid_until = ""
            affiliate_code = ""
            offers_count = 0

            if user_id:
                profile = self.auth.connection.execute(
                    "SELECT full_name, email_normalized, payment_status, access_valid_until FROM user_profiles WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                if profile:
                    full_name = profile[0]
                    email = profile[1]
                    payment_status = "Ativo" if profile[2] == "ACTIVE" else "Inativo"
                    access_valid_until = profile[3] or ""
                affiliate_code = self.auth.get_affiliate_code(user_id) or ""
                try:
                    row = self.auth.connection.execute(
                        "SELECT COUNT(*) FROM price_captures WHERE user_id = ?",
                        (str(user_id),),
                    ).fetchone()
                    if row:
                        offers_count = row[0]
                except Exception:
                    offers_count = 0

            content = content.replace("{{CSRF_TOKEN}}", escape(csrf))
            content = content.replace("{{USER_NAME}}", escape(full_name))
            content = content.replace("{{USER_EMAIL}}", escape(email))
            content = content.replace("{{AFFILIATE_CODE}}", escape(affiliate_code))
            content = content.replace("{{PAYMENT_STATUS}}", escape(payment_status))
            content = content.replace("{{ACCESS_VALID_UNTIL}}", escape(access_valid_until))
            content = content.replace("{{OFFERS_COUNT}}", str(offers_count))
            return content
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
