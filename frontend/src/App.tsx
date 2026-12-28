import React, { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  Bot,
  Brain,
  Calendar,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  ExternalLink,
  LogOut,
  Menu,
  MessageSquare,
  Mic,
  Moon,
  Plus,
  Search,
  Sparkles,
  Sun,
  Trash2,
  X,
} from "lucide-react";
import {
  api,
  CalendarEvent,
  ChatSession,
  KnowledgeItem,
  MemoryItem,
  ReminderItem,
  TaskItem,
  User,
} from "./api/client";

type Tab = "chat" | "tasks" | "reminders" | "calendar";

interface ChatMsg {
  role: "user" | "assistant";
  message: string;
  agent?: string;
}

function renderInline(text: string): React.ReactNode[] {
  const cleaned = text.replace(/\$\s*([^$]+?)\s*\$/g, "$1").replace(/\\text\{([^}]+)\}/g, "$1").replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, "$1 / $2");
  const parts = cleaned.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={i} className="px-1.5 py-0.5 rounded bg-black/20 text-xs font-mono">{part.slice(1, -1)}</code>;
    }
    if (part.startsWith("*") && part.endsWith("*")) {
      return <em key={i} className="italic">{part.slice(1, -1)}</em>;
    }
    return <span key={i}>{part}</span>;
  });
}

function FormattedMessage({ text }: { text: string }) {
  const lines = text.split("\n");
  return (
    <div className="space-y-1.5 leading-relaxed">
      {lines.map((line, idx) => {
        const trimmed = line.trim();
        if (trimmed.startsWith("* ") || trimmed.startsWith("- ")) {
          return (
            <div key={idx} className="flex items-start gap-2 pl-1">
              <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-indigo-400 shrink-0" />
              <span>{renderInline(trimmed.slice(2))}</span>
            </div>
          );
        }
        if (!trimmed) return <div key={idx} className="h-1" />;
        return <p key={idx}>{renderInline(line)}</p>;
      })}
    </div>
  );
}

