"""
Core PDF processing engine for data extraction.

This module provides the main functionality for extracting structured fields from PDF files
using PyMuPDF's layout analysis capabilities instead of regex patterns.
"""

import re
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass

import fitz  # PyMuPDF
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TextBlock:
    """Represents a text block with positional and formatting information."""
    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    font_size: float
    font_flags: int
    page_num: int


@dataclass
class FieldDefinition:
    """Defines a field to extract from PDF documents."""
    name: str
    label_keywords: List[str]  # Keywords that typically precede the field value
    data_type: str  # 'text', 'number', 'date'
    position_hint: Optional[str] = None  # 'right', 'below', 'same_line'
    form_field_names: Optional[List[str]] = None  # Specific form field names to look for


class PDFFieldExtractor:
    """
    Extracts structured fields from PDF files using layout analysis and form fields.
    
    Uses PyMuPDF's detailed text extraction to identify fields based on
    their position, formatting, and relationship to labels, as well as
    extracting data from interactive form fields. Includes precise word-level
    positioning analysis for accurate label-to-value mapping.
    """
    
    def extract_form_fields(self, pdf_content: bytes) -> Dict[str, str]:
        """
        Extract data from PDF form fields (fillable forms).
        
        Args:
            pdf_content: Raw bytes of the PDF file
            
        Returns:
            Dictionary mapping form field names to their values
            
        Raises:
            Exception: If PDF reading fails
        """
        try:
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            form_data = {}
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                widgets = page.widgets()
                
                for widget in widgets:
                    field_name = widget.field_name
                    field_value = widget.field_value
                    
                    if field_name and field_value:
                        form_data[field_name] = str(field_value).strip()
            
            pdf_document.close()
            return form_data
            
        except Exception as e:
            logger.error(f"Error extracting form fields from PDF: {str(e)}")
            raise Exception(f"Failed to extract form fields from PDF: {str(e)}")
    
    def find_value_near_label(self, page, label_text: str, tolerance: float = 5.0) -> Optional[str]:
        """
        Finds a label on the page and returns the text of the nearest text block
        to its right, within a certain vertical tolerance.
        
        This method provides precise positional analysis using word-level coordinates
        for accurate label-to-value mapping in form-like documents.
        
        Args:
            page: PyMuPDF page object
            label_text: Text of the label to search for (supports regex)
            tolerance: Vertical alignment tolerance in points (default: 5.0)
            
        Returns:
            The text of the value found near the label, or None if not found
        """
        try:
            # Get all text on the page as a list of words with coordinates
            words = page.get_text("words")
            
            # Find all occurrences of the label text
            # This handles cases where the label is split into multiple words
            label_instances = []
            label_words = label_text.split()
            
            # More flexible matching - handle labels that might include punctuation
            for i in range(len(words)):
                # Try matching starting from each word position
                matched_words = 0
                current_text = ""
                
                for j in range(i, min(i + len(label_words) + 2, len(words))):  # Allow for punctuation
                    word_text = words[j][4]
                    if current_text:
                        current_text += " " + word_text
                    else:
                        current_text = word_text
                    
                    # Remove punctuation for matching
                    clean_text = current_text.replace(":", "").replace(".", "").strip()
                    
                    # Check if we have a match
                    if re.fullmatch(label_text, clean_text, re.IGNORECASE):
                        # Found a match! Create bounding box
                        label_bbox = fitz.Rect(words[i][:4])
                        for k in range(i + 1, j + 1):
                            label_bbox.include_rect(fitz.Rect(words[k][:4]))
                        label_instances.append(label_bbox)
                        break

            if not label_instances:
                logger.debug(f"Label '{label_text}' not found on page")
                return None
            
            # For simplicity, use the first found instance of the label
            label_bbox = label_instances[0]
            
            # Find all words to the right of the label that are vertically aligned
            right_aligned_words = []
            
            for word in words:
                word_bbox = fitz.Rect(word[:4])
                word_text = word[4]
                
                # Skip words that are part of the label itself
                if label_bbox.intersects(word_bbox):
                    continue

                # Check if the word is to the right and vertically aligned
                if word_bbox[0] > label_bbox[2] and abs(word_bbox.y0 - label_bbox.y0) < tolerance:
                    distance = word_bbox[0] - label_bbox[2]  # Horizontal distance
                    right_aligned_words.append((distance, word_text, word_bbox))
            
            if not right_aligned_words:
                return None
                
            # Sort by distance from label
            right_aligned_words.sort(key=lambda x: x[0])
            
            # Collect consecutive words that form the complete value
            value_words = []
            
            # Filter out separator words first
            filtered_words = []
            for distance, word_text, word_bbox in right_aligned_words:
                if not (word_text in [':', ':', '.', '-'] or word_text.endswith(':')):
                    filtered_words.append((distance, word_text, word_bbox))
            
            if not filtered_words:
                return None
            
            # Start with the first non-separator word
            value_words = [filtered_words[0][1]]
            last_end_x = filtered_words[0][2][2]
            
            # Add subsequent words if they're close enough
            for i in range(1, len(filtered_words)):
                distance, word_text, word_bbox = filtered_words[i]
                
                # Check if this word is close to the previous word (forms continuous text)
                gap = word_bbox[0] - last_end_x
                if gap < 20:  # Words are close together
                    value_words.append(word_text)
                    last_end_x = word_bbox[2]
                else:
                    # Large gap indicates separate field/content
                    break
            
            return " ".join(value_words) if value_words else None

        except Exception as e:
            logger.error(f"Error in find_value_near_label: {str(e)}")
            return None
    
    def find_value_below_label(self, page, label_text: str, tolerance: float = 20.0) -> Optional[str]:
        """
        Finds a label on the page and returns the text of the nearest text block
        below it, within a certain horizontal tolerance.
        
        Args:
            page: PyMuPDF page object
            label_text: Text of the label to search for (supports regex)
            tolerance: Horizontal alignment tolerance in points (default: 20.0)
            
        Returns:
            The text of the value found below the label, or None if not found
        """
        try:
            words = page.get_text("words")
            
            # Find the label
            label_instances = []
            label_words = label_text.split()
            
            for i in range(len(words) - len(label_words) + 1):
                sequence = " ".join([words[j][4] for j in range(i, i + len(label_words))])
                if re.fullmatch(label_text, sequence, re.IGNORECASE):
                    label_bbox = fitz.Rect(words[i][:4])
                    for j in range(i + 1, i + len(label_words)):
                        label_bbox.include_rect(fitz.Rect(words[j][:4]))
                    label_instances.append(label_bbox)

            if not label_instances:
                return None
            
            label_bbox = label_instances[0]
            
            # Find all words below the label that are horizontally aligned
            below_aligned_words = []
            
            for word in words:
                word_bbox = fitz.Rect(word[:4])
                word_text = word[4]
                
                # Skip words that are part of the label itself
                if label_bbox.intersects(word_bbox):
                    continue

                # Check if the word is below and horizontally aligned
                if (word_bbox.y0 > label_bbox.y1 and 
                    abs(word_bbox.x0 - label_bbox.x0) < tolerance):
                    distance = word_bbox.y0 - label_bbox.y1  # Vertical distance
                    below_aligned_words.append((distance, word_text, word_bbox))
            
            if not below_aligned_words:
                return None
                
            # Sort by distance from label
            below_aligned_words.sort(key=lambda x: x[0])
            
            # For below positioning, typically we want words on the same line
            # Get the first line of words below the label
            if below_aligned_words:
                first_line_y = below_aligned_words[0][2].y0
                first_line_words = []
                
                for distance, word_text, word_bbox in below_aligned_words:
                    # Include words on the same horizontal line (within tolerance)
                    if abs(word_bbox.y0 - first_line_y) < 5:
                        first_line_words.append((word_bbox.x0, word_text))
                
                # Sort by x position and join
                first_line_words.sort(key=lambda x: x[0])
                return " ".join([word for _, word in first_line_words])
                        
            return None

        except Exception as e:
            logger.error(f"Error in find_value_below_label: {str(e)}")
            return None
    
    def extract_text_blocks(self, pdf_content: bytes) -> List[TextBlock]:
        """
        Extract text blocks with positional and formatting information.
        
        Args:
            pdf_content: Raw bytes of the PDF file
            
        Returns:
            List of TextBlock objects containing text and metadata
            
        Raises:
            Exception: If PDF reading or text extraction fails
        """
        try:
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            text_blocks = []

            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                blocks = page.get_text("dict")
                
                for block in blocks["blocks"]:
                    if "lines" in block:
                        for line in block["lines"]:
                            for span in line["spans"]:
                                text = span["text"].strip()
                                if text:
                                    text_blocks.append(TextBlock(
                                        text=text,
                                        bbox=(span["bbox"][0], span["bbox"][1], 
                                              span["bbox"][2], span["bbox"][3]),
                                        font_size=span["size"],
                                        font_flags=span["flags"],
                                        page_num=page_num
                                    ))

            pdf_document.close()
            return text_blocks

        except Exception as e:
            logger.error(f"Error extracting text blocks from PDF: {str(e)}")
            raise Exception(f"Failed to extract text blocks from PDF: {str(e)}")
    
    def find_field_value(self, text_blocks: List[TextBlock], field_def: FieldDefinition, form_data: Dict[str, str] = None, pdf_content: bytes = None) -> Optional[str]:
        """
        Find the value for a specific field based on its definition.
        
        Args:
            text_blocks: List of text blocks from the PDF
            field_def: Definition of the field to extract
            form_data: Optional dictionary of form field data
            pdf_content: Optional PDF content for precise positioning analysis
            
        Returns:
            Extracted field value or None if not found
        """
        # First, try to find the value in form fields if form field names are specified
        if form_data and field_def.form_field_names:
            for form_field_name in field_def.form_field_names:
                # Try exact match
                if form_field_name in form_data:
                    value = form_data[form_field_name]
                    if value:
                        return self._clean_field_value(value, field_def.data_type)
                
                # Try partial match (case-insensitive)
                for field_name, field_value in form_data.items():
                    if form_field_name.lower() in field_name.lower() or field_name.lower() in form_field_name.lower():
                        if field_value:
                            return self._clean_field_value(field_value, field_def.data_type)
        
        # If PDF content is available, use precise positioning analysis
        if pdf_content:
            try:
                pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
                
                for page_num in range(pdf_document.page_count):
                    page = pdf_document[page_num]
                    
                    # Try each keyword with precise positioning
                    for keyword in field_def.label_keywords:
                        value = None
                        
                        # Use different methods based on position hint
                        if field_def.position_hint == "below":
                            value = self.find_value_below_label(page, keyword)
                        else:  # Default to "right" or no hint
                            value = self.find_value_near_label(page, keyword)
                        
                        if value:
                            pdf_document.close()
                            return self._clean_field_value(value, field_def.data_type)
                
                pdf_document.close()
            except Exception as e:
                logger.error(f"Error in precise positioning analysis: {str(e)}")
        
        # Fallback to original text block search if precise positioning fails
        for i, block in enumerate(text_blocks):
            # Check if this block contains a label keyword
            for keyword in field_def.label_keywords:
                if keyword.lower() in block.text.lower():
                    # Found a label, now look for the value
                    
                    # Check if value is on the same line (after a colon)
                    if ":" in block.text:
                        parts = block.text.split(":", 1)
                        if len(parts) > 1:
                            value = parts[1].strip()
                            if value:
                                return value
                    
                    # Look for value in nearby blocks
                    candidates = []
                    
                    # Check blocks to the right on the same line
                    for j in range(i + 1, min(i + 5, len(text_blocks))):
                        next_block = text_blocks[j]
                        if (abs(next_block.bbox[1] - block.bbox[1]) < 5 and  # Same line
                            next_block.bbox[0] > block.bbox[2]):  # To the right
                            candidates.append((next_block.text, 'right'))
                    
                    # Check blocks below
                    for j in range(i + 1, min(i + 10, len(text_blocks))):
                        next_block = text_blocks[j]
                        if (next_block.bbox[1] > block.bbox[3] and  # Below
                            abs(next_block.bbox[0] - block.bbox[0]) < 20):  # Similar x position
                            candidates.append((next_block.text, 'below'))
                    
                    # Return the first suitable candidate
                    for candidate_text, position in candidates:
                        candidate_text = candidate_text.strip()
                        if candidate_text and not any(kw.lower() in candidate_text.lower() 
                                                     for kw in field_def.label_keywords):
                            return self._clean_field_value(candidate_text, field_def.data_type)
        
        return None
    
    def _clean_field_value(self, value: str, data_type: str) -> str:
        """Clean and format the extracted field value based on its data type."""
        value = value.strip()
        
        if data_type == 'number':
            # Extract numbers, preserving decimals and commas
            import re
            match = re.search(r'[\d,]+\.?\d*', value)
            return match.group() if match else value
        elif data_type == 'date':
            # Extract date patterns
            import re
            date_pattern = r'\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}'
            match = re.search(date_pattern, value)
            return match.group() if match else value
        else:
            # For text, remove common separators at the end
            return value.rstrip(':').strip()


