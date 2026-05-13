import sqlite3
from pathlib import Path
import pandas as pd
from config import cfg, DatabaseTabellen


def _connect(row_factory: bool = False):
    conn = sqlite3.connect(cfg.database)
    if row_factory:
        conn.row_factory = sqlite3.Row
    return conn


def _to_datetime_series(df: pd.DataFrame, col: str) -> pd.DataFrame:
    if col in df.columns and not df.empty:
        df[col] = pd.to_datetime(df[col])
    return df


def _clean_text(value: str) -> str:
    return str(value).strip()


def fetch_konto_dataframe() -> pd.DataFrame:
    conn = _connect()
    try:
        query = f"""
            SELECT
                Datum AS 'Datum',
                Betrag_EUR AS 'Betrag EUR',
                Raw_Text AS 'Datum Erläuterung'
            FROM {DatabaseTabellen.KONTO.value}
            ORDER BY Datum
        """
        try:
            df = pd.read_sql_query(query, conn)
            return _to_datetime_series(df, "Datum")
        except Exception:
            return pd.DataFrame(columns=["Datum", "Betrag EUR", "Datum Erläuterung"])
    finally:
        conn.close()


def fetch_ausgaben_dataframe() -> pd.DataFrame:
    conn = _connect()
    try:
        query = f"""
            SELECT
                Datum AS 'Datum',
                Betrag_EUR AS 'Betrag EUR',
                Raw_Text AS 'Datum Erläuterung',
                Tag,
                Subtag
            FROM {DatabaseTabellen.AUSGABEN.value}
            ORDER BY Datum
        """
        try:
            df = pd.read_sql_query(query, conn)
            return _to_datetime_series(df, "Datum")
        except Exception:
            return pd.DataFrame(
                columns=["Datum", "Betrag EUR", "Datum Erläuterung", "Tag", "Subtag"]
            )
    finally:
        conn.close()


def fetch_extracted_files_dataframe() -> pd.DataFrame:
    conn = _connect()
    try:
        query = f"SELECT Files FROM {DatabaseTabellen.EXTRACTED_FILES.value}"
        try:
            return pd.read_sql_query(query, conn)
        except Exception:
            return pd.DataFrame(columns=["Files"])
    finally:
        conn.close()


def save_dashboard_data(
    df_konto: pd.DataFrame, df_ausgaben: pd.DataFrame, df_extracted: pd.DataFrame
):
    conn = _connect()
    cursor = conn.cursor()
    try:
        cursor.execute(f"DELETE FROM {DatabaseTabellen.KONTO.value}")
        cursor.execute(f"DELETE FROM {DatabaseTabellen.AUSGABEN.value}")
        cursor.execute(f"DELETE FROM {DatabaseTabellen.EXTRACTED_FILES.value}")

        if not df_konto.empty:
            rows = [
                (
                    str(row["Datum Erläuterung"]),
                    float(row["Betrag EUR"]),
                    pd.to_datetime(row["Datum"]).isoformat(),
                )
                for _, row in df_konto.iterrows()
            ]
            cursor.executemany(
                f"INSERT INTO {DatabaseTabellen.KONTO.value} (Raw_Text, Betrag_EUR, Datum) VALUES (?, ?, ?)",
                rows,
            )

        if not df_ausgaben.empty:
            rows = [
                (
                    str(row["Datum Erläuterung"]),
                    float(row["Betrag EUR"]),
                    pd.to_datetime(row["Datum"]).isoformat(),
                    str(row.get("Tag", "Sonstiges")),
                    str(row.get("Subtag", row["Datum Erläuterung"])),
                )
                for _, row in df_ausgaben.iterrows()
            ]
            cursor.executemany(
                f"INSERT INTO {DatabaseTabellen.AUSGABEN.value} (Raw_Text, Betrag_EUR, Datum, Tag, Subtag) VALUES (?, ?, ?, ?, ?)",
                rows,
            )

        if not df_extracted.empty and "Files" in df_extracted.columns:
            files = [(str(v),) for v in df_extracted["Files"].dropna().tolist()]
            cursor.executemany(
                f"INSERT INTO {DatabaseTabellen.EXTRACTED_FILES.value} (Files) VALUES (?)",
                files,
            )

        conn.commit()
    finally:
        conn.close()


def save_ausgaben_dataframe(df_ausgaben: pd.DataFrame):
    current_konto = fetch_konto_dataframe()
    current_extracted = fetch_extracted_files_dataframe()
    save_dashboard_data(current_konto, df_ausgaben, current_extracted)


