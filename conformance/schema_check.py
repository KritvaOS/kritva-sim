"""JSON Schema (2020-12) checks. The schemas in contract/ are the single source of truth."""
import json
from importlib import metadata
from pathlib import Path

from jsonschema import Draft202012Validator

RECORD_SCHEMA = "contract/scenario-record.schema.json"
MANIFEST_SCHEMA = "contract/artifact-manifest.schema.json"


def validator_version():
    return metadata.version("jsonschema")


def load_schema(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def load_validator(root, rel):
    schema = load_schema(root, rel)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def failing_errors(validator, instance):
    """Sorted, de-duplicated error identities 'INSTANCE_PATH#keyword' (for example '/inputs/0/at#type').

    Messages are never used. Empty means the schema accepts the instance."""
    return sorted({"/" + "/".join(str(part) for part in error.absolute_path) + "#" + error.validator
                   for error in validator.iter_errors(instance)})
