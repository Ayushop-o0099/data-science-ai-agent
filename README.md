# Data Autopilot

Data Autopilot is a conversational data-science workbench. Upload a CSV, Excel, or JSON dataset and use natural-language requests to profile data, inspect quality, generate charts, explore relationships, and train baseline machine-learning models.

## Features

- React chat workspace with session history, file upload, chart rendering, themes, and voice input
- LangGraph router, planner, tool execution, memory, and dataset cache
- Automatic profile, statistics, missing-value, quality, and target analysis on upload
- Dataset-aware conversational responses
- Correlation, visualization, RAG, and chart vision tools
- AutoML classification and regression model comparison
- Leakage and identifier safeguards for model training
- Saved best preprocessing/model pipeline (`.pkl`)
- Downloadable Markdown dataset report
- Safe API error responses without Python tracebacks
- Autonomous football match prediction from a versioned public historical-results source

## Architecture

```mermaid
flowchart TD
    UI[React frontend] --> API[Starlette API]
    API --> AGENT[LangGraph data-science agent]
    AGENT --> ROUTER[Intent router]
    ROUTER --> PLAN[Planner]
    PLAN --> TOOLS[Tool node]
    TOOLS --> DS[Profiling / Statistics / Quality]
    TOOLS --> ML[AutoML training]
    TOOLS --> VIZ[Visualization / Vision]
    TOOLS --> RAG[RAG retrieval]
    AGENT <--> MEMORY[Conversation memory]
    AGENT <--> CACHE[Dataset cache]
    ML --> MODELS[Saved model pipelines]
```

## Run locally

```powershell
cd frontend
npm.cmd install
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:8000`.

## Demo workflow

1. Start a new chat and upload `storage/uploads/fifa_match_predictions_dataset.csv`.
2. Review the automatic dataset understanding card.
3. Ask: `Give me the main insights in simple terms.`
4. Ask: `Show the data quality report.`
5. Ask: `Show the strongest correlations.`
6. Ask: `Create a chart of the match results.`
7. Ask: `Train and compare models.`
8. Download the best model pipeline and the Markdown dataset report.

Without uploading a dataset, try `Predict FIFA final Brazil vs France`. The agent downloads the curated public match-history source, records provenance, creates chronological pre-match features, validates on the latest 20% of matches, and returns probabilities plus data and model downloads.

## AutoML behavior

AutoML detects a likely target, decides between classification and regression, preprocesses numeric and categorical features, trains four baseline models, compares suitable test-set metrics, and saves the winning complete pipeline under `storage/models/`.

Scores are estimates from one reproducible holdout split, not production guarantees. Identifier columns and obvious post-outcome score leakage are excluded when detected.

## MultiSense multimodal RAG

This repository also includes [MultiSense](multisense/README.md), a Python/Streamlit multimodal RAG assistant for text, PDFs, images, audio, and video. It uses Gemini multimodal embeddings, similarity retrieval, grounded answers with citations, and SQLite query history.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\multisense\requirements.txt
.\.venv\Scripts\python.exe -m streamlit run .\multisense\app.py
```
