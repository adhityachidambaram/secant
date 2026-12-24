// Everything on the page is built from nodes. Text from the platform goes in as text, so it can never become markup.
const SVG = "http://www.w3.org/2000/svg";
const AS_PROPERTY = new Set(["value", "checked", "disabled", "open", "hidden"]);

function build(node, props, children) {
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (AS_PROPERTY.has(key) && key in node) node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false && c !== ""));
  return node;
}

export const h = (tag, props, ...children) => build(document.createElement(tag), props, children);
export const g = (tag, props, ...children) => build(document.createElementNS(SVG, tag), props, children);
// A table that is wider than the screen scrolls in its own box instead of widening the page.
export const wideTable = (props, ...children) => h("div", { class: "scroll" }, h("table", props, children));
export const replace = (node, ...children) => (node.replaceChildren(), build(node, null, children));

// A drawing that is made again whenever its place on the page gets wider or narrower.
export function fitted(draw, props) {
  const box = h("div", { class: "fitted", ...props });
  let width = 0;
  new ResizeObserver(([entry]) => {
    const now = Math.floor(entry.contentRect.width);
    if (now && now !== width) replace(box, draw((width = now)));
  }).observe(box);
  return box;
}

const tip = h("div", { class: "tip", role: "status", hidden: true });
export function showTip(x, y, ...lines) {
  if (!tip.isConnected) document.body.append(tip);
  replace(tip, lines.map((line) => h("div", null, line)));
  tip.hidden = false;
  const { offsetWidth: w, offsetHeight: t } = tip;
  tip.style.left = `${Math.max(8, Math.min(x + 14, innerWidth - w - 8))}px`;
  tip.style.top = `${y + 18 + t > innerHeight ? y - t - 12 : y + 18}px`;
}
export const hideTip = () => { tip.hidden = true; };

// The same words on hover and on keyboard focus.
export function withTip(node, ...lines) {
  node.addEventListener("pointermove", (e) => showTip(e.clientX, e.clientY, ...lines));
  node.addEventListener("pointerleave", hideTip);
  node.addEventListener("focus", () => { const at = node.getBoundingClientRect(); showTip(at.left, at.bottom - 12, ...lines); });
  node.addEventListener("blur", hideTip);
  return node;
}
