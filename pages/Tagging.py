import re

import pandas as pd
import streamlit as st

import DataBase.database_handling as dh
import utils as ut
from Konnektoren.BaseConnector import BaseConnecotr


DEFAULT_TAG = "Sonstiges"
CLUSTER_NOISE_TOKENS = {
    "abbuchung",
    "abschlag",
    "auftrag",
    "beleg",
    "betrag",
    "buchung",
    "de",
    "einzug",
    "einkauf",
    "entgelt",
    "filiale",
    "fuer",
    "für",
    "gebuehr",
    "gebühr",
    "gutschrift",
    "iban",
    "karte",
    "kartenzahlung",
    "konto",
    "lastschrift",
    "mandat",
    "nr",
    "online",
    "rechnung",
    "referenz",
    "retoure",
    "sepa",
    "shop",
    "station",
    "store",
    "sumup",
    "supermarkt",
    "tanken",
    "transaktion",
    "txn",
    "ueberweisung",
    "überweisung",
    "zahlung",
}
CLUSTER_MULTIWORD_HEAD_TOKENS = {
    "apotheke",
    "deutsche",
    "deutsches",
    "hausverwaltung",
    "hotel",
    "praxis",
    "sparkasse",
    "stadtwerke",
    "stadtwerken",
    "volksbank",
}
CLUSTER_MULTIWORD_HEAD_SUFFIXES = ("bank", "kasse", "service", "werke")
TAGGING_SAMPLE_TRANSACTIONS = [
    {"Datum": "2026-04-03", "Betrag EUR": -14.99, "Datum Erläuterung": "NETFLIX SERVICES Demo Monatsabo"},
    {"Datum": "2026-05-03", "Betrag EUR": -14.99, "Datum Erläuterung": "NETFLIX SERVICES Demo Monatsabo"},
    {"Datum": "2026-04-07", "Betrag EUR": -10.99, "Datum Erläuterung": "Spotify Demo Premium"},
    {"Datum": "2026-05-07", "Betrag EUR": -10.99, "Datum Erläuterung": "SPOTIFY Demo Family"},
    {"Datum": "2026-05-12", "Betrag EUR": -42.50, "Datum Erläuterung": "Mytholon Demo Bestellung 1001"},
    {"Datum": "2026-05-19", "Betrag EUR": -37.90, "Datum Erläuterung": "Ritterladen Demo Einkauf 1002"},
    {"Datum": "2026-05-02", "Betrag EUR": -6.20, "Datum Erläuterung": "Baeckerei Probe Goslar Frühstück"},
    {"Datum": "2026-05-09", "Betrag EUR": -4.80, "Datum Erläuterung": "Baeckerei Probe Clausthal Kaffee"},
    {"Datum": "2026-05-16", "Betrag EUR": -7.10, "Datum Erläuterung": "Baeckerei Probe Goslar Snack"},
    {"Datum": "2026-05-05", "Betrag EUR": -58.00, "Datum Erläuterung": "Stadtwerke Probe Goslar Abschlag"},
    {"Datum": "2026-05-18", "Betrag EUR": -61.50, "Datum Erläuterung": "Stadtwerke Probe Goslar Rechnung 123456"},
    {"Datum": "2026-05-27", "Betrag EUR": -59.20, "Datum Erläuterung": "Stadtwerke Probe Goslar Service 123457"},
    {"Datum": "2026-05-06", "Betrag EUR": -29.90, "Datum Erläuterung": "Fitness Probe Studio Lastschrift 771"},
    {"Datum": "2026-05-21", "Betrag EUR": -29.90, "Datum Erläuterung": "Fitness Probe Club Beitrag 772"},
]


