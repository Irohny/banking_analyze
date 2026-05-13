import json

import numpy as np
import pandas as pd
import streamlit as st

import DataBase.database_handling as dh
import utils as ut
from config import DatabaseTabellen


MONTHS = [
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]
COST_COLUMNS = ["Abrechnungsposition", "Betrag Wohnung [€]"]
PAYMENT_COLUMNS = ["Monat", "Miete", "Nebenkosten", "Hausgeld"]


def _to_float(value) -> float:
    try:
        if pd.isna(value):
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def _clean_text(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _normalize_cost_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=COST_COLUMNS)

    normalized = df.copy(deep=True)
    if "Abrechnungsposition" not in normalized.columns:
        normalized["Abrechnungsposition"] = ""
    if "Betrag Wohnung [€]" not in normalized.columns:
        normalized["Betrag Wohnung [€]"] = 0.0

    normalized = normalized[COST_COLUMNS]
    normalized["Abrechnungsposition"] = normalized["Abrechnungsposition"].map(_clean_text)
    normalized["Betrag Wohnung [€]"] = normalized["Betrag Wohnung [€]"].map(_to_float)
    return normalized


def _normalize_payment_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        normalized = pd.DataFrame({"Monat": MONTHS})
        for col in PAYMENT_COLUMNS[1:]:
            normalized[col] = 0.0
        return normalized

    normalized = df.copy(deep=True)
    for col in PAYMENT_COLUMNS:
        if col not in normalized.columns:
            normalized[col] = 0.0 if col != "Monat" else ""

    normalized = normalized[PAYMENT_COLUMNS]
    normalized["Monat"] = normalized["Monat"].map(_clean_text)
    for col in PAYMENT_COLUMNS[1:]:
        normalized[col] = normalized[col].map(_to_float)
    return normalized


def _non_empty_positions(df: pd.DataFrame) -> list[str]:
    normalized = _normalize_cost_frame(df)
    return [pos for pos in normalized["Abrechnungsposition"].tolist() if pos]


def _build_cost_frame(type_rows: list[dict], umlage_rows: list[dict]) -> pd.DataFrame:
    amounts: dict[str, float] = {}

    for row in type_rows:
        position = _clean_text(row.get("Position"))
        if position:
            amounts[position] = 0.0

    for row in umlage_rows:
        position = _clean_text(row.get("Position"))
        if position:
            amounts[position] = _to_float(row.get("Betrag_EUR"))

    if not amounts:
        return pd.DataFrame(columns=COST_COLUMNS)

    return pd.DataFrame(
        {
            "Abrechnungsposition": list(amounts.keys()),
            "Betrag Wohnung [€]": list(amounts.values()),
        }
    )


def _build_payment_frame(year: int) -> pd.DataFrame:
    df_miete = pd.DataFrame({"Monat": MONTHS})
    df_miete["Miete"] = 0.0
    df_miete["Nebenkosten"] = 0.0
    df_miete["Hausgeld"] = 0.0

    zahlungen = dh.fetch_nebenkosten_zahlung(year)
    if not zahlungen:
        return df_miete

    df_miete.set_index("Monat", inplace=True)
    for zahlung in zahlungen:
        zahlungsmonat = "Januar" if zahlung["Monat"] == "Janunar" else zahlung["Monat"]
        if zahlungsmonat not in df_miete.index:
            continue
        for key in ["Miete", "Nebenkosten", "Hausgeld"]:
            df_miete.at[zahlungsmonat, key] = _to_float(zahlung.get(key))
    df_miete.reset_index(inplace=True)
    return df_miete


