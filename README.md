# RAGForge — Document Intelligence Studio

[![CI](https://github.com/Praveenkumar798/RAGForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Praveenkumar798/RAGForge/actions)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![React](https://img.shields.io/badge/React-19-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-API-green)

An authenticated retrieval-augmented generation (RAG) application for PDF and TXT documents, built with FastAPI, React, ChromaDB, Sentence Transformers and LangChain.

## Engineering highlights
- Persistent semantic retrieval with per-user vector collections.
- JWT sessions and Argon2 password hashing.
- Optional OpenAI generation with source evidence and citation-ID validation.
- Retrieval evaluation utilities for precision, recall and reciprocal rank.
- Multi-stage Docker packaging and automated backend/frontend CI.
- Verified CI baseline: 13 tests passed and React production build succeeded ([run](https://github.com/Praveenkumar798/RAGForge/actions/runs/49813218792)).

**Status:** Local portfolio prototype; public cloud deployment and real-model end-to-end validation remain pending.

## Architecture
```mermaid
flowchart LR
 A[Document upload] --> B[Extract and chunk]
 B --> C[Sentence embeddings]
 C --> D[Persistent ChromaDB index]
 Q[Question] --> D
 D --> E[Ranked passages and citations]
 E --> F[Optional LLM answer]
```

## Local setup
Python 3.11 recommended.
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs for the API or http://localhost:8000 for the browser UI once the application files are present.

Set `OPENAI_API_KEY` in your environment to enable answer generation. Without a key, the API returns retrieved passages. The embedding model downloads on first use.

## Scope
Local authenticated prototype. The index persists locally in `data/chroma` (override with `RAGFORGE_DATA_DIR`). Stop the server before deleting this directory to reset the index. Documents indexed by the old in-memory version must be uploaded again. For Docker persistence, mount a volume at `/app/data`. Do not expose publicly before rate limiting, TLS, security testing and stronger upload controls are implemented. Retrieved documents are untrusted; citations are evidence references, not a guarantee of answer correctness.

## Author
[Praveen Kumar](https://github.com/Praveenkumar798)

## Generation and evaluation
LangChain LCEL composes the prompt, OpenAI model and string parser. The `/ask` response includes citation-ID validation for generated answers. `app/evaluation.py` also provides precision, recall and reciprocal rank for labeled retrieval experiments. Run `python -m pytest -q` for unit tests. Citation validation checks references, not factual entailment or hallucination; a labeled evaluation dataset is still needed.

## React dashboard
Start the FastAPI server on port 8000, then in a second terminal run:
```bash
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173. Vite proxies API requests to the local backend. The dashboard includes session upload history, question history, selectable evidence and citation checks. Run `npm run build` to verify the frontend. The production bundle requires a reverse proxy or static hosting configuration that routes API requests to FastAPI.

## Authentication
Set a strong stable `RAGFORGE_JWT_SECRET` (at least 32 characters) before starting FastAPI. In PowerShell: `$env:RAGFORGE_JWT_SECRET = (python -c "import secrets; print(secrets.token_hex(32))")`. Keep the secret private and reuse it across restarts if existing sessions should remain valid. Register in the React dashboard with a password of at least 12 characters. Each account has a separate ChromaDB collection. The old shared collection is not accessible through the new API; re-upload documents into your account. JWTs expire after one hour and are kept in browser memory. Use the React dashboard; the legacy HTML page does not support authentication. Public deployment is not yet supported.

## Security checks
`python -m pytest -q` exercises authentication, expired tokens, upload validation and private collection isolation with a fake embedding model and temporary databases. Authentication has a local in-process IP limit of 10 attempts per minute; production needs shared rate limiting, trusted proxy configuration, HTTPS, upload limits at the edge and resource quotas. These tests are not a security audit.

## Container deployment
Copy `.env.example` to `.env`, set a random JWT secret, then run `docker compose up --build`. Open http://localhost:8000. The multi-stage image builds React and serves it from FastAPI, runs as a non-root user and persists users, embeddings and model cache in a named volume. The first startup may download the embedding model. Do not run `docker compose down -v` unless you intend to delete stored data. Compose binds to localhost only. For cloud staging use one instance with a writable persistent disk at `/app/data` owned by UID 10001, HTTPS and secret injection. Public exposure still requires edge upload limits, shared abuse controls, quotas and security verification. Docker build and cloud deployment are not yet verified.

## Render deployment (account action required)

1. Sign in to [Render Dashboard](https://dashboard.render.com/) and create a **New Blueprint** from `Praveenkumar798/RAGForge` (the root `render.yaml` is supplied).
2. **Review paid plan and persistent disk pricing before approving**. The blueprint uses a Starter Docker web service and a 1 GB persistent disk; Render does not provide persistent disks on free services.
3. Render generates `RAGFORGE_JWT_SECRET` automatically, deploys the Docker container, and checks `/health`. Configure `OPENAI_API_KEY` separately in the service's Environment settings only if you want generated answers.
4. After deployment, confirm the dashboard loads, registration/login work, and a new TXT upload stays private between accounts. Check the service logs for errors and storage permissions.

**Important:** This is a demonstration blueprint, **not a security-audited production service**. Open registration and potentially expensive inference/upload requests require additional safeguards (account approval/invite codes, shared rate limiting, request throttling, resource limits, abuse monitoring). Do not expose sensitive personal documents or advertise it as a secure public multi-tenant service yet. An actual Render deployment has not been created or verified by this repository change.

## Free interactive browser demo (GitHub Pages)

A standalone, zero-cost static demo lives in [docs/index.html](docs/index.html). It supports sample document text, local TXT upload and simple browser-only passage retrieval; it does **not** run the real FastAPI/ChromaDB/LangChain backend and does not generate AI answers. Users' text is not uploaded to a server by this demo.

To publish, open repository **Settings → Pages → Build and deployment → Source → GitHub Actions**. Then the [Publish free RAGForge demo](../../actions/workflows/pages.yml) workflow can deploy the `docs` folder on changes. Once Pages reports success, the URL is `https://praveenkumar798.github.io/RAGForge/`. Do not present that link as live until deployment succeeds. GitHub Pages cannot execute Python server applications.

## Reproducible retrieval baseline

Run `python benchmark_baseline.py` from the repository root to evaluate six labeled synthetic queries using lexical overlap. The script reports precision, recall and MRR. This is not a semantic embedding or LLM accuracy benchmark.

[Interactive browser demo](https://praveenkumar798.github.io/RAGForge/) (deployment confirmed by the project owner; independent browser testing pending).

### Measured synthetic baseline (2026-12-26)

Executed a local Python reproduction of `benchmark_baseline.py` and `retrieval_metrics` from the repository. Six labeled queries, five documents, lexical overlap, maximum three results.

| Metric | Macro average |
|---|---:|
| Precision (returned passages) | 0.833333 |
| Recall | 1.0 |
| Mean reciprocal rank | 1.0 |

Per-query precision: 0.5, 1, 1, 1, 0.5, 1. All six queries had recall and reciprocal rank of 1. This tiny synthetic dataset is not representative of production traffic; no embedding model or LLM was executed. Reproduce with `python benchmark_baseline.py`.
