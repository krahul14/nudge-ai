# NexusAI — Action-Oriented AI Personal Assistant

A production-ready, full-stack **AI Personal Assistant** built with **FastAPI**, **MongoDB**, **Redis + Celery**, and **React + TypeScript + Tailwind CSS**.

## Features
- **Conversational Action-Oriented Chat**: Understands intent and executes real actions (tasks, reminders, calendar events, memory, knowledge search, daily planning).
- **Multi-Agent Architecture**: Intent Classifier routes requests to specialized agents (`TaskAgent`, `ReminderAgent`, `CalendarAgent`, `MemoryAgent`, `SearchAgent`, `PlannerAgent`).
- **Task Management**: Create, update, complete, delete tasks with priorities and deadlines.
- **Reminder System**: Schedule reminders with Celery + Redis background workers.
- **Calendar Integration**: Manage events and check availability (MongoDB-backed + Google Calendar API ready).
- **AI Memory System**: Short-term conversation history + long-term user preferences.
- **Personal Knowledge Search (RAG)**: Save notes, links, and ideas; search them semantically.
- **Daily Planner**: Generates an optimized daily schedule from tasks, calendar events, and user preferences.
- **Voice Input**: Built-in Web Speech API support in the chat interface.

## Quick Start (Docker)

```bash
cp .env.example .env
docker-compose up --build
```

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8000/docs

## Local Development

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
