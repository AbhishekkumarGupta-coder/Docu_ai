# DocuAI — AI-Powered Document & Multimedia Q&A Platform

A full-stack web application that lets users upload PDFs, audio, and video files, then interact with an AI chatbot for Q&A, summarization, and timestamp-based navigation.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11, FastAPI, Motor (async MongoDB), Redis |
| **AI** | Google Gemini (via OpenAI-compatible SDK) for chat, embeddings, transcription |
| **Vector Search** | FAISS (in-memory, per-user indexes) |
| **Frontend** | React 18, Vite, Zustand, Axios |
| **Database** | MongoDB 7 |
| **Cache** | Redis 7 |
| **Deployment** | Docker Compose, GitHub Actions CI/CD |

## Features

- **PDF Upload & Processing** — Extract text, chunk, embed, and summarize
- **Audio/Video Upload** — Transcribe via Gemini multimodal, extract timestamps
- **RAG-Powered Chat** — Ask questions across all uploaded content with source citations
- **Timestamp Navigation** — Click timestamp badges to jump to relevant media sections
- **SSE Streaming** — Real-time streaming chat responses
- **JWT Auth** — Secure registration, login, and token refresh
- **Premium Dark UI** — Glassmorphism, gradient accents, micro-animations

## Quick Start

### 1. Clone & Configure

```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY and a strong SECRET_KEY
```

### 2. Docker Compose (Recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### 3. Local Development

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
pytest --cov=app --cov-fail-under=95
```

## Project Structure

```
docuai/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route handlers
│   │   ├── core/         # Config, DB, Redis, Auth, Dependencies
│   │   ├── models/       # Pydantic schemas
│   │   ├── services/     # Business logic (Gemini, PDF, RAG, etc.)
│   │   ├── utils/        # File & text utilities
│   │   └── main.py       # App factory
│   ├── tests/            # Pytest test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React UI components
│   │   ├── services/     # Axios API layer
│   │   ├── stores/       # Zustand state management
│   │   └── App.jsx       # Root component
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .github/workflows/ci.yml
└── .env.example
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/refresh` | Refresh token |
| GET | `/api/v1/auth/me` | Get current user |
| POST | `/api/v1/documents/upload` | Upload PDF |
| GET | `/api/v1/documents/` | List documents |
| GET | `/api/v1/documents/{id}` | Get document details |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/media/upload` | Upload audio/video |
| GET | `/api/v1/media/` | List media |
| GET | `/api/v1/media/{id}` | Get media details |
| GET | `/api/v1/media/{id}/stream` | Stream media file |
| DELETE | `/api/v1/media/{id}` | Delete media |
| POST | `/api/v1/chat/ask` | Ask question (non-streaming) |
| POST | `/api/v1/chat/ask/stream` | Ask question (SSE streaming) |
| GET | `/api/v1/chat/sessions` | List chat sessions |
| DELETE | `/api/v1/chat/sessions/{id}` | Delete session |
| POST | `/api/v1/chat/summarize` | Summarize content |

## License

MIT
