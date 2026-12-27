# Contributing

Use the README setup and run the full unittest suite. Keep collection, interpretation and presentation separate. Include synthetic tests for missing permissions, new rules and export changes. Check both themes at small window sizes.

Never submit private reports, screenshots of real devices, dumps, identifiers, credentials or personal paths. Explain data sources, limits and the evidence behind any new rule. Preserve the read-only design.

## Verification

Use Python 3.14 x64 with the pinned runtime wheels and run the following from the project root.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The GitHub Actions job uses a Windows Server runner with read-only repository access. Keep real device queries and any report artifacts out of CI. Check cancellation, restart and window close on physical Windows separately. Verify the exact packaged artifact after any collector or Qt change.

Check F11 and Escape from maximized and restored windows. Test navigation in both themes. Only stage reviewed synthetic screenshots. Regenerate the ICO with make_icon.py after editing the SVG. Never stage distributions.
