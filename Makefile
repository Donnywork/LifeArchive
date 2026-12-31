# Keep the public commands identical across platforms.
ifeq ($(OS),Windows_NT)
# Match start.cmd on machines that only have the Windows Python launcher.
PYTHON ?= $(if $(shell where.exe /Q py && echo yes),py -3,python)
else
PYTHON ?= python3
endif

# Collect command-line names before assigning internal variables. The loop
# hides its own variable, so check that name before entering the loop.
override options := $(if $(filter command,$(origin name)),name) \
    $(foreach name,$(.VARIABLES),$(if $(filter command,$(origin $(name))),$(name)))

override COMMANDS := dev start notes offline sync setup new export export-encrypted import pack app demo pages fmt lint check
.PHONY: $(COMMANDS)

# Catch a stray filename before Make runs an earlier target on the whole project.
override extra := $(filter-out $(COMMANDS),$(MAKECMDGOALS))
ifneq ($(extra),)
$(error Unknown command: $(extra))
endif

# Fail before a misspelled option can make a command run on a wider scope.
override allowed :=
start dev notes offline demo: override allowed := PORT
new: override allowed := ENTRY
import fmt lint: override allowed := FILE
pages: override allowed := BASE_URL
override unknown = $(filter-out PYTHON HUGO $(allowed),$(options))

# A path must be explicit. Preserve literal dollar signs instead of expanding
# them as Make variables, which could select a different file or directory.
ifeq ($(origin FILE),command line)
override FILE := $(value FILE)
export FILE
else
unexport FILE
endif

$(COMMANDS):
	$(if $(unknown),$(error Unknown option for 'make $@': $(unknown)))
	@$(PYTHON) life.py $@
