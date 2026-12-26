# Architecture

- **pdc/collect.py** runs local psutil queries and launches a fixed Windows PowerShell command with no profile, shell expansion or user arguments. The helper has a 75-second budget. Cancellation disposes of the app's own helper. Other processes are read only.
- **pdc/windows.ps1** isolates CIM and Get-WinEvent queries by section. One compact JSON object per section returns through a pipe. Null indicates failure. A successful empty event search means no matching records in the search window. Results are decoded when the helper exits.
- **pdc/analysis.py** matches provider and event ID together, evaluates current device codes and disk signals, and checks sustained load over five samples. Confidence refers to the stated finding. A restart record alone cannot identify the cause. The report uses fixed text and numeric aggregates.
- **pdc/app.py** owns two Qt workers. One samples roughly every two seconds and requests process memory every fifth cycle. The other runs a single scan at a time. Qt signals deliver results to the window. Shutdown signals cancellation and waits asynchronously for workers.
- **pdc/widgets.py** draws a bounded 31-sample history and renders text and tables. Theme and inventory are session-only.

## Tradeoffs

The built-in providers favor compatibility over sensor breadth. Slow providers can delay inventory. Throughput does not estimate link or disk saturation. No background daemon, persistent database, remote model or automatic repair is used.
