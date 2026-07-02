"""
scanner.py
==========
Core TCP port scanning engine for Port Status Checker.

Contains the PortResult data model and the PortScanner class, which
supports both single-port checks and multi-threaded range scans.
"""

from __future__ import annotations

import socket
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Callable, Optional

from config import DEFAULT_MAX_THREADS, DEFAULT_TIMEOUT, get_service_name


@dataclass
class PortResult:
    """Represents the outcome of a single port check."""

    port: int
    is_open: bool
    service: str
    response_time_ms: float
    error: Optional[str] = field(default=None)


class PortScanner:
    """
    A TCP port scanner supporting single-port and multi-threaded
    range scanning against a single resolved IP address.
    """

    def __init__(self, ip_address: str, timeout: float = DEFAULT_TIMEOUT, max_threads: int = DEFAULT_MAX_THREADS):
        """
        Args:
            ip_address: The resolved IP address to scan.
            timeout: Socket connection timeout, in seconds.
            max_threads: Maximum worker threads used for range scans.
        """
        self.ip_address = ip_address
        self.timeout = timeout
        self.max_threads = max_threads

    def check_port(self, port: int) -> PortResult:
        """
        Check whether a single TCP port is open.

        Attempts a TCP connection using socket.connect_ex, which
        returns an error indicator instead of raising an exception on
        connection failure -- ideal for scanning many ports quickly.

        Args:
            port: The TCP port number to check.

        Returns:
            A PortResult describing the outcome.
        """
        service = get_service_name(port)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)

        start = time.perf_counter()
        try:
            result_code = sock.connect_ex((self.ip_address, port))
            elapsed_ms = (time.perf_counter() - start) * 1000
            is_open = result_code == 0
            return PortResult(
                port=port,
                is_open=is_open,
                service=service,
                response_time_ms=elapsed_ms,
            )
        except socket.timeout:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return PortResult(
                port=port,
                is_open=False,
                service=service,
                response_time_ms=elapsed_ms,
                error="Connection timed out",
            )
        except OSError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return PortResult(
                port=port,
                is_open=False,
                service=service,
                response_time_ms=elapsed_ms,
                error=str(exc),
            )
        finally:
            sock.close()

    def scan_range(
        self,
        start_port: int,
        end_port: int,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[PortResult]:
        """
        Scan an inclusive range of ports using a thread pool.

        Args:
            start_port: First port in the range (inclusive).
            end_port: Last port in the range (inclusive).
            progress_callback: Optional callable invoked as
                progress_callback(completed_count, total_count) after
                each port finishes, useful for progress bars.

        Returns:
            A list of PortResult objects sorted by port number.
        """
        ports = list(range(start_port, end_port + 1))
        total = len(ports)
        results: list[PortResult] = []
        completed = 0

        worker_count = min(self.max_threads, total) or 1

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            future_to_port = {executor.submit(self.check_port, p): p for p in ports}
            for future in as_completed(future_to_port):
                results.append(future.result())
                completed += 1
                if progress_callback:
                    progress_callback(completed, total)

        results.sort(key=lambda r: r.port)
        return results
