from datetime import datetime
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from torch import nn

from services.csv_reader import CSVReader


class _LSTM(nn.Module):
    def __init__(self, hidden=32):
        super().__init__()
        self.lstm = nn.LSTM(1, hidden, batch_first=True)
        self.output = nn.Linear(hidden, 1)

    def forward(self, x):
        values, _ = self.lstm(x)
        return self.output(values[:, -1, :])


class TimeSeriesForecastTool:
    def __init__(self):
        self.model_dir = Path("storage/models")
        self.forecast_dir = Path("storage/forecasts")
        self.chart_dir = Path("storage/charts")
        for directory in [self.model_dir, self.forecast_dir, self.chart_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def train(self, file_path, query="", session_id="forecast", use_lstm=True):
        df = CSVReader.read(file_path)
        date_column = self._date_column(df, query)
        value_column = self._value_column(df, query, date_column)
        series, frequency = self._series(df, date_column, value_column)
        if len(series) < 40:
            raise ValueError(f"Time-series forecasting needs at least 40 aggregated periods; only {len(series)} were available.")

        values = series.values.astype("float32")
        train_end = int(len(values) * 0.8)
        train_values = values[:train_end]
        minimum, maximum = float(train_values.min()), float(train_values.max())
        scale = maximum - minimum or 1.0
        normalized = (values - minimum) / scale
        lookback = min(30, max(7, train_end // 8))
        X, y, target_indexes = self._sequences(normalized, lookback)
        train_mask = target_indexes < train_end
        test_mask = ~train_mask
        if test_mask.sum() < 5:
            raise ValueError("Not enough chronological test periods remain after creating sequences.")

        torch.manual_seed(42)
        model = _LSTM(hidden=32)
        optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
        loss_fn = nn.MSELoss()
        train_x = torch.tensor(X[train_mask]).unsqueeze(-1)
        train_y = torch.tensor(y[train_mask]).unsqueeze(-1)
        model.train()
        for _ in range(70):
            optimizer.zero_grad()
            prediction = model(train_x)
            loss = loss_fn(prediction, train_y)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            test_prediction = model(torch.tensor(X[test_mask]).unsqueeze(-1)).squeeze(-1).numpy()
        actual = y[test_mask] * scale + minimum
        predicted = test_prediction * scale + minimum
        mae = float(np.mean(np.abs(actual - predicted)))
        rmse = float(np.sqrt(np.mean((actual - predicted) ** 2)))
        nonzero = np.abs(actual) > 1e-8
        mape = float(np.mean(np.abs((actual[nonzero] - predicted[nonzero]) / actual[nonzero])) * 100) if nonzero.any() else None

        horizon = 14 if frequency == "D" else 6
        window = normalized[-lookback:].tolist()
        future_scaled = []
        with torch.no_grad():
            for _ in range(horizon):
                tensor = torch.tensor(window[-lookback:], dtype=torch.float32).view(1, lookback, 1)
                next_value = float(model(tensor).item())
                future_scaled.append(next_value)
                window.append(next_value)
        future = np.maximum(np.array(future_scaled) * scale + minimum, 0)
        offset = pd.tseries.frequencies.to_offset(frequency)
        future_dates = pd.date_range(series.index[-1] + offset, periods=horizon, freq=frequency)
        forecast = pd.DataFrame({date_column: future_dates, f"forecast_{value_column}": future})

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        forecast_path = self.forecast_dir / f"{session_id}_{stamp}_forecast.csv"
        model_path = self.model_dir / f"{session_id}_{stamp}_lstm_forecaster.pt"
        chart_path = self.chart_dir / f"{session_id}_{stamp}_forecast.png"
        forecast.to_csv(forecast_path, index=False, encoding="utf-8-sig")
        torch.save({"state_dict": model.state_dict(), "lookback": lookback, "minimum": minimum, "scale": scale, "date_column": date_column, "value_column": value_column, "frequency": frequency}, model_path)
        self._chart(series, future_dates, future, chart_path, value_column)
        return {
            "trained": True, "model_type": "LSTM", "date_column": date_column, "value_column": value_column,
            "frequency": "Daily" if frequency == "D" else "Monthly", "periods": len(series), "lookback": lookback,
            "train_periods": int(train_mask.sum()), "test_periods": int(test_mask.sum()),
            "metrics": {"mae": round(mae, 3), "rmse": round(rmse, 3), "mape_percent": round(mape, 2) if mape is not None else None},
            "forecast_horizon": horizon, "forecast": [{"date": str(date.date()), "value": round(float(value), 3)} for date, value in zip(future_dates, future)],
            "model_path": str(model_path), "forecast_path": str(forecast_path), "chart_path": str(chart_path),
        }

    @staticmethod
    def _date_column(df, query):
        for column in df.columns:
            if column.lower() in query.lower() and ("date" in column.lower() or "time" in column.lower()):
                return column
        candidates = [c for c in df.columns if any(token in c.lower() for token in ["date", "time", "timestamp"])]
        for column in candidates:
            if pd.to_datetime(df[column].dropna().head(200), errors="coerce").notna().mean() >= 0.8:
                return column
        raise ValueError("I could not detect a date column. Please mention the date column to use.")

    @staticmethod
    def _value_column(df, query, date_column):
        numeric = [c for c in df.select_dtypes(include="number").columns if c != date_column]
        for column in numeric:
            if column.lower() in query.lower():
                return column
        priorities = ["quantity", "sales", "demand", "revenue", "amount", "units", "value"]
        for name in priorities:
            match = next((c for c in numeric if name in c.lower()), None)
            if match:
                return match
        if numeric:
            return numeric[0]
        raise ValueError("I could not detect a numeric demand or value column to forecast.")

    @staticmethod
    def _series(df, date_column, value_column):
        dates = pd.to_datetime(df[date_column], errors="coerce")
        values = pd.to_numeric(df[value_column], errors="coerce")
        valid = pd.DataFrame({"date": dates, "value": values}).dropna()
        valid = valid[valid["value"] >= 0]
        span = (valid["date"].max() - valid["date"].min()).days
        frequency = "D" if span <= 365 * 3 else "MS"
        series = valid.set_index("date")["value"].resample(frequency).sum().asfreq(frequency, fill_value=0)
        return series, frequency

    @staticmethod
    def _sequences(values, lookback):
        X, y, indexes = [], [], []
        for index in range(lookback, len(values)):
            X.append(values[index - lookback:index]); y.append(values[index]); indexes.append(index)
        return np.array(X, dtype="float32"), np.array(y, dtype="float32"), np.array(indexes)

    @staticmethod
    def _chart(series, future_dates, future, path, value_column):
        plt.figure(figsize=(8, 4.6))
        recent = series.tail(min(len(series), 120))
        plt.plot(recent.index, recent.values, label="Historical", color="#64748b")
        plt.plot(future_dates, future, label="LSTM forecast", color="#14b8a6", marker="o")
        plt.title(f"{value_column} Forecast"); plt.ylabel(value_column); plt.legend(); plt.tight_layout()
        plt.savefig(path, dpi=140, bbox_inches="tight"); plt.close()
