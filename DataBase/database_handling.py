import sqlite3
from config import cfg, DatabaseTabellen

def upsert_nebenkosten_types(position:str, umlegbar:bool):
    data = {"Position": position, "Umlegbar":umlegbar}
    insert_or_update(
        DatabaseTabellen.NEBENKOSTEN_TYPES,
        data,
        ["Position"]
        )


def fetch_nebenkosten_types(is_umlegbar:bool):
    """
    Holt alle Datensätze aus der angegebenen Tabelle und gibt sie als Liste von Dictionaries zurück.

    :param db_path: Pfad zur SQLite-Datenbank.
    :param table: Tabellenname.
    :return: Liste von Dictionaries (jede Zeile ist ein Dict mit Spaltennamen als Keys).
    """
    conn = sqlite3.connect(cfg.database)
    conn.row_factory = sqlite3.Row  
    cursor = conn.cursor()

    try:
        cursor.execute(f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_TYPES.value} WHERE Umlegbar = {is_umlegbar}")
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{table}': {e}")
        return []
    finally:
        conn.close()

def fetch_nebenkosten_umlagen(year:int, is_umlegbar:bool):
    conn = sqlite3.connect(cfg.database)
    conn.row_factory = sqlite3.Row  
    cursor = conn.cursor()

    try:
        cursor.execute(f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} WHERE Umlegbar = {is_umlegbar} AND Jahr = {year}")
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{table}': {e}")
        return []
    finally:
        conn.close()

def fetch_nebenkosten_zahlung(year:int):
    conn = sqlite3.connect(cfg.database)
    conn.row_factory = sqlite3.Row  
    cursor = conn.cursor()

    try:
        cursor.execute(f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_ZAHLUNG.value} WHERE Jahr = {year}")
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{table}': {e}")
        return []
    finally:
        conn.close()

def insert_or_update(table:DatabaseTabellen, data:dict, unique_fields:list[str]):
    """
    Fügt Daten in die Tabelle ein oder aktualisiert sie, wenn bereits ein Datensatz mit denselben unique_fields vorhanden ist.

    :param db_path: Pfad zur SQLite-Datenbank.
    :param table: Tabellenname.
    :param data: Dictionary mit Spaltennamen und Werten.
    :param unique_fields: Liste der Spalten, die einen Datensatz eindeutig identifizieren.
    """
    conn = sqlite3.connect(cfg.database)
    cursor = conn.cursor()

    # WHERE-Bedingung zum Finden eines vorhandenen Eintrags
    where_clause = " AND ".join([f"{key} = ?" for key in unique_fields])
    where_values = tuple(data[key] for key in unique_fields)

    # Prüfen, ob der Datensatz existiert
    cursor.execute(f"SELECT 1 FROM {table.value} WHERE {where_clause} LIMIT 1", where_values)
    exists = cursor.fetchone()

    if exists:
        # UPDATE vorbereiten (alle Spalten außer den unique_fields)
        update_fields = [key for key in data.keys() if key not in unique_fields]
        set_clause = ", ".join([f"{key} = ?" for key in update_fields])
        update_values = tuple(data[key] for key in update_fields)
        query = f"UPDATE {table.value} SET {set_clause} WHERE {where_clause}"
        cursor.execute(query, update_values + where_values)
        print(f"Datensatz in '{table.value}' aktualisiert: {data}")
    else:
        # INSERT ausführen
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['?'] * len(data))
        values = tuple(data.values())
        cursor.execute(f"INSERT INTO {table.value} ({columns}) VALUES ({placeholders})", values)
        print(f"Datensatz in '{table.value}' eingefügt: {data}")

    conn.commit()
    conn.close()
