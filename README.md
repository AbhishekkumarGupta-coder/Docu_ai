# DocuAI — AI-Powered Document & Multimedia Q&A Platform

![Tests](https://img.shields.io/badge/tests-143%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-98.64%25-brightgreen)
![Python](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![React](https://img.shields.io/badge/React-18-61dafb)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ed)
![License](https://img.shields.io/badge/license-MIT-blue)

A full-stack web application that allows users to upload PDF documents, audio, and video files, then interact with an AI-powered chatbot to ask questions, get summaries, and navigate content via timestamps.

---

## 🎥 Demo Video

> 📺 [Watch Walkthrough on YouTube](https://youtube.com/your-link-here)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 **PDF Upload & Q&A** | Upload PDFs, extract text, ask questions with source citations |
| 🎥 **Video/Audio Upload** | Transcribe media using Gemini multimodal API |
| 🤖 **AI Chatbot (RAG)** | Retrieval-Augmented Generation with FAISS vector search |
| ⏱️ **Timestamps** | Auto-extract topic timestamps from audio/video |
| ▶️ **Play Button** | Jump to exact timestamp in media player |
| 📝 **Summarization** | Auto-generate summaries for all uploaded content |
| 🔄 **SSE Streaming** | Real-time streaming chat responses |
| 🔐 **JWT Auth** | Secure registration, login, and token refresh |
| 🔍 **Vector Search** | FAISS semantic search with cosine similarity |
| ⚡ **Redis Cache** | Response caching and rate limiting |

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11, FastAPI 0.115 |
| **AI** | Google Gemini 2.5 Flash (chat, transcription, embeddings) |
| **Vector Search** | FAISS (IndexFlatIP with cosine similarity) |
| **Database** | MongoDB 7 (Motor async driver) |
| **Cache** | Redis 7 |
| **Frontend** | React 18, Vite, Zustand, Axios |
| **Auth** | JWT (access + refresh tokens), bcrypt |
| **Deployment** | Docker Compose (4 containers) |
| **CI/CD** | GitHub Actions |

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed and running
- Gemini API key (free at https://ai.google.dev)

### 1. Clone the repository
```bash
git clone https://github.com/AbhishekkumarGupta-coder/Docu_ai.git
cd Docu_ai
```

### 2. Configure environment
```bash
cp .env.example .env
```

Edit `.env` and set:
```env
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=your_random_secret_key_here
```

Generate a secret key:
```bash
# Linux/Mac
openssl rand -hex 32

# Windows PowerShell
-join ((65..90)+(97..122)+(48..57) | Get-Random -Count 32 | % {[char]$_})
```

### 3. Run with Docker
```bash
docker compose up --build
```

### 4. Access the app
| URL | Description |
|-----|-------------|
| http://localhost:3000 | React Frontend |
| http://localhost:8000/docs | API Documentation (Swagger) |
| http://localhost:8000/health | Health Check |

---

## 📁 Project Structure

```
docuai/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI route handlers
│   │   │   ├── auth.py       # Register, login, refresh
│   │   │   ├── documents.py  # PDF upload & management
│   │   │   ├── media.py      # Audio/video upload & streaming
│   │   │   └── chat.py       # Q&A, summarization, SSE stream
│   │   ├── core/             # Config, DB, Redis, Auth, Dependencies
│   │   │   ├── config.py     # Pydantic settings
│   │   │   ├── database.py   # MongoDB Motor client
│   │   │   ├── redis.py      # Redis client
│   │   │   ├── security.py   # JWT + bcrypt
│   │   │   └── dependencies.py # FastAPI Depends
│   │   ├── models/           # Pydantic schemas
│   │   │   ├── user.py
│   │   │   ├── document.py
│   │   │   └── chat.py
│   │   ├── services/         # Business logic
│   │   │   ├── gemini_client.py      # Gemini API (chat/embed/transcribe)
│   │   │   ├── embedding_service.py  # FAISS vector index
│   │   │   ├── qa_service.py         # RAG pipeline
│   │   │   ├── pdf_service.py        # PDF text extraction
│   │   │   ├── chunking_service.py   # Text splitting
│   │   │   ├── transcription_service.py # Audio/video transcription
│   │   │   ├── summarization_service.py # AI summarization
│   │   │   ├── timestamp_service.py  # Topic timestamp extraction
│   │   │   └── cache_service.py      # Redis cache helpers
│   │   └── utils/
│   │       ├── file_utils.py
│   │       └── text_utils.py
│   ├── tests/                # 143 tests, 98.64% coverage
│   │   ├── conftest.py       # Fixtures (FakeDB, FakeRedis, mock client)
│   │   ├── test_api.py       # API endpoint tests
│   │   ├── test_services.py  # Service unit tests
│   │   ├── test_core.py      # Core module tests
│   │   └── test_utils.py     # Utility tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React UI components
│   │   ├── services/         # Axios API layer
│   │   ├── stores/           # Zustand state management
│   │   └── App.jsx
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .github/workflows/ci.yml  # GitHub Actions CI/CD
└── .env.example
```

---

## 📡 API Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login, get JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Get current user |
| POST | `/api/v1/documents/upload` | Upload PDF |
| GET | `/api/v1/documents/` | List user's documents |
| GET | `/api/v1/documents/{id}` | Get document details |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/media/upload` | Upload audio/video |
| GET | `/api/v1/media/` | List user's media |
| GET | `/api/v1/media/{id}` | Get media + transcript + topics |
| GET | `/api/v1/media/{id}/stream` | Stream media file |
| DELETE | `/api/v1/media/{id}` | Delete media |
| POST | `/api/v1/chat/ask` | Ask question (non-streaming) |
| POST | `/api/v1/chat/ask/stream` | Ask question (SSE streaming) |
| GET | `/api/v1/chat/sessions` | List chat sessions |
| DELETE | `/api/v1/chat/sessions/{id}` | Delete session |
| POST | `/api/v1/chat/summarize` | Summarize content |

Full interactive docs at: **http://localhost:8000/docs**

---

## 🧪 Testing

### Run tests inside Docker (recommended)

```bash
# Install test dependencies
docker compose exec backend pip install pytest pytest-asyncio pytest-cov httpx fakeredis mongomock-motor pytest-mock factory-boy Faker reportlab

# Run all tests
docker compose exec backend pytest --override-ini="addopts=" -v

# Run with coverage report
docker compose exec backend pytest --override-ini="addopts=" --cov=app --cov-report=term-missing
```

### Run tests locally

```bash
cd backend
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Windows
set GEMINI_API_KEY=test
set SECRET_KEY=test-secret-key
pytest --override-ini="addopts=" -v

# Linux/Mac
GEMINI_API_KEY=test SECRET_KEY=test-secret-key pytest --override-ini="addopts=" -v
```

### Test Results

```
tests/test_api.py::TestHealthCheck::test_health_returns_ok PASSED
tests/test_api.py::TestAuthAPI::test_register_success PASSED
tests/test_api.py::TestAuthAPI::test_register_duplicate_email PASSED
tests/test_api.py::TestAuthAPI::test_login_success PASSED
tests/test_api.py::TestAuthAPI::test_login_wrong_password PASSED
tests/test_api.py::TestAuthAPI::test_refresh_token_success PASSED
tests/test_api.py::TestAuthAPI::test_get_me PASSED
tests/test_api.py::TestDocumentsAPI::test_upload_pdf_success PASSED
tests/test_api.py::TestDocumentsAPI::test_list_with_documents PASSED
tests/test_api.py::TestDocumentsAPI::test_delete_document PASSED
tests/test_api.py::TestMediaAPI::test_upload_audio_success PASSED
tests/test_api.py::TestMediaAPI::test_stream_media PASSED
tests/test_api.py::TestChatAPI::test_ask_question_creates_session PASSED
tests/test_api.py::TestChatAPI::test_ask_continues_existing_session PASSED
tests/test_services.py::TestGeminiClient::test_chat_completion_non_stream PASSED
tests/test_services.py::TestGeminiClient::test_get_embeddings PASSED
tests/test_services.py::TestGeminiClient::test_transcribe_with_gemini_valid_json PASSED
tests/test_services.py::TestEmbeddingService::test_add_and_search PASSED
tests/test_services.py::TestQAService::test_answer_with_context PASSED
tests/test_services.py::TestTimestampService::test_keyword_match_returns_immediately PASSED
... (143 total tests)

========================= 143 passed in 20.11s =========================

---------- coverage ----------
Name                                    Stmts   Miss  Cover
-----------------------------------------------------------
app/api/auth.py                            45      0   100%
app/api/chat.py                            94      3    97%
app/api/documents.py                       50      1    98%
app/api/media.py                           64      2    97%
app/core/config.py                         28      0   100%
app/core/database.py                       18      0   100%
app/core/dependencies.py                   19      0   100%
app/core/security.py                       24      0   100%
app/services/gemini_client.py             145      0   100%
app/services/embedding_service.py          68      0   100%
app/services/qa_service.py                 27      0   100%
app/services/pdf_service.py                13      0   100%
app/services/chunking_service.py           35      0   100%
app/services/summarization_service.py      16      0   100%
app/services/timestamp_service.py          24      0   100%
app/services/transcription_service.py      11      0   100%
app/utils/file_utils.py                    28      0   100%
app/utils/text_utils.py                    22      0   100%
-----------------------------------------------------------
TOTAL                                     810     11    99%

Required test coverage of 95% reached. Total coverage: 98.64% ✅
```

---

## 🐳 Docker Services

```bash
# Start all services
docker compose up -d

# Check status
docker compose ps

# View logs
docker compose logs backend -f

# Stop all services
docker compose down
```

| Container | Image | Port | Description |
|-----------|-------|------|-------------|
| docuai-backend | Python 3.11 FastAPI | 8000 | REST API server |
| docuai-frontend | Nginx + React | 3000 | Web interface |
| docuai-mongo | MongoDB 7 | 27017 | Document database |
| docuai-redis | Redis 7 Alpine | 6379 | Cache & sessions |

---

## 🔄 CI/CD Pipeline

GitHub Actions runs on every push to `main`:

1. ✅ **Lint** — Ruff code style check
2. ✅ **Test** — 143 pytest tests with 98.64% coverage
3. ✅ **Build** — Docker image build verification
4. ✅ **Coverage** — Fails if coverage drops below 95%

---

## 🌟 Bonus Features Implemented

| Bonus | Implementation |
|-------|----------------|
| ✅ Vector search (FAISS) | `embedding_service.py` — FAISS IndexFlatIP |
| ✅ Real-time streaming | SSE via `sse-starlette` |
| ✅ Multi-user JWT auth | Access + refresh tokens, bcrypt passwords |
| ✅ Rate limiting | `slowapi` middleware |
| ✅ Redis caching | `cache_service.py` |

---

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key (required) | - |
| `SECRET_KEY` | JWT signing secret (required) | - |
| `GEMINI_CHAT_MODEL` | Gemini model for chat | `gemini-2.5-flash` |
| `MONGODB_URL` | MongoDB connection URL | `mongodb://mongo:27017` |
| `REDIS_URL` | Redis connection URL | `redis://redis:6379` |
| `MAX_FILE_SIZE_MB` | Max upload size | `100` |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Abhishek Kumar Gupta**
- GitHub: [@AbhishekkumarGupta-coder](https://github.com/AbhishekkumarGupta-coder)
