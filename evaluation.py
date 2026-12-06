import re
from typing import Any, Dict, List


def evaluate_rag_response(
    *,
    query: str,
    answer: str,
    sources: List[Dict[str, Any]],
    hits: List[Dict[str, Any]],
    insufficient_evidence: bool = False,
) -> Dict[str, Any]:
    """
    Evaluates a RAG response across the 3 core AI criteria:
      1. Retrieval Relevance: mean hybrid retrieval score of top hits.
      2. Citation Correctness: whether inline [S#] citations reference valid sources and align with content.
      3. Unsupported-Answer Handling: verifies insufficient evidence is flagged instead of fabricating.
    """
    if not sources or not hits:
        disclosed_insufficient = bool(
            re.search(r"no matching|insufficient|not documented|could not find|no historical|not enough", answer, re.I)
        )
        return {
            "retrieval_relevance": 0.0,
            "citation_correctness": 1.0 if disclosed_insufficient else 0.0,
            "unsupported_answer_handled": disclosed_insufficient,
            "grounding_score": 1.0 if disclosed_insufficient else 0.0,
            "confidence": "Low",
            "hallucination_risk": "Low" if disclosed_insufficient else "High",
            "citations_used": [],
            "invalid_citations": [],
            "avg_retrieval_score": 0.0,
        }

    # 1. Retrieval Relevance
    scores = [float(h.get("score", 0.0)) for h in hits]
    top_score = max(scores)
    avg_ret = sum(scores) / len(scores)
    retrieval_relevance = round(min(1.0, (0.6 * top_score + 0.4 * avg_ret) * 1.45), 2)

    # 2. Citation Correctness
    valid_ids = {s["id"] for s in sources}
    found_citations = sorted(set(re.findall(r"\[S\d+\]", answer)))
    valid_citations = [c for c in found_citations if c in valid_ids]
    invalid_citations = [c for c in found_citations if c not in valid_ids]

    if not found_citations:
        citation_correctness = 0.0
    else:
        precision = len(valid_citations) / len(found_citations)
        coverage = min(len(valid_citations) / min(len(sources), 3), 1.0)
        citation_correctness = round(0.7 * precision + 0.3 * coverage, 2)

    # 3. Lexical grounding & Unsupported-Answer Handling
    ans_words = {w for w in re.findall(r"[a-z0-9]{4,}", answer.lower())}
    ctx_words = {w for w in re.findall(r"[a-z0-9]{4,}", " ".join(s["content"] for s in sources).lower())}
    lexical_overlap = len(ans_words & ctx_words) / max(len(ans_words), 1) if ans_words else 0.0

    low_relevance_flag = top_score < 0.28 or insufficient_evidence
    disclosed_gap = bool(
        re.search(r"insufficient|not documented|limited evidence|gaps|verify", answer, re.I)
    )
    unsupported_handled = (not low_relevance_flag) or disclosed_gap

    grounding_score = round(
        min(1.0, 0.40 * lexical_overlap + 0.35 * citation_correctness + 0.25 * retrieval_relevance),
        2,
    )

    if grounding_score >= 0.62 and valid_citations and not invalid_citations and not low_relevance_flag:
        confidence = "High"
        risk = "Low"
    elif grounding_score >= 0.35 and unsupported_handled:
        confidence = "Medium"
        risk = "Moderate"
    else:
        confidence = "Low"
        risk = "High" if not unsupported_handled else "Moderate"

    return {
        "retrieval_relevance": retrieval_relevance,
        "citation_correctness": citation_correctness,
        "unsupported_answer_handled": unsupported_handled,
        "grounding_score": grounding_score,
        "confidence": confidence,
        "hallucination_risk": risk,
        "citations_used": valid_citations,
        "invalid_citations": invalid_citations,
        "avg_retrieval_score": round(avg_ret, 3),
    }


def run_evaluation_suite(search_fn, answer_fn, allowed_departments: List[str]) -> Dict[str, Any]:
    """Runs benchmark probes across supported, multi-source, and unsupported queries."""
    test_cases = [
        {
            "name": "Decision Reasoning Retrieval",
            "query": "Why was the PostgreSQL 16 migration postponed in Q2 and approved in Q3?",
            "expect_hits": True,
        },
        {
            "name": "Cross-Project Solution Retrieval",
            "query": "How did Checkout-Service fix slow PostgreSQL queries and connection exhaustion?",
            "expect_hits": True,
        },
        {
            "name": "Conflicting Policy Detection",
            "query": "Is TLS 1.2 or Legacy API v1 supported for partner webhooks?",
            "expect_hits": True,
        },
        {
            "name": "Unsupported Query Handling",
            "query": "What is the office cafeteria lunch menu for Mars colony in 2035?",
            "expect_hits": False,
        },
    ]

    results = []
    for tc in test_cases:
        hits = search_fn(tc["query"], allowed_departments, top_k=4)
        res = answer_fn(tc["query"], hits)
        ev = res["evaluation"]

        if tc["expect_hits"]:
            passed = len(hits) > 0 and ev["citation_correctness"] >= 0.5 and ev["grounding_score"] >= 0.35
        else:
            passed = ev["unsupported_answer_handled"] is True

        results.append(
            {
                "case": tc["name"],
                "query": tc["query"],
                "passed": passed,
                "hit_count": len(hits),
                "retrieval_relevance": ev["retrieval_relevance"],
                "citation_correctness": ev["citation_correctness"],
                "unsupported_handled": ev["unsupported_answer_handled"],
                "grounding_score": ev["grounding_score"],
                "confidence": ev["confidence"],
            }
        )

    passed_count = sum(1 for r in results if r["passed"])
    return {
        "total_cases": len(results),
        "passed_cases": passed_count,
        "pass_rate": round(passed_count / max(len(results), 1), 2),
        "cases": results,
    }
