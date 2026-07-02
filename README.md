# 🔌 Port Status Checker

A professional, multi-threaded TCP port scanner built in Python. Port
Status Checker lets you quickly verify whether a port (or range of
ports) on a host is open or closed, resolves service names for common
ports, and produces clean, exportable scan reports — all from a
polished command-line interface.

> Built as a networking / cybersecurity portfolio project to
> demonstrate socket programming, concurrency, CLI design, testing,
> and clean software architecture in Python.

---

## Overview

Port Status Checker helps you understand how network communication
works by testing raw TCP connectivity to one or more ports on a given
host or IP address. It ships with **two interfaces that share the same
scanning engine**: a Rich-powered terminal CLI, and a local **browser
UI** (opens in Chrome or any browser) styled like a physical patch
panel, where each port lights up as it's checked.

It's useful for:

- Verifying a web server, database, or service is listening
- Quick network/firewall troubleshooting
- Learning how TCP connect scans work
- Building a foundation for more advanced network tooling

The project is organized as a small, testable Python package rather
than a single script — each concern (validation, scanning, logging,
output, CLI) lives in its own module.

---

## Features

### Core Features
- ✅ Check whether a single TCP port is open or closed
- ✅ Accept a hostname (e.g. `google.com`) or a raw IP address
- ✅ Full input validation (host, port, port range, timeout)
- ✅ Millisecond-precision response time per port
- ✅ Automatic service name lookup (HTTP, HTTPS, SSH, FTP, SMTP, DNS, etc.)
- ✅ Graceful exception handling for every failure mode
- ✅ Clear, actionable error messages

### Advanced Features
- 🚀 Scan a full range of ports (`--start` / `--end`)
- 🚀 Multi-threaded scanning for fast range scans
- 🚀 Live progress bar while scanning
- 🚀 Colored terminal output via Rich / Colorama
- 🚀 Scan summary with open/closed port counts
- 🚀 Export results to a `.txt` report
- 🚀 Export results to a `.csv` file
- 🚀 Persistent scan history in `logs/`, with timestamps
- 🚀 Configurable socket timeout
- 🚀 DNS resolution with invalid-host detection
- 🚀 Graceful `Ctrl+C` (keyboard interrupt) handling
- 🚀 Cross-platform: Windows, macOS, and Linux

---

## Two Ways to Run It

| Interface | Command | Where it runs |
|---|---|---|
| **Web UI** (browser, e.g. Chrome) | `python web_app.py` | Opens `http://127.0.0.1:5000` automatically |
| **CLI** (terminal) | `python main.py --host ... --port ...` | Any terminal, incl. VS Code's integrated terminal |

Both use the exact same `scanner.py` / `validator.py` engine underneath.

## Requirements

- Python **3.12+**
- pip

Python packages (see [`requirements.txt`](requirements.txt)):

| Package    | Purpose                              |
|------------|---------------------------------------|
| `rich`     | Tables, progress bars, styled output |
| `colorama` | Cross-platform ANSI color support    |
| `pytest`   | Test suite                           |
| `flask`    | Local web server for the browser UI  |

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/Port_Status_Checker.git
cd Port_Status_Checker

# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Project Structure

```
Port_Status_Checker/
│
├── main.py              # CLI entry point (argparse + Rich UI)
├── web_app.py             # Flask entry point (browser UI)
├── scanner.py               # Core scanning engine (PortScanner, PortResult)
├── utils.py                   # Result export (TXT/CSV) and formatting helpers
├── validator.py                 # Input validation (host, port, range, timeout)
├── logger.py                      # Logging configuration
├── config.py                        # Constants, defaults, known-service mapping
│
├── templates/
│   └── index.html                     # Web UI page
├── static/
│   ├── css/style.css                    # Patch-panel themed styling
│   └── js/app.js                          # Front-end scan logic
│
├── results/                                 # Saved scan reports (.txt / .csv)
├── logs/                                      # Timestamped scan logs
├── tests/
│   └── test_scanner.py                          # Pytest test suite
│
├── screenshots/                                   # Screenshots for documentation
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
└── CONTRIBUTING.md
```

---

## Usage — Web UI (Chrome / any browser)

Start the local server:

```bash
python web_app.py
```

This prints a local URL and automatically opens it in your default
browser (Chrome, Edge, Firefox, Safari, etc.):

```
Starting Port Status Checker v1.0.0 web UI...
Open http://127.0.0.1:5000 in your browser if it doesn't open automatically.
```

If it doesn't open automatically, just open that URL manually in Chrome.

From the page you can:
- Enter a host/IP and pick **Single Port** or **Port Range** mode
- Set a custom timeout and thread count
- Click **Run Scan** — each port renders as a jack on the patch panel
  and lights up green (open) or red (closed) as results come in
- Optionally save a `.txt` and/or `.csv` report and download it
  straight from the page

