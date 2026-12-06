import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from google import genai
from openai import OpenAI

from database import get_all_settings, list_conflicts
from evaluation import evaluate_rag_response

load_dotenv()


def get_ai_runtime_config() -> Dict[str, str]:
    """Resolves AI provider settings from DB settings with .env fallbacks."""
    settings = get_all_settings()
    gemini_key = settings.get("gemini_api_key") or os.getenv("GEMINI_API_KEY", "")
    llm_key = settings.get("llm_api_key") or os.getenv("LLM_API_KEY", "")
    base_url = settings.get("llm_base_url") or os.getenv("LLM_BASE_URL", "")
    model = settings.get("llm_model") or os.getenv("LLM_MODEL", "")
    provider = (settings.get("ai_provider") or os.getenv("AI_PROVIDER", "auto")).lower()

    if provider == "auto":
        if gemini_key.strip():
            provider = "gemini"
        elif llm_key.strip():
            provider = "openai"
        else:
            provider = "grounded_local"

    if not model:
        model = "gemini-2.5-flash" if provider == "gemini" else "gpt-4o-mini"

    return {
        "provider": provider,
        "gemini_key": gemini_key.strip(),
        "llm_key": llm_key.strip(),
        "base_url": base_url.strip(),
        "model": model.strip(),
        "company_name": settings.get("company_name", "NexusCore Technologies"),
    }


def is_external_ai_configured() -> Tuple[bool, str, str]:
    cfg = get_ai_runtime_config()
    if cfg["provider"] == "gemini" and cfg["gemini_key"]:
        return True, "gemini", cfg["model"]
    if cfg["provider"] == "openai" and cfg["llm_key"]:
        return True, "openai", cfg["model"]
    return False, "grounded_local", "Echo Grounded Evidence Synthesizer"


def _call_llm(prompt: str, temperature: float = 0.2) -> Tuple[Optional[str], str, Optional[str]]:
    cfg = get_ai_runtime_config()
    provider = cfg["provider"]

    if provider == "gemini" and cfg["gemini_key"]:
        try:
            client = genai.Client(api_key=cfg["gemini_key"])
            resp = client.models.generate_content(model=cfg["model"], contents=prompt)
            return resp.text, f"gemini ({cfg['model']})", None
        except Exception as exc:
            return None, "grounded_local", f"Gemini error: {exc}"

    if provider == "openai" and cfg["llm_key"]:
        try:
            kwargs: Dict[str, Any] = {"api_key": cfg["llm_key"]}
            if cfg["base_url"]:
                kwargs["base_url"] = cfg["base_url"]
            client = OpenAI(**kwargs)
            resp = client.chat.completions.create(
                model=cfg["model"],
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
            )
            return resp.choices[0].message.content, f"openai ({cfg['model']})", None
        except Exception as exc:
            return None, "grounded_local", f"OpenAI error: {exc}"

    return None, "grounded_local", None


def format_context_and_sources(hits: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]]]:
    context_blocks: List[str] = []
    sources_meta: List[Dict[str, Any]] = []

    for idx, hit in enumerate(hits, start=1):
        label = f"[S{idx}]"
        meta = hit["metadata"]
        content = hit["content"]
        status = meta.get("doc_status", "active")
        context_blocks.append(
            f"{label} Title: {meta.get('title', meta.get('filename'))} | "
            f"Project: {meta.get('project')} | Dept: {meta.get('department')} | "
            f"Date: {meta.get('doc_date')} | Author: {meta.get('author')} | "
            f"Status: {status}\nContent:\n{content}"
        )
        sources_meta.append(
            {
                "id": label,
                "doc_id": meta.get("doc_id", ""),
                "title": meta.get("title", meta.get("filename", "")),
                "filename": meta.get("filename", ""),
                "source_type": meta.get("source_type", "Document"),
                "project": meta.get("project", ""),
                "department": meta.get("department", ""),
                "author": meta.get("author", ""),
                "doc_date": meta.get("doc_date", ""),
                "page": meta.get("page", 1),
                "status": status,
                "score": hit.get("score", 0.0),
                "matched_terms": hit.get("matched_terms", []),
                "content": content,
            }
        )

    return "\n\n".join(context_blocks), sources_meta


