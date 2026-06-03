"""FastAPI server exposing /query, /ingest, /health.

Run with:
    uvicorn graphmem.server:app --host 127.0.0.1 --port 9622
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from lightrag import QueryParam

from .config import load_config
from .lightrag_factory import build_lightrag

log = logging.getLogger("graphmem")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

cfg = load_config()
rag = None  # set in lifespan
_ingest_lock = asyncio.Lock()  # LightRAG ingest is not concurrency-safe at this layer


VALID_MODES = {"naive", "local", "global", "hybrid", "mix"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global rag
    log.info("Booting LightRAG (working_dir=%s workspace=%s)", cfg.working_dir, cfg.workspace)
    log.info("LLM=%s embed=%s host=%s", cfg.llm_model, cfg.embed_model, cfg.ollama_host)
    rag = await build_lightrag(cfg)
    log.info("Ready on %s:%s", cfg.server_host, cfg.server_port)
    yield
    log.info("Shutting down")


app = FastAPI(title="graphmem", version="0.1.0", lifespan=lifespan)


class QueryReq(BaseModel):
    query: str = Field(..., min_length=1)
    mode: str = "mix"
    top_k: int = 60
    chunk_top_k: int = 20


class QueryResp(BaseModel):
    answer: str
    mode: str


class IngestReq(BaseModel):
    text: str = Field(..., min_length=1)
    file_path: Optional[str] = None
    doc_id: Optional[str] = None


class IngestResp(BaseModel):
    ok: bool
    chars: int
    doc_id: Optional[str] = None


class HealthResp(BaseModel):
    ok: bool
    workspace: str
    working_dir: str
    llm_model: str
    embed_model: str


@app.get("/health", response_model=HealthResp)
async def health() -> HealthResp:
    return HealthResp(
        ok=rag is not None,
        workspace=cfg.workspace,
        working_dir=cfg.working_dir,
        llm_model=cfg.llm_model,
        embed_model=cfg.embed_model,
    )


@app.post("/query", response_model=QueryResp)
async def query(req: QueryReq) -> QueryResp:
    if rag is None:
        raise HTTPException(503, "LightRAG not initialized")
    if req.mode not in VALID_MODES:
        raise HTTPException(400, f"mode must be one of {sorted(VALID_MODES)}")
    param = QueryParam(mode=req.mode, top_k=req.top_k, chunk_top_k=req.chunk_top_k)
    try:
        answer = await rag.aquery(req.query, param=param)
    except Exception as e:
        log.exception("query failed")
        raise HTTPException(500, f"query failed: {e}")
    return QueryResp(answer=answer or "", mode=req.mode)


@app.post("/ingest", response_model=IngestResp)
async def ingest(req: IngestReq) -> IngestResp:
    if rag is None:
        raise HTTPException(503, "LightRAG not initialized")
    kwargs = {}
    if req.doc_id:
        kwargs["ids"] = [req.doc_id]
    if req.file_path:
        kwargs["file_paths"] = [req.file_path]
    async with _ingest_lock:
        try:
            await rag.ainsert(req.text, **kwargs)
        except Exception as e:
            log.exception("ingest failed")
            raise HTTPException(500, f"ingest failed: {e}")
    return IngestResp(ok=True, chars=len(req.text), doc_id=req.doc_id)


def main() -> None:
    """Console entry point: `python -m graphmem.server`."""
    import uvicorn
    uvicorn.run(
        "graphmem.server:app",
        host=cfg.server_host,
        port=cfg.server_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
