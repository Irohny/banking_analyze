import streamlit as st
import pandas as pd
import utils as ut
import DataBase.database_handling as dh
from config import DatabaseTabellen
import numpy as np

def save_inputs(
    df_umlegbar: pd.DataFrame, df_miete: pd.DataFrame, df_whg_cost: pd.DataFrame, year: int
):
    data_list = [{
        "Position":str(row["Abrechnungsposition"]),
        "Betrag_EUR":float(row["Betrag Wohnung [€]"]),
        "Jahr":int(year),
        "Umlegbar":True
    } for _, row in df_umlegbar.iterrows() if float(row["Betrag Wohnung [€]"])>0]

    data_list.extend([{
        "Position":str(row["Abrechnungsposition"]),
        "Betrag_EUR":float(row["Betrag Wohnung [€]"]),
        "Jahr":int(year),
        "Umlegbar":False
    } for _, row in df_whg_cost.iterrows() if float(row["Betrag Wohnung [€]"])>0])

    for data in data_list:
        dh.insert_or_update(DatabaseTabellen.NEBENKOSTEN_UMLAGE, data, ["Position", "Jahr"])

    miete = [{
        "Monat":str(row["Monat"]),
        "Miete":float(row["Miete"]),
        "Nebenkosten":float(row["Nebenkosten"]),
        "Hausgeld":float(row["Hausgeld"]),
        "Jahr":int(year)
        } for _, row in df_miete.iterrows() if any([row["Miete"] >0, row['Hausgeld']>0, row["Nebenkosten"]>0])]
    for data in miete:
        print(data)
        dh.insert_or_update(DatabaseTabellen.NEBENKOSTEN_ZAHLUNG, data, ["Monat", "Jahr"])



def save_type_in_database():
    dh.upsert_nebenkosten_types(
        position = st.session_state["add_nebenkosten_typ"],
        umlegbar = st.session_state["nebenkosten_type_umlegbar"]
    )


def export_to_latex(df:pd.DataFrame, year:int):
    a = df.copy(deep=True)
    b = {
        "Gesamt":bk_angefallen,
        "Gezahlt":bkvz,
        "Guthaben":bkvz-bk_angefallen,
        }
    n = len(a)
    c = 1
    for key, value in b.items():
        a.at[n+c, "Abrechnungsposition"] = key
        a.at[n+c, "Betrag Wohnung [€]"] = np.round(value, 2)
        c += 1
    a.to_latex(f"Nebenkostenabrechnung_{year}.txt", index=False, float_format="%.2f")

########################################################
############### PAGE SCRIPT ############################
########################################################

ut.set_header()

cols = st.columns(2)
form = cols[0].form("Jahrauswahl", border=False)
form_col = form.columns(3, vertical_alignment="bottom")
year = form_col[0].number_input("Jahr", min_value=2022, step=1)
form_col[1].form_submit_button("Laden/Erstellen")

form2 = cols[1].form("Nebenkosten")
form2_col = form2.columns([2,1])
form2_col[0].text_input("Nebenkosten Typ hinzufügen:", key="add_nebenkosten_typ")
form2_col[1].toggle("Umlegbar:", key="nebenkosten_type_umlegbar")
form2.form_submit_button("Hinzufügen", on_click=save_type_in_database)

nk_types = dh.fetch_nebenkosten_types(is_umlegbar=True)
df = pd.DataFrame(
    [nk['Position'] for nk in nk_types],
    columns=["Abrechnungsposition"])
df["Betrag Wohnung [€]"] = 0.0
nk_umlagen = dh.fetch_nebenkosten_umlagen(year, True)
if nk_umlagen:
    df.set_index("Abrechnungsposition", inplace=True)
    for umlage in nk_umlagen:
        df.at[umlage['Position'], "Betrag Wohnung [€]"] = float(umlage["Betrag_EUR"])
    df.reset_index(inplace=True)

