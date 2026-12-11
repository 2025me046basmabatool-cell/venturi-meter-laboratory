import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiError, getConfig, getRange, makeReading, runExperiment } from "./api";
import type { AppConfig, ColorMode, FlowRange, Reading, Result, RunBody, Shape, ViewMode } from "./types";

export const SLIDER_STEPS = 100;
export const DEFAULT_STEP = 40;
const STORAGE_KEY = "venturi-lab-readings-v1";

interface Controls { shape: Shape; fluid: string; temperature_c: number; flow_lpm: number; auto: boolean; inlet_kpa: number }
interface Display { colorMode: ColorMode; viewMode: ViewMode; animate: boolean }

interface Lab {
  config: AppConfig | null; controls: Controls; display: Display; range: FlowRange | null;
  result: Result | null; loading: boolean; error: string | null; stale: boolean; fatal: string | null;
  readings: Reading[]; busy: string | null; toast: string | null;
  runBody: RunBody;
  setBase: (patch: Partial<Pick<Controls, "shape" | "fluid" | "temperature_c">>) => void;
  setFlow: (lpm: number) => void; setSliderStep: (step: number) => void;
  setAuto: (auto: boolean) => void; setInletKpa: (kpa: number) => void;
  setDisplay: (patch: Partial<Display>) => void; reset: () => void;
  record: () => Promise<void>; removeReading: (id: number) => void; clearReadings: () => void; notify: (msg: string) => void;
}

const Ctx = createContext<Lab | null>(null);
export const useLab = (): Lab => { const v = useContext(Ctx); if (!v) throw new Error("LabProvider missing"); return v; };

const DEFAULTS: Controls = { shape: "circular", fluid: "Water", temperature_c: 20, flow_lpm: 1, auto: true, inlet_kpa: 1.5 };

function loadReadings(): Reading[] {
  try { const raw = localStorage.getItem(STORAGE_KEY); const v = raw ? JSON.parse(raw) : []; return Array.isArray(v) ? v : []; } catch { return []; }
}

export function LabProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [controls, setControls] = useState<Controls>(DEFAULTS);
  const [display, setDisplayState] = useState<Display>({ colorMode: "velocity", viewMode: "side", animate: true });
  const [range, setRange] = useState<FlowRange | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fatal, setFatal] = useState<string | null>(null);
  const [readings, setReadings] = useState<Reading[]>(loadReadings);
  const [busy, setBusy] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const rangeRef = useRef<FlowRange | null>(null);
  const controlsRef = useRef(controls);
  controlsRef.current = controls;

  const notify = useCallback((msg: string) => { setToast(msg); setTimeout(() => setToast((t) => (t === msg ? null : t)), 3500); }, []);

  // ---- first load: configuration and initial flow rate (40 % of the slider range, like the desktop app)
  useEffect(() => {
    (async () => {
      try {
        const cfg = await getConfig();
        const r = await getRange(DEFAULTS.shape, DEFAULTS.fluid, DEFAULTS.temperature_c);
        rangeRef.current = r; setRange(r); setConfig(cfg);
        setControls({ ...DEFAULTS, flow_lpm: (r.q_max_lpm * DEFAULT_STEP) / SLIDER_STEPS });
      } catch (e) { setFatal((e as Error).message); }
    })();
  }, []);

  const runBody: RunBody = useMemo(() => ({
    shape: controls.shape, fluid: controls.fluid, temperature_c: controls.temperature_c, flow_lpm: controls.flow_lpm,
    auto_inlet_pressure: controls.auto, inlet_gauge_kpa: controls.inlet_kpa,
  }), [controls]);

  // ---- recalculate whenever an input changes (debounced, older requests cancelled)
  useEffect(() => {
    if (!config || !(controls.flow_lpm > 0) || !Number.isFinite(controls.flow_lpm)) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await runExperiment(runBody, controller.signal);
        setResult(res); setError(null);
        rangeRef.current = res.flow_range; setRange(res.flow_range);
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
        setError((e as Error).message);
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }, 120);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [config, runBody, controls.flow_lpm]);

  const setBase: Lab["setBase"] = useCallback(async (patch) => {
    const next = { ...controlsRef.current, ...patch };
    const old = rangeRef.current;
    const fraction = old ? controlsRef.current.flow_lpm / old.q_max_lpm : DEFAULT_STEP / SLIDER_STEPS;
    setControls(next);                                       // show the new choice at once
    try {
      const r = await getRange(next.shape, next.fluid, next.temperature_c);
      rangeRef.current = r; setRange(r);
      setControls((c) => (c.shape === next.shape && c.fluid === next.fluid && c.temperature_c === next.temperature_c
        ? { ...c, flow_lpm: Math.max(fraction, 0.01) * r.q_max_lpm } : c));   // keep the slider position
      setError(null);
    } catch (e) { setError((e as Error).message); }
  }, []);

  const setFlow = useCallback((lpm: number) => setControls((c) => ({ ...c, flow_lpm: lpm })), []);
  const setSliderStep = useCallback((step: number) => {
    const r = rangeRef.current; if (r) setControls((c) => ({ ...c, flow_lpm: (r.q_max_lpm * step) / SLIDER_STEPS }));
  }, []);
  const setAuto = useCallback((auto: boolean) => setControls((c) => ({ ...c, auto })), []);
  const setInletKpa = useCallback((kpa: number) => setControls((c) => ({ ...c, inlet_kpa: kpa })), []);
  const setDisplay = useCallback((patch: Partial<Display>) => setDisplayState((d) => ({ ...d, ...patch })), []);

  const reset = useCallback(async () => {
    try {
      const r = await getRange(DEFAULTS.shape, DEFAULTS.fluid, DEFAULTS.temperature_c);
      rangeRef.current = r; setRange(r);
      setControls({ ...DEFAULTS, flow_lpm: (r.q_max_lpm * DEFAULT_STEP) / SLIDER_STEPS });
      setDisplayState({ colorMode: "velocity", viewMode: "side", animate: true });
      setError(null); notify("Simulation reset to defaults.");
    } catch (e) { setError((e as Error).message); }
  }, [notify]);

  useEffect(() => { try { localStorage.setItem(STORAGE_KEY, JSON.stringify(readings)); } catch { /* storage unavailable */ } }, [readings]);

  const record = useCallback(async () => {
    setBusy("record");
    try {
      const data = await makeReading(runBody);
      setReadings((rs) => [...rs, { id: Date.now() + rs.length, columns: data.columns, row: data.row, point: data.calibration_point }]);
      notify("Reading recorded. See Lab > Experiment history.");
    } catch (e) { notify((e as ApiError).message); } finally { setBusy(null); }
  }, [runBody, notify]);
  const removeReading = useCallback((id: number) => setReadings((rs) => rs.filter((r) => r.id !== id)), []);
  const clearReadings = useCallback(() => setReadings([]), []);

  const value: Lab = {
    config, controls, display, range, result, loading, error, stale: !!error && !!result, fatal, readings, busy, toast, runBody,
    setBase, setFlow, setSliderStep, setAuto, setInletKpa, setDisplay, reset, record, removeReading, clearReadings, notify,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
