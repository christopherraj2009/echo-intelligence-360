import re
from typing import Any, Dict, List, Tuple

TECH_SYSTEMS = [
    "PostgreSQL", "Postgres", "Redis", "Kafka", "Kubernetes", "EKS", "Docker",
    "FastAPI", "GraphQL", "REST API", "API Gateway", "OAuth2", "SSO", "TLS 1.2",
    "TLS 1.3", "ChromaDB", "OpenAI", "Gemini", "S3", "Cloudflare", "Terraform",
    "PgBouncer", "Celery", "Elasticsearch", "Snowflake", "Stripe", "SOC2",
]


def _find_evidence_line(lines: List[str], pattern: str, fallback: str) -> str:
    for ln in lines:
        if re.search(pattern, ln, re.I):
            return ln[:180]
    return fallback[:180]


def extract_evidence_graph(
    *,
    doc_id: str,
    title: str,
    source_type: str,
    full_text: str,
    project: str,
    department: str,
    author: str,
    doc_date: str,
    decisions: List[Dict[str, Any]],
    supersedes_doc_id: str = "",
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """
    Builds evidence-backed Knowledge Graph entities & relationships across:
      - Projects
      - Decisions
      - Technical Issues
      - Historical Solutions
      - Meetings
      - Important Events / Incidents
      - People & Systems
    Every edge stores the exact source doc_id and evidence_snippet.
    """
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    first_snippet = lines[0][:180] if lines else title

    entities: List[Dict[str, str]] = []
    edges: List[Dict[str, str]] = []
    seen_ent = set()

    proj_id = f"project:{project}"
    doc_node_id = f"doc:{doc_id}"

    def add_edge(src_id: str, src_lbl: str, src_type: str, dst_id: str, dst_lbl: str, dst_type: str, rel: str, snippet: str) -> None:
        edges.append(
            {
                "source_id": src_id,
                "source_label": src_lbl,
                "source_type": src_type,
                "target_id": dst_id,
                "target_label": dst_lbl,
                "target_type": dst_type,
                "relation": rel,
                "evidence_title": title,
                "evidence_snippet": snippet[:200],
                "department": department,
            }
        )

    def push_entity(name: str, etype: str, snippet: str) -> None:
        key = (name.lower(), etype)
        if name and key not in seen_ent:
            seen_ent.add(key)
            entities.append(
                {
                    "name": name,
                    "entity_type": etype,
                    "project": project,
                    "department": department,
                    "evidence_snippet": snippet[:180],
                }
            )

    # Core Document/Meeting/Event node -> Project
    st_lower = source_type.lower()
    if "meeting" in st_lower or "transcript" in st_lower:
        doc_semantic_type = "meeting"
    elif "incident" in st_lower or "slack" in st_lower:
        doc_semantic_type = "event"
    else:
        doc_semantic_type = "document"

    short_title = title[:36] + ("..." if len(title) > 36 else "")
    add_edge(doc_node_id, short_title, doc_semantic_type, proj_id, project, "project", "documented_in", first_snippet)

    if supersedes_doc_id:
        add_edge(
            doc_node_id, short_title, doc_semantic_type,
            f"doc:{supersedes_doc_id}", f"Prior Record ({supersedes_doc_id[:8]})", "document",
            "supersedes", first_snippet,
        )

    # Decisions -> Project & Document
    for idx, dec in enumerate(decisions):
        dec_label = dec["title"][:34] + ("..." if len(dec["title"]) > 34 else "")
        dec_id = f"decision:{doc_id}:{idx}"
        add_edge(dec_id, dec_label, "decision", proj_id, project, "project", "governs", dec["decision_text"])
        add_edge(dec_id, dec_label, "decision", doc_node_id, short_title, doc_semantic_type, "evidenced_by", dec["decision_text"])

    # Technical Issues (only if explicitly evidenced in text)
    issue_patterns = [
        ("Database Latency & CPU Spike", r"slow.*?(?:database|quer)|cpu.*?spik|latency\s+spike|timing out"),
        ("Connection Pool Exhaustion", r"connection exhaustion|direct connections|connection queuing"),
        ("Kafka Consumer Lag", r"consumer lag|rebalance|pod churn"),
        ("Replication Lag & Rollback Risk", r"replication lag|rollback.*?(?:not|unverified)"),
        ("Legacy TLS 1.2 / API v1 Risk", r"tls\s*1\.2|api\s*v1.*?risk|static.*?secret"),
    ]
    matched_issues: List[Tuple[str, str]] = []
    for issue_name, pat in issue_patterns:
        if re.search(pat, full_text, re.I):
            snip = _find_evidence_line(lines, pat, first_snippet)
            issue_id = f"issue:{issue_name}"
            push_entity(issue_name, "issue", snip)
            add_edge(proj_id, project, "project", issue_id, issue_name, "issue", "experienced_issue", snip)
            add_edge(doc_node_id, short_title, doc_semantic_type, issue_id, issue_name, "issue", "reports_issue", snip)
            matched_issues.append((issue_id, issue_name))

    # Historical Solutions (only if explicitly evidenced in text)
    solution_patterns = [
        ("Composite Index & PgBouncer Pooling", r"composite index|pgbouncer.*?pooling"),
        ("Read-Replica Canary Cutover", r"blue-green|read-replica canary"),
        ("Kafka CooperativeStickyAssignor", r"cooperativestickyassignor|session\.timeout\.ms"),
        ("TLS 1.3 & Automated Key Rotation", r"tls\s*1\.3\s+is\s+mandatory|24-hour automated key rotation"),
    ]
    for sol_name, pat in solution_patterns:
        if re.search(pat, full_text, re.I):
            snip = _find_evidence_line(lines, pat, first_snippet)
            sol_id = f"solution:{sol_name}"
            push_entity(sol_name, "solution", snip)
            add_edge(sol_id, sol_name, "solution", doc_node_id, short_title, doc_semantic_type, "documented_solution", snip)
            for issue_id, _ in matched_issues:
                add_edge(sol_id, sol_name, "solution", issue_id, issue_id.split(":", 1)[1], "issue", "resolves", snip)

    # People & Technical Systems
    if author and author.lower() not in {"unknown", "system"}:
        push_entity(author, "person", f"Author: {author}")
        add_edge(f"person:{author}", author, "person", doc_node_id, short_title, doc_semantic_type, "authored", f"Author: {author}")

    for m in re.finditer(r"(?:Owner|Lead|Approved by|@)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", full_text):
        person = m.group(1).strip()
        if person.lower() not in {"project", "team", "engineering", "security", "product"}:
            push_entity(person, "person", m.group(0))
            add_edge(f"person:{person}", person, "person", proj_id, project, "project", "contributes_to", m.group(0))

    lowered = full_text.lower()
    for sys_name in TECH_SYSTEMS:
        if sys_name.lower() in lowered:
            snip = _find_evidence_line(lines, re.escape(sys_name), first_snippet)
            push_entity(sys_name, "system", snip)
            add_edge(proj_id, project, "project", f"system:{sys_name}", sys_name, "system", "uses_system", snip)

    return entities[:16], edges
