import type { ReactNode } from "react";
import { useLab } from "../store";

export function Card({ title, children, className = "", right }: { title?: ReactNode; children: ReactNode; className?: string; right?: ReactNode }) {
  return (
    <section className={"card " + className}>
      {(title || right) && <header className="card-head"><h2>{title}</h2>{right}</header>}
      {children}
    </section>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const cls = status === "OK" ? "ok" : status === "CAUTION" ? "caution" : "bad";
  const icon = status === "OK" ? "\u2713" : status === "CAUTION" ? "!" : "\u2715";
  return <span className={"badge " + cls}><span aria-hidden="true">{icon}</span> {status}</span>;
}

export function Warnings({ items }: { items: string[] }) {
  if (!items.length) return <p className="muted">No warnings for this run.</p>;
  return <ul className="warnings">{items.map((w, i) => <li key={i}>{w}</li>)}</ul>;
}

export function Notice() {
  return <p className="notice"><strong>Model prediction, not a measurement.</strong> Every value on this site is calculated from engineering formulas; none is a physical measurement.</p>;
}

/** Shows a skeleton / error banner when there is no result yet. */
export function NeedResult({ children }: { children: (r: NonNullable<ReturnType<typeof useLab>["result"]>) => ReactNode }) {
  const { result, error, fatal, loading } = useLab();
  if (fatal) return <div className="card error-card" role="alert"><h2>Cannot start</h2><p>{fatal}</p><button onClick={() => location.reload()}>Retry</button></div>;
  if (!result) return <div className="card" aria-busy="true">{error ? <p role="alert" className="bad">{error}</p> : <p>{loading ? "Calculating..." : "Loading the laboratory..."}</p>}</div>;
  return <>{children(result)}</>;
}
