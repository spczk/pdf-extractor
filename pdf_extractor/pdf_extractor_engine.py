"""
Core PDF processing engine for data extraction.

This module provides the main functionality for extracting text from PDF files
and applying regex patterns to extract structured data elements.
"""

import pypdf
import re
from typing import Dict, List, Tuple
from io import BytesIO
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFTextExtractor:
    """
    Handles extraction of raw text content from PDF files.
    
    Uses PyPDF library to read PDF files and extract text from all pages.
    """
    
    @staticmethod
    def extract_text_from_pdf(pdf_content: bytes) -> str:
        """
        Extract text content from a PDF file.
        
        Args:
            pdf_content: Raw bytes of the PDF file
            
        Returns:
            str: Extracted text content from all pages
            
        Raises:
            Exception: If PDF reading or text extraction fails
        """
        try:
            pdf_reader = pypdf.PdfReader(BytesIO(pdf_content))
            text = ""

            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text() + "\n"

            return text.strip()

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise Exception(f"Failed to extract text from PDF: {str(e)}")


class DataElementExtractor:
    """
    Extracts structured data elements from text using regex patterns.
    
    Applies configurable regex patterns to extract specific data fields
    from unstructured text content.
    """
    
    def __init__(self):
        """Initialize the extractor with empty pattern storage."""
        self.extraction_patterns = {}

    def add_extraction_pattern(self, element_name: str, pattern: str):
        """
        Add a regex pattern for extracting a specific data element.
        
        Args:
            element_name: Name of the data element to extract
            pattern: Regex pattern for matching the element
            
        Raises:
            ValueError: If the regex pattern is invalid
        """
        try:
            compiled_pattern = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            self.extraction_patterns[element_name] = compiled_pattern
        except re.error as e:
            raise ValueError(f"Invalid regex pattern for {element_name}: {str(e)}")

    def extract_elements(
        self, text: str, elements_config: Dict[str, str]
    ) -> Tuple[Dict[str, str], List[str]]:
        """
        Extract data elements from text using configured patterns.
        
        Args:
            text: Text content to extract data from
            elements_config: Dictionary mapping element names to regex patterns
            
        Returns:
            Tuple containing:
                - Dictionary of extracted data (element_name -> value)
                - List of error messages for failed extractions
        """
        extracted_data = {}
        errors = []

        for element_name, pattern in elements_config.items():
            try:
                compiled_pattern = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
                match = compiled_pattern.search(text)

                if match:
                    # If the pattern has a capturing group, use it; otherwise use the whole match
                    if match.groups():
                        extracted_data[element_name] = match.group(1).strip()
                    else:
                        extracted_data[element_name] = match.group(0).strip()
                else:
                    extracted_data[element_name] = ""
                    errors.append(
                        f"No match found for element '{element_name}' with pattern '{pattern}'"
                    )

            except re.error as e:
                errors.append(f"Invalid regex pattern for '{element_name}': {str(e)}")
                extracted_data[element_name] = ""
            except Exception as e:
                errors.append(f"Error extracting '{element_name}': {str(e)}")
                extracted_data[element_name] = ""

        return extracted_data, errors


class PDFProcessor:
    """
    Main processor that orchestrates PDF text extraction and data parsing.
    
    Combines PDFTextExtractor and DataElementExtractor to provide a complete
    PDF processing pipeline from raw file to structured data.
    """
    
    def __init__(self):
        """Initialize the processor with text and element extractors."""
        self.text_extractor = PDFTextExtractor()
        self.element_extractor = DataElementExtractor()

    def process_pdf(
        self, pdf_content: bytes, elements_config: Dict[str, str]
    ) -> Tuple[Dict[str, str], str, List[str]]:
        """
        Process a PDF file and extract structured data elements.
        
        Args:
            pdf_content: Raw bytes of the PDF file
            elements_config: Dictionary mapping element names to regex patterns
            
        Returns:
            Tuple containing:
                - Dictionary of extracted data (element_name -> value)
                - Raw text extracted from the PDF
                - List of error messages
        """
        try:
            # Extract text from PDF
            extracted_text = self.text_extractor.extract_text_from_pdf(pdf_content)

            if not extracted_text.strip():
                return {}, "", ["No text could be extracted from the PDF"]

            # Extract data elements using configured patterns
            extracted_data, errors = self.element_extractor.extract_elements(
                extracted_text, elements_config
            )

            return extracted_data, extracted_text, errors

        except Exception as e:
            logger.error(f"Error processing PDF: {str(e)}")
            return {}, "", [f"Failed to process PDF: {str(e)}"]


# Default extraction configurations for common document types
DEFAULT_EXTRACTION_CONFIGS = {
    "Insurance Claim Form": {
        "customer_name": r"(?:Customer Name|Name|Policyholder):\s*([A-Za-z\s]+)",
        "policy_number": r"(?:Policy Number|Policy No\.?):\s*([A-Z0-9\-]+)",
        "claim_number": r"(?:Claim Number|Claim No\.?):\s*([A-Z0-9\-]+)",
        "incident_date": r"(?:Incident Date|Date of Loss|Date):\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
    },
    "Bank Statement": {
        "account_holder": r"(?:Account Holder|Account Name):\s*([A-Za-z\s]+)",
        "account_number": r"(?:Account Number|Acc\.? No\.?):\s*([0-9\-]+)",
        "statement_period": r"(?:Statement Period|Period):\s*([A-Za-z0-9\s\-\/]+)",
        "branch_name": r"(?:Branch|Branch Name):\s*([A-Za-z\s]+)",
    },
    "Invoice": {
        "invoice_number": r"(?:Invoice Number|Invoice No\.?):\s*([A-Z0-9\-]+)",
        "customer_name": r"(?:Bill To|Customer|To):\s*([A-Za-z\s&,\.]+)",
        "invoice_date": r"(?:Invoice Date|Date):\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
        "total_amount": r"(?:Total|Amount Due|Grand Total):\s*\$?([0-9,]+\.?\d*)",
    },
}
