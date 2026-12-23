# AI Code Explainer

AI Code Explainer is a local learning app for understanding Python snippets. It uses a React UI, FastAPI backend, SQLite history, Python AST parsing, and the local Ollama model `llama3.2:1b`. It does not execute submitted code or model-generated code. Trace values are AI predictions and may be inaccurate.

## Requirements

- Python 3.11 or newer (the backend parser accepts syntax supported by the installed Python runtime; the current development runtime is Python 3.14).
- Node.js 20 or newer and npm.
- Ollama installed locally with the `llama3.2:1b` model already present.
- No internet connection is needed during normal app use after dependencies and the model are installed. Frontend packages, fonts, and Monaco assets are bundled locally; no CDN, telemetry, cloud model, or remote API is used.

## Start locally

In one PowerShell terminal:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. The backend health endpoint is <http://127.0.0.1:8000/api/health>. Both servers bind to loopback only. To use a different local Ollama port or model tag, set `OLLAMA_URL` (loopback addresses only) and `OLLAMA_MODEL` before starting the backend. Set `CODE_EXPLAINER_DB` to choose another SQLite file.

## Troubleshooting

- Start Ollama using its normal local service workflow, then confirm the configured model is installed with `ollama list`. The app never pulls a model or selects a cloud fallback.
- If the model is unavailable, check `/api/health`, `OLLAMA_URL`, and `OLLAMA_MODEL`.
- If the frontend cannot reach the backend, confirm the backend is listening at `127.0.0.1:8000`.
- Snippets above the configured `MAX_SOURCE_CHARS` limit (default 18,000 characters) are rejected without truncation.

## Data and safety

Snippet source, explanations, simpler explanations, and trace attempts are stored in the local SQLite database (default: `backend/data/explainer.sqlite3`). History can be deleted in the UI. Model requests go only to Ollama on the local machine. The backend parses source with Python AST but never imports, evaluates, compiles, or runs user code. Trace output is an AI prediction, not verified runtime behavior. Syntax errors are explained from parser diagnostics and saved without needing a model request.

## Checks

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest
cd ..\frontend
npm test
npm run build
```

