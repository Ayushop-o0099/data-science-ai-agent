from services.csv_reader import CSVReader


class DataProfiler:

    def profile(self, file_path: str):

        df = CSVReader.read(file_path)

        numeric = df.select_dtypes(include="number").columns.tolist()

        categorical = df.select_dtypes(
            exclude="number"
        ).columns.tolist()

        report = {

            "rows": len(df),

            "columns": len(df.columns),

            "column_names": df.columns.tolist(),

            "duplicates": int(df.duplicated().sum()),

            "memory_usage_mb": round(
                df.memory_usage(deep=True).sum()/1024/1024,
                2
            ),

            "numeric_columns": numeric,

            "categorical_columns": categorical,

            "data_types": df.dtypes.astype(str).to_dict(),

            "missing_values": (
                df.isnull().sum().to_dict()
            ),

            "summary": (
                df.describe(include="all")
                .fillna("")
                .to_dict()
            )

        }

        return report