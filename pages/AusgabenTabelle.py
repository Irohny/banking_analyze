import streamlit as st
import pandas as pd
import plotly.express as px
import utils as ut
from plots.Visualization import Visualization
from plots.tag_percentage_plot import tag_percentage_plot


FIXKOSTEN_TAGS = {"Miete", "Wohnung", "Abo", "Versicherung"}

THRESHOLDS = {
    "savings": {"warn": 20.0, "ok": 30.0},
    "fixkosten": {"warn": 55.0, "ok": 45.0},
    "sonstiges": {"warn": 15.0, "ok": 8.0},
}


def _safe_pct(numerator: float, denominator: float):
    if denominator == 0:
        return None
    return numerator / denominator * 100


def _fmt_pct(value):
    if value is None:
        return "n/a"
    return f"{value:.1f}%"


def _status_text(status: str) -> str:
    if status == "ok":
        return ":green[Status: OK]"
    if status == "warn":
        return ":blue[Status: Beobachten]"
    return ":red[Status: Kritisch]"


def _status_by_threshold(value: float | None, metric: str) -> str:
    if value is None:
        return "warn"

    if metric == "savings":
        if value < THRESHOLDS[metric]["warn"]:
            return "critical"
        if value < THRESHOLDS[metric]["ok"]:
            return "warn"
        return "ok"

    # Für Quoten gilt: je niedriger desto besser.
    if value > THRESHOLDS[metric]["warn"]:
        return "critical"
    if value > THRESHOLDS[metric]["ok"]:
        return "warn"
    return "ok"


def _metric_with_status(container, label: str, value: str, help_text: str, status: str, delta: str | None = None):
    container.metric(label, value, delta=delta, help=help_text)
    container.markdown(_status_text(status))


def _filter_period(df: pd.DataFrame, period: str) -> pd.DataFrame:
    if df.empty or period == "ALL":
        return df
    end_date = pd.to_datetime(df["Datum"].max())
    month_start = pd.Timestamp(year=end_date.year, month=end_date.month, day=1)
    if period == "1M":
        start_date = month_start
    elif period == "3M":
        start_date = month_start - pd.DateOffset(months=2)
    elif period == "12M":
        start_date = month_start - pd.DateOffset(months=11)
    else:  # YTD
        start_date = pd.Timestamp(year=end_date.year, month=1, day=1)
    return df[df["Datum"] >= start_date].reset_index(drop=True)


def _latest_month_slice(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.DataFrame]:
    if df.empty:
        now = pd.Timestamp.today()
        return now, df
    end_date = pd.to_datetime(df["Datum"].max())
    start = pd.Timestamp(year=end_date.year, month=end_date.month, day=1)
    end = start + pd.offsets.MonthEnd(1)
    return start, df[df["Datum"].between(start, end)].copy()


def _delta_by_tag(df: pd.DataFrame, ref_mode: str, focus_month: pd.Timestamp) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Tag", "Aktuell", "Referenz", "Delta"])

    d = df[df["Betrag EUR"] < 0].copy()
    d["YearMonth"] = d["Datum"].dt.to_period("M").dt.to_timestamp()

    current = (
        d[d["YearMonth"] == focus_month]
        .groupby("Tag")["Betrag EUR"]
        .sum()
        .abs()
        .reset_index(name="Aktuell")
    )

    if ref_mode == "Vormonat":
        prev = focus_month - pd.DateOffset(months=1)
        reference = (
            d[d["YearMonth"] == prev]
            .groupby("Tag")["Betrag EUR"]
            .sum()
            .abs()
            .reset_index(name="Referenz")
        )
    else:
        start_12m = focus_month - pd.DateOffset(months=11)
        tmp = d[d["YearMonth"].between(start_12m, focus_month)]
        if tmp.empty:
            reference = pd.DataFrame(columns=["Tag", "Referenz"])
        else:
            tmp = (
                tmp.groupby(["Tag", "YearMonth"])["Betrag EUR"]
                .sum()
                .abs()
                .reset_index(name="Monat")
            )
            reference = tmp.groupby("Tag")["Monat"].mean().reset_index(name="Referenz")

    result = current.merge(reference, on="Tag", how="left").fillna(0)
    result["Delta"] = result["Aktuell"] - result["Referenz"]
    return result.sort_values("Delta", ascending=False).reset_index(drop=True)


