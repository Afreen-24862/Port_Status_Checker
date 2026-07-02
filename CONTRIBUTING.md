# Contributing to Port Status Checker

Thanks for your interest in contributing! This document outlines the
process for reporting issues, proposing changes, and submitting pull
requests.

## Getting Started

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/Port_Status_Checker.git
   cd Port_Status_Checker
   ```
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Guidelines

- **Follow PEP 8** for code style. Consider running `black` or `flake8`
  before committing.
- **Use type hints** on all new functions and methods.
- **Write docstrings** (Google style, as used throughout the project)
  for every public function, class, and module.
- **Keep functions small and modular** — one clear responsibility per
  function.
- **Avoid duplicated logic**; factor shared behavior into `utils.py` or
  an appropriate module.

## Testing

All new features and bug fixes should include corresponding tests in
`tests/test_scanner.py` (or a new test file, if appropriate).

Run the full test suite before opening a pull request:

```bash
pytest -v
```

Please ensure all tests pass and, where practical, add tests that
cover:
- Happy-path behavior
- Edge cases (invalid input, boundary values)
- Error handling (timeouts, unreachable hosts, etc.)

## Commit Messages

Use clear, descriptive commit messages in the imperative mood, e.g.:

```
Add CSV export support for range scans
Fix off-by-one error in port range validation
Improve error message for unresolvable hosts
```

## Submitting a Pull Request

1. Ensure your branch is up to date with `main`.
2. Make sure `pytest` passes locally.
3. Push your branch and open a pull request against `main`.
4. Describe **what** changed and **why** in the PR description.
5. Link any related issues.

## Reporting Issues

When filing a bug report, please include:
- Your OS and Python version
- The exact command you ran
- Expected vs. actual behavior
- Any relevant error messages or logs (from the `logs/` directory)

## Feature Requests

Feature requests are welcome! Please open an issue describing the use
case before submitting a large pull request, so we can discuss the
approach together.

## Code of Conduct

Be respectful and constructive. This project welcomes contributors of
all experience levels.
