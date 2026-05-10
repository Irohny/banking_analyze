import streamlit as st
from DataBase.database_migration import run_migrations

def reset_sst():
    st.session_state["bilanz_selection"] = None


def app(mode):
    # page layout
    st.set_page_config("Konto Auswertung", layout="wide")
    sbar = st.sidebar
    sbar.text("Version 1.2")
    page_dict = {
        "Konto": [
            st.Page(
                "pages/Uebersicht.py", title="Bilanz", icon=":material/monitoring:"
            ),
            st.Page(
                "pages/AusgabenTabelle.py",
                title="Kategorien",
                icon=":material/leaderboard:",
            ),
            st.Page("pages/Tagging.py", title="Tagging", icon=":material/sell:"),
        ],
        "Silbersegen": [
            st.Page(
                "pages/Wohnung.py", title="Wohnungsübersicht", icon=":material/house:"
            ),
            st.Page(
                "pages/Nebenkosten.py", title="Nebenkosten", icon=":material/payments:"
            ),
        ],
    }
    pg = st.navigation(page_dict)
    pg.run()


if __name__ == "__main__":
    mode = "prod"
    run_migrations()
    app(mode)