def _clean_text(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _tokenize_text(value) -> list[str]:
    text = _clean_text(value)
    if not text:
        return []
    return re.findall(r"[0-9A-Za-zÄÖÜäöüß&]+", text)


def _is_reference_token(token: str) -> bool:
    digit_count = sum(char.isdigit() for char in token)
    if digit_count == 0:
        return False

    letter_count = sum(char.isalpha() for char in token)
    if digit_count == len(token):
        return True
    return digit_count >= 3 and digit_count >= letter_count


def _extract_cluster_tokens(value) -> list[str]:
    tokens: list[str] = []
    seen_tokens: set[str] = set()

    for raw_token in _tokenize_text(value):
        token = raw_token.casefold()
        if len(token) < 2 or token in seen_tokens:
            continue
        if token in CLUSTER_NOISE_TOKENS or _is_reference_token(token):
            continue
        tokens.append(token)
        seen_tokens.add(token)

    if tokens:
        return tokens

    fallback_tokens: list[str] = []
    for raw_token in _tokenize_text(value):
        token = raw_token.casefold()
        if len(token) < 2 or token.isdigit() or token in seen_tokens:
            continue
        fallback_tokens.append(token)
        seen_tokens.add(token)
        if len(fallback_tokens) == 2:
            break
    return fallback_tokens


def _build_cluster_key(value) -> str:
    tokens = _extract_cluster_tokens(value)
    if not tokens:
        return _clean_text(value).casefold()

    cluster_tokens = [tokens[0]]
    needs_second_token = tokens[0] in CLUSTER_MULTIWORD_HEAD_TOKENS or any(
        tokens[0].endswith(suffix) for suffix in CLUSTER_MULTIWORD_HEAD_SUFFIXES
    )
    if len(tokens) > 1 and needs_second_token:
        cluster_tokens.append(tokens[1])
    return " ".join(cluster_tokens)


def _build_rule_suggestion(value) -> str:
    cluster_tokens = _build_cluster_key(value).split()
    if not cluster_tokens:
        return _clean_text(value)

    raw_tokens = _tokenize_text(value)
    normalized_raw_tokens = [token.casefold() for token in raw_tokens]
    suggestion_tokens: list[str] = []
    start_index = 0

    for cluster_token in cluster_tokens:
        for index in range(start_index, len(raw_tokens)):
            if normalized_raw_tokens[index] == cluster_token:
                suggestion_tokens.append(raw_tokens[index])
                start_index = index + 1
                break

    if suggestion_tokens:
        return " ".join(suggestion_tokens)
    return " ".join(token.title() for token in cluster_tokens)


def _normalize_candidate_tag(value) -> str:
    tag = _clean_text(value)
    if not tag:
        return "Ohne Tag"
    return tag


def _set_flash(level: str, message: str):
    st.session_state["tagging_flash"] = {"level": level, "message": message}


def _render_flash():
    flash = st.session_state.pop("tagging_flash", None)
    if not flash:
        return
    level = flash.get("level", "info")
    message = flash.get("message", "")
    getattr(st, level, st.info)(message)


def _match_rule(description: str, rules: dict[str, list[str]]) -> tuple[str, str] | None:
    description_clean = _clean_text(description)
    if not description_clean:
        return None

    normalized_description = description_clean.casefold()
    for tag, keywords in rules.items():
        for keyword in keywords:
            keyword_clean = _clean_text(keyword)
            if keyword_clean and keyword_clean.casefold() in normalized_description:
                return tag, keyword_clean
    return None


def _prepare_open_candidate_work(df: pd.DataFrame, rules: dict[str, list[str]]) -> pd.DataFrame:
    if df.empty or "Datum Erläuterung" not in df.columns:
        return pd.DataFrame()

    work = df.copy()
    work["Erklärung"] = work["Datum Erläuterung"].map(_clean_text)
    work = work[work["Erklärung"] != ""].copy()
    if work.empty:
        return pd.DataFrame()

    work["HatRegel"] = work["Erklärung"].apply(lambda item: _match_rule(item, rules) is not None)
    work = work[~work["HatRegel"]].copy()
    if work.empty:
        return pd.DataFrame()

    work["Gesamtbetrag [€]"] = work["Betrag EUR"].astype(float).abs()
    if "Tag" in work.columns:
        work["Gespeicherter Tag"] = work["Tag"].map(_normalize_candidate_tag)
    else:
        work["Gespeicherter Tag"] = "Ohne Tag"
    work["Cluster Schlüssel"] = work["Erklärung"].apply(_build_cluster_key)
    return work


def _build_candidate_dataframe(df: pd.DataFrame, rules: dict[str, list[str]]) -> pd.DataFrame:
    empty_df = pd.DataFrame(
        columns=[
            "Cluster Schlüssel",
            "Erklärung",
            "Gespeicherte Tags",
            "Textvarianten",
            "Buchungen",
            "Gesamtbetrag [€]",
            "Letzte Buchung",
            "Vorschlags-Regelbegriff",
        ]
    )
    work = _prepare_open_candidate_work(df, rules)
    if work.empty:
        return empty_df

    representative_df = (
        work.groupby(["Cluster Schlüssel", "Erklärung"], as_index=False)
        .agg(
            Variantenbuchungen=("Erklärung", "size"),
            VariantenletzteBuchung=("Datum", "max"),
        )
        .sort_values(
            ["Cluster Schlüssel", "Variantenbuchungen", "VariantenletzteBuchung", "Erklärung"],
            ascending=[True, False, False, True],
        )
        .drop_duplicates("Cluster Schlüssel")
        [["Cluster Schlüssel", "Erklärung"]]
    )

    grouped = (
        work.groupby("Cluster Schlüssel", as_index=False)
        .agg(
            GespeicherteTags=(
                "Gespeicherter Tag",
                lambda items: ", ".join(sorted({_clean_text(item) for item in items if _clean_text(item)})),
            ),
            Textvarianten=("Erklärung", "nunique"),
            Buchungen=("Erklärung", "size"),
            **{
                "Gesamtbetrag [€]": ("Gesamtbetrag [€]", "sum"),
                "Letzte Buchung": ("Datum", "max"),
            },
        )
    )

    grouped = grouped.merge(representative_df, on="Cluster Schlüssel", how="left")
    grouped["Vorschlags-Regelbegriff"] = grouped["Erklärung"].apply(_build_rule_suggestion)

    grouped = grouped.sort_values(
        ["Buchungen", "Gesamtbetrag [€]", "Letzte Buchung"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    grouped = grouped[
        [
            "Cluster Schlüssel",
            "Erklärung",
            "GespeicherteTags",
            "Textvarianten",
            "Buchungen",
            "Gesamtbetrag [€]",
            "Letzte Buchung",
            "Vorschlags-Regelbegriff",
        ]
    ]
    grouped = grouped.rename(columns={"GespeicherteTags": "Gespeicherte Tags"})
    return grouped


def _build_candidate_variant_dataframe(df: pd.DataFrame, rules: dict[str, list[str]]) -> pd.DataFrame:
    empty_df = pd.DataFrame(
        columns=[
            "Cluster Schlüssel",
            "Gespeicherter Tag",
            "Erklärung",
            "Buchungen",
            "Gesamtbetrag [€]",
            "Letzte Buchung",
        ]
    )
    work = _prepare_open_candidate_work(df, rules)
    if work.empty:
        return empty_df

    variant_df = (
        work.groupby(["Cluster Schlüssel", "Gespeicherter Tag", "Erklärung"], as_index=False)
        .agg(
            Buchungen=("Erklärung", "size"),
            **{
                "Gesamtbetrag [€]": ("Gesamtbetrag [€]", "sum"),
                "Letzte Buchung": ("Datum", "max"),
            },
        )
        .sort_values(
            [
                "Cluster Schlüssel",
                "Gespeicherter Tag",
                "Buchungen",
                "Gesamtbetrag [€]",
                "Letzte Buchung",
                "Erklärung",
            ],
            ascending=[True, True, False, False, False, True],
        )
        .reset_index(drop=True)
    )
    return variant_df


def _build_candidate_option_maps(candidate_df: pd.DataFrame) -> tuple[dict[str, str], dict[str, str]]:
    option_map = {"": ""}
    cluster_option_map: dict[str, str] = {}
    if candidate_df.empty:
        return option_map, cluster_option_map

    for row in candidate_df.to_dict("records"):
        label = f"{row['Erklärung']} ({int(row['Buchungen'])} Buchungen"
        if int(row["Textvarianten"]) > 1:
            label += f", {int(row['Textvarianten'])} Varianten"
        label += ")"

        unique_label = label
        suffix = 2
        while unique_label in option_map:
            unique_label = f"{label} [{suffix}]"
            suffix += 1

        option_map[unique_label] = _clean_text(row["Vorschlags-Regelbegriff"])
        cluster_option_map[unique_label] = _clean_text(row["Cluster Schlüssel"])
    return option_map, cluster_option_map


def _build_rule_dataframe(rule_rows: list[dict]) -> pd.DataFrame:
    if not rule_rows:
        return pd.DataFrame(columns=["Tag", "Filterbegriff"])

    df = pd.DataFrame(rule_rows)
    df.rename(columns={"Keyword": "Filterbegriff"}, inplace=True)
    return df[["Tag", "Filterbegriff"]]


def _build_example_candidate_data() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Datum": pd.Timestamp("2026-05-02"),
                "Betrag EUR": -64.20,
                "Datum Erläuterung": "PENNY Markt Goslar Einkauf",
            },
            {
                "Datum": pd.Timestamp("2026-05-05"),
                "Betrag EUR": -89.00,
                "Datum Erläuterung": "Shell Station Clausthal Tanken",
            },
            {
                "Datum": pd.Timestamp("2026-05-08"),
                "Betrag EUR": -132.40,
                "Datum Erläuterung": "Stadtwerke Goslar Abschlag",
            },
            {
                "Datum": pd.Timestamp("2026-05-11"),
                "Betrag EUR": -47.99,
                "Datum Erläuterung": "Decathlon Online Shop",
            },
            {
                "Datum": pd.Timestamp("2026-05-14"),
                "Betrag EUR": -18.50,
                "Datum Erläuterung": "Bäckerei am Markt Frühstück",
            },
        ]
    )


