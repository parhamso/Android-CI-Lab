#!/usr/bin/env python3
"""Checks that every version pinned in versions.env still exists and is what would be used.

SDK packages are installed by sdkmanager, which always takes the latest stable revision, so a
newer revision is an error here: update versions.env and treat it as a new benchmark.
"""
import json
import re
import shlex
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "https://dl.google.com/android/repository/"
SDK_PACKAGES = ("SYSTEM_IMAGE", "PLATFORM", "BUILD_TOOLS", "SDK_TOOLS", "PLATFORM_TOOLS")


def load(path=ROOT / "benchmark/versions.env"):
    """The variables in versions.env, read without running it."""
    words = shlex.split(Path(path).read_text(), comments=True)
    return dict(word.split("=", 1) for word in words)


def fetch(url, headers=None):
    # Adoptium refuses Python's default user agent.
    headers = {"User-Agent": "version-check", **(headers or {})}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
        return response.read(), response.headers


def sdk_packages():
    """Latest stable revision and Linux checksums of each SDK package, by path."""
    packages = {}
    for listing in ("repository2-3.xml", "sys-img/google_atd/sys-img2-3.xml"):
        root = ElementTree.fromstring(fetch(REPOSITORY + listing)[0])
        channels = {channel.get("id"): channel.text for channel in root.iter("channel")}
        for package in root.iter("remotePackage"):
            if channels[package.find("channelRef").get("ref")] != "stable":
                continue
            revision = tuple(int(part.text) for part in package.find("revision"))
            checksums = [
                archive.findtext("complete/checksum")
                for archive in package.iter("archive")
                if archive.findtext("host-os") in (None, "linux")
            ]
            path = package.get("path")
            if path not in packages or revision > packages[path][0]:
                packages[path] = revision, checksums
    return packages


def check_sdk(pins):
    packages = sdk_packages()
    for name in SDK_PACKAGES:
        path, pinned = pins[name], pins[name + "_REVISION"]
        revision, checksums = packages.get(path, ((), []))
        latest = ".".join(map(str, revision))
        yield f"{path} {pinned}", (
            None if latest == pinned and pins[name + "_SHA1"] in checksums
            else f"the latest stable revision is {latest or 'missing'} with checksum {checksums}"
        )


def check_apksim(pins):
    registry, repository = pins["APKSIM_IMAGE"].split("/", 1)
    token = json.loads(fetch(f"https://{registry}/token?scope=repository:{repository}:pull")[0])["token"]
    _, headers = fetch(
        f"https://{registry}/v2/{repository}/manifests/{pins['APKSIM_VERSION']}",
        {"Authorization": f"Bearer {token}", "Accept": "application/vnd.oci.image.index.v1+json"},
    )
    digest = headers["Docker-Content-Digest"]
    yield f"ApkSim {pins['APKSIM_VERSION']}", None if digest == pins["APKSIM_DIGEST"] else f"the digest is {digest}"


def check_java(pins):
    release = urllib.parse.quote(f"jdk-{pins['JAVA_VERSION']}", safe="")
    query = "architecture=x64&os=linux&image_type=jdk&jvm_impl=hotspot"
    data = json.loads(fetch(f"https://api.adoptium.net/v3/assets/release_name/eclipse/{release}?{query}")[0])
    checksum = data["binaries"][0]["package"]["checksum"]
    yield f"Java {pins['JAVA_VERSION']}", None if checksum == pins["JAVA_SHA256"] else f"the checksum is {checksum}"


def check_actions(pins):
    for name, value in pins.items():
        if not name.startswith("ACTION_"):
            continue
        action, tag, commit = value.split()
        lines = subprocess.run(
            ["git", "ls-remote", f"https://github.com/{action}", f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"],
            capture_output=True, text=True, check=True,
        ).stdout.split("\n")
        # An annotated tag has a second line, ending in ^{}, with the commit it points to.
        found = [line.split()[0] for line in lines if line][-1:]
        yield f"{action} {tag}", None if found == [commit] else f"the tag points to {found}"


def check_workflows(pins, folder=ROOT / ".github/workflows"):
    """Workflow files cannot read versions.env, so check that they agree with it."""
    allowed = {}
    for name, value in pins.items():
        if name.startswith("ACTION_"):
            action, tag, commit = value.split()
            allowed[action] = f"{commit} # {tag}"
    for path in sorted(folder.glob("*.yml")):
        text = path.read_text()
        # The part of an action's name after the repository is a folder in it, such as actions/cache/save.
        uses = re.findall(r"uses:\s*([^/\s]+/[^/@\s]+)([^@\s]*)@(.+)", text)
        wrong = [f"{action}{folder}@{version}" for action, folder, version in uses if allowed.get(action) != version.strip()]
        if len(uses) != text.count("uses:"):
            wrong.append("an action without a version")
        wrong += [f"runs-on: {r}" for r in re.findall(r"runs-on:\s*(\S+)", text) if r != pins["RUNNER"]]
        wrong += [f"java-version: {v}" for v in re.findall(r"java-version:\s*'?([^'\s]+)", text) if v != pins["JAVA_VERSION"]]
        yield f"{path.name} uses the pinned versions", f"not pinned in versions.env: {wrong}" if wrong else None


def run(check, pins):
    try:
        return list(check(pins))
    except (OSError, LookupError, ValueError, subprocess.CalledProcessError) as error:
        return [(check.__name__, f"could not be checked: {error!r}")]


def main():
    pins, failed = load(), False
    checks = (check_workflows, check_apksim, check_java, check_actions, check_sdk)
    with ThreadPoolExecutor() as pool:
        for results in pool.map(lambda check: run(check, pins), checks):
            for name, problem in results:
                failed |= problem is not None
                print(f"{'FAILED' if problem else 'ok':6}  {name}{': ' + problem if problem else ''}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
