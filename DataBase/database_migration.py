import sqlite3
import os
from config import cfg

def init_migrations_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            migration TEXT PRIMARY KEY
        )
    """)

def get_applied_migrations(cursor):
    cursor.execute("SELECT migration FROM schema_migrations")
    return {row[0] for row in cursor.fetchall()}

def apply_migration(cursor, filename, content):
    print(f"Führe Migration aus: {filename}")
    cursor.executescript(content)
    cursor.execute("INSERT INTO schema_migrations (migration) VALUES (?)", (filename,))

def run_migrations():
    conn = sqlite3.connect(cfg.database)
    cursor = conn.cursor()

    init_migrations_table(cursor)
    applied_migrations = get_applied_migrations(cursor)

    for filename in sorted(os.listdir(cfg.migrations_path)):
        if filename.endswith(".sql") and filename not in applied_migrations:
            path = os.path.join(cfg.migrations_path, filename)
            with open(path, "r", encoding="utf-8") as file:
                sql = file.read()
                apply_migration(cursor, filename, sql)

    conn.commit()
    conn.close()
    print("Alle Migrationen wurden angewendet.")
