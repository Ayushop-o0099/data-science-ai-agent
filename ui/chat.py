import streamlit as st

from ui.dashboard import Dashboard
from ui.chart_renderer import ChartRenderer


def render_chat():

    if "agent" not in st.session_state:
        from agent.agent import DataScienceAgent
        st.session_state.agent = DataScienceAgent()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "session_id" not in st.session_state:
        st.session_state.session_id = "demo"

    if "file_path" not in st.session_state:
        st.session_state.file_path = None

    # Store latest chart
    if "latest_chart" not in st.session_state:
        st.session_state.latest_chart = None

    # ---------------- Dashboard ----------------

    if st.session_state.file_path:
        Dashboard.render(
            st.session_state.file_path
        )

    # ---------------- Chat History ----------------

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("chart"):
                ChartRenderer.render(message["chart"])

    # ---------------- Chat Input ----------------

    prompt = st.chat_input(
        "Ask me anything about your dataset..."
    )

    if not prompt:
        return

    # ---------------- User ----------------

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    # ---------------- Assistant ----------------

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            result = st.session_state.agent.run(
                session_id=st.session_state.session_id,
                message=prompt,
                file_path=st.session_state.file_path
            )

        response = result["response"]

        chart = result.get("chart")

        # If a new chart was generated, remember it
        if chart:
            st.session_state.latest_chart = chart

        st.markdown(response)

        # Show newly generated chart
        if chart:
            ChartRenderer.render(chart)

        # Show previous chart for vision-based follow-up
        elif st.session_state.latest_chart:
            vision_keywords = [
                "graph",
                "chart",
                "plot",
                "visualization",
                "histogram",
                "scatter",
                "bar",
                "box",
                "heatmap",
                "distribution",
                "outlier",
                "insight",
                "explain",
                "normal"
            ]

            if any(word in prompt.lower() for word in vision_keywords):
                ChartRenderer.render(
                    st.session_state.latest_chart
                )

    assistant_message = {

        "role": "assistant",

        "content": response,

        "chart": chart if chart else (
            st.session_state.latest_chart
            if any(
                word in prompt.lower()
                for word in [
                    "graph",
                    "chart",
                    "plot",
                    "visualization",
                    "histogram",
                    "scatter",
                    "bar",
                    "box",
                    "heatmap",
                    "distribution",
                    "outlier",
                    "insight",
                    "explain",
                    "normal"
                ]
            )
            else None
        )

    }

    st.session_state.messages.append(
        assistant_message
    )