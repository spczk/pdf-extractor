"""
Database management for PDF extraction configurations and results.

This module provides persistence layer functionality using SQLite to store
extraction configurations and results with full CRUD operations.
"""

import json
import sqlite3
from typing import List, Optional

from common.models import ExtractionConfig, ExtractionResult


class DatabaseManager:
    """
    Manages SQLite database operations for PDF extraction system.
    
    Handles storage and retrieval of extraction configurations and results,
    providing a persistent data layer for the application.
    """
    
    def __init__(self, db_path: str = "data/pdf_extractor.db"):
        """
        Initialize database manager with specified database path.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """
        Initialize database schema by creating required tables.
        
        Creates extraction_configs and extraction_results tables if they
        don't already exist.
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create extraction_configs table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS extraction_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    elements TEXT NOT NULL,  -- JSON string
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Create extraction_results table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS extraction_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    config_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    extracted_data TEXT NOT NULL,  -- JSON string
                    extraction_status TEXT NOT NULL,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (config_id) REFERENCES extraction_configs (id)
                )
            """
            )

            conn.commit()

    def save_config(self, config: ExtractionConfig) -> int:
        """
        Save an extraction configuration to the database.
        
        Args:
            config: ExtractionConfig object to save
            
        Returns:
            int: ID of the saved configuration
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO extraction_configs (name, description, elements)
                VALUES (?, ?, ?)
            """,
                (config.name, config.description, json.dumps(config.elements)),
            )
            return cursor.lastrowid

    def get_configs(self) -> List[ExtractionConfig]:
        """
        Retrieve all extraction configurations from the database.
        
        Returns:
            List[ExtractionConfig]: List of all configurations ordered by creation date
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM extraction_configs ORDER BY created_at DESC")
            rows = cursor.fetchall()

            configs = []
            for row in rows:
                config = ExtractionConfig(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    elements=json.loads(row[3]),
                    created_at=row[4],
                )
                configs.append(config)
            return configs

    def get_config_by_id(self, config_id: int) -> Optional[ExtractionConfig]:
        """
        Retrieve a specific extraction configuration by ID.
        
        Args:
            config_id: ID of the configuration to retrieve
            
        Returns:
            Optional[ExtractionConfig]: Configuration object or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM extraction_configs WHERE id = ?", (config_id,)
            )
            row = cursor.fetchone()

            if row:
                return ExtractionConfig(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    elements=json.loads(row[3]),
                    created_at=row[4],
                )
            return None

    def save_result(self, result: ExtractionResult) -> int:
        """
        Save an extraction result to the database.
        
        Args:
            result: ExtractionResult object to save
            
        Returns:
            int: ID of the saved result
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO extraction_results 
                (config_id, filename, extracted_data, extraction_status, error_message)
                VALUES (?, ?, ?, ?, ?)
            """,
                (
                    result.config_id,
                    result.filename,
                    json.dumps(result.extracted_data),
                    result.extraction_status,
                    result.error_message,
                ),
            )
            return cursor.lastrowid

    def get_results(self, config_id: Optional[int] = None) -> List[ExtractionResult]:
        """
        Retrieve extraction results from the database.
        
        Args:
            config_id: Optional ID to filter results by configuration
            
        Returns:
            List[ExtractionResult]: List of extraction results ordered by creation date
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            if config_id:
                cursor.execute(
                    """
                    SELECT * FROM extraction_results 
                    WHERE config_id = ? 
                    ORDER BY created_at DESC
                """,
                    (config_id,),
                )
            else:
                cursor.execute(
                    "SELECT * FROM extraction_results ORDER BY created_at DESC"
                )

            rows = cursor.fetchall()

            results = []
            for row in rows:
                result = ExtractionResult(
                    id=row[0],
                    config_id=row[1],
                    filename=row[2],
                    extracted_data=json.loads(row[3]),
                    extraction_status=row[4],
                    error_message=row[5],
                    created_at=row[6],
                )
                results.append(result)
            return results

    def delete_config(self, config_id: int) -> bool:
        """
        Delete a configuration and all associated results.
        
        Args:
            config_id: ID of the configuration to delete
            
        Returns:
            bool: True if deletion was successful
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM extraction_configs WHERE id = ?", (config_id,))
            cursor.execute(
                "DELETE FROM extraction_results WHERE config_id = ?", (config_id,)
            )
        return cursor.rowcount > 0
