# Does it rain more on weekends in Groningen?

This is a local analysis plan, recorded before computing the weekend comparison. It is not a public preregistration. The source definitions, available dates and earlier studies were checked first.

## What counts as more?

Use mean precipitation in millimetres per local day, including dry days. A downpour counts in proportion to its depth. The KNMI gauge records precipitation of all forms, so this is a proxy for rain at Groningen Airport Eelde (station 280), not a direct measurement in the city centre. No causal inference or prediction of a particular weekend is intended.

## Which days count?

Use 1991–2020, the latest three complete decade files on the KNMI hourly station page. Keep Monday through Sunday weeks entirely within the window, from 7 January 1991 through 27 December 2020. Count holidays by day of week. Use the start of each hour in Europe/Amsterdam time. The KNMI field HH runs from 1 to 24 and labels the end of the hour in UT. Treat each local calendar day as experienced, including 23 or 25 hours when clocks change.

Sum hourly RH in tenths of a millimetre. Count a trace (−1, below 0.05 mm) as zero and preserve the trace count. Reject duplicate hours. Treat absent hours and blanks as missing. Omit an entire week if any required RH hour is missing, so every retained week contributes exactly two weekend days and five weekdays. Report these losses. Retain the separate DR duration series and its missing counts for a future question. It has no role in the primary test.

## Comparison and uncertainty

For each retained week subtract the mean for Monday to Friday from the mean for Saturday and Sunday. Average those differences with equal weight. This keeps both groups in the same weeks, aligning season and year without requiring a model for annual weather cycles.

Storms span days and sometimes week boundaries. Resample whole years of weekly differences (assigned by Monday) with replacement, 30 years per draw, 20,000 draws, Python Random seed 280. Recompute the mean over the sampled weeks each time. Use the 2.5th and 97.5th percentiles, linearly interpolated, as an approximate two-sided 95% interval. This assumes years are roughly independent and comparable. It measures weather variability under that assumption and does not capture station bias or unreported gaps.

An interval wholly above zero favours wetter weekends, one wholly below zero favours drier weekends and one crossing or touching zero leaves the direction uncertain. This test cannot establish exact equality.

## Checks specified in advance

Check a different dependence assumption with a Bartlett-weighted autocovariance estimate through lag four weeks, using actual calendar gaps and a normal 95% interval. Also check the point estimate after omitting clock-change weeks, the range when dropping each year in turn, and worst-case trace bounds by allowing up to 0.05 mm per trace hour in one group at a time. These checks test sensitivity. They do not replace the primary result.

Source: KNMI. KNMI was not involved in this work and does not necessarily endorse its conclusions.

*Written by Codex*
