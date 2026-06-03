.PHONY: install models serve test clean cli-link install-pi-skill check

PI_SKILL_DIR := $(HOME)/.pi/agent/skills/notes
BIN_DIR := $(HOME)/.local/bin

install:
	./scripts/setup.sh

models:
	ollama pull bge-m3
	ollama pull qwen2.5:32b-instruct-q4_K_M

serve:
	. .venv/bin/activate && \
	uvicorn graphmem.server:app \
	  --host $${SERVER_HOST:-127.0.0.1} \
	  --port $${SERVER_PORT:-9622}

test:
	./scripts/smoke-test.sh

check:
	. .venv/bin/activate && python -c "import graphmem; import graphmem.server; import graphmem.lightrag_factory; print('imports ok')"
	bash -n cli/notes
	bash -n scripts/setup.sh
	bash -n scripts/smoke-test.sh

cli-link:
	@mkdir -p $(BIN_DIR)
	@chmod +x cli/notes
	@ln -sf $(CURDIR)/cli/notes $(BIN_DIR)/notes
	@echo "Linked: $(BIN_DIR)/notes -> $(CURDIR)/cli/notes"
	@case ":$$PATH:" in *":$(BIN_DIR):"*) ;; \
	  *) echo "WARN: $(BIN_DIR) is not on PATH. Add it to your shell rc." ;; esac

install-pi-skill: cli-link
	@mkdir -p $(PI_SKILL_DIR)
	@cp pi-integration/SKILL.md $(PI_SKILL_DIR)/SKILL.md
	@echo "Installed: $(PI_SKILL_DIR)/SKILL.md"
	@echo ""
	@echo "Next: drop pi-integration/AGENTS.md.example into your project as AGENTS.md"
	@echo "      (or merge it with an existing AGENTS.md)."

clean:
	rm -rf data/ .venv/ src/*.egg-info/ build/ dist/
	find . -type d -name __pycache__ -exec rm -rf {} +
