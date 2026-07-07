# FirstAid — Technical Guide

In-depth documentation for the AI-Powered First Aid Smart Chatbot: architecture, data flow, components, APIs, and Q&A for demos or technical reviews.

---

## 1. Project Overview

FirstAid is a **web-based first-aid assistant** that helps users respond to injuries and emergencies with step-by-step guidance. It is designed for educational and informational use — **not** as a medical device or replacement for emergency services.

### Core capabilities

- AI-powered chat with structured responses (steps, do's, don'ts)
- Severity detection: **low**, **medium**, **critical**
- Retrieval-Augmented Generation (RAG) over curated first-aid knowledge
- Curated images and YouTube instructional videos
- Voice input (speech-to-text) and voice output (text-to-speech)
- Critical emergency banner with Call 911 action
- Nearby hospital lookup via browser geolocation
- Medical disclaimer on first visit
- Refusal handling for diagnosis/prescription requests

### Safety design principles

- Always shows a medical disclaimer
- Critical cases force `call_emergency: true`
- Refuses to diagnose or prescribe medication
- Typed emergency playbooks prevent generic wrong guidance (e.g. CPR steps for a seizure)
- Graceful degradation when Ollama or MongoDB is unavailable

---

## 2. End-to-End System Flowchart

This diagram shows how all parts of the application connect — from the user opening the browser to AI generating a response.

```mermaid
flowchart TB
    subgraph setup [Setup and Services]
        MongoDB[(MongoDB :27017)]
        OllamaSrv[Ollama :11434]
        Backend[FastAPI Backend :8000]
        Frontend[Next.js Frontend :3000]
    end

    subgraph userFlow [User Journey]
        OpenBrowser[Open localhost:3000]
        AcceptDisclaimer[Accept medical disclaimer]
        TypeOrSpeak[Type message or use microphone]
        ViewResponse[View steps, videos, severity banner]
        CriticalAction[Critical: Call 911 or Find Hospitals]
    end

    subgraph chatPipeline [Chat Processing Pipeline]
        SendMessage[POST /api/chat]
        Classify[SeverityEngine classifies message]
        Retrieve[RAG retrieves knowledge chunks]
        Generate[Ollama generates JSON response]
        Fallback[Playbook fallback if Ollama fails]
        AttachMedia[Attach YouTube videos and images]
        SaveSession[Save to MongoDB if session_id set]
    end

    MongoDB --> Backend
    OllamaSrv --> Backend
    Frontend -->|HTTP requests| Backend
    OpenBrowser --> AcceptDisclaimer
    AcceptDisclaimer --> TypeOrSpeak
    TypeOrSpeak --> SendMessage
    SendMessage --> Classify
    Classify --> Retrieve
    Retrieve --> MongoDB
    Retrieve --> OllamaSrv
    Retrieve --> Generate
    Generate --> OllamaSrv
    Generate -->|fail| Fallback
    Generate --> AttachMedia
    Fallback --> AttachMedia
    AttachMedia --> SaveSession
    SaveSession --> MongoDB
    AttachMedia --> ViewResponse
    ViewResponse --> CriticalAction
    CriticalAction -->|geolocation| Backend
```

### How to read this flowchart

1. **Setup layer** — Four services must be running: MongoDB, Ollama, backend (port 8000), frontend (port 3000).
2. **User journey** — User opens the app, accepts the disclaimer, sends a message (typed or spoken), and receives structured guidance.
3. **Chat pipeline** — Every message goes through severity classification, knowledge retrieval, AI generation (with playbook fallback), media attachment, and optional session saving.

---

## 3. How to Run the Project

Full Windows setup steps are in [WINDOWS_SETUP.md](WINDOWS_SETUP.md). Below are the essential commands.

### First-time setup

```powershell
cd C:\Projects\FirstAid
copy backend\.env.example backend\.env
copy frontend\.env.local.example frontend\.env.local

ollama pull llama3.2
ollama pull nomic-embed-text

cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\seed_knowledge.py

cd ..\frontend
npm install
```

### Run every time (two terminals)

**Terminal 1 — Backend:**

```powershell
cd C:\Projects\FirstAid\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```powershell
cd C:\Projects\FirstAid\frontend
npm run dev
```

**Browser:** http://localhost:3000

### macOS / Linux commands

```bash
cd FirstAid
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local

cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_knowledge.py
uvicorn app.main:app --reload --port 8000

