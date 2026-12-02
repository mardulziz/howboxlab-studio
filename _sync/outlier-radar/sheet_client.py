#!/usr/bin/env python3
import json
import os
import sys
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")


class AppsScriptRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return urllib.request.Request(
            newurl,
            headers={"User-Agent": "OutlierRadar/1.0"},
            origin_req_host=req.origin_req_host,
            unverifiable=True,
            method="GET",
        )


opener = urllib.request.build_opener(AppsScriptRedirectHandler)


def load_webapp_url():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["webapp_url"]


def call_webapp(payload):
    url = load_webapp_url()
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "OutlierRadar/1.0",
        },
        method="POST",
    )
    try:
        with opener.open(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except Exception as e:
        return {"status": "error", "error": str(e)}


def append_outliers(rows):
    return call_webapp({"action": "appendOutliers", "rows": rows})


def append_blueprints(rows):
    return call_webapp({"action": "appendBlueprints", "rows": rows})


def append_us_tech_radar(rows):
    return call_webapp({"action": "appendUsTechRadar", "rows": rows})


def write_us_tech_radar_report(summary_rows, table_rows):
    return call_webapp({
        "action": "writeUsTechRadarReport",
        "summaryRows": summary_rows,
        "tableRows": table_rows,
    })


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print(json.dumps(call_webapp({"action": "test"}), indent=2))
    elif len(sys.argv) > 2 and sys.argv[1] == "push-blueprints":
        with open(sys.argv[2], "r", encoding="utf-8") as f:
            rows = json.load(f)
        print(json.dumps(append_blueprints(rows), indent=2))
    elif len(sys.argv) > 2 and sys.argv[1] == "push-us-radar":
        with open(sys.argv[2], "r", encoding="utf-8") as f:
            rows = json.load(f)
        print(json.dumps(append_us_tech_radar(rows), indent=2))
    else:
        print("Usage: sheet_client.py test | push-blueprints <rows.json> | push-us-radar <rows.json>")
