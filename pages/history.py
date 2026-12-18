import streamlit as st
import reports
import demo
from presentation import results_table
from datetime import datetime, time, timedelta, timezone
import pandas as pd
import plotly.express as px
def reset():  # clear state of report
    for key in list(st.session_state):
        if key.startswith("filter_"):
            del st.session_state[key]
st.title("History & Reports")
generate, clear, reset_column = st.columns(3)
if generate.button("Generate Demo History"): 
    demo.generate() 
    reset()
    st.session_state.filter_source = "Demo Data" 
    st.success("Generated 10,000 synthetic checks.") 
if clear.button("Clear Demo Data"):
    demo.clear() 
    reset() 
    st.success("Demo history cleared.")
reset_column.button("Reset Filters", on_click=reset)
left, center, right = st.columns(3)
filters = {}
filters["source"] = left.selectbox("Data Source", ["All", "Real Data", "Demo Data"], key="filter_source")filters["search"] = st.text_input("Search by API name or URL", key="filter_search")
periods = ["All Time", "Last 24 Hours", "Last 7 Days", "Last 30 Days", "Last 12 Months", "Custom Date Range"]
period = center.selectbox("Date Range", periods, key="filter_period")
now = datetime.now(timezone.utc)
days = {"Last 24 Hours": 1, "Last 7 Days": 7, "Last 30 Days": 30}
if period in days:
    filters["start"] = (now - timedelta(days=days[period])).isoformat() 
elif period == "Last 12 Months":
    filters["start"] = (now - pd.DateOffset(months=12)).isoformat()
elif period == "Custom Date Range":
        dates = center.date_input("Dates (UTC)", (now.date(), now.date()), key="filter_dates")
    if len(dates) != 2:
        st.info("Select both dates.")
        st.stop()
    filters["start"] = datetime.combine(dates[0], time.min, timezone.utc).isoformat()
    next_day = dates[1] + timedelta(days=1)
    filters["end"] = datetime.combine(next_day, time.min, timezone.utc).isoformat()
codes = ["All", "1xx", "2xx", "3xx", "4xx", "5xx", "Specific code", "No HTTP Response"]
status = right.selectbox("HTTP Status", codes, key="filter_status")
if status == "Specific code":
    status = right.number_input("HTTP code", 100, 599, 200, key="filter_code")
filters["status"] = status
issues = ["All", "Unexpected HTTP Status", "Client Error", "Server Error",
          "Timeout", "Connection Error", "Malformed JSON", "Slow Response"]
filters["issue"] = left.selectbox("Failure Type", issues, key="filter_issue")
filters["over"] = center.selectbox("Response Time", [None, 500, 1000, 2000, 5000], key="filter_over",
                               format_func=lambda value: f"Over {value} ms" if value else "All")
sort = right.selectbox("Sort by date", ["Newest first", "Oldest first"], key="filter_sort")
oldest = sort == "Oldest first"
selection = (filters["source"], filters["search"], period, filters.get("end"), status, filters["issue"], filters["over"], sort)
if period == "Custom Date Range":
    selection += (filters["start"],)
if selection != st.session_state.get("filter_selection"):
    st.session_state.filter_selection = selection
    st.session_state.filter_page = 1  
total = reports.count(filters)
st.write(f"Matching results: {total:,}")
if not total:
    st.info("No matching checks.") 
    st.stop()
pages = (total + 19) // 20
if st.session_state.get("filter_page", 1) > pages:
    st.session_state.filter_page = pages
page = st.number_input(f"Page of {pages}", 1, pages, key="filter_page")
rows = reports.read(filters, page, oldest) 
st.dataframe(results_table(rows), hide_index=True)
if st.button("Export CSV"): 
    file_data = reports.export(filters, oldest) 
    st.download_button("Download CSV", file_data, "checks.csv", "text/csv", on_click="ignore") 
st.subheader("Response Time Over Time")
points = reports.points(filters, total)
if points:
    axis = "Daily mean (ms)" if total > 200 else "Response time (ms)"
    st.plotly_chart(px.line(points, x="moment", y="latency", markers=True, # make graph on filtered points
                            labels={"moment": "Time (UTC)", "latency": axis}))
else:
    st.info("No HTTP responses in this selection.")