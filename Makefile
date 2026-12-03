PYTHON := .venv/bin/python
PIP := .venv/bin/python -m pip

.PHONY: setup run test compare clean docker-build docker-run
setup:
	@PYTHON_BIN=$$(command -v python3.14 || command -v python3 || true); \
	if [ -z "$$PYTHON_BIN" ]; then echo "No se encontró Python 3. Instale Python 3.14.10."; exit 1; fi; \
	"$$PYTHON_BIN" -m venv .venv || { echo "Instale el módulo venv de Python para su distribución."; exit 1; }; \
	.venv/bin/python -c "import sys; assert sys.version_info[:3] == (3, 14, 10), f'Se requiere Python 3.14.10, pero se encontró {sys.version.split()[0]}'"
	$(PIP) install --upgrade pip==26.2.2
	$(PIP) install -r requirements.txt
	$(PIP) check

run:
	$(PYTHON) run_all.py

test:
	$(PYTHON) -m pytest -q

compare:
	$(PYTHON) run_all.py --run-id reproducible-1 --output /tmp/sipcop-results
	$(PYTHON) run_all.py --run-id reproducible-2 --output /tmp/sipcop-results
	$(PYTHON) tests/compare_runs.py /tmp/sipcop-results/reproducible-1 /tmp/sipcop-results/reproducible-2

docker-build:
	docker build -t sipcop-experimentacion .

docker-run:
	docker run --rm -v "$(PWD)/data:/app/data" -v "$(PWD)/results:/app/results" sipcop-experimentacion

clean:
	rm -rf results __pycache__ src/__pycache__ tests/__pycache__ .pytest_cache
