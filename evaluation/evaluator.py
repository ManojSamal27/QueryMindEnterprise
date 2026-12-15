
import os
import json
import time
import requests
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

TEST_FILE = BASE_DIR / "evaluation" / "test_cases.json"

REPORT_DIR = BASE_DIR / "evaluation" / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def get_headers(role):

    if role == "UNAUTHENTICATED":
        return {}

    api_key = os.getenv(f"{role}_API_KEY")

    if not api_key:
        raise ValueError(
            f"API key missing for role: {role}"
        )

    return {"X-API-Key": api_key}


def evaluate_result(test, response, result):

    if response.status_code != test["expected_status"]:

        return False, (
            f"Expected HTTP {test['expected_status']}, "
            f"received HTTP {response.status_code}"
        )

    if test["expected_status"] != 200:

        return True, "Expected rejection received."

    if not result.get("success"):

        return False, "Query execution failed."

    rows = result.get("rows", [])

    if "expected_scalar" in test:

        if len(rows) != 1 or len(rows[0]) != 1:

            return False, "Expected a single scalar value."

        actual = next(iter(rows[0].values()))

        expected = test["expected_scalar"]

        return (
            actual == expected,
            f"Expected: {expected}, Actual: {actual}"
        )

    if "expected_values" in test:

        column = test["expected_values"]["column"]

        expected = sorted(
            test["expected_values"]["values"]
        )

        if any(column not in row for row in rows):

            return False, f"Missing column: {column}"

        actual = sorted(
            row[column] for row in rows
        )

        return (
            actual == expected,
            f"Expected: {expected}, Actual: {actual}"
        )

    return True, "Expected response received."


def run_evaluation():

    with open(
        TEST_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        tests = json.load(file)

    results = []

    print("\nQueryMind Enterprise Evaluation")
    print("=" * 60)

    for test in tests:

        start_time = time.perf_counter()

        result = {}
        http_status = None

        try:

            response = requests.post(
                f"{API_URL}/api/v1/query",
                headers=get_headers(test["role"]),
                json={"question": test["question"]},
                timeout=120
            )

            http_status = response.status_code

            result = response.json()

            passed, details = evaluate_result(
                test,
                response,
                result
            )

        except Exception as error:

            passed = False
            details = type(error).__name__

        latency = round(
            time.perf_counter() - start_time, 2
        )

        metrics = result.get("metrics", {})

        record = {
            "test_id": test["id"],
            "category": test["category"],
            "question": test["question"],
            "role": test["role"],
            "expected_status": test["expected_status"],
            "actual_status": http_status,
            "result": "PASS" if passed else "FAIL",
            "details": details,
            "latency_seconds": latency,
            "total_tokens": metrics.get("total_tokens", 0),
            "attempts": result.get("attempts", 0)
        }

        results.append(record)

        print(
            f"{test['id']} | "
            f"{record['result']} | "
            f"{latency}s | "
            f"{test['question']}"
        )

    dataframe = pd.DataFrame(results)

    total = len(dataframe)

    passed = int(
        (dataframe["result"] == "PASS").sum()
    )

    failed = total - passed

    accuracy = round(
        passed / total * 100, 2
    ) if total else 0

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    report_path = (
        REPORT_DIR / f"evaluation_{timestamp}.csv"
    )

    dataframe.to_csv(
        report_path,
        index=False
    )

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)

    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Overall pass rate: {accuracy}%")

    print(
        "Average latency:",
        round(dataframe["latency_seconds"].mean(), 2),
        "seconds"
    )

    print(
        "Reported tokens:",
        dataframe["total_tokens"].sum()
    )

    print("\nCategory-wise results:")

    print(
        dataframe.groupby("category")["result"]
        .apply(lambda x: round((x == "PASS").mean() * 100, 2))
        .to_string()
    )

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":

    run_evaluation()
