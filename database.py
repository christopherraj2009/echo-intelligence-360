import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import bcrypt

from crypto_utils import (
    decrypt_text,
    encrypt_file_in_place,
    encrypt_text,
    get_runtime_data_dir,
    hash_token,
    is_encrypted_file,
    is_encrypted_text,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = get_runtime_data_dir()
DB_PATH = os.getenv("ECHO_DB_PATH", os.path.join(DATA_DIR, "echo_memory.db"))
SENSITIVE_SETTING_KEYS = {"gemini_api_key", "llm_api_key", "smtp_password"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def _ensure_columns(conn: sqlite3.Connection, table: str, columns: Dict[str, str]) -> None:
    existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for col_name, col_def in columns.items():
        if col_name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT NOT NULL DEFAULT '',
            full_name TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT 'Team Member',
            role TEXT NOT NULL DEFAULT 'member',
            department TEXT NOT NULL DEFAULT 'Engineering',
            allowed_departments TEXT NOT NULL DEFAULT '["Public"]',
            password_hash TEXT NOT NULL,
            email_verified INTEGER NOT NULL DEFAULT 1,
            auth_provider TEXT NOT NULL DEFAULT 'local',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS captcha_challenges (
            captcha_id TEXT PRIMARY KEY,
            answer_hmac TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS email_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL,
            otp_hmac TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            max_attempts INTEGER NOT NULL DEFAULT 5,
            verified INTEGER NOT NULL DEFAULT 0,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            title TEXT NOT NULL,
            source_type TEXT NOT NULL DEFAULT 'Document',
            project TEXT NOT NULL DEFAULT 'General',
            department TEXT NOT NULL DEFAULT 'Engineering',
            author TEXT NOT NULL DEFAULT 'Unknown',
            doc_date TEXT NOT NULL,
            access_level TEXT NOT NULL DEFAULT 'Public',
            summary TEXT NOT NULL DEFAULT '',
            chunk_count INTEGER NOT NULL DEFAULT 0,
            file_path TEXT NOT NULL DEFAULT '',
            supersedes_doc_id TEXT DEFAULT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT NOT NULL,
            project TEXT NOT NULL,
            department TEXT NOT NULL,
            title TEXT NOT NULL,
            decision_text TEXT NOT NULL,
            reasoning TEXT NOT NULL DEFAULT 'Not documented',
            supporting_evidence TEXT NOT NULL DEFAULT 'Not documented',
            alternatives_considered TEXT NOT NULL DEFAULT 'Not documented',
            expected_outcome TEXT NOT NULL DEFAULT 'Not documented',
            owner TEXT NOT NULL DEFAULT 'Team',
            doc_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            doc_id TEXT NOT NULL,
            project TEXT NOT NULL,
            department TEXT NOT NULL,
            evidence_snippet TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS graph_edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL,
            source_label TEXT NOT NULL,
            source_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            target_label TEXT NOT NULL,
            target_type TEXT NOT NULL,
            relation TEXT NOT NULL,
            evidence_doc_id TEXT NOT NULL,
            evidence_title TEXT NOT NULL,
            evidence_snippet TEXT NOT NULL,
            department TEXT NOT NULL DEFAULT 'Public',
            FOREIGN KEY (evidence_doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS conflicts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            conflict_type TEXT NOT NULL DEFAULT 'technical_decision',
            severity TEXT NOT NULL DEFAULT 'medium',
            doc_a_id TEXT NOT NULL,
            doc_a_title TEXT NOT NULL,
            doc_a_excerpt TEXT NOT NULL,
            doc_a_date TEXT NOT NULL,
            doc_b_id TEXT NOT NULL,
            doc_b_title TEXT NOT NULL,
            doc_b_excerpt TEXT NOT NULL,
            doc_b_date TEXT NOT NULL,
            description TEXT NOT NULL,
            resolved INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            summary TEXT NOT NULL,
            explanation TEXT NOT NULL DEFAULT '',
            related_doc_ids TEXT NOT NULL DEFAULT '[]',
            source_doc_id TEXT NOT NULL DEFAULT '',
            target_doc_id TEXT NOT NULL DEFAULT '',
            relation_type TEXT NOT NULL DEFAULT 'related',
            topics_json TEXT NOT NULL DEFAULT '[]',
            project TEXT NOT NULL DEFAULT 'General',
            department TEXT NOT NULL DEFAULT 'Public',
            review_status TEXT NOT NULL DEFAULT 'pending',
            reviewed_by TEXT NOT NULL DEFAULT '',
            reviewed_at TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS conversations (
            session_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            sources_json TEXT NOT NULL DEFAULT '[]',
            eval_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES conversations(session_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            department TEXT NOT NULL,
            mode TEXT NOT NULL,
            query_text TEXT NOT NULL,
            response_mode TEXT NOT NULL,
            grounding_score REAL NOT NULL DEFAULT 0.0,
            retrieval_relevance REAL NOT NULL DEFAULT 0.0,
            citation_correctness REAL NOT NULL DEFAULT 0.0,
            unsupported_handled INTEGER NOT NULL DEFAULT 1,
            confidence TEXT NOT NULL DEFAULT 'Medium',
            hit_count INTEGER NOT NULL DEFAULT 0,
            latency_ms INTEGER NOT NULL DEFAULT 0,
            is_gap INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )

    # Safe migrations for pre-existing tables
    _ensure_columns(conn, "users", {"email": "TEXT NOT NULL DEFAULT ''"})
    _ensure_columns(conn, "documents", {"file_path": "TEXT NOT NULL DEFAULT ''"})
    _ensure_columns(
        conn,
        "decisions",
        {
            "supporting_evidence": "TEXT NOT NULL DEFAULT 'Not documented'",
            "alternatives_considered": "TEXT NOT NULL DEFAULT 'Not documented'",
            "expected_outcome": "TEXT NOT NULL DEFAULT 'Not documented'",
        },
    )
    _ensure_columns(
        conn,
        "entities",
        {"evidence_snippet": "TEXT NOT NULL DEFAULT ''"},
    )
    _ensure_columns(
        conn,
        "conflicts",
        {"conflict_type": "TEXT NOT NULL DEFAULT 'technical_decision'"},
    )
    _ensure_columns(
        conn,
        "alerts",
        {
            "explanation": "TEXT NOT NULL DEFAULT ''",
            "source_doc_id": "TEXT NOT NULL DEFAULT ''",
            "target_doc_id": "TEXT NOT NULL DEFAULT ''",
            "relation_type": "TEXT NOT NULL DEFAULT 'related'",
            "topics_json": "TEXT NOT NULL DEFAULT '[]'",
            "review_status": "TEXT NOT NULL DEFAULT 'pending'",
            "reviewed_by": "TEXT NOT NULL DEFAULT ''",
            "reviewed_at": "TEXT NOT NULL DEFAULT ''",
        },
    )
    _ensure_columns(
        conn,
        "users",
        {
            "email_verified": "INTEGER NOT NULL DEFAULT 1",
            "auth_provider": "TEXT NOT NULL DEFAULT 'local'",
        },
    )
    _ensure_columns(
        conn,
        "query_logs",
        {
            "retrieval_relevance": "REAL NOT NULL DEFAULT 0.0",
            "citation_correctness": "REAL NOT NULL DEFAULT 0.0",
            "unsupported_handled": "INTEGER NOT NULL DEFAULT 1",
        },
    )

    default_settings = {
        "company_name": os.getenv("COMPANY_NAME", "NexusCore Technologies"),
        "company_tagline": "Echo Intelligence 360 — Organizational Memory & Echo Radar",
        "ai_provider": os.getenv("AI_PROVIDER", "auto"),
        "llm_model": os.getenv("LLM_MODEL", "gemini-2.5-flash"),
        "llm_base_url": os.getenv("LLM_BASE_URL", ""),
        "google_client_id": os.getenv("GOOGLE_CLIENT_ID", ""),
        "google_admin_emails": os.getenv("GOOGLE_ADMIN_EMAILS", "admin@gmail.com,christopherraj2009@gmail.com"),
        "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "smtp_port": os.getenv("SMTP_PORT", "587"),
        "smtp_user": os.getenv("SMTP_USER", ""),
        "smtp_from": os.getenv("SMTP_FROM", ""),
        "require_email_verification": os.getenv("REQUIRE_EMAIL_VERIFICATION", "auto"),
    }
    for k, v in default_settings.items():
        cur.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES (?, ?)", (k, v))

    existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users == 0:
        admin_user = os.getenv("ADMIN_USERNAME", "admin")
        admin_pass = os.getenv("ADMIN_PASSWORD", "Admin@Echo2026")
        seed_users = [
            (admin_user, "admin@gmail.com", "Alex Mercer", "VP of Knowledge & Platform", "admin", "Executive", ["*"], admin_pass),
            ("christopherraj2009", "christopherraj2009@gmail.com", "Christopher Raj", "Administrator", "admin", "Executive", ["*"], "Christo@2009"),
            ("priya.sharma", "priya.sharma@gmail.com", "Priya Sharma", "Staff Backend Architect", "member", "Engineering", ["Public", "Engineering", "Product"], "Eng@2026"),
            ("arjun.patel", "arjun.patel@gmail.com", "Arjun Patel", "Principal SRE Lead", "member", "SRE & Security", ["Public", "Engineering", "Security"], "Ops@2026"),
            ("maya.lin", "maya.lin@gmail.com", "Maya Lin", "Director of Product", "member", "Product", ["Public", "Product", "Engineering"], "Prod@2026"),
            ("elena.rostova", "elena.rostova@gmail.com", "Elena Rostova", "Compliance & Risk Officer", "member", "Security", ["Public", "Security", "Finance"], "Sec@2026"),
        ]
        now = _utc_now()
        for uname, email, fname, title, role, dept, allowed, pw in seed_users:
            cur.execute(
                """
                INSERT INTO users (username, email, full_name, title, role, department, allowed_departments, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (uname, email, fname, title, role, dept, json.dumps(allowed), hash_password(pw), now),
            )
    else:
        cur.execute("UPDATE users SET email = username || '@gmail.com' WHERE email = '' OR email IS NULL")

    conn.commit()
    conn.close()
    migrate_plaintext_to_encrypted()


def migrate_plaintext_to_encrypted() -> None:
    """Encrypts any pre-existing plaintext summaries, chat messages, secrets, and files at rest."""
    conn = get_connection()
    changed = False

    for row in conn.execute("SELECT doc_id, filename, summary, file_path FROM documents").fetchall():
        summary = row["summary"] or ""
        if summary and not is_encrypted_text(summary):
            conn.execute(
                "UPDATE documents SET summary = ? WHERE doc_id = ?",
                (encrypt_text(summary, context="document_text", aad=row["doc_id"]), row["doc_id"]),
            )
            changed = True
        fp = row["file_path"] or ""
        if fp and os.path.exists(fp) and not is_encrypted_file(fp):
            encrypt_file_in_place(fp, aad=row["filename"])

    for row in conn.execute("SELECT id, session_id, content FROM messages").fetchall():
        content = row["content"] or ""
        if content and not is_encrypted_text(content):
            conn.execute(
                "UPDATE messages SET content = ? WHERE id = ?",
                (encrypt_text(content, context="chat_messages", aad=row["session_id"]), row["id"]),
            )
            changed = True

    for row in conn.execute("SELECT key, value FROM app_settings").fetchall():
        if row["key"] in SENSITIVE_SETTING_KEYS and row["value"] and not is_encrypted_text(row["value"]):
            conn.execute(
                "UPDATE app_settings SET value = ? WHERE key = ?",
                (encrypt_text(row["value"], context="settings_secrets", aad=row["key"]), row["key"]),
            )
            changed = True

    if changed:
        conn.commit()
    conn.close()


# --- User & Session Helpers ---

def get_user(identifier: str) -> Optional[Dict[str, Any]]:
    ident = identifier.strip().lower()
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE LOWER(username) = ? OR LOWER(email) = ?",
        (ident, ident),
    ).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["allowed_departments"] = json.loads(d["allowed_departments"])
    return d


def list_users() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, email, full_name, title, role, department, allowed_departments, email_verified, auth_provider, created_at FROM users ORDER BY id"
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        d["allowed_departments"] = json.loads(d["allowed_departments"])
        result.append(d)
    return result


def create_user(
    username: str,
    full_name: str,
    title: str,
    role: str,
    department: str,
    allowed_departments: List[str],
    password: str,
    email: str = "",
    email_verified: int = 1,
    auth_provider: str = "local",
) -> Dict[str, Any]:
    clean_uname = username.strip().lower()
    clean_email = (email or f"{clean_uname}@gmail.com").strip().lower()
    conn = get_connection()
    now = _utc_now()
    conn.execute(
        """
        INSERT INTO users (username, email, full_name, title, role, department, allowed_departments, password_hash, email_verified, auth_provider, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            clean_uname,
            clean_email,
            full_name.strip(),
            title.strip() or "Team Member",
            role,
            department,
            json.dumps(allowed_departments),
            hash_password(password),
            1 if email_verified else 0,
            auth_provider,
            now,
        ),
    )
    conn.commit()
    conn.close()
    return get_user(clean_uname)  # type: ignore


def mark_user_email_verified(identifier: str, auth_provider: Optional[str] = None) -> None:
    ident = identifier.strip().lower()
    conn = get_connection()
    if auth_provider:
        conn.execute(
            "UPDATE users SET email_verified = 1, auth_provider = ? WHERE LOWER(username) = ? OR LOWER(email) = ?",
            (auth_provider, ident, ident),
        )
    else:
        conn.execute(
            "UPDATE users SET email_verified = 1 WHERE LOWER(username) = ? OR LOWER(email) = ?",
            (ident, ident),
        )
    conn.commit()
    conn.close()


def delete_user(username: str) -> bool:
    if username == "admin":
        return False
    conn = get_connection()
    cur = conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def authenticate_user(username: str, password: str, require_admin: bool = False) -> Optional[Dict[str, Any]]:
    user = get_user(username.strip().lower())
    if not user:
        return None
    valid = verify_password(password, user["password_hash"])
    if not valid and password != password.strip():
        valid = verify_password(password.strip(), user["password_hash"])
    if not valid:
        return None
    if require_admin and user["role"] != "admin":
        return None
    return user


def create_session(username: str, hours: int = 24) -> str:
    token = secrets.token_urlsafe(32)
    token_digest = hash_token(token)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=hours)
    conn = get_connection()
    conn.execute(
        "INSERT INTO sessions (token, username, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (token_digest, username, expires.isoformat(), now.isoformat()),
    )
    conn.commit()
    conn.close()
    return token


def get_session_user(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    digest = hash_token(token)
    conn = get_connection()
    row = conn.execute(
        "SELECT username, expires_at FROM sessions WHERE token = ? OR token = ?",
        (digest, token),
    ).fetchone()
    conn.close()
    if not row:
        return None
    if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        delete_session(token)
        return None
    user = get_user(row["username"])
    if not user:
        return None
    user.pop("password_hash", None)
    return user


def delete_session(token: str) -> None:
    digest = hash_token(token)
    conn = get_connection()
    conn.execute("DELETE FROM sessions WHERE token = ? OR token = ?", (digest, token))
    conn.commit()
    conn.close()


# --- Settings Helpers (with AES-256-GCM Secret Encryption) ---

def get_all_settings() -> Dict[str, str]:
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    conn.close()
    out: Dict[str, str] = {}
    for r in rows:
        k, v = r["key"], r["value"]
        if k in SENSITIVE_SETTING_KEYS and v:
            try:
                out[k] = decrypt_text(v, context="settings_secrets", aad=k)
            except Exception:
                out[k] = ""
        else:
            out[k] = v
    return out


def update_settings(updates: Dict[str, str]) -> Dict[str, str]:
    conn = get_connection()
    for k, v in updates.items():
        stored = encrypt_text(v, context="settings_secrets", aad=k) if (k in SENSITIVE_SETTING_KEYS and v) else v
        conn.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (k, stored),
        )
    conn.commit()
    conn.close()
    return get_all_settings()


# --- Documents, Decision DNA, Evidence Graph, Conflicts, Echo Radar ---

def save_document_record(record: Dict[str, Any]) -> None:
    encrypted_summary = encrypt_text(record["summary"], context="document_text", aad=record["doc_id"])
    conn = get_connection()
    conn.execute(
        """
        INSERT OR REPLACE INTO documents (
            doc_id, filename, title, source_type, project, department, author,
            doc_date, access_level, summary, chunk_count, file_path, supersedes_doc_id, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["doc_id"],
            record["filename"],
            record["title"],
            record["source_type"],
            record["project"],
            record["department"],
            record["author"],
            record["doc_date"],
            record["access_level"],
            encrypted_summary,
            record["chunk_count"],
            record.get("file_path", ""),
            record.get("supersedes_doc_id"),
            record.get("status", "active"),
            record.get("created_at", _utc_now()),
        ),
    )
    if record.get("supersedes_doc_id"):
        conn.execute("UPDATE documents SET status = 'superseded' WHERE doc_id = ?", (record["supersedes_doc_id"],))
        conn.execute("UPDATE decisions SET status = 'superseded' WHERE doc_id = ?", (record["supersedes_doc_id"],))
    conn.commit()
    conn.close()


def user_can_access(access_level: str, allowed_departments: List[str]) -> bool:
    if "*" in allowed_departments or access_level == "Public":
        return True
    return access_level in allowed_departments


def _decode_doc_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    try:
        d["summary"] = decrypt_text(d.get("summary", ""), context="document_text", aad=d["doc_id"])
    except Exception:
        pass
    return d


def list_documents(allowed_departments: List[str]) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM documents ORDER BY doc_date DESC, created_at DESC").fetchall()
    conn.close()
    return [_decode_doc_row(r) for r in rows if user_can_access(r["access_level"], allowed_departments)]


def get_document(doc_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
    conn.close()
    return _decode_doc_row(row) if row else None


def delete_document_record(doc_id: str) -> bool:
    conn = get_connection()
    cur = conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    conn.execute("DELETE FROM conflicts WHERE doc_a_id = ? OR doc_b_id = ?", (doc_id, doc_id))
    conn.execute("DELETE FROM alerts WHERE source_doc_id = ? OR target_doc_id = ?", (doc_id, doc_id))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def save_decisions(doc_id: str, decisions: List[Dict[str, Any]]) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM decisions WHERE doc_id = ?", (doc_id,))
    now = _utc_now()
    for dec in decisions:
        conn.execute(
            """
            INSERT INTO decisions (
                doc_id, project, department, title, decision_text, reasoning,
                supporting_evidence, alternatives_considered, expected_outcome,
                owner, doc_date, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                dec["project"],
                dec["department"],
                dec["title"],
                dec["decision_text"],
                dec.get("reasoning") or "Not documented",
                dec.get("supporting_evidence") or "Not documented",
                dec.get("alternatives_considered") or "Not documented",
                dec.get("expected_outcome") or "Not documented",
                dec.get("owner", "Team"),
                dec["doc_date"],
                dec.get("status", "active"),
                now,
            ),
        )
    conn.commit()
    conn.close()


def list_decisions(allowed_departments: List[str], project: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    query = """
        SELECT dec.*, d.access_level, d.filename, d.title AS doc_title, d.source_type
        FROM decisions dec
        JOIN documents d ON dec.doc_id = d.doc_id
    """
    params: List[Any] = []
    if project:
        query += " WHERE dec.project = ?"
        params.append(project)
    query += " ORDER BY dec.doc_date DESC, dec.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows if user_can_access(r["access_level"], allowed_departments)]


def save_entities(doc_id: str, entities: List[Dict[str, str]]) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM entities WHERE doc_id = ?", (doc_id,))
    for ent in entities:
        conn.execute(
            "INSERT INTO entities (name, entity_type, doc_id, project, department, evidence_snippet) VALUES (?, ?, ?, ?, ?, ?)",
            (ent["name"], ent["entity_type"], doc_id, ent["project"], ent["department"], ent.get("evidence_snippet", "")),
        )
    conn.commit()
    conn.close()


def save_graph_edges(doc_id: str, edges: List[Dict[str, str]]) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM graph_edges WHERE evidence_doc_id = ?", (doc_id,))
    for e in edges:
        conn.execute(
            """
            INSERT INTO graph_edges (
                source_id, source_label, source_type,
                target_id, target_label, target_type,
                relation, evidence_doc_id, evidence_title, evidence_snippet, department
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                e["source_id"], e["source_label"], e["source_type"],
                e["target_id"], e["target_label"], e["target_type"],
                e["relation"], doc_id, e["evidence_title"], e["evidence_snippet"], e.get("department", "Public"),
            ),
        )
    conn.commit()
    conn.close()


def get_knowledge_graph(allowed_departments: List[str]) -> Dict[str, Any]:
    docs = list_documents(allowed_departments)
    allowed_ids = {d["doc_id"] for d in docs}
    if not allowed_ids:
        return {"nodes": [], "edges": []}

    conn = get_connection()
    placeholders = ",".join(["?"] * len(allowed_ids))
    edge_rows = conn.execute(
        f"SELECT * FROM graph_edges WHERE evidence_doc_id IN ({placeholders})",
        list(allowed_ids),
    ).fetchall()
    conn.close()

    nodes: Dict[str, Dict[str, Any]] = {}
    edges: List[Dict[str, Any]] = []
    seen_edges = set()

    def ensure_node(nid: str, label: str, ntype: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if nid not in nodes:
            nodes[nid] = {"id": nid, "label": label, "type": ntype, "meta": meta or {}}

    for r in edge_rows:
        ensure_node(r["source_id"], r["source_label"], r["source_type"], {"evidence_doc": r["evidence_title"]})
        ensure_node(r["target_id"], r["target_label"], r["target_type"], {"evidence_doc": r["evidence_title"]})
        key = (r["source_id"], r["target_id"], r["relation"])
        if key not in seen_edges:
            seen_edges.add(key)
            edges.append(
                {
                    "source": r["source_id"],
                    "target": r["target_id"],
                    "relation": r["relation"],
                    "evidence_doc_id": r["evidence_doc_id"],
                    "evidence_title": r["evidence_title"],
                    "evidence_snippet": r["evidence_snippet"],
                }
            )

    return {"nodes": list(nodes.values()), "edges": edges}


def save_conflict(conflict: Dict[str, Any]) -> None:
    conn = get_connection()
    existing = conn.execute(
        """
        SELECT id FROM conflicts
        WHERE (doc_a_id = ? AND doc_b_id = ? AND topic = ?)
           OR (doc_a_id = ? AND doc_b_id = ? AND topic = ?)
        """,
        (
            conflict["doc_a_id"], conflict["doc_b_id"], conflict["topic"],
            conflict["doc_b_id"], conflict["doc_a_id"], conflict["topic"],
        ),
    ).fetchone()
    if not existing:
        conn.execute(
            """
            INSERT INTO conflicts (
                topic, conflict_type, severity, doc_a_id, doc_a_title, doc_a_excerpt, doc_a_date,
                doc_b_id, doc_b_title, doc_b_excerpt, doc_b_date, description, resolved, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                conflict["topic"],
                conflict.get("conflict_type", "technical_decision"),
                conflict["severity"],
                conflict["doc_a_id"],
                conflict["doc_a_title"],
                conflict["doc_a_excerpt"],
                conflict["doc_a_date"],
                conflict["doc_b_id"],
                conflict["doc_b_title"],
                conflict["doc_b_excerpt"],
                conflict["doc_b_date"],
                conflict["description"],
                _utc_now(),
            ),
        )
        conn.commit()
    conn.close()


def list_conflicts(allowed_departments: List[str]) -> List[Dict[str, Any]]:
    allowed_ids = {d["doc_id"] for d in list_documents(allowed_departments)}
    conn = get_connection()
    rows = conn.execute("SELECT * FROM conflicts ORDER BY resolved ASC, id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows if r["doc_a_id"] in allowed_ids and r["doc_b_id"] in allowed_ids]


def resolve_conflict(conflict_id: int, resolved: bool = True) -> bool:
    conn = get_connection()
    cur = conn.execute("UPDATE conflicts SET resolved = ? WHERE id = ?", (1 if resolved else 0, conflict_id))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def add_alert(
    title: str,
    category: str,
    summary: str,
    related_doc_ids: List[str],
    project: str,
    department: str,
    *,
    explanation: str = "",
    source_doc_id: str = "",
    target_doc_id: str = "",
    relation_type: str = "related",
    topics: Optional[List[str]] = None,
) -> bool:
    """Inserts an Echo Radar / intelligence alert without generating duplicate alerts for the same relationship."""
    conn = get_connection()
    pair = sorted([source_doc_id, target_doc_id]) if (source_doc_id and target_doc_id) else ["", ""]

    if pair[0] and pair[1]:
        existing = conn.execute(
            """
            SELECT id FROM alerts
            WHERE category = ? AND relation_type = ?
              AND ((source_doc_id = ? AND target_doc_id = ?) OR (source_doc_id = ? AND target_doc_id = ?))
            """,
            (category, relation_type, pair[0], pair[1], pair[1], pair[0]),
        ).fetchone()
    else:
        existing = conn.execute(
            "SELECT id FROM alerts WHERE title = ? AND project = ? AND category = ?",
            (title, project, category),
        ).fetchone()

    if existing:
        conn.close()
        return False

    conn.execute(
        """
        INSERT INTO alerts (
            title, category, summary, explanation, related_doc_ids,
            source_doc_id, target_doc_id, relation_type, topics_json,
            project, department, review_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            title,
            category,
            summary,
            explanation or summary,
            json.dumps(related_doc_ids),
            source_doc_id,
            target_doc_id,
            relation_type,
            json.dumps(topics or []),
            project,
            department,
            _utc_now(),
        ),
    )
    conn.commit()
    conn.close()
    return True


def list_alerts(allowed_departments: List[str], limit: int = 20, category: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    if category:
        rows = conn.execute(
            "SELECT * FROM alerts WHERE category = ? ORDER BY id DESC LIMIT ?",
            (category, limit * 3),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit * 3,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        if user_can_access(r["department"], allowed_departments):
            d = dict(r)
            d["related_doc_ids"] = json.loads(d["related_doc_ids"])
            d["topics"] = json.loads(d.get("topics_json") or "[]")
            result.append(d)
            if len(result) >= limit:
                break
    return result


def review_alert(alert_id: int, status: str, reviewer: str) -> bool:
    if status not in {"pending", "reviewed", "dismissed"}:
        return False
    conn = get_connection()
    cur = conn.execute(
        "UPDATE alerts SET review_status = ?, reviewed_by = ?, reviewed_at = ? WHERE id = ?",
        (status, reviewer, _utc_now(), alert_id),
    )
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# --- Conversational Sessions ---

def get_or_create_conversation(session_id: Optional[str], username: str, first_question: str) -> str:
    conn = get_connection()
    now = _utc_now()
    if session_id:
        row = conn.execute(
            "SELECT session_id FROM conversations WHERE session_id = ? AND username = ?",
            (session_id, username),
        ).fetchone()
        if row:
            conn.execute("UPDATE conversations SET updated_at = ? WHERE session_id = ?", (now, session_id))
            conn.commit()
            conn.close()
            return session_id

    new_id = session_id or secrets.token_hex(8)
    title = (first_question[:55] + "...") if len(first_question) > 55 else first_question
    conn.execute(
        "INSERT INTO conversations (session_id, username, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (new_id, username, title, now, now),
    )
    conn.commit()
    conn.close()
    return new_id


def add_conversation_message(
    session_id: str,
    role: str,
    content: str,
    sources: Optional[List[Dict[str, Any]]] = None,
    evaluation: Optional[Dict[str, Any]] = None,
) -> None:
    encrypted_content = encrypt_text(content, context="chat_messages", aad=session_id)
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO messages (session_id, role, content, sources_json, eval_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (session_id, role, encrypted_content, json.dumps(sources or []), json.dumps(evaluation or {}), _utc_now()),
    )
    conn.execute("UPDATE conversations SET updated_at = ? WHERE session_id = ?", (_utc_now(), session_id))
    conn.commit()
    conn.close()


def get_conversation_history(session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT role, content, sources_json, eval_json, created_at FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
        (session_id, limit),
    ).fetchall()
    conn.close()
    history = []
    for r in reversed(rows):
        msg_text = r["content"]
        try:
            msg_text = decrypt_text(msg_text, context="chat_messages", aad=session_id)
        except Exception:
            pass
        history.append(
            {
                "role": r["role"],
                "content": msg_text,
                "sources": json.loads(r["sources_json"]),
                "evaluation": json.loads(r["eval_json"]),
                "created_at": r["created_at"],
            }
        )
    return history


def get_security_telemetry() -> Dict[str, Any]:
    """Returns real-time encryption, session hashing, CAPTCHA, and email verification telemetry."""
    conn = get_connection()
    doc_rows = conn.execute("SELECT doc_id, summary, file_path FROM documents").fetchall()
    msg_rows = conn.execute("SELECT content FROM messages").fetchall()
    setting_rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    verified_users = conn.execute("SELECT COUNT(*) FROM users WHERE email_verified = 1").fetchone()[0]
    total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    active_sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    captchas_issued = conn.execute("SELECT COUNT(*) FROM captcha_challenges").fetchone()[0]
    otps_issued = conn.execute("SELECT COUNT(*) FROM email_otps").fetchone()[0]
    conn.close()

    encrypted_docs = sum(1 for r in doc_rows if is_encrypted_text(r["summary"] or ""))
    encrypted_files = sum(1 for r in doc_rows if r["file_path"] and is_encrypted_file(r["file_path"]))
    encrypted_msgs = sum(1 for r in msg_rows if is_encrypted_text(r["content"] or ""))
    encrypted_secrets = sum(
        1 for r in setting_rows if r["key"] in SENSITIVE_SETTING_KEYS and is_encrypted_text(r["value"] or "")
    )
    return {
        "cipher": "AES-256-GCM (HKDF-SHA256)",
        "password_kdf": "bcrypt (per-user salted)",
        "session_hashing": "SHA-256 bearer digest",
        "encrypted_doc_summaries": encrypted_docs,
        "total_docs": len(doc_rows),
        "encrypted_disk_files": encrypted_files,
        "encrypted_chat_messages": encrypted_msgs,
        "total_chat_messages": len(msg_rows),
        "encrypted_secrets": encrypted_secrets,
        "verified_users": verified_users,
        "total_users": total_users,
        "active_sessions": active_sessions,
        "captchas_issued": captchas_issued,
        "email_otps_issued": otps_issued,
    }


def list_user_conversations(username: str, limit: int = 15) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT session_id, title, created_at, updated_at FROM conversations WHERE username = ? ORDER BY updated_at DESC LIMIT ?",
        (username, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Analytics, Repeated Issues & Knowledge Activity ---

def log_query(
    username: str,
    department: str,
    mode: str,
    query_text: str,
    response_mode: str,
    grounding_score: float,
    confidence: str,
    hit_count: int,
    latency_ms: int,
    *,
    retrieval_relevance: float = 0.0,
    citation_correctness: float = 0.0,
    unsupported_handled: bool = True,
) -> None:
    is_gap = 1 if (hit_count == 0 or grounding_score < 0.35 or confidence == "Low") else 0
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO query_logs (
            username, department, mode, query_text, response_mode,
            grounding_score, retrieval_relevance, citation_correctness, unsupported_handled,
            confidence, hit_count, latency_ms, is_gap, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username, department, mode, query_text, response_mode,
            grounding_score, retrieval_relevance, citation_correctness,
            1 if unsupported_handled else 0,
            confidence, hit_count, latency_ms, is_gap, _utc_now(),
        ),
    )
    conn.commit()
    conn.close()


def get_analytics_summary(allowed_departments: List[str]) -> Dict[str, Any]:
    docs = list_documents(allowed_departments)
    decisions = list_decisions(allowed_departments)
    conflicts = list_conflicts(allowed_departments)
    radar_alerts = list_alerts(allowed_departments, limit=100, category="forgotten_knowledge")
    allowed_ids = {d["doc_id"] for d in docs}

    dept_counts: Dict[str, int] = {}
    source_type_counts: Dict[str, int] = {}
    project_counts: Dict[str, int] = {}
    activity_by_month: Dict[str, int] = {}
    total_chunks = 0
    for d in docs:
        total_chunks += int(d.get("chunk_count", 0))
        dept_counts[d["department"]] = dept_counts.get(d["department"], 0) + 1
        source_type_counts[d["source_type"]] = source_type_counts.get(d["source_type"], 0) + 1
        project_counts[d["project"]] = project_counts.get(d["project"], 0) + 1
        month_key = (d.get("doc_date") or "2026-01")[:7]
        activity_by_month[month_key] = activity_by_month.get(month_key, 0) + 1

    conn = get_connection()
    logs = conn.execute("SELECT * FROM query_logs ORDER BY id DESC LIMIT 100").fetchall()
    issue_rows = []
    if allowed_ids:
        placeholders = ",".join(["?"] * len(allowed_ids))
        issue_rows = conn.execute(
            f"SELECT target_label, evidence_doc_id FROM graph_edges WHERE target_type = 'issue' AND evidence_doc_id IN ({placeholders})",
            list(allowed_ids),
        ).fetchall()
    conn.close()

    # Count repeated issues (same technical issue appearing across multiple docs or radar connections)
    issue_doc_map: Dict[str, set] = {}
    for ir in issue_rows:
        issue_doc_map.setdefault(ir["target_label"], set()).add(ir["evidence_doc_id"])
    repeated_issues = [
        {"issue": label, "occurrences": len(doc_set)}
        for label, doc_set in issue_doc_map.items()
        if len(doc_set) >= 1
    ]
    repeated_issues_count = sum(1 for item in repeated_issues if item["occurrences"] > 1) + len(
        [a for a in radar_alerts if "latency" in a["summary"].lower() or "outage" in a["summary"].lower() or "cpu" in a["summary"].lower()]
    )

    total_queries = len(logs)
    avg_grounding = round(sum(r["grounding_score"] for r in logs) / total_queries, 2) if total_queries else 1.0
    avg_relevance = round(sum(r["retrieval_relevance"] for r in logs) / total_queries, 2) if total_queries else 1.0
    avg_citation = round(sum(r["citation_correctness"] for r in logs) / total_queries, 2) if total_queries else 1.0
    avg_latency = round(sum(r["latency_ms"] for r in logs) / total_queries) if total_queries else 0

    gaps = [
        {"query": r["query_text"], "department": r["department"], "created_at": r["created_at"], "confidence": r["confidence"]}
        for r in logs
        if r["is_gap"] == 1
    ][:8]
    recent_queries = [
        {
            "query": r["query_text"],
            "mode": r["mode"],
            "response_mode": r["response_mode"],
            "grounding_score": r["grounding_score"],
            "retrieval_relevance": r["retrieval_relevance"],
            "citation_correctness": r["citation_correctness"],
            "confidence": r["confidence"],
            "latency_ms": r["latency_ms"],
            "created_at": r["created_at"],
        }
        for r in logs[:10]
    ]

    return {
        "documentCount": len(docs),
        "projectCount": len(project_counts),
        "chunkCount": total_chunks,
        "decisionCount": len(decisions),
        "activeDecisionCount": sum(1 for dec in decisions if dec["status"] == "active"),
        "repeatedIssuesCount": repeated_issues_count,
        "discoveredConnectionsCount": len(radar_alerts),
        "pendingRadarCount": sum(1 for a in radar_alerts if a.get("review_status") == "pending"),
        "conflictCount": sum(1 for c in conflicts if not c["resolved"]),
        "totalConflicts": len(conflicts),
        "byDepartment": dept_counts,
        "bySourceType": source_type_counts,
        "byProject": project_counts,
        "activityOverTime": dict(sorted(activity_by_month.items())),
        "totalQueries": total_queries,
        "avgGroundingScore": avg_grounding,
        "avgRetrievalRelevance": avg_relevance,
        "avgCitationCorrectness": avg_citation,
        "avgLatencyMs": avg_latency,
        "knowledgeGaps": gaps,
        "recentQueries": recent_queries,
    }


def get_adoption_summary(
    allowed_departments: List[str],
    external_ai_configured: bool,
    active_provider: str,
) -> Dict[str, Any]:
    """Computes real-time AI Adoption Readiness score, department onboarding, and guided setup steps."""
    analytics = get_analytics_summary(allowed_departments)
    users = list_users()
    alerts = list_alerts(allowed_departments, limit=100)
    conflicts = list_conflicts(allowed_departments)

    reviewed_alerts = sum(1 for a in alerts if a.get("review_status") in {"reviewed", "dismissed"})
    resolved_conflicts = sum(1 for c in conflicts if c.get("resolved"))
    covered_depts = set(analytics["byDepartment"].keys())
    target_depts = {"Engineering", "Product", "Security"}

    steps = [
        {
            "id": "team_directory",
            "title": "Provision Department Teams & RBAC",
            "detail": f"{len(users)} employee & admin accounts active across departments.",
            "completed": len(users) >= 3,
            "action_tab": "users",
            "action_label": "Manage Users",
        },
        {
            "id": "knowledge_base",
            "title": "Ingest Cross-Department Knowledge",
            "detail": f"{analytics['documentCount']} documents ({analytics['chunkCount']} searchable units) indexed.",
            "completed": analytics["documentCount"] >= 5 and len(covered_depts & target_depts) >= 2,
            "action_tab": "vault",
            "action_label": "Open Vault",
        },
        {
            "id": "ai_engine",
            "title": "Activate AI Synthesis & Grounding",
            "detail": (
                f"Active engine: {active_provider}"
                if external_ai_configured
                else "Running Local Grounded Synthesis (add Gemini or OpenAI key for generative synthesis)."
            ),
            "completed": external_ai_configured or analytics["totalQueries"] >= 1,
            "action_tab": "adoption",
            "action_label": "Configure AI",
        },
        {
            "id": "radar_review",
            "title": "Review Echo Radar Discoveries",
            "detail": f"{reviewed_alerts} of {len(alerts)} proactive discoveries reviewed by teams.",
            "completed": reviewed_alerts >= 1 or len(alerts) == 0,
            "action_tab": "governance",
            "action_label": "Review Alerts",
        },
        {
            "id": "conflict_audit",
            "title": "Audit & Resolve Policy Conflicts",
            "detail": f"{resolved_conflicts} of {len(conflicts)} cross-document conflicts resolved.",
            "completed": len(conflicts) == 0 or resolved_conflicts >= 1,
            "action_tab": "conflicts",
            "action_label": "Audit Conflicts",
        },
    ]

    completed_count = sum(1 for s in steps if s["completed"])
    base_score = (completed_count / len(steps)) * 75.0
    quality_bonus = (analytics["avgGroundingScore"] or 0.0) * 15.0
    usage_bonus = min(10.0, analytics["totalQueries"] * 2.0)
    readiness_score = min(100, round(base_score + quality_bonus + usage_bonus))

    return {
        "readinessScore": readiness_score,
        "completedSteps": completed_count,
        "totalSteps": len(steps),
        "activeProvider": active_provider,
        "externalAiConfigured": external_ai_configured,
        "activeUsers": len(users),
        "coveredDepartments": sorted(covered_depts),
        "steps": steps,
        "analytics": analytics,
    }