export default function App() {
  const [theme, setTheme] = useState<"dark" | "light">(
    () => (localStorage.getItem("nudge_theme") as "dark" | "light") || "dark"
  );
  const [user, setUser] = useState<User | null>(null);
  const [showSplash, setShowSplash] = useState(true);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");

  const [tab, setTab] = useState<Tab>("chat");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [seenReminderCount, setSeenReminderCount] = useState<number>(
    () => Number(localStorage.getItem("nudge_seen_reminders") || 0)
  );
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [knowledge, setKnowledge] = useState<KnowledgeItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [calDate, setCalDate] = useState(() => new Date());

  const chatEndRef = useRef<HTMLDivElement>(null);
  const isDark = theme === "dark";

  useEffect(() => {
    localStorage.setItem("nudge_theme", theme);
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  useEffect(() => {
    const timer = setTimeout(() => setShowSplash(false), 1400);
    const token = localStorage.getItem("nudge_token");
    if (token) {
      api
        .me()
        .then((u) => {
          setUser(u);
          loadAll();
        })
        .catch(() => {
          localStorage.removeItem("nudge_token");
          api.guest().then((res) => {
            localStorage.setItem("nudge_token", res.access_token);
            setUser(res.user);
            loadAll();
          });
        });
    } else {
      api.guest().then((res) => {
        localStorage.setItem("nudge_token", res.access_token);
        setUser(res.user);
        loadAll();
      });
    }
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function loadAll(sessionId: string | null = activeSessionId) {
    try {
      const [sess, t, r, e, m, k] = await Promise.all([
        api.chatSessions(),
        api.getTasks(),
        api.getReminders(),
        api.getEvents(),
        api.getMemories(),
        api.getKnowledge(),
      ]);
      setSessions(sess);
      if (sessionId) {
        const hist = await api.chatHistory(sessionId);
        setMessages(
          hist.map((h) => ({
            role: h.role as "user" | "assistant",
            message: h.message,
            agent: h.agent,
          }))
        );
      }
      setTasks(t);
      setReminders(r);
      setEvents(e);
      setMemories(m);
      setKnowledge(k);
    } catch {
      // ignore
    }
  }

  async function selectSession(sessionId: string) {
    setActiveSessionId(sessionId);
    setTab("chat");
    setMobileMenuOpen(false);
    const hist = await api.chatHistory(sessionId);
    setMessages(
      hist.map((h) => ({
        role: h.role as "user" | "assistant",
        message: h.message,
        agent: h.agent,
      }))
    );
  }

  function startNewChat() {
    setActiveSessionId(null);
    setMessages([]);
    setTab("chat");
    setMobileMenuOpen(false);
  }

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setAuthError("");
    try {
      const res =
        authMode === "login"
          ? await api.login(email, password)
          : await api.register(name, email, password);
      localStorage.setItem("nudge_token", res.access_token);
      setUser(res.user);
      setShowAuthModal(false);
      setShowSplash(true);
      setTimeout(() => setShowSplash(false), 1000);
      loadAll();
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed");
    }
  }

  async function handleLogout() {
    setShowSplash(true);
    setTimeout(() => setShowSplash(false), 1000);
    localStorage.removeItem("nudge_token");
    setMessages([]);
    setSessions([]);
    setTasks([]);
    setReminders([]);
    setEvents([]);
    setMemories([]);
    setActiveSessionId(null);
    try {
      const res = await api.guest();
      localStorage.setItem("nudge_token", res.access_token);
      setUser(res.user);
      loadAll(null);
    } catch {
      setUser(null);
      setShowAuthModal(true);
    }
  }

  async function sendMessage(text?: string) {
    const msg = (text ?? input).trim();
    if (!msg || sending) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", message: msg }]);
    setSending(true);
    try {
      const res = await api.chat(msg, activeSessionId);
      setActiveSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", message: res.reply, agent: res.agent },
      ]);
      loadAll(res.session_id);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", message: "Sorry, something went wrong." },
      ]);
    } finally {
      setSending(false);
    }
  }

  function startVoiceInput() {
    const SpeechRecognition =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Voice input is not supported in this browser.");
      return;
    }
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const recognition = new (SpeechRecognition as any)();
    recognition.lang = "en-US";
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput(transcript);
    };
    recognition.start();
  }

  if (showSplash || !user) {
    return (
      <div className={`min-h-screen flex flex-col items-center justify-center p-4 transition-colors ${isDark ? "bg-black text-white" : "bg-slate-50 text-slate-900"}`}>
        <div className="relative flex flex-col items-center">
          <div className="absolute -inset-6 rounded-full bg-indigo-500/20 blur-2xl animate-pulse" />
          <img
            src="/nudge-logo.svg"
            alt="Nudge AI"
            className="relative w-20 h-20 rounded-2xl shadow-2xl shadow-indigo-500/30 animate-bounce"
          />
          <h1 className="mt-5 text-2xl font-bold tracking-tight">Nudge AI</h1>
          <p className="mt-1 text-xs text-zinc-400">Your proactive assistant for tasks & reminders</p>
          <div className="mt-5 w-36 h-1 rounded-full bg-zinc-800 overflow-hidden">
            <div className="h-full w-1/2 bg-indigo-500 rounded-full animate-pulse" />
          </div>
        </div>
      </div>
    );
  }

  const hasUnreadReminders = reminders.length > seenReminderCount;

  const navItems: Array<{ id: Tab; label: string; icon: React.ReactNode; badge?: boolean }> = [
    { id: "chat", label: "AI Chat", icon: <MessageSquare className="w-4 h-4" /> },
    { id: "tasks", label: `Tasks (${tasks.length})`, icon: <CheckCircle2 className="w-4 h-4" /> },
    { id: "reminders", label: "Reminders", icon: <Clock className="w-4 h-4" />, badge: hasUnreadReminders },
    { id: "calendar", label: "Calendar", icon: <Calendar className="w-4 h-4" /> },
  ];

  return (
    <div className={`flex h-screen overflow-hidden transition-colors ${isDark ? "bg-black text-zinc-100" : "bg-slate-50 text-slate-900"}`}>
      {/* Mobile Sidebar Backdrop */}
      {mobileMenuOpen && (
        <div
          onClick={() => setMobileMenuOpen(false)}
          className="fixed inset-0 z-30 bg-black/70 backdrop-blur-sm md:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 border-r flex flex-col justify-between p-4 transition-transform duration-200 ease-out md:static md:translate-x-0 ${
          isDark
            ? "border-white/10 bg-zinc-950/90 backdrop-blur-xl"
            : "border-slate-200 bg-white/90 backdrop-blur-xl"
        } ${mobileMenuOpen ? "translate-x-0" : "-translate-x-full"}`}
      >
        <div>
          <div className="flex items-center justify-between px-2 mb-6">
            <div className="flex items-center gap-2.5">
              <img src="/nudge-logo.svg" alt="Nudge AI" className="w-8 h-8 rounded-xl shadow-md shadow-indigo-500/20" />
              <div>
                <span className="font-bold text-lg tracking-tight block leading-none">Nudge AI</span>
                <span className="text-[10px] text-slate-400">Tasks & Reminders</span>
              </div>
            </div>
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white md:hidden"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <button
            onClick={startNewChat}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 mb-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition"
          >
            <Plus className="w-4 h-4" /> New Chat
          </button>

          <nav className="space-y-1">
            {navItems.map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setTab(item.id);
                  setMobileMenuOpen(false);
                  if (item.id === "reminders") {
                    setSeenReminderCount(reminders.length);
                    localStorage.setItem("nudge_seen_reminders", String(reminders.length));
                  }
                }}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition ${
                  tab === item.id
                    ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
                }`}
              >
                <span className="flex items-center gap-3">
                  {item.icon}
                  {item.label}
                </span>
                {item.badge && <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />}
              </button>
            ))}
          </nav>

          {sessions.length > 0 && (
            <div className="mt-5">
              <p className="px-3 text-[10px] font-semibold uppercase tracking-wider text-zinc-500 mb-2">
                Recent Chats
              </p>
              <div className="space-y-1 max-h-48 overflow-y-auto pr-1">
                {sessions.map((s) => (
                  <button
                    key={s.session_id}
                    onClick={() => selectSession(s.session_id)}
                    className={`w-full text-left truncate px-3 py-2 rounded-lg text-xs transition ${
                      activeSessionId === s.session_id
                        ? "bg-white/10 text-white font-medium"
                        : "text-zinc-400 hover:bg-white/5 hover:text-zinc-200"
                    }`}
                  >
                    {s.title}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className={`border-t pt-4 space-y-3 px-2 ${isDark ? "border-slate-800" : "border-slate-200"}`}>
          <button
            onClick={() => setTheme(isDark ? "light" : "dark")}
            className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition ${
              isDark ? "bg-slate-800/80 text-slate-300 hover:bg-slate-800" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            <span>{isDark ? "Dark Mode" : "Light Mode"}</span>
            {isDark ? <Moon className="w-4 h-4 text-indigo-400" /> : <Sun className="w-4 h-4 text-amber-500" />}
          </button>
          <div className="flex items-center justify-between">
            <div className="truncate">
              <p className="text-sm font-medium truncate">
                {user.name === "Guest" ? "Guest User" : user.name}
              </p>
              <p className="text-xs text-slate-500 truncate">
                {user.name === "Guest" ? "Temporary session" : user.email}
              </p>
            </div>
            {user.name === "Guest" ? (
              <button
                onClick={() => setShowAuthModal(true)}
                className="px-2.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium transition"
              >
                Sign In
              </button>
            ) : (
              <button
                onClick={handleLogout}
                title="Sign out"
                className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800/40"
              >
                <LogOut className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Mobile Top Bar */}
        <div className={`flex items-center justify-between border-b px-4 py-3 md:hidden ${isDark ? "border-white/10 bg-zinc-950/80 backdrop-blur-xl" : "border-slate-200 bg-white/80 backdrop-blur-xl"}`}>
          <button
            onClick={() => setMobileMenuOpen(true)}
            className={`p-2 rounded-lg ${isDark ? "bg-white/5 text-zinc-200" : "bg-slate-100 text-slate-700"}`}
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="flex items-center gap-2">
            <img src="/nudge-logo.svg" alt="Nudge AI" className="w-6 h-6 rounded-lg" />
            <span className="font-bold text-sm">Nudge AI</span>
          </div>
          <div className="w-9" />
        </div>

        {tab === "chat" && (
          <div className="flex-1 flex flex-col h-full min-h-0">
            <div className="flex-1 overflow-y-auto px-4 md:px-6 py-6">
              <div className="max-w-3xl mx-auto space-y-5">
                {messages.length === 0 && (
                  <div className="h-[65vh] flex flex-col items-center justify-center text-center text-zinc-500">
                    <div className="p-3.5 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 mb-4">
                      <Bot className="w-8 h-8 text-indigo-400" />
                    </div>
                    <p className={`text-base font-semibold ${isDark ? "text-zinc-200" : "text-slate-800"}`}>
                      How can Nudge AI help you today?
                    </p>
                    <p className="text-xs mt-1.5 max-w-md text-zinc-400">
                      Nudging you with tasks, reminders, calendar events & daily plans.
                    </p>
                    <div className="flex flex-wrap justify-center gap-2 mt-5">
                      {["Plan my day", "Add a task to review DSA tomorrow"].map((prompt) => (
                        <button
                          key={prompt}
                          onClick={() => sendMessage(prompt)}
                          className={`text-xs px-3.5 py-2 rounded-full border transition ${
                            isDark
                              ? "bg-white/[0.04] border-white/10 hover:bg-white/10 text-zinc-300"
                              : "bg-white border-slate-200 hover:bg-slate-100 text-slate-700"
                          }`}
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
                {messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-[85%] md:max-w-xl rounded-2xl px-4 py-3 text-sm ${
                        m.role === "user"
                          ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/20"
                          : isDark
                          ? "bg-white/[0.04] backdrop-blur-md border border-white/10 text-zinc-200"
                          : "bg-white border border-slate-200 text-slate-800 shadow-sm"
                      }`}
                    >
                      {m.agent && m.role === "assistant" && (
                        <span className="inline-block text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-400 mb-1.5">
                          {m.agent}
                        </span>
                      )}
                      <FormattedMessage text={m.message} />
                    </div>
                  </div>
                ))}
                {sending && (
                  <div className="flex justify-start">
                    <div className={`rounded-2xl px-4 py-3 flex items-center gap-2.5 text-sm ${isDark ? "bg-white/[0.04] backdrop-blur-md border border-white/10 text-zinc-300" : "bg-white border border-slate-200 text-slate-700"}`}>
                      <div className="flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce [animation-delay:-0.3s]" />
                        <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce [animation-delay:-0.15s]" />
                        <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" />
                      </div>
                      <span className="text-xs text-zinc-400">Nudge AI is thinking...</span>
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>
            </div>

            <div className="p-3 md:p-4">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  sendMessage();
                }}
                className={`max-w-3xl mx-auto flex items-center gap-2 rounded-2xl border px-3 py-2 transition ${
                  isDark
                    ? "bg-white/[0.04] backdrop-blur-xl border-white/10 focus-within:border-indigo-500/60"
                    : "bg-white border-slate-200 shadow-sm focus-within:border-indigo-500"
                }`}
              >
                <button
                  type="button"
                  onClick={startVoiceInput}
                  title="Voice Input"
                  className={`p-2 rounded-xl transition ${isDark ? "text-zinc-400 hover:text-white hover:bg-white/10" : "text-slate-500 hover:text-slate-900 hover:bg-slate-100"}`}
                >
                  <Mic className="w-4 h-4" />
                </button>
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask Nudge AI anything..."
                  className={`flex-1 bg-transparent py-1.5 text-sm focus:outline-none ${isDark ? "text-white placeholder:text-zinc-500" : "text-slate-900 placeholder:text-slate-400"}`}
                />
                <button
                  type="submit"
                  disabled={sending || !input.trim()}
                  title="Send"
                  className="p-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white transition"
                >
                  <ArrowUp className="w-4 h-4" />
                </button>
              </form>
            </div>
          </div>
        )}

        {tab === "tasks" && (
          <div className="p-6 overflow-y-auto space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">Tasks</h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!newTaskTitle.trim()) return;
                  await api.createTask(newTaskTitle.trim());
                  setNewTaskTitle("");
                  loadAll();
                }}
                className="flex gap-2"
              >
                <input
                  value={newTaskTitle}
                  onChange={(e) => setNewTaskTitle(e.target.value)}
                  placeholder="New task..."
                  className="rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-sm"
                />
                <button className="px-3 py-2 rounded-xl bg-indigo-600 text-sm font-medium flex items-center gap-1">
                  <Plus className="w-4 h-4" /> Add
                </button>
              </form>
            </div>
            <div className="space-y-2">
              {tasks.map((t) => (
                <div
                  key={t.id}
                  className="flex items-center justify-between p-4 rounded-xl bg-slate-900 border border-slate-800"
                >
                  <div className="flex items-center gap-3">
                    <input
                      type="checkbox"
                      checked={t.status === "completed"}
                      onChange={async () => {
                        await api.updateTask(t.id, {
                          status: t.status === "completed" ? "todo" : "completed",
                        });
                        loadAll();
                      }}
                      className="w-4 h-4 accent-indigo-500"
                    />
                    <span className={t.status === "completed" ? "line-through text-slate-500" : ""}>
                      {t.title}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      {t.priority}
                    </span>
                  </div>
                  <button
                    onClick={async () => {
                      await api.deleteTask(t.id);
                      loadAll();
                    }}
                    className="text-slate-500 hover:text-rose-400"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "reminders" && (
          <div className="p-6 overflow-y-auto space-y-4">
            <h2 className="text-xl font-bold">Reminders</h2>
            {reminders.map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between p-4 rounded-xl bg-slate-900 border border-slate-800"
              >
                <div>
                  <p className="font-medium">{r.message}</p>
                  <p className="text-xs text-slate-400">
                    {new Date(r.scheduled_time).toLocaleString()}
                  </p>
                </div>
                <button
                  onClick={async () => {
                    await api.deleteReminder(r.id);
                    loadAll();
                  }}
                  className="text-slate-500 hover:text-rose-400"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        {tab === "calendar" && (() => {
          const year = calDate.getFullYear();
          const month = calDate.getMonth();
          const firstDay = new Date(year, month, 1).getDay();
          const daysInMonth = new Date(year, month + 1, 0).getDate();
          const monthName = calDate.toLocaleString("default", { month: "long", year: "numeric" });
          const todayStr = new Date().toDateString();

          const gcalLink = (title: string, startIso: string) => {
            const d = new Date(startIso);
            const fmt = (dt: Date) => dt.toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
            const end = new Date(d.getTime() + 60 * 60 * 1000);
            return `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(title)}&dates=${fmt(d)}/${fmt(end)}`;
          };

          return (
            <div className="p-4 md:p-6 overflow-y-auto space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold">{monthName}</h2>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setCalDate(new Date(year, month - 1, 1))}
                    className={`p-2 rounded-xl border ${isDark ? "border-white/10 hover:bg-white/5" : "border-slate-200 hover:bg-slate-100"}`}
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setCalDate(new Date())}
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border ${isDark ? "border-white/10 hover:bg-white/5" : "border-slate-200 hover:bg-slate-100"}`}
                  >
                    Today
                  </button>
                  <button
                    onClick={() => setCalDate(new Date(year, month + 1, 1))}
                    className={`p-2 rounded-xl border ${isDark ? "border-white/10 hover:bg-white/5" : "border-slate-200 hover:bg-slate-100"}`}
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-7 gap-1 text-center text-xs font-semibold text-zinc-400 pb-1">
                {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
                  <div key={d}>{d}</div>
                ))}
              </div>

              <div className="grid grid-cols-7 gap-1.5">
                {Array.from({ length: firstDay }).map((_, i) => (
                  <div key={`empty-${i}`} className="min-h-[88px] rounded-xl opacity-30" />
                ))}
                {Array.from({ length: daysInMonth }).map((_, idx) => {
                  const day = idx + 1;
                  const cellDate = new Date(year, month, day);
                  const isToday = cellDate.toDateString() === todayStr;
                  const dayEvents = events.filter(
                    (ev) => new Date(ev.start_time).toDateString() === cellDate.toDateString()
                  );
                  const dayTasks = tasks.filter(
                    (t) => t.due_date && new Date(t.due_date).toDateString() === cellDate.toDateString()
                  );

                  return (
                    <div
                      key={day}
                      className={`min-h-[88px] p-1.5 rounded-xl border flex flex-col gap-1 ${
                        isToday
                          ? "border-indigo-500/70 bg-indigo-500/10"
                          : isDark
                          ? "border-white/10 bg-white/[0.02]"
                          : "border-slate-200 bg-white"
                      }`}
                    >
                      <span className={`text-xs font-semibold px-1 ${isToday ? "text-indigo-400" : "text-zinc-400"}`}>
                        {day}
                      </span>
                      {dayEvents.map((ev) => (
                        <a
                          key={ev.id}
                          href={gcalLink(ev.title, ev.start_time)}
                          target="_blank"
                          rel="noreferrer"
                          title="Add to Google Calendar"
                          className="text-[10px] px-1.5 py-0.5 rounded bg-indigo-600/30 text-indigo-200 truncate flex items-center justify-between gap-1 hover:bg-indigo-600/50"
                        >
                          <span className="truncate">{ev.title}</span>
                          <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                        </a>
                      ))}
                      {dayTasks.map((t) => (
                        <a
                          key={t.id}
                          href={gcalLink(t.title, t.due_date!)}
                          target="_blank"
                          rel="noreferrer"
                          title="Task due — click to add to Google Calendar"
                          className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-600/25 text-emerald-300 truncate flex items-center justify-between gap-1 hover:bg-emerald-600/40"
                        >
                          <span className="truncate">✓ {t.title}</span>
                          <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                        </a>
                      ))}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })()}

      </main>

      {showAuthModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className={`w-full max-w-md rounded-2xl border p-8 shadow-2xl relative ${isDark ? "border-white/10 bg-zinc-950 text-white" : "border-slate-200 bg-white text-slate-900"}`}>
            <button
              onClick={() => setShowAuthModal(false)}
              className="absolute top-4 right-4 p-1.5 rounded-lg text-zinc-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3 mb-6">
              <img src="/nudge-logo.svg" alt="Nudge AI" className="w-10 h-10 rounded-xl" />
              <div>
                <h1 className="text-xl font-bold">Nudge AI</h1>
                <p className="text-xs text-zinc-400">Sign in to save your chats across devices</p>
              </div>
            </div>
            <form onSubmit={handleAuth} className="space-y-4">
              {authMode === "register" && (
                <input
                  type="text"
                  placeholder="Full Name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  className={`w-full rounded-xl border px-4 py-2.5 text-sm focus:outline-none focus:border-indigo-500 ${isDark ? "bg-white/[0.04] border-white/10 text-white" : "bg-slate-50 border-slate-200 text-slate-900"}`}
                />
              )}
              <input
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className={`w-full rounded-xl border px-4 py-2.5 text-sm focus:outline-none focus:border-indigo-500 ${isDark ? "bg-white/[0.04] border-white/10 text-white" : "bg-slate-50 border-slate-200 text-slate-900"}`}
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className={`w-full rounded-xl border px-4 py-2.5 text-sm focus:outline-none focus:border-indigo-500 ${isDark ? "bg-white/[0.04] border-white/10 text-white" : "bg-slate-50 border-slate-200 text-slate-900"}`}
              />
              {authError && <p className="text-xs text-rose-400">{authError}</p>}
              <button
                type="submit"
                className="w-full rounded-xl bg-indigo-600 hover:bg-indigo-500 py-2.5 text-sm font-semibold text-white transition"
              >
                {authMode === "login" ? "Sign In" : "Create Account"}
              </button>
            </form>
            <p className="mt-5 text-center text-xs text-zinc-400">
              {authMode === "login" ? "Don't have an account? " : "Already have an account? "}
              <button
                onClick={() => setAuthMode(authMode === "login" ? "register" : "login")}
                className="text-indigo-400 hover:underline font-medium"
              >
                {authMode === "login" ? "Register" : "Sign In"}
              </button>
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
