# Windows packaging notes

Development builds only. No installer, signing, tag or release is produced. The current one-folder configuration was smoke-tested on Windows 10 x64 build 19045 with Python 3.14.8. A clean machine and Windows 11 still need validation.

## Build and verify

Start in a trusted checkout with a project virtual environment. Use an empty output directory. From PowerShell run

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.in
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m PyInstaller pdc.spec
$check = Start-Process .\dist\PDC\PDC.exe -ArgumentList '--smoke-check' -Wait -PassThru
$check.ExitCode
```

Keep the whole `dist/PDC` directory together. Run `PDC.exe` without arguments for normal use. The smoke check opens the desktop, requires CPU and device rows, a successful System event query and a live sample, constructs each page and closes. Zero means those checks passed. Missing optional sensors are accepted. The check neither exports a report nor simulates hardware.

PyInstaller's built-in hooks collected PySide6, Shiboken and psutil without extra hidden imports. The spec includes the fixed Windows query script as data. Compare its hash with the checkout after building. Use a trusted folder and protect all DLLs, plugins and the script from untrusted changes. Never distribute just the executable.

## Before distributing

The MIT license covers PDC code only. The local development bundle is not cleared for public redistribution.

- Inventory the exact shipped files, including Python, Qt Core, Gui, Widgets, Network and SVG, PySide6, Shiboken, psutil, graphics and platform plugins, software OpenGL, runtime libraries and bundled third-party code. Audit licenses for the exact versions, remove unnecessary plugins and resolve any GPL-only or commercial requirements.
- Include required copyright and license texts and notices. If using LGPL terms, arrange compliant access to corresponding library source including changes, preserve replacement and relinking rights, allow debugging of modifications and provide needed installation information. Keeping DLLs separate helps with replacement but does not complete compliance.
- Verify the source offer, third-party notices, toolchain provenance, signatures and clean-machine behavior before release. The PyInstaller bootloader exception does not override dependency terms.

Review [Qt licensing obligations](https://www.qt.io/development/open-source-lgpl-obligations), [Qt for Python license inventory](https://doc.qt.io/qtforpython-6/licenses.html), [PyInstaller licensing](https://pyinstaller.org/en/stable/license.html) and [build options](https://pyinstaller.org/en/stable/usage.html).
