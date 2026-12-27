# Architecture

The Qt window owns two workers. No daemon, database or persistent user configuration is needed.

## Data flow

1. **pdc/collect.py** samples psutil CPU, memory and byte deltas. The Performance page requests resident process memory about every ten seconds. Monitoring pauses when minimized. Changing intervals clears the bounded 31-point history.
2. **pdc/windows.ps1** runs once per scan through the system Windows PowerShell executable. Fixed CIM and System log queries return compact JSON lines over a pipe. A reader thread drains bounded lines while the worker checks cancellation and a 75-second deadline. The UI receives progress through Qt signals. Session caching skips successful CPU, baseboard and memory queries on repeat scans.
3. **pdc/evidence.py** interprets codes and groups different reboot record types within 120 seconds of the newest member. It separates repeated IDs and conflicting stop codes. Missing times stay separate. **pdc/analysis.py** applies severity and confidence rules and produces a summary from fixed wording, validated numbers and a local scan timestamp.
4. **pdc/app.py** handles navigation, snapshots, monitoring preferences and shutdown. **pdc/widgets.py** draws graphs and supplies sortable, searchable tables. Report text and escaped HTML are previewed before an explicit atomic save.

## Interpretation

Check the provider and ID together. A nonzero Kernel-Power 41 bug-check value or a WER SystemErrorReporting 1001 record is stop-error evidence. An unclean shutdown by itself has several possible causes. Grouping uses local log timestamps, which are imperfect around delayed logging and clock changes. Device associations use case-insensitive exact instance IDs. A matched event does not establish causation.

Storage reports Windows physical disk status, active SMART failure-prediction flags and the temperature from the associated Windows storage reliability counter independently. Missing, zero and out-of-range temperature responses are suppressed. Generic thermal-zone estimates are excluded.

## Provider references

[Event 41](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/event-id-41-restart) · [Bug checks](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/bug-check-code-reference2) · [Device Manager codes](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/device-manager-problem-codes) · [Storage reliability](https://learn.microsoft.com/en-us/windows-hardware/drivers/storage/msft-storagereliabilitycounter) · [Physical disk association](https://learn.microsoft.com/en-us/windows-hardware/drivers/storage/msft-physicaldisktostoragereliabilitycounter)

Window.launch uses native maximization. Window-scoped shortcuts and the sidebar toggle switch fullscreen, preserving the previous maximized flag and normal geometry. make_icon.py renders nine ICO sizes from the original SVG. assemble.py verifies resources and archive integrity.
