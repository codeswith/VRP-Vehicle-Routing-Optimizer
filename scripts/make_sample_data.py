"""Generate reproducible sample supply-chain CSVs (Chicago metro). Usage: python make_sample_data.py"""
import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "sample-data"
FIELDS = ["id", "name", "type", "lat", "lon", "demand", "tw_start", "tw_end", "service_min", "parent"]


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def build(n_customers: int, seed: int, name: str) -> None:
    rnd = random.Random(seed)
    rows = [
        ["S1", "Joliet Manufacturing Plant", "supplier", 41.5250, -88.0817, 0, "", "", "", ""],
        ["S2", "Gary Packaging Supplier", "supplier", 41.5934, -87.3464, 0, "", "", "", ""],
        ["D1", "North Distribution Center (Skokie)", "depot", 42.0334, -87.7334, 0, "05:00", "21:00", "", "S1"],
        ["D2", "South Distribution Center (Harvey)", "depot", 41.6100, -87.6465, 0, "05:00", "21:00", "", "S2"],
    ]
    # clusters: (lat, lon, spread, weight)
    clusters = [(41.88, -87.63, 0.05, 0.35), (42.05, -87.85, 0.07, 0.20), (41.75, -87.70, 0.06, 0.20),
                (41.85, -88.10, 0.08, 0.15), (41.60, -87.45, 0.07, 0.10)]
    for i in range(1, n_customers + 1):
        lat0, lon0, sp, _ = rnd.choices(clusters, weights=[c[3] for c in clusters])[0]
        lat, lon = rnd.gauss(lat0, sp), rnd.gauss(lon0, sp * 1.3)
        demand = rnd.choice([8, 10, 12, 15, 18, 20, 24, 28, 32])
        kind = rnd.random()
        if kind < 0.45:      # morning delivery
            s = rnd.choice([420, 480, 540]); e = s + rnd.choice([180, 240])
        elif kind < 0.80:    # midday
            s = rnd.choice([600, 660, 720]); e = s + rnd.choice([180, 240, 300])
        else:                # all-day
            s, e = 420, 1020
        rows.append([f"C{i:03d}", f"Store {i:03d}", "customer", round(lat, 5), round(lon, 5), demand,
                     hhmm(s), hhmm(e), rnd.choice([8, 10, 12, 15, 20]), ""])
    # keep customers in a deliberately unsorted "dispatch order" (that is the legacy baseline's input order)
    head, cust = rows[:4], rows[4:]
    rnd.shuffle(cust)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(head + cust)
    print("wrote", name, len(head) + len(cust), "rows")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build(40, 7, "chicago_distribution_40.csv")
    build(90, 11, "chicago_distribution_90.csv")
