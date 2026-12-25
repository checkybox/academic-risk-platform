"""Typed API request/response contracts (OpenAPI 3.1.1 / FR-001 to FR-005)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    """Reject unknown client fields (prevents forged owner_account_id injection, NFR-001)."""

    model_config = ConfigDict(extra="forbid")


class HealthResponse(BaseModel):
    status: Literal["ok"]
    database_role: str
    rls_enforced: bool
    model_manifest_enabled: bool


class NoticeResponse(BaseModel):
    notice_version: str
    title: str
    summary: str
    non_diagnostic_statement: str
    collected_fields: list[str]
    voluntary_participation: str


class RegisterRequest(StrictModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=10, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
            raise ValueError("Enter a valid email address.")
        return cleaned


class LoginRequest(StrictModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


class AccountResponse(BaseModel):
    account_id: UUID
    email: str
    display_name: str


class ObservationCreateRequest(StrictModel):
    schema_version: str = Field(..., description="Supported observation schema version (e.g. 1.0).")
    notice_version: str = Field(
        ...,
        description="Version of the purpose and non-diagnostic notice acknowledged by the student.",
    )
    observation_date: date = Field(..., description="ISO-8601 date of the workload observation.")
    study_hours_7d: Decimal | None = Field(
        default=None,
        ge=Decimal(0),
        le=Decimal(168),
        decimal_places=2,
        description="Optional study hours over past 7 days (0 to 168). Null means Not provided, distinct from 0.",
    )
    deadlines_14d: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Optional known upcoming deadlines over next 14 days (0 to 100, whole number). Null means Not provided.",
    )

    @field_validator("deadlines_14d", mode="before")
    @classmethod
    def reject_boolean_or_float_deadlines(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, (bool, float)):
            raise ValueError("deadlines_14d must be a whole integer between 0 and 100 or null.")
        return value


class ObservationRevisionCreateRequest(StrictModel):
    schema_version: str = Field(..., description="Supported observation schema version.")
    notice_version: str = Field(..., description="Acknowledged notice version.")
    observation_date: date
    study_hours_7d: Decimal | None = Field(
        default=None,
        ge=Decimal(0),
        le=Decimal(168),
        decimal_places=2,
    )
    deadlines_14d: int | None = Field(default=None, ge=0, le=100)

    @field_validator("deadlines_14d", mode="before")
    @classmethod
    def reject_boolean_or_float_deadlines(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, (bool, float)):
            raise ValueError("deadlines_14d must be a whole integer between 0 and 100 or null.")
        return value


class ObservationRevisionResponse(BaseModel):
    observation_id: UUID
    revision_id: UUID
    revision_number: int
    owner_account_id: UUID
    schema_version: str
    notice_version: str
    observation_date: date
    study_hours_7d: float | None
    deadlines_14d: int | None
    recorded_at: datetime
    available_at: datetime
    idempotent_replay: bool = False


class HistoryPageResponse(BaseModel):
    items: list[ObservationRevisionResponse]
    total_count: int
    limit: int
    offset: int
    has_more: bool
    empty_state_message: str | None = None


class EstimateResponse(BaseModel):
    estimate_id: UUID
    observation_id: UUID
    revision_id: UUID
    snapshot_id: UUID | None
    result_state: Literal["model_unavailable", "insufficient_data", "available"]
    explanation_state: Literal["unavailable", "available", "failed"]
    numeric_score: float | None
    contributions: dict[str, float] | None
    model_manifest_version: str | None
    message: str
    non_diagnostic_disclaimer: str
    created_at: datetime


class DataRequestCreateRequest(StrictModel):
    request_type: Literal["export", "deletion"]
    acknowledged_scope: bool = Field(
        ...,
        description="Student confirmed the scope and understands pending is distinct from completed.",
    )


class DataRequestResponse(BaseModel):
    request_id: UUID
    owner_account_id: UUID
    request_type: Literal["export", "deletion"]
    status: Literal["pending", "completed", "failed"]
    scope_summary: str
    created_at: datetime
