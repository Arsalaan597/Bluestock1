"""
EXPERIMENTAL SCRIPT

Purpose:
Investigate MFAPI scheme catalogue pagination
and identify the HDFC Top 100 scheme.

Findings:
See reports/day1_api_investigation.md

Status:
Investigation completed. Not part of the production pipeline.
"""

import requests

schemes = ["SBI", "ICICI", "Nippon", "Axis", "Kotak"]

for name in schemes:

    url = f"https://api.mfapi.in/mf/search?q={name}"

    response = requests.get(url, timeout=30)

    print(f"\n{'='*60}")
    print("SEARCH:", name)

    if response.status_code == 200:
        results = response.json()

        for scheme in results:
            print(scheme["schemeCode"], scheme["schemeName"])
    else:
        print("Request failed:", response.status_code)
