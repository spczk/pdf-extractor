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
cd axa-task
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create the data directory:
```bash
mkdir -p data
```

## Usage

1. Start the Streamlit application:
```bash
streamlit run app.py
```

2. Open your browser and navigate to `http://localhost:8501`

3. Use the application:
   - **Extract Data**: Upload PDF files and extract data using existing configurations
   - **Manage Configurations**: Create and view extraction configurations
   - **View Results**: Review extraction history and results

## Project Structure

```
axa-task/
├── app.py                      # Main Streamlit application
├── src/
│   ├── models.py              # Database models and data classes
│   ├── pdf_extractor.py       # PDF processing and data extraction logic
│   └── validation.py          # Input validation and error handling
├── tests/
│   ├── test_models.py         # Database and model tests
│   └── test_pdf_extractor.py  # Extraction and validation tests
├── data/
│   ├── sample_documents.py    # Sample document content for testing
│   └── pdf_extractor.db      # SQLite database (created automatically)
├── requirements.txt           # Python dependencies
└── README.md                 # This file
```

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

## Testing

Run the automated tests:

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_pdf_extractor.py

# Run with verbose output
pytest -v tests/
```

## Architecture & Scalability

### Current Design
- **Modular Architecture**: Separated concerns (data extraction, validation, UI, data persistence)
- **Database Layer**: SQLite for lightweight data storage with easy migration path to PostgreSQL/MySQL
- **Validation Layer**: Comprehensive input validation for security and reliability
- **Error Handling**: Graceful error handling with detailed logging

### Scalability Considerations

1. **Database Scaling**:
   - Current: SQLite for simplicity
   - Future: Migrate to PostgreSQL/MySQL for production
   - Add database connection pooling
   - Implement data archiving for old results

2. **Processing Scalability**:
   - Current: Synchronous processing suitable for small files
   - Future: Implement async processing with task queues (Celery + Redis)
   - Add batch processing capabilities
   - Implement processing progress tracking

3. **Storage Optimization**:
   - Current: Store full extracted text in database
   - Future: Store only extraction results, cache full text separately
   - Implement file storage with S3-compatible backends
   - Add text compression for storage efficiency

4. **Performance Improvements**:
   - Add caching layer for frequently used configurations
   - Implement pagination for large result sets
   - Add database indexing for faster queries
   - Consider using faster PDF processing libraries (e.g., pdfplumber, PyMuPDF)

5. **API Development**:
   - Current: Streamlit web interface only
   - Future: Add REST API for programmatic access
   - Implement authentication and authorization
   - Add rate limiting and API quotas

## Error Handling

The application includes comprehensive error handling:

- **File Validation**: Checks for valid PDF format and size limits
- **Regex Validation**: Validates regex patterns before use
- **Database Errors**: Handles connection and constraint violations
- **Extraction Errors**: Graceful handling of PDF parsing failures
- **User Input Validation**: Prevents malicious input and provides clear error messages

## Limitations & Future Improvements

### Current Limitations
1. **PDF Types**: Works best with text-based PDFs; may struggle with scanned documents
2. **Pattern Complexity**: Simple regex patterns may not handle complex document layouts
3. **Performance**: Synchronous processing limits throughput for large files
4. **Security**: Basic file validation; could be enhanced for enterprise use

### Potential Improvements
1. **OCR Integration**: Add optical character recognition for scanned documents
2. **ML-Based Extraction**: Implement machine learning models for better pattern recognition
3. **Template Learning**: Auto-generate extraction patterns from sample documents
4. **Advanced PDF Parsing**: Use layout analysis for better text extraction
5. **Monitoring**: Add application monitoring and metrics collection
6. **Documentation**: API documentation and user guides
7. **Internationalization**: Support for multiple languages
8. **Advanced Security**: Add virus scanning, encryption at rest


## License

This project is for demonstration purposes.