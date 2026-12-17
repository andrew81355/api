import streamlit as st 
import storage

st.set_page_config(page_title="API Failure Detection and Analysis System", layout="wide")
storage.setup()
menu = st.navigation([  
    st.Page("pages/dashboard.py", title="Dashboard"),
    st.Page("pages/testing.py", title="API Testing"),
    st.Page("pages/history.py", title="History & Reports"),
])
menu.run()