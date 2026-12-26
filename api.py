from fastapi import FastAPI, HTTPException
from app import conectar, saldo_investido, METAS
from pydantic import BaseModel, Field
from datetime import date
from typing import Literal
from decimal import Decimal

app = FastAPI()

class Transacao(BaseModel):
    tipo: Literal["receita", "despesa", "aporte"]
    categoria: str = Field(min_length=1)
    descricao: str = ""
    valor: Decimal = Field(gt=0, max_digits=15, decimal_places=2)

@app.get("/saldo")
def ler_saldo():
    conn = conectar()
    saldo = saldo_investido(conn)
    conn.close()
    return {"saldo": saldo}

@app.get("/transacoes")
def listar_transacoes():
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT id, data, tipo, categoria, descricao, valor FROM transacoes ORDER BY id")
    linhas = cur.fetchall()
    conn.close()
    transacoes = []
    for id_, data, tipo, categoria, descricao, valor in linhas:
        transacoes.append({"id": id_, "data": data, "tipo": tipo, "categoria": categoria, "descricao":descricao, "valor": valor})
    return transacoes

@app.post("/transacoes")
def criar_transacao(transacao: Transacao):
    conn = conectar()
    hoje = date.today().isoformat()
    cur = conn.cursor()
    cur.execute(
    "INSERT INTO transacoes (data, tipo, categoria, descricao, valor) VALUES (%s, %s, %s, %s, %s) RETURNING id",
    (hoje, transacao.tipo, transacao.categoria, transacao.descricao, transacao.valor),
    )
    id_ = cur.fetchone()[0]
    conn.commit()
    conn.close()
    return {"id": id_, "data": hoje, "tipo": transacao.tipo, "categoria": transacao.categoria, "descricao": transacao.descricao, "valor": transacao.valor}

@app.delete("/transacoes/{id_}")
def excluir_transacao(id_: int):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM transacoes WHERE id = %s", (id_,))
    conn.commit()
    apagadas = cur.rowcount
    conn.close()
    if apagadas == 0:
         raise HTTPException(status_code=404, detail="Transação não encontrada")
    return {"mensagem": "Transação excluída"}

@app.put("/transacoes/{id_}")
def editar_transacao(id_: int, transacao: Transacao):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "UPDATE transacoes SET tipo = %s, categoria = %s, descricao = %s, valor = %s  WHERE id = %s",
        (transacao.tipo, transacao.categoria, transacao.descricao, transacao.valor, id_), 
    )
    conn.commit()
    alterada = cur.rowcount 
    conn.close()
    if alterada == 0:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    return {"id": id_, "tipo": transacao.tipo, "categoria": transacao.categoria, "descricao": transacao.descricao, "valor": transacao.valor}

@app.get("/metas")
def ler_metas():
    conn = conectar()
    saldo = saldo_investido(conn)
    conn.close()
    progresso = []
    for meta in METAS:
        pct = min(100, saldo / meta * 100)
        falta = max(0, meta - saldo)
        progresso.append({"meta": meta, "pct": round(pct, 1), "falta": round(falta, 2)})
    return progresso

@app.get("/resumo-mensal")
def ler_resumo_mensal():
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

    conn.close()

    resumo = []

    for mes, receitas, despesas, aportes in linhas:

        saldo_mes = receitas - despesas

        sobrou = receitas - despesas - aportes

        resumo.append({"mes": mes, "receitas": receitas, "despesas": despesas, "aportes": aportes, "saldo_mes": saldo_mes, "sobrou_em_caixa": sobrou})

    return resumo