import pytest
import fitz
from unittest.mock import Mock, patch
import tempfile
import os

from pdf_extractor_engine import (
    PDFFieldExtractor,
    DataElementExtractor,
    PDFProcessor,
    TextBlock,
    FieldDefinition
)


class TestPDFFieldExtractor:
    """Tests for the enhanced PDF field extraction functionality."""

    def setup_method(self):
        self.extractor = PDFFieldExtractor()

    def create_test_pdf_with_text(self, text_data):
        """Helper to create a test PDF with specified text content."""
        doc = fitz.open()
        page = doc.new_page()
        
        for text, x, y in text_data:
            page.insert_text((x, y), text, fontsize=12)
        
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes

    def create_mock_form_pdf(self, form_fields):
        """Helper to create a mock PDF with form fields."""
        # Note: Creating actual form fields programmatically is complex with fitz
        # So we'll mock the form field extraction
        doc = fitz.open()
        page = doc.new_page()
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes

    def test_extract_text_blocks_simple(self):
        """Test extraction of text blocks from a simple PDF."""
        text_data = [
            ("Customer Name:", 100, 100),
            ("John Doe", 200, 100),
            ("Policy Number:", 100, 120),
            ("POL-123", 200, 120)
        ]
        pdf_content = self.create_test_pdf_with_text(text_data)
        
        text_blocks = self.extractor.extract_text_blocks(pdf_content)
        
        # Note: PyMuPDF may combine text on the same line, so check for content rather than exact count
        assert len(text_blocks) >= 3
        
        # Check that we have the expected content
        all_text = " ".join(block.text for block in text_blocks)
        assert "Customer Name" in all_text
        assert "John Doe" in all_text or "Customer Name: John Doe" in all_text
        assert "Policy" in all_text
        
        # Check that text blocks have proper metadata
        assert all(block.page_num == 0 for block in text_blocks)
        assert all(len(block.bbox) == 4 for block in text_blocks)

    def test_extract_text_blocks_empty_pdf(self):
        """Test extraction from an empty PDF."""
        doc = fitz.open()
        page = doc.new_page()  # Empty page
        pdf_bytes = doc.tobytes()
        doc.close()
        
        text_blocks = self.extractor.extract_text_blocks(pdf_bytes)
        assert len(text_blocks) == 0

    @patch('fitz.open')
    def test_extract_form_fields_success(self, mock_open):
        """Test successful form field extraction."""
        # Mock PDF document with form fields
        mock_doc = Mock()
        mock_page = Mock()
        mock_widget1 = Mock()
        mock_widget1.field_name = "customer_name"
        mock_widget1.field_value = "John Smith"
        
        mock_widget2 = Mock()
        mock_widget2.field_name = "policy_number"
        mock_widget2.field_value = "POL-456"
        
        mock_page.widgets.return_value = [mock_widget1, mock_widget2]
        mock_doc.page_count = 1
        mock_doc.__iter__ = Mock(return_value=iter([mock_page]))
        mock_doc.__getitem__ = Mock(return_value=mock_page)
        mock_open.return_value = mock_doc
        
        form_data = self.extractor.extract_form_fields(b"dummy_pdf_content")
        
        assert form_data["customer_name"] == "John Smith"
        assert form_data["policy_number"] == "POL-456"
        mock_doc.close.assert_called_once()

    @patch('fitz.open')
    def test_extract_form_fields_empty_fields(self, mock_open):
        """Test form field extraction with empty values."""
        mock_doc = Mock()
        mock_page = Mock()
        mock_widget = Mock()
        mock_widget.field_name = "empty_field"
        mock_widget.field_value = ""  # Empty value
        
        mock_page.widgets.return_value = [mock_widget]
        mock_doc.page_count = 1
        mock_doc.__iter__ = Mock(return_value=iter([mock_page]))
        mock_doc.__getitem__ = Mock(return_value=mock_page)
        mock_open.return_value = mock_doc
        
        form_data = self.extractor.extract_form_fields(b"dummy_pdf_content")
        
        # Empty fields should not be included
        assert len(form_data) == 0

    def test_find_field_value_with_form_data(self):
        """Test finding field values using form data."""
        form_data = {
            "customer_name": "Alice Johnson",
            "client_info": "Test Client"
        }
        
        text_blocks = []  # No text blocks needed for form data extraction
        
        field_def = FieldDefinition(
            name="customer",
            label_keywords=["Customer", "Name"],
            data_type="text",
            form_field_names=["customer_name"]
        )
        
        value = self.extractor.find_field_value(text_blocks, field_def, form_data)
        assert value == "Alice Johnson"

    def test_find_field_value_with_partial_match(self):
        """Test finding field values with partial form field name matching."""
        form_data = {
            "full_customer_name_field": "Bob Wilson"
        }
        
        text_blocks = []
        
        field_def = FieldDefinition(
            name="customer",
            label_keywords=["Customer"],
            data_type="text",
            form_field_names=["customer_name"]  # Should match partially
        )
        
        value = self.extractor.find_field_value(text_blocks, field_def, form_data)
        assert value == "Bob Wilson"

    def test_find_field_value_fallback_to_text(self):
        """Test fallback to text extraction when form fields are not found."""
        form_data = {}  # No form data
        
        text_blocks = [
            TextBlock("Customer Name:", (100, 100, 180, 115), 12, 0, 0),
            TextBlock("Charlie Brown", (200, 100, 280, 115), 12, 0, 0)
        ]
        
        field_def = FieldDefinition(
            name="customer",
            label_keywords=["Customer Name"],
            data_type="text",
            form_field_names=["customer_name"]  # Not found in form_data
        )
        
        value = self.extractor.find_field_value(text_blocks, field_def, form_data)
        assert value == "Charlie Brown"

    def test_clean_field_value_number(self):
        """Test field value cleaning for numbers."""
        cleaned = self.extractor._clean_field_value("$1,234.56 USD", "number")
        assert cleaned == "1,234.56"

    def test_clean_field_value_date(self):
        """Test field value cleaning for dates."""
        cleaned = self.extractor._clean_field_value("Date: 12/25/2023", "date")
        assert cleaned == "12/25/2023"

    def test_clean_field_value_text(self):
        """Test field value cleaning for text."""
        cleaned = self.extractor._clean_field_value("Name: John Doe", "text")
        assert cleaned == "Name: John Doe"


