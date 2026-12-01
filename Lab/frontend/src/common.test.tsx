// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, afterEach } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DataTable, pct, metricValue } from "./common";
import { ScientificBlock } from "./Scientific";

afterEach(cleanup);
describe("Scientific display integrity", () => {
  it("keeps count metrics separate from proportions", () => {
    expect(metricValue("total_inferences", 13050)).toBe("13,050");
    expect(metricValue("auroc", 0.9)).toBe("90.00%");
  });
  it("displays missing evidence as unavailable, rather than zero", () => {
    render(
      <MemoryRouter>
        <ScientificBlock
          block={{
            type: "metric_card",
            experimentId: "MISSING",
            metricKey: "auroc",
          }}
          evidence={{ experiments: [] }}
        />
      </MemoryRouter>,
    );
    expect(screen.getByText("Unavailable")).toBeTruthy();
    expect(pct(null)).toBe("Unavailable");
  });
  it("keeps feature-distance thresholds distinct from proportions", () => {
    const evidence = {
      experiments: [
        {
          experiment_id: "TEST_ONLY",
          metrics_summary: { calibrated_threshold: 2.367706 },
        },
      ],
    };
    render(
      <MemoryRouter>
        <ScientificBlock
          block={{
            type: "metric_card",
            experimentId: "TEST_ONLY",
            metricKey: "calibrated_threshold",
          }}
          evidence={evidence}
        />
      </MemoryRouter>,
    );
    expect(screen.getByText("2.367706")).toBeTruthy();
    expect(screen.queryByText("236.77%")).toBeNull();
  });
  it("renders untrusted source content as text", () => {
    const text = '<img src=x onerror="window.compromised=true">';
    const { container } = render(<DataTable rows={[{ source: text }]} />);
    expect(screen.getByText(text)).toBeTruthy();
    expect(container.querySelector("img")).toBeNull();
  });
});
