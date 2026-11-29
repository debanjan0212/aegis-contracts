# Changelog

## 0.2.0

- `identity.Door`: the front door every service uses. A token when an identity provider is set, this machine only when
  none is. One place for the rule about who may name a tenant.

## 0.1.0

- The shapes for the Ask path: `Ask`, `Run`, `Event`, `Tool`, `ToolCall`, `ToolResult`, `Quarantined`, `Verdict`, `Check`,
  `Decision`, `Approval` (with an id, so it can be made single-use), `Model`, `Caller`. Contract version 1.
- The sign-in check (`identity.Verifier`) for any OpenID Connect provider.
- The same shapes as JSON Schema and TypeScript types, generated and checked in CI.
