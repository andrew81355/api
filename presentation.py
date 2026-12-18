import json
import pandas as pd
from rules_analysis import CATEGORIES


def labels(row):  
    issues = row["issues"]
    if isinstance(issues, str):  # if it comes as string turn it in list
        return json.loads(issues)
    return issues


def results_table(rows):
    records = []
    for row in rows:
        code = row["code"]
        records.append({
            "Date and Time (UTC)": row["stamp"],
            "Source": row.get("source", "Real Data"),
            "API Name": row["name"], "URL": row["url"],
            "HTTP Method": row["method"],
            "HTTP Status": code, "Expected Status": row["expected"],
            "Category": CATEGORIES.get(code // 100, "Unknown") if code else "No HTTP Response",  
            "Response Time (ms)": round(row["ms"], 2),
            "JSON Validation": row["json_check"],
            "Test Result": "Passed" if row["passed"] else "Failed",  
            "Failure Type": ", ".join(labels(row)),
            "Recommendation": row["advice"],
        })
    frame = pd.DataFrame(records)  # make table from dicts
    if records:
        frame["HTTP Status"] = frame["HTTP Status"].astype("Int64")  # not to turn 200 to 200.0
    return frame