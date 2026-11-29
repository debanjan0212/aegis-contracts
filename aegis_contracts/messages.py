"""Every shape the Aegis services exchange. One file, so two services cannot disagree.

Rules for changing it (tests/test_messages.py holds you to them):
  - Adding a field with a default is fine.
  - Removing or renaming a field, or adding a field without a default, breaks old senders.
    That needs a new contract version (version.py) and the old messages in tests/v1 must still load.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Role = Literal["admin", "read", "service"]
Risk = Literal["none", "low", "medium", "high"]
TENANT = r"^[a-z0-9][a-z0-9-]{0,62}$"


class Shape(BaseModel):
    # A reader ignores fields it does not know, so a newer sender never breaks an older reader.
    model_config = ConfigDict(extra="ignore")


class Caller(Shape):
    """Who is calling. Built only from a verified sign-in token (identity.py), never from request data."""

    subject: str
    name: str = ""
    role: Role
    tenant: str = Field(default="default", pattern=TENANT)


class Model(Shape):
    """One entry in the model list the router offers."""

    id: str
    label: str
    paid: bool
    ready: bool
    missing: list[str] = []


class Ask(Shape):
    """A question typed into the console."""

    question: str = Field(min_length=1, max_length=4000)
    model: str = ""  # empty means the router's default


class Tool(Shape):
    """Something an agent can use. `effect` decides how it is guarded: a change always needs a person."""

    name: str
    description: str
    effect: Literal["read", "change"]
    parameters: dict[str, Any] = {}  # JSON Schema of the arguments


class ToolCall(Shape):
    """A model asking to use a tool. Nothing runs on this alone: the guard gives a verdict first."""

    id: str
    tool: str
    arguments: dict[str, Any] = {}


class Check(Shape):
    check: str
    ok: bool
    detail: str = ""


class Verdict(Shape):
    """The guard's answer on one tool call. `fingerprint` names exactly what would run."""

    outcome: Literal["allow", "ask_a_person", "refuse"]
    risk: Risk
    fingerprint: str
    checks: list[Check] = []


class Decision(Shape):
    """A person's go or no-go on one fingerprint."""

    run_id: str
    fingerprint: str
    go: bool
    reason: str = Field(default="", max_length=500)


class Approval(Shape):
    """What a signed approval token says. It is good for one fingerprint, one run, a few minutes, one use."""

    id: str = ""  # unique per token, so a tool can refuse to honour the same approval twice
    fingerprint: str
    run_id: str
    tenant: str = Field(pattern=TENANT)
    approver: str
    expires: AwareDatetime


class Quarantined(Shape):
    """Text a tool returned that reads like an order to the model. Shown to people, kept from the model."""

    text: str
    reasons: list[str]


class ToolResult(Shape):
    call_id: str
    ok: bool
    content: str = ""
    quarantined: list[Quarantined] = []


EventKind = Literal[
    "asked",  # a person asked a question
    "model",  # the model was called
    "tool_call",  # the model asked for a tool
    "verdict",  # the guard answered
    "approval_wanted",  # waiting for a person
    "decision",  # a person said go or no-go
    "tool_result",  # the tool answered
    "answer",  # the final answer
    "error",
    "say",  # anything else worth showing on the timeline
]


class Event(Shape):
    """One step of a run, as the flight recorder keeps it. The recorder sets `seq` and `time`."""

    run_id: str
    seq: int = 0
    time: AwareDatetime | None = None
    tenant: str = Field(pattern=TENANT)
    actor: str
    kind: EventKind
    text: str = ""
    data: dict[str, Any] = {}


class Run(Shape):
    """One question and what became of it."""

    id: str
    tenant: str = Field(pattern=TENANT)
    asked_by: str
    question: str
    status: Literal["running", "waiting_for_a_person", "done", "refused", "failed"]
    started: AwareDatetime
    finished: AwareDatetime | None = None
    answer: str = ""
