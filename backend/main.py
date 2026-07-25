"""
VitalAI Backend — Symptom Analysis & Medication Safety API
=============================================================

FastAPI service that sits between the VitalAI PWA (frontend) and the
Google Gemini API. It exists so that:

  1. The Gemini API key never has to live in the browser / localStorage.
     It is read once from the server environment (a Vercel Environment
     Variable) and never returned to the client.
  2. Symptom analysis AND medication-safety checking are handled in one
     place, with consistent prompting, parsing, and error handling.
  3. Gemini model names can be rotated/fallen-back on the server without
     shipping a new frontend build (Google retires model IDs on a
     rolling schedule — see MODEL_CHAIN below).

Designed to run as a Vercel Function (Python runtime, free Hobby tier —
Vercel auto-detects `main.py` with a top-level `app` as the entrypoint,
see vercel.json). Also works identically anywhere else that can run
`uvicorn main:app` — a Dockerfile is included in this folder for that.

Because Vercel Functions are stateless and may run in a fresh process on
each cold start, this module deliberately avoids any startup/shutdown
lifecycle (no FastAPI `lifespan`, no module-level HTTP client reused
across requests) — every Gemini call opens its own short-lived
httpx.AsyncClient. The in-memory rate limiter below is still module-level
state, so it works fully within a warm container and resets on cold
starts; that's an accepted, documented trade-off for a free-tier personal
project, not a correctness bug.

⚠️ MEDICAL DISCLAIMER: This service returns AI-generated, general
informational guidance only. It is not a diagnostic tool and does not
replace professional medical or pharmacist advice. Every response
carries this disclaimer through to the end user.
"""

from __future__ import annotations

import logging
import os
import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict, List, Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

load_dotenv()

# ─────────────────────────────────────────────────────────────────────
# Configuration (all overridable via environment variables / HF secrets)
# ─────────────────────────────────────────────────────────────────────

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

# Google retires Gemini model IDs on a rolling basis. gemini-2.0-flash
# (the model this project originally called) was shut down on
# June 1, 2026. We default to the current flagship-fast model and fall
# back through a short chain so the service keeps working even if one
# model ID is retired or unavailable for a given API key/region.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()
_default_fallbacks = "gemini-2.5-flash,gemini-3.1-flash-lite"
GEMINI_FALLBACK_MODELS = [
    m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", _default_fallbacks).split(",") if m.strip()
]
MODEL_CHAIN: List[str] = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]

GEMINI_BASE_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
# Kept conservative so MODEL_CHAIN's worst case (every model timing out in
# sequence) still lands comfortably inside Vercel Hobby's function duration
# budget (commonly ~60s) — 15s x up to 3 models = 45s worst case.
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "15"))
MAX_OUTPUT_TOKENS = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "1024"))

# CORS — comma separated list, or "*" for any origin (fine for a public
# read-mostly informational API with no auth/cookies involved).
_origins_env = os.getenv("ALLOWED_ORIGINS", "*").strip()
ALLOWED_ORIGINS = ["*"] if _origins_env == "*" else [o.strip() for o in _origins_env.split(",") if o.strip()]

# Simple in-memory rate limiting (per client IP, fixed window). This is a
# best-effort, single-process safeguard to stop one client from burning the
# whole Gemini quota. On serverless it only holds within a warm container —
# a cold start resets it — which is an accepted trade-off for a small
# personal deployment, not a security boundary.
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "12"))
_rate_window: Dict[str, Deque[float]] = defaultdict(deque)

