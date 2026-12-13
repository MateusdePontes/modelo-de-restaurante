import os
import re
import secrets
import sqlite3
import time
from collections import defaultdict

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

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

MENU = {
    "Entradas": [("Pastel de angu com queijo", 28), ("Bolinho de feijoada", 32)],
    "Pratos": [
        ("Moqueca de peixe branco", 89),
        ("Feijoada da casa", 74),
        ("Baião de dois com carne de sol", 68),
        ("Risoto de abóbora com camarão", 82),
    ],
    "Sobremesas": [("Pudim de leite", 24), ("Brigadeiro de pistache", 26)],
    "Bebidas": [("Caipirinha", 28), ("Suco natural", 14), ("Cerveja artesanal", 22)],
}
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
DUMMY_HASH = generate_password_hash("senha-falsa-para-igualar-o-tempo")
HITS = defaultdict(list)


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


@app.get("/")
def index():
    return render_template("index.html", menu=MENU, top5=TOP5)


@app.get("/fiel")
def fiel():
    user = None
    if session.get("uid"):
        user = db().execute(
            "SELECT nome, email, pontos FROM clientes WHERE id = ?", (session["uid"],)
        ).fetchone()
    idx = level_index(user["pontos"]) if user else None
    return render_template("fiel.html", user=user, levels=LEVELS, idx=idx)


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


init_db()

if __name__ == "__main__":
    app.run(debug=not PROD)