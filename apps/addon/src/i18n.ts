/** The texts of the add-on, in the language of the browser: English, or French. */
import fr from "../locales/fr.json" with { type: "json" };

const CATALOGS: Record<string, Record<string, string>> = { fr };

export function translate(
  language: string,
  key: string,
  values: Record<string, string | number> = {},
): string {
  const catalog = CATALOGS[language.toLowerCase().split("-")[0] ?? ""];
  return (catalog?.[key] || key).replace(/\{\{(\w+)\}\}/g, (_, name: string) =>
    String(values[name] ?? ""),
  );
}

export function t(key: string, values?: Record<string, string | number>): string {
  return translate(chrome.i18n.getUILanguage(), key, values);
}
