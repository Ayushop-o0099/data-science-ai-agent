import pandas as pd


class CSVReader:

    @staticmethod
    def read(file_path):

        encodings = [

            "utf-8",
            "utf-8-sig",
            "latin1",
            "cp1252",
            "ISO-8859-1"

        ]

        for encoding in encodings:

            try:

                return pd.read_csv(
                    file_path,
                    encoding=encoding
                )

            except UnicodeDecodeError:
                continue

        raise Exception(
            "Unable to read CSV. Unsupported encoding."
        )