"""HTTP API for the React frontend.

Run with: uvicorn api:app --reload --port 8000
"""

import math
import os
import uuid
import json
from pathlib import Path

import pandas as pd
import joblib
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, PlainTextResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from agent.agent import DataScienceAgent
from agent.memory import ConversationMemory
from services.config import config
from services.csv_reader import CSVReader
from services.dataset_cache import DatasetCache
from tools.profiler import DataProfiler
from tools.registry import ToolRegistry


memory = ConversationMemory()
agent = DataScienceAgent()
profiler = DataProfiler()
cache = DatasetCache()
tool_registry = ToolRegistry()


def clean(value):
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def session_payload(session_id):
    session = memory.load_session(session_id)
    if not session:
        return None
    messages = []
    for message in session.get("messages", []):
        item = dict(message)
        if item.get("chart"):
            item["chart_url"] = f"/api/charts/{Path(item['chart']).name}"
        if item.get("model"):
            item["model_url"] = f"/api/models/{Path(item['model']).name}"
        if item.get("cleaned_file"):
            item["cleaned_url"] = f"/api/cleaned/{Path(item['cleaned_file']).name}"
        if item.get("source_file"):
            item["source_url"] = f"/api/downloaded/{Path(item['source_file']).name}"
        if item.get("forecast_file"):
            item["forecast_url"] = f"/api/forecasts/{Path(item['forecast_file']).name}"
        messages.append(item)
    return {
        **session,
        "messages": messages,
        "dataset_name": Path(session["file_path"]).name if session.get("file_path") else None,
    }


async def health(_request):
    return JSONResponse({"status": "ok"})


async def list_sessions(_request):
    return JSONResponse(memory.list_sessions())


async def create_session(_request):
    session_id = memory.create_new_session()
    return JSONResponse(session_payload(session_id), status_code=201)


async def get_session(request):
    payload = session_payload(request.path_params["session_id"])
    return JSONResponse(payload or {"detail": "Session not found"}, status_code=200 if payload else 404)


async def delete_session(request):
    memory.delete_session(request.path_params["session_id"])
    return JSONResponse({"deleted": True})


async def rename_session(request: Request):
    session_id = request.path_params["session_id"]
    session = memory.load_session(session_id)
    if not session:
        return JSONResponse({"detail": "Session not found"}, status_code=404)
    body = await request.json()
    title = str(body.get("title", "")).strip()[:80]
    if not title:
        return JSONResponse({"detail": "Title is required"}, status_code=400)
    session["title"] = title
    memory._save(session_id, session)
    return JSONResponse(session_payload(session_id))


async def upload_dataset(request: Request):
    session_id = request.path_params["session_id"]
    memory.create_session(session_id)
    form = await request.form()
    upload = form.get("file")
    allowed = {".csv", ".xlsx", ".xls", ".json"}
    suffix = Path(upload.filename).suffix.lower() if upload else ""
    if not upload or suffix not in allowed:
        return JSONResponse({"detail": "Please upload a CSV, Excel, or JSON file."}, status_code=400)

    upload_dir = Path(config.UPLOAD_PATH)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(upload.filename).name
    source_path = upload_dir / f"{session_id}_{safe_name}"
    source_path.write_bytes(await upload.read())

    try:
        if suffix == ".csv":
            df = CSVReader.read(str(source_path))
        elif suffix in {".xlsx", ".xls"}:
            df = pd.read_excel(source_path)
        else:
            df = pd.read_json(source_path)
        path = source_path if suffix == ".csv" else upload_dir / f"{session_id}_{Path(safe_name).stem}.csv"
        if path != source_path:
            df.to_csv(path, index=False)
        profile = profiler.profile(str(path))
    except Exception as exc:
        source_path.unlink(missing_ok=True)
        return JSONResponse({"detail": f"Could not read dataset: {exc}"}, status_code=400)

    statistics = tool_registry.execute("statistics", file_path=str(path))
    missing = tool_registry.execute("missing_values", file_path=str(path))
    quality = tool_registry.execute("data_quality", file_path=str(path))
    automl = tool_registry.execute("automl", file_path=str(path))
    suggestions = tool_registry.execute("visualization_suggestions", file_path=str(path))
    for key, value in {
        "profile": profile,
        "statistics": statistics,
        "missing_values": missing,
        "quality": quality,
        "automl_recommendation": automl,
    }.items():
        cache.save(session_id, key, value)
    memory.set_dataset(session_id, str(path))
    preview = [
        {str(key): clean(value) for key, value in row.items()}
        for row in df.head(30).to_dict(orient="records")
    ]
    numeric = df.select_dtypes(include="number")
    correlations = {
        col: {other: clean(value) for other, value in values.items()}
        for col, values in numeric.corr().fillna(0).to_dict().items()
    }
    distributions = {}
    for col in numeric.columns[:12]:
        series = numeric[col].dropna()
        if series.empty:
            continue
        counts, edges = pd.cut(series, bins=min(10, max(3, series.nunique())), duplicates="drop", retbins=True)
        grouped = counts.value_counts(sort=False)
        distributions[col] = [
            {"range": str(bucket), "count": int(count)} for bucket, count in grouped.items()
        ]

    return JSONResponse({
        "name": safe_name,
        "filename": safe_name,
        "profile": profile,
        "preview": preview,
        "correlations": correlations,
        "distributions": distributions,
        "understanding": {
            "problem_type": automl.get("problem_type"),
            "target_column": automl.get("target_column"),
            "numeric_columns": len(profile["numeric_columns"]),
            "categorical_columns": len(profile["categorical_columns"]),
            "total_missing": missing["total_missing"],
            "quality_warnings": len(quality["constant_columns"]) + len(quality["high_cardinality"]),
        },
        "report_url": f"/api/sessions/{session_id}/report",
        "suggestions": suggestions,
    })


