from __future__ import annotations

import asyncio
import uuid
from typing import Any

from dots.models import ApprovalRequest, DotConfig, Goal, GoalStatus, RiskLevel, utc_now
from dots.permissions import PermissionManager
from dots.safeguards import SafeguardEngine
from dots.tools import CloudWorkspaceTools, ToolSpec


class DotAgent:
    """Always-on agent that owns goals, runs parallel tasks, and reaches out proactively."""

    def __init__(self, config: DotConfig | None = None) -> None:
        self.config = config or DotConfig()
        self.safeguards = SafeguardEngine()
        self.permissions = PermissionManager(self.config)
        self.tools = CloudWorkspaceTools(self.permissions, self.safeguards)
        self.goals: dict[str, Goal] = {}
        self.inbox: list[str] = []  # Proactive messages/notifications for the user

    def assign_goal(self, title: str, outcome: str, max_steps: int = 4) -> Goal:
        """Hand off a new outcome/responsibility to the Dot."""
        self.safeguards.inspect_text(title)
        self.safeguards.inspect_text(outcome)

        goal_id = f"goal_{uuid.uuid4().hex[:8]}"
        goal = Goal(id=goal_id, title=title, outcome=outcome, max_steps=max_steps)
        self.goals[goal_id] = goal
        self._notify(f"[{self.config.name}] Accepted goal '{title}' ({goal_id}).")
        return goal

    def resolve_approval(self, goal_id: str, approved: bool) -> Goal:
        """Respond to a proactive approval request from the Dot."""
        goal = self.goals[goal_id]
        req = goal.pending_approval
        if req is None:
            return goal

        req.approved = approved
        goal.pending_approval = None
        goal.updated_at = utc_now()

        if approved:
            goal.status = GoalStatus.RUNNING
            goal.notes.append(f"Approved action '{req.action_name}'.")
            self._notify(f"[{self.config.name}] Approval granted for '{goal.title}'. Resuming work.")
        else:
            goal.status = GoalStatus.BLOCKED
            goal.notes.append(f"Declined action '{req.action_name}'.")
            self._notify(f"[{self.config.name}] Action declined for '{goal.title}'. Waiting for new guidance.")
        return goal

    def provide_input(self, goal_id: str, user_input: str) -> Goal:
        """Answer a proactive question from the Dot so it can continue."""
        self.safeguards.inspect_text(user_input)
        goal = self.goals[goal_id]
        goal.notes.append(f"User input: {user_input}")
        goal.status = GoalStatus.RUNNING
        goal.updated_at = utc_now()
        self._notify(f"[{self.config.name}] Received input for '{goal.title}'. Continuing.")
        return goal

    def step_goal(self, goal_id: str) -> Goal:
        """Advance a single goal by one autonomous step."""
        goal = self.goals[goal_id]
        if goal.status in {GoalStatus.COMPLETED, GoalStatus.BLOCKED}:
            return goal
        if goal.status in {GoalStatus.WAITING_APPROVAL, GoalStatus.WAITING_INPUT}:
            return goal

        goal.status = GoalStatus.RUNNING
        goal.steps_completed += 1
        goal.updated_at = utc_now()

        # Example milestone: ask for user preference halfway through
        if goal.steps_completed == 2 and f"User input:" not in " ".join(goal.notes):
            goal.status = GoalStatus.WAITING_INPUT
            self._notify(
                f"[{self.config.name}] Needs input on '{goal.title}': "
                "Do you prefer option A (fast/standard) or option B (lower cost)?"
            )
            return goal

        # Example high-risk action: ask before sending external email or booking
        if goal.steps_completed == 3:
            spec = ToolSpec(
                app="email",
                action="send_summary",
                risk=RiskLevel.HIGH,
                description="Send progress update email",
            )
            if self.permissions.needs_approval(spec.risk):
                goal.status = GoalStatus.WAITING_APPROVAL
                goal.pending_approval = ApprovalRequest(
                    id=f"appr_{uuid.uuid4().hex[:6]}",
                    goal_id=goal.id,
                    action_name=spec.action,
                    reason="Sending an external message requires your approval.",
                    payload={"goal": goal.title},
                )
                self._notify(
                    f"[{self.config.name}] Approval needed for '{goal.title}': {goal.pending_approval.reason}"
                )
                return goal

        # Execute routine cloud step
        routine_spec = ToolSpec(
            app="docs",
            action="update_progress_doc",
            risk=RiskLevel.LOW,
            description="Record step progress in cloud workspace",
        )
        result: dict[str, Any] = self.tools.execute(
            routine_spec,
            {"goal_id": goal.id, "step": goal.steps_completed, "outcome": goal.outcome},
        )
        goal.notes.append(f"Step {goal.steps_completed}: {result['summary']}")

        if goal.steps_completed >= goal.max_steps:
            goal.status = GoalStatus.COMPLETED
            goal.artifacts["final_summary"] = f"Completed outcome: {goal.outcome}"
            self._notify(f"[{self.config.name}] Goal '{goal.title}' is complete!")

        return goal

    async def run_background_loop(self, poll_interval: float = 0.05, max_ticks: int = 20) -> None:
        """Continuously advance all active goals in parallel on the cloud runtime."""
        for _ in range(max_ticks):
            active_ids = [
                gid
                for gid, g in self.goals.items()
                if g.status in {GoalStatus.PENDING, GoalStatus.RUNNING}
            ]
            if not active_ids:
                break
            await asyncio.gather(*(asyncio.to_thread(self.step_goal, gid) for gid in active_ids))
            await asyncio.sleep(poll_interval)

    def _notify(self, message: str) -> None:
        """Append a proactive update to the user's notification inbox."""
        self.inbox.append(message)
