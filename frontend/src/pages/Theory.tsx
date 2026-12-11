import { useEffect, useState } from "react";
import { getTheory } from "../api";
import { Card, Notice } from "../components/Common";
import { dimsText } from "../format";
import { useLab } from "../store";

export function Theory() {
  const { config } = useLab();
  const [t, setT] = useState<{ formulas: { name: string; formula: string }[]; limits: string[] } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { getTheory().then(setT).catch((e) => setErr(e.message)); }, []);
  return (
    <>
      <Card title="How to use the laboratory">
        <ol className="story">
          <li>Choose a geometry (circular, rectangular or square), a fluid and a temperature in the control panel.</li>
          <li>Move the flow slider or type a flow rate. Everything recalculates immediately: apparatus, tubes, results and graphs.</li>
          <li>Leave the inlet pressure on <em>Automatic</em> (lowest column 20 mm) or switch to <em>Manual</em> to set it yourself.</li>
          <li>Press <em>Record reading</em> to build an experiment history, then see the calibration graph in the Lab page.</li>
          <li>Download a PDF or CSV from the Reports page.</li>
        </ol>
      </Card>
      <Card title="What a Venturi meter does">
        <p>A Venturi meter narrows the pipe to a throat. By continuity the velocity rises, so by Bernoulli the pressure falls. The pressure difference between inlet and throat, read on piezometer tubes, gives the flow rate. In the diverging cone the flow slows again and part of the pressure recovers; friction and eddies mean the recovery is never complete. The discharge coefficient Cd measures how far the real meter departs from the ideal one.</p>
      </Card>
      <Card title="Formulas used">
        {err && <p className="bad">{err}</p>}
        <div className="table-wrap"><table className="data"><thead><tr><th>Quantity</th><th>Formula</th></tr></thead>
          <tbody>{t?.formulas.map((f) => <tr key={f.name}><td>{f.name}</td><td className="mono">{f.formula}</td></tr>)}</tbody></table></div>
      </Card>
      {config && (
        <Card title="Dimensions (inner flow dimensions, mm)">
          <div className="table-wrap"><table className="data"><thead><tr><th></th><th>Inlet / outlet</th><th>Throat</th><th>Wall (drawing only)</th></tr></thead>
            <tbody>{Object.entries(config.shapes).map(([k, s]) => (
              <tr key={k}><td>{s.label}</td><td>{dimsText(Object.fromEntries(Object.entries(s.inlet_mm).map(([a, b]) => [a, b / 1000])))}</td>
                <td>{dimsText(Object.fromEntries(Object.entries(s.throat_mm).map(([a, b]) => [a, b / 1000])))}</td><td>{s.wall_mm}</td></tr>
            ))}</tbody></table></div>
          <p className="muted small">Section lengths: inlet {config.lengths_mm.inlet}, converging {config.lengths_mm.converging}, throat {config.lengths_mm.throat}, diverging {config.lengths_mm.diverging}, outlet {config.lengths_mm.outlet} mm.
            Tapping points: {config.taps.map((x) => x.name + " at " + x.x_mm + " mm").join(", ")}.</p>
        </Card>
      )}
      <Card title="Limits of the model">
        <ul className="plain">{t?.limits.map((l, i) => <li key={i}>{l}</li>)}</ul>
        <h3>Glossary</h3>
        <dl className="glossary">
          <dt>Piezometer</dt><dd>A vertical tube connected to a tapping hole; the liquid column height shows the local pressure head.</dd>
          <dt>Hydraulic diameter</dt><dd>Dh = 4A/P: the equivalent diameter used for Reynolds number and friction in non-circular passages.</dd>
          <dt>Cd and Cv</dt><dd>Real flow over ideal flow. Because the Venturi jet fills the throat, Cv equals Cd.</dd>
          <dt>Gauge pressure</dt><dd>Pressure above atmospheric (101.325 kPa).</dd>
        </dl>
      </Card>
      <Notice />
    </>
  );
}
