import unittest
from avf import candidate, discover
from policy import Observation as O, WatchdogPolicy


class DiscoveryTests(unittest.TestCase):
    def test_subnet_change(self):
        self.assertEqual(candidate("10.1.2.201", "255.255.255.0", 63), "10.1.2.63")
        self.assertEqual(candidate("10.2.3.247", "255.255.255.0", 63), "10.2.3.63")

    def test_reject_unsupported(self):
        for addr, mask, suffix in [("192.0.2.2", "255.255.255.0", 63),
                                   ("10.1.2.1", "255.255.0.0", 63),
                                   ("10.1.2.63", "255.255.255.0", 63),
                                   ("10.1.2.0", "255.255.255.0", 63),
                                   ("10.1.2.255", "255.255.255.0", 63),
                                   ("10.1.2.1", "255.255.255.0", 0),
                                   ("10.1.2.1", "255.255.255.0", 255)]:
            with self.subTest(addr=addr, mask=mask, suffix=suffix), self.assertRaises(ValueError):
                candidate(addr, mask, suffix)

    def test_invalid_interface(self):
        with self.assertRaises(ValueError):
            discover("x" * 16, 63)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.p = WatchdogPolicy(threshold=2, cooldown=10, max_attempts=2)

    def step(self, obs, t, addr="guest-a"):
        return self.p.observe(obs, t, addr)

    def test_bounded_retry(self):
        self.assertFalse(self.step(O.UNREACHABLE, 0).recover)
        self.assertTrue(self.step(O.UNREACHABLE, 1).recover)
        self.assertFalse(self.step(O.UNREACHABLE, 2).recover)
        self.assertFalse(self.step(O.UNREACHABLE, 3).recover)
        self.assertTrue(self.step(O.UNREACHABLE, 11).recover)
        for t in (12, 13, 30, 60):
            self.assertFalse(self.step(O.UNREACHABLE, t).recover)

    def test_auth_resets_budget(self):
        self.step(O.UNREACHABLE, 0)
        self.assertTrue(self.step(O.UNREACHABLE, 1).recover)
        self.assertFalse(self.step(O.AUTHENTICATED, 2).recover)
        self.assertFalse(self.step(O.UNREACHABLE, 3).recover)
        self.assertTrue(self.step(O.UNREACHABLE, 4).recover)

    def test_no_recovery_for_non_transport_failure(self):
        for t, obs in enumerate([O.DISCOVERY_FAILED, O.BANNER_ONLY, O.AUTH_FAILED] * 5):
            decision = self.step(obs, t)
            self.assertIs(decision.status, obs)
            self.assertFalse(decision.recover)

    def test_address_change_preserves_budget(self):
        self.step(O.UNREACHABLE, 0)
        self.assertFalse(self.step(O.UNREACHABLE, 1, "guest-b").recover)
        self.assertTrue(self.step(O.UNREACHABLE, 2, "guest-b").recover)
        self.assertFalse(self.step(O.UNREACHABLE, 3, "guest-c").recover)
        self.assertFalse(self.step(O.UNREACHABLE, 4, "guest-c").recover)
        self.assertTrue(self.step(O.UNREACHABLE, 12, "guest-c").recover)
        self.assertFalse(self.step(O.UNREACHABLE, 30, "guest-d").recover)
        self.assertFalse(self.step(O.UNREACHABLE, 31, "guest-d").recover)

    def test_invalid_time(self):
        self.step(O.UNREACHABLE, 5)
        with self.assertRaises(ValueError):
            self.step(O.UNREACHABLE, 4)
        with self.assertRaises(ValueError):
            self.step(O.UNREACHABLE, float("nan"))

    def test_missing_address(self):
        with self.assertRaises(ValueError):
            self.step(O.AUTHENTICATED, 0, None)

    def test_banner_does_not_reset_budget(self):
        self.step(O.UNREACHABLE, 0)
        self.assertTrue(self.step(O.UNREACHABLE, 1).recover)
        self.step(O.BANNER_ONLY, 2)
        self.step(O.UNREACHABLE, 3)
        self.assertFalse(self.step(O.UNREACHABLE, 4).recover)


if __name__ == "__main__":
    unittest.main()
