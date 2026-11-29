"""Who is calling: one way to read a sign-in token, for every service.

Works with any identity provider that speaks OpenID Connect (Keycloak today). A service gives it the
`Authorization` header and gets back a Caller, or NotAllowed. Needs the `identity` extra (PyJWT).

What is checked, in order: the token is signed by a key the issuer publishes, with an asymmetric
algorithm; it is not expired; it was issued by our issuer; it was issued for our audience. Then the
role comes from the groups claim, or from the list of services allowed to call on their own.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

import jwt

from .messages import TENANT, Caller

# No "none" and nothing symmetric: a shared secret would let any service forge a token for another.
ALGORITHMS = ["RS256", "PS256", "ES256", "EdDSA"]
# Keys must come over TLS. Plain HTTP is accepted only for a provider on this machine (a laptop, a test).
SAFE_URL = re.compile(r"^(https://|http://(localhost|127\.0\.0\.1)(:\d+)?(/|$))")


class NotAllowed(Exception):
    """The token is missing, wrong or gives no role. The message is safe to log, never the token."""


def _fetch_json(url: str) -> dict[str, Any]:
    if not SAFE_URL.match(url):
        raise NotAllowed(f"refusing to fetch sign-in keys from {url!r}: it must be https")
    # The scheme was checked two lines up: only https, or http to this machine. Both linters need telling.
    with urllib.request.urlopen(url, timeout=5) as response:  # noqa: S310  # nosec B310
        return json.load(response)


class Verifier:
    def __init__(
        self,
        issuer: str,
        audience: str,
        services: tuple[str, ...] = (),
        groups_claim: str = "groups",
        tenant_claim: str = "tenant",
        jwks_url: str = "",
    ) -> None:
        """`services` are client ids allowed to call without a person, for example ("aegis-agents",).

        `jwks_url` is for a service that cannot reach the provider at the address its tokens carry (a pod that
        reaches Keycloak by its in-cluster name, say). The keys are then fetched from there. Tokens must still
        say `issuer`.
        """
        if not issuer or not audience:
            raise ValueError("issuer and audience are both required")
        if jwks_url and not SAFE_URL.match(jwks_url):
            raise ValueError("the address for sign-in keys must be https")
        self.jwks_url = jwks_url
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.services = frozenset(services)
        self.groups_claim = groups_claim
        self.tenant_claim = tenant_claim
        self._keys: jwt.PyJWKClient | None = None

    def _signing_key(self, token: str) -> Any:
        if self._keys is None:
            address = self.jwks_url
            if not address:
                found = _fetch_json(f"{self.issuer}/.well-known/openid-configuration")
                address = str(found.get("jwks_uri", ""))
                if str(found.get("issuer", "")).rstrip("/") != self.issuer or not SAFE_URL.match(address):
                    raise NotAllowed("the identity provider describes a different issuer or an unsafe key address")
            self._keys = jwt.PyJWKClient(address, cache_keys=True, lifespan=300, timeout=5)
        return self._keys.get_signing_key_from_jwt(token).key

    def caller(self, authorization: str | None) -> Caller:
        """The verified caller behind an `Authorization: Bearer ...` header."""
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise NotAllowed("no bearer token")
        try:
            claims = jwt.decode(
                token.strip(),
                self._signing_key(token.strip()),
                algorithms=ALGORITHMS,
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["exp", "iss", "sub", "aud"]},
            )
        except (jwt.PyJWTError, OSError, ValueError) as err:
            raise NotAllowed(f"token refused ({type(err).__name__})") from err

        client = str(claims.get("azp") or claims.get("client_id") or "")
        if client in self.services:
            return Caller(subject=client, name=client, role="service")

        groups = claims.get(self.groups_claim) or []
        names = {str(group).lstrip("/") for group in groups} if isinstance(groups, list) else set()
        role = "admin" if "admin" in names else "read" if "read" in names else None
        if role is None:
            raise NotAllowed("the token is valid but the person is in neither the admin nor the read group")
        tenant = claims.get(self.tenant_claim) or "default"
        if not isinstance(tenant, str) or not re.match(TENANT, tenant):
            raise NotAllowed("the tenant claim is not a valid tenant name")
        name = str(claims.get("name") or claims.get("preferred_username") or claims.get("email") or "")
        return Caller(subject=str(claims["sub"]), name=name, role=role, tenant=tenant)


class Door:
    """The front door every Aegis service uses, so they all let the same callers in.

    With an identity provider set, a caller needs a valid token. With none set there is no way to tell
    callers apart, so only this machine is answered: fine on a laptop, and useless to anyone else by design.
    """

    def __init__(
        self, issuer: str = "", audience: str = "aegis-api", services: tuple[str, ...] = ("aegis-agents",), jwks_url: str = ""
    ) -> None:
        self.verifier = Verifier(issuer, audience, services=services, jwks_url=jwks_url) if issuer else None

    @classmethod
    def from_environment(cls) -> Door:
        """Read AEGIS_ISSUER, AEGIS_AUDIENCE, AEGIS_SERVICES (comma separated) and AEGIS_JWKS_URL. The same in every service."""
        env = os.environ.get
        services = tuple(name.strip() for name in env("AEGIS_SERVICES", "aegis-agents").split(",") if name.strip())
        return cls(env("AEGIS_ISSUER", ""), env("AEGIS_AUDIENCE", "aegis-api"), services, env("AEGIS_JWKS_URL", ""))

    @property
    def this_machine_only(self) -> bool:
        return self.verifier is None

    def caller(self, authorization: str | None, client_host: str | None) -> Caller:
        """Who is calling. `client_host` is the address the connection really came from, never a header."""
        if self.verifier is None:
            if client_host not in ("127.0.0.1", "::1"):
                raise NotAllowed("no identity provider is set, so only this machine is answered")
            return Caller(subject="this-machine", name="this machine", role="service")
        return self.verifier.caller(authorization)

    @staticmethod
    def tenant(caller: Caller, header: str | None) -> str:
        """The tenant a request is for. A person's comes from their token. Only a service may name one in a header."""
        if caller.role != "service":
            return caller.tenant
        tenant = header or "default"
        if not re.match(TENANT, tenant):
            raise NotAllowed("the tenant header is not a valid tenant name")
        return tenant
