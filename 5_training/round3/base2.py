"""Today's weights and round 1's network on round 2's choosing side."""
import json
from pathlib import Path
import numpy as np
from judge import S, TODAY, by_rule, by_weights, line, mark, score, tables
from train import ALL
rows = tables(*ALL[1:], side="choose")
for name, f in (("today's weights", lambda t: by_weights(t, TODAY)), ("plain rule", by_rule)):
    out = mark(rows, [f(t) for t in rows]); print(f"{name:20} {score(out):.4f} first {score(out,'first'):.4f}\n    {line(out)}")
