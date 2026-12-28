const API_BASE = "/api";

function getToken(): string | null {
  return localStorage.getItem("nudge_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (!(options.body instanceof FormData) && !(options.body instanceof URLSearchParams)) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface User {
  id: string;
  name: string;
  email: string;
}

export interface ChatResponse {
  reply: string;
  intent: string;
  agent: string;
  session_id: string;
  actions: Array<{ agent: string; intent: string; data?: Record<string, unknown> }>;
  timestamp: string;
}

export interface ChatSession {
  session_id: string;
  title: string;
  updated_at: string;
}

export interface TaskItem {
  id: string;
  title: string;
  description: string;
  priority: "low" | "medium" | "high";
  status: "todo" | "in_progress" | "completed";
  due_date?: string;
}

export interface ReminderItem {
  id: string;
  message: string;
  scheduled_time: string;
  completed: boolean;
}

export interface CalendarEvent {
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  location: string;
}

export interface MemoryItem {
  id: string;
  information: string;
  category: string;
}

export interface KnowledgeItem {
  id: string;
  title: string;
  content: string;
  tags: string[];
}

export const api = {
  register: (name: string, email: string, password: string) =>
    request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    }),
  login: (email: string, password: string) => {
    const body = new URLSearchParams();
    body.append("username", email);
    body.append("password", password);
    return request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body,
    });
  },
  me: () => request<User>("/auth/me"),
  guest: () => request<{ access_token: string; user: User }>("/auth/guest", { method: "POST" }),
  chat: (message: string, session_id?: string | null) =>
    request<ChatResponse>("/chat", { method: "POST", body: JSON.stringify({ message, session_id }) }),
  chatSessions: () => request<ChatSession[]>("/chat/sessions"),
  chatHistory: (session_id?: string | null) =>
    request<Array<{ id: string; role: string; message: string; agent?: string; timestamp: string }>>(
      session_id ? `/chat/history?session_id=${encodeURIComponent(session_id)}` : "/chat/history"
    ),
  getTasks: () => request<TaskItem[]>("/tasks"),
  createTask: (title: string, priority = "medium") =>
    request<TaskItem>("/tasks", { method: "POST", body: JSON.stringify({ title, priority }) }),
  updateTask: (id: string, updates: Partial<TaskItem>) =>
    request<TaskItem>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(updates) }),
  deleteTask: (id: string) => request<void>(`/tasks/${id}`, { method: "DELETE" }),
  getReminders: () => request<ReminderItem[]>("/reminders"),
  deleteReminder: (id: string) => request<void>(`/reminders/${id}`, { method: "DELETE" }),
  getEvents: () => request<CalendarEvent[]>("/calendar"),
  deleteEvent: (id: string) => request<void>(`/calendar/${id}`, { method: "DELETE" }),
  getMemories: () => request<MemoryItem[]>("/memories"),
  deleteMemory: (id: string) => request<void>(`/memories/${id}`, { method: "DELETE" }),
  getKnowledge: () => request<KnowledgeItem[]>("/knowledge"),
  createKnowledge: (title: string, content: string) =>
    request<KnowledgeItem>("/knowledge", { method: "POST", body: JSON.stringify({ title, content }) }),
  searchKnowledge: (q: string) => request<KnowledgeItem[]>(`/knowledge/search?q=${encodeURIComponent(q)}`),
  deleteKnowledge: (id: string) => request<void>(`/knowledge/${id}`, { method: "DELETE" }),
};
