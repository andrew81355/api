import streamlit as st
import reports
from presentation import results_table
from datetime import datetime, time, timedelta, timezone
import pandas as pd
st.title("History & Reports")
filters = {}
filters["search"] = st.text_input("Search by API name or URL", key="filter_search")
periods = ["All Time", "Last 24 Hours", "Last 7 Days", "Last 30 Days", "Last 12 Months", "Custom Date Range"]
period = st.selectbox("Date Range", periods, key="filter_period")
now = datetime.now(timezone.utc)
days = {"Last 24 Hours": 1, "Last 7 Days": 7, "Last 30 Days": 30}
if period in days:
    filters["start"] = (now - timedelta(days=days[period])).isoformat() 
elif period == "Last 12 Months":
    filters["start"] = (now - pd.DateOffset(months=12)).isoformat()
elif period == "Custom Date Range":
    dates = st.date_input("Dates (UTC)", (now.date(), now.date()), key="filter_dates")
    if len(dates) != 2:
        st.info("Select both dates.")
        st.stop()
    filters["start"] = datetime.combine(dates[0], time.min, timezone.utc).isoformat()
    next_day = dates[1] + timedelta(days=1)
    filters["end"] = datetime.combine(next_day, time.min, timezone.utc).isoformat()
codes = ["All", "1xx", "2xx", "3xx", "4xx", "5xx", "Specific code", "No HTTP Response"]
status = st.selectbox("HTTP Status", codes, key="filter_status")
if status == "Specific code":
    status = st.number_input("HTTP code", 100, 599, 200, key="filter_code")
filters["status"] = status
issues = ["All", "Unexpected HTTP Status", "Client Error", "Server Error",
          "Timeout", "Connection Error", "Malformed JSON", "Slow Response"]
filters["issue"] = st.selectbox("Failure Type", issues, key="filter_issue")
filters["over"] = st.selectbox("Response Time", [None, 500, 1000, 2000, 5000], key="filter_over",
                               format_func=lambda value: f"Over {value} ms" if value else "All")
rows = reports.read(filters)
if rows:
    st.dataframe(results_table(rows), hide_index=True)
else:
    st.info("No matching checks.")