class PDFTextExtractor:
    """
    Legacy text extractor for backward compatibility.
    
    Provides simple text extraction functionality.
    """
    
    @staticmethod
    def extract_text_from_pdf(pdf_content: bytes) -> str:
        """
        Extract plain text content from a PDF file.
        
        Args:
            pdf_content: Raw bytes of the PDF file
            
        Returns:
            str: Extracted text content from all pages
            
        Raises:
            Exception: If PDF reading or text extraction fails
        """
        try:
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            text = ""

            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                text += page.get_text() + "\n"

            pdf_document.close()
            return text.strip()

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise Exception(f"Failed to extract text from PDF: {str(e)}")


class DataElementExtractor:
    """
    Extracts structured data elements using field-based layout analysis.
    
    Uses field definitions to identify and extract values based on their
    position relative to labels rather than regex patterns.
    """
    
    def __init__(self):
        """Initialize the extractor with field extractor."""
        self.field_extractor = PDFFieldExtractor()

    def extract_elements(
        self, text_blocks: List[TextBlock], elements_config: Dict[str, Dict[str, Any]], form_data: Dict[str, str] = None, pdf_content: bytes = None
    ) -> Tuple[Dict[str, str], List[str]]:
        """
        Extract data elements using field definitions.
        
        Args:
            text_blocks: List of text blocks from PDF with positional information
            elements_config: Dictionary mapping element names to field configurations
            form_data: Optional dictionary of form field data
            pdf_content: Optional PDF content for precise positioning analysis
            
        Returns:
            Tuple containing:
                - Dictionary of extracted data (element_name -> value)
                - List of error messages for failed extractions
        """
        extracted_data = {}
        errors = []

        for element_name, field_config in elements_config.items():
            try:
                field_def = FieldDefinition(
                    name=element_name,
                    label_keywords=field_config.get('keywords', [element_name.replace('_', ' ')]),
                    data_type=field_config.get('data_type', 'text'),
                    position_hint=field_config.get('position_hint'),
                    form_field_names=field_config.get('form_field_names')
                )
                
                value = self.field_extractor.find_field_value(text_blocks, field_def, form_data, pdf_content)
                
                if value:
                    extracted_data[element_name] = value
                else:
                    extracted_data[element_name] = ""
                    error_msg = f"No value found for field '{element_name}'"
                    if field_def.form_field_names:
                        error_msg += f" with form fields {field_def.form_field_names} or"
                    error_msg += f" keywords {field_def.label_keywords}"
                    errors.append(error_msg)

            except Exception as e:
                errors.append(f"Error extracting field '{element_name}': {str(e)}")
                extracted_data[element_name] = ""

        return extracted_data, errors


