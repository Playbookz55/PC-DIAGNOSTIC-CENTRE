# Security and privacy

Run a trusted checkout or intact local build as a standard user. PDC performs read-only diagnostics without automatic repairs, privilege changes, telemetry, crash uploads or a network updater. It never needs a password or token.

- PowerShell uses an absolute system path, fixed arguments, no profile, no user-supplied commands and a restricted module search path. The packaged script is executable code. Keep the whole app directory protected. Only PDC's own helper is stopped on cancellation, oversized output or timeout.
- Provider failures and access restrictions reduce coverage. PDC limits returned records, line size and displayed strings. Startup executable names are never launched. Company metadata is best effort from selected local fixed-drive paths and is not a signature check.
- Paths and device information can appear on screen and in memory. Reports omit raw names, event payloads, paths, network identifiers and serials. They still reveal scan time, numeric readings, counts and diagnostic conclusions. Review the displayed text or HTML source before saving.
- Saves require a selected text or HTML destination. Direct UNC paths and symbolic link targets are rejected. Choose a private unsynced local directory. Windows auditing, mapped drives, directory junctions and cloud folder synchronization are outside PDC's control.
- Logs, reports, dumps, screenshots, environments and builds belong outside version control. Use synthetic fixtures for bug reports.

Report vulnerabilities privately through GitHub private vulnerability reporting if enabled. Otherwise ask the owner for a private contact channel without publishing sensitive details.

The unsigned local beta requires a trusted folder. Treat adjacent DLLs, Qt plugins and scripts as executable code. Check hashes against a trusted digest. Leave Windows protections enabled. Build and extract outside synchronized directories.