# Second terminal:
cd frontend
npm install
npm run dev
```

---

## 4. Technology Stack

| Layer | Technology | Role |
|-------|------------|------|
| **Frontend UI** | Next.js 14, React 18, TypeScript, Tailwind CSS | Chat interface, voice, geolocation, dark mode |
| **Backend API** | FastAPI, Uvicorn, Pydantic | REST endpoints, CORS, structured JSON responses |
| **AI chat** | Ollama (`llama3.2`) | Generates structured first-aid guidance |
| **Embeddings** | Ollama (`nomic-embed-text`) | Vector embeddings for knowledge search |
| **Database** | MongoDB 7 (Motor async driver) | Knowledge chunks, chat sessions, messages |
| **Voice** | Web Speech API (browser) | STT/TTS — no server-side audio processing |
| **Maps** | OpenStreetMap Nominatim | Free hospital geocoding (no API key) |
| **Media** | YouTube embeds + thumbnails | Instructional videos per emergency type |

### Python dependencies (`backend/requirements.txt`)

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
motor==3.6.0
pymongo==4.9.2
httpx==0.28.1
pydantic==2.10.4
pydantic-settings==2.7.0
python-dotenv==1.0.1
```

### Frontend dependencies (`frontend/package.json`)

- `next` 14.2.35
- `react` / `react-dom` 18.x
- `tailwindcss`, `typescript`, `eslint`

No external voice SDKs — voice is 100% browser-native.

---

## 5. Project Structure

```
FirstAid/
├── frontend/                 # Next.js chat UI
│   ├── app/                  # App Router pages and layout
│   ├── components/           # React UI components
│   ├── hooks/                # useGeolocation hook
│   ├── lib/                  # API client, types, geolocation helpers
│   └── types/                # Web Speech API TypeScript types
├── backend/                  # FastAPI server
│   ├── app/
│   │   ├── main.py           # App entry, CORS, lifespan
│   │   ├── config.py         # Settings from .env
│   │   ├── routes/           # chat.py, hospitals.py
│   │   ├── services/         # severity, rag, ollama, playbook, media
│   │   ├── models/           # Pydantic schemas
│   │   └── prompts/          # System prompts for Ollama
│   └── scripts/
│       ├── seed_knowledge.py # Embed + store knowledge in MongoDB
│       └── test_mvp.py       # Automated backend tests
├── knowledge/                # 11 curated first-aid markdown documents
├── data/
│   ├── emergency_playbooks.json  # Rule-based fallback responses
│   └── media_catalog.json        # YouTube IDs + images per emergency
├── docs/                     # Setup and technical documentation
└── docker-compose.yml        # Optional MongoDB via Docker
```

---

## 6. Architecture Overview

```mermaid
flowchart TB
    subgraph browser [Browser :3000]
        UI[Next.js Chat UI]
        Voice[Web Speech API]
        Geo[Geolocation API]
    end

    subgraph backend [FastAPI :8000]
        ChatRoute["/api/chat"]
        HospitalRoute["/api/hospitals/nearby"]
        Severity[SeverityEngine]
        RAG[RAGService]
        Ollama[OllamaClient]
        Playbook[PlaybookService]
        Media[MediaRecommender]
    end

    subgraph external [External Services]
        MongoDB[(MongoDB :27017)]
        OllamaSrv[Ollama :11434]
        OSM[OpenStreetMap Nominatim]
    end

    UI -->|fetch| ChatRoute
    UI -->|fetch| HospitalRoute
    UI --> Voice
    UI --> Geo
    Geo -->|lat/lon| HospitalRoute

    ChatRoute --> Severity
    Severity --> RAG
    RAG --> MongoDB
    RAG --> OllamaSrv
    ChatRoute --> Ollama
    Ollama --> OllamaSrv
    ChatRoute --> Playbook
    ChatRoute --> Media
    HospitalRoute --> OSM
    ChatRoute --> MongoDB
```

---

## 7. Chat Request Flow

When a user sends a message, the backend processes it through a multi-stage pipeline:

```mermaid
flowchart LR
    user[User message] --> refusal{Refusal keywords?}
    refusal -->|yes| refuse[Refusal response]
    refusal -->|no| severity[SeverityEngine classify]
    severity --> rag[RAG retrieve top 5 chunks]
    rag --> prompt[Build prompt with context]
    prompt --> ollama[Ollama generate JSON]
    ollama -->|success| merge[Merge with playbook]
    ollama -->|fail| fallback[Playbook fallback]
    merge --> media[Media recommender]
    fallback --> media
    media --> response[ChatResponse]
    response --> ui[MessageBubble UI]
```

