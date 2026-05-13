import pandas as pd
from typing import List
import os
import DataBase.database_handling as dh


class BaseConnecotr:
    def __init__(self):
        self.basis_columns = ["Betrag EUR", "Datum", "Tag", "Subtag", "Erläuterung"]

    def load_and_process_raw_data():
        """
        Method for loading and processing data from raw kontoauszüge
        has to implemented for each Bank seperatly in an independent connector
        """
        pass

    def load_aggregated_data(self, path: str, mode: str = "prod") -> List[pd.DataFrame]:
        """
        Method for loading save Data for Dashboard visualization

        :param path: path to DataBase folder
        :return df_extracted: dataframe with extracted files from Raw files (Kontoauszüge)
        :return df_konto_saved: monthly konto data
        :return  df_ausgaben_saved: saved data on daily level
        """
        df_konto_saved = dh.fetch_konto_dataframe()
        df_ausgaben_saved = dh.fetch_ausgaben_dataframe()
        df_extracted = dh.fetch_extracted_files_dataframe()

        # Einmalige Kompatibilität: bestehende CSV-Daten in die DB übernehmen.
        if df_konto_saved.empty and df_ausgaben_saved.empty:
            loaded = dh.bootstrap_dashboard_data_from_csv(path, mode)
            if loaded:
                df_konto_saved = dh.fetch_konto_dataframe()
                df_ausgaben_saved = dh.fetch_ausgaben_dataframe()
                df_extracted = dh.fetch_extracted_files_dataframe()

        return df_extracted, df_konto_saved, df_ausgaben_saved

    def get_data(self):
        """
        Method for getting the saved data from databse folder

        :return df_konto: montly konto data
        :return df_ausgaben: lowest level konto transaktion data daily based
        """
        self.df_ausgaben = self.__preprocess_data(self.df_ausgaben)
        return self.df_konto, self.df_ausgaben

    def __preprocess_data(self, df):
        """
        Method for extracting more data from minimal saved data
        ------------
        1. Extracting year and month
        """
        df["Jahr"] = df["Datum"].dt.year
        df["Monat"] = df["Datum"].dt.month
        return df

    def __tagging_with_key_words(self, x: str) -> List[str]:
        """
        Method for tagging description from string in defined groups
        :param x: description
        :return kw: keyword tag
        :return word: subtag
        --------
        using keyword rules from database
        """
        description = "" if pd.isna(x) else str(x)
        description_normalized = description.casefold()

        for kw in self.key_words:

            if len(self.key_words[kw]) == 0:
                continue
            for word in self.key_words[kw]:
                keyword = str(word).strip()
                if keyword and keyword.casefold() in description_normalized:
                    return kw, word

        return "Sonstiges", description

    def tagging_ausgaben(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Method for handling the tagging of the transaction descriptions
        :param df: ausgaben datframe
        :return df: ausgaben dataframe with new descriptions
        """
        self.key_words = dh.fetch_tag_rules()
        if not self.key_words:
            self.key_words = {"Sonstiges": []}
        # handling taggs and subtags
        gruppe_key = df["Datum Erläuterung"].apply(self.__tagging_with_key_words)
        df["Tag"] = ""
        df["Subtag"] = ""
        for idx, liste in enumerate(gruppe_key):
            df.at[idx, "Tag"] = liste[0]
            df.at[idx, "Subtag"] = liste[1]
        return df

    def finde_all_files(
        self, root_path: str, document_format: str = ".pdf"
    ) -> List[str]:
        """
        Method for finding all files in directory of subdirectories
        :param root: highest folder for searching
        :return result: list of all documents
        """
        result = []

        for path, dirs, files in os.walk(root_path):
            result.extend(
                os.path.join(path, name)
                for name in files
                if name.lower().endswith((document_format))
            )
        return result
