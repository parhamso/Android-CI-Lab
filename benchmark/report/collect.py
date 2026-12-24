#!/usr/bin/env python3
"""Gathers the raw results of one benchmark: collect.py BUILDS ROUNDS RUNS RESULTS

BUILDS is the folder made by build.sh, RUNS is searched for result.json files, and RESULTS is the new
folder to publish. ROUNDS is the number of rounds that were asked for, so that missing runs show up.
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

import results


def origin():
    """The address of the repository and of the workflow run, or None outside GitHub Actions."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return None
    repository = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    return {"repository": repository, "run": f"{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}/attempts/{attempt}"}


def main(builds, rounds, runs, output):
    built = json.loads((builds / "builds.json").read_text())
    for folder in ("runs", "defects"):
        (output / folder).mkdir(parents=True)
    (output / "benchmark.json").write_text(json.dumps({"rounds": rounds, "origin": origin(), **built}, indent=2) + "\n")
    count = 0
    for path in sorted(runs.rglob("result.json")):
        result = results.load(path)
        if result["kind"] == "timed":
            target = output / "runs" / f"{result['device']}-{result['cache']}-{result['round']:02}.json"
        else:
            target = output / "defects" / f"{result['build']}-{result['device']}-{result['attempt']}.json"
        if target.exists():
            sys.exit(f"{path}: there is already a result for {target.stem}")
        shutil.copyfile(path, target)
        count += 1
    print(f"Collected {count} results in {output}")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
