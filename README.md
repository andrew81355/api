# API Failure Detection and Analysis System

A web application for testing APIs, detecting failures, analyzing response times and generating reports.

## Requirements

- Python 3.11 or higher

## Installation

```bash
pip install -r requirements.txt
```

## Running the Application

Start the demo server in the first terminal.

```bash
python -m uvicorn demo_server:app --port 8765
```

Start the web application in the second terminal.

```bash
python -m streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Demo Testing

1. Open API Testing.
2. Click Load Demo APIs.
3. Click Test All APIs.
4. Confirm POST requests.

Expected results are 2 passed and 7 failed checks. Seven endpoints intentionally simulate API failures.

## Running Tests

```bash
python -m pytest tests/test_async.py tests/test_reports.py tests/test_storege.py tests/tests.py
```