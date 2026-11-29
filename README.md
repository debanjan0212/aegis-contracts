# aegis-contracts

The shared language of Aegis: the shapes every piece exchanges, the model toggle and the telemetry setup. If two repositories must agree on something, it lives here.

> **Status: not started.** This repository holds the name for a planned piece of [Aegis](https://github.com/debanjan0212/aegis-war-room).
> Nothing runs from here yet. Today this code lives in `aegis/brain.py`, `aegis/agents/base.py`, the answer shapes inside each agent file, and `config/models.yaml` in aegis-war-room.

Part of the Aegis family: [aegis-war-room](https://github.com/debanjan0212/aegis-war-room) (the orchestrator, and the family's front door) ·
[aegis-web](https://github.com/debanjan0212/aegis-web) (the sign-in console) · [aegis-infra](https://github.com/debanjan0212/aegis-infra) ·
[aegis-deploy](https://github.com/debanjan0212/aegis-deploy) · [aegis-pipelines](https://github.com/debanjan0212/aegis-pipelines). How they fit together:
[debanjan0212.github.io](https://debanjan0212.github.io/architecture/).

## When it starts

| | |
|---|---|
| **Phase** | 2 of the [roadmap](https://github.com/debanjan0212/aegis-war-room/blob/main/docs/ROADMAP.md) |
| **Added when** | Agents move out of the core repository. |
| **Needs first** | The shapes gathered into one file inside aegis-war-room first; aegis-pipelines in place (it is). |
| **Publishes** | A Python package and TypeScript types. |

A repository is added only when its trigger is met: each one costs something to run, to secure and to explain.

## What will live here

```text
aegis-contracts/
├── aegis_contracts/
│   ├── messages.py       alert, finding, plan, verdict, decision, execution, report, event
│   ├── agent.py          the base every agent builds on
│   ├── brain.py          the model toggle
│   ├── telemetry.py      one way to trace, for everyone
│   └── version.py        the contract version
├── schemas/              the same shapes as JSON Schema, for other languages
├── ts/                   TypeScript types generated from the schemas
└── tests/                old messages must still be readable by new code
```

**Versioning.** Adding an optional field is a minor version. Removing or renaming anything is a major version. The previous major version keeps working for one release.

**Open decision.** Whether this becomes its own repository or grows inside [agent-harness-sdk](https://github.com/debanjan0212/agent-harness-sdk).

## Done when

No other repository defines its own copy of a shape, and a breaking change fails a test before it can merge.

## Read more

- The design, step by step: [BLUEPRINT §2.5](https://github.com/debanjan0212/aegis-war-room/blob/main/docs/BLUEPRINT.md#25-aegis-contracts-the-shared-language)
- Where it fits and when: [ROADMAP](https://github.com/debanjan0212/aegis-war-room/blob/main/docs/ROADMAP.md)
- The order the repositories are built in: [BLUEPRINT §3.1](https://github.com/debanjan0212/aegis-war-room/blob/main/docs/BLUEPRINT.md#31-the-order-to-build-in)

MIT licence.
