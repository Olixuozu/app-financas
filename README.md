# App de Finanças

Registre receitas, despesas e aportes, acompanhe suas metas e simule quanto tempo falta para cada uma — com rendimento real de 6,66% ao ano.

## Funcionalidades

- Registrar transações (receita, despesa e aporte)
- Saldo investido e totais por categoria
- Resumo mensal: receitas, despesas, aportes, saldo do mês e o que sobrou em caixa
- Metas de patrimônio: R$100 mil, R$250 mil, R$500 mil, R$1 milhão e R$5,5 milhões
- Simulador com gráfico: quanto tempo falta para a meta, com aporte mensal
- Interface web (Flask) e API REST (FastAPI)

## Tecnologias

- Python
- PostgreSQL — banco de dados
- Flask — interface web
- FastAPI — API REST
- Matplotlib — gráfico do simulador
- Pytest — testes automatizados
- python-dotenv — variáveis de ambiente (`.env`)
- Docker — app e banco em containers

## Como rodar

### 1. Instale as dependências

```bash
pip install flask matplotlib pytest fastapi uvicorn psycopg2-binary python-dotenv
```

### 2. Crie o banco de dados

No PostgreSQL, crie o banco `financas`.

### 3. Configure a senha

Crie um arquivo `.env` na pasta do projeto:

```
DB_PASSWORD=sua_senha_aqui
```

### 4. Rode o app

Terminal:

```bash
python app.py
```

Web (abre em http://127.0.0.1:5000):

```bash
python app_web.py
```

API (documentação em http://127.0.0.1:8000/docs):

```bash
python -m uvicorn api:app --reload
```

## Como rodar com Docker

Com o Docker, não precisa instalar o PostgreSQL nem criar o banco manualmente — o Docker sobe o app e o banco juntos.

### 1. Configure a senha

Crie um arquivo `.env` na pasta do projeto:

```
DB_PASSWORD=sua_senha_aqui
```

### 2. Suba os containers

```bash
docker compose up --build
```

### 3. Abra o app

Web (abre em http://localhost:5000):

```
http://localhost:5000
```

Para parar os containers:

```bash
docker compose down
```

## Endpoints da API

- `GET /saldo` — saldo investido
- `GET /transacoes` — lista todas as transações
- `POST /transacoes` — cria uma transação
- `PUT /transacoes/{id}` — edita uma transação
- `DELETE /transacoes/{id}` — exclui uma transação
- `GET /metas` — progresso das metas
- `GET /resumo-mensal` — resumo por mês

## Testes

```bash
pytest
```

## Estrutura do projeto

- `app.py` — versão de terminal
- `app_web.py` — versão web (Flask)
- `api.py` — API REST (FastAPI)
- `test_app.py` — testes
- `templates/` — páginas HTML
- `static/` — CSS
- `Dockerfile` — imagem do app
- `docker-compose.yml` — app + banco PostgreSQL
- `requirements.txt` — dependências Python

## Observação

Os dados ficam no banco PostgreSQL `financas`, que não vai para o GitHub. A senha fica no arquivo `.env`, que também não vai para o GitHub. Quem baixar o projeto cria o próprio banco e o próprio `.env`. No Docker, o banco é criado automaticamente e os dados ficam no volume `pgdata`.
