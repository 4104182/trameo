/**
 * Saving an automation from its editor (#920). A network that drops gives a message instead
 * of an answer that never comes, and a change made by another manager since the editor
 * opened is only replaced once confirmed.
 */
import type { Schemas } from "@trameo/api-client";
import { api } from "./api.ts";
import { t } from "./i18n.ts";
import { errorMessage } from "./session.tsx";

type Automation = Schemas["AutomationOut"];
type Body = Schemas["AutomationIn"];

/** The error to show, or null once saved. */
export async function saveAutomation(
  workspaceId: string,
  automation: Pick<Automation, "id" | "revision"> | null,
  body: Body,
  confirmReplace: () => boolean,
): Promise<string | null> {
  try {
    if (!automation) {
      const { error } = await api.POST("/api/v1/workspaces/{workspace_id}/automations", {
        params: { path: { workspace_id: workspaceId } },
        body,
      });
      return error ? errorMessage(error) : null;
    }
    const params = { path: { automation_id: automation.id } };
    let revision = automation.revision;
    for (;;) {
      const { error } = await api.PUT("/api/v1/automations/{automation_id}", {
        params,
        body: { ...body, base_revision: revision },
      });
      if (!error) return null;
      if ((error as { code?: unknown }).code !== "automation_changed") return errorMessage(error);
      // The version that a confirmation replaces: one changed again since asks again.
      const current = await api.GET("/api/v1/automations/{automation_id}", { params });
      if (current.error) return errorMessage(current.error);
      if (!confirmReplace()) return errorMessage(error);
      revision = current.data.revision;
    }
  } catch {
    return t("Cannot reach the server.");
  }
}
