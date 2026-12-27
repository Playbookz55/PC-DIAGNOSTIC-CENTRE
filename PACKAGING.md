# Windows packaging notes

Development builds only. No installer, signing, tag or release is produced. The current one-folder configuration was smoke-tested on Windows 10 x64 build 19045 with Python 3.14.8. A clean machine and Windows 11 still need validation.

## Build and verify

Use the README virtual environment and Python 3.14.8 x64. Select a fresh unsynchronized directory. Stop on error.

```powershell
$py = '.\.venv\Scripts\python.exe'
$out = Join-Path $env:LOCALAPPDATA 'PDC-local-rebuild'
New-Item -ItemType Directory "$out\legal"
$env:PYINSTALLER_CONFIG_DIR = "$out\cache"
& $py -m pip install --only-binary=:all: -r requirements-build.in
& $py -m pip check
& $py make_icon.py
& $py -m unittest discover -s tests
& $py -m PyInstaller --distpath "$out\portable" --workpath "$out\work" pdc.spec
```

Save [LGPL-3.0-only.txt](https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/LGPL-3.0-only.txt), [GPL-3.0-only.txt](https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/GPL-3.0-only.txt) and [OpenSSL.txt](https://raw.githubusercontent.com/openssl/openssl/openssl-3.5.9/LICENSE.txt) under the new legal directory with those filenames. Verify the texts against shipped versions.

```powershell
& $py assemble.py $out
Get-Content "$out\SHA256SUMS"
$zip = "$out\PDC-0.3.0-beta.1-win64.zip"
Get-FileHash $zip -Algorithm SHA256
Expand-Archive $zip "$out\extracted"
& "$out\extracted\PDC\PDC.exe" --smoke-check | Out-Null
$LASTEXITCODE
```

MANIFEST.sha256 covers payload files except itself. SHA256SUMS covers the manifest, executable and ZIP. Verify hashes before use. Builds may differ across environments. See [open compliance items](THIRD_PARTY_NOTICES.md).

Keep the whole `portable/PDC` directory together. Run `PDC.exe` without arguments for normal use. The smoke check opens the desktop, requires CPU and device rows, a successful System event query and a live sample, constructs each page and closes. Zero means those checks passed. Missing optional sensors are accepted. The check neither exports a report nor simulates hardware.

PyInstaller's built-in hooks collected PySide6, Shiboken and psutil without extra hidden imports. The spec includes the fixed Windows query script as data. Compare its hash with the checkout after building. Use a trusted folder and protect all DLLs, plugins and the script from untrusted changes. Never distribute just the executable.

## Before distributing

The MIT license covers PDC code only. The local development bundle is not cleared for public redistribution.

- Inventory the exact shipped files, including Python, Qt Core, Gui, Widgets, Network and SVG, PySide6, Shiboken, psutil, graphics and platform plugins, software OpenGL, runtime libraries and bundled third-party code. Audit licenses for the exact versions, remove unnecessary plugins and resolve any GPL-only or commercial requirements.
- Include required copyright and license texts and notices. If using LGPL terms, arrange compliant access to corresponding library source including changes, preserve replacement and relinking rights, allow debugging of modifications and provide needed installation information. Keeping DLLs separate helps with replacement but does not complete compliance.
- Verify the source offer, third-party notices, toolchain provenance, signatures and clean-machine behavior before release. The PyInstaller bootloader exception does not override dependency terms.

Review [Qt licensing obligations](https://www.qt.io/development/open-source-lgpl-obligations), [Qt for Python license inventory](https://doc.qt.io/qtforpython-6/licenses.html), [PyInstaller licensing](https://pyinstaller.org/en/stable/license.html) and [build options](https://pyinstaller.org/en/stable/usage.html).
