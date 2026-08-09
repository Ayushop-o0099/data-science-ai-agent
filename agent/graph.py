from langgraph.graph import StateGraph, END

from agent.state import AgentState
from agent.router import AgentRouter
from agent.planner import AgentPlanner
from agent.tools_node import ToolNode

from services.prompt import PromptBuilder
from services.response_formatter import ResponseFormatter
from services.hybrid_context import HybridContextBuilder
from services.dataset_cache import DatasetCache
from agent.memory import ConversationMemory
import json

class GraphNodes:

    def __init__(self):

        self.router = AgentRouter()
        self.planner = AgentPlanner()
        self.tools = ToolNode()
        self.cache = DatasetCache()
        self.memory = ConversationMemory()
        self._llm = None
        self._answer_generator = None

    @property
    def llm(self):

        if self._llm is None:
            from services.llm import LLMService

            self._llm = LLMService()

        return self._llm

    @property
    def answer_generator(self):

        if self._answer_generator is None:
            from services.answer_generator import AnswerGenerator

            self._answer_generator = AnswerGenerator()

        return self._answer_generator

    # -------------------------------------------------
    # Router
    # -------------------------------------------------

    def router_node(self, state: AgentState):

        state.current_action = self.router.route(
            state.user_input
        )

        normalized = state.user_input.lower().strip()
        continuation = normalized in {
            "yes", "yes please", "proceed", "go ahead", "do it",
            "use as you like", "continue", "okay", "ok"
        }
        recent_context = " ".join(
            str(message.get("content", "")).lower()
            for message in state.chat_history[-8:]
        )
        if continuation and any(term in recent_context for term in [
            "forecast", "forcast", "time series", "lstm", "future demand"
        ]):
            state.current_action = "time_series_forecast"

        if (
            state.current_action == "automl"
            and not state.metadata.get("file_path")
            and any(word in state.user_input.lower() for word in ["predict", "prediction"])
        ):
            state.current_action = "public_dataset_search"

        # Once a dataset is attached, general questions should use the
        # cached profile instead of falling back to dataset-blind chat.
        if (
            state.current_action == "chat"
            and state.metadata.get("file_path")
        ):
            state.current_action = "dataset_chat"

        return state

    # -------------------------------------------------
    # Planner
    # -------------------------------------------------

    def planner_node(self, state: AgentState):

        state.execution_plan = self.planner.create_plan(
            state
        )

        return state

    # -------------------------------------------------
    # Tool Execution
    # -------------------------------------------------

    def tool_node(self, state: AgentState):

        return self.tools.execute(state)

    # -------------------------------------------------
    # Final Response
    # -------------------------------------------------

    def response_node(self, state: AgentState):

        action = state.current_action

        if state.final_response and not state.tool_outputs:
            return state

        # =================================================
        # Normal Chat
        # =================================================

        if action == "chat":

            prompt = PromptBuilder.normal_chat(
                message=state.user_input,
                history=state.chat_history,
                user_profile=state.metadata.get("user_profile", {})
            )

            state.final_response = self.llm.generate(
                prompt
            )

            return state

        # =================================================
        # Dataset Conversational Chat
        # =================================================

        if action == "dataset_chat":
            try:
            
                cached_outputs = self.cache.load(
                    state.session_id
                )
                
                
                dataset_context = HybridContextBuilder.build(
                    cache_data=cached_outputs,
                    chat_history=state.chat_history
                )

                user_profile = state.metadata.get("user_profile", {})
                dataset_context += (
                    "\n\n==============================\n"
                    "SAVED USER PROFILE\n"
                    "==============================\n"
                    + json.dumps(user_profile, indent=2)
                )
                

                conversation_context = ""

                for message in state.chat_history[-10:]:
                
                    conversation_context += (
                        f"{message['role']}: "
                        f"{message['content']}\n"
                    )


                prompt = PromptBuilder.dataset_chat(
                    question=state.user_input,
                    dataset_context=(
                        dataset_context
                        +
                        "\nPrevious Conversation:\n"
                        +
                        conversation_context
                    )
                )


                state.final_response = self.llm.generate(
                    prompt
                )
                return state


            except Exception as e:
            
                state.final_response = (
                    f"Dataset chat failed: {str(e)}"
                )

                return state
    
        # =================================================
        # Vision Analysis (Gemini Vision)
        # =================================================

        if action == "vision_analysis":

            state.final_response = state.tool_outputs.get(
                "vision_response",
                "Unable to analyze the visualization."
            )

            return state

        # =================================================
        # RAG
        # =================================================

        if action == "rag":

            prompt = PromptBuilder.rag(
                question=state.user_input,
                context=state.tool_outputs.get(
                    "context",
                    ""
                )
            )

            state.final_response = self.llm.generate(
                prompt
            )

            return state

        # =================================================
        # Dataset Profile
        # =================================================

        if action == "data_analysis":

            state.final_response = ResponseFormatter.dataset_profile(
                state.tool_outputs.get(
                    "profile",
                    {}
                )
            )

            return state

        # =================================================
        # Statistics
        # =================================================

        if action == "statistics":

            state.final_response = ResponseFormatter.statistics(
                state.tool_outputs.get(
                    "statistics",
                    {}
                )
            )

            return state

        # =================================================
        # Missing Values
        # =================================================

        if action == "missing_values":
                
            report = ResponseFormatter.missing_values(
                state.tool_outputs.get(
                    "missing_values",
                    {}
                )
            )
        
        
            state.final_response = self.answer_generator.generate(
                "Missing Values Analysis",
                report
            )
        
        
            return state
        
        # =================================================
        # Correlation
        # =================================================

        if action == "correlation":

            state.final_response = ResponseFormatter.correlation(
                state.tool_outputs.get(
                    "correlation",
                    {}
                )
            )

            return state

        # =================================================
        # Data Quality
        # =================================================

        if action == "data_quality":

            state.final_response = ResponseFormatter.data_quality(
                state.tool_outputs.get(
                    "quality",
                    {}
                )
            )

            return state

        if action == "schema_analysis":
            profile = state.tool_outputs.get("profile", {})
            prompt = PromptBuilder.schema_analysis(
                question=state.user_input,
                profile=profile
            )
            state.final_response = self.llm.generate(prompt)
            return state

        if action == "business_analysis":
            state.final_response = ResponseFormatter.business_analysis(
                state.tool_outputs.get("business_analysis", {})
            )
            return state

        # =================================================
        # Dataset Cleaning
        # =================================================

        if action == "data_cleaning":

            state.final_response = ResponseFormatter.data_cleaning(
                state.tool_outputs.get("cleaning", {})
            )

            return state

        if action == "clean_and_retrain":
            state.final_response = ResponseFormatter.clean_and_retrain(
                state.tool_outputs.get("cleaning", {}),
                state.tool_outputs.get("automl", {})
            )
            return state

        # =================================================
        # Autonomous Football Match Prediction
        # =================================================

        if action == "football_prediction":

            state.final_response = ResponseFormatter.football_prediction(
                state.tool_outputs.get("football_prediction", {})
            )

            return state

        if action == "public_dataset_search":

            state.final_response = ResponseFormatter.public_dataset_search(
                state.tool_outputs.get("public_dataset_search", {})
            )
            return state

        if action == "public_dataset_import":

            state.final_response = ResponseFormatter.public_dataset_import(
                state.tool_outputs.get("public_dataset_import", {})
            )
            return state

        if action == "time_series_forecast":
            state.final_response = ResponseFormatter.time_series_forecast(
                state.tool_outputs.get("forecast", {})
            )
            return state

        # =================================================
        # AutoML
        # =================================================

        if action == "automl":

            state.final_response = ResponseFormatter.automl(
                state.tool_outputs.get(
                    "automl",
                    {}
                )
            )

            return state

        # =================================================
        # Visualization
        # =================================================

        if action == "visualization":

            metadata = state.tool_outputs.get(
                "chart_metadata",
                {}
            )


            chart_context = json.dumps(
                metadata,
                indent=2
            )


            prompt = PromptBuilder.chart_chat(
                question=state.user_input,
                chart_context=chart_context
            )


            state.final_response = self.llm.generate(
                prompt
            )


            return state

        # =================================================
        # Unknown Request
        # =================================================

        state.final_response = (
            "Unable to process request."
        )

        return state


def build_graph():

    nodes = GraphNodes()

    workflow = StateGraph(
        AgentState
    )

    workflow.add_node(
        "router",
        nodes.router_node
    )

    workflow.add_node(
        "planner",
        nodes.planner_node
    )

    workflow.add_node(
        "tools",
        nodes.tool_node
    )

    workflow.add_node(
        "response",
        nodes.response_node
    )

    workflow.set_entry_point(
        "router"
    )

    workflow.add_edge(
        "router",
        "planner"
    )

    workflow.add_edge(
        "planner",
        "tools"
    )

    workflow.add_edge(
        "tools",
        "response"
    )

    workflow.add_edge(
        "response",
        END
    )

    return workflow.compile()
