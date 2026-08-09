class ChartContextBuilder:
    """
    Builds a text description of the most recently generated chart.
    """

    @staticmethod
    def build(chart_data: dict) -> str:

        if not chart_data:
            return "No chart information available."

        lines = []

        chart_type = chart_data.get("chart_type", "Unknown")
        lines.append(f"Chart Type: {chart_type}")

        title = chart_data.get("title")
        if title:
            lines.append(f"Title: {title}")

        x_axis = chart_data.get("x_axis")
        if x_axis:
            lines.append(f"X Axis: {x_axis}")

        y_axis = chart_data.get("y_axis")
        if y_axis:
            lines.append(f"Y Axis: {y_axis}")

        summary = chart_data.get("summary")
        if summary:
            lines.append("")
            lines.append("Summary:")
            lines.append(summary)

        insights = chart_data.get("insights", [])

        if insights:
            lines.append("")
            lines.append("Important Findings:")

            for insight in insights:
                lines.append(f"- {insight}")

        return "\n".join(lines)