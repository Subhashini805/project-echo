import json
import re
import uuid
from pathlib import Path
from typing import Optional

from pypdf import PdfReader
from docx import Document as DocxDocument

import db
from ai import (AIConfigurationError, AIServiceError, generate_response,
                identify_analysis_request)


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_EXTENSIONS = {"txt", "pdf", "docx"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "me", "of", "on", "that", "the", "this", "to", "what",
    "when", "where", "which", "who", "with", "you", "your",
}


def extract_text(path: Path, content_type: str) -> str:
    suffix = content_type.lower()
    if suffix == "pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    if suffix == "docx":
        document = DocxDocument(str(path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    return path.read_text(encoding="utf-8", errors="ignore")


def chunk_text(text: str, size: int = 700, overlap: int = 100) -> list[str]:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def validate_upload(filename: str, size: int) -> tuple[Optional[str], Optional[str]]:
    if "." not in filename:
        return None, "Unsupported file type."
    extension = filename.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return None, "Supported formats are TXT, PDF and DOCX."
    if size <= 0:
        return None, "The uploaded document is empty."
    if size > MAX_UPLOAD_BYTES:
        return None, "The uploaded document exceeds 5 MB."
    return extension, None


def ingest_document(filename: str, content_type: str, data: bytes) -> dict:
    extension, error = validate_upload(filename, len(data))
    if error:
        raise ValueError(error)
    safe_name = f"{uuid.uuid4().hex}_{Path(filename).name}"
    path = UPLOAD_DIR / safe_name
    path.write_bytes(data)
    try:
        text = extract_text(path, extension)
        chunks = chunk_text(text)
        if not text.strip() or not chunks:
            path.unlink(missing_ok=True)
            raise ValueError("No readable text was found in the document.")
        document_id = db.store_document(Path(filename).name, content_type or extension)
        db.store_document_chunks(document_id, chunks)
        return {"id": document_id, "filename": Path(filename).name, "chunks": len(chunks)}
    except Exception:
        path.unlink(missing_ok=True)
        raise


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#]+", (text or "").lower())) - STOP_WORDS


def retrieve_chunks(question: str, limit: int = 5) -> list[dict]:
    query_tokens = tokens(question)
    ranked = []
    for chunk in db.list_chunks():
        chunk_tokens = tokens(chunk["chunk_text"])
        filename_tokens = tokens(chunk["filename"])
        overlap = len(query_tokens & (chunk_tokens | filename_tokens))
        if overlap:
            score = overlap + 0.1 * len(query_tokens & chunk_tokens)
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in ranked[:limit]]


def profile_context(profile: Optional[dict]) -> tuple[str, list[str]]:
    if not profile:
        return "", []
    fields = (
        "name", "education", "college", "department", "skills",
        "programming_languages", "interests", "projects", "achievements",
        "work_experience", "goals", "career_goals",
    )
    lines = []
    sources = []
    for field in fields:
        value = profile.get(field)
        if value:
            lines.append(f"{field.replace('_', ' ').title()}: {value}")
            sources.append(f"Profile: {field}")
    return "\n".join(lines), sources


def analyze_digital_twin(profile: dict, analysis_type: str,
                         sensor_data: Optional[dict] = None) -> dict:
    if not isinstance(profile, dict):
        return {"status": "error", "summary": "Invalid profile.", "findings": [], "recommendations": []}
    if analysis_type not in {"skills_summary", "project_summary", "sensor_analysis"}:
        return {"status": "error", "summary": "Unsupported analysis type.", "findings": [], "recommendations": []}
    if analysis_type == "skills_summary":
        skills = str(profile.get("skills") or "").strip()
        languages = str(profile.get("programming_languages") or "").strip()
        findings = []
        if skills:
            findings.append(f"Recorded technical skills: {skills}.")
        if languages:
            findings.append(f"Recorded programming languages: {languages}.")
        if not findings:
            findings.append("No technical skills are recorded.")
        return {"status": "success", "summary": "Technical skills analysis completed.",
                "findings": findings,
                "recommendations": ["Add proficiency levels."] if findings else ["Add approved technical skills."]}
    if analysis_type == "project_summary":
        projects = str(profile.get("projects") or "").strip()
        findings = [f"Recorded projects: {projects}."] if projects else ["No projects are recorded."]
        return {"status": "success", "summary": "Project portfolio analysis completed.",
                "findings": findings,
                "recommendations": ["Add project outcomes and contributions."]}

    data = sensor_data or {}
    thresholds = {"temperature": 80, "vibration": 7, "pressure": 120}
    findings = []
    for sensor, threshold in thresholds.items():
        value = data.get(sensor)
        if value is not None:
            try:
                if float(value) > threshold:
                    findings.append(f"{sensor.title()} is above the sample threshold.")
            except (TypeError, ValueError):
                findings.append(f"{sensor.title()} contains an invalid reading.")
    if not findings:
        findings.append("No readings exceeded the configured sample thresholds.")
    return {"status": "success", "summary": "Simulated sensor analysis completed.",
            "findings": findings,
            "recommendations": ["Qualified human inspection is recommended where a threshold is exceeded.",
                                "This result does not establish actual equipment safety."]}


def should_analyze(question: str) -> Optional[str]:
    text = question.lower()
    if "sensor" in text or "machine" in text:
        return "sensor_analysis"
    if "project" in text and ("analy" in text or "summar" in text):
        return "project_summary"
    if ("digital twin" in text or "skills" in text) and ("analy" in text or "summar" in text):
        return "skills_summary"
    return None


def answer_question(question: str, session_id: Optional[str] = None,
                    api_key: Optional[str] = None, streamlit_secrets=None) -> dict:
    profile = db.get_profile()
    profile_text, profile_sources = profile_context(profile)
    chunks = retrieve_chunks(question)
    document_sources = [f"{c['filename']} · chunk {c['chunk_index'] + 1}" for c in chunks]
    context_parts = []
    if profile_text:
        context_parts.append("APPROVED PROFILE:\n" + profile_text)
    if chunks:
        context_parts.append("RETRIEVED DOCUMENTS:\n" + "\n\n".join(
            f"[{c['filename']} · chunk {c['chunk_index'] + 1}] {c['chunk_text']}" for c in chunks
        ))
    tool_result = None
    analysis_type = identify_analysis_request(question, api_key=api_key,
                                               streamlit_secrets=streamlit_secrets)
    if analysis_type is None:
        analysis_type = should_analyze(question)
    if analysis_type:
        tool_result = analyze_digital_twin(profile or {}, analysis_type)
        context_parts.append("TOOL RESULT:\n" + json.dumps(tool_result))
    context = "\n\n".join(context_parts)

    if not chunks and not profile_text and not tool_result:
        answer = "I don't have enough information in your digital twin to answer that."
    else:
        try:
            answer = generate_response(question, context, api_key=api_key,
                                       streamlit_secrets=streamlit_secrets)
        except (AIConfigurationError, AIServiceError) as exc:
            # Keep profile/document features usable when AI credentials are unavailable.
            evidence = ([profile_text] if profile_text else []) + [c["chunk_text"] for c in chunks]
            answer = " ".join(evidence[:3]) if evidence else "I don't have enough information in your digital twin to answer that."
            if tool_result:
                answer = tool_result["summary"] + " " + " ".join(tool_result["findings"])
            answer = f"{answer}\n\nAI status: {exc}"

    sources = []
    sources.extend({"type": "Profile", "name": s} for s in profile_sources)
    sources.extend({"type": "Document", "name": s} for s in document_sources)
    if tool_result:
        sources.append({"type": "Tool", "name": "analyze_digital_twin"})
    session_id = session_id or uuid.uuid4().hex
    db.save_chat_history(session_id, question, answer, json.dumps(sources))
    evidence = [{"type": "Profile", "name": s, "text": profile_text} for s in profile_sources]
    evidence.extend({"type": "Document", "name": f"{c['filename']} · chunk {c['chunk_index'] + 1}",
                     "text": c["chunk_text"]} for c in chunks)
    if tool_result:
        evidence.append({"type": "Tool", "name": "analyze_digital_twin", "text": json.dumps(tool_result)})
    return {"status": "success", "question": question, "answer": answer, "sources": sources,
            "evidence": evidence, "session_id": session_id, "tool_result": tool_result}
