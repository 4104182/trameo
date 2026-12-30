/** Contrast of highlights and colored cells in both themes (#1045). */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const read = (path: string) =>
  readFileSync(new URL(`../../../packages/${path}`, import.meta.url), "utf8");
const tokens = read("ui/src/styles.css");
const blocks = read("blocks-core/src/blocks.css");

type Color = number[];

const LIGHT = ":root";
const SYSTEM = ':root:not([data-theme="light"])';
const DARK = ':root[data-theme="dark"]';

/** Variables set by the rule of `selector` that sets `known`. */
function variables(css: string, selector: string, known: string): Map<string, string> {
  const rule = css
    .split("}")
    .map((part) => part.split("{").slice(-2))
    .find(([head = "", body = ""]) => {
      const name = head.split(/[;/]|\*\//).at(-1);
      return name?.trim() === selector && body.includes(`${known}:`);
    });
  if (!rule) throw new Error(`no rule ${selector} with ${known}`);
  return new Map(
    [...(rule[1] ?? "").matchAll(/(--[\w-]+): ([^;]+);/g)].map(([, name = "", value = ""]) => [
      name,
      value,
    ]),
  );
}

const hex = (value: string | undefined): Color => {
  if (!value?.match(/^#[0-9a-f]{6}$/)) throw new Error(`not a color: ${value}`);
  return [1, 3, 5].map((at) => Number.parseInt(value.slice(at, at + 2), 16));
};
const mix = (a: Color, b: Color, share: number): Color =>
  a.map((value, i) => value * share + (b[i] ?? 0) * (1 - share));

function luminance(color: Color): number {
  const [r = 0, g = 0, b = 0] = color.map((value) => {
    const c = value / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: Color, b: Color): number {
  const [dark = 0, light = 0] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (light + 0.05) / (dark + 0.05);
}

const palette = [...variables(blocks, LIGHT, "--trc-gray")].flatMap(([name, value]) =>
  value.startsWith("#") ? [{ name, color: hex(value) }] : [],
);
const WHITE = [255, 255, 255];

function theme(selector: string) {
  const page = variables(tokens, selector, "--tr-bg");
  const shares = variables(blocks, selector, "--trc-fill");
  const share = (name: string) => Number.parseFloat(shares.get(name) ?? "") / 100;
  return {
    background: hex(page.get("--tr-bg")),
    text: hex(page.get("--tr-text")),
    link: hex(page.get("--tr-accent")),
    surfaces: [
      { fill: share("--trc-fill"), kept: share("--trc-on-fill"), before: 0.26 },
      { fill: share("--trc-cell"), kept: share("--trc-on-cell"), before: 0.18 },
    ],
  };
}

describe("highlights and colored cells", () => {
  it("have nine colors", () => {
    expect(palette).toHaveLength(9);
  });

  it("are the same when the dark theme is chosen and when it follows the system", () => {
    expect(theme(SYSTEM)).toEqual(theme(DARK));
  });

  it("do not change in the light theme", () => {
    expect(theme(LIGHT).surfaces).toEqual([
      { fill: 0.26, kept: 1, before: 0.26 },
      { fill: 0.18, kept: 1, before: 0.18 },
    ]);
  });

  it("only change on screen: printing uses the light theme", () => {
    expect(blocks).toMatch(
      /@media screen and \(prefers-color-scheme: dark\) \{\s*:root:not\(\[data-theme="light"\]\) \{\s*--trc-fill/,
    );
    expect(blocks).toMatch(/@media screen \{\s*:root\[data-theme="dark"\] \{\s*--trc-fill/);
  });

  it.each([LIGHT, DARK])("keep ordinary text easy to read (WCAG AA): %s", (selector) => {
    const { background, text, surfaces } = theme(selector);
    for (const { name, color } of palette) {
      for (const { fill } of surfaces) {
        expect(contrast(text, mix(color, background, fill)), name).toBeGreaterThanOrEqual(4.5);
      }
    }
  });

  it("stand out from the page in the dark theme", () => {
    const { background, surfaces } = theme(DARK);
    for (const { name, color } of palette) {
      const highlight = mix(color, background, surfaces[0]?.fill ?? 0);
      expect(contrast(highlight, background), name).toBeGreaterThanOrEqual(1.7);
    }
  });

  it("keep colored text and links at least as easy to read as before in the dark theme", () => {
    const { background, text, link, surfaces } = theme(DARK);
    const inks = [
      { name: "link", color: link },
      ...palette.map(({ name, color }) => ({ name, color: mix(color, text, 0.82) })),
    ];
    for (const { fill, kept, before } of surfaces) {
      for (const under of palette) {
        for (const ink of inks) {
          expect(
            contrast(mix(ink.color, WHITE, kept), mix(under.color, background, fill)),
            `${ink.name} on ${under.name}`,
          ).toBeGreaterThanOrEqual(contrast(ink.color, mix(under.color, background, before)));
        }
      }
    }
  });
});
