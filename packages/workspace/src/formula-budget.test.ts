import { describe, expect, it } from "vitest";
import * as Y from "yjs";
import {
  collectionPages,
  createCollection,
  createColumn,
  createDatabase,
  createPage,
  createProperty,
  createRow,
  type FormulaErrorCode,
  formulaErrorOf,
  type PropertyValue,
  readCollections,
  readProperties,
  readTags,
  readTree,
  setCollectionRules,
  setCollectionSort,
  setFormula,
  setPropertyValue,
  setRelationTarget,
} from "./index.ts";
import { createRollup, rollupView } from "./rollup.ts";

// About 1.6 million characters gone through for one page: below the limit of a page.
const COSTLY = `length(${Array(40).fill('prop("Text")').join(" + ")})`;
const TEXT = "a".repeat(2000);
const ROWS = 60;

function costly(doc: Y.Doc) {
  const text = createProperty(doc, "Text", "text");
  const total = createProperty(doc, "Total", "formula");
  setFormula(doc, total, COSTLY);
  return { text, total };
}

function errors(
  ids: readonly string[],
  read: (id: string) => ReadonlyMap<string, PropertyValue>,
  property: string,
): (FormulaErrorCode | undefined)[] {
  return ids.map((id) => formulaErrorOf(read(id), property)?.code);
}

describe("the formulas of the pages computed together", () => {
  const ids = Array.from({ length: ROWS }, (_, i) => String(i));

  it("have one limit for all the pages of a reader", () => {
    const doc = new Y.Doc();
    const { text, total } = costly(doc);
    const properties = readProperties(doc);
    const read = properties.reader(
      () => ({ [text]: TEXT }),
      () => undefined,
    );
    const found = errors(ids, read, total);
    expect(found[0]).toBeUndefined();
    expect(read("0").get(total)).toBe(TEXT.length * 40);
    expect(found.at(-1)).toBe("length");
    // Read again, a page costs nothing and gives the same values.
    expect(read("0")).toBe(read("0"));
    // Another view starts from zero.
    const again = properties.reader(
      () => ({ [text]: TEXT }),
      () => undefined,
    );
    expect(again("59").get(total)).toBe(TEXT.length * 40);
  });

  it("do not reach it with many rows and an ordinary formula", () => {
    const doc = new Y.Doc();
    const price = createProperty(doc, "Price", "number");
    const total = createProperty(doc, "Total", "formula");
    setFormula(doc, total, 'if(empty(prop("Price")), 0, round(prop("Price") * 1.2 * 100) / 100)');
    const read = readProperties(doc).reader(
      (id) => ({ [price]: Number(id) }),
      () => undefined,
    );
    const many = Array.from({ length: 20_000 }, (_, i) => String(i));
    expect(errors(many, read, total).filter(Boolean)).toEqual([]);
  });

  it("have one limit for a sorted and filtered collection", () => {
    const doc = new Y.Doc();
    const { text, total } = costly(doc);
    for (const title of ids) setPropertyValue(doc, createPage(doc, { title }), text, TEXT);
    const collection = createCollection(doc, "Costly");
    setCollectionRules(doc, collection, [{ property: total, op: "notEmpty" }]);
    setCollectionSort(doc, collection, { property: total, direction: "asc" });
    const record = readCollections(doc).find((c) => c.id === collection);
    if (!record) throw new Error("no collection");
    const shown = collectionPages(record, readTree(doc), readProperties(doc), readTags(doc));
    expect(shown.length).toBeGreaterThan(0);
    expect(shown.length).toBeLessThan(ROWS);
  });

  it("have one limit for the linked rows of a rollup", () => {
    const root = new Y.Doc();
    const [linkedDb, db] = [new Y.Doc(), new Y.Doc()];
    const linkedId = createDatabase(root, { title: "Linked" });
    const databaseId = createDatabase(root, { title: "Totals" });
    const { text, total } = costly(linkedDb);
    const rows = ids.map((title) => {
      const id = createRow(root, linkedDb, linkedId, { title });
      setPropertyValue(linkedDb, id, text, TEXT);
      return id;
    });
    const relation = createColumn(db, "Rows", "relation");
    setRelationTarget(db, relation, linkedId);
    const sum = createRollup(db, "Sum", { relation, column: total, fn: "sum" });
    const row = createRow(root, db, databaseId, { title: "All" });
    const view = rollupView({
      databaseId,
      tree: readTree(root),
      columns: readProperties(db),
      values: new Map([[row, { [relation]: rows }]]),
      docs: new Map([[linkedId, linkedDb]]),
      names: (id) => id,
      titles: (id) => id,
    });
    const found = view.values.get(row)?.[sum] as number;
    expect(found).toBeGreaterThan(0);
    expect(found).toBeLessThan(ROWS * TEXT.length * 40);
  });
});
