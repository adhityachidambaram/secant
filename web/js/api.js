// Every request the pages make. tests/test_web.py compares this list with the API itself.
let csrf = "";
let onSignedOut = () => {};
export const whenSignedOut = (fn) => { onSignedOut = fn; };

export class Problem extends Error {
  constructor(status, message, reference) {
    super(message);
    this.status = status;
    this.reference = reference;
  }
}

async function request(method, path, { query, body, headers } = {}) {
  const known = Object.entries(query ?? {}).filter(([, v]) => v !== undefined && v !== null && v !== "");
  let answer;
  try {
    answer = await fetch(path + (known.length ? `?${new URLSearchParams(known)}` : ""), {
      method, credentials: "same-origin", body: body && JSON.stringify(body),
      headers: { ...(body && { "content-type": "application/json" }), ...(method !== "GET" && { "x-csrf-token": csrf }), ...headers },
    });
  } catch {
    throw new Problem(0, "Secant can't be reached. Check that the service is running, then try again.");
  }
  if (answer.status === 204) return null;
  const said = await answer.json().catch(() => ({}));
  if (answer.ok) return said;
  if (answer.status === 401 && path !== "/api/session") onSignedOut();
  throw new Problem(answer.status, said.error ?? `the service answered ${answer.status}`, said.reference);
}
const get = (path, query, headers) => request("GET", path, { query, headers });
const send = (method, path, body) => request(method, path, { body });
const known = (me) => { csrf = me.csrf; return me; };
const safe = encodeURIComponent;

export const api = {
  me: () => get("/api/session").then(known),
  signIn: (name, password) => send("POST", "/api/session", { name, password }).then(known),
  signOut: () => send("DELETE", "/api/session"),
  changePassword: (old, fresh) => send("POST", "/api/session/password", { old, new: fresh }),
  users: () => get("/api/users"),
  addUser: (user) => send("POST", "/api/users", user),
  changeUser: (id, change) => send("PATCH", `/api/users/${id}`, change),
  projects: () => get("/api/projects"),
  addProject: (file) => send("POST", "/api/projects", { file }),
  check: (id, day) => send("POST", `/api/projects/${id}/check`, { day: day || null }),
  run: (id) => get(`/api/runs/${id}`),
  incidents: (status) => get("/api/incidents", { status, limit: 200 }),
  incident: (id, version) => get(`/api/incidents/${safe(id)}`, { version }),
  evidence: (id, piece, version, ticket) => get(`/api/incidents/${safe(id)}/evidence/${safe(piece)}`, { version }, ticket && { "x-review-ticket": ticket }),
  trace: (id, version) => get(`/api/incidents/${safe(id)}/trace`, { version }),
  startReview: (id) => send("POST", `/api/incidents/${safe(id)}/review`, {}),
  decide: (id, decision) => send("POST", `/api/incidents/${safe(id)}/decision`, decision),
  verify: (id) => send("POST", `/api/incidents/${safe(id)}/verify`, {}),
  search: (q) => get("/api/knowledge", { q }),
  examples: () => get("/api/examples"),
  runExample: (name) => send("POST", `/api/examples/${safe(name)}`, {}),
  upload: (files) => send("POST", "/api/uploads", { files }),
  audit: (before) => get("/api/audit", { before, limit: 100 }),
  health: () => get("/api/health"),
};
export const reportFile = (id, version, form) => `/api/incidents/${safe(id)}/report.${form}?version=${version}`;

// Follows a run step by step. Returns a function that stops following.
export function follow(id, onStep, onEnd, onLost) {
  const source = new EventSource(`/api/runs/${id}/events`);
  source.onmessage = (e) => onStep(JSON.parse(e.data));
  source.addEventListener("end", (e) => { source.close(); onEnd(JSON.parse(e.data)); });
  source.onerror = () => { if (source.readyState === EventSource.CLOSED) onLost(); };
  return () => source.close();
}
