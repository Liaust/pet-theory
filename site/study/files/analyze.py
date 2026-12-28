"""Offline, pre-specified comparison at KNMI station 280. Prints JSON."""
import csv
import json
import random
from collections import Counter
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
from statistics import mean, quantiles

START, STOP = date(1991, 1, 7), date(2020, 12, 28)
SEED, DRAWS = 280, 20_000
DATA = Path(__file__).with_name("daily.csv")


def read_days(path=DATA):
    with path.open(newline="", encoding="ascii") as stream:
        days = list(csv.DictReader(stream))
    if len(days) != (STOP - START).days:
        raise ValueError("Unexpected date count")
    for offset, row in enumerate(days):
        if date.fromisoformat(row["date"]) != START + timedelta(days=offset):
            raise ValueError(f"Date out of sequence at row {offset + 2}")
        hours, gaps = int(row["hours"]), int(row["rh_missing"])
        if hours not in (23, 24, 25) or not 0 <= gaps <= hours:
            raise ValueError(f"Invalid hour count on {row['date']}")
        if (row["rh_tenths_mm"] == "") != (gaps > 0):
            raise ValueError(f"Inconsistent missing data on {row['date']}")
        if ((not gaps and int(row["rh_tenths_mm"]) < 0)
                or not 0 <= int(row["trace_hours"]) <= hours - gaps):
            raise ValueError(f"Invalid precipitation on {row['date']}")
    return days


def complete_weeks(days, field):
    weeks = {}
    for i in range(0, len(days), 7):
        week = days[i:i + 7]
        if all(row[field] != "" for row in week):
            weeks[date.fromisoformat(week[0]["date"])] = week
    return weeks


def contrast(week, field):
    """Return hundredths of the daily unit. Input values are in tenths."""
    values = [int(row[field]) for row in week]
    return 5 * sum(values[5:]) - 2 * sum(values[:5])


def year_bootstrap(contrasts):
    """Resample all weeks of a year together. Years may differ in length."""
    totals, counts = Counter(), Counter()
    for monday, value in contrasts.items():
        totals[monday.year] += value
        counts[monday.year] += 1
    years = sorted(counts)
    if years != list(range(1991, 2021)):
        raise ValueError("At least one year has no complete weeks")
    rng = random.Random(SEED)
    estimates = []
    for _ in range(DRAWS):
        sample = rng.choices(years, k=len(years))
        estimates.append(sum(totals[y] for y in sample) / sum(counts[y] for y in sample) / 100)
    cuts = quantiles(estimates, n=40, method="inclusive")
    return [cuts[0], cuts[-1]]


def autocorrelation_interval(contrasts, lag=4):
    """Bartlett HAC variance of the mean. Pairs use exact calendar lags."""
    avg = mean(contrasts.values()) / 100
    residuals = {m: value / 100 - avg for m, value in contrasts.items()}
    variance_sum = sum(x*x for x in residuals.values())
    for k in range(1, lag + 1):
        gap = timedelta(weeks=k)
        pairs = sum(x * residuals.get(m + gap, 0) for m, x in residuals.items())
        variance_sum += 2 * (1 - k / (lag + 1)) * pairs
    half_width = 1.96 * sqrt(variance_sum) / len(residuals)
    return [avg - half_width, avg + half_width]


def group(rows):
    tenths = sum(int(row["rh_tenths_mm"]) for row in rows)
    return {"days": len(rows), "total_mm": tenths / 10,
            "mean_mm_day": tenths / (10 * len(rows)),
            "trace_hours": sum(int(row["trace_hours"]) for row in rows)}


def analyze(days):
    amount = "rh_tenths_mm"
    weeks = complete_weeks(days, amount)
    differences = {m: contrast(w, amount) for m, w in weeks.items()}
    estimate = mean(differences.values()) / 100
    low, high = year_bootstrap(differences)
    weekend = group([row for w in weeks.values() for row in w[5:]])
    weekday = group([row for w in weeks.values() for row in w[:5]])
    ordinary = [differences[m] for m, w in weeks.items()
                if all(int(row["hours"]) == 24 for row in w)]
    deleted = [mean(x for m, x in differences.items() if m.year != year) / 100
               for year in range(1991, 2021)]
    return {
        "station": 280, "place": "Groningen Airport Eelde",
        "first_date": days[0]["date"], "last_date": days[-1]["date"],
        "timezone": "Europe/Amsterdam",
        "candidate_weeks": len(days) // 7, "complete_weeks": len(weeks),
        "excluded_weeks": len(days) // 7 - len(weeks),
        "expected_hours": sum(int(r["hours"]) for r in days),
        "missing_rh_hours": sum(int(r["rh_missing"]) for r in days),
        "day_lengths_hours": dict(Counter(r["hours"] for r in days)),
        "weekend": weekend, "weekday": weekday,
        "difference_mm_day": estimate,
        "bootstrap_95_mm_day": [low, high],
        "bootstrap": {"block": "year of Monday", "seed": SEED, "draws": DRAWS},
        "direction": "wetter" if low > 0 else "drier" if high < 0 else "uncertain",
        "checks": {
            "hac_lag4_95_mm_day": autocorrelation_interval(differences),
            "weeks_without_clock_changes": len(ordinary),
            "without_clock_changes_mm_day": mean(ordinary) / 100,
            "leave_one_year_out_mm_day": [min(deleted), max(deleted)],
            "trace_bounds_mm_day": [
                estimate - 0.05 * weekday["trace_hours"] / weekday["days"],
                estimate + 0.05 * weekend["trace_hours"] / weekend["days"],
            ],
        },
    }


def rounded(value):
    """Suppress insignificant floating-point variation across Python versions."""
    if isinstance(value, dict):
        return {key: rounded(x) for key, x in value.items()}
    if isinstance(value, list):
        return [rounded(x) for x in value]
    return round(value, 6) if isinstance(value, float) else value


if __name__ == "__main__":
    print(json.dumps(rounded(analyze(read_days())), indent=2))
