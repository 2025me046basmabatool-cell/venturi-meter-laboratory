import { memo, useEffect, useMemo, useRef, useState } from "react";
import { dimsText, interp, num, scaleColor } from "../format";
import type { ColorMode, Result, ViewMode } from "../types";

const W = 1100, H = 760, LEFT = 215, RIGHT = 175;
const LINES = [-0.75, -0.4, 0.0, 0.4, 0.75];     // lateral position of each streamline (fraction of half-height)
const PER_LINE = 8;
const LIQUID: Record<string, string> = { Water: "#3498db", Glycerin: "#e0a526" };

interface Props { result: Result; colorMode: ColorMode; viewMode: ViewMode; animate: boolean }

export function Apparatus({ result, colorMode, viewMode, animate }: Props) {
  const geo = result.geometry, profile = result.profile, taps = result.taps, fluid = result.fluid, summary = result.summary;
  const L = useMemo(() => {
    const extents = viewMode === "side" ? profile.extent_side_m : profile.extent_top_m;
    const wall = geo.wall_m, length = geo.total_length_m;
    const outerMax = Math.max(...extents) + 2 * wall;
    const lengthPx = Math.max(300, W - LEFT - RIGHT), sx = lengthPx / length;
    const sy = Math.min(sx, 120 / outerMax);
    const yc = H - 205;
    const tubeBase = yc - 0.5 * outerMax * sy - 28;
    const tubePx = Math.max(120, Math.floor(tubeBase - 55));
    return { extents, wall, length, outerMax, lengthPx, sx, sy, yc, tubeBase, tubePx, tubeTop: tubeBase - tubePx,
      flangeH: 1.7 * outerMax * sy, pipeH: 1.15 * outerMax * sy, px: (x: number) => LEFT + x * sx };
  }, [geo, profile, viewMode]);
  const { extents, wall, outerMax, lengthPx, sx, sy, yc, tubeBase, tubePx, tubeTop, flangeH, pipeH, px } = L;
  const xs = profile.x_m;

  // ---- colour field normalised 0..1 (blue = low velocity / high pressure, red = fast / low pressure)
  const field = useMemo(() => {
    const values = colorMode === "velocity" ? profile.velocity_m_s : profile.pressure_gauge_pa;
    const lo = Math.min(...values), hi = Math.max(...values);
    const t = values.map((v) => (hi > lo ? (colorMode === "velocity" ? (v - lo) / (hi - lo) : (hi - v) / (hi - lo)) : 0));
    return { t, lo, hi };
  }, [profile, colorMode]);
  const lowText = colorMode === "velocity" ? num(field.lo, 2) + " m/s" : num(field.hi / 1000, 2) + " kPa";
  const highText = colorMode === "velocity" ? num(field.hi, 2) + " m/s" : num(field.lo / 1000, 2) + " kPa";

  const upper = xs.map((x, i) => [px(x), yc - 0.5 * (extents[i] + 2 * wall) * sy]);
  const lower = xs.map((x, i) => [px(x), yc + 0.5 * (extents[i] + 2 * wall) * sy]);
  const innerTop = xs.map((x, i) => [px(x), yc - 0.5 * extents[i] * sy]);
  const innerBot = xs.map((x, i) => [px(x), yc + 0.5 * extents[i] * sy]);
  const pts = (a: number[][]) => a.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
  const clipId = "passage-" + (viewMode === "side" ? "s" : "t") + geo.shape;
  const isLiquid = fluid.is_liquid;
  const liquidColor = LIQUID[fluid.name] ?? "#3498db";
  const labelY = yc + flangeH / 2 + 34;
  const arrowY = labelY + 46;
  const tubeW = 15;
  const cross = geo.inlet_dims_m, throat = geo.throat_dims_m;
  const biggest = Math.max(...Object.values(cross)), cs = 120 / biggest;

  const csShape = (dims: Record<string, number>, stroke: string, fill: string) => {
    if (geo.shape === "circular") return <circle cx={105} cy={105} r={(dims.diameter * cs) / 2} stroke={stroke} fill={fill} strokeWidth={2} />;
    const w = geo.shape === "square" ? dims.side : dims.width, h = geo.shape === "square" ? dims.side : dims.height;
    return <rect x={105 - (w * cs) / 2} y={105 - (h * cs) / 2} width={w * cs} height={h * cs} stroke={stroke} fill={fill} strokeWidth={2} />;
  };

  const vRef = summary.throat_velocity_m_s * (result.flow_range.q_max_m3s / summary.flow_m3s);   // throat velocity at the top of the slider
  const description = geo.label + " Venturi, " + fluid.name + ", " + num(summary.flow_lpm, 2) + " L/min, throat velocity " + num(summary.throat_velocity_m_s, 2) + " m/s. Seven piezometer tubes show pressure heads.";

  return (
    <svg viewBox={"0 0 " + W + " " + H} className="apparatus" role="img" aria-label={description} preserveAspectRatio="xMidYMid meet">
      <title>{description}</title>
      <rect width={W} height={H} fill="#f4f7fa" />
      <defs><clipPath id={clipId}><polygon points={pts([...innerTop, ...innerBot.slice().reverse()])} /></clipPath></defs>

      {/* base plate, pipes, flanges */}
      <g stroke="#6c7a89" strokeWidth={1}>
        <rect x={LEFT - 150} y={yc + flangeH / 2 + 8} width={lengthPx + 300} height={12} fill="#c9cfd6" />
        <rect x={LEFT - 95} y={yc - pipeH / 2} width={95 - 16} height={pipeH} fill="#aab4be" />
        <rect x={LEFT + lengthPx + 16} y={yc - pipeH / 2} width={95 - 16} height={pipeH} fill="#aab4be" />
        {[LEFT - 16, LEFT + lengthPx].map((fx) => (
          <g key={fx}>
            <rect x={fx} y={yc - flangeH / 2} width={16} height={flangeH} fill="#8c969f" />
            {[-0.36, 0.36].map((b) => <circle key={b} cx={fx + 8} cy={yc + b * flangeH} r={3.5} fill="#4d5660" />)}
          </g>
        ))}
      </g>

      {/* outer wall and coloured passage */}
      <polygon points={pts([...upper, ...lower.slice().reverse()])} fill="#d9dee3" stroke="#4d5660" strokeWidth={1.5} />
      <g clipPath={"url(#" + clipId + ")"}>
        {xs.slice(0, -1).map((x, i) => (
          <rect key={i} x={px(x)} y={yc - outerMax * sy} width={px(xs[i + 1]) - px(x) + 1} height={2 * outerMax * sy} fill={scaleColor(field.t[i])} />
        ))}
      </g>
      <polyline points={pts(innerTop)} fill="none" stroke="#2c3e50" strokeWidth={1.5} />
      <polyline points={pts(innerBot)} fill="none" stroke="#2c3e50" strokeWidth={1.5} />

      {/* streamlines */}
      {LINES.map((f) => (
        <polyline key={f} fill="none" stroke="rgba(255,255,255,0.67)" strokeWidth={1.2}
          points={pts(xs.map((x, i) => [px(x), yc + f * 0.5 * extents[i] * sy]))} />
      ))}
      <Particles xs={xs} v={profile.velocity_m_s} extents={extents} px={px} sx={sx} sy={sy} yc={yc} length={geo.total_length_m}
        animate={animate} vRef={vRef} />

      {/* piezometer board */}
      <PiezometerBoard result={result} px={px} yc={yc} sy={sy} wall={wall} extents={extents} tubeBase={tubeBase} tubePx={tubePx}
        tubeTop={tubeTop} tubeW={tubeW} isLiquid={isLiquid} liquidColor={liquidColor} />

      {/* section labels, angles, flow arrow */}
      <g fontSize={11} fontFamily="Arial, sans-serif" fill="#2c3e50" textAnchor="middle">
        {geo.sections.map((s) => {
          const a = px(s.x_start_m), b = px(s.x_end_m);
          let name = s.name;
          if (name === "Converging") name += " " + geo.angle_converging_deg.toFixed(0) + "\u00b0";
          if (name === "Diverging") name += " " + geo.angle_diverging_deg.toFixed(0) + "\u00b0";
          return (
            <g key={s.name}>
              <line x1={a} x2={a} y1={yc + 0.5 * outerMax * sy + 4} y2={labelY + 30} stroke="#95a5a6" strokeDasharray="4 3" />
              <text x={(a + b) / 2} y={labelY + 11}>{name}</text>
              <text x={(a + b) / 2} y={labelY + 25}>{((s.x_end_m - s.x_start_m) * 1000).toFixed(2)} mm</text>
            </g>
          );
        })}
        <line x1={px(L.length)} x2={px(L.length)} y1={yc + 0.5 * outerMax * sy + 4} y2={labelY + 30} stroke="#95a5a6" strokeDasharray="4 3" />
      </g>
      <g stroke="#1f3b57" strokeWidth={2}>
        <line x1={px(0)} x2={px(L.length)} y1={arrowY} y2={arrowY} />
        <line x1={px(L.length)} x2={px(L.length) - 9} y1={arrowY} y2={arrowY - 5} />
        <line x1={px(L.length)} x2={px(L.length) - 9} y1={arrowY} y2={arrowY + 5} />
      </g>
      <text x={px(0)} y={arrowY - 7} fontSize={11} fontWeight="bold" fontFamily="Arial" fill="#1f3b57">Flow direction &#8594; (total length {(L.length * 1000).toFixed(2)} mm)</text>

      {/* cross-section insets */}
      <g fontFamily="Arial" fontSize={11}>
        <text x={16} y={24} fontWeight="bold" fill="#1f3b57">Cross-section (to scale)</text>
        {csShape(cross, "#34495e", "#d6eaf8")}
        {csShape(throat, "#c0392b", "#f5b7b1")}
        <text x={16} y={190} fill="#34495e">Inlet:  {dimsText(cross)}</text>
        <text x={16} y={206} fill="#c0392b">Throat: {dimsText(throat)}</text>
        <text x={16} y={224} fill="#34495e">Area ratio At/A1 = {(geo.throat_area_m2 / geo.inlet_area_m2).toFixed(3)}</text>
        <text x={16} y={240} fill="#34495e">A1 = {(geo.inlet_area_m2 * 1e6).toFixed(1)} mm&sup2;</text>
        <text x={16} y={256} fill="#34495e">At = {(geo.throat_area_m2 * 1e6).toFixed(1)} mm&sup2;</text>
        <text x={16} y={274} fill="#34495e">Dh {(summary.dh_inlet_m * 1000).toFixed(1)} / {(summary.dh_throat_m * 1000).toFixed(1)} mm</text>
        {geo.shape === "rectangular" && <text x={16} y={292} fill="#34495e">View: {viewMode === "side" ? "side (height)" : "top (width)"}</text>}
      </g>

      {/* colour bar legend */}
      <g fontFamily="Arial" fontSize={11} fill="#34495e">
        <text x={W - RIGHT + 16} y={24} fontWeight="bold" fill="#1f3b57">Colour = {colorMode}</text>
        {Array.from({ length: 70 }, (_, i) => <rect key={i} x={W - RIGHT + 20} y={40 + i * 2} width={18} height={2} fill={scaleColor(1 - i / 70)} />)}
        <text x={W - RIGHT + 44} y={50}>{highText}</text>
        <text x={W - RIGHT + 44} y={180}>{lowText}</text>
        <text x={W - RIGHT + 16} y={202}>(red = fast / low pressure)</text>
        <text x={W - RIGHT + 16} y={236}>Tubes:</text>
        <line x1={W - RIGHT + 20} x2={W - RIGHT + 38} y1={250} y2={250} stroke="#e74c3c" strokeWidth={2.5} />
        <text x={W - RIGHT + 44} y={254}>ideal Bernoulli</text>
        <rect x={W - RIGHT + 20} y={262} width={18} height={9} fill={liquidColor} />
        <text x={W - RIGHT + 44} y={271}>actual column</text>
        <text x={W - RIGHT + 16} y={304}>Particle speed is scaled</text>
        <text x={W - RIGHT + 16} y={318}>to the calculated local</text>
        <text x={W - RIGHT + 16} y={332}>velocity (relative to</text>
        <text x={W - RIGHT + 16} y={346}>the top of the slider).</text>
      </g>
    </svg>
  );
}

