from importlib import import_module


class ToolRegistry:

    def __init__(self):
        self._instances = {}

        self.tools = {

            # -----------------------------------------
            # Existing Tools
            # -----------------------------------------

            "profile_dataset": lambda **k: self._get(
                "profiler",
                "tools.profiler",
                "DataProfiler"
            ).profile(
                k["file_path"]
            ),

            "load_csv": lambda **k: self._get(
                "loader",
                "tools.data_loader",
                "DataLoader"
            ).load_csv(
                k["file_path"]
            ),

            "rag_search": lambda **k: self._rag().search(
                k["query"]
            ),

            # -----------------------------------------
            # Dataset Analysis
            # -----------------------------------------

            "statistics": lambda **k: self._get(
                "statistics",
                "tools.statistics_tool",
                "StatisticsTool"
            ).analyze(
                k["file_path"]
            ),

            "business_analysis": lambda **k: self._get(
                "business_analysis",
                "tools.business_analysis_tool",
                "BusinessAnalysisTool"
            ).analyze(
                k["file_path"],
                k.get("query", "")
            ),

            "missing_values": lambda **k: self._get(
                "missing",
                "tools.missing_values_tool",
                "MissingValuesTool"
            ).analyze(
                k["file_path"]
            ),

            "correlation": lambda **k: self._get(
                "correlation",
                "tools.correlation_tool",
                "CorrelationTool"
            ).analyze(
                k["file_path"]
            ),

            "automl": lambda **k: self._get(
                "automl",
                "tools.automl_tool",
                "AutoMLTool"
            ).recommend(
                k["file_path"]
            ),

            "automl_train": lambda **k: self._get(
                "automl",
                "tools.automl_tool",
                "AutoMLTool"
            ).train(
                k["file_path"],
                target_column=k.get("target_column"),
                session_id=k.get("session_id", "model"),
                query=k.get("query", "")
            ),

            "visualization": lambda **k: self._get(
                "visualization",
                "tools.visualization_tool",
                "VisualizationTool"
            ).generate(
                k["file_path"],
                k["query"]
            ),

            "visualization_metadata": lambda **k: self._get(
                "visualization",
                "tools.visualization_tool",
                "VisualizationTool"
            ).build_metadata(
                k["file_path"],
                k["query"]
            ),

            "visualization_suggestions": lambda **k: self._get(
                "visualization",
                "tools.visualization_tool",
                "VisualizationTool"
            ).suggestions(
                k["file_path"]
            ),

            "data_quality": lambda **k: self._get(
                "quality",
                "tools.data_quality_tool",
                "DataQualityTool"
            ).analyze(
                k["file_path"]
            ),

            "clean_dataset": lambda **k: self._get(
                "cleaning",
                "tools.data_cleaning_tool",
                "DataCleaningTool"
            ).clean(
                k["file_path"],
                session_id=k.get("session_id", "dataset"),
                query=k.get("query", "")
            ),

            "football_prediction": lambda **k: self._get(
                "football_prediction",
                "tools.football_prediction_tool",
                "FootballPredictionTool"
            ).predict(
                k["query"],
                session_id=k.get("session_id", "football")
            ),

            "public_dataset_search": lambda **k: self._get(
                "public_data", "tools.public_dataset_tool", "PublicDatasetTool"
            ).discover(k["query"]),

            "public_dataset_import": lambda **k: self._get(
                "public_data", "tools.public_dataset_tool", "PublicDatasetTool"
            ).import_dataset(k["dataset_id"]),

            "time_series_forecast": lambda **k: self._get(
                "time_series", "tools.time_series_tool", "TimeSeriesForecastTool"
            ).train(k["file_path"], query=k.get("query", ""), session_id=k.get("session_id", "forecast")),

            # -----------------------------------------
            # Gemini Vision
            # -----------------------------------------

            "vision_analysis": lambda **k: self._vision().analyze(
                image_path=k["image_path"],
                question=k["question"],
                context=k.get("context", "")
            ),
        }

    def _get(self, name, module_name, class_name):

        if name not in self._instances:
            module = import_module(module_name)
            factory = getattr(module, class_name)

            self._instances[name] = factory()

        return self._instances[name]

    def _rag(self):

        if "rag" not in self._instances:
            from rag.retriever import RAGRetriever

            self._instances["rag"] = RAGRetriever()

        return self._instances["rag"]

    def _vision(self):

        if "vision" not in self._instances:
            from services.vision_service import VisionService

            self._instances["vision"] = VisionService()

        return self._instances["vision"]

    def execute(self, tool_name, **kwargs):

        if tool_name not in self.tools:
            raise ValueError(
                f"Unknown tool: {tool_name}"
            )

        return self.tools[tool_name](**kwargs)