def load_year_data(year: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df_umlegbar = _build_cost_frame(
        dh.fetch_nebenkosten_types(is_umlegbar=True),
        dh.fetch_nebenkosten_umlagen(year, True),
    )
    df_miete = _build_payment_frame(year)
    df_whg_cost = _build_cost_frame(
        dh.fetch_nebenkosten_types(is_umlegbar=False),
        dh.fetch_nebenkosten_umlagen(year, False),
    )
    return df_umlegbar, df_miete, df_whg_cost


def validate_inputs(
    df_umlegbar: pd.DataFrame, df_miete: pd.DataFrame, df_whg_cost: pd.DataFrame
) -> tuple[list[str], list[str]]:
    df_umlegbar = _normalize_cost_frame(df_umlegbar)
    df_miete = _normalize_payment_frame(df_miete)
    df_whg_cost = _normalize_cost_frame(df_whg_cost)

    errors: list[str] = []
    warnings: list[str] = []

    umlegbar_positions = (
        df_umlegbar["Abrechnungsposition"]
        .replace("", np.nan)
        .dropna()
        .tolist()
    )
    not_umlegbar_positions = (
        df_whg_cost["Abrechnungsposition"]
        .replace("", np.nan)
        .dropna()
        .tolist()
    )

    if pd.Series(umlegbar_positions).duplicated().any() or pd.Series(not_umlegbar_positions).duplicated().any():
        errors.append("Doppelte Abrechnungspositionen gefunden. Bitte Positionen eindeutig halten.")

    overlapping_positions = sorted(set(umlegbar_positions) & set(not_umlegbar_positions))
    if overlapping_positions:
        preview = ", ".join(overlapping_positions[:3])
        if len(overlapping_positions) > 3:
            preview += ", ..."
        errors.append(
            f"Positionen sind gleichzeitig umlagefähig und nicht umlagefähig: {preview}."
        )

    missing_positions = int(
        ((df_umlegbar["Abrechnungsposition"] == "") & (df_umlegbar["Betrag Wohnung [€]"] > 0)).sum()
        + ((df_whg_cost["Abrechnungsposition"] == "") & (df_whg_cost["Betrag Wohnung [€]"] > 0)).sum()
    )
    if missing_positions > 0:
        errors.append("Es gibt Kostenzeilen mit Betrag, aber ohne Abrechnungsposition.")

    for col in ["Miete", "Nebenkosten", "Hausgeld"]:
        if not df_miete.empty and _to_float(df_miete[col].min()) < 0:
            errors.append(f"Negative Werte in monatlichen Zahlungen gefunden ({col}).")

    for col_df, label in [
        (df_umlegbar, "umlagefähigen Kosten"),
        (df_whg_cost, "nicht umlagefähigen Kosten"),
    ]:
        if not col_df.empty and _to_float(col_df["Betrag Wohnung [€]"].min()) < 0:
            errors.append(f"Negative Werte in {label} gefunden.")

    if _to_float(df_miete["Nebenkosten"].sum()) == 0.0:
        warnings.append("Nebenkosten-Vorauszahlung ist 0, Abrechnung ist wahrscheinlich unvollständig.")

    if _to_float(df_umlegbar["Betrag Wohnung [€]"].sum()) == 0.0:
        warnings.append("Umlagefähige Kosten sind 0, bitte Eingaben prüfen.")

    return errors, warnings


def set_nk_draft(
    year: int,
    df_umlegbar: pd.DataFrame,
    df_miete: pd.DataFrame,
    df_whg_cost: pd.DataFrame,
):
    st.session_state["nk_draft_year"] = int(year)
    st.session_state["nk_draft_umlegbar"] = _normalize_cost_frame(df_umlegbar)
    st.session_state["nk_draft_miete"] = _normalize_payment_frame(df_miete)
    st.session_state["nk_draft_whg"] = _normalize_cost_frame(df_whg_cost)


def clear_nk_draft(year: int | None = None):
    if year is not None and st.session_state.get("nk_draft_year") not in (None, int(year)):
        return
    for key in ["nk_draft_year", "nk_draft_umlegbar", "nk_draft_miete", "nk_draft_whg"]:
        st.session_state.pop(key, None)


def get_nk_draft_or_defaults(
    year: int,
    df_umlegbar_default: pd.DataFrame,
    df_miete_default: pd.DataFrame,
    df_whg_default: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if st.session_state.get("nk_draft_year") == int(year):
        return (
            _normalize_cost_frame(st.session_state.get("nk_draft_umlegbar", df_umlegbar_default)),
            _normalize_payment_frame(st.session_state.get("nk_draft_miete", df_miete_default)),
            _normalize_cost_frame(st.session_state.get("nk_draft_whg", df_whg_default)),
        )
    return (
        _normalize_cost_frame(df_umlegbar_default),
        _normalize_payment_frame(df_miete_default),
        _normalize_cost_frame(df_whg_default),
    )


def bump_nk_editor_revision():
    st.session_state["nk_editor_revision"] = int(st.session_state.get("nk_editor_revision", 0)) + 1


def _sync_template_types(df_umlegbar: pd.DataFrame, df_whg_cost: pd.DataFrame):
    for position in _non_empty_positions(df_umlegbar):
        dh.upsert_nebenkosten_types(position=position, umlegbar=True)
    for position in _non_empty_positions(df_whg_cost):
        dh.upsert_nebenkosten_types(position=position, umlegbar=False)


def save_inputs(
    df_umlegbar: pd.DataFrame, df_miete: pd.DataFrame, df_whg_cost: pd.DataFrame, year: int
):
    df_umlegbar = _normalize_cost_frame(df_umlegbar)
    df_miete = _normalize_payment_frame(df_miete)
    df_whg_cost = _normalize_cost_frame(df_whg_cost)

    _sync_template_types(df_umlegbar, df_whg_cost)

    dh.clear_nebenkosten_umlagen_for_year(year, True)
    dh.clear_nebenkosten_umlagen_for_year(year, False)
    dh.clear_nebenkosten_zahlung_for_year(year)

    data_list = [
        {
            "Position": row["Abrechnungsposition"],
            "Betrag_EUR": _to_float(row["Betrag Wohnung [€]"]),
            "Jahr": int(year),
            "Umlegbar": True,
        }
        for _, row in df_umlegbar.iterrows()
        if row["Abrechnungsposition"] and _to_float(row["Betrag Wohnung [€]"]) > 0
    ]

    data_list.extend(
        [
            {
                "Position": row["Abrechnungsposition"],
                "Betrag_EUR": _to_float(row["Betrag Wohnung [€]"]),
                "Jahr": int(year),
                "Umlegbar": False,
            }
            for _, row in df_whg_cost.iterrows()
            if row["Abrechnungsposition"] and _to_float(row["Betrag Wohnung [€]"]) > 0
        ]
    )

    for data in data_list:
        dh.insert_or_update(DatabaseTabellen.NEBENKOSTEN_UMLAGE, data, ["Position", "Jahr"])

    mietdaten = [
        {
            "Monat": row["Monat"],
            "Miete": _to_float(row["Miete"]),
            "Nebenkosten": _to_float(row["Nebenkosten"]),
            "Hausgeld": _to_float(row["Hausgeld"]),
            "Jahr": int(year),
        }
        for _, row in df_miete.iterrows()
        if any(
            [
                _to_float(row["Miete"]) > 0,
                _to_float(row["Hausgeld"]) > 0,
                _to_float(row["Nebenkosten"]) > 0,
            ]
        )
    ]
    for data in mietdaten:
        dh.insert_or_update(DatabaseTabellen.NEBENKOSTEN_ZAHLUNG, data, ["Monat", "Jahr"])


def save_type_in_database(year: int) -> tuple[bool, str]:
    position = _clean_text(st.session_state.get("add_nebenkosten_typ", ""))
    umlegbar = bool(st.session_state.get("nebenkosten_type_umlegbar", True))

    if not position:
        return False, "Bitte zuerst eine neue Position eingeben."

    other_frame_key = "nk_draft_whg" if umlegbar else "nk_draft_umlegbar"
    other_positions = set(_non_empty_positions(st.session_state.get(other_frame_key, pd.DataFrame())))
    if position in other_positions:
        return False, "Die Position existiert bereits in der anderen Kostenkategorie."

    dh.upsert_nebenkosten_types(position=position, umlegbar=umlegbar)

    draft_key = "nk_draft_umlegbar" if umlegbar else "nk_draft_whg"
    draft_df = _normalize_cost_frame(st.session_state.get(draft_key, pd.DataFrame(columns=COST_COLUMNS)))
    if position not in draft_df["Abrechnungsposition"].tolist():
        draft_df.loc[len(draft_df)] = [position, 0.0]
    st.session_state[draft_key] = draft_df
    st.session_state["nk_draft_year"] = int(year)
    st.session_state["add_nebenkosten_typ"] = ""

    return True, f"Vorlage '{position}' wurde ergänzt."


def build_export_table(
    df_umlegbar: pd.DataFrame,
    df_whg_cost: pd.DataFrame,
    metrics: dict[str, float],
) -> pd.DataFrame:
    export_parts: list[pd.DataFrame] = []

    umlegbar = _normalize_cost_frame(df_umlegbar)
    umlegbar = umlegbar[umlegbar["Abrechnungsposition"] != ""]
    if not umlegbar.empty:
        export_parts.append(
            umlegbar.rename(columns={"Abrechnungsposition": "Position"}).assign(Kategorie="Umlagefähig")
        )

    whg_cost = _normalize_cost_frame(df_whg_cost)
    whg_cost = whg_cost[whg_cost["Abrechnungsposition"] != ""]
    if not whg_cost.empty:
        export_parts.append(
            whg_cost.rename(columns={"Abrechnungsposition": "Position"}).assign(Kategorie="Nicht umlagefähig")
        )

    summary = pd.DataFrame(
        [
            {"Kategorie": "Kennzahl", "Position": key, "Betrag Wohnung [€]": round(value, 2)}
            for key, value in metrics.items()
        ]
    )
    export_parts.append(summary)

    return pd.concat(export_parts, ignore_index=True)


def build_export_payload(
    year: int,
    df_umlegbar: pd.DataFrame,
    df_miete: pd.DataFrame,
    df_whg_cost: pd.DataFrame,
    metrics: dict[str, float],
) -> bytes:
    payload = {
        "jahr": int(year),
        "zahlungen": _normalize_payment_frame(df_miete).to_dict(orient="records"),
        "umlagefaehige_kosten": _normalize_cost_frame(df_umlegbar).to_dict(orient="records"),
        "nicht_umlagefaehige_kosten": _normalize_cost_frame(df_whg_cost).to_dict(orient="records"),
        "kennzahlen": {key: round(value, 2) for key, value in metrics.items()},
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def build_latex_export(export_df: pd.DataFrame) -> bytes:
    return export_df.to_latex(index=False, float_format="%.2f").encode("utf-8")


def render_validation_block(errors: list[str], warnings: list[str]):
    cols = st.columns(3)
    cols[0].metric("Fehler", len(errors))
    cols[1].metric("Warnungen", len(warnings))
    cols[2].metric("Status", "Blockiert" if errors else "OK")

    for err in errors:
        st.error(err)
    for warning in warnings:
        st.warning(warning)
    if not errors and not warnings:
        st.success("Plausibilitätsprüfung ohne Befund.")


def render_flash_message():
    flash = st.session_state.pop("nk_flash", None)
    if not flash:
        return
    level = flash.get("level", "info")
    message = flash.get("message", "")
    getattr(st, level, st.info)(message)


def set_flash_message(level: str, message: str):
    st.session_state["nk_flash"] = {"level": level, "message": message}


def has_meaningful_data(df_umlegbar: pd.DataFrame, df_miete: pd.DataFrame, df_whg_cost: pd.DataFrame) -> bool:
    return any(
        [
            _to_float(_normalize_cost_frame(df_umlegbar)["Betrag Wohnung [€]"].sum()) > 0,
            _to_float(_normalize_cost_frame(df_whg_cost)["Betrag Wohnung [€]"].sum()) > 0,
            _to_float(_normalize_payment_frame(df_miete)["Miete"].sum()) > 0,
            _to_float(_normalize_payment_frame(df_miete)["Nebenkosten"].sum()) > 0,
            _to_float(_normalize_payment_frame(df_miete)["Hausgeld"].sum()) > 0,
        ]
    )


def get_mieter_nk_metric(balance: float) -> tuple[str, float, str]:
    help_text = (
        "Differenz aus Nebenkosten-Vorauszahlung und umlagefähigen Kosten. "
        "Positiv bedeutet Erstattung an den Mieter, negativ bedeutet Nachzahlung durch den Mieter."
    )
    if balance > 0:
        return "Mieter erhält zurück [€]", balance, help_text
    if balance < 0:
        return "Mieter zahlt nach [€]", abs(balance), help_text
    return "Mieter-Saldo Nebenkosten [€]", 0.0, help_text


########################################################
############### PAGE SCRIPT ############################
########################################################

if "konto" not in st.session_state:
    ut.ini_session_state(False)

ut.set_header()
render_flash_message()

default_year = max(2022, int(st.session_state.get("nk_selected_year", pd.Timestamp.today().year)))

toolbar_cols = st.columns([1.1, 1, 1, 1.9], vertical_alignment="bottom")
year = int(toolbar_cols[0].number_input("Abrechnungsjahr", min_value=2022, step=1, value=default_year))
st.session_state["nk_selected_year"] = year

default_df, default_miete, default_whg = load_year_data(year)
df, df_miete, df_whg_cost = get_nk_draft_or_defaults(year, default_df, default_miete, default_whg)
set_nk_draft(year, df, df_miete, df_whg_cost)

if toolbar_cols[1].button("Gespeicherte Werte laden", use_container_width=True):
    clear_nk_draft(year)
    bump_nk_editor_revision()
    set_flash_message("info", f"Gespeicherte Werte für {year} wurden neu geladen.")
    st.rerun()

if toolbar_cols[2].button("Vorjahr übernehmen", disabled=year <= 2022, use_container_width=True):
    prev_df, prev_miete, prev_whg = load_year_data(year - 1)
    set_nk_draft(year, prev_df, prev_miete, prev_whg)
    bump_nk_editor_revision()
    set_flash_message("success", f"Arbeitsstand aus {year - 1} wurde übernommen.")
    st.rerun()

toolbar_cols[3].info(
    "Vorhandene Daten des gewählten Jahres werden direkt geladen und können sofort geändert oder überschrieben werden."
)

st.subheader(f"Nebenkosten für das Jahr {year}")
st.caption(
    "Neue Positionen lassen sich direkt in den Tabellen ergänzen. Dauerhaft gespeichert wird erst über den Speichern-Button."
)

editor_revision = int(st.session_state.get("nk_editor_revision", 0))
editor_tabs = st.tabs(
    [
        "Monatliche Zahlungen",
        "Umlagefähige Kosten",
        "Nicht umlagefähige Kosten",
        "Vorlagen",
    ]
)

with editor_tabs[0]:
    st.caption("Feste Monatsliste, damit bestehende Einträge leicht geprüft und angepasst werden können.")
    df_miete_edit = st.data_editor(
        df_miete,
        key=f"nk_payments_{year}_{editor_revision}",
        use_container_width=True,
        hide_index=True,
        disabled=["Monat"],
        column_config={
            "Miete": st.column_config.NumberColumn("Miete [€]", min_value=0.0, step=0.01, format="%.2f"),
            "Nebenkosten": st.column_config.NumberColumn(
                "Nebenkosten [€]", min_value=0.0, step=0.01, format="%.2f"
            ),
            "Hausgeld": st.column_config.NumberColumn(
                "Hausgeld [€]", min_value=0.0, step=0.01, format="%.2f"
            ),
        },
    )

with editor_tabs[1]:
    st.caption("Bestehende Positionen werden geladen. Weitere Zeilen können direkt ergänzt oder umbenannt werden.")
    df_edit = st.data_editor(
        df,
        key=f"nk_umlegbar_{year}_{editor_revision}",
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Betrag Wohnung [€]": st.column_config.NumberColumn(
                "Betrag Wohnung [€]", min_value=0.0, step=0.01, format="%.2f"
            ),
        },
    )

with editor_tabs[2]:
    st.caption("Nicht umlagefähige Kosten bleiben separat sichtbar, damit die Jahresbilanz sauber nachvollziehbar ist.")
    df_whg_cost_edit = st.data_editor(
        df_whg_cost,
        key=f"nk_nicht_umlegbar_{year}_{editor_revision}",
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Betrag Wohnung [€]": st.column_config.NumberColumn(
                "Betrag Wohnung [€]", min_value=0.0, step=0.01, format="%.2f"
            ),
        },
    )