df_miete = pd.DataFrame(columns=["Monat", "Miete", "Nebenkosten", "Hausgeld"])
df_miete["Monat"] = [
    "Janunar",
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
df_miete["Miete"] = 0.0
df_miete["Nebenkosten"] = 0.0
df_miete["Hausgeld"] = 0.0
zahlungen = dh.fetch_nebenkosten_zahlung(year)
if zahlungen:
    df_miete.set_index("Monat", inplace=True)
    for zahlung in zahlungen:
        for key in ["Miete", "Nebenkosten", "Hausgeld"]:
            df_miete.at[zahlung['Monat'], key] = float(zahlung[key])
    df_miete.reset_index(inplace=True)


nk_types = dh.fetch_nebenkosten_types(is_umlegbar=False)
df_whg_cost = pd.DataFrame(
    [nk['Position'] for nk in nk_types],
    columns=["Abrechnungsposition"])
df_whg_cost["Betrag Wohnung [€]"] = 0.0
nk_umlagen = dh.fetch_nebenkosten_umlagen(year, False)
if nk_umlagen:
    df_whg_cost.set_index("Abrechnungsposition", inplace=True)
    for umlage in nk_umlagen:
        df_whg_cost.at[umlage['Position'], "Betrag Wohnung [€]"] = float(umlage["Betrag_EUR"])
    df_whg_cost.reset_index(inplace=True)

verteilungs_optionen = ["direkt", "Anteil", "Abrechnung"]
st.subheader(f"Nebenkosten für das Jahr {year}")
cols = st.form("Tabelle").columns([3, 3, 3])

# monatliche zahlungen
cols[1].subheader("Montatliche Zahlungen")
df_miete = cols[1].data_editor(
    df_miete,
    use_container_width=True,
    column_config={
        "verteilt nach": st.column_config.SelectboxColumn(
            "verteilt nach",
            options=verteilungs_optionen,
        )
    },
)
# nicht umlegbare Ausgaben
cols[2].subheader("Nicht umlagefähige Kosten")
df_whg_cost = cols[2].data_editor(
    df_whg_cost, num_rows="dynamic", use_container_width=True
)

# umlegbare ausgaben
cols[0].subheader("Umlagefähige Kosten")
df = cols[0].data_editor(df, num_rows="dynamic", use_container_width=True)

cols[2].form_submit_button(
    "Speichern/Berechnen", on_click=save_inputs, args=(df, df_miete, df_whg_cost, year)
)

ausw = st.container()
ausw.header(f"Bilanzen  vom 1.Januar bis 31.Dezember {year}")
cols = ausw.columns(6)

kaltmiete = df_miete["Miete"].astype(float).sum()
cols[0].metric("Kaltmiete Gesamt [€]", f"{kaltmiete:,.2f}")
# betriebskoatenvorauszahlung
bkvz = df_miete["Nebenkosten"].astype(float).sum()
cols[1].metric("Nebenkosten Vorauszahlung Gesamt [€]", f"{bkvz:,.2f}")
# angefallenden Betriebskosten
bk_angefallen = (
    df["Betrag Wohnung [€]"].astype(float).sum()
)
tmp = (
    df
    .copy()
    .set_index("Abrechnungsposition")
)
grundsteuer = float(tmp.at["Grundsteuer", "Betrag Wohnung [€]"])
cols[1].metric("Betriebskosten [€]", f"{bk_angefallen:,.2f}")
cols[1].metric("Guthaben Mieter[€]", f"{bkvz-bk_angefallen:,.2f}")
# zahlungen auf das hausgeldkonto
hgeld = df_miete["Hausgeld"].astype(float).sum()
cols[2].metric("Hausgeld Vorauszahlungen", f"{hgeld:,.2f}")
# eigenkapital
eigenk = df_whg_cost["Betrag Wohnung [€]"].sum()
cols[2].metric("Nicht umlagefähige Kosten", f"{eigenk:,.2f}")
# guthaben hausgeldkonto
gut_hgeld = hgeld - bk_angefallen - eigenk + grundsteuer
cols[2].metric("Guthaben Hausgeld", f"{gut_hgeld:,.2f}")
# Bilanz Wohnung
bilianz = kaltmiete - eigenk
color = "green" if bilianz >= 0 else "red"
cols[0].metric(f":{color}[Bilanz]", f"{bilianz:,.2f}")
cols[0].button("Export", on_click=export_to_latex, args=(df, year))
