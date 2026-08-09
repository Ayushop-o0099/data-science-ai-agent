from services.csv_reader import CSVReader


class CorrelationTool:

    def analyze(self, file_path: str):

        df = CSVReader.read(file_path)

        numeric_df = df.select_dtypes(include=["number"])

        if numeric_df.shape[1] < 2:
            return {
                "correlation_matrix": {},
                "strong_correlations": [],
                "message": "Not enough numeric columns."
            }

        corr = numeric_df.corr(numeric_only=True)

        strong = []

        columns = corr.columns

        for i in range(len(columns)):
            for j in range(i + 1, len(columns)):

                value = corr.iloc[i, j]

                if abs(value) >= 0.70:

                    strong.append(
                        {
                            "feature_1": columns[i],
                            "feature_2": columns[j],
                            "correlation": round(float(value), 3)
                        }
                    )

        strong.sort(
            key=lambda x: abs(x["correlation"]),
            reverse=True
        )

        return {

            "correlation_matrix": corr.round(3).to_dict(),

            "strong_correlations": strong,

            "numeric_columns": list(numeric_df.columns)
        }