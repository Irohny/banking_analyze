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
    ergebnis["YearMonth"] = None
    for i, row in ergebnis.iterrows():
        ergebnis.at[i, "YearMonth"] = pd.to_datetime(
            f"{int(row['Jahr'])}-{int(row['Monat'])}-01"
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
    date = pd.to_datetime(f"{date.year}-{date.month}")
    return df[df["Datum"].between(date, date + pd.Timedelta("30d"))]


def get_data_last_12month(df, date):
    date = pd.to_datetime(date)
    date = pd.to_datetime(f"{date.year}-{date.month}")
    return df[df["Datum"].between(date - pd.Timedelta("365d"), date)]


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


def set_data_loading():
    st.session_state["load_data"] = True
    st.session_state["counter"] += 1


def ini_session_state(load_new_data):
    st.session_state["load_data"] = False
    st.session_state["counter"] = 0
    st.session_state["bilanz_selection"] = None

    # extract data from new konto auszügen
    data_ex = DataExtraction(mode="prod", path="./", load_new_data=load_new_data)
    st.session_state["konto"], st.session_state["ausgaben_base"] = data_ex.get_data()
    st.session_state["ausgaben"] = select_year_and_month(
        st.session_state["ausgaben_base"].copy(), st.session_state["bilanz_selection"]
    )


def set_header():
    cols = st.columns([2, 2, 1])
    cols[0].title(":moneybag: Finanzen-Dashboard :moneybag:")
    cols[2].button("Import new Files", on_click=set_data_loading)
