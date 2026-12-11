export type Shape = "circular" | "rectangular" | "square";
export type ColorMode = "velocity" | "pressure";
export type ViewMode = "side" | "top";

export interface Tap {
  name: string; description: string; x_m: number; area_m2: number; hydraulic_diameter_m: number;
  velocity_m_s: number; reynolds: number; flow_regime: string; darcy_friction: number; fanning_friction: number;
  pressure_ideal_gauge_pa: number; pressure_gauge_pa: number; pressure_abs_pa: number;
  head_ideal_m: number; head_m: number; piezometer_column_m: number | null; piezometer_note: string;
  head_loss_m: number; bernoulli_difference_pa: number;
}
export interface Profile {
  x_m: number[]; area_m2: number[]; velocity_m_s: number[]; reynolds: number[];
  pressure_ideal_gauge_pa: number[]; pressure_gauge_pa: number[]; extent_side_m: number[]; extent_top_m: number[];
}
export interface Section { name: string; kind: string; x_start_m: number; x_end_m: number }
export interface Geometry {
  shape: Shape; label: string; wall_m: number; tube_length_m: number; inlet_dims_m: Record<string, number>;
  throat_dims_m: Record<string, number>; total_length_m: number; inlet_area_m2: number; throat_area_m2: number;
  angle_converging_deg: number; angle_diverging_deg: number; sections: Section[]; lengths_m: Record<string, number>;
}
export interface Summary {
  flow_m3s: number; flow_lpm: number; mass_flow_kg_s: number; inlet_velocity_m_s: number; throat_velocity_m_s: number;
  velocity_ratio: number; beta: number; area_ratio: number; inlet_pressure_gauge_pa: number;
  delta_p_inlet_throat_actual_pa: number; delta_p_inlet_throat_ideal_pa: number; head_difference_actual_m: number;
  q_theoretical_lpm: number | null; cd: number | null; cv: number | null; k_converging: number | null;
  k_diverging: number | null; k_total: number; total_head_loss_m: number; recovery_percent: number | null;
  reynolds_inlet: number; reynolds_throat: number; regime_inlet: string; regime_throat: string;
  darcy_throat: number; fanning_throat: number; dh_inlet_m: number; dh_throat_m: number; cavitation_risk: boolean;
  mach_throat?: number;
}
export interface FlowRange { q_min_m3s: number; q_max_m3s: number; q_min_lpm: number; q_max_lpm: number }
export interface Check { name: string; status: "OK" | "CAUTION" | "NOT VALID"; detail: string }
export interface Result {
  run_time: string; geometry: Geometry; fluid: { name: string; temperature_c: number; density: number; viscosity: number; vapor_pressure_pa: number; is_liquid: boolean; source: string };
  summary: Summary; taps: Tap[]; profile: Profile; loss_sections: { name: string; head_loss_m: number; K: number | null }[];
  auto_inlet_pressure: boolean; bernoulli: Check[]; warnings: string[]; story: string[];
  key_results: { label: string; value: string; unit: string; explanation: string }[];
  input_rows: { label: string; value: string; unit: string }[];
  tap_headers: { label: string; explanation: string }[]; tap_rows: string[][];
  flow_range: FlowRange; within_recommended_range: boolean; notice: string;
}
export interface AppConfig {
  shapes: Record<Shape, { label: string; inlet_mm: Record<string, number>; throat_mm: Record<string, number>; wall_mm: number }>;
  lengths_mm: Record<string, number>; tube_length_mm: number; taps: { name: string; description: string; x_mm: number }[];
  fluids: Record<string, { type: string; t_min: number; t_max: number; source: string }>; notice: string;
}
export interface RunBody {
  shape: Shape; fluid: string; temperature_c: number; flow_lpm: number; auto_inlet_pressure: boolean; inlet_gauge_kpa: number;
}
export interface Reading { id: number; columns: string[]; row: string[]; point: { sqrt_dh: number; q_lpm: number; label: string } | null }
export interface Prediction { valid: boolean; message?: string; q_lpm?: number; q_m3s?: number; mass_flow_g_s?: number; density_kg_m3?: number; formula?: string }