// ---- moving particles: own component so only this layer re-renders every frame ------------------
const Particles = memo(function Particles(p: { xs: number[]; v: number[]; extents: number[]; px: (x: number) => number; sx: number; sy: number; yc: number; length: number; animate: boolean; vRef: number }) {
  const [, setTick] = useState(0);
  const pos = useRef<number[][]>([]);
  const reduced = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const live = useRef(p); live.current = p;
  const vmax = Math.max(...p.v);

  if (pos.current.length !== LINES.length) {
    pos.current = LINES.map((_, i) => Array.from({ length: PER_LINE }, (_, k) => ((k / PER_LINE) * p.length + (i * p.length) / (PER_LINE * LINES.length)) % p.length));
  }
  useEffect(() => {
    if (!p.animate || reduced) return;
    let raf = 0, last = performance.now();
    const frame = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000); last = now;
      const c = live.current;
      for (const row of pos.current) for (let k = 0; k < row.length; k++) {
        const vLocal = interp(row[k], c.xs, c.v);
        const speedPx = 20 + 280 * Math.min(1.5, vLocal / c.vRef);    // px per second, follows the calculated velocity
        row[k] += (speedPx * dt) / c.sx;
        if (row[k] > c.length) row[k] -= c.length;
      }
      setTick((t) => (t + 1) % 1e9);
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [p.animate, reduced]);

  return (
    <g>
      {LINES.map((f, li) => pos.current[li].map((x, k) => {
        const e = interp(x, p.xs, p.extents), cx = p.px(x), cy = p.yc + f * 0.5 * e * p.sy;
        const tail = 3 + (14 * interp(x, p.xs, p.v)) / vmax;
        return (
          <g key={li + "-" + k}>
            <line x1={cx - tail} x2={cx} y1={cy} y2={cy} stroke="rgba(20,30,50,0.75)" strokeWidth={1.6} />
            <circle cx={cx} cy={cy} r={2.6} fill="#fff" stroke="#1b2631" strokeWidth={1} />
          </g>
        );
      }))}
    </g>
  );
});