def _monthly_expense_trend(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["YearMonth", "Tag", "Ausgaben"])
    d = df[df["Betrag EUR"] < 0].copy()
    d["YearMonth"] = d["Datum"].dt.to_period("M").dt.to_timestamp()
    trend = d.groupby(["Tag", "YearMonth"])["Betrag EUR"].sum().abs().reset_index()
    trend.rename(columns={"Betrag EUR": "Ausgaben"}, inplace=True)
    return trend


def _top_outlier_transactions(df_month: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    if df_month.empty:
        return pd.DataFrame(columns=["Datum", "Tag", "Betrag EUR", "Datum Erläuterung"])
    d = df_month[df_month["Betrag EUR"] < 0].copy()
    if d.empty:
        return pd.DataFrame(columns=["Datum", "Tag", "Betrag EUR", "Datum Erläuterung"])
    d["abs"] = d["Betrag EUR"].abs()
    d = d.sort_values("abs", ascending=False).drop(columns=["abs"]).reset_index(drop=True)
    return d.head(n)[["Datum", "Tag", "Betrag EUR", "Datum Erläuterung"]]


def get_tag():
    value = st.session_state["AusgabenGruppe"]["selection"]["points"]
    if value:
        value = value[0]["legendgroup"]
    print(value)


########################################################
############### PAGE SCRIPT ############################
########################################################

vis = Visualization()

ut.set_header()

if "konto" not in st.session_state:
    ut.ini_session_state(False)

if "ausgaben_base" not in st.session_state:
    st.stop()

####### Get Data ########
df_ausgaben = st.session_state["ausgaben_base"].copy().sort_values("Datum").reset_index(drop=True)

filters = st.columns([2, 2, 2], vertical_alignment="bottom")
period = filters[0].selectbox("Zeitraum", ["1M", "3M", "12M", "YTD", "ALL"], index=2)
reference_mode = filters[1].selectbox("Vergleich", ["Vormonat", "12M Mittel"], index=1)

df_ausgaben = _filter_period(df_ausgaben, period)
if df_ausgaben.empty:
    st.info("Keine Daten im gewählten Zeitraum vorhanden.")
    st.stop()

focus_month, df_month = _latest_month_slice(df_ausgaben)
df_ausgaben_agg = ut.aggregate_tag_per_months(df_ausgaben)

income_last_month = float(df_month[df_month["Betrag EUR"] > 0]["Betrag EUR"].sum())
expense_last_month = float(abs(df_month[df_month["Betrag EUR"] < 0]["Betrag EUR"].sum()))
savings_rate = _safe_pct(income_last_month - expense_last_month, income_last_month)
fix_costs = float(
    abs(df_month[(df_month["Tag"].isin(FIXKOSTEN_TAGS)) & (df_month["Betrag EUR"] < 0)]["Betrag EUR"].sum())
)
fix_rate = _safe_pct(fix_costs, income_last_month)
sonstiges = float(
    abs(df_month[(df_month["Tag"] == "Sonstiges") & (df_month["Betrag EUR"] < 0)]["Betrag EUR"].sum())
)
sonstiges_rate = _safe_pct(sonstiges, expense_last_month)

delta_table = _delta_by_tag(df_ausgaben, reference_mode, focus_month)
wohnung_current = float(delta_table[delta_table["Tag"] == "Wohnung"]["Aktuell"].sum())
wohnung_ref = float(delta_table[delta_table["Tag"] == "Wohnung"]["Referenz"].sum())
wohnung_delta = wohnung_current - wohnung_ref
delta_label = f"vs {reference_mode}: {wohnung_delta:,.0f} €"

kpis = st.columns(5)
_metric_with_status(
    kpis[0].container(border=True),
    "Einnahmen letzter Monat [€]",
    f"{income_last_month:,.0f}",
    "Summe aller positiven Buchungen im letzten verfügbaren Monat.",
    "ok",
)
_metric_with_status(
    kpis[1].container(border=True),
    "Ausgaben letzter Monat [€]",
    f"{expense_last_month:,.0f}",
    "Summe aller negativen Buchungen (absolut) im letzten verfügbaren Monat.",
    "ok",
)
_metric_with_status(
    kpis[2].container(border=True),
    "Sparquote",
    _fmt_pct(savings_rate),
    "(Einnahmen - Ausgaben) geteilt durch Einnahmen des Monats.",
    _status_by_threshold(savings_rate, "savings"),
)
_metric_with_status(
    kpis[3].container(border=True),
    "Fixkostenquote",
    _fmt_pct(fix_rate),
    "Anteil der Tags Miete, Wohnung, Abo, Versicherung an den Einnahmen.",
    _status_by_threshold(fix_rate, "fixkosten"),
    delta=f"Sonstiges: {_fmt_pct(sonstiges_rate)}",
)
_metric_with_status(
    kpis[4].container(border=True),
    "Wohnungskosten [€]",
    f"{wohnung_current:,.0f}",
    "Wohnungskosten im Fokusmonat mit Vergleich zur gewählten Referenz.",
    _status_by_threshold(sonstiges_rate, "sonstiges"),
    delta=delta_label,
)

headline = st.columns([4, 1])
headline[0].subheader("Anteil des Gehalts")
headline[0].caption("Anteile der Ausgabengruppen an der Gehaltsbasis im gewählten Zeitraum.")
gehalt_basis = ut.mean_value_in_timespan(df_ausgaben.copy(), "Gehalt", 12)
if pd.isna(gehalt_basis) or gehalt_basis <= 0:
    gehalt_basis = 1.0
headline[0].plotly_chart(
    tag_percentage_plot(df_ausgaben_agg, float(gehalt_basis)),
    on_select=get_tag,
    key="AusgabenGruppe",
    use_container_width=True,
)

cols = st.columns([2, 3])

driver_plot = delta_table[~delta_table["Tag"].isin(["Gehalt"])].copy()
driver_plot = driver_plot.sort_values("Delta", ascending=False).head(8)
if not driver_plot.empty:
    fig_driver = px.bar(
        driver_plot.sort_values("Delta"),
        x="Delta",
        y="Tag",
        orientation="h",
        color="Delta",
        color_continuous_scale=["#16a34a", "#64748b", "#b91c1c"],
        title=f"Kosten-Treiber vs {reference_mode}",
        labels={"Delta": "Delta EUR", "Tag": "Kategorie"},
    )
    fig_driver.update_layout(coloraxis_showscale=False, margin={"l": 10, "r": 10, "t": 40, "b": 10})
    cols[0].plotly_chart(fig_driver, use_container_width=True)

trend = _monthly_expense_trend(df_ausgaben)
top_tags = (
    trend.groupby("Tag")["Ausgaben"].sum().sort_values(ascending=False).head(3).index.tolist()
    if not trend.empty
    else []
)
selected_tags = cols[1].multiselect(
    "Kategorien im Trend",
    sorted(trend["Tag"].unique().tolist()) if not trend.empty else [],
    default=top_tags,
)

if selected_tags:
    trend_sel = trend[trend["Tag"].isin(selected_tags)].copy()
    fig_trend = px.line(
        trend_sel,
        x="YearMonth",
        y="Ausgaben",
        color="Tag",
        markers=True,
        title="Trend der wichtigsten Ausgabenkategorien",
        labels={"YearMonth": "Monat/Jahr", "Ausgaben": "Ausgaben [€]", "Tag": "Kategorie"},
    )
    fig_trend.update_layout(margin={"l": 10, "r": 10, "t": 40, "b": 10})
    cols[1].plotly_chart(fig_trend, use_container_width=True)

action_cols = st.columns([2, 3])
top_risk = delta_table[delta_table["Delta"] > 0].head(1)
if not top_risk.empty:
    tag_name = str(top_risk.iloc[0]["Tag"])
    delta_value = float(top_risk.iloc[0]["Delta"])
    savings_potential = delta_value * 0.1
    action_cols[0].container(border=True).markdown(
        f"**Handlungsempfehlung**\n\n"
        f"Größter Kostenanstieg: **{tag_name}** mit **{delta_value:,.0f} €** vs {reference_mode}.\n\n"
        f"Bei 10% Reduktion liegt das Sparpotenzial bei ca. **{savings_potential:,.0f} €** pro Monat."
    )

outliers = _top_outlier_transactions(df_month, n=5)
action_cols[1].subheader("Größte Einzelbuchungen im Fokusmonat")
action_cols[1].dataframe(outliers, use_container_width=True)
