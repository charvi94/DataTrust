"""Regression coverage using fictional, isolated inputs."""
import io
import os
from pathlib import Path
import tempfile
import unittest

TEMP = tempfile.TemporaryDirectory()
os.environ["DATATRUST_DB_PATH"] = str(Path(TEMP.name) / "test.db")
os.environ["DATATRUST_CLEANED_DIR"] = str(Path(TEMP.name) / "cleaned")
os.environ["DATATRUST_STORE_RECORDS"] = "0"
from app import app
from services.database import get_connection
from services.validator import load_data, validate_data
from services.duplicate_detector import find_duplicates
from services.cleaner import clean_dataframe
from services.quality_scorer import calculate_quality_score

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_customers.csv"


class DataTrustTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, STORE_RECORDS=False)
        self.client = app.test_client()

    def post_sample(self, endpoint, payload=None, filename="demo.csv"):
        with io.BytesIO(payload if payload is not None else SAMPLE.read_bytes()) as stream:
            return self.client.post(endpoint, data={"file": (stream, filename)})

    def test_validation_and_quality(self):
        df = load_data(SAMPLE)
        result = validate_data(df)
        self.assertEqual(result["total_records"], 6)
        self.assertEqual(result["missing_values"], 2)
        self.assertEqual(result["invalid_emails"], 1)
        self.assertEqual(result["invalid_phones"], 1)
        self.assertEqual(len(find_duplicates(df)), 2)
        self.assertEqual(calculate_quality_score(6, 2, 1, 1, 2), 73.33)

    def test_cleaning(self):
        clean = clean_dataframe(load_data(SAMPLE))
        self.assertEqual(clean.iloc[0]["name"], "Example Alpha")
        self.assertEqual(clean.iloc[0]["email"], "alpha@example.invalid")
        self.assertEqual(clean.iloc[3]["phone"], "0000000004")
        self.assertEqual(len(clean), 6)

    def test_upload_and_db_privacy(self):
        response = self.post_sample("/api/upload")
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["quality_score"], 73.33)
        self.assertEqual(data["duplicate_records"], 2)
        self.assertEqual(data["issue_summary"]["invalid_phones"], 1)
        connection = get_connection()
        try:
            self.assertEqual(connection.execute("select count(*) from records where dataset_id=?", (data["dataset_id"],)).fetchone()[0], 0)
            self.assertEqual(connection.execute("select filename from datasets where id=?", (data["dataset_id"],)).fetchone()[0], "dataset.csv")
        finally:
            connection.close()

    def test_download_isolation_and_unique_exports(self):
        result = self.post_sample("/api/clean")
        self.assertEqual(result.status_code, 200, result.get_json())
        payload = result.get_json()
        token = payload["download_token"]
        second = self.post_sample("/api/clean").get_json()
        self.assertNotEqual(token, second["download_token"])
        with self.client.get("/api/download/" + token) as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"alpha@example.invalid", response.data)
            self.assertIn("cleaned_demo.csv", response.headers["Content-Disposition"])
        self.assertEqual(app.test_client().get("/api/download/" + token).status_code, 404)
        self.assertEqual(self.client.get("/api/download/cleaned_demo.csv").status_code, 404)

    def test_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"DataTrust", response.data)

    def test_opt_in_database_records(self):
        app.config["STORE_RECORDS"] = True
        response = self.post_sample("/api/upload")
        self.assertEqual(response.status_code, 200, response.get_json())
        connection = get_connection()
        try:
            self.assertEqual(connection.execute("select count(*) from records where dataset_id=?", (response.get_json()["dataset_id"],)).fetchone()[0], 6)
        finally:
            connection.close()
            app.config["STORE_RECORDS"] = False

    def test_invalid_requests(self):
        self.assertEqual(self.client.post("/api/upload").status_code, 400)
        self.assertEqual(self.post_sample("/api/upload", filename="demo.txt").status_code, 400)
        self.assertEqual(self.post_sample("/api/upload", b"").status_code, 400)
        self.assertEqual(self.post_sample("/api/clean", b"name,email\n").status_code, 400)
        self.assertEqual(self.post_sample("/api/upload", b"x" * (5 * 1024 * 1024)).status_code, 413)

    def test_optional_columns_and_whitespace(self):
        response = self.post_sample("/api/upload", b" Name ,Phone\n ,abcdefghij\n,0000000001\n")
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["validation"]["missing_values"], 2)
        self.assertEqual(response.get_json()["validation"]["invalid_phones"], 1)
        self.assertEqual(response.get_json()["duplicate_records"], 0)

    def test_spreadsheet_formula_neutralization(self):
        response = self.post_sample("/api/clean", b"name,notes\nExample,=1+1\n")
        self.assertEqual(response.status_code, 200)
        token = response.get_json()["download_token"]
        with self.client.get("/api/download/" + token) as download:
            self.assertIn(b"'=1+1", download.data)


if __name__ == "__main__":
    unittest.main()
