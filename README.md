# graphmem

Local graph memory for [pi.dev](https://pi.dev) — a tiny Python service that wraps [LightRAG](https://github.com/HKUDS/LightRAG) and exposes a `notes` CLI your agent can call.

The architecture and reasoning behind this stack are in the companion essay (`agent-memory-is-a-recompute-problem.md`) and the full research report (`LightRAG-Graph-Memory-for-pi-dev.md`).

## What this is

A minimum-viable wiring of:

- **LightRAG** (entity-relation graph, dual-level retrieval, incremental updates) running embedded in a small FastAPI service.
- **Ollama** (local LLM + embeddings) — Qwen 2.5 + bge-m3 by default.
- **A `notes` shell CLI** the agent invokes via `bash`.
- **A pi Skill** (`SKILL.md`) that tells pi when and how to call the CLI.

Total moving parts: one Python process, one Ollama process, two small files dropped into your pi config.

```
┌─ pi (Node) ────────────────────────────┐
│  AGENTS.md → "call notes before X"     │
│  Skill: SKILL.md (~150 tokens)         │
│  bash → notes query / ingest           │
└──────────────┬─────────────────────────┘
               │ HTTP localhost:9622
┌──────────────┴─────────────────────────┐
│  graphmem (FastAPI)                    │
│   ├─ /query   (mix|hybrid|local|...)   │
│   ├─ /ingest  (text|file)              │
│   └─ /health                           │
│  LightRAG (NetworkX + NanoVectorDB)    │
└──────────────┬─────────────────────────┘
               │ HTTP localhost:11434
┌──────────────┴─────────────────────────┐
│  Ollama: qwen2.5:32b-instruct + bge-m3 │
└────────────────────────────────────────┘
```

## Quickstart

Prereqs: macOS or Linux, Python 3.10+, [Ollama](https://ollama.com/download), `jq`, `curl`.

```bash
# 1. Set up venv + install graphmem + pull bge-m3
make install

# 2. Pull the LLM (this is a big download — ~20 GB)
ollama pull qwen2.5:32b-instruct-q4_K_M
# Or, for a first-run smoke test on smaller hardware:
ollama pull qwen2.5:7b-instruct      # then edit LLM_MODEL in .env

# 3. Start the server
make serve

# 4. In another shell, run the smoke test (ingests examples/tiny-corpus.md
#    on the smaller model so it finishes in minutes, not hours)
make test

# 5. Install the pi Skill and link the CLI
make install-pi-skill
```

After step 5 you have:

- `~/.local/bin/notes` (the CLI)
- `~/.pi/agent/skills/notes/SKILL.md` (tells pi what `notes` is and when to call it)

Drop `pi-integration/AGENTS.md.example` into a project as `AGENTS.md` to add project-level guidance.

## Smoke test as a 60-second sanity check

`make test` will:

1. Start the server on port 9623 (separate from your normal :9622) with `WORKSPACE=smoketest_$$`.
2. Ingest `examples/tiny-corpus.md` (~250 words about graphmem itself).
3. Query `"What does the project graphmem do, and on what port does it run?"`.
4. Verify the answer is non-empty and mentions `graphmem` / a `962x` port.
5. Tear down.

The smoke test deliberately uses a 7B model so it finishes quickly. **Extraction quality on 7B is poor** (this is a known LightRAG limitation — Issue #30). The smoke test only verifies plumbing.

## Configuration

All config is environment variables (loaded from `.env`). See `.env.example` for the full list. The defaults are tuned for a single-user developer machine:

| Var | Default | Notes |
|---|---|---|
| `WORKING_DIR` | `~/.graphmem` | Don't put inside iCloud/Dropbox — concurrent writes corrupt NetworkX. |
| `WORKSPACE` | `default` | Use per-project workspaces to isolate graphs. |
| `LLM_MODEL` | `qwen2.5:32b-instruct-q4_K_M` | ≥32B strongly recommended for extraction quality. |
| `EMBED_MODEL` | `bge-m3` | Changing this requires clearing `WORKING_DIR`. |
| `SERVER_PORT` | `9622` | Bound to `127.0.0.1`. Do not expose publicly. |

## Day-to-day usage

```bash
# Query (default mode = mix)
notes query "What did I decide about caching?"
notes query -m local "What does the `auth_handler` function do?"
notes query -m global "How have we been handling rate limits?"

# Ingest a file
notes ingest ~/projects/myproj/decisions.md

# Ingest a quick summary from stdin
echo "Decided to switch from Redis to LightRAG cache 2026-06-03 — see ADR-0042." | notes ingest -

# Health
notes health
```

## Caveats — read these before you commit

- **Entity dedup is exact-key only.** "Donald J. Trump" and "Donald Trump" become two nodes. Long-running graphs accumulate alias duplicates. There's no shipped fix yet (LightRAG Issues #1323, #1631, #2528).
- **Ingest is slow.** LightRAG runs LLM extraction over each chunk. Plan for ~minutes per page of text with a 7B model; ~tens of seconds with a 32B on a fast GPU.
- **Ingested content is a prompt-injection vector.** Anything in the graph is read by the LLM at query time. Don't ingest untrusted text without thinking it through.
- **Hard delete is not solved.** `notes` does not yet expose delete. Manual cleanup is `rm -rf ~/.graphmem/<workspace>` and re-ingest.
- **Embedding model change = reindex.** Vectors live in the embedding space they were created in. Don't switch `EMBED_MODEL` casually.
- **No auto write-back.** This MVP requires the agent to call `notes ingest` explicitly. That's a deliberate choice — auto-ingest is the surface where prompt injection becomes persistent.

## What's NOT in this MVP (intentionally)

- No MCP server. The Zechner-style Skill + CLI approach is more context-efficient.
- No auto-ingest watcher. Add that in v0.2 if you want it.
- No multi-user / per-user isolation. Single-machine, single-user.
- No graph viewer. Use LightRAG's built-in WebUI if you need one.
- No semantic dedup, no forgetting policy, no hard delete cascade. Open problems (see the essay).
- No tests for retrieval quality. Smoke test is plumbing-only.

## Layout

```
graphmem-prototype/
├── README.md                  ← you are here
├── Makefile                   ← install / serve / test / install-pi-skill
├── pyproject.toml
├── .env.example
├── src/graphmem/
│   ├── config.py              ← env loading
│   ├── lightrag_factory.py    ← build LightRAG with Ollama + NetworkX
│   └── server.py              ← FastAPI: /query /ingest /health
├── cli/
│   └── notes                  ← bash CLI (curls the server)
├── pi-integration/
│   ├── SKILL.md               ← drop into ~/.pi/agent/skills/notes/
│   └── AGENTS.md.example      ← drop into a project as AGENTS.md
├── scripts/
│   ├── setup.sh
│   └── smoke-test.sh
└── examples/
    └── tiny-corpus.md         ← smoke-test ingestion fixture
```

## License

MIT — same as LightRAG.
