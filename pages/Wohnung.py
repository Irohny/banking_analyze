import streamlit as st
import utils as ut
import pandas as pd
import numpy as np
import plotly.express as px
import DataBase.database_handling as dh


TRACKED_VERBRAUCHSKOSTEN = {
    "Wasser/Abwasser": ("wasser", "abwasser"),
    "Heizung": ("heizung", "heiz"),
}


def months2text(x: int) -> str:
    months = {
        1: "Januar",
        2: "Februar",
        3: "März",
        4: "April",
        5: "Mai",
        6: "Juni",
        7: "Juli",
        8: "August",
        9: "September",
        10: "Oktober",
        11: "November",
        12: "Dezember",
    }
    if x in months:
        return months[x]
    return "None"


def colorize(x):
    return [255, 0, 0] if x < 0 else [0, 255, 0]


def _fmt_eur(value: float) -> str:
    return f"{value:,.2f}"


def _safe_delta(current: float, previous: float):
    return current - previous


def _safe_ratio(numerator: float, denominator: float):
    if denominator == 0:
        return None
    return numerator / denominator


def _fmt_pct(value):
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _status_text(status: str) -> str:
    if status == "ok":
        return ":green[Status: OK]"
    if status == "warn":
        return ":orange[Status: Beobachten]"
    return ":red[Status: Kritisch]"


def _status_by_threshold(value: float | None, metric: str) -> str:
    if value is None:
        return "warn"

    if metric == "deckung":
        # >= 100% Deckung ist gut.
        if value < 0.9:
            return "critical"
        if value < 1.0:
            return "warn"
        return "ok"

    if metric == "eigentuemerlast":
        # Niedriger ist besser.
        if value > 0.35:
            return "critical"
        if value > 0.25:
            return "warn"
        return "ok"

    if metric == "yoy":
        # Starke Kostenanstiege sind kritisch.
        if value > 0.15:
            return "critical"
        if value > 0.05:
            return "warn"
        return "ok"

    if metric == "hausgeld_monate":
        # Mehr Deckungsmonate sind besser.
        if value < 2:
            return "critical"
        if value < 4:
            return "warn"
        return "ok"

    return "ok"


def _metric_card(container, title: str, value: str, help_text: str, status: str, delta: str | None = None):
    container.metric(title, value, delta=delta, help=help_text)
    container.markdown(_status_text(status))


def _set_selected_month_from_chart_key(chart_key: str):
    points = st.session_state.get(chart_key, {}).get("selection", {}).get("points", [])
    if len(points) == 0:
        return
    x_value = points[0].get("x")
    if x_value is None:
        return
    dt = pd.to_datetime(x_value)
    year = int(dt.year)
    month = int(dt.month)
    st.session_state["wohnung_selected_year"] = year
    st.session_state["wohnung_selected_month"] = month
    st.session_state["wohnung_filter_year"] = year
    st.session_state["wohnung_filter_month"] = month


def _on_select_month_chart():
    _set_selected_month_from_chart_key("wohnung_month_chart")


def _on_select_total_chart():
    _set_selected_month_from_chart_key("wohnung_total_chart")


def _normalize_bool(value) -> bool:
    if pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "ja", "yes"}
    return bool(value)


def _sum_nebenkosten_positions(year_df: pd.DataFrame, patterns: tuple[str, ...]) -> float | None:
    if year_df.empty:
        return None

    position_series = year_df["Position"].fillna("").astype(str).str.lower()
    mask = pd.Series(False, index=year_df.index)
    for pattern in patterns:
        mask = mask | position_series.str.contains(pattern, regex=False)

    if not mask.any():
        return None
    return float(year_df.loc[mask, "Betrag_EUR"].sum())


