import re
import sqlite3
import time
from datetime import date, datetime, timedelta
from decimal import Decimal

from flask import abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

PROXIMO = {"aceito": "retirado", "retirado": "a_caminho", "a_caminho": "entregue"}
ROTULOS = {
    "pronto": "Pronto",
    "aceito": "Aceito",
    "retirado": "Retirado",
    "a_caminho": "A caminho",
    "entregue": "Entregue",
}
BOTOES = {
    "pronto": "Aceitar pedido",
    "aceito": "Marcar retirado",
    "retirado": "Saí para entrega",
    "a_caminho": "Marcar entregue",
}
CELULAR_RE = re.compile(r"^[0-9]{10,11}$")
KM_RE = re.compile(r"^[0-9]{1,2}([.,][0-9])?$")
VALOR_RE = re.compile(r"^[0-9]{1,3}([.,][0-9]{1,2})?$")
DUMMY_HASH = generate_password_hash("senha-falsa-para-igualar-o-tempo")
PICOS = [(12, 14), (19, 22)]
BONUS_PICO_CENTAVOS = 200
CONTATO_COZINHA = ""
CONTATO_GERENCIA = ""


def reais(centavos):
    return "{:.2f}".format(centavos / 100).replace(".", ",")


def km(metros):
    return "{:.1f}".format(metros / 1000).replace(".", ",")


def so_digitos(texto):
    return re.sub(r"[ ()\-]", "", texto.strip())


def numero(texto, padrao, minimo, maximo):
    texto = texto.strip()
    if not padrao.match(texto):
        return None
    valor = Decimal(texto.replace(",", "."))
    return valor if minimo <= valor <= maximo else None


def em_pico(momento):
    hora = datetime.fromtimestamp(momento).hour
    return any(inicio <= hora < fim for inicio, fim in PICOS)


def telefone(numero_bruto):
    digitos = so_digitos(numero_bruto)
    return "+55" + digitos if CELULAR_RE.match(digitos) else None


def somar_ganhos(conn, eid, desde):
    total, bonus, qtd = conn.execute(
        "SELECT COALESCE(SUM(valor_centavos + bonus_centavos), 0), "
        "COALESCE(SUM(bonus_centavos), 0), COUNT(*) FROM pedidos "
        "WHERE entregador_id = ? AND status = 'entregue' AND atualizado_em >= ?",
        (eid, desde),
    ).fetchone()
    return {"total": total, "bonus": bonus, "qtd": qtd}


REGRA_BONUS = "Bônus de R$ %s por entrega feita %s." % (
    reais(BONUS_PICO_CENTAVOS),
    " e ".join("das %dh às %dh" % faixa for faixa in PICOS),
)


