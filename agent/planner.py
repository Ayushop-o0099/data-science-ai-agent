from agent.state import AgentState


class AgentPlanner:

    def create_plan(self, state: AgentState):

        action = state.current_action

        plans = {

            # =================================================
            # Normal Chat
            # =================================================

            "chat": [
                {
                    "tool": None
                }
            ],

            # =================================================
            # Dataset Conversational Chat
            # =================================================

            "dataset_chat": [
                {
                    "tool": None
                }
            ],

            # =================================================
            # Vision Analysis (Chart/Image Explanation)
            # =================================================

            "vision_analysis": [
                {
                    "tool": "vision_analysis"
                }
            ],

            # =================================================
            # RAG
            # =================================================

            "rag": [
                {
                    "tool": "rag_search"
                }
            ],

            # =================================================
            # Dataset Profile
            # =================================================

            "data_analysis": [
                {
                    "tool": "profile_dataset"
                }
            ],

            "schema_analysis": [
                {
                    "tool": "profile_dataset"
                }
            ],

            "business_analysis": [
                {
                    "tool": "business_analysis"
                }
            ],

            # =================================================
            # Statistics
            # =================================================

            "statistics": [
                {
                    "tool": "statistics"
                }
            ],

            # =================================================
            # Missing Values
            # =================================================

            "missing_values": [
                {
                    "tool": "missing_values"
                }
            ],

            # =================================================
            # Correlation
            # =================================================

            "correlation": [
                {
                    "tool": "correlation"
                }
            ],

            # =================================================
            # Data Quality
            # =================================================

            "data_quality": [
                {
                    "tool": "data_quality"
                }
            ],

            "data_cleaning": [
                {
                    "tool": "clean_dataset"
                }
            ],

            "clean_and_retrain": [
                {"tool": "clean_and_retrain"}
            ],

            "football_prediction": [
                {
                    "tool": "football_prediction"
                }
            ],

            "public_dataset_search": [
                {
                    "tool": "public_dataset_search"
                }
            ],

            "public_dataset_import": [
                {
                    "tool": "public_dataset_import"
                }
            ],

            "time_series_forecast": [
                {"tool": "time_series_forecast"}
            ],

            # =================================================
            # AutoML
            # =================================================

            "automl": [
                {
                    "tool": "automl"
                }
            ],

            # =================================================
            # Visualization
            # =================================================

            "visualization": [
                {
                    "tool": "visualization"
                }
            ]

        }

        return plans.get(

            action,

            [
                {
                    "tool": None
                }
            ]

        )
