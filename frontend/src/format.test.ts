import { describe, expect, it } from "vitest";
import { dimsText, interp, num, parseHash, scaleColor, slopeThroughOrigin } from "./format";

describe("format helpers", () => {
  it("formats numbers like the Python engine", () => {
    expect(num(1.23456, 3)).toBe("1.235"); expect(num(0.0001, 3)).toBe("1.000e-4"); expect(num(null)).toBe("-");
  });
  it("colour scale runs blue to red", () => {
    expect(scaleColor(0)).toBe("rgb(48,56,242)"); expect(scaleColor(1)).toBe("rgb(242,48,48)");
  });
  it("interpolates and clamps", () => {
    expect(interp(0.5, [0, 1], [0, 10])).toBe(5); expect(interp(-1, [0, 1], [3, 4])).toBe(3); expect(interp(9, [0, 1], [3, 4])).toBe(4);
  });
  it("describes dimensions", () => {
    expect(dimsText({ diameter: 0.025 })).toBe("dia 25.00 mm"); expect(dimsText({ width: 0.03133, height: 0.01567 })).toBe("31.33 x 15.67 mm");
  });
  it("fits a line through the origin", () => { expect(slopeThroughOrigin([1, 2, 3], [2, 4, 6])).toBeCloseTo(2); expect(slopeThroughOrigin([], [])).toBeNull(); });
  it("routes by hash", () => { expect(parseHash("#/graphs")).toBe("graphs"); expect(parseHash("#nonsense")).toBe("dashboard"); expect(parseHash("")).toBe("dashboard"); });
});
