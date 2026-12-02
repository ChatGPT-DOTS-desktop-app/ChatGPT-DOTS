from __future__ import annotations

from dots.models import DotConfig, RiskLevel


class PermissionDeniedError(Exception):
    """Raised when a Dot attempts to access an unauthorized app or action."""


class PermissionManager:
    """Enforces user-defined app boundaries and approval rules."""

    def __init__(self, config: DotConfig) -> None:
        self.config = config

    def set_allowed_apps(self, apps: set[str]) -> None:
        """Update the set of apps the Dot is permitted to access."""
        self.config.allowed_apps = set(apps)

    def require_app_access(self, app_name: str) -> None:
        """Verify that the Dot has permission to interact with the requested app."""
        if app_name not in self.config.allowed_apps:
            raise PermissionDeniedError(
                f"Dot '{self.config.name}' does not have permission to access app '{app_name}'."
            )

    def needs_approval(self, risk: RiskLevel) -> bool:
        """Determine whether an action requires explicit user approval."""
        return risk not in self.config.auto_approve_risks