Stop the server anytime with `Ctrl+C` in the terminal it's running in.

> **Note:** the web UI caps range scans at 5,000 ports per request
> (`MAX_WEB_RANGE_SIZE` in `web_app.py`) since it blocks on a single
> HTTP request while scanning. For very large port ranges, use the
> CLI below instead, which has no such cap.

## Usage — CLI (terminal)

### Check a single port

```bash
python main.py --host google.com --port 80
```

### Scan a range of ports

```bash
python main.py --host 192.168.1.10 --start 20 --end 100
```

### Set a custom timeout

```bash
python main.py --host example.com --port 443 --timeout 2.5
```

### Save results to a report

```bash
python main.py --host example.com --start 1 --end 1024 --csv --txt
```

### Full help menu

```bash
python main.py --help
```

```
usage: main.py [-h] --host HOST (--port PORT | --start START) [--end END]
                [--timeout TIMEOUT] [--threads THREADS] [--csv] [--txt]
                [--version]

Port Status Checker v1.0.0 - Check whether TCP ports on a host are open or closed.

options:
  -h, --help          show this help message and exit
  --host HOST         Target hostname or IP address to scan.
  --port PORT         A single TCP port to check.
  --start START       Start port for a range scan (use with --end).
  --end END           End port for a range scan (required with --start).
  --timeout TIMEOUT   Socket timeout in seconds (default: 1.0).
  --threads THREADS   Maximum worker threads for range scans (default: 100).
  --csv               Save results to a CSV file in results/.
  --txt               Save results to a text report in results/.
  --version           show program's version number and exit
```

---

## Sample Output

```
==================================================
PORT STATUS CHECKER
==================================================
Target Host  : google.com
IP Address   : 142.250.64.14

Port    Service    Status    Response Time
22      SSH        Closed    812.44 ms
80      HTTP       Open      41.12 ms
443     HTTPS      Open      38.76 ms

Scan Time : 1.83 seconds

Summary
Total Ports  : 3
Open Ports   : 2
Closed Ports : 1

Results saved to: results/scan_2026-07-01_103500.csv
```

---

## Running in VS Code

1. Open the project folder in VS Code.
2. Select the Python 3.12+ interpreter (Command Palette → *Python: Select Interpreter*).
3. Open a terminal (`` Ctrl+` ``) and run:
   ```bash
   pip install -r requirements.txt
   python web_app.py
   ```
4. Your OS will open the URL in Chrome (or your default browser)
   automatically. If a prompt appears, choose **Open in Browser**
   rather than VS Code's built-in Simple Browser for the full
   experience.

Prefer the terminal instead? Run:
```bash
python main.py --host google.com --port 443
```

---

## Screenshots

_Add screenshots of the app in action here — see the `screenshots/` folder._

| Web UI — Patch Panel | CLI — Single Port | CLI — Range Scan |
|---|---|---|
| `screenshots/web_ui.png` | `screenshots/single_port.png` | `screenshots/range_scan.png` |

---

## Testing

The project uses `pytest` with mocked sockets, so the suite runs fast
and doesn't depend on real network conditions.

```bash
pytest -v
```

Test coverage includes:
- ✅ Valid host resolution
- ✅ Invalid / unresolvable host handling
- ✅ Open port detection
- ✅ Closed port detection
- ✅ Invalid port / port range validation
- ✅ Timeout handling
- ✅ Generic OS-level socket error handling
- ✅ Service name resolution
- ✅ Multi-threaded range scan correctness and progress callbacks

---

## Technologies Used

- **Python 3.12+**
- `socket` — low-level TCP connectivity checks
- `concurrent.futures.ThreadPoolExecutor` — multi-threaded scanning
- `argparse` — command-line interface
- `rich` — tables, progress bars, styled console output
- `colorama` — cross-platform terminal colors
- `logging` — persistent, timestamped scan logs
- `pytest` — automated testing
- `csv` — structured result export
- **Flask** — local web server backing the browser UI
- HTML5 / CSS3 / vanilla JavaScript — the patch-panel-themed front end

---

## Future Enhancements

- [ ] UDP port scanning support
- [ ] Banner grabbing for deeper service fingerprinting
- [ ] JSON export format
- [ ] Async I/O scanning engine (`asyncio`) as an alternative to threads
- [ ] Web-based dashboard (Flask/FastAPI) for scan history
- [ ] Scheduled/recurring scans with change alerts
- [ ] IPv6 support
- [ ] Dockerfile for containerized usage

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Author

**Port Status Checker** was built as a hands-on cybersecurity /
networking portfolio project demonstrating Python fundamentals,
socket programming, concurrency, clean architecture, and testing
practices suitable for software development and cybersecurity
internship applications.

Feel free to fork, extend, and use this project as a learning
reference or a base for your own network tooling.
