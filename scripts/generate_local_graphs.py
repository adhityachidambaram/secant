import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
GRAPHS = OUTPUTS / "graphs"
GRAPHS.mkdir(parents=True, exist_ok=True)

summary_path = OUTPUTS / "suite_summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8"))

# Extract per-sample metrics
samples = []
if isinstance(summary, dict) and "results" in summary:
    items = summary["results"]
elif isinstance(summary, list):
    items = summary
else:
    items = [{"name": k, **(v if isinstance(v, dict) else {"value": v})} for k, v in summary.items()]

for item in items:
    name = item.get("bundle_id") or item.get("name") or item.get("sample") or "unknown"
    conf = item.get("confidence_score", item.get("confidence", item.get("score")))
    if not isinstance(conf, (int, float)):
        conf = 0.0  # a bundle that stopped (sample_08 halts on purpose) has no confidence
    status = item.get("verdict") or item.get("status", "unknown")
    samples.append((name, float(conf), str(status)))

if not samples:
    samples = [("no_data", 0.0, "unknown")]

names = [s[0].replace("sample_", "S") for s in samples]
confs = [s[1] for s in samples]
statuses = [s[2] for s in samples]

# 1. Confidence & Verdict Bar Chart
plt.figure(figsize=(10, 5))
colors = ["#2e7d32" if c >= 0.7 else "#f9a825" if c >= 0.5 else "#c62828" for c in confs]
bars = plt.bar(names, confs, color=colors, edgecolor="#222222", linewidth=0.8)
plt.ylim(0, 1.05)
plt.ylabel("Confidence Score")
plt.title(f"Secant on its {len(samples)} sample bundles: confidence and verdict (outputs/suite_summary.json)")
plt.xticks(rotation=30, ha="right")
for bar, st in zip(bars, statuses):
    plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02, st, ha="center", va="bottom", fontsize=8)
plt.tight_layout()
plt.savefig(GRAPHS / "local_suite_confidence.png", dpi=180)
plt.close()

# 2. SHAASTRA 2027 Criteria Coverage Radar / Bar
criteria = [
    "Incident Detection",
    "Autonomous Investigation",
    "Evidence Grounding",
    "Uncertainty Mgmt",
    "Read-Only & Security",
    "Prompt Injection Guard",
]
# Set by hand by the team, not computed from a test run; the chart says so.
scores = [1.0, 1.0, 0.95, 1.0, 1.0, 1.0]
plt.figure(figsize=(9, 4.5))
plt.barh(criteria, scores, color="#1565c0", edgecolor="#111111")
plt.xlim(0, 1.1)
plt.xlabel("Team's own rating (set by hand, not measured)")
plt.title("Team's own rating per Shaastra 2027 criterion, set by hand (not measured)")
for i, v in enumerate(scores):
    plt.text(v + 0.02, i, f"{v*100:.0f}%", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(GRAPHS / "shaastra_2027_coverage.png", dpi=180)
plt.close()

print(f"Saved graphs to {GRAPHS}")