def _find_conflicts_among_sources(sources: List[Dict[str, Any]], allowed_departments: List[str]) -> List[Dict[str, Any]]:
    doc_ids = {s["doc_id"] for s in sources if s.get("doc_id")}
    if len(doc_ids) < 2:
        return []
    all_conflicts = list_conflicts(allowed_departments)
    return [c for c in all_conflicts if c["doc_a_id"] in doc_ids or c["doc_b_id"] in doc_ids]


def _synthesize_grounded_answer(
    question: str,
    sources: List[Dict[str, Any]],
    hits: List[Dict[str, Any]],
    relevant_conflicts: List[Dict[str, Any]],
    is_discovery: bool = False,
) -> str:
    """
    Structured local synthesis that:
      - Separates Verified Facts from Interpretations
      - Explicitly surfaces Conflicting Evidence
      - Discloses Insufficient Evidence when retrieval relevance is weak
    """
    q_terms = {t for t in re.findall(r"[a-z0-9]{3,}", question.lower())}
    top_score = max((float(h.get("score", 0.0)) for h in hits), default=0.0)
    insufficient = top_score < 0.28

    fact_lines: List[str] = []
    superseded_lines: List[str] = []

    for src in sources:
        sid = src["id"]
        lines = [ln.strip() for ln in re.split(r"(?<=[.!?])\s+|\n+", src["content"]) if len(ln.strip()) > 18]
        scored = []
        for ln in lines:
            l_terms = {t for t in re.findall(r"[a-z0-9]{3,}", ln.lower())}
            overlap = len(q_terms & l_terms)
            if re.search(r"\b(decision|decided|root cause|fix|solution|resolved|approved|postponed|reason|mandatory|recommended)\b", ln, re.I):
                overlap += 2
            scored.append((overlap, ln))
        scored.sort(key=lambda x: x[0], reverse=True)
        excerpt = " ".join(ln for _, ln in scored[:2]) if scored else src["content"][:220]

        entry = f"- {sid} **{src['title']}** (*{src['project']} · {src['doc_date']}*): {excerpt}"
        if src.get("status") == "superseded":
            superseded_lines.append(f"{entry} *(Superseded historical context)*")
        else:
            fact_lines.append(entry)

    sections: List[str] = []

    if insufficient:
        sections.append(
            "### Limited Evidence Found\n"
            f"The closest records found have low relevance (`{top_score:.2f}`) to your exact question, "
            "so there isn't enough documented evidence to give a complete answer yet. Here is the closest related context:"
        )

    heading = "### Related Past Work & Solutions" if is_discovery else "### What Company Records Show"
    sections.append(heading + "\n" + ("\n".join(fact_lines) if fact_lines else "- Only older superseded records matched directly."))

    if superseded_lines:
        sections.append("### Earlier History (Since Updated)\n" + "\n".join(superseded_lines))

    if relevant_conflicts:
        conf_bullets = [
            f"- **Conflicting Guidance ({c['topic']}):** '{c['doc_a_title']}' ({c['doc_a_date']}) vs. '{c['doc_b_title']}' ({c['doc_b_date']}) — {c['description']}"
            for c in relevant_conflicts[:3]
        ]
        sections.append("### Conflicting Information Across Documents\n" + "\n".join(conf_bullets))

    if is_discovery:
        sections.append(
            "### Why This Matters for Your Current Work\n"
            "Earlier teams ran into similar bottlenecks or policy boundaries and documented what worked. "
            "Reviewing the referenced records above can save repeated troubleshooting."
        )
    elif not insufficient:
        sections.append(
            "### Summary & Context\n"
            f"Taken together, the {len(sources)} cited document(s) above directly support these findings"
            + ("—though the conflicting records flagged above should be confirmed with the document owners." if relevant_conflicts else ".")
        )

    return "\n\n".join(sections)


