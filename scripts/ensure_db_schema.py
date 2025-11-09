"""Ensure database schema has expected columns for development convenience.

This script will add the `refined_text` column to `notes` table for sqlite
databases if it is missing. It's a lightweight dev helper so we don't require
the user to run a full migration system.
"""
from sqlalchemy import inspect, text
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from backend import database

engine = database.engine
inspector = inspect(engine)
cols = [c['name'] for c in inspector.get_columns('notes')]
missing = []
for col_name, col_sql in (
    ('refined_text', 'ALTER TABLE notes ADD COLUMN refined_text TEXT'),
    ('is_handwritten', "ALTER TABLE notes ADD COLUMN is_handwritten BOOLEAN DEFAULT 0"),
    ('created_at', "ALTER TABLE notes ADD COLUMN created_at DATETIME")
):
    if col_name not in cols:
        missing.append((col_name, col_sql))

if not missing:
    print('All expected columns present')
    sys.exit(0)

print('Will add columns:', [m[0] for m in missing])
url = str(engine.url)
if url.startswith('sqlite'):
    with engine.connect() as conn:
        for name, sql in missing:
            print('Adding', name)
            conn.execute(text(sql))
    print('Done')
else:
    print('Automatic migration only supported for sqlite in this script. Please run a proper migration for your DB.')
    sys.exit(1)
