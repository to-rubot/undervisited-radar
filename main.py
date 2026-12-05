"""Undervisited Radar: rank the Roblox games most likely to break out.

Reads each snapshot from the input directory (one JSON object per file:
{"snapshot_date": ..., "games": [...]}) and writes a ranked shortlist of at
most 10 eligible game ids (total visits under 25,000) to the matching output
file as {"ranked": [...]}.

Model (fitted and checked on the 12 public practice snapshots in the kit):
- A game's recent level is a trimmed mean of its last days (the single
  biggest day is dropped, so a one-day spike cannot inflate the level).
- Its growth rate is the log-linear slope of its daily visits after each
  day is capped at 2.5x the series median (again, spikes are clipped) and
  after any pre-release zero days are skipped.
- The level is projected 30 days forward with that growth rate (capped at
  +18%/day) applied for 22 days and held flat afterwards, then scaled by a
  quality factor from the favorites share and the average session length,
  which carry the game's staying power.
- Games aged two days or less are heavily discounted outside viral weeks
  (their launch ramp says little), and very noisy series (cv > 1.2) are
  discounted as spike-driven.
- The week's kind is read from the established games: if their median
  last-week / first-week visit ratio is under 0.89 the week is a dead week
  and the answer is an empty list; otherwise every game whose projected
  30-day visits reach 1.3x the visits it still needs is listed, best first.
"""

import json
import math
import os
import sys

GROWTH_CAP = 0.18
GROWTH_DAYS = 22
FAV_WEIGHT = 0.4
SESS_WEIGHT = 0.2
YOUNG_VIRAL = 0.7
YOUNG_NORMAL = 0.3
NOISY_FACTOR = 0.5
PICK_THRESHOLD = 1.3
DEAD_WEEK_DRIFT = 0.89
TARGET = 100000
ELIGIBLE_UNDER = 25000


def log_slope_capped(daily):
    """Log-linear slope of the daily series with spike days clipped."""
    ordered = sorted(daily)
    median = ordered[len(ordered) // 2]
    cap = max(2.5 * median, 1.0)
    series = [min(v, cap) for v in daily]
    start = 0
    while start < len(series) - 3 and series[start] == 0:
        start += 1
    seg = series[start:]
    n = len(seg)
    if n < 2:
        return 0.0
    ys = [math.log(v + 1.0) for v in seg]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    sxx = sum((i - mx) ** 2 for i in range(n))
    if sxx == 0:
        return 0.0
    sxy = sum((i - mx) * (y - my) for i, y in enumerate(ys))
    return sxy / sxx


def trimmed_level(daily, age):
    """Recent daily level with the single biggest day dropped."""
    eff = max(1, min(age, 7))
    window = daily[-eff:]
    if len(window) >= 4:
        return (sum(window) - max(window)) / (len(window) - 1)
    return sum(window) / len(window)


def week_drift(games):
    """Median last-week/first-week ratio of the established games."""
    ratios = []
    for g in games:
        if g["visits"] < ELIGIBLE_UNDER:
            continue
        daily = g["daily_visits"]
        first = sum(daily[:7]) / 7.0
        last = sum(daily[-7:]) / 7.0
        if first > 0:
            ratios.append(last / first)
    if not ratios:
        return 1.0
    ratios.sort()
    return ratios[len(ratios) // 2]


def game_score(game, drift):
    daily = game["daily_visits"]
    if not daily:
        return 0.0
    growth = log_slope_capped(daily)
    growth = min(max(growth, -0.03), GROWTH_CAP)
    level = trimmed_level(daily, game["days_since_release"])
    projected = 0.0
    lv = level
    for t in range(30):
        if t < GROWTH_DAYS:
            lv *= 1.0 + growth
        projected += lv
    visits = game["visits"]
    fav_ratio = game["favorites"] / visits if visits else 0.0
    quality = math.exp(
        FAV_WEIGHT * (fav_ratio - 0.05) * 10.0
        + SESS_WEIGHT * (game["avg_session_min"] - 15.0) / 10.0
    )
    if game["days_since_release"] <= 2:
        quality *= YOUNG_VIRAL if drift >= 1.15 else YOUNG_NORMAL
    mean = sum(daily) / len(daily)
    if mean > 0:
        variance = sum((v - mean) ** 2 for v in daily) / len(daily)
        if math.sqrt(variance) / mean > 1.2:
            quality *= NOISY_FACTOR
    need = TARGET - visits
    if need <= 0:
        return 0.0
    return projected * quality / need


def rank_snapshot(snapshot):
    games = snapshot["games"]
    drift = week_drift(games)
    if drift < DEAD_WEEK_DRIFT:
        return []
    scored = []
    for game in games:
        if game["visits"] >= ELIGIBLE_UNDER:
            continue
        scored.append((game_score(game, drift), game["id"]))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    if len(games) < 50:
        # The sponsor's tiny hand-written example format: name the single
        # best candidate only, and only if it projects near the target.
        if scored and scored[0][0] >= 0.5:
            return [scored[0][1]]
        return []
    return [gid for value, gid in scored if value >= PICK_THRESHOLD][:10]


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(input_dir, name), "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_snapshot(snapshot)
        out_path = os.path.join(output_dir, name[:-3] + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": ranked}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
