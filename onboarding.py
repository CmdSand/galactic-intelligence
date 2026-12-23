"""Bounded, read-only discovery of likely X4 locations. Never selects a campaign for the user."""
import os
import re
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime


def unique(paths):
    seen=set()
    for p in paths:
        try:
            p=Path(p).expanduser().resolve(); key=os.path.normcase(str(p))
            if key not in seen:
                seen.add(key); yield p
        except (OSError,RuntimeError,ValueError):
            continue


def children(p):
    try: return sorted(p.iterdir())
    except OSError: return []


def documents_roots(home=None, env=None):
    home=Path(home or Path.home()); env=os.environ if env is None else env
    roots=[home/'Documents']
    for k in ('OneDrive','OneDriveConsumer','OneDriveCommercial'):
        if env.get(k): roots.append(Path(env[k])/'Documents')
    if os.name=='nt' and home==Path.home():
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
                roots.insert(0,Path(winreg.ExpandEnvironmentStrings(winreg.QueryValueEx(key,'Personal')[0])))
        except OSError: pass
    return list(unique(roots))


def steam_roots(env=None):
    env=os.environ if env is None else env; roots=[]
    for k in ('ProgramFiles(x86)','ProgramFiles','ProgramW6432'):
        if env.get(k): roots.append(Path(env[k])/'Steam')
    if os.name=='nt':
        import winreg
        for hive,key,value in [(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam','SteamPath'),(winreg.HKEY_LOCAL_MACHINE,r'Software\WOW6432Node\Valve\Steam','InstallPath')]:
            try:
                with winreg.OpenKey(hive,key) as handle: roots.append(Path(winreg.QueryValueEx(handle,value)[0]))
            except OSError: pass
    return list(unique(roots))


def steam_libraries(roots):
    libraries=[]
    for root in unique(roots):
        libraries.append(root)
        try:
            p=root/'steamapps'/'libraryfolders.vdf'
            if p.stat().st_size>2_000_000: continue
            raw=p.read_text(encoding='utf-8-sig',errors='replace')
            for value in re.findall(r'"path"\s*"((?:\\.|[^"\\])*)"',raw,re.I):
                libraries.append(Path(value.replace('\\\\','\\')))
        except OSError: pass
    return list(unique(libraries))


def discover_games(roots=None, extra=()):
    roots=steam_roots() if roots is None else roots
    candidates=list(extra)+[r/'steamapps'/'common'/'X4 Foundations' for r in steam_libraries(roots)]
    return [p for p in unique(candidates) if (p/'X4.exe').is_file() or (p/'libraries'/'wares.xml').is_file()]


def discover_saves(documents=None, extra=()):
    docs=documents_roots() if documents is None else documents
    folders=list(extra)
    for d in docs:
        base=Path(d)/'Egosoft'/'X4'; folders.append(base/'save')
        folders.extend(p/'save' for p in children(base) if p.is_dir())
    files=[]
    for f in unique(folders):
        for p in children(f):
            if p.is_file() and re.fullmatch(r'(?:quicksave|autosave_\d+|save_\d+)\.xml(?:\.gz)?',p.name,re.I):files.append(p)
    return list(unique(files))


def path_inside(path, roots):
    try:
        path=Path(path).resolve()
        return any(path==r or r in path.parents for r in unique(roots))
    except (OSError,RuntimeError,ValueError):return True


@dataclass(frozen=True)
class SaveChoice:
    path: Path
    label: str
    modified: float


def save_choices(paths):
    """Newest filesystem modification first; selection is not a game-time claim."""
    rows=[]
    for path in unique(paths):
        try:
            if not path.is_file(): continue
            stamp=path.stat().st_mtime
            date=datetime.fromtimestamp(stamp).strftime('%Y-%m-%d %H:%M:%S')
        except (OSError, OverflowError, ValueError):
            continue
        name=path.name.lower().split('.xml')[0]
        if name=='quicksave': label='Quicksave (recommended for monitoring)'
        elif name.startswith('autosave_'): label='Autosave '+name.split('_')[-1]
        elif name.startswith('save_'): label='Manual save '+name.split('_')[-1]
        else: label=path.name
        rows.append((path,stamp,f'{label} | {date}'))
    rows.sort(key=lambda r:(-r[1],str(r[0]).casefold()))
    # Index is stable for this discovery result and disambiguates identical names/times.
    return [SaveChoice(p,f'{i+1:02d}  {label}',stamp) for i,(p,stamp,label) in enumerate(rows)]
