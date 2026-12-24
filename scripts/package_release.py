"""Package an already built Windows x64 onedir candidate. Never uploads anything."""
import hashlib
import importlib.metadata as metadata
import json
import platform
import struct
import sys
import zipfile
from pathlib import Path
from galactic_intelligence.release import VERSION
from scripts.build_provenance import source_identity
from scripts.runtime_inventory import runtime_versions, upstream_notices

EXE = 'GalacticIntelligence.exe'
ROOT = 'GalacticIntelligence'
FORBIDDEN = {'.git', 'private', 'exports', 'history.sqlite3', 'preferences.json', 'reference_names.json', '__pycache__'}
FORBIDDEN_SUFFIXES = {'.gz', '.xml', '.cat', '.dat', '.db', '.sqlite', '.sqlite3', '.json', '.zip', '.log'}


def sha256(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_x64(path):
    with Path(path).open('rb') as f:
        if f.read(2) != b'MZ': raise ValueError('Not a Windows executable')
        f.seek(0x3c)
        offset = struct.unpack('<I', f.read(4))[0]
        f.seek(offset)
        if f.read(6) != b'PE\0\0\x64\x86': raise ValueError('Expected AMD64 Windows executable')


def build_members(folder):
    folder = Path(folder)
    if folder.is_symlink() or set(p.name for p in folder.iterdir()) != {EXE, '_internal'}:
        raise ValueError('Expected a clean onedir folder containing only the executable and _internal')
    verify_x64(folder / EXE)
    if not (folder / '_internal').is_dir(): raise ValueError('Missing runtime folder')
    members = []
    for p in sorted(folder.rglob('*')):
        rel = p.relative_to(folder)
        if p.is_symlink() or any(part.lower() in FORBIDDEN for part in rel.parts):
            raise ValueError('Unexpected private or linked build member: ' + rel.as_posix())
        if p.is_file():
            # Tcl/Tk contains some .dat files (encoding/data tables); these are permitted only after review.
            if p.suffix.lower() in FORBIDDEN_SUFFIXES and rel.as_posix()!='_internal/base_library.zip' and not (p.suffix.lower()=='.dat' and len(rel.parts)>2 and rel.parts[1] in ('_tcl_data','_tk_data')):
                raise ValueError('Unexpected build member: ' + rel.as_posix())
            members.append((p, rel.as_posix()))
    if not any(rel.startswith('_internal/') for _,rel in members): raise ValueError('Runtime folder empty')
    return members


def create_package(folder, output, docs, runtime_info, notices=()):
    members = build_members(folder)
    for p in docs:
        p=Path(p); members.append((p,p.name))
    for p, name in notices:
        members.append((Path(p),'ThirdPartyNotices/'+name))
    names=[rel for _,rel in members]
    if len(names)!=len(set(names)):raise ValueError('Duplicate package member')
    manifest = {'version': VERSION, 'status':'Unsigned private release candidate; not approved for public distribution', 'build':runtime_info,
                'files':[{'path':rel,'bytes':p.stat().st_size,'sha256':sha256(p)} for p,rel in members]}
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix('.tmp')
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p,rel in members:z.write(p,ROOT+'/'+rel)
            z.writestr(ROOT+'/BUILD_MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise ValueError('ZIP integrity check failed')
            for item in manifest['files']:
                with z.open(ROOT+'/'+item['path']) as f:
                    if hashlib.file_digest(f,'sha256').hexdigest()!=item['sha256']:raise ValueError('Build changed during packaging')
        tmp.replace(output)
    finally:tmp.unlink(missing_ok=True)
    digest=sha256(output); output.with_suffix(output.suffix+'.sha256').write_text(f'{digest}  {output.name}\n',encoding='ascii')
    return digest


def release_docs(base):
    base = Path(base)
    docs = [base / name for name in ('LICENSE', 'COPYRIGHT.md')]
    docs += [base / 'docs' / name for name in ('QUICK_START.md', 'KNOWN_LIMITATIONS.md', 'THIRD_PARTY_NOTICES.md', 'FAQ.md')]
    for path in docs:
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError('Missing or empty release document: ' + path.name)
    return docs


def main():
    if sys.platform!='win32' or platform.machine().lower() not in ('amd64','x86_64') or struct.calcsize('P')!=8:
        raise SystemExit('Package on Windows x64 only.')
    base=Path(__file__).resolve().parents[1]
    runtime={'python':platform.python_version(),'platform':platform.machine(),'dependencies':{d.metadata['Name']:d.version for d in metadata.distributions() if d.metadata.get('Name')}}
    source = json.loads((base/'.venv-build-314'/'source.json').read_text(encoding='utf-8'))
    if source != source_identity(base):
        raise SystemExit('Source changed during build; rebuild from a clean checkout.')
    runtime['source'] = source
    runtime['runtime_versions'] = runtime_versions()
    notices=upstream_notices(base, runtime['runtime_versions'])
    py=Path(sys.base_prefix)/'LICENSE.txt'
    if not py.is_file() or py.stat().st_size == 0:raise SystemExit('Python licence not found; review runtime installation.')
    notices.append((py,'Python-LICENSE.txt'))
    output=base/'release-output'/f'GalacticIntelligence-{VERSION}-Windows-x64.zip'
    print('SHA-256:',create_package(base/'dist'/ROOT,output,release_docs(base),runtime,notices))
    print('Private candidate:',output.name)
    print('Review manifest, runtime licences and ZIP contents before sharing; do not publish yet.')

if __name__=='__main__':main()
