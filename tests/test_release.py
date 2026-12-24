import gzip, json, tempfile, unittest, struct, zipfile
from pathlib import Path
from unittest.mock import patch
from galactic_intelligence.history import read_stable, History, validate
from tests.test_history import sample
from tests.test_parser import FIXTURE
from galactic_intelligence.import_checks import explain_error
from galactic_intelligence.release import beta_path
from scripts.package_release import create_package, sha256, verify_x64, release_docs
from scripts.verify_release import verify_package

class ReleaseTests(unittest.TestCase):
    def test_isolated_profile(self):
        with tempfile.TemporaryDirectory() as d:
            normal=Path(d)/'GalacticIntelligence'/'history.sqlite3'; beta=beta_path(normal)
            h=History(normal);h.add(sample());b=History(beta)
            self.assertNotEqual(normal,beta);self.assertEqual(b.list(),[]);b.add(sample(7200));self.assertEqual(h.get(1)['game_seconds'],3600);b.close();h.close()
    def test_malformed_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            for name, raw in [('empty.xml',b''),('wrong.txt',FIXTURE),('broken.xml',FIXTURE[:-25]),('broken.gz',gzip.compress(FIXTURE)[:-10]),('bad.json',b'{"x":NaN}')]:
                p=Path(d)/name;p.write_bytes(raw)
                with self.subTest(name=name), self.assertRaises(Exception):read_stable(p)
                self.assertEqual(p.read_bytes(),raw)
    def test_input_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'valid.xml.gz';p.write_bytes(gzip.compress(FIXTURE))
            with patch('galactic_intelligence.parser.MAX_XML_BYTES',10),self.assertRaisesRegex(ValueError,'Decompressed save exceeds'):read_stable(p)
            p=Path(d)/'test.json';p.write_text(json.dumps(sample()))
            with patch('galactic_intelligence.import_checks.MAX_JSON_BYTES',10),self.assertRaisesRegex(ValueError,'size limit'):read_stable(p)
    def test_nested_validation(self):
        for key,field,value in [('orders','order',[]),('failed_orders','message',{}),('production','ware',[]),('offers','flags',[]),('reservations','id',{})]:
            s=sample();r=s['player_stations'][0];r[key]=[{field:value}]
            with self.subTest(key=key),self.assertRaises(ValueError):validate(s)
    def test_invalid_asset_class(self):
        s=sample();s['player_ships'][0]['class']='station'
        with self.assertRaises(ValueError):validate(s)
    def test_redacted_errors(self):
        self.assertNotIn('private',explain_error(FileNotFoundError('private/path')))
        self.assertNotIn('private',explain_error(ValueError('private/path')))
    def test_package(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);folder=d/'dist';(folder/'_internal').mkdir(parents=True)
            # Synthetic PE header only, not executable code.
            raw=bytearray(70);raw[:2]=b'MZ';struct.pack_into('<I',raw,60,64);raw[64:70]=b'PE\0\0\x64\x86'
            exe=folder/'GalacticIntelligence.exe';exe.write_bytes(raw);(folder/'_internal'/'runtime.dll').write_bytes(b'fixture');(folder/'_internal'/'base_library.zip').write_bytes(b'fixture archive')
            doc=d/'QUICK_START.md';doc.write_text('test');lic=d/'LICENSE';lic.write_text('fixture licence');out=d/'out.zip'
            from scripts.runtime_inventory import EXPECTED, REQUIRED_NOTICES
            docs=[doc,lic]
            for name in ('COPYRIGHT.md','THIRD_PARTY_NOTICES.md'):
                p=d/name;p.write_text('fixture');docs.append(p)
            notices=[]
            for name in ['Python-LICENSE.txt', *REQUIRED_NOTICES.values()]:
                p=d/name;p.write_text('fixture');notices.append((p,name))
            from galactic_intelligence.runtime_consent import NOTICE
            embedded=folder/'_internal'/'notices'/NOTICE;embedded.parent.mkdir();embedded.write_text('fixture')
            info={'python':'fixture','source':{'commit':'a'*40,'tree':'b'*40,'clean_checkout':True},'runtime_versions':EXPECTED}
            result=create_package(folder,out,docs,info,notices);self.assertEqual(result,sha256(out));self.assertIn(result,out.with_suffix('.zip.sha256').read_text())
            with zipfile.ZipFile(out) as z:
                self.assertIsNone(z.testzip());manifest=json.loads(z.read('GalacticIntelligence/BUILD_MANIFEST.json'));self.assertEqual(len(manifest['files']),17);self.assertEqual(z.read('GalacticIntelligence/LICENSE'),b'fixture licence')
            self.assertEqual(verify_package(out)['files'],17)
            missing=d/'missing.zip';create_package(folder,missing,docs,info,notices[:-1])
            with self.assertRaisesRegex(ValueError, 'required notice'):verify_package(missing)
            embedded.write_text('changed');mismatch=d/'mismatch.zip';create_package(folder,mismatch,docs,info,notices)
            with self.assertRaisesRegex(ValueError, 'embedded Microsoft notice'):verify_package(mismatch)
            embedded.write_text('fixture')
            no_source=d/'no-source.zip';create_package(folder,no_source,docs,{},notices)
            with self.assertRaisesRegex(ValueError, 'provenance'):verify_package(no_source)
            sidecar=out.with_suffix('.zip.sha256');original=sidecar.read_text();sidecar.write_text('wrong')
            with self.assertRaisesRegex(ValueError,'Checksum'):verify_package(out)
            sidecar.write_text(original)
            # A matching outer hash alone does not legitimise an added member.
            bad=d/'bad.zip';bad.write_bytes(out.read_bytes())
            with zipfile.ZipFile(bad,'a') as z:z.writestr('GalacticIntelligence/extra.txt','unexpected')
            bad.with_suffix('.zip.sha256').write_text(f'{sha256(bad)}  {bad.name}\n')
            with self.assertRaisesRegex(ValueError,'member lists'):verify_package(bad)
            (folder/'_internal'/'history.sqlite3').write_bytes(b'private')
            with self.assertRaises(ValueError):create_package(folder,out,[doc],{})
            self.assertEqual(result,sha256(out))
            raw[68:70]=b'\x4c\x01';exe.write_bytes(raw)
            with self.assertRaises(ValueError):verify_x64(exe)

    def test_release_docs(self):
        base = Path(__file__).resolve().parents[1]
        docs = release_docs(base)
        self.assertIn(base / 'LICENSE', docs)
        self.assertIn(base / 'COPYRIGHT.md', docs)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'LICENSE'):
                release_docs(d)

    def test_upstream_notices(self):
        from scripts.runtime_inventory import upstream_notices, EXPECTED
        base = Path(__file__).resolve().parents[1]
        self.assertEqual(len(upstream_notices(base, EXPECTED)), 8)
        with self.assertRaisesRegex(ValueError, 'Runtime version differs'):
            upstream_notices(base, dict(EXPECTED, zlib='unexpected'))
        with self.assertRaisesRegex(ValueError, 'zlib-ng'):
            upstream_notices(base, dict(EXPECTED, **{'zlib-ng': '2.2.5'}))
        with self.assertRaisesRegex(ValueError, 'zlib-ng'):
            upstream_notices(base, {k:v for k,v in EXPECTED.items() if k != 'zlib-ng'})
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'Missing or empty'):
                upstream_notices(d, EXPECTED)

    def test_compression_versions(self):
        from types import SimpleNamespace
        from scripts.runtime_inventory import compression_versions
        with patch('scripts.runtime_inventory.zlib', SimpleNamespace(ZLIB_RUNTIME_VERSION='1.3.1.zlib-ng', ZLIBNG_VERSION='2.2.4')):
            self.assertEqual(compression_versions(), {'zlib':'1.3.1.zlib-ng', 'zlib-ng':'2.2.4'})
        with patch('scripts.runtime_inventory.zlib', SimpleNamespace(ZLIB_RUNTIME_VERSION='1.3.2')):
            self.assertIsNone(compression_versions()['zlib-ng'])

    def test_source_identity(self):
        from scripts.build_provenance import source_identity
        base = Path(__file__).resolve().parents[1]
        with patch('scripts.build_provenance.git_executable', return_value='git'), patch('scripts.build_provenance.subprocess.check_output', side_effect=[str(base), '', 'a'*40, 'b'*40]):
            self.assertEqual(source_identity(base)['commit'], 'a'*40)
        with patch('scripts.build_provenance.git_executable', return_value='git'), patch('scripts.build_provenance.subprocess.check_output', side_effect=[str(base), ' M app.py']):
            with self.assertRaisesRegex(ValueError, 'local source changes'):
                source_identity(base)

    def test_zip_unsafe_names(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'candidate.zip'
            for entries in [('GalacticIntelligence/../evil.txt',),('GalacticIntelligence/history.sqlite3',),('GalacticIntelligence/a.txt','GalacticIntelligence/A.txt')]:
                with self.subTest(entries=entries):
                    with zipfile.ZipFile(path,'w') as z:
                        for name in entries:z.writestr(name,'fixture')
                    path.with_suffix('.zip.sha256').write_text(f'{sha256(path)}  {path.name}\n')
                    with self.assertRaises(ValueError):verify_package(path)

if __name__=='__main__':unittest.main()
