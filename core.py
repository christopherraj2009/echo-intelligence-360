import csv
import hashlib
import json
import os
import re
import sqlite3
from typing import Any, Dict, List, Optional

import numpy as np
import pymupdf
from docx import Document
from dotenv import load_dotenv

try:
    import chromadb
    from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

    HAS_CHROMADB = True
except ImportError:
    chromadb = None  # type: ignore[assignment]
    Documents = List[str]  # type: ignore[misc,assignment]
    Embeddings = List[List[float]]  # type: ignore[misc,assignment]

    class EmbeddingFunction:  # type: ignore[no-redef]
        def __class_getitem__(cls, _item: Any) -> Any:
            return cls

    HAS_CHROMADB = False

from conflict_detector import detect_memory_conflicts
from crypto_utils import get_runtime_data_dir
from database import (
    delete_document_record,
    get_document,
    list_documents,
    save_decisions,
    save_document_record,
    save_entities,
    save_graph_edges,
    user_can_access,
)
from decision_dna import extract_decision_dna
from echo_radar import STOPWORDS, run_echo_radar_on_ingest
from knowledge_graph import extract_evidence_graph
from ocr_engine import extract_text_with_ocr

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CHROMA_DIR = (
    os.path.join(get_runtime_data_dir(), "chroma_db")
    if os.getenv("VERCEL")
    else os.path.join(BASE_DIR, "chroma_db")
)
CHROMA_PATH = os.getenv("CHROMA_PATH", DEFAULT_CHROMA_DIR)
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "echo_enterprise_memory_v2")


class LocalHashEmbedding(EmbeddingFunction[Documents]):
    """Deterministic 384-d unigram + bigram signed-hash embedding for hybrid retrieval."""

    DIMENSIONS = 384

    @staticmethod
    def name() -> str:
        return "local_hash_embedding_v2"

    def __call__(self, input: Documents) -> Embeddings:
        embeddings: List[List[float]] = []
        for text in input:
            vector = np.zeros(self.DIMENSIONS, dtype=np.float32)
            tokens = [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]
            for idx, token in enumerate(tokens):
                self._accumulate(vector, token, 1.0)
                if idx + 1 < len(tokens):
                    self._accumulate(vector, f"{token}_{tokens[idx + 1]}", 0.65)
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector /= norm
            embeddings.append(vector.tolist())
        return embeddings

    def _accumulate(self, vector: np.ndarray, term: str, weight: float) -> None:
        digest = hashlib.sha256(term.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "little") % self.DIMENSIONS
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign * weight


