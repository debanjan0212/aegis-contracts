"""A small identity provider for tests, so every service tests its sign-in check the same way.

It publishes one signing key the way Keycloak, Okta and Entra do, on this machine only, and hands out
tokens signed with it. The key is made when the provider starts. Never use this outside tests.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

AUDIENCE = "aegis-api"


def new_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Provider:
    def __init__(self) -> None:
        self.key = new_key()
        self.claims_to_publish: dict[str, Any] = {}  # lets a test make the provider lie about itself
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802 - the name http.server looks for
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

            def log_message(self, *_: Any) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.issuer = f"http://127.0.0.1:{self.server.server_port}/realms/aegis"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def token(self, key: Any = None, **changes: Any) -> str:
        """A token for a person signed in at the console. Pass a claim as None to leave it out."""
        claims = {"iss": self.issuer, "aud": AUDIENCE, "sub": "u-1", "exp": int(time.time()) + 60, "azp": "aegis-web"}
        claims = {name: value for name, value in (claims | changes).items() if value is not None}
        return jwt.encode(claims, key or self.key, algorithm="RS256", headers={"kid": "k1"})

    def bearer(self, **changes: Any) -> dict[str, str]:
        """The request header for such a token."""
        return {"Authorization": f"Bearer {self.token(**changes)}"}

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
