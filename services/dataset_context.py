class DatasetContextBuilder:
    """
    Builds a single text summary of all dataset tool outputs.
    This summary is later passed to the LLM so it can answer
    natural language questions about the dataset.
    """

    @staticmethod
    def build(tool_outputs: dict) -> str:

        lines = []

        # =====================================================
        # Dataset Profile
        # =====================================================

        profile = tool_outputs.get("profile")

        if profile:

            lines.append("===== DATASET PROFILE =====")

            lines.append(f"Rows: {profile.get('rows')}")

            lines.append(f"Columns: {profile.get('columns')}")

            lines.append(
                f"Duplicate Rows: {profile.get('duplicates')}"
            )

            lines.append(
                f"Memory Usage (MB): {profile.get('memory_usage_mb')}"
            )

            missing = profile.get(
                "missing_values",
                {}
            )

            lines.append(
                f"Total Missing Values: {sum(missing.values())}"
            )

            numeric = profile.get(
                "numeric_columns",
                []
            )

            categorical = profile.get(
                "categorical_columns",
                []
            )

            lines.append(
                f"Numeric Columns ({len(numeric)}): "
                + ", ".join(numeric)
            )

            lines.append(
                f"Categorical Columns ({len(categorical)}): "
                + ", ".join(categorical)
            )

            lines.append("")

        # =====================================================
        # Statistics
        # =====================================================

        stats = tool_outputs.get("statistics")

        if stats:

            lines.append("===== STATISTICS =====")

            lines.append(
                f"Rows: {stats.get('rows')}"
            )

            lines.append(
                f"Columns: {stats.get('columns')}"
            )

            lines.append(
                f"Duplicate Rows: {stats.get('duplicate_rows')}"
            )

            lines.append(
                f"Memory Usage: {stats.get('memory_usage_mb')} MB"
            )

            lines.append("")

        # =====================================================
        # Missing Values
        # =====================================================

        missing = tool_outputs.get("missing_values")

        if missing:

            lines.append("===== MISSING VALUES =====")

            lines.append(
                f"Total Missing Values: {missing.get('total_missing')}"
            )

            cols = missing.get(
                "columns_with_missing",
                {}
            )

            if cols:

                for column, value in cols.items():

                    percent = (
                        missing["missing_percentage"][column]
                    )

                    lines.append(
                        f"{column}: {value} ({percent}%)"
                    )

            else:

                lines.append(
                    "No missing values detected."
                )

            lines.append("")

        # =====================================================
        # Correlation
        # =====================================================

        corr = tool_outputs.get("correlation")

        if corr:

            lines.append("===== CORRELATIONS =====")

            strong = corr.get(
                "strong_correlations",
                []
            )

            if strong:

                for item in strong[:15]:

                    lines.append(
                        f"{item['feature_1']} ↔ "
                        f"{item['feature_2']} "
                        f"({item['correlation']})"
                    )

            else:

                lines.append(
                    "No strong correlations."
                )

            lines.append("")

        # =====================================================
        # AutoML
        # =====================================================

        automl = tool_outputs.get("automl")

        if automl:

            lines.append("===== AUTOML =====")

            lines.append(
                f"Problem Type: {automl.get('problem_type')}"
            )

            lines.append(
                f"Target Column: {automl.get('target_column')}"
            )

            lines.append("Recommended Models:")

            for model in automl.get(
                "recommended_models",
                []
            ):

                lines.append(
                    f"- {model['name']}: {model['reason']}"
                )

            lines.append("")

        # =====================================================
        # Data Quality
        # =====================================================

        quality = tool_outputs.get("quality")

        if quality:

            lines.append("===== DATA QUALITY =====")

            lines.append(
                f"Rows: {quality.get('rows')}"
            )

            lines.append(
                f"Columns: {quality.get('columns')}"
            )

            lines.append(
                f"Duplicates: {quality.get('duplicates')}"
            )

            lines.append(
                f"Memory Usage: {quality.get('memory_mb')} MB"
            )

            lines.append(
                f"Constant Columns: "
                f"{quality.get('constant_columns')}"
            )

            lines.append(
                f"High Cardinality Columns: "
                f"{quality.get('high_cardinality')}"
            )

            lines.append("")

        # =====================================================
        # Fallback
        # =====================================================

        if not lines:

            return (
                "No dataset information is currently available."
            )

        return "\n".join(lines)