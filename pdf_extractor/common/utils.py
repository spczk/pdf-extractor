"""
Utility functions for the PDF extraction application.

This module provides cached instances of core services and utilities
that are shared across the Streamlit application.
"""

import streamlit as st

from database_manager import DatabaseManager
from pdf_extractor_engine import PDFProcessor


@st.cache_resource
def get_database():
    """
    Get a cached instance of the database manager.
    
    Uses Streamlit's caching to ensure a single database connection
    is reused across the application lifecycle.
    
    Returns:
        DatabaseManager: Cached database manager instance
    """
    return DatabaseManager()


@st.cache_resource
def get_pdf_processor():
    """
    Get a cached instance of the PDF processor.
    
    Uses Streamlit's caching to ensure a single processor instance
    is reused across the application lifecycle.
    
    Returns:
        PDFProcessor: Cached PDF processor instance
    """
    return PDFProcessor()
