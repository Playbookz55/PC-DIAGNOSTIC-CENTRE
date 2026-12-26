# PC Diagnostic Centre

A read-only Windows desktop diagnostic tool. See live activity, inspect hardware and drivers, review system events and save a privacy-filtered summary. No cloud service or administrator prompt is required.

## Run from source

Target systems are x64 Windows 10 (22H2) and Windows 11. Use 64-bit Python 3.14 with pip. From the repository folder in PowerShell, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\Launch.cmd
```

After setup, double-click **Launch.cmd**. For visible startup errors run `.\.venv\Scripts\python.exe -E -s -m pdc`.

## Using the app

- The first scan starts automatically. Quick scan repeats it. Cancel stops the current query. Live samples continue between scans.
- Dashboard and Performance show up to a minute of activity. Disk and network show aggregate throughput in MiB/s. Process ranking uses resident memory. Monitoring and scanning consume resources too.
- Hardware, Drivers, Startup and Storage use Windows inventory providers. Device and driver lists are capped at 1,500 rows each and startup at 200. Startup coverage is limited to Win32_StartupCommand. File company metadata is best effort for local Windows and Program Files executables.
- Crashes shows selected Windows System events from up to 300 candidate records in 30 days. An incident can create several records. Compare the timestamps with Event Viewer. Smart Diagnosis separates observed issues from possible explanations.
- Reports exports the displayed summary as UTF-8 text. Review it before sharing. Screen views may include private paths. Avoid screenshots of device, process or startup lists.

Missing providers, restricted access or timeouts can give partial results. Windows disk health and SMART prediction are separate signals. Temperature data is unavailable. The app does not analyze dumps or repair problems.

## Development

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. See [architecture](ARCHITECTURE.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). Project code is MIT licensed. PySide6, Qt and other dependencies retain their own licenses.
