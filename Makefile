# One command: `make` (same as `uv run ttpredict all`).
.PHONY: all model test

all:
	uv run ttpredict all

model:
	uv run ttpredict model

test:
	uv run pytest -q
