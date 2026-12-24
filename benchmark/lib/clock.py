#!/usr/bin/env python3
"""Records the two runs that compare ApkSim's clocks: clock.py OUT FIRST"""
import json
import sys
from pathlib import Path

import results

out, first = Path(sys.argv[1]), sys.argv[2]
comparison = {"first": first}
for clock in ("simulated", "real"):
    folder = out / f"clock-{clock}"
    tests, incomplete, _ = results.read_junit(folder / "tests.xml")
    if incomplete:
        sys.exit(f"{clock} clock: {incomplete}")
    start, end = map(float, (folder / "span").read_text().split())
    comparison[clock] = {"seconds": round(end - start, 3), "tests": tests}
(out / "clock.json").write_text(json.dumps(comparison, indent=2))
