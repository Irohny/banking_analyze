import streamlit as st
import pandas as pd


class Visualization:
    def __init__(self):
        pass

    def plot_timeline(
        self,
        df: pd.DataFrame,
        xfeature: str,
        yfeature: str,
        pred: pd.DataFrame = pd.DataFrame(),
        obj: st = None,
    ):
        """
        Plottet eine Zeitachse mit tatsächlichen und prognostizierten Werten.

        Parameters:
            df (pd.DataFrame): Der DataFrame mit den Daten.
            xfeature (str): Der Name der Spalte, die für die x-Achse verwendet wird.
            yfeature (str): Der Name der Spalte, die für die y-Achse verwendet wird.
            pred (pd.DataFrame): Der DataFrame mit den prognostizierten Werten (optional).
            obj: Das Objekt für das Plotting (optional).
        """

        # Arbeite auf einer lokalen Kopie, um Seiteneffekte zu vermeiden.
        df_base = df[[xfeature, yfeature]].copy()
        df_base["Legende"] = "Data"

        # Überprüfe, ob Vorhersagen vorliegen
        if not pred.empty:
            # Berechne die Gesamtausgaben aus den Vorhersagen
            total_expenses = pred["median"].sum()

            # Erstelle DataFrame für Vorhersagen
            df_forecast = pd.DataFrame(columns=[xfeature, yfeature, "Legende"])
            last_date = df_base[xfeature].tail(1).iloc[0]

            # Fülle den Vorhersagedatenrahmen
            df_forecast[xfeature] = [last_date, last_date + pd.Timedelta("30d")]
            df_forecast[yfeature] = [
                df_base[yfeature].tail(1).iloc[0],
                df_base[yfeature].tail(1).iloc[0] + total_expenses,
            ]
            df_forecast["Legende"] = ["Forecast", "Forecast"]

            # Kombiniere die Datenrahmen
            df_plot = pd.concat(
                [df_base[[xfeature, yfeature, "Legende"]].copy(), df_forecast],
                ignore_index=True,
            )
        else:
            # Wenn keine Vorhersagen vorhanden sind, arbeite nur mit dem ursprünglichen DataFrame
            df_plot = df_base[[xfeature, yfeature, "Legende"]].copy()

        # Konvertiere das Datum in einen String für die Anzeige
        df_plot["date"] = df_plot[xfeature]

        # Plotte die Daten
        obj.line_chart(
            df_plot,
            x="date",
            y=yfeature,
            color="Legende",
            x_label="Monat/Jahr",
            y_label="",
        )

    def plot_groups(self, ergebnis: pd.DataFrame, obj: st = None):
        erg = ergebnis[~ergebnis["Tag"].isin(["Gehalt", "Wohnung"])].reset_index(
            drop=True
        )
        for c in erg:
            if c == "Tag":
                continue
            erg[c] = abs(erg[c])
        order = ["Tag", "q25", "median", "q75"]
        obj.bar_chart(
            erg[order],
            x="Tag",
            y=order[1:],
            color=[[0, 0, 255], [255, 0, 0], [0, 255, 0]],
            stack="layered",
            x_label="",
            y_label="",
        )

    def get_date_as_str(self, x):
        day = x.day
        month = x.month
        year = x.year
        return f"{day}-{month}-{year}"
