"""
CAPTCHA and real existing-email OTP verification service for Echo Intelligence 360.
"""

import base64
import html
import os
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, Tuple

from crypto_utils import compute_hmac, verify_hmac
from database import get_all_settings, get_connection

CAPTCHA_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CAPTCHA_COLORS = ["#60a5fa", "#34d399", "#fbbf24", "#f472b6", "#a78bfa", "#38bdf8"]
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def is_valid_email_address(email: str) -> bool:
    return bool(EMAIL_RE.match((email or "").strip()))


def _render_captcha_svg(code: str) -> str:
    width, height = 216, 62
    noise_lines = []
    for _ in range(5):
        x1 = secrets.randbelow(width // 3)
        y1 = 8 + secrets.randbelow(height - 16)
        cx = (width // 3) + secrets.randbelow(width // 3)
        cy = 6 + secrets.randbelow(height - 12)
        x2 = (2 * width // 3) + secrets.randbelow(width // 3)
        y2 = 8 + secrets.randbelow(height - 16)
        col = secrets.choice(CAPTCHA_COLORS)
        noise_lines.append(
            f'<path d="M {x1} {y1} Q {cx} {cy} {x2} {y2}" stroke="{col}" stroke-opacity="0.38" stroke-width="1.6" fill="none"/>'
        )

    dots = []
    for _ in range(28):
        dx = 6 + secrets.randbelow(width - 12)
        dy = 6 + secrets.randbelow(height - 12)
        dr = 1 + (secrets.randbelow(2))
        col = secrets.choice(CAPTCHA_COLORS)
        dots.append(f'<circle cx="{dx}" cy="{dy}" r="{dr}" fill="{col}" fill-opacity="0.35"/>')

    chars = []
    step_x = 34
    start_x = 24
    for idx, ch in enumerate(code):
        x = start_x + idx * step_x + secrets.randbelow(7) - 3
        y = 40 + secrets.randbelow(9) - 4
        rot = secrets.randbelow(38) - 19
        col = CAPTCHA_COLORS[idx % len(CAPTCHA_COLORS)]
        chars.append(
            f'<text x="{x}" y="{y}" fill="{col}" font-family="Consolas, Monaco, monospace" '
            f'font-size="27" font-weight="800" transform="rotate({rot} {x} {y})" '
            f'letter-spacing="1">{html.escape(ch)}</text>'
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#0b1224"/><stop offset="100%" stop-color="#15203b"/>'
        '</linearGradient></defs>'
        f'<rect width="{width}" height="{height}" rx="10" fill="url(#bg)" stroke="#2b3d63" stroke-width="1.2"/>'
        + "".join(dots)
        + "".join(noise_lines)
        + "".join(chars)
        + "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def create_captcha_challenge(ttl_seconds: int = 300) -> Dict[str, Any]:
    """Creates a single-use cryptographic SVG CAPTCHA stored as an HMAC digest."""
    code = "".join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(5))
    captcha_id = secrets.token_urlsafe(16)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)
    answer_hmac = compute_hmac("captcha", f"{captcha_id}:{code}")

    conn = get_connection()
    conn.execute("DELETE FROM captcha_challenges WHERE expires_at < ? OR used = 1", (now.isoformat(),))
    conn.execute(
        "INSERT INTO captcha_challenges (captcha_id, answer_hmac, expires_at, used, created_at) VALUES (?, ?, ?, 0, ?)",
        (captcha_id, answer_hmac, expires.isoformat(), now.isoformat()),
    )
    conn.commit()
    conn.close()

    return {
        "captcha_id": captcha_id,
        "svg_data_uri": _render_captcha_svg(code),
        "expires_in": ttl_seconds,
    }


def verify_captcha_challenge(captcha_id: str, answer: str) -> bool:
    """Verifies and immediately consumes a single-use CAPTCHA challenge."""
    clean_id = (captcha_id or "").strip()
    clean_ans = re.sub(r"\s+", "", (answer or "")).upper()
    if not clean_id or not clean_ans:
        return False

    conn = get_connection()
    row = conn.execute(
        "SELECT answer_hmac, expires_at, used FROM captcha_challenges WHERE captcha_id = ?",
        (clean_id,),
    ).fetchone()
    if row:
        # Consume immediately to prevent replay or brute-force attempts
        conn.execute("UPDATE captcha_challenges SET used = 1 WHERE captcha_id = ?", (clean_id,))
        conn.commit()
    conn.close()

    if not row or row["used"]:
        return False
    if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        return False

    return verify_hmac("captcha", f"{clean_id}:{clean_ans}", row["answer_hmac"])


def get_smtp_config() -> Dict[str, Any]:
    """Resolves SMTP delivery settings from DB settings with .env fallbacks."""
    settings = get_all_settings()
    host = (settings.get("smtp_host") or os.getenv("SMTP_HOST", "smtp.gmail.com")).strip()
    port_raw = (settings.get("smtp_port") or os.getenv("SMTP_PORT", "587")).strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 587
    user = (settings.get("smtp_user") or os.getenv("SMTP_USER", "")).strip()
    password = (settings.get("smtp_password") or os.getenv("SMTP_PASSWORD", "")).strip()
    if "gmail.com" in host.lower() and len(password.replace(" ", "")) == 16:
        password = password.replace(" ", "")
    sender = (settings.get("smtp_from") or os.getenv("SMTP_FROM", "") or user).strip()
    mode = (settings.get("require_email_verification") or os.getenv("REQUIRE_EMAIL_VERIFICATION", "auto")).strip().lower()
    if mode not in {"auto", "true", "false"}:
        mode = "auto"

    configured = bool(host and user and password)
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "from_email": sender or user,
        "configured": configured,
        "require_email_verification": mode,
        "verification_enforced": (mode == "true") or (mode == "auto" and configured),
    }


def send_verification_otp(recipient_email: str, purpose: str = "register", ttl_seconds: int = 600) -> Dict[str, Any]:
    """Generates a 6-digit OTP, stores its HMAC hash, and delivers it via real SMTP TLS."""
    clean_email = (recipient_email or "").strip().lower()
    if not is_valid_email_address(clean_email):
        raise ValueError("Please provide a valid existing email address (e.g., name@gmail.com).")

    smtp_cfg = get_smtp_config()
    if not smtp_cfg["configured"]:
        raise RuntimeError(
            "SMTP mail delivery is not configured yet. Set SMTP_USER & Gmail App Password in Admin Console -> AI & Company Settings (or .env)."
        )

    code = f"{secrets.randbelow(1000000):06d}"
    otp_hmac = compute_hmac("email_otp", f"{clean_email}:{purpose}:{code}")
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)

    msg = EmailMessage()
    msg["Subject"] = f"Echo Intelligence 360 — Your Verification Code ({code})"
    msg["From"] = f"Echo Intelligence 360 <{smtp_cfg['from_email']}>"
    msg["To"] = clean_email
    msg.set_content(
        f"Hello,\n\n"
        f"Your Echo Intelligence 360 verification code is: {code}\n\n"
        f"This code expires in {ttl_seconds // 60} minutes. Never share this code with anyone.\n"
        f"If you did not request this verification, you can safely ignore this email.\n"
    )
    msg.add_alternative(
        f"""
        <div style="font-family:Segoe UI,Arial,sans-serif;max-width:520px;margin:auto;padding:24px;background:#0b1224;color:#f8fafc;border-radius:12px;border:1px solid #24324f;">
            <h2 style="margin:0 0 8px;color:#60a5fa;">Echo Intelligence 360</h2>
            <p style="margin:0 0 16px;color:#cbd5e1;font-size:14px;">Use this one-time verification code to verify your email identity:</p>
            <div style="font-size:32px;font-weight:800;letter-spacing:8px;text-align:center;padding:16px;background:#15203b;border-radius:10px;border:1px solid #3b82f6;color:#ffffff;">
                {code}
            </div>
            <p style="margin:16px 0 0;color:#94a3b8;font-size:12px;">Valid for {ttl_seconds // 60} minutes · Protected by AES-256-GCM &amp; CAPTCHA security.</p>
        </div>
        """,
        subtype="html",
    )

    context = ssl.create_default_context()
    if smtp_cfg["port"] == 465:
        with smtplib.SMTP_SSL(smtp_cfg["host"], smtp_cfg["port"], timeout=15, context=context) as server:
            server.login(smtp_cfg["user"], smtp_cfg["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(smtp_cfg["host"], smtp_cfg["port"], timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(smtp_cfg["user"], smtp_cfg["password"])
            server.send_message(msg)

    conn = get_connection()
    conn.execute("UPDATE email_otps SET verified = 1 WHERE email = ? AND purpose = ? AND verified = 0", (clean_email, purpose))
    conn.execute(
        """
        INSERT INTO email_otps (email, purpose, otp_hmac, attempts, max_attempts, verified, expires_at, created_at)
        VALUES (?, ?, ?, 0, 5, 0, ?, ?)
        """,
        (clean_email, purpose, otp_hmac, expires.isoformat(), now.isoformat()),
    )
    conn.commit()
    conn.close()

    return {"sent": True, "email": clean_email, "expires_in": ttl_seconds}


def verify_email_otp(recipient_email: str, code: str, purpose: str = "register") -> Tuple[bool, str]:
    """Verifies a 6-digit email OTP using constant-time HMAC comparison with brute-force lockout."""
    clean_email = (recipient_email or "").strip().lower()
    clean_code = re.sub(r"\s+", "", (code or ""))
    if not clean_email or not clean_code:
        return False, "Email address and 6-digit verification code are required."

    conn = get_connection()
    row = conn.execute(
        """
        SELECT id, otp_hmac, attempts, max_attempts, expires_at
        FROM email_otps
        WHERE email = ? AND purpose = ? AND verified = 0
        ORDER BY id DESC LIMIT 1
        """,
        (clean_email, purpose),
    ).fetchone()

    if not row:
        conn.close()
        return False, "No active verification code found. Please click 'Send Verification Code'."

    if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        conn.execute("UPDATE email_otps SET verified = 1 WHERE id = ?", (row["id"],))
        conn.commit()
        conn.close()
        return False, "Verification code has expired. Please request a new code."

    if row["attempts"] >= row["max_attempts"]:
        conn.execute("UPDATE email_otps SET verified = 1 WHERE id = ?", (row["id"],))
        conn.commit()
        conn.close()
        return False, "Too many incorrect verification attempts. Request a new code."

    if verify_hmac("email_otp", f"{clean_email}:{purpose}:{clean_code}", row["otp_hmac"]):
        conn.execute("UPDATE email_otps SET verified = 1 WHERE id = ?", (row["id"],))
        conn.commit()
        conn.close()
        return True, "Email verified."

    new_attempts = row["attempts"] + 1
    conn.execute("UPDATE email_otps SET attempts = ? WHERE id = ?", (new_attempts, row["id"]))
    conn.commit()
    conn.close()
    remaining = max(0, row["max_attempts"] - new_attempts)
    return False, f"Invalid verification code ({remaining} attempts remaining)."
