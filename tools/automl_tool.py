from pathlib import Path
from datetime import datetime
import re

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from services.csv_reader import CSVReader
from tools.target_detector import TargetDetector


class AutoMLTool:
    """Train and compare lightweight, dependable tabular ML baselines."""

    def __init__(self):
        self.detector = TargetDetector()
        self.models_dir = Path("storage/models")
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def recommend(self, file_path: str):
        df = CSVReader.read(file_path)
        target_info = self.detector.detect(file_path)
        problem = target_info["problem_type"]
        if problem == "Classification":
            models = ["Logistic Regression", "Decision Tree", "Random Forest", "Gradient Boosting"]
        elif problem == "Regression":
            models = ["Linear Regression", "Decision Tree", "Random Forest", "Gradient Boosting"]
        else:
            models = []
        return {
            **target_info,
            "dataset_shape": {"rows": len(df), "columns": len(df.columns)},
            "recommended_models": [{"name": name, "reason": "Included in the automatic baseline comparison."} for name in models],
            "can_train": problem in {"Classification", "Regression"},
        }

    def train(self, file_path: str, target_column: str = None, session_id: str = "model", query: str = ""):
        df = CSVReader.read(file_path).replace([np.inf, -np.inf], np.nan)
        detected = self.detector.detect(file_path)
        target = target_column or self._target_from_query(query, df.columns) or detected["target_column"]
        if target not in df.columns:
            raise ValueError(f"Target column '{target}' was not found. Available columns: {', '.join(map(str, df.columns))}")

        data = df.dropna(subset=[target]).copy()
        if len(data) < 20:
            raise ValueError("At least 20 rows with a target value are required for reliable model training.")
        if data[target].nunique(dropna=True) < 2:
            raise ValueError(f"Target column '{target}' needs at least two distinct values.")

        problem = self._problem_type(data[target], target)
        original_rows = len(data)
        if len(data) > 5000:
            data = data.sample(n=5000, random_state=42)
        X, y = data.drop(columns=[target]), data[target]
        dropped_features = self._leakage_columns(X, target)
        for column in X.columns:
            if column in dropped_features:
                continue
            name = str(column).lower()
            unique = X[column].nunique(dropna=True)
            is_text = not pd.api.types.is_numeric_dtype(X[column])
            if is_text and (
                unique > 5000
                or any(token in name for token in ["date", "time", "timestamp"])
                or (any(token in name for token in ["invoice", "transaction", "order"]) and unique > 500)
            ):
                dropped_features.append(column)
        if dropped_features:
            X = X.drop(columns=dropped_features)
        useful = [c for c in X.columns if X[c].nunique(dropna=True) > 1]
        X = X[useful]
        if X.empty:
            raise ValueError("No usable feature columns remain after removing constant columns.")

        numeric = X.select_dtypes(include="number").columns.tolist()
        categorical = [c for c in X.columns if c not in numeric]
        transformers = []
        if numeric:
            transformers.append(("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric))
        if categorical:
            transformers.append(("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=5, max_categories=250, sparse_output=True))]), categorical))
        preprocess = ColumnTransformer(transformers=transformers)

        stratify = y if problem == "Classification" and y.value_counts().min() >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)
        candidates = self._candidates(problem)
        if len(y) >= 5000 or y.nunique() > 20:
            candidates.pop("Gradient Boosting", None)
        leaderboard, fitted = [], {}
        for name, estimator in candidates.items():
            try:
                pipeline = Pipeline([("preprocess", preprocess), ("model", estimator)])
                pipeline.fit(X_train, y_train)
                prediction = pipeline.predict(X_test)
                if problem == "Classification":
                    metrics = {"accuracy": round(float(accuracy_score(y_test, prediction)), 4), "f1_weighted": round(float(f1_score(y_test, prediction, average="weighted", zero_division=0)), 4)}
                    score = metrics["f1_weighted"]
                else:
                    metrics = {"r2": round(float(r2_score(y_test, prediction)), 4), "mae": round(float(mean_absolute_error(y_test, prediction)), 4), "rmse": round(float(mean_squared_error(y_test, prediction) ** 0.5), 4)}
                    score = metrics["r2"]
                leaderboard.append({"model": name, "score": score, "metrics": metrics})
                fitted[name] = pipeline
            except Exception as exc:
                leaderboard.append({"model": name, "score": None, "error": str(exc)})

        successful = [row for row in leaderboard if row["score"] is not None]
        if not successful:
            reasons = "; ".join(f"{row['model']}: {row.get('error', 'unknown error')}" for row in leaderboard)
            raise ValueError(f"None of the baseline models could be trained. Details: {reasons}")
        successful.sort(key=lambda row: row["score"], reverse=True)
        failed = [row for row in leaderboard if row["score"] is None]
        leaderboard = successful + failed
        winner = successful[0]
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_path = self.models_dir / f"{session_id}_{stamp}_best_model.pkl"
        winning_pipeline = fitted[winner["model"]]
        winning_pipeline.datasage_metadata_ = {
            "target_column": str(target),
            "problem_type": problem,
            "model_name": winner["model"],
            "excluded_features": [str(value) for value in dropped_features],
        }
        joblib.dump(winning_pipeline, model_path)

        return {
            "trained": True,
            "problem_type": problem,
            "target_column": target,
            "train_rows": len(X_train),
            "test_rows": len(X_test),
            "source_rows": original_rows,
            "sampled_for_training": original_rows > len(data),
            "feature_count": len(X.columns),
            "excluded_features": dropped_features,
            "best_model": winner["model"],
            "best_score": winner["score"],
            "primary_metric": "weighted F1" if problem == "Classification" else "R²",
            "leaderboard": leaderboard,
            "model_path": str(model_path),
        }

    @staticmethod
    def _target_from_query(query, columns):
        if not query or not re.search(r"\b(target|predict|prediction)\b", query, re.IGNORECASE):
            return None
        lowered = query.lower()
        # Match real column names rather than guessing free-form text. Longer
        # names are checked first so similarly named columns remain unambiguous.
        for column in sorted(columns, key=lambda value: len(str(value)), reverse=True):
            name = str(column).strip()
            if re.search(rf"(?<![\w]){re.escape(name.lower())}(?![\w])", lowered):
                return column
        return None

    @staticmethod
    def _problem_type(target, target_name=""):
        if not pd.api.types.is_numeric_dtype(target.dtype):
            return "Classification"
        unique = target.nunique(dropna=True)
        semantic_regression = any(token in str(target_name).lower() for token in [
            "quantity", "sales", "price", "revenue", "amount", "demand",
            "cost", "income", "temperature", "weight", "height"
        ])
        if semantic_regression and unique > 2:
            return "Regression"
        # Small numeric label sets (0/1, ratings, encoded classes) are
        # classification. Counts and continuous measurements with many
        # distinct values remain regression even in very large datasets.
        if unique <= 20 or (unique <= 50 and unique / max(len(target), 1) < 0.02):
            return "Classification"
        return "Regression"

    @staticmethod
    def _candidates(problem):
        if problem == "Classification":
            return {
                "Logistic Regression": LogisticRegression(max_iter=400, random_state=42),
                "Decision Tree": DecisionTreeClassifier(max_depth=10, random_state=42),
                "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
                "Gradient Boosting": GradientBoostingClassifier(random_state=42),
            }
        return {
            "Linear Regression": LinearRegression(),
            "Decision Tree": DecisionTreeRegressor(max_depth=10, random_state=42),
            "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
            "Gradient Boosting": GradientBoostingRegressor(random_state=42),
        }

    @staticmethod
    def _leakage_columns(features, target):
        dropped = []
        target_name = str(target).lower()
        outcome_targets = {"result", "outcome", "winner", "won", "label", "class"}
        for column in features.columns:
            name = str(column).lower()
            unique_ratio = features[column].nunique(dropna=True) / max(len(features), 1)
            if (name == "id" or name.endswith("_id")) and unique_ratio > 0.9:
                dropped.append(column)
                continue
            if target_name in outcome_targets and (name == "score" or name.endswith("_score") or name in {"final_score", "winning_team"}):
                dropped.append(column)
        return dropped