class TestEnhancedDataElementExtractor:
    """Tests for the enhanced DataElementExtractor with field support."""

    def setup_method(self):
        self.extractor = DataElementExtractor()

    def test_extract_elements_field_based_config(self):
        """Test extraction with field-based configuration."""
        text_blocks = [
            TextBlock("Customer Name:", (100, 100, 180, 115), 12, 0, 0),
            TextBlock("John Doe", (200, 100, 280, 115), 12, 0, 0),
            TextBlock("Policy:", (100, 120, 150, 135), 12, 0, 0),
            TextBlock("ABC123", (200, 120, 250, 135), 12, 0, 0)
        ]
        
        config = {
            "customer_name": {
                "keywords": ["Customer Name"],
                "data_type": "text",
                "position_hint": "right"
            },
            "policy_number": {
                "keywords": ["Policy"],
                "data_type": "text",
                "position_hint": "right"
            }
        }
        
        extracted_data, errors = self.extractor.extract_elements(text_blocks, config)
        
        assert extracted_data["customer_name"] == "John Doe"
        assert extracted_data["policy_number"] == "ABC123"
        assert len(errors) == 0

    def test_extract_elements_with_form_data(self):
        """Test extraction prioritizing form data over text content."""
        text_blocks = [
            TextBlock("Customer Name:", (100, 100, 180, 115), 12, 0, 0),
            TextBlock("Text Customer", (200, 100, 280, 115), 12, 0, 0)
        ]
        
        form_data = {
            "customer_name": "Form Customer"  # Should take priority
        }
        
        config = {
            "customer_name": {
                "keywords": ["Customer Name"],
                "data_type": "text",
                "form_field_names": ["customer_name"]
            }
        }
        
        extracted_data, errors = self.extractor.extract_elements(text_blocks, config, form_data)
        
        assert extracted_data["customer_name"] == "Form Customer"  # From form, not text
        assert len(errors) == 0

    def test_extract_elements_missing_field(self):
        """Test handling of missing fields."""
        text_blocks = []  # No text blocks
        form_data = {}   # No form data
        
        config = {
            "missing_field": {
                "keywords": ["Missing"],
                "data_type": "text"
            }
        }
        
        extracted_data, errors = self.extractor.extract_elements(text_blocks, config, form_data)
        
        assert extracted_data["missing_field"] == ""
        assert len(errors) == 1
        assert "No value found for field 'missing_field'" in errors[0]