with editor_tabs[3]:
    st.caption(
        "Die Vorlagen bestimmen, welche Positionen beim nächsten Jahr direkt vorgeschlagen werden."
    )
    with st.form("nk_template_form", clear_on_submit=False):
        template_form_cols = st.columns([2, 1], vertical_alignment="bottom")
        template_form_cols[0].text_input("Neue Position", key="add_nebenkosten_typ")
        template_form_cols[1].toggle("Umlagefähig", key="nebenkosten_type_umlegbar", value=True)
        add_template = st.form_submit_button("Zur Vorlage hinzufügen", use_container_width=True)

    if add_template:
        success, message = save_type_in_database(year)
        if success:
            bump_nk_editor_revision()
            set_flash_message("success", message)
        else:
            set_flash_message("error", message)
        st.rerun()

    template_cols = st.columns(2)
    template_cols[0].subheader("Umlagefähige Vorlagen")
    template_cols[0].dataframe(
        pd.DataFrame({"Position": _non_empty_positions(df)}),
        use_container_width=True,
        hide_index=True,
    )
    template_cols[1].subheader("Nicht umlagefähige Vorlagen")
    template_cols[1].dataframe(
        pd.DataFrame({"Position": _non_empty_positions(df_whg_cost)}),
        use_container_width=True,
        hide_index=True,
    )

