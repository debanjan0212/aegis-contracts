"""The promises this package makes to every service that depends on it."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from aegis_contracts import CONTRACT, Caller, Event, messages, supported
from aegis_contracts.schema import SHAPES, schema

ROOT = Path(__file__).parent.parent
OLD_MESSAGES = json.loads((ROOT / "tests" / "v1" / "messages.json").read_text())


@pytest.mark.parametrize("old", OLD_MESSAGES, ids=lambda old: old["shape"])
def test_a_message_written_for_version_1_still_loads(old):
    loaded = getattr(messages, old["shape"]).model_validate(old["message"])
    # and nothing in it was dropped on the way in (fields added since then may appear, with their defaults)
    assert kept(json.loads(loaded.model_dump_json()), old["message"])


def kept(new, old) -> bool:
    if isinstance(old, dict):
        return all(key in new and kept(new[key], value) for key, value in old.items())
    if isinstance(old, list):
        return len(new) == len(old) and all(kept(a, b) for a, b in zip(new, old, strict=True))
    return new == old


def test_every_shape_has_an_old_message_to_protect_it():
    assert {shape.__name__ for shape in SHAPES} == {old["shape"] for old in OLD_MESSAGES}


def test_the_schema_file_is_what_the_code_says():
    on_disk = json.loads((ROOT / "schemas" / "aegis-contracts.schema.json").read_text())
    assert on_disk == schema(), "run `make schemas` and commit the result"


def test_a_field_from_a_newer_sender_is_ignored_not_refused():
    caller = Caller.model_validate({"subject": "u-1", "role": "read", "added_next_year": True})
    assert caller.tenant == "default"


@pytest.mark.parametrize("tenant", ["Acme", "acme corp", "-acme", "", "a" * 64, "acme/../other"])
def test_a_tenant_name_that_could_be_mistaken_for_a_path_or_another_tenant_is_refused(tenant):
    with pytest.raises(ValidationError):
        Event(run_id="r-1", tenant=tenant, actor="ask", kind="say")


def test_a_role_or_an_event_kind_nobody_defined_is_refused():
    with pytest.raises(ValidationError):
        Caller(subject="u-1", role="owner")
    with pytest.raises(ValidationError):
        Event(run_id="r-1", tenant="acme", actor="ask", kind="deleted_everything")


def test_only_the_current_contract_version_is_accepted():
    assert supported(CONTRACT)
    assert not supported(CONTRACT + 1)
    assert not supported(0)
