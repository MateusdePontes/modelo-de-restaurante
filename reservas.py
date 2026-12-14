import os
import re
import time
from datetime import date, datetime, timedelta

from flask import abort, flash, redirect, render_template, request, url_for

PROD = os.environ.get("RAIZ_ENV") == "production"
DURACAO = 2 * 3600
TOLERANCIA = 15 * 60
CONFIRMAR_ANTES = 2 * 3600
LEMBRETE_ANTES = 4 * 3600
ANTECEDENCIA = 3 * 3600
PRAZO_SINAL = 30 * 60
PRAZO_ESPERA = 30 * 60
DIAS_POR_NIVEL = [30, 60, 60]
PESSOAS_MAX = 10
SINAL_ACIMA_DE = 8
SINAL_POR_PESSOA_CENTAVOS = 3000
MAX_ATIVAS = 3
MAX_ESPERA = 3
NIVEL_ARVORE = 2
DEVOLUCAO = [(24 * 3600, 100), (2 * 3600, 50)]
HORARIOS = ["%02d:%02d" % (h, m) for h in range(11, 22) for m in (0, 30) if (h, m) != (21, 30)]
MESAS = {
    ("online", 2): 2,
    ("online", 4): 2,
    ("online", 6): 1,
    ("online", 10): 1,
    ("arvore", 4): 1,
    ("arvore", 6): 1,
}
ACOES_CLIENTE = ("confirmar", "cancelar", "pagar")
ACOES_ADMIN = ("sinal", "chegou", "liberar", "devolvido")
ROTAS = {
    "reservas", "reservas_criar", "reservas_acao", "reservas_espera",
    "admin_reservas", "admin_reserva_acao",
}
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
DATA_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
PESSOAS_RE = re.compile(r"^[0-9]{1,2}$")


def dinheiro(centavos):
    return "{:.2f}".format(centavos / 100).replace(".", ",")


def quando(momento):
    dt = datetime.fromtimestamp(momento)
    return "%s %s às %s" % (DIAS[dt.weekday()], dt.strftime("%d/%m"), dt.strftime("%H:%M"))


def percentual_devolucao(inicio, agora):
    restante = inicio - agora
    for limite, percentual in DEVOLUCAO:
        if restante >= limite:
            return percentual
    return 0


def pode_liberar(reserva, agora):
    passou_tolerancia = agora >= reserva["inicio"] + TOLERANCIA
    sem_confirmacao = not reserva["confirmada"] and agora >= reserva["inicio"] - CONFIRMAR_ANTES
    return passou_tolerancia or sem_confirmacao


def escolher_mesa(conn, inicio, pessoas, arvore):
    linhas = conn.execute(
        "SELECT grupo, mesa_lugares, COUNT(*) FROM reservas "
        "WHERE status IN ('ativa', 'concluida') AND inicio < ? AND inicio + ? > ? "
        "GROUP BY grupo, mesa_lugares",
        (inicio + DURACAO, DURACAO, inicio),
    ).fetchall()
    usadas = {(grupo, lugares): qtd for grupo, lugares, qtd in linhas}
    grupos = ["online", "arvore"] if arvore else ["online"]
    for lugares in sorted({l for _, l in MESAS}):
        if lugares < pessoas:
            continue
        for grupo in grupos:
            if usadas.get((grupo, lugares), 0) < MESAS.get((grupo, lugares), 0):
                return lugares, grupo
    return None


def avisar(conn, cliente_id, texto):
    conn.execute(
        "INSERT INTO avisos (cliente_id, texto, criado_em) VALUES (?, ?, ?)",
        (cliente_id, texto, int(time.time())),
    )


def encerrar(conn, reserva, status, agora, motivo, politica):
    percentual = percentual_devolucao(reserva["inicio"], agora) if politica and reserva["sinal_pago"] else 0
    devolver = reserva["sinal_centavos"] * percentual // 100
    cur = conn.execute(
        "UPDATE reservas SET status = ?, devolver_centavos = ? WHERE id = ? AND status = 'ativa'",
        (status, devolver, reserva["id"]),
    )
    if not cur.rowcount:
        return None
    extra = " Devolução do sinal: R$ %s, feita pela casa." % dinheiro(devolver) if devolver else ""
    avisar(conn, reserva["cliente_id"], motivo + extra)
    return devolver


