import re


class AgentRouter:

    def route(self, query: str):

        query = query.lower().strip()

        # Detailed schema/column interpretation must be handled before the
        # generic word "describe" is allowed to trigger descriptive stats.
        if any(text in query for text in [
            "explain what every column", "explain each column",
            "what every column represents", "what each column represents",
            "identify numeric, categorical", "describe how one row",
            "business purpose of this dataset", "business purpose of the data"
        ]):
            return "schema_analysis"

        # Comprehensive profile requests commonly mention missing values, but
        # should not collapse into the missing-values-only route.
        if any(text in query for text in [
            "profile the complete dataset", "complete dataset profile",
            "full dataset profile", "profile this dataset"
        ]):
            return "statistics"

        # Retail/business aggregation requests require real calculations;
        # never send them to dataset chat where an LLM could invent values.
        if any(text in query for text in [
            "top 10 products", "top products by", "top countries by",
            "most valuable known customers", "most valuable customers",
            "busiest sales periods", "positive completed sales"
        ]):
            return "business_analysis"

        if any(word in query for word in ["retrain", "train again", "train the model"]) and any(
            word in query for word in ["clean", "negative", "outlier"]
        ):
            return "clean_and_retrain"

        if re.search(r"\b(?:use|select|import|download)\s+(?:openml\s+)?dataset\s+#?\d+\b", query):
            return "public_dataset_import"

        if (
            any(word in query for word in ["predict", "prediction", "who will win"])
            and any(word in query for word in ["fifa", "football", "world cup", " match", " vs ", " versus "])
        ):
            return "football_prediction"

        if any(text in query for text in [
            "forecast", "forcast", "forcasting", "time series", "lstm",
            "future demand", "predict future sales", "sales prediction"
        ]):
            return "time_series_forecast"

        # Explicit training language must take precedence over generic words
        # such as "compare", which can also describe a visualization.
        if any(text in query for text in [
            "train model",
            "train a model",
            "train models",
            "train classifier",
            "train a classifier",
            "train regressor",
            "compare models",
            "model comparison",
            "evaluate models",
            "automl"
        ]):
            return "automl"

        if any(text in query for text in [
            "clean csv",
            "clean the csv",
            "clean dataset",
            "clean the dataset",
            "fix csv",
            "fix the csv",
            "fix dataset",
            "fix the dataset",
            "improve data quality",
            "fix data quality",
            "remove duplicates and fill missing"
        ]):
            return "data_cleaning"

        # =====================================================
        # Dataset Profile
        # =====================================================

        if any(word in query for word in [

            "analyze dataset",
            "analyze my dataset",
            "analyse dataset",
            "analyse my dataset",
            "dataset analysis",
            "dataset profile",
            "profile dataset",
            "dataset report",
            "summarize dataset",
            "summary of dataset",
            "overview of dataset"

        ]):

            return "data_analysis"

        # =====================================================
        # Statistics
        # =====================================================

        if any(word in query for word in [

            "statistics",
            "stats",
            "describe",
            "mean",
            "median",
            "variance",
            "standard deviation"

        ]):

            return "statistics"

        # =====================================================
        # Missing Values
        # =====================================================

        if any(word in query for word in [

            "missing values",
            "missing",
            "null",
            "nan",
            "empty values"

        ]):

            return "missing_values"

        # =====================================================
        # Vision Analysis (NEW)
        # Must come BEFORE visualization
        # =====================================================

        if any(word in query for word in [

            "explain this graph",
            "explain this chart",
            "explain this visualization",
            "explain this histogram",
            "explain this scatter plot",
            "explain this heatmap",
            "explain this box plot",
            "explain this bar chart",

            "interpret this graph",
            "interpret this chart",
            "interpret this visualization",

            "is the distribution normal",
            "normal distribution",
            "distribution normal",

            "are there any outliers",
            "outliers",

            "what does this graph show",
            "what does this chart show",

            "describe this graph",
            "describe this chart",

            "analyze this graph",
            "analyze this chart",
            "analyse this graph",
            "analyse this chart",

            "explain the graph",
            "explain the chart",

            "what can you infer",
            "what do you observe"

        ]):

            return "vision_analysis"
        
        # =====================================================
        # Correlation
        # =====================================================

        if any(word in query for word in [
            "correlation",
            "relationship",
            "correlation matrix",
            "heatmap correlation"
        ]):
            return "correlation"
        
        # =====================================================
        # Visualization
        # =====================================================

        if any(word in query for word in [

            "plot",
            "graph",
            "chart",
            "histogram",
            "scatter",
            "boxplot",
            "box plot",
            "heatmap",
            "visualize",
            "distribution",
            "compare",
            "trend"

        ]):

            return "visualization"

        # =====================================================
        # Data Quality
        # =====================================================

        if any(word in query for word in [

            "quality",
            "data quality",
            "dataset quality",
            "quality report"

        ]):

            return "data_quality"

        # =====================================================
        # AutoML
        # =====================================================

        if any(word in query for word in [

            "recommend ml",
            "recommend model",
            "recommend algorithm",
            "recommend algorithms",
            "recommend best algorithm",
            "best algorithm",
            "best algorithms",
            "best model",
            "which algorithm",
            "which model",
            "machine learning",
            "ml algorithm",
            "automl",
            "train model",
            "train a model",
            "train models",
            "train classifier",
            "train a classifier",
            "train regressor",
            "compare models",
            "model comparison",
            "evaluate models",
            "build model",
            "create model",
            "make model",
            "predict",
            "prediction",
            "classification model",
            "regression model",
            "which algorithm is suitable"

        ]):

            return "automl"

        # =====================================================
        # RAG
        # =====================================================

        if any(word in query for word in [

            "rag",
            "document",
            "knowledge",
            "retrieve"

        ]):

            return "rag"

        # =====================================================
        # Dataset Chat
        # =====================================================

        dataset_questions = [

            "how many rows",
            "how many columns",
            "how many features",
            "numeric columns",
            "categorical columns",
            "is my dataset clean",
            "is the dataset clean",
            "is this dataset clean",
            "explain this dataset",
            "tell me about this dataset",
            "describe this dataset",
            "what is the target",
            "target column",
            "which model",
            "which algorithm",
            "can i use random forest",
            "can i use xgboost",
            "can i use lightgbm",
            "can i use catboost",
            "should i normalize",
            "should i standardize",
            "should i scale",
            "how many missing",
            "duplicates",
            "duplicate rows",
            "what type of machine learning problem",
            "what machine learning problem",
            "what can i predict",
            "what can be predicted",
            "prediction problem",
            "classification problem",
            "regression problem",
            "which features should i use",
            "important features"

        ]

        if any(text in query for text in dataset_questions):

            return "dataset_chat"

        # =====================================================
        # Default Chat
        # =====================================================

        return "chat"
