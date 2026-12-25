import sqlite3
from app import saldo_investido

def criar_banco_test():
    conn = sqlite3.connect(":memory:")
    conn.execute("""
    CREATE TABLE transacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    tipo TEXT NOT NULL,
    categoria TEXT NOT NULL,
    descricao TEXT,
    valor REAL NOT NULL
    )
    """)
    return conn

def test_saldo_inicial():
    conn = criar_banco_test()
    assert saldo_investido(conn) == 48823.05

def test_saldo_com_aporte():
    conn = criar_banco_test()
    conn.execute(
        "INSERT INTO transacoes (data, tipo, categoria, valor) VALUES (?, ?, ?, ?)",
        ("2026-12-22", "aporte", "investimento", 100.00),
    )
    assert saldo_investido(conn) == 48923.05