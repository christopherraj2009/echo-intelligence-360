import re
from typing import Any, Dict, List, Tuple

from database import add_alert, save_conflict

# (topic, conflict_type, pattern_a, pattern_b, severity, explanation)
CONFLICT_RULES: List[Tuple[str, str, str, str, str, str]] = [
    (
        "TLS Encryption Standard",
        "policy",
        r"\btls\s*1\.2\b.*?(?:allowed|supported|acceptable|default)",
        r"\btls\s*1\.3\b.*?(?:mandatory|required|enforced|only)",
        "high",
        "One document allows TLS 1.2 while another mandates TLS 1.3 only. Neither is automatically overridden; review both before onboarding or deployment.",
    ),
    (
        "API Versioning & Deprecation",
        "technical_decision",
        r"\bv1\b.*?(?:supported|retained|active|keep)",
        r"\bv1\b.*?(?:deprecated|sunset|decommission|removed)",
        "high",
        "Conflicting lifecycle status for Legacy API v1 across engineering/product and security records.",
    ),
    (
        "Database Connection Pooling Procedure",
        "procedure",
        r"(?:direct connections|no pool|max_connections\s*=\s*500|pool disabled)",
        r"(?:pgbouncer|connection pool|max_connections\s*=\s*100|pooled)",
        "medium",
        "Operational records describe opposing connection-handling approaches (direct unpooled connections vs. PgBouncer pooling).",
    ),
    (
        "Deployment & Rollback Procedure",
        "procedure",
        r"(?:manual ssh|direct production push|skip staging)",
        r"(?:blue-green|canary|automated rollback|ci/cd gate)",
        "medium",
        "Legacy manual deployment procedure conflicts with automated canary/rollback requirements.",
    ),
    (
        "Database Migration Status",
        "technical_decision",
        r"(?:postpone|delay|halt|freeze).*?migration|migration.*?(?:postponed|delayed|on hold)",
        r"(?:approved|proceed|scheduled|execute).*?migration|migration.*?(?:approved|live|rollout)",
        "medium",
        "Conflicting database migration decisions across non-superseding project documents.",
    ),
]

DEADLINE_RE = re.compile(
    r"(?:deadline|target date|launch date|due date|cutover|scheduled for|before)\s*[:\-]?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2}|Q[1-4]\s+\d{4})",
    re.IGNORECASE,
)


def detect_memory_conflicts(
    new_doc: Dict[str, Any],
    full_text: str,
    existing_docs_with_text: List[Tuple[Dict[str, Any], str]],
    superseded_doc_ids: set,
) -> int:
    """
    Compares a newly ingested document against historical documents to detect:
      - Contradictory project deadlines
      - Changed technical decisions
      - Outdated procedures
      - Conflicting policies
    Never silently decides which document is correct.
    """
    lower_new = full_text.lower()
    new_deadlines = {m.group(1).strip() for m in DEADLINE_RE.finditer(full_text)}
    found_count = 0

    for old, old_text in existing_docs_with_text:
        if old["doc_id"] == new_doc["doc_id"] or old["doc_id"] in superseded_doc_ids:
            continue

        lower_old = old_text.lower()

        # 1. Rule-based technical/procedure/policy conflicts
        for topic, ctype, pat_a, pat_b, severity, desc in CONFLICT_RULES:
            new_a = bool(re.search(pat_a, lower_new, re.S))
            new_b = bool(re.search(pat_b, lower_new, re.S))
            old_a = bool(re.search(pat_a, lower_old, re.S))
            old_b = bool(re.search(pat_b, lower_old, re.S))

            if (new_a and not new_b and old_b and not old_a) or (new_b and not new_a and old_a and not old_b):
                save_conflict(
                    {
                        "topic": topic,
                        "conflict_type": ctype,
                        "severity": severity,
                        "doc_a_id": old["doc_id"],
                        "doc_a_title": old["title"],
                        "doc_a_excerpt": old_text[:240],
                        "doc_a_date": old["doc_date"],
                        "doc_b_id": new_doc["doc_id"],
                        "doc_b_title": new_doc["title"],
                        "doc_b_excerpt": full_text[:240],
                        "doc_b_date": new_doc["doc_date"],
                        "description": desc,
                    }
                )
                add_alert(
                    title=f"Conflict Detected: {topic}",
                    category="conflict",
                    summary=f"'{new_doc['title']}' ({new_doc['doc_date']}) conflicts with '{old['title']}' ({old['doc_date']}).",
                    explanation=desc,
                    related_doc_ids=[old["doc_id"], new_doc["doc_id"]],
                    source_doc_id=new_doc["doc_id"],
                    target_doc_id=old["doc_id"],
                    relation_type=f"conflict:{topic}",
                    topics=[topic, ctype],
                    project=new_doc["project"],
                    department=new_doc["access_level"],
                )
                found_count += 1

        # 2. Contradictory project deadlines within same project (non-superseding)
        if old["project"].lower() == new_doc["project"].lower() and new_deadlines:
            old_deadlines = {m.group(1).strip() for m in DEADLINE_RE.finditer(old_text)}
            if old_deadlines and new_deadlines != old_deadlines:
                desc = (
                    f"Contradictory deadlines found for {new_doc['project']}: "
                    f"'{', '.join(sorted(old_deadlines))}' vs '{', '.join(sorted(new_deadlines))}'. "
                    "Both source documents are shown so reviewers can confirm the active schedule."
                )
                save_conflict(
                    {
                        "topic": f"{new_doc['project']} Deadline Mismatch",
                        "conflict_type": "deadline",
                        "severity": "high",
                        "doc_a_id": old["doc_id"],
                        "doc_a_title": old["title"],
                        "doc_a_excerpt": old_text[:240],
                        "doc_a_date": old["doc_date"],
                        "doc_b_id": new_doc["doc_id"],
                        "doc_b_title": new_doc["title"],
                        "doc_b_excerpt": full_text[:240],
                        "doc_b_date": new_doc["doc_date"],
                        "description": desc,
                    }
                )
                found_count += 1

    return found_count