df_edit = _normalize_cost_frame(df_edit)
df_miete_edit = _normalize_payment_frame(df_miete_edit)
df_whg_cost_edit = _normalize_cost_frame(df_whg_cost_edit)
set_nk_draft(year, df_edit, df_miete_edit, df_whg_cost_edit)

errors, warnings = validate_inputs(df_edit, df_miete_edit, df_whg_cost_edit)

kaltmiete = _to_float(df_miete_edit["Miete"].sum())
bkvz = _to_float(df_miete_edit["Nebenkosten"].sum())
bk_angefallen = _to_float(df_edit["Betrag Wohnung [€]"].sum())
hgeld = _to_float(df_miete_edit["Hausgeld"].sum())
eigenk = _to_float(df_whg_cost_edit["Betrag Wohnung [€]"].sum())
tmp = df_edit.copy().set_index("Abrechnungsposition") if not df_edit.empty else pd.DataFrame()
grundsteuer = _to_float(tmp.at["Grundsteuer", "Betrag Wohnung [€]"]) if "Grundsteuer" in tmp.index else 0.0
gut_hgeld = hgeld - bk_angefallen - eigenk + grundsteuer
bilanz = kaltmiete - eigenk
mieter_nk_saldo = bkvz - bk_angefallen
mieter_metric_label, mieter_metric_value, mieter_metric_help = get_mieter_nk_metric(mieter_nk_saldo)