def registrar(app, db, limited, admin_required):
    app.jinja_env.filters["reais"] = reais
    app.jinja_env.filters["km"] = km
    app.jinja_env.globals.update(ROTULOS=ROTULOS, BOTOES=BOTOES)

    with app.app_context():
        conn = db()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS entregadores ("
            "id INTEGER PRIMARY KEY, nome TEXT NOT NULL, celular TEXT NOT NULL UNIQUE, "
            "senha_hash TEXT NOT NULL, criado_em INTEGER NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS pedidos ("
            "id INTEGER PRIMARY KEY, bairro TEXT NOT NULL, endereco TEXT NOT NULL, "
            "distancia_m INTEGER NOT NULL, valor_centavos INTEGER NOT NULL, "
            "status TEXT NOT NULL DEFAULT 'pronto', entregador_id INTEGER REFERENCES entregadores(id), "
            "criado_em INTEGER NOT NULL, atualizado_em INTEGER NOT NULL)"
        )
        colunas = [linha[1] for linha in conn.execute("PRAGMA table_info(pedidos)")]
        if "bonus_centavos" not in colunas:
            conn.execute("ALTER TABLE pedidos ADD COLUMN bonus_centavos INTEGER NOT NULL DEFAULT 0")
        conn.commit()

    def entregador_atual():
        if not session.get("eid"):
            return None
        return db().execute("SELECT id, nome FROM entregadores WHERE id = ?", (session["eid"],)).fetchone()

    @app.get("/entregador")
    def entregador():
        eu = entregador_atual()
        if not eu:
            return render_template("entregador.html", eu=None)
        conn = db()
        prontos = conn.execute(
            "SELECT id, bairro, distancia_m, valor_centavos, status FROM pedidos "
            "WHERE status = 'pronto' ORDER BY id"
        ).fetchall()
        meus = conn.execute(
            "SELECT id, bairro, endereco, distancia_m, valor_centavos, status FROM pedidos "
            "WHERE entregador_id = ? AND status != 'entregue' ORDER BY id",
            (eu["id"],),
        ).fetchall()
        hoje = date.today()
        dia = datetime.combine(hoje, datetime.min.time()).timestamp()
        semana = datetime.combine(hoje - timedelta(days=hoje.weekday()), datetime.min.time()).timestamp()
        return render_template(
            "entregador.html",
            eu=eu,
            prontos=prontos,
            meus=meus,
            ganhos_hoje=somar_ganhos(conn, eu["id"], dia),
            ganhos_semana=somar_ganhos(conn, eu["id"], semana),
            regra_bonus=REGRA_BONUS,
            cozinha=telefone(CONTATO_COZINHA),
            gerencia=telefone(CONTATO_GERENCIA),
        )

    @app.post("/entregador/entrar")
    def entregador_entrar():
        if limited(("entregador", request.remote_addr)):
            abort(429)
        celular = so_digitos(request.form.get("celular", ""))
        senha = request.form.get("senha", "")[:128]
        row = db().execute("SELECT id, senha_hash FROM entregadores WHERE celular = ?", (celular,)).fetchone()
        ok = check_password_hash(row["senha_hash"] if row else DUMMY_HASH, senha)
        if not (row and ok):
            flash("Celular ou senha incorretos.", "erro")
            return redirect(url_for("entregador"))
        session.clear()
        session["eid"] = row["id"]
        session.permanent = True
        return redirect(url_for("entregador"))

    @app.post("/entregador/sair")
    def entregador_sair():
        session.clear()
        return redirect(url_for("entregador"))

    @app.post("/entregador/pedido/<int:pid>")
    def entregador_status(pid):
        eu = entregador_atual()
        if not eu:
            abort(404)
        conn = db()
        pedido = conn.execute("SELECT status, entregador_id FROM pedidos WHERE id = ?", (pid,)).fetchone()
        if not pedido:
            abort(404)
        de = request.form.get("de", "")
        agora = int(time.time())
        cur = None
        if de == "pronto" and pedido["status"] == "pronto":
            cur = conn.execute(
                "UPDATE pedidos SET status = 'aceito', entregador_id = ?, atualizado_em = ? "
                "WHERE id = ? AND status = 'pronto'",
                (eu["id"], agora, pid),
            )
        elif de in PROXIMO and de == pedido["status"] and pedido["entregador_id"] == eu["id"]:
            novo = PROXIMO[de]
            bonus = BONUS_PICO_CENTAVOS if novo == "entregue" and em_pico(agora) else 0
            cur = conn.execute(
                "UPDATE pedidos SET status = ?, bonus_centavos = ?, atualizado_em = ? "
                "WHERE id = ? AND entregador_id = ? AND status = ?",
                (novo, bonus, agora, pid, eu["id"], de),
            )
        conn.commit()
        if not (cur and cur.rowcount):
            flash("Não foi possível atualizar esse pedido. Atualize a página e tente de novo.", "erro")
        return redirect(url_for("entregador"))

    @app.post("/entregador/senha")
    def entregador_senha():
        eu = entregador_atual()
        if not eu:
            abort(404)
        if limited(("senha", request.remote_addr)):
            abort(429)
        atual = request.form.get("atual", "")[:128]
        nova = request.form.get("nova", "")
        repetir = request.form.get("repetir", "")
        row = db().execute("SELECT senha_hash FROM entregadores WHERE id = ?", (eu["id"],)).fetchone()
        if not check_password_hash(row["senha_hash"], atual):
            flash("A senha atual está incorreta.", "erro")
        elif not 10 <= len(nova) <= 128 or nova != repetir:
            flash("A nova senha deve ter de 10 a 128 caracteres e ser igual nos dois campos.", "erro")
        elif check_password_hash(row["senha_hash"], nova):
            flash("Escolha uma senha diferente da atual.", "erro")
        else:
            db().execute(
                "UPDATE entregadores SET senha_hash = ? WHERE id = ?",
                (generate_password_hash(nova), eu["id"]),
            )
            db().commit()
            session.clear()
            session["eid"] = eu["id"]
            session.permanent = True
            flash("Senha alterada.", "ok")
        return redirect(url_for("entregador"))

    @app.get("/admin/entregas")
    @admin_required
    def admin_entregas():
        linhas = db().execute(
            "SELECT p.id, p.bairro, p.status, e.nome FROM pedidos p "
            "LEFT JOIN entregadores e ON e.id = p.entregador_id ORDER BY p.id DESC LIMIT 10"
        ).fetchall()
        return render_template("admin_entregas.html", pedidos=linhas)

    @app.post("/admin/entregador")
    @admin_required
    def admin_novo_entregador():
        nome = request.form.get("nome", "").strip()
        celular = so_digitos(request.form.get("celular", ""))
        senha = request.form.get("senha", "")
        if not (2 <= len(nome) <= 80 and CELULAR_RE.match(celular) and 10 <= len(senha) <= 128):
            flash("Confira o nome, o celular com DDD (10 ou 11 números) e a senha (mínimo 10 caracteres).", "erro")
            return redirect(url_for("admin_entregas"))
        try:
            db().execute(
                "INSERT INTO entregadores (nome, celular, senha_hash, criado_em) VALUES (?, ?, ?, ?)",
                (nome, celular, generate_password_hash(senha), int(time.time())),
            )
            db().commit()
        except sqlite3.IntegrityError:
            flash("Esse celular já está cadastrado.", "erro")
            return redirect(url_for("admin_entregas"))
        flash("Entregador %s cadastrado." % nome, "ok")
        return redirect(url_for("admin_entregas"))

    @app.post("/admin/pedido")
    @admin_required
    def admin_novo_pedido():
        bairro = request.form.get("bairro", "").strip()
        endereco = request.form.get("endereco", "").strip()
        distancia = numero(request.form.get("km", ""), KM_RE, Decimal("0.1"), Decimal("50"))
        valor = numero(request.form.get("valor", ""), VALOR_RE, Decimal("0.01"), Decimal("500"))
        if not (2 <= len(bairro) <= 60 and 5 <= len(endereco) <= 120 and distancia and valor):
            flash("Confira bairro, endereço, distância (0,1 a 50 km) e valor da corrida (até R$ 500).", "erro")
            return redirect(url_for("admin_entregas"))
        agora = int(time.time())
        db().execute(
            "INSERT INTO pedidos (bairro, endereco, distancia_m, valor_centavos, criado_em, atualizado_em) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (bairro, endereco, int(distancia * 1000), int(valor * 100), agora, agora),
        )
        db().commit()
        flash("Pedido pronto lançado para os entregadores.", "ok")
        return redirect(url_for("admin_entregas"))
