from __future__ import annotations

import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from app.ai.prompts import INTENT_SYSTEM_PROMPT
from app.ai.schemas import ShoppingIntent


class AIConfigurationError(Exception):
    pass


class IntentParsingError(Exception):
    pass


def _get_model():
    load_dotenv()

    model_name = os.getenv(
        "AI_MODEL",
        "google_genai:gemini-3.7-flash",
    )

    if model_name.startswith("google_genai:"):
        if not os.getenv("GOOGLE_API_KEY"):
            raise AIConfigurationError(
                "GOOGLE_API_KEY is not configured."
            )

    try:
        return init_chat_model(
            model_name,
            timeout=60,
            max_retries=3,
        )
    except Exception as exc:
        raise AIConfigurationError(
            "Unable to initialize configured AI model."
        ) from exc

def parse_shopping_intent(
    raw_prompt: str,
) -> ShoppingIntent:
    prompt = raw_prompt.strip()

    if not prompt:
        raise IntentParsingError(
            "Shopping prompt cannot be empty."
        )

    model = _get_model()

    structured_model = model.with_structured_output(
        ShoppingIntent
    )

    try:
        result = structured_model.invoke(
            [
                {
                    "role": "system",
                    "content": INTENT_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ]
        )

    except Exception as exc:
        raise IntentParsingError(
            "Unable to parse shopping intent."
        ) from exc

    if isinstance(result, ShoppingIntent):
        return result

    try:
        return ShoppingIntent.model_validate(
            result
        )
    except Exception as exc:
        raise IntentParsingError(
            "AI returned an invalid shopping intent."
        ) from exc