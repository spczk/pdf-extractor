import pypdf
import re
from typing import Dict, List, Tuple
from io import BytesIO
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFTextExtractor:
    @staticmethod
    def extract_text_from_pdf(pdf_content: bytes) -> str:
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
    def __init__(self):
        self.extraction_patterns = {}

    def add_extraction_pattern(self, element_name: str, pattern: str):
        try:
            compiled_pattern = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            self.extraction_patterns[element_name] = compiled_pattern
        except re.error as e:
            raise ValueError(f"Invalid regex pattern for {element_name}: {str(e)}")

    def extract_elements(
        self, text: str, elements_config: Dict[str, str]
    ) -> Tuple[Dict[str, str], List[str]]:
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
    def __init__(self):
        self.text_extractor = PDFTextExtractor()
        self.element_extractor = DataElementExtractor()

    def process_pdf(
        self, pdf_content: bytes, elements_config: Dict[str, str]
    ) -> Tuple[Dict[str, str], str, List[str]]:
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


# Example extraction configurations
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
