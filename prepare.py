"""Prepare the Week 10 reporting dataset from the team's cleaned CSV or Excel file."""
from pathlib import Path
import sys, calendar
import pandas as pd

MONTHS = {calendar.month_name[i]: i for i in range(1, 13)}

def prepare(filename):
    src = Path(filename)
    if not src.exists():
        raise FileNotFoundError(src)
    if src.suffix.lower() in [".xlsx", ".xls"]:
        try:
            d = pd.read_excel(src, sheet_name="cleaned_dataset")
        except ValueError:
            d = pd.read_excel(src)
    elif src.suffix.lower() == ".csv":
        d = pd.read_csv(src)
    else:
        raise ValueError("Input must be CSV or Excel.")

    required = ["hotel", "is_canceled", "arrival_date_year", "arrival_date_month",
                "arrival_date_day_of_month", "adr", "is_repeated_guest", "adults",
                "children", "babies", "stays_in_weekend_nights", "stays_in_week_nights"]
    missing = [c for c in required if c not in d.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    d = d.copy()
    d.insert(0, "booking_id", range(1, len(d) + 1))
    for c in ["is_canceled", "is_repeated_guest", "arrival_date_year",
              "arrival_date_day_of_month", "adr", "adults", "children", "babies",
              "stays_in_weekend_nights", "stays_in_week_nights"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    month = d["arrival_date_month"].map(MONTHS)
    d["arrival_date"] = pd.to_datetime(dict(
        year=d["arrival_date_year"], month=month,
        day=d["arrival_date_day_of_month"]), errors="coerce")
    d["total_stay_nights"] = d["stays_in_weekend_nights"].fillna(0) + d["stays_in_week_nights"].fillna(0)
    d["total_guests"] = d["adults"].fillna(0) + d["children"].fillna(0) + d["babies"].fillna(0)
    d["guest_type"] = d["is_repeated_guest"].map({0:"First-time guest", 1:"Repeat guest"}).fillna("Unknown")
    d["booking_status"] = d["is_canceled"].map({0:"Not canceled", 1:"Canceled"}).fillna("Unknown")
    d["season"] = month.map({12:"Winter",1:"Winter",2:"Winter",3:"Spring",4:"Spring",5:"Spring",
                             6:"Summer",7:"Summer",8:"Summer",9:"Autumn",10:"Autumn",11:"Autumn"})
    out = src.with_name("bookings.csv.gz")
    d.to_csv(out, index=False, compression="gzip")
    print("Created:", out)
    print("Rows:", len(d), "| Columns:", len(d.columns))
    print("Canceled bookings:", int(d["is_canceled"].eq(1).sum()))
    print("Duplicate generated booking IDs:", int(d["booking_id"].duplicated().sum()))
    print("Missing arrival dates:", int(d["arrival_date"].isna().sum()))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python prepare.py <cleaned_dataset.xlsx|cleaned.csv>")
    prepare(sys.argv[1])
