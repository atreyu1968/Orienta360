import unittest
from pathlib import Path
import tempfile
from network_policy import parse_policy,load_policy

class NetworkPolicyTests(unittest.TestCase):
    def config(self,bind="172.16.180.28",subnet="172.16.180.0/24"):
        return {"version":1,"mode":"lan","bind":bind,"subnet":subnet}
    def test_allowed(self):
        p=parse_policy(self.config())
        self.assertEqual(p.url,"https://172.16.180.28:8443")
        self.assertTrue(p.allows("172.16.180.50"))
        for ip in ("172.16.181.50","127.0.0.1","8.8.8.8","::1","invalid"):
            self.assertFalse(p.allows(ip))
    def test_reject(self):
        for bind,subnet in (("0.0.0.0","0.0.0.0/0"),("8.8.8.8","8.8.8.0/24"),
            ("100.64.1.1","100.64.1.0/24"),("169.254.1.1","169.254.1.0/24"),
            ("172.16.180.0","172.16.180.0/24"),("172.16.180.255","172.16.180.0/24"),
            ("172.16.180.28","172.16.0.0/12"),("172.16.180.28","172.16.181.0/24"),
            ("192.168.1.2","192.168.1.1/24"),("::1","::/0")):
            with self.subTest(bind=bind,subnet=subnet):
                with self.assertRaises(ValueError):
                    parse_policy(self.config(bind,subnet))
    def test_default_and_invalid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"network.json"
            self.assertEqual(load_policy(p).bind,"127.0.0.1")
            p.write_text("{}")
            with self.assertRaises(ValueError):
                load_policy(p)
