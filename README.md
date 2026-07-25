# 🫀 VitalAI — AI Health Monitoring PWA

> **Real-time health vitals · Gemini AI symptom analysis · Medication safety checks · Emergency SOS · Offline-ready Android PWA**

```
┌──────────────────────────────────────────────────────────────────┐
│  Sensor Data  ──►  Vitals Dashboard  ──►  Health Score           │
│  Symptoms     ──►  VitalAI Backend   ──►  Gemini AI Analysis     │
│  Medications  ──►  VitalAI Backend   ──►  Medication Safety Check│
│  Offline Mode ──►  Service Worker    ──►  Cached First Aid        │
└──────────────────────────────────────────────────────────────────┘
```

[![Deploy PWA](https://img.shields.io/badge/Deploy-GitHub%20Pages-blue?logo=github)](https://pages.github.com)
[![PWA Ready](https://img.shields.io/badge/PWA-Ready-brightgreen?logo=pwa)](https://web.dev/progressive-web-apps/)
[![Gemini AI](https://img.shields.io/badge/AI-Gemini-orange?logo=google)](https://aistudio.google.com)
[![Backend](https://img.shields.io/badge/Backend-Vercel-black?logo=vercel)](https://vercel.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 📑 Table of Contents

1. [What VitalAI Does](#-what-vitalaai-does)
2. [Screenshots & Features](#-features-at-a-glance)
3. [Architecture Overview](#-architecture-overview)
4. [Project Structure](#-project-structure)
5. [Technology Stack](#-technology-stack)
6. [AI Backend Setup (Gemini + Vercel)](#-ai-backend-setup-gemini--vercel)
7. [Quick Start (Local)](#-quick-start-local)
8. [Publish to GitHub](#-publish-to-github)
9. [Deploy as PWA — GitHub Pages (Free)](#-deploy-pwa--github-pages-free)
10. [Install on Android](#-install-on-android)
11. [Self-Hosting Guide](#-self-hosting-guide)
12. [How the AI Works](#-how-the-ai-works)
13. [Sensor Simulation & Real Sensors](#-sensor-simulation--real-sensors)
14. [Customisation Guide](#-customisation-guide)
15. [PWA Deep Dive](#-pwa-deep-dive)
16. [Learning Resources](#-learning-resources)
17. [Disclaimer](#-medical-disclaimer)

---

## 🎯 What VitalAI Does

VitalAI is a full-featured **Progressive Web App (PWA)** that runs natively on Android as an installable app — no Google Play Store needed. It provides:

| Feature | Description |
|---------|-------------|
| **Live Vitals Dashboard** | Heart rate ring, SpO₂, blood pressure, temperature, sleep — all animated in real-time |
| **Activity Tracking** | Three-ring activity display (Move, Exercise, Stand) with step count, distance, calories |
| **AI Symptom Checker** | Type or tap symptoms → a Gemini-powered backend analyses and gives structured medical guidance |
| **Medication Safety Check** | List medications you're taking or considering → the AI flags whether each is appropriate, needs caution, isn't recommended, or needs a doctor's review for your symptoms |
| **Emergency Actions** | AI provides IMMEDIATE actions, first aid steps, medication guidance, and emergency-call indicators |
| **Emergency SOS** | One-tap emergency alert to contacts + direct call buttons |
| **First Aid Guides** | Offline CPR, Heimlich, Stroke/FAST, Bleeding, Burns, Fracture guides — step-by-step |
| **Health History Charts** | Canvas-rendered time-series charts for HR, SpO₂, steps over 24h/7d/30d/3mo |
| **Health Score** | Composite 0–100 score with trend tracking |
| **Offline Mode** | Service Worker caches all assets; app works without internet (AI requires network) |
| **Android Install** | "Add to Home Screen" — behaves exactly like a native Android app |
| **Push Notifications** | Critical vitals alerts sent to device even when app is closed |

---

## ✨ Features at a Glance

```
╔══════════════════════════════════════════════════════════╗
║  DASHBOARD           AI CHECKER         EMERGENCY        ║
║  ─────────           ──────────         ─────────        ║
║  ❤️ 72 bpm           "Chest pain,       🆘 SOS Button    ║
║  🫁 98% SpO₂         radiating left"    📞 Contacts      ║
║  🩸 120/80 mmHg                         🫀 CPR Guide     ║
║  🌡️ 36.6°C           → Gemini AI        🧠 Stroke FAST   ║
║  💤 7.4 hr sleep     → SEVERE           🩹 First Aid     ║
║                      → Immediate        🔥 Burns Guide   ║
║  Activity Rings      → Actions          🦴 Fracture      ║
║  🔴 Move: 420kcal    → First Aid        ──────────────── ║
║  🟢 Exercise: 24min  → 911 signs        📈 HISTORY       ║
║  🔵 Stand: 9hrs      → Doctor: TODAY    HR chart 24h     ║
║                                         SpO₂ chart       ║
║  Health Score: 82    ⚙️ SETTINGS        Steps bar chart  ║
║  ▲ +4 this week      Profile config     Period: 7d/30d   ║
╚══════════════════════════════════════════════════════════╝
```

---

## 🏛️ Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     ANDROID DEVICE                               │
│  ┌────────────────────────────────────────────────────────┐      │
│  │                 PWA Shell (Chrome)                     │      │
│  │   ┌───────────┐  ┌───────────┐  ┌──────────────────┐  │      │
│  │   │ index.html│  │ sw.js     │  │  manifest.json   │  │      │
│  │   │ (5 Views) │  │(Offline   │  │  (Install meta)  │  │      │
│  │   │           │  │ Cache +   │  │  Icons, Shortcuts│  │      │
│  │   │ Dashboard │  │ Push Notif│  │  Theme, Display  │  │      │
│  │   │ AI Checker│  │ BG Sync)  │  └──────────────────┘  │      │
│  │   │ History   │  └───────────┘                         │      │
│  │   │ Emergency │  ┌───────────┐  ┌──────────────────┐  │      │
│  │   │ Settings  │  │IndexedDB  │  │ Device Sensors   │  │      │
│  │   └───────────┘  │(Vitals DB)│  │ (Web Sensor API) │  │      │
│  │                  └───────────┘  └──────────────────┘  │      │
│  └────────────────────────────────────────────────────────┘      │
│                             │                                     │
│                             │ HTTPS (when online)                 │
└─────────────────────────────│────────────────────────────────────┘
                              │
              ┌───────────────┴────────────────┐
              │                                │
   ┌──────────▼──────────┐        ┌────────────▼───────────┐
   │  GitHub Pages         │        │  VitalAI Backend        │
   │  (Static PWA Host)    │        │  Vercel Function         │
   │  Free · HTTPS · CDN   │        │  (Python runtime, free) │
   └───────────────────────┘        └────────────┬────────────┘
                                                  │ server-side only —
                                                  │ Gemini key never
                                                  │ reaches the browser
                                     ┌────────────▼────────────┐
                                     │  Gemini AI API           │
                                     │  generativelanguage       │
                                     │  .googleapis.com          │
                                     │  gemini-3.5-flash          │
                                     │  (+ fallback model chain) │
                                     └────────────────────────────┘
```

The PWA never talks to Gemini directly. It sends symptoms (and, optionally,
medications) to **your own VitalAI Backend** on Vercel, which holds the
Gemini API key as a server-side Environment Variable, builds the prompt,
calls Gemini, and returns a structured JSON response.

---

## 📁 Project Structure

```
vitalaai/
│
├── index.html                  # Complete SPA — all 5 views in one file
├── manifest.json               # PWA install metadata, icons, shortcuts
├── sw.js                       # Service Worker — offline, cache, push
├── offline.html                # Shown when offline with no cache hit
├── generate_icons.py           # Script to generate all icon sizes (Pillow)
│
├── backend/                    # VitalAI Backend — deploy to Vercel (free)
│   ├── main.py                 # FastAPI app: /api/analyze, /health (Vercel entrypoint)
│   ├── requirements.txt        # fastapi, uvicorn, httpx, pydantic, python-dotenv
│   ├── vercel.json             # Function duration + bundle exclusions
│   ├── .python-version         # Pins Python 3.12 for Vercel's runtime
│   ├── Dockerfile              # Optional — alternative self-hosting via Docker
│   ├── .dockerignore
│   ├── .env.example            # GEMINI_API_KEY and other config (local dev)
│   ├── README.md               # Vercel deployment steps
│   └── tests/
│       └── test_main.py        # Mocked Gemini tests — no API key needed to run
│
├── icons/                      # Generated PWA icons (all sizes)
│   ├── icon-192.png            # Required for Android install
│   ├── icon-512.png            # Required for splash screen
│   ├── icon-maskable.png       # Adaptive icon (safe-zone padded)
│   └── ...                     # 72, 96, 128, 144, 152, 384 px variants
│
├── .github/
│   └── workflows/
│       └── deploy.yml          # GitHub Actions → GitHub Pages CD (frontend only)
│
├── .gitignore
└── README.md
```

---

## 🛠️ Technology Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **AI Engine** | Google Gemini (`gemini-3.5-flash`, with fallback chain) | Fast, medically-aware, structured output |
| **AI Backend** | FastAPI (Python) as a Vercel Function | Keeps the Gemini key server-side; one place to update prompts/models |
| **PWA Shell** | Vanilla HTML/CSS/JS | Zero build step, instant load, Android-installable |
| **Offline** | Service Worker + Cache API | Full offline functionality, background sync |
| **Storage** | localStorage + IndexedDB | Backend URL, user profile, vitals history |
| **Charts** | HTML5 Canvas (custom) | No library needed, works offline |
| **Sensors** | Web Sensors API + Simulation | Real device sensors on supported hardware |
| **Push** | Web Push API | Critical health alerts when app is closed |
| **Fonts** | Google Fonts (Outfit + JetBrains Mono) | Cached by SW for offline use |
| **Frontend Hosting** | GitHub Pages | Free, HTTPS, custom domain supported |
| **Backend Hosting** | Vercel (Python runtime, Hobby tier) | Genuinely free, no credit card, no cold-container Docker builds |
| **CI/CD** | GitHub Actions (frontend) + Vercel Git integration (backend) | Auto-deploy both on every `git push` |

---

## 🔑 AI Backend Setup (Gemini + Vercel)

VitalAI's AI features are powered by a small backend you deploy yourself, so
your Gemini key stays private. Two steps: get a Gemini key, then deploy the
backend.

> **Why Vercel and not Hugging Face Spaces?** Hugging Face recently restricted
> free-tier Docker and Gradio Space *creation* to paid plans (running an
> already-created Space on CPU Basic is still free, but you can no longer
> spin up a new one without PRO). Vercel's Python runtime runs this exact
> FastAPI app as a serverless function on the free Hobby tier with no card
> required. The `backend/Dockerfile` is still included if you'd rather
> self-host elsewhere.

### 1. Get a free Gemini API key

1. Go to **[aistudio.google.com](https://aistudio.google.com)**
2. Sign in with your Google account
3. Click **"Get API Key"** → **"Create API Key"**
4. Copy the key (starts with `AIza...`) — you'll paste it as an environment variable in step 2, not into the app

### 2. Deploy the backend to Vercel

Full walkthrough in **[`backend/README.md`](backend/README.md)** — short version with the CLI:

```bash
npm install -g vercel
cd backend
vercel login
vercel
vercel env add GEMINI_API_KEY production   # paste your key when prompted
vercel --prod
```

Vercel prints your live URL at the end (`https://<something>.vercel.app`).
(Prefer a dashboard-driven flow? `backend/README.md` also covers importing
the repo from GitHub instead of using the CLI.)

### 3. Connect the PWA to your backend

Open VitalAI → **Settings tab → AI Configuration** → paste your backend URL → tap **Save URL**.
The app will test the connection automatically and show whether Gemini is configured.

> Nothing sensitive is stored in the browser anymore — `localStorage` only holds the backend's **URL**, not an API key.

---

## ⚡ Quick Start (Local)

### Option A — Open directly in Chrome (no server needed)

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/vitalaai.git
cd vitalaai

# Open in Chrome/Edge (Firefox has limited PWA support)
# Mac:
open -a "Google Chrome" index.html

# Windows:
start chrome index.html

# Linux:
google-chrome index.html
```

> **Note:** Service Worker only activates on HTTPS or localhost. For full PWA features, use Option B.

### Option B — Local HTTPS server (recommended)

```bash
# Python (built-in)
cd vitalaai
python -m http.server 8080
# → Open http://localhost:8080 in Chrome

# Node.js (with live-server)
npx live-server --port=8080

# Or with serve
npx serve . -p 8080
```

Open Chrome → `http://localhost:8080`

The service worker, offline mode, and "Add to Home Screen" all work on localhost.

### Generate Icons

```bash
pip install Pillow
python generate_icons.py
# Creates icons/ with all required PNG sizes
```

### Run the AI backend locally (optional, for development)

You can run the backend on your own machine instead of deploying to Vercel
while developing:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit .env and paste your GEMINI_API_KEY
uvicorn main:app --reload --port 8000
```

Then, in the PWA's **Settings → AI Configuration**, set the Backend Server URL
to `http://localhost:8000`.

---

## 🐙 Publish to GitHub

```bash
cd vitalaai

# 1. Initialise git
git init
git add .
git commit -m "feat: VitalAI PWA — AI health monitor with Gemini"

# 2. Create repo on github.com (name: vitalaai)
git remote add origin https://github.com/YOUR_USERNAME/vitalaai.git
git branch -M main
git push -u origin main
```

**Recommended GitHub Topics:**  
`pwa`, `health-app`, `gemini-ai`, `android`, `progressive-web-app`, `service-worker`, `health-monitoring`, `first-aid`, `offline-first`

---

## 🚀 Deploy PWA — GitHub Pages (Free)

### Method 1 — GitHub Pages UI (Fastest)

1. Go to your repo on GitHub
2. **Settings** → **Pages**
3. Source: **"Deploy from a branch"**
4. Branch: `main` / Root: `/ (root)`
5. Click **Save**
6. Wait ~60 seconds → your app is live at:
   `https://YOUR_USERNAME.github.io/vitalaai/`

### Method 2 — GitHub Actions (Auto-deploy on every push)

The `.github/workflows/deploy.yml` file handles this automatically. Just push to `main` and GitHub Actions deploys to Pages.

```bash
git push origin main
# → GitHub Actions triggers
# → Validates files
# → Deploys to GitHub Pages
# → Live in ~60 seconds
```

### Custom Domain (Optional)

```bash
# 1. Add CNAME file to repo root
echo "vitalaai.yourdomain.com" > CNAME
git add CNAME && git commit -m "chore: add custom domain" && git push

# 2. Add DNS A records pointing to GitHub's IPs:
#    185.199.108.153
#    185.199.109.153
#    185.199.110.153
#    185.199.111.153

# 3. In GitHub: Settings → Pages → Custom Domain → Save
# 4. Check "Enforce HTTPS"
```

### Alternative Free Hosts

| Platform | Command | Notes |
|----------|---------|-------|
| **Netlify** | Drag & drop folder at netlify.com | Instant deploy |
| **Vercel** | `npx vercel` | Edge CDN, custom domain |
| **Cloudflare Pages** | Connect GitHub repo | Fastest CDN |
| **Firebase Hosting** | `firebase deploy` | Google infra |

---

## 📱 Install on Android

Once deployed to HTTPS:

### Chrome for Android

1. Open the URL in **Chrome for Android**
2. Wait for the **"Add to Home Screen"** banner (bottom of screen)
3. Tap **Add** — OR — Tap **⋮ menu** → **Add to Home Screen**
4. VitalAI appears as a full-screen app on your home screen

### Features as installed Android app
- **Full-screen** (no browser chrome)
- **Splash screen** on launch
- **App icon** on home screen
- **Push notifications** for health alerts
- **Offline mode** with cached vitals
- **Home screen shortcuts** (SOS, AI Check, Vitals)
- **System back button** works correctly

### Enable on Chrome://flags (optional)
- `chrome://flags/#bypass-app-banner-engagement-checks` — show install prompt immediately
- `chrome://flags/#enable-desktop-pwas-elided-extensions-menu` — cleaner app experience

---

## 🏠 Self-Hosting Guide

### Option A — Any Static File Server

```bash
# Python
python -m http.server 443 --bind 0.0.0.0

# Node
npx serve . -p 443 -s

# Nginx (see config below)
```

**⚠️ PWA requires HTTPS.** For local testing, localhost works. For remote hosting, you need a TLS certificate.

### Option B — Nginx + SSL (Production)

```nginx
server {
    listen 443 ssl http2;
    server_name vitalaai.yourdomain.com;

    # Let's Encrypt SSL (free)
    ssl_certificate     /etc/letsencrypt/live/vitalaai.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/vitalaai.yourdomain.com/privkey.pem;

    root /var/www/vitalaai;
    index index.html;

    # Required headers for PWA
    add_header Service-Worker-Allowed "/";
    add_header X-Content-Type-Options "nosniff";
    add_header X-Frame-Options "DENY";

    # Cache static assets
    location ~* \.(js|css|png|jpg|svg|json|woff2)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Don't cache service worker or manifest
    location ~ ^/(sw\.js|manifest\.json)$ {
        expires -1;
        add_header Cache-Control "no-cache, no-store";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
server {
    listen 80;
    server_name vitalaai.yourdomain.com;
    return 301 https://$host$request_uri;
}
```

```bash
# Get free SSL with Certbot
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d vitalaai.yourdomain.com
```

### Option C — Docker (frontend only)

This packages the static PWA files behind nginx. It does **not** include the
AI backend — see Option D for that.

```dockerfile
# Dockerfile
FROM nginx:alpine
COPY . /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

```bash
docker build -t vitalaai .
docker run -d -p 80:80 vitalaai
```

### Option D — AI Backend on Vercel (free, no Docker needed)

The `backend/` folder is a separate FastAPI service — this is what
actually calls Gemini. It deploys as a Vercel Function on Vercel's free
Hobby tier, independently of the static frontend.

See **[`backend/README.md`](backend/README.md)** for the full deploy guide.
Short version with the CLI:

```bash
npm install -g vercel
cd backend
vercel login
vercel
vercel env add GEMINI_API_KEY production
vercel --prod
```

Prefer a Docker container instead (Cloud Run, Fly.io, your own server)?
`backend/Dockerfile` runs the exact same `main.py` — it just needs
`GEMINI_API_KEY` set and port 8000 (or `$PORT`) reachable.

---

## 🤖 How the AI Works

### Backend-Mediated Gemini Integration

The PWA never calls Gemini directly. When you submit symptoms (and
optionally medications), it sends them to **your VitalAI Backend**
(`POST /api/analyze`), which:

1. **Bundles context** from your request:
   ```json
   {
     "symptoms": "chest pain, left arm pain, cold sweats — 20 min",
     "medications": "aspirin 75mg daily",
     "vitals": { "hr": 95, "spo2": 97, "temp": 36.8, "bp_systolic": 130, "bp_diastolic": 85 },
     "profile": { "age": 23, "blood_type": "B+", "conditions": "mild hypertension" }
   }
   ```

2. **Sends it to Gemini** with a structured system prompt forcing:
   ```
   SEVERITY: MILD / MODERATE / SEVERE / CRITICAL
   ASSESSMENT: differential possibilities
   IMMEDIATE ACTIONS: numbered steps
   FIRST AID: step-by-step
   MEDICATIONS / REMEDIES: OTC options + dosage
   MEDICATION SAFETY CHECK: only included when `medications` is provided —
     a per-medication verdict of [APPROPRIATE] / [CAUTION] / [NOT RECOMMENDED]
     / [SEE A DOCTOR] against your reported symptoms, vitals, and conditions
   WARNING SIGNS - CALL EMERGENCY SERVICES IF: bullet list
   DOCTOR VISIT: urgency timeline
   ```

3. **Parses Gemini's response into structured JSON** on the server (severity,
   assessment, actions, warning signs, medication verdicts, etc.) and returns
   that to the app, which renders:
   - A colour-coded severity indicator
   - Formatted sections with icons
   - A dedicated medication safety panel with a coloured tag per medication (when applicable)
   - The medical disclaimer footer

### Model Fallback Chain

Google periodically retires older Gemini model IDs (`gemini-2.0-flash`, for
example, was retired June 1, 2026). The backend tries a small chain of
models in order — `gemini-3.5-flash` → `gemini-2.5-flash` →
`gemini-3.1-flash-lite` by default — and automatically falls through to the
next one if a model returns "not found." Configure this via `GEMINI_MODEL`
and `GEMINI_FALLBACK_MODELS` in the backend's environment (see
[`backend/.env.example`](backend/.env.example)) — no frontend redeploy needed.

### System Prompt Design

The system prompt (in `backend/main.py`) explicitly tells Gemini to:
- Give **actionable emergency steps first**
- Always distinguish between OTC and prescription medications
- Evaluate listed medications against symptoms, vitals, and conditions when provided
- Provide **specific emergency-call indicators**
- Include a disclaimer that this is not a substitute for professional care
- Never refuse to engage — if information is missing, say so within the relevant section

---

## 📡 Sensor Simulation & Real Sensors

### Current: Simulation Mode

VitalAI uses a realistic sensor simulation by default:

```javascript
// Sensors drift toward a target with Gaussian noise
sensorState.hr += (target - current) * 0.3 + (Math.random() - 0.5) * 3;
```

This produces natural-looking vital sign variation with:
- Bradycardia/tachycardia detection
- SpO₂ desaturation events
- Temperature elevation alerts

### Real Sensors (Device APIs)

To connect to real device sensors, add to `index.html`:

```javascript
// Heart Rate (requires Bluetooth HR monitor)
if ('bluetooth' in navigator) {
  const device = await navigator.bluetooth.requestDevice({
    filters: [{ services: ['heart_rate'] }]
  });
  const server = await device.gatt.connect();
  const service = await server.getPrimaryService('heart_rate');
  const characteristic = await service.getCharacteristic('heart_rate_measurement');
  await characteristic.startNotifications();
  characteristic.addEventListener('characteristicvaluechanged', e => {
    sensorState.hr = e.target.value.getUint8(1); // Parse HR value
  });
}

// Accelerometer (activity tracking)
if ('Accelerometer' in window) {
  const accel = new Accelerometer({ frequency: 10 });
  accel.addEventListener('reading', () => {
    const magnitude = Math.sqrt(accel.x**2 + accel.y**2 + accel.z**2);
    // Step detection algorithm
    if (magnitude > 12) sensorState.steps++;
  });
  accel.start();
}

// Ambient light (screen auto-dimming based on environment)
if ('AmbientLightSensor' in window) {
  const sensor = new AmbientLightSensor();
  sensor.addEventListener('reading', () => {
    document.body.style.filter = sensor.illuminance < 50 ? 'brightness(0.7)' : '';
  });
  sensor.start();
}
```

### Geolocation for Emergency SOS

```javascript
// Auto-attach location to SOS alert
async function triggerSOS() {
  const pos = await navigator.geolocation.getCurrentPosition();
  const { latitude, longitude } = pos.coords;
  const mapsUrl = `https://maps.google.com/?q=${latitude},${longitude}`;
  // Send SMS/email with location to emergency contacts
  window.open(`sms:911?body=EMERGENCY. My location: ${mapsUrl}`);
}
```

---

## 🎨 Customisation Guide

### Change Patient Profile

The profile sent with every AI request lives in one place — `PROFILE_DATA`
in `index.html` — so it matches what's shown in the Settings view:

```javascript
const PROFILE_DATA = {
  age: 23, bloodType: 'B+', weightKg: 60, heightCm: 179,
  conditions: 'Mild hypertension',
};
```

Update this object (and the matching text in the Settings view profile card)
to reflect a different patient profile — it's included in every
`/api/analyze` request so Gemini's guidance accounts for age, blood type,
and known conditions.

### Add a New Vital Sign

```javascript
// 1. Add to sensorState
sensorState.glucose = 95; // mg/dL

// 2. Add a card to the vitals grid in HTML
<div class="vital-mini">
  <div class="vm-icon">🩸</div>
  <div><span class="vm-val" id="glucoseVal">95</span><span class="vm-unit">mg/dL</span></div>
  <div class="vm-label">Blood Glucose</div>
</div>

// 3. Update in tickSensors()
sensorState.glucose += (Math.random() - 0.5) * 2;
document.getElementById('glucoseVal').textContent = Math.round(sensorState.glucose);
```

### Change the AI Model Prompt

The prompt now lives server-side. Edit `BASE_SYSTEM_PROMPT`, `MEDICATION_CHECK_BLOCK`,
and `WARNING_AND_CLOSING_BLOCK` in `backend/main.py` to customise the response
format, language (Spanish, French, etc.), or add specific medical guidelines —
then redeploy the backend (no frontend changes or app store update needed).

### Add a New First Aid Guide

The first aid guides are inline in `index.html` as the `firstAidData` object
— add a new entry there:

```javascript
const firstAidData = {
  seizure: {
    title: "🧠 Seizure — Bystander Response",
    steps: [
      { n: 1, text: "<strong>Stay calm:</strong> Time the seizure from start to finish." },
      // ...
    ]
  },
  // ...existing guides (choking, stroke, bleeding, etc.)
};
```

Then add a card in the Emergency view HTML and a case in `openFirstAid()`.

---

## 📚 PWA Deep Dive

### What Makes It a PWA?

| Requirement | Implementation |
|-------------|---------------|
| **HTTPS** | GitHub Pages provides free HTTPS |
| **Web App Manifest** | `manifest.json` — name, icons, display mode |
| **Service Worker** | `sw.js` — offline caching, push, background sync |
| **Responsive** | Mobile-first CSS, viewport meta tag, safe areas |
| **App-like UX** | No browser chrome, standalone display, status bar overlay |
| **Installable** | `beforeinstallprompt` event, "Add to Home Screen" |
| **Offline** | Cache-first strategy, offline fallback page |

### Service Worker Strategies Used

| Resource Type | Strategy | Reason |
|---------------|----------|--------|
| App shell (HTML/CSS/JS) | Cache-first + background update | Fast load, auto-refresh |
| Google Fonts | Cache-first | Font stability |
| AI Backend API | Network-only | AI responses can't be cached, and the backend URL is user-configurable |
| Images/icons | Cache-first | Rarely changes |
| Navigation (HTML) | Cache with offline fallback | Always show something |

### Lighthouse Score Targets

After deploying, run Lighthouse audit (Chrome DevTools → Lighthouse):

| Category | Target |
|----------|--------|
| Performance | ≥ 90 |
| Accessibility | ≥ 90 |
| Best Practices | ≥ 95 |
| SEO | ≥ 90 |
| PWA | ✅ All checks |

---

## 📚 Learning Resources

| Resource | What You'll Learn |
|----------|-----------------|
| [web.dev/learn/pwa](https://web.dev/learn/pwa/) | Official PWA learning path from Google |
| [Google AI Studio](https://aistudio.google.com) | Gemini API playground and documentation |
| [MDN Service Workers](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API) | Complete service worker API reference |
| [web.dev/add-manifest](https://web.dev/add-manifest/) | Web app manifest guide |
| [Workbox](https://developer.chrome.com/docs/workbox/) | Google's SW library for production |
| [MDN Web Sensors](https://developer.mozilla.org/en-US/docs/Web/API/Sensor_APIs) | Device sensor APIs |
| [WHO First Aid Guidelines](https://www.who.int/teams/integrated-health-services/clinical-services-and-systems/first-aid) | Evidence-based first aid protocols |
| [Gemini API Docs](https://ai.google.dev/gemini-api/docs) | Gemini models, system instructions, streaming |

---

## ⚠️ Medical Disclaimer

> **VitalAI is an educational and informational tool only.**
>
> - It is **NOT** a medical device and does **NOT** provide medical diagnosis
> - AI responses from Gemini are **informational guidance only** — not professional medical advice
> - Sensor data is **simulated by default** and does not represent actual patient readings
> - **Always call emergency services (911/112/999) for life-threatening situations**
> - Always consult a qualified healthcare professional for medical decisions
> - The developers of VitalAI are not liable for any medical decisions made based on this app

---

## 🤝 Contributing

1. Fork → `git checkout -b feat/my-feature`
2. Code → `git commit -m "feat: add glucose monitoring"`
3. Push → `git push origin feat/my-feature`
4. Open a Pull Request

**Ideas welcome:**
- [ ] Real Bluetooth HR monitor integration
- [ ] Medication reminder scheduler with notifications
- [ ] Multi-language support (ES, FR, HI, YO)
- [ ] Dark/light theme toggle
- [ ] Export health reports as PDF
- [ ] Family member profiles
- [ ] Doctor appointment booking integration
- [ ] Wearable sync (Fitbit, Garmin API)

---

## 📄 License

MIT License — free to use, modify, and distribute.  
**See LICENSE for details.**

---

<div align="center">

Made with ❤️ · Powered by Gemini AI · Built as a PWA for Android

🏥 **In a real emergency, always call emergency services immediately.**

⭐ Star this repo if it helped you!

</div>
