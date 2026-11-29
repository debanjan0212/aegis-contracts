# Security

## What this package defends

- **A forged or borrowed token.** `identity.py` accepts a token only if it is signed by a key the issuer publishes, with
  an asymmetric algorithm, not expired, from our issuer and for our audience. Unsigned tokens and the trick of signing
  with the public key as a shared secret are both tested and refused.
- **Keys from the wrong place.** Signing keys are fetched over TLS only. Plain HTTP is accepted for `localhost` alone, and
  a provider that describes a different issuer is not trusted.
- **A caller choosing their own role or tenant.** `Caller` is built from verified claims only. A tenant name must match
  `^[a-z0-9][a-z0-9-]{0,62}$`, so it can never be read as a path or as another tenant.
- **A shape changing without anyone noticing.** A test loads one stored message per shape, and CI rebuilds the generated
  files and fails when they differ from the commit.

## What it does not cover

- **Many bad tokens with made-up key ids.** Each one makes the service ask the provider for its keys again. Keep these
  services off the open internet (they are, behind network policies) or put a rate limit in front.
- **Whether the provider is set up well.** A client listed in `services` must not be able to issue tokens for people.
  In Keycloak that means a client with only service accounts switched on.
- **Tokens taken back early.** A token is good until it expires. Keep access tokens short-lived (Keycloak's default is 5 minutes).

## Dependencies

Runtime: `pydantic`, and `PyJWT` with `cryptography` for the sign-in check. Every version is pinned with checksums in
`requirements.lock`. The weekly security run audits them.

## Reporting a problem

Open a private report under the repository's **Security** tab, "Report a vulnerability". Do not open a public issue.
