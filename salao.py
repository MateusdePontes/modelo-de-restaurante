import time

from flask import abort, flash, redirect, render_template, request, url_for

ESTADOS = {"livre": "Livre", "reservada": "Reservada", "ocupada": "Ocupada", "conta_pedida": "Conta pedida"}
MESAS = [(2, 10), (4, 12), (6, 5), (10, 1)]


def registrar_salao(app, db, admin_required):
    app.jinja_env.globals["ESTADOS"] = ESTADOS

    with app.app_context():
        conn = db()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS salao ("
            "numero INTEGER PRIMARY KEY, lugares INTEGER NOT NULL, estado TEXT NOT NULL DEFAULT 'livre')"
        )
        if not conn.execute("SELECT 1 FROM salao").fetchone():
            lugares = [l for l, qtd in MESAS for _ in range(qtd)]
            conn.executemany("INSERT INTO salao (numero, lugares) VALUES (?, ?)", list(enumerate(lugares, start=1)))
        conn.commit()

    @app.get("/admin/salao")
    @admin_required
    def admin_salao():
        conn = db()
        mesas = conn.execute("SELECT numero, lugares, estado FROM salao ORDER BY numero").fetchall()
        contagem = {chave: sum(1 for m in mesas if m["estado"] == chave) for chave in ESTADOS}
        agora = time.time()
        proximas = conn.execute(
            "SELECT r.inicio, r.pessoas, r.mesa_lugares, k.nome FROM reservas r "
            "JOIN clientes k ON k.id = r.cliente_id WHERE r.status = 'ativa' AND r.inicio BETWEEN ? AND ? "
            "ORDER BY r.inicio",
            (agora - 900, agora + 3 * 3600),
        ).fetchall()
        return render_template("admin_salao.html", mesas=mesas, contagem=contagem, proximas=proximas)

    @app.post("/admin/salao/<int:numero>")
    @admin_required
    def admin_salao_mesa(numero):
        estado = request.form.get("estado", "")
        if estado not in ESTADOS:
            flash("Estado inválido.", "erro")
            return redirect(url_for("admin_salao"))
        conn = db()
        cur = conn.execute("UPDATE salao SET estado = ? WHERE numero = ?", (estado, numero))
        if not cur.rowcount:
            abort(404)
        conn.commit()
        return redirect(url_for("admin_salao"))
