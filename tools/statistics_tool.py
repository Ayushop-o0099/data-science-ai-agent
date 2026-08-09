from services.csv_reader import CSVReader


class StatisticsTool:

    def analyze(self, file_path: str):

        df = CSVReader.read(file_path)

        numeric_df = df.select_dtypes(include=["number"])

        result = {
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": list(df.columns),
            "data_types": df.dtypes.astype(str).to_dict(),
            "describe": numeric_df.describe().to_dict(),
            "missing_values": df.isna().sum().astype(int).to_dict(),
            "missing_percentages": (df.isna().mean() * 100).round(2).to_dict(),
            "unique_values": df.nunique(dropna=False).astype(int).to_dict(),
            "negative_counts": {
                column: int((numeric_df[column] < 0).sum())
                for column in numeric_df.columns
            },
            "zero_counts": {
                column: int((numeric_df[column] == 0).sum())
                for column in numeric_df.columns
            },
            "memory_usage_mb": round(
                df.memory_usage(deep=True).sum() / (1024 * 1024),
                2
            ),
            "duplicate_rows": int(df.duplicated().sum())
        }

        return result
