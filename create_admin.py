import getpass
import os

from bot_ofertas.identity import AdminRegistrationService, AuthStore, CpfProtector


def main():
    encryption_key = bytes.fromhex(os.environ["BOT_CPF_ENCRYPTION_KEY"])
    hash_key = bytes.fromhex(os.environ["BOT_CPF_HASH_KEY"])
    auth = AuthStore(os.getenv("BOT_DATABASE", "bot_ofertas.local.sqlite3"))
    service = AdminRegistrationService(auth, CpfProtector(encryption_key, hash_key))
    print("A senha fica invisível por segurança. Digite normalmente e pressione Enter.")
    password = getpass.getpass("Senha (mínimo 12 caracteres): ")
    confirmation = getpass.getpass("Confirme a senha: ")
    if password != confirmation:
        raise SystemExit("As senhas não conferem.")
    admin_id = service.create_first_administrator(
        input("Nome completo: ").strip(),
        input("CPF: ").strip(),
        input("E-mail: ").strip(),
        password,
        input("Acesso desde (AAAA-MM-DD): ").strip(),
        input("Acesso até (AAAA-MM-DD): ").strip(),
        birth_date=input("Data de nascimento (opcional, AAAA-MM-DD): ").strip() or None,
        payment_status="ativo",
    )
    print(f"Administrador criado com id {admin_id}.")


if __name__ == "__main__":
    main()
