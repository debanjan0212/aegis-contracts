"""The shapes every Aegis service exchanges. Start with messages.py."""

from .messages import (
    Approval,
    Ask,
    Caller,
    Check,
    Decision,
    Event,
    Model,
    Quarantined,
    Run,
    Tool,
    ToolCall,
    ToolResult,
    Verdict,
)
from .version import CONTRACT, SUPPORTED, supported

__all__ = [
    "CONTRACT",
    "SUPPORTED",
    "Approval",
    "Ask",
    "Caller",
    "Check",
    "Decision",
    "Event",
    "Model",
    "Quarantined",
    "Run",
    "Tool",
    "ToolCall",
    "ToolResult",
    "Verdict",
    "supported",
]
