import io
import unittest
from http.cookies import SimpleCookie
from urllib.parse import urlencode

from bot_ofertas.identity import AuthStore
from bot_ofertas.web import WebApp


class BrowserFlowTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthStore()
        self.user_id = self.auth.create_user("admin@example.com", "senha-segura-123")
        self.app = WebApp(self.auth)
        self.cookies = {}

    def request(self, path, method="GET", form=None):
        body = urlencode(form or {}).encode()
        captured = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = headers

        response = self.app({
            "PATH_INFO": path, "REQUEST_METHOD": method,
            "HTTP_COOKIE": "; ".join(f"{key}={value}" for key, value in self.cookies.items()),
            "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
        }, start_response)
        for key, value in captured["headers"]:
            if key.lower() == "set-cookie":
                cookie = SimpleCookie()
                cookie.load(value)
                for morsel in cookie.values():
                    self.cookies[morsel.key] = morsel.value
        return captured["status"], b"".join(response), captured["headers"]

    def test_login_redirect_panel_then_authenticated_post(self):
        status, body, _ = self.request("/login")
        login_csrf = self.cookies["login_csrf"]
        status, _, _ = self.request("/favicon.ico")
        self.assertEqual(status, "404 Not Found")
        self.assertEqual(self.cookies["login_csrf"], login_csrf)
        status, _, _ = self.request("/login", "POST", {
            "csrf": login_csrf, "email": "admin@example.com", "password": "senha-segura-123",
        })
        self.assertEqual(status, "302 Found")
        status, body, _ = self.request("/")
        self.assertEqual(status, "200 OK")
        self.assertIn("name='csrf' value='", body.decode())
        status, _, _ = self.request("/affiliate", "POST", {"csrf": self.cookies["csrf"], "affiliate_code": "teste"})
        self.assertEqual(status, "302 Found")

    def test_login_reissues_new_csrf_when_token_is_stale(self):
        status, _, _ = self.request("/login")
        stale = self.cookies["login_csrf"]

        status, body, headers = self.request("/login", "POST", {
            "csrf": "stale-token",
            "email": "admin@example.com",
            "password": "senha-segura-123",
        })

        self.assertEqual(status, "403 Forbidden")
        rendered = body.decode()
        self.assertIn("CSRF", rendered)
        self.assertIn("name='csrf' value='", rendered)
        self.assertNotEqual(self.cookies["login_csrf"], stale)
        self.assertTrue(any(header.lower() == "set-cookie" and "login_csrf=" in value for header, value in headers if header.lower() == "set-cookie"))

    def test_serves_terms_and_privacy_routes(self):
        status, body, _ = self.request("/termos")
        self.assertEqual(status, "200 OK")
        self.assertIn("Termos de Uso", body.decode("utf-8"))

        status, body, _ = self.request("/privacidade")
        self.assertEqual(status, "200 OK")
        self.assertIn("Política de Privacidade", body.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
