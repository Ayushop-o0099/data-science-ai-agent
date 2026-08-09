from agent.state import AgentState
from tools.registry import ToolRegistry
from services.dataset_cache import DatasetCache
from services.hybrid_context import HybridContextBuilder
import os


class ToolNode:

    def __init__(self):

        self.registry = ToolRegistry()
        self.cache = DatasetCache()

    def execute(self, state: AgentState):

        if not state.execution_plan:
            return state

        step = state.execution_plan[0]

        tool = step.get("tool")

        if tool is None:
            return state

        file_path = state.metadata.get("file_path")
        session_id = state.session_id

        # ------------------------------------
        # Dataset Profile
        # ------------------------------------

        if tool == "profile_dataset":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            profile = self.registry.execute(
                "profile_dataset",
                file_path=file_path
            )

            state.tool_outputs["profile"] = profile

            self.cache.save(
                session_id,
                "profile",
                profile
            )

            return state

        # ------------------------------------
        # Statistics
        # ------------------------------------

        if tool == "statistics":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            statistics = self.registry.execute(
                "statistics",
                file_path=file_path
            )

            state.tool_outputs["statistics"] = statistics

            self.cache.save(
                session_id,
                "statistics",
                statistics
            )

            return state

        # ------------------------------------
        # Missing Values
        # ------------------------------------

        if tool == "missing_values":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            missing = self.registry.execute(
                "missing_values",
                file_path=file_path
            )

            state.tool_outputs["missing_values"] = missing

            self.cache.save(
                session_id,
                "missing_values",
                missing
            )

            return state

        # ------------------------------------
        # Correlation
        # ------------------------------------

        if tool == "correlation":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            correlation = self.registry.execute(
                "correlation",
                file_path=file_path
            )

            state.tool_outputs["correlation"] = correlation

            self.cache.save(
                session_id,
                "correlation",
                correlation
            )

            return state

        # ------------------------------------
        # Data Quality
        # ------------------------------------

        if tool == "data_quality":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            quality = self.registry.execute(
                "data_quality",
                file_path=file_path
            )

            state.tool_outputs["quality"] = quality

            self.cache.save(
                session_id,
                "quality",
                quality
            )

            return state

        # ------------------------------------
        # Computed Business Analysis
        # ------------------------------------

        if tool == "business_analysis":
            if not file_path:
                state.final_response = "Please upload a CSV dataset first."
                return state
            analysis = self.registry.execute(
                "business_analysis",
                file_path=file_path,
                query=state.user_input
            )
            state.tool_outputs["business_analysis"] = analysis
            self.cache.save(session_id, "business_analysis", analysis)
            return state

        # ------------------------------------
        # Safe Dataset Cleaning
        # ------------------------------------

        if tool == "clean_dataset":

            if not file_path:
                state.final_response = "Please upload a dataset first."
                return state

            cleaning = self.registry.execute(
                "clean_dataset",
                file_path=file_path,
                session_id=session_id,
                query=state.user_input
            )

            state.tool_outputs["cleaning"] = cleaning
            self.cache.save(session_id, "cleaning", cleaning)
            return state

        if tool == "clean_and_retrain":
            if not file_path:
                state.final_response = "Please upload a dataset first."
                return state
            cleaning = self.registry.execute(
                "clean_dataset", file_path=file_path,
                session_id=session_id, query=state.user_input
            )
            automl = self.registry.execute(
                "automl_train", file_path=cleaning["output_path"],
                session_id=session_id, query=state.user_input,
                target_column=cleaning.get("cleaned_column")
            )
            state.tool_outputs["cleaning"] = cleaning
            state.tool_outputs["automl"] = automl
            self.cache.save(session_id, "cleaning", cleaning)
            self.cache.save(session_id, "automl", automl)
            return state

        # ------------------------------------
        # Public Football Data + Prediction
        # ------------------------------------

        if tool == "football_prediction":

            prediction = self.registry.execute(
                "football_prediction",
                query=state.user_input,
                session_id=session_id
            )

            state.tool_outputs["football_prediction"] = prediction
            self.cache.save(session_id, "football_prediction", prediction)
            return state

        # ------------------------------------
        # General Public Dataset Discovery
        # ------------------------------------

        if tool == "public_dataset_search":

            discovery = self.registry.execute(
                "public_dataset_search",
                query=state.user_input
            )
            state.tool_outputs["public_dataset_search"] = discovery
            return state

        if tool == "public_dataset_import":

            import re

            match = re.search(r"dataset\s+#?(\d+)", state.user_input.lower())
            if not match:
                raise ValueError("Please specify the OpenML dataset ID, for example: Use dataset 42165.")
            imported = self.registry.execute(
                "public_dataset_import",
                dataset_id=int(match.group(1))
            )
            state.tool_outputs["public_dataset_import"] = imported
            return state

        if tool == "time_series_forecast":
            if not file_path:
                state.final_response = "Please upload a CSV dataset first."
                return state
            forecast = self.registry.execute(
                "time_series_forecast", file_path=file_path,
                query=state.user_input, session_id=session_id
            )
            state.tool_outputs["forecast"] = forecast
            self.cache.save(session_id, "forecast", forecast)
            return state

        # ------------------------------------
        # AutoML
        # ------------------------------------

        if tool == "automl":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state

            automl = self.registry.execute(
                "automl_train",
                file_path=file_path,
                session_id=session_id,
                query=state.user_input
            )

            state.tool_outputs["automl"] = automl

            self.cache.save(
                session_id,
                "automl",
                automl
            )

            return state

        # ------------------------------------
        # Visualization
        # ------------------------------------

        if tool == "visualization":

            if not file_path:
                state.final_response = (
                    "Please upload a CSV dataset first."
                )
                return state


            chart = self.registry.execute(
                "visualization",
                file_path=file_path,
                query=state.user_input
            )


            state.tool_outputs["chart"] = chart


            metadata = self.registry.execute(
                "visualization_metadata",
                file_path=file_path,
                query=state.user_input
            )


            state.tool_outputs["chart_metadata"] = metadata


            self.cache.save(
                session_id,
                "chart",
                chart
            )


            self.cache.save(
                session_id,
                "chart_metadata",
                metadata
            )


            return state

        # ------------------------------------
        # Vision Analysis (Gemini Vision)
        # ------------------------------------

        if tool == "vision_analysis":
            cache_data = self.cache.load(
                session_id
            )
            chart_path = cache_data.get(
                "chart"
            )

            if not chart_path or not os.path.exists(chart_path):

                state.final_response = (
                    "Please generate a chart first."
                )

                return state
            
            hybrid_context = HybridContextBuilder.build(
                cache_data
            )
            
            vision_response = self.registry.execute(
                "vision_analysis",
                image_path=chart_path,
                question=state.user_input,
                context=hybrid_context
            )

            state.tool_outputs["vision_response"] = vision_response

            self.cache.save(
                session_id,
                "vision_response",
                vision_response
            )

            return state

        # ------------------------------------
        # RAG
        # ------------------------------------

        if tool == "rag_search":

            context = self.registry.execute(
                "rag_search",
                query=state.user_input
            )

            state.tool_outputs["context"] = context

            return state

        return state
