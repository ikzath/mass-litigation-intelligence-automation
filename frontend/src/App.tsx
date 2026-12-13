import { useEffect, useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { warmUp } from "./api/client";
import ServerWakeNotice from "./components/ServerWakeNotice";
import About from "./pages/About";
import Ask from "./pages/Ask";
import CaseDetailPage from "./pages/CaseDetail";
import Dashboard from "./pages/Dashboard";
import GraphPage from "./pages/Graph";
import Upload from "./pages/Upload";

function Nav() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();

  // Close the mobile menu whenever the route changes.
  useEffect(() => setOpen(false), [pathname]);

  return (
    <aside className={`sidebar${open ? " open" : ""}`}>
      <div className="sidebar-top">
        <div className="brand">
          Mass Litigation
          <span>Legal Intelligence — GDPR Art. 82</span>
        </div>
        <button
          type="button"
          className="menu-toggle"
          aria-expanded={open}
          aria-controls="main-nav"
          onClick={() => setOpen((o) => !o)}
        >
          {open ? "Close" : "Menu"}
        </button>
      </div>
      <div className="tag">Prototype</div>
      <nav id="main-nav" className="nav">
        <NavLink to="/" end className="navlink">
          📊 Dashboard
        </NavLink>
        <NavLink to="/upload" className="navlink">
          ⬆️ Ingest claims
        </NavLink>
        <NavLink to="/graph" className="navlink">
          🕸️ Knowledge graph
        </NavLink>
        <NavLink to="/ask" className="navlink">
          💬 Ask the corpus
        </NavLink>
        <NavLink to="/about" className="navlink">
          ℹ️ About
        </NavLink>
      </nav>
      <div className="foot">
        RAG · pgvector · local embeddings
        <br />
        Claude Sonnet 4.6 / Haiku 4.5
      </div>
    </aside>
  );
}

export default function App() {
  // Start waking the backend as soon as the app loads.
  useEffect(() => warmUp(), []);

  return (
    <div className="layout">
      <Nav />
      <main className="content">
        <ServerWakeNotice />
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/graph" element={<GraphPage />} />
          <Route path="/ask" element={<Ask />} />
          <Route path="/cases/:id" element={<CaseDetailPage />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </main>
    </div>
  );
}
