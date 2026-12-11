import { Card, NeedResult, Notice, StatusBadge, Warnings } from "../components/Common";
import { Info } from "../components/Info";

export function Results() {
  return (
    <NeedResult>{(r) => (
      <>
        <Card title="Key results" right={<span className="muted small">SI units. Press (i) for an explanation.</span>}>
          <div className="table-wrap"><table className="data">
            <thead><tr><th>Quantity</th><th className="num">Value</th><th>Unit</th></tr></thead>
            <tbody>{r.key_results.map((k) => (
              <tr key={k.label}><td>{k.label}<Info text={k.explanation} label={"Explain " + k.label} /></td><td className="num">{k.value}</td><td>{k.unit}</td></tr>
            ))}</tbody>
          </table></div>
        </Card>

        <Card title="Tapping points P1 to P7" right={<span className="muted small">Ideal = Bernoulli with no losses; actual = with friction and cone losses.</span>}>
          <div className="table-wrap"><table className="data tight">
            <thead><tr>{r.tap_headers.map((h) => <th key={h.label}>{h.label}<Info text={h.explanation} label={"Explain " + h.label} /></th>)}</tr></thead>
            <tbody>{r.tap_rows.map((row) => <tr key={row[0]}>{row.map((c, i) => <td key={i} className={i > 1 && i !== 7 && i !== 15 ? "num" : ""}>{c}</td>)}</tr>)}</tbody>
          </table></div>
        </Card>

        <div className="grid2">
          <Card title="Is Bernoulli's equation valid here?">
            <div className="table-wrap"><table className="data">
              <thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead>
              <tbody>{r.bernoulli.map((b) => <tr key={b.name}><td>{b.name}</td><td><StatusBadge status={b.status} /></td><td>{b.detail}</td></tr>)}</tbody>
            </table></div>
          </Card>
          <Card title="Engineering warnings"><Warnings items={r.warnings} /></Card>
        </div>

        <Card title="Loss breakdown by section">
          <div className="table-wrap"><table className="data">
            <thead><tr><th>Section</th><th className="num">Head loss (mm of fluid)</th><th className="num">K (throat velocity head)</th></tr></thead>
            <tbody>{r.loss_sections.map((s) => <tr key={s.name}><td>{s.name}</td><td className="num">{(s.head_loss_m * 1000).toFixed(3)}</td><td className="num">{s.K === null ? "friction (Darcy)" : s.K.toFixed(4)}</td></tr>)}</tbody>
          </table></div>
        </Card>

        <Card title="Geometry and operating conditions (inputs)">
          <div className="table-wrap"><table className="data">
            <thead><tr><th>Quantity</th><th>Value</th><th>Unit</th></tr></thead>
            <tbody>{r.input_rows.map((k) => <tr key={k.label}><td>{k.label}</td><td>{k.value}</td><td>{k.unit}</td></tr>)}</tbody>
          </table></div>
        </Card>
        <Notice />
      </>
    )}</NeedResult>
  );
}
