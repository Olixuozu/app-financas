caminho = r"C:\Users\Usuario\Documents\Vscode\Estudos\api.py"
with open(caminho, encoding="utf-8") as f:
    linhas = f.readlines()

linhas[47] = "    " + linhas[47].lstrip()

with open(caminho, "w", encoding="utf-8") as f:
    f.writelines(linhas)

print("Linha 48 ajustada para 4 espaços.")