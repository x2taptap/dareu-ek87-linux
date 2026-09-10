.PHONY: all test test-unit test-smoke lint compile install uninstall clean build

all: test

test: lint test-unit test-smoke

test-unit:
	python3 -m unittest discover -s tests -t . -v

test-smoke:
	python3 tests/selftest.py

lint: compile
	python3 -m compileall -q ek87 tests bin/dareu-ek87

compile:
	python3 -m py_compile ek87/*.py tests/*.py bin/dareu-ek87

install:
	sudo ./install.sh

uninstall:
	sudo ./install.sh --uninstall

build:
	python3 -m build

clean:
	rm -rf build dist .ruff_cache .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find . -name '*.py[co]' -delete
