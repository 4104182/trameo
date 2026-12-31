/** The window of **Rows offered in links** (#1010), from the actions of a database. */
import { Dialog } from "@trameo/ui";
import { databaseRows, type PageRecord, type RowsOffered, setRowsOffered } from "@trameo/workspace";
import type * as Y from "yjs";
import { FilterList } from "./DatabaseViewBar.tsx";
import { t } from "./i18n.ts";
import { useLeftOut } from "./offered-rows.ts";
import { useReverseColumns } from "./reverse-columns.ts";
import { useProperties, useWorkspace } from "./workspace.tsx";

const NO_VALUES: ReadonlyMap<string, Readonly<Record<string, unknown>>> = new Map();

export function RowsOfferedDialog({
  root,
  record,
  db,
  onClose,
}: {
  root: Y.Doc;
  record: PageRecord;
  db: Y.Doc;
  onClose: () => void;
}) {
  const { tree } = useWorkspace();
  const { columns } = useReverseColumns(record.id, useProperties(db), NO_VALUES);
  const { none, filters } = record.rowsOffered;
  const set = (next: Partial<RowsOffered>) =>
    setRowsOffered(root, record.id, { none, filters, ...next });
  const rows = databaseRows(tree, record.id);
  const { leftOut } = useLeftOut([{ database: record.id, filters }]);
  const offered = none ? 0 : rows.filter((row) => !leftOut().has(row.id)).length;
  return (
    <Dialog
      open
      onOpenChange={(open) => !open && onClose()}
      title={t("Rows offered in links")}
      description={t(
        "The rows of this database offered by the [[ search and by the relations to any page. The links already made do not change.",
      )}
    >
      <div className="flex flex-col gap-3">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={none}
            onChange={(event) => set({ none: event.target.checked })}
          />
          {t("Offer no row")}
        </label>
        <fieldset
          disabled={none}
          aria-label={t("Filter")}
          className="flex flex-col gap-1.5 disabled:opacity-50"
        >
          <FilterList
            filters={filters}
            columns={columns}
            none={t("No filter: all rows are offered.")}
            onChange={(next) => set({ filters: next })}
          />
        </fieldset>
        <p role="status" className="text-fg-muted">
          {t("Rows offered: {{offered}} of {{total}}", { offered, total: rows.length })}
        </p>
      </div>
    </Dialog>
  );
}
