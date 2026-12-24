#!/usr/bin/env python3
"""Measures the resources used by the whole machine, above the level when it started.

Runs until it gets SIGTERM, then writes its figures to a file. Reading the whole machine covers
QEMU, Docker and helper processes in the same way. Linux only.
"""
import json
import os
import re
import signal
import sys
import time
from pathlib import Path

SAMPLES_PER_SECOND = 20


def used_memory_mb(root=Path("/")):
    """Memory that other programs cannot have. File caches do not count, because they can be dropped.

    Linux keeps recently freed pages in a list per CPU, and does not count them as available. On GitHub's
    runners the lists can hold 1 GB, so new use that is served from them would not show up.
    """
    fields = dict(line.split(":") for line in (root / "proc/meminfo").read_text().splitlines())
    unavailable = (int(fields["MemTotal"].split()[0]) - int(fields["MemAvailable"].split()[0])) * 1024
    listed = re.findall(r"^\s+count:\s+(\d+)", (root / "proc/zoneinfo").read_text(), re.MULTILINE)
    return (unavailable - sum(map(int, listed)) * os.sysconf("SC_PAGE_SIZE")) / 1024 ** 2


def used_cpu_seconds():
    user, nice, system, _idle, _iowait, irq, softirq = map(int, Path("/proc/stat").read_text().split()[1:8])
    return (user + nice + system + irq + softirq) / os.sysconf("SC_CLK_TCK")


def downloaded_bytes(root=Path("/")):
    """Bytes received from the network, each counted once.

    Docker's bridges pass on bytes that already arrived elsewhere. On GitHub's runners, so does a device
    with a master: Azure shows one connection as two devices, and the master counts the bytes of both.
    """
    total = 0
    for line in (root / "proc/net/dev").read_text().splitlines()[2:]:
        name, values = line.split(":")
        name = name.strip()
        if name.startswith(("lo", "docker", "br-", "veth")) or (root / "sys/class/net" / name / "master").exists():
            continue
        total += int(values.split()[0])
    return total


def main(output):
    stopped = []
    signal.signal(signal.SIGTERM, lambda *_: stopped.append(True))
    baseline = []
    for _ in range(10):
        baseline.append(used_memory_mb())
        time.sleep(0.05)
    memory = sorted(baseline)[len(baseline) // 2]
    cpu, network, start = used_cpu_seconds(), downloaded_bytes(), time.monotonic()
    Path(output + ".ready").touch()

    peak = samples = 0
    while not stopped:
        peak = max(peak, used_memory_mb() - memory)
        samples += 1
        # Sleep until the next multiple of the interval, so that slow readings do not add up.
        time.sleep(max(0.0, start + samples / SAMPLES_PER_SECOND - time.monotonic()))
    figures = {
        "peak_memory_mb": round(peak, 1),
        "cpu_seconds": round(used_cpu_seconds() - cpu, 2),
        "downloaded_bytes": downloaded_bytes() - network,
        "samples_per_second": round(samples / (time.monotonic() - start), 1),
    }
    Path(output + ".part").write_text(json.dumps(figures))
    os.rename(output + ".part", output)


if __name__ == "__main__":
    main(sys.argv[1])
