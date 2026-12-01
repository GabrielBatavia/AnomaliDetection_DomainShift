import { useEffect, useRef, useState } from "react";
export default function Plot({
  data,
  layout = {},
  height = 350,
  stateKey,
}: {
  data: any[];
  layout?: any;
  height?: number;
  stateKey?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    let observer: ResizeObserver;
    let plot: any;
    const node = ref.current;
    import("plotly.js-dist-min")
      .then(async ({ default: P }) => {
        if (!active || !ref.current) return;
        plot = P;
        let saved: any = {};
        try {
          saved = JSON.parse(
            sessionStorage.getItem("plot-" + stateKey) ?? "{}",
          );
        } catch {}
        await P.newPlot(
          ref.current,
          data.map((trace, i) =>
            stateKey && saved.visible?.[i] !== undefined
              ? { ...trace, visible: saved.visible[i] }
              : trace,
          ),
          {
            height,
            margin: { l: 60, r: 25, t: 35, b: 60 },
            font: { family: "Inter, sans-serif", size: 14, color: "#37352f" },
            paper_bgcolor: "white",
            plot_bgcolor: "white",
            colorway: ["#276b92", "#a13d37", "#3b7859"],
            ...layout,
            xaxis: {
              ...layout.xaxis,
              ...(stateKey && saved.x_range && !saved.x_auto
                ? { range: saved.x_range, autorange: false }
                : {}),
            },
            yaxis: {
              ...layout.yaxis,
              ...(stateKey && saved.y_range && !saved.y_auto
                ? { range: saved.y_range, autorange: false }
                : {}),
            },
            title:
              typeof layout.title === "string"
                ? { text: layout.title }
                : layout.title,
          },
          {
            responsive: true,
            displaylogo: false,
            toImageButtonOptions: { format: "png", filename: "lab-evidence" },
          },
        );
        if (!active || !node?.isConnected) {
          P.purge(node);
          return;
        }
        setError("");
        if (stateKey) {
          const save = () => {
            const el = node as any;
            sessionStorage.setItem(
              "plot-" + stateKey,
              JSON.stringify({
                x_range: el.layout.xaxis?.range,
                y_range: el.layout.yaxis?.range,
                x_auto: el.layout.xaxis?.autorange,
                y_auto: el.layout.yaxis?.autorange,
                visible: el.data.map((t) => t.visible ?? true),
              }),
            );
          };
          (node as any).on("plotly_relayout", save);
          (node as any).on("plotly_restyle", save);
        }
        observer = new ResizeObserver(() => {
          if (ref.current) P.Plots.resize(ref.current);
        });
        observer.observe(ref.current);
      })
      .catch((e) => {
        if (active) setError("Chart could not render: " + e.message);
      });
    return () => {
      active = false;
      observer?.disconnect();
      if (node && plot) plot.purge(node);
    };
  }, [JSON.stringify(data), JSON.stringify(layout), height, stateKey]);
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <div
        ref={ref}
        className="plot"
        style={{ minHeight: height }}
        role="img"
        aria-label={
          typeof layout.title === "string"
            ? layout.title
            : (layout.title?.text ?? "Scientific chart. Data table follows.")
        }
      />
    </>
  );
}
