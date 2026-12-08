.DEFAULT_GOAL := check

include ../tools.mk

PYTHON ?= python3
CDDL ?= cddl
CDDL_SCHEMA := ../exports/said.cddl
JSON_SCHEMA := ../exports/said.schema.json
CBOR_TEST_SCHEMA := autogen-said-cbor-test.cddl

.PHONY: check schemas generate test verify-cesr inspect-cesr clean

check: schemas generate $(CBOR_TEST_SCHEMA) test
	$(CDDL) $(CDDL_SCHEMA) validate cesr/said-cesr-text.json cesr/said-blake2b-512-text.json json/said-json-alg-digest.json json/said-json-blake2b-512-alg-digest.json urn/said-urn-sha-256.json urn/said-urn-blake2b-512.json
	$(CDDL) $(CBOR_TEST_SCHEMA) validate cbor/said-cbor-alg-digest.cbor
	$(PYTHON) validate-json.py $(JSON_SCHEMA) cesr/said-cesr-text.json cesr/said-blake2b-512-text.json json/said-json-alg-digest.json json/said-json-blake2b-512-alg-digest.json urn/said-urn-sha-256.json urn/said-urn-blake2b-512.json

$(CBOR_TEST_SCHEMA): $(CDDL_SCHEMA) | schemas
	@printf 'said-cbor-example = said-cbor\n' > $@.tmp
	@cat $(CDDL_SCHEMA) >> $@.tmp
	mv $@.tmp $@

schemas:
	$(MAKE) -C ../cddl stream
	$(MAKE) -C ../jsons stream

generate: schemas
	$(CESR_ENV) "$(CESR_PYTHON)" -B generate.py

test: generate
	$(MAKE) verify-cesr

verify-cesr:
	$(CESR_ENV) CDDL="$(CDDL)" "$(CESR_PYTHON)" -B -m unittest -v test_cesr

inspect-cesr:
	$(CESR_ENV) "$(CESR2PRETTY)" cesr/said-cesr.cesr
	$(CESR_ENV) "$(CESR2PRETTY)" cesr/said-blake2b-512.cesr

clean:
	$(RM) cesr/said-cesr.cesr cesr/said-cesr-text.json json/said-json-alg-digest.json
	$(RM) cesr/said-blake2b-512.cesr cesr/said-blake2b-512-text.json
	$(RM) json/said-json-blake2b-512-alg-digest.json
	$(RM) urn/said-urn-sha-256.urn urn/said-urn-sha-256.json
	$(RM) urn/said-urn-blake2b-512.urn urn/said-urn-blake2b-512.json
	$(RM) cbor/said-cbor-alg-digest.diag cbor/said-cbor-alg-digest.cbor cbor/said-cbor-alg-digest.pretty
	$(RM) $(CBOR_TEST_SCHEMA) $(CBOR_TEST_SCHEMA).tmp
