"""The same shapes as JSON Schema, for services not written in Python. `make schemas` writes the files."""

import json

from pydantic.json_schema import models_json_schema

from . import messages
from .version import CONTRACT

SHAPES = [getattr(messages, name) for name in sorted(vars(messages)) if name != "Shape"]
SHAPES = [shape for shape in SHAPES if isinstance(shape, type) and issubclass(shape, messages.Shape)]


def _without_field_titles(node):
    """Pydantic titles every field ("Run Id"). The titles add nothing and turn into clutter in generated types."""
    if isinstance(node, dict):
        is_a_field = "properties" not in node
        return {
            key: _without_field_titles(value)
            for key, value in node.items()
            if not (key == "title" and is_a_field and isinstance(value, str))
        }
    if isinstance(node, list):
        return [_without_field_titles(item) for item in node]
    return node


def schema() -> dict:
    _, definitions = models_json_schema([(shape, "validation") for shape in SHAPES])
    definitions = _without_field_titles(definitions)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "aegis-contracts",
        "description": f"Contract version {CONTRACT}. Generated from aegis_contracts/messages.py. Do not edit by hand.",
        "$defs": definitions["$defs"],
    }


if __name__ == "__main__":
    print(json.dumps(schema(), indent=2, sort_keys=True))
