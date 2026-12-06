import os
import secrets
import shutil
from contextlib import asynccontextmanager
from datetime import date as dt_date
from typing import Any, Dict, List, Optional

import speech_recognition as sr
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

from ai_engine import (
    answer_question,
    build_daily_briefing,
    discover_forgotten_knowledge,
    is_external_ai_configured,
    test_ai_connection,
)
from core import delete_document_full, extract_text_from_file, get_document_full_text, ingest_content, search_knowledge
from crypto_utils import encrypt_file_in_place, read_decrypted_file_bytes
from database import (
    add_conversation_message,
    authenticate_user,
    create_session,
    create_user,
    delete_session,
    delete_user,
    get_adoption_summary,
    get_all_settings,
    get_analytics_summary,
    get_conversation_history,
    get_document,
    get_knowledge_graph,
    get_or_create_conversation,
    get_security_telemetry,
    get_session_user,
    get_user,
    init_db,
    list_alerts,
    list_conflicts,
    list_decisions,
    list_documents,
    list_user_conversations,
    list_users,
    log_query,
    mark_user_email_verified,
    resolve_conflict,
    review_alert,
    update_settings,
    user_can_access,
)
from security_service import (
    create_captcha_challenge,
    get_smtp_config,
    is_valid_email_address,
    send_verification_otp,
    verify_captcha_challenge,
    verify_email_otp,
)
from evaluation import run_evaluation_suite
from meeting_pdf import (
    generate_meeting_pdf,
    parse_meeting_captions,
    structure_meeting_minutes,
    transcribe_meeting_audio,
)
from ocr_engine import extract_text_with_ocr, find_tesseract_binary
from sample_company_data import seed_company_dataset

UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv", ".json", ".log", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "25"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_company_dataset(force=False)
    yield


app = FastAPI(title="Echo Enterprise Memory AI", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/auth/"):
        response.headers["Cache-Control"] = "no-store, max-age=0"
    return response


app.mount(
    "/static",
    StaticFiles(directory=os.path.join(BASE_DIR, "frontend")),
    name="static",
)


def safe_filename(filename: Optional[str]) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="A filename is required.")
    return os.path.basename(filename.replace("\\", "/"))


def get_current_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")
    token = authorization.split(" ", 1)[1].strip()
    user = get_session_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please sign in again.")
    return user


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
    return user


# --- Pydantic Models ---

class LoginPayload(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)
    portal: str = Field(default="member")
    captcha_id: str = Field(min_length=1)
    captcha_answer: str = Field(min_length=1)


class RegisterPayload(BaseModel):
    email: str = Field(min_length=5)
    full_name: str = Field(min_length=2)
    department: str = Field(default="Engineering")
    password: str = Field(min_length=4)
    captcha_id: str = Field(min_length=1)
    captcha_answer: str = Field(min_length=1)
    otp_code: Optional[str] = None


class SendOtpPayload(BaseModel):
    email: str = Field(min_length=5)
    purpose: str = Field(default="register")
    captcha_id: str = Field(min_length=1)
    captcha_answer: str = Field(min_length=1)


class OtpLoginPayload(BaseModel):
    email: str = Field(min_length=5)
    otp_code: str = Field(min_length=4)
    portal: str = Field(default="member")
    captcha_id: str = Field(min_length=1)
    captcha_answer: str = Field(min_length=1)


class VerifyEmailPayload(BaseModel):
    otp_code: str = Field(min_length=4)


class GoogleAuthPayload(BaseModel):
    credential: str = Field(min_length=10)
    portal: str = Field(default="member")
    department: str = Field(default="Engineering")


class TextIngestPayload(BaseModel):
    title: str = Field(min_length=2)
    content: str = Field(min_length=10)
    source_type: str = Field(default="Meeting Transcript")
    project: str = Field(default="Core-Operations")
    department: str = Field(default="Engineering")
    author: Optional[str] = None
    doc_date: Optional[str] = None
    access_level: str = Field(default="Public")


class SearchPayload(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=15)
    session_id: Optional[str] = None
    project_filter: Optional[str] = None


class DiscoverPayload(BaseModel):
    problem: str = Field(min_length=3)
    current_project: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=15)


class CreateUserPayload(BaseModel):
    username: str = Field(min_length=2)
    email: Optional[str] = None
    full_name: str = Field(min_length=2)
    title: str = Field(default="Team Member")
    role: str = Field(default="member")
    department: str = Field(default="Engineering")
    allowed_departments: List[str] = Field(default_factory=lambda: ["Public", "Engineering"])
    password: str = Field(min_length=4)


class SettingsPayload(BaseModel):
    company_name: Optional[str] = None
    company_tagline: Optional[str] = None
    ai_provider: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None
    gemini_api_key: Optional[str] = None
    llm_api_key: Optional[str] = None
    google_client_id: Optional[str] = None
    google_admin_emails: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[str] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None
    require_email_verification: Optional[str] = None


