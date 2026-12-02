from __future__ import annotations

import asyncio

from dots.engine import DotAgent
from dots.models import DotConfig


async def demo() -> None:
    """Run a local simulation of ChatGPT Dots working on parallel goals."""
    config = DotConfig(
        name="Atlas",
        allowed_apps={"calendar", "email", "docs", "browser"},
        account_tier="personal",
        allow_model_training=False,
    )
    dot = DotAgent(config=config)

    # Hand off two goals at once
    g1 = dot.assign_goal("Monitor Monthly Bills", "Check upcoming bills and prepare a summary", max_steps=4)
    g2 = dot.assign_goal("Draft Launch Deck", "Outline a product launch presentation in Docs", max_steps=4)

    # Run background steps until goals pause for input/approval or finish
    await dot.run_background_loop(poll_interval=0.01, max_ticks=5)

    # Simulate user responding to proactive requests
    for goal in (g1, g2):
        if goal.status.value == "waiting_input":
            dot.provide_input(goal.id, "Option A")
        if goal.status.value == "waiting_approval":
            dot.resolve_approval(goal.id, approved=True)

    # Resume background loop to finish remaining steps
    await dot.run_background_loop(poll_interval=0.01, max_ticks=10)

    print("=== Proactive Notifications ===")
    for msg in dot.inbox:
        print(" -", msg)

    print("\n=== Final Goal States ===")
    for goal in dot.goals.values():
        print(f" - {goal.title}: status={goal.status.value}, steps={goal.steps_completed}/{goal.max_steps}")


def main() -> None:
    """Entry point for the `dots` CLI command."""
    asyncio.run(demo())


if __name__ == "__main__":
    main()
