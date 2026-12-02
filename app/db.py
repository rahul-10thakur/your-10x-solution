from pathlib import Path
import sqlite3
from contextlib import contextmanager

@contextmanager
def connect(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def initialize(path: Path):
    with connect(path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        columns = {r['name'] for r in conn.execute('PRAGMA table_info(subjects)')}
        if columns and 'user_id' not in columns:
            conn.execute('ALTER TABLE subjects RENAME TO legacy_subjects_m2')
        statements = [
            '''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT NOT NULL COLLATE NOCASE UNIQUE, password_hash TEXT NOT NULL)''',
            '''CREATE TABLE IF NOT EXISTS subjects (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL COLLATE NOCASE, exam_date TEXT NOT NULL, UNIQUE(user_id, name))''',
            '''CREATE TABLE IF NOT EXISTS topics (id INTEGER PRIMARY KEY, subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE, title TEXT NOT NULL COLLATE NOCASE, completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)), UNIQUE(subject_id, title))''',
            '''CREATE TABLE IF NOT EXISTS report_jobs (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, status TEXT NOT NULL CHECK(status IN ('pending','processing','completed','failed')), attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, artifact_path TEXT, error TEXT)''',
            'CREATE INDEX IF NOT EXISTS ix_subjects_user ON subjects(user_id, exam_date)', 'CREATE INDEX IF NOT EXISTS ix_jobs_status ON report_jobs(status,id)', 'CREATE INDEX IF NOT EXISTS ix_jobs_user ON report_jobs(user_id,id)']
        for statement in statements: conn.execute(statement)
        conn.execute('PRAGMA user_version = 2')
