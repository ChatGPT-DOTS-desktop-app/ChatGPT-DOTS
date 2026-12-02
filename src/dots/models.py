from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class GoalStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    WAITING_INPUT = "waiting_input"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class ApprovalRequest:
    """Represents a proactive check-in where a Dot asks the user before acting."""

    id: str
    goal_id: str
    action_name: str
    reason: str
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    approved: bool | None = None


@dataclass
class Goal:
    """A high-level responsibility owned by a Dot until completion."""

    id: str
    title: str
    outcome: str
    status: GoalStatus = GoalStatus.PENDING
    steps_completed: int = 0
    max_steps: int = 5
    notes: list[str] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    pending_approval: ApprovalRequest | None = None
    updated_at: datetime = field(default_factory=utc_now)


@dataclass
class DotConfig:
    """Configuration and privacy/permission boundaries for a Dot."""

    name: str = "Dot"
    allowed_apps: set[str] = field(default_factory=lambda: {"calendar", "email", "docs", "browser"})
    allow_model_training: bool = False
    account_tier: str = "personal"  # "personal", "business", "enterprise", "education"
    auto_approve_risks: set[RiskLevel] = field(default_factory=lambda: {RiskLevel.LOW})
