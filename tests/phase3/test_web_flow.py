import io
import unittest
from http.cookies import SimpleCookie
from urllib.parse import urlencode

from bot_ofertas.identity import AuthStore
from bot_ofertas.web import WebApp


class WebFlowTests(unittest.TestCase):
    def test_authenticated_post_accepts_session_csrf(self):
        auth = AuthStore()
        user_id = auth.create_user("legacy@example.com", "senha-segura-123")
        token, csrf = auth.create_session(user_id)
        app = WebApp(auth)
        cookie_header = f"session={token}; csrf={csrf}"
        captured = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = headers

        body = urlencode({"csrf": csrf, "affiliate_code": "teste"}).encode()
        result = app({
            "PATH_INFO": "/affiliate", "REQUEST_METHOD": "POST", "HTTP_COOKIE": cookie_header,
            "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
        }, start_response)

        self.assertEqual(captured["status"], "302 Found")
        self.assertEqual(b"".join(result), b"")


if __name__ == "__main__":
    unittest.main()
