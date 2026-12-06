import re
from typing import Any, Dict, List


def extract_decision_dna(
    *,
    doc_id: str,
    title: str,
    filename: str,
    full_text: str,
    project: str,
    department: str,
    author: str,
    doc_date: str,
) -> List[Dict[str, Any]]:
    """
    Extracts structured Decision DNA from source text without inventing missing fields.
    Captures:
      - decision_text (statement)
      - doc_date
      - project
      - reasoning
      - supporting_evidence
      - alternatives_considered
      - expected_outcome
      - original source (doc_id / filename / title)
    """
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]

    dec_re = re.compile(
        r"^(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s*:\s*)?(?:decision|decided|resolution|approved|policy|recommendation|conclusion)\s*[:\-]\s*(.+)$",
        re.IGNORECASE,
    )
    reason_re = re.compile(r"^(?:reason(?:ing)?|rationale|why)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    evidence_re = re.compile(r"^(?:supporting evidence|evidence|root cause|findings|context)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    alt_re = re.compile(r"^(?:alternatives? considered|alternatives?|options? considered)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    outcome_re = re.compile(r"^(?:expected outcome|outcome|impact|result)\s*[:\-]\s*(.+)$", re.IGNORECASE)

    shared_evidence = "Not documented"
    shared_alt = "Not documented"
    shared_outcome = "Not documented"
    shared_reason = "Not documented"

    for ln in lines:
        if m := evidence_re.match(ln):
            shared_evidence = m.group(1).strip()
        elif m := alt_re.match(ln):
            shared_alt = m.group(1).strip()
        elif m := outcome_re.match(ln):
            shared_outcome = m.group(1).strip()
        elif m := reason_re.match(ln):
            if shared_reason == "Not documented":
                shared_reason = m.group(1).strip()

    decisions: List[Dict[str, Any]] = []
    for idx, line in enumerate(lines):
        m = dec_re.match(line)
        if not m:
            continue

        stmt = m.group(1).strip()
        reasoning = "Not documented"
        evidence = shared_evidence
        alternatives = shared_alt
        outcome = shared_outcome

        # Inspect neighboring lines directly after this decision
        for offset in range(1, 5):
            if idx + offset >= len(lines):
                break
            nxt = lines[idx + offset]
            if dec_re.match(nxt):
                break
            if rm := reason_re.match(nxt):
                reasoning = rm.group(1).strip()
            elif em := evidence_re.match(nxt):
                evidence = em.group(1).strip()
            elif am := alt_re.match(nxt):
                alternatives = am.group(1).strip()
            elif om := outcome_re.match(nxt):
                outcome = om.group(1).strip()

        if reasoning == "Not documented":
            because_split = re.split(r"\bbecause\b|\bdue to\b", stmt, maxsplit=1, flags=re.IGNORECASE)
            if len(because_split) == 2 and because_split[1].strip():
                reasoning = because_split[1].strip()
            elif shared_reason != "Not documented":
                reasoning = shared_reason

        decisions.append(
            {
                "doc_id": doc_id,
                "project": project,
                "department": department,
                "title": stmt[:72],
                "decision_text": stmt,
                "reasoning": reasoning,
                "supporting_evidence": evidence,
                "alternatives_considered": alternatives,
                "expected_outcome": outcome,
                "owner": author or "Not documented",
                "doc_date": doc_date,
                "status": "active",
                "original_source": f"{title} ({filename})",
            }
        )

    # Conservative fallback: only capture explicit decision verbs in sentences, never invent missing fields
    if not decisions:
        for sentence in re.split(r"(?<=[.!?])\s+", full_text):
            if re.search(r"\b(decided|approved|postponed|mandated|standardized|adopted|deprecated|resolved)\b", sentence, re.I):
                clean = sentence.strip()
                if 20 <= len(clean) <= 320:
                    decisions.append(
                        {
                            "doc_id": doc_id,
                            "project": project,
                            "department": department,
                            "title": clean[:72],
                            "decision_text": clean,
                            "reasoning": shared_reason,
                            "supporting_evidence": shared_evidence,
                            "alternatives_considered": shared_alt,
                            "expected_outcome": shared_outcome,
                            "owner": author or "Not documented",
                            "doc_date": doc_date,
                            "status": "active",
                            "original_source": f"{title} ({filename})",
                        }
                    )
                    if len(decisions) >= 3:
                        break

    return decisions[:6]
