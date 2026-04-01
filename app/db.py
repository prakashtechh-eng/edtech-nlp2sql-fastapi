from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def get_db_path() -> Path:
    # File-based DB so Docker/K8s runs work out of the box.
    return Path(os.getenv("EDTECH_DB_PATH", "edtech.db")).resolve()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            grade TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            enrolled_at TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(course_id) REFERENCES courses(id)
        );
        """
    )


def is_seeded(conn: sqlite3.Connection) -> bool:
    cur = conn.execute("SELECT COUNT(*) AS c FROM students")
    return int(cur.fetchone()["c"]) > 0


def seed(conn: sqlite3.Connection) -> None:
    # Minimal deterministic seed data (>= 10 students, 5 courses, 20 enrollments).
    students = [
        (1, "Aarav", "10", "2023-09-01"),
        (2, "Diya", "11", "2023-10-12"),
        (3, "Kabir", "12", "2024-01-15"),
        (4, "Isha", "10", "2024-02-02"),
        (5, "Rohan", "9", "2024-03-20"),
        (6, "Meera", "8", "2024-04-10"),
        (7, "Vivaan", "11", "2024-05-05"),
        (8, "Anaya", "12", "2024-06-18"),
        (9, "Arjun", "9", "2024-07-22"),
        (10, "Sara", "10", "2024-08-30"),
    ]
    courses = [
        (1, "Python Basics", "Programming"),
        (2, "Advanced Python", "Programming"),
        (3, "SQL Fundamentals", "Data"),
        (4, "Maths for ML", "Math"),
        (5, "Spoken English", "Language"),
    ]
    enrollments = [
        (1, 1, 1, "2024-01-10"),
        (2, 2, 1, "2024-02-11"),
        (3, 3, 2, "2024-03-12"),
        (4, 4, 1, "2024-04-13"),
        (5, 5, 3, "2024-05-01"),
        (6, 6, 4, "2024-05-19"),
        (7, 7, 2, "2024-06-20"),
        (8, 8, 5, "2024-06-25"),
        (9, 9, 1, "2024-07-02"),
        (10, 10, 3, "2024-07-11"),
        (11, 1, 3, "2024-08-01"),
        (12, 2, 2, "2024-08-09"),
        (13, 3, 1, "2024-09-10"),
        (14, 4, 4, "2024-09-15"),
        (15, 5, 5, "2024-10-05"),
        (16, 6, 1, "2023-11-12"),
        (17, 7, 3, "2023-12-20"),
        (18, 8, 2, "2025-01-08"),
        (19, 9, 4, "2025-02-18"),
        (20, 10, 5, "2025-03-22"),
    ]

    conn.executemany("INSERT OR IGNORE INTO students(id, name, grade, created_at) VALUES (?, ?, ?, ?)", students)
    conn.executemany("INSERT OR IGNORE INTO courses(id, name, category) VALUES (?, ?, ?)", courses)
    conn.executemany(
        "INSERT OR IGNORE INTO enrollments(id, student_id, course_id, enrolled_at) VALUES (?, ?, ?, ?)",
        enrollments,
    )

