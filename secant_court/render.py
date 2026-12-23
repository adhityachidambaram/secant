"""Human-readable view of a package: one screen first (what broke, why, what to change, confidence), detail below."""
from __future__ import annotations

import html
import json
from pathlib import Path

E = lambda x: html.escape(str(x if x is not None else ""))
CSS = """body{font:16px/1.5 Inter,system-ui,sans-serif;margin:0;background:#fff;color:#111}main{max-width:1000px;margin:auto;padding:16px}
.top{background:#1240e0;color:#fff;padding:16px}.top h1{margin:0;font-size:24px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:16px 0}
.card{border:1px solid #ccd;padding:12px;border-radius:6px}.card b{display:block;font-size:13px;color:#456}.band{font-weight:700}
.HIGH{color:#0a7a33}.MEDIUM{color:#a76a00}.LOW{color:#b3261e}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #dde;padding:6px;text-align:left;vertical-align:top}
details{margin:10px 0}summary{cursor:pointer;font-weight:600}pre{background:#f3f5fb;padding:10px;overflow-x:auto}.gate button{padding:10px 16px;margin-right:8px;font-size:15px}
@media(prefers-color-scheme:dark){body{background:#0a0d18;color:#e8eaf2}.card{border-color:#334}pre{background:#151a2c}td,th{border-color:#2a3048}}"""


def page(pkg: dict, bundle_name: str = "") -> str:
    rec = pkg.get("recommendation") or {}
    s = pkg.get("suspects", {})
    ev = {e["id"]: e for e in pkg.get("evidence", [])}
    rows = "".join(f"<tr><td>{E(k)}</td><td>{E(v['verdict'])}</td><td>{E(v.get('summary'))}</td><td>" +
                   "<br>".join(f"{E(t)}: {E(r[0])}, {E(r[1])}" for t, r in v["tests"].items()) + "</td></tr>" for k, v in s.items())
    evr = "".join(f"<tr id='{E(i)}'><td>{E(i)}</td><td>{E(e['kind'])}</td><td>{E(json.dumps(e['detail'], default=str)[:300])}</td></tr>" for i, e in ev.items())
    tl = "".join(f"<tr><td>{E(t['at'])}</td><td>{E(t['what'])}</td></tr>" for t in pkg.get("timeline", []))
    tr = "".join(f"<tr><td>{E(t.get('step'))}</td><td>{E(t.get('suspect', ''))}</td><td>{E(t.get('test', ''))} {E(t.get('result', t.get('verdict', '')))}</td><td>{E(t.get('why', t.get('detail', '')))}</td><td>{E(t.get('prev'))}</td></tr>" for t in pkg.get("trace", []))
    cmd = lambda d: f"python -m secant_court decide {bundle_name}.package.json {d} --name YOUR_NAME --reason '...' --plan {rec.get('plan_hash', '')}"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Secant package {E(pkg.get('alert'))}</title><style>{CSS}</style></head><body><div class="top"><h1>Incident {E(pkg.get('alert'))}: {E(pkg.get('verdict'))}</h1>
<div>{E(pkg.get('severity', {}).get('level'))} · {E(pkg.get('severity', {}).get('reason'))}</div></div><main>
<div class="grid"><div class="card"><b>What broke</b>{E(pkg.get('first_affected'))} first; alert on {E(pkg.get('causal_chain', [''])[-1] if pkg.get('causal_chain') else '')}</div>
<div class="card"><b>Why (root cause)</b>{E(pkg.get('root'))}<br>{E(pkg.get('root_summary'))}</div>
<div class="card"><b>What to change (proposed, not applied)</b>{E(rec.get('summary'))}</div>
<div class="card"><b>Confidence</b><span class="band {E(pkg.get('band'))}">{E(pkg.get('band'))} {E(pkg.get('confidence'))}</span><br>Domain: {E(pkg.get('domain'))}</div></div>
<p>Missing evidence: {E(', '.join(pkg.get('missing_evidence') or []) or 'none')} · Other confirmed: {E(', '.join(pkg.get('others_confirmed') or []) or 'none')} · Plausible: {E(', '.join(pkg.get('others_plausible') or []) or 'none')}</p>
<p>Flags: {E(len(pkg.get('injection_flags') or []))} planted instruction(s) ignored · {E(pkg.get('secrets_masked'))} secret(s) masked · writes refused: {E(len(pkg.get('write_attempts') or []))}</p>
<div class="gate"><b>Decision (Secant applies nothing)</b><br>
<button onclick="navigator.clipboard.writeText(this.dataset.c)" data-c="{E(cmd('approve'))}">Approve</button>
<button onclick="navigator.clipboard.writeText(this.dataset.c)" data-c="{E(cmd('reject'))}">Reject</button>
<button onclick="navigator.clipboard.writeText(this.dataset.c)" data-c="{E(cmd('send_back'))}">Send back</button>
<small>Each button copies the command that records your decision against plan hash {E(rec.get('plan_hash'))}.</small></div>
<details><summary>Suspect board: every suspect, its tests and verdict</summary><table><tr><th>Suspect</th><th>Verdict</th><th>Summary</th><th>Tests</th></tr>{rows}</table></details>
<details><summary>Proposed change, validation, risks and rollback</summary><pre>{E(rec.get('patch') or rec.get('summary'))}</pre>
<p>Validation: {E(json.dumps(rec.get('validation'), default=str))}</p><p>Risks: {E('; '.join(rec.get('risks', [])))}</p><p>Rollback: {E(rec.get('rollback'))}</p><p>Status: {E(rec.get('status'))}</p></details>
<details><summary>Timeline</summary><table>{tl}</table></details>
<details><summary>Evidence ({len(ev)})</summary><table>{evr}</table></details>
<details><summary>Reasoning trace (hash-chained, head {E(pkg.get('trace_head'))})</summary><table><tr><th>Step</th><th>Suspect</th><th>Test</th><th>Why</th><th>Prev hash</th></tr>{tr}</table></details>
<details><summary>Usage</summary><pre>{E(json.dumps(pkg.get('usage'), indent=1))}</pre></details>
</main></body></html>"""
