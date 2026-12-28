/**
 * The menu of a link to a page (#783), on a right click, the Menu key or Shift+F10. One for
 * the window: the editor asks for it through its `PageHost`.
 */
import { MenuAt, MenuItem } from "@trameo/ui";
import { FileText, Link, PanelTop } from "lucide-react";
import { useSyncExternalStore } from "react";
import { copyPageLink } from "./copy-link.ts";
import { useAppT } from "./i18n.ts";
import { navigateToPage } from "./navigation.ts";
import { openPageInNewTab } from "./tabs.tsx";

interface PageLinkTarget {
  id: string;
  anchor: string | null;
  /** The page no longer exists, or this account has no access to it. */
  missing: boolean;
  at: { x: number; y: number };
}

let target: PageLinkTarget | null = null;
const listeners = new Set<() => void>();

function setTarget(next: PageLinkTarget | null): void {
  target = next;
  for (const listener of listeners) listener();
}

export function openPageLinkMenu(next: PageLinkTarget): void {
  setTarget(next);
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function PageLinkMenu() {
  const t = useAppT();
  const link = useSyncExternalStore(subscribe, () => target);
  return (
    <MenuAt at={link?.at ?? null} label={t("Link to a page")} onClose={() => setTarget(null)}>
      {link && <Entries link={link} />}
    </MenuAt>
  );
}

function Entries({ link: { id, anchor, missing } }: { link: PageLinkTarget }) {
  const t = useAppT();
  return (
    <>
      {!missing && (
        <>
          <MenuItem icon={FileText} onSelect={() => navigateToPage(id, { anchor })}>
            {t("Open")}
          </MenuItem>
          <MenuItem icon={PanelTop} onSelect={() => openPageInNewTab(id, anchor)}>
            {t("Open in a new tab")}
          </MenuItem>
        </>
      )}
      <MenuItem icon={Link} onSelect={() => void copyPageLink(id, anchor ?? undefined)}>
        {t("Copy link")}
      </MenuItem>
    </>
  );
}
