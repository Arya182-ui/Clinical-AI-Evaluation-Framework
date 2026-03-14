from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

class Entity(BaseModel):
    text: str = Field(..., description="The context text snippet")
    entity: str
    entity_type: str
    assertion: str
    temporality: str
    subject: str
    heading: Optional[str] = None
    metadata_from_qa: Dict[str, Any] = Field(default_factory=dict)

class EvaluationResult(BaseModel):
    is_type_correct: bool
    is_assertion_correct: bool
    is_temporality_correct: bool
    is_subject_correct: bool
    explanation: Optional[str] = None
    
    # Corrections (optional, useful for debugging)
    corrected_type: Optional[str] = None
    corrected_assertion: Optional[str] = None
    corrected_temporality: Optional[str] = None
    corrected_subject: Optional[str] = None

class FileReport(BaseModel):
    file_name: str
    # Maps Category Name -> Error Rate (0.0 - 1.0)
    entity_type_error_rate: Dict[str, float] = Field(default_factory=dict)
    assertion_error_rate: Dict[str, float] = Field(default_factory=dict)
    temporality_error_rate: Dict[str, float] = Field(default_factory=dict)
    subject_error_rate: Dict[str, float] = Field(default_factory=dict)
    
    event_date_accuracy: float = 0.0
    attribute_completeness: float = 0.0
