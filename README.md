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

## Deploying the web app

The React interface can be deployed to Netlify, but the Python AI API must be
deployed separately to a Python-capable host such as Render or Railway.

1. Deploy this repository's backend to Render/Railway with the start command
   `uvicorn api:app --host 0.0.0.0 --port $PORT`.
2. Add `GROQ_API_KEY` and `CORS_ORIGINS=https://YOUR-SITE.netlify.app` to that
   backend host's environment variables.
3. In Netlify, import this same GitHub repository. The included `netlify.toml`
   uses `frontend` as the base directory and publishes the Vite build output.
4. In Netlify site settings, add `VITE_API_URL` with the backend address plus
   `/api` (for example, `https://your-api.onrender.com/api`), then redeploy.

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
