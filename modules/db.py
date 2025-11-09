import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "ai_class_whisperer.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uploader TEXT,
        subject TEXT,
        topic TEXT,
        orig_filename TEXT,
        file_path TEXT,
        extracted_text TEXT,
        images_json TEXT,
        summary_quick TEXT,
        summary_full TEXT,
        created_at TEXT,
        updated_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS flashcards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id INTEGER,
        question TEXT,
        answer TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS mcqs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id INTEGER,
        question TEXT,
        options_json TEXT,
        answer TEXT
    )
    """)

    conn.commit()
    conn.close()


def insert_note(uploader, subject, topic, orig_filename, file_path, extracted_text, images_json):
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute(
        "INSERT INTO notes (uploader,subject,topic,orig_filename,file_path,extracted_text,images_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (uploader, subject, topic, orig_filename, file_path, extracted_text, json.dumps(images_json), now, now),
    )
    nid = cur.lastrowid
    conn.commit()
    conn.close()
    return nid


def get_note(note_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM notes WHERE id=?", (note_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["images_json"] = json.loads(d.get("images_json") or "[]")
    # expose a safe filename for templates
    try:
        d["file_name"] = os.path.basename(d.get("file_path") or "")
    except Exception:
        d["file_name"] = ""
    return d


def delete_note(note_id):
    """Delete a note row from the database. Returns dict of deleted metadata for cleanup."""
    note = get_note(note_id)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM notes WHERE id=?", (note_id,))
    conn.commit()
    conn.close()
    return note


def search_notes(q=None, subject=None):
    conn = get_conn()
    cur = conn.cursor()
    sql = "SELECT id,uploader,subject,topic,orig_filename,substr(extracted_text,1,200) as preview,created_at FROM notes"
    params = []
    conds = []
    if q:
        conds.append("(extracted_text LIKE ? OR topic LIKE ? OR subject LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    if subject:
        conds.append("subject=?")
        params.append(subject)
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY created_at DESC"
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_note_summary(note_id, summary_quick=None, summary_full=None):
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute(
        "UPDATE notes SET summary_quick=?, summary_full=?, updated_at=? WHERE id=?",
        (summary_quick, summary_full, now, note_id),
    )
    conn.commit()
    conn.close()


def insert_flashcards(note_id, cards):
    conn = get_conn()
    cur = conn.cursor()
    for c in cards:
        cur.execute("INSERT INTO flashcards (note_id,question,answer) VALUES (?,?,?)", (note_id, c["q"], c["a"]))
    conn.commit()
    conn.close()


def list_notes():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id,subject,topic,orig_filename,created_at FROM notes ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]
