#!/usr/bin/env python3
"""Compare weekend and weekday precipitation duration using the exported daily series."""
import argparse
import csv
import hashlib
import io
import json
import math
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

MANIFEST = "04d6344afa18377eb90e33abc70f3579af8d01b244b66d7b8ee9fe032d26de15"
DAILY = "68670cdb88a518704f1183cbf7e00ade02aad546a8391fe6ee448a7a40841468"
START, END = date(1991, 1, 7), date(2020, 12, 27)
SEED, DRAWS = 280, 20_000


def load(root):
    # No code from the study is imported. A files-only copy is sufficient.
    if (root / "research-pack.json").is_file():
        if hashlib.sha256((root / "research-pack.json").read_bytes()).hexdigest() != MANIFEST:
            raise ValueError("Unexpected baseline manifest")
        root = root / "files"
    data = (root / "daily.csv").read_bytes()
    if hashlib.sha256(data).hexdigest() != DAILY:
        raise ValueError("Unexpected daily.csv")
    days = []
    missing = 0
    for row in csv.DictReader(io.StringIO(data.decode("ascii"))):
        day = date.fromisoformat(row["date"])
        hours, gaps = int(row["hours"]), int(row["dr_missing"])
        if day != START + timedelta(days=len(days)) or hours not in (23, 24, 25):
            raise ValueError(f"Bad date or day length at {day}")
        value = row["dr_tenths_hour"]
        if not 0 <= gaps <= hours or (value == "") != (gaps > 0):
            raise ValueError(f"Inconsistent DR gaps at {day}")
        if value and not 0 <= int(value) <= 10 * hours:
            raise ValueError(f"Bad DR value at {day}")
        missing += gaps
        days.append((hours, None if gaps else 6 * int(value)))
    if len(days) != (END - START).days + 1 or len(days) % 7:
        raise ValueError("Unexpected coverage")
    return days, missing


def interval(blocks):
    # Each block holds the sum of weekly contrasts in tenths of a minute and its count.
    rng = random.Random(SEED)
    values = []
    for _ in range(DRAWS):
        total = count = 0
        for _ in blocks:
            diff, weeks = blocks[int(rng.random() * len(blocks))]
            total += diff
            count += weeks
        values.append(total / (10 * count))
    values.sort()

    def percentile(p):
        position = (DRAWS - 1) * p
        i = int(position)
        return values[i] + (values[i + 1] - values[i]) * (position - i)

    return [percentile(0.025), percentile(0.975)]


def bartlett(weekly, length, avg):
    # Summing squares of overlapping five-week residual sums and dividing by
    # five weights lag k by (5-k)/5. Pad both ends and leave missing slots at zero.
    errors = [0.0] * (length + 8)
    for i, diff in weekly.items():
        errors[i + 4] = diff / 10 - avg
    variance_sum = sum(sum(errors[i:i + 5]) ** 2 for i in range(length + 4)) / 5
    width = 1.96 * math.sqrt(variance_sum) / len(weekly)
    return [avg - width, avg + width]


def compare(days, missing):
    weekend = weekday = 0
    weekly = {}
    ordinary = []
    years = defaultdict(list)
    for i in range(len(days) // 7):
        week = days[7 * i:7 * (i + 1)]
        hours, minutes = zip(*week)
        if None in minutes:
            continue
        sat_sun, mon_fri = sum(minutes[5:]), sum(minutes[:5])
        weekend += sat_sun
        weekday += mon_fri
        # Ten times the daily mean difference keeps all counts exact until division.
        diff = 10 * sat_sun // 2 - 10 * mon_fri // 5
        weekly[i] = diff
        years[(START + timedelta(weeks=i)).year].append(diff)
        if all(h == 24 for h in hours):
            ordinary.append(diff)

    if sorted(years) != list(range(1991, 2021)):
        raise ValueError("Need at least one complete week in each year")
    blocks = [(sum(values), len(values)) for values in years.values()]
    n = len(weekly)
    total = sum(weekly.values())
    if total != 5 * weekend - 2 * weekday:
        raise ValueError("Paired and pooled totals disagree")
    estimate = total / (10 * n)
    low, high = interval(blocks)
    omitted = [(total - s) / (10 * (n - k)) for s, k in blocks]
    return {
        "baseline_manifest_sha256": MANIFEST,
        "daily_csv_sha256": DAILY,
        "station": 280, "field": "DR", "unit": "minutes per local day",
        "first_date": START.isoformat(), "last_date": END.isoformat(),
        "expected_hours": sum(d[0] for d in days), "missing_dr_hours": missing,
        "candidate_weeks": len(days) // 7, "excluded_weeks": len(days) // 7 - n,
        "complete_weeks": n,
        "weekend": {"days": 2*n, "minutes": weekend, "mean": weekend / (2*n)},
        "weekday": {"days": 5*n, "minutes": weekday, "mean": weekday / (5*n)},
        "weekend_minus_weekday": estimate,
        "bootstrap": {"block": "year of Monday", "seed": SEED, "draws": DRAWS,
                      "years": len(blocks), "interval_95": [low, high]},
        "direction": "longer" if low > 0 else "shorter" if high < 0 else "uncertain",
        "checks": {
            "bartlett_lag4_95": bartlett(weekly, len(days) // 7, estimate),
            "weeks_without_clock_changes": len(ordinary),
            "without_clock_changes": sum(ordinary) / (10 * len(ordinary)),
            "leave_one_year_out_range": [min(omitted), max(omitted)]
        }
    }


def rounded(x):
    if isinstance(x, dict):
        return {key: rounded(value) for key, value in x.items()}
    if isinstance(x, list):
        return [rounded(value) for value in x]
    return round(x, 6) if isinstance(x, float) else x


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="export root or directory containing daily.csv")
    print(json.dumps(rounded(compare(*load(cli.parse_args().folder))), indent=2))
