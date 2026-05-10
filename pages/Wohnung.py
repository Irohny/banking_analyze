import streamlit as st
import utils as ut
import pandas as pd
import numpy as np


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


########################################################
############### PAGE SCRIPT ############################
########################################################

ut.set_header()

df = st.session_state["ausgaben"].copy()
df = df[df["Tag"] == "Wohnung"]
df_agg = df.groupby(["Jahr", "Monat"])["Betrag EUR"].sum().reset_index()
df_agg.sort_values(
    ["Jahr", "Monat"], ascending=[True, True], inplace=True, ignore_index=True
)
df_agg["total"] = df_agg["Betrag EUR"].cumsum()
df_agg["color"] = df_agg["Betrag EUR"].apply(colorize)

cols = st.columns(2, vertical_alignment="bottom")
# metricen
subcols = cols[0].columns(3)
subcols[0].container(border=True).metric(
    "Total Bilanz [€]", f"{float(df_agg['total'].tail(1)):.2f}"
)
subcols[1].container(border=True).metric(
    "Median Bilanz [€]", f"{float(df_agg['Betrag EUR'].median()):.2f}"
)

# plots
cols[0].text("Montaliche Bilanz [€]")
cols[0].bar_chart(df_agg, y="Betrag EUR", color="color")
cols[1].text("Kummulierte Bilanzen [€]")
cols[1].line_chart(df_agg, y="total")

# expander Komponente
cols = st.columns(2, vertical_alignment="bottom")
years = np.flip(np.arange(int(df_agg["Jahr"].min()), int(df_agg["Jahr"].max() + 1)))
year_tab = cols[0].tabs([f"Jahr {y}" for y in years])

for y, year in enumerate(years):
    months = (
        df_agg[df_agg["Jahr"].astype(int) == year]["Monat"]
        .sort_values(ascending=False)
        .values
    )

    for month in months:
        d = ut.get_data_in_year_month(
            df, pd.to_datetime(f"{int(year)}-{int(month)}-01")
        )
        value = int(d["Betrag EUR"].sum())
        color = "green" if value >= 0 else "red"
        exp = year_tab[y].expander(
            f"{months2text(int(month))}/{year} Bilanz: :{color}[{value}]"
        )
        exp.dataframe(d[["Betrag EUR", "Datum", "Datum Erläuterung"]])
