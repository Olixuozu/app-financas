from app import conectar

conn = conectar()
cur = conn.cursor()
cur.execute("ALTER TABLE transacoes ALTER COLUMN valor TYPE NUMERIC(15, 2)")
conn.commit()
conn.close()
print("Coluna valor migrada para NUMERIC(15, 2).")