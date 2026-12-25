""" 
App de finanças - controle da casa + metas
Python + SQLite. Para treinar e usar de verdade

Como rodar:
Python3 app.py

Funcionalidades da v1:
1. Registrar transaçao (Receita/Despesas/Aporte)    
2. Ver saldo e totais por categoria
3. Ver resumo do mês
4. ver progresso das metas (R$100 mil, R$250 mil, R$500 mil, R$1 milhão)
5. Simular quanto tempo falta para uma meta, com rendimento real de 6,66% a.a.
"""
import matplotlib.pyplot as plt
import numpy as np
import sqlite3
import os
from datetime import date


# o banco fica na mesma pasta do app.py, então funciona de qualquer lugar
DB = os.path.join(os.path.dirname(__file__), "financas.db")

METAS = [100_000,250_000, 500_000, 1_000_000, 5_500_000]
RENDIMENTO_REAL_MENSAL = 0.00539 # 6,66% real ao ano

def conectar():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS transacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tipo TEXT NOT NULL,
                    categoria TEXT NOT NULL,
                    valor REAL NOT NULL,
                    data TEXT NOT NULL,
                    descricao TEXT
                )""")
    conn.commit()
    return conn

# patrimônio inicial da casa, antes dos aportes
def saldo_investido(conn):
    inicial = 0
    cur = conn.execute("select coalesce(sum(valor), 0) FROM transacoes WHERE tipo = 'aporte'")
    aportes = cur.fetchone()[0]
    return inicial + aportes

def registrar(conn):
    print("\n--- Nova Transação ---")
    tipo = input("Tipo (receceita / despesa / aporte): ").strip().lower()
    if tipo not in ["receita", "despesa", "aporte"]:
        print("Tipo inválido. Use receita, despesa ou aporte.")
        return
    categoria = input("Categoria (ex: mercado, salario, aluguel, investimento) ").strip() or "geral"
    descricao = input("Descrição: ").strip()
    try:
        valor = float(input("Valor R$: ").replace(".", "").replace(",", "."))   
    except ValueError:
        print("Valor inválido.")
        return 
    hoje = date.today().isoformat()
    conn.execute(
        "INSERT INTO transacoes (data, tipo, categoria, descricao, valor) VALUES (?, ?, ?, ?, ?)",
        (hoje, tipo, categoria, descricao, valor),
    )
    conn.commit()
    print(f"Registrado: {tipo} de R$ {valor:.2f} em {categoria}.")

def resumo (conn):
    print ("\n ---Resumo ---")
    for tipo in ("receita", "despesa", "aporte"):
        cur = conn.execute("SELECT coalesce(sum(valor), 0) FROM transacoes WHERE tipo = ?", (tipo,))
        print(f"{tipo.capitalize()}: R$ {cur.fetchone()[0]:.2f}")
    print(f"\nPatrimonio investido (inicial R$ 48823,05 + aportes): R$ {saldo_investido(conn):.2f}")
    print(f"\nPor categoria:")
    cur = conn.execute(
            "Select categoria, tipo, SUM(valor) FROM transacoes GROUP BY categoria"
        )
    for categoria, tipo, total in cur.fetchall():
            print(f" {categoria} ({tipo}): {total:.2f}")

def metas(conn):
    saldo = saldo_investido(conn)
    print (f"\n--- Metas (saldo atual: R$ {saldo:.2f}) ---")
    for meta in METAS:
        pct = min(100, saldo / meta * 100)
        falta = max(0, meta - saldo)
        print (f"R$ {meta:,.0f} - {pct:.1f}% - faltam R$ {falta:,.2f}")

def simular(conn):
    saldo = saldo_investido(conn)
    print(f"\n--- Simulação (saldo atual: R$ {saldo:.2f}) ---")
    try:
        aporte = float(input("Aporte mensal R$ (ex:3900): ").replace(".", "").replace(",", "."))
        meta = float(input("Meta R$ (ex: 100000): ").replace(".", "").replace(",", "."))
    except ValueError:
        print("Valor inválido.")
        return
    meses = 0
    bal = saldo
    while bal < meta and meses < 600:
        bal = bal * (1 + RENDIMENTO_REAL_MENSAL) + aporte
        meses += 1
    if bal >= meta:
            print(f"Você chega a R$ {meta:,.0f} em {meses} meses ({meses/12:.1f} anos).")
            print(f"Total aportado nesse periodo: R$ {aporte * meses:,.2f}")
    else:
            print("Não chega em 50 anos com esse aporte. Aumnete o aporte.")

def listar(conn):
    cur = conn.execute("SELECT id, tipo, categoria, valor, data FROM transacoes ORDER BY id")
    linhas = cur.fetchall()
    if not linhas:
        print("Nenhuma transação registrada.")
        return
    print("\n--- Transações ---")
    for id_, tipo, categoria, valor, data in linhas:
        print(f"[{id_}] {data} | {tipo} | {categoria} | R$ {valor:,.2f}")

def excluir(conn):
    listar(conn)
    try:
        id_=int(input("ID da transação a excluir: "))
    except ValueError:
        print("ID inválido.")
        return
    confirma = input(f"Excluir a transação {id_}? (s/n: ").strip().lower()
    if confirma != "s":
        print("Cancelado.")
        return
    cur = conn.execute("Delete FROM transacoes WHERE id = ?", (id_,))
    conn.commit()
    if cur.rowcount == 0:
        print("Nenhuma transação com esse ID.")
    else:
        print("Transação excluída.")

def editar(conn):
    listar(conn)
    try:
        id_ = int(input("ID da transação a editar; "))
    except ValueError:
        print("ID inválido.")
        return
    try:
        valor = float(input("Novo valor R$: ").replace(".", "").replace(",", "."))
    except ValueError:
        print("Valor inválido.")
        return
    categoria = input("Nova categoria: ").strip() or "geral"
    cur = conn.execute("UPDATE transacoes SET valor = ?, categoria = ? WHERE id = ?", (valor, categoria, id_))
    conn.commit()
    if cur.rowcount == 0:
        print("Nenhuma transação com esse ID.")
    else:
        print("Transação atualizada.")

def resumo_mensal(conn):
    cur = conn.execute("""
        SELECT strftime('%Y-%m', data) AS mes,
               SUM(CASE WHEN tipo = 'receita' THEN valor ELSE 0 END) AS total_receita,
               SUM(CASE WHEN tipo = 'despesa' THEN valor ELSE 0 END) AS total_despesa,
               SUM(CASE WHEN tipo = 'aporte' THEN valor ELSE 0 END) AS total_aporte
        FROM transacoes
        GROUP BY mes
        ORDER BY mes