def delete_dashboard_transactions(df_rows: pd.DataFrame) -> dict[str, int]:
    required_columns = ["Datum", "Betrag EUR", "Datum Erläuterung"]
    if df_rows.empty or any(column not in df_rows.columns for column in required_columns):
        return {"konto": 0, "ausgaben": 0}

    normalized_rows = []
    unique_keys: set[tuple[str, float, str]] = set()
    for _, row in df_rows[required_columns].drop_duplicates().iterrows():
        normalized_key = (
            pd.to_datetime(row["Datum"]).isoformat(),
            round(float(row["Betrag EUR"]), 2),
            _clean_text(row["Datum Erläuterung"]),
        )
        if normalized_key in unique_keys:
            continue
        unique_keys.add(normalized_key)
        normalized_rows.append(normalized_key)

    if not normalized_rows:
        return {"konto": 0, "ausgaben": 0}

    conn = _connect()
    cursor = conn.cursor()
    deleted = {"konto": 0, "ausgaben": 0}
    try:
        for date_value, amount_value, text_value in normalized_rows:
            cursor.execute(
                f"DELETE FROM {DatabaseTabellen.KONTO.value} WHERE Datum = ? AND Betrag_EUR = ? AND Raw_Text = ?",
                (date_value, amount_value, text_value),
            )
            deleted["konto"] += max(cursor.rowcount, 0)

            cursor.execute(
                f"DELETE FROM {DatabaseTabellen.AUSGABEN.value} WHERE Datum = ? AND Betrag_EUR = ? AND Raw_Text = ?",
                (date_value, amount_value, text_value),
            )
            deleted["ausgaben"] += max(cursor.rowcount, 0)

        conn.commit()
        return deleted
    finally:
        conn.close()


def create_tag(tag: str) -> str | None:
    tag = _clean_text(tag)
    if not tag:
        return None

    conn = _connect(row_factory=True)
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"SELECT Tag FROM {DatabaseTabellen.TAGS.value} WHERE lower(Tag) = lower(?) LIMIT 1",
            (tag,),
        )
        row = cursor.fetchone()
        if row:
            return str(row["Tag"])
    except sqlite3.Error:
        pass
    finally:
        conn.close()

    conn = _connect()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"INSERT OR IGNORE INTO {DatabaseTabellen.TAGS.value} (Tag) VALUES (?)",
            (tag,),
        )
        conn.commit()
    except sqlite3.Error:
        return tag
    finally:
        conn.close()

    return tag


def fetch_tags() -> list[str]:
    conn = _connect(row_factory=True)
    cursor = conn.cursor()
    tags: list[str] = []
    try:
        cursor.execute(
            f"SELECT Tag FROM {DatabaseTabellen.TAGS.value} ORDER BY lower(Tag)"
        )
        rows = cursor.fetchall()
        tags = [str(row["Tag"]) for row in rows if _clean_text(row["Tag"])]
    except sqlite3.Error:
        tags = []
    finally:
        conn.close()

    if "Sonstiges" not in tags:
        tags.append("Sonstiges")

    unique_tags = {_clean_text(tag) for tag in tags if _clean_text(tag)}
    return sorted(unique_tags, key=lambda item: (item.casefold() == "sonstiges", item.casefold()))


def fetch_tag_rules() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {tag: [] for tag in fetch_tags()}

    conn = _connect(row_factory=True)
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"SELECT Tag, Keyword FROM {DatabaseTabellen.TAG_RULES.value} ORDER BY lower(Tag), length(Keyword) DESC, lower(Keyword)"
        )
        rows = cursor.fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        conn.close()

    for row in rows:
        tag = _clean_text(row["Tag"])
        keyword = _clean_text(row["Keyword"])
        if not tag or not keyword:
            continue
        result.setdefault(tag, []).append(keyword)

    if not result:
        return {"Sonstiges": []}
    return result


def fetch_tag_rule_rows() -> list[dict]:
    conn = _connect(row_factory=True)
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"SELECT Tag, Keyword FROM {DatabaseTabellen.TAG_RULES.value} ORDER BY lower(Tag), lower(Keyword)"
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def add_tag_rule_keyword(tag: str, keyword: str):
    tag = create_tag(tag)
    keyword = _clean_text(keyword)
    if not tag or not keyword:
        return

    conn = _connect(row_factory=True)
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"SELECT Tag, Keyword FROM {DatabaseTabellen.TAG_RULES.value} WHERE lower(Tag) = lower(?) AND lower(Keyword) = lower(?) LIMIT 1",
            (tag, keyword),
        )
        row = cursor.fetchone()
        if row:
            return

        conn.close()
        conn = _connect()
        cursor = conn.cursor()
        cursor.execute(
            f"INSERT OR IGNORE INTO {DatabaseTabellen.TAG_RULES.value} (Tag, Keyword) VALUES (?, ?)",
            (tag, keyword),
        )
        conn.commit()
    finally:
        conn.close()


