.PHONY: start dev lint test

start:
	uv run

dev:
	uv run --dev

test:
	pytest -q
