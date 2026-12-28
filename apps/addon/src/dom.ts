/** The few elements of the pages of the add-on. Their texts are never read as HTML. */
export function line(text: string, kind: "plain" | "done" | "error" = "plain"): HTMLElement {
  const element = document.createElement("p");
  element.textContent = text;
  element.className = kind;
  return element;
}

export function button(text: string, onClick: () => void, primary = false): HTMLButtonElement {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = text;
  if (primary) element.className = "primary";
  element.addEventListener("click", onClick);
  return element;
}

/** Shows these elements in place of the others. */
export function show(...elements: HTMLElement[]): void {
  document.querySelector("main")?.replaceChildren(...elements);
}

export function openSettings(): void {
  void chrome.runtime.openOptionsPage();
  if (location.pathname === "/popup.html") window.close();
}