def _build_verbrauchskosten_trend(nk_rows: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    if not nk_rows:
        return pd.DataFrame(columns=["Jahr", "Kennzahl", "Betrag_EUR"]), list(TRACKED_VERBRAUCHSKOSTEN.keys())

    nk_df = pd.DataFrame(nk_rows).copy()
    nk_df["Jahr"] = nk_df["Jahr"].astype(int)
    nk_df["Betrag_EUR"] = nk_df["Betrag_EUR"].astype(float)
    nk_df["Position"] = nk_df["Position"].fillna("").astype(str)
    nk_df["Umlegbar"] = nk_df["Umlegbar"].apply(_normalize_bool)

    years = sorted(nk_df["Jahr"].unique().tolist())
    records: list[dict] = []
    found_series: set[str] = set()
    has_nk_balance = False

    for year in years:
        year_df = nk_df[nk_df["Jahr"] == year].copy()

        for label, patterns in TRACKED_VERBRAUCHSKOSTEN.items():
            value = _sum_nebenkosten_positions(year_df, patterns)
            if value is not None:
                found_series.add(label)
                records.append({"Jahr": year, "Kennzahl": label, "Betrag_EUR": value})

        zahlungen_year = dh.fetch_nebenkosten_zahlung(int(year))
        if zahlungen_year:
            has_nk_balance = True
            nk_vorauszahlung = float(sum(float(row.get("Nebenkosten", 0.0)) for row in zahlungen_year))
            umlage_sum = float(year_df.loc[year_df["Umlegbar"], "Betrag_EUR"].sum())
            records.append(
                {
                    "Jahr": year,
                    "Kennzahl": "NK-Rückzahlung/Nachzahlung",
                    "Betrag_EUR": nk_vorauszahlung - umlage_sum,
                }
            )

    missing_series = [label for label in TRACKED_VERBRAUCHSKOSTEN.keys() if label not in found_series]
    if not has_nk_balance:
        missing_series.append("NK-Rückzahlung/Nachzahlung")

    return pd.DataFrame(records), missing_series


########################################################
############### PAGE SCRIPT ############################
########################################################

if "konto" not in st.session_state:
    ut.ini_session_state(False)

ut.set_header()

df = st.session_state["ausgaben"].copy()
df = df[df["Tag"] == "Wohnung"]

if df.empty:
    st.info("Keine Wohnungsbuchungen vorhanden. Bitte Tagging prüfen oder Daten importieren.")
    st.stop()

df_agg = df.groupby(["Jahr", "Monat"])["Betrag EUR"].sum().reset_index()
df_agg.sort_values(
    ["Jahr", "Monat"], ascending=[True, True], inplace=True, ignore_index=True
)
df_agg["YearMonth"] = pd.to_datetime(
    df_agg["Jahr"].astype(int).astype(str) + "-" + df_agg["Monat"].astype(int).astype(str) + "-01"
)
df_agg["total"] = df_agg["Betrag EUR"].cumsum()
df_agg["color"] = df_agg["Betrag EUR"].apply(colorize)
df_agg["Bilanztyp"] = np.where(df_agg["Betrag EUR"] < 0, "Negativ", "Positiv")

latest_dt = pd.to_datetime(df_agg["YearMonth"].max())
if "wohnung_selected_year" not in st.session_state:
    st.session_state["wohnung_selected_year"] = int(latest_dt.year)
if "wohnung_selected_month" not in st.session_state:
    st.session_state["wohnung_selected_month"] = int(latest_dt.month)

current_month_value = float(df_agg["Betrag EUR"].tail(1).iloc[0])
prev_month_value = (
    float(df_agg["Betrag EUR"].shift(1).tail(1).iloc[0]) if len(df_agg) > 1 else current_month_value
)
delta_month = _safe_delta(current_month_value, prev_month_value)

last_12 = df_agg.tail(12)
avg_12 = float(last_12["Betrag EUR"].mean())
std_12 = float(last_12["Betrag EUR"].std()) if len(last_12) > 1 else 0.0

current_year = int(df_agg["Jahr"].max())
ytd_total = float(df_agg[df_agg["Jahr"].astype(int) == current_year]["Betrag EUR"].sum())

# Monitoring metrics based on nebenkosten + payment data.
zahlungen_year = dh.fetch_nebenkosten_zahlung(current_year)
df_zahlung_year = pd.DataFrame(zahlungen_year) if zahlungen_year else pd.DataFrame()

nk_umlegbar_year = dh.fetch_nebenkosten_umlagen(current_year, True)
nk_nicht_umlegbar_year = dh.fetch_nebenkosten_umlagen(current_year, False)
sum_umlegbar = float(sum(float(row.get("Betrag_EUR", 0.0)) for row in nk_umlegbar_year))
sum_nicht_umlegbar = float(sum(float(row.get("Betrag_EUR", 0.0)) for row in nk_nicht_umlegbar_year))
sum_total_nk = sum_umlegbar + sum_nicht_umlegbar

if df_zahlung_year.empty:
    sum_miete = 0.0
    sum_nk_vz = 0.0
    sum_hausgeld = 0.0
else:
    sum_miete = float(df_zahlung_year["Miete"].astype(float).sum())
    sum_nk_vz = float(df_zahlung_year["Nebenkosten"].astype(float).sum())
    sum_hausgeld = float(df_zahlung_year["Hausgeld"].astype(float).sum())

warmmiete_deckung = _safe_ratio(sum_miete + sum_nk_vz, sum_total_nk)
umlagefaehigkeitsquote = _safe_ratio(sum_umlegbar, sum_total_nk)
eigentuemerlastquote = _safe_ratio(sum_nicht_umlegbar, sum_total_nk)

prev_year = current_year - 1
sum_prev_total_nk = float(
    sum(float(r.get("Betrag_EUR", 0.0)) for r in dh.fetch_nebenkosten_umlagen(prev_year, True))
    + sum(float(r.get("Betrag_EUR", 0.0)) for r in dh.fetch_nebenkosten_umlagen(prev_year, False))
)
yoy_cost_change = _safe_ratio(sum_total_nk - sum_prev_total_nk, sum_prev_total_nk)

grundsteuer_row = next((r for r in nk_umlegbar_year if str(r.get("Position", "")) == "Grundsteuer"), None)
grundsteuer = float(grundsteuer_row.get("Betrag_EUR", 0.0)) if grundsteuer_row else 0.0
hausgeld_guthaben = sum_hausgeld - sum_total_nk + grundsteuer
avg_month_cost = sum_total_nk / 12 if sum_total_nk > 0 else 0.0
hausgeld_deckung_monate = _safe_ratio(hausgeld_guthaben, avg_month_cost)

# metriken über gesamte Seitenbreite
metric_cols = st.columns(6)

_metric_card(
    metric_cols[0].container(border=True),
    "Monatlicher Cashflow [€]",
    _fmt_eur(current_month_value),
    "Nettoeffekt der Wohnung im letzten Monat. Zeigt kurzfristige Liquiditätswirkung.",
    "ok",
    delta=f"vs Vormonat: {_fmt_eur(delta_month)}",
)
_metric_card(
    metric_cols[1].container(border=True),
    "Warmmiete-Deckungsgrad",
    _fmt_pct(warmmiete_deckung),
    "Anteil der laufenden Kosten, der durch Miete + NK-Vorauszahlung gedeckt wird.",
    _status_by_threshold(warmmiete_deckung, "deckung"),
)
_metric_card(
    metric_cols[2].container(border=True),
    "Umlagefähigkeitsquote",
    _fmt_pct(umlagefaehigkeitsquote),
    "Wie viel der Kosten auf den Mieter umgelegt werden kann.",
    "ok",
)
_metric_card(
    metric_cols[3].container(border=True),
    "Eigentümerlastquote",
    _fmt_pct(eigentuemerlastquote),
    "Anteil der Kosten, den du selbst trägst (nicht umlagefähig).",
    _status_by_threshold(eigentuemerlastquote, "eigentuemerlast"),
)
_metric_card(
    metric_cols[4].container(border=True),
    "YoY Gesamtkosten",
    _fmt_pct(yoy_cost_change),
    "Veränderung der gesamten Nebenkosten gegenüber dem Vorjahr.",
    _status_by_threshold(yoy_cost_change, "yoy"),
    delta=(f"Vorjahr: {_fmt_eur(sum_prev_total_nk)} €" if sum_prev_total_nk > 0 else "Vorjahr: n/a"),
)
_metric_card(
    metric_cols[5].container(border=True),
    "Hausgeld-Deckung [Monate]",
    (f"{hausgeld_deckung_monate:.1f}" if hausgeld_deckung_monate is not None else "n/a"),
    "Wie viele Monate die durchschnittlichen Kosten mit dem Hausgeldguthaben abgedeckt sind.",
    _status_by_threshold(hausgeld_deckung_monate, "hausgeld_monate"),
    delta=f"Guthaben: {_fmt_eur(hausgeld_guthaben)} €",
)

# plots
plot_cols = st.columns(2, vertical_alignment="top")

# Left: segmented area for yearly totals or tracked utility cost trend.
plot_cols[0].subheader("Nebenkostenanalyse")
left_view_mode = plot_cols[0].segmented_control(
    "Ansicht",
    options=["Kostenarten", "Verbrauchskosten"],
    default="Kostenarten",
    key="wohnung_nk_view_mode",
)

nk_rows = dh.fetch_nebenkosten_umlagen_all()
if not nk_rows:
    plot_cols[0].info("Keine Nebenkosten-Umlagedaten vorhanden.")
else:
    nk_df = pd.DataFrame(nk_rows)
    nk_df["Betrag_EUR"] = nk_df["Betrag_EUR"].astype(float)
    nk_df["Jahr"] = nk_df["Jahr"].astype(int)

    chart_df_grouped = (
        nk_df.groupby(["Jahr", "Umlegbar"], as_index=False)["Betrag_EUR"].sum()
        .sort_values(["Jahr", "Umlegbar"])
        .reset_index(drop=True)
    )
    years = sorted(chart_df_grouped["Jahr"].unique().tolist())
    chart_df_grouped = (
        chart_df_grouped.set_index(["Jahr", "Umlegbar"])
        .reindex(pd.MultiIndex.from_product([years, [1, 0]], names=["Jahr", "Umlegbar"]), fill_value=0.0)
        .reset_index()
    )
    chart_df_grouped["Kostenart"] = chart_df_grouped["Umlegbar"].map(
        {1: "Umlagefähig", 0: "Nicht umlagefähig", True: "Umlagefähig", False: "Nicht umlagefähig"}
    )

    fig_nk = px.bar(
        chart_df_grouped,
        x="Jahr",
        y="Betrag_EUR",
        color="Kostenart",
        barmode="group",
        color_discrete_map={"Umlagefähig": "#16a34a", "Nicht umlagefähig": "#2563eb"},
        labels={"Jahr": "Jahr", "Betrag_EUR": "Betrag [€]", "Kostenart": "Kostenart"},
    )
    fig_nk.update_layout(margin={"l": 10, "r": 10, "t": 10, "b": 10}, legend_title_text="")

    pivot = (
        chart_df_grouped.pivot_table(index="Jahr", columns="Kostenart", values="Betrag_EUR", aggfunc="sum")
        .fillna(0.0)
        .reset_index()
    )

    verbrauch_df, missing_verbrauch_series = _build_verbrauchskosten_trend(nk_rows)

    if left_view_mode == "Kostenarten":
        plot_cols[0].caption(
            "Pro Jahr werden die umlagefähigen und nicht umlagefähigen Kosten als Summen gegenübergestellt."
        )
        plot_cols[0].plotly_chart(fig_nk, use_container_width=True)
        with plot_cols[0].expander("Jahreswerte als Tabelle"):
            st.dataframe(pivot, use_container_width=True)
    else:
        plot_cols[0].caption(
            "Zeigt jährliche Beträge für Wasser, Heizung und den NK-Saldo des Mieters. Positive NK-Werte bedeuten Rückzahlung, negative Nachzahlung."
        )
        if verbrauch_df.empty:
            plot_cols[0].info(
                "Für den Verlauf fehlen noch passende Jahresdaten zu Wasser, Heizung oder Nebenkosten-Saldo."
            )
        else:
            fig_verbrauch = px.line(
                verbrauch_df,
                x="Jahr",
                y="Betrag_EUR",
                color="Kennzahl",
                markers=True,
                labels={"Jahr": "Jahr", "Betrag_EUR": "Betrag [€]", "Kennzahl": "Kennzahl"},
                color_discrete_map={
                    "Wasser/Abwasser": "#0ea5e9",
                    "Heizung": "#f97316",
                    "NK-Rückzahlung/Nachzahlung": "#7c3aed",
                },
            )
            fig_verbrauch.update_layout(
                margin={"l": 10, "r": 10, "t": 10, "b": 10},
                legend_title_text="",
            )
            fig_verbrauch.add_hline(y=0, line_dash="dot", line_color="#64748b")
            plot_cols[0].plotly_chart(fig_verbrauch, use_container_width=True)

            with plot_cols[0].expander("Jahreswerte im Detail"):
                detail_df = (
                    verbrauch_df.pivot_table(index="Jahr", columns="Kennzahl", values="Betrag_EUR", aggfunc="sum")
                    .reset_index()
                    .fillna(0.0)
                )
                st.dataframe(detail_df, use_container_width=True)

        if missing_verbrauch_series:
            missing_text = ", ".join(missing_verbrauch_series)
            plot_cols[0].info(
                f"Noch ohne passende Jahresdaten: {missing_text}. Heizung wird automatisch angezeigt, sobald entsprechende Abrechnungspositionen vorhanden sind."
            )

# Right: one chart area with segmented control (default monthly bar).
plot_cols[1].subheader("Wohnungsverlauf")
view_mode = plot_cols[1].segmented_control(
    "Ansicht",
    options=["Monatliche Bilanz", "Kumulierte Bilanz"],
    default="Monatliche Bilanz",
    key="wohnung_view_mode",
)

fig_month = px.bar(
    df_agg,
    x="YearMonth",
    y="Betrag EUR",
    color="Bilanztyp",
    color_discrete_map={"Positiv": "#16a34a", "Negativ": "#b91c1c"},
    labels={"YearMonth": "Monat/Jahr", "Betrag EUR": "Betrag EUR"},
)
fig_month.update_layout(showlegend=False, margin={"l": 10, "r": 10, "t": 10, "b": 10})

fig_total = px.line(
    df_agg,
    x="YearMonth",
    y="total",
    markers=True,
    labels={"YearMonth": "Monat/Jahr", "total": "Kumulierte Bilanz"},
)
fig_total.update_layout(showlegend=False, margin={"l": 10, "r": 10, "t": 10, "b": 10})

if view_mode == "Monatliche Bilanz":
    plot_cols[1].caption("Klick auf einen Balken selektiert automatisch den Monat im Detailbereich.")
    plot_cols[1].plotly_chart(
        fig_month,
        use_container_width=True,
        on_select=_on_select_month_chart,
        selection_mode="points",
        key="wohnung_month_chart",
    )
else:
    plot_cols[1].caption("Klick auf einen Punkt selektiert den Monat im Detailbereich.")
    plot_cols[1].plotly_chart(
        fig_total,
        use_container_width=True,
        on_select=_on_select_total_chart,
        selection_mode="points",
        key="wohnung_total_chart",
    )
