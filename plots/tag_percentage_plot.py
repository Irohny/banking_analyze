import plotly.express as px


def tag_percentage_plot(df, gehalt):
    df_plot = df.copy()

    # Berechne den Anteil vom Gehalt für jede Metrik
    for metric in ["mean", "median", "q25", "q75"]:
        df_plot[metric + "_percentage"] = abs(df_plot[metric]) / gehalt * 100

    # Entferne die Tags 'Gehalt' und 'Wohnung'
    for feat in ["Gehalt", "Wohnung"]:
        idx = df_plot[df_plot["Tag"] == feat].index
        df_plot = df_plot.drop(index=idx)

    # Berechnung der Rücklagen
    total_sums = df_plot.sum()
    n = len(df_plot)
    df_plot.at[n, "Tag"] = "Rücklagen"  # Setze Rücklagen-Tag
    for metric in ["mean", "median", "q25", "q75"]:
        value = 100 - total_sums.at[metric + "_percentage"]
        df_plot.at[n, metric + "_percentage"] = value if value > 0 else 0

    df_plot.rename(
        columns={
            "mean_percentage": "Mittelwert",
            "median_percentage": "Medianwert",
            "q25_percentage": "Obere Grenze",
            "q75_percentage": "Untere Grenze",
        },
        inplace=True,
    )

    # Daten in langes Format umwandeln für Plotly
    df_long = df_plot.melt(
        id_vars="Tag",
        value_vars=["Obere Grenze", "Medianwert", "Mittelwert", "Untere Grenze"],
        var_name="Metrik",
        value_name="Anteil",
    )

    # Rundung auf 1 Nachkommastelle
    df_long["Anteil"] = df_long["Anteil"].round(1)
    # Erstelle das gestapelte Balkendiagramm
    fig = px.bar(
        df_long,
        x="Anteil",
        y="Metrik",
        color="Tag",
        title="Anteil des Gehalts",
        labels={"Anteil": "Anteil (%)", "Metrik": ""},
        text="Anteil",
        orientation="h",
    )

    # Layout anpassen
    fig.update_traces(
        texttemplate="%{text:.1f}", textposition="inside", textfont_size=14
    )  # Text auf 1 Nachkommastelle runden und Schriftgröße erhöhen
    fig.update_layout(barmode="stack", xaxis_title="Anteil (%)", yaxis_title="")

    # Interaktive Legende
    fig.for_each_trace(
        lambda t: t.update(legendgroup=t.name, name=t.name)
    )  # Erlaubt das Filtern nach Tag-Kategorie
    fig.update_layout(legend_title_text="Tags")

    return fig
