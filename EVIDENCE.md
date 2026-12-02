# Verification evidence

## Local test run

- Project: `StudyFlow-v1.0`
- Runtime: Python 3.13.5
- Command: `python -m pytest -q`
- Result: **9 passed** (6.20 seconds)

## Continuous integration

The repository includes `.github/workflows/tests.yml`, configured to install the pinned development dependencies and run `python -m pytest -q` on Python 3.11 for pushes and pull requests. Check the GitHub Actions tab for the latest hosted-run result.

## Scope

This confirms the automated test suite in the submitted source tree. It does not claim a production deployment or a live Windows 11 demo run. The app is a local demonstration bound to 127.0.0.1.
