from __future__ import annotations

from typing import Literal

from langgraph.graph import (
    END,
    START,
    StateGraph,
)
from sqlalchemy.orm import Session

from app.ai.cart_tools import (
    create_session_and_cart_from_plan,
)
from app.ai.intent_service import (
    parse_shopping_intent,
)
from app.ai.look_planner import (
    build_complete_look,
)
from app.ai.state import (
    ShoppingAgentState,
)


def build_agent_graph(
    db: Session,
):
    def parse_intent_node(
        state: ShoppingAgentState,
    ) -> ShoppingAgentState:
        intent = parse_shopping_intent(
            state["raw_prompt"]
        )

        return {
            "intent": intent,
            "stage": "INTENT_PARSED",
            "error": None,
        }

    def plan_look_node(
        state: ShoppingAgentState,
    ) -> ShoppingAgentState:
        intent = state["intent"]

        if intent.needs_clarification:
            return {
                "stage": "CLARIFICATION_REQUIRED",
                "response_message": (
                    intent.clarification_question
                    or "More information is required."
                ),
            }

        if intent.budget_paise is None:
            return {
                "stage": "BUDGET_REQUIRED",
                "response_message": (
                    "Please provide your total budget "
                    "so I can build a bounded look."
                ),
            }

        plan = build_complete_look(
            db,
            intent,
        )

        return {
            "plan": plan,
            "stage": "LOOK_PLANNED",
        }

    def build_cart_node(
        state: ShoppingAgentState,
    ) -> ShoppingAgentState:
        cart = (
            create_session_and_cart_from_plan(
                db,
                raw_prompt=state["raw_prompt"],
                intent=state["intent"],
                plan=state["plan"],
            )
        )

        return {
            "cart": cart,
            "stage": "CART_READY",
            "response_message": (
                "I shortlisted real, active, in-stock catalog choices. "
                "Your cart starts empty: select the pieces you want, then "
                "review and explicitly approve the exact cart before payment."
            ),
        }

    def finish_plan_node(
        state: ShoppingAgentState,
    ) -> ShoppingAgentState:
        return {
            "response_message": (
                "I created a budget-aware recommendation board using "
                "only real merchant catalog products. Nothing is selected "
                "until the shopper chooses it."
            ),
        }

    def after_intent(
        state: ShoppingAgentState,
    ) -> Literal[
        "plan_look",
        "finish",
    ]:
        intent = state["intent"]

        if (
            intent.needs_clarification
            or intent.budget_paise is None
        ):
            return "finish"

        return "plan_look"

    def after_plan(
        state: ShoppingAgentState,
    ) -> Literal[
        "build_cart",
        "finish_plan",
    ]:
        if state.get(
            "create_cart",
            False,
        ):
            return "build_cart"

        return "finish_plan"

    builder = StateGraph(
        ShoppingAgentState
    )

    builder.add_node(
        "parse_intent",
        parse_intent_node,
    )

    builder.add_node(
        "plan_look",
        plan_look_node,
    )

    builder.add_node(
        "build_cart",
        build_cart_node,
    )

    builder.add_node(
        "finish_plan",
        finish_plan_node,
    )

    def finish_node(
        state: ShoppingAgentState,
    ) -> ShoppingAgentState:
        # Explain WHY the agent stopped instead of leaving the stage at
        # INTENT_PARSED with no message.
        intent = state["intent"]

        if intent.needs_clarification:
            return {
                "stage": "CLARIFICATION_REQUIRED",
                "response_message": (
                    intent.clarification_question
                    or "More information is required."
                ),
            }

        return {
            "stage": "BUDGET_REQUIRED",
            "response_message": (
                "Please provide your total budget "
                "so I can build a bounded look."
            ),
        }

    builder.add_node(
        "finish",
        finish_node,
    )

    builder.add_edge(
        START,
        "parse_intent",
    )

    builder.add_conditional_edges(
        "parse_intent",
        after_intent,
        {
            "plan_look": "plan_look",
            "finish": "finish",
        },
    )

    builder.add_conditional_edges(
        "plan_look",
        after_plan,
        {
            "build_cart": "build_cart",
            "finish_plan": "finish_plan",
        },
    )

    builder.add_edge(
        "build_cart",
        END,
    )

    builder.add_edge(
        "finish_plan",
        END,
    )

    builder.add_edge(
        "finish",
        END,
    )

    return builder.compile()


def run_full_agent(
    db: Session,
    *,
    raw_prompt: str,
    create_cart: bool,
) -> ShoppingAgentState:
    graph = build_agent_graph(
        db
    )

    return graph.invoke(
        {
            "raw_prompt": raw_prompt,
            "create_cart": create_cart,
            "stage": "STARTED",
            "error": None,
        }
    )


def run_intent_graph(
    raw_prompt: str,
) -> ShoppingAgentState:
    intent = parse_shopping_intent(
        raw_prompt
    )

    return {
        "raw_prompt": raw_prompt,
        "intent": intent,
        "stage": "INTENT_PARSED",
        "error": None,
    }


def run_look_planner(
    db: Session,
    raw_prompt: str,
) -> ShoppingAgentState:
    return run_full_agent(
        db,
        raw_prompt=raw_prompt,
        create_cart=False,
    )