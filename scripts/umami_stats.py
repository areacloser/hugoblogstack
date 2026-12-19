"""Fetch only the three public counters for the Hugo footer."""

import json
import os
import time
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import urlencode

WEBSITE_ID = "7fc4e78e-f7e4-41df-a81e-fd5bb2d00657"
START_MS = 1783746000000  # Keep the original footer's reporting window.
SNAPSHOT = Path("static/umami-stats.json")


def counters(data):
    result = {}
    for key in ("pageviews", "visitors", "visits"):
        value = data.get(key) if isinstance(data, dict) else None
        if isinstance(value, dict):  # Umami v2 wraps totals in {value, prev}.
            value = value.get("value")
        if type(value) is not int or not 0 <= value <= 2**53 - 1:
            raise ValueError("Invalid Umami counter")
        result[key] = value
    return result


def fetch(host, path, headers):
    # HTTPSConnection does not follow redirects. Never forward the token.
    client = HTTPSConnection(host, timeout=10)
    try:
        client.request("GET", path, headers=headers)
        response = client.getresponse()
        if response.status != 200:
            return None
        return counters(json.loads(response.read(65536)))
    except (OSError, HTTPException, ValueError, RecursionError):
        # Upstream messages and exceptions may include request details.
        return None
    finally:
        client.close()


def main():
    token = os.environ.get("UMAMI_TOKEN", "").strip()
    stats = None
    if token:
        query = urlencode({
            "startAt": START_MS,
            "endAt": int(time.time() * 1000),
            "timezone": "Asia/Shanghai",
        })
        stats = fetch(
            "umami.areacloser.top",
            f"/api/websites/{WEBSITE_ID}/stats?{query}",
            {"Authorization": f"Bearer {token}"},
        )
    if stats is None:
        reason = "Umami request failed" if token else "UMAMI_TOKEN is not configured"
        print(f"::warning::{reason}. Trying the last published totals.")
        stats = fetch("blog.areacloser.top", "/umami-stats.json", {})
    if stats is not None:
        SNAPSHOT.write_text(json.dumps(stats) + "\n", encoding="utf-8")
    else:
        print("::warning::No published totals available. Continuing without new stats.")


if __name__ == "__main__":
    main()