def _build_tagging_sample_transaction_data() -> pd.DataFrame:
    sample_df = pd.DataFrame(TAGGING_SAMPLE_TRANSACTIONS)
    sample_df["Datum"] = pd.to_datetime(sample_df["Datum"])
    return sample_df


def _copy_candidate_to_keyword():
    selected = _clean_text(st.session_state.get("tag_candidate_select", ""))
    option_map = st.session_state.get("tag_candidate_option_map", {})
    keyword = _clean_text(option_map.get(selected, ""))
    if keyword:
        st.session_state["tag_rule_keyword"] = keyword


def retagging_data() -> int:
    connector = BaseConnecotr()
    basis = st.session_state.get("ausgaben_base", st.session_state["ausgaben"])
    df = connector.tagging_ausgaben(basis.copy())
    dh.save_ausgaben_dataframe(df)
    ut.ini_session_state(False)
    return len(df)


def cleanup_tagging_demo_data() -> dict[str, int]:
    deleted = dh.delete_dashboard_transactions(_build_tagging_sample_transaction_data())
    ut.ini_session_state(False)
    return deleted


########################################################
############### PAGE SCRIPT ############################
########################################################

if "konto" not in st.session_state:
    ut.ini_session_state(False)

ut.set_header()
_render_flash()

rules = dh.fetch_tag_rules()
tags = dh.fetch_tags()
rule_rows = dh.fetch_tag_rule_rows()
rules_df = _build_rule_dataframe(rule_rows)

