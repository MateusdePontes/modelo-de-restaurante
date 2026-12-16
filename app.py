import os
import re
import secrets
import sqlite3
import time
from collections import defaultdict
from decimal import Decimal
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from cardapio import cardapio
from entregas import registrar
from reservas import avisar, registrar_reservas
from salao import registrar_salao

PROD = os.environ.get("RAIZ_ENV") == "production"
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raiz.db")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or (None if PROD else secrets.token_hex(32)),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=PROD,
    PERMANENT_SESSION_LIFETIME=8 * 3600,
    MAX_CONTENT_LENGTH=16 * 1024,
)
if not app.config["SECRET_KEY"]:
    raise RuntimeError("Defina a variável SECRET_KEY em produção.")

TOP5 = [
    "Moqueca de peixe branco",
    "Feijoada da casa",
    "Pastel de angu com queijo",
    "Baião de dois com carne de sol",
    "Pudim de leite",
]
LEVELS = [
    ("Broto", 0, "Sobremesa no aniversário"),
    ("Raiz", 500, "5% de cashback, 10% de desconto em pratos selecionados e prioridade nas reservas"),
    ("Árvore", 2000, "10% de cashback, 20% de desconto em pratos selecionados e mesa garantida"),
]
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
VALOR_RE = re.compile(r"^[0-9]{1,5}([.,][0-9]{1,2})?$")
DUMMY_HASH = generate_password_hash("senha-falsa-para-igualar-o-tempo")
HITS = defaultdict(list)


def reais(centavos):
    return "{:.2f}".format(centavos / 100).replace(".", ",")


def quando_curto(momento):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(momento))


def level_index(points):
    return max(i for i, level in enumerate(LEVELS) if points >= level[1])


def limited(key, max_hits=5, window=300):
    now = time.time()
    HITS[key] = [t for t in HITS[key] if now - t < window]
    if len(HITS[key]) >= max_hits:
        return True
    HITS[key].append(now)
    return False


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS clientes ("
            "id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL UNIQUE, "
            "senha_hash TEXT NOT NULL, pontos INTEGER NOT NULL DEFAULT 0, criado_em INTEGER NOT NULL)"
        )
        colunas = [linha[1] for linha in conn.execute("PRAGMA table_info(clientes)")]
        if "admin" not in colunas:
            conn.execute("ALTER TABLE clientes ADD COLUMN admin INTEGER NOT NULL DEFAULT 0")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS compras ("
            "id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), "
            "valor_centavos INTEGER NOT NULL, pontos INTEGER NOT NULL, criado_em INTEGER NOT NULL)"
        )
        colunas = [linha[1] for linha in conn.execute("PRAGMA table_info(compras)")]
        if "estornada_em" not in colunas:
            conn.execute("ALTER TABLE compras ADD COLUMN estornada_em INTEGER NOT NULL DEFAULT 0")


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method == "POST":
        expected = session.get("csrf", "")
        sent = request.form.get("csrf", "")
        if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
            abort(400)


@app.after_request
def security_headers(resp):
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    )
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    if PROD:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return resp


def current_user():
    if not session.get("uid"):
        return None
    return db().execute(
        "SELECT id, nome, email, pontos, admin FROM clientes WHERE id = ?", (session["uid"],)
    ).fetchone()


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user or not user["admin"]:
            abort(404)
        return view(*args, **kwargs)

    return wrapper


def parse_valor(texto):
    texto = texto.strip()
    if not VALOR_RE.match(texto):
        return None
    valor = Decimal(texto.replace(",", "."))
    if Decimal("0.01") <= valor <= Decimal("10000"):
        return valor
    return None


@app.get("/")
def index():
    return render_template("index.html", menu=cardapio(), top5=TOP5)


@app.get("/fiel")
def fiel():
    user = current_user()
    idx = level_index(user["pontos"]) if user else None
    historico = []
    if user:
        linhas = db().execute(
            "SELECT valor_centavos, pontos, criado_em, estornada_em FROM compras "
            "WHERE cliente_id = ? ORDER BY id DESC LIMIT 50",
            (user["id"],),
        ).fetchall()
        historico = [
            {
                "quando": quando_curto(l["criado_em"]),
                "valor": reais(l["valor_centavos"]),
                "pontos": l["pontos"],
                "estornada": bool(l["estornada_em"]),
            }
            for l in linhas
        ]
    return render_template("fiel.html", user=user, levels=LEVELS, idx=idx, historico=historico)


@app.post("/fiel/cadastro")
def cadastro():
    if limited(("cadastro", request.remote_addr)):
        abort(429)
    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")
    erros = []
    if not 2 <= len(nome) <= 80:
        erros.append("Informe seu nome (2 a 80 caracteres).")
    if len(email) > 254 or not EMAIL_RE.match(email):
        erros.append("Informe um e-mail válido.")
    if not 10 <= len(senha) <= 128:
        erros.append("A senha deve ter de 10 a 128 caracteres.")
    if erros:
        for erro in erros:
            flash(erro, "erro")
        return redirect(url_for("fiel"))
    try:
        cur = db().execute(
            "INSERT INTO clientes (nome, email, senha_hash, criado_em) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), int(time.time())),
        )
        db().commit()
    except sqlite3.IntegrityError:
        flash("Não foi possível concluir o cadastro. Se você já tem conta, entre com seu e-mail.", "erro")
        return redirect(url_for("fiel"))
    session.clear()
    session["uid"] = cur.lastrowid
    session.permanent = True
    flash("Cadastro criado. Bem-vindo ao programa Fiel!", "ok")
    return redirect(url_for("fiel"))


