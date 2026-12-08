.PHONY: run ingest test

run: ingest

ingest:
	python pipeline/ingest.py

test:
	pytest -q
