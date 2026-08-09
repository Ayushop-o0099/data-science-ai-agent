from services.csv_reader import CSVReader


class MissingValuesTool:

    def analyze(self, file_path: str):

        df = CSVReader.read(file_path)

        missing = df.isnull().sum()

        total_missing = int(missing.sum())

        missing_percent = (
            (missing / len(df)) * 100
        ).round(2)

        result = {
            "total_missing": total_missing,
            "columns_with_missing": {
                column: int(count)
                for column, count in missing.items()
                if count > 0
            },
            "missing_percentage": {
                column: float(percent)
                for column, percent in missing_percent.items()
                if percent > 0
            },
            "complete_columns": [
                column
                for column in df.columns
                if missing[column] == 0
            ]
        }

        return result