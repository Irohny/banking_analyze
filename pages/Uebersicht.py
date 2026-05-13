from plots.Visualization import Visualization
from plots.bilanz_barchart import bilanz_barchart
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import utils as ut


FIXKOSTEN_TAGS = {"Miete", "Wohnung", "Abo", "Versicherung"}


def _filter_period(df: pd.DataFrame, date_col: str, period: str) -> pd.DataFrame:
    if df.empty:
        return df
    end_date = pd.to_datetime(df[date_col].max())
    if period == "1M":
        start_date = pd.Timestamp(year=end_date.year, month=end_date.month, day=1)
    elif period == "3M":
        start_date = pd.Timestamp(year=end_date.year, month=end_date.month, day=1) - pd.DateOffset(months=2)
    elif period == "12M":
        start_date = pd.Timestamp(year=end_date.year, month=end_date.month, day=1) - pd.DateOffset(months=11)
    elif period == "YTD":
        start_date = pd.Timestamp(year=end_date.year, month=1, day=1)
    else:
        return df
    return df[df[date_col] >= start_date].reset_index(drop=True)


def _get_latest_month(df_ausgaben: pd.DataFrame) -> tuple[pd.Timestamp, pd.DataFrame]:
    if df_ausgaben.empty:
        return pd.Timestamp.today(), df_ausgaben
    end_date = pd.to_datetime(df_ausgaben["Datum"].max())
    month_start = pd.Timestamp(year=end_date.year, month=end_date.month, day=1)
    month_end = month_start + pd.offsets.MonthEnd(1)
    return month_start, df_ausgaben[df_ausgaben["Datum"].between(month_start, month_end)].copy()


def _safe_pct(numerator: float, denominator: float):
    if denominator == 0:
        return None
    return numerator / denominator * 100


def _build_monthly_income_expense(df_ausgaben: pd.DataFrame) -> pd.DataFrame:
    if df_ausgaben.empty:
        return pd.DataFrame(columns=["YearMonth", "Einnahmen", "Ausgaben"])
    df = df_ausgaben.copy()
    df["YearMonth"] = df["Datum"].dt.to_period("M").dt.to_timestamp()
    grouped = df.groupby("YearMonth")["Betrag EUR"].agg(
        Einnahmen=lambda s: s[s > 0].sum(),
        Ausgaben=lambda s: abs(s[s < 0].sum()),
    )
    return grouped.reset_index().sort_values("YearMonth").reset_index(drop=True)


def _top_categories_last_month(df_ausgaben: pd.DataFrame, reference: str) -> pd.DataFrame:
    return _top_categories_for_month(df_ausgaben, reference, None)


def _top_categories_for_month(
    df_ausgaben: pd.DataFrame, reference: str, selected_month: pd.Timestamp | None
) -> pd.DataFrame:
    if df_ausgaben.empty:
        return pd.DataFrame(columns=["Tag", "Letzter Monat", "Referenz", "Delta"])

    latest_month, _ = _get_latest_month(df_ausgaben)
    focus_month = (
        pd.Timestamp(year=selected_month.year, month=selected_month.month, day=1)
        if selected_month is not None
        else latest_month
    )
    focus_month_end = focus_month + pd.offsets.MonthEnd(1)

    df_focus = df_ausgaben[
        df_ausgaben["Datum"].between(focus_month, focus_month_end)
        & (df_ausgaben["Betrag EUR"] < 0)
    ].copy()
    df_focus["Letzter Monat"] = abs(df_focus["Betrag EUR"])
    last_month = (
        df_focus.groupby("Tag")["Letzter Monat"].sum().reset_index()
        if not df_focus.empty
        else pd.DataFrame(columns=["Tag", "Letzter Monat"])
    )

    df_ref = df_ausgaben[df_ausgaben["Betrag EUR"] < 0].copy()
    df_ref["YearMonth"] = df_ref["Datum"].dt.to_period("M").dt.to_timestamp()

    if reference == "Vormonat":
        prev_month = focus_month - pd.DateOffset(months=1)
        df_ref = df_ref[df_ref["YearMonth"] == prev_month]
        ref = (
            df_ref.groupby("Tag")["Betrag EUR"].sum().abs().reset_index(name="Referenz")
            if not df_ref.empty
            else pd.DataFrame(columns=["Tag", "Referenz"])
        )
    else:
        start_12m = focus_month - pd.DateOffset(months=11)
        df_ref = df_ref[df_ref["YearMonth"].between(start_12m, focus_month)]
        if df_ref.empty:
            ref = pd.DataFrame(columns=["Tag", "Referenz"])
        else:
            tmp = df_ref.groupby(["Tag", "YearMonth"])["Betrag EUR"].sum().abs().reset_index()
            ref = tmp.groupby("Tag")["Betrag EUR"].mean().reset_index(name="Referenz")

    merged = last_month.merge(ref, on="Tag", how="left").fillna(0)
    merged["Delta"] = merged["Letzter Monat"] - merged["Referenz"]
    return merged.sort_values("Letzter Monat", ascending=False).reset_index(drop=True)


