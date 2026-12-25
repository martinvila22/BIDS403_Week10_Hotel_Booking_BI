# BIDS 403 – Week 10 Hotel Booking BI

## Files

- `app.py`: Streamlit application with three pages.
- `prepare.py`: prepares the full reporting dataset from your cleaned source.
- `requirements.txt`: required Python packages.
- `TEST_CHECKLIST.md`: manual test record.

## Prepare the data

Place your cleaned dataset in this folder. Supported:

- CSV: `hotel_bookings_cleaned.csv`

Install dependencies:

```bash
pip install -r requirements.txt
```

Run one of:

```bash
python prepare.py cleaned_dataset.xlsx
python prepare.py hotel_bookings_cleaned.csv
```

This creates `bookings.csv.gz` beside the input file. It preserves all original columns and adds:
`booking_id`, `arrival_date`, `total_stay_nights`, `total_guests`, `guest_type`, `booking_status`, `season`.

The generated `booking_id` is a row key, not a guest identifier. Missing children values are treated as zero only for the derived `total_guests` calculation; original values are preserved.

## Run locally

```bash
streamlit run app.py
```

You can upload the cleaned CSV/Excel file in the sidebar instead of preparing `bookings.csv.gz`.

## Pages

1. **Executive Overview** – 3 KPIs, monthly trend, market-segment breakdown and cancellation rate by hotel.
2. **Operational Drill-Down** – guest/status breakdown, distribution-channel analysis, seasonal ADR, booking-level table and filtered CSV export.
3. **Data Quality** – row/column counts, duplicate IDs, missing values, negative ADR and cancellation totals.

Shared filters: arrival date range, hotel, market segment, guest type, booking status, customer type and distribution channel.

## Metric definitions

- Cancellation rate = canceled bookings / all bookings in the filtered dataset.
- Average ADR = mean ADR for non-canceled bookings with non-missing ADR ≥ 0. Zero ADR is included.
- Total stay nights = weekend nights + week nights.
- Total guests = adults + children + babies.
- Guest type uses `is_repeated_guest` (1 = repeat, 0 = first-time).
- Season: Winter Dec–Feb, Spring Mar–May, Summer Jun–Aug, Autumn Sep–Nov.

ADR outliers are not deleted. Negative/missing ADR is excluded from the ADR KPI and shown in Data Quality. The app does not treat ADR × nights as verified revenue or profit.

## Separate deployment

1. Create a new GitHub repository for Week 10.
2. Upload the app files and `bookings.csv.gz` generated from your cleaned dataset.
3. Deploy `app.py` through Streamlit Community Cloud.
4. Keep the Week 9 repository and URL unchanged.
5. Save the new Week 10 URL and screenshots of each page and filter tests.

Check your course/team rules before publishing the dataset to a public repository.
