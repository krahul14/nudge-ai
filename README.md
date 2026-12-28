# Nudge AI — Proactive Personal AI Assistant

**Nudge AI** is a full-stack, action-oriented personal AI assistant built with **FastAPI**, **MongoDB**, **Redis + Celery**, and **React + TypeScript + Tailwind CSS**. Unlike a standard Q&A chatbot, Nudge AI understands user intent, executes real actions (tasks, reminders, calendar events, daily planning), remembers preferences, and maintains multi-session conversation history.

---

## Key Features

- **Conversational Action-Oriented Chat**: Natural-language interface with animated thinking indicator, clean formatted responses, and Web Speech API voice input.
- **Multi-Session Chat History**: Start a `+ New Chat` anytime; previous conversations are automatically summarized and saved under **Recent Chats** so you can resume any thread.
- **Multi-Agent Orchestration**: Intent Classifier routes messages to specialized agents:
  - `TaskAgent` — Create, list, and complete tasks with priorities and due dates.
  - `ReminderAgent` — Schedule reminders with background Celery + Redis workers.
  - `CalendarAgent` — Schedule and view calendar events.
  - `MemoryAgent` — Store long-term user preferences (e.g., *"I prefer morning workouts"*).
  - `SearchAgent` — Save and semantically search personal knowledge (RAG).
  - `PlannerAgent` — Generate personalized daily schedules from tasks, events, and preferences.
- **Task, Reminder & Calendar Management**: Dedicated sidebar tabs for managing tasks, reminders, and calendar events directly.
- **Dark / Light Mode**: Glassmorphic dark theme and clean light theme with `localStorage` persistence, responsive across desktop and mobile.
- **JWT Authentication**: Multi-user registration and login with `bcrypt` password hashing and JWT bearer tokens.

---

## System Architecture

```text
React + TypeScript + Tailwind CSS (Nginx)
                 │
                 ▼  (/api/*)
          FastAPI Backend
                 │
    ┌────────────┼────────────┐
    ▼            ▼            ▼
 MongoDB     Redis +       LLM API
(Motor)    Celery Beat   (Gemini / OpenAI
           & Worker       + Local Fallback)
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons |
| **Backend** | FastAPI, Motor (async MongoDB), Pydantic v2, Python-Jose (JWT), Passlib |
| **Database** | MongoDB 7.0 |
| **Async Jobs** | Celery 5.4, Redis 7.2 |
| **AI / LLM** | Google Gemini API / OpenAI API (with built-in local fallback) |
| **DevOps** | Docker, Docker Compose, Nginx |

---

## Quick Start (Docker)

1. **Clone the repository**
   ```bash
   git clone https://github.com/krahul14/nudge-ai.git
   cd nudge-ai
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```
   *(Optional)* Add your `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` for general conversational AI. Action commands work out-of-the-box even without an API key.

3. **Build and start all services**
   ```bash
   docker-compose up --build -d
   ```

4. **Access the app**
   - **Frontend UI**: http://localhost:3000
   - **Backend API Docs (Swagger)**: http://localhost:8000/docs
   - **Health Check**: http://localhost:8000/health

---

## Local Development

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Run Backend Tests
```bash
cd backend
pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Example Prompts to Try

- `"Add a task to complete FastAPI course tomorrow"`
- `"Remind me tomorrow at 8 AM to call Rahul"`
- `"Schedule a meeting with John at 3 PM"`
- `"I prefer morning workouts"`
- `"Plan my day"`
