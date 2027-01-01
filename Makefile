# Runs, tests and builds the game in topdown/. Type "make" for the list of commands.

# pygame 2.6.1 has no package for Python 3.14, so uv, if there is one, gets a version that fits.
PYTHON_VERSION := 3.12
PYTHON := .venv/bin/python
READY := .venv/made

.DEFAULT_GOAL := help
.PHONY: help setup run test build

help: ## Show this list
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 12

setup: $(READY) ## Download what the game needs, into .venv

run: $(READY) ## Play the game
	$(PYTHON) main.py

test: $(READY) ## Run all tests, without a window
	SDL_VIDEODRIVER=dummy $(PYTHON) -m pytest -q tests/test_topdown.py

build: $(READY) ## Build dist/Wildern for this system (Wildern.exe is built by GitHub)
	$(PYTHON) build.py

$(READY): requirements.txt requirements-dev.txt
ifneq ($(shell command -v uv),)
	uv venv --quiet --clear --python $(PYTHON_VERSION) .venv
	uv pip install --quiet --python $(PYTHON) -r requirements-dev.txt
else
	python3 -m venv .venv
	$(PYTHON) -m pip install --quiet -r requirements-dev.txt
endif
	@touch $@
