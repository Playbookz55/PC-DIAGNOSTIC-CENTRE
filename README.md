<p align="center"><img src="pdc/mark.svg" width="88" alt="PC Diagnostic Centre logo"></p>

# PC Diagnostic Centre

[![Windows compatibility](https://github.com/Playbookz55/PC-DIAGNOSTIC-CENTRE/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/Playbookz55/PC-DIAGNOSTIC-CENTRE/actions/workflows/windows.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-087e73)](LICENSE)

**A read-only Windows desktop app for investigating slowdowns, restarts and device problems.** Inspect live activity, see what Windows recorded and save a privacy-filtered summary without changing system settings.

**0.3.0-beta.1 · Run from source** · [Quick setup](#run-from-source) · [Architecture](ARCHITECTURE.md) · [Limitations](LIMITATIONS.md)

![Dashboard showing synthetic usage graphs, low disk space and a device finding](docs/dashboard.png)

## What can I learn?

| Question | Where to look |
| --- | --- |
| Why does the PC feel slow? | **Dashboard and Performance** show CPU, memory, disk and network readings and the largest processes by resident memory. |
| Did Windows crash? | **Crashes** groups related log entries, decodes known stop codes and distinguishes bug checks from other unexpected shutdowns. |
| Which device needs attention? | **Hardware and Drivers** let you search components, filter device states and compare matching driver events. |
| Is the drive reporting a problem? | **Storage** separates capacity, Windows disk status, SMART prediction and temperature availability. |
| What starts when I sign in? | **Startup** shows registrations, executable paths and available company metadata. |
| What should I check next? | **Smart Diagnosis and Reports** explain evidence, confidence and manual next steps. Preview a text or self-contained HTML report before saving. |

![Dark theme with synthetic device status codes and search controls](docs/devices.png)

Both screenshots use synthetic examples.

## Run from source

Use Windows x64, Python 3.14 x64, Git and PowerShell. Run as a standard user.

```powershell
git clone https://github.com/Playbookz55/PC-DIAGNOSTIC-CENTRE.git
Set-Location PC-DIAGNOSTIC-CENTRE
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\Launch.cmd
```

After setup, double-click **Launch.cmd**. A scan starts automatically. **F11** toggles fullscreen and **Escape** restores the previous window mode. Settings offers 2, 5 and 10 second intervals. Monitoring pauses while minimized.

## Privacy and security

PDC reads local providers without telemetry, diagnostic uploads or automated repairs. No cloud account is required. Screens can show device names and paths. Reports use selected numerical readings and fixed explanations, omitting raw event payloads and personal identifiers. Review the preview and choose an unsynchronized destination. See [security and disclosure](SECURITY.md).

## How it works

| Layer | Implementation |
| --- | --- |
| Collection | [Python and psutil](pdc/collect.py) sample counters. A [fixed PowerShell script](pdc/windows.ps1) reads Windows CIM and System events with a bounded helper lifetime. |
| Interpretation | [Evidence matching](pdc/evidence.py) checks provider, time and stop codes. [Local rules](pdc/analysis.py) produce findings and filtered reports. |
| Interface | [PySide6](pdc/app.py) separates scan and monitoring workers from the UI. [Qt widgets](pdc/widgets.py) draw a bounded 31-sample history. |

## Verification and limits

Tested on a physical Windows 10 22H2 x64 computer. **Windows 11 and a clean host without Python remain unverified.** CI runs synthetic tests on Windows Server. A partial scan indicates incomplete coverage. Sensors depend on hardware and permissions. Event groups are estimates and cannot identify the exact cause of every crash. [Full limitations](LIMITATIONS.md)

Run the same regression suite locally after setup.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests cover incident grouping, device codes, malformed data, export privacy, scan cancellation, window restoration and icon resources. See the [workflow](.github/workflows/windows.yml) and [contribution guide](CONTRIBUTING.md). Please use synthetic data in issues and pull requests.

## Build and licensing

For a local Windows build, install the pinned build requirements, regenerate the icon and run PyInstaller using [PACKAGING.md](PACKAGING.md). Keep the entire one-folder build together. Public binary distribution is pending [third-party clearance](THIRD_PARTY_NOTICES.md).

Original code and artwork use the [MIT license](LICENSE). Dependencies retain their own terms. [Changelog](CHANGELOG.md) · [Release checklist](READINESS.md)
