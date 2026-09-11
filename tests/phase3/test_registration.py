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

    def test_registration_fields_and_optional_birth_date(self):
        admin_id = self.registration.create_first_administrator(
            "Administrador Silva", "529.982.247-25", "admin.silva@example.com", "senha-segura-123",
            "2026-09-04", "2027-09-04", birth_date="1985-12-10", payment_status="ativo"
        )
        row = self.auth.connection.execute(
            "SELECT full_name, email_normalized, birth_date, payment_status FROM user_profiles WHERE user_id = ?",
            (admin_id,),
        ).fetchone()
        self.assertEqual(row[0], "Administrador Silva")
        self.assertEqual(row[1], "admin.silva@example.com")
        self.assertEqual(row[2], "1985-12-10")
        self.assertEqual(row[3], "ACTIVE")
        self.assertTrue(self.registration.is_payment_active(admin_id))

        # Missing full name rejected
        with self.assertRaises(RegistrationError):
            self.registration.register(
                admin_id, "", "111.444.777-35", "client2@example.com", "senha-cliente-123",
                "CLIENT", "2026-09-04", "2027-09-04"
            )

        # Invalid birth date rejected
        with self.assertRaises(RegistrationError):
            self.registration.register(
                admin_id, "Novo Cliente", "111.444.777-35", "client2@example.com", "senha-cliente-123",
                "CLIENT", "2026-09-04", "2027-09-04", birth_date="invalid-date"
            )

    def test_payment_status_selection_and_admin_update(self):
        admin_id = self.registration.create_first_administrator(
            "Admin", "529.982.247-25", "admin.pay@example.com", "senha-segura-123",
            "2026-09-04", "2027-09-04",
        )
        client_id = self.registration.register(
            admin_id, "Cliente Pagamento", "111.444.777-35", "client.pay@example.com", "senha-cliente-123",
            "CLIENT", "2026-09-04", "2027-09-04", payment_status="inativo"
        )
        self.assertFalse(self.registration.is_payment_active(client_id))

        # Admin updates payment status to active
        updated = self.registration.update_payment_status(admin_id, client_id, "ativo")
        self.assertEqual(updated, "ACTIVE")
        self.assertTrue(self.registration.is_payment_active(client_id))

        # Non-admin cannot update payment status
        with self.assertRaises(RegistrationError):
            self.registration.update_payment_status(client_id, admin_id, "inativo")


if __name__ == "__main__":
    unittest.main()