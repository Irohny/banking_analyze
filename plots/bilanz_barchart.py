import streamlit as st
import pandas as pd
import plotly.graph_objs as go


def bilanz_barchart(
    df: pd.DataFrame, xfeature: str, yfeature: str, obj: st = None, day_width: int = 15
):
    df_plot = df[[xfeature, yfeature]].copy()
    df_plot["Monatsbilanz"] = df_plot[yfeature] - df_plot[yfeature].shift(1)
    df_plot = df_plot.dropna().reset_index(drop=True)
    df_plot["date"] = df_plot[xfeature]  # .astype(str)
    # Hinzufügen einer neuen Spalte zur Bestimmung der Farbe basierend auf dem Wert von 'Monatsbilanz'
    df_plot["color"] = df_plot["Monatsbilanz"].apply(
        lambda x: "blue" if x > 0 else "red"
    )
    # Erstellen des Plotly Balkendiagramms
    fig = go.Figure()

    # Hinzufügen der Balken manuell, um die Breite zu kontrollieren
    for i, row in df_plot.iterrows():
        fig.add_trace(
            go.Bar(
                x=[row["date"]],
                y=[row["Monatsbilanz"]],
                marker_color=row["color"],
                width=day_width * 86400000,  # 10 Tage in Mikrosekunden
                showlegend=False,
            )
        )

    # Anpassung der X-Achse und Layout
    fig.update_layout(
        xaxis=dict(
            tickformat="%Y-%m-%d",
            title_text="",
        ),
        yaxis=dict(
            title_text="",
        ),
        bargap=0.1,  # Abstand zwischen den Balken
    )
    obj.plotly_chart(
        fig, on_select=update_sst, selection_mode="points", key="bilanz_chart"
    )


def update_sst():
    value = st.session_state["bilanz_chart"]["selection"]["points"]
    if len(value) == 0:
        value = None
    else:
        value = pd.to_datetime(value[0]["label"])
    st.session_state["bilanz_selection"] = value
