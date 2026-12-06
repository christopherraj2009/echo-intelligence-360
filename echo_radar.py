import re
from typing import Any, Dict, List, Set, Tuple

from database import add_alert

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "this", "that", "these", "those", "it", "its", "as", "we", "our", "they",
    "their", "will", "would", "could", "should", "can", "has", "have", "had",
    "not", "no", "yes", "if", "then", "than", "into", "about", "what", "when",
    "where", "who", "why", "how", "all", "any", "more", "most", "some", "such",
    "team", "project", "document", "report", "date", "owner", "summary",
}

ISSUE_KEYWORDS = {
    "latency", "timeout", "outage", "exhaustion", "cpu", "lag", "rebalance",
    "slowdown", "bottleneck", "failure", "error", "overflow", "deadlock",
    "rollback", "vulnerability", "compliance", "deprecated", "tls", "pgbouncer",
    "postgresql", "kafka", "redis", "migration", "connection", "pooling",
}


def extract_radar_topics(title: str, full_text: str) -> Tuple[Set[str], Set[str]]:
    """Extracts meaningful domain topics and technical issue indicators."""
    tokens = {
        t
        for t in re.findall(r"[a-z0-9]{3,}", f"{title} {full_text[:2000]}".lower())
        if t not in STOPWORDS
    }
    issues = tokens & ISSUE_KEYWORDS
    return tokens, issues


def run_echo_radar_on_ingest(
    new_doc: Dict[str, Any],
    full_text: str,
    existing_docs_with_text: List[Tuple[Dict[str, Any], str]],
) -> List[str]:
    """
    ECHO RADAR: Proactive Knowledge Discovery.
    On every new document or project update:
      1. Extracts topics & technical issues.
      2. Checks same-project memory evolution.
      3. Searches historical cross-project organizational records.
      4. Explains the connection and stores deduplicated discovery cards for review.
    Returns list of superseded doc_ids.
    """
    new_tokens, new_issues = extract_radar_topics(new_doc["title"], full_text)
    lower_new = full_text.lower()
    superseded_ids: List[str] = []

    for old, old_text in existing_docs_with_text:
        if old["doc_id"] == new_doc["doc_id"]:
            continue

        old_tokens, old_issues = extract_radar_topics(old["title"], old_text)

        # 1. Memory Evolution (same project update)
        if old["project"].lower() == new_doc["project"].lower() and old["status"] == "active":
            union_len = max(len(new_tokens | old_tokens), 1)
            overlap_ratio = len(new_tokens & old_tokens) / union_len
            explicit_update = bool(re.search(r"\b(update|supersede|revised|phase 2|v2|follow-up|follow up)\b", lower_new))
            if (explicit_update or overlap_ratio >= 0.28) and new_doc["doc_date"] >= old["doc_date"]:
                superseded_ids.append(old["doc_id"])
                add_alert(
                    title=f"Memory Evolved in {new_doc['project']}",
                    category="evolution",
                    summary=f"'{new_doc['title']}' ({new_doc['doc_date']}) updates earlier record '{old['title']}' ({old['doc_date']}).",
                    explanation=(
                        f"Both records belong to {new_doc['project']} and share {len(new_tokens & old_tokens)} topic terms. "
                        "Historical decision context is preserved while marking the newer record active."
                    ),
                    related_doc_ids=[old["doc_id"], new_doc["doc_id"]],
                    source_doc_id=new_doc["doc_id"],
                    target_doc_id=old["doc_id"],
                    relation_type="evolution",
                    topics=sorted(list(new_tokens & old_tokens))[:6],
                    project=new_doc["project"],
                    department=new_doc["access_level"],
                )
                continue

        # 2. Cross-Project Proactive Discovery (Echo Radar)
        if old["project"].lower() != new_doc["project"].lower():
            shared_topics = new_tokens & old_tokens
            shared_issues = new_issues & old_issues

            if len(shared_issues) >= 2 or len(shared_topics) >= 6:
                highlight = sorted(list(shared_issues or shared_topics))[:5]
                dept = (
                    "Public"
                    if old["access_level"] == "Public" and new_doc["access_level"] == "Public"
                    else new_doc["access_level"]
                )
                explanation = (
                    f"Echo Radar detected shared technical themes ({', '.join(highlight)}) between "
                    f"'{new_doc['title']}' ({new_doc['project']}, {new_doc['doc_date']}) and historical record "
                    f"'{old['title']}' ({old['project']}, {old['doc_date']}). Review the earlier documented solution/decision before duplicating investigation."
                )
                add_alert(
                    title=f"Echo Radar: {old['project']} → {new_doc['project']}",
                    category="forgotten_knowledge",
                    summary=f"Related historical record '{old['title']}' ({old['doc_date']}) shares: {', '.join(highlight)}.",
                    explanation=explanation,
                    related_doc_ids=[old["doc_id"], new_doc["doc_id"]],
                    source_doc_id=new_doc["doc_id"],
                    target_doc_id=old["doc_id"],
                    relation_type="cross_project_match",
                    topics=highlight,
                    project=new_doc["project"],
                    department=dept,
                )

    return superseded_ids
