from services.csv_reader import CSVReader


class DataQualityTool:

    def analyze(self, file_path: str):

        df = CSVReader.read(file_path)

        report = {}

        report["rows"] = len(df)
        report["columns"] = len(df.columns)

        report["duplicates"] = int(df.duplicated().sum())

        report["missing"] = (
            df.isnull()
            .sum()
            .to_dict()
        )

        report["constant_columns"] = [

            col

            for col in df.columns

            if df[col].nunique() <= 1

        ]

        report["numeric_columns"] = list(

            df.select_dtypes(
                include="number"
            ).columns

        )

        report["categorical_columns"] = list(

            df.select_dtypes(
                exclude="number"
            ).columns

        )

        report["high_cardinality"] = [

            col

            for col in report["categorical_columns"]

            if df[col].nunique() > 50

        ]

        report["infinite_values"] = {}

        for col in report["numeric_columns"]:

            report["infinite_values"][col] = int(
                df[col].isin(
                    [float("inf"), float("-inf")]
                ).sum()
            )

        report["memory_mb"] = float(
            round(
                df.memory_usage(deep=True).sum()/1024/1024,
                2
            )
        )

        return report