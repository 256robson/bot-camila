import unittest

from bot_ofertas.identity import AuthStore, hash_password, verify_password


class Phase3SecurityTests(unittest.TestCase):
    def test_password_is_salted_and_not_stored_as_plaintext(self):
        salt, digest = hash_password("senha-forte")
        self.assertNotEqual(digest, "senha-forte")
        self.assertTrue(verify_password("senha-forte", salt, digest))
        self.assertFalse(verify_password("errada", salt, digest))

    def test_sessions_are_opaque_and_csrf_is_required(self):
        auth = AuthStore()
        user_id = auth.create_user("a@example.com", "senha-forte", "ROBSON")
        token, csrf = auth.create_session(user_id)
        self.assertNotEqual(token, str(user_id))
        self.assertEqual(auth.get_session_user(token), user_id)
        self.assertIsNone(auth.get_session_user(token, "invalid"))
        self.assertEqual(auth.get_session_user(token, csrf), user_id)
        rotated = auth.rotate_csrf(token)
        self.assertNotEqual(rotated, csrf)
        self.assertEqual(auth.get_session_user(token, rotated), user_id)
        self.assertIsNone(auth.get_session_user(token, csrf))

    def test_affiliate_secret_is_scoped_to_user(self):
        auth = AuthStore()
        first = auth.create_user("a@example.com", "senha-forte", "A")
        second = auth.create_user("b@example.com", "senha-forte", "B")
        self.assertEqual(auth.get_affiliate_code(first), "A")
        self.assertEqual(auth.get_affiliate_code(second), "B")


if __name__ == "__main__":
    unittest.main()