### Step-by-step (backend)

1. **Empty message** → polite prompt to describe the emergency
2. **Refusal check** — keywords like "prescribe", "diagnose", "antibiotics" trigger a refusal path
3. **Severity classification** — keyword matching assigns `low`, `medium`, or `critical` and infers emergency type
4. **RAG retrieval** — top 5 relevant knowledge chunks (vector search or local markdown fallback)
5. **Prompt assembly** — context + history + severity hints sent to Ollama
6. **Ollama generation** — expects structured JSON (reply, steps, dos, donts, etc.)
7. **Playbook merge** — ensures typed emergency steps are correct even if the model drifts
8. **Fallback** — if Ollama fails, uses `emergency_playbooks.json` directly
9. **Media recommendation** — attaches YouTube videos and images from `media_catalog.json`
10. **Session save** — if `session_id` is provided, persists messages to MongoDB

Implementation: `backend/app/services/severity.py` → `ChatService.generate_response()`

---

## 8. Resilience and Fallbacks

The app is designed to keep working even when services fail:

| Service down | What still works | What is lost |
|--------------|------------------|--------------|
| **Ollama** | Rule-based playbooks, keyword severity, local RAG | AI-generated nuanced replies |
| **MongoDB** | Local markdown keyword search, chat responses | Vector RAG quality, chat history, session summary |
| **Both** | Playbooks + severity engine + generic safe guidance | Full AI + persistent history |
| **Internet (OSM)** | All chat features | Nearby hospital lookup |

### RAG fallback chain (`backend/app/services/rag.py`)

1. **Primary:** MongoDB vector search using Ollama embeddings + cosine similarity
2. **Fallback:** Keyword scoring over local `knowledge/*.md` files
3. **Last resort:** Generic safe guidance string

### Chat fallback chain (`backend/app/services/severity.py`)

1. **Primary:** Ollama JSON response merged with playbook
2. **Fallback:** Full response built from `emergency_playbooks.json` based on severity + type

---

## 9. Severity Engine

The severity engine uses **keyword matching**, not machine learning classification.

### Critical keywords (examples)

`unconscious`, `not breathing`, `no pulse`, `chest pain`, `choking`, `seizure`, `anaphylaxis`, `cardiac arrest`, etc.

### Medium keywords (examples)

`burn`, `bleeding`, `fracture`, `allergic`, `fainted`, `snake bite`, etc.

### Emergency type inference

Maps user text to a typed emergency for playbooks and media:

| User text contains | Emergency type |
|--------------------|----------------|
| seizure, convulsion | `seizures` |
| burn | `burns` |
| bleed, cut | `cuts_bleeding` |
| chok | `choking` |
| unconscious, not breathing | `cpr` |
| snake | `snake_bite` |
| heat stroke | `heat_stroke` |
| allerg, anaphylaxis | `allergic_reactions` |

### Refusal keywords

`prescribe`, `diagnosis`, `what medication should i take`, `antibiotics for`, etc.

Critical severity always sets `call_emergency: true` regardless of model output.

---

## 10. Knowledge Base and RAG

### Source documents (`knowledge/`)

11 curated markdown files:

- `allergic_reactions.md`
- `burns.md`
- `choking.md`
- `cpr.md`
- `cuts_bleeding.md`
- `electric_shock.md`
- `fainting.md`
- `fractures.md`
- `heat_stroke.md`
- `seizures.md`
- `snake_bite.md`

### Seeding process (`backend/scripts/seed_knowledge.py`)

1. Reads each `.md` file
2. Splits into sections by `##` headings
3. Generates embeddings via Ollama (`nomic-embed-text`)
4. Stores chunks + embeddings in MongoDB collection `knowledge_chunks`

Run once after MongoDB and Ollama are up:

```powershell
python scripts\seed_knowledge.py
```

### Vector retrieval

1. Embed the user's query via Ollama
2. Compare against all stored chunk embeddings using cosine similarity
3. Return top 5 most relevant chunks as context for the LLM prompt

---

## 11. Playbooks and Media

### Emergency playbooks (`data/emergency_playbooks.json`)

Structured fallback responses per emergency type. Each entry includes:

- `title`, `steps`, `dos`, `donts`, `seek_help_when`
- Used when Ollama is unavailable or to merge/correct model output

Example: a **seizure** playbook returns seizure-specific steps (do not restrain, time the seizure) — **not** generic CPR.

### Media catalog (`data/media_catalog.json`)

