PYTHON ?= python3

.PHONY: gate validate test

gate: validate test

validate:
	$(PYTHON) scripts/validate_schemas.py

test:
	$(PYTHON) -m unittest discover -s tests -p "test_*.py" -v
