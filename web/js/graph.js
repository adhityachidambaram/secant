import { fitted, g, h, withTip } from "./dom.js";
import { count, sentence } from "./words.js";

const TALL = 48, APART = 14, EDGE = 6, LANE = 10;
const STATE = { ok: "nothing unusual", abnormal: "unusual that day", failed: "failed", skipped: "did not run", unknown: "not measured" };
const KIND = { job: "job", table: "table", report: "the report" };
const LOOK = { root: "the fault entered here", abnormal: "unusual or failed that day", hit: "built from it, so wrong too", ok: "nothing unusual", unknown: "not measured, or did not run" };
const FEW = 30;

// The pipeline from its sources to the report. Red is where the fault entered and everything it reached.
export function pipeline(picture) {
  const near = few(picture.nodes), others = picture.nodes.filter((n) => !near.includes(n)), wrong = others.filter((n) => n.hit).length;
  const offer = `Show ${count(others.length, "more box", "more boxes")}${wrong ? `, ${wrong === others.length ? "all" : wrong} built from the damaged data` : ""}`;
  const box = h("div", { class: "scroll", tabindex: 0, role: "group", "aria-label": "The pipeline on the day" });
  let all = false;
  const show = () => box.replaceChildren(fitted((width) => draw(all ? picture.nodes : near, picture.edges, width)));
  show();
  const more = others.length > 0 && h("button", { type: "button", class: "quiet", onclick: () => { all = !all; more.textContent = all ? "Show only what matters here" : offer; show(); } }, offer);
  const seen = new Set(picture.nodes.map(look));
  return h("div", null, box, h("ul", { class: "legend" }, Object.entries(LOOK).filter(([kind]) => seen.has(kind)).map(([kind, about]) => h("li", null, sample(kind), about))), more);
}

// The whole pipeline if it is small, else what the damage reached, and if that is too much as well, only the way from the sources to the report.
const few = (nodes) => [() => true, (n) => n.on_path || n.root || n.hit, (n) => n.on_path || n.root].map((wanted) => nodes.filter(wanted)).find((some, i) => some.length <= FEW || i === 2);

const look = (n) => (n.root ? "root" : n.state === "abnormal" || n.state === "failed" ? "abnormal" : n.hit ? "hit" : n.state === "ok" ? "ok" : "unknown");
const sample = (kind) => g("svg", { width: 26, height: 16, class: "sample", "aria-hidden": "true" }, g("rect", { x: 1.5, y: 1.5, width: 23, height: 13, rx: 3, class: `box ${kind}` }), kind === "hit" && g("path", { d: "M1.5 4.5v7", class: "flag" }));

// Text is cut where it really ends: its width is measured in the style it is drawn in.
let ruler = null;
function long(text, style) {
  ruler ??= document.body.appendChild(g("svg", { class: "graph unseen", "aria-hidden": "true" }, g("g", { class: "node" }, g("text"))));
  const probe = ruler.querySelector("text");
  probe.setAttribute("class", style);
  probe.textContent = text;
  return probe.getComputedTextLength();
}
function cut(text, style, room) {
  let n = text.length;
  while (n > 1 && long(n === text.length ? text : `${text.slice(0, n)}…`, style) > room) n--;
  return n === text.length ? text : `${text.slice(0, n).trimEnd()}…`;
}