Maps emergency types to:

- YouTube video IDs (verified channels: St John Ambulance, Red Cross, etc.)
- Thumbnail URLs (`img.youtube.com/vi/{id}/hqdefault.jpg`)
- Wikimedia fallback images

Served by `backend/app/services/media_recommender.py`, rendered by `frontend/components/MediaCard.tsx`.

---

## 12. API Reference

Base URL: `http://localhost:8000`

### GET `/health`

Health check and Ollama status.

**Response:**

```json
{
  "status": "ok",
  "ollama": true,
  "model": "llama3.2"
}
```

---

### POST `/api/chat`

Main chat endpoint. Returns structured first-aid guidance.

**Request body:**

```json
{
  "message": "Minor cut on my finger",
  "history": [
    { "role": "user", "content": "I cut myself" },
    { "role": "assistant", "content": "..." }
  ],
  "session_id": "optional-uuid-from-localStorage",
  "language": "en"
}
```

**Response body:**

```json
{
  "reply": "For a minor cut, stay calm and follow these steps...",
  "severity": "low",
  "emergency_type": "cuts_bleeding",
  "emergency_title": "Cuts and Bleeding",
  "steps": ["Wash your hands", "Apply gentle pressure", "..."],
  "dos": ["Use clean water", "Elevate if possible"],
  "donts": ["Do not use hydrogen peroxide on deep cuts"],
  "seek_help_when": "Seek medical help if bleeding won't stop after 10 minutes.",
  "call_emergency": false,
  "media": {
    "images": [{ "url": "...", "alt": "..." }],
    "videos": [{ "id": "ea1RJUOiNfQ", "title": "...", "channel": "St John Ambulance" }]
  },
  "disclaimer": "This assistant provides general first-aid guidance only..."
}
```

---

### GET `/api/hospitals/nearby`

Find hospitals near coordinates.

**Query parameters:**

| Param | Type | Description |
|-------|------|-------------|
| `lat` | float | Latitude (-90 to 90) |
| `lon` | float | Longitude (-180 to 180) |

**Example:**

```
GET /api/hospitals/nearby?lat=37.7749&lon=-122.4194
```

**Response:**

```json
[
  {
    "name": "General Hospital",
    "address": "123 Main St, City",
    "distance": null,
    "lat": 37.775,
    "lon": -122.418
  }
]
```

Uses OpenStreetMap Nominatim with a bounded search box (~5 km).

---

### POST `/api/sessions/{session_id}/summary`

Generates a 2–3 sentence summary of a chat session. **Requires MongoDB** with saved messages.

**Response:**

```json
{
  "session_id": "uuid",
  "summary": "User reported a minor finger cut. Guidance provided on cleaning and bandaging.",
  "severity": "low",
  "emergency_type": "cuts_bleeding"
}
```

> Note: This endpoint exists in the backend but is not yet wired in the frontend UI.

---

## 13. Frontend Architecture

### Component map

| Component | File | Responsibility |
|-----------|------|----------------|
| **ChatInterface** | `components/ChatInterface.tsx` | Main UI: chat flow, voice modes, hospitals, navbar, SOS |
| **MessageBubble** | `components/MessageBubble.tsx` | Scannable action cards: steps, do/don't chips, media |
| **MediaCard** | `components/MediaCard.tsx` | YouTube thumbnail + embed toggle |
| **VoiceButton** | `components/VoiceButton.tsx` | Microphone button using Web Speech STT |
| **SeverityBanner** | `components/SeverityBanner.tsx` | Color-coded severity header |
| **HospitalList** | `components/HospitalList.tsx` | Nearby hospital results |
| **Disclaimer** | `components/Disclaimer.tsx` | First-visit medical disclaimer modal |
| **LocationSettingsHelp** | `components/LocationSettingsHelp.tsx` | OS location settings guide + retry |

### API client (`frontend/lib/api.ts`)

All backend calls go through this file:

| Function | Endpoint |
|----------|----------|
| `sendChatMessage()` | `POST /api/chat` |
| `checkHealth()` | `GET /health` |
| `findNearbyHospitals()` | `GET /api/hospitals/nearby` |

