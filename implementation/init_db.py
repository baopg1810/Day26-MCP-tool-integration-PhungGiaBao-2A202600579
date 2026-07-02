import os
import sqlite3

# Define database file path
DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "sqlite_lab.db")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cohort TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    code TEXT UNIQUE NOT NULL,
    credits INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    score REAL NOT NULL,
    FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);
"""

SEED_SQL = """
-- Seed students
INSERT OR IGNORE INTO students (id, name, cohort, email) VALUES
(1, 'Alice Smith', 'A1', 'alice@example.com'),
(2, 'Bob Jones', 'A1', 'bob@example.com'),
(3, 'Charlie Brown', 'B2', 'charlie@example.com'),
(4, 'David Miller', 'B2', 'david@example.com'),
(5, 'Eva Green', 'C3', 'eva@example.com');

-- Seed courses
INSERT OR IGNORE INTO courses (id, title, code, credits) VALUES
(1, 'Introduction to Computer Science', 'CS101', 3),
(2, 'Calculus I', 'MATH101', 4),
(3, 'Physics I', 'PHYS101', 4);

-- Seed enrollments
INSERT OR IGNORE INTO enrollments (id, student_id, course_id, score) VALUES
(1, 1, 1, 95.0),
(2, 1, 2, 88.0),
(3, 2, 1, 72.0),
(4, 2, 3, 85.0),
(5, 3, 1, 90.0),
(6, 3, 2, 92.0),
(7, 4, 2, 78.5),
(8, 4, 3, 81.0),
(9, 5, 1, 88.5);
"""

def create_database():
    print(f"Initializing database at: {DB_PATH}")
    os.makedirs(DB_DIR, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        
        # Enable foreign keys support
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        # Execute schemas
        cursor.executescript(SCHEMA_SQL)
        
        # Execute seed data
        cursor.executescript(SEED_SQL)
        
        conn.commit()
        print("Database initialized and seeded successfully.")
    except Exception as e:
        conn.rollback()
        print(f"Error initializing database: {e}")
        raise e
    finally:
        conn.close()

if __name__ == "__main__":
    create_database()