class RadarReviewPayload(BaseModel):
    status: str = Field(default="reviewed")


# --- Frontend & Health ---

@app.get("/", response_class=HTMLResponse)
@app.get("/home", response_class=HTMLResponse)
def serve_home_portal():
    home_path = os.path.join(BASE_DIR, "frontend", "home.html")
    if os.path.exists(home_path):
        return FileResponse(home_path)
    return HTMLResponse("<h2>Home portal not found at frontend/home.html</h2>")


@app.get("/user", response_class=HTMLResponse)
def serve_user_portal():
    user_path = os.path.join(BASE_DIR, "frontend", "user.html")
    if os.path.exists(user_path):
        return FileResponse(user_path)
    return HTMLResponse("<h2>User portal not found at frontend/user.html</h2>")


@app.get("/admin", response_class=HTMLResponse)
def serve_admin_portal():
    admin_path = os.path.join(BASE_DIR, "frontend", "admin.html")
    if os.path.exists(admin_path):
        return FileResponse(admin_path)
    return HTMLResponse("<h2>Admin portal not found at frontend/admin.html</h2>")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    from fastapi.responses import Response
    return Response(status_code=204)


@app.get("/api/health")
def health_check():
    external_ok, provider, model = is_external_ai_configured()
    settings = get_all_settings()
    return {
        "status": "healthy",
        "company_name": settings.get("company_name", "NexusCore Technologies"),
        "external_ai_configured": external_ok,
        "ai_provider": provider,
        "ai_model": model,
    }


# --- Authentication, CAPTCHA & Email OTP ---

@app.get("/api/auth/security-config")
def get_auth_security_config():
    smtp_cfg = get_smtp_config()
    client_id, _ = _get_google_oauth_config()
    return {
        "captcha_required": True,
        "smtp_configured": smtp_cfg["configured"],
        "email_verification_enforced": smtp_cfg["verification_enforced"],
        "require_email_verification": smtp_cfg["require_email_verification"],
        "google_oauth_configured": bool(client_id),
        "encryption_cipher": "AES-256-GCM + HKDF-SHA256",
    }


@app.get("/api/auth/captcha")
def get_captcha():
    return create_captcha_challenge()


@app.post("/api/auth/send-otp")
def send_email_verification_otp(payload: SendOtpPayload):
    if not verify_captcha_challenge(payload.captcha_id, payload.captcha_answer):
        raise HTTPException(status_code=400, detail="Invalid or expired CAPTCHA code. Please refresh and try again.")
    clean_email = payload.email.strip().lower()
    if payload.purpose == "register" and get_user(clean_email):
        raise HTTPException(status_code=400, detail="An account with this email already exists. Please sign in.")
    if payload.purpose == "login" and not get_user(clean_email):
        raise HTTPException(status_code=404, detail="No account matches this email address.")
    try:
        return send_verification_otp(clean_email, purpose=payload.purpose)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to send verification email via SMTP: {exc}")


@app.post("/api/auth/login")
def login(payload: LoginPayload):
    if not verify_captcha_challenge(payload.captcha_id, payload.captcha_answer):
        raise HTTPException(status_code=400, detail="Invalid or expired CAPTCHA code. Please refresh and try again.")
    require_adm = payload.portal == "admin"
    user = authenticate_user(payload.username, payload.password, require_admin=require_adm)
    if not user:
        detail = (
            "Invalid administrator credentials or insufficient privileges."
            if require_adm
            else "Invalid email/username or password."
        )
        raise HTTPException(status_code=401, detail=detail)

    token = create_session(user["username"])
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"token": token, "user": safe_user}


@app.post("/api/auth/login-otp")
def login_with_email_otp(payload: OtpLoginPayload):
    if not verify_captcha_challenge(payload.captcha_id, payload.captcha_answer):
        raise HTTPException(status_code=400, detail="Invalid or expired CAPTCHA code. Please refresh and try again.")
    clean_email = payload.email.strip().lower()
    user = get_user(clean_email)
    if not user:
        raise HTTPException(status_code=404, detail="No account matches this email address.")
    if payload.portal == "admin" and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="This email account does not have administrator privileges.")
    ok, msg = verify_email_otp(clean_email, payload.otp_code, purpose="login")
    if not ok:
        raise HTTPException(status_code=401, detail=msg)
    mark_user_email_verified(clean_email)
    user = get_user(clean_email) or user
    token = create_session(user["username"])
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"token": token, "user": safe_user, "auth_provider": "email_otp"}


@app.post("/api/admin/login")
def admin_login(payload: LoginPayload):
    return login(
        LoginPayload(
            username=payload.username,
            password=payload.password,
            portal="admin",
            captcha_id=payload.captcha_id,
            captcha_answer=payload.captcha_answer,
        )
    )