def answer_question(
    question: str,
    hits: List[Dict[str, Any]],
    history: Optional[List[Dict[str, Any]]] = None,
    user_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    start_t = time.perf_counter()
    cfg = get_ai_runtime_config()
    allowed = (user_context or {}).get("allowed_departments", ["*"])

    if not hits:
        answer_text = (
            "Insufficient evidence: No matching organizational records were found within your department clearance. "
            "Avoid guessing—upload or capture relevant documents first."
        )
        evaluation = evaluate_rag_response(
            query=question,
            answer=answer_text,
            sources=[],
            hits=[],
            insufficient_evidence=True,
        )
        return {
            "answer": answer_text,
            "response_mode": "insufficient_evidence",
            "sources": [],
            "warnings": ["No matching documents found in accessible organizational memory."],
            "evaluation": evaluation,
            "latency_ms": int((time.perf_counter() - start_t) * 1000),
        }

    top_score = max(float(h.get("score", 0.0)) for h in hits)
    insufficient_flag = top_score < 0.28
    context_text, sources = format_context_and_sources(hits)
    relevant_conflicts = _find_conflicts_among_sources(sources, allowed)

    history_block = ""
    if history:
        history_block = "\n".join(f"{m['role'].upper()}: {m['content'][:400]}" for m in history[-4:])

    conflict_note = ""
    if relevant_conflicts:
        conflict_note = "\nKnown Conflicts Involving Retrieved Sources:\n" + "\n".join(
            f"- {c['topic']}: {c['doc_a_title']} vs {c['doc_b_title']} ({c['description']})"
            for c in relevant_conflicts[:3]
        )

    prompt = f"""You are Echo, the Grounded Organizational Memory AI for {cfg['company_name']}.
Answer using ONLY the retrieved context below. Never fabricate facts, dates, or owners.
Structure your response clearly into:
- **Verified Facts**: Direct statements from the sources with inline citations [S1], [S2], etc.
- **Analytical Interpretation**: Brief synthesis clearly labeled as interpretation.
- **Conflicting Evidence** (if applicable): Highlight any contradictions without silently choosing a winner.
- **Insufficient Evidence** (if context lacks details to answer part of the query): State clearly what is missing.

Recent Conversation History:
{history_block or 'None'}

Retrieved Organizational Memory:
{context_text}
{conflict_note}

Current Question: {question}
"""

    llm_text, mode, err = _call_llm(prompt, temperature=0.2)
    warnings: List[str] = []
    if err:
        warnings.append(err)

    if llm_text:
        final_answer = llm_text
    else:
        final_answer = _synthesize_grounded_answer(
            question, sources, hits, relevant_conflicts, is_discovery=False
        )
        if not err:
            warnings.append("Running in Local Grounded Synthesis mode (add Gemini or OpenAI credentials in Admin → AI Settings for generative synthesis).")

    evaluation = evaluate_rag_response(
        query=question,
        answer=final_answer,
        sources=sources,
        hits=hits,
        insufficient_evidence=insufficient_flag,
    )
    latency_ms = int((time.perf_counter() - start_t) * 1000)

    return {
        "answer": final_answer,
        "response_mode": mode,
        "sources": sources,
        "warnings": warnings,
        "evaluation": evaluation,
        "latency_ms": latency_ms,
        "follow_up_suggestions": generate_followup_suggestions(question, sources, relevant_conflicts),
    }


def discover_forgotten_knowledge(
    problem: str,
    hits: List[Dict[str, Any]],
    current_project: Optional[str] = None,
    allowed_departments: Optional[List[str]] = None,
) -> Dict[str, Any]:
    start_t = time.perf_counter()
    cfg = get_ai_runtime_config()

    if not hits:
        answer_text = "Insufficient evidence: No historical cross-project matches were found for this scenario yet."
        evaluation = evaluate_rag_response(
            query=problem, answer=answer_text, sources=[], hits=[], insufficient_evidence=True
        )
        return {
            "answer": answer_text,
            "response_mode": "insufficient_evidence",
            "sources": [],
            "warnings": ["No matching historical records available."],
            "evaluation": evaluation,
            "latency_ms": int((time.perf_counter() - start_t) * 1000),
        }

    context_text, sources = format_context_and_sources(hits)
    relevant_conflicts = _find_conflicts_among_sources(sources, allowed_departments or ["*"])

    prompt = f"""You are ECHO RADAR — the Proactive Forgotten Knowledge Discovery engine for {cfg['company_name']}.
Analyze the team's current problem and surface relevant historical records from other projects.
Separate **Verified Historical Facts** (with [S1], [S2] citations) from **Analytical Interpretation (Why It Matters Now)**, and flag any **Conflicting Evidence** or **Insufficient Evidence** without inventing details.

Current Activity (Project: {current_project or 'Active Workstream'}):
{problem}

Historical Organizational Records:
{context_text}
"""

    llm_text, mode, err = _call_llm(prompt, temperature=0.3)
    warnings: List[str] = []
    if err:
        warnings.append(err)

    if llm_text:
        final_answer = llm_text
    else:
        final_answer = _synthesize_grounded_answer(
            problem, sources, hits, relevant_conflicts, is_discovery=True
        )
        if not err:
            warnings.append("Running in Local Grounded Echo Radar mode.")

    evaluation = evaluate_rag_response(
        query=problem,
        answer=final_answer,
        sources=sources,
        hits=hits,
        insufficient_evidence=max(float(h.get("score", 0.0)) for h in hits) < 0.28,
    )
    latency_ms = int((time.perf_counter() - start_t) * 1000)

    return {
        "answer": final_answer,
        "response_mode": mode,
        "sources": sources,
        "warnings": warnings,
        "evaluation": evaluation,
        "latency_ms": latency_ms,
        "follow_up_suggestions": generate_followup_suggestions(problem, sources, relevant_conflicts),
    }


def generate_followup_suggestions(
    question: str,
    sources: List[Dict[str, Any]],
    conflicts: List[Dict[str, Any]],
) -> List[str]:
    """Generates natural contextual follow-up prompts grounded in retrieved records."""
    suggestions: List[str] = []
    if sources:
        top = sources[0]
        if top.get("project"):
            suggestions.append(f"What decisions and reasoning were recorded for {top['project']}?")
        if top.get("author") and top["author"].lower() not in {"unknown", "system"}:
            suggestions.append(f"What else did {top['author']} document or approve?")
    if conflicts:
        suggestions.append(f"Explain the conflicting details around {conflicts[0]['topic']}.")
    if len(suggestions) < 3:
        suggestions.append("Are there any older superseded records related to this topic?")
    return suggestions[:3]


def test_ai_connection() -> Dict[str, Any]:
    """Tests the active AI provider (Gemini, OpenAI, or Local Grounded Synthesizer) live."""
    start_t = time.perf_counter()
    external_ok, provider, model = is_external_ai_configured()

    if not external_ok:
        return {
            "ok": True,
            "provider": "grounded_local",
            "model": model,
            "latency_ms": int((time.perf_counter() - start_t) * 1000),
            "message": "Local Grounded Synthesizer is active and ready. Add a Gemini or OpenAI key to enable external generative synthesis.",
        }

    text, _mode, err = _call_llm("Reply with exactly: Echo AI connection verified.", temperature=0.0)
    latency_ms = int((time.perf_counter() - start_t) * 1000)
    if err or not text:
        return {
            "ok": False,
            "provider": provider,
            "model": model,
            "latency_ms": latency_ms,
            "message": err or "Model did not return a response.",
        }
    return {
        "ok": True,
        "provider": provider,
        "model": model,
        "latency_ms": latency_ms,
        "message": text.strip()[:160],
    }


def build_daily_briefing(
    user: Dict[str, Any],
    stats: Dict[str, Any],
    decisions: List[Dict[str, Any]],
    conflicts: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Builds a concise personalized AI briefing for the signed-in employee or admin."""
    alerts = stats.get("alerts") or []
    pending_radar = [a for a in alerts if a.get("review_status") == "pending"]
    open_conflicts = [c for c in conflicts if not c.get("resolved")]
    active_decs = [d for d in decisions if d.get("status") == "active"]

    highlights: List[str] = []
    if pending_radar:
        highlights.append(f"{len(pending_radar)} cross-project Echo Radar insight(s) are waiting for review, led by '{pending_radar[0]['title']}'.")
    if open_conflicts:
        highlights.append(f"{len(open_conflicts)} policy contradiction(s) need confirmation (e.g., {open_conflicts[0]['topic']}).")
    if active_decs:
        highlights.append(f"Latest active decision: {active_decs[0]['decision_text']} ({active_decs[0]['project']}).")
    if not highlights:
        highlights.append("Your team's knowledge base is up to date with no pending alerts or conflicts.")

    _, provider, model = is_external_ai_configured()
    return {
        "greeting": f"AI Memory Briefing for {user.get('full_name', 'Team Member')}",
        "department": user.get("department", "Engineering"),
        "provider": provider,
        "model": model,
        "highlights": highlights,
        "suggested_question": (
            f"What should {user.get('department', 'our team')} know about recent decisions and conflicts?"
        ),
    }
