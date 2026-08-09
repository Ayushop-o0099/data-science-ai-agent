from agent.state import AgentState

from tools.data_loader import DataLoader
from tools.profiler import DataProfiler


class AgentWorkflow:

    def __init__(self):

        self.data_loader = DataLoader()
        self.profiler = DataProfiler()


    def execute(self, state: AgentState):

        for task in state.execution_plan:

            step = task["step"]


            if step == "chat":

                state.final_response = (
                    "Hello! I am your Data Science AI Agent."
                )


            elif step == "retrieve_context":

                state.tool_outputs["rag"] = (
                    "Knowledge retrieval pending."
                )


            elif step == "generate_answer":

                state.final_response = (
                    "I will search my knowledge base."
                )


            elif step == "load_dataset":

                if "file_path" in state.metadata:

                    df = self.data_loader.load_csv(
                        state.metadata["file_path"]
                    )

                    state.tool_outputs["dataset"] = df

                else:

                    state.final_response = (
                        "Please upload a CSV file first."
                    )


            elif step == "profile_dataset":

                if "file_path" in state.metadata:

                    report = self.profiler.profile(
                        state.metadata["file_path"]
                    )

                    state.tool_outputs["profile"] = report


            elif step == "analyze_dataset":

                profile = state.tool_outputs.get(
                    "profile",
                    {}
                )

                state.final_response = (
                    f"""
Dataset Analysis Completed.

Rows:
{profile.get('rows')}

Columns:
{profile.get('columns')}

Column Names:
{profile.get('column_names')}

Missing Values:
{profile.get('missing_values')}
"""
                )


        return state.final_response