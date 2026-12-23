"""Conservative input checks and non-sensitive, actionable import errors."""
import gzip
import json
from pathlib import Path
from xml.parsers.expat import ExpatError

MAX_JSON_BYTES = 128 * 1024**2
MAX_XML_BYTES = 4 * 1024**3


def check_input(path):
    p = Path(path)
    if p.suffix.lower() not in ('.xml', '.gz', '.json'):
        raise ValueError('Select an X4 XML save, compressed save (.gz), or GI snapshot JSON.')
    size = p.stat().st_size
    if not p.is_file() or not size:
        raise ValueError('The selected file is empty or is not a regular file.')
    limit = MAX_JSON_BYTES if p.suffix.lower() == '.json' else MAX_XML_BYTES
    if size > limit:
        raise ValueError('Selected file exceeds the current import size limit.')


def reject_constant(value):
    raise ValueError('Non-finite JSON number: ' + value)


def explain_error(exc):
    if isinstance(exc, FileNotFoundError): return 'File not found. Select the save again.'
    if isinstance(exc, PermissionError): return 'File unavailable or access denied. Let X4 finish saving, then retry.'
    if isinstance(exc, (gzip.BadGzipFile, EOFError)): return 'Compressed save is incomplete or invalid. Wait for X4 to finish saving or choose another save.'
    if isinstance(exc, ExpatError): return f'XML could not be read (line {exc.lineno}). Choose a complete X4 save.'
    if isinstance(exc, (json.JSONDecodeError, UnicodeError)): return 'Invalid snapshot JSON or text encoding. Export a new GI snapshot or import the original X4 save.'
    if isinstance(exc, OSError): return 'Unable to read file. Check that it is available locally and try again.'
    if isinstance(exc, (KeyError, TypeError, OverflowError, RecursionError)): return 'Unsupported or malformed save/snapshot fields. Try the original save or report the issue.'
    if isinstance(exc, ValueError):
        # Only known messages, never arbitrary data/paths from exceptions.
        msg = str(exc)
        if msg.startswith(('Invalid ', 'Missing ', 'Duplicate ', 'Expected a Galactic Intelligence', 'File changed during import', 'Not a recognised X4', 'DTD declarations', 'Selected file exceeds', 'Select an X4', 'The selected file is empty', 'Non-finite JSON', 'Decompressed save exceeds')) and len(msg)<160:
            return msg
    return 'Unable to import this save or snapshot. Try a fresh save and report reproducible steps if it persists.'
