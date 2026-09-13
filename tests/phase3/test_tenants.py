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

    def test_admin_registering_multiple_clients_creates_separate_isolated_tenants(self):
        auth = AuthStore()
        registration = AdminRegistrationService(auth, CpfProtector(b"e" * 32, b"h" * 32))
        admin_id = registration.create_first_administrator(
            "Admin Geral", "529.982.247-25", "admin@kopi.com", "senha-admin-123",
            "2026-09-04", "2027-09-04",
        )
        client_a_id = registration.register(
            admin_id, "Cliente Alpha", "111.444.777-35", "alpha@cliente.com", "senha-alpha-123",
            "CLIENT", "2026-09-04", "2027-09-04",
        )
        client_b_id = registration.register(
            admin_id, "Cliente Beta", "222.555.888-46", "beta@cliente.com", "senha-beta-123",
            "CLIENT", "2026-09-04", "2027-09-04",
        )

        # Cada um deve ter seu próprio tenant isolado
        memberships = auth.connection.execute(
            "SELECT user_id, tenant_id, role FROM tenant_memberships WHERE user_id IN (?, ?, ?) ORDER BY user_id",
            (admin_id, client_a_id, client_b_id),
        ).fetchall()

        tenant_ids = [m[1] for m in memberships]
        self.assertEqual(len(tenant_ids), 3)
        self.assertEqual(len(set(tenant_ids)), 3, "Nenhum usuário pode compartilhar o mesmo tenant_id.")

        # Verificar slugs dos tenants
        tenants = auth.connection.execute(
            "SELECT id, name, slug FROM tenants WHERE id IN (?, ?, ?) ORDER BY id",
            tuple(tenant_ids),
        ).fetchall()
        self.assertEqual(len(tenants), 3)
        slugs = [t[2] for t in tenants]
        self.assertEqual(len(set(slugs)), 3)

    def test_client_data_isolation_and_privacy(self):
        auth = AuthStore()
        registration = AdminRegistrationService(auth, CpfProtector(b"e" * 32, b"h" * 32))
        admin_id = registration.create_first_administrator(
            "Admin Geral", "529.982.247-25", "admin@kopi.com", "senha-admin-123",
            "2026-09-04", "2027-09-04",
        )
        client_a = registration.register(
            admin_id, "Alice Martins", "111.444.777-35", "alice@empresa.com", "senha-alice-123",
            "CLIENT", "2026-09-04", "2027-09-04",
        )
        client_b = registration.register(
            admin_id, "Bruno Costa", "222.555.888-46", "bruno@empresa.com", "senha-bruno-123",
            "CLIENT", "2026-09-04", "2027-09-04",
        )

        # Configurar códigos de afiliado independentes
        auth.set_affiliate_code(client_a, "alice-ml-tag")
        auth.set_affiliate_code(client_b, "bruno-ml-tag")

        self.assertEqual(auth.get_affiliate_code(client_a), "alice-ml-tag")
        self.assertEqual(auth.get_affiliate_code(client_b), "bruno-ml-tag")
        self.assertNotEqual(auth.get_affiliate_code(client_a), auth.get_affiliate_code(client_b))


if __name__ == "__main__":
    unittest.main()
