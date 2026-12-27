# PC Diagnostic Centre

Development version 0.2.0-dev. A read-only Windows desktop diagnostic tool. See live activity, inspect hardware and drivers, review system events and save a privacy-filtered summary. No cloud service or administrator prompt is required.

## Run from source

Tested locally on x64 Windows 10 22H2. Windows 11 remains unverified. Use 64-bit Python 3.14 with pip. From the repository folder in PowerShell, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\Launch.cmd
```

After setup, double-click **Launch.cmd**. For visible startup errors run `.\.venv\Scripts\python.exe -E -s -m pdc`.

## Using the app

- The first scan starts automatically. Quick scan repeats it. Cancel stops the current query. Progress counts returned sections, including unavailable ones. If the scan is partial, review missing sources before drawing conclusions.
- Dashboard and Performance show the last 31 readings. Disk and network show aggregate throughput in MiB/s. Process ranking uses resident memory. Process lists refresh only in Performance. Settings offers 2, 5 or 10 seconds between samples. Monitoring pauses when minimized. Preferences reset on exit.
- Hardware, Drivers, Startup and Storage use Windows inventory providers. Search larger tables, select a status filter in Drivers or click column headers to sort. Hover over clipped values for full text. Device and driver lists are capped at 1,500 rows each and startup at 200. Startup coverage is limited to Win32_StartupCommand. File company metadata is best effort for local Windows and Program Files executables.
- Open Crashes to review selected Windows System events from up to 300 candidate records in 30 days. Different ID types within two minutes can form one estimated incident. Codes appear in hexadecimal when available. Check the underlying records for timing conflicts. Compare the timestamps with Event Viewer. Smart Diagnosis separates observed issues from possible explanations.
- Use Reports to save the selected UTF-8 plain text or standalone HTML source exactly as previewed. Reopen Reports to refresh the snapshot. Review it before sharing. Screen views may include private paths. Avoid screenshots of device, process or startup lists.

Missing providers, restricted access or timeouts can give partial results. Windows disk health and SMART prediction are separate signals. Disk temperature requires an associated storage reliability counter. CPU and GPU temperature sensors are unavailable. Reopen PDC to refresh cached processor, board and memory module data. The app does not analyze dumps or repair problems.

## Local executable

For a development build and verification steps, see [packaging](PACKAGING.md). The one-folder executable requires its adjacent files. No signed release is available.

## Development

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. The [Windows workflow](.github/workflows/windows.yml) runs synthetic tests on Windows Server. It does not verify physical hardware or Windows 11. See [architecture](ARCHITECTURE.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). Project code is MIT licensed. PySide6, Qt and other dependencies retain their own licenses.
