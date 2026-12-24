import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from galactic_intelligence.runtime_consent import accepted, record_acceptance, require_runtime_consent


class ConsentTests(unittest.TestCase):
    def test_acceptance_matches_exact_notice(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'profile' / 'microsoft-runtime-acceptance.txt'
            self.assertFalse(accepted(path, b'original'))
            record_acceptance(path, b'original')
            self.assertTrue(accepted(path, b'original'))
            self.assertFalse(accepted(path, b'changed'))
            path.write_bytes(b'\xff')
            self.assertFalse(accepted(path, b'original'))

    def test_source_launch_not_restricted(self):
        with patch('galactic_intelligence.runtime_consent.sys.frozen', False, create=True):
            self.assertTrue(require_runtime_consent(None, None))

    def test_non_windows_not_restricted(self):
        with patch('galactic_intelligence.runtime_consent.sys.frozen', True, create=True), patch('galactic_intelligence.runtime_consent.sys.platform', 'linux'):
            self.assertTrue(require_runtime_consent(None, None))
