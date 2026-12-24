"""Read-only ZIP verification, not an authenticity, malware or licence audit."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile
from scripts.package_release import ROOT, EXE, FORBIDDEN, FORBIDDEN_SUFFIXES, sha256
from galactic_intelligence.release import VERSION
from scripts.runtime_inventory import REQUIRED_NOTICES, EXPECTED
import re
from galactic_intelligence.runtime_consent import NOTICE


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
        build = manifest['build']
        if 'source' not in build or 'runtime_versions' not in build:
            raise ValueError('Missing source or runtime provenance.')
        else:
            source = build['source']
            if source.get('clean_checkout') is not True or not all(re.fullmatch(r'[0-9a-f]{40}', source.get(k, '')) for k in ('commit', 'tree')):
                raise ValueError('Missing or invalid source identity.')
            if any(build['runtime_versions'].get(k) != v for k,v in EXPECTED.items()):
                raise ValueError('Unexpected runtime notice version.')
            required = ['LICENSE', 'COPYRIGHT.md', 'THIRD_PARTY_NOTICES.md', 'ThirdPartyNotices/Python-LICENSE.txt']
            required += ['ThirdPartyNotices/' + n for n in REQUIRED_NOTICES.values()]
            for rel in required:
                if ROOT+'/'+rel not in declared or z.getinfo(ROOT+'/'+rel).file_size == 0:
                    raise ValueError('Missing or empty required notice: '+rel)
        internal_notice = ROOT + '/_internal/notices/' + NOTICE
        public_notice = ROOT + '/ThirdPartyNotices/' + NOTICE
        if internal_notice not in declared or z.read(internal_notice) != z.read(public_notice):
            raise ValueError('Missing or mismatched embedded Microsoft notice.')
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
