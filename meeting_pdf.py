import html
import os
import re
from typing import Any, Dict, List

import pymupdf

try:
    import speech_recognition as sr
except ImportError:
    sr = None  # type: ignore[assignment]

from decision_dna import extract_decision_dna


def parse_meeting_captions(raw_text: str, ext: str = "") -> str:
    """Normalizes WebVTT (.vtt), SubRip (.srt), or plain meeting transcripts into clean speaker lines."""
    text = (raw_text or "").replace("\r\n", "\n").strip()
    if not text:
        return ""

    if ext in {".vtt", ".srt"} or "-->" in text:
        cleaned_lines: List[str] = []
        for ln in text.splitlines():
            s = ln.strip()
            if not s or s.upper() == "WEBVTT" or re.fullmatch(r"\d+", s):
                continue
            if re.match(r"^\d{1,2}:\d{2}(?::\d{2})?[.,]\d{3}\s*-->", s):
                continue
            if s.startswith(("NOTE", "STYLE", "REGION")):
                continue
            # Convert <v Speaker Name>Text</v> into "Speaker Name: Text"
            s = re.sub(r"<v\s+([^>]+)>", r"\1: ", s)
            s = re.sub(r"</?[^>]+>", "", s).strip()
            if s:
                cleaned_lines.append(s)
        return "\n".join(cleaned_lines)

    return text


def transcribe_meeting_audio(audio_path: str) -> str:
    """Transcribes WAV/AIFF/FLAC meeting recordings using SpeechRecognition."""
    if sr is None:
        raise RuntimeError("Audio file transcription requires the optional SpeechRecognition package.")
    recognizer = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data)


def structure_meeting_minutes(
    *,
    title: str,
    meeting_mode: str,
    platform_or_room: str,
    project: str,
    department: str,
    author: str,
    doc_date: str,
    attendees: str,
    transcript_text: str,
) -> Dict[str, Any]:
    """Extracts attendees, decisions, action items, and summary from raw meeting transcript/notes."""
    lines = [ln.strip() for ln in transcript_text.splitlines() if ln.strip()]

    # Discover attendees from explicit metadata + speaker prefixes
    found_people: List[str] = []
    if attendees.strip():
        found_people.extend([p.strip() for p in attendees.split(",") if p.strip()])
    for ln in lines:
        if m := re.match(r"^(?:Attendees|Participants)\s*[:\-]\s*(.+)$", ln, re.I):
            found_people.extend([p.strip() for p in m.group(1).split(",") if p.strip()])
        elif m := re.match(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*:\s+.+", ln):
            speaker = m.group(1).strip()
            if speaker.lower() not in {"decision", "reasoning", "action item", "action", "summary", "note", "date", "owner"}:
                found_people.append(speaker)
    dedup_people = list(dict.fromkeys(found_people)) or [author]

    decisions = extract_decision_dna(
        doc_id="meeting_preview",
        title=title,
        filename="meeting.pdf",
        full_text=transcript_text,
        project=project,
        department=department,
        author=author,
        doc_date=doc_date,
    )

    action_items: List[str] = []
    for ln in lines:
        if m := re.match(r"^(?:action item|action|todo|follow[- ]?up|next step)\s*[:\-]\s*(.+)$", ln, re.I):
            action_items.append(m.group(1).strip())

    summary_lines = [ln for ln in lines[:4] if len(ln) > 12]
    summary = " ".join(summary_lines)[:420] if summary_lines else transcript_text[:320]

    return {
        "title": title,
        "meeting_mode": meeting_mode,
        "platform_or_room": platform_or_room,
        "project": project,
        "department": department,
        "author": author,
        "doc_date": doc_date,
        "attendees": dedup_people,
        "summary": summary,
        "decisions": decisions,
        "action_items": action_items,
        "lines": lines,
    }


def generate_meeting_pdf(output_pdf_path: str, minutes: Dict[str, Any]) -> str:
    """Renders structured offline/online meeting minutes into a multi-page PDF via PyMuPDF Story."""
    esc = html.escape
    attendees_str = ", ".join(minutes["attendees"])

    decisions_html = ""
    if minutes["decisions"]:
        items = "".join(
            f"<li><b>{esc(d['decision_text'])}</b><br/>"
            f"<span style='color:#334155;'>Reasoning: {esc(d['reasoning'])}</span></li>"
            for d in minutes["decisions"]
        )
        decisions_html = f"<h2>Key Decisions (Decision DNA)</h2><ul>{items}</ul>"

    actions_html = ""
    if minutes["action_items"]:
        items = "".join(f"<li>{esc(a)}</li>" for a in minutes["action_items"])
        actions_html = f"<h2>Action Items &amp; Follow-Ups</h2><ul>{items}</ul>"

    transcript_html = "".join(f"<p style='margin:4px 0;'>{esc(ln)}</p>" for ln in minutes["lines"])

    html_doc = f"""
    <html>
    <head>
      <style>
        body {{ font-family: sans-serif; font-size: 10.5pt; color: #0f172a; line-height: 1.45; }}
        .header {{ background-color: #0f172a; color: #f8fafc; padding: 14px 16px; border-radius: 6px; margin-bottom: 14px; }}
        .brand {{ font-size: 9pt; color: #93c5fd; font-weight: bold; letter-spacing: 0.6px; }}
        h1 {{ font-size: 16pt; margin: 4px 0 6px 0; color: #ffffff; }}
        .meta {{ font-size: 9.5pt; color: #cbd5e1; }}
        .box {{ background-color: #f1f5f9; border-left: 3px solid #2563eb; padding: 10px 12px; margin: 10px 0 14px 0; }}
        h2 {{ font-size: 12pt; color: #1e3a8a; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; margin-top: 14px; }}
        ul {{ margin: 6px 0 10px 18px; }}
        li {{ margin-bottom: 6px; }}
      </style>
    </head>
    <body>
      <div class="header">
        <div class="brand">ECHO INTELLIGENCE 360 · MEETING MINUTES PDF</div>
        <h1>{esc(minutes['title'])}</h1>
        <div class="meta">
          Mode: <b>{esc(minutes['meeting_mode'])}</b> ({esc(minutes['platform_or_room'])}) &nbsp;|&nbsp;
          Project: <b>{esc(minutes['project'])}</b> &nbsp;|&nbsp;
          Date: <b>{esc(minutes['doc_date'])}</b><br/>
          Department: <b>{esc(minutes['department'])}</b> &nbsp;|&nbsp;
          Recorded By: <b>{esc(minutes['author'])}</b> &nbsp;|&nbsp;
          Attendees: <b>{esc(attendees_str)}</b>
        </div>
      </div>

      <h2>Executive Summary</h2>
      <div class="box">{esc(minutes['summary'])}</div>

      {decisions_html}
      {actions_html}

      <h2>Full Meeting Transcript &amp; Notes</h2>
      {transcript_html}
    </body>
    </html>
    """

    os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
    story = pymupdf.Story(html=html_doc)
    mediabox = pymupdf.paper_rect("letter")
    where = mediabox + (36, 36, -36, -36)

    writer = pymupdf.DocumentWriter(output_pdf_path)
    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()

    return output_pdf_path