def bootstrap_dashboard_data_from_csv(path: str, mode: str = "prod") -> bool:
    konto_path = Path(path) / f"{mode}Konto.csv"
    ausgaben_path = Path(path) / f"{mode}Ausgaben.csv"
    extracted_path = Path(path) / f"{mode}Extracted_Files.csv"

    if not konto_path.exists() or not ausgaben_path.exists() or not extracted_path.exists():
        return False

    df_konto = pd.read_csv(konto_path)
    df_ausgaben = pd.read_csv(ausgaben_path)
    df_extracted = pd.read_csv(extracted_path)

    if "Datum" in df_konto.columns:
        df_konto["Datum"] = pd.to_datetime(df_konto["Datum"])
    if "Datum" in df_ausgaben.columns:
        df_ausgaben["Datum"] = pd.to_datetime(df_ausgaben["Datum"])

    save_dashboard_data(df_konto, df_ausgaben, df_extracted)
    return True


def export_dashboard_data_to_csv(path: str, mode: str = "prod"):
    out_dir = Path(path)
    out_dir.mkdir(parents=True, exist_ok=True)

    df_konto = fetch_konto_dataframe()
    df_ausgaben = fetch_ausgaben_dataframe()
    df_extracted = fetch_extracted_files_dataframe()

    df_konto.to_csv(out_dir / f"{mode}Konto.csv", index=False)
    df_ausgaben.to_csv(out_dir / f"{mode}Ausgaben.csv", index=False)
    df_extracted.to_csv(out_dir / f"{mode}Extracted_Files.csv", index=False)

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
    conn = _connect(row_factory=True)
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_TYPES.value} WHERE Umlegbar = ?",
            (int(is_umlegbar),),
        )
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{DatabaseTabellen.NEBENKOSTEN_TYPES.value}': {e}")
        return []
    finally:
        conn.close()

def fetch_nebenkosten_umlagen(year:int, is_umlegbar:bool):
    conn = _connect(row_factory=True)
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} WHERE Umlegbar = ? AND Jahr = ?",
            (int(is_umlegbar), year),
        )
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{DatabaseTabellen.NEBENKOSTEN_UMLAGE.value}': {e}")
        return []
    finally:
        conn.close()


def fetch_nebenkosten_umlagen_all(is_umlegbar: bool | None = None):
    conn = _connect(row_factory=True)
    cursor = conn.cursor()

    try:
        if is_umlegbar is None:
            cursor.execute(
                f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} ORDER BY Jahr, Position"
            )
        else:
            cursor.execute(
                f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} WHERE Umlegbar = ? ORDER BY Jahr, Position",
                (int(is_umlegbar),),
            )
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{DatabaseTabellen.NEBENKOSTEN_UMLAGE.value}': {e}")
        return []
    finally:
        conn.close()

def fetch_nebenkosten_zahlung(year:int):
    conn = _connect(row_factory=True)
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"SELECT * FROM {DatabaseTabellen.NEBENKOSTEN_ZAHLUNG.value} WHERE Jahr = ?",
            (year,),
        )
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        return result
    except sqlite3.Error as e:
        print(f"Fehler beim Abrufen aus Tabelle '{DatabaseTabellen.NEBENKOSTEN_ZAHLUNG.value}': {e}")
        return []
    finally:
        conn.close()


def clear_nebenkosten_umlagen_for_year(year: int, is_umlegbar: bool | None = None):
    conn = _connect()
    cursor = conn.cursor()
    try:
        if is_umlegbar is None:
            cursor.execute(
                f"DELETE FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} WHERE Jahr = ?",
                (year,),
            )
        else:
            cursor.execute(
                f"DELETE FROM {DatabaseTabellen.NEBENKOSTEN_UMLAGE.value} WHERE Jahr = ? AND Umlegbar = ?",
                (year, int(is_umlegbar)),
            )
        conn.commit()
    finally:
        conn.close()


def clear_nebenkosten_zahlung_for_year(year: int):
    conn = _connect()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"DELETE FROM {DatabaseTabellen.NEBENKOSTEN_ZAHLUNG.value} WHERE Jahr = ?",
            (year,),
        )
        conn.commit()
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
    conn = _connect()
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
