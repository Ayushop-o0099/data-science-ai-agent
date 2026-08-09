from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd

from services.csv_reader import CSVReader


class DataCleaningTool:
    """Create a conservative cleaned copy of a tabular dataset."""

    def __init__(self):
        self.output_dir = Path("storage/cleaned")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def clean(self, file_path: str, session_id: str = "dataset", query: str = ""):
        original = CSVReader.read(file_path)
        df = original.copy()
        changes = []

        before = self._metrics(df)

        empty_rows = int(df.isna().all(axis=1).sum())
        if empty_rows:
            df = df.dropna(how="all")
            changes.append(f"Removed {empty_rows} completely empty rows")

        empty_columns = df.columns[df.isna().all()].tolist()
        if empty_columns:
            df = df.drop(columns=empty_columns)
            changes.append(f"Removed {len(empty_columns)} completely empty columns: {', '.join(map(str, empty_columns))}")

        text_columns = df.select_dtypes(include=["object", "string"]).columns.tolist()
        normalized_blanks = 0
        trimmed_cells = 0
        for column in text_columns:
            original_text = df[column].copy()
            non_null = df[column].notna()
            trimmed = df.loc[non_null, column].astype(str).str.strip()
            trimmed_cells += int((trimmed != df.loc[non_null, column].astype(str)).sum())
            df.loc[non_null, column] = trimmed
            blank_mask = df[column].astype("string").str.lower().isin(["", "na", "n/a", "null", "none", "nan", "-"])
            normalized_blanks += int(blank_mask.sum())
            df.loc[blank_mask, column] = pd.NA
        if trimmed_cells:
            changes.append(f"Trimmed whitespace in {trimmed_cells} text cells")
        if normalized_blanks:
            changes.append(f"Converted {normalized_blanks} blank or placeholder values to missing values")

        newly_empty_columns = df.columns[df.isna().all()].tolist()
        if newly_empty_columns:
            df = df.drop(columns=newly_empty_columns)
            changes.append(f"Removed {len(newly_empty_columns)} empty columns after normalizing blanks: {', '.join(map(str, newly_empty_columns))}")

        numeric_columns = df.select_dtypes(include="number").columns.tolist()
        infinite_count = 0
        for column in numeric_columns:
            mask = np.isinf(df[column])
            infinite_count += int(mask.sum())
            if mask.any():
                df.loc[mask, column] = np.nan
        if infinite_count:
            changes.append(f"Replaced {infinite_count} infinite numeric values")

        requested_column = next(
            (column for column in numeric_columns if str(column).lower() in query.lower()),
            next((column for column in numeric_columns if str(column).lower() == "quantity"), None)
        )
        if requested_column and "negative" in query.lower():
            negative_mask = df[requested_column] < 0
            negative_count = int(negative_mask.sum())
            if negative_count:
                df = df.loc[~negative_mask].copy()
                changes.append(f"Removed {negative_count} rows with negative {requested_column} values")

        if requested_column and "outlier" in query.lower():
            values = df[requested_column].dropna()
            q1, q3 = values.quantile([0.25, 0.75])
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            outlier_mask = (df[requested_column] < lower) | (df[requested_column] > upper)
            outlier_count = int(outlier_mask.sum())
            if outlier_count:
                df[requested_column] = df[requested_column].clip(lower=lower, upper=upper)
                changes.append(
                    f"Capped {outlier_count} {requested_column} outliers to the IQR range [{lower:.3g}, {upper:.3g}]"
                )

        duplicates = int(df.duplicated().sum())
        if duplicates:
            df = df.drop_duplicates()
            changes.append(f"Removed {duplicates} exact duplicate rows")

        imputed = {}
        for column in df.columns:
            missing = int(df[column].isna().sum())
            if not missing:
                continue
            if pd.api.types.is_numeric_dtype(df[column]):
                value = df[column].median()
                if pd.isna(value):
                    continue
                method = "median"
            else:
                modes = df[column].mode(dropna=True)
                if modes.empty:
                    continue
                value = modes.iloc[0]
                method = "most frequent value"
            df[column] = df[column].fillna(value)
            imputed[column] = {"count": missing, "method": method, "value": str(value)}
        if imputed:
            changes.append(f"Imputed missing values in {len(imputed)} columns")

        after = self._metrics(df)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        source = Path(file_path).stem
        output_path = self.output_dir / f"{session_id}_{source}_{stamp}_cleaned.csv"
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        return {
            "cleaned": True,
            "cleaned_column": requested_column,
            "output_path": str(output_path),
            "before": before,
            "after": after,
            "changes": changes or ["No safe automatic changes were necessary"],
            "imputation": imputed,
            "rows_removed": before["rows"] - after["rows"],
            "columns_removed": before["columns"] - after["columns"],
        }

    @staticmethod
    def _metrics(df):
        return {
            "rows": len(df),
            "columns": len(df.columns),
            "missing_cells": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
            "constant_columns": int(sum(df[column].nunique(dropna=True) <= 1 for column in df.columns)),
        }
