# Third-party notices and distribution review (RC5)

Original Galactic Intelligence software is GPL-3.0-only; third-party components retain their own terms. Independent, unofficial; X4 Foundations and related marks belong to their respective holders. No game archives, full extracted catalogues, campaign data or third-party map assets are intended to be shipped.

RC4 Windows ZIP audit: archive and 37 manifest members verified against supplied checksum; owner confirmed startup and history restoration. The following upstream notices are copied verbatim into RC5 from versioned upstream sources; build-environment probes must match their versions. The installed CPython LICENSE.txt is also required and copied. This is not final legal clearance or a complete SBOM.

| Component | RC4 evidence / RC5 policy | Upstream notice |
| --- | --- | --- |
| CPython 3.14.10 | Installed Python licence required; includes several bundled notices | https://docs.python.org/3/license.html |
| Tcl 9.0.4 | Version string in DLL; probe Tcl interpreter | https://github.com/tcltk/tcl/blob/core-9-0-4/license.terms |
| Tk 9.0.4 | Version string in DLL; probe Tk runtime | https://github.com/tcltk/tk/blob/core-9-0-4/license.terms |
| zlib 1.3.2 | Separate zlib1.dll version string in RC4; retain notice, verify actual RC5 DLL separately | https://github.com/madler/zlib/blob/v1.3.2/LICENSE |
| zlib-ng 2.2.4 | CPython 3.14.10 Windows source pins this version; probe ZLIBNG_VERSION and zlib API compatibility string 1.3.1.zlib-ng | https://github.com/zlib-ng/zlib-ng/blob/2.2.4/LICENSE.md |
| OpenSSL 3.5.9 | DLL version string; probe ssl runtime | https://github.com/openssl/openssl/blob/openssl-3.5.9/LICENSE.txt |
| Expat 2.9.0 | Extension version string; probe pyexpat | https://github.com/libexpat/libexpat/blob/R_2_9_0/expat/COPYING |
| SQLite | Probe sqlite3 runtime; core public domain | https://sqlite.org/copyright.html |
| PyInstaller 6.22.3 | Bootloader exception permits chosen application licence, subject to dependencies | https://pyinstaller.org/en/stable/license.html |
| bzip2, libffi, Zstandard | CPython licence contains notices; verify exact bundled versions and coverage | CPython installed licence |
| LibTomMath | DLL present, version not established; review CPython/Tcl build provenance and matching upstream notice | https://github.com/libtom/libtommath |
| Microsoft VCRUNTIME140 / VCRUNTIME140_1 | CPython licence contains additional Windows binary conditions; confirm redistribution rights, applicable end-user terms and GPL system-library treatment before release | https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files |

RC5 initial Windows build compiled but stopped at the zlib check. Owner runtime output confirmed zlib API 1.3.1.zlib-ng; the CPython v3.14.10 PCbuild/get_externals.bat and pythoncore.vcxproj establish the expected native version 2.2.4 and static linkage. The corrected check requires both values; the native value has not yet been observed on the owner PC. The separate DLL remains subject to binary review.

Other embedded libraries, OpenSSL attributions, Tcl/Tk bundled extensions, liblzma and actual binary provenance still require review. Runtime probes describe the build environment, not independent identification of every packaged DLL; compare the actual RC5 binary inventory. Do not apply extra restrictions to GPL-covered project code. If Microsoft terms cannot be confirmed, consider an independently installed official redistributable prerequisite and test on clean Windows. No legal clearance claimed.

See REFERENCE_SOURCES.md in the source repository. Veanturverse is an external browser link only. No copied map assets or documented API permission assumed. Review game-derived seed labels and branding rights before publication.

Publish only with owner approval, complete corresponding source and matching build scripts available alongside binaries at no additional charge, and exact source commit/tag and checksum identified. No guarantee of reproducibility, security or absence of vulnerabilities.
