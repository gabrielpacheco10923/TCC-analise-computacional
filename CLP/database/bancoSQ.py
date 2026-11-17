import sqlite3

conexao = sqlite3.connect("CLP/database/inspecoes.db")

cursor = conexao.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS inspecoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora TEXT,
    classificacao TEXT,
    nivel_cor REAL,
    resultado TEXT
)
""")

conexao.commit()
conexao.close()


def salvar_inspecao(classificacao, nivel_cor, resultado):
    conexao = sqlite3.connect("CLP/database/inspecoes.db")
    cursor = conexao.cursor()

    cursor.execute("""
    INSERT INTO inspecoes (data_hora, classificacao, nivel_cor, resultado)
    VALUES (datetime('now', 'localtime'), ?, ?, ?)
    """, (classificacao, nivel_cor, resultado))

    conexao.commit()
    conexao.close()


salvar_inspecao("B", 0.78, "Reprovado")

conexao = sqlite3.connect("CLP/database/inspecoes.db")
cursor = conexao.cursor()

cursor.execute("SELECT * FROM inspecoes")

print(cursor.fetchall())

conexao.close()