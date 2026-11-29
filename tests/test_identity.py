"""The sign-in check, tried against a small identity provider running on this machine.

Every key here is made when the test starts. Nothing secret is written in this file.
"""

import base64
import hashlib
import hmac
import json
import time

import pytest
from cryptography.hazmat.primitives import serialization

from aegis_contracts.identity import Door, NotAllowed, Verifier
from aegis_contracts.testing import AUDIENCE, Provider, new_key


@pytest.fixture(scope="module")
def provider():
    provider = Provider()
    yield provider
    provider.stop()


@pytest.fixture
def verifier(provider):
    return Verifier(provider.issuer, AUDIENCE, services=("aegis-agents",))


def bearer(token):
    return f"Bearer {token}"


def test_a_person_in_the_admin_group_is_an_admin(provider, verifier):
    caller = verifier.caller(bearer(provider.token(groups=["/admin", "/read"], name="Asha")))
    assert (caller.subject, caller.name, caller.role, caller.tenant) == ("u-1", "Asha", "admin", "default")


def test_a_person_in_the_read_group_can_only_read_and_keeps_their_tenant(provider, verifier):
    caller = verifier.caller(bearer(provider.token(groups=["read"], tenant="acme")))
    assert (caller.role, caller.tenant) == ("read", "acme")


def test_a_listed_service_is_let_in_as_a_service(provider, verifier):
    caller = verifier.caller(bearer(provider.token(azp="aegis-agents", sub="service-account")))
    assert (caller.subject, caller.role) == ("aegis-agents", "service")


