"""
migrate_db.py
-------------
Adds missing columns to the existing database.
Safe to run multiple times — skips columns that already exist.

Run from the project root:
    python scripts/migrate_db.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "girlgeeks.db"

NEW_COLUMNS = [
    ("ppt_text",          "TEXT"),
    ("video_transcript",  "TEXT"),
    ("extracted_at",      "TIMESTAMP"),
]

def migrate():
    if not DB_PATH.exists():
        print("No database found — it will be created fresh on next server start.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get existing columns
    cursor.execute("PRAGMA table_info(submission)")
    existing = {row[1] for row in cursor.fetchall()}

    for col_name, col_type in NEW_COLUMNS:
        if col_name not in existing:
            cursor.execute(f"ALTER TABLE submission ADD COLUMN {col_name} {col_type}")
            print(f"✅ Added column: {col_name}")
        else:
            print(f"⏭️  Already exists: {col_name}")

    conn.commit()
    conn.close()
    print("\nMigration complete. Restart the server.")

if __name__ == "__main__":
    migrate()
