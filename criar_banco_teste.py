import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(
    dbname="postgres",
    user="postgres",
    password=os.environ.get("DB_PASSWORD"),
    host=os.environ.get("DB_HOST", "localhost"),
    port="5432",
)
conn.autocommit = True
cur = conn.cursor()
cur.execute("CREATE DATABASE financas_teste")
cur.close()
conn.close()
print("Banco financas_teste criado.")