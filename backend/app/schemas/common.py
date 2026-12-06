"""Common, reusable response schemas (Pydantic v2)."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response body for the basic health endpoint."""

    status: str
    service: str
    environment: str


class DBHealthResponse(BaseModel):
    """Response body for the database health endpoint."""

    status: str
    database: str


class MessageResponse(BaseModel):
    """Generic simple message response."""

    message: str