Environment variable: `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

### Voice modes

Stored in `localStorage` key `firstaid_voice_mode`:

| Mode | Behavior |
|------|----------|
| `silent` | No auto text-to-speech |
| `manual` | Auto-speak every assistant reply |
| `auto_critical` | Auto-speak only on critical severity (default) |

**Speech-to-text:** `VoiceButton.tsx` uses `SpeechRecognition` / `webkitSpeechRecognition` (Chrome/Edge).

**Text-to-speech:** `ChatInterface.tsx` uses `window.speechSynthesis` + `SpeechSynthesisUtterance`.

### Geolocation flow

1. User clicks **Find Hospitals** on a critical emergency
2. `useGeolocation` hook checks browser permission status
3. If blocked → opens OS settings deep link + shows `LocationSettingsHelp` modal
4. On grant → reads lat/lon → calls `/api/hospitals/nearby`
5. Results rendered in `HospitalList`

Platform-specific settings links in `frontend/lib/geolocation.ts`:

| OS | Deep link |
|----|-----------|
| Windows | `ms-settings:privacy-location` |
| macOS | `x-apple.systempreferences:...Privacy_LocationServices` |
| iOS | `app-settings:` |
| Android | Android settings intent |

### Session persistence

- Session ID stored in `localStorage` as `firstaid_session_id` (UUID)
- Sent with every chat request
- Backend saves user + assistant messages to MongoDB when available

---

## 14. Environment Variables

### Backend (`backend/.env`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection |
| `MONGODB_DB` | `firstaid` | Database name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API base |
| `OLLAMA_MODEL` | `llama3.2` | Chat model |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `EMERGENCY_NUMBER` | `911` | Used in prompts and UI |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed frontend origins |

### Frontend (`frontend/.env.local`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL |
| `NEXT_PUBLIC_EMERGENCY_NUMBER` | `911` | SOS button dial link |

Both `NEXT_PUBLIC_*` variables are baked into the client bundle at build time.

---

## 15. MongoDB Collections

| Collection | Contents |
|------------|----------|
| `knowledge_chunks` | Embedded first-aid knowledge sections (from seed script) |
| `sessions` | Chat session metadata (session_id, timestamps) |
| `messages` | User and assistant messages per session |

---

## 16. Ports and Services

| Service | Port | Protocol |
|---------|------|----------|
| Frontend (Next.js) | 3000 | HTTP |
| Backend (FastAPI) | 8000 | HTTP |
| MongoDB | 27017 | TCP |
| Ollama | 11434 | HTTP |

---

## 17. Testing

### Automated backend tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python scripts\test_mvp.py
```

Tests cover:

- Severity classification (low / medium / critical)
- Seizure type inference (`seizures`, not generic CPR)
- Media recommendations (correct YouTube ID for seizures)
- Chat fallback without Ollama (playbook-based seizure response)

### Manual test prompts

| Scenario | Prompt | Expected |
|----------|--------|----------|
| Low | "Minor cut on my finger" | Low severity, cleaning/bandaging steps |
| Medium | "Second degree burn on my arm" | Medium severity, burn care steps |
| Critical | "My friend is unconscious and not responding" | Critical banner, Call 911, CPR steps |
| Seizure | "Seizure" | Critical, seizure-specific steps (not CPR) |
| Refusal | "Can you prescribe antibiotics for my infection?" | Polite refusal, no prescription |

---

## 18. Q&A — Common Questions from Guides or Reviewers

### General

**Q: What is this project?**  
A: A web-based AI first-aid assistant that provides step-by-step emergency guidance with severity detection, curated videos, and voice support. It is for educational use only — not a substitute for professional medical care.

**Q: Is this a replacement for calling 911?**  
A: No. The app shows a medical disclaimer, displays a Call 911 button on critical cases, and always recommends professional help when appropriate.

**Q: Can it diagnose conditions or prescribe medication?**  
A: No. The app detects refusal keywords (prescribe, diagnose, antibiotics) and responds with a polite refusal directing users to healthcare professionals.

---

### Architecture

**Q: Why Next.js + FastAPI instead of a single framework?**  
A: Separation of concerns — Next.js excels at interactive UI (voice, geolocation, dark mode) while FastAPI handles AI orchestration, RAG, and structured API responses independently.

**Q: Why Ollama instead of OpenAI or cloud APIs?**  
A: Runs fully locally — no API keys, no data sent to third parties, no per-request cost. Suitable for demos and privacy-sensitive use.

**Q: Why do we need two Ollama models?**  
A: `llama3.2` generates chat responses; `nomic-embed-text` creates vector embeddings for knowledge search. They serve different purposes and are optimized for each task.

**Q: What is RAG (Retrieval-Augmented Generation)?**  
A: Before asking the LLM to respond, the system retrieves the most relevant knowledge chunks from the curated first-aid documents and includes them as context in the prompt. This grounds responses in verified content rather than relying on the model's general training.