df_basis = st.session_state.get("ausgaben_base", st.session_state["ausgaben"])
candidate_df = _build_candidate_dataframe(df_basis, rules)
candidate_variant_df = _build_candidate_variant_dataframe(df_basis, rules)
example_candidate_df = _build_example_candidate_data()
candidate_option_map, candidate_cluster_option_map = _build_candidate_option_maps(candidate_df)
if st.session_state.get("tag_candidate_select", "") not in candidate_option_map:
    st.session_state["tag_candidate_select"] = ""
candidate_detail_options = list(candidate_cluster_option_map.keys())
if candidate_detail_options and st.session_state.get("tag_candidate_detail_select", "") not in candidate_cluster_option_map:
    st.session_state["tag_candidate_detail_select"] = candidate_detail_options[0]
st.session_state["tag_candidate_option_map"] = candidate_option_map

metric_cols = st.columns(4)
metric_cols[0].metric("Tags", len(tags), help="Anzahl der verfügbaren Tags aus der eigenen Tag-Tabelle.")
metric_cols[1].metric(
    "Regeln", len(rules_df), help="Anzahl der gespeicherten Filterbegriffe in der Regel-Tabelle."
)
metric_cols[2].metric(
    "Offene Cluster",
    len(candidate_df),
    help="Ähnliche Erklärungstexte ohne passende Regel, in einer einfachen Cluster-Ansicht zusammengefasst.",
)
metric_cols[3].metric(
    "Offene Buchungen",
    int(candidate_df["Buchungen"].sum()) if not candidate_df.empty else 0,
    help="Anzahl der Buchungen, die aktuell von keiner Regel erfasst werden.",
)