def unsigned(provider):
    def part(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    claims = {"iss": provider.issuer, "aud": AUDIENCE, "sub": "u-1", "exp": int(time.time()) + 60, "groups": ["admin"]}
    return f"{part({'alg': 'none', 'typ': 'JWT'})}.{part(claims)}."


def signed_with_the_public_key_as_a_shared_secret(provider):
    """The classic trick: tell the server it is HS256 and use its own public key as the secret."""

    def part(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    public = provider.key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    claims = {"iss": provider.issuer, "aud": AUDIENCE, "sub": "u-1", "exp": int(time.time()) + 60, "groups": ["admin"]}
    head = f"{part({'alg': 'HS256', 'typ': 'JWT', 'kid': 'k1'})}.{part(claims)}"
    signature = base64.urlsafe_b64encode(hmac.new(public, head.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    return f"{head}.{signature}"


REFUSED = {
    "no header at all": lambda p: None,
    "not a bearer token": lambda p: "Basic abc",
    "an empty bearer token": lambda p: "Bearer ",
    "not a token": lambda p: "Bearer hello",
    "made for another audience": lambda p: bearer(p.token(groups=["admin"], aud="some-other-api")),
    "from another issuer": lambda p: bearer(p.token(groups=["admin"], iss="https://elsewhere.example/realms/aegis")),
    "expired": lambda p: bearer(p.token(groups=["admin"], exp=int(time.time()) - 5)),
    "without an expiry": lambda p: bearer(p.token(groups=["admin"], exp=None)),
    "without a subject": lambda p: bearer(p.token(groups=["admin"], sub=None)),
    "signed by someone else's key": lambda p: bearer(p.token(key=new_key(), groups=["admin"])),
    "not signed": lambda p: bearer(unsigned(p)),
    "signed with the public key as a secret": lambda p: bearer(signed_with_the_public_key_as_a_shared_secret(p)),
    "a person in no group": lambda p: bearer(p.token()),
    "a person in an unknown group": lambda p: bearer(p.token(groups=["/owners"])),
    "groups that are not a list": lambda p: bearer(p.token(groups="admin")),
    "a service that is not on the list": lambda p: bearer(p.token(azp="some-other-service")),
    "a tenant name with a path in it": lambda p: bearer(p.token(groups=["read"], tenant="acme/../other")),
}


@pytest.mark.parametrize("why", REFUSED)
def test_refused(why, provider, verifier):
    with pytest.raises(NotAllowed):
        verifier.caller(REFUSED[why](provider))


def test_the_reason_never_contains_the_token(provider, verifier):
    token = provider.token(groups=["admin"], aud="some-other-api")
    with pytest.raises(NotAllowed) as refused:
        verifier.caller(bearer(token))
    assert token not in str(refused.value)


def test_keys_are_never_fetched_over_plain_http_from_another_machine():
    with pytest.raises(NotAllowed, match="must be https"):
        Verifier("http://keycloak.identity.svc/realms/aegis", AUDIENCE).caller("Bearer a.b.c")


def test_a_provider_that_describes_a_different_issuer_is_not_trusted():
    impostor = Provider()
    try:
        impostor.claims_to_publish = {"issuer": "https://the-real-one.example/realms/aegis"}
        with pytest.raises(NotAllowed):
            Verifier(impostor.issuer, AUDIENCE).caller(bearer(impostor.token(groups=["admin"])))
        impostor.claims_to_publish = {"jwks_uri": "http://keys.elsewhere.example/keys"}
        with pytest.raises(NotAllowed):
            Verifier(impostor.issuer, AUDIENCE).caller(bearer(impostor.token(groups=["admin"])))
    finally:
        impostor.stop()


def test_an_issuer_and_an_audience_are_required():
    with pytest.raises(ValueError, match="required"):
        Verifier("", AUDIENCE)


def test_with_no_identity_provider_the_door_opens_to_this_machine_only():
    door = Door()
    assert door.this_machine_only
    assert door.caller(None, "127.0.0.1").role == "service"
    for elsewhere in ("10.0.0.7", "192.168.1.20", "", None):
        with pytest.raises(NotAllowed, match="only this machine"):
            door.caller(None, elsewhere)


def test_with_an_identity_provider_the_address_does_not_matter_and_the_token_does(provider):
    door = Door(provider.issuer, AUDIENCE)
    assert not door.this_machine_only
    assert door.caller(bearer(provider.token(groups=["read"])), "10.0.0.7").role == "read"
    with pytest.raises(NotAllowed):
        door.caller(None, "127.0.0.1")


def test_the_door_reads_the_same_three_settings_in_every_service(provider, monkeypatch):
    monkeypatch.setenv("AEGIS_ISSUER", provider.issuer)
    monkeypatch.setenv("AEGIS_AUDIENCE", AUDIENCE)
    monkeypatch.setenv("AEGIS_SERVICES", "aegis-agents, janus")
    door = Door.from_environment()
    assert door.caller(bearer(provider.token(azp="janus")), "10.0.0.7").role == "service"
    monkeypatch.delenv("AEGIS_ISSUER")
    assert Door.from_environment().this_machine_only


def test_a_person_cannot_name_a_tenant_and_a_service_must_name_a_valid_one(provider, verifier):
    person = verifier.caller(bearer(provider.token(groups=["admin"], tenant="acme")))
    service = verifier.caller(bearer(provider.token(azp="aegis-agents")))
    assert Door.tenant(person, "globex") == "acme", "the header is ignored for a person"
    assert Door.tenant(service, "globex") == "globex"
    assert Door.tenant(service, None) == "default"
    with pytest.raises(NotAllowed):
        Door.tenant(service, "Not A Tenant")


PUBLIC = "https://sign-in.example/realms/aegis"  # where people sign in. Nothing in this test can reach it


def test_keys_can_be_fetched_from_inside_while_tokens_carry_the_public_address(provider):
    inside = Verifier(PUBLIC, AUDIENCE, jwks_url=f"{provider.issuer}/keys")
    assert inside.caller(bearer(provider.token(iss=PUBLIC, groups=["admin"]))).role == "admin"
    with pytest.raises(NotAllowed):
        inside.caller(bearer(provider.token(groups=["admin"])))  # signed by the right key, but it names another issuer


def test_the_inside_address_for_keys_must_be_https_too(provider, monkeypatch):
    with pytest.raises(ValueError, match="must be https"):
        Verifier(PUBLIC, AUDIENCE, jwks_url="http://keycloak.identity.svc:8080/realms/aegis/protocol/openid-connect/certs")
    monkeypatch.setenv("AEGIS_ISSUER", PUBLIC)
    monkeypatch.setenv("AEGIS_JWKS_URL", f"{provider.issuer}/keys")
    door = Door.from_environment()
    assert door.caller(bearer(provider.token(iss=PUBLIC, groups=["read"])), "10.0.0.7").role == "read"
