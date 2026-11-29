"""The sign-in check, tried against a small identity provider running on this machine.

Every key here is made when the test starts. Nothing secret is written in this file.
"""

import base64
import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from aegis_contracts.identity import NotAllowed, Verifier

AUDIENCE = "aegis-api"


def new_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Provider:
    """Publishes one signing key the way Keycloak, Okta and Entra do."""

    def __init__(self):
        self.key = new_key()
        self.claims_to_publish = {}
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.endswith("/.well-known/openid-configuration"):
                    body = {"issuer": provider.issuer, "jwks_uri": f"{provider.issuer}/keys"} | provider.claims_to_publish
                else:
                    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(provider.key.public_key()))
                    body = {"keys": [jwk | {"kid": "k1", "use": "sig", "alg": "RS256"}]}
                data = json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.issuer = f"http://127.0.0.1:{self.server.server_port}/realms/aegis"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def token(self, key=None, **changes):
        claims = {"iss": self.issuer, "aud": AUDIENCE, "sub": "u-1", "exp": int(time.time()) + 60, "azp": "aegis-web"}
        claims = {name: value for name, value in (claims | changes).items() if value is not None}
        return jwt.encode(claims, key or self.key, algorithm="RS256", headers={"kid": "k1"})


@pytest.fixture(scope="module")
def provider():
    provider = Provider()
    yield provider
    provider.server.shutdown()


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
        impostor.server.shutdown()


def test_an_issuer_and_an_audience_are_required():
    with pytest.raises(ValueError, match="required"):
        Verifier("", AUDIENCE)