layout_cols = st.columns([1.2, 1.8], vertical_alignment="top")

with layout_cols[0]:
    st.subheader("Tags und Regeln")
    st.caption(
        "Neuen Tag optional direkt mit einem Filterbegriff speichern. Das Matching erfolgt ohne Beachtung von Groß- und Kleinschreibung."
    )

    st.selectbox(
        "Offenen Cluster als Vorschlag übernehmen",
        options=list(candidate_option_map.keys()),
        key="tag_candidate_select",
        on_change=_copy_candidate_to_keyword,
        help="Übernimmt den abgeleiteten Vorschlags-Regelbegriff eines offenen Clusters direkt in das Eingabefeld.",
    )

    with st.form("tagging_rule_form", clear_on_submit=False, border=True):
        selected_tag = st.selectbox("Bestehender Tag", options=tags, index=0)
        new_tag = st.text_input("Oder neuen Tag anlegen")
        keyword = st.text_input("Filterbegriff", key="tag_rule_keyword")
        form_cols = st.columns(2)
        add_tag_only = form_cols[0].form_submit_button("Nur Tag speichern", use_container_width=True)
        add_rule = form_cols[1].form_submit_button("Regel speichern", use_container_width=True)

    if add_tag_only:
        created_tag = dh.create_tag(new_tag)
        if created_tag is None:
            _set_flash("error", "Bitte einen neuen Tag-Namen eingeben.")
        else:
            _set_flash("success", f"Tag '{created_tag}' wurde gespeichert.")
        st.rerun()

    if add_rule:
        target_tag = _clean_text(new_tag) or selected_tag
        keyword_clean = _clean_text(keyword)
        if not target_tag:
            _set_flash("error", "Bitte einen vorhandenen oder neuen Tag auswählen.")
        elif not keyword_clean:
            _set_flash("error", "Bitte einen Filterbegriff eingeben.")
        else:
            dh.add_tag_rule_keyword(target_tag, keyword_clean)
            st.session_state["tag_rule_keyword"] = ""
            st.session_state["tag_candidate_select"] = ""
            _set_flash(
                "success",
                f"Regel '{keyword_clean}' wurde dem Tag '{target_tag}' zugeordnet.",
            )
        st.rerun()

    action_cols = st.columns(3)
    if action_cols[0].button(
        "Alle Buchungen neu taggen",
        type="primary",
        use_container_width=True,
        help="Wendet die aktuellen Regeln auf alle gespeicherten Buchungen an.",
    ):
        count = retagging_data()
        _set_flash("success", f"Retagging abgeschlossen. {count} Buchungen wurden neu bewertet.")
        st.rerun()

    if action_cols[1].button("CSV Export", use_container_width=True):
        dh.export_dashboard_data_to_csv("./DataBase", "prod")
        _set_flash("success", "Dashboard-Daten wurden als CSV exportiert.")
        st.rerun()

    if action_cols[2].button(
        "Demo-Daten entfernen",
        use_container_width=True,
        help="Entfernt die zuvor eingefügten Demo- und Probe-Buchungen gezielt aus Konto und Ausgaben.",
    ):
        deleted = cleanup_tagging_demo_data()
        removed_total = int(deleted.get("ausgaben", 0))
        if removed_total == 0:
            _set_flash("info", "Es wurden keine Demo-Daten zum Entfernen gefunden.")
        else:
            _set_flash(
                "success",
                f"Demo-Daten entfernt: {removed_total} Ausgaben und {int(deleted.get('konto', 0))} Kontobuchungen.",
            )
        st.rerun()

    with st.expander("Tag-Übersicht", expanded=True):
        selected_browser_tag = st.selectbox(
            "Tag auswählen",
            options=tags,
            key="tag_rule_browser_tag",
            help="Zeigt die aktuell gespeicherten Regeln für genau einen Tag an.",
        )

        selected_rules_df = rules_df[rules_df["Tag"] == selected_browser_tag].reset_index(drop=True)
        st.caption(f"Gespeicherte Regeln für '{selected_browser_tag}'")

        if selected_rules_df.empty:
            st.info("Für diesen Tag sind noch keine Regeln gespeichert.")
        else:
            st.dataframe(selected_rules_df, use_container_width=True, hide_index=True)

