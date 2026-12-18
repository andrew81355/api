import streamlit as st
import storage
from check import validate
from check import run_and_save
from presentation import results_table
import demo
st.title("API Testing")
tokens = st.session_state.setdefault("tokens", {})

@st.dialog("Endpoint settings") # window to add or edit api
def editor(item):
    with st.form("settings"):
        name = st.text_input("API Name", item.get("name", "")).strip()
        url = st.text_input("API URL", item.get("url", "")).strip()
        method = st.selectbox("HTTP Method", ["GET", "POST"], index=int(item.get("method") == "POST"))
        expected = st.number_input("Expected HTTP Status", 100, 599, item.get("expected", 200))
        expect_json = st.checkbox("Expected JSON Response", bool(item.get("expect_json", True)))
        timeout = st.number_input("Timeout (seconds)", 0.1, 300.0, float(item.get("timeout", 10))) 
        maximum = st.number_input("Maximum Response Time (ms)", 1, 300000, int(item.get("max_ms", 2000)))
        token = st.text_input("Access Token", type="password", help="Session only. HTTPS required.")
        body = st.text_area("JSON Body for POST (optional)", item.get("body", "")).strip()
        if st.form_submit_button("Save API"):
            api = dict(name=name, url=url, method=method, expected=expected, expect_json=expect_json,
                       timeout=timeout, max_ms=maximum, body=body if method == "POST" else "")
            try:
                validate(api, token)
                key = storage.save(api, item.get("id"))
            except ValueError as error:
                st.error(str(error))
                return
            if item:  # after changing url delete prev token
                tokens.pop((key, item["url"]), None)
            tokens[(key, url)] = token
            st.rerun()

def execute(group, confirmed=False):  # execute group with confirmation
    with st.spinner("Checking endpoints…"):  # wait
        st.session_state.last_run = run_and_save(group, tokens, confirmed)
    st.rerun()


@st.dialog("Confirm POST requests")
def confirm(group):
    st.write("These POST requests may change server data. Confirm you have permission to send them.")
    for api in group:
        if api["method"] == "POST":
            st.text(api["name"] + " • " + api["url"])
    if st.button("Confirm and run"):
        execute(group, confirmed=True)


def start(group):  # start for 1 and group check
    if any(api["method"] == "POST" for api in group):
        confirm(group)
    else:
        execute(group)
add, load, launch = st.columns(3)
if load.button("Load Demo APIs"):
    demo.load()
    st.success("Demo APIs ready. Start FastAPI on port 8765 before testing.")
if add.button("Add API", type="primary"):
    editor({})
apis = storage.active_apis() #load list of table
search = st.text_input("Search by API name or URL").strip().casefold() 
matches = {} 
for api in apis:
    if search in api["name"].casefold() or search in api["url"].casefold():
        matches[api["id"]] = api
if matches: # show all that matches search with name and url
    st.dataframe([{"API Name": a["name"], "Method": a["method"], "URL": a["url"],
                   "Expected": a["expected"]} for a in matches.values()], hide_index=True)
    selected = st.selectbox("Select API", matches.keys(),
                            format_func=lambda key: f"{matches[key]['name']} (#{key})") 
    current = matches[selected]
    edit, archive, test = st.columns(3)
    if test.button("Test API"):
        start([current])
    if edit.button("Edit API"):
        editor(current)
    if archive.button("Archive API", help="Keep existing check history."):
        storage.archive(selected)
        tokens.pop((selected, current["url"]), None)
        st.rerun()
else:
    st.info("No matching APIs." if search else "Add an API to start testing.") 
if launch.button("Test All APIs", disabled=not apis, help="Includes all active APIs, even outside the search."):
    start(apis)
if st.session_state.get("last_run"):
    st.write("Checks saved:", len(st.session_state.last_run))
    st.dataframe(results_table(st.session_state.last_run), hide_index=True) # get table from tested api