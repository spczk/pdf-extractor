import re
from typing import Dict


class ValidationError(Exception):
    pass


class ConfigValidator:
    @staticmethod
    def validate_config_name(name: str) -> bool:
        if not name or not name.strip():
            raise ValidationError("Configuration name cannot be empty")

        if len(name.strip()) > 100:
            raise ValidationError("Configuration name cannot exceed 100 characters")

        # Check for invalid characters
        if not re.match(r"^[a-zA-Z0-9\s\-_\.]+$", name.strip()):
            raise ValidationError(
                "Configuration name can only contain letters, numbers, spaces, hyphens, underscores, and dots"
            )

        return True

    @staticmethod
    def validate_regex_pattern(pattern: str, element_name: str) -> bool:
        if not pattern or not pattern.strip():
            raise ValidationError(f"Regex pattern for '{element_name}' cannot be empty")

        try:
            re.compile(pattern)
        except re.error as e:
            raise ValidationError(
                f"Invalid regex pattern for '{element_name}': {str(e)}"
            )

        return True

    @staticmethod
    def validate_element_name(element_name: str) -> bool:
        if not element_name or not element_name.strip():
            raise ValidationError("Element name cannot be empty")

        if len(element_name.strip()) > 50:
            raise ValidationError("Element name cannot exceed 50 characters")

        # Check for valid variable name format
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9_]*$", element_name.strip()):
            raise ValidationError(
                "Element name must start with a letter and contain only letters, numbers, and underscores"
            )

        return True

    @staticmethod
    def validate_elements_dict(elements: Dict[str, str]) -> bool:

        if not elements:
            raise ValidationError("At least one extraction element is required")

        for element_name, pattern in elements.items():
            ConfigValidator.validate_element_name(element_name)
            ConfigValidator.validate_regex_pattern(pattern, element_name)

        # Check for duplicate element names (case-insensitive)
        element_names_lower = [name.lower() for name in elements.keys()]
        if len(element_names_lower) != len(set(element_names_lower)):
            raise ValidationError("Duplicate element names are not allowed")

        return True


class FileValidator:
    @staticmethod
    def validate_pdf_file(file_content: bytes, max_size_mb: int = 10) -> bool:
        if not file_content:
            raise ValidationError("File content is empty")

        # Check file size
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > max_size_mb:
            raise ValidationError(
                f"File size ({file_size_mb:.1f}MB) exceeds maximum allowed size ({max_size_mb}MB)"
            )

        # Check PDF signature
        if not file_content.startswith(b"%PDF"):
            raise ValidationError("File does not appear to be a valid PDF")

        return True

    @staticmethod
    def validate_filename(filename: str) -> bool:
        if not filename:
            raise ValidationError("Filename cannot be empty")

        # Check for dangerous characters
        dangerous_chars = ["/", "\\", ":", "*", "?", '"', "<", ">", "|"]
        if any(char in filename for char in dangerous_chars):
            raise ValidationError("Filename contains invalid characters")

        if len(filename) > 255:
            raise ValidationError("Filename is too long")

        return True
