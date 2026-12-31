import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

import chips as c


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.lines = pd.DataFrame({
            c.CARD: [1, 1, 1], "DATE": [43282] * 3,
            c.PRODUCT: ["Dorito Chip 150G", "Doritos Chp 150g", "Salsa"],
            c.QTY: [1, 2, 1], c.SALES: [1.05, 2.10, 3],
        })
        self.people = pd.DataFrame({c.CARD: [1], c.TIER: ["Budget"], c.STAGE: ["RETIREES"]})

    def test_features_and_grain(self):
        rows = c.prepare(self.lines, self.people)
        self.assertEqual(rows["DATE"].iloc[0], pd.Timestamp("2018-07-01"))
        self.assertEqual(rows["grams"].tolist(), [150, 150])
        report = c.summarize(rows, ["brand"])
        self.assertEqual(report.values.tolist(), [["Doritos", 2, 1, 3, 315, 157.5, 157.5]])

    def test_required_columns(self):
        for key in self.lines:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Missing columns"):
                c.prepare(self.lines.drop(columns=key), self.people)

    def test_empty(self):
        with self.assertRaisesRegex(ValueError, "Empty"):
            c.prepare(self.lines.iloc[:0], self.people)

    def test_duplicate_profile(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            c.prepare(self.lines, pd.concat([self.people, self.people]))

    def test_unmatched_even_on_excluded_row(self):
        self.lines.loc[2, c.CARD] = 2
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            c.prepare(self.lines, self.people)

    def test_invalid_values(self):
        for key, value in [(c.SALES, 1.001), (c.SALES, float("inf")), (c.QTY, 0),
                           (c.QTY, 1.2), ("DATE", 999999), (c.PRODUCT, "Chip"),
                           (c.PRODUCT, " "), (c.CARD, None)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                c.prepare(self.lines.assign(**{key: value}), self.people)

    def test_profile_labels(self):
        for key, value in [(c.TIER, "Other"), (c.STAGE, " ")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                c.prepare(self.lines, self.people.assign(**{key: value}))

    def test_no_matches(self):
        with self.assertRaisesRegex(ValueError, "No matching"):
            c.prepare(self.lines.tail(1), self.people)

    def test_cli_from_another_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            self.lines.to_excel(path / c.BOOK, index=False)
            self.people.to_csv(path / c.PROFILES, index=False)
            subprocess.run([sys.executable, c.__file__, "--data", ".", "--output", "out"],
                           cwd=path, check=True, capture_output=True)
            files = list((path / "out").glob("*.csv"))
            self.assertEqual(len(files), 10)
            for file in files:
                frame = pd.read_csv(file)
                self.assertNotIn(c.CARD, frame)
                self.assertEqual(frame.sales_cents.sum(), 315)

    def test_sql_reconciliation(self):
        rows = c.prepare(self.lines, self.people)
        report = c.summarize(rows, [c.STAGE, c.TIER])
        c.audit_segments(rows, report)
        for metric in ["lines", "units", "sales_cents", "buyers"]:
            changed = report.copy()
            changed.loc[0, metric] += 1
            with self.subTest(metric=metric), self.assertRaisesRegex(ValueError, "audit failed"):
                c.audit_segments(rows, changed)
        with self.assertRaisesRegex(ValueError, "audit failed"):
            c.audit_segments(rows, report.iloc[:0])

    def test_selection_sensitivity(self):
        self.lines.loc[2, c.PRODUCT] = "CHIPS 90g"
        joined = c.validate_and_join(self.lines, self.people)
        self.assertEqual(c.totals(c.select_products(joined)), (2, 3, 315, 1))
        self.assertEqual(c.totals(c.select_products(joined, case=False)), (3, 4, 615, 1))
