import { useState } from "react";
import { download, predictFlow } from "../api";
import { Card, NeedResult, Notice } from "../components/Common";
import { Plot } from "../components/Plot";
import { slopeThroughOrigin, num } from "../format";
import { useLab } from "../store";
import type { Prediction } from "../types";

export function Lab() {
  const lab = useLab();
  const { readings, runBody, result } = lab;
  const [h1, setH1] = useState("150"), [h4, setH4] = useState("20"), [cd, setCd] = useState("0.95");
  const [pred, setPred] = useState<Prediction | null>(null), [err, setErr] = useState<string | null>(null), [busy, setBusy] = useState(false);

  const fill = () => {
    if (!result) return;
    setH1((result.taps[0].head_m * 1000).toFixed(1));
    setH4((Math.min(...result.taps.map((t) => t.head_m)) * 1000).toFixed(1));
    if (result.summary.cd !== null) setCd(result.summary.cd.toFixed(3));
  };
  const predict = async () => {
    setErr(null); setBusy(true);
    try { setPred(await predictFlow({ ...runBody, h1_mm: parseFloat(h1), h4_mm: parseFloat(h4), cd: parseFloat(cd) })); }
    catch (e) { setErr((e as Error).message); setPred(null); } finally { setBusy(false); }
  };
  const exportReadings = async () => {
    try { await download("/api/export/readings-csv", { rows: readings.map((r) => r.row) }, "venturi_readings.csv"); lab.notify("Readings CSV downloaded."); }
    catch (e) { lab.notify((e as Error).message); }
  };

  const pts = readings.filter((r) => r.point).map((r) => r.point!);
  const xs = pts.map((p) => p.sqrt_dh), ys = pts.map((p) => p.q_lpm);
  const slope = slopeThroughOrigin(xs, ys);
  const xmax = xs.length ? Math.max(...xs) * 1.1 : 1;
  const columns = readings[0]?.columns ?? ["Time", "Shape", "Fluid", "T [C]", "Q [L/min]", "h1 [mm]", "h throat [mm]", "dh [mm]", "Q theory [L/min]", "Cd", "Mass flow [g/s]", "Re throat"];

  return (
    <NeedResult>{() => (
      <>
        <Card title="Flow-rate prediction from two piezometer readings (the real-lab method)">
          <p className="muted">Q = Cd &middot; A<sub>t</sub> &middot; &radic;( 2g (h1 &minus; h4) / (1 &minus; (A<sub>t</sub>/A<sub>1</sub>)&sup2;) ). Uses the geometry and fluid chosen in the controls.</p>
          <div className="form-row">
            <label>Inlet column h1 (mm)<input type="number" min={0} step="any" value={h1} onChange={(e) => setH1(e.target.value)} /></label>
            <label>Throat column h4 (mm)<input type="number" min={0} step="any" value={h4} onChange={(e) => setH4(e.target.value)} /></label>
            <label>Cd<input type="number" min={0.06} max={1.5} step="0.001" value={cd} onChange={(e) => setCd(e.target.value)} /></label>
            <button type="button" onClick={fill}>Use current model values</button>
            <button type="button" className="primary" onClick={predict} disabled={busy}>Predict Q</button>
          </div>
          <div aria-live="polite" className="pred">
            {err && <p className="bad" role="alert">{err}</p>}
            {pred && !pred.valid && <p className="bad">{pred.message}</p>}
            {pred?.valid && <p><strong>Predicted Q = {num(pred.q_lpm!, 3)} L/min</strong> ({num(pred.q_m3s!, 3)} m&sup3;/s), mass flow = {num(pred.mass_flow_g_s!, 2)} g/s (density {num(pred.density_kg_m3!, 1)} kg/m&sup3;).</p>}
          </div>
        </Card>

        <Card title="Experiment history" right={
          <div className="btn-row">
            <button type="button" className="primary" onClick={lab.record} disabled={lab.busy === "record"}>Record reading</button>
            <button type="button" onClick={exportReadings} disabled={!readings.length}>Export CSV</button>
            <button type="button" onClick={lab.clearReadings} disabled={!readings.length}>Clear all</button>
          </div>}>
          {readings.length === 0 ? <p className="muted">No readings yet. Set the controls, then press <strong>Record reading</strong> to add a row.</p> : (
            <div className="table-wrap"><table className="data tight">
              <thead><tr><th>#</th>{columns.map((c) => <th key={c}>{c}</th>)}<th><span className="sr-only">Delete</span></th></tr></thead>
              <tbody>{readings.map((r, i) => (
                <tr key={r.id}><td>{i + 1}</td>{r.row.map((c, j) => <td key={j} className={j > 3 ? "num" : ""}>{c}</td>)}
                  <td><button type="button" className="link" onClick={() => lab.removeReading(r.id)} aria-label={"Delete reading " + (i + 1)}>&times;</button></td></tr>
              ))}</tbody>
            </table></div>
          )}
          <p className="muted small">Readings are kept in this browser only. Each is a model prediction, not a measurement.</p>
        </Card>

        <Card title="Calibration: Q versus &radic;(differential head)" right={slope !== null ? <span className="muted small">best-fit slope {slope.toFixed(3)} L/min per &radic;mm</span> : undefined}>
          {pts.length === 0 ? <p className="muted">Record at least two readings at different flow rates to see the straight line through the origin that a Venturi gives.</p> : (
            <Plot title="Calibration: Q against sqrt(dh)" height={360} data={[
              { x: xs, y: ys, type: "scatter", mode: "markers", name: "Recorded readings", text: pts.map((p) => p.label), marker: { color: "#c0392b", size: 9 } },
              ...(slope !== null ? [{ x: [0, xmax], y: [0, slope * xmax], type: "scatter" as const, mode: "lines" as const, name: "Best fit through origin (slope " + slope.toFixed(3) + ")", line: { color: "#2e86c1" } }] : []),
            ]} layout={{ xaxis: { title: { text: "sqrt(dh)  [sqrt(mm)]" }, rangemode: "tozero", gridcolor: "#e5e9ee" }, yaxis: { title: { text: "Q [L/min]" }, rangemode: "tozero", gridcolor: "#e5e9ee" } }} />
          )}
        </Card>
        <Notice />
      </>
    )}</NeedResult>
  );
}
