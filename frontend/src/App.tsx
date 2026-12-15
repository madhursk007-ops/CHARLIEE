import { Activity, BrainCircuit, Cpu, ShieldCheck, Workflow } from "lucide-react";

const modules = [
  { name: "Intelligence", detail: "Local and cloud model routing", icon: BrainCircuit, state: "Planned" },
  { name: "Memory", detail: "Conversation, knowledge and graph", icon: Cpu, state: "Planned" },
  { name: "Automation", detail: "Scoped PC and browser tools", icon: Workflow, state: "Disabled" },
  { name: "Security", detail: "Permissions, approvals and audit", icon: ShieldCheck, state: "Foundation" },
];

export default function App() {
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
          <div className="status"><span className="pulse" /> LOCAL NODE · FOUNDATION</div>
        </header>
        <section className="hero">
          <div className="hero-copy">
            <span className="eyebrow">SYSTEM INITIALIZATION</span>
            <h2>Your assistant.<br /><em>Your infrastructure.</em></h2>
            <p>CHARLIEE is being assembled as a local-first intelligence system with controlled access to your devices, data and workflows.</p>
          </div>
          <div className="orb"><div className="orb-core" /><div className="orbit orbit-one" /><div className="orbit orbit-two" /></div>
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
        <footer><span>CHARLIEE CORE · v0.1.0</span><span>LOCAL-FIRST BY DESIGN</span></footer>
      </section>
    </main>
  );
}
