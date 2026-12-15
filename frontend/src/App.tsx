import { FormEvent, useState } from "react";
import {
  Activity, BrainCircuit, Cpu, KeyRound, Send, ShieldCheck,
  Workflow, LoaderCircle, MessageSquare, LockKeyhole
} from "lucide-react";

type ChatMessage = { role: "user" | "assistant"; content: string };
const API_BASE = import.meta.env.VITE_API_BASE_URL || "https://charliee-api-6fj5.onrender.com";

const modules = [
  { name: "Intelligence", detail: "Cloud and local model routing", icon: BrainCircuit, state: "Foundation" },
  { name: "Memory", detail: "Conversation, knowledge and graph", icon: Cpu, state: "Planned" },
  { name: "Automation", detail: "Scoped PC and browser tools", icon: Workflow, state: "Disabled" },
  { name: "Security", detail: "Permissions, approvals and audit", icon: ShieldCheck, state: "Foundation" },
];

export default function App() {
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  const [provider, setProvider] = useState<"cloud" | "local">("cloud");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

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
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token.trim()}`,
        },
        body: JSON.stringify({ message: prompt, provider }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setMessages((current) => [...current, { role: "assistant", content: data.reply }]);
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Unable to reach CHARLIEE API.";
      setError(detail);
    } finally {
      setBusy(false);
    }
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
            <span className="eyebrow">SYSTEM INITIALIZED · CORE 0.3</span>
            <h2>Your assistant.<br /><em>Your infrastructure.</em></h2>
            <p>CHARLIEE now has a live API foundation and explicit cloud/local model routing. Device automation remains disabled until its permission and execution layers are implemented.</p>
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
          </div>
          <div className="messages" aria-live="polite">
            {messages.length === 0 ? (
              <div className="empty-chat"><MessageSquare size={22} /><strong>Conversation starts here</strong><span>Cloud AI requires an OpenAI API key configured on the Render backend.</span></div>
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
          <div className="chat-foot"><LockKeyhole size={12} /> Token is kept in page memory and is not saved to browser storage.</div>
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
        <footer><span>CHARLIEE CORE · v0.3.0</span><span>PERMISSION-GATED BY DESIGN</span></footer>
      </section>
    </main>
  );
}
