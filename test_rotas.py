"""Execute com python -m pytest -v test_rotas.py na raiz do app-financas.
Requer o banco financas_teste e permissão de criar schemas. Não usa financas.
"""
import asyncio
import json
import os
import re
from decimal import Decimal
from uuid import uuid4

import psycopg2
import pytest
from flask import template_rendered

import api
import app_web
from app import RENDIMENTO_REAL_MENSAL


@pytest.fixture(autouse=True)
def banco_isolado(monkeypatch):
    """Um schema vazio por caso. O próprio app cria a tabela usando seu SQL."""
    conectar = psycopg2.connect
    config = dict(dbname="financas_teste", user="postgres",
                  password=os.getenv("DB_PASSWORD"), host=os.getenv("DB_HOST", "localhost"),
                  port=os.getenv("DB_TEST_PORT", "5432"), connect_timeout=5)
    schema = "teste_" + uuid4().hex
    controle = conectar(**config)
    controle.autocommit = True

    def abrir(**kwargs):
        # Ignora inclusive o nome do banco de produção usado pelas rotas.
        return conectar(**config, options=f"-c search_path={schema}")

    try:
        with controle.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {schema}")
        monkeypatch.setattr(psycopg2, "connect", abrir)
        yield
    finally:
        try:
            with controle.cursor() as cur:
                cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        finally:
            controle.close()


@pytest.fixture
def web(monkeypatch):
    monkeypatch.setitem(app_web.app.config, "TESTING", True)
    return app_web.app.test_client()


def chamar(metodo, caminho, dados=None, esperado=200):
    """Requisição ASGI local, sem servidor HTTP nem pacotes adicionais."""
    mensagens = []
    corpo = json.dumps(dados).encode() if dados is not None else b""

    async def receber():
        return {"type": "http.request", "body": corpo, "more_body": False}

    async def enviar(mensagem):
        mensagens.append(mensagem)

    escopo = {
        "type": "http", "method": metodo, "path": caminho,
        "scheme": "http", "http_version": "1.1", "query_string": b"",
        "root_path": "", "headers": [(b"content-type", b"application/json")],
    }
    asyncio.run(api.app(escopo, receber, enviar))
    resposta = json.loads(b"".join(m.get("body", b"") for m in mensagens))
    assert mensagens[0]["status"] == esperado, resposta
    return resposta


def lancamento(tipo="aporte", valor="12.34", categoria="teste"):
    return {"tipo": tipo, "categoria": categoria, "valor": valor}


def test_api_ciclo_completo():
    assert chamar("GET", "/transacoes") == []
    criado = chamar("POST", "/transacoes", lancamento())
    assert criado["id"] > 0
    assert chamar("GET", "/transacoes") == [criado]
    assert chamar("GET", "/saldo")["saldo"] == 12.34
    url = f"/transacoes/{criado['id']}"
    chamar("PUT", url, lancamento("despesa", "15.60", "mercado"))
    item, = chamar("GET", "/transacoes")
    assert (item["tipo"], item["categoria"], item["valor"]) == ("despesa", "mercado", 15.6)
    assert chamar("GET", "/saldo")["saldo"] == 0
    chamar("DELETE", url)
    assert chamar("GET", "/transacoes") == []


@pytest.mark.parametrize("metodo", ["DELETE", "PUT"])
def test_api_id_inexistente(metodo):
    dados = lancamento() if metodo == "PUT" else None
    chamar(metodo, "/transacoes/999", dados, esperado=404)


@pytest.mark.parametrize("campo,valor", [
    ("tipo", "outro"), ("categoria", ""), ("valor", "0"),
    ("valor", "-10"), ("valor", "1.234"), ("valor", "abc"),
])
def test_api_rejeita_entrada_invalida(campo, valor):
    chamar("POST", "/transacoes", {**lancamento(), campo: valor}, esperado=422)
    assert chamar("GET", "/transacoes") == []


