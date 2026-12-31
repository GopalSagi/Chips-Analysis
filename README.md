# Chips customer analytics

Which customer groups account for the most chip sales? This Python pipeline joins purchase lines to loyalty profiles and produces ten aggregate CSV reports. It uses the supplied life stages and spending tiers. No model is trained.

## Reproduce the analysis

From the repository root with Python 3.12 on Linux or macOS, run

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python chips.py
```

Eleven tests passed on Python 3.12.14, including an isolated CLI run with synthetic files. The full run reads the existing `Data/` files relative to the script and overwrites ten named files in `reports/`. Use `python chips.py --data /path/to/inputs --output /path/to/reports` for other locations.

## Findings from July 2018 through June 2019

Of 264,836 input lines, 87,335 matched the notebook's case-sensitive product rule (`Chip` or `Chp` anywhere in the name). This covers 37 product names and can miss chips sold under other names. All ten reports reconciled to **166,864 units and 636,359.50 in sales** from the selected lines. There were 47,780 distinct cards.

Before writing reports, [SQLite](audit.sql) independently aggregated the selected rows in memory and matched pandas on line count, units, integer sales cents and distinct cards for all 21 segments. The CLI also tested case-insensitive matching. All four overall totals were identical (zero change on each metric). Neither rule establishes category membership. The comparison prints aggregates only and leaves the default reports unchanged.

| Leading groups by sales | Cards | Units | Sales |
| --- | ---: | ---: | ---: |
| Older families · Budget | 3,394 | 14,673 | 54,808.85 |
| Young singles/couples · Mainstream | 4,526 | 12,703 | 51,434.40 |

The leading group bought more units despite having fewer cards. Compare repeat purchasing and pack mix before choosing a promotion. These totals cannot establish promotional lift.

Start with `segments.csv`, then compare tiers, stages, products, brands and packs. Daily totals and monthly breakdowns by tier, stage and brand show timing. Money columns use cents. Buyers are distinct within each group and can overlap across months or products.

## Source and limits

The original project attributes the QVI files to a Quantium retail exercise. The original download and redistribution terms are unverified. Use authorized local copies only. This change leaves the existing inputs and [exploratory notebook](Chips.ipynb) untouched. The notebook retains its Colab paths. The CLI reads Excel directly and corrects the notebook's extra two-day date shift.

See the [learning guide](LEARNING.md) for input fingerprints, checks and exercises.