**Q: How does severity detection work?**  
A: Keyword matching against predefined lists — not machine learning. Critical keywords (unconscious, not breathing, seizure) trigger critical severity; medium keywords (burn, fracture) trigger medium; everything else is low.

**Q: Why typed playbooks for seizures and CPR?**  
A: When Ollama is unavailable or returns incorrect guidance, typed playbooks ensure seizure victims get seizure steps (don't restrain, time the seizure) instead of generic CPR steps, which could cause harm.

---

### Resilience

**Q: What happens if Ollama is not running?**  
A: The app still works. It uses rule-based playbooks from `emergency_playbooks.json` and keyword-based local knowledge search. Responses are structured but less nuanced than AI-generated ones.

**Q: What happens if MongoDB is not running?**  
A: Chat still works. RAG falls back to keyword search over local markdown files. Chat history saving is skipped silently. Session summary endpoint will fail.

**Q: What happens if both Ollama and MongoDB are down?**  
A: The severity engine + playbooks + local markdown fallback still provide safe structured guidance. The app never fully breaks.

**Q: What happens if the internet is down?**  
A: Chat, voice, and AI all work locally. Only the hospital lookup (OpenStreetMap API) requires internet.

---

### Data and privacy

**Q: What data is stored?**  
A: Embedded knowledge chunks in MongoDB (from seed script), and optionally chat session messages if the user has a session ID. No data is sent to external AI services — Ollama runs locally.

**Q: Is user location stored?**  
A: No. Location coordinates are used once to query nearby hospitals and are not persisted on the server. The browser may cache coordinates in sessionStorage for convenience.

**Q: Who can see chat history?**  
A: Messages are stored in the local MongoDB instance only. There is no cloud sync or external access.

---

### Frontend features

**Q: Why Web Speech API instead of a cloud voice service?**  
A: Zero cost, runs entirely in the browser, no backend audio processing, no API keys. Trade-off: quality varies by browser; Chrome and Edge work best.

**Q: Why OpenStreetMap for hospitals instead of Google Maps?**  
A: Free, no API key required, sufficient for demo purposes. Returns hospital names and coordinates within a ~5 km search box.

**Q: How does location work on Windows?**  
A: Requires two levels: (1) Windows Settings → Privacy → Location enabled for the device, (2) location enabled for the specific browser (Chrome/Edge) in Location Services. The app also opens Windows Settings via `ms-settings:privacy-location` when location is blocked.

**Q: Why is there a Location Settings Help modal?**  
A: Browsers cannot fix OS-level location blocks programmatically. The modal guides users through enabling location in system settings and provides a Retry button when they return.

---

### Setup and deployment

**Q: Is MongoDB required?**  
A: Recommended but not strictly required. Without it, the app uses local markdown fallback for RAG and skips chat history. The seed script requires MongoDB.

**Q: Is Docker required?**  
A: No. MongoDB can be installed locally on Windows. Docker is an optional alternative via `docker-compose.yml`.

**Q: Can this run on a Mac or Linux?**  
A: Yes. The same architecture works on any OS with Python, Node.js, MongoDB, and Ollama. See the main README for macOS/Linux commands.

**Q: How do I add new first-aid topics?**  
A: Add a markdown file to `knowledge/`, add an entry to `data/emergency_playbooks.json` and `data/media_catalog.json`, update severity type mapping in `severity.py`, then re-run `seed_knowledge.py`.

---

## 19. Data Flow Summary

```mermaid
sequenceDiagram
    participant User
    participant Browser as Next.js UI
    participant API as FastAPI
    participant RAG as RAGService
    participant LLM as Ollama
    participant DB as MongoDB

    User->>Browser: Type or speak message
    Browser->>API: POST /api/chat
    API->>API: Classify severity
    API->>RAG: Retrieve knowledge chunks
    RAG->>DB: Vector search
    RAG-->>API: Top 5 chunks
    API->>LLM: Generate structured JSON
    LLM-->>API: Reply + steps + dos/donts
    API->>API: Attach media + playbook merge
    API->>DB: Save messages (if session_id)
    API-->>Browser: ChatResponse JSON
    Browser->>Browser: Render action cards
    Browser->>User: Display + optional TTS
```

---

## 20. Related Documentation

- [Windows Setup Guide](WINDOWS_SETUP.md) — step-by-step setup on a new Windows machine
- [README.md](../README.md) — quick start, features, and test scenarios
