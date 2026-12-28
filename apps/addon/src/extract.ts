/**
 * Runs in the page, once the person asks to save it: gives the background what to read it
 * with. Both functions stay in the world of the add-on, which the page does not see.
 */
import { readArticle } from "./article.ts";
import type { Article } from "./page.ts";

/** Content of a file as text, the one form every browser hands over from a page. */
async function load(src: string, limit: number): Promise<string | null> {
  try {
    const response = await fetch(src, {
      cache: "force-cache",
      signal: AbortSignal.timeout(20_000),
    });
    if (!response.ok) return null;
    const blob = await response.blob();
    if (blob.size === 0 || blob.size > limit) return null;
    return await new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = () => resolve(null);
      reader.readAsDataURL(blob);
    });
  } catch {
    // The site does not let the page read it.
    return null;
  }
}

export interface PageReader {
  read(): Article;
  load(src: string, limit: number): Promise<string | null>;
}

(globalThis as { trameo?: PageReader }).trameo = { read: () => readArticle(document), load };
