import sqlite3
from pathlib import Path
from typing import Optional


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "echo.db"


def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path or DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def init_db(db_path: Optional[Path | str] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT '',
                education TEXT,
                college TEXT,
                department TEXT,
                skills TEXT,
                programming_languages TEXT,
                interests TEXT,
                projects TEXT,
                achievements TEXT,
                work_experience TEXT,
                goals TEXT,
                career_goals TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                content_type TEXT,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_text TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                sources TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Older PROJECT ECHO databases used file_type instead of the SRS
        # content_type column. Add and backfill it without rebuilding or
        # deleting the existing documents table.
        document_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(documents)")
        }
        if "content_type" not in document_columns:
            conn.execute("ALTER TABLE documents ADD COLUMN content_type TEXT")
            document_columns.add("content_type")
        if "file_type" in document_columns:
            conn.execute(
                """
                UPDATE documents
                SET content_type = file_type
                WHERE content_type IS NULL OR TRIM(content_type) = ''
                """
            )

        # Add prompt-specific profile columns to older databases.
        for column in (
            "college TEXT", "department TEXT", "programming_languages TEXT",
            "achievements TEXT", "work_experience TEXT", "career_goals TEXT",
        ):
            name = column.split()[0]
            if name not in {r["name"] for r in conn.execute("PRAGMA table_info(profiles)")}:
                conn.execute(f"ALTER TABLE profiles ADD COLUMN {column}")

        # Upgrade legacy Flask data once, when the SRS profiles table is empty.
        if conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] == 0:
            has_profile = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='profile'"
            ).fetchone()
            if has_profile:
                old = conn.execute("SELECT * FROM profile WHERE id=1").fetchone()
                if old:
                    skills = ", ".join(r["name"] for r in conn.execute(
                        "SELECT name FROM skills WHERE approved=1"
                    )) if conn.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='skills'"
                    ).fetchone() else ""
                    projects = "; ".join(
                        f"{r['name']}: {r['description']} (Technologies: {r['technologies']}; Outcome: {r['outcome']})"
                        for r in conn.execute(
                            "SELECT * FROM projects WHERE approved=1"
                        )
                    ) if conn.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='projects'"
                    ).fetchone() else ""
                    achievements = "; ".join(
                        f"{r['title']}: {r['description']}"
                        for r in conn.execute(
                            "SELECT * FROM achievements WHERE approved=1"
                        )
                    ) if conn.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='achievements'"
                    ).fetchone() else ""
                    conn.execute(
                        """INSERT INTO profiles
                        (name, education, skills, projects, achievements, goals, career_goals)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (old["name"], old["education"], skills, projects, achievements,
                         old["career_goals"], old["career_goals"]),
                    )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


PROFILE_COLUMNS = (
    "name", "education", "college", "department", "skills",
    "programming_languages", "interests", "projects", "achievements",
    "work_experience", "goals", "career_goals",
)


def insert_profile(profile: dict, db_path: Optional[Path | str] = None) -> int:
    conn = get_connection(db_path)
    try:
        columns = [c for c in PROFILE_COLUMNS if c in profile]
        placeholders = ",".join("?" for _ in columns)
        cur = conn.execute(
            f"INSERT INTO profiles ({','.join(columns)}) VALUES ({placeholders})",
            tuple(profile.get(c, "") for c in columns),
        )
        conn.commit()
        return int(cur.lastrowid)
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_profile(profile_id: int, profile: dict, db_path: Optional[Path | str] = None) -> bool:
    conn = get_connection(db_path)
    try:
        columns = [c for c in PROFILE_COLUMNS if c in profile]
        if not columns:
            return False
        conn.execute(
            f"UPDATE profiles SET {','.join(c + '=?' for c in columns)}, updated_at=CURRENT_TIMESTAMP "
            "WHERE id=?",
            tuple(profile[c] for c in columns) + (profile_id,),
        )
        conn.commit()
        return conn.total_changes > 0
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_profile(db_path: Optional[Path | str] = None) -> Optional[dict]:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM profiles ORDER BY id DESC LIMIT 1").fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def store_document(filename: str, content_type: str, db_path: Optional[Path | str] = None) -> int:
    conn = get_connection(db_path)
    try:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(documents)")}
        extension = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
        insert_columns = ["filename"]
        values = [filename]
        if "content_type" in columns:
            insert_columns.append("content_type")
            values.append(content_type or extension)
        if "file_type" in columns:
            insert_columns.append("file_type")
            values.append(extension)
        placeholders = ",".join("?" for _ in insert_columns)
        cur = conn.execute(
            f"INSERT INTO documents ({','.join(insert_columns)}) VALUES ({placeholders})",
            tuple(values),
        )
        conn.commit()
        return int(cur.lastrowid)
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def store_document_chunks(document_id: int, chunks: list[str], db_path: Optional[Path | str] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executemany(
            "INSERT INTO document_chunks (document_id, chunk_text, chunk_index) VALUES (?, ?, ?)",
            [(document_id, chunk, index) for index, chunk in enumerate(chunks)],
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_documents(db_path: Optional[Path | str] = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(documents)")}
        if "file_type" in columns:
            type_expression = "COALESCE(NULLIF(content_type, ''), NULLIF(file_type, ''), '')"
        else:
            type_expression = "COALESCE(content_type, '')"
        return [dict(r) for r in conn.execute(
            f"""SELECT id, filename, {type_expression} AS content_type, uploaded_at
                FROM documents ORDER BY uploaded_at DESC, id DESC"""
        )]
    finally:
        conn.close()


def list_chunks(db_path: Optional[Path | str] = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        return [dict(r) for r in conn.execute(
            """SELECT c.*, d.filename FROM document_chunks c
               JOIN documents d ON d.id=c.document_id
               ORDER BY d.id, c.chunk_index"""
        )]
    finally:
        conn.close()


def delete_document(document_id: int, db_path: Optional[Path | str] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute("DELETE FROM documents WHERE id=?", (document_id,))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_chat_history(session_id: str, question: str, answer: str, sources: str,
                      db_path: Optional[Path | str] = None) -> int:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO chat_history (session_id, question, answer, sources) VALUES (?, ?, ?, ?)",
            (session_id, question, answer, sources),
        )
        conn.commit()
        return int(cur.lastrowid)
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_chat_history(session_id: Optional[str] = None, db_path: Optional[Path | str] = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        if session_id:
            rows = conn.execute(
                "SELECT * FROM chat_history WHERE session_id=? ORDER BY created_at, id",
                (session_id,),
            )
        else:
            rows = conn.execute("SELECT * FROM chat_history ORDER BY created_at DESC, id DESC")
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_chat_history(session_id: Optional[str] = None, db_path: Optional[Path | str] = None) -> None:
    conn = get_connection(db_path)
    try:
        if session_id:
            conn.execute("DELETE FROM chat_history WHERE session_id=?", (session_id,))
        else:
            conn.execute("DELETE FROM chat_history")
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


init_db()
