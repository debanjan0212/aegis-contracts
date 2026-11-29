# aegis-contracts

The shared language of Aegis. Two things live here, because every service must agree on them:

1. **The shapes** services send each other: a question, a tool call, the guard's verdict, an approval, a step of a run.
2. **The sign-in check**: one way to read a sign-in token and say who is calling and what they may do.

Python services import the package. Anything else reads the same shapes from `schemas/` (JSON Schema) or `ts/` (TypeScript).

Part of the Aegis family: [aegis-war-room](https://github.com/debanjan0212/aegis-war-room) ·
[aegis-web](https://github.com/debanjan0212/aegis-web) · [aegis-deploy](https://github.com/debanjan0212/aegis-deploy) ·
[aegis-infra](https://github.com/debanjan0212/aegis-infra) · [aegis-pipelines](https://github.com/debanjan0212/aegis-pipelines).

## What is inside

| File | What it holds |
|---|---|
| `aegis_contracts/messages.py` | Every shape. Read this file first, it is short |
| `aegis_contracts/identity.py` | The sign-in check |
| `aegis_contracts/version.py` | The contract version, `1` today |
| `aegis_contracts/testing.py` | A small identity provider for tests, so every service tests its sign-in check the same way |
| `schemas/aegis-contracts.schema.json` | The same shapes as JSON Schema. Generated |
| `ts/index.d.ts` | The same shapes as TypeScript types. Generated |
| `tests/v1/messages.json` | One real message per shape. New code must always be able to read these |

## Use it in a service

### Before you start

- Python 3.11 or newer.
- For the sign-in check: an identity provider that speaks OpenID Connect (Keycloak from
  [aegis-deploy](https://github.com/debanjan0212/aegis-deploy) works), its issuer address, and the audience your tokens carry.

### Do it

1. Pin the package to one commit. Put this line in the service's `requirements-aegis.txt`, with the commit you want:

   ```text
   aegis-contracts @ https://github.com/debanjan0212/aegis-contracts/archive/<commit>.tar.gz
   ```

2. Install it without letting pip pick anything else. The service's own hashed lock file must already hold
   `pydantic`, and `PyJWT[crypto]` if it uses the sign-in check.

   ```bash
   pip install --no-deps --no-build-isolation -r requirements-aegis.txt
   ```

3. Use the shapes.

   ```python
   from aegis_contracts import Event, ToolCall

   call = ToolCall.model_validate(body)  # refuses anything that is not a tool call
   ```

4. Check who is calling. Make one `Verifier` when the service starts and use it on every request.

   ```python
   from aegis_contracts.identity import NotAllowed, Verifier

   verifier = Verifier(issuer="https://keycloak.example/realms/aegis", audience="aegis-api", services=("aegis-agents",))

   try:
       caller = verifier.caller(request.headers.get("authorization"))
   except NotAllowed as why:
       ...  # answer 401 and log `why`. It never contains the token
   ```

   A service usually wants the whole front door instead, which also covers a laptop with no identity provider:

   ```python
   from aegis_contracts.identity import Door

   door = Door.from_environment()  # reads AEGIS_ISSUER, AEGIS_AUDIENCE, AEGIS_SERVICES
   caller = door.caller(request.headers.get("authorization"), request.client.host)
   tenant = door.tenant(caller, request.headers.get("x-aegis-tenant"))
   ```

   When a service cannot reach the provider at the address its tokens carry (a pod that reaches Keycloak by its
   in-cluster name), set `AEGIS_JWKS_URL` to where the keys are from inside. Tokens must still name `AEGIS_ISSUER`.

   With `AEGIS_ISSUER` empty the door answers this machine only. A person's tenant comes from their token; only a
   service may name one in the header.

   `caller.role` is `admin` or `read` for a person (from the `groups` claim) and `service` for a client id you listed
   in `services`. `caller.tenant` comes from the `tenant` claim, or is `default`.

In TypeScript, add the repository as a dependency pinned to a commit and import the types:

```bash
npm install --save-dev "github:debanjan0212/aegis-contracts#<commit>"
```

```ts
import type { Event, Run } from "@aegis/contracts";
```

### After

- `python -c "import aegis_contracts; print(aegis_contracts.CONTRACT)"` prints `1`.
- A request with no token, an expired token or a token for another audience gets `NotAllowed`. Try one.

## Change a shape

### Before you start

- Python 3.11 or newer, Node.js 24, and `uv` only if you change dependencies.
- Know the rule: **adding a field with a default is safe. Removing, renaming, or adding a field without a default breaks
  every service that has not been updated.**

### Do it

```bash
python3 -m venv .venv && . .venv/bin/activate
make install        # exact versions, checked against their checksums
npm ci              # the one tool that writes the TypeScript types
```

1. Edit `aegis_contracts/messages.py`.
2. For a new shape, add one sample message to `tests/v1/messages.json`.
3. Run `make schemas`. It rewrites `schemas/` and `ts/`.
4. Run `make check`.
5. Raise the version in `pyproject.toml` and `package.json` (they must match) and add a line to `CHANGELOG.md`.

### After

- `make check` passes. If an old message no longer loads, your change is a breaking one: either give the new field a
  default, or raise `CONTRACT` in `version.py` and keep the old messages loading for one more release.
- Open a pull request. CI rebuilds `schemas/` and `ts/` and fails if you forgot step 3.
- Services pick the change up when they move their pin to the new commit. Nothing changes for them before that.

## If something goes wrong

| What you see | Why | What to do |
|---|---|---|
| `NotAllowed: refusing to fetch sign-in keys from 'http://...'` | The issuer is plain HTTP on another machine | Use the provider's `https://` address. Plain HTTP is accepted only for `localhost` |
| `NotAllowed: token refused (InvalidAudienceError)` | The token was issued for something else | Give the client an audience mapper for your audience, or fix the `audience` you pass |
| `NotAllowed: token refused (PyJWKClientConnectionError)` | The service cannot reach the provider, or does not trust its certificate | Check the network path. For a private certificate authority set `SSL_CERT_FILE` to its certificate |
| `NotAllowed: ... neither the admin nor the read group` | The person signed in but is in no group | Add the person to `admin` or `read` in the provider, and check the token carries a `groups` claim |
| `run make schemas and commit the result` in a test | `messages.py` changed and the generated files did not | Run `make schemas` |
| `pyproject.toml and package.json name different versions` | One was raised without the other | Make them the same |

## Not here yet

- The incident shapes (alert, finding, plan, report) are still inside aegis-war-room. They move here when the squads move out.
- Shared tracing setup. The flight recorder keeps the steps for now.
- A published package. Services pin a commit, which needs no registry and no token.
