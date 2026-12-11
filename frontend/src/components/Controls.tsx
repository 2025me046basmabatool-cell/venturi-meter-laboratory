import { SLIDER_STEPS, useLab } from "../store";
import { dimsText, num } from "../format";
import { Info } from "./Info";
import type { Shape } from "../types";

const SHAPE_ORDER: Shape[] = ["circular", "rectangular", "square"];

export function Controls() {
  const lab = useLab();
  const { config, controls, range, display } = lab;
  if (!config) return <div className="card">Loading controls...</div>;
  const fluid = config.fluids[controls.fluid];
  const step = range ? Math.min(SLIDER_STEPS, Math.max(1, Math.round((controls.flow_lpm / range.q_max_lpm) * SLIDER_STEPS))) : 1;
  const over = range ? controls.flow_lpm > range.q_max_lpm * (1 + 1e-9) : false;
  const entry = config.shapes[controls.shape];
  const inlet = Object.fromEntries(Object.entries(entry.inlet_mm).map(([k, v]) => [k, v / 1000]));
  const throat = Object.fromEntries(Object.entries(entry.throat_mm).map(([k, v]) => [k, v / 1000]));
  const tempOut = controls.temperature_c < fluid.t_min || controls.temperature_c > fluid.t_max;

  return (
    <form className="controls" onSubmit={(e) => e.preventDefault()} aria-label="Simulation controls">
      <fieldset>
        <legend>1. Venturi geometry <Info text="Three interchangeable modules with equal inlet area. Dimensions are inner flow dimensions from the drawings." /></legend>
        <div className="seg" role="radiogroup" aria-label="Geometry">
          {SHAPE_ORDER.map((s) => (
            <button key={s} type="button" role="radio" aria-checked={controls.shape === s}
              className={controls.shape === s ? "on" : ""} onClick={() => lab.setBase({ shape: s })}>{config.shapes[s].label}</button>
          ))}
        </div>
        <p className="hint">Inlet {dimsText(inlet)}<br />Throat {dimsText(throat)}</p>
      </fieldset>

      <fieldset>
        <legend>2. Fluid and temperature</legend>
        <label>Fluid
          <select value={controls.fluid} onChange={(e) => lab.setBase({ fluid: e.target.value })}>
            {Object.keys(config.fluids).map((f) => <option key={f}>{f}</option>)}
          </select>
        </label>
        <label>Temperature (&deg;C)
          <input type="number" step="0.5" min={-50} max={300} value={Number.isFinite(controls.temperature_c) ? controls.temperature_c : ""}
            onChange={(e) => { const v = parseFloat(e.target.value); if (Number.isFinite(v)) lab.setBase({ temperature_c: v }); }} />
        </label>
        <p className={"hint" + (tempOut ? " bad" : "")}>
          {controls.fluid} property tables cover {fluid.t_min} to {fluid.t_max} &deg;C; the model never extrapolates.
          {controls.fluid === "Glycerin" && " Viscosity of glycerin varies strongly with temperature and water content."}
        </p>
      </fieldset>

      <fieldset>
        <legend>3. Flow rate Q <Info text="The slider spans 0 to the recommended maximum for this shape and fluid (liquid columns stay on the 300 mm tubes; air stays below Mach 0.3). You may type a larger value up to 10 times the maximum." /></legend>
        <input type="range" min={1} max={SLIDER_STEPS} value={step} aria-label="Flow rate slider"
          onChange={(e) => lab.setSliderStep(parseInt(e.target.value, 10))} />
        <label>Flow rate (L/min)
          <input type="number" min={0} step="any" value={Number.isFinite(controls.flow_lpm) ? Number(controls.flow_lpm.toPrecision(5)) : ""}
            onChange={(e) => { const v = parseFloat(e.target.value); lab.setFlow(Number.isFinite(v) ? v : NaN); }} />
        </label>
        <p className="hint">{num(controls.flow_lpm / 60000, 3)} m&sup3;/s{range && <> &middot; slider range 0 to {num(range.q_max_lpm, 2)} L/min</>}</p>
        {over && <p className="hint warn">Above the recommended range: columns may overflow the tubes or the throat Mach number may exceed 0.3.</p>}
        {!(controls.flow_lpm > 0) && <p className="hint bad">Flow rate must be greater than zero.</p>}
      </fieldset>

      <fieldset>
        <legend>4. Inlet pressure (gauge) <Info text="Automatic mode picks the inlet pressure so the lowest piezometer column is 20 mm of liquid (100 Pa for gases). Manual mode lets you set it; low values can make taps sub-atmospheric." /></legend>
        <label className="check"><input type="checkbox" checked={controls.auto} onChange={(e) => lab.setAuto(e.target.checked)} /> Automatic</label>
        <label>Manual inlet pressure (kPa gauge)
          <input type="number" step="0.1" min={-101.3} max={1000} disabled={controls.auto} value={Number.isFinite(controls.inlet_kpa) ? controls.inlet_kpa : ""}
            onChange={(e) => { const v = parseFloat(e.target.value); if (Number.isFinite(v)) lab.setInletKpa(v); }} />
        </label>
      </fieldset>

      <fieldset>
        <legend>5. Display</legend>
        <label>Colour by
          <select value={display.colorMode} onChange={(e) => lab.setDisplay({ colorMode: e.target.value as "velocity" | "pressure" })}>
            <option value="velocity">Velocity</option><option value="pressure">Pressure</option>
          </select>
        </label>
        <label className="check"><input type="checkbox" checked={display.animate} onChange={(e) => lab.setDisplay({ animate: e.target.checked })} /> Animate flow</label>
      </fieldset>

      <div className="actions">
        <button type="button" className="primary" onClick={lab.record} disabled={lab.busy === "record" || !lab.result}>Record reading</button>
        <button type="button" onClick={lab.reset}>Reset simulation</button>
      </div>
    </form>
  );
}