def _format_delta_pct(value, label: str):
    if value is None:
        return f"{label}: n/a"
    return f"{label}: {value:.1f}%"


def _format_pct_value(value):
    if value is None:
        return "n/a"
    return f"{value:.1f}%"


def _build_category_waterfall(cat_df: pd.DataFrame, reference_mode: str, selected_month: pd.Timestamp | None):
    if cat_df.empty:
        return None

    top = cat_df.copy()
    top["AbsDelta"] = top["Delta"].abs()
    top = top.sort_values("AbsDelta", ascending=False).head(8).reset_index(drop=True)
    if top.empty:
        return None

    x_labels = top["Tag"].tolist() + ["Netto Delta"]
    y_values = top["Delta"].round(2).tolist() + [top["Delta"].sum().round(2)]
    measures = ["relative"] * len(top) + ["total"]

    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=measures,
            x=x_labels,
            y=y_values,
            text=[f"{v:,.0f} €" for v in y_values],
            textposition="outside",
            connector={"line": {"color": "rgb(120,120,120)"}},
            increasing={"marker": {"color": "#b91c1c"}},
            decreasing={"marker": {"color": "#16a34a"}},
            totals={"marker": {"color": "#2563eb"}},
        )
    )
    fig.update_layout(
        title=(
            f"Top-Treiber vs {reference_mode} ({selected_month.strftime('%m/%Y')})"
            if selected_month is not None
            else f"Top-Treiber vs {reference_mode}"
        ),
        yaxis_title="Delta in EUR",
        xaxis_title="Kategorie",
        showlegend=False,
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
    )
    return fig, top[["Tag", "Letzter Monat", "Referenz", "Delta"]]


def _update_sst_from_kumuliert():
    value = st.session_state.get("kumuliert_chart", {}).get("selection", {}).get("points", [])
    if len(value) == 0:
        st.session_state["bilanz_selection"] = None
    else:
        point = value[0]
        if "x" in point:
            st.session_state["bilanz_selection"] = pd.to_datetime(point["x"])


