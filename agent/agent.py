from agent.memory import ConversationMemory
from agent.state import AgentState

class DataScienceAgent:

    def __init__(self):

        self.memory = ConversationMemory()
        self._graph = None
        self._profiler = None
        self._cache = None
        self._user_profile = None

    @property
    def graph(self):

        if self._graph is None:
            from agent.graph import build_graph

            self._graph = build_graph()

        return self._graph

    @property
    def profiler(self):

        if self._profiler is None:
            from tools.profiler import DataProfiler

            self._profiler = DataProfiler()

        return self._profiler

    @property
    def cache(self):

        if self._cache is None:
            from services.dataset_cache import DatasetCache

            self._cache = DatasetCache()

        return self._cache

    @property
    def user_profile(self):

        if self._user_profile is None:
            from services.user_profile import UserProfile

            self._user_profile = UserProfile()

        return self._user_profile

    def run(
        self,
        session_id: str,
        message: str,
        file_path=None
    ):

        self.memory.create_session(
            session_id
        )

        state = AgentState(
            session_id=session_id,
            user_input=message
        )

        state.chat_history = self.memory.get_history(
            session_id
        )

        self.user_profile.learn_from_message(message)
        state.metadata["user_profile"] = self.user_profile.get()

        if file_path:

            state.metadata["file_path"] = file_path
            profile = self.profiler.profile(
                file_path
            )


            self.cache.save(
                session_id,
                "profile",
                profile
            )
            
            self.memory.set_dataset(
                session_id,
                file_path
            )

        normalized_message = message.lower().replace("'", "").strip()
        saved_name = state.metadata.get("user_profile", {}).get("name")
        if saved_name and any(phrase in normalized_message for phrase in [
            "what is my name",
            "whats my name",
            "do you know my name",
            "remember my name"
        ]):
            response = f"Your name is {saved_name}."
            self.memory.add_message(session_id, "user", message)
            self.memory.add_message(session_id, "assistant", response)
            return {
                "response": response,
                "chart": None,
                "tool_outputs": {},
                "action": "user_profile"
            }

        # Execute Graph
        result = self.graph.invoke(state)

        response = result.get(
            "final_response",
            "No response generated."
        )

        imported_dataset = result.get("tool_outputs", {}).get("public_dataset_import", {})
        if imported_dataset.get("file_path"):
            imported_path = imported_dataset["file_path"]
            self.memory.set_dataset(session_id, imported_path)
            self.cache.save(session_id, "profile", self.profiler.profile(imported_path))

        cleaned_result = result.get("tool_outputs", {}).get("cleaning", {})
        if result.get("current_action") == "clean_and_retrain" and cleaned_result.get("output_path"):
            self.memory.set_dataset(session_id, cleaned_result["output_path"])

        # Save Conversation
        self.memory.add_message(
            session_id,
            "user",
            message
        )

        forecast = result.get("tool_outputs", {}).get("forecast", {})
        chart = result.get("tool_outputs", {}).get("chart") or forecast.get("chart_path")

        self.memory.add_message(
            session_id,
            "assistant",
            response,
            chart=chart,
            model=(
                result.get("tool_outputs", {}).get("automl", {}).get("model_path")
                or result.get("tool_outputs", {}).get("football_prediction", {}).get("model_path")
                or forecast.get("model_path")
            ),
            cleaned_file=result.get("tool_outputs", {}).get("cleaning", {}).get("output_path"),
            source_file=(
                result.get("tool_outputs", {}).get("football_prediction", {}).get("source_path")
                or imported_dataset.get("file_path")
            ),
            forecast_file=forecast.get("forecast_path")
        )

        # Return everything the UI may need
        return {
            "response": response,
            "chart": chart,
            "tool_outputs": result.get("tool_outputs", {}),
            "action": result.get("current_action")
        }
