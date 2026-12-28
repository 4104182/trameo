/** A page read, on its way from the tab to the server. */
export interface PageImage {
  readonly src: string;
  readonly alt: string;
}

export interface Article {
  readonly url: string;
  readonly title: string;
  /** Empty when no article was found. Its images are written `images/pending-<number>`. */
  readonly markdown: string;
  readonly found: boolean;
  /** Its end is missing: longer than what a server takes. */
  readonly cut: boolean;
  readonly images: readonly PageImage[];
}

/** Images a server takes with one page. */
export const MAX_IMAGES = 100;

export const oneLine = (text: string) => text.replace(/\s+/g, " ").trim();
/** Text between the brackets of a link or an image. */
export const label = (text: string) => oneLine(text).replace(/[\\[\]<]|&(?=#?\w+;)/g, "\\$&");