metrics = {
    "Kaltmiete Gesamt": kaltmiete,
    "Nebenkosten-Vorauszahlung": bkvz,
    "Umlagefähige Kosten": bk_angefallen,
    "Nicht umlagefähige Kosten": eigenk,
    "Hausgeld-Saldo": gut_hgeld,
    "Bilanz Wohnung": bilanz,
    "Mieter-Saldo Nebenkosten": mieter_nk_saldo,
}

summary = st.container()
summary.subheader("Schnellübersicht")
summary.caption("Alle Kennzahlen enthalten eine Kurzbeschreibung über das Info-Icon.")
summary_cols = summary.columns(7)
summary_cols[0].metric(
    "Kaltmiete [€]",
    f"{kaltmiete:,.2f}",
    help="Summe aller im Jahr erfassten Mietzahlungen ohne Nebenkosten und Hausgeld.",
)
summary_cols[1].metric(
    "Nebenkosten-VZ [€]",
    f"{bkvz:,.2f}",
    help="Summe der vom Mieter gezahlten Nebenkosten-Vorauszahlungen im gewählten Jahr.",
)
summary_cols[2].metric(
    "Umlagefähig [€]",
    f"{bk_angefallen:,.2f}",
    help="Alle umlagefähigen Nebenkosten, die in der Abrechnung auf den Mieter umgelegt werden können.",
)
summary_cols[3].metric(
    "Nicht umlagefähig [€]",
    f"{eigenk:,.2f}",
    help="Kostenanteile, die beim Eigentümer verbleiben und nicht in die Mieterabrechnung eingehen.",
)
summary_cols[4].metric(
    mieter_metric_label,
    f"{mieter_metric_value:,.2f}",
    help=mieter_metric_help,
)
summary_cols[5].metric(
    "Hausgeld-Saldo [€]",
    f"{gut_hgeld:,.2f}",
    help="Hausgeld-Vorauszahlungen minus umlagefähige und nicht umlagefähige Kosten, plus Grundsteuerkorrektur.",
)
summary_cols[6].metric(
    "Bilanz [€]",
    f"{bilanz:,.2f}",
    help="Vereinfachte Jahresbilanz aus Kaltmiete minus nicht umlagefähigen Kosten.",
)

