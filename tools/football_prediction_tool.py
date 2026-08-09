import hashlib
import json
import re
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import requests
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score


class FootballPredictionTool:
    SOURCE_URL = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
    SOURCE_PAGE = "https://github.com/martj42/international_results"
    SOURCE_NAME = "International football results"

    def __init__(self):
        self.download_dir = Path("storage/downloaded")
        self.model_dir = Path("storage/models")
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.model_dir.mkdir(parents=True, exist_ok=True)

    def predict(self, query: str, session_id: str = "football"):
        team_a, team_b = self._parse_teams(query)
        source_path, metadata_path = self._download()
        raw = pd.read_csv(source_path)
        features, current = self._engineer(raw)
        team_a = self._resolve_team(team_a, current)
        team_b = self._resolve_team(team_b, current)
        if team_a == team_b:
            raise ValueError("Please provide two different teams to predict a match.")

        feature_columns = [
            "home_elo", "away_elo", "elo_difference", "home_form", "away_form",
            "form_difference", "home_goal_difference", "away_goal_difference",
            "goal_difference_delta", "home_experience", "away_experience", "neutral",
        ]
        split = max(int(len(features) * 0.8), 1)
        train, test = features.iloc[:split], features.iloc[split:]
        model = RandomForestClassifier(
            n_estimators=260,
            max_depth=14,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        )
        model.fit(train[feature_columns], train["result"])
        test_prediction = model.predict(test[feature_columns])

        home = current[team_a]
        away = current[team_b]
        row = pd.DataFrame([{
            "home_elo": home["elo"],
            "away_elo": away["elo"],
            "elo_difference": home["elo"] - away["elo"],
            "home_form": self._average(home["points"]),
            "away_form": self._average(away["points"]),
            "form_difference": self._average(home["points"]) - self._average(away["points"]),
            "home_goal_difference": self._average(home["goal_diff"]),
            "away_goal_difference": self._average(away["goal_diff"]),
            "goal_difference_delta": self._average(home["goal_diff"]) - self._average(away["goal_diff"]),
            "home_experience": home["games"],
            "away_experience": away["games"],
            "neutral": 1,
        }])
        probabilities = dict(zip(model.classes_, model.predict_proba(row[feature_columns])[0]))
        labels = {"H": team_a, "D": "Draw after regulation/recorded match time", "A": team_b}
        prediction = max(probabilities, key=probabilities.get)
        probability_output = {labels[key]: round(float(value), 4) for key, value in probabilities.items()}

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_path = self.model_dir / f"{session_id}_{stamp}_football_predictor.pkl"
        joblib.dump({"model": model, "features": feature_columns, "teams": sorted(current), "source": self.SOURCE_URL}, model_path)

        return {
            "predicted_outcome": labels[prediction],
            "probabilities": probability_output,
            "team_a": team_a,
            "team_b": team_b,
            "validation": {
                "method": "Chronological 80/20 holdout",
                "matches": len(test),
                "accuracy": round(float(accuracy_score(test["result"], test_prediction)), 4),
                "weighted_f1": round(float(f1_score(test["result"], test_prediction, average="weighted", zero_division=0)), 4),
            },
            "training_matches": len(train),
            "feature_count": len(feature_columns),
            "latest_match_date": str(
                pd.to_datetime(raw["date"], errors="coerce")
                .loc[lambda values: values <= pd.Timestamp.now().normalize()]
                .max()
                .date()
            ),
            "source_name": self.SOURCE_NAME,
            "source_page": self.SOURCE_PAGE,
            "source_path": str(source_path),
            "metadata_path": str(metadata_path),
            "model_path": str(model_path),
            "limitations": [
                "This predicts the recorded match result from historical team-level form and Elo-style ratings.",
                "It does not include live lineups, injuries, tactics, betting odds, or current official FIFA rankings.",
                "A final that is drawn may later be decided by extra time or penalties, which this probability does not separately model.",
            ],
        }

    def _download(self):
        response = requests.get(self.SOURCE_URL, timeout=30, stream=True, headers={"User-Agent": "Data-Autopilot/1.0"})
        response.raise_for_status()
        content_length = int(response.headers.get("content-length", 0))
        if content_length and content_length > 25 * 1024 * 1024:
            raise ValueError("The discovered football dataset exceeds the 25 MB safety limit.")
        chunks, total = [], 0
        for chunk in response.iter_content(1024 * 256):
            total += len(chunk)
            if total > 25 * 1024 * 1024:
                raise ValueError("The downloaded football dataset exceeds the 25 MB safety limit.")
            chunks.append(chunk)
        content = b"".join(chunks)
        if not content.startswith(b"date,home_team,away_team"):
            raise ValueError("The public football source returned an unexpected schema.")
        checksum = hashlib.sha256(content).hexdigest()
        version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = self.download_dir / f"international_results_{version}.csv"
        path.write_bytes(content)
        metadata = {
            "source_name": self.SOURCE_NAME,
            "source_url": self.SOURCE_URL,
            "source_page": self.SOURCE_PAGE,
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
            "sha256": checksum,
            "bytes": len(content),
            "version": version,
            "license_note": "Public repository; review the source page before redistribution or commercial use.",
        }
        metadata_path = path.with_suffix(".metadata.json")
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return path, metadata_path

    def _engineer(self, raw):
        required = {"date", "home_team", "away_team", "home_score", "away_score", "neutral"}
        missing = required.difference(raw.columns)
        if missing:
            raise ValueError(f"The football source is missing required columns: {', '.join(sorted(missing))}")
        df = raw.copy()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date", "home_team", "away_team", "home_score", "away_score"])
        df = df[df["date"] <= pd.Timestamp.now().normalize()].sort_values("date")
        states = defaultdict(self._new_state)
        records = []
        for match in df.itertuples(index=False):
            home, away = states[match.home_team], states[match.away_team]
            records.append({
                "home_elo": home["elo"], "away_elo": away["elo"], "elo_difference": home["elo"] - away["elo"],
                "home_form": self._average(home["points"]), "away_form": self._average(away["points"]),
                "form_difference": self._average(home["points"]) - self._average(away["points"]),
                "home_goal_difference": self._average(home["goal_diff"]), "away_goal_difference": self._average(away["goal_diff"]),
                "goal_difference_delta": self._average(home["goal_diff"]) - self._average(away["goal_diff"]),
                "home_experience": home["games"], "away_experience": away["games"], "neutral": int(bool(match.neutral)),
                "result": "H" if match.home_score > match.away_score else "A" if match.away_score > match.home_score else "D",
            })
            self._update(home, away, float(match.home_score), float(match.away_score))
        return pd.DataFrame(records), states

    @staticmethod
    def _new_state():
        return {"elo": 1500.0, "points": deque(maxlen=5), "goal_diff": deque(maxlen=5), "games": 0}

    @staticmethod
    def _average(values):
        return float(np.mean(values)) if values else 0.0

    def _update(self, home, away, home_score, away_score):
        actual = 1.0 if home_score > away_score else 0.0 if home_score < away_score else 0.5
        expected = 1 / (1 + 10 ** ((away["elo"] - home["elo"]) / 400))
        adjustment = 24 * (actual - expected)
        home["elo"] += adjustment; away["elo"] -= adjustment
        home["points"].append(3 if actual == 1 else 1 if actual == 0.5 else 0)
        away["points"].append(3 if actual == 0 else 1 if actual == 0.5 else 0)
        home["goal_diff"].append(home_score - away_score); away["goal_diff"].append(away_score - home_score)
        home["games"] += 1; away["games"] += 1

    @staticmethod
    def _parse_teams(query):
        cleaned = re.sub(r"\b(predict|prediction|fifa|world cup|final|match|game|winner|who will win|between)\b", " ", query, flags=re.IGNORECASE)
        match = re.search(r"(.+?)\s+(?:vs\.?|versus|v)\s+(.+)", cleaned, flags=re.IGNORECASE)
        if not match:
            original = re.search(r"between\s+(.+?)\s+and\s+(.+?)(?:[?.!]|$)", query, flags=re.IGNORECASE)
            if original:
                return original.group(1).strip(), original.group(2).strip()
            raise ValueError("Please name two teams, for example: Predict Brazil vs France.")
        return match.group(1).strip(" ,.-"), match.group(2).strip(" ,.?!-" )

    @staticmethod
    def _resolve_team(requested, states):
        exact = {team.lower(): team for team in states}
        if requested.lower() in exact:
            return exact[requested.lower()]
        partial = [team for team in states if requested.lower() in team.lower() or team.lower() in requested.lower()]
        if len(partial) == 1:
            return partial[0]
        suggestions = sorted(states, key=lambda team: FootballPredictionTool._similarity(requested.lower(), team.lower()), reverse=True)[:5]
        raise ValueError(f"I could not match team '{requested}'. Try one of: {', '.join(suggestions)}")

    @staticmethod
    def _similarity(left, right):
        return len(set(left.split()) & set(right.split())) * 10 - abs(len(left) - len(right))
