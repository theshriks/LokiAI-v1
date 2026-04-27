from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class UserSettingsUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_inference_max_tokens: int | None = Field(default=None, ge=1, le=4096)
    default_inference_temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    default_inference_top_p: float | None = Field(default=None, gt=0.0, le=1.0)
    default_evaluation_type: str | None = Field(default=None, max_length=100)

    @field_validator("default_evaluation_type", mode="before")
    @classmethod
    def validate_default_evaluation_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("default_evaluation_type cannot be blank. Use null to clear it.")
        return normalized

    @model_validator(mode="after")
    def validate_non_empty_update(self) -> "UserSettingsUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one settings field must be provided.")
        return self


class UserSettingsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    default_inference_max_tokens: int
    default_inference_temperature: float
    default_inference_top_p: float
    default_evaluation_type: str | None = None
    updated_at: str | None = None