@app.post("/api/auth/register")
def register_gmail_account(payload: RegisterPayload):
    if not verify_captcha_challenge(payload.captcha_id, payload.captcha_answer):
        raise HTTPException(status_code=400, detail="Invalid or expired CAPTCHA code. Please refresh and try again.")
    clean_email = payload.email.strip().lower()
    if not is_valid_email_address(clean_email):
        raise HTTPException(status_code=400, detail="Please enter a valid existing email address.")
    if get_user(clean_email):
        raise HTTPException(status_code=400, detail="An account with this email already exists. Please sign in.")

    smtp_cfg = get_smtp_config()
    verified_flag = 0
    if payload.otp_code and payload.otp_code.strip():
        ok, msg = verify_email_otp(clean_email, payload.otp_code.strip(), purpose="register")
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
        verified_flag = 1
    elif smtp_cfg["verification_enforced"]:
        raise HTTPException(
            status_code=400,
            detail="Email OTP verification required: click 'Send Verification Code' and enter the 6-digit code from your email.",
        )

    base_uname = "".join(c if (c.isalnum() or c in "._-") else "_" for c in clean_email.split("@", 1)[0]) or "member"
    uname = base_uname
    suffix = 1
    while get_user(uname):
        suffix += 1
        uname = f"{base_uname}{suffix}"
    allowed = ["Public", payload.department] if payload.department != "Public" else ["Public"]
    user = create_user(
        username=uname,
        email=clean_email,
        full_name=payload.full_name,
        title="Team Member",
        role="member",
        department=payload.department,
        allowed_departments=allowed,
        password=payload.password,
        email_verified=verified_flag,
        auth_provider="email_otp" if verified_flag else "local",
    )
    token = create_session(user["username"])
    user.pop("password_hash", None)
    return {"token": token, "user": user}


@app.post("/api/auth/verify-email")
def verify_current_user_email(payload: VerifyEmailPayload, user: Dict[str, Any] = Depends(get_current_user)):
    ok, msg = verify_email_otp(user["email"], payload.otp_code, purpose="verify")
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    mark_user_email_verified(user["email"])
    return {"verified": True, "email": user["email"]}


def _get_google_oauth_config() -> tuple[str, set[str]]:
    settings = get_all_settings()
    client_id = (settings.get("google_client_id") or os.getenv("GOOGLE_CLIENT_ID", "")).strip()
    admin_raw = (settings.get("google_admin_emails") or os.getenv("GOOGLE_ADMIN_EMAILS", "admin@gmail.com")).strip()
    admin_emails = {e.strip().lower() for e in admin_raw.split(",") if e.strip()}
    return client_id, admin_emails


@app.get("/api/auth/google/config")
def get_google_oauth_config():
    client_id, _ = _get_google_oauth_config()
    return {
        "configured": bool(client_id),
        "client_id": client_id,
    }


@app.post("/api/auth/google")
def google_oauth_login(payload: GoogleAuthPayload):
    client_id, admin_emails = _get_google_oauth_config()
    if not client_id:
        raise HTTPException(
            status_code=503,
            detail="Google Sign-In is not configured yet. Add GOOGLE_CLIENT_ID in .env or Admin Console -> AI & Company Settings.",
        )
    try:
        idinfo = google_id_token.verify_oauth2_token(
            payload.credential,
            google_requests.Request(),
            client_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid Google sign-in token: {exc}")

    email = (idinfo.get("email") or "").strip().lower()
    if not email or not idinfo.get("email_verified"):
        raise HTTPException(status_code=401, detail="Google account email must be verified.")

    require_adm = payload.portal == "admin"
    user = get_user(email)
    if user:
        if require_adm and user.get("role") != "admin":
            raise HTTPException(
                status_code=403,
                detail="This Gmail/Google account does not have administrator privileges.",
            )
        mark_user_email_verified(email, auth_provider="google")
        user = get_user(email) or user
    else:
        is_allowed_admin = email in admin_emails
        if require_adm and not is_allowed_admin:
            raise HTTPException(
                status_code=403,
                detail="This Gmail/Google account is not authorized for the Admin Console.",
            )
        base_uname = "".join(c if (c.isalnum() or c in "._-") else "_" for c in email.split("@", 1)[0]) or "member"
        uname = base_uname
        suffix = 1
        while get_user(uname):
            suffix += 1
            uname = f"{base_uname}{suffix}"
        role = "admin" if is_allowed_admin else "member"
        dept = "Executive" if role == "admin" else payload.department
        allowed = ["*"] if role == "admin" else (["Public", dept] if dept != "Public" else ["Public"])
        full_name = (idinfo.get("name") or email.split("@", 1)[0]).strip()
        user = create_user(
            username=uname,
            email=email,
            full_name=full_name,
            title="VP of Knowledge & Platform" if role == "admin" else "Team Member",
            role=role,
            department=dept,
            allowed_departments=allowed,
            password=secrets.token_urlsafe(24),
            email_verified=1,
            auth_provider="google",
        )

    token = create_session(user["username"])
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"token": token, "user": safe_user, "auth_provider": "google"}


