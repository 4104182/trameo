/** Contrast of selected text in both themes (#1044). */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const css = readFileSync(new URL("../../../packages/ui/src/styles.css", import.meta.url), "utf8");

/** The tokens of each block of the style sheet that defines a theme. */
function themes(): Map<string, string>[] {
  return [...css.matchAll(/:root[^{]*\{([^}]*--tr-bg:[^}]*)\}/g)].map(
    ([, body = ""]) =>
      new Map(
        [...body.matchAll(/(--tr-[\w-]+): (#[0-9a-f]{6});/g)].map(([, name = "", value = ""]) => [
          name,
          value,
        ]),
      ),
  );
}

function luminance(color: string): number {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((at) => {
    const c = Number.parseInt(color.slice(at, at + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string | undefined, b: string | undefined): number {
  if (!a || !b) throw new Error("color missing from a theme");
  const [dark = 0, light = 0] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (light + 0.05) / (dark + 0.05);
}

describe("selected text", () => {
  const found = themes();

  it("has its colors in the light theme, the dark one and the dark one of the system", () => {
    expect(found).toHaveLength(3);
    const [, system, dark] = found;
    expect(system).toEqual(dark);
  });

  it("is easy to read in every theme (WCAG AA)", () => {
    for (const theme of found) {
      expect(
        contrast(theme.get("--tr-selection"), theme.get("--tr-selection-text")),
      ).toBeGreaterThanOrEqual(4.5);
    }
  });

  it("is seen on the backgrounds of the page and of the interface", () => {
    for (const theme of found) {
      for (const background of ["--tr-bg", "--tr-bg-subtle", "--tr-bg-hover", "--tr-bg-active"]) {
        expect(
          contrast(theme.get("--tr-selection"), theme.get(background)),
          background,
        ).toBeGreaterThanOrEqual(1.5);
      }
    }
  });
});
