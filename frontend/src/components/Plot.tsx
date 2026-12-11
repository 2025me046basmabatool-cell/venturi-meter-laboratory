import { lazy, Suspense } from "react";
import type { Data, Layout } from "plotly.js";

const PlotLazy = lazy(async () => {
  const [{ default: createPlotlyComponent }, Plotly] = await Promise.all([import("react-plotly.js/factory"), import("plotly.js-basic-dist-min")]);
  return { default: createPlotlyComponent((Plotly as { default?: unknown }).default ?? Plotly) };
});

export function Plot({ data, layout, title, height = 340 }: { data: Data[]; layout?: Partial<Layout>; title: string; height?: number }) {
  return (
    <div className="plot" role="img" aria-label={title}>
      <Suspense fallback={<div className="plot-loading">Loading chart...</div>}>
        <PlotLazy data={data} useResizeHandler style={{ width: "100%", height }} config={{ responsive: true, displaylogo: false, toImageButtonOptions: { filename: "venturi_" + title.toLowerCase().replace(/\W+/g, "_") } }}
          layout={{
            title: { text: title, font: { size: 14, color: "#1f3b57" } }, autosize: true, height, margin: { l: 62, r: 14, t: 40, b: 50 },
            paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "#fff", font: { family: "Inter, Arial, sans-serif", size: 11, color: "#1c2833" },
            legend: { orientation: "h", y: -0.25 }, hovermode: "closest", ...layout,
          }} />
      </Suspense>
    </div>
  );
}
