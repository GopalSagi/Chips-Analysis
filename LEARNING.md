# Walk through a category review

## 1. Confirm the inputs

Run `sha256sum Data/QVI_*` from the repository root. These fingerprints identify the files reviewed at commit `21036da`. They do not establish licensing.

| File | SHA-256 |
| --- | --- |
| QVI_purchase_behaviour.csv | `55a73ebd5e4c08da7607184143efe9990cc1db00bbde5c260cbaab88a7ea4e44` |
| QVI_transaction_data.xlsx | `8542b10cb507a7c355f167f94f9d4a15dd516c5c2e87761c4fb490a557b01b5f` |

Keep raw data and generated reports local. The tests create temporary synthetic inputs and can run without either source file.

## 2. Trace one sale

Read `prepare` alongside `test_features_and_grain`. A row represents a product line. Multiple lines may belong to one purchase, and a loyalty card is only a proxy for a buyer. A repeated profile could double sales during a join. Run `python -m unittest test_chips.PipelineTests.test_duplicate_profile -v` to see the safeguard.

The pipeline expects positive whole card numbers, quantities and Excel day serials, positive sales accurate to cents, a nonblank product and life stage, and a known tier. It rejects unmatched cards before selection. Review returns or bulk orders with the data owner before changing the rules. Large positive purchases are retained.

Excel serial 43282 maps to July 1, 2018 using the 1899-12-30 origin. The daily report contains 364 observed dates. December 25 is absent. Check store opening records or ingestion logs before filling that gap with zero.

## 3. Reconcile the reports

After running the CLI, execute this in Python from the project root.

```python
from pathlib import Path
import pandas as pd

for path in sorted(Path("reports").glob("*.csv")):
    table = pd.read_csv(path)
    totals = table[["lines", "units", "sales_cents"]].sum()
    assert tuple(totals) == (87335, 166864, 63635950), path
    print(path.name, len(table))
```

Open the 21 rows in `segments.csv`. Divide units by buyers for each leading group. Expect about 4.32 versus 2.81 units per card over the year. Why might a ranking by mean line value differ from one by total sales?

## 4. Test a product assumption

Brand uses the first word with Dorito normalized to Doritos. Pack size uses the first integer followed by g or G. Inspect the aggregate product labels for aliases. In a local experiment change the case-sensitive filter to a reviewed allowlist and use a separate output directory. Compare selected lines, sales and the leading group before recommending a broader category strategy.

## 5. Audit the segment report with SQLite

Read [audit.sql](audit.sql) alongside `audit_segments`. Each row in the temporary in-memory table is a selected purchase line. Grouping by both profile fields gives one row per segment. Python aligns the keys and checks all four integers exactly before writing reports. This checks aggregation only. Both calculations share the input validation, join and product selection.

1. Run `python -m unittest test_chips.PipelineTests.test_sql_reconciliation -v`. Predict what happens if you remove DISTINCT in a local copy of the query. The two selected lines share a card, so counting both as buyers should fail the first comparison. Restore DISTINCT and rerun.
2. Sketch a query grouping only by PREMIUM_CUSTOMER. Compare the expected three rows with the 21 combinations in segments.csv. Why could grand totals still agree if a group label were wrong?
3. Compare the two selection totals printed by `python chips.py`. Subtract the default card count from the broader count. This counts newly included cards only. A card buying both kinds of products contributes no increase. What product reference would you need to judge category coverage?