async def dataset(request):
    session_id = request.path_params["session_id"]
    path = memory.get_dataset(session_id)
    if not path or not os.path.exists(path):
        return JSONResponse({"detail": "No dataset attached."}, status_code=404)
    df = pd.read_csv(path)
    numeric = df.select_dtypes(include="number")
    distributions = {}
    for col in numeric.columns[:12]:
        series = numeric[col].dropna()
        if series.empty:
            continue
        counts, _ = pd.cut(series, bins=min(10, max(3, series.nunique())), duplicates="drop", retbins=True)
        distributions[col] = [{"range": str(bucket), "count": int(count)} for bucket, count in counts.value_counts(sort=False).items()]
    return JSONResponse({
        "name": Path(path).name.split("_", 1)[-1],
        "profile": profiler.profile(path),
        "preview": [{str(k): clean(v) for k, v in row.items()} for row in df.head(30).to_dict("records")],
        "correlations": {c: {k: clean(v) for k, v in vals.items()} for c, vals in df.select_dtypes(include="number").corr().fillna(0).to_dict().items()},
        "distributions": distributions,
        "report_url": f"/api/sessions/{session_id}/report",
    })


async def chat(request: Request):
    session_id = request.path_params["session_id"]
    body = await request.json()
    message = str(body.get("message", "")).strip()
    if not message:
        return JSONResponse({"detail": "Message is required."}, status_code=400)
    try:
        result = agent.run(session_id, message, memory.get_dataset(session_id))
        chart = result.get("chart")
        if chart:
            result["chart_url"] = f"/api/charts/{Path(chart).name}"
        model_path = result.get("tool_outputs", {}).get("automl", {}).get("model_path")
        if model_path:
            result["model_url"] = f"/api/models/{Path(model_path).name}"
        cleaned_path = result.get("tool_outputs", {}).get("cleaning", {}).get("output_path")
        if cleaned_path:
            result["cleaned_url"] = f"/api/cleaned/{Path(cleaned_path).name}"
        football = result.get("tool_outputs", {}).get("football_prediction", {})
        if football.get("model_path"):
            result["model_url"] = f"/api/models/{Path(football['model_path']).name}"
        if football.get("source_path"):
            result["source_url"] = f"/api/downloaded/{Path(football['source_path']).name}"
        imported = result.get("tool_outputs", {}).get("public_dataset_import", {})
        if imported.get("file_path"):
            result["source_url"] = f"/api/downloaded/{Path(imported['file_path']).name}"
        forecast = result.get("tool_outputs", {}).get("forecast", {})
        if forecast.get("chart_path"):
            result["chart_url"] = f"/api/charts/{Path(forecast['chart_path']).name}"
        if forecast.get("model_path"):
            result["model_url"] = f"/api/models/{Path(forecast['model_path']).name}"
        if forecast.get("forecast_path"):
            result["forecast_url"] = f"/api/forecasts/{Path(forecast['forecast_path']).name}"
        return JSONResponse(result)
    except Exception as exc:
        return JSONResponse({"detail": friendly_error(exc)}, status_code=500)


