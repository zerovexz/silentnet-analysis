import unittest
from unittest import mock

import contract_watch as watch


def encode(text):
    data = text.encode()
    padded = data.ljust((len(data) + 31) // 32 * 32, b"\0")
    return "0x" + (32).to_bytes(32, "big").hex() + len(data).to_bytes(32, "big").hex() + padded.hex()


class ContractWatchTests(unittest.TestCase):
    def test_decodes_a_returned_string(self):
        self.assertEqual(watch.decode_string(encode("thisisafalsepositive.st")), "thisisafalsepositive.st")

    def test_rejects_an_empty_reply(self):
        with self.assertRaises(ValueError):
            watch.decode_string("0x")

    def run_with(self, **patch):
        with mock.patch.object(watch, "read_domain", **patch), mock.patch("builtins.print"):
            return watch.main()

    def test_known_domain_is_quiet(self):
        self.assertEqual(self.run_with(return_value="sltnnt.ru"), 0)

    def test_new_domain_is_flagged(self):
        self.assertEqual(self.run_with(return_value="new-server.example"), 1)

    def test_unreachable_endpoints_are_not_reported_as_unchanged(self):
        self.assertEqual(self.run_with(side_effect=OSError("down")), 2)


if __name__ == "__main__":
    unittest.main()
