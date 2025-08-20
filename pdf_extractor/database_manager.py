import json
import sqlite3
from typing import List, Optional

from common.models import ExtractionConfig, ExtractionResult


class DatabaseManager:
    def __init__(self, db_path: str = "data/pdf_extractor.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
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
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM extraction_configs WHERE id = ?", (config_id,))
            cursor.execute(
                "DELETE FROM extraction_results WHERE config_id = ?", (config_id,)
            )
        return cursor.rowcount > 0
