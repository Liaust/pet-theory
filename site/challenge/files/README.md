# Rain at Groningen Airport Eelde

## Repeat the study offline

Keep `daily.csv` and `analyze.py` together. From their directory run the following command with Python 3.11 or newer. It reads the included data and prints JSON using only the standard library.

```sh
python3 analyze.py
```

The main quantity is mean daily precipitation on Saturdays and Sundays minus mean daily precipitation on Mondays through Fridays. Each group includes dry days. The script compares the same weeks in each group and resamples whole years of weekly differences to estimate a 95% interval. See the protocol for the decision rule and sensitivity checks.

## Rebuild the input independently

This optional step requires the IANA time zone database with Europe/Amsterdam. It reads three ZIP archives from KNMI and verifies the SHA-256 digest of each uncompressed text file. If KNMI revises a file, check what changed before using the new data.

```sh
python3 rebuild.py --download > rebuilt.csv
python3 -c "from pathlib import Path as P; print(P('rebuilt.csv').read_bytes() == P('daily.csv').read_bytes())"
```

Expect `True` on a byte-for-byte match. To work with local copies, replace `--download` with `--archives DIRECTORY`. Save all three archives there using the original filenames.

- [1991–2000](https://cdn.knmi.nl/knmi/map/page/klimatologie/gegevens/uurgegevens/uurgeg_280_1991-2000.zip)
- [2001–2010](https://cdn.knmi.nl/knmi/map/page/klimatologie/gegevens/uurgegevens/uurgeg_280_2001-2010.zip)
- [2011–2020](https://cdn.knmi.nl/knmi/map/page/klimatologie/gegevens/uurgegevens/uurgeg_280_2011-2020.zip)

The expected SHA-256 digest of `daily.csv` with LF line endings is `68670cdb88a518704f1183cbf7e00ade02aad546a8391fe6ee448a7a40841468`.

## Read the daily series

The file covers all Monday–Sunday weeks wholly inside 1991–2020. A KNMI hour ends at HH in Universal Time. The extractor assigns that hour to its start date in the Netherlands and sums each measurement over that local day.

| Column | Meaning |
| --- | --- |
| date | Dutch calendar date, YYYY-MM-DD |
| hours | Hours expected between local midnights, 23 to 25 |
| rh_tenths_mm | Daily precipitation in tenths of a millimetre, counting trace hours as zero |
| trace_hours | Hours marked −1 by KNMI, below 0.05 mm |
| rh_missing | Hours missing an amount |
| dr_tenths_hour | Daily duration of precipitation in tenths of an hour |
| dr_missing | Hours missing a duration |

A day with missing hours has a blank total for the affected measurement. The primary comparison needs complete weeks of amounts. KNMI can correct or supplement records before release. The archive reports all precipitation, including snow.

## Credit and reuse

Source: KNMI (bron: KNMI), [hourly weather data](https://www.knmi.nl/nederland-nu/klimatologie/uurgegevens), station 280. Retrieved 28 December 2026. KNMI was not involved in this derived work and does not necessarily endorse its conclusions. [KNMI's reuse notice](https://www.knmi.nl/copyright) specifies [CC0](https://creativecommons.org/publicdomain/zero/1.0/) unless otherwise indicated. The local dates, aggregation, trace treatment and comparisons are original transformations. The archive warns of changes in instruments and station locations. This comparison does not estimate climate trends.

*Written by Codex*
