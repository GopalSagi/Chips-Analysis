"""Build aggregate reports from the Quantium exercise files."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CARD = "LYLTY_CARD_NBR"
TIER = "PREMIUM_CUSTOMER"
STAGE = "LIFESTAGE"
PRODUCT = "PROD_NAME"
QTY = "PROD_QTY"
SALES = "TOT_SALES"
BOOK = "QVI_transaction_data.xlsx"
PROFILES = "QVI_purchase_behaviour.csv"


def check_columns(frame, columns):
    missing = set(columns) - set(frame)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if frame.empty or frame[columns].isna().any().any():
        raise ValueError("Empty input or missing required values")


def positive_numbers(series, scale=1):
    values = pd.to_numeric(series, errors="coerce") * scale
    if not (np.isfinite(values) & (values > 0) & (values <= 10**12)
            & ((values - values.round()).abs() < 1e-6)).all():
        raise ValueError(f"Invalid number in {series.name}")
    return values.round().astype("int64")


def prepare(lines, profiles):
    """Validate all rows before filtering and enforce one profile per card."""
    columns = [CARD, "DATE", PRODUCT, QTY, SALES]
    check_columns(lines, columns)
    check_columns(profiles, [CARD, TIER, STAGE])
    sales = lines[columns].copy()
    people = profiles[[CARD, TIER, STAGE]].copy()
    for frame in (sales, people):
        frame[CARD] = positive_numbers(frame[CARD])
    for frame, key in [(sales, PRODUCT), (people, TIER), (people, STAGE)]:
        frame[key] = frame[key].astype("string").str.strip()
        if frame[key].eq("").any():
            raise ValueError(f"Blank {key}")
    if not people[TIER].isin(["Budget", "Mainstream", "Premium"]).all():
        raise ValueError("Unknown tier")
    if people[CARD].duplicated().any():
        raise ValueError("Duplicate profile")
    sales[QTY] = positive_numbers(sales[QTY])
    sales["cents"] = positive_numbers(sales.pop(SALES), 100)
    serial = positive_numbers(sales["DATE"])
    sales["DATE"] = pd.to_datetime(serial, unit="D", origin="1899-12-30", errors="coerce")
    if sales["DATE"].isna().any():
        raise ValueError("Invalid Excel date")
    joined = sales.merge(people, on=CARD, how="left", validate="many_to_one")
    if joined[TIER].isna().any():
        raise ValueError("Unmatched card")

    chips = joined.loc[joined[PRODUCT].str.contains("Chip|Chp")].copy()
    if chips.empty:
        raise ValueError("No matching products")
    chips["brand"] = chips[PRODUCT].str.split().str[0].replace({"Dorito": "Doritos"})
    grams = chips[PRODUCT].str.extract(r"(\d+)[gG]", expand=False)
    chips["grams"] = positive_numbers(grams)
    chips["month"] = chips["DATE"].dt.strftime("%Y-%m")
    return chips


def summarize(chips, keys):
    result = chips.groupby(keys, as_index=False).agg(
        lines=(CARD, "size"), buyers=(CARD, "nunique"), units=(QTY, "sum"),
        sales_cents=("cents", "sum"), mean_line_cents=("cents", "mean"),
        median_line_cents=("cents", "median"),
    )
    return result.sort_values("sales_cents", ascending=False, kind="stable")


def run(data, output):
    lines = pd.read_excel(data / BOOK)
    chips = prepare(lines, pd.read_csv(data / PROFILES))
    output.mkdir(parents=True, exist_ok=True)
    dimensions = {
        "segments": [STAGE, TIER], "tiers": [TIER], "stages": [STAGE],
        "products": [PRODUCT, "brand"], "brands": ["brand"], "packs": ["grams"],
        "daily": ["DATE"], "monthly_tiers": ["month", TIER],
        "monthly_stages": ["month", STAGE], "monthly_brands": ["month", "brand"],
    }
    for name, keys in dimensions.items():
        report = summarize(chips, keys)
        report.to_csv(output / f"{name}.csv", index=False, float_format="%.2f")
    print(f"{len(lines)} input lines, {len(chips)} selected, "
          f"{chips[CARD].nunique()} buyers, {chips[QTY].sum()} units, "
          f"{chips['cents'].sum()} cents")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    run(args.data, args.output)
