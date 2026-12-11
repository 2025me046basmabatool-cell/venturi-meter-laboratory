import { lazy, Suspense, useEffect, useState } from "react";
import { Controls } from "./components/Controls";
import { ROUTES, parseHash, type RoutePath } from "./format";
import { LabProvider, useLab } from "./store";
import { ApparatusPage } from "./pages/ApparatusPage";
import { Dashboard } from "./pages/Dashboard";
import { Lab } from "./pages/Lab";
import { Reports } from "./pages/Reports";
import { Results } from "./pages/Results";
import { Theory } from "./pages/Theory";

const Graphs = lazy(() => import("./pages/Graphs").then((m) => ({ default: m.Graphs })));

function Shell() {
  const [route, setRoute] = useState<RoutePath>(() => parseHash(location.hash));
  const [drawer, setDrawer] = useState(false);
  const { loading, error, stale, toast, result } = useLab();
  useEffect(() => {
    const on = () => { setRoute(parseHash(location.hash)); setDrawer(false); window.scrollTo({ top: 0 }); };
    window.addEventListener("hashchange", on); return () => window.removeEventListener("hashchange", on);
  }, []);
  useEffect(() => { document.title = ROUTES.find((r) => r.path === route)!.label + " - Virtual Venturi Meter Laboratory"; }, [route]);

  return (
    <div className="app">
      <a href="#main" className="skip" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to content</a>
      <header className="topbar">
        <div className="brand">
          <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><path d="M2 6h8l6 8v4l-6 8H2zM30 6h-8l-6 8v4l6 8h8z" fill="#fff" /></svg>
          <div><h1>Virtual Venturi Meter Laboratory</h1><span>Circular &middot; Rectangular &middot; Square modules</span></div>
        </div>
        <button className="menu-btn" onClick={() => setDrawer((d) => !d)} aria-expanded={drawer} aria-controls="sidebar">{drawer ? "Close controls" : "Controls"}</button>
      </header>
      <nav className="tabs" aria-label="Sections">
        {ROUTES.map((r, i) => <a key={r.path} href={"#/" + r.path} aria-current={route === r.path ? "page" : undefined} className={route === r.path ? "on" : ""}><span className="n">{i + 1}</span>{r.label}</a>)}
      </nav>
      <div className="layout">
        <aside id="sidebar" className={drawer ? "open" : ""}><Controls /></aside>
        <main id="main" tabIndex={-1} className={stale ? "stale" : ""}>
          {error && <div className="banner" role="alert"><strong>Cannot calculate:</strong> {error}{stale && " Showing the last valid result."}</div>}
          {loading && result && <div className="loading-bar" aria-hidden="true" />}
          <Suspense fallback={<div className="card">Loading...</div>}>
            {route === "dashboard" && <Dashboard />}
            {route === "apparatus" && <ApparatusPage />}
            {route === "results" && <Results />}
            {route === "graphs" && <Graphs />}
            {route === "lab" && <Lab />}
            {route === "reports" && <Reports />}
            {route === "theory" && <Theory />}
          </Suspense>
        </main>
      </div>
      <div className="toast" role="status" aria-live="polite">{toast}</div>
      <footer className="foot">All values are mathematical predictions from engineering formulas, not physical measurements.</footer>
    </div>
  );
}

export default function App() { return <LabProvider><Shell /></LabProvider>; }
