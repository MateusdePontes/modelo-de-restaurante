import sqlite3
import sys

email = sys.argv[1].strip().lower()

with sqlite3.connect("raiz.db") as conn:
    cur = conn.execute("UPDATE clientes SET admin = 1 WHERE email = ?", (email,))

print("Conta de administrador definida." if cur.rowcount else "E-mail não encontrado.")
