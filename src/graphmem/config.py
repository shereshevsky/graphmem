"""Environment-driven config. Loaded once at server startup."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _expand(p: str) -> str:
    return str(Path(os.path.expandvars(os.path.expanduser(p))).resolve())


@dataclass(frozen=True)
class Config:
    working_dir: str
    workspace: str
    ollama_host: str
    llm_model: str
    llm_ctx: int
    embed_model: str
    embed_dim: int
    embed_max_tokens: int
    server_host: str
    server_port: int


def load_config() -> Config:
    return Config(
        working_dir=_expand(os.getenv("WORKING_DIR", "~/.graphmem")),
        workspace=os.getenv("WORKSPACE", "default"),
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5:32b-instruct-q4_K_M"),
        llm_ctx=int(os.getenv("LLM_CTX", "32768")),
        embed_model=os.getenv("EMBED_MODEL", "bge-m3"),
        embed_dim=int(os.getenv("EMBED_DIM", "1024")),
        embed_max_tokens=int(os.getenv("EMBED_MAX_TOKENS", "8192")),
        server_host=os.getenv("SERVER_HOST", "127.0.0.1"),
        server_port=int(os.getenv("SERVER_PORT", "9622")),
    )