def validar_pedido(form, dias_max, agora):
    data, hora, pessoas = form.get("data", ""), form.get("hora", ""), form.get("pessoas", "")
    try:
        inicio_dt = datetime.strptime(data + " " + hora, "%Y-%m-%d %H:%M")
    except ValueError:
        inicio_dt = None
    if not (DATA_RE.match(data) and hora in HORARIOS and PESSOAS_RE.match(pessoas) and inicio_dt):
        return None, None, "Confira a data, o horário e o número de pessoas."
    pessoas = int(pessoas)
    inicio = int(inicio_dt.timestamp())
    erro = None
    if not 1 <= pessoas <= PESSOAS_MAX:
        erro = "Reservas de 1 a 10 pessoas. Para grupos maiores, fale com a central de ajuda."
    elif inicio_dt.weekday() == 0:
        erro = "Não abrimos às segundas-feiras."
    elif inicio < agora + ANTECEDENCIA:
        erro = "Reserve com pelo menos 3 horas de antecedência."
    elif inicio_dt.date() > date.today() + timedelta(days=dias_max):
        erro = "Só aceitamos reservas para os próximos %d dias." % dias_max
    return inicio, pessoas, erro


def registrar_reservas(app, db, limited, admin_required, current_user, level_index):
    app.jinja_env.filters["quando"] = quando
    app.jinja_env.filters["dinheiro"] = dinheiro

    with app.app_context():
        conn = db()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS reservas ("
            "id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), "
            "inicio INTEGER NOT NULL, pessoas INTEGER NOT NULL, mesa_lugares INTEGER NOT NULL, "
            "grupo TEXT NOT NULL, sinal_centavos INTEGER NOT NULL DEFAULT 0, "
            "sinal_pago INTEGER NOT NULL DEFAULT 0, confirmada INTEGER NOT NULL DEFAULT 0, "
            "status TEXT NOT NULL DEFAULT 'ativa', criado_em INTEGER NOT NULL)"
        )
        colunas = [linha[1] for linha in conn.execute("PRAGMA table_info(reservas)")]
        for nome in ("garantida", "lembrete", "devolver_centavos", "devolvido"):
            if nome not in colunas:
                conn.execute("ALTER TABLE reservas ADD COLUMN %s INTEGER NOT NULL DEFAULT 0" % nome)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS avisos ("
            "id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), "
            "texto TEXT NOT NULL, criado_em INTEGER NOT NULL, lido INTEGER NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS espera ("
            "id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), "
            "inicio INTEGER NOT NULL, pessoas INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'aguardando', "
            "avisado_em INTEGER NOT NULL DEFAULT 0, criado_em INTEGER NOT NULL)"
        )
        conn.commit()

    def notificar_espera(conn, agora):
        avisados = [l[0] for l in conn.execute("SELECT inicio FROM espera WHERE status = 'avisado'")]
        fila = conn.execute(
            "SELECT e.id, e.cliente_id, e.inicio, e.pessoas, k.pontos FROM espera e "
            "JOIN clientes k ON k.id = e.cliente_id WHERE e.status = 'aguardando' AND e.inicio > ? ORDER BY e.id",
            (agora,),
        ).fetchall()
        for item in sorted(fila, key=lambda e: -level_index(e["pontos"])):
            if any(abs(item["inicio"] - a) < DURACAO for a in avisados):
                continue
            nivel = level_index(item["pontos"])
            if escolher_mesa(conn, item["inicio"], item["pessoas"], nivel >= NIVEL_ARVORE):
                conn.execute("UPDATE espera SET status = 'avisado', avisado_em = ? WHERE id = ?", (agora, item["id"]))
                avisar(
                    conn,
                    item["cliente_id"],
                    "Abriu uma mesa para %s, %d pessoas. Reserve em até 30 minutos, antes que outra pessoa pegue."
                    % (quando(item["inicio"]), item["pessoas"]),
                )
                avisados.append(item["inicio"])

    def manutencao(conn):
        agora = time.time()
        colunas = "id, cliente_id, inicio, sinal_centavos, sinal_pago"
        for r in conn.execute(
            "SELECT %s FROM reservas WHERE status = 'ativa' AND sinal_centavos > 0 AND sinal_pago = 0 "
            "AND criado_em + ? < ?" % colunas,
            (PRAZO_SINAL, agora),
        ).fetchall():
            motivo = "Sua reserva de %s foi liberada porque o sinal não foi pago a tempo." % quando(r["inicio"])
            encerrar(conn, r, "liberada", agora, motivo, False)
        for r in conn.execute(
            "SELECT %s FROM reservas WHERE status = 'ativa' AND confirmada = 0 AND garantida = 0 "
            "AND inicio - ? <= ?" % colunas,
            (CONFIRMAR_ANTES, agora),
        ).fetchall():
            motivo = "Sua reserva de %s foi liberada porque a presença não foi confirmada a tempo." % quando(r["inicio"])
            encerrar(conn, r, "liberada", agora, motivo, False)
        for r in conn.execute(
            "SELECT id, cliente_id, inicio FROM reservas WHERE status = 'ativa' AND confirmada = 0 "
            "AND garantida = 0 AND lembrete = 0 AND inicio - ? <= ?",
            (LEMBRETE_ANTES, agora),
        ).fetchall():
            conn.execute("UPDATE reservas SET lembrete = 1 WHERE id = ?", (r["id"],))
            avisar(
                conn,
                r["cliente_id"],
                "Confirme sua presença na reserva de %s até %s, ou a mesa será liberada."
                % (quando(r["inicio"]), quando(r["inicio"] - CONFIRMAR_ANTES)),
            )
        conn.execute("UPDATE espera SET status = 'expirada' WHERE status = 'aguardando' AND inicio <= ?", (agora,))
        conn.execute(
            "UPDATE espera SET status = 'expirada' WHERE status = 'avisado' AND avisado_em + ? < ?",
            (PRAZO_ESPERA, agora),
        )
        notificar_espera(conn, agora)
        conn.commit()

    @app.before_request
    def rodar_manutencao():
        if request.endpoint in ROTAS:
            manutencao(db())

    @app.get("/reservas")
    def reservas():
        user = current_user()
        nivel = level_index(user["pontos"]) if user else 0
        agora = time.time()
        minhas, espera, avisos = [], [], []
        if user:
            for l in db().execute(
                "SELECT id, inicio, pessoas, mesa_lugares, sinal_centavos, sinal_pago, confirmada, garantida, "
                "criado_em FROM reservas WHERE cliente_id = ? AND status = 'ativa' AND inicio + ? > ? "
                "ORDER BY inicio",
                (user["id"], DURACAO, agora),
            ).fetchall():
                percentual = percentual_devolucao(l["inicio"], agora) if l["sinal_pago"] else 0
                minhas.append(dict(
                    l,
                    pode_confirmar=not l["confirmada"] and agora < l["inicio"] - CONFIRMAR_ANTES,
                    prazo_confirmar=l["inicio"] - CONFIRMAR_ANTES,
                    prazo_sinal=l["criado_em"] + PRAZO_SINAL,
                    percentual=percentual,
                    devolucao=l["sinal_centavos"] * percentual // 100,
                ))
            espera = db().execute(
                "SELECT id, inicio, pessoas, status FROM espera WHERE cliente_id = ? "
                "AND status IN ('aguardando', 'avisado') ORDER BY inicio",
                (user["id"],),
            ).fetchall()
            avisos = db().execute(
                "SELECT id, texto, criado_em FROM avisos WHERE cliente_id = ? AND lido = 0 ORDER BY id DESC LIMIT 10",
                (user["id"],),
            ).fetchall()
        hoje = date.today()
        return render_template(
            "reservas.html",
            user=user,
            minhas=minhas,
            espera=espera,
            avisos=avisos,
            horarios=HORARIOS,
            min_data=hoje.isoformat(),
            max_data=(hoje + timedelta(days=DIAS_POR_NIVEL[nivel])).isoformat(),
            modo_teste=not PROD,
        )

    @app.post("/reservas")
    def reservas_criar():
        user = current_user()
        if not user:
            flash("Entre ou crie seu cadastro para reservar uma mesa.", "erro")
            return redirect(url_for("fiel"))
        if limited(("reserva", request.remote_addr), max_hits=10):
            abort(429)
        agora = time.time()
        nivel = level_index(user["pontos"])
        inicio, pessoas, erro = validar_pedido(request.form, DIAS_POR_NIVEL[nivel], agora)
        if erro:
            flash(erro, "erro")
            return redirect(url_for("reservas"))
        conn = db()
        conn.execute("BEGIN IMMEDIATE")
        ativas = conn.execute(
            "SELECT COUNT(*) FROM reservas WHERE cliente_id = ? AND status = 'ativa' AND inicio + ? > ?",
            (user["id"], DURACAO, agora),
        ).fetchone()[0]
        mesa = escolher_mesa(conn, inicio, pessoas, nivel >= NIVEL_ARVORE)
        if ativas >= MAX_ATIVAS:
            erro = "Você já tem 3 reservas ativas. Cancele uma para fazer outra."
        elif mesa is None:
            erro = "Não há mesa disponível nesse horário. Tente outro horário, outro dia ou a lista de espera."
        if erro:
            conn.rollback()
            flash(erro, "erro")
            return redirect(url_for("reservas"))
        sinal = pessoas * SINAL_POR_PESSOA_CENTAVOS if pessoas > SINAL_ACIMA_DE else 0
        conn.execute(
            "INSERT INTO reservas (cliente_id, inicio, pessoas, mesa_lugares, grupo, sinal_centavos, garantida, "
            "criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], inicio, pessoas, mesa[0], mesa[1], sinal, int(nivel >= NIVEL_ARVORE), int(agora)),
        )
        conn.execute(
            "UPDATE espera SET status = 'atendida' WHERE cliente_id = ? AND status IN ('aguardando', 'avisado') "
            "AND ABS(inicio - ?) < ?",
            (user["id"], inicio, DURACAO),
        )
        texto = "Reserva feita para %s, %d %s, em mesa de %d lugares." % (
            quando(inicio), pessoas, "pessoa" if pessoas == 1 else "pessoas", mesa[0],
        )
        if sinal:
            texto += " Pague o sinal de R$ %s até %s." % (dinheiro(sinal), quando(agora + PRAZO_SINAL))
        if nivel < NIVEL_ARVORE:
            texto += " Confirme sua presença até %s." % quando(inicio - CONFIRMAR_ANTES)
        avisar(conn, user["id"], texto)
        conn.commit()
        flash(texto, "ok")
        return redirect(url_for("reservas"))

    @app.post("/reservas/espera")
    def reservas_espera():
        user = current_user()
        if not user:
            flash("Entre ou crie seu cadastro para entrar na lista de espera.", "erro")
            return redirect(url_for("fiel"))
        if limited(("espera", request.remote_addr), max_hits=10):
            abort(429)
        nivel = level_index(user["pontos"])
        inicio, pessoas, erro = validar_pedido(request.form, DIAS_POR_NIVEL[nivel], time.time())
        conn = db()
        if not erro:
            na_fila = conn.execute(
                "SELECT COUNT(*) FROM espera WHERE cliente_id = ? AND status IN ('aguardando', 'avisado')",
                (user["id"],),
            ).fetchone()[0]
            if na_fila >= MAX_ESPERA:
                erro = "Você já está em 3 listas de espera. Saia de uma para entrar em outra."
            elif escolher_mesa(conn, inicio, pessoas, nivel >= NIVEL_ARVORE):
                erro = "Há mesa disponível nesse horário. Faça a reserva direto."
        if erro:
            flash(erro, "erro")
            return redirect(url_for("reservas"))
        conn.execute(
            "INSERT INTO espera (cliente_id, inicio, pessoas, criado_em) VALUES (?, ?, ?, ?)",
            (user["id"], inicio, pessoas, int(time.time())),
        )
        conn.commit()
        flash("Você está na lista de espera para %s. Avisaremos quando abrir uma mesa." % quando(inicio), "ok")
        return redirect(url_for("reservas"))

    @app.post("/reservas/espera/<int:eid>/sair")
    def reservas_espera_sair(eid):
        user = current_user()
        if not user:
            abort(404)
        conn = db()
        conn.execute(
            "UPDATE espera SET status = 'cancelada' WHERE id = ? AND cliente_id = ? "
            "AND status IN ('aguardando', 'avisado')",
            (eid, user["id"]),
        )
        conn.commit()
        flash("Você saiu da lista de espera.", "ok")
        return redirect(url_for("reservas"))

    @app.post("/reservas/avisos/lidos")
    def reservas_avisos_lidos():
        user = current_user()
        if not user:
            abort(404)
        conn = db()
        conn.execute("UPDATE avisos SET lido = 1 WHERE cliente_id = ?", (user["id"],))
        conn.commit()
        return redirect(url_for("reservas"))

    @app.post("/reservas/<int:rid>/<acao>")
    def reservas_acao(rid, acao):
        user = current_user()
        if not user or acao not in ACOES_CLIENTE or (acao == "pagar" and PROD):
            abort(404)
        conn = db()
        agora = time.time()
        r = conn.execute(
            "SELECT id, cliente_id, inicio, sinal_centavos, sinal_pago FROM reservas "
            "WHERE id = ? AND cliente_id = ? AND status = 'ativa'",
            (rid, user["id"]),
        ).fetchone()
        mensagem, ok = "Não foi possível alterar essa reserva. O prazo pode ter passado.", False
        if r and acao == "confirmar" and agora < r["inicio"] - CONFIRMAR_ANTES:
            conn.execute("UPDATE reservas SET confirmada = 1 WHERE id = ?", (rid,))
            mensagem, ok = "Presença confirmada. Até lá!", True
        elif r and acao == "pagar" and r["sinal_centavos"] and not r["sinal_pago"]:
            conn.execute("UPDATE reservas SET sinal_pago = 1 WHERE id = ?", (rid,))
            mensagem, ok = "Pagamento do sinal confirmado (modo de teste).", True
        elif r and acao == "cancelar" and agora < r["inicio"]:
            devolver = encerrar(conn, r, "cancelada", agora, "Reserva de %s cancelada." % quando(r["inicio"]), True)
            notificar_espera(conn, agora)
            mensagem, ok = "Reserva cancelada.", True
            if devolver:
                mensagem += " Devolução do sinal: R$ %s, feita pela casa." % dinheiro(devolver)
        conn.commit()
        flash(mensagem, "ok" if ok else "erro")
        return redirect(url_for("reservas"))

    @app.get("/admin/reservas")
    @admin_required
    def admin_reservas():
        agora = time.time()
        linhas = db().execute(
            "SELECT r.id, r.inicio, r.pessoas, r.mesa_lugares, r.sinal_centavos, r.sinal_pago, "
            "r.confirmada, r.garantida, k.nome FROM reservas r JOIN clientes k ON k.id = r.cliente_id "
            "WHERE r.status = 'ativa' AND r.inicio + ? > ? ORDER BY r.inicio LIMIT 50",
            (DURACAO, agora),
        ).fetchall()
        devolucoes = db().execute(
            "SELECT r.id, r.devolver_centavos, k.nome FROM reservas r JOIN clientes k ON k.id = r.cliente_id "
            "WHERE r.devolver_centavos > 0 AND r.devolvido = 0 ORDER BY r.id"
        ).fetchall()
        lista = [dict(l, pode_liberar=pode_liberar(l, agora)) for l in linhas]
        return render_template("admin_reservas.html", reservas=lista, devolucoes=devolucoes)

    @app.post("/admin/reservas/<int:rid>/<acao>")
    @admin_required
    def admin_reserva_acao(rid, acao):
        if acao not in ACOES_ADMIN:
            abort(404)
        conn = db()
        agora = time.time()
        if acao == "devolvido":
            cur = conn.execute(
                "UPDATE reservas SET devolvido = 1 WHERE id = ? AND devolver_centavos > 0 AND devolvido = 0", (rid,)
            )
            flash("Devolução registrada." if cur.rowcount else "Devolução não encontrada.", "ok" if cur.rowcount else "erro")
            conn.commit()
            return redirect(url_for("admin_reservas"))
        r = conn.execute(
            "SELECT id, cliente_id, inicio, sinal_centavos, sinal_pago, confirmada FROM reservas "
            "WHERE id = ? AND status = 'ativa'",
            (rid,),
        ).fetchone()
        if not r:
            flash("Reserva não encontrada ou já encerrada.", "erro")
        elif acao == "sinal" and r["sinal_centavos"]:
            conn.execute("UPDATE reservas SET sinal_pago = 1 WHERE id = ?", (rid,))
            flash("Sinal registrado.", "ok")
        elif acao == "chegou":
            conn.execute("UPDATE reservas SET status = 'concluida' WHERE id = ?", (rid,))
            flash("Chegada registrada.", "ok")
        elif acao == "liberar" and pode_liberar(r, agora):
            encerrar(conn, r, "liberada", agora, "Sua reserva de %s foi liberada pela casa." % quando(r["inicio"]), False)
            notificar_espera(conn, agora)
            flash("Mesa liberada.", "ok")
        else:
            flash(
                "Ação não permitida agora. A mesa só pode ser liberada 15 minutos depois do horário "
                "ou, se o cliente não confirmou, depois do prazo de confirmação.",
                "erro",
            )
        conn.commit()
        return redirect(url_for("admin_reservas"))
