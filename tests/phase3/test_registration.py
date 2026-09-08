import unittest

from bot_ofertas.identity import AdminRegistrationService, AuthStore, CpfProtector, RegistrationError


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthStore()
        self.protector = CpfProtector(b"e" * 32, b"h" * 32)
        self.registration = AdminRegistrationService(self.auth, self.protector)

    def test_bootstrap_creates_admin_atomically_with_encrypted_cpf(self):
        admin_id = self.registration.create_first_administrator(
            "Administrador Principal", "529.982.247-25", "admin@example.com", "senha-segura-123",
            "2026-09-04", "2027-09-04",
        )
        row = self.auth.connection.execute(
            "SELECT full_name, cpf_encrypted, cpf_hash, account_type FROM user_profiles WHERE user_id = ?",
            (admin_id,),
        ).fetchone()
        self.assertEqual(row[0], "Administrador Principal")
        self.assertNotEqual(row[1], b"52998224725")
        self.assertEqual(self.protector.decrypt(row[1]), "52998224725")
        self.assertEqual(row[3], "ADMINISTRATOR")
        self.assertEqual(self.auth.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 1)

    def test_only_active_admin_can_register_client_and_cpf_is_global(self):
        admin_id = self.registration.create_first_administrator(
            "Administrador", "529.982.247-25", "admin@example.com", "senha-segura-123",
            "2026-09-04", "2027-09-04",
        )
        client_id = self.registration.register(
            admin_id, "Cliente", "111.444.777-35", "client@example.com", "senha-cliente-123",
            "CLIENT", "2026-09-04", "2027-09-04",
        )
        self.assertIsNotNone(client_id)
        with self.assertRaises(RegistrationError):
            self.registration.register(
                admin_id, "Outra Pessoa", "52998224725", "other@example.com", "senha-outra-123",
                "CLIENT", "2026-09-04", "2027-09-04",
            )

    def test_invalid_profile_or_period_is_rejected_without_partial_user(self):
        with self.assertRaises(RegistrationError):
            self.registration.create_first_administrator(
                "Admin", "52998224725", "admin@example.com", "senha-segura-123",
                "2027-09-04", "2026-09-04",
            )
        self.assertEqual(self.auth.connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()