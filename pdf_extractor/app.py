"""
Main Streamlit application for PDF data extraction.

This is the entry point for the PDF Data Extractor web application.
It provides a multi-page interface for extracting data from PDFs,
managing extraction configurations, and viewing results.
"""

import streamlit as st

from common.utils import get_database

from common.models import ExtractionConfig
from pdf_extractor_engine import DEFAULT_EXTRACTION_CONFIGS

st.set_page_config(page_title="PDF Data Extractor", page_icon="📄", layout="wide")


def initialize_default_configs():
    """
    Initialize the database with default extraction configurations.
    
    Creates default configurations for common document types (insurance claims,
    bank statements, invoices) if no configurations exist in the database.
    """
    db = get_database()
    existing_configs = db.get_configs()

    # Only add default configs if none exist
    if not existing_configs:
        for config_name, elements in DEFAULT_EXTRACTION_CONFIGS.items():
            config = ExtractionConfig(
                id=None,
                name=config_name,
                description=f"Default configuration for {config_name} documents",
                elements=elements,
            )
            db.save_config(config)


def main():
    """
    Main application function that sets up the Streamlit interface.
    
    Configures the page layout, initializes default configurations,
    and sets up navigation between different application pages.
    """
    st.title("📄 PDF Data Extractor")
    st.markdown(
        "Extract structured data from PDF documents using configurable patterns"
    )

    # Initialize database and default configs
    initialize_default_configs()

    pages = [
        st.Page("pages/extract_data.py", title="Extract Data"),
        st.Page("pages/manage_configurations.py", title="Manage Configurations"),
        st.Page("pages/discover_fields.py", title="Discover Form Fields"),
        st.Page("pages/view_results.py", title="View Results"),
    ]
    nav = st.navigation(pages)
    nav.run()


if __name__ == "__main__":
    main()
