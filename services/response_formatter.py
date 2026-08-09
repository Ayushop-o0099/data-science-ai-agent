class ResponseFormatter:

    @staticmethod
    def business_analysis(data):
        text = "# Computed Retail Business Analysis\n\n"
        text += f"- Source rows: **{data.get('source_rows', 0):,}**\n"
        text += f"- Positive completed-sales rows: **{data.get('completed_positive_rows', 0):,}**\n"
        text += f"- Excluded return/cancellation/invalid rows: **{data.get('excluded_rows', 0):,}**\n"
        text += f"- Positive sales revenue: **£{data.get('positive_revenue', 0):,.2f}**\n\n"
        sections = [
            ("Top Products by Quantity", "top_products_by_quantity", "quantity", False),
            ("Top Products by Revenue", "top_products_by_revenue", "revenue", True),
            ("Top Countries by Revenue", "top_countries_by_revenue", "revenue", True),
            ("Most Valuable Known Customers", "top_customers_by_revenue", "revenue", True),
        ]
        for title, key, value_key, currency in sections:
            text += f"## {title}\n\n"
            for index, item in enumerate(data.get(key, []), 1):
                value = item.get(value_key, 0)
                shown = f"£{value:,.2f}" if currency else f"{value:,}"
                text += f"{index}. **{item.get('name')}** — {shown}\n"
            text += "\n"
        text += "## Busiest Months by Revenue\n\n"
        for index, item in enumerate(data.get("busiest_months_by_revenue", []), 1):
            text += f"{index}. **{item.get('period')}** — £{item.get('revenue', 0):,.2f}\n"
        text += "\n## Filters Applied\n\n"
        for rule in data.get("filters", []):
            text += f"- {rule}\n"
        text += "\nAll rankings were calculated from the uploaded file; no values were estimated by the language model."
        return text

    # This later definition intentionally replaces the legacy summary-only
    # formatter above with the full computed statistics requested by users.
    @staticmethod
    def statistics(stats):
        text = "# Statistics Summary\n\n"
        text += f"- Rows: **{stats['rows']:,}**\n"
        text += f"- Columns: **{stats['columns']}**\n"
        text += f"- Duplicate rows: **{stats['duplicate_rows']:,}**\n"
        text += f"- Memory usage: **{stats['memory_usage_mb']} MB**\n\n"
        text += "## Column Profile\n\n"
        text += "| Column | Type | Unique | Missing | Missing % |\n"
        text += "|---|---:|---:|---:|---:|\n"
        for col in stats["column_names"]:
            text += (
                f"| {col} | {stats['data_types'].get(col)} | "
                f"{stats.get('unique_values', {}).get(col, 0):,} | "
                f"{stats.get('missing_values', {}).get(col, 0):,} | "
                f"{stats.get('missing_percentages', {}).get(col, 0):.2f}% |\n"
            )
        text += "\n## Numeric Statistics\n\n"
        for col, values in stats.get("describe", {}).items():
            text += f"### {col}\n\n"
            text += f"- Count: **{values.get('count', 0):,.0f}**\n"
            text += f"- Mean: **{values.get('mean', 0):,.3f}**\n"
            text += f"- Standard deviation: **{values.get('std', 0):,.3f}**\n"
            text += f"- Minimum: **{values.get('min', 0):,.3f}**\n"
            text += f"- Median: **{values.get('50%', 0):,.3f}**\n"
            text += f"- Maximum: **{values.get('max', 0):,.3f}**\n"
            text += f"- Negative values: **{stats.get('negative_counts', {}).get(col, 0):,}**\n"
            text += f"- Zero values: **{stats.get('zero_counts', {}).get(col, 0):,}**\n\n"
        return text

    @staticmethod
    def clean_and_retrain(cleaning, automl):
        text = "# Dataset Cleaned and Model Retrained\n\n## Cleaning performed\n\n"
        for change in cleaning.get("changes", []):
            text += f"- {change}\n"
        text += f"\n- Rows before: **{cleaning.get('before', {}).get('rows', 0):,}**\n"
        text += f"- Rows after: **{cleaning.get('after', {}).get('rows', 0):,}**\n\n"
        text += ResponseFormatter.automl(automl)
        return text

    @staticmethod
    def time_series_forecast(data):
        if not data.get("trained"):
            return "The time-series model could not be trained."
        metrics = data.get("metrics", {})
        text = "# Demand Forecast Complete\n\n"
        text += f"I trained a real **{data.get('model_type', 'LSTM')}** model using **{data.get('date_column')}** as time and **{data.get('value_column')}** as demand.\n\n"
        text += "## Validation\n\nThe split is chronological, so future periods were not used to train the model.\n\n"
        text += f"- Frequency: **{data.get('frequency')}**\n- Historical periods: **{data.get('periods')}**\n- Test periods: **{data.get('test_periods')}**\n- MAE: **{metrics.get('mae')}**\n- RMSE: **{metrics.get('rmse')}**\n"
        if metrics.get("mape_percent") is not None:
            text += f"- MAPE: **{metrics.get('mape_percent')}%**\n"
        text += "\n## Future Forecast\n\n"
        for item in data.get("forecast", [])[:14]:
            text += f"- {item['date']}: **{item['value']:,.2f}**\n"
        text += "\nThe chart, forecast CSV, and trained model are available below. This is a baseline: promotions, holidays, prices, stockouts, and external events are not included unless those features exist in the data."
        return text

    @staticmethod
    def public_dataset_search(data):

        text = "# Public Dataset Candidates\n\n"
        text += "I searched the verified OpenML catalogue. Select a dataset before anything is downloaded or modeled.\n\n"
        for item in data.get("candidates", []):
            text += f"## {item['name']} - Dataset {item['dataset_id']}\n\n"
            text += f"- Target: **{item['target']}**\n"
            text += f"- Rows: **{item['rows'] or 'Unknown'}**\n"
            text += f"- Features: **{item['features'] or 'Unknown'}**\n"
            text += f"- Source: {item['source_page']}\n\n"
        text += "Reply with **Use dataset ID**, for example: `Use dataset 42165`. I will then download it, save provenance, and attach it to this chat for analysis and AutoML."
        return text

    @staticmethod
    def public_dataset_import(data):

        return (
            "# Public Dataset Imported\n\n"
            f"**{data.get('name')}** was downloaded from OpenML and attached to this chat.\n\n"
            f"- Dataset ID: **{data.get('dataset_id')}**\n"
            f"- Rows: **{data.get('rows'):,}**\n"
            f"- Columns: **{data.get('columns')}**\n"
            f"- Default target: **{data.get('target')}**\n"
            f"- Source: {data.get('source_page')}\n\n"
            "You can now ask me to analyze, clean, visualize, or train and compare models on this dataset."
        )

    @staticmethod
    def football_prediction(data):

        probabilities = data.get("probabilities", {})
        text = "# Football Match Prediction\n\n"
        text += f"**Match:** {data.get('team_a')} vs {data.get('team_b')}\n\n"
        text += f"**Most likely recorded result:** {data.get('predicted_outcome')}\n\n"
        text += "## Probabilities\n\n"
        for outcome, probability in sorted(probabilities.items(), key=lambda item: item[1], reverse=True):
            text += f"- **{outcome}:** {probability:.1%}\n"
        validation = data.get("validation", {})
        text += "\n## Model Validation\n\n"
        text += f"- Method: {validation.get('method')}\n"
        text += f"- Test matches: {validation.get('matches')}\n"
        text += f"- Accuracy: {validation.get('accuracy', 0):.1%}\n"
        text += f"- Weighted F1: {validation.get('weighted_f1', 0):.1%}\n"
        text += f"\nThe model trained on **{data.get('training_matches', 0):,} historical matches** using only information available before each match.\n"
        text += "\n## Important Limitations\n\n"
        for limitation in data.get("limitations", []):
            text += f"- {limitation}\n"
        text += "\nThe historical dataset and trained model are available to download below. This is an analytical estimate, not a guaranteed sporting outcome."
        return text

    @staticmethod
    def data_cleaning(data):

        if not data.get("cleaned"):
            return "The dataset could not be cleaned."

        before = data["before"]
        after = data["after"]
        text = "# Dataset Cleaning Complete\n\n"
        text += "I created a new cleaned CSV and kept the original unchanged.\n\n"
        text += "## Improvements\n\n"
        text += f"- Missing cells: **{before['missing_cells']} → {after['missing_cells']}**\n"
        text += f"- Duplicate rows: **{before['duplicate_rows']} → {after['duplicate_rows']}**\n"
        text += f"- Rows: **{before['rows']} → {after['rows']}**\n"
        text += f"- Columns: **{before['columns']} → {after['columns']}**\n\n"
        text += "## Changes Applied\n\n"
        for change in data.get("changes", []):
            text += f"- {change}\n"
        if data.get("imputation"):
            text += "\n## Missing-value Imputation\n\n"
            for column, details in data["imputation"].items():
                text += f"- **{column}:** {details['count']} values filled using {details['method']}\n"
        text += "\nDownload the cleaned CSV below. Review imputed values before using it for important decisions or production modeling."
        return text

    # --------------------------------------------------
    # Dataset Profile
    # --------------------------------------------------

    @staticmethod
    def dataset_profile(profile):

        text = "# 📊 Dataset Report\n\n"

        text += f"**Rows:** {profile['rows']}\n\n"
        text += f"**Columns:** {profile['columns']}\n\n"
        text += f"**Duplicate Rows:** {profile['duplicates']}\n\n"
        text += f"**Memory Usage:** {profile['memory_usage_mb']} MB\n\n"
        text += f"**Total Missing Values:** {sum(profile['missing_values'].values())}\n\n"

        text += "## Numeric Columns\n\n"

        for col in profile["numeric_columns"]:
            text += f"- {col}\n"

        text += "\n## Categorical Columns\n\n"

        for col in profile["categorical_columns"]:
            text += f"- {col}\n"

        return text

    # --------------------------------------------------
    # Legacy Statistics
    # --------------------------------------------------

    @staticmethod
    def statistics_legacy(stats):

        text = "# 📈 Statistics Summary\n\n"

        text += f"**Rows:** {stats['rows']}\n\n"
        text += f"**Columns:** {stats['columns']}\n\n"
        text += f"**Duplicate Rows:** {stats['duplicate_rows']}\n\n"
        text += f"**Memory Usage:** {stats['memory_usage_mb']} MB\n\n"

        text += "## Columns\n\n"

        for col in stats["column_names"]:
            text += f"- {col}\n"

        return text

    # --------------------------------------------------
    # Missing Values
    # --------------------------------------------------

    @staticmethod
    def missing_values(data):

        text = "# ❌ Missing Value Report\n\n"

        text += f"Total Missing Values : **{data['total_missing']}**\n\n"

        if len(data["columns_with_missing"]) == 0:

            text += "✅ No missing values found."

            return text

        text += "## Missing Columns\n\n"

        for col, value in data["columns_with_missing"].items():

            percent = data["missing_percentage"][col]

            text += f"- {col} : {value} ({percent}%)\n"

        return text

    # --------------------------------------------------
    # Correlation
    # --------------------------------------------------

    @staticmethod
    def correlation(data):

        text = "# 🔥 Correlation Report\n\n"

        strong = data["strong_correlations"]

        if len(strong) == 0:
            return text + "No strong correlations found."

        for item in strong:

            text += (
                f"- **{item['feature_1']}** ↔ "
                f"**{item['feature_2']}** : "
                f"{item['correlation']}\n"
            )

        return text

    # --------------------------------------------------
    # AutoML
    # --------------------------------------------------

    @staticmethod
    def automl(data):

        if data.get("trained"):
            text = "# AutoML Training Results\n\n"
            text += f"**Problem Type:** {data['problem_type']}\n\n"
            text += f"**Target Column:** {data['target_column']}\n\n"
            text += f"**Best Model:** {data['best_model']}\n\n"
            text += f"**Best {data['primary_metric']} Score:** {data['best_score']:.2%}\n\n"
            text += "## Model Comparison\n\n"
            for row in data.get("leaderboard", []):
                if row.get("score") is None:
                    text += f"- **{row['model']}** - training failed\n"
                else:
                    text += f"- **{row['model']}** - {row['score']:.2%}\n"
            text += "\nThe best complete preprocessing and model pipeline has been saved and is ready to download."
            return text

        text = "# 🤖 AutoML Recommendation\n\n"

        text += f"**Problem Type:** {data['problem_type']}\n\n"
        text += f"**Target Column:** {data['target_column']}\n\n"

        text += "## Recommended Models\n\n"

        for model in data.get("recommended_models", []):

            text += (
                f"### {model['name']}\n"
                f"{model['reason']}\n\n"
            )

        return text

    # --------------------------------------------------
    # Data Quality
    # --------------------------------------------------

    @staticmethod
    def data_quality(report):

        text = "# 🛡️ Data Quality Report\n\n"

        text += f"**Rows:** {report['rows']}\n\n"
        text += f"**Columns:** {report['columns']}\n\n"
        text += f"**Duplicate Rows:** {report['duplicates']}\n\n"
        text += f"**Memory Usage:** {report['memory_mb']} MB\n\n"

        total_missing = sum(report["missing"].values())

        text += f"**Total Missing Values:** {total_missing}\n\n"

        text += f"**Numeric Columns:** {len(report['numeric_columns'])}\n\n"
        text += f"**Categorical Columns:** {len(report['categorical_columns'])}\n\n"

        if report["constant_columns"]:

            text += "## Constant Columns\n\n"

            for col in report["constant_columns"]:
                text += f"- {col}\n"

            text += "\n"

        else:

            text += "✅ No constant columns found.\n\n"

        if report["high_cardinality"]:

            text += "## High Cardinality Columns\n\n"

            for col in report["high_cardinality"]:
                text += f"- {col}\n"

            text += "\n"

        else:

            text += "✅ No high-cardinality categorical columns found.\n\n"

        return text