function draw(nodes, edges, width) {
  const depth = [...new Set(nodes.map((n) => n.layer))].sort((a, b) => a - b), columns = depth.map((d) => nodes.filter((n) => n.layer === d));
  const across = Math.max(20, Math.min(64, (width - columns.length * 150) / Math.max(columns.length - 1, 1)));
  const wide = Math.max(126, Math.min(200, (width - 2 * EDGE - across * (columns.length - 1)) / columns.length)), place = new Map();
  const at = new Map(columns.flatMap((column, i) => column.map((n) => [n.id, i]))), ways = edges.filter(([a, b]) => at.has(a) && at.has(b)).map(([a, b]) => {
    // an edge that skips a column gets a lane of its own there, so it never runs behind a box
    const lanes = [];
    for (let i = at.get(a) + 1; i < at.get(b); i++) { const lane = { id: `${a}>${b}@${i}`, lane: true }; columns[i].push(lane); lanes.push(lane.id); }
    return [a, ...lanes, b];
  });
  const tall = (n) => (n.lane ? LANE : TALL), sum = (column) => column.reduce((s, n) => s + tall(n) + APART, -APART), height = Math.max(...columns.map(sum)) + 2 * EDGE;
  const before = new Map();
  for (const way of ways) way.slice(1).forEach((id, i) => before.set(id, [...(before.get(id) ?? []), way[i]]));
  columns.forEach((column, i) => {
    const middle = (id) => place.get(id).y + place.get(id).tall / 2, wish = new Map(column.map((n) => { const ys = (before.get(n.id) ?? []).filter((b) => place.has(b)).map(middle); return [n.id, ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : height / 2]; }));
    column.sort((a, b) => wish.get(a.id) - wish.get(b.id) || a.id.localeCompare(b.id));
    let y = (height - sum(column)) / 2;
    for (const n of column) { place.set(n.id, { n, x: EDGE + i * (wide + across), y, tall: tall(n) }); y += tall(n) + APART; }
  });
  const hot = (n) => n.root || n.hit, warm = (way) => hot(place.get(way[0]).n) && Boolean(place.get(way.at(-1)).n.hit);
  const total = Math.max(width, columns.length * wide + (columns.length - 1) * across + 2 * EDGE);
  const room = wide - 18;
  const line = (way) => way.slice(1).map((id, i) => {
    const [p, q] = [place.get(way[i]), place.get(id)], [x1, y1, x2, y2] = [p.x + wide, p.y + p.tall / 2, q.x, q.y + q.tall / 2], bend = Math.max(14, (x2 - x1) / 2);
    return `${i ? `L${x1} ${y1}` : `M${x1} ${y1}`}C${x1 + bend} ${y1} ${x2 - bend} ${y2} ${x2} ${y2}`;
  }).join("");
  return g("svg", { width: total, height, class: "graph", role: "group", "aria-label": `${count(nodes.length, "box", "boxes")}, from the sources on the left to the report on the right` },
    ways.toSorted((p, q) => warm(p) - warm(q)).map((way) => g("path", { d: line(way), class: warm(way) ? "edge hot" : "edge" })),
    [...place.values()].filter(({ n }) => !n.lane).map(({ n, x, y }) => {
      const kind = look(n), below = n.root ? "fault entered here" : n.why ? n.why : n.hit ? (n.kind === "report" ? "the report" : "built from it") : n.state === "ok" ? KIND[n.kind] : STATE[n.state];
      const name = long(n.id, "name") > room ? "name tight" : "name", said = `${n.id}, ${KIND[n.kind]}: ${[n.root && "the fault entered here", n.why ?? STATE[n.state], n.hit && "built from the damage"].filter(Boolean).join(", ")}`;
      return withTip(g("g", { transform: `translate(${x} ${y})`, class: `node ${kind}`, tabindex: 0, role: "img", "aria-label": said },
        g("rect", { width: wide, height: TALL, rx: 4, class: `box ${kind}` }), n.hit && !n.root && g("path", { d: `M0 9v${TALL - 18}`, class: "flag" }),
        g("text", { x: 11, y: 20, class: name }, cut(n.id, name, room)), g("text", { x: 11, y: 37, class: "below" }, cut(below, "below", room))),
      h("strong", null, n.id), sentence(KIND[n.kind]), n.root && "The fault entered here", n.why ? sentence(n.why) : sentence(STATE[n.state]), n.hit && "Built from the damaged data");
    }));
}
