import unittest
from verify_receipt import accepted


GOOD = (b'INSTRUMENTATION_RESULT: stream=\n'
        b'ASTRA_ANDROID_CRYPTO_PASS api=28 checks=7\n\n'
        b'INSTRUMENTATION_CODE: -1\n')


class ReceiptTests(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(accepted(GOOD, 28))
        self.assertTrue(accepted(GOOD.replace(b'28', b'36'), 36))
        self.assertTrue(accepted(GOOD.replace(b'\n', b'\r\n'), 28))

    def test_invalid(self):
        cases = {
            'missing code': GOOD.split(b'INSTRUMENTATION_CODE:')[0],
            'wrong code': GOOD.replace(b'-1', b'0'),
            'wrong api': GOOD.replace(b'28', b'36'),
            'wrong count': GOOD.replace(b'checks=7', b'checks=6'),
            'pretty output': b'ASTRA_ANDROID_CRYPTO_PASS api=28 checks=7\n',
            'failure marker': GOOD.replace(b'CRYPTO_PASS', b'CRYPTO_FAIL'),
            'duplicate code': GOOD + b'INSTRUMENTATION_CODE: -1\n',
            'duplicate marker': GOOD.replace(b'\n\n', b'\nASTRA_ANDROID_CRYPTO_PASS api=28 checks=7\n'),
            'trailing error': GOOD + b'INSTRUMENTATION_FAILED\n',
            'missing stream': GOOD.split(b'\n', 1)[1],
            'invalid bytes': GOOD + b'\xff',
            'oversize': GOOD + b'\n' * 16385,
        }
        for name, value in cases.items():
            with self.subTest(name=name):
                self.assertFalse(accepted(value, 28))
        self.assertFalse(accepted(GOOD, 29))


if __name__ == '__main__':
    unittest.main()
