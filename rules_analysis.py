import json
CATEGORIES = {
    1: "Informational",
    2: "Success",
    3: "Redirection",
    4: "Client Error",
    5: "Server Error",
}


def status_issues(code, expected):
    if code == expected:
        return []
    issues = ["Unexpected HTTP Status"]
    group = code // 100
    if group in (4, 5):
        issues.append(CATEGORIES[group])
    return issues

def invalid_number(value):
    raise json.JSONDecodeError("Invalid number", value, 0)


def valid_json(content):
    try:
        json.loads(content, parse_constant=invalid_number) # for nan, infinity call invalid number
    except (ValueError, RecursionError):
        return False
    return True


def json_verdict(content, required):
    if not required:
        return "Skipped"
    if valid_json(content):
        return "Valid"
    else:
        return "Invalid"
def evaluate(api, code, content, ms, error=None):
    verdict = "Skipped"
    if error:
        issues = [error]
    else:
        issues = status_issues(code, api["expected"])  # check http status code if = expected
        verdict = json_verdict(content, api["expect_json"])  # check json
        if verdict == "Invalid":
            issues.append("Malformed JSON")
        if ms > api["max_ms"]:
            issues.append("Slow Response")
    return {
        "code": code, "expected": api["expected"],
        "ms": ms, "json_check": verdict,
        advice: advise(code, issues),
        "issues": issues, "passed": not issues,
    }


BY_CODE = {
    400: "Check request parameters.",
    401: "Check access token and authentication.",
    403: "Check permissions.",
    404: "Verify the endpoint URL.",
    405: "Check the HTTP method.",
    408: "Review request timeout settings.",
    429: "Check API rate limits.",
    500: "Check server logs.",
    502: "Check gateway configuration.",
    503: "Check service availability.",
    504: "Check gateway timeout settings.",
}
BY_GROUP = {
    1: "Check the final response.",
    2: "Review the expected success code.",
    3: "Review the redirect destination.",
    4: "Check request details and permissions.",
    5: "Review server health and logs.",
}
BY_ISSUE = {
    "Timeout": "Check server availability and timeout settings.",
    "Connection Error": "Check the address and network connection.",
    "Malformed JSON": "Verify the response format.",
    "Slow Response": "Investigate server performance.",
}


def advise(code, issues):
    advice = []
    for issue in issues:
        if issue == "Unexpected HTTP Status":
            general = BY_GROUP.get(code // 100, "Check the expected HTTP status.")
            advice.append(BY_CODE.get(code, general))  #  get advice by code else by group
        elif issue in BY_ISSUE:
            advice.append(BY_ISSUE[issue])
    return " ".join(advice)