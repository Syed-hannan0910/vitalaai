# VitalAI Backend

FastAPI service that powers the VitalAI PWA's **AI Symptom Checker** and
**Medication Safety Check**. It proxies requests to Google's Gemini API so
the Gemini key never has to be stored in the browser.

Deploys as a **Vercel Function** (Python runtime) on Vercel's free Hobby
tier — no credit card, no paid plan. Vercel auto-detects `main.py` (it
defines a top-level `app` — a FastAPI/ASGI app) as the entrypoint; no
Docker required.

## What it does

- `POST /api/analyze` — takes patient-described symptoms (plus optional
  current vitals, profile, and medications) and returns a structured
  emergency/first-aid analysis from Gemini.
- When `medications` is included in the request, the prompt automatically
  asks Gemini to evaluate whether each listed medication is appropriate,
  needs caution, isn't recommended, or needs a doctor's review — given the
  reported symptoms, vitals, and conditions — and flags interaction risk
  between the listed medications.
- `GET /health` — liveness/config check (confirms the Gemini key is set,
  without exposing it).

## Deploying to Vercel (free, no card required)

### Option A — Vercel CLI (fastest, no GitHub needed)

```bash
npm install -g vercel     # one-time
cd backend
vercel login              # opens a browser to sign up/sign in — no card
vercel                    # first deploy — answer the prompts (any defaults are fine)
vercel env add GEMINI_API_KEY production   # paste your key from aistudio.google.com when prompted
vercel --prod              # redeploy with the env var applied
```

Vercel prints your live URL at the end (`https://<something>.vercel.app`).

### Option B — Import from GitHub (auto-deploys on every push)

1. Push this repo to GitHub (the whole repo, or just `backend/` as its own repo — either works).
2. Go to <https://vercel.com/new> and import the repo.
3. If you pushed the whole monorepo, set **Root Directory** to `backend` in the import screen.
4. Framework Preset should auto-detect as **FastAPI** / **Other** (Python) — leave the build/output settings on their defaults.
5. Add an Environment Variable: `GEMINI_API_KEY` = your key from <https://aistudio.google.com>.
6. Click **Deploy**. Vercel gives you a `https://<project>.vercel.app` URL, and every future `git push` redeploys automatically.

### Connect the PWA

In the VitalAI PWA → **Settings → AI Configuration**, paste your Vercel
URL into **Backend Server URL** and save. The app tests the connection
automatically against `GET /health`.

> **Note:** Vercel's free Hobby plan is scoped to personal, non-commercial
> use — which fits a personal health-tracking app like this one. See
> [vercel.com/docs/limits/overview](https://vercel.com/docs/limits/overview) if you're unsure.

### Optional environment variables

See `.env.example` for the full list (model selection/fallback chain,
CORS origins, rate limit, timeout). Only `GEMINI_API_KEY` is required.
Set them the same way as above (`vercel env add <NAME> production`, or
the Environment Variables tab in the project's Settings on vercel.com).

## Running locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit .env and paste your GEMINI_API_KEY
uvicorn main:app --reload --port 8000
```

Then point the PWA's Backend Server URL at `http://localhost:8000`.
`vercel dev` (from the Vercel CLI) also works and more closely mirrors
the deployed environment.

## Alternative: self-hosting with Docker

A `Dockerfile` is included for anyone who'd rather run a persistent
container instead of Vercel's serverless functions (a VPS, Google Cloud
Run, Fly.io, or reverting to Hugging Face Spaces' Docker SDK if it
becomes free again). It runs the exact same `main.py`:

```bash
cd backend
docker build -t vitalai-backend .
docker run -d -p 8000:8000 -e GEMINI_API_KEY=your_key_here vitalai-backend
```

## API reference

### `POST /api/analyze`

```jsonc
{
  "symptoms": "Chest pain radiating to left arm, shortness of breath, cold sweats since 20 minutes",
  "medications": "Aspirin 75mg daily, ibuprofen taken this morning",   // optional
  "vitals": {                                                          // optional
    "hr": 110, "spo2": 96, "temp": 37.1, "bp_systolic": 145, "bp_diastolic": 92
  },
  "profile": {                                                         // optional
    "age": 45, "blood_type": "O+", "conditions": "mild hypertension"
  }
}
```

Response:

```jsonc
{
  "success": true,
  "model_used": "gemini-3.5-flash",
  "raw_text": "**SEVERITY:** CRITICAL\n...",
  "structured": {
    "severity": "CRITICAL",
    "assessment": "...",
    "immediate_actions": ["...", "...", "..."],
    "first_aid": "...",
    "medications_remedies": "...",
    "medication_safety_check": "[CAUTION] Aspirin: ... \n[CAUTION] Ibuprofen: ...",
    "warning_signs": ["...", "...", "..."],
    "doctor_visit": "TODAY",
    "disclaimer": "⚠️ This is AI guidance only. ..."
  }
}
```

## ⚠️ Medical disclaimer

This service returns AI-generated, general informational guidance only.
It does not diagnose conditions or prescribe treatment, and it is not a
substitute for professional medical or pharmacist advice. Always call
emergency services for life-threatening symptoms.