def test_resumo_e_metas_nas_duas_interfaces(web):
    for tipo, valor in [("receita", "5000"), ("despesa", "1500"), ("aporte", "2000")]:
        chamar("POST", "/transacoes", lancamento(tipo, valor))
    mes, = chamar("GET", "/resumo-mensal")
    assert mes["saldo_mes"] == 3500
    assert mes["sobrou_em_caixa"] == 1500
    assert chamar("GET", "/metas")[0] == {"meta": 100000, "pct": 2, "falta": 98000}
    for rota, texto in [("/", "2.000,00"), ("/resumo_mensal", "1500.00"), ("/metas", "98000")]:
        pagina = web.get(rota)
        assert pagina.status_code == 200
        assert texto in pagina.text


def test_formulario_de_edicao(web):
    item = chamar("POST", "/transacoes", lancamento())
    pagina = web.get(f"/editar/{item['id']}")
    assert pagina.status_code == 200
    for campo in ("tipo", "categoria", "valor"):
        assert f'name="{campo}"' in pagina.text
    assert re.search(r'<option\s+value="aporte"\s+selected', pagina.text)
    assert 'value="12.34"' in pagina.text
    assert "<<input" not in pagina.text, "Remova o < extra em templates/editar.html"


def test_flask_cadastro_edicao_exclusao(web):
    resposta = web.post("/registrar", data=lancamento(valor="1.234,56"))
    assert resposta.status_code == 302
    item, = chamar("GET", "/transacoes")
    assert item["valor"] == 1234.56
    codigo = item["id"]
    editar = f"/editar/{codigo}"
    assert web.post(editar, data=lancamento(valor="1234.56")).status_code == 302
    assert chamar("GET", "/saldo")["saldo"] == 1234.56
    assert web.post(editar, data=lancamento("receita", "10,25", "extra")).status_code == 302
    item, = chamar("GET", "/transacoes")
    assert (item["tipo"], item["valor"], item["categoria"]) == ("receita", 10.25, "extra")
    assert web.post(f"/excluir/{codigo}").status_code == 302
    assert chamar("GET", "/transacoes") == []


@pytest.mark.parametrize("metodo,rota", [
    ("GET", "/editar/999"), ("POST", "/editar/999"), ("POST", "/excluir/999"),
])
def test_flask_id_inexistente(web, metodo, rota):
    assert web.open(rota, method=metodo, data=lancamento()).status_code == 404


@pytest.mark.parametrize("campo,valor", [
    ("tipo", "outro"), ("categoria", "  "), ("valor", ""),
    ("valor", "0"), ("valor", "-1"), ("valor", "1,234"),
])
def test_flask_dados_invalidos_nao_alteram_banco(web, campo, valor):
    original = chamar("POST", "/transacoes", lancamento())
    dados = {**lancamento(), campo: valor}
    for rota in ["/registrar", f"/editar/{original['id']}"]:
        assert web.post(rota, data=dados).status_code == 400
    assert chamar("GET", "/transacoes") == [original]


def test_simulador_recebe_saldo_e_taxa(web):
    chamar("POST", "/transacoes", lancamento())
    pagina = web.get("/simular")
    assert pagina.status_code == 200
    for campo, esperado in [("saldo", Decimal("12.34")), ("rendimento", RENDIMENTO_REAL_MENSAL)]:
        valor = re.search(rf"""data-{campo}=['"]([^'"]+)['"]""", pagina.text)
        assert valor and Decimal(valor.group(1)) == esperado


@pytest.mark.parametrize("aporte,esperado", [
    ("12.34", (8, 0.7, Decimal("98.72"))),
    ("12,34", (8, 0.7, Decimal("98.72"))),
    ("0", None),
])
def test_simulador_calcula_prazo(web, aporte, esperado):
    contexto = {}

    def capturar(sender, template, context, **kwargs):
        contexto.update(context)

    with template_rendered.connected_to(capturar, app_web.app):
        resposta = web.post("/simular", data={"aporte": aporte, "meta": "100"})
    assert resposta.status_code == 200
    assert contexto["calculado"] is True
    assert contexto["resultado"] == esperado


@pytest.mark.parametrize("aporte,meta", [("-1", "100"), ("abc", "100"), ("10", "0")])
def test_simulador_rejeita_entrada_invalida(web, aporte, meta):
    assert web.post("/simular", data={"aporte": aporte, "meta": meta}).status_code == 400
