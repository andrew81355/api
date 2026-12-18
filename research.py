import argparse
import asyncio
import csv
from pathlib import Path
from time import perf_counter

import httpx
import pandas as pd 
from check import batch, check_sync, options
from demo import presets

ROOT = Path(__file__).resolve().parent


def basic(api, confirmed=False):
    params = options(api, confirmed, token="")
    with httpx.Client(trust_env=False) as client:
        try:
            response = client.request(**params)
        except httpx.RequestError:
            return {"code": None, "issues": ["No HTTP Response"]} 
    code = response.status_code
    issues = [] if 200 <= code < 300 else ["HTTP Error"] 
    return {"code": code, "issues": issues}


def score(truth, results):
    faulty = detected = exact = false_alarms = 0 
    for expected, result in zip(truth, results, strict=True):
        actual = set(result["issues"])
        if expected:
            faulty += 1
            if actual:
                detected += 1
            if actual == expected:
                exact += 1
        elif actual:
            false_alarms += 1
    healthy = len(truth) - faulty
    return { 
        "Failure Detection Rate": detected / faulty if faulty else None,
        "Classification Accuracy": exact / faulty if faulty else None, 
        "False Positive Rate": false_alarms / healthy if healthy else None, 
    }


def experiment(): 
    parser = argparse.ArgumentParser(description="Three passes including POST /success on 127.0.0.1:8765") 
    parser.add_argument("--confirm-post", action="store_true", help="Allow local POST requests")
    if not parser.parse_args().confirm_post:
        parser.error("Pass --confirm-post to allow POST /success on the local demo server.")
    configs = {(a["method"], a["url"].split("/")[-1]): a for a in presets()}
    with (ROOT / "scenarios.csv").open(encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file))
    apis, truth = [], []
    for case in cases: 
        config = configs[case["method"], case["path"]]
        apis.append(dict(config, expected=int(case["expected"])))
        truth.append(set(filter(None, case["problems"].split("|"))))
    if not check_sync(configs["GET", "success"])["passed"]:
        raise SystemExit("Start demo_server:app on 127.0.0.1:8765 first.")
    summary, observations = [], []
    for method in ["Basic", "Full sync", "Full async"]:
        start = perf_counter()
        if method == "Basic":
            results = [basic(api, confirmed=True) for api in apis]
        elif method == "Full sync":
            results = [check_sync(api, confirmed=True) for api in apis]
        else:
            results = asyncio.run(batch(apis, confirmed=True))
        seconds = perf_counter() - start
        summary.append({"Method": method, "Execution Time (s)": seconds, **score(truth, results)})
        for case, result in zip(cases, results):
            observations.append({"Method": method, "Case": case["case"], "Status": result["code"],
                                 "Detected": "|".join(result["issues"])})
    output = ROOT / "experiment-output"
    output.mkdir(exist_ok=True)
    pd.DataFrame(observations).to_csv(output / "observations.csv", index=False)
    metrics = pd.DataFrame(summary)
    metrics.to_csv(output / "metrics.csv", index=False) 
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    experiment()