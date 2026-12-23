"""Build-environment runtime probes and matching upstream notice selection."""
import sqlite3
import ssl
import zlib
import pyexpat
from pathlib import Path

REQUIRED_NOTICES = {
    'zlib': 'zlib-1.3.2-LICENSE.txt',
    'Tcl': 'Tcl-9.0.4-LICENSE.txt',
    'Tk': 'Tk-9.0.4-LICENSE.txt',
    'OpenSSL': 'OpenSSL-3.5.9-LICENSE.txt',
    'Expat': 'Expat-2.9.0-LICENSE.txt',
}
EXPECTED = {'zlib': '1.3.2', 'Tcl': '9.0.4', 'Tk': '9.0.4',
            'OpenSSL': '3.5.9', 'Expat': '2.9.0'}


def runtime_versions():
    import tkinter
    root = tkinter.Tk()
    try:
        root.withdraw()
        tcl = root.tk.call('info', 'patchlevel')
        tk = root.tk.call('package', 'present', 'Tk')
    finally:
        root.destroy()
    return {'zlib': zlib.ZLIB_RUNTIME_VERSION, 'Tcl': str(tcl), 'Tk': str(tk),
            'OpenSSL': ssl.OPENSSL_VERSION.split()[1],
            'Expat': pyexpat.EXPAT_VERSION.removeprefix('expat_'),
            'SQLite': sqlite3.sqlite_version}


def upstream_notices(base, versions):
    base = Path(base)
    notices = []
    for component, name in REQUIRED_NOTICES.items():
        if versions.get(component) != EXPECTED[component]:
            raise ValueError('Runtime version differs from reviewed notice: ' + component)
        path = base / 'notices' / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError('Missing or empty upstream notice: ' + name)
        notices.append((path, name))
    return notices
