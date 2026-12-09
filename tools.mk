SAID_TOOLS_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
SCHEMA_TOOLS_COMMIT := 9e363531f94d493236a4e95987a2df940b332869
SCHEMA_TOOLS_VENV := $(SAID_TOOLS_ROOT)/.tools/schema-tools
CESR_PYTHON := $(SCHEMA_TOOLS_VENV)/bin/python
DIAG2CBOR := $(SCHEMA_TOOLS_VENV)/bin/diag2cbor
JSON2CESR := $(SCHEMA_TOOLS_VENV)/bin/json2cesr
CESR2PRETTY := $(SCHEMA_TOOLS_VENV)/bin/cesr2pretty
UV ?= uv

ifeq ($(shell uname -s),Darwin)
SODIUM_LIB := $(shell brew --prefix libsodium 2>/dev/null)/lib
ifneq (,$(wildcard $(SODIUM_LIB)/libsodium.dylib))
CESR_ENV := DYLD_LIBRARY_PATH="$(SODIUM_LIB)$(if $(DYLD_LIBRARY_PATH),:$(DYLD_LIBRARY_PATH))"
endif
endif

.PHONY: tools
tools:
	@command -v cddl >/dev/null 2>&1 || \
		{ echo "Error: install the Ruby cddl executable before running make tools." >&2; exit 1; }
	@command -v diag2cbor.rb >/dev/null 2>&1 && command -v cbor2pretty.rb >/dev/null 2>&1 || \
		{ echo "Error: install the Ruby cbor-diag executables before running make tools." >&2; exit 1; }
	@if [ -L "$(SAID_TOOLS_ROOT)/.tools" ] || [ -L "$(SCHEMA_TOOLS_VENV)" ]; then \
		echo "Error: tools directory or environment is a symlink; not modifying it." >&2; exit 1; \
	fi
	@if [ -e "$(SCHEMA_TOOLS_VENV)" ] && [ ! -f "$(SCHEMA_TOOLS_VENV)/.ietf-said-tools" ]; then \
		echo "Error: $(SCHEMA_TOOLS_VENV) is not an ietf-said tools environment." >&2; exit 1; \
	fi
	@if [ ! -e "$(SCHEMA_TOOLS_VENV)" ]; then \
		mkdir -p "$(SAID_TOOLS_ROOT)/.tools"; \
		$(UV) venv --python 3.14 "$(SCHEMA_TOOLS_VENV)" || exit $$?; \
		touch "$(SCHEMA_TOOLS_VENV)/.ietf-said-tools"; \
	fi
	@"$(CESR_PYTHON)" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 14))' || \
		{ echo "Error: CESR tools require Python 3.14." >&2; exit 1; }
	$(UV) pip install --python "$(CESR_PYTHON)" "schema-tools[cesr] @ git+https://github.com/nedmsmith/schema-tools.git@$(SCHEMA_TOOLS_COMMIT)"
	@$(CESR_ENV) "$(CESR_PYTHON)" -c 'from keri.core.coring import Matter' || \
		{ echo "Error: Unable to import keripy; ensure libsodium is discoverable." >&2; exit 1; }
	@test -x "$(DIAG2CBOR)" && test -x "$(JSON2CESR)" && test -x "$(CESR2PRETTY)" || \
		{ echo "Error: schema-tools command entry points are missing." >&2; exit 1; }
	@echo "Schema tools installed in $(SCHEMA_TOOLS_VENV)/bin."
