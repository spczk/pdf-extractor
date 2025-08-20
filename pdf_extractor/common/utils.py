import streamlit as st

from database_manager import DatabaseManager
from pdf_extractor_engine import PDFProcessor


@st.cache_resource
def get_database():
    return DatabaseManager()


@st.cache_resource
def get_pdf_processor():
    return PDFProcessor()
