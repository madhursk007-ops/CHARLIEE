import { FormEvent, useEffect, useMemo, useState } from "react";
import CoreScene from "./CoreScene";
import {
  Activity, AudioLines, Bot, BrainCircuit, BriefcaseBusiness, CheckCircle2, ChevronRight, Command,
  Cpu, Database, History, KeyRound, LayoutDashboard, LockKeyhole, Mic, MicOff,
  Monitor, Plus, Radio, Send, Settings2, ShieldCheck, Smartphone, Sparkles,
  Volume2, VolumeX, Workflow, X, Zap
} from "lucide-react";

type ChatMessage = { role: "user" | "assistant"; content: string };
type SavedConversation = { id: number; title: string };
type Approval = { id: number; tool_name: string; arguments: { title?: string; body?: string }; status: string; risk: string; result?: { note_id?: number } | null };
type Job = { id: number; company: string; title: string; location: string; work_mode: string; stipend_min: number | null; stipend_max: number | null; stipend_currency: string; source_url: string; verification_status: string; application_status: string };
type Preferences = { theme: string; voice_enabled: boolean; sound_enabled: boolean; wallpaper_enabled: boolean; widgets: string[] };
type PairedDevice = { id: number; name: string; platform: string; device_type: string; capabilities: string[]; status: string; last_seen_at: string | null; created_at: string; revoked_at: string | null };
type StatusData = {
  version?: string;
  ai_providers?: { local_configured?: boolean; cloud_configured?: boolean; cloud_model?: string | null };
  agent?: { task_planning?: string; tool_execution?: string; approval_workflow?: string };
  devices?: { android?: string; pc?: string };
  safety?: { automation_enabled?: boolean };
};
type SpeechRecognitionResult = { [index: number]: { transcript: string }; isFinal: boolean };
type SpeechRecognitionEvent = { resultIndex: number; results: ArrayLike<SpeechRecognitionResult> };
type SpeechRecognitionLike = {
  lang: string; continuous: boolean; interimResults: boolean;
  onresult: ((event: SpeechRecognitionEvent) => void) | null;
  onerror: (() => void) | null; onend: (() => void) | null; start: () => void; stop: () => void;
};
type SpeechWindow = Window & { SpeechRecognition?: new () => SpeechRecognitionLike; webkitSpeechRecognition?: new () => SpeechRecognitionLike };
const API_BASE = import.meta.env.VITE_API_BASE_URL || "https://charliee-api-6fj5.onrender.com";
const navItems = [
  { label: "Overview", icon: LayoutDashboard }, { label: "Assistant", icon: Bot },
  { label: "Memory", icon: Database }, { label: "Agents", icon: Workflow },
  { label: "Automation", icon: Zap }, { label: "Jobs", icon: BriefcaseBusiness }, { label: "Devices", icon: Smartphone },
  { label: "Security", icon: ShieldCheck }, { label: "Settings", icon: Settings2 },
];

