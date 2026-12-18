"""Verify the shared Kotlin/Python v1 fixtures against the Python decoder."""
from pathlib import Path
import unittest
from status_snapshot import decode

FIXTURES = (Path(__file__).resolve().parents[2] /
            'native-app/app/src/test/resources/status-v1-fixtures.tsv')


def verify_fixtures(path):
    count = 0
    for line in path.read_text(encoding='ascii').splitlines():
        name, scope, expected, raw = line.split('\t', 3)
        try:
            value = decode(raw.encode('ascii'), scope)
        except ValueError:
            value = None
        if (value is not None) != (expected == 'accept'):
            raise AssertionError('Fixture failed: ' + name)
        if name == 'valid' and value != dict(version=1, scope='debian', uptime_s=123,
                                            memory_total_bytes=102400, memory_available_bytes=25600,
                                            root_total_bytes=409600, root_available_bytes=81920):
            raise AssertionError('Decoded values differ')
        count += 1
    if not count:
        raise AssertionError('Empty fixture set')
    return count


class SharedFixturesTest(unittest.TestCase):
    def test_shared_contract(self):
        self.assertGreater(verify_fixtures(FIXTURES), 0)


if __name__ == '__main__':
    unittest.main()
