import io
import os
from contextlib import asynccontextmanager
from threading import RLock
from functools import lru_cache
from fastapi import FastAPI, UploadFile, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel, Field
from pypdf import PdfReader
from .retrieval import chunk_text
from uuid import uuid4

from .auth import router, current_user

@asynccontextmanager
async def lifespan(_app: FastAPI):
    vector_client()
    model()
    yield

app = FastAPI(title="RAGForge", lifespan=lifespan)
app.include_router(router)

lock = RLock()

@lru_cache(maxsize=1)
def vector_client():
    import chromadb
    client = chromadb.PersistentClient(path=os.getenv("RAGFORGE_DATA_DIR", "data/chroma"))
    return client

def collection(uid):
    return vector_client().get_or_create_collection("user_"+uid, metadata={"hnsw:space": "cosine"})

@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    try:
        return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", local_files_only=True)
    except OSError:
        return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=4, ge=1, le=8)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/documents")
def upload(file: UploadFile, uid: str = Depends(current_user)):
    data = file.file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum upload is 5 MB")
    name = (file.filename or "document").replace("\\", "/").split("/")[-1]
    try:
        if name.lower().endswith(".pdf"):
            reader = PdfReader(io.BytesIO(data))
            if len(reader.pages) > 100:
                raise HTTPException(413, "Maximum 100 pages")
            pages = [p.extract_text() or "" for p in reader.pages]
        elif name.lower().endswith(".txt"):
            pages = [data.decode("utf-8")]
        else:
            raise HTTPException(415, "Use PDF or TXT")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Could not read document")
    items = [{"source": name, "page": i+1, "text": c} for i,p in enumerate(pages) for c in chunk_text(p)]
    if not items:
        raise HTTPException(400, "No extractable text")
    if len(items) > 1000:
        raise HTTPException(413, "Too many passages")
    with lock:
        db = collection(uid)
        if db.count() + len(items) > 2000:
            raise HTTPException(409, "Index full; clear the local index before adding more documents")
        embeddings = model().encode([r["text"] for r in items], normalize_embeddings=True)
        db.add(ids=[str(uuid4()) for _ in items],
               embeddings=embeddings.tolist(),
               documents=[r["text"] for r in items],
               metadatas=[{"source": r["source"], "page": r["page"]} for r in items])
    return {"source": name, "chunks": len(items)}

@app.post("/ask")
def ask(body: Question, uid: str = Depends(current_user)):
    with lock:
        db = collection(uid)
        if not db.count():
            raise HTTPException(409, "Upload a document first")
        q = model().encode(body.question, normalize_embeddings=True)
        result = db.query(query_embeddings=[q.tolist()], n_results=min(body.k, db.count()), include=["documents", "metadatas", "distances"])
        hits = [{**meta, "text": doc, "citation": j+1, "score": 1-float(distance)}
                for j,(meta,doc,distance) in enumerate(zip(result["metadatas"][0], result["documents"][0], result["distances"][0]))]
    answer = None
    if os.getenv("OPENAI_API_KEY"):
        from .generation import generate
        try:
            answer = generate(body.question, hits)
        except Exception:
            raise HTTPException(502, "Answer provider unavailable")
    from .evaluation import citation_report
    return {"answer": answer, "mode": "generated" if answer else "retrieval", "sources": hits,
            "evaluation": citation_report(answer, hits) if answer else None}

dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
else:
    @app.get("/", response_class=HTMLResponse)
    def home():
        return "<h1>RAGForge API</h1><p>Start the React frontend on port 5173 or build it for production.</p>"
