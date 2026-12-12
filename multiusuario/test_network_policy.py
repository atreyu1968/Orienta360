import unittest
from pathlib import Path
import tempfile
from network_policy import parse_policy,load_policy,validate_certificate
from pki import create_ca,issue_server,cert_pem
from server import Server,Handler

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

    def test_exact_certificate_ip(self):
        ca_key,ca=create_ca()
        policy=parse_policy(self.config())
        _,cert=issue_server(ca_key,ca,"orienta-demo",["127.0.0.1",policy.bind])
        validate_certificate(policy,cert_pem(cert))
        _,wrong=issue_server(ca_key,ca,policy.bind,["127.0.0.1"])
        with self.assertRaises(ValueError):
            validate_certificate(policy,cert_pem(wrong))

    def test_server_filter(self):
        with Server(("127.0.0.1",0),Handler) as server:
            server.network_policy=parse_policy(self.config())
            self.assertTrue(server.verify_request(None,("172.16.180.50",12345)))
            self.assertFalse(server.verify_request(None,("172.16.181.50",12345)))
            self.assertFalse(server.verify_request(None,("8.8.8.8",12345)))
