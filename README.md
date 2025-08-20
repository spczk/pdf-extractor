# PDF Data Extractor

A Python application that extracts structured data from PDF documents using configurable regex patterns and presents results through a user-friendly Streamlit interface.

Built for the recruitment task purposes. Not a side project though.

## Features

- **Configurable Data Extraction**: Define custom regex patterns to extract specific data elements from PDFs
- **Pre-built Templates**: Includes default configurations for insurance claims, bank statements, and invoices
- **Interactive Web UI**: Built with Streamlit for easy document upload and configuration management
- **Data Persistence**: SQLite database to store extraction configurations and results
- **Error Handling**: Comprehensive validation and error reporting
- **Export Functionality**: Download extraction results as CSV files
- **Scalable Architecture**: Modular design for easy extension and maintenance

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
```

2. Install dependencies:
```bash
uv sync
```

3. Create the data directory:
```bash
mkdir -p data
```

## Usage

1. Start the Streamlit application:
```bash
uv run streamlit run pdf_extractor/app.py
```

2. Open your browser and navigate to `http://localhost:8501`

3. Use the application:
   - **Extract Data**: Upload PDF files and extract data using existing configurations
   - **Manage Configurations**: Create and view extraction configurations
   - **View Results**: Review extraction history and results


## Configuration Examples

### Insurance Claim Form
- **Customer Name**: `(?:Customer Name|Name|Policyholder):\s*([A-Za-z\s]+)`
- **Policy Number**: `(?:Policy Number|Policy No\.?):\s*([A-Z0-9\-]+)`
- **Claim Number**: `(?:Claim Number|Claim No\.?):\s*([A-Z0-9\-]+)`
- **Incident Date**: `(?:Incident Date|Date of Loss|Date):\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})`

### Bank Statement
- **Account Holder**: `(?:Account Holder|Account Name):\s*([A-Za-z\s]+)`
- **Account Number**: `(?:Account Number|Acc\.? No\.?):\s*([0-9\-]+)`
- **Statement Period**: `(?:Statement Period|Period):\s*([A-Za-z0-9\s\-\/]+)`
- **Branch Name**: `(?:Branch|Branch Name):\s*([A-Za-z\s]+)`

### Invoice
- **Invoice Number**: `(?:Invoice Number|Invoice No\.?):\s*([A-Z0-9\-]+)`
- **Customer Name**: `(?:Bill To|Customer|To):\s*([A-Za-z\s&,\.]+)`
- **Invoice Date**: `(?:Invoice Date|Date):\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})`
- **Total Amount**: `(?:Total|Amount Due|Grand Total):\s*\$?([0-9,]+\.?\d*)`

## Project Structure

```
pdf_extractor/
├── app.py                     # Main Streamlit application entry point
├── common/
│   ├── models.py             # Data models (ExtractionConfig, ExtractionResult)
│   └── utils.py              # Utility functions and cached resources
├── database_manager.py       # SQLite database operations
├── pdf_extractor_engine.py   # Core PDF processing and data extraction
├── validation.py             # Input validation and error handling
├── pages/                    # Streamlit page components
│   ├── extract_data.py       # PDF upload and extraction interface
│   ├── manage_configurations.py  # Configuration management interface
│   └── view_results.py       # Results viewing and export interface
└── tests/                    # Unit tests
    ├── test_models.py        # Tests for data models
    └── test_pdf_extractor.py # Tests for extraction engine
```

## API Reference

### Core Classes

#### `PDFProcessor`
Main processor class that handles PDF text extraction and data parsing.

**Methods:**
- `process_pdf(pdf_content: bytes, elements_config: Dict[str, str])` - Process a PDF and extract data elements

#### `DatabaseManager`
Manages SQLite database operations for configurations and results.

**Methods:**
- `save_config(config: ExtractionConfig)` - Save extraction configuration
- `get_configs()` - Retrieve all configurations
- `save_result(result: ExtractionResult)` - Save extraction result
- `get_results(config_id: Optional[int])` - Retrieve extraction results

#### `ConfigValidator`
Validates extraction configuration inputs.

**Methods:**
- `validate_config_name(name: str)` - Validate configuration name
- `validate_regex_pattern(pattern: str, element_name: str)` - Validate regex pattern
- `validate_elements_dict(elements: Dict[str, str])` - Validate complete configuration

## Testing

The project includes comprehensive unit tests for core functionality:

```bash
# Run all tests
uv run pytest tests/

# Run specific test file
uv run pytest tests/test_pdf_extractor.py

# Run with verbose output and coverage
uv run pytest -v --cov=pdf_extractor tests/

# Run tests with detailed output
uv run pytest -vv tests/
```

### Test Coverage

- **PDF Extraction Engine**: Tests for text extraction, regex matching, and error handling
- **Data Models**: Validation of data structures and serialization
- **Database Operations**: CRUD operations and data persistence
- **Validation**: Input validation and error scenarios

## Development

### Adding New Document Types

1. Define regex patterns for data elements
2. Add configuration to `DEFAULT_EXTRACTION_CONFIGS` in `pdf_extractor_engine.py`
3. Test with sample documents
4. Update documentation

### Extending Functionality

The modular architecture allows easy extension:

- **New extractors**: Inherit from `DataElementExtractor`
- **Custom validators**: Add methods to `ConfigValidator`
- **Additional storage**: Implement new database backends
- **Export formats**: Extend result export functionality

## Troubleshooting

### Common Issues

1. **PDF text extraction fails**: Ensure PDF is not image-based or encrypted
2. **Regex patterns don't match**: Test patterns with online regex tools
3. **Database errors**: Check file permissions for data directory
4. **Memory issues**: Large PDFs may require chunked processing

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export PYTHONPATH=.
export LOG_LEVEL=DEBUG
uv run streamlit run pdf_extractor/app.py
```

## Performance Considerations

- **File size limits**: Default 10MB per PDF file
- **Concurrent processing**: Single-threaded extraction engine
- **Memory usage**: Text content cached during processing
- **Database**: SQLite suitable for moderate workloads

## Security

- **Input validation**: All user inputs are validated
- **File type checking**: PDF signature verification
- **Path sanitization**: Filename validation prevents path traversal
- **SQL injection**: Parameterized queries used throughout

## License

This project is for demonstration purposes.