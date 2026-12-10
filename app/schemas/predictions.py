"""Validated customer inputs and documented inference responses."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.components.schema import BOUNDS, CODED


class Customer(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)

    Gender: Literal["Female", "Male"]
    Age: int = Field(ge=BOUNDS["Age"][0], le=BOUNDS["Age"][1])
    Driving_License: int = Field(ge=0, le=1)
    Region_Code: int = Field(ge=CODED["Region_Code"][0], le=CODED["Region_Code"][1])
    Previously_Insured: int = Field(ge=0, le=1)
    Vehicle_Age: Literal["< 1 Year", "1-2 Year", "> 2 Years"]
    Vehicle_Damage: Literal["No", "Yes"]
    Annual_Premium: float = Field(ge=BOUNDS["Annual_Premium"][0], le=BOUNDS["Annual_Premium"][1])
    Policy_Sales_Channel: int = Field(ge=CODED["Policy_Sales_Channel"][0], le=CODED["Policy_Sales_Channel"][1])
    Vintage: int = Field(ge=BOUNDS["Vintage"][0], le=BOUNDS["Vintage"][1])

    @field_validator("*", mode="before")
    @classmethod
    def reject_booleans(cls, value):
        if isinstance(value, bool):
            raise ValueError("Use a numeric code or category, not a boolean.")
        return value


class Factor(BaseModel):
    feature: str
    label: str
    value: int | float | str
    reference: int | float | str
    probability_delta: float


class Prediction(BaseModel):
    id: UUID
    predicted_class: Literal[0, 1]
    probability: float = Field(ge=0, le=1)
    model_version: str
    threshold: float
    timestamp: str
    source: Literal["individual", "batch", "demo"]
    batch_id: UUID | None = None
    row: int | None = None
    explanation: list[Factor] | None = None


class BatchResult(BaseModel):
    batch_id: UUID
    count: int
    predictions: list[Prediction]
