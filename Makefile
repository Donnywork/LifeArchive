# Application commands also work without Make via python3 life.py <command>.
PYTHON ?= python3
export PORT FILE ENTRY
COMMANDS := dev notes blog offline sync setup new export import pack app demo pages
.PHONY: $(COMMANDS) test

$(COMMANDS):
	@$(PYTHON) life.py $@

test:
	@$(PYTHON) -m unittest discover -s tests
