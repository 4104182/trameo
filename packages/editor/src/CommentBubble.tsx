/**
 * "Comment" bubble over a selection of a read-only page (commenters, ADR 0031). In an
 * editable page, the button is part of the formatting bar.
 */
import type { Editor } from "@tiptap/core";
import { PluginKey } from "@tiptap/pm/state";
import { MessageSquarePlus } from "lucide-react";
import { type CommentHost, selectionAnchor } from "./comments.ts";
import { t } from "./i18n.ts";
import { SelectionMenu } from "./SelectionMenu.tsx";

const COMMENT_BUBBLE = new PluginKey("trameoCommentBubble");

export function CommentBubble({ editor, host }: { editor: Editor; host: CommentHost }) {
  return (
    <SelectionMenu
      editor={editor}
      pluginKey={COMMENT_BUBBLE}
      shouldShow={({ editor: e, state, from, to }) =>
        !e.isEditable &&
        from !== to &&
        host.canComment() &&
        state.doc.textBetween(from, to, " ", " ").trim().length > 0
      }
    >
      <div className="trameo-bubble-row" role="toolbar" aria-label={t("Comment")}>
        <button
          type="button"
          className="trameo-bubble-button trameo-bubble-labelled"
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => {
            const anchor = selectionAnchor(editor);
            if (anchor) host.start(anchor);
          }}
        >
          <MessageSquarePlus size={16} strokeWidth={2} />
          <span>{t("Comment")}</span>
        </button>
      </div>
    </SelectionMenu>
  );
}