class PDFProcessor:
    """
    Main processor that orchestrates PDF field extraction and data parsing.
    
    Combines PDFFieldExtractor and DataElementExtractor to provide a complete
    PDF processing pipeline from raw file to structured data using layout analysis.
    """
    
    def __init__(self):
        """Initialize the processor with field and element extractors."""
        self.field_extractor = PDFFieldExtractor()
        self.element_extractor = DataElementExtractor()
        self.text_extractor = PDFTextExtractor()  # For backward compatibility

    def process_pdf(
        self, pdf_content: bytes, elements_config: Dict[str, Any]
    ) -> Tuple[Dict[str, str], str, List[str]]:
        """
        Process a PDF file and extract structured data elements using field analysis and form fields.
        
        Args:
            pdf_content: Raw bytes of the PDF file
            elements_config: Dictionary mapping element names to field configurations
                           Can contain either old regex patterns (str) or new field configs (dict)
            
        Returns:
            Tuple containing:
                - Dictionary of extracted data (element_name -> value)
                - Raw text extracted from the PDF (for display)
                - List of error messages
        """
        try:
            # Extract form fields first (for fillable PDFs)
            form_data = self.field_extractor.extract_form_fields(pdf_content)
            logger.info(f"Found {len(form_data)} form fields in PDF")
            
            # Extract structured text blocks with positional information
            text_blocks = self.field_extractor.extract_text_blocks(pdf_content)
            
            # Also extract plain text for display purposes
            extracted_text = self.text_extractor.extract_text_from_pdf(pdf_content)
            
            # If we have form fields, add them to the display text
            if form_data:
                extracted_text += "\n\n=== FORM FIELDS ===\n"
                for field_name, field_value in form_data.items():
                    extracted_text += f"{field_name}: {field_value}\n"

            # Convert old regex-based config to field-based config if needed
            field_config = self._convert_config_format(elements_config)
            
            # Extract data elements using field definitions, form data, and precise positioning
            extracted_data, errors = self.element_extractor.extract_elements(
                text_blocks, field_config, form_data, pdf_content
            )

            return extracted_data, extracted_text, errors

        except Exception as e:
            logger.error(f"Error processing PDF: {str(e)}")
            return {}, "", [f"Failed to process PDF: {str(e)}"]
    
    def _convert_config_format(self, elements_config: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        Convert old regex-based configuration to new field-based configuration.
        
        Args:
            elements_config: Either old regex patterns or new field configurations
            
        Returns:
            Dictionary with field-based configuration format
        """
        field_config = {}
        
        for element_name, config in elements_config.items():
            if isinstance(config, str):
                # Old regex pattern - convert to field definition
                keywords = self._extract_keywords_from_regex(element_name, config)
                field_config[element_name] = {
                    'keywords': keywords,
                    'data_type': self._infer_data_type(element_name),
                    'position_hint': 'right'
                }
            else:
                # Already in new format
                field_config[element_name] = config
                
        return field_config
    
    def _extract_keywords_from_regex(self, element_name: str, regex_pattern: str) -> List[str]:
        """Extract likely keywords from a regex pattern."""
        keywords = []
        
        # Extract words from the pattern, focusing on literal text
        import re
        
        # Look for literal text in the pattern, keep phrases together
        literal_parts = re.findall(r'[A-Za-z\s]+', regex_pattern)
        for part in literal_parts:
            cleaned = part.strip()
            if cleaned and len(cleaned) > 2:
                # If it's a phrase (multiple words), keep it as one keyword
                if ' ' in cleaned:
                    keywords.append(cleaned)
                else:
                    # Single word, add if significant
                    if cleaned.lower() not in ['and', 'the', 'for', 'with', 'is', 'are', 'was']:
                        keywords.append(cleaned)
        
        # Add element name as fallback (convert underscore to space)
        if not keywords:
            keywords = [element_name.replace('_', ' ').title()]
        
        return keywords
    
    def _infer_data_type(self, element_name: str) -> str:
        """Infer data type from element name."""
        name_lower = element_name.lower()
        
        if 'date' in name_lower:
            return 'date'
        elif any(word in name_lower for word in ['amount', 'total', 'price', 'cost', 'fee', 'value']):
            return 'number'
        else:
            # Treat identifiers (policy_number, account_no, etc.) as text to preserve alphanumeric format
            return 'text'


# Default extraction configurations for common document types (field-based format)
DEFAULT_EXTRACTION_CONFIGS = {
    "Insurance Claim Form": {
        "customer_name": {
            "keywords": ["Customer Name", "Name", "Policyholder"],
            "data_type": "text",
            "position_hint": "right"
        },
        "policy_number": {
            "keywords": ["Policy Number", "Policy No"],
            "data_type": "text",
            "position_hint": "right"
        },
        "claim_number": {
            "keywords": ["Claim Number", "Claim No"],
            "data_type": "text",
            "position_hint": "right"
        },
        "incident_date": {
            "keywords": ["Incident Date", "Date of Loss", "Date"],
            "data_type": "date",
            "position_hint": "right"
        },
    },
    "Bank Statement": {
        "account_holder": {
            "keywords": ["Account Holder", "Account Name"],
            "data_type": "text",
            "position_hint": "right"
        },
        "account_number": {
            "keywords": ["Account Number", "Acc No"],
            "data_type": "number",
            "position_hint": "right"
        },
        "statement_period": {
            "keywords": ["Statement Period", "Period"],
            "data_type": "text",
            "position_hint": "right"
        },
        "branch_name": {
            "keywords": ["Branch", "Branch Name"],
            "data_type": "text",
            "position_hint": "right"
        },
    },
    "Invoice": {
        "invoice_number": {
            "keywords": ["Invoice Number", "Invoice No"],
            "data_type": "text",
            "position_hint": "right"
        },
        "customer_name": {
            "keywords": ["Bill To", "Customer", "To"],
            "data_type": "text",
            "position_hint": "right"
        },
        "invoice_date": {
            "keywords": ["Invoice Date", "Date"],
            "data_type": "date",
            "position_hint": "right"
        },
        "total_amount": {
            "keywords": ["Total", "Amount Due", "Grand Total"],
            "data_type": "number",
            "position_hint": "right"
        },
    },
}