def _plot_kumuliert_selectable(df_konto: pd.DataFrame, pred: pd.DataFrame, obj):
    df_base = df_konto[["Datum", "Betrag EUR"]].copy()
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_base["Datum"],
            y=df_base["Betrag EUR"],
            mode="lines+markers",
            name="Data",
            marker={"size": 7},
            line={"width": 2},
        )
    )

    if not pred.empty:
        total_expenses = pred["median"].sum()
        last_date = df_base["Datum"].tail(1).iloc[0]
        last_value = df_base["Betrag EUR"].tail(1).iloc[0]
        fig.add_trace(
            go.Scatter(
                x=[last_date, last_date + pd.Timedelta("30d")],
                y=[last_value, last_value + total_expenses],
                mode="lines+markers",
                name="Forecast",
                line={"dash": "dash", "width": 2},
                marker={"size": 7},
            )
        )

    fig.update_layout(
        xaxis_title="Monat/Jahr",
        yaxis_title="EUR",
        margin={"l": 10, "r": 10, "t": 20, "b": 10},
        legend={"orientation": "h", "y": -0.2},
    )
    obj.plotly_chart(
        fig,
        use_container_width=True,
        on_select=_update_sst_from_kumuliert,
        selection_mode="points",
        key="kumuliert_chart",
    )

########################################################
############### PAGE SCRIPT ############################
########################################################

if "konto" not in st.session_state:
    ut.ini_session_state(False)
if st.session_state["load_data"]:
    ut.ini_session_state(True)

vis = Visualization()

ut.set_header()

if "konto" not in st.session_state:
    st.stop()

####### Get Data ########
df_konto = st.session_state["konto"].copy().sort_values("Datum").reset_index(drop=True)
df_ausgaben_base = st.session_state["ausgaben_base"].copy().sort_values("Datum").reset_index(drop=True)

if df_konto.empty:
    st.stop()

filter_cols = st.columns([2, 2, 4, 2], vertical_alignment="bottom")
period = filter_cols[0].selectbox("Zeitraum", ["1M", "3M", "12M", "YTD", "ALL"], index=2)
reference_mode = filter_cols[1].selectbox("Vergleich", ["Vormonat", "12M Mittel"], index=1)
filter_cols[3].metric(
    "Last Update",
    vis.get_date_as_str(df_konto["Datum"].max()),
    help="Datum des zuletzt verarbeiteten Konto-Eintrags.",
)

df_konto_view = _filter_period(df_konto, "Datum", period)
df_ausgaben_view = _filter_period(df_ausgaben_base, "Datum", period)
df_ausgaben_agg = ut.aggregate_tag_per_months(df_ausgaben_view)

latest_month, df_latest_month = _get_latest_month(df_ausgaben_base)
current_balance = float(df_konto["Betrag EUR"].tail(1).iloc[0])
prev_balance = float(df_konto["Betrag EUR"].shift(1).tail(1).iloc[0]) if len(df_konto) > 1 else current_balance
delta_balance = current_balance - prev_balance
delta_balance_pct = _safe_pct(delta_balance, prev_balance)

income_last_month = float(df_latest_month[df_latest_month["Betrag EUR"] > 0]["Betrag EUR"].sum())
expenses_last_month = float(abs(df_latest_month[df_latest_month["Betrag EUR"] < 0]["Betrag EUR"].sum()))
savings_rate = _safe_pct(income_last_month - expenses_last_month, income_last_month)

fixkosten_last_month = float(
    abs(
        df_latest_month[
            (df_latest_month["Tag"].isin(FIXKOSTEN_TAGS))
            & (df_latest_month["Betrag EUR"] < 0)
        ]["Betrag EUR"].sum()
    )
)
fixkosten_rate = _safe_pct(fixkosten_last_month, income_last_month)

sonstiges_last_month = float(
    abs(
        df_latest_month[
            (df_latest_month["Tag"] == "Sonstiges")
            & (df_latest_month["Betrag EUR"] < 0)
        ]["Betrag EUR"].sum()
    )
)
sonstiges_share = _safe_pct(sonstiges_last_month, expenses_last_month)

ref_date = pd.to_datetime(df_ausgaben_base["Datum"].max()) if not df_ausgaben_base.empty else pd.to_datetime(df_konto["Datum"].max())
daily_window_start = ref_date - pd.Timedelta(days=89)
recent_daily = df_ausgaben_base[df_ausgaben_base["Datum"].between(daily_window_start, ref_date)].copy()
if recent_daily.empty:
    avg_daily_net = 0.0
