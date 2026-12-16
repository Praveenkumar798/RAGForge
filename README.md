# RAGForge

A Python/FastAPI document intelligence portfolio project. Upload PDF or TXT documents, retrieve relevant passages using local sentence embeddings, and optionally generate grounded answers with OpenAI.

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
Single-user local prototype. The index persists locally in `data/chroma` (override with `RAGFORGE_DATA_DIR`). Stop the server before deleting this directory to reset the index. Documents indexed by the old in-memory version must be uploaded again. For Docker persistence, mount a volume at `/app/data`. Do not expose publicly without authentication, tenant isolation and stronger upload controls. Retrieved documents are untrusted; citations are evidence references, not a guarantee of answer correctness.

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