render_validation_block(errors, warnings)

action_cols = st.columns([1, 1.6], vertical_alignment="bottom")
if action_cols[0].button(
    "Datenbank speichern",
    type="primary",
    disabled=len(errors) > 0,
    use_container_width=True,
):
    save_inputs(df_edit, df_miete_edit, df_whg_cost_edit, year)
    clear_nk_draft(year)
    bump_nk_editor_revision()
    set_flash_message("success", f"Nebenkostendaten für {year} wurden gespeichert.")
    st.rerun()

action_cols[1].info(
    "Änderungen bleiben als Arbeitsstand erhalten, bis sie gespeichert oder über 'Gespeicherte Werte laden' verworfen werden."
)

st.divider()
st.subheader("Export")

export_df = build_export_table(df_edit, df_whg_cost_edit, metrics)
export_cols = st.columns(4)
export_disabled = len(errors) > 0

export_cols[0].download_button(
    "Abrechnung als CSV",
    data=dataframe_to_csv_bytes(export_df),
    file_name=f"nebenkosten_abrechnung_{year}.csv",
    mime="text/csv",
    use_container_width=True,
    disabled=export_disabled,
)
export_cols[1].download_button(
    "Zahlungen als CSV",
    data=dataframe_to_csv_bytes(df_miete_edit),
    file_name=f"nebenkosten_zahlungen_{year}.csv",
    mime="text/csv",
    use_container_width=True,
    disabled=export_disabled,
)
export_cols[2].download_button(
    "Gesamtdaten als JSON",
    data=build_export_payload(year, df_edit, df_miete_edit, df_whg_cost_edit, metrics),
    file_name=f"nebenkosten_{year}.json",
    mime="application/json",
    use_container_width=True,
    disabled=export_disabled,
)
export_cols[3].download_button(
    "LaTeX-Export",
    data=build_latex_export(export_df),
    file_name=f"nebenkosten_abrechnung_{year}.tex",
    mime="text/plain",
    use_container_width=True,
    disabled=export_disabled,
)

if year > 2022:
    prev_df, prev_miete, prev_whg = load_year_data(year - 1)
    with st.expander(f"Daten aus {year - 1} ansehen"):
        if has_meaningful_data(prev_df, prev_miete, prev_whg):
            preview_cols = st.columns(3)
            preview_cols[0].dataframe(prev_miete, use_container_width=True, hide_index=True)
            preview_cols[1].dataframe(prev_df, use_container_width=True, hide_index=True)
            preview_cols[2].dataframe(prev_whg, use_container_width=True, hide_index=True)
        else:
            st.info(f"Für {year - 1} wurden noch keine Nebenkostendaten gefunden.")
