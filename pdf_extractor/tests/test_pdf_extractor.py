import pytest
import fitz

from pdf_extractor_engine import DataElementExtractor, PDFProcessor, TextBlock
from validation import ConfigValidator, FileValidator, ValidationError


class TestDataElementExtractorLegacy:
    """Test backward compatibility of DataElementExtractor with regex patterns."""
    
    def setup_method(self):
        self.extractor = DataElementExtractor()
        self.processor = PDFProcessor()

    def create_test_pdf_with_text(self, text_content):
        """Helper to create a test PDF with text content."""
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((100, 100), text_content, fontsize=12)
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes

    def test_extract_elements_simple_pattern_legacy(self):
        """Test that regex-based extraction still works (backward compatibility)."""
        pdf_content = self.create_test_pdf_with_text("Customer Name: John Doe\nPolicy Number: ABC123")
        
        # Old-style regex configuration
        elements_config = {
            "customer_name": r"Customer Name:\s*([A-Za-z ]+)",
            "policy_number": r"Policy Number:\s*([A-Z0-9]+)",
        }

        # Process through the full pipeline to test backward compatibility
        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, elements_config)

        assert extracted_data["customer_name"] == "John Doe"
        assert extracted_data["policy_number"] == "ABC123"
        assert len(errors) == 0

    def test_extract_elements_no_match_legacy(self):
        """Test handling when no matches are found (backward compatibility)."""
        pdf_content = self.create_test_pdf_with_text("Some random text without the expected patterns")
        elements_config = {
            "customer_name": r"Customer Name:\s*([A-Za-z\s]+)",
            "policy_number": r"Policy Number:\s*([A-Z0-9]+)",
        }

        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, elements_config)

        assert extracted_data["customer_name"] == ""
        assert extracted_data["policy_number"] == ""
        assert len(errors) == 2

    def test_extract_elements_partial_match_legacy(self):
        """Test partial matches with regex patterns (backward compatibility)."""
        pdf_content = self.create_test_pdf_with_text("Customer Name: Jane Smith\nSome other text")
        elements_config = {
            "customer_name": r"Customer Name:\s*([A-Za-z ]+)",
            "policy_number": r"Policy Number:\s*([A-Z0-9]+)",
        }

        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, elements_config)

        assert extracted_data["customer_name"] == "Jane Smith"
        assert extracted_data["policy_number"] == ""
        assert len(errors) == 1

    def test_extract_elements_case_insensitive_legacy(self):
        """Test case insensitive matching (backward compatibility)."""
        pdf_content = self.create_test_pdf_with_text("customer name: john doe")  # lowercase
        elements_config = {
            "customer_name": r"Customer Name:\s*([A-Za-z ]+)"  # uppercase in pattern
        }

        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, elements_config)

        assert extracted_data["customer_name"] == "john doe"
        assert len(errors) == 0

    def test_field_based_configuration(self):
        """Test that new field-based configurations work properly."""
        pdf_content = self.create_test_pdf_with_text("Customer Name: Alice Johnson\nPolicy: POL-789")
        
        # New field-based configuration
        elements_config = {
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

        extracted_data, extracted_text, errors = self.processor.process_pdf(pdf_content, elements_config)

        assert extracted_data["customer_name"] == "Alice Johnson"
        assert extracted_data["policy_number"] == "POL-789"
        assert len(errors) == 0


class TestConfigValidator:
    def test_validate_config_name_valid(self):
        assert ConfigValidator.validate_config_name("Insurance Claim Form") == True
        assert ConfigValidator.validate_config_name("Test_Config-123") == True

    def test_validate_config_name_empty(self):
        with pytest.raises(ValidationError, match="Configuration name cannot be empty"):
            ConfigValidator.validate_config_name("")

        with pytest.raises(ValidationError, match="Configuration name cannot be empty"):
            ConfigValidator.validate_config_name("   ")

    def test_validate_config_name_too_long(self):
        long_name = "a" * 101
        with pytest.raises(
            ValidationError, match="Configuration name cannot exceed 100 characters"
        ):
            ConfigValidator.validate_config_name(long_name)

    def test_validate_config_name_invalid_characters(self):
        with pytest.raises(
            ValidationError, match="Configuration name can only contain"
        ):
            ConfigValidator.validate_config_name("Config@#$%")

    def test_validate_regex_pattern_valid(self):
        assert (
            ConfigValidator.validate_regex_pattern(
                r"Name:\s*([A-Za-z\s]+)", "customer_name"
            )
            == True
        )

    def test_validate_regex_pattern_empty(self):
        with pytest.raises(
            ValidationError, match="Regex pattern for 'customer_name' cannot be empty"
        ):
            ConfigValidator.validate_regex_pattern("", "customer_name")

    def test_validate_regex_pattern_invalid(self):
        with pytest.raises(ValidationError, match="Invalid regex pattern"):
            ConfigValidator.validate_regex_pattern("[invalid", "customer_name")

    def test_validate_element_name_valid(self):
        assert ConfigValidator.validate_element_name("customer_name") == True
        assert ConfigValidator.validate_element_name("policy123") == True

    def test_validate_element_name_empty(self):
        with pytest.raises(ValidationError, match="Element name cannot be empty"):
            ConfigValidator.validate_element_name("")

    def test_validate_element_name_invalid_format(self):
        with pytest.raises(
            ValidationError, match="Element name must start with a letter"
        ):
            ConfigValidator.validate_element_name("123invalid")

        with pytest.raises(
            ValidationError, match="Element name must start with a letter"
        ):
            ConfigValidator.validate_element_name("invalid-name")

    def test_validate_elements_dict_valid(self):
        elements = {
            "customer_name": r"Name:\s*([A-Za-z\s]+)",
            "policy_number": r"Policy:\s*([A-Z0-9]+)",
        }
        result = ConfigValidator.validate_elements_dict(elements)
        assert result == True

    def test_validate_elements_dict_empty(self):
        with pytest.raises(ValidationError, match="At least one extraction element is required"):
            ConfigValidator.validate_elements_dict({})

    def test_validate_elements_dict_duplicate_names(self):
        elements = {
            "customer_name": r"Name:\s*([A-Za-z\s]+)",
            "Customer_Name": r"Name:\s*([A-Za-z\s]+)",  # Same name, different case
        }
        with pytest.raises(ValidationError, match="Duplicate element names are not allowed"):
            ConfigValidator.validate_elements_dict(elements)


class TestFileValidator:
    def test_validate_pdf_file_valid(self):
        pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj"
        assert FileValidator.validate_pdf_file(pdf_content) == True

    def test_validate_pdf_file_empty(self):
        with pytest.raises(ValidationError, match="File content is empty"):
            FileValidator.validate_pdf_file(b"")

    def test_validate_pdf_file_not_pdf(self):
        with pytest.raises(
            ValidationError, match="File does not appear to be a valid PDF"
        ):
            FileValidator.validate_pdf_file(b"This is not a PDF file")

    def test_validate_pdf_file_too_large(self):
        # Create a file larger than 10MB (default limit)
        large_content = b"%PDF-1.4\n" + b"x" * (11 * 1024 * 1024)
        with pytest.raises(
            ValidationError, match="File size.*exceeds maximum allowed size"
        ):
            FileValidator.validate_pdf_file(large_content)

    def test_validate_filename_valid(self):
        assert FileValidator.validate_filename("document.pdf") == True
        assert FileValidator.validate_filename("test_file_123.pdf") == True

    def test_validate_filename_empty(self):
        with pytest.raises(ValidationError, match="Filename cannot be empty"):
            FileValidator.validate_filename("")

    def test_validate_filename_invalid_characters(self):
        invalid_names = [
            "file/name.pdf",
            "file\\name.pdf",
            "file:name.pdf",
            "file*name.pdf",
        ]
        for invalid_name in invalid_names:
            with pytest.raises(
                ValidationError, match="Filename contains invalid characters"
            ):
                FileValidator.validate_filename(invalid_name)

    def test_validate_filename_too_long(self):
        long_name = "a" * 256 + ".pdf"
        with pytest.raises(ValidationError, match="Filename is too long"):
            FileValidator.validate_filename(long_name)


if __name__ == "__main__":
    pytest.main([__file__])
