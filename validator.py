"""
validator.py
=============
Input validation utilities for Port Status Checker.

This module is intentionally free of any networking side effects
(other than DNS resolution, which is required to validate a host) so
that it can be unit tested in isolation.
"""

from __future__ import annotations

import socket
from dataclasses import dataclass

from config import MAX_PORT, MIN_PORT


class ValidationError(Exception):
    """Raised when user-supplied input fails validation."""


@dataclass(frozen=True)
class ResolvedHost:
    """Represents a validated, DNS-resolved target host."""
    original: str
    ip_address: str


def validate_port(port: int) -> int:
    """
    Validate that a port number is within the legal TCP port range.

    Args:
        port: The port number to validate.

    Returns:
        The validated port number.

    Raises:
        ValidationError: If the port is outside the 1-65535 range or
            is not an integer.
    """
    try:
        port_int = int(port)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Port must be an integer, got: {port!r}") from exc

    if not (MIN_PORT <= port_int <= MAX_PORT):
        raise ValidationError(
            f"Port {port_int} is out of range ({MIN_PORT}-{MAX_PORT})."
        )
    return port_int


def validate_port_range(start: int, end: int) -> tuple[int, int]:
    """
    Validate a start/end port range for a range scan.

    Args:
        start: The first port in the range (inclusive).
        end: The last port in the range (inclusive).

    Returns:
        A tuple of (start, end) validated port numbers.

    Raises:
        ValidationError: If either port is invalid or start > end.
    """
    start_v = validate_port(start)
    end_v = validate_port(end)

    if start_v > end_v:
        raise ValidationError(
            f"Start port ({start_v}) cannot be greater than end port ({end_v})."
        )
    return start_v, end_v


def validate_timeout(timeout: float) -> float:
    """
    Validate a socket timeout value.

    Args:
        timeout: The timeout, in seconds.

    Returns:
        The validated timeout as a float.

    Raises:
        ValidationError: If the timeout is not a positive number.
    """
    try:
        timeout_f = float(timeout)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Timeout must be a number, got: {timeout!r}") from exc

    if timeout_f <= 0:
        raise ValidationError("Timeout must be greater than 0 seconds.")
    return timeout_f


def validate_host(host: str) -> ResolvedHost:
    """
    Validate a hostname or IP address and resolve it to an IP address.

    Args:
        host: A hostname (e.g. "google.com") or IP address
            (e.g. "142.250.64.14").

    Returns:
        A ResolvedHost containing the original input and resolved IP.

    Raises:
        ValidationError: If the host is empty or cannot be resolved
            via DNS.
    """
    if not host or not host.strip():
        raise ValidationError("Host cannot be empty.")

    host = host.strip()

    try:
        ip_address = socket.gethostbyname(host)
    except socket.gaierror as exc:
        raise ValidationError(
            f"Could not resolve host '{host}'. Check the hostname/IP and your "
            f"network connection."
        ) from exc
    except socket.timeout as exc:
        raise ValidationError(f"DNS resolution for '{host}' timed out.") from exc

    return ResolvedHost(original=host, ip_address=ip_address)
