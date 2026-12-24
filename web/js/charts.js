import { fitted, g, h, hideTip, showTip, wideTable, withTip } from "./dom.js";
import { amount, brief, count, day, nameOf, percent, sentence, signed } from "./words.js";

const AGREES = 0.005; // for a package that does not say how close is close enough

// Each row: the report rebuilt on the copy with one thing taken out. The line runs from the reported number to where it lands.
export function undoTable(court, picture) {
  const { repair, reference } = court, truth = reference?.value, within = reference?.within ?? AGREES;
  const start = court.attribution?.baseline ?? picture.alert.observed;
  const guilty = ["ROOT_CAUSE", "LIKELY_CAUSE"].includes(court.verdict) ? new Set(repair.members) : new Set();
  const alone = repair.alone.map((u) => ({ ...u, cause: guilty.has(u.undo), label: labelOf(u, picture.changes) }))
    .sort((a, b) => b.cause - a.cause || Math.abs((b.total ?? 0) - start) - Math.abs((a.total ?? 0) - start));
  const together = repair.members.length > 1 && { label: ["All of these together", ""], total: repair.value, cause: true, together: true, within_pct: court.attribution?.estimated_within_pct ?? 0 };
  if (together && repair.members.length === 2) together.label[0] = "Both together";
  const rows = [{ label: ["As reported", ""], total: start, first: true, within_pct: 0 }, ...alone, together].filter(Boolean);
  const seen = [...rows.map((r) => r.total), truth].filter((v) => v !== null && v !== undefined);
  const [low, high] = [Math.min(...seen), Math.max(...seen)], room = (high - low || Math.abs(high) || 1) * 0.07;
  const at = (v) => `${(100 * (v - low + room) / (high - low + 2 * room)).toFixed(2)}%`;
  const known = reference?.kind?.startsWith("independent"), word = known ? "Ledger" : "Usual level";

  const line = (r) => h("tr", { class: r.first ? "first" : r.cause ? "cause" : "other" },
    h("th", { scope: "row" }, h("span", { class: "what" }, r.label[0]), r.label[1] && h("span", { class: "note" }, r.label[1])),
    h("td", { class: "plot" }, track(r)),
    h("td", { class: "number" }, r.total === null || r.total === undefined ? h("span", { class: "note" }, r.first ? "no report" : "does not build")
      : h("span", { class: known && r.total !== start && agrees(r) ? "closed" : null }, amount(r.total))),
    h("td", { class: "number off" }, offBy(r)));
  const agrees = (r) => truth !== undefined && truth !== null && !r.within_pct && Math.abs(r.total - truth) <= within * Math.abs(truth);
  const offBy = (r) => (r.total === null || r.total === undefined || !truth ? "" : agrees(r) && !r.first ? h("strong", null, known ? "agrees" : "in its usual range")
    : `${r.within_pct ? "about " : ""}${percent(Math.abs(r.total - truth) / Math.abs(truth))} ${r.total > truth ? "over" : "under"}`);

  function track(r) {
    const svg = g("svg", { class: "track", "aria-hidden": "true" }, truth !== null && truth !== undefined && g("line", { x1: at(truth), x2: at(truth), y1: 0, y2: "100%", class: "truth" }));
    if (start !== null && start !== undefined) svg.append(g("line", { x1: at(start), x2: at(start), y1: r.first ? "50%" : 0, y2: "100%", class: "from" }));
    if (r.total === null || r.total === undefined) return svg;
    if (!r.first && start !== null && start !== undefined) svg.append(g("line", { x1: at(start), x2: at(r.total), y1: "50%", y2: "50%", class: "way", pathLength: 1 }));
    if (r.within_pct) svg.append(g("line", { x1: at(Math.max(r.total * (1 - r.within_pct / 100), low - room)), x2: at(Math.min(r.total * (1 + r.within_pct / 100), high + room)), y1: "50%", y2: "50%", class: "about" }));
    svg.append(g("circle", { cx: at(r.total), cy: "50%", r: r.first ? 5 : 6, class: "lands" }));
    return svg;
  }
  const near = truth !== null && truth !== undefined && parseFloat(at(truth));
  return h("div", { class: "undo" },
    h("table", { class: "ruler" },
      h("caption", { class: "unseen" }, "What the report says after each undo on the read-only copy"),
      h("thead", null, h("tr", null, h("th", { scope: "col" }, "Undone on the copy"),
        h("th", { scope: "col", class: "plot" }, near !== false && g("svg", { class: "axis", role: "img", "aria-label": `${word} ${amount(truth)}` },
          g("text", { x: near > 80 ? "100%" : near < 20 ? 0 : `${near}%`, y: 14, "text-anchor": near > 80 ? "end" : near < 20 ? "start" : "middle" }, `${word} ${amount(truth)}`),
          g("line", { x1: `${near}%`, x2: `${near}%`, y1: 19, y2: "100%", class: "truth" }))),
        h("th", { scope: "col", class: "number" }, "The report says"), h("th", { scope: "col", class: "number off" }, word === "Ledger" ? "Against the ledger" : "Against usual"))),
      h("tbody", null, rows.map(line))));
}

