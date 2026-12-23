"""Read-only ZIP verification, not an authenticity, malware or licence audit."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile
from package_release import ROOT, EXE, FORBIDDEN, FORBIDDEN_SUFFIXES, sha256
from release import VERSION


def verify_package(path):
    path=Path(path)
    checksum=path.with_suffix(path.suffix+'.sha256').read_text(encoding='ascii').strip()
    digest=sha256(path)
    if checksum != f'{digest}  {path.name}':
        raise ValueError('Checksum or filename does not match the sidecar.')
    with zipfile.ZipFile(path) as z:
        names=z.namelist(); manifest_name=ROOT+'/BUILD_MANIFEST.json'
        if len({n.casefold() for n in names})!=len(names):raise ValueError('Duplicate ZIP member (including case variants).')
        for n in names:
            parts=n.split('/')
            if len(parts)<2 or parts[0]!=ROOT or any(x in ('','.','..') or ':' in x or x.endswith(('.', ' ')) for x in parts) or '\\' in n:
                raise ValueError('Unsafe ZIP member path.')
            rel=parts[1:]
            if any(x.lower() in FORBIDDEN for x in rel):raise ValueError('Private member found.')
            if PurePosixPath(n).suffix.lower() in FORBIDDEN_SUFFIXES and n not in (manifest_name,ROOT+'/_internal/base_library.zip') and not (PurePosixPath(n).suffix.lower()=='.dat' and len(rel)>2 and rel[0]=='_internal' and rel[1] in ('_tcl_data','_tk_data')):
                raise ValueError('Unexpected data member.')
        manifest=json.loads(z.read(manifest_name))
        if manifest['version']!=VERSION:raise ValueError('Unexpected release version.')
        rows=manifest['files']; declared=[ROOT+'/'+r['path'] for r in rows]
        if len(set(declared))!=len(declared) or set(declared)|{manifest_name}!=set(names) or manifest_name in declared:
            raise ValueError('Manifest and ZIP member lists differ.')
        if ROOT+'/'+EXE not in declared or not any(n.startswith(ROOT+'/_internal/') for n in declared):raise ValueError('Missing application or runtime.')
        for r,n in zip(rows,declared):
            if z.getinfo(n).file_size!=r['bytes']:raise ValueError('File size differs from manifest.')
            with z.open(n) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=r['sha256']:raise ValueError('File hash differs from manifest.')
        return {'version':manifest['version'],'files':len(rows),'sha256':digest,'build':manifest['build']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);args=p.parse_args()
    try: result=verify_package(args.zip)
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,zipfile.BadZipFile) as e: p.exit(1,f'Package verification failed: {e}\n')
    print('Package checksum and member manifest verified.');print(json.dumps(result,indent=2));print('Not a security, code-signing or licence clearance.')

if __name__=='__main__':main()
