#!/usr/bin/env python3
"""
main.py
=======
Command-line entry point for Port Status Checker.

Usage examples:
    python main.py --host google.com --port 80
    python main.py --host 192.168.1.10 --start 20 --end 100
    python main.py --host example.com --port 443 --timeout 2.5
    python main.py --host example.com --start 1 --end 1024 --csv --txt

Run `python main.py --help` for the full list of options.
"""

from __future__ import annotations

import argparse
import sys
import time

from colorama import Fore, Style, init as colorama_init
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from config import APP_NAME, APP_VERSION, DEFAULT_MAX_THREADS, DEFAULT_TIMEOUT
from logger import get_logger
from scanner import PortResult, PortScanner
from utils import format_duration, save_results_csv, save_results_txt
from validator import ValidationError, validate_host, validate_port, validate_port_range, validate_timeout

colorama_init(autoreset=True)
console = Console()
logger = get_logger(console_level=30)  # WARNING and above on console


def build_parser() -> argparse.ArgumentParser:
    """
    Build and return the argparse.ArgumentParser for the CLI.

    Returns:
        A fully configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=(
            f"{APP_NAME} v{APP_VERSION} - Check whether TCP ports on a host "
            "are open or closed."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --host google.com --port 80\n"
            "  python main.py --host 192.168.1.10 --start 20 --end 100\n"
            "  python main.py --host example.com --port 443 --timeout 2\n"
            "  python main.py --host example.com --start 1 --end 1024 --csv --txt\n"
        ),
    )
    parser.add_argument("--host", required=True, help="Target hostname or IP address to scan.")

    port_group = parser.add_mutually_exclusive_group(required=True)
    port_group.add_argument("--port", type=int, help="A single TCP port to check.")
    port_group.add_argument(
        "--start", type=int, help="Start port for a range scan (use with --end)."
    )

    parser.add_argument(
        "--end", type=int, help="End port for a range scan (required with --start)."
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"Socket timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=DEFAULT_MAX_THREADS,
        help=f"Maximum worker threads for range scans (default: {DEFAULT_MAX_THREADS}).",
    )
    parser.add_argument("--csv", action="store_true", help="Save results to a CSV file in results/.")
    parser.add_argument("--txt", action="store_true", help="Save results to a text report in results/.")
    parser.add_argument(
        "--version", action="version", version=f"{APP_NAME} v{APP_VERSION}"
    )

    return parser


def print_banner() -> None:
    """Print the application banner using Rich."""
    console.print(
        Panel.fit(
            f"[bold cyan]{APP_NAME}[/bold cyan] [dim]v{APP_VERSION}[/dim]\n"
            "[dim]TCP Port Connectivity Scanner[/dim]",
            border_style="cyan",
        )
    )


def build_results_table(results: list[PortResult]) -> Table:
    """
    Build a Rich table summarizing port scan results.

    Args:
        results: List of PortResult objects to display.

    Returns:
        A populated rich.table.Table instance.
    """
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Port", justify="right")
    table.add_column("Service")
    table.add_column("Status", justify="center")
    table.add_column("Response Time", justify="right")

    for r in results:
        if r.is_open:
            status_text = "[bold green]Open[/bold green]"
        else:
            status_text = "[bold red]Closed[/bold red]"
        table.add_row(
            str(r.port),
            r.service,
            status_text,
            f"{r.response_time_ms:.2f} ms",
        )
    return table


def run_single_port(scanner: PortScanner, port: int) -> list[PortResult]:
    """
    Run a single-port check with a Rich spinner while connecting.

    Args:
        scanner: A configured PortScanner instance.
        port: The port number to check.

    Returns:
        A one-element list containing the PortResult.
    """
    with console.status(f"[cyan]Checking port {port}...", spinner="dots"):
        result = scanner.check_port(port)
    return [result]


def run_range_scan(scanner: PortScanner, start: int, end: int) -> list[PortResult]:
    """
    Run a multi-threaded port range scan with a live Rich progress bar.

    Args:
        scanner: A configured PortScanner instance.
        start: First port in the range (inclusive).
        end: Last port in the range (inclusive).

    Returns:
        A list of PortResult objects sorted by port number.
    """
    total = end - start + 1
    results: list[PortResult] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task(f"Scanning ports {start}-{end}", total=total)

        def on_progress(completed: int, total_count: int) -> None:
            progress.update(task_id, completed=completed)

        results = scanner.scan_range(start, end, progress_callback=on_progress)

    return results


def main(argv: list[str] | None = None) -> int:
    """
    Main CLI entry point.

    Args:
        argv: Optional list of command-line arguments (used for testing).
            Defaults to sys.argv when None.

    Returns:
        Process exit code (0 on success, 1 on validation/runtime error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.start is not None and args.end is None:
        parser.error("--end is required when using --start.")

    print_banner()

    # --- Validate inputs -------------------------------------------------
    try:
        resolved = validate_host(args.host)
        timeout = validate_timeout(args.timeout)

        if args.port is not None:
            ports_to_scan = [validate_port(args.port)]
            is_range = False
        else:
            start, end = validate_port_range(args.start, args.end)
            ports_to_scan = None  # handled by range path
            is_range = True
    except ValidationError as exc:
        console.print(f"[bold red]Input Error:[/bold red] {exc}")
        logger.error("Validation failed: %s", exc)
        return 1

    console.print(f"[bold]Target Host[/bold]  : {resolved.original}")
    console.print(f"[bold]IP Address[/bold]   : {resolved.ip_address}")
    console.print(f"[bold]Timeout[/bold]      : {timeout}s\n")

    logger.info(
        "Starting scan | host=%s ip=%s mode=%s",
        resolved.original,
        resolved.ip_address,
        "range" if is_range else "single",
    )

    scanner = PortScanner(resolved.ip_address, timeout=timeout, max_threads=args.threads)

    # --- Run scan ----------------------------------------------------------
    start_time = time.perf_counter()
    try:
        if is_range:
            results = run_range_scan(scanner, start, end)
        else:
            results = run_single_port(scanner, ports_to_scan[0])
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Scan interrupted by user. Exiting gracefully...[/bold yellow]")
        logger.warning("Scan interrupted by user (KeyboardInterrupt).")
        return 130

    duration = time.perf_counter() - start_time

    # --- Display results -----------------------------------------------
    console.print()
    table = build_results_table(results)
    console.print(table)

    open_count = sum(1 for r in results if r.is_open)
    closed_count = len(results) - open_count

    console.print(f"\n[bold]Scan Time[/bold] : {format_duration(duration)}")
    console.print("\n[bold underline]Summary[/bold underline]")
    console.print(f"Total Ports  : {len(results)}")
    console.print(f"[green]Open Ports   : {open_count}[/green]")
    console.print(f"[red]Closed Ports : {closed_count}[/red]")

    logger.info(
        "Scan complete | total=%d open=%d closed=%d duration=%.2fs",
        len(results),
        open_count,
        closed_count,
        duration,
    )

    # --- Save results (optional) ---------------------------------------
    if args.txt:
        txt_path = save_results_txt(results, resolved.original, resolved.ip_address, duration)
        console.print(f"\n[dim]Results saved to:[/dim] {txt_path}")
        logger.info("Text report saved to %s", txt_path)

    if args.csv:
        csv_path = save_results_csv(results, resolved.original, resolved.ip_address)
        console.print(f"[dim]Results saved to:[/dim] {csv_path}")
        logger.info("CSV report saved to %s", csv_path)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Interrupted. Exiting.{Style.RESET_ALL}")
        sys.exit(130)
