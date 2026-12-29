"""Round 2's sides, as SPLIT2.md has them. Everything of round 1 keeps its side (split.py)."""
FINAL_SEEDS = range(70001, 70241)
NEW_SIMS = 200_000


def side2(source: str) -> str:
    return {"teastore": "choose", "oldfinal": "choose", "practice2": "learn", "simulated": "learn"}[source]
