from __future__ import annotations

from typing_extensions import TypedDict

from app.ai.schemas import (
    AgentCartRead,
    CompleteLookPlan,
    ShoppingIntent,
)


class ShoppingAgentState(
    TypedDict,
    total=False,
):
    raw_prompt: str

    create_cart: bool

    intent: ShoppingIntent

    plan: CompleteLookPlan

    cart: AgentCartRead

    stage: str

    response_message: str

    error: str | None