# notes — local knowledge-graph memory

Long-term memory backed by a local LightRAG knowledge graph. Survives sessions, machine reboots, and pi upgrades. Everything is on-disk under `~/.graphmem/` (or whatever `WORKING_DIR` you configured).

## Tools

- `notes query [-m <mode>] [-k <top_k>] "<question>"` — search the graph and return an answer with context.
  - Modes: **`mix`** (default; graph + vector; recommended), `hybrid` (graph only), `local` (entity-focused detail), `global` (theme-focused synthesis), `naive` (plain vector, no graph).
  - `top_k` defaults to 60.
- `notes ingest <file>` — add a file to long-term memory. Source path is recorded for citation.
- `notes ingest -` — ingest text from stdin.
- `notes ingest --id <doc_id> <file>` — ingest with an explicit deterministic id (useful for re-ingest / dedup).
- `notes health` — check the memory server is up.

## When to call

- **Recall first.** Before answering questions about prior decisions, project history, or persistent context, run `notes query "<the question, rephrased clearly>"`.
- **Record after.** After completing a non-trivial task (a design call, a debugging conclusion, a refactor), pipe a 2–6 sentence summary into `notes ingest -` so future sessions can recall it.
- **Default to `mix` mode.** Only switch to `-m local` for specific entity lookup or `-m global` for high-level theme synthesis. `naive` is rarely the right choice.

## Failure modes

- If `notes health` returns an error or `{"ok": false}`, the memory server is down. Start it from the graphmem project: `make serve`.
- An empty answer means the corpus does not contain relevant information. Say so before fabricating; offer to ingest the source if the user has it.
- Ingestion of a large file can take minutes (LightRAG runs LLM extraction over chunks). Don't time out on the first call.

## Cost discipline

Each `notes query` costs one LLM-call worth of context retrieval. Each `notes ingest` costs an extraction pass over the input — *expensive*. Don't ingest the same content twice in one session; check `notes query` first.
