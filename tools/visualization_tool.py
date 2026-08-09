import os
import re
import uuid

import matplotlib.pyplot as plt
import pandas as pd

from services.csv_reader import CSVReader


class VisualizationTool:
    """Choose and render a useful chart from natural-language requests."""

    def visualize(self, file_path: str, query: str):
        return self.generate(file_path, query)

    def generate(self, file_path: str, query: str):
        df = CSVReader.read(file_path)
        if df.empty:
            raise ValueError("The dataset has no rows to visualize.")
        spec = self._chart_spec(df, query)
        os.makedirs("storage/charts", exist_ok=True)
        save_path = self._chart_path()
        self._render(df, spec, save_path)
        return save_path

    def build_metadata(self, file_path: str, query: str):
        df = CSVReader.read(file_path)
        if df.empty:
            return {"chart_type": "Unknown", "summary": "The dataset is empty.", "insights": []}
        spec = self._chart_spec(df, query)
        insights = self._insights(df, spec)
        return {
            "rows": len(df),
            "columns": list(df.columns),
            "chart_type": spec["chart_type"],
            "title": spec["title"],
            "x_axis": spec.get("x"),
            "y_axis": spec.get("y") or ("Frequency" if spec["kind"] in {"histogram", "bar"} else None),
            "summary": spec["reason"],
            "selected_columns": [value for value in [spec.get("x"), spec.get("y")] if value],
            "insights": insights,
        }

    def suggestions(self, file_path: str):
        df = CSVReader.read(file_path)
        identifiers = {
            c for c in df.columns
            if (str(c).lower() == "id" or str(c).lower().endswith("_id"))
            and df[c].nunique(dropna=True) / max(len(df), 1) > 0.9
        }
        numeric = [
            c for c in df.select_dtypes(include="number").columns
            if c not in identifiers
        ]
        categorical = [c for c in df.columns if c not in numeric and c not in identifiers and not self._is_date(df[c], c)]
        dates = [c for c in df.columns if self._is_date(df[c], c)]
        prompts = []
        if numeric:
            prompts.append(f"Show the distribution of {numeric[0]}")
            prompts.append(f"Create a box plot for {numeric[0]} to check outliers")
        if categorical:
            prompts.append(f"Create a bar chart of {categorical[0]}")
        if dates:
            prompts.append(f"Show the trend over time using {dates[0]}")
        if len(numeric) >= 2:
            prompts.append(f"Create a scatter plot of {numeric[0]} and {numeric[1]}")
        return prompts[:4]

    def _chart_spec(self, df, query):
        text = query.lower().strip()
        columns = self._detect_columns(df, text)
        numeric = df.select_dtypes(include="number").columns.tolist()

        if "heatmap" in text or "correlation matrix" in text:
            if len(numeric) < 2:
                raise ValueError("A correlation heatmap needs at least two numeric columns.")
            return {"kind": "heatmap", "chart_type": "Correlation Heatmap", "title": "Correlation Matrix", "reason": "A heatmap is appropriate for comparing relationships across numeric columns."}

        if "scatter" in text or "relationship" in text or re.search(r"\bvs\.?\b|versus|between", text):
            selected = [c for c in columns if c in numeric]
            if len(selected) < 2:
                selected = numeric[:2]
            if len(selected) < 2:
                raise ValueError(f"A scatter plot needs two numeric columns. Numeric columns: {', '.join(numeric) or 'none'}")
            x, y = selected[:2]
            return {"kind": "scatter", "chart_type": "Scatter Plot", "x": x, "y": y, "title": f"{x} vs {y}", "reason": "A scatter plot is appropriate for showing the relationship between two numeric columns."}

        column = columns[0] if columns else self._best_default_column(df)
        if not column:
            raise ValueError("I could not determine which column to chart. Please mention a column name.")

        if "box" in text:
            if column not in numeric:
                raise ValueError(f"A box plot requires a numeric column. '{column}' is {df[column].dtype}.")
            return {"kind": "box", "chart_type": "Box Plot", "x": column, "title": f"{column} - Outlier View", "reason": "A box plot is appropriate for detecting spread and possible outliers in numeric data."}

        if "line" in text or "trend" in text or "over time" in text:
            date_column = column if self._is_date(df[column], column) else next((c for c in df.columns if self._is_date(df[c], c)), None)
            if not date_column:
                raise ValueError("A time trend needs a date or time column.")
            y = next((c for c in columns if c in numeric), None)
            return {"kind": "line", "chart_type": "Line Chart", "x": date_column, "y": y, "title": f"{y + ' by ' if y else 'Records by '}{date_column}", "reason": "A line chart is appropriate for displaying change over time."}

        if "hist" in text or "distribution" in text:
            if column not in numeric:
                return {"kind": "bar", "chart_type": "Bar Chart", "x": column, "title": f"{column} Frequency", "reason": "A frequency bar chart is appropriate because this column is categorical."}
            return {"kind": "histogram", "chart_type": "Histogram", "x": column, "title": f"{column} Distribution", "reason": "A histogram is appropriate for showing the distribution of a numeric column."}

        if "bar" in text:
            if column in numeric and df[column].nunique() > 20:
                return {"kind": "histogram", "chart_type": "Histogram", "x": column, "title": f"{column} Distribution", "reason": "A histogram is more readable than a bar chart because this numeric column has many distinct values."}
            return {"kind": "bar", "chart_type": "Bar Chart", "x": column, "title": f"{column} Frequency", "reason": "A bar chart is appropriate for comparing category frequencies."}

        # Generic "chart/plot" request: infer from the selected column type.
        if self._is_date(df[column], column):
            return {"kind": "line", "chart_type": "Line Chart", "x": column, "y": None, "title": f"Records by {column}", "reason": "I selected a line chart because the requested column contains dates."}
        if column in numeric:
            return {"kind": "histogram", "chart_type": "Histogram", "x": column, "title": f"{column} Distribution", "reason": "I selected a histogram because the requested column is numeric."}
        return {"kind": "bar", "chart_type": "Bar Chart", "x": column, "title": f"{column} Frequency", "reason": "I selected a bar chart because the requested column is categorical."}

    def _render(self, df, spec, save_path):
        plt.figure(figsize=(8, 4.6))
        kind, x, y = spec["kind"], spec.get("x"), spec.get("y")
        if kind == "histogram":
            df[x].dropna().plot(kind="hist", bins=20, color="#2dd4bf", edgecolor="#134e4a")
            plt.xlabel(x); plt.ylabel("Frequency")
        elif kind == "bar":
            df[x].fillna("Missing").astype(str).value_counts().head(15).plot(kind="bar", color="#2dd4bf")
            plt.xlabel(x); plt.ylabel("Count"); plt.xticks(rotation=35, ha="right")
        elif kind == "box":
            df[[x]].plot(kind="box", ax=plt.gca(), color={"medians": "#0f766e"})
            plt.ylabel(x)
        elif kind == "scatter":
            plt.scatter(df[x], df[y], alpha=0.55, color="#14b8a6", edgecolors="none")
            plt.xlabel(x); plt.ylabel(y)
        elif kind == "line":
            dates = pd.to_datetime(df[x], errors="coerce")
            if y:
                plotted = pd.DataFrame({x: dates, y: pd.to_numeric(df[y], errors="coerce")}).dropna().sort_values(x)
                plt.plot(plotted[x], plotted[y], color="#14b8a6", linewidth=2)
                plt.ylabel(y)
            else:
                counts = dates.dropna().dt.to_period("M").value_counts().sort_index()
                plt.plot(counts.index.astype(str), counts.values, color="#14b8a6", linewidth=2, marker="o")
                plt.ylabel("Records"); plt.xticks(rotation=35, ha="right")
            plt.xlabel(x)
        elif kind == "heatmap":
            corr = df.select_dtypes(include="number").corr()
            plt.imshow(corr, aspect="auto", cmap="BrBG", vmin=-1, vmax=1)
            plt.colorbar(label="Correlation")
            plt.xticks(range(len(corr.columns)), corr.columns, rotation=70, ha="right")
            plt.yticks(range(len(corr.columns)), corr.columns)
        plt.title(spec["title"], fontweight="bold")
        plt.tight_layout()
        plt.savefig(save_path, dpi=140, bbox_inches="tight")
        plt.close()

    def _insights(self, df, spec):
        x, y, kind = spec.get("x"), spec.get("y"), spec["kind"]
        if kind in {"histogram", "box"}:
            series = df[x].dropna()
            return [f"Minimum: {series.min():.3g}", f"Maximum: {series.max():.3g}", f"Mean: {series.mean():.3g}", f"Median: {series.median():.3g}"]
        if kind == "bar":
            counts = df[x].fillna("Missing").astype(str).value_counts()
            return [f"Unique categories: {len(counts)}", f"Most common: {counts.index[0]} ({counts.iloc[0]} records)"] if len(counts) else []
        if kind == "scatter":
            correlation = df[x].corr(df[y])
            return [f"Correlation: {correlation:.3f}"]
        if kind == "line":
            return [f"Valid dates: {pd.to_datetime(df[x], errors='coerce').notna().sum()}"]
        return []

    @staticmethod
    def _is_date(series, name):
        if pd.api.types.is_datetime64_any_dtype(series):
            return True
        if any(token in str(name).lower() for token in ["date", "time", "year", "month"]):
            sample = series.dropna().head(100)
            return not sample.empty and pd.to_datetime(sample, errors="coerce").notna().mean() >= 0.8
        return False

    @staticmethod
    def _normal(value):
        return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()

    def _detect_columns(self, df, query):
        normalized_query = f" {self._normal(query)} "
        matches = []
        for column in df.columns:
            name = self._normal(column)
            if name and f" {name} " in normalized_query:
                matches.append(column)
        return sorted(matches, key=lambda c: len(self._normal(c)), reverse=True)

    @staticmethod
    def _best_default_column(df):
        useful = [c for c in df.columns if not (str(c).lower() == "id" or str(c).lower().endswith("_id"))]
        return useful[0] if useful else (df.columns[0] if len(df.columns) else None)

    @staticmethod
    def _chart_path():
        return f"storage/charts/chart_{uuid.uuid4().hex}.png"
