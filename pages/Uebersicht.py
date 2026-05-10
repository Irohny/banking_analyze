from plots.Visualization import Visualization
from plots.bilanz_barchart import bilanz_barchart
import streamlit as st
import utils as ut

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
df_konto = st.session_state["konto"].copy()
df_ausgaben = st.session_state["ausgaben"].copy()
df_ausgaben_agg = ut.aggregate_tag_per_months(df_ausgaben)

cols = st.columns([1, 3, 3], vertical_alignment="bottom")
###### Metriken ###########

if df_konto.empty:
    st.stop()

cols[0].container(border=True).metric(
    "last Update", vis.get_date_as_str(df_konto["Datum"].max())
)
cols[0].container(border=True).metric(
    "Kontostand [€]", f"{df_konto['Betrag EUR'].tail(1).iloc[0]:.0f}"
)
cols[0].container(border=True).metric(
    "Letzter Monat",
    f"{(df_konto['Betrag EUR']-df_konto['Betrag EUR'].shift(2)).tail(1).iloc[0]:.0f}",
)


############ Timeline plot ###############
vis.plot_timeline(df_konto, "Datum", "Betrag EUR", pred=df_ausgaben_agg, obj=cols[1])

bilanz_barchart(df_konto, "Datum", "Betrag EUR", obj=cols[2])

cols = st.columns([1, 1])
cont = cols[1].container()

if st.session_state["bilanz_selection"] is not None:
    df_filt = ut.get_data_in_year_month(
        df_ausgaben, st.session_state["bilanz_selection"]
    )
    df_filt_agg = ut.aggregate_tag_per_months(df_filt)
    vis.plot_groups(df_filt_agg, obj=cols[0])

    tags = list(df_filt["Tag"].unique())
    tag = cont.segmented_control(
        "Segments", tags, selection_mode="single", label_visibility="collapsed"
    )
    d = df_filt[df_filt["Tag"] == tag].reset_index(drop=True)
    cont.dataframe(d[["Datum", "Betrag EUR", "Datum Erläuterung"]])
else:
    cont.empty()
