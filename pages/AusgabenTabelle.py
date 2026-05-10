import streamlit as st
import utils as ut
from plots.Visualization import Visualization
from plots.tag_percentage_plot import tag_percentage_plot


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
    st.stop()

####### Get Data ########
df_konto = st.session_state["konto"].copy()
df_ausgaben = st.session_state["ausgaben"].copy()
df_ausgaben = ut.get_data_last_12month(df_ausgaben, df_ausgaben["Datum"].max())
df_ausgaben_agg = ut.aggregate_tag_per_months(df_ausgaben)
last_year = ut.mean_value_in_timespan(df_ausgaben.copy(), "Gehalt", 12)
wohnung = ut.mean_value_in_timespan(df_ausgaben.copy(), "Wohnung", 12)

cols = st.columns([1, 5], vertical_alignment="top")
cols[0].container(border=True).metric(
    "Gehalt [€]", f"{last_year:.0f}", help="Mittel in den letzen 12 Monaten"
)
cols[0].container(border=True).metric(
    "Wohnung [€]", f"{wohnung:.0f}", delta="Mittel in den letzen 12 Monaten"
)
cols[1].plotly_chart(
    tag_percentage_plot(df_ausgaben_agg, last_year),
    on_select=get_tag,
    key="AusgabenGruppe",
)

cols = st.columns([2, 3])
vis.plot_groups(df_ausgaben_agg, obj=cols[0])

df = ut.aggregate_per_month(df_ausgaben)
df = df[~(df["Tag"].isin(["Gehalt", "Wohnung"]))]
df["Betrag EUR"] = abs(df["Betrag EUR"])
cols[1].line_chart(
    df,
    x="YearMonth",
    y="Betrag EUR",
    color="Tag",
    x_label="Monat/Jahr",
    y_label="Ausgaben [€]",
)
