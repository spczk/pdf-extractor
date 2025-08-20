"""
Data models for PDF extraction configurations and results.

This module defines the core data structures used throughout the PDF extraction
system to represent configurations and extraction results.
"""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ExtractionConfig:
    """
    Configuration for PDF data extraction.
    
    Defines the structure and rules for extracting specific data elements
    from PDF documents using regex patterns.
    
    Attributes:
        id: Unique identifier for the configuration (None for new configs)
        name: Human-readable name for the configuration
        description: Detailed description of the configuration purpose
        elements: Dictionary mapping element names to their regex patterns
        created_at: Timestamp when the configuration was created
    """
    id: Optional[int]
    name: str
    description: str
    elements: Dict[str, str]  # element_name -> regex_pattern
    created_at: Optional[str] = None


@dataclass
class ExtractionResult:
    """
    Result of a PDF data extraction operation.
    
    Contains the extracted data, metadata, and any errors that occurred
    during the extraction process.
    
    Attributes:
        id: Unique identifier for the result (None for new results)
        config_id: ID of the configuration used for extraction
        filename: Name of the processed PDF file
        extracted_data: Dictionary of extracted values by element name
        extraction_status: Status of extraction ('success', 'partial', 'failed')
        error_message: Error details if extraction failed
        created_at: Timestamp when the extraction was performed
    """
    id: Optional[int]
    config_id: int
    filename: str
    extracted_data: Dict[str, str]  # element_name -> extracted_value
    extraction_status: str  # 'success', 'partial', 'failed'
    error_message: Optional[str] = None
    created_at: Optional[str] = None