// ---- piezometer board: seven individual tubes ---------------------------------------------------
function PiezometerBoard(p: { result: Result; px: (x: number) => number; yc: number; sy: number; wall: number; extents: number[]; tubeBase: number; tubePx: number; tubeTop: number; tubeW: number; isLiquid: boolean; liquidColor: string }) {
  const { result, px, yc, sy, wall, extents, tubeBase, tubePx, tubeTop, tubeW, isLiquid, liquidColor } = p;
  const { taps, geometry: geo, profile } = result;
  const first = px(taps[0].x_m), last = px(taps[taps.length - 1].x_m);
  const boardLeft = first - 30, boardRight = boardLeft + (last - first) + 90;
  const tubeMm = geo.tube_length_m * 1000;
  const grid = [];
  for (let mm = 0; mm <= tubeMm + 0.01; mm += 10) {
    const y = tubeBase - (tubePx * mm) / tubeMm, major = Math.abs(mm / 50 - Math.round(mm / 50)) < 1e-6;
    grid.push(<line key={mm} x1={boardLeft} x2={boardRight} y1={y} y2={y} stroke={major ? "#b0b7bf" : "#e3e7ea"} />);
    if (major) grid.push(<text key={"t" + mm} x={boardLeft - 4} y={y + 4} fontSize={11} textAnchor="end" fill="#34495e" fontFamily="Arial">{mm.toFixed(0)}</text>);
  }
  return (
    <g fontFamily="Arial">
      <rect x={boardLeft} y={tubeTop - 36} width={boardRight - boardLeft} height={tubePx + 48} fill="#fff" stroke="#7f8c8d" />
      {grid}
      <text x={boardLeft - 4} y={tubeTop - 22} fontSize={11} textAnchor="end" fill="#34495e">mm</text>
      {taps.map((tap) => {
        const tx = px(tap.x_m), e = interp(tap.x_m, profile.x_m, extents), wallY = yc - 0.5 * (e + 2 * wall) * sy;
        const col = tap.piezometer_column_m;
        let label = "", color = "#1f3b57";
        if (isLiquid && col !== null) { label = (tap.head_m * 1000).toFixed(0) + " mm"; if (tap.head_m > geo.tube_length_m) { label = "overflow"; color = "#c0392b"; } }
        else if (isLiquid) { label = "sub-atm"; color = "#c0392b"; }
        else label = (tap.pressure_gauge_pa / 1000).toFixed(2) + " kPa";
        const colPx = col !== null ? (tubePx * col) / geo.tube_length_m : 0;
        const idealPx = (tubePx * tap.head_ideal_m) / geo.tube_length_m;
        return (
          <g key={tap.name}>
            <title>{tap.name + " (" + tap.description + "): P = " + (tap.pressure_gauge_pa / 1000).toFixed(3) + " kPa gauge, head " + (tap.head_m * 1000).toFixed(1) + " mm, ideal head " + (tap.head_ideal_m * 1000).toFixed(1) + " mm"}</title>
            <line x1={tx} x2={tx} y1={wallY} y2={tubeBase} stroke="#2c3e50" />
            <circle cx={tx} cy={wallY} r={3.5} fill="#c0392b" stroke="#2c3e50" />
            <rect x={tx - tubeW / 2} y={tubeTop} width={tubeW} height={tubePx} fill="#fbfcfc" stroke="#2c3e50" />
            {isLiquid && col !== null && <rect x={tx - tubeW / 2 + 1} y={tubeBase - colPx} width={tubeW - 2} height={colPx} fill={liquidColor} />}
            {isLiquid && idealPx >= 0 && idealPx <= tubePx && <line x1={tx - tubeW / 2 - 3} x2={tx + tubeW / 2 + 3} y1={tubeBase - idealPx} y2={tubeBase - idealPx} stroke="#e74c3c" strokeWidth={2.5} />}
            <text x={tx} y={tubeTop - 21} textAnchor="middle" fontSize={12} fontWeight="bold" fill="#1f3b57">{tap.name}</text>
            <text x={tx} y={tubeTop - 8} textAnchor="middle" fontSize={11} fill={color}>{label}</text>
          </g>
        );
      })}
    </g>
  );
}
