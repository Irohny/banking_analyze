import pandas as pd
import numpy as np
import tabula.io
import re
import streamlit as st
from typing import List

from Konnektoren.BaseConnector import BaseConnecotr
import DataBase.database_handling as dh


PDF_TABLE_COLUMNS = ["Datum Erläuterung", "Unnamed: 0", "Unnamed: 1", "Betrag EUR"]


class DataExtraction(BaseConnecotr):
    def __init__(self, path="./", mode="dev"):
        self.mode = mode
        self.database_path = path + "DataBase/"
        self.raw_data_path = path + "Kontoauszüge/"
        self.extracted_files = pd.DataFrame(columns=["Files"])
        self.df_konto = pd.DataFrame(
            columns=["Datum", "Betrag EUR", "Datum Erläuterung"]
        )
        self.df_ausgaben = pd.DataFrame(
            columns=["Datum", "Betrag EUR", "Datum Erläuterung", "Tag", "Subtag"]
        )
        self._has_loaded_saved_data = False

    def load_saved_data(self):
        self.extracted_files, self.df_konto, self.df_ausgaben = self.load_aggregated_data(
            self.database_path, self.mode
        )
        self._has_loaded_saved_data = True
        return self

    def import_new_files(self):
        if not self._has_loaded_saved_data:
            self.load_saved_data()
        self.load_and_process_raw_data()
        return self

    def get_data(self):
        if not self._has_loaded_saved_data:
            self.load_saved_data()
        return super().get_data()

    def load_and_process_raw_data(self, path: str = "./") -> None:
        """
        Method for reading data from pdf files and saving them to the DataBase
        """
        # find all files in folder
        files = self.finde_all_files(root_path=self.raw_data_path)

        # select new files from all loaded files
        files = self.__remove_processed_files(files, self.extracted_files)
        # extract raw data from files
        data = self.__get_tables(files)
        # preprocess data
        df_konto_new, df_ausgaben_new = self.__clean_data(data)
        # combine data
        self.df_konto = self.__combine_data(df_konto_new, self.df_konto)
        self.df_ausgaben = self.__combine_data(df_ausgaben_new, self.df_ausgaben)
        self.extracted_files = self.__combine_data(
            self.extracted_files, pd.DataFrame(files, columns=["Files"])
        )
        self.__save_data(self.database_path, self.mode)

    def __combine_data(self, df1: pd.DataFrame, df2: pd.DataFrame) -> pd.DataFrame:
        """
        Mehtod for combining two dataframes and keeping date columns in right format

        :param df1: first Dataframe
        :param df2: second dataframe
        :return df_result: combined dataframe
        """
        df_res = pd.concat([df1, df2]).reset_index(drop=True)
        if "Datum" in list(df_res.columns):
            df_res["Datum"] = pd.to_datetime(df_res["Datum"])
            df_res.sort_values(by="Datum", inplace=True, ignore_index=True)

        return df_res

    def __save_data(self, path: str, mode: str = "prod"):
        """
        Method for saving the 3 basic datframes as a csv file
        Saving Ausgaben, Monthly Konto and Extracted Files

        :param path: of database folder
        """
        dh.save_dashboard_data(self.df_konto, self.df_ausgaben, self.extracted_files)

    def __remove_processed_files(
        self, files: List[str], extracted_files: pd.DataFrame
    ) -> List[str]:
        """
        Method for removing duplication from two lists and keep only none duplicate
        items from files list

        :param files: list of loaded files
        :param extraced_files: list of processed files removing for faster processing of only new data
        :return: list of not processed files
        """
        ds = pd.Series(files)
        if extracted_files.empty or "Files" not in extracted_files.columns:
            return ds.to_list()
        idx = ds[~(ds.isin(extracted_files["Files"].to_list()))].index
        return ds.loc[idx].to_list()

    def __get_tables(_self, files):
        """
        Methof for processing data from new files
        1. Reading PDF
        2. Getting Tables and Konverting columns to right names
        """
        if not files:  # Prüfen, ob die Liste leer ist
            return pd.DataFrame()

        df = []
        n = len(files)
        progbar = st.progress(0, f"Processing {n} new files")

        for i, file in enumerate(files):
            tables = tabula.io.read_pdf(
                file, pages="all", stream=True, java_options="-Xms256m -Xmx2g"
            )

            # Primär bleibt der exakte Match aktiv; nur bei kleinen Header-Abweichungen
            # normalisieren wir in dasselbe erwartete Schema.
            filtered_tables = []
            for table in tables:
                normalized_table = _self.__normalize_pdf_table(table)
                if normalized_table is not None:
                    filtered_tables.append(normalized_table)

            df.extend(filtered_tables)
            progbar.progress((i + 1) / n, f"Processed {i + 1}/{n}")

        if df:
            return pd.concat(df).reset_index(drop=True)
        else:
            return pd.DataFrame()

    def __normalize_pdf_table(self, table: pd.DataFrame) -> pd.DataFrame | None:
        columns = list(table.columns)
        if columns == PDF_TABLE_COLUMNS:
            return table

        if len(columns) != len(PDF_TABLE_COLUMNS):
            return None

        normalized_columns = [self.__normalize_column_name(column) for column in columns]
        if normalized_columns[0] != self.__normalize_column_name(PDF_TABLE_COLUMNS[0]):
            return None
        if normalized_columns[-1] != self.__normalize_column_name(PDF_TABLE_COLUMNS[-1]):
            return None
        if not all(column.startswith("unnamed:") for column in normalized_columns[1:3]):
            return None

        normalized_table = table.copy()
        normalized_table.columns = PDF_TABLE_COLUMNS
        return normalized_table

    def __normalize_column_name(self, column_name) -> str:
        value = str(column_name).strip()
        value = re.sub(r"\s+", " ", value)
        return value.casefold()

    def __clean_data(self, df):
        if df.empty:
            return pd.DataFrame(), pd.DataFrame()
        # remove combine rows
        df = self.__combine_splitted_rows(df)
        # extract date from description
        df["Datum"] = pd.to_datetime(df["Datum Erläuterung"].apply(self.__extract_date))
        # convert 'Betrag EUR' from string to float
        df["Betrag EUR"] = df["Betrag EUR"].apply(self.__string_as_float)
        # divide kontostand data and ausgaben data from dataframe
        df_konto, df_ausgaben = self.__divide_table(df)
        # tagging ausgaben
        df_ausgaben = self.tagging_ausgaben(df_ausgaben)
        # remove duplicates and sort values in time order
        df_konto.drop_duplicates(subset=["Datum", "Datum Erläuterung"], inplace=True)
        df_konto.sort_values(by="Datum", ascending=True, inplace=True)
        df_konto.reset_index(drop=True, inplace=True)
        # porcess ausgaben data
        df_ausgaben.sort_values(by="Datum", ascending=True, inplace=True)
        return df_konto, df_ausgaben

    def __combine_splitted_rows(self, df):
        idx_nan = df[df["Betrag EUR"].isna()].index
        idx_notna = df[df["Betrag EUR"].notna()].index
        idx_dict = self.__group_index(idx_nan, idx_notna)
        for key in idx_dict:
            if len(idx_dict[key]) > 0:
                for idx in idx_dict[key]:
                    df.at[key, "Datum Erläuterung"] = (
                        str(df.at[key, "Datum Erläuterung"])
                        + " "
                        + str(df.at[idx, "Datum Erläuterung"])
                    )
        df = df[df["Betrag EUR"].notna()].reset_index(drop=True)
        df = df[df["Datum Erläuterung"].notna()].reset_index(drop=True)
        df.drop(columns=["Unnamed: 0", "Unnamed: 1"], inplace=True)
        return df

    def __group_index(self, zahlen_liste, referenz_liste):
        gruppierte_dict = {}
        max_zahl = np.max(referenz_liste)
        for idx, ref in enumerate(referenz_liste):
            gruppierte_dict[ref] = []
            for zahl in zahlen_liste:
                if zahl > max_zahl and ref == max_zahl:
                    gruppierte_dict[ref].append(zahl)
                elif referenz_liste[idx] < zahl < referenz_liste[idx + 1]:
                    gruppierte_dict[ref].append(zahl)

        return gruppierte_dict

    def __extract_date(self, text):
        # Definiere das Regex-Pattern für das Datum im Format dd.mm.yyyy
        datum_regex = r"(\d{2}\.\d{2}\.\d{4})"

        # Suche nach dem Datum im Text
        match = re.search(datum_regex, text)

        # Wenn ein Datum gefunden wurde, gib es zurück, ansonsten gib None zurück
        if match:
            return match.group(1)
        else:
            return None

    def __string_as_float(self, x):
        x_split = x.split(",")
        value = float(x_split[0].replace(".", ""))
        sign = np.sign(value)
        value = abs(value)
        if len(x_split) > 1:
            value += float(x_split[1]) / 100
        return sign * value

    def __extract_kontostand(self, x):
        return "Kontostand am" in x

    def __divide_table(self, df):
        ds = df["Datum Erläuterung"].apply(self.__extract_kontostand)
        df_konto = df[ds].reset_index(drop=True)
        df_ausgaben = df[~ds].reset_index(drop=True)
        return df_konto, df_ausgaben
