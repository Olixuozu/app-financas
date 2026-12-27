import os
import psycopg2
from decimal import Decimal
from app import saldo_investido
import pytest
from app import parse_valor

def criar_banco_test():
    conn = psycopg2.connect(
        dbname="financas_teste",
        user="postgres",
        password=os.environ.get("DB_PASSWORD"),
        host=os.environ.get("DB_HOST", "localhost"),
        port="5432",
    )
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS transacoes")
    cur.execute("""
        CREATE TABLE transacoes (
            id SERIAL PRIMARY KEY,
            data DATE NOT NULL,
            tipo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            descricao TEXT,
            valor NUMERIC(15, 2) NOT NULL
        )
    """)
    conn.commit()
    return conn

def test_saldo_inicial():
    conn = criar_banco_test()
    assert saldo_investido(conn) == 0
    conn.close()

def test_saldo_com_aporte():
    conn = criar_banco_test()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transacoes (data, tipo, categoria, valor) VALUES (%s, %s, %s, %s)",
        ("2026-12-22", "aporte", "investimento", Decimal("100.00")),
    )
    conn.commit()
    assert saldo_investido(conn) == 100
    conn.close()

@pytest.mark.parametrize("entrada, esperado", [
    ("1000", "1000.00"),
    ("1000.50", "1000.50"),
    ("1000,50", "1000.50"),
    ("1.000,50", "1000.50"),
    ("12,34", "12.34"),
])
def test_valores_validos(entrada, esperado):
    assert parse_valor(entrada) == Decimal(esperado)


@pytest.mark.parametrize("entrada", [
    "0",
    "-100",
    "abc",
    "10,999",
    "NaN",
    "Infinity",
    "",
])
def test_valores_invalidos(entrada):
    with pytest.raises(ValueError):
        parse_valor(entrada)


def test_aporte_zero_simulador():
    assert parse_valor("0", permitir_zero=True) == Decimal("0")