import os
import unittest
import tempfile
import sqlite3
from implementation.db import SQLiteAdapter, ValidationError
from implementation.init_db import SCHEMA_SQL, SEED_SQL

class TestSQLiteAdapter(unittest.TestCase):
    def setUp(self):
        # Create a temporary file path for the test database
        self.db_fd, self.db_path = tempfile.mkstemp()
        
        # Initialize test database schema and seed data
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            cursor.executescript(SCHEMA_SQL)
            cursor.executescript(SEED_SQL)
            conn.commit()
        finally:
            conn.close()

        # Instantiate SQLiteAdapter pointing to the test database
        self.adapter = SQLiteAdapter(self.db_path)

    def tearDown(self):
        # Clean up database file
        os.close(self.db_fd)
        try:
            os.remove(self.db_path)
        except OSError:
            pass

    def test_list_tables(self):
        tables = self.adapter.list_tables()
        self.assertIn("students", tables)
        self.assertIn("courses", tables)
        self.assertIn("enrollments", tables)

    def test_get_table_schema(self):
        schema = self.adapter.get_table_schema("students")
        self.assertIn("name", schema["columns"])
        self.assertIn("cohort", schema["columns"])
        self.assertEqual(schema["pk"], "id")

    def test_search_all(self):
        results = self.adapter.search("students")
        self.assertEqual(len(results), 5)
        self.assertEqual(results[0]["name"], "Alice Smith")

    def test_search_filtered(self):
        results = self.adapter.search("students", filters={"cohort": "A1"})
        self.assertEqual(len(results), 2)
        for r in results:
            self.assertEqual(r["cohort"], "A1")

    def test_search_operator_like(self):
        results = self.adapter.search("students", filters={"name": {"LIKE": "%Smith%"}})
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Alice Smith")

    def test_search_operator_in(self):
        results = self.adapter.search("students", filters={"cohort": {"IN": ["A1", "C3"]}})
        self.assertEqual(len(results), 3)

    def test_search_pagination(self):
        results = self.adapter.search("students", limit=2, offset=1)
        self.assertEqual(len(results), 2)
        
    def test_search_ordering(self):
        results = self.adapter.search("students", order_by="name", descending=True)
        names = [r["name"] for r in results]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_insert_valid(self):
        new_row = {"name": "Test User", "cohort": "T1", "email": "test@example.com"}
        inserted = self.adapter.insert("students", new_row)
        self.assertIsNotNone(inserted.get("id"))
        self.assertEqual(inserted["name"], "Test User")

        # Verify search retrieves it
        results = self.adapter.search("students", filters={"email": "test@example.com"})
        self.assertEqual(len(results), 1)

    def test_insert_empty(self):
        with self.assertRaises(ValidationError):
            self.adapter.insert("students", {})

    def test_insert_invalid_col(self):
        with self.assertRaises(ValidationError):
            self.adapter.insert("students", {"invalid_col": "val"})

    def test_validation_invalid_table(self):
        with self.assertRaises(ValidationError):
            self.adapter.search("fake_table")

    def test_validation_invalid_column(self):
        with self.assertRaises(ValidationError):
            self.adapter.search("students", columns=["fake_col"])

    def test_validation_unsupported_operator(self):
        with self.assertRaises(ValidationError):
            self.adapter.search("students", filters={"cohort": {"NOT_SUPPORTED": "val"}})

    def test_aggregate_simple(self):
        res = self.adapter.aggregate("enrollments", metric="count")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["value"], 9)

    def test_aggregate_avg(self):
        res = self.adapter.aggregate("enrollments", metric="avg", column="score")
        self.assertEqual(len(res), 1)
        self.assertAlmostEqual(res[0]["value"], 85.55555555555556)

    def test_aggregate_group_by(self):
        res = self.adapter.aggregate("enrollments", metric="count", group_by="course_id")
        # should have a count per course
        self.assertEqual(len(res), 3)
        for r in res:
            self.assertIn("course_id", r)
            self.assertIn("value", r)

if __name__ == "__main__":
    unittest.main()
