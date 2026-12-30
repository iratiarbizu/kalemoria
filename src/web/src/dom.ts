// Creates an HTML element. The text is added as plain text, never as HTML, so a name or a
// biography that contains code cannot run in the browser.
export function create<Tag extends keyof HTMLElementTagNameMap>(tag: Tag, text = '', className = '') {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  return element;
}

export function createLink(text: string, url: string) {
  const link = create('a', text);
  link.href = url;
  link.target = '_blank';
  link.rel = 'noopener';
  return link;
}
