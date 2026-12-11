import { Card, NeedResult, Notice, StatusBadge, Warnings } from "../components/Common";
import { Apparatus } from "../components/Apparatus";
import { Info } from "../components/Info";
import { num } from "../format";
import { useLab } from "../store";

function Kpi({ label, value, unit, sub, tip }: { label: string; value: string; unit: string; sub?: string; tip: string }) {
  return (
    <div className="kpi">
      <div className="kpi-label">{label}<Info text={tip} /></div>
      <div className="kpi-value">{value}<span className="kpi-unit"> {unit}</span></div>
      {sub && <div className="kpi-sub">{sub}</div>}
    </div>
  );
}

export function Dashboard() {
  const { display } = useLab();
  return (
    <NeedResult>{(r) => {
      const s = r.summary;
      const worst = r.bernoulli.some((b) => b.status === "NOT VALID") ? "NOT VALID" : r.bernoulli.some((b) => b.status === "CAUTION") ? "CAUTION" : "OK";
      return (
        <>
          <div className="kpis">
            <Kpi label="Flow rate Q" value={num(s.flow_lpm, 3)} unit="L/min" sub={num(s.mass_flow_kg_s * 1000, 2) + " g/s mass flow"} tip="Volume flow set with the controls; mass flow = rho Q." />
            <Kpi label="Throat velocity" value={num(s.throat_velocity_m_s, 2)} unit="m/s" sub={num(s.velocity_ratio, 1) + "x the inlet velocity"} tip="Vt = Q / At by continuity." />
            <Kpi label="Pressure drop P1 to throat" value={num(s.delta_p_inlet_throat_actual_pa / 1000, 3)} unit="kPa" sub={num(s.head_difference_actual_m * 1000, 0) + " mm column difference"} tip="Actual pressure difference between tap P1 and the throat tap, losses included." />
            <Kpi label="Discharge coefficient Cd" value={num(s.cd, 3)} unit="" sub={"Cv = " + num(s.cv, 3)} tip="Cd = Q / Q_theoretical. For a Venturi Cv = Cd." />
            <Kpi label="Reynolds number (throat)" value={num(s.reynolds_throat, 0)} unit="" sub={s.regime_throat} tip="Re = rho V Dh / mu using the hydraulic diameter." />
            <Kpi label="Overall loss coefficient K" value={num(s.k_total, 3)} unit="" sub={"loss " + num(s.total_head_loss_m * 1000, 2) + " mm of fluid"} tip="Total head loss divided by the throat velocity head." />
          </div>
          <Card title="Venturi apparatus" right={<span className="muted">{r.geometry.label} &middot; {r.fluid.name} &middot; {num(r.fluid.temperature_c, 1)} &deg;C</span>}>
            <div className="scroll-x"><Apparatus result={r} colorMode={display.colorMode} viewMode={display.viewMode} animate={display.animate} /></div>
            <p className="muted small">Open the Apparatus page for the full-size view and the side/top view option.</p>
          </Card>
          <div className="grid2">
            <Card title="What is happening">{<ol className="story">{r.story.map((l, i) => <li key={i}>{l.replace(/^\d+\.\s*/, "")}</li>)}</ol>}</Card>
            <Card title="Bernoulli validity and warnings" right={<StatusBadge status={worst} />}>
              <ul className="plain">{r.bernoulli.map((b) => <li key={b.name}><StatusBadge status={b.status} /> {b.name}</li>)}</ul>
              <h3>Warnings</h3><Warnings items={r.warnings} />
            </Card>
          </div>
          <Notice />
        </>
      );
    }}</NeedResult>
  );
}
