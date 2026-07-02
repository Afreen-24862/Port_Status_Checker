"""
config.py
=========
Central configuration module for Port Status Checker.

Holds constants, default settings, and the well-known port -> service
name mapping used throughout the application. Keeping these values in
one place makes the rest of the codebase easier to maintain and test.
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------------
# General application metadata
# --------------------------------------------------------------------------
APP_NAME: str = "Port Status Checker"
APP_VERSION: str = "1.0.0"

# --------------------------------------------------------------------------
# Networking defaults
# --------------------------------------------------------------------------
DEFAULT_TIMEOUT: float = 1.0          # seconds
DEFAULT_MAX_THREADS: int = 100        # worker threads for range scans
MIN_PORT: int = 1
MAX_PORT: int = 65535

# --------------------------------------------------------------------------
# Directory locations
# --------------------------------------------------------------------------
BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR: str = os.path.join(BASE_DIR, "results")
LOGS_DIR: str = os.path.join(BASE_DIR, "logs")

# Ensure output directories always exist so the app can run right after
# a fresh `git clone` without manual setup.
os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# --------------------------------------------------------------------------
# Well-known service names for common ports.
# Used for display purposes only; not a substitute for real service
# fingerprinting/banner grabbing.
# --------------------------------------------------------------------------
COMMON_PORTS: dict[int, str] = {
    20: "FTP-DATA",
    21: "FTP",
    22: "SSH",
    23: "TELNET",
    25: "SMTP",
    53: "DNS",
    67: "DHCP-Server",
    68: "DHCP-Client",
    69: "TFTP",
    80: "HTTP",
    110: "POP3",
    119: "NNTP",
    123: "NTP",
    135: "MS-RPC",
    137: "NetBIOS-NS",
    138: "NetBIOS-DGM",
    139: "NetBIOS-SSN",
    143: "IMAP",
    161: "SNMP",
    162: "SNMP-Trap",
    179: "BGP",
    194: "IRC",
    389: "LDAP",
    443: "HTTPS",
    445: "SMB",
    465: "SMTPS",
    514: "Syslog",
    515: "LPD",
    587: "SMTP-Submission",
    631: "IPP",
    993: "IMAPS",
    995: "POP3S",
    1433: "MSSQL",
    1521: "Oracle-DB",
    3306: "MySQL",
    3389: "RDP",
    5432: "PostgreSQL",
    5900: "VNC",
    6379: "Redis",
    8080: "HTTP-Alt",
    8443: "HTTPS-Alt",
    27017: "MongoDB",
}


def get_service_name(port: int) -> str:
    """
    Return a human-readable service name for a given port number.

    Falls back to the standard library's socket.getservbyport when the
    port is not present in COMMON_PORTS, and finally to "Unknown" if
    no name can be resolved.

    Args:
        port: TCP port number.

    Returns:
        The best-effort service name as a string.
    """
    if port in COMMON_PORTS:
        return COMMON_PORTS[port]

    try:
        import socket
        return socket.getservbyport(port, "tcp").upper()
    except (OSError, ValueError):
        return "Unknown"