else:
    daily_sum = recent_daily.groupby(recent_daily["Datum"].dt.date)["Betrag EUR"].sum()
    avg_daily_net = float(daily_sum.mean()) if not daily_sum.empty else 0.0
month_end = pd.Timestamp(year=ref_date.year, month=ref_date.month, day=1) + pd.offsets.MonthEnd(1)
rest_days = max((month_end.date() - ref_date.date()).days, 0)
forecast_month_end = current_balance + avg_daily_net * rest_days

metric_cols = st.columns(7)

metric_cols[0].container(border=True).metric(
    "Kontostand [€]",
    f"{current_balance:,.0f}",
    help="Aktueller Kontostand laut letztem Kontostandseintrag.",
)
metric_cols[1].container(border=True).metric(
    "Monatsdelta [€]",
    f"{delta_balance:,.0f}",
    delta=_format_delta_pct(delta_balance_pct, "vs Vormonat"),
    help="Differenz des Kontostands gegenüber dem vorherigen Monat.",
)
metric_cols[2].container(border=True).metric(
    "Forecast Monatsende [€]",
    f"{forecast_month_end:,.0f}",
    help="Prognose auf Basis des durchschnittlichen Tages-Nettoflusses der letzten 90 Tage.",
)
metric_cols[3].container(border=True).metric(
    "Einnahmen letzter Monat [€]",
    f"{income_last_month:,.0f}",
    help="Summe aller positiven Buchungen im letzten vollständigen Monat.",
)
metric_cols[4].container(border=True).metric(
    "Ausgaben letzter Monat [€]",
    f"{expenses_last_month:,.0f}",
    help="Summe aller negativen Buchungen im letzten vollständigen Monat (absolut).",
)
metric_cols[5].container(border=True).metric(
    "Sparquote",
    _format_pct_value(savings_rate),
    help="(Einnahmen - Ausgaben) geteilt durch Einnahmen des letzten Monats.",
)
metric_cols[6].container(border=True).metric(
    "Fixkostenquote",
    _format_pct_value(fixkosten_rate),
    delta=_format_delta_pct(sonstiges_share, "Sonstiges-Anteil"),
    help="Anteil der Fixkosten-Tags Miete, Wohnung, Abo, Versicherung an den Einnahmen.",
)


selected_month = st.session_state.get("bilanz_selection")
if selected_month is not None:
    selected_month = pd.to_datetime(selected_month)

############ Kumulierte, Delta und Treiber-Ansicht ###############
plot_cols = st.columns([2, 2, 2], vertical_alignment="bottom")

plot_cols[0].subheader("Kumulierte Kontobilanz")
plot_cols[0].caption("Zeigt den Verlauf des Kontostands über die Zeit. Ein Klick auf einen Punkt selektiert den Monat.")
_plot_kumuliert_selectable(df_konto_view, df_ausgaben_agg, plot_cols[0])

plot_cols[1].subheader("Monatliche Delta-Bilanz")
plot_cols[1].caption("Zeigt die Veränderung des Kontostands je Monat. Auswahl eines Balkens aktualisiert den Treiber-Plot.")
bilanz_barchart(df_konto_view, "Datum", "Betrag EUR", obj=plot_cols[1])  # type: ignore[arg-type]

cat_df = _top_categories_for_month(df_ausgaben_base, reference_mode, selected_month)
plot_cols[2].subheader("Kategorie-Treiber (Waterfall)")
plot_cols[2].caption(
    "Standard: letzter verfügbarer Monat. Bei Auswahl in Kumuliert/Delta zeigt der Plot den gewählten Monat."
)
if not cat_df.empty:
    wf_result = _build_category_waterfall(cat_df, reference_mode, selected_month)
    if wf_result is not None:
        wf_fig, _ = wf_result
        plot_cols[2].plotly_chart(wf_fig, use_container_width=True)
