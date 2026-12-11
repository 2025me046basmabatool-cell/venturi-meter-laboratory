export function num(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "-";
  if (Math.abs(value) >= 1e6 || (value !== 0 && Math.abs(value) < 1e-3)) return value.toExponential(digits);
  return value.toFixed(digits);
}

/** HSV (h,s,v in 0..1) to a CSS rgb() string. Same colour scale as the desktop app: blue (0) ... red (1). */
export function scaleColor(t: number): string {
  const x = Math.min(Math.max(t, 0), 1);
  const h = (1 - x) * 0.66, s = 0.8, v = 0.95;
  const i = Math.floor(h * 6), f = h * 6 - i, p = v * (1 - s), q = v * (1 - f * s), u = v * (1 - (1 - f) * s);
  const [r, g, b] = [[v, u, p], [q, v, p], [p, v, u], [p, q, v], [u, p, v], [v, p, q]][((i % 6) + 6) % 6];
  return "rgb(" + Math.round(r * 255) + "," + Math.round(g * 255) + "," + Math.round(b * 255) + ")";
}

export function interp(x: number, xs: number[], ys: number[]): number {
  if (x <= xs[0]) return ys[0];
  if (x >= xs[xs.length - 1]) return ys[ys.length - 1];
  let lo = 0, hi = xs.length - 1;
  while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (xs[mid] <= x) lo = mid; else hi = mid; }
  return ys[lo] + ((ys[hi] - ys[lo]) * (x - xs[lo])) / (xs[hi] - xs[lo]);
}

export function dimsText(dims: Record<string, number>): string {
  if ("diameter" in dims) return "dia " + (dims.diameter * 1000).toFixed(2) + " mm";
  if ("side" in dims) return (dims.side * 1000).toFixed(2) + " x " + (dims.side * 1000).toFixed(2) + " mm";
  return (dims.width * 1000).toFixed(2) + " x " + (dims.height * 1000).toFixed(2) + " mm";
}

/** Least-squares line through the origin: slope = sum(xy)/sum(xx). Same as the desktop calibration graph. */
export function slopeThroughOrigin(xs: number[], ys: number[]): number | null {
  const sxx = xs.reduce((a, x) => a + x * x, 0);
  return sxx > 0 ? xs.reduce((a, x, i) => a + x * ys[i], 0) / sxx : null;
}

export const ROUTES = [
  { path: "dashboard", label: "Dashboard" }, { path: "apparatus", label: "Apparatus" }, { path: "results", label: "Results" },
  { path: "graphs", label: "Graphs" }, { path: "lab", label: "Lab" }, { path: "reports", label: "Reports" }, { path: "theory", label: "Theory & Help" },
] as const;
export type RoutePath = (typeof ROUTES)[number]["path"];

export function parseHash(hash: string): RoutePath {
  const name = hash.replace(/^#\/?/, "").split(/[?/]/)[0];
  return (ROUTES.find((r) => r.path === name)?.path ?? "dashboard") as RoutePath;
}