@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(default=None)):
    if authorization and authorization.lower().startswith("bearer "):
        delete_session(authorization.split(" ", 1)[1].strip())
    return {"status": "logged_out"}


@app.get("/api/auth/me")
def get_me(user: Dict[str, Any] = Depends(get_current_user)):
    settings = get_all_settings()
    external_ok, provider, model = is_external_ai_configured()
    return {
        "user": user,
        "company_name": settings.get("company_name", "NexusCore Technologies"),
        "ai_provider": provider,
        "ai_model": model,
        "external_ai_configured": external_ok,
    }


# --- Dashboard & Knowledge Management ---

@app.get("/api/stats")
def get_stats(user: Dict[str, Any] = Depends(get_current_user)):
    allowed = user["allowed_departments"]
    summary = get_analytics_summary(allowed)
    alerts = list_alerts(allowed, limit=6)
    external_ok, provider, model = is_external_ai_configured()
    settings = get_all_settings()
    return {
        **summary,
        "alerts": alerts,
        "companyName": settings.get("company_name", "NexusCore Technologies"),
        "aiProvider": provider,
        "aiModel": model,
        "externalAiConfigured": external_ok,
    }


@app.get("/api/documents")
def get_documents(user: Dict[str, Any] = Depends(get_current_user)):
    return {"documents": list_documents(user["allowed_departments"])}