async def chart(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/charts") / name
    if not path.exists():
        return JSONResponse({"detail": "Chart not found"}, status_code=404)
    return FileResponse(path)


def friendly_error(exc):
    message = str(exc)
    lowered = message.lower()
    if "model" in lowered and ("does not exist" in lowered or "model_not_found" in lowered):
        return "The configured AI model is unavailable. Please check GROQ_MODEL in the project .env file."
    if "api_key" in lowered or "authentication" in lowered or "401" in lowered:
        return "The AI provider could not authenticate. Please check the GROQ_API_KEY setting."
    if "rate limit" in lowered or "429" in lowered:
        return "The AI provider is temporarily rate-limited. Please wait a moment and try again."
    if isinstance(exc, KeyError):
        return f"A required column or field was not found: {message}"
    if isinstance(exc, (ValueError, FileNotFoundError)):
        return message
    return "The request could not be completed. Please check the dataset and try again."


async def report(request):
    session_id = request.path_params["session_id"]
    session = memory.load_session(session_id)
    if not session:
        return JSONResponse({"detail": "Session not found"}, status_code=404)
    data = cache.load(session_id)
    profile = data.get("profile", {})
    quality = data.get("quality", {})
    automl = data.get("automl") or data.get("automl_recommendation", {})
    title = Path(session.get("file_path") or "dataset").name
    lines = [f"# Dataset Analysis Report: {title}", "", "## Overview", ""]
    lines += [f"- Rows: {profile.get('rows', 'Unknown')}", f"- Columns: {profile.get('columns', 'Unknown')}", f"- Duplicate rows: {profile.get('duplicates', 'Unknown')}", f"- Missing cells: {sum(profile.get('missing_values', {}).values())}", ""]
    lines += ["## Column Types", "", f"- Numeric: {', '.join(profile.get('numeric_columns', [])) or 'None'}", f"- Categorical: {', '.join(profile.get('categorical_columns', [])) or 'None'}", ""]
    lines += ["## Data Quality", "", f"- Constant columns: {', '.join(quality.get('constant_columns', [])) or 'None'}", f"- High-cardinality columns: {', '.join(quality.get('high_cardinality', [])) or 'None'}", ""]
    if automl:
        lines += ["## Machine Learning", "", f"- Problem type: {automl.get('problem_type', 'Unknown')}", f"- Target: {automl.get('target_column', 'Unknown')}"]
        if automl.get("trained"):
            lines += [f"- Best model: {automl.get('best_model')}", f"- Best score: {automl.get('best_score')}", "", "### Leaderboard", "", "```json", json.dumps(automl.get("leaderboard", []), indent=2), "```"]
    content = "\n".join(lines)
    filename = f"{session_id}_dataset_report.md"
    return PlainTextResponse(content, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


async def model_file(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/models") / name
    if not path.exists() or path.suffix.lower() not in {".pkl", ".pt"}:
        return JSONResponse({"detail": "Model not found"}, status_code=404)
    return FileResponse(path, filename=name, media_type="application/octet-stream")


async def evaluate_model(request):
    name = Path(request.path_params["name"]).name
    model_path = Path("storage/models") / name
    if not model_path.exists() or model_path.suffix.lower() != ".pkl":
        return JSONResponse({"detail": "Model not found"}, status_code=404)
    form = await request.form()
    upload = form.get("file")
    if not upload or Path(upload.filename).suffix.lower() != ".csv":
        return JSONResponse({"detail": "Upload a labeled CSV test dataset."}, status_code=400)
    evaluation_dir = Path("storage/evaluations")
    evaluation_dir.mkdir(parents=True, exist_ok=True)
    source = evaluation_dir / f"test_{uuid.uuid4().hex[:8]}.csv"
    source.write_bytes(await upload.read())
    try:
        pipeline = joblib.load(model_path)
        metadata = getattr(pipeline, "datasage_metadata_", {})
        target = metadata.get("target_column")
        if not target:
            raise ValueError("This older model has no target metadata. Retrain it once, then evaluate the new model.")
        df = CSVReader.read(str(source)).replace([np.inf, -np.inf], np.nan)
        if target not in df.columns:
            raise ValueError(f"The test CSV must contain the target column '{target}' for evaluation.")
        labeled = df.dropna(subset=[target]).copy()
        if labeled.empty:
            raise ValueError("The test CSV has no labeled rows to evaluate.")
        actual = labeled[target]
        prediction = pipeline.predict(labeled.drop(columns=[target]))
        problem = metadata.get("problem_type")
        if problem == "Classification":
            metrics = {
                "accuracy": round(float(accuracy_score(actual, prediction)), 4),
                "f1_weighted": round(float(f1_score(actual, prediction, average="weighted", zero_division=0)), 4),
            }
        else:
            metrics = {
                "r2": round(float(r2_score(actual, prediction)), 4),
                "mae": round(float(mean_absolute_error(actual, prediction)), 4),
                "rmse": round(float(mean_squared_error(actual, prediction) ** 0.5), 4),
            }
        output = labeled.copy()
        output[f"Predicted_{target}"] = prediction
        result_name = f"{Path(upload.filename).stem}_{Path(name).stem}_predictions.csv"
        output_path = evaluation_dir / result_name
        output.to_csv(output_path, index=False, encoding="utf-8-sig")
        return JSONResponse({
            "problem_type": problem, "target_column": target,
            "model_name": metadata.get("model_name", "Saved model"),
            "evaluated_rows": len(labeled), "metrics": metrics,
            "predictions_url": f"/api/evaluations/{result_name}",
        })
    except Exception as exc:
        return JSONResponse({"detail": friendly_error(exc)}, status_code=400)
    finally:
        source.unlink(missing_ok=True)


async def evaluation_file(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/evaluations") / name
    if not path.exists() or path.suffix.lower() != ".csv":
        return JSONResponse({"detail": "Evaluation file not found"}, status_code=404)
    return FileResponse(path, filename=name, media_type="text/csv")


async def cleaned_file(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/cleaned") / name
    if not path.exists() or path.suffix.lower() != ".csv":
        return JSONResponse({"detail": "Cleaned dataset not found"}, status_code=404)
    return FileResponse(path, filename=name, media_type="text/csv")


async def forecast_file(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/forecasts") / name
    if not path.exists() or path.suffix.lower() != ".csv":
        return JSONResponse({"detail": "Forecast not found"}, status_code=404)
    return FileResponse(path, filename=name, media_type="text/csv")


async def downloaded_file(request):
    name = Path(request.path_params["name"]).name
    path = Path("storage/downloaded") / name
    if not path.exists() or path.suffix.lower() not in {".csv", ".json"}:
        return JSONResponse({"detail": "Downloaded dataset not found"}, status_code=404)
    return FileResponse(path, filename=name, media_type="text/csv" if path.suffix.lower() == ".csv" else "application/json")


async def unhandled_error(_request, exc):
    return JSONResponse({"detail": friendly_error(exc)}, status_code=500)


routes = [
    Route("/api/health", health),
    Route("/api/sessions", list_sessions),
    Route("/api/sessions", create_session, methods=["POST"]),
    Route("/api/sessions/{session_id}", get_session),
    Route("/api/sessions/{session_id}", rename_session, methods=["PATCH"]),
    Route("/api/sessions/{session_id}", delete_session, methods=["DELETE"]),
    Route("/api/sessions/{session_id}/upload", upload_dataset, methods=["POST"]),
    Route("/api/sessions/{session_id}/dataset", dataset),
    Route("/api/sessions/{session_id}/chat", chat, methods=["POST"]),
    Route("/api/sessions/{session_id}/report", report),
    Route("/api/charts/{name}", chart),
    Route("/api/models/{name}", model_file),
    Route("/api/models/{name}/evaluate", evaluate_model, methods=["POST"]),
    Route("/api/evaluations/{name}", evaluation_file),
    Route("/api/cleaned/{name}", cleaned_file),
    Route("/api/forecasts/{name}", forecast_file),
    Route("/api/downloaded/{name}", downloaded_file),
]

frontend_dist = Path(__file__).parent / "frontend" / "dist"
if frontend_dist.exists():
    routes.extend([
        Mount("/assets", app=StaticFiles(directory=frontend_dist / "assets"), name="assets"),
        Route("/", lambda _request: FileResponse(frontend_dist / "index.html")),
    ])

cors_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]

app = Starlette(
    routes=routes,
    middleware=[Middleware(CORSMiddleware, allow_origins=cors_origins, allow_methods=["*"], allow_headers=["*"])],
    exception_handlers={Exception: unhandled_error},
)
