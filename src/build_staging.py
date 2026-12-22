import sqlite3
from pathlib import Path

with sqlite3.connect("data/sap.db") as conn:
    for archivo in sorted(Path("sql").glob("*.sql")):
        conn.executescript(archivo.read_text(encoding="utf-8"))
        print("Aplicado:", archivo.name)