function labelOf(undo, changes) {
  if (undo.suspects.length) {
    const change = changes.find((c) => c.id === undo.suspects[0]);
    return [`Without ${undo.suspects.map((s) => nameOf(s, changes)).join(" and ")}`, change?.summary ?? ""];
  }
  const how = undo.what.replace(new RegExp(`^${undo.undo.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} `), "");
  return [`Rows of ${undo.undo} repaired`, how];
}

function ticks(low, high, wanted = 4) {
  const raw = (high - low) / wanted || Math.abs(high) || 1, size = 10 ** Math.floor(Math.log10(raw));
  const step = size * [1, 2, 2.5, 5, 10].find((m) => m * size >= raw), found = [];
  for (let v = Math.ceil(low / step) * step; v <= high + step * 1e-6; v += step) found.push(v);
  return found;
}

// The ledger is the broad track, the report the thin line that should run inside it.
export function totalsChart(totals, word = "Ledger", within = AGREES) {
  const known = totals.filter((t) => t.report !== null || t.ledger !== null), last = known.at(-1);
  const draw = (width) => {
    const narrow = width < 560, height = 250, left = 52, right = width - (narrow ? 14 : 132), top = narrow ? 34 : 16, base = height - 30;
    const values = known.flatMap((t) => [t.report, t.ledger]).filter((v) => v !== null), low = Math.min(...values), high = Math.max(...values), room = (high - low || high || 1) * 0.1;
    const x = (i) => left + (right - left) * (known.length > 1 ? i / (known.length - 1) : 0.5), y = (v) => base - (base - top) * (v - low + room) / (high - low + 2 * room);
    const path = (key) => known.reduce((d, t, i) => (t[key] === null ? d : `${d}${i && known[i - 1][key] !== null ? "L" : "M"}${x(i).toFixed(1)} ${y(t[key]).toFixed(1)}`), "");
    const every = Math.max(1, Math.ceil(known.length / (width / 90))), off = last.report !== null && last.ledger !== null && Math.abs(last.report - last.ledger) > within * Math.abs(last.ledger);
    const hair = g("line", { y1: top, y2: base, class: "hair", visibility: "hidden" });
    let labels = [["ledger", word], ["report", "Report"]].filter(([key]) => last[key] !== null).map(([key, name]) => ({ key, name, y: y(last[key]) + 5 })).sort((a, b) => a.y - b.y);
    if (labels.length === 2 && labels[1].y - labels[0].y < 34) labels = labels.map((l, i) => ({ ...l, y: (labels[0].y + labels[1].y) / 2 + (i ? 17 : -17) }));
    const pick = (i, cx, cy) => {
      const t = known[i];
      hair.setAttribute("x1", x(i)); hair.setAttribute("x2", x(i)); hair.setAttribute("visibility", "visible");
      showTip(cx, cy, h("strong", null, day(t.day)), `Report ${t.report === null ? "not built" : amount(t.report)}`, `${word} ${t.ledger === null ? "not known" : amount(t.ledger)}`,
        t.report !== null && t.ledger !== null && `Off by ${signed(t.report - t.ledger)}`);
    };
    let focused = known.length - 1;
    const leave = () => { hair.setAttribute("visibility", "hidden"); hideTip(); };
    const svg = g("svg", { width, height, class: "totals", tabindex: 0, role: "img", "aria-label": `Report and ${word.toLowerCase()} by day, ${count(known.length, "day")}. ${sentence(gapText(last, word, within))}. Arrow keys read single days.` },
      ticks(low, high).map((v) => [g("line", { x1: left, x2: right, y1: y(v), y2: y(v), class: "grid" }), g("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, brief(v))]),
      known.map((t, i) => (known.length - 1 - i) % every === 0 && g("text", { x: x(i), y: height - 8, "text-anchor": i === known.length - 1 && narrow ? "end" : "middle", class: "tick" }, day(t.day, false))),
      g("path", { d: path("ledger"), class: "ledger" }), g("path", { d: path("report"), class: "report" }),
      off && g("line", { x1: x(known.length - 1), x2: x(known.length - 1), y1: y(last.report), y2: y(last.ledger), class: "gap" }),
      last.report !== null && g("circle", { cx: x(known.length - 1), cy: y(last.report), r: 5, class: off ? "end off" : "end" }),
      hair,
      narrow ? [g("line", { x1: left, x2: left + 18, y1: 12, y2: 12, class: "ledger" }), g("text", { x: left + 26, y: 17 }, word), g("line", { x1: left + 90, x2: left + 108, y1: 12, y2: 12, class: "report" }), g("text", { x: left + 116, y: 17 }, "Report")]
        : labels.map((l) => g("text", { x: right + 14, y: l.y, class: l.key === "report" ? "strong" : null }, l.name, g("tspan", { x: right + 14, dy: 15, class: "tick" }, amount(last[l.key])))));
    svg.addEventListener("pointermove", (e) => {
      const at = e.clientX - svg.getBoundingClientRect().left;
      pick(Math.max(0, Math.min(known.length - 1, Math.round((at - left) / ((right - left) / Math.max(known.length - 1, 1))))), e.clientX, e.clientY);
    });
    svg.addEventListener("pointerleave", leave);
    svg.addEventListener("blur", leave);
    svg.addEventListener("keydown", (e) => {
      if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
      e.preventDefault();
      focused = Math.max(0, Math.min(known.length - 1, focused + (e.key === "ArrowLeft" ? -1 : 1)));
      const box = svg.getBoundingClientRect();
      pick(focused, box.left + x(focused), box.top + 40);
    });
    return svg;
  };
  return h("div", null, fitted(draw),
    h("details", null, h("summary", null, "Show the numbers"), wideTable({ class: "lines slim" },
      h("thead", null, h("tr", null, ["Day", "Report", word, "Off by"].map((t, i) => h("th", { scope: "col", class: i ? "number" : null }, t)))),
      h("tbody", null, known.toReversed().map((t) => h("tr", null, h("th", { scope: "row" }, day(t.day)), h("td", { class: "number" }, t.report === null ? "not built" : amount(t.report)),
        h("td", { class: "number" }, amount(t.ledger)), h("td", { class: "number" }, t.report !== null && t.ledger !== null ? signed(Math.round(100 * (t.report - t.ledger)) / 100) : "")))))));
}

export function gapText({ report, ledger }, word = "Ledger", within = AGREES) {
  if (report === null || report === undefined) return "the report was not built";
  if (!ledger) return `the report says ${amount(report)}`;
  const gap = report - ledger;
  return Math.abs(gap) <= within * Math.abs(ledger) ? `the report ${word === "Ledger" ? "agrees with the ledger" : "is in its usual range"}` : `the report is ${amount(Math.abs(gap))} ${gap < 0 ? "below" : "above"} the ${word.toLowerCase()}`;
}

const MEASURES = [["rows", "Rows", /^(rows|no rows)/], ["mean", "Average value", /^mean/], ["dup_share", "Repeated rows", /^duplicate/]];

// Every table on the way to the report, with its own history. A red end is a day unlike the days before it.
export function tableHistory(picture) {
  const nodes = new Map(picture.nodes.map((n) => [n.id, n]));
  const names = Object.keys(picture.tables).sort((a, b) => (nodes.get(a)?.layer ?? 0) - (nodes.get(b)?.layer ?? 0) || a.localeCompare(b));
  const cell = (table, [key, label, pattern]) => {
    const seen = picture.tables[table].filter((d) => d[key] !== null && d[key] !== undefined), why = nodes.get(table)?.state === "abnormal" ? nodes.get(table).why ?? "" : "";
    if (!seen.length) return h("td", null, h("span", { class: "note" }, "not measured"));
    const past = seen.filter((d) => d.day < picture.day).map((d) => d[key]), last = seen.at(-1), now = last.day === picture.day ? last[key] : null, odd = pattern.test(why), show = key === "dup_share" ? percent : amount;
    const usual = past.length ? `Usually ${show(Math.min(...past))}${Math.max(...past) > Math.min(...past) ? ` to ${show(Math.max(...past))}` : ""}` : "No earlier day";
    return h("td", { class: odd ? "odd" : null }, withTip(h("span", { class: "history", tabindex: 0, role: "img", "aria-label": `${table}, ${label.toLowerCase()}: ${now === null ? "none that day" : show(now)}. ${usual}.` }, spark(seen.map((d) => d[key]), odd), h("span", null, now === null ? "none that day" : show(now))), h("strong", null, `${now === null ? "None" : show(now)} on ${day(picture.day, false)}`), usual, odd && sentence(why)));
  };
  return wideTable({ class: "lines history-table" }, h("thead", null, h("tr", null, h("th", { scope: "col" }, "Table"), MEASURES.map(([, label]) => h("th", { scope: "col" }, label)))),
    h("tbody", null, names.map((t) => h("tr", null, h("th", { scope: "row" }, t), MEASURES.map((m) => cell(t, m))))));
}

function spark(values, odd) {
  const [w, t] = [104, 26], low = Math.min(...values), span = Math.max(...values) - low;
  const x = (i) => 4 + (w - 10) * (values.length > 1 ? i / (values.length - 1) : 1), y = (v) => (span ? t - 5 - (t - 10) * (v - low) / span : t / 2);
  return g("svg", { width: w, height: t, class: "spark", "aria-hidden": "true" }, g("polyline", { points: values.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ") }),
    g("circle", { cx: x(values.length - 1), cy: y(values.at(-1)), r: 3.5, class: odd ? "odd" : null }));
}