class TestEnhancedPDFProcessor:
    """Tests for the enhanced PDFProcessor with form field support."""

    def setup_method(self):
        self.processor = PDFProcessor()

    def create_test_pdf(self, text_data):
        """Helper to create test PDF."""
        doc = fitz.open()
        page = doc.new_page()
        
        for text, x, y in text_data:
            page.insert_text((x, y), text, fontsize=12)
        
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes

    @patch.object(PDFFieldExtractor, 'extract_form_fields')
    def test_process_pdf_with_form_fields(self, mock_extract_form):
        """Test processing PDF with form fields."""
        # Mock form field extraction
        mock_extract_form.return_value = {
            "customer_name": "Form Customer",
            "policy_number": "FORM123"
        }
        
        text_data = [
            ("Some text content", 100, 100)
        ]
        pdf_content = self.create_test_pdf(text_data)
        
        config = {
            "customer_name": {
                "keywords": ["Customer"],
                "data_type": "text",
                "form_field_names": ["customer_name"]
            }
        }
        
        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, config)
        
        assert extracted_data["customer_name"] == "Form Customer"
        assert "=== FORM FIELDS ===" in extracted_text
        assert "customer_name: Form Customer" in extracted_text
        mock_extract_form.assert_called_once()

    def test_convert_config_format_regex_to_field(self):
        """Test conversion of regex config to field config."""
        old_config = {
            "customer_name": r"Customer Name:\s*([A-Za-z\s]+)",
            "policy_number": r"Policy Number:\s*([A-Z0-9\-]+)"
        }
        
        field_config = self.processor._convert_config_format(old_config)
        
        assert "customer_name" in field_config
        assert field_config["customer_name"]["data_type"] == "text"
        assert field_config["customer_name"]["position_hint"] == "right"
        assert "Customer" in field_config["customer_name"]["keywords"]

    def test_convert_config_format_already_field_based(self):
        """Test that field-based configs are passed through unchanged."""
        field_config = {
            "customer_name": {
                "keywords": ["Customer Name"],
                "data_type": "text",
                "form_field_names": ["customer_name"]
            }
        }
        
        result = self.processor._convert_config_format(field_config)
        
        assert result == field_config  # Should be unchanged

    def test_extract_keywords_from_regex(self):
        """Test extraction of keywords from regex patterns."""
        regex = r"Customer Name:\s*([A-Za-z\s]+)"
        keywords = self.processor._extract_keywords_from_regex("customer_name", regex)
        
        assert "Customer" in keywords
        assert "Name" in keywords

    def test_infer_data_type(self):
        """Test data type inference from element names."""
        assert self.processor._infer_data_type("customer_name") == "text"
        assert self.processor._infer_data_type("birth_date") == "date"
        assert self.processor._infer_data_type("policy_number") == "number"
        assert self.processor._infer_data_type("total_amount") == "number"

    def test_process_pdf_error_handling(self):
        """Test error handling in PDF processing."""
        # Test with invalid PDF content
        with patch('fitz.open', side_effect=Exception("Invalid PDF")):
            extracted_data, extracted_text, errors = self.processor.process_pdf(
                b"invalid", {"test_field": {"keywords": ["test"]}}
            )
            
            assert extracted_data == {}
            assert extracted_text == ""
            assert len(errors) == 1
            assert "Failed to process PDF" in errors[0]


class TestFieldDefinition:
    """Tests for the FieldDefinition dataclass."""

    def test_field_definition_creation(self):
        """Test creating a FieldDefinition."""
        field_def = FieldDefinition(
            name="customer_name",
            label_keywords=["Customer", "Name"],
            data_type="text",
            position_hint="right",
            form_field_names=["customer_name_field"]
        )
        
        assert field_def.name == "customer_name"
        assert field_def.label_keywords == ["Customer", "Name"]
        assert field_def.data_type == "text"
        assert field_def.position_hint == "right"
        assert field_def.form_field_names == ["customer_name_field"]

    def test_field_definition_optional_fields(self):
        """Test FieldDefinition with optional fields."""
        field_def = FieldDefinition(
            name="test_field",
            label_keywords=["Test"],
            data_type="text"
        )
        
        assert field_def.position_hint is None
        assert field_def.form_field_names is None


class TestTextBlock:
    """Tests for the TextBlock dataclass."""

    def test_text_block_creation(self):
        """Test creating a TextBlock."""
        block = TextBlock(
            text="Sample text",
            bbox=(100, 100, 200, 115),
            font_size=12.0,
            font_flags=0,
            page_num=0
        )
        
        assert block.text == "Sample text"
        assert block.bbox == (100, 100, 200, 115)
        assert block.font_size == 12.0
        assert block.font_flags == 0
        assert block.page_num == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])