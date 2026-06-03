"""Build a configured LightRAG instance with Ollama LLM + embeddings.

Defaults to local-only: NetworkX graph, NanoVectorDB vectors, JSON KV — all
file-backed under WORKING_DIR.

Import path for Ollama helpers has shifted across LightRAG versions; we try
the canonical paths in order and surface a clear error if none work.
"""

from __future__ import annotations

import os
from pathlib import Path

from lightrag import LightRAG
from lightrag.utils import EmbeddingFunc

from .config import Config


def _ollama_helpers():
    # Try paths in order of recency.
    last_err = None
    for mod_path in ("lightrag.llm.ollama", "lightrag.llm"):
        try:
            mod = __import__(mod_path, fromlist=["ollama_model_complete", "ollama_embed"])
            return mod.ollama_model_complete, mod.ollama_embed
        except (ImportError, AttributeError) as e:
            last_err = e
    raise ImportError(
        "Could not import ollama_model_complete / ollama_embed from "
        "lightrag.llm.ollama or lightrag.llm. Check your lightrag-hku version."
    ) from last_err


async def build_lightrag(cfg: Config) -> LightRAG:
    """Instantiate and initialize a LightRAG. Caller awaits this once at startup."""
    Path(cfg.working_dir).mkdir(parents=True, exist_ok=True)

    ollama_model_complete, ollama_embed = _ollama_helpers()

    async def _embed(texts):
        return await ollama_embed(
            texts,
            embed_model=cfg.embed_model,
            host=cfg.ollama_host,
        )

    rag = LightRAG(
        working_dir=cfg.working_dir,
        workspace=cfg.workspace,
        llm_model_func=ollama_model_complete,
        llm_model_name=cfg.llm_model,
        llm_model_kwargs={
            "host": cfg.ollama_host,
            "options": {"num_ctx": cfg.llm_ctx},
        },
        embedding_func=EmbeddingFunc(
            embedding_dim=cfg.embed_dim,
            max_token_size=cfg.embed_max_tokens,
            func=_embed,
        ),
    )

    # Required since LightRAG v1.2+.
    await rag.initialize_storages()

    # Older versions also need this; newer ones are no-ops or auto-call it.
    try:
        from lightrag.kg.shared_storage import initialize_pipeline_status
        await initialize_pipeline_status()
    except (ImportError, AttributeError):
        pass

    return rag
