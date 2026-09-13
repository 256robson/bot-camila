import json
import unittest
from unittest.mock import patch

from bot_ofertas.whatsapp import EvolutionClient


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class EvolutionClientTests(unittest.TestCase):
    def setUp(self):
        self.client = EvolutionClient("http://localhost:8080/", "test-key")

    @patch("bot_ofertas.whatsapp.evolution.urlopen")
    def test_send_text_uses_v2_text_message_contract(self, urlopen):
        urlopen.return_value = _Response({"key": {"id": "message-1"}})

        self.client.send_text("kopi-user-1", "120363000@g.us", "Oferta pronta")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://localhost:8080/message/sendText/kopi-user-1")
        self.assertEqual(request.get_header("Apikey"), "test-key")
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {"number": "120363000@g.us", "textMessage": {"text": "Oferta pronta"}},
        )

    @patch("bot_ofertas.whatsapp.evolution.urlopen")
    def test_find_groups_posts_and_only_returns_group_jids(self, urlopen):
        urlopen.return_value = _Response([
            {"remoteJid": "120363000@g.us", "subject": "Ofertas"},
            {"remoteJid": "5511999999999@s.whatsapp.net", "subject": "Contato"},
        ])

        groups = self.client.find_groups("kopi-user-1")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://localhost:8080/chat/findChats/kopi-user-1")
        self.assertEqual(json.loads(request.data.decode("utf-8")), {})
        self.assertEqual(groups, [{"remoteJid": "120363000@g.us", "subject": "Ofertas"}])


if __name__ == "__main__":
    unittest.main()
