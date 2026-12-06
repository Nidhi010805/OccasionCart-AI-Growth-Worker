from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.shopping_session import SessionStatus


EventTime = Literal[
    "morning",
    "afternoon",
    "evening",
    "night",
]

ALLOWED_PRIORITY_CATEGORIES = {
    "JEWELLERY",
    "FOOTWEAR",
    "CLUTCH",
    "MAKEUP",
    "ACCESSORY",
    "OUTFIT",
}


class ShoppingSessionCreate(BaseModel):
    raw_user_prompt: str | None = None

    budget_paise: int = Field(
        ...,
        gt=0,
        description="Total shopping budget in integer paise.",
    )

    occasion: str | None = None

    event_time: EventTime | None = None

    style_preferences: list[str] = Field(default_factory=list)

    priority_categories: list[str] = Field(default_factory=list)

    existing_outfit_type: str | None = None

    existing_outfit_color: str | None = None

    outfit_image_url: str | None = None

    @field_validator("raw_user_prompt")
    @classmethod
    def normalize_prompt(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            return None

        return value

    @field_validator(
        "occasion",
        "existing_outfit_type",
        "existing_outfit_color",
    )
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None

    @field_validator("style_preferences")
    @classmethod
    def normalize_styles(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []

        for value in values:
            cleaned = value.strip().lower()

            if cleaned and cleaned not in normalized:
                normalized.append(cleaned)

        return normalized

    @field_validator("priority_categories")
    @classmethod
    def validate_priority_categories(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []

        for value in values:
            category = value.strip().upper()

            if category not in ALLOWED_PRIORITY_CATEGORIES:
                raise ValueError(
                    f"Invalid priority category: {value}. "
                    f"Allowed categories: "
                    f"{', '.join(sorted(ALLOWED_PRIORITY_CATEGORIES))}"
                )

            if category not in normalized:
                normalized.append(category)

        return normalized


class ShoppingSessionUpdate(BaseModel):
    raw_user_prompt: str | None = None

    budget_paise: int | None = Field(
        default=None,
        gt=0,
    )

    occasion: str | None = None

    event_time: EventTime | None = None

    style_preferences: list[str] | None = None

    priority_categories: list[str] | None = None

    existing_outfit_type: str | None = None

    existing_outfit_color: str | None = None

    outfit_image_url: str | None = None

    @field_validator("raw_user_prompt")
    @classmethod
    def normalize_prompt(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        return value or None

    @field_validator("style_preferences")
    @classmethod
    def normalize_styles(
        cls,
        values: list[str] | None,
    ) -> list[str] | None:
        if values is None:
            return None

        normalized: list[str] = []

        for value in values:
            cleaned = value.strip().lower()

            if cleaned and cleaned not in normalized:
                normalized.append(cleaned)

        return normalized

    @field_validator("priority_categories")
    @classmethod
    def validate_priority_categories(
        cls,
        values: list[str] | None,
    ) -> list[str] | None:
        if values is None:
            return None

        normalized: list[str] = []

        for value in values:
            category = value.strip().upper()

            if category not in ALLOWED_PRIORITY_CATEGORIES:
                raise ValueError(
                    f"Invalid priority category: {value}. "
                    f"Allowed categories: "
                    f"{', '.join(sorted(ALLOWED_PRIORITY_CATEGORIES))}"
                )

            if category not in normalized:
                normalized.append(category)

        return normalized


class ShoppingSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID

    raw_user_prompt: str | None

    budget_paise: int

    occasion: str | None

    event_time: str | None

    style_preferences: list[str]

    priority_categories: list[str]

    existing_outfit_type: str | None

    existing_outfit_color: str | None

    outfit_image_url: str | None

    status: SessionStatus

    created_at: datetime

    updated_at: datetime