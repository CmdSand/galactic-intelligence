"""Regression cases reconstructed from Windows v0.5 screenshots; no game assets bundled."""
import tempfile, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from galactic_intelligence.reference import read_reference, strip_annotations, display_text, load_cache

class LocalisationTests(unittest.TestCase):
    def test_screenshot_examples(self):
        cases={
            'Argon Prime(Argon Prime)(Argon Prime)':'Argon Prime',
            'Second Contact(Second Contact) II(speak as 2) Flashpoint(Second Contact II Flashpoint)':'Second Contact II Flashpoint',
            'SE(pronounce the letters "S" and "E" separately)':'SE',
            '(Behemoth E)Behemoth E':'Behemoth E',
            r'(Hokkaido \(Gas\))Hokkaido \(Gas\)':'Hokkaido (Gas)',
            r'(Drill \(Mineral\) Vanguard)Drill \(Mineral\) Vanguard':'Drill (Mineral) Vanguard',
            '(ARG L Shield Generator Mk2)ARG (large)L (Shield Generator)Shield Generator Mk2':'ARG L Shield Generator Mk2',
            'Matrix #(speak as number)451(speak normally)':'Matrix #451',
            'Name(outer(inner) note) II':'Name II',
            'Unmatched (text':'Unmatched (text',
        }
        for raw,expected in cases.items():
            with self.subTest(raw=raw):self.assertEqual(display_text(strip_annotations(raw)),expected)
    def test_nested_reference_and_literal_parentheses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'t').mkdir();(root/'libraries').mkdir()
            lang=ET.Element('language');page=ET.SubElement(lang,'page',id='1')
            for i,v in enumerate(['Second Contact(Second Contact)','{1,1} II(speak as 2) Flashpoint({99,99})',r'Hokkaido \(Gas\)(pronounce Hokkaido)',r'({1,3}){1,3}', '(only comment)'],1):ET.SubElement(page,'t',id=str(i)).text=v
            ET.ElementTree(lang).write(root/'t'/'0001-L044.xml')
            (root/'libraries'/'mapdefaults.xml').write_text('<defaults><dataset macro="test_sector_macro"><properties><identification name="{1,2}"/></properties></dataset></defaults>')
            (root/'libraries'/'wares.xml').write_text('<wares><ware id="ship_test" name="{1,4}"><component ref="ship_test_macro"/></ware><ware id="empty" name="{1,5}"/></wares>')
            d=read_reference(root);self.assertEqual(d['sectors']['test_sector_macro'],'Second Contact II Flashpoint');self.assertEqual(d['wares'],{'ship_test':'Hokkaido (Gas)'});self.assertEqual(d['ships']['ship_test_macro'],'Hokkaido (Gas)')
            import json
            cache=root/'cache.json';cache.write_text(json.dumps(d));self.assertEqual(load_cache(cache)['ships']['ship_test_macro'],'Hokkaido (Gas)')
