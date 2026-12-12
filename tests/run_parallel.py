# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Paralleler Test-Runner für tests/should_*.py.

Jeder Testfall läuft in einem eigenen Worker-Prozess (unittest-CLI); die
Test-IDs werden per Round-Robin auf die Worker verteilt. Prozesse statt
Threads, weil jeder GTK-Worker seine eigene Anzeige-Verbindung braucht.

Ausführen:
    python tests/run_parallel.py [-j ANZAHL]
oder über Meson:
    meson test -C build
"""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent
WORKER_TIMEOUT_S = 240
# Obergrenze für die automatisch gewählte Worker-Zahl: Die UI-Tests sind
# frame-clock-getrieben — zu viele parallele Fenster erzeugen Last und
# damit Timing-Flakiness statt Durchsatz.
MAX_DEFAULT_WORKERS = 4


SUPPORT_MODULES = {"helpers", "ui_support", "run_parallel"}
# Präfix der Testmethoden (Konvention: should_<erwartetes Verhalten>)
TEST_METHOD_PREFIX = "should_"


def collect_test_ids() -> list[str]:
    """Alle Test-IDs aus tests/*.py einsammeln, ohne sie auszuführen.

    Die Hilfs-Module (helpers, ui_support, run_parallel) liefern keine
    Tests und werden herausgefiltert. Der Loader muss das Methoden-
    Präfix kennen, sonst findet er keine `should_*`-Testmethoden.
    """
    loader = unittest.TestLoader()
    loader.testMethodPrefix = TEST_METHOD_PREFIX
    suite = loader.discover(str(TESTS_DIR), pattern="*.py")
    ids: list[str] = []

    def walk(node: unittest.TestSuite) -> None:
        for item in node:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                module = item.id().split(".", 1)[0]
                if module not in SUPPORT_MODULES:
                    ids.append(item.id())

    walk(suite)
    return ids


def shard_ids(ids: list[str], workers: int) -> list[list[str]]:
    """IDs deterministisch im Round-Robin auf die Worker verteilen."""
    chunks: list[list[str]] = [[] for _ in range(workers)]
    for index, test_id in enumerate(sorted(ids)):
        chunks[index % workers].append(test_id)
    return chunks


def run_worker(shard: int, chunk: list[str]) -> tuple[bool, int, str]:
    """Führt einen Shard als unittest-Subprozess aus → (ok, Anzahl, Log)."""
    env = os.environ.copy()
    extra = os.pathsep.join((str(PROJECT_ROOT / "src"), str(TESTS_DIR)))
    if env.get("PYTHONPATH"):
        env["PYTHONPATH"] = extra + os.pathsep + env["PYTHONPATH"]
    else:
        env["PYTHONPATH"] = extra

    cmd = [sys.executable, "-m", "unittest", "-v", *chunk]
    try:
        proc = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=WORKER_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return False, len(chunk), f"Worker {shard}: Timeout nach {WORKER_TIMEOUT_S}s"

    log = (proc.stdout or "") + (proc.stderr or "")
    match = re.search(r"^Ran (\d+) tests", log, re.MULTILINE)
    ran = int(match.group(1)) if match else 0
    return proc.returncode == 0, ran, log


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Führt alle should_*-Testfälle parallel aus."
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=min(os.cpu_count() or 4, MAX_DEFAULT_WORKERS),
        help=f"Anzahl paralleler Worker (Default: min(Kerne, {MAX_DEFAULT_WORKERS}))",
    )
    args = parser.parse_args()

    ids = collect_test_ids()
    if not ids:
        print("Keine Testfälle gefunden (tests/should_*.py).", file=sys.stderr)
        return 1
    jobs = max(1, min(args.jobs, len(ids)))
    chunks = shard_ids(ids, jobs)
    print(f"{len(ids)} Testfälle auf {jobs} Worker verteilt …")

    start = time.monotonic()
    failed_shards = 0
    ran_total = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        pending = [
            (shard, pool.submit(run_worker, shard, chunk))
            for shard, chunk in enumerate(chunks)
        ]
        for shard, future in pending:
            ok, ran, log = future.result()
            ran_total += ran
            label = "OK" if ok else "FEHLGESCHLAGEN"
            print(f"\n=== Worker {shard}: {label} ({ran} Tests) ===")
            print(log.rstrip())
            if not ok:
                failed_shards += 1

    elapsed = time.monotonic() - start
    summary = "OK" if failed_shards == 0 else f"{failed_shards} Worker fehlgeschlagen"
    print(f"\n{ran_total}/{len(ids)} Testfälle in {elapsed:.1f}s — {summary}")
    return 0 if failed_shards == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
