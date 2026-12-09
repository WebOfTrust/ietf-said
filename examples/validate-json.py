import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("usage: validate-json.py schema.json instance.json ...")

    schema_path = Path(sys.argv[1])
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    validator = Draft7Validator(schema)

    for instance_path in map(Path, sys.argv[2:]):
        instance = json.loads(instance_path.read_text(encoding="utf-8"))
        validator.validate(instance)


if __name__ == "__main__":
    main()
