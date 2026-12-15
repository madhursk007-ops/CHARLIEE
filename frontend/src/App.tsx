import { FormEvent, useState } from "react";
import {
  Activity, BrainCircuit, Cpu, KeyRound, Send, ShieldCheck,
  Workflow, LoaderCircle, MessageSquare, LockKeyhole, History, Plus
} from "lucide-react";

type ChatMessage = { role: "user" | "assistant"; content: string };
type SavedConversation = { id: number; title: string };
const API_BASE = import.meta.env.VITE_API_BASE_URL || "https://charliee-api-6fj5.onrender.com";

const modules = [
  { name: "Intelligence", detail: "Cloud and local model routing", icon: BrainCircuit, state: "Foundation" },
  { name: "Memory", detail: "Persistent conversation history and controls", icon: Cpu, state: "Phase 01" },
  { name: "Automation", detail: "Scoped PC and browser tools", icon: Workflow, state: "Disabled" },
  { name: "Security", detail: "Permissions, approvals and audit", icon: ShieldCheck, state: "Foundation" },
];

export default function App() {
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  const [provider, setProvider] = useState<"cloud" | "local">("cloud");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [savedConversations, setSavedConversations] = useState<SavedConversation[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function authHeaders() {
    return { "Content-Type": "application/json", "Authorization": `Bearer ${token.trim()}` };
  }

  async function loadHistory() {
    if (!token.trim()) {
      setError("Enter the CHARLIEE access token before loading memory.");
      return;
    }
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/memory/conversations`, { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setSavedConversations(data.map((item: SavedConversation) => ({ id: item.id, title: item.title })));
      if (data.length > 0) {
        const latest = data[0];
        const detailResponse = await fetch(`${API_BASE}/api/v1/memory/conversations/${latest.id}`, { headers: authHeaders() });
        const detail = await detailResponse.json();
        if (!detailResponse.ok) throw new Error(detail.detail || "Unable to restore conversation.");
        setConversationId(detail.id);
        setMessages(detail.messages.map((item: ChatMessage) => ({ role: item.role, content: item.content })));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load conversation memory.");
    }
  }

  async function restoreConversation(id: number) {
    if (!token.trim()) return;
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/memory/conversations/${id}`, { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to restore conversation.");
      setConversationId(data.id);
      setMessages(data.messages.map((item: ChatMessage) => ({ role: item.role, content: item.content })));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to restore conversation.");
    }
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const prompt = message.trim();
    if (!prompt || busy) return;
    if (!token.trim()) {
      setError("Enter the CHARLIEE access token from your API service environment settings.");
      return;
    }
    setError("");
    setMessages((current) => [...current, { role: "user", content: prompt }]);
    setMessage("");
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/api/v1/chat`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ message: prompt, provider, conversation_id: conversationId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setConversationId(data.conversation_id);
      setMessages((current) => [...current, { role: "assistant", content: data.reply }]);
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Unable to reach CHARLIEE API.";
      setError(detail);
    } finally {
      setBusy(false);
    }
  }

  async function planTask() {
    const task = message.trim();
    if (!task || busy) return;
    if (!token.trim()) {
      setError("Enter the CHARLIEE access token before planning a task.");
      return;
    }
    setError("");
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/api/v1/agent/plan`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ task, provider }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      const summary = [
        `TASK PLAN: ${data.objective}`,
        ...data.steps.map((step: { title: string; action: string; risk: string; approval_required: boolean }, index: number) =>
          `${index + 1}. ${step.title} [${step.risk}] — ${step.action} ${step.approval_required ? "(APPROVAL REQUIRED)" : "(READ ONLY)"}`
        ),
        data.limitations.length ? `Limitations: ${data.limitations.join("; ")}` : "",
        "Planning only. No actions were executed.",
      ].filter(Boolean).join("\\n");
      setMessages((current) => [...current, { role: "user", content: `Plan: ${task}` }, { role: "assistant", content: summary }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create task plan.");
    } finally {
      setBusy(false);
    }
  }

  function startNewConversation() {
    setConversationId(null);
    setMessages([]);
    setError("");
  }

  return (
    <main className="shell">
      <aside className="rail">
        <div className="brand-mark">C</div>
        <span className="rail-label">CHARLIEE</span>
        <div className="rail-bottom"><Activity size={18} /></div>
      </aside>
      <section className="workspace">
        <header className="topbar">
          <div><span className="eyebrow">PERSONAL AI OPERATING SYSTEM</span><h1>Control center</h1></div>
          <div className="status"><span className="pulse" /> API · ONLINE</div>
        </header>
        <section className="hero">
          <div className="hero-copy">
            <span className="eyebrow">SYSTEM INITIALIZED · CORE 0.4</span>
            <h2>Your assistant.<br /><em>Your infrastructure.</em></h2>
            <p>CHARLIEE now stores conversations and can restore recent sessions. Device automation remains disabled until its permission and execution layers are implemented.</p>
          </div>
          <div className="orb"><div className="orb-core" /><div className="orbit orbit-one" /><div className="orbit orbit-two" /></div>
        </section>

        <div className="section-heading"><div><span className="eyebrow">INTERFACE</span><h3>Talk to CHARLIEE</h3></div><span className="muted">AUTHENTICATED SESSION</span></div>
        <section className="chat-panel">
          <div className="chat-config">
            <label className="token-field"><KeyRound size={15} /><input type="password" autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} placeholder="API access token — held in this tab only" /></label>
            <select value={provider} onChange={(e) => setProvider(e.target.value as "cloud" | "local")}>
              <option value="cloud">Cloud AI · OpenAI</option>
              <option value="local">Local AI · Ollama</option>
            </select>
            <button className="memory-action" type="button" onClick={planTask} disabled={busy || !message.trim()}><Workflow size={14} /> Plan task</button>
            <button className="memory-action" type="button" onClick={loadHistory}><History size={14} /> Restore latest</button>
            <button className="memory-action" type="button" onClick={startNewConversation}><Plus size={14} /> New chat</button>
          </div>
          {savedConversations.length > 0 && (
            <div className="history-list">
              <span>RECENT MEMORY</span>
              {savedConversations.slice(0, 5).map((item) => (
                <button type="button" key={item.id} onClick={() => restoreConversation(item.id)}>{item.title}</button>
              ))}
            </div>
          )}
          <div className="messages" aria-live="polite">
            {messages.length === 0 ? (
              <div className="empty-chat"><MessageSquare size={22} /><strong>Conversation starts here</strong><span>Messages are saved to CHARLIEE memory after a successful model response.</span></div>
            ) : messages.map((item, index) => (
              <article className={`chat-message ${item.role}`} key={index}>
                <span>{item.role === "user" ? "YOU" : "CHARLIEE"}</span><p>{item.content}</p>
              </article>
            ))}
            {busy && <div className="working"><LoaderCircle size={15} /> CHARLIEE is processing</div>}
          </div>
          {error && <p className="chat-error" role="alert">{error}</p>}
          <form className="composer" onSubmit={sendMessage}>
            <textarea value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Give CHARLIEE a task..." rows={2} maxLength={12000} />
            <button type="submit" disabled={busy || !message.trim()} aria-label="Send message"><Send size={17} /></button>
          </form>
          <div className="chat-foot"><LockKeyhole size={12} /> Token is kept in page memory and is not saved to browser storage. Memory is single-owner.</div>
        </section>

        <div className="section-heading"><div><span className="eyebrow">SYSTEM MODULES</span><h3>Capability overview</h3></div><span className="muted">PHASE 01</span></div>
        <section className="modules">
          {modules.map(({ name, detail, icon: Icon, state }) => (
            <article className="module" key={name}>
              <div className="module-icon"><Icon size={19} /></div>
              <div className="module-copy"><h4>{name}</h4><p>{detail}</p></div>
              <span className={state === "Disabled" ? "tag subdued" : "tag"}>{state}</span>
            </article>
          ))}
        </section>
        <footer><span>CHARLIEE CORE · v0.4.0</span><span>PERMISSION-GATED BY DESIGN</span></footer>
      </section>
    </main>
  );
}
