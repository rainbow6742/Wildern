# Runs the top-down Godot remake in godot/. Type "make" for the list of commands.
#
# Godot is expected in ~/tools/godot-4.8; to use another copy: make run GODOT=/path/to/godot

GODOT_DIR ?= $(HOME)/tools/godot-4.8
GODOT_LINUX := $(GODOT_DIR)/Godot_v4.8-stable_linux.x86_64
SOURCES := godot/project.godot $(wildcard godot/assets/*.png godot/scripts/*.gd godot/scenes/*.tscn)
IMPORTED := godot/.godot/make-imported

# In WSL the Windows version runs better: it uses the graphics card.
ifneq ($(shell command -v wslpath),)
GODOT ?= $(GODOT_DIR)/Godot_v4.8-stable_win64.exe
else
GODOT ?= $(GODOT_LINUX)
endif
# Automated runs need no window, so they use the Linux version unless GODOT is given.
ifeq ($(origin GODOT),file)
GODOT_HEADLESS ?= $(GODOT_LINUX)
else
GODOT_HEADLESS ?= $(GODOT)
endif

# A Windows program needs a Windows path.
project = $(if $(filter %.exe,$(1)),$(shell wslpath -w godot),godot)

.DEFAULT_GOAL := help
.PHONY: help run edit test test-maps test-play

help: ## Show this list
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 12

run: $(IMPORTED) ## Play the game
	"$(GODOT)" --path '$(call project,$(GODOT))'

edit: ## Open the project in the Godot editor
	"$(GODOT)" -e --path '$(call project,$(GODOT))'

test: test-maps test-play ## Run all tests (make -j test runs them side by side)

test-maps test-play: test-%: $(IMPORTED)
	"$(GODOT_HEADLESS)" --headless --path '$(call project,$(GODOT_HEADLESS))' \
		--script res://tests/run_tests.gd -- $*

# Godot has to process new art and scripts once before the game can use them.
$(IMPORTED): $(SOURCES)
	"$(GODOT_HEADLESS)" --headless --path '$(call project,$(GODOT_HEADLESS))' --import
	@touch $@
