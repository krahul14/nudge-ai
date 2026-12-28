from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


# --- Auth & User ---
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Tasks ---
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[datetime] = None


class TaskOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: str = ""
    priority: TaskPriority
    status: TaskStatus
    due_date: Optional[datetime] = None
    created_at: datetime


# --- Reminders ---
class ReminderCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=300)
    scheduled_time: datetime
    channel: str = "push"


class ReminderUpdate(BaseModel):
    message: Optional[str] = None
    scheduled_time: Optional[datetime] = None
    completed: Optional[bool] = None


class ReminderOut(BaseModel):
    id: str
    user_id: str
    message: str
    scheduled_time: datetime
    completed: bool
    notified: bool = False
    channel: str = "push"
    created_at: datetime


# --- Calendar Events ---
class CalendarEventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = ""
    start_time: datetime
    end_time: datetime
    location: Optional[str] = ""


class CalendarEventOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: str = ""
    start_time: datetime
    end_time: datetime
    location: str = ""
    created_at: datetime


# --- Memories ---
class MemoryCreate(BaseModel):
    information: str = Field(..., min_length=1, max_length=500)
    category: str = "preference"


class MemoryOut(BaseModel):
    id: str
    user_id: str
    information: str
    category: str
    created_at: datetime


# --- Personal Knowledge (RAG) ---
class KnowledgeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)
    source_url: Optional[str] = None


class KnowledgeOut(BaseModel):
    id: str
    user_id: str
    title: str
    content: str
    tags: List[str] = Field(default_factory=list)
    source_url: Optional[str] = None
    created_at: datetime


# --- Chat & Agents ---
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None


class AgentAction(BaseModel):
    agent: str
    intent: str
    data: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    reply: str
    intent: str
    agent: str
    session_id: str
    actions: List[AgentAction] = Field(default_factory=list)
    timestamp: datetime


class ConversationMessageOut(BaseModel):
    id: str
    user_id: str
    role: str
    message: str
    intent: Optional[str] = None
    agent: Optional[str] = None
    timestamp: datetime