""")
    linhas = cur.fetchall()
    if not linhas:
        print("Nenhuma transação registrada.")
        return
    print("\n--- Resumo Mensal ---")
    for mes, receita, despesa, aporte in linhas:
        saldo_mes = receita - despesa 
        print(f"{mes}: Receita R$ {receita:,.2f} | despesa R$ {despesa:,.2f} | saldo R$ {saldo_mes:,.2f} | aporte R$ {aporte:,.2f}")

def grafico(conn):
    cur = conn.execute("""
        SELECT strftime('%Y-%m', data) AS mes,
               SUM(CASE WHEN tipo = 'receita' THEN valor ELSE 0 END) AS receita,
               SUM(CASE WHEN tipo = 'despesa' THEN valor ELSE 0 END) AS despesa
        FROM transacoes
        GROUP BY mes
        ORDER BY mes
    """)
    linhas = cur.fetchall()
    if not linhas:
        print("Nenhuma transação registrada.")
        return
    meses = [linha[0] for linha in linhas]
    receitas = [linha[1] for linha in linhas]
    despesas = [linha[2] for linha in linhas]
    x = np.arange(len(meses))
    largura = 0.35
    plt.bar(x - largura/2, receitas, largura, label="receitas")
    plt.bar(x + largura/2, despesas, largura, label="despesa")
    plt.xticks(x, meses)
    plt.title("receitas x despesas por mês")
    plt.xlabel("Mês")
    plt.ylabel("R$")
    plt.legend()
    plt.show()




def menu():
    conn = conectar()
    while True:
        print("\n=== App de Finanças da Casa ===")
        print("1. Registrar transação")
        print("2. Ver resumo")
        print("3. Ver metas")
        print("4. Simular tempo para uma meta")
        print("5. Excluir transação")
        print("6. Editar transação")
        print("7. Ver resumo mensal")
        print("8. Ver gráfico de receitas x despesas")
        print("0. Sair")
        opcao = input("Escolha: ").strip()
        if opcao == "1":
            registrar(conn)
        elif opcao == "2":
            resumo(conn)
        elif opcao == "3":
            metas(conn)
        elif opcao == "4":
            simular(conn)
        elif opcao == "5":
            excluir(conn)
        elif opcao == "6":
            editar(conn)    
        elif opcao == "7":
            resumo_mensal(conn)
        elif opcao == "8":
            grafico(conn)
        elif opcao == "0":
            print("Até mais!")
            break
        else:
            print("Opção inválida.")
    conn.close()

if __name__ == "__main__":
    menu()