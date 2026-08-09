import os
import streamlit as st


class ChartRenderer:

    @staticmethod
    def render(chart_path):

        if not chart_path:
            return

        if not os.path.exists(chart_path):
            return

        st.image(
            chart_path,
            caption="Generated Visualization",
            use_container_width=True
        )