# SAID examples

The examples are partitioned by wire-format output. Three wire formats are
covered: [CBOR](cbor/), [CESR](cesr/), and [JSON](json/). Each wire-format
subfolder contains its examples. They generate representations of digest-based
SAID values from the synthetic cleartext in [common/preimage.data](common/preimage.data).
These examples test digest representations, not the self-referential SAID
derivation procedure. The [URN examples](urn/) show CESR SAIDs in the
`urn:said:` namespace; URN is an identifier form, not a fourth wire format.

Temporary schema intermediates are written as `autogen-*` files in this
directory and ignored by Git. Published schema exports remain in `exports/`;
the example files remain in their respective format directories.

## JSON algorithm/digest examples

[SHA-256](json/said-json-alg-digest.json) and
[BLAKE2b-512](json/said-json-blake2b-512-alg-digest.json) are JSON objects
containing an algorithm name and the digest as ordinary unpadded base64url.
Neither object embeds a CESR derivation code. The generator passes each object
to `json2cesr --said-json`, which selects the corresponding CESR code and
encodes the digest as a CESR primitive.

The schemas require canonical, nonempty, unpadded base64url in `hash-value`,
but do not constrain the digest length based on the algorithm name. CESR text
can also be valid base64url, so this syntax check alone cannot determine
whether the decoded bytes are the intended digest.

The separate `*-text.json` files in [cesr/](cesr/) are JSON string instances
containing the resulting CESR values, used to exercise the standalone
`said-cesr` rule. They are not the algorithm/digest inputs to `json2cesr` or
the `said-json` representation.

The `said-cesr` schema also accepts BLAKE3-256 (`E`) and BLAKE3-512 (`0D`)
primitives. Tests exercise both encodings with fixed digest vectors.
BLAKE3 is not currently listed in the Named Information hash registry; the draft
requests its registration and numeric IDs for both BLAKE3 and existing BLAKE2
entries. CESR support does not itself assign Named Information identifiers.

## Setup and checks

Install `uv`, Python 3.14, `libsodium`, and the Ruby `cddl` and `cbor-diag`
executables first, then run `make tools` from the repository root. This installs
`schema-tools[cesr]` from commit
`9e363531f94d493236a4e95987a2df940b332869` (release `v0.1.0a2`) into the dedicated
`.tools/schema-tools` environment; it does not install into an activated venv.
An existing environment without the repository's marker, or with an
incompatible Python version, is not modified.
The commit is pinned, but its transitive dependencies are not locked here.
On macOS, `brew install libsodium` provides the library; the Makefiles use
its Homebrew path when available. Elsewhere, ensure libsodium is discoverable.
Install the Ruby tools separately, for example with
`gem install cddl -v 0.12.14` and `gem install cbor-diag -v 0.9.7`.

The examples also require OpenSSL, the `cddl` command, `diag2cbor.rb`,
`cbor2pretty.rb`, and `jsonschema` for the Python selected by `PYTHON`
(default `python3`).

Run `make -C examples check` to generate the artifacts, test both CESR digests,
and validate the JSON and CBOR examples. `validate-json.py` checks the JSON
instances against JSON Schema; the example tests check cross-format consistency
and digest/preimage relationships. `make -C examples verify-cesr` checks
the existing files without regenerating them: it runs `cesr2pretty` on each
wire file, compares the results of `json2cesr --said-json --schema ... --rule
said-cesr` to the wire values, and checks their digests and representations
against fixed vectors.
Run `make -C examples inspect-cesr` to show the inspection output. The isolated
environment provides `diag2cbor`, `json2cesr`, and `cesr2pretty` in `.tools/schema-tools/bin`;
when calling them directly on macOS, set `DYLD_LIBRARY_PATH` to the libsodium
library directory if needed.

The generator writes each JSON algorithm/digest object, then invokes `json2cesr`
in `--said-json` mode with the local CDDL export and the `said-cesr` rule.
For example, from the repository root after `make tools` and
`make -C examples schemas`:

```sh
.tools/schema-tools/bin/json2cesr examples/json/said-json-alg-digest.json \
  --said-json --schema exports/said.cddl --rule said-cesr --output output.cesr
```

The command emits a CESR primitive without a newline. The generator adds one
newline to the checked-in `.cesr` files as a file convention; that newline is
not part of the CESR primitive.

The converter checks that its output is a single CESR primitive and validates
its encoded text as a JSON string against CDDL; this is not native CESR CDDL
validation. The `said-cesr` text rule alone can accept invalid padding and does
not prove the digest matches its preimage. Fixed-vector tests check those
properties separately. `cesr2pretty` is an inspector, not a CDDL validator.
Both tools use keripy and are not independent CESR implementations.

## URN examples

[said-urn-sha-256.urn](urn/said-urn-sha-256.urn) and
[said-urn-blake2b-512.urn](urn/said-urn-blake2b-512.urn) prefix the SHA-256 and
BLAKE2b-512 CESR values with `urn:said:`. Their `.json` companions are
JSON string instances used for schema validation.

## CBOR representation examples

The `.diag` fixtures use slash-delimited diagnostic annotations, following the
CoRIM examples.

### Algorithm/digest tuple

[said-cbor-alg-digest.diag](cbor/said-cbor-alg-digest.diag) is diagnostic
notation for a two-element array:

- `1` is the IANA Named Information Hash Algorithm identifier for SHA-256.
- The byte string is the raw 32-byte SHA-256 digest of
  [common/preimage.data](common/preimage.data).

It tests the `said-alg-digest` rule in `said-cbor`. There is no
BLAKE2b-512 CBOR tuple example yet because its numeric IANA ID is not assigned.
The draft also includes a self-referential CBOR object example with an embedded
algorithm/digest tuple.

The generator uses `diag2cbor` from the pinned tools environment to convert the
diagnostic notation and validate the resulting single CBOR item against the
exported CDDL `said-alg-digest` rule before writing the binary file:

```sh
.tools/schema-tools/bin/diag2cbor examples/cbor/said-cbor-alg-digest.diag \
  --schema exports/said.cddl --rule said-alg-digest -o output.cbor
```

This checks the structure, not the digest against its preimage; the example
tests perform that check separately.
Each CBOR output also gets a `.pretty` companion from `cbor2pretty.rb` for
inspection.
