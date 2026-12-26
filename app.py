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
import psycopg2
import os
from datetime import date
from dotenv import load_dotenv
from decimal import Decimal, InvalidOperation

load_dotenv()

def parse_valor(texto):
    texto = texto.strip()
    if "," in texto:

        texto = texto.replace(".", "").replace(",", ".")
    try:

        valor = Decimal(texto)
    except InvalidOperation:
        raise ValueError("Valor inválido.")
    if not valor.is_finite() or valor <= 0:
        raise ValueError("O valor deve ser positivo.")
    if valor != valor.quantize(Decimal("0.01")):
        raise ValueError("Utilize até duas casas decimais.")
    return valor


METAS = [100_000,250_000, 500_000, 1_000_000, 5_500_000]
RENDIMENTO_REAL_MENSAL = Decimal("0.00539")

def conectar():
    conn = psycopg2.connect(
        dbname="financas",
        user="postgres",
        password=os.environ.get("DB_PASSWORD"),
        host=os.environ.get("DB_HOST", "localhost"),
        port="5432"
    )
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transacoes (
            id SERIAL PRIMARY KEY,
            data DATE NOT NULL,
            tipo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            descricao TEXT,
            valor NUMERIC(15, 2) NOT NULL
        )
    """)
    conn.commit()
    cur.close()
    return conn

# patrimônio inicial da casa, antes dos aportes
inicial = 0
def saldo_investido(conn):
    cur = conn.cursor()
    cur.execute("select coalesce(sum(valor), 0) FROM transacoes WHERE tipo = 'aporte'")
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
        valor = parse_valor(input("Valor: ")) 
    except ValueError:
        print("Valor inválido.")
        return 
    hoje = date.today().isoformat()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transacoes (data, tipo, categoria, descricao, valor) VALUES (%s, %s, %s, %s, %s)",
        (hoje, tipo, categoria, descricao, valor),
    )
    conn.commit()
    print(f"Registrado: {tipo} de R$ {valor:.2f} em {categoria}.")

def resumo (conn):
    print ("\n ---Resumo ---")
    for tipo in ("receita", "despesa", "aporte"):
        cur = conn.cursor()
        cur.execute(
        "SELECT COALESCE(SUM(valor), 0) "
        "FROM transacoes WHERE tipo = %s",
        (tipo,)
    )
        print(f"{tipo.capitalize()}: R$ {cur.fetchone()[0]:.2f}")
    print(f"\nPatrimonio investido : R$ {saldo_investido(conn):.2f}")
    print(f"\nPor categoria:")
    cur = conn.cursor()
    cur.execute(
    "SELECT tipo, categoria, SUM(valor) FROM transacoes GROUP BY tipo, categoria ORDER BY tipo, categoria"
)
    for tipo, categoria, total in cur.fetchall():
            print(f" {categoria} ({tipo}): {total:.2f}")

def parse_valor(texto, permitir_zero=False):
    texto = texto.strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        valor = Decimal(texto)
    except InvalidOperation:
        raise ValueError("Valor inválido.")
    if not valor.is_finite() or valor < 0 or (valor == 0 and not permitir_zero):
        raise ValueError("O valor deve ser positivo.")
    if valor != valor.quantize(Decimal("0.01")):

        raise ValueError("Utilize até duas casas decimais.")
    return valor

def simular(conn):
    saldo = saldo_investido(conn)
    print(f"\n--- Simulação (saldo atual: R$ {saldo:.2f}) ---")
    try:
        aporte = parse_valor(input("Aporte mensal R$ (ex:3900): "), permitir_zero=True)
        meta = parse_valor(input("Meta R$ (ex: 100000): "))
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
    cur = conn.cursor()
    cur.execute("SELECT id, data, tipo, categoria, descricao, valor FROM transacoes ORDER BY id")

    linhas = cur.fetchall()
    if not linhas:
        print("Nenhuma transação registrada.")
        return
    print("\n--- Transações ---")
    for id_, data, tipo, categoria, descricao, valor in linhas:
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
    cur = conn.cursor()
    cur.execute("DELETE FROM transacoes WHERE id = %s", (id_,))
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
    tipo = input("Novo tipo (receita, despesa ou aporte): ").strip().lower()
    if tipo not in ("receita", "despesa", "aporte"):
        print("Tipo inválido. Use receita, despesa ou aporte")
        return
    
    try:
        valor = parse_valor(input("Novo valor: "))
    except ValueError:
        print("Valor inválido.")
        return
    categoria = input("Nova categoria: ").strip() or "geral"
    cur = conn.cursor()
    cur.execute("UPDATE transacoes SET tipo = %s, valor = %s, categoria = %s WHERE id = %s", (tipo, valor, categoria, id_))
    conn.commit()
    if cur.rowcount == 0:
        print("Nenhuma transação com esse ID.")
    else:
        print("Transação atualizada.")

def resumo_mensal(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT to_char(data, 'YYYY-MM') AS mes,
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
    cur = conn.cursor()
    cur.execute("""
        SELECT to_char(data, 'YYYY-MM') AS mes,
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