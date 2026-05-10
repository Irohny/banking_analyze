import streamlit as st
import json

from Konnektoren.BaseConnector import BaseConnecotr
import utils as ut


def add_new_label_tag(tag: str, label: str, data: dict):
    data[tag].append(label)
    with open("./DataBase/taggs.json", "w") as f:
        json.dump(data, f)


def retagging_data():
    connector = BaseConnecotr()
    df = connector.tagging_ausgaben(st.session_state["ausgaben"].copy())
    df.to_csv("./DataBase/Ausgaben.csv", index=False)
    ut.ini_session_state(False)


########################################################
############### PAGE SCRIPT ############################
########################################################

ut.set_header()

with open("./DataBase/taggs.json", "r") as file:
    data = json.load(file)

cols = st.columns([2, 1])

# visualization
df_ausgaben = st.session_state["ausgaben"].copy()
cols[0].dataframe(
    df_ausgaben[df_ausgaben["Tag"] == "Sonstiges"][["Betrag EUR", "Datum Erläuterung"]],
    use_container_width=True,
)

# manipulation
choose_tag = cols[1].selectbox("Wähle Tag", data.keys())
cols[1].write(data[choose_tag])
new_label = cols[1].text_input("Neuer Filterbegriff")
cols[1].button(
    "Neues Label Einfügen",
    on_click=add_new_label_tag,
    args=(choose_tag, new_label, data),
)
cols[1].button("Retagging", on_click=retagging_data)
