"""Build-environment runtime probes and matching upstream notice selection."""
import sqlite3
import ssl
import zlib
import pyexpat
from pathlib import Path

REQUIRED_NOTICES = {
    'microsoft-runtime': 'Microsoft-Visual-Cpp-V14-Runtime-2025-10-01.txt',
    # Separate zlib1.dll observed in RC4; its actual version is audited from the ZIP.
    'zlib-dll': 'zlib-1.3.2-LICENSE.txt',
    'libtommath': 'LibTomMath-Tcl-9.0.4-LICENSE.txt',
    'zlib-ng': 'zlib-ng-2.2.4-LICENSE.md',
    'Tcl': 'Tcl-9.0.4-LICENSE.txt',
    'Tk': 'Tk-9.0.4-LICENSE.txt',
    'OpenSSL': 'OpenSSL-3.5.9-LICENSE.txt',
    'Expat': 'Expat-2.9.0-LICENSE.txt',
}
# CPython 3.14.10 statically links zlib-ng in zlib compatibility mode.
EXPECTED = {'zlib': '1.3.1.zlib-ng', 'zlib-ng': '2.2.4', 'Tcl': '9.0.4', 'Tk': '9.0.4',
            'OpenSSL': '3.5.9', 'Expat': '2.9.0'}


def compression_versions():
    return {'zlib': zlib.ZLIB_RUNTIME_VERSION,
            'zlib-ng': getattr(zlib, 'ZLIBNG_VERSION', None)}


def runtime_versions():
    import tkinter
    root = tkinter.Tk()
    try:
        root.withdraw()
        tcl = root.tk.call('info', 'patchlevel')
        tk = root.tk.call('package', 'present', 'Tk')
    finally:
        root.destroy()
    return {**compression_versions(), 'Tcl': str(tcl), 'Tk': str(tk),
            'OpenSSL': ssl.OPENSSL_VERSION.split()[1],
            'Expat': pyexpat.EXPAT_VERSION.removeprefix('expat_'),
            'SQLite': sqlite3.sqlite_version}


def upstream_notices(base, versions):
    base = Path(base)
    notices = []
    for component, expected in EXPECTED.items():
        actual = versions.get(component)
        if actual != expected:
            raise ValueError(f'Runtime version differs from reviewed notice: {component} (expected {expected}, found {actual})')
    for name in REQUIRED_NOTICES.values():
        path = base / 'notices' / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError('Missing or empty upstream notice: ' + name)
        notices.append((path, name))
    return notices
