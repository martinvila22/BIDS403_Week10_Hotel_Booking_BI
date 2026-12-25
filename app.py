from pathlib import Path
import calendar
import pandas as pd
import streamlit as st
import plotly.express as px

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE / "bookings.csv.gz"
MONTHS = {calendar.month_name[i]: i for i in range(1, 13)}

st.set_page_config(page_title="Hotel Booking BI | Week 10", layout="wide")
st.title("Hotel Booking Demand | Week 10")
st.caption("Executive overview and operational drill-down")

REQUIRED = ["booking_id", "hotel", "is_canceled", "arrival_date_year",
            "arrival_date_month", "arrival_date_day_of_month", "adr",
            "market_segment", "distribution_channel", "is_repeated_guest",
            "customer_type", "adults", "children", "babies",
            "stays_in_weekend_nights", "stays_in_week_nights"]

@st.cache_data
def load_data(uploaded=None):
    if uploaded is not None:
        if uploaded.name.lower().endswith(".xlsx"):
            try:
                d = pd.read_excel(uploaded, sheet_name="cleaned_dataset")
            except ValueError:
                d = pd.read_excel(uploaded)
        else:
            d = pd.read_csv(uploaded)
    elif DATA_PATH.exists():
        d = pd.read_csv(DATA_PATH)
    else:
        return None

    missing = [c for c in REQUIRED if c not in d.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    d = d.copy()
    d["booking_id"] = pd.to_numeric(d["booking_id"], errors="coerce")
    nums = ["is_canceled", "arrival_date_year", "arrival_date_day_of_month",
            "adr", "is_repeated_guest", "adults", "children", "babies",
            "stays_in_weekend_nights", "stays_in_week_nights"]
    for c in nums:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["arrival_month_num"] = d["arrival_date_month"].map(MONTHS)
    d["arrival_date"] = pd.to_datetime(dict(
        year=d["arrival_date_year"], month=d["arrival_month_num"],
        day=d["arrival_date_day_of_month"]), errors="coerce")
    d["total_stay_nights"] = d["stays_in_weekend_nights"].fillna(0) + d["stays_in_week_nights"].fillna(0)
    d["total_guests"] = d["adults"].fillna(0) + d["children"].fillna(0) + d["babies"].fillna(0)
    d["guest_type"] = d["is_repeated_guest"].map({0: "First-time guest", 1: "Repeat guest"}).fillna("Unknown")
    d["booking_status"] = d["is_canceled"].map({0: "Not canceled", 1: "Canceled"}).fillna("Unknown")
    d["season"] = d["arrival_month_num"].map({
        12:"Winter", 1:"Winter", 2:"Winter", 3:"Spring", 4:"Spring", 5:"Spring",
        6:"Summer", 7:"Summer", 8:"Summer", 9:"Autumn", 10:"Autumn", 11:"Autumn"})
    d["valid_adr"] = d["adr"].where(d["is_canceled"].eq(0) & d["adr"].ge(0))
    d["arrival_period"] = d["arrival_date"].dt.to_period("M").astype(str)
    return d

with st.sidebar:
    uploaded = st.file_uploader("Upload cleaned CSV or Excel (optional)", type=["csv", "xlsx"])
try:
    data = load_data(uploaded)
except Exception as e:
    st.error(f"Dataset loading error: {e}")
    st.stop()

if data is None:
    st.warning("No dataset found. Upload the cleaned file, or place bookings.csv.gz beside app.py.")
    st.stop()

def options(col):
    return ["All"] + sorted(data[col].dropna().astype(str).unique().tolist())

with st.sidebar:
    st.header("Filters")
    dmin, dmax = data["arrival_date"].min(), data["arrival_date"].max()
    if pd.notna(dmin) and pd.notna(dmax):
        date_range = st.date_input("Arrival date range", value=(dmin.date(), dmax.date()),
                                   min_value=dmin.date(), max_value=dmax.date())
    else:
        date_range = None
    hotel = st.selectbox("Hotel", options("hotel"))
    segment = st.selectbox("Market segment", options("market_segment"))
    guest = st.selectbox("Guest type", ["All", "First-time guest", "Repeat guest"])
    status = st.selectbox("Booking status", ["All", "Canceled", "Not canceled"])
    customer = st.selectbox("Customer type", options("customer_type"))
    channel = st.selectbox("Distribution channel", options("distribution_channel"))
    page = st.radio("Page", ["Executive Overview", "Operational Drill-Down", "Data Quality"])

f = data.copy()
if date_range and isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    f = f[f["arrival_date"].dt.date.between(date_range[0], date_range[1])]
for col, val in [("hotel", hotel), ("market_segment", segment),
                 ("guest_type", guest), ("booking_status", status),
                 ("customer_type", customer), ("distribution_channel", channel)]:
    if val != "All":
        f = f[f[col].astype(str) == val]

st.caption(f"Showing {len(f):,} of {len(data):,} bookings after filters.")

if page == "Executive Overview":
    st.subheader("Executive Overview")
    total = len(f)
    cancels = int(f["is_canceled"].eq(1).sum())
    rate = cancels / total * 100 if total else 0
    adr = f["valid_adr"].mean()
    a, b, c = st.columns(3)
    a.metric("Total bookings", f"{total:,}")
    b.metric("Cancellation rate", f"{rate:.2f}%")
    c.metric("Average daily rate", "—" if pd.isna(adr) else f"{adr:,.2f}")

    st.markdown("#### Monthly booking demand by hotel")
    trend = f.dropna(subset=["arrival_date"]).groupby(
        ["arrival_period", "hotel"], as_index=False).agg(bookings=("booking_id", "count"))
    if not trend.empty:
        st.plotly_chart(px.line(trend, x="arrival_period", y="bookings", color="hotel",
                                markers=True, labels={"arrival_period":"Arrival month",
                                "bookings":"Bookings"}), use_container_width=True)
    else:
        st.info("No bookings match the selected date filters.")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Bookings by market segment")
        cat = f.groupby("market_segment", dropna=False).size().reset_index(name="bookings")
        cat["market_segment"] = cat["market_segment"].fillna("Missing")
        st.plotly_chart(px.bar(cat, x="market_segment", y="bookings"), use_container_width=True)
    with right:
        st.markdown("#### Cancellation rate by hotel")
        ct = f.groupby("hotel", as_index=False).agg(
            bookings=("booking_id", "count"), cancellations=("is_canceled", "sum"))
        ct["cancellation_rate_pct"] = ct["cancellations"] / ct["bookings"].replace(0, pd.NA) * 100
        st.plotly_chart(px.bar(ct, x="hotel", y="cancellation_rate_pct",
                               labels={"cancellation_rate_pct":"Cancellation rate (%)"}),
                        use_container_width=True)
    st.caption("Cancellation rate = canceled bookings / all filtered bookings. ADR is averaged over non-canceled bookings with ADR ≥ 0; zero ADR is included.")

elif page == "Operational Drill-Down":
    st.subheader("Operational Drill-Down")
    a, b, c = st.columns(3)
    a.metric("Filtered bookings", f"{len(f):,}")
    b.metric("Average stay (nights)", f"{f['total_stay_nights'].mean():.2f}" if len(f) else "—")
    c.metric("Average guests", f"{f['total_guests'].mean():.2f}" if len(f) else "—")

    st.markdown("#### Guest type by booking status")
    st.dataframe(pd.crosstab(f["guest_type"], f["booking_status"]), use_container_width=True)

    st.markdown("#### Distribution-channel performance")
    ch = f.groupby("distribution_channel", dropna=False).agg(
        bookings=("booking_id", "count"), cancellations=("is_canceled", "sum")).reset_index()
    ch["cancellation_rate_pct"] = ch["cancellations"] / ch["bookings"].replace(0, pd.NA) * 100
    st.dataframe(ch.sort_values("bookings", ascending=False), use_container_width=True, hide_index=True)

    st.markdown("#### Seasonal ADR by hotel")
    sea = f.groupby(["hotel", "season"], dropna=False).agg(
        average_adr=("valid_adr", "mean"), bookings=("booking_id", "count")).reset_index()
    st.plotly_chart(px.bar(sea, x="season", y="average_adr", color="hotel", barmode="group"),
                    use_container_width=True)

    st.markdown("#### Booking-level records")
    cols = ["booking_id", "hotel", "arrival_date", "market_segment", "distribution_channel",
            "guest_type", "customer_type", "booking_status", "total_guests",
            "total_stay_nights", "adr"]
    st.dataframe(f[[x for x in cols if x in f.columns]], use_container_width=True, hide_index=True)
    st.download_button("Download filtered records as CSV",
                       f.to_csv(index=False).encode("utf-8"),
                       "filtered_hotel_bookings.csv", "text/csv")

else:
    st.subheader("Data Quality & Validation")
    checks = [
        ("Rows loaded", len(data)), ("Columns loaded", len(data.columns)),
        ("Missing booking IDs", int(data["booking_id"].isna().sum())),
        ("Duplicate booking IDs", int(data["booking_id"].duplicated().sum())),
        ("Missing arrival dates", int(data["arrival_date"].isna().sum())),
        ("Missing children values", int(data["children"].isna().sum())),
        ("Missing ADR values", int(data["adr"].isna().sum())),
        ("Negative ADR values", int(data["adr"].lt(0).sum())),
        ("Canceled bookings", int(data["is_canceled"].eq(1).sum())),
        ("Not-canceled bookings", int(data["is_canceled"].eq(0).sum()))
    ]
    st.dataframe(pd.DataFrame(checks, columns=["Check", "Result"]), use_container_width=True, hide_index=True)
    st.write("ADR minimum:", data["adr"].min())
    st.write("ADR maximum:", data["adr"].max())
    st.write("Raw ADR mean:", data["adr"].mean())
    st.write("ADR KPI mean:", data["valid_adr"].mean())
    st.caption("Missing children are treated as zero only in total_guests. Negative or missing ADR is excluded from the ADR KPI but is not deleted from source data.")
