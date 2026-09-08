import unittest

from bot_ofertas.identity import AdminRegistrationService, AuthStore, CpfProtector


class TenantTests(unittest.TestCase):
    def test_registration_creates_tenant_and_membership(self):
        auth = AuthStore()
        registration = AdminRegistrationService(auth, CpfProtector(b"e" * 32, b"h" * 32))
        user_id = registration.create_first_administrator(
            "Administrador", "529.982.247-25", "admin@example.com", "senha-segura-123",
            "2026-09-04", "2027-09-04",
        )
        row = auth.connection.execute(
            """SELECT tenants.name, tenant_memberships.role
            FROM tenant_memberships JOIN tenants ON tenants.id = tenant_memberships.tenant_id
            WHERE tenant_memberships.user_id = ?""",
            (user_id,),
        ).fetchone()
        self.assertEqual(row, ("Administrador", "OWNER"))

    def test_users_created_directly_get_separate_tenants(self):
        auth = AuthStore()
        first = auth.create_user("one@example.com", "senha-segura-123")
        second = auth.create_user("two@example.com", "senha-segura-123")
        rows = auth.connection.execute(
            "SELECT tenant_id, user_id FROM tenant_memberships WHERE user_id IN (?, ?) ORDER BY user_id",
            (first, second),
        ).fetchall()
        self.assertEqual([row[1] for row in rows], [first, second])
        self.assertNotEqual(rows[0][0], rows[1][0])


if __name__ == "__main__":
    unittest.main()
