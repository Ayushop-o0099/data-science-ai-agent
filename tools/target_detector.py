from services.csv_reader import CSVReader

import pandas as pd


class TargetDetector:

    def detect(self, file_path: str):

        df = CSVReader.read(file_path)

        result = {

            "target_column": None,

            "problem_type": "Unknown",

            "reason": ""

        }

        # -------------------------------------
        # Common Target Names
        # -------------------------------------

        common_targets = [

            "target",
            "label",
            "class",
            "output",
            "result",
            "prediction",
            "price",
            "salary",
            "survived",
            "species",
            "diagnosis",
            "income"

        ]

        lower_columns = {

            c.lower(): c

            for c in df.columns

        }

        # -------------------------------------
        # Find Common Target Column
        # -------------------------------------

        for target in common_targets:

            if target in lower_columns:

                column = lower_columns[target]

                result["target_column"] = column

                break

        # -------------------------------------
        # Otherwise Assume Last Column
        # -------------------------------------

        if result["target_column"] is None:

            result["target_column"] = df.columns[-1]

        target = result["target_column"]

        dtype = df[target].dtype

        unique = df[target].nunique()

        # -------------------------------------
        # Time Series
        # -------------------------------------

        if "date" in target.lower():

            result["problem_type"] = "Time Series"

            result["reason"] = "Target appears to be a date column."

            return result

        # -------------------------------------
        # Classification
        # -------------------------------------

        if dtype == object:

            result["problem_type"] = "Classification"

            result["reason"] = "Categorical target detected."

            return result

        if unique <= 20:

            result["problem_type"] = "Classification"

            result["reason"] = "Small number of unique target values."

            return result

        # -------------------------------------
        # Regression
        # -------------------------------------

        if pd.api.types.is_numeric_dtype(dtype):

            result["problem_type"] = "Regression"

            result["reason"] = "Continuous numeric target."

            return result

        return result