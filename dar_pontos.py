import sqlite3
import sys

email = sys.argv[1].strip().lower()
pontos = int(sys.argv[2])

with sqlite3.connect("raiz.db") as conn:
    cur = conn.execute("UPDATE clientes SET pontos = ? WHERE email = ?", (pontos, email))

print("Pontos atualizados." if cur.rowcount else "E-mail não encontrado.")
