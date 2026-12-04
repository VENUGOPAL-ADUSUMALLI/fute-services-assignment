"""Pydantic schema for OpenAI Structured Outputs. Strict mode: every field required, enum-constrained."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

DepartmentName = Literal["MARKETING", "SALES"]


class AffectedDepartment(BaseModel):
    department: DepartmentName
    impact_description: str = Field(description="How this department is affected.")
    suggested_action: str = Field(description="Short concrete action for the department.")
    is_inferred: bool = Field(description="True when the impact is inferred rather than stated in the documents.")
    is_uncertain: bool = Field(description="True when the impact is speculative or low confidence.")


class DetectedChange(BaseModel):
    field_name: str = Field(description="Short label of the attribute that changed, e.g. 'Entrance facade'.")
    old_value: Optional[str] = Field(description="Value in the old document, null if the field was added.")
    new_value: Optional[str] = Field(description="Value in the new document, null if the field was removed.")
    old_evidence: Optional[str] = Field(description="Exact verbatim sentence from the OLD document, null if added.")
    new_evidence: Optional[str] = Field(description="Exact verbatim sentence from the NEW document, null if removed.")
    suggested_action: str = Field(description="Short overall suggested action.")
    affected_departments: list[AffectedDepartment]


class ComparisonResult(BaseModel):
    changes: list[DetectedChange]
