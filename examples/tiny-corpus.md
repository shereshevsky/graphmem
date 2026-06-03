# Project Graphmem — Internal Notes

Graphmem is a small Python service that wraps LightRAG and exposes a local HTTP API for graph-based memory. It runs on port 9622 by default. The service is designed to be hosted on a developer's own machine and accessed only over localhost.

## Architecture

Graphmem uses NetworkX as the default graph backend, NanoVectorDB for vector embeddings, and a JSON file as the key-value cache. All three persist to disk under the WORKING_DIR directory, which defaults to ~/.graphmem. The service talks to Ollama on http://localhost:11434 for both the LLM and the embedding model.

## Default models

The recommended LLM is qwen2.5:32b-instruct-q4_K_M. This recommendation comes directly from the LightRAG project, which advises models with at least 32 billion parameters for high-quality entity extraction. The embedding model is bge-m3, which is from BAAI and produces 1024-dimensional vectors with an 8192-token context.

## Integration with pi

Graphmem is designed to plug into pi.dev — Mario Zechner's minimal terminal coding agent — via a Skill called "notes". The integration uses a small shell CLI plus a SKILL.md description. This approach costs only about 150 tokens of prompt context, which is much less than a typical MCP server.

## Trade-offs

The biggest known limitation is that LightRAG's entity merging is exact-key only. The same person referenced under different names — for example "Donald J. Trump" and "Donald Trump" — will create duplicate nodes in the graph. Periodic manual cleanup is therefore required for long-running graphs.
