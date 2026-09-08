import sqlite3
import os

db_path = os.getenv("BOT_DATABASE", "bot_ofertas.local.sqlite3")

def clean_database():
    if not os.path.exists(db_path):
        print(f"Banco de dados {db_path} não encontrado.")
        return

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Obter todos os usuários exceto o admin (vamos assumir que admin é o e-mail 'flores@...' ou o primeiro criado)
        print("Apagando links analisados e ofertas geradas...")
        cursor.execute("DELETE FROM products")
        cursor.execute("DELETE FROM price_captures")
        
        # Não precisamos apagar os usuários porque só tem o admin na base
        conn.commit()
        print("Limpeza concluída com sucesso!")

if __name__ == "__main__":
    clean_database()