# Only used for local dev (`python main.py`) — Vercel's Python runtime
# imports `app` directly and doesn't run this file as a script.
PORT = int(os.getenv("PORT", "8000"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("vitalai-backend")

if not GEMINI_API_KEY:
    logger.warning(
        "GEMINI_API_KEY is not set. /api/analyze will return 503 until it is configured "
        "(set it as an Environment Variable in your Vercel project, or in a local .env file)."
    )

app = FastAPI(
    title="VitalAI Backend",
    description="Symptom analysis & medication safety checking, powered by Gemini.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────
# Request / response models
# ─────────────────────────────────────────────────────────────────────

class VitalsPayload(BaseModel):
    hr: Optional[float] = Field(None, ge=0, le=300, description="Heart rate, bpm")
    spo2: Optional[float] = Field(None, ge=0, le=100, description="Blood oxygen saturation, %")
    temp: Optional[float] = Field(None, ge=25, le=45, description="Body temperature, °C")
    bp_systolic: Optional[float] = Field(None, ge=0, le=300)
    bp_diastolic: Optional[float] = Field(None, ge=0, le=200)


class ProfilePayload(BaseModel):
    age: Optional[int] = Field(None, ge=0, le=130)
    blood_type: Optional[str] = Field(None, max_length=10)
    weight_kg: Optional[float] = Field(None, ge=0, le=400)
    height_cm: Optional[float] = Field(None, ge=0, le=300)
    conditions: Optional[str] = Field(None, max_length=500, description="Known conditions, e.g. 'mild hypertension'")


class AnalyzeRequest(BaseModel):
    symptoms: str = Field(..., min_length=3, max_length=4000)
    medications: Optional[str] = Field(
        None,
        max_length=2000,
        description="Free text: medications the patient is currently taking or considering taking.",
    )
    vitals: Optional[VitalsPayload] = None
    profile: Optional[ProfilePayload] = None

    @field_validator("symptoms", "medications")
    @classmethod
    def _strip(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class StructuredResponse(BaseModel):
    severity: str
    assessment: str
    immediate_actions: List[str]
    first_aid: str
    medications_remedies: str
    medication_safety_check: Optional[str] = None
    warning_signs: List[str]
    doctor_visit: str
    disclaimer: str


class AnalyzeResponse(BaseModel):
    success: bool
    model_used: str
    raw_text: str
    structured: StructuredResponse


class HealthResponse(BaseModel):
    status: str
    gemini_configured: bool
    model_chain: List[str]


# ─────────────────────────────────────────────────────────────────────
# Prompt construction
# ─────────────────────────────────────────────────────────────────────

BASE_SYSTEM_PROMPT = """You are VitalAI, an expert emergency medical AI assistant integrated into a health \
monitoring app. A layperson patient is describing symptoms to you through the app's AI Symptom Checker.

You MUST respond in this EXACT structured format, using these exact section headers (in English, \
even if the patient wrote in another language):

**SEVERITY:** [MILD / MODERATE / SEVERE / CRITICAL]

**ASSESSMENT:**
[2-3 sentences: likely condition(s) or differential possibilities based on the symptoms and vitals given. \
Never claim certainty — you are not making a diagnosis.]

**IMMEDIATE ACTIONS:**
1. [Most urgent action]
2. [Second action]
3. [Third action]

**FIRST AID:**
[Specific step-by-step first aid instructions if applicable, otherwise state "Not applicable" and say why.]

**MEDICATIONS / REMEDIES:**
[General OTC medications or home remedies commonly used for these symptoms, with standard label dosage. \
Always state that prescription drugs require a doctor's involvement.]
"""

MEDICATION_CHECK_BLOCK = """
**MEDICATION SAFETY CHECK:**
The patient has listed medications they are currently taking or considering taking (see "Patient-reported \
medications" below). For EACH medication listed, evaluate against the reported symptoms, vitals, and known \
conditions, and give a one-line verdict prefixed with exactly one of these tags:
- [APPROPRIATE] — commonly appropriate for these symptoms, no major concern flagged
- [CAUTION] — may be reasonable but carries a specific caution worth knowing (side effect, mild interaction, \
timing, or condition-specific concern)
- [NOT RECOMMENDED] — poor fit for these symptoms/vitals/conditions, or a real interaction/contraindication risk
- [SEE A DOCTOR] — not enough information to judge safely, or this combination needs professional review

After the per-medication verdicts, add 1-2 sentences on any interaction risk between the listed medications \
themselves. Always close this section by recommending the patient confirm with a pharmacist or doctor before \
starting, stopping, or combining any medication.
"""

WARNING_AND_CLOSING_BLOCK = """
**WARNING SIGNS - CALL EMERGENCY SERVICES IF:**
• [Sign 1 that requires emergency services]
• [Sign 2]
• [Sign 3]

**DOCTOR VISIT:** [TODAY / WITHIN 24 HOURS / WITHIN 1 WEEK / MONITOR AT HOME]

Always end your entire response with exactly this line: \
⚠️ This is AI guidance only. Not a substitute for professional medical advice. Always call emergency services \
for life-threatening symptoms.

Keep the whole response under 350 words. Be direct and calm — the reader may be frightened or in pain. Never \
refuse to engage with a symptom description; if information is insufficient, say what's missing inside the \
relevant section rather than declining to answer."""


def build_system_prompt(include_medication_check: bool) -> str:
    parts = [BASE_SYSTEM_PROMPT]
    if include_medication_check:
        parts.append(MEDICATION_CHECK_BLOCK)
    parts.append(WARNING_AND_CLOSING_BLOCK)
    return "\n".join(parts)


def build_user_prompt(req: AnalyzeRequest) -> str:
    lines = [f"Patient symptoms: {req.symptoms}"]

    if req.vitals:
        v = req.vitals
        vital_bits = []
        if v.hr is not None:
            vital_bits.append(f"HR {v.hr}bpm")
        if v.spo2 is not None:
            vital_bits.append(f"SpO2 {v.spo2}%")
        if v.temp is not None:
            vital_bits.append(f"Temp {v.temp}°C")
        if v.bp_systolic is not None and v.bp_diastolic is not None:
            vital_bits.append(f"BP {v.bp_systolic:g}/{v.bp_diastolic:g}mmHg")
        if vital_bits:
            lines.append("Current vitals: " + ", ".join(vital_bits) + ".")

    if req.profile:
        p = req.profile
        profile_bits = []
        if p.age is not None:
            profile_bits.append(f"{p.age} year old")
        if p.blood_type:
            profile_bits.append(f"blood type {p.blood_type}")
        if p.weight_kg is not None:
            profile_bits.append(f"{p.weight_kg:g}kg")
        if p.height_cm is not None:
            profile_bits.append(f"{p.height_cm:g}cm")
        if p.conditions:
            profile_bits.append(f"known conditions: {p.conditions}")
        if profile_bits:
            lines.append("Patient profile: " + ", ".join(profile_bits) + ".")

    if req.medications:
        lines.append(f"Patient-reported medications (currently taking or considering): {req.medications}")

    return "\n\n".join(lines)


# ─────────────────────────────────────────────────────────────────────
# Gemini call with model fallback chain
# ─────────────────────────────────────────────────────────────────────

class GeminiError(Exception):
    """Raised when every model in the chain fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


async def call_gemini(system_prompt: str, user_prompt: str) -> tuple[str, str]:
    """Try each model in MODEL_CHAIN in order. Returns (text, model_used).

    Opens its own short-lived httpx client rather than reusing a
    module-level one — safe regardless of whether this runs as a
    long-lived server (uvicorn) or a fresh process per invocation
    (Vercel Functions / other serverless hosts).
    """
    body = {
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": MAX_OUTPUT_TOKENS},
    }
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}

    last_error: Optional[str] = None
    last_status = 502

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        for model in MODEL_CHAIN:
            url = f"{GEMINI_BASE_URL}/models/{model}:generateContent"
            try:
                resp = await client.post(url, headers=headers, json=body)
            except httpx.TimeoutException:
                last_error = f"{model}: request timed out"
                logger.warning(last_error)
                continue
            except httpx.RequestError as exc:
                last_error = f"{model}: network error ({exc})"
                logger.warning(last_error)
                continue

            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    feedback = data.get("promptFeedback", {})
                    block_reason = feedback.get("blockReason", "unknown")
                    last_error = f"{model}: no candidates returned (blockReason={block_reason})"
                    last_status = 422
                    logger.warning(last_error)
                    continue

                finish_reason = candidates[0].get("finishReason")
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()

                if not text:
                    last_error = f"{model}: empty text in response (finishReason={finish_reason})"
                    last_status = 422
                    logger.warning(last_error)
                    continue

                logger.info("Gemini call succeeded using model=%s", model)
                return text, model

            # Model retired / not found for this API version — try next model.
            if resp.status_code == 404:
                last_error = f"{model}: 404 — model not found or retired"
                last_status = 502
                logger.warning(last_error)
                continue

            # Invalid/unauthorized key — this will fail for every model, stop early.
            if resp.status_code in (401, 403):
                detail = _extract_gemini_error(resp)
                raise GeminiError(
                    f"Gemini rejected the API key (HTTP {resp.status_code}): {detail}", 401
                )

            # Malformed request — our bug, not a model availability issue. Stop early.
            if resp.status_code == 400:
                detail = _extract_gemini_error(resp)
                raise GeminiError(f"Gemini rejected the request (HTTP 400): {detail}", 400)

            # Rate limited — surface immediately rather than hammering fallbacks.
            if resp.status_code == 429:
                raise GeminiError("Gemini API rate limit reached. Please try again shortly.", 429)

            # Anything else (5xx etc.) — try the next model in the chain.
            last_error = f"{model}: HTTP {resp.status_code} — {_extract_gemini_error(resp)}"
            last_status = 502
            logger.warning(last_error)

    raise GeminiError(f"All Gemini models failed. Last error: {last_error}", last_status)


def _extract_gemini_error(resp: httpx.Response) -> str:
    try:
        data = resp.json()
        return str(data.get("error", {}).get("message", resp.text[:300]))
    except Exception:
        return resp.text[:300]


# ─────────────────────────────────────────────────────────────────────
# Response parsing (raw Gemini text → structured fields)
# ─────────────────────────────────────────────────────────────────────

_SECTION_ORDER = [
    "SEVERITY",
    "ASSESSMENT",
    "IMMEDIATE ACTIONS",
    "FIRST AID",
    "MEDICATIONS / REMEDIES",
    "MEDICATION SAFETY CHECK",
    "WARNING SIGNS - CALL EMERGENCY SERVICES IF",
    "DOCTOR VISIT",
]

_DISCLAIMER_RE = re.compile(r"⚠️.*$", re.DOTALL)


def _extract_section(text: str, label: str, next_labels: List[str]) -> str:
    """Grab the text between `**label:**` and the next known section header."""
    start_pattern = re.escape(label)
    m = re.search(rf"\*\*{start_pattern}:?\*\*\s*", text, re.IGNORECASE)
    if not m:
        return ""
    start = m.end()
    end = len(text)
    for nxt in next_labels:
        m2 = re.search(rf"\*\*{re.escape(nxt)}:?\*\*", text[start:], re.IGNORECASE)
        if m2:
            end = min(end, start + m2.start())
    return text[start:end].strip(" \n-")


def _split_lines(block: str) -> List[str]:
    items = []
    for line in block.splitlines():
        cleaned = re.sub(r"^\s*(\d+\.|\-|\•|\*)\s*", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items


def parse_ai_text(text: str, include_medication_check: bool) -> StructuredResponse:
    remaining_sections = _SECTION_ORDER if include_medication_check else [
        s for s in _SECTION_ORDER if s != "MEDICATION SAFETY CHECK"
    ]

    def section(label: str) -> str:
        idx = remaining_sections.index(label) if label in remaining_sections else len(remaining_sections)
        following = remaining_sections[idx + 1:] if idx < len(remaining_sections) else []
        return _extract_section(text, label, following)

    severity_block = section("SEVERITY")
    severity_match = re.search(r"MILD|MODERATE|SEVERE|CRITICAL", severity_block, re.IGNORECASE)
    severity = severity_match.group(0).upper() if severity_match else "MODERATE"

    assessment = section("ASSESSMENT") or "No assessment could be extracted from the AI response."
    immediate_actions = _split_lines(section("IMMEDIATE ACTIONS")) or ["Seek medical guidance for these symptoms."]
    first_aid = section("FIRST AID") or "Not applicable."
    medications_remedies = section("MEDICATIONS / REMEDIES") or "No specific guidance provided."

    medication_safety_check = None
    if include_medication_check:
        medication_safety_check = section("MEDICATION SAFETY CHECK") or (
            "Could not evaluate the listed medications from the AI response — please confirm with a "
            "pharmacist or doctor."
        )

    warning_signs = _split_lines(section("WARNING SIGNS - CALL EMERGENCY SERVICES IF")) or [
        "Symptoms rapidly worsen or you feel this is an emergency — call emergency services."
    ]

    doctor_visit_block = section("DOCTOR VISIT")
    doctor_visit_match = re.search(
        r"TODAY|WITHIN 24 HOURS|WITHIN 1 WEEK|MONITOR AT HOME", doctor_visit_block, re.IGNORECASE
    )
    doctor_visit = doctor_visit_match.group(0).upper() if doctor_visit_match else "MONITOR AT HOME"

    disclaimer_match = _DISCLAIMER_RE.search(text)
    disclaimer = (
        disclaimer_match.group(0).strip()
        if disclaimer_match
        else "⚠️ This is AI guidance only. Not a substitute for professional medical advice. "
        "Always call emergency services for life-threatening symptoms."
    )

    return StructuredResponse(
        severity=severity,
        assessment=assessment,
        immediate_actions=immediate_actions,
        first_aid=first_aid,
        medications_remedies=medications_remedies,
        medication_safety_check=medication_safety_check,
        warning_signs=warning_signs,
        doctor_visit=doctor_visit,
        disclaimer=disclaimer,
    )


# ─────────────────────────────────────────────────────────────────────
# Rate limiting
# ─────────────────────────────────────────────────────────────────────

def _check_rate_limit(client_id: str) -> None:
    now = time.time()
    window = _rate_window[client_id]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit reached ({RATE_LIMIT_PER_MINUTE} requests/minute). Please wait a moment and try again.",
        )
    window.append(now)


def _client_id(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# ─────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────

@app.get("/", response_model=HealthResponse)
async def root() -> HealthResponse:
    return HealthResponse(status="ok", gemini_configured=bool(GEMINI_API_KEY), model_chain=MODEL_CHAIN)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", gemini_configured=bool(GEMINI_API_KEY), model_chain=MODEL_CHAIN)


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest, request: Request) -> AnalyzeResponse:
    """
    Analyze patient-described symptoms and, when medications are provided,
    check whether those medications are appropriate for the symptoms.
    """
    _check_rate_limit(_client_id(request))

    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server is missing GEMINI_API_KEY. Set it as an Environment Variable in your Vercel project settings.",
        )

    include_medication_check = bool(req.medications)
    system_prompt = build_system_prompt(include_medication_check)
    user_prompt = build_user_prompt(req)

    try:
        raw_text, model_used = await call_gemini(system_prompt, user_prompt)
    except GeminiError as exc:
        logger.error("Gemini call failed: %s", exc)
        raise HTTPException(status_code=exc.status_code, detail=str(exc))

    structured = parse_ai_text(raw_text, include_medication_check)

    return AnalyzeResponse(success=True, model_used=model_used, raw_text=raw_text, structured=structured)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error while processing %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"success": False, "detail": "Internal server error. Please try again."},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False)
