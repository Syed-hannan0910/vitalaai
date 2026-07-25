"""
Validation tests for the VitalAI backend. Mocks the Gemini API (no real
network calls / API key needed) to verify: request validation, prompt
construction, model fallback behavior, response parsing (including the
medication safety check section), error handling, and rate limiting.

Run with:  python -m pytest tests/ -v
"""

import os

import httpx
import pytest
import respx

os.environ.setdefault("GEMINI_API_KEY", "test-key-for-unit-tests")
os.environ["RATE_LIMIT_PER_MINUTE"] = "3"

import main as backend_main  # noqa: E402

GEMINI_URL_RE = r"https://generativelanguage\.googleapis\.com/v1beta/models/.+:generateContent"

SAMPLE_RESPONSE_NO_MEDS = """**SEVERITY:** SEVERE

**ASSESSMENT:**
The combination of chest pain radiating to the left arm with shortness of breath is concerning for a possible cardiac event.

**IMMEDIATE ACTIONS:**
1. Call emergency services immediately
2. Sit down and stay calm, avoid exertion
3. Chew an aspirin if not allergic and available

**FIRST AID:**
Loosen tight clothing, keep the person seated and calm, monitor breathing until help arrives.

**MEDICATIONS / REMEDIES:**
A single 300mg aspirin may be chewed if the patient is not allergic. This does not replace emergency care.

**WARNING SIGNS - CALL EMERGENCY SERVICES IF:**
• Pain intensifies or spreads
• Loss of consciousness
• Severe difficulty breathing

**DOCTOR VISIT:** TODAY

⚠️ This is AI guidance only. Not a substitute for professional medical advice. Always call emergency services for life-threatening symptoms."""

SAMPLE_RESPONSE_WITH_MEDS = """**SEVERITY:** MODERATE

**ASSESSMENT:**
Symptoms are consistent with a tension headache, though migraine cannot be ruled out.

**IMMEDIATE ACTIONS:**
1. Rest in a dark, quiet room
2. Hydrate well
3. Apply a cool compress to the forehead

**FIRST AID:**
Not applicable — this is not an acute emergency based on the symptoms described.

**MEDICATIONS / REMEDIES:**
OTC acetaminophen or ibuprofen per label directions may help.

**MEDICATION SAFETY CHECK:**
[CAUTION] Ibuprofen: Reasonable for headache pain, but the patient's reported mild hypertension means it should be used at the lowest effective dose and not for extended periods.
[APPROPRIATE] Acetaminophen: Generally appropriate for headache pain relief for this profile.
No significant interaction risk between the two when not combined at high doses. Confirm with a pharmacist or doctor before regular use.

**WARNING SIGNS - CALL EMERGENCY SERVICES IF:**
• Sudden "worst headache of life"
• Headache with confusion or vision loss
• Fever with stiff neck

**DOCTOR VISIT:** WITHIN 1 WEEK

⚠️ This is AI guidance only. Not a substitute for professional medical advice. Always call emergency services for life-threatening symptoms."""


def _gemini_success_payload(text: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]}


@pytest.mark.anyio
async def test_health_endpoint():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["gemini_configured"] is True
    assert "gemini-3.5-flash" in body["model_chain"]


@pytest.mark.anyio
@respx.mock
async def test_analyze_without_medications():
    respx.post(url__regex=GEMINI_URL_RE).mock(
        return_value=httpx.Response(200, json=_gemini_success_payload(SAMPLE_RESPONSE_NO_MEDS))
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/analyze",
            json={
                "symptoms": "Chest pain radiating to left arm, shortness of breath, cold sweats",
                "vitals": {"hr": 118, "spo2": 95, "temp": 37.0, "bp_systolic": 150, "bp_diastolic": 95},
                "profile": {"age": 45, "blood_type": "O+", "conditions": "mild hypertension"},
            },
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["structured"]["severity"] == "SEVERE"
    assert data["structured"]["doctor_visit"] == "TODAY"
    assert len(data["structured"]["immediate_actions"]) == 3
    assert data["structured"]["medication_safety_check"] is None
    assert "⚠️" in data["structured"]["disclaimer"]


@pytest.mark.anyio
@respx.mock
async def test_analyze_with_medications_triggers_safety_check():
    respx.post(url__regex=GEMINI_URL_RE).mock(
        return_value=httpx.Response(200, json=_gemini_success_payload(SAMPLE_RESPONSE_WITH_MEDS))
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/analyze",
            json={
                "symptoms": "Persistent headache for 2 days, mild sensitivity to light",
                "medications": "Ibuprofen 400mg as needed, acetaminophen occasionally",
                "profile": {"age": 45, "conditions": "mild hypertension"},
            },
        )

    assert resp.status_code == 200
    data = resp.json()
    med_check = data["structured"]["medication_safety_check"]
    assert med_check is not None
    assert "[CAUTION] Ibuprofen" in med_check
    assert "[APPROPRIATE] Acetaminophen" in med_check


@pytest.mark.anyio
@respx.mock
async def test_model_fallback_on_404():
    route_primary = respx.post(
        url__regex=r"https://generativelanguage\.googleapis\.com/v1beta/models/gemini-3\.5-flash:generateContent"
    ).mock(return_value=httpx.Response(404, json={"error": {"message": "model not found"}}))
    route_fallback = respx.post(
        url__regex=r"https://generativelanguage\.googleapis\.com/v1beta/models/gemini-2\.5-flash:generateContent"
    ).mock(return_value=httpx.Response(200, json=_gemini_success_payload(SAMPLE_RESPONSE_NO_MEDS)))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.post("/api/analyze", json={"symptoms": "Severe chest pain"})

    assert route_primary.called
    assert route_fallback.called
    assert resp.status_code == 200
    assert resp.json()["model_used"] == "gemini-2.5-flash"


@pytest.mark.anyio
@respx.mock
async def test_invalid_api_key_returns_401():
    respx.post(url__regex=GEMINI_URL_RE).mock(
        return_value=httpx.Response(403, json={"error": {"message": "API key not valid"}})
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.post("/api/analyze", json={"symptoms": "Mild headache since this morning"})

    assert resp.status_code == 401


@pytest.mark.anyio
async def test_missing_symptoms_returns_422():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        resp = await client.post("/api/analyze", json={"symptoms": "a"})  # below min_length=3

    assert resp.status_code == 422


@pytest.mark.anyio
@respx.mock
async def test_rate_limit_enforced():
    respx.post(url__regex=GEMINI_URL_RE).mock(
        return_value=httpx.Response(200, json=_gemini_success_payload(SAMPLE_RESPONSE_NO_MEDS))
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=backend_main.app), base_url="http://test"
    ) as client:
        statuses = []
        for _ in range(5):  # RATE_LIMIT_PER_MINUTE is set to 3 above
            resp = await client.post(
                "/api/analyze",
                json={"symptoms": "Mild sore throat for one day"},
                headers={"x-forwarded-for": "9.9.9.9"},
            )
            statuses.append(resp.status_code)

    assert statuses.count(429) >= 1


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Each test should be independent of the in-memory rate limiter state."""
    backend_main._rate_window.clear()
    yield
    backend_main._rate_window.clear()