with layout_cols[1]:
    st.subheader("Erklärungen ohne passende Regel")
    st.caption(
        "Die Liste basiert auf den aktuellen Buchungs-Erklärungen und fasst ähnliche offene Texte zu einfachen Clustern zusammen. So lassen sich wiederkehrende Muster schneller als Kandidaten für neue Tags oder Regeln erkennen."
    )
    candidate_display_df = candidate_df[
        [
            "Erklärung",
            "Gespeicherte Tags",
            "Textvarianten",
            "Buchungen",
            "Gesamtbetrag [€]",
            "Letzte Buchung",
            "Vorschlags-Regelbegriff",
        ]
    ]

    if candidate_df.empty:
        st.success("Aktuell wurden keine offenen Erklärungen gefunden.")
    else:
        st.dataframe(candidate_display_df, use_container_width=True, hide_index=True)

        top_candidates = candidate_display_df.head(10).copy()
        top_candidates["Gesamtbetrag [€]"] = top_candidates["Gesamtbetrag [€]"].map(lambda value: round(float(value), 2))
        with st.expander("Priorisierte Cluster", expanded=True):
            st.dataframe(top_candidates, use_container_width=True, hide_index=True)

        with st.expander("Originalvarianten pro Cluster", expanded=False):
            st.selectbox(
                "Cluster auswählen",
                options=candidate_detail_options,
                key="tag_candidate_detail_select",
                help="Zeigt die konkreten Originaltexte, die aktuell in diesem offenen Cluster zusammengefasst sind.",
            )

            selected_detail_label = st.session_state.get("tag_candidate_detail_select", "")
            selected_cluster_key = candidate_cluster_option_map.get(selected_detail_label, "")
            selected_suggestion = candidate_option_map.get(selected_detail_label, "")
            detail_df = candidate_variant_df[
                candidate_variant_df["Cluster Schlüssel"] == selected_cluster_key
            ].copy()

            if selected_suggestion:
                st.caption(f"Vorschlags-Regelbegriff für dieses Cluster: {selected_suggestion}")

            if detail_df.empty:
                st.info("Für dieses Cluster sind aktuell keine Varianten verfügbar.")
            else:
                detail_df["Gesamtbetrag [€]"] = detail_df["Gesamtbetrag [€]"].map(
                    lambda value: round(float(value), 2)
                )
                st.dataframe(
                    detail_df[
                        [
                            "Gespeicherter Tag",
                            "Erklärung",
                            "Buchungen",
                            "Gesamtbetrag [€]",
                            "Letzte Buchung",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )

    with st.expander("Beispieldaten für noch ungetaggte Buchungen"):
        st.caption(
            "Diese Beispiele sind nur zur Veranschaulichung gedacht, werden nicht in der Datenbank gespeichert und enthalten nur direkt aus Überweisungsdaten ableitbare Felder."
        )
        st.dataframe(example_candidate_df, use_container_width=True, hide_index=True)