@app.post("/fiel/entrar")
def entrar():
    if limited(("entrar", request.remote_addr)):
        abort(429)
    email = request.form.get("email", "").strip().lower()[:254]
    senha = request.form.get("senha", "")[:128]
    row = db().execute("SELECT id, senha_hash FROM clientes WHERE email = ?", (email,)).fetchone()
    ok = check_password_hash(row["senha_hash"] if row else DUMMY_HASH, senha)
    if not (row and ok):
        flash("E-mail ou senha incorretos.", "erro")
        return redirect(url_for("fiel"))
    session.clear()
    session["uid"] = row["id"]
    session.permanent = True
    return redirect(url_for("fiel"))


@app.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("index"))


@app.get("/ajuda")
def ajuda():
    return render_template("ajuda.html")


@app.get("/admin/pontos")
@admin_required
def admin_pontos():
    linhas = db().execute(
        "SELECT c.id, c.valor_centavos, c.pontos, c.criado_em, c.estornada_em, k.nome FROM compras c "
        "JOIN clientes k ON k.id = c.cliente_id ORDER BY c.id DESC LIMIT 10"
    ).fetchall()
    recentes = [
        {
            "id": linha["id"],
            "quando": time.strftime("%d/%m %H:%M", time.localtime(linha["criado_em"])),
            "nome": linha["nome"],
            "valor": reais(linha["valor_centavos"]),
            "pontos": linha["pontos"],
            "estornada": bool(linha["estornada_em"]),
        }
        for linha in linhas
    ]
    return render_template("admin_pontos.html", recentes=recentes)


@app.post("/admin/lancar")
@admin_required
def admin_lancar():
    email = request.form.get("email", "").strip().lower()[:254]
    valor = parse_valor(request.form.get("valor", "")[:20])
    cliente = db().execute(
        "SELECT id, nome, pontos FROM clientes WHERE email = ?", (email,)
    ).fetchone()
    if valor is None or not cliente:
        flash("Confira o e-mail do cliente e o valor da compra (de R$ 0,01 a R$ 10.000,00).", "erro")
        return redirect(url_for("admin_pontos"))
    ganhos = int(valor)
    conn = db()
    conn.execute("UPDATE clientes SET pontos = pontos + ? WHERE id = ?", (ganhos, cliente["id"]))
    conn.execute(
        "INSERT INTO compras (cliente_id, valor_centavos, pontos, criado_em) VALUES (?, ?, ?, ?)",
        (cliente["id"], int(valor * 100), ganhos, int(time.time())),
    )
    total = conn.execute("SELECT pontos FROM clientes WHERE id = ?", (cliente["id"],)).fetchone()["pontos"]
    antes, depois = level_index(total - ganhos), level_index(total)
    if depois > antes:
        avisar(
            conn,
            cliente["id"],
            "Parabéns! Você subiu para o nível %s do programa Fiel. Vantagens: %s." % (LEVELS[depois][0], LEVELS[depois][2]),
        )
    conn.commit()
    flash("%d pontos lançados para %s. Total: %d, nível %s." % (ganhos, cliente["nome"], total, LEVELS[depois][0]), "ok")
    return redirect(url_for("admin_pontos"))


@app.post("/admin/estorno/<int:cid>")
@admin_required
def admin_estorno(cid):
    conn = db()
    compra = conn.execute(
        "SELECT cliente_id, pontos, valor_centavos FROM compras WHERE id = ? AND estornada_em = 0", (cid,)
    ).fetchone()
    if not compra:
        flash("Lançamento não encontrado ou já estornado.", "erro")
        return redirect(url_for("admin_pontos"))
    # A condição estornada_em = 0 impede estorno duplo com dois cliques ao mesmo tempo.
    cur = conn.execute(
        "UPDATE compras SET estornada_em = ? WHERE id = ? AND estornada_em = 0", (int(time.time()), cid)
    )
    if not cur.rowcount:
        conn.rollback()
        flash("Lançamento não encontrado ou já estornado.", "erro")
        return redirect(url_for("admin_pontos"))
    conn.execute(
        "UPDATE clientes SET pontos = MAX(pontos - ?, 0) WHERE id = ?", (compra["pontos"], compra["cliente_id"])
    )
    total = conn.execute("SELECT pontos FROM clientes WHERE id = ?", (compra["cliente_id"],)).fetchone()["pontos"]
    avisar(
        conn,
        compra["cliente_id"],
        "Um lançamento de R$ %s foi estornado e %d pontos foram retirados. Seu saldo agora é de %d pontos, nível %s."
        % (reais(compra["valor_centavos"]), compra["pontos"], total, LEVELS[level_index(total)][0]),
    )
    conn.commit()
    flash("Lançamento estornado: %d pontos retirados. O registro foi mantido." % compra["pontos"], "ok")
    return redirect(url_for("admin_pontos"))


registrar(app, db, limited, admin_required)
registrar_reservas(app, db, limited, admin_required, current_user, level_index)
registrar_salao(app, db, admin_required)
init_db()

if __name__ == "__main__":
    app.run(debug=not PROD)