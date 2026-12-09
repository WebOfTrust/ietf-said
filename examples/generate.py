import base64
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).parent
PREIMAGE = ROOT / "common" / "preimage.data"
CDDL_SCHEMA = ROOT.parent / "exports" / "said.cddl"
JSON2CESR = Path(sys.executable).parent / "json2cesr"
DIAG2CBOR = Path(sys.executable).parent / "diag2cbor"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_urn_example(filename: str, cesr: str) -> None:
    urn = f"urn:said:{cesr}"
    write_text(ROOT / "urn" / f"{filename}.urn", urn + "\n")
    write_text(ROOT / "urn" / f"{filename}.json", json.dumps(urn) + "\n")


def encode_said_json(filename: str, algorithm: str, digest: bytes) -> str:
    digest_b64url = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    instance = ROOT / "json" / f"{filename}.json"
    write_text(
        instance,
        json.dumps({"hash-alg-id": algorithm, "hash-value": digest_b64url}, indent=2)
        + "\n",
    )
    return subprocess.run(
        [JSON2CESR, instance, "--said-json", "--schema", CDDL_SCHEMA, "--rule", "said-cesr"],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout


def write_cbor(filename: str, diagnostic: str) -> None:
    diagnostic_path = ROOT / "cbor" / f"{filename}.diag"
    cbor_path = ROOT / "cbor" / f"{filename}.cbor"
    write_text(diagnostic_path, diagnostic)
    subprocess.run(
        [
            DIAG2CBOR, diagnostic_path, "--schema", CDDL_SCHEMA,
            "--rule", "said-alg-digest", "-o", cbor_path,
        ],
        check=True,
    )
    pretty = subprocess.run(
        ["cbor2pretty.rb"],
        input=cbor_path.read_bytes(),
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    (ROOT / "cbor" / f"{filename}.pretty").write_bytes(pretty)


def main() -> None:
    digest = subprocess.run(
        ["openssl", "dgst", "-sha256", "-binary"],
        input=PREIMAGE.read_bytes(),
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    cesr = encode_said_json("said-json-alg-digest", "sha-256", digest)
    digest_hex = digest.hex()

    write_text(ROOT / "cesr" / "said-cesr.cesr", cesr + "\n")
    write_text(
        ROOT / "cesr" / "said-cesr-text.json",
        json.dumps(cesr) + "\n",
    )
    write_urn_example("said-urn-sha-256", cesr)
    diagnostic = (
        "[\n"
        "  1 / IANA SHA-256 hash algorithm identifier /,\n"
        f"  h'{digest_hex}' / raw SHA-256 digest /\n"
        "]\n"
    )
    write_cbor("said-cbor-alg-digest", diagnostic)

    blake2b_digest = subprocess.run(
        ["openssl", "dgst", "-blake2b512", "-binary"],
        input=PREIMAGE.read_bytes(),
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    blake2b_cesr = encode_said_json(
        "said-json-blake2b-512-alg-digest", "blake2b-512", blake2b_digest
    )
    write_text(ROOT / "cesr" / "said-blake2b-512.cesr", blake2b_cesr + "\n")
    write_text(
        ROOT / "cesr" / "said-blake2b-512-text.json",
        json.dumps(blake2b_cesr) + "\n",
    )
    write_urn_example("said-urn-blake2b-512", blake2b_cesr)


if __name__ == "__main__":
    main()
