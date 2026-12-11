import { Card, NeedResult, Notice } from "../components/Common";
import { Plot } from "../components/Plot";

const IDEAL = "#2e86c1", ACTUAL = "#c0392b";

export function Graphs() {
  return (
    <NeedResult>{(r) => {
      const p = r.profile, taps = r.taps;
      const x = p.x_m.map((v) => v * 1000), tx = taps.map((t) => t.x_m * 1000);
      const tapMarker = { color: "#111", size: 8, symbol: "diamond" as const };
      const names = taps.map((t) => t.name);
      const xaxis = { title: { text: "Axial distance from inlet face (mm)" }, gridcolor: "#e5e9ee" };
      const yfmt = { gridcolor: "#e5e9ee", zerolinecolor: "#9aa5b1" };
      return (
        <>
          <p className="muted">{r.geometry.label} Venturi &middot; {r.fluid.name} &middot; {r.summary.flow_lpm.toFixed(3)} L/min. Hover for exact values; use the toolbar to zoom or save a PNG. Graphs update with every control.</p>
          <div className="grid2">
            <Card><Plot title="Pressure distribution along the Venturi" data={[
              { x, y: p.pressure_ideal_gauge_pa.map((v) => v / 1000), type: "scatter", mode: "lines", name: "Ideal Bernoulli", line: { color: IDEAL, dash: "dash" } },
              { x, y: p.pressure_gauge_pa.map((v) => v / 1000), type: "scatter", mode: "lines", name: "With losses", line: { color: ACTUAL } },
              { x: tx, y: taps.map((t) => t.pressure_gauge_pa / 1000), type: "scatter", mode: "markers+text", text: names, textposition: "top center", name: "Taps P1-P7", marker: tapMarker },
            ]} layout={{ xaxis, yaxis: { ...yfmt, title: { text: "Gauge pressure (kPa)" } } }} /></Card>
            <Card><Plot title="Velocity distribution (V = Q/A)" data={[
              { x, y: p.velocity_m_s, type: "scatter", mode: "lines", name: "Velocity", line: { color: "#117a65" } },
              { x: tx, y: taps.map((t) => t.velocity_m_s), type: "scatter", mode: "markers+text", text: names, textposition: "top center", name: "Taps P1-P7", marker: tapMarker },
            ]} layout={{ xaxis, yaxis: { ...yfmt, title: { text: "Velocity (m/s)" } } }} /></Card>
            <Card><Plot title="Reynolds number distribution" data={[
              { x, y: p.reynolds, type: "scatter", mode: "lines", name: "Re", line: { color: "#8e44ad" } },
              { x: tx, y: taps.map((t) => t.reynolds), type: "scatter", mode: "markers+text", text: names, textposition: "top center", name: "Taps P1-P7", marker: tapMarker },
            ]} layout={{ xaxis, yaxis: { ...yfmt, title: { text: "Re (-)" } },
              shapes: [2300, 4000].map((v) => ({ type: "line" as const, xref: "paper" as const, x0: 0, x1: 1, y0: v, y1: v, line: { color: "#7f8c8d", dash: "dot" as const, width: 1 } })),
              annotations: [{ xref: "paper", x: 1, y: 2300, text: "2300", showarrow: false, yanchor: "bottom", xanchor: "right", font: { size: 10 } }, { xref: "paper", x: 1, y: 4000, text: "4000", showarrow: false, yanchor: "bottom", xanchor: "right", font: { size: 10 } }] }} /></Card>
            <Card><Plot title="Piezometer head at the seven taps" data={[
              { x: names, y: taps.map((t) => t.head_ideal_m * 1000), type: "bar", name: "Ideal Bernoulli", marker: { color: IDEAL } },
              { x: names, y: taps.map((t) => t.head_m * 1000), type: "bar", name: "With losses (actual)", marker: { color: ACTUAL } },
            ]} layout={{ barmode: "group", xaxis: { title: { text: "Tapping point" } }, yaxis: { ...yfmt, title: { text: r.fluid.is_liquid ? "Head (mm of " + r.fluid.name.toLowerCase() + ")" : "Pressure head (mm of air equivalent)" } } }} /></Card>
          </div>
          <Notice />
        </>
      );
    }}</NeedResult>
  );
}