@app.get("/api/documents/{doc_id}/view")
def view_document(doc_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not user_can_access(doc["access_level"], user["allowed_departments"]):
        raise HTTPException(status_code=403, detail="Access denied for your department clearance.")
    file_path = doc.get("file_path") or ""
    if not file_path and doc.get("filename"):
        candidate = os.path.join(UPLOAD_DIR, doc["filename"])
        if os.path.exists(candidate):
            file_path = candidate
    has_pdf = bool(file_path and os.path.exists(file_path) and file_path.lower().endswith(".pdf"))
    full_text = get_document_full_text(doc_id)
    return {
        "document": doc,
        "has_pdf": has_pdf,
        "full_text": full_text,
    }


@app.get("/api/documents/{doc_id}/file")
def serve_document_file(
    doc_id: str,
    token: Optional[str] = Query(default=None),
    authorization: Optional[str] = Header(default=None),
):
    raw_token = token
    if not raw_token and authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
    user = get_session_user(raw_token or "")
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not user_can_access(doc["access_level"], user["allowed_departments"]):
        raise HTTPException(status_code=403, detail="Access denied.")
    file_path = doc.get("file_path") or os.path.join(UPLOAD_DIR, doc["filename"])
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Original binary file is not stored on disk.")
    media = "application/pdf" if file_path.lower().endswith(".pdf") else "application/octet-stream"
    try:
        plain_bytes = read_decrypted_file_bytes(file_path, aad=doc["filename"])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not decrypt stored file: {exc}")
    return Response(
        content=plain_bytes,
        media_type=media,
        headers={"Content-Disposition": f'inline; filename="{doc["filename"]}"'},
    )


@app.delete("/api/documents/{doc_id}")
def remove_document(doc_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if user["role"] != "admin" and doc["author"].lower() != user["full_name"].lower():
        raise HTTPException(status_code=403, detail="Only an administrator or the document author can delete this record.")
    deleted = delete_document_full(doc_id)
    return {"deleted": deleted, "doc_id": doc_id}


@app.post("/api/ingest/files")
async def ingest_files(
    files: List[UploadFile] = File(...),
    source_type: str = Form("Document"),
    project: str = Form("Core-Operations"),
    department: str = Form("Engineering"),
    author: str = Form(""),
    doc_date: str = Form(""),
    access_level: str = Form("Public"),
    user: Dict[str, Any] = Depends(get_current_user),
):
    effective_author = author.strip() or user["full_name"]
    effective_date = doc_date.strip() or dt_date.today().isoformat()
    results = []

    for uploaded in files:
        filename = safe_filename(uploaded.filename)
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename}")

        dest_path = os.path.join(UPLOAD_DIR, filename)
        with open(dest_path, "wb") as buf:
            shutil.copyfileobj(uploaded.file, buf)

        size_mb = os.path.getsize(dest_path) / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            os.remove(dest_path)
            raise HTTPException(status_code=400, detail=f"File '{filename}' exceeds {MAX_FILE_SIZE_MB} MB limit.")

        pages = extract_text_from_file(dest_path, filename)
        if not pages:
            raise HTTPException(status_code=400, detail=f"Could not extract readable text from '{filename}'.")

        title = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ")
        res = ingest_content(
            filename=filename,
            title=title,
            pages=pages,
            source_type=source_type,
            project=project,
            department=department,
            author=effective_author,
            doc_date=effective_date,
            access_level=access_level,
            file_path=dest_path,
        )
        encrypt_file_in_place(dest_path, aad=filename)
        results.append(res)

    return {
        "status": "success",
        "files_processed": len(results),
        "chunks_added": sum(r["chunks_added"] for r in results),
        "decisions_extracted": sum(r["decisions_extracted"] for r in results),
        "results": results,
    }


@app.post("/api/ingest/text")
def ingest_live_text(payload: TextIngestPayload, user: Dict[str, Any] = Depends(get_current_user)):
    effective_author = (payload.author or "").strip() or user["full_name"]
    effective_date = (payload.doc_date or "").strip() or dt_date.today().isoformat()
    slug = "".join(c if c.isalnum() else "_" for c in payload.title.lower())[:36].strip("_") or "note"
    filename = f"{slug}_{effective_date}.txt"

    res = ingest_content(
        filename=filename,
        title=payload.title.strip(),
        pages=[{"text": payload.content.strip(), "page": 1}],
        source_type=payload.source_type,
        project=payload.project.strip(),
        department=payload.department.strip(),
        author=effective_author,
        doc_date=effective_date,
        access_level=payload.access_level,
    )
    return {"status": "success", **res}


# --- Intelligent Search & Conversational Memory ---

@app.post("/api/search")
def search_memory(payload: SearchPayload, user: Dict[str, Any] = Depends(get_current_user)):
    session_id = get_or_create_conversation(payload.session_id, user["username"], payload.question)
    history = get_conversation_history(session_id, limit=8)

    # Enrich follow-up query with previous user question if query is short/pronoun-heavy
    effective_query = payload.question
    if history and len(payload.question.split()) <= 8:
        prev_users = [m["content"] for m in history if m["role"] == "user"]
        if prev_users:
            effective_query = f"{prev_users[-1]} {payload.question}"

    hits = search_knowledge(
        query=effective_query,
        allowed_departments=user["allowed_departments"],
        top_k=payload.top_k,
        project_filter=payload.project_filter or None,
    )

    result = answer_question(
        question=payload.question,
        hits=hits,
        history=history,
        user_context=user,
    )

    add_conversation_message(session_id, "user", payload.question)
    add_conversation_message(
        session_id,
        "assistant",
        result["answer"],
        sources=result["sources"],
        evaluation=result["evaluation"],
    )

    log_query(
        username=user["username"],
        department=user["department"],
        mode="search",
        query_text=payload.question,
        response_mode=result["response_mode"],
        grounding_score=result["evaluation"]["grounding_score"],
        confidence=result["evaluation"]["confidence"],
        hit_count=len(hits),
        latency_ms=result["latency_ms"],
        retrieval_relevance=result["evaluation"].get("retrieval_relevance", 0.0),
        citation_correctness=result["evaluation"].get("citation_correctness", 0.0),
        unsupported_handled=result["evaluation"].get("unsupported_answer_handled", True),
    )

    return {"session_id": session_id, **result}


@app.get("/api/conversations")
def get_conversations(user: Dict[str, Any] = Depends(get_current_user)):
    return {"conversations": list_user_conversations(user["username"])}


@app.get("/api/conversations/{session_id}")
def get_conversation(session_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    convs = {c["session_id"] for c in list_user_conversations(user["username"], limit=50)}
    if session_id not in convs and user["role"] != "admin":
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"session_id": session_id, "messages": get_conversation_history(session_id, limit=40)}


# --- Forgotten Knowledge Discovery ---

@app.post("/api/discover")
def discover_knowledge(payload: DiscoverPayload, user: Dict[str, Any] = Depends(get_current_user)):
    # Prioritize cross-project matches first, then blend any top organizational matches
    cross_hits = []
    if payload.current_project:
        cross_hits = search_knowledge(
            query=payload.problem,
            allowed_departments=user["allowed_departments"],
            top_k=payload.top_k,
            exclude_project=payload.current_project,
        )

    if len(cross_hits) < payload.top_k:
        general_hits = search_knowledge(
            query=payload.problem,
            allowed_departments=user["allowed_departments"],
            top_k=payload.top_k,
        )
        seen_contents = {(h["metadata"].get("doc_id"), h["metadata"].get("chunk_index")) for h in cross_hits}
        for gh in general_hits:
            key = (gh["metadata"].get("doc_id"), gh["metadata"].get("chunk_index"))
            if key not in seen_contents:
                cross_hits.append(gh)
                seen_contents.add(key)
            if len(cross_hits) >= payload.top_k:
                break

    result = discover_forgotten_knowledge(
        problem=payload.problem,
        hits=cross_hits,
        current_project=payload.current_project,
        allowed_departments=user["allowed_departments"],
    )

    log_query(
        username=user["username"],
        department=user["department"],
        mode="discover",
        query_text=payload.problem,
        response_mode=result["response_mode"],
        grounding_score=result["evaluation"]["grounding_score"],
        confidence=result["evaluation"]["confidence"],
        hit_count=len(cross_hits),
        latency_ms=result["latency_ms"],
        retrieval_relevance=result["evaluation"].get("retrieval_relevance", 0.0),
        citation_correctness=result["evaluation"].get("citation_correctness", 0.0),
        unsupported_handled=result["evaluation"].get("unsupported_answer_handled", True),
    )
    return result


# --- Decisions, Conflicts, Graph, Timeline, Alerts, Analytics ---

@app.get("/api/decisions")
def get_decisions(project: Optional[str] = None, user: Dict[str, Any] = Depends(get_current_user)):
    return {"decisions": list_decisions(user["allowed_departments"], project=project)}


@app.get("/api/conflicts")
def get_conflicts(user: Dict[str, Any] = Depends(get_current_user)):
    return {"conflicts": list_conflicts(user["allowed_departments"])}


@app.post("/api/conflicts/{conflict_id}/resolve")
def mark_conflict_resolved(conflict_id: int, user: Dict[str, Any] = Depends(get_current_user)):
    ok = resolve_conflict(conflict_id, True)
    if not ok:
        raise HTTPException(status_code=404, detail="Conflict not found.")
    return {"status": "resolved", "conflict_id": conflict_id}


@app.get("/api/graph")
def get_graph(user: Dict[str, Any] = Depends(get_current_user)):
    return get_knowledge_graph(user["allowed_departments"])


@app.get("/api/timeline")
def get_timeline(user: Dict[str, Any] = Depends(get_current_user)):
    docs = list_documents(user["allowed_departments"])
    decisions = list_decisions(user["allowed_departments"])
    dec_by_doc: Dict[str, List[Dict[str, Any]]] = {}
    for dec in decisions:
        dec_by_doc.setdefault(dec["doc_id"], []).append(dec)

    timeline = []
    for d in docs:
        timeline.append(
            {
                **d,
                "decisions": dec_by_doc.get(d["doc_id"], []),
            }
        )
    return {"timeline": timeline}


@app.get("/api/alerts")
def get_alerts(user: Dict[str, Any] = Depends(get_current_user)):
    return {"alerts": list_alerts(user["allowed_departments"], limit=20)}


@app.get("/api/radar")
def get_echo_radar(user: Dict[str, Any] = Depends(get_current_user)):
    return {"discoveries": list_alerts(user["allowed_departments"], limit=30)}


@app.post("/api/radar/{alert_id}/review")
def review_echo_radar(
    alert_id: int,
    payload: RadarReviewPayload,
    user: Dict[str, Any] = Depends(get_current_user),
):
    ok = review_alert(alert_id, payload.status, user["username"])
    if not ok:
        raise HTTPException(status_code=400, detail="Alert not found or invalid review status.")
    return {"status": payload.status, "alert_id": alert_id, "reviewed_by": user["username"]}


@app.post("/api/evaluate/suite")
def run_rag_evaluation(user: Dict[str, Any] = Depends(get_current_user)):
    suite = run_evaluation_suite(search_knowledge, answer_question, user["allowed_departments"])
    for case in suite.get("cases", []):
        log_query(
            username=user["username"],
            department=user["department"],
            mode="eval_suite",
            query_text=case["query"],
            response_mode="eval_probe",
            grounding_score=case["grounding_score"],
            confidence=case["confidence"],
            hit_count=case["hit_count"],
            latency_ms=10,
            retrieval_relevance=case["retrieval_relevance"],
            citation_correctness=case["citation_correctness"],
            unsupported_handled=case["unsupported_handled"],
        )
    return suite


@app.get("/api/analytics")
def get_analytics(user: Dict[str, Any] = Depends(get_current_user)):
    return get_analytics_summary(user["allowed_departments"])


@app.get("/api/ai/briefing")
def get_ai_briefing(user: Dict[str, Any] = Depends(get_current_user)):
    allowed = user["allowed_departments"]
    summary = get_analytics_summary(allowed)
    alerts = list_alerts(allowed, limit=10)
    decisions = list_decisions(allowed)
    conflicts = list_conflicts(allowed)
    return build_daily_briefing(user, {**summary, "alerts": alerts}, decisions, conflicts)


@app.get("/api/adoption")
def user_adoption_status(user: Dict[str, Any] = Depends(get_current_user)):
    external_ok, provider, _model = is_external_ai_configured()
    return get_adoption_summary(user["allowed_departments"], external_ok, provider)


@app.get("/api/admin/adoption")
def admin_adoption_status(_admin: Dict[str, Any] = Depends(require_admin)):
    external_ok, provider, _model = is_external_ai_configured()
    return get_adoption_summary(["*"], external_ok, provider)


@app.post("/api/admin/test-ai")
def admin_test_ai(_admin: Dict[str, Any] = Depends(require_admin)):
    return test_ai_connection()


@app.get("/api/ocr/status")
def ocr_status(_user: Dict[str, Any] = Depends(get_current_user)):
    tess = find_tesseract_binary()
    return {
        "tesseract_installed": bool(tess),
        "tesseract_path": tess or "",
        "engine": "pytesseract (Tesseract OCR)" if tess else "Windows Native OCR + PyMuPDF (Tesseract-ready)",
    }


@app.post("/api/ocr/extract")
async def ocr_extract_text(
    file: UploadFile = File(...),
    _user: Dict[str, Any] = Depends(get_current_user),
):
    filename = safe_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}:
        raise HTTPException(status_code=400, detail="OCR supports PDF and image files (PNG, JPG, WEBP, BMP, TIFF).")
    temp_path = os.path.join(UPLOAD_DIR, f"ocr_{filename}")
    with open(temp_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)
    try:
        result = extract_text_with_ocr(temp_path, filename)
        if not result.get("text"):
            raise HTTPException(status_code=422, detail="No text could be recognized from this file.")
        return result
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.post("/api/meetings/to-pdf")
async def convert_meeting_to_pdf(
    title: str = Form(...),
    meeting_mode: str = Form("Online Meeting"),
    platform_or_room: str = Form("Zoom / MS Teams / Meet"),
    project: str = Form("Core-Operations"),
    department: str = Form("Engineering"),
    access_level: str = Form("Public"),
    doc_date: str = Form(""),
    attendees: str = Form(""),
    transcript_text: str = Form(""),
    save_to_memory: bool = Form(True),
    file: Optional[UploadFile] = File(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
):
    effective_date = doc_date.strip() or dt_date.today().isoformat()
    combined_parts: List[str] = []
    if transcript_text.strip():
        combined_parts.append(parse_meeting_captions(transcript_text))

    if file and file.filename:
        fname = safe_filename(file.filename)
        ext = os.path.splitext(fname)[1].lower()
        temp_in = os.path.join(UPLOAD_DIR, f"mtg_in_{fname}")
        with open(temp_in, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        try:
            if ext in {".vtt", ".srt", ".txt", ".md", ".log"}:
                with open(temp_in, "r", encoding="utf-8", errors="ignore") as f:
                    parsed = parse_meeting_captions(f.read(), ext=ext)
                if parsed:
                    combined_parts.append(parsed)
            elif ext in {".wav", ".aiff", ".flac"}:
                try:
                    combined_parts.append(transcribe_meeting_audio(temp_in))
                except Exception as exc:
                    raise HTTPException(status_code=400, detail=f"Audio transcription error: {exc}")
            elif ext in {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}:
                pages = extract_text_from_file(temp_in, fname)
                extracted = "\n".join(p["text"] for p in pages)
                if extracted.strip():
                    combined_parts.append(extracted.strip())
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Supported meeting files: .vtt, .srt, .txt, .md, .wav, .flac, .pdf, .docx, or image notes.",
                )
        finally:
            if os.path.exists(temp_in):
                os.remove(temp_in)

    full_transcript = "\n\n".join(p for p in combined_parts if p.strip()).strip()
    if not full_transcript:
        raise HTTPException(status_code=400, detail="Provide meeting notes/transcript, live mic text, or upload a meeting file.")

    minutes = structure_meeting_minutes(
        title=title.strip(),
        meeting_mode=meeting_mode.strip(),
        platform_or_room=platform_or_room.strip() or meeting_mode.strip(),
        project=project.strip() or "Core-Operations",
        department=department.strip() or user["department"],
        author=user["full_name"],
        doc_date=effective_date,
        attendees=attendees,
        transcript_text=full_transcript,
    )

    slug = "".join(c if c.isalnum() else "_" for c in title.lower())[:38].strip("_") or "meeting_minutes"
    pdf_filename = f"{slug}_{effective_date}.pdf"
    pdf_path = os.path.join(UPLOAD_DIR, pdf_filename)
    generate_meeting_pdf(pdf_path, minutes)

    ingest_res: Dict[str, Any] = {"doc_id": "", "chunks_added": 0, "decisions_extracted": len(minutes["decisions"])}
    if save_to_memory:
        pages = extract_text_from_file(pdf_path, pdf_filename)
        ingest_res = ingest_content(
            filename=pdf_filename,
            title=title.strip(),
            pages=pages,
            source_type=meeting_mode.strip(),
            project=project.strip() or "Core-Operations",
            department=department.strip() or user["department"],
            author=user["full_name"],
            doc_date=effective_date,
            access_level=access_level,
            file_path=pdf_path,
        )
    encrypt_file_in_place(pdf_path, aad=pdf_filename)

    return {
        "status": "success",
        "doc_id": ingest_res.get("doc_id", ""),
        "filename": pdf_filename,
        "meeting_mode": meeting_mode,
        "attendees": minutes["attendees"],
        "summary": minutes["summary"],
        "decisions_extracted": ingest_res.get("decisions_extracted", 0),
        "action_items_count": len(minutes["action_items"]),
        "chunks_added": ingest_res.get("chunks_added", 0),
    }


# --- Admin Management ---

@app.get("/api/admin/users")
def admin_list_users(_admin: Dict[str, Any] = Depends(require_admin)):
    return {"users": list_users()}


@app.post("/api/admin/users")
def admin_create_user(payload: CreateUserPayload, _admin: Dict[str, Any] = Depends(require_admin)):
    try:
        created = create_user(
            username=payload.username,
            email=payload.email or "",
            full_name=payload.full_name,
            title=payload.title,
            role=payload.role if payload.role in {"admin", "member"} else "member",
            department=payload.department,
            allowed_departments=payload.allowed_departments,
            password=payload.password,
        )
        created.pop("password_hash", None)
        return {"user": created}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not create user: {exc}")


@app.delete("/api/admin/users/{username}")
def admin_delete_user(username: str, _admin: Dict[str, Any] = Depends(require_admin)):
    if not delete_user(username):
        raise HTTPException(status_code=400, detail="Cannot delete primary admin or user not found.")
    return {"deleted": username}


@app.get("/api/admin/settings")
def admin_get_settings(_admin: Dict[str, Any] = Depends(require_admin)):
    settings = get_all_settings()
    external_ok, provider, model = is_external_ai_configured()
    google_client_id, _ = _get_google_oauth_config()
    smtp_cfg = get_smtp_config()
    return {
        "company_name": settings.get("company_name", "NexusCore Technologies"),
        "company_tagline": settings.get("company_tagline", ""),
        "ai_provider": settings.get("ai_provider", "auto"),
        "llm_model": settings.get("llm_model", model),
        "llm_base_url": settings.get("llm_base_url", ""),
        "gemini_key_configured": bool((settings.get("gemini_api_key") or os.getenv("GEMINI_API_KEY", "")).strip()),
        "llm_key_configured": bool((settings.get("llm_api_key") or os.getenv("LLM_API_KEY", "")).strip()),
        "google_client_id": google_client_id,
        "google_admin_emails": settings.get("google_admin_emails", os.getenv("GOOGLE_ADMIN_EMAILS", "admin@gmail.com")),
        "google_oauth_configured": bool(google_client_id),
        "smtp_host": smtp_cfg["host"],
        "smtp_port": str(smtp_cfg["port"]),
        "smtp_user": smtp_cfg["user"],
        "smtp_from": smtp_cfg["from_email"],
        "smtp_password_configured": bool(smtp_cfg["password"]),
        "smtp_configured": smtp_cfg["configured"],
        "require_email_verification": smtp_cfg["require_email_verification"],
        "email_verification_enforced": smtp_cfg["verification_enforced"],
        "security_telemetry": get_security_telemetry(),
        "active_provider": provider,
        "external_ai_configured": external_ok,
    }


@app.post("/api/admin/settings")
def admin_update_settings(payload: SettingsPayload, _admin: Dict[str, Any] = Depends(require_admin)):
    updates: Dict[str, str] = {}
    for field in [
        "company_name",
        "company_tagline",
        "ai_provider",
        "llm_model",
        "llm_base_url",
        "google_client_id",
        "google_admin_emails",
        "smtp_host",
        "smtp_port",
        "smtp_user",
        "smtp_from",
        "require_email_verification",
    ]:
        val = getattr(payload, field)
        if val is not None:
            updates[field] = val.strip()
    if payload.gemini_api_key is not None and payload.gemini_api_key.strip():
        updates["gemini_api_key"] = payload.gemini_api_key.strip()
    if payload.llm_api_key is not None and payload.llm_api_key.strip():
        updates["llm_api_key"] = payload.llm_api_key.strip()
    if payload.smtp_password is not None and payload.smtp_password.strip():
        updates["smtp_password"] = payload.smtp_password.strip()

    update_settings(updates)
    return admin_get_settings(_admin)


@app.get("/api/admin/security-status")
def admin_security_status(_admin: Dict[str, Any] = Depends(require_admin)):
    smtp_cfg = get_smtp_config()
    client_id, _ = _get_google_oauth_config()
    return {
        "telemetry": get_security_telemetry(),
        "smtp_configured": smtp_cfg["configured"],
        "email_verification_enforced": smtp_cfg["verification_enforced"],
        "google_oauth_configured": bool(client_id),
        "captcha_enabled": True,
    }


@app.post("/api/admin/seed-demo")
def admin_seed_demo(_admin: Dict[str, Any] = Depends(require_admin)):
    return seed_company_dataset(force=True)


# --- Audio Transcription ---

@app.post("/api/transcribe-audio")
async def transcribe_audio(
    file: UploadFile = File(...),
    _user: Dict[str, Any] = Depends(get_current_user),
):
    filename = safe_filename(file.filename)
    audio_path = os.path.join(UPLOAD_DIR, filename)
    with open(audio_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
        transcript = recognizer.recognize_google(audio_data)
        return {"status": "success", "transcript": transcript}
    except sr.UnknownValueError:
        return {"status": "error", "message": "Speech was unintelligible."}
    except sr.RequestError as exc:
        return {"status": "error", "message": f"Speech service unavailable: {exc}"}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}
