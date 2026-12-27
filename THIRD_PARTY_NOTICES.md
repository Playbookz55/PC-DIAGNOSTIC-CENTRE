# Third-party notices and redistribution gate

**Local evaluation only · 0.3.0-beta.1 · public redistribution blocked**

The MIT license in LICENSE applies to the original PC Diagnostic Centre code and mark. Each dependency keeps its own terms. The portable directory includes a per-file SHA-256 manifest and license material under licenses. This inventory covers identified runtime families. It is not a completed legal clearance or an offer of corresponding source.

| Component | Copyright and terms | Source and coverage |
| --- | --- | --- |
| CPython 3.14.8, standard library, C extensions | Python Software Foundation and contributors, PSF license and incorporated notices | [CPython source](https://github.com/python/cpython/tree/v3.14.8), Python.txt |
| psutil 7.2.2 | Giampaolo Rodola and contributors, BSD-3-Clause | [Project](https://github.com/giampaolo/psutil/tree/release-7.2.2), psutil.txt |
| PySide6 Essentials and Shiboken6 6.12.1 | The Qt Company and contributors. Open-source LGPL-3.0-only option for the bindings | [Qt for Python source](https://code.qt.io/cgit/pyside/pyside-setup.git/), select v6.12.1 |
| Qt 6.12.1 Core, Gui, Widgets, Network, SVG and plugins | The Qt Company and contributors. Investigate LGPLv3 eligibility for each shipped component and incorporated third-party work | [Qt sources](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/), qtbase, qtsvg and qtimageformats. LGPL-3.0-only.txt and GPL-3.0-only.txt |
| PyInstaller 6.22.3 runtime and bootloader | PyInstaller Development Team and predecessors, GPLv2 or later with bootloader exception. The exception does not relicense dependencies | [Source](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3), PyInstaller.txt |
| OpenSSL 3.5.9 libssl and libcrypto | The OpenSSL Project Authors, Apache-2.0 | [Source](https://github.com/openssl/openssl/tree/openssl-3.5.9), OpenSSL.txt |
| libffi 8, compressed-data and Unicode support | Various authors. See Python.txt for included notices. Reconcile exact libffi, zlib, bzip2, liblzma, Zstandard and Unicode editions against the Windows build | [CPython external inputs](https://github.com/python/cpython-source-deps) |
| Microsoft runtime files | Microsoft Corporation. Visual C++ 14 runtime, UCRT and API sets are subject to Microsoft redistribution terms | [Microsoft redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) |

## Open obligations before distribution

The PySide6 and Shiboken wheels list open-source license options but their installed license directories did not supply a complete open-source attribution set. Reconcile every installed Qt platform, style, touch, networking, TLS and image plugin with [Qt notices](https://doc.qt.io/qt-6/licenses-used-in-qt.html). Include exact embedded library texts and copyrights for codecs, font and text libraries, compression, software OpenGL and any other included works. Confirm the provenance of opengl32sw.dll and Microsoft binaries. Remove unnecessary files through the build configuration and retest, or obtain redistribution rights. Review [Qt for Python attributions](https://doc.qt.io/qtforpython-6/licenses.html) and the [PyInstaller exception](https://pyinstaller.org/en/stable/license.html).

This build uses separate Qt and binding libraries. Recipients must retain applicable rights to inspect, modify, replace and relink LGPL libraries, including reverse engineering for debugging those modifications. In a copy of the extracted folder, replace the matching architecture and ABI libraries under _internal/PySide6 and _internal/shiboken6 or rebuild using compatible modified wheels and the provided spec. Preserve notices and any required installation information.

Upstream links identify possible source locations. They do not establish that the exact build sources are available. Before distribution, archive corresponding source, patches, build scripts and necessary installation information for the exact libraries. Verify provenance and make source available under an applicable compliant method, such as equivalent access alongside the binary. Document recipient access and retention. No such distribution channel has been prepared. See [Qt LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations).
