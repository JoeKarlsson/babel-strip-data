"""Split the 351 nominees into an exploration half and a held-out half, once, before anyone looks at the data.

Phase 2 explores only the exploration half; every candidate finding is then checked on the held-out half
before it counts (NEXT-analysis-and-site.md). Split within each decade, since H1 is read by decade. The seed is fixed so the split never changes.

Usage: .venv/bin/python analysis/explore/split.py   (writes analysis/explore/split.csv)
"""

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261129

decade = {r["imdb_id"]: int(r["release_year"]) // 10 * 10 for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv"))}
films = sorted(decade)
rng = random.Random(SEED)
explore = set()
for d in sorted(set(decade.values())):  # half of each decade, so both halves cover every decade evenly
    in_decade = [f for f in films if decade[f] == d]
    explore.update(rng.sample(in_decade, (len(in_decade) + 1) // 2))
with open(ROOT / "analysis/explore/split.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["imdb_id", "half"])
    writer.writerows((imdb, "explore" if imdb in explore else "holdout") for imdb in films)
print(f"{len(explore)} explore, {len(films) - len(explore)} holdout")
