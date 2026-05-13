import pandas as pd
import streamlit as st

from Konnektoren.DataExtraction import DataExtraction


def aggregate_tag_per_months(df):
    ergebnis = aggregate_per_month(df)
    ergebnis = ergebnis.groupby("Tag")["Betrag EUR"].agg(["mean", "median", q25, q75])
    ergebnis.reset_index(inplace=True)
    return ergebnis


def aggregate_per_month(df):
    ergebnis = df.groupby(["Tag", "Monat", "Jahr"])["Betrag EUR"].sum()
    ergebnis = pd.DataFrame(ergebnis).reset_index()
    ergebnis["YearMonth"] = pd.to_datetime(
        {
            "year": ergebnis["Jahr"].astype(int),
            "month": ergebnis["Monat"].astype(int),
            "day": 1,
        }
    )
    return ergebnis


def mean_value_in_timespan(df, feat, months):
    df = df[df["Tag"] == feat]
    df = df.groupby(["Monat", "Jahr"])["Betrag EUR"].sum()
    df = pd.DataFrame(df).reset_index()
    df.sort_values(
        by=["Jahr", "Monat"], ascending=[True, True], inplace=True, ignore_index=True
    )
    return df.tail(months)["Betrag EUR"].mean()


def get_data_in_year_month(df, date):
    date = pd.to_datetime(date)
    month_start = pd.Timestamp(year=date.year, month=date.month, day=1)
    month_end = month_start + pd.offsets.MonthEnd(1)
    return df[df["Datum"].between(month_start, month_end)]


def get_data_last_12month(df, date):
    date = pd.to_datetime(date)
    month_start = pd.Timestamp(year=date.year, month=date.month, day=1)
    start_12m = month_start - pd.DateOffset(months=11)
    month_end = month_start + pd.offsets.MonthEnd(1)
    return df[df["Datum"].between(start_12m, month_end)]


def q75(x):
    return x.quantile(0.75)


def q25(x):
    return x.quantile(0.25)


def select_year_and_month(df, filter_date):
    if filter_date is None or df.empty:
        return df
    return df[
        (df["Jahr"] == filter_date.year) & (df["Monat"] == filter_date.month)
    ].reset_index(drop=True)


def load_dashboard_frames(load_new_data, mode="prod", path="./"):
    data_ex = DataExtraction(mode=mode, path=path)
    if load_new_data:
        data_ex.import_new_files()
    return data_ex.get_data()


def set_dashboard_frames(konto, ausgaben_base, filter_date=None):
    st.session_state["konto"] = konto
    st.session_state["ausgaben_base"] = ausgaben_base
    st.session_state["ausgaben"] = select_year_and_month(
        ausgaben_base.copy(), filter_date
    )


def set_data_loading():
    st.session_state["load_data"] = True


def ini_session_state(load_new_data):
    st.session_state["load_data"] = False
    st.session_state["bilanz_selection"] = None

    konto, ausgaben_base = load_dashboard_frames(load_new_data)
    set_dashboard_frames(konto, ausgaben_base, st.session_state["bilanz_selection"])


def set_header():
    cols = st.columns([2, 2, 1])
    cols[0].title(":moneybag: Finanzen-Dashboard :moneybag:")
    cols[2].button("Import new Files", on_click=set_data_loading)
