"""
test_scanner.py
================
Pytest test suite for Port Status Checker.

Network calls are mocked wherever possible so the suite runs quickly
and deterministically without depending on real hosts being reachable
or specific ports being open/closed on the test machine.

Run with:
    pytest -v
"""

from __future__ import annotations

import socket
from unittest.mock import MagicMock, patch

import pytest

from scanner import PortResult, PortScanner
from validator import ValidationError, validate_host, validate_port, validate_port_range, validate_timeout


# ---------------------------------------------------------------------------
# Host validation
# ---------------------------------------------------------------------------
class TestHostValidation:
    def test_valid_host_resolves(self):
        """A valid, resolvable host should return a ResolvedHost with an IP."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            resolved = validate_host("example.com")
        assert resolved.original == "example.com"
        assert resolved.ip_address == "93.184.216.34"

    def test_valid_ip_address_passthrough(self):
        """A literal IP address should resolve to itself."""
        with patch("socket.gethostbyname", return_value="127.0.0.1"):
            resolved = validate_host("127.0.0.1")
        assert resolved.ip_address == "127.0.0.1"

    def test_invalid_host_raises(self):
        """An unresolvable host should raise ValidationError."""
        with patch("socket.gethostbyname", side_effect=socket.gaierror("Name or service not known")):
            with pytest.raises(ValidationError):
                validate_host("this-host-does-not-exist.invalid")

    def test_empty_host_raises(self):
        """An empty or whitespace-only host string should raise ValidationError."""
        with pytest.raises(ValidationError):
            validate_host("")
        with pytest.raises(ValidationError):
            validate_host("   ")

    def test_dns_timeout_raises(self):
        """A DNS timeout should be surfaced as a ValidationError."""
        with patch("socket.gethostbyname", side_effect=socket.timeout):
            with pytest.raises(ValidationError):
                validate_host("slow-dns.example")


# ---------------------------------------------------------------------------
# Port / timeout validation
# ---------------------------------------------------------------------------
class TestPortValidation:
    def test_valid_port(self):
        assert validate_port(80) == 80
        assert validate_port("443") == 443

    def test_invalid_port_too_low(self):
        with pytest.raises(ValidationError):
            validate_port(0)

    def test_invalid_port_too_high(self):
        with pytest.raises(ValidationError):
            validate_port(70000)

    def test_invalid_port_non_numeric(self):
        with pytest.raises(ValidationError):
            validate_port("not-a-port")

    def test_valid_port_range(self):
        assert validate_port_range(20, 100) == (20, 100)

    def test_invalid_port_range_reversed(self):
        with pytest.raises(ValidationError):
            validate_port_range(100, 20)

    def test_valid_timeout(self):
        assert validate_timeout(1.5) == 1.5

    def test_invalid_timeout_zero_or_negative(self):
        with pytest.raises(ValidationError):
            validate_timeout(0)
        with pytest.raises(ValidationError):
            validate_timeout(-3)


# ---------------------------------------------------------------------------
# Port scanning behaviour
# ---------------------------------------------------------------------------
class TestPortScanner:
    def test_open_port_detected(self):
        """connect_ex returning 0 should be reported as an open port."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("127.0.0.1", timeout=1.0)
            result = scanner.check_port(80)

        assert isinstance(result, PortResult)
        assert result.is_open is True
        assert result.port == 80
        assert result.error is None

    def test_closed_port_detected(self):
        """connect_ex returning a non-zero code should be reported as closed."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 111  # ECONNREFUSED

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("127.0.0.1", timeout=1.0)
            result = scanner.check_port(9999)

        assert result.is_open is False
        assert result.port == 9999

    def test_timeout_handling(self):
        """A socket.timeout during connect should produce a closed result with an error message."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = socket.timeout

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("10.255.255.1", timeout=0.1)
            result = scanner.check_port(81)

        assert result.is_open is False
        assert result.error is not None
        assert "timed out" in result.error.lower()

    def test_generic_os_error_handled_gracefully(self):
        """Unexpected OS-level errors should not raise, but be captured in the result."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = OSError("Network is unreachable")

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("192.0.2.1", timeout=1.0)
            result = scanner.check_port(443)

        assert result.is_open is False
        assert "unreachable" in result.error.lower()

    def test_service_name_assigned(self):
        """Well-known ports should be labeled with their standard service name."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("127.0.0.1", timeout=1.0)
            result = scanner.check_port(443)

        assert result.service == "HTTPS"

    def test_scan_range_returns_sorted_results(self):
        """scan_range should return one result per port, sorted ascending."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1  # all closed

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("127.0.0.1", timeout=0.5, max_threads=5)
            results = scanner.scan_range(20, 25)

        assert len(results) == 6
        assert [r.port for r in results] == [20, 21, 22, 23, 24, 25]

    def test_scan_range_progress_callback_invoked(self):
        """The progress callback should be called once per completed port."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1

        calls = []

        def progress_cb(done: int, total: int) -> None:
            calls.append((done, total))

        with patch("socket.socket", return_value=mock_sock):
            scanner = PortScanner("127.0.0.1", timeout=0.5, max_threads=5)
            scanner.scan_range(1, 5, progress_callback=progress_cb)

        assert len(calls) == 5
        assert calls[-1] == (5, 5)
