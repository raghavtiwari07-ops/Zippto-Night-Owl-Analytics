import streamlit as st
import pandas as pd
from pathlib import Path

P = Path(__file__).resolve().parent
OUT = P / "outputs"

st.set_page_config(
    page_title="Zippto Night Owl",
    layout="wide"
)

@st.cache_data
def load_data():
    d = pd.read_csv(OUT / "dashboard.csv")
    g = pd.read_csv(OUT / "empty_nights.csv")
    return d, g

d, g = load_data()

st.title("Zippto | Night Owl Economics")

st.caption(
    "28 Sep–22 Nov 2026 | IST | Analytics Dashboard"
)

st.sidebar.header("Dashboard Filters")

cities = st.sidebar.multiselect(
    "City",
    sorted(d.city.unique()),
    default=sorted(d.city.unique())
)

bands = st.sidebar.multiselect(
    "Hour Band",
    sorted(d.band.unique()),
    default=sorted(d.band.unique())
)

weeks = st.sidebar.multiselect(
    "Week",
    sorted(d.week.unique()),
    default=sorted(d.week.unique())
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    sorted(d.experiment_group.dropna().unique()),
    default=sorted(d.experiment_group.dropna().unique())
)

x = d[
    d.city.isin(cities)
    & d.band.isin(bands)
    & d.week.isin(weeks)
    & d.experiment_group.isin(groups)
].copy()

if x.empty:
    st.info("No orders match the selected filters.")
    st.stop()

n = x.orders.sum()
gmv = x.gmv.sum()

cols = st.columns(4)

cols[0].metric("Orders", f"{n:,}")
cols[1].metric("GMV", f"₹{gmv:,.0f}")
cols[2].metric("AOV", f"₹{gmv/n:,.2f}")
cols[3].metric(
    "On-time",
    f"{x.ontime.sum()/n:.1%}"
)

st.subheader("City-wise Orders")

city_data = x.groupby("city").agg(
    orders=("orders", "sum"),
    gmv=("gmv", "sum"),
    margin=("margin", "sum")
).reset_index()

st.dataframe(city_data, use_container_width=True)

st.bar_chart(
    city_data.set_index("city")["orders"]
)

st.subheader("Weekly GMV Trend")

weekly = x.groupby("week")["gmv"].sum()
st.line_chart(weekly)

st.subheader("Day vs Night")

band_data = x.groupby("band").agg(
    orders=("orders", "sum"),
    gmv=("gmv", "sum"),
    margin=("margin", "sum")
).reset_index()

st.dataframe(band_data, use_container_width=True)

st.bar_chart(
    band_data.set_index("band")["orders"]
)

st.subheader("Experiment Group Analysis")

experiment = x.groupby("experiment_group").agg(
    orders=("orders", "sum"),
    gmv=("gmv", "sum"),
    margin=("margin", "sum")
).reset_index()

st.dataframe(experiment, use_container_width=True)

st.subheader("Detailed Data")

st.dataframe(x, use_container_width=True)
