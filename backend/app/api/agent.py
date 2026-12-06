from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.ai.cart_tools import (
    cart_to_agent_schema,
)
from app.ai.graph import (
    run_full_agent,
    run_intent_graph,
    run_look_planner,
)
from app.ai.intent_service import (
    AIConfigurationError,
    IntentParsingError,
)
from app.ai.refinement_service import (
    RefinementCandidateNotFoundError,
    RefinementCartNotFoundError,
    RefinementCategoryNotFoundError,
    RefinementError,
    refine_cart_from_message,
)
from app.services.cart_service import get_cart_by_session
from app.ai.schemas import (
    AgentBuildCartRequest,
    AgentBuildCartResponse,
    AgentRefineRequest,
    AgentRefineResponse,
    AgentRunRequest,
    AgentRunResponse,
    IntentParseRequest,
    IntentParseResponse,
    LookPlanRequest,
    LookPlanResponse,
    ShoppingIntent,
)
from app.core.database import get_db


router = APIRouter(
    prefix="/agent",
    tags=["AI Agent"],
)


@router.post(
    "/parse-intent",
    response_model=IntentParseResponse,
)
def parse_intent(
    payload: IntentParseRequest,
) -> IntentParseResponse:
    try:
        result = run_intent_graph(
            payload.prompt
        )

    except AIConfigurationError:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "AI_NOT_CONFIGURED",
                "message": "AI model is not configured.",
            },
        )

    except IntentParsingError:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "INTENT_PARSING_FAILED",
                "message": (
                    "Unable to understand "
                    "shopping request."
                ),
            },
        )

    intent = result["intent"]

    return IntentParseResponse(
        raw_prompt=payload.prompt,
        intent=intent,
    )


@router.post(
    "/plan-look",
    response_model=LookPlanResponse,
)
def plan_look(
    payload: LookPlanRequest,
    db: Session = Depends(get_db),
) -> LookPlanResponse:
    try:
        result = run_look_planner(
            db,
            payload.prompt,
        )

    except (
        AIConfigurationError,
        IntentParsingError,
    ) as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "AGENT_FAILED",
                "message": str(exc),
            },
        )

    intent = result["intent"]
    plan = result.get("plan")

    if plan is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": result.get(
                    "stage",
                    "PLANNING_BLOCKED",
                ),
                "message": result.get(
                    "response_message",
                    "Unable to build look.",
                ),
            },
        )

    return LookPlanResponse(
        raw_prompt=payload.prompt,
        intent=intent,
        plan=plan,
    )


@router.post(
    "/build-cart",
    response_model=AgentBuildCartResponse,
)
def build_agent_cart(
    payload: AgentBuildCartRequest,
    db: Session = Depends(get_db),
) -> AgentBuildCartResponse:
    try:
        result = run_full_agent(
            db,
            raw_prompt=payload.prompt,
            create_cart=True,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "AGENT_CART_BUILD_FAILED",
                "message": str(exc),
            },
        )

    intent = result["intent"]
    plan = result.get("plan")
    cart = result.get("cart")

    if plan is None or cart is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": result.get(
                    "stage",
                    "AGENT_BLOCKED",
                ),
                "message": result.get(
                    "response_message",
                    "Unable to create cart.",
                ),
            },
        )

    return AgentBuildCartResponse(
        raw_prompt=payload.prompt,
        intent=intent,
        plan=plan,
        cart=cart,
        message=result[
            "response_message"
        ],
    )


@router.post(
    "/refine-cart",
    response_model=AgentRefineResponse,
)
def refine_agent_cart(
    payload: AgentRefineRequest,
    db: Session = Depends(get_db),
) -> AgentRefineResponse:
    existing_cart = get_cart_by_session(
        db,
        payload.session_id,
    )
    old_cart_version = (
        existing_cart.version
        if existing_cart is not None
        else None
    )

    try:
        refinement, cart = (
            refine_cart_from_message(
                db,
                session_id=payload.session_id,
                message=payload.message,
            )
        )

    except RefinementCartNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "CART_NOT_FOUND",
                "message": str(exc),
            },
        )

    except (
        RefinementCategoryNotFoundError,
        RefinementCandidateNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "REFINEMENT_NOT_AVAILABLE",
                "message": str(exc),
            },
        )

    except RefinementError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "REFINEMENT_FAILED",
                "message": str(exc),
            },
        )

    cart_schema = cart_to_agent_schema(
        db,
        cart,
    )
    cart_changed = (
        old_cart_version is not None
        and cart.version != old_cart_version
    )

    action_text = {
        "UPGRADE_CATEGORY": (
            "I upgraded the category while "
            "keeping the cart within backend policies."
        ),
        "CHEAPER_CATEGORY": (
            "I replaced it with a cheaper "
            "catalog option."
        ),
        "REMOVE_CATEGORY": (
            "I removed the requested category."
        ),
        "REPLACE_CATEGORY": (
            "I replaced it with another "
            "safe catalog option."
        ),
        "NO_CHANGE": (
            "No supported cart change was required."
        ),
    }

    return AgentRefineResponse(
        refinement=refinement,
        cart=cart_schema,
        approval_required=cart_changed,
        message=action_text[
            refinement.action
        ],
    )


@router.post(
    "/run",
    response_model=AgentRunResponse,
    summary="Run complete OccasionCart AI workflow",
)
def run_agent(
    payload: AgentRunRequest,
    db: Session = Depends(get_db),
) -> AgentRunResponse:
    try:
        result = run_full_agent(
            db,
            raw_prompt=payload.prompt,
            create_cart=payload.create_cart,
        )

    except AIConfigurationError:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "AI_NOT_CONFIGURED",
                "message": "AI model is not configured.",
            },
        )

    except IntentParsingError:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "INTENT_PARSING_FAILED",
                "message": (
                    "Unable to understand request."
                ),
            },
        )

    intent = result["intent"]

    return AgentRunResponse(
        stage=result.get(
            "stage",
            "COMPLETED",
        ),
        raw_prompt=payload.prompt,
        intent=intent,
        plan=result.get("plan"),
        cart=result.get("cart"),
        message=result.get(
            "response_message",
            "Agent workflow completed.",
        ),
    )
