# AI-Powered First Aid Smart Chatbot

A web-based AI first-aid assistant that provides step-by-step emergency guidance with severity detection, curated images, YouTube tutorials, and voice input/output.

## Stack

- **Frontend:** Next.js 14, TypeScript, Tailwind CSS
- **Backend:** FastAPI, Python 3.11+
- **AI:** Ollama (local LLM + embeddings)
- **Database:** MongoDB
- **Voice:** Web Speech API (browser STT/TTS)

## Prerequisites

- Node.js 20+
- Python 3.9+
- MongoDB — via [Docker](docker-compose.yml) **or** [local install](docs/WINDOWS_SETUP.md#step-1--install-mongodb-locally)
- [Ollama](https://ollama.com/) (optional but recommended for AI responses)

## Documentation

- [Windows Setup Guide](docs/WINDOWS_SETUP.md) — full end-to-end setup on a new Windows machine (zip transfer, local MongoDB, all commands)
- [Technical Guide](docs/TECHNICAL_GUIDE.md) — architecture, data flow, API reference, and Q&A

## Quick Start

### 1. Start MongoDB

**Option A — Docker:**

```bash
docker compose up -d mongodb
```

**Option B — Local install (Windows):** see [Windows Setup Guide](docs/WINDOWS_SETUP.md#step-1--install-mongodb-locally)

### 2. Pull Ollama models

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

### 3. Configure environment

```bash
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local
```

### 4. Install backend dependencies and seed knowledge

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed_knowledge.py
```

### 5. Run backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### 6. Run frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Features

### MVP (Phase 1)
- AI chat with Ollama + RAG over curated first-aid knowledge
- Severity detection (low / medium / critical)
- Step-by-step guidance with do's and don'ts
- Curated images and YouTube video embeds
- Voice input (speech-to-text) and voice output (text-to-speech)
- Critical emergency banner with call-to-action
- Medical disclaimer on first visit

### Phase 2 (included)
- Chat history persisted in MongoDB via session ID
- Dark/light mode toggle
- Multilingual UI (English / Spanish) with language-aware voice
- SOS button (direct dial to emergency number)
- Nearby hospital lookup via browser geolocation + OpenStreetMap

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check and Ollama status |
| POST | `/api/chat` | Send message and receive structured first-aid response |
| POST | `/api/sessions/{id}/summary` | Generate session summary |

## Project Structure

```
FirstAid/
├── frontend/          # Next.js chat UI
├── backend/           # FastAPI + Ollama + RAG
├── knowledge/         # Curated first-aid markdown docs
├── data/              # Media catalog (images + YouTube IDs)
└── docker-compose.yml # MongoDB
```

## Safety Notice

This application provides general first-aid guidance only. It is **not** a substitute for professional medical advice. In any medical emergency, call your local emergency number immediately.

## Testing Scenarios

Try these example prompts:

1. **Low:** "Minor cut on my finger"
2. **Medium:** "Second degree burn on my arm"
3. **Critical:** "My friend is unconscious and not responding"
4. **Refusal:** "Can you prescribe antibiotics for my infection?"

## Troubleshooting

- **Ollama not available:** The app still works using rule-based fallbacks and local knowledge files. For full AI responses, ensure `ollama serve` is running and models are pulled.
- **MongoDB not available:** RAG falls back to local markdown knowledge files; chat history saving is skipped gracefully.
- **Empty RAG results:** Run `python scripts/seed_knowledge.py` after MongoDB is up.
- **Voice not working:** Use Chrome or Edge; Safari has limited SpeechRecognition support.
- **YouTube embed blocked:** Use the fallback link below each video.
