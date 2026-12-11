.PHONY: install run test eval loadtest admin

install:
	pip install -e ".[dev]"

run:
	uvicorn bi_nl2sql.main:app --reload --port 8000

test:
	pytest -q

eval:
	python scripts/run_eval.py

loadtest:
	python scripts/load_test.py --concurrency 50 --requests 500

admin:
	cd admin-console && npm install && npm run dev
