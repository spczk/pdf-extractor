import pytest
import tempfile
import os

from database_manager import DatabaseManager
from common.models import ExtractionConfig, ExtractionResult


class TestDatabaseManager:
    def setup_method(self):
        # Create a temporary database for testing
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        self.db = DatabaseManager(self.temp_db.name)

    def teardown_method(self):
        # Clean up temporary database
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)

    def test_init_database(self):
        # Database should be initialized without errors
        assert os.path.exists(self.temp_db.name)

        # Check if tables exist
        import sqlite3

        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()

        # Check extraction_configs table
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='extraction_configs'"
        )
        assert cursor.fetchone() is not None

        # Check extraction_results table
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='extraction_results'"
        )
        assert cursor.fetchone() is not None

        conn.close()

    def test_save_and_get_config(self):
        config = ExtractionConfig(
            id=None,
            name="Test Config",
            description="A test configuration",
            elements={
                "name": r"Name:\s*([A-Za-z\s]+)",
                "number": r"Number:\s*([0-9]+)",
            },
        )

        # Save config
        config_id = self.db.save_config(config)
        assert config_id is not None
        assert isinstance(config_id, int)

        # Retrieve config
        retrieved_config = self.db.get_config_by_id(config_id)
        assert retrieved_config is not None
        assert retrieved_config.name == "Test Config"
        assert retrieved_config.description == "A test configuration"
        assert retrieved_config.elements == {
            "name": r"Name:\s*([A-Za-z\s]+)",
            "number": r"Number:\s*([0-9]+)",
        }

    def test_get_configs(self):
        # Create multiple configs
        config1 = ExtractionConfig(
            id=None,
            name="Config 1",
            description="First config",
            elements={"field1": "pattern1"},
        )
        config2 = ExtractionConfig(
            id=None,
            name="Config 2",
            description="Second config",
            elements={"field2": "pattern2"},
        )

        self.db.save_config(config1)
        self.db.save_config(config2)

        # Retrieve all configs
        configs = self.db.get_configs()
        assert len(configs) == 2
        assert any(c.name == "Config 1" for c in configs)
        assert any(c.name == "Config 2" for c in configs)

    def test_save_and_get_result(self):
        # First create a config
        config = ExtractionConfig(
            id=None,
            name="Test Config",
            description="Test",
            elements={"name": "pattern"},
        )
        config_id = self.db.save_config(config)

        # Create a result
        result = ExtractionResult(
            id=None,
            config_id=config_id,
            filename="test.pdf",
            extracted_data={"name": "John Doe"},
            extraction_status="success",
            error_message=None,
        )

        # Save result
        result_id = self.db.save_result(result)
        assert result_id is not None
        assert isinstance(result_id, int)

        # Retrieve results
        results = self.db.get_results()
        assert len(results) == 1
        assert results[0].filename == "test.pdf"
        assert results[0].extracted_data == {"name": "John Doe"}
        assert results[0].extraction_status == "success"

    def test_get_results_filtered_by_config(self):
        # Create two configs
        config1 = ExtractionConfig(
            id=None, name="Config 1", description="", elements={"field": "pattern"}
        )
        config2 = ExtractionConfig(
            id=None, name="Config 2", description="", elements={"field": "pattern"}
        )

        config1_id = self.db.save_config(config1)
        config2_id = self.db.save_config(config2)

        # Create results for both configs
        result1 = ExtractionResult(
            id=None,
            config_id=config1_id,
            filename="file1.pdf",
            extracted_data={},
            extraction_status="success",
        )
        result2 = ExtractionResult(
            id=None,
            config_id=config2_id,
            filename="file2.pdf",
            extracted_data={},
            extraction_status="success",
        )

        self.db.save_result(result1)
        self.db.save_result(result2)

        # Get results filtered by config1
        filtered_results = self.db.get_results(config_id=config1_id)
        assert len(filtered_results) == 1
        assert filtered_results[0].filename == "file1.pdf"

    def test_config_unique_name_constraint(self):
        config1 = ExtractionConfig(
            id=None,
            name="Duplicate Name",
            description="",
            elements={"field": "pattern"},
        )
        config2 = ExtractionConfig(
            id=None,
            name="Duplicate Name",
            description="",
            elements={"field": "pattern"},
        )

        # First save should succeed
        self.db.save_config(config1)

        # Second save with same name should fail
        with pytest.raises(
            Exception
        ):  # SQLite will raise an exception for unique constraint violation
            self.db.save_config(config2)


class TestDataModels:
    def test_extraction_config_creation(self):
        config = ExtractionConfig(
            id=1,
            name="Test Config",
            description="A test configuration",
            elements={"name": "pattern"},
            created_at="2023-01-01",
        )

        assert config.id == 1
        assert config.name == "Test Config"
        assert config.description == "A test configuration"
        assert config.elements == {"name": "pattern"}
        assert config.created_at == "2023-01-01"

    def test_extraction_result_creation(self):
        result = ExtractionResult(
            id=1,
            config_id=1,
            filename="test.pdf",
            extracted_data={"name": "John Doe"},
            extraction_status="success",
            error_message=None,
            created_at="2023-01-01",
        )

        assert result.id == 1
        assert result.config_id == 1
        assert result.filename == "test.pdf"
        assert result.extracted_data == {"name": "John Doe"}
        assert result.extraction_status == "success"
        assert result.error_message is None
        assert result.created_at == "2023-01-01"


if __name__ == "__main__":
    pytest.main([__file__])
