# ---------- Importações ----------
from datetime import date
from flask import Flask, render_template, request, redirect, abort
from app import conectar, saldo_investido, METAS, RENDIMENTO_REAL_MENSAL, parse_valor
from decimal import Decimal

# ---------- Configuração ----------
app = Flask(__name__)
@app.template_filter("brl")
def formatar_brl(valor):
    return f"{valor:,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")

# ---------- Página inicial ----------
@app.route("/")
def index():
    conn = conectar()
    saldo = saldo_investido(conn)
    cur = conn.cursor()
    cur.execute("""
        SELECT COALESCE(SUM(CASE WHEN tipo = 'receita' THEN valor ELSE 0 END), 0) AS receitas,
               COALESCE(SUM(CASE WHEN tipo = 'despesa' THEN valor ELSE 0 END), 0) AS despesas
        FROM transacoes
    """)
    receitas, despesas = cur.fetchone()
    cur = conn.cursor()
    cur.execute("SELECT id, tipo, categoria, valor, data FROM transacoes ORDER BY id")
    transacoes = cur.fetchall()
    conn.close()
    return render_template("index.html", saldo=saldo, receitas=receitas, despesas=despesas, transacoes=transacoes)

# ---------- Registrar transação ----------
@app.route("/registrar", methods=["POST"])
def registrar_web():
    tipo = request.form["tipo"]
    categoria = request.form["categoria"]
    if tipo not in ("receita", "despesa", "aporte"):
        return "Tipo inválido.", 400
    if not categoria.strip():
         return "Categoria não pode ser vazia.", 400
    try:
        valor = parse_valor(request.form["valor"])
    except ValueError as erro:
        return str(erro), 400
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transacoes (tipo, categoria, valor, data) VALUES (%s, %s, %s, %s)",
        (tipo, categoria, valor, date.today().isoformat()),
    )
    conn.commit()
    conn.close()
    return redirect("/")

# ---------- Excluir transação ----------
@app.route("/excluir/<int:id_>", methods=["POST"])
def excluir_web(id_):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM transacoes WHERE id = %s",
        (id_,)
    )
    apagadas = cur.rowcount
    conn.commit()
    conn.close()
    if apagadas == 0:
        abort(404)
    return redirect("/")

# ---------- Editar transação ----------
@app.route("/editar/<int:id_>", methods=["GET", "POST"])
def editar_web(id_):

    if request.method == "POST":
        try:
            valor = parse_valor(request.form["valor"])
        except ValueError as erro:
            return str(erro), 400
        categoria = request.form["categoria"]
        tipo = request.form["tipo"]
        if tipo not in ("receita", "despesa", "aporte"):
            return "Tipo inválido.", 400
        if not categoria.strip():
             return "Categoria não pode ser vazia.", 400
        conn = conectar()
        cur = conn.cursor()
        cur.execute(
            "UPDATE transacoes SET tipo = %s, Valor = %s, categoria = %s WHERE id = %s",
            (tipo, valor, categoria, id_),
        )

        alteradas = cur.rowcount
        conn.commit()
        conn.close()

        if alteradas == 0:
            abort(404)

        return redirect("/")
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT tipo, categoria, Valor FROM transacoes WHERE id = %s", (id_,))
    transacao = cur.fetchone()
    conn.close()

    if transacao is None:
        abort(404)

    return render_template("editar.html", id_=id_, transacao=transacao)

# ---------- Metas ----------
@app.route("/metas")
def metas_web():
    conn = conectar()
    saldo = saldo_investido(conn)
    conn.close()
    progresso = []
    for meta in METAS:
        pct = round(min(100, saldo / meta * 100), 1)
        falta = max(0, meta - saldo)
        progresso.append((meta, pct, falta))
    return render_template("metas.html", saldo=saldo, progresso=progresso)

# ---------- Resumo mensal ----------
@app.route("/resumo_mensal")
def resumo_mensal_web():
    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT to_char(data, 'YYYY-MM') AS mes,
                SUM(CASE WHEN tipo = 'receita' THEN valor ELSE 0 END) AS receitas,
                SUM(CASE WHEN tipo = 'despesa' THEN valor ELSE 0 END) AS despesas,
                SUM(CASE WHEN tipo = 'aporte' THEN valor ELSE 0 END) AS aportes
        FROM transacoes
        GROUP BY mes
        ORDER BY mes
    """)
    linhas = cur.fetchall()
    cur = conn.cursor()
    cur.execute("""
            SELECT tipo, categoria, SUM(valor) AS total
            FROM transacoes
            GROUP BY tipo, categoria
            ORDER BY tipo, total DESC
            """)
    detalhes = cur.fetchall()
    conn.close()
    return render_template("resumo_mensal.html", linhas=linhas, detalhes=detalhes)

# ---------- Simulador ----------
@app.route("/simular", methods=["GET", "POST"])
def simular_web():
    conn = conectar()
    saldo = saldo_investido(conn)
    conn.close()
    resultado = None
    calculado = False
    if request.method == "POST":
        calculado = True
        try:
            aporte = parse_valor(request.form["aporte"], permitir_zero=True)
            meta = parse_valor(request.form["meta"])
        except ValueError as erro:
            return str(erro), 400
        saldo_sim = saldo
        meses = 0
        while saldo_sim < meta and meses < 600:
            saldo_sim = saldo_sim * (1 + RENDIMENTO_REAL_MENSAL) + aporte
            meses +=1
        if saldo_sim >= meta:
            resultado = (
                meses,
                round(meses / 12, 1),
                round(meses * aporte, 2)
            )
    return render_template(
        "simular.html",
        saldo=saldo,
        resultado=resultado,
        calculado=calculado,
        rendimento=float(RENDIMENTO_REAL_MENSAL)
    )

# ---------- Iniciar o servidor ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)
