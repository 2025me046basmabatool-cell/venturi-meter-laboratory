import { Apparatus } from "../components/Apparatus";
import { Card, NeedResult, Notice } from "../components/Common";
import { useLab } from "../store";

export function ApparatusPage() {
  const { display, setDisplay } = useLab();
  return (
    <NeedResult>{(r) => (
      <>
        <Card title="Interactive Venturi apparatus">
          <div className="toolbar">
            <label>Colour by
              <select value={display.colorMode} onChange={(e) => setDisplay({ colorMode: e.target.value as "velocity" | "pressure" })}>
                <option value="velocity">Velocity</option><option value="pressure">Pressure</option>
              </select>
            </label>
            {r.geometry.shape === "rectangular" && (
              <label>View
                <select value={display.viewMode} onChange={(e) => setDisplay({ viewMode: e.target.value as "side" | "top" })}>
                  <option value="side">Side view (height)</option><option value="top">Top view (width)</option>
                </select>
              </label>
            )}
            <label className="check"><input type="checkbox" checked={display.animate} onChange={(e) => setDisplay({ animate: e.target.checked })} /> Animate flow</label>
          </div>
          <div className="scroll-x"><Apparatus result={r} colorMode={display.colorMode} viewMode={display.viewMode} animate={display.animate} /></div>
          <p className="muted small">Particle speed follows the calculated local velocity V = Q/A (fastest in the throat) and is scaled so it stays visible.
            The red tick on each tube is the ideal Bernoulli level; the coloured column is the actual level including losses.</p>
        </Card>
        <Card title="What is happening"><ol className="story">{r.story.map((l, i) => <li key={i}>{l.replace(/^\d+\.\s*/, "")}</li>)}</ol></Card>
        <Notice />
      </>
    )}</NeedResult>
  );
}
