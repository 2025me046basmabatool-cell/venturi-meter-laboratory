import { useState } from "react";
import { download } from "../api";
import { Card, NeedResult, Notice } from "../components/Common";
import { useLab } from "../store";

export function Reports() {
  const { runBody, readings, notify } = useLab();
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const go = async (key: string, path: string, body: unknown, name: string) => {
    setBusy(key); setMsg(null);
    try { await download(path, body, name); notify(name + " downloaded."); }
    catch (e) { setMsg((e as Error).message); } finally { setBusy(null); }
  };
  return (
    <NeedResult>{(r) => (
      <>
        <Card title="Reports and downloads">
          <p>Files are generated on the server from the <strong>current</strong> simulation: {r.geometry.label}, {r.fluid.name} at {r.fluid.temperature_c} &deg;C, {r.summary.flow_lpm.toFixed(3)} L/min.</p>
          <div className="report-grid">
            <div className="report">
              <h3>PDF report</h3>
              <p>Professionally formatted report: explanation, inputs and geometry, formulas, key results, P1&ndash;P7 tap table, Bernoulli validity, warnings, the four graphs{readings.length ? ", and your " + readings.length + " recorded readings with the calibration graph" : ""}.</p>
              <button className="primary" disabled={busy !== null} onClick={() => go("pdf", "/api/export/pdf", { run: runBody, readings: readings.map((x) => x.row) }, "venturi_report.pdf")}>
                {busy === "pdf" ? "Building PDF..." : "Download PDF report"}</button>
            </div>
            <div className="report">
              <h3>Current experiment (CSV)</h3>
              <p>Inputs, key results, tap table, Bernoulli checks and warnings. Opens in Excel.</p>
              <button disabled={busy !== null} onClick={() => go("csv", "/api/export/csv", runBody, "venturi_experiment.csv")}>{busy === "csv" ? "Preparing..." : "Download experiment CSV"}</button>
            </div>
            <div className="report">
              <h3>Recorded readings (CSV)</h3>
              <p>{readings.length} reading{readings.length === 1 ? "" : "s"} in the experiment history.</p>
              <button disabled={busy !== null || readings.length === 0} onClick={() => go("rd", "/api/export/readings-csv", { rows: readings.map((x) => x.row) }, "venturi_readings.csv")}>Download readings CSV</button>
            </div>
          </div>
          {msg && <p className="bad" role="alert">{msg}</p>}
        </Card>
        <Notice />
      </>
    )}</NeedResult>
  );
}
