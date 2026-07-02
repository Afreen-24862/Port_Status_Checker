"""
utils.py
========
Shared helper functions: result export (TXT/CSV) and small formatting
utilities used by main.py and scanner.py.
"""

from __future__ import annotations

import csv
import os
from datetime import datetime
from typing import Iterable

from config import RESULTS_DIR
from scanner import PortResult


def timestamped_filename(prefix: str, extension: str) -> str:
    """
    Build a timestamped filename such as 'scan_2026-07-01_103500.csv'.

    Args:
        prefix: Filename prefix (e.g. "scan").
        extension: File extension without the leading dot (e.g. "csv").

    Returns:
        A filename string (not a full path).
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def save_results_txt(
    results: Iterable[PortResult],
    host: str,
    ip_address: str,
    scan_duration: float,
    filename: str | None = None,
) -> str:
    """
    Save scan results to a plain-text report file.

    Args:
        results: An iterable of PortResult objects.
        host: The originally supplied host/hostname.
        ip_address: The resolved IP address of the host.
        scan_duration: Total scan duration in seconds.
        filename: Optional explicit filename; auto-generated if omitted.

    Returns:
        The full path to the saved file.
    """
    results = list(results)
    filename = filename or timestamped_filename("scan", "txt")
    filepath = os.path.join(RESULTS_DIR, filename)

    open_count = sum(1 for r in results if r.is_open)
    closed_count = len(results) - open_count

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("=" * 50 + "\n")
        f.write("PORT STATUS CHECKER\n")
        f.write("=" * 50 + "\n")
        f.write(f"Target Host   : {host}\n")
        f.write(f"IP Address    : {ip_address}\n")
        f.write(f"Scan Time     : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("-" * 50 + "\n")

        for r in results:
            status = "Open" if r.is_open else "Closed"
            f.write(
                f"Port {r.port:<6} {r.service:<12} "
                f"{status:<7} ({r.response_time_ms:.2f} ms)\n"
            )

        f.write("-" * 50 + "\n")
        f.write(f"Scan Duration : {scan_duration:.2f} seconds\n")
        f.write("\nSummary\n")
        f.write(f"Total Ports   : {len(results)}\n")
        f.write(f"Open Ports    : {open_count}\n")
        f.write(f"Closed Ports  : {closed_count}\n")

    return filepath


def save_results_csv(
    results: Iterable[PortResult],
    host: str,
    ip_address: str,
    filename: str | None = None,
) -> str:
    """
    Save scan results to a CSV file.

    Args:
        results: An iterable of PortResult objects.
        host: The originally supplied host/hostname.
        ip_address: The resolved IP address of the host.
        filename: Optional explicit filename; auto-generated if omitted.

    Returns:
        The full path to the saved file.
    """
    results = list(results)
    filename = filename or timestamped_filename("scan", "csv")
    filepath = os.path.join(RESULTS_DIR, filename)

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["Host", "IP Address", "Port", "Service", "Status", "Response Time (ms)", "Timestamp"]
        )
        scan_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for r in results:
            writer.writerow(
                [
                    host,
                    ip_address,
                    r.port,
                    r.service,
                    "Open" if r.is_open else "Closed",
                    f"{r.response_time_ms:.2f}",
                    scan_ts,
                ]
            )

    return filepath


def format_duration(seconds: float) -> str:
    """
    Format a duration in seconds into a human-readable string.

    Args:
        seconds: Duration in seconds.

    Returns:
        A string such as "1.83 seconds" or "1 minute 12.30 seconds".
    """
    if seconds < 60:
        return f"{seconds:.2f} seconds"
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes)} minute(s) {secs:.2f} seconds"
