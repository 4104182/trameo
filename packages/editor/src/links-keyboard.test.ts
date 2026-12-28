// @vitest-environment happy-dom
/** Links opened without a pointer (#866). */
import { Editor, Mark, Node } from "@tiptap/core";
import { NodeSelection } from "@tiptap/pm/state";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { LinkClick } from "./links.ts";

const Doc = Node.create({ name: "doc", topNode: true, content: "block+" });
const Paragraph = Node.create({
  name: "paragraph",
  group: "block",
  content: "inline*",
  renderHTML: () => ["p", 0],
});
const Text = Node.create({ name: "text", group: "inline" });
const Link = Mark.create({
  name: "link",
  addAttributes: () => ({ href: { default: null } }),
  renderHTML: ({ HTMLAttributes }) => ["a", HTMLAttributes, 0],
});
const PageLink = Node.create({
  name: "pageLink",
  group: "inline",
  inline: true,
  atom: true,
  renderHTML: () => ["span", { class: "trameo-page-link" }, ["a", { href: "/p/1" }, "Page"]],
});

let editor: Editor;
/** Addresses opened in a browser tab. */
let opened: string[];

const follow = (event: Event) => {
  const link = event.target instanceof Element ? event.target.closest("a") : null;
  if (link) opened.push(link.getAttribute("href") ?? "");
  event.preventDefault();
};
const { click } = HTMLAnchorElement.prototype;

beforeEach(() => {
  opened = [];
  // `openHref` clicks a link outside the document.
  HTMLAnchorElement.prototype.click = function (this: HTMLAnchorElement) {
    if (this.isConnected) click.call(this);
    else opened.push(this.href);
  };
  const element = document.createElement("div");
  document.body.append(element);
  editor = new Editor({
    element,
    extensions: [Doc, Paragraph, Text, Link, PageLink, LinkClick],
    content: {
      type: "doc",
      content: [
        {
          type: "paragraph",
          content: [
            { type: "text", text: "See " },
            {
              type: "text",
              text: "this",
              marks: [{ type: "link", attrs: { href: "https://example.com/a" } }],
            },
            { type: "text", text: " and " },
            { type: "pageLink" },
          ],
        },
      ],
    },
  });
});

afterEach(() => {
  HTMLAnchorElement.prototype.click = click;
  editor.destroy();
  document.body.replaceChildren();
});

function altEnter(): boolean {
  const event = new KeyboardEvent("keydown", { key: "Enter", altKey: true, cancelable: true });
  return editor.view.someProp("handleKeyDown", (handle) => handle(editor.view, event)) ?? false;
}

describe("Alt+Enter", () => {
  it("opens the link the cursor is in, or at the edge of", () => {
    for (const position of [5, 7, 9]) {
      opened = [];
      editor.commands.setTextSelection(position);
      expect(altEnter()).toBe(true);
      expect(opened).toEqual(["https://example.com/a"]);
    }
  });

  it("does nothing outside a link", () => {
    editor.commands.setTextSelection(2);
    expect(altEnter()).toBe(false);
    expect(opened).toEqual([]);
  });

  it("opens the selected page link through its own click", () => {
    editor.view.dom.addEventListener("click", follow);
    const { state, view } = editor;
    view.dispatch(state.tr.setSelection(NodeSelection.create(state.doc, 14)));
    expect(altEnter()).toBe(true);
    expect(opened).toEqual(["/p/1"]);
  });
});

describe("a click without a pointer", () => {
  const press = (detail: number) => {
    const link = editor.view.dom.querySelector("a[href^=https]");
    link?.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, detail }));
  };

  it("opens the link (Enter on a read-only page, screen reader)", () => {
    editor.setEditable(false);
    press(0);
    expect(opened).toEqual(["https://example.com/a"]);
  });

  it("leaves the click of a pointer to its release", () => {
    press(1);
    expect(opened).toEqual([]);
  });
});
