# App de Finanças Pessoais

App para acompanhar o patrimônio, registrar transações e simular quanto tempo falta para bater uma meta de investimento.

## Funcionalidades

- Registrar transações (receita, despesa e aporte)
- Ver o resumo: patrimônio investido, entradas, saídas e gastos por categoria
- Metas de investimento (R$ 100 mil, R$ 250 mil, R$ 500 mil, R$ 1 milhão e R$ 5,5 milhões) com barra de progresso
- Resumo mensal: receitas, despesas, aportes, saldo do mês e o que sobrou em caixa
- Simulador: calcula em quantos meses você chega na meta, com slider e gráfico
- Editar e excluir transações
- Versão no terminal e versão web

## Tecnologias

- Python
- SQLite (banco de dados)
- Flask (versão web)
- HTML, CSS e JavaScript (versão web)
- Chart.js (gráfico do simulador)
- Matplotlib (gráfico no terminal)
- Pytest (testes)

## Como rodar

### 1. Instalar as dependências

    pip install flask matplotlib pytest

### 2. Versão no terminal

    python app.py

### 3. Versão web

    python app_web.py

Depois abre no navegador: http://127.0.0.1:5000

## Testes

    pytest

## Estrutura do projeto

    app.py             # versão no terminal
    app_web.py         # versão web (Flask)
    templates/         # páginas HTML da versão web
    static/            # CSS da versão web
    test_app.py        # testes

## Observação

Os dados ficam no arquivo `financas.db`, que não vai para o GitHub. Quem baixar o projeto começa com o banco vazio.