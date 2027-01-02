from __future__ import annotations

import ipaddress
import unittest
from pathlib import Path
from typing import Any


def _load_host_checks():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "identity" / "oauth.py"
    source = src_path.read_text(encoding="utf-8")
    loop_start = source.index("def _loopback(")
    loop_end = source.index("\ndef ", loop_start + 1)
    link_start = source.index("def _link_local(")
    link_end = source.index("\ndef ", link_start + 1)
    ns: dict[str, Any] = {"ipaddress": ipaddress}
    exec(source[loop_start:loop_end] + "\n\n" + source[link_start:link_end], ns)
    return ns["_loopback"], ns["_link_local"]


class TestOAuthIPv4MappedHosts(unittest.TestCase):
    def setUp(self) -> None:
        self._loopback, self._link_local = _load_host_checks()

    def test_standard_hosts(self) -> None:
        self.assertTrue(self._loopback("127.0.0.1"))
        self.assertTrue(self._loopback("::1"))
        self.assertTrue(self._loopback("localhost"))
        self.assertFalse(self._loopback("example.com"))
        self.assertTrue(self._link_local("169.254.169.254"))
        self.assertTrue(self._link_local("fe80::1"))
        self.assertFalse(self._link_local("8.8.8.8"))

    def test_ipv4_mapped_ipv6_loopback_and_link_local(self) -> None:
        self.assertTrue(self._loopback("::ffff:127.0.0.1"))
        self.assertTrue(self._link_local("::ffff:169.254.169.254"))
        self.assertFalse(self._loopback("::ffff:8.8.8.8"))
        self.assertFalse(self._link_local("::ffff:8.8.8.8"))


if __name__ == "__main__":
    unittest.main()
