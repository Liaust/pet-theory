"""Rebuild daily.csv from three KNMI hourly archives. Source and terms in README.md."""
import argparse
import csv
import io
import sys
import urllib.request
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

BASE = "https://cdn.knmi.nl/knmi/map/page/klimatologie/gegevens/uurgegevens/"
# Hash the uncompressed members so ZIP timestamps do not affect the check.
MEMBERS = {
    "uurgeg_280_1991-2000": "68557dddd42ed84abb92d36a540eb1c4edc9e789b638232a624e538d756f8472",
    "uurgeg_280_2001-2010": "17d0a81205e0f24b44e3ce08bd037271839a7d1a54bcec70d143ef00df6b0384",
    "uurgeg_280_2011-2020": "102a4d589c21ea8a3f9dc7e329159dcb0e7fcd5483f6be3cffc93ccce765dc13",
}
START, STOP = date(1991, 1, 7), date(2020, 12, 28)
ZONE = ZoneInfo("Europe/Amsterdam")
HOUR = timedelta(hours=1)


def records(folder):
    for name, digest in MEMBERS.items():
        filename = name + ".zip"
        if folder is None:
            with urllib.request.urlopen(BASE + filename, timeout=60) as response:
                raw = response.read()
        else:
            raw = (folder / filename).read_bytes()
        with ZipFile(io.BytesIO(raw)) as archive:
            data = archive.read(name + ".txt")
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"{filename} data have changed. Check the source revision.")
        header = data.index(b"# STN,")
        lines = data[header + 2:].decode("ascii").splitlines()
        for row in csv.DictReader(lines, skipinitialspace=True):
            if row["STN"] != "280" or not 1 <= int(row["HH"]) <= 24:
                raise ValueError("Unexpected station or hour")
            day = date.fromisoformat(row["YYYYMMDD"])
            # HH=24 denotes 23:00–00:00 UT on the stamped day.
            start = datetime(day.year, day.month, day.day, int(row["HH"]) - 1, tzinfo=UTC)
            rh = int(row["RH"]) if row["RH"] else None
            dr = int(row["DR"]) if row["DR"] else None
            if (rh is not None and rh < -1) or (dr is not None and not 0 <= dr <= 10):
                raise ValueError(f"Unexpected precipitation code at {start}")
            yield start, (rh, dr)


def local_midnight_utc(day):
    return datetime(day.year, day.month, day.day, tzinfo=ZONE).astimezone(UTC)


def daily(rows):
    hourly = {}
    for start, observations in rows:
        if start in hourly:
            raise ValueError(f"Duplicate hour {start}")
        hourly[start] = observations
    for offset in range((STOP - START).days):
        day = START + timedelta(days=offset)
        first = local_midnight_utc(day)
        hours = (local_midnight_utc(day + timedelta(days=1)) - first) // HOUR
        observations = [hourly.get(first + i * HOUR, (None, None)) for i in range(hours)]
        amount, duration = zip(*observations)
        yield (
            day.isoformat(), hours,
            "" if None in amount else sum(max(x, 0) for x in amount),
            amount.count(-1), amount.count(None),
            "" if None in duration else sum(duration), duration.count(None),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--archives", type=Path, help="directory with the three KNMI ZIP files")
    source.add_argument("--download", action="store_true", help="read ZIP files directly from KNMI")
    args = parser.parse_args()
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["date", "hours", "rh_tenths_mm", "trace_hours", "rh_missing",
                     "dr_tenths_hour", "dr_missing"])
    writer.writerows(daily(records(args.archives)))
    sys.stdout.buffer.write(output.getvalue().encode("ascii"))
