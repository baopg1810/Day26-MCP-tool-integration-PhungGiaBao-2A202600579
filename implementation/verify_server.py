import os
from db import SQLiteAdapter, ValidationError

def run_verification():
    print("=== STARTING DATABASE ADAPTER VERIFICATION ===\n")
    
    DB_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(DB_DIR, "sqlite_lab.db")
    adapter = SQLiteAdapter(db_path)
    
    # 1. Check schemas cached
    tables = adapter.list_tables()
    print(f"Cached Tables: {tables}")
    assert "students" in tables
    assert "courses" in tables
    assert "enrollments" in tables
    print("OK: Schema caching works.\n")
    
    # 2. Test valid search
    print("Testing search (students in A1):")
    students_a1 = adapter.search("students", filters={"cohort": "A1"})
    for student in students_a1:
        print(f"  - {student}")
    assert len(students_a1) == 2
    print("OK: Valid search works.\n")
    
    # 3. Test pagination and order
    print("Testing search with order_by & limit/offset:")
    ordered_students = adapter.search("students", order_by="name", descending=True, limit=2, offset=0)
    for student in ordered_students:
        print(f"  - {student}")
    assert len(ordered_students) == 2
    print("OK: Ordering and pagination works.\n")

    # 4. Test validation failure: unknown table
    print("Testing validation: unknown table...")
    try:
        adapter.search("non_existent_table")
        print("FAIL: Expected ValidationError for non-existent table.")
    except ValidationError as e:
        print(f"OK: Caught expected ValidationError: {e}\n")

    # 5. Test validation failure: unknown column
    print("Testing validation: unknown column...")
    try:
        adapter.search("students", filters={"invalid_column": "some_value"})
        print("FAIL: Expected ValidationError for non-existent column.")
    except ValidationError as e:
        print(f"OK: Caught expected ValidationError: {e}\n")

    # 6. Test operator filters: LIKE and IN
    print("Testing operators: score > 80, cohort IN ('A1', 'B2')")
    high_scores = adapter.search("enrollments", filters={"score": {">": 80.0}})
    print(f"  - Scores > 80.0 count: {len(high_scores)}")
    assert len(high_scores) > 0
    
    cohort_in = adapter.search("students", filters={"cohort": {"IN": ["A1", "B2"]}})
    print(f"  - Students in A1/B2 count: {len(cohort_in)}")
    assert len(cohort_in) == 4
    print("OK: Operator filters (>, IN) work.\n")

    # 7. Test insertion
    print("Testing insert...")
    new_student = {
        "name": "Frankie Val",
        "cohort": "C3",
        "email": "frankie@example.com"
    }
    inserted = adapter.insert("students", new_student)
    print(f"  - Inserted: {inserted}")
    assert inserted["id"] is not None
    assert inserted["name"] == "Frankie Val"
    
    # Verify insertion in db
    search_frankie = adapter.search("students", filters={"email": "frankie@example.com"})
    assert len(search_frankie) == 1
    print("OK: Insertion works.\n")

    # 8. Test aggregate without group by
    print("Testing aggregation (average score):")
    avg_score = adapter.aggregate("enrollments", metric="avg", column="score")
    print(f"  - Average enrollment score: {avg_score}")
    assert len(avg_score) == 1
    assert avg_score[0]["value"] > 0
    print("OK: Simple aggregation works.\n")

    # 9. Test aggregate with group by
    print("Testing aggregation with group by (average score by course):")
    avg_by_course = adapter.aggregate("enrollments", metric="avg", column="score", group_by="course_id")
    for r in avg_by_course:
        print(f"  - Course ID: {r['course_id']}, Avg: {r['value']}")
    assert len(avg_by_course) > 0
    print("OK: Grouped aggregation works.\n")

    print("=== ALL ADAPTER VERIFICATIONS PASSED SUCCESSFULLY ===")

if __name__ == "__main__":
    run_verification()