class SQLiteVectorCollection:
    """Zero-dependency SQLite + NumPy vector store matching ChromaDB's collection API."""

    def __init__(self, db_dir: str, collection_name: str, embedder: LocalHashEmbedding) -> None:
        os.makedirs(db_dir, exist_ok=True)
        self.db_path = os.path.join(db_dir, f"{collection_name}.sqlite3")
        self.embedder = embedder
        conn = self._conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vector_chunks (
                id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                document TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                embedding BLOB NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vector_chunks_doc_id ON vector_chunks(doc_id)")
        conn.commit()
        conn.close()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def count(self) -> int:
        conn = self._conn()
        total = int(conn.execute("SELECT COUNT(*) FROM vector_chunks").fetchone()[0])
        conn.close()
        return total

    def upsert(self, ids: List[str], documents: List[str], metadatas: List[Dict[str, Any]]) -> None:
        if not ids:
            return
        vectors = self.embedder(documents)
        conn = self._conn()
        for cid, doc_text, meta, vec in zip(ids, documents, metadatas, vectors):
            blob = np.asarray(vec, dtype=np.float32).tobytes()
            conn.execute(
                """
                INSERT INTO vector_chunks (id, doc_id, document, metadata_json, embedding)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    doc_id=excluded.doc_id,
                    document=excluded.document,
                    metadata_json=excluded.metadata_json,
                    embedding=excluded.embedding
                """,
                (cid, str(meta.get("doc_id", "")), doc_text, json.dumps(meta), blob),
            )
        conn.commit()
        conn.close()

    def delete(self, where: Optional[Dict[str, Any]] = None) -> None:
        if not where or "doc_id" not in where:
            return
        conn = self._conn()
        conn.execute("DELETE FROM vector_chunks WHERE doc_id = ?", (where["doc_id"],))
        conn.commit()
        conn.close()

    def get(
        self,
        where: Optional[Dict[str, Any]] = None,
        include: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        conn = self._conn()
        if where and "doc_id" in where:
            rows = conn.execute(
                "SELECT document, metadata_json FROM vector_chunks WHERE doc_id = ?",
                (where["doc_id"],),
            ).fetchall()
        else:
            rows = conn.execute("SELECT document, metadata_json FROM vector_chunks").fetchall()
        conn.close()
        return {
            "documents": [r["document"] for r in rows],
            "metadatas": [json.loads(r["metadata_json"]) for r in rows],
        }

    def query(self, query_texts: List[str], n_results: int = 10) -> Dict[str, Any]:
        if not query_texts:
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        conn = self._conn()
        rows = conn.execute("SELECT document, metadata_json, embedding FROM vector_chunks").fetchall()
        conn.close()
        if not rows:
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        q_vec = np.asarray(self.embedder([query_texts[0]])[0], dtype=np.float32)
        mat = np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
        sims = mat @ q_vec
        # Unit-normalized L2 squared distance: ||a - b||^2 = 2 - 2*(a·b)
        dists = np.maximum(0.0, 2.0 * (1.0 - sims))
        top_idx = np.argsort(dists)[: max(1, int(n_results))]
        return {
            "documents": [[rows[int(i)]["document"] for i in top_idx]],
            "metadatas": [[json.loads(rows[int(i)]["metadata_json"]) for i in top_idx]],
            "distances": [[float(dists[int(i)]) for i in top_idx]],
        }


_embedder = LocalHashEmbedding()
if HAS_CHROMADB and not os.getenv("VERCEL") and os.getenv("USE_SQLITE_VECTORS", "").lower() != "true":
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=_embedder,
    )
else:
    collection = SQLiteVectorCollection(CHROMA_PATH, COLLECTION_NAME, _embedder)


def extract_text_from_file(file_path: str, filename: str) -> List[Dict[str, Any]]:
    """Extracts text and page details from PDF (with OCR fallback), images (OCR), DOCX, TXT, MD, CSV, or JSON files."""
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    pages_content: List[Dict[str, Any]] = []

    if ext == "pdf":
        ocr_res = extract_text_with_ocr(file_path, filename)
        for p in ocr_res.get("pages", []):
            if p.get("text", "").strip():
                pages_content.append({"text": p["text"].strip(), "page": p["page"]})
    elif ext in {"png", "jpg", "jpeg", "webp", "bmp", "tiff", "tif"}:
        ocr_res = extract_text_with_ocr(file_path, filename)
        if ocr_res.get("text", "").strip():
            pages_content.append({"text": ocr_res["text"].strip(), "page": 1})
    elif ext == "docx":
        doc = Document(file_path)
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    parts.append(row_txt)
        if parts:
            pages_content.append({"text": "\n".join(parts), "page": 1})
    elif ext == "csv":
        with open(file_path, "r", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.DictReader(f)
            rows_txt = []
            for idx, row in enumerate(reader, start=1):
                formatted = ", ".join(f"{k}: {v}" for k, v in row.items() if v)
                if formatted:
                    rows_txt.append(f"Row {idx}: {formatted}")
            if rows_txt:
                pages_content.append({"text": "\n".join(rows_txt), "page": 1})
    elif ext == "json":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw = f.read()
        try:
            pretty = json.dumps(json.loads(raw), indent=2)
        except Exception:
            pretty = raw
        if pretty.strip():
            pages_content.append({"text": pretty.strip(), "page": 1})
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        if text.strip():
            pages_content.append({"text": text.strip(), "page": 1})

    return pages_content


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 160) -> List[str]:
    """Splits text into overlapping chunks respecting line/sentence boundaries where possible."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            split_at = max(text.rfind("\n", start + 200, end), text.rfind(". ", start + 200, end))
            if split_at > start:
                end = split_at + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= text_len:
            break
        start = max(end - overlap, start + 1)
    return chunks


def _tokenize(text: str) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 and t not in STOPWORDS}


def _load_existing_docs_with_text(exclude_doc_id: str) -> List[tuple]:
    existing_docs = list_documents(["*"])
    pairs = []
    for old in existing_docs:
        if old["doc_id"] == exclude_doc_id:
            continue
        old_chunks = collection.get(where={"doc_id": old["doc_id"]}, include=["documents"]).get("documents", [])
        pairs.append((old, "\n".join(old_chunks)))
    return pairs


def ingest_content(
    *,
    filename: str,
    title: str,
    pages: List[Dict[str, Any]],
    source_type: str = "Document",
    project: str = "General Operations",
    department: str = "Engineering",
    author: str = "System",
    doc_date: str = "2026-12-06",
    access_level: str = "Public",
    doc_id: Optional[str] = None,
    file_path: str = "",
) -> Dict[str, Any]:
    """Ingests structured content into ChromaDB and orchestrates Decision DNA, Echo Radar, Conflict Detection, and Knowledge Graph."""
    full_text = "\n\n".join(p["text"] for p in pages if p.get("text", "").strip())
    if not full_text.strip():
        raise ValueError("No readable text content found in input.")

    computed_id = doc_id or hashlib.sha256(f"{filename}_{project}_{doc_date}_{full_text[:120]}".encode("utf-8")).hexdigest()[:16]

    try:
        collection.delete(where={"doc_id": computed_id})
    except Exception:
        pass

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, Any]] = []

    for page_info in pages:
        page_num = int(page_info.get("page", 1))
        for idx, chunk in enumerate(chunk_text(page_info["text"])):
            chunk_id = hashlib.sha256(f"{computed_id}_{page_num}_{idx}".encode("utf-8")).hexdigest()
            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append(
                {
                    "doc_id": computed_id,
                    "filename": filename,
                    "title": title,
                    "source_type": source_type,
                    "project": project,
                    "department": department,
                    "author": author,
                    "doc_date": doc_date,
                    "access_level": access_level,
                    "page": page_num,
                    "chunk_index": idx,
                }
            )

    if ids:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    summary = " ".join(ln for ln in lines[:4] if len(ln) > 15)[:360] or full_text[:300]

    decisions = extract_decision_dna(
        doc_id=computed_id,
        title=title,
        filename=filename,
        full_text=full_text,
        project=project,
        department=department,
        author=author,
        doc_date=doc_date,
    )

    doc_record = {
        "doc_id": computed_id,
        "filename": filename,
        "title": title,
        "source_type": source_type,
        "project": project,
        "department": department,
        "author": author,
        "doc_date": doc_date,
        "access_level": access_level,
        "summary": summary,
        "chunk_count": len(ids),
        "file_path": file_path,
        "supersedes_doc_id": None,
        "status": "active",
    }

    existing_pairs = _load_existing_docs_with_text(computed_id)
    superseded_ids = run_echo_radar_on_ingest(doc_record, full_text, existing_pairs)
    supersedes_id = superseded_ids[-1] if superseded_ids else None
    doc_record["supersedes_doc_id"] = supersedes_id

    # Save document BEFORE saving foreign-keyed decisions, entities, and graph edges
    save_document_record(doc_record)
    save_decisions(computed_id, decisions)

    entities, graph_edges = extract_evidence_graph(
        doc_id=computed_id,
        title=title,
        source_type=source_type,
        full_text=full_text,
        project=project,
        department=department,
        author=author,
        doc_date=doc_date,
        decisions=decisions,
        supersedes_doc_id=supersedes_id or "",
    )
    save_entities(computed_id, entities)
    save_graph_edges(computed_id, graph_edges)

    conflicts_found = detect_memory_conflicts(doc_record, full_text, existing_pairs, set(superseded_ids))

    return {
        "doc_id": computed_id,
        "title": title,
        "filename": filename,
        "chunks_added": len(ids),
        "decisions_extracted": len(decisions),
        "entities_extracted": len(entities),
        "graph_edges_added": len(graph_edges),
        "conflicts_detected": conflicts_found,
        "supersedes_doc_id": supersedes_id,
    }


def search_knowledge(
    query: str,
    allowed_departments: List[str],
    top_k: int = 5,
    project_filter: Optional[str] = None,
    exclude_project: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Performs permission-aware hybrid vector + lexical search across ChromaDB."""
    total = collection.count()
    if total == 0:
        return []

    fetch_k = min(max(top_k * 5, 25), total)
    results = collection.query(query_texts=[query], n_results=fetch_k)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    query_tokens = _tokenize(query)
    doc_status_cache: Dict[str, str] = {}

    hits: List[Dict[str, Any]] = []
    for doc_text, meta, dist in zip(docs, metas, distances):
        if not meta:
            continue
        access_level = meta.get("access_level", "Public")
        if not user_can_access(access_level, allowed_departments):
            continue
        proj = meta.get("project", "")
        if project_filter and proj.lower() != project_filter.lower():
            continue
        if exclude_project and proj.lower() == exclude_project.lower():
            continue

        doc_id = meta.get("doc_id", "")
        if doc_id not in doc_status_cache:
            drec = get_document(doc_id)
            doc_status_cache[doc_id] = drec["status"] if drec else "active"

        chunk_tokens = _tokenize(f"{meta.get('title', '')} {proj} {doc_text}")
        overlap_ratio = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)
        vec_sim = max(0.0, 1.0 - float(dist) / 2.0)
        status_bonus = 0.05 if doc_status_cache[doc_id] == "active" else -0.04
        hybrid_score = round((0.45 * vec_sim) + (0.55 * overlap_ratio) + status_bonus, 4)

        hits.append(
            {
                "content": doc_text,
                "metadata": {**meta, "doc_status": doc_status_cache[doc_id]},
                "score": hybrid_score,
                "distance": float(dist),
                "matched_terms": sorted(list(query_tokens & chunk_tokens))[:6],
            }
        )

    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:top_k]


def delete_document_full(doc_id: str) -> bool:
    try:
        collection.delete(where={"doc_id": doc_id})
    except Exception:
        pass
    return delete_document_record(doc_id)


def get_document_full_text(doc_id: str) -> str:
    """Reconstructs ordered stored document text from ChromaDB chunks."""
    res = collection.get(where={"doc_id": doc_id}, include=["documents", "metadatas"])
    docs = res.get("documents") or []
    metas = res.get("metadatas") or []
    paired = sorted(
        zip(docs, metas),
        key=lambda x: (int((x[1] or {}).get("page", 1)), int((x[1] or {}).get("chunk_index", 0))),
    )
    return "\n\n".join(d for d, _ in paired)
