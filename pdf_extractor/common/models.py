from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ExtractionConfig:
    id: Optional[int]
    name: str
    description: str
    elements: Dict[str, str]  # element_name -> regex_pattern
    created_at: Optional[str] = None


@dataclass
class ExtractionResult:
    id: Optional[int]
    config_id: int
    filename: str
    extracted_data: Dict[str, str]  # element_name -> extracted_value
    extraction_status: str  # 'success', 'partial', 'failed'
    error_message: Optional[str] = None
    created_at: Optional[str] = None
