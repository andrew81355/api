import streamlit as st
import storage
from presentation import results_table
import plotly.express as px
from collections import Counter 
from presentation import labels
st.title("Dashboard")
st.caption("Based on saved real checks for active APIs. All times are UTC.") 
latest = storage.latest_per_api()
tested = [row for row in latest if row["id"] is not None]
failed = [row for row in tested if not row["passed"]]
healthy = len(tested) - len(failed)  
times = [row["ms"] for row in tested if row["code"] is not None]
average = f"{sum(times) / len(times):.1f} ms" if times else "—"
cards = st.columns(5)
cards[0].metric("Total APIs", len(latest))
cards[1].metric("Healthy APIs", healthy)
cards[2].metric("APIs with Problems", len(failed))
cards[3].metric("Untested APIs", len(latest) - len(tested))
cards[4].metric("Average Response Time", average)
if not tested:
    st.info("Run a check on API Testing to see real results.") 
    st.stop()
st.subheader("Latest Checks")
st.dataframe(results_table(storage.recent()), hide_index=True) 
outcomes, distribution = st.columns(2)
outcomes.subheader("Latest Check Outcomes")
pie = px.pie(names=["Passed", "Failed"], values=[healthy, len(failed)],
             color_discrete_sequence=["#168263", "#ce4a48"])
outcomes.plotly_chart(pie)
st.subheader("Endpoints Needing Attention")
if failed:
    st.dataframe(results_table(failed), hide_index=True)
else: 
    st.success("All tested endpoints passed their latest check.")
frequency = Counter()
for row in failed:
    frequency.update(labels(row))
if frequency: 
    distribution.subheader("Failure Distribution")
    chart = px.bar(x=list(frequency), y=list(frequency.values()), labels={"x": "Failure", "y": "APIs"}) 
    distribution.plotly_chart(chart)
else:
    distribution.subheader("Failure Distribution")
    distribution.info("No failures in the latest checks.")
daily = storage.active_trend() 
if daily: 
    st.subheader("Response Time Trend")
    curve = px.line(daily, x="day", y="average", markers=True,
                    labels={"day": "Date (UTC)", "average": "Daily average (ms)"})
    st.plotly_chart(curve)