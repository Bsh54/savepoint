.PHONY: install test proxy dashboard lint

install:
	uv venv -q .venv
	. .venv/bin/activate && uv pip install -e ".[dev]"

test:
	. .venv/bin/activate && pytest -q

proxy:
	. .venv/bin/activate && savepoint proxy

dashboard:
	. .venv/bin/activate && savepoint dashboard