export default function App() {
  const [token, setToken] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [authBusy, setAuthBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [provider, setProvider] = useState<"cloud" | "local">("cloud");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [savedConversations, setSavedConversations] = useState<SavedConversation[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<StatusData | null>(null);
  const [statusState, setStatusState] = useState<"checking" | "online" | "offline" | "locked">("checking");
  const [activeNav, setActiveNav] = useState("Overview");
  const [listening, setListening] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [soundEnabled, setSoundEnabled] = useState(false);
  const [wallpaperEnabled, setWallpaperEnabled] = useState(true);
  const [widgets, setWidgets] = useState(["memory", "agents", "devices"]);
  const [showWidgets, setShowWidgets] = useState(false);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobForm, setJobForm] = useState({ company: "", title: "", location: "Pune", work_mode: "onsite", stipend_min: "", source_url: "" });
  const [jobsBusy, setJobsBusy] = useState(false);
  const [devices, setDevices] = useState<PairedDevice[]>([]);
  const [deviceName, setDeviceName] = useState("");
  const [devicePlatform, setDevicePlatform] = useState("android");
  const [deviceType, setDeviceType] = useState("phone");
  const [enrollmentCode, setEnrollmentCode] = useState("");
  const [issuedEnrollmentCode, setIssuedEnrollmentCode] = useState("");
  const [issuedDeviceToken, setIssuedDeviceToken] = useState("");
  const [devicesBusy, setDevicesBusy] = useState(false);
  const [noteTitle, setNoteTitle] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const [preferencesLoaded, setPreferencesLoaded] = useState(false);

  const configuredProvider = useMemo(() => provider === "cloud" ? status?.ai_providers?.cloud_configured : status?.ai_providers?.local_configured, [provider, status]);

  function authHeaders() { return { "Content-Type": "application/json" }; }

  function apiFetch(path: string, init: RequestInit = {}) {
    return fetch(`${API_BASE}${path}`, { ...init, credentials: "include", headers: { ...authHeaders(), ...(init.headers as Record<string, string> | undefined) } });
  }

  async function connectSession() {
    if (!token.trim() || authBusy) return;
    setAuthBusy(true); setError("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/session`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ access_token: token.trim() }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not authenticate with CHARLIEE.");
      setToken(""); setAuthenticated(true); setStatusState("online");
    } catch (err) { setError(err instanceof Error ? err.message : "Authentication failed."); }
    finally { setAuthBusy(false); }
  }

  async function disconnectSession() {
    try { await fetch(`${API_BASE}/api/v1/auth/session`, { method: "DELETE", credentials: "include" }); }
    finally { setAuthenticated(false); setPreferencesLoaded(false); setStatus(null); setStatusState("locked"); }
  }

  function playUiSound() {
    if (!soundEnabled) return;
    try {
      const AudioContextClass = window.AudioContext || (window as Window & { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!AudioContextClass) return;
      const context = new AudioContextClass();
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      oscillator.type = "sine"; oscillator.frequency.setValueAtTime(660, context.currentTime);
      oscillator.frequency.exponentialRampToValueAtTime(880, context.currentTime + 0.08);
      gain.gain.setValueAtTime(0.035, context.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, context.currentTime + 0.13);
      oscillator.connect(gain); gain.connect(context.destination);
      oscillator.start(); oscillator.stop(context.currentTime + 0.14);
      oscillator.onended = () => { void context.close(); };
    } catch { /* Audio is an optional enhancement. */ }
  }

  useEffect(() => {
    let active = true;
    const check = async () => {
      try {
        const response = await apiFetch("/api/v1/system/status");
        if (response.status === 401) { if (active) { setStatus(null); setStatusState("locked"); setAuthenticated(false); } return; }
        if (!response.ok) throw new Error("Status unavailable");
        const data = await response.json();
        if (active) { setStatus(data); setStatusState("online"); setAuthenticated(true); }
      } catch { if (active) { setStatus(null); setStatusState("offline"); } }
    };
    void check();
    const interval = window.setInterval(check, 30000);
    return () => { active = false; window.clearInterval(interval); };
  }, []);

  async function loadApprovals() {
    if (!authenticated) return;
    try {
      const response = await apiFetch("/api/v1/automation/approvals", { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not load approvals.");
      setApprovals(data.filter((item: Approval) => item.status === "pending" || item.status === "approved"));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load approvals."); }
  }

  async function loadJobs() {
    if (!authenticated) return;
    try {
      const response = await apiFetch("/api/v1/jobs", { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not load job tracker.");
      setJobs(data);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load job tracker."); }
  }

  async function addJob(event: FormEvent) {
    event.preventDefault();
    if (!authenticated || jobsBusy) return;
    setJobsBusy(true); setError("");
    try {
      const response = await apiFetch("/api/v1/jobs", { method: "POST", headers: authHeaders(), body: JSON.stringify({
        ...jobForm, stipend_min: jobForm.stipend_min ? Number(jobForm.stipend_min) : null,
        stipend_currency: "INR", source_name: "Manually verified source", official_url: jobForm.source_url,
        verification_status: "unverified", employment_type: "internship",
      }) });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.detail?.message || "Could not save job.");
      setJobForm({ company: "", title: "", location: "Pune", work_mode: "onsite", stipend_min: "", source_url: "" });
      await loadJobs();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save job."); }
    finally { setJobsBusy(false); }
  }

  async function updateJobStatus(id: number, application_status: string) {
    try {
      const response = await apiFetch("/api/v1/jobs/" + id, { method: "PATCH", headers: authHeaders(), body: JSON.stringify({ application_status }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not update application status.");
      setJobs((current) => current.map((job) => job.id === id ? data : job));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not update job."); }
  }

  async function loadDevices() {
    if (!authenticated) return;
    try {
      const response = await apiFetch("/api/v1/devices", { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not load paired devices.");
      setDevices(data);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load paired devices."); }
  }

  async function issueEnrollmentCode() {
    if (!authenticated || devicesBusy) return;
    setDevicesBusy(true); setError(""); setIssuedEnrollmentCode(""); setIssuedDeviceToken("");
    try {
      const response = await apiFetch("/api/v1/devices/enrollment-codes", { method: "POST", headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not issue an enrollment code.");
      setIssuedEnrollmentCode(data.enrollment_code);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not issue enrollment code."); }
    finally { setDevicesBusy(false); }
  }

  async function pairDevice(event: FormEvent) {
    event.preventDefault();
    if (devicesBusy || !deviceName.trim() || !enrollmentCode.trim()) return;
    setDevicesBusy(true); setError(""); setIssuedDeviceToken("");
    try {
      const response = await apiFetch("/api/v1/devices/pair", {
        method: "POST", headers: authHeaders(),
        body: JSON.stringify({ name: deviceName.trim(), platform: devicePlatform, device_type: deviceType, enrollment_code: enrollmentCode.trim(), capabilities: ["status"] }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Device pairing failed.");
      setIssuedDeviceToken(data.device_token);
      setEnrollmentCode(""); setDeviceName("");
      await loadDevices();
    } catch (err) { setError(err instanceof Error ? err.message : "Device pairing failed."); }
    finally { setDevicesBusy(false); }
  }

  async function rotateDeviceToken(id: number) {
    if (!authenticated || devicesBusy) return;
    setDevicesBusy(true); setError(""); setIssuedDeviceToken("");
    try {
      const response = await apiFetch(`/api/v1/devices/${id}/rotate-token`, { method: "POST", headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Token rotation failed.");
      setIssuedDeviceToken(data.device_token);
      await loadDevices();
    } catch (err) { setError(err instanceof Error ? err.message : "Token rotation failed."); }
    finally { setDevicesBusy(false); }
  }

  async function revokeDevice(id: number) {
    if (!authenticated || devicesBusy || !window.confirm("Revoke this device? Its current token will stop working immediately.")) return;
    setDevicesBusy(true); setError("");
    try {
      const response = await apiFetch(`/api/v1/devices/${id}`, { method: "DELETE", headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Device revocation failed.");
      await loadDevices();
    } catch (err) { setError(err instanceof Error ? err.message : "Device revocation failed."); }
    finally { setDevicesBusy(false); }
  }

  async function loadPreferences() {
    if (!authenticated) return;
    try {
      const response = await apiFetch("/api/v1/settings", { headers: authHeaders() });
      const data: Preferences = await response.json();
      if (!response.ok) throw new Error("Could not load saved settings.");
      setVoiceEnabled(data.voice_enabled);
      setSoundEnabled(data.sound_enabled);
      setWallpaperEnabled(data.wallpaper_enabled);
      setWidgets(data.widgets);
      setPreferencesLoaded(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load settings."); }
  }

  async function savePreference(change: Partial<Preferences>) {
    if (!authenticated) { setError("Connect CHARLIEE to save settings."); return; }
    try {
      const response = await apiFetch("/api/v1/settings", {
        method: "PATCH", headers: authHeaders(), body: JSON.stringify(change),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not save settings.");
      setPreferencesLoaded(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save settings."); }
  }

  async function requestNoteApproval() {
    if (!authenticated) { setError("Connect CHARLIEE before creating an approval request."); return; }
    try {
      const response = await apiFetch("/api/v1/automation/approvals", {
        method: "POST", headers: authHeaders(),
        body: JSON.stringify({ tool_name: "notes.create", arguments: { title: noteTitle, body: noteBody } }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not create approval request.");
      setNoteTitle(""); setNoteBody(""); await loadApprovals();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create approval request."); }
  }

  async function decideApproval(id: number, decision: "approve" | "reject") {
    try {
      const response = await apiFetch(`/api/v1/automation/approvals/${id}/decision`, {
        method: "POST", headers: authHeaders(), body: JSON.stringify({ decision }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Approval decision failed.");
      await loadApprovals();
    } catch (err) { setError(err instanceof Error ? err.message : "Approval decision failed."); }
  }

  async function executeApproval(id: number) {
    try {
      const response = await apiFetch(`/api/v1/automation/approvals/${id}/execute`, {
        method: "POST", headers: authHeaders(),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Execution failed.");
      await loadApprovals();
    } catch (err) { setError(err instanceof Error ? err.message : "Execution failed."); }
  }

  useEffect(() => {
    if (authenticated) { void loadPreferences(); void loadApprovals(); void loadJobs(); void loadDevices(); }
  }, [authenticated]);

  async function loadHistory() {
    if (!authenticated) { setError("Connect CHARLIEE to load memory."); return; }
    setError("");
    try {
      const response = await apiFetch("/api/v1/memory/conversations", { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setSavedConversations(data.map((item: SavedConversation) => ({ id: item.id, title: item.title })));
      if (data.length > 0) await restoreConversation(data[0].id);
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to load conversation memory."); }
  }

  async function restoreConversation(id: number) {
    if (!authenticated) return;
    setError("");
    try {
      const response = await apiFetch(`/api/v1/memory/conversations/${id}`, { headers: authHeaders() });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to restore conversation.");
      setConversationId(data.id);
      setMessages(data.messages.map((item: ChatMessage) => ({ role: item.role, content: item.content })));
      playUiSound();
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to restore conversation."); }
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const prompt = message.trim();
    if (!prompt || busy) return;
    if (!authenticated) { setError("Connect CHARLIEE before sending a message."); return; }
    setError("");
    setMessages((current) => [...current, { role: "user", content: prompt }]);
    setMessage(""); setBusy(true); playUiSound();
    try {
      const response = await apiFetch("/api/v1/chat", {
        method: "POST", headers: authHeaders(),
        body: JSON.stringify({ message: prompt, provider, conversation_id: conversationId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setConversationId(data.conversation_id);
      setMessages((current) => [...current, { role: "assistant", content: data.reply }]);
      if (voiceEnabled && "speechSynthesis" in window) {
        const utterance = new SpeechSynthesisUtterance(data.reply);
        utterance.rate = 1.02; window.speechSynthesis.cancel(); window.speechSynthesis.speak(utterance);
      }
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to reach CHARLIEE API."); }
    finally { setBusy(false); }
  }

  async function planTask() {
    const task = message.trim();
    if (!task || busy) return;
    if (!authenticated) { setError("Connect CHARLIEE before planning a task."); return; }
    setError(""); setBusy(true);
    try {
      const response = await apiFetch("/api/v1/agent/plan", {
        method: "POST", headers: authHeaders(), body: JSON.stringify({ task, provider }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      const summary = [
        `TASK PLAN: ${data.objective}`,
        ...data.steps.map((step: { title: string; action: string; risk: string; approval_required: boolean }, index: number) =>
          `${index + 1}. ${step.title} [${step.risk}] — ${step.action} ${step.approval_required ? "(APPROVAL REQUIRED)" : "(READ ONLY)"}`),
        data.limitations.length ? `Limitations: ${data.limitations.join("; ")}` : "",
        "Planning only. No actions were executed.",
      ].filter(Boolean).join("\n");
      setMessages((current) => [...current, { role: "user", content: `Plan: ${task}` }, { role: "assistant", content: summary }]);
      setMessage(""); playUiSound();
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to create task plan."); }
    finally { setBusy(false); }
  }

  function startVoiceInput() {
    const Speech = (window as SpeechWindow).SpeechRecognition || (window as SpeechWindow).webkitSpeechRecognition;
    if (!Speech) { setError("Speech recognition is not supported in this browser. Use the keyboard or browser voice input."); return; }
    const recognition = new Speech();
    recognition.lang = navigator.language || "en-IN"; recognition.continuous = false; recognition.interimResults = false;
    recognition.onresult = (event) => {
      const transcript = event.results[event.resultIndex]?.[0]?.transcript;
      if (transcript) setMessage((current) => current ? `${current} ${transcript}` : transcript);
    };
    recognition.onerror = () => { setListening(false); setError("Voice input could not start. Check microphone permission and try again."); };
    recognition.onend = () => setListening(false);
    setListening(true); setError("");
    try { recognition.start(); } catch { setListening(false); setError("Microphone is unavailable or already in use."); }
  }

  function startNewConversation() { setConversationId(null); setMessages([]); setError(""); window.speechSynthesis?.cancel(); }
  function toggleWidget(name: string) {
    const next = widgets.includes(name) ? widgets.filter((item) => item !== name) : [...widgets, name];
    setWidgets(next); void savePreference({ widgets: next });
  }

  return (
    <main className={`app-shell view-${activeNav.toLowerCase()} ${wallpaperEnabled ? "wallpaper-on" : ""}`}>
      <div className="ambient ambient-one" /><div className="ambient ambient-two" />
      <aside className="sidebar">
        <div className="brand"><div className="brand-symbol"><span>C</span><i /></div><div><strong>CHARLIEE</strong><small>PERSONAL AI SYSTEM</small></div></div>
        <div className="sidebar-label">WORKSPACE</div>
        <nav>{navItems.map(({ label, icon: Icon }) => (
          <button key={label} className={activeNav === label ? "nav-item active" : "nav-item"} onClick={() => { setActiveNav(label); if (label === "Memory") void loadHistory(); if (label === "Devices") { void loadDevices(); document.getElementById("device-management")?.scrollIntoView({ behavior: "smooth", block: "start" }); } }}>
            <Icon size={17} /><span>{label}</span>{label === "Assistant" && <i className="nav-dot" />}
          </button>
        ))}</nav>
        <div className="sidebar-spacer" />
        <div className="sidebar-device"><div className="device-icon"><Smartphone size={16} /></div><div><strong>Android companion</strong><small>Pairing not configured</small></div><span className="status-dot dim" /></div>
        <div className="sidebar-foot"><span className="tiny-orb" /> CORE SYSTEM <span>v0.5</span></div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>CHARLIEE</span><ChevronRight size={13} /><strong>{activeNav}</strong></div>
          <div className="top-actions">
            <div className={`connection-pill ${statusState}`}><span className="status-dot" />{statusState === "online" ? "API CONNECTED" : statusState === "offline" ? "API UNAVAILABLE" : statusState === "locked" ? "AUTH REQUIRED" : "CONNECTING"}</div>
            <button className={voiceEnabled ? "icon-button selected" : "icon-button"} title="Toggle spoken replies" onClick={() => { const next = !voiceEnabled; setVoiceEnabled(next); void savePreference({ voice_enabled: next }); }}>{voiceEnabled ? <Volume2 size={16} /> : <VolumeX size={16} />}</button>
            <button className={soundEnabled ? "icon-button selected" : "icon-button"} title="Toggle interface sounds" onClick={() => { const next = !soundEnabled; setSoundEnabled(next); void savePreference({ sound_enabled: next }); }}>{soundEnabled ? <AudioLines size={16} /> : <VolumeX size={16} />}</button>
            <button className="avatar-button" title="CHARLIEE core">C</button>
          </div>
        </header>

        <div className="content">
          <section className="welcome-row overview-hero">
            <div><div className="eyebrow"><span className="eyebrow-line" /> YOUR PERSONAL INTELLIGENCE</div><h1>Command <em>center.</em></h1><p>One interface for intelligence, memory and controlled automation.</p></div>
            <button className="date-chip" onClick={() => { const next = !wallpaperEnabled; setWallpaperEnabled(next); void savePreference({ wallpaper_enabled: next }); }}><Radio size={14} /> WALLPAPER {wallpaperEnabled ? "ON" : "OFF"} <span className="live-dot" /></button>
          </section>

          <section className="core-panel overview-core">
            <div className="core-grid" />
            <div className="core-copy"><span className="core-kicker"><Sparkles size={13} /> CHARLIEE INTELLIGENCE CORE</span><h2>Ready when<br />you are.</h2><p>Ask a question, create a plan, or continue where you left off.</p><div className="core-status"><span className="live-dot" /> CORE STANDBY <span className="status-divider" /> {provider.toUpperCase()} ROUTE</div></div>
            <div className="core-visual"><CoreScene /><div className="core-label label-top">NEURAL LINK <b>{authenticated ? "ACTIVE" : "STANDBY"}</b></div><div className="core-label label-bottom">CORE SYNC <b>LIVE</b></div></div>
            <div className="panel-corner corner-tl" /><div className="panel-corner corner-br" />
          </section>

          <div className="section-title assistant-title"><div><span className="eyebrow">INTERACTION</span><h2>Talk to your assistant</h2></div><button className="text-button" onClick={startNewConversation}><Plus size={14} /> New session</button></div>
          <section className="assistant-layout assistant-view">
            <div className="chat-panel">
              <div className="chat-toolbar">
                <div className="assistant-identity"><div className="mini-core"><span /></div><div><strong>CHARLIEE</strong><small>{busy ? "PROCESSING REQUEST" : "PERSONAL ASSISTANT"}</small></div></div>
                <div className="toolbar-actions">
                  <select value={provider} onChange={(e) => setProvider(e.target.value as "cloud" | "local")} aria-label="AI provider"><option value="cloud">CLOUD AI</option><option value="local">LOCAL AI</option></select>
                  <button className="small-action" onClick={() => void loadHistory()} title="Restore conversation history"><History size={15} /></button>
                  <button className="small-action" onClick={() => setShowWidgets(!showWidgets)} title="Customize widgets"><LayoutDashboard size={15} /></button>
                </div>
              </div>
              {showWidgets && <div className="widget-picker"><span>SHOW DASHBOARD WIDGETS</span>{["memory", "agents", "devices"].map((name) => <label key={name}><input type="checkbox" checked={widgets.includes(name)} onChange={() => toggleWidget(name)} /> {name.toUpperCase()}</label>)}<button onClick={() => setShowWidgets(false)}><X size={13} /></button></div>}
              {savedConversations.length > 0 && <div className="history-strip"><span>RECENT MEMORY</span>{savedConversations.slice(0, 4).map((item) => <button key={item.id} onClick={() => void restoreConversation(item.id)}>{item.title}</button>)}</div>}
              <div className="messages" aria-live="polite">
                {messages.length === 0 ? <div className="empty-chat"><div className="empty-pulse"><Command size={22} /></div><strong>What should we work on?</strong><span>Start a conversation or describe a task for CHARLIEE to plan.</span><div className="suggestions"><button onClick={() => setMessage("Give me a system status report.")}>System status</button><button onClick={() => setMessage("Help me plan my next project.")}>Plan a project</button><button onClick={() => setMessage("Explain my current memory and capabilities.")}>Explore capabilities</button></div></div> : messages.map((item, index) => <article className={`chat-message ${item.role}`} key={index}><span>{item.role === "user" ? "YOU" : "CHARLIEE"}</span><p>{item.content}</p></article>)}
                {busy && <div className="working"><span className="working-bars" /> CHARLIEE IS THINKING</div>}
              </div>
              {error && <p className="chat-error" role="alert">{error}</p>}
              <form className="composer" onSubmit={sendMessage}>
                <textarea value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Message CHARLIEE or describe a task..." rows={2} maxLength={12000} />
                <div className="composer-actions"><button type="button" className={listening ? "voice-button listening" : "voice-button"} onClick={startVoiceInput} title="Voice input">{listening ? <MicOff size={17} /> : <Mic size={17} />}</button><button type="button" className="plan-button" onClick={() => void planTask()} disabled={busy || !message.trim()}><Workflow size={14} /> Plan</button><button type="submit" className="send-button" disabled={busy || !message.trim()} aria-label="Send message"><Send size={16} /></button></div>
              </form>
              <div className="chat-foot"><LockKeyhole size={12} /> {authenticated ? "Secure browser session active. External actions remain approval-gated." : "Connect securely to enable chat, memory and settings."}</div>
            </div>

            <aside className="side-stack">
              <section className="side-card access-card"><div className="card-heading"><span>SECURE ACCESS</span><LockKeyhole size={14} /></div>{authenticated ? <><div className="route-row"><span className="route-indicator" /><div><strong>Secure session active</strong><small>HttpOnly browser cookie · 30-day expiry</small></div><span className="route-state">CONNECTED</span></div><button className="card-link" onClick={() => void disconnectSession()}>Sign out <ChevronRight size={14} /></button></> : <><label className="token-input"><KeyRound size={14} /><input type="password" autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} placeholder="CHARLIEE access token" onKeyDown={(e) => { if (e.key === "Enter") void connectSession(); }} /></label><button className="plan-button" onClick={() => void connectSession()} disabled={!token.trim() || authBusy}>{authBusy ? "Connecting..." : "Connect securely"}</button><small>Token is exchanged for an HttpOnly session cookie and is not saved in browser storage.</small></>}</section>
              <section className="side-card"><div className="card-heading"><span>INTELLIGENCE ROUTE</span><BrainCircuit size={15} /></div><div className="route-row"><span className="route-indicator" /><div><strong>{provider === "cloud" ? "Cloud model" : "Local model"}</strong><small>{configuredProvider === true ? "Configured on API" : configuredProvider === false ? "Not configured on API" : "Configuration not verified"}</small></div><span className="route-state">{configuredProvider === true ? "READY" : "CHECK"}</span></div><div className="route-foot">Selected route: {provider.toUpperCase()}</div></section>
              {widgets.includes("memory") && <section className="side-card"><div className="card-heading"><span>MEMORY SYSTEM</span><Database size={15} /></div><div className="metric-row"><strong>{savedConversations.length || "—"}</strong><span>Recent sessions loaded</span></div><button className="card-link" onClick={() => void loadHistory()}>Load conversation memory <ChevronRight size={14} /></button></section>}
              {widgets.includes("agents") && <section className="side-card"><div className="card-heading"><span>AGENT FRAMEWORK</span><Workflow size={15} /></div><div className="capability-line"><CheckCircle2 size={14} /><span>Task planning</span><b>AVAILABLE</b></div><div className="capability-line"><Activity size={14} /><span>Tool execution</span><b>APPROVAL-GATED</b></div></section>}
              {widgets.includes("devices") && <section className="side-card"><div className="card-heading"><span>CONNECTED DEVICES</span><Monitor size={15} /></div><div className="device-line"><Smartphone size={15} /><span>Android</span><b>NOT PAIRED</b></div><div className="device-line"><Monitor size={15} /><span>Desktop</span><b>NOT CONNECTED</b></div></section>}
            </aside>
          </section>

          <section className="system-strip telemetry-view"><div className="strip-heading"><div><span className="eyebrow">SYSTEM TELEMETRY</span><h2>Live status</h2></div><span className={`connection-pill ${statusState}`}><span className="status-dot" />{statusState.toUpperCase()}</span></div>
            <div className="telemetry-grid"><div className="telemetry-item"><Activity size={16} /><span>API SERVICE</span><strong>{statusState === "online" ? "RESPONDING" : statusState === "offline" ? "UNAVAILABLE" : statusState === "locked" ? "AUTH REQUIRED" : "CHECKING"}</strong></div><div className="telemetry-item"><BrainCircuit size={16} /><span>AI PROVIDER</span><strong>{configuredProvider === true ? "CONFIGURED" : configuredProvider === false ? "NOT CONFIGURED" : "UNVERIFIED"}</strong></div><div className="telemetry-item"><Workflow size={16} /><span>TASK PLANNING</span><strong>{status?.agent?.task_planning?.toUpperCase() || "UNKNOWN"}</strong></div><div className="telemetry-item"><ShieldCheck size={16} /><span>EXECUTION LAYER</span><strong>ALLOWLIST + APPROVAL</strong></div></div>
          </section>

          <section className="automation-centre approvals-view">
            <div className="strip-heading"><div><span className="eyebrow">CONTROLLED ACTIONS</span><h2>Approval centre</h2></div><button className="text-button" onClick={() => void loadApprovals()}><History size={13} /> Refresh queue</button></div>
            <p className="automation-note">CHARLIEE can currently create private notes only. Every write requires approval and a separate execution command. Unknown tools and arbitrary commands are rejected.</p>
            <div className="note-request">
              <input value={noteTitle} onChange={(e) => setNoteTitle(e.target.value)} placeholder="Note title" maxLength={120} />
              <textarea value={noteBody} onChange={(e) => setNoteBody(e.target.value)} placeholder="Content to save in CHARLIEE memory..." rows={2} maxLength={5000} />
              <button className="plan-button" onClick={() => void requestNoteApproval()} disabled={!noteTitle.trim() || !noteBody.trim()}>Request approval</button>
            </div>
            <div className="approval-list">
              {approvals.length === 0 ? <div className="approval-empty">No pending approval requests.</div> : approvals.map((item) => <article className="approval-item" key={item.id}>
                <div><strong>{item.arguments.title || item.tool_name}</strong><p>{item.arguments.body || "Registered action"}</p><small>REQUEST #{item.id} · {item.risk.toUpperCase()} · {item.status.toUpperCase()}</small></div>
                <div className="approval-actions">{item.status === "pending" ? <><button onClick={() => void decideApproval(item.id, "approve")}>Approve</button><button onClick={() => void decideApproval(item.id, "reject")}>Reject</button></> : <button onClick={() => void executeApproval(item.id)}>Execute approved action</button>}</div>
              </article>)}
            </div>
            <div className="settings-status"><LockKeyhole size={13} /> {preferencesLoaded ? "Preferences are saved to the backend." : "Connect to load and save preferences."}</div>
          </section>


          <section className="automation-centre devices-view">
            <div className="strip-heading"><div><span className="eyebrow">DEVICE TRUST</span><h2>Paired devices</h2></div><button className="text-button" onClick={() => void loadDevices()}><History size={13} /> Refresh devices</button></div>
            <p className="automation-note">Pairing currently grants heartbeat/status registration only. It does not enable microphone, screen capture, browser access or remote desktop control.</p>
            <div className="note-request">
              <button className="plan-button" onClick={() => void issueEnrollmentCode()} disabled={!authenticated || devicesBusy}>{devicesBusy ? "Working..." : "Generate 10-minute pairing code"}</button>
              {issuedEnrollmentCode && <div className="device-secret"><strong>One-time enrollment code</strong><code>{issuedEnrollmentCode}</code><button type="button" onClick={() => void navigator.clipboard?.writeText(issuedEnrollmentCode)}>Copy code</button><small>Share only with the device being paired. It expires in 10 minutes and can be used once.</small></div>}
              <form onSubmit={pairDevice}>
                <input required value={deviceName} onChange={(e) => setDeviceName(e.target.value)} placeholder="Device name (e.g. Madhur Android)" maxLength={80} />
                <select value={devicePlatform} onChange={(e) => setDevicePlatform(e.target.value)}><option value="android">Android</option><option value="ios">iOS</option><option value="windows">Windows</option><option value="macos">macOS</option><option value="linux">Linux</option></select>
                <select value={deviceType} onChange={(e) => setDeviceType(e.target.value)}><option value="phone">Phone</option><option value="tablet">Tablet</option><option value="pc">PC</option></select>
                <input required value={enrollmentCode} onChange={(e) => setEnrollmentCode(e.target.value)} placeholder="Paste one-time enrollment code" maxLength={100} />
                <button className="plan-button" type="submit" disabled={!authenticated || devicesBusy || !deviceName.trim() || !enrollmentCode.trim()}>Pair device</button>
              </form>
              {issuedDeviceToken && <div className="device-secret"><strong>Device token — shown once</strong><code>{issuedDeviceToken}</code><button type="button" onClick={() => void navigator.clipboard?.writeText(issuedDeviceToken)}>Copy token</button><small>Store in the device's protected credential store. Rotating the token invalidates the previous one.</small></div>}
            </div>
            <div className="approval-list">
              {devices.length === 0 ? <div className="approval-empty">No paired devices found.</div> : devices.map((device) => <article className="approval-item" key={device.id}>
                <div><strong>{device.name}</strong><p>{device.platform.toUpperCase()} · {device.device_type.toUpperCase()} · {device.capabilities.join(", ") || "No capabilities"}</p><small>DEVICE #{device.id} · {device.status.toUpperCase()} · {device.last_seen_at ? "LAST SEEN " + new Date(device.last_seen_at).toLocaleString() : "NEVER SEEN"}</small></div>
                <div className="approval-actions"><button disabled={devicesBusy} onClick={() => void rotateDeviceToken(device.id)}>Rotate token</button><button disabled={devicesBusy} onClick={() => void revokeDevice(device.id)}>Revoke</button></div>
              </article>)}
            </div>
          </section>

          <section className="automation-centre jobs-view">
            <div className="strip-heading"><div><span className="eyebrow">CAREER WORKSPACE</span><h2>Job operations</h2></div><button className="text-button" onClick={() => void loadJobs()}><History size={13} /> Refresh jobs</button></div>
            <p className="automation-note">Store verified opportunities, prevent duplicate source URLs, and track each application. CHARLIEE does not auto-submit applications; final submission remains yours.</p>
            <form className="note-request" onSubmit={addJob}>
              <input required value={jobForm.company} onChange={(e) => setJobForm((v) => ({ ...v, company: e.target.value }))} placeholder="Company" maxLength={160} />
              <input required value={jobForm.title} onChange={(e) => setJobForm((v) => ({ ...v, title: e.target.value }))} placeholder="Role title" maxLength={200} />
              <input required value={jobForm.location} onChange={(e) => setJobForm((v) => ({ ...v, location: e.target.value }))} placeholder="Location" maxLength={160} />
              <select value={jobForm.work_mode} onChange={(e) => setJobForm((v) => ({ ...v, work_mode: e.target.value }))}><option value="onsite">On-site</option><option value="hybrid">Hybrid</option><option value="remote">Remote</option><option value="unknown">Unknown</option></select>
              <input type="number" min="0" value={jobForm.stipend_min} onChange={(e) => setJobForm((v) => ({ ...v, stipend_min: e.target.value }))} placeholder="Minimum stipend (INR/month)" />
              <input required type="url" value={jobForm.source_url} onChange={(e) => setJobForm((v) => ({ ...v, source_url: e.target.value }))} placeholder="Official job/application URL" />
              <button className="plan-button" type="submit" disabled={jobsBusy || !authenticated}>{jobsBusy ? "Saving..." : "Add opportunity"}</button>
            </form>
            <div className="approval-list">
              {jobs.length === 0 ? <div className="approval-empty">No opportunities tracked yet. Add a verified official posting above.</div> : jobs.map((job) => <article className="approval-item" key={job.id}>
                <div><strong>{job.title} · {job.company}</strong><p>{job.location} · {job.work_mode.toUpperCase()} · {job.stipend_min == null ? "Stipend not recorded" : job.stipend_currency + " " + job.stipend_min.toLocaleString("en-IN") + " / month"}</p><small>{job.verification_status.toUpperCase()} · <a href={job.source_url} target="_blank" rel="noreferrer">OPEN SOURCE</a></small></div>
                <div className="approval-actions"><select aria-label={"Application status for " + job.company} value={job.application_status} onChange={(e) => void updateJobStatus(job.id, e.target.value)}><option value="discovered">Discovered</option><option value="shortlisted">Shortlisted</option><option value="preparing">Preparing</option><option value="ready_for_review">Ready for review</option><option value="applied">Applied</option><option value="assessment">Assessment</option><option value="interview">Interview</option><option value="rejected">Rejected</option><option value="offer">Offer</option><option value="withdrawn">Withdrawn</option><option value="closed">Closed</option></select></div>
              </article>)}
            </div>
          </section>


          <section className="automation-centre settings-view">
            <div className="strip-heading"><div><span className="eyebrow">SYSTEM CONFIGURATION</span><h2>Preferences</h2></div></div>
            <p className="automation-note">Interface preferences are saved to your CHARLIEE account when connected. Provider selection is session-level unless your backend exposes a saved preference.</p>
            <div className="settings-grid">
              <article className="settings-card"><div><strong>Spoken replies</strong><small>Read assistant responses aloud when supported.</small></div><button className={voiceEnabled ? "setting-toggle enabled" : "setting-toggle"} onClick={() => { const next = !voiceEnabled; setVoiceEnabled(next); void savePreference({ voice_enabled: next }); }}>{voiceEnabled ? "ON" : "OFF"}</button></article>
              <article className="settings-card"><div><strong>Interface sounds</strong><small>Enable or mute interface feedback sounds.</small></div><button className={soundEnabled ? "setting-toggle enabled" : "setting-toggle"} onClick={() => { const next = !soundEnabled; setSoundEnabled(next); void savePreference({ sound_enabled: next }); }}>{soundEnabled ? "ON" : "OFF"}</button></article>
              <article className="settings-card"><div><strong>Animated wallpaper</strong><small>Toggle the ambient background effect.</small></div><button className={wallpaperEnabled ? "setting-toggle enabled" : "setting-toggle"} onClick={() => { const next = !wallpaperEnabled; setWallpaperEnabled(next); void savePreference({ wallpaper_enabled: next }); }}>{wallpaperEnabled ? "ON" : "OFF"}</button></article>
              <article className="settings-card"><div><strong>AI route</strong><small>Choose the provider route available to this API.</small></div><select value={provider} onChange={(e) => setProvider(e.target.value as "cloud" | "local")}><option value="cloud">Cloud</option><option value="local">Local</option></select></article>
            </div>
            <div className="settings-status"><LockKeyhole size={13} /> {authenticated ? (preferencesLoaded ? "Preferences are saved to the backend." : "Connected. Preference state is available.") : "Connect securely to load and save account preferences."}</div>
          </section>

          <footer className="footer"><span>CHARLIEE · PERSONAL AI OPERATING SYSTEM</span><span>PERMISSION-GATED BY DESIGN <i /> {status?.version ? `API v${status.version}` : "API VERSION UNKNOWN"}</span></footer>
        </div>
      </section>
    </main>
  );
}
